"""코드 파일 하나를 어느 파일이 부르고 그 파일이 어느 파일에 기대는지를, 이웃마다 맡은 일 한 줄과 주고받는 이름으로 낸다.

부르는 쪽 — ``graph_look.py`` 가 파일 물음과, 코드 파일을 처음 읽는 순간(훅 ``shell-slip.py``)에 부른다.
그래프는 파일에서 위로 올라가며 처음 만나는 ``graphify-out/graph.json`` 이다. 짓지도 고치지도 않는다 — 지은 때의 연결이라, 그 뒤에 고친
파일이면 그렇다고 적는다. 문서가 코드의 이름을 적은 것은 부름으로 안 친다. 맡은 일은 이웃 파일의 머리말 첫 문장이다(파이썬은 맨 위 글, 그 밖은 맨 위 주석).
update 가 부름을 채우기 전의 그래프는 읽지 않는다 — 빠진 부름이 「없다」로 읽힌다.
"""
from __future__ import annotations

import json
import re
import sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from graph_age import NOT_CODE, PENDING_SUFFIX, STAMP_NAME  # noqa: E402
from graph_shape import CALL_RELATIONS  # noqa: E402

GRAPH = "graphify-out/graph.json"
LINKS = (*CALL_RELATIONS, "imports", "imports_from", "uses", "references", "inherits")   # 파일이 파일에 기댄다고 치는 관계
SHOWN = 12          # 한 묶음에서 맡은 일까지 대는 이웃 파일 수 — 넘는 것은 파일 이름만 잇는다
NAMES = 3           # 이웃마다 대는 이름 수
ROLE = 60           # 맡은 일 한 줄의 글자 수
HEAD = 3000         # 맡은 일을 찾으려고 읽는 이웃 파일의 앞쪽 바이트
DOCSTRING = re.compile(r'^(?:\s*#[^\n]*\n|\s*\n)*\s*[rR]?(?:"""|\'\'\')\s*([^\n]+)')
COMMENT = re.compile(r"^\s*(?:#|//|/\*+|<#|<!--|\*)\s?(.*)$")
NOT_ROLE = re.compile(r"^(?:!|shellcheck|requires|-\*-|eslint|@ts|[\w.]+ = )|^\W*$", re.I)   # 셔뱅 · 도구 지시 · 훅의 등록 줄


def graph_of(path: Path) -> Path | None:
    """이 파일을 든 저장소의 그래프 — 위로 올라가며 처음 만나는 것."""
    return next((p / GRAPH for p in path.parents if (p / GRAPH).is_file()), None)


def role(path: Path) -> str:
    """파일의 머리말 첫 문장 — 없거나 못 읽으면 빈 값."""
    try:
        with path.open("rb") as f:
            head = f.read(HEAD).decode("utf-8-sig", "ignore")
    except OSError:
        return ""
    if path.suffix == ".py":
        hit = DOCSTRING.match(head)
        said = hit.group(1).rstrip("\"' ") if hit else ""
    else:
        lines = (COMMENT.match(x) for x in head.splitlines()[:40])
        said = next((m.group(1).strip() for m in lines if m and not NOT_ROLE.match(m.group(1).strip())), "")
    said = said.strip("─ ").removeprefix("region ").split(". ")[0].rstrip(".")
    return said if len(said) <= ROLE else said[:ROLE].rstrip() + "…"


def neighbours(graph: dict, rel: str) -> tuple[dict, dict]:
    """(부르는 파일 → 쓰는 이름들, 기대는 파일 → 쓰는 이름들) — 저장소 뿌리에서 본 경로로."""
    where = {n["id"]: (str(n.get("source_file") or "").replace("\\", "/"), str(n.get("label") or "")) for n in graph["nodes"]}
    callers, needs = defaultdict(set), defaultdict(set)
    for e in graph["links"]:
        if e.get("relation") not in LINKS:
            continue
        (a, _), (b, name) = where.get(e["source"], ("", "")), where.get(e["target"], ("", ""))
        if not a or not b or a == b or rel not in (a, b) or a.endswith(NOT_CODE) or b.endswith(NOT_CODE):
            continue
        side = callers[a] if b == rel else needs[b]
        if name != b.rsplit("/", 1)[-1]:      # 파일째 싣는 간선은 파일 이름이 곧 답이라 이름을 안 단다
            side.add(name)
    return callers, needs


