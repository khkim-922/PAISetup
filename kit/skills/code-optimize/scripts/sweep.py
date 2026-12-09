"""훑기 한 판 — 뿌리를 받아 고른 축마다 언어별로 누가 재나를 대고 그 셈의 줄을 내고, 그 축에 심은 대조를 돌려 CONTROL 줄을 낸다.

    python -X utf8 -I sweep.py <뿌리> [--axis <축> ...] [--refs <참조 나무 뿌리>] [--allow <허용 목록 파일> ...] [--specimens]
    python -X utf8 -I sweep.py --self-check [--axis <축> ...]

내는 것 — 표준 출력에 탭으로 가른 줄, 첫 칸이 줄의 갈래다. 먼저 ``LEGEND`` 한 줄(``CELL`` 의 「누가」 낱말마다의 뜻)과, 이 판에 선
갈래마다 ``COLS`` 줄(축 · 갈래 · 뜻과 칸 — 축에 안 매인 갈래는 축이 ``-``). 그 뒤 축마다 ``AXIS`` 줄 · ``CELL`` 줄 · 그 축의 줄, 이 PC 에
없어 칸을 못 잰 표준 도구마다 ``INSTALL`` 한 줄, 고른 축의 ``CONTROL`` 줄, 끝에 ``NEXT`` 한 줄. 축의 이름 · 글자는 ``--help`` 가 댄다.
축을 안 고르면 다 돈다. ``--self-check`` 는 뿌리 없이 대조만 돌린다. 참조 나무 뿌리는 안 주면 뿌리를 품은 저장소다.
종료 — 0 돈 대조가 다 ``ok``(도구가 없어 못 돈 대조 · 못 잰 칸은 줄로 말한다) · 1 ``FAIL`` 이나 ``ERROR`` 가 섰다(그 축의 셈은 믿지 않는다) ·
2 인자가 틀렸다. 저장소 파일은 읽기만 한다 — 표준 도구는 임시 자리에 옮긴 사본에서 돈다.
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import argparse  # noqa: E402
from types import ModuleType  # noqa: E402

import axis_run  # noqa: E402
import controls_run  # noqa: E402
import entries  # noqa: E402
import handout_names  # noqa: E402
import history  # noqa: E402
import loads  # noqa: E402
import mirrors  # noqa: E402
import same_bodies  # noqa: E402
import start_guards  # noqa: E402
import top_flow  # noqa: E402
from rules import AXES  # noqa: E402
from sweep_base import Field  # noqa: E402

# 축마다 붙는 우리 더하기 손가락 — 표준이 없는 자리의 몫이다(까닭은 스킬 글 「기계 훑기 — 축마다 누가 재나」)
ADDS: dict[str, tuple[ModuleType, ...]] = {
    "copies": (same_bodies,), "top_flow": (top_flow,), "cycles": (loads,), "handout": (handout_names,), "entries": (entries,),
    "start_guards": (start_guards,), "history": (history,), "mirrors": (mirrors,),
}
EXIT_OK, EXIT_UNTRUSTED, EXIT_ARGS = 0, 1, 2
UNDESCRIBED = "칸 설명이 없다 — 그 줄을 낸 손가락의 COLS 에 더한다"
COLS = {   # 이 입구가 내는 줄의 갈래 → 뜻과 칸 — 축의 손 · 손가락의 갈래는 저마다의 COLS 가 든다
    "AXIS": "축 · 이름 · 읽는 자(references/axes.md)의 축 글자 · 줄 수 — 못 잰 칸이 있으면 그 수를 붙이고 다 못 쟀으면 「못 잼」",
    "CONTROL": "판정(ok · FAIL · 못잼) · 축 · 대조 이름 — + 는 걸려야 할 자리, - 는 안 걸려야 할 자리",
}
NEXT_OK = "다음: 셈은 판정이 아니다 — 줄마다 그 자리를 열어 결함인가를 가른다"
NEXT_UNREAD = ("「못 잼」 칸 · 대조 · SKIP 파일은 0 이 아니다 — INSTALL 줄의 도구는 사람에게 깔지 물어 깐 뒤 다시 돌리고(스스로 깔지 않는다), "
               "표준이 없는 칸 · SKIP 파일은 읽는 레인이 손으로 읽는다")
NEXT_FAIL = "다음: FAIL · ERROR 가 선 축의 셈은 믿지 않는다 — 그 축의 표본과 손가락 · 도구 부름을 먼저 맞추고 다시 돈다"


def args(argv: list[str] | None) -> argparse.Namespace:
    """읽고 검사한 인자 — 뿌리 · 고를 축 · 참조 나무 뿌리 · 허용 목록 · 대조만 돌리기. 틀리면 종료 2 로 끝난다."""
    ap = argparse.ArgumentParser(prog="sweep.py", description=__doc__.split("\n\n")[0], formatter_class=argparse.RawDescriptionHelpFormatter,
                                 epilog="축 — 이름 · 뜻 · 읽는 자(references/axes.md)의 축 글자:\n" + "\n".join(
                                     f"  {name:<13} {ax.title} — 자 {ax.ruler}" for name, ax in AXES.items()))
    ap.add_argument("root", nargs="?", type=Path, help="훑을 코드 묶음의 뿌리")
    ap.add_argument("--axis", action="append", choices=list(AXES), help="돌릴 축(여러 번) — 안 주면 다")
    ap.add_argument("--refs", type=Path, help="닿음 · 문을 읽는 참조 나무의 뿌리 — 안 주면 뿌리를 품은 저장소")
    ap.add_argument("--allow", action="append", type=Path, default=[],
                    help="표준 도구의 허용 목록 파일(vulture 꼴 — 쓰인 이름을 든 파이썬 파일, 여러 번) — 헛줄을 그 도구의 법으로 걷는다")
    ap.add_argument("--specimens", action="store_true",
                    help="심은 표본 폴더(fixtures · *_fixtures)도 훑는다 — 도구가 제 표본을 읽는 날. 안 주면 뺀다(날짜 이름의 기록 폴더는 늘 뺀다)")
    ap.add_argument("--self-check", action="store_true", help="뿌리 없이 축마다 심은 대조만 돌린다")
    a = ap.parse_args(argv)
    if not a.self_check and (a.root is None or not a.root.is_dir()):
        ap.error("훑을 뿌리 폴더를 준다(대조만 돌리려면 --self-check)")
    if a.refs is not None and not (a.refs.is_dir() and a.root is not None and a.root.resolve().is_relative_to(a.refs.resolve())):
        ap.error(f"참조 나무 뿌리는 뿌리를 품은 폴더여야 한다: {a.refs}")
    missing = [str(p) for p in a.allow if not p.is_file()]
    if missing:
        ap.error(f"허용 목록 파일이 없다: {', '.join(missing)}")
    return a


def say(row: list[str]) -> None:
    """줄 하나를 탭으로 가른 칸으로 표준 출력에 낸다."""
    print("\t".join(str(c) for c in row))


def axis_lines(name: str, fld: Field) -> tuple[list[list[str]], bool]:
    """축 하나의 ``AXIS`` 머리 줄 · 칸 · 줄과, 넘어졌나."""
    cells, rows, broke = axis_run.run(name, fld, ADDS.get(name, ()))
    ax = AXES[name]
    return [["AXIS", name, ax.title, f"자 {ax.ruler}", axis_run.tally(cells, rows, ADDS.get(name, ()))], *cells, *rows], broke


def cols_rows(lines: list[list[str]]) -> list[list[str]]:
    """낸 줄에 선 갈래마다 뜻과 칸 한 줄 — ``COLS`` 축 · 갈래 · 뜻과 칸, 처음 선 차례로. 손가락의 갈래는 그 축의 손가락 ``COLS`` 에서,
    나머지는 이 입구와 축의 손(``axis_run.COLS``)에서 받는다 — 축에 안 매인 갈래의 축 칸은 ``-``. 어디에도 없는 갈래는 「칸 설명이
    없다」로 댄다 — 말없이 빼면 읽는 쪽이 뜻 모를 줄을 받는다. 다음 걸음 줄(``NEXT``)은 제 말로 서서 안 댄다."""
    base, out, seen, axis = {**COLS, **axis_run.COLS}, [], set(), "-"
    for r in lines:
        axis = r[1] if r[0] == "AXIS" else axis
        own = next((mod.COLS[r[0]] for mod in ADDS.get(axis, ()) if r[0] in getattr(mod, "COLS", {})), None)
        key = (axis, r[0]) if own or r[0] not in base else ("-", r[0])
        if key not in seen and r[0] != "NEXT":
            seen.add(key)
            out.append(["COLS", key[0], r[0], own or base.get(r[0], UNDESCRIBED)])
    return out


def next_line(lines: list[list[str]]) -> tuple[list[str], bool]:
    """낸 줄에서 고른 다음 걸음 한 줄과, 셈을 안 믿어야 하나 — ``FAIL`` · ``ERROR`` 면 안 믿고, 「못 잼」 · 읽지 못한 파일이 섰으면 덧붙인다."""
    bad = any(r[0] == axis_run.ERROR_ROW or (r[0] == "CONTROL" and r[1] == "FAIL") for r in lines)
    unread = any((r[0] == "CELL" and r[axis_run.WHO] == axis_run.NOT_MEASURED) or (r[0] == "CONTROL" and r[1] == "못잼") or r[0] == axis_run.SKIP_ROW for r in lines)
    return ["NEXT", NEXT_FAIL if bad else NEXT_OK + (" · " + NEXT_UNREAD if unread else "")], bad


def main(argv: list[str] | None = None) -> int:
    """한 판 — 고른 축의 칸과 줄, 그 축의 대조, 다음 걸음 한 줄."""
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    a = args(argv)
    axes = a.axis or list(AXES)
    lines: list[list[str]] = []
    broke = False
    if not a.self_check:
        fld = Field(a.root, a.refs, tuple(a.allow), a.specimens)
        for name in axes:
            got, fell = axis_lines(name, fld)
            lines, broke = lines + got, broke or fell
    lines += axis_run.install_rows(lines)
    lines += [r for name in axes for r in controls_run.run(name, ADDS.get(name, ()))]
    tail, bad = next_line(lines)
    for r in [axis_run.legend_row(), *cols_rows(lines), *lines, tail]:
        say(r)
    return EXIT_UNTRUSTED if bad or broke else EXIT_OK


if __name__ == "__main__":
    raise SystemExit(main())
