"""Teams 에이전트가 어느 AI 로 하나 — 고름은 일일 보고와 하나를 함께 쓴다(``app_choice``). 여기는 이 에이전트에 되나를 재고, 가벼운 답과 업무 모드가 각각 무엇으로 · 누구의
사용량으로 도는지 말로 짓는다. 가벼운 답은 Copilot 이나 Codex, 업무 모드는 Copilot 이나 Claude 로 시작하고 방에서 그 자리만 바꾼다(``agent_work_asking``).

부르는 꼴::

    here = sides()                     # {갈래: 되나 · 까닭 · 이름 · 누구의 사용량} — 가벼운 답이 자다. 그것이 안 되면 에이전트를 켤 수 없다
    got = settle(here, was_on)         # 어느 쪽인가 — 안 정해졌고 둘 다 되면 여쭌다. 아무것도 안 적는다
    text = change(kind, here)          # 사람이 고르신 쪽으로 바꾼다 — 일일 보고도 함께 바뀐다. 그쪽이 안 되면 Failed
    lines = now()                      # {"light", "work"} — 지금 무엇으로 도나, 못 쓰면 까닭
"""

from __future__ import annotations

import agent_codex
import agent_copilot
import agent_run as B
import agent_talk as K
import agent_work_tool as W
import app_sides as AS  # 일일 보고의 자리는 agent_beside 가 sys.path 에 넣었다
from app_choice import scheduled
from brief_const import CLI_CLAUDE, CLI_COPILOT
from clock import utc_now
from menu_switches import apply_app
from secretary_base import home

SIDES = {"copilot": CLI_COPILOT, "api": CLI_CLAUDE}
CHATGPT = "쓰시는 ChatGPT 요금제의 사용량"


def _side(finger, name: str, pays: str) -> AS.Side:
    try:
        finger.ready()
    except B.Failed as e:
        return AS.Side(False, str(e), name, pays)
    return AS.Side(True, "", name, pays)


def _codex_pays() -> str:
    try:
        return "회사 API 키의 사용량" if agent_codex.by_key() else CHATGPT
    except B.Failed:
        return "회사 API 키의 사용량"


def sides() -> dict[str, AS.Side]:
    pays = _codex_pays()
    api = AS.api_name()[0]
    other = _side(agent_codex, api if AS.gateway() else "Codex 와 Claude", pays)
    if other.works and agent_codex.by_key() and (why := AS.company_refusal()):
        other = other._replace(works=False, why=why, blocked=True)
    return {CLI_COPILOT: _side(agent_copilot, "Copilot", AS.COPILOT_PAYS), CLI_CLAUDE: other}


def settle(here: dict[str, AS.Side], was_on: bool) -> AS.Settled:
    api = here[CLI_CLAUDE]
    return AS.settle(home(), here, CLI_CLAUDE if was_on and (api.works or api.blocked) else "")      # 보고를 걸어 두셔서 여쭙지 않고 켠 에이전트다 — 보고를 내리신 뒤 다시 켜도 쓰던 쪽이다


def change(kind: str, here: dict[str, AS.Side]) -> str:
    if not here[kind].works:
        raise B.Failed(f"바꾸지 않았습니다. {here[kind].why}")
    said, refused = apply_app(home(), kind == CLI_COPILOT, utc_now(), works=not scheduled(home()))      # 보고를 걸어 두셨으면 보고도 그쪽으로 서나를 본다
    if refused:
        raise B.Failed(said)
    return said


def now() -> dict[str, str]:
    got = {}
    try:
        ai = K.ready()["ai"]
        got["light"] = f"{ai} — {AS.COPILOT_PAYS if ai == agent_copilot.NAME else _codex_pays()}"
    except B.Failed as e:
        got["light"] = f"안 된다 — {e} {e.detail}".rstrip()
    try:
        tool = W.tool_now()
        W.program(tool)
        got["work"] = f"{tool.NAME} — {AS.COPILOT_PAYS if tool.KIND == CLI_COPILOT else AS.api_name()[1]}"
    except B.Failed as e:
        got["work"] = f"안 된다 — {e} {e.detail}".rstrip()
    return got
