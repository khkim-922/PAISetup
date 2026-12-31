"""명령이 지켜보는 손에 건네는 쪽지 — 무엇을 들 수 있고, 받은 손이 그 파견의 장부를 어떻게 고치나.

부르는 꼴::

    hand(id, words="…")                      # 쪽지 하나를 둔다. 들 수 있는 것은 ``Note`` 의 칸이다
    with taken(id) as notes: …               # 온 쪽지들 — 나올 때 지운다
    applied(state, note)                     # 그 쪽지대로 장부를 고친다
    waiting(id)                              # 지켜보는 손이 아직 안 받은 쪽지의 말들 — 읽기만 한다
"""

from __future__ import annotations

import contextlib
import json
import time
from collections.abc import Iterator
from dataclasses import asdict, dataclass, field
from typing import Any

import dispatch_book as B
from dispatch_sheet import LISTENS, SEP
from teams_folder import unlocked

NOTES = "notes"
JOBS_KEPT, JOB_CHARS = 5, 200             # 현황에 보일 시킨 말의 수와 하나의 끝
MOVED, REFUSED = "파견서를 고쳐 주셨다 — 고친 칸: {cells}", "여쭌 것은 안 된다고 하셨다. 그것 없이 할 수 있는 데까지 한다"


@dataclass(frozen=True)
class Note:
    words: str = ""                          # 전하는 말
    changed: dict[str, str] = field(default_factory=dict)        # 고친 칸 → 지금 글. 열린 여쭘이 있으면 이것으로 차례를 연다
    news: dict[str, str] = field(default_factory=dict)           # 파견서 밖에서 바뀐 것 → 지금 글
    once: dict[str, list[str]] = field(default_factory=dict)     # 「이번만」 고친 칸 → [앞의 글, 고친 글]
    refused: bool = False                    # 여쭌 것은 안 된다
    renew: bool = False                      # 새 대화로 넘긴다
    moved: bool = False                      # 방을 옮겼다
    taken: bool = False                      # 켠 사람이 하던 대화를 자리에서 이어 간다
    stop: bool = False                       # 거둔다


def hand(id: str, **given: Any) -> None:
    at = B.folder(id) / NOTES
    at.mkdir(parents=True, exist_ok=True)
    B.swap(at / f"{time.time_ns()}.json", json.dumps(asdict(Note(**given)), ensure_ascii=False))


@contextlib.contextmanager
def taken(id: str) -> Iterator[list[Note]]:
    """다 적은 뒤에 지운다. 도중에 꺼지면 다시 뜬 손이 한 번 더 받는다."""
    paths = sorted((B.folder(id) / NOTES).glob("*.json"))
    yield [Note(**B.known(Note, json.loads(path.read_text(encoding="utf-8")))) for path in paths]
    for path in paths:
        unlocked(path.unlink)               # 현황을 보는 명령이 읽는 참일 수 있다 — 못 지우면 같은 말을 두 번 받는다


def waiting(id: str) -> list[str]:
    got = []
    for path in sorted((B.folder(id) / NOTES).glob("*.json")):
        with contextlib.suppress(OSError):      # 그 사이 지켜보는 손이 받아 갔다
            got.append(json.loads(path.read_text(encoding="utf-8"))["words"])
    return [x for x in got if x]


def brief(words: str) -> str:
    words = " ".join(words.split())
    return words if len(words) <= JOB_CHARS else f"{words[:JOB_CHARS]}…"


def applied(state: B.State, note: Note) -> None:
    state.offered = False
    if note.stop:
        state.unsaid = []
        state.goes_out()
    if note.taken:                           # 한 대화에 두 자리가 적으면 엉킨다
        state.session, state.passed = "", {}
    if note.moved:                           # 앞 방의 대화를 새 방에 안 가져간다
        state.session, state.passed, state.seen, state.since, state.due, state.posts = "", {}, 0, int(time.time() * 1000), [], []
    state.renew = bool(state.session) and (state.renew or note.renew)
    state.changed |= {**note.changed, **note.news}
    state.once |= {cell: [state.once.get(cell, [old])[0], now] for cell, (old, now) in note.once.items()}      # 거듭 고쳐도 처음 글로 돌아간다
    state.jobs = [*state.jobs, *([brief(note.words)] if note.words else [])][-JOBS_KEPT:]
    state.told += [{"text": x, "by": B.BY_OWNER, "wakes": True} for x in (_opens(state, note), note.words) if x]
    state.asks = [] if note.refused else state.asks


def _opens(state: B.State, note: Note) -> str:
    """여쭌 것이 있는 파견의 차례를 여는 말 — 고친 칸이 그 답인지는 그 대화가 읽고 가른다. 칸의 글은 실제 자리로 고쳐 차례의 자료에 따로 선다(``dispatch_turn.moved``). 거기 안 서는 「듣는 말」 만 여기 적는다."""
    if not state.asks:
        return ""
    if note.refused:
        return REFUSED
    cells = SEP.join(f"{cell}({text})" if cell == LISTENS else cell for cell, text in note.changed.items())
    return MOVED.format(cells=cells) if cells and not note.words else ""
