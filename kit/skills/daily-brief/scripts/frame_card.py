"""보고 글의 줄 하나가 「하실 일」 · 「기다리는 답」 · 「회의」 · 「소식」 가운데 어느 탭에 서나를 정하고, 그 줄의 이름(길면 줄인다) · 비서의 한 문장 · 물음 · 맡길 일을 가른다 — 창과 메일이 같은 것을 받는다. 가르는 것은 적힌 이름(절의 이름 ·
칸의 이름 · 시간표)뿐이고, 문장에서 짐작하지 않는다. 꼴의 원본은 `lane.md` 「보고 글의 꼴」이다. 파일 · 망에 닿지 않는다."""

from __future__ import annotations

import re
from dataclasses import dataclass, replace

from areas import FIELD as AREA_FIELD
from brief_cards import APPT_FIELD, SETTLED_FIELD, WAIT_ME, WAIT_THEM, WORK_FIELD, card_head, item_title
from brief_inline import APPROVAL, APPROVAL_ID, INLINE, LABEL, OVER, PILL, UNID, UNID_HEX, readable
from brief_sections import CLOSED_SECTION, HEAD_SECTIONS, NEWS_SECTION, NOTICE_HEAD, RECORD_SECTIONS, is_asks, is_meetings, names_section
from brief_sheet import Question, Sheet
import brief_tasks as BT
from brief_tasks import ROW_PUT, ROW_RUN, ROW_TALK, Task, in_letter, row_shape
from brief_text import Item, Report
from day_plan import MEET, Slot
from task_kinds import MEETING

TABS = TODO, WAITS, MEETS, NEWS = "하실 일", "기다리는 답", "회의", NEWS_SECTION
JOB_SECTION, WAIT_SECTIONS = "하실 것", (WAITS, "답을 기다리")   # 기다리는 줄의 절은 모델이 이름을 조금 달리 적어도 그 탭이다
JOB_ROW, ASK_ROW = "job", "ask"                  # 절의 줄이 무엇인가 — 할 일 · 물음. 회의와 알림이면 빈 글
ASK_NAME, NO_ANSWER = "여쭐 것", "답이 없으시면"
SEATED = (WAIT_ME, WAIT_THEM, WORK_FIELD, APPT_FIELD, SETTLED_FIELD, NO_ANSWER, AREA_FIELD)   # 제자리가 따로 있는 칸
TITLE_MAX, CUT = 40, "…"                          # 머리 없이 적힌 줄을 이름으로 줄이는 길이
SENTENCE_END = re.compile(r"(?<=[다요까])[.?]\s+")
LINK = rf"\[{LABEL}*\]\((?:mail:{UNID_HEX}|approval:{APPROVAL_ID})\)"
LAST_LINKS = re.compile(rf"{LINK}(?:\s*[—–\-·,|]?\s*{LINK})*\s*(\)?)\s*\.?\s*$")   # 글 끝에 이어 선 링크들
CITED = re.compile(r"(?:\s[—–\-·|]|[.?!])$")   # 그 링크들 앞이 이 꼴이면 근거로 단 것이다 — 아니면 링크의 글이 문장의 말이다


@dataclass(frozen=True)
class Card:
    """줄 하나에서 읽은 것. `kind` 는 그 절의 줄이 무엇인가(`JOB_ROW` · `ASK_ROW`), `rest` 는 이름 뒤에 적힌 글이고 `line` 은 그 글이 때 · 곳이라 이름 곁에 남는 것(한 문장이 됐으면 빈 글),
    `pill` 은 때의 표지, `talks` 는 대화로 열 일, `broken` 은 꼴이 틀리거나 열쇠를 못 받아 못 맡기는 것, `facts` 는 적힌 칸 전부다. `no_time` 이면 시각을 여쭙는다."""
    id: str
    item: Item
    section: str
    sub: str
    kind: str
    tab: str
    slot: Slot | None
    name: str
    rest: str
    line: str
    pill: str
    say: str
    sheet: Sheet
    tasks: list[Task]
    runs: list[Task]
    talks: list[Task]
    broken: list[Task]
    points: list[str]
    facts: list[tuple[str, str]]
    no_time: bool

    def texts(self) -> list[str]:
        """적힌 글 — 머리와 그 밑의 줄들."""
        return [self.item.text, *self.item.subs]

    def words(self) -> str:
        """적힌 글을 한 줄로."""
        return " ".join(self.texts())

    def names(self) -> set[str]:
        """적힌 칸의 이름들."""
        return {k for k, _ in self.facts}

    def asked(self) -> Question | None:
        """따로 서는 물음 — 글 안의 고르실 말과 같은 물음이면 없다."""
        return None if in_letter(self.sheet.ask, self.tasks) else self.sheet.ask

    def loose(self) -> list[tuple[str, str]]:
        """제자리가 따로 없는 칸들."""
        return [(k, v) for k, v in self.facts if k not in SEATED]


