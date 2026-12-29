"""글 하나가 어느 파견에게 가는지, 누구의 말인지 정한다 — 방의 사정(``Room``)만 보고, 파일도 망도 안 연다.

부르는 꼴::

    who = speaker(m, sheet)                     # MINE · MAKER · AGENT · OTHER — 이 PC 의 손이 켠 사람의 계정으로 올린 글인가는 부르는 쪽이 가른다(``Room.ours``)
    goes = goes_to(m, room)                     # ``Go(sheet, now)`` 들 — ``now`` 는 저를 부른 말이라 기다리지 않는다
    calls_no_one(m, room)                       # 아무도 안 보낸 방에서 켠 사람의 에이전트를 부른 글인가
    halts(m, room)                              # 「멈춰」 한마디로 멈출 파견들

보낸 이는 앱이 글에 적어 둔 계정으로 가른다 — 글의 말로는 안 가른다.
"""

from __future__ import annotations

from typing import NamedTuple

import agent_marks as M
import teams_cache as T
from dispatch_sheet import CALLED, EVERYONE, WORKING, Sheet

MINE, MAKER, AGENT, OTHER = "켠 사람", "제작자", "다른 에이전트", "동료"
STOP = "멈춰"
TRIM = " \t\r\n.!~?"


class Room(NamedTuple):
    sheets: list[Sheet]                   # 이 방에서 일하는 파견
    alias: str                            # 켠 사람의 에이전트를 부르는 이름
    ours: bool = False                    # 이 PC 의 손이 올린 글인가
    alone: bool = False                   # 에이전트와의 1:1 방인가 — 적는 말이 다 부른 말이다
    replies: str = ""                     # 답장을 건 글을 올린 파견의 id
    command: str = ""                     # 지휘소의 파견 id — 이 방이 지휘소일 때
    follows: bool = False                 # 바로 앞 글이 에이전트의 것인가(「나에게 채팅」)


class Go(NamedTuple):
    sheet: Sheet
    now: bool


def _names(m: T.Message, name: str) -> bool:
    """사람이 이름으로 시작한 글은 부른 말로 친다 — 이름을 말하기만 한 것인가는 그 대화가 읽고 가른다. 다른 에이전트의 글은 느낌표가 있어야 한다: 서로의 이름을 적다가 끝없이 주고받는다."""
    if M.any_bot(m.own):
        return M.called(M.bare(m.own), name) is not None
    return M.called(m.own, name, unmarked=True) is not None or m.mine and M.typed(m.own, name) is not None


def speaker(m: T.Message, sheet: Sheet) -> str:
    if M.any_bot(m.own):
        return AGENT
    return MINE if m.mine else MAKER if m.by and m.by == sheet.maker_id else OTHER


def _hears(m: T.Message, sheet: Sheet, who: str) -> bool:
    """부르거나 답장을 걸었을 때 이 사람의 말을 듣나."""
    return who in (MINE, MAKER) or sheet.listens in (EVERYONE, CALLED)


def _called(m: T.Message, room: Room) -> list[Sheet]:
    if named := [x for x in room.sheets if _names(m, x.name)]:
        return named
    return [x for x in room.sheets if x.id == room.replies and speaker(m, x) != AGENT]


def goes_to(m: T.Message, room: Room) -> list[Go]:
    if room.ours or m.deleted or not (m.own.strip() or m.attached or m.boxed):
        return []
    if called := _called(m, room):
        return [Go(x, True) for x in called if (who := speaker(m, x)) and _hears(m, x, who)]
    if M.any_bot(m.own) or m.own.startswith(M.CALL):              # 다른 이의 말이거나 다른 이를 부른 말이다
        return [Go(x, True) for x in room.sheets if x.id == room.command and room.alone and m.mine]
    if room.command:
        return [Go(x, True) for x in room.sheets if x.id == room.command and m.mine and (room.alone or room.follows)]
    return [Go(x, x.listens != EVERYONE) for x in room.sheets if x.listens == EVERYONE or x.listens not in (EVERYONE, CALLED) and m.mine]


def calls_no_one(m: T.Message, room: Room) -> bool:
    """켠 사람의 에이전트를 불렀는데 들을 파견이 없다 — 다른 분은 느낌표까지 적어야 부른 것이다: 읽고 가를 대화가 아직 없다."""
    if room.ours or m.deleted or M.any_bot(m.own) or goes_to(m, room):
        return False
    return any(_names(m, name) if m.mine else M.called(m.own, name) is not None for name in (room.alias, *(x.name for x in room.sheets)))


def halts(m: T.Message, room: Room) -> list[Sheet]:
    if room.ours or m.deleted or M.any_bot(m.own):
        return []
    called = _called(m, room)
    said = next((x for s in called if (x := M.called(m.own, s.name, unmarked=True)) is not None or (x := M.typed(m.own, s.name)) is not None), m.own)
    if said.strip(TRIM) != STOP:
        return []
    return [x for x in called or room.sheets if x.state == WORKING and speaker(m, x) in (MINE, MAKER)]
