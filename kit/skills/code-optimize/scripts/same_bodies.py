"""여러 자리에 든 같은 몸(파일째 · 함수 · 덩어리)과 닮은 짝 · 같은 이름을 센다.

줄(탭으로 가른 칸, 첫 칸이 갈래):
- ``FILE``   머리 글 · 주석을 걷은 몸이 같은 파일 묶음 — 수 · 자리들
- ``GROUP``  같은 · 거의 같은 몸의 묶음 — 갈래(``단위 사이`` · ``단위 안``) · 자리 수 · 가장 낮은 닮음 · 자리들(``파일:줄 조각``)
- ``NEAR``   단위 사이의 「닮음」 짝 — 같은 셈을 다르게 적었을 수 있다(꼴 닮음/이름 닮음 · 두 자리). 가를 것은 사람 몫이다
- ``NAME``   같은 맨 위 함수 이름이 세 단위 넘게, 또는 두 단위에 꼴이 ``NAME_SHAPE`` 넘게 닮아 선 것 — 이름 · 단위 수와 가장 높은 닮음 · 자리들
견주는 법: 파이썬 · JS 의 함수 · 메서드 · 클래스와 그 안의 ``try`` · ``for`` · ``while`` · ``with`` 덩어리를 낱말 줄기(꼴 줄기 · 이름 줄기)로
견준다. 꼴 닮음 ``SHAPE_MIN`` 이상이고 이름 닮음 ``NAME_MIN`` 이상인 짝을 같은 몸으로 보고 짝을 이어 묶음으로 낸다. 작은 조각(꼴 줄기
``MIN_TOKENS`` 낱말 밑 · ``MIN_LINES`` 줄 밑)은 짧은 꼴이 우연히 닮아 안 센다.
못 보는 것: 꼴이 다른 같은 뜻, 한 덩어리를 넘는 몇 줄짜리 겹침, sh · PowerShell 의 함수 몸, 상수 값의 사본.
"""
from __future__ import annotations

import ast
import difflib
import hashlib
import zlib
from pathlib import Path

from control import Control, no_rows, row_with
from source_text import JS_FUNCTION, brace_end, js_tokens, py_tokens, tokens
from sweep_base import Field

MIN_TOKENS = 40
MIN_LINES = 4
SHAPE_MIN = 0.90
NAME_MIN = 0.70
NEAR_SHAPE = 0.72        # 「닮음」 — 단위 사이에서만 낸다(단위 안은 짧은 꼴이 너무 자주 닮는다)
NEAR_NAME = 0.60
NAME_SHAPE = 0.60        # 두 단위에만 선 같은 이름은 몸의 꼴이 이만큼은 닮아야 낸다(세 단위 넘게 서면 몸을 안 본다)
SHINGLE = 6
SKETCH = 24              # 조각마다 짝 고르기에 쓰는 지문 수 — 클수록 닮은 짝을 덜 놓치고 느리다
SHARED_MIN = 3           # 짝으로 견줄 만큼 겹친 조각 지문의 수
COMMON_BUCKET = 60       # 이보다 많은 조각이 같은 지문을 들면 흔한 꼴이라 짝을 못 가른다
FILE_MIN_CHARS = 200     # 파일째 견주기의 가장 짧은 몸
ENTRY_NAMES = {"main", "parser", "run", "cli", "build_parser", "parse_args", "args"}
ACROSS, WITHIN = "단위 사이", "단위 안"


class Unit:
    """견줄 조각 하나 — 자리 · 줄 범위 · 이름 · 두 줄기 · 겹침을 빨리 찾는 조각 지문."""
    __slots__ = ("path", "line", "end", "label", "shape", "named", "sketch")

    def __init__(self, path: Path, line: int, end: int, label: str, shape: list[str], named: list[str]):
        self.path, self.line, self.end, self.label, self.shape, self.named = path, line, end, label, shape, named
        # 지문은 판마다 같아야 한다 — 내장 hash() 는 프로세스마다 씨앗이 달라 짝 후보가 판마다 바뀐다
        hashes = {zlib.crc32("\x1f".join(shape[i:i + SHINGLE]).encode()) for i in range(max(1, len(shape) - SHINGLE + 1))}
        self.sketch = sorted(hashes)[:SKETCH]


def _dedent(seg: str) -> str:
    """떼어 낸 덩어리의 들여쓰기를 걷는다 — 낱말 가르기가 첫 줄 들여쓰기에 걸리지 않게."""
    ls = seg.splitlines(keepends=True)
    pad = min((len(x) - len(x.lstrip()) for x in ls if x.strip()), default=0)
    return "".join(x[pad:] if len(x) >= pad else x for x in ls)


