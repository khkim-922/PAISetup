<#
    워드 표에 본보기 행을 본뜬 행을 넣고 값을 쓴다(`rows`) — 합계 필드가 새 행을 셈하게 되나를 먼저 재어, 셈하지 말라고 했는데 셈하면 넣지 않고 멈추고, 셈해도 된다고 했으면 그 합계를 새로 고친다. 함수와 값만 든다. 앞에 실릴 조각:
    putback-ops.ps1 · putback-base.ps1 · putback-word.ps1 · word-tables.ps1.

    ops — {"rows": {"table": 표 목록 번호, "like": 본보기 행, "after": 그 행 뒤에 넣는다, "values": [{열: 값…}…], "count": "out" | "in"} | null}
      - 표 번호는 통째로 읽은 글의 「## 표 목록」 번호, 행은 머리 행부터 1, 열은 읽은 표 격자의 열(1 부터)이다. ``after`` 행
        뒤에 values 의 행 수만큼 ``like`` 행을 통째로 본뜬 행(꼴 · 높이 · 칸 음영 · 필드)을 넣고, 칸마다 값을 쓴다 — 값은 그 칸 첫 글자의 꼴을
        입고, 안 준 칸은 비고, 필드 든 칸은 필드를 두고 그 행 안에서 새로 고친다. 값은 글 · 수(문화에 안 매인 꼴) · null(비움)이다
      - 넣은 뒤 새 행을 셈하는 자리를 잰다 — 새 행 밖의 셈 필드(= SUM(ABOVE) 따위)를 새 행이 빈 판 · 시험 값 판 · 진짜 값 판에서 새로 고쳐
        결과가 바뀌는 필드를 센다(그 잼은 실행 취소로 흔적 없이 걷는다). 워드의 셈 필드는 행을 넣어도 안 바뀌다가 다음 갱신(F9 · 인쇄)에
        말없이 새 행을 셈한다. ``count`` 가 out(기본 — 예시 행이 합계에 셈해지지 않는다)인데 셈하는 자리가 있으면 아무것도 안 넣고 그 자리를
        대며 거절한다. in 이면 넣고 그 셈 필드를 새로 고쳐 결과에 싣는다 — in 인데 셈하는 자리가 없으면
        (범위 밖 · 합계가 셈 필드가 아니라 친 글이다) 아무것도 안 넣고 거절한다
      - 다시 부름 — 넣을 자리 바로 밑의 행들이 이미 그 값을 들었으면 「이미 들었다」로 거절한다
      - 못 고칠 까닭: 번호 · 값의 꼴 · count(문서 없이), 변경 내용 추적 · 사용자 지정 실행 취소 기록 중 · 표가
        없다 · 행 밖 · 본보기 행이 비었다 · 머리 반복 행이다 · 세로로 합친 칸에 닿는다 · 칸 안에 표 · 내용 컨트롤 · 그림이 들었다 · 넣을 자리가
        세로로 합친 칸을 자른다 · 값의 열이 그 행에 없거나 합친 칸의 덮인 자리 · 필드 든 칸이다 · 표에 남은 수정(문서 안)

    applied 의 줄: {"op":"rows","where":"표 N(앞 글 「…」) A+1 행부터 K 행(본보기 L 행 「…」) — 셈하는 자리 …","counted":[셈 필드…]}.
#>

$WORD_ROWS_PROBE = '1'               # 새 행을 셈하는 자리를 재는 시험 값 — SUM · COUNT · AVERAGE 가 다 바뀌는 수
$WORD_FILL_EMPTY, $WORD_FILL_PROBE, $WORD_FILL_REAL = 'empty', 'probe', 'real'   # 넣은 행의 칸을 무엇으로 채우나(Set-WordRowValues)
$WORD_ROWS_COLUMN = '^[1-9][0-9]{0,2}$'   # values 의 열쇠 — 표 격자의 열(1 부터)
$WORD_ROW_TEXT_SHOWN = 40            # 자리 글에 되울리는 본보기 행 글의 글자 수

# ── ops — 읽기 · 문서 없이 가리기 ──────────────────────────────────────────────────────────

