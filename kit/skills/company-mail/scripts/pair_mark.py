"""읽음 · 안 읽음을 바꾸는 짝의 말과 걸음을 든다 — 바꾼 뒤 다시 읽어 안 바뀌었으면 그렇다고 멈춘다."""

from __future__ import annotations

import argparse
from typing import NamedTuple

from mail_find import find_mail
from mail_stop import EXIT_FAIL, Stop
from mail_words import other_side, read_word, where_word

MAIL_UNSEEN = "요청은 갔는데 다시 읽으니 아직 {mark}이다 — 메일함에서 직접 본다"   # 읽음을 바꾼 뒤 다시 읽은 판이 안 바뀐 멈춤


class MarkPlan(NamedTuple):
    """읽음 바꾸기의 계획 — 그 메일과 바꿀 쪽(참이면 읽음으로)."""
    mail: object
    to_read: bool


def mark_plan(args, box, inbox) -> MarkPlan:
    """읽음 바꾸기의 계획 — 메일 한 통을 찾고(``find_mail``) 바꿀 쪽을 고른다(``--read`` 면 읽음으로)."""
    return MarkPlan(find_mail(box, inbox, args.unid, args.folder, args.scan), bool(args.read))


def mark_settled(plan: MarkPlan) -> bool:
    """바꿀 쪽이 이미 지금 상태인가 — 읽음으로 바꿀 메일이 이미 읽음 · 안 읽음으로 바꿀 메일이 이미 안 읽음."""
    return plan.mail.unread != plan.to_read


def mark_parts(plan: MarkPlan) -> tuple:
    """읽음 바꾸기의 확인 열쇠 재료 — 메일 번호 · 바꿀 쪽 · 제목 · 지금 읽음."""
    e = plan.mail
    return ("mark", e.unid.upper(), plan.to_read, e.subject, e.unread)


def mark_state(plan: MarkPlan) -> str:
    """이미 바라는 판의 말 — 「이미 읽음이다」 · 「이미 안 읽음이다」."""
    return f"이미 {read_word(plan.to_read, ' ')}이다"


def mark_shown(plan: MarkPlan, settled: bool) -> list[str]:
    """읽음 바꾸기의 미리 보기 줄 — 메일 머리, 바꿀 것이 있으면 바뀔 판과 폴더 메일의 알림."""
    e = plan.mail
    lines = [f"메일: {e.subject} · {other_side(e)} · {e.date} · {where_word(e)}"]
    if settled:
        return lines
    lines.append(f"바꿀 것: {read_word(not e.unread)} → {read_word(plan.to_read)} — 아직 안 바꿨다")
    if e.folder:
        lines.append("⚠ 폴더에만 있는 메일에 이 손이 먹는지는 회사에서 안 쟀다 — 바꾼 뒤 다시 읽어 맞았나를 알린다")
    return lines


def mark_change(box, inbox, args, plan: MarkPlan):
    """읽음을 바꾸고 그 메일을 다시 읽는다 — 다시 읽은 판(Entry). 다시 읽어도 안 바뀌었으면 Stop(1)."""
    e = plan.mail
    (box.mark_read if plan.to_read else box.mark_unread)(e)
    again = find_mail(box, inbox, e.unid, e.folder or None, args.scan)
    if again.unread != plan.to_read:
        return again
    raise Stop(EXIT_FAIL, MAIL_UNSEEN.format(mark=read_word(not again.unread)))


def mark_done(plan: MarkPlan, again, key: str) -> list[str]:
    """읽음을 바꾼 「됐다」 줄."""
    return [f"바꿨다: {plan.mail.subject} → {read_word(plan.to_read)} (다시 읽어 맞았다)"]


def mark_args(q: argparse.ArgumentParser) -> None:
    """읽음 짝의 인자 — 읽음 · 안 읽음 하나."""
    way = q.add_mutually_exclusive_group(required=True)
    way.add_argument("--read", action="store_true")
    way.add_argument("--unread", action="store_true")
