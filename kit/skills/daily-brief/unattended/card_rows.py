"""다 지은 보고 글에서 카드 하나를 짚어 고친다 — 점을 더하거나 줄 · 카드를 빼고 뒤의 번호를 당기며, 빈 절의 머리를 걷고, 다섯 날에 설 줄과 소식의 묶음을 제 차례에 넣는다. 글의 줄 목록만 받고 파일 · 망에 닿지 않는다. 꼴의 원본은 스킬 폴더의
`lane.md` 「보고 글의 꼴」이다."""

from __future__ import annotations

import re
from dataclasses import dataclass, replace

from brief_cards import SLOT_FIELD, fact_of
from brief_sections import CLOSED_SECTION, END_SECTIONS, HEAD_SECTIONS, NEWS_GROUPS, NEWS_SECTION, OLD_NEWS, RECORD_SECTIONS, names_section, section_span
from brief_tasks import TASK_FIELDS
from brief_text import BULLET, HEADING, LETTER, NUMBERED, SUB
from day_names import same_name
from day_plan import MARK_LINE, apart

ASK_FIELD = "여쭘"                              # 카드의 물음 칸 — 답을 고르셔야 하는 일이다
NOT_CARDS = (*RECORD_SECTIONS, CLOSED_SECTION, *HEAD_SECTIONS, NEWS_SECTION, OLD_NEWS)   # 점 줄이 카드가 아닌 절
STANDS = re.compile(r"^(?:할 일|물음)\b")        # 「시간표」 칸의 값 가운데 사람이 할 몫이 남은 것


@dataclass(frozen=True)
class Card:
    """카드 하나의 자리 — 머리 줄(`at`) · 끝 다음 줄(`end`) · 선 절의 머리."""
    at: int
    end: int
    section: str


def cards(rows: list[str]) -> list[Card]:
    """번호가 붙은 줄과, 아래에 칸을 든 점 줄(회의 · 일정에 없는 약속 · 기다리는 답)마다 카드 하나 — 다음 줄 · 다음 머리 · 들여 쓰지 않은 글 앞까지. 다음 보고의 기록인 절과 할 일이
    없는 절(소식 · 해 둔 것)은 카드가 아니다."""
    out, section, group, at = [], "", "", None
    for i, row in enumerate([*rows, "## "]):
        if not row.strip() or (row[0] in " \t" and at is not None):
            continue
        if at is not None:
            card = Card(at, i, section)
            if NUMBERED.match(rows[at]) or facts(rows, card):
                out.append(card)
            at = None
        if m := HEADING.match(row):
            section, group = (m.group(2), m.group(2) if len(m.group(1)) == 2 else group)
        elif NUMBERED.match(row) and not names_section(section, RECORD_SECTIONS):
            at = i
        elif BULLET.match(row) and not any(names_section(x, NOT_CARDS) for x in (section, group)):
            at = i
    return out


def facts(rows: list[str], card: Card) -> list[tuple[int, str, str]]:
    """카드의 「이름: 값」 낱낱 — (줄, 이름, 값)."""
    out = []
    for i in range(card.at + 1, card.end):
        sub = SUB.match(rows[i])
        if sub and not LETTER.match(rows[i]) and (fact := fact_of(sub[1].strip())):
            out.append((i, *fact))
    return out


def add_point(rows: list[str], card: Card, words: str) -> None:
    """카드의 점 하나 — 첫 칸 앞에 선다(점이 칸보다 앞에 서야 창이 끝의 칸을 칸으로 읽는다). 같은 점이 이미 있으면 안 넣는다."""
    line = f"{next((r[:len(r) - len(r.lstrip())] for r in rows[card.at + 1:card.end] if SUB.match(r)), '   ')}- {words}"
    if any(r.strip() == line.strip() for r in rows[card.at:card.end]):
        return
    at = next((i for i, *_ in facts(rows, card)), None)
    if at is None:
        at = card.end
        while at > card.at + 1 and not rows[at - 1].strip():
            at -= 1
    rows.insert(at, line)


def add_points(rows: list[str], card: Card, points: list[str]) -> None:
    """카드의 점 여럿 — 준 차례로 선다."""
    before = len(rows)
    for words in points:
        add_point(rows, replace(card, end=card.end + len(rows) - before), words)


def drop_row(rows: list[str], i: int) -> None:
    """낱낱 하나를 뺀다 — 그 아래 선 메일의 글까지."""
    end = i + 1
    while end < len(rows) and LETTER.match(rows[end]):
        end += 1
    del rows[i:end]


def stands_alone(rows: list[str], card: Card, i: int) -> bool:
    """줄 `i` 를 빼면 사람이 할 몫이 하나도 안 남나 — 다른 맡길 일도, 물음도, 하루에 앉힌 할 일도 없다."""
    return not any(j != i and (label in TASK_FIELDS or label == ASK_FIELD or (label == SLOT_FIELD and STANDS.match(value)))
                   for j, label, value in facts(rows, card))


