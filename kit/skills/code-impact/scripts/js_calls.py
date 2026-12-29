"""자바스크립트 · HTML 에서 부른 이름이 어느 함수를 가리키는지 페이지에 함께 실린 스크립트를 보고 정하고, 화면 검사가 부르는 이름과 fetch 의 경로가 닿는 서버 함수까지 잇는다 — 하나로 못 정하면 잇지 않고, 소스를 읽어 주는 것은 `js_reader`
다.

채움 손(``graph_fill.py``)이 부른다. 읽기는 graphify 의 환경(``tree_sitter`` · ``tree_sitter_javascript``)에서 돈다 — 판은 곁의
``graph.sh`` 의 ``VERSION`` 한 자리를 읽는다.

이름 고르기 — 이름은 이 차례로 한 정의에 닿을 때만 잇는다(같은 이름의 남의 함수를 이름만으로 잇지 않는다):
  1. 고전 스크립트(import · export 가 없는 .js · HTML 안쪽 `<script>`)는 페이지 하나의 전역을 함께 쓴다 — 페이지는 HTML 하나가
     `<script src>`(모듈이 아닌 것) 로 싣는 파일들과 그 HTML 의 안쪽 `<script>` 들이다. 안쪽 자리(매개변수 · 지역 이름 · 안쪽 함수 ·
     catch · for 의 묶음)가 묶지 않은 이름은 그 페이지의 맨 위 이름(function · class · var · let · const)으로 찾는다. 페이지에 그 이름의
     맨 위 정의가 꼭 하나일 때만 잇고, 한 파일이 여러 페이지에 실리면 페이지마다 따로 골라 다 잇는다(페이지마다 그 정의로 간다).
     어느 페이지에도 안 실린 고전 스크립트는 제 파일의 맨 위 정의로만 찾는다
  2. 모듈(.mjs · import · export 가 있는 .js)은 제 파일의 맨 위 정의로만 찾는다 — 실어 온 이름은 graphify 가 import 로 잇는다
  3. 화면 검사(어느 페이지에도 안 실린 파일)의 `page.evaluate(() => …)` · `page.evaluate("…")` · `waitForFunction` · `$eval` 따위의 몸은
     페이지로 옮겨 가 돈다 — 몸이 묶지 않은 이름은 페이지의 전역이다. 그 이름의 정의가 모든 페이지를 통틀어 하나로 정해질 때만 잇는다
     (어느 페이지를 열었나는 소스로 못 정한다). `window.X = …` · `window.X()` 는 전역 개체에 실리는 정의(function · var)만,
     몸 안의 맨 이름 대입 `X = …` 은 const · class 가 아닌 정의만 갈아 끼운다
  부르기(`f()` · `new C()`)와 넘기기(인자 · `x.onY = f` · 부름의 인자인 객체의 값 `{k: f}`)는 함수 · class 정의로만 잇는다.

문(門) — fetch 의 첫 인자가 경로 글자(`"/api/x"` · 머리가 글자인 틀 · 두 쪽이 다 글자인 갈래)이면, 파이썬 서버가 소스로 그 경로를 고르는
  자리로 잇는다. 고르는 자리는 class 의 메서드 가운데 `self.path` 에서 지은 이름 하나를 `==` · `startswith` · `endswith` 로 견주는
  `if` 들이다(http.server 꼴 — 그 class 에 `do_<메서드>` 가 있다) — 그 `if` 의 몸이 `return self.M(…)` 하나(인자에 부름이 없다)면 M 으로, 아니면 그 메서드 자신으로 잇는다.
  메서드는 `do_<메서드>` 이름이나 그것 하나가 부르는 손으로 정하고, fetch 의 메서드(두 번째 인자의 글자 `method`, 없으면 GET)가
  정해지면 그 메서드의 표만 본다. 표 하나에서 먼저 맞는 `if` 가 정해지고 다른 표는 맞지도 · 맞을 수도 없을 때만 잇는다 —
  그 앞에 맞을 수도 있는 `if`(뒤가 열린 틀 · and · or 로 묶인 조건)가 서면 잇지 않는다. 매개변수를 고치지 않고 fetch 의 첫 인자로
  넘기는 맨 위 함수(`postJson(url, …)`)를 경로 글자로 부른 자리도 같은 법으로 잇는다.

걷는 것 — graphify 가 이은 자바스크립트 부름 간선 가운데 이름으로 닿을 수 없는 것(`no-name`): 부른 줄이 부르는 함수의 몸 밖이다 ·
  같은 파일의 함수를 부르는데 몸에 그 이름이 글자 그대로(대소문자까지) 없다 — graphify 는 이름의 대소문자를 접어 `warnBox` 의 부름을
  `warnbox` 로 잇는다. 다른 파일이면 별칭(`import { save as persist }`)으로 부를 수 있어 이름으로는 안 가른다. 그리고 닿을 길이 없는 것
  (`unreached`): 모듈이 페이지에 실린 고전 스크립트 · HTML 의 함수를 부른다 · 페이지에 실린 고전 스크립트가 함께 실리지 않는 고전
  스크립트 · HTML 의 함수를 부른다. 모듈 · 어느 페이지에도 안 실린 스크립트(CommonJS 따위)로 가는 간선은 둔다.

못 읽은 스크립트 — 페이지가 싣는 `<script src>` 가 저장소에 없거나(그 파일이 없다 · graphify 가 안 훑었다) 바깥 주소면 그 안의 이름은
  모른다. 그런 스크립트가 우리가 읽은 스크립트의 이름을 다시 정의하지 않는다고 보고 페이지의 이름을 고른다 — 바깥 주소는 제 이름
  하나에 묶는 라이브러리(gsap 따위)이고, 없는 파일은 아무것도 정의하지 않는다. 그런 페이지는 채움 기록(`graph-fill.json`)의
  `javascript_unread` 가 든다.
"""