def py_units(path: Path, text: str) -> list[Unit]:
    """파이썬 파일의 견줄 조각 — 함수 · 메서드 · 클래스와 그 안의 덩어리."""
    try:
        syntax = ast.parse(text)
    except SyntaxError:
        return []
    lines = text.splitlines(keepends=True)
    out = []

    def add(node: ast.AST, label: str) -> None:
        end = getattr(node, "end_lineno", node.lineno)
        if end - node.lineno + 1 < MIN_LINES:
            return
        shape, named = py_tokens(_dedent("".join(lines[node.lineno - 1:end])))
        if len(shape) >= MIN_TOKENS:
            out.append(Unit(path, node.lineno, end, label, shape, named))

    def walk(node: ast.AST, owner_name: str) -> None:
        for child in ast.iter_child_nodes(node):
            if isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                name = f"{owner_name}.{child.name}" if owner_name else child.name
                add(child, name)
                walk(child, name)
            elif isinstance(child, (ast.Try, ast.For, ast.While, ast.With, ast.AsyncFor, ast.AsyncWith)):
                add(child, f"{owner_name or '(맨 위)'} 안의 {type(child).__name__.lower()}")
                walk(child, owner_name)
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


def ratio(a: list[str], b: list[str], least: float) -> float:
    """두 줄기의 닮음 — 빠른 어림이 ``least`` 밑이면 0."""
    sm = difflib.SequenceMatcher(None, a, b, autojunk=False)
    return sm.ratio() if sm.real_quick_ratio() >= least and sm.quick_ratio() >= least else 0.0


def same_files(fld: Field) -> tuple[list[list[str]], set[Path]]:
    """``FILE`` 줄과, 묶음마다 두 벌째부터의 파일(조각 견주기에서 뺀다)."""
    by_hash: dict[str, list[Path]] = {}
    for f in fld.targets:
        text = fld.read(f)
        body = " ".join(tokens(text, f.suffix)[1]) if f.suffix in (".py", ".js", ".mjs") else text
        if len(body) > FILE_MIN_CHARS:
            by_hash.setdefault(hashlib.sha1(body.encode()).hexdigest(), []).append(f)
    groups = [g for g in by_hash.values() if len(g) > 1]
    rows = [["FILE", str(len(g)), " · ".join(fld.rel(p) for p in g)] for g in groups]
    return rows, {p for g in groups for p in g[1:]}


def collect_units(fld: Field, copies: set[Path]) -> list[Unit]:
    """대상 파이썬 · JS 파일의 견줄 조각 — 파일째 사본의 두 벌째부터는 뺀다."""
    units: list[Unit] = []
    for f in fld.targets:
        if f in copies:
            continue
        if f.suffix == ".py":
            units += py_units(f, fld.read(f))
        elif f.suffix in (".js", ".mjs"):
            units += js_units(f, fld.read(f))
    return units


def candidate_pairs(units: list[Unit]) -> list[tuple[int, int]]:
    """견줄 짝 — 조각 지문을 ``SHARED_MIN`` 넘게 함께 든 짝(흔한 지문은 안 센다). 한 조각과 그 안의 덩어리는 짝이 아니다."""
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
            and not (units[a].path == units[b].path and not (units[a].end < units[b].line or units[b].end < units[a].line))]


def join(fld: Field, units: list[Unit], pairs: list[tuple[int, int]]) -> tuple[dict[int, list[int]], dict[int, float], list[tuple]]:
    """짝을 견주어 같은 몸끼리 잇는다 — (묶음 뿌리 → 조각들, 묶음 뿌리 → 가장 낮은 닮음, 단위 사이의 닮은 짝들)."""
    parent = list(range(len(units)))

    def find(i: int) -> int:
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i
    sims, near = [], []
    for a, b in pairs:
        ua, ub = units[a], units[b]
        s = ratio(ua.shape, ub.shape, NEAR_SHAPE)
        if s < NEAR_SHAPE:
            continue
        n = difflib.SequenceMatcher(None, ua.named, ub.named, autojunk=False).ratio()
        if s < SHAPE_MIN or n < NAME_MIN:
            if n >= NEAR_NAME and fld.owner(ua.path) != fld.owner(ub.path):
                near.append((ua, ub, s, n))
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
    return groups, low, near


