"""보고 창의 한 틀을 HTML 로 짓는다 — 머리의 다섯 날(`week_part`)과 그날의 장(`day_sheet`) · 왼쪽 목록(`side_part`) · 오른쪽 내용 칸(`pane_part`). 어디에 무엇이 서나는 `frame_items` 가,
어떻게 묶나는 `frame_groups` 가 정하고, 여기는 놓기만 한다(그날의 장의 차례만 여기서 세운다). 파일 · 망에 닿지 않는다.
"""

from __future__ import annotations

import html
import re
from html import escape as esc

from brief_const import WEEKDAYS
from brief_sheet import CHECK
from day_plan import DAY_MIN
from day_ties import MINE
from frame_card import MEETS, NEWS, TABS, TODO, WAITS
from frame_groups import Group, Head, Row, shown_in, whole_row, whole_turn
from frame_items import NO_CHECK, WIDE_TRAIL, Place
from job_words import PAST_HEAD, hour_words
from render_ink import SHOW_IN, SHOW_OUT, appt, attr
from week_strip import BAR_HOURS, LINES_MAX, MORE, NOT_YET, Bar, Line, StripDay

WEEK_LABEL, TABS_LABEL, VIEW_LABEL = "앞으로 다섯 날", "보고의 갈래", "목록을 묶는 법"
# 묶는 법 — (창의 스크립트가 쓰는 이름, 단추 글). 첫 것은 네 탭의 목록이고 나머지는 저마다 목록 하나다
BY_JOB = "job"
VIEWS = ((BY_JOB, "업무"), ("who", "사람"), ("org", "조직"))
DAY_MEETS, DAY_DUES, DAY_TOLD, DAY_NONE = "약속", "이날까지", "이날 달라지는 것", "이날 걸린 것이 없습니다."
DAY_SHEET = "day-{date}"
HEAD_TIP = "누르시면 위의 다섯 날에서 이 묶음의 것만 도드라집니다"
# 탭마다 빈 장의 말 — (실린 것이 없는 날, 다 치우신 뒤)
EMPTY = {TODO: ("하실 일이 없습니다", "오늘 하실 것은 끝났습니다"), WAITS: ("기다리는 답이 없습니다", "기다리는 답을 다 보셨습니다"),
         MEETS: ("적힌 회의가 없습니다", "회의를 다 보셨습니다"), NEWS: ("새 소식이 없습니다", "소식을 다 보셨습니다")}
ELSEWHERE = "{names}은 위의 탭에 있습니다."          # 실린 것이 없는 탭에서 다른 탭을 댄다
CLEARED_NOTE = "치우신 것은 왼쪽에 그대로 있습니다 — 누르시면 다시 보시고 되돌리실 수 있습니다."


# ── 머리의 다섯 날 ──────────────────────────────────────────────────────────

def bar_part(x: Bar) -> str:
    """막대 하나 — 09시부터 18시까지의 폭에서 차지하는 몫. 그 밖의 때면 빈 글. 아직 일정에 없는 약속의 몫은 넣으셔야 선다."""
    lo, hi = BAR_HOURS
    a, b = max(x.start, lo), min(x.end, hi)
    return f'<i style="left:{(a - lo) / (hi - lo):.2%};width:{(b - a) / (hi - lo):.2%}"{appt(x.appt, SHOW_IN)}{" hidden" if x.new else ""}></i>' if a < b else ""


def tail_part(x: Line) -> str:
    """줄의 꼬리 — 「일정에 없음」은 넣으시면 걷힌다."""
    return f"<em{appt(x.appt, SHOW_OUT)}>{esc(x.tail)}</em>" if x.tail == NOT_YET and x.appt else esc(x.tail)


