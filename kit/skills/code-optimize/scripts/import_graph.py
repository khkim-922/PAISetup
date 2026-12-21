"""마당의 코드 파일에서 싣기 그래프(누가 무엇을 싣고 어떤 이름을 가져가나)를 소스로 읽는다.

    graph = graph_of(field)      # 한 판에 한 번 짓고 그 판의 축이 함께 쓴다

한 줄의 싣기(``Load``)는 (싣는 파일, 실리는 파일, 줄, 가져간 이름들, 꼴) 이다. 싣는 쪽은 참조 나무 전체, 실리는 쪽도 참조 나무 전체다.
- 파이썬: ``import M`` · ``from M import a`` (함수 안의 것도) — M 은 그 파일(없으면 같은 폴더의 입구)이 ``sys.path`` 앞에 넣은 폴더 · 제
  폴더 · 글에 문자열로 선 단위 이름의 폴더에서 찾고, 끝으로 대상에 그 이름이 하나뿐이면, 아니면 참조 나무에 하나뿐이면 거기서 찾는다.
  ``import M`` 뒤의 ``M.x`` 는 가져간 이름 ``x`` 로 센다. 경로로 싣기(``.py`` 로 끝나는 문자열을 든 부름의 값을 받은 이름)는 그 파일로
  읽고 그 이름의 ``.x`` 를 센다. ``spec_from_file_location`` 의 자리 인자에 선 이름(맨 위 상수 ``HERE / BODY_FILE`` · 함수 안 변수
  ``path = HERE / BODY_FILE``)은 그 이름의 글로 풀고, 제 인자를 그 자리 인자로 넘기는 도우미(``def load(name, filename): …
  spec_from_file_location(name, HERE / filename)``)의 부름은 — 바로 부르든 값으로 넘겨 남이 뒤의 인자로 부르게 하든
  (``guarded(label, load, name, BODY)``) — 그 인자(글이거나 이름)가 대는 파일을 싣는 것으로 읽는다. 이름은 제 자리(맨 위 · 그 함수)에서
  한 번만 매인 것이고, 이 둘 밖의 부름에 선 이름은 안 푼다. 이름으로 싣는 손(이름에 ``load`` 가 든 부름 · ``import_module``)의 첫
  인자가 모듈 이름이면 싣기로 읽는다.
- JS: ``require('<상대 경로>')`` — 분해한 이름과 ``X.y`` 를 가져간 이름으로 센다.
- PowerShell · sh: 점 소싱(``.`` · ``source``) — 가져간 이름은 못 센다(함수가 전역에 풀린다).
- 띄우기(``run``): sh · PowerShell 이 해석기로 띄우는 스크립트 — 싣기가 아니라 고리를 보려고 둔다.
못 보는 것: 문자열을 지어 싣기, 프로세스로 띄우는 파이썬 · JS 의 부름, 참조 나무 밖의 파일을 싣는 것(셈에서 뺀다).
"""
from __future__ import annotations

import ast
import re
from dataclasses import dataclass, field
from pathlib import Path

from source_text import code_lines, is_hand
from sweep_base import CHECK_MARK, CODE_EXT, LOOSE, Field

