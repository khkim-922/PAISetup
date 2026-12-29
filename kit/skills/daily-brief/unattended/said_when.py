"""메일 글에 약속의 날과 시각이 정말 정해져 있나를 읽어 내, 여쭙지 않고 일정에 넣어도 되는지의 까닭을 댄다 — 날이 여럿이거나, 묻거나 조율하는 말이거나, 바뀌었다고 하거나, 오전 · 오후를 모르면 안 된다고 하며, 넣는 것은 `chores` 가 한다. 글과
시각만 받고 파일 · 망에 닿지 않는다.

    why = unsettled(본문, 제목, 온 날, 시작, 끝)       # 「회의는 12월 30일 14시」 — 빈 글이면 정해진 때다
    why = unsettled_day(본문, 제목, 온 날, 기한)       # 기한 하루

맞다고 할 수 있을 때만 맞다고 한다 — 날이 여럿 걸렸거나, 묻는 말이거나, 바뀌었다는 말이 있거나, 오전 · 오후를 모르면 다 까닭을 낸다. 까닭이 난 약속은 카드에 남아 한 번
누르시면 들어간다. 놓쳐도 손해가 작고, 잘못 넣으면 사람이 엉뚱한 자리에 간다.
"""

from __future__ import annotations

import datetime as dt
import re

QUOTED = re.compile(r"^\s*(?:-{2,}\s*(?:원본|원문|Original|Forwarded|전달)|(?:From|보낸\s*(?:사람|분)|발신)\s*:|>|_{5,})", re.I | re.M)
SENTENCE = re.compile(r"(?<=[.?!。])\s+|\n+")
FULL_DAY = re.compile(r"(?P<y>\d{4})\s*[-./년]\s*(?P<m>\d{1,2})\s*[-./월]\s*(?P<d>\d{1,2})\s*일?")
MONTH_DAY = re.compile(r"(?<![\d./-])(?P<m>\d{1,2})\s*(?:월\s*|/)(?P<d>\d{1,2})(?![\d/])\s*일?")
DAY_ONLY = re.compile(r"(?<![\d월/.-])(?<!월 )(?P<d>\d{1,2})\s*일(?!\s*(?:간|차|이내|안에|전|후|동안|정도))")
NEAR = re.compile(r"오늘|금일|내일|명일|모레")
NEAR_BY = {"오늘": 0, "금일": 0, "내일": 1, "명일": 1, "모레": 2}
WEEK_DAY = re.compile(r"(?P<w>이번\s*주|금주|다음\s*주|차주|내주)\s*(?P<n>[월화수목금토일])(?:요일)?")
BARE_WEEK_DAY = re.compile(r"(?<![가-힣])(?P<n>[월화수목금토일])요일|\((?P<n2>[월화수목금토일])\)")
NAMES = "월화수목금토일"
CLOCK = re.compile(r"(?:(?P<half>오전|오후|아침|저녁|밤|낮|정오|AM|PM)\s*)?(?:(?P<h>\d{1,2}):(?P<mi>\d{2})|(?P<h2>\d{1,2})\s*시(?!\s*간)(?:\s*(?P<mi2>\d{1,2})\s*분|\s*(?P<ban>반))?)", re.I)
NOON = re.compile(r"정오")
LASTS = re.compile(r"(?:(?P<h>\d{1,2})\s*시간)?\s*(?:(?P<m>\d{1,3})\s*분|(?P<ban>반))?\s*(?:동안|간|정도|예정|소요|진행)")
HEDGE = re.compile(r"[?？]|괜찮으|어떠|어떨|가능하신|가능하실|가능한지|가능할|어려우시|편하신|또는|혹은|아니면|이나\s*\d|잠정|미정|예상|조율|협의\s*(?:후|중)|추후|변동|(?:될|할)\s*수\s*있|후보|~?중\s*(?:하나|택일|편한|가능)|안\s*되(?:시)?면|회신\s*(?:주시|부탁)")
CHANGED = re.compile(r"변경|연기|취소|미뤄|미루|앞당|옮겨|옮기|정정|바뀌|바뀐|조정")
AFTERNOON, MORNING = {"오후", "저녁", "밤", "낮", "PM"}, {"오전", "아침", "AM"}

NO_DAY, NO_TIME, MANY_DAYS, OTHER_TIME = "메일에 그 날이 없습니다", "메일에 그 시각이 없습니다", "메일에 날이 여럿입니다", "메일의 시각과 다릅니다"
ASKING, MOVED, LENGTH = "아직 묻거나 조율하는 중입니다", "바뀌었다는 말이 메일에 있습니다", "끝나는 때가 메일에 없습니다"


def own_words(body: str) -> str:
    """보낸 분이 이번에 쓰신 글만 — 아래에 딸려 온 앞 메일은 뗀다."""
    cut = QUOTED.search(body)
    return body[:cut.start()] if cut else body


