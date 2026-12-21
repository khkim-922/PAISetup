"""코드 글을 언어마다 낱말 줄기 · 주석 줄 · 입구 여부로 읽는다.

받은 글만 읽고 파일 · 프로세스에 닿지 않는다. 낱말 줄기는 같은 몸을 견주는 손가락과 사본을 맞대는 손가락이, 주석 줄은 이력 · 사본 ·
입구 손가락이, 입구 여부는 싣기 · 입구 · 시작 손가락이 함께 쓴다.
"""
from __future__ import annotations

import ast
import builtins
import io
import keyword
import re
import tokenize
from pathlib import Path

PY_KEEP = set(keyword.kwlist) | set(dir(builtins)) | {"self", "cls"}
JS_KEEP = {"function", "return", "const", "let", "var", "if", "else", "for", "while", "of", "in", "new", "try", "catch", "throw",
           "await", "async", "null", "undefined", "true", "false", "typeof", "break", "continue", "this"}
LINE_MARK = {".py": "#", ".sh": "#", ".ps1": "#", ".js": "//", ".mjs": "//"}
BLOCK_MARK = {".ps1": ("<#", "#>"), ".js": ("/*", "*/"), ".mjs": ("/*", "*/")}
COMMENT_EDGE_HEAD = re.compile(r"""^(?:#+|//+|/\*+|<#|\*|[rbuRBU]{0,2}(?:\"\"\"|'''))\s?""")
COMMENT_EDGE_TAIL = re.compile(r"""(?:\*/|#>|\"\"\"|''')$""")
# JS 의 ``function 이름(`` — 묶음이 이름이다. 몸은 ``brace_end`` 로 뗀다
JS_FUNCTION = re.compile(r"(?m)^[ \t]*(?:export\s+)?(?:async\s+)?function\s*\*?\s*([A-Za-z_$][\w$]*)\s*\(")
MAIN_GUARD = re.compile(r"""^if\s+__name__\s*==\s*['"]__main__['"]""", re.M)


# 줄 끝은 ``\r\n`` · ``\r`` · ``\n`` 셋뿐이다 — ``ast`` · ``tokenize`` · git · 편집기가 줄 번호를 이렇게 센다. ``str.splitlines`` 는
# U+2028 · U+0085 · ``\x0c`` 같은 글자에서도 끊어, 그런 글자가 든 파일은 그 뒤 줄 번호가 구문 나무와 어긋난다.
_LINE_END = re.compile(r"\r\n|\r|\n")


def lines_of(text: str, keepends: bool = False) -> list[str]:
    """글의 줄들 — 구문 나무 · git 과 같은 줄 번호로(줄 끝은 ``\r\n`` · ``\r`` · ``\n`` 만). 꼴은 ``str.splitlines`` 와 같다."""
    if keepends:
        return re.findall(r"[^\r\n]*(?:\r\n|\r|\n)|[^\r\n]+$", text)
    out = _LINE_END.split(text)
    return out[:-1] if out and out[-1] == "" else out


def py_tokens(src: str) -> tuple[list[str], list[str]]:
    """파이썬 글의 (꼴 줄기, 이름 줄기) — 주석 · 머리 글 · 줄바꿈 낱말을 걷고 문자열은 ``S`` · 숫자는 ``0`` 으로 둔다. 꼴 줄기는
    키워드 · 내장 이름 밖의 이름을 다 ``N`` 으로 바꾼다. 낱말로 못 가르는 글이면 빈 줄기 둘."""
    shape, named = [], []
    prev = None
    try:
        toks = list(tokenize.generate_tokens(io.StringIO(src).readline))
    except (tokenize.TokenError, IndentationError, SyntaxError):
        return [], []
    skip = (tokenize.COMMENT, tokenize.NL, tokenize.NEWLINE, tokenize.INDENT, tokenize.DEDENT, tokenize.ENCODING, tokenize.ENDMARKER)
    for t in toks:
        if t.type in skip:
            if t.type == tokenize.NEWLINE:
                prev = "NEWLINE"
            continue
        if t.type == tokenize.STRING or t.type == getattr(tokenize, "FSTRING_START", -1):
            if prev in (None, "NEWLINE", ":"):        # 머리 글 · 홀로 선 글
                prev = "S"
                continue
            shape.append("S")
            named.append("S")
        elif t.type in (getattr(tokenize, "FSTRING_MIDDLE", -1), getattr(tokenize, "FSTRING_END", -1)):
            continue
        elif t.type == tokenize.NUMBER:
            shape.append("0")
            named.append("0")
        elif t.type == tokenize.NAME:
            shape.append(t.string if t.string in PY_KEEP else "N")
            named.append(t.string)
        else:
            shape.append(t.string)
            named.append(t.string)
        prev = t.string if t.type == tokenize.OP else t.type
    return shape, named