MEMO_KEY = "import_graph"
LOADER_CALL = "spec_from_file_location"   # 파일 자리로 모듈을 싣는 표준 부름 — 상수 · 도우미 인자를 푸는 곳은 이 부름의 자리 인자뿐이다
LOCATION_ARG = (1, "location")             # 그 부름의 자리 인자 — (위치 차례, 이름)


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
        self.hands = {p for p in self.front if is_hand(p, self.texts[p])}
        for p, dirs in self.front.items():
            if dirs and p in self.hands:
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
        for lit in dict.fromkeys(re.findall(r"""["']([\w.-]+)["']""", text)):   # 글에 선 차례 — 같은 이름이 두 단위에 있으면 앞의 것
            if lit in self.units:
                base = self.field.unit_dir(lit)
                dirs += [d for d in base.rglob("*") if d.is_dir() and "__pycache__" not in d.parts] + [base]
        return dirs

    def resolve(self, path: Path, mod: str, named: list[Path]) -> Path | None:
        """파이썬이 싣는 차례를 흉내 낸다 — 그 파일(없으면 같은 폴더의 입구)이 ``sys.path`` 앞에 넣은 폴더 · 제 폴더 · 글에 선 단위
        폴더 · 대상에 하나뿐인 같은 이름 · 참조 나무에 하나뿐인 같은 이름. 입구의 폴더를 빌리는 것은 부품뿐이다 — 입구는 제
        프로세스에서 돌아 곁 입구가 세운 ``sys.path`` 를 안 물려받는다."""
        head = mod.split(".")[0]
        own = [d for d in self.front.get(path, []) if d != path.parent]
        borrowed = [] if path in self.hands else self.folder_front.get(path.parent, [])
        for d in (own if self.front.get(path) else borrowed):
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
        scopes = _scopes(syntax, _top_strings(syntax))
        alias: dict[str, Load] = {}
        inner = {id(n) for f in ast.walk(syntax) if isinstance(f, (ast.FunctionDef, ast.AsyncFunctionDef))
                 for n in ast.walk(f) if isinstance(n, (ast.Import, ast.ImportFrom, ast.Assign))}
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
                ld = self._path_load(path, node, scopes.get(id(node), {}))
                if ld:
                    ld.lazy = id(node) in inner
                    self.loads.append(ld)
                    if _location(node.value) is None:   # ``spec_from_file_location`` 이 낸 것은 모듈이 아니라 그 명세다
                        alias[node.targets[0].id] = ld
        by_call = self._by_name_loads(path, syntax, named, scopes)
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

    def _path_load(self, path: Path, node: ast.Assign, env: dict[str, list[str]]) -> Load | None:
        """경로로 싣기 — ``.py`` 로 끝나는 문자열을 든 부름의 값을 받은 이름을 그 파일로 읽는다. ``spec_from_file_location`` 의 자리
        인자에 선 이름은 그 줄에서 보이는 표(``env`` — ``_scopes``)의 글로 푼다 — 글에 파일이 이미 서 있으면(``dir.with_name('x.py')``)
        그 글이 파일이고, 이름이 든 파일은 바뀌기 전의 것이라 안 쓴다."""
        lits = [c.value for c in ast.walk(node.value) if isinstance(c, ast.Constant) and isinstance(c.value, str)]
        named = [s for call in ast.walk(node.value) if (where := _location(call)) is not None
                 for n in ast.walk(where) if isinstance(n, ast.Name) for s in env.get(n.id, ())]
        if not any(s.endswith(".py") for s in lits):
            lits += named
        files = [s for s in lits if s.endswith(".py")]
        dst = self._named_file(path, files[-1], [s for s in lits if s in self.units]) if files else None
        return Load(path, dst, node.lineno, kind="path") if dst else None

    def _named_file(self, path: Path, written: str, units: list[str]) -> Path | None:
        """글에 선 파일 경로의 끝 이름 하나를 자리로 — 같은 이름이 여럿이면 글에 선 단위 · 같은 폴더의 것을 고르고, 하나로 안 갈리거나
        저 자신이면 None."""
        want = written.rsplit("/", 1)[-1]
        pick = pick_file([p for p in self.py_all if p.name == want], units, path.parent)
        return pick[0] if len(pick) == 1 and pick[0] != path else None

    def _helper_loads(self, path: Path, syntax: ast.AST, scopes: dict[int, dict[str, list[str]]]) -> dict[int, Load]:
        """도우미 부름 → 그 싣기. 도우미는 제 인자를 ``spec_from_file_location`` 의 자리 인자로 넘기는 함수이고, 부름의 그 인자가 글이거나
        그 줄에서 보이는 이름(``_scopes``)이어서 ``.py`` 파일 하나를 댈 때만 싣기로 읽는다. 도우미를 값으로 넘기고 그 뒤에 도우미의
        인자를 잇는 부름(``guarded(label, load, name, BODY)`` — 받은 함수에 뒤의 인자를 넘겨 부르는 꼴)도 그 도우미의 부름으로 읽는다."""
        helpers = _loader_helpers(syntax)
        inner = {id(n) for f in ast.walk(syntax) if isinstance(f, (ast.FunctionDef, ast.AsyncFunctionDef))
                 for n in ast.walk(f) if isinstance(n, ast.Call)}
        out: dict[int, Load] = {}
        for node in ast.walk(syntax):
            call = _helper_call(node, helpers)
            if call is None:
                continue
            (at, key), args, keywords = call
            arg = args[at] if len(args) > at else next((k.value for k in keywords if k.arg == key), None)
            if isinstance(arg, ast.Constant) and isinstance(arg.value, str):
                lits = [arg.value]
            else:
                lits = scopes.get(id(node), {}).get(arg.id, []) if isinstance(arg, ast.Name) else []
            files = [s for s in lits if s.endswith(".py")]
            dst = self._named_file(path, files[0], []) if len(files) == 1 else None
            if not dst:
                continue
            # 글자 그대로의 파일 이름을 받아 대입한 부름은 경로로 싣기가 이미 같은 줄의 싣기로 읽었다 — 그것을 쓴다
            ld = next((x for x in self.loads if x.src == path and x.dst == dst and x.line == node.lineno), None)
            if ld is None:
                ld = Load(path, dst, node.lineno, kind="path", lazy=id(node) in inner)
                self.loads.append(ld)
            out[id(node)] = ld
        return out

    def _by_name_loads(self, path: Path, syntax: ast.AST, named: list[Path],
                       scopes: dict[int, dict[str, list[str]]]) -> dict[int, Load]:
        """이름으로 싣는 손의 부름과 경로를 받는 도우미의 부름 → 그 싣기. 실은 모듈을 그대로 돌려주는 함수(``def reader(): return
        load("x")``)의 부름도 든다."""
        by_call = self._helper_loads(path, syntax, scopes)
        for node in ast.walk(syntax):
            if id(node) in by_call or not (isinstance(node, ast.Call) and node.args and isinstance(node.args[0], ast.Constant)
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


def _top_strings(syntax: ast.Module) -> dict[str, list[str]]:
    """맨 위 대입으로 매인 이름 → 그 값 식에 선 글들. 값 식이 ``.py`` 글을 꼭 하나 들고, 글 어디서도(맨 위 ``if`` · 함수의 ``global`` ·
    ``+=``) ``.py`` 글을 든 값으로 다시 매이지 않을 때만 든다 — 다른 파일 이름으로 다시 매이면 어느 파일인지 몰라 뺀다. 인자 · 셈으로
    다시 매는 것(``--adapter`` 같은 바꿔 끼우기)은 그대로 둔다 — 평소에 실리는 것은 맨 위의 그 파일이다. 값이 부름인 이름도 뺀다 — 그
    대입은 경로로 싣기가 제 줄에서 이미 싣기로 읽어, 다시 풀면 같은 싣기가 두 줄로 선다."""
    stores: dict[str, int] = {}
    for n in ast.walk(syntax):
        if isinstance(n, (ast.Assign, ast.AnnAssign, ast.AugAssign)) and n.value is not None \
                and any(isinstance(c, ast.Constant) and isinstance(c.value, str) and c.value.endswith(".py") for c in ast.walk(n.value)):
            for t in (n.targets if isinstance(n, ast.Assign) else [n.target]):
                if isinstance(t, ast.Name):
                    stores[t.id] = stores.get(t.id, 0) + 1
    out: dict[str, list[str]] = {}
    for st in syntax.body:
        tgt = st.targets[0] if isinstance(st, ast.Assign) and len(st.targets) == 1 else getattr(st, "target", None)
        value = getattr(st, "value", None)
        if not (isinstance(st, (ast.Assign, ast.AnnAssign)) and isinstance(tgt, ast.Name) and value is not None
                and not isinstance(value, ast.Call) and stores.get(tgt.id) == 1):
            continue
        lits = [c.value for c in ast.walk(value) if isinstance(c, ast.Constant) and isinstance(c.value, str)]
        if sum(x.endswith(".py") for x in lits) == 1:
            out[tgt.id] = lits
    return out


FUNC = (ast.FunctionDef, ast.AsyncFunctionDef)


def _scopes(syntax: ast.Module, consts: dict[str, list[str]]) -> dict[int, dict[str, list[str]]]:
    """노드(``id``) → 그 자리에서 보이는 이름 → 글 표. 맨 위는 맨 위 상수(``consts``)이고, 함수 안은 바깥 표에서 그 함수가 매는 이름을
    빼고 그 함수의 경로 변수(``_local_env``)를 더한 것이다 — 안쪽 함수는 바깥 함수의 표를 물려받는다."""
    out: dict[int, dict[str, list[str]]] = {}

    def visit(owner: ast.AST, env: dict[str, list[str]]) -> None:
        nodes = list(_own_nodes(owner))
        for n in nodes:
            out[id(n)] = env
        for f in nodes:
            if isinstance(f, FUNC):
                visit(f, _local_env(f, env))
    visit(syntax, consts)
    return out


def _own_nodes(owner: ast.AST):
    """``owner`` 아래 노드들 — 안쪽 함수 노드는 들되 그 속(제 표를 갖는 자리)은 안 든다."""
    stack = list(ast.iter_child_nodes(owner))
    while stack:
        n = stack.pop()
        yield n
        if not isinstance(n, FUNC):
            stack.extend(ast.iter_child_nodes(n))


def _local_env(f: ast.AST, outer: dict[str, list[str]]) -> dict[str, list[str]]:
    """함수 하나에서 보이는 표 — 바깥 표에서 그 함수의 인자 · 매는 이름을 빼고, 그 함수 안에서 한 번만 매인 경로 변수를 더한다. 경로
    변수는 값 식의 글과 값 식에 선 이름(바깥 표 · 앞서 매인 경로 변수)의 글이 ``.py`` 파일 하나만 댈 때 선다 — 둘 넘게 매이거나 두
    파일을 대면 어느 파일인지 몰라 뺀다. 값을 제 줄에서 이미 싣기로 읽는 대입(``_read_on_own_line``)도 뺀다 — 다시 풀면 같은 싣기가
    두 줄로 선다."""
    a = f.args
    params = {x.arg for x in [*a.posonlyargs, *a.args, *a.kwonlyargs, *filter(None, [a.vararg, a.kwarg])]}
    nodes = list(_own_nodes(f))
    stores: dict[str, int] = {}
    for n in nodes:
        if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Store):
            stores[n.id] = stores.get(n.id, 0) + 1
    env = {k: v for k, v in outer.items() if k not in params and k not in stores}
    binds = sorted((n for n in nodes if isinstance(n, ast.Assign) and len(n.targets) == 1 and isinstance(n.targets[0], ast.Name)),
                   key=lambda n: (n.lineno, n.col_offset))
    for st in binds:
        name = st.targets[0].id
        if name in params or stores.get(name) != 1 or _read_on_own_line(st.value):
            continue
        lits = [c.value for c in ast.walk(st.value) if isinstance(c, ast.Constant) and isinstance(c.value, str)]
        lits += [s for n in ast.walk(st.value) if isinstance(n, ast.Name) for s in env.get(n.id, ())]
        lits = list(dict.fromkeys(lits))
        if sum(x.endswith(".py") for x in lits) == 1:
            env[name] = lits
    return env


