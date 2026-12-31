"""메일에 붙은 것을 보이고 받는다 — 첨부 목록과 `attachment` 명령, 문서함 첨부의 문서 열쇠, 본문 그림을 어느 폴더에 남기나. 저장 이름은 `attachments`, 그림을 거르는 것은 `body_images` 가 정한다."""

from __future__ import annotations

import argparse
import pathlib
import sqlite3

import attachments as ATTACHMENTS
import body_images as BODY_IMAGES
import kept_letters as LETTERS
from mail_args import open_mailbox
from mail_find import SENT, find_mail
from mail_kept import save_folder
from mail_stop import EXIT_CONFIG, EXIT_FAIL, Stop, log
from mail_words import files_unknown, other_side, where_word, who_sent

IMAGES_DIR = "body-images"    # 본문 그림을 받는 자리 — 그 메일의 첨부 자리 아래


def show_body_images(box, inbox, unid: str, images, save: bool) -> None:
    """본문 그림의 줄 — ``save`` 면 받아(``save_body_images``) 그림마다 결과를 대고(``word_image``), 아니면 수와 다음 걸음만 댄다."""
    if not save:
        print(f"본문 그림 {len(images)} 장 — 글의 [그림 N] 자리다. 그림에 든 것이 물음에 걸리면 같은 명령에 --images 로 받아 연다")
        return
    for r in save_body_images(box, inbox, unid, images):
        print(word_image(r))


def save_body_images(box, inbox, unid: str, images) -> list[dict]:
    """본문 그림들을 곁의 ``body_images`` 로 받아 임시 폴더(``SAVE_ROOT`` / unid / ``IMAGES_DIR``)에 남긴다 — 그림마다의 결과(dict). 그림
    한 장을 메일함이 안 주면 그 그림만 안 받은 것으로 서고, 끊긴 세션은 명령 전체를 멈춘다(``body_images.refusing``)."""
    fetch = BODY_IMAGES.refusing(box.body_image, through=(inbox.SessionExpired,), refuse=(inbox.MailboxError,))
    return BODY_IMAGES.save(list(images), fetch, save_folder(unid, IMAGES_DIR))


def word_image(r: dict) -> str:
    """받은 그림 하나의 결과를 한 줄로 — 남긴 자리 · 꼴 · 치수(줄였으면 받은 치수) · 덧말, 앞 그림과 같으면 그 번호, 안 받았으면 그 까닭."""
    if "path" in r:
        size = f" · {r['px']}" if r.get("px") else ""
        was = f"(줄였다 — 받은 치수 {r['shrunk_from']})" if r.get("shrunk_from") else ""
        note = f" · {r['note']}" if r.get("note") else ""
        return f"그림 {r['no']}: {r['path']} · {r['kind']}{size}{was}{note}"
    if "same_as" in r:
        return f"그림 {r['no']}: 그림 {r['same_as']} 과 같다"
    return f"그림 {r['no']}: 안 받았다 — {r['skipped']}"


def print_attachments(e) -> list[str]:
    """메일 한 통의 첨부를 번호와 함께 한 줄씩 찍고 그 이름들을 차례대로 낸다 — 문서함(ECM) 첨부는 크기와 열쇠를 꺼내는 다음 걸음을 단다."""
    for i, a in enumerate(e.attachments, start=1):
        if a.ecm:
            print(f"첨부 {i}: {a.name} · {a.size_kb}KB · 문서함(ECM)에 있다 — attachment --save {i} 가 문서 열쇠를 꺼내 스킬 company-ecm 으로 넘긴다")
        else:
            print(f"첨부 {i}: {a.name}")
    return [a.name for a in e.attachments]


def cmd_attachment(args, inbox) -> dict:
    """메일 한 통의 첨부를 보이고(``show_attachments``) 고른 것(``attachment_picks``)을 받는다 — 문서함 첨부는 열쇠만 대고
    (``show_ecm_keys``) 파일 첨부는 받아 남긴다(``save_attachments``). 첨부가 없거나 ``--save`` 를 안 줬으면 보이기만 한다.
    첨부를 모르는 메일(칸이 비어 온 보낸 · 임시 메일 — ``files_unknown``)은 Stop(1)이다 — 「없다」로 안 낸다.
    ``--json`` 의 칸 — ``from``(읽기와 같다) · ``files``(첨부의 이름 — 번호 차례) · ``keys``(고른 것 가운데 문서함 문서의 이름 · 열쇠) · ``saved``(받아 남긴
    파일마다의 첨부 이름과 그 자리 — 이름이 겹치거나 못 쓰는 글자가 들면 저장 이름이 첨부 이름과 다르다)."""
    box = open_mailbox(args, inbox)
    e = find_mail(box, inbox, args.unid, args.folder, args.scan)
    if unknown := files_unknown(e):
        raise Stop(EXIT_FAIL, f"제목: {e.subject} · {where_word(e)}\n{unknown}. 첨부가 없다는 뜻이 아니다\n{FILES_UNKNOWN_NEXT}", stepped=True)
    show_attachments(e, args.save)
    fields = {"from": "" if e.folder == SENT else who_sent(e), "files": [a.name for a in e.attachments], "keys": [], "saved": []}
    if not e.attachments or args.save is None:
        return fields
    picks = attachment_picks(e.attachments, args.save)
    fields["keys"] = show_ecm_keys(box, e, [p for p in picks if p[1].ecm])
    fields["saved"] = save_attachments(box, e, [p for p in picks if not p[1].ecm], args.out)
    return fields


