<#
    drm-office-read 입히는 손의 칸 쓰기(cells · 엑셀) — 시트의 칸을 주소로 골라 값 · 수식을 쓰거나 비운다. 칸의 꾸밈(서식 · 표시 형식 · 입력
    규칙 · 병합)은 그대로다.
    함수와 값만 든다.
    앞에 실릴 조각: putback-ops.ps1 · putback-base.ps1 · office-session.ps1 · putback-excel.ps1.

    ops — {"cells": {"sheet": 시트 이름, "set": {칸 주소: 값…}} | null}   보기: {"sheet": "과제", "set": {"B5": 120, "C7": "=SUM(C2:C6)", "D9": null}}
      - set 의 칸마다 값을 쓴다 — 수 · 참거짓은 그대로, null · 빈 글은 비움, ``=`` 로 시작하면 영어 함수 이름 · A1 꼴의 수식, 글은
        글로 든다(앱이 수 · 날짜로 바꾸지 않는다). 앱이 수로 읽는 글(「1,500」 · 「2026-12-19」 · 「15%」)은 손대기 전에 거절한다 — 글로 든
        수는 합계가 말없이 빼고 센다. 수는 따옴표 없는 수로 주고, 그 글을 글로 두려면 머리에 「'」 를 붙인다(엑셀에 칠 때와 같다 — 「'=…」 도 글이다)
      - 쓴 뒤 셈하는 자리를 잰다 — 값이 바뀐 수식 칸과 원본이 고친 행을 품는 피벗(새로 고치기 전에는 옛 값을 보인다)을 결과에 싣는다. 쓴
        칸이나 다른 수식 칸에 새 오류 값(#REF! · #NAME? · #DIV/0! …)이 서거나 쓴 칸이 그 칸의 입력 규칙에 안 맞으면, 쓴 칸을 다 옛 값으로
        되돌리고 거절한다
      - 다시 부름 — set 의 칸이 다 그 값을 들었으면 「이미 들었다」로 거절한다. 일부만 들었으면 나머지만 쓴다(주소로 쓰는 값은 두 번 써도 같다)
      - 못 고칠 까닭: 시트 이름 · 칸 주소 · 값의 꼴(문서 없이), 시트가 없다 · 칸 주소를 앱이 모른다 · 병합의 첫 칸이
        아니다 · 보호된 시트의 잠긴 칸 · 자동 필터가 숨긴 행 · 배열 수식 · 피벗 안 · 표 안 칸의 수식(앱이 그 열을 다 채운다) · 앱이 수로
        읽는 글 · 원본을 모르는 피벗(문서 안)
#>

$CELLS_ADDRESS = '^[A-Z]{1,3}[1-9][0-9]{0,6}$'   # set 의 열쇠 — A1 꼴 칸 주소(대문자로 읽는다)

# ── ops — 읽기 · 문서 없이 가리기 ──────────────────────────────────────────────────────────

function Read-CellsSpec($Raw) {
    <# ops JSON 의 cells → @{ Cells(@{ Sheet; Set(칸 주소(대문자) → 값의 차례 있는 사전 — 개체가 아니면 $false) } — 칸이 없으면 $null) }. 꼴은 Get-CellsRefusal 이 가린다 #>
    $Cells = $Raw.cells
    if ($null -eq $Cells) { return @{ Cells = $null } }
    return @{ Cells = @{ Sheet = [string]$Cells.sheet; Set = (ConvertTo-OpsMap $Cells.set -Upper) } }
}

function Get-CellsRefusal($Ops, [string]$Kind) {
    <# 칸 쓰기(``Ops.Cells`` — Read-CellsSpec)를 문서 없이 가린 못 할 까닭(글자) — 없으면 $null. 시트 이름 · 칸 주소 · 값의 꼴을 본다 #>
    $Cells = $Ops.Cells
    if (-not $Cells.Sheet) { return 'cells 의 sheet(쓸 시트 이름)가 비었다' }
    if ($Cells.Set -isnot [System.Collections.IDictionary] -or -not $Cells.Set.Count) { return 'cells 의 set 은 {칸 주소: 값} 이고 칸을 하나는 준다' }
    foreach ($address in $Cells.Set.Keys) {
        if ($address -cnotmatch $CELLS_ADDRESS) { return "cells 의 set 열쇠 「$address」 는 칸 주소(B5 · AA12)가 아니다" }
        $v = $Cells.Set[$address]
        if ($null -ne $v -and -not (Test-OpsScalar $v -Bool)) {
            return "cells 의 set 의 $address 값은 글 · 수 · 참거짓 · null 이다"
        }
    }
    return $null
}

# ── 손 ──────────────────────────────────────────────────────────────────────────────────

function Invoke-Cells($Application, $Document, $Ops, $Run) {
    <# 바꿀 것 표의 손(계약은 putback-ops.ps1 머리) — 물음 창을 끈 채 칸을 쓰고(Set-Cells) 고친 것 한 줄을 ``Run.Applied`` 에, 이미 든
       칸이면 ``Run.Already`` 에 더한다 #>
    $done = Invoke-ExcelQuiet $Application { Set-Cells $Document $Ops.Cells $Run.State }
    return (Add-HandAnswer $Run 'cells' $done @{ counted = @($done.Counted) })
}

function Get-CellsPlan($Document, $Cells) {
    <# 칸 쓰기의 자리 — @{ Sheet; Spots(@{ Address; Cell; Value(쓸 값 — 머리의 「'」 를 뗀 글) } 들); Pivots(원본이 쓸 행을 품는 피벗 글들) },
       못 할 까닭이 있으면 그 글자. 시트 · 칸마다(주소 · 바탕의 칸 거절 Get-RangeRefusal · 수로 읽히는 글) · 피벗 원본을 본다. 문서를 안
       건드린다 #>
    $sheet = Get-PlanSheet $Document $Cells.Sheet
    if ($sheet -is [string]) { return $sheet }
    $spots = New-Object System.Collections.ArrayList
    foreach ($address in $Cells.Set.Keys) {
        $cell = $null
        try { $cell = $sheet.Range($address) } catch { }
        if ($null -eq $cell) { return "칸 주소 「$address」 를 엑셀이 모른다 — 시트 끝(XFD1048576) 안의 주소를 준다" }
        $value = $Cells.Set[$address]
        $literal = $value -is [string] -and $value.StartsWith($XL_TEXT_MARK)
        if ($literal) { $value = $value.Substring($XL_TEXT_MARK.Length) }
        $formula = -not $literal -and $value -is [string] -and $value.StartsWith('=')
        $why = Get-RangeRefusal $sheet ([int]$cell.Row) ([int]$cell.Column) 1 1 { $true } { $formula }.GetNewClosure()
        if ($why) { return $why }
        if (-not $literal -and $value -is [string] -and -not $value.StartsWith('=')) {
            $number = ConvertFrom-ShownNumber $sheet $value
            if ($null -ne $number) {
                return "$address 에 준 글 「$value」 를 엑셀은 수 $number 로 읽는다 — 글로 들면 합계가 그 칸을 말없이 빼고 센다. 수로 쓰려면 " +
                       "따옴표 없는 수 $number 를(칸의 표시 형식대로 보인다), 글로 두려면 「$XL_TEXT_MARK$value」 처럼 머리에 「$XL_TEXT_MARK」 를 붙여 준다"
            }
        }
        [void]$spots.Add(@{ Address = $address; Cell = $cell; Value = $value; Literal = $literal })
    }
    $name = [string]$sheet.Name
    $rows = @($spots | ForEach-Object { [int]$_.Cell.Row } | Select-Object -Unique)
    try { $pivots = @(Get-PivotsOver $Document $name @($rows | ForEach-Object { @{ Top = $_; Bottom = $_ } })) | Select-Object -Unique }
    catch { return "$($_.Exception.Message) — 쓸 칸을 그 피벗이 읽나를 못 가려 아무것도 안 고쳤다" }
    return @{ Sheet = $sheet; Spots = @($spots); Pivots = @($pivots) }
}

function Save-CellState($Cell) {
    <# 칸의 옛 값 — 되돌릴 때 쓴다(Restore-CellState). @{ Formula(수식 글); Value(값); Prefix(글을 글로 둔 머리 표 — 「'」 · 빈 글); HasFormula } #>
    return @{ Formula = [string]$Cell.Formula; Value = $Cell.Value2; Prefix = [string]$Cell.PrefixCharacter; HasFormula = [bool]$Cell.HasFormula }
}

function Restore-CellState($Cell, $Old) {
    <# 칸을 옛 값(``Old`` — Save-CellState)으로 되돌린다 — 수식 · 오류 값은 수식 글로, 글은 머리 표째(「00123」 이 수로 서지 않게), 수 ·
       참거짓은 값으로, 빈 칸은 비운다 #>
    if ($Old.HasFormula -or $Old.Value -is [int]) { $Cell.Formula = $Old.Formula; return }
    if ($null -eq $Old.Value) { Clear-CellContent $Cell; return }
    if ($Old.Value -is [string]) { $Cell.Value2 = $Old.Prefix + $Old.Value; return }
    # ⚠ 앱이 준 값을 그대로 되쓰면 COM 이 글로 바꾸려다 던질 때가 있다(그 칸에 글을 쓴 뒤) — 형을 밝혀 쓴다
    if ($Old.Value -is [bool]) { $Cell.Value2 = [bool]$Old.Value; return }
    $Cell.Value2 = [double]$Old.Value
}

function Restore-Cells($Saved) {
    <# 쓴 칸들(``Saved`` — @{ Spot; Old } 들)을 옛 값으로 되돌린다 — 다 되돌렸으면(수식 글이 옛 판과 같으면) 참 #>
    $ok = $true
    foreach ($s in $Saved) {
        try {
            Restore-CellState $s.Spot.Cell $s.Old
            if ([string]$s.Spot.Cell.Formula -cne $s.Old.Formula) { $ok = $false }
        } catch { $ok = $false }
    }
    return $ok
}

function Write-CellValues($Spots) {
    <# 칸마다 값을 쓴다(Set-CellTo) — 앱이 쓰기를 막으면(수식 꼴이 틀렸다 따위) 그 까닭 하나(글자)를 내고 멈춘다. 다 쓰면 아무것도 안 낸다 #>
    foreach ($spot in $Spots) {
        try {
            # 「'」 로 밝힌 글은 「=」 로 시작해도 글이다 — 칸 쓰기 손(Set-CellTo)은 「=」 글을 수식으로 쓴다
            if ($spot.Literal) { $spot.Cell.Value2 = $XL_TEXT_MARK + $spot.Value } else { Set-CellTo $spot.Cell $spot.Value }
        }
        catch { return "$($spot.Address) 에 「$($spot.Value)」 를 엑셀이 안 받았다: $($_.Exception.Message)" }
    }
}

function Get-WrittenKeys($Plan) {
    <# 쓴 칸들의 열쇠 — Get-FormulaValues 의 꼴(「시트」 탭 「행」 탭 「열」) → 참 #>
    $keys = @{}
    foreach ($spot in $Plan.Spots) { $keys[(Get-CellKey $Plan.Sheet.Name $spot.Cell.Row $spot.Cell.Column)] = $true }
    return $keys
}

function Get-CellsProblems($Document, $Plan, $Written, $Probe, $After) {
    <# 쓴 뒤 되돌릴 까닭들(글자) — 쓴 칸(``Written`` — 이 부름이 값을 바꾼 칸)의 오류 값 · 입력 규칙 어긋남, 다른 수식 칸에 새로 선 오류 값
       (``Probe`` 의 두 사진과 ``After`` — Get-FormulaValues). 없으면 빈 모음 #>
    foreach ($spot in $Written) {
        if ($spot.Cell.HasFormula -and $spot.Cell.Value2 -is [int]) { "$($spot.Address) 의 수식이 오류 값 $([string]$spot.Cell.Text) 를 낸다" }
        if ($null -ne $spot.Value) {
            if (-not (Test-CellValid $spot.Cell)) { "$($spot.Address) 의 값 「$($spot.Value)」 이 그 칸의 입력 규칙에 안 맞는다" }
        }
    }
    $written = Get-WrittenKeys $Plan
    $broken = @(Get-ChangedFormulas $Probe.Before $Probe.Base $After | Where-Object { $_.Error -and -not $written[(Get-CellKey $_.Sheet $_.Row $_.Col)] })
    if ($broken.Count) { "다른 수식 칸이 오류 값이 됐다 — $(@(Get-CellWords $Document $broken) -join ' · ')" }
}

function Get-CellsCounters($Document, $Plan, $Probe, $After) {
    <# 쓴 칸을 셈하는 자리 — 값이 바뀐 수식 칸(쓴 칸은 뺀다)의 「시트!A1」 글들과 원본이 쓴 행을 품는 피벗 글들(``Plan.Pivots``) #>
    $written = Get-WrittenKeys $Plan
    $moved = @(Get-ChangedFormulas $Probe.Before $Probe.Base $After | Where-Object { -not $written[(Get-CellKey $_.Sheet $_.Row $_.Col)] })
    return @(Get-CellWords $Document $moved) + @($Plan.Pivots)
}

function Set-Cells($Document, $Cells, $Progress) {
    <# 칸 쓰기(``Cells`` — Read-CellsSpec 의 Cells) — @{ Where; Counted(셈하는 자리 글들) } 를 내고, 못 할 까닭이 있으면 @{ Why } (이미 들었으면
       Already 도). 까닭을 다 가린 뒤에야 쓰고, 쓴 뒤 오류 · 입력 규칙에 걸리면 쓴 칸을 되돌리고 Why 를 낸다. 고치다 멈추면 쓴 칸을 되돌려 보고
       되돌렸나를 말에 실어 던진다 — ``Progress``(@{ reached; window })에 어디까지 갔나와 창의 상태를 남긴다. 저장은 안 한다 #>
    $plan = Get-CellsPlan $Document $Cells
    if ($plan -is [string]) { return @{ Why = $plan } }
    $where = "시트 「$($plan.Sheet.Name)」 $(@($plan.Spots | ForEach-Object { $_.Address }) -join ' · ')"
    $left = @($plan.Spots | Where-Object { -not (Test-CellHolds $_.Cell $_.Value) })
    if (-not $left.Count) {
        return @{ Why = "이미 들었다 — $where 칸이 다 그 값을 들었다. 아무것도 안 고쳤다"; Already = @{ op = 'cells'; where = $where } }
    }
    $clean = Test-Clean $Document
    $probe = @{ Before = (Get-FormulaValues $Document '' 0 0); Base = (Get-FormulaValues $Document '' 0 0) }
    $saved = @(foreach ($spot in $left) { @{ Spot = $spot; Old = (Save-CellState $spot.Cell) } })
    $Progress.window = $WINDOW_TOUCHED
    $Progress.reached = "$where 을 쓰는 중"
    try {
        $problems = @(Write-CellValues $left)
        if (-not $problems.Count) {
            $after = Get-FormulaValues $Document '' 0 0
            $problems = @(Get-CellsProblems $Document $plan $left $probe $after)
        }
        $counters = if ($problems.Count) { @() } else { @(Get-CellsCounters $Document $plan $probe $after) }
    } catch {
        $cause = $_.Exception.Message
        if (Restore-Cells $saved) { $Progress.window = $WINDOW_RESTORED; throw "$cause — 쓴 칸을 옛 값으로 되돌렸다" }
        throw "$cause — 쓴 칸을 다 못 되돌렸다. 창의 시트에 반쯤 쓴 칸이 든 채다"
    }
    if ($problems.Count) {
        if (-not (Restore-Cells $saved)) { throw "$($problems -join ' · ') — 쓴 칸을 다 못 되돌렸다. 창의 시트에 반쯤 쓴 칸이 든 채다" }
        if ($clean) { $Document.Saved = $true }   # 되돌린 판은 쓰기 전과 같다 — 사람에게 저장할 고침이 있다고 묻지 않게
        return @{ Why = "쓴 칸을 옛 값으로 되돌렸다 — $($problems -join ' · '). 아무것도 안 고쳤다" }
    }
    return @{ Where = "$where — $(Get-CountersWord $counters)"; Counted = $counters }
}
