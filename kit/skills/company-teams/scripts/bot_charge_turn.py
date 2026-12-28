"""맡은 일의 한 차례를 AI 에 묻는다 — 봇이 말할 차례인가, 무슨 말을 할까, 고쳐 달라신 허락 한 장. 방에도 장부에도 안 닿는다.

부르는 꼴::

    if my_turn(charge, scene): …                       # 작은 모델이 가른다(``charge-sense.md``) — 못 물었으면 참: 말을 짓는 쪽이 한 번 더 가린다
    turn = answered(charge, scene, happened, open_issues, papers)      # ``Turn`` — ``happened`` 는 이번 차례가 온 까닭, ``open_issues`` 는 그 저장소에 이미 있는 이슈, ``papers`` 는 붙은 파일의 글. 못 물으면 ``Failed``
    turn.room · turn.ask · turn.tell · turn.over       # 방에 할 말 · 켠 사람에게 여쭐 것 · 알릴 것 · 다 됐을 때의 보고 — 없으면 ""
    turn.amend                                         # 켠 사람의 말로 달라진 한 장의 칸들
    turn.issues                                        # (전용 봇) 올릴 이슈 — (덧붙일 번호나 새것이면 0, 글)
    sheet = revised(charge, words)                     # 켠 사람의 말대로 고친 한 장 — 못 고치면 ``Lacking``

차례마다 새 대화다 — 맡은 일의 한 장과 켠 사람의 말과 방의 글을 그때그때 다 싣는다. 며칠 뒤에 답이 와도, 프로그램이 다시 떠도 같다.
"""

from __future__ import annotations

import pathlib
import re
from typing import NamedTuple

import bot_charge_sheet as C
import bot_charge_words as W
import bot_settings as S
import bot_skills as K
import bot_talk
import bot_words as BW
import bot_work_seats as Q
import teams_graph as G
from bot_charge_book import Charge
from bot_charge_room import DESK, OWNER, THEIR_BOT, Scene, owner_name
from bot_charge_speaker import speaker
from bot_small import judged

HERE = pathlib.Path(__file__).resolve().parents[1]
SENSE, SEAT = HERE / "charge-sense.md", HERE / "charge-seat.md"
QUIET, ASK, TELL, OVER, DO = "가만히", "여쭙기", "알리기", "끝", "시키기"
AMEND = "한 장 고치기"
NEW_ISSUE, ADD_ISSUE = "이슈 올리기", "이슈 덧붙이기"
MARK = re.compile(rf"^[ \t>*`]*\[({'|'.join((QUIET, ASK, TELL, OVER, DO, AMEND, NEW_ISSUE))}|{ADD_ISSUE} #?\d+)\][ \t*`]*$", re.M)
TURN = re.compile(r"차례[ *`]*[:：][ *`]*(\S+)")
MINE = "봇"
SENSED_LINES = 30             # 차례를 가를 때 건네는 글의 끝
SENSED = "맡은 일: {job}\n끝: {goal}\n상대: {who} 님\n\n[방의 글]\n{lines}\n[방의 글 끝]"
SENSED_CLERK = "맡은 일: {job}\n나설 때: {when}\n상대: 이 방의 누구나. 지금 가를 것은 {who} 님이 쓴 [새 글]이다\n\n[방의 글]\n{lines}\n[방의 글 끝]"
ASKED = "(지금 {now})\n\n[방의 글]\n{lines}\n[방의 글 끝]\n\n[켠 사람과 오간 말]\n{notes}\n[오간 말 끝]\n\n{happened}"
NO_NOTES, NO_LINES, UNREAD = "(없다)", "(아직 없다)", "[새 말] "
NO_NAME = "모른다. 「저를 켜신 분」이라고 한다"
NO_SKILLS = "- 없다. 「아는 것」으로만 답한다"
REVISER = ("너는 회사 채팅방 봇이 맡을 일의 한 장을 고친다. 켠 사람의 말대로만 고치고, 말하지 않은 칸은 그대로 둔다. 그 말로 처음 보낼 글이 달라져야 하면 그것도 맞춰 고친다. "
           "받은 것과 같은 칸 · 같은 차례로 한 장만 적고 다른 말은 적지 않는다. 기한은 2027-01-05 꼴의 날짜로 적는다. 방은 상대와 둘이 하는 채팅이면 「1:1」, 여럿이 있는 방이면 그 방의 이름이다. 자료의 스킬 이름은 여기 있는 것만 쓴다: {skills}")
