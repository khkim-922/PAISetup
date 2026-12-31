"""한동안 말이 없는 대화를 요약해 둔다 — 캐시가 살아 있는 동안에 앞 대화를 싸게 읽어 줄이고, 뒤에 오는 말은 줄인 것부터 읽는다. 식은 뒤에는 안 한다: 앞말을 제값으로 다시 읽어, 두었다가 말이 왔을 때 읽는 것보다 싸지 않다.

부르는 꼴::

    due(state)                        # 말이 없는 채로 캐시가 식을 때가 다가왔고, 그 뒤로 아직 안 해 봤나 — 때는 앱(``warm``)이 댄다
    squeezed(sheet, state, doing)       # 요약했으면 참 — 방에는 말하지 않는다. 그 대화를 잇는 것과 같은 명령줄에 시킨다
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
from dispatch_turn import aside


def due(state: B.State) -> bool:
    if not (state.session and state.last) or state.waits or state.rested or state.passed or state.app not in W.TOOLS:
        return False
    warm = W.TOOLS[state.app].warm(state.session, state.last)
    return bool(warm) and warm[0] < time.time() < warm[1]


def squeezed(sheet: Sheet, state: B.State, doing: Run) -> bool:
    tool = W.TOOLS[state.app]
    try:
        end, said = aside(sheet, state, doing, tool.SQUEEZE, SQUEEZE_MOST_S)
        why = f"{end.how} {end.why}" if end.how != DONE else "요약하라는 말을 못 알아들었다" if tool.SILENT and said else ""
    except (Failed, NoPlace, OSError) as e:
        why = f"{e} {getattr(e, 'detail', '')}".rstrip()
    if not why:
        W.over(tool, state.session)               # 데워 두던 것은 줄이기 앞의 대화다
    S.note(f"dispatch {sheet.id} rest {'failed ' + why if why else 'done'}")
    return not why
