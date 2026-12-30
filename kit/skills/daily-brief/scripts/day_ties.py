"""머리의 다섯 날에 설 약속 · 마감 · 기한을 한데 모으고 누르면 어느 일의 장이 열리나를 정한다 — 같은 약속은 한 번만 세우고, 때가 겹치는 약속을 가리며, 어느 일의 것도 아닌 약속과 마감에는 제 장을 지어 준다. ⚠ 이름의 글로는 잇지 않는다 — 같은
낱말의 다른 일로 간다. 파일 · 망에 닿지 않는다."""

from __future__ import annotations

import datetime as dt
from dataclasses import dataclass, field
from html import escape as esc

from brief_cards import item_key
from brief_inline import mails_in
from brief_kept import Kept, key_at
from clock import day_words
from day_names import same_name
from day_plan import Day, Event, Mark, whole_days
from frame_card import MEETS, TODO, Card
from frame_items import Place, whole_span
from frame_made import aside_part, sources_of, sources_part, undo_part
from frame_people import TOGETHER, tie_of, told_in
from job_words import hour_words, start_words
from render_ink import SHOW_IN, SHOW_OUT, Ink, appt

DUE_NAME = "{name} 기한"
DUE_TITLE = "기한 · "                             # 청받은 기한을 일정에 넣는 카드의 제목 꼴 — 스킬 폴더의 `features/promises.md`
EVENT_SAID, EVENT_NOW, EVENT_CUT = "내 일정에 든 약속입니다.", "예정된 약속", "일정에서 뺐습니다. 다시 넣지 않습니다."
ALONE = " 이 보고에 이 약속에 걸렸다고 적은 일은 없습니다."
MINE = "내 일정"
MARK_SAID, MARK_NOW = "이날이 마감입니다. 비서가 미리 만들어 둔 것은 없습니다.", "다가오는 마감"


@dataclass(frozen=True)
class Timed:
    """때가 든 것 하나 — 시작 · 끝 · 이름 · 여는 장 · 아직 일정에 없나(넣으실 일정) · 안 가셔도 되는 회의인가(막대에 안 선다) · 넣고 뺄 수 있으면 그 열쇠."""
    start: dt.datetime
    end: dt.datetime
    words: str
    job: str
    new: bool = False
    optional: bool = False
    appt: str = ""


@dataclass(frozen=True)
class Due:
    """날만 있는 것 하나 — 그날 · 이름 · 여는 장(없으면 그날의 장) · 그날의 장에 설 근거의 링크(HTML) · 넣어 둔 것이면 그 열쇠 · 「기한」을 뗀 이름(그날의 장이 쓴다) · 기한이 아니라
    알아 두실 것(「안내:」 줄)인가."""
    date: dt.date
    words: str
    job: str
    src: str = ""
    appt: str = ""
    name: str = ""
    told: bool = False


@dataclass
class Ties:
    """다섯 날에 설 것들 — 때가 든 것 · 날만 있는 것, 그리고 어느 일의 것도 아니라 새로 지은 장들."""
    timed: list[Timed] = field(default_factory=list)
    dues: list[Due] = field(default_factory=list)
    alone: list[Place] = field(default_factory=list)


def clashing(x: Timed, timed: list[Timed]) -> list[Timed]:
    """그 약속과 때가 겹치는 것들 — 하루를 통째로 드는 것과 한 일의 옛 때 · 새 때는 안 센다."""
    if whole_days(x.start, x.end):
        return []
    return [y for y in timed if y.job != x.job and not whole_days(y.start, y.end) and y.start < x.end and x.start < y.end]


def event_said(key: str, alone: bool = False) -> str:
    """일정 하나의 장에 설 글 — 비서가 넣어 둔 것(`key`)이면 빼신 뒤의 말도, 이 약속에 걸렸다고 적은 일이 없으면(`alone`) 그렇다는 말도 든다."""
    return f'<p class="say"{appt(key, SHOW_IN)}>{EVENT_SAID}{ALONE if alone else ""}</p>' + (f'<p class="say"{appt(key, SHOW_OUT)} hidden>{EVENT_CUT}</p>' if key else "")


