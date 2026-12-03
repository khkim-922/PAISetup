"""주석이 스스로 사본이라 부르는 자리를 그 주석이 대는 짝과 맞대어 지금 같은지 가린다 — 주석이 색인이다.

줄(탭으로 가른 칸): ``MIRROR`` 주석 자리 · 닻(주석 바로 아래 · 같은 줄의 이름, 또는 머리 글이 그 주석을 든 함수) · 맞대는 자리마다의 판정 ·
주석 글, 끝에 ``SUMMARY`` (판정마다 수 · 주석 수). 판정:
``같음`` · ``다름`` · ``식으로 짓는다`` (한쪽이 값을 식으로 지어 견줄 수 없다 — 원본에서 지어 내면 사본이 아니다) · ``같은 값(이름 X)`` (이름은
달라도 값이 같은 상수가 있다) · ``짝 없음`` (그 파일에 같은 이름도 같은 값도 없다) · ``못 견줌`` (그 말의 값 · 몸을 읽을 줄 모른다) · ``닻 없음`` · ``파일 없음``.
색인 낱말(``MARK``): 손사본 · 의 사본 · 사본이다(「본 사본」 은 빼고) · 원본은 · 함께 고친다 · 함께 바꾼다 · 같은 몸 · 바이트째 베껴 · 옮겨
든 · 베껴 든 · same as · copy of. 닻도 없고 맞댈 자리도 안 대는 주석은 안 낸다.
맞대는 자리: 주석이 대는 파일 이름(확장자가 ``.py`` · ``.js`` · ``.ps1`` · ``.sh`` · ``.json`` 인 낱말)과 백틱 안의 모듈 이름 — 주석에 단위 이름이 서면 그
단위의 것을, 아니면 같은 폴더의 것을 먼저 고른다. 견주기: 상수는 값, 함수는 머리 글 · 주석을 걷은 몸의 낱말.
못 보는 것: 색인 낱말 없이 사본인 것(같은 몸 축이 몸으로 찾는다), 위를 가리키는 주석(``↑``)의 닻, 참조 나무 밖의 짝.
"""
from __future__ import annotations

import ast
import re
from collections import Counter
from pathlib import Path

from control import Control, no_rows, row_with
from import_graph import pick_file
from source_text import JS_FUNCTION, brace_end, comment_blocks, js_tokens, py_tokens
from sweep_base import Field

READS = ("py", "js", "sh", "ps1")

MARK = re.compile(r"손사본|의 사본|(?<!본 )사본이다|사본을 든다|원본은|함께 고친다|함께 바꾼다|같은 몸|바이트째 베껴|옮겨 든|베껴 든|same as|copy of", re.I)
FILE_NAME = re.compile(r"(?<![\w.-])([\w-]+\.(?:py|js|mjs|ps1|sh|json))\b")
POOL_EXT = (".py", ".js", ".mjs", ".ps1", ".sh", ".json")
CONST, FUNC = "상수", "함수"
# 값 · 몸을 읽을 줄 아는 말 — 그 밖(PowerShell · sh 함수 몸, 값 파일)은 「짝 없음」 이 아니라 「못 견줌」 이다
READABLE = {CONST: (".py", ".js", ".mjs", ".ps1", ".sh"), FUNC: (".py", ".js", ".mjs")}


