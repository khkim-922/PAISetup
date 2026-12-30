"""대화 하나에 거는 조건(규범 · 스킬 · 읽을 폴더 · 고칠 폴더 · 돌릴 명령 · 도구)을 Claude · Copilot · Codex 명령줄의 제 옵션으로 옮기고, 그 앱이 못 거는 조건을 사람 말로 낸다.

    c = Conditions(fenced=True, norms=False, skills=NONE, read=("C:/docs",), write=(), commands=(), tools=("read",), mcp=False)
    got = options("claude", c, cwd)
    got.args        # 실행 파일 뒤에 붙일 깃발 — 모델 · 잇기 · 출력 꼴은 띄우는 쪽의 것이다
    got.settings    # Claude 에 `--settings` 파일로 넘길 것 — 비면 안 넘긴다
    got.stdin(text) # 표준 입력으로 줄 글
    got.drop_env    # 자식의 환경에서 걷을 이름
    got.unheld      # 이 앱이 못 거는 조건 — 한 줄에 하나

칸의 뜻은 셋이다 — ``None`` 은 가리지 않는다, 빈 것은 없다(읽기는 일하는 자리 안만), 든 것은 그것만. ``fenced`` 가 거짓이면 읽기 · 고치기 · 명령은 그 앱에 사용자가 정해 둔 대로다.
같은 대화를 이을 때마다 다시 건다 — 앞 차례의 조건은 남지 않는다.
"""

from __future__ import annotations

import fnmatch
import json
import os
from collections.abc import Iterable
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from skill_kinds import table

ALL, NONE = "all", "none"
Skills = str | tuple[str, tuple[str, ...]]      # ALL · NONE · only(…) · but(…)

# 도구의 갈래 → 앱마다의 이름. 앱이 새 도구를 들이면 여기만 는다
MCP = "mcp"      # 도구의 갈래와 함께 고르는 말 — 이어 둔 외부 연결
# 어떤 일에 어느 갈래가 드나 — 고르는 쪽이 보는 추천이다
TOOL_USES = {"공통": ("read", "shell", "skill"), "고치기": ("edit",), "웹 조사": ("web",), "보고서": ("web", "edit", "agent"), "다시 나눠 맡기기": ("agent",), "외부 연결이 드는 일": (MCP,)}
CLAUDE_TOOLS = {"read": ("Read", "Glob", "Grep"), "web": ("WebFetch", "WebSearch"), "edit": ("Edit", "Write"), "shell": ("Bash",), "agent": ("Agent",), "skill": ("Skill",)}
COPILOT_TOOLS = {"read": ("view", "glob", "rg"), "web": ("web_fetch",), "edit": ("apply_patch", "create", "edit", "str_replace_editor"),
                 "shell": ("powershell", "write_powershell", "read_powershell", "stop_powershell", "list_powershell", "bash", "write_bash", "read_bash", "stop_bash", "list_bash"),
                 "agent": ("task", "read_agent"), "skill": ("skill",)}
CLAUDE_TWINS = {"shell": ("PowerShell",), "edit": ("NotebookEdit",)}      # 앱이 스스로 싣는 같은 갈래의 도구 — 갈래째 뺄 때 함께 뺀다
NORM_FILES = ["**/CLAUDE.md", "**/CLAUDE.local.md", "**/AGENTS.md", "**/.claude/rules/**"]
MEMORY_FILES = ["**/memory/**/MEMORY.md"]        # 홈 CLAUDE.md 가 가져오는 메모리 목차
CLAUDE_SETTINGS = "settings.json"
SLASH_OFF = "--disable-slash-commands"          # 스킬을 다 뺀다 — ``/compact`` 같은 앱의 말도 함께 꺼진다
COPILOT_OPEN_ENV = "COPILOT_ALLOW_ALL"          # 이 값이 서 있으면 Copilot 이 아래의 막음을 안 지킨다
CMD_BREAKS = set('"&|<>^%')                     # 이 글자가 든 규칙은 윈도의 ``claude.cmd`` 를 인자로 못 지나 설정 파일에 싣는다
GATED = ("Bash(", "PowerShell(", "Edit(", "Write(", "Read(", "mcp__")

