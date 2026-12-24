"""쓰는 앱 — 일일 보고가 Copilot 으로 하나 Claude 로 하나를 바꾼다. 보고 창의 누름(창 곁의 손 · 시계 판)과 대화(`clock.py copilot`)가 함께 쓰는 한
자리다. 값은 시각표와 따로 사는 파일 하나(`app_choice.choice`)라 보고를 안 걸었어도 바뀐다. 읽는 자는 바탕의 `app_choice.wanted` 하나다.

    said, refused = apply_app(folder, on, chosen)       # on — Copilot 인가
"""

from __future__ import annotations

import pathlib
from datetime import datetime
from typing import Any

import app_choice as AC
import unattended_const as C
from brief_schedule import cli_of, follow_switch, load
from launch_base import pick_cli


def kind_of(on: bool) -> str:
    """스위치의 값 → 앱의 갈래."""
    return C.CLI_COPILOT if on else C.CLI_CLAUDE


def app_now(on: bool) -> str:
    """지금 어느 앱인가의 한 구절 — 거절할 때마다 함께 댄다."""
    return f"지금은 {C.APP_NAMES[kind_of(on)]} 로 합니다"


def app_words(on: bool) -> str:
    """바꾼 뒤의 말."""
    return f"{C.APP_NAMES[kind_of(on)]} 로 바꿨습니다 — 다음 아침 보고 · 바로 맡길 일 · 부탁하기부터입니다"


def apply_app(folder: pathlib.Path, on: bool, chosen: datetime) -> tuple[str, bool]:
    """쓰는 앱을 바꾼다 — 나중의 말씀이 이긴다(`brief_schedule.follow_switch`). 그 앱의 명령줄이 이 PC 에서 안 돌면 안 바꾼다 — 고르신 앱은 못
    띄워도 다른 앱으로 안 넘겨, 바꾸면 아침 보고가 안 선다. 내는 것 — (그 자리에 돌려 적을 말, 따르지 않았나)."""
    held_on = AC.wanted(folder).kind == C.CLI_COPILOT
    now = app_now(held_on)

    def missing() -> tuple[dict[str, Any], str]:
        setting = load(folder)[0]
        if pick_cli({}, cli_of(setting) if setting else None, AC.Want(kind_of(on), True)):
            return {}, ""
        return {}, f"바꾸지 않았습니다 — 이 PC 에서 {C.APP_NAMES[kind_of(on)]} 명령줄을 못 찾았거나 대답하지 않습니다. {now}"

    def write(new: dict[str, Any]) -> str:
        try:
            AC.write_choice(folder, new)
        except OSError as exc:
            return f"바꾸지 않았습니다 — 고르신 앱을 못 적었습니다({type(exc).__name__}). 다시 눌러 주세요. {now}"
        return ""
    return follow_switch(AC.choice(folder), on, chosen, held_on=held_on, now=now, done=app_words, write=write, extra=missing)
