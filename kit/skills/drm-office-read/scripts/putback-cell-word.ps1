<#
    drm-office-read 입히는 손의 표 칸 쓰기(cell · 워드) — 표 목록 번호와 행 · 열로 고른 워드 표 칸의 글을 통째로 쓴다. 빈 칸 · 같은 값이 여러
    칸에 있어 조각 바꾸기로 못 고르는 칸이 이 길이다.
    함수와 값만 든다.
    앞에 실릴 조각: putback-ops.ps1 · putback-base.ps1 · putback-word.ps1 · word-tables.ps1.

    ops — {"cell": [{"table": 표 목록 번호, "row": 행, "col": 열, "text": 새 글}…]}
      - 표 번호는 통째로 읽은 글의 「## 표 목록」 번호, 행은 머리 행부터 1, 열은 읽은 표 격자의 열이다. 칸의 글을 통째로 새 글로
        바꾼다 — 새 글은 그 칸 첫 글자의 꼴을 입고(빈 칸이면 칸 문단의 꼴), 줄바꿈은 칸 안의 새 문단이 된다. 빈 글은 칸을 비운다. 수는 문화에
        안 매인 꼴(1500 · 1.5)로 쓴다
      - 쓴 칸이 든 표의 셈 필드(= SUM(ABOVE) 따위)를 새로 고친다 — 고치지 않으면 다음 갱신(F9 · 인쇄)까지 옛 합계가 선다. 결과가 바뀐 셈
        필드는 결과 줄의 refreshed 에 싣는다
      - 다시 부름 — 칸이 이미 새 글을 들었으면 이미 든 것이다. 하나라도 이미 들었으면 아무것도 안 고치고 「이미 들었다」로 거절한다(아직
        안 든 칸을 댄다)
      - 못 고칠 까닭: 번호 · 글의 꼴 · 같은 칸 두 번(문서 없이), 변경 내용 추적 · 표가 없다 · 가로로 합친 칸이 든
        표(워드의 칸 번호가 읽은 격자의 열과 어긋난다) · 행 · 열 밖 · 합친 칸의 덮인 자리 · 칸에 표 · 내용 컨트롤 · 필드 · 그림이 들었다
        (글을 쓰면 사라진다) · 표에 남은 수정(문서 안)

    applied · already 의 줄: {"op":"cell","where":"표 N(앞 글 「…」) R 행 C 열","old":옛 글,"new":새 글[,"refreshed":[셈 필드…]]}.
#>

$CELL_KEY = '^[1-9][0-9]{0,3}$'      # 표 · 행 · 열 번호의 꼴 — 1 부터의 수

# ── ops — 읽기 · 문서 없이 가리기 ──────────────────────────────────────────────────────────

function Read-WordCellSpec($Raw) {
    <# ops JSON 의 cell → @{ WordCells(칸마다 @{ Table; Row; Col; Text; Slide; Shape(개체였나) } — 칸이 없으면 $null) } #>
    if ($null -eq $Raw.cell) { return @{ WordCells = $null } }
    $cells = @(foreach ($item in @($Raw.cell)) {
        if ($item -isnot [System.Management.Automation.PSCustomObject]) { @{ Shape = $false }; continue }
        @{ Shape = $true; Table = $item.table; Row = $item.row; Col = $item.col; Text = $item.text; Slide = $item.slide }
    })
    return @{ WordCells = $cells }
}

function Get-WordCellRefusal($Ops, [string]$Kind) {
    <# 칸 쓰기(``Ops.WordCells``)를 문서 없이 가린 못 할 까닭(글자) — 없으면 $null. 칸마다 번호(1 부터의 수) · 글(글 · 수) · 같은 칸 두 번을 본다 #>
    $cells = @($Ops.WordCells)
    if (-not $cells.Count) { return 'cell 에 쓸 칸을 하나는 준다 — [{"table": 표 번호, "row": 행, "col": 열, "text": 새 글}]' }
    $seen = @{}
    foreach ($c in $cells) {
        if (-not $c.Shape) { return 'cell 은 칸마다 {"table", "row", "col", "text"} 개체다' }
        if ($null -ne $c.Slide) { return '워드 표 칸에는 slide 가 없다 — table · row · col 로 고른다' }
        foreach ($key in 'Table', 'Row', 'Col') {
            $n = $c[$key]
            if (-not (Test-OpsNumber $n 1) -or [string]$n -notmatch $CELL_KEY) { return "cell 의 $($key.ToLowerInvariant()) 는 1 부터의 수다" }
        }
        $t = $c.Text
        if (-not (Test-OpsScalar $t)) {
            return 'cell 의 text 는 글이나 수다 — 칸을 비우려면 빈 글("")을 준다'
        }
        $key = "$($c.Table),$($c.Row),$($c.Col)"
        if ($seen[$key]) { return "표 $($c.Table) $($c.Row) 행 $($c.Col) 열을 두 번 줬다 — 칸 하나에는 글 하나다" }
        $seen[$key] = $true
    }
    return $null
}

# ── 손 ──────────────────────────────────────────────────────────────────────────────────