NO_NORMS = "{app} 는 규범을 빼고 띄우지 못한다 — 이 PC 의 규범이 실린다"
NO_PICK = "{app} 는 스킬을 골라 싣지 못한다 — 스킬 목록이 다 실린다"
NOT_OURS = "Codex 가 스스로 들고 있거나 이 PC 에 따로 둔 스킬은 빼지 못한다 — 함께 깔린 스킬만 뺐다"
NO_MCP = "{app} 에 이어 둔 다른 도구(MCP)를 다 끄지 못한다"
NO_READ = "Codex 는 읽을 폴더를 가리지 못한다 — 이 PC 의 파일을 다 읽을 수 있다"
NO_COMMANDS = "Codex 는 명령을 하나씩 가려 열지 못한다 — 회사 자료를 여는 명령은 돌지 않고, 다른 명령은 파일을 못 고치는 칸막이 안에서 돈다"
NO_GATE = "Copilot 은 명령을 이름으로만 가려, 고른 명령을 열지 않았다"
STILL_OPEN = "이 PC 의 설정이 늘 허락해 둔 것과 겹쳐 막지 못한다 — {rule}"


def only(*names: str) -> Skills:
    return ("only", names)


def but(*names: str) -> Skills:
    return ("but", names)


@dataclass(frozen=True)
class Conditions:
    norms: bool = True                          # 규범 · 룰 · 메모리
    memory: bool = True                         # 메모리 목차 — 빼도 규범은 남는다. Claude 만 가른다
    skills: Skills = ALL
    fenced: bool = False                        # 아래 읽기 · 고치기 · 명령을 거나
    read: tuple[str, ...] | None = None
    write: tuple[str, ...] | None = None        # 「.」 은 일하는 자리
    commands: tuple[str, ...] | None = None     # 돌릴 명령의 꼴 — 끝의 「 *」 뒤에는 인자가 와도 된다
    tools: tuple[str, ...] | None = None        # 보일 도구의 갈래(``CLAUDE_TOOLS`` 의 이름)
    hidden: tuple[str, ...] = ()                # 뺄 도구의 갈래 — 나머지는 앱이 싣는 대로 둔다. Claude 만 든다
    banned: tuple[str, ...] = ()                # 어떤 허락이 서도 막는 git 하위 명령
    closed: tuple[str, ...] = ()                # 연 꼴에 맞아도 막는 명령의 꼴 — 읽는 명령의 깃발 하나가 파일을 쓴다. Copilot 은 ``gate`` 의 입구가 막는다
    mcp: bool = True
    sealed: bool = False                        # Claude 가 이 PC 의 설정 · 규범 · 스킬을 원천으로 읽지 않고, 허락 규칙과 훅을 뺀 설정 사본만 받는다


@dataclass
class Options:
    args: list[str] = field(default_factory=list)
    settings: dict[str, Any] = field(default_factory=dict)
    unheld: list[str] = field(default_factory=list)
    drop_env: tuple[str, ...] = ()
    skills: tuple[str, ...] | None = None       # Claude 가 실을 스킬만 — 첫 줄로 알린다

    def stdin(self, text: str) -> str:
        if self.skills is None:
            return text
        rows = ({"type": "control_request", "request_id": "conditions", "request": {"subtype": "initialize", "skills": list(self.skills)}},
                {"type": "user", "message": {"role": "user", "content": text}, "parent_tool_use_id": None})
        return "".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows)


def options(app: str, c: Conditions, cwd: str | Path = ".", *, gate: str = "", mcp_names: Iterable[str] = ()) -> Options:
    """``gate`` 는 Copilot 이 명령을 하나씩 거를 입구의 이름 — 비면 고른 명령을 열지 않는다. ``mcp_names`` 는 Codex 에 이어 둔 MCP 의 이름들."""
    if app == "claude":
        return _claude(c, Path(cwd))
    return _copilot(c, gate) if app == "copilot" else _codex(c, mcp_names)


def git_rules(sub: str) -> list[str]:
    """git 하위 명령의 규칙을 두 셸마다 네 꼴 — 맨 꼴과 ``git -C <자리>`` 꼴. 가운데 ``*`` 뒤에는 ``:*`` 가 안 먹어 빈칸 ``*`` 로 잇고, ``git * push*`` 는 메시지에 그 낱말이 든 커밋까지 걸려 안 쓴다."""
    return [f"{shell}(git {form})" for shell in ("Bash", "PowerShell") for form in (f"{sub}:*", sub, f"-C * {sub} *", f"-C * {sub}")]


def _shown(tools: Iterable[str], names: dict[str, tuple[str, ...]]) -> list[str]:
    return [name for group in tools for name in names[group]]


def _rule_path(folder: str) -> str:
    """Claude 권한 규칙의 경로 — 맨 앞 ``//`` 가 절대 경로다."""
    if folder == ".":
        return "./**"
    text = Path(folder).as_posix().rstrip("/")
    return "/" + (f"/{text[0].lower()}{text[2:]}" if text[1:2] == ":" else text) + "/**"


