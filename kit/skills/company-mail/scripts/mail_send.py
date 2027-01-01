"""임시메일을 보낸다(`preview-send` → `send-draft`) — 보낼 판과 확인 열쇠를 보이고, 웹메일의 [보내기]를 누른 뒤 보낸편지함에 섰나로 나갔는지 가른다. 모호하면 다시 보내지 말라고 한다."""

from __future__ import annotations

import argparse
import contextlib

import mail_kept
from draft_options import show_saved_options
from draft_state import screen_names, show_draft_state
from ep_command import EXIT_STALE
from mail_args import check_unid_args, company_of, open_mailbox
from mail_facts import CONFIRM_FLAG
from mail_find import draft_in_box, no_draft
from mail_stop import EXIT_CONFIG, EXIT_FAIL, Stop
from screen_hand import HandStopped, draft_hand, refuse_ordinary_editor

SENT_CHECK_ROWS = 50          # 보낸 뒤 그 메일이 섰나 볼 보낸편지함 새것의 줄 수 — 방금 보낸 것은 맨 앞에 선다
# 보내기가 나갔을 수 있는 멈춤의 말 — 걸음은 늘 「다시 보내지 않는다」 다. 손 · 화면에 다시 맡기는 걸음(HAND_NEXT)을 붙이면 두 번 나간다
SENT_ANYWAY = "손은 멈췄다고 했지만 메일은 보낸편지함에 섰다 — 나갔다. 다시 보내지 않는다. 손의 말: {said}"
SENT_ANYWAY_NEXT = ("다음: 이 말을 그대로 사람에게 알린다 — 그 메일은 나갔으니 send-draft 도 웹메일 [보내기]도 다시 하지 않는다. "
                    "나간 판은 list --sent 의 그 줄 번호로 read 해 본다")
SEND_UNSURE = "보내는 손이 [보내기]를 눌렀는지 모른 채 멈췄다 — 보낸편지함에는 아직 없다. 손의 말: {said}"
PRESSED_UNSEEN = "[보내기]는 눌렀는데 보낸편지함에 아직 그 메일이 없다 — {where}"
PRESSED_LEFT = {True: "임시보관함에 그대로 있다", False: "임시보관함에서도 빠졌다"}   # 누른 뒤 그 메일이 임시보관함에 남았나 → 그 사실
SEND_BLIND = "보내는 손이 멈췄고 보낸편지함도 못 봤다({why}) — 나갔는지 모른다. 손의 말: {said}"
PRESSED_BLIND = "[보내기]는 눌렀는데 보낸편지함에 섰나를 못 봤다({why}) — 나갔을 수 있다"
# 예약한 메일은 [보내기] 뒤 그 시각에 나간다 — 그때까지 어느 상자에 서나는 안 쟀다(SOURCES.md 「회사에서 잴 것」)
PRESSED_RESERVED = "예약발송을 켠 메일이면 그 시각에 나가므로 지금 없는 것이 맞을 수 있다 — 그 시각 뒤에 다시 본다"
SEND_UNSURE_NEXT = ("다음: 다시 보내지 않는다 — 나갔을 수 있다. 이 말을 그대로 사람에게 알리고, 조금 뒤 list --sent 로 보낸편지함을 "
                    "다시 본다 — 거기 서면 나간 것이다. 한참 지나도 없으면 list --drafts 로 임시보관함을 보이고, 그 메일을 어떻게 할지는 "
                    "사람이 웹메일에서 열어 보고 정한다")


def sent_box_has(box, unid: str) -> bool:
    """그 unid 가 보낸편지함 새것 ``SENT_CHECK_ROWS`` 통 안에 섰나."""
    return unid.upper() in {e.unid.upper() for e in box.list_sent(count=SENT_CHECK_ROWS)}


def cmd_preview_send(args, inbox):
    """보낼 임시메일을 웹메일 편집 화면에서 지금 판 그대로 보이고 send-draft 에 줄 확인 열쇠를 낸다 — 안 보낸다. ``--json`` 의 칸은 제목 · 확인 열쇠(``token``)와 칸마다의
    주소 전부(``addresses`` — 조직도로 못 푼 열쇠는 열쇠 그대로)다."""
    box = open_mailbox(args, inbox)
    if not draft_in_box(box, args.unid):
        raise no_draft(args.unid)
    refuse_ordinary_editor(args.unid)
    answer = draft_hand(args, "inspect")
    print("보낼 임시메일의 지금 판 — 아직 안 나갔다")
    print(f"화면: {answer['where']}")
    show_draft_state(answer["state"], inbox, company_of(args))
    show_saved_options(answer.get("options") or {})
    print(f"확인 열쇠: {answer['token']}")
    print("사람이 이 판 그대로 보내자고 하면 send-draft · 같은 unid · --confirm <열쇠> 로 웹메일의 [보내기]를 누른다.")
    everyone = screen_names(answer["state"], mail_kept.load_org(company_of(args), False, lambda: box))
    return {"subject": answer["state"]["subject"], "addresses": {field: [n.parts[-1] for n in names] for field, names in everyone.items()}, "token": answer["token"]}


