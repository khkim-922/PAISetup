"""내가 연 회의의 방에 시작 5 분 전부터 에이전트를 미리 들여 — 늦게 알았으면 회의 중에라도 — 회의 중에 그 방에 보내시거나 끝나고 회의록을 여쭐 때 들어오는 몇 분을 기다리지 않게 한다. 방에는 아무 말도 안 하고, 들어갔으면 그 방에서도 듣게 보낼지 켠 사람의 1:1 채팅에 회의마다 한 번 여쭙는다. 들어가는 일은 ``agent_stand`` 가 한다.

부르는 꼴::

    early = Early()
    early.tick(meetings)         # 지켜보는 판마다 — 곧 돌아온다. ``meetings`` 는 ``dispatch_record`` 가 읽은 회의들
    early.quiet()
    early.close()

방이 이 PC 의 Teams 에 아직 안 보이면 해 본 것으로 안 치고, 회의가 끝날 때까지 기다리다 보이는 대로 들어간다 — 회의를 잡기만 하고 아무도 안 연 방은 한참 안 보인다.
못 들어가도 켠 사람에게 안 알린다 — 그 방에서 말할 때 다시 들어가고, 까닭은 그때 간다. 남이 연 회의에는 보내시기 전에 안 들어간다.
"""

from __future__ import annotations

import functools
from datetime import datetime, timedelta

import agent_settings as S
import agent_stand as J
import dispatch_book as D
import dispatch_minutes_book as B
import teams_link as L
from agent_lines import Lines
from agent_voice import Voice
from dispatch_sheet import BACK
from teams_rooms import SELF_CHAT
from teams_shelf import shelf

EARLY = timedelta(minutes=5)      # 회의 시작보다 이만큼 앞서 들어간다
EACH = timedelta(minutes=2)       # 못 들어갔으면 다시 해 보는 틈
TRIES = 3
LOOK = timedelta(seconds=10)      # 방이 이 PC 의 Teams 에 섰나 보는 틈
LINE = "early"
# 방에서는 와 있는 것만 보여, 듣는 줄 알고 부르신다
OFFER = "「{title}」 회의 방에 들어가 있습니다. 아직 그 방의 글은 듣지 않습니다. 회의 중에 거기서 부르시려면 「응」이라고 해 주세요."


class Early:
    def __init__(self) -> None:
        self._voice, self._lines, self._tried = Voice(), Lines(S.note), {}      # 회의 → (해 본 수, 다음에 해 볼 때). 들어갔으면 TRIES

    def tick(self, meetings: list[L.Ahead]) -> None:
        now = datetime.now()
        if self._lines.busy(LINE):
            return
        for m in meetings:
            tried, after = self._tried.get(m, (0, m.start - EARLY))
            if tried < TRIES and after <= now < m.end and (room := _wanted(m)):
                if room not in shelf.read().rooms:
                    if m not in self._tried:
                        S.note("early waits — 회의 방이 이 PC 의 Teams 에 아직 안 보인다")
                    self._tried[m] = tried, now + LOOK
                    continue
                self._tried[m] = tried + 1, now + EACH
                self._lines.put(LINE, functools.partial(self._enters, m, room))

    def quiet(self) -> bool:
        return self._lines.quiet() and self._voice.quiet()

    def close(self) -> None:
        self._voice.close()

    def _enters(self, m: L.Ahead, room: str) -> None:
        if J.stand("", room).state == "there":
            self._tried[m] = TRIES, m.end
            self._offers(m, room)
        else:
            J.again("", room)      # 못 들어간 것을 남기면 곧 할 말까지 막힌다

    def _offers(self, m: L.Ahead, room: str) -> None:
        if B.rows(B.RECORDS)[B.key_of(m)].get("offered") or any(x.conv == room and x.state != BACK for x in D.every()):
            return
        B.put(B.RECORDS, B.key_of(m), offered=True)
        self._voice.say(SELF_CHAT, OFFER.format(title=m.title), wanted=lambda: datetime.now() < m.end)


def _wanted(m: L.Ahead) -> str:
    """들어갈 방 — 방 열쇠를 아직 모르거나 그 방이나 회의록을 끄셨으면 ""."""
    cfg, room = S.config(), B.room_known(m)
    return room if room and S.minutes_on(cfg) and S.room_of(cfg, room) else ""
