<#
    drm-office-read 입히는 손의 행 더하기(rows · 파워포인트) — 장 안 표의 본보기 행을 본떠 그 밑에 행을 넣고 값을 쓴다.
    함수와 값만 든다.
    앞에 실릴 조각: putback-base.ps1 · putback-ppt.ps1.

    ops — {"rows": {"slide": 장 번호, "table": 그 장의 표 번호 | 없음, "like": 본보기 행, "after": 그 행 뒤에 넣는다, "values": [{칸 차례: 값…}…]}}
      - 장 번호는 읽은 글의 「장 N」, 표 번호는 그 장 안 표의 차례(위에서 아래 · 왼쪽에서 오른쪽 — 표가 하나뿐이면 안 줘도 된다)다.
        ``like`` 와 ``after`` 는 같은 행이다(머리 행을 포함해 1 부터) — 파워포인트는 행 꼴을 다른 자리로 옮기는 길이 없어, 본보기 행 바로
        밑에만 넣는다. values 의 행 수만큼 본보기 행의 꼴(채움 · 글꼴 · 맞춤 · 테두리 · 가로 합친 칸)을 입은 행이 들고, 값의 열쇠는 칸
        차례(1 부터), 값은 글 · 수(자리와 상관없는 꼴로 쓴다) · null(빈 칸)이다. 안 준 칸은 빈다. 표 스타일의 줄무늬는 자리로 번갈아 칠해져
        넣은 행 밑 행의 색이 바뀔 수 있다 — 표 스타일의 동작이다
      - 넣은 뒤 표의 진짜 밑(칸 글 높이로 잰다 — 앱이 다시 열 때에야 표를 키운다)이 장 밑을 넘거나 표가 전에 안 닿던 도형을 덮으면 넣은 행을
        걷고 두 수를 대며 거절한다
      - 다시 부름 — ``after`` 밑의 행들이 이미 그 값을 들었으면 「이미 들었다」로 거절한다
      - 못 고칠 까닭: 번호 · 값의 꼴 · like 와 after 가 다르다 · count(덱 표는 셈하지 않는다 — 문서 없이), 장 ·
        표가 없다 · 표가 둘 넘는데 table 이 없다 · 행이 표 밖 · 본보기 행이 비었다 · 세로로 합친 칸에 든다 · 값의 열쇠가 칸 수 밖이거나
        가로 합친 칸 안이다 · 본보기가 표 가운데 행인데 칸 글에 꼴이 다른 조각이 섞였다(문서 안)
#>

$PPT_ROWS_KEY = '^[1-9][0-9]{0,2}$'   # values 의 열쇠 — 본보기 행의 칸 차례
$PPT_LIKE_RUNS_MAX = 1                # 가운데 넣기에서 본보기 칸 글이 가질 수 있는 꼴 조각 수 — 넘으면 다시 쓴 본보기 글이 꼴을 잃는다
# 넣은 행을 걷는 말 넷(Invoke-PptFitEdit)
$PPT_ROWS_UNDO_WORDS = @{ Restored = '넣은 행을 걷어 옛 판으로 되돌렸다'; Stuck = '넣은 행을 못 걷었다. 창의 표에 반쯤 넣은 행이 든 채다'
                          StuckFit = '넣은 행을 못 걷었다. 창의 표에 넣은 행이 든 채다'
                          Refused = '넣은 행을 걷었다. 값을 줄이거나 행을 나눠 다른 장에 넣는다. 아무것도 안 고쳤다' }

# ── ops — 읽기 · 문서 없이 가리기 ──────────────────────────────────────────────────────────

function Read-PptRowsSpec($Raw) {
    <# ops JSON 의 rows → @{ PptRows(@{ Slide; Table; Like; After; Lines(행마다 칸 차례 → 값의 차례 있는 사전 — 사전이 아닌 행은 $false);
       Count(count 열쇠를 줬나) } — 칸이 없으면 $null) }. 꼴은 Get-PptRowsRefusal 이 가린다 #>
    $rows = $Raw.rows
    if ($null -eq $rows) { return @{ PptRows = $null } }
    $values = ConvertTo-OpsLines $rows.values
    $given = $rows.PSObject.Properties.Name
    return @{ PptRows = @{ Slide = $rows.slide; Table = $rows.table; Like = $rows.like; After = $rows.after; Lines = $values
                           Count = $given -contains 'count'; Sheet = $given -contains 'sheet' } }
}

