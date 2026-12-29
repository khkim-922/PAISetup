"""에이전트가 켠 사람과 둘이 말하는 방 — 「나에게 채팅」과 에이전트와의 1:1 방을 한 방으로 본다. 장부 · 설정 · 듣기의 열쇠는 늘 ``R.SELF_CHAT`` 이고, 글이 서는 자리만 다르다:
이름과 아이콘을 등록한 에이전트는 1:1 방에 제 이름으로 올린다. 「나에게 채팅」에는 에이전트가 들어갈 수 없어, 거기 올린 글은 켠 사람의 이름으로 선다.

부르는 꼴::

    conv = home()              # 켠 사람에게 하는 말이 실제로 설 방 — 1:1 방이 아직 없으면 「나에게 채팅」. 망을 안 쓴다
    called()                   # 사람에게 말할 그 방의 이름
    rooms_of(conv)             # 그 방의 글이 서 있는 방들 — 「나에게 채팅」이면 둘이다
    conv = stands_in(m)        # 그 글이 실제로 서 있는 방
    learned(conv)              # 에이전트와의 1:1 방인가 — 처음 본 방이면 적는다
    settle()                   # 그 1:1 방을 찾거나 열어 적는다 — 망을 쓴다. 등록한 뒤와 지켜보는 손이 뜰 때 부른다
"""

from __future__ import annotations

import agent_connector as C
import agent_settings as S
import teams_cache as T
import teams_rooms as R
from teams_shelf import shelf


def home() -> str:
    conv = S.load(S.HOME, {}).get("conv", "")
    return conv if conv and C.own_chat("", conv) else R.SELF_CHAT


def called() -> str:
    return "「나에게 채팅」" if home() == R.SELF_CHAT else "에이전트와의 1:1 채팅"


def rooms_of(conv: str) -> set[str]:
    return {conv, home()} if conv == R.SELF_CHAT else {conv}


def stands_in(m: T.Message) -> str:
    if m.conv != R.SELF_CHAT or (there := home()) == R.SELF_CHAT:
        return m.conv
    try:
        return there if any(x.conv == there and x.cmid == m.cmid for x in shelf.read().messages) else m.conv
    except T.CacheError:
        return m.conv


def learned(conv: str) -> bool:
    if not C.own_chat("", conv):
        return False
    if conv != home():
        S.save(S.HOME, {"conv": conv})
    return True


def settle() -> None:
    if not C.face_name("") or home() != R.SELF_CHAT:
        return
    try:
        owner = next((m.by for m in reversed(shelf.read().messages) if m.mine and m.by), "")
    except T.CacheError:
        owner = ""
    conv = C.open_own("", owner) if owner else ""
    S.note(f"home {'ok' if conv and learned(conv) else 'not yet'}")
