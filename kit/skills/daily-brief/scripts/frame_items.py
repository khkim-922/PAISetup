"""일마다 목록의 두 줄과 내용 칸에 설 말을 정한다 — 기한과 「언제부터 기다림」, 지남 · 급함, 「정하실 것」 표, 기다리시는 분, 지금까지의 걸음, 확인하실 것, 그리고 안 적힌 자리의 말(「정해진 기한 없음」)이고 화면에 그리기는 `render_frame`
이 한다. 파일 · 망에 닿지 않는다."""

from __future__ import annotations

import datetime as dt
import re
from dataclasses import dataclass, field
from html import escape as esc

from areas import FIELD as AREA_FIELD
from brief_cards import WAIT_ME, WAIT_THEM, WORK_FIELD, card_head, item_key
from brief_inline import OVER, OVERDUE, approvals_in, mails_in, readable
from brief_put import PUT_STAMP
from brief_sections import CLOSED_SECTION, NOTICE_HEAD, OLD_NEWS, PASSED, WARY, names_section
from brief_sheet import Sheet
from brief_tasks import Task
from clock import day_words
from day_plan import ASK, MEET, OPTIONAL, Day, Slot, last_day, whole_days
from frame_card import ASK_ROW, CUT, MEETS, NEWS, NO_ANSWER, TABS, TODO, WAITS, Card, section_name, unsourced
from frame_made import acts_part, made_part, own_key, reopen_part, sources_of
from frame_people import Tie, named_people, ties_of
from job_words import AHEAD_STEP, ALL_DAY, DUE_DOT, TODAY, YOUR_TURN, Job, hour_words, start_words, steps_of, until_words
from render_ink import Ink

NO_DUE = {TODO: "정해진 기한 없음", WAITS: "언제부터인지 안 적혔습니다", MEETS: "때를 못 읽었습니다", NEWS: "정해진 날 없음"}
NOW_WORDS = {TODO: YOUR_TURN, WAITS: "답을 기다리는 중", MEETS: "예정된 회의", NEWS: "알려 드립니다"}
WHO_HEAD, NOBODY = {WAIT_ME: "나를 기다리시는 분", WAIT_THEM: "답 주실 분"}, {TODO: "없음", WAITS: "안 적혔습니다"}
WHO_FIELD = {TODO: WAIT_ME, WAITS: WAIT_THEM}
SINCE, SINCE_TAIL, WAIT_TAIL, WAIT_STEP = re.compile(r"(\d{1,2}/\d{1,2})부터"), "{since}부터", "{since}부터 기다림", "기다리기 시작"
TABLE_KEPT, OWN_JOB = "표 만들어 둠", "직접 하실 일"
CLOSED_LINE, CLOSED_SUB = "끝난 것으로 봤습니다", "아니면 다시 여실 수 있습니다"
ASKED_ON = re.compile(r"(\d{1,2}/\d{1,2})(?:에|에는)?\s[^.]{0,14}?(?:올리|올린|청하|요청|보내|보낸|여쭈|여쭌|부탁|상신)")   # 글로만 적은 청한 날 — 「12/22 올리신 품의」
HEAD_DAY, FIRST_SAID = re.compile(r"^(\d{1,2})/(\d{1,2})(?!\d)[^·]{0,12}?(부터)?$"), "원래 {rest}"     # 머리에 적은 기한이나 시작의 날 · 당긴 기한 곁에 서는 말
SOON = re.compile(r"(?P<day>오늘|내일)[^.,·]{0,14}?(?:까지|전|안|마감)")   # 날을 글로만 적은 기한 — 「내일 오전 발주 전」
NO_CHECK, NO_MORE = "없음", "이 일에 더 적힌 것이 없습니다."
PILL_MAX = 10                                     # 목록의 기한 칸에 서는 표지의 길이
WIDE_TRAIL = 6                                    # 「지금까지」의 걸음이 한 줄에 나란히 서는 가장 많은 수 — 넘으면 위에서 아래로 선다
PERSON_NOTE = re.compile(r"\s*\([^()]*\)")         # 사람 이름 뒤의 덧말 — 목록에는 이름만 선다