function Get-PptRowsRefusal($Ops, [string]$Kind) {
    <# 행 더하기(``Ops.PptRows`` — Read-PptRowsSpec)를 문서 없이 가린 못 할 까닭(글자) — 없으면 $null. 번호 · like 와 after · 값의 꼴 · count 를 본다 #>
    $rows = $Ops.PptRows
    if ($rows.Sheet) { return '파워포인트의 rows 는 sheet 가 아니라 slide(장 번호)와 table(그 장의 표 번호)을 받는다' }
    foreach ($key in 'Slide', 'Like', 'After') {
        $n = $rows[$key]
        if (-not (Test-OpsNumber $n 1)) { return "rows 의 $($key.ToLowerInvariant()) 는 1 부터의 번호다" }
    }
    if ($null -ne $rows.Table -and -not (Test-OpsNumber $rows.Table 1)) { return 'rows 의 table 은 그 장의 1 부터의 표 번호다' }
    if ($rows.Like -ne $rows.After) {
        return "rows 의 like 와 after 는 같은 행이다 — 파워포인트는 행 꼴을 다른 자리로 옮기는 길이 없어 본보기 행 바로 밑에만 넣는다(like $($rows.Like) · after $($rows.After))"
    }
    if ($rows.Count) { return 'rows 의 count 는 엑셀 · 워드만 받는다 — 덱의 표는 셈하지 않는다. count 를 빼고 준다' }
    return (Get-RowsValuesRefusal $rows.Lines '칸 차례' $PPT_ROWS_KEY '칸 차례(1 · 2 · 3 — 왼쪽부터)다' '칸')
}

# ── 손 ──────────────────────────────────────────────────────────────────────────────────

function Invoke-PptRows($Application, $Document, $Ops, $Run) {
    <# 바꿀 것 표의 손(계약은 putback-ops.ps1 머리) — 자리를 가리고(Get-PptRowsPlan) 이미 들었나를 본 뒤(Test-PptRowsIn) 행을 넣고 표가 장에 드나 잰다
       (Invoke-PptFitEdit). 고친 것 한 줄을 ``Run.Applied`` 에, 이미 든 행이면 ``Run.Already`` 에 더한다 #>
    $rows = $Ops.PptRows
    $plan = Get-PptRowsPlan $Document $rows
    if ($plan -is [string]) { return $plan }
    $where = $plan.Where
    if (Test-PptRowsIn $plan $rows) {
        [void]$Run.Already.Add(@{ op = 'rows'; where = $where })
        return "이미 들었다 — $where 자리에 같은 값의 행이 있다. 아무것도 안 고쳤다(같은 행을 한 벌 더 넣으려면 그 행을 like · after 로 준다)"
    }
    $edited = @{ Pick = $plan.Pick; Before = (Get-PptTableBottom $plan.Pick.Shape); Prefix = '' }
    $Run.State.reached = "$where 을 넣는 중"
    $why = Invoke-PptFitEdit $Document @($edited) $Run.State { Add-PlanRows $plan; Write-PlanValues $plan $rows.Lines } { Undo-PlanRows $plan } $PPT_ROWS_UNDO_WORDS
    if ($why) { return $why }
    $height = [double]$Document.PageSetup.SlideHeight
    [void]$Run.Applied.Add(@{ op = 'rows'; where = "$where — 표 밑 $($PPT_PT_FORMAT -f $edited.After)pt / 장 높이 $($PPT_PT_FORMAT -f $height)pt" })
    return ''
}

function Get-PptRowsPlan($Document, $Rows) {
    <# 행 더하기의 자리 — @{ Pick(Get-PptTablePick); Like; N; Count(옛 행 수); Owners(본보기 행에서 합친 칸의 첫 칸인 칸 차례들); LikeTexts(칸
       차례의 글 → 본보기 글 — ⚠ 차례 있는 사전은 수 열쇠를 자리 번호로 읽어 열쇠를 글로 둔다); Middle(본보기가 끝 행이 아닌가); Where },
       못 할 까닭이 있으면 그 글자. 장 · 표 · 행 범위 · 본보기 행(비었나 · 세로 합친 칸 · 가운데면 섞인 꼴 조각) · 값의 칸(표 안인가 · 합친 칸의
       첫 칸인가)을 본다. 문서를 안 건드린다 #>
    $pick = Get-PptTablePick $Document $Rows.Slide $Rows.Table
    if ($pick -is [string]) { return $pick }
    $table = $pick.Table
    $count, $cols, $like = [int]$table.Rows.Count, [int]$table.Columns.Count, [int]$Rows.Like
    if ($like -gt $count) { return "본보기 행 $like 이 $($pick.Where)($count 행) 밖이다" }
    $owners = @(1..$cols | Where-Object { -not (Test-PptCovered $table $like $_) })
    foreach ($c in 1..$cols) {
        $box = Get-CellBoxAt $table $like $c
        foreach ($r in ($like - 1), ($like + 1)) {
            if (Test-PptSameBox $box (Get-CellBoxAt $table $r $c)) {
                return "본보기 행 $like 이 세로로 합친 칸($like 행 $c 열)에 든다 — 그 사이에 넣으면 합친 칸이 말없이 늘어난다. 한 행짜리 행을 본보기로 준다"
            }
        }
    }
    $texts = [ordered]@{}
    foreach ($c in $owners) { $texts["$c"] = Get-PptCellText $table $like $c }
    if (-not @($texts.Values | Where-Object { $_.Trim() }).Count) { return "본보기 행 $like 이 비었다 — 글이 든 행을 본보기로 준다" }
    foreach ($key in @($Rows.Lines | ForEach-Object { $_.Keys }) | Select-Object -Unique) {
        $c = [int]$key
        if ($c -gt $cols) { return "칸 $c 이 $($pick.Where) 밖이다 — 그 표는 $cols 칸이다" }
        if ($owners -notcontains $c) {
            $first = (Get-PptCellOwner $table $like $c)[1]
            return "$c 칸은 본보기 행의 가로로 합친 칸 안이다 — 합친 칸의 첫 칸($first)에 값을 준다"
        }
    }
    $middle = $like -lt $count
    if ($middle) {
        foreach ($c in $owners) {
            if ($table.Cell($like, $c).Shape.TextFrame.TextRange.Runs().Count -gt $PPT_LIKE_RUNS_MAX) {
                return "본보기 행 $like 의 $c 칸 글에 꼴이 다른 조각이 섞였다 — 표 가운데에 넣으면 본보기 글을 다시 써 그 꼴을 잃는다. 끝 행을 본보기로 주거나 사람이 창에서 넣는다"
            }
        }
    }
    $sample = (@($texts.Values | ForEach-Object { ($_ -replace "[`r`n$([char]11)]+", ' ').Trim() }) -join ' | ')
    $where = "$($pick.Where) $($like + 1) 행부터 $($Rows.Lines.Count) 행(본보기 $like 행 「$sample」)"
    return @{ Pick = $pick; Like = $like; N = $Rows.Lines.Count; Count = $count; Owners = $owners; LikeTexts = $texts; Middle = $middle; Where = $where }
}

