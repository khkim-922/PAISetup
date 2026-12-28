"""봇끼리 주고받는 부탁의 장부(``links.json``)와 우편함 — 부탁마다 지금 상태, 아직 안 건너간 것, 받아 두고 아직 안 본 것을 든다. 프로그램이 다시 떠도 잇고, 같은 것을 두 번 받지 않는다. 방에도 망에도 안 닿는다.

부르는 꼴::

    book = Book()
    link = book.add(Link(…)) · book.get(id) · book.all() · book.drop(link)
    book.write(link, 칸=값, …)                 # 부탁의 칸을 고쳐 적는다
    book.put(link, what, text, files)          # 상대에게 보낼 것 하나 — 상태를 보내면 부탁도 그 상태가 된다. 파일은 이때 떠 둔다(보내기 전에 바뀌거나 지워져도 된다)
    item = book.next(link) · book.done(link)   # 받아 둔 것 가운데 맨 앞 것 · 그것을 다 봤다

나르는 쪽(``bot_link_wire``)이 부르는 것::

    book.unsent(id)                                      # 아직 안 건너간 것들
    book.passed(id, n) · book.takes(id, items)           # 상대가 ``n`` 째까지 받았다 · 온 것을 차례대로 받는다(새것이 있었나)
    book.path(id, n, i, out)                             # 그 파일이 머무는 자리

보내는 것(item)은 ``{n, what, text, files}`` 고 ``what`` 은 ``MESSAGE`` 이거나 부탁의 상태다. 상태의 이름은 A2A(Agent2Agent) 규격의 것이다.
"""

from __future__ import annotations

import pathlib
import shutil
import threading
import time
from collections.abc import Iterable
from dataclasses import asdict, dataclass, field, fields
from typing import Any

import bot_settings as S
import teams_graph as G

FILE, FOLDER = "links.json", "links"
KEPT_S = 3 * 24 * 60 * 60      # 답이 없는 부탁을 들고 있는 끝(초)
MESSAGE = "message"                                              # 부탁하는 쪽의 말 — 부탁이거나 되물은 것의 답
SUBMITTED, WORKING, BACK = "submitted", "working", "input-required"      # 허락을 기다린다 · 하는 중이다 · 부탁한 쪽에 되물었다
COMPLETED, REJECTED, FAILED, CANCELED = "completed", "rejected", "failed", "canceled"
OVER = {COMPLETED, REJECTED, FAILED, CANCELED}
NEW, PENDING = "new", "pending"                                  # 상대에게 아직 안 닿았다 · 받는 쪽만 — 허락을 여쭐 차례를 기다린다
Item = dict[str, Any]


@dataclass
class Link:
    """부탁 하나 — 두 PC 가 저마다 제 쪽의 것을 든다."""
    id: str
    asks: bool                          # 내가 부탁한 쪽인가
    conv: str                           # 부탁이 시작된 방. 받는 쪽이면 허락을 여쭙는 방
    via: str                            # 주소를 적은 글이 오가는 방
    who: str                            # 상대의 이름
    to: str                             # 상대의 회사 계정 id
    words: str = ""                     # 부탁하는 말
    m: int = 0                          # 부탁하라고 시킨 글의 id
    session: str = ""                   # 부탁을 건 대화 · 받는 쪽이면 부탁을 하는 대화
    state: str = NEW
    at: float = field(default_factory=time.time)
    ended: float = 0.0
    asked: int = 0                      # 허락을 여쭌 글의 id
    backs: int = 0                      # 되물은 수 — 되물었으면 부탁을 하는 대화가 서 있다
    silent: bool = False                # 아직 답이 없다고 알렸나
    door: list | None = None            # 상대의 [주소들, 포트]
    door_at: float = 0.0                # 그것을 적은 글의 때(밀리초) — 다시 뜨면 묵은 글도 다시 온다
    posted: list | None = None          # 방에 적은 내 [주소들, 포트]
    posted_at: float = 0.0
    out: list[Item] = field(default_factory=list)
    sent: int = 0
    got: int = 0
    came: list[Item] = field(default_factory=list)

    @property
    def over(self) -> bool:
        return self.state in OVER


class Book:
    def __init__(self) -> None:
        self._held = threading.RLock()
        names = {f.name for f in fields(Link)}
        self._links = {k: Link(**{n: v for n, v in row.items() if n in names}) for k, row in S.load(FILE, {}).items()}

    def save(self) -> None:
        with self._held:
            try:
                S.save(FILE, {k: asdict(x) for k, x in self._links.items()})
            except OSError as e:                       # 도는 동안의 참은 메모리가 든다
                S.note(f"link book {type(e).__name__}")

    def add(self, link: Link) -> Link:
        with self._held:
            self._links[link.id] = link
            self.save()
        return link

    def get(self, id: str) -> Link | None:
        return self._links.get(id)

    def all(self) -> list[Link]:
        with self._held:
            return list(self._links.values())

    def drop(self, link: Link) -> None:
        with self._held:
            self._links.pop(link.id, None)
            self.save()
        shutil.rmtree(G.home() / FOLDER / link.id, ignore_errors=True)

    def write(self, link: Link, **how: object) -> None:
        """끝난 부탁의 상태는 다시 안 바뀐다."""
        with self._held:
            if link.over:
                how.pop("state", None)
            for key, value in how.items():
                setattr(link, key, value)
            if link.over and not link.ended:
                link.ended = time.time()
            self.save()

    # ── 보낼 것과 받은 것 ──────────────────────────────────────────────────

    def put(self, link: Link, what: str, text: str = "", files: Iterable[pathlib.Path] = ()) -> None:
        """못 뜬 파일이 있으면 OSError 고 아무것도 안 보낸다."""
        with self._held:
            n, files = link.sent + 1, list(files)
            for i, path in enumerate(files):
                shutil.copyfile(path, self.path(link.id, n, i, out=True))
            link.sent = n
            link.out.append({"n": n, "what": what, "text": text, "files": [p.name for p in files]})
            self.write(link, **({} if what == MESSAGE else {"state": what}))

    def next(self, link: Link) -> Item | None:
        with self._held:
            return link.came[0] if link.came else None

    def done(self, link: Link) -> None:
        with self._held:
            link.came.pop(0)
            self.save()

    # ── 나르는 쪽 ─────────────────────────────────────────────────────────

    def unsent(self, id: str) -> list[Item]:
        with self._held:
            return [dict(x) for x in self._links[id].out]

    def passed(self, id: str, n: int) -> None:
        with self._held:
            link = self._links[id]
            left = [x for x in link.out if x["n"] > n]
            if len(left) != len(link.out):
                link.out = left
                self.save()

    def takes(self, id: str, items: list[Item]) -> bool:
        """앞의 것이 빠졌거나 파일이 다 안 왔으면 거기서 멈춘다 — 상대가 다시 보낸다."""
        with self._held:
            link, before = self._links[id], self._links[id].got
            for x in items:
                item = {"n": int(x["n"]), "what": str(x["what"]), "text": str(x["text"]), "files": [str(f) for f in x["files"]], "placed": []}
                if item["n"] == link.got + 1 and all(self.path(id, item["n"], i, out=False).is_file() for i in range(len(item["files"]))):
                    link.came.append(item)
                    link.got += 1
            if link.got != before:
                self.save()
            return link.got != before

    def path(self, id: str, n: int, i: int, out: bool) -> pathlib.Path:
        folder = G.home() / FOLDER / id
        folder.mkdir(parents=True, exist_ok=True)
        return folder / f"{'out' if out else 'in'}-{n}-{i}"
