"""내가 잠근 문서의 편집을 취소해 잠금을 푼다 — 고치던 것은 버리고 판은 그대로다.

부르는 명령 — ``cancel-edit``. 저장 안 된 고침이 창에 남았으면 ``--discard`` 없이는 멈춘다. 잠금이 풀렸나는 다시 읽어 본다."""

from __future__ import annotations

import time
from dataclasses import dataclass

from ecm_base import CANCEL_FIND_WAIT, CANCEL_WAIT, EXIT_OK, EcmError, OFFICE_BY_EXT, POLL, _object_id
from ecm_server import Ecm
from ecm_agent import Agent
from ecm_windows import _close
from ecm_checkin import checkin_pending
from ecm_save import read_back


@dataclass(frozen=True)
class Cancelled:
    """편집취소 한 판의 결과 — 편집 창을 닫은 형편 · 에이전트의 답 · 편집완료 창이 남았나."""
    closed: str             # 편집으로 받은 그 문서의 창 — closed · not-found
    agent: str              # 에이전트의 답(OK 따위) — 판정은 다시 읽은 잠금으로 한다
    window_left: bool | None   # 에이전트의 편집완료 창이 남았나 — 저장된 고침이 있던 창을 닫으면 뜨고, 편집취소 뒤에도 안 닫힌다. 못 봤으면 None


def cancel_edit(ecm: Ecm, agent: "Agent", object_id: str, *, discard: bool = False, wait: float = CANCEL_WAIT) -> Cancelled:
    """화면의 「편집취소」와 같은 차례 — 잠근 이가 나인가(``checkuser``)를 보고, 편집으로 받은 그 문서의 창이 떠 있으면 닫은 뒤
    서버 걸음(``cancelcheckout``)과 에이전트 한 줄(``cancelcheckout␈<열쇠>``)을 보내고 다시 읽어 풀렸나 본다. 잠금을 푸는 것은
    에이전트 줄이다 — 서버 걸음만으로는 잠금이 남고, 창이 떠 있으면 에이전트는 「현재 파일을 사용 중입니다.」로 안 푼다.

    창에 저장 안 된 고침이 있으면 ``discard`` 없이는 아무것도 안 보내고 멈춘다. 안 잠긴 문서 · 남이 잠근 문서도 아무것도 안
    보낸다 — 남의 편집을 버리게 된다."""
    object_id = _object_id(object_id)
    refuse_unless_mine(ecm, object_id)
    closed = close_edit_window(agent, object_id, discard)
    ecm.cancel_checkout(object_id)
    answer = agent.cancel(object_id)
    wait_unlocked(ecm, object_id, answer, wait)
    try:
        left = checkin_pending(object_id)   # 사람이 먼저 오피스를 닫았어도 그 창은 뜬다
    except (EcmError, OSError):
        left = None                         # 잠금은 이미 풀렸다 — 창을 못 본 것이 편집취소를 「실패」로 만들지 않는다
    return Cancelled(closed, answer, left)


def refuse_unless_mine(ecm: Ecm, object_id: str) -> None:
    """내가 편집으로 잠근 문서가 아니면 아무것도 안 보내고 ``EcmError`` — 안 잠겼거나 · 잠금을 못 읽었거나 · 남이 잠갔다."""
    state = ecm.doc_state(object_id)
    if state.locked is not True:
        raise EcmError(f"이 문서는 편집으로 잠겨 있지 않다(잠금 {'못 읽었다' if state.locked is None else '없음'}) — 풀 것이 없다")
    if not ecm.checked_out_by_me(object_id):
        raise EcmError(f"이 문서는 다른 사람({state.lock_owner or '누군가'})이 편집 중이다 — 편집취소하면 그 사람이 고친 것이 사라져 이 "
                       "손은 안 푼다. 그 사람에게 편집완료 · 편집취소를 청한다", stepped=True)


def close_edit_window(agent: "Agent", object_id: str, discard: bool) -> str:
    """편집으로 받은 그 문서의 가장 새 창을 닫고 창의 상태(closed · not-found)를 낸다 — 저장 안 된 고침이 있으면 ``discard`` 없이는
    아무것도 안 보내고 ``EcmError``."""
    path = agent.newest_edit_file(object_id)
    if path is None:
        return "not-found"
    got, _ = _close(path, OFFICE_BY_EXT[path.suffix.lower()], CANCEL_FIND_WAIT, require_clean=not discard)
    if got == "dirty":
        raise EcmError("편집 창에 저장 안 된 고침이 있다 — 아무것도 안 보냈다. 버려도 되는지 사람에게 물은 뒤 --discard 로 다시 "
                       "부르고, 남기려면 preview-checkin 으로 올린다", stepped=True)
    return got


def wait_unlocked(ecm: Ecm, object_id: str, answer: str, wait: float) -> None:
    """편집취소를 보낸 뒤 다시 읽은 잠금이 풀릴 때까지 기다린다 — 시한 안에 안 풀리면 에이전트 답을 대고 ``EcmError``. 다시 읽다 지면 보냈다는
    말로 낸다(``read_back``)."""
    deadline = time.monotonic() + wait
    while read_back(lambda: ecm.doc_state(object_id), f"편집취소를 보냈다(에이전트 답 {answer!r})",
                    f"can {object_id} 로 잠금이 풀렸나를").locked is not False:
        if time.monotonic() >= deadline:
            raise EcmError(f"편집취소를 보냈는데(에이전트 답 {answer!r}) 문서가 아직 잠겨 있다 — 사람이 ECM 화면에서 「편집취소」를 누른다", stepped=True)
        time.sleep(POLL)


def cmd_cancel_edit(args, ecm: Ecm) -> int:
    """편집취소하고 그 끝을 말한다."""
    cancelled_words(cancel_edit(ecm, Agent.from_env(), args.object_id, discard=args.discard))
    return EXIT_OK


def cancelled_words(done: Cancelled) -> None:
    """편집취소의 말 — 창을 닫았나, 편집완료 창이 남았으면 사람에게 이를 말."""
    shut = {"closed": "편집 창을 닫았다 · ", "not-found": ""}.get(done.closed, "")
    print(f"편집취소했다 — {shut}잠금이 풀렸다(다시 읽었다). 편집 중 고친 것은 올라가지 않았다 — 판은 그대로다")
    if done.window_left is not False:
        left = "화면에 남았다 —" if done.window_left else "화면에 남았는지 못 봤다 — 떠 있으면"
        print(f"⚠ 에이전트의 「편집완료」 창이 {left} 사람에게 그 창을 X 로 닫으라고 이른다. 「저장」을 누르면 버린 고침이 새 판으로 "
              "올라간다(손은 그 창을 누르지 않는다)")