def anchor(text: str, suffix: str, first: int, last: int) -> tuple[str, str]:
    """(이름, 갈래) — 주석 덩어리에 걸린 이름. 머리 글이면 그 함수, 아니면 같은 줄이나 바로 아래 줄의 대입 · 정의. 없으면 빈 글 둘."""
    if suffix == ".py":
        try:
            syntax = ast.parse(text)
        except SyntaxError:
            return "", ""
        for node in ast.walk(syntax):
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)) and node.body:
                d = node.body[0]
                if isinstance(d, ast.Expr) and d.lineno == first:
                    return node.name, FUNC
        best = None
        for node in ast.walk(syntax):
            near = isinstance(node, (ast.Assign, ast.AnnAssign, ast.FunctionDef, ast.AsyncFunctionDef)) and last <= node.lineno <= last + 1
            same = isinstance(node, (ast.Assign, ast.AnnAssign)) and node.lineno == first
            if (near or same) and (best is None or node.lineno < best.lineno):
                best = node
        if best is None:
            return "", ""
        if isinstance(best, (ast.FunctionDef, ast.AsyncFunctionDef)):
            return best.name, FUNC
        tgt = best.targets[0] if isinstance(best, ast.Assign) else best.target
        return (tgt.id, CONST) if isinstance(tgt, ast.Name) else ("", "")
    for ln in text.splitlines()[first - 1:last + 1]:
        m = re.match(r"\s*(?:const|let|var)\s+([A-Za-z_$][\w$]*)\s*=|\s*\$(?:script:)?([A-Za-z_]\w*)\s*=|\s*([A-Z_][A-Z0-9_]*)=", ln)
        if m:
            return next(g for g in m.groups() if g), CONST
        m = re.match(r"\s*(?:async\s+)?function\s+([\w$-]+)", ln)
        if m:
            return m.group(1), FUNC
    return "", ""


def value_of(fld: Field, path: Path, name: str, kind: str):
    """그 파일에서 ``name`` 의 값(상수 — (``"값"`` | ``"식"``, 글)) 또는 몸의 낱말(함수 — 튜플). 없으면 None."""
    text = fld.read(path)
    if path.suffix == ".json":
        return None
    if path.suffix == ".py":
        try:
            syntax = ast.parse(text)
        except SyntaxError:
            return None
        for node in ast.walk(syntax):
            if kind == FUNC and isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node.name == name:
                return tuple(py_tokens(ast.get_source_segment(text, node) or "")[1][3:])   # 「def 이름(」 은 빼고 견준다
            if kind == CONST and isinstance(node, (ast.Assign, ast.AnnAssign)):
                tgt = node.targets[0] if isinstance(node, ast.Assign) else node.target
                if isinstance(tgt, ast.Name) and tgt.id == name and node.value is not None:
                    try:
                        return ("값", repr(ast.literal_eval(node.value)))
                    except (ValueError, SyntaxError, TypeError):
                        return ("식", ast.unparse(node.value))
        return None
    if kind == FUNC:
        m = next((x for x in JS_FUNCTION.finditer(text) if x.group(1) == name), None)
        if not m:
            return None
        return tuple(js_tokens(text[m.end():brace_end(text, m.end()) + 1])[1])
    m = re.search(rf"(?m)^\s*(?:(?:const|let|var)\s+{re.escape(name)}|\$(?:script:)?{re.escape(name)}|{re.escape(name)})\s*=\s*(.+)$", text)
    if not m:
        return None
    return ("값", _flat(re.split(r"\s(?://|#)\s", m.group(1))[0]))


def _flat(value: str) -> str:
    """다른 말 사이에서도 견줄 수 있게 — 값 글의 따옴표 · 빈칸 · 괄호 꼴을 걷는다."""
    return re.sub(r"[\s'\";]", "", value).replace("@(", "(").replace("[", "(").replace("]", ")")


def comparable(v):
    """견줄 꼴 — 상수 값은 따옴표 · 빈칸 · 괄호 꼴을 걷은 글, 함수 몸은 그대로."""
    return _flat(v[1]) if isinstance(v, tuple) and len(v) == 2 and v[0] in ("값", "식") else v


def same_value(fld: Field, path: Path, mine) -> str:
    """이름이 달라도 값이 같은 상수가 그 파일에 있으면 그 이름 — 없으면 빈 글."""
    want = comparable(mine)
    text = fld.read(path)
    if path.suffix == ".py":
        try:
            syntax = ast.parse(text)
        except SyntaxError:
            return ""
        for node in ast.walk(syntax):
            if isinstance(node, ast.Assign) and isinstance(node.targets[0], ast.Name):
                try:
                    if comparable(("값", repr(ast.literal_eval(node.value)))) == want:
                        return node.targets[0].id
                except (ValueError, SyntaxError, TypeError):
                    continue
        return ""
    for m in re.finditer(r"(?m)^\s*(?:(?:const|let|var)\s+|\$(?:script:)?)?([A-Za-z_]\w*)\s*=\s*(.+)$", text):
        if _flat(re.split(r"\s(?://|#)\s", m.group(2))[0]) == want:
            return m.group(1)
    return ""


