"""회의 하나의 말을 번호가 선 줄로 남기고 되읽는다 — 회의(일정에서) 아래에 말의 줄(전사와 채팅에서)이 때 차례로 서고, 회의록은 줄의 번호로 이것을 가리킨다. 회사에 닿지 않는다."""

from __future__ import annotations

import pathlib
from dataclasses import asdict, dataclass

import store as S

BOARD, MINUTES = "board.json", "minutes.json"
PART_S = 15 * 60                                 # 짓는 모델이 한 번에 읽는 조각의 길이(초)


@dataclass(frozen=True)
class Line:
    """말이나 채팅 하나 — 기록이 시작된 뒤로 흐른 초 · 말한 사람의 이름(모르면 빈 글) · 글 · 채팅인가."""
    at: int
    who: str
    text: str
    chat: bool = False


@dataclass(frozen=True)
class Board:
    """회의({title, start, end, organizer, people [{name, email, title}]}) 와 그 말의 줄 — 줄의 번호는 1 부터 선 차례다."""
    meeting: dict
    lines: list[Line]

    def line(self, number: int) -> Line:
        """그 번호의 줄 — 없는 번호면 `ValueError`."""
        if not 1 <= number <= len(self.lines):
            raise ValueError(f"말 {number} 번은 없다 — 1 부터 {len(self.lines)} 까지다")
        return self.lines[number - 1]

    @property
    def parts(self) -> list[range]:
        """한 번에 읽을 조각마다의 줄 번호 — `PART_S` 마다 가른다."""
        starts = [n for n, x in enumerate(self.lines, 1) if n == 1 or x.at // PART_S > self.lines[n - 2].at // PART_S]
        return [range(a, z) for a, z in zip(starts, [*starts[1:], len(self.lines) + 1], strict=True)]


def clock(at: int) -> str:
    """초 → 「00:12:31」."""
    return f"{at // 3600:02d}:{at // 60 % 60:02d}:{at % 60:02d}"


def save(folder: pathlib.Path, board: Board) -> None:
    """회의와 말을 적는다."""
    folder.mkdir(parents=True, exist_ok=True)
    S.write_json(folder / BOARD, asdict(board))


def load(folder: pathlib.Path) -> Board:
    """남겨 둔 판 — 없거나 깨졌으면 `OSError` · `ValueError` · `TypeError` · `KeyError`."""
    got = S.read_json(folder / BOARD)
    return Board(got["meeting"], [Line(**x) for x in got["lines"]])