@dataclass(frozen=True)
class Appt:
    """넣으실 일정 하나 — 시작 · 끝 · 이름 · 넣은 기록의 열쇠(아직 누르실 수 없으면 빈 글)."""
    start: dt.datetime
    end: dt.datetime
    words: str
    key: str = ""


@dataclass
class Place:
    """틀 안의 한 자리 — 목록의 한 줄(이름 · 기한 · 덧말)과 내용 칸 한 장. 글은 다 HTML 이다. `count` 가 거짓이면 셈에 안 든다."""
    id: str
    tab: str
    group: str
    name: str
    title: str
    due: str = ""
    hot: bool = False
    sub: str = ""
    decide: bool = False                           # 머리를 쓰셔야 넘어가는 일인가 — 둘째 줄의 맨 앞에 표가 선다
    line: str = ""
    who: str = ""
    steps: list[tuple[str, str, str, str]] = field(default_factory=list)   # (때, 있은 일, 덧말, 꼴 — "" · "now" · "next")
    made: str = ""
    checks: str = NO_CHECK
    acts: str = ""
    count: bool = True
    late: bool = False                             # 보고를 지은 때에 기한이 지났나
    day: dt.date | None = None
    span: tuple[dt.datetime, dt.datetime] | None = None
    optional: bool = False                         # 안 가셔도 되는 회의인가
    puts: tuple[Appt, ...] = ()                    # 넣으실 일정들 — 머리의 다섯 날이 아직 일정에 없다고 세우고, 넣으시면 「회의」에도 선다
    appt: str = ""                                 # 비서가 넣어 둔 약속의 장이면 그 열쇠 — 빼시면 목록과 다섯 날에서 함께 사라진다
    deadline: dt.date | None = None                # 기한의 날 — 머리의 다섯 날에 선다
    due_at: dt.datetime | None = None              # 기한의 때 — 그 시각에 시작하는 약속의 장이 이 일을 댄다
    ties: tuple[Tie, ...] = ()                     # 이 일에 걸린 분들 — 목록을 사람 · 조직으로 묶을 때 쓴다
    area: str = ""                                 # 업무의 갈래 — 어디에도 안 들면 빈 글
    due_day: dt.date | None = None                 # 급한 차례를 세우는 날 — 걸린 날, 날을 글로만 적었으면 그 날
    near: bool = False                             # 오늘이나 내일까지인가 — 목록의 기한이 도드라진다
    card: Card | None = None                       # 이 자리가 나온 줄 — 다섯 날에서 새로 지은 장이면 없다
    gone: bool = False                             # 지난 보고 뒤 끝난 일인가 — 줄이 그인 채 목록 끝에 선다


# ── 이름 · 때의 말 ──────────────────────────────────────────────────────────

def plain_group(c: Card) -> str:
    """적힌 묶음 — 작은 절의 이름, 없으면 절의 이름."""
    name = section_name(c.sub) or section_name(c.section)
    return NEWS if name.startswith(OLD_NEWS) or name == NOTICE_HEAD else name


def whole_span(start: dt.datetime, end: dt.datetime) -> str:
    """여러 날을 통째로 차지하는 때 — 「12/30–1/8 종일」. 그 밖의 때면 빈 글."""
    last = last_day(end)
    return f"{day_words(start)}–{day_words(last)} {ALL_DAY}" if whole_days(start, end) and last > start.date() else ""


def due_text(at: dt.datetime, day: Day) -> str:
    """목록의 기한 칸 — 「12/28까지」, 오늘이면 「17:00까지」."""
    return f"{at:%H:%M}까지" if day.today and at.date() == day.date else f"{day_words(at)}까지"


