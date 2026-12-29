"""보고 글 전체를 한 번 읽어 큰 한마디 · 머리의 다섯 날 · 줄마다의 자리를 창과 메일이 함께 쓸 하나로 모은다 — 굵은 첫머리가 없을 때 제목으로 세울 문장, 회의를 때의 차례로 세우기, 부탁 칸에 미리 올릴 추천 하나가 여기서 정해진다. 창과 메일이 다른
기한이나 다른 묶음을 말하지 않게 셈은 여기 하나다. 꾸밈은 모르고, 파일 · 망에 닿지 않는다."""

from __future__ import annotations

import datetime as dt
from dataclasses import dataclass, replace

from brief_cards import card_head
from brief_inline import bad_marks, readable
from brief_kept import kept_of
from brief_sections import is_meetings, report_items
from brief_tasks import Task, read_cards
from brief_text import Block, Report
from day_links import lead_of
from day_plan import Day, Slot, overflow, slot_of, take_day
from day_ties import Ties, tied
from frame_card import cards_of
from frame_gaps import note
from frame_items import Place, places_of
from render_ink import Ink
from task_kinds import MEETING, VIA_TALK
from week_strip import StripDay, strip_days

DAY_MISSING = "보고 글에 날이 없습니다"             # 제목 밑의 「시간표:」 줄을 못 읽었을 때의 까닭
HEADLINE_MAX = 60                                 # 굵은 첫머리가 없을 때 첫 문장을 제목으로 세우는 길이


@dataclass
class Reading:
    """읽은 보고 하나 — 보고 글 · 줄 안을 짓는 손 · 지은 때 · 보고의 날 · 줄마다의 자리 · 다섯 날에 걸린 것들과 그 다섯 날 · 큰 한마디(끝의 마침표는 뺀다)와 그 뒤의 글 · 머리의 나머지 덩이 ·
    한마디가 말하는 일의 장."""
    rep: Report
    ink: Ink
    now: dt.datetime
    day: Day
    places: list[Place]
    ties: Ties
    days: list[StripDay]
    big: str
    lead: str
    rest: list[Block]
    main: str

    def every(self) -> list[Place]:
        """모든 자리 — 줄의 것과, 어느 줄의 것도 아닌 약속과 마감까지."""
        return [*self.places, *self.ties.alone]


def texts_of(rep: Report) -> list[str]:
    """보고의 글을 다 — 문단 · 인용 · 줄과 그 점들."""
    return [x for sec in rep.sections for b in sec.blocks for one in b.lines for x in ([one.text, *one.subs] if b.kind == "list" else [one])]


def day_wanted(rep: Report, ink: Ink, now: dt.datetime) -> Day:
    """보고의 날 — 제목 밑의 날 줄을 떼어 읽는다(`rep` 를 고친다). 날을 못 읽었으면 비는 시간을 지어내지 않게 일정을 못 읽은 날로 세운다."""
    day, bad = take_day(rep)
    ink.no_day = day is None and not bad
    ink.bad_slots += bad
    day = day or Day(now.date(), unread=DAY_MISSING)
    return replace(day, today=day.date == now.date())


def pick_top(tasks: list[Task], ink: Ink) -> None:
    """부탁 칸에 미리 세울 추천을 `ink` 에 적는다 — 보고 하나에 하나, 둘 넘게 적혔으면 아무것도 안 올린다(끝 줄 앞에서 경고한다)."""
    tops = [t for t in tasks if t.row.via == VIA_TALK and t.top]
    ink.top_id, ink.tops = tops[0].id if len(tops) == 1 else None, len(tops)


def order_meetings(rep: Report, slots: dict[int, Slot]) -> None:
    """회의의 절을 때의 차례로 세우고 적힌 번호를 뗀다(`rep` 를 고친다) — 번호는 하실 것의 차례라 회의에는 뜻이 없다. 때를 못 읽은 줄은 적힌 차례로 끝에 선다."""
    for b in (b for sec in rep.sections[1:] if is_meetings(sec.title) for b in sec.blocks if b.kind == "list"):
        b.lines.sort(key=lambda it: slots[id(it)].at or dt.datetime.max if id(it) in slots else dt.datetime.max)
        for it in b.lines:
            it.num = None


def headline_of(blocks: list[Block], title: str) -> tuple[str, str, list[Block]]:
    """머리의 덩이들 → (큰 한마디, 나머지 글, 나머지 덩이). 큰 한마디는 첫 문단 맨 앞의 `**…**` 이고, 없으면 짧은 첫 문장, 그것도 없으면 보고의 제목이다."""
    para = bool(blocks) and blocks[0].kind == "para"
    first, rest = " ".join(blocks[0].lines) if para else "", blocks[1:] if para else list(blocks)
    big, lead = card_head(first)
    if lead or big != first:                        # 굵은 첫머리가 없으면 `card_head` 는 줄 전체를 머리로 준다
        return big, lead, rest
    big, end, lead = first.partition(". ")
    return (big + end.strip(), lead, rest) if big and len(readable(big)) <= HEADLINE_MAX else (title, first, rest)


def read(rep: Report, ink: Ink, now: dt.datetime) -> Reading:
    """보고 글(`rep` 를 고친다) → `Reading`. `ink` 에 모델이 고칠 것을 적는다. `now` 는 보고를 지은 때다."""
    ink.bad_refs, ink.bad_approvals = map(sum, zip((0, 0), *map(bad_marks, texts_of(rep))))
    day = day_wanted(rep, ink, now)
    rows = {id(row.item): row for row in read_cards(rep)}   # 창 곁의 손이 같은 글에서 내는 일 번호와 같게 — 한 고리
    if not ink.meetings:
        rows = {at: replace(row, tasks=[t for t in row.tasks if t.row is not MEETING]) for at, row in rows.items()}
    read_slots = [(id(it), *slot_of(it)) for it in report_items(rep)]
    slots = {at: slot for at, slot, _ in read_slots if slot}
    ink.bad_slots += [wrong for *_, wrong in read_slots if wrong]
    pick_top([t for row in rows.values() for t in row.tasks], ink)
    order_meetings(rep, slots)
    cards = cards_of(rep, rows, slots)
    for c in cards:
        note(c, ink)
    places = places_of(cards, day, now, ink)
    ties = tied(places, cards, kept_of(rep), day, now.date(), ink)
    over = overflow(day, [c.slot for c in cards if c.slot], now)
    big, lead, rest = headline_of(rep.sections[0].blocks, rep.title or "")
    return Reading(rep, ink, now, day, places, ties, strip_days(day, now.date(), ties.timed, ties.dues, over), big.removesuffix("."), lead, rest, lead_of(big, places))
