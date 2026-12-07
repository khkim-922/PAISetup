"""코드 그래프 채우기 — graphify 가 지은 graph.json 에 파이썬 부름 가운데 빠진 것을 더하고, 파일 싣기로 읽힌 파워셸 점 부름을
  진짜 함수로 가는 부름으로 이어 단다. 지역 이름을 남의 함수로 읽은 부름을 걷는다.

    python -X utf8 -I graph_fill.py fill <graphify-out/graph.json>
    python -X utf8 -I graph_fill.py mark <graphify-out/graph.json>  < graphify affected 의 출력

fill — graphify 의 그래프를 되살린 위에서 처음부터 판정한다: 앞 판에 우리가 더한 간선은 빼고, 앞 판에 걷은 간선은 부르는 파일이
  그대로면 돌려놓는다(파일이 바뀌었으면 graphify 가 새로 낸 간선이 답이다). 몇 번을 돌려도 같은 그래프가 되고, 증명이 더 서지 않는
  걷음은 저절로 돌아온다.
  더하는 것 — 점 부름 유령: `.ps1` 파일 노드에 자리 없는 유령 노드로 간 `imports_from` 간선이 있고 그 유령의 이름표가 그래프 안
    파워셸 함수 이름의 정규화와 같으면, 그 이름이 부르는 파일 하나(아니면 그 파일이 싣는 파일 하나)로 정해져 있을 때만 유령을 걷고
    `calls` 간선을 단다. 여럿이면 추측하지 않고 그대로 둔다. 부르는 파일의 지문을 기록에 남겨 graphify 가 다시 내지 않은 판에서도
    같은 간선을 다시 단다
  더하는 것 — 곁 모듈(부르는 파일과 같은 폴더의 .py)을 `import 모듈 [as A]` 로 실어 `A.f()` · `A.C()` · `A.C.m()` 로 부르는 자리와
    `from 모듈 import f [as g]` 로 실어 `g()` · `C.m()` 로 부르는 자리. 부르는 함수가 그 이름을 매개변수 · 지역 이름으로 다시
    묶어도 더한다 — 모듈을 같은 이름으로 넘겨받는 꼴(`def f(args, inbox)`)이 흔하다. 간선의 `_origin` 과 `confidence` 가 우리 값이라 explain 에 보인다
  걷는 것 — `calls` · `indirect_call` 간선 가운데, 부른 이름이 그 함수 안에서 매개변수나 지역 이름(대입 · with as · for · except as ·
    안쪽 def · class)으로 묶여 다른 자리의 그 함수일 수 없는 것. 걷은 간선은 graph.json 곁의 기록 파일(RECORD_NAME)이 든다
  걷지 않는 것 — 증명이 안 서는 간선: 그 줄에 같은 이름의 속성(`x.이름`)이 있다 · 그 지역 이름을 import 나 그 이름을 다시 읽는 대입
    (`log = presses.log`)으로 묶었다 · global · nonlocal 로 밝혔다 · 간선이 그 함수 안의 def 를 가리킨다 · 간선이 둘레 함수 밖으로
    나가는 안쪽 def(돌려주거나 넘기거나 꾸민 def)를 가리키고 그 def 가 같은 파일이나 부르는 파일이 싣는 모듈에 있다 — 넘겨받거나
    돌려받아 같은 이름에 담겨 올 수 있어 간선이 맞을 수 있다 · 매개변수인데 어딘가가 그 함수에 같은 이름의 값을 넘긴다(`handle(log)`)
  안 하는 것 — 파이썬 밖의 파일의 일반 부름(파워셸은 파일 싣기로 읽힌 점 부름 유령만 이어 단다) · 객체의 메서드 부름(`run.hand()`) ·
    곁 폴더 밖의 모듈(실행 중에 sys.path 를 고쳐 싣는 것)
mark — affected 의 줄 가운데 우리가 더한 간선으로 닿은 줄 끝에 표시(MARK)를 붙이고, 물은 노드를 바로 부르는 파일마다 그 파일의
  다른 부름 줄을 한 줄(ALSO)로 단다 — graphify 는 (부르는 쪽, 불리는 쪽) 한 쌍에 첫 줄 하나만 남긴다. 그 노드가 정의된 파일의
  부름 줄은 간선이 없어도 「(간선 없음)」 줄로 댄다 — PowerShell 파일의 맨 위 문장이 같은 파일의 함수를 부르면 간선이 안 선다.
  나머지는 그대로 낸다.

내는 것 — fill 은 「더함 N · 걷음 M」 한 줄(점 부름을 이어 단 판은 「· 점 부름 K」가 뒤따르고, 못 읽은 .py 가 있으면 그 수와 앞의
  셋) — 걷음은 지금 걷혀 있는 간선 전부다.
  종료 0 채웠다 · 2 못 채웠다(그래프 · 기록을 못 읽거나 못 썼다 · 파이썬을 하나도 못 읽었다 — 파일은 그대로다).
"""

from __future__ import annotations

import ast
import hashlib
import json
import os
import pathlib
import re
import sys
import unicodedata

