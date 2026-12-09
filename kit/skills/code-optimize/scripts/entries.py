"""입구마다 ``--help`` · 모르는 플래그 · 인자 오류의 출력 약속 · 플래그 자리를 소스로 가린다.

줄 — 갈래마다의 뜻과 칸은 ``COLS`` 가 든다(훑기가 ``COLS`` 줄로 찍는다). 어느 입구도 띄우지 않는다 — 소스만 읽는다.

입구로 보는 것: 파이썬 ``if __name__ == "__main__"`` 이 선 파일, JS 는 ``require.main === module`` 이나 맨 위의 ``process.argv``, sh 는
맨 위에서 일을 하는 파일(함수 정의만 든 조각은 점으로 실려 쓰이는 몸이라 입구가 아니다),
PowerShell 은 맨 위 ``param(`` 이 서거나, 점 소싱으로 실리지 않으면서 맨 위에서 일을 하는 파일. 가리는 법:
- 파이썬 argparse — ``add_help=False`` 가 아니면 도움말이 앞선다(``add_help=False`` 는 ``__main__`` 갈래가 닿는 파서에서만 센다 — 시험 몸 안의
  파서는 그 파일의 입구 약속이 아니다) · ``parse_args`` 는 모르는 것을 거절하고 ``parse_known_args`` 는 남은 것을
  ``if`` 로 다시 보지 않으면 버린다 · 표준 출력이 JSON(그 입구나 그것이 부르는 실은 모듈의 함수가 ``json.dumps`` 를 표준 출력에 쓴다)인데
  argparse 오류를 안 돌려 받으면(``error`` 를 고친 파서 · ``exit_on_error=False`` · ``SystemExit`` 받기가 그 입구에도, 바탕 파서를 짓는 실은
  모듈에도 없으면) 오류가 표준 오류의 쓰는 꼴 글로 간다
- 손 파싱 — ``sys.argv`` · ``process.argv`` · ``$1`` 을 읽는 꼴로 가린다: ``--help`` 글자가 있나, 모르는 ``-`` 를 거절하는 줄이 있나,
  자리로만 읽나 돌며 읽나. sh 는 파일 안 어느 ``case`` 의 ``*)`` · ``-*)`` 갈래든 ``exit`` 로 거절하면 거절이고, ``[ $# -eq 0 ] || … exit`` 줄도
  인자를 안 받는다는 거절이다
- PowerShell — 고급 스크립트(맨 위 ``param(`` 바로 앞의 ``[CmdletBinding()]``, 또는 그 ``param(`` 괄호 안의 ``[Parameter(``)면 모르는 이름 인자를 PowerShell 이 거절하고, 아니면 ``$args`` 로 조용히
  떨어진다 · ``ValueFromRemainingArguments`` 는 남은 것을 다 삼킨다 · 자리 인자가 있으면 ``--help`` 가 거기 값으로 묶인다
못 보는 것: 다른 모듈에서 짓는 파서의 속, 실제로 띄웠을 때의 답, 하위 명령마다 다른 약속. JS · sh 의 「모르는 플래그 거절」은 줄 꼴로 어림한다.
"""
from __future__ import annotations

import ast
import re
from pathlib import Path

from control import Control, none_with, row_with
from import_graph import graph_of
from source_text import code_lines, is_hand
from sweep_base import Field

COLS = {   # 이 손가락이 내는 줄의 갈래 → 뜻과 칸 — 훑기가 COLS 줄로 찍는다
    "ENTRY": "자리 · 말 · 파서 · --help · 모르는 플래그 · 인자 오류의 출력 · 플래그 자리 · 걸린 칸 수 — ! 로 시작하는 칸이 결함 후보다",
}

READS = ("py", "js", "sh", "ps1")

