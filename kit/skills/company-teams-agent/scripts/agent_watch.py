"""지켜보는 손 — 새 글을 2 초마다 보고 파견들의 자리(``dispatch_desk``)에 넘긴다. 회의의 손들(``dispatch_minutes`` · ``dispatch_record`` · ``dispatch_early``)과 1:1 방을 여는 손도 판마다 한 번 부른다 — 볼 것은 저마다 읽는다. PC 에 하나만 선다.

부르는 꼴::

    watch()                 # 켠 데가 없어질 때까지 돈다 — PC 에 하나만 선다
    start()                 # 그 손을 따로 띄운다
    started() · stands()    # 안 돌면 띄우고 · 띄운 손이 서기를 기다리고 — 도는지를 낸다
    watching()              # 지금 도나 · on() 은 켜 두었나 · wanted() 는 돌아야 하나 — 켜 두고 이름과 아이콘까지 등록했을 때다
    anew(seconds)           # 도는 손에게 하던 일을 마치는 대로 새 판으로 바꿔 뜨라고 한다 — 방마다의 설정과 파견이 그대로 이어진다
    step_aside()            # 등록하지 않은 에이전트의 손을 멈추고 까닭을 켠 사람에게 알린다
    replace(seconds)        # anew 를 그만큼 기다려 주고, 그래도 안 비키면 옛 손을 끊고 새 판을 띄운다 — spare 면 답을 만드는 중에는 안 끊는다
"""

from __future__ import annotations

import contextlib
import os
import pathlib
import signal
import subprocess
import sys
import time
import traceback
from collections.abc import Callable

import agent_home
import agent_intro as N
import agent_settings as S
import agent_wake
import dispatch_book as B
import dispatch_carry
import dispatch_hub
import dispatch_minutes_book as MB
import dispatch_shift
import teams_cache as T
import teams_rooms as R
import teams_web
from agent_settings import note
from agent_voice import Voice, last_at
from dispatch_desk import Desk
from dispatch_early import Early
from dispatch_minutes import Minutes
from dispatch_record import Recorder
from dispatch_sheet import WORKING
from detach import start_detached  # 일일 보고의 자리는 agent_beside 가 sys.path 에 넣었다
from teams_shelf import shelf

START_S = 10                # 띄운 손이 서기를 기다리는 끝
POLL_S = 2                  # 새 글을 보는 틈
AFTER_ERROR_S = 15
WRONG = (OSError, T.CacheError, ValueError, LookupError)      # 글 하나 · 잠긴 파일 하나로 지켜보기를 끝내지 않는다
HEARD_EACH_S = 20           # 어디까지 들었나를 적는 틈
LATE_S = 60                 # 휴대폰에서 적은 글이 이 PC 의 앱에 닿기까지 늦는 몫 — 다시 뜬 손이 이만큼 앞에서부터 본다(이미 들은 글은 안 듣는다)
RUNNING, ANEW = "watch.json", "anew.json"      # 도는 손이 뜬 때 · 바꿔 뜨라고 한 때
TOLD = "parked.json"         # 등록을 안 해 멈춰 있다고 알렸나
PARKED = ("에이전트는 이름과 아이콘을 회사 Teams 에 등록해야 일합니다. 아직 등록하지 않으셔서 지금은 멈춰 있습니다. PC 의 AI 에게 「에이전트 이름과 아이콘 붙여 줘」라고 하시면 다시 켜집니다. "
          "정해 두신 것과 방에 보낸 에이전트는 그대로 있습니다.")
LOCK = "watch.lock"          # 지켜보는 손은 하나다
STEP_IN_S = 0.2              # 비킨 자리를 이어받으려 보는 틈 — 비킨 손이 제 폴더에서 띄우는 판은 싣는 데 이보다 오래 걸려, 기다리던 판이 먼저 선다


def on() -> bool:
    """들을 데가 있나 — 켠 방이나, 제 이름으로 등록해 일하는 파견이 하나라도 있다."""
    return S.listening(S.config()) or any(x.bot and x.state == WORKING for x in B.every())


def wanted() -> bool:
    return on() and agent_home.registered()


def watching() -> bool:
    with S.only_one(LOCK) as free:
        return not free


def start() -> None:
    """떼어 띄운다 — 켜 달라고 한 대화나 작업이 끝나도 산다. 창 없는 파이썬에서 불려도 콘솔 파이썬으로 띄운다: 창 없는 파이썬이 띄운 콘솔 프로그램(git · 앱의 명령줄)은 저마다 새 창을 연다."""
    console = pathlib.Path(sys.executable).with_name("python.exe")
    cmd = [str(console if console.is_file() else sys.executable), "-X", "utf8", "-I", str(pathlib.Path(__file__).resolve().with_name("teams_ai.py")), "watch"]
    failed = start_detached(lambda kw: subprocess.Popen(cmd, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, close_fds=True,
                                                        cwd=pathlib.Path.home(), **kw))      # 떠 있는 동안 쥐는 폴더다 — 스킬 폴더면 설치와 걷어내기가 못 지운다
    if failed is not None:
        raise failed


