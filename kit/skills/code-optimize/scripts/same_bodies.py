"""단위를 건너 같은 이름으로 선 같은 몸을 센다 — 복사 탐지기(jscpd)의 문턱 아래 짧은 몸이 몫이다.

줄 — 갈래마다의 뜻과 칸은 ``COLS`` 가 든다(훑기가 ``COLS`` 줄로 찍는다).
jscpd 가 복사 구간으로 이미 낸 줄에 다 든 묶음은 안 낸다 — 같은 겹침을 두 번 세지 않는다(jscpd 가 없으면 걷지 못하고 다 낸다).
견주는 법: 파이썬 · JS 의 함수 · 메서드 · 클래스를 낱말 줄기(꼴 줄기 · 이름 줄기)로 견준다. 꼴 닮음 ``SHAPE_MIN`` 이상이고 이름 닮음
``NAME_MIN`` 이상인 짝을 잇는다. 작은 조각(꼴 줄기 ``MIN_TOKENS`` 낱말 밑 · ``MIN_LINES`` 줄 밑)은 짧은 꼴이 우연히 닮아 안 센다.
못 보는 것: 이름이 다른 같은 몸 · 한 단위 안의 같은 몸 · 덩어리 복사(jscpd 의 몫), sh · PowerShell 의 짧은 몸, 상수 값의 사본.
"""
from __future__ import annotations

import ast
import difflib
import zlib
from pathlib import Path

from control import Control, no_rows, none_with, row_with
from source_text import JS_FUNCTION, brace_end, js_tokens, lines_of, py_tokens
from sweep_base import Field
from tool_jscpd import covered

COLS = {   # 이 손가락이 내는 줄의 갈래 → 뜻과 칸 — 훑기가 COLS 줄로 찍는다
    "GROUP": "자리 수 · 가장 낮은 닮음 · 자리들(파일:줄 이름) — 서로 다른 단위의 함수 · 메서드 · 클래스가 같은 이름에 같은 몸이다",
}

READS = ("py", "js")
MIN_TOKENS = 40
MIN_LINES = 4
SHAPE_MIN = 0.90
NAME_MIN = 0.70
SHINGLE = 6
SKETCH = 24              # 조각마다 짝 고르기에 쓰는 지문 수 — 클수록 닮은 짝을 덜 놓치고 느리다
SHARED_MIN = 3           # 짝으로 견줄 만큼 겹친 조각 지문의 수
COMMON_BUCKET = 60       # 이보다 많은 조각이 같은 지문을 들면 흔한 꼴이라 짝을 못 가른다


class Unit:
    """견줄 조각 하나 — 자리 · 줄 범위 · 이름 · 두 줄기 · 겹침을 빨리 찾는 조각 지문."""
    __slots__ = ("path", "line", "end", "label", "shape", "named", "sketch")

    def __init__(self, path: Path, line: int, end: int, label: str, shape: list[str], named: list[str]):
        self.path, self.line, self.end, self.label, self.shape, self.named = path, line, end, label, shape, named
        # 지문은 판마다 같아야 한다 — 내장 hash() 는 프로세스마다 씨앗이 달라 짝 후보가 판마다 바뀐다
        hashes = {zlib.crc32("\x1f".join(shape[i:i + SHINGLE]).encode()) for i in range(max(1, len(shape) - SHINGLE + 1))}
        self.sketch = sorted(hashes)[:SKETCH]

    @property
    def name(self) -> str:
        """맨 끝 이름 — 메서드면 클래스를 뗀 이름."""
        return self.label.rsplit(".", 1)[-1]


def _dedent(seg: str) -> str:
    """떼어 낸 조각의 들여쓰기를 걷는다 — 낱말 가르기가 첫 줄 들여쓰기에 걸리지 않게."""
    ls = lines_of(seg, keepends=True)
    pad = min((len(x) - len(x.lstrip()) for x in ls if x.strip()), default=0)
    return "".join(x[pad:] if len(x) >= pad else x for x in ls)


def py_units(path: Path, text: str) -> list[Unit]:
    """파이썬 파일의 견줄 조각 — 함수 · 메서드 · 클래스."""
    try:
        syntax = ast.parse(text)
    except SyntaxError:
        return []
    lines = lines_of(text, keepends=True)
    out = []

    def walk(node: ast.AST, owner_name: str) -> None:
        for child in ast.iter_child_nodes(node):
            if isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                name = f"{owner_name}.{child.name}" if owner_name else child.name
                end = child.end_lineno or child.lineno
                shape, named = py_tokens(_dedent("".join(lines[child.lineno - 1:end])))
                if end - child.lineno + 1 >= MIN_LINES and len(shape) >= MIN_TOKENS:
                    out.append(Unit(path, child.lineno, end, name, shape, named))
                walk(child, name)
            else:
                walk(child, owner_name)
    walk(syntax, "")
    return out


def js_units(path: Path, text: str) -> list[Unit]:
    """JS 파일의 견줄 조각 — ``function 이름(`` 부터 짝 괄호까지."""
    out = []
    for m in JS_FUNCTION.finditer(text):
        j = brace_end(text, m.end())
        if j < 0:
            continue
        seg = text[m.start():j + 1]
        line = text.count("\n", 0, m.start()) + 1
        end = line + seg.count("\n")
        shape, named = js_tokens(seg)
        if end - line + 1 >= MIN_LINES and len(shape) >= MIN_TOKENS:
            out.append(Unit(path, line, end, m.group(1), shape, named))
    return out


