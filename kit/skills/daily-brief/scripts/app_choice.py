"""일일 보고가 쓸 앱 — Claude 인가 Copilot 인가를 가르는 한 자리. 아침 보고와 맡긴 일(`unattended/launch_base.pick_cli`), 창 머리의 부탁(`asks`),
창이 보이는 스위치(`state`)가 함께 부른다. 부를 때마다 다시 가른다 — 시각표에 적힌 명령줄은 걸 때의 바탕일 뿐이라, 사람이 앱을 옮기면 따라간다.

    want = wanted(folder)                        # Want(kind, picked) — 먼저 쓸 앱과 그것이 사람이 고르신 것인가. 가릴 것이 없으면 kind 가 ""
    cell = choice(folder)                        # 고르신 것 {on(Copilot 인가), chosen, set} — 안 고르셨으면 빈 것
    write_choice(folder, cell)                   # 고르신 것을 적는다
    value = user_env("PAISETUP_WORK", held)     # 설치기가 심은 사용자 환경값 — 없으면 이 프로세스가 든 값(held)

차례 — 사람이 고르신 것 · 회사 PC 에서 설치 때 Copilot 을 고르고 로그인까지 마쳤으면 Copilot · Copilot 으로 걸어 둔 시각표. 파일과 환경값만
본다 — 그 앱이 이 PC 에서 도나는 띄우는 쪽이 잰다.
"""

from __future__ import annotations

import json
import os
import pathlib
import sys
from typing import Any, NamedTuple

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))   # 곁의 brief_const.py · store.py — `-I` 로 돌아도 싣는다
import brief_const as C  # noqa: E402
import store as S  # noqa: E402

USER_ENV_KEY = "Environment"                     # HKEY_CURRENT_USER 아래 — 사용자 환경값
SITE_ENV = "PAISETUP_SITE"                       # 설치기가 심는 자리 값
SITE_COMPANY = "inside"                          # 그 값이 이것이면 회사 PC 다
PICK_ENV = "PAISETUP_PICK"                       # 설치 때 고른 제품들 — 쉼표로 잇는다
LOGIN_RECORD = ("Claude Code Setup", "copilot-login.ok")   # %LOCALAPPDATA% 아래 — 설치기가 Copilot 로그인이 끝나면 남기는 완료 기록


class Want(NamedTuple):
    """먼저 쓸 앱 — `kind` 갈래(`CLI_CLAUDE` · `CLI_COPILOT` · 가릴 것이 없으면 "")와 사람이 고르신 것인가(`picked`). 고르신 앱은 못 띄워도 다른
    앱으로 넘기지 않는다 — 어느 쪽 한도를 쓰는지 모르게 된다. `unread` 는 고르신 것을 적은 파일이 있는데 못 읽었나다 — 그때의 `kind` 는 고르심을
    모르는 채 가른 것이라, 쓰는 쪽이 그렇다고 말한다."""
    kind: str
    picked: bool
    unread: bool = False


def user_env(name: str, held: str) -> str:
    """사용자 환경값 — 윈도 레지스트리 `HKCU\\Environment` 를 먼저, 그다음 이 프로세스가 든 값(`held` — 부르는 쪽이 읽어 준다). 설치기가 값을 심기 전에 뜬 프로세스(창 곁의 손 · 그
    손을 띄운 대화)는 옛 환경을 들고 있어 사용자 환경값이 진본이다. `%…%` 가 든 값(REG_EXPAND_SZ)은 푼다."""
    if os.name == "nt":
        try:
            import winreg
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, USER_ENV_KEY) as k:
                value, kind = winreg.QueryValueEx(k, name)
            if isinstance(value, str) and value.strip():
                return winreg.ExpandEnvironmentStrings(value) if kind == winreg.REG_EXPAND_SZ else value
        except OSError:
            pass
    return held


def company_copilot() -> bool:
    """회사 PC 에서 설치 때 Copilot 을 고르고 그 로그인까지 마쳤나 — 설치기에서 Copilot 은 처음에 꺼져 있어, 켜고 로그인한 것이 곧 사람의 고름이다."""
    local = os.environ.get("LOCALAPPDATA", "")
    site, picks = user_env(SITE_ENV, os.environ.get(SITE_ENV, "")), user_env(PICK_ENV, os.environ.get(PICK_ENV, ""))
    return (site.strip() == SITE_COMPANY and C.CLI_COPILOT in [p.strip() for p in picks.split(",")]
            and bool(local) and pathlib.Path(local, *LOGIN_RECORD).is_file())


def _read(folder: pathlib.Path | None, name: str) -> tuple[dict[str, Any], bool]:
    """사용자 폴더의 JSON 한 장 — (그 글, 있는데 못 읽었나). 없거나 못 읽으면 빈 것이다."""
    try:
        return (S.read_json(folder / name) if folder else None) or {}, False
    except S.Unreadable:
        return {}, True


def _chosen(folder: pathlib.Path | None) -> tuple[dict[str, Any], bool]:
    """(고르신 것 — 안 고르셨으면 빈 것, 있는데 못 읽었나)."""
    got, unread = _read(folder, C.APP_FILE)
    return (got, False) if isinstance(got.get("on"), bool) else ({}, unread or bool(got))


def choice(folder: pathlib.Path | None) -> dict[str, Any]:
    """사람이 고르신 앱 — {on(Copilot 인가), chosen(고른 때), set(적은 때)}. 안 고르셨거나 못 읽으면 빈 것."""
    return _chosen(folder)[0]


def write_choice(folder: pathlib.Path, cell: dict[str, Any]) -> None:
    """고르신 앱을 적는다 — 보고 시각표와 따로 산다: 보고를 안 걸었어도 부탁 단추가 따르고, 보고를 내렸다 다시 걸어도 남는다."""
    folder.mkdir(parents=True, exist_ok=True)
    S.replace(folder / C.APP_FILE, json.dumps(cell, ensure_ascii=False, indent=1).encode("utf-8"))


def wanted(folder: pathlib.Path | None) -> Want:
    """먼저 쓸 앱 — 머리말의 차례."""
    cell, unread = _chosen(folder)
    if cell:
        return Want(C.CLI_COPILOT if cell["on"] else C.CLI_CLAUDE, True)
    if company_copilot() or _read(folder, C.SCHEDULE_FILE)[0].get("cli") == C.CLI_COPILOT:
        return Want(C.CLI_COPILOT, False, unread)
    return Want("", False, unread)
