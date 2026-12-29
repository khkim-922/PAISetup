"""회사 Copilot 에 묻는 손가락 — 대화 폴더를 에이전트만의 Copilot 홈으로 꾸미고, 물음 하나를 새 대화나 이은 대화로 부른다.

    who = ready()                         # 물을 수 있나 — 없으면 까닭을 든 Failed. 로그인한 회사 계정을 낸다
    prepare(folder, intro, shared, only, model)        # 새 대화의 홈 — 소개 글(에이전트) · 도구(``only`` 면 그 스킬만)
    answer = call(folder, session, text, before, model, pictures)   # ``session`` 이 비면 새 대화. ``model`` 을 대면 가벼운 모델 대신 그것으로 더 깊이 생각한다.
                                          # ``pictures`` 는 이 물음에 붙일 그림들 — 모델에 간 것을 못 보면 답 대신 까닭을 든 Failed
    unseen(event)                         # 붙인 그림이 모델에 안 갔다는 사건인가
    with lent(folder) as env: …           # 그 대화의 홈으로 띄울 환경

싣는 것은 소개 글 · 웹 찾기 · 도구 ``look`` 셋이다. 규범 · 지시 글 · 스킬 · 훅 · 다른 MCP 는 홈이 달라 안 실린다. 묻는 곳은 회사 계정(로그인 이름에
``_`` 가 든 것)뿐이다 — 환경의 GitHub 토큰은 로그인을 이기므로 뺀다. 로그인이 든 설정 파일은 부르는 동안만 빌리고, 대화는 GitHub 으로 안 올린다.
"""

from __future__ import annotations

import contextlib
import json
import os
import pathlib
import re
import shutil
import subprocess
import uuid
from collections.abc import Collection, Iterable, Iterator

import agent_run as B
from agent_model import light
from agent_room import borrowed
from agent_skills import ROOM_TOOL, SERVER, TOOL, TOOL_S, tool_command
from app_sides import copilot_account  # 일일 보고의 자리는 agent_beside 가 sys.path 에 넣었다

NAME = "Copilot"
TO_MODEL = "images and they have been attached"      # 그림을 받는 모델에 그림을 실을 때 Copilot 이 넘기는 글에 스스로 더하는 말
NOT_SEEN = "이 PC 의 Copilot 이 그림을 모델에 건네지 않아 못 봤습니다. 그림의 내용을 글로 적어 주시면 그것으로 답하겠습니다"
AGENT = "bot"               # 소개 글을 담은 에이전트의 이름 — 시스템 글 끝에 실려 대화 내내 같다
WORK, LOGIN, USAGE, USAGE_FLAG = "work", "config.json", "usage.json", "--usage-output-file"
# 모델은 이름으로 댄다(``light``) — 자동에 맡기면 이어 묻는 도중 모델이 갈려 캐시를 잃고, 웹을 찾을 때 훨씬 비싼 모델이 붙는다
FLAGS = ("--output-format", "json", "--no-custom-instructions", "--disable-builtin-mcps", "--no-ask-user", "--no-auto-update", "--sync-session=off",
         "--allow-all-urls", "--allow-tool", SERVER, "--agent", AGENT,
         "--available-tools", "web_search", "web_fetch", f"{SERVER}-{TOOL}", f"{SERVER}-{ROOM_TOOL}")
EFFORT, DEEPER = "low", "medium"      # 가벼운 답 · 모델을 따로 댄 답
REASONS = ((re.compile(r"model.{0,80}(not available|not supported|unavailable|not enabled)", re.I | re.S),
            "이 Copilot 계정에서는 에이전트가 쓰는 모델을 쓸 수 없습니다"),
           (re.compile(r"quota|usage limit|rate limit|limit exceeded|\b429\b", re.I), "Copilot 사용 한도가 차서 지금은 답할 수 없습니다"),
           (re.compile(r"no authentication|not logged in|\b401\b|unauthorized", re.I), "Copilot 로그인이 풀렸습니다. 방에서는 못 하고, 자리에서 PC 에 copilot login 을 쳐 다시 로그인하셔야 합니다"))


def user_home() -> pathlib.Path:
    return pathlib.Path(os.environ.get("COPILOT_HOME") or pathlib.Path.home() / ".copilot")


def command() -> list[str]:
    """npm 으로 깐 Copilot CLI 를 node 로 바로 부른다 — VS Code 의 대신 실행기가 PATH 앞에 설 수 있고, ``.cmd`` 는 글의 특수문자를 거절한다."""
    shim, node = shutil.which("copilot.cmd"), shutil.which("node")
    loader = pathlib.Path(shim).parent / "node_modules" / "@github" / "copilot" / "npm-loader.js" if shim else None
    if not node or not loader or not loader.is_file():
        raise B.Failed("Copilot CLI 가 이 PC 에 없습니다. 설치기에서 Copilot 을 골라 깔아 주세요")
    return [node, str(loader)]


def ready() -> str:
    command(), light()
    return company_account()


