"""PC 를 다시 켜고 로그인하거나 도는 도중에 꺼져도 Teams 에이전트가 스스로 다시 듣게 하는 작업 하나 — 켤 때 걸고, 켠 데가 없어지면 지운다. 작업의 틀과 작업 스케줄러를 부르는 몸은
일일 보고의 ``task_base`` 를 쓰되, 보고의 시계와는 따로 산다 — 보고를 안 쓰는 분도 이것만 쓴다.

부르는 꼴::

    why = hang()             # 작업을 건다 — 걸렸으면 "", 아니면 못 건 까닭
    text = said(why)         # 다시 켠 뒤 저절로 듣나를 사람에게 전할 말
    take_down()              # 지운다 — 없으면 아무 일도 없다
    hung()                   # 걸려 있나
    text = task_xml()        # 걸 정의 — 걸지 않고 볼 때
    first_here()             # 이번 로그온에 처음 깼나 — 참이면 깬 것으로 적는다
    may_revive()             # 꺼진 손을 지금 다시 띄워도 되나 — 참이면 띄운 것으로 적는다
    tell(text)               # 못 다시 켠 까닭을 PC 의 화면에 띄운다 — 사람이 닫을 때까지 선다
"""

from __future__ import annotations

import ctypes
import pathlib
import time
from xml.sax.saxutils import escape

import agent_beside  # noqa: F401 — 일일 보고와 맡기기의 자리를 sys.path 에 넣는다
import agent_settings as S
import teams_graph as G
import task_base as TB
from machine import logon_time

TASK_NAME = r"\company-teams-bot"        # 작업 폴더를 안 짓는다 — 지울 때 빈 폴더가 남는다
DESCRIPTION = "나의 Teams 에이전트 — 로그인할 때와 몇 분마다 깨어, 켜 두었는데 꺼져 있으면 다시 띄운다. 에이전트를 끄면 이 작업도 지워진다"
ENTRY = pathlib.Path(__file__).resolve().with_name("teams_ai.py")
XML = "wake-task.xml"
# 로그인한 뒤의 판은 까닭을 띄운 창이 닫히기를 기다리며 오래 선다 — 그동안에도 되풀이 판이 돌아야 꺼진 손이 살아난다
DEFINITION = TB.DEFINITION.replace("IgnoreNew", "Parallel")
AGAIN_MIN = 5                            # 꺼졌나 보는 간격(분)
SINCE = "2026-01-01T00:00:00"            # 되풀이를 세기 시작하는 때 — 지난 때면 걸자마자 돈다
REVIVE_REST_S = 30 * 60                  # 되살린 손이 이 안에 또 꺼지면 이만큼은 쉰다 — 뜨자마자 꺼지는 손이 끊긴 차례를 몇 분마다 처음부터 다시 하지 않게
WOKE = "wake.json"                       # 로그인한 뒤의 판이 본 로그온 · 마지막으로 되살린 때
LIMIT_MIN = 24 * 60                      # 못 켠 까닭을 띄운 창이 닫히기를 기다리는 끝
TITLE = "나의 Teams 에이전트"
NO_WAKE = "PC 를 다시 켜거나 도중에 꺼지면 저절로 안 켜진다 — 작업 스케줄러가 받지 않았다({why}). 그때는 다시 켜 달라고 하셔야 한다"
WARN = 0x30 | 0x1000 | 0x10000           # MB_ICONWARNING · MB_SYSTEMMODAL(맨 앞) · MB_SETFOREGROUND


def task_xml() -> str:
    user = escape(TB.user_id())
    return DEFINITION.format(description=escape(DESCRIPTION), every=AGAIN_MIN, start=SINCE, user=user, logon_delay=TB.LOGON_DELAY_MIN,
                             limit=LIMIT_MIN, pythonw=escape(str(TB.windowless_python())), arguments=escape(f'-X utf8 -I "{ENTRY}" wake'),
                             workdir=escape(str(pathlib.Path.home())), enabled="true")


def said(why: str) -> str:
    return NO_WAKE.format(why=why) if why else "PC 를 다시 켜고 로그인하면 저절로 다시 듣고, 도중에 꺼져도 몇 분 안에 스스로 다시 켜진다"


def hang() -> str:
    if not S.load(WOKE, {}):                  # 거는 지금은 에이전트를 막 켰거나 바꿔 띄운 때다 — 되풀이 판이 이 로그온을 새것으로 읽어 창을 띄우지 않게
        S.save(WOKE, {"logon": logon_time()})
    path = G.home() / XML
    TB.write_xml(path, task_xml())
    try:
        done = TB.ask(TB.register_command(TASK_NAME, path))
    finally:
        path.unlink(missing_ok=True)
    return "" if done.code == 0 else (done.err or done.out).strip() or f"종료 값 {done.code}"


def take_down() -> None:
    TB.ask(TB.delete_command(TASK_NAME))
    S.save(WOKE, {})


def hung() -> bool:
    return TB.ask(TB.query_command(TASK_NAME)).code == 0


def first_here() -> bool:
    seen, now = S.load(WOKE, {}), logon_time()
    if seen.get("logon") == now:
        return False
    S.save(WOKE, {**seen, "logon": now})
    return True


def may_revive() -> bool:
    seen = S.load(WOKE, {})
    if time.time() - seen.get("revived", 0) < REVIVE_REST_S:
        return False
    S.save(WOKE, {**seen, "revived": time.time()})
    return True


def tell(text: str) -> None:
    ctypes.windll.user32.MessageBoxW(None, text, TITLE, WARN)
