"""방에 온 글 하나가 그 방의 일감 대화에 무엇인가를 가른다 — 남의 말인가, 시키는 말인가, 맡길 말인가, 부르지 않고 적은 말(「나에게 채팅」의 메모)도 듣나. 글자와 답장만 본다. 아무것도 바꾸지 않는다.

부르는 꼴::

    heard = meant(m, room, work, done, left)      # ``room`` 은 그 방의 설정, ``work`` 는 그 방이 지금 맡은 일(없으면 None), ``left`` 는 말 없이 놓아둔 앞의 일이 있나
    heard.what · heard.order · heard.m · heard.bare · heard.loose      # 아래의 갈래 · 짧은 말이면 그 뜻 · 부르는 말을 뗀 글 · 부르지 않고 적었나 · 부르는 말이 가운데에 섰나

사용자가 친 말만 일이 된다. 부르지 않고 적은 말을 어디까지 듣나는 방이 어떻게 열렸나로 갈린다.
- 켠 방 — 사용자가 켰으니 그 방에 적는 말을 다 듣는다
- 맡은 일(``work.handed``) — 채팅하다 넘어온 것이라, 방 사람에게 하는 말이 섞인다. 부른 말과 이 일의 글에 건 답장만 듣는다. 혼자 보는 방에는 섞일 사람이 없어 그냥 적은 말도 듣는다
이름을 부른 말은 어느 쪽이든 방을 맡은 대화가 다 받는다 — 가벼운 답이 가운데서 가르면 대화가 둘로 끊긴다. 시작할지 여쭌 참은 아직 맡기 전이라, 그 물음의 답만 받는다.
"""

from __future__ import annotations

from dataclasses import replace
from typing import NamedTuple

import agent_marks as M
import agent_settings as S
import agent_work_orders as O
import agent_work_pick as P
import teams_cache as T
import teams_rooms as R
import teams_send as D
from agent_answer import REPLY_ASK
from agent_home import rooms_of
from agent_work_room import MODE
from teams_shelf import shelf

OTHER, AGAIN, BEGIN, OURS, HAND, BACK, HINT = "other", "again", "begin", "ours", "hand", "back", "hint"
# 남의 것 · 이미 받은 것 · 업무 모드를 부르는 말 · 맡은 일에 하는 말 · 모델에 안 물어도 일감인 말 · 이 방의 앞의 일에 하는 말 · 멈추라는 말 같은데 부르지 않았다
SHORT = (O.END, O.STOP, O.STATUS)


class Meant(NamedTuple):
    what: str
    order: O.Order
    m: T.Message
    bare: bool = False
    loose: bool = False      # 업무 모드를 부르는 말이 글의 가운데에 섰나 — 물음일 수도 있어 뜻을 가려 듣는다


def meant(m: T.Message, room: dict, work, done: list[str], left: bool = False) -> Meant:
    alias = room["alias"]
    called = M.called(m.words, alias)
    order = O.order_of(m.words if called is None else called)
    begins = order.kind == O.START and called is not None
    loose = bool(called and not order.kind and m.mine and (work is None or work.handed) and O.named_in(called))
    names = S.names_of(m.conv, alias)
    said = replace(m, words=order.first if begins else m.words if called is None else called or (REPLY_ASK if m.quoted else ""))

    def it_is(what: str, bare: bool = False) -> Meant:
        return Meant(what, order, said, bare, loose)
    if m.cmid in done:
        return it_is(AGAIN)
    if m.at < room.get("since", 0) or m.deleted or not R.posted([m]) or M.by_bot(S.with_name(m), names):
        return it_is(OTHER)
    if begins:
        return it_is(BEGIN if m.mine or room.get("everyone") else OTHER)
    if not m.mine or D.by_hand(m.id) or (work and m.at < work.since) or (called is None and m.own.startswith(M.CALL)):      # 끝의 것은 다른 에이전트를 부른 말이다
        return it_is(OTHER)
    if loose:
        return it_is(BEGIN)
    if called is not None:
        return it_is(_called(m, order, work, left, names))
    if work and not work.handed:
        return it_is(OURS)
    return it_is(_bare(said, order, work, left, names), bare=True)


def _called(m: T.Message, order: O.Order, work, left: bool, names: list[str]) -> str:
    """이름을 부른 말 — 방을 맡은 대화가 없으면 또렷한 것만 여기서 듣고, 나머지는 가벼운 답이 물음인지 일감인지 가른다."""
    if work and not (order.kind or order.first or m.quoted or m.files or m.pictured):      # 이름만 불렀다
        return OTHER
    if work and (order.kind in SHORT or work.ending):      # 끝내기로 한 방의 새 물음은 채팅 모드의 것이다
        return OURS if order.kind in SHORT else HAND if m.files else OTHER
    if work and (work.asking != MODE or P.pick_of(order.first) or P.answers(order.first) or P.cued(order.first)):
        return OURS
    if left and _answers_work(m, names):
        return BACK
    return HAND if m.files or order.kind == O.STATUS and not m.quoted else OTHER


def _bare(m: T.Message, order: O.Order, work, left: bool, names: list[str]) -> str:
    if not m.words and not m.attached:
        return OTHER
    if work and work.alone or (work or left) and _answers_work(m, names):
        return OURS if work else BACK
    return HINT if work and (work.run and order.kind == O.STOP or order.kind == O.END) else OTHER


def _answers_work(m: T.Message, names: list[str]) -> bool:
    """맡은 일을 두고 에이전트가 올린 글에 건 답장인가."""
    if not m.quoted:
        return False
    preview = replace(m, at=m.quoted, words=m.preview)      # 원글을 못 찾으면 답장 상자의 미리보기로 본다
    try:
        there = rooms_of(m.conv)
        original = next((x for x in shelf.read().messages if x.conv in there and x.id == m.quoted), preview)
    except T.CacheError:
        original = preview
    return M.of_work(S.with_name(original), names)