def stamps(start: str, end: str) -> tuple[dt.datetime, dt.datetime] | None:
    """맡길 일에 적힌 시작 · 끝을 때로 — 그 꼴이 아니면 None."""
    if not (PUT_STAMP.match(start) and PUT_STAMP.match(end)):
        return None
    return dt.datetime.strptime(start, "%Y-%m-%d %H:%M"), dt.datetime.strptime(end, "%Y-%m-%d %H:%M")


def span_of(tasks: list[Task], slot: Slot | None) -> tuple[dt.datetime, dt.datetime] | None:
    """이 일이 차지하는 때 — 회의의 때, 아니면 때가 든 첫 맡길 일의 때."""
    if slot and slot.kind == MEET:
        return slot.start, slot.end
    return next(filter(None, (stamps(t.start, t.end) for t in tasks)), None)


@dataclass(frozen=True)
class When:
    """줄 하나의 때 — 기한(정해졌을 때) · 걸린 날 · 차지하는 때 · 보고를 지은 날까지거나 지났나 · 지났나."""
    deadline: dt.datetime | None = None
    day: dt.date | None = None
    span: tuple[dt.datetime, dt.datetime] | None = None
    hot: bool = False
    late: bool = False


def when_of(c: Card, now: dt.datetime) -> When:
    """줄의 때를 적힌 칸에서 고른다 — 기한, 없으면 맡길 일 · 회의의 때, 없으면 「앞으로:」의 날(소식은 마지막 · 나머지는 첫 날), 없으면 물음의 때.
    소식은 앞날이 없으면 「경위:」의 마지막 날이다. 기한을 안 적은 일은 붉은 표지가 지났다고 말할 때만 지난 것이다."""
    tab, slot = c.tab, c.slot
    due, span = slot.due if slot else None, span_of(c.runs, slot)
    ahead = [s.at for s in c.sheet.ahead if s.at]
    past = [s.at for s in c.sheet.past if s.at] if tab == NEWS else []
    asked = slot.start if slot and slot.kind == ASK else None
    at = due or (span and span[0]) or (ahead and (ahead[-1] if tab == NEWS else ahead[0])) or asked or (past and past[-1]) or None
    red = OVER.search(c.item.text)
    late = tab == TODO and (due < now if due else bool(red and OVERDUE in red[1]))
    return When(due, at.date() if at else None, span, late or bool(due and due.date() == now.date()), late)


def since_of(c: Card) -> str:
    """언제부터 기다리시나 — 답 주실 분 곁의 「12/21부터」, 안 적혔으면 경위의 마지막 날, 그것도 없으면 글에 적힌 청한 날. 어디에도 없거나 기다리는 답이 아니면 빈 글."""
    if c.tab != WAITS:
        return ""
    found = next((m for k, v in c.facts if k == WAIT_THEM for m in [SINCE.search(v)] if m), None)
    last = max((x.at for x in c.sheet.past if x.at), default=None)
    asked = found or (None if last else ASKED_ON.search(readable(c.words())))
    return asked.group(1) if asked else f"{last.month}/{last.day}" if last else ""


def column_words(c: Card, when: When, since: str, day: Day) -> str:
    """목록의 기한 칸에 서는 말 — 짧은 표지, 기한, 걸린 날의 차례로."""
    if c.tab == WAITS:
        return SINCE_TAIL.format(since=since) if since else ""
    if c.tab == MEETS:
        return start_words(*when.span) if when.span else ""
    if c.pill and len(c.pill) <= PILL_MAX:
        return c.pill
    if when.deadline:
        return due_text(when.deadline, day)
    return "" if when.day is None else TODAY if day.today and when.day == day.date else day_words(when.day)


