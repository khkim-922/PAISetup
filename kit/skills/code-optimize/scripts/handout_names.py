"""단위를 넘어 가져간 이름과 가리킨 글을 임자 단위의 내준 표(``HANDED_OUT`` · ``GUIDES``)에 댄다.

내준 표는 단위의 ``scripts/handout.py`` 다 — ``HANDED_OUT`` 은 그 폴더의 파일 → 다른 단위가 실어 쓰는 이름, ``GUIDES`` 는 다른 단위의 글이
가리켜도 되는 그 단위의 글(단위 뿌리에서 본 자리)이다. 어느 단위에도 표가 없는 뿌리에는 아무 줄도 안 낸다 — 잴 약속이 없다.

줄(탭으로 가른 칸, 첫 칸이 갈래):
- ``MISSING``  가져갔는데 표에 없는 이름 — 싣는 자리 · 실리는 파일 · 이름
- ``NOFILE``   표가 있는 단위의 파일을 실었는데 그 파일이 표에 아예 없다 — 싣는 자리 · 실리는 파일 · 가져간 이름
- ``NOTABLE``  표가 없는 단위의 파일을 다른 단위가 싣는다 — 칸은 위와 같다
- ``UNTAKEN``  표에 섰는데 다른 단위의 어느 파일도 안 가져가는 이름 · 안 가리키는 글 — 표 자리 · 파일(글이면 ``GUIDES``) · 이름
- ``GONE``     ``GUIDES`` 에 섰는데 단위에 그 글이 없다 — 표 자리 · 글
가리킴은 다른 단위의 글 한 줄에 그 단위 이름과 글 이름이 함께 서면 센다. 메서드 꼴(``Class.m``)은 ``.m`` 이 다른 임자의 파이썬 · JS
글에 서기만 하면 가져간 것으로 본다 — 흔한 이름은 늘 걸려 「안 가져감」을 못 낸다. 값 파일(``.json``)의 열쇠는 따옴표 낱말로 잰다.
"""
from __future__ import annotations

import ast
import re
from dataclasses import dataclass
from pathlib import Path

from control import Control, no_rows, row_with
from import_graph import Graph, graph_of
from sweep_base import CHECK_MARK, HANDOUT, LOOSE, TEXT_EXT, Field

READS = ("py", "js")


@dataclass
class Table:
    """한 단위의 내준 표 — 표 파일 · 이름의 자리(표 파일의 폴더) · 파일 → 이름들 · 가리켜도 되는 글."""
    path: Path
    folder: Path
    handed: dict[str, tuple[str, ...]]
    guides: tuple[str, ...]


def tables(fld: Field) -> dict[str, Table]:
    """단위 이름 → 그 단위의 내준 표. 표 파일이 없거나 못 읽으면 그 단위는 빠진다."""
    out = {}
    for unit in fld.units:
        path = fld.unit_dir(unit) / HANDOUT
        if not path.is_file():
            continue
        try:
            body = ast.parse(fld.read(path)).body
        except SyntaxError:
            continue
        found: dict[str, object] = {}
        for node in body:
            if isinstance(node, ast.Assign):
                for t in node.targets:
                    if isinstance(t, ast.Name) and t.id in ("HANDED_OUT", "GUIDES"):
                        try:
                            found[t.id] = ast.literal_eval(node.value)
                        except (ValueError, TypeError, SyntaxError, RecursionError):
                            continue
        handed, guides = found.get("HANDED_OUT", {}), found.get("GUIDES", ())
        if not isinstance(handed, dict) or not isinstance(guides, (tuple, list)):
            continue                                    # 꼴이 틀린 표는 그 단위만 빠진다 — 다른 단위의 셈은 낸다
        out[unit] = Table(path, path.parent, handed, tuple(guides))
    return out


def _key(table: Table, path: Path) -> str:
    """실린 파일의 표 열쇠 — 표 폴더 아래면 그 폴더에서 본 자리, 아니면 파일 이름."""
    try:
        return path.relative_to(table.folder).as_posix()
    except ValueError:
        return path.name


Taken = dict[tuple[str, str], set[str]]     # (단위, 표 열쇠) → 다른 단위가 실어 간 이름


