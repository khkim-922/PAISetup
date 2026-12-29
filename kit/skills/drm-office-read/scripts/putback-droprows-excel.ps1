<#
    엑셀 행을 지운다(`drop_rows`) — 행 번호와 함께 준 그 행의 값이 시트에서 꼭 그 행 하나에만 맞을 때만 지우고, 번호가 밀렸거나 여러 행에 맞거나 병합이 지울 행의 경계에 걸치면 아무것도 안 지운다. 함수와 값만 든다. 앞에 실릴 조각:
    office-values.ps1 · putback-ops.ps1 · putback-base.ps1 · office-session.ps1 · excel-extent.ps1 · putback-excel.ps1. 지우기의 재기는
    putback-dropbase-excel.ps1.

    ops — {"drop_rows": {"sheet": 시트 이름, "rows": {행 번호: {열 글자: 값…}…}} | null}   보기: {"sheet": "과제", "rows": {"5": {"A": "예시"}}}
      - 행마다 표지(그 행의 몇 칸이 든 값 — 글은 읽기가 보인 글 그대로, 수 칸은 수나 화면 꼴)를 준다. 표지는 시트에서 꼭 그 행 하나에만
        맞아야 한다 — 행 번호가 밀린 낡은 읽기 · 다시 부름이 다른 행을 지우지 않게. 맞으면 그 행들을 통째로 지운다(아래 행이 올라오고 수식 ·
        범위는 앱이 줄인다)
      - 지우기 전에 통합 문서를 메모리에 복사해(파일로 안 남는다) 거기서 먼저 지워 보고, 수식 · 이름 · 입력 규칙 · 조건부 서식 · 차트가
        참조를 잃으면(지울 행의 칸을 콕 집어 읽는 자리 — 범위는 줄어 안 깨진다) 그 자리를 대며 거절한다
      - 다시 부름 — 앞 부름이 지운 행의 표지는 시트에 없다. 그것을 「이미 지웠다」로 가를 길이 없어 「없다」로 거절하고 아무것도 안 지운다
      - 못 고칠 까닭: 시트 이름 · 행 번호 · 표지의 꼴(문서 없이), 시트가 없다 · 보호 · 자동 필터 · 자료 끝 밖 ·
        표지가 없다 · 다른 행에 있다 · 여러 행에 맞는다 · 병합이 지울 행의 경계를 가로지른다 · 지우면 #REF! 가 선다 · 앱이 그 행을 못
        지운다(피벗 · 배열 수식)(문서 안)
#>

$DROP_ROW = '^[1-9][0-9]{0,6}$'                   # rows 의 열쇠 — 행 번호

# ── ops — 읽기 · 문서 없이 가리기 ──────────────────────────────────────────────────────────

function Read-DropRowsSpec($Raw) {
    <# ops JSON 의 drop_rows → @{ DropRows(@{ Sheet; Marks(행 번호 글 → 열 글자(대문자) → 값의 차례 있는 사전 — 개체가 아닌 표지는 $false ·
       rows 가 개체가 아니면 $false) } — 칸이 없으면 $null) }. 꼴은 Get-DropRowsRefusal 이 가린다 #>
    $Drop = $Raw.drop_rows
    if ($null -eq $Drop) { return @{ DropRows = $null } }
    $marks = ConvertTo-OpsMap $Drop.rows
    if ($marks) { foreach ($row in @($marks.Keys)) { $marks[$row] = ConvertTo-OpsMap $marks[$row] -Upper } }
    return @{ DropRows = @{ Sheet = [string]$Drop.sheet; Marks = $marks } }
}

