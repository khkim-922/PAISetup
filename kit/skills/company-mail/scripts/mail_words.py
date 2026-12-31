"""메일 한 통을 목록 · 찾기 · 읽기 · 바꾸기가 어떤 한 줄로 적나를 정한다 — 읽음 · 때 · 자리 · 보낸 분 · 제목 · 첨부 수의 낱말과 차례, 보낸 분 · 첨부를 모를 때의 말, `--json` 에 싣는 칸. 줄을 고르고 세는 것은 부르는 명령이 한다."""

from __future__ import annotations

import html as html_lib

import inbox as INBOX
from mail_facts import PLACE_DRAFTS, PLACE_FOLDER, PLACE_INBOX, PLACE_SENT
from mail_find import DRAFTS, SENT, SYSTEM_BOXES, folder_row

UNFILLED_SENDER = "(보낸 분 못 채움)"   # 폴더 줄인데 보낸 분을 하나도 못 읽었다 — 폴더 보기에 주소가 없고 모든편지함에서도 못 채웠다
# --json 이 메일이 선 자리를 대는 낱말 — 시스템 편지함의 줄 폴더 값 → 낱말. 받은편지함은 inbox, 쓰는 사람의 폴더는 folder 다(`mail_facts`)
PLACES = {DRAFTS: PLACE_DRAFTS, SENT: PLACE_SENT, INBOX.TRASH_FOLDER: "trash"}


def fill_note(filled) -> str:
    """폴더 줄 가운데 보낸 분을 못 채운 것의 수와 까닭 — 다 채웠거나 받은편지함이면(``filled`` 가 None) 빈 글자."""
    if filled is None or not filled.missed:
        return ""
    if filled.absent:
        return f"이 메일함에 모든편지함 보기가 없어 폴더 메일 {len(filled.missed)}통의 보낸 분 주소를 못 채웠다"
    return f"보낸 분 주소를 못 채운 폴더 메일 {len(filled.missed)}통(모든편지함 새것 {filled.seen}줄에 없다)"


def place_of(e) -> tuple[str, str]:
    """메일이 선 자리 — (낱말 ``PLACES`` · inbox · folder, 쓰는 사람의 폴더면 그 경로 · 아니면 빈 글자). 보낸편지함 목록의 줄은 sent."""
    if isinstance(e, INBOX.SentEntry):
        return PLACE_SENT, ""
    if not e.folder:
        return PLACE_INBOX, ""
    return (PLACES[e.folder], "") if e.folder in PLACES else (PLACE_FOLDER, e.folder)


def mail_row(e) -> dict:
    """--json 의 메일 한 통 — 목록 줄이 든 칸 그대로. 그 보기가 안 드는 칸(보낸 메일의 읽음 · 첨부 · 보낸 분, 받은 메일의 받는 분 ·
    수신상태)은 None 이다."""
    place, folder = place_of(e)
    row = {"unid": e.unid, "place": place, "folder": folder, "date": e.date, "subject": e.subject}
    if isinstance(e, INBOX.SentEntry):
        return {**row, "unread": None, "files": None, "name": None, "addr": None, "to": sent_to(e), "status": e.status}
    files = None if place == PLACE_DRAFTS else len(e.attachments)   # 임시보관함 보기는 첨부 열을 안 든다(inbox.list_drafts)
    return {**row, "unread": e.unread, "files": files, "name": e.sender.name, "addr": e.sender.addr, "to": None, "status": None}


def unfilled_of(filled) -> int:
    """보낸 분을 못 채운 폴더 메일의 수 — 받은편지함이면(``filled`` 가 None) 0."""
    return len(filled.missed) if filled is not None else 0


def who(sender) -> str:
    """보낸 분 한 사람을 사람 말로 — 이름과 주소가 다 있으면 「이름 <주소>」, 아니면 있는 쪽, 둘 다 없으면 「(보낸 분 없음)」."""
    if sender.name and sender.addr:
        return f"{sender.name} <{sender.addr}>"
    return sender.addr or sender.name or "(보낸 분 없음)"