# ── 글에 단 링크 ────────────────────────────────────────────────────────────

def unsourced(text: str) -> str:
    """글 끝에 근거로 단 링크를 걷은 글 — 근거는 「원래 메일과 첨부」에 선다. 문장의 말인 링크와 링크뿐인 글은 그대로 둔다."""
    m = LAST_LINKS.search(text)
    head = text[:m.start()].rstrip() if m else ""
    if m and m.group(1) and head.endswith("("):
        return head[:-1].strip() or text
    return head.rstrip(" —–-·|") or text if m and not m.group(1) and CITED.search(head) else text


def links_in(text: str) -> list[tuple[str, str, str]]:
    """글에 선 메일 · 결재 문서의 링크들을 쓴 차례로 — ("mail" · "approval", 번호나 id, 보일 글). 굵게의 속도 읽는다."""
    out = []
    for m in INLINE.finditer(text):
        if m.group("ref") is not None and UNID.match(m.group("ref")):
            out.append(("mail", m.group("ref").upper(), m.group("label").strip()))
        elif m.group("aref") is not None and APPROVAL.match(m.group("aref")):
            out.append(("approval", m.group("aref"), m.group("alabel").strip()))
        elif m.group("bold") is not None:
            out += links_in(m.group("bold"))
    return out


# ── 이름 · 한 문장 · 물음 ──────────────────────────────────────────────────

def section_name(title: str) -> str:
    """절의 머리에서 사람이 읽는 이름."""
    return readable(title).strip()


def short_name(words: str) -> str:
    """굵은 머리 없이 적힌 줄의 이름 — 첫 문장, 길면 낱말에서 끊는다."""
    first = SENTENCE_END.split(words, 1)[0].rstrip(".")
    return first if len(first) <= TITLE_MAX else first[:TITLE_MAX].rsplit(" ", 1)[0].rstrip(" ,·") + CUT


def head_of(it: Item) -> tuple[str, str, str]:
    """줄의 머리 → (이름, 그 뒤의 글, 표지). 굵은 머리가 없으면 글에서 줄인 이름과 글 전체다."""
    title, rest = card_head(it.text)
    pill = next((m.group(1).strip() for m in PILL.finditer(it.text)), "")
    bare = lambda x: PILL.sub("", x).strip(" —–-")  # noqa: E731
    if title != it.text:
        return bare(title), bare(rest), pill
    name = short_name(readable(bare(unsourced(item_title(it)))))
    whole = bare(unsourced(it.text))
    return name, "" if readable(whole).rstrip(".") == name else whole, pill


def bare_question(title: str, text: str, sheet: Sheet) -> tuple[str, Sheet]:
    """「여쭘:」 칸 없이 줄이 곧 물음인 것 → (장의 이름, 그 물음이 든 카드 한 장). 제목 뒤에 글이 있으면 그 글이, 없으면 제목이 물음이다."""
    asked, name = (text, title) if text else (title, ASK_NAME)
    return name, replace(sheet, ask=Question(asked, ()))


def said_of(tab: str, sheet: Sheet, rest: str, dated: bool, points: list[str]) -> tuple[str, str, list[str]]:
    """비서의 한 문장 → (그 글, 이름 곁에 남는 글, 남은 점들). 「보고:」가 없으면 머리 뒤의 글, 그것이 때 · 곳이면 첫 점이 그 자리에 선다."""
    if sheet.say:
        return sheet.say, rest, points
    if rest and not dated and tab != MEETS:
        return rest, "", points
    return (points[0], rest, points[1:]) if points and not card_head(points[0])[1] else ("", rest, points)


