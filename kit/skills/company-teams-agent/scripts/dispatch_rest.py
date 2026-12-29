"""한동안 말이 없는 대화를 요약해 둔다 — 캐시가 식기 전이라 앞 대화를 싸게 읽어 줄이고, 뒤에 오는 말은 줄인 것부터 읽는다.

부르는 꼴::

    due(state)                        # 마지막 차례 뒤 ``REST_S`` 동안 말이 없고, 그 뒤로 아직 안 했나
    squeezed(sheet, state, doing)       # 요약했으면 참 — 방에는 말하지 않는다
"""

from __future__ import annotations

import time

import agent_settings as S
import dispatch_app as W
import dispatch_book as B
from agent_run import SQUEEZE_MOST_S, Failed
from dispatch_run import DONE, Run
from dispatch_place import NoPlace
from dispatch_sheet import Sheet
from dispatch_turn import aside, ready

REST_S = 15 * 60              # 앱의 캐시가 식기 전이라야 앞 대화를 싸게 읽어 줄인다


def due(state: B.State) -> bool:
    return bool(state.session and state.last and not (state.waits or state.rested or state.passed)) and time.time() - state.last > REST_S


def squeezed(sheet: Sheet, state: B.State, doing: Run) -> bool:
    why, tool = "", W.TOOLS[state.app]
    try:
        if tool.SQUEEZE:                        # 요약하는 말을 듣는 명령줄에는 차례 하나로 시킨다
            end, _ = aside(sheet, state, doing, tool.SQUEEZE, SQUEEZE_MOST_S)
            why = "" if end.how == DONE else f"{end.how} {end.why}"
        else:
            tool.squeeze(state.session, W.tries(tool, W.program(tool), sheet.model)[0], ready(sheet, state).place.cwd, W.env(tool))
    except (Failed, NoPlace, OSError) as e:
        why = f"{e} {getattr(e, 'detail', '')}".rstrip()
    if not why:
        W.over(tool, state.session)               # 데워 두던 것은 줄이기 앞의 대화다
    S.note(f"dispatch {sheet.id} rest {'failed ' + why if why else 'done'}")
    return not why
