"""방마다 켠 사람의 것 하나와 나머지 사람의 것 하나로 이어 가는 채팅 모드의 대화 — 앞말을 언제까지 기억하나를 정하고, 켠 사람과 나눈 말이 남에게 하는 답에 안 섞이게 한다. 에이전트 전용 폴더에 대화 하나가 폴더 하나로 서고, 대화가 끝나면 폴더째 지운다. AI 의 명령줄은 그 폴더를
제 홈으로 삼아 세션 기록 · 로그를 거기에만 쓴다 — 사용자의 Codex · Copilot 기록에는 안 섞인다.

부르는 꼴::

    talk = live(base, room, shared, ai, intro)  # ``shared`` 면 나머지 사람의 대화. 이을 대화 — 없거나, 수명이 지났거나, 너무 길어졌거나, 다른 AI · 소개 글이면 지우고 None
    talk = fresh(base, room, shared, ai, intro) # 새 대화의 빈 폴더
    keep(talk)                                  # 답이 온 뒤 기록을 쓴다 — 기록이 있는 폴더만 이을 대화다
    rooms = resting(base)                       # 요약해 둘 대화가 있는 방들 — ``REST_S`` 동안 물음이 없었다
    for talk in rested(base, room): …; squeezed(talk, done, used)      # 그 방의 그런 대화들을 쥐고 내고, 요약했나를 적는다 — 요약한 것은 ``SQUEEZED_LIFE_S`` 까지 잇는다
    folder = aside(base)                        # 물음 하나 동안만 쓸 파일의 폴더 — 아직 안 만든 자리만 낸다. 다 쓰면 ``drop``
    drop(talk.folder) · sweep(base, off) · close(base)     # 하나를 지운다 · 끈 방과 수명이 지난 것을 지운다 · 다 지운다
    with borrowed(source, target, give_back=True): …      # 로그인 파일을 부르는 동안만 폴더에 둔다

기록(``talk.json``)에는 방 열쇠의 지문 · AI · 소개 글의 지문 · 세션 번호 · 토큰 합 · 때만 있다 — 물음과 답의 글은 AI 가 쓰는 세션 기록에만 있고 폴더와 함께
지워진다.
방마다의 줄이 함께 돈다 — 묻는 동안의 폴더는 ``_ASKING`` 에 들고, ``sweep`` 은 그 폴더를 두고 간다.
"""

from __future__ import annotations

import contextlib
import hashlib
import json
import os
import pathlib
import shutil
import threading
import time
import uuid
from collections.abc import Iterable, Iterator
from dataclasses import asdict, dataclass, field

from agent_run import Used

LIFE_S = 30 * 60        # 마지막 답 뒤 대화를 잇는 끝 — 모델 쪽이 앞 대화를 캐시에 들고 있는 동안이다. 지나면 이어도 처음부터 다시 읽는 값을 치른다
REST_S = 15 * 60        # 마지막 답 뒤 이만큼 말이 없으면 대화를 요약해 둔다(업무 모드도 같다) — 캐시가 식기 전이라야 앞 대화를 싸게 읽어 줄인다
SQUEEZED_LIFE_S = 8 * 60 * 60      # 요약해 둔 대화를 잇는 끝 — 짧아서 식은 뒤에 읽어도 싸다. 어제 한 이야기가 오늘 물음에 섞이지 않을 만큼이다
SIZE_MOST = 60_000      # 모델을 한 번 부를 때 들어가는 대화의 토큰이 이보다 크면 다음 물음은 새 대화다 — 캐시로 읽어도 그 값이 새로 여는 값과 맞먹는다
FOLDER = "talk"         # 대화 폴더들이 서는 자리(에이전트의 자료 폴더 아래)
RECORD = "talk.json"
OWNER, OTHERS = "own", "all"      # 누구의 대화인가 — 폴더 이름에 든다
ASIDE = "aside"         # 대화가 아닌 폴더의 이름 머리 — 방의 지문 자리에 선다
LOGIN_FILES = ("auth.json", "config.json")   # 폴더를 다 못 지워도 이 둘은 먼저 지운다
_ASKING: set[pathlib.Path] = set()           # 지금 묻고 있는 대화의 폴더 — 받은 때(``live`` · ``fresh``)부터 적거나 지울 때까지
_ROOMS: dict[str, str] = {}                  # 방의 지문 → 방 열쇠. 폴더는 지문만 들고, 산 대화는 다 이 프로세스가 열었다(지켜보는 손이 뜰 때 앞의 것을 지운다)
_HELD = threading.Lock()


