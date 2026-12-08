"""문서함 읽기 — 보고가 중요한 일의 문서함 첨부를 열어도 되나를 켜고 끈다. 보고 창의 누름(창 곁의 손 · 시계 판)과 대화(`clock.py ecm`)가 함께
쓰는 한 자리이고, 값은 시각표 파일의 칸 하나(`ecm`)다. 끈 값은 사람 없는 실행의 열린 명령에서 문서함 손의 `read` 를 빼고(`claude_launch.commands`),
보고를 짓는 쪽에는 거두는 손의 끝 줄이 알린다(`report_reads.report_lines`). 읽는 자는 바탕의 `state.ecm_from` 하나다.

    said, refused = apply_ecm(folder, on, chosen)
"""

from __future__ import annotations

import pathlib
from datetime import datetime

import state as V
from brief_schedule import apply_switch, load


def ecm_now(on: bool) -> str:
    """지금 켜져 있나의 한 구절 — 거절할 때마다 함께 댄다."""
    return "지금은 켜져 있어 아침 보고가 문서함 첨부를 엽니다" if on else "지금은 꺼져 있어 아침 보고가 문서함 첨부를 열지 않습니다"


def ecm_words(on: bool) -> str:
    """켜고 끈 뒤의 말."""
    return ("켰습니다 — 다음 아침 보고부터 중요한 일의 문서함 첨부를 열어 요지를 답니다" if on
            else "껐습니다 — 다음 아침 보고부터 문서함 첨부를 열지 않고 「대화에서 여실 것」으로 답니다")


def apply_ecm(folder: pathlib.Path, on: bool, chosen: datetime) -> tuple[str, bool]:
    """문서함 읽기를 켜거나 끈다 — 걸린 보고를 읽고 스위치 한 칸으로 적는다(`brief_schedule.apply_switch` — 나중의 말씀이 이긴다). 보고가 안
    걸렸으면 안 적는다 — 칸이 없으면 끔이다. 대화로 부른 보고는 이 값과 상관없이 연다. 내는 것 — (그 자리에 돌려 적을 말, 따르지 않았나)."""
    setting, problem = load(folder)
    if setting is None:
        return (f"바꾸지 않았습니다 — {problem}" if problem else
                "바꾸지 않았습니다 — 사람 없는 보고가 걸려 있지 않습니다(이 스위치는 아침에 저절로 띄우는 보고에만 걸립니다 — 대화로 부르신 보고는 늘 문서함 첨부를 엽니다)"), True
    held_on = V.ecm_from(setting)["on"]
    return apply_switch(folder, setting, "ecm", on, chosen, held_on=held_on, now=ecm_now(held_on), done=ecm_words, head="바꾸지")
