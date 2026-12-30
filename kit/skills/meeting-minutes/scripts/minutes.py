"""회의록을 짓는 명령 — 회의 방 하나에서 전사와 채팅과 자료를 모아 짓는 모델이 읽을 판으로 만들고, 지은 회의록의 줄마다 가리킨 말의 때와 사람을 붙여 메일 본문을 낸다. 여기는 그 차례와 할 말만 들고, 저마다의 일은 곁의 `minutes_*` 가 하나씩 든다(지도는 곁의 `README.md`). 아무에게도 안 보낸다.

    minutes.py build <방 열쇠> [--call <통화> …]
    minutes.py check <폴더>
    minutes.py render <폴더> [--open]

종료 값 — 0 · 1 못 했다(점검에 떨어졌다 · 전사를 못 받았다) · 2 인자나 파일 · 3 사내 세션이 없다.

파이썬에서는 이 폴더를 `sys.path` 에 넣고 `gather(방, 통화들)` · `check(폴더)` · `render(폴더)` 를 바로 부른다 — 못 하면 `cli.Stop`(까닭 `line` · 종료 값 `code`)이다.
"""

from __future__ import annotations

import argparse
import json
import pathlib
import sys
from collections.abc import Sequence
from dataclasses import dataclass

HERE = pathlib.Path(__file__).resolve().parent
SKILLS = HERE.parents[1]
if str(HERE) not in sys.path:                    # -I 로 돌면 제 폴더가 찾는 자리에 없다
    sys.path.insert(0, str(HERE))
sys.path += [str(SKILLS / x) for x in ("daily-brief/scripts", "daily-brief/unattended", "meeting-brief/scripts", "company-teams/scripts")]   # 이 차례다 — 앞의 두 폴더에 같은 이름의 파일이 있고 `scripts` 의 것을 싣는다
import minutes_page as P
import minutes_sheet as ST
import store as S
from cli import Stop, say
from meeting_shelf import MINUTES_PAGE as PAGE
from meeting_shelf import MINUTES_TEXT as TEXT
from meeting_sources import NO_SESSION
from minutes_board import BOARD, MINUTES, Board, Line, load, save

ROWS = ("decisions", "tasks", "open", "gaps")   # 말의 번호(`line`)를 다는 칸
SEND_TO = "to.txt"
MADE = (PAGE, TEXT, SEND_TO)                     # 점검을 지난 회의록만 내는 것 — 다시 재면 걷는다
NOW = "--now"                                    # 떼어 띄운 일꾼 — `waited` 가 붙인다


@dataclass(frozen=True)
class Mail:
    """보낼 것 — 메일 제목 · 본문 HTML 의 자리 · 받는 주소가 줄마다 선 파일의 자리 · 그 주소들 · 주소를 몰라 못 받는 분들의 이름."""
    subject: str
    html: pathlib.Path
    to_file: pathlib.Path
    to: list[str]
    unreached: list[str]


# ── 짓기에 넣을 판 ────────────────────────────────────────────────────────────

@dataclass(frozen=True)
class Made:
    """지은 판 — 그 폴더 · 회의({title, start, end, organizer, people [{name, email, title}]})와 말의 줄 · 자료의 수 · 못 본 것의 말들."""
    folder: pathlib.Path
    board: Board
    sources: int
    lost: list[str]


def gather(room: str, calls: Sequence[str] = ()) -> Made:
    """그 방의 회의를 회사에서 모아 판으로 짓는다 — `calls` 는 통화 번호들이고, 없으면 마지막 회의다."""
    import minutes_meeting as M                  # 회사와 Teams 를 싣는 조각이라 드는 판에만 싣는다
    from teams_shelf import shelf
    cache = shelf.read()
    if not (here := cache.rooms.get(room)) or not here.topic:
        raise Stop("이 PC 의 Teams 에 그 회의방의 이름이 아직 없다 — Teams 에서 그 방을 한 번 연 뒤 다시 한다")
    held = M.calls_of(cache, room, list(calls))
    lines = M.said_in(cache, held)
    if not lines:
        raise Stop("전사에 말이 하나도 없다 — 회의록을 지을 것이 없다")
    meeting, unseen = M.meeting_of(here, held)
    sources, lost = M.sources_of(meeting)
    return Made(folder := M.shelf(meeting), build(folder, M.record(meeting), lines, sources), len(sources), [*unseen, *lost])