from __future__ import annotations

import ast
import json
import os
import pathlib
import re
import shutil
import subprocess

HERE = pathlib.Path(__file__).resolve().parent
READER = HERE / "js_reader.py"
GRAPH_SH = HERE / "graph.sh"
JS_EXTS = (".js", ".mjs", ".cjs")
HTML_EXTS = (".html", ".htm")
TIMEOUT = 300  # 자바스크립트 읽기 한 번의 시한(초)
CALL, PASS, CHECK, REPLACE, DOOR = "javascript", "argument", "check", "check-replace", "door"   # 꼴 — 채움 손이 간선 관계로 옮긴다
WIRING, TABLE = "wiring", "table"
FN_KINDS = ("function", "class", "var", "let", "const")
ON_WINDOW = ("function", "var")           # 고전 스크립트의 맨 위에서 전역 개체(window)에 실리는 꼴
REBINDABLE = ("function", "var", "let")   # 맨 이름 대입으로 갈아 끼울 수 있는 꼴
METHOD_OF = re.compile(r"^do_([A-Z]+)$")
IDENT = r"(?<![\w$]){}(?![\w$])"


def graphify_version() -> str | None:
    """곁의 graph.sh 가 묶은 graphify 판 — 그 파일의 `VERSION=` 한 줄이 진본이다."""
    try:
        m = re.search(r"(?m)^VERSION=(\S+)\s*$", GRAPH_SH.read_text(encoding="utf-8"))
    except OSError:
        return None
    return m.group(1) if m else None


def read_js(root: pathlib.Path, rels: list) -> tuple[dict, str]:
    """자바스크립트 · HTML 파일들의 사실 {경로: 사실}(꼴은 js_reader.py 머리말)과 못 읽은 까닭(읽었으면 빈 글)."""
    if not rels:
        return {}, ""
    uv, version = shutil.which("uv"), graphify_version()
    if not uv or not version:
        return {}, "uv 가 없다" if not uv else "graph.sh 에서 graphify 판을 못 읽었다"
    ask = json.dumps({"root": str(root), "files": rels}, ensure_ascii=False).encode("utf-8")
    env = {**os.environ, "PYTHONUTF8": "1"}
    try:
        proc = subprocess.run([uv, "tool", "run", "--from", f"graphifyy=={version}", "python", "-I", str(READER)], input=ask,
                              capture_output=True, timeout=TIMEOUT, env=env)
    except (OSError, subprocess.TimeoutExpired) as exc:
        return {}, f"읽개를 못 돌렸다({exc})"
    if proc.returncode != 0:
        return {}, f"읽개 종료 {proc.returncode}({proc.stderr.decode('utf-8', 'replace').strip()[-200:]})"
    try:
        return json.loads(proc.stdout.decode("utf-8")), ""
    except ValueError as exc:
        return {}, f"읽개의 답을 못 읽었다({exc})"