ORIGIN = "code-impact-fill"          # 우리가 더한 간선의 `_origin` — 다음 판이 이 값으로 제 것을 걷는다
CONFIDENCE = "FILLED"                # explain 이 [FILLED] 로 찍는다. graphify 는 다음 갱신에서 이 값을 INFERRED 로 바꾸지만 fill 이 다시 짓는다
RECORD_NAME = "graph-fill.json"      # 걷은 간선 · 더한 간선 · 이어 단 점 부름의 기록. graph.json 곁에 산다
MARK = "  [FILLED — 소스의 구문 나무로 채운 부름]"
STALE = "(그래프가 채운 판이 아니다 — 곁 모듈 부름이 빠졌을 수 있다. update 를 다시 돌린다)"
CALL_RELATIONS = ("calls", "indirect_call")
LINKED_RELATIONS = CALL_RELATIONS + ("references",)   # 이 관계로 이미 이어진 짝에는 더하지 않는다
SCOPES = (ast.FunctionDef, ast.AsyncFunctionDef, ast.Lambda, ast.ClassDef,
          ast.ListComp, ast.SetComp, ast.DictComp, ast.GeneratorExp)
AFFECTED_LINE = re.compile(r"^- (?P<label>.+) \[(?:calls|indirect_call)\] (?P<file>.+):(?P<loc>L\d+)$")
AFFECTED_HEAD = re.compile(r"^Affected nodes for (?P<label>.+)$")
ALSO = "    같은 파일의 다른 부름 줄 — "   # graphify 는 (부르는 쪽, 불리는 쪽) 한 쌍에 간선 하나 · 첫 줄만 남긴다
DASHED_NAMES = (".ps1", ".psm1", ".sh", ".bash")   # 이름에 `-` 가 드는 언어 — 낱말 경계에 `-` 를 넣는다


class Unfilled(Exception):
    """그래프나 기록을 못 읽거나 못 썼다 — 종료 2."""


def line_no(loc: object) -> int:
    """`L<줄>` 꼴의 자리에서 줄 번호. 꼴이 아니면 0."""
    s = str(loc or "")
    return int(s[1:]) if s[:1] == "L" and s[1:].isdigit() else 0


def bare_name(label: str) -> str:
    """노드 이름표에서 부르는 이름 — `.m()` · `f()` → `m` · `f`."""
    label = label.lstrip(".")
    return label[:-2] if label.endswith("()") else label


def load_graph(path: pathlib.Path) -> tuple[dict, str]:
    """graph.json 과 그 바이트의 지문(sha256). 못 읽거나 nodes · links 가 없으면 Unfilled."""
    try:
        data = path.read_bytes()
        graph = json.loads(data.decode("utf-8"))
    except (OSError, ValueError) as exc:
        raise Unfilled(f"그래프를 못 읽었다 — {exc}") from exc
    if not isinstance(graph, dict) or not isinstance(graph.get("nodes"), list) or not isinstance(graph.get("links"), list):
        raise Unfilled(f"그래프에 nodes · links 가 없다 — {path}")
    return graph, hashlib.sha256(data).hexdigest()


def is_filled(graph_print: str, record: dict) -> bool:
    """지금 graph.json 이 채우기가 마지막으로 쓴 그 판인가 — 기록이 든 지문과 같나. graphify 가 그 뒤에 다시 썼으면 아니다."""
    return record.get("graph_sha256") == graph_print


def load_record(path: pathlib.Path) -> dict:
    """앞 판의 기록. 없으면 빈 기록, 있는데 못 읽으면 Unfilled — 걷은 간선의 자취를 조용히 잃지 않는다."""
    if not path.exists():
        return {"added": [], "removed": []}
    try:
        record = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise Unfilled(f"채우기 기록을 못 읽었다 — {exc}") from exc
    if (not isinstance(record, dict) or not isinstance(record.get("removed"), list)
            or not isinstance(record.get("relinked", []), list)):
        raise Unfilled(f"채우기 기록의 꼴이 아니다 — {path}")
    return record


def strip_ours(links: list) -> list:
    """앞 판에 우리가 더한 간선을 뺀 목록. graphify 는 갱신 때 이 간선을 남기며 confidence 만 바꾸고, 소스가 바뀌어도 안 걷는다."""
    return [e for e in links if e.get("_origin") != ORIGIN]


def read_sources(root: pathlib.Path, nodes: list) -> tuple[dict, dict, list]:
    """그래프 노드가 가리키는 .py 파일의 구문 나무 {뿌리 기준 경로: ast.Module}, 내용의 지문 {경로: sha256}, 못 읽은 경로 목록."""
    trees, prints, unread = {}, {}, []
    for rel in sorted({str(n.get("source_file") or "") for n in nodes} - {""}):
        if not rel.endswith(".py"):
            continue
        try:
            data = (root / rel).read_bytes()
            trees[rel] = ast.parse(data.decode("utf-8"))
            prints[rel] = hashlib.sha256(data).hexdigest()
        except (OSError, SyntaxError, UnicodeDecodeError, ValueError):
            unread.append(rel)
    return trees, prints, unread