def line_part(d: StripDay, x: Line, cls: str, hidden: bool = False) -> str:
    """날에 걸린 한 줄 — 누르면 그 일의 장이, 어느 장도 없는 줄(쉬는 날 · 넘친 수)이면 그날의 장이 선다. 글이 잘려도 이름 전체가 풍선말에 남는다. `hidden` 은 넘쳐서 「그 밖에」에 든 줄이다."""
    span = {"s": str(x.span[0]), "e": str(x.span[1])} if x.span else {}
    to = attr(job=x.job, **span) if x.job else attr(sheet=DAY_SHEET.format(date=d.date.isoformat()))
    return f'<button type="button" class="{cls}{" hot" if x.hot else ""}" title="{esc(x.words if x.appt else x.words + x.tail)}"{to}{appt(x.appt, "" if x.new else SHOW_IN)}{" hidden" if hidden else ""}><span>{esc(x.words)}</span>{tail_part(x)}</button>'


def week_part(days: list[StripDay]) -> str:
    """머리의 다섯 날 — 이름 · 막대 · 줄. 날을 누르면 그날의 일로, 줄을 누르면 그 일로 간다. 고르신 일의 날을 밝히고 그 일의 때를 얹는 것은 창의 스크립트다."""
    out = []
    for d in days:
        at, jobs = d.date.isoformat(), " ".join(dict.fromkeys(x.job for x in d.lines if x.job))
        over = len(d.lines) - len(d.shown)
        lines = "".join(line_part(d, x, "tie", n not in d.shown) for n, x in enumerate(d.lines))
        more = f'<button type="button" class="tie more"{attr(sheet=DAY_SHEET.format(date=at), more=MORE)}{"" if over else " hidden"}><span>{esc(MORE.format(n=over))}</span></button>'
        out.append(f'<section{attr(day=at, jobs=jobs, sheet=DAY_SHEET.format(date=at))}><h2><button type="button" class="day" aria-pressed="false">{esc(d.label)}</button></h2>'
                   f'<div class="bar">{"".join(map(bar_part, d.bars))}</div>{lines}{more}</section>')
    return f'<div class="week" role="group" aria-label="{WEEK_LABEL}"{attr(**{"from": str(BAR_HOURS[0]), "to": str(BAR_HOURS[1]), "lines": str(LINES_MAX)})}>{"".join(out)}</div>'


def day_row(x: Line, p: Place | None) -> str:
    """그날의 장의 한 줄 — 때(약속) · 이름 · 걸린 분과 누구 차례인가. 왼쪽 목록의 줄과 같은 말이고 창의 스크립트가 둘을 함께 바꾼다. 여는 장이 없는 줄은 근거의 링크를 든다."""
    if not x.job:
        return f'<li class="day-row"><b>{esc(x.words)}</b><span>{x.src}</span></li>'
    sub = whole_row(p).sub if p and p.sub != MINE and (x.due or p.tab == MEETS) else ""
    when = f"<i>{esc(hour_words(x.at.start, x.at.end))}</i>" if x.at else ""
    return (f'<li{appt("" if x.new else x.appt, SHOW_IN)}><button type="button" class="jump day-row{" hot" if x.hot else ""}"{attr(job=x.job)}{appt(x.appt, "")}>'
            f'{when}<b>{esc(x.name)}{tail_part(x)}</b><span>{sub}</span></button></li>')


def day_sheet(d: StripDay, places: dict[str, Place]) -> str:
    """그날의 장 — 머리에서 잘리거나 수로 준 줄까지 그날에 걸린 것 전부."""
    first = "".join(f'<p class="say">{esc(x.words + x.tail)}</p>' for x in d.lines if not (x.job or x.told))
    dues = sorted((x for x in d.lines if x.due and x.job), key=lambda x: whole_turn(places.get(x.job)))
    groups = ((DAY_MEETS, [x for x in d.lines if x.job and not (x.due or x.told)]), (DAY_DUES, dues), (DAY_TOLD, [x for x in d.lines if x.told]))
    lists = "".join(f'<h4 class="day-head">{name}</h4><ul class="day-list">{"".join(day_row(x, places.get(x.job)) for x in xs)}</ul>' for name, xs in groups if xs)
    at, none = d.date.isoformat(), f'<p class="note">{DAY_NONE}</p>'
    return (f'<article class="item extra" id="{DAY_SHEET.format(date=at)}"{attr(day=at)}><div class="body"><h3 tabindex="-1">{d.date.month}월 {d.date.day}일 {WEEKDAYS[d.date.weekday()]}요일</h3>'
            f'{first + lists or none}</div></article>')


