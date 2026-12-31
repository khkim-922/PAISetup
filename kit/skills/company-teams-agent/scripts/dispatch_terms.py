"""파견서의 조건을 앱의 실행 옵션으로 옮기고, 그 앱이 못 거는 것을 사람 말로 낸다 — 깃발의 표는 agent-envelope 의 ``launch_options`` 가 든다.

부르는 꼴::

    tool = tool_of(sheet)                     # 어느 앱인가 — 못 쓰면 까닭을 든 ``agent_run.Failed``
    terms = terms_of(sheet, tool, place)      # ``Terms`` — 옵션, 자식의 환경을 고치는 손
    lines = cannot(sheet, tool, place)        # 못 거는 조건과, 다른 분도 말을 거는 대화가 가진 켠 사람의 것 — 한 줄에 하나. 재 보기만 한다
    alone(sheet)                              # 켠 사람의 말만 듣나
    rereads(held, sheet, state)               # 하던 대화에서 그렇게 고치면 앱이 앞말을 처음부터 다시 읽나
    lines = opened(sheet, terms)              # 돌릴 수 있게 연 명령
"""

from __future__ import annotations

from itertools import pairwise
from pathlib import Path
from types import ModuleType
from typing import NamedTuple

import agent_codex
import dispatch_app as W
import dispatch_book as B
import dispatch_gate as G
from agent_beside import SKILLS
from agent_run import Failed
from dispatch_place import GOT, NoPlace, Place, ready
from dispatch_sheet import APPS, AS_OWNER, CALLED, DRIVE, EMPTY, HELPERS, ISSUES, MINE, NONE, OTHERS, OWNER, PICKED, SEP, SHELL, WEB, Sheet
from launch_options import ALL, Conditions, Options, Skills, but, only, options
from skill_kinds import DROP, UNKNOWN, chosen, menu, picks, table, told
from teams_rooms import SELF_CHAT

GIT_OPENED = ("status", "diff", "log", "show", "add", "commit")      # 제 워크트리에서 여는 것
GIT_CLOSED = ("push", "merge")                                       # 켠 사람이 지휘소에서 한다
GIT_REACHES = ("git * --no-index*", "git * --output*")               # 읽는 git 명령이 저장소 밖의 파일을 읽거나 쓰는 깃발
GATE = "gate"
RUNS = ("python", "powershell", "pwsh", "sh", "bash", "node")        # 스킬의 스크립트를 부르는 머리
SKILL_RUN = 'python -X utf8 -I "<실은 스킬의 폴더>/scripts/…" … — 경로는 「/」 로 적는다. 스킬의 글이 시키는 다른 꼴도 된다'
DRIVE_HAND = SKILLS / "company-teams" / "scripts" / "company_drive.py"
DRIVE_RUN = 'python -X utf8 -I "{hand}" <find | get | put> … — 켠 사람의 클라우드 파일을 찾고 받고 올린다(인자는 --help). 받을 때는 --to "{to}" 를 댄다. 올리기는 켠 사람만 허락한다'
DRIVE_SHOWN = "켠 사람이 여는 OneDrive · 팀 사이트의 파일(그 대화가 올리면 이 PC 의 파일도)"
OWNS = "reads-mine"                                                  # 스킬이 제 머리말에 적는 칸 — 켠 사람의 권한으로 무엇을 읽나
ISSUE_OPENED = ("list", "view", "create", "comment")
SHOWN = f"{{who}} 말을 거는 대화가 켠 사람의 권한으로 읽는다 — {{what}}. 무엇을 스스로 하고 무엇을 여쭐지는 「{OTHERS}」 의 글을 읽고 그 대화가 판단한다. 아예 못 읽게 하는 길: {{how}}"
LESS = "「스킬」 이나 「도구」 에서 뺀다"
NOT_SHUT = f"다 열린 파견이라, 뺀 스킬도 그 대화가 스스로 열 수 있다 — 막으려면 `--weight \"{PICKED}\"` 를 함께 댄다"
CALLERS = "그 방의 누구든 이름을 부르거나 답장해"
ANYONE = "그 방의 누구든"
MAKER = "제작자 {maker} 님이"
TO_OWNER, NO_MAKER = f"「듣는 말={OWNER}」 으로 바꾼다", f"`--maker \"{MINE}\"` 으로 제작자를 거둔다"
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


