"""두 PC 를 잇고 이어 둔다 — 부탁이 있는 동안만 문을 열고, 제 주소를 방에 알리고, 상대의 문을 두드린다. 오가는 것이 무엇인지는 모른다.

부르는 꼴::

    reach = Reach(book, says, me)   # ``says(link)`` 는 주소와 함께 적을, 사람이 읽을 말. ``me()`` 는 켠 사람의 (회사 계정 id, 이름)
    reach.tick()                    # 지켜보는 판마다 — 기다리지 않는다
    reach.heard(link, door, at)     # 상대가 ``at``(밀리초)에 주소를 알려 왔다
    reach.met(link)                 # 마지막으로 닿은 때(초) — 이 프로그램이 뜬 뒤로 안 닿았으면 0
    reach.close()

부탁한 쪽이 먼저 문을 열고 받는 쪽이 두드린다. 한동안 안 닿으면 받는 쪽도 문을 열고 제 주소를 알려, 거꾸로 두드리게 한다 — 접속을 받아 주는 PC 가 한쪽만이어도 이어진다.
함께 하는 일의 줄은 한 번 닿은 뒤로는 거꾸로 안 돌린다 — 리더의 PC 는 밤마다 꺼지고, 그때마다 방에 주소가 선다.
"""

from __future__ import annotations

import functools
import time
from collections.abc import Callable

import agent_link_line as L
import agent_link_wire as W
import agent_send
import agent_settings as S
from agent_lines import Lines
from agent_link_book import Book, Link
from agent_send import WENT

AGAIN_S = 15                  # 안 닿은 문을 다시 두드리는 틈
TURN_S = 20                   # 이만큼 두드려도 안 닿으면 받는 쪽도 문을 연다
QUIET_S = 60                  # 이만큼 안 닿았고 내 주소가 바뀌었으면 다시 알린다. 못 올린 글을 다시 올리는 틈이기도 하다
LINGER_S = 60                 # 부탁이 끝난 뒤에도 문을 열어 두는 동안 — 마지막 것을 받았다는 말이 건너온다


class Reach:
    def __init__(self, book: Book, says: Callable[[Link], str], me: Callable[[], tuple[str, str]]) -> None:
        self._book, self._says, self._me, self._lines = book, says, me, Lines(S.note)
        self._host: W.Host | None = None
        self._met: dict[str, float] = {}           # 마지막으로 닿은 때 — 문도 여기에 적는다
        self._failing: dict[str, float] = {}       # 안 닿기 시작한 때
        self._next: dict[str, float] = {}          # 줄마다 다음에 해 볼 때
        self._mine: tuple[float, tuple[str, ...]] = (0.0, ())

    def met(self, link: Link) -> float:
        return self._met.get(link.id, 0.0)

    def heard(self, link: Link, door: L.Door, at: float) -> None:
        self._book.write(link, door=[list(door.addresses), door.port], door_at=at)
        self._next.pop(f"call/{link.id}", None)

    def tick(self) -> None:
        links = [x for x in self._book.all() if not x.rides]
        if any(map(self._opens, links)):
            self._host = self._host or W.Host(self._book, self._met)
        elif self._host:
            self._shut()
        for link in links:
            if self._host and self._opens(link) and self._unknown(link):
                self._later("post", link, self._post, QUIET_S)
            if link.door and (not link.over or link.out):
                self._later("call", link, self._call, 0)

    def close(self) -> None:
        self._lines.finish()
        self._shut()

    def _shut(self) -> None:
        if self._host:
            self._host.close()
        self._host = None

    def _later(self, what: str, link: Link, do: Callable[[Link], None], gap: float) -> None:
        """그 일이 이미 돌거나 아직 때가 아니면 그만둔다."""
        key = f"{what}/{link.id}"
        if not self._lines.busy(key) and time.time() >= self._next.get(key, 0):
            self._next[key] = time.time() + gap
            self._lines.put(key, functools.partial(do, link))

    # ── 문 ──────────────────────────────────────────────────────────────

    def _opens(self, link: Link) -> bool:
        """이 부탁 때문에 문을 열어야 하나."""
        if link.asks:
            return not link.over or bool(link.out) or time.time() - link.ended < LINGER_S
        return (not link.over or bool(link.out)) and (bool(link.posted) or not (link.hub and link.got) and time.time() - self._failing.get(link.id, time.time()) > TURN_S)

    def _here(self) -> tuple[str, ...]:
        """이 PC 의 주소 — 도는 동안 바뀔 수 있어 때마다 다시 본다."""
        if time.time() - self._mine[0] > AGAIN_S:
            self._mine = (time.time(), W.addresses())
        return self._mine[1]

    def _unknown(self, link: Link) -> bool:
        """상대가 지금의 내 문을 모르나 — 처음이거나, 주소가 바뀌었고 다른 길로도 안 닿는다. 끝난 것은 아직 못 건넨 답이나 끝났다는 말이 있을 때만 알린다."""
        if link.over and (link.asks and not link.hub or not link.out) or time.time() - self.met(link) <= QUIET_S or not (here := self._here()):
            return False
        return not link.posted or link.posted[1] != self._host.port or link.posted[0][:1] != list(here[:1])

    def _post(self, link: Link) -> None:
        if agent_send.needs_login(link.via) or not self._host:      # 붙어 보면 로그인 창이 뜬다
            return
        here, port = self._here(), self._host.port
        got = agent_send.send(link.via, L.written(S.alias_of(link.via), self._says(link), L.Door(here, port, link.id, link.to, *self._me())), people={link.who: link.to}, tell=False)      # 안 이어진 것은 기다리는 쪽이 말한다
        S.note(f"link post {got.state}")
        if got.state in WENT:
            self._book.write(link, posted=[list(here), port], posted_at=time.time())

    # ── 두드리기 ─────────────────────────────────────────────────────────

    def _call(self, link: Link) -> None:
        door = link.door
        where = W.call(self._book, link.id, tuple(door[0]), door[1])
        if where:
            self._met[link.id] = time.time()
            self._failing.pop(link.id, None)
            door[0] = [where, *(x for x in door[0] if x != where)]      # 닿은 주소부터 다시 두드린다
            return
        self._failing.setdefault(link.id, time.time())
        self._next[f"call/{link.id}"] = time.time() + AGAIN_S
