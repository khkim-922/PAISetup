"""자료 챙기기처럼 오래 걸리는 명령을 뒤에 띄우고 잠깐만 기다린다 — 한도 안에 안 끝나면 「아직 챙기는 중이다」 하고 돌아오고, 같은 명령을 다시 부르면 앞서 띄운 것의 답을 이어서 낸다. 안 끝났으면 같은 명령을 다시 부르라고 하고, 다시 부르면 앞서 띄운
일꾼이 끝나기를 기다려 이어 한다. 일꾼은 제 일을 하는 동안 준 잠금을 쥔다(`held`)."""

from __future__ import annotations

import contextlib
import hashlib
import pathlib
import subprocess
import time
from collections.abc import Iterator

import cli
import proc_base as P
from detach import start_detached
from oslock import OsLock
from secretary_base import decode

WAIT_S, STEP_S = 80.0, 0.5                      # 끝을 기다리는 한도(초) · 다시 보는 사이(초) — 명령 도구의 기본 시한(2분) 안에 늘 답한다
TURN_S = 60.0                                    # 다른 손이 쥔 잠금을 기다리는 한도
FRESH_S = 600.0                                  # 안 들은 답을 지금 것으로 치는 동안 — 그보다 묵었으면 다시 챙긴다
STILL = "아직 챙기는 중이다 — 다른 것을 먼저 하고 같은 명령을 한 번 더 부른다"
NOW = "--now"                                    # 떼어 띄운 일꾼 — 끝까지 기다리지 않는 입구가 붙인다


@contextlib.contextmanager
def held(path: pathlib.Path) -> Iterator[None]:
    """그 잠금을 쥔 동안 — `TURN_S` 안에 못 쥐면 멈춘다."""
    path.parent.mkdir(parents=True, exist_ok=True)
    lock = OsLock(path)
    if not lock.take_by(time.monotonic() + TURN_S):
        raise cli.Stop(STILL, 0)
    try:
        yield
    finally:
        lock.release()


def mark(argv: list[str]) -> str:
    """그 명령을 가르는 짧은 표지."""
    return hashlib.sha256("\0".join(argv).encode()).hexdigest()[:8]


def waited(path: pathlib.Path, script: pathlib.Path, argv: list[str]) -> int:
    """`script argv --now` 를 떼어 띄우고 `WAIT_S` 초까지 기다려 그 끝을 말한다. `path` 는 그 일꾼이 쥐는 잠금이다. 앞서 같은 명령으로 띄운 일꾼이 그사이
    끝났으면 새로 띄우지 않고 그 끝을 말한다 — 시한보다 오래 걸리는 일도 다시 부르면 답이 온다. 그때 종료 값은 0 이다."""
    said, lock, call = path.with_name(f"{path.stem}-{mark(argv)}.said"), OsLock(path), OsLock(path.with_suffix(".call"))
    path.parent.mkdir(parents=True, exist_ok=True)
    until = time.monotonic() + WAIT_S
    try:                                           # 부른 쪽끼리는 끝말을 다 들을 때까지 하나씩이다 — 같은 명령을 함께 부른 둘이 한 끝말을 나눠 집지 않는다
        if not (call.take_by(until) and lock.take_by(until)):     # 앞서 부른 일꾼이 아직 챙긴다 — 끝나면 그 묶음에 이어 더한다
            cli.say([STILL])
            return 0
        lock.release()
        if kept := unheard(said):
            cli.say([kept])
            return 0
        code = run(said, script, argv, until)
        cli.say([STILL] if code is None else [unheard(said)])
        return code or 0
    finally:
        call.release()


def run(said: pathlib.Path, script: pathlib.Path, argv: list[str], until: float) -> int | None:
    """일꾼을 떼어 띄우고 `until` 까지 끝을 기다린다 — 그 종료 값, 아직 돌면 None. 일꾼의 말은 `said` 에 남는다."""
    procs = []

    def start(kw: dict) -> None:
        with said.open("wb") as out:
            procs.append(subprocess.Popen(P.python_argv(script, *argv, NOW), stdin=subprocess.DEVNULL, stdout=out, stderr=subprocess.STDOUT, env=P.utf8_env(), close_fds=True, **kw))
    if (failed := start_detached(start)) is not None:
        raise cli.Stop(f"자료를 챙기는 손을 못 띄웠다({failed})")
    while procs[-1].poll() is None and time.monotonic() < until:
        time.sleep(STEP_S)
    return procs[-1].poll()


def unheard(said: pathlib.Path) -> str:
    """끝난 일꾼이 남겼고 아직 아무도 안 들은 말 — 한 번 내고 걷는다. 없거나 `FRESH_S` 보다 묵었으면 빈 글이다."""
    try:
        words = "\n".join(decode(said.read_bytes()).splitlines()).rstrip() if time.time() - said.stat().st_mtime < FRESH_S else ""
        said.unlink()
        return words
    except OSError:
        return ""
