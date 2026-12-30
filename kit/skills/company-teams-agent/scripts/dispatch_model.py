"""세 앱의 모델과 노력 정도를 부르는 이름 — 기본으로 쓰는 모델은 맡기기 모델 표(agent-envelope 의 ``models.conf``) 한 곳에서 읽는다. 모델의 판 이름은 여기 안 적는다.

부르는 꼴::

    name = table(tool, weight)      # 이 자리(사내 · 사외)의 그 도구 · 그 무게(deep · errand)의 줄. 줄이 없거나 못 읽으면 ""
    name = newest(names, kin)       # 이름들 가운데 그 가문(「opus」 · 「luna」)의 가장 새것 — 없으면 ""
    got = last_ran(record, ran)     # 그 대화의 기록에서 마지막으로 돈 (모델, 노력 정도) — 아직 안 돌았으면 None. ``ran`` 은 앱마다의 사건 하나를 읽는 손
"""

from __future__ import annotations

import json
import pathlib
import re
from collections.abc import Callable, Iterable
from typing import Any

from app_choice import site  # 곁의 자리는 agent_beside 가 sys.path 에 넣었다
from model_table import BadTable, model_for

EFFORTS = ("low", "medium", "high", "xhigh", "max")      # 노력 정도 — 세 앱의 명령줄이 다 이 이름으로 받는다


def table(tool: str, weight: str) -> str:
    try:
        return model_for(tool, weight, site())
    except BadTable:
        return ""


def newest(names: Iterable[str], kin: str) -> str:
    found = [name for name in names if kin in name.split("-")]
    return max(found, key=lambda name: [int(n) for n in re.findall(r"\d+", name)], default="")

def last_ran(record: pathlib.Path | None, ran: Callable[[dict[str, Any]], tuple[str, str] | None]) -> tuple[str, str] | None:
    if record is None:
        return None
    for line in reversed(record.read_text(encoding="utf-8", errors="replace").splitlines()):
        if "ffort" not in line:
            continue
        try:
            event = json.loads(line)
        except ValueError:                   # 지금 쓰는 중이라 반만 선 끝줄
            continue
        if got := ran(event):
            return got
    return None
