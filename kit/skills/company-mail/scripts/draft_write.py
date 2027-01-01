"""새 메일을 쓰기 화면의 [임시저장]과 같은 요청으로 저장하고, 본문에 그림이 들면 그림은 이어서 편집 화면이 넣게 한다 — 저장하기 앞에 무엇을 보이나, 저장한 판에 넣은 글이 그대로 들었나 보고 붙은 서명을 보이기, 저장이 섰는지 모르면 다시 저장하지 않게 멈추기."""

from __future__ import annotations

import contextlib
import pathlib

import mail_people
from draft_book import book_people, group_people
from draft_options import options_of, show_options
from draft_screen import pictures_only, save_on_screen
from draft_state import SAVE_UNSURE_NEXT, draft_fields, saved_fields
from draft_tables import warn_unmeasured
from draft_text import SIGNATURE_TAIL, after_text, has_data_image, marked_text, not_landed, show_body, without_data_images
from mail_open import MAILFILE_NUMBER
from mail_stop import EXIT_CONFIG, EXIT_FAIL, Stop
from people_words import DIRECTORY_FIND, people_lines, show_people
from screen_hand import HandStopped, show_on_screen

SIGNATURE_WORD = ("서명: 웹메일 설정에 서명이 켜져 있으면 저장할 때 글 아래 붙는다 — 글 끝에 이름 · 서명을 쓰지 않는다(두 번 선다). "
                  "저장한 판이 붙은 서명을 보인다")
NEW_PREVIEW_HEAD = "임시보관함에 저장할 메일 — 아직 저장도 안 했다 · 저장해도 안 나간다"
NEW_PREVIEW_NEXT = "저장은 같은 인자에서 --preview 를 뺀다."
NEW_SAVED_NEXT = ("사람이 「보내」라고 했으면 preview-send {unid} 로 지금 판과 보내기 열쇠를 받아 보이고 확인받는다. 더 고칠 것은 "
                  "draft draft {unid} … 로 같은 임시메일을 고친다. 사람이 띄운 창에서 직접 [보내기]를 눌러도 된다.")

BROKEN_SAVE = ("임시메일은 섰는데({unid}) 저장한 판의 글이 넣은 글과 다르다 — 글자가 깨졌거나 빠졌다. 이대로 보내지 않는다 · 같은 명령을 다시 부르지 "
               "않는다(임시메일이 하나 더 선다)\n다음: draft draft {unid} 에 같은 글을 줘 웹메일 편집 화면으로 다시 넣고, read {unid} "
               "--folder \"(Drafts)\" 로 글과 서명이 그대로인지 본다. 서명은 글을 다시 넣어도 안 고쳐진다 — 깨졌으면 사람에게 알리고 그 임시메일은 안 쓴다")
PICTURE_LEFT = ("임시메일은 섰다({unid}) — 글 · 받는 사람 · 첨부는 들었고 그림만 못 넣었다: {why}\n다음: 같은 명령을 다시 부르지 않는다"
                "(임시메일이 하나 더 선다). draft draft {unid} 에 {again} 만 줘 그림을 다시 넣는다 — Edge 에 못 붙었다는 까닭이면 스킬 ep-login 을 먼저 한다. 또 멈추면 사람에게 "
                "그림 없이 보낼지 묻는다")
PICTURE_UNSURE = ("{why}\n다음: 같은 명령을 다시 부르지 않는다(임시메일이 하나 더 선다) — 임시메일 {unid} 는 이미 섰다. 사람에게 알리고 read {unid} "
                  "--folder \"(Drafts)\" 로 지금 판을 본 뒤, 그림만 빠졌으면 draft draft {unid} 에 {again} 만 줘 다시 넣는다")


def plan_draft(args, box, inbox) -> dict:
    """저장할 임시메일을 짓는다 — 저장하지 않는다. 글 · 첨부 · 주소는 ``mail_parts`` 가 인자에서 읽는다. 제 사본 숨은참조는 안
    붙인다 — 웹메일로 보낸 메일은 보낸편지함에 남는다."""
    parts = mail_parts(args)
    plan = {"picture": args.inputs.picture_html} | {k: parts[k] for k in ("subject", "html", "body", "is_html")} | {"options": options_of(args)}
    plan["attachments"] = [inbox.DraftFile(name=n, data=d) for n, d in parts["attachments"]]
    people, plan["chart"] = book_people(box, inbox, args, {k: parts[k] for k in ("to", "cc", "bcc")},
                                        "사람이 웹메일에서 직접 보낸다")
    for field, groups in group_people(args, box, inbox).items():
        people[field] = people.get(field, []) + groups
    return plan | people


