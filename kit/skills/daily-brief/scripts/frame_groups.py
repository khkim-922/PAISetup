"""왼쪽 목록을 묶는 법과 줄의 차례를 정한다 — 하실 일과 기다리는 답은 업무로 급한 것부터, 회의는 날로, 소식은 적힌 묶음으로 가르고, 「사람」 · 「조직」으로 바꿔 묶으며, 묶음의 머리를 세울 최소 줄 수와 이름을 몇 분까지 쓰나도 여기서 정한다. 묶는 법은
차례와 둘째 줄의 앞머리만 바꾼다. 파일 · 망에 닿지 않는다."""

from __future__ import annotations

import datetime as dt
from collections.abc import Callable
from dataclasses import dataclass
from html import escape as esc

from brief_sections import NEWS_GROUPS, PASSED
from day_names import long_day
from day_ties import MINE, Timed
from frame_card import MEETS, NEWS, TABS, TODO, WAITS
from frame_items import Place
from frame_people import HOWS, TOGETHER, Tie
from clock import day_words
from job_words import start_words

DECIDE = "<em>정하실 것</em>"                       # 머리를 쓰셔야 넘어가는 일의 표 — 글이 길어 잘려도 남게 둘째 줄의 맨 앞에 선다
OTHER_AREA, NO_HOUR = "그 밖의 일", "때를 못 읽은 회의"
AREA_ROWS, AREA_MIN = 6, 2                        # 줄이 이보다 적거나 이름 있는 갈래가 이보다 적으면 갈래의 머리를 안 세운다
NAMES_MAX = 2                                     # 둘째 줄에 이어 쓰는 분의 수 — 넘으면 나머지는 수로 센다
CROWD = 6                                         # 회의의 분들이 이보다 많으면 저마다 묶음을 안 만든다
OTHERS = "{names} 밖에 {n}분"


@dataclass(frozen=True)
class Head:
    """묶음의 머리 — 이름(빈 글이면 머리 없이 줄만 선다) · 그 곁의 직책 · 사람인가 · 나머지를 모은 묶음인가 · 누르면 다섯 날에서 그 묶음의 것이 도드라지나. 누르는 머리는 한 분 · 한 조직 ·
    한 업무의 이름뿐이다 — 나머지를 모은 묶음은 함께 도드라져도 답하는 것이 없고, 날로 묶은 머리는 다섯 날이 벌써 말한다."""
    name: str
    title: str = ""
    who: bool = False
    rest: bool = False
    press: bool = False


@dataclass(frozen=True)
class Row:
    """목록의 한 줄 — 자리 · 둘째 줄의 글(HTML) · 기한 칸의 말. 다른 탭의 일이 약속으로 한 번 더 서면 그 약속의 이름(`title` · HTML) · 때(`at`) · 열쇠(`appt`) · 아직 일정에 없나(`new`)를 든다."""
    place: Place
    sub: str
    due: str
    title: str = ""
    at: tuple[dt.datetime, dt.datetime] | None = None
    appt: str = ""
    new: bool = False


Group = tuple[Head, list[Row]]


def plain_row(p: Place) -> Row:
    """그 탭의 목록에 서는 줄 — 적힌 그대로."""
    return Row(p, marked(p, p.sub), p.due, at=p.span, appt=p.appt)


def meet_row(p: Place, x: Timed) -> Row:
    """다른 탭의 일이 든 약속 하나가 「회의」에 서는 줄 — 여는 장은 그 일의 장이다."""
    return Row(p, MINE, start_words(x.start, x.end), esc(x.words), (x.start, x.end), x.appt, x.new)


def shown_in(r: Row) -> bool:
    """지을 때 보이는 줄인가 — 아직 안 넣으신 약속은 넣으신 뒤에 선다."""
    return not r.new


def marked(p: Place, words: str) -> str:
    """둘째 줄의 글 — 정하실 일이면 그 표를 앞에 단다."""
    return f"{DECIDE} {words}".rstrip() if p.decide else words


# ── 탭 안의 묶음 ───────────────────────────────────────────────────────────

