"""하루의 시간표를 그린다 — 셈한 하루(`day_plan.Plan`)를 보고 창의 시간표 HTML(`day_part`)로. 왼쪽 칸은 사용자, 오른쪽 칸은 비서이고, 카드마다의
글은 카드가 들어 여기 줄은 이름 · 때 · 걸리는 시간과 그 카드로 가는 닻뿐이다. 메일 한 장이 같은 HTML 을 읽으니 자리(위 · 높이)는 꾸밈의 값으로만
주고, 자리를 뺀 채 위에서 아래로 읽어도 뜻이 서게 짓는다. 파일 · 망에 닿지 않는다.
"""

from __future__ import annotations

import datetime as dt
import html
import pathlib
import sys
from collections.abc import Callable

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))   # 곁의 손가락들 — `-I` 로 돌아도 싣는다
from brief_cards import FACT, card_head  # noqa: E402
from brief_const import WEEKDAYS  # noqa: E402
from day_plan import BUSY, DAY_MIN, FREE, LUNCH, Day, Entry, Plan, Segment, Slot  # noqa: E402
from brief_inline import OVER, PILL, plain  # noqa: E402
from brief_tasks import Task  # noqa: E402
from task_kinds import VIA_TALK  # noqa: E402

EMPTY, OVER_TAIL, MIN_HEAD = "비어 있습니다", " 넘칩니다", "약 "      # 창의 스크립트도 이 말로 다시 그린다
NOW_WORD, LATER_WORD, ORDER_WORD, AFTER_WORD = "지금", "틈나면", "차례", "그 뒤"
ALL_DAY = "종일"
NO_MEETING, WITH, OPTIONAL_SAID = "꼭 가실 회의 없음", "같이", "안 가셔도 되는 자리"
UNREAD_SAID = "일정을 못 읽어 비는 시간을 세지 않고 차례만 세웠습니다 — {why}"
ELSE_FIELD = "답이 없으시면"                       # 물음의 칸 — 답이 안 오면 비서가 어떻게 하나
FREE_MAX_PX, LUNCH_PX, END_PX = 96, 36, 24         # 비는 시간 한 토막의 가장 큰 높이 — 빈 종이를 늘이지 않는다
MEET_LEAST_PX, SCALE_MAX = 32, 2.0                 # 회의 이름이 읽히는 높이 · 그 높이를 맞추느라 회의 덩이를 늘이는 한도(분마다 px)
BAR_LEAST_PX = 8                                   # 할 일 왼쪽 막대의 가장 짧은 길이

Inline = Callable[[str], str]                      # 줄 안의 글 → HTML(링크 없이) — 부르는 쪽(`render.Ink`)이 끼운다


# ── 시각 · 길이의 말 ─────────────────────────────────────────────────────────

def clock_words(minute: int) -> str:
    """자정에서 센 분 → 「09:30」."""
    return f"{minute // 60:02d}:{minute % 60:02d}"


def spoken(minute: int) -> str:
    """말로 읽는 시각 — 9시 · 9시 반 · 3시 20분."""
    rest = minute % 60
    return f"{(minute // 60 + 11) % 12 + 1}시" + (" 반" if rest == 30 else f" {rest}분" if rest else "")


def length_words(minutes: int) -> str:
    """길이 — 3시간 40분 · 40분."""
    hours, rest = divmod(minutes, 60)
    return " ".join(filter(None, (f"{hours}시간" if hours else "", f"{rest}분" if rest else ""))) or "0분"


def edge_words(day: Day, at: dt.datetime) -> str:
    """회의의 시작이나 끝 — 이 날의 것이면 「09:30」, 다른 날의 것이면 날까지 「11/16 09:30」."""
    minute = day.minute(at)
    return clock_words(minute) if 0 <= minute <= DAY_MIN else f"{at.month}/{at.day} {at:%H:%M}"


def when_words(day: Day, slot: Slot) -> str:
    """회의의 때 — 「09:30–10:30」, 이 날을 통째로 덮으면 「종일」."""
    whole = day.minute(slot.start) <= 0 and day.minute(slot.end) >= DAY_MIN
    return ALL_DAY if whole else f"{edge_words(day, slot.start)}–{edge_words(day, slot.end)}"


# ── 줄 하나 ─────────────────────────────────────────────────────────────────

def esc(text: str) -> str:
    """속성 · 글에 넣을 수 있게."""
    return html.escape(text, quote=True)


def due_part(e: Entry, day: Day) -> str:
    """할 일의 기한 — 카드 머리에 적힌 첫 표지(`{…}` · 지난 것은 `{!…}`), 없으면 칸의 기한 시각(이 날이면 시각만), 그것도 없으면 빈 글."""
    over, pill = OVER.search(e.item.text), PILL.search(e.item.text)
    if over:
        return f'<span class="s due late">{esc(over.group(1).strip())}</span>'
    if pill:
        return f'<span class="s due">{esc(pill.group(1).strip())}</span>'
    return f'<span class="s due">{edge_words(day, e.slot.due)}까지</span>' if e.slot.due else ""


