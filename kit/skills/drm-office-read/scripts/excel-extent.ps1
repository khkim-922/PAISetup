<#
    엑셀 시트의 바탕 — 자료 범위(A1 부터 마지막 칸까지) · 시트 보이기 상태 읽기(Get-ExcelSheetVisible · Test-ExcelSheetHidden)와, 엑셀
    칸을 읽는 씨앗 조각 싣기. 벗기는 손(strip.ps1)과 입히는 손(change_doc.ps1 — 제가 문서를 안 여는 판에도 싣는다)이 함께 쓴다. 실어도
    아무것도 안 돈다 — 점 소싱은 선다. 다만 Test-ExcelSheetHidden 은 부를 때 값 자리의 $XL_SHEET_VISIBLE 을 읽으므로, office-values.ps1
    을 먼저 실어야 한다(입구 · 싣개 둘이 그렇다). 마지막 칸 찾기(Get-SheetLastCell)는 씨앗의 빌린 사본 excel-last-cell.ps1, 칸이 있는
    시트인가(Test-ExcelGridSheet) · 범위의 칸 격자(Get-CellGrid — 1×1 함정)는 씨앗의 빌린 사본 excel-grid.ps1 이고 여기서 싣는다.
#>

. (Join-Path $PSScriptRoot 'excel-last-cell.ps1')
. (Join-Path $PSScriptRoot 'excel-grid.ps1')

function Get-ExcelSheetVisible {
    <# 시트의 보이기 값(-1 보임 · 0 숨김 · 2 아주 숨김) — 못 읽으면 $null(속성 받기가 지면 던지지 않고 빈 값이 온다 — [int] 로 바꾸면 0
       「숨김」이 된다). 조회(시트) #>
    param($Sheet)
    try { $visible = $Sheet.Visible } catch { return $null }
    if ($null -eq $visible) { return $null }
    return [int]$visible
}

function Test-ExcelSheetHidden {
    <# 시트의 보이기 값이 「보임」이 아닌가 — 숨김 · 아주 숨김이면 참, 보이면 거짓, 못 읽으면 $null. 못 읽은 판을 어떻게 이를지는 부르는
       쪽이 가른다. 조회(시트) #>
    param($Sheet)
    $visible = Get-ExcelSheetVisible $Sheet
    if ($null -eq $visible) { return $null }
    return ($visible -ne $XL_SHEET_VISIBLE)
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
