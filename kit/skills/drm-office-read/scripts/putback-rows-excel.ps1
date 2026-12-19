<#
    drm-office-read 입히는 손의 행 더하기(rows · 엑셀) — 본보기 행을 본떠 같은 시트에 행을 넣고 값을 쓴다.
    함수와 값만 든다.
    앞에 실릴 조각: putback-ops.ps1 · putback-base.ps1 · office-session.ps1 · excel-extent.ps1 · putback-excel.ps1.

    ops — {"rows": {"sheet": 시트 이름, "like": 본보기 행, "after": 그 행 뒤에 넣는다, "values": [{열 글자: 값…}…], "count": "out" | "in"} | null}
      - ``after`` 행 뒤에 values 의 행 수만큼 행을 넣고, 넣은 행마다 ``like`` 행을 통째로 본뜬 뒤(서식 · 높이 ·
        병합 · 입력 규칙 · 수식 — 수식은 새 자리를 가리키게 옮는다) 글 칸을 비우고 values 를 쓴다. 값은 글 · 수 · 참거짓 · null(비움)이고, 글은
        글로 들며(앱이 수 · 날짜로 바꾸지 않는다) ``=`` 로 시작하면 영어 함수 이름 · A1 꼴의 수식이다. 안 준 열은 비고 본보기의 수식은 남는다.
        넣은 뒤 새 행을 셈하는 자리(수식 칸 · 피벗 원본)를 잰다 — 새 행에 시험 값을 넣어 값이 바뀐 수식 칸을 센다(다른 시트 · 이름 · 열 통째
        참조가 다 걸린다). ``count`` 가 out(기본 — 예시 행이 실적 · 목표로 셈해지지 않는다)인데 셈하는 자리가 있으면 넣은 행을 걷고 그 자리를
        대며 거절한다. in 이면 셈하는 자리를 결과에 싣는다
      - 다시 부름 — 넣을 자리 바로 밑에 같은 값의 행들이 이미 있으면 「이미 들었다」로 거절한다
      - 못 고칠 까닭: 시트 이름 · 행 번호 · 값의 꼴 · count(문서 없이), 시트가 없거나 보호됐거나 자동 필터가 행을
        숨겼다 · 본보기 행이 비었거나 여러 행 병합에 든다 · 넣을 자리가 병합을 가로지르거나 값의 열이 병합의 첫 열이 아니다(문서 안)
#>

# 행 더하기(rows) — 새 행을 셈하는 자리를 재는 시험 값. SUM · COUNT · COUNTA 가 다 바뀌는 수다
$ROWS_PROBE = 1

# ── ops — 읽기 · 문서 없이 가리기 ──────────────────────────────────────────────────────────

function Read-RowsSpec($Raw) {
    <# ops JSON 의 rows → @{ Rows(@{ Sheet; Like; After; Lines(행마다 열 글자(대문자) → 값의 차례 있는 사전 — 사전이 아닌 행은 $false);
       Counting } — 칸이 없으면 $null) }. 꼴은 Get-RowsRefusal 이 가린다 #>
    $Rows = $Raw.rows
    if ($null -eq $Rows) { return @{ Rows = $null } }
    $values = ConvertTo-OpsLines $Rows.values -Upper
    $count = if ($null -eq $Rows.count) { $ROWS_COUNT_OUT } else { [string]$Rows.count }
    return @{ Rows = @{ Sheet = [string]$Rows.sheet; Like = $Rows.like; After = $Rows.after; Lines = $values; Counting = $count } }
}

function Get-RowsRefusal($Ops, [string]$Kind) {
    <# 행 더하기(``Ops.Rows`` — Read-RowsSpec)를 문서 없이 가린 못 할 까닭(글자) — 없으면 $null. 시트 이름 · 행 번호 · 값의 꼴 · count 를 본다 #>
    $Rows = $Ops.Rows
    if (-not $Rows.Sheet) { return 'rows 의 sheet(넣을 시트 이름)가 비었다' }
    foreach ($key in 'Like', 'After') {
        $n = $Rows[$key]
        if (-not (Test-OpsNumber $n 1)) { return "rows 의 $($key.ToLowerInvariant()) 는 1 부터의 행 번호다" }
    }
    $why = Get-RowsValuesRefusal $Rows.Lines '열 글자' $XL_COLUMN '열 글자(A · B · AA)가 아니다' '열' -Bool
    if ($why) { return $why }
    return (Get-RowsCountRefusal $Rows.Counting)
}