# ── 왼쪽 — 탭과 목록 ─────────────────────────────────────────────────────────

def row_part(r: Row) -> str:
    """목록의 한 줄 — 이름 · 기한 · 덧말."""
    p = r.place
    return (f'<button type="button" class="row{" gone" if p.gone else ""}"{attr(job=p.id)}{appt(r.appt, SHOW_IN)}{"" if shown_in(r) else " hidden"}><b>{r.title or p.title}</b>'
            f'<i{" class=hot" if p.hot or p.near else ""}>{esc(r.due)}</i><span>{r.sub}</span></button>')


def head_part(h: Head, n: int, first: bool) -> str:
    """묶음의 머리 — 이름과 그 묶음의 수. 누르는 머리(`Head.press`)는 단추 하나다. 이름이 없는 묶음은 앞 묶음과 가르는 금만 선다."""
    if not h.name:
        return "" if first else "<hr>"
    name = f"<b>{esc(h.name)}</b> {esc(h.title)}".rstrip() if h.who else esc(h.name)
    said = f"<span>{name}</span><i>{n}건</i>"
    body = f'<button type="button" aria-pressed="false" title="{HEAD_TIP}">{said}</button>' if h.press else said
    return f'<h2{" class=who" if h.who else " class=rest" if h.rest else ""}{"" if n else " hidden"}>{body}</h2>'


def groups_part(groups: list[Group]) -> str:
    """목록의 몸 — 묶음마다 머리와 줄들."""
    return "".join(head_part(h, sum(map(shown_in, rows)), n == 0) + "".join(map(row_part, rows)) for n, (h, rows) in enumerate(groups))


def list_part(tab: str, groups: list[Group], n: int) -> str:
    """탭 하나의 목록 — 빈 목록의 말은 줄이 다 빠진 뒤에도 서게 늘 함께 짓는다."""
    none = any(shown_in(r) for _, rows in groups for r in rows)
    return (f'<div class="list" role="tabpanel" id="list-{n}"{attr(tab=str(n), whole="1" if tab == MEETS else None)} aria-label="{esc(tab)}"{"" if n == 0 else " hidden"}>'
            f'<p class="empty"{" hidden" if none else ""}>{EMPTY[tab][0]}</p>{groups_part(groups)}</div>')


def view_part(ways: list[list[Group]]) -> tuple[str, str]:
    """(목록을 묶는 법의 단추들, 사람 · 조직으로 묶은 목록들) — 걸린 분을 댄 줄이 없는 날은 둘 다 안 선다."""
    if not all(ways):
        return "", ""
    pick = "".join(f'<button type="button"{attr(view=kind)} aria-pressed="{"true" if n == 0 else "false"}">{words}</button>' for n, (kind, words) in enumerate(VIEWS))
    lists = "".join(f'<div class="list" id="list-{kind}"{attr(by=kind)} aria-label="{words}" hidden>{groups_part(groups)}</div>' for (kind, words), groups in zip(VIEWS[1:], ways))
    return f'<div class="view" role="group" aria-label="{VIEW_LABEL}">{pick}</div>', lists


def side_part(tabs: dict[str, list[Group]], ways: list[list[Group]]) -> str:
    """왼쪽 칸 — 묶는 법 · 네 탭(목록에 선 것의 수 — 끝난 일은 안 센다)과 탭마다의 목록(`tabs`) · 같은 줄을 달리 묶은 목록들(`ways`)."""
    left = {tab: sum((r.place.count or tab == MEETS) and shown_in(r) for _, rows in groups for r in rows) for tab, groups in tabs.items()}
    bar = "".join(f'<button type="button" role="tab" aria-selected="{"true" if n == 0 else "false"}" aria-controls="list-{n}"{attr(tab=str(n))}>{esc(tab)} '
                  f'<span class="n-left">{left[tab]}</span></button>' for n, tab in enumerate(tabs))
    view, others = view_part(ways)
    return view + f'<div class="tabs" role="tablist" aria-label="{TABS_LABEL}">{bar}</div>' + "".join(list_part(tab, groups, n) for n, (tab, groups) in enumerate(tabs.items())) + others


