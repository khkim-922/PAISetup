"""정한 시각의 시계 — 일일 보고를 정한 시각마다 사람 없이 띄우고, 보고 창에서 고르신 것 · 누르신 「일정에 넣기」를 받는 작업과 그 시각표를
걸고 · 보이고 · 내린다. 사람 없는 실행의 입구 하나다 — 어느 모듈도 이 파일을 싣지 않는다.

    python -X utf8 -I clock.py tick --dir <사용자 폴더> --hand <mail.py> [--after <pid> [--born <뜬 때>]]
    python -X utf8 -I clock.py register [--at [HH:MM …]] [--hand <mail.py>] [--claude <claude> | --copilot <copilot>] [--dry-run | --validate] [--dir …]
    python -X utf8 -I clock.py at [HH:MM …] [--claude <claude> | --copilot <copilot>] [--dry-run] [--dir …]
    python -X utf8 -I clock.py off [--dry-run] [--dir …]
    python -X utf8 -I clock.py away on|off [--chosen-at <고른 때>] [--dry-run] [--dir …]
    python -X utf8 -I clock.py ecm on|off [--chosen-at <고른 때>] [--dry-run] [--dir …]
    python -X utf8 -I clock.py copilot on|off [--chosen-at <고른 때>] [--dry-run] [--dir …]
    python -X utf8 -I clock.py window-times HH:MM [HH:MM …] [--window-base [HH:MM …]] --chosen-at <고른 때> [--dir …]
    python -X utf8 -I clock.py status [--dry-run] [--dir …]
    python -X utf8 -I clock.py unregister [--dry-run] [--dir …]
    python -X utf8 -I clock.py adopt [--dir …]
    python -X utf8 -I clock.py lend --why put|appr|run --ceiling <초> [--lost] [--dir …]
    python -X utf8 -I clock.py release --why put|appr|run [--hold] [--futile] [--dir …]

tick — 작업 스케줄러가 보고 시각마다와 로그온할 때 부르는 한 판. 보고 시각의 칸이면 사내 세션을 보고 · 부를 판이면 스스로 로그인하고 ·
    메일함 스캔에 「지금 한 판」을 청한 뒤 그 판이 산 세션에서 읽었으면 일일 보고를 띄운다. 보고 창의 고름 · 누름은 판마다 받는다. `--after` 는 그 보고를 띄운
    판이 떼어 띄운 지킴이다 — 그 보고가 끝나기를 기다렸다가 한 판을 돌아, 스스로 한 로그인을 곧 돌려준다.
register · status · unregister — 작업 스케줄러의 시계 작업 하나(`clock_task.TASK_NAME`)를 걸고 · 보이고 · 지운다. 깨우는 때는 보고
    시각표의 시각마다와 로그온할 때이고, 시각을 걸고 바꾸면(at · 보고 창) 걸린 시계도 따라 고친다. 쌓인 파일은 안 건드린다.
at · off — 보고 시각표(시각 하나 이상 · 서울)와 바탕으로 삼을 명령줄(claude · copilot)의 자리를 걸고 · 내린다 — 띄울 앱은 띄울 때마다 다시 고른다. 시각은 전부를 준다. 보고 시각을 거는 것이 곧 그 시각의 스스로
    로그인이다(그날 첫 시각에 한 번 · 뒤 시각은 세션이 끊겨 있을 때 · 시각 사이에는 안 한다).
away — 이메일 보고 — 켠 PC 에서만 시계 판의 코드가 사람 없이 띄운 보고를 칸마다 한 통 본인 주소로 보낸다.
ecm — 문서함 읽기 — 켜면 아침에 저절로 띄우는 보고가 중요한 일의 문서함 첨부를 열고, 꺼져 있으면 문서함 손을 아예 안 연다. 칸이
    없으면 끔이다. 대화로 부른 보고는 이 값과 상관없이 연다.
copilot — 쓰는 앱 — 켜면 아침 보고 · 바로 맡길 일 · 부탁하기를 Copilot 으로, 끄면 Claude 로 한다. 고르지 않았으면 `app_choice` 가 가른다.
    보고가 안 걸렸어도 바뀐다.
window-times — 보고 창에서 고르신 시각(창 곁의 손이 준다) — 시계 판이 창에서 받을 때와 같은 자로 재고 건다.
adopt — 시계를 이 홈으로 옮겨 받는다 — 걸린 시계가 다른 홈의 입구 · 손을 부르면 이 홈의 것으로 다시 걸며, 시계가
    없으면 보고 시각표가 있는 PC 에만 건다. 메일함 스캔의 작업에는 기대지 않는다(설치는 업데이트 때 한 홈에서 부른다). 여러 번 불러도 같다.

lend · release — 보고 창의 단추(「일정에 넣기」 · 「결재 창 열기」)가 사내 세션을 쓰기 앞뒤에 창 곁의 손이 부른다 — 오늘 돌려준 로그인을 잠깐
    다시 빌리고, 다 쓰면 곧 돌려준다(`loan.py`).
`--dir` 이 없으면 사용자 폴더를 곁의 스캔(`scan.py status --json`)에 묻는다(`tick` 은 늘 받는다). 누가 부르고 프로그램이 무엇을 읽나 · 명령마다
다른 종료 값의 뜻은 `references/DESIGN.md` 「사람 없는 실행의 문」 표가 든다. 종료 값 — 0 됐다 · 1 멈췄다(끝 줄이 다음 걸음을 말한다) · 2 인자가 틀렸다.
"""

