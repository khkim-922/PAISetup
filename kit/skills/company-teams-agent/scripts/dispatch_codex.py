"""파견의 대화를 이 PC 의 Codex CLI 로 잇는 손가락 — ``dispatch_claude`` 와 같은 이름들을 낸다. 사용자의 Codex 홈 그대로 띄우고, 어디로 · 누구의 열쇠로 묻나는 ``agent_codex`` 가 든다.

- 대화의 번호는 Codex 가 짓는다 — 첫 사건(``thread.started``)이 대고, ``Heard.session`` 으로 넘긴다
- 허락은 사용자의 설정 그대로다. 다만 Codex 는 앞 차례에 댄 허락을 대화에 적어 두고 다음 차례에 되쓴다. 파견서가 바뀐 뒤에도 앞의 것이 남지 않게, 차례마다 설정의 값을 다시 댄다
- Codex 는 시작한 폴더 안만 고친다. 대화 하나가 저장소를 옮겨 다니며 일하니, 사용자가 믿는다고 해 둔 폴더를 고칠 수 있는 자리로 함께 댄다
- 모델도 이은 차례마다 댄다 — 안 대면 그 대화가 쓰던 것이 아니라 설정의 모델로 간다
"""

from __future__ import annotations

import json
import os
import pathlib
import re
from collections.abc import Sequence
from typing import Any

import agent_codex
import agent_codex_server
import agent_run as B
from dispatch_heard import SPENT, Heard, stage
from dispatch_model import EFFORTS, newest, table
from launch_base import Cli, Line  # 일일 보고의 자리는 agent_beside 가 sys.path 에 넣었다
from launch_options import Options

NAME, KIND = "Codex", "codex"
SQUEEZE = ""
JSON = ("--json", "--skip-git-repo-check")
WRITES, WRITES_IN = "workspace-write", "sandbox_workspace_write"
UNLISTED = "이 PC 의 Codex 가 고를 수 있는 모델을 대 주지 않았습니다. 「gpt-」로 시작하는 모델 이름을 통째로 적어 주시면 그 이름으로 해 봅니다"
LISTED_S = 30                 # 고를 수 있는 모델을 묻고 기다리는 끝
NO_SESSION = re.compile(r"no rollout found", re.I)
REFUSED = re.compile(r"\bmodel\b.{0,80}\b(?:does not exist|not supported|not found|not available)|model_not_found|do not have access to (?:it|the model)", re.I | re.S)
REASONS = (SPENT,
           (re.compile(r"usage limit|rate limit|quota|\b429\b", re.I), "Codex 사용 한도가 차서 지금은 답할 수 없습니다"),
           (re.compile(r"\b401\b|unauthorized|not logged in", re.I), "Codex 로그인이나 회사 키가 거절됐습니다"),
           (re.compile(r"connection refused|error sending request|stream disconnected", re.I), "Codex 연결이 안 됩니다. 회사 연결 프로그램이 켜져 있는지 봐 주세요"))
ITEMS = {"file_change": "edit", "web_search": "web_search", "collab_tool_call": "agent"}      # 한 일의 갈래 → ``dispatch_heard.KINDS`` 의 이름


def ready() -> None:
    agent_codex.ready()


def program() -> Cli:
    return Cli(KIND, agent_codex.program())


def _set(values: dict[str, Any]) -> list[str]:
    return [arg for k, v in values.items() for arg in ("-c", f"{k}={agent_codex.toml(v)}")]


def _allowed(cwd: pathlib.Path) -> list[str]:
    """사용자가 그 폴더에 정해 둔 허락 — 안 정했으면 Codex 의 기본: 믿는 폴더면 그 안을 고치고, 아니면 읽기만 하며 나머지는 청한다."""
    settings = agent_codex.user_settings()
    root = next((p for p in (cwd, *cwd.parents) if (p / ".git").exists()), cwd)
    trusted = {os.path.normcase(k) for k, v in (settings.get("projects") or {}).items() if v.get("trust_level") == "trusted"}
    mode = settings.get("sandbox_mode") or (WRITES if trusted & {os.path.normcase(p) for p in (cwd, root)} else "read-only")
    roots = {*(settings.get(WRITES_IN) or {}).get("writable_roots", []), *(k for k in trusted if os.path.isdir(k))}
    return _set({"sandbox_mode": mode, "approval_policy": settings.get("approval_policy") or "on-request"} | ({f"{WRITES_IN}.writable_roots": sorted(roots)} if mode == WRITES else {}))