def build(folder: pathlib.Path, meeting: dict, lines: list[Line], sources: list[dict]) -> Board:
    """회의와 말의 줄, 모델이 읽을 글을 `folder` 에 적는다 — `sources` 는 [{name, text}] 다."""
    board = Board(meeting, lines)
    save(folder, board)
    for name, text in ST.sheets(board, sources).items():
        S.replace(folder / name, text.encode("utf-8"))
    return board


# ── 재기 · 메일 본문 ──────────────────────────────────────────────────────────

def opened(folder: pathlib.Path) -> Board:
    """그 폴더의 판 — 없으면 멈춘다."""
    try:
        return load(folder)
    except (OSError, ValueError, TypeError, KeyError) as exc:
        raise Stop(f"판을 못 읽었다 — {(folder / BOARD).as_posix()}({type(exc).__name__}). `build` 부터 부른다", 2) from exc


def check(folder: pathlib.Path) -> list[str]:
    """회의록에서 어긋난 데마다 한 줄 — 빈 목록이면 지났다. 줄마다 가리킨 말이 정말 있나, 안 읽고 지난 조각이 없나만 본다. 앞서 낸 메일 본문은 걷는다: 고치기 전의 본문이 나가면 안 된다."""
    for old in MADE:
        (folder / old).unlink(missing_ok=True)
    board = opened(folder)
    try:
        minutes = placed(folder, board)
        P.page(board.meeting, minutes)
        told, empty = {x["line"] for kind in ROWS for x in minutes[kind]}, {x["part"] for x in minutes["empty"]}
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as exc:
        return [f"`{MINUTES}` 를 못 읽었다 — {type(exc).__name__}: {exc}"]
    return [f"말-{n:02d}.md 에서 나온 줄이 없다 — 다시 읽고, 정말 적을 것이 없으면 `empty` 에 까닭을 적는다" for n, numbers in enumerate(board.parts, 1) if n not in empty and not told & set(numbers)]


def placed(folder: pathlib.Path, board: Board) -> dict:
    """모델이 쓴 회의록 — 줄마다 가리킨 말의 때와 말한 분을 채웠다."""
    minutes = json.loads((folder / MINUTES).read_text(encoding="utf-8-sig"))
    return {**minutes, **{kind: [{**x, "at": board.line(x["line"]).at, "who": board.line(x["line"]).who} for x in minutes[kind]] for kind in ROWS}}


def plain(folder: pathlib.Path) -> str:
    """점검을 지난 회의록의 글 — 메일로 안 보낼 회의록은 이것까지면 된다. 어긋나면 멈춘다."""
    if wrong := check(folder):
        raise Stop("\n".join(failed(wrong)))
    board = opened(folder)
    said = P.text(board.meeting, placed(folder, board))
    S.replace(folder / TEXT, said.encode("utf-8"))
    return said


def render(folder: pathlib.Path) -> Mail:
    """점검을 지난 회의록의 메일 본문과 받는 사람, 다음 회의의 한 장(스킬 meeting-brief)이 읽을 글을 적는다 — 하나라도 어긋나면 안 적고 멈춘다."""
    plain(folder)
    board, html, to_file = opened(folder), folder / PAGE, folder / SEND_TO
    meeting, minutes = board.meeting, placed(folder, board)
    to = list(dict.fromkeys(p["email"] for p in meeting["people"] if p["email"]))
    if not to:
        raise Stop("모이는 분의 메일 주소를 하나도 모른다")
    for path, said in ((html, P.page(meeting, minutes)), (to_file, "\n".join(to) + "\n")):
        S.replace(path, said.encode("utf-8"))
    return Mail(P.subject(meeting), html, to_file, to, [p["name"] for p in meeting["people"] if not p["email"]])


def failed(wrong: list[str]) -> list[str]:
    """떨어진 까닭의 말."""
    return [f"점검에 떨어졌다 — {len(wrong)}곳", *(f"- {x}" for x in wrong)]


# ── 명령 ────────────────────────────────────────────────────────────────────

