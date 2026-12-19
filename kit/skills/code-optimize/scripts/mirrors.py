"""주석이 스스로 사본이라 부르는 자리를 그 주석이 대는 짝과 맞대어 지금 같은지 가린다 — 주석이 색인이다.

줄 — 갈래마다의 뜻과 칸은 ``COLS`` 가 든다(훑기가 ``COLS`` 줄로 찍는다). 판정:
``같음`` · ``다름`` · ``식으로 짓는다`` (한쪽이 값을 식으로 지어 견줄 수 없다 — 원본에서 지어 내면 사본이 아니다) · ``같은 값(이름 X)`` (이름은
달라도 값이 같은 상수가 있다) · ``짝 없음`` (그 파일에 같은 이름도 같은 값도 없다) · ``못 견줌`` (그 말의 값 · 몸을 읽을 줄 모른다) · ``닻 없음`` · ``파일 없음``.
색인 낱말(``MARK``): 손사본 · 의 사본 · 사본이다(「본 사본」 은 빼고) · 원본은 · 함께 고친다 · 함께 바꾼다 · 같은 몸 · 바이트째 베껴 · 옮겨
든 · 베껴 든 · same as · copy of. 닻도 없고 맞댈 자리도 안 대는 주석은 안 낸다.
맞대는 자리: 주석이 대는 파일 이름(확장자가 ``.py`` · ``.js`` · ``.ps1`` · ``.sh`` · ``.json`` 인 낱말)과 백틱 안의 모듈 이름 — 주석에 단위 이름이 서면 그
단위의 것을, 아니면 같은 폴더의 것을 먼저 고른다. 견주기: 상수는 값, 함수는 머리 글 · 주석을 걷은 몸의 낱말.
갈 곳 표(``ROUTE_TABLE``)와 그 표의 ``route <항목> <도구>`` 를 함께 대는 주석은 그 ``route`` 줄의 자리 칸과 맞댄다 — 파이썬 맨 위 상수가
``Path.home()`` · ``~`` 로 여는 경로로 읽힐 때만 견주고(``같음`` · 자리를 품는 윗 폴더면 ``같음(자리의 윗 폴더)`` · ``다름``), 그 밖은 ``못 견줌``,
표에 그 줄이 없으면 ``짝 없음`` 이다.
못 보는 것: 색인 낱말 없이 사본인 것(같은 몸 축이 몸으로 찾는다), 위를 가리키는 주석(``↑``)의 닻, 참조 나무 밖의 짝.
"""
from __future__ import annotations

import ast
import re
from collections import Counter
from pathlib import Path, PurePosixPath

from control import Control, no_rows, none_with, row_with
from import_graph import eval_path, pick_file
from source_text import JS_FUNCTION, brace_end, comment_blocks, js_tokens, lines_of, py_constants, py_tokens
from sweep_base import Field

COLS = {   # 이 손가락이 내는 줄의 갈래 → 뜻과 칸 — 훑기가 COLS 줄로 찍는다
    "MIRROR": "주석 자리 · 닻(주석 바로 아래 · 같은 줄의 이름, 또는 머리 글이 그 주석을 든 함수) · 맞대는 자리마다의 판정 · 주석 글",
    "SUMMARY": "판정마다 수 · 주석 수",
}

READS = ("py", "js", "sh", "ps1")
ASIDE = ("SUMMARY",)   # 셈 줄 — 축 머리는 ``MIRROR`` 만 센다

MARK = re.compile(r"손사본|의 사본|(?<!본 )사본이다|사본을 든다|원본은|함께 고친다|함께 바꾼다|같은 몸|바이트째 베껴|옮겨 든|베껴 든|same as|copy of", re.I)
FILE_NAME = re.compile(r"(?<![\w.-])([\w-]+\.(?:py|js|mjs|ps1|sh|json))\b")
POOL_EXT = (".py", ".js", ".mjs", ".ps1", ".sh", ".json")
CONST, FUNC = "상수", "함수"
# 값 · 몸을 읽을 줄 아는 말 — 그 밖(PowerShell · sh 함수 몸, 값 파일)은 「짝 없음」 이 아니라 「못 견줌」 이다
READABLE = {CONST: (".py", ".js", ".mjs", ".ps1", ".sh"), FUNC: (".py", ".js", ".mjs")}
# 갈 곳 표 — 줄 꼴이 ``route <항목> <도구> <꼴> <자리> …`` 인 표. 다른 conf 는 줄 꼴이 달라 이 이름으로만 읽는다
ROUTE_TABLE = "tool-homes.conf"
ROUTE_REF = re.compile(r"\broute\s+([\w-]+)\s+([\w-]+)")
HOME = Path("~")   # 홈을 가리키는 표 — 표의 자리가 ``~/`` 로 연다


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
    for ln in lines_of(text)[first - 1:last + 1]:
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
            if kind == CONST:
                return next(((k, v) for n, k, v in py_constants(text) if n == name), None)
            syntax = ast.parse(text)
        except SyntaxError:
            return None
        return next((tuple(py_tokens(ast.get_source_segment(text, node) or "")[1][3:])   # 「def 이름(」 은 빼고 견준다
                     for node in ast.walk(syntax) if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node.name == name), None)
    if kind == FUNC:
        m = next((x for x in JS_FUNCTION.finditer(text) if x.group(1) == name), None)
        if not m:
            return None
        return tuple(js_tokens(text[m.end():brace_end(text, m.end()) + 1])[1])
    return next((("값", v) for n, v in _assigns(text) if n == name), None)


