"""하루의 시간표를 셈한다 — 제목 밑의 「시간표:」 줄(`take_day` → `Day`) · 카드의 「시간표:」 칸(`slot_of` → `Slot`) · 꼭 계실 회의와 점심을 뺀
비는 시간(`segments`) · 할 일을 놓을 자리(`plan`). 무엇이 꼭 가실 회의이고 얼마나 걸리나는 보고를 짓는 모델이 적고, 여기는 적힌 값으로 자리만
셈한다 — 꼴이 틀린 칸은 고쳐 읽지 않는다. 시각은 그날 자정에서 센 분이다. 파일 · 망에 닿지 않는다. 꼴의 원본은 스킬 폴더의 `lane.md`
「시간표의 꼴」이다.
"""

from __future__ import annotations

import datetime as dt
import pathlib
import re
import sys
from dataclasses import dataclass, field

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))   # 곁의 손가락들 — `-I` 로 돌아도 싣는다
from brief_cards import FACT, SLOT_FIELD  # noqa: E402
from brief_put import PUT_SPLIT  # noqa: E402
from brief_text import Item, Report  # noqa: E402

MEET, WORK, ASK = "회의", "할 일", "물음"        # 카드의 「시간표:」 칸 첫 값 — 이 셋뿐이다
OPTIONAL = "안 가셔도 되는 자리"                 # 회의 칸 끝의 표 — 비는 시간을 막지 않는다
FREE, BUSY, LUNCH = "free", "busy", "lunch"
WORK_HOURS, LUNCH_HOURS = (8 * 60, 18 * 60), (12 * 60, 13 * 60)   # 「시간표:」 줄이 안 적었을 때의 일하는 시간 · 점심
DAY_MIN = 24 * 60
DAY_LINE = re.compile(rf"^{SLOT_FIELD}\s*[:：]\s*(?P<rest>\S.*)$")
UNREAD = re.compile(r"^못 읽음\s*[—–-]\s*(?P<why>\S.*)$")
SPAN = re.compile(r"^(?P<lunch>점심\s+)?(?P<a>\d{1,2}:\d{2})\s*[–—~-]\s*(?P<b>\d{1,2}:\d{2})$")
NO_LUNCH = "점심 없음"
MINUTES = re.compile(r"^약\s*(?=\d)(?:(?P<h>\d{1,2})\s*시간)?\s*(?:(?P<n>\d{1,3})\s*분)?$")
DUE = re.compile(r"^기한\s+(?P<at>\S.*)$")
MOMENT, DATE = "%Y-%m-%d %H:%M", "%Y-%m-%d"


