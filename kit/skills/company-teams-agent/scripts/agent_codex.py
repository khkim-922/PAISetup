"""이 PC 의 Codex — 어디 깔렸고 어느 연결 · 어느 열쇠로 묻나(업무 모드의 ``agent_work_codex`` 도 여기서 읽는다), 그리고 가벼운 답이 묻는 법: 대화 폴더를 에이전트만의 Codex 홈으로 꾸미고 물음 하나를 새
대화나 이은 대화로 부른다.

    who = ready()                         # 물을 수 있나 — 없으면 까닭을 든 Failed. 답할 때 쓰는 연결 이름을 낸다
    prepare(folder, intro, shared, only, model)        # 새 대화의 홈 — 설정 · 소개 글 · 도구(``only`` 면 그 스킬만) · 줄인 모델 정보. ``model`` 을 대면 가벼운 모델 대신 그것으로 더 깊이 생각한다
    answer = call(folder, session, text, before, model, pictures)   # ``session`` 이 비면 새 대화. ``pictures`` 는 이 물음에 붙일 그림들
    with lent(folder) as env: …           # 그 대화의 홈으로 띄울 환경

싣는 것은 소개 글 · 웹 찾기 · 도구 ``look`` 셋이다. 그림은 물음에 붙인 것만 본다 — 모델이 파일을 골라 여는 도구는 없다. 사용자의 Codex 설정에서는 연결(어디로 · 어느 환경 변수의 열쇠로)과 윈도 샌드박스만 옮겨 온다 — 규범 ·
훅 · 스킬 · 다른 MCP 는 홈이 달라 안 실린다. 열쇠 값은 파일에 안 쓰고 띄우는 자식의 환경에만 넣는다. 열쇠 없이 ChatGPT 로그인으로 쓰는 PC 에서는 그
로그인 파일을 부르는 동안만 빌린다.
"""

from __future__ import annotations

import contextlib
import json
import os
import pathlib
import re
import shutil
import subprocess
import threading
import tomllib
from collections.abc import Iterable, Iterator
from typing import Any

import agent_run as B
from agent_model import light
from agent_room import borrowed
from agent_skills import SERVER, TOOL_S, tool_command
import gateway_ask as GA
from app_choice import user_env  # 일일 보고의 자리는 agent_beside 가 sys.path 에 넣었다

NAME = "Codex"
PROVIDER_KEYS = ("name", "base_url", "env_key", "wire_api", "supports_standalone_web_search")   # 옮겨 오는 연결의 칸 — 열쇠 값을 담을 수 있는 칸은 안 옮긴다
EFFORT, DEEPER = "low", "medium"      # 가벼운 답 · 모델을 따로 댄 답
OWN_KEY = "CODEX_API_KEY"     # 이 값이 있으면 Codex 가 로그인 대신 그 열쇠의 계정으로 묻는다
LOOKUPS = ("mcp_tool_call", "web_search")   # 도구를 쓴 것을 알리는 항목
CATALOG_S = 30
SAY, CATALOG, LOGIN, WORK = "intro.md", "models.json", "auth.json", "work"
SECRET = re.compile(r"KEY|TOKEN|SECRET(?!ARY)|PASSWORD|CREDENTIAL", re.I)   # 도구에 안 넘기는 환경 변수의 이름
# 명령줄이 모델마다 스스로 붙이는 도구(코드 실행 · 파일 고치기 · 다른 에이전트 · 그림 보기)를 빼는 자리 — 깃발로는 안 꺼져 모델 정보에서 뺀다
CATALOG_DROPS = {"tool_mode": None, "apply_patch_tool_type": None, "multi_agent_version": None, "experimental_supported_tools": [],
                 "supports_search_tool": False, "shell_type": "disabled", "model_messages": None}
OFF = ("apps", "browser_use", "computer_use", "goals", "hooks", "image_generation", "memories", "plugins", "shell_tool", "sleep_tool",
       "tool_suggest", "unified_exec", "view_image")
SETTINGS = """{catalog}model = {model}
model_reasoning_effort = "{effort}"
model_instructions_file = {say}
web_search = "live"
approval_policy = "never"
sandbox_mode = "read-only"
project_doc_max_bytes = 0
include_apps_instructions = false
include_permissions_instructions = false
include_environment_context = false
{provider}
[history]
persistence = "none"
[analytics]
enabled = false
[skills]
include_instructions = false
[agents]
enabled = false
[tools]
experimental_request_user_input = {{ enabled = false }}
[features]
{off}
[mcp_servers.{server}]
command = {python}
args = {args}
env_vars = {env}
default_tools_approval_mode = "approve"
tool_timeout_sec = {tool_s}
"""
SPENT = (re.compile(GA.SPENT), "회사 API 의 이번 달 예산이 다 차서 지금은 답할 수 없습니다. Copilot 을 쓰시면 PC 의 대화창에서 「Teams 에이전트 Copilot 으로 바꿔 줘」라고 하시면 됩니다")
REASONS = (SPENT,
           (re.compile(r"usage limit|rate limit|quota|\b429\b", re.I), "Codex 사용 한도가 차서 지금은 답할 수 없습니다"),
           (re.compile(r"\b401\b|unauthorized|not logged in", re.I), "Codex 로그인이나 회사 키가 거절됐습니다"),
           (re.compile(r"connection refused|error sending request|stream disconnected", re.I), "Codex 연결이 안 됩니다. 회사 연결 프로그램이 켜져 있는지 봐 주세요"))