@dataclass
class Talk:
    """대화 하나 — ``folder`` 는 그 대화만의 폴더, ``used`` 는 지금까지 쓴 토큰의 합, ``size`` 는 마지막 물음에서 모델 한 번에 들어간 토큰."""
    folder: pathlib.Path
    ai: str
    head: str               # 소개 글의 지문 — 별명 · 켠 사람이 정한 글 · 깔린 스킬이 바뀌면 달라진다
    session: str = ""
    used: Used = field(default_factory=Used)
    size: int = 0
    last: float = 0.0
    squeezed: bool | None = None      # 마지막 답 뒤에 요약했나 — 아직 안 해 봤으면 None, 못 했으면 거짓(다음 답까지 다시 안 한다)


def _mark(text: str) -> str:
    """글의 지문 — 방 열쇠는 폴더 이름에 쓰고(파일 이름에 못 쓰는 글자가 있다), 소개 글은 바뀌었나를 견준다."""
    return hashlib.sha256(text.encode("utf-8")).hexdigest()[:16]


def _head(room: str, shared: bool) -> str:
    """그 대화의 폴더 이름 머리 — 방의 지문이 먼저다(``sweep`` 이 방으로 고른다)."""
    return f"{_mark(room)}-{OTHERS if shared else OWNER}-"


def _folders(base: pathlib.Path, head: str = "") -> list[pathlib.Path]:
    return [d for d in (base / FOLDER).glob(f"{head}*") if d.is_dir()]


def _read(folder: pathlib.Path) -> Talk | None:
    """폴더의 기록 — 없거나 못 읽으면 None(이을 수 없는 폴더다)."""
    try:
        got = json.loads((folder / RECORD).read_text(encoding="utf-8"))
        return Talk(folder, **{**got, "used": Used(**got["used"])})
    except (OSError, ValueError, TypeError, KeyError):
        return None


def _asking(folder: pathlib.Path, on: bool = True) -> None:
    with _HELD:
        (_ASKING.add if on else _ASKING.discard)(folder)


def _over(talk: Talk) -> bool:
    return not 0 <= time.time() - talk.last < (SQUEEZED_LIFE_S if talk.squeezed else LIFE_S)


def live(base: pathlib.Path, room: str, shared: bool, ai: str, intro: str) -> Talk | None:
    """이 방에서 이을 대화. 못 잇는 것은 지우고 None."""
    found = None
    for folder in _folders(base, _head(room, shared)):
        talk = _read(folder)
        if found or talk is None or _over(talk) or talk.size > SIZE_MOST or (talk.ai, talk.head) != (ai, _mark(intro)):
            drop(folder)
        else:
            found = talk
            _asking(folder)
    return found


def fresh(base: pathlib.Path, room: str, shared: bool, ai: str, intro: str) -> Talk:
    """새 대화의 빈 폴더 — 이름이 대화마다 달라, 앞 대화의 덜 지워진 파일과 섞이지 않는다."""
    _ROOMS[_mark(room)] = room
    folder = base / FOLDER / f"{_head(room, shared)}{uuid.uuid4().hex[:12]}"
    _asking(folder)
    folder.mkdir(parents=True)
    return Talk(folder, ai, _mark(intro))


def aside(base: pathlib.Path) -> pathlib.Path:
    """대화들 곁에 선다 — 프로그램이 도중에 죽어 남은 것을 ``sweep`` · ``close`` 가 대화와 함께 치운다."""
    folder = base / FOLDER / f"{ASIDE}-{uuid.uuid4().hex[:12]}"
    _asking(folder)
    return folder