def collect_units(fld: Field) -> list[Unit]:
    """대상 파이썬 · JS 파일의 견줄 조각."""
    units: list[Unit] = []
    for f in fld.targets:
        if f.suffix == ".py":
            units += py_units(f, fld.read(f))
        elif f.suffix in (".js", ".mjs"):
            units += js_units(f, fld.read(f))
    return units


def candidate_pairs(fld: Field, units: list[Unit]) -> list[tuple[int, int]]:
    """견줄 짝 — 다른 단위에서 같은 이름으로 선 두 조각 가운데 조각 지문을 ``SHARED_MIN`` 넘게 함께 든 것(흔한 지문은 안 센다)."""
    index: dict[int, list[int]] = {}
    for k, u in enumerate(units):
        for h in u.sketch:
            index.setdefault(h, []).append(k)
    shared: dict[tuple[int, int], int] = {}
    for bucket in index.values():
        if len(bucket) <= COMMON_BUCKET:
            for x in range(len(bucket)):
                for y in range(x + 1, len(bucket)):
                    shared[(bucket[x], bucket[y])] = shared.get((bucket[x], bucket[y]), 0) + 1
    return [(a, b) for (a, b), n in sorted(shared.items()) if n >= SHARED_MIN
            and units[a].name == units[b].name and fld.owner(units[a].path) != fld.owner(units[b].path)]


def ratio(a: list[str], b: list[str], least: float) -> float:
    """두 줄기의 닮음 — 빠른 어림이 ``least`` 밑이면 0."""
    sm = difflib.SequenceMatcher(None, a, b, autojunk=False)
    return sm.ratio() if sm.real_quick_ratio() >= least and sm.quick_ratio() >= least else 0.0


def join(units: list[Unit], pairs: list[tuple[int, int]]) -> tuple[dict[int, list[int]], dict[int, float]]:
    """짝을 견주어 같은 몸끼리 잇는다 — (묶음 뿌리 → 조각들, 묶음 뿌리 → 가장 낮은 닮음)."""
    parent = list(range(len(units)))

    def find(i: int) -> int:
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i
    sims = []
    for a, b in pairs:
        s = ratio(units[a].shape, units[b].shape, SHAPE_MIN)
        if s < SHAPE_MIN or difflib.SequenceMatcher(None, units[a].named, units[b].named, autojunk=False).ratio() < NAME_MIN:
            continue
        ra, rb = find(a), find(b)
        if ra != rb:
            parent[ra] = rb
        sims.append((a, s))
    groups: dict[int, list[int]] = {}
    for k in range(len(units)):
        groups.setdefault(find(k), []).append(k)
    low: dict[int, float] = {}
    for a, s in sims:
        low[find(a)] = min(low.get(find(a), 1.0), s)
    return groups, low


def run(fld: Field) -> list[list[str]]:
    """단위를 건너 같은 이름에 같은 몸인 묶음의 줄 — jscpd 가 이미 다 낸 묶음은 뺀다."""
    units = collect_units(fld)
    groups, low = join(units, candidate_pairs(fld, units))
    seen = covered(fld)
    out = []
    for r, members in groups.items():
        ms = sorted((units[k] for k in members), key=lambda u: (fld.rel(u.path), u.line))
        if len(ms) >= 2 and not inside(ms, seen):
            out.append(group_row(fld, ms, low.get(r, 1.0)))
    return sorted(out, key=lambda x: (-int(x[1]), x[3]))


def inside(ms: list[Unit], seen: set[tuple[Path, int]]) -> bool:
    """묶음의 줄이 다 복사 탐지기가 낸 구간 안인가 — 그러면 같은 겹침을 두 번 세는 것이다."""
    return all((u.path, n) in seen for u in ms for n in range(u.line, u.end + 1))


def group_row(fld: Field, ms: list[Unit], low: float) -> list[str]:
    """묶음 하나의 ``GROUP`` 줄 — 수 · 가장 낮은 닮음 · 자리와 이름들."""
    places = " · ".join(f"{fld.rel(u.path)}:{u.line} {u.label}" for u in ms)
    return ["GROUP", str(len(ms)), f"{low:.2f}", places]


# count.js 는 닫는 괄호 줄에 서로 다른 말을 잇는다 — jscpd 가 몸 뒤의 줄바꿈까지 한 줄로 세어, 네 줄 몸도 제 문턱(5 줄)에 든다
CONTROLS = [
    *(Control(f"+ 단위 north · south 의 tally(count{ext})는 같은 이름에 같은 몸이고 jscpd 문턱(5 줄)보다 짧다", "same_bodies/pos",
              row_with("GROUP", f"north/count{ext}", f"south/count{ext}", "tally"))
      for ext in (".py", ".js")),
    Control("- 이름이 다른 같은 몸(north 의 total · south 의 summed)은 이 손가락의 몫이 아니다", "same_bodies/pos",
            none_with("GROUP", "total")),
    Control("- jscpd 가 복사 구간으로 낸 같은 이름의 긴 몸(merge)은 다시 안 낸다", "same_bodies/pos", none_with("GROUP", "merge"), "jscpd"),
    Control("- 꼴이 다른 두 함수는 같은 몸으로 안 선다", "same_bodies/neg", no_rows("GROUP")),
]
