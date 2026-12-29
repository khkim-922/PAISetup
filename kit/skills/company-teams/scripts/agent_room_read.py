"""에이전트가 Teams 방의 글을 스스로 찾아 읽는 도구 ``room`` 의 손 — 이 PC 의 Teams 캐시에서 읽는다. 쓰지도 보내지도 않는다.

부르는 꼴::

    text = read(conv, {"from": "2026-12-19", "to": "2026-12-28", "words": ["워크샵|워크숍|MT"], "who": "강승희", "before": "…"}, mine)   # 고른 글의 줄들과 이어 읽는 법

기간은 정해 두지 않는다 — 모델이 물음에 맞춰 날을 대고, 한 장에 안 들면 답 끝의 ``before`` 로 그 앞을 이어 읽는다.
낱말은 글자로만 맞고 뜻은 모델이 안다 — 한 방에서 글자가 안 맞으면 「없다」고 하지 않고 그 기간의 글을 그대로 내, 모델이 읽고 뜻으로 고르게 한다.
``conv`` 는 물음이 온 방으로, 부르는 쪽(``agent_tool``)이 띄울 때 박는다. 다른 방(``rooms`` 로 고른 ``room`` · 모든 방을 훑는 ``everywhere``)은 켠 사람의
물음(``mine``)에만 열린다 — 남의 물음에 열리면 켠 사람의 1:1 · 다른 단체방 글이 그 방에 나간다.
"""

from __future__ import annotations

from datetime import datetime
from typing import Any

import agent_posts as P
import teams_cache as T
import teams_rooms as R
from agent_home import rooms_of
from agent_marks import ORIGINAL_CHARS
from teams_shelf import shelf

