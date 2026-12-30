"""이메일 보고의 시간표를 그린다 — 보고의 날의 막대와 시각마다의 약속 · 끝내실 일, 그 뒤로 무엇이든 걸린 날의 표이고, 겹치거나 아직 일정에 없는 때는 막대에서 붉고, 창의 머리와 달리 줄 수를 줄이지 않는다. 셈은 보고 창의 것이다(`week_strip` ·
`day_ties`). 파일 · 망에 닿지 않는다."""

from __future__ import annotations

import datetime as dt
import html

from choices import DAY
from clock import day_words
from day_names import near
from day_plan import DAY_MIN, last_day
from day_ties import clashing
from frame_items import Place
from job_words import ALL_DAY, short_day, start_words
from mail_items import DECIDE, UNTIL, mail_name
from mail_look import BG, HOT, MAIN, hot, hours_bar, pair_row, rows_table, soft, tag, text
from mail_read import Morning
from mail_ways import JOBS, NAME_CELL, bunches, group_line, group_rows, who_area
from week_strip import BAR_HOURS, CLASH, Bar, Line, StripDay, minutes_on, tail_of

NO_TIME = DAY_MIN                                 # 시각이 없는 줄이 서는 자리 — 그날의 끝
SLOT = 30                                         # 막대 한 칸의 분
RUNS_ON = " · {day}까지"                           # 표에 선 날 뒤로 이어지는 약속의 꼬리 — 그 뒤의 날은 따로 안 선다
FREE_DAY = "일정도 기한도 없습니다."


def clock(minutes: int) -> str:
    """자정에서 센 분 → 「09:00」."""
    return f"{minutes // 60:02d}:{minutes % 60:02d}"


def clashes(m: Morning, date: dt.date, lines: list[Line]) -> set[int]:
    """그날의 줄들 가운데 그날 때가 겹치는 것의 차례 — 창과 한 자다(`day_ties.clashing`)."""
    return {n for n, x in enumerate(lines) if x.at and any(minutes_on(date, y) for y in clashing(x.at, m.ties.timed))}


def told_words(m: Morning, date: dt.date) -> set[str]:
    """그날에 알고만 계실 것들의 글 — 어느 일의 메일에서 왔든 기한은 아니다."""
    return {x.words for x in m.day.marks if x.told and x.date == date}


def in_jobs(m: Morning, words: str, job: str, date: dt.date) -> bool:
    """그날의 줄이 하실 일의 기한으로 벌써 서나 — 알고만 계실 것이거나 그 일의 기한이 다른 날이면 아니다. 조심하실 메일의 것은 제 줄에 서니 날에는 안 세운다."""
    return any(p.id == job for p in m.wary()) or words not in told_words(m, date) and any(p.id == job and m.until(p) == date for p in m.todo())


def due_on(m: Morning, date: dt.date) -> list[Place]:
    """그날에 걸린 하실 일 — 때가 벌써 지난 것은 기한이 지난 것의 자리에 선다. 보고의 날에는 그 앞날에 걸린 것도 든다(저녁에 지은 다음 날의 보고에서 오늘 밤까지인 것)."""
    return [p for p in m.todo() if p.due_day and not p.late and (p.due_day == date or date == m.days[0].date and p.due_day < date)]


# ── 보고의 날 ───────────────────────────────────────────────────────────────