function Get-PptLineText($Lines, [int]$Index, [int]$Col) {
    <# values 의 ``Index`` 째 행(0 부터)이 ``Col`` 칸에 쓸 글 — 안 준 칸은 빈 글 #>
    $cells = $Lines[$Index]
    if ($cells.Contains([string]$Col)) { return (ConvertTo-PptCellText $cells[[string]$Col]) }
    return ''
}

function Test-PptRowsIn($Plan, $Rows) {
    <# 본보기 행 밑의 행들이 values 를 다 들었나 — 앞 부름(시간 초과로 끊긴 판 따위)이 이미 넣은 자리다. 준 칸만 견준다. 문서를 안 건드린다 #>
    $table = $Plan.Pick.Table
    if ($Plan.Like + $Plan.N -gt $Plan.Count) { return $false }
    for ($i = 0; $i -lt $Plan.N; $i++) {
        foreach ($key in $Rows.Lines[$i].Keys) {
            $want = ConvertTo-WrittenText (Get-PptLineText $Rows.Lines $i ([int]$key))
            if ((Get-PptCellText $table ($Plan.Like + $i + 1) ([int]$key)) -cne $want) { return $false }
        }
    }
    return $true
}

function Add-PlanRows($Plan) {
    <# 본보기 꼴의 빈 행을 ``Plan.N`` 개 넣는다 — 끝 행 밑이면 Rows.Add()(끝 행 꼴), 가운데면 Rows.Add(본보기)(본보기 행 위에 본보기 꼴). 넣은
       수를 ``Plan.Added`` 에 센다(멈춘 판의 걷기가 읽는다) #>
    $Plan.Added = 0
    for ($i = 0; $i -lt $Plan.N; $i++) {
        if ($Plan.Middle) { [void]$Plan.Pick.Table.Rows.Add($Plan.Like) } else { [void]$Plan.Pick.Table.Rows.Add() }
        $Plan.Added++
    }
}

function Write-PlanValues($Plan, $Lines) {
    <# 넣은 자리에 글을 쓴다 — 본보기 밑 i 째 행이 values 의 i 째 행을 든다. 가운데 넣기는 본보기 행 자리에 선 첫 복사에 본보기 글을 되쓴다
       (원래 행은 밑으로 밀려 마지막 값을 든다) #>
    $table = $Plan.Pick.Table
    if ($Plan.Middle) { foreach ($c in $Plan.Owners) { Set-PptCellText $table $Plan.Like $c $Plan.LikeTexts["$c"] } }
    for ($i = 0; $i -lt $Plan.N; $i++) {
        foreach ($c in $Plan.Owners) { Set-PptCellText $table ($Plan.Like + $i + 1) $c (Get-PptLineText $Lines $i $c) }
    }
}

function Undo-PlanRows($Plan) {
    <# 넣은 행(``Plan.Added`` 개)을 걷어 옛 표로 되돌린다 — 끝 길은 붙인 행을, 가운데 길은 본보기 위에 선 복사를 지우고 원래 행에 본보기 글을
       되쓴다. 행 수와 본보기 글이 옛 판과 같으면 참 #>
    $table = $Plan.Pick.Table
    try {
        for ($i = 0; $i -lt $Plan.Added; $i++) {
            if ($Plan.Middle) { $table.Rows.Item($Plan.Like).Delete() } else { $table.Rows.Item($table.Rows.Count).Delete() }
        }
        $Plan.Added = 0
        foreach ($c in $Plan.Owners) {
            if ((Get-PptCellText $table $Plan.Like $c) -cne $Plan.LikeTexts["$c"]) { Set-PptCellText $table $Plan.Like $c $Plan.LikeTexts["$c"] }
        }
        return [int]$table.Rows.Count -eq $Plan.Count
    } catch { return $false }
}
