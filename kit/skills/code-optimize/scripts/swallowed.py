"""오류를 받아 넘기거나 빈 값으로 바꾸는 자리의 명부를 낸다 — 판정이 아니라 셈이다.

줄(탭으로 가른 칸): ``SWALLOW`` 자리 · 둘레 조각 · 꼴 · 줄 글, 끝에 ``SUMMARY`` (꼴마다 수 · 모두 · 파일 수).
꼴:
- 파이썬(``ast``) — ``except-pass`` (몸이 ``pass`` · ``continue`` · ``break`` · ``...`` 뿐) · ``except-empty`` (빈 값 · ``None`` · ``False`` 를
  돌려주거나 담는다) · ``get-or-empty`` (``x.get(k) or []`` 꼴) · ``suppress`` (``contextlib.suppress``)
- sh — ``2>/dev/null`` · ``|| true`` (``|| :`` 도)
- PowerShell — ``SilentlyContinue`` · ``Ignore`` (``-ErrorAction`` · ``-ea``) · ``2>$null`` · ``empty-catch``
- JS — ``empty-catch`` (``catch {}`` · ``catch (e) {}`` · ``.catch(() => {})``) · ``catch-empty`` (catch 몸이 빈 값을 돌려주기 하나)
가르지 않는 것: 그 자리가 「못 봤다」를 「없다」로 바꾸나(부르는 쪽을 읽어야 안다 — 맡은 쪽이 이 명부에 대어 가른다), 받은 오류를 다시
던지는 ``except`` (삼키지 않는다), 주석 · 문자열 안의 글자.
"""
from __future__ import annotations

import ast
import re
from collections import Counter

from control import Control, no_rows, row_with
from source_text import comment_lines, def_name, whole_comment
from sweep_base import Field

TOP = "(맨 위)"
EMPTY = (ast.List, ast.Dict, ast.Set, ast.Tuple)
LINE = {
    ".sh": [("2>/dev/null", r"2>\s*/dev/null"), ("|| true", r"\|\|\s*(?:true|:)(?:\s|$|;|\))")],
    ".ps1": [("SilentlyContinue", r"(?i)(?:-ErrorAction|-ea)\s+(?:SilentlyContinue|0)\b"), ("Ignore", r"(?i)(?:-ErrorAction|-ea)\s+Ignore\b"),
             ("2>$null", r"2>\s*\$null"), ("empty-catch", r"(?i)\bcatch\s*(?:\[[^\]]*\]\s*)?\{\s*\}")],
    ".js": [("empty-catch", r"\bcatch\s*(?:\([^)]*\))?\s*\{\s*\}|\.catch\(\s*\(?[\w\s,]*\)?\s*=>\s*\{\s*\}\s*\)"),
            ("catch-empty", r"\bcatch\s*(?:\([^)]*\))?\s*\{\s*return(?:\s+(?:null|undefined|''|\"\"|\[\]|\{\}|false))?\s*;?\s*\}")],
}
LINE[".mjs"] = LINE[".js"]


def empty_value(node: ast.AST | None) -> bool:
    """빈 값인가 — ``None`` · 거짓 · 빈 글 · 0 · 빈 모음 · 인자 없는 ``list()`` 꼴."""
    if node is None:
        return True
    if isinstance(node, ast.Constant):
        return node.value in (None, False, "", 0, b"")
    if isinstance(node, EMPTY):
        return not getattr(node, "elts", None) and not getattr(node, "keys", None)
    return isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id in ("list", "dict", "set", "tuple", "str") \
        and not node.args


