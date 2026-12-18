"""Teams 채팅 손의 명령 — 이 PC 의 Teams 앱이 받아 둔 채팅을 방 목록 · 방 하나 · 찾기로 읽는다. 읽기만 한다.

부르는 꼴::

    python -X utf8 -I company_teams.py rooms [--days N] [--who 말] [--topic 말]
    python -X utf8 -I company_teams.py read <방> [--from 날] [--to 날] [--last N] [--before <more 가 준 때>]
    python -X utf8 -I company_teams.py find <말 …> [--who 말] [--days N]

내는 것 — 표준 출력에 JSON 하나(``OUT_BYTES`` 를 안 넘는다 · 넘치면 오래된 줄부터 덜고 ``more`` 에 이어 읽는 길을 댄다). 앱이 밖으로
싸 둔 큰 값(아주 긴 글)은 안 풀고 ``unread_values`` 에 그 수를 댄다.
종료 값 — 0 됐다 · 2 인자가 틀렸다 · 4 캐시를 못 읽었다(``teams_cache.CacheError`` — 0 건으로 넘기지 않는다).

- 원천은 곁의 ``teams_cache`` 하나다 — 판마다 캐시를 임시 폴더로 떠 읽고 지운다. 풀어낸 글을 파일로 남기지 않는다
- 사람 없는 판(일일 보고 · 메일함 스캔)은 이 명령을 못 부른다 — 그 판의 막는 줄이 이 파일 이름을 통째로 막는다
- 방 열쇠(``room``)는 Teams 의 대화 id 다. ``read`` 는 열쇠 대신 ``rooms`` 가 낸 번호(``n``)도 받는다 — 번호는 같은 순간의 목록에서만
  같으니 열쇠가 기본이다
"""

from __future__ import annotations

import argparse
import json
import pathlib
import sys
import time
from collections import defaultdict
from datetime import datetime

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))   # -I 로 돌면 제 폴더가 찾는 자리에 없다
import teams_cache as T  # noqa: E402

OUT_BYTES = 24000          # 답 하나의 크기 — 회사 손과 같은 대화 도구 한도(ep-login 의 ep_session 이 잰 값과 같은 수)
MOST_ROOMS = 60            # rooms 가 싣는 방 수
MOST_MEMBERS = 12          # rooms 의 방 하나에 싣는 참여자 수 — 큰 회의방 몇이 답을 다 먹지 않게(넘으면 members_total)
READ_LAST = 80             # read 가 기간 없이 싣는 마지막 줄 수
MOST_FIND = 60             # find 가 싣는 줄 수
TAIL_ROOM = 600            # fit 뒤에 붙는 칸(dropped · more · unread_note)의 자리
LINE_CHARS = 600           # 한 줄 글의 위 — 긴 붙여넣기 한 줄이 답을 다 먹지 않게
EXIT_OK, EXIT_ARGS, EXIT_CACHE = 0, 2, 4
SYSTEM_PREFIX = "ThreadActivity/"   # 사람 · 주제 바뀜 같은 방 알림 — 글 줄에 안 싣는다


class Refused(Exception):
    """인자가 틀렸다 — 종료 2 와 그 까닭 한 줄로 맺는다."""


def stamp_exact(ms: float) -> str:
    """이어 읽기의 자리 — 밀리초까지 적어 같은 분의 줄을 가른다."""
    return datetime.fromtimestamp(ms / 1000).strftime("%Y-%m-%d %H:%M:%S.") + f"{int(ms) % 1000:03d}"


def at_of(s: str) -> float:
    try:
        whole, _, milli = s.partition(".")
        return datetime.strptime(whole, "%Y-%m-%d %H:%M:%S").timestamp() * 1000 + int(milli or 0)
    except ValueError:
        raise Refused(f"--before 는 more 가 준 꼴(YYYY-MM-DD HH:MM:SS.mmm)로 준다: {s}") from None


def stamp(ms: float) -> str:
    return datetime.fromtimestamp(ms / 1000).strftime("%Y-%m-%d %H:%M")


def day(s: str) -> float:
    try:
        return datetime.strptime(s, "%Y-%m-%d").timestamp() * 1000
    except ValueError:
        raise Refused(f"날은 YYYY-MM-DD 꼴로 준다: {s}") from None