def event_place(n: int, e: Event, key: str, ink: Ink) -> Place:
    """어느 일의 것도 아닌 일정 하나의 장 — 「회의」에 선다. 비서가 넣어 둔 것(`key`)이면 빼는 단추가 함께 든다. 장의 글은 겹침까지 본 뒤 `day_links.link_up` 이 채운다."""
    return Place(id=f"e{n}", tab=MEETS, group="", name=e.words, title=esc(e.words), due=start_words(e.start, e.end), sub=MINE, line=whole_span(e.start, e.end) or f"{day_words(e.start)} {hour_words(e.start, e.end)}",
                 steps=[("지금", EVENT_NOW, "", "now")], acts=undo_part(key) + sources_part(sources_of((e.src,), ink)), count=False, appt=key,
                 day=e.start.date(), span=(e.start, e.end), ties=tuple(tie_of(p, TOGETHER, ink) for p in told_in(e.words, ink)))


def mark_place(n: int, m: Mark, key: str, now: dt.date, ink: Ink) -> Place:
    """어느 일의 것도 아닌 마감 하나의 장 — 「하실 일」에 서고, 메일의 일이 아니라 이 창에서만 치운다. 비서가 일정에 표시해 둔 것(`key`)이면 그 표시를 빼는 단추가 함께 선다."""
    until = f"{day_words(m.date)}까지"
    return Place(id=f"m{n}", tab=TODO, group="", name=m.words, title=esc(m.words), due=until, line=until, sub=MARK_NOW,
                 steps=[("지금", MARK_NOW, "", "now")], made=f'<p class="say">{MARK_SAID}</p>', acts=aside_part() + undo_part(key) + sources_part(sources_of((m.src,), ink)), day=m.date, appt=key,
                 due_day=m.date, near=m.date <= now + dt.timedelta(days=1), area=ink.areas.of(mails_in(m.src)))


def tied(places: list[Place], cards: list[Card], kept: list[Kept], day: Day, now: dt.date, ink: Ink) -> Ties:
    """날에 걸린 것들과 저마다 여는 장. 때가 같고 이름이나 연 메일도 같은 회의와 일정은 한 번만 선다 — 때만 같으면 겹치는 약속이라 함께 선다. 기한을 알리는 일정과 「마감:」 줄은
    같은 날의 그 일의 기한과 같은 말이라 하나만 선다."""
    opened = {c.id: key.upper() for c in cards if (key := item_key(c.item))}      # 일 → 그 일을 연 메일. 근거로만 단 메일은 안 잇는다 — 딴 일의 마감이 그 장으로 열린다
    by_mail, out = {mail: job for job, mail in reversed(opened.items())}, Ties()
    job_of = lambda src: next((by_mail[ref] for ref in mails_in(src) if ref in by_mail), "")  # noqa: E731
    puts = [(p, x) for p in places for x in p.puts]
    alarms = [x for x in puts if x[1].words.startswith(DUE_TITLE)]
    meets = [Timed(*p.span, p.name, p.id, optional=p.optional) for p in places if p.span and p.tab == MEETS]
    for n, e in enumerate(day.events, 1):
        job, key = job_of(e.src), key_at(kept, e.start, e.words)
        if any((x.start, x.end) == (e.start, e.end) and (same_name(x.words, e.words) or x in meets and opened.get(x.job) in mails_in(e.src)) for x in [*meets, *out.timed]):
            continue
        out.alone += [] if job else [event_place(n, e, key, ink)]
        out.timed.append(Timed(e.start, e.end, e.words, job or f"e{n}", appt=key))
    out.timed = [*meets, *(Timed(x.start, x.end, x.words, p.id, new=True, appt=x.key) for p, x in puts if (p, x) not in alarms), *out.timed]
    for n, m in enumerate((m for m in day.marks if not m.off), 1):
        job = job_of(m.src)
        if m.told:
            out.dues.append(Due(m.date, m.words, job, "" if job else " · ".join(sources_of((m.src,), ink)), told=True))
            continue
        key = "" if job else key_at(kept, m.date, m.words)   # 카드가 드는 기한은 일정의 표시를 빼셔도 남는다
        out.alone += [] if job else [mark_place(n, m, key, now, ink)]
        out.dues.append(Due(m.date, m.words, job or f"m{n}", appt=key))
    said = {(x.date, x.job) for x in out.dues if not x.told}
    out.dues += [Due(p.deadline, DUE_NAME.format(name=p.name), p.id, name=p.name) for p in places if p.deadline and (p.deadline, p.id) not in said]
    one_job = lambda p, name, q: p.id == q.id or opened.get(p.id, p.id) == opened.get(q.id) or same_name(name, q.name)  # noqa: E731
    out.dues += [Due(x.start.date(), DUE_NAME.format(name=name), p.id, name=name) for p, x in alarms for name in [x.words.removeprefix(DUE_TITLE)]
                 if not any(q.deadline == x.start.date() and one_job(p, name, q) for q in places)]
    return out
