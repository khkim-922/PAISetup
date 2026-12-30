"""회의 한 장을 지을 회의가 일정의 어느 것인지 찾는다 — 안 짚으시면 다음 회의, 그날 없으면 두 주 뒤까지 보고, 취소 · 거절된 예약은 빼며, 지난번 같은 회의와 이름만 비슷한 다른 회의를 제목과 모이는 분으로 가른다. 일정은 읽기만 한다."""

from __future__ import annotations

import contextlib
import datetime as dt
import pathlib
import re
from collections.abc import Callable
from dataclasses import dataclass, field

import cli
from company import answered, my_events

SKILLS = pathlib.Path(__file__).resolve().parents[2]
CALENDAR = SKILLS / "company-calendar" / "scripts" / "company_calendar.py"
ROOMS = SKILLS / "company-meeting-room" / "scripts" / "meeting_room.py"
LOOK_BACK, LOOK_AHEAD = dt.timedelta(days=365), dt.timedelta(days=30)   # 같은 이름의 회의를 찾는 폭
ROOMS_STEP = dt.timedelta(days=31)              # 회의실 예약을 한 번에 묻는 폭이자 거슬러 보는 폭 — 회의실 손이 지난 날을 이만큼까지만 받고, 회사 전체 예약에서 골라내 하루하루가 무겁다. 그 앞의 회의는 일정이 든다
COMING = dt.timedelta(days=14)                   # 짚으신 회의가 그날 없을 때 앞으로 찾아보는 폭
PAST_MOST, ALIKE_MOST = 6, 4                    # 자료에 싣는 지난 회의 · 이름이 비슷한 다른 회의의 수
BOOKED = re.compile(r"^\s*(?:\[[^\]]*\]\s*)+")   # 「[회의실 예약] 제목」의 머리
OFF = ("취소됨", "거절됨")                        # 회의실 손이 비운 예약에 다는 말
DATED = re.compile(r"\(\s*(?:\d{1,4}(?:[./-]\d{1,2}){1,2}\.?\s*)?[월화수목금토일]?\s*\)|\d{1,2}/\d{1,2}|\d+\s*(?:년도?|월|주차?|일|분기|차|회|호)(?![가-힣])|상반기|하반기")
WEEKDAYS = "월화수목금토일"
ANSWERS = {"accepted": "참석", "declined": "불참", "tentative": "미정", "needsAction": "답 전"}


@dataclass
class Meeting:
    """회의 하나 — 제목 · 시작 · 끝(서울 「YYYY-MM-DD HH:MM」) · 곳 · 적힌 글 · 부르신 분 · 모이는 분들({name, email, response}) · 일정함에 선 번호들."""
    title: str
    start: str
    end: str = ""
    place: str = ""
    note: str = ""
    organizer: str = ""
    people: list[dict] = field(default_factory=list)
    ids: list[str] = field(default_factory=list)

    def names(self) -> set[str]:
        """모이는 분과 부르신 분의 이름."""
        return {p["name"] for p in self.people} | ({self.organizer} if self.organizer else set())


# ── 못 본 까닭 ───────────────────────────────────────────────────────────────

def aside(raw: str) -> str:
    """손이 낸 까닭 — 자료를 읽는 모델에게만 보인다. 읽으시는 분의 한 장에는 이 괄호를 걷고 앞의 말만 선다(`heard`)."""
    return f" 〔{raw}〕"


def heard(said: str) -> str:
    """못 본 것의 말에서 손이 낸 까닭(`aside`)을 걷은 것."""
    return re.sub(r"\s*〔[^〕]*〕", "", said)


# ── 제목 ───────────────────────────────────────────────────────────────────

def bare(title: str) -> str:
    """앞의 「[회의실 예약]」 따위를 걷은 제목."""
    return " ".join(BOOKED.sub("", title).split())


def flat(title: str) -> str:
    """띄어쓰기 · 부호 · 대소문자만 다른 제목을 같게 본 이름."""
    return re.sub(r"[\W_]+", "", bare(title)).casefold()


def series(title: str) -> str:
    """날과 차수를 걷은 이름."""
    return re.sub(r"[\W_]+", "", DATED.sub("", bare(title)))


def recurs(one: str, other: str) -> bool:
    """이어 열리는 한 회의의 이름인가 — 날과 차수만 다르고, 무엇마다 여는지가 어긋나지 않으면 그렇다: 「12월 회의」는 「11월 회의」 · 「회의」와 한 회의고 「3분기 회의」와는 아니다."""
    if series(one) != series(other):
        return False
    mine, theirs = every(one), every(other)
    return bool(not mine or not theirs or mine & theirs)


