"""이은 Codex 대화를 요약해 둔다 — 명령줄(``codex exec``)에는 요약하는 명령이 없어, VS Code 확장이 쓰는 공식 길(``codex app-server``, 한 줄에 하나씩인 JSON-RPC)로 잠깐 띄워 시키고 끈다.

    used = squeeze(session, cwd, env, model)      # 그 대화가 이때까지 쓴 토큰의 합(모르면 None) — 못 하면 Failed. ``env`` 의 ``CODEX_HOME`` 이 그 대화가 사는 홈이다
"""

from __future__ import annotations

import json
import pathlib
import subprocess
import threading
from typing import Any, TextIO

import agent_run as B
from agent_codex import command

WHO = {"clientInfo": {"name": "company-teams", "version": "1"}}
CANNOT = "이 PC 의 Codex 가 그 대화를 요약하지 못했습니다"


def squeeze(session: str, cwd: pathlib.Path, env: dict[str, str], model: str = "") -> B.Used | None:
    """``model`` 이 비면 그 홈의 설정에 든 모델로 한다."""
    try:
        proc = subprocess.Popen([*command(), "app-server"], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, cwd=cwd, env=env,
                                encoding="utf-8", errors="replace", creationflags=subprocess.CREATE_NO_WINDOW)
    except OSError as e:
        raise B.Failed(CANNOT, f"{type(e).__name__} {e}") from None
    late = threading.Timer(B.SQUEEZE_MOST_S, B.end_tree, (proc,))
    late.start()
    try:
        _ask(proc, 0, "initialize", WHO)
        _send(proc, {"method": "initialized"})
        _ask(proc, 1, "thread/resume", {"threadId": session, "excludeTurns": True, **({"model": model} if model else {})})
        _send(proc, {"id": 2, "method": "thread/compact/start", "params": {"threadId": session}})
        return _over(proc.stdout)
    except (OSError, ValueError) as e:
        raise B.Failed(CANNOT, f"{type(e).__name__} {e}") from None
    finally:
        late.cancel()
        B.end_tree(proc)


def _send(proc: subprocess.Popen[str], said: dict[str, Any]) -> None:
    proc.stdin.write(json.dumps(said) + "\n")
    proc.stdin.flush()


def _ask(proc: subprocess.Popen[str], n: int, method: str, given: dict[str, Any]) -> None:
    _send(proc, {"id": n, "method": method, "params": given})
    for line in proc.stdout:
        got = json.loads(line)
        if got.get("id") == n and "method" not in got:
            if "error" in got:
                raise B.Failed(CANNOT, str(got["error"].get("message")))
            return
    raise B.Failed(CANNOT, "답 없이 끝났다")


def _over(out: TextIO) -> B.Used | None:
    """요약하는 차례가 끝날 때까지 읽는다 — 요약했다는 항목이 없이 끝난 차례는 못 한 것이다."""
    used, done, wrong = None, False, ""
    for line in out:
        got = json.loads(line)
        method, given = got.get("method"), got.get("params") or {}
        if method == "thread/tokenUsage/updated":
            total = (given.get("tokenUsage") or {}).get("total") or {}
            used = B.Used(total.get("inputTokens", 0), total.get("cachedInputTokens", 0), total.get("outputTokens", 0))
        elif method == "item/completed":
            done = done or (given.get("item") or {}).get("type") == "contextCompaction"
        elif method == "error":
            wrong = str((given.get("error") or {}).get("message") or method)
        elif method == "turn/completed":
            if done:
                return used
            raise B.Failed(CANNOT, wrong or str(((given.get("turn") or {}).get("error") or {}).get("message") or "요약 없이 끝났다"))
        elif method == "thread/compacted":
            done = True
        elif got.get("id") == 2 and "error" in got:
            raise B.Failed(CANNOT, str(got["error"].get("message")))
    raise B.Failed(CANNOT, wrong or "답 없이 끝났다")
