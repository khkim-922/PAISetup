"""마당의 코드 파일에서 싣기 그래프(누가 무엇을 싣고 어떤 이름을 가져가나)를 소스로 읽는다.

    graph = graph_of(field)      # 한 판에 한 번 짓고 그 판의 축이 함께 쓴다

한 줄의 싣기(``Load``)는 (싣는 파일, 실리는 파일, 줄, 가져간 이름들, 꼴) 이다. 싣는 쪽은 참조 나무 전체, 실리는 쪽도 참조 나무 전체다.
- 파이썬: ``import M`` · ``from M import a`` (함수 안의 것도) — M 은 그 파일(없으면 같은 폴더의 입구)이 ``sys.path`` 앞에 넣은 폴더 · 제
  폴더 · 글에 문자열로 선 단위 이름의 폴더에서 찾고, 끝으로 대상에 그 이름이 하나뿐이면, 아니면 참조 나무에 하나뿐이면 거기서 찾는다.
  ``import M`` 뒤의 ``M.x`` 는 가져간 이름 ``x`` 로 센다. 경로로 싣기(``.py`` 로 끝나는 문자열을 든 부름의 값을 받은 이름)는 그 파일로
  읽고 그 이름의 ``.x`` 를 센다. 이름으로 싣는 손(이름에 ``load`` 가 든 부름 · ``import_module``)의 첫 인자가 모듈 이름이면 싣기로 읽는다.
- JS: ``require('<상대 경로>')`` — 분해한 이름과 ``X.y`` 를 가져간 이름으로 센다.
- PowerShell · sh: 점 소싱(``.`` · ``source``) — 가져간 이름은 못 센다(함수가 전역에 풀린다).
- 띄우기(``run``): sh · PowerShell 이 해석기로 띄우는 스크립트 — 싣기가 아니라 고리를 보려고 둔다.
못 보는 것: 문자열을 지어 싣기 · 변수에 든 경로, 프로세스로 띄우는 파이썬 · JS 의 부름, 참조 나무 밖의 파일을 싣는 것(셈에서 뺀다).
"""
from __future__ import annotations

import ast
import re
from dataclasses import dataclass, field
from pathlib import Path

from source_text import code_lines, is_hand
from sweep_base import CHECK_MARK, CODE_EXT, LOOSE, Field

MEMO_KEY = "import_graph"


@dataclass
class Load:
    """싣기 한 줄 — 싣는 파일 · 실리는 파일 · 줄 · 가져간 이름 · 꼴(import · path · by-name · require · dot · run) · 함수 안인가 ·
    가져간 이름 → 싣는 파일 안의 이름(``as`` 로 바꾼 것)."""
    src: Path
    dst: Path
    line: int
    names: set[str] = field(default_factory=set)
    kind: str = "import"
    lazy: bool = False
    local: dict[str, str] = field(default_factory=dict)

    def names_cell(self) -> str:
        """가져간 이름 칸 — 이름을 차례로 잇고, 이름 없이 모듈째 실었으면 그렇다고."""
        return ",".join(sorted(self.names)) or "(모듈째)"


def pick_file(cands: list[Path], units: list[str], here: Path) -> list[Path]:
    """같은 이름의 파일 가운데 가리킨 것 — 글에 선 단위 이름이 경로에 든 것, 없으면 ``here`` 와 같은 폴더의 것, 없으면 다."""
    return [p for p in cands if any(u in p.parts for u in units)] or [p for p in cands if p.parent == here] or cands


def graph_of(fld: Field) -> "Graph":
    """그 마당의 싣기 그래프 — 처음 부를 때 짓고 마당의 ``memo`` 에 둔다."""
    if MEMO_KEY not in fld.memo:
        fld.memo[MEMO_KEY] = Graph(fld)
    return fld.memo[MEMO_KEY]


