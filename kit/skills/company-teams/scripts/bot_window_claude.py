"""PC 의 창(VS Code 확장 · Claude 앱 · 명령줄)에서 하던 Claude Code 대화를 그 기록에서 읽는다. 기록에도 창에도 아무것도 적지 않는다.

    found = windows(most)            # 사람이 연 창의 대화를 나중 것부터 ``most`` 개까지
    steps = steps(window)            # 사람이 친 끝의 말 몇 개부터 지금까지의 걸음(``bot_window_record``)

기록은 ``projects/<폴더>/<번호>.jsonl``, 떠 있는 창과 그 상태는 ``sessions/<프로세스>.json`` 이다 — ``claude agents --json`` 이 내는 것과 같은 값인데, 그 명령은 띄우는 데
수십 초가 걸리기도 해 파일을 바로 읽는다. 사람이 연 창인가는 「사람이 친 말」이라는 표가 기록에 있나로 가른다 — 기록의 대부분은 프로그램이 띄운 판이다.
"""

from __future__ import annotations

import ctypes
import pathlib
import re
from collections.abc import Iterator
from typing import Any

import bot_window_record as R
from bot_window_record import Asked, Did, Said, Window

TOOL = "Claude"
HEAD, TAIL, TAIL_MOST = 64 * 1024, 256 * 1024, 8 * 1024 * 1024      # 처음 여는 앞 · 뒤의 크기 · 사람의 말을 찾아 뒤를 넓히는 끝(기록 하나가 수백 MB 이기도 하다)
ASKED_LEAST = 3               # 어디까지 됐나를 볼 때 거슬러 올라갈 사람의 말 수
WHERE = {"claude-vscode": "VS Code", "claude-desktop": "Claude 앱", "cli": "명령줄"}
PROGRAM = re.compile(r"^sdk-|-handed$")      # 프로그램이 띄운 판의 이름 — 뒤의 것은 우리 손(``talk_line.talk_env``)이다
FOR = {"permission prompt": "허락", "input needed": "물음의 답", "sandbox request": "허락", "dialog open": "창에 뜬 물음의 답"}
BESIDE = re.compile(r"<(ide_[a-z_]+|system-reminder|command-[a-z]+|local-command-[a-z]+)\b[^>]*>.*?</\1>", re.S)      # 앱이 사람의 말에 붙인 것
OVER = ("end_turn", "stop_sequence")
BROKEN = "[Request interrupted by user"       # 사람이 창에서 멈추면 앱이 사람의 말 자리에 적는 줄
ALIVE, QUERY = 0x102, 0x101000              # WAIT_TIMEOUT · SYNCHRONIZE | PROCESS_QUERY_LIMITED_INFORMATION


def home() -> pathlib.Path:
    return pathlib.Path.home() / ".claude"


def windows(most: int) -> list[Window]:
    found, held = [], _open()
    for path in R.recent((home() / "projects").glob("*/*.jsonl")):
        if window := _window(path, held):
            found.append(window)
            if len(found) == most:
                break
    return found


def steps(window: Window) -> list[R.Step]:
    most = TAIL
    while True:
        got = [step for e in _talk(R.tail(window.path, most)) for step in _steps(e)]
        if sum(isinstance(x, Asked) for x in got) >= ASKED_LEAST or most >= min(TAIL_MOST, window.path.stat().st_size):
            return got
        most *= 4


# ── 떠 있는 창 ─────────────────────────────────────────────────────────────

def _open() -> dict[str, dict[str, Any]]:
    """세션 번호 → 그것을 쥔 살아 있는 프로세스가 적어 둔 것."""
    got = {}
    for path in (home() / "sessions").glob("*.json"):
        try:
            row = R.event(path.read_bytes())
        except OSError:
            continue
        if row.get("sessionId") and _alive(row.get("pid"), str(row.get("procStart") or "")):
            got[row["sessionId"]] = row
    return got


def _alive(pid: Any, started: str) -> bool:
    """그 프로세스가 아직 사나 — 번호는 다시 쓰이므로 뜬 때까지 본다."""
    if not isinstance(pid, int):
        return False
    k = ctypes.WinDLL("kernel32")
    k.OpenProcess.restype = ctypes.c_void_p
    held = ctypes.c_void_p(k.OpenProcess(QUERY, False, pid))
    if not held:
        return False
    try:
        times = [ctypes.c_uint64() for _ in range(4)]
        known = k.GetProcessTimes(held, *map(ctypes.byref, times))
        return k.WaitForSingleObject(held, 0) == ALIVE and (not started or not known or str(times[0].value) == started)
    finally:
        k.CloseHandle(held)


# ── 기록 ──────────────────────────────────────────────────────────────────

