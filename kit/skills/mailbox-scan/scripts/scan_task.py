"""스캔 예약 — 작업 하나(`TASK_NAME`)가 몇 분마다 `scan.py run` 을 창 없이(pythonw) 부르게 정의를 짓고, 걸린 정의를 되읽는다. 정의의 틀과
schtasks · PowerShell 을 띄우고 그 출력을 푸는 몸은 곁의 `task_base` 가 든다(일일 보고의 시계 작업과 같은 몸이다).

예약은 사용자가 켤 때만 선다(`scan.py register`). 작업 정의의 각 칸이 왜 그 값인가는 `references/DESIGN.md` 「스캔 예약」이 든다.

    xml = task_xml(every=분, full_every=분, hand=경로, scan_py=경로)               # 등록할 정의(UTF-16 으로 쓴다 — schtasks /XML 이 그 꼴을 받는다)
"""

from __future__ import annotations

import pathlib
from datetime import datetime, timedelta

from scan_const import TASK_TIME_LIMIT_MIN
from task_base import SCAN_LOGON_DELAY_MIN, definition

TASK_NAME = r"\mail-secretary\mailbox-scan"     # 사용자 폴더와 같은 이름의 작업 폴더에 일일 보고의 시계(daily-brief)와 나란히 선다 — 설치의
                                                # 걷어내기도 이 이름을 지운다
FIRST_DELAY_MIN = 1                             # 등록한 뒤 첫 판까지

# 켠 예약의 설명 — 작업 스케줄러 화면에 보인다
DESCRIPTION = "메일함 스캔 — 사용자가 켠 예약: {every}분마다 사내 메일함을 읽어 새 메일과 바뀜을 사용자 폴더에 적는다(메일함은 안 바꾸고 스스로 로그인하지 않는다)"

# 작업이 부르는 명령의 인자 — 손의 자리를 명령줄에 굳힌다(작업은 대화의 환경변수를 안 물려받는다). 사용자 PC 의 작업 정의에 굳는 글이라
# 바꾸면 이미 건 PC 의 작업은 옛 꼴로 남는다
RUN_ARGUMENTS = '-X utf8 -I "{scan_py}" run --hand "{hand}" --full-every {full_every}'


def task_xml(*, every: int, full_every: int, hand: pathlib.Path, scan_py: pathlib.Path) -> str:
    """등록할 작업 정의(XML) — 바탕의 틀(`task_base.definition`)에 켠 예약의 설명 · 주기 · 손 · 입구를 채운다."""
    return definition(description=DESCRIPTION.format(every=every), every=every, start=datetime.now() + timedelta(minutes=FIRST_DELAY_MIN),
                      logon_delay=SCAN_LOGON_DELAY_MIN, limit=TASK_TIME_LIMIT_MIN,
                      arguments=RUN_ARGUMENTS.format(scan_py=scan_py, hand=hand, full_every=full_every), workdir=scan_py.parent)