def every(title: str) -> set[str]:
    """얼마 만에 여는 회의인가 — 이름에 선 「월 · 분기 · 주차 · 반기」. 날짜(「12/28」 · 「12월 28일」 · 괄호 안)와 차수(「3차」)는 언제 · 몇 번째인가이지 얼마 만인가가 아니다."""
    said = re.sub(r"\d+\s*월\s*\d+\s*일", " ", bare(title))
    return {a or b for a, b in re.findall(r"\d\s*(월|분기|주차)(?![가-힣])|[상하](반기)", said)}


def asked(title: str) -> str:
    """같은 이름을 제목에서 찾을 때 띄어쓰기를 안 보는 손(메일함 스캔 · 채팅방)에 줄 말 — 날 · 차수 · 부호로 끊긴 가장 긴 토막이다. 부호를 달리 적은 제목까지 받아 `holds` 로 가른다."""
    return max((" ".join(x.split()) for x in re.split(rf"{DATED.pattern}|[^\w\s]", bare(title))), key=len) or title


def word_of(title: str) -> str:
    """글자를 그대로 견주는 일정 찾기에 줄 말 — `asked` 의 가장 긴 낱말이다. 띄어쓰기를 달리 적은 같은 회의까지 받아 `recurs` · `holds` 로 가른다."""
    return max(asked(title).split(), key=len)


def holds(title: str, other: str) -> bool:
    """`other` 에 이 회의의 이름이 들었나 — 날과 차수 · 띄어쓰기 · 부호는 안 본다. 날뿐인 이름이면 그대로 견준다."""
    name = series(title).casefold()
    return name in series(other).casefold() if name else flat(title) in flat(other)


def shares(title: str, words: list[str]) -> list[str]:
    """그 글에 든 낱말들."""
    said = title.replace(" ", "").casefold()
    return [w for w in words if w.casefold() in said]


# ── 일정 읽기 ───────────────────────────────────────────────────────────────

def from_event(e: dict) -> Meeting:
    """일정 손의 줄 하나."""
    return Meeting(bare(e["title"]), e["start"], e.get("end") or "", ids=[e["id"]] if e.get("id") else [])


def from_booking(b: dict) -> Meeting:
    """회의실 예약 하나 — 이름 뒤의 직급은 뗀다."""
    people = [{"name": p["name"].split("(")[0], "email": p.get("email") or "", "response": ""} for p in b.get("attendees") or []]
    return Meeting(bare(b["title"]), b["start"], b["end"], " · ".join(b.get("rooms") or []), organizer=(b.get("organizer") or "").split("(")[0], people=people)


def whole(read: Callable[[dt.date], dict], key: str, first: dt.date) -> list[dict]:
    """`read(첫날)` 의 줄 전부 — 답이 커서 뒤 날이 잘렸으면(`more`) 실린 마지막 날의 다음 날부터 이어 읽는다."""
    rows: list[dict] = []
    while True:
        got = read(first)
        page = got.get(key) or []
        rows += [x for x in page if x not in rows]
        upto = max((dt.date.fromisoformat(x["day"]) for x in page), default=dt.date.min)
        if not got.get("more") or upto < first:
            return rows
        first = upto + dt.timedelta(days=1)


def merged(meetings: list[Meeting]) -> list[Meeting]:
    """시작과 제목이 같은 것을 하나로 — 빈 칸은 뒤의 것이 채운다. 이른 것부터. 「투자심의(양극재)」와 「투자심의(전구체)」는 다른 회의다."""
    out: dict[tuple[str, str], Meeting] = {}
    for m in meetings:
        one = out.setdefault((m.start, flat(m.title)), m)
        if one is not m:
            fill(one, m)
    return sorted(out.values(), key=lambda m: m.start)


def fill(one: Meeting, more: Meeting) -> None:
    """같은 회의의 다른 기록에서 빈 칸과 못 본 분을 채운다."""
    for name in ("end", "place", "note", "organizer"):
        setattr(one, name, getattr(one, name) or getattr(more, name))
    one.ids += [x for x in more.ids if x not in one.ids]
    known = {p["name"]: p for p in one.people}
    for p in more.people:
        if p["name"] in known:
            known[p["name"]].update({k: v for k, v in p.items() if v})
        else:
            one.people.append(p)


