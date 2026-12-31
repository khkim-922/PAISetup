"""파견서 한 장의 칸을 정하고, 값을 가려 사람이 읽는 글로 쓰고 되읽는다.

부르는 꼴::

    sheet = Sheet(id="annae-1", name="안내이", room="노무 문의", conv="19:…")      # 나머지 칸은 가장 좁은 값이다
    text = written(sheet) · sheet = read(id, text)      # 파일에 적힐 글과 그것을 되읽은 것 — 못 읽으면 까닭을 든 ``Bad``
    sheet, moved = with_cells(sheet, ["읽을 폴더+=C:/사규", "모델=opus"])      # 칸을 고친 것과 바뀐 칸 {이름: 앞의 글}. ``=`` 는 갈고 ``+=`` · ``-=`` 는 목록에 넣고 뺀다
    sheet = weighed(sheet, HEAVY)      # 무게가 정하는 칸을 채운다 — 무게는 적지 않는다. 칸이 원본이다
    shown(sheet)                # {칸 이름: 글} — 사람과 그 대화에게 보일 칸만

칸의 이름이 곧 명령의 이름이다 — 파견서에 적힌 그대로 대면 고쳐진다. 새 칸은 ``Sheet`` 의 칸 하나와 ``CELLS`` 의 한 줄이고, 대화와 현황에 보일지는 그 줄이 든다.
"""

from __future__ import annotations

import re
from collections.abc import Callable
from dataclasses import dataclass, replace
from pathlib import Path
from typing import Any, NamedTuple

import agent_beside  # noqa: F401 — 곁의 자리를 sys.path 에 넣는다
from agent_marks import ONE_WORD, NOT_NAME
from launch_options import ALL, NONE, Skills, but, only

LIGHT, HEAVY = "가벼움", "전부"
WEIGHTS = {LIGHT: "하는 일과 방의 자료와 웹 검색 — 규범도 스킬도 없다. 더할 것은 칸으로 댄다", HEAVY: "켠 사람의 AI 그대로 — 규범 · 스킬 · 허락이 다 간다"}
WORKING, OFFERED, RESTS, BACK = "일하는 중", "승인 기다림", "쉬는 중", "거둠"
EVERYONE, MINGLES, OWNER, CALLED = "누구나", "자유대화", "켠 사람만", "부를 때만"
HEARS_ALL = (EVERYONE, MINGLES)          # 부르지 않은 말도 누구의 것이나 듣는다
MINE, PROGRAM = "켠 사람", "프로그램"      # 파견서를 고친 이
AS_OWNER = "켠 사람이 쓰는 대로"            # 읽기 · 고치기 · 명령을 가리지 않는다
EMPTY, DESK = "빈 폴더", "켠 사람의 작업 폴더"
TREE, REPO = "워크트리", "저장소"           # 「워크트리 C:/repo」 — 제 브랜치에서 고친다 · 「저장소 C:/repo」 — 마지막 커밋을 읽는다
WEB, HELPERS, SHELL, DRIVE, ISSUES = "웹", "하위 에이전트", "명령", "클라우드 파일", "이슈"      # 「클라우드 파일」 — 켠 사람이 여는 OneDrive · 팀 사이트의 파일을 찾고 받고, 켠 사람의 OneDrive 에 올린다 · 「이슈 주인/저장소」 — 그 저장소의 이슈를 찾고 올린다
APPS = {"Claude": "claude", "Copilot": "copilot", "Codex": "codex"}
NOTHING, BUT = "없음", "빼고"
JUDGED = f"맡은 일과 방의 이야기에 드는 것은 네가 판단해서 한다. {MINE}의 메일 · 일정 · 문서에서 읽은 것을 옮기는 일과 {MINE}의 이름으로 보내거나 바꾸는 일은, 여쭈어 보겠다고 말하고 여쭌다"
ASKS_ALL = "답만 하고, 부탁은 다 여쭌다"
INTRO_CHARS = 80                         # 소개 한 문장의 끝
SEP = " · "
ISSUE = re.compile(rf"{ISSUES} [\w.-]+/[\w.-]+")
CHANGE = re.compile(r"\s*([^=+\-]+?)\s*(\+=|-=|=)(.*)", re.S)
HEAD, KEYS, LOG = "# 파견서 — {name} · 「{room}」", "## 프로그램이 찾는 이름", "## 바꾼 기록"
ROW = re.compile(r"- ([^:\n]+):(?: (.*))?")


