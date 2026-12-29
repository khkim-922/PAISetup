"""PC 의 창에서 하던 대화 하나의 꼴과, 그 기록 파일을 뒤에서부터 읽는 법 — 두 도구의 손가락(``agent_window_claude`` · ``agent_window_copilot``)이 함께 쓴다. 기록은 읽기만 한다.

부르는 꼴::

    lines = tail(path, most)                    # 파일의 뒤 ``most`` 바이트에 든 온전한 줄들
    steps = lately(path, first, most, read)     # 사람이 친 끝의 말 몇 개가 들 때까지 뒤를 넓혀 ``read`` 로 읽은 걸음들
    files = recent(paths)                       # 요 며칠 움직인 기록을 나중 것부터
    Asked(글) · Said(글) · Did(도구, 받은 값)      # 기록에서 읽은 걸음 하나

기록의 꼴은 두 도구가 약속한 것이 아니다 — 못 읽는 줄은 지나치고, 다 못 읽으면 그 대화가 목록에서 빠진다.
"""

from __future__ import annotations

import json
import os
import pathlib
import time
from collections.abc import Callable, Iterable
from datetime import datetime
from typing import Any, NamedTuple

DAYS = 7                      # 이보다 오래 안 움직인 대화는 「아까 시킨 일」이 아니다
WORKING, WAITS, DONE, CUT = "일하는 중", "사람을 기다리는 중", "마지막 말에 답을 마쳤다", "답을 마치지 못한 채 멈춰 있다"
ASKED_LEAST = 3               # 어디까지 됐나를 볼 때 거슬러 올라갈 사람의 말 수
JUST_S = 120                  # 창의 상태를 못 읽을 때, 이 안에 움직였으면 일하는 중으로 본다
AS_WAS = "-"                 # 모델의 이름을 안 댄다 — 그 대화가 고른 것이 그대로 쓰인다
LIVE = (WORKING, WAITS)       # 창이 그 일을 아직 쥐고 있다


class Window(NamedTuple):
    tool: str                 # 어느 도구의 대화인가 — ``agent_work_tool.TOOLS`` 의 이름
    session: str
    path: pathlib.Path
    title: str
    where: str                # 사람이 어디서 연 창인가
    folder: str
    at: float                 # 마지막으로 말이나 일이 있던 때(초)
    state: str
    waits: str = ""           # 사람의 무엇을 기다리나
    size: int = 0             # 이어 갈 때 다시 읽을 토큰 — 모르면 0
    model: str = AS_WAS       # 그 창이 마지막으로 쓴 모델
    mailbox: str = ""         # 지금 떠 있는 그 창에 다른 대화가 말을 보낼 때 대는 이름 — 떠 있지 않거나 말을 못 받는 도구면 ""

    @property
    def key(self) -> str:
        return self.session[:8]


class Asked(NamedTuple):
    text: str


class Said(NamedTuple):
    text: str


class Did(NamedTuple):
    name: str
    given: Any


Step = Asked | Said | Did


def unanswered(idle: bool, at: float) -> str:
    """답을 못 마친 대화의 상태 — 창이 쉰다고 적지 않았는데(``idle``) 방금까지 움직였으면 아직 하는 중으로 본다."""
    return WORKING if not idle and time.time() - at < JUST_S else CUT


def recent(paths: Iterable[pathlib.Path]) -> list[pathlib.Path]:
    since, seen = time.time() - DAYS * 86400, []
    for path in paths:
        try:
            at = path.stat().st_mtime
        except OSError:                # 훑는 사이 지워졌다
            continue
        if at >= since:
            seen.append((at, path))
    return [path for _, path in sorted(seen, reverse=True, key=lambda x: x[0])]


def head(path: pathlib.Path, most: int) -> list[bytes]:
    with open(path, "rb") as f:
        got = f.read(most)
    return got.split(b"\n")[:None if len(got) < most else -1]


def tail(path: pathlib.Path, most: int) -> list[bytes]:
    with open(path, "rb") as f:
        size = f.seek(0, os.SEEK_END)
        f.seek(max(0, size - most))
        lines = f.read().split(b"\n")
    return lines if size <= most else lines[1:]


def lately(path: pathlib.Path, first: int, most: int, read: Callable[[list[bytes]], list[Step]]) -> list[Step]:
    while True:
        got = read(tail(path, first))
        if sum(isinstance(x, Asked) for x in got) >= ASKED_LEAST or first >= min(most, path.stat().st_size):
            return got
        first *= 4


def event(line: bytes) -> dict[str, Any]:
    try:
        got = json.loads(line)
    except ValueError:                 # 막 적히는 중인 끝 줄
        return {}
    return got if isinstance(got, dict) else {}


def seconds(stamp: Any) -> float:
    """기록의 때(``2026-12-26T01:02:03.456Z``) → 초. 못 읽으면 0."""
    try:
        return datetime.fromisoformat(str(stamp).replace("Z", "+00:00")).timestamp()
    except ValueError:
        return 0.0
