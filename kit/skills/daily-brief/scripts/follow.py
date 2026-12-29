"""켜고 끄는 고름을 보고 창과 대화 두 곳에서 하셨으면 나중에 하신 쪽을 따르고, 창에서 고르신 것이 더 이르면 따르지 않았다는 말과 지금 값을 낸다. 메뉴의 스위치(사람 없는 실행의 `menu_switches`)와 비서가 어디까지 하나(`choices`)가 이 한
자로 잰다. 파일에 닿지 않는다 — 적는 것은 부르는 쪽의 `write` 다.

    said, refused = follow_switch(cell, on, chosen, held_on=…, now=…, done=…, write=…)
"""

from __future__ import annotations

from collections.abc import Callable
from datetime import datetime, timezone
from typing import Any

import clock as T

AGAIN, NEW, STALE = "again", "new", "stale"      # 이미 받은 그 누름 · 새 고름 · 그 뒤에 다른 자리에서 바꾸셨다


def switch_verdict(cell: dict[str, Any], chosen: datetime) -> str:
    """스위치의 고름을 따르나 — 나중의 말씀이 이긴다: 그 칸에 걸어 둔 고른 때보다 앞이면 STALE(그 사이 대화에서 바꾸셨다), 같으면 AGAIN(이미
    받은 그 누름), 아니면 NEW."""
    before = T.parse(cell.get("chosen"))
    if before is not None and chosen < before:
        return STALE
    if before is not None and chosen == before:
        return AGAIN
    return NEW


def follow_switch(cell: dict[str, Any], on: bool | str, chosen: datetime, *, held_on: bool | str, now: str, done: Callable[..., str],
                  write: Callable[[dict[str, Any]], str], extra: Callable[[], tuple[dict[str, Any], str]] = lambda: ({}, "")) -> tuple[str, bool]:
    """켜고 끄는 고름 하나(여럿 가운데 하나를 고르시는 칸이면 `on` 이 그 이름)를 적힌 칸(`cell`)과 견줘 따른다. 새 고름이면 `extra` 가 더할 칸과 함께
    `write` 로 적는다 — 어느 쪽이든 못 하면 그 거절의 말을 낸다. 내는 것 — (그 자리에 돌려 적을 말, 따르지 않았나)."""
    verdict = switch_verdict(cell, chosen)
    if verdict == STALE:
        return f"창에서 고르신 뒤에 대화에서 바꾸셔서 창에서 고르신 것은 따르지 않았습니다. {now}", True
    if verdict == AGAIN:
        return done(held_on), False
    more, refused = extra()
    if refused:
        return refused, True
    new = {"on": on, **more, "chosen": chosen.astimezone(timezone.utc).isoformat(timespec="milliseconds"), "set": T.utc_stamp(T.utc_now())}
    refused = write(new)
    return (refused, True) if refused else (done(on), False)