# ── 손 ──────────────────────────────────────────────────────────────────────────────────

function Invoke-Rows($Application, $Document, $Ops, $Run) {
    <# 바꿀 것 표의 손(계약은 putback-ops.ps1 머리) — 물음 창을 끈 채 행을 더하고(Add-LikeRows) 고친 것 한 줄을 ``Run.Applied`` 에, 이미 든
       행이면 ``Run.Already`` 에 더한다 #>
    $done = Invoke-ExcelQuiet $Application { Add-LikeRows $Document $Ops.Rows $Run.State }
    return (Add-HandAnswer $Run 'rows' $done @{ counted = @($done.Counted) })
}

function Get-RowsPlan($Document, $Rows) {
    <# 행 더하기의 자리 — @{ Sheet; At(넣을 첫 행); N(넣을 행 수); Like(본보기 행); LastCol(자료 끝 열); Columns(열 글자 → 열 번호) }, 못 할
       까닭이 있으면 그 글자. 시트(있나 · 보호 · 필터로 숨은 행) · 본보기 행(자료 안 · 비었나 · 여러 행 병합) · 넣을 자리(자료 안 · 병합을
       가로지르나) · 값의 열(앱이 아는 열인가 · 병합의 첫 열인가)을 본다. 문서를 안 건드린다 #>
    $sheet = Get-PlanSheet $Document $Rows.Sheet
    if ($sheet -is [string]) { return $sheet }
    $name = [string]$sheet.Name
    $why = Get-SheetLockRefusal $sheet '행을 넣을'
    if ($why) { return $why }
    $last = Get-SheetLastCell $sheet
    if (-not $last.Row) { return "시트 「$name」 가 비었다 — 본뜰 행이 없다" }
    $like, $after = [int]$Rows.Like, [int]$Rows.After
    if ($like -gt $last.Row) { return "본보기 행 $like 이 시트 「$name」 의 자료 끝($($last.Row) 행) 밖이다" }
    if ($after -gt $last.Row) { return "after $after 이 시트 「$name」 의 자료 끝($($last.Row) 행) 밖이다 — 끝에 붙이려면 $($last.Row) 를 준다" }
    $likeRange = $sheet.Range($sheet.Cells.Item($like, 1), $sheet.Cells.Item($like, $last.Col))
    if (-not $sheet.Application.WorksheetFunction.CountA($likeRange)) { return "본보기 행 $like 이 비었다 — 값이나 수식이 든 입력 행을 준다" }
    $at = $after + 1
    for ($c = 1; $c -le $last.Col; $c++) {
        $cell = $sheet.Cells.Item($like, $c)
        if ($cell.MergeCells -and $cell.MergeArea.Rows.Count -gt 1) {
            return "본보기 행 $like 이 여러 행 병합($($cell.MergeArea.Address($false, $false)))에 든다 — 한 행짜리 입력 행을 본보기로 준다"
        }
        $below = $sheet.Cells.Item($at, $c)
        if ($below.MergeCells -and $below.MergeArea.Row -lt $at) {
            return "$after 행과 $at 행이 병합($($below.MergeArea.Address($false, $false)))으로 이어져 그 사이에 넣으면 병합이 늘어난다 — 병합 밖의 자리를 준다"
        }
    }
    $columns = [ordered]@{}
    foreach ($col in @($Rows.Lines | ForEach-Object { $_.Keys }) | Select-Object -Unique) {
        $n = 0
        try { $n = [int]$sheet.Range("${col}1").Column } catch { }
        if (-not $n) { return "열 「$col」 이 엑셀에 없다" }
        $cell = $sheet.Cells.Item($like, $n)
        if (Test-MergeTail $cell $n) {
            return "$col 열은 본보기 행의 병합($($cell.MergeArea.Address($false, $false))) 안이다 — 병합의 첫 열에 값을 준다"
        }
        $columns[$col] = $n
    }
    return @{ Sheet = $sheet; At = $at; N = $Rows.Lines.Count; Like = $like; LastCol = $last.Col; Columns = $columns }
}

function Test-RowsIn($Plan, $Rows) {
    <# 넣을 자리(``Plan.At`` 부터)의 행들이 values 를 다 들었나 — 앞 부름(시간 초과로 끊긴 판 따위)이 이미 넣은 자리다. 문서를 안 건드린다 #>
    $sheet = $Plan.Sheet
    for ($i = 0; $i -lt $Plan.N; $i++) {
        $cells = $Rows.Lines[$i]
        foreach ($col in $cells.Keys) {
            if (-not (Test-CellHolds $sheet.Cells.Item($Plan.At + $i, $Plan.Columns[$col]) $cells[$col])) { return $false }
        }
    }
    return $true
}

