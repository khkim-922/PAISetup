<#
    drm-office-read 입히는 손의 표 칸 쓰기(cell · 파워포인트) — 장 안 표의 칸을 자리(장 · 표 · 행 · 열)로 골라 글을 통째로 쓴다. 빈 칸 채우기와,
    같은 글이 여러 칸에 있어 조각 바꾸기가 「여러 번 나온다」로 거절하는 칸 고치기의 길이다.
    함수와 값만 든다.
    앞에 실릴 조각: putback-base.ps1 · putback-ppt.ps1.

    ops — {"cell": [{"slide": 장 번호, "table": 그 장의 표 번호 | 없음, "row": 행, "col": 열, "text": 글 | 수}…]}
      - 장 번호는 읽은 글의 「장 N」, 표 번호는 그 장 안 표의 차례(위에서 아래 · 왼쪽에서 오른쪽 — 표가 하나뿐이면 안 줘도 된다),
        행 · 열은 머리 행 · 첫 열부터 1 이다. 칸 글을 통째로 바꾸고 새 글은 칸 첫 글자의 꼴을 입는다(빈 칸이면 칸의 꼴). 수는 자리와 상관없는
        꼴로 쓰고, 빈 글은 칸을 비운다. 줄바꿈은 칸 안 문단이다
      - 쓴 뒤 표의 진짜 밑(칸 글 높이로 잰다)이 장 밑을 넘거나 표가 전에 안 닿던 도형을 덮으면 쓴 칸을 다 되돌리고 거절한다
      - 다시 부름 — 칸이 이미 그 글을 들었으면 이미 든 것이다. 하나라도 있으면 아무것도 안 쓰고 「이미 들었다」로 거절하고 아직 안 든 칸을 댄다
      - 못 고칠 까닭: 번호 · 글의 꼴 · 같은 칸을 두 번(문서 없이), 장 · 표 · 행 · 열이 없다 · 합친 칸의 덮인
        자리다(합친 칸의 첫 칸을 댄다)(문서 안)
#>

$PPT_CELL_PLACE = 'Slide', 'Row', 'Col'   # cell 항목에서 1 부터의 번호여야 하는 칸
# 쓴 칸을 되쓰는 말 넷(Invoke-PptFitEdit)
$PPT_CELL_UNDO_WORDS = @{ Restored = '쓴 칸을 옛 글로 되돌렸다'; Stuck = '쓴 칸을 옛 판으로 다 되돌리지 못했다(꼴이 섞였던 칸은 꼴이 하나로 남는다)'
                          StuckFit = '쓴 칸에 옛 글을 되썼지만 꼴이 섞였던 칸은 꼴이 하나로 남았다'
                          Refused = '쓴 칸을 옛 글로 되돌렸다. 글을 줄이거나 표를 나눈다. 아무것도 안 고쳤다' }

# ── ops — 읽기 · 문서 없이 가리기 ──────────────────────────────────────────────────────────

function Read-PptCellSpec($Raw) {
    <# ops JSON 의 cell → @{ PptCell(항목 @{ Slide; Table; Row; Col; Text } 들 — 개체가 아닌 항목은 $false · 칸이 없으면 $null) } #>
    if ($null -eq $Raw.cell) { return @{ PptCell = $null } }
    return @{ PptCell = @(foreach ($item in @($Raw.cell | Where-Object { $null -ne $_ })) {
        if ($item -isnot [System.Management.Automation.PSCustomObject]) { $false; continue }
        @{ Slide = $item.slide; Table = $item.table; Row = $item.row; Col = $item.col; Text = $item.text }
    }) }
}

function Get-PptCellRefusal($Ops, [string]$Kind) {
    <# 칸 쓰기(``Ops.PptCell`` — Read-PptCellSpec)를 문서 없이 가린 못 할 까닭(글자) — 없으면 $null. 번호 · 글의 꼴 · 같은 칸 두 번을 본다 #>
    $items = @($Ops.PptCell)
    if (-not $items.Count) { return 'cell 에 쓸 칸을 하나는 준다' }
    $seen = @{}
    foreach ($item in $items) {
        if ($item -isnot [hashtable]) { return 'cell 은 칸마다 {"slide", "table", "row", "col", "text"} 개체다' }
        foreach ($key in $PPT_CELL_PLACE) {
            $n = $item[$key]
            if (-not (Test-OpsNumber $n 1)) { return "cell 의 $($key.ToLowerInvariant()) 는 1 부터의 번호다" }
        }
        if ($null -ne $item.Table -and -not (Test-OpsNumber $item.Table 1)) { return 'cell 의 table 은 그 장의 1 부터의 표 번호다' }
        $t = $item.Text
        if (-not (Test-OpsScalar $t)) {
            return 'cell 의 text 는 글이나 수다 — 칸을 비우려면 빈 글("")을 준다'
        }
        $key = "$($item.Slide)/$(if ($null -eq $item.Table) { 1 } else { $item.Table })/$($item.Row)/$($item.Col)"
        if ($seen.ContainsKey($key)) { return "cell 에 같은 칸(장 $($item.Slide) 표 · $($item.Row) 행 $($item.Col) 열)이 두 번 왔다" }
        $seen[$key] = $true
    }
    return $null
}

# ── 손 ──────────────────────────────────────────────────────────────────────────────────

