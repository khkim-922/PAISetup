"""이메일 보고 본문에 무엇을 어떤 차례로 싣나를 정한다 — 기한이 지난 것 · 오늘 하루 · 「답장 N통을 미리 준비해 두었습니다」 · 고르신 차례의 표 · 조심하실 메일과 답을 기다리는 일 · 끝의 안내 글이고, 일의 수를 끊지 않고 다 실으며, 메일 목록에 보이는 미리보기 한 줄도 짓는다.
보내거나 잡는 단추처럼 보이는 것은 안 세운다. 무엇을 싣고 무엇을 안 싣나의 까닭은 `references/DESIGN-mail.md` 가 든다. 파일 · 망에 닿지 않는다."""

from __future__ import annotations

import html

from brief_inline import readable
from brief_kept import kept_of
from brief_sections import WARY
from brief_text import Block
from choices import DAY, WAYS
from day_names import date_line
from frame_card import MEETS, WAITS, unsourced
from frame_groups import AREA_ROWS, by_kind
from frame_records import notices, quote_rows
from job_words import short_day
from mail_days import days_part, today_part
from mail_items import UNTIL, mail_name, say_words
from mail_look import bullet, bullets, callout, fold, hot, pair_row, row, rows_table, soft, text
from mail_read import Morning
from mail_ways import NAME_CELL, bunches, group_rows
from render_base import MENU_TITLE
from task_kinds import CAL, MAIL, PASS, REPLY, ROOM, TEAMS

KEPT_HEAD, NEXT_HEAD, WAY_HEAD = "여쭙지 않고 일정에 넣어 둔 것", "다음 날들", "하실 일 — {way}"   # 접기를 모르는 메일 프로그램에서는 펴진 표의 머리가 된다 — 「보기」 · 「펼치기」로 적지 않는다
WAIT_HEAD, UNTIMED_HEAD = "답을 기다리는&nbsp;일", "때가 안 적힌&nbsp;회의"
JOBS_TAIL = "하실 일 {n}건"
READY = ((REPLY, "답장 {n}통"), (MAIL, "새 메일 {n}통"), (PASS, "전달할 메일 {n}통"), (ROOM, "회의실 {n}곳"), (TEAMS, "Teams 회의 {n}건"), (CAL, "내 일정 {n}건"))
READY_LINE = "{made}을 미리 준비해 두었습니다. 아직 보내거나 잡지 않았습니다 — 보시고 누르시는 자리는 PC 의 보고 창입니다."
KEPT_UNDO = "빼시려면 PC 의 보고 창에서 빼실 수 있습니다."
SHORT_READY, SHORT_DECIDE = "답장 {n}통 준비됨", "정하실 것 {n}건"
OPENS = "이름을 누르시면 그 메일이 열립니다. "
IN_FILE, IN_WINDOW = "일마다의 내용과 써 둔 답장은 붙여 드린 「{file}」에 있습니다.", "일마다의 내용과 써 둔 답장은 PC 의 보고 창에 있습니다."
FOOT = f"「이메일 보고」를 켜 두셔서 보내 드렸습니다 — 이 메일은 본인에게만 갑니다. 그만 받으시려면 PC 의 보고 창 오른쪽 위 「{MENU_TITLE}」에서 끄시거나, 대화에서 「보고 메일 그만 보내」 하세요."


def head_part(m: Morning) -> str:
    """머리의 면 — 날의 한 줄 · 오늘의 한마디 · 그 뒤의 글."""
    return row(text("date", html.escape(date_line(m.day, m.now))) + text("big", m.ink.inline(m.big), 6) + text("lead", m.ink.inline(m.lead), 8))


# ── 준비해 둔 것 ─────────────────────────────────────────────────────────────

def ready_counts(m: Morning) -> dict[str, int]:
    """준비해 둔 것의 수 — 종류의 이름마다. 글을 드는 종류는 글이 선 것만 센다."""
    runs = [t for p in m.places for t in p.card.runs]
    return {k.name: sum(t.row is k and (not k.letter or t.letter is not None) for t in runs) for k, _ in READY}


def ready_line(m: Morning) -> str:
    """미리 준비해 둔 것의 한 줄 — 아직 아무 데도 안 나갔다는 말까지. 없으면 빈 글."""
    counts = ready_counts(m)
    made = ", ".join(words.format(n=counts[k.name]) for k, words in READY if counts[k.name])
    return READY_LINE.format(made=made) if made else ""


def kept_part(m: Morning) -> str:
    """비서가 여쭙지 않고 해 둔 것 — 무엇을 왜 넣었나. 없으면 빈 글."""
    kept = kept_of(m.rep)
    rows = "".join(text("line", f"<b>{m.ink.inline(k.name)}</b> {m.ink.inline(k.words)}", 3) for k in kept)
    return text("small-part", KEPT_HEAD) + rows + text("note", KEPT_UNDO, 3) if kept else ""


# ── 차례의 표 ───────────────────────────────────────────────────────────────

