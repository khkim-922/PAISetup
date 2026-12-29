"""에이전트가 이 PC 에 깔린 스킬을 여는 손 — 스킬의 이름과 한 줄, 안내 글, 회사 손의 읽는 명령. 도구 ``agent_tool`` · 에이전트의 소개 글 ``agent_words`` · 답하는 두 AI 가 부른다.

부르는 꼴::

    cmd = tool_command(shared, only, room)                  # 이 손을 도구로 띄우는 명령줄 — 답하는 두 AI 의 설정이 함께 쓴다. ``only`` 를 주면 그 스킬들만 열고, ``room`` 을 주면 그 방을 읽는 도구가 붙는다
    lines = said()                                          # {스킬 이름: 무엇을 하는 스킬인가} — 이름 차례
    lines = described()                                     # {스킬 이름: 설명 전체} — 어떤 말에 그 스킬을 쓰는지까지
    text = setup()                                          # 이 에이전트를 켜고 쓰는 법 — ``guide(SETUP)`` 도 이 글이다
    names = readable()                                      # 그 가운데 에이전트가 부를 읽는 명령이 있는 스킬
    text = guide("company-mail")                            # 그 스킬의 안내 글과 에이전트가 부를 수 있는 명령
    text = look("company-mail", ["mail.py", "list"], "")    # 읽는 명령 하나를 돌린 답

열린 명령은 아침 보고(daily-brief 의 사람 없는 실행)가 여는 것에서 보고 창 · 업무 파일을 쓰는 것을 빼고 오늘 보고 · 업무 파일 읽기(company-work 의 ``now.py``)를
더한 것이다 — 표도 거르는 자도 그쪽 것을 쓴다. 켠 사람이 아닌 이의 물음(``shared``)에는 누가 써도 켠 사람의 것이 안 나가는 것(``SHARED``)만 연다 — 나머지는
켠 사람의 메일 · 일정 · 결재 · 문서라, 남의 물음에 열리면 그 사람의 것이 방에 나간다. ``SHARED`` 는 에이전트가 사람에게 된다고 말하는 것이라 아침 보고의 표에 기대지 않고
여기서 연다 — 보고가 안 쓰게 된 읽기가 에이전트에서 말없이 닫히지 않는다. 바꾸는 명령은 회의실 넣기(``BOOKS`` — 미리 보기의 열쇠가 있어야 넣는다)만 열리고, 나머지 바꾸는
명령 · 보내는 명령 · 이 스킬의 명령(Teams 채팅 · 이 에이전트)은 닫혀 있다 — 물음이 온 방의 글만은 도구 ``room``(``agent_room_read``)이 읽는다. 그 방 사람이 이미 보는 글이다. 받은 낱말은 셸을 거치지 않고 그대로 인자가 된다.
``Closed`` 의 글은 모델이 읽고 다음 걸음을 고를 말이다.
"""

from __future__ import annotations

import pathlib
import re
import sys
from collections.abc import Iterable
from typing import NamedTuple

HERE = pathlib.Path(__file__).resolve().parent
SKILLS = HERE.parents[1]
HOMES = tuple(pathlib.Path.home() / app / "skills" for app in (".claude", ".agents", ".copilot"))      # 사람이 손수 만든 스킬이 서는 자리 — 업무 모드의 앱이 읽는 스킬 폴더다
import agent_run as B  # noqa: E402

BRIEF = SKILLS / "daily-brief"
sys.path += [str(BRIEF / "scripts"), str(BRIEF / "unattended")]   # 이 차례다 — 두 폴더에 같은 이름의 파일이 있고, 싣는 것들이 기대는 것은 scripts 쪽이다
import claude_launch as L  # noqa: E402
import unattended_const as U  # noqa: E402
from brief_hand import allowed, rules  # noqa: E402
from secretary_base import home  # noqa: E402
from state import ecm_from  # noqa: E402
from store import Unreadable, read_json  # noqa: E402

