"""오늘의 회사 일정에 못 보던 회의가 섰나 — 손으로 잡아 그날 하는 회의를, 웹 Teams 를 열지 않고 알아챈다. 평일 낮에만 본다. 읽는 일은 일일 보고의 ``company`` 가 한다.

부르는 꼴::

    today = Today()
    today.due()        # 볼 때가 됐나 — 망을 안 쓴다
    today.fresh()      # 회사 일정을 읽는다(몇 초). 지난번에 없던 회의나 옮긴 회의가 있으면 참 — 처음 읽은 것은 다 새것이다

회사 일정은 누가 연 회의인지와 채팅방을 안 댄다 — 그것은 웹 Teams 를 여는 ``dispatch_record`` 가 읽는다.
"""

from __future__ import annotations

import time
from datetime import datetime

import agent_settings as S
from cli import Stop
from company import my_events

EACH_S = 15 * 60
AGAIN_S = 3600                 # 못 읽었으면 이만큼 쉰다 — 로그인이 빠진 동안 볼 때마다 로그인을 다시 하지 않는다
FIRST_HOUR, LAST_HOUR = 7, 19
READ_S = 60


class Today:
    def __init__(self) -> None:
        self._next, self._seen = 0.0, set()

    def due(self) -> bool:
        now = datetime.now()
        return time.time() >= self._next and now.weekday() < 5 and FIRST_HOUR <= now.hour < LAST_HOUR

    def fresh(self) -> bool:
        began, day = time.monotonic(), datetime.now().date()
        self._next = time.time() + EACH_S
        try:
            events, lost = my_events(day, day, began + READ_S)
        except Stop as stop:
            self._next = time.time() + AGAIN_S
            S.note(f"today {stop.line[:200]}")
            return False
        rows = {(e["title"], e["start"], e["end"]) for e in events if e.get("calendar")}      # 이름이 달린 것이 기본 일정함 밖, 곧 Teams 의 줄이다
        new, self._seen = rows - self._seen, self._seen | rows
        if new or lost:
            S.note(f"today new {len(new)} in {time.monotonic() - began:.1f}s {lost[:150]}".rstrip())
        return bool(new)
