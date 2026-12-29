"""가벼운 답 — 방에서 ``!별명`` 으로 온 물음 하나를 AI 에 묻고 답을 보낸다(못 답할 때 까닭을 말하나 조용히 넘기나도 여기서 갈린다). 켠 사람이 방에서 말한 설정 바꾸기를 듣고, 드물게 돌발 한마디를 더한다.

부르는 꼴::

    turn(m, since, state, hand)       # 그 방의 줄에서 제 차례에 — 답할 물음이 아니면 아무것도 안 한다. 켠 사람의 일감이면 답하지 않고 ``hand(m)`` 에 넘긴다
    body = unasked(conv, alias, what, prompt, shared=…)      # 아무도 안 시킨 말 하나를 짓는다 — 할 말이 없거나 못 지었으면 "". ``what`` 은 기록에 적을 이름

물음에 무엇을 함께 건네나는 ``agent_answer`` 가, 어느 AI 에 묻나 · 대화를 어떻게 잇나는 ``agent_talk`` 가, 보내기는 ``agent_post`` 가 든다.
제 차례가 온 때의 설정으로 가른다 — 앞 글이 이름을 바꾸거나 방을 껐으면 뒤 글이 그것을 따른다.
"""

from __future__ import annotations

import functools
import pathlib
import random
from collections.abc import Callable, Iterable
from typing import Any

import agent_answer as A
import agent_chatted as C
import agent_posts as P
import agent_send as W
import agent_settings as S
import agent_side as D
import agent_surprise as V
import agent_talk as K
import agent_wish as N
import teams_cache as T
import teams_graph as G
import teams_rooms as R
from agent_home import rooms_of
from agent_marks import alone, called
from agent_post import deliver, post_answer, signed
from agent_send import WENT
from agent_settings import note
from agent_talk import Failed
from agent_words import JOB
from agent_work_book import at_work
from teams_shelf import shelf

ANSWER_MARKS = (JOB, A.EARLIER, A.ALL)      # 답 짓기가 답 대신 적게 하는 표지 — 돌발 한마디의 답이 될 수 없다

SURPRISE_SHARE = 1 / 10       # 답을 보낸 뒤 돌발 한마디가 나오는 몫
SURPRISE_LEAST = 10           # 그간 글이 이보다 적으면 사람과 방을 두고 말하지 않고 엉뚱한 짓만 한다
NOT_HERE = "여기서는 하지 못하는 일입니다."
HERE = "네, 무엇을 도와드릴까요? 「!{alias} 내일 일정 알려 줘」처럼 이름 뒤에 이어 적어 주시면 됩니다."
NO_CACHE = "이 PC 의 Teams 캐시를 못 읽어 답하지 못했습니다. 다시 불러 주세요."


class ItIsWork(Exception):
    """켠 사람의 말이 물음이 아니라 일감이다 — 답을 짓지 않고 정식 대화에 넘긴다."""


def question_in(m: T.Message, room: dict | None, since: float, done: list[str]) -> str | None:
    """이 글이 지금 답할 물음이면 별명 뒤의 말(별명만 쳤으면 ""), 아니면 None."""
    if not room or not (m.mine or room.get("everyone")) or m.deleted or m.at < max(since, room.get("since", 0)) or m.cmid in done:
        return None
    return called(m.words.strip(), room["alias"])


def ask(m: T.Message, alias: str, prompt: str, fresh: str = "", pictures: Iterable[pathlib.Path] = ()) -> str:
    """그 방의 대화에 프롬프트 하나를 함께 건넬 그림(``pictures``)과 묻고 답 글을 낸다 — 무엇을 열어 보나는 방이 아니라 물은 사람이 가른다. 못 물었으면 ``Failed``."""
    who = "" if m.mine else m.sender.split("(")[0].strip() or "이름 모를 분"
    said = _ask(m.conv, alias, prompt, fresh=fresh, shared=not m.mine, who=who, pictures=pictures)
    if not alone(said, JOB):
        return said
    if m.mine:
        raise ItIsWork
    return said.replace(JOB, "").strip() or NOT_HERE


