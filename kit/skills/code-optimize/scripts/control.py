"""심은 대조 하나의 꼴과 그 판정 — 손가락 · 도구를 부르는 조각이 ``CONTROLS`` 로 내고 입구가 표본 뿌리에 돌려 잰다.

받은 줄만 읽고 파일 · 프로세스에 닿지 않는다.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Callable

Verdict = Callable[[list[list[str]]], bool]


@dataclass
class Control:
    """심은 대조 하나 — 이름(왜 걸리나 · 왜 안 걸리나), 표본 뿌리(``fixtures/`` 아래 자리), 축이 낸 줄에 대는 판정, 기대는 표준 도구(그
    도구가 이 PC 에 없으면 대조는 「못 잼」이다)."""
    label: str
    fixture: str
    test: Verdict
    needs: str = ""


def row_with(kind: str, *parts: str) -> Verdict:
    """대조의 판정 — 갈래가 ``kind`` 인 줄 가운데 ``parts`` 가 저마다 어느 칸에든 글로 든 줄이 있나."""
    return lambda rows: any(r[0] == kind and all(any(p in c for c in r[1:]) for p in parts) for r in rows)


def no_rows(*kinds: str) -> Verdict:
    """대조의 판정 — 갈래가 ``kinds`` 인 줄이 하나도 없나(``kinds`` 가 비면 칸 줄 밖의 어떤 줄도)."""
    return lambda rows: not any(r[0] != "CELL" and (not kinds or r[0] in kinds) for r in rows)


def none_with(kind: str, *parts: str) -> Verdict:
    """대조의 판정 — 갈래가 ``kind`` 인 줄 가운데 ``parts`` 를 다 든 줄이 하나도 없나."""
    hit = row_with(kind, *parts)
    return lambda rows: not hit(rows)