def _due(folder: pathlib.Path) -> Talk | None:
    talk = _read(folder)
    return talk if talk and talk.session and talk.squeezed is None and time.time() - talk.last > REST_S and not _over(talk) else None


def resting(base: pathlib.Path) -> set[str]:
    return {_ROOMS[mark] for f in _folders(base) if (mark := f.name.partition("-")[0]) in _ROOMS and _due(f)}


def rested(base: pathlib.Path, room: str) -> Iterator[Talk]:
    for folder in _folders(base, f"{_mark(room)}-"):
        if talk := _due(folder):
            _asking(folder)
            yield talk


def squeezed(talk: Talk, done: bool, used: Used | None = None) -> None:
    """``used`` 는 요약에 쓴 것까지 이 대화가 쓴 토큰의 합 — 모르면 None. 마지막 답의 때는 그대로 둔다."""
    talk.squeezed, talk.used, talk.size = done, used or talk.used, 0 if done else talk.size
    _write(talk)


def keep(talk: Talk) -> None:
    """마지막 때를 지금으로 적어 기록을 쓴다."""
    talk.last, talk.squeezed = time.time(), None
    _write(talk)


def _write(talk: Talk) -> None:
    """못 써도 넘어간다(그 사이 방을 꺼 폴더가 지워졌을 수 있다) — 받은 답은 방에 가야 한다."""
    got = {k: v for k, v in asdict(talk).items() if k != "folder"}
    with contextlib.suppress(OSError):
        (talk.folder / RECORD).write_text(json.dumps(got, ensure_ascii=False), encoding="utf-8")
    _asking(talk.folder, False)


def drop(folder: pathlib.Path) -> None:
    """대화 하나를 지운다 — 기록과 로그인 파일부터. 다른 프로그램이 쥐어 남은 파일은 다음 ``sweep`` 이 지운다."""
    for name in (RECORD, *LOGIN_FILES):
        with contextlib.suppress(OSError):
            (folder / name).unlink()
    shutil.rmtree(folder, ignore_errors=True)
    _asking(folder, False)


def close(base: pathlib.Path) -> None:
    """모든 대화를 지운다."""
    for folder in _folders(base):
        drop(folder)


def sweep(base: pathlib.Path, off: Iterable[str] = ()) -> None:
    """산 대화만 남긴다 — 수명이 지난 것 · 끈 방(``off``)의 것 · 기록이 없는 폴더(덜 지워진 것)를 지운다. 묻고 있는 대화는 둔다."""
    gone = tuple(map(_mark, off))
    with _HELD:
        idle = [f for f in _folders(base) if f not in _ASKING]
    for folder in idle:
        talk = _read(folder)
        if talk is None or _over(talk) or folder.name.startswith(gone):
            drop(folder)


@contextlib.contextmanager
def borrowed(source: pathlib.Path, target: pathlib.Path, give_back: bool = False) -> Iterator[None]:
    """로그인 파일을 부르는 동안만 ``target`` 에 두고 지운다. ``give_back`` 이면 그 사이 AI 가 새로 받은 로그인을 원본에 돌려 둔다 — 갱신표는 한 번
    쓰면 옛것이 죽어, 안 돌려주면 사용자의 로그인이 풀린다. 원본이 그 사이 바뀌었으면 원본이 더 새것이라 그대로 둔다."""
    taken = source.read_bytes()
    target.write_bytes(taken)
    try:
        yield
    finally:
        with contextlib.suppress(OSError):
            now = target.read_bytes()
            if give_back and now != taken and source.read_bytes() == taken:
                swap = source.with_name(source.name + ".bot-tmp")
                try:
                    swap.write_bytes(now)
                    os.replace(swap, source)
                finally:
                    swap.unlink(missing_ok=True)
        with contextlib.suppress(OSError):
            target.unlink()