function Read-WordRowsSpec($Raw) {
    <# ops JSON 의 rows → @{ WordRows(@{ Table; Like; After; Lines(행마다 열(글자) → 값의 차례 있는 사전 — 개체가 아닌 행은 $false); Counting;
       Sheet } — 칸이 없으면 $null) }. 꼴은 Get-WordRowsRefusal 이 가린다 #>
    $Rows = $Raw.rows
    if ($null -eq $Rows) { return @{ WordRows = $null } }
    $values = ConvertTo-OpsLines $Rows.values
    $count = $Rows.PSObject.Properties['count'].Value   # PowerShell 7 은 열쇠가 없는 개체의 .count 에도 1 을 낸다
    if ($null -eq $count) { $count = $ROWS_COUNT_OUT }
    return @{ WordRows = @{ Table = $Rows.table; Like = $Rows.like; After = $Rows.after; Lines = $values; Counting = [string]$count; Sheet = $Rows.sheet } }
}

function Get-WordRowsRefusal($Ops, [string]$Kind) {
    <# 행 더하기(``Ops.WordRows``)를 문서 없이 가린 못 할 까닭(글자) — 없으면 $null. 표 · 행 번호 · 값의 열쇠와 꼴 · count 를 본다 #>
    $Rows = $Ops.WordRows
    if ($null -ne $Rows.Sheet) { return '워드 표는 sheet 가 아니라 table(읽은 글의 표 목록 번호)로 고른다' }
    foreach ($key in 'Table', 'Like', 'After') {
        $n = $Rows[$key]
        if (-not (Test-OpsNumber $n 1)) { return "rows 의 $($key.ToLowerInvariant()) 는 1 부터의 수다(table 은 표 목록 번호 · like · after 는 머리 행부터 센 행)" }
    }
    $why = Get-RowsValuesRefusal $Rows.Lines '열 번호' $WORD_ROWS_COLUMN '워드 표의 열 번호(1 · 2 · 3)가 아니다' '열'
    if ($why) { return $why }
    return (Get-RowsCountRefusal $Rows.Counting)
}

# ── 자리 — 표 · 본보기 행 · 넣을 자리 · 값의 칸 ───────────────────────────────────────────────

function Get-WordRowsPlan($Document, $Rows) {
    <# 행 더하기의 자리 — @{ Picked(Resolve-WordTable); Table; Count(넣기 전 행 수); At(넣을 첫 행); N; Like; Last(본보기 행의 칸 수); Columns(열 → 그 행의 칸 차례);
       Fields(필드 든 칸 차례들); Append(표 끝에 붙이나); Where }, 못 할 까닭이 있으면 그 글자. 문서를 안 건드린다 #>
    $picked = Resolve-WordTable $Document ([int]$Rows.Table)
    if ($picked -is [string]) { return $picked }
    $head = Format-WordTableWhere $picked
    $table = $picked.Table
    $why = Get-WordTableRevisionRefusal $table $head
    if ($why) { return $why }
    $shape = Get-WordTableShape $table
    $count = $shape.Rows.Count
    if ($count -ne [int]$table.Rows.Count) { return "$head 의 짜임을 못 읽었다(행 수가 갈린다 — 짜임 $count · 워드 $($table.Rows.Count)) — 사람이 창에서 고친다" }
    $like, $after = [int]$Rows.Like, [int]$Rows.After
    if ($like -gt $count) { return "본보기 행 $like 이 $head 의 행 수($count) 밖이다" }
    if ($after -gt $count) { return "after $after 이 $head 의 행 수($count) 밖이다 — 끝에 붙이려면 $count 를 준다" }
    $cells = $shape.Rows[$like - 1].Cells
    $echo = @($cells | ForEach-Object { $_.Text }) -join ' | '
    if ($echo.Length -gt $WORD_ROW_TEXT_SHOWN) { $echo = $echo.Substring(0, $WORD_ROW_TEXT_SHOWN).TrimEnd() + '…' }
    $lead = "$head 의 본보기 행 $like(「$echo」)"
    if ($shape.Rows[$like - 1].Header) { return "$lead 은 쪽마다 되풀이하는 머리 행이다 — 입력 행을 본보기로 준다" }
    if (@($cells | Where-Object { $_.VMerge }).Count) { return "$lead 이 세로로 합친 칸에 닿는다 — 한 행짜리 입력 행을 본보기로 준다" }
    $busy = @($cells | ForEach-Object { $_.Busy } | Where-Object { $_ -ne '필드' } | Select-Object -Unique)
    if ($busy.Count) { return "$lead 에 칸 글 말고도 든 것이 있다($($busy -join ' · ')) — 본뜨면 함께 늘어 값을 못 쓴다. 사람이 창에서 고친다" }
    if (-not @($cells | Where-Object { $_.Text -or $_.Busy.Count }).Count) { return "$lead 이 비었다 — 값이 든 입력 행을 본보기로 준다" }
    if ($after -lt $count -and @($shape.Rows[$after].Cells | Where-Object { $_.VMerge -eq 'continue' }).Count) {
        return "$head 의 $after 행과 $($after + 1) 행이 세로로 합친 칸으로 이어져 그 사이에 넣으면 합친 칸이 잘린다 — 합친 칸 밖의 자리를 준다"
    }
    $columns = [ordered]@{}
    foreach ($col in @($Rows.Lines | ForEach-Object { $_.Keys }) | Select-Object -Unique) {
        $hit = Find-WordShapeCell $shape $like ([int]$col)
        if ($null -eq $hit) { return "$col 열이 $lead 에 없다 — 그 행은 $($cells[$cells.Count - 1].Col + $cells[$cells.Count - 1].Span - 1) 열까지다" }
        if ($hit.Covered) { return "$col 열은 $lead 의 합친 칸 안이다 — 합친 칸의 첫 열 $($hit.Cell.Col) 에 값을 준다" }
        if ($hit.Cell.Busy -contains '필드') { return "$col 열은 $lead 에서 필드가 든 칸이다 — 필드 칸은 새 행에서 새로 고쳐지고 값을 못 쓴다" }
        $columns[[string]$col] = $hit.Index
    }
    $fields = @(for ($k = 0; $k -lt $cells.Count; $k++) { if ($cells[$k].Busy -contains '필드') { $k + 1 } })
    $n = $Rows.Lines.Count
    return @{ Picked = $picked; Table = $table; Count = $count; At = $after + 1; N = $n; Like = $like; Last = $cells.Count; Columns = $columns; Fields = $fields
              Append = ($after -eq $count); Where = "$head $($after + 1) 행부터 $n 행(본보기 $like 행 「$echo」)" }
}

