"""사람이 부르는 말(방 이름 · 상대의 이름)로 방을 찾고, 아직 없는 1:1 방을 회사 메일로 연다.

부르는 꼴::

    conv, room = titled(cache, "노무 문의")          # 이름의 한 토막만 맞아도 하나뿐이면 그 방이다
    conv, room = alone(cache, "김민수")               # 그분과의 1:1 방
    conv, room = opened("김민수", "kim@…")            # 새 1:1 방을 연다 — 글은 안 보낸다. 망을 쓴다
    people = named({열쇠: 온 이름}, "민수")            # 그 이름인 분들

못 찾으면 까닭과 이름이 가까운 방들을 든 ``NoRoom`` 이다.
"""

from __future__ import annotations

import difflib

import dispatch_book as B
import teams_cache as T
import teams_graph as G
import teams_rooms as R
import teams_send as D
from teams_body import called_name
from teams_bot import face_name

NEAR = 10                     # 방의 이름을 못 찾았을 때 댈 이름의 수 — 뜻으로 고르는 것은 부른 대화의 몫이다
NO_ONE = "「{who}」 님과의 1:1 채팅이 이 PC 의 Teams 에 아직 없습니다. 주소록에서 그분의 회사 메일을 찾아 함께 적으면 새로 엽니다. 「주소록에서 찾아서 다시 해 줘」라고 하시면 됩니다."
NOT_OPENED = "「{who}」 님과의 1:1 채팅을 새로 열지 못했습니다({why})."
NOT_ASKED = "1:1 채팅을 새로 열려면 회사 계정의 허락이 PC 에서 한 번 필요합니다. PC 의 AI 에게 「Teams 새 방 허락 이어 줘」라고 하시면 창이 뜹니다. 허락하신 뒤에 다시 말씀해 주세요."
NO_LOGIN = "회사 Teams 로그인이 풀려 있습니다. PC 의 AI 에게 「Teams 로그인 이어 줘」라고 하시고, 그 뒤에 다시 말씀해 주세요."
NO_ROOM = "「{room}」이라는 방을 이 PC 의 Teams 에서 못 찾았습니다. 단체방 {count}개 가운데 이름이 가까운 것: {names}"
SAME = "「{name}」이 여럿입니다. 어느 쪽인지 온 이름으로 알려 주세요: {names}"
ONE_TO_ONE = "{who} 님과의 1:1 채팅"


class NoRoom(Exception):
    """방을 못 찾았거나 못 열었다 — 까닭을 든다."""


def _flat(name: str) -> str:
    return "".join(name.split()).lower()


def opened(who: str, mail: str) -> tuple[str, str]:
    if G.login_needed():
        raise NoRoom(NO_LOGIN)
    if G.unasked("new-chat"):
        raise NoRoom(NOT_ASKED)
    got, conv = D.opened(mail)
    if got.state != "sent":
        raise NoRoom(NOT_OPENED.format(who=who, why=got.why or got.state))
    return conv, ONE_TO_ONE.format(who=called_name(who).removesuffix("씨"))


def people_of(room: T.Room) -> list[str]:
    """그 방의 사람 — 1:1 방에 든 에이전트는 뺀다."""
    bots = {face_name(bot) for bot in ("", *(x.bot for x in B.every()))}
    return [name for name in room.members if name not in bots]


def named(people: dict[str, str], who: str) -> dict[str, str]:
    """``people`` 은 열쇠 → 온 이름. 그 이름인 분들 — 없으면 성 없이 부르신 것으로 본다."""
    return {k: x for k, x in people.items() if called_name(x) == who} or {k: x for k, x in people.items() if len(who) > 1 and called_name(x).endswith(who)}


def titled(cache: T.Cache, room: str) -> tuple[str, str]:
    groups = {c: x.topic for c, x in cache.rooms.items() if x.topic and R.kind_of(c, "") != "1:1"}
    same = {c: t for c, t in groups.items() if _flat(t) == _flat(room)}
    like = {c: t for c, t in groups.items() if _flat(room) in _flat(t)}
    got = same or (like if len(like) == 1 else {})
    if len(got) > 1:
        raise NoRoom(SAME.format(name=room, names=" · ".join(got.values())))
    if not got:
        near = sorted(groups.values(), key=lambda t: difflib.SequenceMatcher(None, _flat(room), _flat(t)).ratio(), reverse=True)[:NEAR]
        raise NoRoom(NO_ROOM.format(room=room, count=len(groups), names=" · ".join(near) or "없음"))
    return next(iter(got.items()))


def alone(cache: T.Cache, who: str) -> tuple[str, str]:
    pairs = named({c: people[0] for c, x in cache.rooms.items() if R.kind_of(c, "") == "1:1" and len(people := people_of(x)) == 1}, who)
    if len(pairs) > 1:
        raise NoRoom(SAME.format(name=who, names=" · ".join(pairs.values())))
    if not pairs:
        raise NoRoom(NO_ONE.format(who=who))
    conv, name = next(iter(pairs.items()))
    return conv, ONE_TO_ONE.format(who=called_name(name))