REVISE = "(지금 {now})\n\n[지금의 한 장]\n{sheet}\n[한 장 끝]\n\n켠 사람의 말: {words}"


class Turn(NamedTuple):
    room: str = ""
    ask: str = ""
    tell: str = ""
    over: str = ""
    issues: tuple[tuple[int, str], ...] = ()
    amend: str = ""
    do: str = ""


def sheet_of(charge: Charge) -> C.Sheet:
    return C.Sheet(**{**charge.sheet, "skills": tuple(charge.sheet["skills"])})


def my_turn(charge: Charge, scene: Scene) -> bool:
    sheet = sheet_of(charge)
    text = (SENSED_CLERK if charge.bot else SENSED).format(job=sheet.job, goal=sheet.goal, when=sheet.when, who=charge.who, lines="\n".join(scene.lines.splitlines()[-SENSED_LINES:]))
    found = TURN.search(judged(Q.ears(Q.Seat("")), SENSE, text))
    return not found or found[1].startswith(MINE)


def answered(charge: Charge, scene: Scene, happened: str, open_issues: list[tuple[int, str]] = (), papers: str = "") -> Turn:
    sheet = sheet_of(charge)
    opens = [name for name in sheet.skills if name in K.readable()]
    said = K.said()
    alias = speaker(charge).alias
    own = W.clerk_seat(alias, sheet, open_issues) if charge.bot else {**W.ERRAND, "setup": BW.setup()}
    intro = SEAT.read_text(encoding="utf-8").format(alias=alias, owner=owner_name() or NO_NAME, who=charge.who, room=charge.room, sheet=C.written(sheet), **own,
                                                    skills="\n".join(f"- {name}: {said.get(name, '')}" for name in opens) or NO_SKILLS, works="\n".join(f"- {name}: {line}" for name, line in said.items()))
    read = len(charge.notes) - charge.unread
    notes = "\n".join(f"{UNREAD if n >= read and who in (OWNER, THEIR_BOT, DESK) else ''}{who}: {words}" for n, (who, words) in enumerate(charge.notes))
    return turn_of(_ask(charge, intro, ASKED.format(now=BW.now(), lines=scene.lines or NO_LINES, notes=notes or NO_NOTES, happened="\n\n".join(filter(None, (papers, happened)))), opens))


def turn_of(said: str) -> Turn:
    marks = list(MARK.finditer(said))
    ends = [*(m.start() for m in marks[1:]), len(said)]
    got = {m[1]: said[m.end():end].strip() or m[1] for m, end in zip(marks, ends)}
    issues = tuple((int(m[1].rpartition(" ")[2].lstrip("#")) if m[1].startswith(ADD_ISSUE) else 0, text) for m, end in zip(marks, ends)
                   if m[1].startswith((NEW_ISSUE, ADD_ISSUE)) and (text := said[m.end():end].strip()))
    if QUIET in got:                       # 가만히 있겠다면서 곁들인 말은 까닭이지 방에 할 말이 아니다
        return Turn(ask=got.get(ASK, ""), tell=got.get(TELL, ""), issues=issues, amend=got.get(AMEND, ""), do=got.get(DO, ""))
    return Turn((said[:marks[0].start()] if marks else said).strip(), got.get(ASK, ""), got.get(TELL, ""), got.get(OVER, ""), issues, got.get(AMEND, ""), got.get(DO, ""))


def revised(charge: Charge, words: str) -> C.Sheet:
    intro = REVISER.format(skills=" · ".join(sorted(K.readable())))
    return C.read(_ask(charge, intro, REVISE.format(now=BW.now(), sheet=C.written(sheet_of(charge)), words=words), []))


def _ask(charge: Charge, intro: str, prompt: str, opens: list[str]) -> str:
    return bot_talk.once(G.home(), S.note, charge.id, intro, prompt, opens)