function Test-WordRowsIn($Plan, $Lines) {
    <# 넣을 자리(``Plan.At`` 부터)의 행들이 values 를 다 들었나 — 앞 부름(시간 초과로 끊긴 판 따위)이 이미 넣은 자리다. 문서를 안 건드린다 #>
    $rows = [int]$Plan.Table.Rows.Count
    for ($i = 0; $i -lt $Plan.N; $i++) {
        $r = $Plan.At + $i
        if ($r -gt $rows) { return $false }
        foreach ($col in $Lines[$i].Keys) {
            $cell = $null
            try { $cell = $Plan.Table.Cell($r, $Plan.Columns[[string]$col]) } catch { return $false }
            if ((Get-WordCellText $cell) -cne (ConvertTo-WordCellText $Lines[$i][$col])) { return $false }
        }
    }
    return $true
}

# ── 걸음 — 행 넣기 · 값 쓰기 · 셈 필드 ──────────────────────────────────────────────────────

function Add-WordLikeRows($Document, $Plan) {
    <# 본보기 행을 넣을 자리(``Plan.At`` 앞 · 표 끝)에 ``Plan.N`` 번 본뜬다 — 행 범위의 FormattedText 를 그 자리에 놓아 꼴 · 높이 · 음영 · 필드가
       따라온다(클립보드를 안 쓴다). 본보기가 넣는 자리 밑이면 넣을 때마다 한 행씩 밀린다. 넣은 행은 At ~ At+N-1 이다. 표는 번호로 다시
       집어 ``Plan.Table`` 에 둔다 — 실행 취소가 되돌린 표는 앞서 쥔 개체로 행을 못 센다 #>
    $table = $Document.Tables.Item($Plan.Picked.Number)
    $Plan.Table = $table
    for ($i = 0; $i -lt $Plan.N; $i++) {
        $like = if ($Plan.Like -ge $Plan.At) { $Plan.Like + $i } else { $Plan.Like }
        $source = Get-WordRowRange $Document $table $like $Plan.Last
        $at = if ($Plan.Append) { [int]$table.Range.End } else { [int]$table.Cell($Plan.At, 1).Range.Start }
        $Document.Range($at, $at).FormattedText = $source.FormattedText
    }
    if ([int]$table.Rows.Count -ne $Plan.Count + $Plan.N) { throw "본뜬 행이 표에 안 섰다(행 $($table.Rows.Count) · 바란 수 $($Plan.Count + $Plan.N))" }
}

