"""보고 글에 적힌 일하는 시간 · 점심 · 쉬는 날 · 마감 · 앞날의 일정과 할 일마다의 걸리는 시간을 읽어, 그날 할 일이 비는 시간을 몇 분 넘치나 셈한다 — 안 적혔을 때의 근무 시간 · 점심과 해마다 쉬는 공휴일이 여기서 정해진다. 시각은 그날 자정에서 센
분이다. 꼴의 원본은 `lane.md` 「보고 글의 꼴」이다. 파일 · 망에 닿지 않는다."""

from __future__ import annotations

import datetime as dt
import re
from dataclasses import dataclass, replace

from brief_cards import FACT, SLOT_FIELD
from brief_inline import LABEL, UNID_HEX
from brief_put import PUT_SPLIT
from brief_text import Item, Report

DUE_LINE, OFF_LINE, TOLD_LINE = "마감", "쉬는 날", "안내"   # 제목 밑의 줄 — 어느 카드의 것도 아닌 마감 · 토요일과 일요일 말고 쉬시는 날 · 그날 달라지는 것(주차장 공사 · 정전)
EVENT_LINE = "일정"                              # 제목 밑의 줄 — 앞날에 이미 잡힌 일정 하나
MARK_LINE = re.compile(rf"^(?P<kind>{DUE_LINE}|{OFF_LINE}|{TOLD_LINE}|{EVENT_LINE})\s*[:：]\s*(?P<rest>\S.*)$")
TIED_MAIL = re.compile(rf"^(?P<words>.*?\S)\s*[|—]?\s+(?P<mail>\[{LABEL}*\]\(mail:{UNID_HEX}\))$")   # 이름 끝에 단 메일 — 그 일정 · 마감이 나온 메일이다
MEET, WORK, ASK = "회의", "할 일", "물음"        # 카드의 「시간표:」 칸 첫 값 — 이 셋뿐이다
OPTIONAL = "안 가셔도 되는 자리"                 # 회의 칸 끝의 표 — 비는 시간을 막지 않는다
WORK_HOURS, LUNCH_HOURS = (8 * 60, 18 * 60), (12 * 60, 13 * 60)   # 「시간표:」 줄이 안 적었을 때의 일하는 시간 · 점심
DAY_MIN = 24 * 60
# 해마다 같은 날 쉬는 공휴일 — 일정 손이 공휴일을 못 냈거나 보고 글이 빠뜨려도 앞날의 띠와 겹침, 모델이 받는 쉬는 날이 안다. 음력 명절과 대체 공휴일은 글의 「쉬는 날:」 줄이 든다
YEARLY_OFF = {(1, 1): "신정", (3, 1): "삼일절", (5, 5): "어린이날", (6, 6): "현충일", (8, 15): "광복절", (10, 3): "개천절", (10, 9): "한글날", (12, 25): "성탄절"}  # 해마다 같은 날 쉬는 공휴일(음력 명절 · 대체 공휴일은 없다)
DAY_LINE = re.compile(rf"^{SLOT_FIELD}\s*[:：]\s*(?P<rest>\S.*)$")
UNREAD = re.compile(r"^못 읽음\s*[—–-]\s*(?P<why>\S.*)$")
SPAN = re.compile(r"^(?P<lunch>점심\s+)?(?P<a>\d{1,2}:\d{2})\s*[–—~-]\s*(?P<b>\d{1,2}:\d{2})$")
NO_LUNCH = "점심 없음"
MINUTES = re.compile(r"^약\s*(?=\d)(?:(?P<h>\d{1,2})\s*시간)?\s*(?:(?P<n>\d{1,3})\s*분)?$")
DUE = re.compile(r"^기한\s+(?P<at>\S.*)$")
MOMENT, DATE = "%Y-%m-%d %H:%M", "%Y-%m-%d"


@dataclass(frozen=True)
class Mark:
    """제목 밑에 적힌 날 하나 — 날짜 · 글 · 쉬는 날인가 · 딸린 메일의 링크(적힌 그대로 · 없으면 빈 글) · 알고만 계실 것인가(둘 다 아니면 마감이다)."""
    date: dt.date
    words: str
    off: bool = False
    src: str = ""
    told: bool = False


@dataclass(frozen=True)
class Event:
    """제목 밑에 적힌 일정 하나 — 시작 · 끝 · 짧은 이름 · 딸린 메일의 링크(적힌 그대로 · 없으면 빈 글). 하루 가운데 일부만 쉬시는 것도 여기 든다."""
    start: dt.datetime
    end: dt.datetime
    words: str
    src: str = ""