from __future__ import annotations

import argparse
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent / "scripts"), str(HERE)]   # 같은 스킬의 바탕(scripts/)을 먼저 · 곁의 모듈 — 안의 `clock` 은 바탕의 것이다
from secretary_base import utf8_out  # noqa: E402
import cli  # noqa: E402
import clock_setup as U  # noqa: E402
import clock_tick as K  # noqa: E402
import loan as LN  # noqa: E402
from launch_base import wait_end  # noqa: E402
import scan_door as D  # noqa: E402
import unattended_const as C  # noqa: E402

AT_HELP = (f"보고 시각표 — 시각 하나 이상(서울 · 빈칸이나 쉼표로 · 안 주면 {C.BRIEF_AT_DEFAULT}). 시각마다 그 시각부터 다음 시각까지(길어야 "
           f"{C.BRIEF_WAIT_MIN}분 · 그날 자정까지) 사내 세션이 서는 첫 판에 일일 보고를 한 번 띄운다. 시각마다 {C.BRIEF_ROOM_MIN}분 넘게 띄어야 걸린다. "
           f"보고 시각에 비서 쪽 사내 세션이 끊겨 있으면 그 판이 스스로 로그인해 메일함을 읽고 띄운다 — 그러면 {C.CUT_SCREENS}이 끊겨 "
           f"거기서 앱을 새로 못 띄우다가, 그 보고가 끝나면 곧 로그인을 평소 Edge 로 돌려준다(거는 줄이 말한다)")
CLI_HELP = ("띄울 {kind} 의 자리 — 둘 다 없으면 쓰시는 앱, 걸어 둔 것, PATH 의 claude, copilot 차례로 찾는다. 어느 앱으로 할지는 "
            "clock.py copilot on|off 가 바꾼다")
CHOSEN_HELP = "보고 창에서 고르신 때(창 곁의 손이 준다 · 나중의 말씀이 이긴다)"


def add_cli(p: argparse.ArgumentParser) -> None:
    """띄울 명령줄의 자리 — `--claude` · `--copilot` 가운데 하나."""
    which = p.add_mutually_exclusive_group()
    for kind in C.CLI_NAMES:
        which.add_argument(f"--{kind}", help=CLI_HELP.format(kind=kind))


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
    a = sub.add_parser("at", help="보고 시각표를 걸고 바꾼다(작업 스케줄러는 안 건드린다)")
    a.add_argument("at", nargs="*", metavar="HH:MM", help=AT_HELP)
    add_cli(a)
    a.add_argument("--dry-run", action="store_true", help="걸지 않고 띄울 명령 · 열린 명령 · 막은 명령만 보인다")
    o = sub.add_parser("off", help="보고 예약을 내린다")
    o.add_argument("--dry-run", action="store_true")
    switches = [sub.add_parser(name, help=words) for name, words in (
        ("away", "이메일 보고를 켜고 끈다 — 켜면 사람 없이 띄운 보고를 칸마다 한 통 본인 주소(켤 때 주소록의 「나」)로 보낸다"),
        ("ecm", "문서함 읽기를 켜고 끈다 — 켜면 아침 보고가 중요한 일의 문서함 첨부를 연다(기본은 꺼짐)"),
        ("copilot", "쓰는 앱을 바꾼다 — 켜면 아침 보고 · 바로 맡길 일 · 부탁하기를 Copilot 으로, 끄면 Claude 로 한다"))]
    for w in switches:
        w.add_argument("switch", choices=("on", "off"))
        w.add_argument_group(cli.DOORS_TITLE, "창 곁의 손(presses.py)이 보고 창의 누름을 넘길 때 쓴다 — 끝 줄 하나(그 창에 적을 말)와 종료 값으로 답한다"
                             ).add_argument("--chosen-at", metavar="때", help=CHOSEN_HELP)
        w.add_argument("--dry-run", action="store_true")
    x = sub.add_parser("window-times", help="보고 창에서 고르신 보고 시각을 건다 — 창 곁의 손이 부른다")
    x.add_argument("times", nargs="+", metavar="HH:MM", help="고르신 보고 시각 전부")
    x.add_argument("--window-base", nargs="*", metavar="HH:MM", help="고르실 때 창이 보이던 시각(없으면 지금 걸린 것)")
    x.add_argument("--chosen-at", metavar="때", help=CHOSEN_HELP)
    s = sub.add_parser("status", help="시계 작업 · 보고 예약 — 시각마다 오늘 어떻게 됐나")
    s.add_argument("--dry-run", action="store_true", help="작업 스케줄러에 묻지 않는다(사용자 폴더의 것만 보인다)")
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