function Set-WordRowValues($Document, $Plan, $Lines, [string]$Fill) {
    <# 넣은 행마다 칸을 채운다 — 필드 없는 칸은 ``Fill`` 이 empty 면 다 비우고, probe 면 다 시험 값, real 이면 values 의 값(안 준 칸은 빈다).
       필드 든 칸은 그 행 안에서 새로 고친다 #>
    $byIndex = @{}
    foreach ($col in $Plan.Columns.Keys) { $byIndex[$Plan.Columns[$col]] = $col }
    for ($i = 0; $i -lt $Plan.N; $i++) {
        $r = $Plan.At + $i
        for ($k = 1; $k -le $Plan.Last; $k++) {
            if ($Plan.Fields -contains $k) { continue }
            $text = switch ($Fill) {
                $WORD_FILL_PROBE { $WORD_ROWS_PROBE }
                $WORD_FILL_REAL { if ($byIndex.ContainsKey($k)) { ConvertTo-WordCellText $Lines[$i][$byIndex[$k]] } else { '' } }
                default { '' }
            }
            $cell = $Plan.Table.Cell($r, $k)
            if ((Get-WordCellText $cell) -cne $text) { Set-WordCellText $cell $text }
        }
        foreach ($f in @(Get-WordFormulaFields (Get-WordRowRange $Document $Plan.Table $r $Plan.Last))) { [void]$f.Field.Update() }
    }
}

function Get-WordOutsideFields($Document, $Plan, [bool]$Inserted) {
    <# 새 행 밖의 셈 필드들(Get-WordFormulaFields — 문서 차례). ``Inserted`` 면 넣은 행(At ~ At+N-1) 안의 필드를 뺀다 #>
    $all = @(Get-WordFormulaFields $Document.Content)
    if (-not $Inserted) { return $all }
    $from = [int]$Plan.Table.Cell($Plan.At, 1).Range.Start
    $to = [int](Get-WordRowRange $Document $Plan.Table ($Plan.At + $Plan.N - 1) $Plan.Last).End
    return @($all | Where-Object { $_.Start -lt $from -or $_.Start -ge $to })
}

function Update-WordFieldResults($Fields) {
    <# 셈 필드들을 새로 고쳐 결과 글을 차례대로 낸다 #>
    foreach ($f in $Fields) { [void]$f.Field.Update(); Get-WordFieldResult $f.Field }
}

function Measure-WordRowsCounters($Application, $Document, $Plan, $Lines, $Shot, $Progress) {
    <# 새 행을 셈하는 자리 — @{ Indices(새 행 밖 셈 필드 가운데 셈하는 것의 차례들); Words(그 자리 말들) }. 실행 취소 묶음 하나 안에서 행을 넣고
       새 행이 빈 판 · 시험 값 판 · 진짜 값 판마다 새 행 밖의 셈 필드를 새로 고쳐 읽은 뒤, 그 묶음을 되돌린다 — 빈 판과 다른 결과를 낸 필드가
       새 행을 셈한다(SUM · COUNT 는 시험 값에, 조건 · 최댓값 류는 진짜 값에 바뀐다). 되돌린 판이 사진(``Shot``)과 다르면 섞인 판으로 던진다.
       셈 필드가 없으면 아무것도 안 건드린다 #>
    $before = @(Get-WordOutsideFields $Document $Plan $false)
    if (-not $before.Count) { return @{ Indices = @(); Words = @() } }
    $words = @($before | ForEach-Object { "$(Get-WordFieldPlace $Document $_.Field) 「$($_.Code)」" })
    $Progress.window = $WINDOW_TOUCHED
    $Progress.reached = "$($Plan.Where) — 새 행을 셈하는 자리를 재는 중"
    $Application.UndoRecord.StartCustomRecord('행 더하기 — 셈하는 자리 재기')
    $cause, $seen = '', @{}
    try {
        Add-WordLikeRows $Document $Plan
        foreach ($fill in $WORD_FILL_EMPTY, $WORD_FILL_PROBE, $WORD_FILL_REAL) {
            Set-WordRowValues $Document $Plan $Lines $fill
            $seen[$fill] = @(Update-WordFieldResults (Get-WordOutsideFields $Document $Plan $true))
        }
    } catch { $cause = $_.Exception.Message }
    if (-not (Invoke-Undo $Document $Shot.Clean $Progress { Undo-WordRecord $Application $Document $Shot } $true)) { throw "셈하는 자리를 잰 뒤 되돌렸는데 옛 판과 다르다$(if ($cause) { "($cause)" }) — 창의 문서에 잰 흔적이 든 채다" }
    $Progress.window = $WINDOW_UNTOUCHED
    if ($cause) { throw "새 행을 셈하는 자리를 재다 멈췄다: $cause — 잰 흔적은 되돌렸다" }
    $empty, $probe, $real = $seen[$WORD_FILL_EMPTY], $seen[$WORD_FILL_PROBE], $seen[$WORD_FILL_REAL]
    if ($empty.Count -ne $before.Count) { throw "새 행 밖의 셈 필드 수가 넣기 전과 갈린다($($before.Count) → $($empty.Count)) — 잰 흔적은 되돌렸다" }
    $indices = @(for ($i = 0; $i -lt $before.Count; $i++) { if ($probe[$i] -cne $empty[$i] -or $real[$i] -cne $empty[$i]) { $i } })
    return @{ Indices = $indices; Words = @($indices | ForEach-Object { $words[$_] }) }
}

