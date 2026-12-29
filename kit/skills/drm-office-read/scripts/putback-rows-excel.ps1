<#
    엑셀에 본보기 행을 본뜬 행을 넣고 값을 쓴다(`rows`) — 넣은 행을 합계 · 피벗이 셈하나를 재어, 셈하지 말라고 했는데 셈하면 넣은 행을 걷고 멈추고, 셈해도 된다고 했으면 그 자리를 결과에 댄다. 함수와 값만 든다. 앞에 실릴 조각:
    putback-ops.ps1 · putback-base.ps1 · office-session.ps1 · excel-extent.ps1 · putback-excel.ps1.

    ops — {"rows": {"sheet": 시트 이름, "like": 본보기 행, "after": 그 행 뒤에 넣는다, "values": [{열 글자: 값…}…], "count": "out" | "in"} | null}
      - ``after`` 행 뒤에 values 의 행 수만큼 행을 넣고, 넣은 행마다 ``like`` 행을 통째로 본뜬 뒤(서식 · 높이 ·
        병합 · 입력 규칙 · 수식 — 수식은 새 자리를 가리키게 옮는다) 글 칸을 비우고 values 를 쓴다. 값은 글 · 수 · 참거짓 · null(비움)이고, 글은
        글로 들며(앱이 수 · 날짜로 바꾸지 않는다) ``=`` 로 시작하면 영어 함수 이름 · A1 꼴의 수식이다. 앱이 수로 읽는 글(「1,500」)은 칸 쓰기(cells)처럼
        거절한다 — 수는 따옴표 없는 수로, 글로 둘 코드는 머리에 「'」 를 붙여 준다(본보기 행의 표시 형식이 텍스트인 열은 그대로 글이라 안 붙여도 받는다).
        안 준 열은 비고 본보기의 수식은 남는다 — null 을 주면 그 수식도 비운다.
        넣은 뒤 새 행을 셈하는 자리(수식 칸 · 피벗 원본)를 잰다 — 새 행에 시험 값을 넣었을 때, 진짜 값을 썼을 때, (시험 값에 아무 칸도 안
        바뀐 판이면) 진짜 값에서 비었거나 0 인 칸만 시험 값으로 채웠을 때 값이 바뀐 수식 칸을 센다(다른 시트 · 이름 · 열 통째 참조 · 조건
        셈이 다 걸린다). ``count`` 가 out(기본 — 예시 행이 실적 · 목표로 셈해지지 않는다)인데 셈하는 자리가 있으면 넣은 행을 걷고 그 자리를
        대며 거절한다. in 이면 셈하는 자리를 결과에 싣고, 하나도 없으면 넣은 행을 걷고 거절한다(합계에 들라고 준 행을 아무도 안 셈한다)
      - 쓴 수식이 오류 값을 내거나, 쓴 값이 그 칸의 입력 규칙에 안 맞거나, 행을 넣기 전에 멀쩡하던 다른 수식 칸이 오류 값이 되면(본뜬 수식이 안 준
        칸을 읽어 #DIV/0! 을 내고 합계가 그것을 더한 판) 넣은 행을 걷고 거절한다
      - 다시 부름 — 넣을 자리 바로 밑에 같은 값의 행들이 이미 있으면 「이미 들었다」로 거절한다
      - 못 고칠 까닭: 시트 이름 · 행 번호 · 값의 꼴 · count(문서 없이), 시트가 없거나 보호됐거나 자동 필터가 행을
        숨겼다 · 본보기 행이 비었거나 여러 행 병합에 든다 · 넣을 자리가 병합을 가로지르거나 값의 열이 병합의 첫 열이 아니다 · 수식을 줄 열이 본보기 행에서
        텍스트 칸이다 · 앱이 수로 읽는 글(문서 안)
#>

# 행 더하기(rows) — 새 행을 셈하는 자리를 재는 시험 값. SUM · COUNT · COUNTA 가 다 바뀌는 수다
$ROWS_PROBE = 1
# count 가 in 인데 새 행을 셈하는 자리가 없다. 잰 것은 「값이 안 바뀌었다」 뿐이라 범위 밖이라고 잘라 말하지 않는다 — 최댓값 류는 범위 안이어도 안 바뀐다
$ROWS_NOT_COUNTED = 'count 를 in 으로 줬는데 새 행을 셈하는 자리가 없다 — 새 행에 시험 값을 넣어도 값이 바뀌는 수식 칸이 없다. 대개 합계 범위 밖이다: ' +
                    '합계에 들 행이면 범위 안(마지막 자료 행의 앞 행)을 after 로 준다. 자료 행이 하나뿐인 표는 범위 안 자리가 없다 — count 를 빼고 그 행을 after 로 ' +
                    '줘 넣은 뒤 cells 로 합계 수식의 범위를 새 행까지 넓힌다. 셈하는 합계가 없는 표거나 최댓값 류만 읽는 표면 count 를 빼고 다시 부른다'
$ROWS_CLEAR_FORMULA = '. 비워 둘 칸이면 그것을 읽는 본뜬 수식의 열에 null 을 줘 수식도 비운다'   # 새 오류(Get-GrownProblems) 뒤에 붙는 rows 만의 길
$ROWS_UNDO_WORDS = @{ Restored = '넣은 행을 걷어 옛 판으로 되돌렸다'; Stuck = '넣은 행을 못 걷었다. 창의 시트에 반쯤 쓴 행이 든 채다' }

# ── ops — 읽기 · 문서 없이 가리기 ──────────────────────────────────────────────────────────

function Read-RowsSpec($Raw) {
    <# ops JSON 의 rows → @{ Rows(@{ Sheet; Like; After; Lines(행마다 열 글자(대문자) → 값의 차례 있는 사전 — 사전이 아닌 행은 $false);
       Counting } — 칸이 없으면 $null) }. 꼴은 Get-RowsRefusal 이 가린다 #>
    $Rows = $Raw.rows
    if ($null -eq $Rows) { return @{ Rows = $null } }
    $values = ConvertTo-OpsLines $Rows.values -Upper
    $count = $Rows.PSObject.Properties['count'].Value   # PowerShell 7 은 열쇠가 없는 개체의 .count 에도 1 을 낸다
    if ($null -eq $count) { $count = $ROWS_COUNT_OUT }
    return @{ Rows = @{ Sheet = [string]$Rows.sheet; Like = $Rows.like; After = $Rows.after; Lines = $values; Counting = [string]$count } }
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
    <# 행 더하기의 자리 — @{ Sheet; At(넣을 첫 행); N(넣을 행 수); Like(본보기 행); LastCol(자료 끝 열); Columns(열 글자 → 열 번호);
       Lines(행마다 열 글자 → 쓸 값 @{ Value; Literal } — ConvertTo-CellInput) }, 못 할 까닭이 있으면 그 글자.
       시트(있나 · 보호 · 필터로 숨은 행) · 본보기 행(자료 안 · 비었나 · 여러 행 병합) · 넣을 자리(자료 안 · 병합을 가로지르나) · 값의 열(앱이 아는 열인가 · 병합의 첫 열인가 · 수식을 줄 열이 텍스트 칸인가) ·
       앱이 수로 읽는 글(본보기 칸이 텍스트 칸인 열은 뺀다 — 그 열은 글로 드는 것이 꾸밈이다)을 본다. 문서를 안 건드린다 #>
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
    $textColumns = @{}
    foreach ($col in @($Rows.Lines | ForEach-Object { $_.Keys }) | Select-Object -Unique) {
        $n = Get-ColumnNumber $sheet $col
        if ($n -is [string]) { return $n }
        $cell = $sheet.Cells.Item($like, $n)
        if (Test-MergeTail $cell $n) {
            return "$col 열은 본보기 행의 병합($($cell.MergeArea.Address($false, $false))) 안이다 — 병합의 첫 열에 값을 준다"
        }
        # 새 행은 본보기 행의 표시 형식을 입는다
        if (@($Rows.Lines | Where-Object { $_[$col] -is [string] -and $_[$col].StartsWith('=') }).Count) {
            $why = Get-TextFormatRefusal $cell '본보기 행의 '
            if ($why) { return $why }
        }
        $columns[$col] = $n
        $textColumns[$col] = $cell.NumberFormat -eq $XL_TEXT_FORMAT
    }
    $lines = New-Object System.Collections.ArrayList
    foreach ($line in $Rows.Lines) {
        $cells = [ordered]@{}
        foreach ($col in $line.Keys) {
            $cells[$col] = ConvertTo-CellInput $line[$col]
            if ($textColumns[$col]) { continue }
            $why = Get-NumberTextRefusal $sheet $cells[$col] "$col 열에"
            if ($why) { return $why }
        }
        [void]$lines.Add($cells)
    }
    return @{ Sheet = $sheet; At = $at; N = $Rows.Lines.Count; Like = $like; LastCol = $last.Col; Columns = $columns; Lines = $lines }
}