SAID = re.compile(r"^description:[ \t]*(.+)$", re.M)
ONE_SIDED = re.compile(r"^(disable-model-invocation:[ \t]*true|user-invocable:[ \t]*false)", re.M)   # 사람이 이름으로만 부르거나 모델만 쓰는 스킬 — 방에서 물을 일이 아니다
# 지도에 안 싣는 스킬 — 개발 · 저장소의 일과 글 · 계획의 방법. 이름으로 빼고 나머지는 다 싣는다: 설명의 낱말로 고르면 그 낱말이 없는 업무 스킬이 말없이 빠진다
NOT_WORK = frozenset(("adr-and-source-together", "agent-envelope", "borrow-spec-as-pair", "check-design", "code-impact", "code-optimize", "config-repo-start", "doc-audit",
                      "explain-the-essence", "issue-write", "memory-stocktake", "norm-design", "plan-depth", "release-dist", "repo-docs", "session-handover", "skill-from-standard"))
SHARED = {"directory.py": ("company-directory", ("find",)), "meeting_room.py": ("company-meeting-room", ("free", "rooms", "day", "preview", "book")),
          "regulation.py": ("company-regulation", ("recent", "find", "tree", "search", "read"))}      # 스크립트 → (스킬, 누가 불러도 켠 사람의 것이 안 나가는 명령)
OWNERS = {"board.py": ("company-board", ("boards", "list", "search", "read", "comments"))}      # 켠 사람의 물음에만 더 여는 명령 — 아침 보고의 표에 없는 것
BOOKS = ("Bash(*meeting_room.py*preview*)", "Bash(*meeting_room.py*book*)")      # 아침 보고는 막고 에이전트는 여는 회의실 넣기 — 고치기 · 취소는 그대로 막힌다
NOW = ("company-work", "scripts", "now.py")   # 오늘 보고와 업무 파일을 한 번에 내는 읽는 명령
SETUP = "bot-setup"      # ``look`` 이 스킬처럼 내는 이 에이전트의 안내 — 켜는 차례 · 쓰는 법 · 알아 둘 것. 누가 물어도 같은 글이다
HEADS = re.compile(r"\A---\n.*?^---\n|<!-- drawn:head .*?<!-- /drawn:head -->\n", re.M | re.S)      # 안내 글에서 뺀다 — 스킬을 고르는 데 쓰는 이름과 설명(이미 골랐다), 에이전트에 닫힌 명령을 시키는 회사 일의 머리
SAID_ENDS = re.compile(r" — |\. |\.$|$")
OUT_BYTES = 32_000        # 도구가 한 번에 내는 글의 끝 — 회사 손이 스스로 나눠 내는 한 장(끝에 이어 읽는 법이 든다)과 가장 긴 안내 글이 통째로 든다
CUT = "\n…(여기서 줄였다 — 기간이나 찾을 말을 좁혀 다시 부른다)"
HAND_S = U.HAND_TIMEOUT_S   # 회사 손 한 번의 시한 — 먼저 끊으면 손이 세션을 받다 말아 다음 부름도 처음부터다
SERVER, TOOL, ROOM_TOOL = "company", "look", "room"      # 도구 서버의 이름 · 도구 이름들 — 명령줄마다 둘을 이어 부르는 꼴이 다르다. ``room`` 은 물음이 온 방의 글만 읽는다
ROOM_FLAG = "--room="     # 도구가 읽을 방 — 물음이 온 방 하나다. 없으면 ``room`` 도구가 없다
SHARED_FLAG = "--shared"  # 도구를 켠 사람이 아닌 이의 물음에 맞게 띄우는 깃발
ONLY_FLAG = "--only="     # 이 스킬들만 열라는 깃발 — 뒤에 이름을 쉼표로 잇는다. 이름이 없으면 하나도 안 연다
TOOL_S = HAND_S + B.KILLED_S          # 도구 한 번의 시한 — 손이 제 시한에 걸려 끊은 뒤 그 말을 낼 틈까지
FLAG = re.compile(r"(?<!\w)--?[A-Za-z][\w-]*")
DASHES = str.maketrans("–—―", "---")      # PowerShell 은 이 줄표들도 깃발의 머리로 읽는다
PYTHON = ["python", "-X", "utf8", "-I"]   # 열린 꼴의 머리 — 견줄 때 쓰고, 돌릴 때는 지금 도는 파이썬으로 바꾼다


class Closed(Exception):
    """에이전트에게 없는 것 — 그런 스킬 · 글이 없거나 닫힌 명령이다."""


class Opened(NamedTuple):
    """열린 명령 — ``policy`` 는 아침 보고의 거르는 자가 읽는 권한 꼴, ``scripts`` 는 스크립트 파일 이름 → (스킬, 앞에 올 낱말, 자리)."""
    policy: dict
    scripts: dict[str, tuple[str, list[str], pathlib.Path]]


