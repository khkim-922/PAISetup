"""sh · PowerShell 의 점 소싱 · 띄우기 고리, 손이 같은 단위의 손을 싣는 자리, 단위를 넘는 싣기를 센다 — 모듈 고리의 표준 도구가 못 읽는 자리다.

파이썬 · JS 모듈의 고리는 이 손가락의 몫이 아니다 — JS 는 biome 이 재고, 파이썬은 표준 도구를 들이지 않아 「못 잼」 칸이다.
줄 — 갈래마다의 뜻과 칸은 ``COLS`` 가 든다(훑기가 ``COLS`` 줄로 찍는다). 단위를 넘는 싣기의 싣는 쪽은 참조 나무 어디든 세고, 그 단위의
검사가 제 단위를 싣는 것과 띄우기(``run``)는 안 센다.
못 보는 것: 지어 낸 문자열로 싣기, 프로세스로 띄우는 파이썬 · JS 의 부름, 점 소싱이 가져간 함수 이름. 맨 위 상수 · 함수 안 변수에 든 파일
이름을 ``spec_from_file_location`` 에 바로 대거나 도우미를 거쳐 대는 싣기, 도우미를 값으로 넘겨 남이 부르게 하는 싣기는 본다(``import_graph``).
"""
from __future__ import annotations

import sys
from pathlib import Path

from control import Control, no_rows, none_with, row_with
from import_graph import Graph, graph_of
from source_text import is_hand
from sweep_base import Field

COLS = {   # 이 손가락이 내는 줄의 갈래 → 뜻과 칸 — 훑기가 COLS 줄로 찍는다
    "CYCLE": "서로 점 소싱하거나 서로 띄우는 대상 sh · PowerShell 스크립트 묶음 — 단위 · 스크립트 수와 싣기 수 · 고리 안의 손 · 스크립트들",
    "HAND>HAND": "손(명령 파일)이 같은 단위의 손을 싣는다 — 자리 · 실리는 파일 · 가져간 이름 · 맨 위인가",
    "FINGER>HAND": "손가락(명령 아닌 모듈)이 같은 단위의 손을 싣는다(위로 싣기) — 자리 · 실리는 파일 · 가져간 이름 · 맨 위인가",
    "CROSS": "단위를 넘는 싣기 — 자리 · 싣는 쪽 임자 · 실리는 파일 · 꼴 · 가져간 이름",
}

READS = ("py", "js", "sh", "ps1")
SCRIPT_EXT = (".sh", ".ps1")      # 고리를 이 손가락이 재는 말 — 모듈 고리의 표준 도구가 못 읽는 점 소싱 · 띄우기


def cycles(edges: dict[Path, set[Path]]) -> list[list[Path]]:
    """강하게 이어진 묶음(Tarjan) 가운데 둘 넘는 것 — 묶음마다 자리 차례로."""
    index: dict[Path, int] = {}
    low: dict[Path, int] = {}
    stack: list[Path] = []
    on: set[Path] = set()
    out: list[list[Path]] = []
    counter = [0]

    def visit(v: Path) -> None:
        index[v] = low[v] = counter[0]
        counter[0] += 1
        stack.append(v)
        on.add(v)
        for w in sorted(edges.get(v, ())):
            if w not in index:
                visit(w)
                low[v] = min(low[v], low[w])
            elif w in on:
                low[v] = min(low[v], index[w])
        if low[v] == index[v]:
            comp = []
            while True:
                w = stack.pop()
                on.discard(w)
                comp.append(w)
                if w == v:
                    break
            if len(comp) > 1:
                out.append(sorted(comp))

    sys.setrecursionlimit(max(sys.getrecursionlimit(), 10000))
    for v in sorted(edges):
        if v not in index:
            visit(v)
    return out


def cycle_rows(fld: Field, g: Graph, hands: set[Path]) -> list[list[str]]:
    """``CYCLE`` 줄 — 대상 sh · PowerShell 스크립트 사이의 점 소싱 · 띄우기로 이은 고리마다 하나."""
    edges: dict[Path, set[Path]] = {}
    for ld in g.loads:
        if ld.src in g.target_set and ld.dst in g.target_set and ld.src.suffix in SCRIPT_EXT and ld.dst.suffix in SCRIPT_EXT:
            edges.setdefault(ld.src, set()).add(ld.dst)
    rows = []
    for comp in cycles(edges):
        members = set(comp)
        inside = [ld for ld in g.loads if ld.src in members and ld.dst in members]
        held = sorted(p.name for p in comp if p in hands)
        rows.append(["CYCLE", fld.owner(comp[0]), f"모듈 {len(comp)} · 싣기 {len(inside)}(함수 안 {sum(ld.lazy for ld in inside)})",
                     "고리 안의 손: " + (", ".join(held) or "없음"), " ↔ ".join(p.name for p in comp)])
    return rows


