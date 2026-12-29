"""Teams 에이전트가 어느 AI 로 하나 — 고름은 일일 보고와 하나를 함께 쓴다(``app_choice``). 여기는 이 에이전트에 되나를 재고, 고르신 쪽으로 바꾸고, 지금 누구의 사용량으로 도는지
말로 짓는다. 파견서가 앱을 따로 댄 파견은 그 앱으로 돈다.

부르는 꼴::

    here = sides()                     # {갈래: 되나 · 까닭 · 이름 · 누구의 사용량}
    got = settle(here, was_on)         # 어느 쪽인가 — 안 정해졌고 둘 다 되면 여쭌다. 아무것도 안 적는다
    text = change(kind, here)          # 사람이 고르신 쪽으로 바꾼다 — 일일 보고도 함께 바뀐다. 그쪽이 안 되면 Failed
    line = now() · why = why_not()     # 지금 무엇으로 도나 · 못 쓰는 까닭 — 되면 ""
"""

from __future__ import annotations

import agent_run as B
import dispatch_app as W
import app_sides as AS  # 일일 보고의 자리는 agent_beside 가 sys.path 에 넣었다
from app_choice import scheduled
from brief_const import CLI_CLAUDE, CLI_COPILOT
from clock import utc_now
from menu_switches import apply_app
from secretary_base import home

SIDES = {"copilot": CLI_COPILOT, "api": CLI_CLAUDE}


def sides() -> dict[str, AS.Side]:
    here = AS.sides(home())
    for tool in W.TOOLS.values():
        if (side := here.get(tool.KIND)) and side.works:
            try:
                tool.ready()
            except B.Failed as e:
                here[tool.KIND] = side._replace(works=False, why=str(e))
    return here


def settle(here: dict[str, AS.Side], was_on: bool) -> AS.Settled:
    api = here[CLI_CLAUDE]
    return AS.settle(home(), here, CLI_CLAUDE if was_on and (api.works or api.blocked) else "")      # 보고를 걸어 두셔서 여쭙지 않고 켠 에이전트다 — 보고를 내리신 뒤 다시 켜도 쓰시던 것을 잇는다


def change(kind: str, here: dict[str, AS.Side]) -> str:
    if not here[kind].works:
        raise B.Failed(f"바꾸지 않았습니다. {here[kind].why}")
    said, refused = apply_app(home(), kind == CLI_COPILOT, utc_now(), works=not scheduled(home()))      # 보고를 걸어 두셨으면 보고도 그쪽으로 서나를 본다
    if refused:
        raise B.Failed(said)
    return said


def why_not() -> str:
    try:
        W.program(W.tool_now())
    except B.Failed as e:
        return f"{e} {e.detail}".rstrip()
    return ""


def now() -> str:
    if why := why_not():
        return f"안 된다 — {why}"
    tool = W.tool_now()
    return f"{tool.NAME} — {AS.COPILOT_PAYS if tool.KIND == CLI_COPILOT else AS.api_name()[1]}"
