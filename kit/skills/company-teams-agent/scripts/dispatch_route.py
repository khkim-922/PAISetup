"""글 하나가 어느 파견에게 가는지, 누구의 말인지 정한다 — 방의 사정(``Room``)만 보고, 파일도 망도 안 연다.

부르는 꼴::

    who = speaker(m, sheet)                     # MINE · MAKER · AGENT · OTHER — 이 PC 의 손이 켠 사람의 계정으로 올린 글인가는 부르는 쪽이 가른다(``Room.ours``)
    goes = goes_to(m, room)                     # ``Go(sheet, now)`` 들 — ``now`` 는 저를 부른 말이라 기다리지 않는다
    talks_with(before, sheets, posts)           # 켠 사람이 부르지 않고 이어 말해도 받을 파견의 id — 없으면 ""
    halts(m, room)                              # 「멈춰」 한마디로 멈출 파견들
    approver_of(m, room)                        # 켠 사람이 부르거나 답장하거나 이어서 말한 그 파견, 아니면 None — 승인은 이 말로만 받는다

보낸 이는 앱이 글에 적어 둔 계정으로 가른다 — 글의 말로는 안 가른다. 에이전트의 글만 앞의 표로도 안다: 등록 없이 켠 사람의 계정으로 말하던 옛 판의 글이 남아 있다.
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import NamedTuple

import agent_marks as M
import teams_cache as T
from dispatch_sheet import HEARS_ALL, OWNER, WORKING, Sheet

MINE, MAKER, AGENT, OTHER = "켠 사람", "제작자", "다른 에이전트", "동료"
STOP = "멈춰"
TRIM = " \t\r\n.!~?"


class Room(NamedTuple):
    sheets: list[Sheet]                   # 이 방에서 일하거나 승인을 기다리는 파견
    alias: str                            # 켠 사람의 에이전트를 부르는 이름
    ours: bool = False                    # 이 PC 의 손이 올린 글인가
    replies: str = ""                     # 답장을 건 글을 올린 파견의 id
    talking: str = ""                     # 켠 사람이 주고받는 참인 파견의 id(``talks_with``)
    helpers: Sequence[Sheet] = ()         # 이 방의 파견들이 뒤에 맡긴 대화 — 멈추라는 말만 듣는다
    helper: str = ""                      # 답장을 건 글이 맡긴 대화의 것이면 그 id. ``replies`` 는 그것을 맡긴 파견이다
    command: str = ""                     # 지휘소의 파견 id — 이 방이 에이전트와의 1:1 방일 때. 켠 사람이 적는 말이 다 부른 말이다


class Go(NamedTuple):
    sheet: Sheet
    now: bool


def from_agent(m: T.Message) -> bool:
    """사람의 계정으로 선 글이 아니면 앱이나 누구의 에이전트가 올린 것으로 본다 — 계정을 못 읽은 글도 그쪽이다: 사람의 말로 잘못 읽으면 에이전트끼리 끝없이 주고받는다."""
    return not (m.mine or m.by) or M.any_bot(m.own)


def _names(m: T.Message, name: str) -> bool:
    """사람이 이름으로 시작한 글은 부른 말로 친다 — 이름을 말하기만 한 것인가는 그 대화가 읽고 가른다. 다른 에이전트의 글은 느낌표가 있어야 한다: 서로의 이름을 적다가 끝없이 주고받는다."""
    if from_agent(m):
        return M.called(M.bare(m.own), name) is not None
    return M.called(m.own, name, unmarked=True) is not None or m.mine and M.typed(m.own, name) is not None


def speaker(m: T.Message, sheet: Sheet) -> str:
    if from_agent(m):
        return AGENT
    return MINE if m.mine else MAKER if m.by and m.by == sheet.maker_id else OTHER


def _hears(m: T.Message, sheet: Sheet, who: str) -> bool:
    """부르거나 답장을 걸었을 때 이 사람의 말을 듣나."""
    return who in (MINE, MAKER) or sheet.listens != OWNER


def _marked(m: T.Message, room: Room) -> list[Sheet]:
    """1:1 방에서 맡긴 대화를 부른 말인가 — 느낌표까지 적어야 한다: 이름이 다루는 자료라 「견적은 어떻게 됐어」 도 이름으로 시작한다. 그 대화의 글에 단 답장도 지휘소가 듣는다: 일하는 중이면 마칠 때까지 못 답한다."""
    return [x for x in room.sheets if M.called(M.bare(m.own), x.name) is not None]


def _called(m: T.Message, room: Room) -> list[Sheet]:
    if named := [x for x in room.sheets if _names(m, x.name)]:
        return [x for x in named if M.called(m.own, x.name, unmarked=True) is not None] or named      # 한 글자만 다른 이름이 곁에 있으면 바로 부른 쪽이다
    return [x for x in room.sheets if x.id == room.replies and speaker(m, x) != AGENT]


def goes_to(m: T.Message, room: Room) -> list[Go]:
    if room.ours or m.deleted or not (m.own.strip() or m.attached or m.boxed):
        return []
    if called := _marked(m, room) if room.command else _called(m, room):
        return [Go(x, True) for x in called if _hears(m, x, speaker(m, x))]
    if room.command:
        return [Go(x, True) for x in room.sheets if x.id == room.command and m.mine]
    if from_agent(m) or m.own.startswith(M.CALL) or m.mine and _names(m, room.alias):      # 다른 이의 말이거나 다른 이를 부른 말이다
        return []
    if m.mine and room.talking:
        return [Go(x, True) for x in room.sheets if x.id == room.talking]
    return [Go(x, False) for x in room.sheets if x.listens in HEARS_ALL]


def talks_with(before: list[T.Message], sheets: list[Sheet], posts: dict[int, str]) -> str:
    """``before`` 는 앞의 글들(오래된 것부터), ``posts`` 는 글 → 그 글을 올린 파견의 id. 다른 분이 말한 뒤에는 그분께 하는 말일 수 있어, 다시 부르거나 답장해야 잇는다."""
    for x in reversed(before):
        if got := posts.get(x.id) or next((s.id for s in sheets if x.mine and _names(x, s.name)), ""):
            return got
        if not (x.mine or from_agent(x)):
            return ""
    return ""


def approver_of(m: T.Message, room: Room) -> Sheet | None:
    return next((x.sheet for x in goes_to(m, room) if x.now), None) if m.mine else None


AI_SIDES = ("api", "copilot")      # 좁은 낱말로 고를 수 있는 전역 AI의 쪽


def ai_switch(m: T.Message, room: Room) -> str | None:
    """1:1 채팅에서 켠 사람이 좁은 낱말(``!이름 api`` · ``!이름 copilot``)로 전역 AI를 고르려 하나 — 고른 쪽, 아니면 ``None``. 이름 뒤의 말만 보고, 느낌표로 시작한 글에서만 받는다(끝에 붙은 이름은 ``called``가 되돌려 주지만 이름 뒤의 말이 아니다)."""
    if not (room.command and m.mine and room.alias and not room.ours and not m.deleted and not from_agent(m)):
        return None
    said = m.own.lstrip()
    if not said.startswith(M.CALL):
        return None
    rest = M.called(said, room.alias)
    word = rest.strip(TRIM) if rest is not None else ""
    return word if word in AI_SIDES else None


def halts(m: T.Message, room: Room) -> list[Sheet]:
    if room.ours or m.deleted or from_agent(m):
        return []
    called = [x for x in room.helpers if x.id == room.helper] or _called(m, room)
    said = next((x for s in called if (x := M.called(m.own, s.name, unmarked=True)) is not None or (x := M.typed(m.own, s.name)) is not None), m.own)
    if said.strip(TRIM) != STOP:
        return []
    whole = called or room.sheets
    helpers = [x for x in room.helpers if x.boss in {s.id for s in whole}]
    return [x for x in (*whole, *helpers) if x.state == WORKING and speaker(m, x) in (MINE, MAKER)]
