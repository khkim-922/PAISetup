"""OneDrive · 팀 사이트 파일 손의 명령 — 내가 열 수 있는 파일을 찾고 받고, 내 OneDrive 에 새 파일이나 다음 판을 올린다. Teams 채팅의 캐시는 안 연다.

부르는 꼴::

    python -X utf8 -I company_drive.py find <낱말 …> [--from <more 가 준 수>]
    python -X utf8 -I company_drive.py get <file> [--to 폴더]
    python -X utf8 -I company_drive.py put <이 PC 의 파일> [--folder "내 OneDrive 의 폴더"] [--name 이름] [--confirm 열쇠]     # 새 파일
    python -X utf8 -I company_drive.py put <이 PC 의 파일> --over <file> [--confirm 열쇠]                                   # 내 파일의 다음 판

내는 것은 JSON 한 줄이다 — ``ok`` 와 ``next``(됐다) 나 ``error``(왜 안 됐나). 종료 값은 0 됐다 · 2 준 것이 틀렸다 · 5 못 했다.

- 채팅 명령(``company_teams.py``)과 입구가 다르다 — 방에 보낸 에이전트에게 채팅은 닫은 채 이것만 열 수 있다
- ``put`` 은 열쇠 없이 부르면 무엇이 바뀌나를 보이기만 한다. 열쇠는 본 판과 올릴 파일에 묶여, 그 사이 어느 쪽이든 달라지면 안 올리고 다시 보인다
- 다음 판은 내 OneDrive 의 파일에만 올린다. 올리기 전에 지금 판을 이 PC 에 받아 두고, 못 받으면 안 올린다
- 사람 없는 판(일일 보고 · 메일함 스캔)의 AI 는 이 명령을 못 부른다 — 그 판의 막는 줄이 이 파일 이름을 통째로 막는다
"""

from __future__ import annotations

import argparse
import hashlib
import json
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))   # -I 로 돌면 제 폴더가 찾는 자리에 없다
import teams_drive as D  # noqa: E402
import teams_files as F  # noqa: E402
import teams_graph as G  # noqa: E402
from teams_rooms import Refused  # noqa: E402

EXIT_OK, EXIT_ARGS, EXIT_UNDONE = 0, 2, 5
KEY_CHARS = 8                # 올리기 확인 열쇠의 길이
NOT_FOUND = {"unknown": "서버의 답을 못 받았다 — 다시 불러도 된다", "broken": "찾기 전에 멈췄다"}
NOT_PUT = {"unknown": "올라갔는지 모른다 — --confirm 없이 같은 명령을 다시 불러 지금 판을 본다", "broken": "올리기 전에 멈췄다"}
FIND_NEXT = ("고른 것은 get <file> 로 받는다. mine 은 내 OneDrive 의 파일이다. 물음에 맞는 것이 없으면 없다고 하기 전에 낱말을 줄이거나 바꿔 다시 찾는다 — 이름과 본문을 함께 찾고, 켠 사람이 열 수 있는 것만 나온다")
FIND_NONE = "그 말로 걸린 파일이 없다 — 낱말을 줄이거나 다르게 적어 다시 찾는다. 방금 올라온 파일은 아직 안 걸릴 수 있다. 채팅방에 붙은 것이면 company_teams.py 의 files <방> 이 낸다"
SHOW_NEXT = ("아직 안 올렸다 — 바뀔 것을 파일의 주인(이 PC 에 로그인한 분)께 그대로 보이고 「올려」 를 받으면 같은 명령에 --confirm {key} 를 붙인다. "
             "다른 분의 「올려」 로는 올리지 않는다")
