"""`draft` 명령을 든다 — 폴더 압축과 첫 그림 · 문서함 쪽지를 먼저 챙기고, 새 메일은 `draft_write`, 나머지 출발은 `draft_screen` 의 길로 넘긴다."""

from __future__ import annotations

import pathlib
import tempfile

import folder_zip as FOLDER_ZIP
import inbox as INBOX
import mail_picture
from draft_args import DraftInput
from draft_ecm import ecm_keys, ecm_notes
from draft_screen import draft_on_screen
from draft_tables import ON_SCREEN, given_changes
from draft_write import draft_new
from mail_args import open_mailbox
from mail_picture import page_picture
from mail_stop import EXIT_CONFIG, EXIT_FAIL, Stop
from screen_hand import refuse_ordinary_editor

ZIP_NEXT = ("  가름은 이름만 본다 — 「뺐다」 줄은 저장한 판과 함께 사람에게 보이고 꼭 실어야 할 것만 확인받아 --attach 로 더한다. 「실었다」 줄에 비밀 같은 "
            "것이 보이면 보내기 전에 짚는다")
ZIP_SHOWN = 30   # --attach-zip 이 싣고 뺀 것을 줄로 보이는 수 — 넘으면 남은 수만 낸다


def cmd_draft(args, inbox) -> dict | None:
    """임시메일을 짓는다 — 출발 하나(DRAFT_STARTS)에 바꿀 것(DRAFT_CHANGES) 아무 조합을 한 번에 얹어 임시보관함에 저장한다. 안 나간다.
    --preview 는 저장 없이 보이기만 한다. 첫 그림(``--picture``)은 메일함을 열기 전에 찍는다. 새 메일은 쓰기 화면과 같은 요청으로, 나머지와 그림은 웹메일 편집 화면에서 저장한다. 있는 임시메일을
    고치는 출발(draft)은 문서함 쪽지를 짓기 전에 평소 Edge 를 본다 — 쪽지도 문서함에 빈 임시메일을 세운다. 새 문서를 짓는 출발은 그 메일이
    평소 Edge 에 있을 수 없어 안 본다. ``--attach-zip`` 의 zip 은 임시 폴더에 짓고 이 부름이 끝나면 지운다. ``--json`` 의 칸은 ``saved_fields`` 다 — ``--preview`` 는 칸이 없다."""
    with tempfile.TemporaryDirectory(prefix="company-mail-zip-") as work:
        if args.attach_zip:
            args.inputs = args.inputs._replace(attach=[*args.inputs.attach, *zip_folders(args, pathlib.Path(work))])
        if args.picture or args.no_picture:
            args.inputs = with_picture(args)
        return build_draft(args, inbox)


def zip_folders(args, work: pathlib.Path) -> list[str]:
    """``--attach-zip`` 의 폴더마다 zip 을 ``work`` 에 짓고 그 경로를 낸다 — 무엇을 싣고 뺐는지 보인다. 메일함에 닿기 전에 부른다."""
    out: list[str] = []
    taken = {pathlib.Path(p).name.casefold() for p in args.inputs.attach}
    for i, raw in enumerate(args.attach_zip):
        folder = pathlib.Path(raw).expanduser().resolve()
        try:
            packed = FOLDER_ZIP.pack(folder, pathlib.Path(tempfile.mkdtemp(dir=work, prefix=f"{i}-")), INBOX.DRAFT_ATTACH_BIG)
        except FOLDER_ZIP.FolderZipError as exc:
            raise Stop(EXIT_CONFIG, str(exc)) from exc
        name = packed.path.name
        if name.casefold() in taken:
            raise Stop(EXIT_CONFIG, f"같은 이름의 첨부를 두 번 줬다: {name}")
        taken.add(name.casefold())
        print(f"폴더 압축: {folder} → {name} · 파일 {len(packed.files)} 개 · {packed.path.stat().st_size:,} bytes")
        show_capped("실었다", packed.files)
        show_capped("뺐다", [f"{rel} — {why}" for rel, why in packed.left])
        print(ZIP_NEXT)
        out.append(str(packed.path))
    return out


def with_picture(args) -> DraftInput:
    """글 아래 세울 첫 그림을 찍어 실은 인자 — ``--no-picture`` 면 걷는 꼴이다. 못 찍었으면 받은 그대로고, 임시메일에서 바꿀 것이 그림뿐이었으면 Stop(1)."""
    if args.no_picture:
        return args.inputs._replace(picture_html="")
    form, page = args.picture[0], args.inputs.page
    png = page_picture(form, page)
    if png:
        return args.inputs._replace(picture=png, picture_html=mail_picture.block(form, args.subject or "", page, png))
    if args.start == "draft":
        if given_changes(args) == ["picture"]:
            raise Stop(EXIT_FAIL, "그림을 못 찍어 바꿀 것이 없다 — 임시메일은 그대로다")
        print("⚠ 이 임시메일에 이미 선 그림은 그대로 남는다 — 옛 지면의 그림이면 --no-picture 로 걷는다")
    return args.inputs


def show_capped(word: str, lines: list) -> None:
    """zip 에 싣고 뺀 것의 줄 — 많으면 앞 ``ZIP_SHOWN`` 줄과 남은 수."""
    for line in lines[:ZIP_SHOWN]:
        print(f"  {word}: {line}")
    if len(lines) > ZIP_SHOWN:
        print(f"  {word}: … 그 밖에 {len(lines) - ZIP_SHOWN} 개")


def build_draft(args, inbox) -> dict | None:
    """``cmd_draft`` 의 몸 — 메일함을 열고 출발에 맞는 길로 짓는다."""
    box = open_mailbox(args, inbox)
    if args.start == "draft" and not args.preview:
        refuse_ordinary_editor(args.unid)
    if args.attach_ecm and args.preview:
        print(f"문서함 첨부: 저장할 때 문서 {len(ecm_keys(args))} 개의 지금 판을 가리키는 쪽지를 문서함에서 받아 붙인다 — 미리 보기는 쪽지를 안 짓는다")
    elif args.attach_ecm:
        args.inputs = args.inputs._replace(attach=[*args.inputs.attach, *ecm_notes(args, box)])
    if args.start in ON_SCREEN:
        return draft_on_screen(args, box, inbox)
    return draft_new(args, box, inbox)
