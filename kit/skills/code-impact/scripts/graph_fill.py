"""graphify 가 지은 그래프에 빠진 부름(파이썬 · 파워셸 · 셸 · 자바스크립트)을 더하고 이름만 같아 잘못 이은 부름을 걷으며, affected 의 답에 채운 줄의 표시와 같은 파일의 다른 부름 줄을 단다 — 파이썬은 여기서 가리고, 스크립트는
`script_calls` · `js_calls` 가 가린다.

    python -X utf8 -I graph_fill.py fill <graphify-out/graph.json>
    python -X utf8 -I graph_fill.py mark <graphify-out/graph.json>  < graphify affected 의 출력
    python -X utf8 -I graph_fill.py gaps                             채움도 잇지 않는 부름(NOT_FILLED)을 한 줄로 — explain · affected 의 다음 줄이 싣는다

fill — graphify 의 그래프를 되살린 위에서 처음부터 판정한다: 앞 판에 우리가 더한 노드 · 간선은 빼고, 앞 판에 걷은 간선은 부르는
  파일이 그대로면 돌려놓는다(파일이 바뀌었으면 graphify 가 새로 낸 간선이 답이다). 몇 번을 돌려도 같은 그래프가 되고, 증명이 더
  서지 않는 걷음은 저절로 돌아온다.
  더하는 것 — 파이썬: 곁 모듈(부르는 파일과 같은 폴더의 .py. 거기 없으면 저장소에 그 이름의 .py 가 하나뿐일 때 그것 — `module_file`)을 `import 모듈 [as A]` 로 실어 `A.f()` · `A.C()` · `A.C.m()` 로 부르는
    자리와 `from 모듈 import f [as g]` 로 실어 `g()` · `C.m()` 로 부르는 자리. 부르는 함수가 그 이름을 매개변수 · 지역 이름으로 다시
    묶어도 더한다 — 모듈을 같은 이름으로 넘겨받는 꼴(`def f(args, inbox)`)이 흔하다. 맨 위 문장(`if __name__` 갈래 · lambda 안)의
    부름은 파일 노드에서 단다 — graphify 는 맨 위 문장의 부름을 잇지 않는다. 맨 위 문장이 같은 파일의 함수를 부르거나 값으로
    넘기는 자리(`main()` · `bx.cli(run)`)도 그 이름을 맨 위에서 다른 꼴로 묶지 않았으면 단다(넘김은 `indirect_call`).
    함수 안에서는 파이썬의 이름 찾기(안쪽 자리부터 · 둘레 class 는 건너뛰고 · global · nonlocal 을 따른다)로 정해지는 두 꼴을 단다 —
    이름으로 부른 `f()` 가 둘레 함수의 안쪽 def 를 가리키는 자리(더 안쪽 def 에서 부른 것도), 그리고 `x.m()` 의 x 가 class 꼬리표를
    단 매개변수(`x: C` · `x: "C"` · `x: C | None` · `x: Optional[C]`)이거나 `x = C(...)` 로 묶인 지역 이름인 자리. 그 이름을 묶은
    함수가 그것을 꼭 한 번 묶었고 안쪽 어디도 nonlocal 로 다시 묶지 않을 때만이다. C 는 같은 파일의 맨 위 class 이거나 `from 곁모듈
    import C` 로 실은 곁 모듈의 맨 위 class 이고, m 은 C 의 몸에 def 하나로 있어야 한다 — 물려받은 메서드는 짐작하지 않는다
  더하는 것 — 되부름 짝: 같은 파일의 맨 위 함수 둘이 서로를 이름으로 부르면 graphify 의 방향 없는 그래프에는 한 방향만 남는다 — 빠진
    방향을 단다(`mutual_calls`). 부른 이름을 그 함수가 제 자리에서 다시 묶지 않았을 때만이다
  더하는 것 — 파워셸 · 셸: 소스를 다시 읽어(`script_calls.py`) 부른 이름이 한 정의로 정해지는 부름을 단다 — 고르는 법은 그 파일
    머리말 「이름 고르기」. 맨 위 문장의 부름은 그 파일의 맨 위 노드(`graph_shape.top_kind`)에서 단다. graphify 가 구문 오류 뒤에서
    잃은 맨 위 함수는 노드로 올리고, 선 함수 노드에는 부를 것 표시(`_callable`)를 단다. 파워셸 점 부름(`. 함수`)을 graphify 가 파일
    싣기로 읽어 낸 유령(자리 없는 노드로 간 `imports_from`)은 같은 줄의 점 부름을 이었으면 걷는다
  더하는 것 — 자바스크립트 · HTML: 소스를 graphify 의 환경에서 다시 읽어(`js_reader.py`) 이름이 한 정의로 정해지는 부름을 단다 — 고르는 법은
    `js_calls.py` 머리말 「이름 고르기」. 페이지(HTML 이 싣는 고전 스크립트 · 안쪽 `<script>`)의 전역으로 부르기(`calls`) · 넘기기 · 배선 ·
    처리기 표(`indirect_call`), 화면 검사가 페이지 안에서 부르거나 갈아 끼운 전역(`check_calls`), fetch 의 경로가 닿는 서버의 손
    (`http_calls` — 같은 머리말 「문」). 맨 위 문장의 부름은 파일 노드에서 단다. HTML 안쪽 고전 스크립트의 맨 위 함수와 graphify 가 안 올린
    .js 의 맨 위 함수(`$` · 대소문자만 다른 이름)는 노드로 올린다
  걷는 것 — 파이썬 `calls` · `indirect_call` 간선 가운데, 부른 이름이 그 함수 안에서 매개변수나 지역 이름(대입 · with as · for ·
    except as · 안쪽 def · class)으로 묶여 다른 자리의 그 함수일 수 없는 것 — `*args` · `**kw` 로 받은 이름은 튜플 · 사전이라 늘 걷는다.
    그리고 부른 줄의 그 이름이 이름 찾기로 같은 파일의 다른 안쪽 def 로 꼭 정해지는 것(`rescoped` — graphify 는 같은 이름의 안쪽 def 가
    여럿이면 둘레 함수를 안 보고 하나로 잇는다) — 그 자리에 같은 부르는 쪽 · 줄 · 관계로 정해진 def 를 잇는다.
    그리고 graphify 가 `getattr(X, "이름")` 의 글자만 보고 그 이름의 함수로 짐작한 간선 가운데 X 가 그 함수의 모듈일 수 없는 것 —
    X 의 뿌리 이름이 import 로 묶인 이름이 아니고(`node._up` · `resp.fp` · `threading.local()` 에 담은 이름), 부르는 파일이 그 모듈을
    싣지 않고, 그 모듈을 부르는 함수에 넘기는 자리도 없을 때(`foreign_getattr_edges`). 거짓 간선은 진짜 부르는 쪽이 사라진 함수를 살려 보인다.
    파워셸 · 셸의 짐작(INFERRED) 부름 간선 가운데 같은 부르는 쪽의 그 이름을 소스로 다른 파일의 함수로 정한 것. 읽은 파워셸 · 셸
    파일에서 파워셸 · 셸 함수로 가는 부름 간선 가운데 그 함수의 파일이 부르는 파일과 함께 놓이지 않는 것(`unreached` — 내장 이름을 덮은
    함수 · 싣지 않은 파일의 같은 이름 함수. 확장자 없는 훅은 읽지 않아 그 간선을 둔다). 변수로 경로를 지어 파일 하나로 못 푸는 `.` ·
    `source` 줄(`. $Eye`)에서 graphify 가 낸 파일 싣기 간선과 그 유령 노드는 어느 파일도 싣지 않으므로 걷는다. 자바스크립트 부름 간선
    가운데 이름으로 닿을 수 없는 것(`js_calls.py` 머리말 「걷는 것」). 걷은 간선은 graph.json 곁의 기록 파일(RECORD_NAME)이 든다
  걷지 않는 것 — 증명이 안 서는 간선: 그 줄에 같은 이름의 속성(`x.이름`)이 있다 · 그 지역 이름을 import 나 그 이름을 다시 읽는 대입
    (`log = presses.log`)으로 묶었다 · global · nonlocal 로 밝혔다 · 간선이 그 함수 안의 def 를 가리킨다 · 간선이 둘레 함수 밖으로
    나가는 안쪽 def(돌려주거나 넘기거나 꾸민 def)를 가리키고 그 def 가 같은 파일이나 부르는 파일이 싣는 모듈에 있다 — 넘겨받거나
    돌려받아 같은 이름에 담겨 올 수 있어 간선이 맞을 수 있다 · 매개변수인데 어딘가가 그 함수에 같은 이름의 값을 넘긴다(`handle(log)`) ·
    파워셸 · 셸에서 이름을 한 정의로 정하지 못했다
  안 하는 것 — ``NOT_FILLED`` 가 든다
mark — affected 의 줄 가운데 우리가 더한 간선으로 닿은 줄 끝에 표시(MARK)를 붙이고, 물은 노드를 바로 부르는 파일마다 그 파일의
  다른 부름 줄을 한 줄(ALSO)로 단다 — graphify 는 (부르는 쪽, 불리는 쪽) 한 쌍에 첫 줄 하나만 남긴다. 그 노드가 정의된 파일의
  부름 줄은 간선이 없어도 「(간선 없음)」 줄로 댄다 — 채움도 못 이은 부름(이름을 한 정의로 못 정했다)이 거기 남는다.
  나머지는 그대로 낸다.

내는 것 — fill 은 「더함 N · 걷음 M」 한 줄(점 부름을 이어 단 판은 「· 점 부름 K」, 함수 노드를 올린 판은 「· 함수 노드 J」, 자바스크립트
  간선을 단 판은 「· 자바스크립트 A · 검사 B · 문 C」 가운데 선 것이 뒤따르고, 못 읽은 .py 가 있으면 그 수와 앞의 셋, PowerShell 구문 나무로
  못 읽어 글로 읽은 파워셸이 있으면 그 까닭, 자바스크립트를 못 읽었으면 그 까닭) — 걷음은 지금 걷혀 있는 간선 전부다.
  종료 0 채웠다 · 2 못 채웠다(그래프 · 기록을 못 읽거나 못 썼다 · 파이썬을 하나도 못 읽었다 — 파일은 그대로다).
"""

