"""Teams 채팅 손의 명령 — 이 PC 의 Teams 앱이 받아 둔 채팅을 찾고 · 읽고, 붙은 파일을 받고, 방에 글을 보내고 · 답장을 달고 · 지울 글을 보인 뒤 지우고 · 입력칸에 넣어 두고, 회의 방의 통화와 전사를 내고, 회의의 자동 기록을 켠다.

부르는 꼴::

    python -X utf8 -I company_teams.py rooms [--days N] [--who 말] [--topic 말]
    python -X utf8 -I company_teams.py read <방> [--from 날] [--to 날] [--last N] [--before <more 가 준 때>]
    python -X utf8 -I company_teams.py find <말 …> [--who 말] [--days N]
    python -X utf8 -I company_teams.py files <방> [--from 날] [--to 날] [--before <more 가 준 때>]            # 그 방에 공유된 파일 · 문서함 링크 · 웹 주소
    python -X utf8 -I company_teams.py fetch <방> <글 id> [--name 말]            # 그 글에 붙은 파일을 이 PC 로 받는다
    python -X utf8 -I company_teams.py send <방 | 나> [글] [--file 파일 …] [--ecm 문서 열쇠 …] [--ecm-file 문서 열쇠 …]
    python -X utf8 -I company_teams.py send --people-file <people.json> [글] …   # 방이 아직 없는 분에게 — 1:1 방을 연다
    python -X utf8 -I company_teams.py reply <방 | 나> <글 id> [글] …            # 그 글을 인용한 답장
    python -X utf8 -I company_teams.py draft <방> [글] [--file 파일 …]           # 입력칸에 넣기만 — 전송은 사람이
    python -X utf8 -I company_teams.py delete <방 | 나> <글 id> [--confirm 열쇠]  # 열쇠 없이 부르면 지울 글을 보이기만 한다
    python -X utf8 -I company_teams.py calls <방>                                # 그 회의 방의 통화들 — 언제 · 누가 · 전사가 섰나
    python -X utf8 -I company_teams.py transcript <방> [--call 통화 열쇠]         # 끝난 회의의 전사를 받는다 — 열쇠가 없으면 가장 나중 통화
    python -X utf8 -I company_teams.py record-auto <방 | 참가 링크>               # 내가 주최한 회의의 자동 기록(전사)을 미리 켠다
    python -X utf8 -I company_teams.py join <참가 링크>                           # 사람의 Teams 앱에 참가 화면을 띄운다 — 들어가는 단추는 사람이
    python -X utf8 -I company_teams.py join --title <제목> --start <시작> --end <끝>   # 링크를 모르면 — 내 일정에 선 그 회의(남이 연 것도)
    python -X utf8 -I company_teams.py login [--for all | web | files | new-chat | sections | room-apps | look-up]   # 회사 계정 로그인 · 허락 창을 띄운다 — all 은 아직 안 받은 것을 한 번에

내는 것 — 표준 출력에 JSON 하나(``OUT_BYTES`` 를 안 넘는다 · 넘치면 오래된 줄부터 덜고 ``more`` 에 이어 읽는 길을 댄다). 앱이 밖으로
싸 둔 큰 값(아주 긴 글)은 안 풀고 ``unread_values`` 에 그 수를 댄다.
종료 값 — 0 됐다 · 2 인자가 틀렸다 · 4 캐시를 못 읽었다(``teams_cache.CacheError`` — 0 건으로 넘기지 않는다) · 5 못 넣었다 · 못 보냈다 ·
못 지웠다 · 못 받았다 · 못 켰다 · 못 띄웠다 · 됐는지 모른다 · 3 웹 Teams 의 로그인이 끊겨 전사를 못 받았다 · 자동 기록을 못 켰다. 문서함 문서에서 멈추면 문서함 손의 값 그대로다(3 로그인 · 7 사람에게 물을 등급). ``sent`` · ``deleted`` 가 참이면 됐다, 거짓이면 안 됐다, ``null`` 이면 모른다 — 모르는 판은 다시 부르지 않는다.

- 원천은 곁의 ``teams_cache`` 하나고 방과 글 줄은 ``teams_rooms`` 가 가린다 — 캐시는 ``teams_shelf`` 가 읽는다. 풀어낸 글을 파일로 남기지 않는다(받은 전사만 Teams 자료 폴더에 둔다)
- 사람 없는 판(일일 보고 · 메일함 스캔)의 AI 는 이 명령을 못 부른다 — 그 판의 막는 줄이 이 파일 이름을 통째로 막는다. 회의 장을 짓는 프로그램만 그 회의 방의 ``rooms`` · ``read`` 를 부른다
- 보내기 · 답장은 ``teams_send``(공식 API), 받기는 ``teams_files``, 문서함 문서는 ``teams_ecm``, 통화는 ``teams_calls``, 전사는 ``teams_transcript``, 지우기는 ``teams_web``(접어 둔 Edge 의 웹 Teams — 자동 기록 켜기도), 내 에이전트가 올린 글이면 ``teams_bot``(봇 서버), 입력칸에 넣기는 ``teams_draft.ps1``(앱 창), 참가 화면은 ``teams_open``(앱 창 — 링크를 모르면 ``teams_link`` 가 웹 Teams 에서 찾는다)이 한다
- 방 열쇠(``room``)는 Teams 의 대화 id 다
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import pathlib
import subprocess
import sys
import time
from collections import Counter, defaultdict
from datetime import datetime

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))   # -I 로 돌면 제 폴더가 찾는 자리에 없다
import teams_bot as C  # noqa: E402
import teams_cache as T  # noqa: E402
import teams_calls as K  # noqa: E402
import teams_ecm as E  # noqa: E402
import teams_files as F  # noqa: E402
import teams_graph as G  # noqa: E402
import teams_link as L  # noqa: E402
import teams_open as O  # noqa: E402
import teams_send as S  # noqa: E402
import teams_shared as H  # noqa: E402
import teams_transcript as R  # noqa: E402
import teams_web as W  # noqa: E402
from teams_shelf import shelf  # noqa: E402
from ep_command import EXIT_SESSION, STAMP_HELP, Stop, add_people_file, distinct, people_of, stamp_of, text_file  # noqa: E402
from ep_session import OUT_BYTES  # noqa: E402 — 형제 ep-login 의 자리는 teams_graph 가 sys.path 에 넣었다
from teams_rooms import has, worded, NO_ROOM, ROOM_AGAIN, SELF_CHAT, Refused, by_people, ids_in, kind_of, no_room, people_in, posted, room_key, shown, stamp, title_names, wordless  # noqa: E402

MOST_ROOMS = 60            # rooms 가 싣는 방 수
MOST_PEOPLE = 60           # 통화 하나에 싣는 참석자 수 — 오래 머문 분부터(넘으면 people_total)
MOST_MEMBERS = 12          # 방 하나에 싣는 참여자 수 — 큰 회의방이 답을 다 먹지 않게(넘으면 members_total)
READ_LAST = 80             # read 가 기간 없이 싣는 마지막 줄 수
MOST_FIND = 60             # find 가 싣는 줄 수
TAIL_ROOM = 600            # fit 뒤에 붙는 칸(dropped · more · no_text · unread_note)의 자리
DOCUMENT_NEXT = (". 문서함 문서는 권한이 있는 분만 연다 — documents 의 readers 에 받는 분(이나 그분의 부서)이 없으면 못 여실 수 있다고 알리고 읽기 권한을 "
                 "드릴지 묻는다(스킬 company-ecm 의 preview-access)")
FIRST_NEXT = ". 그 방이 rooms 에 뜨기 전에 이분께 더 보낼 때도 같은 --people-file 로 부른다(같은 방으로 간다)"
NO_ROOMS = ("그 글자가 든 방이 없다 — 다르게 적혔을 수 있어 recent 에 최근 방부터 실었다. 이름과 사람을 보고 고른다. 거기에도 없고 처음 보내는 분이면 주소록(company-directory)의 find --out 이 쓴 "
            "people.json 을 send --people-file 로 준다")
LINE_CHARS = 4000          # 글 하나의 위 — 긴 붙여넣기 하나가 답을 다 먹지 않게. 답 전체는 ``fit`` 이 ``OUT_BYTES`` 로 막는다
WHY_CHARS = 600            # 창을 다루다 멈춘 까닭의 위
QUOTE_CHARS = 120          # 답장 줄에 싣는 원글의 위 — 어느 글에 단 답장인지 알아볼 만큼
KEY_CHARS = 8              # 지우기 확인 열쇠의 길이
EXIT_OK, EXIT_ARGS, EXIT_CACHE, EXIT_UNDONE = 0, 2, 4, 5
DRAFT_SCRIPT = pathlib.Path(os.environ.get("TEAMS_DRAFT_HAND") or pathlib.Path(__file__).resolve().parent / "teams_draft.ps1")   # 시험장은 대역 손을 준다
DRAFT_SECONDS = 150        # 창 · 입력칸 기다리기를 다 채워도 남는 위
DRAFT_SAID = {             # teams_draft.ps1 의 상태 → 다음 걸음
    "ok": "입력칸에 넣었다 — 보내지 않았다. 사람이 Teams 에서 보고 Enter 를 누른다",
    "differs": "넣었지만 입력칸의 글이 준 글과 다르다(자동 바꿈일 수 있다) — 사람이 보고 고친 뒤 Enter 를 누른다",
    "unseen": "글은 넣었는데 붙여 넣은 파일이 입력칸에 뜨는 것을 못 봤다 — 사람이 파일까지 보고 Enter 를 누른다",
    "lost": "글이 입력칸에 다 들지 않았다 — 다른 창에 쳐졌을 수 있다. 사람이 눈으로 확인한다",
    "no_window": "그 방의 Teams 창이 안 떴다 — 아무것도 안 쳤다. Teams 를 켜고 다시 부른다",
    "no_box": "입력칸을 못 찾았다 — 아무것도 안 쳤다. 사람이 직접 적는다",
    "not_empty": "입력칸에 쓰던 글이 있다 — 아무것도 안 쳤다. 사람이 보내거나 지운 뒤 다시 부른다",
    "not_front": "Teams 창이 앞에 안 섰다 — 아무것도 안 쳤다. Teams 창을 한 번 누르고 다시 부른다",
}


def stamp_exact(ms: float) -> str:
    """이어 읽기의 자리 — 밀리초까지 적어 같은 분의 줄을 가른다."""
    return datetime.fromtimestamp(ms / 1000).strftime("%Y-%m-%d %H:%M:%S.") + f"{int(ms) % 1000:03d}"


def at_of(s: str) -> float:
    try:
        whole, _, milli = s.partition(".")
        return datetime.strptime(whole, "%Y-%m-%d %H:%M:%S").timestamp() * 1000 + int(milli or 0)
    except ValueError:
        raise Refused(f"--before 는 more 가 준 꼴(YYYY-MM-DD HH:MM:SS.mmm)로 준다: {s}") from None


def day(s: str) -> float:
    try:
        return datetime.strptime(s, "%Y-%m-%d").timestamp() * 1000
    except ValueError:
        raise Refused(f"날은 YYYY-MM-DD 꼴로 준다: {s}") from None


def _fail(code: int, why: str) -> int:
    print(json.dumps({"ok": False, "error": why}, ensure_ascii=False))
    return code


def cut(text: str, most: int) -> str:
    return text if len(text) <= most else f"{text[:most]} …(뒤 {len(text) - most}자 줄임 — 통째로는 Teams 에서 본다)"


def line(m: T.Message, originals: dict[tuple[str, int], T.Message]) -> dict:
    out = {"id": str(m.id), "at": stamp(m.at), "who": m.sender, "text": cut(m.text, LINE_CHARS)}
    if m.files:
        out["files"] = [{"name": name, "link": link} for name, link in m.files]
    if m.pictured:
        out["pictured"] = True
    if m.mine:
        out["mine"] = True
    if m.quoted:
        original = originals.get((m.conv, m.quoted))
        out["reply_to"] = {"id": str(m.quoted), "text": cut(original.text if original else m.preview, QUOTE_CHARS)}
    return out


def by_id(ms: list[T.Message]) -> dict[tuple[str, int], T.Message]:
    return {(m.conv, m.id): m for m in shown(ms)}


def fit(out: dict, key: str, newest_first: bool = False) -> dict:
    """답이 ``OUT_BYTES`` 를 넘으면 ``key`` 의 오래된 쪽(시각 차례면 앞 · 새것부터인 목록이면 뒤)부터 덜고 ``dropped`` 에 그 수를 적는다."""
    rows, over, dropped = out[key], _bytes(out) - (OUT_BYTES - TAIL_ROOM), 0
    for row in rows[::-1] if newest_first else rows:
        if over <= 0:
            break
        over -= _bytes(row) + len(", ")
        dropped += 1
    if dropped:
        out[key], out["dropped"] = rows[:-dropped] if newest_first else rows[dropped:], dropped
    return out


def _bytes(value: object) -> int:
    return len(json.dumps(value, ensure_ascii=False).encode("utf-8"))


def _members(people: list[str]) -> dict:
    """싣는 참여자 — ``MOST_MEMBERS`` 까지와, 넘으면 모두 몇인지."""
    return {"members": people[:MOST_MEMBERS], **({"members_total": len(people)} if len(people) > MOST_MEMBERS else {})}


def room_table(ms: list[T.Message], rooms: dict[str, T.Room]) -> list[dict]:
    by = defaultdict(list)
    for m in posted(ms):
        by[m.conv].append(m)
    table = []
    for conv, rs in sorted(by.items(), key=lambda x: -x[1][-1].at):
        r = rooms.get(conv)
        thread = next((m.thread for m in rs if m.thread), "")
        people = sorted({m.sender for m in rs if m.sender})
        bare = len(wordless(rs))
        table.append({
            "room": conv,
            "kind": kind_of(conv, thread),
            "topic": r.topic if r else "",
            "members": r.members if r and r.members else people,
            "count": len(shown(rs)),
            "first": stamp(rs[0].at),
            "last": stamp(rs[-1].at),
            **({"no_text": bare} if bare else {}),      # 글자도 파일 이름도 못 읽은 글의 수
        })
    return table


def cmd_rooms(a, ms, rooms) -> dict:
    table = room_table(ms, rooms)
    if a.days:
        since = stamp((time.time() - a.days * 86400) * 1000)
        table = [r for r in table if r["last"] >= since]
    hits = [r for r in table if (not a.who or any(has(name, a.who) for name in r["members"])) and has(r["topic"], a.topic or "")]
    key = "rooms" if hits or not table else "recent"      # 안 걸렸을 때의 최근 방은 걸린 방과 다른 칸에 둔다
    out = fit({"ok": True, "count": len(hits), "rooms": [], key: [{**r, **_members(r["members"])} for r in (hits or table)[:MOST_ROOMS]],
               "next": "방 하나는 read <room>" if hits else NO_ROOMS if table else "그 사이에 글이 온 방이 이 PC 의 캐시에 없다 — --days 를 넓히거나 뺀다"}, key, newest_first=True)
    if len(hits or table) > len(out[key]):
        out["more"] = f"{len(hits or table)} 곳 가운데 가장 나중 글이 온 {len(out[key])} 곳만 실었다 — 나머지는 --who · --topic 으로 좁힌다"
    return out


def within(a, rs: list) -> list:
    """read · find · files 가 받은 기간(``--from`` · ``--to`` · ``--before``)에 드는 글."""
    if a.since:
        rs = [m for m in rs if m.at >= day(a.since)]
    if a.until:
        rs = [m for m in rs if m.at < day(a.until) + 86400000]
    if a.before:
        rs = [m for m in rs if m.at < at_of(a.before)]
    return rs


def last_ones(a, rs: list[T.Message]) -> list[T.Message]:
    """그 가운데 실을 마지막 줄들 — 기간을 줬으면 ``--last`` 가 없는 한 다 싣는다."""
    most = a.last or (0 if a.since or a.until else READ_LAST)
    return rs[-most:] if most else rs


FILES_NEXT = ("파일은 fetch <room> <id> 로 받는다. 문서함 것은 key 를 스킬 company-ecm 에 준다(name 이 없으면 이름도 거기서 안다). 링크에는 문서가 아닌 주소도 섞여 있으니 물음에 맞는 것을 "
              "고른다. 답할 때 since 부터의 목록이라고 함께 말한다 — 그 앞에 공유된 것은 이 PC 에 없어 Teams 의 그 방 「공유됨」 탭에서 본다")
NO_FILES = "그 사이에 공유된 파일 · 링크가 이 PC 의 캐시에 없다 — 가진 글은 since 부터다. 그 앞의 것은 Teams 의 그 방 「공유됨」 탭에서 본다"


def cmd_files(a, ms, rooms) -> dict:
    conv, names = people_in(a.room, ms, rooms)
    here = [m for m in ms if m.conv == conv]
    rows = within(a, H.shared(here))
    since = H.first(here)
    out = fit({"ok": True, "room": conv, "topic": " · ".join(names), "since": stamp(since) if since else None, "count": len(rows),
               "files": [{"id": str(r.id), "at": stamp(r.at), "who": r.who, "kind": r.kind, **({"name": r.name} if r.name else {}), "link": r.link, **({"key": r.key} if r.key else {})} for r in rows],
               "next": FILES_NEXT if rows else NO_FILES}, "files")
    if left := len(rows) - len(out["files"]):
        out["more"] = more(a, left, rows[left].at + (rows[left - 1].at == rows[left].at))      # 한 글의 것이 갈렸으면 그 글부터 다시 — 1 밀리초를 더한다
    if bare := within(a, wordless(here)):
        out["no_text"] = f"글자 없는 글이 {len(bare)} 개 더 있다 — 그림이거나 이름을 못 읽은 파일이다"
    return out


def more(a, left: int, oldest: float) -> str:
    """덜 실은 답에 붙는 말 — 그대로 부르면 겹침 없이 그 앞이 나온다."""
    keep = f" --from {a.since}" if a.since else ""
    return f'앞에 {left} 줄이 더 있다 — {a.cmd} {a.room}{keep} --before "{stamp_exact(oldest)}" 로 그 앞을 읽는다'


def cmd_read(a, ms, rooms) -> dict:
    conv = room_key(a.room)
    here = [m for m in ms if m.conv == conv]
    rs, bare = shown(here), wordless(here)
    if not posted(here) and conv not in rooms:
        return {"ok": False, "error": NO_ROOM.format(room=conv), "next": ROOM_AGAIN}
    rs, bare = within(a, rs), within(a, bare)
    total, rs = len(rs), last_ones(a, rs)
    r = rooms.get(conv)
    originals = by_id(ms)
    out = {"ok": True, "room": conv, "topic": r.topic if r else "", **_members(r.members if r else []),
           "count": total, "lines": [line(m, originals) for m in rs]}
    out = fit(out, "lines")
    kept = len(out["lines"])
    if kept < total:
        oldest = rs[len(rs) - kept].at if kept else rs[-1].at
        out["more"] = more(a, total - kept, oldest)
        bare = [m for m in bare if m.at >= oldest]          # 그 앞의 것은 more 를 따른 판이 댄다
    if not total and not bare:
        ours = by_people(here)
        out["next"] = (f"그 기간의 글이 이 PC 의 캐시에 없다 — 이 방에서 가진 글은 {stamp(ours[0].at)} ~ {stamp(ours[-1].at)} 의 것이다. 그 앞의 때면 앱이 안 받은 것일 수 있어 "
                       "말이 없었다고 하지 않는다. 기간을 고쳐 다시 읽는다") if ours else "이 PC 의 캐시에 이 방의 글이 없다 — 앱이 안 받은 것이라 말이 없었다는 뜻이 아니다"
    if bare:
        out["no_text"] = f"이 사이에 글자 없는 글이 {len(bare)} 개 더 있다(그림 · 파일일 수 있다) — 무엇인지는 Teams 에서 봐야 안다"
    return out


def cmd_find(a, ms, rooms) -> dict:
    rs = within(a, shown(ms))
    if a.days:
        since = (time.time() - a.days * 86400) * 1000
        rs = [m for m in rs if m.at >= since]
    if a.who:
        rs = [m for m in rs if has(m.sender, a.who)]
    hits = [m for m in rs if worded(m, a.words)]
    total = len(hits)
    hits = hits[-MOST_FIND:]
    originals = by_id(ms)
    out = {"ok": True, "count": total,
           "lines": [{"room": m.conv, "topic": (rooms.get(m.conv) or T.Room(m.conv, "", [])).topic, **line(m, originals)} for m in hits],
           "next": f"{'글자가 맞은 줄만이다 — 같은 뜻을 다르게 적은 글은 빠졌다. 빠짐없이 모아야 하면' if total else '그 글자가 든 줄이 없다 —'} 뜻이 같은 다른 말을 | 로 이어 다시 찾거나"
                   "(\"워크샵|워크숍|MT\"), 있을 만한 방을 rooms 로 골라 read 로 기간을 읽고 뜻으로 고른다"}
    out = fit(out, "lines")
    if (left := total - len(out["lines"])) and out["lines"]:
        out["more"] = f'앞에 {left} 줄이 더 있다 — 같은 부름에 --before "{stamp_exact(hits[-len(out["lines"])].at)}" 를 주어 그 앞을 잇는다'
    return out


def room_names(conv: str, rooms) -> set[str]:
    room = rooms.get(conv)
    if not room:
        raise no_room(conv)
    names = title_names(room)
    if not names:
        raise Refused("이름 없는 방이라 열린 방이 맞는지 확인할 길이 없다 — 사람이 직접 적는다")
    # 창 제목으로만 방을 가리므로, 이름이 겹치면 열려 있던 다른 방에 칠 수 있다
    if any(r.conv != conv and names & title_names(r) for r in rooms.values()):
        raise Refused("같은 이름의 방이 또 있어 창 제목으로 가릴 수 없다 — 사람이 직접 적는다")
    return names


def text_of(a) -> str:
    """보낼 글 — 함께 갈 파일 · 문서가 있으면 비어도 된다."""
    text = text_file(a.body_file, "--body-file 의 파일") if a.body_file else a.text or ""
    text = text.replace("\r", "").replace("\t", " ").strip()
    if not text and not (a.file or getattr(a, "ecm", None) or getattr(a, "ecm_file", None)):
        raise Refused("보낼 글이 비었다")
    return text


def cmd_draft(a, ms, rooms) -> dict:
    text = text_of(a)
    names = sorted(room_names(a.room, rooms))
    files = [str(path) for part in S.cargo(named(a.file)) for path, *_ in part]
    status, why = run_window(a.room, names, text, files)
    if status in ("ok", "differs", "unseen"):
        return {"ok": True, "room": a.room, "to": names, "verified": status == "ok", "next": DRAFT_SAID[status]}
    return {"ok": False, "error": DRAFT_SAID.get(status, why)}


def run_window(conv: str, names: list[str], text: str, files: list[str]) -> tuple[str, str]:
    """입력칸 손(``teams_draft.ps1``)을 한 번 부른다 — (상태 낱말, 상태가 없을 때의 까닭). 넣기만 한다."""
    env = dict(os.environ, TEAMS_DRAFT_ROOM=conv, TEAMS_DRAFT_TEXT=text, TEAMS_DRAFT_NAMES="\n".join(names), TEAMS_DRAFT_FILES="\n".join(files))
    try:
        run = subprocess.run(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(DRAFT_SCRIPT)],
                             env=env, capture_output=True, text=True, errors="replace", timeout=DRAFT_SECONDS,
                             creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    except subprocess.TimeoutExpired:
        return "", "시간 안에 안 끝났다 — 입력칸을 눈으로 확인한다"
    status = (run.stdout.split() or [""])[-1]
    return status, f"창을 다루다 멈췄다 — 입력칸을 눈으로 확인한다: {run.stderr.strip()[:WHY_CHARS]}"


# ── 보내기 · 답장 · 지우기 ──────────────────────────────────────────────────

def message_at(conv: str, key: str | int, ms) -> T.Message:
    hits = [m for m in shown(ms) if m.conv == conv and str(m.id) == str(key)]
    if not hits:
        raise Refused(f"그 방의 캐시에 그 글이 없다: {key} — read 나 find 가 낸 id 를 준다(방금 보낸 글은 1 분쯤 뒤에 뜬다)")
    if len(hits) > 1:
        raise Refused("같은 때에 온 글이 둘이라 id 로 가릴 수 없다 — 사람이 Teams 에서 한다")
    return hits[0]


def named(paths: list[str]) -> list[tuple[str, str]]:
    return [(p, pathlib.Path(p).name) for p in paths]


def newcomer(paths: list[str]) -> tuple[str, list[str]]:
    """방이 아직 없는 한 사람 — (회사 메일, 사람이 알아볼 이름)."""
    people = distinct(people_of(paths))
    if len(people) != 1:
        raise Refused(f"한 분에게만 보낸다 — 사람 파일에 {len(people)} 명이 들었다: " + " / ".join(p.label() for p in people))
    if not people[0].email:
        raise Refused(f"주소록에 회사 메일이 없어 방을 못 연다: {people[0].label()}")
    return people[0].email, [people[0].label()]


def cmd_post(a, ms, rooms) -> dict:
    """send 와 reply — 갔으면 ``sent`` 참, 안 갔으면 거짓, 모르면 null."""
    conv, first = "", ""
    if getattr(a, "people_file", None):
        first, to = newcomer(a.people_file)
    else:
        conv, to = people_in(a.room, ms, rooms)
    text = text_of(a)
    original = message_at(conv, a.message, ms) if a.cmd == "reply" else None
    uploads = bool(S.cargo(named(a.file)).files or a.ecm_file)      # 못 보낼 파일은 문서함을 열기 전에 여기서 멈춘다
    links = [E.link_of(k) for k in a.ecm]
    got = S.send(
        conv, text, original.id if original else 0, files=[*named(a.file), *(E.file_of(k, a.ai_ok) for k in a.ecm_file)],
        links=links, people=ids_in(conv, ms, rooms), first=first)
    out = {"ok": got.state == "sent", "room": got.conv, "to": to, "sent": done(got.state)}
    if original:
        out["reply_to"] = line(original, by_id(ms))
    if got.id:
        out["id"] = got.id
    if got.pictures:
        out["pictures"] = list(got.pictures)
    if got.files:
        out["files"] = [{"name": u.name, "link": u.link} for u in got.files]
    if got.opens:
        out["opens"] = got.opens
    if links and out["sent"] is not False:
        out["documents"] = [{"name": name, "link": link, "readers": readers(key)} for key, (name, link) in zip(a.ecm, links)]
    if got.mentioned:
        out["mentioned"] = list(got.mentioned)
    if got.unnamed:
        out["not_mentioned"] = [f"{name} — 이 방에서 그 사람의 계정을 못 찾아 언급이 아니라 글자로 갔다" for name in got.unnamed]
    out["next" if out["ok"] else "error"] = ("안 보냈다 — " if out["sent"] is False else "") + got.got.say() + (after(bool(links), bool(first)) if out["ok"] else left(got, uploads))
    return out


def readers(key: str) -> list[str]:
    """보낸 뒤에 읽는 권한 명단 — 못 읽어도 보낸 글은 간 것이다."""
    try:
        return E.readers_of(key)
    except Stop as e:
        return [f"명단을 못 읽었다 — {e}"]


def done(state: str) -> bool | None:
    """청한 일이 됐나 — None 은 됐는지 모른다."""
    return {"sent": True, "unknown": None}.get(state, False)


def after(documents: bool, first: bool) -> str:
    """보낸 답에 붙는 다음 걸음."""
    return (DOCUMENT_NEXT if documents else "") + (FIRST_NEXT if first else "")


def left(got: S.Sent, uploads: bool) -> str:
    """못 보낸 답에 붙는 말 — 이미 올라간 파일과, 회사가 허락을 안 줄 때의 다른 길."""
    said = ""
    if got.files:
        said += f". files 의 파일은 내 OneDrive 「{F.FOLDER}」에 이미 올라가 있다"
        if got.state != "unknown":
            said += " — 다시 부르면 한 벌이 더 올라간다"
    blocked = got.got.ability or ("files" if got.state == "refused" and uploads and not got.files else "")
    return said + (f". {G.OTHER_WAY[blocked]}" if blocked else "")


def delete_key(m: T.Message) -> str:
    """지울 글을 사람이 본 판에 묶는 열쇠 — 그 사이 고친 글은 열쇠가 달라져 다시 보이게 된다."""
    return hashlib.sha256(json.dumps([m.conv, m.id, m.text]).encode()).hexdigest()[:KEY_CHARS]


def cmd_delete(a, ms, rooms) -> dict:
    conv, to = people_in(a.room, ms, rooms)
    m = message_at(conv, a.message, ms)
    by_bot = not m.mine and S.by_hand(m.id) and bool(C.here(conv))      # 내 에이전트가 제 이름으로 올린 글이다
    if not m.mine and not by_bot:
        raise Refused(f"내가 보낸 글이 아니다({m.sender}) — 내 글만 지운다")
    seen = {"room": conv, "to": to, "message": line(m, by_id(ms))}
    if a.confirm is None:
        return {"ok": True, "deleted": False, **seen, "confirm": delete_key(m),
                "next": "아직 안 지웠다 — 이 글을 사람에게 그대로 보이고 「지워」를 받으면 같은 명령에 --confirm <confirm 값> 을 붙인다"}
    if a.confirm != delete_key(m):
        raise Refused("확인 열쇠가 이 글과 다르다 — 그 사이 글이 고쳐졌거나 다른 글의 열쇠다. --confirm 없이 다시 불러 사람에게 보인다")
    got = _by_bot(m) if by_bot else W.delete(conv, [m.sender] if conv == SELF_CHAT else to, conv == SELF_CHAT, m.id, m.text or m.files[0][0])
    return {"ok": got.deleted is True, "deleted": got.deleted, **seen,
            "next" if got.deleted else "error": got.why + (". 글에 붙였던 파일은 내 OneDrive 에 그대로 남아 있다" if got.deleted else "")}


def _by_bot(m: T.Message) -> W.Outcome:
    """내 에이전트가 제 이름으로 올린 글을 에이전트의 자격으로 지운다."""
    got = C.take_down(m.conv, m.id, m.sender)
    deleted = done(got.state)
    return W.Outcome(deleted, "지웠다 — 봇 서버가 받았다" if deleted else f"에이전트의 글을 {'지웠는지 모른다' if deleted is None else '못 지웠다'} — {got.why}")


def cmd_fetch(a, ms, rooms) -> dict:
    """글에 붙은 파일을 받는다 — 못 받아도 이름과 링크는 낸다."""
    conv, _ = people_in(a.room, ms, rooms)
    m = message_at(conv, a.message, ms)
    files = [f for f in m.files if not a.name or a.name.lower() in f[0].lower()]
    if not files:
        raise Refused("그 글에 붙은 파일의 이름을 못 읽었다 — 사람이 Teams 에서 연다" if not m.files else
                      f"그 이름의 파일이 없다 — 붙은 것: {' · '.join(name for name, _ in m.files)}")
    rows, why = [], []
    with G.Line("files", answer_s=F.FETCH_S) as to_server:
        for name, link in files:
            path = F.seat_for(F.SAVE_ROOT / str(m.id), name)
            got = F.fetch(to_server, link, path)
            rows.append({"name": name, "link": link, **({"path": str(path)} if got.state == "sent" else {})})
            if got.state != "sent":
                why.append(got.say(F.NOT_GOT))
    return {"ok": not why, "files": rows,
            **({"error": f"못 받은 파일이 있다 — {why[0]}. 사람은 그 link 를 브라우저에서 열어 볼 수 있다"} if why else {"next": F.FETCHED})}


# ── 회의의 통화와 전사 ──────────────────────────────────────────────────────

NO_CALLS = "이 PC 의 캐시에 그 방의 통화 글이 없다 — 회의를 아직 안 열었거나, 회의 방이 아니거나, 앱이 안 받은 옛 회의다. 회의 방은 rooms --topic 으로 찾는다"

TRANSCRIPT_NEXT = ("음성 인식이 적은 글이라 이름 · 숫자 · 회사 낱말이 틀렸을 수 있다. at 은 기록이 돌기 시작한 때(meeting.recorded)부터다. 채팅으로 쓴 말은 여기 없다 — "
                   "read <room> 으로 그 회의 동안의 글을 함께 읽는다")
NOT_A_JOIN = "Teams 참가 링크(…/l/meetup-join/… · …/meet/…)나 --title · --start · --end 셋을 준다"
JOIN_ELSE = " — near(그날의 회의)에 사람이 뜻한 회의가 있으면 그 제목 · 시각으로 다시 부르고, 없으면 사람에게 초대 메일의 참가 링크를 받아 join <참가 링크> 로 부른다"
JOIN_NEXT = "Teams 앱에 참가 화면을 띄우라고 넘겼다. 「지금 참가」는 사람이 누른다. 안 떴다고 하시면 meeting_url 을 드린다"


def clock(at: datetime | None) -> str | None:
    return at.strftime("%Y-%m-%d %H:%M:%S") if at else None


def call_row(c: K.Call) -> dict:
    people = sorted(c.people, key=lambda p: -p.seconds) if len(c.people) > MOST_PEOPLE else c.people
    return {"call": c.id, "started": clock(c.started), "ended": clock(c.ended), "recorded": clock(c.recorded), "organizer": c.organizer, **({} if c.mine is None else {"mine": c.mine}),
            "people": [{"name": p.name, "minutes": round(p.seconds / 60, 1)} for p in people[:MOST_PEOPLE]],
            **({"people_total": len(people)} if len(people) > MOST_PEOPLE else {}), "transcript": c.state,
            **({"auto": True} if c.auto else {})}


def cmd_calls(a, ms, rooms) -> dict:
    conv, names = people_in(a.room, ms, rooms)
    calls = K.calls_in(conv, ms)
    return fit({"ok": True, "room": conv, "topic": " · ".join(names), "count": len(calls), "calls": [call_row(c) for c in calls],
                "next": "transcript 가 ready 인 통화의 전사는 transcript <room> --call <call> 이 받는다" if calls else NO_CALLS}, "calls")


def cmd_transcript(a, ms, rooms) -> dict:
    """끝난 통화 하나의 전사 — 받은 파일의 자리와 앞에서부터 답에 드는 만큼의 말."""
    conv, _ = people_in(a.room, ms, rooms)
    calls = K.calls_in(conv, ms)
    if not calls:
        raise Refused(NO_CALLS)
    call = next((c for c in calls if c.id == a.call.lower()), None) if a.call else calls[-1]
    if not call:
        raise Refused(f"그 방에 그 통화가 없다: {a.call} — calls <방> 이 낸 call 을 준다")
    got = R.fetch(call)
    if got.state == "login":
        raise Stop(EXIT_SESSION, "session", got.why)
    row = {"room": conv, "meeting": call_row(call)}
    if got.state != "ready":
        others = [c.id for c in calls if c is not call and c.state == "ready"]
        return {"ok": False, "state": got.state, "error": got.why, **row, **({"other_calls": others} if others else {})}
    out = {"ok": True, **row, "path": str(got.path), "count": len(got.cues), "speakers": Counter(c.who for c in got.cues),
           "lines": [{"at": f"{int(c.start) // 3600}:{int(c.start) // 60 % 60:02d}:{int(c.start) % 60:02d}", "who": c.who, "text": c.text} for c in got.cues],
           "next": TRANSCRIPT_NEXT if got.cues else "전사는 섰는데 말한 것이 하나도 안 적혔다"}
    out = fit(out, "lines", newest_first=True)
    if out.get("dropped"):
        out["more"] = "뒤의 말은 lines 에 안 실었다 — path 의 파일을 이어 읽는다"
    return out


def record_auto(meeting: str) -> dict:
    """캐시를 앞서 안 읽는다 — 막 잡은 회의의 방은 이 PC 의 캐시에 아직 없다. 주최자가 아닌 회의만 캐시에서 주최자를 찾아 댄다."""
    room, _ = W.meeting_of(meeting)
    got = W.record_auto(meeting)
    if got.state == "login":
        raise Stop(EXIT_SESSION, "session", got.why)
    who = f"(주최자: {name})" if got.state == "not_organizer" and (name := organizer_of(room)) else ""
    return {"ok": got.ok, "state": got.state, "room": room, "next" if got.ok else "error": got.why + who}


def join(a) -> dict:
    """참가 화면까지만 띄운다 — 링크를 모르면 그 회의의 미리 보기에서 읽는다."""
    link = a.link
    if not link:
        if not (a.title and a.start and a.end):
            raise Refused(NOT_A_JOIN)
        got = L.fix((a.title, stamp_of(a.start), stamp_of(a.end)), "peek")
        link = got["meeting"]["meeting_url"] if got["state"] == "seen" else None
        if not link:
            return {"ok": False, "error": L.why(got) + JOIN_ELSE, "near": got.get("near", [])}
    uri = O.join_uri(link)
    if not uri:
        raise Refused(NOT_A_JOIN)
    try:
        O.open_uri(uri)
    except OSError as e:
        return {"ok": False, "meeting_url": link, "error": f"Teams 앱에 참가 화면을 못 띄웠다({e}) — meeting_url 을 사람에게 드려 여시게 한다"}
    return {"ok": True, "meeting_url": link, "next": JOIN_NEXT}


def organizer_of(room: str) -> str:
    try:
        return next((c.organizer for c in reversed(K.calls_in(room, shelf.read().messages)) if c.organizer), "")
    except T.CacheError:
        return ""


WEB = "web"
WEB_SAID = {"login": "창에서 로그인을 마치지 않았다 — 사람이 하실 수 있을 때 다시 부른다", "broken": "웹 Teams 를 못 열었다. 로그인 탓은 아니다 — {why}"}


def login(ability: str) -> dict:
    if ability == G.ALL:
        return login_all()
    if ability == WEB:
        got = W.let_in()
        return {"ok": True, "next": "웹 Teams 에 들어간다 — 막혔던 일을 다시 한다"} if got.state == "ok" else {"ok": False, "error": WEB_SAID[got.state].format(why=got.why)}
    got = G.login(ability)
    ok = got.state == "ok"
    return {"ok": ok, "next" if ok else "error": got.say() + (f". {G.OTHER_WAY[ability]}" if not ok and ability in G.OTHER_WAY else "")}


def login_all() -> dict:
    left = G.login_all()
    if not left:
        return {"ok": True, "next": "회사 계정의 허락을 다 받았다 — 파일 보내기 · 새 분께 보내기 따위를 처음 쓸 때 창이 더 뜨지 않는다"}
    return {"ok": False, "error": "못 받은 허락이 있다 — 까닭과 대신할 길을 전한다. 창을 그냥 닫으셨으면 다시 불러도 된다",
            "left": [{"what": G.CALLED[a], "why": got.why or got.say(), **({"instead": G.OTHER_WAY[a]} if a in G.OTHER_WAY else {})} for a, got in left.items()]}


def parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="company_teams.py", description="이 PC 의 Teams 앱이 받아 둔 채팅을 읽고, 보내고 · 답장하고 · 내 글을 지우고, 끝난 회의의 전사를 받고, 회의의 자동 기록을 켜고, 참가 화면을 띄운다")
    sub = p.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("rooms", help="방 목록 — 가장 나중 글이 온 방부터")
    r.add_argument("--days", type=int, help="이 날 수 안에 글이 온 방만")
    r.add_argument("--who", help="참여자 이름에 이 말이 든 방만")
    r.add_argument("--topic", help="방 이름(회의 제목 · 단체방 이름)에 이 말이 든 방만")
    d = sub.add_parser("read", help="방 하나의 글 — 기간이 없으면 마지막 줄들")
    d.add_argument("room", help="rooms 가 낸 room(열쇠) · 나(나에게 채팅)")
    d.add_argument("--from", dest="since", help="이 날부터(YYYY-MM-DD)")
    d.add_argument("--to", dest="until", help="이 날까지(YYYY-MM-DD)")
    d.add_argument("--last", type=int, help="마지막 이 수만큼")
    d.add_argument("--before", help="이 때 앞의 줄만 — 답의 more 가 준 값을 그대로 준다")
    f = sub.add_parser("find", help="낱말이 다 든 글 줄 — 방을 가리지 않는다")
    f.add_argument("words", nargs="+", help="다 들어야 하는 낱말 — 뜻이 같은 말은 | 로 잇는다(\"워크샵|워크숍|MT\"). 띄어쓰기는 안 가린다")
    f.add_argument("--who", help="보낸 사람 이름에 이 말이 든 줄만")
    f.add_argument("--days", type=int, help="이 날 수 안의 줄만")
    f.add_argument("--from", dest="since", help="이 날부터(YYYY-MM-DD)")
    f.add_argument("--to", dest="until", help="이 날까지(YYYY-MM-DD)")
    f.add_argument("--before", help="이 때 앞의 줄만 — 답의 more 가 준 값을 그대로 준다")
    x = sub.add_parser("files", help="방 하나에 공유된 것 — 붙은 파일 · 문서함 링크 · 글에 적힌 웹 주소. 이 PC 가 받아 둔 글에서 뽑는다")
    x.add_argument("room", help="rooms 가 낸 room(열쇠) · 나(나에게 채팅)")
    x.add_argument("--from", dest="since", help="이 날부터(YYYY-MM-DD)")
    x.add_argument("--to", dest="until", help="이 날까지(YYYY-MM-DD)")
    x.add_argument("--before", help="이 때 앞의 것만 — 답의 more 가 준 값을 그대로 준다")
    t = sub.add_parser("fetch", help="글에 붙은 파일을 이 PC 로 받는다")
    t.add_argument("room", help="rooms 가 낸 room(열쇠) · 나(나에게 채팅)")
    t.add_argument("message", help="read · find 가 낸 그 글의 id")
    t.add_argument("--name", help="이름에 이 말이 든 파일만")
    for name, said in (("draft", "방의 입력칸에 글 · 파일을 넣는다 — 전송은 사람이 Enter"),
                       ("send", "방에 글을 보낸다 — 화면 · 키보드를 안 건드린다"),
                       ("reply", "글 하나에 인용 답장을 단다 — 화면 · 키보드를 안 건드린다"),
                       ("delete", "내가 보낸 글 하나를 지운다 — 열쇠 없이 부르면 지울 글을 보이기만 한다")):
        w = sub.add_parser(name, help=said)
        w.add_argument("room", nargs="?" if name == "send" else None, help="rooms 가 낸 room(열쇠)" + ("" if name == "draft" else " · 나(나에게 채팅)"))
        if name in ("reply", "delete"):
            w.add_argument("message", help="read · find 가 낸 그 글의 id")
        if name == "delete":
            w.add_argument("--confirm", help="먼저 부른 delete 가 낸 confirm — 사람이 「지워」라고 한 뒤에만 준다")
        else:
            w.add_argument("text", nargs="?", help="넣을 글 — 줄바꿈은 그대로 든다" + ("(꾸밈 없이)" if name == "draft" else
                           ". 마크다운(굵게 · 목록 · 표 · 제목 · 인용 · 구분선 · [제목](주소) · 코드)은 Teams 의 꾸밈으로 서고, 방 사람의 「@이름」은 언급이 된다"))
            w.add_argument("--body-file", help="글이 든 UTF-8 파일 — 따옴표 · 표가 든 긴 글을 셸이 깨지 않게")
            w.add_argument("--file", action="append", default=[], metavar="파일", help="함께 보낼 파일 · 그림(여러 번)")
        if name in ("send", "reply"):
            w.add_argument("--ecm", action="append", default=[], metavar="문서열쇠", help="문서함 문서의 링크 — 늘 지금 판이고 권한이 있는 분만 연다(여러 번)")
            w.add_argument("--ecm-file", action="append", default=[], metavar="문서열쇠", help="문서함 문서를 파일로 붙인다 — 사람이 파일로 달라고 했을 때만(여러 번)")
            w.add_argument("--ai-ok", action="store_true", help="--ecm-file 이 등급에서 멈춘 뒤(종료 7) 사람이 된다고 했을 때만")
        if name == "send":
            add_people_file(w, "방이 아직 없는 분께 처음 보낼 때 방 대신 준다")
    c = sub.add_parser("calls", help="회의 방의 통화들 — 언제 시작하고 끝났나 · 누가 얼마나 있었나 · 전사가 섰나")
    s = sub.add_parser("transcript", help="끝난 회의의 전사(누가 언제 무슨 말을 했나)를 받는다 — 화면을 안 건드린다")
    for w in (c, s):
        w.add_argument("room", help="rooms 가 낸 회의 방의 room(열쇠)")
    s.add_argument("--call", metavar="통화열쇠", help="calls 가 낸 call — 없으면 그 방의 가장 나중 통화")
    m = sub.add_parser("record-auto", help="내가 주최한 회의의 자동 기록(전사)을 미리 켠다 — 화면을 안 건드린다")
    m.add_argument("meeting", help="회의 방의 room(열쇠 19:meeting_…)이나 참가 링크")
    j = sub.add_parser("join", help="⚠ 회의의 참가 화면을 사람의 Teams 앱에 띄운다 — 들어가는 단추는 사람이 누른다")
    j.add_argument("link", nargs="?", help="Teams 참가 링크 — 회의실 예약이면 mine 의 teams.link")
    j.add_argument("--title", help="링크를 모를 때 — 일정 줄의 제목 그대로(--start · --end 와 함께)")
    j.add_argument("--start", help=f"그 줄의 시작 — {STAMP_HELP}")
    j.add_argument("--end", help="그 줄의 끝")
    g = sub.add_parser("login", help="회사 계정의 로그인 · 허락 창을 띄우고 사람이 끝내기를 기다린다(5 분까지 · --for all 은 10 분까지). 이미 받은 허락이면 창이 안 뜬다")
    g.add_argument("--for", dest="ability", choices=(*G.ABILITIES, G.ALL, WEB), default="send", help="web 웹 Teams 의 로그인(글 지우기 · 회의 보내기와 고치기 · 전사 · 자동 기록 · 에이전트를 방에 붙이기가 쓴다) · all 아래 것 가운데 안 받은 것을 창 하나로(회사가 하나라도 막으면 하나씩 다시) · send 글 보내기(기본) · files 파일 붙이기와 받기 · new-chat 새 1:1 방 · sections 채팅 목록의 구역 · room-apps 방에 깔린 앱 읽기 · look-up OneDrive · 팀 사이트의 파일 찾기")
    return p


COMMANDS = {"rooms": cmd_rooms, "read": cmd_read, "find": cmd_find, "files": cmd_files, "fetch": cmd_fetch, "draft": cmd_draft, "send": cmd_post, "reply": cmd_post,
            "delete": cmd_delete, "calls": cmd_calls, "transcript": cmd_transcript}
APART = {"login": lambda a: login(a.ability), "record-auto": lambda a: record_auto(a.meeting), "join": join}      # 캐시를 안 읽고 도는 명령
ACTS = ("fetch", "draft", "send", "reply", "delete", "transcript")   # 못 하면 종료 5 인 명령


def main(argv: list[str] | None = None) -> int:
    a = parser().parse_args(argv)
    if a.cmd == "send" and a.people_file and not a.text:      # 방 자리가 비었으니 하나만 온 말은 글이다
        a.room, a.text = None, a.room
    if a.cmd == "send" and bool(a.room) == bool(a.people_file):
        return _fail(EXIT_ARGS, "방과 --people-file 가운데 하나만 준다 — --people-file 은 방이 아직 없는 분에게 쓴다")
    try:
        if a.cmd in APART:
            out = APART[a.cmd](a)
            print(json.dumps(out, ensure_ascii=False))
            return EXIT_OK if out["ok"] else EXIT_UNDONE
        cache = shelf.read()
        out = COMMANDS[a.cmd](a, cache.messages, cache.rooms)
    except T.CacheError as e:
        return _fail(EXIT_CACHE, str(e))
    except Refused as e:
        return _fail(EXIT_ARGS, str(e))
    except Stop as e:
        return _fail(e.code, str(e))
    if cache.wrapped:
        out["unread_values"] = cache.wrapped
        out["unread_note"] = "앱이 밖으로 싸 둔 큰 값이 있어 안 읽었다 — 아주 긴 글 몇 줄이 빠졌을 수 있다"
    print(json.dumps(out, ensure_ascii=False))
    return EXIT_UNDONE if a.cmd in ACTS and not out["ok"] else EXIT_OK


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
