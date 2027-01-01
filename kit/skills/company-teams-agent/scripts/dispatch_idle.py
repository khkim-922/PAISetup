"""방에 보낸 파견이 하루 넘게 답한 일이 없어 거둘 때인가를 가른다 — 주말은 안 세고, 「저절로 물러나기」 를 끈 파견은 안 거둔다. 읽기만 한다.

부르는 꼴::

    due(sheet, state)      # 거둘 때인가 — 켠 사람과의 1:1 채팅과 거기서 맡긴 대화는 늘 거짓이다
"""

from __future__ import annotations

import time
from datetime import datetime, timedelta

import dispatch_book as B
import dispatch_note as N
from dispatch_sheet import Sheet

IDLE = timedelta(days=1)
SATURDAY, WEEKEND = 5, timedelta(days=2)


def _last(sheet: Sheet, state: B.State) -> float:
    """마지막으로 답했거나 조건을 고친 때(초) — 방의 글은 번호가 곧 선 때(밀리초)다. 쉬게 두었다 다시 켠 파견은 켠 때부터 센다."""
    edited = time.mktime(time.strptime(sheet.log[-1][:16], "%Y-%m-%d %H:%M")) if sheet.log else 0
    return max(edited, *(at / 1000 for at in (state.since, *state.posts)))


def _until(last: float) -> float:
    """그때부터 평일로 하루가 차는 때(초)."""
    at = datetime.fromtimestamp(last)
    if at.weekday() >= SATURDAY:
        at = datetime(at.year, at.month, at.day) + timedelta(days=7 - at.weekday())
    end = at + IDLE
    return (end + WEEKEND if end.weekday() >= SATURDAY else end).timestamp()


def due(sheet: Sheet, state: B.State) -> bool:
    """할 말이나 여쭌 것이 남은 파견은 안 거둔다 — 켠 사람의 답을 기다리는 것도 그렇다."""
    if not sheet.retires or sheet.id == B.HUB or B.helps(sheet) or state.waits or state.running or state.asks or state.unsaid or time.time() < _until(_last(sheet, state)):
        return False
    return not N.waiting(sheet.id) and not any(x.running or x.waits for x in (B.State.of(helper.id) for helper in B.helpers_of(sheet.id)))
