"""때와 길이를 사람 말로 바꾸고 「지금까지」의 걸음을 차례로 세운다 — 「3시간 40분」 · 「14:30–15:30」 · 「종일」 · 「오늘 18:00까지」이고, 지금의 형편이 안 적힌 일에는 「하실 차례」를, 앞으로의 걸음에 기한이 빠졌으면 기한을 더한다. 보고
창과 메일 한 장이 함께 쓴다. 보고 창(`frame_items`)과 메일 한 장(`mail_items`)이 함께 쓴다. 꾸밈(HTML)은 모르고, 파일 · 망에 닿지 않는다."""

from __future__ import annotations

import datetime as dt
from dataclasses import dataclass

from brief_const import WEEKDAYS
from brief_sheet import NOW, Sheet, Step
from brief_tasks import Task
from clock import day_words
from day_plan import Day, Slot, whole_days

TODAY, YOUR_TURN, DUE_DOT, PAST_HEAD, ALL_DAY = "오늘", "하실 차례", "기한", "지금까지", "종일"
AHEAD_STEP = " ahead"                             # 아직 안 온 걸음의 꼴(`steps_of`)


@dataclass
class Job:
    """일 하나 — 카드 머리의 글 그대로(표지 `{…}` 가 때의 말이 된다) · 시간표 칸 · 제자리에 놓을 줄 · 맡길 일."""
    head: str
    slot: Slot | None
    sheet: Sheet
    tasks: list[Task]


def length_words(minutes: int) -> str:
    """길이 — 3시간 40분 · 40분."""
    hours, rest = divmod(minutes, 60)
    return " ".join(filter(None, (f"{hours}시간" if hours else "", f"{rest}분" if rest else ""))) or "0분"


def hour_words(start: dt.datetime, end: dt.datetime) -> str:
    """차지하는 때의 말 — 「14:30–15:30」, 하루를 통째로 차지하면 「종일」, 날을 넘기면 끝의 날까지."""
    if whole_days(start, end):
        return ALL_DAY
    return f"{start:%H:%M}–" + (f"{end:%H:%M}" if start.date() == end.date() else f"{day_words(end)} {end:%H:%M}")


def start_words(start: dt.datetime, end: dt.datetime) -> str:
    """목록과 다섯 날에 서는 시작 — 「14:30」, 하루를 통째로 차지하면 「종일」."""
    return ALL_DAY if whole_days(start, end) else f"{start:%H:%M}"


def short_day(date: dt.date) -> str:
    """「12/28(월)」."""
    return f"{day_words(date)}({WEEKDAYS[date.weekday()]})"


def until_words(day: Day, at: dt.datetime, tail: str) -> str:
    """기한 · 물음의 때 — 오늘이면 「오늘 18:00까지」, 다른 날이면 「12/28(월)까지」, 저녁에 지은 보고의 날이면 「12/28(월) 18:00까지」."""
    date = short_day(at)
    return f"{TODAY if day.today else date} {at:%H:%M}{tail}" if at.date() == day.date else f"{date}{tail}"


def steps_of(job: Job, day: Day) -> list[tuple[Step, str]]:
    """경위의 점들 — 지난 일은 때의 차례, 지금(안 적혔으면 하실 차례), 앞으로(기한의 날이 안 적혔으면 기한을 더한다). 적힌 경위가 없으면 빈 것."""
    s = job.sheet
    if not (s.past or s.now or s.ahead):
        return []
    ahead = list(s.ahead)
    due = job.slot.due if job.slot else None
    if due and due.date() >= day.date and not any(a.at and a.at.date() == due.date() for a in ahead):
        ahead.append(Step(due, True, "", DUE_DOT))
    order = lambda x: x.at or dt.datetime.max  # noqa: E731
    now = s.now or Step(None, False, NOW, YOUR_TURN)
    return [*((x, "") for x in sorted(s.past, key=order)), (now, " now"), *((x, AHEAD_STEP) for x in sorted(ahead, key=order))]
