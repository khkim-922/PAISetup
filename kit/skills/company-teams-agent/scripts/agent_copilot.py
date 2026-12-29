"""이 PC 의 Copilot CLI — 어디 깔렸고, 어느 계정으로 묻나. 명령줄을 짓고 사건을 읽는 것은 ``dispatch_copilot`` 이다.

    company_account()                     # 회사 계정으로 로그인해 두었나 — 아니면 까닭을 든 Failed
    turn_to_company()                     # 사용자의 Copilot 이 회사 계정으로 돌게 한다
    showed(event)                         # 붙인 그림을 모델에 실었다는 사건인가
    [*command(), …]                       # 부르는 머리

묻는 곳은 회사 계정(로그인 이름에 ``_`` 가 든 것)뿐이다 — 개인 계정을 쓰고 있어도 회사 계정이 함께 로그인돼 있으면 그리로 바꾼다.
"""

from __future__ import annotations

import json
import os
import pathlib
import re
import shutil
from collections.abc import Iterable

import agent_run as B
from app_sides import copilot_account, copilot_config  # 일일 보고의 자리는 agent_beside 가 sys.path 에 넣었다

TO_MODEL = "images and they have been attached"      # 그림을 받는 모델에 그림을 실을 때 Copilot 이 넘기는 글에 스스로 더하는 말
NOT_SEEN = "이 PC 의 Copilot 이 그림을 모델에 건네지 않아 못 봤습니다. 그림의 내용을 글로 적어 주시면 그것으로 답하겠습니다"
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


def company_account() -> None:
    """방의 말이 회사 밖 계정으로 안 나가게 묻는 순간마다 본다. 보기만 하고, 그 계정으로 돌게 하는 것은 ``turn_to_company`` 다."""
    if not _company():
        raise B.Failed("Copilot 이 회사 계정으로 로그인돼 있지 않습니다. 로그인은 방에서 못 하고, 자리에서 PC 에 copilot login 을 쳐 회사 계정을 넣으셔야 합니다", f"(지금: {copilot_account() or '없음'})")


def _company() -> dict:
    """회사(EMU) 계정만 로그인 이름에 _ 가 든다. 쓰는 중인 것이 먼저고, 아니면 함께 로그인돼 있는 것이다."""
    held = copilot_config()
    return next((x for x in (held.get("lastLoggedInUser"), *(held.get("loggedInUsers") or [])) if isinstance(x, dict) and "_" in str(x.get("login") or "")), {})


def turn_to_company() -> None:
    """사용자의 Copilot 이 회사 계정으로 돌게 한다 — Copilot 에서 ``/user switch`` 로 고르는 것과 같은 칸이다. 이미 그 계정이면 안 건드린다."""
    held, found = copilot_config(), _company()
    if not found or held.get("lastLoggedInUser") == found:
        return
    path = user_home() / "config.json"
    swap = path.with_name(f"{path.name}.bot-tmp")
    try:
        swap.write_text(json.dumps({**held, "lastLoggedInUser": found}, ensure_ascii=False, indent=2), encoding="utf-8", newline="\n")
        os.replace(swap, path)
    except OSError as e:
        raise B.Failed("Copilot 을 회사 계정으로 바꾸지 못했습니다. 자리에서 Copilot 을 열어 /user switch 로 회사 계정을 골라 주세요", type(e).__name__) from None
    finally:
        swap.unlink(missing_ok=True)


def attached(pictures: Iterable[pathlib.Path]) -> list[str]:
    """물음에 그림을 붙이는 인자."""
    return [arg for path in pictures for arg in ("--attachment", str(path))]


def showed(event: dict) -> bool:
    """그림을 모델에 실었다고 Copilot 이 적은 사건인가. ⚠ 답만 봐서는 그림을 보고 한 말인지 지어낸 말인지 모른다 — 붙인 물음에 이 사건이 없으면 못 본 것으로 친다. 그 말의 꼴이 바뀌면 못 봤다고 하는 쪽으로 틀린다."""
    return event.get("type") == "user.message" and TO_MODEL in str((event.get("data") or {}).get("transformedContent") or "")