def tool_command(shared: bool, only: Iterable[str] | None = None, room: str = "") -> list[str]:
    return [sys.executable, "-X", "utf8", "-I", str(HERE / "agent_tool.py"), *([SHARED_FLAG] if shared else []), *([] if only is None else [ONLY_FLAG + ",".join(only)]),
            *([ROOM_FLAG + room] if room else [])]


def described() -> dict[str, str]:
    """깔린 업무 스킬의 이름 → 설명 전체. 한쪽만 부르는 스킬(``ONE_SIDED``)과 업무가 아닌 스킬(``NOT_WORK``)은 뺀다."""
    got = {}
    for folder in (d for place in (SKILLS, *HOMES) if place.is_dir() for d in place.iterdir()):
        if folder.name in got or folder.name in NOT_WORK:
            continue
        try:
            text = (folder / "SKILL.md").read_text(encoding="utf-8-sig")
        except (OSError, UnicodeDecodeError):
            continue
        line = SAID.search(text)
        if line and not ONE_SIDED.search(text):
            got[folder.name] = line[1].strip().strip('"')
    return dict(sorted(got.items()))


def said() -> dict[str, str]:
    """깔린 업무 스킬의 이름 → 무엇을 하는 스킬인가."""
    return {name: _short(line) for name, line in described().items()}


def _short(line: str) -> str:
    """설명에서 무엇을 하는지 대는 구절 — 「—」나 마침표 앞까지이고, 괄호 안에서는 안 끊는다. 더 줄이면 할 수 있는 일이 빠져 못 한다고 답하게 된다."""
    heads = (line[:m.start()] for m in SAID_ENDS.finditer(line))
    return next(x for x in heads if x.count("(") == x.count(")") or x == line).removesuffix(" 부른다")


def setup() -> str:
    """처음 켜는 사람에게 보일 글."""
    return (HERE.parent / f"{SETUP}.md").read_text(encoding="utf-8").strip()


def _shared(command: str) -> bool:
    """누가 물어도 답이 같은 명령인가."""
    return any(command.split(name, 1)[1].lstrip('"').split()[:1] == [verb] for name, (_, verbs) in SHARED.items() if name in command for verb in verbs)


def opened(shared: bool = False) -> Opened:
    """지금 이 PC 에서 에이전트에 열린 명령."""
    hand = SKILLS / U.HAND_SKILL / pathlib.Path(*U.HAND_SCRIPT)
    p = L.places(hand if hand.is_file() else None, home())
    try:
        ecm = ecm_from(read_json(home() / U.SCHEDULE_FILE) or {})["on"]
    except Unreadable:
        ecm = False
    if not ecm:                       # 문서함 읽기는 창이 뜨는 동작이라 사람이 켜 둔 PC 에서만 연다 — 아침 보고와 같은 스위치다
        p.pop("ecm", None)
    now = SKILLS.joinpath(*NOW)
    if now.is_file():
        p["now"] = now
    writers = [p[name].as_posix() for name in ("window", "ticks", "work_writer")]
    opens = L.commands(p) + ([L.run(now)] if "now" in p else [])
    for script, (skill, verbs) in (*SHARED.items(), *(() if shared else OWNERS.items())):
        if (path := SKILLS / skill / "scripts" / script).is_file():
            p.setdefault(script, path)
            opens += [f"{L.run(path)} {verb} *" for verb in verbs]
    allow = [c for c in dict.fromkeys(opens) if not any(w in c for w in writers) and (not shared or _shared(c))]
    scripts = {}
    for path in (v for v in p.values() if v.suffix in (".py", ".ps1") and any(v.as_posix() in c for c in allow)):
        head = PYTHON if path.suffix == ".py" else L.shown_head(p["drm_skill"]).split()
        scripts[path.name] = (path.relative_to(SKILLS).parts[0], head, path)
    allow = [c for c in allow if any(path.as_posix() in c for _, _, path in scripts.values())]      # 보고의 판에서만 도는 명령(첨부 받기 따위)은 여기서 못 부른다
    return Opened({"permissions": {"allow": [f"Bash({c})" for c in allow], "deny": [d for d in U.BRIEF_DENY if d not in BOOKS]}}, scripts)


def readable(shared: bool = False) -> set[str]:
    """읽는 명령이 열린 스킬의 이름."""
    return {skill for skill, _, _ in opened(shared).scripts.values()}