PUT_NEW = "내 OneDrive 에 올렸다 — 아직 나만 연다(그 폴더를 이미 함께 쓰면 그분들도). 다른 분께는 company_teams.py 의 send --file 로 보낸다"
PUT_OVER = "다음 판으로 올렸다 — 앞 판은 before 에 받아 두었고, OneDrive 의 그 파일 「버전 기록」 에서도 되돌린다"
LOCKED = b"DRMONE"           # 회사 문서 잠금(Fasoo)이 걸린 파일의 머리에 든 글자
HEAD_BYTES = 16
WARN_LOCKED = ("올릴 파일에 회사 문서 잠금이 걸려 있다 — 올리면 OneDrive · Teams 의 웹과 휴대폰에서는 안 열릴 수 있고, 잠금 프로그램이 도는 회사 PC 에서 받아야 열린다. 이것도 함께 알린다")
WARN_OVER = ". 지금 파일을 웹에서 여시던 것이면 --over 없이 새 파일로 따로 두는 길도 있다고 여쭌다"
NOT_MINE = "내 OneDrive 의 파일이 아니라 고쳐 올리지 않는다: {name} — 고친 것은 --over 없이 내 OneDrive 의 새 파일로 올린다"
TAKEN = "그 자리에 같은 이름의 파일이 있다: {name}({at} · {who}) — 다음 판으로 올리려면 --over {file}, 따로 두려면 --name 으로 다른 이름을 준다"


def cmd_find(a) -> dict:
    with G.Line(G.LOOKUP) as line:
        got, items, more = D.find(line, " ".join(a.words), a.start)
        if got.state != "sent":
            return _failed(got, NOT_FOUND)
        mine = D.my_drive(line)[1]
    out = {"ok": True, "count": len(items), "files": [_row(x, mine) for x in items], "next": FIND_NEXT if items else FIND_NONE}
    if more and items:
        out["more"] = f"더 있다 — 같은 낱말에 --from {a.start + len(items)}"
    return out


def cmd_get(a) -> dict:
    with G.Line(G.LOOKUP, answer_s=F.FETCH_S) as line:
        got, item = D.look(line, a.file)
        if got.state != "sent":
            return _failed(got, F.NOT_GOT)
        if item.folder:
            raise Refused(f"폴더라 못 받는다: {item.name} — 그 안의 파일을 find 로 찾는다")
        path = F.seat_for(pathlib.Path(a.to).resolve() if a.to else F.SAVE_ROOT / "drive", item.name)
        got = D.receive(line, a.file, path)
    return {"ok": True, **_row(item), "path": str(path), "next": F.FETCHED} if got.state == "sent" else _failed(got, F.NOT_GOT)


def cmd_put(a) -> dict:
    path = pathlib.Path(a.path).resolve()
    size = F.size_of(path)
    with G.Line("files", answer_s=F.FETCH_S) as line:
        now = _over(line, a.over) if a.over else _new(line, a.folder, a.name or path.name)
        if isinstance(now, G.Outcome):
            return _failed(now, NOT_PUT)
        key = _key(path, now)
        if a.confirm is None:
            warning = {"warning": WARN_LOCKED + (WARN_OVER if a.over else "")} if _locked(path) else {}
            return {"ok": True, "put": False, **now["seen"], **warning, "new": {"path": str(path), "size": size}, "confirm": key, "next": SHOW_NEXT.format(key=key)}
        if a.confirm != key:
            raise Refused("확인 열쇠가 지금과 다르다 — 그 사이 그 파일이나 올릴 파일이 바뀌었다. --confirm 없이 다시 불러 보인다")
        return _put_over(line, path, now["item"]) if a.over else _put_new(line, path, a.folder, a.name or path.name)


def _over(line: G.Line, file: str) -> dict | G.Outcome:
    got, item = D.look(line, file)
    if got.state != "sent":
        return got
    got, mine = D.my_drive(line)
    if got.state != "sent":
        return got
    if item.drive != mine:
        raise Refused(NOT_MINE.format(name=item.name))
    if item.folder:
        raise Refused(f"폴더다: {item.name} — 그 안의 파일을 고른다")
    return {"item": item, "seen": {"will": "내 파일의 다음 판으로 올린다 — 이름은 그대로다", "now": _row(item)}, "at": [file, item.version]}


def _new(line: G.Line, folder: str, name: str) -> dict | G.Outcome:
    if folder:
        got, there = D.seat(line, folder)
        if got.state != "sent":
            return got
        if not there or not there.folder:
            raise Refused(f"내 OneDrive 에 그 폴더가 없다: {folder}")
    got, there = D.seat(line, folder, name)
    if got.state != "sent":
        return got
    if there:
        raise Refused(TAKEN.format(name=there.name, at=there.at, who=there.who, file=there.file))
    return {"item": None, "seen": {"will": f"내 OneDrive 「{folder or '맨 위'}」 에 새 파일 「{name}」 로 올린다"}, "at": [folder, name]}


