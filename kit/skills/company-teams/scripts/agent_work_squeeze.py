"""업무 모드에서 쉬는 대화를 요약해 둔다 — 회사 프록시가 데워 두는 캐시가 식기 전이라 앞 대화를 싸게 읽어 줄이고, 뒤에 오는 말은 줄인 것부터 읽는다. 방에는 말하지 않는다.

부르는 꼴::

    due(work)                 # 이제 요약해 둘 대화인가 — 마지막 차례 뒤 ``REST_S`` 동안 말이 없고, 그 뒤로 아직 안 했다
    squeeze(floor, work)      # 그 방의 줄에서 부른다 — 그 사이에 온 말은 뒤에 선다. 못 하면 기록만 남기고, 다음 차례가 끝날 때까지 다시 안 한다

요약은 세세한 것을 흘릴 수 있어, 다음 말을 넘길 때 이 자리를 알리는 글과 방에 올린 마지막 답을 함께 싣는다(``agent_work_turn``).
"""

from __future__ import annotations

import threading
import time

import agent_run as B
import agent_settings as S
import agent_work_run as X
import agent_work_tool as K
import agent_work_turn as T
from agent_room import REST_S
from agent_work_floor import Floor
from agent_work_room import ASKED, SQUEEZED, Work


def due(work: Work) -> bool:
    return _resting(work) and not work.squeezed and time.time() - work.last > REST_S


def _resting(work: Work) -> bool:
    """자리에서 여신 대화는 그 창이 쓰고 있어 안 건드린다."""
    return work.opened and not (work.run or work.squeezing or work.waiting or work.asking or work.ending or work.at_desk)


def squeeze(floor: Floor, work: Work) -> None:
    tool = K.TOOLS[work.tool]
    with floor.held:
        if not floor.holds(work) or not _resting(work):
            return
        session, model, work.squeezed = work.session, work.model, ASKED
        work.squeezing = run = X.Run(tool)
    done, told = False, ""
    try:
        _by(tool, run, session, model, T.folder_for(work.folder))
        done = True
    except (B.Failed, OSError) as e:
        told = f" {e} {getattr(e, 'detail', '')}".rstrip()
    finally:
        with floor.held:
            work.squeezing = None
            if done:
                work.squeezed = SQUEEZED
            floor.save(work)
    if done:
        K.over(tool, session)                      # 데워 두던 것은 줄이기 앞의 대화다
    S.note(f"work squeeze {work.tool} {'done' if done else 'failed'} {run.seconds():.0f}초{told}")


def _by(tool, run: X.Run, session: str, model: str, folder) -> None:
    """요약하는 말(``SQUEEZE``)을 듣는 명령줄에는 차례 하나로 시키고, 아니면 그 도구의 손에 맡긴다."""
    if not tool.SQUEEZE:
        return tool.squeeze(session, K.tries(tool, K.program(tool), model)[0], folder, K.env(tool))
    late = threading.Timer(B.SQUEEZE_MOST_S, run.stop, (X.TOO_LONG,))
    late.start()
    try:
        end = run.go(session, False, tool.SQUEEZE, folder, lambda _: None, model=model)
    finally:
        late.cancel()
    if end.how != X.DONE:
        raise B.Failed(end.how, end.why)
