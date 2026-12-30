"""여쭌 것에 답하시거나 일의 형편을 바로잡아 주신 말씀을 업무 파일의 그 줄 바로 밑에 「→ … (말씀하심 · 날)」로 단다 — 「열린 것」 · 「일」 · 「끝난 일」 차례로 찾고, 어느 줄인지 하나로 안 서면 안 적고 고르실 줄을 대며, 누구 차례인가까지 고치지는
않는다. 받은 글을 고쳐 돌려줄 뿐 파일에는 닿지 않는다.

    - 「가」 견적은 누가 회신하나 · <메일 번호> · 답이 없으면 구매팀으로 둔다
      - → 구매팀 정 차장이 하기로 했다 (말씀하심 · 2026-12-25)

줄을 걷거나 형편을 고치지 않는다 — 그 말씀이 누구 차례를 바꾸나는 읽고 가를 일이라 다음 업무 파악의 몫이고(`lane.md` 「업무 파일」), 그때까지는 물음과 답이
한자리에 서서 읽는 쪽이 둘을 함께 본다. 같은 줄에 다시 적으면 앞의 말씀 밑에 선다 — 덧붙인
말씀인지 고치신 말씀인지는 읽는 쪽이 가르고, 어긋나면 아래가 이긴다. 빈 말씀은 다 걷는다.
"""

from __future__ import annotations

import pathlib
import re
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))   # 곁의 바탕 — `-I` 로 돌아도 싣는다
from fixed import blocks  # noqa: E402
from work_facts import DONE, OPEN, TASKS  # noqa: E402

ROW = re.compile(r"^[-*+]\s+")                 # 절 안의 한 줄의 머리 — 들여 쓴 줄은 그 줄의 것이다
MARK = "  - → {words} (말씀하심 · {day})"
MARKED = re.compile(r"^\s+- → (?P<words>.*) \(말씀하심 · \d{4}-\d{2}-\d{2}\)$")
TITLE_MOST = 90                                # 줄을 사람에게 댈 때의 길이
ROWS_MOST = 20                                 # 못 가렸을 때 댈 줄의 수


class NotOne(ValueError):
    """어느 줄인지 하나로 안 선다 — 걸린 수(`found`)와 고를 줄들(`rows`)."""

    def __init__(self, found: int, rows: list[str]):
        super().__init__(found)
        self.found, self.rows = found, rows


def entries(rows: list[str]) -> list[tuple[int, int]]:
    """절의 줄들에서 덩이마다의 자리 — (첫 줄, 끝 다음 줄). 덩이는 「- 」 줄과 그 밑에 들여 쓴 줄들이다."""
    out: list[tuple[int, int]] = []
    for i, row in enumerate(rows):
        if ROW.match(row):
            out.append((i, i + 1))
        elif out and row[:1].isspace() and row.strip() and out[-1][1] == i:
            out[-1] = (out[-1][0], i + 1)
    return out


def title(row: str) -> str:
    """덩이의 첫 줄을 사람에게 댈 길이로."""
    words = ROW.sub("", row).strip()
    return words if len(words) <= TITLE_MOST else words[:TITLE_MOST] + "…"


def plain(text: str) -> str:
    """견줄 글 — 빈칸을 하나로, 대소문자를 하나로."""
    return " ".join(text.split()).casefold()


def answered(text: str, which: str, words: str, day: str) -> tuple[str, str, str, int]:
    """`which` 가 짚는 줄에 말씀을 적은 글 — (고친 글, 그 절의 이름, 그 줄, 그대로 남은 앞의 말씀 수). 「열린 것」 · 「일」 · 「끝난 일」의 차례로 찾는다 — 답은 여쭌 줄에 서야
    같은 것을 다시 안 여쭙고, 닫힌 일을 아직이라 하신 말씀은 그 일의 줄에 서야 다시 열린다. 하나로 안 서면 `NotOne`."""
    parts = blocks(text)
    for name in (OPEN, TASKS, DONE):
        rows = next((r for n, r in parts if n == name), [])
        hits = [(s, e) for s, e in entries(rows) if plain(which) and plain(which) in plain("\n".join(r for r in rows[s:e] if not MARKED.match(r)))]
        if len(hits) > 1:
            raise NotOne(len(hits), choices(name, rows, hits))
        if hits:
            start, end = hits[0]
            kept = [r for r in rows[start:end] if not MARKED.match(r)]
            earlier = [r for r in rows[start:end] if words and (m := MARKED.match(r)) and m["words"] != words]
            head = title(rows[start])
            rows[start:end] = kept + earlier + ([MARK.format(words=words, day=day)] if words else [])
            return "\n".join(r for _, part in parts for r in part) + "\n", name, head, len(earlier)
    raise NotOne(0, [x for name in (OPEN, TASKS) for rows in [next((r for n, r in parts if n == name), [])] for x in choices(name, rows, entries(rows))])


def choices(name: str, rows: list[str], hits: list[tuple[int, int]]) -> list[str]:
    """고를 줄들 — 절의 이름과 함께."""
    return [f"- 「{name}」 {title(rows[s])}" for s, _ in hits[:ROWS_MOST]]
