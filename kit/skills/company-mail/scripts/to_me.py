"""`to-me` 명령을 든다 — 로그인한 사람에게 글 · 파일 · 아뜰리에 지면을 웹메일로 보낸다: 새 메일을 임시보관함에 세우고, 묻지 않고 그 [보내기]를 누른다. 받는 사람은 못 고르고, 본인 주소를 하나로 못 가리면 안 보낸다."""

from __future__ import annotations

import argparse
import contextlib
import pathlib

import first_picture as FIRST_PICTURE
import letter as LETTER
import mail_open
import mail_people
import mail_picture
from draft_screen import land_on_screen
from draft_text import body_view, has_data_image
from draft_write import picture_plan, picture_stops, save_new, show_saved_tail
from ep_command import notes_key
from given_files import attach_paths, need_page, plain_html, read_body
from mail_args import company_of, open_mailbox
from mail_send import press_send
from mail_stop import EXIT_CONFIG, EXIT_FAIL, Stop
from screen_hand import HandStopped, draft_hand

NO_OWNER = ("로그인한 사람의 주소를 주소록에서 하나로 못 가렸다 — 아무것도 안 보냈다\n다음: 사람에게 제 주소를 묻고 draft new --to <그 주소> 로 "
            "임시보관함에 지어, 다른 메일처럼 확인받고 보낸다")
LEFT_IN_DRAFTS = ("안 나갔다 — {why}. 임시메일은 임시보관함에 있다({unid})\n다음: 같은 명령을 다시 부르지 않는다(임시메일이 하나 더 선다). 사람에게 이 말을 "
                  "알리고, preview-send {unid} 로 지금 판을 보아 받는 사람이 본인 하나면 그 열쇠로 send-draft 한다 — Edge 에 못 붙었다는 까닭이면 스킬 "
                  "ep-login 을 먼저 한다. 또 멈추면 사람이 웹메일 임시보관함에서 열어 [보내기]를 누른다")
NOT_ONLY_ME = ("저장한 임시메일의 받는 사람이 본인 하나가 아니다 — 안 보냈다({unid})\n다음: preview-send {unid} 로 받는 사람을 사람에게 보이고, 어떻게 할지는 "
               "사람이 정한다")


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
    args.pdf = attach_paths([args.pdf], to_draft=True)[0] if args.pdf else ""
    args.attach = attach_paths(args.attach, to_draft=True)


def cmd_to_me(args, inbox) -> None:
    """로그인한 사람에게 한 통을 웹메일로 보낸다 — 받는 사람을 받는 칸이 없다. 메일함은 이 로그인의 것(``mail_open.session_url`` — ``--url`` ·
    ``MAILBOX_URL`` 은 안 본다)이고 본인 주소는 주소록에서 잇는다. 차례는 저장 → 지금 판 받기(``stand``) → 받는 사람이 본인뿐인가 → [보내기]
    (``press_send``)이고, 보낸편지함에 서야 「보냈다」다. 못 보내면 다른 길로 돌려 보내지 않고 임시메일을 둔 채 멈춘다."""
    args.url = mail_open.session_url(mail_open.mail_server(), args.session_file, inbox)
    box = open_mailbox(args, inbox)
    me = mail_people.owner(box, args.url, company_of(args))
    if me is None:
        raise Stop(EXIT_CONFIG, NO_OWNER, stepped=True)
    plan = to_me_plan(args, inbox, me)
    args.unid = save_new(args, box, inbox, plan)
    with left_in_drafts(args.unid):
        state, args.confirm = stand(args, box, inbox, plan)
        refuse_others(state, me, args.unid)
        press_send(args, box, inbox)
    files = [f.name for f in plan["attachments"]]
    print(f"내 메일로 보냈다(웹메일 [보내기]): {me.email} · {plan['subject']}" + (" · 첫 그림" if plan["picture"] else "")
          + (f" · 첨부 {', '.join(files)}" if files else "") + " · 보낸편지함에 섰다")


def to_me_plan(args, inbox, me) -> dict:
    """to-me 의 인자 → 새 메일의 계획(``draft_write.save_new`` 가 받는 꼴) — 아뜰리에 지면이면 형태대로(``page_parts``), 아니면 준 글 그대로다.
    같은 이름의 첨부가 둘이면 Stop(2) — 웹메일은 이름으로만 갈라 하나가 다른 하나를 가린다."""
    if args.page:
        parts = page_parts(args)
    else:
        html, body, is_html = args.words
        parts = {"subject": args.subject.strip(), "html": html, "body": body, "is_html": is_html, "attachments": [], "picture": None, "png": None}
    files = [*parts["attachments"], *((pathlib.Path(p).name, pathlib.Path(p).read_bytes()) for p in args.attach)]
    if len({name for name, _ in files}) < len(files):
        raise Stop(EXIT_CONFIG, f"같은 이름의 첨부가 둘이다: {', '.join(name for name, _ in files)}")
    return parts | {"attachments": [inbox.DraftFile(name=n, data=d) for n, d in files], "options": {},
                    "to": [inbox.DraftPerson(notes=me.notes, email=me.email, name=me.name)], "cc": [], "bcc": []}


