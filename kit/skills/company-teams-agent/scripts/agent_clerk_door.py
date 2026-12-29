"""전용 에이전트가 선 방에 온 말을 부르지 않은 것까지 사람마다의 건으로 받는다 — 하던 건이 없는 분의 새 말이면 건 하나를 연다. 답할 말인지는 안 가른다: 건을 챙기는 손(``agent_charge``)이 제 차례에 가른다.

부르는 꼴::

    door = Door()
    door.arrivals(clerks, charges)      # 새로 열 건(``Charge``)들
    door.left(charge)                   # 그 건에서 어디까지 들었나를 적는다 — 건을 맺거나 접을 때

어디까지 들었나(``clerk-heard.json``)는 에이전트 · 방 · 사람마다 든다. 그래서 프로그램이 꺼져 있던 동안의 말도 빠뜨리지 않고, 접은 건의 말을 다시 열지 않는다.
"""

from __future__ import annotations

import time
import uuid

import agent_charge_book as K
import agent_charge_room as L
import agent_settings as S
import teams_rooms as R
from agent_clerk_book import Clerk
from teams_body import called_name
from teams_shelf import shelf

FILE = "clerk-heard.json"
KEPT_MS = 30 * 24 * 60 * 60 * 1000      # 이보다 묵은 자리는 지우고, 이보다 묵은 글은 안 듣는다


class Door:
    def __init__(self) -> None:
        self._heard: dict[str, int] = S.load(FILE, {})

    def arrivals(self, clerks: list[Clerk], charges: list[K.Charge]) -> list[K.Charge]:
        busy = {(x.bot, x.conv, x.by) for x in charges if x.bot and not x.over}
        places = [(c, conv) for c in clerks if not c.rests for conv in c.rooms]
        got: list[K.Charge] = []
        if not places:
            return got
        oldest = time.time() * 1000 - KEPT_MS
        messages = sorted((m for m in R.shown(shelf.read().messages) if m.id > oldest), key=lambda m: m.at)
        for clerk, conv in places:
            for m in messages:
                who = L.by_whom(m)
                if m.conv != conv or m.id < clerk.since or m.id <= self._heard.get(_key(clerk.id, conv, who), 0) or (clerk.id, conv, who) in busy or not L.to_clerk(m, clerk.names):
                    continue
                busy.add((clerk.id, conv, who))
                got.append(K.Charge(uuid.uuid4().hex, conv, S.called_room(conv), called_name(m.sender) or L.NO_NAME, clerk.sheet, state=K.ON, began=m.id, last=time.time(), bot=clerk.id, by=who))
        return got

    def left(self, charge: K.Charge) -> None:
        key = _key(charge.bot, charge.conv, charge.by)
        self._heard[key] = max([self._heard.get(key, 0), charge.began, *charge.handled])
        newest = time.time() * 1000 - KEPT_MS
        self._heard = {k: v for k, v in self._heard.items() if v > newest}
        S.save(FILE, self._heard)


def _key(bot: str, conv: str, who: str) -> str:
    return f"{bot}|{conv}|{who}"