def _fail(code: int, why: str) -> int:
    print(json.dumps({"ok": False, "error": why}, ensure_ascii=False))
    return code


def kind_of(conv: str, thread: str) -> str:
    if "meeting_" in conv or thread == "meeting":
        return "meeting"
    if conv.endswith("@unq.gbl.spaces"):
        return "1:1"
    return "group"


def line(m: T.Message) -> dict:
    text = m.text if len(m.text) <= LINE_CHARS else m.text[:LINE_CHARS] + " …(줄임)"
    return {"at": stamp(m.at), "who": m.sender, "text": text}


def texts(ms: list[T.Message]) -> list[T.Message]:
    return [m for m in ms if m.text and not m.kind.startswith(SYSTEM_PREFIX) and not m.deleted]


def fit(out: dict, key: str, newest_first: bool = False) -> dict:
    """답이 ``OUT_BYTES`` 를 넘으면 ``key`` 의 오래된 쪽(시각 차례면 앞 · 새것부터인 목록이면 뒤)부터 덜고 ``dropped`` 에 그 수를 적는다."""
    rows = out[key]
    dropped = 0
    while rows and len(json.dumps(out, ensure_ascii=False).encode("utf-8")) > OUT_BYTES - TAIL_ROOM:
        rows.pop(-1 if newest_first else 0)
        dropped += 1
    if dropped:
        out["dropped"] = dropped
    return out


def room_table(ms: list[T.Message], rooms: dict[str, T.Room]) -> list[dict]:
    by = defaultdict(list)
    for m in texts(ms):
        by[m.conv].append(m)
    table = []
    for conv, rs in by.items():
        r = rooms.get(conv)
        thread = next((m.thread for m in rs if m.thread), "")
        people = sorted({m.sender for m in rs if m.sender})
        table.append({
            "room": conv,
            "kind": kind_of(conv, thread),
            "topic": r.topic if r else "",
            "members": r.members if r and r.members else people,
            "count": len(rs),
            "first": stamp(rs[0].at),
            "last": stamp(rs[-1].at),
            "last_ms": rs[-1].at,
        })
    table.sort(key=lambda x: -x["last_ms"])
    for i, row in enumerate(table, 1):
        row["n"] = i
        del row["last_ms"]
    return table


def matches(row: dict, word: str | None, field: str) -> bool:
    if not word:
        return True
    hay = " ".join(row[field]) if isinstance(row[field], list) else row[field]
    return word.lower() in hay.lower()


def cmd_rooms(a, ms, rooms) -> dict:
    table = room_table(ms, rooms)
    if a.days:
        since = stamp((time.time() - a.days * 86400) * 1000)
        table = [r for r in table if r["last"] >= since]
    table = [r for r in table if matches(r, a.who, "members") and matches(r, a.topic, "topic")]
    for row in table:
        if len(row["members"]) > MOST_MEMBERS:
            row["members_total"] = len(row["members"])
            row["members"] = row["members"][:MOST_MEMBERS]
    out = {"ok": True, "count": len(table), "rooms": table[:MOST_ROOMS],
           "next": "방 하나는 read <room>" if table else "걸린 방이 없다 — 조건을 넓히거나 낱말을 바꾼다"}
    return fit(out, "rooms", newest_first=True)


def resolve_room(key: str, ms, rooms) -> str:
    if key.isdigit():
        table = room_table(ms, rooms)
        i = int(key)
        if not 1 <= i <= len(table):
            raise Refused(f"방 번호 {i} 가 목록에 없다(1 ~ {len(table)})")
        return table[i - 1]["room"]
    return key


