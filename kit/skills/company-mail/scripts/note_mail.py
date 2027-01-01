"""문서함 쪽지가 붙은 메일을 이 PC 의 기록에서 찾아 그 화면의 주소와 누를 첨부를 내고, 쓴 뒤에 읽음 표시를 돌려놓는다 — 문서함 스킬이 첨부를 더블클릭해 받을 때 부른다.

부르는 꼴::

    with note_mail.to_press(keys, session_file) as note:      # 문서 열쇠들(그 문서의 판마다) — 하나라도 붙은 메일을 찾는다
        ...  note.url 의 화면에서 note.press 를 두 번 누른다 ...

어느 메일에 붙은 것인가는 ``attachment --save`` 가 열쇠를 낼 때 적어 둔 것(``kept_letters.papers``)에서 안다. 화면을 여는 것이 메일을 읽음으로 바꾸므로,
안 읽은 메일이었으면 나갈 때 안 읽음으로 돌린다. 못 찾거나 메일함이 답을 안 주면 ``Stop`` 이다."""

from __future__ import annotations

import contextlib
import pathlib
import sqlite3
import sys
from collections.abc import Collection, Iterator
from typing import NamedTuple

import inbox as INBOX
import kept_letters
from mail_find import DEFAULT_SCAN, DRAFTS, SENT, find_mail
from mail_open import open_mailbox, stops_from_mail
from mail_stop import EXIT_CONFIG, EXIT_FAIL, Stop

NOTE_LINK = "a.t_file"       # 메일 화면의 첨부 한 줄 — 두 번 누르면 열린다


class Note(NamedTuple):
    """누를 첨부 하나 — 그 메일 화면의 주소와 ``ep_session.LinkWindow`` 에 줄 누를 것(선택자, 대 볼 글들)."""
    url: str
    press: tuple[str, list[str]]


@contextlib.contextmanager
def to_press(keys: Collection[str], session_file) -> Iterator[Note]:
    """``keys`` 의 문서가 붙은 메일의 ``Note`` — 나갈 때 읽음 표시를 들어올 때로 돌린다."""
    held = _holding({k.lower() for k in keys})
    if not held:
        raise Stop(EXIT_CONFIG, "이 문서가 어느 메일에 붙어 왔는지 이 PC 에 적힌 것이 없다 — 메일로 받은 문서면 company-mail 의 attachment <메일 번호> --save <첨부 번호> 를 "
                                "한 번 부른 뒤 다시 부른다", stepped=True)
    with stops_from_mail(INBOX):
        opened = open_mailbox("", session_file, INBOX)
        mail, note = _first_standing(opened.box, held)
    texts = [note.listed, note.name, pathlib.PurePath(note.name).stem]
    if len(mail.attachments) == 1:
        texts.append("")                             # 하나뿐이면 화면이 이름을 어떻게 적었든 그것이다
    was_unread = mail.unread and mail.folder not in (SENT, DRAFTS)
    try:
        yield Note(f"{opened.url.rstrip('/')}/{INBOX.INBOX_VIEW}/{mail.unid.upper()}?OpenDocument", (NOTE_LINK, texts))
    finally:
        if was_unread:
            _back_to_unread(opened.box, mail)


def _holding(keys: set[str]) -> dict[str, set[str]]:
    """그 열쇠의 문서가 붙은 메일들 — {번호: 그 쪽지의 이름들}. 적어 둔 것을 못 읽으면 없는 것과 같다."""
    try:
        papers = kept_letters.papers()
    except (sqlite3.Error, OSError):
        return {}
    got = {unid: {name for key, name in rows if key in keys} for unid, rows in papers.items()}
    return {unid: names for unid, names in got.items() if names}


def _first_standing(box, held: dict[str, set[str]]) -> tuple:
    """적힌 메일들 가운데 메일함에 아직 있고 첨부 목록에 그 쪽지가 선 첫 통과 그 첨부 — 없으면 마지막 까닭의 ``Stop``."""
    missing = None
    for unid, names in held.items():
        try:
            mail = find_mail(box, INBOX, unid, None, DEFAULT_SCAN)
        except Stop as exc:
            missing = exc
            continue
        note = next((a for a in mail.attachments if a.ecm and a.name in names), None)
        if note:
            return mail, note
        missing = Stop(EXIT_FAIL, "그 메일의 첨부 목록에 이 문서의 쪽지가 없다", stepped=True)
    raise missing


def _back_to_unread(box, mail) -> None:
    """읽음으로 바뀐 메일을 안 읽음으로 돌리고 다시 읽어 본다 — 못 돌렸으면 그렇게 말한다(받은 문서는 그대로 쓴다)."""
    try:
        box.mark_unread(mail)
        back = find_mail(box, INBOX, mail.unid, mail.folder or None, DEFAULT_SCAN).unread
    except (INBOX.MailboxError, Stop):
        back = False
    print("그 메일은 안 읽은 메일이라 안 읽음으로 돌려놓았다 — 보낸 분의 수신확인에는 읽음으로 보일 수 있다" if back else
          f"⚠ 안 읽은 메일이던 「{mail.subject}」 가 읽음으로 바뀌었다 — 안 읽음으로 못 돌렸다. 사람에게 알린다", file=sys.stderr)
