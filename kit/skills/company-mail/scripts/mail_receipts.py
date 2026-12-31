"""보낸 메일을 받는 분마다 읽었나를 보인다 — `receipts` 명령과, 회수 · 재발송이 함께 쓰는 받는 분 고르기 · 줄의 꼴 · 확인 열쇠의 재료를 든다."""

from __future__ import annotations

import argparse
from typing import NamedTuple

import inbox as INBOX
from mail_args import open_mailbox
from mail_find import unid_shape
from mail_stop import EXIT_CONFIG, Stop

RECEIPT_GONE = "회수"     # 수신상태 낱말에 이것이 들면 이미 회수됐다


class ReceiptPlan(NamedTuple):
    """회수 · 재발송이 함께 쓰는 계획 — 보낸 메일 한 줄 · 고른 줄(이번에 닿을 분) · 못 닿는 줄과 그 까닭 · 회사가 읽은 메일도 회수하나."""
    sent: object
    picked: tuple
    skipped: tuple
    read_too: bool


def find_sent(box, unid: str):
    """보낸편지함에서 그 메일 한 줄 — 보기를 끝까지 훑는다. 없으면 Stop(2 · 보낸 메일이 아니면 회수 · 재발송이 없다)."""
    unid_shape(unid)
    want = unid.strip().upper()
    for rows in INBOX.Pages(lambda count, start: box.list_sent(count=count, start=start)):
        if hit := next((s for s in rows if s.unid.upper() == want), None):
            return hit
    raise Stop(EXIT_CONFIG, f"보낸편지함에 그 메일이 없다: {want} — 회수 · 재발송은 보낸 메일에만 있다(list --sent 로 번호를 본다)")


def pick_receipts(rows, names, why) -> tuple[tuple, tuple]:
    """받는 사람 줄을 고른다 — ``names`` 가 비면 다, 아니면 이름 · 부서 · Notes 이름에 그 말이 든 줄. 그 가운데 ``why(줄)`` 이
    빈 글자면 닿을 줄, 까닭이면 (줄, 까닭)으로 못 닿는 줄이다. 준 말 가운데 하나라도 걸린 줄이 없으면 Stop(2) — 잘못 적은 이름을 빼고 나머지만 회수하면
    그분께는 안 닿은 줄 모른다."""
    words = [w.strip().lower() for w in names or [] if w.strip()]
    hits = lambda w, r: w in f"{r.name}\n{r.dept}\n{r.notes}".lower()  # noqa: E731
    chosen = [r for r in rows if not words or any(hits(w, r) for w in words)]
    if lost := [w for w in words if not any(hits(w, r) for r in rows)]:
        raise Stop(EXIT_CONFIG, f"받는 사람 가운데 {', '.join(lost)} 에 걸린 분이 없다 — receipts <unid> 로 명단을 본다")
    judged = [(r, why(r)) for r in chosen]
    return tuple(r for r, w in judged if not w), tuple((r, w) for r, w in judged if w)


def receipt_plan(args, box, why_of) -> ReceiptPlan:
    """회수 · 재발송 공통 계획 — 보낸 메일과 받는 사람마다 상태를 받고 ``--who`` 로 골라 ``why_of(읽은 메일 회수)`` 로 가른다."""
    sent = find_sent(box, args.unid)
    read_too = box.reads_recallable()
    picked, skipped = pick_receipts(box.receipts(sent.unid), args.who, why_of(read_too))
    return ReceiptPlan(sent, picked, skipped, read_too)


def receipt_row(r) -> str:
    """받는 사람 한 줄 — 이름 · 부서 · 수신상태 · 읽은 때."""
    when = f" · {r.read_at} 읽음" if r.read_at else ""
    return f"  {r.name} · {r.dept} · {r.status}{when}"


def receipt_settled(plan: ReceiptPlan) -> bool:
    """닿을 분이 없나 — 고른 분이 다 못 닿는 분이면 할 것이 없다."""
    return not plan.picked


def receipt_state(plan: ReceiptPlan) -> str:
    """할 것이 없는 판의 말 — 못 닿는 까닭을 분마다(앞 열 분)."""
    why = "; ".join(f"{r.name} — {w}" for r, w in plan.skipped[:10]) or "받는 분이 없다"
    return f"닿을 분이 없다({why})"


def receipt_parts(verb: str, plan: ReceiptPlan) -> tuple:
    """확인 열쇠 재료 — 메일 번호 · 고른 분마다 (열쇠, 상태). 그 사이 누가 읽으면 열쇠가 바뀐다."""
    return (verb, plan.sent.unid.upper(), [(r.key, r.state) for r in plan.picked])


def receipt_shown(word: str, plan: ReceiptPlan, settled: bool, notes=()) -> list[str]:
    """미리 보기 줄 — 메일 머리 · 그 짝만 대는 줄(``notes``) · 닿을 분 · 못 닿는 분과 까닭."""
    s = plan.sent
    out = [f"{word}할 메일 · {s.date} · {s.subject} · {s.unid} — 아직 안 했다", *notes]
    if plan.picked:
        out += [f"{word}할 분 {len(plan.picked)}명:", *(receipt_row(r) for r in plan.picked)]
    if plan.skipped:
        out += [f"{word} 안 되는 분 {len(plan.skipped)}명:", *(f"{receipt_row(r)} — {w}" for r, w in plan.skipped)]
    return out


def cmd_receipts(args, inbox) -> None:
    """receipts — 보낸 메일 한 통의 받는 사람마다 수신상태 · 읽은 때. 읽기만 한다."""
    box = open_mailbox(args, inbox)
    sent = find_sent(box, args.unid)
    rows = box.receipts(sent.unid)
    print(f"{sent.date} · {sent.subject} · 수신상태 {sent.status or '모름'} · {sent.unid}")
    for r in rows:
        print(receipt_row(r))
    counts: dict[str, int] = {}
    for r in rows:
        counts[r.status] = counts.get(r.status, 0) + 1
    print(f"— 받는 분 {len(rows)}명 · " + " · ".join(f"{k} {v}" for k, v in counts.items())
          + " — 회수는 preview-recall, 안 읽은 사내 분께 다시 보내기는 preview-resend")


def receipts_args(q: argparse.ArgumentParser) -> None:
    """수신상태의 인자 — 보낸 메일."""
    q.add_argument("unid", help="보낸 메일의 unid(list --sent)")


def pick_args(q: argparse.ArgumentParser) -> None:
    """회수 · 재발송이 함께 받는 인자 — 보낸 메일 · 고른 받는 분."""
    receipts_args(q)
    q.add_argument("--who", nargs="+", default=None, help="받는 분 이름 · 부서 · Notes 이름의 일부 — 없으면 받는 분 모두")
