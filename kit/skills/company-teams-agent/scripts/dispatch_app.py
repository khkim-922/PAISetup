"""파견의 대화가 쓸 앱을 고르고 그것을 띄울 때 댈 것을 낸다 — 어느 앱이고 어떤 모델로 띄우나는 일일 보고가 맡긴 일과 한 자리(``talk_line``)를 따르고, 앱마다 다른 깃발은
``dispatch_claude`` · ``dispatch_copilot`` · ``dispatch_codex`` 가 든다. 띄우지 않는다.

부르는 꼴::

    tool = tool_now()                                # 쓰시는 앱의 도구(모듈) — 못 쓰면 까닭을 든 Failed. Codex 는 파견서가 댈 때만 쓴다
    usable(tool)                                     # 파견서가 댄 앱을 이 PC 에서 띄울 수 있나 — 못 띄우면 까닭을 든 Failed
    cli = program(tool)                              # 그 실행 파일 — 없으면 Failed
    tries(tool, cli, model, effort) · env(tool)      # 모델과 노력 정도를 대는 인자의 차례 — ``model`` 이 비면 모델 표 · 자식의 환경
    over(tool, session)                              # 그 대화를 맺었다 — 캐시를 데워 두던 회사 프록시가 그만둔다
"""

from __future__ import annotations

import os
from types import ModuleType

import agent_run as B
import dispatch_claude
import dispatch_codex
import dispatch_copilot
import launch_base as LB  # 일일 보고의 자리는 agent_beside 가 sys.path 에 넣었다
import talk_line as TL
from app_choice import Want
from brief_const import APP_NAMES
from brief_schedule import cli_of, load
from secretary_base import home

TOOLS: dict[str, ModuleType] = {t.NAME: t for t in (dispatch_claude, dispatch_codex, dispatch_copilot)}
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
    if tool is dispatch_codex:                       # 일일 보고가 쓰는 앱이 아니라 그쪽의 찾기에 없다
        return tool.program()
    cli = LB.pick_cli({}, cli_of(load(home())[0]), Want(tool.KIND, True))
    if cli is None:
        raise B.Failed(NOT_HERE.format(app=APP_NAMES[tool.KIND]))
    return cli


def tries(tool: ModuleType, cli: LB.Cli, model: str, effort: str = "") -> list[list[str]]:
    models = tool.usual(cli) if not model else [tool.model_args(model)]
    return [[*args, *tool.effort_args(effort, args)] for args in models] if effort else models


def env(tool: ModuleType) -> dict[str, str]:
    return tool.env(TL.talk_env(dict(os.environ), tool.KIND, CALLER))


def over(tool: ModuleType, session: str) -> None:
    tool.over(session, env(tool))
