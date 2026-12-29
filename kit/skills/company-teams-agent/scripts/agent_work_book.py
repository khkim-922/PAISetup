"""일감 대화를 쥔 방의 장부(``work.json``) — 방마다 한 줄. 프로그램이 죽었다 다시 떠도 잇게 한다. 칸은 ``EMPTY`` 이고 뜻은 ``agent_work_room.Work`` 의 같은 이름이 든다(``now`` · ``job`` · ``waiting``
은 글의 id, ``on`` 은 지금 쥐고 있나, ``over`` 는 「끝」으로 맺었나, ``noted`` 는 이 방에 한 번만 적을 것 가운데 적은 것). 글은 안 적는다 — 다시 떴을 때 id 로 앱의 캐시에서 찾는다.

부르는 꼴::

    book = Book()
    book.keep(conv, row)                      # 그 방의 지금
    book.waits(conv, row)                     # 아직 앱을 고르는 중인 방에 선 말
    book.unopened(conv)                       # 고르다 말고 안 열었다 — 그 말이 오기 앞의 줄로
    book.leave(conv) · book.end(conv)         # 나온 방(다시 들어오면 그 대화를 잇는다) · 끝낸 방(다음은 새 대화 — 청하시면 이 대화로)
    book.resumable(conv, tool)                # 저절로 이을 대화의 줄 — 끝내지 않은 것이고 그 도구로 시작한 것, 없으면 None
    book.earlier(conv)                        # 청하시면 이을 수 있는 앞 대화들 — 끝낸 것까지, 새것부터 ``KEPT`` 개. 잘못 연 대화가 하나 끼어도 그 앞의 것으로 갈 수 있게 여럿을 든다
    book.left(conv)                           # 켜지 않고 맡긴 일을 말 없이 놓아두었나 — 그 글에 답장을 걸면 잇는다
    book.opened_at_desk(conv)                 # 그 방의 대화를 자리에서 열었다 — 방에서 다시 이을 때는 복제한다
    book.once(conv, what)                     # 방마다 한 번만 적을 것을 적은 것으로 둔다 — 처음이면 참
    book.stood()                              # 업무 모드로 두고 멈춘 방마다 (방, 그 줄)
    at_work(conv)                             # 지금 일감 대화를 쥐고 있나
    rows()                                    # 방마다의 줄 전부 — 살피는 명령이 읽는다
    clear(conv)                               # 지켜보는 손이 안 돌 때 끈 방(안 주면 모두)을 내보낸다 — 다음에 켤 때 되살아나지 않게
"""

from __future__ import annotations

import time
from typing import Any

import agent_settings as S

FILE = "work.json"
LEAVE = "leave.json"          # 자리에서 열려는 방들 — 여는 명령이 적고, 지켜보는 손이 그 방을 내어 준다
KEPT = 3
Row = dict[str, Any]
EMPTY: Row = {"on": False, "over": False, "tool": "", "session": "", "opened": False, "last": 0.0, "now": 0, "job": 0, "waiting": [], "halted": "", "since": 0.0, "earlier": [],
              "folder": "", "handed": False, "at_desk": False, "model": "", "source": "", "asking": "", "asked": 0, "wish": None, "first": None, "trail": [], "away": {}, "done": [], "moved": None, "unposted": [], "noted": [], "errand": "",
              "squeezed": ""}


class Book:
    def __init__(self) -> None:
        self._rows = rows()
        self._before: dict[str, Row | None] = {}      # 고르는 중인 방의, 그 말이 오기 앞의 줄

    def _write(self) -> None:
        try:
            S.save(FILE, self._rows)
        except OSError as e:                       # 도는 동안의 참은 부르는 쪽의 메모리가 든다
            S.note(f"work book {type(e).__name__}")

    def keep(self, conv: str, row: Row) -> None:
        self._before.pop(conv, None)
        self._rows[conv] = {**EMPTY, **row, "on": True, "noted": self._rows.get(conv, EMPTY)["noted"]}
        self._write()

    def waits(self, conv: str, row: Row) -> None:
        """앞서 하던 대화의 번호는 그것을 이을지 가를 때까지 남기고, 열지 않게 되면 있던 줄을 되돌린다(``unopened``)."""
        self._before.setdefault(conv, self._rows.get(conv))
        self._rows[conv] = {**self._rows.get(conv, EMPTY), "on": True, **{k: row[k] for k in ("waiting", "since", "handed")}}
        self._write()

    def unopened(self, conv: str) -> None:
        if row := self._before.pop(conv, None):
            self._rows[conv] = row
        else:
            self._rows.pop(conv, None)
        self._write()

    def leave(self, conv: str) -> None:
        if conv in self._rows:
            self._out(conv)

    def end(self, conv: str) -> None:
        if conv in self._rows:
            self._out(conv, over=True)

    def _out(self, conv: str, **how: bool) -> None:
        """말 한마디 없이 나온 새 대화는 이을 것이 없다 — 그 앞의 대화를 되돌려 놓는다."""
        row = self._rows[conv]
        if row["earlier"] and not _stands(row):
            last, *rest = row["earlier"]
            self._rows[conv] = {**last, "earlier": rest, "noted": row["noted"]}
        else:
            row.update(on=False, last=time.time(), **how)
        self._write()

    def resumable(self, conv: str, tool: str) -> Row | None:
        row = self._rows.get(conv, EMPTY)
        return row if _stands(row) and not row["over"] and tool in (row["tool"], (row["first"] or [""])[0]) else None

    def left(self, conv: str) -> bool:
        row = self._rows.get(conv, EMPTY)
        return bool(row["handed"] and _stands(row) and not row["on"] and not row["over"])

    def opened_at_desk(self, conv: str) -> None:
        if conv in self._rows:
            self._rows[conv].update(at_desk=True)
            self._write()

    def earlier(self, conv: str) -> list[Row]:
        row = self._rows.get(conv, EMPTY)
        return [*([{**row, "on": False, "earlier": []}] if _stands(row) else []), *row["earlier"]][:KEPT]

    def once(self, conv: str, what: str) -> bool:
        """이 방에 한 번만 적을 것(``what``)을 적은 것으로 둔다 — 처음이면 참."""
        row = self._rows.get(conv)
        if row is None or what in row["noted"]:
            return row is None
        row["noted"] = [*row["noted"], what]
        self._write()
        return True

    def stood(self) -> list[tuple[str, Row]]:
        return [(conv, dict(row)) for conv, row in self._rows.items() if row["on"]]


def _stands(row: Row) -> bool:
    """이을 것이 있나 — 대화가 섰거나, 하던 차례가 있었거나, 복제하기로 한 원래 대화가 있다."""
    return bool(row["opened"] or row["now"] or row["source"])


def rows() -> dict[str, Row]:
    return {conv: {**EMPTY, **row} for conv, row in S.load(FILE, {}).items()}


def at_work(conv: str) -> bool:
    return rows().get(conv, EMPTY)["on"]


def clear(conv: str | None = None) -> None:
    with S.HELD:
        held = rows()
        for one, row in held.items():
            row["on"] = row["on"] and conv not in (None, one)
        S.save(FILE, held)
