"""아무것도 안 닿는 정의와 검사만 닿는 정의를 센다.

줄(탭으로 가른 칸, 첫 칸이 갈래): ``UNREACHED`` (아무도 안 닿는다) · ``CHECK-ONLY`` (검사 파일만 닿는다) — 자리 · 조각 · 갈래.
대상은 파이썬의 맨 위 함수 · 클래스 · 상수와 메서드, sh · JS · PowerShell 의 맨 위 함수다. 단위의 내준 표(``scripts/handout.py``)는 표만 든
글이라 안 센다.

닿는다고 보는 것(파이썬, 이름 ``n`` · 정의 파일 F):
- F 안의 ``n`` 읽기(제 몸 안의 되부름과, 둘레 함수가 같은 이름을 제 것으로 묶은 자리는 빼고) · 메서드는 F 안(제 몸 밖)이나 같은
  단위의 다른 파이썬 파일의 ``.n`` (오리 꼴로 넘겨 부르는 겉 · 손 객체)
- F 를 싣는 파일이 ``n`` 을 가져가 거기서 쓰거나(그 파일이 다시 내주기만 하면 그 위를 따른다) · F 를 싣는 파일(거슬러 두 다리)의 ``.n``
- F 나 F 를 싣는 파일의 이름으로 찾는 문자열(``getattr`` · 표의 원소 · 사전의 값) · ``"cmd_" + …`` 꼴로 이름을 지어 찾는 머리말
- 파이썬이 아닌 코드 · 설정 파일이 F 의 이름과 ``n`` 을 함께 대면
sh · JS · PowerShell 함수는 정의 줄 · 주석 · JS ``module.exports`` 줄 밖의 코드 줄에 그 낱말이 서면 닿는다고 본다.
못 보는 것: ``getattr`` 에 변수로 넘긴 이름, 참조 나무 밖(형제 저장소 · 설치기)이 부르는 것, 밖의 틀이 이름으로 부르는 메서드(밖의
클래스를 이은 클래스의 메서드는 아예 안 센다).
"""
from __future__ import annotations

import ast
import re
from pathlib import Path

from control import Control, no_rows, row_with
from import_graph import Graph, graph_of
from source_text import code_lines, def_name
from sweep_base import HANDOUT, Field

OWN_BASES = {"object", "Exception", "BaseException", "RuntimeError", "ValueError", "KeyError", "OSError", "LookupError", "TypeError"}
OTHER_TEXT = (".sh", ".ps1", ".js", ".mjs", ".cjs", ".json", ".conf", ".toml", ".bat", ".cmd", ".yml", ".yaml", ".xml", ".psm1")