@dataclass(frozen=True)
class Day:
    """보고의 날 — 날짜 · 일하는 시간 · 점심(없으면 None) · 일정을 못 읽은 까닭(읽었으면 빈 글) · 제목 밑에 적힌 앞날들과 일정들 · 보고를 지은 날인가
    (저녁의 보고는 다음 근무일의 것이라 「오늘 · 내일」로 말하지 않는다)."""
    date: dt.date
    hours: tuple[int, int] = WORK_HOURS
    lunch: tuple[int, int] | None = LUNCH_HOURS
    unread: str = ""
    marks: tuple[Mark, ...] = ()
    events: tuple[Event, ...] = ()
    today: bool = True

    def off(self, date: dt.date) -> str | None:
        """그날 쉬시나 — 적힌 이름(없으면 보고의 날 뒤의 해마다 같은 공휴일), 토요일 · 일요일이면 빈 글, 안 쉬시면 None."""
        named = next((m.words for m in self.marks if m.off and m.date == date), YEARLY_OFF.get((date.month, date.day)) if date > self.date else None)
        return named if named is not None else "" if date.weekday() >= 5 else None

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

    @property
    def at(self) -> dt.datetime | None:
        """이 줄이 걸린 때 — 회의 · 물음은 그 때, 할 일은 기한."""
        return self.due if self.kind == WORK else self.start


@dataclass
class Gap:
    """비는 시간 하나 — 시작 · 끝과 거기 놓은 할 일의 분."""
    start: int
    end: int
    used: int = 0

    def left(self) -> int:
        """놓은 일을 빼고 남은 분 — 넘쳤으면 음수."""
        return self.end - self.start - self.used


# ── 달력 ────────────────────────────────────────────────────────────────────

def yearly_off(first: dt.date, last: dt.date) -> dict[str, str]:
    """두 날 사이(둘 다 든다)의 해마다 같은 공휴일 — 날과 이름."""
    days = (first + dt.timedelta(days=n) for n in range((last - first).days + 1))
    return {str(day): YEARLY_OFF[day.month, day.day] for day in days if (day.month, day.day) in YEARLY_OFF}


# ── 적힌 글 → 값 ────────────────────────────────────────────────────────────

def moment_of(text: str) -> tuple[dt.datetime | None, bool]:
    """「YYYY-MM-DD[ HH:MM]」 → (때, 시각까지 적었나). 꼴이 아니면 (None, 거짓)."""
    for fmt in (MOMENT, DATE):
        try:
            return dt.datetime.strptime(text.strip(), fmt), fmt == MOMENT
        except ValueError:
            continue
    return None, False


def moment(text: str) -> dt.datetime | None:
    """「YYYY-MM-DD HH:MM」 → 시각. 꼴이 아니면 None."""
    at, timed = moment_of(text)
    return at if timed else None


def due_of(text: str) -> dt.datetime | None:
    """기한의 「YYYY-MM-DD[ HH:MM]」 → 시각 — 날만 적은 기한은 그날 일이 끝나는 때까지다. 꼴이 아니면 None."""
    at, timed = moment_of(text)
    return at if at is None or timed else at + dt.timedelta(minutes=WORK_HOURS[1])


def moments(a: str, b: str) -> tuple[dt.datetime, dt.datetime] | None:
    """시작과 끝의 글 → 두 시각. 하루의 끝을 23:59 로 적은 것은 자정이다. 꼴이 아니거나 끝이 앞서면 None."""
    start, end = moment(a), moment(b)
    if end and (end.hour, end.minute) == (23, 59):
        end += dt.timedelta(minutes=1)
    return (start, end) if start and end and start < end else None


def whole_days(start: dt.datetime, end: dt.datetime) -> bool:
    """하루를 통째로 차지하나 — 자정에서 자정까지다."""
    return start.time() == end.time() == dt.time()


def last_day(end: dt.datetime) -> dt.date:
    """그 끝이 든 마지막 날 — 자정에 끝나면 그 앞날이다."""
    return (end - dt.timedelta(minutes=1)).date()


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


def apart(words: str) -> tuple[str, str]:
    """이름 끝에 단 메일 링크를 가른다 → (이름, 링크). 링크가 없거나 이름이 링크뿐이면 (글 그대로, 빈 글)."""
    m = TIED_MAIL.match(words)
    return (m.group("words"), m.group("mail")) if m else (words, "")


def mark_of(kind: str, rest: str) -> Mark | None:
    """「마감:」 · 「쉬는 날:」 · 「안내:」 줄의 값 「<날> | <글> [| <메일 링크>]」 → Mark. 꼴이 틀리면 None."""
    date, _, words = (x.strip() for x in rest.partition(PUT_SPLIT.strip()))
    words, src = apart(words)
    try:
        return Mark(dt.datetime.strptime(date, DATE).date(), words, kind == OFF_LINE, src, kind == TOLD_LINE) if words else None
    except ValueError:
        return None


