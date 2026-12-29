"""파견서의 조건을 앱의 실행 옵션으로 옮기고, 그 앱이 못 거는 것을 사람 말로 낸다 — 깃발의 표는 agent-envelope 의 ``launch_options`` 가 든다.

부르는 꼴::

    tool = tool_of(sheet)                     # 어느 앱인가 — 못 쓰면 까닭을 든 ``agent_run.Failed``
    terms = terms_of(sheet, tool, place)      # ``Terms`` — 옵션, 자식의 환경을 고치는 손
    lines = cannot(sheet, tool, place)        # 못 거는 조건 — 한 줄에 하나. 재 보기만 한다
    lines = opened(sheet, terms)              # 돌릴 수 있게 연 명령
"""

from __future__ import annotations

import re
from types import ModuleType
from typing import NamedTuple

import agent_codex
import dispatch_app as W
import dispatch_book as B
import dispatch_gate as G
import dispatch_hands as H
from agent_run import Failed
from dispatch_place import Place
from dispatch_sheet import APPS, AS_OWNER, HELPERS, ISSUES, NONE, OWNER, SEP, SHELL, WEB, Sheet
from launch_options import Conditions, Options, Skills, but, only, options
from skill_kinds import UNKNOWN, chosen, menu, picks, table

GIT_OPENED = ("status", "diff", "log", "show", "add", "commit")      # 제 워크트리에서 여는 것
GIT_CLOSED = ("push", "merge")                                       # 켠 사람이 지휘소에서 한다
GIT_REACHES = ("git * --no-index*", "git * --output*")               # 읽는 git 명령이 저장소 밖의 파일을 읽거나 쓰는 깃발
GATE = "gate"
SCRIPT = re.compile(r"[\w-]+\.(?:py|ps1)\b")
ISSUE_OPENED = ("list", "view", "create", "comment")
NO_HAND = "스킬 {name} 에는 여기서 열 수 있는 명령이 없다"
SHELL_WIDE = "「명령」을 열면 폴더 칸이 명령에는 안 걸린다 — 명령은 이 PC 의 어디든 읽고 고칠 수 있다"


class Terms(NamedTuple):
    options: Options
    gate: G.Gate | None            # Copilot 이 명령을 하나씩 거를 입구 — 안 쓰면 None

    def env(self, given: dict[str, str]) -> dict[str, str]:
        kept = {k: v for k, v in given.items() if k.upper() not in self.options.drop_env}
        return G.found(kept, self.gate) if self.gate else kept


def tool_of(sheet: Sheet) -> ModuleType:
    if sheet.app == AS_OWNER:
        return W.tool_now()
    tool = next(t for t in W.TOOLS.values() if t.KIND == APPS[sheet.app])
    W.usable(tool)
    return tool


def _hands(sheet: Sheet) -> tuple[list[str], list[str]]:
    """(그 회사 스킬들의 명령, 열 수 있는 명령이 없는 스킬) — 누가 물어도 켠 사람의 것이 안 나가는 명령이 있는 스킬은 그것만 연다."""
    if not sheet.hands:
        return [], []
    got = {**H.opened(), **H.opened(shared=True)}
    return list(dict.fromkeys(c for x in sheet.hands for c in got.get(x, []))), [x for x in sheet.hands if not got.get(x)]


def _skills(sheet: Sheet) -> Skills:
    """파견서에 고른 일의 성격 → 실을 스킬의 이름. 띄울 때마다 푼다. 빼는 쪽은 남는 스킬이 기대는 것까지 빼지 않는다."""
    if isinstance(sheet.skills, str):
        return sheet.skills
    kind, words = sheet.skills
    names, unknown = chosen(words)
    if unknown:
        raise Failed(f"{UNKNOWN.format(words=SEP.join(unknown))}\n{menu()}")
    if kind == "only":
        return only(*sorted(names))
    told = table()
    named = {name for name, x in told.items() if picks(name, x, words)}
    return but(*sorted(set(told) - chosen(set(told) - named)[0]))


def _commands(sheet: Sheet) -> list[str]:
    got = [f"git {sub} *" for sub in GIT_OPENED] if sheet.tree else []
    repos = [x.removeprefix(ISSUES).strip() for x in sheet.tools if x.startswith(f"{ISSUES} ")]
    return [*got, *_hands(sheet)[0], *(f"gh issue {verb} --repo {repo} *" for repo in repos for verb in ISSUE_OPENED)]


def _closed(commands: list[str]) -> list[str]:
    """연 스크립트의 명령 가운데 막을 꼴 — 읽는 명령에 파일을 쓰는 깃발을 붙인 것이 여기서 걸린다."""
    names = {name for c in commands for name in SCRIPT.findall(c)}
    reaches = [*GIT_REACHES] if any(c.startswith("git ") for c in commands) else []
    return [*reaches, *(rule for rule in H.CLOSED if names & set(SCRIPT.findall(rule)))]


def _conditions(sheet: Sheet, place: Place, commands: list[str]) -> Conditions:
    if not sheet.fenced:
        return Conditions(norms=sheet.norms, skills=_skills(sheet), banned=GIT_CLOSED if sheet.tree else ())
    shell = SHELL in sheet.tools
    writes = (*sheet.writes, *((".",) if sheet.tree else ()))
    shown = [("read", True), ("web", WEB in sheet.tools), ("edit", bool(writes)), ("shell", shell or bool(commands)), ("agent", HELPERS in sheet.tools), ("skill", sheet.skills != NONE)]
    return Conditions(norms=sheet.norms, skills=_skills(sheet), fenced=True, read=place.reads, write=writes, commands=None if shell else tuple(commands),
                      tools=tuple(name for name, on in shown if on), banned=GIT_CLOSED if shell or sheet.tree else (), closed=tuple(_closed(commands)), mcp=False,
                      sealed=not sheet.norms and sheet.skills == NONE)


def terms_of(sheet: Sheet, tool: ModuleType, place: Place) -> Terms:
    commands = _commands(sheet)
    gated = tool.KIND == APPS["Copilot"] and sheet.fenced and bool(commands) and SHELL not in sheet.tools
    names = agent_codex.user_settings().get("mcp_servers") or {} if tool.KIND == APPS["Codex"] else ()
    got = options(tool.KIND, _conditions(sheet, place, commands), place.cwd, gate=G.NAME if gated else "", mcp_names=names)
    return Terms(got, G.Gate(B.folder(sheet.id) / GATE, commands, _closed(commands)) if gated else None)


def cannot(sheet: Sheet, tool: ModuleType, place: Place) -> list[str]:
    return [*terms_of(sheet, tool, place).options.unheld, *(NO_HAND.format(name=x) for x in _hands(sheet)[1]), *([SHELL_WIDE] if sheet.fenced and SHELL in sheet.tools and (sheet.reads or sheet.writes or sheet.listens != OWNER) else [])]


def opened(sheet: Sheet, terms: Terms) -> list[str]:
    """돌릴 수 있게 연 명령을 부르는 꼴 — 앱은 무엇이 열렸는지 대화에 알리지 않는다."""
    head = f"{G.NAME} " if terms.gate else ""
    return [head + c.replace(" *", " …") for c in _commands(sheet)] if sheet.fenced else []