def load_rows(fld: Field, g: Graph, table: dict[str, Table]) -> tuple[list[list[str]], Taken]:
    """단위를 넘는 싣기마다 ``NOTABLE`` · ``NOFILE`` · ``MISSING`` 줄과, 표가 있는 파일에서 실어 간 이름."""
    rows: list[list[str]] = []
    taken: Taken = {}
    for ld in (x for x in g.loads if g.crossing(x) and fld.owner(x.dst) in fld.units):
        dst, here = fld.owner(ld.dst), f"{fld.rel(ld.src)}:{ld.line}"
        if dst not in table:
            rows.append(["NOTABLE", here, fld.rel(ld.dst), ld.names_cell()])
            continue
        key = _key(table[dst], ld.dst)
        listed = table[dst].handed.get(key)
        if listed is None:
            rows.append(["NOFILE", here, fld.rel(ld.dst), ld.names_cell()])
            continue
        taken.setdefault((dst, key), set()).update(ld.names)
        rows += [["MISSING", here, fld.rel(ld.dst), n] for n in sorted(ld.names - {x.split(".")[0] for x in listed})]
    return rows, taken


def untaken_rows(fld: Field, g: Graph, unit: str, t: Table, taken: Taken) -> list[list[str]]:
    """``HANDED_OUT`` 에 섰는데 다른 임자의 코드가 안 가져가는 이름마다 ``UNTAKEN`` — 값 파일의 열쇠는 따옴표 낱말, 메서드 꼴은 ``.m``,
    그 밖은 실제로 실어 간 이름으로 잰다."""
    pool = "\n".join(text for p, text in g.texts.items()
                     if p.suffix in (".py", ".js", ".mjs") and fld.owner(p) not in (unit, unit + CHECK_MARK))
    rows = []
    for fname, names in t.handed.items():
        for name in names:
            if fname.endswith(".json"):
                hit = bool(re.search(rf"['\"]{re.escape(name)}['\"]", pool))
            elif "." in name:
                hit = bool(re.search(rf"\.{re.escape(name.split('.', 1)[1])}\b", pool))
            else:
                hit = name in taken.get((unit, fname), set())
            if not hit:
                rows.append(["UNTAKEN", fld.rel(t.path), fname, name])
    return rows


def run(fld: Field) -> list[list[str]]:
    """가져간 이름 · 가리킨 글과 내준 표가 어긋난 자리의 줄 — 표가 하나도 없으면 빈 목록."""
    table = tables(fld)
    if not table:
        return []
    g = graph_of(fld)
    rows, taken = load_rows(fld, g, table)
    for unit, t in table.items():
        rows += untaken_rows(fld, g, unit, t, taken) + _guide_rows(fld, unit, t)
    return rows


def _guide_rows(fld: Field, unit: str, t: Table) -> list[list[str]]:
    """``GUIDES`` 의 글마다 — 단위에 없으면 ``GONE``, 다른 단위의 글 어느 줄에도 단위 이름과 함께 안 서면 ``UNTAKEN``."""
    rows = []
    name_word = re.compile(rf"(?<![\w-]){re.escape(unit)}(?![\w-])") if unit != LOOSE else None
    others = [p for p in fld.tree_files(TEXT_EXT) if fld.owner(p) not in (unit, unit + CHECK_MARK)]
    for guide in t.guides:
        if not (fld.unit_dir(unit) / guide).is_file():
            rows.append(["GONE", fld.rel(t.path), guide])
            continue
        base = guide.rsplit("/", 1)[-1]
        pointed = name_word is not None and any(base in ln and name_word.search(ln)
                                                for p in others for ln in fld.read(p).splitlines())
        if not pointed:
            rows.append(["UNTAKEN", fld.rel(t.path), "GUIDES", guide])
    return rows


CONTROLS = [
    Control("+ borrower 가 lender 의 표 밖 이름 hidden 을 가져간다", "handout_names/pos", row_with("MISSING", "borrower/use.py", "lend.py", "hidden")),
    Control("+ borrower 의 JS 가 lender 의 표에 없는 lend.js 를 싣는다", "handout_names/pos",
            row_with("NOFILE", "borrower/use.js", "lender/scripts/lend.js", "secret")),
    Control("+ 표에 선 spare 는 아무도 안 가져간다", "handout_names/pos", row_with("UNTAKEN", "lender/scripts/handout.py", "spare")),
    Control("+ GUIDES 의 gone.md 는 단위에 없다", "handout_names/pos", row_with("GONE", "gone.md")),
    Control("+ GUIDES 의 quiet.md 는 다른 단위의 글이 안 가리킨다", "handout_names/pos", row_with("UNTAKEN", "GUIDES", "quiet.md")),
    Control("+ 표가 없는 단위 plainfolk 의 파일을 borrower 가 싣는다", "handout_names/pos", row_with("NOTABLE", "plainfolk/plain.py")),
    Control("- 표에 선 이름만 가져가고 표의 글을 다 가리키는 뿌리는 어긋남이 없다", "handout_names/neg", no_rows()),
    Control("- 어느 단위에도 표가 없는 뿌리는 단위를 넘는 싣기가 있어도 아무 줄도 안 낸다", "handout_names/none", no_rows()),
]
