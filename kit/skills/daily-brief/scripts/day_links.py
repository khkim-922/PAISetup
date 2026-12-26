"""보고 글의 자리들을 서로 잇는다 — 오늘의 한마디가 말하는 일(`lead_of`), 약속마다 겹치는 약속과 걸린 일(`link_up`), 다섯 날 뒤의 마감과 그 일(`far_dues`). 적힌 때와 이름에서 셈할
뿐이다. 파일 · 망에 닿지 않는다.
"""

from __future__ import annotations

import datetime as dt
import re
from html import escape as esc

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
NO_ANSWER = re.compile(r"참석\s*(?:여부\s*)?(?:답|회신|응답)\s*(?:전|안)|미회신|미응답")   # 일정 이름에 단 표시
TOLD_CLASH = re.compile(r"그 시각에 겹치는 일정 — [^<]*?\.(?=\s|$)")
STEP_DAY = re.compile(r"(\d{1,2})/(\d{1,2})$")
WORD = re.compile(r"[0-9A-Za-z가-힣]+")
ENDINGS = 2                                       # 낱말 끝에서 떼어 볼 토씨의 길이 — 「결정을」은 「결정」이다
NAME_MIN = 5                                      # 다른 글에서 찾아 볼 만큼 긴 약속의 이름(부호 · 빈칸을 걷은 글자 수)
MEETING_WORDS = {"회의", "교육", "준비", "미팅", "보고", "점검"}   # 어느 약속에나 붙는 말 — 이 말로 끝나는 두 낱말은 이름을 가리키지 못한다


def stems(word: str) -> list[str]:
    """낱말과, 끝의 토씨를 떼어 본 낱말들 — 두 글자까지만 줄인다. 숫자가 든 낱말은 그대로다."""
    cut = 0 if any(c.isdigit() for c in word) else ENDINGS
    return [word[:len(word) - n] for n in range(cut + 1) if len(word) - n >= 2]


def lead_of(big: str, places: list[Place]) -> str:
    """오늘의 한마디(`big`)가 말하는 일의 장 — 그 낱말이 이름과 글에 가장 많이 든 「하실 일」. 여러 일에 두루 든 낱말은 가볍게 친다. 비기거나 하나도 안 들면 가장 먼저 적은 일, 하실 일이 없으면
    빈 글."""
    mine = sorted((p for p in places if p.tab == TODO and p.count and not p.gone), key=lambda p: int(p.id[1:]))
    texts = {p.id: readable(p.card.words()) for p in mine}
    score = dict.fromkeys((p.id for p in mine), 0.0)
    for word in dict.fromkeys(WORD.findall(readable(big))):
        hits = {p.id: 2 if any(s in p.name for s in stems(word)) else 1 for p in mine if any(s in p.name or s in texts[p.id] for s in stems(word))}
        for at, weight in hits.items():
            score[at] += weight / len(hits)
    return max(mine, key=lambda p: score[p.id]).id if mine else ""


def jump(at: str, words: str) -> str:
    """그 일의 장으로 가는 길."""
    return f'<button type="button" class="jump"{attr(job=at)}>{esc(words)}</button>'


def clash_part(x: Timed, others: list[Timed]) -> str:
    """겹치는 약속들 — 넣고 뺄 수 있는 것은 제 열쇠를 들어, 빼시면 이 말도 함께 걷힌다. 없으면 빈 글."""
    rows = "".join(f"<span{appt(y.appt, '' if y.new else SHOW_IN)}>{jump(y.job, y.words)}{hour_words(y.start, y.end)}"
                   f"{f'<em{appt(y.appt, SHOW_OUT)}>{NOT_IN}</em>' if y.new else ''}</span>" for y in others)
    return f'<span class="clash"{appt(x.appt, "" if x.new else SHOW_IN)}>{CLASH} {rows}</span>' if rows else ""


def called(name: str) -> re.Pattern[str] | None:
    """약속의 이름을 다른 글에서 찾아 볼 꼴 — 괄호를 걷은 이름 전체와, 이어진 두 낱말(「경영회의 사전 리뷰」를 글은 「사전 리뷰」라고 부른다). 찾아 볼 만한 말이 없으면 None."""
    words = WORD.findall(re.sub(r"\([^)]*\)", "", name))
    pairs = [(a, b) for a, b in zip(words, words[1:], strict=False) if min(len(a), len(b)) >= 2 and b not in MEETING_WORDS]
    ways = [r"\W*".join(ws) for ws in ([words] if len("".join(words)) >= NAME_MIN else []) + pairs]
    return re.compile(rf"(?<!\w)(?:{'|'.join(ways)})") if ways else None


def linked(x: Timed, places: list[Place]) -> str:
    """그 약속에 걸린 일들 — 그 이름을 적은 일, 그리고 약속과 같은 낱말이 이름에 들고 기한이 그 시작인 일. 기한만 같은 일은 딴 일이다. 없으면 빈 글."""
    mine = [p for p in places if p.tab in (TODO, WAITS) and p.id != x.job and not p.gone]
    name, words = called(x.words), [s for w in WORD.findall(x.words) if w not in MEETING_WORDS for s in stems(w)]
    near = [p for p in mine if name and p.card and name.search(readable(p.card.words())) or p.due_at == x.start and any(s in p.name for s in words)]
    before, about = [p for p in near if p.due_at == x.start], [p for p in near if p.due_at != x.start]
    return "".join(f'<p class="linked"><b>{head}</b>{"".join(jump(p.id, p.name) for p in ps)}</p>' for head, ps in ((BEFORE, before), (ABOUT, about)) if ps)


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
        notes = [clash_part(x, others), UNANSWERED if NO_ANSWER.search(f"{x.words} {p.name}") else "", HOLIDAY.format(name=esc(off)) if off and off not in x.words else ""]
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
