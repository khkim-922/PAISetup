"""이 PC 에서 Copilot 과 Claude(회사 PC 면 회사 API) 가운데 되는 쪽을 재어 하나로 정하고, 둘 다 되면 어느 쪽으로 할지 여쭙는 말과 안 되는 까닭 · 누구의 사용량으로 하는지의 말을 짓는다. 일일 보고의 첫 설정과 나의 Teams
에이전트(company-teams-agent)가 함께 쓴다.

    here = sides(home)                            # {갈래: Side(되나 · 안 되는 까닭 · 누구의 사용량)}
    got = settle(home, here, before="")       # Settled(갈래, 어떻게) — 아무것도 안 적는다. `before` 는 전부터 쓰던 갈래
    note(home, got)                               # 하나만 돼서 그것으로 한 것을 적는다 — 나중에 다른 쪽이 생겨도 말없이 안 바뀐다
    line = said(got, here) · question(here)       # 사람에게 할 말 · 여쭐 말

정한 쪽이 못 쓰게 돼도 여기도 부르는 쪽도 다른 쪽으로 넘기지 않는다 — 누구의 사용량으로 하는지 사람이 모르게 된다.
"""

from __future__ import annotations

import json
import pathlib
import subprocess
from datetime import datetime, timezone
from typing import NamedTuple

import launch_base as LB
import unattended_const as C
import gateway_ask as GA
from app_choice import SITE_COMPANY, copilot_home, scheduled, site, wanted, write_choice
from brief_schedule import cli_of, load
from proc_base import quiet

COPILOT_LOGIN = "config.json"
STATUS_S = 20  # Claude 에 로그인됐나 묻는 시한(초)
CHOSEN, KEPT, ONLY, ASK, NONE = "chosen", "kept", "only", "ask", "none"      # 고르신 것 · 전부터 쓰던 것 · 이것만 된다 · 여쭤야 한다 · 되는 것이 없다
OTHER = {C.CLI_COPILOT: C.CLI_CLAUDE, C.CLI_CLAUDE: C.CLI_COPILOT}
HOW = {CHOSEN: "고르신 {name} 입니다", KEPT: "쓰시던 {name} 입니다", ONLY: "{name} 입니다(이 PC 에 갖춰진 것이 그것뿐입니다)"}
COPILOT_PAYS = "쓰시는 Copilot 계정의 AI 크레딧"
BOTH = "일일 보고와 Teams 에이전트가 같은 것을 씁니다. 한쪽에서 바꾸시면 둘 다 바뀝니다"
QUESTION = "AI 를 어느 쪽으로 할까요? 이 PC 에서는 {copilot}({copilot_pays}) · {api}({api_pays}) 둘 다 됩니다. " + BOTH
MOVE = "{gone} 쪽은 지금 못 씁니다. {why}. {left}({pays}) 쪽으로 할까요? " + BOTH


class Side(NamedTuple):
    """한쪽 — 되나 · 안 되는 까닭과 다음 걸음 · 사람에게 대는 이름 · 누구의 사용량으로 하나 · 갖춰져 있는데 지금 답만 안 오나(예산은 달이 바뀌면 풀린다)."""
    works: bool
    why: str
    name: str
    pays: str
    blocked: bool = False


class Settled(NamedTuple):
    kind: str
    how: str


def gateway() -> bool:
    """Claude 가 로그인 대신 이어 둔 주소에 열쇠로 묻나."""
    return bool(GA.linked(GA.BASE_URL_ENV))


def company_refusal() -> str:
    """회사 PC 의 회사 API 가 지금 답하지 않는 까닭 — 답하거나 회사 API 를 안 쓰면 ""."""
    return GA.refusal() if gateway() and site() == SITE_COMPANY else ""


def api_name() -> tuple[str, str]:
    """(API 쪽을 사람에게 대는 이름, 누구의 사용량인가)."""
    if gateway():
        return ("회사 API", "회사 API 키의 사용량") if site() == SITE_COMPANY else ("API", "이어 두신 API 키의 요금")
    return "Claude", "쓰시는 Claude 요금제의 사용량"


def program(home: pathlib.Path, kind: str) -> pathlib.Path | None:
    saved = cli_of(load(home)[0])
    return saved.path if saved and saved.kind == kind and LB.usable(kind, saved.path) else LB.find_program(kind, None)


