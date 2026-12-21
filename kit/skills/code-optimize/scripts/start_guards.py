"""제 시작을 안 지키는 파이썬 입구(표준 출력 인코딩 · ``python -I`` 의 곁 모듈 싣기)를 센다.

줄 — 갈래마다의 뜻과 칸은 ``COLS`` 가 든다(훑기가 ``COLS`` 줄로 찍는다).
가리는 법: 아스키 밖 글자를 든 문자열이 있고 ``print`` · ``.write`` 를 부르면 「찍는다」로 본다. ``-I`` 는 스크립트 폴더를 ``sys.path`` 에 안
넣는다. 부르는 줄의 셈은 설명 글도 센다.
못 보는 것: 부르는 쪽이 정말 ``-X utf8`` · ``PYTHONIOENCODING`` 을 주는지, 찍는 글이 정말 아스키 밖인지(오류 글에만 든 문자열도 센다),
``try`` 안에서 넣고 싣는 꼴.
"""
from __future__ import annotations

import ast
import re
from pathlib import Path

from control import Control, no_rows, row_with
from import_graph import Graph, front_dirs, graph_of
from source_text import is_hand
from sweep_base import Field

COLS = {   # 이 손가락이 내는 줄의 갈래 → 뜻과 칸 — 훑기가 COLS 줄로 찍는다
    "ENCODING": ("아스키 밖 글을 찍는데 그 입구와 그것이 싣는 모듈 어디에도 표준 출력을 UTF-8 로 세우는 줄이 없거나 그 함수를 안 부른다 — "
                 "자리 · 찍는 글의 보기 · 부르는 줄(해석기와 그 파일 이름이 함께 선 줄 가운데 UTF-8 을 주는 줄 · 안 주는 줄의 수)"),
    "ISOLATED": "맨 위에서 곁의 모듈을 처음 싣는 줄보다 앞서 sys.path 에 그 폴더를 안 넣어 python -I 로 띄우면 죽는다 — 자리 · 실은 모듈",
}

READS = ("py",)

GUARD = re.compile(r"\.reconfigure\(\s*encoding|TextIOWrapper\(\s*sys\.stdout")
LAUNCH = re.compile(r"python|sys\.executable|PYTHON|\bpy\b")
UTF8_GIVEN = re.compile(r"-X\s*utf8|X_UTF8|PYTHONIOENCODING|PYTHONUTF8|utf8_env|UTF8_ENV")
SAMPLE = 40


def prints_non_ascii(syntax: ast.AST) -> str:
    """아스키 밖 글자를 든 문자열의 보기 하나 — 찍는 부름이 없거나 그런 문자열이 홀로 선 글(머리 글)뿐이면 빈 글."""
    if not any(isinstance(n, ast.Call) and getattr(n.func, "id", getattr(n.func, "attr", "")) in ("print", "write") for n in ast.walk(syntax)):
        return ""
    alone = {id(n.value) for n in ast.walk(syntax) if isinstance(n, ast.Expr)}
    for n in ast.walk(syntax):
        if isinstance(n, ast.Constant) and isinstance(n.value, str) and id(n) not in alone and any(ord(c) > 127 for c in n.value):
            return n.value.strip().splitlines()[0][:SAMPLE] if n.value.strip() else "(빈칸 밖 글자)"
    return ""


def guard_places(syntax: ast.AST, text: str) -> tuple[bool, set[str]]:
    """(맨 위에 지키는 줄이 섰나, 지키는 줄을 든 함수 이름들)."""
    if not GUARD.search(text):
        return False, set()
    funcs: set[str] = set()
    inner: set[int] = set()
    for f in ast.walk(syntax):
        if isinstance(f, (ast.FunctionDef, ast.AsyncFunctionDef)):
            if GUARD.search(ast.get_source_segment(text, f) or ""):
                funcs.add(f.name)
            inner |= {id(x) for x in ast.walk(f)}
    top = any(id(n) not in inner and isinstance(n, ast.Call) and GUARD.search(ast.get_source_segment(text, n) or "") for n in ast.walk(syntax))
    return top, funcs


def first_sibling_import(path: Path, syntax: ast.Module) -> tuple[int, str] | None:
    """맨 위(함수 밖) 문장 가운데 곁의 모듈(제 폴더의 같은 이름 ``.py``)을 처음 싣는 줄."""
    def visit(stmts):
        for st in stmts:
            names = []
            if isinstance(st, ast.Import):
                names = [a.name.split(".")[0] for a in st.names]
            elif isinstance(st, ast.ImportFrom) and st.module and st.level == 0:
                names = [st.module.split(".")[0]]
            for nm in names:
                if (path.parent / f"{nm}.py").is_file() and nm != path.stem:
                    return st.lineno, nm
            if isinstance(st, (ast.If, ast.Try)):
                got = visit(st.body) or visit(getattr(st, "orelse", [])) or \
                    next((x for h in getattr(st, "handlers", []) for x in [visit(h.body)] if x), None)
                if got:
                    return got
        return None
    return visit(syntax.body)


