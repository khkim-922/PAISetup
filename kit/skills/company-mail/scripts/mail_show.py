"""`open` 명령을 든다 — 메일 한 통을 사람의 Edge 에 띄운다. 비서 쪽 세션이 살았으면 그 Edge, 끊겼으면 평소 Edge 다."""

from __future__ import annotations

import argparse

import ep_session as EP_SESSION
import inbox as INBOX
import mail_open
from mail_find import unid_shape
from mail_stop import EXIT_CONFIG, EXIT_FAIL, Stop

MAIL_OPENED = {"session": "사내 세션이 사는 Edge(EP 로그인용 창)에 열었다", "ordinary": "평소 Edge 에 열었다"}


def cmd_open(args, inbox) -> dict:
    """메일 한 통을 사람의 Edge 에 띄운다 — 비서 쪽 세션이 살았으면 그 세션이 사는 포트 Edge, 끊겼으면 평소 Edge(로그인을 사람에게 돌려준
    뒤다 — 사내 세션은 평소 Edge 에 산다). 메일은 안 건드린다(읽음 표시는 사람이 연 화면이 바꾼다). 주소는 메일함의 받은편지함 보기 ·
    번호다 — 폴더에만 든 메일에도 먹는다. 메일함 주소는 준 것(``--url`` · ``MAILBOX_URL``)이 먼저고, 없으면 산 세션에 묻는다 — 끊긴 세션은
    주소를 못 대니 그때 부르는 쪽이 준다. 세션 차례(``run_in_session``) 밖에서 돈다 — 끊긴 세션이 이 명령의 뜻이라 받는 손을 안 띄운다. 내는 것 — {where: session · ordinary}. 주소를 모르면 Stop(2), 못 띄우면 Stop(1)."""
    unid_shape(args.unid)
    box_url, alive, session_file = mail_open.given_url(args.url), False, EP_SESSION.known_file()
    if session_file is not None:                     # 세션 파일이 없으면 물을 것도 없다 — 평소 Edge 에 연다
        try:
            opened = mail_open.open_mailbox(box_url, session_file, INBOX)
            alive, box_url = opened.box.session_alive(), opened.url
        except (Stop, INBOX.MailboxError):
            pass                                     # 세션이 끊겼다 — 평소 Edge 에 연다
    if not box_url:
        raise Stop(EXIT_CONFIG, "메일함 주소를 모른다 — 비서 쪽 세션이 끊겼고 주소를 안 받았다. 다음: --url <메일함 주소> 로 다시 부르거나 "
                                "웹메일에서 그 메일을 연다", stepped=True)
    try:
        where = EP_SESSION.open_for_person(f"{box_url.rstrip('/')}/{INBOX.INBOX_VIEW}/{args.unid.upper()}?OpenDocument", ordinary=not alive)
    except EP_SESSION.NotOpened as exc:
        raise Stop(EXIT_FAIL, f"메일을 못 띄웠다 — {exc}. 다음: 웹메일에서 그 메일을 연다", stepped=True) from exc
    print(f"{MAIL_OPENED[where]} — 메일 {args.unid.upper()}")
    return {"where": where}


def open_args(q: argparse.ArgumentParser) -> None:
    """띄우기의 인자 — 메일 번호."""
    q.add_argument("unid", help="띄울 메일의 unid")
