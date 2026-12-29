"""오른쪽 위 단추로 여는 「본 것과 못 본 것」 한 장을 그린다 — 이 보고가 어디까지 봤나의 표, 머리에 안 선 덧붙인 말과 알림, 「끝났다고 하신 것」과 「다시 열기」 단추, 언제 지은 보고인가가 선다. 파일 · 망에 닿지 않는다."""

from __future__ import annotations

import datetime as dt
import itertools
from html import escape as esc

from brief_cards import FACT
from brief_inline import readable
from brief_sections import DONE_SECTION, END_SECTIONS, NOTICE_HEAD, RECORD_SECTIONS, is_empty_done, names_section
from brief_text import BULLET, Block, Item, Report, Section
from clock import day_words
from frame_card import section_name, unsourced
from frame_made import mark_buttons, own_key, sources_of, sources_part
from render_base import side_sheet
from render_ink import Ink

SEEN_GROUP, SEEN_TITLE, MORE_TITLE = END_SECTIONS[0], "본 것과 못 본 것", "덧붙인 말"
MADE_HEAD, MADE_WORDS, NONE_WORDS = "언제 본 것인가", "{day} {at:%H:%M} 에 지은 보고입니다.", "없음"
SEEN_HEAD = ("본 데", "본 것")
NAME_MAX = 12                                     # 줄표로 가른 문단에서 앞의 글을 이름으로 읽는 가장 긴 글자 수


def words_of(items: list[Item]) -> list[str]:
    """줄들의 글 — 곁줄까지 쓴 차례로."""
    return [text for it in items for text in (it.text, *it.subs)]


def named_words(text: str, fallback: str) -> tuple[str, str]:
    """「이름: 글」 · 「이름 — 글」 → (이름, 글). 그 꼴이 아니면 이름은 `fallback` 이다."""
    m = FACT.match(text)
    if m:
        return m.group("label").strip(), m.group("value")
    head, dash, rest = text.partition(" — ")
    return (head, rest) if dash and len(readable(head)) <= NAME_MAX else (fallback, text)


def loose_words(sec: Section) -> list[str]:
    """줄에 안 딸린 글들 — 절 안의 문단. 「알려 드립니다」로 여는 문단은 뺀다(`notices`)."""
    return [" ".join(b.lines) for b in sec.blocks if b.kind == "para" and not names_section(" ".join(b.lines), NOTICE_HEAD)]


def notices(sec: Section) -> list[Block]:
    """절 안의 알림 — 주의로 적은 글과, 「알려 드립니다」로 열고 제 글이 있는 문단. 머리만 있는 문단은 아래 줄들의 머리라 뺀다."""
    told = lambda b: b.kind == "para" and names_section(" ".join(b.lines), NOTICE_HEAD) and readable(" ".join(b.lines)).strip(" :.") != NOTICE_HEAD  # noqa: E731
    return [b for b in sec.blocks if b.kind == "quote" or told(b)]


def seen_rows(rep: Report) -> tuple[str, list[tuple[str, str]]]:
    """이 보고가 본 데 → (첫 문단, (본 데, 본 것) 줄들). 다른 절에 줄 없이 적힌 글도 그 절의 이름으로 여기 든다."""
    say, rows = "", []
    for sec in rep.sections[1:]:
        name = section_name(sec.title or "")
        if not names_section(sec.title, SEEN_GROUP):
            if not names_section(sec.title, RECORD_SECTIONS):
                rows += [named_words(x, name) for x in loose_words(sec)]
            continue
        first, *more = [*loose_words(sec), ""]
        say = say or first
        rows = [named_words(it.text + "".join(f" · {s}" for s in it.subs), "") for b in sec.blocks if b.kind == "list" for it in b.lines] + rows
        rows += [("", x) for x in more if x]
    if any(is_empty_done(sec) for sec in rep.sections[1:] if names_section(sec.title, DONE_SECTION)):
        rows.append((DONE_SECTION, NONE_WORDS))
    return say, rows


