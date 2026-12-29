"""맡은 일마다 방에서 누구로 말하나 — 비서(나의 에이전트)가 맡은 일이면 그 방의 비서 설정에서, 전용 에이전트의 건이면 그 에이전트의 장부에서 읽는다.

부르는 꼴::

    me = speaker(charge)      # ``Speaker``
    me.alias · me.names · me.head · me.on      # 지금 이름 · 앞서 쓴 이름까지 · 글 앞의 표 · 지금 그 방에서 말해도 되나
    label = whom(charge)      # 켠 사람에게 이 일을 말할 때 상대를 대는 말 — 전용 에이전트면 어느 에이전트의 일인지 든다
"""

from __future__ import annotations

from typing import NamedTuple

import agent_clerk_book as B
import agent_marks as M
import agent_settings as S
from agent_charge_book import Charge


class Speaker(NamedTuple):
    alias: str
    names: list[str]
    head: str
    on: bool


def speaker(charge: Charge) -> Speaker:
    if not charge.bot:
        alias = S.alias_of(charge.conv)
        return Speaker(alias, S.names_of(charge.conv, alias), M.CHARGED, bool(S.room_of(S.config(), charge.conv)))
    clerk = B.by_id(charge.bot)
    return Speaker(clerk.name, clerk.names, M.ON_DESK, not clerk.rests and charge.conv in clerk.rooms) if clerk else Speaker("", [], M.ON_DESK, False)


def whom(charge: Charge) -> str:
    return f"「{speaker(charge).alias}」이 맡은 {charge.who}" if charge.bot else charge.who
