"""보낸 메일을 회수하는 짝의 말과 걸음을 든다 — 누구에게 간 것을 거둘 수 있나, 회수한 뒤 수신상태가 바뀌기를 얼마나 기다리나, 웹메일이 거절했을 때의 말."""

from __future__ import annotations

import time

import inbox as INBOX
from mail_receipts import RECEIPT_GONE, ReceiptPlan, receipt_plan, receipt_row
from mail_stop import EXIT_FAIL, Stop

RECALL_SETTLE_SECONDS, RECALL_POLL_SECONDS = 30, 2   # 회수 뒤 수신상태가 바뀌기를 기다리는 시한 · 다시 보는 눈금
RECALL_REFUSED_NEXT = "다음: 이 말을 그대로 사람에게 알린다 — 지금 수신상태는 receipts {unid} 로 본다. 같은 회수를 되풀이하지 않는다"
# 회수 손의 거절 낱말 → 사람 말(웹메일 화면의 alert_mail_return_not · _2 · _3)
RECALL_REFUSED = {"ExMail": "사외 분께 간 메일이라 회수가 안 된다", "ExMail-2": "회수가 안 되는 받는 분이 들었다",
                  "noReturn": "회수할 분이 없다"}


def recall_why_not(read_too: bool):
    """회수 못 할 까닭을 내는 자 — 이미 회수 · 회수가 안 되는 분(상태가 unread · read 밖) · 이미 읽음(회사가 읽은 메일 회수를 안 켰으면)."""
    def why(r) -> str:
        if RECEIPT_GONE in r.status:
            return "이미 회수했다"
        if r.state not in (INBOX.RECEIPT_UNREAD, INBOX.RECEIPT_READ):
            return f"회수가 안 되는 분이다({r.status or r.state or '상태 없음'} — 사외 · 그룹사 밖 · EXO 메일)"
        if r.state == INBOX.RECEIPT_READ and not read_too:
            return "이미 읽으셨다 — 읽은 메일은 회수가 안 된다"
        return ""
    return why


def recall_plan(args, box, inbox) -> ReceiptPlan:
    """회수의 계획 — 회수 안 되는 분(이미 회수 · 사외 · 이미 읽음)을 가른다."""
    return receipt_plan(args, box, recall_why_not)


def recall_change(box, inbox, args, plan: ReceiptPlan):
    """회수한다 — 받는 분을 안 고르면 전체 회수 · 고르면 그 분들만. 서버는 수신상태를 몇 초 늦게 바꾸므로 고른 분이 다 회수로 설 때까지
    (``RECALL_SETTLE_SECONDS`` 까지) 다시 받는다. 웹메일이 거절했고 다시 봐도 회수 안 된 분이 있으면 Stop(1)이다."""
    said = box.recall(plan.sent.unid, [r.key for r in plan.picked] if args.who else None, plan.read_too)
    keys = {r.key for r in plan.picked}
    until = time.monotonic() + RECALL_SETTLE_SECONDS
    while True:
        rows = box.receipts(plan.sent.unid)
        if all(RECEIPT_GONE in r.status for r in rows if r.key in keys) or time.monotonic() >= until:
            return said, rows
        if said in RECALL_REFUSED:
            raise Stop(EXIT_FAIL, "\n".join(word_recall_refused(plan, said, rows)), stepped=True)
        time.sleep(RECALL_POLL_SECONDS)


def picked_now(plan: ReceiptPlan, rows) -> list:
    """고른 분마다 다시 본 줄(``rows``) — 거기 없는 분은 앞서 본 줄 그대로."""
    now = {r.key: r for r in rows}
    return [now.get(r.key) or r for r in plan.picked]


def word_recall_refused(plan: ReceiptPlan, said: str, rows) -> list[str]:
    """웹메일이 회수를 거절한 판의 말 — 까닭 · 고른 분마다 다시 본 수신상태 · 다음 걸음. 그래도 회수된 분이 있으면 그 수를 댄다."""
    seen = picked_now(plan, rows)
    gone = sum(RECEIPT_GONE in r.status for r in seen)
    return [f"회수하지 못했다 — 웹메일이 거절했다: {RECALL_REFUSED[said]}" + (f" · {len(seen)}명 가운데 {gone}명은 회수로 섰다" if gone else ""),
            *(receipt_row(r) for r in seen), RECALL_REFUSED_NEXT.format(unid=plan.sent.unid)]


def recall_done(plan: ReceiptPlan, got, key: str) -> list[str]:
    """회수한 뒤 — 고른 분마다 다시 본 수신상태. 회수로 안 바뀐 분이 있으면 그렇다고 이른다."""
    _, rows = got
    seen = picked_now(plan, rows)
    left = [r for r in seen if RECEIPT_GONE not in r.status]
    out = [f"회수를 보냈다: {len(plan.picked)}명 · 열쇠 {key}"]
    out += [receipt_row(r) for r in seen]
    if left:
        out.append(f"! {len(left)}명은 다시 봐도 회수로 안 바뀌었다 — 그 사이 읽으셨거나 서버가 늦게 바꾼다. 조금 뒤 receipts {plan.sent.unid} 로 본다")
    return out