def hand_rows(fld: Field, g: Graph, hands: set[Path]) -> list[list[str]]:
    """``HAND>HAND`` · ``FINGER>HAND`` 줄 — 파이썬 · JS 모듈이 같은 단위의 손을 싣는 자리."""
    return [["HAND>HAND" if ld.src in hands else "FINGER>HAND", f"{fld.rel(ld.src)}:{ld.line}", fld.rel(ld.dst), ld.names_cell(),
             "함수 안" if ld.lazy else "맨 위"]
            for ld in g.loads
            if ld.src.suffix in (".py", ".js", ".mjs") and ld.dst in hands and fld.owner(ld.src) == fld.owner(ld.dst)]


def cross_rows(fld: Field, g: Graph) -> list[list[str]]:
    """``CROSS`` 줄 — 단위를 넘는 싣기마다 하나, 자리 차례로."""
    return sorted(["CROSS", f"{fld.rel(ld.src)}:{ld.line}", fld.owner(ld.src), fld.rel(ld.dst), ld.kind, ld.names_cell()]
                  for ld in g.loads if g.crossing(ld))


def run(fld: Field) -> list[list[str]]:
    """고리 · 손이 손을 싣기 · 단위를 넘는 싣기의 줄."""
    g = graph_of(fld)
    hands = {p for p in g.targets if is_hand(p, fld.read(p))}
    return cycle_rows(fld, g, hands) + hand_rows(fld, g, hands) + cross_rows(fld, g)


CONTROLS = [
    Control("+ 단위 alpha 의 손이 경로를 지어 단위 beta 의 shared_name 을 싣는다 — 단위를 넘는 싣기", "loads/pos",
            row_with("CROSS", "alpha/hand_a.py", "beta/beta_core.py", "shared_name")),
    Control("+ 단위 alpha 의 JS 가 require 로 단위 beta 의 모듈을 싣는다 — 단위를 넘는 싣기", "loads/pos",
            row_with("CROSS", "alpha/reach.js", "beta/beta_util.js", "require")),
    Control("+ ring_one.ps1 ↔ ring_two.ps1 은 서로 점 소싱한다 — 고리", "loads/pos", row_with("CYCLE", "ring_one.ps1", "ring_two.ps1")),
    Control("+ loop_a.sh ↔ loop_b.sh 는 서로 띄운다 — 고리", "loads/pos", row_with("CYCLE", "loop_a.sh", "loop_b.sh")),
    Control("- 서로 싣는 파이썬 모듈(py_one ↔ py_two)은 이 손가락의 고리가 아니다", "loads/pos", none_with("CYCLE", "py_one.py")),
    Control("+ 손 hand_b 가 같은 단위의 손 hand_a 를 싣는다", "loads/pos", row_with("HAND>HAND", "hand_b.py", "hand_a.py")),
    Control("+ 손 helper_hand 가 맨 위 상수에 든 이름을 도우미 load 에 넘겨 손 dash-hand 를 싣는다", "loads/pos",
            row_with("HAND>HAND", "helper_hand.py", "dash-hand.py", "함수 안")),
    Control("+ 손 direct_hand 가 맨 위 상수에 든 이름을 spec_from_file_location 에 바로 대어 손 dash-hand 를 싣는다", "loads/pos",
            row_with("HAND>HAND", "direct_hand.py", "dash-hand.py")),
    Control("- 싣는 부름 밖에 선 상수(helper_hand 의 NOTE_FILE = hand_a.py)는 싣기가 아니다", "loads/pos",
            none_with("HAND>HAND", "helper_hand.py", "hand_a.py")),
    Control("+ 손 local_hand 가 맨 위 상수를 함수 안 변수에 담아 spec_from_file_location 에 대어 손 dash-hand 를 싣는다", "loads/pos",
            row_with("HAND>HAND", "local_hand.py", "dash-hand.py", "함수 안")),
    Control("+ 손 local_hand 가 hand_a 를 가리키는 변수에서 with_name 의 글로 손 hand_b 를 싣는다 — 변수가 든 파일이 아니라 글이 댄 "
            "파일이 실린다", "loads/pos", row_with("HAND>HAND", "local_hand.py", "hand_b.py")),
    Control("+ 손 forward_hand 가 도우미 load 를 값으로 넘겨 guarded 가 부르게 해 손 dash-hand 를 싣는다", "loads/pos",
            row_with("HAND>HAND", "forward_hand.py", "dash-hand.py", "함수 안")),
    Control("- 곁의 모듈만 싣는 단위는 고리도 · 손 싣기도 · 단위 넘기도 없다", "loads/neg", no_rows()),
]