function Get-DropRowsRefusal($Ops, [string]$Kind) {
    <# 행 지우기(``Ops.DropRows`` — Read-DropRowsSpec)를 문서 없이 가린 못 할 까닭(글자) — 없으면 $null. 시트 이름 · 행 번호 · 표지의 꼴을 본다 #>
    $Drop = $Ops.DropRows
    if (-not $Drop.Sheet) { return 'drop_rows 의 sheet(지울 시트 이름)가 비었다' }
    if ($Drop.Marks -isnot [System.Collections.IDictionary] -or -not $Drop.Marks.Count) { return 'drop_rows 의 rows 는 {행 번호: {열 글자: 값}} 이고 행을 하나는 준다' }
    foreach ($row in $Drop.Marks.Keys) {
        if ($row -notmatch $DROP_ROW -or [int]$row -gt $XL_ROW_MAX) { return "drop_rows 의 rows 열쇠 「$row」 는 1 부터의 행 번호다" }
        $cells = $Drop.Marks[$row]
        if ($cells -isnot [System.Collections.IDictionary] -or -not $cells.Count) {
            return "drop_rows 의 $row 행 표지는 {열 글자: 값} 이고 칸을 하나는 준다 — 그 행이 맞나를 지우기 전에 값으로 확인한다"
        }
        foreach ($col in $cells.Keys) {
            if ($col -cnotmatch $XL_COLUMN) { return "drop_rows 의 $row 행 표지 열쇠 「$col」 는 열 글자(A · B · AA)가 아니다" }
            $v = $cells[$col]
            if (-not (($v -is [string] -and $v -ne '') -or ($v -isnot [string] -and (Test-OpsScalar $v -Bool)))) {
                return "drop_rows 의 $row 행 표지 $col 열 값은 빈 글이 아닌 글 · 수 · 참거짓이다 — 빈 칸은 표지가 못 된다"
            }
        }
    }
    return $null
}

# ── 손 ──────────────────────────────────────────────────────────────────────────────────

function Invoke-DropRows($Application, $Document, $Ops, $Run) {
    <# 바꿀 것 표의 손(계약은 putback-ops.ps1 머리) — 물음 창을 끈 채 행을 지우고(Remove-MarkedRows) 고친 것 한 줄을 ``Run.Applied`` 에 더한다 #>
    $done = Invoke-ExcelQuiet $Application { Remove-MarkedRows $Application $Document $Ops.DropRows $Run.State }
    return (Add-HandAnswer $Run 'drop_rows' $done @{ counted = @($done.Counted) })
}

function Get-MarkWord($Cells) {
    <# 표지를 말 한 토막으로 — 「A=예시 · B=작성 예시」 #>
    return (@($Cells.Keys | ForEach-Object { "$_=$($Cells[$_])" }) -join ' · ')
}

function Test-GridHolds($Stored, $Shown, [int]$Row, [int]$Col, $Value) {
    <# 자료 범위의 한 칸(값 격자 ``Stored`` · 수 칸의 화면 꼴 ``Shown``)이 표지 값을 들었나 — 글은 칸의 글이나 수 칸의 화면 꼴과, 수는 칸의
       수와, 참거짓은 칸의 참거짓과 견준다. 셈 #>
    if ($Value -is [string] -and $Shown["$Row,$Col"] -ceq $Value.Trim()) { return $true }
    return (Test-StoredHolds $Stored[$Row, $Col] $Value)
}

function Find-MarkRows($Stored, $Shown, $Columns, $Cells) {
    <# 표지(``Cells`` — 열 글자 → 값)가 다 맞는 행 번호들 — 자료 범위(A1 부터)의 행마다 견준다(Test-GridHolds). ``Columns`` 는 열 글자 → 열 번호.
       자료 끝 밖의 열은 빈 칸이라 안 맞는다 #>
    for ($r = 1; $r -le $Stored.GetLength(0); $r++) {
        $all = $true
        foreach ($col in $Cells.Keys) {
            $c = $Columns[$col]
            if ($c -gt $Stored.GetLength(1) -or -not (Test-GridHolds $Stored $Shown $r $c $Cells[$col])) { $all = $false; break }
        }
        if ($all) { $r }
    }
}