def page_parts(args) -> dict:
    """아뜰리에 지면 → 제목 · 글 · 첨부 · 첫 그림 덩이(``picture``)와 그 PNG(``png``) — 무엇이 본문이고 무엇이 붙나는 ``letter.pack`` 이 정한다."""
    form, page = args.page[0], args.page_html
    packed = LETTER.pack(form, args.subject, page, pdf=pathlib.Path(args.pdf).read_bytes() if args.pdf else None, with_file=args.with_file)
    png = mail_picture.page_picture(form, page) if form in FIRST_PICTURE.VIEWS else None
    html = packed.get("html") or plain_html(packed["text"])
    return {"subject": packed["subject"], "html": html, "body": body_view(html).text, "is_html": "html" in packed, "attachments": packed["attachments"],
            "picture": mail_picture.block(form, packed["subject"], page, png) if png else None, "png": png}


def stand(args, box, inbox, plan: dict) -> tuple[dict, str]:
    """저장한 임시메일을 나갈 판으로 세운다 — 그림이 들면 편집 화면에서 넣고, 아니면 저장한 글이 그대로 들었나 본다. 내는 것 — (편집 화면이
    든 지금 판, 그 확인 열쇠)."""
    if plan["picture"] or has_data_image(plan["html"]):
        with picture_stops(args.unid, again_words(args)):
            answer, _, _ = land_on_screen(args, box, inbox, picture_plan(args.unid, plan))
        if plan["png"] and mail_picture.landed(box, inbox, args.unid, plan["png"])[0] is False:
            print("⚠ 첫 그림이 저장한 메일에서 깨졌다 — 붙은 파일은 온전하니 그대로 보낸다. 사람에게 알린다")
        if answer.get("token"):
            return answer["state"], answer["token"]
    else:
        show_saved_tail(box, inbox, args.unid, plan)
    answer = draft_hand(args, "inspect")
    return answer["state"], answer["token"]


def again_words(args) -> str:
    """그림만 다시 넣을 때 ``draft draft`` 에 줄 인자 — 문서와 글은 그 HTML 통째로, 웹페이지 · 장표는 첫 그림으로."""
    if args.page and args.page[0] in FIRST_PICTURE.VIEWS:
        return f'--picture {args.page[0]} "{args.page[1]}"'
    return f'--html-file "{args.page[1] if args.page else args.html_file}"'


def refuse_others(state: dict, me, unid: str) -> None:
    """편집 화면의 판에서 받는 사람 · 참조 · 숨은참조가 다 본인인가 — 아니면 Stop(1). 확인을 안 묻고 누르는 [보내기]라 나갈 판에서 본다."""
    mine = {notes_key(me.notes), notes_key(me.email)}
    people = {notes_key(n) for field in mail_people.FIELD_WORDS for n in state[field]}
    if not people or people - mine:
        raise Stop(EXIT_FAIL, NOT_ONLY_ME.format(unid=unid), stepped=True)


@contextlib.contextmanager
def left_in_drafts(unid: str):
    """[보내기]를 누르기 전에 화면 손이 멈췄으면 임시메일이 남아 있다는 말과 그것을 잇는 걸음으로 Stop(1) — 종료 값의 걸음대로 같은 명령을 다시
    부르면 임시메일이 하나 더 선다. 누른 뒤의 멈춤은 ``press_send`` 의 말 그대로다."""
    try:
        yield
    except HandStopped as stop:
        raise Stop(EXIT_FAIL, LEFT_IN_DRAFTS.format(why=stop.hand_said, unid=unid), stepped=True) from stop


def to_me_args(q: argparse.ArgumentParser) -> None:
    """to-me 의 인자 — 제목, 지면 · 글 하나, 붙일 파일."""
    q.set_defaults(check=check_to_me_args)
    q.add_argument("--subject", required=True, help="제목 — 붙는 파일의 이름도 이것으로 선다")
    way = q.add_mutually_exclusive_group(required=True)
    way.add_argument("--page", nargs=2, metavar=("형태", "HTML파일"),
                     help=f"아뜰리에에서 받은 지면 — 형태는 {' · '.join(LETTER.FORMS)}. 문서는 지면이 본문, 웹페이지 · 장표는 첫 그림과 첨부로 선다")
    way.add_argument("--body-file", help="글(UTF-8 평문)")
    way.add_argument("--html-file", help="글(UTF-8 HTML)")
    q.add_argument("--pdf", default="", metavar="파일", help="--page deck 에 HTML 대신 붙일 PDF")
    q.add_argument("--with-file", action="store_true", help="--page mail 에 그 HTML 도 파일로 붙인다")
    q.add_argument("--attach", action="append", metavar="파일", help="더 붙일 파일(여러 번)")
    q.add_argument("--company", default="", help="주소록의 회사 값")