def who_sent(e) -> str:
    """메일 한 통의 보낸 분 — ``who`` 와 같되, 폴더 줄인데 보낸 분을 하나도 못 읽었으면(폴더 보기에 주소가 없고 모든편지함에서도 못
    채웠다) 「없음」이 아니라 「못 채움」이라 말한다."""
    if folder_row(e) and not (e.sender.name or e.sender.addr):
        return UNFILLED_SENDER
    return who(e.sender)


def other_side(e) -> str:
    """메일 한 통의 상대 — 보낸 메일은 「받는 분 …」(그 줄의 사람 칸에는 받는 분이 선다 · 목록이 준 첫 사람만), 그 밖은 보낸 분(``who_sent``)."""
    return f"받는 분 {who(e.sender)}" if e.folder == SENT else who_sent(e)


def read_word(read: bool, gap: str = "") -> str:
    """읽음 · 안읽음의 말 — 읽음 칸의 낱말은 이 한 자리다(``gap`` 을 「안」 뒤에 끼운다 — 「이미 안 읽음이다」)."""
    return "읽음" if read else f"안{gap}읽음"


def status_tail(s) -> str:
    """보낸편지함 줄 끝(메일 번호 앞)에 붙는 수신상태 — 「 · 수신상태 <낱말>」, 열이 비면 빈 글자. 회수한 메일은 「…회수완료」다."""
    return f" · 수신상태 {s.status}" if s.status else ""


def sent_to(s) -> str:
    """보낸편지함 줄의 받는 분 — 그 보기의 수신인 열은 첫 사람만 든다(모두는 ``read`` · 주소록의 ``find --last``)."""
    return ", ".join(r.addr or r.name or r.notes for r in s.recipients)


def entry_line(e, *, where: bool = False) -> str:
    """받은편지함 · 폴더 목록의 한 줄 — ``where`` 면 날짜 뒤에 든 자리(받은편지함 · 「폴더 <경로>」)를 단다."""
    files = f" · 첨부 {len(e.attachments)}" if e.attachments else ""
    place = f"{where_word(e)} · " if where else ""
    return f"[{read_word(not e.unread)}] {e.date} · {place}{who_sent(e)} · {e.subject}{files} · {e.unid}"


def where_word(e) -> str:
    """메일이 든 자리를 사람 말로 — 받은편지함 · 보낸편지함 · 임시보관함 · 「폴더 <경로>」."""
    if not e.folder:
        return "받은편지함"
    return SYSTEM_BOXES.get(e.folder) or f"폴더 {e.folder}"


def files_unknown(e) -> str:
    """그 메일의 첨부를 모르면 그 말 — 보낸편지함 · 임시보관함 줄도 첨부의 이름을 들지만, 그 칸이 비어 온 것이 「첨부가 없다」인지는 못
    가린다. 알면 빈 글자."""
    return f"첨부 모름 — {SYSTEM_BOXES[e.folder]} 목록의 첨부 칸이 비어 왔다" if e.folder in (SENT, DRAFTS) and not e.attachments else ""


def found_entry(e) -> dict:
    """찾기가 보기에서 바로 고른 줄(색인 밖 새 메일 · 낱말 없는 찾기)의 --json 칸 — ``found_row`` 와 같은 칸이다. 보낸 메일의 사람 칸은 받는
    분이라 ``to`` 에 선다."""
    row = {**mail_row(e), "subject": html_lib.unescape(e.subject), "attached": bool(e.attachments)}
    return {**row, "name": None, "addr": None, "to": e.sender.addr or e.sender.name} if e.folder == SENT else row


def spot(e) -> dict:
    """짝의 --json 이 대는 메일 한 통 — 번호(미리 보기 줄과 같은 대문자)와 선 자리(``place_of``)."""
    place, folder = place_of(e)
    return {"unid": e.unid.upper(), "place": place, "folder": folder}


def pair_row(e, where: bool = True) -> str:
    """미리 보기 · 되살린 자리 줄의 메일 한 통 — 읽음 · 제목 · 보낸 분(· 자리) · 번호."""
    place = f" · {where_word(e)}" if where else ""
    return f"  {read_word(not e.unread)} · {e.subject} · {other_side(e)}{place} · {e.unid.upper()}"
