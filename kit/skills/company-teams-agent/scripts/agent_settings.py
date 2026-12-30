"""Teams 에이전트의 설정과 기록 — 어느 방에서 어떤 이름으로 듣나, 어느 글에 답했나, 방 하나를 켜거나 끌 때 나머지 방과 방마다의 설정이 어떻게 되나, 지난 일. 에이전트의 자료 폴더의 파일을 만지고(방의 이름만
받아 둔 채팅에서 찾는다), 방에는 말하지 않는다.

부르는 꼴::

    cfg = config()                          # 켠 데와 맞춘 것 · 그 밖의 파일은 load(이름, 빈 것) · save(이름, 값)
    room = room_of(cfg, conv)               # 그 방의 설정(사본) — 안 켰거나 끈 방이면 None
    turn_on(conv, names, alias) · turn_off(conv)      # 켜고 끈다 — 방을 안 주면 모든 대화다
    minutes_on(cfg) · minutes(on)           # 끝난 회의의 회의록을 여쭙나 — 켜고 끈다
    answered(state, cmid)                   # 답한 글로 적는다
    name = alias_of(conv)                   # 그 방에서 부르는 이름
    who = namesake(name, conv)              # 그 방(빈 글이면 모든 방)에서 같은 이름으로 답하는 남의 에이전트 — 없으면 ""
    with only_one("….lock") as free:         # 두 프로세스가 함께 못 하는 일 — 못 쥐었으면 거짓
    note("…")                               # 지난 일 한 줄 — 주고받은 글은 안 적는다

방마다의 줄(``agent_lines``)이 함께 돈다 — 읽고 고쳐 쓰는 일은 ``HELD`` 를 쥐고 한다.
설정의 ``all`` 은 모든 대화에, ``rooms`` 는 그 방에만 서고 방의 것이 이긴다 — 끈 방도 ``off`` 로 남아, 모든 대화에 켜 두어도 그 방은 조용하다.
``name`` 은 켠 사람이 지은 에이전트의 이름이다 — 다 꺼도 남아, 다시 켤 때 묻지 않는다.
"""

from __future__ import annotations

import contextlib
import msvcrt
import time
from collections.abc import Iterator

import teams_cache as T
import teams_graph as G
import teams_rooms as R
import teams_send as D
from agent_marks import by_bot, named as with_mark
from teams_folder import HELD, load, save
from teams_shelf import shelf

FEATURE = "Teams 에이전트"      # 이 기능의 이름 — 에이전트를 부르는 이름은 켠 사람이 짓는다
CONFIG = "config.json"        # 켠 데와 맞춘 것
HOME = "home.json"         # 켠 사람과 에이전트의 1:1 방 — ``agent_home`` 이 적는다
KEEP_DONE = 2000
NAMESAKE_DAYS = 30      # 이 안에 답한 남의 에이전트만 센다 — 끈 지 오랜 에이전트 때문에 이름을 못 쓰게 되지 않게


@contextlib.contextmanager
def only_one(lock: str) -> Iterator[bool]:
    """이 일을 하는 프로세스는 하나 — 그 이름의 잠금 파일을 쥐면 참, 이미 쥔 쪽이 있으면 거짓."""
    with open(G.home() / lock, "a+b") as f:
        f.seek(0)
        try:
            msvcrt.locking(f.fileno(), msvcrt.LK_NBLCK, 1)
        except OSError:
            yield False
            return
        try:
            yield True
        finally:
            f.seek(0)
            msvcrt.locking(f.fileno(), msvcrt.LK_UNLCK, 1)


def config() -> dict:
    """켠 데와 맞춘 것 — 켠 적이 없으면 빈 것."""
    return load(CONFIG, {})


def note(what: str) -> None:
    with HELD, open(G.home() / "log.txt", "a", encoding="utf-8") as f:
        f.write(f"{time.strftime('%Y-%m-%d %H:%M:%S')} {what}\n")


def answered(state: dict, cmid: str) -> None:
    with HELD:
        now = {**state, "done": (state["done"] + [cmid])[-KEEP_DONE:]}
        save("state.json", now)
        state.update(now)                    # 적힌 뒤에야 그런 것이다 — 못 적었으면 부르는 쪽이 다시 한다


def room_of(cfg: dict, conv: str) -> dict | None:
    """그 방의 설정(사본) — 따로 정한 방이면 그것, 아니면 모든 대화에 켠 것. 켠 사람과 에이전트의 1:1 방이 있으면 켠 사람의 방(``agent_home``)은 어디든 켜 두었으면 듣는다. 안 켰거나 끈 방이거나 사람이 말하는 방이 아니면 None."""
    if not R.spoken_in(conv):
        return None
    room = cfg.get("rooms", {}).get(conv) or cfg.get("all") or listening(cfg) and _with_agent(conv) and {"alias": named(cfg) or FEATURE}
    return dict(room) if room and not room.get("off") else None


def _with_agent(conv: str) -> bool:
    return conv == R.SELF_CHAT and bool(load(HOME, {}).get("conv"))