def line_words(c: Card, when: When, since: str, day: Day) -> str:
    """이름 곁의 때 — 머리 뒤에 적은 글, 없으면 기한 · 물음의 때 · 표지, 그것도 없으면 정해진 것이 없다는 말. 머리에 적은 날이 기한과 다르면(휴가라 당긴 기한) 기한을 먼저 대고 적은 날은 원래의
    것으로 곁에 둔다."""
    tab, rest, pill = c.tab, c.line, "" if OVER.search(c.item.text) else c.pill
    if tab == WAITS and since:
        return WAIT_TAIL.format(since=since)
    written = HEAD_DAY.search(readable(rest)) if tab == TODO and when.deadline else None
    if written and (int(written[1]), int(written[2])) != (when.deadline.month, when.deadline.day):
        return f"{until_words(day, when.deadline, '까지')} · {rest if written[3] else FIRST_SAID.format(rest=rest)}"
    if rest or pill:
        return rest or pill
    if when.deadline:
        return until_words(day, when.deadline, "까지")
    if tab == MEETS and when.span:
        return whole_span(*when.span) or hour_words(*when.span)
    return until_words(day, c.slot.start, " 전") if c.slot and c.slot.kind == ASK else NO_DUE[tab]


# ── 지금까지 · 덧말 · 확인하실 것 ────────────────────────────────────────────

def next_steps(when: When, tasks: list[Task], name: str, now: dt.datetime) -> list[tuple[str, str, str, str]]:
    """「앞으로:」를 안 적은 줄의 다음 걸음 — 정해 둔 때와 기한에서."""
    out = []
    if when.span and when.span[0].date() >= now.date():
        title = next((t.title or (t.put.title if t.put else "") for t in tasks if t.start), "") or name
        out.append((day_words(when.span[0]), f"{start_words(*when.span)} {esc(title)}", "", "next"))
    elif when.deadline and when.deadline >= now:
        out.append((day_words(when.deadline), f"{when.deadline:%H:%M} {DUE_DOT}", "", "next"))
    return out


def trail_of(c: Card, when: When, since: str, day: Day, made: dt.datetime, ink: Ink) -> list[tuple[str, str, str, str]]:
    """지금까지의 걸음 — 적힌 경위, 안 적힌 데는 기다리신 날 · 지금의 형편 · 정해 둔 때로 채운다. 지어내는 걸음은 없다."""
    s, tab = c.sheet, c.tab
    told = [(x, look) for x, look in steps_of(Job(c.item.text, c.slot, s, c.tasks), day) if x in s.past or look == AHEAD_STEP]
    row = lambda x, look: (x.written if x.at is None else TODAY if day.today and x.at.date() == day.date else day_words(x.at),  # noqa: E731
                        (f"{x.at:%H:%M} " if x.timed else "") + ink.inline(unsourced(x.event)), ink.inline(unsourced(x.detail)), look)
    past = [row(x, "") for x, look in told if not look]
    ahead = [row(x, "next") for x, look in told if look]
    if not past and tab == WAITS and since:
        past = [(since, WAIT_STEP, "", "")]
    now = ("지금", ink.inline(unsourced(s.now.event)) if s.now else NOW_WORDS[tab], ink.inline(unsourced(s.now.detail)) if s.now else "", "now")
    if tab == NEWS and not s.now:
        return [*past, *ahead]
    return [*past, now, *(ahead if s.ahead else next_steps(when, c.tasks, readable(c.name), made))]


def after_name(words: str, name: str) -> str:
    """목록의 둘째 줄에 설 글 — 머리 없이 적힌 줄은 글이 이름으로 시작하니 그 몫을 뗀다."""
    return words.removeprefix(name.removesuffix(CUT)).strip(" ,·—–-.")


def must_decide(c: Card, approval: bool) -> bool:
    """머리를 쓰셔야 넘어가는 일인가 — 물음 · 결재 문서 · 비서가 말을 못 골라 비워 둔 글. 비서가 골라 둔 글은 그대로 누르시면 되고, 남의 답을 기다리는 일은 그분 차례다."""
    if WAIT_THEM in c.names() and WAIT_ME not in c.names():
        return False
    return c.sheet.ask is not None or approval or any(t.letter and any(not x.guess for x in t.letter.choices) for t in c.runs)


