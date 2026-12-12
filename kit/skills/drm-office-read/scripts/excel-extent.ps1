<#
    엑셀 시트의 바탕 — 값이나 수식이 든 마지막 칸 찾기 · 칸이 있는 시트인가 · 범위의 칸 격자(1×1 함정). 벗기는 손(strip.ps1)과 입히는
    손(change_doc.ps1 — 제가 문서를 안 여는 판에도 싣는다)이 함께 쓴다. 실어도 아무것도 안 돈다 — 다른 조각의 값에
    기대지 않아 홀로 점 소싱해도 선다. 마지막 칸 찾기(Get-SheetLastCell)는 씨앗의 빌린 사본(excel-last-cell.ps1)이고 여기서 싣는다.
#>

. (Join-Path $PSScriptRoot 'excel-last-cell.ps1')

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