from __future__ import annotations

import ast
import functools
import hashlib
import json
import os
import pathlib
import re
import sys
import unicodedata
from collections.abc import Iterable
from typing import NamedTuple

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))   # -I 로 돌면 이 폴더가 sys.path 에 없다 — 곁의 graph_shape 를 싣는다

import js_calls  # noqa: E402
import script_calls  # noqa: E402
from graph_shape import CALL_RELATIONS, CHECK_RELATION, CONFIDENCE, DOOR_RELATION, line_no, top_kind  # noqa: E402

ORIGIN = "code-impact-fill"          # 우리가 더한 간선의 `_origin` — 다음 판이 이 값으로 제 것을 걷는다
RECORD_NAME = "graph-fill.json"      # 걷은 간선 · 더한 간선의 기록. graph.json 곁에 산다
NOT_FILLED = ("class 가 적히지 않은 객체의 메서드 부름(꼬리표 없는 매개변수 · `x = C(...)` 한 번이 아닌 이름 · `C(...).m()` · 물려받은 메서드) · "
              "메서드를 값으로 넘기는 자리(`Timer(s, self._wall)`) · 같은 이름의 파일이 둘 넘는 다른 폴더의 모듈 · 표(사전)로 골라 부르는 함수 · "
              "파워셸 · 셸 · 자바스크립트에서 한 정의로 못 정한 이름(같은 이름이 함께 실린 파일 · 한 페이지에 여럿 있다 · 변수 경로로 실었다 · "
              "화면 검사가 부른 이름의 정의가 페이지마다 다르다 — `$`) · 자바스크립트의 메서드 부름(`zone.add()` · `this.m()`) · "
              "변수 · 표에 담았다 꺼내 부르는 함수(`const g = f` · `T[k]()` · 부름의 인자가 아닌 객체 `{k: f}`) · 부름 결과를 담은 이름(`const f = debounce(g)`) · "
              "HTML 속성 처리기(`onclick=\"…\"`) · 모듈 스크립트(`<script type=module>`) · 경로가 변수인 fetch(`fetch(url)`) · "
              "데코레이터로 경로를 고르는 서버(`@app.route`)")
MARK = "  [FILLED — 소스의 구문 나무로 채운 부름]"
STALE = "(그래프가 채운 판이 아니다 — 곁 모듈 · 파워셸 · 셸 · 자바스크립트 부름이 빠졌을 수 있다. update 를 다시 돌린다)"
LINKED_RELATIONS = CALL_RELATIONS + ("references",)   # 이 관계로 이미 이어진 짝에는 더하지 않는다
CALLABLE = (ast.FunctionDef, ast.AsyncFunctionDef)
COMPS = (ast.ListComp, ast.SetComp, ast.DictComp, ast.GeneratorExp)
SCOPES = (*CALLABLE, ast.Lambda, ast.ClassDef, *COMPS)
OTHER = ("other",)   # `own_binds` 의 꼴 — def · class · 매개변수 · `x = C(...)` · from import 밖의 묶음
AFFECTED_LINE = re.compile(rf"^- (?P<label>.+) \[(?:{'|'.join(map(re.escape, CALL_RELATIONS))})\] (?P<file>.+):(?P<loc>L\d+)$")
AFFECTED_HEAD = re.compile(r"^Affected nodes for (?P<label>.+)$")
ALSO = "    같은 파일의 다른 부름 줄 — "   # graphify 는 (부르는 쪽, 불리는 쪽) 한 쌍에 간선 하나 · 첫 줄만 남긴다
DASHED_NAMES = (".ps1", ".psm1", ".sh", ".bash")   # 이름에 `-` 가 드는 언어 — 낱말 경계에 `-` 를 넣는다
SCRIPT_EXTS = script_calls.PS_EXTS + script_calls.SH_EXTS
ARGUMENT_RELATION = "indirect_call"   # 값으로 넘긴 자리의 간선 관계 — add_edges 가 ARGUMENT 꼴에 단다
ARGUMENT = "argument"   # 함수를 값으로 넘긴 자리 — graphify 가 `indirect_call` 간선의 context 에 다는 값을 따른다
# 꼴 → 간선 관계. 여기 없는 꼴은 `calls` 다 — 자바스크립트의 넘기기(배선 · 처리기 표)는 값으로 넘긴 자리, 검사 · 문은 제 관계
RELATION_OF = {ARGUMENT: ARGUMENT_RELATION, js_calls.WIRING: ARGUMENT_RELATION, js_calls.TABLE: ARGUMENT_RELATION,
               js_calls.CHECK: CHECK_RELATION, js_calls.REPLACE: CHECK_RELATION, js_calls.DOOR: DOOR_RELATION}
GETATTR = "getattr"     # `getattr(X, "이름")` 의 글자로 짐작한 자리 — graphify 가 `indirect_call` 간선의 context 에 다는 값을 따른다
DEF_RELATION = {"ps1": "contains", "sh": "defines", "bash": "defines"}   # graphify 가 파일 노드와 그 함수를 잇는 관계 — 말마다 다르다
# fill 의 한 줄이 따로 세는 자바스크립트 간선 — 이름 → 꼴들(None 은 그 밖의 꼴 — 부르기 · 넘기기 · 배선 · 처리기 표)
JS_COUNTS = {"자바스크립트": None, "검사": (js_calls.CHECK, js_calls.REPLACE), "문": (js_calls.DOOR,)}