def company_account() -> str:
    """로그인한 회사 계정 — 회사 계정이 아니면 까닭을 든 Failed. 방의 말이 회사 밖 계정으로 안 나가게 묻는 순간마다 본다."""
    who = copilot_account()
    if "_" not in who:   # 회사(EMU) 계정만 로그인 이름에 _ 가 든다
        raise B.Failed("Copilot 이 회사 계정으로 로그인돼 있지 않습니다. 로그인은 방에서 못 하고, 자리에서 PC 에 copilot login 을 쳐 회사 계정을 넣으셔야 합니다", f"(지금: {who or '없음'})")
    return who


def prepare(folder: pathlib.Path, intro: str, shared: bool = False, only: Iterable[str] | None = None, _model: str = "", room: str = "") -> None:
    (folder / WORK).mkdir()
    (folder / "agents").mkdir()
    (folder / "agents" / f"{AGENT}.agent.md").write_text(f"---\nname: {AGENT}\ndescription: Teams 답하는 에이전트\n---\n{intro}", encoding="utf-8", newline="\n")
    python, *args = tool_command(shared, only, room)
    tool = {"type": "local", "command": python, "args": args, "tools": [TOOL, *([ROOM_TOOL] if room else [])], "timeout": TOOL_S * 1000}
    (folder / "mcp-config.json").write_text(json.dumps({"mcpServers": {SERVER: tool}}, ensure_ascii=False), encoding="utf-8")


@contextlib.contextmanager
def lent(folder: pathlib.Path) -> Iterator[dict[str, str]]:
    """그 대화의 홈으로 띄울 환경 — 그동안만 로그인이 든 설정 파일을 빌려 둔다."""
    with borrowed(user_home() / LOGIN, folder / LOGIN):
        yield B.child_env(COPILOT_HOME=str(folder))


def attached(pictures: Iterable[pathlib.Path]) -> list[str]:
    """물음에 그림을 붙이는 인자."""
    return [arg for path in pictures for arg in ("--attachment", str(path))]


def showed(event: dict) -> bool:
    """그림을 모델에 실었다고 Copilot 이 적은 사건인가. ⚠ 답만 봐서는 그림을 보고 한 말인지 지어낸 말인지 모른다 — 붙인 물음에 이 사건이 없으면 못 본 것으로 친다. 그 말의 꼴이 바뀌면 못 봤다고 하는 쪽으로 틀린다."""
    return event.get("type") == "user.message" and TO_MODEL in str((event.get("data") or {}).get("transformedContent") or "")


def call(folder: pathlib.Path, session: str, text: str, before: B.Used, model: str = "", pictures: Collection[pathlib.Path] = ()) -> B.Answer:
    """물음 하나 — ``before`` 는 이 대화가 앞에서 쓴 합이다."""
    session = session or str(uuid.uuid4())
    usage = folder / USAGE
    usage.unlink(missing_ok=True)
    cmd = [*command(), *FLAGS, "--reasoning-effort", DEEPER if model else EFFORT, "--model", model or light(), "--session-id", session, *attached(pictures)]
    with lent(folder) as env:
        done = B.run([*cmd, USAGE_FLAG, str(usage)], text, folder / WORK, env, B.ASK_S)
        if done.returncode and "unknown option" in done.stderr and USAGE_FLAG in done.stderr:   # 토큰을 못 적는 옛 판 — 답은 받는다
            done = B.run(cmd, text, folder / WORK, env, B.ASK_S)
    answer = _answer(done, session, _usage(usage), before, model or light())
    if pictures and not any(map(showed, B.events(done.stdout))):
        raise B.Failed(NOT_SEEN)
    return answer


def _usage(path: pathlib.Path) -> dict:
    try:
        got = json.loads(path.read_text(encoding="utf-8"))
        return got if isinstance(got, dict) else {}
    except (OSError, ValueError):
        return {}


def _answer(done: subprocess.CompletedProcess[str], session: str, usage: dict, before: B.Used, asked: str) -> B.Answer:
    """명령줄이 낸 사건 줄들에서 답 — 마지막 말이 답이고, 그 앞의 말은 찾는 동안의 혼잣말이다."""
    events = B.events(done.stdout)
    said = [(e.get("data") or {}).get("content") or "" for e in events if e.get("type") == "assistant.message"]
    if done.returncode or not said or not said[-1].strip():
        told = [str((e.get("data") or {}).get("message") or "") for e in events if e.get("type") == "session.error"]
        raise B.refused(REASONS, " ".join([*told, done.stderr]))
    model = usage.get("currentModel") or asked
    try:
        spent = [m["usage"] for m in usage["modelMetrics"].values()]
        used = B.Used(*(sum(u[k] for u in spent) for k in ("inputTokens", "cacheReadTokens", "outputTokens")))
    except (KeyError, TypeError, AttributeError):
        return B.Answer(said[-1], model, session)
    return B.Answer(said[-1], model, session, used, usage.get("lastCallInputTokens") or (used - before).input)