def booked(first: dt.date, last: dt.date) -> list[Meeting]:
    """내가 열었거나 나를 부른 회의실 예약 — 취소 · 거절된 것은 없는 회의다."""
    rows: list[dict] = []
    while first <= last:
        upto = min(first + ROOMS_STEP - dt.timedelta(days=1), last)
        rows += [x for x in whole(lambda d, upto=upto: answered(ROOMS, ["mine", str(d), str(upto)]), "bookings", first) if x not in rows]
        first = upto + dt.timedelta(days=1)
    return [from_booking(b) for b in rows if b.get("status") not in OFF]


def detailed(m: Meeting) -> Meeting:
    """일정에 선 회의의 곳 · 적힌 글 · 모이는 분까지 읽는다."""
    for key in list(m.ids):
        got = answered(CALENDAR, ["event", key])
        fill(m, Meeting(m.title, m.start, "", got.get("place") or "", (got.get("note") or "").strip(), got.get("organizer") or "",
                        [{"name": p["name"], "email": p.get("email") or "", "response": p.get("response") or ""} for p in got.get("attendees") or []]))
    return m


def unlisted(m: Meeting) -> str:
    """누구를 부르셨는지 일정에서 못 읽었으면 그 말 — Teams 로만 잡은 회의는 일정 줄에 번호가 없어 열 수 없다."""
    return "" if m.ids or m.people else "이 회의에 부르신 분들이 회사 일정에 안 적혀 있습니다"


# ── 어느 회의인가 ────────────────────────────────────────────────────────────

def chosen(meetings: list[Meeting], at: str, words: str) -> list[Meeting]:
    """그날의 회의 가운데 시각과 낱말에 맞는 것 — 제목이 그대로 같은 것이 있으면 그것만이다. 시작이 같은 것이 없으면 그 시각에 하고 있는 것이다."""
    if at:
        meetings = [m for m in meetings if m.start[11:] == at] or [m for m in meetings if m.start[11:] < at < m.end[11:]]
    said = flat(words)
    if not said:
        return meetings
    same = [m for m in meetings if flat(m.title) == said]
    named = words.split()
    return same or [m for m in meetings if len(shares(m.title, named)) == len(named)]


def stands(first: dt.date, last: dt.date, until: float) -> tuple[list[Meeting], str]:
    """그 사이 내 일정함의 때가 있는 일정 전부와, 못 본 것이 있으면 그 말."""
    events, lost = my_events(first, last, until)
    try:
        rooms = booked(first, last)
    except cli.Stop as stop:
        rooms, lost = [], " · ".join(filter(None, (lost, f"회의실 예약을 못 봤습니다{aside(stop.line)}")))
    return merged([from_event(e) for e in events if not e.get("all_day")] + rooms), lost


def next_up(meetings: list[Meeting], now: str) -> list[Meeting]:
    """시각도 이름도 안 짚으셨을 때 — 아직 안 끝난 첫 회의. 같은 때 시작하는 것이 여럿이면 다 낸다."""
    left = [m for m in meetings if (m.end or m.start) > now]
    return [m for m in left if m.start == left[0].start]


def coming(day: dt.date, at: str, words: str, until: float) -> list[Meeting]:
    """`day` 뒤로 짚으신 말에 맞는 가장 가까운 회의 — 하루씩 본다. 같은 때 시작하는 것이 여럿이면 다 낸다. 못 찾았거나 못 봤으면 빈 목록이다."""
    try:
        rows, _ = stands(day + dt.timedelta(days=1), day + COMING, until)
    except cli.Stop:
        return []
    for when in sorted({m.start[:10] for m in rows if m.start[:10] > str(day)}):     # 여러 날에 걸친 일정은 앞서 시작한 것도 온다
        that = [m for m in rows if m.start[:10] == when]
        if left := chosen(that, at, words) if at or words else that:
            return [m for m in left if m.start == left[0].start]
    return []