class PyDefs:
    """한 파이썬 파일의 정의와 그 안의 읽기 · 이름으로 찾는 문자열 · 속성 이름."""

    def __init__(self, text: str):
        self.syntax = ast.parse(text)
        self.defs: list[tuple[str, str, int, ast.AST, str]] = []    # (이름, 갈래, 줄, 노드, 클래스)
        local = {d.name for d in self.syntax.body if isinstance(d, ast.ClassDef)}
        for node in self.syntax.body:
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                self.defs.append((node.name, "함수", node.lineno, node, ""))
            elif isinstance(node, ast.ClassDef):
                self.defs.append((node.name, "클래스", node.lineno, node, ""))
                bases = {b.id if isinstance(b, ast.Name) else getattr(b, "attr", "?") for b in node.bases}
                if bases - OWN_BASES - local:
                    continue
                for m in node.body:
                    if isinstance(m, (ast.FunctionDef, ast.AsyncFunctionDef)) and not m.name.startswith("__") \
                            and not any(isinstance(d, ast.Attribute) and d.attr in ("setter", "deleter") for d in m.decorator_list):
                        self.defs.append((m.name, "메서드", m.lineno, m, node.name))
            elif isinstance(node, (ast.Assign, ast.AnnAssign)):
                for t in node.targets if isinstance(node, ast.Assign) else [node.target]:
                    if isinstance(t, ast.Name) and not t.id.startswith("__"):
                        self.defs.append((t.id, "상수", node.lineno, node, ""))
        self.strings = self._name_strings()
        self.all_strings = {n.value for n in ast.walk(self.syntax) if isinstance(n, ast.Constant) and isinstance(n.value, str)}
        prefixes = set()
        for n in ast.walk(self.syntax):
            if isinstance(n, ast.BinOp) and isinstance(n.op, ast.Add) and isinstance(n.left, ast.Constant) and isinstance(n.left.value, str):
                prefixes.add(n.left.value)
            elif isinstance(n, ast.JoinedStr) and n.values and isinstance(n.values[0], ast.Constant) and len(n.values) > 1:
                prefixes.add(n.values[0].value)
        self.prefixes = {p for p in prefixes if re.fullmatch(r"[A-Za-z_]\w*_", p)}
        self.attrs = {n.attr for n in ast.walk(self.syntax) if isinstance(n, ast.Attribute)}
        self._loads = self._name_loads()

    def _name_strings(self) -> set[str]:
        """이름으로 찾는 자리에 선 문자열 — ``getattr`` · ``hasattr`` 의 둘째 인자, 튜플 · 목록 · 모음의 원소, 사전의 값(열쇠는 안 센다)."""
        out: set[str] = set()

        def lit(n: ast.AST) -> None:
            if isinstance(n, ast.Constant) and isinstance(n.value, str):
                out.add(n.value)
        for n in ast.walk(self.syntax):
            if isinstance(n, ast.Call) and getattr(n.func, "id", "") in ("getattr", "hasattr", "setattr") and len(n.args) > 1:
                lit(n.args[1])
            elif isinstance(n, (ast.Tuple, ast.List, ast.Set)):
                for e in n.elts:
                    lit(e)
            elif isinstance(n, ast.Dict):
                for v in n.values:
                    lit(v)
        return out

    def attrs_outside(self, own: ast.AST) -> set[str]:
        """``own`` (그 정의의 몸) 밖에 선 ``.이름`` 들."""
        inner = {id(x) for x in ast.walk(own)}
        return {n.attr for n in ast.walk(self.syntax) if isinstance(n, ast.Attribute) and id(n) not in inner}

    def _name_loads(self) -> list[tuple[str, list[ast.AST]]]:
        """(읽은 이름, 둘레 함수들) — 둘레 함수가 그 이름을 제 것으로 묶었나를 가리려고 둘레를 함께 든다."""
        out = []

        def walk(node: ast.AST, chain: list[ast.AST]) -> None:
            for child in ast.iter_child_nodes(node):
                if isinstance(child, ast.Name) and isinstance(child.ctx, ast.Load):
                    out.append((child.id, chain))
                walk(child, chain + [child] if isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef, ast.Lambda)) else chain)
        walk(self.syntax, [])
        return out

    @staticmethod
    def binds(fn: ast.AST, name: str) -> bool:
        """그 함수가 그 이름을 제 것(매개변수 · 지역 대입)으로 묶나 — 밖의 이름이라 밝혔으면 아니다."""
        a = fn.args
        if name in [x.arg for x in a.args + a.kwonlyargs + a.posonlyargs] + [x.arg for x in (a.vararg, a.kwarg) if x]:
            return True
        for n in ast.walk(fn):
            if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Store) and n.id == name:
                return True
            if isinstance(n, (ast.Global, ast.Nonlocal)) and name in n.names:
                return False
        return False

    def reads(self, name: str, own: ast.AST | None) -> bool:
        """그 이름을 읽는 자리가 있나 — ``own`` (그 정의의 몸) 안과, 둘레 함수가 같은 이름을 제 것으로 묶은 자리는 뺀다."""
        for n, chain in self._loads:
            if n != name or (own is not None and any(c is own for c in chain)):
                continue
            if any(self.binds(c, name) for c in chain if not isinstance(c, ast.Lambda)):
                continue
            return True
        return False