def dispatched(_cli: Cli, session: str, new: bool, got: Options, fenced: bool, seat: pathlib.Path, cwd: pathlib.Path) -> Line:
    return Line([*agent_codex.command(), "exec", *([] if new else ["resume"]), *JSON, *([] if fenced else _allowed(cwd)), *got.args],
                [*_set({"developer_instructions": seat.read_text(encoding="utf-8"), "model_auto_compact_token_limit": B.CONTEXT_MOST}), *([] if new else [session]), "-"])


def opens(_seat: str) -> str:
    return ""


def attached(pictures: Sequence[pathlib.Path]) -> list[str]:
    """⚠ ``-i`` 는 뒤에 오는 말을 다 그림으로 삼킨다. 이 뒤에는 깃발이 와야 한다."""
    return [arg for path in pictures for arg in ("-i", str(path))]


def at_desk(session: str) -> list[str]:
    return ["resume", session]


def env(given: dict[str, str]) -> dict[str, str]:
    return agent_codex.env(given, agent_codex.link_of(agent_codex.user_settings()))


def over(session: str, given: dict[str, str]) -> None:
    """맺은 대화라고 알릴 곳이 없다."""


def squeeze(session: str, model: list[str], cwd: pathlib.Path, env: dict[str, str]) -> None:
    agent_codex_server.squeeze(session, cwd, env, model[-1] if model else "")


def record(session: str) -> pathlib.Path | None:
    return next((agent_codex.user_home() / "sessions").glob(f"*/*/*/rollout-*-{session}.jsonl"), None)


# ── 모델 ───────────────────────────────────────────────────────────────────

def usual(_cli: Cli) -> list[list[str]]:
    """표의 심부름 줄 — 그 줄이 없는 자리면 사용자의 설정에 든 모델."""
    name = table(KIND, "errand") or str(agent_codex.user_settings().get("model") or "")
    return [model_args(name) if name else []]


def model_args(model: str) -> list[str]:
    return ["-m", model]


def effort_args(effort: str, _model: list[str]) -> list[str]:
    return _set({"model_reasoning_effort": effort})


def ran(e: dict[str, Any]) -> tuple[str, str] | None:
    turn = e["payload"] if e.get("type") == "turn_context" else {}
    return (turn.get("model") or "", turn["effort"]) if turn.get("effort") else None


def efforts(_model: str) -> list[str]:
    return list(EFFORTS)


def pick(want: str) -> str:
    """가문 이름이면 이 자리의 표에 든 것이 먼저고, 없으면 Codex 가 대는 목록의 가장 새것이다. 없으면 까닭을 든 Failed."""
    if want.startswith("gpt-"):
        return want
    here = [name for name in (table(KIND, "deep"), table(KIND, "errand")) if name]
    if found := newest(here, want) or newest(_listed(), want):
        return found
    raise B.Failed(f"이 PC 의 {NAME} 에는 그 모델이 없습니다")


def _listed() -> list[str]:
    """Codex 가 고르라고 보이는 모델. 못 물었으면 그렇다고 적은 Failed."""
    try:
        done = B.run([*agent_codex.command(), "debug", "models"], "", pathlib.Path.home(), B.child_env(), LISTED_S)
        return [m["slug"] for m in json.loads(done.stdout)["models"] if m.get("visibility") == "list"]
    except (B.Failed, ValueError, KeyError, TypeError):
        raise B.Failed(UNLISTED) from None


class Reader:
    def __init__(self, _pictured: bool = False) -> None:
        self._said = ""

    def heard(self, e: dict[str, Any]) -> Heard:
        """사건 하나 — 차례가 끝났을 때의 마지막 말이 답이고, 그 앞의 말은 하는 동안의 혼잣말이다. 항목으로 온 ``error`` 는 알림이라 지나친다."""
        kind, item = e.get("type"), e.get("item") if isinstance(e.get("item"), dict) else {}
        if kind == "thread.started":
            return Heard(session=str(e.get("thread_id") or ""))
        if kind == "turn.completed":
            return Heard(answer=self._said)
        if kind in ("error", "turn.failed"):
            return Heard(failed=str(e.get("message") or (e.get("error") or {}).get("message") or kind))
        what = item.get("type")
        if kind == "item.completed" and what == "agent_message":
            self._said = str(item.get("text") or "")
            return Heard(said=self._said)
        if kind == "item.started" and what in ("command_execution", "mcp_tool_call", *ITEMS):
            return Heard(doing=stage(ITEMS.get(what) or str(item.get("tool") or ""), item.get("command") or item.get("arguments")))
        return Heard()

    def ended(self, code: int) -> Heard:
        return Heard(failed=f"종료 값 {code}") if code else Heard()