def show_draft_plan(plan: dict) -> None:
    """새 메일 한 통을 다 보인다 — 받는 사람 · 참조 · 숨은참조의 명단 · 제목 · 글 · 첨부."""
    if plan["chart"]:
        print(f"받는 사람은 받아 둔 조직도({plan['chart']} 판)에서 이었다 — 인사가 바뀌었으면 {DIRECTORY_FIND} --tree --fresh 로 갱신한 뒤 다시 본다")
    for field, word in mail_people.FIELD_WORDS.items():
        show_people(word, plan[field])
    show_options(plan["options"], fresh=True)
    print(f"제목: {plan['subject']}")
    show_body(plan, "메일 글")
    print("---")
    if plan["picture"]:
        print("첫 그림: 글 바로 아래 세운다")
    if plan["attachments"]:
        print(f"첨부 {len(plan['attachments'])} 개:")
        for i, f in enumerate(plan["attachments"], 1):
            print(f"  {i}. {f.name} · {max(1, len(f.data) // 1024)}KB")


def show_saved_tail(box, inbox, unid: str, plan: dict) -> None:
    """저장한 새 메일을 되읽어, 넣은 글이 깨졌거나 빠졌으면 Stop(1) 이고, 아니면 글 뒤에 붙은 것(서명)을 보인다 — 서명은 웹메일 설정이 켰을 때 저장하며 붙고, 켰는지는 이
    PC 가 미리 모른다. 판에서 읽은 그대로라 「서명이 붙나 · 끝에 이름을 쓸까」 를 짐작하지 않게 한다. 못 읽으면(끊긴 세션도) 그 말만 내고
    멈추지 않는다 — 저장은 이미 섰고, 멈추면 같은 메일을 다시 저장하게 된다."""
    try:
        markup, why = box.body(unid), "본문이 없다"
    except inbox.MailboxError as exc:
        markup, why = None, str(exc)
    if markup is None:
        print(f"⚠ 저장은 섰는데 저장한 판을 못 읽었다({why}) — 글이 그대로 들었나도 못 봤다. 같은 명령을 다시 부르지 않는다(임시메일이 하나 더 선다). 서명이 붙었나는 "
              "preview-send 의 판이나 웹메일에서 본다")
        return
    if not_landed(markup, [plan["html"]]):
        raise Stop(EXIT_FAIL, BROKEN_SAVE.format(unid=unid), stepped=True)
    tail = after_text(markup, plan["body"])
    if tail:
        print(f"--- 글 뒤에 붙은 것(서명) — 저장한 판 그대로다. 글 끝에 이름 · 서명을 또 쓰지 않는다 ---\n{tail[-SIGNATURE_TAIL:]}\n---")
    elif tail is not None:
        print("서명: 안 붙었다 — 웹메일 설정에서 서명이 꺼졌거나 서명 문서를 못 받았다. 끝인사 · 이름은 글에 쓴 그대로 나간다")
    else:
        print("저장한 판에서 넣은 글의 끝을 못 찾아 서명이 붙었나를 못 가렸다 — 띄운 창에서 본다")


def draft_new(args, box, inbox) -> dict | None:
    """새 메일의 길 — 계획을 짓고(``plan_draft``) ``--preview`` 면 보이기만, 아니면 쓰기 화면의 요청으로 저장한다(``save_new``). 본문에 그림이
    들면 그 임시메일에 그림을 넣고(``put_pictures``), 안 들면 저장한 판 · 서명 · 창 · 다음 걸음을 낸다."""
    plan = plan_draft(args, box, inbox)
    if args.preview:
        print(NEW_PREVIEW_HEAD)
        show_draft_plan(plan)
        print(SIGNATURE_WORD)
        print(NEW_PREVIEW_NEXT)
        return None
    unid = save_new(args, box, inbox, plan)
    if plan["picture"] or has_data_image(plan["html"]):
        return put_pictures(args, box, inbox, unid, plan)
    print(f"임시보관함에 저장했다(안 나갔다): {plan['subject']} · {unid}")
    show_draft_plan(plan)
    warn_unmeasured(args)
    show_saved_tail(box, inbox, unid, plan)
    shown = show_on_screen(args, unid)
    print(NEW_SAVED_NEXT.format(unid=unid))
    return saved_fields(args, unid, shown, draft_fields(plan["subject"], people_lines(plan["to"]), people_lines(plan["cc"]),
                                                        [f.name for f in plan["attachments"]]))