class Unfilled(Exception):
    """그래프나 기록을 못 읽거나 못 썼다 — 종료 2."""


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
    if not isinstance(record, dict) or not isinstance(record.get("removed"), list):
        raise Unfilled(f"채우기 기록의 꼴이 아니다 — {path}")
    return record


def strip_ours(items: list) -> list:
    """앞 판에 우리가 더한 간선 · 노드를 뺀 목록. graphify 는 갱신 때 이것을 남기며 confidence 만 바꾸고, 소스가 바뀌어도 안 걷는다."""
    return [e for e in items if e.get("_origin") != ORIGIN]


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


def module_files(rels: Iterable[str]) -> dict:
    """{모듈 이름: 그 이름의 .py 경로들}."""
    out: dict = {}
    for rel in rels:
        out.setdefault(rel.rsplit("/", 1)[-1].removesuffix(".py"), []).append(rel)
    return out


def module_file(rel: str, name: str, files: dict) -> str:
    """``rel`` 이 ``import name`` 으로 싣는 파일 — 같은 폴더의 것이 먼저고, 없으면 저장소에 하나뿐인 그 이름의 파일이다(스킬은 서로의 폴더를 sys.path 에
    넣고 싣는다). 둘 넘게 있거나 표준 라이브러리의 이름이면 못 정해 빈 글자."""
    beside = f"{rel.rsplit('/', 1)[0]}/{name}.py" if "/" in rel else f"{name}.py"
    there = files.get(name, [])
    if beside in there:
        return beside
    return there[0] if len(there) == 1 and name not in sys.stdlib_module_names else ""


def module_defs(tree: ast.Module) -> dict:
    """한 모듈이 맨 위에 둔 이름 {`f` · `C` · `C.m`: 정의 줄}. 안쪽 def 와 맨 위가 아닌 정의는 안 든다."""
    table = {}
    for n in tree.body:
        if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            table[n.name] = n.lineno
        if isinstance(n, ast.ClassDef):
            table.update({f"{n.name}.{m.name}": m.lineno for m in n.body if isinstance(m, (ast.FunctionDef, ast.AsyncFunctionDef))})
    return table


def module_bound(tree: ast.Module) -> set:
    """모듈의 맨 위 자리(def · class · lambda · 내포식 안은 빼고)에서 def · class 밖의 꼴로 묶인 이름 — 대입 · for · with as ·
    except as · import. 이 이름은 맨 위 정의가 아닌 값을 담을 수 있다."""
    out: set = set()

    def walk(node: ast.AST) -> None:
        for child in ast.iter_child_nodes(node):
            if isinstance(child, SCOPES):
                continue
            if isinstance(child, ast.Name) and isinstance(child.ctx, (ast.Store, ast.Del)):
                out.add(child.id)
            elif isinstance(child, (ast.Import, ast.ImportFrom)):
                out.update((a.asname or a.name).split(".")[0] for a in child.names)
            elif isinstance(child, ast.ExceptHandler) and child.name:
                out.add(child.name)
            walk(child)

    walk(tree)
    return out


def resolve_calls(trees: dict, defs: dict, sites: dict | None = None) -> list:
    """곁 모듈을 거쳐 부르는 자리와 맨 위 문장이 같은 파일의 정의를 부르는 자리 — (부르는 파일, 감싼 def 들의 줄(안쪽부터 · 맨 위 문장이면 빈 튜플),
    불린 파일, 불린 정의 줄, 부른 줄, 꼴) 목록. `defs` 는 파일마다 `module_defs` 의 답이다. 실은 이름이 어느 파일인가는
    `module_file` 이 정한다. 모듈 밖(맨 위 정의가 아닌 것) · 상대 import ·
    점이 든 모듈 이름은 풀지 않는다. 맨 위 문장의 같은 파일 부름(`if __name__` 갈래의 `main()` · `run()`)은 그 이름을 맨 위에서
    def · class 말고 다른 꼴로 묶지 않았을 때만 잇는다 — graphify 는 맨 위 문장의 부름을 잇지 않는다. 함수 안의 이름 찾기는
    `scoped_calls` 가 하고, `sites` 를 주면 거기에 이름 자리마다의 답을 담는다."""
    out, files = [], module_files(defs)
    for rel, tree in trees.items():
        imports = [n for n in ast.walk(tree) if isinstance(n, (ast.Import, ast.ImportFrom))]
        aliases = {(a.asname or a.name): at for n in imports if isinstance(n, ast.Import) for a in n.names if (at := module_file(rel, a.name, files))}
        froms = {(a.asname or a.name): (at, a.name) for n in imports
                 if isinstance(n, ast.ImportFrom) and not n.level and (at := module_file(rel, n.module, files)) for a in n.names}
        own = {k for k in defs.get(rel, {}) if "." not in k} - module_bound(tree)

        def visit(node: ast.AST, owners: tuple, hidden: frozenset, rel: str = rel, aliases: dict = aliases, froms: dict = froms,
                  own: set = own) -> None:
            # hidden — 맨 위 문장 안의 lambda 매개변수 · 내포식 변수로 묶여 맨 위 정의를 가리키지 않는 이름
            for child in ast.iter_child_nodes(node):
                here = (child.lineno, *owners) if isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef)) else owners
                inner = hidden | scope_names(child)
                mine = own - inner
                if isinstance(child, ast.Call):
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
                    elif not owners and isinstance(f, ast.Name) and f.id in mine and len(chain) <= 1:
                        mod, how = rel, "module level"
                        line = defs[rel].get(f"{f.id}.{chain[0]}") if chain else defs[rel][f.id]
                    if mod and line:
                        out.append((rel, owners, mod, line, child.lineno, how))
                    if not owners:   # 맨 위 문장이 같은 파일의 함수를 값으로 넘긴다(`bx.cli(run, p)`) — graphify 가 함수 안에서 잇는 꼴
                        out.extend([(rel, (), rel, defs[rel][a.id], child.lineno, ARGUMENT) for a in child.args + [k.value for k in child.keywords]
                                if isinstance(a, ast.Name) and a.id in mine])
                visit(child, here, inner)
        visit(tree, (), frozenset())
        out.extend(scoped_calls(rel, tree, trees, files, sites))
    return out


class Scope(NamedTuple):
    """이름을 묶는 자리 하나(모듈 · def · lambda · class · 내포식)와 그 자리가 제 몫으로 묶는 이름 — `own_binds` 의 답."""
    node: ast.AST
    binds: dict
    glob: frozenset
    nonloc: frozenset