def sub_words(c: Card, name: str, who: str, approval: bool, ink: Ink) -> str:
    """목록의 둘째 줄 — 무엇을 해 두었나, 없으면 지금의 형편. 결재는 곁들인 표보다 결재가 어디 있나가 먼저다."""
    now = ink.inline(unsourced(c.sheet.now.event), links=False) if c.sheet.now else ""
    if c.tab == WAITS:
        return who or now
    if c.tab == MEETS:
        return ink.inline(c.rest.partition(" · ")[2], links=False) or now
    if c.tab == NEWS:
        return now or after_name(ink.inline(c.rest, links=False), name)
    kept = esc(", ".join(dict.fromkeys(t.row.kept for t in c.runs if t.row.kept)))
    return kept or (TABLE_KEPT if c.sheet.tables and not (approval and now) else now)


def checks_of(c: Card, ink: Ink) -> str:
    """확인하실 것 — 적힌 줄들을 이어 한 글로. 답이 없으시면 어떻게 하나도 여기 선다. 없으면 빈 글."""
    rows = [f"{name} — {words}" if name else words for name, words in c.sheet.checks]
    rows += [f"{NO_ANSWER} {v}" for k, v in c.facts if k == NO_ANSWER]
    return " ".join(x if x.rstrip().endswith((".", "?", "!")) else x + "." for x in map(ink.inline, map(unsourced, rows)))


# ── 줄 하나 → 자리 하나 ─────────────────────────────────────────────────────

def badge_of(c: Card, line: str, ink: Ink) -> str:
    """이름 곁의 때 뒤에 설 표지 — 그 글(`line`)이 벌써 말하면 빈 글이다. 붉지 않은 표지는 목록의 기한 칸에 섰어도 빈 글이다."""
    red = OVER.search(c.item.text)
    if red:
        return "" if red.group(1).strip() in line else " " + ink.inline(red.group(0))
    listed = c.tab == TODO and len(c.pill) <= PILL_MAX
    return "" if not c.pill or listed or c.pill in line else " " + ink.inline(f"{{{c.pill}}}")


def cells_in(sheet: Sheet) -> list[str]:
    """만들어 둔 표들의 칸 — 숫자의 근거로 칸에 단 링크도 「원래 메일과 첨부」에 선다."""
    return [cell for t in sheet.tables for row in t.rows for cell in row]


def soon_of(words: str, now: dt.datetime) -> dt.date | None:
    """날을 글로만 적은 기한의 날 — 「내일 오전 발주 전」. 아니면 None."""
    m = SOON.search(words)
    return now.date() + dt.timedelta(days=m["day"] == "내일") if m else None


def approval_of(c: Card) -> str:
    """하실 일의 굵은 이름이 가리키는 결재 문서 — 단추가 그 문서를 연다. 없으면 빈 글."""
    title = card_head(c.item.text)[0]
    return next(iter(approvals_in(title)), "") if c.tab == TODO and title != c.item.text else ""


def who_words(c: Card, ink: Ink) -> str:
    """이름 밑의 걸린 분들 — 기다리시는 분과 답 주실 분. 안 적힌 하실 일과 기다리는 답은 안 적혔다고 선다."""
    people = [f"{WHO_HEAD[k]} {ink.inline(v)}" for k, v in c.facts if k in WHO_HEAD]
    return " · ".join(people) or (f"{WHO_HEAD[WHO_FIELD[c.tab]]} {NOBODY[c.tab]}" if c.tab in NOBODY else "")


