"""업무 모드의 대화를 이 PC 의 Codex CLI 로 잇는 손가락 — ``agent_work_claude`` 와 같은 이름들을 낸다. 사용자의 Codex 홈 그대로 띄워 규범 · 스킬 · 훅 · 연결이 다 실린다. 어디로 · 누구의
열쇠로 묻나는 가벼운 답(``agent_codex``)과 한 자리에서 읽는다.

- 대화의 번호는 Codex 가 짓는다 — 첫 사건(``thread.started``)이 대고, ``Heard.session`` 으로 넘긴다
- 허락은 사용자의 설정 그대로다. 다만 Codex 는 앞 차례에 댄 허락을 대화에 적어 두고 다음 차례에 되쓴다. 보기만 하는 차례(``_looking``)가 닫은 것이 남지 않게, 이은 차례마다 설정의 값을 다시 댄다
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
from agent_model import table
from agent_work_heard import Heard, stage
from agent_work_pick import BETTER, BOTTOM, CODEX, LIGHTER, TOP, newest
from agent_work_seat import seat
from launch_base import Cli, Line  # 일일 보고의 자리는 agent_beside 가 sys.path 에 넣었다

NAME, KIND = CODEX, "codex"
SQUEEZE = ""
JSON = ("--json", "--skip-git-repo-check")
CLOSED = {"sandbox_mode": "read-only", "approval_policy": "never", "features.apps": False, "features.plugins": False}      # 읽고 찾기만 — 넓혀 달라고 청하지도 못한다
JUDGED = {"project_doc_max_bytes": 0, "features.shell_tool": False, "features.unified_exec": False, "features.hooks": False, "model_reasoning_effort": "low"}
NO_SESSION = re.compile(r"no rollout found", re.I)
REFUSED = re.compile(r"\bmodel\b.{0,80}\b(?:does not exist|not supported|not found|not available)|model_not_found|do not have access to (?:it|the model)", re.I | re.S)
REASONS = agent_codex.REASONS
ITEMS = {"file_change": "edit", "web_search": "web_search", "collab_tool_call": "agent"}      # 한 일의 갈래 → ``agent_work_heard.KINDS`` 의 이름


def ready() -> None:
    agent_codex.ready()


def program() -> Cli:
    return Cli(KIND, agent_codex.program())


def _set(values: dict[str, Any]) -> list[str]:
    return [arg for k, v in values.items() for arg in ("-c", f"{k}={agent_codex.toml(v)}")]


def _looking() -> list[str]:
    """바꾸는 길을 다 닫는다 — MCP 는 하나씩 꺼야 꺼진다(빈 표로 덮으면 그대로 선다)."""
    return _set(CLOSED | {f"mcp_servers.{name}.enabled": False for name in agent_codex.user_settings().get("mcp_servers") or {}})


def _allowed(cwd: pathlib.Path) -> list[str]:
    """사용자가 그 폴더에 정해 둔 허락 — 안 정했으면 Codex 의 기본: 믿는 폴더면 그 안을 고치고, 아니면 읽기만 하며 나머지는 청한다."""
    settings = agent_codex.user_settings()
    root = next((p for p in (cwd, *cwd.parents) if (p / ".git").exists()), cwd)
    trusted = {os.path.normcase(k) for k, v in (settings.get("projects") or {}).items() if v.get("trust_level") == "trusted"}
    usual = "workspace-write" if trusted & {os.path.normcase(p) for p in (cwd, root)} else "read-only"
    return _set({"sandbox_mode": settings.get("sandbox_mode") or usual, "approval_policy": settings.get("approval_policy") or "on-request"})


def talk(_cli: Cli, session: str, new: bool, look: bool, source: str, cwd: pathlib.Path) -> Line:
    how, at = (["fork"], [source]) if new and source else ([], []) if new else (["resume"], [session])
    return Line([*agent_codex.command(), "exec", *how, *JSON, *(_looking() if look else [] if new and not source else _allowed(cwd))],
                [*_set({"developer_instructions": seat(table(KIND, "deep")), "model_auto_compact_token_limit": B.CONTEXT_MOST}), *at, "-"])


def attached(pictures: Sequence[pathlib.Path]) -> list[str]:
    return agent_codex.attached(pictures)


def judge(_cli: Cli, guide: pathlib.Path) -> Line:
    return Line([*agent_codex.command(), "exec", *JSON, "--ephemeral", *_looking(), *_set(JUDGED | {"developer_instructions": guide.read_text(encoding="utf-8")})], ["-"])


def judge_head(_guide: pathlib.Path) -> str:
    return ""


def opening(_copied: bool) -> str:
    return ""


def copied(_source: str) -> str:
    """복제는 첫 말과 함께 되고 번호도 그때 온다."""
    return ""


def at_desk(session: str) -> list[str]:
    return ["resume", session]


def env(given: dict[str, str]) -> dict[str, str]:
    return agent_codex.env(given, agent_codex.link_of(agent_codex.user_settings())[1])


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


def model_of(_session: str) -> str:
    return ""


def pick(want: str, now: str) -> str:
    """고르신 말(가문 · 통째 이름 · ``BETTER`` · 표의 심부름 줄이나 목록의 루나인 ``LIGHTER``)에 맞는 모델 — 이 자리의 표에 든 것이 먼저고, 없으면 Codex 가 대는 목록의 가장 새것이다. 없으면 까닭을 든 Failed."""
    here = [name for name in (table(KIND, "deep"), table(KIND, "errand")) if name]
    if want == BETTER:
        rank = _listed()
        best = table(KIND, "deep") or next(iter(rank), "")
        if best in ("", now) or now != table(KIND, "errand") and not (best in rank and now in rank and rank.index(best) < rank.index(now)):
            raise B.Failed(TOP.format(app=NAME))
        return best
    if want == LIGHTER:
        light = table(KIND, "errand") or newest(_listed(), "luna")
        if light in ("", now):
            raise B.Failed(BOTTOM.format(app=NAME))
        return light
    if want.startswith("gpt-"):
        return want
    if found := newest(here, want) or newest(_listed(), want):
        return found
    raise B.Failed(f"이 PC 의 {NAME} 에는 그 모델이 없습니다")


def offers() -> list[str]:
    return list(dict.fromkeys(name for name in (table(KIND, "deep"), table(KIND, "errand"), *_listed()) if name))


def _listed() -> list[str]:
    """Codex 가 고르라고 보이는 모델 — 앞에 권하는 것부터. 못 물었으면 빈 것."""
    try:
        done = B.run([*agent_codex.command(), "debug", "models"], "", pathlib.Path.home(), B.child_env(), agent_codex.CATALOG_S)
        found = [m for m in json.loads(done.stdout)["models"] if m.get("visibility") == "list"]
        return [m["slug"] for m in sorted(found, key=lambda m: m.get("priority", 0))]
    except (B.Failed, ValueError, KeyError, TypeError):
        return []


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
        elif kind == "item.started" and what in ("command_execution", "mcp_tool_call", *ITEMS):
            return Heard(doing=stage(ITEMS.get(what) or str(item.get("tool") or ""), item.get("command") or item.get("arguments")), said=self._said)
        return Heard()

    def ended(self, code: int) -> Heard:
        return Heard(failed=f"종료 값 {code}") if code else Heard()