@functools.cache
def own_binds(node: ast.AST) -> Scope:
    """한 자리가 제 몫으로 묶는 이름 {이름: [꼴]} 과 global · nonlocal 로 밝힌 이름. 꼴 — ("def", 줄) · ("class", 줄) ·
    ("param", 꼬리표) · ("new", C) `x = C(...)` · `x: T = C(...)` · ("from", 모듈, 점 수, 이름) `from 모듈 import 이름` · OTHER 그 밖의
    묶음(대입 · for · with as · except as · del · import · match · `:=` · 값 없는 꼬리표 선언 · `*args` · `**kw`). 안쪽 자리(def · lambda ·
    class 의 몸 · 내포식)의 묶음은 안 든다 — 내포식 안의 `:=` 만 둘레 자리에 묶여 든다. 내포식은 제 for 변수만 묶는다."""
    binds: dict = {}
    glob, nonloc = set(), set()

    def put(name: str, how: tuple) -> None:
        binds.setdefault(name, []).append(how)

    if isinstance(node, COMPS):
        for g in node.generators:
            for name in target_names(g.target):
                put(name, OTHER)
        return Scope(node, binds, frozenset(), frozenset())
    if isinstance(node, (*CALLABLE, ast.Lambda)):
        a = node.args
        for x in a.posonlyargs + a.args + a.kwonlyargs:
            put(x.arg, ("param", x.annotation))
        for x in (a.vararg, a.kwarg):
            if x:
                put(x.arg, OTHER)

    def walk(children: list) -> None:
        for c in children:
            if isinstance(c, (*CALLABLE, ast.ClassDef, ast.Lambda)):
                if not isinstance(c, ast.Lambda):
                    put(c.name, ("def" if isinstance(c, CALLABLE) else "class", c.lineno))
                walk(outer_parts(c))
                continue
            if isinstance(c, COMPS):
                for n in ast.walk(c):
                    if isinstance(n, ast.NamedExpr):
                        put(n.target.id, OTHER)
                continue
            made = constructed(c)
            if made:
                put(made[0], ("new", made[1]))
                walk([c.value])
                continue
            if isinstance(c, ast.Name) and isinstance(c.ctx, (ast.Store, ast.Del)):
                put(c.id, OTHER)
            elif isinstance(c, ast.ImportFrom):
                for a in c.names:
                    put(a.asname or a.name, ("from", c.module or "", c.level, a.name))
            elif isinstance(c, ast.Import):
                for a in c.names:
                    put((a.asname or a.name).split(".")[0], OTHER)
            elif isinstance(c, (ast.ExceptHandler, ast.MatchAs, ast.MatchStar)) and c.name:
                put(c.name, OTHER)
            elif isinstance(c, ast.MatchMapping) and c.rest:
                put(c.rest, OTHER)
            elif isinstance(c, ast.Global):
                glob.update(c.names)
            elif isinstance(c, ast.Nonlocal):
                nonloc.update(c.names)
            walk(list(ast.iter_child_nodes(c)))

    walk(inner_parts(node))
    return Scope(node, binds, frozenset(glob), frozenset(nonloc))


def outer_parts(node: ast.AST) -> list:
    """def · lambda · class · 내포식 가운데 둘레 자리에서 셈하는 부분 — 꾸밈 · 기본값 · 꼬리표 · 바탕 class · 내포식의 첫 이터러블."""
    if isinstance(node, COMPS):
        return [node.generators[0].iter]
    if isinstance(node, ast.ClassDef):
        return node.decorator_list + node.bases + [k.value for k in node.keywords]
    a = node.args
    parts = a.defaults + [d for d in a.kw_defaults if d is not None]
    if isinstance(node, CALLABLE):
        every = a.posonlyargs + a.args + a.kwonlyargs + [v for v in (a.vararg, a.kwarg) if v]
        parts += node.decorator_list + [x.annotation for x in every if x.annotation] + ([node.returns] if node.returns else [])
    return parts


def inner_parts(node: ast.AST) -> list:
    """자리의 몸 — 그 자리의 이름으로 셈하는 부분. 내포식은 첫 이터러블(`outer_parts`)을 뺀 나머지다."""
    if isinstance(node, ast.Lambda):
        return [node.body]
    if isinstance(node, COMPS):
        first, *rest = node.generators
        body = [node.key, node.value] if isinstance(node, ast.DictComp) else [node.elt]
        return body + [first.target, *first.ifs, *rest]
    return list(node.body)


def constructed(node: ast.AST) -> tuple | None:
    """`x = C(...)` · `x: T = C(...)` 이면 (x, C) — 과녁이 이름 하나이고 값이 이름으로 부른 것일 때만. 아니면 None."""
    if isinstance(node, ast.Assign) and len(node.targets) == 1:
        target = node.targets[0]
    elif isinstance(node, ast.AnnAssign) and node.value is not None:
        target = node.target
    else:
        return None
    value = node.value
    if isinstance(target, ast.Name) and isinstance(value, ast.Call) and isinstance(value.func, ast.Name):
        return target.id, value.func.id
    return None


def resolve(name: str, stack: list) -> Scope | None:
    """`stack`(모듈부터 안쪽으로)의 가장 안쪽 자리에서 쓴 이름이 가리키는 묶음의 자리 — 파이썬의 이름 찾기를 따른다: 안쪽부터, 둘레
    class 는 건너뛰고(class 몸에서 바로 쓴 이름만 그 class 를 본다), global 은 모듈로, nonlocal 은 바깥으로. 아무 자리도 안 묶으면 None."""
    for i in range(len(stack) - 1, -1, -1):
        s = stack[i]
        if isinstance(s.node, ast.ClassDef) and i != len(stack) - 1:
            continue
        if name in s.glob:
            return stack[0]
        if name in s.nonloc:
            continue
        if name in s.binds:
            return s
    return None


def only(scope: Scope | None, name: str) -> tuple | None:
    """그 자리가 이름을 꼭 한 번 묶었으면 그 꼴 — 안쪽 자리 어디서도 그 이름을 nonlocal 로 밝혀 다시 묶을 길이 없을 때만. 아니면 None."""
    if scope is None or not isinstance(scope.node, CALLABLE):
        return None
    how = scope.binds.get(name, [])
    return how[0] if len(how) == 1 and name not in nonlocal_below(scope.node) else None


@functools.cache
def nonlocal_below(fn: ast.AST) -> frozenset:
    """함수 안(안쪽 자리까지)에서 nonlocal 로 밝힌 이름 — 안쪽 def 가 둘레의 이름을 다시 묶을 수 있다."""
    return frozenset(x for n in ast.walk(fn) if isinstance(n, ast.Nonlocal) for x in n.names)


def stated_class(note: ast.AST | None) -> str | None:
    """매개변수 꼬리표가 적은 class 이름 — `C` · `"C"` · `C | None` · `Optional[C]`. 다른 꼴이면 None."""
    if isinstance(note, ast.Constant) and isinstance(note.value, str):
        try:
            note = ast.parse(note.value, mode="eval").body
        except SyntaxError:
            return None
    if isinstance(note, ast.Name):
        return note.id
    if isinstance(note, ast.BinOp) and isinstance(note.op, ast.BitOr):
        sides = [x for x in (note.left, note.right) if not (isinstance(x, ast.Constant) and x.value is None)]
        return stated_class(sides[0]) if len(sides) == 1 else None
    if isinstance(note, ast.Subscript) and (getattr(note.value, "id", None) or getattr(note.value, "attr", None)) == "Optional":
        return stated_class(note.slice)
    return None


