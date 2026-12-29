"""지켜보는 손 — 새 글을 2 초마다 보고, 업무 모드의 말은 ``agent_work`` 에, 에이전트를 부른 나머지 글은 그 방의 줄에, 모든 글은 자유대화(``agent_mingle``)에 넘긴다(로그인이 끊긴 것처럼 아무도 안 불러도 알릴 일은 늘 도는 이 손에 단다). 답하지는 않는다 — 한 방의 긴 답이 다른 방의 말을 못 듣게 하지 않는다.

부르는 꼴::

    watch()                 # 켠 데가 없어질 때까지 돈다 — PC 에 하나만 선다
    start()                 # 그 손을 따로 띄운다
    watching()              # 지금 도나 · wanted() 는 돌아야 하나
    anew(seconds)           # 도는 손에게 하던 일을 마치는 대로 새 판으로 바꿔 뜨라고 한다 — 방마다의 설정과 업무 모드가 그대로 이어진다
    from_now()              # 지금부터의 글만 듣는 때
"""

from __future__ import annotations

import contextlib
import functools
import pathlib
import subprocess
import sys
import time

import agent_clerk_book as B
import agent_home
import agent_intro as N
import agent_light as L
import agent_settings as S
import agent_talk as K
import agent_wake
import teams_bot
import teams_cache as T
import teams_graph as G
from agent_lines import Lines
from agent_marks import CALL
from agent_mingle import Mingle
from agent_settings import note
from agent_work import Desk, tidied
from detach import start_detached  # 일일 보고의 자리는 agent_beside 가 sys.path 에 넣었다
from teams_shelf import shelf

POLL_S = 2                  # 새 글을 보는 틈
AFTER_ERROR_S = 15
HEARD_EACH_S = 20           # 어디까지 들었나를 적는 틈
LATE_S = 60                 # 휴대폰에서 적은 글이 이 PC 의 앱에 닿기까지 늦는 몫 — 다시 뜬 손이 이만큼 앞에서부터 본다(이미 들은 글은 안 듣는다)
HEARD, RUNNING, ANEW = "heard.json", "watch.json", "anew.json"      # 어디까지 들었나 · 도는 손이 뜬 때 · 바꿔 뜨라고 한 때
TOLD = "register.json"       # 등록하시라고 알렸나
UNREGISTERED = "저는 아직 이름과 아이콘을 회사 Teams 에 등록하지 않아 켜신 분의 이름으로 말하고 있습니다. PC 의 AI 에게 「에이전트 이름과 아이콘 붙여 줘」라고 하시면 다음부터 제 이름으로 말합니다."
LOCK = "watch.lock"          # 지켜보는 손은 하나다
STEP_IN_S = 0.2              # 비킨 자리를 이어받으려 보는 틈 — 비킨 손이 제 폴더에서 띄우는 판은 싣는 데 이보다 오래 걸려, 기다리던 판이 먼저 선다


def listen(messages: list[T.Message], since: float, state: dict, lines: Lines, desk: Desk) -> None:
    """업무 모드의 말은 그쪽에 넘기고, 에이전트를 부른 듯한 나머지 글은 그 방의 줄에 세운다 — 답할 물음인가 · 이미 답한 글인가는 제 차례에 가른다. 넘긴 글은
    ``messages`` 에서 뺀다 — 파일이 잠겨 도중에 멈추면 못 넘긴 것이 남아 다음에 잇는다."""
    while messages:
        m = tidied(messages[0])
        if m.at < since:
            desk.came_late(m)
        elif not desk.takes(m) and CALL in m.own:
            lines.put(m.conv, functools.partial(_answer, m, since, state, desk))
        messages.pop(0)


def _answer(m: T.Message, since: float, state: dict, desk: Desk) -> None:
    """줄에서 기다리는 사이 앞의 말로 업무 모드가 방을 맡았으면 그쪽에 하는 말이다."""
    if not desk.takes_now(m):
        L.turn(m, since, state, desk.hand)


def wanted() -> bool:
    """들을 데가 있나 — 비서를 켠 방이나 일하는 전용 에이전트가 하나라도 있으면 돈다."""
    return S.listening(S.config()) or B.working()


def watching() -> bool:
    with S.only_one(LOCK) as free:
        return not free


def start() -> None:
    """떼어 띄운다 — 켜 달라고 한 대화나 작업이 끝나도 산다. 창 없는 파이썬에서 불려도 콘솔 파이썬으로 띄운다: 답하는 AI 의 도구가 이 파이썬으로 뜬다."""
    console = pathlib.Path(sys.executable).with_name("python.exe")
    cmd = [str(console if console.is_file() else sys.executable), "-X", "utf8", "-I", str(pathlib.Path(__file__).resolve().with_name("teams_ai.py")), "watch"]
    failed = start_detached(lambda kw: subprocess.Popen(cmd, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, close_fds=True,
                                                        cwd=pathlib.Path.home(), **kw))      # 떠 있는 동안 쥐는 폴더다 — 스킬 폴더면 설치와 걷어내기가 못 지운다
    if failed is not None:
        raise failed


