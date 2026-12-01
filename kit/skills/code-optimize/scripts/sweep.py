"""훑기 한 판 — 뿌리를 받아 고른 축의 손가락을 차례로 돌려 줄을 내고, 그 축에 심은 대조를 돌려 CONTROL 줄을 낸다.

    python -X utf8 -I sweep.py <뿌리> [--axis <축> ...] [--refs <참조 나무 뿌리>]
    python -X utf8 -I sweep.py --self-check [--axis <축> ...]

내는 것 — 표준 출력에 탭으로 가른 줄, 첫 칸이 줄의 갈래다. 축마다 ``AXIS`` 줄(축 · 줄 수)과 그 손가락의 줄, 그 뒤 고른 축의 ``CONTROL`` 줄
(``ok`` · ``FAIL`` · 축 · 대조 이름), 끝에 ``NEXT`` 한 줄. 손가락이 넘어지면 그 축은 ``ERROR`` 줄 하나다. 축을 안 고르면 다 돈다.
``--self-check`` 는 뿌리 없이 대조만 돌린다. 참조 나무 뿌리는 안 주면 뿌리를 품은 저장소다.
종료 — 0 대조가 다 ``ok`` · 1 ``FAIL`` 이나 ``ERROR`` 가 섰다(그 축의 셈은 믿지 않는다) · 2 인자가 틀렸다. 파일은 읽기만 한다.
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import argparse  # noqa: E402

import entries  # noqa: E402
import handout_names  # noqa: E402
import history  # noqa: E402
import loads  # noqa: E402
import mirrors  # noqa: E402
import same_bodies  # noqa: E402
import start_guards  # noqa: E402
import swallowed  # noqa: E402
import unreached  # noqa: E402
from sweep_base import Field  # noqa: E402

AXES = {m.__name__: m for m in (loads, handout_names, unreached, same_bodies, entries, swallowed, start_guards, history, mirrors)}
FIXTURES = Path(__file__).resolve().parent / "fixtures"
EXIT_OK, EXIT_UNTRUSTED, EXIT_ARGS = 0, 1, 2
NEXT_OK = "다음: 셈은 판정이 아니다 — 줄마다 그 자리를 열어 결함인가를 가른다"
NEXT_FAIL = "다음: FAIL · ERROR 가 선 축의 셈은 믿지 않는다 — 그 축의 표본과 손가락을 먼저 맞추고 다시 돌린다"


def parser() -> argparse.ArgumentParser:
    """명령의 인자 꼴 — 뿌리 · 고를 축 · 참조 나무 뿌리 · 대조만 돌리기."""
    ap = argparse.ArgumentParser(prog="sweep.py", description=__doc__.split("\n\n")[0])
    ap.add_argument("root", nargs="?", type=Path, help="훑을 코드 묶음의 뿌리")
    ap.add_argument("--axis", action="append", choices=sorted(AXES), help="돌릴 축(여러 번) — 안 주면 다")
    ap.add_argument("--refs", type=Path, help="닿음을 찾는 참조 나무의 뿌리 — 안 주면 뿌리를 품은 저장소")
    ap.add_argument("--self-check", action="store_true", help="뿌리 없이 축마다 심은 대조만 돌린다")
    return ap


def say(row: list[str]) -> None:
    """줄 하나를 탭으로 가른 칸으로 표준 출력에 낸다."""
    print("\t".join(str(c) for c in row))


def sweep_axis(name: str, fld: Field) -> tuple[list[list[str]], bool]:
    """축 하나를 마당에 돌린 (줄, 넘어졌나) — 넘어지면 ``ERROR`` 줄 하나와 그 까닭."""
    try:
        return AXES[name].run(fld), False
    except Exception as exc:                          # 한 축이 넘어져도 다른 축의 셈은 낸다 — 넘어진 축은 못 잰 것으로 댄다
        return [["ERROR", name, f"{type(exc).__name__}: {exc}"]], True


def controls(name: str) -> list[list[str]]:
    """축 하나의 심은 대조를 돌린 ``CONTROL`` 줄 — 표본 뿌리마다 손가락을 한 번 돌린다. 표본 뿌리가 참조 나무다."""
    out, seen = [], {}
    for c in AXES[name].CONTROLS:
        where = FIXTURES / name / c.fixture
        if c.fixture not in seen:
            seen[c.fixture] = sweep_axis(name, Field(where, refs=where)) if where.is_dir() else ([], True)
        rows, broke = seen[c.fixture]
        out.append(["CONTROL", "ok" if not broke and c.test(rows) else "FAIL", name, c.label])
    return out


def main(argv: list[str] | None = None) -> int:
    """한 판 — 고른 축의 줄, 그 축의 대조, 다음 걸음 한 줄."""
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    ap = parser()
    a = ap.parse_args(argv)
    if not a.self_check and (a.root is None or not a.root.is_dir()):
        ap.error("훑을 뿌리 폴더를 준다(대조만 돌리려면 --self-check)")
    if a.refs is not None and not (a.refs.is_dir() and a.root is not None and a.root.resolve().is_relative_to(a.refs.resolve())):
        ap.error(f"참조 나무 뿌리는 뿌리를 품은 폴더여야 한다: {a.refs}")
    axes = a.axis or list(AXES)
    broke = False
    if not a.self_check:
        fld = Field(a.root, a.refs)
        for name in axes:
            rows, fell = sweep_axis(name, fld)
            broke |= fell
            say(["AXIS", name, str(len(rows))])
            for r in rows:
                say(r)
    checks = [r for name in axes for r in controls(name)]
    for r in checks:
        say(r)
    bad = broke or any(r[1] != "ok" for r in checks)
    say(["NEXT", NEXT_FAIL if bad else NEXT_OK])
    return EXIT_UNTRUSTED if bad else EXIT_OK


if __name__ == "__main__":
    raise SystemExit(main())