function Get-InputCells($Sheet, [int]$Row, [int]$LastCol) {
    <# 한 행의 값을 받는 칸들 — 1 열부터 ``LastCol`` 까지, 수식 칸과 병합의 첫 칸이 아닌 칸은 뺀다 #>
    for ($c = 1; $c -le $LastCol; $c++) {
        $cell = $Sheet.Cells.Item($Row, $c)
        if ($cell.HasFormula) { continue }
        if (Test-MergeTail $cell $c) { continue }
        $cell
    }
}



function Copy-LikeRow($Sheet, [int]$Like, [int]$Row, [int]$LastCol) {
    <# ``Like`` 행을 ``Row`` 행에 통째로 본뜨고(서식 · 높이 · 병합 · 입력 규칙 · 수식 — 수식은 새 자리를 가리키게 옮는다) 글 칸을 비운다 #>
    [void]$Sheet.Rows.Item($Like).Copy($Sheet.Rows.Item($Row))
    foreach ($cell in @(Get-InputCells $Sheet $Row $LastCol)) { if ($null -ne $cell.Value2) { Clear-CellContent $cell } }
}



function Get-ProbedValues($Document, $Plan) {
    <# 넣은 행(``Plan`` — Get-RowsPlan, 행은 이미 들었고 값 받는 칸은 비었다)을 셈하는 자리를 재는 첫 걸음 — 수식 칸 값(Get-FormulaValues)을
       시험 전에 두 번(Before · Base — 둘이 다른 칸은 NOW · RAND 같은 휘발 함수다)과, 값 받는 칸에 시험 값을 넣었을 때(Probed — 범위에 드나 ·
       SUM · COUNT 류) 떠서 @{ Before; Base; Probed } 를 낸다. 시험 값은 걷고 낸다 — 칸은 다시 빈다 #>
    $sheet, $first = $Plan.Sheet, $Plan.At
    $last = $first + $Plan.N - 1
    $name = [string]$sheet.Name
    $before = Get-FormulaValues $Document $name $first $last
    $base = Get-FormulaValues $Document $name $first $last
    $probes = @(for ($r = $first; $r -le $last; $r++) { Get-InputCells $sheet $r $Plan.LastCol })
    foreach ($cell in $probes) { $cell.Value2 = [double]$ROWS_PROBE }
    try { $probed = Get-FormulaValues $Document $name $first $last }
    finally { foreach ($cell in $probes) { Clear-CellContent $cell } }
    return @{ Before = $before; Base = $base; Probed = $probed }
}

function Get-RowsCounters($Document, $Plan, $Probe) {
    <# 넣은 행(``Plan`` — Get-RowsPlan, 진짜 값이 이미 들었다)을 셈하는 자리 — 수식 칸 주소(「시트!A1」)와 피벗 글들. 시험 값으로 뜬 값
       (``Probe`` — Get-ProbedValues)과 진짜 값을 쓴 뒤의 값(조건 · 최댓값 류 — SUMIF · MAX)에서 바뀐 수식 칸을 센다. 다른 시트 · 이름 · 열 통째
       참조가 다 걸린다. 휘발 칸은 뺀다 #>
    $first = $Plan.At
    $last = $first + $Plan.N - 1
    $name = [string]$Plan.Sheet.Name
    $before, $base, $probed = $Probe.Before, $Probe.Base, $Probe.Probed
    $written = Get-FormulaValues $Document $name $first $last
    $cells = @(foreach ($key in $base.Keys) {
        if ($before[$key] -cne $base[$key] -or ($probed[$key] -ceq $base[$key] -and $written[$key] -ceq $base[$key])) { continue }
        $ws, $r, $c = $key -split "`t"
        @{ Sheet = $ws; Row = [int]$r; Col = [int]$c }
    })
    return @(Get-CellWords $Document $cells) + @(Get-PivotsOver $Document $name @(@{ Top = $first; Bottom = $last }))
}

function Write-RowValues($Plan, $Lines) {
    <# 넣은 행마다 values(``Lines``)의 열에 값을 쓴다(Set-CellTo) #>
    for ($i = 0; $i -lt $Plan.N; $i++) {
        $cells = $Lines[$i]
        foreach ($col in $cells.Keys) { Set-CellTo $Plan.Sheet.Cells.Item($Plan.At + $i, $Plan.Columns[$col]) $cells[$col] }
    }
}

