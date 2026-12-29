"""업무 모드를 하는 앱과 모델 하나(``Seat``) — 고르신 것을 이 PC 에서 되는 것으로 풀고, 사람이 읽는 이름을 짓고, 다른 무엇으로 할 수 있는지 댄다. 온 말도 방도 모른다.

부르는 꼴::

    seat = usual()                                 # 이 PC 가 늘 쓰는 것 — 앱은 일일 보고와 한 자리, 모델은 맡기기 모델 표
    seat = settle(pick, now, first)                # 고르신 것 → ``Seat(도구, 모델)`` — 안 되면 까닭을 든 Failed. 다른 앱으로 말없이 안 넘긴다
    name(seat) · examples(seat) · offers(now)       # 사람이 읽는 이름 · 여쭐 때 드는 보기 · 고를 수 있는 것 전부와, 방금 안 되던 앱이면 언제 왜였나
    app_down(app, why) · refused(seat, why) · worked(seat)      # 해 보니 그 앱이 통째로 안 됐다 · 그 모델을 안 내줬다 · 됐다
    what, at, why = trouble(seat)                  # 오늘 그것이 안 됐으면 무엇이(앱이 통째로면 앱의 이름) 언제(초) 왜였나 — 아니면 None. 그런 것은 먼저 권하지 않고, 고르시면 바꾸기 앞에 여쭌다
    tools = ears(seat)                             # 온 말의 뜻을 물어볼 도구들 — 늘 쓰는 앱이 먼저다. 고르신 앱이 안 되는 날에도 말은 알아듣는다

모델 칸이 ""면 그 앱이 늘 쓰는 것이다.
"""

from __future__ import annotations

import contextlib
import time
from types import ModuleType
from typing import NamedTuple

import agent_run as B
import agent_work_pick as P
import agent_work_tool as K
from agent_window_record import AS_WAS

AS_THERE = "{app}(그 창에서 쓰시던 모델)"
NOT_HERE = "이 PC 에서 고르실 수 있는 것에 {model} 모델은 없습니다"


class Seat(NamedTuple):
    tool: str
    model: str = ""


def usual() -> Seat:
    return Seat(K.tool_now().NAME)


def settle(pick: P.Pick, now: Seat, first: Seat) -> Seat:
    """앱을 안 대셨으면 지금 앱에서 찾는다. Claude 와 Codex 는 제 모델만 있어, 다른 쪽의 이름을 대시면 그 앱을 고르신 것이다. Copilot 은 두 쪽의 모델을 다 들어 안 옮긴다."""
    if pick.model == P.BACK and not pick.app and first.tool:
        return _same(_checked(first), now)
    app = pick.app or now.tool
    if not pick.app and now.tool != P.COPILOT:
        app = P.HOME.get(pick.model) or next((of for head, of in (("claude-", P.CLAUDE), ("gpt-", P.CODEX)) if pick.model.startswith(head)), now.tool)
        if pick.model in P.FAMILIES and pick.model not in P.HOME:      # 다른 회사의 모델은 Copilot 만 든다
            app = P.COPILOT
            if _missing(K.TOOLS[app]):
                raise B.Failed(NOT_HERE.format(model=P.spoken(pick.model)))
    if app not in K.TOOLS:
        raise B.Failed("어느 앱으로 할지 알아듣지 못했습니다")
    seat = _checked(Seat(app, now.model if app == now.tool else ""))
    want = pick.model
    if app != P.COPILOT:                          # 단계는 Copilot 에만 있다 — 다른 앱에서는 더 좋은 것 · 늘 쓰는 것이라는 뜻이다
        want = {"max": P.BETTER, "high": P.BETTER, "standard": P.BACK}.get(want, want)
    if want in ("", P.BACK):
        return _same(seat if not want else Seat(app), now)
    return _same(Seat(app, _lightest(app, _model(seat)) if want == P.LIGHTEST else K.TOOLS[app].pick(want, _model(seat))), now)


def _lightest(app: str, now: str) -> str:
    """더 내려갈 데가 없을 때까지 한 단계씩."""
    try:
        return _lightest(app, K.TOOLS[app].pick(P.LIGHTER, now))
    except B.Failed as e:
        if str(e) != P.BOTTOM.format(app=app):
            raise
        return now


def _same(seat: Seat, now: Seat) -> Seat:
    """부르는 이름이 같으면 지금 것 그대로다 — 같은 것으로 바꿨다가 되돌릴 일이 없게."""
    return now if now.tool and name(seat) == name(now) else seat


def _checked(seat: Seat) -> Seat:
    """이 PC 에서 그 앱을 띄울 수 있나 — 못 띄우면 까닭을 든 Failed."""
    K.usable(K.TOOLS[seat.tool])
    return seat


# ── 해 보고 안 것 ──────────────────────────────────────────────────────────────