class Graph:
    """참조 나무의 싣기 전부 — ``loads`` 와, 짓는 데 읽은 코드 글(``texts``) · 파이썬 파일(``py_all``)."""

    def __init__(self, fld: Field):
        self.field = fld
        self.targets = fld.targets
        self.py_all = fld.tree_files((".py",))
        self.code_files = fld.tree_files(CODE_EXT)
        self.units = {u for u in fld.units if u != LOOSE}
        self.texts = {p: fld.read(p) for p in self.code_files}
        self.by_stem: dict[str, list[Path]] = {}
        for p in self.py_all:
            self.by_stem.setdefault(p.stem, []).append(p)
        self.target_set = set(self.targets)
        self.loads: list[Load] = []
        self.front = {p: front_dirs(p, self.texts[p]) for p in self.code_files if p.suffix == ".py"}
        self.folder_front: dict[Path, list[Path]] = {}
        for p, dirs in self.front.items():
            if dirs and is_hand(p, self.texts[p]):
                lst = self.folder_front.setdefault(p.parent, [])
                lst += [d for d in dirs if d != p.parent and d not in lst]
        for p in self.code_files:
            text = self.texts[p]
            if p.suffix == ".py":
                self._python(p, text)
            elif p.suffix in (".js", ".mjs"):
                self._js(p, text)
            elif p.suffix == ".ps1":
                self._dot(p, text, r"^\s*\.\s+.*?([\w.-]+\.ps1)")
            else:
                self._dot(p, text, r"^\s*(?:\.|source)\s+.*?([\w.-]+\.sh)\b")
            if p.suffix in (".sh", ".ps1"):
                self._runs(p, text)
        # 참조 나무 밖을 가리키는 싣기(형제 저장소를 sys.path 에 얹는 꼴 · 나무를 벗어나는 require)는 자리를 못 댄다 — 셈에서 뺀다
        self.loads = [ld for ld in self.loads if ld.dst.is_relative_to(fld.refs)]

    def crossing(self, ld: Load) -> bool:
        """단위를 넘는 싣기인가 — 실리는 쪽이 대상이고, 띄우기가 아니고, 싣는 쪽이 그 단위도 그 단위의 검사도 아니다."""
        dst = self.field.owner(ld.dst)
        return ld.kind != "run" and ld.dst in self.target_set and self.field.owner(ld.src) not in (dst, dst + CHECK_MARK)

    # ── 파이썬 ──
    def _named_dirs(self, text: str) -> list[Path]:
        """글에 문자열로 선 단위 이름의 폴더들 — 형제 단위의 모듈을 경로를 지어 싣는 꼴을 따른다."""
        dirs = []
        for lit in set(re.findall(r"""["']([\w.-]+)["']""", text)):
            if lit in self.units:
                base = self.field.unit_dir(lit)
                dirs += [d for d in base.rglob("*") if d.is_dir() and "__pycache__" not in d.parts] + [base]
        return dirs

    def resolve(self, path: Path, mod: str, named: list[Path]) -> Path | None:
        """파이썬이 싣는 차례를 흉내 낸다 — 그 파일(없으면 같은 폴더의 입구)이 ``sys.path`` 앞에 넣은 폴더 · 제 폴더 · 글에 선 단위
        폴더 · 대상에 하나뿐인 같은 이름 · 참조 나무에 하나뿐인 같은 이름."""
        head = mod.split(".")[0]
        own = [d for d in self.front.get(path, []) if d != path.parent]
        for d in (own if self.front.get(path) else self.folder_front.get(path.parent, [])):
            cand = d / f"{head}.py"
            if cand.is_file():
                return cand
        local = path.parent / f"{head}.py"
        if local.is_file():
            return local
        for d in named:
            cand = d / f"{head}.py"
            if cand.is_file():
                return cand
        cands = self.by_stem.get(head, [])
        inside = [c for c in cands if c in self.target_set]
        if len(inside) == 1:
            return inside[0]
        return cands[0] if len(cands) == 1 else None

    def _python(self, path: Path, text: str) -> None:
        """파이썬 파일 하나의 싣기 — ``import`` · 경로로 싣기 · 이름으로 싣기와, 그 이름에 붙은 ``.x`` 를 가져간 이름으로 센다."""
        try:
            syntax = ast.parse(text)
        except SyntaxError:
            return
        named = self._named_dirs(text)
        alias: dict[str, Load] = {}
        inner = {id(n) for f in ast.walk(syntax) if isinstance(f, (ast.FunctionDef, ast.AsyncFunctionDef))
                 for n in ast.walk(f) if isinstance(n, (ast.Import, ast.ImportFrom))}
        for node in ast.walk(syntax):
            if isinstance(node, ast.Import):
                for a in node.names:
                    dst = self.resolve(path, a.name, named)
                    if dst and dst != path:
                        ld = Load(path, dst, node.lineno, lazy=id(node) in inner)
                        self.loads.append(ld)
                        alias[a.asname or a.name.split(".")[0]] = ld
            elif isinstance(node, ast.ImportFrom) and node.module and node.level == 0:
                dst = self.resolve(path, node.module, named)
                if dst and dst != path:
                    self.loads.append(Load(path, dst, node.lineno, {a.name for a in node.names}, lazy=id(node) in inner,
                                           local={a.name: a.asname for a in node.names if a.asname}))
            elif isinstance(node, ast.Assign) and isinstance(node.value, ast.Call) and len(node.targets) == 1 \
                    and isinstance(node.targets[0], ast.Name):
                ld = self._path_load(path, node)
                if ld:
                    self.loads.append(ld)
                    alias[node.targets[0].id] = ld
        by_call = self._by_name_loads(path, syntax, named)
        for node in ast.walk(syntax):
            if isinstance(node, ast.Assign) and id(node.value) in by_call and isinstance(node.targets[0], ast.Name):
                alias[node.targets[0].id] = by_call[id(node.value)]
        shadowed = _shadowed_uses(syntax, {id(n.targets[0]) for n in ast.walk(syntax)
                                           if isinstance(n, ast.Assign) and isinstance(n.targets[0], ast.Name)
                                           and (n.targets[0].id in alias or id(n.value) in by_call)})
        for node in ast.walk(syntax):
            if isinstance(node, ast.Attribute) and isinstance(node.value, ast.Name) and node.value.id in alias \
                    and id(node.value) not in shadowed:
                alias[node.value.id].names.add(node.attr)
            elif isinstance(node, ast.Attribute) and id(node.value) in by_call:
                by_call[id(node.value)].names.add(node.attr)

    def _path_load(self, path: Path, node: ast.Assign) -> Load | None:
        """경로로 싣기 — ``.py`` 로 끝나는 문자열을 든 부름의 값을 받은 이름을 그 파일로 읽는다(같은 이름이 여럿이면 글에 선 단위 ·
        같은 폴더의 것을 고른다)."""
        lits = [c.value for c in ast.walk(node.value) if isinstance(c, ast.Constant) and isinstance(c.value, str)]
        files = [s for s in lits if s.endswith(".py")]
        if not files:
            return None
        want = files[-1].rsplit("/", 1)[-1]
        pool = [p for p in self.py_all if p.name == want]
        pick = pick_file(pool, [s for s in lits if s in self.units], path.parent)
        return Load(path, pick[0], node.lineno, kind="path") if len(pick) == 1 and pick[0] != path else None

    def _by_name_loads(self, path: Path, syntax: ast.AST, named: list[Path]) -> dict[int, Load]:
        """이름으로 싣는 손의 부름 → 그 싣기. 실은 모듈을 그대로 돌려주는 함수(``def reader(): return load("x")``)의 부름도 든다."""
        by_call: dict[int, Load] = {}
        for node in ast.walk(syntax):
            if not (isinstance(node, ast.Call) and node.args and isinstance(node.args[0], ast.Constant)
                    and isinstance(node.args[0].value, str)):
                continue
            fname = node.func.id if isinstance(node.func, ast.Name) else getattr(node.func, "attr", "")
            if "load" not in fname.lower() and fname != "import_module":
                continue
            dst = self.resolve(path, node.args[0].value, named) if re.fullmatch(r"\w+", node.args[0].value) else None
            if dst and dst != path and not any(x.src == path and x.dst == dst and x.line == node.lineno for x in self.loads):
                ld = Load(path, dst, node.lineno, kind="by-name")
                self.loads.append(ld)
                by_call[id(node)] = ld
        wrap: dict[str, Load] = {}
        for f in ast.walk(syntax):
            if isinstance(f, (ast.FunctionDef, ast.AsyncFunctionDef)):
                for r in ast.walk(f):
                    if isinstance(r, ast.Return) and r.value is not None and id(r.value) in by_call:
                        wrap[f.name] = by_call[id(r.value)]
        for node in ast.walk(syntax):
            if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id in wrap:
                by_call.setdefault(id(node), wrap[node.func.id])
        return by_call

    # ── JS ──
    def _js(self, path: Path, text: str) -> None:
        """JS 파일 하나의 ``require`` — 분해한 이름 · ``X.y`` 를 가져간 이름으로 센다."""
        for m in re.finditer(r"""^(?!\s*//)(.*?)require\(\s*['"](\.{1,2}/[^'"]+)['"]\s*\)""", text, re.M):
            dst = (path.parent / m.group(2)).resolve()
            if not dst.is_file():
                continue
            ld = Load(path, dst, text.count("\n", 0, m.start()) + 1, kind="require")
            head = m.group(1)
            dm = re.search(r"\{([^}]*)\}\s*=\s*$", head, re.S)
            if dm:
                ld.names = {x.split(":")[0].strip() for x in dm.group(1).split(",") if x.strip()}
            else:
                vm = re.search(r"(?:const|let|var)\s+(\w+)\s*=\s*$", head)
                if vm:
                    ld.names = set(re.findall(rf"\b{vm.group(1)}\.(\w+)", text))
            self.loads.append(ld)
        # 여러 줄에 걸친 분해 꼴: const {\n a,\n b } = require('./x')
        for m in re.finditer(r"""(?:const|let|var)\s*\{([^}]*)\}\s*=\s*require\(\s*['"](\.{1,2}/[^'"]+)['"]\s*\)""", text, re.S):
            if "\n" not in m.group(1):
                continue
            dst = (path.parent / m.group(2)).resolve()
            if dst.is_file():
                names = {x.split(":")[0].strip() for x in m.group(1).split(",") if x.strip()}
                self.loads = [ld for ld in self.loads if not (ld.src == path and ld.dst == dst)]
                self.loads.append(Load(path, dst, text.count("\n", 0, m.start()) + 1, names, "require"))

    # ── PowerShell · sh ──
    def _runs(self, path: Path, text: str) -> None:
        """sh · PowerShell 이 해석기로 띄우는 스크립트 — 꼴 ``run``. 같은 폴더의 것을 먼저, 없으면 참조 나무에 하나뿐인 같은 이름. 주석은
        안 본다."""
        pat = re.compile(r"\b(?:sh|bash|python3?|py|node|pwsh|powershell(?:\.exe)?)\b[^\n#|;]*?([\w.-]+\.(?:sh|py|js|mjs|ps1))\b")
        for i, ln in enumerate(code_lines(text, path.suffix), 1):
            for m in pat.finditer(ln):
                dst = self._by_file_name(path, m.group(1))
                if dst:
                    self.loads.append(Load(path, dst, i, kind="run"))

    def _dot(self, path: Path, text: str, pattern: str) -> None:
        """점 소싱 — 주석 밖의 줄마다 ``pattern`` 을 대고, 첫 묶음이 실리는 파일 이름이다."""
        for i, ln in enumerate(code_lines(text, path.suffix), 1):
            m = re.match(pattern, ln)
            dst = self._by_file_name(path, m.group(1)) if m else None
            if dst:
                self.loads.append(Load(path, dst, i, kind="dot"))

    def _by_file_name(self, path: Path, name: str) -> Path | None:
        """파일 이름 하나를 자리로 — 같은 폴더의 것, 없으면 참조 나무에 하나뿐인 같은 이름. 저 자신이면 None."""
        dst = path.parent / name
        if not dst.is_file():
            hits = [p for p in self.code_files if p.name == name]
            if len(hits) != 1:
                return None
            dst = hits[0]
        return dst if dst != path else None