FLAG = "!"
NO_ARGS = ["인자 안 읽음", "!없음 — 주면 그대로 돈다", "!버린다", "-", "-"]
JSON_PRINT = re.compile(r"print\(\s*json\.dumps|stdout\.write\(\s*json\.dumps")
PS_PARAM = r"\s*(?:\[CmdletBinding[^\]]*\]\s*)?param\s*\("
PS_ADVANCED = re.compile(r"\s*\[CmdletBinding[^\]]*\]\s*param\s*\(", re.I)
SH_FUNC_HEAD = re.compile(r"(?:function\s+[\w.:-]+(?:\s*\(\s*\))?|[\w.:-]+\s*\(\s*\))\s*(.*)$")
SH_HEREDOC = re.compile(r"<<-?\s*[\x22']?(\w+)[\x22']?")
SH_ASSIGN = re.compile(r"(?:export\s+|readonly\s+|local\s+)?\w+=")
SH_REFUSE_BRANCH = re.compile(r"^\s*-?\*\)(.*?)(?:;;|esac)", re.M | re.S)
SH_REFUSE_BODY = re.compile(r"exit\s+[1-9]|>&2|usage")
SH_NO_ARGS_GUARD = re.compile(r"\[\s+\x22?\$#\x22?\s+-eq\s+0\s+\]\s*\|\|[^\n]*exit\s+[1-9]")
GUARD = re.compile(r"def error\(self|exit_on_error\s*=\s*False|except\s+(?:\(?[\w, ]*)?SystemExit")


def _spread(funcs: dict[str, ast.AST], seed: set[str]) -> set[str]:
    """같은 모듈 안에서 ``seed`` 의 함수를 이름으로 부르는 함수까지 넓힌 모음."""
    got = set(seed)
    calls = {n: {c.func.id for c in ast.walk(f) if isinstance(c, ast.Call) and isinstance(c.func, ast.Name)} for n, f in funcs.items()}
    while True:
        more = {n for n in funcs if n not in got and calls[n] & got}
        if not more:
            return got
        got |= more


def _top_defs(text: str) -> dict[str, ast.AST]:
    """맨 위 함수 · 클래스 이름 → 노드 — 못 읽는 글이면 빈 사전."""
    try:
        syntax = ast.parse(text)
    except SyntaxError:
        return {}
    return {d.name: d for d in syntax.body if isinstance(d, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef))}


def json_writers(text: str) -> set[str]:
    """그 모듈에서 JSON 을 표준 출력에 쓰는 맨 위 함수 — 표준 출력 쓰기(``print`` · ``stdout`` 의 ``write``)의 인자가 ``json.dumps`` 나 그것을
    돌려주는 같은 모듈의 함수에서 온 것(그 함수 안의 이름에 담아 넘겨도), 그리고 그런 함수를 부르는 함수."""
    funcs = {n: d for n, d in _top_defs(text).items() if not isinstance(d, ast.ClassDef)}
    makers = {n for n, f in funcs.items() if any(isinstance(r, ast.Return) and r.value is not None and "json.dumps" in ast.unparse(r.value)
                                                for r in ast.walk(f))}
    while True:
        more = {n for n, f in funcs.items() if n not in makers and any(
            isinstance(r, ast.Return) and r.value is not None and any(isinstance(c, ast.Call) and getattr(c.func, "id", "") in makers
                                                                      for c in ast.walk(r.value)) for r in ast.walk(f))}
        if not more:
            break
        makers |= more

    def is_json(expr: str) -> bool:
        return "json.dumps" in expr or any(re.search(rf"\b{re.escape(m)}\(", expr) for m in makers)
    direct = set()
    for n, f in funcs.items():
        held = {t.id: ast.unparse(a.value) for a in ast.walk(f) if isinstance(a, ast.Assign) for t in a.targets if isinstance(t, ast.Name)}
        for c in (x for x in ast.walk(f) if isinstance(x, ast.Call)):
            to_out = getattr(c.func, "id", "") == "print" or isinstance(c.func, ast.Attribute) and c.func.attr == "write" and (
                "stdout" in ast.unparse(c.func.value) or "stdout" in held.get(getattr(c.func.value, "id", ""), ""))
            if to_out and any(is_json(ast.unparse(a)) or is_json(held.get(getattr(a, "id", ""), "")) for a in c.args):
                direct.add(n)
    return _spread(funcs, direct)


def parser_builders(text: str) -> set[str]:
    """그 모듈에서 argparse 파서를 짓는 맨 위 이름 — ``ArgumentParser`` 를 잇거나 부르는 클래스 · 함수, 그리고 그것을 부르는 함수."""
    defs = _top_defs(text)
    return _spread(defs, {n for n, d in defs.items() if "ArgumentParser" in ast.unparse(d)})


