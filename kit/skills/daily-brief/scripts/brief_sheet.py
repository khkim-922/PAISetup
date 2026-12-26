"""카드 한 장에서 창이 따로 놓을 줄을 읽는다(`sheet_of`) — 비서의 한 문장(「보고:」) · 만들어 둔 표(「표:」) · 고르실 물음(「여쭘:」) · 경위의 점들
(「경위:」 · 「지금:」 · 「앞으로:」) · 넘기시기 전에 확인하실 것(「확인하실 것:」), 그리고 그 줄을 뺀 나머지 낱낱. 적힌 것을 가를 뿐 문장에서
짐작하지 않는다 — 때를 못 읽은 점은 적힌 글 그대로 서고 `bad` 에 든다. 파일 · 망에 닿지 않는다. 꼴의 원본은 스킬 폴더의 `lane.md` 「카드 한 장의 줄」이다.
"""

from __future__ import annotations

import datetime as dt
import re
from dataclasses import dataclass

from brief_cards import take_fields
from brief_put import PUT_SPLIT
from brief_text import Item
from day_plan import moment_of

SAY, TABLE, ASK, PAST, NOW, AHEAD, CHECK = "보고", "표", "여쭘", "경위", "지금", "앞으로", "확인하실 것"
NOTE = "쪽지"                                    # 이름표를 단 「확인하실 것」 — 이 이름으로 적힌 보고 글도 같은 자리에 읽는다
SHEET_FIELDS = (SAY, TABLE, ASK, PAST, NOW, AHEAD, CHECK, NOTE)   # 카드의 바닥에 안 서고 제자리에 놓이는 칸
CELL = "|"                                       # 표의 칸을 가른다
RULE = re.compile(r"^[\s|:-]+$")                 # 표의 머리 아래 긋는 줄(「|---|」) — 칸이 아니다
ENDS = "{끝}"                                      # 고를 말 끝에 달아 「고르시면 그 자리에서 끝난다」를 뜻하는 표시
OPTION_MAX = 200                                 # 고르신 말 하나의 길이 — 창의 칸과 받는 손이 같은 값으로 자른다


@dataclass(frozen=True)
class Step:
    """경위의 점 하나 — 때(못 읽었으면 None) · 시각까지 적었나 · 적힌 때 그대로 · 있은 일 · 짧은 덧말."""
    at: dt.datetime | None
    timed: bool
    written: str
    event: str
    detail: str = ""


@dataclass(frozen=True)
class Table:
    """만들어 둔 표 하나 — 설명 · 머리 줄 · 줄들(칸 수는 머리에 맞춘다 — 모자란 칸은 빈 칸이다)."""
    caption: str
    head: tuple[str, ...]
    rows: tuple[tuple[str, ...], ...]


@dataclass(frozen=True)
class Question:
    """고르실 물음 하나 — 물음과 고를 말들(없으면 직접 쓰신다). `ends` 는 그 가운데 고르시면 그 자리에서 끝나는 말이다 — 더 말할 것이 없어 대화를 안 연다."""
    text: str
    options: tuple[str, ...]
    ends: tuple[str, ...] = ()


@dataclass(frozen=True)
class Sheet:
    """카드 한 장의 줄을 자리마다 가른 것 — 한 문장 · 표 · 물음, 경위(지난 일 · 지금 · 앞으로), 확인하실 것. `bad` 는 꼴이 틀린 줄이다."""
    say: str = ""
    tables: tuple[Table, ...] = ()
    ask: Question | None = None
    past: tuple[Step, ...] = ()
    now: Step | None = None
    ahead: tuple[Step, ...] = ()
    checks: tuple[tuple[str, str], ...] = ()      # 넘기시기 전에 확인하실 것 — (이름표, 글). 이름표를 안 적었으면 빈 글
    bad: tuple[str, ...] = ()


def cells_of(value: str) -> list[str]:
    """「 | 」로 가른 칸들."""
    return [c.strip() for c in value.split(PUT_SPLIT)]


def step_of(value: str) -> Step:
    """「<때> | <일> [| <덧말>]」 → 점 하나. 때만 있고 일이 없으면 적힌 글이 일이다."""
    when, *rest = cells_of(value)
    at, timed = moment_of(when)
    if not rest:
        return Step(None, False, "", when)
    return Step(at, timed, when, rest[0], " · ".join(x for x in rest[1:] if x))


