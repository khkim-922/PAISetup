"""맡은 일의 방 — 이름으로 방을 찾고, 그 방에 선 글을 챙기는 쪽이 읽을 꼴로 짓는다. 이 PC 의 Teams 캐시만 읽는다.

부르는 꼴::

    conv, room, who = found(conv, who, room)      # (방 열쇠, 부르는 이름, 상대의 온 이름 — 성 없이 부르신 분도 한 분뿐이면 안다) — ``conv`` 는 맡긴 방, ``room`` 은 한 장에 적힌 방 이름(``HERE`` 면 맡긴 방, "" 이면 그분과의 1:1). 못 찾으면 까닭을 든 ``NoRoom``
    to_clerk(m, names) · by_whom(m)         # 전용 봇이 받을 말인가 · 보낸 분을 가르는 것(계정 id, 모르면 이름)
    calls(m, charge, names) · is_theirs(m, charge)      # 이 일의 상대가 이 봇을 부른 글인가 · 상대가 쓴 글인가
    name = owner_name()                     # 켠 사람을 부르는 이름 — 이 PC 에서 적은 글이 없으면 ""
    scene = looked(charge, names)           # ``Scene`` — ``names`` 는 이 봇의 이름들
    posts = brought(charge)                 # 챙기는 동안 상대가 파일을 붙여 쓴 글들
    scene.lines · scene.fresh · scene.calls · scene.ids      # 읽을 글 · 아직 안 가른 남의 글이 있나 · 상대가 봇을 불렀나 · 그 가운데 사람이 쓴 글의 id 들
"""

from __future__ import annotations

from typing import NamedTuple

import bot_marks as M
import bot_settings as S
import teams_cache as T
import teams_rooms as R
from bot_charge_book import Charge
from teams_body import called_name
from teams_shelf import shelf

BEFORE, MOST = 8, 60          # 맡기 전의 글에서 곁들이는 수 · 한 차례에 읽는 글의 끝
LINE_CHARS = 1000
FACES = 5                     # 방의 이름을 못 찾았을 때 댈 후보의 수
OWNER, ME, OTHER_BOT, THEIR_BOT, DESK = "켠 사람", "너", "다른 봇", "상대의 봇", "업무 대화의 결과"
NO_ONE = "「{who}」 님과의 1:1 채팅을 이 PC 의 Teams 에서 못 찾았습니다. 그분과 채팅을 한 번 여시거나, 그분이 계신 단체방 이름을 알려 주시면 됩니다."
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
    files: tuple[tuple[str, str], ...]      # (전용 봇) 상대가 붙인 파일 — (이름, 링크)
    last: int                 # 답장을 걸 만한 글 — 아직 안 가른 남의 글 가운데 끝 것. 없으면 전용 봇은 상대의 끝 글이고, 비서는 0


def owner_name() -> str:
    try:
        return next((called_name(m.sender) for m in reversed(shelf.read().messages) if m.mine and m.sender), "")
    except T.CacheError:
        return ""


def _flat(name: str) -> str:
    return "".join(name.split()).lower()


def found(conv: str, who: str, room: str) -> tuple[str, str, str]:
    try:
        cache = shelf.read()
    except T.CacheError as e:
        raise NoRoom(str(e)) from None
    who, kind = called_name(who).removesuffix("씨"), R.kind_of(conv, "")
    if room == HERE and kind == "1:1" and (there := cache.rooms.get(conv)) and len(there.members) == 1:
        who = called_name(there.members[0])
        return conv, ONE_TO_ONE.format(who=who), who
    if room in ("", HERE) and (room == "" or conv == R.SELF_CHAT):
        return _with(cache, who)
    at, title = (conv, S.called_room(conv)) if room == HERE else _titled(cache, room)
    people = _named({name: name for name in R.ids_in(at, cache.messages, cache.rooms)}, who)
    return at, title, called_name(next(iter(people))) if len(people) == 1 else who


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
    alone = _named({c: x.members[0] for c, x in cache.rooms.items() if R.kind_of(c, "") == "1:1" and len(x.members) == 1}, who)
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
    others = {m.id for m in here if M.any_bot(m.own) and not M.by_bot(m.own, names)}      # 거기 건 답장은 그 봇에게 한 말이다
    fresh = [m for m in since[-MOST:] if m.id not in charge.handled and m.quoted not in others and _speaks(m, charge, names)]
    new, theirs = {m.id for m in fresh}, {m.id for m in here if charge.bot and is_theirs(m, charge)}
    return Scene("\n".join(_line(m, names, m.id in new, m.at < charge.began, m.id in theirs) for m in posts), bool(fresh),
                 any(calls(m, charge, names) for m in fresh), tuple(m.id for m in posts if not M.any_bot(m.own)),
                 tuple(f for m in since if m.id in theirs for f in m.files), fresh[-1].id if fresh else next((m.id for m in reversed(posts) if m.id in theirs), 0))


def brought(charge: Charge) -> list[T.Message]:
    return [m for m in R.shown(shelf.read().messages) if m.conv == charge.conv and m.files and m.at >= charge.began and is_theirs(m, charge)]


def _speaks(m: T.Message, charge: Charge, names: list[str]) -> bool:
    """챙기는 쪽이 들을 말인가 — 전용 봇의 건이면 그 상대의 말만, 비서가 맡은 일이면 켠 사람 말고 누구의 말이든 듣되 이 봇을 부른 말은 상대의 것만 듣는다: 다른 분이 부른 것은 가벼운 답의 몫이다."""
    if charge.bot:
        return is_theirs(m, charge) and to_clerk(m, names)
    return not m.mine and to_clerk(m, names) and (not m.own.startswith(M.CALL) or is_theirs(m, charge))


def is_theirs(m: T.Message, charge: Charge) -> bool:
    """이 일의 상대가 쓴 글인가."""
    return by_whom(m) == charge.by if charge.bot else called_name(m.sender) == charge.who


def by_whom(m: T.Message) -> str:
    return m.by or m.sender


def to_clerk(m: T.Message, names: list[str]) -> bool:
    """전용 봇이 받을 말인가 — 누구의 말이든 받는다. 켠 사람도 제 봇에게 말을 건다. 봇의 글과 다른 봇을 부른 말은 아니다."""
    return not (M.any_bot(m.own) or M.by_bot(m.own, names)) and (not m.own.startswith(M.CALL) or calls_me(m, names))


def calls(m: T.Message, charge: Charge, names: list[str]) -> bool:
    return calls_me(m, names) and is_theirs(m, charge)


def calls_me(m: T.Message, names: list[str]) -> bool:
    return any(M.called(m.own, name) is not None for name in names)


def _line(m: T.Message, names: list[str], new: bool, before: bool, theirs: bool) -> str:
    who = ME if M.by_bot(m.own, names) else OTHER_BOT if M.any_bot(m.own) else OWNER if m.mine and not theirs else called_name(m.sender) or NO_NAME
    files = f" [붙은 파일: {' · '.join(name for name, _ in m.files)}]" if m.files else ""
    return f"{'[새 글] ' if new else '[맡기 전] ' if before else ''}({R.stamp(m.at)}) {who}: {M.bare(m.text, names)[:LINE_CHARS] if who == ME else m.text[:LINE_CHARS]}{files}"
