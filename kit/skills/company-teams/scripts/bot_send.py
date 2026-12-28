"""봇의 글을 누구의 이름으로 올리나 — 봇을 붙인 방이면 봇의 이름과 아이콘으로, 아니면 켠 사람의 이름으로 보낸다. 부르는 꼴과 내는 것은 ``teams_send.send`` 와 같다.

부르는 꼴::

    got = send(conv, text, reply_to, files=…, links=…, people=…, bot=…)      # ``teams_send.Sent`` — 켠 사람의 이름이 드는데 로그인이 끊겼으면 ``login``. ``bot`` 은 전용 봇의 id, 비서면 ""
    needs_login(conv, bot)      # 켠 사람의 로그인을 이어야 이 방에 글이 가나 — 봇을 붙인 방은 봇의 자격으로 간다

봇으로 확실히 안 간 글만 켠 사람의 이름으로 다시 보낸다 — 갔는지 모르는 글을 다시 보내면 두 번 선다. 파일이 든 글은 늘 켠 사람의 이름이다: 봇은 단체방에 파일을 못 올린다.
"""

from __future__ import annotations

import bot_activity as A
import bot_connector as C
import teams_body as B
import teams_cache as T
import teams_graph as G
import teams_send as D
from bot_settings import note
from teams_shelf import shelf

STAYS = {"sent", "unknown", "busy"}      # 갔거나, 갔는지 모르거나, 잠깐 미뤄진 것 — 켠 사람의 이름으로 돌리지 않는다
LOGIN = G.Outcome("login")
NO_ORIGINAL = G.Outcome("broken", "답장을 걸 글이 이 PC 의 캐시에 없다")


def needs_login(conv: str, bot: str = "") -> bool:
    return G.login_needed() and not C.attached(bot, conv)


def _original(conv: str, message: int) -> T.Message | None:
    try:
        return next((m for m in shelf.read().messages if m.conv == conv and m.id == message), None)
    except T.CacheError:
        return None


def _as_bot(bot: str, conv: str, text: str, reply_to: int, links, people: dict[str, str] | None) -> D.Sent:
    original = _original(conv, reply_to) if reply_to else None
    if reply_to and not original:
        return D.Sent(NO_ORIGINAL, conv)
    body = B.body_of(text, people)
    ids = C.member_ids(bot, conv) if body.mentions else {}
    got = C.post(bot, conv, A.activity_of(body, links, original, ids))
    message = str(got.body.get("id") or "") if got.state == "sent" else ""
    if message:
        D.remember(message)
    return D.Sent(got, conv, message)


def send(conv: str, text: str, reply_to: int = 0, *, files=(), links=(), people: dict[str, str] | None = None, bot: str = "") -> D.Sent:
    if not files and C.attached(bot, conv):
        got = _as_bot(bot, conv, text, reply_to, links, people)
        if got.state in STAYS:
            return got
        note(f"face post {got.state} {got.got.why}")
    if G.login_needed():      # 붙어 보면 로그인 창이 뜬다
        return D.Sent(LOGIN, conv)
    return D.send(conv, text, reply_to, files=files, links=links, people=people)