def user_home() -> pathlib.Path:
    return pathlib.Path(os.environ.get("CODEX_HOME") or pathlib.Path.home() / ".codex")


def user_settings() -> dict[str, Any]:
    """사용자의 Codex 설정 — 없으면 빈 것."""
    try:
        return tomllib.loads((user_home() / "config.toml").read_text(encoding="utf-8-sig"))
    except FileNotFoundError:
        return {}
    except (OSError, ValueError) as e:
        raise B.Failed("Codex 설정 파일을 못 읽었습니다", str(e)) from None


def link_of(settings: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    """(연결 이름, 옮길 칸) — 따로 정한 연결이 없으면 ("", {})."""
    name = settings.get("model_provider") or ""
    got = (settings.get("model_providers") or {}).get(name) or {}
    return (name, {k: got[k] for k in PROVIDER_KEYS if k in got}) if got else ("", {})


def key_of(link: dict[str, Any]) -> dict[str, str]:
    """연결이 쓰는 열쇠를 {환경 변수 이름: 값}으로 — 사용자 환경 변수가 먼저고 이 프로세스가 든 값이 다음이다(설치기가 심기 전에 뜬 앱에서
    띄우면 없거나 옛것이다)."""
    env_key = link.get("env_key")
    if not env_key:
        return {}
    value = user_env(env_key, os.environ.get(env_key, "")).strip()
    if not value:
        raise B.Failed(f"Codex 가 쓸 회사 키(환경 변수 {env_key})가 이 PC 에 없습니다. 설치기를 다시 돌려 주세요")
    return {env_key: value}


def env(given: dict[str, str], link: dict[str, Any]) -> dict[str, str]:
    """자식의 환경 — 물려받은 열쇠(``OWN_KEY``)는 빼고 그 연결의 것만 넣는다."""
    return {k: v for k, v in given.items() if k.upper() != OWN_KEY} | key_of(link)


def program() -> pathlib.Path:
    found = shutil.which("codex")
    if not found:
        raise B.Failed("Codex CLI 가 이 PC 에 없습니다. 설치기에서 Codex 를 골라 깔아 주세요")
    return pathlib.Path(found)


def command() -> list[str]:
    """npm 으로 깐 것이면 node 로 바로 부른다 — ``.cmd`` 를 거치면 여러 줄인 글이 인자로 못 건너간다."""
    found, node = program(), shutil.which("node")
    script = found.parent / "node_modules" / "@openai" / "codex" / "bin" / "codex.js"
    return [node, str(script)] if node and script.is_file() else [str(found)]


def by_key() -> bool:
    """로그인이 아니라 이어 둔 연결의 열쇠로 묻나 — 누구의 사용량인가를 가른다."""
    return bool(link_of(user_settings())[1].get("env_key"))


def ready() -> str:
    command(), light()
    name, link = link_of(user_settings())
    if key_of(link):
        return name
    if not link and not (user_home() / LOGIN).is_file():
        raise B.Failed("Codex 에 로그인돼 있지 않습니다. codex login 으로 로그인해 주세요")
    return name or "ChatGPT 로그인"


def toml(value: Any) -> str:
    """TOML 한 값. 글 · 수 · 참거짓 · 목록은 JSON 의 꼴이 TOML 에서도 같은 뜻이고, 표만 다르다."""
    if isinstance(value, dict):
        return "{" + ", ".join(f"{json.dumps(k)} = {toml(v)}" for k, v in value.items()) + "}"
    return json.dumps(value, ensure_ascii=False)


def _provider_lines(settings: dict[str, Any]) -> str:
    name, link = link_of(settings)
    lines = [f"model_provider = {toml(name)}", f"[model_providers.{toml(name)}]", *(f"{k} = {toml(v)}" for k, v in link.items())] if name else []
    sandbox = (settings.get("windows") or {}).get("sandbox")
    return "\n".join(lines + ([f"[windows]\nsandbox = {toml(sandbox)}"] if sandbox else []))


def _catalog(folder: pathlib.Path, model: str) -> str:
    """줄인 모델 정보를 쓰고 그것을 가리키는 설정 줄을 낸다. 명령줄이 제 모델 정보를 안 내면 빈 글 — 도구가 몇 개 더 실릴 뿐 답은 한다."""
    try:
        done = B.run([*command(), "debug", "models", "--bundled"], "", folder / WORK, B.child_env(CODEX_HOME=str(folder)), CATALOG_S)
        found = next(m for m in json.loads(done.stdout)["models"] if m["slug"] == model)
    except (B.Failed, ValueError, KeyError, TypeError, StopIteration):
        return ""
    drops = {k: v for k, v in CATALOG_DROPS.items() if k in found}
    (folder / CATALOG).write_text(json.dumps({"models": [{**found, **drops}]}, ensure_ascii=False), encoding="utf-8")
    return f"model_catalog_json = {toml((folder / CATALOG).as_posix())}\n"


def prepare(folder: pathlib.Path, intro: str, shared: bool = False, only: Iterable[str] | None = None, model: str = "", room: str = "") -> None:
    (folder / WORK).mkdir()
    (folder / SAY).write_text(intro, encoding="utf-8", newline="\n")
    settings = user_settings()
    python, *args = tool_command(shared, only, room)
    text = SETTINGS.format(
        catalog=_catalog(folder, model or light()), model=toml(model or light()), effort=DEEPER if model else EFFORT, say=toml((folder / SAY).as_posix()), provider=_provider_lines(settings),
        off="\n".join(f"{name} = false" for name in OFF), server=SERVER, python=toml(python), args=toml(args),
        env=toml(sorted(k for k in B.child_env() if not SECRET.search(k))), tool_s=TOOL_S)
    (folder / "config.toml").write_text(text, encoding="utf-8", newline="\n")


_LOGIN_HELD = threading.Lock()      # 로그인 파일의 새로 받기 열쇠는 한 번 쓰면 죽는다 — 두 방이 함께 빌리면 뒤엣것이 거절된다


@contextlib.contextmanager
def lent(folder: pathlib.Path) -> Iterator[dict[str, str]]:
    """그 대화의 홈으로 띄울 환경 — 로그인으로 쓰는 PC 면 그동안만 로그인 파일을 빌려 둔다."""
    _, link = link_of(user_settings())
    login = user_home() / LOGIN
    lends = not link.get("env_key") and login.is_file()
    with _LOGIN_HELD if lends else contextlib.nullcontext(), borrowed(login, folder / LOGIN, give_back=True) if lends else contextlib.nullcontext():
        yield env(B.child_env(CODEX_HOME=str(folder)), link)


def attached(pictures: Iterable[pathlib.Path]) -> list[str]:
    """물음에 그림을 붙이는 인자 — ⚠ ``-i`` 는 뒤에 오는 말을 다 그림으로 삼킨다. 이 뒤에는 깃발이 와야 한다."""
    return [arg for path in pictures for arg in ("-i", str(path))]


def call(folder: pathlib.Path, session: str, text: str, before: B.Used, model: str = "", pictures: Iterable[pathlib.Path] = ()) -> B.Answer:
    """물음 하나 — ``before`` 는 이 대화가 앞에서 쓴 합이다."""
    cmd = [*command(), "exec", *(["resume"] if session else []), *attached(pictures), "--json", "--skip-git-repo-check", *([session] if session else []), "-"]
    with lent(folder) as given:
        done = B.run(cmd, text, folder / WORK, given, B.ASK_S)
    return _answer(done, before, model or light())


def _answer(done: subprocess.CompletedProcess[str], before: B.Used, model: str) -> B.Answer:
    """명령줄이 낸 사건 줄들에서 답 — 마지막 말이 답이고, 그 앞의 말은 찾는 동안의 혼잣말이다."""
    events = B.events(done.stdout)
    items = [e.get("item") or {} for e in events if e.get("type") == "item.completed"]
    said = [i.get("text") or "" for i in items if i.get("type") == "agent_message"]
    if done.returncode or not said or not said[-1].strip():
        told = [e.get("message") or (e.get("error") or {}).get("message") or "" for e in events if e.get("type") in ("error", "turn.failed")]
        raise B.refused(REASONS, " ".join(told) or done.stderr)
    session = next((e.get("thread_id") for e in events if e.get("type") == "thread.started"), "")
    got = next((e.get("usage") for e in reversed(events) if e.get("type") == "turn.completed"), None)
    if not got:
        return B.Answer(said[-1], model, session)
    used = B.Used(got.get("input_tokens", 0), got.get("cached_input_tokens", 0), got.get("output_tokens", 0))
    calls = 1 + sum(i.get("type") in LOOKUPS for i in items)      # 도구를 한 번 쓸 때마다 모델이 한 번 더 불린다
    return B.Answer(said[-1], model, session, used, (used - before).input // calls)