def _key(path: pathlib.Path, now: dict) -> str:
    """사람이 본 자리 · 그 판 · 올릴 파일의 속에 묶는다."""
    with open(path, "rb") as f:
        inside = hashlib.file_digest(f, "sha256").hexdigest()
    return hashlib.sha256(json.dumps([*now["at"], inside]).encode()).hexdigest()[:KEY_CHARS]


def _locked(path: pathlib.Path) -> bool:
    with open(path, "rb") as f:
        return LOCKED in f.read(HEAD_BYTES)


def _put_new(line: G.Line, path: pathlib.Path, folder: str, name: str) -> dict:
    got, item = D.add(line, path, folder, name)
    return {"ok": True, "put": True, **_row(item), "next": PUT_NEW} if got.state == "sent" else _failed(got, NOT_PUT)


def _put_over(line: G.Line, path: pathlib.Path, item: D.Item) -> dict:
    before = F.seat_for(F.SAVE_ROOT / "before", item.name)
    if (got := D.receive(line, item.file, before)).state != "sent":
        return {"ok": False, "put": False, "error": f"지금 판을 못 받아 두어 안 올렸다 — {got.say(F.NOT_GOT)}"}
    got, new = D.replace(line, path, item.file)
    return {"ok": True, "put": True, **_row(new), "before": str(before), "next": PUT_OVER} if got.state == "sent" else {**_failed(got, NOT_PUT), "before": str(before)}


def _row(x: D.Item, mine: str = "") -> dict:
    return {"file": x.file, "name": x.name, "at": x.at, "who": x.who, "link": x.link, **({"size": x.size} if x.size is not None else {}), **({"mine": True} if mine and x.drive == mine else {})}


def _failed(got: G.Outcome, words: dict[str, str]) -> dict:
    return {"ok": False, "error": got.say(words) + (f". {G.OTHER_WAY[got.ability]}" if got.ability in G.OTHER_WAY else "")}


def parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="company_drive.py", description="내가 열 수 있는 OneDrive · 팀 사이트의 파일을 찾고 받고, 내 OneDrive 에 올린다")
    sub = p.add_subparsers(dest="cmd", required=True)
    f = sub.add_parser("find", help="이름이나 본문에 그 말이 든 파일 — 내 OneDrive · 팀 사이트 · 나와 함께 쓰는 다른 분의 파일")
    f.add_argument("words", nargs="+", help="찾을 말 — 띄어 쓴 낱말이 다 든 것을 찾는다. 이름만은 filename:물량표, 종류는 filetype:xlsx, 쓴 분은 author:이름")
    f.add_argument("--from", dest="start", type=int, default=0, help="답의 more 가 준 수를 그대로 준다")
    g = sub.add_parser("get", help="파일 하나를 이 PC 로 받는다")
    g.add_argument("file", help="find 가 낸 file")
    g.add_argument("--to", help="받아 둘 폴더 — 없으면 임시 폴더")
    u = sub.add_parser("put", help="내 OneDrive 에 올린다 — 열쇠 없이 부르면 무엇이 바뀌나를 보이기만 한다")
    u.add_argument("path", help="이 PC 의 파일")
    u.add_argument("--over", metavar="file", help="이 파일의 다음 판으로 올린다 — 내 OneDrive 의 파일만 된다")
    u.add_argument("--folder", default="", help="새 파일을 둘 내 OneDrive 의 폴더(보고/주간) — 없으면 맨 위")
    u.add_argument("--name", help="새 파일의 이름 — 없으면 그 파일의 이름 그대로")
    u.add_argument("--confirm", help="먼저 부른 put 이 낸 confirm — 파일의 주인이 「올려」 라고 한 뒤에만 준다")
    return p


COMMANDS = {"find": cmd_find, "get": cmd_get, "put": cmd_put}


def main(argv: list[str] | None = None) -> int:
    a = parser().parse_args(argv)
    try:
        if a.cmd == "put" and a.over and (a.folder or a.name):
            raise Refused("--over 는 그 파일의 자리와 이름을 그대로 쓴다 — --folder · --name 을 함께 주지 않는다")
        out, code = COMMANDS[a.cmd](a), EXIT_OK
    except Refused as e:
        out, code = {"ok": False, "error": str(e)}, EXIT_ARGS
    print(json.dumps(out, ensure_ascii=False))
    return code if out["ok"] or code else EXIT_UNDONE


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