def work_row(e: Entry, plan: Plan, talk: Task | None, inline: Inline) -> str:
    """내 할 일 한 줄 — 이름(카드로 가는 닻) · 기한 · 걸리는 시간. 같이 의논할 일(`talk`)이 있으면 「같이」와 숨은 대화 단추가 붙는다(창의
    스크립트가 카드의 그 단추를 대신 누른다)."""
    due = f' data-due="{plan.day.minute(e.slot.due)}"' if e.slot.due else ""
    tail = (f'<div class="both"><span class="who">{WITH}</span><button type="button" class="put ghost day-talk" data-go="{esc(talk.id)}" hidden></button>'
            '<p class="day-said late" aria-live="polite" hidden></p></div>'
            if talk else "")
    return (f'<div class="work{" with" if talk else ""}" data-anchor="{e.anchor}" data-min="{e.slot.minutes}"{due} '
            f'style="--len:{max(BAR_LEAST_PX, e.slot.minutes)}px"><a class="t" href="#{e.anchor}">{inline(card_head(e.item.text)[0])}</a>'
            f'{due_part(e, plan.day)}<span class="s min">{MIN_HEAD}{length_words(e.slot.minutes)}</span>{tail}</div>')


def back_rows(tasks: list[tuple[Task, str]]) -> str:
    """맡긴 일이 다 되면 돌아올 내 일(정리 읽기 · 써 둔 답장 보내기) — 숨어 있다가 창의 스크립트가 그 일이 된 때 꺼낸다."""
    return "".join(f'<div class="work back" data-anchor="{anchor}" data-back="{esc(t.id)}" data-min="{t.row.back[1]}" style="--len:{BAR_LEAST_PX}px" hidden>'
                   f'<a class="t" href="#{anchor}">{esc(t.card)} — {t.row.back[0]}</a><span class="s min">{MIN_HEAD}{length_words(t.row.back[1])}</span></div>'
                   for t, anchor in tasks if t.row.back[0])


def place_of(e: Entry) -> str:
    """회의의 곳 — 카드 머리 뒤의 글 가운데 첫 「 · 」 뒤, 표지를 걷은 맨글자."""
    rest = card_head(e.item.text)[1]
    return plain(PILL.sub("", rest)).partition(" · ")[2].strip()


def late_part(e: Entry) -> str:
    """회의의 붉은 표지(`{!…}` — 회의실 안 잡힘 따위) — 들어가시기 전에 풀 일이라 줄에 바로 선다. 없으면 빈 글."""
    over = OVER.search(e.item.text)
    return f'<span class="s late">{esc(over.group(1).strip())}</span> ' if over else ""


def columns(seg: Segment, day: Day) -> list[tuple[Entry, int, int]]:
    """덩이의 회의마다 (회의, 몇째 칸, 나란히 선 칸의 수) — 겹치는 회의끼리만 칸을 나누고, 앞 회의가 끝난 칸은 다시 쓴다."""
    out: list[tuple[Entry, int, int]] = []
    group: list[tuple[Entry, int]] = []
    ends: list[int] = []                               # 칸마다 마지막 회의가 끝나는 분
    for m in seg.meets:
        a, b = day.span(m.slot)
        if ends and a >= max(ends):
            out += [(e, col, len(ends)) for e, col in group]
            group, ends = [], []
        col = next((i for i, end in enumerate(ends) if end <= a), len(ends))
        ends[col:col + 1] = [b]
        group.append((m, col))
    return out + [(e, col, len(ends)) for e, col in group]


def meet_block(e: Entry, col: int, cols: int, seg: Segment, plan: Plan, inline: Inline) -> str:
    """회의 하나 — 이름 · 때 · 곳. 자리(`--top` · `--h` · 겹치면 `--x` · `--w`)는 덩이 안의 몫으로 준다."""
    span = seg.end - seg.start
    a, b = plan.day.span(e.slot)
    where = " · ".join(filter(None, (when_words(plan.day, e.slot), place_of(e))))
    side = f";--x:{col / cols:.2%};--w:{1 / cols:.2%}" if cols > 1 else ""
    return (f'<a class="meet{" part" if side else ""}" href="#{e.anchor}" style="--top:{(a - seg.start) / span:.2%};--h:{(b - a) / span:.2%}{side}">'
            f'<strong>{inline(card_head(e.item.text)[0])}</strong>{late_part(e)}<span class="s">{esc(where)}</span></a>')


