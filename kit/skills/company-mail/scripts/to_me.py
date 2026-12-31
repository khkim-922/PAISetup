"""`to-me` 명령을 든다 — 로그인한 사람에게 글 · 파일 · 아뜰리에 지면을 사내 중계로 바로 보낸다. 받는 사람은 못 고르고, 본인 주소를 하나로 못 가리면 안 보낸다."""

from __future__ import annotations

import argparse
import datetime
import pathlib

import ep_command as EP_COMMAND
import first_picture as FIRST_PICTURE
import letter as LETTER
import mail_open
import mail_people
import mailer as MAILER
from given_files import attach_paths, need_page, read_body
from mail_args import company_of
from mail_picture import page_picture
from mail_stop import EXIT_CONFIG, EXIT_FAIL, Stop

NO_OWNER = ("로그인한 사람의 주소를 주소록에서 하나로 못 가렸다 — 아무것도 안 보냈다\n다음: 사람에게 제 주소를 묻고 draft new --to <그 주소> 로 "
            "임시보관함에 지어, 다른 메일처럼 확인받고 보낸다")
TO_ME_UNSURE = ("보냈는지 모른다 — {fact}. 중계가 이미 받았을 수 있다\n다음: 다시 보내지 않는다 — 두 통이 될 수 있다. 사람에게 받은편지함을 먼저 보라고 "
                "하고 list --since \"{since}\" 로도 본다. 몇 분 뒤에도 없으면 그렇다고 알리고, 다시 보낼지는 사람이 정한다")
# 못 보낸 갈래(``mailer.Failure.kind``) → 다음 걸음. 여기 없는 갈래는 ``TO_ME_FAILED_NEXT`` 다
TO_ME_NEXT = {
    MAILER.BUSY: "몇 분 뒤 같은 명령을 다시 부른다",
    MAILER.BIG: "붙일 파일을 줄여 다시 부르거나, 받아 둔 파일의 경로를 사람에게 댄다",
    MAILER.UNREACHABLE: "이 PC 가 회사 망에 붙었나를 사람에게 묻고 다시 부른다",
}
TO_ME_FAILED_NEXT = "이 말을 그대로 사람에게 알린다 — 급하면 같은 글을 draft new --to <본인 주소> 로 임시보관함에 짓는다"


def check_to_me_args(args) -> None:
    """to-me 의 인자가 서나 — 세션에 닿기 전에 가린다. 읽은 지면(``args.page_html``) · 글(``args.words``) · 붙일 파일(``args.attach``)을 둔다."""
    form = args.page[0] if args.page else ""
    if not args.subject.strip():
        raise Stop(EXIT_CONFIG, "제목을 비울 수 없다")
    if args.pdf and form != "deck":
        raise Stop(EXIT_CONFIG, "--pdf 는 --page deck 과만 쓴다 — 다른 파일은 --attach 로 붙인다")
    if args.with_file and form != "mail":
        raise Stop(EXIT_CONFIG, "--with-file 은 --page mail 과만 쓴다 — 웹페이지와 장표는 늘 파일이 붙는다")
    args.page_html = need_page(*args.page, "--page", LETTER.FORMS) if args.page else ""
    args.words = None if args.page else read_body(args, "메일 글")
    args.pdf = attach_paths([args.pdf])[0] if args.pdf else ""
    args.attach = attach_paths(args.attach)


def cmd_to_me(args, inbox) -> None:
    """로그인한 사람에게 한 통을 바로 보낸다 — 받는 사람을 받는 칸이 없다. 주소는 이 로그인의 메일함(``mail_open.session_url`` — ``--url`` ·
    ``MAILBOX_URL`` 은 안 본다)에서 주소록으로 잇고, 하나로 안 서면 안 보낸다. 받았는지 모르는 실패는 다시 보내지 말라는 말로 멈춘다."""
    url = mail_open.session_url(mail_open.mail_server(), args.session_file, inbox)
    me = mail_people.owner(mail_open.mailbox_hand(url, args.session_file, inbox), url, company_of(args))
    if me is None:
        raise Stop(EXIT_CONFIG, NO_OWNER, stepped=True)
    parts = to_me_letter(args)
    since = EP_COMMAND.stamp(datetime.datetime.now(EP_COMMAND.SEOUL))
    try:
        MAILER.send(**parts, to=me.email, sender=me.email)
    except Exception as exc:   # noqa: BLE001 — 무엇으로 졌든 갈래(mailer.failure)로만 가른다
        raise to_me_stop(MAILER.failure(exc), since) from exc
    files = [name for name, _ in parts["attachments"]]
    print(f"내 메일로 보냈다: {me.email} · {parts['subject']}" + (" · 첫 그림" if parts.get("pictures") else "")
          + (f" · 첨부 {', '.join(files)}" if files else ""))
    print("다음: 몇 초 뒤 받은편지함에 온다고 사람에게 알린다")


def to_me_letter(args) -> dict:
    """to-me 의 인자 → ``mailer.send`` 에 넘길 편지 — 아뜰리에 지면이면 형태대로(``letter.pack``), 아니면 준 글 그대로."""
    if args.page:
        form = args.page[0]
        pdf = pathlib.Path(args.pdf).read_bytes() if args.pdf else None
        picture = page_picture(form, args.page_html) if form in FIRST_PICTURE.VIEWS else None
        parts = LETTER.pack(form, args.subject, args.page_html, pdf=pdf, with_file=args.with_file, picture=picture)
    else:
        html, text, _ = args.words
        parts = {"subject": args.subject.strip(), "html": html, "text": text, "attachments": []}
    more = [(pathlib.Path(p).name, pathlib.Path(p).read_bytes()) for p in args.attach]
    return parts | {"attachments": [*parts["attachments"], *more]}


def to_me_stop(failed, since: str) -> Stop:
    """못 보낸 갈래(``mailer.Failure``) → 이 명령의 멈춤. ``since`` 는 보내기 직전의 시각으로, 받은편지함에서 그 메일을 찾는 자리다."""
    if failed.unsure:
        return Stop(EXIT_FAIL, TO_ME_UNSURE.format(fact=failed.fact, since=since), stepped=True)
    code = EXIT_CONFIG if failed.kind == MAILER.CONFIG else EXIT_FAIL
    return Stop(code, f"못 보냈다 — {failed.fact}\n다음: {TO_ME_NEXT.get(failed.kind, TO_ME_FAILED_NEXT)}", stepped=True)


def to_me_args(q: argparse.ArgumentParser) -> None:
    """to-me 의 인자 — 제목, 지면 · 글 하나, 붙일 파일."""
    q.set_defaults(check=check_to_me_args)
    q.add_argument("--subject", required=True, help="제목 — 붙는 파일의 이름도 이것으로 선다")
    way = q.add_mutually_exclusive_group(required=True)
    way.add_argument("--page", nargs=2, metavar=("형태", "HTML파일"),
                     help=f"아뜰리에에서 받은 지면 — 형태는 {' · '.join(LETTER.FORMS)}. 앱의 「내 메일로 보내기」와 같은 메일이 된다")
    way.add_argument("--body-file", help="글(UTF-8 평문)")
    way.add_argument("--html-file", help="글(UTF-8 HTML)")
    q.add_argument("--pdf", default="", metavar="파일", help="--page deck 에 HTML 대신 붙일 PDF")
    q.add_argument("--with-file", action="store_true", help="--page mail 에 그 HTML 도 파일로 붙인다")
    q.add_argument("--attach", action="append", metavar="파일", help="더 붙일 파일(여러 번)")
    q.add_argument("--company", default="", help="주소록의 회사 값")