def put_pictures(args, box, inbox, unid: str, plan: dict) -> dict:
    """글만 저장한 새 메일(``unid``)에 웹메일 편집 화면으로 그림을 넣고 저장한 판을 낸다(``picture_plan``)."""
    again = " · ".join(word for word, have in (("같은 --html-file", has_data_image(plan["html"])), ("같은 --picture", plan["picture"])) if have)
    with picture_stops(unid, again):
        return save_on_screen(args, box, inbox, picture_plan(unid, plan))


def picture_plan(unid: str, plan: dict) -> dict:
    """새 메일 계획의 그림을 글만 저장한 임시메일(``unid``)에 넣는 편집 화면의 계획 — 첫 그림은 그 덩이만, 글에 박힌 그림은 글 통째로."""
    return pictures_only(unid, html=plan["html"] if has_data_image(plan["html"]) else None, picture=plan["picture"], stood=plan["html"])


@contextlib.contextmanager
def picture_stops(unid: str, again: str):
    """그림을 넣다 어디서 멈추든 Stop(1)이고 그 메일에 그림만 다시 넣는 걸음(``again`` — 그때 줄 인자)을 댄다 — 임시메일은 이미 서 있어,
    종료 값의 걸음대로 같은 명령을 다시 부르면 하나 더 선다."""
    try:
        yield
    except HandStopped as stop:
        raise Stop(EXIT_FAIL, PICTURE_LEFT.format(unid=unid, why=stop.hand_said, again=again), stepped=True) from stop
    except Stop as stop:
        if stop.stepped:
            raise
        raise Stop(EXIT_FAIL, PICTURE_UNSURE.format(unid=unid, why=stop, again=again), stepped=True) from stop


def save_new(args, box, inbox, plan: dict) -> str:
    """새 메일 계획을 임시보관함에 저장하고 그 unid 를 낸다 — 글에 박힌 그림은 걷고 저장한다(``put_pictures`` 가 넣는다). 첨부 자리는 메일함 주소의 파일 번호(사번)가 정한다(없으면 Stop(2)).
    메일함 손이 막은 설정 오류는 그 말로 Stop(2), 저장을 보낸 뒤 섰는지 못 가렸으면 다시 저장하지 말라는 걸음으로 Stop(1)."""
    empno = MAILFILE_NUMBER.search(args.mailbox_url)
    if not empno:
        raise Stop(EXIT_CONFIG, "메일함 주소에 파일 번호(사번)가 없어 첨부 자리를 못 정한다 — --url 을 확인한다")
    try:
        return box.save_draft(plan["subject"], plan["to"], cc=plan["cc"], bcc=plan["bcc"], html_body=marked_text(without_data_images(plan["html"])),
                              files=plan["attachments"], empno=empno.group(1), options=inbox.DraftOptions(**plan["options"]))
    except inbox.MailboxConfigError as exc:
        raise Stop(EXIT_CONFIG, str(exc), stepped=False) from exc
    except inbox.DraftUnsure as exc:
        raise Stop(EXIT_FAIL, f"{exc}\n{SAVE_UNSURE_NEXT}", stepped=True) from exc


def mail_parts(args) -> dict:
    """새 메일의 인자 → 제목 · 글 · 첨부(이름, 바이트) · 받는 사람 셋. 글 · 첨부 경로는 ``check_draft_args`` 가 읽어 둔 것이다."""
    html, body, is_html = args.inputs.body
    files = [(pathlib.Path(p).name, pathlib.Path(p).read_bytes()) for p in args.inputs.attach]
    return {"subject": args.subject.strip(), "html": html, "body": body, "is_html": is_html, "attachments": files,
            **args.inputs.addresses}