def main_reach(syntax: ast.Module) -> str:
    """``if __name__ == "__main__"`` 갈래의 글과, 그 갈래가 이름으로 부르는 맨 위 함수 · 클래스(같은 모듈 안에서 이어 부르는 것까지)의 글 —
    파서 약속은 여기 닿는 것만 그 파일의 입구 약속이다. 시험 몸 안에서 짓는 파서는 안 닿는다."""
    guards = [n for n in syntax.body if isinstance(n, ast.If) and "__name__" in ast.unparse(n.test)]
    defs = _top_defs(ast.unparse(syntax))
    seen = {c.func.id for g in guards for c in ast.walk(g) if isinstance(c, ast.Call) and isinstance(c.func, ast.Name)} & set(defs)
    while True:
        more = {c.func.id for n in seen for c in ast.walk(defs[n]) if isinstance(c, ast.Call) and isinstance(c.func, ast.Name)} & set(defs) - seen
        if not more:
            break
        seen |= more
    return "\n".join(ast.unparse(x) for x in [*guards, *(defs[n] for n in sorted(seen))])


def unknown_flags(syntax: ast.AST, calls: list[ast.Call], fname: dict[int, str]) -> str:
    """argparse 입구의 「모르는 플래그」 칸 — ``parse_args`` 는 거절, ``parse_known_args`` 는 남은 것을 ``if`` · ``assert`` 로 다시 보나."""
    known = next((c for c in calls if fname[id(c)] == "parse_known_args"), None)
    if known is None:
        return "거절"
    rest = None
    for n in ast.walk(syntax):
        if isinstance(n, ast.Assign) and n.value is known and isinstance(n.targets[0], ast.Tuple) and len(n.targets[0].elts) == 2:
            rest = getattr(n.targets[0].elts[1], "id", None)
    # 이름으로 댄다 — 글자로 찾으면 ``_`` 가 모든 입구의 ``__name__`` 갈래에 걸린다. ``_`` 는 버린다는 뜻이다
    rechecked = rest not in (None, "_") and any(isinstance(n, (ast.If, ast.Assert))
                                                and any(isinstance(x, ast.Name) and x.id == rest for x in ast.walk(n.test))
                                                for n in ast.walk(syntax))
    return "다시 본다(parse_known_args)" if rechecked else "!버린다(parse_known_args)"


def argparse_cells(text: str, helpers: dict[str, str]) -> list[str] | None:
    """argparse 로 인자를 받는 파이썬 입구의 칸 — 그 입구도 실은 모듈도 파서를 안 지으면 None. ``helpers`` 는 그 입구가 부르는 이름 가운데
    실은 모듈에서 온 것 → 그 모듈의 글이다 — 바탕 파서와 JSON 을 찍는 끝 함수를 거기서 찾는다."""
    syntax = ast.parse(text)
    calls = [n for n in ast.walk(syntax) if isinstance(n, ast.Call)]
    fname = {id(c): (c.func.id if isinstance(c.func, ast.Name) else getattr(c.func, "attr", "")) for c in calls}
    names = set(fname.values())
    here = "ArgumentParser" in names
    base = "" if here else next((n for n in sorted(names & set(helpers)) if n in parser_builders(helpers[n])), "")
    if not (here or base):
        return None
    json_out = bool(JSON_PRINT.search(text)) or bool(names & json_writers(text)) \
        or any(n in json_writers(helpers[n]) for n in names & set(helpers))
    guarded = bool(GUARD.search(text)) or bool(base and GUARD.search(helpers[base]))
    help_ = "!꺼짐(add_help=False)" if "add_help=False" in main_reach(syntax).replace(" ", "") and "--help" not in text else "앞선다"
    err = "JSON 약속 없음" if not json_out else ("돌려 받는다" if guarded else "!표준 오류의 쓰는 꼴 글(JSON 아님)")
    return ["argparse" + (f"({base})" if base else ""), help_, unknown_flags(syntax, calls, fname), err, "어디서든"]


def argv_cells(text: str) -> list[str]:
    """``sys.argv`` 를 손으로 읽는 파이썬 입구의 칸 — 읽지 않으면 「인자 안 읽음」."""
    if "argv" not in text:
        return list(NO_ARGS)
    return ["손 파싱(sys.argv)",
            "글자 있음" if re.search(r"['\"](?:--help|-h)['\"]", text) else "!없음",
            "거절 줄 있음" if re.search(r"startswith\(\s*['\"]-", text) else "!안 보인다", "-",
            "어디서든" if re.search(r"for \w+ in (?:sys\.)?argv", text) else "!자리에 묶일 수 있음"]