def unsettled(body: str, title: str, came: dt.date, start: dt.datetime, end: dt.datetime) -> str:
    """그 약속의 날과 시각이 메일에 정해져 있지 않은 까닭 — 정해져 있으면 빈 글."""
    text = f"{title}\n{own_words(body)}"
    if CHANGED.search(text):
        return MOVED
    rows = [s for s in SENTENCE.split(text) if s and s.strip()]
    days = {d for s in rows for d in days_in(s, came)}
    if start.date() not in days:
        return NO_DAY
    if len({d for d in days if d >= came}) > 1:
        return MANY_DAYS
    if any(HEDGE.search(s) for i, s in enumerate(rows) if near(rows, i, came)):
        return ASKING
    times = [t for s in rows for t in clocks(s)]
    if not times:
        return NO_TIME
    if None in times or set(times) - {(start.hour, start.minute), (end.hour, end.minute)}:
        return OTHER_TIME
    if (start.hour, start.minute) not in times:
        return NO_TIME
    minutes = int((end - start).total_seconds() // 60)
    said_end = (end.hour, end.minute) in times and end.date() == start.date()
    return "" if said_end or minutes == 60 or minutes in lengths(text) else LENGTH


def unsettled_day(body: str, title: str, came: dt.date, day: dt.date) -> str:
    """그 기한이 메일에 정해져 있지 않은 까닭 — 정해져 있으면 빈 글. 그 날이 든 글과 그 앞뒤가 묻는 말이 아니어야 한다."""
    text = f"{title}\n{own_words(body)}"
    if CHANGED.search(text):
        return MOVED
    rows = [s for s in SENTENCE.split(text) if s and s.strip()]
    holding = [s for s in rows if day in days_in(s, came)]
    if not holding:
        return NO_DAY
    if any(len(set(days_in(s, came))) > 1 for s in holding):
        return MANY_DAYS
    return ASKING if any(HEDGE.search(s.replace("회신 부탁", "")) for s in holding) else ""


def near(rows: list[str], i: int, came: dt.date) -> bool:
    """날이나 시각이 든 문장이거나 그 바로 앞뒤 문장인가."""
    return any(days_in(s, came) or clocks(s) for s in rows[max(0, i - 1):i + 2])


# ── 날 ────────────────────────────────────────────────────────────────────

def days_in(text: str, came: dt.date) -> list[dt.date]:
    """글에 든 날들 — 해 · 달이 빠졌으면 온 날에서 가장 가까운 앞날로 읽는다. 곁에 적힌 요일이 어긋나는 날은 안 읽는다."""
    out: list[tuple[dt.date, int]] = []
    left = text
    for shape in (FULL_DAY, MONTH_DAY, DAY_ONLY):
        for m in shape.finditer(left):
            got = made(m.groupdict(), came)
            if got:
                out.append((got, m.end()))
        left = shape.sub(lambda m: "\0" * len(m[0]), left)
    fits = [d for d, at in out if (w := weekday_after(text, at)) is None or w == d.weekday()]
    fits += [came + dt.timedelta(days=NEAR_BY[m[0]]) for m in NEAR.finditer(text)]
    monday = came - dt.timedelta(days=came.weekday())
    fits += [monday + dt.timedelta(days=NAMES.index(m["n"]) + (0 if m["w"].startswith(("이번", "금주")) else 7)) for m in WEEK_DAY.finditer(text)]
    return fits


def made(cells: dict[str, str | None], came: dt.date) -> dt.date | None:
    """날의 조각 → 날. 없는 날이면 None. 해가 없고 지난 날이면 다음 해(온 날에서 반년 안의 지난 날은 지난 날 그대로다)."""
    try:
        if cells.get("y"):
            return dt.date(int(cells["y"]), int(cells["m"]), int(cells["d"]))
        if cells.get("m"):
            got = dt.date(came.year, int(cells["m"]), int(cells["d"]))
            return got if got >= came - dt.timedelta(days=183) else got.replace(year=came.year + 1)
        got = came.replace(day=int(cells["d"]))
        return got if got >= came else (came.replace(day=1) + dt.timedelta(days=32)).replace(day=int(cells["d"]))
    except ValueError:
        return None


def weekday_after(text: str, at: int) -> int | None:
    """날 바로 뒤에 적힌 요일 — 없으면 None."""
    m = BARE_WEEK_DAY.match(text[at:].lstrip())
    return NAMES.index(m["n"] or m["n2"]) if m else None


# ── 시각 ───────────────────────────────────────────────────────────────────

def clocks(text: str) -> list[tuple[int, int] | None]:
    """글에 든 시각들 — 오전 · 오후를 모르겠는 것은 None. 앞 시각이 오후면 바로 이어지는 끝 시각도 오후로 읽는다(「오후 2시~4시」)."""
    out: list[tuple[int, int] | None] = [(12, 0)] if NOON.search(text) else []
    half, last = "", -9
    for m in CLOCK.finditer(text):
        half = (m["half"] or (half if m.start() - last <= 4 else "")).upper()
        last = m.end()
        hour, minute = int(m["h"] or m["h2"]), int(m["mi"] or m["mi2"] or (30 if m["ban"] else 0))
        out.append(hour_of(hour, minute, half, bool(m["h"])))
    return out


def hour_of(hour: int, minute: int, half: str, digital: bool) -> tuple[int, int] | None:
    """적힌 시각 → 스물네 시간의 (시, 분). 일하는 때로 하나뿐이면 그것, 둘 다 될 수 있으면 None."""
    if hour > 23 or minute > 59:
        return None
    if half in AFTERNOON:
        return (hour if hour >= 12 else hour + 12, minute)
    if half in MORNING:
        return (0 if hour == 12 else hour, minute)
    if hour >= 8 or (digital and hour == 0):
        return (hour, minute)
    return (hour + 12, minute) if 1 <= hour <= 6 else None


def lengths(text: str) -> set[int]:
    """글이 적은 길이들(분) — 「1시간 30분」 · 「90분간」."""
    return {int(m["h"] or 0) * 60 + int(m["m"] or (30 if m["ban"] else 0)) for m in LASTS.finditer(text)} - {0}