def _shapes(skill: str, shared: bool) -> list[str]:
    """그 스킬의 열린 명령을 모델이 부를 꼴로 — 「mail.py list …」."""
    now = opened(shared)
    return sorted({f"{name} {c.split(path.name, 1)[1].lstrip(chr(34)).strip()}".replace(" *", " …")
           for name, (owner, _, path) in now.scripts.items() if owner == skill
           for c in rules(now.policy, "allow") if path.as_posix() in c})


def guide(skill: str, file: str = "SKILL.md", shared: bool = False) -> str:
    """스킬의 안내 글 하나(그 스킬 폴더 안의 .md)와 에이전트가 부를 수 있는 그 스킬의 명령."""
    if skill == SETUP:
        return setup()
    if skill not in (there := said()):
        raise Closed(f"「{skill}」라는 스킬은 없다. 있는 것: {' · '.join(there)}")
    path = (SKILLS / skill / file).resolve()
    if path.suffix != ".md" or not path.is_relative_to(SKILLS / skill) or not path.is_file():
        raise Closed(f"「{skill}」에 「{file}」라는 글은 없다")
    return f"{_cut(HEADS.sub('', path.read_text(encoding='utf-8-sig')).lstrip())}\n\n{_can(skill, shared)}"


def _can(skill: str, shared: bool) -> str:
    shapes = _shapes(skill, shared)
    if not shapes:
        return "[이 에이전트] 이 스킬에서 부를 수 있는 명령은 없다. 이 글은 그 일을 어떻게 하는지 답할 때만 쓰고, 그 자료가 있어야 하는 물음이면 모른다 · 못 찾았다고 하지 말고 네 안내에 적힌 대로 한다 — 넘기거나, 여쭙거나, 너를 켠 분이 시키시면 된다고 알린다."
    return "[이 에이전트] 부를 수 있는 명령은 아래뿐이다. 글에 적힌 다른 명령은 닫혀 있다.\n" + "\n".join(shapes)


def look(skill: str, args: list[str], given: str = "", shared: bool = False) -> str:
    """읽는 명령 하나를 돌려 그 답을 낸다 — ``args`` 는 스크립트 이름부터의 낱말들, ``given`` 은 표준 입력으로 줄 글."""
    now = opened(shared)
    at = next((i for i, a in enumerate(args) if now.scripts.get(_name(a), ("",))[0] == skill), None)
    if at is None:
        raise Closed(f"그 명령은 이 에이전트에 없다. {_can(skill, shared)}")
    _, head, path = now.scripts[_name(args[at])]
    rest = args[at + 1:]
    if _denied_flag(path.name, rest, now.policy) or not allowed([*head, path.as_posix(), *rest], now.policy):
        raise Closed(f"닫힌 명령이다 — 이 에이전트는 읽기와 회의실 넣기만 한다. {_can(skill, shared)}")
    head = [sys.executable, *head[1:]] if head == PYTHON else head
    done = B.run([*head, str(path), *rest], given, pathlib.Path.cwd(), B.child_env(), HAND_S)
    told = "\n".join(x for x in (done.stdout.strip(), done.stderr.strip()) if x)
    return _cut(told or "(아무 말도 안 냈다)") + (f"\n(종료 값 {done.returncode})" if done.returncode else "")


def _denied_flag(script: str, words: list[str], policy: dict) -> bool:
    """그 스크립트에 막힌 깃발이 줄인 꼴 · 다른 대소문자로 들었나 — 막은 꼴은 온 이름만 알아보는데, 손은 ``--ou`` 도 ``-outdir`` 도 그 깃발로 받는다."""
    denied = {f.lower() for d in rules(policy, "deny") if script in d for f in FLAG.findall(d.split(script, 1)[1])}
    given = [re.split("[=:]", w.translate(DASHES).lower(), maxsplit=1)[0] for w in words]
    return any(len(g) > 1 and g.startswith("-") and any(f.startswith(g) for f in denied) for g in given)


def _name(word: str) -> str:
    """낱말이 가리키는 파일 이름 — 모델은 안내 글의 꼴대로 경로를 통째로 적기도 한다."""
    return word.replace("\\", "/").rsplit("/", 1)[-1]


def _cut(text: str) -> str:
    raw = text.encode("utf-8")
    return text if len(raw) <= OUT_BYTES else raw[:OUT_BYTES].decode("utf-8", "ignore") + CUT
