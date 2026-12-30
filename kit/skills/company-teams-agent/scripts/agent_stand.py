"""에이전트가 말할 방에 제 이름으로 서게 하고, 볼일이 끝난 방에서 나오게 한다 — 아직 그 방에 없으면 말하기 전에 스스로 들어간다. 어떻게 들고 나나는 ``agent_face`` 가, 무엇을 올리나는 ``agent_send`` 가 든다.

부르는 꼴::

    got = stand(bot, conv)       # 그 방에 선다 — 이미 섰으면 바로, 처음이면 몇 분 걸린다. ``Outcome`` 의 state 는 there(섰다) · busy(잠깐 뒤면 될 수 있다) · shut(못 들어간다 · 까닭은 why)
    got = away(bot, conv)        # 그 방에서 나온다 — gone(없다) · busy · shut(못 나왔다 · 까닭은 why)
    there(bot, conv)             # 들어간 방인가 — 켠 사람과의 1:1 방은 나올 방이 아니라 거짓이다
    again(bot, conv)             # 못 들어간 것도 들어간 것도 잊는다 — 다음 말은 다시 들어가 본다

``bot`` 은 따로 등록한 에이전트의 id, 나의 에이전트면 "" 이다. 화면에서 못 들어간 방은 ``AGAIN_S`` 동안 다시 해 보지 않는다. 다른 자리에서 등록하는 중이거나 캐시를 못 읽은 것은 그때뿐이라 busy 다.
웹 Teams 화면이 안 열려 아무것도 못 누른 것도 busy 지만, 잇달아 ``OPEN_TRIES`` 번이면 shut 이다 — 글이 말 없이 쌓이지 않고 켠 사람이 까닭을 받는다.
"""

from __future__ import annotations

import threading
import time

import agent_face as F
import agent_face_web as WEB
import agent_settings as S
import teams_bot as C
import teams_cache as T
import teams_graph as G
from agent_run import Failed
from teams_rooms import SELF_CHAT, Refused
from teams_shelf import shelf

AGAIN_S = 30 * 60             # 못 들어간 방에 다시 들어가 보는 틈
OPEN_TRIES = 5                # 웹 Teams 화면이 잇달아 이만큼 안 열리면 못 들어간 것으로 친다
LANDS_S, LOOK_S = 60, 3       # 방금 연 방이 이 PC 의 캐시에 서기를 기다리는 끝과 틈
UNNAMED = "에이전트의 이름과 아이콘을 아직 회사 Teams 에 등록하지 않았습니다"
NOT_LANDED = "새로 연 방이 이 PC 의 Teams 에 아직 안 보입니다"
THERE, GONE = G.Outcome("there"), G.Outcome("gone")
_ONE = threading.Lock()       # 웹 Teams 는 한 번에 한 방만 다룬다
_MISSED: dict[tuple[str, str], tuple[str, float]] = {}      # (에이전트, 방) → (못 들어간 까닭, 그때)
_UNOPENED: dict[tuple[str, str], int] = {}      # (에이전트, 방) → 화면이 잇달아 안 열린 횟수


def _known(bot: str, conv: str) -> G.Outcome | None:
    """화면을 안 띄우고 아는 것 — 들어가 봐야 알면 None."""
    if C.attached(bot, conv):
        return THERE
    if not C.face_name(bot):
        return G.Outcome("shut", UNNAMED)
    why, when = _MISSED.get((bot, conv), ("", 0.0))
    if not why or time.time() - when > AGAIN_S:
        why = WEB.shut(conv)
    return G.Outcome("shut", why) if why else None


def stand(bot: str, conv: str) -> G.Outcome:
    try:
        if got := _known(bot, conv):
            return got
        with _ONE:
            if got := _known(bot, conv):      # 기다리는 사이 다른 줄이 들어갔거나 못 들어갔다
                return got
            got = _entered(bot, conv)
    except (Refused, OSError, T.CacheError) as e:
        got = G.Outcome("busy", str(e) or type(e).__name__)
    S.note(f"stand {got.state} {got.why[:80]}".rstrip())
    return got


def _entered(bot: str, conv: str) -> G.Outcome:
    if not _landed(conv):
        return G.Outcome("shut", NOT_LANDED)
    try:
        got = F.enter(bot, conv)
    except Failed as e:
        got = G.Outcome("shut", str(e))
    tries = _UNOPENED.pop((bot, conv), 0) + 1
    if got.state == "busy" and tries < OPEN_TRIES:
        _UNOPENED[bot, conv] = tries
        return got
    if got.state != "there":
        got = got._replace(state="shut")
        _MISSED[bot, conv] = got.why, time.time()
    return got


def there(bot: str, conv: str) -> bool:
    return conv != SELF_CHAT and C.attached(bot, conv) and not C.own_chat(bot, conv)


def away(bot: str, conv: str) -> G.Outcome:
    try:
        with _ONE:
            got = F.leave(bot, conv) if there(bot, conv) else GONE
    except Failed as e:
        got = G.Outcome("shut", str(e))
    except (Refused, OSError, T.CacheError) as e:
        got = G.Outcome("busy", str(e) or type(e).__name__)
    S.note(f"away {got.state} {got.why[:80]}".rstrip())
    return got


def again(bot: str, conv: str) -> None:
    _MISSED.pop((bot, conv), None)
    _UNOPENED.pop((bot, conv), None)
    F.left(bot, conv)


def _landed(conv: str) -> bool:
    end = time.monotonic() + LANDS_S
    while conv not in shelf.read().rooms:
        if time.monotonic() > end:
            return False
        time.sleep(LOOK_S)
    return True