def urgency(p: Place, lead: str = "") -> tuple[int, dt.date]:
    """급한 차례 — 오늘의 한마디가 말하는 일(`lead`), 기한이 지난 일, 날이 이른 일, 날이 없는 일, 벌써 끝난 일."""
    return (3 if p.gone else -1 if p.id == lead else 0 if p.late else 1 if p.due_day else 2, p.due_day or dt.date.max)


def by_area(places: list[Place], lead: str = "") -> list[Group]:
    """업무의 갈래로 — 가장 급한 일이 든 갈래부터, 갈래 안에서도 급한 것부터. 갈래에 안 드는 일은 「그 밖의 일」, 지난 보고 뒤 끝난 것은 맨 끝이다. 줄이 적거나 갈래가 하나면 머리 없이 선다."""
    order = sorted(places, key=lambda p: urgency(p, lead))
    left, gone = [p for p in order if not p.gone], [p for p in order if p.gone]
    named = list(dict.fromkeys(p.area for p in left if p.area))
    heads = [*named, ""] if len(left) >= AREA_ROWS and len(named) >= AREA_MIN else []
    out = [(Head(name or OTHER_AREA, rest=not name, press=bool(name)), [plain_row(p) for p in left if p.area == name]) for name in heads] or [(Head(""), [plain_row(p) for p in left])]
    return [g for g in [*out, *((Head(name, rest=True), [plain_row(p) for p in gone if p.group == name]) for name in dict.fromkeys(p.group for p in gone))] if g[1]]


def by_day(rows: list[Row], made: dt.date) -> list[Group]:
    """회의와 약속을 날로, 때의 차례로 — 때를 못 읽은 것은 끝에 선다."""
    def name(r: Row) -> str:
        return long_day(r.at[0].date(), made) if r.at else NO_HOUR
    order = sorted(rows, key=lambda r: r.at[0] if r.at else dt.datetime.max)
    return [(Head(x), [r for r in order if name(r) == x]) for x in dict.fromkeys(map(name, order))]


def by_kind(places: list[Place]) -> list[Group]:
    """소식을 적힌 묶음 그대로 — 정해진 묶음은 그 차례로, 다른 이름은 그 사이에, 훑고 넘긴 메일은 끝에 선다. 이름이 줄과 같은 묶음은 머리를 안 세운다."""
    names = list(dict.fromkeys(p.group for p in places))
    order = [*(x for x in NEWS_GROUPS[:-1] if x in names), *(x for x in names if x not in NEWS_GROUPS), *(x for x in names if x == PASSED)]
    return [(Head("" if x in (NEWS, PASSED) else x), [plain_row(p) for p in places if p.group == x]) for x in order]


def by_tab(places: list[Place], timed: list[Timed], made: dt.date, lead: str = "") -> dict[str, list[Group]]:
    """탭마다의 목록 — 하실 일과 기다리는 답은 업무의 갈래로, 회의는 날로(`timed` 가운데 다른 탭의 일이 든 약속까지), 소식은 적힌 묶음으로. `lead` 는 오늘의 한마디가 말하는 일의 장이다."""
    mine = {tab: [p for p in places if p.tab == tab] for tab in TABS}
    known = {p.id: p for p in places}
    meets = [*map(plain_row, mine[MEETS]), *(meet_row(known[x.job], x) for x in timed if (p := known.get(x.job)) and p.tab != MEETS and (x.appt or not x.new))]
    return {tab: by_area(ps, lead) if tab in (TODO, WAITS) else by_day(meets, made) if tab == MEETS else by_kind(ps) for tab, ps in mine.items()}


# ── 걸린 분으로 · 조직으로 ──────────────────────────────────────────────────

@dataclass(frozen=True)
class Way:
    """걸린 분들로 묶는 한 가지 법 — 무엇으로 가르나 · 묶음의 머리 · 줄의 앞머리에 이름이 서나 · 한 건씩인 것과 걸린 데 없는 것의 이름."""
    key: Callable[[Tie], str]
    head: Callable[[Tie], Head]
    named: bool
    lone: str
    nobody: str


BY_PERSON = Way(lambda t: t.address.casefold(), lambda t: Head(t.name, t.title, who=True, press=True), False, "한 건씩 걸린 분들", "걸린 분이 없는 것")
BY_ORG = Way(lambda t: t.org, lambda t: Head(t.org, press=True), True, "한 건씩 걸린 조직", "걸린 분이 없는 것")