class Reach:
    """한 판의 닿음 셈 — 그래프 · 파일마다의 정의 · 거슬러 싣는 쪽을 한 번씩만 짓는다."""

    def __init__(self, fld: Field, g: Graph):
        self.fld, self.g = fld, g
        self.loaders: dict[Path, list] = {}
        for ld in g.loads:
            self.loaders.setdefault(ld.dst, []).append(ld)
        self._defs: dict[Path, PyDefs | None] = {}
        self._unit_attrs: dict[Path, set[str]] = {}
        self.others = [(p, fld.read(p)) for p in fld.tree_files(OTHER_TEXT)]

    def defs(self, p: Path) -> PyDefs | None:
        """파일 하나의 정의 — 한 번만 읽고, 못 읽는 글이면 None."""
        if p not in self._defs:
            try:
                self._defs[p] = PyDefs(self.g.texts.get(p) or self.fld.read(p))
            except SyntaxError:
                self._defs[p] = None
        return self._defs[p]

    def kind_of(self, p: Path) -> str:
        """닿은 자리의 갈래 — 검사 파일이면 ``check``, 아니면 ``product``."""
        return "check" if self.fld.is_check(p) else "product"

    def unit_attrs(self, f: Path) -> set[str]:
        """같은 단위의 다른 파이썬 파일에 선 ``.이름`` — 오리 꼴로 넘겨 부르는 메서드(겉 · 손 객체)를 닿는다고 본다."""
        if f not in self._unit_attrs:
            got: set[str] = set()
            for q in self.g.py_all:
                if q != f and self.fld.owner(q) == self.fld.owner(f) and self.defs(q):
                    got |= self.defs(q).attrs
            self._unit_attrs[f] = got
        return self._unit_attrs[f]

    def used_through(self, f: Path, name: str, depth: int, seen: set) -> set[str]:
        """f 의 ``name`` 을 실어 쓰는 자리의 갈래 — {"product", "check"}. 다시 내주기만 하는 쪽은 세 다리까지 위로 따른다."""
        kinds: set[str] = set()
        for ld in self.loaders.get(f, []):
            if name not in ld.names or ld.src in seen:
                continue
            d = self.defs(ld.src) if ld.src.suffix == ".py" else None
            if d is None or d.reads(ld.local.get(name, name), None) or name in d.attrs:
                kinds.add(self.kind_of(ld.src))
            elif depth < 3:
                kinds |= self.used_through(ld.src, name, depth + 1, seen | {ld.src})
        return kinds

    def upstream(self, f: Path, depth: int = 2) -> set[Path]:
        """f 를 싣는 파일 — 거슬러 ``depth`` 다리까지, 그리고 f 의 모듈 이름을 문자열로 든 곁의 파일(이름으로 싣는 표)."""
        out, frontier = set(), {f}
        for _ in range(depth):
            frontier = {ld.src for x in frontier for ld in self.loaders.get(x, [])} - out
            out |= frontier
        for q in f.parent.glob("*.py"):
            dq = self.defs(q) if q != f else None
            if dq and f.stem in dq.all_strings:
                out.add(q)
        return out

    def method_hits(self, f: Path, d: PyDefs, name: str, node: ast.AST, ups: list[tuple[Path, PyDefs | None]]) -> set[str]:
        """메서드 ``name`` 이 닿는 갈래 — 제 몸 밖 · 같은 단위의 ``.name``, 싣는 쪽의 ``.name`` (파이썬 밖이면 글자로)."""
        hits = {"product"} if name in d.attrs_outside(node) or name in self.unit_attrs(f) else set()
        for u, du in ups:
            if (du and name in du.attrs) or (u.suffix != ".py" and re.search(rf"\.{name}\b", self.g.texts.get(u, ""))):
                hits.add(self.kind_of(u))
        return hits

    def name_hits(self, f: Path, d: PyDefs, name: str, kind: str, node: ast.AST, ups: list[tuple[Path, PyDefs | None]]) -> set[str]:
        """맨 위 이름 ``name`` 이 닿는 갈래 — 같은 파일의 읽기, 가져가 쓰는 쪽, 모듈째 실은 쪽의 ``모듈.name``."""
        hits = {"product"} if d.reads(name, node if kind in ("함수", "클래스") else None) else set()
        hits |= self.used_through(f, name, 0, {f})
        return hits | {self.kind_of(u) for u, du in ups if du and name in du.attrs}

    def string_hits(self, d: PyDefs, name: str, ups: list[tuple[Path, PyDefs | None]]) -> set[str]:
        """이름으로 찾는 문자열 · 지어 찾는 머리말이 ``name`` 에 닿는 갈래 — 같은 파일과 싣는 쪽."""
        def named(x: PyDefs) -> bool:
            return name in x.strings or any(name.startswith(p) for p in x.prefixes)
        return ({"product"} if named(d) else set()) | {self.kind_of(u) for u, du in ups if du and named(du)}

    def text_hit(self, f: Path, name: str) -> set[str]:
        """파이썬이 아닌 코드 · 설정 파일이 F 의 이름과 ``name`` 을 함께 대면 그 파일의 갈래 하나 — 없으면 빈 모음."""
        word = re.compile(rf"(?<![\w-]){re.escape(name)}(?![\w-])")
        return next(({self.kind_of(p)} for p, t in self.others if f.stem in t and word.search(t)), set())

    def python(self, f: Path) -> list[tuple[str, str, int, bool]]:
        """파이썬 파일 하나의 안 닿는 정의 — (이름, 갈래, 줄, 검사만 닿나). 갈래마다의 닿음을 차례로 모은다."""
        d = self.defs(f)
        if d is None:
            return []
        ups = [(u, self.defs(u) if u.suffix == ".py" else None) for u in self.upstream(f)]
        found = []
        for name, kind, line, node, cls in d.defs:
            hits = self.method_hits(f, d, name, node, ups) if kind == "메서드" else self.name_hits(f, d, name, kind, node, ups)
            hits |= self.string_hits(d, name, ups)
            if "product" not in hits:
                hits |= self.text_hit(f, name)
            if "product" not in hits:
                found.append((f"{cls + '.' if cls else ''}{name}", kind, line, "check" in hits))
        return found

    def shell_like(self, f: Path) -> list[tuple[str, str, int, bool]]:
        """sh · JS · PowerShell 파일 하나의 안 닿는 맨 위 함수 — 낱말 셈이다."""
        suffix = f.suffix
        lines = code_lines(self.fld.read(f), suffix)
        flags = re.I if suffix == ".ps1" else 0
        out = []
        pool = None
        for i, ln in enumerate(lines, 1):
            name = def_name(ln, suffix)
            if not name:
                continue
            word = re.compile(rf"(?<![\w$-]){re.escape(name)}(?![\w$-])", flags)
            body = [x for j, x in enumerate(lines, 1) if j != i and not x.lstrip().startswith(("module.exports", "exports."))]
            if any(word.search(x) for x in body):
                continue
            if suffix in (".js", ".mjs") and any(ld.dst == f and name in ld.names for ld in self.g.loads):
                continue
            if pool is None:
                pool = [(p, code_lines(t, p.suffix)) for p, t in self.g.texts.items() if p != f]
            users = [p for p, ls in pool if any(word.search(x) for x in ls)]
            if suffix in (".js", ".mjs"):
                users = [p for p in users if f.name in self.g.texts.get(p, "")]
            if users and not all(self.fld.is_check(p) for p in users):
                continue
            out.append((name, "함수", i, bool(users)))
        return out


