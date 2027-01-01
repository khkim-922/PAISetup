"""파견의 글을 제 방에, 여쭘과 알림을 지휘소에 올린다 — 올리기 전에 적어 두어, 로그인이 끊긴 채 PC 가 꺼져도 다음 판이 올린다.

부르는 꼴::

    post = Post()               # 앞 판이 못 올린 글을 마저 올린다
    post.say(sheet, text, reply_to)      # 그 파견의 방에 — 연습이면 지휘소에
    post.ask(sheet, text)                # 지휘소에 여쭌다. 선 글의 id 를 장부에 적어, 답장이 어느 여쭘의 것인지 안다
    post.tell(text, went)                # 지휘소에 하는 프로그램의 말
    post.busy_with(sheet, doing)         # 앞의 말이 밀려 있지 않으면, 하고 있다고 그 방에 한마디. ``doing`` 은 대화가 적은 말, 없으면 ""
    post.midway(sheet, text, wanted)     # 일하는 도중의 한마디를 그 방에(연습이면 지휘소에) — 못 올려도 일은 가고, ``wanted()`` 가 거짓이 되면 버린다
    post.enters(conv, bot, text, sheet)  # 방에 들어가며 하는 첫마디와 그림(``agent_doorway``) — 꾸밈이라 못 올려도 알리지 않는다. 소환이면 파견서가 아직 없다
    post.leaves(sheet, text)             # 방에서 나가며 하는 말과 그림 — 다 오른 뒤에 앱이 나가게 적어 두고 올린다. 그림을 못 붙이면 말만 올린다
    post.quiet() · post.close()          # 못 올린 말이 없나 · 한 번씩 올려 보고 끝낸다
"""

from __future__ import annotations

import functools
import time
import uuid
from collections.abc import Callable
from typing import Any

import dispatch_book as B
import teams_rooms as R
from agent_pieces import headed
from agent_voice import Landed, Voice, last_at
from dispatch_sheet import Sheet
from teams_bot import face_name

ASKS = "{name} · 「{room}」에서 여쭙니다.\n{text}"
PRACTICE = "(연습 — 「{room}」에 올릴 {name}의 글입니다)\n{text}"
SLOW = "하고 있습니다{doing}. 끝나면 여기에 올립니다."


def _face(sheet: Sheet) -> str:
    """이 파견의 글을 올릴 에이전트의 id — 제 이름과 아이콘을 등록한 파견이면 그것, 아니면 나의 에이전트("")다."""
    return sheet.bot if sheet.conv != R.SELF_CHAT and face_name(sheet.bot) else ""


def _signed(sheet: Sheet, text: str) -> str:
    """다른 이름의 얼굴로 올리는 글이면 앞에 제 이름을 적는다."""
    face = face_name(_face(sheet))
    return headed(f"**{sheet.name}** —", text) if face and face != sheet.name else text


class Post:
    def __init__(self) -> None:
        self._voice = Voice()
        with B.edit(B.HUB) as state:      # 안 보낸 방에서 부른 말도 여쭙던 판이 남긴 것 — 답할 데가 없어 늘 열린 채로 선다
            state.asks = [x for x in state.asks if "conv" not in x]
        for sheet in B.every():
            for post in B.State.of(sheet.id).unsaid:
                self._put(sheet, post)

    def say(self, sheet: Sheet, text: str, reply_to: int = 0) -> None:
        if sheet.rehearsal:
            return self._keep(sheet, R.SELF_CHAT, PRACTICE.format(name=sheet.name, room=sheet.room, text=text))
        self._keep(sheet, sheet.conv, _signed(sheet, text), reply_to)

    def ask(self, sheet: Sheet, text: str) -> None:
        key = uuid.uuid4().hex
        with B.edit(sheet.id) as state:
            state.asks.append({"key": key, "id": 0, "text": text, "at": time.time()})
        self._keep(sheet, R.SELF_CHAT, ASKS.format(name=sheet.name, room=sheet.room, text=text), ask=key)

    def tell(self, text: str, went: Landed | None = None) -> None:
        self._voice.say(R.SELF_CHAT, text, went=went)

    def busy_with(self, sheet: Sheet, doing: str) -> None:
        self._voice.say_if_idle(sheet.conv, _signed(sheet, SLOW.format(doing=f" — {doing}" if doing else "")), bot=_face(sheet))

    def midway(self, sheet: Sheet, text: str, wanted: Callable[[], bool]) -> None:
        if sheet.rehearsal:
            return self._voice.say(R.SELF_CHAT, PRACTICE.format(name=sheet.name, room=sheet.room, text=text), wanted=wanted, alone=True)
        self._voice.say(sheet.conv, _signed(sheet, text), went=functools.partial(self._stands, sheet.id), bot=_face(sheet), wanted=wanted, alone=True)

    def enters(self, conv: str, bot: str, text: str, sheet: Sheet | None = None) -> None:
        self._voice.say(conv, text, went=functools.partial(self._stands, sheet.id) if sheet else None, bot=bot, alone=True, trims=True)

    def leaves(self, sheet: Sheet, text: str) -> None:
        self._keep(sheet, sheet.conv, _signed(sheet, text), trims=True)

    def _stands(self, id: str, ids: list[int], _wrong: list[str]) -> None:
        with B.edit(id) as state:
            state.posts += ids

    def quiet(self) -> bool:
        return self._voice.quiet()

    def close(self) -> None:
        self._voice.close()

    def _keep(self, sheet: Sheet, conv: str, text: str, reply_to: int = 0, ask: str = "", trims: bool = False) -> None:
        post = {"key": uuid.uuid4().hex, "conv": conv, "text": text, "reply_to": reply_to, "ask": ask, "trims": trims}
        with B.edit(sheet.id) as state:
            state.unsaid.append(post)
        self._put(sheet, post)

    def _put(self, sheet: Sheet, post: dict[str, Any]) -> None:
        own = post["conv"] != R.SELF_CHAT
        self._voice.say(post["conv"], post["text"], post["reply_to"], went=functools.partial(self._went, sheet.id, post),
                        bot=_face(sheet) if own else "", trims=post.get("trims", False),
                        wanted=lambda: any(x["key"] == post["key"] for x in B.State.of(sheet.id).unsaid))

    def _went(self, id: str, post: dict[str, Any], ids: list[int], wrong: list[str]) -> None:
        if not ids and self._voice.closing():
            return
        with B.edit(id) as state:
            state.unsaid = [x for x in state.unsaid if x["key"] != post["key"]]
            state.posts += [] if post["ask"] else ids
        if post["ask"]:
            self._stood(id, post["ask"], ids, wrong)

    def _stood(self, id: str, key: str, ids: list[int], wrong: list[str]) -> None:
        with B.edit(id) as state:
            state.asks = [{**x, "id": last_at(ids, wrong)} if x["key"] == key else x for x in state.asks]