def listed_pages(graph_path: pathlib.Path) -> list:
    """graphify 가 훑은 파일 목록(graph.json 곁의 manifest.json — 무시 파일을 따른 graphify 의 선택)의 HTML. 목록이 없으면 빈 목록."""
    try:
        listed = json.loads((graph_path.with_name("manifest.json")).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return []
    return sorted(k for k in listed if isinstance(k, str) and k.lower().endswith(HTML_EXTS)) if isinstance(listed, dict) else []


def script_target(page: str, src: str, known: set) -> str | None:
    """`<script src>` 가 가리키는 파일 — 바깥 주소는 None. `/` 로 시작하면 HTML 의 폴더와 뿌리 가운데 있는 하나."""
    src = src.split("?", 1)[0].split("#", 1)[0]
    if not src or re.match(r"^[a-z][\w+.-]*:|^//", src, re.IGNORECASE):
        return None
    folder = page.rsplit("/", 1)[0] if "/" in page else ""
    if src.startswith("/"):
        hits = {p for p in (os.path.normpath(os.path.join(folder, src[1:])).replace("\\", "/"), src[1:]) if p in known}
        return hits.pop() if len(hits) == 1 else None
    path = os.path.normpath(os.path.join(folder, src)).replace("\\", "/")
    return path if path in known else None


class Model:
    """읽은 사실 위의 페이지 모형 — 덩이(파일, 번호) · 페이지마다의 고전 덩이 · 덩이가 실린 페이지."""

    def __init__(self, facts: dict) -> None:
        self.facts = facts
        self.units = {(rel, i): u for rel, f in facts.items() for i, u in enumerate(f.get("units", []))}
        known = {rel for rel, f in facts.items() if f.get("kind") == "script"}
        self.pages: dict = {}
        self.unread: dict = {}
        for rel, f in facts.items():
            if f.get("kind") != "html":
                continue
            members, missing = [], []
            for entry in f.get("scripts", []):
                if entry[0] == "inline" and not entry[2]:
                    members.append((rel, entry[1]))
                elif entry[0] == "src" and not entry[2]:
                    t = script_target(rel, entry[1], known)
                    if t:
                        members.append((t, 0))
                    else:
                        missing.append(entry[1])
            if members:
                self.pages[rel] = members
                self.unread[rel] = missing
        self.on: dict = {}
        for page, members in self.pages.items():
            for m in members:
                self.on.setdefault(m, []).append(page)
        self.tables = {page: self.table(members) for page, members in self.pages.items()}

    def unread_pages(self) -> dict:
        """못 읽은 `<script src>` 를 싣는 페이지 {페이지: [글자]} — 머리말 「못 읽은 스크립트」."""
        return {page: srcs for page, srcs in sorted(self.unread.items()) if srcs}

    def table(self, members: list) -> dict:
        """{이름: [(파일, 줄, 꼴, 함수인가)]} — 페이지의 맨 위 이름."""
        out: dict = {}
        for m in members:
            for name, kind, line, fn in self.units[m]["globals"]:
                if kind != "import":
                    out.setdefault(name, []).append((m[0], line, kind, fn))
        return out

    def own(self, key: tuple, name: str) -> list:
        u = self.units[key]
        return [(key[0], line, kind, fn) for n, kind, line, fn in u["globals"] if n == name and kind != "import"]

    def lookup(self, key: tuple, name: str) -> list:
        """덩이 key 안에서 안쪽 자리가 안 묶은 이름 name 이 가리키는 정의들 — 페이지마다 하나로 정해진 것(파일이 여러 페이지에
        실리면 여럿일 수 있다). 정해지지 않으면 빈 목록."""
        if self.units[key]["module"] or key not in self.on:
            hits = self.own(key, name)
            return hits if len(hits) == 1 else []
        out = []
        for page in self.on[key]:
            hits = self.tables[page].get(name, [])
            if len(hits) == 1 and hits[0] not in out:
                out.append(hits[0])
        return out

    def everywhere(self, name: str) -> list:
        """모든 페이지를 통틀어 이름 name 의 정의 — 페이지마다 하나로 정해진 것들. 둘 넘게 다르면 정해지지 않는다."""
        out = []
        for page in self.pages:
            hits = self.tables[page].get(name, [])
            if len(hits) != 1:
                if hits:
                    return []
                continue
            if hits[0] not in out:
                out.append(hits[0])
        return out


def resolve(facts: dict, nodes: list) -> list:
    """부름마다 이름이 가리키는 정의 — (부르는 파일, 감싼 함수의 첫 줄들(안쪽부터 · 맨 위면 빈 튜플), 불린 파일, 불린 정의 줄, 부른 줄, 꼴)
    목록. 고르는 차례는 머리말 「이름 고르기」. 꼴은 javascript · argument · wiring · table · check · check-replace.
    불린 정의의 자리에 그 이름의 노드가 없으면 뺀다 — 한 줄에 이름 여럿을 묶으면(`let a, b`) 그 줄의 노드는 그 가운데 하나다."""
    from graph_shape import line_no  # noqa: PLC0415
    named = {(n.get("source_file"), line_no(n.get("source_location")), str(n.get("label") or "").removesuffix("()")) for n in nodes}
    chain = owners(nodes)
    model = Model(facts)
    out = []
    for key, u in model.units.items():
        rel = key[0]
        for name, line, around, how, _ in u["refs"]:
            for f, l, kind, fn in model.lookup(key, name):
                if fn and (f, l, name) in named:
                    out.append((rel, chain(rel, around), f, l, line, CALL if how in ("call", "new") else how if how in (WIRING, TABLE) else PASS))
        if key in model.on or facts[rel].get("kind") == "html":
            continue   # 페이지에 실린 스크립트의 `.evaluate(` 는 Playwright 가 아니다
        for name, line, around, how in u["page"]:
            hits = model.everywhere(name)
            if len(hits) != 1:
                continue
            f, l, kind, fn = hits[0]
            ok = (f, l, name) in named and (fn and how in ("call", "new", "argument") or fn and how == "window-call" and kind in ON_WINDOW
                  or how == "replace" and kind in REBINDABLE or how == "window-replace" and kind in ON_WINDOW)
            if ok:
                out.append((rel, chain(rel, around), f, l, line, REPLACE if how.endswith("replace") else CHECK))
    return out


def owners(nodes: list):
    """부른 자리의 감싼 함수들 가운데 노드가 선 것만 남기는 손 — (파일, 첫 줄들) → 튜플. 노드 없는 머리(객체의 값 `{k: () => f()}` ·
    graphify 가 안 올린 안쪽 함수)는 건너 그 바깥이 부르는 쪽이 되고, 다 건너면 맨 위 문장(파일 노드)이다 — 맨 위 문장이 지은 표의 값
    함수는 맨 위 문장의 것이다."""
    from graph_shape import line_no  # noqa: PLC0415
    have = {(n.get("source_file"), line_no(n.get("source_location"))) for n in nodes}
    return lambda rel, lines: tuple(x for x in lines if (rel, x) in have)


# --- 문(門) — fetch 에서 파이썬 서버의 손으로 ---

class Router:
    """경로를 고르는 메서드 하나 — 자리 · 메서드(GET · POST … · 모르면 None) · 물음표 뒤를 떼나 · `if` 들 [(줄, 꼴, 글자 | None, 잇는 줄)]."""

    def __init__(self, rel: str, line: int, method: str | None, strips: bool, routes: list) -> None:
        self.rel, self.line, self.method, self.strips, self.routes = rel, line, method, strips, routes

    def pick(self, path: str, whole: bool) -> tuple[str, int | None]:
        """경로 하나를 이 표에 대어 — (match, 잇는 줄) · (maybe, None) · (none, None). 먼저 맞는 `if` 가 정한다."""
        if self.strips and "?" in path:
            path, whole = path.split("?", 1)[0], True
        for _, kind, lit, target in self.routes:
            hit = test(kind, lit, path, whole)
            if hit == "match":
                return "match", target
            if hit == "maybe":
                return "maybe", None
        return "none", None


def test(kind: str, lit: str | None, path: str, whole: bool) -> str:
    """`if` 하나가 경로에 맞나 — match · maybe · none. 꼴 eq · prefix · suffix · mixed(and · or 로 묶였다 — 맞으면 maybe)."""
    if kind == "eq":
        return ("match" if path == lit else "none") if whole else ("maybe" if lit.startswith(path) else "none")
    if kind == "prefix":
        return "match" if path.startswith(lit) else "maybe" if not whole and lit.startswith(path) else "none"
    if kind == "suffix":
        return ("match" if path.endswith(lit) else "none") if whole else "maybe"
    return "maybe" if any(test(k, x, path, whole) != "none" for k, x in lit) else "none"


def path_tests(test_node: ast.AST, var: str) -> tuple[str, object] | None:
    """`if` 의 조건이 경로 이름 var 를 견주는 꼴 — (eq · prefix · suffix, 글자) · (mixed, [(꼴, 글자)…]). 견주지 않으면 None."""
    def one(n: ast.AST) -> tuple | None:
        if (isinstance(n, ast.Compare) and isinstance(n.left, ast.Name) and n.left.id == var and len(n.ops) == 1
                and isinstance(n.ops[0], ast.Eq) and isinstance(n.comparators[0], ast.Constant) and isinstance(n.comparators[0].value, str)):
            return "eq", n.comparators[0].value
        if (isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute) and isinstance(n.func.value, ast.Name) and n.func.value.id == var
                and n.func.attr in ("startswith", "endswith") and len(n.args) == 1 and isinstance(n.args[0], ast.Constant)
                and isinstance(n.args[0].value, str)):
            return ("prefix" if n.func.attr == "startswith" else "suffix"), n.args[0].value
        return None

    direct = one(test_node)
    if direct:
        return direct
    parts = [p for n in ast.walk(test_node) if (p := one(n))]
    if parts or any(isinstance(n, ast.Name) and n.id == var for n in ast.walk(test_node)):
        return "mixed", parts or [("prefix", "")]
    return None