def verdict(fld: Field, f: Path, other: Path, name: str, kind: str) -> str:
    """사본 하나와 그 짝의 판정 글 — 견줄 줄 모르는 꼴(``READABLE`` 밖)이면 「못 견줌」."""
    if not (f.suffix in READABLE[kind] and other.suffix in READABLE[kind]):
        return "못 견줌"
    a, b = value_of(fld, f, name, kind), value_of(fld, other, name, kind)
    twin = same_value(fld, other, a) if b is None and kind == CONST and a is not None else ""
    if twin:
        return f"같은 값(이름 {twin})"
    if b is None:
        return "짝 없음"
    if a is not None and comparable(a) == comparable(b):
        return "같음"
    if "식" in (a[0] if isinstance(a, tuple) and a else "", b[0] if isinstance(b, tuple) and b else ""):
        return "식으로 짓는다"
    return "다름"


def run(fld: Field) -> list[list[str]]:
    """사본이라 부르는 주석마다 한 줄과 끝의 ``SUMMARY``."""
    pool = fld.tree_files(POOL_EXT)
    py_names = {p.name for p in pool if p.suffix == ".py"}
    unit_words = {u: re.compile(rf"(?<![\w-]){re.escape(u)}(?![\w-])") for u in fld.units}
    rows = []
    for f in fld.targets:
        text = fld.read(f)
        for first, last, words in comment_blocks(text, f.suffix):
            if not MARK.search(words):
                continue
            name, kind = anchor(text, f.suffix, first, last)
            stems = [f"{m}.py" for m in re.findall(r"`([A-Za-z_]\w*)`", words) if f"{m}.py" in py_names]
            names = [n for n in dict.fromkeys(FILE_NAME.findall(words) + stems) if n != f.name]
            if not name and not names:
                continue
            named_units = [u for u, rx in unit_words.items() if rx.search(words)]
            verdicts = []
            for n in names:
                cands = [p for p in pool if p.name == n]
                pick = pick_file(cands, named_units, f.parent)
                if not pick:
                    verdicts.append(f"{n}: 파일 없음")
                else:
                    verdicts.append(f"{fld.rel(pick[0])}: " + (verdict(fld, f, pick[0], name, kind) if name else "닻 없음"))
            rows.append(["MIRROR", f"{fld.rel(f)}:{first}", f"{name or '-'}({kind or '닻 없음'})", " · ".join(verdicts) or "맞댈 파일을 안 댄다",
                         fld.snippet(words)])
    count = Counter(v.rsplit(": ", 1)[-1].split("(")[0] for r in rows for v in r[3].split(" · "))
    return rows + [["SUMMARY", " · ".join(f"{k} {v}" for k, v in sorted(count.items())), f"주석 {len(rows)}"]]


CONTROLS = [
    Control("+ twin_a.py 의 「함께 고친다」 짝 twin_b.py 는 지금 같은 몸이다", "mirrors/pos", row_with("MIRROR", "twin_a.py", "twin_b.py: 같음")),
    *(Control(f"+ drift_a{ext} 의 사본 상수는 drift_b{ext} 의 원본과 값이 다르다", "mirrors/pos",
              row_with("MIRROR", f"drift_a{ext}", f"drift_b{ext}: 다름"))
      for ext in (".py", ".js", ".sh")),
    Control("+ PowerShell 함수 짝(ps_a.ps1 ↔ ps_b.ps1)은 몸을 읽을 줄 몰라 「짝 없음」 이 아니라 「못 견줌」", "mirrors/pos",
            row_with("MIRROR", "ps_a.ps1", "ps_b.ps1: 못 견줌")),
    Control("- 「본 사본」(작업 트리의 뜻)과 색인 낱말 없는 주석은 안 건다", "mirrors/neg", no_rows("MIRROR")),
]
