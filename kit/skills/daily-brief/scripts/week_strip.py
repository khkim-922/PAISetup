"""머리의 다섯 날을 셈한다 — 며칠을 보이나, 주말은 언제 드나, 막대가 몇 시부터 몇 시까지인가, 하루에 몇 줄까지 세우고 나머지를 「그 밖에 N건」으로 줄이나, 「겹침」 · 「일정에 없음」 · 「할 일이 40분 넘칩니다」가 언제 붙나이고 그리기는
`render_frame` 이 한다. 꾸밈은 모르고, 파일 · 망에 닿지 않는다."""

from __future__ import annotations

import datetime as dt
from dataclasses import dataclass, field

from brief_const import WEEKDAYS
from day_plan import DAY_MIN, Day, whole_days
from day_names import near
from day_ties import Due, Timed
from job_words import ALL_DAY, length_words

STRIP_DAYS = 5                                    # 머리에 서는 날의 수
BAR_HOURS = (9 * 60, 18 * 60)                     # 막대의 두 끝(자정에서 센 분)
LINES_MAX = 3                                     # 머리의 하루에 서는 가장 많은 줄 수 — 넘으면 마지막 줄이 나머지의 수를 든다
OFF_WORD = "쉬는 날"
CLASH, NOT_YET, SKIPPABLE, MORE = " · 겹침", " · 일정에 없음", " · 안 가셔도 됨", "그 밖에 {n}건"
OVERFLOW, UNREAD = "할 일이 {length} 넘칩니다", "일정을 못 읽었습니다 — {why}"
MIDNIGHT = dt.time()


@dataclass(frozen=True)
class Line:
    """날 하나의 한 줄 — 글 · 눈에 띄어야 하나(겹침 · 넘침 · 못 읽음) · 글이 잘려도 남아야 하는 꼬리 · 누르시면 여는 장(없으면 그날의 장) · 근거의 링크(HTML) · 넣고 뺄 수 있는 약속이면 그
    열쇠 · 그날의 장에서 때와 「기한」을 떼고 서는 이름 · 이날까지인 것인가 · 이날 달라지는 것(「안내:」 줄)인가 · 때가 든 것이면 그것(`at`)과 그날에서 차지하는 몫(`span` — 자정에서 센 분)."""
    words: str
    hot: bool = False
    tail: str = ""
    job: str = ""
    src: str = ""
    appt: str = ""
    name: str = ""
    due: bool = False
    told: bool = False
    at: Timed | None = None
    span: tuple[int, int] | None = None

    @property
    def new(self) -> bool:
        """아직 일정에 없는 약속인가."""
        return self.at is not None and self.at.new


@dataclass(frozen=True)
class Bar:
    """막대 하나 — 자정에서 센 시작 · 끝, 넣고 뺄 수 있는 약속이면 그 열쇠와 아직 일정에 없나(넣으시면 그때 선다)."""
    start: int
    end: int
    appt: str = ""
    new: bool = False


@dataclass
class StripDay:
    """머리의 날 하나 — 날짜 · 이름 · 막대들 · 그날에 걸린 줄 전부와 그 가운데 머리에 서는 줄의 차례(나머지는 「그 밖에 N건」이 든다)."""
    date: dt.date
    label: str
    bars: list[Bar] = field(default_factory=list)
    lines: list[Line] = field(default_factory=list)
    shown: set[int] = field(default_factory=set)


def day_label(date: dt.date, made: dt.date) -> str:
    """날의 이름 — 보고를 지은 날에서 센 「오늘 · 내일」과 「25(금)」."""
    return f"{near(date, made)} {date.day}({WEEKDAYS[date.weekday()]})".strip()