def from_now() -> float:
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


def _ask_to_register(desk: Desk) -> None:
    """이름과 아이콘을 아직 등록하지 않은 에이전트는 켠 사람의 이름으로 말한다 — 등록하시라고 한 번만 알린다."""
    if S.named(S.config()) and not teams_bot.face_name("") and not S.load(TOLD, {}):
        desk.tell(UNREGISTERED)
        S.save(TOLD, {"at": time.time()})


def _greet(desk: Desk) -> bool:
    """켠 사람과의 1:1 방에 처음 인사한다 — 할 인사가 있었으면 참. 못 올렸으면 다음에 뜰 때 다시 한다."""
    if hello := N.hello():
        conv = agent_home.home()
        desk.tell(hello, lambda ids, _wrong: N.met("", conv) if ids else None)
    return bool(hello)


def _watch(lines: Lines) -> bool:
    """켠 데가 없어지면 거짓, 바꿔 뜨라는 말을 들어 비켰으면 참."""
    started, state = from_now(), S.load("state.json", {"done": []})
    S.save(RUNNING, {"started": time.time()})
    K.close(G.home())            # 앞 손이 갑자기 끝났으면 그 대화가 남아 있다
    with contextlib.suppress(OSError, T.CacheError):
        shelf.read()             # 처음 푸는 데 오래 걸린다 — 앞글을 봐야 하는 첫 물음이 기다리지 않게 미리 한다
    agent_home.settle()
    heard = S.load(HEARD, {}).get("at", 0)
    desk = Desk(state, heard, lambda m: lines.put(m.conv, functools.partial(L.passed, m, state, desk.hand)))
    since = heard if desk.short_gap else started
    _ask_to_register(desk)
    mingle, greeted = Mingle(lines), False
    new: list[T.Message] = []
    saved, again = 0.0, False
    while not again and wanted():
        cfg = S.config()
        K.sweep(G.home(), S.off_rooms(cfg))
        for conv in K.resting(G.home()):
            if not lines.busy(conv):
                lines.put(conv, functools.partial(K.squeeze, G.home(), note, conv))
        try:
            looked = time.time()
            came = shelf.heard()
            new += came
            mingle.hears(came)
            listen(new, since, state, lines, desk)
            desk.tick()
            mingle.tick(cfg)
            greeted = greeted or _greet(desk)      # 1:1 방은 도는 동안에 등록하셔도 생긴다
            if looked - saved > HEARD_EACH_S:
                S.save(HEARD, {"at": (looked - LATE_S) * 1000})
                saved = looked
            again = _asked() > 0 and lines.quiet() and desk.quiet()      # 가벼운 답이 일감을 넘기고 나서 본다
        except (OSError, T.CacheError, ValueError, IndexError) as e:
            note(f"watch error {type(e).__name__}: {str(e)[:200]}")
            time.sleep(AFTER_ERROR_S)
        time.sleep(POLL_S)
    desk.close(again)
    lines.close()
    return again


def _asked() -> float:
    """바꿔 뜨라고 한 때 — 그런 말이 없거나 이미 바꿔 떴으면 0 이다."""
    return S.load(ANEW, {}).get("asked", 0)


def _turn() -> bool | None:
    """자리를 잡아 한 판을 돈다 — 바꿔 뜨려 비켰으면 참, 켠 데가 없어졌으면 거짓, 다른 손이 돌고 있으면 ``None``."""
    with S.only_one(LOCK) as free:
        if not free:
            return None
        note("watch start")
        S.save(ANEW, {})
        again = _watch(Lines(note))
        K.close(G.home())
        note("watch anew" if again else "watch stop")
        return again


def watch() -> int:
    """다른 손이 돌고 있으면 그냥 끝난다. 바꿔 뜨라는 말이 서 있으면 그 손이 하던 일을 마치고 비킬 때까지 기다린다 — 그 사이 다시 바꿔 뜨라고 했으면 나중 판이 기다린다."""
    asked = _asked()
    while (again := _turn()) is None:
        time.sleep(STEP_IN_S)
        if not asked or _asked() != asked or not wanted():
            return 0
    if again or wanted():      # 멈추는 사이 다시 켜셨다 — 그때는 잠금이 차 있어 새 손이 못 섰다
        start()
    else:
        agent_wake.take_down()
    return 0
