"""Copilot CLI 에 대화의 기록을 두고 한 가지를 묻거나 시킨다 — SDK 가 쓰는 공식 길(``--headless --stdio``, JSON-RPC)로 잠깐 띄워 답을 받고 끈다.

    got = ask("sessions.checkInUse", {"sessionIds": […]})      # 그 답(``result``) — 못 띄우거나 거절하면 Failed
    session = fork(session)                                    # 그 대화를 복제한 새 번호 — 원래 기록의 말은 그대로다
    squeeze(session, env, model)                                      # 그 대화를 요약해 둔다 — 못 하면 Failed. 이것만 모델을 부른다. ``env`` 의 ``COPILOT_HOME`` 이 그 대화가 사는 홈이다

이 이름들은 Copilot 이 「시험 중」이라 적어 둔 것이라(1.0.129 의 ``api.schema.json``) 판이 바뀌면 없어질 수 있다 — 그때는 못 한다고 말한다.
"""

from __future__ import annotations

import json
import pathlib
import subprocess
import threading
from typing import Any, BinaryIO

import agent_run as B
from agent_copilot import command

FLAGS = ("--headless", "--no-auto-update", "--stdio")
ANSWER_S = 60      # Copilot 의 답 하나를 기다리는 끝
CANNOT = "이 PC 의 Copilot 이 그 대화를 다루지 못했습니다"


def ask(method: str, given: dict[str, Any]) -> dict[str, Any]:
    return _asked([(method, given)], B.child_env(), ANSWER_S)[0]


def _asked(steps: list[tuple[str, dict[str, Any]]], env: dict[str, str], seconds: float) -> list[dict[str, Any]]:
    """한 번 띄워 차례로 시키고 그 답들을 낸다 — 하나라도 거절하면 Failed."""
    try:
        proc = subprocess.Popen([*command(), *FLAGS], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, cwd=pathlib.Path.home(), env=env,
                                creationflags=subprocess.CREATE_NO_WINDOW)
    except OSError as e:
        raise B.Failed(CANNOT, f"{type(e).__name__} {e}") from None
    late = threading.Timer(seconds, B.end_tree, (proc,))
    late.start()
    got = []
    try:
        for n, (name, params) in enumerate([("connect", {}), *steps]):
            body = json.dumps({"jsonrpc": "2.0", "id": n, "method": name, "params": params}).encode()
            proc.stdin.write(b"Content-Length: %d\r\n\r\n%b" % (len(body), body))
            proc.stdin.flush()
            answer = _answer(proc.stdout, n)
            if not isinstance(answer.get("result"), dict):
                raise B.Failed(CANNOT, str((answer.get("error") or {}).get("message") or "답 없이 끝났다"))
            got.append(answer["result"])
        return got[1:]
    except (OSError, ValueError) as e:
        raise B.Failed(CANNOT, f"{type(e).__name__} {e}") from None
    finally:
        late.cancel()
        B.end_tree(proc)


def fork(session: str) -> str:
    got = str(ask("sessions.fork", {"sessionId": session}).get("sessionId") or "")
    if not got:
        raise B.Failed(CANNOT, "새 번호가 안 왔다")
    return got


def squeeze(session: str, env: dict[str, str], model: str) -> None:
    """``model`` 은 그 대화가 쓰던 것 — 안 대면 ``auto`` 로 열려 다른 모델이 캐시 없이 읽는다."""
    which = {"sessionId": session}
    _, done, _ = _asked([("session.resume", {**which, **({"model": model} if model else {})}), ("session.history.compact", {**which, "trigger": "manual"}), ("sessions.close", which)], env, B.SQUEEZE_MOST_S)
    if not done.get("success"):
        raise B.Failed(CANNOT, "요약 없이 끝났다")


def _answer(out: BinaryIO, n: int) -> dict[str, Any]:
    """``n`` 번에 온 답 — 그 사이의 알림은 지나친다. 끝나 버렸으면 빈 것이다."""
    size = 0
    while line := out.readline():
        if line.lower().startswith(b"content-length:"):
            size = int(line.split(b":")[1])
        elif line == b"\r\n":
            got = json.loads(out.read(size))
            if got.get("id") == n and "method" not in got:
                return got
    return {}