def _talk(lines: list[bytes]) -> Iterator[dict[str, Any]]:
    """말과 일의 줄만 — 하위 에이전트의 것과 앱이 적어 두는 것(기록의 대부분이고 크다)은 풀지도 않는다."""
    for line in lines:
        if b'"entrypoint":"' in line and (b'"type":"user"' in line or b'"type":"assistant"' in line):
            e = R.event(line)
            if e.get("type") in ("user", "assistant") and not e.get("isSidechain") and isinstance(e.get("message"), dict):
                yield e


def _typed(e: dict[str, Any]) -> str:
    """사람이 친 말이면 그 글 — 아니면 ""."""
    if e["type"] != "user" or e.get("isMeta") or e.get("isCompactSummary") or not _by_person(e):
        return ""
    content = e["message"].get("content")
    text = content if isinstance(content, str) else "\n".join(c.get("text") or "" for c in content or [] if isinstance(c, dict) and c.get("type") == "text")
    return "" if text.startswith(BROKEN) else BESIDE.sub("", text).strip()


def _by_person(e: dict[str, Any]) -> bool:
    """표를 안 적던 판의 줄은 어디서 열었나로 가른다."""
    origin = e.get("turnOrigin") or (e.get("origin") or {}).get("kind")
    return origin == "human" if origin else not e.get("entrypointInherited") and e.get("entrypoint") in WHERE


def _window(path: pathlib.Path, held: dict[str, dict[str, Any]]) -> Window | None:
    session, now = path.stem, held.get(path.stem, {})
    try:
        first, lines = R.head(path, HEAD), R.tail(path, TAIL)
    except OSError:
        return None
    talk = list(_talk(lines)) or list(_talk(R.tail(path, TAIL_MOST)))
    if not talk:
        return None
    last = talk[-1]
    by, folder = str(now.get("entrypoint") or last["entrypoint"]), str(last.get("cwd") or "")
    typed = next(filter(None, map(_typed, _talk(first))), "") or next(filter(None, map(_typed, talk)), "")
    if PROGRAM.search(by) or not typed:
        return None
    title = _title(lines) or " ".join(typed.split())
    state, waits = _state(now, last)
    return Window(TOOL, session, path, title, WHERE.get(by, "PC"), folder, R.seconds(last.get("timestamp")), state, waits, *_spent(talk))


def _title(lines: list[bytes]) -> str:
    """앱이 붙인 제목 — 사람이 고친 것이 이긴다. 앱이 기록의 끝 가까이에 거듭 적는다."""
    for kind, name in ((b'"type":"custom-title"', "customTitle"), (b'"type":"ai-title"', "aiTitle")):
        for line in reversed(lines):
            if kind in line[:40] and (got := R.event(line).get(name)):
                return str(got)
    return ""


def _state(now: dict[str, Any], last: dict[str, Any]) -> tuple[str, str]:
    """창이 살아 있으면 그 창이 적어 둔 것이, 아니면 기록의 끝이 말한다."""
    if now.get("status") == "waiting":
        return R.WAITS, FOR.get(str(now.get("waitingFor")), "")
    if now.get("status") == "busy":
        return R.WORKING, ""
    if last.get("isApiErrorMessage"):            # 한도 · 오류로 끊긴 판도 끝맺은 답의 꼴로 적힌다
        return R.CUT, ""
    if last["type"] == "assistant" and last["message"].get("stop_reason") in OVER:
        return R.DONE, ""
    return R.unanswered(now.get("status") == "idle", R.seconds(last.get("timestamp"))), ""


def _spent(talk: list[dict[str, Any]]) -> tuple[int, str]:
    """마지막 답이 읽은 토큰과 그 답을 낸 모델. 이을 때 모델의 이름을 대야 한다 — 안 대면 이 PC 에 심긴 기본 모델(``ANTHROPIC_MODEL``)이 창에서 고른 것을 이긴다."""
    last = next((e["message"] for e in reversed(talk) if e["type"] == "assistant" and not e.get("isApiErrorMessage") and e["message"].get("usage")), {})
    used = last.get("usage", {})
    return sum(int(used.get(k) or 0) for k in ("input_tokens", "cache_read_input_tokens", "cache_creation_input_tokens")), str(last.get("model") or R.AS_WAS)


def _steps(e: dict[str, Any]) -> Iterator[R.Step]:
    if typed := _typed(e):
        yield Asked(typed)
    if e["type"] != "assistant":
        return
    for c in e["message"].get("content") or []:
        if c.get("type") == "text" and c.get("text", "").strip():
            yield Said(c["text"].strip())
        elif c.get("type") == "tool_use":
            yield Did(str(c.get("name")), c.get("input"))