def routers(trees: dict) -> list:
    """파이썬 class 의 메서드 가운데 `self.path` 에서 지은 이름 하나를 견주는 `if` 를 든 것 — 고르는 법은 머리말 「문」."""
    out = []
    for rel, tree in trees.items():
        for cls in (n for n in ast.walk(tree) if isinstance(n, ast.ClassDef)):
            methods = {f.name: f for f in cls.body if isinstance(f, (ast.FunctionDef, ast.AsyncFunctionDef))}
            if not any(METHOD_OF.match(k) for k in methods):
                continue   # 요청을 받는 class(`do_<메서드>` 가 있다)가 아니다 — `self.path` 는 파일 경로일 수 있다
            for fn in methods.values():
                made = [a for a in ast.walk(fn) if isinstance(a, ast.Assign) and len(a.targets) == 1 and isinstance(a.targets[0], ast.Name)]
                var = [a for a in made if any(isinstance(x, ast.Attribute) and x.attr == "path" and isinstance(x.value, ast.Name)
                                              and x.value.id == "self" for x in ast.walk(a.value))]
                if len(var) != 1 or sum(1 for a in made if a.targets[0].id == var[0].targets[0].id) != 1:
                    continue
                name = var[0].targets[0].id
                strips = any(isinstance(x, ast.Constant) and x.value == "?" for x in ast.walk(var[0].value)) \
                    or any(isinstance(x, (ast.Name, ast.Attribute)) and getattr(x, "id", getattr(x, "attr", "")) in ("urlparse", "urlsplit")
                           for x in ast.walk(var[0].value))
                routes = []
                for n in ast.walk(fn):
                    if isinstance(n, ast.If) and (t := path_tests(n.test, name)):
                        routes.append((n.lineno, t[0], t[1], dispatch(n.body, methods) or fn.lineno))
                if routes:
                    out.append(Router(rel, fn.lineno, method_of(fn.name, methods), strips, sorted(routes, key=lambda r: r[0])))
    return out


