"""명령이 지켜보는 손에 건네는 쪽지 — 무엇을 들 수 있고, 받은 손이 그 파견의 장부를 어떻게 고치나.

부르는 꼴::

    hand(id, words="…")                      # 쪽지 하나를 둔다. 들 수 있는 것은 ``Note`` 의 칸이다
    with taken(id) as notes: …               # 온 쪽지들 — 나올 때 지운다
    applied(state, note)                     # 그 쪽지대로 장부를 고친다
"""

from __future__ import annotations

import contextlib
import json
import time
from collections.abc import Iterator
from dataclasses import asdict, dataclass, field
from typing import Any

import dispatch_book as B

NOTES = "notes"
GRANTED, REFUSED = "여쭌 것에 답이 왔다: 파견서를 바꿔 주셨다. 하던 일을 잇는다", "여쭌 것은 안 된다고 하셨다. 그것 없이 할 수 있는 데까지 한다"


@dataclass(frozen=True)
class Note:
    words: str = ""                          # 전하는 말
    changed: dict[str, str] = field(default_factory=dict)        # 고친 칸 → 지금 글. 여쭘의 답이 된다
    news: dict[str, str] = field(default_factory=dict)           # 파견서 밖에서 바뀐 것 → 지금 글
    once: dict[str, list[str]] = field(default_factory=dict)     # 「이번만」 고친 칸 → [앞의 글, 고친 글]
    refused: bool = False                    # 여쭌 것은 안 된다
    renew: bool = False                      # 새 대화로 넘긴다
    moved: bool = False                      # 방을 옮겼다
    taken: bool = False                      # 켠 사람이 하던 대화를 자리에서 이어 간다
    stop: bool = False                       # 거둔다
    passed_over: str = ""                    # 그 방에서 부른 말은 그냥 두라고 하셨다


def hand(id: str, **given: Any) -> None:
    at = B.folder(id) / NOTES
    at.mkdir(parents=True, exist_ok=True)
    B.swap(at / f"{time.time_ns()}.json", json.dumps(asdict(Note(**given)), ensure_ascii=False))


@contextlib.contextmanager
def taken(id: str) -> Iterator[list[Note]]:
    """다 적은 뒤에 지운다. 도중에 꺼지면 다시 뜬 손이 한 번 더 받는다."""
    paths = sorted((B.folder(id) / NOTES).glob("*.json"))
    yield [Note(**json.loads(path.read_text(encoding="utf-8"))) for path in paths]
    for path in paths:
        path.unlink()


def applied(state: B.State, note: Note) -> None:
    if note.stop:
        state.unsaid, state.leaves = [], B.LEAVES
    if note.taken:                           # 한 대화에 두 자리가 적으면 엉킨다
        state.session, state.passed = "", {}
    if note.moved:                           # 앞 방의 대화를 새 방에 안 가져간다
        state.session, state.passed, state.seen, state.since, state.due, state.posts = "", {}, 0, int(time.time() * 1000), [], []
    state.renew = bool(state.session) and (state.renew or note.renew)
    state.changed |= {**note.changed, **note.news}
    state.once |= {cell: [state.once.get(cell, [old])[0], now] for cell, (old, now) in note.once.items()}      # 거듭 고쳐도 처음 글로 돌아간다
    state.told += [{"text": x, "by": B.BY_OWNER, "wakes": True} for x in (_answer(state, note), note.words) if x]


def _answer(state: B.State, note: Note) -> str:
    """열린 여쭘에 온 답 — 답이 되면 여쭘을 닫는다. 지휘소의 여쭘은 안 보낸 방에서 부른 말이라, 두라고 하신 방의 것만 닫는다."""
    if note.passed_over:
        state.asks = [x for x in state.asks if x.get("conv") != note.passed_over]
    if not (note.changed or note.words or note.refused) or not any(not x.get("conv") for x in state.asks):
        return ""
    state.asks = [x for x in state.asks if x.get("conv")]
    return REFUSED if note.refused else GRANTED if note.changed else ""