def event_of(rest: str) -> Event | None:
    """「일정:」 줄의 값 「<시작> | <끝> | <짧은 이름> [| <메일 링크>]」 → Event. 꼴이 틀리거나 끝이 앞서면 None."""
    a, b, words = (*(x.strip() for x in rest.split(PUT_SPLIT.strip(), 2)), "", "")[:3]
    span = moments(a, b)
    words, src = apart(words)
    return Event(*span, words, src) if span and words else None


def take_day(rep: Report) -> tuple[Day | None, list[str]]:
    """제목 밑의 날 줄(「시간표:」 · 「마감:」 · 「쉬는 날:」 · 「안내:」 · 「일정:」)을 보고 글에서 떼어 읽는다(`rep` 를 고친다) — (Day, 꼴이 틀린 줄들). 「시간표:」 줄이
    없으면 Day 는 None 이다."""
    head = rep.sections[0].blocks
    day, marks, events, bad = None, [], [], []
    for b in [b for b in head if b.kind == "para"]:
        for line in list(b.lines):
            of_day, of_mark = DAY_LINE.match(line), MARK_LINE.match(line)
            if not (of_day or of_mark):
                continue
            b.lines.remove(line)
            kind, rest = (SLOT_FIELD, of_day.group("rest")) if of_day else of_mark.group("kind", "rest")
            got = day_of(rest) if of_day else event_of(rest) if kind == EVENT_LINE else mark_of(kind, rest)
            if got is None:
                bad.append(line)
            elif of_day:
                day = got
            else:
                (events if kind == EVENT_LINE else marks).append(got)
        if not b.lines:
            head.remove(b)
    return day and replace(day, marks=tuple(marks), events=tuple(events)), bad


def slot_value(value: str) -> Slot | None:
    """「시간표:」 칸의 값 → Slot. 꼴이 틀리면 None."""
    kind, *cells = [c.strip() for c in value.split(PUT_SPLIT)]
    if kind == MEET and len(cells) in (2, 3):
        span, flag = moments(cells[0], cells[1]), cells[2:] == [OPTIONAL]
        return Slot(MEET, *span, optional=flag) if span and (flag or len(cells) == 2) else None
    if kind == WORK and len(cells) in (1, 2):
        n, due = MINUTES.match(cells[0]), DUE.match(cells[1]) if len(cells) == 2 else None
        at = due_of(due.group("at")) if due else None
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

def free_gaps(day: Day, meets: list[Slot], now: dt.datetime) -> list[Gap]:
    """그날의 비는 시간들 — 일하는 시간에서 꼭 가실 회의(`meets`)와 점심을 뺀 틈. 보고의 날이 오늘이면 지금부터 센다."""
    ends = day.hours[1]
    taken = sorted([*map(day.span, meets), *([day.lunch] if day.lunch else [])])
    out, at = [], max(day.hours[0], day.minute(now)) if now.date() == day.date else day.hours[0]
    for a, b in [*taken, (ends, ends)]:
        if at < min(a, ends):
            out.append(Gap(at, min(a, ends)))
        at = max(at, b)
    return out


def seat(work: Slot, day: Day, free: list[Gap]) -> Gap | None:
    """할 일 하나가 앉을 비는 시간 — 기한 안에 다 들어가는 가장 이른 곳(첫 비는 시간보다 앞서 지난 기한은 안 따진다). 그런 곳이 없으면 기한이 이 날이거나 지난 일은 기한 앞에서 가장 많이 남은
    곳(넘치는 채로 보인다), 그 밖은 None."""
    due = day.minute(work.due)
    for s in free:
        ends = s.end - s.left() + work.minutes
        if ends <= s.end and (due <= free[0].start or ends <= due):
            return s
    if due > DAY_MIN or not free:
        return None
    return max([s for s in free if s.start < due] or free[:1], key=Gap.left)


def overflow(day: Day, slots: list[Slot], now: dt.datetime) -> int:
    """그날의 할 일이 비는 시간을 얼마나 넘치나(분) — 안 넘치거나 일정을 못 읽은 날이면 0. 할 일은 기한이 이른 차례로 비는 시간에 앉히고(앉을 곳이 없으면 뺀다), 기한을 안 적은 일은
    안 앉힌다. 안 가셔도 되는 회의는 시간을 막지 않는다."""
    if day.unread:
        return 0
    free = free_gaps(day, [s for s in slots if s.kind == MEET and not s.optional], now)
    for work in sorted((s for s in slots if s.kind == WORK and s.due), key=lambda s: s.due):
        gap = seat(work, day, free)
        if gap:
            gap.used += work.minutes
    return max((-s.left() for s in free if s.left() < 0), default=0)