class Bad(ValueError):
    """파견서로 설 수 없는 값 — 까닭과 되는 꼴을 든다."""


@dataclass(frozen=True)
class Sheet:
    id: str
    name: str = ""
    room: str = ""
    conv: str = ""
    app: str = AS_OWNER
    model: str = ""
    effort: str = ""
    intro: str = ""                          # 방 사람이 읽는 소개 — ``role`` 은 그 대화가 읽는 지침이라 방에 안 보인다
    role: str = ""
    wont: str = ""
    asks: str = ""
    norms: bool = False
    skills: Skills = NONE
    place: str = EMPTY
    reads: tuple[str, ...] | None = ()       # ``None`` 은 켠 사람이 쓰는 대로 — 그러면 고치기와 명령도 그렇다
    writes: tuple[str, ...] = ()
    tools: tuple[str, ...] = ()
    others: str = JUDGED                     # 다른 분의 부탁을 어디까지 스스로 하나 — 앞의 칸은 앱의 옵션이 되고, 이 칸은 그 대화가 읽고 판단한다
    listens: str = CALLED
    until: str = ""
    maker: str = MINE
    rehearsal: bool = False
    state: str = WORKING
    bot: str = ""                            # 따로 등록한 이름과 아이콘 — 비면 켠 사람의 에이전트 것이다
    maker_id: str = ""
    boss: str = ""                           # 방에 보낸 파견이 뒤에 맡긴 대화면 그 파견의 id
    log: tuple[str, ...] = ()

    @property
    def fenced(self) -> bool:
        return self.reads is not None

    @property
    def tree(self) -> str:
        """제 워크트리를 떼어 올 저장소 — 저장소를 고치는 파견이 아니면 ""."""
        return self.place.removeprefix(TREE).strip() if self.place.startswith(TREE) else ""


class Cell(NamedTuple):
    label: str
    field: str
    text: Callable[[Any], str]
    value: Callable[[str], Any]
    listed: bool = False
    fixed: str = ""                          # 말로 못 고치는 칸 — 대신 하는 법
    form: str = ""                           # 받는 값의 꼴 — 이름만 보고는 다르게 적어도 그대로 서는 칸만
    seat: bool = False                       # 그 대화의 자리 글에 싣나 — 규범과 앱은 그 대화가 이미 보고, 듣는 말은 프로그램이 가른다(보이면 부르는 법을 방에서 되풀이해 알려 준다)
    page: bool = False                       # 현황에 싣나


def _said(value: str) -> str:
    return value or NOTHING


def _words(text: str) -> str:
    text = text.strip()
    return "" if text == NOTHING else text


def _one_of(*allowed: str) -> Callable[[str], str]:
    def value(text: str) -> str:
        if text.strip() not in allowed:
            raise Bad(f"되는 값은 {SEP.join(allowed)} 이다")
        return text.strip()
    return value


def _yes(on: str, off: str) -> tuple[Callable[[bool], str], Callable[[str], bool]]:
    return (lambda x: on if x else off), (lambda text: _one_of(on, off)(text) == on)


def _intro(text: str) -> str:
    text = _words(text)
    if "\n" in text or len(text) > INTRO_CHARS:
        raise Bad(f"방 사람이 읽을 한 문장이다({INTRO_CHARS}자 안) — 할 수 있는 것의 목록과 아는 것은 「하는 일」 에 적는다")
    return text


