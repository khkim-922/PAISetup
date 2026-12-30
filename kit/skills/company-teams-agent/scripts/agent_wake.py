"""PC 를 다시 켜고 로그인하면 Teams 에이전트가 스스로 다시 듣게 하는 작업 하나 — 켤 때 걸고, 켠 데가 없어지면 지운다. 작업의 틀과 작업 스케줄러를 부르는 몸은 일일 보고의
``task_base`` 를 쓰되, 보고의 시계와는 따로 산다 — 보고를 안 쓰는 분도 이것만 쓴다.

부르는 꼴::

    why = hang()             # 작업을 건다 — 걸렸으면 "", 아니면 못 건 까닭
    text = said(why)         # 다시 켠 뒤 저절로 듣나를 사람에게 전할 말
    take_down()              # 지운다 — 없으면 아무 일도 없다
    hung()                   # 걸려 있나
    text = task_xml()        # 걸 정의 — 걸지 않고 볼 때
    tell(text)               # 못 다시 켠 까닭을 PC 의 화면에 띄운다 — 사람이 닫을 때까지 선다
"""

from __future__ import annotations

import ctypes
import pathlib
from xml.sax.saxutils import escape

import agent_beside  # noqa: F401 — 일일 보고의 자리를 sys.path 에 넣는다
import teams_graph as G
import task_base as TB
from clock_task import CLOCK_DEFINITION, LOGON_TRIGGER

TASK_NAME = r"\company-teams-bot"        # 작업 폴더를 안 짓는다 — 지울 때 빈 폴더가 남는다
DESCRIPTION = "나의 Teams 에이전트 — 로그인하면 켜 두었던 에이전트를 다시 띄운다. 에이전트를 끄면 이 작업도 지워진다"
ENTRY = pathlib.Path(__file__).resolve().with_name("teams_ai.py")
XML = "wake-task.xml"
LIMIT_MIN = 24 * 60                      # 못 켠 까닭을 띄운 창이 닫히기를 기다리는 끝
TITLE = "나의 Teams 에이전트"
NO_WAKE = "PC 를 다시 켜면 저절로 안 켜진다 — 작업 스케줄러가 받지 않았다({why}). 그때는 다시 켜 달라고 하셔야 한다"
WARN = 0x30 | 0x1000 | 0x10000           # MB_ICONWARNING · MB_SYSTEMMODAL(맨 앞) · MB_SETFOREGROUND


def task_xml() -> str:
    user = escape(TB.user_id())
    return CLOCK_DEFINITION.format(description=escape(DESCRIPTION), triggers=LOGON_TRIGGER.format(user=user, logon_delay=TB.LOGON_DELAY_MIN), user=user,
                                   limit=LIMIT_MIN, pythonw=escape(str(TB.windowless_python())), arguments=escape(f'-X utf8 -I "{ENTRY}" wake'),
                                   workdir=escape(str(pathlib.Path.home())), enabled="true")


def said(why: str) -> str:
    return NO_WAKE.format(why=why) if why else "PC 를 다시 켜고 로그인하면 저절로 다시 듣는다"


def hang() -> str:
    path = G.home() / XML
    TB.write_xml(path, task_xml())
    try:
        done = TB.ask(TB.register_command(TASK_NAME, path))
    finally:
        path.unlink(missing_ok=True)
    return "" if done.code == 0 else (done.err or done.out).strip() or f"종료 값 {done.code}"


def take_down() -> None:
    TB.ask(TB.delete_command(TASK_NAME))


def hung() -> bool:
    return TB.ask(TB.query_command(TASK_NAME)).code == 0


def tell(text: str) -> None:
    ctypes.windll.user32.MessageBoxW(None, text, TITLE, WARN)