def earlier_removed(record: dict, links: list, file_of: dict, prints: dict) -> list:
    """앞 판에 걷은 간선 가운데 지금도 graphify 의 그래프에 속한 것 — 부르는 파일이 그때와 같고(graphify 가 그 파일을 다시 안 읽어
    간선을 다시 낼 일이 없다) 두 끝 노드가 아직 있고 지금 간선 목록에 없는 것. 파일이 바뀌었으면 graphify 가 새로 낸 간선이 답이다."""
    present = {edge_key(e) for e in links}
    out = []
    for x in record["removed"]:
        e = x.get("edge") if isinstance(x, dict) else None
        if (isinstance(e, dict) and e.get("source") in file_of and e.get("target") in file_of and edge_key(e) not in present
                and x.get("file_sha") == caller_print(file_of, prints, e)):
            out.append(e)
    return out


def caller_print(file_of: dict, prints: dict, e: dict) -> str | None:
    """간선의 부르는 노드가 사는 파일의 지문. 파이썬이 아니거나 못 읽었으면 None."""
    return prints.get(file_of.get(e.get("source")))


def module_defs(tree: ast.Module) -> dict:
    """한 모듈이 맨 위에 둔 이름 {`f` · `C` · `C.m`: 정의 줄}. 안쪽 def 와 맨 위가 아닌 정의는 안 든다."""
    table = {}
    for n in tree.body:
        if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            table[n.name] = n.lineno
        if isinstance(n, ast.ClassDef):
            table.update({f"{n.name}.{m.name}": m.lineno for m in n.body if isinstance(m, (ast.FunctionDef, ast.AsyncFunctionDef))})
    return table


def resolve_calls(trees: dict, defs: dict) -> list:
    """곁 모듈을 거쳐 부르는 자리 — (부르는 파일, 부르는 def 줄, 불린 파일, 불린 정의 줄, 부른 줄, 꼴) 목록. `defs` 는 파일마다
    `module_defs` 의 답이다. 곁 모듈은 부르는 파일과 같은 폴더의 `<모듈>.py` 다 — 스크립트로 돌 때 파이썬이 먼저 찾는 자리라 이름만으로
    정해진다. 모듈 밖(맨 위 정의가 아닌 것) · 상대 import · 점이 든 모듈 이름은 풀지 않는다."""
    out = []
    for rel, tree in trees.items():
        folder = rel.rsplit("/", 1)[0] + "/" if "/" in rel else ""
        imports = [n for n in ast.walk(tree) if isinstance(n, (ast.Import, ast.ImportFrom))]
        aliases = {(a.asname or a.name): f"{folder}{a.name}.py" for n in imports if isinstance(n, ast.Import)
                   for a in n.names if f"{folder}{a.name}.py" in defs}
        froms = {(a.asname or a.name): (f"{folder}{n.module}.py", a.name) for n in imports
                 if isinstance(n, ast.ImportFrom) and not n.level and f"{folder}{n.module}.py" in defs for a in n.names}

        def visit(node: ast.AST, owner: ast.AST | None, rel: str = rel, aliases: dict = aliases, froms: dict = froms) -> None:
            for child in ast.iter_child_nodes(node):
                here = child if isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef)) else owner
                if isinstance(child, ast.Call) and owner is not None:
                    chain, f = [], child.func
                    while isinstance(f, ast.Attribute):
                        chain.insert(0, f.attr)
                        f = f.value
                    mod, line, how = "", 0, ""
                    if isinstance(f, ast.Name) and f.id in aliases and chain:
                        mod, how = aliases[f.id], "module alias"
                        line = defs[mod].get(".".join(chain[:2])) or defs[mod].get(chain[0])
                    elif isinstance(f, ast.Name) and f.id in froms:
                        (mod, name), how = froms[f.id], "from import"
                        line = (defs[mod].get(f"{name}.{chain[0]}") if chain else 0) or defs[mod].get(name)
                    if mod and line:
                        out.append((rel, owner.lineno, mod, line, child.lineno, how))
                visit(child, here)
        visit(tree, None)
    return out


def node_at(nodes: list) -> dict:
    """{(파일, 정의 줄): 노드 id} — 같은 자리에 노드가 여럿이면 부를 수 있는 것(`_callable`)을 고른다."""
    at = {}
    for n in nodes:
        key = (n.get("source_file"), line_no(n.get("source_location")))
        if key[1] and (key not in at or n.get("_callable")):
            at[key] = n["id"]
    return at


def add_edges(nodes: list, links: list, calls: list) -> list:
    """풀린 부름 가운데 그래프에 없는 짝을 우리 표시를 단 `calls` 간선으로 낸다. 짝마다 하나, 처음 부른 줄로.
    이미 부름 · 참조로 이어진 짝은 건너뛴다 — graphify 는 짝 하나에 간선 하나만 싣는다."""
    at = node_at(nodes)
    linked = {(e["source"], e["target"]) for e in links if e.get("relation") in LINKED_RELATIONS}
    out = []
    for src_f, src_l, dst_f, dst_l, call_l, how in sorted(calls, key=lambda c: (c[0], c[4])):
        s, t = at.get((src_f, src_l)), at.get((dst_f, dst_l))
        if s and t and s != t and (s, t) not in linked:
            linked.add((s, t))
            out.append({"source": s, "target": t, "relation": "calls", "confidence": CONFIDENCE, "confidence_score": 1.0,
                        "context": how, "source_file": src_f, "source_location": f"L{call_l}", "weight": 1.0, "_origin": ORIGIN})
    return out


