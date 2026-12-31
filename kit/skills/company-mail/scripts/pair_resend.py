"""보낸 메일을 안 읽은 사내 분께 다시 보내는 짝의 말과 걸음을 든다 — 이 PC 에 남긴 재발송 기록으로 같은 메일이 두 번 가는 것을 막고, 나갔는지 모르면 다시 보내지 말라고 한다."""

from __future__ import annotations

import argparse
import datetime
import json
import pathlib
from typing import NamedTuple

import ep_command as EP_COMMAND
import inbox as INBOX
import mail_kept
from mail_receipts import pick_args, receipt_parts, receipt_plan, receipt_row, receipt_shown
from mail_stop import EXIT_FAIL, Stop

# 이 PC 에서 보낸 재발송의 기록 — 받아 둔 것의 자리(``mail_kept.cache_dir``)에 메일 번호 → 보낸 때들. 재발송은 서버에서 원 메일의
# 받는 분 상태를 안 바꿔(보낸편지함에 새 문서만 선다) 확인 열쇠가 스스로 안 낡는다 — 열쇠가 이 기록의 수를 덮어 한 번 쓴 열쇠는 다시 안 선다
RESENT_FILE = "resent.json"
RESENT_FORM = "%Y-%m-%d %H:%M"
RESENT_BEFORE = "⚠ 이 PC 에서 이 메일을 이미 {n}번 재발송했다(마지막 {last} · 나갔는지 모르는 판도 센다) — 또 보내면 받는 분께 같은 메일이 한 번 더 간다"
RESENT_UNREAD = "이 PC 의 재발송 기록을 못 읽어({why}) 그 메일을 이미 다시 보냈는지 모른다 — 다시 보내지 않았다: {path}"
RESENT_UNREAD_NEXT = ("다음: 사람에게 이 말을 알리고 list --sent 로 그 메일이 이미 다시 나갔나를 함께 본다. 그 기록 파일을 치우고 다시 보낼지는 사람이 "
                      "정한다")
RESENT_UNKEPT = "이 PC 의 재발송 기록을 못 남겨 다시 보내지 않았다({why}): {path}"
RESEND_UNSURE = "재발송을 보냈는지 모른다 — {why}. 청한 분 {n}명"
RESEND_UNSURE_NEXT = ("다음: 다시 보내지 않는다 — 나갔을 수 있다. 이 말을 그대로 사람에게 알리고 list --sent 로 보낸편지함에 새 줄이 섰나 본다. 다시 보낼지는 "
                      "사람이 그것을 보고 정한다")


class ResendPlan(NamedTuple):
    """재발송의 계획 — 함께 쓰는 계획(``mail_receipts.ReceiptPlan``)의 보낸 메일 · 고른 줄 · 못 닿는 줄에, 이 PC 에서 그 메일을 다시 보낸
    때들(``resent_stamps``) · 제목 앞 말머리 · 긴급메일로 보내나를 더한 것."""
    sent: object
    picked: tuple
    skipped: tuple
    resent: tuple
    prefix: str
    urgent: bool


def resend_why_not(_read_too: bool):
    """재발송 못 할 까닭을 내는 자 — 안 읽은 사내 분(Notes 이름이 있다)께만 간다."""
    def why(r) -> str:
        if r.state != INBOX.RECEIPT_UNREAD:
            return f"안 읽은 분이 아니다({r.status or r.state or '상태 없음'})"
        if not INBOX.is_notes_name(r.notes):
            return "사내 분이 아니다 — 재발송은 사내 분께만 간다"
        return ""
    return why


def resend_plan(args, box, inbox) -> ResendPlan:
    """재발송의 계획 — 안 읽은 사내 분만 닿는다. 이 PC 에서 그 메일을 다시 보낸 때들을 함께 든다."""
    plan = receipt_plan(args, box, resend_why_not)
    return ResendPlan(plan.sent, plan.picked, plan.skipped, resent=resent_stamps(plan.sent.unid), prefix=(args.prefix or "").strip(),
                      urgent=bool(args.urgent))


def resend_parts(plan: ResendPlan) -> tuple:
    """확인 열쇠 재료 — 함께 쓰는 재료에 이 PC 에서 다시 보낸 적이 있으면 그 수, 말머리 · 긴급을 줬으면 그 둘. 한 번 다시 보내면 열쇠가 바뀐다."""
    return receipt_parts("resend", plan) + ((len(plan.resent),) if plan.resent else ()) \
        + ((plan.prefix, plan.urgent) if plan.prefix or plan.urgent else ())