def _ask(conv: str, alias: str, prompt: str, **asker: Any) -> str:
    cfg = S.config()
    everyone = bool((S.room_of(cfg, conv) or {}).get("everyone"))
    return K.ask(G.home(), note, conv, alias, prompt, cfg.get("mine", ""), cfg.get("rules", {}).get(conv, ""), everyone=everyone, working=at_work(conv), **asker)


def granted(m: T.Message, room: dict, wishes: dict[str, str | bool]) -> str:
    """방에서 바꿔 달라는 부탁을 듣고 방에 할 말을 낸다 — 켠 사람의 부탁만 듣는다."""
    if not m.mine:
        return N.ONLY_OWNER
    if wishes.get("alias") == N.BACK:
        wishes["alias"] = S.named(S.config())
    name = str(wishes.get("alias", room["alias"]))
    if not N.fits(name):
        return N.NOT_ONE_WORD
    joins = name != room["alias"] or (wishes.get("everyone") and not room.get("everyone"))
    if joins and (who := S.namesake(name, m.conv)):
        return N.NAMESAKE.format(name=name, who=who, now=room["alias"])
    if side := wishes.get("ai"):
        try:
            D.change(D.SIDES[str(side)], D.sides())
        except Failed as e:
            return str(e)
    if wishes.get("free") and m.conv in rooms_of(R.SELF_CHAT):
        return N.ALL_HEARD
    if wishes.get("calm"):            # 부를 때만 말하라는 뜻이다
        wishes["free"] = False
    if "off" not in wishes:           # 끄는 것은 인사가 간 뒤다(``settle``)
        S.change(m.conv, room, m.at, **{k: v for k, v in wishes.items() if k != "ai"})
    said = N.done(wishes, room["alias"])
    if wishes.get("free") and at_work(m.conv):      # 업무 모드인 방에는 자유대화가 안 끼어든다(``agent_mingle``)
        said += "\n" + N.FREED_AFTER_WORK.format(name=room["alias"])
    return said


def settle(m: T.Message, room: dict, before: dict[str, str | bool], wishes: dict[str, str | bool], state: str) -> None:
    """방에 한 말이 갔는지에 설정을 맞춘다 — 못 갔으면 앞의 값(``before``)으로 되돌리고, 인사가 갔으면 끄라던 방을 끈다."""
    if state not in WENT:
        if before != S.settings(m.conv, room):      # 바꿨다는 말을 못 들은 사람은 안 바뀐 줄 안다
            S.change(m.conv, room, m.at, **before)
    elif m.mine and "off" in wishes:
        S.turn_off(m.conv)
        room.clear()                              # 끈 방에는 돌발 한마디도 없다


def answer_one(m: T.Message, question: str, room: dict) -> bool:
    """물음 하나에 답해 보낸다 — AI 의 답이 갔고 방이 아직 켜져 있으면 참. 켠 사람의 일감이면 ``ItIsWork``."""
    if W.needs_login(m.conv):      # 붙어 보면 로그인 창이 뜬다 — 사람이 login 으로 이을 때까지 안 붙는다
        note(f"{m.cmid} skipped login_needed")
        return False
    alias, answered, wishes = room["alias"], False, {}
    before = S.settings(m.conv, room)
    try:
        body, reply_to = A.compose(m, question, S.names_of(m.conv, alias), functools.partial(ask, m, alias)) if question or m.quoted or P.beside(m) else (HERE.format(alias=alias), 0)
        body, wishes = N.taken(body)
        if wishes:
            body = "\n".join(filter(None, (body, granted(m, room, wishes))))
        answered = True
    except Failed as e:
        body, reply_to = str(e), 0
        note(f"{m.cmid} {body}")
    except T.CacheError:
        body, reply_to = NO_CACHE, 0
        note(f"{m.cmid} cache")
    if not m.mine:            # 누가 물은 것인지 보이게 남의 물음에는 그 글에 답장을 단다
        reply_to = reply_to or m.id
    got = post_answer(m, room["alias"], body, reply_to)
    settle(m, room, before, wishes, got.state)
    if m.mine and answered and not wishes and got.state in WENT:
        C.keep(m.conv, m.id, int(got.id) if got.id.isdigit() else 0)
    note(f"{m.cmid} {got.state}{f' {got.got.status}' if got.got.status else ''}{' reply' if reply_to else ''}")
    return answered and got.state == "sent" and bool(room)


