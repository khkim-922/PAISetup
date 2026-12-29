"""맡은 일의 방 — 이름으로 방을 찾고, 그 방에 선 글을 챙기는 쪽이 읽을 꼴로 짓는다. 이 PC 의 Teams 캐시를 읽고, 망은 새 1:1 방을 열 때만 쓴다.

부르는 꼴::

    conv, room, who = found(conv, who, room)      # (방 열쇠, 부르는 이름, 상대의 온 이름 — 성 없이 부르신 분도 한 분뿐이면 안다) — ``conv`` 는 맡긴 방, ``room`` 은 한 장에 적힌 방 이름(``HERE`` 면 맡긴 방, "" 이면 그분과의 1:1). 못 찾으면 까닭을 든 ``NoRoom``
    conv, room, who = opened(who, mail)           # 아직 없는 1:1 방을 회사 메일로 연다 — 꼴은 ``found`` 와 같다. 글은 안 보낸다
    alone_with(conv, room)                  # 한 장의 방이 그분과의 1:1 을 뜻하나 — 그러면 회사 메일로 연다
    to_clerk(m, names) · by_whom(m)         # 전용 에이전트가 받을 말인가 · 보낸 분을 가르는 것(계정 id, 모르면 이름)
    calls(m, charge, names) · is_theirs(m, charge)      # 이 일의 상대가 이 에이전트를 부른 글인가 · 상대가 쓴 글인가
    scene = looked(charge, names)           # ``Scene`` — ``names`` 는 이 에이전트의 이름들
    posts = brought(charge)                 # 챙기는 동안 상대가 파일을 붙여 쓴 글들
    scene.lines · scene.fresh · scene.calls · scene.ids      # 읽을 글 · 아직 안 가른 남의 글이 있나 · 상대가 에이전트를 불렀나 · 그 가운데 사람이 쓴 글의 id 들
"""

from __future__ import annotations

from typing import NamedTuple

import agent_clerk_book as B
import agent_marks as M
import agent_posts as P
import agent_settings as S
import teams_cache as T
import teams_graph as G
import teams_rooms as R
import teams_send as D
from agent_charge_book import Charge
from teams_body import called_name
from teams_bot import face_name
from teams_shelf import shelf

BEFORE, MOST = 8, 60          # 맡기 전의 글에서 곁들이는 수 · 한 차례에 읽는 글의 끝
LINE_CHARS = 1000             # 글 하나의 끝 — 이번에 답할 새 글은 ``ORIGINAL_CHARS`` 까지 싣는다
LEFT_OUT = "(맡은 뒤의 글 가운데 앞의 {n} 개는 여기 없다 — 거기 있을 말이 답을 가르면 지어내지 말고 여쭙는다)"
FACES = 5                     # 방의 이름을 못 찾았을 때 댈 후보의 수
OWNER, ME, OTHER_BOT, THEIR_BOT, DESK = "켠 사람", "너", "다른 에이전트", "상대의 에이전트", "업무 대화의 결과"
NO_ONE = "「{who}」 님과의 1:1 채팅이 이 PC 의 Teams 에 아직 없습니다. 주소록에서 그분의 회사 메일을 찾아 함께 적으면 새로 엽니다. 「주소록에서 찾아서 다시 해 줘」라고 하시면 됩니다."
NOT_OPENED = "「{who}」 님과의 1:1 채팅을 새로 열지 못했습니다({why})."
NOT_ASKED = "1:1 채팅을 새로 열려면 회사 계정의 허락이 PC 에서 한 번 필요합니다. PC 의 AI 에게 「Teams 새 방 허락 이어 줘」라고 하시면 창이 뜹니다. 허락하신 뒤에 다시 맡겨 주세요."
NO_LOGIN = "회사 Teams 로그인이 풀려 있습니다. PC 의 AI 에게 「Teams 로그인 이어 줘」라고 하시고, 그 뒤에 다시 맡겨 주세요."
NO_ROOM = "「{room}」이라는 방을 이 PC 의 Teams 에서 못 찾았습니다.{like}"
LIKE = " 비슷한 방: {names}"
SAME = "「{name}」이 여럿입니다. 어느 쪽인지 온 이름으로 알려 주세요: {names}"
HERE = "이 방"
ONE_TO_ONE = "{who} 님과의 1:1 채팅"
NO_NAME = "이름 모를 분"


