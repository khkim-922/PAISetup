"""축 하나에 심은 대조를 그 표본의 임시 사본에 돌린 ``CONTROL`` 줄 — 판정은 ``ok`` · ``FAIL`` · ``못잼``.

표본 뿌리마다 축을 한 번 돌리고(표본 뿌리가 참조 나무다), 그 줄에 대조를 댄다. 표본은 임시 자리로 옮기며 꼬리 ``.plant`` 를 뗀다 — 저장소의
문에 걸릴 꼴(안 쓴 import 따위)을 그 꼬리로 둔다. 저장소 파일은 읽기만 한다.
"""
from __future__ import annotations

import shutil
import tempfile
from pathlib import Path
from types import ModuleType

import axis_run
import gates
from control import Control
from sweep_base import Field

FIXTURES = Path(__file__).resolve().parent / "fixtures"
PLANT = ".plant"


def controls_of(name: str, adds: tuple[ModuleType, ...]) -> list[Control]:
    """축 하나에 심은 대조 — 문 읽기 · 표준 도구 부름 · 그 축의 더하기 손가락이 저마다 낸 것."""
    found = [c for mod in (gates, *axis_run.TOOLS.values()) for c in mod.CONTROLS.get(name, [])]
    return found + [c for mod in adds for c in mod.CONTROLS]


def planted(fixture: Path, into: Path) -> Path:
    """표본 뿌리를 임시 자리에 옮긴 사본 — ``PLANT`` 꼬리를 뗀다."""
    for src in fixture.rglob("*"):
        if src.is_file():
            dest = into / src.relative_to(fixture)
            dest = dest.with_name(dest.name.removesuffix(PLANT))
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(src, dest)
    return into


def fixture_rows(name: str, fixture: str, adds: tuple[ModuleType, ...]) -> tuple[list[list[str]], bool]:
    """표본 뿌리 하나에 축을 돌린 (칸과 줄, 넘어졌나) — 표본 뿌리가 없으면 넘어진 것이다."""
    where = FIXTURES / fixture
    if not where.is_dir():
        return [], True
    with tempfile.TemporaryDirectory(prefix="sweep-fixture-") as tmp:
        copy = planted(where, Path(tmp))
        cells, rows, broke = axis_run.run(name, Field(copy, refs=copy), adds)
    return cells + rows, broke


def verdict(c: Control, rows: list[list[str]], broke: bool) -> str:
    """대조 하나의 판정 — 도구 · 손가락이 넘어졌으면 ``FAIL``, 기대는 도구가 이 PC 에 없으면 ``못잼``, 아니면 대조의 답."""
    if broke:
        return "FAIL"
    if c.needs and any(r[0] == "CELL" and r[axis_run.WHO] == axis_run.NOT_MEASURED and c.needs in r[axis_run.WHAT] for r in rows):
        return "못잼"
    return "ok" if c.test(rows) else "FAIL"


def run(name: str, adds: tuple[ModuleType, ...]) -> list[list[str]]:
    """축 하나의 ``CONTROL`` 줄 — 대조 차례대로, 표본 뿌리마다 축은 한 번만 돈다."""
    seen: dict[str, tuple[list[list[str]], bool]] = {}
    out = []
    for c in controls_of(name, adds):
        if c.fixture not in seen:
            seen[c.fixture] = fixture_rows(name, c.fixture, adds)
        rows, broke = seen[c.fixture]
        out.append(["CONTROL", verdict(c, rows, broke), name, c.label])
    return out