@dataclass(frozen=True)
class Day:
    """시간표의 날 — 날짜 · 일하는 시간 · 점심(없으면 None) · 일정을 못 읽은 까닭(읽었으면 빈 글)."""
    date: dt.date
    hours: tuple[int, int] = WORK_HOURS
    lunch: tuple[int, int] | None = LUNCH_HOURS
    unread: str = ""

    def minute(self, at: dt.datetime) -> int:
        """그 시각이 이 날 자정에서 몇 분째인가 — 앞날이면 음수, 뒷날이면 하루의 분보다 크다."""
        return int((at - dt.datetime.combine(self.date, dt.time())).total_seconds() // 60)

    def span(self, slot: Slot) -> tuple[int, int]:
        """회의가 이 날에 차지하는 몫(분) — 앞날(이나 자정)에서 이어진 것은 일 시작부터, 자정을 넘기는 것은 일이 끝나는 시각(그 뒤에 시작했으면
        자정)까지다. 이 날에 안 걸치면 끝이 시작보다 늦지 않다."""
        a, b = self.minute(slot.start), self.minute(slot.end)
        a = self.hours[0] if a <= 0 else a
        if b >= DAY_MIN:
            b = self.hours[1] if a < self.hours[1] else DAY_MIN
        return a, b


@dataclass(frozen=True)
class Slot:
    """카드의 「시간표:」 칸 하나 — 회의(시작 · 끝 · 안 가셔도 되나) · 할 일(어림 분 · 기한) · 물음(그 때)."""
    kind: str
    start: dt.datetime | None = None
    end: dt.datetime | None = None
    minutes: int = 0
    due: dt.datetime | None = None
    optional: bool = False


@dataclass(frozen=True)
class Entry:
    """시간표에 설 줄 하나 — 보고 글의 줄 · 그 칸 · 창에 선 카드의 닻."""
    item: Item
    slot: Slot
    anchor: str


@dataclass
class Segment:
    """하루의 토막 하나 — 비는 시간 · 붙어 있거나 겹친 회의 한 덩이 · 점심. 비는 시간은 놓은 할 일(`works`)을, 회의 덩이는 회의들(`meets`)을 든다."""
    kind: str
    start: int
    end: int
    meets: list[Entry] = field(default_factory=list)
    works: list[Entry] = field(default_factory=list)
    optional: list[Entry] = field(default_factory=list)

    def left(self) -> int:
        """놓은 일을 빼고 남은 분 — 넘쳤으면 음수."""
        return self.end - self.start - sum(w.slot.minutes for w in self.works)


@dataclass
class Plan:
    """하루의 시간표 — 토막들 · 시각 없이 차례로만 세울 일(`queue` — 회의가 없거나 일정을 못 읽은 날) · 틈나면 할 일 · 때가 든 물음."""
    day: Day
    segments: list[Segment]
    queue: list[Entry]
    later: list[Entry]
    asks: list[Entry]

    @property
    def calm(self) -> bool:
        """시각 눈금 없이 차례만 세우나 — 남은 회의가 없거나 일정을 못 읽었다."""
        return bool(self.day.unread) or not any(s.kind == BUSY for s in self.segments)

    def stood(self) -> set[int]:
        """시간표에 선 줄들의 id — 일정을 못 읽은 날의 회의와 이미 끝난 회의 · 다른 날의 회의는 안 선다."""
        timed = [e for s in self.segments for e in [*s.meets, *s.optional, *s.works]]
        return {id(e.item) for e in [*timed, *self.queue, *self.later, *self.asks]}


# ── 적힌 글 → 값 ────────────────────────────────────────────────────────────

def moment(text: str) -> dt.datetime | None:
    """「YYYY-MM-DD HH:MM」 → 시각. 꼴이 아니면 None."""
    try:
        return dt.datetime.strptime(text.strip(), MOMENT)
    except ValueError:
        return None


def span_of(text: str) -> tuple[bool, tuple[int, int]] | None:
    """「08:00–18:00」 · 「점심 12:00–13:00」 → (점심인가, (시작 분, 끝 분)). 꼴이 아니거나 끝이 앞서면 None."""
    m = SPAN.match(text.strip())
    if not m:
        return None
    a, b = (int(x[:-3]) * 60 + int(x[-2:]) for x in (m.group("a"), m.group("b")))
    return (bool(m.group("lunch")), (a, b)) if a < b <= DAY_MIN else None


def day_of(rest: str) -> Day | None:
    """「시간표:」 줄의 값 → Day. 「<날> [| <일하는 시간>] [| 점심 <시간>]」 이나 「<날> | 못 읽음 — <까닭>」. 꼴이 틀리면 None."""
    first, *cells = [c.strip() for c in rest.split("|")]
    try:
        date = dt.datetime.strptime(first, DATE).date()
    except ValueError:
        return None
    hours, lunch = WORK_HOURS, LUNCH_HOURS
    for c in cells:
        unread, span = UNREAD.match(c), span_of(c)
        if unread:
            return Day(date, unread=unread.group("why"))
        if c == NO_LUNCH:
            lunch = None
        elif span is None:
            return None
        elif span[0]:
            lunch = span[1]
        else:
            hours = span[1]
    return Day(date, hours, lunch)


def take_day(rep: Report) -> tuple[Day | None, str]:
    """제목 밑의 「시간표:」 줄을 보고 글에서 떼어 읽는다(`rep` 를 고친다) — (Day, 꼴이 틀린 줄). 줄이 없으면 (None, 빈 글)."""
    head = rep.sections[0].blocks
    for b in [b for b in head if b.kind == "para"]:
        for line in b.lines:
            m = DAY_LINE.match(line)
            if m:
                b.lines.remove(line)
                if not b.lines:
                    head.remove(b)
                day = day_of(m.group("rest"))
                return day, "" if day else line
    return None, ""


def slot_value(value: str) -> Slot | None:
    """「시간표:」 칸의 값 → Slot. 꼴이 틀리면 None."""
    kind, *cells = [c.strip() for c in value.split(PUT_SPLIT)]
    if kind == MEET and len(cells) in (2, 3):
        a, b = moment(cells[0]), moment(cells[1])
        flag = cells[2:] == [OPTIONAL]
        return Slot(MEET, a, b, optional=flag) if a and b and a < b and (flag or len(cells) == 2) else None
    if kind == WORK and len(cells) in (1, 2):
        n, due = MINUTES.match(cells[0]), DUE.match(cells[1]) if len(cells) == 2 else None
        at = moment(due.group("at")) if due else None
        minutes = int(n.group("h") or 0) * 60 + int(n.group("n") or 0) if n else 0
        return Slot(WORK, minutes=minutes, due=at) if minutes and (at or len(cells) == 1) else None
    if kind == ASK and len(cells) == 1 and moment(cells[0]):
        return Slot(ASK, moment(cells[0]))
    return None


def slot_of(it: Item) -> tuple[Slot | None, str]:
    """줄의 「시간표:」 칸 → (Slot, 꼴이 틀린 칸의 글). 칸이 없으면 (None, 빈 글). 칸은 하나만 읽는다."""
    for s in it.subs:
        m = FACT.match(s)
        if m and m.group("label").strip() == SLOT_FIELD:
            slot = slot_value(m.group("value"))
            return slot, "" if slot else s
    return None, ""


# ── 값 → 하루 ───────────────────────────────────────────────────────────────

def busy_blocks(day: Day, meets: list[Entry], since: int) -> list[Segment]:
    """꼭 가실 회의를 덩이로 — 붙어 있거나 겹치면 한 덩이. `since` 앞에 끝난 회의와 다른 날의 회의는 안 든다."""
    spans = sorted(((*day.span(m.slot), m) for m in meets), key=lambda x: x[:2])
    out: list[Segment] = []
    for a, b, m in spans:
        if b <= max(a, since):
            continue
        if out and a <= out[-1].end:
            out[-1].end = max(out[-1].end, b)
            out[-1].meets.append(m)
        else:
            out.append(Segment(BUSY, a, b, [m]))
    return out


def segments(day: Day, meets: list[Entry], since: int) -> list[Segment]:
    """`since` 부터 일이 끝나는 시각까지의 토막 — 회의 덩이가 점심에 걸치면 점심은 회의에 안 걸린 몫만 선다."""
    busy = busy_blocks(day, meets, since)
    taken = list(busy)
    if day.lunch:
        a, b = max(day.lunch[0], since), day.lunch[1]
        for s in [*busy, Segment(BUSY, b, b)]:         # 회의 사이에 남은 점심의 조각마다 — 끝은 점심이 끝나는 시각이 닫는다
            if a < min(s.start, b):
                taken.append(Segment(LUNCH, a, min(s.start, b)))
            a = max(a, s.end)
    out: list[Segment] = []
    at = since
    for s in sorted(taken, key=lambda s: s.start):
        a, b = max(at, day.hours[0]), min(s.start, day.hours[1])      # 일하는 시간 밖의 틈은 비는 시간으로 안 센다
        if a < b:
            out.append(Segment(FREE, a, b))
        out.append(s)
        at = max(at, s.end)
    if (a := max(at, day.hours[0])) < day.hours[1]:
        out.append(Segment(FREE, a, day.hours[1]))
    return out


def seat(work: Entry, day: Day, free: list[Segment]) -> Segment | None:
    """할 일 하나가 앉을 비는 시간 — 기한 안에 다 들어가는 가장 이른 곳(첫 비는 시간보다 앞서 지난 기한은 안 따진다). 그런 곳이 없으면 기한이 이 날이거나 지난 일은 기한 앞에서 가장 많이 남은
    곳(넘치는 채로 보인다), 그 밖은 None(틈나면)."""
    due = day.minute(work.slot.due) if work.slot.due else None
    for s in free:
        ends = s.end - s.left() + work.slot.minutes
        if ends <= s.end and (due is None or due <= free[0].start or ends <= due):
            return s
    if due is None or due > DAY_MIN or not free:
        return None
    return max([s for s in free if s.start < due] or free[:1], key=Segment.left)


def first_minute(day: Day, must: list[Entry], now: dt.datetime) -> int:
    """시간표가 서는 첫 분 — 일 시작, 그 전에 꼭 가실 회의가 있으면 그 시작. 오늘이면 지금보다 앞서지 않는다."""
    early = [a for a, b in (day.span(m.slot) for m in must) if a < min(b, day.hours[0])]
    start = min([day.hours[0], *early])
    return max(day.minute(now), start) if now.date() == day.date else start


def plan(day: Day, entries: list[Entry], now: dt.datetime) -> Plan:
    """그날의 줄들 → 시간표. 오늘이면 지금부터, 다른 날이면 일 시작부터 센다. 할 일은 기한이 이른 차례로 앉히고(기한이 없으면 틈나면), 안 가셔도
    되는 회의는 시간을 막지 않고 그때의 비는 시간에 이름만 선다."""
    by = {kind: [e for e in entries if e.slot.kind == kind] for kind in (MEET, WORK, ASK)}
    works = sorted((w for w in by[WORK] if w.slot.due), key=lambda w: w.slot.due)
    later = [w for w in by[WORK] if not w.slot.due]
    if day.unread:
        return Plan(day, [], works, later, by[ASK])
    must = [m for m in by[MEET] if not m.slot.optional]
    since = first_minute(day, must, now)
    segs = segments(day, must, since)
    free = [s for s in segs if s.kind == FREE]
    for m in by[MEET]:
        a, b = day.span(m.slot)
        if m.slot.optional and free and b > max(a, since):
            next((s for s in free if a < s.end), free[-1]).optional.append(m)
    got = Plan(day, segs, [], later, by[ASK])
    if got.calm:
        got.queue = works
        return got
    for w in works:
        s = seat(w, day, free)
        (s.works if s else got.later).append(w)
    return got