def question_of(value: str) -> Question:
    """「<물음> [| <고를 말>] …」 → 고르실 물음. 「{끝}」을 단 말은 그 자리에서 끝나는 답이다."""
    text, *options = cells_of(value)
    words = [(o.removesuffix(ENDS).strip()[:OPTION_MAX], o.endswith(ENDS)) for o in options if o.removesuffix(ENDS).strip()]
    return Question(text, tuple(w for w, _ in words), tuple(w for w, ends in words if ends))


def now_of(value: str) -> Step:
    """「<지금> [| <덧말>]」 → 때 없이 「지금」으로 서는 점."""
    event, *rest = cells_of(value)
    return Step(None, False, NOW, event, " · ".join(x for x in rest if x))


def note_of(value: str) -> tuple[str, str]:
    """「쪽지: <이름표> | <글>」 → (이름표, 글). 이름표를 안 적었으면 빈 글이다."""
    name, *rest = cells_of(value)
    return (name, " · ".join(rest)) if rest else ("", name)


ONCE = {ASK: question_of, NOW: now_of, SAY: str}   # 하나만 서는 칸과 그 값을 읽는 손가락


def row_cells(line: str) -> tuple[str, ...]:
    """표의 한 줄 → 칸들. 줄을 「|」 로 열었으면 앞뒤를 감싼 것은 칸이 아니고, 안 열었으면 끝의 「|」 뒤는 빈 칸이다."""
    line = line.strip()
    if line.startswith(CELL):
        line = line[1:].removesuffix(CELL)
    return tuple(c.strip() for c in line.split(CELL))


def table_of(caption: str, lines: list[str]) -> Table | None:
    """「표:」 칸 아래 「> 」 줄들 → 표. 머리와 줄 하나가 없으면 None."""
    rows = [row_cells(x) for x in lines if x.strip() and not RULE.match(x)]
    if len(rows) < 2 or len(rows[0]) < 2:
        return None
    wide = max(len(r) for r in rows)
    head, *body = [r + ("",) * (wide - len(r)) for r in rows]
    return Table(caption, head, tuple(body))


def split_fields(subs: list[str]) -> tuple[list[tuple[str, str, str]], list[str]]:
    """낱낱 → (제자리에 놓일 칸 (이름, 값, 낱낱 그대로), 나머지 낱낱)."""
    return take_fields(subs, SHEET_FIELDS)


def sheet_of(it: Item) -> Sheet:
    """줄 하나 → 자리마다 가른 줄(`Sheet`)."""
    return read_sheet(split_fields(it.subs)[0], it.letters)


def read_sheet(placed: list[tuple[str, str, str]], letters: dict[str, list[str]]) -> Sheet:
    """제자리에 놓일 칸들과 낱낱 아래 선 줄들 → `Sheet`. 하나만 서는 칸(보고 · 여쭘 · 지금)을 둘 적었거나 때 · 표의 꼴이 틀리면 그 줄이 `bad` 에
    든다 — 때를 못 읽은 점은 적힌 때 그대로 서고, 둘째 것과 못 읽은 표는 안 선다."""
    got: dict[str, list] = {k: [] for k in SHEET_FIELDS}
    bad: list[str] = []
    for label, value, sub in placed:
        if label in (PAST, AHEAD):
            step = step_of(value)
            bad += [] if step.at else [sub]
            got[label].append(step)
        elif label == TABLE:
            made = table_of(value, letters.get(sub, []))
            (got[TABLE] if made else bad).append(made or sub)
        elif label in (CHECK, NOTE):
            got[CHECK].append(note_of(value) if label == NOTE else ("", value))
        elif got[label]:
            bad.append(sub)
        else:
            got[label].append(ONCE[label](value))
    return Sheet(say=next(iter(got[SAY]), ""), tables=tuple(got[TABLE]), ask=next(iter(got[ASK]), None), past=tuple(got[PAST]),
                 now=next(iter(got[NOW]), None), ahead=tuple(got[AHEAD]), checks=tuple(got[CHECK]), bad=tuple(bad))


def said_lines(it: Item) -> list[str]:
    """제자리에 놓인 칸들을 뒤에서 하는 실행이 읽을 줄로 — 적힌 그대로, 표는 그 아래 줄까지."""
    return [x for _, _, sub in split_fields(it.subs)[0] for x in (sub, *it.letters.get(sub, []))]