def read_names(expr: ast.AST | None) -> set:
    """식이 읽는 이름 — 이름(`name`)과 속성(`x.name`)의 이름 모두."""
    if expr is None:
        return set()
    return {n.id if isinstance(n, ast.Name) else n.attr for n in ast.walk(expr) if isinstance(n, (ast.Name, ast.Attribute))}


def target_names(target: ast.AST) -> list:
    """대입 자리가 묶는 이름 — 풀어 쓴 튜플 · 리스트 · 별표까지. 속성 · 첨자 자리는 이름을 안 묶는다."""
    if isinstance(target, ast.Name):
        return [target.id]
    if isinstance(target, (ast.Tuple, ast.List)):
        return [x for t in target.elts for x in target_names(t)]
    if isinstance(target, ast.Starred):
        return target_names(target.value)
    return []


def local_bindings(fn: ast.FunctionDef | ast.AsyncFunctionDef) -> dict:
    """함수의 제 자리(안쪽 def · lambda · class · 내포식은 빼고)에서 묶인 이름 {이름: {묶은 꼴}}.
    꼴 — param 매개변수 · bound 대입 · with as · for · except as · 안쪽 def · class · rebind 그 이름을 다시 읽는 대입 ·
    import 함수 안 import · declared global · nonlocal."""
    found: dict = {}

    def put(names: list, kind: str) -> None:
        for name in names:
            found.setdefault(name, set()).add(kind)

    a = fn.args
    put([x.arg for x in a.posonlyargs + a.args + a.kwonlyargs + [v for v in (a.vararg, a.kwarg) if v]], "param")

    def walk(node: ast.AST) -> None:
        for child in ast.iter_child_nodes(node):
            if isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                put([child.name], "bound")
                continue
            if isinstance(child, SCOPES):
                continue
            if isinstance(child, (ast.Assign, ast.AnnAssign, ast.AugAssign, ast.NamedExpr)):
                read = read_names(child.value)
                for t in (child.targets if isinstance(child, ast.Assign) else [child.target]):
                    put([x for x in target_names(t) if x not in read], "bound")
                    put([x for x in target_names(t) if x in read], "rebind")
            elif isinstance(child, (ast.For, ast.AsyncFor)):
                put(target_names(child.target), "bound")
            elif isinstance(child, ast.withitem) and child.optional_vars is not None:
                put(target_names(child.optional_vars), "bound")
            elif isinstance(child, ast.ExceptHandler) and child.name:
                put([child.name], "bound")
            elif isinstance(child, (ast.Import, ast.ImportFrom)):
                put([(x.asname or x.name).split(".")[0] for x in child.names], "import")
            elif isinstance(child, (ast.Global, ast.Nonlocal)):
                put(list(child.names), "declared")
            walk(child)

    walk(fn)
    return found


def sealed_defs(tree: ast.Module) -> set:
    """함수 안쪽 def 가운데 그 함수 밖으로 못 나가는 것의 정의 줄 — 둘레 함수 안에서 그 이름을 부르기만 하고(`f()`) 값으로는 안 읽는다
    (넘기기 · 돌려주기 · 담기가 없다). 이런 def 는 다른 함수의 지역 이름에 담길 길이 없다."""
    out = set()
    for outer in ast.walk(tree):
        if not isinstance(outer, (ast.FunctionDef, ast.AsyncFunctionDef)):
            continue
        inner = [n for n in outer.body if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))]
        if not inner:
            continue
        walked = list(ast.walk(outer))
        called = {id(n.func) for n in walked if isinstance(n, ast.Call)}
        as_value = {n.id for n in walked if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Load) and id(n) not in called}
        out |= {d.lineno for d in inner if d.name not in as_value and not d.decorator_list}   # 꾸밈은 함수를 값으로 받는다
    return out


def imported_names(tree: ast.Module, cache: dict) -> set:
    """모듈이 실을 수 있는 모듈 이름 모두 — `import a.b as c` · `from a.b import d` 면 a · b · d(d 는 모듈일 수 있다), 그리고 글자로
    적은 이름(`"x.py"` · `"x"` — importlib 로 경로나 이름을 주어 싣는 길). 모듈마다 한 번 센다."""
    if id(tree) not in cache:
        names = set()
        for n in ast.walk(tree):
            if isinstance(n, ast.Import):
                names |= {part for a in n.names for part in a.name.split(".")}
            elif isinstance(n, ast.ImportFrom):
                names |= set((n.module or "").split(".")) | {a.name for a in n.names}
            elif isinstance(n, ast.Constant) and isinstance(n.value, str) and len(n.value) < 300:
                names.add(n.value.replace("\\", "/").rsplit("/", 1)[-1].removesuffix(".py"))
        cache[id(tree)] = names
    return cache[id(tree)]