LINE_CHARS = ORIGINAL_CHARS      # 글 하나의 끝 — 한 장은 ``PAGE_CHARS`` 가 막는다
PAGE_CHARS = 24_000        # 한 장의 끝 — 도구 답의 끝(``agent_skills.OUT_BYTES``)에 한국어로 들 만큼
DAY_MS = 86_400_000
STAMP = "%Y-%m-%d %H:%M:%S.%f"
SPEC = {
    "description": ("이 방(물음이 온 방)에서 오간 글을 이 PC 의 Teams 캐시에서 찾아 읽는다. 기간 · 낱말 · 보낸 사람으로 좁히고, 한 장에 안 들면 답 끝의 before 로 그 앞을 "
                    "이어 읽는다. 방 정리 · 요약 · 「아까 그 글」 · 「지난주에 누가 뭐라 했지」처럼 앞서 오간 글이 있어야 답할 때 부른다 — 기간을 물음에 맞게 스스로 댄다. "
                    "words 는 글자만 맞춘다 — 뜻으로 고르는 것은 네가 읽고 한다. 한 방은 words 없이 기간으로 읽는 것이 먼저고, words 는 기간이 길거나 모든 방을 훑을 때 쓴다. "
                    "너를 켠 사람이 묻는 것이면 다른 방도 읽는다: rooms 로 방을 찾아 room 에 그 열쇠를 주거나, everywhere 와 words 로 모든 방을 훑는다."),
    "inputSchema": {
        "type": "object",
        "properties": {
            "from": {"type": "string", "description": "이 날부터(YYYY-MM-DD) — 비우면 처음부터"},
            "to": {"type": "string", "description": "이 날까지(YYYY-MM-DD) — 비우면 지금까지"},
            "words": {"type": "array", "items": {"type": "string"}, "description": "다 들어야 하는 낱말 — 비우면 모든 글. 사람마다 달리 적으니 뜻이 같은 말 · 줄임말 · 영어를 떠올려 | 로 잇는다(\"워크샵|워크숍|MT|1박\"). 띄어쓰기는 안 가린다"},
            "who": {"type": "string", "description": "보낸 사람 이름에 이 말이 든 글만"},
            "before": {"type": "string", "description": "앞 답이 끝에 준 값 — 그 때보다 앞의 글을 잇는다"},
            "room": {"type": "string", "description": "다른 방의 열쇠(rooms 가 낸 room) — 비우면 이 방. 너를 켠 사람의 물음에만 열린다"},
            "everywhere": {"type": "boolean", "description": "모든 방을 훑는다 — words 와 함께 쓴다. 너를 켠 사람의 물음에만 열린다"},
            "rooms": {"type": "string", "description": "방 목록을 낸다 — 방 이름이나 참여자 이름에 든 말(비우면 최근 방부터). 너를 켠 사람의 물음에만 열린다. 이것을 주면 다른 값은 안 본다"},
        },
    },
    "annotations": {"readOnlyHint": True, "destructiveHint": False, "openWorldHint": False},
}
MOST_ROOMS = 40           # 방 목록 한 장의 수
OWNER_ONLY = "다른 방은 너를 켠 사람의 물음에만 열린다 — 이 물음은 이 방의 글로만 답한다"
NO_NAME = "[「{word}」가 이름이나 참여자에 든 방은 없다 — 다르게 적혔을 수 있어 최근 방부터 낸다]"
NO_ROOM = "그 방이 이 PC 의 Teams 캐시에 없다: {room} — rooms 로 방 열쇠를 다시 본다"
MORE_ROOMS = "[나머지 {left} 개는 rooms 에 방 이름이나 사람 이름의 한 토막을 주어 찾는다]"
ROOMS_HEAD = "[방 {shown}/{total} 개 — 가장 나중 글이 온 방부터. room 에 열쇠를 주어 읽는다]"
HEAD = "[이 방의 글 {first} ~ {last} · {shown}/{total} 개]"
MORE = "[그 앞에 {left} 개가 더 있다 — before 에 \"{at}\" 를 주어 이어 읽는다]"
MISSED = "[{what} 의 글자가 든 글은 없다 — 다르게 적었을 수 있어 그 기간의 {whose}글을 그대로 낸다. 읽고 뜻으로 고른다]"
PARTLY = "[words 의 글자가 맞은 글만이다 — 같은 뜻을 다르게 적은 글은 빠졌다. 빠짐없이 모아야 하면 다른 말을 | 로 더 잇거나, 방 하나를 words 없이 기간으로 읽는다]"
SHORTENED = "[글 {n} 개는 길어 뒤를 줄였다(「뒤 …자 줄임」) — 그 글은 다 읽은 것이 아니다. 통째로는 Teams 에서 본다]"
PICTURES = "[그 기간에 그림뿐이라 못 읽은 글이 {n} 개 있다 — 무엇인지는 Teams 에서 봐야 안다]"
NONE = "걸린 글이 없다 — 이 PC 의 Teams 캐시에서 {where} {span}에 본 데까지다. 이 캐시가 거기서 가진 가장 앞 글: {oldest}. {then}"
WIDER = "기간을 넓힌다"
OTHERWISE = "글자가 안 맞았을 뿐 없다는 뜻이 아니다 — 뜻이 같은 다른 말을 | 로 더 잇거나, 있을 만한 방을 rooms 로 골라 words 없이 기간으로 읽는다"


class Bad(ValueError):
    """모델이 준 값을 못 읽었다 — 글은 모델이 읽고 고쳐 다시 부를 말이다."""


def _day(text: str, end: bool = False) -> float:
    try:
        return datetime.strptime(text, "%Y-%m-%d").timestamp() * 1000 + (DAY_MS if end else 0)
    except ValueError:
        raise Bad(f"날은 YYYY-MM-DD 로 준다 — 받은 값: {text}") from None


def _at(text: str) -> float:
    try:
        return datetime.strptime(text, STAMP).timestamp() * 1000
    except ValueError:
        raise Bad(f"before 는 앞 답이 준 값을 그대로 준다 — 받은 값: {text}") from None


def picked(conv: str | None, given: dict[str, Any], posts: list[T.Message]) -> list[T.Message]:
    """``posts`` 가운데 그 방(``None`` 이면 모든 방)에서 고른 글 — 시각 차례."""
    since = _day(given["from"]) if given.get("from") else float("-inf")
    until = _day(given["to"], end=True) if given.get("to") else float("inf")
    until = min(until, _at(given["before"])) if given.get("before") else until
    there = rooms_of(conv) if conv else set()
    words, who = [str(w) for w in given.get("words") or []], str(given.get("who") or "")
    return [m for m in posts if (conv is None and R.spoken_in(m.conv) or m.conv in there) and since <= m.at < until and R.has(m.sender, who) and R.worded(m, words)]


def _place(room: T.Room | None, conv: str) -> str:
    """방을 사람이 알아볼 이름으로 — 단체방은 방 이름, 1:1 은 상대."""
    if conv == R.SELF_CHAT:
        return "나에게 채팅"
    return (room.topic or " · ".join(room.members[:3])) if room else conv