function Add-LikeRows($Document, $Rows, $Progress) {
    <# 행 더하기(``Rows`` — Read-RowsSpec 의 Rows) — @{ Where; Counted(셈하는 자리 글들) } 를 내고, 못 할 까닭이 있으면 @{ Why } (이미 들었으면
       Already 도). 까닭을 다 가린 뒤에야 행을 넣고, 셈하지 말라는데 셈하는 자리가 있으면 넣은 행을 걷고 Why 를 낸다. 고치다 멈추면 넣은
       행을 걷어 보고, 걷었나를 말에 실어 던진다 — ``Progress``(@{ reached; window })에 어디까지 갔나와 창의 상태를 남긴다. 저장은 안 한다 #>
    $plan = Get-RowsPlan $Document $Rows
    if ($plan -is [string]) { return @{ Why = $plan } }
    $name = [string]$plan.Sheet.Name
    $where = "시트 「$name」 $($plan.At) 행부터 $($plan.N) 행(본보기 $($plan.Like) 행)"
    if (Test-RowsIn $plan $Rows) {
        return @{ Why = "이미 들었다 — $where 자리에 같은 값의 행이 있다. 아무것도 안 고쳤다(같은 행을 한 벌 더 넣으려면 그 행 뒤를 after 로 준다)"
                  Already = @{ op = 'rows'; where = $where } }
    }
    # 새 행은 위 행(after)과 아래 행을 원본으로 품은 피벗의 범위에 들 수 있다 — 두 행을 읽는 피벗의 원본을 모르면 손대기 전에 거절한다
    $why = Get-PivotRefusal $Document $name @(@{ Top = $plan.At - 1; Bottom = $plan.At })
    if ($why) { return @{ Why = $why } }
    $clean = Test-Clean $Document
    $sheet = $plan.Sheet
    try { Add-SheetRows $plan }
    catch { return @{ Why = "엑셀이 시트 「$name」 $($plan.At) 행에 행을 못 넣었다(표 · 피벗 · 배열 수식이 그 자리를 가로지르면 앱이 막는다): $($_.Exception.Message)" } }
    $Progress.window = $WINDOW_TOUCHED
    $Progress.reached = "$where 을 넣고 본보기를 입히는 중"
    try {
        $like = if ($plan.Like -ge $plan.At) { $plan.Like + $plan.N } else { $plan.Like }
        for ($i = 0; $i -lt $plan.N; $i++) { Copy-LikeRow $sheet $like ($plan.At + $i) $plan.LastCol }
        # 차례가 뜻이다 — 시험 값으로 재고, 진짜 값을 쓴 뒤에야 조건 · 최댓값 류의 셈이 바뀐다
        $probe = Get-ProbedValues $Document $plan
        Write-RowValues $plan $Rows.Lines
        $counters = @(Get-RowsCounters $Document $plan $probe)
    } catch {
        $cause = $_.Exception.Message
        if (Remove-AddedRows $plan) { $Progress.window = $WINDOW_RESTORED; throw "$cause — 넣은 행을 걷어 옛 판으로 되돌렸다" }
        throw "$cause — 넣은 행을 못 걷었다. 창의 시트에 반쯤 쓴 행이 든 채다"
    }
    if ($Rows.Counting -eq $ROWS_COUNT_OUT -and $counters.Count) {
        if (-not (Remove-AddedRows $plan)) { throw "새 행을 셈하는 자리가 있다($(Get-CountersWord $counters)) — 넣은 행을 못 걷었다. 창의 시트에 행이 든 채다" }
        if ($clean) { $Document.Saved = $true }   # 걷은 판은 넣기 전과 같다 — 사람에게 저장할 고침이 있다고 묻지 않게
        return @{ Why = "새 행을 셈하는 자리가 있어 넣은 행을 걷었다 — $(Get-CountersWord $counters). 예시 행이 실적 · 목표로 셈해진다. " +
                        '합계 범위 밖(범위 끝 행의 바로 밑 · 합계 줄 아래)을 after 로 주거나, 셈해도 되면 count 를 in 으로 다시 부른다. 아무것도 안 고쳤다' }
    }
    return @{ Where = "$where — $(Get-CountersWord $counters)"; Counted = $counters }
}