def passed_names(trees: dict) -> set:
    """어딘가에서 함수에 이름으로 넘긴 값 {(부른 함수 이름, 넘긴 이름)} — `handle(log)` · `x.handle(cb=log)` 면 (handle, log).
    매개변수로 받은 이름이 정말 그 함수를 넘겨받았을 수 있는 자리를 가린다."""
    out = set()
    for tree in trees.values():
        for c in ast.walk(tree):
            if not isinstance(c, ast.Call):
                continue
            callee = c.func.id if isinstance(c.func, ast.Name) else c.func.attr if isinstance(c.func, ast.Attribute) else ""
            for v in c.args + [k.value for k in c.keywords]:
                v = v.value if isinstance(v, ast.Starred) else v
                if isinstance(v, (ast.Name, ast.Attribute)):
                    out.add((callee, v.id if isinstance(v, ast.Name) else v.attr))
    return out


def by_line(fn: ast.AST) -> dict:
    """함수 안(안쪽 자리까지)의 줄마다 이름으로 읽은 것과 속성으로 읽은 것 {줄: (이름들, 속성들)}."""
    out: dict = {}
    for n in ast.walk(fn):
        if isinstance(n, ast.Name):
            out.setdefault(n.lineno, (set(), set()))[0].add(n.id)
        elif isinstance(n, ast.Attribute):
            out.setdefault(n.lineno, (set(), set()))[1].add(n.attr)
    return out


def shadowed_edges(nodes: list, edges: list, trees: dict, defs: dict) -> list:
    """간선 가운데 부른 이름이 부르는 함수의 매개변수 · 지역 이름이라 다른 자리의 그 함수일 수 없음이 증명되는 것과 그 까닭.
    (간선, 꼴) 목록 — 꼴은 param 이나 bound. 증명이 안 서면 안 낸다(머리말 「걷지 않는 것」). `defs` 는 파일마다 `module_defs` 의 답이다."""
    by_id = {n["id"]: n for n in nodes}
    fns = {rel: {f.lineno: f for f in ast.walk(tree) if isinstance(f, (ast.FunctionDef, ast.AsyncFunctionDef))}
           for rel, tree in trees.items()}
    reachable_only_by_name = {rel: set(defs[rel].values()) | sealed_defs(tree) for rel, tree in trees.items()}
    passed = passed_names(trees)
    imports: dict = {}    # 파일마다 한 번 — imported_names 의 답
    lines: dict = {}      # 함수마다 한 번 — {줄: (이름으로 읽은 것, 속성으로 읽은 것)}
    bindings: dict = {}   # 함수마다 한 번 — local_bindings 의 답
    out = []
    for e in edges:
        src, dst = by_id.get(e.get("source")), by_id.get(e.get("target"))
        if e.get("relation") not in CALL_RELATIONS or not src or not dst:
            continue
        rel = src.get("source_file")
        fn = fns.get(rel, {}).get(line_no(src.get("source_location")))
        call = line_no(e.get("source_location"))
        if fn is None or not fn.lineno <= call <= fn.end_lineno:
            continue
        dst_line = line_no(dst.get("source_location"))
        if dst.get("source_file") == rel and fn.lineno <= dst_line <= fn.end_lineno:
            continue   # 간선이 그 함수 안의 def 를 가리킨다 — 지역 이름이 바로 그것이다
        name = bare_name(str(dst.get("label") or ""))
        if (rel, fn.lineno) not in lines:
            lines[(rel, fn.lineno)] = by_line(fn)
        names, attrs = lines[(rel, fn.lineno)].get(call, (set(), set()))
        if name not in names or name in attrs:
            continue
        if (rel, fn.lineno) not in bindings:
            bindings[(rel, fn.lineno)] = local_bindings(fn)
        kinds = bindings[(rel, fn.lineno)].get(name, set())
        if not kinds or not kinds <= {"param", "bound"}:
            continue
        # 둘레 함수 밖으로 나가는 안쪽 def 는 넘겨받거나 돌려받아 이 지역 이름에 담겨 올 수 있다 — 그러면 간선이 맞다.
        # 그 def 가 다른 파일에 있고 부르는 파일이 그 모듈을 싣지 않으면 그 길이 없다.
        dst_file = str(dst.get("source_file") or "")
        named = reachable_only_by_name.get(dst_file)
        stem = dst_file.rsplit("/", 1)[-1].removesuffix(".py")
        if named is not None and dst_line not in named and (dst_file == rel or stem in imported_names(trees[rel], imports)):
            continue
        if "param" in kinds and (fn.name, name) in passed:
            continue   # 어딘가가 이 함수에 그 이름의 함수를 넘긴다 — 간선이 맞을 수 있다
        out.append((e, "param" if kinds == {"param"} else "bound"))
    return out


