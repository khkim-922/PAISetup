<#
    글 조각을 찾아 바꾼다(`replace`) — 바꾸기가 먼저고 끼워 넣기(`insert`)가 뒤인 차례와, 하나라도 이미 들었거나 못 고치면 아무것도 안 고치기가 여기서 정해지고, 조각을 세고 맞추는 규칙은 `putback-base`, 앱마다 글을 읽고 쓰는 법은
    `putback-word` · `putback-excel` · `putback-ppt` 가 든다. 함수와 값만 든다. 앞에 실릴 조각: putback-ops.ps1 · putback-base.ps1 · 그 앱의 바탕(putback-<앱>.ps1) · 끼워 넣기면
    putback-insert.ps1.

    ops — {"replace": [{"old": 옛 조각, "new": 새 조각}…]}
      - 옛 조각은 문서 글자에 **꼭 한 번** 나와야 한다(한 문단 · 한 칸 안. 빈칸 · 탭 · 줄 안 빈칸의 수는 너그럽게 맞춘다).
        바꾼 글은 그 자리 첫 글자의 서식을 따른다 — 엑셀은 칸의 글을 다시 써, 칸 안의 일부만 꾸민 글꼴 · 색은 사라지고 그것을 결과의 where 에
        붙인다. 글로 든 번호 · 수 · 날짜 꼴(「00123」 · 「1,500」 · 「2026-11」)은 바꾼 뒤에도 글이고, 번호가 아니면 합계가
        뺀다는 말도 where 에 붙인다. 파워포인트는 장마다 글 칸 · 표 칸 · 묶음 안 · 노트, 워드는 본문 · 글상자 · 머리글 같은
        이야기 모두(목차 글은 안 센다 — 제목을 되풀이한 글이다), 엑셀은 시트마다 값 칸을 센다 — 엑셀의 수식 칸에 걸리면 안 고친다. 워드의
        제목 문단 조각을 바꾸면 목차를 새로 고친다. 조각끼리 겹치면 받지 않는다. 새 글 안에 든 옛 조각
        (「총액 120 억」 → 「총액 120 억 (확정)」)은 이미 바뀐 자리라 안 센다
      - new 는 늘 준다 — 조각을 지우려면 빈 글("")이다
      - 다시 부름 — 옛 조각이 새 글 안에만 남은 조각은 이미 든 것이다. 새 글이 옛 조각을 안 품는 짝은 이미 바꿨나를 글로 못 가려 「없다」에
        새 글의 자리를 붙인다
      - insert 와 함께 오면 조각 바꾸기가 먼저고 끼워 넣기가 뒤다 — 조각은 원래 문서를 가리키는 말이다. 둘 가운데 이미 든 것이 하나라도
        있으면 아무것도 안 고치고 「이미 들었다」로 거절한다(반만 든 판도 — 아직 안 든 것을 댄다)
      - 못 고칠 까닭: 조각이 비었다 · 줄바꿈 · new 가 없다 · 같은 글 · 워드 찾기 글자 수 · 조각끼리 겹침(문서 없이), 0 번 · 여러 번 · 수식 칸 ·
        한 칸 · 한 글 상자에 조각 둘 · 워드에서 맞은 자리가 서로 걸친 조각 둘 · 엑셀 수 칸의 새 글을 앱이 수로 못 읽는다(문서 안)
#>

# ── ops — 읽기 · 문서 없이 가리기 ──────────────────────────────────────────────────────────

function Read-ReplaceSpec($Raw) {
    <# ops JSON 의 replace → @{ Replace(@{old; new} 들 — 빈 줄은 뺀다) } #>
    return @{ Replace = @($Raw.replace | Where-Object { $null -ne $_ }) }
}

function Get-ReplaceRefusal($Ops, [string]$Kind) {
    <# 조각 짝들을 문서 없이 가린 못 할 까닭(글자) — 없으면 $null(Get-PieceShapeRefusal) #>
    return (Get-PieceShapeRefusal $Ops.Replace $Kind)
}

# ── 글이 든 자리 — 앱의 바탕이 { Where; Range | 칸 } 를 낸다 ─────────────────────────────────

