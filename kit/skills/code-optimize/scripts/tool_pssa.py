"""PSScriptAnalyzer 한 판 — 표가 PowerShell 공식 분석기에 맡긴 규칙만 골라 대상 PowerShell 에 돌린 찾은 것.

Windows PowerShell(없으면 pwsh)을 한 번 띄워 임시 마당을 통째로 분석한다. 규칙의 문턱은 분석기 기본값이다. 분석기 모듈이 없으면 「없음」이다.
찾은 것의 규칙 이름은 ``pssa:<규칙>`` 이다.
"""
from __future__ import annotations

from control import Control, row_with
from rules import rules_of
from sweep_base import Field
from tool_base import Absent, Finding, Mirror, call, encoded, mirror, once, powershell

NAME = "pssa"
INSTALL = "Install-Module PSScriptAnalyzer -Scope CurrentUser"  # 이 PC 에 없을 때 깔 명령 — 훑기가 INSTALL 줄로 대고, 깔지는 사람이 고른다
EXIT_NO_MODULE = 3
SCRIPT = r"""
$ErrorActionPreference = 'Stop'
[Console]::OutputEncoding = [Text.Encoding]::UTF8
if (-not (Get-Module -ListAvailable -Name PSScriptAnalyzer)) { exit 3 }
Import-Module PSScriptAnalyzer
Invoke-ScriptAnalyzer -Path . -Recurse -IncludeRule @(RULES) | ForEach-Object {
    [Console]::Out.WriteLine(("{0}`t{1}`t{2}`t{3}" -f $_.ScriptPath, $_.Line, $_.RuleName, ($_.Message -replace '\s+', ' ')))
}
"""


def _run(fld: Field) -> list[Finding]:
    """대상 PowerShell 이 든 임시 마당에 분석기를 한 번 — PowerShell 이나 분석기 모듈이 없으면 ``Absent``."""
    try:
        exe = powershell()
    except Absent as exc:
        raise Absent(f"{NAME} 없음(PowerShell 없음)") from exc
    m = mirror(fld, "targets")
    rules = ", ".join(f"'{r}'" for r in rules_of(NAME))
    r = call([exe, "-NoProfile", "-NonInteractive", "-EncodedCommand", encoded(SCRIPT.replace("RULES", rules))],
             cwd=m.root, ok=(0, EXIT_NO_MODULE))
    if r.returncode == EXIT_NO_MODULE:
        raise Absent(f"{NAME} 없음(PSScriptAnalyzer 모듈 없음)")
    return parse(r.stdout, m)


def parse(stdout: str, m: Mirror) -> list[Finding]:
    """분석기가 찍은 탭 줄(자리 · 줄 · 규칙 · 말) → 찾은 것."""
    out = []
    for raw in stdout.splitlines():
        cells = raw.split("\t")
        path = m.back(cells[0]) if len(cells) == 4 else None
        if path is not None:
            out.append(Finding(path, int(cells[1] or 0), f"{NAME}:{cells[2]}", cells[3]))
    return out


def findings(fld: Field) -> list[Finding]:
    """분석기가 찾은 것 — 한 판에 한 번 돈다."""
    return once(fld, NAME, _run)


CONTROLS = {
    "unused": [
        Control("+ unused.ps1 은 값을 넣고 안 읽는 변수를 든다", "unused/pos",
                row_with("STD", "pssa:PSUseDeclaredVarsMoreThanAssignments", "unused.ps1"), NAME),
    ],
    "swallow": [
        Control("+ eat.ps1 의 catch 는 비었다", "swallow/pos", row_with("STD", "pssa:PSAvoidUsingEmptyCatchBlock", "eat.ps1"), NAME),
    ],
}