def js_entry(text: str) -> list[str]:
    """JS 입구의 칸 — 손 파싱만 가린다."""
    if "process.argv" not in text:
        return list(NO_ARGS)
    refuse = re.search(r"startsWith\(\s*['\"]-['\"]?\)?[^\n]{0,120}(?:throw|exit|Exit|refuse|모르는|알 수 없는)", text) \
        or re.search(r"(?:모르는|알 수 없는) (?:플래그|인자|옵션)", text)
    loop = re.search(r"for\s*\(\s*(?:let|const)\s+\w+\s*=\s*0;[^)]*argv|argv\.(?:forEach|map|slice\(\d\)\.forEach)", text)
    return ["손 파싱(process.argv)", "글자 있음" if re.search(r"['\"](?:--help|-h)['\"]", text) else "!없음",
            "거절 줄 있음" if refuse else "!안 보인다(값 자리로 떨어질 수 있다)", "-", "어디서든" if loop else "!자리에 묶일 수 있음"]


def sh_defines_only(text: str) -> bool:
    """sh 글이 함수 정의(와 값 담기)만 들었나 — 맨 위에서 일을 안 하는 조각은 점으로 실려 쓰이는 몸이라 입구가 아니다. 함수가 없으면 아니다."""
    funcs, depth_open, doc_end, closer = 0, False, "", "}"   # depth_open: 함수 몸 안인가 · doc_end: 안은 글(heredoc)의 끝 낱말 · closer: 몸을 닫는 괄호
    for ln in text.splitlines():
        if doc_end:                           # 안은 글 안은 줄 머리의 괄호도 글이다
            doc_end = "" if ln.strip() == doc_end else doc_end
            continue
        if depth_open:                        # 함수 몸 안 — 줄 머리에 선 닫는 괄호가 끝이다
            doc = SH_HEREDOC.search(ln)
            if doc:
                doc_end = doc.group(1)
            depth_open = not ln.startswith(closer)
            continue
        if ln.lstrip().startswith("#"):
            continue
        if not ln.strip():
            continue
        head = SH_FUNC_HEAD.match(ln)
        if head and not ln[0].isspace():
            funcs += 1
            rest = re.sub(r"\s+#.*$", "", head.group(1)).strip()
            closer = ")" if rest.startswith("(") else "}"
            depth_open = not rest or (rest[0] in "{(" and rest[-1] not in "})")     # 머리 줄에서 안 닫혔거나, 여는 괄호가 아랫줄에 선다
            continue
        if not SH_ASSIGN.match(ln):
            return False
    return funcs > 0 and not depth_open


def sh_entry(text: str) -> list[str]:
    """sh 입구의 칸 — ``case`` 의 ``*)`` 갈래와 도는 읽기를 본다."""
    code = "\n".join(code_lines(text, ".sh"))
    if not re.search(r"\$\{?[1-9@#*]|\bshift\b|getopts", code):
        return list(NO_ARGS)
    help_ = "글자 있음" if re.search(r"(?:^|[\s|(])(?:-h\|--help|--help\|-h|--help)\)", code, re.M) else "!없음"
    stars = SH_REFUSE_BRANCH.findall(code)
    if SH_NO_ARGS_GUARD.search(code) or any(SH_REFUSE_BODY.search(b) for b in stars):
        unknown = "거절"
    elif stars:
        unknown = "!받아들인다(*) 갈래가 값으로 쓴다)"
    else:
        unknown = "!안 가린다(첫 인자를 값으로 쓴다)"
    loop = re.search(r"while\s+\[\s*\"?\$#\"?\s+-g[te]\s+0|for\s+\w+(?:\s+in\s+\"\$@\")?\s*;?\s*(?:do|$)|getopts", code, re.M)
    pos = "어디서든" if loop else ("$1 하나" if re.search(r"\$\{?2", code) is None else "!$1 · $2 … 자리에 묶임")
    return ["손 파싱(sh)", help_, unknown, "-", pos]


def ps_lines(text: str) -> list[str]:
    """PowerShell 글의 코드 줄 — 주석 · 빈 줄을 걷는다."""
    return [ln for ln in code_lines(text, ".ps1") if ln.strip()]


def has_param(lines: list[str]) -> bool:
    """PowerShell 코드 줄의 맨 위에 ``param(`` 이 섰나."""
    return bool(re.match(PS_PARAM, "\n".join(lines[:3]), re.I | re.S))