function Get-Spots($Document) {
    <# 글이 든 자리들(ArrayList) — 파워포인트 · 워드는 TextRange · Range, 엑셀은 칸(시트 · 행 · 열 · 수식인가). 앱의 바탕이 짓는다 #>
    switch ($App) {
        'PPT'   { return , (Get-PptSpots $Document) }
        'Word'  { return , (Get-WordSpots $Document) }
        'Excel' { return , (Get-ExcelSpots $Document) }
    }
}

function Set-Piece($Spot, [System.Text.RegularExpressions.Match]$Hit, [string]$New) {
    <# 자리에 맞은 조각을 새 글로 쓴다 — 앱의 바탕이 쓴다 #>
    switch ($App) {
        'PPT'   { Set-PptPiece $Spot $Hit $New }
        'Word'  { Set-WordPiece $Spot $Hit $New }
        'Excel' { Set-ExcelPiece $Spot $Hit $New }
    }
}

function Get-AlreadyRefusal($Plan, $Inserted) {
    <# 이미 든 것이 하나라도 있으면 그 답(New-AlreadyAnswer), 없으면 $null — 이미 든 조각
       (Find-Pieces 의 Already) · 넣을 파일(Find-InsertedFiles). 반만 든 판(앞 부름이 고치다 끊겼다)도 다 거절하고 아직 안 든 것을 댄다 —
       나머지만 입히면 부른 쪽이 무엇이 들었나를 모른다 #>
    $already = @()
    $left = @()
    foreach ($step in $Plan) {
        if ($step.Already) { $already += @{ op = 'replace'; where = $step.Where; old = $step.Old; new = $step.New } }
        else { $left += "조각 「$($step.Old)」" }
    }
    foreach ($file in $Inserted.Keys) {
        if ($Inserted[$file]) { $already += @{ op = 'insert'; where = $Inserted[$file]; file = $file } }
        else { $left += Get-FileLabel $INSERT_FILE_TERMS[0] $file }
    }
    if (-not $already.Count) { return $null }
    $what = @($already | ForEach-Object {
        if ($_.op -eq 'replace') { "조각 「$($_.old)」 → 「$($_.new)」($($_.where))" } else { "$(Get-FileLabel $INSERT_FILE_TERMS[0] $_.file)($($_.where))" }
    }) -join ' · '
    return (New-AlreadyAnswer $already $what $left '것')
}

# ── 손 ──────────────────────────────────────────────────────────────────────────────────

function Invoke-Patch($Application, $Document, $Ops, $Run) {
    <# 바꿀 것 표의 손(계약은 putback-ops.ps1 머리) — 조각 바꾸기와 끼워 넣기를 가리고 입힌다(Set-Patch). 엑셀 끼워 넣기는 시트를 들이므로
       구조 보호를 다른 거절보다 앞에 가리고 물음 창을 끈 채 입힌다 #>
    if ($App -eq 'Excel' -and $Ops.Insert.Count) {
        $why = Get-StructureRefusal $Document
        if ($why) { return $why }
        return (Invoke-ExcelQuiet $Application { Set-Patch $Application $Document $Ops $Run })
    }
    return (Set-Patch $Application $Document $Ops $Run)
}

function Set-Patch($Application, $Document, $Ops, $Run) {
    <# 조각 바꾸기 · 끼워 넣기를 다 가린 뒤에야 입힌다 — 조각의 자리(Find-Pieces · Get-SharedSpotRefusal), 넣을 파일을 한 번 연 판으로 문서
       안의 거절(Get-PatchRefusal), 입히기(Write-Patch) 차례로 엮는다. 까닭이 있으면 아무것도 안 고치고 그 글자를 낸다(없으면 빈 글자). 고치다
       멈추면 던진다. 저장은 안 한다 #>
    $plan = @()
    if ($Ops.Replace.Count) {
        $plan = Find-Pieces (Get-Spots $Document) $Ops.Replace
        if ($plan -is [string]) { return $plan }
        $why = Get-SharedSpotRefusal $plan
        if ($why) { return $why }
    }
    # 넣을 파일은 한 판에 한 번 연다 — 이미 들었나 · 이름의 뜻 · 들일 서식 파일 판을 그 한 번에서 받는다
    $reads = if ($Ops.Insert.Count) { Open-InsertSources $Application $Ops.Insert } else { [ordered]@{} }
    try {
        $why = Get-PatchRefusal $Document $Ops $plan $reads $Run
        if ($why) { return $why }
        Write-Patch $Application $Document $Ops $plan $reads $Run
        return ''
    } finally {
        # 끼워 넣기 파일(putback-insert.ps1)은 insert 가 든 판에만 실린다 — 그 판에서만 부른다
        if ($Ops.Insert.Count) { Close-InsertSources $reads }
    }
}

