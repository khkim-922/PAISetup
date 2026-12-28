"""척척박사의 설정과 기록 — 어느 방에서 어떤 이름으로 누구에게 답하나, 어느 글에 답했나, 지난 일. 봇의 자료 폴더의 파일을 만지고(방의 이름만
받아 둔 채팅에서 찾는다), 방에는 말하지 않는다.

부르는 꼴::

    cfg = config()                          # 켠 데와 맞춘 것 · 그 밖의 파일은 load(이름, 빈 것) · save(이름, 값)
    room = room_of(cfg, conv)               # 그 방의 설정(사본) — 안 켰거나 끈 방이면 None
    change(conv, room, since, alias="…")    # 방에서 바꾼 칸을 적는다 · turn_off(conv) 는 끈다
    answered(state, cmid)                   # 답한 글로 적는다
    name = alias_of(conv)                   # 그 방에서 부르는 이름
    who = namesake(name, conv)              # 그 방에서 같은 이름으로 답하는 남의 봇 — 없으면 ""
    with only_one("….lock") as free:         # 두 프로세스가 함께 못 하는 일 — 못 쥐었으면 거짓
    path = of_bot(id, "face.json")          # 그 봇의 파일 이름 — 비서(척척박사)는 "" 이라 이름 그대로다
    note("…")                               # 지난 일 한 줄 — 주고받은 글은 안 적는다

방마다의 줄(``bot_lines``)이 함께 돈다 — 읽고 고쳐 쓰는 일은 ``HELD`` 를 쥐고 한다.
설정의 ``all`` 은 모든 대화에, ``rooms`` 는 그 방에만 서고 방의 것이 이긴다 — 끈 방도 ``off`` 로 남아, 모든 대화에 켜 두어도 그 방은 조용하다.
``name`` 은 켠 사람이 지은 봇의 이름이다 — 다 꺼도 남아, 다시 켤 때 묻지 않는다.
"""

from __future__ import annotations

import contextlib
import json
import msvcrt
import os
import threading
import time
from collections.abc import Callable, Iterator
from typing import Any

import bot_wish as N
import teams_cache as T
import teams_graph as G
import teams_rooms as R
import teams_send as D
from bot_marks import by_bot
from teams_shelf import shelf

CONFIG = "config.json"        # 켠 데와 맞춘 것
HELD = threading.RLock()     # 파일을 읽고 고쳐 쓰는 동안 쥔다
KEEP_DONE = 2000
NAMESAKE_DAYS = 30      # 이 안에 답한 남의 봇만 센다 — 끈 지 오랜 봇 때문에 이름을 못 쓰게 되지 않게
TRIES, AGAIN_S = 40, 0.05     # 다른 프로세스가 그 순간 갈아 끼우거나 읽는 파일은 잠깐 뒤 풀린다


def of_bot(bot: str, name: str) -> str:
    return f"clerks/{bot}/{name}" if bot else name


def _unlocked(do: Callable[[], Any]) -> Any:
    """윈도는 갈아 끼우는 순간의 파일을 열거나, 누가 연 파일을 갈아 끼우면 거절한다 — 풀릴 때까지 다시 한다."""
    for _ in range(TRIES):
        with contextlib.suppress(PermissionError):
            return do()
        time.sleep(AGAIN_S)
    return do()


def load(name: str, empty: dict) -> dict:
    try:
        with HELD:
            return json.loads(_unlocked(lambda: (G.home() / name).read_text(encoding="utf-8")))
    except FileNotFoundError:
        return empty


def save(name: str, value: dict) -> None:
    with HELD:
        tmp = G.home() / f"{name}.tmp"
        tmp.write_text(json.dumps(value, ensure_ascii=False), encoding="utf-8")
        _unlocked(lambda: os.replace(tmp, G.home() / name))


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
        done = (state["done"] + [cmid])[-KEEP_DONE:]
        save("state.json", {**state, "done": done})
        state["done"] = done                 # 적힌 뒤에야 답한 글이다 — 못 적었으면 부르는 쪽이 다시 한다


def room_of(cfg: dict, conv: str) -> dict | None:
    """그 방의 설정(사본) — 따로 정한 방이면 그것, 아니면 모든 대화에 켠 것. 안 켰거나 끈 방이거나 사람이 말하는 방이 아니면 None."""
    if not R.spoken_in(conv):
        return None
    room = cfg.get("rooms", {}).get(conv) or cfg.get("all")
    return dict(room) if room and not room.get("off") else None