def dispatch(body: list, methods: dict) -> int | None:
    """`if` 의 몸이 `return self.M(…)` 하나이고 인자에 부름이 없으면 M 의 정의 줄."""
    if len(body) != 1 or not isinstance(body[0], ast.Return) or not isinstance(body[0].value, ast.Call):
        return None
    call = body[0].value
    f = call.func
    if not (isinstance(f, ast.Attribute) and isinstance(f.value, ast.Name) and f.value.id == "self" and f.attr in methods):
        return None
    if any(isinstance(x, ast.Call) for a in [*call.args, *(k.value for k in call.keywords)] for x in ast.walk(a)):
        return None
    return methods[f.attr].lineno


def method_of(name: str, methods: dict) -> str | None:
    """경로를 고르는 메서드가 받는 HTTP 메서드 — `do_<메서드>` 이름이거나, 그것을 부르는 `do_<메서드>` 가 하나뿐이면 그 메서드."""
    m = METHOD_OF.match(name)
    if m:
        return m.group(1)
    callers = {METHOD_OF.match(k).group(1) for k, f in methods.items() if METHOD_OF.match(k)
               and any(isinstance(c, ast.Call) and isinstance(c.func, ast.Attribute) and c.func.attr == name
                       and isinstance(c.func.value, ast.Name) and c.func.value.id == "self" for c in ast.walk(f))}
    return callers.pop() if len(callers) == 1 else None


