"""메일 명령이 인자에서 똑같이 고르는 것을 정한다 — 준 주소와 세션 파일로 어느 메일함을 여나, 주소록에 어느 회사를 묻나, 준 메일 번호가 번호 꼴인가."""

from __future__ import annotations

import inbox as INBOX
import mail_kept
import mail_open
from mail_find import DEFAULT_SCAN, unid_shape


def open_mailbox(args, inbox):
    """이 명령의 메일함 — 인자의 주소 · 세션 파일로 연다(``mail_open.open_mailbox``). 고른 주소는 ``args.mailbox_url``, 열린 메일함 손은
    ``args.mailbox`` 에 둔다 — 뒤의 세션 줄 · 첨부 자리 · 화면 손(그 서버와 메일함 경로)이 읽는다."""
    opened = mail_open.open_mailbox(args.url, args.session_file, inbox)
    args.mailbox_url, args.mailbox = opened.url, opened.box
    return opened.box


def company_of(args) -> str:
    """이 명령의 주소록 회사 값 — 준 ``--company``(그 인자가 없는 명령이면 빈 값)를 메일 손의 차례(``mail_kept.company_of``)로 고른다."""
    return mail_kept.company_of(getattr(args, "company", ""))


def check_unid_args(args) -> None:
    """unid 를 받는 명령의 인자 — 준 열쇠마다 꼴을 세션 앞에서 본다."""
    for value in ([args.unid] if getattr(args, "unid", "") else []) + list(getattr(args, "unids", None) or ()):
        unid_shape(value)


SCAN_HELP = (f"메일 하나를 unid 로 찾을 때 첫 판에 보기마다 훑는 새것의 줄 수(기본 {DEFAULT_SCAN}) — 거기 없으면 그 보기들을 끝까지 "
             f"훑는다. 옛 메일을 자주 찾으면 늘린다({INBOX.VIEW_PAGE_MOST} 까지)")
