"""메일 한 통의 본문을 글자로 받는다 — 한 번 읽은 메일은 이 PC 에 남긴 것을 다시 쓰고, 임시메일만 늘 서버에서 새로 받는다. 남기는 자리는 `kept_letters`, 글자로 푸는 것은 `visible` 이 한다."""

from __future__ import annotations

import sqlite3

import kept_letters as LETTERS
import visible as VISIBLE
from mail_find import DRAFTS
from mail_stop import log


def mail_text(box, e) -> "LETTERS.Kept":
    """메일 한 통의 본문 — 글(없으면 빈 글) · 걷은 숨긴 덩이 수 · 그림 주소 · 첨부 이름 · 링크. HTML 한 길(``box.body``)이 먼저고 없으면
    평문 조각이다 — read · read-many 가 함께 쓴다. 본문 주소는 메일을 여는 주소가 아니라 읽음이 그대로다. 한 번 받은 본문은 이 PC 에 남겨
    다시 안 받는다(``kept_letters``) — 임시메일만 고쳐 쓰는 글이라 늘 새로 받는다."""
    if e.folder == DRAFTS:
        return text_from_server(box, e)
    try:
        if got := LETTERS.kept(e.unid):
            return got
    except (sqlite3.Error, OSError):
        pass                                 # 남긴 것을 못 읽으면 서버에서 받는다
    letter = text_from_server(box, e)
    if letter.text:
        try:
            LETTERS.keep(e.unid, letter)
        except (sqlite3.Error, OSError) as exc:
            log.warning("읽은 본문을 PC 에 못 남겼다(%s) — 다음에 서버에서 다시 받는다", exc)
    return letter


def text_from_server(box, e) -> "LETTERS.Kept":
    """메일 한 통의 본문을 서버에서 받아 글자로 — ``mail_text`` 의 답과 같은 꼴. 표는 행마다 한 줄이다(``visible.body``) — 칸마다 줄이면 어느
    숫자가 어느 칸 것인지 못 가린다."""
    files = tuple(a.name for a in e.attachments)
    markup = box.body(e)
    if markup is None:
        return LETTERS.Kept(VISIBLE.invisible(box.body(e, "text") or "")[0], 0, (), files)
    view = VISIBLE.body(markup)
    return LETTERS.Kept(view.text, view.hidden, view.images, files, view.links)
