"""「보고 예약 어떻게 돼 있어」의 답을 차례로 엮는다 — 걸린 시각과 앱 · 이메일 보고 · 경고 · 지난날 건너뛴 보고 · 오늘 한 로그인과 돌려준 로그인 · 시각마다 오늘 보고가 어떻게 됐나이고, 줄의 말은 `brief_words` 가 짓는다.

    lines = describe(day, folder, at, task)      # `day` — 적힌 그날 장부(None 은 그 순간 못 읽었다) · `task` — 시계 작업이 걸렸나(None 은 안 물었다)
"""

from __future__ import annotations

import pathlib
from datetime import datetime
from typing import Any

import clock as tm
from brief_schedule import away_of, cli_of, load
from brief_slots import first_tight, windows
from brief_state import day_logins, skip_cause, slot_login, slot_mail, slot_state, status_state
from day_book import today
from launch_base import line_now
from loan import status_lines as give_back_lines
from brief_words import day_lines, head_lines, room_words, slot_line, slot_status_line, unset_lines
import prefs_file as PF


def declined(folder: pathlib.Path) -> bool:
    """사용자가 처음 보고 때 아침 보고를 마다하셨나 — 보고 맞춤 파일(`prefs_file`)의 「걸지 않기로 하신 것」. 파일을 못 읽으면 거짓이다 —
    보이기만 하는 읽기라 빈 것으로 읽고, 여쭙는 쪽이 사람에게 되묻는 길이라 덜 해롭다."""
    return bool(PF.read(folder).declined)


def describe(day: dict[str, Any] | None, folder: pathlib.Path, at: datetime, task: bool | None = None) -> list[str]:
    """status 가 말할 줄을 엮는다 — 걸었나 · 머리 줄 · 그날 장부 줄 · 시각마다 오늘 어떻게 됐나. `task` 가 False 면 시계 작업이 안 걸렸다
    (None 은 안 물었다)."""
    setting, problem = load(folder)
    if setting is None:
        return unset_lines(problem, declined(folder))
    times = setting["times"]
    lines = head_lines(times, *line_now(folder, cli_of(setting)), away_of(setting), windows(times, tm.utc_now()), task, room_words(first_tight(times)))
    day = today(day or {}, folder, at, setting)
    when = tm.seoul(at, "%m/%d")
    lines += day_lines(day.get("before") or [], day_logins(day), when)
    lines += give_back_lines(day, folder, at, times, when)
    for order, (t, _, _, end) in enumerate(windows(times, at)):
        v = slot_state(day, times, order, at, at, setting, folder)
        line = slot_line(v, status_state(v, task, at), skip_cause(v.slot), slot_login(day, v.slot, order))
        lines.append(slot_status_line(when, t, line, slot_mail(v, at), end, at))
    return lines
