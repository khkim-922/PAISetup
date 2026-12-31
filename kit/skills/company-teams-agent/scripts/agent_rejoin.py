"""회사 Teams 로그인이 풀려 있는 동안 창 없이 다시 붙어 본다 — 망이 잠깐 끊겨 풀린 것은 저장된 로그인으로 저절로 이어진다.

부르는 꼴::

    rejoin = Rejoin()
    rejoin.tick()      # 지켜보는 손이 판마다 부른다 — 붙어 보는 일은 딴 줄이 해 채팅의 답을 안 막는다
"""

from __future__ import annotations

import threading
import time

import agent_beside  # noqa: F401 — 채팅 손의 자리를 sys.path 에 넣는다
import teams_graph as G
from agent_settings import note

EACH_S = 600      # 다시 붙어 보는 틈 — PC 를 켠 직후의 몫은 ``teams_ai.py wake`` 가 한다


class Rejoin:
    def __init__(self) -> None:
        self._next, self._told = time.monotonic() + EACH_S, ""

    def tick(self) -> None:
        if time.monotonic() < self._next:
            return
        self._next = time.monotonic() + EACH_S      # 한 번 붙어 보는 시한보다 길어 두 줄이 겹치지 않는다
        if G.login_needed():
            threading.Thread(target=self._try, daemon=True).start()

    def _try(self) -> None:
        got = G.check()
        told = "login back" if got.state == "ok" else f"login off {got.state} {got.why}"
        if told != self._told:      # 같은 까닭을 판마다 되풀이해 적지 않는다
            note(told)
            self._told = told