def resend_shown(plan: ResendPlan, settled: bool) -> list[str]:
    """미리 보기 줄 — 함께 쓰는 줄에 붙일 말머리 · 긴급 · 이 PC 에서 이미 다시 보냈다는 알림을 끼운다."""
    notes = [f"제목 앞 말머리: {plan.prefix}"] if plan.prefix else []
    if plan.urgent:
        notes.append("긴급메일로 보낸다")
    if plan.resent:
        notes.append(RESENT_BEFORE.format(n=len(plan.resent), last=plan.resent[-1]))
    return receipt_shown("재발송", plan, settled, notes)


def resend_change(box, inbox, args, plan: ResendPlan) -> str:
    """재발송한다 — 보내기 전에 이 PC 의 기록에 먼저 남기고(``note_resend`` — 답을 잃어도 같은 열쇠가 다시 안 선다), 고른 안 읽은 사내
    분께 같은 메일을(말머리 · 긴급을 붙여) 다시 보낸다. 답이 됐다는 낱말(``inbox.RESEND_DONE``)이 아니거나 답을 못 받았으면 Stop(1 · 나갔는지
    모른다)이다."""
    note_resend(plan.sent.unid)
    try:
        said = box.resend(plan.sent.unid, [r.notes for r in plan.picked], every=not args.who, prefix=plan.prefix, urgent=plan.urgent)
    except (inbox.SessionExpired, inbox.ChangeRefused, inbox.MailboxConfigError):
        raise                                        # 안 나갔다 — 로그인 화면이 왔거나 보내기 전에 막혔다
    except inbox.MailboxError as exc:
        raise resend_unsure(plan, str(exc)) from exc
    if said != inbox.RESEND_DONE:
        raise resend_unsure(plan, f"웹메일이 됐다고 답하지 않았다(답: {said or '못 읽었다'})")
    return said


def resend_unsure(plan: ResendPlan, why: str) -> Stop:
    """재발송이 나갔는지 모르는 멈춤."""
    return Stop(EXIT_FAIL, f"{RESEND_UNSURE.format(why=why, n=len(plan.picked))}\n{RESEND_UNSURE_NEXT}", stepped=True)


def resend_done(plan: ResendPlan, said, key: str) -> list[str]:
    """재발송한 뒤 — 웹메일의 답 낱말과 보낸편지함에서 보는 길."""
    return [f"재발송을 보냈다: {len(plan.picked)}명 — 웹메일 답: {said} · 열쇠 {key}", *(receipt_row(r) for r in plan.picked),
            "— 다시 보낸 메일은 보낸편지함에 새 줄로 선다(list --sent)"]


def resent_path() -> pathlib.Path:
    """이 PC 의 재발송 기록 파일."""
    return mail_kept.cache_dir() / RESENT_FILE


def resent_log() -> dict:
    """이 PC 의 재발송 기록 — 메일 번호 → 보낸 때들. 파일이 없으면 빈 기록, 못 읽으면 Stop(1) — 빈 기록으로 치면 이미 보낸 메일을 또 보낸다."""
    try:
        got = json.loads(resent_path().read_text(encoding="utf-8"))
        if not (isinstance(got, dict) and all(isinstance(v, list) for v in got.values())):
            raise ValueError("기록의 꼴이 아니다")
        return got
    except FileNotFoundError:
        return {}
    except (OSError, ValueError) as exc:
        raise Stop(EXIT_FAIL, f"{RESENT_UNREAD.format(why=exc, path=resent_path())}\n{RESENT_UNREAD_NEXT}", stepped=True) from exc


def resent_stamps(unid: str) -> tuple:
    """이 PC 에서 그 메일을 다시 보낸 때들 — 옛것부터."""
    return tuple(resent_log().get(unid.upper(), ()))


def note_resend(unid: str) -> None:
    """그 메일을 지금 다시 보낸다고 기록에 더한다 — 한 번에 바꿔 끼워 도중에 끊겨도 안 깨진다. 못 남기면 Stop(1) — 기록 없이는 안 보낸다."""
    log_now = resent_log()
    log_now.setdefault(unid.upper(), []).append(datetime.datetime.now(EP_COMMAND.SEOUL).strftime(RESENT_FORM))
    if unkept := EP_COMMAND.keep(resent_path(), log_now):
        raise Stop(EXIT_FAIL, RESENT_UNKEPT.format(why=unkept, path=resent_path()))


def resend_args(q: argparse.ArgumentParser) -> None:
    """재발송 짝의 인자 — 회수와 같은 둘에 다시 보내는 메일의 말머리 · 긴급."""
    pick_args(q)
    q.add_argument("--prefix", default="", help="다시 보내는 메일의 제목 앞 말머리")
    q.add_argument("--urgent", action="store_true", help="긴급메일로")
