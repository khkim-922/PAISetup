"""에이전트가 켠 사람과 둘이 말하는 1:1 방 — 이름과 아이콘을 등록해야 생긴다. 장부 · 설정의 열쇠는 늘 ``R.SELF_CHAT`` 이다: 다시 등록하면 방의 열쇠가 바뀐다.
「나에게 채팅」에서는 듣지 않는다. 1:1 방이 없거나 막혔을 때 켠 사람에게 알리는 말만 켠 사람의 이름으로 선다.

부르는 꼴::

    registered()               # 나의 에이전트가 이름과 아이콘을 등록했나 — 안 했으면 듣지도 말하지도 않는다
    conv = home()              # 켠 사람에게 하는 말이 실제로 설 방 — 1:1 방이 아직 없으면 「나에게 채팅」. 망을 안 쓴다
    called()                   # 사람에게 말할 그 방의 이름
    stands_in(conv)            # 그 열쇠의 글이 실제로 서 있는 방
    learned(conv)              # 에이전트와의 1:1 방인가 — 처음 본 방이면 적는다
    owner(bot)                 # 켠 사람의 회사 계정 id — 등록할 때 로그인한 계정이고, 장부에 없으면 캐시의 제 글에서 읽는다. 둘 다 없으면 ""
    got = chat(bot, wait_s)    # 켠 사람과 그 에이전트의 1:1 방(``teams_graph.Outcome``) — state 가 there 면 body["id"] 가 열쇠, 아니면 why 가 까닭이다. 없으면 열고 wait_s 초까지 서기를 기다린다. 망을 쓴다
    blocked(bot)               # Teams 가 그 에이전트와의 1:1 방을 막아 두었나 — 치는 중 표시를 보내 본다. 방이 없거나 못 물었으면 거짓
    Opener().tick()            # 1:1 방이 아직 없으면 연다 — 지켜보는 손이 판마다 부르고, 안 될수록 드물게 해 본다
"""

from __future__ import annotations

import time

import agent_settings as S
import teams_bot as C
import teams_cache as T
import teams_rooms as R
from teams_graph import Outcome
from teams_shelf import shelf

SEEN_S = 3                                  # 연 방이 섰나를 다시 묻는 틈
FIRST_GAP_S, LAST_GAP_S = 30, 3600          # 못 연 방을 다시 여는 틈 — 안 될 때마다 두 배로 는다


def registered() -> bool:
    return bool(C.face_name(""))


def home() -> str:
    conv = S.load(S.HOME, {}).get("conv", "")
    return conv if conv and C.own_chat("", conv) else R.SELF_CHAT


def called() -> str:
    return "「나에게 채팅」" if home() == R.SELF_CHAT else "에이전트와의 1:1 채팅"


def stands_in(conv: str) -> str:
    return home() if conv == R.SELF_CHAT else conv


def learned(conv: str) -> bool:
    if not C.own_chat("", conv):
        return False
    if conv != home():
        S.save(S.HOME, {"conv": conv})
    return True


def owner(bot: str = "") -> str:
    if who := C.registrant(bot).get("id"):
        return who
    try:
        return next((m.by for m in reversed(shelf.read().messages) if m.mine and m.by), "")
    except T.CacheError:
        return ""


def blocked(bot: str) -> bool:
    got = chat(bot)
    return got.state == "there" and C.blocked(C.post(bot, got.body["id"], {"type": "typing"}))


def chat(bot: str, wait_s: float = 0) -> Outcome:
    if not bot and (conv := home()) != R.SELF_CHAT:
        return Outcome("there", body={"id": conv})
    end = time.monotonic() + wait_s
    while (got := C.open_own(bot, owner(bot))).state != "there" and time.monotonic() < end:
        time.sleep(SEEN_S)
    if got.state == "there" and not bot:
        learned(got.body["id"])
    S.note("home ok" if got.state == "there" else f"home not yet {got.state} {got.why}")
    return got


class Opener:
    def __init__(self) -> None:
        self._next, self._gap = 0.0, FIRST_GAP_S

    def tick(self) -> None:
        if time.monotonic() < self._next or home() != R.SELF_CHAT:
            return
        chat("")
        self._next, self._gap = time.monotonic() + self._gap, min(self._gap * 2, LAST_GAP_S)