class NoRoom(Exception):
    """챙길 방을 못 찾았다 — 까닭을 든다."""


class Scene(NamedTuple):
    lines: str
    fresh: bool
    calls: bool
    ids: tuple[int, ...]
    files: tuple[tuple[str, str], ...]      # (전용 에이전트) 상대가 붙인 파일 — (이름, 링크)
    last: int                 # 답장을 걸 만한 글 — 아직 안 가른 남의 글 가운데 끝 것. 없으면 전용 에이전트는 상대의 끝 글이고, 비서는 0


def _flat(name: str) -> str:
    return "".join(name.split()).lower()


def found(conv: str, who: str, room: str) -> tuple[str, str, str]:
    try:
        cache = shelf.read()
    except T.CacheError as e:
        raise NoRoom(str(e)) from None
    who, kind = called_name(who).removesuffix("씨"), R.kind_of(conv, "")
    if room == HERE and kind == "1:1" and (there := cache.rooms.get(conv)) and len(people := _people(there)) == 1:
        who = called_name(people[0])
        return conv, ONE_TO_ONE.format(who=who), who
    if alone_with(conv, room):
        return _with(cache, who)
    at, title = (conv, S.called_room(conv)) if room == HERE else _titled(cache, room)
    people = _named({name: name for name in R.ids_in(at, cache.messages, cache.rooms)}, who)
    return at, title, called_name(next(iter(people))) if len(people) == 1 else who


def alone_with(conv: str, room: str) -> bool:
    """켠 사람과 에이전트의 1:1 에서 적은 「이 방」은 그 방이 아니라 그분과의 1:1 이다."""
    return room == "" or (room == HERE and conv == R.SELF_CHAT)


def opened(who: str, mail: str) -> tuple[str, str, str]:
    if G.login_needed():
        raise NoRoom(NO_LOGIN)
    if G.unasked("new-chat"):
        raise NoRoom(NOT_ASKED)
    got, conv = D.opened(mail)
    if got.state != "sent":
        raise NoRoom(NOT_OPENED.format(who=who, why=got.why or got.state))
    who = called_name(who).removesuffix("씨")
    return conv, ONE_TO_ONE.format(who=who), who


def _people(room: T.Room) -> list[str]:
    """그 방의 사람 — 1:1 방에 든 에이전트는 뺀다."""
    bots = {face_name(bot) for bot in ("", *(x.id for x in B.every()))}
    return [name for name in room.members if name not in bots]


def _named(people: dict[str, str], who: str) -> dict[str, str]:
    """``people`` 은 열쇠 → 온 이름. 그 이름인 분들 — 없으면 성 없이 부르신 것으로 본다."""
    return {k: x for k, x in people.items() if called_name(x) == who} or {k: x for k, x in people.items() if len(who) > 1 and called_name(x).endswith(who)}


def _titled(cache: T.Cache, room: str) -> tuple[str, str]:
    groups = {c: x.topic for c, x in cache.rooms.items() if x.topic and R.kind_of(c, "") != "1:1"}
    same = {c: t for c, t in groups.items() if _flat(t) == _flat(room)}
    like = {c: t for c, t in groups.items() if _flat(room) in _flat(t)}
    got = same or (like if len(like) == 1 else {})
    if len(got) > 1:
        raise NoRoom(SAME.format(name=room, names=" · ".join(got.values())))
    if not got:
        raise NoRoom(NO_ROOM.format(room=room, like=LIKE.format(names=" · ".join(list(like.values())[:FACES])) if like else ""))
    return next(iter(got.items()))


def _with(cache: T.Cache, who: str) -> tuple[str, str, str]:
    alone = _named({c: people[0] for c, x in cache.rooms.items() if R.kind_of(c, "") == "1:1" and len(people := _people(x)) == 1}, who)
    if len(alone) > 1:
        raise NoRoom(SAME.format(name=who, names=" · ".join(alone.values())))
    if not alone:
        raise NoRoom(NO_ONE.format(who=who))
    conv, name = next(iter(alone.items()))
    return conv, ONE_TO_ONE.format(who=called_name(name)), called_name(name)