def door(tables: list, cands: list, method: str | None) -> list:
    """경로 후보들이 닿는 손 [(파일, 줄)] — 후보마다 표 하나에서만 정해질 때. 하나라도 못 정하면 그 후보는 뺀다."""
    out = []
    for path, whole in cands:
        hits, doubt = [], False
        for r in tables:
            if method and r.method and r.method != method:
                continue
            got, line = r.pick(path, whole)
            if got == "match":
                hits.append((r.rel, line))
            elif got == "maybe":
                doubt = True
        if len(hits) == 1 and not doubt and hits[0] not in out:
            out.append(hits[0])
    return out


def doors(facts: dict, trees: dict, nodes: list) -> list:
    """fetch 의 경로 글자와 경로를 넘기는 맨 위 함수의 부름에서 파이썬 손으로 — (부르는 파일, 감싼 함수의 첫 줄들, 불린 파일, 불린 줄,
    부른 줄, door) 목록. 페이지 어디에 `fetch` 라는 맨 위 이름이 서면 그 페이지의 fetch 는 잇지 않는다."""
    tables = routers(trees)
    if not tables:
        return []
    model = Model(facts)
    chain = owners(nodes)
    wrapped = {(rel, line): (index, method) for (rel, _), u in model.units.items() for _, line, index, method in u["wrappers"]}
    out = []
    for key, u in model.units.items():
        rel = key[0]
        if key in model.on and any("fetch" in model.tables[p] for p in model.on[key]):
            continue
        for cands, method, line, around in u["fetch"]:
            out += [(rel, chain(rel, around), f, l, line, DOOR) for f, l in door(tables, cands, method)]
        for name, line, around, how, paths in u["refs"]:
            if how != "call" or not paths:
                continue
            for f, l, _, _ in model.lookup(key, name):
                index, method = wrapped.get((f, l), (None, None))
                if index is not None and str(index) in paths:
                    out += [(rel, chain(rel, around), hf, hl, line, DOOR) for hf, hl in door(tables, paths[str(index)], method)]
    return out


# --- 노드 ---

def node_id(path: str) -> str:
    """graphify 의 파일 노드 id 꼴 — 확장자를 뗀 경로의 낱말 아닌 글자를 `_` 로."""
    stem = path.rsplit(".", 1)[0]
    return re.sub(r"_+", "_", re.sub(r"[^\w]+", "_", stem.casefold())).strip("_")