def grouping(p: Place, way: Way) -> list[Tie]:
    """그 일이 묶음을 만드는 분들 — 여럿이 모이는 회의(`CROWD` 넘게)의 분들은 빠진다: 부서 회의 하나가 온 부서의 묶음을 만든다."""
    crowd = len({way.key(t) for t in p.ties if t.how == TOGETHER}) > CROWD
    return [t for t in p.ties if way.key(t) and not (crowd and t.how == TOGETHER)]


def names_of(ties: list[Tie]) -> str:
    """분들의 이름 — 많으면 앞의 몇 분과 나머지의 수."""
    names = list(dict.fromkeys(f"{t.name} {t.title}".strip() for t in ties))
    shown = " · ".join(names[:NAMES_MAX])
    return shown if len(names) <= NAMES_MAX else OTHERS.format(names=shown, n=len(names) - NAMES_MAX)


def tied_row(p: Place, ties: list[Tie], lead: str) -> Row:
    """걸린 분으로 묶은 목록의 줄 — 이름(그 줄에서 앞에 세울 때) · 누구 차례인가 · 그 일의 덧말. 회의는 날을 떼어 볼 수 없어 날도 단다. 기다리는 답의 덧말은 그분의 이름이라 다시 안 적는다."""
    how = min((t.how for t in ties), key=HOWS.index)
    names = names_of([t for t in ties if t.how == how])
    head = (f"{esc(lead)} · " if lead else "") + (f"<strong>{esc(names)}</strong> — " if names else "") + esc(how)
    due = f"{day_words(p.span[0])} {p.due}" if p.tab == MEETS and p.span else p.due
    return Row(p, marked(p, head + (f" · {p.sub}" if p.sub and p.tab != WAITS else "")), due)


def whole_row(p: Place) -> Row:
    """묶음 밖에 홀로 서는 줄 — 걸린 분들의 이름과 누구 차례인가까지. 걸린 분이 없으면 그 탭의 줄 그대로다."""
    return tied_row(p, list(p.ties), "") if p.ties else plain_row(p)


def whole_turn(p: Place | None) -> tuple[bool, int]:
    """홀로 서는 줄들의 차례 — 정하실 것, 그다음 내 차례인 것부터."""
    return (not (p and p.decide), min((HOWS.index(t.how) for t in p.ties), default=0) if p else 0)


def by_tie(places: list[Place], way: Way) -> list[Group]:
    """걸린 분(이나 그 조직)마다 — 두 건 넘게 걸린 데마다 한 묶음, 한 건씩인 것은 한 묶음, 그 뒤가 걸린 분이 없는 것이다. 한 일이 여러 묶음에 설 수 있다. 소식과 걸린 분이 없는 일정은 사람의
    일이 아니라 여기 없고, 걸린 분을 댄 줄이 하나도 없으면 빈 목록이다."""
    places = [p for p in places if p.tab != NEWS and not p.gone]
    order, mine = {id(p): n for n, p in enumerate(places)}, {}
    for p in places:
        for t in grouping(p, way):
            mine.setdefault(way.key(t), {}).setdefault(id(p), (p, []))[1].append(t)
    first = lambda ties: min(HOWS.index(t.how) for t in ties)  # noqa: E731
    seat = lambda x: (first(x[1]), order[id(x[0])])  # noqa: E731
    many = sorted((sorted(rows.values(), key=seat) for rows in mine.values() if len(rows) > 1), key=lambda rows: seat(rows[0]))
    bare = lambda ties: ties if way.named else [Tie(t.address, "", t.how) for t in ties]  # noqa: E731
    out = [(way.head(rows[0][1][0]), [tied_row(p, bare(ties), "") for p, ties in rows]) for rows in many]
    shown = {id(p) for rows in many for p, _ in rows}
    lone = sorted(((p, list(p.ties)) for p in places if p.ties and id(p) not in shown), key=seat)
    alone = [p for p in places if not p.ties and p.tab != MEETS]
    out += [(Head(way.lone, rest=True), [tied_row(p, ties, ties[0].org if way.named and len({t.org for t in ties}) == 1 else "") for p, ties in lone])] if lone else []
    return out + ([(Head(way.nobody, rest=True), [plain_row(p) for p in alone])] if alone else []) if mine else []
