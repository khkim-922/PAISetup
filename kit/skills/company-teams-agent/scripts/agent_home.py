"""에이전트가 켠 사람과 둘이 말하는 1:1 방 — 이름과 아이콘을 등록해야 생긴다. 장부 · 설정의 열쇠는 늘 ``R.SELF_CHAT`` 이다: 다시 등록하면 방의 열쇠가 바뀐다.
「나에게 채팅」에서는 듣지 않는다. 1:1 방이 없거나 막혔을 때 켠 사람에게 알리는 말만 켠 사람의 이름으로 선다.

부르는 꼴::

    registered()               # 나의 에이전트가 이름과 아이콘을 등록했나 — 안 했으면 듣지도 말하지도 않는다
    conv = home()              # 켠 사람에게 하는 말이 실제로 설 방 — 1:1 방이 아직 없으면 「나에게 채팅」. 망을 안 쓴다
    called()                   # 사람에게 말할 그 방의 이름
    stands_in(conv)            # 그 열쇠의 글이 실제로 서 있는 방
    learned(conv)              # 에이전트와의 1:1 방인가 — 처음 본 방이면 적는다
    owner()                    # 켠 사람의 회사 계정 id — 캐시에 제 글이 없거나 못 읽었으면 ""
    blocked(bot)               # Teams 가 그 에이전트와의 1:1 방을 막아 두었나 — 치는 중 표시를 보내 본다. 방이 없거나 못 물었으면 거짓
    settle()                   # 그 1:1 방을 찾거나 열어 적는다 — 망을 쓴다. 등록한 뒤와 지켜보는 손이 뜰 때 부른다
"""

from __future__ import annotations

import agent_settings as S
import teams_bot as C
import teams_cache as T
import teams_rooms as R
from teams_shelf import shelf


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


def owner() -> str:
    try:
        return next((m.by for m in reversed(shelf.read().messages) if m.mine and m.by), "")
    except T.CacheError:
        return ""


def blocked(bot: str) -> bool:
    who = owner()
    conv = C.open_own(bot, who) if who else ""
    return bool(conv) and C.blocked(C.post(bot, conv, {"type": "typing"}))


def settle() -> None:
    if not registered() or home() != R.SELF_CHAT:
        return
    who = owner()
    conv = C.open_own("", who) if who else ""
    S.note(f"home {'ok' if conv and learned(conv) else 'not yet'}")
