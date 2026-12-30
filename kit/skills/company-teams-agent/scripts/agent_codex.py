"""이 PC 의 Codex — 어디 깔렸고, 어느 연결 · 어느 열쇠로 묻나. 명령줄을 짓고 사건을 읽는 것은 ``dispatch_codex`` 다.

    ready()                               # 물을 수 있나 — 없으면 까닭을 든 Failed
    given = env(given, link_of(user_settings()))      # 자식의 환경 — 그 연결의 열쇠를 넣는다
    [*command(), "exec", …]               # 부르는 머리

열쇠 값은 파일에 안 쓰고 띄우는 자식의 환경에만 넣는다.
"""

from __future__ import annotations

import json
import os
import pathlib
import shutil
import tomllib
from typing import Any

import agent_run as B
from app_choice import user_env  # 일일 보고의 자리는 agent_beside 가 sys.path 에 넣었다

OWN_KEY = "CODEX_API_KEY"     # 이 값이 있으면 Codex 가 로그인 대신 그 열쇠의 계정으로 묻는다
LOGIN = "auth.json"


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


def link_of(settings: dict[str, Any]) -> dict[str, Any]:
    """설정이 고른 연결 — 따로 정한 것이 없으면 빈 것."""
    return (settings.get("model_providers") or {}).get(settings.get("model_provider") or "") or {}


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


def ready() -> None:
    command()
    link = link_of(user_settings())
    if not key_of(link) and not link and not (user_home() / LOGIN).is_file():
        raise B.Failed("Codex 에 로그인돼 있지 않습니다. codex login 으로 로그인해 주세요")


def toml(value: Any) -> str:
    """TOML 한 값. 글 · 수 · 참거짓 · 목록은 JSON 의 꼴이 TOML 에서도 같은 뜻이고, 표만 다르다."""
    if isinstance(value, dict):
        return "{" + ", ".join(f"{json.dumps(k)} = {toml(v)}" for k, v in value.items()) + "}"
    return json.dumps(value, ensure_ascii=False)
