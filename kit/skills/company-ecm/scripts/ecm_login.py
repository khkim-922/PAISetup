"""문서함에 쓰는 로그인 둘 — 웹 세션과 이 로그온의 평소 EP 로그인 — 이 살았나를 묻고, 없을 때 사람에게 할 말을 정한다.

부르는 명령 — ``session``(웹 세션). 문서함 에이전트는 평소 EP 로그인으로만 문서를 연다 — 웹 세션을 다시 받아도 그것은 안 선다. 그래서 명령 틀은 에이전트를 부르는 명령
앞에서 ``ordinary_said`` 로 따로 묻고, 도중에 에이전트가 들게 된 read 는 ``OrdinaryMissing`` 으로 멈춰 세션을 다시 받는 바퀴를 안 돌린다."""

from __future__ import annotations

from ecm_base import EXIT_OK, EXIT_SESSION
from ecm_server import Ecm
import ep_command
import ep_session


# 에이전트에 EP 로그인이 없는 멈춤(``AgentDown``)의 다음 걸음 — 손이 쓰던 로그인을 이미 건네 본 뒤다. 끊기는 것이 없는 걸음(사람이 두 화면을 연다)이
# 먼저이고, 새 로그인은 그다음이다. 입구를 ecm 으로만 부르면 웹 세션이 산 판에서 아무것도 안 열고 0 으로 끝나 같은 말이 되풀이된다
AGENT_LOGIN_NEXT = (f"{ep_command.UNATTENDED_STOP}. 대화면 먼저 사람에게 이 PC 의 평소 Edge 에서 EP 와 문서함 화면을 한 번씩 열어 주시라 하고 같은 명령을 다시 부른다 — "
                    "끊기는 것이 없다. 그래도 같은 말이거나 사람이 이 PC 앞에 없으면 새 로그인을 여쭙는다: 평소 Edge 에서 EP 에 다시 로그인하면 풀리지만, 그 로그인은 "
                    "모델이 쓰던 메일 · 일정 세션을 끊고 평소 Edge 에 열어 두신 EP 탭을 닫을 수 있다. 「네」를 받으면 Git Bash 에서 "
                    f'bash "{ep_command.LOGIN_ENTRY}" --give-back 으로 평소 Edge 에 로그인을 열고(스스로 안 서면 사람이 그 탭에서 로그인한다), 선 뒤 '
                    f'bash "{ep_command.LOGIN_ENTRY}" ecm 을 부르고 같은 명령을 다시 부른다. 그래도 같은 말이면 되풀이하지 않고 이 말을 사람에게 전한다')

NO_ORDINARY_WORD = ("이 로그온에 평소 Edge 의 EP 로그인이 없다 — 이 PC 의 문서함 에이전트는 그 로그인이 있어야 문서를 연다. 다음: 스킬 ep-login 의 "
                    "입구를 ecm 으로 부른 뒤(login.sh ecm — 사용자의 평소 Edge 에서 EP 로그인이 선다) 같은 명령을 다시 돌린다")
ORDINARY_UNSURE_WORD = "이 로그온의 평소 EP 로그인이 섰는지는 모른다 — 문서가 안 열리면 사용자가 평소 Edge 에서 EP 에 로그인한 뒤 같은 명령을 다시 돌린다"


class OrdinaryMissing(Exception):
    """read 가 지난 판을 지금 판으로 옮겨 새로 에이전트가 드는데 평소 EP 로그인이 없다 — 받는 손 · 에이전트에 닿지 않고 멈춘다. ``EcmError`` 가
    아니다: 명령 틀이 세션 바퀴 밖에서 받아 종료 3 으로 낸다(바퀴 안의 종료 3 은 받는 손을 다시 띄운다)."""


def ordinary_said(ep=ep_session) -> tuple[bool, str]:
    """이 로그온의 평소 EP 로그인(형제 스킬 ep-login 이 창 없이 보고 내는 답 ``ep_session.ordinary_login``) → (멈추나, 사람에게 할 한 줄).
    없다 → 멈추고 입구를 부르라는 말. 섰다 → 가고 말이 없다. 해 봤다 · 가릴 수 없다 · 못 가렸다 → 가되 사람이 할 일을 한 줄 — 끝없이
    「입구부터」를 안 내게. 명령 틀(company_ecm.py)이 세션 앞에서, 지난 판을 지금 판으로 옮긴 read 가 새로 에이전트가 들 때 묻는다. 입구를 대신 부르지 않는다(하위 에이전트 안에서도 창을 안 띄운다)."""
    state = ep.ordinary_login()
    if state == ep.ORDINARY_MISSING:
        return True, NO_ORDINARY_WORD
    return False, "" if state == ep.ORDINARY_STOOD else ORDINARY_UNSURE_WORD


def cmd_session(args, ecm: Ecm) -> int:
    """ECM 세션이 살았나를 보고 말한다 — 끊겼으면 세션 종료 값."""
    alive = ecm.session_alive()
    session_words(alive)
    return EXIT_OK if alive else EXIT_SESSION


def session_words(alive: bool) -> None:
    """세션이 살았나의 말 — 산 웹 세션이 문서가 열린다는 뜻은 아니라고 함께 이른다."""
    print("ECM 웹 세션이 살았다 — 찾기 · 목록 · 속성에 쓰는 것이다. 문서를 열고 읽을 때는 이 PC 의 문서함 에이전트가 쥔 평소 Edge 의 로그인을 따로 쓰고, "
          "그것은 여기서 안 봤다(read · open · edit 이 부를 때 스스로 본다)" if alive else f"ECM 세션이 끊겼다. {ep_command.next_ep_login()}")