def _read_on_own_line(value: ast.AST) -> bool:
    """경로로 싣기(``_path_load``)가 그 대입의 줄에서 이미 싣기로 읽는 값인가 — ``.py`` 글을 들거나 ``spec_from_file_location`` 을 부르는 부름."""
    return isinstance(value, ast.Call) and any(
        (isinstance(c, ast.Constant) and isinstance(c.value, str) and c.value.endswith(".py")) or _location(c) is not None
        for c in ast.walk(value))


def _helper_call(node: ast.AST, helpers: dict[str, tuple[int, str]]) -> tuple[tuple[int, str], list, list] | None:
    """도우미 부름이면 (도우미의 인자 자리, 도우미가 받는 위치 인자들, 이름 인자들). 도우미를 바로 부르거나, 도우미를 위치 인자로 넘기고
    그 뒤에 도우미의 인자를 이어 넘기는 부름이다 — 뒤의 꼴에서 이름 인자는 넘겨 받는 쪽의 것이라 안 센다."""
    if not isinstance(node, ast.Call):
        return None
    if isinstance(node.func, ast.Name) and node.func.id in helpers:
        return helpers[node.func.id], node.args, node.keywords
    at = next((i for i, a in enumerate(node.args) if isinstance(a, ast.Name) and a.id in helpers), None)
    return (helpers[node.args[at].id], node.args[at + 1:], []) if at is not None else None