def run(fld: Field) -> list[list[str]]:
    """같은 파일 · 몸이 같은 묶음 · 닮은 짝 · 같은 이름의 줄."""
    rows, copies = same_files(fld)
    units = collect_units(fld, copies)
    groups, low, near = join(fld, units, candidate_pairs(units))
    rows += _group_rows(fld, units, groups, low)
    grouped_at = {(units[k].path, units[k].line) for g in groups.values() if len(g) > 1 for k in g}
    rows += _near_rows(fld, near, grouped_at)
    return rows + _name_rows(fld, rows)


def _group_rows(fld: Field, units: list[Unit], groups: dict[int, list[int]], low: dict[int, float]) -> list[list[str]]:
    """``GROUP`` 줄 — 묶음 안에서 바깥 조각이 서면 그 안의 덩어리 줄은 뺀다(한 겹침을 두 번 세지 않게)."""
    out = []
    for r, members in groups.items():
        ms = [units[k] for k in members]
        ms = [u for u in ms if not any(v is not u and v.path == u.path and v.line <= u.line and u.end <= v.end for v in ms)]
        if len(ms) < 2:
            continue
        kind = ACROSS if len({fld.owner(u.path) for u in ms}) > 1 else WITHIN
        places = " · ".join(f"{fld.rel(u.path)}:{u.line} {u.label}" for u in sorted(ms, key=lambda u: (fld.rel(u.path), u.line)))
        out.append(["GROUP", kind, str(len(ms)), f"{low.get(r, 1.0):.2f}", places])
    return sorted(out, key=lambda x: (x[1] != ACROSS, -int(x[2]), x[4]))


def _near_rows(fld: Field, near, grouped_at: set) -> list[list[str]]:
    """``NEAR`` 줄 — 두 자리가 이미 같은 묶음에 든 짝과, 같은 짝의 안 덩어리는 뺀다."""
    out, seen = [], []
    for ua, ub, s, n in sorted(near, key=lambda x: (-x[2], fld.rel(x[0].path), x[0].line)):
        if (ua.path, ua.line) in grouped_at and (ub.path, ub.line) in grouped_at:
            continue
        key = (ua.path, ub.path)
        if any(k == key and (a0 <= ua.line <= a1 or ua.line <= a0 <= ua.end) for k, a0, a1 in seen):
            continue
        seen.append((key, ua.line, ua.end))
        out.append(["NEAR", f"{s:.2f}/{n:.2f}", f"{fld.rel(ua.path)}:{ua.line} {ua.label}", f"{fld.rel(ub.path)}:{ub.line} {ub.label}"])
    return out


def _name_rows(fld: Field, rows: list[list[str]]) -> list[list[str]]:
    """``NAME`` 줄 — 같은 맨 위 함수 이름이 여러 단위에 선 것. 입구 이름(``ENTRY_NAMES``)과 ``GROUP`` 이 이미 다 든 이름은 뺀다."""
    where: dict[str, list[tuple[Path, int, list[str]]]] = {}
    for f in fld.targets:
        if f.suffix != ".py":
            continue
        text = fld.read(f)
        try:
            syntax = ast.parse(text)
        except SyntaxError:
            continue
        for node in syntax.body:
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node.name not in ENTRY_NAMES and not node.name.startswith("_"):
                where.setdefault(node.name, []).append((f, node.lineno, py_tokens(ast.get_source_segment(text, node) or "")[0]))
    covered = " ".join(r[4] for r in rows if r[0] == "GROUP")
    out = []
    for name, places in sorted(where.items()):
        owners = {fld.owner(p) for p, _, _ in places}
        if len(owners) < 2:
            continue
        best = max((difflib.SequenceMatcher(None, a[2], b[2], autojunk=False).ratio()
                    for i, a in enumerate(places) for b in places[i + 1:] if fld.owner(a[0]) != fld.owner(b[0])), default=0.0)
        if len(owners) < 3 and best < NAME_SHAPE:
            continue
        cells = [f"{fld.rel(p)}:{n}" for p, n, _ in places]
        if all(f"{c} {name}" in covered for c in cells):
            continue
        out.append(["NAME", name, f"{len(owners)} · {best:.2f}", " · ".join(cells)])
    return out


CONTROLS = [
    Control("+ 단위 north · south 의 tally 는 이름만 다른 같은 몸이다", "pos", row_with("GROUP", "단위 사이", "north/count.py", "south/count.py")),
    Control("+ north/copy_a.py 와 south/copy_b.py 는 주석만 다른 같은 파일이다", "pos", row_with("FILE", "copy_a.py", "copy_b.py")),
    Control("- 꼴이 다른 두 함수는 같은 몸 · 닮은 짝 · 같은 이름으로 안 선다", "neg", no_rows()),
]