def off_rooms(cfg: dict) -> list[str]:
    return [conv for conv, room in cfg.get("rooms", {}).items() if room.get("off")]


def listening(cfg: dict) -> bool:
    """켠 데가 하나라도 있나 — 없으면 지켜보는 손이 멈춘다."""
    return bool(cfg.get("all")) or len(off_rooms(cfg)) < len(cfg.get("rooms", {}))


def alias_of(conv: str) -> str:
    """그 방에서 부르는 이름 — 꺼진 방이면 켠 사람이 지은 이름."""
    cfg = config()
    return (room_of(cfg, conv) or {}).get("alias") or named(cfg) or FEATURE


def named(cfg: dict) -> str:
    """켠 사람이 지은 에이전트의 이름 — 아직 안 지었으면 ""."""
    return cfg.get("name", "")


def namesake(alias: str, conv: str) -> str:
    """같은 이름으로 답하는 남의 에이전트가 있으면 「누구(어느 방)」 — ``conv`` 가 "" 이면 모든 방에서 찾는다. 내 에이전트가 제 이름으로 올린 글도 남의 글로 적혀 있어 보낸 기록으로 가린다."""
    since = (time.time() - NAMESAKE_DAYS * 86400) * 1000
    found = next((m for m in shelf.read().messages if not m.mine and m.at >= since and conv in ("", m.conv) and _speaks_as(m, alias) and not D.by_hand(m.id)), None)
    return f"{found.sender.split('(')[0].strip() or '이름 모를 분'}({called_room(found.conv)})" if found else ""


def _speaks_as(m: T.Message, alias: str) -> bool:
    sender = m.sender.split("(")[0].strip()
    return not m.by and sender == alias or by_bot(with_mark(m.own, sender), alias)


def called_room(conv: str) -> str:
    """사람이 알아볼 그 방의 이름 — 방 제목이나 나를 뺀 사람들로, 「이서연 방」. 모르면 「채팅방」."""
    with contextlib.suppress(R.Refused, T.CacheError):
        me = {m.sender for m in shelf.read().messages if m.mine}
        name = " · ".join(n.split("(")[0].strip() for n in looked_up(conv)[1] if n not in me) or "채팅방"
        return name if name.endswith("방") else f"{name} 방"
    return "채팅방"


def looked_up(conv: str) -> tuple[str, list[str]]:
    """(방 열쇠, 사람이 알아볼 그 방의 이름) — 캐시에 없는 방은 거절한다."""
    cache = shelf.read()
    return R.people_in(conv, cache.messages, cache.rooms)


def _own_room(cfg: dict, conv: str) -> dict | None:
    """그 방만의 설정을 ``cfg`` 에 세워 낸다 — 모든 대화의 것으로 듣던 방이면 그것을 뜨고 방 이름을 단다. 끈 방이면 None."""
    room = room_of(cfg, conv)
    if room is None:
        return None
    if "names" not in room:
        room["names"] = []
        with contextlib.suppress(R.Refused, T.CacheError):      # 이름은 status 에서 사람이 알아보라고 단다 — 못 읽어도 설정은 선다
            room["names"] = looked_up(conv)[1]
    cfg.setdefault("rooms", {})[conv] = room
    return room


def turn_on(conv: str, names: list[str], alias: str, sent: bool = False) -> dict:
    """그 방(빈 글이면 모든 대화)에 켠다 — 그 자리에 있던 설정을 간다. 모든 대화의 이름과 처음 지은 이름은 에이전트의 이름으로 적는다.
    ``sent`` 는 파견을 보내느라 켠 방이다. 남은 설정을 낸다."""
    with HELD:
        cfg = config()
        cfg["name"] = alias if not conv else named(cfg) or alias
        rooms = cfg.setdefault("rooms", {})
        room = {"alias": alias}
        if conv:
            rooms[conv] = {**room, "names": names, **({"sent": True} if sent else {})}
        else:
            cfg["all"] = room
        save(CONFIG, cfg)
    return cfg


def turned_on(conv: str) -> bool:
    """켠 사람이 그 방을 짚어 켜 두었나 — 모든 대화에 켠 것과 파견을 보내느라 켠 것은 아니다."""
    room = config().get("rooms", {}).get(conv, {})
    return bool(room) and not room.get("off") and not room.get("sent")


def tune(mine: str) -> None:
    """말투와 성격의 글을 갈아 끼운다."""
    with HELD:
        save(CONFIG, {**config(), "mine": mine})


def minutes_on(cfg: dict) -> bool:
    return cfg.get("minutes", True)


def minutes(on: bool) -> None:
    with HELD:
        save(CONFIG, {**config(), "minutes": on})


def turn_off(conv: str | None) -> dict:
    """방 하나를 끄거나, 안 주면 다 끄고 방의 설정까지 비운다 — 남은 설정을 낸다."""
    with HELD:
        cfg = config()
        if not conv:
            cfg.update(all=None, rooms={})
        elif room := _own_room(cfg, conv):
            room["off"] = True
        save(CONFIG, cfg)
    return cfg