function Invoke-PptCell($Application, $Document, $Ops, $Run) {
    <# 바꿀 것 표의 손(계약은 putback-ops.ps1 머리) — 칸마다 자리를 가리고(Get-PptCellPlan) 이미 든 칸을 본 뒤(Get-PptCellAlready) 칸을 쓴다
       (Write-PptCells) #>
    $plan = @()
    foreach ($item in $Ops.PptCell) {
        $step = Get-PptCellPlan $Document $item
        if ($step -is [string]) { return $step }
        $plan += $step
    }
    $why = Get-PptCellAlready $plan $Run
    if ($why) { return $why }
    return (Write-PptCells $Document $plan $Run)
}

function Get-PptCellPlan($Document, $Item) {
    <# 칸 하나의 자리 — @{ Pick; Row; Col; Old(지금 글); New(쓸 글 — 문서에 쓰인 꼴); Mixed(지금 글에 꼴 조각이 여럿인가); Where }, 못 할 까닭이
       있으면 그 글자. 장 · 표 · 행 · 열 · 덮인 칸을 본다. 문서를 안 건드린다 #>
    $pick = Get-PptTablePick $Document $Item.Slide $Item.Table
    if ($pick -is [string]) { return $pick }
    $table = $pick.Table
    $rows, $cols, $r, $c = [int]$table.Rows.Count, [int]$table.Columns.Count, [int]$Item.Row, [int]$Item.Col
    if ($r -gt $rows -or $c -gt $cols) { return "$($pick.Where) 에 $r 행 $c 열이 없다 — 그 표는 $rows 행 $cols 열이다" }
    if (Test-PptCovered $table $r $c) {
        $owner = Get-PptCellOwner $table $r $c
        return "$($pick.Where) 의 $r 행 $c 열은 합친 칸의 덮인 자리다 — 합친 칸은 $($owner[0]) 행 $($owner[1]) 열로 준다"
    }
    $range = $table.Cell($r, $c).Shape.TextFrame.TextRange
    return @{ Pick = $pick; Row = $r; Col = $c; Old = (Get-PptCellText $table $r $c); New = (ConvertTo-WrittenText (ConvertTo-PptCellText $Item.Text))
              Mixed = [int]$range.Runs().Count -gt 1; Where = "$($pick.Where) $r 행 $c 열" }
}

function Get-PptCellAlready($Plan, $Run) {
    <# 이미 그 글을 든 칸이 하나라도 있으면 까닭(글자) — 그 칸들을 ``Run.Already`` 에 더하고 아직 안 든 칸을 댄다. 없으면 $null #>
    $already = @($Plan | Where-Object { $_.Old -ceq $_.New })
    if (-not $already.Count) { return $null }
    foreach ($step in $already) { [void]$Run.Already.Add(@{ op = 'cell'; where = $step.Where; text = $step.New }) }
    $left = @($Plan | Where-Object { $_.Old -cne $_.New } | ForEach-Object { $_.Where })
    return (Format-AlreadyWhy (@($already | ForEach-Object { "$($_.Where)(「$($_.New)」)" }) -join ' · ') $left '칸')
}

function Restore-PptCells($Plan, [int]$Count) {
    <# 쓴 칸(``Plan`` 의 앞 ``Count`` 개)에 옛 글을 되쓴다 — 다 되쓰고 꼴 조각이 하나뿐이던 칸만이었으면 참(여럿이던 칸은 글만 돌아오고 꼴은
       첫 조각의 꼴 하나다) #>
    try {
        for ($i = 0; $i -lt $Count; $i++) { Set-PptCellText $Plan[$i].Pick.Table $Plan[$i].Row $Plan[$i].Col $Plan[$i].Old }
        return -not @($Plan | Select-Object -First $Count | Where-Object { $_.Mixed }).Count
    } catch { return $false }
}

function Write-PptCells($Document, $Plan, $Run) {
    <# 칸들을 쓰고 고친 표마다 장에 드나 잰다(Invoke-PptFitEdit) — 안 들면 옛 글을 되쓰고 그 까닭(글자)을 낸다. 고친 칸마다 ``Run.Applied`` 에
       더한다. 되쓰지 못했거나 꼴이 섞였던 칸을 되쓴 판은 touched 로 던진다. 저장은 안 한다 #>
    $tables = @{}
    foreach ($step in $Plan) {
        $id = "$($step.Pick.Slide.SlideID)/$($step.Pick.Shape.Id)"
        if (-not $tables.ContainsKey($id)) {
            $tables[$id] = @{ Pick = $step.Pick; Before = (Get-PptTableBottom $step.Pick.Shape); Prefix = "$($step.Pick.Where): " }
        }
    }
    $count = @{ Written = 0 }   # 되쓸 칸 수 — 쓰는 블록이 세고 되돌리는 블록이 읽는다
    $why = Invoke-PptFitEdit $Document @($tables.Values) $Run.State {
        foreach ($step in $Plan) {
            $Run.State.reached = "$($step.Where) 을 쓰는 중"
            Set-PptCellText $step.Pick.Table $step.Row $step.Col $step.New
            $count.Written++
        }
    } { Restore-PptCells $Plan $count.Written } $PPT_CELL_UNDO_WORDS
    if ($why) { return $why }
    foreach ($step in $Plan) { [void]$Run.Applied.Add(@{ op = 'cell'; where = $step.Where; old = $step.Old; new = $step.New }) }
    return ''
}