def edge_key(e: dict) -> tuple:
    return e.get("source"), e.get("target"), e.get("relation"), e.get("source_location")


def drop_edges(links: list, shadowed: list) -> list:
    """걷을 간선을 뺀 목록."""
    gone = {edge_key(e) for e, _ in shadowed}
    return [e for e in links if edge_key(e) not in gone]


def norm_name(name: str) -> str:
    """함수 이름표의 정규화 — graphify `ids.py` `normalize_id` 의 법을 따른다(판은 `graph.sh` 머리가 든다): casefold · NFKC 를
    멎을 때까지, 낱말이 아닌 것 전부 `_`, 겹치는 `_` 는 하나, 양 끝 `_` 는 뗀다. 유령 노드의 이름표와 함수 이름표를 견주는
    자리에만 쓴다. graphify 판을 올리면 그 함수와 견준다 — 어긋나면 이어 달기가 말없이 멈추고 검사
    `_check/skills/code-impact/check_dot_call_relink.py` 가 표본 그래프를 다시 지어야 잡는다."""
    s = name
    for _ in range(6):
        nxt = unicodedata.normalize("NFKC", s.casefold())
        if nxt == s:
            break
        s = nxt
    return re.sub(r"_+", "_", re.sub(r"[^\w]+", "_", s, flags=re.UNICODE)).strip("_")


def file_print(root: pathlib.Path, rel: str) -> str | None:
    """파일의 지문(sha256) — 못 읽으면 None. 기록의 file_sha 와 견는 자리에만 쓴다."""
    try:
        return hashlib.sha256((root / rel).read_bytes()).hexdigest()
    except (OSError, ValueError):
        return None


def relinked_dot_calls(root: pathlib.Path, nodes: list, links: list, record: dict) -> tuple[list, set, set]:
    """점 부름 유령 — `.ps1` 파일 노드에서 자리 없는 유령 노드로 가는 `imports_from` 간선. graphify 가 점 부름을 파일 싣기로
    읽어 낸 것이고, 유령의 이름표는 부른 함수 이름의 정규화다. 유령의 이름표가 그래프 안 파워셸 함수 이름의 정규화와 같고
    그 이름이 부르는 파일 하나(아니면 그 파일이 싣는 파일 하나)로 정해지면 유령 간선을 빼고 진짜 함수로 가는 `calls` 간선을
    단다. 이름이 여럿이고 한 자리로 안 모이면 추측하지 않고 그대로 둔다. 앞 판 기록의 간선 가운데 끝 노드가 있고 부르는 파일의
    지문이 그때와 같은 것도 여기서 다시 단다 — graphify 가 다시 내지 않은 판에서도 채우기가 같은 그래프를 내게 한다.
    ( 잇는 간선[], 걷을 유령 간선 자리[], 걷을 유령 노드 id[] )."""
    by_id = {n["id"]: n for n in nodes}
    funcs: dict = {}
    for n in nodes:
        label = str(n.get("label") or "")
        if label.endswith("()") and str(n.get("source_file") or "").endswith((".ps1", ".psm1")) and n.get("source_location"):
            funcs.setdefault(norm_name(label[:-2]), []).append(n)
    loaded: dict = {}
    for e in links:
        if e.get("relation") == "imports_from":
            src, tgt = by_id.get(e.get("source")), by_id.get(e.get("target"))
            if src and tgt and tgt.get("source_file"):
                loaded.setdefault(src["id"], set()).add(tgt["source_file"])
    linked = {(e["source"], e["target"]) for e in links if e.get("relation") in LINKED_RELATIONS}
    out, consumed, touched = [], set(), set()
    for e in links:
        if e.get("relation") != "imports_from":
            continue
        src, ghost = by_id.get(e.get("source")), by_id.get(e.get("target"))
        if not src or not ghost or ghost.get("source_location") or ghost.get("source_file"):
            continue
        if not str(src.get("source_file") or "").endswith(".ps1"):
            continue
        cands = funcs.get(norm_name(str(ghost.get("label") or ghost.get("id") or "")))
        if not cands:
            continue
        same = [n for n in cands if n.get("source_file") == str(src.get("source_file"))]
        pool = same or [n for n in cands if n.get("source_file") in loaded.get(src["id"], ())]
        if len(pool) != 1:
            continue
        pair = (e["source"], pool[0]["id"])
        consumed.add(edge_key(e))
        touched.add(ghost["id"])
        if pair not in linked:
            linked.add(pair)
            out.append({"source": e["source"], "target": pool[0]["id"], "relation": "calls", "confidence": CONFIDENCE,
                        "confidence_score": 1.0, "context": "dot-call", "source_file": e.get("source_file"),
                        "source_location": e.get("source_location"), "weight": 1.0, "_origin": ORIGIN})
    for x in record.get("relinked", []):
        e = x.get("edge") if isinstance(x, dict) else None
        if not isinstance(e, dict) or e.get("relation") != "calls" or e.get("_origin") != ORIGIN:
            continue
        if e.get("source") not in by_id or e.get("target") not in by_id:
            continue
        rel = str(e.get("source_file") or "")
        if not rel or x.get("file_sha") != file_print(root, rel):
            continue
        pair = (e["source"], e["target"])
        if pair in linked:
            continue
        linked.add(pair)
        out.append(e)
    remaining = {(e["source"], e["target"]) for e in links if edge_key(e) not in consumed}
    ghosts = {gid for gid in touched if not any(a == gid or b == gid for a, b in remaining)}
    return out, consumed, ghosts