# ── Claude ──────────────────────────────────────────────────────────────────
def _claude(c: Conditions, cwd: Path) -> Options:
    out = Options()
    if not c.mcp:
        out.args += ["--strict-mcp-config"]
    if c.fenced:
        out.args += ["--permission-mode", "dontAsk"]
    if c.sealed:
        out.args += ["--setting-sources", ""]
        out.settings = _copied()
    _claude_skills(out, c.skills)
    if not c.norms:
        out.settings |= {"claudeMdExcludes": NORM_FILES, "autoMemoryEnabled": False}
    elif not c.memory:
        out.settings |= {"claudeMdExcludes": MEMORY_FILES, "autoMemoryEnabled": False}
    if c.tools is not None:
        out.args += ["--tools", ",".join(_shown(c.tools, CLAUDE_TOOLS))]
    allowed, denied = _claude_allowed(c) if c.fenced else [], [*(rule for sub in c.banned for rule in git_rules(sub)), *(f"Bash({x})" for x in c.closed), *(name for g in c.hidden for name in (*CLAUDE_TOOLS[g], *CLAUDE_TWINS.get(g, ())))]
    if c.fenced:
        out.args += [x for folder in dict.fromkeys((*(c.read or ()), *(c.write or ()))) if folder != "." for x in ("--add-dir", str(folder))]
        if not c.sealed:
            out.settings["disableAllHooks"] = True
            theirs, open_ = _overlap(_standing(cwd), allowed, cwd)
            denied += theirs
            out.unheld += [STILL_OPEN.format(rule=rule) for rule in open_]
    _claude_rules(out, allowed, denied)
    return out


def _claude_skills(out: Options, skills: Skills) -> None:
    if skills == NONE:
        out.args += [SLASH_OFF]
    elif skills != ALL:
        kind, names = skills
        if kind == "only":
            out.args += ["--input-format", "stream-json"]
            out.skills = tuple(names)
        else:
            out.settings["skillOverrides"] = dict.fromkeys(names, "off")


def _claude_rules(out: Options, allowed: list[str], denied: list[str]) -> None:
    """허락과 막는 규칙을 깃발로 — 명령줄이 깨뜨릴 글자가 들면 설정 파일로 넘긴다."""
    if any(CMD_BREAKS & set(rule) for rule in (*allowed, *denied)):
        kept = out.settings.get("permissions") or {}
        out.settings["permissions"] = {**kept, "allow": allowed, "deny": [*(kept.get("deny") or []), *denied]}
    else:
        out.args += ["--allowedTools", ",".join(allowed)] if allowed else []
        out.args += ["--disallowedTools", *denied] if denied else []


def _claude_allowed(c: Conditions) -> list[str]:
    groups = c.tools if c.tools is not None else tuple(CLAUDE_TOOLS)
    out: list[str] = []
    for group in groups:
        names = CLAUDE_TOOLS[group]
        if group == "read":
            out += names if c.read is None else [f"Read({_rule_path(f)})" for f in c.read]
        elif group == "edit":
            out += names if c.write is None else [f"{name}({_rule_path(f)})" for name in names for f in c.write]
        elif group == "shell":
            out += names if c.commands is None else [f"Bash({pattern})" for pattern in c.commands]
        else:
            out += names
    return out


def _settings_file() -> Path:
    return Path(os.environ.get("CLAUDE_CONFIG_DIR") or Path.home() / ".claude") / CLAUDE_SETTINGS


def _read(path: Path) -> dict[str, Any]:
    try:
        got = json.loads(path.read_text(encoding="utf-8-sig"))
    except FileNotFoundError:
        return {}
    return got if isinstance(got, dict) else {}


def _copied() -> dict[str, Any]:
    """사용자 설정에서 허락 규칙만 빼고 훅을 끈 것 — 연결 · 모델 · 막는 규칙은 그대로 간다."""
    settings = _read(_settings_file())
    permissions = {k: v for k, v in (settings.get("permissions") or {}).items() if k != "allow"}
    return {**settings, "permissions": permissions, "disableAllHooks": True}


def _standing(cwd: Path) -> list[str]:
    """이 PC 의 설정이 늘 허락해 둔 규칙 — 건 조건 위에 더해져 서므로 하나씩 막는다."""
    files = [_settings_file(), *(folder / ".claude" / name for folder in (cwd, *cwd.parents) for name in (CLAUDE_SETTINGS, "settings.local.json"))]
    rules = dict.fromkeys(rule for path in dict.fromkeys(files) for rule in (_read(path).get("permissions") or {}).get("allow") or [])
    return [rule for rule in rules if rule.startswith(GATED) or "(" not in rule]


