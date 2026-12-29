"""비서가 여쭙지 않고 내 일정에 넣어 둔 약속들을 보고 글의 「알아서 해 둔 것」 절에서 읽는다 — 이름 · 넣은 까닭 · 시작과, 「일정에서 빼기」 단추가 설 열쇠까지이고 화면은 `frame_kept` 가 그린다. 절은 `unattended/chores.py` 가
`KEY_ROW` 꼴로 적는다. 파일 · 망에 닿지 않는다."""

from __future__ import annotations

import datetime as dt
import re
from dataclasses import dataclass

from brief_inline import LABEL, UNID_HEX
from brief_sections import KEPT_SECTION, names_section
from brief_text import Item, Report

KEY_ROW = "   - 넣은 일정: 열쇠 {key} | {start}"      # 넣은 줄 아래의 칸 — 때까지 적어야 같은 이름의 다른 날 약속과 안 섞인다
KEY = re.compile(r"^넣은 일정:\s*열쇠\s+(?P<key>[0-9a-f]{8,64})\s*\|\s*(?P<start>\d{4}-\d\d-\d\d \d\d:\d\d)\s*$")
MAIL_LINK = re.compile(rf"\[{LABEL}*\]\(mail:{UNID_HEX}\)")
NAMED = re.compile(r"^\*\*(?P<name>.+?)\*\*\s*(?:—\s*)?(?P<words>.*)$")


@dataclass(frozen=True)
class Kept:
    """넣어 둔 것 하나 — 이름 · 무엇을 왜 했나 · 넣은 기록의 열쇠(안 적혔으면 빈 글 — 빼는 단추가 안 선다)와 시작 · 적힌 글 그대로."""
    name: str
    words: str
    key: str
    start: dt.datetime | None
    text: str


def items_in(rep: Report, name: str) -> list[Item]:
    """절 하나의 줄들."""
    return [it for sec in rep.sections[1:] if names_section(sec.title, name) for b in sec.blocks if b.kind == "list" for it in b.lines]


def kept_item(it: Item) -> Kept:
    """줄 하나 → 넣어 둔 것 하나."""
    text = MAIL_LINK.sub("", it.text).strip()
    named, m = NAMED.match(text), next(filter(None, map(KEY.match, it.subs)), None)
    start = dt.datetime.strptime(m["start"], "%Y-%m-%d %H:%M") if m else None
    return Kept(named["name"] if named else text, named["words"] if named else "", m["key"] if m else "", start, it.text)


def kept_of(rep: Report) -> list[Kept]:
    """보고 글에 적힌, 넣어 둔 것들."""
    return [kept_item(it) for it in items_in(rep, KEPT_SECTION)]


def key_at(kept: list[Kept], start: dt.datetime | dt.date, words: str) -> str:
    """그 때에 그 이름으로 넣어 둔 것의 열쇠 — 없으면 빈 글. 날만 있는 것이면 날로 댄다."""
    name = " ".join(words.split())
    same = lambda k: (k.start if isinstance(start, dt.datetime) else k.start.date()) == start  # noqa: E731
    return next((k.key for k in kept if k.key and same(k) and " ".join(k.name.replace("|", " ").split()).endswith(name)), "")
