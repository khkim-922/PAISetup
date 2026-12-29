"""보고 창 곁에서 누름을 받는 프로그램이 업데이트 앞의 코드로 돌고 있으면 찾아 끝낸다 — 그 프로그램이 뜰 때 기록 첫 줄에 적은 코드의 지문을 지금 깔린 코드의 것과 견준다. 손은 보고 창이 열려 있는 내내 살아, 그 사이 업데이트가 파일을 갈아도 뜰 때의
코드로 새 창의 누름을 받는다.

    line = first_line(os.getpid(), edition())    # 손의 기록 첫 줄
    gone = retire(기록 파일)                      # 옛 판의 손이면 끝낸다 — 끝냈으면 참

파일의 고친 때로는 못 가린다 — 설치가 놓는 파일은 짐을 지은 때를 그대로 들고 온다.
"""

from __future__ import annotations

import datetime as dt
import hashlib
import pathlib
import re

import clock as T
from proc_life import end_process, process_born

SKILL = pathlib.Path(__file__).resolve().parent.parent
FIRST = re.compile(r"(\S+) 떴다 — pid (\d+)(?: · 판 ([0-9a-f]+))?$")   # 판이 없는 줄은 지문을 안 적던 판의 손이다
FILETIME_ZERO = dt.datetime(1601, 1, 1, tzinfo=dt.timezone.utc)
BORN_WITHIN_S = 60                              # 프로세스가 뜬 때와 그 첫 줄의 때가 이만큼 안이면 그 줄을 적은 프로세스다 — 바쁜 PC 에서 파이썬이 서는 사이
END_WAIT_S = 5  # 옛 판의 손을 끝낸 뒤 정말 끝나기를 기다리는 시한(초)


def edition() -> str:
    """지금 깔린 코드의 지문 — 이 스킬의 파이썬 파일 전부에서."""
    seen = hashlib.sha256()
    for path in sorted([*SKILL.glob("scripts/*.py"), *SKILL.glob("unattended/*.py")]):
        seen.update(path.name.encode("utf-8") + b"\0" + path.read_bytes() + b"\0")
    return seen.hexdigest()[:12]


def first_line(pid: int, made: str) -> str:
    return f"떴다 — pid {pid} · 판 {made}"


def retire(record: pathlib.Path) -> bool:
    """도는 손이 지금 깔린 코드와 다른 판이면 끝낸다 — 끝냈으면 참. 기록을 못 읽거나 그 번호가 그 손인지 모르면 두고 거짓이다."""
    try:
        said = FIRST.match(record.read_text(encoding="utf-8").partition("\n")[0])
        if said is None or said[3] == edition():
            return False
    except (OSError, UnicodeDecodeError):
        return False
    pid, at = int(said[2]), T.parse(said[1])
    born = process_born(pid)
    if born is None or at is None:
        return False
    late = (at - FILETIME_ZERO).total_seconds() - born / 10_000_000
    return -1 <= late <= BORN_WITHIN_S and end_process(pid, born, END_WAIT_S)