def cmd_read(a, ms, rooms) -> dict:
    conv = resolve_room(a.room, ms, rooms)
    rs = [m for m in texts(ms) if m.conv == conv]
    if not rs and conv not in rooms:
        return {"ok": False, "error": f"그 방이 캐시에 없다: {conv}", "next": "rooms 로 방 열쇠를 다시 본다"}
    if a.since:
        rs = [m for m in rs if m.at >= day(a.since)]
    if a.until:
        rs = [m for m in rs if m.at < day(a.until) + 86400000]
    if a.before:
        rs = [m for m in rs if m.at < at_of(a.before)]
    total = len(rs)
    if not (a.since or a.until):
        rs = rs[-(a.last or READ_LAST):]
    elif a.last:
        rs = rs[-a.last:]
    r = rooms.get(conv)
    out = {"ok": True, "room": conv, "topic": r.topic if r else "", "members": r.members if r else [],
           "count": total, "lines": [line(m) for m in rs]}
    out = fit(out, "lines")
    shown = len(out["lines"])
    if shown < total:
        cut = rs[len(rs) - shown].at if shown else rs[-1].at
        keep = f" --from {a.since}" if a.since else ""
        out["more"] = f'앞에 {total - shown} 줄이 더 있다 — read {a.room}{keep} --before "{stamp_exact(cut)}" 로 그 앞을 읽는다'
    return out


def cmd_find(a, ms, rooms) -> dict:
    words = [w.lower() for w in a.words]
    rs = texts(ms)
    if a.days:
        since = (time.time() - a.days * 86400) * 1000
        rs = [m for m in rs if m.at >= since]
    if a.who:
        rs = [m for m in rs if a.who.lower() in m.sender.lower()]
    hits = [m for m in rs if all(w in m.text.lower() for w in words)]
    total = len(hits)
    hits = hits[-MOST_FIND:]
    out = {"ok": True, "count": total,
           "lines": [{"room": m.conv, "topic": (rooms.get(m.conv) or T.Room(m.conv, "", [])).topic, **line(m)} for m in hits]}
    out = fit(out, "lines")
    if total > len(out["lines"]):
        out["more"] = "가장 나중 것부터 실었다 — 앞의 것은 낱말을 좁히거나 --days 를 준다"
    if not total:
        out["next"] = "걸린 줄이 없다 — 낱말을 줄이거나 바꾼다(띄어쓰기 · 줄임말)"
    return out


def parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="company_teams.py", description="이 PC 의 Teams 앱이 받아 둔 채팅을 읽는다 — 읽기만 한다")
    sub = p.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("rooms", help="방 목록 — 가장 나중 글이 온 방부터")
    r.add_argument("--days", type=int, help="이 날 수 안에 글이 온 방만")
    r.add_argument("--who", help="참여자 이름에 이 말이 든 방만")
    r.add_argument("--topic", help="방 이름(회의 제목 · 단체방 이름)에 이 말이 든 방만")
    d = sub.add_parser("read", help="방 하나의 글 — 기간이 없으면 마지막 줄들")
    d.add_argument("room", help="rooms 가 낸 room(열쇠) 또는 n(번호)")
    d.add_argument("--from", dest="since", help="이 날부터(YYYY-MM-DD)")
    d.add_argument("--to", dest="until", help="이 날까지(YYYY-MM-DD)")
    d.add_argument("--last", type=int, help="마지막 이 수만큼")
    d.add_argument("--before", help="이 때 앞의 줄만 — 답의 more 가 준 값을 그대로 준다")
    f = sub.add_parser("find", help="낱말이 다 든 글 줄 — 방을 가리지 않는다")
    f.add_argument("words", nargs="+", help="다 들어야 하는 낱말")
    f.add_argument("--who", help="보낸 사람 이름에 이 말이 든 줄만")
    f.add_argument("--days", type=int, help="이 날 수 안의 줄만")
    return p


COMMANDS = {"rooms": cmd_rooms, "read": cmd_read, "find": cmd_find}


def main(argv: list[str] | None = None) -> int:
    a = parser().parse_args(argv)
    try:
        with T.snapshot() as d:
            cache = T.read_cache(d)
    except T.CacheError as e:
        return _fail(EXIT_CACHE, str(e))
    try:
        out = COMMANDS[a.cmd](a, cache.messages, cache.rooms)
    except Refused as e:
        return _fail(EXIT_ARGS, str(e))
    if cache.wrapped:
        out["unread_values"] = cache.wrapped
        out["unread_note"] = "앱이 밖으로 싸 둔 큰 값이 있어 안 읽었다 — 아주 긴 글 몇 줄이 빠졌을 수 있다"
    print(json.dumps(out, ensure_ascii=False))
    return EXIT_OK


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