def _claude(home: pathlib.Path) -> Side:
    name, pays = api_name()
    path = program(home, C.CLI_CLAUDE)
    if path is None:
        return Side(False, "Claude Code 가 이 PC 에 없습니다. 설치 프로그램에서 골라 깔아 주세요", name, pays)
    if why := company_refusal():
        return Side(False, why, name, pays, True)
    try:
        done = subprocess.run([str(path), "auth", "status", "--json"], capture_output=True, stdin=subprocess.DEVNULL, timeout=STATUS_S, **quiet())
        out = json.loads(done.stdout)
    except (OSError, ValueError, subprocess.TimeoutExpired):
        out = {}                                   # 그 명령이 없는 옛 판이다 — 로그인을 못 물었으니 된다고 본다
    if isinstance(out, dict) and out.get("loggedIn") is False and not gateway():
        return Side(False, "Claude 에 로그인돼 있지 않습니다. Claude 를 열어 로그인해 주세요", name, pays)
    return Side(True, "", name, pays)


def _copilot(home: pathlib.Path) -> Side:
    name, pays = C.APP_NAMES[C.CLI_COPILOT], COPILOT_PAYS
    if program(home, C.CLI_COPILOT) is None:
        return Side(False, "Copilot CLI 가 이 PC 에 없습니다. 설치 프로그램에서 골라 깔아 주세요", name, pays)
    if not copilot_account():
        return Side(False, "Copilot 에 로그인돼 있지 않습니다. 명령 창에서 copilot login 으로 로그인해 주세요", name, pays)
    return Side(True, "", name, pays)


def copilot_account() -> str:
    """Copilot CLI 가 지금 쓰는 계정 — 로그인을 안 했거나 못 읽으면 ""."""
    return (copilot_config().get("lastLoggedInUser") or {}).get("login") or ""


def copilot_config() -> dict:
    """Copilot CLI 가 로그인을 적어 두는 설정 파일 — 없거나 못 읽으면 빈 것. `//` 줄은 덜고 읽는다."""
    try:
        text = (copilot_home() / COPILOT_LOGIN).read_text(encoding="utf-8-sig")
        got = json.loads("\n".join(x for x in text.splitlines() if not x.lstrip().startswith("//")))
        return got if isinstance(got, dict) else {}
    except (OSError, ValueError):
        return {}


def sides(home: pathlib.Path) -> dict[str, Side]:
    return {C.CLI_COPILOT: _copilot(home), C.CLI_CLAUDE: _claude(home)}


def settle(home: pathlib.Path, here: dict[str, Side], before: str = "") -> Settled:
    """어느 쪽으로 할지 — 정해진 것이 있으면 그것, 없으면 되는 하나, 둘 다 되면 여쭌다. 저절로 정해진 쪽(`found`)이 부르는 쪽에서 안 되는데 다른 쪽은 되면
    그때도 여쭌다 — 사람이 고르신 적이 없다. 지금 답만 안 오는 쪽(`blocked`)도 갖춰진 것으로 센다 — 잠깐 막힌 것을 까닭으로 다른 쪽을 적어 두지 않는다."""
    want = wanted(home)
    if want.picked and not (want.found and not here[want.kind].works and here[OTHER[want.kind]].works):
        return Settled(want.kind, ONLY if want.found else CHOSEN)
    if want.picked:
        return Settled("", ASK)
    if want.kind:
        return Settled(want.kind, KEPT if scheduled(home) == want.kind else CHOSEN)
    if before or scheduled(home):
        return Settled(before or scheduled(home), KEPT)
    can = [kind for kind, side in here.items() if side.works or side.blocked]
    return Settled(can[0], ONLY) if len(can) == 1 else Settled("", ASK if can else NONE)


def note(home: pathlib.Path, got: Settled) -> None:
    """되는 것이 하나라 정해진 쪽을 적는다 — 이미 정해진 것과 못 읽은 것 위에는 안 쓴다."""
    want = wanted(home)
    if got.how == ONLY and not want.kind and not want.unread:
        now = datetime.now(timezone.utc).isoformat(timespec="milliseconds")
        write_choice(home, {"on": got.kind == C.CLI_COPILOT, "found": True, "chosen": now, "set": now})


def said(got: Settled, here: dict[str, Side]) -> str:
    """정해진 쪽을 사람에게 대는 말 — 어느 쪽 · 누구의 사용량 · 둘이 함께 쓴다는 것."""
    side = here[got.kind]
    return f"{HOW[got.how].format(name=side.name)}. 드는 것은 {side.pays}입니다. {BOTH}"


def question(here: dict[str, Side]) -> str:
    copilot, api = here[C.CLI_COPILOT], here[C.CLI_CLAUDE]
    if copilot.works != api.works:                 # 하나가 지금 안 된다(`settle`)
        gone, left = (api, copilot) if copilot.works else (copilot, api)
        return MOVE.format(gone=gone.name, why=gone.why, left=left.name, pays=left.pays)
    return QUESTION.format(copilot=copilot.name, copilot_pays=copilot.pays, api=api.name, api_pays=api.pays)