def isolated_dies(path: Path, text: str) -> tuple[int, str] | None:
    """``python -I`` 로 띄우면 죽는 (줄, 모듈) — 첫 곁 모듈 싣기보다 앞서 끝난 맨 위 문장이 그 폴더를 ``sys.path`` 에 안 넣었다. 살면 None."""
    syntax = ast.parse(text)
    first = first_sibling_import(path, syntax)
    if not first:
        return None
    line, mod = first
    before = "\n".join(ast.unparse(st) for st in syntax.body if st.end_lineno < line)
    return None if any((d / f"{mod}.py").is_file() for d in front_dirs(path, before)) else first


def loaded_closure(g: Graph, start: Path) -> set[Path]:
    """``start`` 와 그것이 거슬러 내려가며 싣는 파이썬 모듈 전부."""
    loads_of: dict[Path, set[Path]] = g.field.memo.setdefault("python_loads", {})
    if not loads_of:
        for ld in g.loads:
            if ld.src.suffix == ".py" and ld.dst.suffix == ".py":
                loads_of.setdefault(ld.src, set()).add(ld.dst)
    group, todo = set(), [start]
    while todo:
        x = todo.pop()
        if x not in group:
            group.add(x)
            todo += list(loads_of.get(x, ()))
    return group


def guarded(g: Graph, group: set[Path]) -> bool:
    """그 묶음이 표준 출력을 UTF-8 로 세우나 — 맨 위에 지키는 줄이 서거나, 지키는 줄을 든 함수를 묶음 어디서 부른다."""
    known: dict[Path, tuple[bool, set[str]] | None] = g.field.memo.setdefault("guard_places", {})
    for x in group - known.keys():
        try:
            known[x] = guard_places(ast.parse(g.texts[x]), g.texts[x])
        except (SyntaxError, KeyError):
            known[x] = None
    places = {x: known[x] for x in group if known[x] is not None}
    if any(top for top, _ in places.values()):
        return True
    funcs = set().union(*(fs for _, fs in places.values()))
    return any(sum(len(re.findall(rf"\b{re.escape(fn)}\(", g.texts[x])) - len(re.findall(rf"\bdef {re.escape(fn)}\(", g.texts[x]))
                   for x in places) > 0 for fn in funcs)


def callers(fld: Field, name: str) -> str:
    """부르는 줄 칸 — 참조 나무에서 해석기와 그 파일 이름이 함께 선 줄 가운데 UTF-8 을 주는 줄 · 안 주는 줄의 수."""
    if "launch_lines" not in fld.memo:
        fld.memo["launch_lines"] = [ln for q in fld.tree_files() for ln in fld.read(q).splitlines() if LAUNCH.search(ln)]
    hit = [ln for ln in fld.memo["launch_lines"] if name in ln]
    good = sum(bool(UTF8_GIVEN.search(ln)) for ln in hit)
    return f"부르는 줄: UTF-8 줌 {good} · 안 줌 {len(hit) - good}"


def run(fld: Field) -> list[list[str]]:
    """인코딩을 안 지키는 입구와 ``-I`` 에서 죽는 입구의 줄."""
    g = graph_of(fld)
    rows = []
    for p in (t for t in fld.targets if t.suffix == ".py"):
        try:
            syntax = ast.parse(g.texts[p])
        except (SyntaxError, KeyError):
            continue
        if not is_hand(p, g.texts[p]):
            continue
        sample = prints_non_ascii(syntax)
        if sample and not guarded(g, loaded_closure(g, p)):
            rows.append(["ENCODING", fld.rel(p), sample, callers(fld, p.name)])
        dies = isolated_dies(p, g.texts[p])
        if dies:
            rows.append(["ISOLATED", f"{fld.rel(p)}:{dies[0]}", dies[1]])
    return rows


CONTROLS = [
    Control("+ loud.py 는 한국어를 찍는데 표준 출력을 UTF-8 로 안 세운다", "start_guards/pos", row_with("ENCODING", "loud.py")),
    Control("+ bare.py 는 제 폴더를 넣기 전에 곁의 모듈 kin 을 싣는다", "start_guards/pos", row_with("ISOLATED", "bare.py", "kin")),
    Control("+ flat.py 는 `__main__` 갈래 없이 맨 위에서 돌며 뿌리만 넣고 곁의 모듈 kin 을 싣는다", "start_guards/pos",
            row_with("ISOLATED", "flat.py", "kin")),
    Control("- 표준 출력을 세우고 제 폴더를 넣는 입구(앞에 · 인자로 고른 뿌리 · 끝에 붙임)와, 곁의 모듈을 싣기만 하는 부품(part_kit.py)은 안 선다", "start_guards/neg", no_rows()),
]