def _shadowed_uses(syntax: ast.AST, loads: set[int]) -> set[int]:
    """함수 안에서 모듈 이름과 같은 이름이 값으로 묶였을 때 그 이름의 읽기 자리(``Name`` 의 id) — 그 ``.x`` 는 모듈의 이름이 아니라 지역
    값의 속성이다. 값으로 묶임은 대입과 타입을 단 인자(``work: Work``)다 — 타입 없는 인자는 모듈을 넘겨 받는 자리일 수 있어 뺀다.
    ``loads`` 는 모듈을 받는 대입(싣기 줄)의 대상 자리로, 묶임에서 뺀다."""
    out: set[int] = set()
    for f in ast.walk(syntax):
        if not isinstance(f, (ast.FunctionDef, ast.AsyncFunctionDef)):
            continue
        a = f.args
        bound = {x.arg for x in [*a.posonlyargs, *a.args, *a.kwonlyargs, *filter(None, [a.vararg, a.kwarg])] if x.annotation}
        bound |= {n.id for n in ast.walk(f) if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Store) and id(n) not in loads}
        out |= {id(n) for n in ast.walk(f) if isinstance(n, ast.Name) and n.id in bound}
    return out


def _eval_path(node: ast.AST, env: dict[str, object], here: Path) -> object:
    """맨 위 줄의 경로 식을 어림으로 셈한다 — ``Path(__file__)`` · ``.parent`` · ``.parents[n]`` · ``/`` · ``str()`` · ``os.path.*``. 모르면 None."""
    if isinstance(node, ast.Constant) and isinstance(node.value, str):
        return node.value
    if isinstance(node, ast.Name):
        return here if node.id == "__file__" else env.get(node.id)
    if isinstance(node, ast.Attribute):
        base = _eval_path(node.value, env, here)
        if isinstance(base, Path) and node.attr == "parent":
            return base.parent
        return base if isinstance(base, Path) and node.attr in ("resolve", "absolute") else None
    if isinstance(node, ast.Subscript) and isinstance(node.value, ast.Attribute) and node.value.attr == "parents":
        base = _eval_path(node.value.value, env, here)
        idx = node.slice.value if isinstance(node.slice, ast.Constant) else None
        return base.parents[idx] if isinstance(base, Path) and isinstance(idx, int) and idx < len(base.parents) else None
    if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Div):
        a, b = _eval_path(node.left, env, here), _eval_path(node.right, env, here)
        return a / b if isinstance(a, Path) and isinstance(b, (str, Path)) else None
    if isinstance(node, ast.Call):
        fn = node.func.id if isinstance(node.func, ast.Name) else getattr(node.func, "attr", "")
        args = [_eval_path(a, env, here) for a in node.args]
        if fn in ("Path", "PurePath") and args and args[0] is not None:
            return Path(args[0])
        if fn in ("resolve", "absolute") and isinstance(node.func, ast.Attribute):
            return _eval_path(node.func.value, env, here)
        if fn in ("str", "abspath", "realpath", "fspath") and args:
            return args[0]
        if fn == "dirname" and args and args[0] is not None:
            return Path(args[0]).parent
        if fn == "join" and args and all(a is not None for a in args):
            return Path(*[str(a) for a in args])
    return None


