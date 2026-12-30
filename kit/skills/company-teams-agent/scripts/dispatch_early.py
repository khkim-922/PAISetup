"""내가 연 앞둔 회의의 방에 시작 5 분 전부터 에이전트를 미리 들여, 회의 중에 부르시거나 끝나고 회의록을 여쭐 때 들어오는 몇 분을 기다리지 않게 한다. 방에는 아무 말도 안 한다. 들어가는 일은 ``agent_stand`` 가 한다.

부르는 꼴::

    early = Early()
    early.tick(meetings)         # 지켜보는 판마다 — 곧 돌아온다. ``meetings`` 는 ``dispatch_record`` 가 읽은 앞둔 회의들
    early.quiet()

못 들어가도 켠 사람에게 안 알린다 — 그 방에서 말할 때 다시 들어가고, 까닭은 그때 간다. 남이 연 회의에는 부르시기 전에 안 들어간다.
"""

from __future__ import annotations

import functools
from datetime import datetime, timedelta

import agent_settings as S
import agent_stand as J
import teams_link as L
from agent_lines import Lines
from dispatch_record import room_known

EARLY = timedelta(minutes=5)      # 회의 시작보다 이만큼 앞서 들어간다
EACH = timedelta(minutes=2)       # 못 들어갔으면 다시 해 보는 틈
TRIES = 3
LINE = "early"


class Early:
    def __init__(self) -> None:
        self._lines, self._tried = Lines(S.note), {}      # 회의 → 해 본 수. 들어갔으면 TRIES

    def tick(self, meetings: list[L.Ahead]) -> None:
        now = datetime.now()
        if self._lines.busy(LINE):
            return
        for m in meetings:
            tried = self._tried.get(m, 0)
            if tried < TRIES and m.start - EARLY + tried * EACH <= now < m.end and (room := _wanted(m)):
                self._tried[m] = tried + 1
                self._lines.put(LINE, functools.partial(self._enters, m, room))

    def quiet(self) -> bool:
        return self._lines.quiet()

    def _enters(self, m: L.Ahead, room: str) -> None:
        if J.stand("", room).state == "there":
            self._tried[m] = TRIES
        else:
            J.again("", room)      # 못 들어간 것을 남기면 곧 할 말까지 막힌다


def _wanted(m: L.Ahead) -> str:
    """들어갈 방 — 방 열쇠를 아직 모르거나 그 방이나 회의록을 끄셨으면 ""."""
    cfg, room = S.config(), room_known(m)
    return room if room and S.minutes_on(cfg) and S.room_of(cfg, room) else ""
