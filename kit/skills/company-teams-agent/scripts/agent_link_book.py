"""에이전트끼리 주고받는 부탁의 장부(``links.json``)와 우편함 — 부탁마다 지금 상태, 아직 안 건너간 것, 받아 두고 아직 안 본 것을 든다. 프로그램이 다시 떠도 잇고, 같은 것을 두 번 받지 않는다. 방에도 망에도 안 닿는다.

부르는 꼴::

    book = Book()
    link = book.add(Link(…))                   # 나머지는 ``agent_rows`` 의 장부다
    book.put(link, what, text, files)          # 상대에게 보낼 것 하나 — 상태를 보내면 부탁도 그 상태가 된다. 파일은 이때 떠 둔다(보내기 전에 바뀌거나 지워져도 된다)
    item = book.next(link) · book.done(link)   # 받아 둔 것 가운데 맨 앞 것 · 그것을 다 봤다
    book.tells(link, what, text)               # 상대가 보낸 것처럼 이 PC 가 스스로 세우는 것 — 함께 하는 일이 끝나 더는 안 오갈 부탁을 맺는다
    book.favors()                              # 부탁들 — 함께 하는 일의 줄은 뺀다

나르는 쪽(``agent_link_wire``)이 부르는 것::

    book.unsent(id)                                      # 아직 안 건너간 것들
    book.passed(id, n) · book.takes(id, items)           # 상대가 ``n`` 째까지 받았다 · 온 것을 차례대로 받는다(새것이 있었나)
    book.path(id, n, i, out)                             # 그 파일이 머무는 자리

보내는 것(item)은 ``{n, what, text, files}`` 고 ``what`` 은 부탁의 상태이거나 ``MESSAGE`` 다. 상태의 이름은 A2A(Agent2Agent) 규격의 것이다. 함께 하는 일(``agent_job``)은 리더와 한 분 사이에 이 줄 하나를
오래 두고 쓰며, 거기 오가는 것은 ``what`` 이 따로다.
"""

from __future__ import annotations

import contextlib
import pathlib
import shutil
import time
from collections.abc import Iterable
from dataclasses import dataclass, field
from typing import Any

import teams_graph as G
from agent_rows import Rows

FOLDER = "links"
KEPT_S = 3 * 24 * 60 * 60      # 답이 없는 부탁을 들고 있는 끝(초)
MESSAGE = "message"                                              # 부탁하는 쪽의 말 — 부탁이거나 되물은 것의 답
SUBMITTED, WORKING, BACK = "submitted", "working", "input-required"      # 허락을 기다린다 · 하는 중이다 · 부탁한 쪽에 되물었다
COMPLETED, REJECTED, FAILED, CANCELED = "completed", "rejected", "failed", "canceled"
OVER = {COMPLETED, REJECTED, FAILED, CANCELED}
NEW, PENDING = "new", "pending"                                  # 상대에게 아직 안 닿았다 · 받는 쪽만 — 허락을 여쭐 차례를 기다린다
STATES = {SUBMITTED, WORKING, BACK, *OVER}
INVITE, PEOPLE, SAME, FILE, CARRY, LEAD, NO_LEAD = "invite", "people", "same", "file", "carry", "lead", "no-lead"      # 함께 하는 일의 줄로만 오간다 — 함께 하자 · 누가 있나 · 두 쪽이 이미 같은 파일 · 파일 하나 · 실려 가는 부탁 · 리더를 맡아 달라 · 못 맡는다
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
    backs: int = 0                      # 되물은 수
    stood: bool = False                 # 부탁을 하는 대화가 서 있나 — 다음 말은 그 대화를 잇는다
    asking: str = ""                    # 켠 사람에게 여쭐 말 가운데 아직 안 선 것 — 이대로 다시 뜨면 다시 여쭙는다
    owner_asked: int = 0                # 켠 사람의 답을 기다리는 글의 id
    told: list[int] = field(default_factory=list)      # 받는 쪽만 — 이 부탁으로 켠 사람에게 여쭌 글들의 id
    job: str = ""                       # 함께 하는 일(``agent_job``)의 id — 그 일의 줄이거나, 그 일에 드는 부탁이다
    rides: bool = False                 # 그 일에 드는 부탁이다 — 두 PC 사이에 제 줄이 없고 그 일의 줄에 실려 간다
    rode: int = 0                       # 실려 간 끝 — 어디까지 실었나
    acked: int = 0                      # 실어 알린 끝 — 상대의 것을 어디까지 받았다고 알렸나
    again: bool = False                 # 이미 함께 하시던 분을 다시 잇는 줄이다 — 다시 안 여쭙는다
    gives: list[list[str]] = field(default_factory=list)      # (맡은 일이 건 것) 부탁과 함께 건넨 (자리, 보일 이름)들 — 고쳐 다시 걸 때 따라간다
    charge: str = ""                    # 부탁한 쪽만 — 대화가 아니라 맡은 일(``agent_charge``)이 건 것이면 그 일의 id
    extra: list[str] = field(default_factory=list)      # 받는 쪽만 — 켠 사람이 이 부탁에 덧붙이신, 아직 대화가 안 읽은 말
    moved: float = 0.0                  # 상태가 바뀌었거나 켠 사람에게 여쭌 때 — 기다림의 끝을 여기서 센다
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

    @property
    def hub(self) -> bool:
        """부탁이 아니라 함께 하는 일의 줄인가."""
        return bool(self.job) and not self.rides

    @property
    def unleft(self) -> bool:
        """(받는 쪽) 켠 사람이 아직 허락하지 않았나 — 허락에 앞서 되물으시고 상대의 답을 기다리는 동안도 그렇다."""
        return self.state in (PENDING, SUBMITTED) or self.state == BACK and not self.stood

    @property
    def since(self) -> float:
        return max(self.at, self.moved)

    @property
    def waits_owner(self) -> bool:
        return bool(self.asking or self.owner_asked)


