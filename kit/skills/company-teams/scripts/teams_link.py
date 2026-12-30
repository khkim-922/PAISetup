"""일정에 선 Teams 회의 한 건을 제목 · 시작 · 끝으로 가리켜, 그 회의의 방 열쇠와 참가 링크를 찾는다 — 이 PC 의 캐시에 방 기록이 섰으면 거기서, 아니면 웹 Teams 의 일정 화면에서 읽는다. 제목과 시각을 그 화면이 적는 꼴(「2026. 12. 30.」 · 「오전 10:00」)로 옮기는 것과, 그 화면(월 ~ 금)에 안 서는 회의를 가르는 것도 여기서 정해진다.

부르는 꼴 — ``fix(회의, 할 일, …)`` 는 가리킨 회의를 웹 Teams 에서 읽거나 고치거나 취소한다(``teams_web.fix_meeting`` — 4 분까지 든다). ``why(그 답)`` 은 방 열쇠나 링크를 못 얻은
까닭이다. ``ahead(날 수)`` 는 지금 하고 있거나 그날까지 앞둔 회의들(주최자 이름과 함께)이고, ``room_of(제목, 시작, 끝, Exchange id)`` 는 내 회의 한 건의 (방 열쇠, 못 찾은 까닭)이다. 시각은 서울 벽시계다.
"""

from __future__ import annotations

import re
from datetime import datetime, timedelta
from typing import NamedTuple

import teams_cache as T
import teams_web as W
from teams_shelf import shelf

WEEKDAYS = "월화수목금토일"
WORK_DAYS = 5              # 웹 Teams 일정이 처음 여는 「작업 주」에 서는 날 수(월 ~ 금)
SAME_LETTER = str.maketrans("/+", "__")        # Exchange id 의 이 글자들을 회사 일정 앱은 ``_`` 로 적는다
NOT_FOUND = {              # fix 의 끝 낱말 → 방 열쇠를 못 찾은 까닭
    "none": "내 Teams 일정에서 그 제목 · 그 시각의 회의를 못 찾았습니다",
    "many": "제목 · 시각이 같은 회의가 둘 이상이라 어느 것인지 못 가렸습니다",
    "not_mine": "남이 연 회의라 방 열쇠를 못 읽었습니다",
    "off_week": "주말이거나 자정을 넘는 회의는 웹 Teams 의 일정 화면(월 ~ 금)에서 못 찾습니다",
    "stopped": "웹 Teams 에서 그 회의를 못 읽었습니다({why})",
}

Meeting = tuple[str, datetime, datetime]       # 제목 · 시작 · 끝
CARD_WHEN = re.compile(r"(\d+)년 (\d+)월 (\d+)일 \S+ (오전|오후) (\d+):(\d+) - (오전|오후) (\d+):(\d+)")      # 하루 종일 · 날을 넘는 일정은 이 꼴이 아니다
CARD_ORGANIZER = re.compile(r", 주최: (.+?), ")


class Ahead(NamedTuple):
    title: str
    start: datetime
    end: datetime
    organizer: str        # 화면에 선 온 이름


def clock(t: datetime) -> list[str]:
    """웹 Teams 가 적는 [날, 시각] — 「2026. 12. 30.」 · 「오전 10:00」 · 「오후 12:30」 · 「오전 12:30」(자정 뒤)."""
    return [f"{t.year}. {t.month}. {t.day}.", f"{'오전' if t.hour < 12 else '오후'} {t.hour % 12 or 12}:{t.minute:02d}"]


def place(title: str, start: datetime, end: datetime) -> dict:
    """회의 하나를 웹 Teams 화면이 적는 꼴로 — ``teams_web_fix.js`` 머리말의 it."""
    (day, begins), (last, ends) = clock(start), clock(end)
    return {"title": title, "day": start.date().isoformat(), "times": [day, begins, last, ends],
            "card": f"{title}, {start.year}년 {start.month}월 {start.day}일 {WEEKDAYS[start.weekday()]}요일 {begins} ~ {ends},"}


def fix(was: Meeting, act: str, *, mark: str = "", note: str = "", to: Meeting | None = None) -> dict:
    """가리킨 회의에 할 일 하나(``act`` — look · peek · change · cancel). 답은 ``teams_web.fix_meeting`` 의 것이고, 그 화면에 안 서는 회의와 그리로 옮기는 일은
    화면을 안 열고 ``off_week`` 다."""
    if any(start.weekday() >= WORK_DAYS or start.date() != end.date() for _, start, end in (was, to or was)):
        return {"state": "off_week"}
    return W.fix_meeting({"it": place(*was), "act": act, "mark": mark, "note": note, "to": place(*(to or was))})


def ahead(days: int) -> tuple[list[Ahead], str]:
    """(지금 하고 있거나 ``days`` 날 안에 시작하는 회의들, 못 읽은 까닭) — 남이 연 회의와 Teams 가 아닌 일정도 든다."""
    now = datetime.now()
    until = now + timedelta(days=days)
    got = W.fix_meeting({"act": "list", "days": [now.date().isoformat(), until.date().isoformat()]})
    if got["state"] != "listed":
        return [], got["why"]
    seen = [m for card in got["cards"] if (m := _read(card)) and now < m.end and m.start < until]
    return sorted(set(seen), key=lambda m: m.start), ""


def _read(card: dict) -> Ahead | None:
    when, organizer = CARD_WHEN.search(card["when"]), CARD_ORGANIZER.search(card["label"])
    if not when or not organizer:
        return None
    year, month, day, *clocks = when.groups()
    start, end = (datetime(int(year), int(month), int(day), int(h) % 12 + (12 if half == "오후" else 0), int(m)) for half, h, m in (clocks[:3], clocks[3:]))
    return Ahead(card["title"], start, end, organizer[1])


def why(got: dict) -> str:
    return got["meeting"]["link_why"] if got["state"] == "seen" else NOT_FOUND[got["state"]].format(why=got.get("why", ""))


def room_of(title: str, start: datetime, end: datetime, exchange_id: str = "") -> tuple[str, str]:
    """(방 열쇠, 못 찾은 까닭) — ``exchange_id`` 는 회사 일정 앱이 Teams 줄에 적은 ``eventId`` 다. 주면 캐시의 방 기록부터 보고, 없으면 편집 양식을 연다."""
    if exchange_id and (room := cached(exchange_id)):
        return room, ""
    got = fix((title, start, end), "look")
    room = got["meeting"]["room"] if got["state"] == "seen" else None
    return room or "", "" if room else why(got)


def cached(exchange_id: str) -> str:
    """이 PC 의 캐시에서 그 회의의 방 열쇠 — 방 기록은 회의가 선 지 한참 뒤에야 서기도 해, 없어도 없는 회의가 아니다."""
    try:
        rooms = shelf.read().rooms.values()
    except T.CacheError:
        return ""
    return next((r.conv for r in rooms if r.exchange.translate(SAME_LETTER) == exchange_id), "")