# ── 손 ──────────────────────────────────────────────────────────────────────────────────

function Invoke-WordRows($Application, $Document, $Ops, $Run) {
    <# 바꿀 것 표의 손(계약은 putback-ops.ps1 머리) — 거절을 다 가리고(Get-WordEditRefusal · Get-WordRowsPlan · Test-WordRowsIn) 셈하는 자리를
       잰 뒤(Measure-WordRowsCounters — 흔적 없이), 셈하지 말라는데 셈하는 자리가 있거나 셈하라는데 없으면 아무것도 안 넣고 거절한다. 아니면 한 실행 취소 묶음
       안에서 행을 넣고 값을 쓴다(in 이면 셈 필드를 새로 고친다). 고친 것 한 줄을 ``Run.Applied`` 에, 이미 든 행이면 ``Run.Already`` 에 더한다 #>
    $why = Get-WordEditRefusal $Application $Document
    if ($why) { return $why }
    $rows = $Ops.WordRows
    $plan = Get-WordRowsPlan $Document $rows
    if ($plan -is [string]) { return $plan }
    if (Test-WordRowsIn $plan $rows.Lines) {
        $repeat = New-AlreadyAnswer @{ op = 'rows'; where = $plan.Where } "$($plan.Where) 자리에 같은 값의 행이 있다" -Advice $ROWS_ALREADY_ADVICE
        return (Add-HandAnswer $Run 'rows' $repeat)
    }
    $shot = Get-WordSnapshot $Document
    $measured = Measure-WordRowsCounters $Application $Document $plan $rows.Lines $shot $Run.State
    $counted = Get-CountersWord $measured.Words
    if ($rows.Counting -eq $ROWS_COUNT_OUT -and $measured.Indices.Count) {
        return "새 행을 셈하는 자리가 있다 — $counted. 넣으면 다음 필드 갱신(F9 · 인쇄)에 예시 행이 합계에 셈해진다. 합계 범위 밖을 after 로 " +
               '주거나(합계 행 아래 · 다른 표), 셈해도 되면 count 를 in 으로 다시 부른다. 아무것도 안 고쳤다'
    }
    if ($rows.Counting -eq $ROWS_COUNT_IN -and -not $measured.Indices.Count) {
        return 'count 를 in 으로 줬는데 새 행을 셈하는 필드가 없다 — 합계에 들 행이면 합계 행 바로 앞 행까지를 after 로 준다. 합계가 셈 필드가 아니라 친 글이면 ' +
               'count 를 빼고 넣은 뒤 합계 칸을 cell 로 고친다. 아무것도 안 고쳤다'
    }
    $Run.State.window = $WINDOW_TOUCHED
    $Run.State.reached = "$($plan.Where) 을 넣는 중"
    $refreshed = Invoke-WordRecord $Application $Document '행 더하기' $shot $Run.State {
        Add-WordLikeRows $Document $plan
        Set-WordRowValues $Document $plan $rows.Lines $WORD_FILL_REAL
        if ($rows.Counting -eq $ROWS_COUNT_IN -and $measured.Indices.Count) {
            $outside = @(Get-WordOutsideFields $Document $plan $true)
            foreach ($i in $measured.Indices) { [void]$outside[$i].Field.Update(); "$(Get-WordFieldPlace $Document $outside[$i].Field) 「$($outside[$i].Code)」 = $(Get-WordFieldResult $outside[$i].Field)" }
        }
    }
    $counters = @(if (@($refreshed).Count) { $refreshed } else { $measured.Words })
    return (Add-HandAnswer $Run 'rows' @{ Where = "$($plan.Where) — $(Get-CountersWord $counters)" } @{ counted = @($counters) })
}
