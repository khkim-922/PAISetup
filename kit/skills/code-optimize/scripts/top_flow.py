"""파일마다 코드 줄 수와 함수 밖 맨 위 문장의 줄(맨 위 흐름)을 센다 — 이름이 없어 코드 그래프가 줄로 못 잡는 자리다.

줄 — 갈래마다의 뜻과 칸은 ``COLS`` 가 든다(훑기가 ``COLS`` 줄로 찍는다). PowerShell 이 없으면 ``UNREAD`` ps1 · 까닭.
셈: 맨 위 문장 가운데 함수 · 클래스 정의도 선언도 아닌 것이 차지한 줄에서 그 안에 선 함수 · 클래스 정의의 줄(``try`` · ``if`` 안에 둔 조각)과
빈 줄 · ``#`` 로 시작하는 줄을 뺀다.
선언은 이름 붙은 상수 · 표 대입이다 — 받는 이름이 다 그 언어의 상수 꼴이면 값이 무엇이든 흐름이 아니다(그 이름으로 잡힌다). 상수 꼴은 파이썬이
PEP 8 대로 대문자로 시작하는 이름(``UPPER_CASE`` 상수 · ``CapWords`` 형 별칭)과 ``__all__`` 같은 던더, PowerShell 이 모두 대문자인 변수(``$EXIT_DONE``)다 —
PowerShell 은 보통 변수도 ``PascalCase`` 라 대문자 머리로는 못 가른다.
파이썬은 표준 라이브러리의 구문 나무로 읽고 싣기(``import``)와 모듈 머리 글도 뺀다. PowerShell 은 PowerShell 의 파서로 읽어 스크립트 몸통(끝
덩어리)의 문장을 센다 — ``param`` 덩어리는 문장이 아니다. PowerShell 을 한 번 띄워 파일을 다 읽는다.
못 보는 것: sh · JS(이 PC 에 구문 나무를 읽는 표준 도구가 없다 — 그 칸은 「못 잼」), 함수 안의 긴 흐름(그것은 긴 · 얽힌 조각 축의 몫).
"""
from __future__ import annotations

import ast
from pathlib import Path

from control import Control, no_rows, row_with
from source_text import lines_of
from sweep_base import Field
from tool_base import Absent, powershell, scratch

COLS = {   # 이 손가락이 내는 줄의 갈래 → 뜻과 칸 — 훑기가 COLS 줄로 찍는다
    "TOP": "자리 · 파일의 줄 수 · 맨 위 흐름 줄 수 · 비율 — 맨 위 흐름이 있는 파일만, 많은 차례로",
    "TOTAL": "언어 · 파일 수 · 줄 수 · 맨 위 흐름 줄 수",
}

READS = ("py", "ps1")
ASIDE = ("TOTAL",)   # 셈 줄 — 축 머리는 ``TOP`` 만 센다
DEFS = (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef, ast.Import, ast.ImportFrom)
PS_SCRIPT = r"""
$ErrorActionPreference = 'Stop'
[Console]::OutputEncoding = [Text.Encoding]::UTF8
foreach ($f in [IO.File]::ReadAllLines('LIST', [Text.Encoding]::UTF8)) {
    $t = $null; $e = $null
    $a = [Management.Automation.Language.Parser]::ParseFile($f, [ref]$t, [ref]$e)
    $L = [IO.File]::ReadAllLines($f); $o = @{}
    foreach ($s in $a.EndBlock.Statements) {
        if ($s -is [Management.Automation.Language.FunctionDefinitionAst]) { continue }
        if ($s -is [Management.Automation.Language.AssignmentStatementAst]) {
            $left = $s.Left; if ($left -is [Management.Automation.Language.ConvertExpressionAst]) { $left = $left.Child }
            $vars = if ($left -is [Management.Automation.Language.ArrayLiteralAst]) { @($left.Elements) } else { @($left) }
            $caps = @($vars | Where-Object { $_ -is [Management.Automation.Language.VariableExpressionAst] -and ($_.VariablePath.UserPath -replace '^\w+:', '') -cmatch '^_*[A-Z][A-Z0-9_]*$' })
            if ($caps.Count -eq $vars.Count) { continue }
        }
        for ($i = $s.Extent.StartLineNumber; $i -le $s.Extent.EndLineNumber; $i++) {
            $x = $L[$i - 1].Trim(); if ($x -and -not $x.StartsWith('#')) { $o[$i] = 1 }
        }
        foreach ($d in $s.FindAll({ param($n) $n -is [Management.Automation.Language.FunctionDefinitionAst] }, $true)) {
            for ($i = $d.Extent.StartLineNumber; $i -le $d.Extent.EndLineNumber; $i++) { $o.Remove($i) }
        }
    }
    [Console]::Out.WriteLine(("{0}`t{1}`t{2}" -f $f, $L.Count, $o.Count))
}
"""


def constant_name(name: str) -> bool:
    """파이썬 이름이 PEP 8 의 상수 · 형 별칭 꼴인가 — 앞 밑줄을 걷은 첫 글자가 대문자거나, 던더(``__all__``)다."""
    if name.startswith("__") and name.endswith("__"):
        return True
    bare = name.lstrip("_")
    return bool(bare) and bare[0].isupper()


