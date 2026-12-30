"""하던 대화를 새 대화로 넘길 때인가 가르고, 새 대화가 이어받을 글을 하던 대화에게 받아 둔다.

부르는 꼴::

    due(sheet, state)                      # 도는 앱이나 모델이 바뀌었거나 새 대화로 해 달라고 하셨나
    handed = wrote(sheet, state, doing)    # 하던 대화가 제 앱과 모델로 글을 적는다 — ``State.passed`` 에 둘 것. 못 적었으면 ``why`` 가 까닭을 든다
    text = told(sheet, state.passed)       # 새 대화의 첫 차례에 싣는 말
    outdated(state)                        # 옛 판의 스킬로 연 대화인가 — 방에 다음 말이 왔을 때 넘긴다
    edition()                              # 이 프로그램이 뜬 때의 판 — 지켜보는 손이 뜨자마자 한 번 불러 굳힌다
    old = was(sheet, state)                # 하던 앱과 모델의 파견서 — 새 대화를 못 열면 이것으로 돌아간다

모델이 바뀌면 이은 대화는 처음부터 제값으로 다시 읽힌다. 그래서 앱과 모델은 새 대화로만 바꾸고, 넘길 글은 앞의 캐시가 식기 전에 바로 받는다.
스킬이 새 판이 되어도 이은 대화는 앞서 읽은 안내와 명령을 기억한 대로 한다 — 그래서 판이 바뀐 것도 새 대화로 넘긴다.
"""

from __future__ import annotations

import functools
import hashlib
import pathlib
from dataclasses import replace
from typing import Any

import dispatch_app as W
import dispatch_book as B
from agent_beside import SKILLS
from agent_run import Failed
from dispatch_run import DONE, Run
from dispatch_place import NoPlace
from dispatch_scene import BEFORE
from dispatch_sheet import Sheet
from dispatch_terms import tool_of
from dispatch_turn import aside

FILE = "넘긴 글.md"
WRITE_S = 5 * 60              # 넘길 글을 기다리는 끝 — 그동안 그 방에 온 말이 기다린다
WRITE = f"""이 대화는 여기서 끝나고 새 대화가 이어받는다. 새 대화는 파견서와 방의 최근 글 {BEFORE}개만 본다. 거기 없는 것만 글로 넘긴다 — 하던 일과 멈춘 자리, 정해진 것과 그 까닭, 해 보고 버린 길, 다음 걸음, 쓰던 파일과 띄워 둔 일의 자리.
이 글은 방에 서지 않는다. 표지 없이 글만 적는다."""
HANDED = "[앞 대화가 넘긴 글 — 이 파견을 하던 대화가 끝나고 네가 이어받았다]\n{text}"
NO_NOTE = "[이 파견을 하던 대화가 끝나고 네가 이어받았다. 넘기는 글은 못 받았다]"
RECORD = "\n앞 대화의 기록: {path}"


@functools.cache
def edition() -> str:
    """이 프로그램이 뜬 때의 판 — 대화가 읽는 안내(깔린 스킬의 ``SKILL.md``)와 이 스킬의 코드에서 뽑는다."""
    paths = [*sorted(SKILLS.glob("*/SKILL.md")), *sorted(pathlib.Path(__file__).resolve().parent.glob("*.py"))]
    return hashlib.sha256(b"".join(path.read_bytes() for path in paths)).hexdigest()[:16]


def outdated(state: B.State) -> bool:
    return bool(state.session) and not state.passed and state.edition != edition()


def due(sheet: Sheet, state: B.State) -> bool:
    """적힌 말이 아니라 띄울 때 대는 인자로 견준다 — 달리 적었어도 같은 모델이면 안 넘긴다."""
    if not state.session or state.passed:
        return False
    if state.renew:
        return True
    try:
        tool = tool_of(sheet)
        if tool.NAME != state.app:
            return True
        cli = W.program(tool) if sheet.model != state.model else None      # 비운 칸의 기본 모델이 저절로 옮겨 간 것은 바꾼 것이 아니다
        return bool(cli) and W.tries(tool, cli, sheet.model) != W.tries(tool, cli, state.model)
    except Failed:                              # 새 앱을 못 쓴다 — 까닭은 차례를 열 때 알린다
        return False


def was(sheet: Sheet, state: B.State) -> Sheet:
    return replace(sheet, app=state.app, model=state.model, effort=state.effort)


def wrote(sheet: Sheet, state: B.State, doing: Run) -> dict[str, Any]:
    record = W.TOOLS[state.app].record(state.session)
    got = {"file": "", "record": record.as_posix() if record else "", "why": ""}
    try:
        end, said = aside(was(sheet, state), state, doing, WRITE, WRITE_S)
    except (Failed, NoPlace) as e:
        return {**got, "why": str(e)}
    if end.how != DONE or not said:
        return {**got, "why": end.why or "앞 대화가 글을 안 냈습니다"}
    path = B.folder(sheet.id) / FILE
    path.write_text(said, encoding="utf-8", newline="\n")
    return {**got, "file": path.as_posix()}


def told(sheet: Sheet, passed: dict[str, Any]) -> str:
    text = HANDED.format(text=pathlib.Path(passed["file"]).read_text(encoding="utf-8")) if passed["file"] else NO_NOTE
    return text + (RECORD.format(path=passed["record"]) if passed["record"] and not sheet.fenced else "")