def _items(text: str) -> tuple[str, ...]:
    return tuple(dict.fromkeys(x for x in map(str.strip, re.split(r"\s+·\s+|\n", _words(text))) if x))


def _list(value: tuple[str, ...]) -> str:
    return SEP.join(value) or NOTHING


def _name(text: str) -> str:
    if not ONE_WORD.fullmatch(text.strip()):
        raise Bad(NOT_NAME)
    return text.strip()


def _folder(text: str) -> str:
    if not Path(text).is_absolute():
        raise Bad(f"폴더는 통째 경로로 적는다 — {text}")
    return Path(text).as_posix()


def _read_from(text: str) -> tuple[str, ...] | None:
    if text.strip() == AS_OWNER:
        return None
    return tuple(f"{REPO} {_folder(x.removeprefix(REPO).strip())}" if x.startswith(f"{REPO} ") else _folder(x) for x in _items(text))


def _place(text: str) -> str:
    text = text.strip()
    if text in (EMPTY, DESK):
        return text
    if text == TREE:
        raise Bad(f"고칠 저장소를 함께 댄다 — 「{TREE} <저장소 폴더>」")
    return f"{TREE} {_folder(text.removeprefix(TREE).strip())}" if text.startswith(f"{TREE} ") else _folder(text)


def _skills_text(value: Skills) -> str:
    if isinstance(value, str):
        return {ALL: HEAVY, NONE: NOTHING}[value]
    kind, names = value
    return SEP.join(names) + (f" {BUT} 다" if kind == "but" else "")


def _skills(text: str) -> Skills:
    text = text.strip()
    if text in (HEAVY, NOTHING, ""):
        return ALL if text == HEAVY else NONE
    rest, dropped, _ = text.partition(f" {BUT} ")
    return (but if dropped else only)(*_items(rest))


def _others(text: str) -> str:
    return {"": JUDGED, NOTHING: ASKS_ALL}.get(text.strip(), text.strip())


def _tools(text: str) -> tuple[str, ...]:
    got = _items(text)
    for one in got:
        if one not in (WEB, HELPERS, SHELL, DRIVE) and not ISSUE.fullmatch(one):
            raise Bad(f"되는 도구는 {WEB} · {HELPERS} · {SHELL} · {DRIVE} · {ISSUES} <주인/저장소> 이다")
    return got


