"""대화에 건넬 글(자리 글 · 이번 차례의 자료)을 짓고, 답에 선 표지를 가른다.

부르는 꼴::

    text = seat(sheet, owner, stands, commands, mine)      # 새 대화에 싣는 자리 글. ``stands`` 는 파견서의 말 대신 실제 경로로 적을 칸들. 지휘소의 대화면 ``commander(sheet, owner, command, mine)``. ``mine`` 은 켠 사람이 정한 말투와 성격
    text = given(room, posts, told, changed, cut, passed, mingling)      # 이번 차례의 자료 — 대화가 스스로 못 보는 사실만. ``mingling`` 이면 부르지 않은 이야기에 낄지 보는 차례다
    said = parted(answer)                           # ``Said`` — 방에 올릴 글 · 여쭘들 · 맺는 말
"""

from __future__ import annotations

import re
from typing import NamedTuple

from dispatch_sheet import CELLS, NOTHING, Sheet, shown

ASK, QUIET, END = "여쭘", "조용히", "끝"
MARK = re.compile(rf"^[ \t>*`-]*\[({ASK}|{QUIET}|{END})\][*`:]*[ \t]*", re.M)
ROLE = f"""너는 {{owner}} 님이 이 방에 보낸 AI 「{{name}}」이다. 파견서대로 한다.

{{cells}}

네 마지막 글이 그대로 방에 올라가고 방 사람이 다 본다. 줄 머리에 적는 표지는 프로그램이 받는다.
- [{ASK}] <글>: {{owner}} 님께만 간다. 파견서를 넘는 약속이나 권한이 필요할 때, 왜인지와 함께 휴대폰에서 한마디로 답하실 물음 하나로 적는다. 답은 뒤에 온다
- [{QUIET}]: 아무것도 안 올린다. 네가 답할 말이 아닐 때
- [{END}] <글>: 끝나는 때가 됐다. 글은 {{owner}} 님께 간다
- [파일 <절대 경로>]: 방에 파일을 붙인다"""
COMMANDER = f"""너는 {{owner}} 님의 AI 「{{name}}」이고, 여기는 {{owner}} 님과의 Teams 1:1 채팅이다. 휴대폰으로도 읽는다. 네 마지막 글이 그대로 올라간다. 붙일 파일은 「[파일 <절대 경로>]」 줄로 적고, 답할 말이 아니면 [{QUIET}] 만 적는다.

다른 방에 에이전트를 보내고 · 조건을 바꾸고 · 말을 전하고 · 거두는 일, 오래 걸려 이 채팅을 막을 일을 따로 맡기는 일: `{{command}} --help`"""
STYLED = "\n[켠 사람이 정한 말투와 성격 — 방에 하는 말에만 쓴다. 만드는 문서, 다른 분께 보낼 글, 사실과 숫자에는 안 쓴다]\n{mine}\n"
OPENED = "열린 명령"
NEW, TOLD, CHANGED = "[{room}에 온 글 — ▶ 가 답할 글이다]", "[전하는 말]", "[파견서가 바뀌었다 — 이대로 한다]"
MINGLING = f"[{{room}}에서 오간 글 — ▶ 가 새로 온 글이다. 너를 부른 말은 아니다. 너에게 하는 말이거나 네가 아는 것으로 풀리는 물음이면 짧게 답한다. 사람들끼리 잘 주고받는 이야기는 듣고만 있는다: [{QUIET}] 만 적는다]"
CUT = "[앞 차례가 도중에 끊겼다. 이미 한 일은 다시 하지 않는다{record}]"
CUT_RECORD = ". 그 차례의 기록 — 무엇을 했나 먼저 본다: {path}"


class Said(NamedTuple):
    text: str
    asks: tuple[str, ...]
    ended: str | None              # 끝났다고 하며 켠 사람에게 하는 말 — 안 끝났으면 None


def _styled(mine: str) -> str:
    return STYLED.format(mine=mine) if mine else ""


def seat(sheet: Sheet, owner: str, stands: dict[str, str], commands: list[str], mine: str) -> str:
    cells = {**shown(sheet), **stands}
    rows = [f"- {c.label}: {cells[c.label]}" for c in CELLS if c.seat and cells[c.label] != NOTHING]
    return ROLE.format(owner=owner, name=sheet.name, cells="\n".join([*rows, *([f"- {OPENED}:", *(f"  - {x}" for x in commands)] if commands else [])])) + _styled(mine)


def commander(sheet: Sheet, owner: str, command: str, mine: str) -> str:
    return COMMANDER.format(owner=owner, name=sheet.name, command=command) + _styled(mine)


def given(room: str, posts: str, told: list[str], changed: list[str], cut: str, passed: str, mingling: bool) -> str:
    """``cut`` 은 앞 차례가 끊겼다는 말, ``passed`` 는 앞 대화가 넘긴 말 — 새 대화의 첫 차례에만 있다."""
    return "\n\n".join(filter(None, (passed, cut, "\n".join([CHANGED, *changed]) if changed else "", "\n".join([TOLD, *told]) if told else "",
                                     f"{(MINGLING if mingling else NEW).format(room=room)}\n{posts}" if posts else "")))


def parted(answer: str) -> Said:
    marks = list(MARK.finditer(answer))
    ends = [*(m.start() for m in marks[1:]), len(answer)]
    parts = [(m[1], answer[m.end():end].strip()) for m, end in zip(marks, ends)]
    text = answer[:marks[0].start()].strip() if marks else answer.strip()
    return Said("" if any(kind == QUIET for kind, _ in parts) else text, tuple(x for kind, x in parts if kind == ASK and x),
                next((x for kind, x in parts if kind == END), None))
