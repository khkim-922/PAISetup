"""메일함을 지금 한 판 다시 읽기(`run`)와 마지막 판 보기(`status`)의 명령을 받아 나누고 도움말을 낸다 — 한 판을 도는 차례는 `scan_round`, 마지막 판의 줄은 `scan_status` 가 들고, 쌓인 메일을 읽어 보이는 명령은
`reader` 다. 판은 일일 보고의 시계가 보고 시각에 청하거나 대화가 돌린다.

    python -X utf8 -I scan.py run [--full] [--now] [--hand <mail.py>] [--wait 초]
    python -X utf8 -I scan.py status [--json]

run — 한 판. 상자마다 머리(통 수 · 맨 위 메일)를 받아, 머리가 지난 모습과 같은 상자는 최근 메일(`RECENT_DAYS`)만, 다른 상자는 끝까지
    다시 읽고 지난 모습과 견준 바뀜(새 메일 · 읽음 · 옮김 · 지움 · 회수)을 적는다. `--full` 이면 상자마다 끝까지 읽는다. 손의 읽는 명령만
    부른다 — 메일함 · 본문 · 모델에 안 닿는다.
    앞 판이 돌면 그 판은 건너뛴다 — `--wait` 를 주면 앞 판의 잠금이 풀리기를 그 초 안에서 기다렸다 돌고, 시한이 지나면 건너뛴다
status — 마지막 판을 보인다.
    `status --json` 은 사람의 줄 대신 프로그램이 읽는 JSON 한 줄(스캔 자리 · 마지막 판)이다 — 칸은 `references/DESIGN.md`
    「status --json · run --wait」

남기는 것 — 사용자 폴더 `mailbox-scan/` 의 `state.json`(지금 모습) · `events.jsonl`(새 메일과 바뀜) · `runs.jsonl`(판마다의 값) ·
`pending.json`(이어 볼 상자). 왜 이 꼴인가는 `references/DESIGN.md` 가 든다.

종료 값 — 0 됐다(앞 판이 돌아 건너뛴 것도) · 1 멈췄다(세션 · 손 · 손의 답 꼴 · 다 못 봄 — 다음 걸음을 끝 줄이
말한다) · 2 인자가 틀렸다.
"""

from __future__ import annotations

import argparse
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))   # 곁의 모듈 — `-I` 로 돌아도 싣는다
import scan_round as R  # noqa: E402
import scan_status as U  # noqa: E402
from secretary_base import utf8_out  # noqa: E402


PROGRAM_DOORS = "프로그램이 부르는 문"   # 사람 · 모델이 아니라 다른 프로그램(정한 시각에 보고를 띄우는 시계)이 부르는 인자의 절
CLOCK_DOOR = "정한 시각에 보고를 띄우는 프로그램이 스캔에 한 판을 청하고 그 판을 읽을 때 쓴다 — 칸과 뜻은 references/DESIGN.md"


def parser() -> argparse.ArgumentParser:
    """명령줄의 꼴 — 하위 명령 · 인자 · 도움말."""
    ap = argparse.ArgumentParser(description="메일함 스캔 — 회사 메일 손으로 메일함의 지금을 사용자 폴더에 쌓는다(메일함은 안 바꾼다)")
    sub = ap.add_subparsers(dest="command", required=True)
    r = sub.add_parser("run", help="한 판 — 바뀐 상자는 끝까지, 머리가 같은 상자는 최근 메일만 다시 읽는다")
    r.add_argument("--full", action="store_true", help="상자마다 끝까지 다시 읽는다(머리가 같아도)")
    r.add_argument("--now", action="store_true", help="세션이 끊긴 뒤의 기다림을 건너뛰고 지금 돈다 — 대화에서 EP 로그인을 한 뒤")
    r.add_argument("--hand", help="회사 메일 손 mail.py 의 자리 — 없으면 MAILBOX_SCAN_HAND · SECRETARY_SKILLS · 이 스킬 곁의 company-mail")
    r.add_argument_group(PROGRAM_DOORS, CLOCK_DOOR).add_argument(
        "--wait", type=int, metavar="초", help="앞 판이 돌면 그 잠금이 풀리기를 이 초 안에서 기다렸다 돈다(시한이 지나면 건너뛴다 · 1 이상) — 일일 보고의 시계가 부른다")
    s = sub.add_parser("status", help="마지막 판")
    s.add_argument("--dry-run", action="store_true", help=argparse.SUPPRESS)   # 시계와 설치기가 붙여 부른다 — 보기는 늘 사용자 폴더만 읽는다
    s.add_argument_group(PROGRAM_DOORS, CLOCK_DOOR).add_argument(
        "--json", action="store_true", help="사람의 줄 대신 JSON 한 줄 — 스캔 자리 · 마지막 판 — 일일 보고의 시계가 부른다")
    return ap


def main(argv: list[str] | None = None) -> int:
    """명령 입구 — 받은 하위 명령을 그 손에 나눈다. 기다림 인자의 범위를 잰다 — 틀리면 종료 2."""
    utf8_out()
    args = parser().parse_args(argv)
    if getattr(args, "wait", None) is not None and args.wait < 1:
        parser().error("--wait 는 1 초 이상이다")
    return {"run": R.cmd_run, "status": U.cmd_status}[args.command](args)


if __name__ == "__main__":
    sys.exit(main())