Trouble = tuple[float, str]                   # 언제(초) · 왜
_down: dict[str, Trouble] = {}                # 해 보니 안 되던 앱 — 이 프로그램이 도는 동안만 안다
_refused: dict[Seat, Trouble] = {}            # 안 내준 모델 — 실제로 댄 이름으로


def app_down(app: str, why: str) -> None:
    _down[app] = time.time(), why


def refused(seat: Seat, why: str) -> None:
    _refused[_real(seat)] = time.time(), why


def worked(seat: Seat) -> None:
    _down.pop(seat.tool, None)
    _refused.pop(_real(seat), None)


def trouble(seat: Seat) -> tuple[str, float, str] | None:
    if was := _today(_down.get(seat.tool)):
        return seat.tool, *was
    was = _today(_refused.get(_real(seat)))
    return (name(seat), *was) if was else None


def ears(seat: Seat) -> list[ModuleType]:
    tools = [K.TOOLS[seat.tool]] if seat.tool else []
    with contextlib.suppress(B.Failed):
        tools = [K.tool_now(), *tools]
    return sorted({t.NAME: t for t in tools}.values(), key=lambda t: _today(_down.get(t.NAME)) is not None)


def _today(was: Trouble | None) -> Trouble | None:
    """한도는 날이 바뀌면 풀렸을 수 있다."""
    return was if was and time.localtime(was[0])[:3] == time.localtime()[:3] else None


def _real(seat: Seat) -> Seat:
    return Seat(seat.tool, _model(seat))


# ── 부르는 이름 ───────────────────────────────────────────────────────────────

def _model(seat: Seat) -> str:
    """실제로 댈 모델이나 단계의 이름 — 도구의 설정에 맡기면 ""."""
    tool = K.TOOLS[seat.tool]
    try:
        args = K.tries(tool, K.program(tool), seat.model)[0]
    except B.Failed:
        return seat.model
    return args[-1] if args and args[-1] != "auto" else ""


def name(seat: Seat) -> str:
    if seat.model == AS_WAS:
        return AS_THERE.format(app=seat.tool)
    return " ".join(filter(None, (seat.tool, P.spoken(_model(seat)))))


def tiered(seat: Seat) -> bool:
    """모델이 아니라 단계로 도나 — 그때는 일마다 Copilot 이 모델을 고른다."""
    return _model(seat) in P.TIERS


def examples(seat: Seat) -> list[str]:
    """다른 것을 고르는 말의 보기 — 이 PC 에서 되고, 방금 안 되지 않은 것만. 같은 앱의 더 좋은 것 하나와 다른 앱 하나. 그런 것이 없으면 같은 앱의 한 단계 아래 것이다."""
    got = []
    try:
        better = K.TOOLS[seat.tool].pick(P.BETTER, _model(seat))
        if not trouble(Seat(seat.tool, better)):
            got.append("더 좋은 걸로" if better in P.TIERS else P.by(_short(better)))
    except B.Failed:
        pass
    for tool in K.TOOLS.values():
        if tool.NAME != seat.tool and not trouble(Seat(tool.NAME)) and not _missing(tool):
            return [*got, P.by(P.app_word(tool.NAME))]
    names = next((models for app, models, down in offers(seat.tool) if app == seat.tool and not down), [])
    now = _short(_model(seat))
    return got or ([P.by(x) for x in names[names.index(now) + 1:][:1] if P.pick_of(P.by(x))] if now in names else [])


def offers(now: str = "") -> list[tuple[str, list[str], Trouble | None]]:
    """앱마다 (이름, 고를 수 있는 것들, 안 되면 언제 왜였나 — 이 PC 에서 아예 못 띄우면 때가 0) — 지금 앱(``now``)부터, 못 띄우는 것은 끝에. 부르는 이름이 따로 없는 모델과 안 내주던 모델은 뺀다:
    통째로 대시면 그것도 해 본다."""
    got = [(t.NAME, [] if why else _models(t), (0, why) if why else _today(_down.get(t.NAME))) for t in K.TOOLS.values() for why in [_missing(t)]]
    return sorted(got, key=lambda x: (x[2] is not None and not x[2][0], x[0] != now))


def _models(tool: ModuleType) -> list[str]:
    return list(dict.fromkeys(_short(m) for m in tool.offers() if (P.family(m) or m in P.TIERS or " " in m) and not _today(_refused.get(Seat(tool.NAME, m)))))


def _short(model: str) -> str:
    return P.spoken(model).partition("(")[0] if P.family(model) or model in P.TIERS else model


def _missing(tool: ModuleType) -> str:
    """이 PC 에서 그 앱을 못 띄우는 까닭 한 문장 — 띄울 수 있으면 ""."""
    try:
        K.usable(tool)
    except B.Failed as e:
        return str(e).partition(". ")[0]
    return ""
