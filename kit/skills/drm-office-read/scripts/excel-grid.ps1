<#
    엑셀 씨앗 — 칸이 있는 시트인가(Test-ExcelGridSheet) · 범위의 칸 값을 늘 2 차원으로 받기(Get-CellGrid). 다른 조각의 값에 기대지 않아
    홀로 점 소싱해도 서고, 함수만 들고 실어도 아무것도 안 돈다.
    ⚠ **빌려 온 자다** — 진본은 claude-config `seeds/office/excel-grid.ps1`(같은 저장소 · 같은 판)이고,
      고침은 **진본에서 받는다** — 이 사본을 손으로 고치지 않는다.

    ⚠ 진본은 claude-config `seeds/office/excel-grid.ps1` 한 자리다 — 받는 쪽은 스킬 drm-office-read `scripts/excel-grid.ps1`(같은 저장소의 빌린
    사본)이다. 씨앗의 규율과 받는 꼴은 `seeds/office/README.md` 가 든다.
#>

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
       앱이 값을 안 준 것이라 던진다(속성 받기가 지면 던지지 않고 빈 값이 온다). 조회(범위) #>
    $values = $Range.$Property
    if ($Required -and $null -eq $values) { throw "엑셀이 범위의 $Property 를 안 줬다" }
    if ($values -is [array]) { return , $values }
    $grid = [Array]::CreateInstance([object], [int[]]@(1, 1), [int[]]@(1, 1))
    $grid[1, 1] = $values
    return , $grid
}
