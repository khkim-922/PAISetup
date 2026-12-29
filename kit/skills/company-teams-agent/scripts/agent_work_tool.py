"""업무 모드가 쓸 도구를 고르고 그 명령줄과 띄울 폴더를 짓는다 — 어느 앱이고 어떤 허락 · 모델로 띄우나는 일일 보고가 맡긴 일과 한 자리(``talk_line``)를 따르고, 도구마다 다른 깃발은
``agent_work_claude`` · ``agent_work_copilot`` · ``agent_work_codex`` 가 든다. 띄우지 않는다.

부르는 꼴::

    tool = tool_now()                                # 쓰시는 앱의 도구(모듈) — 못 쓰면 까닭을 든 Failed. Codex 는 방에서 고르실 때만 쓴다
    usable(tool)                                     # 방에서 고르신 앱을 이 PC 에서 띄울 수 있나 — 못 띄우면 까닭을 든 Failed
    cli = program(tool)                              # 그 실행 파일 — 없으면 Failed
    line = talk(tool, cli, session, new, look, source, cwd)      # 대화 한 차례의 명령줄(모델 자리만 비었다). ``look`` 이면 보기만 하고, ``source`` 가 있으면 새 대화를 그것의 복제로 연다
    line = judge(tool, cli, guide)                   # 글 하나(``guide``)대로 말뜻을 가르는 명령줄
    folder_of(value)                                 # 일하는 자리
    tries(tool, cli, model) · env(tool)              # 모델을 대는 인자의 차례 — ``model`` 은 방에서 고르셨거나 창에서 하던 대화의 것, 비면 모델 표 · 자식의 환경
    over(tool, session)                              # 그 대화를 맺었다 — 캐시를 데워 두던 회사 프록시가 그만둔다
"""

from __future__ import annotations

import os
import pathlib
from types import ModuleType

import agent_run as B
import agent_work_claude
import agent_work_codex
import agent_work_copilot
import launch_base as LB  # 일일 보고의 자리는 agent_beside 가 sys.path 에 넣었다
import talk_line as TL
from app_choice import Want
from agent_window_record import AS_WAS
from brief_const import APP_NAMES
from brief_schedule import cli_of, load
from secretary_base import home

TOOLS: dict[str, ModuleType] = {t.NAME: t for t in (agent_work_claude, agent_work_codex, agent_work_copilot)}
CALLER = "company-teams"
UNREAD = "어느 AI 를 쓰기로 했는지 적은 파일을 못 읽었습니다"
GONE = "쓰시기로 한 {app} 를 이 PC 에서 띄울 수 없습니다. 설치 프로그램에서 {app} 를 다시 깔거나, 자리에서 쓰는 AI 를 바꿔 달라고 말씀해 주세요"
NOT_HERE = "{app} 가 이 PC 에 없습니다. 설치 프로그램에서 골라 깔아 주세요"
NONE = "이 PC 에 Claude Code 도 Copilot CLI 도 없습니다. 설치 프로그램에서 골라 깔아 주세요"


def tool_now() -> ModuleType:
    cli, want = TL.choose(home())
    if want.unread:
        raise B.Failed(UNREAD)
    if cli is None or (want.kind and cli.kind != want.kind):        # 쓰시기로 한 앱을 못 띄운다고 다른 앱으로 안 넘긴다 — 누구의 한도로 하는지 모르게 된다
        raise B.Failed(GONE.format(app=APP_NAMES[want.kind]) if want.kind else NONE)
    tool = next(t for t in TOOLS.values() if t.KIND == cli.kind)
    tool.ready()
    return tool


def usable(tool: ModuleType) -> None:
    tool.ready()
    program(tool)


def program(tool: ModuleType) -> LB.Cli:
    if tool is agent_work_codex:                       # 일일 보고가 쓰는 앱이 아니라 그쪽의 찾기에 없다
        return tool.program()
    cli = LB.pick_cli({}, cli_of(load(home())[0]), Want(tool.KIND, True))
    if cli is None:
        raise B.Failed(NOT_HERE.format(app=APP_NAMES[tool.KIND]))
    return cli


def tries(tool: ModuleType, cli: LB.Cli, model: str = "") -> list[list[str]]:
    if model:
        return [[] if model == AS_WAS else tool.model_args(model)]
    return tool.usual(cli)


def talk(tool: ModuleType, cli: LB.Cli, session: str, new: bool, look: bool, source: str, cwd: pathlib.Path) -> LB.Line:
    return tool.talk(cli, session, new, look, source, cwd)


def judge(tool: ModuleType, cli: LB.Cli, guide: pathlib.Path) -> LB.Line:
    return tool.judge(cli, guide)


def env(tool: ModuleType) -> dict[str, str]:
    return tool.env(TL.talk_env(dict(os.environ), tool.KIND, CALLER))


def over(tool: ModuleType, session: str) -> None:
    tool.over(session, env(tool))


def folder_of(value: str) -> pathlib.Path:
    """일하는 자리 — 자리에서 쓰는 작업 폴더(``value``), 없으면 사용자의 홈."""
    given = pathlib.Path(value.strip().strip('"') or ".")
    return given if given.is_absolute() and given.is_dir() else pathlib.Path.home()