def alone(sheet: Sheet) -> bool:
    """켠 사람의 말만 듣나 — 제작자의 말은 「듣는 말」 이 무엇이든 듣고, 켠 사람과의 1:1 방에는 다른 분이 없다."""
    return sheet.conv == SELF_CHAT or sheet.listens == OWNER and not sheet.maker_id


def _shown(sheet: Sheet) -> list[str]:
    """다 연 파견은 이름을 댈 것이 없다 — 보내기 전에 표로 보인다. Codex 로 못 박은 파견은 가린 채로는 스킬의 명령을 못 돌려 나갈 것이 없다. 켠 사람의 앱을 따르는 파견은 지금 Codex 라도 말한다 — 앱이 바뀔 때는 조건을 다시 안 잰다."""
    if alone(sheet) or not sheet.fenced or APPS.get(sheet.app) == APPS["Codex"]:
        return []
    owned = [x for name in loaded(sheet) for x in told(SKILLS / name / "SKILL.md").get(OWNS, ())]
    what = dict.fromkeys([*owned, *([DRIVE_SHOWN] if DRIVE in sheet.tools else [])])
    who = MAKER.format(maker=sheet.maker) if sheet.listens == OWNER else CALLERS if sheet.listens == CALLED else ANYONE
    how = SEP.join(way for way, on in ((LESS, True), (TO_OWNER, sheet.listens != OWNER), (NO_MAKER, sheet.maker_id)) if on)
    return [SHOWN.format(who=who, how=how, what=SEP.join(what))] if what else []


def _skills(sheet: Sheet) -> Skills:
    """파견서에 고른 일의 성격 → 실을 스킬의 이름. 띄울 때마다 푼다. 빼는 쪽은 남는 스킬이 기대는 것까지 빼지 않는다."""
    if isinstance(sheet.skills, str):
        return sheet.skills
    kind, words = sheet.skills
    names, unknown = chosen(words)
    unknown += [w for w in words if w.startswith(DROP)]      # 파견서는 빼는 말을 「빼고 다」 로 따로 적는다
    if unknown:
        raise Failed(f"{UNKNOWN.format(words=SEP.join(unknown))}\n{menu()}")
    if kind == "only":
        return only(*sorted(names))
    told = table()
    named = {name for name, x in told.items() if picks(name, x, words)}
    return but(*sorted(set(told) - chosen(set(told) - named)[0]))


def loaded(sheet: Sheet) -> list[str]:
    """실은 스킬의 이름들."""
    got, every = _skills(sheet), table()
    if isinstance(got, str):
        return list(every) if got == ALL else []
    kind, names = got
    return [name for name in every if (name in names) == (kind == "only")]


def _commands(sheet: Sheet) -> list[str]:
    git = [f"git {sub} *" for sub in GIT_OPENED] if sheet.tree else []
    repos = [x.removeprefix(ISSUES).strip() for x in sheet.tools if x.startswith(f"{ISSUES} ")]
    return [*git, *(f"gh issue {verb} --repo {repo} *" for repo in repos for verb in ISSUE_OPENED)]


def _skill_runs(sheet: Sheet) -> list[str]:
    """실은 스킬의 스크립트를 부르는 꼴 — 스킬이 선 자리는 앱마다 달라 폴더의 이름으로 짚는다. Claude 의 규칙은 「\\」 로 적은 경로를 못 맞춰, 부르는 꼴(``SKILL_RUN``)이 「/」 를 시킨다."""
    return [f"{run} *{name}{slash}scripts{slash}*" for name in loaded(sheet) if any((SKILLS / name).glob("scripts/*")) for run in RUNS for slash in "/\\"]


def _drive_runs(sheet: Sheet) -> list[str]:
    return [f"python *company-teams{slash}scripts{slash}{DRIVE_HAND.name}*" for slash in "/\\"] if DRIVE in sheet.tools else []


def _closed(commands: list[str]) -> list[str]:
    return [*GIT_REACHES] if any(c.startswith("git ") for c in commands) else []