def run(fld: Field) -> list[list[str]]:
    """안 닿는 정의 · 검사만 닿는 정의의 줄."""
    reach = Reach(fld, graph_of(fld))
    rows = []
    for f in fld.targets:
        if f == fld.unit_dir(fld.owner(f)) / HANDOUT:
            continue
        found = reach.python(f) if f.suffix == ".py" else reach.shell_like(f)
        rows += [["CHECK-ONLY" if by_check else "UNREACHED", f"{fld.rel(f)}:{line}", name, kind] for name, kind, line, by_check in found]
    return rows


CONTROLS = [
    Control("+ 맨 위 함수 orphan 은 아무도 안 부른다", "pos", row_with("UNREACHED", "tool.py", "orphan")),
    Control("+ 메서드 Box.never 는 아무도 안 부른다", "pos", row_with("UNREACHED", "tool.py", "Box.never")),
    Control("+ sh 함수 lonely 는 아무도 안 부른다", "pos", row_with("UNREACHED", "run.sh", "lonely")),
    Control("+ only_tested 는 검사 폴더의 파일만 부른다", "pos", row_with("CHECK-ONLY", "tool.py", "only_tested")),
    Control("+ 줄 주석 안의 lib/*.js 뒤에 선 JS 함수 stranded 도 본다(덩어리 주석으로 안 읽는다)", "pos", row_with("UNREACHED", "glob.js", "stranded")),
    Control("- 이름 표 · 속성 · 이어 부르기로 다 닿는 정의는 안 낸다", "neg", no_rows()),
]
