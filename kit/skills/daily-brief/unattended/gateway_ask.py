"""회사 API 가 지금 정말 답하나를 짧은 물음 하나로 시켜 보고, 안 되면 이번 달 예산이 찼다 · 키를 안 받는다 · 답이 없다 가운데 어느 것인지 사람에게 할 말로 낸다. 못 가른 답(모르는 모델 · 분당 한도)은 된다고 본다. 모델 목록을 묻는 것으로는 막힌
예산을 못 가려, 가장 짧은 물음 하나를 실제로 시켜 본다.

    linked(BASE_URL_ENV)      # Claude 가 로그인 대신 쓰는 연결의 값 — 안 이어 두었으면 ""
    refusal()                 # 답하면 "", 안 하면 사람에게 할 말

못 가른 답(모르는 모델 · 분당 한도)은 된다고 본다 — 막힌 것이 뚜렷할 때만 안 된다고 한다.
"""

from __future__ import annotations

import http.client
import json
import pathlib
import urllib.error
import urllib.request

from app_choice import user_env

BASE_URL_ENV = "ANTHROPIC_BASE_URL"
KEY_ENVS = ("ANTHROPIC_AUTH_TOKEN", "ANTHROPIC_API_KEY")      # 설치기가 심는 이름 · 회사 안내대로 손으로 이은 PC 의 이름
CLAUDE_SETTINGS = (".claude", "settings.json")
MODEL = "claude-haiku-5.5"                # 답이 오나만 보니 Claude 가운데 가장 싼 것으로. 게이트웨이 목록의 철자 — 하이픈 이름은 회사 프록시를 지날 때만 통한다
WAIT_S = 30  # 회사 API 의 답을 기다리는 시한(초)
SPENT = "비용 한도"                        # 예산이 막힌 429 를 분당 한도의 429 와 가르는 글 — 게이트웨이가 하는 말이다
NO_BUDGET = "회사 API 의 이번 달 예산이 다 차서 답이 오지 않습니다"
NO_KEY = "회사 API 가 이 PC 의 키를 받아 주지 않습니다. 키가 회수됐을 수 있습니다"
NO_ANSWER = "회사 API 에서 답이 오지 않습니다"


def linked(name: str) -> str:
    """이어 둔 연결의 값 — Claude 설정의 `env` 가 먼저고 사용자 환경값이 다음이다(Claude Code 가 읽는 차례). 이 프로세스가 든 값은 안 본다 — 대화 앱은 제
    주소를 거기에 넣어 띄운다."""
    try:
        kept = json.loads(pathlib.Path.home().joinpath(*CLAUDE_SETTINGS).read_text(encoding="utf-8-sig")).get("env", {}).get(name)
    except (OSError, ValueError, AttributeError):
        kept = ""
    return str(kept or "").strip() or user_env(name, "").strip()


def refusal() -> str:
    key = next(filter(None, map(linked, KEY_ENVS)), "")
    if not key:                               # 다른 길로 이은 PC 다 — 여기서 잴 수 없다
        return ""
    body = {"model": MODEL, "max_tokens": 16, "messages": [{"role": "user", "content": "1"}]}
    ask = urllib.request.Request(linked(BASE_URL_ENV).rstrip("/") + "/v1/messages", json.dumps(body).encode("utf-8"),
                                 {"content-type": "application/json", "anthropic-version": "2023-06-01", "x-api-key": key, "authorization": f"Bearer {key}"})
    try:
        with urllib.request.build_opener(urllib.request.ProxyHandler({})).open(ask, timeout=WAIT_S) as got:
            got.read()
    except urllib.error.HTTPError as e:
        return _why(e)
    except (OSError, ValueError, http.client.HTTPException):      # 시한 · 끊김 · 안 닿음 · 주소가 주소가 아니다
        return NO_ANSWER
    return ""


def _why(e: urllib.error.HTTPError) -> str:
    if e.code in (401, 403):
        return NO_KEY
    if e.code >= 500:                         # 회사 프록시는 게이트웨이에 못 닿은 것도 이 답으로 낸다
        return NO_ANSWER
    try:
        said = e.read().decode("utf-8", "replace")
    except (OSError, http.client.HTTPException):
        said = ""
    return NO_BUDGET if e.code == 429 and SPENT in said else ""
