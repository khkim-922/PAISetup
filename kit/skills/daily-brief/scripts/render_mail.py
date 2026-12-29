"""보고 글 한 장으로 이메일 보고 한 통을 짓는다 — 제목(「[메일 비서] 오늘의 한마디 — 12/28(월) 07:30 보고」)과 그 길이, 붙여 드리는 보고 창의 파일 이름이 여기서 정해지고, 본문은 `mail_page` 가 엮으며 보내지는 않는다."""

from __future__ import annotations

import datetime as dt

from areas import Areas
from brief_inline import readable
from brief_text import parse
from choices import DAY
from folk import Known
from job_words import short_day
from mail_look import MailSkin, sheet
from mail_page import body_part, head_part, preview_of
from mail_plain import plain_of
from mail_read import read
from render_ink import Ink

MAIL_TAG = "[메일 비서]"
SUBJECT_MAX = 140                              # 제목의 글자 수 — 넘으면 한마디를 자른다. 어느 보고인가(날 · 시각)는 늘 남는다


def subject_of(big: str, made: dt.datetime, slot: str, slot_day: dt.date | None) -> str:
    """제목 — 「[메일 비서] 오늘의 한마디 — M/D(요일) 시각 보고」. 휴대폰의 목록은 앞의 서른 자쯤만 보여 한마디가 앞에 선다. 날은 칸의 날(`slot_day`)이고, 없으면 지은 날이다."""
    tail = f" — {short_day(slot_day or made.date())} {slot} 보고"
    words, room = " ".join(readable(big).split()), SUBJECT_MAX - len(MAIL_TAG) - len(tail) - 1
    return f"{MAIL_TAG} {words if len(words) <= room else words[:room - 1] + '…'}{tail}"


def file_name(made: dt.datetime, slot: str, slot_day: dt.date | None) -> str:
    """붙여 드리는 보고 창의 이름 — 「일일 보고 12-28 0730.html」. 제목과 같은 날과 시각이다."""
    return f"일일 보고 {slot_day or made.date():%m-%d} {slot.replace(':', '')}.html"


def mail_sheet(text: str, made: dt.datetime, slot: str, slot_day: dt.date | None, mailbox: str | None, folk: Known, areas: Areas, way: str = DAY, window: str = "") -> dict:
    """보고 글 한 장 → 메일 한 장 {subject, html, text, files}. `mailbox` 가 있으면 일의 이름이 웹메일 링크로 서고, `way` 는 하실 일이 서는 차례(`choices.WAYS`), `window` 는 붙여 드릴 보고 창의
    파일 이름이다 — `files` 가 (사용자 폴더의 이름, 받으실 이름)으로 든다. 머리의 날과 시각은 늘 지은 때(`made`)다 — 저녁 칸의 보고가 자정 뒤에 지어지면 제목은 그 칸의 날, 머리는 다음 날이다."""
    m = read(parse(text), Ink(mailbox, skin=MailSkin, folk=folk, areas=areas), made)
    file = file_name(made, slot, slot_day) if window else ""
    head, body, subject = head_part(m), body_part(m, way, file), subject_of(m.big, made, slot, slot_day)
    return {"subject": subject, "html": sheet(subject, preview_of(m), head, body), "text": plain_of(head + body), "files": [[window, file]] if window else []}