def def_nodes(nodes: list, facts: dict, norm) -> tuple[list, list]:
    """graphify 가 노드로 안 올린 맨 위 함수 · class 의 노드와 그것을 파일 노드에 다는 간선 — HTML 안쪽 고전 스크립트의 맨 위 함수(그 HTML 의
    파일 노드도 함께 올린다)와, graphify 가 읽은 .js 의 맨 위 함수 가운데 그 자리 · 그 이름의 노드가 없는 것(이름이 낱말 글자가 아니다(`$`) ·
    graphify 가 대소문자를 접어 다른 함수와 한 노드로 합쳤다). 노드는 `_origin` 이 채움의 값이라 다음 판이 걷고 다시 짓는다."""
    from graph_shape import line_no, top_kind  # noqa: PLC0415 — 채움 손과 같은 꼴을 쓴다
    ids = {n["id"] for n in nodes}
    labels = {(n.get("source_file"), str(n.get("label") or "")) for n in nodes}
    named = {(n.get("source_file"), line_no(n.get("source_location")), str(n.get("label") or "").removesuffix("()")) for n in nodes}
    files = {n.get("source_file"): n for n in nodes if top_kind(n) == 1}
    new_nodes, new_edges = [], []

    def fresh(base: str, line: int) -> str:
        i = base if base not in ids else f"{base}_l{line}"
        ids.add(i)
        return i

    for rel, f in sorted(facts.items()):
        units = [u for u in f.get("units", []) if not u["module"]]
        if f.get("kind") == "html":
            if not units or not any(x[3] for u in units for x in u["funcs"]) and not any(u["refs"] or u["fetch"] for u in units):
                continue
            home = files.get(rel)
            if home is None:
                home = {"id": fresh(node_id(rel) + ("_html" if node_id(rel) in ids else ""), 1), "label": rel.rsplit("/", 1)[-1],
                        "file_type": "code", "source_file": rel, "source_location": "L1", "_origin": "code-impact-fill"}
                new_nodes.append(home)
                files[rel] = home
        elif f.get("kind") in ("script", "module") and rel in files:
            home, units = files[rel], f.get("units", [])
        else:
            continue
        for u in units:
            for name, start, _, top, cls in u["funcs"]:
                label = name if cls else f"{name}()"   # graphify 의 이름표 꼴 — class 는 괄호가 없다
                if not top or (rel, label) in labels or (rel, start, name) in named:
                    continue
                n = {"id": fresh(f"{home['id']}_{norm(name)}" if norm(name) else f"{home['id']}_l{start}", start), "label": label,
                     "file_type": "code", "source_file": rel, "source_location": f"L{start}", "community": home.get("community"),
                     "community_name": home.get("community_name"), "_callable": True, "_origin": "code-impact-fill"}
                new_nodes.append(n)
                labels.add((rel, label))
                new_edges.append({"source": home["id"], "target": n["id"], "relation": "contains", "confidence": "EXTRACTED",
                                  "confidence_score": 1.0, "source_file": rel, "source_location": f"L{start}", "weight": 1.0,
                                  "_origin": "code-impact-fill"})
    return new_nodes, new_edges


# --- 걷기 ---

def stray_edges(nodes: list, links: list, facts: dict, root: pathlib.Path, relations: tuple) -> list:
    """graphify 가 이은 자바스크립트 부름 간선 가운데 이름으로 닿을 수 없는 것 — (간선, 꼴) 목록. 꼴은 머리말 「걷는 것」. 부르는 노드가
    이름 · 첫 줄이 같은 함수로 읽혔을 때만 그 몸으로 잰다 — 부른 줄이 몸 밖이거나 몸에 불린 이름이 글자 그대로 없으면 걷는다."""
    from graph_shape import line_no  # noqa: PLC0415
    by_id = {n["id"]: n for n in nodes}
    model = Model(facts)
    spans = {(rel, start, name): end for (rel, _), u in model.units.items() for name, start, end, _, _ in u["funcs"]}
    kind = {rel: f.get("kind") for rel, f in facts.items()}
    pages: dict = {}
    for (rel, _), on in model.on.items():
        pages.setdefault(rel, set()).update(on)
    texts: dict = {}
    out = []
    for e in links:
        if e.get("relation") not in relations:
            continue
        src, dst = by_id.get(e.get("source"), {}), by_id.get(e.get("target"), {})
        caller, home = src.get("source_file"), dst.get("source_file")
        label = str(dst.get("label") or "")
        if caller not in kind or home not in kind or not label.endswith("()") or label.startswith("."):
            continue
        on_page = kind[home] == "html" or home in pages   # 고전 스크립트로 페이지에 실렸다 — 모듈이 실을 길이 없다
        if caller != home and (kind[caller] == "module" and on_page
                               or kind[caller] == "script" and caller in pages and on_page and not pages[caller] & pages.get(home, set())):
            out.append((e, "unreached"))
            continue
        start, call = line_no(src.get("source_location")), line_no(e.get("source_location"))
        end = spans.get((caller, start, str(src.get("label") or "").removesuffix("()")))
        if end is None or not call:
            continue
        if not start <= call <= end:
            out.append((e, "no-name"))
            continue
        if caller != home:
            continue   # 다른 파일의 함수는 별칭으로 부를 수 있다
        if caller not in texts:
            try:
                texts[caller] = (root / caller).read_text(encoding="utf-8", errors="replace").split("\n")   # 줄은 tree-sitter 처럼 \n 으로만 센다
            except OSError:
                texts[caller] = []
        body = "\n".join(texts[caller][start - 1:end])
        if body and not re.search(IDENT.format(re.escape(label[:-2])), body):
            out.append((e, "no-name"))
    return out