def ask_box(e: Entry, inline: Inline) -> str:
    """그때 곁에 설 물음 하나 — 물음 · 답이 없으시면 어떻게 하나 · 답하러 가는 닻."""
    other = next((m.group("value") for m in map(FACT.match, e.item.subs) if m and m.group("label").strip() == ELSE_FIELD), "")
    said = f'<span class="s">{ELSE_FIELD} {inline(other)}</span>' if other else ""
    return f'<div class="job ask-near"><strong>{inline(e.item.text)}</strong>{said}<a class="answer-link" href="#{e.anchor}">답하기</a></div>'


# ── 토막 하나 ───────────────────────────────────────────────────────────────

def gutter(word: str, ticks: str = "") -> str:
    """왼쪽 눈금 칸 — 시각이나 차례의 말."""
    return f'<div class="at"><span class="tm">{word}</span>{ticks}</div>'


def helper(parts: str) -> str:
    """비서 칸 — 든 것이 없으면 빈 글."""
    return f'<div class="helper">{parts}</div>' if parts else ""


def mine_cell(rows: list[str], side: str, blank: str) -> str:
    """내 칸 — 할 일의 줄들, 비서 칸(첫 줄 곁), 비었거나 넘친다는 말."""
    return f'<div class="mine">{"".join(rows[:1])}{helper(side)}{"".join(rows[1:])}{blank}</div>'


def optional_rows(entries: list[Entry], day: Day, inline: Inline) -> str:
    """안 가셔도 되는 회의들 — 시간을 막지 않아 시작과 이름만."""
    return "".join(f'<a class="opt" href="#{m.anchor}">{when_words(day, m.slot).partition("–")[0]} {inline(card_head(m.item.text)[0])}'
                   f'<span class="s">{OPTIONAL_SAID}</span></a>' for m in entries)


def free_row(seg: Segment, rows: list[str], back: str, side: str, plan: Plan, inline: Inline) -> str:
    """비는 시간 한 토막 — 놓은 할 일 · 안 가셔도 되는 회의 · 비었거나 넘친다는 말."""
    over = -seg.left()
    said = "" if rows and over <= 0 else length_words(over) + OVER_TAIL if rows else EMPTY
    blank = f'<p class="blank{" late" if rows and over > 0 else ""}"{"" if said else " hidden"}>{said}</p>'
    return (f'<div class="slot {FREE}" data-s="{seg.start}" data-e="{seg.end}" style="--least:{min(FREE_MAX_PX, seg.end - seg.start)}px">'
            f'{gutter(clock_words(seg.start))}{mine_cell([*rows, back] if back else rows, side, optional_rows(seg.optional, plan.day, inline) + blank)}</div>')


def busy_row(seg: Segment, side: str, plan: Plan, inline: Inline) -> str:
    """꼭 계실 회의 한 덩이 — 회의마다의 눈금과 블록. 가장 짧은 회의의 이름이 읽힐 만큼 덩이를 늘인다."""
    day, span = plan.day, seg.end - seg.start
    spans = [day.span(m.slot) for m in seg.meets]
    shortest = min(b - a for a, b in spans)
    height = round(span * min(SCALE_MAX, max(1.0, MEET_LEAST_PX / shortest)))
    starts = sorted({a for a, _ in spans} - {seg.start})
    ticks = "".join(f'<span class="tick" style="--top:{(s - seg.start) / span:.2%}">{clock_words(s)}</span>' for s in starts)
    return (f'<div class="slot {BUSY}" data-s="{seg.start}" data-e="{seg.end}" style="--least:{height}px">{gutter(clock_words(seg.start), ticks)}'
            f'<div class="meets">{"".join(meet_block(m, col, cols, seg, plan, inline) for m, col, cols in columns(seg, day))}</div>{helper(side)}</div>')


def plain_row(cls: str, word: str, inner: str, least: int = 0) -> str:
    """시각 없는 줄 — 점심 · 차례 · 틈나면 · 하루의 끝."""
    return f'<div class="slot {cls}" style="--least:{least}px">{gutter(word)}<div class="mine">{inner}</div></div>'


# ── 하루 ───────────────────────────────────────────────────────────────────

def head_row(plan: Plan, today: bool, hands: int, alone: bool) -> str:
    """시간표의 머리 — 「나 · 비는 시간」과 「비서 · 맡기실 일」. 오늘 것이 아니면 눈금 칸에 그날을 댄다."""
    day = plan.day
    free = sum(s.end - s.start for s in plan.segments if s.kind == FREE)
    mine = "" if day.unread else NO_MEETING if plan.calm else f"비는 시간 {length_words(free)}"
    on = "" if today else f"{day.date.month}/{day.date.day}({WEEKDAYS[day.date.weekday()]})"
    side = "" if alone else f'<div class="helper"><strong>비서</strong> <span class="s">{f"맡기실 일 {hands}" if hands else "같이 하실 일만"}</span></div>'
    return f'<div class="slot cols">{gutter(on)}<div class="mine"><strong>나</strong> <span class="s">{mine}</span></div>{side}</div>'


