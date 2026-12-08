"""문서함 읽기 — 보고가 중요한 일의 문서함 첨부를 열어도 되나를 켜고 끈다. 보고 창의 누름(창 곁의 손 · 시계 판)과 대화(`clock.py ecm`)가 함께
쓰는 한 자리이고, 값은 시각표 파일의 칸 하나(`ecm`)다. 끈 값은 사람 없는 실행의 열린 명령에서 문서함 손의 `read` 를 빼고(`claude_launch.commands`),
보고를 짓는 쪽에는 거두는 손의 끝 줄이 알린다(`report_reads.report_lines`). 읽는 자는 바탕의 `state.ecm_from` 하나다.

    said, refused = apply_ecm(folder, on, chosen)
"""

from __future__ import annotations

import pathlib
from datetime import datetime, timezone

import unattended_store as st
import clock as tm
import state as V
from away_mail import away_verdict
from brief_kinds import AGAIN, STALE
from brief_schedule import load, put


def ecm_now(on: bool) -> str:
    """지금 켜져 있나의 한 구절 — 거절할 때마다 함께 댄다."""
    return "지금은 켜져 있어 문서함 첨부를 엽니다" if on else "지금은 꺼져 있어 문서함 첨부를 열지 않습니다"


def ecm_words(on: bool) -> str:
    """켜고 끈 뒤의 말."""
    return ("켰습니다 — 다음 보고부터 중요한 일의 문서함 첨부를 열어 요지를 답니다" if on
            else "껐습니다 — 다음 보고부터 문서함 첨부를 열지 않고 「대화에서 여실 것」으로 답니다")


def apply_ecm(folder: pathlib.Path, on: bool, chosen: datetime) -> tuple[str, bool]:
    """문서함 읽기를 켜거나 끈다 — 걸린 보고를 읽고, 따르나를 가르고(`away_mail.away_verdict` — 나중의 말씀이 이긴다), 시각표 파일의 칸 하나로
    적는다. 보고가 안 걸렸으면 안 적는다 — 칸이 없으면 켬이라, 걸지 않은 PC 의 대화 보고는 늘 연다. 내는 것 — (그 자리에 돌려 적을 말, 따르지
    않았나)."""
    setting, problem = load(folder)
    if setting is None:
        return (f"바꾸지 않았습니다 — {problem}" if problem else
                "바꾸지 않았습니다 — 사람 없는 보고가 걸려 있지 않습니다(걸려 있지 않으면 보고는 문서함 첨부를 엽니다)"), True
    current = setting.get("ecm") if isinstance(setting.get("ecm"), dict) else {}
    now_on = V.ecm_from(setting)["on"]
    verdict = away_verdict(current, chosen)
    if verdict == STALE:
        return f"창에서 고르신 뒤에 대화에서 바꾸셔서 창에서 고르신 것은 따르지 않았습니다. {ecm_now(now_on)}", True
    if verdict == AGAIN:
        return ecm_words(now_on), False
    new = {"on": on, "chosen": chosen.astimezone(timezone.utc).isoformat(timespec="milliseconds"), "set": tm.utc_stamp(tm.utc_now())}
    try:
        wrote = put(folder, "ecm", new)
    except st.Unreadable as exc:          # 빈 것 위에 쓰면 시각표가 사라진다
        return f"바꾸지 않았습니다 — 보고 시각표를 그 순간 못 읽었습니다({exc}). 다시 눌러 주세요. {ecm_now(now_on)}", True
    if not wrote:
        return "바꾸지 않았습니다 — 그 사이 사람 없는 보고가 내려졌습니다", True
    return ecm_words(on), False
