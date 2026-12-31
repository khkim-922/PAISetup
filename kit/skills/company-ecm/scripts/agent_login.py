"""이 PC 의 문서함 에이전트가 로그인이 없다거나 말이 없을 때 쓰던 로그인이 살았나를 창 없이 보고, 로그인만 빠졌으면 다시 건넨다 — 살아 있으면 그 로그인이 사는 Edge 에 문서함 화면을, 그래도 안 이어지면 EP 화면을 하나 열고, 화면마다 몇 초를 기다리나가 여기서 정해진다.
새로 로그인하지 않는다. 바깥: 형제 스킬 ep-login 의 손 — 에이전트에는 안 닿는다(다시 말해 보는 것은 부르는 쪽 ``ecm_agent.Agent`` 다)."""

from __future__ import annotations

from collections.abc import Iterator

from ecm_base import ep_session

SCREEN_WAIT = 25.0     # 연 화면 하나가 에이전트에 로그인을 넘기기를 기다리는 시간(초) — 넘어갈 때까지 에이전트에 다시 말해 본다
# 여는 차례와 사람에게 부르는 이름 — 둘을 다 연 판에서 에이전트의 로그인이 섰고 어느 쪽이 넘겼는지는 갈리지 않았다(references/SOURCES.md)
SCREENS = ((ep_session.SCREEN_ECM, "문서함"), (ep_session.SCREEN_PORTAL, "EP"))


class NothingToLend(Exception):
    """건넬 로그인이 없다 — 메시지가 까닭이다(살아 있는 로그인을 못 찾았다 · 그 로그인이 사는 Edge 에 화면을 못 열었다)."""


def lost() -> tuple[bool, str]:
    """쓰던 EP 로그인을 창 없이 지금 다시 본다 → (끊겼나, 까닭). 살았으면 (False, 빈 글자), 살았나를 못 봤으면(평소 Edge 를 못 읽었다 · 서버가 답이 없다 · 받는 손이 졌다) (False, 까닭)."""
    got = ep_session.attach(("domino", "ecm"))   # 메일이 서야 그 로그인이 산 것이다 — 문서함 세션은 로그인이 끊긴 뒤에도 얼마간 산다
    if got.code == ep_session.OK:
        return False, ""
    why = " ".join(got.said.partition("다음:")[0].split())[-200:]     # 그 손의 다음 걸음은 새 로그인이다 — 에이전트의 멈춤은 제 걸음을 따로 든다
    return got.lost, why or f"로그인을 보는 손이 종료 {got.code} 로 졌다"


def screens() -> Iterator[str]:
    """쓰던 로그인이 사는지 보고, 그 로그인으로 화면을 하나씩 열며 이름을 낸다 — 다음 이름을 청하면 다음 화면을 연다. 건넬 것이 없으면
    ``NothingToLend``."""
    _, why = lost()
    if why:
        raise NothingToLend(f"쓰던 로그인으로 이을 수 있는지 먼저 봤는데 못 이었다({why})")
    for screen, name in SCREENS:
        try:
            ep_session.open_for_person(screen)
        except ep_session.NotOpened as exc:
            raise NothingToLend(f"쓰던 로그인은 살아 있는데 그 Edge 에 {name} 화면을 못 열었다({exc})") from exc
        yield name
