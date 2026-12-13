<#
    엑셀 시트의 바탕 — 자료 범위(A1 부터 마지막 칸까지)와, 엑셀 칸을 읽는 씨앗 조각 싣기. 벗기는 손(strip.ps1)과 입히는 손(change_doc.ps1 —
    제가 문서를 안 여는 판에도 싣는다)이 함께 쓴다. 실어도 아무것도 안 돈다 — 다른 조각의 값에 기대지 않아 홀로 점 소싱해도 선다.
    마지막 칸 찾기(Get-SheetLastCell)는 씨앗의 빌린 사본 excel-last-cell.ps1, 칸이 있는 시트인가(Test-ExcelGridSheet) · 범위의 칸
    격자(Get-CellGrid — 1×1 함정)는 씨앗의 빌린 사본 excel-grid.ps1 이고 여기서 싣는다.
#>

. (Join-Path $PSScriptRoot 'excel-last-cell.ps1')
. (Join-Path $PSScriptRoot 'excel-grid.ps1')

function Get-SheetDataRange {
    <# 시트의 자료 범위 — A1 에서 값이나 수식이 든 마지막 칸(Get-SheetLastCell)까지. 빈 시트는 $null, 끝 칸을 못 세면 던진다. 조회(시트).
       칸을 훑는 손은 쓰인 범위(UsedRange) 대신 이것을 읽는다 — 까닭은 Get-SheetLastCell 머리의 둘째 ⚠ #>
    param($Sheet)
    $last = Get-SheetLastCell $Sheet
    if (-not $last.Row) { return $null }
    # ⚠ 쉼표로 감싸 낸다 — 범위는 칸 모음이라 그대로 내면 PowerShell 이 칸마다 풀어 낸다
    return , $Sheet.Range($Sheet.Cells.Item(1, 1), $Sheet.Cells.Item($last.Row, $last.Col))
}
