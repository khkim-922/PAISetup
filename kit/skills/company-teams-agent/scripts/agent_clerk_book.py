"""전용 에이전트의 장부(``clerks.json``) — 켠 사람이 만든 에이전트마다 이름 · 하는 일의 한 장 · 세운 방 · 쉬는가를 든다. 비서(나의 에이전트)는 여기 안 든다. 방에도 AI 에도 안 닿는다.

부르는 꼴::

    clerk = named("신고에이전트") · by_id(id)      # ``Clerk`` — 없으면 None
    clerks = every()                        # 만든 차례
    clerk = made("신고에이전트", sheet)            # 새로 만든다 — 쉬는 채로 선다
    clerk = wrote(id, 칸=값, …)              # 다시 읽어 그 칸만 고쳐 적고, 고친 것을 낸다 — 그 사이 지웠으면 None
    dropped(id)                             # 장부와 그 에이전트의 폴더를 지운다
    working()                               # 일하는 에이전트가 하나라도 있나

만드는 명령과 지켜보는 손이 따로 도는 프로그램이라 늘 파일에서 읽고, 고칠 때는 ``LOCK`` 을 쥔다.
"""

from __future__ import annotations

import shutil
import time
import uuid
from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import asdict, dataclass, field, fields

import agent_settings as S
import teams_graph as G
from teams_folder import of_bot

FILE, LOCK = "clerks.json", "clerks.lock"
TRIES, AGAIN_S = 100, 0.05


@dataclass
class Clerk:
    id: str
    name: str
    sheet: dict                             # 하는 일의 한 장(``agent_charge_sheet.Sheet`` 의 칸들)
    rooms: list[str] = field(default_factory=list)      # 세운 방의 열쇠
    was: list[str] = field(default_factory=list)        # 앞서 쓴 이름 — 그 이름으로 올린 글도 제 글이다
    rests: bool = True                      # 쉬는 중이다 — 듣지도 말하지도 않는다
    since: int = 0                          # 이때(밀리초)부터의 글만 듣는다 — 깨우거나 방에 세울 때마다 새로 선다

    @property
    def names(self) -> list[str]:
        return [self.name, *self.was]


def every() -> list[Clerk]:
    names = {f.name for f in fields(Clerk)}
    return [Clerk(**{k: v for k, v in row.items() if k in names}) for row in S.load(FILE, {}).values()]


def by_id(id: str) -> Clerk | None:
    return next((x for x in every() if x.id == id), None)


def named(name: str) -> Clerk | None:
    return next((x for x in every() if name in x.names), None)


def working() -> bool:
    return any(not x.rests and x.rooms for x in every())


@contextmanager
def _rows() -> Iterator[dict]:
    """장부를 쥐고 고친다 — 다른 프로그램이 쥐었으면 놓을 때까지 기다린다."""
    for _ in range(TRIES):
        with S.only_one(LOCK) as free:
            if free:
                rows = S.load(FILE, {})
                yield rows
                S.save(FILE, rows)
                return
        time.sleep(AGAIN_S)
    raise OSError("에이전트의 장부를 다른 프로그램이 쥐고 있다")


def made(name: str, sheet: dict) -> Clerk:
    clerk = Clerk(uuid.uuid4().hex[:12], name, sheet)
    (G.home() / of_bot(clerk.id, "")).mkdir(parents=True, exist_ok=True)
    with _rows() as rows:
        rows[clerk.id] = asdict(clerk)
    return clerk


def wrote(id: str, **how: object) -> Clerk | None:
    with _rows() as rows:
        if id in rows:
            rows[id].update(how)
    return by_id(id)


def dropped(id: str) -> None:
    with _rows() as rows:
        rows.pop(id, None)
    shutil.rmtree(G.home() / of_bot(id, ""), ignore_errors=True)