def drop_card(rows: list[str], card: Card) -> None:
    """카드를 빼고 뒤의 번호를 하나씩 당긴다. 줄이 없어진 절은 머리도 뺀다."""
    numbered = NUMBERED.match(rows[card.at])
    n = int(numbered.group(1)) if numbered else 0
    del rows[card.at:card.end]
    for i in range(card.at, len(rows)) if numbered else ():
        m = NUMBERED.match(rows[i])
        if not m:
            continue
        if int(m.group(1)) != n + 1:
            break
        n += 1
        rows[i] = str(n - 1) + rows[i][len(m.group(1)):]
    head = card.at - 1
    while head >= 0 and not rows[head].strip():
        head -= 1
    after = next((r for r in rows[card.at:] if r.strip()), "## ")
    if head >= 0 and rows[head].startswith("## ") and after.startswith("## "):
        del rows[head:card.at]


def head_section(rows: list[str], title: str, lines: list[str]) -> None:
    """절 하나를 보고의 첫 절 앞에 세운다 — 절이 없으면 글 끝에."""
    at = next((i for i, r in enumerate(rows) if r.startswith("## ")), len(rows))
    rows[at:at] = [f"## {title}", *lines, ""]


def day_cells(row: str) -> tuple[str, str]:
    """날 줄 하나의 (머리와 첫 때, 이름) — 이름 뒤에 단 메일 링크는 뺀다."""
    cells = [c.strip() for c in apart(row)[0].split("|")]
    return cells[0], cells[-1]


def add_day(rows: list[str], line: str) -> int:
    """제목 밑의 날 줄(「일정:」 · 「마감:」) 하나를 있는 날 줄들의 끝에 더한다 — 는 줄의 수. 때와 이름이 같은 줄이 이미 있거나 날 줄이 하나도 없는 글이면 안 더한다."""
    head = next((i for i, r in enumerate(rows) if r.startswith("## ")), len(rows))
    marks = [i for i in range(head) if MARK_LINE.match(rows[i]) or rows[i].startswith(SLOT_FIELD)]
    when, name = day_cells(line)
    if not marks or any(day_cells(rows[i])[0] == when and same_name(day_cells(rows[i])[1], name) for i in marks):
        return 0
    rows.insert(marks[-1] + 1, line)
    return 1


# ── 소식의 묶음 ────────────────────────────────────────────────────────────

def news_group(rows: list[str], name: str) -> int:
    """소식의 묶음 `name` 의 머리 줄 — 없으면 묶음의 차례(`NEWS_GROUPS`)대로 세운다. 소식의 절이 없으면 기록의 절 앞에 그것부터 세운다."""
    at, _ = section_span(rows, name)
    if at is not None:
        return at
    start, end = section_span(rows, NEWS_SECTION)
    if start is None:
        start, end = section_span(rows, OLD_NEWS)
    if start is None:
        start = next((i for i, r in enumerate(rows) if (m := HEADING.match(r)) and names_section(m[2], END_SECTIONS)), len(rows))
        rows[start:start] = [f"## {NEWS_SECTION}", ""]
        end = start + 1
    after = NEWS_GROUPS[NEWS_GROUPS.index(name) + 1:]
    at = next((i for i in range(start + 1, end) if (m := HEADING.match(rows[i])) and (names_section(m[2], after) or not names_section(m[2], NEWS_GROUPS))), end)
    if name == NEWS_GROUPS[0]:
        at = start + 1
    while at > start + 1 and not rows[at - 1].strip():
        at -= 1
    rows[at:at] = [f"### {name}", *([""] if at < len(rows) and rows[at].strip() else [])]
    return at


def group_items(rows: list[str], name: str) -> list[tuple[int, int]]:
    """그 묶음의 줄마다 (첫 줄, 끝 다음 줄) — 묶음이 없으면 빈 것."""
    start, end = section_span(rows, name)
    if start is None:
        return []
    heads = [i for i in range(start + 1, end) if BULLET.match(rows[i]) or NUMBERED.match(rows[i])]
    out = []
    for i, stop in zip(heads, [*heads[1:], end]):   # noqa: B905 — 줄이 없으면 끝만 남는다
        while stop > i + 1 and not SUB.match(rows[stop - 1]):
            stop -= 1
        out.append((i, stop))
    return out


def drop_group(rows: list[str], name: str) -> None:
    """줄이 다 빠진 묶음의 머리를 걷는다."""
    start, end = section_span(rows, name)
    if start is not None:
        del rows[start:end]


def add_items(rows: list[str], name: str, items: list[list[str]]) -> None:
    """그 묶음의 끝에 줄들을 더한다."""
    if not items:
        return
    at = news_group(rows, name)
    end = (group_items(rows, name) or [(at, at + 1)])[-1][1]
    rows[end:end] = [r for item in items for r in item]