def acts_of(c: Card, main: str, ink: Ink) -> str:
    """단추 줄 — 회의와, 어느 일인지 안 적은 물음은 표시의 열쇠를 안 쓴다(근거로 단 메일의 일이 닫힌다). 조심하실 메일은 근거를 안 단다. 끝난 일과 훑고 넘긴 것은 다시 여는 단추뿐이다."""
    src = [] if names_section(c.sub, WARY) else sources_of((*c.texts(), *cells_in(c.sheet)), ink, "" if c.runs or c.talks or c.asked() else main)
    if names_section(c.section, CLOSED_SECTION):
        return reopen_part(c.item, own_key(c.item, ink), src)
    if names_section(c.sub, PASSED):
        return reopen_part(c.item, None, src)
    marked = c.tab != MEETS and not (c.kind == ASK_ROW and WORK_FIELD not in c.names())
    return acts_part(c, own_key(c.item, ink) if marked else None, main, src, ink)


def place_of(c: Card, day: Day, made_at: dt.datetime, ink: Ink) -> Place:
    """줄 하나 → 틀 안의 자리. 어디에 무엇이 서나는 적힌 칸의 이름이 정하고, 안 적힌 자리는 안 적혔다고 선다."""
    todo, over = c.tab == TODO, bool(OVER.search(c.item.text))
    gone, main = names_section(c.section, CLOSED_SECTION), approval_of(c)
    when, since, title = when_of(c, made_at), since_of(c), ink.inline(c.name, links=False)
    said = line_words(c, when, since, day)
    optional = c.tab == MEETS and c.slot is not None and c.slot.optional
    due_day = when.day or (soon_of(f"{c.pill} · {readable(c.line)}", made_at) if todo else None)
    decide = todo and not gone and must_decide(c, bool(main))
    first = next((PERSON_NOTE.sub("", readable(v)) for k, v in c.facts if k in WHO_HEAD), "")
    mails = [x for x in [item_key(c.item), *mails_in(c.words())] if x]
    return Place(
        id=c.id, card=c, tab=c.tab, group=plain_group(c), name=readable(c.name), title=title, due=column_words(c, when, since, day), hot=when.hot or over,
        sub=CLOSED_SUB if gone else sub_words(c, title, first, bool(main), ink) or (OWN_JOB if todo and not decide else ""), decide=decide,
        line=CLOSED_LINE if gone else ink.inline(said) + (f" · {OPTIONAL}" if optional else "") + badge_of(c, said, ink),
        who="" if gone else who_words(c, ink), steps=[] if gone else trail_of(c, when, since, day, made_at, ink),
        made=made_part(c, ink) or f'<p class="say">{NO_MORE}</p>', checks=checks_of(c, ink) or NO_CHECK, acts=acts_of(c, main, ink),
        count=not (gone or names_section(c.sub, PASSED)), gone=gone, late=when.late, day=when.day, span=when.span, optional=optional,
        puts=tuple(Appt(*at, t.put.title, t.put.key) for t in c.runs if t.put is not None for at in [stamps(t.put.start, t.put.end)] if at),
        deadline=when.deadline.date() if when.deadline else None, due_at=when.deadline, ties=ties_of(c, ink), area=ink.areas.of(mails, dict(c.facts).get(AREA_FIELD, "")),
        due_day=due_day, near=todo and due_day is not None and due_day <= max(made_at.date() + dt.timedelta(days=1), day.date))


# ── 보고 글 전체 ────────────────────────────────────────────────────────────

def places_of(cards: list[Card], day: Day, now: dt.datetime, ink: Ink) -> list[Place]:
    """줄마다의 자리 — 탭의 차례로, 탭 안에서는 적힌 차례로. 같은 메일을 든 줄이 여럿이면 하실 일의 줄이 표시의 단추를 갖는다. `ink` 의 셈(사람 · 단추의 열쇠)을 채운다."""
    ink.named = named_people(cards, ink)
    return [place_of(c, day, now, ink) for tab in TABS for c in cards if c.tab == tab]
