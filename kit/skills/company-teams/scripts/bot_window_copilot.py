"""PC 의 창(명령줄 · VS Code · Copilot 앱)에서 하던 Copilot 대화를 그 기록에서 읽는다 — ``bot_window_claude`` 와 같은 이름들을 낸다. 기록에도 창에도 아무것도 적지 않는다.

기록은 ``session-state/<번호>/`` 의 ``events.jsonl`` 과 ``workspace.yaml`` 이고, 창이 쥐고 있나는 Copilot 에 묻는다(``bot_copilot_server``). 창 없이 띄운 판은 시스템 글이 제
입으로 그렇다고 해 그것으로 가른다. VS Code 의 옛 채팅 칸(``workspaceStorage/…/chatSessions``)은 다른 자리에 다른 꼴로 적혀 여기에 안 든다.
"""

from __future__ import annotations

import json
import pathlib
import re
from collections.abc import Iterator
from typing import Any

import bot_copilot_server
import bot_run as B
import bot_window_record as R
from bot_copilot import user_home
from bot_window_record import Asked, Did, Said, Window

TOOL = "Copilot"
HEAD, TAIL, TAIL_MOST = 512 * 1024, 1024 * 1024, 16 * 1024 * 1024
ASKED_LEAST = 3
WHERE = {"vscode-agent-host": "VS Code", "github/cli": "명령줄", "github/autopilot": "Copilot 앱"}
HEADLESS = "You are running in non-interactive mode"
FIELD = re.compile(r"^(\w+):[ \t]*(.*)$", re.M)
TALK = (b'"user.message"', b'"assistant.message"', b'"tool.execution_start"', b'"tool.execution_complete"', b'"permission.', b'"system.message"', b'"session.error"', b'"abort"')
BROKEN = ("session.error", "abort")      # 그 차례가 거기서 끊겼다
ASK_TOOL = "ask_user"


def windows(most: int) -> list[Window]:
    return _held([w for w in map(_window, _records()) if w][:most])


def steps(window: Window) -> list[R.Step]:
    most = TAIL
    while True:
        got = [step for e in _talk(R.tail(window.path, most)) for step in _steps(e)]
        if sum(isinstance(x, Asked) for x in got) >= ASKED_LEAST or most >= min(TAIL_MOST, window.path.stat().st_size):
            return got
        most *= 4


def _records() -> list[pathlib.Path]:
    return R.recent((user_home() / "session-state").glob("*/events.jsonl"))


def _held(found: list[Window]) -> list[Window]:
    """답이 아직인 대화(``_window`` 가 WORKING 으로 낸 것)를 창이 쥐고 있으면 하는 중이다 — 어느 창도 안 쥐었으면 멈춘 것이다."""
    open_now: set[str] | None = set()
    if any(w.state == R.WORKING for w in found):
        try:
            open_now = set(bot_copilot_server.ask("sessions.checkInUse", {"sessionIds": [w.session for w in found]})["inUse"])
        except (B.Failed, KeyError, TypeError):
            open_now = None                      # 못 물었다 — 방금 움직였나로 본다
    return [w if w.state != R.WORKING else w._replace(state=R.unanswered(False, w.at)) if open_now is None
            else w._replace(state=R.WAITS if w.waits else R.WORKING) if w.session in open_now else w._replace(state=R.CUT, waits="") for w in found]


def _talk(lines: list[bytes]) -> Iterator[dict[str, Any]]:
    """말과 일의 줄만 — 하위 에이전트의 것(``agentId`` · ``parentToolCallId``)은 지나친다."""
    for line in lines:
        if any(kind in line[:60] for kind in TALK):
            e = R.event(line)
            if isinstance(e.get("data"), dict) and not e.get("agentId") and not e["data"].get("parentToolCallId"):
                yield e


def _window(path: pathlib.Path) -> Window | None:
    try:
        first, talk = list(_talk(R.head(path, HEAD))), list(_talk(R.tail(path, TAIL)))
        about = {k: _plain(v) for k, v in FIELD.findall((path.parent / "workspace.yaml").read_text(encoding="utf-8", errors="replace"))}
    except OSError:
        return None
    system = next((str(e["data"].get("content")) for e in reversed(first + talk) if e["type"] == "system.message"), "")
    typed = next((x.text for e in first for x in _steps(e) if isinstance(x, Asked)), "")
    if not typed or HEADLESS in system:
        return None
    last = next((e for e in reversed(talk) if e["type"] != "system.message"), first[-1])
    answered = last["type"] == "assistant.message" and not last["data"].get("toolRequests")
    state = R.DONE if answered else R.CUT if last["type"] in BROKEN else R.WORKING
    return Window(TOOL, path.parent.name, path, about.get("name") or " ".join(typed.split()), WHERE.get(about.get("last_client_name") or about.get("client_name", ""), "PC"),
                  about.get("cwd", ""), R.seconds(last.get("timestamp")), state, _waits(talk) if state == R.WORKING else "")


def _plain(value: str) -> str:
    """``workspace.yaml`` 의 값 하나 — 따옴표를 벗긴다."""
    if value[:1] == '"':
        try:
            return str(json.loads(value))
        except ValueError:
            return value.strip('"')
    return value.strip("'").replace("''", "'")


def _waits(talk: list[dict[str, Any]]) -> str:
    """답이 안 온 허락이나 물음이 있으면 그것."""
    asked, answered = {}, set()
    for e in talk:
        data = e["data"]
        if e["type"] == "permission.requested":
            asked[data.get("requestId")] = "허락"
        elif e["type"] == "tool.execution_start" and data.get("toolName") == ASK_TOOL:
            asked[data.get("toolCallId")] = "물음의 답"
        elif e["type"] in ("permission.completed", "tool.execution_complete"):
            answered |= {data.get("requestId"), data.get("toolCallId")}
    return next((what for key, what in reversed(asked.items()) if key not in answered), "")


def _steps(e: dict[str, Any]) -> Iterator[R.Step]:
    data = e["data"]
    text = str(data.get("content") or "").strip()
    if e["type"] == "user.message" and text and not data.get("source"):      # ``source`` 가 선 것은 다른 에이전트가 넣은 말이다
        yield Asked(text)
    elif e["type"] == "assistant.message" and text:
        yield Said(text)
    elif e["type"] == "session.error":
        yield Said(f"오류로 멈췄다: {data.get('message') or data.get('errorType') or ''}")
    elif e["type"] == "tool.execution_start":
        yield Did(str(data.get("toolName")), data.get("arguments"))