def scoped_calls(rel: str, tree: ast.Module, trees: dict, files: dict, sites: dict | None = None) -> list:
    """이름 찾기로 정해지는 함수 안의 부름 — `resolve_calls` 와 같은 꼴의 목록. 두 꼴만 잇고, 묶음이 꼭 한 번이 아니면 안 잇는다.
    inner def — 이름으로 부른 `f()` 가 둘레 함수의 안쪽 def 를 가리킨다(그 함수가 그 이름을 그 def 로만 묶었다).
    stated class — `x.m()` 의 x 가 둘레 함수에서 class 꼬리표를 단 매개변수이거나 `x = C(...)` 로만 묶였고, C 가 같은 파일의 맨 위
      class 이거나 `from 곁모듈 import C` 로 실은 곁 모듈의 맨 위 class 이며, m 을 C 의 몸이 def 하나로 둔다(물려받은 메서드는 안 짐작한다).
    `sites` 를 주면 읽은 이름마다 {(파일, 줄, 이름): {그 이름이 가리키는 안쪽 def 의 줄 · 정해지지 않으면 None}} 을 담는다 — 속성으로
    쓴 이름(`x.이름`)은 None 이다. `rescoped_edges` 가 읽는다."""
    out = []

    def inner_def(name: str, stack: list) -> int | None:
        """그 자리에서 쓴 이름이 꼭 한 번 def 로 묶인 안쪽 def 를 가리키면 그 def 의 줄. 아니면 None."""
        how = only(resolve(name, stack), name)
        return how[1] if how and how[0] == "def" else None

    def class_home(name: str, stack: list) -> tuple | None:
        """그 자리에서 쓴 class 이름이 가리키는 맨 위 class — (파일, ClassDef). 못 정하면 None."""
        s = resolve(name, stack)
        how = s.binds.get(name, []) if s else []
        if len(how) != 1:
            return None
        if how[0][0] == "class" and isinstance(s.node, ast.Module):
            home, line = rel, how[0][1]
        elif how[0][0] == "from" and not how[0][2] and (home := module_file(rel, how[0][1], files)):
            there = own_binds(trees[home]).binds.get(how[0][3], [])
            if len(there) != 1 or there[0][0] != "class":
                return None
            line = there[0][1]
        else:
            return None
        cls = next((n for n in trees[home].body if isinstance(n, ast.ClassDef) and n.lineno == line), None)
        return (home, cls) if cls else None

    def target(call: ast.Call, stack: list) -> tuple | None:
        f = call.func
        if isinstance(f, ast.Name):
            line = inner_def(f.id, stack)
            return (rel, line, "inner def") if line else None
        if not (isinstance(f, ast.Attribute) and isinstance(f.value, ast.Name)):
            return None
        s = resolve(f.value.id, stack)
        how = only(s, f.value.id)
        if not how or how[0] not in ("param", "new"):
            return None
        at = next(i for i, x in enumerate(stack) if x is s)
        # 꼬리표는 def 의 둘레에서, `C(...)` 는 그 함수 안에서 셈한다
        name, where = (stated_class(how[1]), stack[:at]) if how[0] == "param" else (how[1], stack[:at + 1])
        home = class_home(name, where) if name else None
        method = own_binds(home[1]).binds.get(f.attr, []) if home else []
        return (home[0], method[0][1], "stated class") if len(method) == 1 and method[0][0] == "def" else None

    def walk(children: list, stack: list, owners: tuple) -> None:
        for c in children:
            hit = target(c, stack) if isinstance(c, ast.Call) else None
            if hit:
                out.append((rel, owners, *hit[:2], c.lineno, hit[2]))
            if sites is not None and isinstance(c, ast.Name) and isinstance(c.ctx, ast.Load):
                sites.setdefault((rel, c.lineno, c.id), set()).add(inner_def(c.id, stack))
            elif sites is not None and isinstance(c, ast.Attribute):
                sites.setdefault((rel, c.lineno, c.attr), set()).add(None)
            if isinstance(c, (*CALLABLE, ast.Lambda, ast.ClassDef, *COMPS)):
                walk(outer_parts(c), stack, owners)
                walk(inner_parts(c), [*stack, own_binds(c)], (c.lineno, *owners) if isinstance(c, CALLABLE) else owners)
            else:
                walk(list(ast.iter_child_nodes(c)), stack, owners)

    walk(tree.body, [own_binds(tree)], ())
    return out


def scope_names(node: ast.AST) -> frozenset:
    """lambda 의 매개변수와 내포식의 변수 — 그 자리 안에서 이 이름은 바깥 정의가 아니다. 다른 꼴이면 빈 셋."""
    if isinstance(node, ast.Lambda):
        a = node.args
        return frozenset(x.arg for x in a.posonlyargs + a.args + a.kwonlyargs + [v for v in (a.vararg, a.kwarg) if v])
    if isinstance(node, (ast.ListComp, ast.SetComp, ast.DictComp, ast.GeneratorExp)):
        return frozenset(x for g in node.generators for x in target_names(g.target))
    return frozenset()


def node_at(nodes: list) -> dict:
    """{(파일, 정의 줄): 노드 id} — 같은 자리에 노드가 여럿이면 부를 수 있는 것(`_callable`)을 고른다."""
    at = {}
    for n in nodes:
        key = (n.get("source_file"), line_no(n.get("source_location")))
        if key[1] and (key not in at or n.get("_callable")):
            at[key] = n["id"]
    return at


def top_nodes(nodes: list) -> dict:
    """{파일: 맨 위 문장의 부름을 싣는 노드 id} — 고르는 법은 `top_kind`."""
    best: dict = {}
    for n in nodes:
        kind = top_kind(n)
        if kind and kind > best.get(n["source_file"], (0, ""))[0]:
            best[n["source_file"]] = (kind, n["id"])
    return {rel: i for rel, (_, i) in best.items()}


def place(nodes: list, calls: list) -> list:
    """풀린 부름을 노드로 옮긴다 — (부르는 노드, 불린 노드, 부른 파일, 부른 줄, 꼴) 목록. 부르는 쪽은 감싼 정의 가운데 노드가 있는
    가장 안쪽이고(graphify 가 노드로 안 올린 안쪽 함수의 부름은 둘레가 든다), 맨 위 문장이면 그 파일의 맨 위 노드다. 감싼 정의가
    있는데 어느 것도 노드가 없거나 불린 쪽에 노드가 없으면 뺀다 — 맨 위 노드로 떨구면 함수 안의 부름이 맨 위 문장으로 읽힌다."""
    at, tops = node_at(nodes), top_nodes(nodes)
    out = []
    for src_f, chain, dst_f, dst_l, call_l, how in calls:
        s = next((at[(src_f, x)] for x in chain if (src_f, x) in at), None) if chain else tops.get(src_f)
        t = at.get((dst_f, dst_l))
        if s and t and s != t:
            out.append((s, t, src_f, call_l, how))
    return out


def mutual_calls(nodes: list, links: list, trees: dict) -> list:
    """같은 파일의 맨 위 함수 둘이 서로를 이름으로 부르는데 그래프에 한 방향만 선 짝의 빠진 방향 — (부르는 노드, 불린 노드, 부른 파일,
    부른 줄, "mutual") 목록. graphify 의 그래프는 방향 없는 단순 그래프라 한 쌍에 간선 하나만 남아, 되부름 짝(손과 손가락이 서로
    부르는 꼴)은 한쪽 부름을 통째로 잃는다. 부른 이름을 그 함수가 제 자리에서 다시 묶지 않았고(`local_bindings`) 모듈 맨 위에서 def 말고
    다른 꼴로 묶이지 않았을 때(`module_bound`)만 단다 — 안쪽 def · lambda · class 안의 부름은 보지 않는다."""
    at = node_at(nodes)
    pairs = {(e.get("source"), e.get("target")) for e in links if e.get("relation") in CALL_RELATIONS}
    out = []
    for rel, tree in trees.items():
        bound = module_bound(tree)
        tops = {f.name: f for f in tree.body if isinstance(f, CALLABLE) and f.name not in bound}
        for name, fn in tops.items():
            src, local, seen = at.get((rel, fn.lineno)), local_bindings(fn), set()
            stack = list(ast.iter_child_nodes(fn))
            while src and stack:
                node = stack.pop()
                if isinstance(node, (*CALLABLE, ast.Lambda, ast.ClassDef)):
                    continue
                stack.extend(ast.iter_child_nodes(node))
                if not (isinstance(node, ast.Call) and isinstance(node.func, ast.Name)):
                    continue
                callee = node.func.id
                dst = at.get((rel, tops[callee].lineno)) if callee in tops and callee != name and callee not in local else None
                if dst and dst not in seen and (dst, src) in pairs and (src, dst) not in pairs:
                    seen.add(dst)
                    out.append((src, dst, rel, node.lineno, "mutual"))
    return out