function Get-MarkRefusal($Sheet, $Drop) {
    <# 표지(``Drop.Marks``)가 시트에서 꼭 그 행 하나에만 맞나 — 아니면 까닭(글자), 맞으면 $null. 자료 범위의 값을 한 번에 읽고 표지 열의 수
       칸만 화면 꼴을 짓는다(Get-ShownTexts). 문서를 안 건드린다 #>
    $name = [string]$Sheet.Name
    $range = Get-SheetDataRange $Sheet
    if ($null -eq $range) { return "시트 「$name」 가 비었다 — 지울 행이 없다" }
    $stored = Get-CellGrid $range 'Value2'
    $columns = @{}
    foreach ($col in @($Drop.Marks.Values | ForEach-Object { $_.Keys }) | Select-Object -Unique) {
        $n = Get-ColumnNumber $Sheet $col
        if ($n -is [string]) { return $n }
        $columns[$col] = $n
    }
    $isNumber = [Array]::CreateInstance([bool], [int[]]@($stored.GetLength(0), $stored.GetLength(1)), [int[]]@(1, 1))
    foreach ($c in @($columns.Values | Where-Object { $_ -le $stored.GetLength(1) })) {
        for ($r = 1; $r -le $stored.GetLength(0); $r++) { $isNumber[$r, $c] = Test-StoredNumber $stored[$r, $c] }
    }
    $shown = Get-ShownTexts $Sheet $isNumber
    foreach ($row in $Drop.Marks.Keys) {
        $cells = $Drop.Marks[$row]
        $at = @(Find-MarkRows $stored $shown $columns $cells)
        $mark = "행 $row 의 표지 「$(Get-MarkWord $cells)」"
        if (-not $at.Count) { return "$mark 가 시트 「$name」 어디에도 없다 — 앞 부름이 지웠으면 시트는 이미 그 판이다. 아무것도 안 지웠다" }
        if ($at -notcontains [int]$row) { return "행 번호가 어긋났다 — $mark 는 $($at -join ' · ') 행에 있다. 시트를 다시 읽고 부른다. 아무것도 안 지웠다" }
        if ($at.Count -gt 1) { return "$mark 가 $($at -join ' · ') 행에 다 맞는다 — 그 행에만 맞게 열을 더 준다. 아무것도 안 지웠다" }
    }
    return $null
}

function Get-RowBlocks($Rows) {
    <# 행 번호들 → 이어진 토막 @{ Top; Bottom } 들(위에서 아래로) #>
    $sorted = @($Rows | ForEach-Object { [int]$_ } | Sort-Object -Unique)
    $i = 0
    while ($i -lt $sorted.Count) {
        $top = $sorted[$i]
        while ($i + 1 -lt $sorted.Count -and $sorted[$i + 1] -eq $sorted[$i] + 1) { $i++ }
        @{ Top = $top; Bottom = $sorted[$i] }
        $i++
    }
}

function Get-MergeCrossing($Sheet, $Blocks, [int]$LastCol) {
    <# 지울 토막(``Blocks``)의 경계를 가로지르는 병합 — 그 병합 주소(글자), 없으면 빈 글자. 토막 밖으로 뻗는 병합은 토막의 첫 행이나 끝 행에
       닿으므로 그 두 행만 본다. 토막에 병합이 하나도 없으면(앱은 거짓을 준다) 칸마다 묻지 않는다 #>
    foreach ($b in $Blocks) {
        $band = $Sheet.Range($Sheet.Cells.Item($b.Top, 1), $Sheet.Cells.Item($b.Bottom, $LastCol))
        if ($band.MergeCells -eq $false) { continue }
        foreach ($r in @($b.Top, $b.Bottom | Select-Object -Unique)) {
            for ($c = 1; $c -le $LastCol; $c++) {
                $cell = $Sheet.Cells.Item($r, $c)
                if (-not $cell.MergeCells) { continue }
                $area = $cell.MergeArea
                if ([int]$area.Row -lt $b.Top -or [int]$area.Row + [int]$area.Rows.Count - 1 -gt $b.Bottom) { return [string]$area.Address($false, $false) }
            }
        }
    }
    return ''
}

