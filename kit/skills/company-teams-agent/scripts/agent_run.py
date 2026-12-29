"""에이전트가 바깥 프로그램 하나를 부르는 바탕 — 답하는 AI 의 명령줄과 회사 손이 함께 쓴다. 시한을 넘기면 그 밑 자식까지 함께 끊는다.

부르는 꼴::

    done = run(cmd, text, cwd=folder, env=child_env(), seconds=ASK_S)   # 끝난 결과(종료 값 · 두 출력) — 못 띄우거나 시한을 넘기면 Failed
    answer = Answer(text, model, session, used, size)                      # 명령줄 하나가 낸 답과 그 대화가 지금까지 쓴 토큰

``Failed`` 의 글은 채팅방에 그대로 가는 말이다 — 까닭 한 줄만 담고, 고칠 때 볼 자세한 것은 ``detail`` 에 둔다(기록에만 간다).
"""

from __future__ import annotations

import json
import os
import pathlib
import re
import subprocess
from dataclasses import astuple, dataclass
from typing import Any

ASK_S = 7 * 60       # 물음 하나의 시한 — 가장 느린 회사 손 한 번(일일 보고의 손 시한)에 웹 몇 번과 정리할 틈을 더한 것이다
SQUEEZE_MOST_S = 3 * 60      # 쉬는 대화를 요약하는 끝 — 그동안 그 방에 온 말이 기다린다
CONTEXT_MOST = 200_000        # 업무 모드의 대화가 커지는 끝(토큰) — 도구마다 제 손잡이로 이 앞에서 스스로 요약하고 이어 간다. 사용자가 자리에서 여는 창은 그 도구의 설정대로다
KILLED_S = 10        # 끊은 뒤 출력을 거두며 기다리는 끝
TOKENS = ("GH_TOKEN", "GITHUB_TOKEN", "COPILOT_GITHUB_TOKEN")   # 이 값이 있으면 Copilot 이 로그인한 회사 계정 대신 그 토큰의 계정으로 묻는다
DETAIL_CHARS = 200


class Failed(Exception):
    """AI 에 못 물었다 — 글은 방에 보낼 까닭, ``detail`` 은 기록에 남길 바깥 오류의 끝."""

    def __init__(self, why: str, detail: str = "") -> None:
        super().__init__(why)
        self.detail = " ".join(detail.split())[-DETAIL_CHARS:]


class Unclear(Failed):
    """까닭을 모르는 실패 — 이은 대화라면 세션 기록이 사라졌거나 깨진 것일 수 있어 새 대화로 다시 물어 볼 만하다."""


@dataclass(frozen=True)
class Used:
    """쓴 토큰 — 들어간 것 · 그 가운데 캐시에서 읽은 것 · 나온 것."""
    input: int = 0
    cached: int = 0
    output: int = 0

    def __sub__(self, before: Used) -> Used:
        return Used(*(max(a - b, 0) for a, b in zip(astuple(self), astuple(before))))


@dataclass(frozen=True)
class Answer:
    """명령줄 한 번의 답 — ``session`` 은 이어 물을 때 댈 번호, ``used`` 는 그 대화가 처음부터 쓴 합, ``size`` 는 모델을 한 번 부를 때 들어간
    토큰. 토큰을 못 읽었으면 ``used`` 가 None 이고 ``size`` 는 0 이다."""
    text: str
    model: str
    session: str
    used: Used | None = None
    size: int = 0


def child_env(**more: str) -> dict[str, str]:
    """자식에게 줄 환경 — 지금 환경에서 GitHub 토큰을 빼고 받은 값을 더한다."""
    return {**{k: v for k, v in os.environ.items() if k.upper() not in TOKENS}, **more}


def run(cmd: list[str], text: str, cwd: pathlib.Path, env: dict[str, str], seconds: float) -> subprocess.CompletedProcess[str]:
    """셸 없이 띄워 ``text`` 를 표준 입력으로 주고 끝까지 기다린다. 못 띄우면 ``Failed``, 시한을 넘기면 자식까지 끊고 ``Failed``."""
    try:
        proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, cwd=cwd, env=env,
                                encoding="utf-8", errors="replace", creationflags=subprocess.CREATE_NO_WINDOW)
    except OSError as e:
        raise Failed("답할 프로그램을 띄우지 못했습니다", f"{type(e).__name__} {e}") from None
    try:
        out, err = proc.communicate(text, timeout=seconds)
    except subprocess.TimeoutExpired:
        end_tree(proc)
        raise Failed("시간 안에 답을 못 냈습니다. 조금 좁혀서 다시 물어봐 주세요") from None
    return subprocess.CompletedProcess(cmd, proc.returncode, out, err)


def end_tree(proc: subprocess.Popen[str]) -> None:
    """프로세스와 그 밑 자식까지 끊고 거둔다."""
    subprocess.run(["taskkill", "/T", "/F", "/PID", str(proc.pid)], capture_output=True, creationflags=subprocess.CREATE_NO_WINDOW)
    try:
        proc.communicate(timeout=KILLED_S)
    except (subprocess.TimeoutExpired, OSError, ValueError):
        proc.kill()


def events(out: str) -> list[dict[str, Any]]:
    """명령줄이 한 줄에 하나씩 내는 JSON 사건들 — JSON 이 아닌 줄은 지나친다."""
    got = []
    for line in out.splitlines():
        try:
            event = json.loads(line)
        except ValueError:
            continue
        if isinstance(event, dict):
            got.append(event)
    return got


def refused(reasons: tuple[tuple[re.Pattern[str], str], ...], told: str) -> Failed:
    """바깥 오류의 글을 방에 보낼 까닭으로 — 아는 까닭이 없으면 ``Unclear`` 다."""
    known = next((why for seen, why in reasons if seen.search(told)), "")
    return Failed(known, told) if known else Unclear("지금은 답을 만들지 못했습니다", told)
