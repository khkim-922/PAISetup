"""아침 보고 · 맡긴 일 · 창 머리의 부탁을 Claude 로 할지 Copilot 으로 할지 부를 때마다 정한다 — 사람이 고르신 앱이 먼저고, 안 고르셨으면 회사 PC 에서 로그인까지 마친 Copilot, 그다음이 시각표에 적힌 Copilot 이다. 부를 때마다
다시 가른다 — 시각표에 적힌 명령줄은 걸 때의 바탕일 뿐이라, 사람이 앱을 옮기면 따라간다.

차례 — 사람이 고르신 것 · 회사 PC 에서 설치 때 Copilot 을 고르고 로그인까지 마쳤으면 Copilot · 처음 켤 때 되는 것이 하나라 정해진 것(`found`) ·
Copilot 으로 걸어 둔 시각표. 파일과 환경값만 본다 — 그 앱이 이 PC 에서 도나는 띄우는 쪽과 첫 설정(`unattended/app_sides`)이 잰다. Teams 에이전트
Teams 에이전트(company-teams)도 이 고름을 따른다.
"""

from __future__ import annotations

import json
import os
import pathlib
import shutil
from typing import Any, NamedTuple

import brief_const as C
import store as S

USER_ENV_KEY = "Environment"                     # HKEY_CURRENT_USER 아래 — 사용자 환경값
SITE_ENV = "PAISETUP_SITE"                       # 설치기가 심는 자리 값
SITE_COMPANY = "inside"                          # 그 값이 이것이면 회사 PC 다
PICK_ENV = "PAISETUP_PICK"                       # 설치 때 고른 제품들 — 쉼표로 잇는다
# 사람이 Copilot 의 대화에 정해 둔 허락 — 이 파일의 이 열쇠가 이 값이면 묻지 않고 다 하는 모드다. Copilot 은 `-p` 에 이 값을 안 먹여, 맡긴 일을
# 띄우는 손이 읽어 같은 뜻의 깃발로 옮긴다. 폴더는 환경값이 바꾼다
COPILOT_HOME_ENV = "COPILOT_HOME"
COPILOT_HOME_DIR, COPILOT_SETTINGS_FILE = ".copilot", "settings.json"
COPILOT_MODE_KEY, COPILOT_MODE_OPEN = "defaultPermissionMode", "allow-all"
LOGIN_RECORD = ("Claude Code Setup", "copilot-login.ok")   # %LOCALAPPDATA% 아래 — 설치기가 Copilot 로그인이 끝나면 남기는 완료 기록


class Want(NamedTuple):
    """먼저 쓸 앱 — `kind` 갈래(`CLI_CLAUDE` · `CLI_COPILOT` · 가릴 것이 없으면 "") · 사람이 고르신 것인가(`picked`) · 고르신 때(`chosen`). 고르신
    앱은 못 띄워도 다른 앱으로 넘기지 않는다 — 어느 쪽 한도를 쓰는지 모르게 된다. `unread` 는 고르신 것을 적은 파일이 있는데 못 읽었나다 — 그때의
    `kind` 는 고르심을 모르는 채 가른 것이라, 쓰는 쪽이 그렇다고 말한다. `found` 는 사람이 고르신 것이 아니라 되는 것이 하나라 정해진 것인가다."""
    kind: str
    picked: bool
    unread: bool = False
    chosen: str = ""
    found: bool = False


def user_env(name: str, held: str) -> str:
    """사용자 환경값 — 윈도 레지스트리 `HKCU\\Environment` 를 먼저, 없으면 이 프로세스가 든 값(`held` — 부르는 쪽이 읽어 준다). 설치기가 값을
    심기 전에 뜬 프로세스는 옛 환경을 들고 있어 레지스트리가 진본이다. `%…%` 가 든 값(REG_EXPAND_SZ)은 푼다."""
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


def site() -> str:
    """이 PC 의 자리 — 설치기가 심은 값(회사면 `SITE_COMPANY`), 안 심었으면 빈 글."""
    return user_env(SITE_ENV, os.environ.get(SITE_ENV, "")).strip()