def add_edges(links: list, placed: list) -> list:
    """노드로 옮긴 부름 가운데 그래프에 없는 짝을 우리 표시를 단 `calls` 간선으로 낸다. 짝마다 하나, 처음 부른 줄로.
    이미 부름 · 참조로 이어진 짝은 건너뛴다 — graphify 는 짝 하나에 간선 하나만 싣는다."""
    linked = {(e["source"], e["target"]) for e in links if e.get("relation") in LINKED_RELATIONS}
    out = []
    for s, t, src_f, call_l, how in sorted(placed, key=lambda c: (c[2], c[3], c[0], c[1])):
        if (s, t) not in linked:
            linked.add((s, t))
            out.append({"source": s, "target": t, "relation": RELATION_OF.get(how, "calls"),
                        "confidence": CONFIDENCE, "confidence_score": 1.0,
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
    꼴 — param 매개변수 · packed `*args` · `**kw`(늘 튜플 · 사전이라 함수를 못 담는다) · bound 대입 · with as · for · except as ·
    안쪽 def · class · rebind 그 이름을 다시 읽는 대입 ·
    import 함수 안 import · declared global · nonlocal."""
    found: dict = {}

    def put(names: list, kind: str) -> None:
        for name in names:
            found.setdefault(name, set()).add(kind)

    a = fn.args
    put([x.arg for x in a.posonlyargs + a.args + a.kwonlyargs], "param")
    put([v.arg for v in (a.vararg, a.kwarg) if v], "packed")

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
    (간선, 꼴) 목록 — 꼴은 param · bound · packed. 증명이 안 서면 안 낸다(머리말 「걷지 않는 것」). `defs` 는 파일마다 `module_defs` 의 답이다."""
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
        if kinds == {"packed"}:
            out.append((e, "packed"))   # 튜플 · 사전이다 — 넘겨받거나 돌려받은 함수일 길이 없다
            continue
        kinds = {"bound" if k == "packed" else k for k in kinds}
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


def _is_getattr(c: ast.AST) -> bool:
    return isinstance(c, ast.Call) and isinstance(c.func, ast.Name) and c.func.id == "getattr"


def root_name(expr: ast.AST) -> str | None:
    """식이 읽는 개체의 뿌리 이름 — `a.b[0]` · `a.b()` · `getattr(a, "b")` 는 a. 이름에 닿지 않으면(글자 · lambda) None."""
    while True:
        if isinstance(expr, (ast.Attribute, ast.Subscript)):
            expr = expr.value
        elif isinstance(expr, ast.Call):
            expr = expr.args[0] if _is_getattr(expr) and expr.args else expr.func
        else:
            return expr.id if isinstance(expr, ast.Name) else None


def import_bound(tree: ast.Module) -> set:
    """파일 어디서든 import 문이 묶는 이름 — `import a.b` 는 a, `import a as c` · `from a import b as c` 는 c."""
    out = set()
    for n in ast.walk(tree):
        if isinstance(n, ast.Import):
            out |= {a.asname or a.name.split(".")[0] for a in n.names}
        elif isinstance(n, ast.ImportFrom):
            out |= {a.asname or a.name for a in n.names}
    return out


def foreign_getattr_edges(nodes: list, links: list, trees: dict) -> list:
    """graphify 가 `getattr(X, "이름")` 의 글자만 보고 그 이름의 함수로 짐작한 부름 간선 가운데, X 가 불린 함수의 모듈일 수 없음이
    증명되는 것 — (간선, "getattr") 목록. 증명은 셋이 다 설 때다: 그 줄의 같은 글자 getattr 마다 X 의 뿌리 이름이 import 로 묶인 이름이
    아니다 · 부르는 파일이 불린 함수의 모듈을 싣지 않는다(`imported_names`) · 어디서도 그 모듈 이름을 부르는 함수에 넘기지 않는다
    (`passed_names`). 그 줄에서 같은 글자 getattr 를 못 찾거나 뿌리 이름에 닿지 않으면 안 걷는다."""
    by_id = {n["id"]: n for n in nodes}
    fns = {rel: {f.lineno: f.name for f in ast.walk(tree) if isinstance(f, CALLABLE)} for rel, tree in trees.items()}
    imports: dict = {}
    bound: dict = {}
    passed = None
    out = []
    for e in links:
        if e.get("context") != GETATTR or e.get("relation") not in CALL_RELATIONS:
            continue
        src, dst = by_id.get(e.get("source"), {}), by_id.get(e.get("target"), {})
        rel = src.get("source_file")
        tree = trees.get(rel)
        if tree is None:
            continue
        name, call = bare_name(str(dst.get("label") or "")), line_no(e.get("source_location"))
        sites = [c for c in ast.walk(tree) if _is_getattr(c) and c.lineno == call and len(c.args) >= 2
                 and isinstance(c.args[1], ast.Constant) and c.args[1].value == name]
        stem = str(dst.get("source_file") or "").rsplit("/", 1)[-1].removesuffix(".py")
        if not sites or stem in imported_names(tree, imports):
            continue
        roots = {root_name(c.args[0]) for c in sites}
        if rel not in bound:
            bound[rel] = import_bound(tree)
        if None in roots or roots & bound[rel]:
            continue
        if passed is None:
            passed = passed_names(trees)
        if (fns.get(rel, {}).get(line_no(src.get("source_location"))), stem) in passed:
            continue   # 이 함수에 그 모듈을 넘기는 자리가 있다 — 매개변수가 그 모듈일 수 있다
        out.append((e, "getattr"))
    return out


def rescoped_edges(nodes: list, links: list, sites: dict, trees: dict) -> list:
    """파이썬 부름 간선 가운데 부르는 함수 안에서 그 이름이 이름 찾기로 같은 파일의 다른 안쪽 def 로 정해지는 것 — graphify 는 같은 이름의
    안쪽 def 가 여럿이면 둘레 함수를 안 보고 하나로 잇는다. (간선, "rescoped", 맞는 노드) 목록. 부르는 함수의 줄 안에서 그 이름을 쓴 자리가
    모두 이름으로 쓰여 한 안쪽 def 로 꼭 정해질 때만이다(`scoped_calls` 의 `sites` — 속성으로 쓴 자리가 하나라도 있으면 안 걷는다.
    graphify 는 한 짝에 간선 하나만 남기므로 다른 자리의 맞는 부름이 그 간선에 실렸을 수 있다). 채움은 걷은 간선 자리에 같은 부르는 쪽 ·
    줄 · 관계로 맞는 노드를 잇는다."""
    by_id, at = {n["id"]: n for n in nodes}, node_at(nodes)
    spans = {rel: {f.lineno: f.end_lineno for f in ast.walk(tree) if isinstance(f, CALLABLE)} for rel, tree in trees.items()}
    out = []
    for e in links:
        src, dst = by_id.get(e.get("source"), {}), by_id.get(e.get("target"), {})
        rel, start = src.get("source_file"), line_no(src.get("source_location"))
        end = spans.get(rel, {}).get(start)
        if e.get("relation") not in CALL_RELATIONS or not end:
            continue
        name = bare_name(str(dst.get("label") or ""))
        got = set().union(*(sites.get((rel, n, name), set()) for n in range(start, end + 1)))
        right = at.get((rel, next(iter(got)))) if len(got) == 1 and None not in got else None
        if right and right != e.get("target"):
            out.append((e, "rescoped", right))
    return out


def edge_key(e: dict) -> tuple:
    return e.get("source"), e.get("target"), e.get("relation"), e.get("source_location")


def drop_edges(links: list, shadowed: list) -> list:
    """걷을 간선을 뺀 목록."""
    gone = {edge_key(e) for e, _ in shadowed}
    return [e for e in links if edge_key(e) not in gone]


def norm_name(name: str) -> str:
    """함수 이름표의 정규화 — graphify `ids.py` `normalize_id` 의 법을 따른다: casefold · NFKC 를 멎을 때까지, 낱말이 아닌 것
    전부 `_`, 겹치는 `_` 는 하나, 양 끝 `_` 는 뗀다. 유령 노드의 이름표와 함수 이름표를 견주는 자리에만 쓴다. 이 값은 graphify 판에
    묶인다 — 올리는 차례는 `references/SOURCES.md` 「판 고르기」."""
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


def read_scripts(root: pathlib.Path, nodes: list) -> tuple[dict, dict, str]:
    """그래프 노드가 가리키는 파워셸 · 셸 파일의 부름 사실 {경로: script_calls.Facts} · 내용의 지문 {경로: sha256} · 파워셸을 못 읽은
    까닭(읽었으면 빈 글)."""
    rels = sorted({str(n.get("source_file") or "") for n in nodes} - {""})
    facts, why = script_calls.read_powershell(root, [r for r in rels if r.endswith(script_calls.PS_EXTS)])
    facts.update(script_calls.read_shell(root, [r for r in rels if r.endswith(script_calls.SH_EXTS)]))
    prints = {rel: p for rel in facts if (p := file_print(root, rel))}
    return facts, prints, why


def script_def_nodes(nodes: list, facts: dict) -> list:
    """파워셸 · 셸 파일의 맨 위 함수 정의 가운데 graphify 가 노드로 안 올린 것의 노드 — graphify 의 읽기가 그 앞 줄에서 구문 오류를 내면
    뒤의 함수를 통째로 잃는다. 안쪽 정의(함수 · 스크립트 블록 안)는 graphify 도 안 올려 올리지 않는다. 우리 노드는 `_origin` 이
    우리 값이라 다음 판이 걷고 다시 짓는다. 그래프에 이미 선 함수 노드에는 부를 것 표시(`_callable`)를 단다 — graphify 는 이 두 말의
    함수에 그 표시를 안 단다. 같은 파일에 같은 이름의 노드가 다른 줄에 있으면 올리지 않는다 — 그래프가 파일보다 낡았을 뿐이고
    (갱신이 그 파일을 다시 읽는다) 올리면 한 함수가 노드 둘이 된다."""
    have = {(n.get("source_file"), line_no(n.get("source_location")), script_calls.key_of(bare_name(str(n.get("label") or "")),
            str(n.get("source_file") or ""))): n for n in nodes if str(n.get("label") or "").endswith("()")}
    named = {(rel, key) for rel, _, key in have}
    files = {n.get("source_file"): n for n in nodes if top_kind(n) == 1}
    ids = {n["id"] for n in nodes}
    out = []
    for rel, f in sorted(facts.items()):
        for name, start, _, nested in f.defs:
            node = have.get((rel, start, script_calls.key_of(name, rel)))
            if node is not None:
                node["_callable"] = True
                continue
            home = files.get(rel)
            if nested or home is None or (rel, script_calls.key_of(name, rel)) in named:
                continue
            nid = f"{home['id']}_{norm_name(name)}"
            nid = nid if nid not in ids else f"{nid}_l{start}"
            ids.add(nid)
            out.append({"id": nid, "label": f"{name}()", "file_type": "code", "source_file": rel, "source_location": f"L{start}",
                        "community": home.get("community"), "community_name": home.get("community_name"), "_callable": True,
                        "_origin": ORIGIN})
    return out


def script_def_edges(nodes: list, added: list) -> list:
    """더한 함수 노드를 그 파일 노드에 다는 간선 — graphify 가 파일과 함수를 잇는 관계(DEF_RELATION)를 따른다."""
    files = {n.get("source_file"): n["id"] for n in nodes if top_kind(n) == 1}
    return [{"source": files[n["source_file"]], "target": n["id"], "relation": DEF_RELATION[n["source_file"].rsplit(".", 1)[-1]],
             "confidence": "EXTRACTED", "confidence_score": 1.0, "source_file": n["source_file"],
             "source_location": n["source_location"], "weight": 1.0, "_origin": ORIGIN} for n in added]


def same_name_edges(nodes: list, links: list, placed: list) -> list:
    """파워셸 · 셸의 짐작 부름 간선 가운데, 같은 부르는 쪽의 그 이름이 다른 함수로 정해진 것 — graphify 는 다른 파일의 같은 이름
    함수를 이름만으로 잇는다(INFERRED). 소스로 그 이름이 가리키는 정의를 정했으면 다른 자리의 같은 이름으로 간 간선은 헛간선이다.
    (간선, 꼴) 목록. 정하지 못한 이름의 간선과, 정한 정의와 같은 파일로 간 간선(그래프가 파일보다 낡아 줄만 다르다)은 둔다."""
    by_id = {n["id"]: n for n in nodes}

    def key(i: str) -> tuple:
        n = by_id.get(i, {})
        rel = str(n.get("source_file") or "")
        return rel.endswith(script_calls.PS_EXTS), script_calls.key_of(bare_name(str(n.get("label") or "")), rel)

    sure = {(s, key(t)): t for s, t, src_f, _, _ in placed if src_f.endswith(SCRIPT_EXTS)}
    out = []
    for e in links:
        s, t = e.get("source"), e.get("target")
        x = sure.get((s, key(t)), t)
        if (e.get("relation") in CALL_RELATIONS and e.get("confidence") == "INFERRED"
                and by_id.get(x, {}).get("source_file") != by_id.get(t, {}).get("source_file")):
            out.append((e, "same-name"))
    return out


def unreached_edges(nodes: list, links: list, facts: dict) -> list:
    """파워셸 · 셸 함수로 가는 부름 간선 가운데, 부르는 쪽이 읽은 스크립트 파일인데 그 함수의 파일이 함께 놓이는 파일(`script_calls.together`)에
    없는 것 — 그 파일 안에서 그 이름은 그 정의로 풀릴 길이 없다(내장 이름을 한 파일이 덮어쓴 함수 · 싣지 않은 파일의 같은 이름 함수).
    (간선, 꼴) 목록. 확장자 없는 훅 · 못 읽은 파일에서 오는 간선은 읽은 사실이 없어 둔다."""
    by_id = {n["id"]: n for n in nodes}
    near = script_calls.together(facts)
    out = []
    for e in links:
        src, dst = by_id.get(e.get("source"), {}), by_id.get(e.get("target"), {})
        caller, home = src.get("source_file"), dst.get("source_file")
        if (e.get("relation") in CALL_RELATIONS and str(dst.get("label") or "").endswith("()")
                and caller in facts and home in facts and home not in near.get(caller, ())):
            out.append((e, "unreached"))
    return out


def dot_ghosts(nodes: list, links: list, placed: list) -> tuple[set, set]:
    """점 부름 유령 — graphify 는 파워셸의 `. 함수` 를 파일 싣기로 읽어 그 파일 노드에서 자리 없는 유령 노드로 `imports_from` 간선을
    내고, 유령의 이름표는 부른 함수 이름의 정규화다. 소스로 이어 단 점 부름과 파일 · 줄 · 이름이 같은 유령 간선과, 그 간선을 걷으면
    남는 간선이 없는 유령 노드. ( 걷을 간선 자리, 걷을 노드 id )."""
    by_id = {n["id"]: n for n in nodes}
    dots = {(src_f, f"L{line}", norm_name(bare_name(str(by_id[t].get("label") or "")))) for _, t, src_f, line, how in placed
            if how == "dot-call"}
    consumed, touched = set(), set()
    for e in links:
        ghost = by_id.get(e.get("target"), {})
        if (e.get("relation") == "imports_from" and not ghost.get("source_file") and not ghost.get("source_location")
                and (e.get("source_file"), e.get("source_location"), norm_name(str(ghost.get("label") or ghost.get("id") or ""))) in dots):
            consumed.add(edge_key(e))
            touched.add(ghost["id"])
    remaining = {x for e in links if edge_key(e) not in consumed for x in (e.get("source"), e.get("target"))}
    return consumed, touched - remaining


def variable_sources(root: pathlib.Path, nodes: list, links: list, facts: dict) -> tuple[set, set]:
    """변수로 지은 싣기 — 읽은 스크립트 파일의 `.` · `source` 줄 가운데 경로에 변수 마디가 남아 파일 하나로 못 풀리는 줄(`. $Eye` · `. "$dir/$x.sh"`)은
    어느 파일도 싣지 않는다. graphify 가 그 줄에서 낸 `imports_from` 간선(유령 노드 · 이름만 맞은 파일)과, 그 간선을 걷으면 남는 간선이
    없는 유령 노드. 줄의 경로는 `script_calls.load_target` 이 풀어 보는 같은 말로 푼다 — 풀리는 줄(`. "$PSScriptRoot/x.ps1"` · `. (Join-Path …)`)은
    둔다. ( 걷을 간선 자리, 걷을 노드 id )."""
    known = set(facts)
    lines: dict = {}
    consumed, touched = set(), set()
    for e in links:
        rel, at = e.get("source_file"), line_no(e.get("source_location"))
        if e.get("relation") != "imports_from" or rel not in facts or not at:
            continue
        if rel not in lines:
            try:
                lines[rel] = (root / rel).read_text(encoding="utf-8-sig", errors="replace").splitlines()
            except OSError:
                lines[rel] = []
        text = lines[rel][at - 1] if at <= len(lines[rel]) else ""
        m = script_calls.SOURCE_LINE.match(text)
        if (m and "$" in m["path"] and not any(script_calls.load_target(rel, path, known) for no, path in facts[rel].loads if no == at)
                and not script_calls.load_target(rel, m["path"].strip("\"'"), known)):
            consumed.add(edge_key(e))
            touched.add(e.get("target"))
    remaining = {x for e in links if edge_key(e) not in consumed for x in (e.get("source"), e.get("target"))}
    ghost = {n["id"] for n in nodes if not n.get("source_file") and not n.get("source_location")}
    return consumed, (touched & ghost) - remaining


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
    root = graph_path.parent.parent
    (graph, _), record = load_graph(graph_path), load_record(record_path)
    nodes = strip_ours(graph["nodes"])
    trees, prints, unread = read_sources(root, nodes)
    if unread and not trees:
        raise Unfilled(f"그래프가 가리키는 파이썬 {len(unread)} 개를 하나도 못 읽었다 — graph.json 이 저장소 뿌리의 graphify-out/ 에 있나")
    facts, script_prints, ps_why = read_scripts(root, nodes)
    prints.update(script_prints)
    new_nodes = script_def_nodes(nodes, facts)
    nodes += new_nodes
    js_facts, js_why = js_calls.read_js(root, sorted({str(n.get("source_file") or "") for n in nodes
                                                      if str(n.get("source_file") or "").lower().endswith(js_calls.JS_EXTS)}
                                                     | set(js_calls.listed_pages(graph_path))))
    prints.update({rel: p for rel in js_facts if (p := file_print(root, rel))})
    js_nodes, js_node_edges = js_calls.def_nodes(nodes, js_facts, norm_name)
    nodes += js_nodes
    file_of = {n["id"]: n.get("source_file") for n in nodes}
    # graphify 의 그래프를 되살린다 — 우리가 더한 것을 빼고 앞 판에 걷은 것을 돌려놓는다. 그 위에서 매번 처음부터 판정하므로
    # 증명이 더 서지 않는 걷음은 저절로 돌아오고, 몇 번을 돌려도 같은 그래프가 된다.
    links = strip_ours(graph["links"])
    links += earlier_removed(record, links, file_of, prints)
    defs = {rel: module_defs(tree) for rel, tree in trees.items()}
    sites: dict = {}
    placed = place(nodes, resolve_calls(trees, defs, sites) + script_calls.resolve(facts)
                   + js_calls.resolve(js_facts, nodes) + js_calls.doors(js_facts, trees, nodes))
    removed = shadowed_edges(nodes, links, trees, defs) + same_name_edges(nodes, links, placed)
    rescoped = rescoped_edges(nodes, links, sites, trees)
    gone = {edge_key(e) for e, _ in removed}
    for e, why in (unreached_edges(nodes, links, facts) + foreign_getattr_edges(nodes, links, trees)
                   + [(e, why) for e, why, _ in rescoped] + js_calls.stray_edges(nodes, links, js_facts, root, CALL_RELATIONS)):
        if edge_key(e) not in gone:
            gone.add(edge_key(e))
            removed.append((e, why))
    placed += [(e["source"], right, file_of[e["source"]], line_no(e.get("source_location")),
                ARGUMENT if e["relation"] == ARGUMENT_RELATION else "inner def") for e, _, right in rescoped if right != e["source"]]
    kept = drop_edges(links, removed)
    consumed, ghosts = dot_ghosts(nodes, kept, placed)
    var_consumed, var_ghosts = variable_sources(root, nodes, kept, facts)
    consumed, ghosts = consumed | var_consumed, ghosts | var_ghosts
    kept = [e for e in kept if edge_key(e) not in consumed]
    added = add_edges(kept, placed + mutual_calls(nodes, kept, trees))
    graph["links"] = kept + script_def_edges(nodes, new_nodes) + js_node_edges + added
    graph["nodes"] = [n for n in nodes if n["id"] not in ghosts]
    save(graph_path, graph, record_path, {
        "origin": ORIGIN, "unread": unread, "powershell": ps_why, "javascript": js_why,
        "javascript_unread": js_calls.Model(js_facts).unread_pages(),
        "added": describe(nodes, [(e, e["context"]) for e in added]),
        "removed": [{**x, "file_sha": caller_print(file_of, prints, x["edge"])} for x in describe(nodes, removed)]})
    dots = sum(1 for e in added if e["context"] == "dot-call")
    line = f"더함 {len(added)} · 걷음 {len(removed)}"
    line += f" · 점 부름 {dots}" if dots else ""
    raised = len(new_nodes) + sum(1 for n in js_nodes if n["label"].endswith("()"))
    line += f" · 함수 노드 {raised}" if raised else ""
    from_js = [e["context"] for e in added if str(e["source_file"]).lower().endswith(js_calls.JS_EXTS + js_calls.HTML_EXTS)]
    named = {x for ks in JS_COUNTS.values() if ks for x in ks}
    js = {k: sum(1 for c in from_js if (c in ks if ks else c not in named)) for k, ks in JS_COUNTS.items()}
    line += "".join(f" · {k} {v}" for k, v in js.items() if v)
    line += f" · 못 읽은 파이썬 {len(unread)}({', '.join(unread[:3])})" if unread else ""
    line += f" · 파워셸 글로만 읽음({ps_why})" if ps_why else ""
    return line + (f" · 자바스크립트 못 읽음({js_why})" if js_why else "")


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
    if path.suffix.lower() in js_calls.JS_EXTS + js_calls.HTML_EXTS:   # 자바스크립트 — 셸의 `이름() {` 꼴은 맨 부름 `이름();` 과 겹친다
        define = re.compile(rf"^\s*(?:export\s+(?:default\s+)?)?(?:async\s+)?function\*?\s+{name}\b|^\s*(?:export\s+)?(?:const|let|var)\s+{name}\s*=")
    else:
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
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8")
    if argv == ["gaps"]:
        print(NOT_FILLED)
        return 0
    if len(argv) != 2 or argv[0] not in ("fill", "mark"):
        print(__doc__.split("\n\n")[1], file=sys.stderr)
        return 2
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