# ── 줄 → 카드 ───────────────────────────────────────────────────────────────

def split_tasks(tasks: list[Task]) -> tuple[list[Task], list[Task]]:
    """맡길 일 → (눌러 맡길 일, 대화로 열 일). 꼴이 틀린 칸과 열쇠를 못 받은 일정 넣기는 어느 쪽도 아니다."""
    shapes = [(t, row_shape(t, None)) for t in tasks]
    return [t for t, x in shapes if x in (ROW_PUT, ROW_RUN)], [t for t, x in shapes if x == ROW_TALK]


def tab_of(section: str, kind: str, item: Item, slot: Slot | None, slotted: bool, row: BT.Card, runs: list[Task]) -> str:
    """줄이 설 탭 — 절의 이름 · 시간표 칸 · 맡길 일 · 사람 칸이 정한다. 시간표 칸이 하나도 없는 보고(`slotted` 가 거짓)면 할 일의 절에서 맡길 일이나 때의 표지가 든 줄이 하실 일이다."""
    names = {k for k, _ in row.facts}
    if names_section(section, CLOSED_SECTION):
        return TODO
    job = (kind and slot and slot.kind != MEET) or [t for t in runs if t.row is not MEETING] or (not slotted and kind == JOB_ROW and (OVER.search(item.text) or PILL.search(item.text)))
    if is_meetings(section) or (slot and slot.kind == MEET and not job):
        return MEETS
    if kind == ASK_ROW or row.no_time or row.tasks or job or names_section(section, JOB_SECTION) or WAIT_ME in names:
        return TODO
    return WAITS if WAIT_THEM in names or names_section(section, WAIT_SECTIONS) else NEWS


def card_of(n: int, it: Item, section: str, sub: str, kind: str, row: BT.Card, slot: Slot | None, slotted: bool) -> Card:
    """줄 하나 → `Card`. `row` 는 창 곁의 손도 읽는 그 줄의 칸들이다. 누르실 일이 든 물음은 글로 둔다 — 맡은 실행이 그 답을 모른다."""
    (runs, talks), sheet, (name, rest, pill) = split_tasks(row.tasks), row.sheet, head_of(it)
    tab = tab_of(section, kind, it, slot, slotted, row, runs)
    if tab == TODO and kind == ASK_ROW and sheet.ask is None and not runs:
        name, sheet = bare_question(name, rest, sheet)
        rest = ""
    say, line, points = said_of(tab, sheet, rest, row.dated(), row.points)
    broken = [t for t in row.tasks if t not in runs and t not in talks]
    return Card(f"i{n}", it, section, sub, kind, tab, slot, name, rest, line, pill, say, sheet, row.tasks, runs, talks, broken, points, row.facts, row.asks_time())


def cards_of(rep: Report, rows: dict[int, BT.Card], slots: dict[int, Slot]) -> list[Card]:
    """보고 글의 줄들 — 기록의 절과 머리에 한 줄로 서는 절은 뺀다. 여쭐 것 안의 「알려 드립니다」 뒤는 물음이 아니다. `rows` 와 `slots` 는 줄의 `id()` 마다 가른 것과 시간표 칸이다."""
    out: list[Card] = []
    for sec in rep.sections[1:]:
        if names_section(sec.title, (*RECORD_SECTIONS, *HEAD_SECTIONS)):
            continue
        sub, kind = "", ASK_ROW if is_asks(sec.title) else "" if is_meetings(sec.title) else JOB_ROW
        for b in sec.blocks:
            if b.kind == "sub":
                sub = b.lines[0]
            if b.kind in ("sub", "para") and is_asks(sec.title) and names_section(" ".join(b.lines), NOTICE_HEAD):
                sub, kind = NOTICE_HEAD, ""
            if b.kind == "list":
                out += [card_of(n, it, sec.title or "", sub, kind, rows[id(it)], slots.get(id(it)), bool(slots)) for n, it in enumerate(b.lines, len(out) + 1)]
    return out