def day_bar(d: StripDay) -> str:
    """그날의 막대 — 일하는 시간의 칸에 찬 때를 칠한다. 그 밖에 걸린 것이 있으면 그만큼 넓히고(하루를 다 차지하는 것은 넓히지 않는다), 겹치거나 아직 일정에 없는 때는 붉다."""
    timed = [b for b in d.bars if not whole(b)]
    lo = min([BAR_HOURS[0], *(b.start // 60 * 60 for b in timed)])
    hi = max([BAR_HOURS[1], *(-(-b.end // 60) * 60 for b in timed)])
    return hours_bar([h // 60 for h in range(lo, hi, 60)], [slot_tone(d.bars, at) for at in range(lo, hi, SLOT)])


def whole(b: Bar) -> bool:
    """하루를 다 차지하나 — 그런 것은 다른 약속과 겹친다고 세지 않는다(`day_ties.clashing` 과 한 자다)."""
    return (b.start, b.end) == (0, DAY_MIN)


def slot_tone(bars: list[Bar], at: int) -> str:
    """막대 한 칸의 빛깔 — 한 칸에 잇달아 든 두 약속은 서로 때가 겹칠 때만 붉다."""
    held = [b for b in bars if b.start < at + SLOT and b.end > at]
    timed = [b for b in held if not whole(b)]
    clash = any(a.start < b.end and b.start < a.end for n, a in enumerate(timed) for b in timed[n + 1:])
    return HOT if clash or any(b.new for b in held) else MAIN if held else BG


def span_words(span: tuple[int, int]) -> str:
    """그날 차지하는 때 — 「10:00–11:00」, 하루를 다 차지하면 「종일」."""
    return ALL_DAY if span == (0, DAY_MIN) else f"{clock(span[0])}–{clock(span[1])}"


def plan_row(m: Morning, x: Line, clash: bool, job: Place | None) -> str:
    """일정의 한 줄 — 왼쪽에 때, 곁에 이름과 꼬리. `job` 은 이 약속이 곧 하실 일인 것이다."""
    p = job or next((p for p in m.every() if p.id == x.job), None)
    name = html.escape(x.name or x.words)
    tails = " · ".join(filter(None, [x.tail.strip(" ·"), CLASH.strip(" ·") if clash and CLASH not in x.tail else ""]))
    red = clash or x.hot
    words = [f"<b>{mail_name(p, m, name) if p else name}</b>" if x.span else hot(name) if x.hot else mail_name(p, m, name) if p else name,
             tag(DECIDE) if job and job.decide else "", (hot if red else soft)(html.escape(tails)) if tails else "", soft(follow(job)) if job else ""]
    return pair_row(text("day", span_words(x.span)) if x.span else "", text("plan", " ".join(filter(None, words))), NAME_CELL)


def follow(p: Place) -> str:
    """이름 뒤에 따라붙는 말."""
    return " · ".join(filter(None, who_area(p)))


def due_row(m: Morning, p: Place) -> str:
    """그날 끝내실 일의 한 줄 — 왼쪽에 「12:00까지」. 약속이나 앞으로의 걸음으로 그날에 걸린 것이면 기한이 아니라 시각만 선다. 보고의 날보다 앞날이면 그 날도 선다."""
    at = f"{p.due_at:%H:%M}" if p.due_at else ""
    before = short_day(p.due_day) if p.due_day < m.days[0].date else ""
    left = " ".join(filter(None, [before, at or ("" if before or not m.until(p) else "이날")])) + (UNTIL if m.until(p) else "")
    return pair_row(soft(left) if left else "", text("plan", " ".join(filter(None, [mail_name(p, m), tag(DECIDE) if p.decide else "", soft(follow(p)) if follow(p) else ""]))), NAME_CELL)


def today_part(m: Morning) -> str:
    """보고의 날 하루 — 막대, 시각의 차례로 일정과 끝내실 일. 일정에도 같은 때로 선 하실 일은 한 줄이다. 일정을 못 읽은 날은 막대 없이 못 읽었다는 줄이 선다."""
    d, rows = m.days[0], []
    left, hit = {p.id: p for p in due_on(m, d.date)}, clashes(m, d.date, d.lines)
    for n, x in enumerate(d.lines):
        if not x.span and in_jobs(m, x.words, x.job, d.date):
            continue
        same = x.at is not None and x.job in left and left[x.job].due_at in (None, x.at.start)
        rows.append((x.span[0] if x.span else NO_TIME, plan_row(m, x, n in hit, left.pop(x.job) if same else None)))
    rows += [(-1 if p.due_day < d.date else p.due_at.hour * 60 + p.due_at.minute if p.due_at else NO_TIME, due_row(m, p)) for p in left.values()]
    head = text("small-part", f"{near(d.date, m.now.date())} {short_day(d.date)}".strip())
    table = rows_table("".join(x for _, x in sorted(rows, key=lambda x: x[0]))) or text("note", FREE_DAY, 6)
    return head + ("" if m.day.unread else day_bar(d)) + table


# ── 그 뒤의 날들 ─────────────────────────────────────────────────────────────

def day_lines(m: Morning, date: dt.date, lines: list[Line], due: list[Place]) -> str:
    """그날의 일정과 하실 일(`due`)을 시각의 차례로 — 겹치는 것은 붉게 꼬리를 달고, 알고만 계실 것은 여리게. 일정에도 선 하실 일은 한 줄이다. 시각이 없는 것은 끝에 선다."""
    told, hit, left, places = told_words(m, date), clashes(m, date, lines), {p.id: p for p in due}, {p.id: p for p in m.every()}
    look = lambda n, x: "day-hot" if x.hot or n in hit else "day-soft" if x.words in told else "day-line"  # noqa: E731
    out = []
    for n, x in enumerate(lines):
        if not x.span and in_jobs(m, x.words, x.job, date):
            continue
        tail = x.tail + (RUNS_ON.format(day=day_words(last_day(x.at.end))) if x.at and last_day(x.at.end) > date >= m.days[-1].date else "")
        job = left.pop(x.job, None) if x.span and look(n, x) == "day-line" else None
        at = clock(x.span[0]) if x.span and x.words.startswith(clock(x.span[0])) else ""
        if job:
            words = group_line(job, DAY, m, at=at, tail=tail.strip(" ·"))
        else:
            name = html.escape(x.words.removeprefix(at).strip())
            name = mail_name(places[x.job], m, name) if x.job in places else name
            words = text(look(n, x), f"{at} {name}{html.escape(tail + (CLASH if n in hit and CLASH not in tail else ''))}".strip())
        out.append((x.span[0] if x.span else NO_TIME, words))
    out += [(p.due_at.hour * 60 + p.due_at.minute if p.due_at else NO_TIME, group_line(p, DAY, m)) for p in left.values()]
    return "".join(words for _, words in sorted(out, key=lambda x: x[0]))


def day_row(m: Morning, date: dt.date, label: str, lines: list[Line]) -> str:
    """날 하나 — 왼쪽에 날과 하실 일의 수, 곁에 그날의 일정과 하실 일."""
    due = due_on(m, date)
    left = text("day", label.replace(" ", "&nbsp;")) + ("<br>" + text("count", JOBS.format(n=len(due))) if due else "")
    return pair_row(left, day_lines(m, date, lines, due) or soft("—"), NAME_CELL)


def holiday(m: Morning, date: dt.date) -> str:
    """그날이 쉬는 날이면 그 이름의 꼬리."""
    off = m.day.off(date)
    return f" · {off}" if off else ""


def far_lines(m: Morning, date: dt.date) -> list[Line]:
    """다섯 날에 안 드는 하루에 걸린 것들 — 약속 · 마감 · 알아 두실 것 · 쉬시는 날. 같은 글은 한 번만 서고, 기한은 일마다 선다."""
    out = [Line(f"{start_words(x.start, x.end)} {x.words}", tail=tail_of(x) + holiday(m, date), job=x.job, at=x, span=minutes_on(date, x)) for x in m.ties.timed if x.start.date() == date]
    out += [Line(x.words, job=x.job, due=not x.told) for x in m.ties.dues if x.date == date] + [Line(x.words) for x in m.day.marks if x.off and x.date == date]
    return list({(x.words, x.job if x.due else ""): x for x in out}.values())


def more_days(m: Morning) -> list[dt.date]:
    """다섯 날에 안 드는 앞날(사이의 쉬는 날과 그 뒤) 가운데 무엇이든 걸린 날들."""
    dates = {x.start.date() for x in m.ties.timed} | {x.date for x in m.ties.dues} | {x.date for x in m.day.marks if x.off} | {p.due_day for p in m.todo() if p.due_day and not p.late}
    return sorted(d for d in dates - {x.date for x in m.days} if d > m.days[0].date)


def days_part(m: Morning) -> str:
    """보고의 날 다음의 표 — 나머지 네 날과 그 사이 · 그 뒤로 무엇이든 걸린 날을 날의 차례로, 끝에 날이 없는 하실 일. 날을 적은 줄이 없던 때의 보고면 걸린 것이 있는 날만 선다."""
    near_days = [d for d in m.days[1:] if d.lines or due_on(m, d.date) or not m.ink.no_day]
    days = [(d.date, day_row(m, d.date, d.label, d.lines)) for d in near_days] + [(d, day_row(m, d, short_day(d), far_lines(m, d))) for d in more_days(m)]
    return rows_table("".join(x for _, x in sorted(days)) + group_rows([b for b in bunches(m, DAY) if not b.late and b.places[0].due_day is None], DAY, m))