def py_rows(text: str) -> list[tuple[int, str, str]]:
    """파이썬 글의 (줄, 둘레 조각, 꼴)."""
    syntax = ast.parse(text)
    owner_of: dict[int, str] = {}

    def mark(node: ast.AST, name: str) -> None:
        for child in ast.iter_child_nodes(node):
            nm = name
            if isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                nm = f"{name}.{child.name}" if name else child.name
            owner_of[id(child)] = nm
            mark(child, nm)
    mark(syntax, "")
    out = []
    for n in ast.walk(syntax):
        where = owner_of.get(id(n), "") or TOP
        if isinstance(n, ast.ExceptHandler):
            body = [b for b in n.body if not (isinstance(b, ast.Expr) and isinstance(b.value, ast.Constant) and isinstance(b.value.value, str))]
            if body and all(isinstance(b, (ast.Pass, ast.Continue, ast.Break))
                            or (isinstance(b, ast.Expr) and isinstance(b.value, ast.Constant) and b.value.value is Ellipsis) for b in body):
                out.append((n.lineno, where, "except-pass"))
            elif len(body) == 1 and isinstance(body[0], (ast.Return, ast.Assign)) and empty_value(body[0].value):
                out.append((n.lineno, where, "except-empty"))
        elif isinstance(n, ast.BoolOp) and isinstance(n.op, ast.Or) and len(n.values) == 2 and empty_value(n.values[1]) \
                and isinstance(n.values[1], (EMPTY, ast.Constant)) and isinstance(n.values[0], ast.Call) \
                and isinstance(n.values[0].func, ast.Attribute) and n.values[0].func.attr == "get":
            out.append((n.lineno, where, "get-or-empty"))
        elif isinstance(n, ast.Call) and getattr(n.func, "attr", getattr(n.func, "id", "")) == "suppress":
            out.append((n.lineno, where, "suppress"))
    return out


def line_rows(text: str, suffix: str) -> list[tuple[int, str, str]]:
    """sh · PowerShell · JS 글의 (줄, 둘레 함수, 꼴) — 줄 꼴(``LINE``)과 여러 줄에 걸친 빈 catch."""
    out = []
    current = TOP
    lines = text.splitlines()
    notes = comment_lines(text, suffix)
    for i, ln in enumerate(lines, 1):
        current = def_name(ln, suffix) or current
        here = current
        if re.match(r"^\}", ln):
            current = TOP                               # 맨 앞 칸의 닫는 괄호 — 함수가 끝났다(그 줄의 꼴 ``} catch {}`` 는 그래도 센다)
        if i in notes and whole_comment(ln, notes[i]):
            continue
        code = ln[:len(ln) - len(notes[i])] if i in notes else ln
        out += [(i, here, kind) for kind, pat in LINE[suffix] if re.search(pat, code)]
        if re.search(r"(?i)\bcatch\b[^{]*\{\s*$", code) and i < len(lines) and re.fullmatch(r"\s*\}\s*", lines[i]):
            out.append((i, here, "empty-catch"))
    return out


def run(fld: Field) -> list[list[str]]:
    """삼킨 자리마다 한 줄과 끝의 ``SUMMARY``."""
    rows = []
    for f in fld.targets:
        text = fld.read(f)
        try:
            found = py_rows(text) if f.suffix == ".py" else line_rows(text, f.suffix)
        except SyntaxError:
            continue
        lines = text.splitlines()
        rows += [["SWALLOW", f"{fld.rel(f)}:{line}", where, kind, fld.snippet(lines[line - 1]) if line <= len(lines) else ""]
                 for line, where, kind in sorted(found)]
    count = Counter(r[3] for r in rows)
    summary = ["SUMMARY", " · ".join(f"{k} {v}" for k, v in sorted(count.items())), f"모두 {len(rows)}",
               f"파일 {len({r[1].rsplit(':', 1)[0] for r in rows})}"]
    return rows + [summary]


CONTROLS = [
    Control("+ 파이썬 except 가 넘기기만 한다", "pos", row_with("SWALLOW", "eat.py", "except-pass")),
    Control("+ 파이썬 except 가 빈 목록을 돌려준다", "pos", row_with("SWALLOW", "eat.py", "except-empty")),
    Control("+ .get(k) or [] 꼴", "pos", row_with("SWALLOW", "eat.py", "get-or-empty")),
    Control("+ sh 가 오류를 2>/dev/null 로 버린다", "pos", row_with("SWALLOW", "eat.sh", "2>/dev/null")),
    Control("+ PowerShell 이 SilentlyContinue 로 넘긴다", "pos", row_with("SWALLOW", "eat.ps1", "SilentlyContinue")),
    Control("+ JS 의 빈 catch", "pos", row_with("SWALLOW", "eat.js", "empty-catch")),
    Control("+ 맨 앞 칸의 닫는 괄호 줄에 선 PowerShell 빈 catch(} catch {})", "pos", row_with("SWALLOW", "top.ps1", "empty-catch")),
    Control("- 받은 오류를 다시 던지거나 알리는 자리는 안 센다", "neg", no_rows("SWALLOW")),
]