def _assigns(text: str):
    """파이썬이 아닌 말의 글에서 대입마다 (이름, 값 글) — 줄 끝 주석(`` // `` · `` # ``)을 걷고 따옴표 · 빈칸 · 괄호 꼴을 걷은 글."""
    for m in re.finditer(r"(?m)^\s*(?:(?:const|let|var)\s+|\$(?:script:)?)?([A-Za-z_]\w*)\s*=\s*(.+)$", text):
        yield m.group(1), _flat(re.split(r"\s(?://|#)\s", m.group(2))[0])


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
            return next((n for n, k, v in py_constants(text) if k == "값" and _flat(v) == want), "")
        except SyntaxError:
            return ""
    return next((n for n, v in _assigns(text) if v == want), "")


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


def home_place(fld: Field, path: Path, name: str, kind: str) -> PurePosixPath | None:
    """파이썬 맨 위 상수 ``name`` 이 홈 아래 경로로 읽히면 ``~`` 로 여는 그 경로 — 아니면 None."""
    if path.suffix != ".py" or kind != CONST:
        return None
    try:
        syntax = ast.parse(fld.read(path))
    except SyntaxError:
        return None
    env: dict[str, object] = {}
    for st in syntax.body:
        if isinstance(st, ast.Assign) and len(st.targets) == 1 and isinstance(st.targets[0], ast.Name):
            env[st.targets[0].id] = eval_path(st.value, env, path, HOME)
        elif isinstance(st, ast.AnnAssign) and isinstance(st.target, ast.Name) and st.value is not None:
            env[st.target.id] = eval_path(st.value, env, path, HOME)
    v = env.get(name)
    if not isinstance(v, (str, Path)):
        return None
    place = PurePosixPath(str(v).replace("\\", "/"))
    return place if place.parts[:1] == HOME.parts else None


def route_verdict(fld: Field, f: Path, name: str, kind: str, ref: tuple[str, str], units: list[str]) -> str:
    """갈 곳 표의 ``route <항목> <도구>`` 줄 하나와 사본 하나의 판정 글 — 앞에 맞댄 자리(표 · 줄)를 붙인다."""
    item, tool = ref
    pick = pick_file([p for p in fld.tree_files((".conf",)) if p.name == ROUTE_TABLE], units, f.parent)
    if not pick:
        return f"{ROUTE_TABLE}: 파일 없음"
    table = pick[0]
    line = re.compile(rf"^route\s+{re.escape(item)}\s+{re.escape(tool)}\s+\S+\s+(\S+)")
    hit = next(((i, m.group(1)) for i, ln in enumerate(lines_of(fld.read(table)), 1) if (m := line.match(ln))), None)
    if not hit:
        return f"{fld.rel(table)} route {item} {tool}: 짝 없음"
    where = f"{fld.rel(table)}:{hit[0]} route {item} {tool}: "
    if not name:
        return where + "닻 없음"
    mine = home_place(fld, f, name, kind)
    if mine is None:
        return where + "못 견줌"
    theirs = PurePosixPath(hit[1]).parts
    if mine.parts == theirs:
        return where + "같음"
    return where + ("같음(자리의 윗 폴더)" if theirs[:len(mine.parts)] == mine.parts else "다름")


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
            routes = list(dict.fromkeys(ROUTE_REF.findall(words))) if ROUTE_TABLE in words else []
            if not name and not names and not routes:
                continue
            named_units = [u for u, rx in unit_words.items() if rx.search(words)]
            verdicts = [route_verdict(fld, f, name, kind, ref, named_units) for ref in routes]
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
    Control("+ SKILLS_PARENT 는 tool-homes.conf 의 route skills codex 자리(~/.agents/skills/)를 품는 윗 폴더다", "mirrors/pos",
            row_with("MIRROR", "SKILLS_PARENT", "route skills codex: 같음(자리의 윗 폴더)")),
    Control("+ AGY_SKILLS 는 tool-homes.conf 의 route skills agy 자리와 같다(윗 폴더가 아니라 그 자리다)", "mirrors/pos",
            lambda rows: row_with("MIRROR", "AGY_SKILLS", "route skills agy: 같음")(rows) and none_with("MIRROR", "AGY_SKILLS", "윗 폴더")(rows)),
    Control("+ STALE_SKILLS 는 tool-homes.conf 의 route skills agy 자리와 다르다", "mirrors/pos",
            row_with("MIRROR", "STALE_SKILLS", "route skills agy: 다름")),
    Control("- 「본 사본」(작업 트리의 뜻)과 색인 낱말 없는 주석은 안 건다", "mirrors/neg", no_rows("MIRROR")),
]