class Book(Rows[Link]):
    file, row = "links.json", Link

    def drop(self, link: Link) -> None:
        super().drop(link)
        shutil.rmtree(G.home() / FOLDER / link.id, ignore_errors=True)

    def favors(self) -> list[Link]:
        return [x for x in self.all() if not x.hub]

    # ── 보낼 것과 받은 것 ──────────────────────────────────────────────────

    def put(self, link: Link, what: str, text: str = "", files: Iterable[pathlib.Path] = ()) -> None:
        """못 뜬 파일이 있으면 OSError 고 아무것도 안 보낸다."""
        with self._held:
            n, files = link.sent + 1, list(files)
            for i, path in enumerate(files):
                shutil.copyfile(path, self.path(link.id, n, i, out=True))
            link.sent = n
            link.out.append({"n": n, "what": what, "text": text, "files": [p.name for p in files]})
            self.write(link, **({"state": what, "moved": time.time()} if what in STATES else {}))

    def next(self, link: Link) -> Item | None:
        with self._held:
            return link.came[0] if link.came else None

    def done(self, link: Link) -> None:
        with self._held:
            link.came.pop(0)
            self.save()

    def joined(self, link: Link) -> str | None:
        """받은 것 둘째를 첫째에 잇는다 — 그 글을 내고, 함께 온 파일은 첫째의 것이 된다. 아직 안 왔으면 None."""
        with self._held:
            if len(link.came) < 2:
                return None
            first, more = link.came[:2]
            for i, name in enumerate(more["files"]):
                self.path(link.id, more["n"], i, out=False).replace(self.path(link.id, first["n"], len(first["files"]), out=False))
                first["files"].append(name)
            link.came.pop(1)                 # 다 옮긴 뒤에 뺀다 — 옮기다 막히면 다음 판에 다시 한다
            self.save()
            return more["text"]

    def tells(self, link: Link, what: str, text: str) -> None:
        with self._held:
            link.came.append({"n": 0, "what": what, "text": text, "files": [], "placed": []})
            self.save()

    # ── 나르는 쪽 ─────────────────────────────────────────────────────────

    def unsent(self, id: str) -> list[Item]:
        with self._held:
            return [dict(x) for x in self._rows[id].out]

    def passed(self, id: str, n: int) -> None:
        with self._held:
            link = self._rows[id]
            gone = [x for x in link.out if x["n"] <= n]
            if gone:
                link.out = [x for x in link.out if x["n"] > n]
                self.save()
            for x in gone if link.hub else []:       # 오래 가는 줄이라 건너간 파일을 그때 치운다
                for i in range(len(x["files"])):
                    with contextlib.suppress(OSError):
                        self.path(id, x["n"], i, out=True).unlink(missing_ok=True)

    def takes(self, id: str, items: list[Item]) -> bool:
        """앞의 것이 빠졌거나 파일이 다 안 왔으면 거기서 멈춘다 — 상대가 다시 보낸다."""
        with self._held:
            link, before = self._rows[id], self._rows[id].got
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