def front_dirs(path: Path, text: str) -> list[Path]:
    """그 파일이 맨 위에서 ``sys.path`` 앞에 넣는 폴더들 — ``insert(0, …)`` · ``sys.path[:0] = [...]`` (맨 위 ``for`` 의 원소도)."""
    try:
        syntax = ast.parse(text)
    except SyntaxError:
        return []
    env: dict[str, object] = {}
    out: list[Path] = []

    def put(expr: ast.AST) -> None:
        v = _eval_path(expr, env, path)
        if v is not None:
            d = Path(v).resolve() if not isinstance(v, Path) else v.resolve()
            if d not in out:
                out.append(d)

    def visit(stmts: list[ast.stmt]) -> None:
        for st in stmts:
            if isinstance(st, ast.Assign) and len(st.targets) == 1 and isinstance(st.targets[0], ast.Name):
                env[st.targets[0].id] = _eval_path(st.value, env, path)
            elif isinstance(st, ast.Assign) and isinstance(st.targets[0], ast.Subscript) and ast.unparse(st.targets[0].value) == "sys.path" \
                    and isinstance(st.value, (ast.List, ast.Tuple)):
                for e in st.value.elts:
                    put(e)
            elif isinstance(st, ast.Expr) and isinstance(st.value, ast.Call) and ast.unparse(st.value.func) == "sys.path.insert" \
                    and len(st.value.args) == 2:
                put(st.value.args[1])
            elif isinstance(st, ast.For) and isinstance(st.target, ast.Name) and isinstance(st.iter, (ast.Tuple, ast.List)):
                if any(isinstance(n, ast.Call) and ast.unparse(n.func) == "sys.path.insert" for n in ast.walk(st)):
                    for e in st.iter.elts:
                        put(e)
            elif isinstance(st, (ast.If, ast.Try)):
                visit(st.body)
                if isinstance(st, ast.Try):
                    for h in st.handlers:
                        visit(h.body)
                visit(st.orelse)
    visit(syntax.body)
    return out