def started() -> bool:
    """손이 안 돌면 띄우고, 도는지를 낸다."""
    if not watching():
        start()
    return stands()


def stands() -> bool:
    """띄운 손이 서기를 기다리고, 섰는지를 낸다."""
    end = time.monotonic() + START_S
    while not (alive := watching()) and time.monotonic() < end:
        time.sleep(0.5)
    return alive


def _from_now() -> float:
    """지금부터의 글만 듣는 때(밀리초) — 이 PC 와 서버의 시계가 어긋난 몫을 둔다."""
    return time.time() * 1000 - 5000


def anew(seconds: float) -> bool:
    """바꿔 떴으면 참 — 하던 일이 있으면 그것을 마친 뒤라 아직 거짓이다. 이어받을 판은 여기서 띄워 둔다: 도는 손은 제가 뜬 폴더의 코드밖에 못 띄우고, 새 판이 다른 폴더에 놓였으면
    거기에는 이제 아무것도 없다."""
    asked = time.time()
    S.save(ANEW, {"asked": asked})
    start()
    while time.time() < asked + seconds:
        if S.load(RUNNING, {}).get("started", 0) > asked and watching():
            return True
        time.sleep(0.5)
    return False


def step_aside() -> None:
    """등록하지 않은 에이전트의 손을 비키게 한다 — 이어받는 판이 켠 사람에게 까닭을 알리고(``_parked``) 끝난다. 기다리지 않는다."""
    S.save(ANEW, {"asked": time.time()})
    start()


def _answering() -> bool:
    """파견의 차례가 돌거나 회의록을 짓는 중인가 — 못 올리고 든 파견의 글은 아니다(장부에 남아 새 판이 올린다)."""
    made = MB.rows(MB.MADE)
    return any(B.State.of(x.id).running for x in B.every()) or any(
        ask["state"] == MB.YES and made.get(key, {}).get("state") == MB.BUILDING for key, ask in MB.rows(MB.ASKS).items())


def replace(seconds: float, spare: bool = False) -> bool:
    """새 판이 섰으면 참. 옛 손이 ``seconds`` 안에 안 비키면 그 프로세스만 끊는다 — 도던 대화는 Job 에 묶여 함께 끝나고, 장부에 도는 중으로 남은 차례를 새 판이
    끊겼다는 말과 함께 처음부터 다시 한다(``Batch.cut``). 파견의 글이 아닌, 들고 기다리던 못 올린 글은 잃는다. 그 사이 다른 판이 섰거나, 웹 Teams 를
    누르는 중이거나(끊으면 Edge 가 주인 없이 남아 새 판을 막는다), 제 id 를 안 적는 옛 판이거나, ``spare`` 인데 답을 만드는 중이면 안 끊고 거짓이다."""
    old = S.load(RUNNING, {})
    if anew(seconds):
        return True
    pid = old.get("pid")
    if not pid or S.load(RUNNING, {}) != old or not watching() or teams_web.busy() or spare and _answering():
        return False
    with contextlib.suppress(OSError):
        os.kill(pid, signal.SIGTERM)      # 윈도에서는 TerminateProcess 다. 딸린 것까지(/T) 끊지 않는다 — 대화가 연 창도 그 밑에 선다
    note("watch cut")
    return anew(seconds)


def _parked() -> bool:
    """켜 두었지만 등록하지 않은 에이전트는 듣지 않는다 — 왜 조용한지 「나에게 채팅」에 한 번만 알리고 끝난다. 설정과 파견은 그대로 둔다."""
    if on() and not S.load(TOLD, {}):
        voice = Voice()
        voice.say(R.SELF_CHAT, PARKED, went=lambda ids, wrong: S.save(TOLD, {"at": time.time()}) if last_at(ids, wrong) else None)
        voice.close()
    S.save(B.HEARD, {})                              # 등록한 뒤에 그 사이의 글에 답하지 않는다
    return False


def _greet(desk: Desk) -> bool:
    """켠 사람과의 1:1 방에 처음 인사한다 — 할 인사가 있었으면 참. 못 올렸으면 다음에 뜰 때 다시 한다."""
    if hello := N.hello():
        conv = agent_home.home()
        desk.tell(hello, lambda ids, _wrong: N.met("", conv) if ids else None)
    return bool(hello)


def _missed(since: float) -> list[T.Message]:
    """꺼져 있던 동안의 글. 처음 푸는 데 오래 걸린다 — 첫 물음이 기다리지 않게 미리 하는 몫이기도 하다."""
    with contextlib.suppress(OSError, T.CacheError):
        return [m for m in shelf.read().messages if m.at >= since]
    return []