function Get-PatchRefusal($Document, $Ops, $Plan, $Reads, $Run) {
    <# 조각의 자리(``Plan`` — Find-Pieces)와 넣을 파일의 읽은 판(``Reads`` — Open-InsertSources)을 문서에 대어 못 할 까닭(글자) — 없으면 빈
       글자. 이미 든 조각 · 넣을 파일(그것은 ``Run.Already`` 에도 더한다) · 엑셀 수 칸의 새 글 · 넣을 자리 · 엑셀 날짜의 기준 · 엑셀 통합 문서
       이름의 다른 뜻을 본다. 문서를 안 건드린다 #>
    # 이미 든 것은 다른 거절보다 앞에 가린다 — 앞 부름이 들인 시트의 이름은 아래 이름 판정에 「다른 뜻」으로 걸린다
    $inserted = if ($Ops.Insert.Count) { Find-InsertedFiles $Document $Ops.Insert $Reads $Ops.After } else { [ordered]@{} }
    $repeat = Get-AlreadyRefusal $Plan $inserted
    if ($repeat) { return (Add-HandAnswer $Run 'replace' $repeat) }
    if ($App -eq 'Excel') { $why = Get-ExcelPieceRefusal $Plan; if ($why) { return $why } }
    if ($Ops.Insert.Count) { $why = Get-InsertPlaceRefusal $Document $Ops.After; if ($why) { return $why } }
    if ($Ops.Insert.Count -and $App -eq 'Excel') { $why = Get-InsertDateRefusal $Document $Ops.Insert $Reads; if ($why) { return $why } }
    if ($Ops.Insert.Count -and $App -eq 'Excel') { $why = Get-InsertNameRefusal $Document $Ops.Insert $Reads; if ($why) { return $why } }
    return ''
}

function Write-Patch($Application, $Document, $Ops, $Plan, $Reads, $Run) {
    <# 조각(``Plan``)을 바꾸고 넣을 파일을 차례로 들인다 — 고친 것마다 ``Run.Applied`` 에 더하고, 걸음마다 ``Run.State`` 를 세운다(멈추면 그
       자리까지가 결과 줄에 선다). 워드는 문서 뒤쪽 조각부터 바꾼다 — 자리를 앞에서부터 다시 찾아 가므로, 앞 조각의 새 글이 옆 글과 붙어 뒤 조각의 옛
       글이 되면 뒤 조각이 거기에 걸린다. 고치다 멈추면 던진다 #>
    $steps = if ($App -eq 'Word') { @($Plan | Sort-Object { $_.At }, { $_.Hit.Index } -Descending) } else { $Plan }
    foreach ($step in $steps) {
        $Run.State.window = $WINDOW_TOUCHED
        $Run.State.reached = "조각 「$($step.Old)」 을 바꾸는 중"
        Set-Piece $step.Spot $step.Hit $step.New
        [void]$Run.Applied.Add(@{ op = 'replace'; where = "$($step.Spot.Where)$($step.Spot.Note)"; old = $step.Old; new = $step.New })
    }
    $place = $Ops.After
    foreach ($file in $Ops.Insert) {
        $Run.State.window = $WINDOW_TOUCHED
        $Run.State.reached = "$(Get-FileLabel $INSERT_FILE_TERMS[0] $file) 을 들이는 중"
        $where = Add-FromFile $Application $Document $file $Reads[$file] ([ref]$place)
        [void]$Run.Applied.Add(@{ op = 'insert'; where = $where; file = $file })
    }
}