def describe(nodes: list, pairs: list) -> list:
    """기록에 남길 꼴 — 사람이 읽는 부르는 쪽 · 불린 쪽 · 까닭과 원래 간선."""
    by_id = {n["id"]: n for n in nodes}

    def where(i: str) -> str:
        n = by_id.get(i, {})
        return f"{n.get('label', i)} {n.get('source_file', '?')}:{line_no(n.get('source_location'))}"

    return [{"caller": where(e["source"]), "callee": where(e["target"]), "call_line": e.get("source_location"), "why": why, "edge": e}
            for e, why in pairs]


def save(graph_path: pathlib.Path, graph: dict, record_path: pathlib.Path, record: dict) -> None:
    """기록에 쓸 그래프의 지문을 담아 기록을 먼저, 그래프를 나중에 쓴다 — 둘 다 임시 파일에 쓰고 바꿔 끼워 반쯤 쓴 파일이 안 남고,
    그래프를 못 쓰고 죽으면 지문이 안 맞아 「채우지 않은 판」으로 읽힌다."""
    data = json.dumps(graph, ensure_ascii=False).encode("utf-8")
    record = {**record, "graph_sha256": hashlib.sha256(data).hexdigest()}
    try:
        for path, body in ((record_path, json.dumps(record, ensure_ascii=False, indent=1).encode("utf-8")), (graph_path, data)):
            tmp = path.with_name(path.name + ".tmp")
            tmp.write_bytes(body)
            os.replace(tmp, path)
    except OSError as exc:
        raise Unfilled(f"못 썼다 — {exc}") from exc


def fill(graph_path: pathlib.Path) -> str:
    """graph.json 을 채우고 「더함 · 걷음」 한 줄을 낸다. 실패는 Unfilled."""
    record_path = graph_path.with_name(RECORD_NAME)
    (graph, _), record = load_graph(graph_path), load_record(record_path)
    nodes = graph["nodes"]
    file_of = {n["id"]: n.get("source_file") for n in nodes}
    trees, prints, unread = read_sources(graph_path.parent.parent, nodes)
    if unread and not trees:
        raise Unfilled(f"그래프가 가리키는 파이썬 {len(unread)} 개를 하나도 못 읽었다 — graph.json 이 저장소 뿌리의 graphify-out/ 에 있나")
    # graphify 의 그래프를 되살린다 — 우리가 더한 것을 빼고 앞 판에 걷은 것을 돌려놓는다. 그 위에서 매번 처음부터 판정하므로
    # 증명이 더 서지 않는 걷음은 저절로 돌아오고, 몇 번을 돌려도 같은 그래프가 된다.
    links = strip_ours(graph["links"])
    links += earlier_removed(record, links, file_of, prints)
    defs = {rel: module_defs(tree) for rel, tree in trees.items()}
    removed = shadowed_edges(nodes, links, trees, defs)
    kept = drop_edges(links, removed)
    added = add_edges(nodes, kept, resolve_calls(trees, defs))
    relinked, consumed, ghosts = relinked_dot_calls(graph_path.parent.parent, nodes, kept, record)
    graph["links"] = [e for e in kept if edge_key(e) not in consumed] + added + relinked
    if ghosts:
        graph["nodes"] = [n for n in nodes if n["id"] not in ghosts]
    save(graph_path, graph, record_path, {
        "origin": ORIGIN, "unread": unread,
        "added": describe(nodes, [(e, e["context"]) for e in added]),
        "relinked": [{**x, "file_sha": file_print(graph_path.parent.parent, str(x["edge"].get("source_file") or ""))}
                     for x in describe(nodes, [(e, e["context"]) for e in relinked])],
        "removed": [{**x, "file_sha": caller_print(file_of, prints, x["edge"])} for x in describe(nodes, removed)]})
    line = f"더함 {len(added)} · 걷음 {len(removed)}"
    if relinked:
        line += f" · 점 부름 {len(relinked)}"
    return line + (f" · 못 읽은 파이썬 {len(unread)}({', '.join(unread[:3])})" if unread else "")


def added_keys(graph: dict) -> set:
    """우리가 더한 간선만 affected 줄에 찍히는 꼴 {(부르는 쪽 이름표, 파일, 자리)}. graphify 의 부름 간선과 같은 꼴로 찍히는 것은
    뺀다 — 그 줄이 어느 간선으로 닿았는지 줄만으로는 못 가른다."""
    label = {n["id"]: str(n.get("label") or n["id"]) for n in graph["nodes"]}
    ours, theirs = set(), set()
    for e in graph["links"]:
        if e.get("relation") in CALL_RELATIONS:
            key = (label.get(e["source"], e["source"]), e.get("source_file"), e.get("source_location"))
            (ours if e.get("_origin") == ORIGIN else theirs).add(key)
    return ours - theirs


