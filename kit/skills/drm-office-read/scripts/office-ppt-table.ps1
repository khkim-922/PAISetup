<#
    오피스 씨앗 — 덱 표 칸 받기: 표 도형의 칸 글을 행마다 받고(Get-PptTableCells), 합친 칸의 덮인 자리는 빈 글로 둔다. 값은
    office-com-values.ps1 이 들고, 함수만 들어 실어도 아무것도 안 돈다.
    ⚠ **빌려 온 자다** — 진본은 claude-config `seeds/office/office-ppt-table.ps1`(같은 저장소 · 같은 판)이고,
      고침은 **진본에서 받는다** — 이 사본을 손으로 고치지 않는다.

    ⚠ 진본은 claude-config `seeds/office/office-ppt-table.ps1` 한 자리다 — 받는 쪽은 스킬 drm-office-read `scripts/office-ppt-table.ps1`(같은 저장소의
    빌린 사본)이다. 씨앗의 규율과 받는 꼴은 `seeds/office/README.md` 가 든다.
#>

function Get-PptCellBox {
    <# 표 칸 도형의 자리 상자 @(왼, 위, 너비, 높이)(pt). 못 읽으면 $null — 그 칸은 합친 칸으로 안 가른다. 조회(도형) #>
    param($CellShape)
    try { return , @([double]$CellShape.Left, [double]$CellShape.Top, [double]$CellShape.Width, [double]$CellShape.Height) }
    catch { return $null }
}

function Test-PptSameBox {
    <# 두 상자가 $PPT_CELL_SAME_PT 안으로 같나 — 파워포인트 개체 모형에는 합침 여부 속성이 없어, 같은 상자가 곧 같은 합친 칸이다. 셈 #>
    param($A, $B)
    if ($null -eq $A -or $null -eq $B) { return $false }
    for ($i = 0; $i -lt 4; $i++) { if ([Math]::Abs($A[$i] - $B[$i]) -gt $PPT_CELL_SAME_PT) { return $false } }
    return $true
}

function Get-PptTableCells {
    <# 표 도형의 칸 글을 행마다 받는다 — 합친 칸의 덮인 자리(왼쪽 · 위 칸과 상자가 같다)는 빈 글이다: 덮인 칸은 합친 칸의 글과 상자를
       그대로 돌려주어, 비워 두지 않으면 한 값이 칸 수만큼 읽혀 더해진다. 칸이 다 빈 행도 그대로 낸다 — 거르기는 줄을 짓는 쪽의 꼴이다.
       칸을 읽다 지면 그때까지 다 받은 행과 진 자리를 낸다 — 진 칸을 빈 칸으로 두거나 앞 행만 내면 모르는 칸이 빈 칸 · 표 전부로 읽힌다.
       조회(도형). 내는 것: @{ Rows = 행마다 칸 글 열을 든 List; Cut = 다 읽었으면 $null, 졌으면 @{ Row; Col; Reason = 앱의 까닭 } } #>
    param($Shape)
    $rows = New-Object System.Collections.Generic.List[object]
    $cut = $null
    $r = 1; $c = 1
    try {
        # 속성 받기가 지면 던지지 않고 $null 이 온다 — 빈 표 · 빈 칸으로 읽히지 않게 그 값을 진 자리로 돌린다
        $tbl = $Shape.Table
        if ($null -eq $tbl -or $null -eq $tbl.Rows -or $null -eq $tbl.Columns) { throw $PPT_CELL_NULL }
        $boxes = @{}
        for ($r = 1; $r -le $tbl.Rows.Count; $r++) {
            $rowCells = @()
            for ($c = 1; $c -le $tbl.Columns.Count; $c++) {
                $cellShape = $tbl.Cell($r, $c).Shape
                $box = Get-PptCellBox $cellShape
                $boxes["$r,$c"] = $box
                if ((Test-PptSameBox $box $boxes["$r,$($c - 1)"]) -or (Test-PptSameBox $box $boxes["$($r - 1),$c"])) {
                    $rowCells += ''
                    continue
                }
                $range = $cellShape.TextFrame.TextRange
                if ($null -eq $range) { throw $PPT_CELL_NULL }
                $rowCells += [string]$range.Text
            }
            $rows.Add($rowCells)
        }
    } catch { $cut = @{ Row = $r; Col = $c; Reason = $_.Exception.Message } }
    return @{ Rows = $rows; Cut = $cut }
}
