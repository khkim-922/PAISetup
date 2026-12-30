"""에이전트가 바깥 프로그램 하나를 띄워 쓰는 바탕 — 끝까지 기다리거나, 띄워 둔 채 말을 주고받는다. 시한을 넘기면 그 밑 자식까지 함께 끊는다.

부르는 꼴::

    done = run(cmd, text, cwd=folder, env=child_env(), seconds=30)   # 끝난 결과(종료 값 · 두 출력) — 못 띄우거나 시한을 넘기면 Failed
    with talking(cmd, why, folder, env, seconds) as proc: …           # 두 관으로 말을 주고받는다 — 나갈 때 끊는다. 못 띄우거나 관이 끊기거나 온 말을 못 읽으면 ``why`` 를 든 Failed

``Failed`` 의 글은 채팅방에 그대로 가는 말이다 — 까닭 한 줄만 담고, 고칠 때 볼 자세한 것은 ``detail`` 에 둔다(기록에만 간다).
"""

from __future__ import annotations

import contextlib
import os
import pathlib
import subprocess
import threading
from collections.abc import Iterator
from typing import Any

SQUEEZE_MOST_S = 3 * 60      # 쉬는 대화를 요약하는 끝 — 그동안 그 방에 온 말이 기다린다
CONTEXT_MOST = 200_000        # 대화가 커지는 끝(토큰) — 도구마다 제 손잡이로 이 앞에서 스스로 요약하고 이어 간다. 사용자가 자리에서 여는 창은 그 도구의 설정대로다
KILLED_S = 10        # 끊은 뒤 출력을 거두며 기다리는 끝
TOKENS = ("GH_TOKEN", "GITHUB_TOKEN", "COPILOT_GITHUB_TOKEN")   # 이 값이 있으면 Copilot 이 로그인한 회사 계정 대신 그 토큰의 계정으로 묻는다
DETAIL_CHARS = 200


class Failed(Exception):
    """바깥 프로그램이 일을 못 마쳤다 — 글은 방에 보낼 까닭, ``detail`` 은 기록에 남길 바깥 오류의 끝."""

    def __init__(self, why: str, detail: str = "") -> None:
        super().__init__(why)
        self.detail = " ".join(detail.split())[-DETAIL_CHARS:]


def child_env() -> dict[str, str]:
    """자식에게 줄 환경 — 지금 환경에서 GitHub 토큰을 뺀 것."""
    return {k: v for k, v in os.environ.items() if k.upper() not in TOKENS}


def run(cmd: list[str], text: str, cwd: pathlib.Path, env: dict[str, str], seconds: float) -> subprocess.CompletedProcess[str]:
    """셸 없이 띄워 ``text`` 를 표준 입력으로 주고 끝까지 기다린다. 못 띄우면 ``Failed``, 시한을 넘기면 자식까지 끊고 ``Failed``."""
    try:
        proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, cwd=cwd, env=env,
                                encoding="utf-8", errors="replace", creationflags=subprocess.CREATE_NO_WINDOW)
    except OSError as e:
        raise Failed("프로그램을 띄우지 못했습니다", f"{type(e).__name__} {e}") from None
    try:
        out, err = proc.communicate(text, timeout=seconds)
    except subprocess.TimeoutExpired:
        end_tree(proc)
        raise Failed("프로그램이 시간 안에 끝나지 않았습니다") from None
    return subprocess.CompletedProcess(cmd, proc.returncode, out, err)


@contextlib.contextmanager
def talking(cmd: list[str], why: str, cwd: pathlib.Path, env: dict[str, str], seconds: float, **pipes: Any) -> Iterator[subprocess.Popen[Any]]:
    """``pipes`` 는 관의 글자를 정한다(``encoding`` 따위) — 안 대면 바이트로 오간다."""
    try:
        proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, cwd=cwd, env=env, creationflags=subprocess.CREATE_NO_WINDOW, **pipes)
    except OSError as e:
        raise Failed(why, f"{type(e).__name__} {e}") from None
    late = threading.Timer(seconds, end_tree, (proc,))
    late.start()
    try:
        yield proc
    except (OSError, ValueError) as e:
        raise Failed(why, f"{type(e).__name__} {e}") from None
    finally:
        late.cancel()
        end_tree(proc)


def end_tree(proc: subprocess.Popen[Any]) -> None:
    """프로세스와 그 밑 자식까지 끊고 거둔다."""
    subprocess.run(["taskkill", "/T", "/F", "/PID", str(proc.pid)], capture_output=True, creationflags=subprocess.CREATE_NO_WINDOW)
    try:
        proc.communicate(timeout=KILLED_S)
    except (subprocess.TimeoutExpired, OSError, ValueError):
        proc.kill()
