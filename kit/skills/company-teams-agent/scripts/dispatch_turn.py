"""파견 하나의 차례를 앱으로 띄워 답을 받는다.

부르는 꼴::

    got = ready(sheet, state)                    # ``Ready`` — 앱 · 자리 · 조건 · 새 대화인가. 못 띄우면 까닭을 든 ``Failed`` 나 ``NoPlace``
    end = go(sheet, state, got, doing, text, pictures, by, answered, named, midway)      # 끝날 때까지 돈다. ``doing`` 은 ``dispatch_run.Run`` — 밖에서 멈춘다
    end, said = aside(sheet, state, doing, text, most)      # 하던 대화에 방에 안 서는 말 하나 — ``most`` 초를 넘으면 끊는다

자식의 환경에 어느 파견의 차례이고 누구의 말로 열렸는지를 적는다(``WHO`` · ``BY`` — 켠 사람이면 ``dispatch_book.BY_OWNER``, 제작자면 그 계정). 파견 명령(``dispatch_command``)이 그것으로 가르고, 비었으면 거절한다.
"""

from __future__ import annotations

import pathlib
import threading
import uuid
from collections.abc import Callable, Collection, Sequence
from dataclasses import replace
from types import ModuleType
from typing import NamedTuple

import agent_settings as S
import dispatch_app as W
import dispatch_book as B
import dispatch_gate as G
import dispatch_helpers as L
import dispatch_shared as H
import dispatch_words as D
from agent_beside import SKILLS
from agent_intro import owner_name
from dispatch_run import TOO_LONG, End, Run
from dispatch_place import Place, ready as place_of, stands
from dispatch_roster import present
from dispatch_sheet import LISTENS, MAKES, MINE, NOTHING, OTHERS, SKILLED, Sheet, shown
from launch_options import ALL, SLASH_OFF
from dispatch_terms import Terms, alone, opened, terms_of, tool_of

WHO = "TEAMS_DISPATCH"
BY = "TEAMS_DISPATCH_BY"
SEAT = "seat.md"
DISPATCH = f'python -X utf8 -I "{pathlib.Path(__file__).resolve().with_name("teams_ai.py").as_posix()}" dispatch'


class Ready(NamedTuple):
    tool: ModuleType
    place: Place
    terms: Terms
    new: bool


def ready(sheet: Sheet, state: B.State) -> Ready:
    tool = tool_of(sheet)
    place = place_of(sheet)
    return Ready(tool, place, terms_of(sheet, tool, place), not state.session or bool(state.passed) or state.app != tool.NAME)


def seat_of(sheet: Sheet, got: Ready) -> str:
    owner, mine = owner_name() or MINE, S.config().get("mine", "")
    if sheet.id == B.HUB:
        return _by_name(D.commander(sheet, owner, DISPATCH, mine))
    text = D.ROOM_HELPER if sheet.boss else D.HELPER if B.helps(sheet) else D.ROLE
    return _by_name(D.seat(sheet, owner, _stands(sheet, got), opened(sheet, got.terms), mine, text, most=L.most(sheet), shared=H.at(sheet).as_posix(), boss=B.one(sheet.boss).name if sheet.boss else ""))


def _stands(sheet: Sheet, got: Ready) -> dict[str, str]:
    """다 연 대화는 고르지 않은 스킬도 열 수 있다 — 스킬 칸에 그 길을 함께 적는다."""
    more = {SKILLED: D.MORE_SKILLS.format(held=shown(sheet)[SKILLED], home=SKILLS.as_posix())} if not sheet.fenced and sheet.skills != ALL else {}
    return {**stands(sheet, got.place), OTHERS: NOTHING if alone(sheet) else _table(sheet), **more}


def _table(sheet: Sheet) -> str:
    state = B.roster(sheet)
    return f"\n{D.table(sheet, present(sheet, state.people, state.first, state.unseen, state.homes))}"


def rows_of(sheet: Sheet, rows: Collection[str]) -> str:
    return _by_name(D.table_of(sheet, rows))


def _by_name(text: str) -> str:
    """대화가 읽는 글에는 켠 사람을 이름으로 적는다 — 대화는 읽은 말을 방에 그대로 옮긴다."""
    return text.replace(MINE, f"{owner_name()} 님") if owner_name() else text


def moved(changed: dict[str, str], sheet: Sheet, got: Ready) -> list[str]:
    """바뀐 칸을 알리는 줄들 — 자리는 실제로 선 폴더로. 듣는 말은 자리 글에도 없어 안 알리고, 다른 분의 말도 듣게 됐으면 그 부탁을 어떻게 할지를 알린다."""
    real = stands(sheet, got.place)
    if changed.keys() & {LISTENS, MAKES, OTHERS} and not alone(sheet):
        changed = {**changed, OTHERS: _table(sheet)}
    return [_by_name(f"- {cell}: {real.get(cell, text)}") for cell, text in changed.items() if cell != LISTENS]


def go(sheet: Sheet, state: B.State, got: Ready, doing: Run, text: str, pictures: Sequence[pathlib.Path], by: str, answered: Callable[[str], None],
       named: Callable[[str], None], midway: Callable[[str], None] = lambda _: None) -> End:
    seat, at = seat_of(sheet, got), B.folder(sheet.id) / SEAT
    at.write_text(seat, encoding="utf-8", newline="\n")
    session = str(uuid.uuid4()) if got.new else state.session
    named(session)
    cli = W.program(got.tool)
    line = got.tool.dispatched(cli, session, got.new, got.terms.options, sheet.fenced, at, got.place.cwd)
    if got.terms.gate:
        G.placed(got.terms.gate)
    env = {**got.terms.env(W.env(got.tool)), WHO: sheet.id, BY: by}
    given = got.terms.options.stdin((got.tool.opens(seat) if got.new else "") + text)
    return doing.launch(line, W.tries(got.tool, cli, sheet.model, sheet.effort), given.encode("utf-8"), got.place.cwd, env, got.new, answered, named, pictures, midway)


def aside(sheet: Sheet, state: B.State, doing: Run, text: str, most: float) -> tuple[End, str]:
    got = ready(sheet, state)
    options = got.terms.options                 # 앱에 하는 말(요약하라는 말)은 스킬을 끄는 깃발이 함께 끈다. 스킬의 도구는 그대로 없다
    got = got._replace(terms=got.terms._replace(options=replace(options, args=[x for x in options.args if x != SLASH_OFF])))
    said: list[str] = []
    late = threading.Timer(most, doing.stop, (TOO_LONG,))
    late.start()
    try:
        return go(sheet, state, got, doing, text, (), "", said.append, lambda _: None), "\n\n".join(said).strip()
    finally:
        late.cancel()
