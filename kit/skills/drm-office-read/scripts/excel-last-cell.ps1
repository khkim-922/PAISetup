<#
    엑셀 씨앗 — 값이나 수식이 든 마지막 칸 찾기(Get-SheetLastCell · 반씩 좁히기 Find-LastFilled). 다른 조각의 값에 기대지 않아 홀로
    점 소싱해도 서고, 함수만 들고 실어도 아무것도 안 돈다.
    ⚠ **빌려 온 자다** — 진본은 claude-config `seeds/office/excel-last-cell.ps1`(같은 저장소 · 같은 판)이고,
      고침은 **진본에서 받는다** — 이 사본을 손으로 고치지 않는다.

    ⚠ 진본은 claude-config `seeds/office/excel-last-cell.ps1` 한 자리다 — 받는 쪽은 스킬 drm-office-read `scripts/excel-last-cell.ps1`(같은 저장소의 빌린
    사본)이다. 씨앗의 규율과 받는 꼴은 `seeds/office/README.md` 가 든다.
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