function Get-DropPlan($Document, $Drop) {
    <# 행 지우기의 자리 — @{ Sheet; Blocks(지울 토막들); Rows(지울 행 번호들) }, 못 할 까닭이 있으면 그 글자. 시트(있나 · 보호 · 필터) ·
       자료 끝 · 표지 · 병합을 본다. 문서를 안 건드린다 #>
    $sheet = Get-PlanSheet $Document $Drop.Sheet
    if ($sheet -is [string]) { return $sheet }
    $name = [string]$sheet.Name
    $why = Get-SheetLockRefusal $sheet '행을 지울'
    if ($why) { return $why }
    $last = Get-SheetLastCell $sheet
    $rows = @($Drop.Marks.Keys | ForEach-Object { [int]$_ })
    $outside = @($rows | Where-Object { $_ -gt $last.Row })
    if ($outside.Count) { return "행 $($outside -join ' · ') 이 시트 「$name」 의 자료 끝($($last.Row) 행) 밖이다" }
    $why = Get-MarkRefusal $sheet $Drop
    if ($why) { return $why }
    $blocks = @(Get-RowBlocks $rows)
    $used = $sheet.UsedRange
    $lastCol = [Math]::Max([int]$last.Col, [int]$used.Column + [int]$used.Columns.Count - 1)
    $merge = Get-MergeCrossing $sheet $blocks $lastCol
    if ($merge) { return "병합 $merge 이 지울 행의 경계를 가로지른다 — 지우면 병합이 잘린다. 병합 밖의 행만 주거나 사람이 창에서 고친다" }
    return @{ Sheet = $sheet; Blocks = $blocks; Rows = @($rows | Sort-Object -Unique) }
}

function Remove-RowBlocks($Sheet, $Blocks) {
    <# 행 토막들(@{ Top; Bottom })을 아래 토막부터 지운다 — 위 토막의 행 번호가 안 밀린다. 사본에서 깨짐을 잴 때와 문서에서 지울 때가 같은 차례여야 잰 것이 맞다 #>
    foreach ($b in @($Blocks | Sort-Object { $_.Top } -Descending)) {
        [void]$Sheet.Range($Sheet.Rows.Item($b.Top), $Sheet.Rows.Item($b.Bottom)).EntireRow.Delete()
    }
}

# ── 지우기 ──────────────────────────────────────────────────────────────────────────────

function Remove-MarkedRows($Application, $Document, $Drop, $Progress) {
    <# 행 지우기(``Drop`` — Read-DropRowsSpec 의 DropRows) — @{ Where; Counted(원본이 지운 행을 품던 피벗 글들) } 를 내고, 못 할 까닭이 있으면
       @{ Why }. 재고 지우고 다시 재는 차례 · 던지는 때는 Invoke-MeasuredDrop 이 든다. 저장은 안 한다 #>
    $plan = Get-DropPlan $Document $Drop
    if ($plan -is [string]) { return @{ Why = $plan } }
    $name = [string]$plan.Sheet.Name
    $where = "시트 「$name」 $($plan.Rows -join ' · ') 행"
    $pivots = @()
    $why = Get-PivotRefusal $Document $name $plan.Blocks ([ref]$pivots)
    if ($why) { return @{ Why = $why } }
    $target = @{ Object = "$where 을"; Unit = '행'; Gone = '지운 행은'; Sheet = $name; Rows = $plan.Rows
                 Loss = "참조를 잃는($REF_BROKEN)"; Reader = '지울 행의 칸을 콕 집어 읽는 자리다' }
    $why = Invoke-MeasuredDrop $Application $Document $Progress $target { param($Book) Remove-RowBlocks $Book.Worksheets.Item($name) $plan.Blocks }
    if ($why) { return @{ Why = $why } }
    $stale = if ($pivots.Count) { " — $(@($pivots) -join ' · ') 은 새로 고치기 전에는 지운 행을 센다" } else { '' }
    return @{ Where = "$where 을 지웠다$stale$(Get-UnreadRulesWord $Document)"; Counted = @($pivots) }
}
