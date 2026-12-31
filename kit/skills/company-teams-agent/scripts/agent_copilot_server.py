"""Copilot CLI 에 고를 수 있는 모델을 묻는다 — SDK 가 쓰는 공식 길(``--headless --stdio``, JSON-RPC)로 잠깐 띄워 답을 받고 끈다.

    got = ask("models.list", {})                                # 그 답(``result``) — 못 띄우거나 거절하면 Failed

이 이름들은 Copilot 이 「시험 중」이라 적어 둔 것이라(1.0.129 의 ``api.schema.json``) 판이 바뀌면 없어질 수 있다 — 그때는 못 한다고 말한다.
"""

from __future__ import annotations

import json
import pathlib
from typing import Any, BinaryIO

import agent_run as B
from agent_copilot import command

FLAGS = ("--headless", "--no-auto-update", "--stdio")
ANSWER_S = 60      # Copilot 의 답 하나를 기다리는 끝
CANNOT = "이 PC 의 Copilot 이 시킨 것을 하지 못했습니다"


def ask(method: str, given: dict[str, Any]) -> dict[str, Any]:
    answer: dict[str, Any] = {}
    with B.talking([*command(), *FLAGS], CANNOT, pathlib.Path.home(), B.child_env(), ANSWER_S) as proc:
        for n, (name, params) in enumerate([("connect", {}), (method, given)]):
            body = json.dumps({"jsonrpc": "2.0", "id": n, "method": name, "params": params}).encode()
            proc.stdin.write(b"Content-Length: %d\r\n\r\n%b" % (len(body), body))
            proc.stdin.flush()
            answer = _answer(proc.stdout, n)
            if not isinstance(answer.get("result"), dict):
                raise B.Failed(CANNOT, str((answer.get("error") or {}).get("message") or "답 없이 끝났다"))
    return answer["result"]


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
