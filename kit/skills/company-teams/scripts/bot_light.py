"""가벼운 답 — 방에서 ``!별명`` 으로 온 물음 하나를 AI 에 묻고 답을 보낸다. 켠 사람이 방에서 말한 설정 바꾸기를 듣고, 드물게 돌발 한마디를 더한다.

부르는 꼴::

    turn(m, since, state, hand)       # 그 방의 줄에서 제 차례에 — 답할 물음이 아니면 아무것도 안 한다. 켠 사람의 일감이면 답하지 않고 ``hand(m)`` 에 넘긴다

물음에 무엇을 함께 건네나는 ``bot_answer`` 가, 어느 AI 에 묻나 · 대화를 어떻게 잇나는 ``bot_talk`` 가, 보내기는 ``bot_post`` 가 든다.
제 차례가 온 때의 설정으로 가른다 — 앞 글이 이름을 바꾸거나 방을 껐으면 뒤 글이 그것을 따른다.
"""

from __future__ import annotations

import functools
import random
from collections.abc import Callable
from typing import Any

import bot_answer as A
import bot_settings as S
import bot_surprise as V
import bot_talk as K
import bot_wish as N
import teams_cache as T
import teams_graph as G
from bot_marks import alone, called
from bot_post import WENT, deliver, post_answer, signed
from bot_settings import note
from bot_talk import Failed
from bot_words import JOB
from bot_work_book import at_work, rows
from teams_shelf import shelf

SURPRISE_SHARE = 1 / 10       # 답을 보낸 뒤 돌발 한마디가 나오는 몫
SURPRISE_LEAST = 10           # 그간 글이 이보다 적으면 사람과 방을 두고 말하지 않고 엉뚱한 짓만 한다
DOING = "[이 방에서 정식 대화가 맡아 하는 일: 「{asked}」 — 거기에 하는 말이거나 그 물음의 답이면 " + JOB + "]\n\n"
DOING_CHARS = 80
NOT_HERE = "여기서는 하지 못하는 일입니다."
NO_CACHE = "이 PC 의 Teams 캐시를 못 읽어 답하지 못했습니다. 다시 불러 주세요."


class ItIsWork(Exception):
    """켠 사람의 말이 물음이 아니라 일감이다 — 답을 짓지 않고 정식 대화에 넘긴다."""


def question_in(m: T.Message, room: dict | None, since: float, done: list[str]) -> str | None:
    """이 글이 지금 답할 물음이면 별명 뒤의 말(답장에 별명만 쳤으면 ""), 아니면 None."""
    if not room or not (m.mine or room.get("everyone")) or m.deleted or m.at < max(since, room.get("since", 0)) or m.cmid in done:
        return None
    question = called(m.own, room["alias"])
    return question if question or m.quoted else None


def ask(m: T.Message, alias: str, prompt: str) -> str:
    """그 방의 대화에 프롬프트 하나를 묻고 답 글을 낸다 — 무엇을 열어 보나는 방이 아니라 물은 사람이 가른다. 못 물었으면 ``Failed``."""
    who = "" if m.mine else m.sender.split("(")[0].strip() or "이름 모를 분"
    said = _ask(m.conv, alias, (_doing(m.conv) if m.mine else "") + prompt, shared=not m.mine, who=who)
    if not alone(said, JOB):
        return said
    if m.mine:
        raise ItIsWork
    return said.replace(JOB, "").strip() or NOT_HERE


def _doing(conv: str) -> str:
    """이 방에 정식 대화가 맡은 일이 있으면 그것 — 「응」 한마디가 어디로 갈 말인지 알게 한다."""
    row = rows().get(conv, {})
    job = row.get("job") if row.get("on") else 0
    asked = next((x.own for x in shelf.read().messages if x.conv == conv and x.id == job), "") if job else ""
    return DOING.format(asked=asked[:DOING_CHARS]) if asked else ""


def _ask(conv: str, alias: str, prompt: str, **asker: Any) -> str:
    cfg = S.config()
    everyone = bool((S.room_of(cfg, conv) or {}).get("everyone"))
    return K.ask(G.home(), note, conv, alias, prompt, cfg.get("mine", ""), cfg.get("rules", {}).get(conv, ""), everyone=everyone, **asker)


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
    if "off" not in wishes:           # 끄는 것은 인사가 간 뒤다(``settle``)
        S.change(m.conv, room, m.at, **wishes)
    return N.done(wishes, room["alias"])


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
    if G.login_needed():      # 붙어 보면 로그인 창이 뜬다 — 사람이 login 으로 이을 때까지 안 붙는다
        note(f"{m.cmid} skipped login_needed")
        return False
    alias, answered, wishes = room["alias"], False, {}
    before = S.settings(m.conv, room)
    try:
        body, reply_to = A.compose(m, question, S.names_of(m.conv, alias), functools.partial(ask, m, alias))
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
    note(f"{m.cmid} {got.state}{f' {got.got.status}' if got.got.status else ''}{' reply' if reply_to else ''}")
    return answered and got.state == "sent" and bool(room)


def _next_kind(state: dict, conv: str, few: bool) -> str:
    """이번 돌발 한마디의 꼴을 뽑아 적는다 — 그 방에서 얼마 전에 쓴 꼴은 안 나온다."""
    with S.HELD:
        kinds = state.setdefault("kinds", {})
        kind, kinds[conv] = V.drawn(kinds.get(conv, []), few)
        S.save("state.json", state)
    return kind


def surprise(m: T.Message, room: dict, state: dict) -> None:
    """그 방의 그간 글을 읽은 돌발 한마디를 보낸다 — 아무도 안 시킨 말이라 못 하면 방에는 말하지 않고 기록만 한다. 누구나 부르는 방에서는 켠 사람의 대화에서
    묻지 않는다 — 방 사람 모두에게 하는 말이다."""
    alias = room["alias"]
    try:
        among = A.since_calls(m, S.names_of(m.conv, alias), shelf.read().messages)
        kind = _next_kind(state, m.conv, few=len(among) < SURPRISE_LEAST)
        body = _ask(m.conv, alias, V.asked(kind, A.newest(among, A.SURPRISE_LINE)[0]), shared=bool(room.get("everyone")))
    except (Failed, T.CacheError) as e:
        note(f"{m.cmid} surprise {type(e).__name__}")
        return
    if V.QUIET in body:
        note(f"{m.cmid} surprise quiet")
        return
    note(f"{m.cmid} surprise {deliver(m.conv, signed(m.conv, alias, body), 0).state}")


def turn(m: T.Message, since: float, state: dict, hand: Callable[[T.Message], None]) -> None:
    room = S.room_of(S.config(), m.conv)
    question = question_in(m, room, since, state["done"])
    if room is None or question is None:
        return
    S.answered(state, m.cmid)
    reply(m, question, room, state, hand)


def passed(m: T.Message, state: dict, hand: Callable[[T.Message], None]) -> None:
    """업무 모드가 받았다가 물음이라 돌려준 글 — 이미 받은 말로 적혀 있다."""
    room = S.room_of(S.config(), m.conv)
    if room and not m.deleted:
        reply(m, called(m.own, room["alias"]) or m.own, room, state, hand)


def reply(m: T.Message, question: str, room: dict, state: dict, hand: Callable[[T.Message], None]) -> None:
    try:
        answered = answer_one(m, question, room)
    except ItIsWork:
        note(f"{m.cmid} handed over")
        return hand(m)
    if answered and not room.get("calm") and not at_work(m.conv) and random.random() < SURPRISE_SHARE:
        surprise(m, room, state)