@contextlib.contextmanager
def blind_is_unsure(inbox, fact: str, **more):
    """보내는 손을 부른 뒤 메일이 선 자리를 보는 묻기 — 메일함이 답을 안 주면 「모른다 · 다시 보내지 않는다」로 멈춘다(``fact`` 는 ``{why}`` 자리가
    든 말). 끊긴 세션도 여기서 멈춘다 — 종료 3 의 걸음은 같은 명령을 다시 부르라는 것이라, 나간 메일을 안 나간 줄 알게 한다."""
    try:
        yield
    except inbox.MailboxError as exc:
        raise Stop(EXIT_FAIL, f"{fact.format(why=exc, **more)}\n{SEND_UNSURE_NEXT}", stepped=True) from exc


def cmd_send_draft(args, inbox):
    """사람이 확인한 임시메일을 보낸다 — 임시보관함에 있고 평소 Edge 에 안 열려 있으면 [보내기]를 누르고(``press_send``) 나간 판을 말한다."""
    box = open_mailbox(args, inbox)
    if not draft_in_box(box, args.unid):
        raise Stop(EXIT_CONFIG, f"임시보관함에 그 메일이 없다: {args.unid} — 이미 나갔으면 list --sent 에 있다")
    refuse_ordinary_editor(args.unid)
    answer = press_send(args, box, inbox)
    print(f"보냈다(웹메일 [보내기] · {answer['where']}): {answer['subject']} → 받는 사람 {answer['to']} · 참조 {answer['cc']} · "
          f"숨은참조 {answer['bcc']} · 보낸편지함에 섰다")


def press_send(args, box, inbox) -> dict:
    """임시메일(``args.unid``)이 확인한 판(``args.confirm``) 그대로일 때 웹메일의 [보내기]를 누르고, 보낸편지함에 선 것을 본 뒤 손의 답을 낸다.

    판정은 손의 말이 아니라 메일이 선 자리다 — 보낸편지함에 섰어야 보낸 것이다. 손은 뒤에 뜬 알림 · 늦은 자동저장으로 엉뚱한 말을
    낼 수 있어, 손이 「안 보냈다」고 해도 보낸편지함에 섰으면 보낸 것으로 알린다 — 다시 보내 두 번 나가지 않게. 손을 부른 뒤 그 자리를 못
    보면(끊긴 세션까지) 모른다고 멈춘다(``blind_is_unsure``). 누르기 전에 멈춘 것은 ``HandStopped`` 그대로 올린다.
    """
    try:
        answer = draft_hand(args, "send", "--confirm", args.confirm)
    except HandStopped as stop:
        with blind_is_unsure(inbox, SEND_BLIND, said=stop.hand_said):
            if stop.code != EXIT_STALE and sent_box_has(box, args.unid):
                raise Stop(EXIT_FAIL, f"{SENT_ANYWAY.format(said=stop.hand_said)}\n{SENT_ANYWAY_NEXT}", stepped=True) from stop
        if not stop.unpressed:
            raise Stop(EXIT_FAIL, f"{SEND_UNSURE.format(said=stop.hand_said)}\n{SEND_UNSURE_NEXT}", stepped=True) from stop
        raise
    with blind_is_unsure(inbox, PRESSED_BLIND):
        sent = sent_box_has(box, args.unid)
        left = not sent and draft_in_box(box, args.unid)
    if not sent:
        raise Stop(EXIT_FAIL, f"{PRESSED_UNSEEN.format(where=PRESSED_LEFT[left])}. {PRESSED_RESERVED}\n{SEND_UNSURE_NEXT}", stepped=True)
    return answer


def draft_unid_arg(q: argparse.ArgumentParser) -> None:
    """임시보관함 메일 하나를 받는 인자."""
    q.add_argument("unid", help="임시보관함 메일의 unid")
    q.set_defaults(check=check_unid_args)


def send_draft_args(q: argparse.ArgumentParser) -> None:
    """보내기의 인자 — 임시메일 하나 · 미리 보인 판의 확인 열쇠."""
    draft_unid_arg(q)
    q.add_argument(CONFIRM_FLAG, required=True, help="preview-send · draft 가 낸 확인 열쇠 — 그 뒤 화면에서 바뀌면 안 나간다")