def company_copilot() -> bool:
    """회사 PC 에서 설치 때 Copilot 을 고르고 그 로그인까지 마쳤나 — 설치기에서 Copilot 은 처음에 꺼져 있어, 켜고 로그인한 것이 곧 사람의 고름이다."""
    local = os.environ.get("LOCALAPPDATA", "")
    picks = user_env(PICK_ENV, os.environ.get(PICK_ENV, ""))
    return (site() == SITE_COMPANY and C.CLI_COPILOT in [p.strip() for p in picks.split(",")]
            and bool(local) and pathlib.Path(local, *LOGIN_RECORD).is_file())


def scheduled(folder: pathlib.Path | None) -> Any:
    """보고 시각표에 적힌 앱 — 안 걸렸거나 못 읽으면 None."""
    return S.read_or_empty(folder and folder / C.SCHEDULE_FILE)[0].get("cli")


def _chosen(folder: pathlib.Path | None) -> tuple[dict[str, Any], bool]:
    """(고르신 것 — 안 고르셨으면 빈 것, 있는데 못 읽었나)."""
    got, unread = S.read_or_empty(folder and folder / C.APP_FILE)
    return (got, False) if isinstance(got.get("on"), bool) else ({}, unread or bool(got))


def choice(folder: pathlib.Path | None) -> dict[str, Any]:
    """사람이 고르신 앱 — {on(Copilot 인가), chosen(고른 때), set(적은 때)}. 안 고르셨거나 못 읽으면 빈 것."""
    return _chosen(folder)[0]


def write_choice(folder: pathlib.Path, cell: dict[str, Any]) -> None:
    """고르신 앱을 적는다 — 보고 시각표와 따로 산다: 보고를 안 걸었어도 부탁 단추가 따르고, 보고를 내렸다 다시 걸어도 남는다."""
    folder.mkdir(parents=True, exist_ok=True)
    S.write_json(folder / C.APP_FILE, cell)


def wanted(folder: pathlib.Path | None) -> Want:
    """먼저 쓸 앱 — 머리말의 차례."""
    cell, unread = _chosen(folder)
    found = bool(cell.get("found"))
    if cell and not (found and company_copilot()):
        return Want(C.CLI_COPILOT if cell["on"] else C.CLI_CLAUDE, True, chosen=str(cell.get("chosen") or ""), found=found)
    if company_copilot() or scheduled(folder) == C.CLI_COPILOT:
        return Want(C.CLI_COPILOT, False, unread)
    return Want("", False, unread)


def copilot_home() -> pathlib.Path:
    return pathlib.Path(os.environ.get(COPILOT_HOME_ENV) or pathlib.Path.home() / COPILOT_HOME_DIR)


def copilot_open() -> bool:
    """사람이 Copilot 의 대화를 묻지 않고 다 하는 모드로 정해 두었나 — 설정이 없거나 못 읽거나 다른 값이면 거짓(입구로 간다)."""
    home = copilot_home()
    try:
        return json.loads((home / COPILOT_SETTINGS_FILE).read_text(encoding="utf-8-sig")).get(COPILOT_MODE_KEY) == COPILOT_MODE_OPEN
    except (OSError, ValueError, AttributeError):
        return False


def can_review(folder: pathlib.Path | None) -> bool:
    """묶어 둔 자료를 읽고 한 장을 짓는 일(검토서 · 회의 한 장)을 맡길 수 있나 — 사용자 폴더의 자료를 읽고 글을 쓰고, 검토는 다른 눈 둘을 따로 띄운다. Claude 는 되고, Copilot 은 다 하는
    모드로 정해 두신 PC 에서만 된다(입구로 거르는 모드는 회사 손만 열려 있다). 앱이 안 갈렸으면 띄우는 쪽의 차례대로 시각표에 적힌 것, PATH 의 claude 가 먼저다."""
    kind = wanted(folder).kind or scheduled(folder) or (C.CLI_CLAUDE if shutil.which(C.CLI_CLAUDE) else C.CLI_COPILOT)
    return kind == C.CLI_CLAUDE or copilot_open()
