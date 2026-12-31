"""메일 명령이 멈출 때 사람에게 내는 말의 끝 — 종료 값마다 붙는 「다음: …」 한 줄과 「메일함 세션이 끊겼다」는 말을 정하고, 멈추지 않고 알리는 말의 길(`log`)을 든다. 종료 값의 뜻은 ep-login 의 `ep_command` 가 든다. 주소록 찾기도 이 꼴로 멈춘다.

부르는 꼴::

    from mail_stop import Stop
    raise Stop(EXIT_ARGS, "그런 폴더가 없다: …")      # 부르는 명령의 입구가 받아 stop.said() 를 내고 stop.code 로 끝난다

이 스킬의 명령과 형제 스킬 company-directory 의 명령이 한 꼴을 쓴다 — 메일 손이 내준 조각(``mail_open`` · ``mail_kept``)이
멈추면 어느 명령의 입구든 같은 꼴로 받는다. 종료 값은 사내 앱 명령의 한 표(형제 스킬 ep-login 의 ``ep_command``)가 든다.
"""

from __future__ import annotations

import logging

import ep_command
from ep_command import EXIT_ARGS, EXIT_TOOL

EXIT_FAIL, EXIT_CONFIG = EXIT_TOOL, EXIT_ARGS   # 이 명령이 쓰는 이름 — 값은 사내 앱 명령의 종료 값 한 표(ep_command)가 든다
log = logging.getLogger("company-mail")          # 멈추지 않고 알리는 것 — 명령의 입구가 표준 오류로 낸다
SESSION_CUT_FACT = "메일함 세션이 끊겼다"                  # 메일함이 세션을 거절한 판의 사실 — 걸음(ep-login)은 종료 값 3 의 걸음이 붙인다
SESSION_CUT = SESSION_CUT_FACT + "."
SESSION_CUT_WHY = SESSION_CUT_FACT + "({why})."            # 같은 사실에 메일함 손이 댄 까닭을 붙인 꼴
# 제 걸음을 안 댄 멈춤에 붙는 걸음 — 종료 값마다 하나. 멈추는 자리가 제 걸음을 대면(``stepped``) 그 말이 앞선다(``Stop.said``). 끊긴 세션(3)의
# 걸음은 여기 없다 — 바탕이 그 로그온의 평소 로그인 기록으로 그때 짓는다(``ep_command.next_ep_login``)
NEXT_WORDS = {
    ep_command.EXIT_TOOL: f"{ep_command.NEXT_TOOL}. 웹메일 화면에서 할 일이면 사람이 웹메일에서 한다",
    ep_command.EXIT_ARGS: "다음: 위 말이 짚은 값을 고쳐 다시 부른다 — 같은 인자로 되풀이하지 않는다(인자의 꼴은 <명령> --help)",
    ep_command.EXIT_STALE: "다음: 미리 보기(preview-…)를 다시 불러 지금 판을 사람에게 보이고 확인받는다",
}


class Stop(Exception):
    """명령을 멈춘다 — ``code`` 가 종료 값, 메시지가 사람에게 낼 글이다. ``stepped`` 는 그 글이 제 다음 걸음을 드나다 — 글을 지은 자리가
    안다. 참이면 글 그대로, 거짓이면 종료 값의 걸음(``NEXT_WORDS``)을 붙인다. ``why`` 는 다른 코드가 가르는 멈춤의 이름이다(``mail.py
    --json`` 의 ``why`` · 이름이 없으면 빈 글자) — 그 코드가 글을 뒤지지 않게 멈추는 자리가 단다. 남의 멈춤(형제 스킬 ep-login 의
    ``ep_command.Stop``)을 다시 싣는 자리는 그 멈춤의 ``stepped`` 를 그대로 옮긴다 — 글을 뒤져 걸음을 가리지 않는다."""

    def __init__(self, code: int, message: str, *, stepped: bool = False, why: str = ""):
        super().__init__(message)
        self.code = code
        self.stepped = stepped
        self.why = why

    def said(self) -> str:
        """사람에게 낼 글 — 제 걸음을 안 들었으면 종료 값의 걸음을 붙인다. 0 이 아닌 끝은 늘 다음 걸음을 한 번 든다."""
        text = str(self)
        if self.stepped:
            return text
        step = ep_command.next_ep_login() if self.code == ep_command.EXIT_SESSION else NEXT_WORDS.get(self.code)
        return f"{text}\n{step}" if step else text


def from_ep(exc) -> Stop:
    """형제 스킬 ep-login 의 멈춤(``ep_command.Stop``)을 이 명령의 멈춤으로 — 종료 값 · 글 · 제 걸음을 들었나(``stepped``) 그대로다."""
    return Stop(exc.code, str(exc), stepped=exc.stepped)
