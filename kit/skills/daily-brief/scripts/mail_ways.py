"""이메일 보고의 하실 일을 날짜별 · 업무별 · 사람별 표로 묶는다 — 「기한이 지난 것」 · 「그 밖의 것」의 머리와 왼쪽 칸의 「하실 일 N」, 줄마다 붙는 때 · 걸린 분 · 업무 · 「답 기다림」이 여기서 정해지고, 어느 표를 펴 두나는 `mail_page`
가 고른다. 묶는 법은 보고 창의 것이다(`frame_groups`). 파일 · 망에 닿지 않는다."""

from __future__ import annotations

import html
from itertools import groupby

from choices import AREA, DAY, PERSON
from day_names import long_day
from frame_card import WAITS
from frame_groups import BY_PERSON, Group, by_area, by_tie, names_of
from frame_items import Place
from mail_items import DECIDE, due_words, mail_name
from mail_look import hot, pair_row, soft, tag, text
from mail_read import Bunch, Morning

LATE, NO_DAY = "기한이 지난 것", "그 밖의 것"
WAITING_TAIL = "답 기다림"
NAME_CELL = 120  # 메일 표의 왼쪽 칸(날 · 업무 · 사람 이름)의 폭(픽셀)
JOBS = "하실&nbsp;일&nbsp;{n}"                           # 왼쪽 칸의 수 — 날의 칸도 이 말이다


def day_name(p: Place, m: Morning) -> str:
    """그 일이 설 날의 머리 — 지난 것, 끝내실 날, 기한 없이 그날에 걸린 것, 날이 없는 것."""
    if p.late:
        return LATE
    return long_day(p.due_day, m.now.date()) if p.due_day else NO_DAY


def tied_bunches(groups: list[Group], m: Morning) -> list[Bunch]:
    """창의 묶음들에서 하실 일과 기다리는 답만 — 묶음 안은 급한 차례다."""
    order = {p.id: n for n, p in enumerate([*m.todo(), *m.tab(WAITS)])}
    out = [Bunch(head.name, sorted((r.place for r in rows if r.place.id in order), key=lambda p: order[p.id]), head.title) for head, rows in groups]
    return [b for b in out if b.places]


def bunches(m: Morning, way: str) -> list[Bunch]:
    """그 법으로 묶은 것 — 사람별에서는 한 일이 여러 분께 서고 기다리는 답도 든다. 그 법으로 가를 것이 없는 보고(갈래가 하나 · 걸린 분을 댄 줄이 없음)면 빈 목록."""
    if way == AREA:
        groups = by_area(m.todo())
        return tied_bunches(groups, m) if groups and groups[0][0].name else []
    if way == PERSON:
        return tied_bunches(by_tie(m.every(), BY_PERSON), m)
    return [Bunch(name, list(ps), late=name == LATE) for name, ps in groupby(m.todo(), key=lambda p: day_name(p, m))]


def red(p: Place) -> bool:
    """때를 붉게 쓸 일인가 — 지난 것과, 기한 없이 붉은 표지(반려)를 단 것."""
    return p.late or p.hot and p.due_at is None


def who_area(p: Place, way: str = DAY, lone: bool = False) -> list[str]:
    """이름 뒤에 따라붙는 것(HTML) — 걸린 분들과 업무의 갈래. 그 표가 왼쪽 칸에 세운 것은 뺀다(한 건씩 걸린 분들의 묶음이면 `lone` 이라 분을 댄다)."""
    who = html.escape(names_of(list(p.ties))) if way != PERSON or lone else ""
    return [who, html.escape(p.area.replace(" · ", "·")) if way != AREA else ""]


def group_line(p: Place, way: str, m: Morning, lone: bool = False, at: str = "", tail: str = "") -> str:
    """표의 한 줄 — 그 표가 가르는 것은 왼쪽 칸이 들고 줄은 나머지를 든다. 날짜별 표는 날이 왼쪽 칸에 있어 시각만 이름 앞에 선다(지난 것은 날까지). 일정에도 선 일이면 그 시각(`at`)과 꼬리(`tail`)를 받는다."""
    waits = p.tab == WAITS
    due = at or ("" if waits else html.escape(due_words(p, m) if way != DAY or p.late else f"{p.due_at:%H:%M}" if p.due_at else ""))
    due = hot(due) if due and red(p) else due
    who, area = who_area(p, way, lone)
    rest = " · ".join(filter(None, [html.escape(tail), who, "" if way == DAY else due, area, WAITING_TAIL if waits else ""]))
    return text("day-line", " ".join(filter(None, [due if way == DAY else "", mail_name(p, m), tag(DECIDE) if p.decide else "", soft(rest) if rest else ""])))


def group_rows(groups: list[Bunch], way: str, m: Morning) -> str:
    """묶음들의 표의 줄 — 날의 줄과 같은 꼴이다: 왼쪽에 이름과 하실 일의 수, 곁에 그 묶음의 일과 기다리는 답."""
    out = ""
    for b in groups:
        n = sum(p.tab != WAITS for p in b.places)
        count = "<br>" + text("count", JOBS.format(n=n)) if n else ""
        out += pair_row(text("day", html.escape(f"{b.name} {b.title}".strip())) + count, "".join(group_line(p, way, m, b.name == BY_PERSON.lone) for p in b.places), NAME_CELL)
    return out