function Get-RowSpots($Plan) {
    <# 넣을 자리(``Plan.At`` 부터)의 행마다 값을 줄 칸 — @{ Address; Cell; Value; Literal } 들(Write-CellValues · Get-CellsProblems 가 받는 꼴) #>
    for ($i = 0; $i -lt $Plan.N; $i++) {
        $cells = $Plan.Lines[$i]
        foreach ($col in $cells.Keys) {
            $cell = $Plan.Sheet.Cells.Item($Plan.At + $i, $Plan.Columns[$col])
            @{ Address = [string]$cell.Address($false, $false); Cell = $cell; Value = $cells[$col].Value; Literal = $cells[$col].Literal }
        }
    }
}

function Test-RowsIn($Plan) {
    <# 넣을 자리(``Plan.At`` 부터)의 행들이 values 를 다 들었나 — 앞 부름(시간 초과로 끊긴 판 따위)이 이미 넣은 자리다. 처음 다른 칸에서 멈춘다
       — 거의 모든 부름은 첫 칸에서 갈린다. 문서를 안 건드린다 #>
    for ($i = 0; $i -lt $Plan.N; $i++) {
        $cells = $Plan.Lines[$i]
        foreach ($col in $cells.Keys) {
            $cell = $Plan.Sheet.Cells.Item($Plan.At + $i, $Plan.Columns[$col])
            if (-not (Test-CellHolds $cell $cells[$col].Value $cells[$col].Literal)) { return $false }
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

function Get-FilledValues($Document, $Plan) {
    <# 진짜 값을 쓴 새 행(``Plan``)에서 비었거나 0 인 칸만 시험 값으로 채웠을 때의 수식 칸 값(Get-FormulaValues) — 조건 셈(SUMIF)은 조건 칸이 진짜
       값이고 더할 칸이 0 이 아니어야 바뀐다. 시험 값은 걷고 낸다 — 칸은 다시 진짜 값이다. 그런 칸이 없으면 빈 사전이다 #>
    $first = $Plan.At
    $last = $first + $Plan.N - 1
    $spare = @(for ($r = $first; $r -le $last; $r++) {
        foreach ($cell in @(Get-InputCells $Plan.Sheet $r $Plan.LastCol)) {
            $now = $cell.Value2
            if ($null -eq $now -or ($now -is [double] -and $now -eq 0)) { @{ Cell = $cell; Zero = $null -ne $now } }
        }
    })
    if (-not $spare.Count) { return @{} }
    try {
        foreach ($s in $spare) { $s.Cell.Value2 = [double]$ROWS_PROBE }
        return (Get-FormulaValues $Document ([string]$Plan.Sheet.Name) $first $last)
    } finally { foreach ($s in $spare) { if ($s.Zero) { $s.Cell.Value2 = [double]0 } else { Clear-CellContent $s.Cell } } }
}

function Get-RowsCounters($Document, $Plan, $Probe, $After, $Filled) {
    <# 넣은 행(``Plan`` — Get-RowsPlan, 진짜 값이 이미 들었다)을 셈하는 자리 — 수식 칸 주소(「시트!A1」)와 피벗 글들. 시험 값으로 뜬 값
       (``Probe`` — Get-ProbedValues)과 진짜 값을 쓴 뒤의 값(``After`` — Get-FormulaValues. 조건 · 최댓값 류 — SUMIF · MAX)과 빈 칸 · 0 만
       시험 값으로 채운 값(``Filled`` — Get-FilledValues. 안 잰 판은 빈 사전)에서 바뀐 수식 칸을 센다. 다른 시트 · 이름 · 열
       통째 참조가 다 걸린다. 휘발 칸은 뺀다.
       ``After`` 에 시험 값의 사진들을 겹쳐 쓴다 #>
    $first = $Plan.At
    $last = $first + $Plan.N - 1
    $name = [string]$Plan.Sheet.Name
    # 시험 값에 바뀐 칸을 진짜 값의 사진에 겹친다 — 셋 가운데 하나에만 걸려도 센다
    foreach ($shot in $Probe.Probed, $Filled) {
        foreach ($key in $shot.Keys) { if ($shot[$key] -cne $Probe.Base[$key]) { $After[$key] = $shot[$key] } }
    }
    return @(Get-CellWords $Document @(Get-ChangedFormulas $Probe.Before $Probe.Base $After)) + @(Get-PivotsOver $Document $name @(@{ Top = $first; Bottom = $last }))
}

function Add-LikeRows($Document, $Rows, $Progress) {
    <# 행 더하기(``Rows`` — Read-RowsSpec 의 Rows) — @{ Where; Counted(셈하는 자리 글들) } 를 내고, 못 할 까닭이 있으면 @{ Why } (이미 들었으면
       Already 도). 까닭을 다 가린 뒤에야 행을 넣고, 쓴 칸 · 다른 수식 칸에 탈이 나거나 셈하는 자리가 count 와 어긋나거나 멈추면
       넣은 행을 걷는다(Invoke-MeasuredEdit). 저장은 안 한다 #>
    $plan = Get-RowsPlan $Document $Rows
    if ($plan -is [string]) { return @{ Why = $plan } }
    $name = [string]$plan.Sheet.Name
    $where = "시트 「$name」 $($plan.At) 행부터 $($plan.N) 행(본보기 $($plan.Like) 행)"
    if (Test-RowsIn $plan) { return (New-AlreadyAnswer @{ op = 'rows'; where = $where } "$where 자리에 같은 값의 행이 있다" -Advice $ROWS_ALREADY_ADVICE) }
    # 새 행은 위 행(after)과 아래 행을 원본으로 품은 피벗의 범위에 들 수 있다 — 두 행을 읽는 피벗의 원본을 모르면 손대기 전에 거절한다
    $why = Get-PivotRefusal $Document $name @(@{ Top = $plan.At - 1; Bottom = $plan.At })
    if ($why) { return @{ Why = $why } }
    $clean = Test-Clean $Document
    $sheet = $plan.Sheet
    # 셈시키면 앱이 문서를 고친 판으로 칠 수 있어, 사진을 못 뜨거나 행을 못 넣고 돌아서면 저장된 판 표시를 되돌린다
    try { $old = Get-FormulaValues $Document } catch { if ($clean) { $Document.Saved = $true }; throw }
    $why = Add-SheetRows $plan
    if ($why) { if ($clean) { $Document.Saved = $true }; return @{ Why = $why } }
    $Progress.reached = "$where 을 넣고 본보기를 입히는 중"
    $done = Invoke-MeasuredEdit $Document $clean $Progress {
        $like = if ($plan.Like -ge $plan.At) { $plan.Like + $plan.N } else { $plan.Like }
        for ($i = 0; $i -lt $plan.N; $i++) { Copy-LikeRow $sheet $like ($plan.At + $i) $plan.LastCol }
        # 차례가 뜻이다 — 시험 값으로 재고, 진짜 값을 쓴 뒤에야 조건 · 최댓값 류의 셈이 바뀐다. 진짜 값의 사진이 끝이다 — 셈을 손으로 돌리는 문서는
        # 마지막에 셈한 값이 저장되므로, 시험 값으로 셈한 판이 끝이면 틀린 합계가 남는다
        $probe = Get-ProbedValues $Document $plan
        $spots = @(Get-RowSpots $plan)
        $problems = @(Write-CellValues $spots)
        if ($problems.Count) { return @{ Why = $problems -join ' · ' } }
        # 시험 값에 이미 움직인 칸이 있으면 셈하는 자리가 있나는 갈렸다 — 큰 통합 문서에서 비싼 사진을 더 안 뜬다
        $moved = @(Get-ChangedFormulas $probe.Before $probe.Base $probe.Probed).Count
        $filled = if ($moved) { @{} } else { Get-FilledValues $Document $plan }
        $after = Get-FormulaValues $Document $name $plan.At ($plan.At + $plan.N - 1)
        $problems = @(Get-CellsProblems $spots) + @(Get-GrownProblems $Document $old $after $plan | ForEach-Object { "$_$ROWS_CLEAR_FORMULA" })
        if ($problems.Count) { return @{ Why = $problems -join ' · ' } }
        $counters = @(Get-RowsCounters $Document $plan $probe $after $filled)
        if ($Rows.Counting -eq $ROWS_COUNT_IN -and -not $counters.Count) { return @{ Why = $ROWS_NOT_COUNTED } }
        if ($Rows.Counting -ne $ROWS_COUNT_OUT -or -not $counters.Count) { return @{ Counted = $counters } }
        return @{ Why = "새 행을 셈하는 자리가 있다($(Get-CountersWord $counters)) — 예시 행이 실적 · 목표로 셈해진다. 합계 범위 밖(범위 끝 행의 바로 밑 · " +
                        '합계 줄 아래)을 after 로 주거나, 셈해도 되면 count 를 in 으로 다시 부른다' }
    } { Remove-AddedRows $plan } $ROWS_UNDO_WORDS
    if ($done.Why) { return $done }
    return @{ Where = "$where — $(Get-CountersWord $done.Counted)"; Counted = $done.Counted }
}