def late_part(m: Morning) -> str:
    """기한이 지난 것 — 어느 차례로 고르셨든 맨 앞이다."""
    return rows_table(group_rows([b for b in bunches(m, DAY) if b.late], DAY, m))


def way_table(m: Morning, way: str) -> tuple[str, str]:
    """그 차례의 (머리, 표) — 날짜별은 다음 날들이다. 그 법으로 가를 것이 없으면 표가 빈 글이다."""
    return (NEXT_HEAD, days_part(m)) if way == DAY else (WAY_HEAD.format(way=WAYS[way]), rows_table(group_rows(bunches(m, way), way, m)))


def ways_part(m: Morning, way: str) -> str:
    """고르신 차례의 표가 펴져 서고 나머지 둘은 접힌다. 가를 것이 없으면 날짜별이고, 일이 몇 안 되는 날(`AREA_ROWS` 밑)에는 업무와 사람의 표를 안 접어 둔다."""
    tables = {w: way_table(m, w) for w in WAYS}
    first = way if tables[way][1] else DAY
    head, table = tables[first]
    folded = [fold(*tables[w]) for w in WAYS if w != first and (w == DAY or len(m.todo()) >= AREA_ROWS)]
    return row(text("small-part", head) + table if table else "", 26) + row("".join(folded), 14)


# ── 알아 두실 몇 줄 ──────────────────────────────────────────────────────────

def block_part(b: Block, m: Morning) -> str:
    """줄에 안 딸린 덩이 하나 — 목록은 점으로, 주의로 적은 글은 조심하실 것의 면에."""
    said = lambda x: m.ink.inline(unsourced(x))  # noqa: E731
    if b.kind == "list":
        return bullets([said(" · ".join([it.text, *it.subs])) for it in b.lines])
    if b.kind == "quote":
        return callout("".join(bullet(said(x), 3 if n else 0) if listed else text("line", said(x), 3 if n else 0) for n, (listed, x) in enumerate(quote_rows(b.lines))))
    return text("line", said(" ".join(b.lines)))


def name_line(name: str, words: str) -> str:
    """이름과 따라붙는 말 한 줄."""
    return text("day-line", " ".join(filter(None, [name, soft(words) if words else ""])))


def beside_part(m: Morning) -> str:
    """표에 안 선 것들을 한 줄씩 — 이름이 정해지지 않은 절의 줄, 때를 못 읽은 회의, 조심하실 메일(링크 없이 비서의 한 문장과), 답을 기다리는 일, 절 안의 알림."""
    other = [(html.escape(head.name), [name_line(mail_name(r.place, m), "") for r in rows]) for head, rows in by_kind(m.other())]
    untimed = [p for p in m.tab(MEETS) if p.span is None]
    rows = [*other, (UNTIMED_HEAD, [name_line(mail_name(p, m), html.escape(p.who)) for p in untimed]),
            (hot(WARY), [name_line(hot(p.title), say_words(p, m)) for p in m.wary()]),
            (WAIT_HEAD, [name_line(mail_name(p, m), html.escape(p.who)) for p in m.tab(WAITS)])]
    told = [block_part(b, m) for sec in m.rep.sections[1:] for b in notices(sec)]
    return row(rows_table("".join(pair_row(text("day", name), "".join(lines), NAME_CELL) for name, lines in rows if lines)), 14) + "".join(row(x, 14) for x in told)


# ── 메일 전체 ────────────────────────────────────────────────────────────────

def end_part(m: Morning, file: str) -> str:
    """끝 글 — 나머지가 어디 있나와, 왜 이 메일이 갔나."""
    where = IN_FILE.format(file=html.escape(file)) if file else IN_WINDOW
    return row(text("line", (OPENS if m.ink.mailbox else "") + where), 24) + row(text("note", FOOT), 12)


def body_part(m: Morning, way: str, file: str) -> str:
    """본문의 줄들. `file` 은 붙여 드리는 보고 창의 이름이다(없으면 빈 글)."""
    return "".join([row(late_part(m), 12), *(row(block_part(b, m), 14) for b in m.rest), row(today_part(m), 20), row(text("note", ready_line(m)), 10), ways_part(m, way), beside_part(m), row(kept_part(m), 22),
                    end_part(m, file)])


def preview_of(m: Morning) -> str:
    """메일 목록의 미리보기에 설 한 줄 — 하실 일 · 정하실 것 · 준비된 답장의 수와 가장 급한 때. 하실 일이 없는 날은 오늘의 한마디다."""
    jobs, counts = m.todo(), ready_counts(m)
    letters, open_jobs = counts[REPLY.name], sum(p.decide for p in jobs)
    dues = [x for p in jobs if (x := m.until(p))]
    first = f"{short_day(dues[0])}{UNTIL} {dues.count(dues[0])}건" if dues else ""
    said = [JOBS_TAIL.format(n=len(jobs)) + (f"({first})" if first else ""), SHORT_DECIDE.format(n=open_jobs) if open_jobs else "", SHORT_READY.format(n=letters) if letters else ""]
    return " · ".join(filter(None, said)) if jobs else readable(m.big)