# ── 오른쪽 — 내용 칸 ─────────────────────────────────────────────────────────

TAG = re.compile(r"<[^>]*>")


def trail_part(p: Place) -> str:
    """지금까지 — 걸음마다 때 · 있은 일 · 덧말. 많으면 위에서 아래로 선다. 걸음이 없는 소식과 끝난 일은 자리도 없다."""
    if not p.steps:
        return ""
    more = lambda x: f'<span class="what" title="{esc(html.unescape(TAG.sub("", x)))}">{x}</span>' if x else ""  # noqa: E731
    rows = "".join(f'<li{f" class={cls}" if cls else ""}>{esc(when)}<b>{event}</b>{more(detail)}</li>' for when, event, detail, cls in p.steps)
    return f'<ol class="trail{" tall" if len(p.steps) > WIDE_TRAIL else ""}" aria-label="{PAST_HEAD}">{rows}</ol>'


def span_data(p: Place) -> str:
    """머리의 다섯 날에 얹을 때 — 걸린 날과 자정에서 센 시작 · 끝의 분."""
    if p.span is None:
        return attr(day=p.day.isoformat() if p.day else None)
    a, b = p.span
    end = b.hour * 60 + b.minute if b.date() == a.date() else DAY_MIN
    return attr(day=a.date().isoformat(), s=str(a.hour * 60 + a.minute), e=str(end))


def item_part(p: Place, on: bool) -> str:
    """내용 칸 한 장 — 어느 줄이든 같은 자리에 같은 것이 선다."""
    line = f"<b>{p.line}</b>" if p.hot else p.line
    who = f"<span>{p.who}</span>" if p.who else ""
    none = ' class="none"' if p.checks == NO_CHECK else ""
    return (f'<article class="item{" on" if on else ""}" id="{p.id}"{attr(tab=str(TABS.index(p.tab)), count=None if p.count else "0")}{appt(p.appt)}{span_data(p)} aria-labelledby="h-{p.id}">'
            f'<div class="body"><div class="top"><h3 id="h-{p.id}" tabindex="-1">{p.title}</h3><p class="when">{line}{who}</p></div>{trail_part(p)}<div class="made">{p.made}</div></div>'
            f'<div class="foot"><div class="seat"><b>{CHECK}</b><p{none}>{p.checks}</p></div><div class="acts">{p.acts}</div></div></article>')


def empty_part(tab: str, n: int, left: dict[str, int], on: bool) -> str:
    """탭 하나의 빈 장 — `left` 는 탭마다 실린 수다. 실린 것이 없는 탭이면 다른 탭에 무엇이 있나를 대고, 아니면 다 치우신 뒤의 말과 셈(창의 스크립트)이 선다."""
    none, done = EMPTY[tab]
    others = " · ".join(f"{t} {k}건" for t, k in left.items() if k)
    note = f'<p class="tally"></p><p class="note"{attr(done=CLEARED_NOTE)}>{CLEARED_NOTE}</p><ul class="rest-list"></ul>' if left[tab] else f'<p class="note">{ELSEWHERE.format(names=others)}</p>' if others else ""
    return f'<article class="item none-sheet{" on" if on else ""}" id="none-{n}"{attr(tab=str(n))}><div class="body"><h3 tabindex="-1"{attr(done=done if left[tab] else none)}>{done if left[tab] else none}</h3>{note}</div></article>'


def pane_part(places: list[Place]) -> str:
    """내용 칸의 장들 — 줄마다 한 장과 탭마다의 빈 장. 첫 탭의 첫 장이 선 채로 지어진다."""
    first = next((p for p in places if p.tab == TODO and p.count), None)
    left = {tab: sum(p.tab == tab and (p.count or tab == MEETS) for p in places) for tab in TABS}
    items = "".join(item_part(p, p is first) for p in places)
    return items + "".join(empty_part(tab, n, left, n == 0 and first is None) for n, tab in enumerate(TABS))