def the_one(day: dt.date, at: str, words: str, now: str, until: float) -> tuple[Meeting | None, list[Meeting], str]:
    """짚으신 회의(안 짚으셨으면 `now` 뒤의 첫 회의) — (하나로 섰으면 그것, 곁의 것들, 못 본 것). 곁의 것은 하나로 섰으면 그날의 다른 일정이고, 안 섰으면 고르실 것이다: 맞은 여럿, 하나도 안
    맞았으면 뒤의 날에서 맞는 가장 가까운 것과 그날의 것 전부."""
    today, lost = stands(day, day, until)
    got = chosen(today, at, words) if at or words else next_up(today, now)
    if len(got) != 1:
        return None, got or [*coming(day, at, words, until), *today], lost
    rest = [m for m in today if m is not got[0] and not (recurs(m.title, got[0].title) and overlap(m, got[0]))]     # 앞을 넉넉히 잡은 회의실 예약은 이 회의다
    try:
        return detailed(got[0]), rest, " · ".join(filter(None, (lost, unlisted(got[0]))))
    except cli.Stop as stop:
        return got[0], rest, " · ".join(filter(None, (lost, f"이 회의의 모이는 분과 적힌 글을 못 봤습니다{aside(stop.line)}")))


def overlap(m: Meeting, other: Meeting) -> int:
    """같은 날의 두 일정이 겹치는 분 — 끝을 모르면 0 이다."""
    if not (m.end and other.end):
        return 0
    first, last = (dt.datetime.fromisoformat(x) for x in (max(m.start, other.start), min(m.end, other.end)))
    return max(0, int((last - first).total_seconds()) // 60)


# ── 지난번 · 이름이 비슷한 다른 회의 ─────────────────────────────────────────────

def around(m: Meeting) -> tuple[list[Meeting], list[str]]:
    """그 회의의 앞뒤(`LOOK_BACK` · `LOOK_AHEAD`)에 선 다른 회의들 — 회의실 예약(`ROOMS_STEP` 앞부터) 전부와 제목에 같은 말이 든 일정 — 과 못 본 것의 말."""
    day, lost = dt.date.fromisoformat(m.start[:10]), []
    first, last = day - LOOK_BACK, day + LOOK_AHEAD
    rows: list[Meeting] = []

    def titled(since: dt.date) -> dict:
        got = answered(CALENDAR, ["find", "--title", word_of(m.title), "--from", str(since), "--to", str(last)])
        lost.extend(f"「{x['calendar']}」 일정함을 못 읽어 지난 회의가 더 있을 수 있습니다" for x in got.get("shared_failed") or [])
        return got
    for name, read in (("회의실 예약", lambda: booked(day - ROOMS_STEP, last)), ("지난 일정", lambda: [from_event(e) for e in whole(titled, "found", first)])):
        try:
            rows += read()
        except cli.Stop as stop:
            lost.append(f"{name}을 못 봤습니다{aside(stop.line)}")
    return [x for x in merged(rows) if (x.start, series(x.title)) != (m.start, series(m.title))], list(dict.fromkeys(lost))


def peopled(meetings: list[Meeting]) -> list[Meeting]:
    """모이는 분까지 읽은 회의들 — 못 읽은 것은 날과 이름만으로 선다."""
    for x in meetings:
        if not x.people:
            with contextlib.suppress(cli.Stop):
                detailed(x)
    return meetings


def kin(m: Meeting, own: str, now: str) -> tuple[list[Meeting], list[Meeting], str]:
    """(지난번 같은 회의 — `now` 앞에 열린 것을 가까운 것부터, 제목에 이 이름이 든 다른 회의, 못 본 것). 이름이 같아도 사용자(`own`) 말고 모이는 분이 하나도 안
    겹치면 다른 회의다."""
    others, lost = around(m)
    day, met = dt.date.fromisoformat(m.start[:10]), m.names() - {own}
    same = peopled(sorted((x for x in others if recurs(x.title, m.title) and x.start < min(m.start, now)), key=lambda x: x.start, reverse=True)[:PAST_MOST])
    named = sorted((x for x in others if not recurs(x.title, m.title) and holds(m.title, x.title)), key=lambda x: abs(dt.date.fromisoformat(x.start[:10]) - day), reverse=True)
    alike = peopled(list({series(x.title): x for x in named}.values())[-ALIKE_MOST:])     # 이름마다 이 회의에 가장 가까운 날의 것 하나
    apart = [x for x in same if met and x.names() - {own} and not x.names() & met]
    return [x for x in same if x not in apart], [*apart, *alike], " · ".join(lost)


# ── 때를 부르는 말 ─────────────────────────────────────────────────────────────

def day_said(m: Meeting) -> str:
    """「12월 28일(월) 15:00–16:00」."""
    day = dt.date.fromisoformat(m.start[:10])
    return f"{day.month}월 {day.day}일({WEEKDAYS[day.weekday()]}) {span(m)}"


def span(m: Meeting) -> str:
    """「15:00–16:00」."""
    return m.start[11:] + (f"–{m.end[11:]}" if m.end else "")
