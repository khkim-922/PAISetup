"""보고 예약의 명령 — 시각 걸기 · 바꾸기 · 내리기, 이메일 보고 · 문서함 읽기 · Copilot 켜고 끄기, 지금 상태 보기, 로그인 빌리기와 놓기 — 를 받아 나누고 도움말을 내며, 하는 일은 `clock_setup` 과 `loan` 이 든다. 사람 없는
실행의 입구 하나다 — 어느 모듈도 이 파일을 싣지 않는다.

    python -X utf8 -I clock.py <명령> [--dir <사용자 폴더>] …        # 명령과 인자는 `--help` 가 든다
    python -X utf8 -I clock.py tick --dir <사용자 폴더> --hand <mail.py> [--after <pid> [--born <뜬 때>]]   # 작업 스케줄러와 지킴이가 부른다

`--dir` 이 없으면 사용자 폴더를 곁의 스캔(`scan.py status --json`)에 묻는다(`tick` 은 늘 받는다). 누가 부르고 프로그램이 무엇을 읽나 · 명령마다
다른 종료 값의 뜻은 `references/DESIGN-unattended.md` 「사람 없는 실행의 문」 표가 든다. 종료 값 — 0 됐다 · 1 멈췄다(끝 줄이 다음 걸음을 말한다) · 2 인자가 틀렸다."""

from __future__ import annotations

import argparse
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent / "scripts"), str(HERE)]   # 같은 스킬의 바탕(scripts/)을 먼저 · 곁의 모듈 — 안의 `clock` 은 바탕의 것이다
from secretary_base import utf8_out
import cli
import clock_setup as U
import clock_tick as K
import loan as LN
from launch_base import add_cli
from proc_life import wait_end
import scan_door as D
import unattended_const as C
from brief_const import TIMES_ALL_OUT

AT_HELP = (f"보고 시각표 — 시각 하나 이상(서울 · 빈칸이나 쉼표로 · 안 주면 {C.BRIEF_AT_DEFAULT}). 시각마다 그 시각부터 다음 시각까지(길어야 "
           f"{C.BRIEF_WAIT_MIN}분 · 그날 자정까지) 사내 세션이 서는 첫 판에 일일 보고를 한 번 띄운다. 시각마다 {C.BRIEF_ROOM_MIN}분 넘게 띄어야 걸린다. "
           f"보고 시각에 비서 쪽 사내 세션이 끊겨 있으면 그 판이 스스로 로그인해 메일함을 읽고 띄운다 — 그러면 {C.CUT_SCREENS}이 끊겨 "
           f"거기서 앱을 새로 못 띄우다가, 그 보고가 끝나면 곧 로그인을 평소 Edge 로 돌려준다(거는 줄이 말한다)")

CHOSEN_HELP = "보고 창에서 고르신 때(창 곁의 손이 준다 · 나중의 말씀이 이긴다)"