FILES_UNKNOWN_NEXT = "다음: 첨부가 있어야 할 메일이면 사람이 웹메일에서 열어 본다 — 보낸 · 임시 메일의 첨부는 목록에 이름이 선 것만 이 손이 받는다"


def show_attachments(e, save) -> None:
    """첨부 명령의 머리 — 제목 · 상대(``other_side``) 줄, 그 아래 첨부 목록(없으면 「첨부가 없다」), ``--save`` 를 안 줬으면 받는 길 한 줄."""
    print(f"제목: {e.subject} · {other_side(e) if e.folder == SENT else f'보낸 분: {who_sent(e)}'}")
    if not e.attachments:
        print("첨부가 없다.")
        return
    print_attachments(e)
    if save is None:
        print("— 받으려면 --save <번호> 나 --save all")


def attachment_picks(attachments, save: str) -> list[tuple]:
    """``--save`` 값이 고른 첨부 — (첨부 번호, 첨부)들. 번호는 목록이 보인 그 번호(1 부터)이고 ``all`` 은 다다. 번호가 아니거나 밖이면
    Stop(2)."""
    numbered = list(enumerate(attachments, start=1))
    if save == "all":
        return numbered
    try:
        index = int(save)
        pick = numbered[index - 1] if index >= 1 else None
    except (ValueError, IndexError):
        pick = None
    if pick is None:
        raise Stop(EXIT_CONFIG, f"첨부 번호가 아니다: {save!r} — 1 부터 {len(attachments)} 까지")
    return [pick]


def show_ecm_keys(box, e, picks: list[tuple]) -> list[dict]:
    """고른 문서함(ECM) 첨부마다 문서 열쇠를 대고 여는 길을 말한다 — 쪽지라 파일로 안 남긴다. 문서는 company-ecm 의 read 가 그 열쇠로
    받아 글자를 뽑는다. 열쇠는 메일 곁에 남겨(``kept_letters``) 그 글로도 메일을 찾게 한다. 내는 것 — 첨부마다 ``{"name", "key"}``."""
    keys = []
    for _, a in picks:
        key = box.ecm_key(e, a)
        print(f"문서함(ECM) 문서: {a.name} · 열쇠 {key} — 스킬 company-ecm 의 read {key} 로 연다")
        keys.append({"name": a.name, "key": key})
    try:
        LETTERS.keep_papers(e.unid, keys)
    except (sqlite3.Error, OSError) as exc:
        log.warning("문서함 문서의 열쇠를 PC 에 못 남겼다(%s) — 그 문서의 글로는 이 메일이 안 찾아진다", exc)
    return keys


def save_attachments(box, e, picks: list[tuple], out: str | None) -> list[dict]:
    """고른 파일 첨부를 받아 폴더(``attachment_dir``)에 남기고 남긴 자리를 댄다. 저장 이름은 이 메일에서 파일로 남길 첨부 전부를 두고
    가른다(``ATTACHMENTS.file_names``) — 같은 이름의 첨부 둘이 한 경로에 덮어쓰이지 않고, 몇 번을 골라 받든 같은 이름이다. 내는 것 — 첨부마다
    ``{"name", "path"}``."""
    if not picks:
        return []
    where = attachment_dir(e, out)
    names = ATTACHMENTS.file_names({no: a.name for no, a in enumerate(e.attachments, start=1) if not a.ecm}, reserved=(IMAGES_DIR,))
    saved = []
    for no, a in picks:
        data = box.attachment(e, a)
        path, note = ATTACHMENTS.keep(where, names[no], a.name, data)
        saved.append({"name": a.name, "path": str(path)})
        print(f"받았다: {path} · {len(data)} bytes" + (f" · {note}" if note else ""))
    return saved


def attachment_dir(e, out: str | None) -> pathlib.Path:
    """첨부를 남길 폴더 — ``--out`` 을 줬으면 그 폴더, 아니면 임시 폴더 아래 ``SAVE_ROOT`` / 그 메일의 unid."""
    return pathlib.Path(out).expanduser() if out else save_folder(e.unid)


def attachment_args(q: argparse.ArgumentParser) -> None:
    """첨부의 인자 — 받을 번호 · 폴더."""
    q.add_argument("--save", default=None, help="받을 첨부 번호나 all")
    q.add_argument("--out", default=None, help="받을 폴더 — 없으면 임시 폴더 아래")
