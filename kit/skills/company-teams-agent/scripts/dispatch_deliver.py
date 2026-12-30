"""파견의 한 차례가 낸 답 · 여쭘 · 끝을 받을 쪽에 보낸다 — 그 방에, 켠 사람과의 1:1 채팅에, 그 일을 맡긴 지휘소의 대화에.

부르는 꼴 — ``post`` 는 ``dispatch_post.Post``::

    answered(post, sheet, place, scene, ends, handed_on, answer)      # 답 하나. ``handed_on`` 이면 지휘소의 대화가 맡긴 일이라, 방에 안 세우고 ``ends`` 에 모은다 — 끝이라고 적은 글도 거기 모인다
    reported(sheet, how, why, by, said)             # 맡긴 일 하나의 끝(``dispatch_run`` 의 ``DONE`` 따위)을 맡긴 대화에
    ended(post, sheet, report, kept)                # 다른 방의 일을 마치고 거둔 파견의 끝을 시킨 쪽에 — ``kept`` 는 안 합친 채 남긴 고침의 자리
"""

from __future__ import annotations

import time

import dispatch_book as B
import dispatch_leave as E
import dispatch_run as X
import dispatch_words as W
from agent_voice import FILE
from dispatch_place import Place, handed, unmerged_at
from dispatch_post import Post
from dispatch_scene import Scene
from dispatch_sheet import OWNER, Sheet

ENDED = "{name} · 「{room}」의 일을 마치고 돌아왔습니다.{report}{kept}{stays}"
STAYS = "\n에이전트는 그 방에 남아 있습니다: {why}"
KEPT = "\n아직 안 합친 고침이 남아 있습니다: {kept}"
NOT_HANDED = "(붙이려던 파일은 이 방에 열어 두지 않은 자리에 있어 안 붙였습니다)"
ASKED_BY = "{name} · 「{room}」에서 여쭈었다: {text}"
SAID_THERE = "\n그 방에 적힌 말:\n{words}"
REPORTED = "「{name}」 — 맡긴 일을 마쳤다. 남아서 다음 일을 기다린다."
UNREPORTED = "「{name}」 — 맡긴 일을 못 마쳤다. 남아서 다음 일을 기다린다. 까닭은 이 채팅에 이미 섰다: {why}"
ASKING = "「{name}」 — 맡긴 일을 하고 차례를 끝내며 여쭌 것이 있다. 여쭘은 이 채팅에 이미 섰다. 일을 마치고 덧붙인 물음인지, 답을 기다리느라 멈춘 것인지는 그 말을 읽고 가른다:"


def answered(post: Post, sheet: Sheet, place: Place, scene: Scene, ends: list[str], handed_on: bool, answer: str) -> None:
    said = W.parted(FILE.sub(lambda m: m[0] if handed(sheet, place, m[1].strip(" `\"")) else f"{NOT_HANDED}\n", answer))
    if said.text and handed_on:
        ends.append(said.text)
    elif said.text:
        post.say(sheet, said.text, scene.reply_to)
    for text in said.asks:
        _asked(post, sheet, text, scene)
    if said.ended is not None and sheet.id != B.HUB:
        ends.append(said.ended)


def _asked(post: Post, sheet: Sheet, text: str, scene: Scene) -> None:
    """켠 사람이나 제작자가 그 방에서 한 말에서 나온 여쭘이면 지휘소의 대화가 바로 읽는다 — 누구의 말인지는 ``scene`` 이 계정으로 가른 것이다."""
    stands = _stands_already(sheet, text)
    if scene.words or not stands:
        B.told_hub(ASKED_BY.format(name=sheet.name, room=sheet.room, text=text) + (SAID_THERE.format(words=scene.words) if scene.words else ""), scene.by, bool(scene.words))
    if not stands:
        post.ask(sheet, text)


def _stands_already(sheet: Sheet, text: str) -> bool:
    """이미 열린 여쭘을 다시 적은 것이면 그것을 열어 둔다 — 새로 올리면 켠 사람이 먼저 선 글에 단 답장이 어느 여쭘의 답인지 모른다. 채팅에 못 선 여쭘은 걷고 새로 올리게 한다."""
    with B.edit(sheet.id) as state:
        going = {post["ask"] for post in state.unsaid}
        same = [x for x in state.asks if x["text"].split() == text.split()]
        stands = [x for x in same if x["id"] or x["key"] in going]
        for ask in stands:
            ask["at"] = time.time()
        state.asks = [x for x in state.asks if x not in same or x in stands]
    return bool(stands)


def reported(sheet: Sheet, how: str, why: str, by: str, said: list[str]) -> None:
    """거두지 않고, 맡긴 대화가 그 일을 시킨 분의 허락으로 읽게 건넨다. 여쭘만 남긴 차례는 전할 것이 없어 안 깨운다. 멈추라고 하신 것은 그 말을 들은 쪽(``dispatch_desk``)이 건넨다."""
    if how in (X.STOPPED, X.OFF, X.NO_SESSION) or not (by or said):
        return
    asking = how == X.DONE and B.State.of(sheet.id).asked_now
    head = (ASKING if asking else REPORTED if how == X.DONE else UNREPORTED).format(name=sheet.name, why=why)
    if asking and not said:
        return
    kept = unmerged_at(sheet)
    B.told_hub("\n".join([head, *said]) + (KEPT.format(kept=kept) if kept else ""), by or B.BY_OWNER, report=True)


def ended(post: Post, sheet: Sheet, report: str, kept: str) -> None:
    why = E.stays(sheet)
    text = ENDED.format(name=sheet.name, room=sheet.room, report=f"\n{report}" if report else "", kept=KEPT.format(kept=kept) if kept else "", stays=STAYS.format(why=why) if why else "")
    if sheet.listens == OWNER:                  # 켠 사람이 시킨 일이다 — 시킨 대화가 결과를 읽고 말씀드린다
        B.told_hub(text, "")
    else:
        post.tell(text)
