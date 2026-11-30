"""기록 손의 콘솔과 시계 — 받는 글(`--in` 의 파일이나 표준 입력)을 글로 풀고(`secretary_base.decode`), 사람에게 할 줄을 표준 출력에 내고,
지금 때를 댄다."""

from __future__ import annotations

import pathlib
import sys
from collections.abc import Iterable
from datetime import datetime

from secretary_base import decode


def read_input(path: str | None) -> str:
    """`--in` 의 파일이나 표준 입력 — 바이트로 받아 `decode` 한다."""
    raw = pathlib.Path(path).read_bytes() if path else sys.stdin.buffer.read()
    return decode(raw)


def say(lines: Iterable[str]) -> None:
    """사람에게 할 줄들을 차례로 표준 출력에 낸다."""
    for line in lines:
        print(line)


def echo_input(text: str) -> None:
    """받은 손의 글을 줄마다 그대로 다시 낸다 — 파이프가 받아 가 사람에게 보일 글이 이것뿐이다."""
    say(text.splitlines())


def now() -> str:
    """지금 때 — 기록 · 안에 적는 꼴(초까지 · 시간대를 붙인 ISO)."""
    return datetime.now().astimezone().isoformat(timespec="seconds")