function Invoke-WordCells($Application, $Document, $Ops, $Run) {
    <# 바꿀 것 표의 손(계약은 putback-ops.ps1 머리) — 칸마다 자리를 가리고(Get-WordCellPlan) 이미 들었나를 본 뒤, 한 실행 취소 묶음 안에서
       칸을 쓰고 그 표의 셈 필드를 새로 고친다(Write-WordCells). 고친 칸마다 ``Run.Applied`` 에, 이미 든 칸은 ``Run.Already`` 에 더한다 #>
    $why = Get-WordEditRefusal $Application $Document
    if ($why) { return $why }
    $plan = Get-WordCellPlan $Document $Ops.WordCells
    if ($plan -is [string]) { return $plan }
    $already = @($plan | Where-Object { $_.Old -ceq $_.New })
    if ($already.Count) {
        $entries = @($already | ForEach-Object { @{ op = 'cell'; where = $_.Where; old = $_.Old; new = $_.New } })
        $Run.Already.AddRange($entries)
        $left = @($plan | Where-Object { $_.Old -cne $_.New } | ForEach-Object { $_.Where })
        return (Format-AlreadyWhy (@($already | ForEach-Object { "$($_.Where) 「$($_.New)」" }) -join ' · ') $left '칸')
    }
    $shot = Get-WordSnapshot $Document
    $Run.State.window = $WINDOW_TOUCHED
    $Run.State.reached = "표 칸 $($plan.Count) 곳을 쓰는 중"
    $refreshed = Invoke-WordRecord $Application $Document '표 칸 쓰기' $shot $Run.State { Write-WordCells $Document $plan }
    foreach ($step in $plan) {
        $entry = @{ op = 'cell'; where = $step.Where; old = $step.Old; new = $step.New }
        $mine = @($refreshed | Where-Object { $_.Table -eq $step.Picked.Number } | ForEach-Object { $_.Word })
        if ($mine.Count) { $entry.refreshed = $mine }
        [void]$Run.Applied.Add($entry)
    }
    return ''
}

function Get-WordCellPlan($Document, $Cells) {
    <# 칸마다 쓸 자리 — @{ Picked(Resolve-WordTable); Cell(COM 칸); Where; Old(지금 글); New(쓸 글) } 들, 못 쓰는 칸이 하나라도 있으면 그 까닭
       (글자). 표는 번호마다 한 번 풀고 짜임을 한 번 읽는다. 문서를 안 건드린다 #>
    $tables = @{}
    $plan = @()
    foreach ($c in $Cells) {
        $n = [int]$c.Table
        if (-not $tables.ContainsKey($n)) {
            $picked = Resolve-WordTable $Document $n
            if ($picked -is [string]) { return $picked }
            $head = Format-WordTableWhere $picked
            $shape = Get-WordTableShape $picked.Table
            if ($shape.Wide) { return "$head 에 가로로 합친 칸이 있다 — 워드의 칸 번호가 읽은 격자의 열과 어긋나 칸 쓰기는 이 표를 안 받는다. 조각 바꾸기로 고치거나 사람이 창에서 고친다" }
            $why = Get-WordTableRevisionRefusal $picked.Table $head
            if ($why) { return $why }
            $tables[$n] = @{ Picked = $picked; Shape = $shape; Head = $head }
        }
        $t = $tables[$n]
        $where = "$($t.Head) $($c.Row) 행 $($c.Col) 열"
        $hit = Resolve-WordCell $t.Picked.Table $t.Shape ([int]$c.Row) ([int]$c.Col)
        if ($hit -is [string]) { return "$($t.Head): $hit" }
        if ($hit.Shape.Busy.Count) { return "$where 에 칸 글 말고도 든 것이 있다($($hit.Shape.Busy -join ' · ')) — 칸 글을 통째로 쓰면 그것이 사라진다. 조각 바꾸기로 고치거나 사람이 창에서 고친다" }
        $plan += @{ Picked = $t.Picked; Cell = $hit.Cell; Where = $where; Old = (Get-WordCellText $hit.Cell); New = (ConvertTo-WordCellText $c.Text) }
    }
    return , $plan
}

function Write-WordCells($Document, $Plan) {
    <# 칸마다 새 글을 쓰고(Set-WordCellText), 쓴 칸이 든 표마다 셈 필드를 새로 고친다 — 결과가 바뀐 셈 필드마다 @{ Table(표 번호); Word(「표 N
       R 행 「=…」 옛 → 새」) } 를 낸다 #>
    foreach ($step in $Plan) { Set-WordCellText $step.Cell $step.New }
    $seen = @{}
    foreach ($step in $Plan) {
        $n = $step.Picked.Number
        if ($seen[$n]) { continue }
        $seen[$n] = $true
        foreach ($f in @(Get-WordFormulaFields $step.Picked.Table.Range)) {
            $old = Get-WordFieldResult $f.Field
            [void]$f.Field.Update()
            $new = Get-WordFieldResult $f.Field
            if ($old -cne $new) { @{ Table = $n; Word = "$(Get-WordFieldPlace $Document $f.Field) 「$($f.Code)」 $old → $new" } }
        }
    }
}