def off_rooms(cfg: dict) -> list[str]:
    return [conv for conv, room in cfg.get("rooms", {}).items() if room.get("off")]


def listening(cfg: dict) -> bool:
    """켠 데가 하나라도 있나 — 없으면 지켜보는 손이 멈춘다."""
    return bool(cfg.get("all")) or len(off_rooms(cfg)) < len(cfg.get("rooms", {}))


def names_of(conv: str, alias: str) -> list[str]:
    """그 방에서 봇이 쓰는 이름과 앞서 쓴 이름."""
    return [alias, *(room_of(config(), conv) or {}).get("was", [])]


def alias_of(conv: str) -> str:
    """그 방에서 부르는 이름 — 꺼진 방이면 켠 사람이 지은 이름."""
    cfg = config()
    return (room_of(cfg, conv) or {}).get("alias") or named(cfg) or N.FEATURE


def named(cfg: dict) -> str:
    """켠 사람이 지은 봇의 이름 — 아직 안 지었으면 ""."""
    return cfg.get("name", "")


def namesake(alias: str, conv: str = "") -> str:
    """같은 이름으로 답하는 남의 봇이 있으면 「누구(어느 방)」 — 방을 안 주면 모든 방에서 찾는다. 내 봇이 제 이름으로 올린 글도 남의 글로 적혀 있어 보낸 기록으로 가린다."""
    since = (time.time() - NAMESAKE_DAYS * 86400) * 1000
    found = next((m for m in shelf.read().messages if not m.mine and m.at >= since and conv in ("", m.conv) and by_bot(m.own, [alias]) and not D.by_hand(m.id)), None)
    return f"{found.sender.split('(')[0].strip() or '이름 모를 분'}({called_room(found.conv)})" if found else ""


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


def settings(conv: str, room: dict) -> dict[str, str | bool]:
    """방에서 바꿀 수 있는 것의 지금 값 — ``change`` 가 그대로 받는다."""
    return {"alias": room["alias"], "everyone": bool(room.get("everyone")), "calm": bool(room.get("calm")),
            "rule": config().get("rules", {}).get(conv, "")}


def change(conv: str, room: dict, since: float, **to: Any) -> None:
    """그 방에서 ``settings`` 의 칸을 바꿔 적는다 — ``room`` 은 부르는 쪽이 든 사본이라 함께 바꾼다. 그 사이 끈 방은 되살리지 않는다. ``since`` 보다 앞선
    글은 그 뒤로 안 듣는다 — 안 그러면 지나친 부름에 바꾸자마자 한꺼번에 답한다. 늘 지킬 것(``rule``)은 방의 칸 밖에 둔다 — 껐다 켜도 남는다."""
    with HELD:
        cfg = config()
        if "rule" in to:
            cfg.setdefault("rules", {})[conv] = to.pop("rule")
        for kept in (_own_room(cfg, conv), room):
            if kept:
                kept.update(to, was=N.past(kept, str(to.get("alias", kept["alias"]))), since=since)
        save(CONFIG, cfg)


def turn_on(conv: str, names: list[str], since: float, alias: str, **how: bool) -> dict:
    """그 방(빈 글이면 모든 대화)에 켠다 — 그 자리에 있던 설정을 갈고, 앞서 쓴 이름만 이어 둔다. 모든 대화의 이름과 처음 지은 이름은 봇의 이름으로 적는다.
    남은 설정을 낸다."""
    with HELD:
        cfg = config()
        cfg["name"] = alias if not conv else named(cfg) or alias
        rooms = cfg.setdefault("rooms", {})
        room = {"alias": alias, "was": N.past(rooms.get(conv) or cfg.get("all") or {}, alias), **how, "since": since}
        if conv:
            rooms[conv] = {**room, "names": names}
        else:
            cfg["all"] = room
        save(CONFIG, cfg)
    return cfg


def tune(mine: str) -> None:
    """봇을 맞추는 글을 갈아 끼운다."""
    with HELD:
        save(CONFIG, {**config(), "mine": mine})


def turn_off(conv: str | None = None) -> dict:
    """방 하나를 끄거나, 안 주면 다 끄고 방의 설정까지 비운다 — 남은 설정을 낸다."""
    with HELD:
        cfg = config()
        if not conv:
            cfg.update(all=None, rooms={})
        elif room := _own_room(cfg, conv):
            room["off"] = True
        save(CONFIG, cfg)
    return cfg