def minutes_on(date: dt.date, at: Timed) -> tuple[int, int] | None:
    """그 일이 그날 차지하는 몫(자정에서 센 분) — 그날에 안 걸치면 None."""
    zero = dt.datetime.combine(date, MIDNIGHT)
    a, b = (int((x - zero).total_seconds() // 60) for x in (at.start, at.end))
    return (max(a, 0), min(b, DAY_MIN)) if a < DAY_MIN and b > 0 else None


def dates_of(day: Day, busy: set[dt.date]) -> list[dt.date]:
    """머리에 설 날들 — 보고의 날부터 일하는 날 `STRIP_DAYS` 개. 토요일 · 일요일은 그날 걸린 것이 있을 때만 든다."""
    out, date = [], day.date
    while len(out) < STRIP_DAYS:
        if date == day.date or date.weekday() < 5 or date in busy:
            out.append(date)
        date += dt.timedelta(days=1)
    return out


def shown_lines(lines: list[Line]) -> set[int]:
    """한 날에 세울 줄의 차례 — 눈에 띌 것부터. 넘치면 마지막 자리는 나머지의 수(`MORE`)가 든다. 약속을 넣고 빼시면 창의 스크립트가 같은 자로 다시 고른다."""
    order = sorted(range(len(lines)), key=lambda n: not lines[n].hot)
    return set(order if len(lines) <= LINES_MAX else order[:LINES_MAX - 1])


def tail_of(x: Timed) -> str:
    """약속의 꼬리 — 아직 일정에 없나 · 안 가셔도 되나."""
    return NOT_YET if x.new else SKIPPABLE if x.optional else ""


def day_lines(day: Day, date: dt.date, timed: list[Timed], dues: list[Due], over: int) -> list[Line]:
    """그날의 줄들 — 쉬는 날의 이름 · 때가 든 것(시작의 차례) · 마감과 기한 · 넘친 할 일. 쉬는 날에 걸린 것은 겹친다고 선다. 같은 글은 한 번만 서고, 기한은 일마다 선다."""
    off = day.off(date)
    out = [Line(off or OFF_WORD)] if off is not None and date.weekday() < 5 or off else []
    for x in sorted((x for x in timed if minutes_on(date, x)), key=lambda x: x.start):
        words = f"{ALL_DAY} {x.words}" if whole_days(x.start, x.end) else x.words if x.start.date() != date else f"{x.start:%H:%M} {x.words}"
        out.append(Line(words, bool(off), CLASH if off else tail_of(x), x.job, appt=x.appt, name=x.words, at=x, span=minutes_on(date, x)))
    out += [Line(x.words, job=x.job, src=x.src, appt=x.appt, name=x.name or x.words, due=not x.told, told=x.told) for x in dues if x.date == date]
    if date == day.date:
        out += [Line(OVERFLOW.format(length=length_words(over)), True)] if over else []
        out += [Line(UNREAD.format(why=day.unread), True)] if day.unread else []
    once: dict[tuple[str, str, str], Line] = {}
    for x in out:
        once.setdefault((x.words, x.tail, x.job if x.due else ""), x)
    return list(once.values())


def busy_dates(day: Day, timed: list[Timed], dues: list[Due]) -> set[dt.date]:
    """무엇이든 걸린 날들."""
    return {x.start.date() for x in timed} | {x.date for x in dues} | {m.date for m in day.marks}


def strip_days(day: Day, made: dt.date, timed: list[Timed], dues: list[Due], over: int) -> list[StripDay]:
    """보고의 날부터 다섯 날 — `timed` 는 때가 든 것, `dues` 는 날만 있는 것, `over` 는 첫날에 넘치는 할 일의 분(`day_plan.overflow`)이다."""
    busy = busy_dates(day, timed, dues)
    out = []
    for date in dates_of(day, busy):
        full = day.off(date) is not None and date.weekday() < 5
        spans = {Bar(*at, x.appt, x.new) for x in timed if not (x.optional or x.new and not x.appt) for at in [minutes_on(date, x)] if at}
        lines = day_lines(day, date, timed, dues, over)
        out.append(StripDay(date, day_label(date, made), [Bar(*BAR_HOURS)] if full else sorted(spans, key=lambda b: (b.start, b.end)), lines, shown_lines(lines)))
    return out
