"""코드 그래프에서 단위 폴더 하나의 손 · 손가락 뼈대를 그린다 — 조각의 자세한 칸은 파이썬 파일만 낸다.

    python -X utf8 -I tree.py <단위 폴더> [--root <저장소 뿌리>]

읽는 것은 ``<저장소 뿌리>/graphify-out/graph.json`` 하나다(저장소 뿌리는 안 주면 ``.git`` 이 선 가장 가까운 윗 폴더). 그래프를 짓고 채우는
일과 그래프가 지금 나무보다 낡았나의 판정은 그래프를 쓰는 스킬(code-impact)의 손이 든다 — 간선의 ``confidence`` 가 ``FILLED`` 면 소스의
구문 나무로 채운 간선(``+ast``)으로 읽고, 낡았으면 머리에 그 손이 낸 한 줄(``# ⚠``)을 싣는다.
내는 것(표준 출력, 단위 폴더 안의 코드만 — 훑기가 빼는 폴더(심은 표본 · 남의 도구 · 생성물)는 뺀다):
  1. 입구 — 맨 위 문장이 폴더 안의 것을 부르는 파일(``__main__`` 갈래가 있으면 명령), 그 파일 노드가 부름을 안 실은 명령 파일의
     ``main()``, 그리고 폴더 밖에서 확실한 간선(EXTRACTED · FILLED)으로 불리는 함수
  2. 나무 — 입구마다 부르는 쪽을 단마다(``calls`` · ``indirect_call``). 한 노드는 처음 닿은 자리에서만 펴고 다시 닿으면 ``↑`` 로 가리킨다.
     노드마다 파일:첫 줄-끝 줄 · 부르는 쪽 수 · 둘 넘게 부르면 [함께] · 파일을 넘으면 ``>파일`` · 짐작 간선이면 ``?INFERRED(근거)``
  3. 안 놓인 것 — 걸음이 안 닿은 부를 것과 폴더를 넘는 짐작 간선. 부를 것 표시가 하나도 없는 파일(채우지 않은 그래프의 PowerShell ·
     셸 — 채움이 그 표시를 단다)은 따로 댄다
  4. 그래프 밖 — 파일마다 모듈 수준 대문자 이름 · 짓는 패턴 · 글로 적은 파일 이름. 조각 사이 · 단위 사이 약속이 숨는 자리라 grep 으로 잇는다
  5. 들어오는 가리킴 — 폴더 밖 파일 가운데 노드가 폴더 안 노드를 가리키는 것(한 조각을 옮기면 함께 움직일 자리)
끝 줄은 ``.py`` 만 파이썬 구문 나무로 대고 다른 파일은 첫 줄만 낸다.
종료 — 0 그렸다 · 2 인자가 틀렸다(그래프가 없다 · 못 읽었다 · 폴더에 코드 노드가 없다 — 폴더에 코드 파일이 없으면 그렇다고, 있으면 그래프를
다시 짓는 명령을 댄다).
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import argparse  # noqa: E402
import ast  # noqa: E402
import json  # noqa: E402
import re  # noqa: E402
from collections import defaultdict  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'code-impact' / 'scripts'))   # 그래프 꼴의 임자 — 내준 이름만 싣는다

from graph_age import UPDATE, stale_line  # noqa: E402
from graph_shape import CALL_RELATIONS, CONFIDENCE, line_no, top_kind  # noqa: E402
from source_text import MAIN_GUARD  # noqa: E402
from sweep_base import LANG, repo_of, skipped  # noqa: E402

GRAPH = Path("graphify-out") / "graph.json"
POINTER_RELATIONS = CALL_RELATIONS + ("references", "imports", "imports_from", "inherits")
SURE = ("EXTRACTED", CONFIDENCE)
FILE_WORD = re.compile(r"""["']([\w.-]+\.(?:py|js|json|jsonl|md|txt|lock|xml|log|html))["']""")
EXIT_OK, EXIT_ARGS = 0, 2
NO_FACTS = {"ends": {}, "nested": {}, "names": [], "patterns": [], "files": [], "main": False}


def line_of(node: dict) -> int:
    """노드의 줄 번호 — 자리가 ``L<줄>`` 꼴이 아니면 0."""
    return line_no(node.get("source_location"))


def holds_code(folder: Path) -> bool:
    """폴더(훑기가 빼는 폴더는 뺀다) 아래에 코드 파일이 하나라도 있나."""
    return any(p.suffix in LANG and not any(skipped(x) for x in p.relative_to(folder).parts[:-1]) for p in folder.rglob("*"))


def load_graph(path: Path) -> dict:
    """graph.json — 못 읽거나 ``nodes`` · ``links`` 가 없으면 ``ValueError``."""
    try:
        graph = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise ValueError(f"그래프를 못 읽었다 — {exc}") from exc
    if not isinstance(graph, dict) or not isinstance(graph.get("nodes"), list) or not isinstance(graph.get("links") or graph.get("edges"), list):
        raise ValueError(f"그래프에 nodes · links 가 없다 — {path}")
    return graph


def py_facts(path: Path) -> dict:
    """파이썬 파일의 사실 — 정의의 첫 줄 → 끝 줄 · 안쪽 함수의 줄 → 둘레 함수 · 모듈 수준 대문자 이름 · 짓는 패턴 · 글로 적은 파일
    이름(줄과 함께) · ``__main__`` 갈래가 있나. 못 읽으면 ``OSError`` · ``SyntaxError`` · ``UnicodeDecodeError``."""
    text = path.read_text(encoding="utf-8")
    syntax = ast.parse(text)
    defs = (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)
    ends = {n.lineno: n.end_lineno for n in ast.walk(syntax) if isinstance(n, defs)}
    nested = {c.lineno: p.name for p in ast.walk(syntax) if isinstance(p, (ast.FunctionDef, ast.AsyncFunctionDef))
              for c in ast.walk(p) if c is not p and isinstance(c, (ast.FunctionDef, ast.AsyncFunctionDef))}
    names, patterns = [], []
    for n in syntax.body:
        targets = n.targets if isinstance(n, ast.Assign) else [n.target] if isinstance(n, ast.AnnAssign) else []
        for t in (x for tgt in targets for x in (tgt.elts if isinstance(tgt, ast.Tuple) else [tgt])):
            if isinstance(t, ast.Name) and t.id.isupper():
                is_pattern = isinstance(n.value, ast.Call) and getattr(n.value.func, "attr", "") == "compile"
                (patterns if is_pattern else names).append(t.id)
    files = sorted({(m.group(1), text.count("\n", 0, m.start()) + 1) for m in FILE_WORD.finditer(text)}, key=lambda x: (x[1], x[0]))
    return {"ends": ends, "nested": nested, "names": names, "patterns": patterns, "files": files, "main": bool(MAIN_GUARD.search(text))}


def parser() -> argparse.ArgumentParser:
    """명령의 인자 꼴 — 단위 폴더 · 저장소 뿌리."""
    ap = argparse.ArgumentParser(prog="tree.py", description=__doc__.split("\n\n")[0])
    ap.add_argument("folder", type=Path, help="뼈대를 그릴 단위 폴더")
    ap.add_argument("--root", type=Path, help="그래프가 사는 저장소 뿌리 — 안 주면 .git 이 선 가장 가까운 윗 폴더")
    return ap


class Skeleton:
    """그래프에서 읽은 단위 폴더 하나 — 폴더 안 코드 노드 · 파일마다의 사실 · 부름 간선(안쪽 · 들어오는 · 짐작) · 들어오는 가리킴."""

    def __init__(self, g: dict, root: Path, prefix: str):
        self.g, self.prefix = g, prefix
        self.nodes = {n["id"]: n for n in g["nodes"]}
        self.inside = {i for i, n in self.nodes.items() if n.get("file_type") == "code" and str(n.get("source_file") or "").startswith(prefix)
                       and not any(skipped(x) for x in Path(str(n["source_file"])[len(prefix):]).parts[:-1])}
        self.facts = {f: self._facts(root / f) for f in sorted({self.nodes[i]["source_file"] for i in self.inside})}
        self.callees, self.callers, self.doubtful = defaultdict(list), defaultdict(list), []
        self.pointers: dict[str, dict[str, int]] = defaultdict(lambda: defaultdict(int))
        for e in g.get("links") or g.get("edges") or []:
            self._take(e)
        self.drawn: dict[str, str] = {}

    @staticmethod
    def _facts(p: Path) -> dict:
        """파일 하나의 사실 — 파이썬이면 ``py_facts``, 아니면 빈 사실, 못 읽으면 그렇다는 표시."""
        try:
            return py_facts(p) if p.suffix == ".py" else dict(NO_FACTS)
        except (OSError, SyntaxError, UnicodeDecodeError):
            return dict(NO_FACTS, unread=True)

    def _take(self, e: dict) -> None:
        """간선 하나를 갈래에 넣는다 — 안쪽 부름 · 들어오는 확실한 부름 · 폴더를 넘는 짐작 부름 · 들어오는 가리킴."""
        s, t, rel = e["source"], e["target"], e.get("relation")
        sure = e.get("confidence") in SURE
        if rel in CALL_RELATIONS and s in self.inside and t in self.inside:
            self.callees[s].append(e)
            self.callers[t].append(e)
        elif rel in CALL_RELATIONS and (s in self.inside) != (t in self.inside) and self.nodes.get(s if t in self.inside else t, {}).get("source_file"):
            if not sure:
                self.doubtful.append(e)
            elif t in self.inside:
                self.callers[t].append(e)               # 밖에서 들어오는 확실한 부름 — 나가는 확실한 부름은 이 폴더의 뼈대 밖이다
        src_file = str(self.nodes.get(s, {}).get("source_file") or "")
        if rel in POINTER_RELATIONS and t in self.inside and src_file and not src_file.startswith(self.prefix) and (rel not in CALL_RELATIONS or sure):
            self.pointers[src_file][rel] += 1

    def where(self, i: str) -> str:
        """노드의 자리 — 파일 이름:첫 줄(-끝 줄)."""
        n = self.nodes[i]
        start = line_of(n)
        end = self.facts.get(n.get("source_file"), {}).get("ends", {}).get(start)
        return f"{Path(n['source_file']).name}:{start}" + (f"-{end}" if end and end != start else "")

    def n_callers(self, i: str) -> int:
        """노드를 부르는 쪽의 수(서로 다른 노드)."""
        return len({e["source"] for e in self.callers[i]})

    def starts(self) -> list[tuple[str, str]]:
        """입구 — (노드, 까닭). 맨 위 문장이 폴더 안의 것을 부르는 파일(``__main__`` 갈래가 있으면 명령), 그 파일 노드가 없는 명령 파일의
        ``main()``, 폴더 밖에서 확실히 불리는 부를 것."""
        tops = {self.nodes[i]["source_file"]: i for i in self.inside if top_kind(self.nodes[i]) and self.callees[i]}
        out = []
        for i in sorted(self.inside, key=lambda i: (self.nodes[i]["source_file"], line_of(self.nodes[i]), -top_kind(self.nodes[i]))):
            n = self.nodes[i]
            outside = sorted({self.nodes[e["source"]]["source_file"] for e in self.callers[i] if e["source"] not in self.inside})
            command = self.facts[n["source_file"]].get("main")
            if tops.get(n["source_file"]) == i:
                out.append((i, "명령" if command else "맨 위 문장"))
            elif n.get("label") == "main()" and command and n["source_file"] not in tops:
                out.append((i, "명령"))
            elif outside and n.get("_callable"):
                out.append((i, "밖에서 부름: " + " · ".join(outside)))
        return out

    def draw_tree(self, root_id: str) -> None:
        """입구 하나에서 내려가는 나무를 찍는다 — 처음 닿은 노드만 펴고, 다시 닿으면 ``↑`` 로 가리킨다."""
        stack = [(root_id, 0, None)]
        while stack:
            i, level, edge = stack.pop()
            n = self.nodes[i]
            mark = self._edge_marks(edge, n) if edge is not None else []
            pad = "  " * level
            if i in self.drawn:
                print(f"{pad}- {n['label']}  ↑ {self.drawn[i]}  {' '.join(mark)}".rstrip())
                continue
            k = self.n_callers(i)
            self.drawn[i] = self.where(i)
            print(f"{pad}- {n['label']}  {self.where(i)}  부르는 쪽 {k}{' [함께]' if k >= 2 else ''}  {' '.join(mark)}".rstrip())
            kids = sorted({e["target"]: e for e in self.callees[i]}.values(), key=lambda e: line_of(self.nodes[e["target"]]), reverse=True)
            stack += [(e["target"], level + 1, e) for e in kids]
        print()

    def _edge_marks(self, edge: dict, n: dict) -> list[str]:
        """간선의 표시 — 파일을 넘으면 ``>파일``, 채운 간선이면 ``+ast``, 짐작이면 ``?<확신>(근거)``."""
        mark = [">" + Path(n["source_file"]).name] if self.nodes[edge["source"]]["source_file"] != n["source_file"] else []
        if edge.get("confidence") == CONFIDENCE:
            mark.append("+ast")
        elif edge.get("confidence") != "EXTRACTED":
            mark.append(f"?{edge.get('confidence')}({edge.get('context', '')})")
        return mark

    def draw_unplaced(self) -> None:
        """안 놓인 것을 찍는다 — 걸음이 안 닿은 부를 것, 부를 것 표시가 없는 파일, 폴더를 넘는 짐작 간선."""
        left = sorted((i for i in self.inside if i not in self.drawn and self.nodes[i].get("_callable")),
                      key=lambda i: (self.nodes[i]["source_file"], line_of(self.nodes[i])))
        for i in left:
            parent = self.facts.get(self.nodes[i]["source_file"], {}).get("nested", {}).get(line_of(self.nodes[i]))
            why = (f"  ({parent}() 안의 함수 — 둘레가 부른다)" if parent else
                   "  (메서드 — 인스턴스로 부른다. 그래프는 obj.m() 을 안 잇는다)" if self.nodes[i]["label"].startswith(".") else "")
            print(f"- {self.nodes[i]['label']}  {self.where(i)}  부르는 쪽 {self.n_callers(i)}{why}")
        if not left:
            print("- (없음)")
        # graphify 는 어떤 말(PowerShell · 셸)에는 부를 것 표시를 안 단다(채움이 단다) — 표시가 없는 파일은 그리지도 안 놓인 것에 서지도
        # 않아 「비었다」로 읽히므로 따로 댄다
        marked = {self.nodes[i]["source_file"] for i in self.inside if self.nodes[i].get("_callable")}
        blind = sorted((i for i in self.inside if self.nodes[i]["source_file"] not in marked
                        and self.nodes[i]["label"] != Path(self.nodes[i]["source_file"]).name),
                       key=lambda i: (self.nodes[i]["source_file"], line_of(self.nodes[i])))
        if blind:
            print("### 못 잰 것 — 그래프가 부를 것을 하나도 안 표시한 파일(소스를 읽어 잇는다)")
            for i in blind:
                print(f"- {self.nodes[i]['label']}  {self.nodes[i]['source_file']}:{line_of(self.nodes[i])}")
        print("### 폴더를 넘는 짐작 간선(INFERRED — 손으로 연다)")
        for e in self.doubtful:
            s, t = self.nodes[e["source"]], self.nodes[e["target"]]
            print(f"- {s['label']} {s['source_file']}:{line_of(s)} -> {t['label']} {t['source_file']}:{line_of(t)}  "
                  f"({e.get('relation')} · {e.get('confidence')} · {e.get('context', '')} · 줄 {e.get('source_location')})")
        if not self.doubtful:
            print("- (없음)")

    def draw_outside(self) -> None:
        """그래프 밖의 사실을 파일마다 한 줄씩 찍는다 — 대문자 이름 · 짓는 패턴 · 글로 적은 파일 이름."""
        for f, x in self.facts.items():
            name = Path(f).name
            if x.get("unread"):
                print(f"- {name}: 못 읽었다")
                continue
            files = ", ".join(f"{w}:{ln}" for w, ln in x["files"])
            print(f"- {name}: 이름 {len(x['names'])} · 패턴 {len(x['patterns'])}" + (f" ({', '.join(x['patterns'])})" if x["patterns"] else "")
                  + (f" · 파일 이름 {files}" if files else ""))

    def draw_pointers(self) -> None:
        """들어오는 가리킴을 파일마다 한 줄씩 찍는다."""
        for f in sorted(self.pointers):
            print(f"- {f}: " + " · ".join(f"{r} {c}" for r, c in sorted(self.pointers[f].items())))
        if not self.pointers:
            print("- (없음)")


def main(argv: list[str] | None = None) -> int:
    """뼈대 한 장 — 그래프를 읽고 다섯 절을 차례로 찍는다."""
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    a = parser().parse_args(argv)
    folder = a.folder.resolve()
    root = a.root.resolve() if a.root else repo_of(folder)
    graph_path = root / GRAPH
    try:
        g = load_graph(graph_path)
        prefix = folder.relative_to(root).as_posix().rstrip("/") + "/"
    except ValueError as exc:
        print(stale_line(graph_path) if not graph_path.is_file() else f"못 읽었다: {exc}", file=sys.stderr)
        return EXIT_ARGS
    sk = Skeleton(g, root, prefix)
    if not sk.inside:
        print(f"{folder} 에는 코드 파일이 없다 — 그릴 뼈대가 없다" if not holds_code(folder) else
              f"{graph_path} 에 {prefix} 아래 코드 노드가 없다 — 다음: 저장소 뿌리에서 {UPDATE} 로 그래프를 지금 나무에 맞춘다", file=sys.stderr)
        return EXIT_ARGS
    starts = sk.starts()
    added = sum(1 for v in sk.callees.values() for e in v if e.get("confidence") == CONFIDENCE)
    print(f"# {prefix} 의 뼈대 — 그래프 {graph_path} (지은 판 {str(g.get('built_at_commit') or '?')[:8]})")
    print(f"# 코드 노드 {len(sk.inside)} · 안쪽 부름 간선 {sum(len(v) for v in sk.callees.values())}(그 가운데 구문 나무로 채운 간선 {added}, +ast 로 표시)")
    stale = stale_line(graph_path)
    if stale:
        print(f"# ⚠ {stale}")
    print("\n## 1. 입구")
    for i, why in starts:
        print(f"- {sk.nodes[i]['label']}  {sk.where(i)}  ({why})")
    print("\n## 2. 나무")
    for i, _ in starts:
        sk.draw_tree(i)
    print("## 3. 안 놓인 것")
    sk.draw_unplaced()
    print("\n## 4. 그래프 밖(grep 으로 잇는다)")
    sk.draw_outside()
    print("\n## 5. 들어오는 가리킴(폴더 밖 파일의 노드가 폴더 안 노드를 가리킨다)")
    sk.draw_pointers()
    return EXIT_OK


if __name__ == "__main__":
    raise SystemExit(main())