def ps_is_advanced(lines: list[str]) -> bool:
    """맨 위 ``param(`` 이 고급인가 — 그 바로 앞에 ``[CmdletBinding()]`` 이 서거나, 그 ``param(`` 괄호 안의 인자에 ``[Parameter(`` 가 선다
    (둘 다 PowerShell 이 고급으로 읽는다). 아래 함수 안의 ``[Parameter(`` 는 그 함수의 인자라 이 스크립트를 고급으로 만들지 않는다."""
    top = "\n".join(lines)
    if PS_ADVANCED.match("\n".join(lines[:3])):
        return True
    m = re.match(r"\s*param\s*\(", top, re.I)
    if not m:
        return False
    depth = 1
    for i in range(m.end(), len(top)):
        depth += {"(": 1, ")": -1}.get(top[i], 0)
        if depth == 0:
            return bool(re.search(r"\[Parameter\s*\(", top[m.end():i], re.I))
    return False


def ps_is_entry(text: str, dotted: bool) -> bool:
    """PowerShell 파일이 입구인가 — 맨 위 ``param(`` 이 서거나, 점 소싱으로 안 실리면서 맨 위에서 함수 정의 밖의 일을 한다."""
    lines = ps_lines(text)
    if has_param(lines):
        return True
    top_work = any(not re.match(r"\s*(?:function\b|\}|\{|\.\s|Set-StrictMode|\$ErrorActionPreference|\$script:|\[|param\b|\)|#)", ln, re.I)
                   for ln in lines if not ln.startswith((" ", "\t")))
    return top_work and not dotted


def ps_entry(text: str) -> list[str]:
    """PowerShell 입구의 칸 — 고급 스크립트인가 · 남은 인자를 삼키나 · 자리 인자에 ``--help`` 가 묶이나."""
    lines = ps_lines(text)
    body, head = "\n".join(lines), "\n".join(lines[:40])
    if not has_param(lines):
        return ["param 없음", "!없음 — 주면 그대로 돈다" if not re.search(r"\$args\b", body) else "글자 확인 필요", "!버린다($args)", "-", "-"]
    advanced = ps_is_advanced(lines)
    # ``powershell -File`` 로 띄운 고급 스크립트는 ``--help`` 를 모르는 이름 인자로 거절한다 — 자리에 묶이는 것은 Position= 을 준 칸뿐이다.
    # 셸 안에서 ``&`` 로 부르면 같은 스크립트도 선언 차례대로 자리에 묶는다 — 이 칸은 ``-File`` 길을 잰다
    positional = re.search(r"Position\s*=\s*\d", head, re.I) or not advanced
    help_ = "글자 있음" if re.search(r"--help|'-h'|\"-h\"", body) else ("!자리 인자에 「--help」 가 값으로 묶인다" if positional else "PowerShell 이 거절")
    if re.search(r"ValueFromRemainingArguments\s*=\s*\$true", head, re.I):
        unknown = "!다 삼킨다(ValueFromRemainingArguments)"
    elif advanced:
        unknown = "거절(PowerShell)"
    else:
        unknown = "!$args 로 떨어진다(고급 스크립트 아님)"
    return ["param" + ("(고급)" if advanced else ""), help_, unknown, "-", "이름 인자"]


def is_entry(f: Path, text: str, dotted: set[Path]) -> bool:
    """입구로 보는 파일인가 — 파이썬 · JS 는 명령으로 띄우는 파일, sh 는 함수 정의만 든 조각이 아닌 다, PowerShell 은 ``ps_is_entry``."""
    if f.suffix == ".ps1":
        return ps_is_entry(text, f in dotted)
    if f.suffix == ".sh":
        return not sh_defines_only(text)
    return is_hand(f, text)


def run(fld: Field) -> list[list[str]]:
    """입구마다 한 줄 — 말마다의 칸과 걸린 칸 수."""
    g = graph_of(fld)
    dotted = {ld.dst for ld in g.loads if ld.kind == "dot"}
    rows = []
    for f in fld.targets:
        text = fld.read(f)
        try:
            if not is_entry(f, text, dotted):
                continue
            if f.suffix == ".py":
                helpers = {ld.local.get(n) or n: fld.read(ld.dst) for ld in g.loads
                           if ld.src == f and ld.dst.suffix == ".py" for n in ld.names}
                cells = argparse_cells(text, helpers) or argv_cells(text)      # argparse 면 그 칸, 아니면 손 파싱의 칸
            elif f.suffix in (".js", ".mjs"):
                cells = js_entry(text)
            elif f.suffix == ".sh":
                cells = sh_entry(text)
            else:
                cells = ps_entry(text)
        except SyntaxError:
            continue
        rows.append(["ENTRY", fld.rel(f), f.suffix.lstrip("."), *cells, str(sum(c.startswith(FLAG) for c in cells))])
    return rows


