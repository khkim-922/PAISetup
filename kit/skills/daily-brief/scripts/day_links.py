"""약속의 장에 「겹치는 약속이 있습니다」 · 「참석하실지 아직 답하지 않으셨습니다」 · 쉬는 날이라는 말과 그 약속에 걸린 일로 가는 길을 달고, 오늘의 한마디를 누르면 갈 일과 다섯 날 뒤의 마감이 설 일을 고른다. 어느 일이 어느 약속에 걸렸나는 그 일의 카드가 적은 「걸린 약속」만 따르고, 낱말로 짐작하지 않는다. 파일 · 망에 닿지 않는다."""

from __future__ import annotations

import datetime as dt
import re
from html import escape as esc

from brief_cards import APPT_FIELD
from brief_inline import readable
from clock import day_words
from day_plan import Day
from day_ties import Due, Timed, clashing, event_said
from frame_card import MEETS, TODO, WAITS
from frame_items import NO_CHECK, Place
from job_words import hour_words
from render_ink import SHOW_IN, SHOW_OUT, appt, attr

HOLIDAY = "그날은 {name}입니다."
CLASH, UNANSWERED = "겹치는 약속이 있습니다 —", "참석하실지 아직 답하지 않으셨습니다."
NOT_IN = " 아직 일정에 없음"
NONE_LEFT = f'<span class="none-left">{NO_CHECK}</span>'   # 겹치던 약속을 빼시면 그 말 대신 선다(`report.html` 의 `.clash`)
BEFORE, ABOUT = "이 약속 전까지 하실 일", "이 약속과 이어진 일"
NO_ANSWER = "참석 답 전"                           # 답하지 않으신 초대에 일정 손이 다는 표지 — 모델이 그대로 옮긴다
TOLD_CLASH = re.compile(r"그 시각에 겹치는 일정 — [^<]*?\.(?=\s|$)")
STEP_DAY = re.compile(r"(\d{1,2})/(\d{1,2})$")


def lead_of(places: list[Place]) -> str:
    """오늘의 한마디가 말하는 일의 장 — 한마디는 맨 앞 카드의 일을 쓰는 글이라, 가장 먼저 적은 「하실 일」이다. 없으면 빈 글."""
    mine = [p.id for p in places if p.tab == TODO and p.count and not p.gone]
    return min(mine, key=lambda at: int(at[1:]), default="")


def jump(at: str, words: str) -> str:
    """그 일의 장으로 가는 길."""
    return f'<button type="button" class="jump"{attr(job=at)}>{esc(words)}</button>'


def clash_part(x: Timed, others: list[Timed]) -> str:
    """겹치는 약속들 — 넣고 뺄 수 있는 것은 제 열쇠를 들어, 빼시면 이 말도 함께 걷힌다. 없으면 빈 글."""
    rows = "".join(f"<span{appt(y.appt, '' if y.new else SHOW_IN)}>{jump(y.job, y.words)}{hour_words(y.start, y.end)}"
                   f"{f'<em{appt(y.appt, SHOW_OUT)}>{NOT_IN}</em>' if y.new else ''}</span>" for y in others)
    return f'<span class="clash"{appt(x.appt, "" if x.new else SHOW_IN)}>{CLASH} {rows}</span>' if rows else ""


def flat(name: str) -> str:
    """약속의 이름을 견줄 꼴 — 빈칸과 부호를 걷는다."""
    return re.sub(r"[\W_]+", "", readable(name).replace(NO_ANSWER, "")).casefold()


def tied_to(p: Place) -> set[str]:
    """그 일의 카드가 적은 「걸린 약속」의 이름들."""
    return {flat(v) for k, v in p.card.facts if k == APPT_FIELD} if p.card else set()