def js_tokens(src: str) -> tuple[list[str], list[str]]:
    """JS 글의 (꼴 줄기, 이름 줄기) — 파이썬과 같은 법이고, 주석과 문자열은 글자 꼴로 걷는다."""
    src = re.sub(r"/\*.*?\*/", " ", src, flags=re.S)
    src = re.sub(r"(?m)//.*$", " ", src)
    src = re.sub(r"`(?:\\.|[^`\\])*`|'(?:\\.|[^'\\])*'|\"(?:\\.|[^\"\\])*\"", " S ", src)
    shape, named = [], []
    for tok in re.findall(r"[A-Za-z_$][\w$]*|\d+(?:\.\d+)?|\S", src):
        if tok == "S":
            shape.append("S")
            named.append("S")
        elif tok[0].isdigit():
            shape.append("0")
            named.append("0")
        elif re.match(r"[A-Za-z_$]", tok):
            shape.append(tok if tok in JS_KEEP else "N")
            named.append(tok)
        else:
            shape.append(tok)
            named.append(tok)
    return shape, named


def py_constants(text: str, top: bool = False) -> list[tuple[str, str, str]]:
    """파이썬 글의 상수 대입(``X = …`` · ``X: T = …`` — 첫 대상이 이름인 것)마다 (이름, 갈래, 글) — 값이 글자 그대로 읽히면 (``값``, 값의
    ``repr``), 아니면 (``식``, 식의 글). ``top`` 이면 글 맨 위의 대입만, 아니면 안쪽까지 구문 나무의 차례대로. 구문 오류는 ``SyntaxError`` 로 올린다."""
    syntax = ast.parse(text)
    out = []
    for node in syntax.body if top else ast.walk(syntax):
        if isinstance(node, (ast.Assign, ast.AnnAssign)) and node.value is not None:
            tgt = node.targets[0] if isinstance(node, ast.Assign) else node.target
            if isinstance(tgt, ast.Name):
                try:
                    out.append((tgt.id, "값", repr(ast.literal_eval(node.value))))
                except (ValueError, SyntaxError, TypeError, RecursionError):
                    out.append((tgt.id, "식", ast.unparse(node.value)))
    return out


def _py_comment_lines(text: str) -> dict[int, str]:
    """파이썬의 ``#`` 주석과 머리 글 줄 — 줄 번호 → 글."""
    out: dict[int, str] = {}
    try:
        for t in tokenize.generate_tokens(io.StringIO(text).readline):
            if t.type == tokenize.COMMENT:
                out[t.start[0]] = t.string
        syntax = ast.parse(text)
    except (tokenize.TokenError, SyntaxError, IndentationError):
        return out
    lines = lines_of(text)
    for node in ast.walk(syntax):
        if isinstance(node, (ast.Module, ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)) and node.body:
            first = node.body[0]
            if isinstance(first, ast.Expr) and isinstance(first.value, ast.Constant) and isinstance(first.value.value, str):
                for i in range(first.lineno, first.end_lineno + 1):
                    out.setdefault(i, lines[i - 1])
    return out


def _outside_quotes(line: str, mark: str) -> int:
    """``mark`` 가 따옴표 밖에 처음 선 자리 — 없으면 -1. 문자열 안의 ``'*/*'`` 를 덩어리 주석의 시작으로 읽으면 뒤의 코드가 다 주석이 된다."""
    start = line.find(mark)
    while start >= 0:
        head = line[:start]
        if all(head.count(q) % 2 == 0 for q in ("'", '"', "`")):
            return start
        start = line.find(mark, start + 1)
    return -1


def comment_lines(text: str, suffix: str) -> dict[int, str]:
    """줄 번호 → 그 줄의 주석 글. 파이썬은 ``#`` 주석과 모듈 · 함수 · 클래스의 머리 글 줄, 다른 말은 줄 주석(``#`` · ``//``)과 덩어리
    주석(``<# #>`` · ``/* */``) 줄이다. sh 의 첫 줄 ``#!`` 은 주석이 아니다."""
    if suffix == ".py":
        return _py_comment_lines(text)
    out: dict[int, str] = {}
    block = False
    opener, closer = BLOCK_MARK.get(suffix, (None, None))
    mark = LINE_MARK.get(suffix, "#")
    for i, ln in enumerate(lines_of(text), 1):
        if block:
            out[i] = ln
            block = closer not in ln
            continue
        if suffix == ".sh" and i == 1 and ln.startswith("#!"):
            continue
        m = re.search(rf"(?:^|\s){re.escape(mark)}", ln)
        at = _outside_quotes(ln, opener) if opener else -1
        if at >= 0 and not (m and m.start() < at):    # 줄 주석 안의 ``/*`` (``lib/*.js`` 따위)는 덩어리의 시작이 아니다
            out[i] = ln[at:]
            block = closer not in ln[at + len(opener):]
        elif m:
            out[i] = ln[m.start():]
    return out