OTHERS, LISTENS, MAKES, INTRO = "다른 분이 시키면", "듣는 말", "제작자", "소개"
HANDS = "돌릴 회사 스킬"                      # 이 칸이 따로 선 파견서도 읽는다 — 「스킬」 에 합친다
NORMS, REHEARSES = _yes("켠 사람의 것", NOTHING), _yes("예", "아니오")
CELLS = (
    Cell("방", "room", _said, _words, fixed="방은 `--room <방>` 이나 `--person <이름>` 으로 옮긴다", seat=True, page=True),
    Cell("이름", "name", _said, _name, seat=True, page=True),
    Cell("앱", "app", _said, _one_of(AS_OWNER, *APPS), page=True),
    Cell("모델", "model", lambda x: x or AS_OWNER, lambda t: "" if t.strip() == AS_OWNER else _words(t)),
    Cell("노력 정도", "effort", lambda x: x or AS_OWNER, lambda t: "" if t.strip() == AS_OWNER else _words(t)),
    Cell(INTRO, "intro", _said, _intro, form=f"이 방에서 무엇을 해 드리는지 방 사람에게 하는 한 문장({INTRO_CHARS}자 안, 존댓말) — 「상태={OFFERED}」 이면 꼭 댄다"),
    Cell("하는 일", "role", _said, _words, form="연 스킬과 도구로 되는 것만 적는다 — 다른 방에 보내는 일은 1:1 채팅의 대화만 한다", seat=True, page=True),
    Cell("하지 않는 일", "wont", _said, _words, seat=True),
    Cell("여쭐 것", "asks", _said, _words, seat=True),
    Cell("규범", "norms", *NORMS, page=True),
    Cell("스킬", "skills", _skills_text, _skills, True, form=f"{HEAVY} | <일의 성격이나 스킬> · … | <일의 성격이나 스킬> {BUT} 다 — 고른 것은 읽고 돌리는 것까지 열린다. 성격은 roles 가 댄다", seat=True, page=True),
    Cell("일하는 자리", "place", _said, _place, form=f"{EMPTY} | {DESK} | {TREE} <고칠 저장소 폴더> — 제 브랜치에서 고치고 커밋한다 | <폴더>", seat=True),
    Cell("읽을 폴더", "reads", lambda x: AS_OWNER if x is None else _list(x), _read_from, True, form=f"<폴더> | {REPO} <폴더> — 마지막 커밋을 읽는다", seat=True, page=True),
    Cell("고칠 폴더", "writes", _list, lambda t: tuple(map(_folder, _items(t))), True, seat=True, page=True),
    Cell("도구", "tools", _list, _tools, True, form=f"{WEB} | {HELPERS} | {SHELL} | {DRIVE} — OneDrive · 팀 사이트의 파일을 찾고 받고 {MINE}의 OneDrive 에 올린다(채팅은 안 열린다) | {ISSUES} <주인/저장소>", seat=True, page=True),
    Cell(OTHERS, "others", _said, _others, form="스스로 해도 되는 것과 여쭐 것을 말로 적는다", seat=True, page=True),
    Cell(LISTENS, "listens", _said, _one_of(EVERYONE, MINGLES, OWNER, CALLED),
         form=f"{EVERYONE} — 맡은 일로 온 말에 바로 답한다 | {MINGLES} — 단체방의 이야기를 듣다가 할 말이 있을 때만 낀다 | {OWNER} | {CALLED}", page=True),
    Cell("끝나는 때", "until", _said, _words, seat=True),
    Cell(MAKES, "maker", _said, _words, fixed="제작자는 `--maker <이름>` 으로 댄다"),
    Cell("연습", "rehearsal", *REHEARSES),
    Cell("상태", "state", _said, _one_of(WORKING, OFFERED, RESTS, BACK),
         form=f"{WORKING} | {OFFERED} — 조건을 그 방에 올려 {MINE}의 승인을 여쭙고, 허락하기 전에는 아무 일도 안 한다 | {RESTS}", page=True),
)
SHIFTS = ("앱", "모델")                    # 바꾸면 새 대화로 넘긴다
UNSEEN = (*SHIFTS, "노력 정도", INTRO)      # 바뀌어도 대화가 달리 할 것이 없는 칸
BY_LABEL = {c.label: c for c in CELLS}
BOSS = "맡긴 파견"
KEY_CELLS = (Cell("방 열쇠", "conv", _said, _words), Cell("등록한 에이전트", "bot", _said, _words), Cell("제작자 계정", "maker_id", _said, _words), Cell(BOSS, "boss", _said, _words))
WEIGHED = {LIGHT: {"norms": False, "skills": NONE, "place": EMPTY, "reads": (), "tools": (WEB,)},
           HEAVY: {"norms": True, "skills": ALL, "place": DESK, "reads": None}}


def weighed(sheet: Sheet, weight: str) -> Sheet:
    return replace(sheet, **WEIGHED[weight])


