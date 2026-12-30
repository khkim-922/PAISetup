"""회의 방에 선 통화 글에서 회의 하나를 읽는다 — 회의는 방과 날이다: 나갔다 다시 연 통화는 번호가 새로 서고 방은 같다.

부르는 꼴 — ``meeting(통화)`` 회의의 번호 · ``title(방)`` 회의의 제목 · ``going(방, 캐시)`` 그 방에 아직 끝나지 않은 통화가 있나 · ``NOT_WANTED`` 회의록을 안 받겠다고 제목에 다는 말.
"""

from __future__ import annotations

import contextlib

import agent_settings as S
import teams_cache as T
import teams_calls as K
from teams_shelf import shelf


NOT_WANTED = "[회의록 없음]"      # 제목에 이것이 든 회의는 기록도 안 켜고 회의록도 안 묻는다


def meeting(call: K.Call) -> str:
    return f"{call.room} {call.ended:%Y-%m-%d}"


def title(room: str) -> str:
    with contextlib.suppress(T.CacheError):
        if room in (rooms := shelf.read().rooms) and rooms[room].topic:
            return rooms[room].topic
    return S.called_room(room)


def going(room: str, cache: T.Cache) -> bool:
    """그 방에 아직 하고 있거나 전사가 설 통화가 있나 — 나갔다 다시 연 회의의 앞부분만으로 묻고 짓지 않는다."""
    return any(call.state in ("running", "pending") and not call.late for call in K.calls_in(room, cache.messages))
