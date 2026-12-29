"""이 PC 에 깔린 회사 스킬에서 파견에 열어 줄 명령의 표 — 어느 스킬의 어떤 꼴을 열고 어떤 꼴을 막나. 돌리지 않는다.

부르는 꼴::

    commands = opened()               # {스킬: 「python … mail.py list *」 꼴의 명령들} — 켠 사람의 메일 · 일정 · 결재 · 문서를 읽는 것까지
    commands = opened(shared=True)    # 누가 물어도 켠 사람의 것이 안 나가는 명령만
    CLOSED                            # 그래도 막을 꼴들 — 읽는 명령에 파일을 쓰는 깃발을 붙인 것 따위

여는 것은 아침 보고(daily-brief 의 사람 없는 실행)가 여는 것에서 보고 창 · 업무 파일을 쓰는 것을 빼고 오늘 보고 · 업무 파일 읽기(company-work 의 ``now.py``)를 더한 것이다 —
표는 그쪽 것을 쓴다. ``SHARED`` 는 아침 보고의 표에 기대지 않고 여기서 연다: 보고가 안 쓰게 된 읽기가 파견에서 말없이 닫히지 않는다. 바꾸는 명령은 회의실 넣기(``BOOKS`` —
미리 보기의 열쇠가 있어야 넣는다)만 열리고, 나머지 바꾸는 명령 · 보내는 명령 · 채팅 손(company-teams)의 명령은 닫혀 있다.
"""

from __future__ import annotations

import pathlib

from agent_beside import SKILLS      # 이 줄 뒤로 일일 보고의 코드가 실린다
import claude_launch as L
import unattended_const as U
from secretary_base import home
from state import ecm_from
from store import Unreadable, read_json

SHARED = {"directory.py": ("company-directory", ("find",)), "meeting_room.py": ("company-meeting-room", ("free", "rooms", "day", "preview", "book")),
          "regulation.py": ("company-regulation", ("recent", "find", "tree", "search", "read"))}      # 스크립트 → (스킬, 누가 불러도 켠 사람의 것이 안 나가는 명령)
OWNERS = {"board.py": ("company-board", ("boards", "list", "search", "read", "comments"))}      # 아침 보고의 표에 없는 읽는 명령
BOOKS = ("Bash(*meeting_room.py*preview*)", "Bash(*meeting_room.py*book*)")      # 아침 보고는 막고 파견은 여는 회의실 넣기 — 고치기 · 취소는 그대로 막힌다
NOW = ("company-work", "scripts", "now.py")   # 오늘 보고와 업무 파일을 한 번에 내는 읽는 명령
CLOSED = tuple(rule[len("Bash("):-1] for rule in U.BRIEF_DENY if rule not in BOOKS)


def _shared(command: str) -> bool:
    """누가 물어도 답이 같은 명령인가."""
    return any(command.split(name, 1)[1].lstrip('"').split()[:1] == [verb] for name, (_, verbs) in SHARED.items() if name in command for verb in verbs)


def opened(shared: bool = False) -> dict[str, list[str]]:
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
    commands = [c for c in dict.fromkeys(opens) if not any(w in c for w in writers) and (not shared or _shared(c))]
    got: dict[str, list[str]] = {}
    for path in dict.fromkeys(x for x in p.values() if x.suffix in (".py", ".ps1")):      # 보고의 판에서만 도는 명령(첨부 받기 따위)은 깔린 스크립트의 자리를 안 들어 여기서 빠진다
        if named := [c for c in commands if path.as_posix() in c]:
            got.setdefault(path.relative_to(SKILLS).parts[0], []).extend(named)
    return got