def _location(node: ast.AST) -> ast.AST | None:
    """``spec_from_file_location`` 부름의 자리 인자 — 그 부름이 아니거나 자리 인자가 없으면 None."""
    if not isinstance(node, ast.Call):
        return None
    fn = node.func.id if isinstance(node.func, ast.Name) else getattr(node.func, "attr", "")
    if fn != LOADER_CALL:
        return None
    at, key = LOCATION_ARG
    return node.args[at] if len(node.args) > at else next((k.value for k in node.keywords if k.arg == key), None)


def _loader_helpers(syntax: ast.AST) -> dict[str, tuple[int, str]]:
    """제 위치 인자 하나를 ``spec_from_file_location`` 의 자리 인자 식에 넣는 함수 → (그 인자의 차례, 이름)."""
    out: dict[str, tuple[int, str]] = {}
    for f in ast.walk(syntax):
        if not isinstance(f, (ast.FunctionDef, ast.AsyncFunctionDef)):
            continue
        params = [a.arg for a in [*f.args.posonlyargs, *f.args.args]]
        used = {n.id for c in ast.walk(f) for n in ast.walk(_location(c) or ast.Pass()) if isinstance(n, ast.Name)}
        hit = next((i for i, p in enumerate(params) if p in used), None)
        if hit is not None:
            out[f.name] = (hit, params[hit])
    return out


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