def linked(x: Timed, places: list[Place]) -> str:
    """그 약속에 걸렸다고 적은 일들 — 기한이 그 시작이거나 그 앞이면 약속 전까지 하실 일이다. 없으면 빈 글."""
    near = [p for p in places if p.tab in (TODO, WAITS) and p.id != x.job and not p.gone and flat(x.words) in tied_to(p)]
    before = [p for p in near if p.due_at and p.due_at <= x.start]
    about = [p for p in near if p not in before]
    return "".join(f'<p class="linked"><b>{head}</b>{"".join(jump(p.id, p.name) for p in ps)}</p>' for head, ps in ((BEFORE, before), (ABOUT, about)) if ps)


def lost_ties(places: list[Place], timed: list[Timed]) -> list[str]:
    """「걸린 약속」에 적었는데 이 보고에 그 이름의 약속이 없는 것 — 「일 — 적은 이름」."""
    names = {flat(x.words) for x in timed}
    return [f"「{p.name}」 {v}" for p in places if p.card for k, v in p.card.facts if k == APPT_FIELD and flat(v) not in names]


def without_clash(told: str, names: list[str]) -> str:
    """적어 둔 겹침의 글 가운데 이 약속들만 댄 것을 걷는다 — 다른 것까지 댄 글은 둔다."""
    return TOLD_CLASH.sub(lambda m: "" if all(n in m.group(0) for n in names) and m.group(0).count(" · ") < len(names) else m.group(0), told)


def link_up(places: list[Place], timed: list[Timed], day: Day) -> None:
    """약속의 장마다 쉬는 날 · 겹침 · 답 안 한 참석을 「확인하실 것」에, 걸린 일로 가는 길을 만들어 둔 것 밑에 단다(`places` 를 고친다)."""
    known = {p.id: p for p in places}
    for x in timed:
        p = known.get(x.job)
        if p is None or p.tab != MEETS and not x.new:
            continue
        others, off = clashing(x, timed), day.off(x.start.date())
        notes = [clash_part(x, others), UNANSWERED if NO_ANSWER in f"{x.words} {p.name}" else "", HOLIDAY.format(name=esc(off)) if off and off not in x.words else ""]
        told = "" if p.checks == NO_CHECK else p.checks
        if notes[0]:                                   # 마무리하는 손이 적어 둔 같은 겹침의 글 — 눌러 갈 수 있는 말이 그 자리에 선다
            told = without_clash(told, [esc(y.words) for y in others])
        said = " ".join(filter(None, [*notes, told.strip()]))
        said += NONE_LEFT if notes[0] and said == notes[0] else ""
        p.checks = said or NO_CHECK
        more = linked(x, places) if p.tab == MEETS else ""
        if p.card is None:
            p.made = event_said(p.appt, alone=not (more or any(notes[:2])))
        p.made += more


def turn(words: str, since: dt.date) -> tuple[bool, int, int] | None:
    """걸음의 날 「1/20」이 `since` 부터 세어 몇째인가를 견줄 값 — 해를 넘긴 날은 뒤다. 날이 아니면 None."""
    m = STEP_DAY.match(words)
    return ((int(m[1]), int(m[2])) < (since.month, since.day), int(m[1]), int(m[2])) if m else None


def far_dues(places: list[Place], dues: list[Due], since: dt.date, last: dt.date) -> None:
    """머리의 다섯 날(`since` 부터 `last` 까지) 뒤의 「마감:」은 머리에 설 날도 제 장도 없다 — 어느 일의 것이면 그 일의 「지금까지」에 다음 걸음으로 세운다(`places` 를 고친다)."""
    known = {p.id: p for p in places if not p.gone}
    for x in dues:
        if x.date <= last or x.told or x.name or x.job not in known:   # 이름을 따로 든 것은 일의 기한이라 그 장이 벌써 댄다
            continue
        p, words = known[x.job], day_words(x.date)
        if x.date == p.deadline or any(s[0] == words for s in p.steps):
            continue
        later = (n for n, s in enumerate(p.steps) if s[3] == "next" and (turn(s[0], since) or ()) > turn(words, since))
        p.steps.insert(next(later, len(p.steps)), (words, esc(x.words), "", "next"))
