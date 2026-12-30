"""회의록이 어디까지 갔나를 얇은 층들에 적는다 — 물음 · 지은 것 · 그만두라는 말. 회의와 통화는 안 적는다: 방에 선 통화 글(``teams_calls``)이 원본이다.

    ASKS    통화의 번호 → {meeting, room, at 묻는 글의 id, state}      ``meeting`` 은 방과 날 — 나갔다 다시 연 통화가 물음 하나에 묶인다
    MADE    물음의 번호 → {state, calls 회의록에 든 통화, folder 회의록이 선 자리}
    RECORDS 제목과 시작 → {room, state, told, offered}  앞둔 회의에 자동 기록을 켰나(``dispatch_record``) — state 가 서면 그 회의는 다시 안 연다. 켰는데 told 가 없으면 아직 안 알렸다. offered 면 그 방에 보낼지 여쭸다(``dispatch_early``)
    WANTS   통화의 번호 → {room, day, since}    나만 받겠다고 하신 회의. 명령(``teams_ai.py minutes mine``)만 쓴다
    GIVEN   통화의 번호 → {asked 어느 말씀에, state}  그 회의의 끝(``dispatch_minutes_mine``) — 다시 말씀하시면 ``since`` 가 달라 다시 짓는다
    STOPS   방의 열쇠 → {since 그만두라고 하신 때}      명령(``teams_ai.py minutes <방 열쇠>``)만 쓴다 — 두 프로세스가 한 파일을 고치지 않는다

부르는 꼴::

    rows(ASKS)                          # 적은 차례 그대로
    put(ASKS, key, state=YES)           # 그 줄의 준 칸만 고친다 — 없던 줄이면 선다
    key_of(m) · room_known(m)           # 앞둔 회의(``teams_link.Ahead``)의 ``RECORDS`` 줄 · 그 줄이 든 방 열쇠 — 아직 못 읽었으면 ""
"""

from __future__ import annotations

import time

import agent_settings as S
import teams_link as L

ASKS, MADE, STOPS, RECORDS = "minutes-asks.json", "minutes-mails.json", "minutes-stops.json", "minutes-records.json"
WANTS, GIVEN = "minutes-wants.json", "minutes-given.json"
KEEP_S = 14 * 86400
ASKED, YES, NO, QUIET, UNREAD = "답을 기다린다", "지어 달라고 하셨다", "하지 말라고 하셨다", "답이 없었다", "답을 못 읽었다"
UNASKED, LOST = "방에 못 여쭸다", "전사가 없어 안 여쭸다"
WAITS, GAVE, NOT_GIVEN = "끝나기를 기다리거나 짓는 중", "1:1 채팅에 드렸다", "못 지어 까닭을 말씀드렸다"
BUILDING = "짓는 중"


def rows(layer: str) -> dict[str, dict]:
    return S.load(layer, {})


def put(layer: str, key: str, **cells) -> None:
    with S.HELD:
        kept = {k: v for k, v in rows(layer).items() if v["since"] > time.time() - KEEP_S}
        S.save(layer, {**kept, key: {"since": time.time(), **kept.get(key, {}), **cells}})


def key_of(m: L.Ahead) -> str:
    return f"{m.title} ({m.start:%Y-%m-%d %H:%M})"


def room_known(m: L.Ahead) -> str:
    return rows(RECORDS).get(key_of(m), {}).get("room", "")