def _overlap(theirs: list[str], ours: list[str], cwd: Path) -> tuple[list[str], list[str]]:
    """(막을 규칙, 우리가 연 것과 겹쳐 못 막는 규칙) — 막음은 허락을 이겨, 겹친 것을 막으면 연 것까지 닫힌다."""
    def whole(rule: str) -> str:
        for short, folder in (("(./", cwd.absolute()), ("(~/", Path.home())):
            rule = rule.replace(short, f"({_rule_path(str(folder)).removesuffix('**')}")
        return rule.replace(":*)", "*)")

    def covers(wide: str, narrow: str) -> bool:
        a, b = whole(wide), whole(narrow)
        return a == b or "(" not in a and b.startswith(a + "(") or fnmatch.fnmatchcase(b, a)

    left = [rule for rule in theirs if not any(covers(own, rule) for own in ours)]      # 우리가 연 것 안에 드는 규칙은 새지 않는다
    both = [rule for rule in left if any(covers(rule, own) for own in ours)]
    return [rule for rule in left if rule not in both], both


# ── Copilot ─────────────────────────────────────────────────────────────────
def _copilot(c: Conditions, gate: str) -> Options:
    out = Options()
    groups = tuple(g for g in (c.tools if c.tools is not None else COPILOT_TOOLS) if g != "skill" or c.skills != NONE)
    if c.tools is not None:
        out.args += ["--available-tools", *_shown(groups, COPILOT_TOOLS)]
    elif c.skills == NONE:
        out.args += ["--excluded-tools", "skill"]
    if c.skills not in (ALL, NONE):
        out.unheld.append(NO_PICK.format(app="Copilot"))
    if not c.norms:
        out.args += ["--no-custom-instructions"]
    if not c.mcp and c.tools is None:           # 보일 도구를 대면 MCP 의 도구도 안 보인다
        out.args += ["--disable-builtin-mcps"]
        out.unheld.append(NO_MCP.format(app="Copilot"))
    if c.fenced:
        out.drop_env = (COPILOT_OPEN_ENV,)
        if "web" in groups:
            out.args += ["--allow-tool=web_fetch", "--allow-all-urls"]
        out.args += ["--allow-all-paths"] if c.read is None else [x for folder in dict.fromkeys((*c.read, *(c.write or ()))) if folder != "." for x in ("--add-dir", str(folder))]
        out.args += _copilot_opened(c, groups, gate, out.unheld)
    out.args += [f"--deny-tool=shell(git {sub})" for sub in c.banned]
    return out


def _copilot_opened(c: Conditions, groups: tuple[str, ...], gate: str, unheld: list[str]) -> list[str]:
    out: list[str] = []
    if "edit" in groups:
        out += ["--allow-tool=write"] if c.write is None else [f"--allow-tool=write({Path(f).as_posix() if f != '.' else '.'}/**)" for f in c.write]
    if "shell" in groups and c.commands is None:
        out += ["--allow-tool=shell"]
    elif c.commands and gate:
        out += [f"--allow-tool=shell({gate}:*)"]
    elif c.commands:
        unheld.append(NO_GATE)
    return out


# ── Codex ───────────────────────────────────────────────────────────────────
def _codex(c: Conditions, mcp_names: Iterable[str]) -> Options:
    out, sets = Options(), []
    if c.fenced:
        inner = [Path(f).as_posix() for f in c.write or () if f != "."]
        sets += [f'sandbox_mode="{"danger-full-access" if c.write is None else "workspace-write" if c.write else "read-only"}"', 'approval_policy="never"']
        sets += [f"sandbox_workspace_write.writable_roots={json.dumps(inner, ensure_ascii=False)}"] if inner else []
        out.unheld += [NO_READ] if c.read is not None else []
        out.unheld += [NO_COMMANDS] if c.commands else []
    if not c.mcp:
        sets += ["features.apps=false", "features.plugins=false", *(f"mcp_servers.{name}.enabled=false" for name in mcp_names)]
    if c.tools is not None:
        sets += [f'web_search="{"live" if "web" in c.tools else "disabled"}"']
    if not c.norms:
        out.unheld.append(NO_NORMS.format(app="Codex"))
    if c.skills == NONE:
        sets += ["skills.include_instructions=false"]
    elif c.skills != ALL:
        kind, names = c.skills                  # 「그것만」은 없고 하나씩 끄기만 있다
        off = names if kind == "but" else [name for name in table() if name not in names]
        out.unheld += [NOT_OURS] if kind == "only" else []
        sets += [f"skills.config=[{', '.join(f'{{name={json.dumps(n)}, enabled=false}}' for n in off)}]"]
    out.args = [x for one in sets for x in ("-c", one)]
    return out