def seen_table(rep: Report, ink: Ink) -> str:
    """이 보고가 본 데 — 첫 문단과, 무엇을 어디까지 봤나의 표."""
    say, rows = seen_rows(rep)
    body = "".join(f"<tr><td>{ink.inline(k)}</td><td>{ink.inline(v)}</td></tr>" for k, v in rows)
    table = f'<div class="scroll"><table class="seen"><tr>{"".join(f"<th>{x}</th>" for x in SEEN_HEAD)}</tr>{body}</table></div>' if rows else ""
    return (f'<p class="say">{ink.inline(say)}</p>' if say else "") + table


def told_part(rep: Report, ink: Ink) -> str:
    """끝났다고 하신 것 · 안 끝났다고 하신 것 — 「끝났다고 하신 것」의 줄마다 다시 여는 단추가 선다. 비었으면 안 선다."""
    out = []
    for sec in rep.sections[1:]:
        items = [it for b in sec.blocks if b.kind == "list" for it in b.lines]
        if names_section(sec.title, SEEN_GROUP) or not names_section(sec.title, RECORD_SECTIONS) or not items or is_empty_done(sec):
            continue
        done, rows = names_section(sec.title, DONE_SECTION), []
        for it in items:
            unid = own_key(it, ink) if done else None
            rows.append(f"<li><span>{ink.inline(unsourced(it.text))}</span>{mark_buttons(it, unid, done=True) if unid else ''}</li>")
        out.append(f'<h4>{esc(section_name(sec.title or ""))}</h4><ul class="told-list">{"".join(rows)}</ul>')
    return "".join(out)


def quote_rows(lines: list[str]) -> list[tuple[bool, str]]:
    """주의로 적은 글의 줄마다 (「- 」 로 연 줄인가, 그 글)."""
    return [(bool(m), m.group(1) if m else x.strip()) for x in lines if x.strip() for m in [BULLET.match(x.strip())]]


def quote_words(lines: list[str], ink: Ink) -> str:
    """주의로 적은 글 — 「- 」 줄은 목록, 나머지는 문단."""
    out = []
    for listed, group in itertools.groupby(quote_rows(lines), key=lambda x: x[0]):
        words = [ink.inline(x) for _, x in group]
        out.append(f'<ul class="points">{"".join(f"<li>{x}</li>" for x in words)}</ul>' if listed else "".join(f"<p>{x}</p>" for x in words))
    return "".join(out)


def block_words(b: Block, ink: Ink) -> str:
    """머리말의 덩이 하나 — 문단 · 목록 · 주의의 글."""
    if b.kind == "list":
        return '<ul class="points">' + "".join(f"<li>{ink.inline(' · '.join([it.text, *it.subs]))}</li>" for it in b.lines) + "</ul>"
    return quote_words(b.lines, ink) if b.kind == "quote" else f"<p>{ink.inline(' '.join(b.lines))}</p>"


def record_sheet(rep: Report, head: list[Block], now: dt.datetime, ink: Ink) -> str:
    """본 것과 못 본 것 한 장 — 무엇을 어디까지 봤나 · 제목 곁에 안 선 머리말(`head`)과 알림 · 끝났다고 하신 것 · 근거. 줄마다의 자리를 다 지은 뒤에 부른다(단추의 열쇠가 그때 찬다)."""
    more = [*head, *(b for sec in rep.sections[1:] for b in notices(sec))]
    records = [sec for sec in rep.sections[1:] if names_section(sec.title, RECORD_SECTIONS)]
    texts = [x for b in more for x in (words_of(b.lines) if b.kind == "list" else b.lines)]
    texts += [x for sec in records for b in sec.blocks for x in (words_of(b.lines) if b.kind == "list" else b.lines)]
    body = seen_table(rep, ink) + (f"<h4>{MORE_TITLE}</h4>" + "".join(block_words(b, ink) for b in more) if more else "") + told_part(rep, ink)
    return side_sheet("seen", SEEN_TITLE, "", f'<div class="made">{body}{sources_part(sources_of(texts, ink))}</div>', f'<div class="seat"><b>{MADE_HEAD}</b><p>{MADE_WORDS.format(day=day_words(now), at=now)}</p></div>')
