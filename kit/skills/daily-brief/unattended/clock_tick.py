"""시계 한 판을 열고 닫는다 — 앞 판이 아직 돌면 그만두고, 그날 장부를 못 읽었으면 쉬고, 회사 메일 손이나 메일함 스캔이 없으면 그렇다고 알리며, 판 안에서 할 일의 차례는 `clock_round` 가 든다. 작업 스케줄러가 부르는 `clock.py tick`
이다. 손 · 스캔이 없어도 판은 돈다 — 보고 창의 누름 거두기는 그 둘 없이도 선다."""

from __future__ import annotations

import pathlib

import clock as tm
import clock_round as R
import day_book as B
import scan_door as D
import unattended_const as C
from unattended_const import EXIT_OK, EXIT_STOPPED
import store_base as st
from oslock import OsLock

NO_HAND = "[시계 — {missing}]"
NO_SCAN = "[시계 — 메일함 스캔 스킬(mailbox-scan)을 못 찾았다: {path} — 보고 시각에 메일함을 못 읽는다]"
DAY_UNREAD = "[보고 예약 — 그날 장부를 그 순간 못 읽었다({why}) — 이 판은 쉬고 다음 확인에 다시 본다]"


def tick(home: pathlib.Path, hand: pathlib.Path) -> int:
    """시계 한 판 — 잠금을 못 쥐면 아무것도 안 내고 0. 이 판의 때를 먼저 적는다(창의 `seen`) — 앞 판의 때는 덮기 전에 읽어 판에 준다: 앞 판 뒤에 선
    스캔의 답만 새 답이다."""
    home.mkdir(parents=True, exist_ok=True)
    lock = OsLock(home / C.CLOCK_LOCK_FILE)
    if not lock.take():
        return EXIT_OK
    try:
        at = tm.utc_now()
        try:
            day = B.load(home)
        except st.Unreadable as exc:
            print(DAY_UNREAD.format(why=exc))
            return EXIT_STOPPED
        since = tm.parse(B.clock_at(home))
        B.save(home, day, at)
        missing = parts_missing(hand)
        day, lines = R.round_lines(day, home, hand, at, since)
        B.save(home, day, at)
        for line in [*missing, *([lines] if lines else [])]:
            print(line)
        return EXIT_STOPPED if missing else EXIT_OK
    finally:
        lock.release()


def parts_missing(hand: pathlib.Path) -> list[str]:
    """판이 기대는 것 가운데 없는 것의 줄 — 회사 메일 손(`--hand`) · 곁의 메일함 스캔. 다 있으면 빈 것."""
    _, missing = D.mail_hand(str(hand))
    return ([NO_HAND.format(missing=missing)] if missing else []) + ([NO_SCAN.format(path=D.SCAN)] if not D.SCAN.is_file() else [])