def rooms(word: str, cache: Any) -> str:
    """방 목록 — 방 이름이나 참여자에 ``word`` 가 든 방(없으면 모든 방), 가장 나중 글이 온 방부터."""
    last: dict[str, float] = {}
    for m in R.shown(cache.messages):
        if R.spoken_in(m.conv):
            last[m.conv] = max(last.get(m.conv, 0), m.at)
    recent = sorted(last, key=lambda c: -last[c])
    hits = [c for c in recent if R.has(" ".join((_place(cache.rooms.get(c), c), *(cache.rooms[c].members if c in cache.rooms else ()))), word)]
    missed = [] if hits else [NO_NAME.format(word=word)]
    hits = hits or recent
    lines = [f"- room {c} · {_place(cache.rooms.get(c), c)} · 마지막 글 {R.stamp(last[c])}" for c in hits[:MOST_ROOMS]]
    left = [MORE_ROOMS.format(left=len(hits) - len(lines))] if len(hits) > len(lines) else []
    return "\n".join([*missed, ROOMS_HEAD.format(shown=len(lines), total=len(hits)), *lines, *left])


def read(conv: str, given: dict[str, Any], mine: bool = False) -> str:
    """고른 글을 새것부터 한 장에 드는 만큼 시각 차례로 — 덜 실었으면 끝에 이어 읽는 값을 단다. 다른 방은 ``mine`` 일 때만 연다."""
    elsewhere = given.get("rooms") is not None or given.get("everywhere") or (given.get("room") and given["room"] != conv)
    if elsewhere and not mine:
        raise Bad(OWNER_ONLY)
    cache = shelf.read()
    if given.get("rooms") is not None:
        return rooms(str(given["rooms"]), cache)
    messages = cache.messages
    if given.get("everywhere"):
        conv = None
    elif given.get("room"):
        conv = R.room_key(str(given["room"]))
        if not {m.conv for m in messages} & rooms_of(conv):
            raise Bad(NO_ROOM.format(room=conv))
    posts, words, who = R.shown(messages), given.get("words"), given.get("who")
    among, notes = picked(conv, given, posts), [PARTLY] if words else []
    if not among and conv is not None and words and who and (among := picked(conv, {**given, "words": []}, posts)):
        notes = [MISSED.format(what="words", whose=f"{who} 의 ")]
    if not among and conv is not None and (words or who) and (among := picked(conv, {**given, "words": [], "who": ""}, posts)):
        notes = [MISSED.format(what=" · ".join(name for name, value in (("words", words), ("who", who)) if value), whose="")]
    bare = picked(conv, {**given, "words": []}, R.wordless(messages))
    where = "모든 방" if conv is None else _place(cache.rooms.get(conv), conv)
    if not among:
        there = rooms_of(conv) if conv else set()
        here = R.posted([m for m in messages if conv is None and R.spoken_in(m.conv) or m.conv in there])
        span = f"{given.get('from') or '처음'} ~ {given.get('to') or '지금'} "
        none = NONE.format(where=where, span=span, then=OTHERWISE if (words or who) and conv is None else WIDER, oldest=R.stamp(here[0].at) if here else "없음")
        return "\n".join([none, *([PICTURES.format(n=len(bare))] if bare else [])])
    named = (lambda m: f"{_place(cache.rooms.get(m.conv), m.conv)} · {m.sender}") if conv is None else (lambda m: m.sender)
    lines, first = P.rows(among, LINE_CHARS, PAGE_CHARS, named)
    kept = sum(1 for m in among if m.at >= first.at)
    if short := sum(1 for m in among[-kept:] if max(len(m.words), len(m.boxed)) > LINE_CHARS):
        notes.append(SHORTENED.format(n=short))
    if bare := [m for m in bare if kept == len(among) or m.at >= first.at]:      # 그 앞의 것은 before 로 이은 장이 댄다
        notes.append(PICTURES.format(n=len(bare)))
    out = [*notes, HEAD.replace("이 방", where).format(first=R.stamp(first.at), last=R.stamp(among[-1].at), shown=kept, total=len(among)), lines]
    if kept < len(among):
        out.append(MORE.format(left=len(among) - kept, at=datetime.fromtimestamp(first.at / 1000).strftime(STAMP)))
    return "\n".join(out)