def _apart(tick: Callable[[], None]) -> None:
    """1:1 방을 여는 손과 회의의 손들은 서로도 채팅의 답도 안 막는다 — 하나가 틀어져도 나머지는 돈다."""
    try:
        tick()
    except WRONG as e:
        note(f"watch error {type(e).__name__}: {str(e)[:200]}")


def _may_go(*hands: Desk | Minutes | Recorder | Early) -> bool:
    """바꿔 뜨라고 했고 하던 일이 없나 — 글을 못 읽는 동안에도 묻는다: 그때 안 비키면 고친 새 판이 못 선다."""
    with contextlib.suppress(*WRONG):
        return _asked() > 0 and all(hand.quiet() for hand in hands)
    return False


def _watch() -> bool:
    """켠 데가 없어지면 거짓, 바꿔 뜨라는 말을 들어 비켰으면 참."""
    heard = S.load(B.HEARD, {}).get("at", 0)
    since = heard or _from_now()
    if not heard:                                  # 껐다 켰다 — 그때 밀린 것은 이제 할 일이 아니다
        for sheet in B.every():
            B.forget(sheet.id)
    dispatch_hub.settle()
    dispatch_carry.carried()
    dispatch_carry.placed()
    dispatch_shift.edition()
    S.save(RUNNING, {"started": time.time(), "pid": os.getpid()})
    desk, minutes, recorder, early, opener = Desk(S.load("state.json", {"done": []})), Minutes(), Recorder(), Early(), agent_home.Opener()
    new, saved, again, greeted = _missed(since), 0.0, False, False
    while not again and wanted():
        try:
            looked = time.time()
            new += [m for m in shelf.heard() if m.at >= since]
            while new:                             # 파일이 잠겨 도중에 멈추면 못 넘긴 것이 남아 다음에 잇는다
                desk.takes(new[0])
                new.pop(0)
            desk.tick()
            for tick in (opener.tick, minutes.tick, recorder.tick, lambda: early.tick(recorder.meetings)):
                _apart(tick)
            greeted = greeted or _greet(desk)      # 1:1 방은 도는 동안에도 생긴다
            if looked - saved > HEARD_EACH_S:
                S.save(B.HEARD, {"at": (looked - LATE_S) * 1000})
                saved = looked
        except WRONG as e:
            note(f"watch error {type(e).__name__}: {str(e)[:200]}")
            time.sleep(AFTER_ERROR_S)
        again = _may_go(desk, minutes, recorder, early)
        time.sleep(POLL_S)
    desk.close(again)
    minutes.close(again)
    recorder.close()
    early.close()
    if not again:
        S.save(B.HEARD, {})                          # 껐다 다시 켜면 그 사이의 글은 안 듣는다
    return again


def _asked() -> float:
    """바꿔 뜨라고 한 때 — 그런 말이 없거나 이미 바꿔 떴으면 0 이다."""
    return S.load(ANEW, {}).get("asked", 0)


def _why(e: Exception) -> str:
    """무엇이 어디서 났나 — 가장 안쪽 세 자리."""
    at = " < ".join(f"{pathlib.Path(f.filename).name}:{f.lineno}" for f in reversed(traceback.extract_tb(e.__traceback__)[-3:]))
    return f"{type(e).__name__}: {str(e)[:200]} ({at})"


def _turn() -> bool | None:
    """자리를 잡아 한 판을 돈다 — 바꿔 뜨려 비켰으면 참, 켠 데가 없어졌으면 거짓, 다른 손이 돌고 있으면 ``None``. 도중에 죽으면 까닭을 기록에 남긴다 — 창도 출력도 없는 손이라 거기밖에 안 남는다."""
    with S.only_one(LOCK) as free:
        if not free:
            return None
        note("watch start")
        S.save(ANEW, {})
        try:
            again = _watch() if agent_home.registered() else _parked()
        except Exception as e:
            note(f"watch died {_why(e)}")
            raise
        note("watch anew" if again else "watch stop")
        return again


def watch() -> int:
    """다른 손이 돌고 있으면 그냥 끝난다. 바꿔 뜨라는 말이 서 있으면 그 손이 하던 일을 마치고 비킬 때까지 기다린다 — 그 사이 다시 바꿔 뜨라고 했으면 나중 판이 기다린다."""
    asked = _asked()
    while (again := _turn()) is None:
        time.sleep(STEP_IN_S)
        if not asked or _asked() != asked or not on():
            return 0
    if again or wanted():      # 멈추는 사이 다시 켜셨다 — 그때는 잠금이 차 있어 새 손이 못 섰다
        start()
    else:
        agent_wake.take_down()
    return 0