def whole_comment(line: str, comment: str) -> bool:
    """그 줄이 주석뿐인가 — 앞에 코드가 없다."""
    whole, tail = line.rstrip(), comment.rstrip()
    return whole.endswith(tail) and not whole[:len(whole) - len(tail)].strip()


def bare(comment: str) -> str:
    """주석 줄의 글만 — 앞뒤의 주석 표(``#`` · ``//`` · ``/*`` · ``*/`` · ``<#`` · ``#>`` · 머리 글 따옴표)와 빈칸을 걷는다."""
    return COMMENT_EDGE_TAIL.sub("", COMMENT_EDGE_HEAD.sub("", comment.strip())).strip()


def comment_blocks(text: str, suffix: str) -> list[tuple[int, int, str]]:
    """(첫 줄, 끝 줄, 글) — 잇닿은 주석뿐인 줄은 한 덩어리로, 코드 뒤에 붙은 주석은 그 줄 하나로."""
    found = comment_lines(text, suffix)
    lines = lines_of(text)
    out: list[tuple[int, int, str]] = []
    run: list[int] = []

    def close() -> None:
        if run:
            out.append((run[0], run[-1], " ".join(w for w in (bare(found[i]) for i in run) if w)))
            run.clear()
    for i in sorted(found):
        if whole_comment(lines[i - 1], found[i]):
            if run and i != run[-1] + 1:
                close()
            run.append(i)
        else:
            close()
            out.append((i, i, bare(found[i])))
    close()
    return out


def code_lines(text: str, suffix: str) -> list[str]:
    """줄들 — 주석뿐인 줄과 덩어리 주석 줄은 빈 줄로 바꾼다(줄 번호는 그대로)."""
    found = comment_lines(text, suffix)
    return ["" if i in found and whole_comment(ln, found[i]) else ln for i, ln in enumerate(lines_of(text), 1)]


def brace_end(text: str, start: int) -> int:
    """``start`` 뒤 첫 ``{`` 와 짝을 이루는 ``}`` 의 자리 — 여는 괄호가 없으면 -1, 짝이 안 닫히면 글 끝."""
    i = text.find("{", start)
    if i < 0:
        return -1
    depth = 0
    for j in range(i, len(text)):
        depth += {"{": 1, "}": -1}.get(text[j], 0)
        if depth == 0:
            return j
    return len(text) - 1


def runs_at_top(text: str) -> bool:
    """함수 · 클래스 밖에서 찍거나 끝내나(``print`` · ``sys.exit`` · ``raise SystemExit``) — ``__main__`` 갈래 없이 맨 위에서
    도는 스크립트의 표지다. 싣기만 하는 부품은 실릴 때 찍거나 끝내지 않는다."""
    try:
        syntax = ast.parse(text)
    except SyntaxError:
        return False
    todo = list(syntax.body)
    while todo:
        n = todo.pop()
        if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef, ast.Lambda)):
            continue
        if isinstance(n, ast.Call) and ast.unparse(n.func) in ("print", "sys.exit"):
            return True
        if isinstance(n, ast.Raise) and n.exc is not None and "SystemExit" in ast.unparse(n.exc):
            return True
        todo += list(ast.iter_child_nodes(n))
    return False


def is_hand(path: Path, text: str) -> bool:
    """명령으로 띄우는 파일인가 — 파이썬은 ``__main__`` 갈래나 맨 위에서 도는 몸(``runs_at_top``), JS 는 ``require.main`` 이나
    맨 위의 ``process.argv``, sh · PowerShell 은 다."""
    if path.suffix == ".py":
        return bool(MAIN_GUARD.search(text)) or runs_at_top(text)
    if path.suffix in (".js", ".mjs"):
        return "require.main === module" in text or bool(re.search(r"^(?:const|let)\s.*process\.argv", text, re.M))
    return path.suffix in (".sh", ".ps1")