def run_build(args) -> int:
    """`build` — 판의 자리와 못 본 것을 말한다."""
    made = gather(args.room, args.call)
    here, lines = made.folder.as_posix(), made.board.lines
    say([f"판을 지었다 — {made.board.meeting['title']} {made.board.meeting['start']} · 말 {len(lines)}줄(채팅 {sum(x.chat for x in lines)}줄) · 조각 {len(made.board.parts)}개 · 자료 {made.sources}건",
         *(f"못 본 것: {x}" for x in made.lost), f"다음: {here}/{ST.INDEX}"])
    return 0


def run_check(args) -> int:
    """`check` — 어긋난 데를 말한다."""
    wrong = check(pathlib.Path(args.folder))
    say(failed(wrong) if wrong else ["점검을 지났다"])
    return 1 if wrong else 0


def run_render(args) -> int:
    """`render` — 메일 본문의 자리와 받는 사람을 말한다."""
    mail = render(pathlib.Path(args.folder))
    lines = [f"메일 본문: {mail.html.as_posix()}", f"제목: {mail.subject}", f"받는 분 {len(mail.to)}명: {mail.to_file.as_posix()}"]
    lines += [f"주소를 몰라 못 받는 분: {' · '.join(mail.unreached)}"] if mail.unreached else []
    if args.open:
        from show_page import show               # 로그인 Edge 를 만지는 조각이라 띄울 때만 싣는다
        lines.append(show(mail.html))
    say(lines)
    return 0


def parser() -> argparse.ArgumentParser:
    """인자 표."""
    ap = argparse.ArgumentParser(prog="minutes.py", description="회의 전사로 회의록을 짓고 잰다 — 보내지 않는다", allow_abbrev=False)
    sub = ap.add_subparsers(dest="verb", required=True)
    b = sub.add_parser("build", help="짓는 모델이 읽을 판을 만든다", allow_abbrev=False)
    b.add_argument("room", metavar="방 열쇠", help="회의 방의 열쇠 — company-teams 의 `rooms --topic <회의 이름>` 이 낸 room")
    b.add_argument("--call", action="append", default=[], metavar="통화", help="마지막 회의가 아니면 그 통화 — company-teams 의 `calls <방>` 이 낸 call. 여럿이면 거듭 준다")
    b.add_argument(NOW, action="store_true", help=argparse.SUPPRESS)
    c = sub.add_parser("check", help="가리킨 말이 있나 · 빠뜨린 조각이 없나 본다", allow_abbrev=False)
    c.add_argument("folder", metavar="폴더", help="build 가 지은 폴더")
    r = sub.add_parser("render", help="점검을 지난 회의록을 메일 본문으로 낸다 — 떨어지면 안 낸다", allow_abbrev=False)
    r.add_argument("folder", metavar="폴더", help="build 가 지은 폴더")
    r.add_argument("--open", action="store_true", help="다 되면 화면에 띄운다")
    b.set_defaults(run=run_build)
    c.set_defaults(run=run_check)
    r.set_defaults(run=run_render)
    return ap


def run(args, given: list[str]) -> int:
    """명령 하나 — `build` 는 회사에 닿아 떼어 띄워 기다린다. 오래 걸리면 「아직 챙기는 중이다」로 돌아오고, 같은 명령을 다시 부르면 답이 온다."""
    if args.verb != "build":
        return args.run(args)
    from secretary_base import home
    from waited import held, waited
    lock = home() / "meetings" / "minutes.lock"
    if not args.now:
        return waited(lock, pathlib.Path(__file__).resolve(), given)
    with held(lock):
        return args.run(args)


def main(argv: list[str] | None = None) -> int:
    """명령 입구."""
    sys.stdout.reconfigure(encoding="utf-8")
    given = sys.argv[1:] if argv is None else argv
    try:
        return run(parser().parse_args(given), [x for x in given if x != NOW])
    except Stop as stop:
        say([stop.line, *(["다음: 사내 로그인이 끊겼다 — 스킬 ep-login 으로 로그인을 살린 뒤 같은 명령을 다시 부른다"] if stop.code == NO_SESSION else [])])
        return stop.code


if __name__ == "__main__":
    raise SystemExit(main())