def _homes(sheet: Sheet) -> tuple[str, ...]:
    """스킬의 글을 읽을 폴더들 — SKILL.md 가 제 곁의 글과 다른 스킬의 글을 열라고 시킨다."""
    roots = dict.fromkeys((SKILLS, *(Path.home() / home / "skills" for home in (".claude", ".copilot", ".agents"))))
    return () if sheet.skills == NONE else tuple(root.as_posix() for root in roots if root.is_dir())


def _conditions(sheet: Sheet, place: Place, commands: list[str]) -> Conditions:
    if not sheet.fenced:
        return Conditions(norms=sheet.norms, skills=_skills(sheet), banned=GIT_CLOSED if sheet.tree else ())
    shell = SHELL in sheet.tools
    writes = (*sheet.writes, *((".",) if sheet.tree or sheet.place == EMPTY else ()))      # 제 폴더에는 적는다 — 스킬에 넘길 글과 방에 붙일 파일을 거기 짓는다
    shown = [("read", True), ("web", WEB in sheet.tools), ("edit", bool(writes)), ("shell", shell or bool(commands)), ("agent", HELPERS in sheet.tools), ("skill", sheet.skills != NONE)]
    return Conditions(norms=sheet.norms, skills=_skills(sheet), fenced=True, read=(*place.reads, *_homes(sheet)), write=writes, commands=None if shell else tuple(commands),
                      tools=tuple(name for name, on in shown if on), banned=GIT_CLOSED if shell or sheet.tree else (), closed=tuple(_closed(commands)), mcp=False,
                      sealed=not sheet.norms and sheet.skills == NONE)


def terms_of(sheet: Sheet, tool: ModuleType, place: Place) -> Terms:
    commands = [*_commands(sheet), *_skill_runs(sheet), *_drive_runs(sheet)]
    gated = tool.KIND == APPS["Copilot"] and sheet.fenced and bool(commands) and SHELL not in sheet.tools
    names = agent_codex.user_settings().get("mcp_servers") or {} if tool.KIND == APPS["Codex"] else ()
    got = options(tool.KIND, _conditions(sheet, place, commands), place.cwd, gate=G.NAME if gated else "", mcp_names=names)
    return Terms(got, G.Gate(B.folder(sheet.id) / GATE, commands, _closed(commands)) if gated else None)


def _front(sheet: Sheet, tool: ModuleType) -> list[str]:
    """앞말보다 앞에 서는 조건 — 앱은 앞에서부터 같은 데까지만 캐시에서 싸게 읽는다."""
    place = ready(sheet)
    args = terms_of(sheet, tool, place).options.args
    flags = [*(i for i, x in enumerate(args) if x.startswith("-")), len(args)]
    return [str(place.cwd), *(one for i, j in pairwise(flags) if tool.FRONT.match(one := " ".join(args[i:j])))]


def rereads(held: Sheet, sheet: Sheet, state: B.State) -> bool:
    tool = W.TOOLS.get(state.app)
    if not tool or not state.session or state.passed or not tool.rereads(state.session):
        return False
    try:
        return _front(held, tool) != _front(sheet, tool)
    except (Failed, NoPlace):                    # 앞 파견서로는 이제 못 띄운다 — 없어진 폴더나 스킬을 빼는 고침이다
        return True


def cannot(sheet: Sheet, tool: ModuleType, place: Place) -> list[str]:
    return [*terms_of(sheet, tool, place).options.unheld, *_shown(sheet), *([NOT_SHUT] if not sheet.fenced and sheet.skills[0] == "but" else []), *([SHELL_WIDE] if sheet.fenced and SHELL in sheet.tools and (sheet.reads or sheet.writes or sheet.listens != OWNER) else [])]


def opened(sheet: Sheet, terms: Terms) -> list[str]:
    """돌릴 수 있게 연 명령을 부르는 꼴 — 앱은 무엇이 열렸는지 대화에 알리지 않는다."""
    head = f"{G.NAME} " if terms.gate else ""
    drive = [DRIVE_RUN.format(hand=DRIVE_HAND.as_posix(), to=(B.folder(sheet.boss or sheet.id) / GOT).as_posix())] if DRIVE in sheet.tools else []
    return [head + c for c in (*(x.replace(" *", " …") for x in _commands(sheet)), *([SKILL_RUN] if _skill_runs(sheet) else []), *drive)] if sheet.fenced else []