def folder_near(rel: str, graph: dict, root: Path) -> str:
    """폴더(스킬) 하나가 다른 폴더와 주고받는 이름 — 곁 폴더끼리 견주려고, 같은 윗폴더 아래의 것은 이 폴더와 같은 깊이로, 그 밖은 파일이 든 폴더로 묶는다."""
    where = {n["id"]: (str(n.get("source_file") or "").replace("\\", "/"), str(n.get("label") or "")) for n in graph["nodes"]}
    above = rel.rpartition("/")[0]

    def unit(path: str) -> str:
        if above and path.startswith(above + "/"):
            return above + "/" + path[len(above) + 1:].split("/")[0]
        return path.rpartition("/")[0] or "."
    callers, needs = defaultdict(set), defaultdict(set)
    for e in graph["links"]:
        (a, _), (b, name) = where.get(e["source"], ("", "")), where.get(e["target"], ("", ""))
        if e.get("relation") not in LINKS or not a or not b or a.endswith(NOT_CODE) or b.endswith(NOT_CODE):
            continue
        inside = a.startswith(rel + "/"), b.startswith(rel + "/")
        if inside[0] != inside[1]:
            (callers[unit(a)] if inside[1] else needs[unit(b)]).add(name)
    out = [f"[코드 그래프] {rel}/"]
    for title, found in (("이 폴더를 쓰는 폴더", callers), ("이 폴더가 기대는 폴더", needs)):
        order = sorted(found, key=lambda p: (-len(found[p]), p))
        out.append(f"{title} {len(order)}")
        for p in order[:SHOWN]:
            names = sorted(found[p])
            out.append(f"- {p.removeprefix(above + '/') if above else p} — 이름 {len(names)}: {', '.join(names[:NAMES * 2])}" + ("…" if len(names) > NAMES * 2 else ""))
        out += [f"- 그 밖 {len(order) - SHOWN}"] if len(order) > SHOWN else []
    return "\n".join(out)


def listed(title: str, found: dict, root: Path, rel: str) -> list[str]:
    """한 묶음의 줄들 — 주고받는 이름이 많은 파일부터. 같은 폴더의 파일은 이름만 적는다."""
    home = rel.rpartition("/")[0]
    order = sorted(found, key=lambda p: (-len(found[p]), p))
    out = [f"{title} {len(order)}" + ("" if order else " — 그래프에는 없다(문자열 · 표로 부르는 것은 못 본다)")]
    for p in order[:SHOWN]:
        names, folder = sorted(found[p]), p.rpartition("/")[0]
        bits = [role(root / p), ", ".join(names[:NAMES]) + (f" 외 {len(names) - NAMES}" if len(names) > NAMES else "")]
        out.append(f"- {p.rsplit('/', 1)[-1] if folder == home else p}" + "".join(f" — {b}" for b in bits if b))
    if len(order) > SHOWN:
        out.append("- 그 밖 — " + ", ".join(p.rsplit("/", 1)[-1] for p in order[SHOWN:]))
    return out


def loaded(at: Path, graphs: dict) -> dict:
    """그래프 — 한 번 읽은 것은 ``graphs`` 에 담아 다시 쓴다. 못 읽거나 아직 부름을 안 채웠으면 ``OSError`` · ``ValueError``."""
    if at not in graphs:
        pending = at.with_name(STAMP_NAME + PENDING_SUFFIX)      # 짓기 앞에 서고 채운 뒤에 사라진다
        if pending.is_file() and at.stat().st_mtime >= pending.stat().st_mtime:
            raise ValueError("그래프를 짓는 중이라 부름이 아직 덜 찼다")
        graphs[at] = json.loads(at.read_text(encoding="utf-8"))
    return graphs[at]


def edited_since(path: Path, at: Path) -> bool:
    """그래프를 지은 뒤 고친 파일인가."""
    return path.is_file() and path.stat().st_mtime > at.stat().st_mtime


def near(path: Path, graphs: dict, outside: tuple | list = ()) -> str:
    """파일 하나의 이웃 글 — ``outside`` 는 이웃 저장소에서 찾은 줄들이다. 그래프가 없거나 이웃이 하나도 없으면 빈 값. 그래프를 못 읽으면(다시 짓는 중이다) ``OSError`` · ``ValueError``."""
    path = path.resolve()
    at = graph_of(path)
    if at is None:
        return ""
    root = at.parent.parent
    rel = path.relative_to(root).as_posix()
    callers, needs = neighbours(loaded(at, graphs), rel)
    if not callers and not needs and not outside:
        return ""
    late = " (이 파일은 그래프를 지은 뒤 고쳐졌다 — 그 고침은 아래에 없다)" if edited_since(path, at) else ""
    chart = path.parent / "README.md"
    more = [f"같은 폴더의 조각마다 맡은 일 — {chart.relative_to(root).as_posix()}"] if path.parent.name == "scripts" and chart.is_file() else []
    return "\n".join([f"[코드 그래프] {rel}{late}", *listed("부르는 쪽", callers, root, rel), *outside, *listed("기대는 것", needs, root, rel), *more])
