"""오늘 어느 시각의 보고를 살펴봤고 띄웠고 로그인했나를 그날 장부에 적고 읽는다 — 날이 바뀌면 새로 열어 어제 건너뛴 보고를 다음 보고가 말하게 넘기고, 다음 보고가 몇 시인지도 여기서 고른다. 파일은 사용자 폴더의 `daily-brief-day.json` 이고
쓰는 자리는 여기 하나다.

    day = load(folder)                       # 적힌 장부(지난날 것일 수 있다) — 없거나 글이 깨졌으면 {} · 그 순간 못 읽으면 `st.Unreadable`
    day = load_or_none(folder)               # 보이기만 하는 쪽 — 그 순간 못 읽으면 None
    save(folder, day, at)                    # 장부와 이 판의 때를 바꿔 끼워 쓴다 — 못 쓰면 OSError
    day = today(day, folder, at, setting)    # 오늘 장부 — 날이 바뀌었으면 지난날 건너뛴 칸의 줄(`before`)을 든 새것
    slot = slot_of(day, t)                   # 그 시각의 칸 — 없으면 만든다
    lines = told_lines(folder, day, times, at, setting)   # 이 판에 띄우는 보고가 말할 줄
"""

from __future__ import annotations

import pathlib
from datetime import datetime, timedelta
from typing import Any

import clock as tm
import store_base as st
import unattended_const as C
from brief_kinds import SETTLED
from brief_slots import noon_of, on_day, seoul_date, windows
from brief_state import slot_state, untold
from brief_words import dated_lines, told_words


# ── 파일 ────────────────────────────────────────────────────────────────────────

def load(folder: pathlib.Path) -> dict[str, Any]:
    """적힌 장부. ⚠ 그 순간 못 읽은 것(`st.Unreadable`)을 빈 것으로 읽어 쓰면 그날 띄운 칸을 잃어 같은 시각을 다시 띄운다."""
    try:
        data = st.read_json(folder / C.DAY_FILE) or {}
    except st.Unreadable as exc:
        if not exc.broken:
            raise
        data = {}
    return {k: v for k, v in data.items() if k != C.CLOCK_AT}


def load_or_none(folder: pathlib.Path) -> dict[str, Any] | None:
    """보이기만 하는 쪽의 장부 — 그 순간 못 읽었으면 None."""
    try:
        return load(folder)
    except st.Unreadable:
        return None


def save(folder: pathlib.Path, day: dict[str, Any], at: datetime) -> None:
    """장부와 이 판의 때를 한 장으로 바꿔 끼워 쓴다. 못 쓰면 OSError."""
    st.write_json(folder / C.DAY_FILE, {**day, C.CLOCK_AT: tm.utc_stamp(at)})


def clock_at(folder: pathlib.Path) -> str:
    """시계의 마지막 판 때 — 없거나 못 읽으면 ""."""
    try:
        return str((st.read_json(folder / C.DAY_FILE) or {}).get(C.CLOCK_AT) or "")
    except st.Unreadable:
        return ""


# ── 그날 ────────────────────────────────────────────────────────────────────────

def today(day: dict[str, Any], folder: pathlib.Path, at: datetime, setting: dict[str, Any]) -> dict[str, Any]:
    """`at` 의 서울 날짜의 장부 — 적힌 장부(`day`)가 그날 것이면 그대로, 아니면 지난날 보고 없이 끝난 칸의 줄(`before`)을 든 새 장부."""
    if day.get("date") == seoul_date(at):
        return day
    before = yesterday_lines(folder, day, setting)
    return {"date": seoul_date(at), "slots": {}, "login": None, **({"before": before} if before else {})}


def yesterday_lines(folder: pathlib.Path, old: dict[str, Any], setting: dict[str, Any]) -> list[str]:
    """지난날 장부에서 보고 없이 끝난 칸의 줄 — 그날이 다 끝난 때(자정)로 재고 줄마다 그날을 단다. 날을 못 읽으면 빈 것."""
    noon = noon_of(old.get("date"))
    if noon is None:
        return []
    midnight = on_day("00:00", noon) + timedelta(days=1)   # 자정까지 기다린 칸도 끝난 때
    told = untold(folder, {**old, "before": []}, setting["times"], noon, midnight, setting)
    return dated_lines(f"{noon.month}/{noon.day}", told_words(told, []))


def told_lines(folder: pathlib.Path, day: dict[str, Any], times: list[str], at: datetime, setting: dict[str, Any]) -> list[str]:
    """이 판에 띄우는 보고가 말할 줄 — 마지막 보고 뒤 건너뛴 칸 · 글 없이 끝난 칸 · 못 띄운 칸 · 지난날 줄 · 못 간 메일."""
    return told_words(untold(folder, day, times, at, setting=setting), day.get("before") or [])


# ── 칸 ──────────────────────────────────────────────────────────────────────────

def slot_of(day: dict[str, Any], t: str) -> dict[str, Any]:
    """그날 장부의 그 시각 칸 — 없으면 빈 칸을 만들어 넣는다."""
    return day.setdefault("slots", {}).setdefault(t, {"tries": [], "launched": None})


def next_slot(setting: dict[str, Any], folder: pathlib.Path, at: datetime) -> str | None:
    """다음 사람 없는 보고의 시각 — 오늘 아직 안 띄운 칸 가운데 끝나지 않은 첫 것. 없으면 None. 장부를 그 순간 못 읽으면 안 띄운 것으로 본다."""
    times = setting["times"]
    day = today(load_or_none(folder) or {}, folder, at, setting)
    for order, (t, _, _, end) in enumerate(windows(times, at)):
        if at < end and slot_state(day, times, order, at, at, setting, folder).state not in SETTLED:
            return t
    return None