def _next_kind(state: dict, conv: str, few: bool) -> str:
    """이번 돌발 한마디의 꼴을 뽑아 적는다 — 그 방에서 얼마 전에 쓴 꼴은 안 나온다."""
    with S.HELD:
        kinds = state.setdefault("kinds", {})
        kind, kinds[conv] = V.drawn(kinds.get(conv, []), few)
        S.save("state.json", state)
    return kind


def unasked(conv: str, alias: str, what: str, prompt: str, *, shared: bool, fresh: str = "") -> str:
    """아무도 안 시킨 말이라 못 지으면 방에는 말하지 않고 기록만 한다."""
    try:
        body = _ask(conv, alias, prompt, shared=shared, fresh=fresh)
    except Failed as e:
        note(f"{what} {type(e).__name__}")
        return ""
    if V.QUIET in body:
        note(f"{what} quiet")
        return ""
    if any(mark in body for mark in ANSWER_MARKS):       # 이은 대화라 앞 물음의 표지로 답할 때가 있다 — 방에 내면 표지가 그대로 선다
        note(f"{what} marked")
        return ""
    if at_work(conv):       # 짓는 사이 업무 모드로 넘어갔다 — 거기에는 안 끼어든다
        note(f"{what} at work")
        return ""
    return body


def surprise(m: T.Message, room: dict, state: dict) -> None:
    """그 방의 그간 글을 읽은 돌발 한마디를 보낸다. 누구나 부르는 방에서는 켠 사람의 대화에서 묻지 않는다 — 방 사람 모두에게 하는 말이다."""
    alias = room["alias"]
    try:
        among = A.since_calls(m, S.names_of(m.conv, alias), shelf.read().messages)
    except T.CacheError:
        note(f"{m.cmid} surprise cache")
        return
    kind = _next_kind(state, m.conv, few=len(among) < SURPRISE_LEAST)
    body = unasked(m.conv, alias, f"{m.cmid} surprise", V.asked(kind, P.rows(among, A.SURPRISE_LINE, A.MOST_CHARS)[0]), shared=bool(room.get("everyone")))
    if body:
        note(f"{m.cmid} surprise {deliver(m.conv, signed(alias, body), 0).state}")


def turn(m: T.Message, since: float, state: dict, hand: Callable[[T.Message], None]) -> None:
    room = S.room_of(S.config(), m.conv)
    question = question_in(m, room, since, state["done"])
    if room is None or question is None:
        return
    S.answered(state, m.cmid)
    reply(m, question, room, state, hand)


def passed(m: T.Message, state: dict, hand: Callable[[T.Message], None]) -> None:
    """업무 모드가 받았다가 물음이나 방의 설정이라 돌려준 글 — 이미 받은 말로 적혀 있다."""
    room = S.room_of(S.config(), m.conv)
    if room and not m.deleted:
        reply(m, called(m.words, room["alias"]) or m.own, room, state, hand)


def reply(m: T.Message, question: str, room: dict, state: dict, hand: Callable[[T.Message], None]) -> None:
    try:
        answered = answer_one(m, question, room)
    except ItIsWork:
        note(f"{m.cmid} handed over")
        return hand(m)
    if answered and not room.get("calm") and not room.get("free") and not at_work(m.conv) and random.random() < SURPRISE_SHARE:
        surprise(m, room, state)