def declared(n: ast.stmt) -> bool:
    """맨 위 문장이 선언인가 — 받는 쪽이 다 이름이고(묶음 풀기면 그 안도) 그 이름이 다 상수 꼴인 대입, 또는 ``type X = …``."""
    if type(n).__name__ == "TypeAlias":
        return True
    if isinstance(n, ast.Assign):
        targets = n.targets
    elif isinstance(n, ast.AnnAssign):
        targets = [n.target]
    else:
        return False
    names = [t for g in targets for t in (g.elts if isinstance(g, (ast.Tuple, ast.List)) else [g])]
    return all(isinstance(t, ast.Name) and constant_name(t.id) for t in names)


def counted(lines: list[str], spans: list[tuple[int, int]], inner: list[tuple[int, int]] = ()) -> int:
    """줄 범위들이 덮는 줄 가운데 ``inner`` 범위(그 안에 선 정의)와 빈 줄 · ``#`` 로 시작하는 줄을 뺀 수."""
    hit = {i for a, b in spans for i in range(a, b + 1) if lines[i - 1].strip() and not lines[i - 1].strip().startswith("#")}
    return len(hit - {i for a, b in inner for i in range(a, b + 1)})


def py_flow(text: str) -> int | None:
    """파이썬 파일의 맨 위 흐름 줄 수 — 못 읽으면 None."""
    try:
        body = ast.parse(text).body
    except SyntaxError:
        return None
    if body and isinstance(body[0], ast.Expr) and isinstance(getattr(body[0], "value", None), ast.Constant) \
            and isinstance(body[0].value.value, str):
        body = body[1:]
    flow = [n for n in body if not isinstance(n, DEFS) and not declared(n)]
    inner = [(d.lineno, d.end_lineno or d.lineno) for n in flow for d in ast.walk(n)
             if isinstance(d, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef))]
    return counted(lines_of(text), [(n.lineno, n.end_lineno or n.lineno) for n in flow], inner)


def ps_flows(fld: Field, files: list[Path]) -> dict[Path, tuple[int, int]]:
    """PowerShell 파일마다 (줄 수, 맨 위 흐름 줄 수) — PowerShell 이 없으면 ``Absent``."""
    listing = scratch(fld) / "top_flow.list"
    listing.write_text("\n".join(str(p) for p in files), encoding="utf-8")
    r = powershell(PS_SCRIPT.replace("LIST", str(listing)), scratch(fld))
    return ps_parse(r.stdout, files)


def ps_parse(stdout: str, files: list[Path]) -> dict[Path, tuple[int, int]]:
    """PowerShell 이 찍은 탭 줄(자리 · 줄 수 · 맨 위 흐름 줄 수) → 파일마다의 셈. 자리는 대소문자를 안 가린다."""
    by_name = {str(p).lower(): p for p in files}
    out = {}
    for raw in stdout.splitlines():
        cells = raw.split("\t")
        if len(cells) == 3 and cells[0].lower() in by_name:
            out[by_name[cells[0].lower()]] = (int(cells[1]), int(cells[2]))
    return out


def py_counts(fld: Field) -> dict[Path, tuple[int, int]]:
    """대상 파이썬 파일마다 (줄 수, 맨 위 흐름 줄 수) — 구문 나무로 못 읽는 파일은 빠진다."""
    out = {}
    for p in fld.targets:
        if p.suffix == ".py":
            text = fld.read(p)
            n = py_flow(text)
            if n is not None:
                out[p] = (len(lines_of(text)), n)
    return out


def rows_of(fld: Field, counts: dict[Path, tuple[int, int]]) -> list[list[str]]:
    """셈 → ``TOP`` 줄(맨 위 흐름이 있는 파일, 많은 차례)과 언어마다의 ``TOTAL`` 줄."""
    rows = [["TOP", fld.rel(p), str(n), str(top), f"{top / n:.0%}" if n else "-"]
            for p, (n, top) in sorted(counts.items(), key=lambda kv: (-kv[1][1], fld.rel(kv[0]))) if top]
    for suffix, lang in ((".py", "py"), (".ps1", "ps1")):
        mine = [v for p, v in counts.items() if p.suffix == suffix]
        if mine:
            rows.append(["TOTAL", lang, str(len(mine)), str(sum(n for n, _ in mine)), str(sum(t for _, t in mine))])
    return rows


def run(fld: Field) -> list[list[str]]:
    """맨 위 흐름이 있는 파일의 줄과 언어마다의 합 — PowerShell 이 없으면 ps1 은 ``UNREAD`` 다."""
    counts = py_counts(fld)
    ps = [p for p in fld.targets if p.suffix == ".ps1"]
    unread = []
    if ps:
        try:
            counts.update(ps_flows(fld, ps))
        except Absent as exc:
            unread = [["UNREAD", "ps1", str(exc)]]
    return rows_of(fld, counts) + unread


CONTROLS = [
    Control("+ flow.py 는 함수 밖에서 돌며 찍는다", "top_flow/pos", row_with("TOP", "flow.py")),
    Control("+ flow.ps1 은 함수 밖에서 돌며 찍는다", "top_flow/pos", row_with("TOP", "flow.ps1"), "powershell"),
    Control("- 정의 · 싣기 · 머리 글만 든 파일은 맨 위 흐름이 없다", "top_flow/neg", no_rows("TOP")),
    Control("- 이름 붙은 상수 · 표 대입(대문자 이름 · 형 별칭 · 묶음 풀기)은 선언이라 맨 위 흐름이 아니다", "top_flow/decl", no_rows("TOP")),
    Control("+ state.py 의 소문자 이름 대입은 흐름이다", "top_flow/assign", row_with("TOP", "state.py")),
    Control("+ state.ps1 의 PascalCase 변수 대입은 흐름이다", "top_flow/assign", row_with("TOP", "state.ps1"), "powershell"),
]