def parser() -> argparse.ArgumentParser:
    """명령줄의 꼴 — 하위 명령 · 인자 · 도움말."""
    ap = argparse.ArgumentParser(prog=C.CLOCK_ENTRY, description="정한 시각의 시계 — 일일 보고를 정한 시각마다 사람 없이 띄운다")
    sub = ap.add_subparsers(dest="command", required=True)
    t = sub.add_parser("tick", help="한 판 — 작업 스케줄러가 부른다")
    t.add_argument("--dir", required=True, help="사용자 폴더")
    t.add_argument("--hand", required=True, help="회사 메일 손 mail.py 의 자리")
    t.add_argument("--after", type=int, metavar="PID", help="이 프로세스(시계가 띄운 보고)가 끝나기를 기다린 뒤 한 판을 돈다 — 그 판이 곧 로그인을 돌려준다")
    t.add_argument("--born", type=int, help="--after 의 프로세스가 뜬 때 — 그 번호를 남이 받았으면 기다리지 않는다")
    g = sub.add_parser("register", help="시계를 작업 스케줄러에 건다")
    g.add_argument("--at", nargs="*", metavar="HH:MM", help=AT_HELP)
    g.add_argument("--hand", help="회사 메일 손 mail.py 의 자리 — 없으면 형제 스킬 company-mail 의 것")
    add_cli(g)
    how = g.add_mutually_exclusive_group()
    how.add_argument("--dry-run", action="store_true", help="걸지 않고 정의와 명령만 보인다")
    how.add_argument("--validate", action="store_true", help="작업 스케줄러가 정의를 받나만 묻는다(등록 안 함)")
    a = sub.add_parser("at", help="보고 시각표를 걸고 바꾼다 — 걸린 시계가 있으면 그 시각에 깨게 다시 건다(없는 시계를 새로 거는 것은 register)")
    a.add_argument("at", nargs="*", metavar="HH:MM", help=AT_HELP)
    add_cli(a)
    a.add_argument("--dry-run", action="store_true", help="걸지 않고 띄울 명령 · 열린 명령 · 막은 명령만 보인다")
    o = sub.add_parser("off", help="보고 예약을 내린다")
    o.add_argument("--dry-run", action="store_true")
    switches = [sub.add_parser(name, help=words) for name, words in (
        ("away", "이메일 보고를 켜고 끈다 — 켜면 사람 없이 띄운 보고를 칸마다 한 통 본인 주소(켤 때 주소록의 「나」)로 보낸다"),
        ("ecm", "문서함 읽기를 켜고 끈다 — 켜면 정한 시각의 보고가 중요한 일의 문서함 첨부를 연다(기본은 꺼짐)"),
        ("copilot", "쓰는 앱을 바꾼다 — 켜면 아침 보고 · 바로 맡길 일 · 부탁하기 · Teams 에이전트를 Copilot 으로, 끄면 Claude(회사 PC 면 회사 API)로 한다"))]
    for w in switches:
        w.add_argument("switch", choices=("on", "off"))
        w.add_argument_group(cli.DOORS_TITLE, "창 곁의 손(presses.py)이 보고 창의 누름을 넘길 때 쓴다 — 끝 줄 하나(그 창에 적을 말)와 종료 값으로 답한다"
                             ).add_argument("--chosen-at", metavar="때", help=CHOSEN_HELP)
        w.add_argument("--dry-run", action="store_true")
    x = sub.add_parser("window-times", help="보고 창에서 고르신 보고 시각을 건다 — 보고가 안 걸린 PC 면 시계까지 처음 건다(창 곁의 손이 부른다)")
    x.add_argument("times", nargs="+", metavar="HH:MM", help=f"고르신 보고 시각 전부 — 다 빼셨으면 {TIMES_ALL_OUT} 하나(보고를 내린다)")
    x.add_argument("--window-base", nargs="*", metavar="HH:MM",
                   help="고르실 때 창이 보이던 시각 — 거기서 더하고 빼신 것만 얹는다. 안 주면 지금 걸린 것으로 재고, 빈 것이면 창이 안 걸린 줄 알던 고름이다")
    x.add_argument("--chosen-at", metavar="때", help=CHOSEN_HELP)
    s = sub.add_parser("status", help="시계 작업 · 보고 예약 — 시각마다 오늘 어떻게 됐나")
    s.add_argument("--dry-run", action="store_true", help="작업 스케줄러에 묻지 않는다(사용자 폴더의 것만 보인다)")
    s.add_argument("--json", action="store_true",
                   help='코드가 읽을 한 줄 — {"building": <지금 지어지는 보고를 띄운 때 · 없으면 빈 글>, "missed": [<마지막 보고 뒤 못 지은 보고의 줄>], "hung": <보고를 걸었나>, "declined": <마다하셨나>}(형제 스킬 company-work 의 now.py · first_day.py)')
    u = sub.add_parser("unregister", help="시계 작업을 지우고 보고 예약을 내린다(쌓인 파일은 그대로)")
    u.add_argument("--dry-run", action="store_true")
    n = sub.add_parser("lend", help="보고 창의 단추가 사내 세션을 쓴다고 적는다 — 끊겼으면 오늘 돌려준 뒤일 때만 다시 로그인한다(창 곁의 손이 부른다)")
    n.add_argument("--why", required=True, choices=LN.WHYS, help="세션을 쓰는 단추의 일")
    n.add_argument("--ceiling", type=int, required=True, help="그 일이 세션을 쓰는 가장 긴 초 — 놓는다고 안 해도 그 뒤로는 안 쓴다")
    n.add_argument("--lost", action="store_true", help="그 일이 방금 세션 없음을 냈다(손에 다시 안 묻는다)")
    r = sub.add_parser("release", help="보고 창의 단추의 일이 사내 세션을 놓는다 — 빌린 로그인을 쓰는 일이 더 없으면 곧 돌려준다")
    r.add_argument("--why", required=True, choices=LN.WHYS)
    r.add_argument("--hold", action="store_true", help="사람이 그 세션의 창에서 누른다(결재 창) — 돌려주기를 그만큼 미룬다")
    r.add_argument("--futile", action="store_true", help="빌린 로그인 위에서도 세션 없음이었다 — 그 일에는 오늘 다시 안 빌려 준다")
    sub.add_parser("adopt", help="시계를 이 홈으로 건다(다른 홈을 부르면 · 없는데 보고 시각표가 있으면) — 설치 · 대화가 부른다")
    for one in (g, a, o, *switches, x, s, u, n, r, sub.choices["adopt"]):
        one.add_argument("--dir", help=D.DIR_HELP)
    return ap


def main(argv: list[str] | None = None) -> int:
    """명령 입구 — 사용자 폴더를 정하고(`--dir` · 없으면 스캔에 묻는다) 받은 하위 명령을 그 손에 나눈다. 못 정하면 그 말과 1."""
    utf8_out()
    args = parser().parse_args(argv)
    if args.command == "tick":
        wait_end(args.after, args.born, C.BRIEF_LOCK_STALE_S)   # 띄운 보고의 지킴이 — 시계의 주기를 안 기다리고 그 끝에 판을 돈다(--after 가 없으면 곧)
        return K.tick(pathlib.Path(args.dir), pathlib.Path(args.hand))
    home = D.home_of(args.dir)
    if home is None:
        print(f"[시계 — {D.NO_HOME}]")
        return U.EXIT_STOPPED
    return {"register": U.cmd_register, "at": U.cmd_at, "off": U.cmd_off, "away": U.cmd_away, "ecm": U.cmd_ecm, "copilot": U.cmd_copilot, "window-times": U.cmd_window_times,
            "status": U.cmd_status, "unregister": U.cmd_unregister, "adopt": U.cmd_adopt,
            "lend": LN.cmd_lend, "release": LN.cmd_release}[args.command](args, home)


if __name__ == "__main__":
    sys.exit(main())