def with_cells(sheet: Sheet, changes: list[str]) -> tuple[Sheet, dict[str, str]]:
    now = sheet
    for one in changes:
        found = CHANGE.fullmatch(one)
        cell = BY_LABEL.get(found[1]) if found else None
        if not cell:
            raise Bad(f"「{one}」 — 「칸=값」 으로 적는다. 칸은 {SEP.join(BY_LABEL)} 이다")
        if cell.fixed:
            raise Bad(cell.fixed)
        if found[3].strip() == BACK and cell.field == "state":
            raise Bad("거두기는 `recall` 이다 — 안 합친 고침을 보고 자리를 걷는다")
        try:
            now = replace(now, **{cell.field: _moved(cell, getattr(now, cell.field), found[2], found[3])})
        except Bad as e:
            raise Bad(f"「{cell.label}」 — {e}") from None
    if now.state == OFFERED and not now.intro:
        raise Bad(f"그 방에 여쭐 때는 「{INTRO}=<이 방에서 무엇을 해 드리는지 한 문장>」 을 함께 댄다 — 「하는 일」 은 방에 안 보인다")
    return now, differs(sheet, now)


def differs(was: Sheet, now: Sheet) -> dict[str, str]:
    """바뀐 칸 {이름: 앞의 글}."""
    return {c.label: c.text(getattr(was, c.field)) for c in CELLS if getattr(was, c.field) != getattr(now, c.field)}


def _moved(cell: Cell, held: Any, how: str, text: str) -> Any:
    if how == "=":
        return cell.value(text)
    if not cell.listed or held is None or held == ALL:
        raise Bad("넣고 뺄 목록이 아니다 — `=` 로 통째로 적는다")
    given = cell.value(text)
    if cell.field != "skills":
        return tuple(dict.fromkeys((*held, *given))) if how == "+=" else tuple(x for x in held if x not in given)
    kind, names = ("only", ()) if held == NONE else held
    adds = (how == "+=") == (kind == "only")
    left = tuple(dict.fromkeys((*names, *given[1]))) if adds else tuple(x for x in names if x not in given[1])
    return (kind, left) if left else NONE if kind == "only" else ALL


def shown(sheet: Sheet) -> dict[str, str]:
    return {c.label: c.text(getattr(sheet, c.field)) for c in CELLS}


def _rows(cells: tuple[Cell, ...], sheet: Sheet) -> list[str]:
    return ["- {}: {}".format(c.label, c.text(getattr(sheet, c.field)).replace("\n", "\n  ")) for c in cells]


def written(sheet: Sheet) -> str:
    return "\n".join([HEAD.format(name=sheet.name, room=sheet.room), "", *_rows(CELLS, sheet), "", KEYS, "", *_rows(KEY_CELLS, sheet), "", LOG, "", *(f"- {x}" for x in sheet.log), ""])


def read(id: str, text: str) -> Sheet:
    cells, _, log = text.partition(LOG)
    got: dict[str, str] = {}
    label = ""
    for line in cells.splitlines():
        if found := ROW.fullmatch(line):
            label, got[found[1]] = found[1], found[2] or ""
        elif label and line.startswith("  "):
            got[label] += f"\n{line[2:]}"
        else:
            label = ""
    if missing := [c.label for c in (*CELLS, *KEY_CELLS) if c.label not in got and c.label not in (INTRO, OTHERS, BOSS)]:
        raise Bad(f"「{missing[0]}」 칸이 없다")
    values = {c.field: c.value(got[c.label]) for c in (*CELLS, *KEY_CELLS) if c.label in got}
    sheet = Sheet(id=id, log=tuple(line[2:] for line in log.splitlines() if line.startswith("- ")), **values)
    hands = _items(got.get(HANDS, ""))
    return replace(sheet, skills=_joined(sheet.skills, hands), others=ASKS_ALL) if hands else sheet      # 읽는 명령만 열어 보낸 파견이다 — 넓어진 만큼은 여쭙게 둔다


def _joined(skills: Skills, hands: tuple[str, ...]) -> Skills:
    """다 싣거나 몇 개만 뺀 파견서는 돌릴 스킬도 이미 든다."""
    if skills == ALL or skills != NONE and skills[0] != "only":
        return skills
    return only(*dict.fromkeys((*(() if skills == NONE else skills[1]), *hands)))
