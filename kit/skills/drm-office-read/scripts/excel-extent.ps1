<#
    엑셀 시트의 바탕 — 값이나 수식이 든 마지막 칸 찾기 · 칸이 있는 시트인가 · 범위의 칸 격자(1×1 함정). 벗기는 손(strip.ps1)과 입히는
    손(change_doc.ps1 — 제가 문서를 안 여는 판에도 싣는다)이 함께 쓴다. 실어도 아무것도 안 돈다 — 다른 조각의 값에
    기대지 않아 홀로 점 소싱해도 선다.
#>

function Find-LastFilled {
    <# $Low ~ $High 에서 $FilledFrom 이 참인 가장 큰 수 — 없으면 0. $FilledFrom(n) 은 「n 부터 끝까지 값이 있나」라 n 이 커질수록 참에서
       거짓으로 한 번만 바뀐다. 반씩 좁혀 물음은 범위 크기의 로그만큼이다 #>
    param([int]$Low, [int]$High, [scriptblock]$FilledFrom)
    if (-not (& $FilledFrom $Low)) { return 0 }
    while ($Low -lt $High) {
        $mid = [int][Math]::Floor(($Low + $High + 1) / 2)
        if (& $FilledFrom $mid) { $Low = $mid } else { $High = $mid - 1 }
    }
    return $Low
}

function Get-SheetLastCell {
    <# 시트에서 값이나 수식이 든 마지막 행과 마지막 열 — @{ Row; Col }, 빈 시트는 둘 다 0, 쓰인 범위를 못 받으면 던진다. 조회(시트).
       쓰인 범위(UsedRange) 안에서 「여기부터 끝까지 빈가」를 CountA 로 물어 반씩 좁힌다 — 행 · 열마다 스무 번 남짓의 물음이다.
       ⚠ Range.Find 를 안 쓴다 — 자동 필터가 숨긴 행을 건너뛰어, 끝 행들이 숨은 시트에서 끝을 줄인다. CountA 는 숨은
         칸도 센다
       ⚠ 쓰인 범위의 끝을 그대로 쓰지 않는다 — 서식 · 지운 흔적이 시트 끝(104 만 행)까지 끌려 있으면 자료의 수천 배가 된다 #>
    param($Sheet)
    $used = $Sheet.UsedRange
    # 속성 받기가 지면 던지지 않고 $null 이 온다 — 그대로 셈하면 빈 시트(0)로 읽힌다. 못 셌다는 던짐으로 부르는 쪽에 넘긴다
    if ($null -eq $used) { throw '엑셀이 그 시트의 쓰인 범위(UsedRange)를 안 줬다' }
    $top = [int]$used.Row
    $left = [int]$used.Column
    $bottom = $top + [int]$used.Rows.Count - 1
    $right = $left + [int]$used.Columns.Count - 1
    $fn = $Sheet.Application.WorksheetFunction
    $rowsFrom = { param($n) $fn.CountA($Sheet.Range($Sheet.Rows.Item($n), $Sheet.Rows.Item($bottom))) -gt 0 }.GetNewClosure()
    $colsFrom = { param($n) $fn.CountA($Sheet.Range($Sheet.Columns.Item($n), $Sheet.Columns.Item($right))) -gt 0 }.GetNewClosure()
    $row = Find-LastFilled -Low $top -High $bottom -FilledFrom $rowsFrom
    if ($row -eq 0) { return @{ Row = 0; Col = 0 } }
    return @{ Row = $row; Col = (Find-LastFilled -Low $left -High $right -FilledFrom $colsFrom) }
}

function Get-SheetDataRange {
    <# 시트의 자료 범위 — A1 에서 값이나 수식이 든 마지막 칸(Get-SheetLastCell)까지. 빈 시트는 $null, 끝 칸을 못 세면 던진다. 조회(시트).
       칸을 훑는 손은 쓰인 범위(UsedRange) 대신 이것을 읽는다 — 까닭은 Get-SheetLastCell 머리의 둘째 ⚠ #>
    param($Sheet)
    $last = Get-SheetLastCell $Sheet
    if (-not $last.Row) { return $null }
    # ⚠ 쉼표로 감싸 낸다 — 범위는 칸 모음이라 그대로 내면 PowerShell 이 칸마다 풀어 낸다
    return , $Sheet.Range($Sheet.Cells.Item(1, 1), $Sheet.Cells.Item($last.Row, $last.Col))
}

function Test-ExcelGridSheet {
    <# 칸이 있는 시트인가 — 시트의 칸 모음(Cells)이 있나를 묻는다. 시트째 차트는 그 속성이 없어 빈 값이 온다. 조회(시트)
       ⚠ 칸 모음의 수(Cells.Count)로 가르지 않는다 — 칸 시트에서는 그 수가 Int32 를 넘어 빈 값이 오고, 차트 시트에서는 빈 값의 Count 가
       0 이라 어느 쪽도 지지 않는다 #>
    param($Sheet)
    try { return ($null -ne $Sheet.Cells) } catch { return $false }
}

function Get-CellGrid($Range, [string]$Property, [switch]$Required) {
    <# 범위의 칸 값(``Property`` — Formula · Value2)을 한 번에 읽어 1 부터 세는 2 차원 배열로 낸다. ⚠ 1×1 범위는 앱이 배열이 아니라
       낱값으로 준다 — 그 함정을 여기 한 자리에서 받아 늘 [행, 열] 로 읽게 한다. ``Required`` 면 빈 값이 칸이 비었다는 뜻일 수 없는 범위다 —
       앱이 값을 안 준 것이라 던진다(속성 받기가 지면 던지지 않고 빈 값이 온다) #>
    $values = $Range.$Property
    if ($Required -and $null -eq $values) { throw "엑셀이 범위의 $Property 를 안 줬다" }
    if ($values -is [array]) { return , $values }
    $grid = [Array]::CreateInstance([object], [int[]]@(1, 1), [int[]]@(1, 1))
    $grid[1, 1] = $values
    return , $grid
}