def ask_places(plan: Plan) -> tuple[dict[int, list[Entry]], list[Entry]]:
    """때가 든 물음 → 그 시각이 든 토막의 차례마다 · 어느 토막에도 안 드는 것."""
    at: dict[int, list[Entry]] = {}
    loose = []
    for a in plan.asks:
        minute = plan.day.minute(a.slot.start)
        n = next((i for i, s in enumerate(plan.segments) if s.kind != LUNCH and s.start <= minute < s.end), None)
        (loose if n is None or plan.calm else at.setdefault(n, [])).append(a)
    return at, loose


def day_part(plan: Plan, today: bool, talks: dict[str, Task], hands: list[tuple[Task, str]], board: str, inline: Inline) -> str:
    """시간표 하나 — 머리 줄, 토막마다의 줄(회의가 없거나 일정을 못 읽었으면 차례만), 틈나면. `talks` 는 닻마다의 같이 의논할 일, `hands` 는
    맡길 일과 그 카드의 닻, `board` 는 비서 칸에 설 「바로 맡길 일」 막대다. 막대는 지금 뒤의 첫 회의 곁에 선다 — 계신 동안 되어 있을 일이다."""
    def rows(entries: list[Entry]) -> list[str]:
        return [work_row(e, plan, talks.get(e.anchor), inline) for e in entries]

    asks, loose = ask_places(plan)
    alone = not (hands or talks or plan.asks)
    back = back_rows(hands)
    loose_side = "".join(ask_box(a, inline) for a in loose)
    out = [head_row(plan, today, len(hands), alone)]
    if plan.day.unread:
        out.append(f'<p class="day-unread">{esc(UNREAD_SAID.format(why=plain(plan.day.unread)))}</p>')
    if plan.calm:
        queue = rows(plan.queue)
        opts = optional_rows([m for s in plan.segments for m in s.optional], plan.day, inline)
        blank = opts or ("" if queue or board or loose_side else f'<p class="blank">{EMPTY}</p>')
        out.append(f'<div class="slot {FREE} queue">{gutter(NOW_WORD if today and not plan.day.unread else ORDER_WORD)}'
                   f'{mine_cell([*queue, back] if back else queue, board + loose_side, blank)}</div>')
        if queue and not plan.day.unread:
            out.append(plain_row("rest", AFTER_WORD, f'<p class="blank">{EMPTY}</p>'))
    else:
        out += timed_rows(plan, rows, asks, back, board, loose_side, inline)
    if plan.later:
        out.append(plain_row(f"{FREE} later", LATER_WORD, "".join(rows(plan.later))))
    cls = "day" + (" calm" if plan.calm else "") + (" alone" if alone else "")
    return (f'<section class="{cls}" id="day" aria-label="{plan.day.date.month}월 {plan.day.date.day}일 시간표" data-date="{plan.day.date.isoformat()}">'
            f'{"".join(out)}</section>')


def timed_rows(plan: Plan, rows: Callable[[list[Entry]], list[str]], asks: dict[int, list[Entry]], back: str, board: str,
               loose_side: str, inline: Inline) -> list[str]:
    """시각이 든 하루의 줄 — 토막마다 하나와 하루의 끝. 맡긴 일이 돌아올 자리는 첫 회의 뒤의 비는 시간이다(없으면 첫 비는 시간)."""
    segs = plan.segments
    first_busy = next(i for i, s in enumerate(segs) if s.kind == BUSY)
    frees = [i for i, s in enumerate(segs) if s.kind == FREE]
    back_at = next((i for i in frees if i > first_busy), frees[0] if frees else None)
    out = []
    for i, seg in enumerate(segs):
        near = "".join(ask_box(a, inline) for a in asks.get(i, []))
        if seg.kind == BUSY:
            ready = f'<p class="ready" data-out="{spoken(seg.end)}" data-until="{seg.start}" hidden></p>' if board else ""
            out.append(busy_row(seg, (board + ready + loose_side if i == first_busy else "") + near, plan, inline))
        elif seg.kind == FREE:
            out.append(free_row(seg, rows(seg.works), back if i == back_at else "", near, plan, inline))
        else:
            out.append(plain_row(LUNCH, clock_words(seg.start), '<p class="blank">점심</p>', LUNCH_PX))
    out.append(plain_row("end", clock_words(max(plan.day.hours[1], segs[-1].end)), "", END_PX))
    return out


def talk_of(tasks: list[Task]) -> Task | None:
    """카드의 맡길 일 가운데 처음 선 「대화로 할 일」 — 없으면 None."""
    return next((t for t in tasks if t.row.via == VIA_TALK), None)
