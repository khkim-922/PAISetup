# 파워셸 파일에서 함수 정의 · 이름으로 부른 명령 · 점으로 실은 파일을 PowerShell 자신의 구문 나무로 읽어 줄 번호째 내고, 구문 오류가 있거나 못 읽은 파일은 그렇다고 댄다 — 그 이름이 어느 함수인지는 `script_calls` 가 고른다. 채움
# 손(graph_fill.py)이 부른다. 사람이 부를 일은 없다.
#
# 받는 것: 표준 입력에 파일 경로를 한 줄에 하나씩.
# 내는 것(표준 출력 · UTF-8 · 탭으로 가른 줄):
#   D <경로> <함수 이름> <첫 줄> <끝 줄> <안쪽>   함수 정의 — 안쪽은 다른 함수나 스크립트 블록({ }) 안에 두었으면 1
#   C <경로> <명령 이름> <줄> <점 부름이면 1>      이름으로 부른 명령(GetCommandName 이 이름을 내는 것만)
#   L <경로> <줄> <글자>                          점으로 실은 파일 — 경로 식 안의 글자 조각 가운데 .ps1 · .psm1 로 끝나는 것(없으면 빈 칸)
#   E <경로> <오류 수>                            구문 오류가 있었다(그래도 읽은 만큼은 낸다)
#   U <경로>                                      못 읽었다
#   F <경로>                                      읽었다(이 줄이 없는 경로는 못 읽은 것이다)
# 종료: 0 — 파일 하나를 못 읽어도 0 이다(U 줄로 댄다).
$ErrorActionPreference = 'Stop'
# 경로는 UTF-8 로 오간다 — 콘솔 코드 페이지(cp949 따위)로 읽으면 한글이 든 경로가 깨져 그 파일을 못 연다
[Console]::InputEncoding = [System.Text.UTF8Encoding]::new($false)
[Console]::OutputEncoding = [System.Text.UTF8Encoding]::new($false)
$out = [System.Text.StringBuilder]::new()

function Get-LoadText($Element) {
    # 점으로 실은 식(`. (Join-Path $PSScriptRoot 'x.ps1')` · `. "$PSScriptRoot\x.ps1"`) 안의 글자 조각 가운데 .ps1 · .psm1 로 끝나는 것
    $parts = $Element.FindAll({ param($a) $a -is [System.Management.Automation.Language.StringConstantExpressionAst] -or
            $a -is [System.Management.Automation.Language.ExpandableStringExpressionAst] }, $true)
    foreach ($p in @($Element) + @($parts)) {
        $text = if ($p -is [System.Management.Automation.Language.StringConstantExpressionAst] -or
            $p -is [System.Management.Automation.Language.ExpandableStringExpressionAst]) { [string]$p.Value } else { '' }
        if ($text -match '\.psm?1$') { return ($text -replace "`t", ' ') }
    }
    return ''
}

foreach ($path in ([Console]::In.ReadToEnd() -split "`r?`n" | Where-Object { $_ })) {
    try {
        $tokens = $null
        $errors = $null
        $ast = [System.Management.Automation.Language.Parser]::ParseFile($path, [ref]$tokens, [ref]$errors)
    } catch {
        [void]$out.Append("U`t$path`n")
        continue
    }
    [void]$out.Append("F`t$path`n")
    if ($errors.Count) { [void]$out.Append("E`t$path`t$($errors.Count)`n") }
    foreach ($f in $ast.FindAll({ param($a) $a -is [System.Management.Automation.Language.FunctionDefinitionAst] }, $true)) {
        $nested = 0
        for ($p = $f.Parent; $p; $p = $p.Parent) {
            if ($p -is [System.Management.Automation.Language.FunctionDefinitionAst] -or
                $p -is [System.Management.Automation.Language.ScriptBlockExpressionAst]) { $nested = 1; break }
        }
        [void]$out.Append("D`t$path`t$($f.Name)`t$($f.Extent.StartLineNumber)`t$($f.Extent.EndLineNumber)`t$nested`n")
    }
    foreach ($c in $ast.FindAll({ param($a) $a -is [System.Management.Automation.Language.CommandAst] }, $true)) {
        $dot = $c.InvocationOperator -eq [System.Management.Automation.Language.TokenKind]::Dot
        $name = $c.GetCommandName()
        if ($name -and -not ($dot -and $name -match '\.psm?1$')) {
            [void]$out.Append("C`t$path`t$name`t$($c.Extent.StartLineNumber)`t$([int]$dot)`n")
        } elseif ($dot) {
            [void]$out.Append("L`t$path`t$($c.Extent.StartLineNumber)`t$(Get-LoadText $c.CommandElements[0])`n")
        }
    }
}
[Console]::Out.Write($out.ToString())
