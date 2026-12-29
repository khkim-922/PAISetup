"""작은 모델에 글 하나를 주고 뜻만 가르게 한다 — 도구도 규범도 없는 판이라 받은 글이 무엇을 시키든 안내 글이 정한 몇 줄만 돌아온다.

부르는 꼴::

    said = judged(tools, guide, text)      # ``tools`` 는 물어볼 도구들(앞의 것이 답을 못 하면 다음 것), ``guide`` 는 어떻게 가르나를 든 글의 자리. 아무도 못 답했으면 ""
"""

from __future__ import annotations

import pathlib
from collections.abc import Iterable
from types import ModuleType

import agent_run as B
import agent_work_tool as W
from launch_base import step_down  # 일일 보고의 자리는 agent_skills 가 sys.path 에 넣었다

ASK_S = 30                    # 답을 기다리는 끝(초)


def judged(tools: Iterable[ModuleType], guide: pathlib.Path, text: str) -> str:
    return next(filter(None, (_said_by(tool, guide, text) for tool in tools)), "")


def _said_by(tool: ModuleType, guide: pathlib.Path, text: str) -> str:
    try:
        cli = W.program(tool)
        line, given = W.judge(tool, cli, guide), tool.judge_head(guide) + text
        done, _ = step_down(W.tries(tool, cli), lambda model: B.run(line.with_model(model), given, pathlib.Path.home(), W.env(tool), ASK_S),
                            lambda done: bool(done.returncode) and bool(tool.REFUSED.search(done.stdout + done.stderr)))
    except (B.Failed, OSError):
        return ""
    reader, said = tool.Reader(), None
    for event in B.events(done.stdout):
        said = reader.heard(event).answer or said
    return said or reader.ended(done.returncode).answer or ""
