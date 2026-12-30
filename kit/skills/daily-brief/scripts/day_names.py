"""창과 메일이 날을 부르는 말을 짓는다 — 「오늘 · 내일」, 「내일 12/28 월요일」, 맨 위의 「12/24(목) 20:57 저녁 보고 — 내일 12/25(금)」, 그리고 몇 시부터 저녁 보고라고 부르나, 그날에 선 두 줄이 같은 이름인가가 여기서 정해진다. 파일 · 망에 닿지 않는다."""

from __future__ import annotations

import datetime as dt
import re

from brief_const import WEEKDAYS
from clock import day_words
from day_plan import Day
from job_words import TODAY, short_day

TOMORROW = "내일"
EVENING = 15                                  # 이 시부터 지은 보고는 저녁 보고다
DATE_LINE, MORNING_NAME, EVENING_NAME = "{made} {at:%H:%M} {name}", "아침 보고", "저녁 보고"
FOR_TODAY, FOR_NEXT, FOR_DAY = TODAY, TOMORROW + " {day}", "{day}"


NOTE = re.compile(r"\([^)]*\)|\[[^\]]*\]")       # 이름에 붙은 표 — 「[회의실 예약]」 · 「(12월)」


def same_name(one: str, two: str) -> bool:
    """띄어쓰기 · 부호를 걷으면 같은 이름인가. 괄호의 글은 한쪽에만 더 있으면 안 본다 — 저마다 다른 것이 있으면 「점검(1호기)」와 「점검(2호기)」처럼 그 글이 둘을 가른다."""
    notes = [{letters(x) for x in NOTE.findall(name)} for name in (one, two)]
    return letters(NOTE.sub("", one)) == letters(NOTE.sub("", two)) and (notes[0] <= notes[1] or notes[1] <= notes[0])


def letters(words: str) -> str:
    """띄어쓰기 · 부호를 걷은 글자."""
    return re.sub(r"[\W_]+", "", words).casefold()


def near(date: dt.date, made: dt.date) -> str:
    """보고를 지은 날(`made`)에서 센 「오늘 · 내일」 — 그 밖의 날이면 빈 글."""
    return {made: TODAY, made + dt.timedelta(days=1): TOMORROW}.get(date, "")


def long_day(date: dt.date, made: dt.date) -> str:
    """「내일 12/28 월요일」."""
    return f"{near(date, made)} {day_words(date)} {WEEKDAYS[date.weekday()]}요일".strip()


def date_line(day: Day, now: dt.datetime) -> str:
    """맨 위의 작은 줄 — 「12/24(목) 20:57 저녁 보고 — 내일 12/25(금)」."""
    made = DATE_LINE.format(made=short_day(now), at=now, name=EVENING_NAME if now.hour >= EVENING else MORNING_NAME)
    shape = FOR_TODAY if day.date == now.date() else FOR_NEXT if day.date == now.date() + dt.timedelta(days=1) else FOR_DAY
    return f"{made} — {shape.format(day=short_day(day.date))}"