def looked(charge: Charge, names: list[str]) -> Scene:
    """캐시를 못 읽으면 ``CacheError`` — 말이 없는 것과 다르다."""
    here = sorted((m for m in R.shown(shelf.read().messages) if m.conv == charge.conv), key=lambda m: m.at)
    since = [m for m in here if m.at >= charge.began]
    posts = [*[m for m in here if m.at < charge.began][-BEFORE:], *since][-MOST:]
    others = {m.id for m in here if M.any_bot(m.own) and not M.by_bot(S.with_name(m), names)}      # 거기 건 답장은 그 에이전트에게 한 말이다
    fresh = [m for m in since[-MOST:] if m.id not in charge.handled and m.quoted not in others and _speaks(m, charge, names)]
    new, theirs = {m.id for m in fresh}, {m.id for m in here if charge.bot and is_theirs(m, charge)}
    left = [LEFT_OUT.format(n=len(since) - MOST)] if len(since) > MOST else []
    return Scene("\n".join([*left, *(_line(m, names, m.id in new, m.at < charge.began, m.id in theirs) for m in posts)]), bool(fresh),
                 any(calls(m, charge, names) for m in fresh), tuple(m.id for m in posts if not M.any_bot(m.own)),
                 tuple(f for m in since if m.id in theirs for f in m.files), fresh[-1].id if fresh else next((m.id for m in reversed(posts) if m.id in theirs), 0))


def brought(charge: Charge) -> list[T.Message]:
    return [m for m in R.shown(shelf.read().messages) if m.conv == charge.conv and m.files and m.at >= charge.began and is_theirs(m, charge)]


def _speaks(m: T.Message, charge: Charge, names: list[str]) -> bool:
    """챙기는 쪽이 들을 말인가 — 전용 에이전트의 건이면 그 상대의 말만, 비서가 맡은 일이면 켠 사람 말고 누구의 말이든 듣되 이 에이전트를 부른 말은 상대의 것만 듣는다: 다른 분이 부른 것은 가벼운 답의 몫이다."""
    if charge.bot:
        return is_theirs(m, charge) and to_clerk(m, names)
    return not m.mine and to_clerk(m, names) and (not m.own.startswith(M.CALL) or is_theirs(m, charge))


def is_theirs(m: T.Message, charge: Charge) -> bool:
    """이 일의 상대가 쓴 글인가."""
    return by_whom(m) == charge.by if charge.bot else called_name(m.sender) == charge.who


def by_whom(m: T.Message) -> str:
    return m.by or m.sender


def to_clerk(m: T.Message, names: list[str]) -> bool:
    """전용 에이전트가 받을 말인가 — 누구의 말이든 받는다. 켠 사람도 제 에이전트에게 말을 건다. 에이전트의 글과 다른 에이전트를 부른 말은 아니다."""
    return not (M.any_bot(m.own) or M.by_bot(S.with_name(m), names)) and (not m.own.startswith(M.CALL) or calls_me(m, names))


def calls(m: T.Message, charge: Charge, names: list[str]) -> bool:
    return calls_me(m, names) and is_theirs(m, charge)


def calls_me(m: T.Message, names: list[str]) -> bool:
    return any(M.called(m.own, name) is not None for name in names)


def _line(m: T.Message, names: list[str], new: bool, before: bool, theirs: bool) -> str:
    who = ME if M.by_bot(S.with_name(m), names) else OTHER_BOT if M.any_bot(m.own) else OWNER if m.mine and not theirs else called_name(m.sender) or NO_NAME
    files = f" [붙은 파일: {' · '.join(name for name, _ in m.files)}]" if m.files else ""
    return f"{'[새 글] ' if new else '[맡기 전] ' if before else ''}({R.stamp(m.at)}) {who}: {P.cut(M.bare(m.text, names) if who == ME else m.text, M.ORIGINAL_CHARS if new else LINE_CHARS)}{files}"
