"""파일 하나에 든 장부 — 줄마다 dataclass 하나이고, 프로그램이 다시 떠도 잇는다. 줄이 무엇인지(맡은 일 · 에이전트끼리의 부탁)는 물려받는 장부가 안다.

부르는 꼴::

    class Book(Rows[Charge]): file, row = "charges.json", Charge      # 줄에는 ``id`` · ``state`` · ``ended`` 칸과 ``over`` 가 있다
    book.add(x) · book.get(id) · book.all() · book.drop(x)
    book.write(x, 칸=값, …)      # 칸을 고쳐 적는다 — 끝난 줄의 상태는 다시 안 바뀐다
"""

from __future__ import annotations

import threading
import time
from dataclasses import asdict, fields
from typing import Generic, TypeVar

import agent_settings as S

Row = TypeVar("Row")


class Rows(Generic[Row]):
    file: str
    row: type[Row]

    def __init__(self) -> None:
        self._held = threading.RLock()
        names = {f.name for f in fields(self.row)}
        self._rows = {k: self.row(**{n: v for n, v in x.items() if n in names}) for k, x in S.load(self.file, {}).items()}

    def save(self) -> None:
        with self._held:
            try:
                S.save(self.file, {k: asdict(x) for k, x in self._rows.items()})
            except OSError as e:                       # 도는 동안의 참은 메모리가 든다
                S.note(f"{self.file} {type(e).__name__}")

    def add(self, x: Row) -> Row:
        with self._held:
            self._rows[x.id] = x
            self.save()
        return x

    def get(self, id: str) -> Row | None:
        return self._rows.get(id)

    def all(self) -> list[Row]:
        with self._held:
            return list(self._rows.values())

    def drop(self, x: Row) -> None:
        with self._held:
            self._rows.pop(x.id, None)
            self.save()

    def write(self, x: Row, **how: object) -> None:
        with self._held:
            if x.over:
                how.pop("state", None)
            for key, value in how.items():
                setattr(x, key, value)
            if x.over and not x.ended:
                x.ended = time.time()
            self.save()