CONTROLS = [
    Control("+ json_hand.py 는 JSON 을 찍는데 argparse 오류를 안 돌려 받는다", "entries/pos",
            row_with("ENTRY", "json_hand.py", "!표준 오류의 쓰는 꼴 글(JSON 아님)")),
    Control("+ thin_hand.py 는 실은 모듈의 끝 함수(finish → print_answer)로 JSON 을 찍는데 argparse 오류를 안 돌려 받는다", "entries/pos",
            row_with("ENTRY", "thin_hand.py", "!표준 오류의 쓰는 꼴 글(JSON 아님)")),
    Control("+ known_hand.py 는 parse_known_args 의 남은 것을 _ 로 버린다", "entries/pos", row_with("ENTRY", "known_hand.py", "!버린다(parse_known_args)")),
    Control("+ args.sh 는 --help 도 모르는 인자 거절도 없이 $1 · $2 자리로 읽는다", "entries/pos", row_with("ENTRY", "args.sh", "!$1 · $2 … 자리에 묶임")),
    Control("+ argv.js 는 process.argv 를 읽는데 --help 글자가 없다", "entries/pos", row_with("ENTRY", "argv.js", "손 파싱(process.argv)", "!없음")),
    Control("+ swallow.ps1 은 남은 인자를 다 삼킨다", "entries/pos", row_with("ENTRY", "swallow.ps1", "!다 삼킨다(ValueFromRemainingArguments)")),
    # 헛줄 꼴마다 하나씩 — 꼴이 다시 오면 이 대조가 빨개진다(표본은 fixtures/entries/rows)
    Control("- frag.sh 는 함수 정의만 든 조각(몸 안 heredoc 의 줄 머리 괄호 포함)이라 입구가 아니다", "entries/rows", none_with("ENTRY", "frag.sh")),
    Control("- case_refuse.sh 는 앞쪽 case 의 *) 가 값이어도 -*) 갈래가 exit 2 로 거절한다", "entries/rows",
            row_with("ENTRY", "case_refuse.sh", "손 파싱(sh)", "거절")),
    Control("- no_args_guard.sh 는 [ $# -eq 0 ] || … exit 2 줄로 인자를 거절한다", "entries/rows", row_with("ENTRY", "no_args_guard.sh", "손 파싱(sh)", "거절")),
    Control("+ nested_param.ps1 은 CmdletBinding 이 없고 아래 함수의 [Parameter( 만 있어 고급 스크립트가 아니다", "entries/rows",
            row_with("ENTRY", "nested_param.ps1", "!$args 로 떨어진다(고급 스크립트 아님)")),
    Control("- inner_attr.ps1 은 param() 안의 [Parameter( 로 고급이다", "entries/rows", row_with("ENTRY", "inner_attr.ps1", "param(고급)", "거절(PowerShell)")),
    Control("- test_inner_parser.py 는 시험 몸 안의 add_help=False 파서를 입구 약속으로 안 읽는다", "entries/rows",
            row_with("ENTRY", "test_inner_parser.py", "argparse", "앞선다")),
    Control("+ quiet_parser.py 는 __main__ 이 부르는 main 의 파서가 add_help=False 다", "entries/rows",
            row_with("ENTRY", "quiet_parser.py", "!꺼짐(add_help=False)")),
    Control("- compound/<날짜>/ 아래 글은 훑지 않는다", "entries/rows", none_with("ENTRY", "dated.sh")),
    Control("- *_fixtures 표본 폴더 아래 글은 훑지 않는다", "entries/rows", none_with("ENTRY", "spec.sh")),
    Control("- 걸린 칸이 없는 입구만 서고, 입구 아닌 모듈은 줄이 없다", "entries/neg",
            lambda rows: (found := [r for r in rows if r[0] != "CELL"]) != []
            and all(r[0] == "ENTRY" and r[-1] == "0" and "helper" not in r[1] for r in found)),
    Control("- based_hand.py 는 실은 모듈의 바탕 파서가 인자 오류를 돌려 받는다", "entries/neg",
            row_with("ENTRY", "based_hand.py", "argparse(base_parser)", "돌려 받는다")),
]