def direct_keys(graph: dict, lines: list) -> tuple[set, str, list]:
    """affected 의 머리 줄이 댄 노드를 바로 부르는 간선이 찍히는 꼴 {(부르는 쪽 이름표, 파일, 자리)} · 그 노드의 이름표 · 그 노드가
    정의된 파일들. 머리 줄이 없거나 그 이름표의 노드가 없으면 빈 셋."""
    head = next((AFFECTED_HEAD.match(x) for x in lines if AFFECTED_HEAD.match(x)), None)
    if not head:
        return set(), "", []
    label = {n["id"]: str(n.get("label") or n["id"]) for n in graph["nodes"]}
    targets = {i for i, x in label.items() if x == head["label"]}
    keys = {(label.get(e["source"], e["source"]), e.get("source_file"), e.get("source_location"))
            for e in graph["links"] if e.get("relation") in CALL_RELATIONS and e.get("target") in targets}
    homes = sorted({n["source_file"] for n in graph["nodes"] if n["id"] in targets and n.get("source_file")})
    return keys, head["label"], homes


def code_part(line: str) -> str:
    """줄에서 따옴표 밖의 `#` 주석(줄 머리이거나 빈칸 뒤)을 뗀 앞부분."""
    quote = ""
    for i, ch in enumerate(line):
        if quote:
            quote = "" if ch == quote else quote
        elif ch in "'\"":
            quote = ch
        elif ch == "#" and (i == 0 or line[i - 1].isspace()):
            return line[:i]
    return line


def call_lines(path: pathlib.Path, label: str) -> list:
    """파일에서 그 이름을 부르는 줄 번호 — 주석과 정의 줄은 뺀다. 메서드(`.m()`)는 `.m(` 꼴만. 못 읽으면 빈 목록."""
    name = re.escape(bare_name(label))
    dashed = path.suffix.lower() in DASHED_NAMES
    if label.startswith("."):
        call = re.compile(rf"\.{name}\s*\(")
    elif dashed:
        call = re.compile(rf"(?<![\w-]){name}(?![\w-])")
    else:
        call = re.compile(rf"(?<![\w.$]){name}\s*\(")
    define = re.compile(rf"^\s*(?:function|def|async\s+def)\s+{name}\b|^\s*{name}\s*\(\)\s*\{{?", re.IGNORECASE if dashed else 0)
    try:
        text = path.read_text(encoding="utf-8-sig", errors="replace").splitlines()
    except OSError:
        return []
    return [i for i, x in enumerate(text, 1) if call.search(code_part(x)) and not define.search(x)]


def mark(graph_path: pathlib.Path, lines: list) -> list:
    """affected 의 줄 가운데 우리가 더한 간선으로 닿은 줄 끝에 MARK 를 붙이고, 그 노드를 바로 부르는 파일마다 첫 줄 밑에 그 파일의
    다른 부름 줄(ALSO)을 단다 — 파일은 graph.json 곁 저장소 뿌리에서 읽는다. 나머지 줄은 그대로.
    그래프가 채운 판이 아니면(채운 뒤 graphify 가 다시 썼다) MARK 없이 그렇다는 줄을 끝에 단다."""
    graph, graph_print = load_graph(graph_path)
    filled = is_filled(graph_print, load_record(graph_path.with_name(RECORD_NAME)))
    keys = added_keys(graph) if filled else set()
    direct, target, homes = direct_keys(graph, lines)
    shown = {}
    for line in lines:
        m = AFFECTED_LINE.match(line)
        if m and (m["label"], m["file"], m["loc"]) in direct:
            shown.setdefault(m["file"], set()).add(line_no(m["loc"]))
    root = graph_path.resolve().parent.parent
    out, told = [], set()
    for line in lines:
        m = AFFECTED_LINE.match(line)
        out.append(line + MARK if m and (m["label"], m["file"], m["loc"]) in keys else line)
        if m and (m["label"], m["file"], m["loc"]) in direct and m["file"] not in told:
            told.add(m["file"])
            rest = [n for n in call_lines(root / m["file"], target) if n not in shown[m["file"]]]
            if rest:
                out.append(ALSO + " · ".join(f"L{n}" for n in rest))
    for home in (h for h in homes if h not in told):
        rest = [n for n in call_lines(root / home, target) if n not in shown.get(home, set())]
        if rest:
            out.append(f"- (간선 없음) {home}: " + " · ".join(f"L{n}" for n in rest))
    return out if filled else out + [STALE]


def main(argv: list) -> int:
    if len(argv) != 2 or argv[0] not in ("fill", "mark"):
        print(__doc__.split("\n\n")[1], file=sys.stderr)
        return 2
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8")
    graph_path = pathlib.Path(argv[1])
    try:
        if argv[0] == "fill":
            print(fill(graph_path))
        else:
            print("\n".join(mark(graph_path, sys.stdin.read().splitlines())))
    except Unfilled as exc:
        print(exc, file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