def eval_path(node: ast.AST, env: dict[str, object], here: Path, home: Path | None = None) -> object:
    """맨 위 줄의 경로 식을 어림으로 셈한다 — ``Path(__file__)`` · ``.parent`` · ``.parents[n]`` · ``/`` · ``str()`` · ``os.path.*``. 모르면 None.
    ``home`` 을 주면 ``Path.home()`` 을 그것으로, ``expanduser(글)`` 을 그 글 그대로 읽는다(``~`` 를 안 푼다) — 안 주면 둘 다 모른다."""
    if isinstance(node, ast.Constant) and isinstance(node.value, str):
        return node.value
    if isinstance(node, ast.Name):
        return here if node.id == "__file__" else env.get(node.id)
    if isinstance(node, ast.IfExp):  # 인자를 안 준 판(대개 else 갈래)이 먼저고, 그것을 모르면 다른 갈래
        alt = eval_path(node.orelse, env, here, home)
        return alt if alt is not None else eval_path(node.body, env, here, home)
    if isinstance(node, ast.Attribute):
        base = eval_path(node.value, env, here, home)
        if isinstance(base, Path) and node.attr == "parent":
            return base.parent
        return base if isinstance(base, Path) and node.attr in ("resolve", "absolute") else None
    if isinstance(node, ast.Subscript) and isinstance(node.value, ast.Attribute) and node.value.attr == "parents":
        base = eval_path(node.value.value, env, here, home)
        idx = node.slice.value if isinstance(node.slice, ast.Constant) else None
        return base.parents[idx] if isinstance(base, Path) and isinstance(idx, int) and idx < len(base.parents) else None
    if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Div):
        a, b = eval_path(node.left, env, here, home), eval_path(node.right, env, here, home)
        return a / b if isinstance(a, Path) and isinstance(b, (str, Path)) else None
    if isinstance(node, ast.Call):
        fn = node.func.id if isinstance(node.func, ast.Name) else getattr(node.func, "attr", "")
        args = [eval_path(a, env, here, home) for a in node.args]
        if home is not None and fn == "home" and not node.args:
            return home
        if home is not None and fn == "expanduser" and isinstance(node.func, ast.Attribute) and not node.args:
            return eval_path(node.func.value, env, here, home)
        if home is not None and fn == "expanduser" and args and args[0] is not None:
            return args[0]
        if fn in ("Path", "PurePath") and args and args[0] is not None:
            return Path(args[0])
        if fn in ("resolve", "absolute") and isinstance(node.func, ast.Attribute):
            return eval_path(node.func.value, env, here, home)
        if fn in ("str", "abspath", "realpath", "fspath") and args:
            return args[0]
        if fn == "dirname" and args and args[0] is not None:
            return Path(args[0]).parent
        if fn == "join" and args and all(a is not None for a in args):
            return Path(*[str(a) for a in args])
    return None


def front_dirs(path: Path, text: str) -> list[Path]:
    """그 파일이 맨 위에서 ``sys.path`` 에 넣는 폴더들 — ``insert(0, …)`` · ``sys.path[:0] = [...]`` (맨 위 ``for`` 의 원소도) · ``append(…)``."""
    try:
        syntax = ast.parse(text)
    except SyntaxError:
        return []
    env: dict[str, object] = {}
    out: list[Path] = []

    def put(expr: ast.AST) -> None:
        v = eval_path(expr, env, path)
        if v is not None:
            d = Path(v).resolve() if not isinstance(v, Path) else v.resolve()
            if d not in out:
                out.append(d)

    def visit(stmts: list[ast.stmt]) -> None:
        for st in stmts:
            if isinstance(st, ast.Assign) and len(st.targets) == 1 and isinstance(st.targets[0], ast.Name):
                env[st.targets[0].id] = eval_path(st.value, env, path)
            elif isinstance(st, ast.Assign) and isinstance(st.targets[0], ast.Subscript) and ast.unparse(st.targets[0].value) == "sys.path" \
                    and isinstance(st.value, (ast.List, ast.Tuple)):
                for e in st.value.elts:
                    put(e)
            elif isinstance(st, ast.Expr) and isinstance(st.value, ast.Call) and ast.unparse(st.value.func) == "sys.path.insert" \
                    and len(st.value.args) == 2:
                put(st.value.args[1])
            elif isinstance(st, ast.Expr) and isinstance(st.value, ast.Call) and ast.unparse(st.value.func) == "sys.path.append" \
                    and len(st.value.args) == 1:
                put(st.value.args[0])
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
