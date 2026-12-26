"""지켜보는 손 — 새 글을 2 초마다 보고, 업무 모드의 말은 ``bot_work`` 에, 봇을 부른 나머지 글은 그 방의 줄에 넘긴다. 답하지는 않는다 — 한 방의 긴 답이 다른 방의 말을 못 듣게 하지 않는다.

부르는 꼴::

    watch()                 # 켠 데가 없어질 때까지 돈다 — PC 에 하나만 선다
    start()                 # 그 손을 따로 띄운다
    watching()              # 지금 도나
    anew(seconds)           # 도는 손에게 하던 일을 마치는 대로 새 판으로 바꿔 뜨라고 한다 — 방마다의 설정과 업무 모드가 그대로 이어진다
    from_now()              # 지금부터의 글만 듣는 때
"""

from __future__ import annotations

import contextlib
import functools
import msvcrt
import pathlib
import subprocess
import sys
import time
from collections.abc import Iterator

import bot_light as L
import bot_settings as S
import bot_talk as K
import bot_wake
import teams_cache as T
import teams_graph as G
from bot_lines import Lines
from bot_marks import CALL
from bot_settings import note
from bot_work import Desk
from detach import start_detached  # 일일 보고의 자리는 bot_skills 가 sys.path 에 넣었다
from teams_shelf import shelf

POLL_S = 2                  # 새 글을 보는 틈
AFTER_ERROR_S = 15
HEARD_EACH_S = 20           # 어디까지 들었나를 적는 틈
LATE_S = 60                 # 휴대폰에서 적은 글이 이 PC 의 앱에 닿기까지 늦는 몫 — 다시 뜬 손이 이만큼 앞에서부터 본다(이미 들은 글은 안 듣는다)
HEARD, RUNNING, ANEW = "heard.json", "watch.json", "anew.json"      # 어디까지 들었나 · 도는 손이 뜬 때 · 바꿔 뜨라고 한 때


def listen(messages: list[T.Message], since: float, state: dict, lines: Lines, desk: Desk) -> None:
    """업무 모드의 말은 그쪽에 넘기고, 봇을 부른 듯한 나머지 글은 그 방의 줄에 세운다 — 답할 물음인가 · 이미 답한 글인가는 제 차례에 가른다. 넘긴 글은
    ``messages`` 에서 뺀다 — 파일이 잠겨 도중에 멈추면 못 넘긴 것이 남아 다음에 잇는다."""
    while messages:
        m = messages[0]
        if m.at < since:
            desk.came_late(m)
        elif not desk.takes(m) and m.own.startswith(CALL):
            lines.put(m.conv, functools.partial(L.turn, m, since, state, desk.hand))
        messages.pop(0)


@contextlib.contextmanager
def _only_one() -> Iterator[bool]:
    """지켜보는 손은 하나 — 잠금 파일을 쥐면 참, 이미 쥔 손이 있으면 거짓."""
    with open(G.home() / "watch.lock", "a+b") as f:
        f.seek(0)
        try:
            msvcrt.locking(f.fileno(), msvcrt.LK_NBLCK, 1)
        except OSError:
            yield False
            return
        try:
            yield True
        finally:
            f.seek(0)
            msvcrt.locking(f.fileno(), msvcrt.LK_UNLCK, 1)


def watching() -> bool:
    with _only_one() as free:
        return not free


def start() -> None:
    """떼어 띄운다 — 켜 달라고 한 대화나 작업이 끝나도 산다. 창 없는 파이썬에서 불려도 콘솔 파이썬으로 띄운다: 답하는 AI 의 도구가 이 파이썬으로 뜬다."""
    console = pathlib.Path(sys.executable).with_name("python.exe")
    cmd = [str(console if console.is_file() else sys.executable), "-X", "utf8", "-I", str(pathlib.Path(__file__).resolve().with_name("teams_ai.py")), "watch"]
    failed = start_detached(lambda kw: subprocess.Popen(cmd, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, close_fds=True, **kw))
    if failed is not None:
        raise failed


def from_now() -> float:
    """지금부터의 글만 듣는 때(밀리초) — 이 PC 와 서버의 시계가 어긋난 몫을 둔다."""
    return time.time() * 1000 - 5000


def anew(seconds: float) -> bool:
    """바꿔 떴으면 참 — 하던 일이 있으면 그것을 마친 뒤라 아직 거짓이다."""
    asked = time.time()
    S.save(ANEW, {"asked": asked})
    while time.time() < asked + seconds:
        if S.load(RUNNING, {}).get("started", 0) > asked and watching():
            return True
        time.sleep(0.5)
    return False


def _watch(lines: Lines) -> bool:
    """켠 데가 없어지면 거짓, 바꿔 뜨라는 말을 들어 비켰으면 참."""
    started, state = from_now(), S.load("state.json", {"done": []})
    S.save(RUNNING, {"started": time.time()})
    K.close(G.home())            # 앞 손이 갑자기 끝났으면 그 대화가 남아 있다
    with contextlib.suppress(OSError, T.CacheError):
        shelf.read()             # 처음 푸는 데 오래 걸린다 — 앞글을 봐야 하는 첫 물음이 기다리지 않게 미리 한다
    heard = S.load(HEARD, {}).get("at", 0)
    desk = Desk(state, heard, lambda m: lines.put(m.conv, functools.partial(L.passed, m, state, desk.hand)))
    since = heard if desk.short_gap else started
    new: list[T.Message] = []
    saved, again = 0.0, False
    while not again and S.listening(cfg := S.config()):
        K.sweep(G.home(), S.off_rooms(cfg))
        try:
            looked = time.time()
            new += shelf.heard()
            listen(new, since, state, lines, desk)
            desk.tick()
            if looked - saved > HEARD_EACH_S:
                S.save(HEARD, {"at": (looked - LATE_S) * 1000})
                saved = looked
            again = S.load(ANEW, {}).get("asked", 0) > 0 and lines.quiet() and desk.quiet()      # 가벼운 답이 일감을 넘기고 나서 본다
        except (OSError, T.CacheError, ValueError, IndexError) as e:
            note(f"watch error {type(e).__name__}: {str(e)[:200]}")
            time.sleep(AFTER_ERROR_S)
        time.sleep(POLL_S)
    desk.close(again)
    lines.close()
    return again


def watch() -> int:
    with _only_one() as free:
        if not free:
            return 0
        note("watch start")
        S.save(ANEW, {})
        again = _watch(Lines(note))
        K.close(G.home())
        note("watch anew" if again else "watch stop")
    if again or S.listening(S.config()):      # 멈추는 사이 다시 켜셨다 — 그때는 잠금이 차 있어 새 손이 못 섰다
        start()
    else:
        bot_wake.take_down()
    return 0
