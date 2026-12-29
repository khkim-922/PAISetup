<#
    덱을 고치는 손들이 함께 쓰는 판정을 든다 — 어느 글까지 찾나(글 상자 · 표 칸 · 노트까지, 차트 · SmartArt 는 못 본다), 번호로 준 장이 맞는 장인가, 장 안 몇째 표인가, 고친 표가 장 밖으로 넘치거나 밑의 도형을 덮었나가 여기서 정해진다.
    파워포인트의 바꿀 것이 함께 빌린다. 함수와 값만 든다. 낱 도형 훑기 · 표 번호 · 노트 자리(ppt-shapes.ps1)와 덮인 칸 규칙(씨앗 office-ppt-table.ps1)을 여기서 싣는다. 앞에 실릴 조각: office-values.ps1 ·
    putback-ops.ps1 · putback-base.ps1 · office-session.ps1.
#>

. (Join-Path $PSScriptRoot 'office-ppt-table.ps1')
. (Join-Path $PSScriptRoot 'ppt-shapes.ps1')

# 표 밑이 장 밑 · 도형 위를 넘었다고 보는 허용 차(pt) — 글 높이의 셈이 반올림으로 흔들리는 만큼
$PPT_FIT_SLACK_PT = 0.5  # 표 밑이 장 밑 · 도형 위를 이만큼 넘으면 넘쳤다고 본다(pt)
# 표가 넘치거나 도형을 덮는 말에 도형 글을 몇 자까지 적나
$PPT_SHAPE_WORD_MAX = 20  # 표가 덮은 도형을 댈 때 그 도형의 글을 몇 자까지 적나
$PPT_PT_FORMAT = '{0:0.#}'       # 말에 적는 포인트 값의 꼴

# ── 글 자리 — 낱 도형 · 표 칸 · 노트 ─────────────────────────────────────────────────────────

function Add-ShapeSpots($Shape, [string]$Where, $Out) {
    <# 낱 도형 하나(Get-PptLeafShapes 가 편 것)의 글 자리를 ``Out``(ArrayList)에 더한다 — 표는 칸마다(Add-TableSpots), 글 칸은 그 글.
       글을 안 걷는 도형(차트 · SmartArt) · 펴지 못한 묶음 · 글 칸을 못 물은 도형은 못 본 자리로 센다($script:UnseenSpots) — 조각이
       「없다」는 말이 그 수를 붙여 「못 봤다」를 덮지 않는다 #>
    if ((Get-ShapeFlag $Shape 'HasTable') -eq $MSO_TRUE) { Add-TableSpots $Shape $Where $Out; return }
    $group = $false
    try { $group = $Shape.Type -eq $MSO_GROUP -or ($Shape.Type -eq $MSO_PLACEHOLDER -and [int]$Shape.PlaceholderFormat.ContainedType -eq $MSO_GROUP) } catch { }
    if ($group -or (Get-ShapeFlag $Shape 'HasChart') -eq $MSO_TRUE -or (Get-ShapeFlag $Shape 'HasSmartArt') -eq $MSO_TRUE) {
        $script:UnseenSpots++
        return
    }
    # 속성 받기가 지면 던지지 않고 $null 이 오므로 그 값으로도 가른다
    $hasText = $null
    try { $hasText = $Shape.HasTextFrame } catch { }
    if ($null -eq $hasText) { $script:UnseenSpots++; return }
    if ($hasText -eq $MSO_TRUE) { [void]$Out.Add(@{ Where = $Where; Range = $Shape.TextFrame.TextRange }) }
}

function Add-TableSpots($Shape, [string]$Where, $Out) {
    <# 표 도형의 칸마다 글 자리를 ``Out`` 에 더한다 — 합친 칸의 덮인 자리(Test-PptCovered — 씨앗의 같은 상자 규칙)는 빼, 합친 칸의 글이 한
       번만 센다. 표를 읽다 지면 그 표를 못 본 자리로 센다 #>
    try {
        $table = $Shape.Table
        for ($r = 1; $r -le $table.Rows.Count; $r++) {
            for ($c = 1; $c -le $table.Columns.Count; $c++) {
                if (Test-PptCovered $table $r $c) { continue }
                [void]$Out.Add(@{ Where = "$Where 표 $r 행 $c 열"; Range = $table.Cell($r, $c).Shape.TextFrame.TextRange })
            }
        }
    } catch { $script:UnseenSpots++ }
}

function Get-SlideSpots($Slide, [string]$Where) {
    <# 장 하나의 글 자리(ArrayList) — 낱 도형(묶음 · 묶음 든 자리표시자 안까지) 다음에 발표자 노트. 노트 쪽을 못 물으면 못 본 자리로 센다. 날짜 ·
       바닥글 · 장 번호 자리표시자의 자리는 ``Shifting`` 을 참으로 단다 — 장이 선 자리 · 날마다 글이 달라, 두 장의 글을 견주는 손이 뺀다 #>
    $out = New-Object System.Collections.ArrayList
    foreach ($leaf in (Get-PptLeafShapes -Shapes $Slide.Shapes)) {
        $from = $out.Count
        Add-ShapeSpots $leaf $Where $out
        if ($out.Count -gt $from -and (Test-ShiftingHolder $leaf)) { for ($i = $from; $i -lt $out.Count; $i++) { $out[$i].Shifting = $true } }
    }
    try {
        $notes = Get-PptNotesBody $Slide
        if ($null -ne $notes -and $notes.HasTextFrame -eq $MSO_TRUE) { [void]$out.Add(@{ Where = "$Where 노트"; Range = $notes.TextFrame.TextRange }) }
    } catch { $script:UnseenSpots++ }
    return , $out
}

function Test-ShiftingHolder($Shape) {
    <# 도형이 날짜 · 바닥글 · 장 번호 자리표시자($PPT_NOT_TITLE)인가 — 못 물으면 아니다 #>
    try { return $Shape.Type -eq $MSO_PLACEHOLDER -and $PPT_NOT_TITLE -contains [int]$Shape.PlaceholderFormat.Type } catch { return $false }
}

function Get-PptSpots($Document) {
    <# 덱의 글 자리 — 장마다 Get-SlideSpots 의 @{ Where; Range } 를 이은 목록(ArrayList) #>
    $out = New-Object System.Collections.ArrayList
    foreach ($slide in $Document.Slides) { $out.AddRange((Get-SlideSpots $slide ("장 " + $slide.SlideIndex))) }
    return , $out
}

function Set-PptPiece($Spot, [System.Text.RegularExpressions.Match]$Hit, [string]$New) {
    <# 파워포인트 글 자리에 맞은 조각을 새 글로 쓴다 — 처음 읽은 글의 자리 번호로 고친다 #>
    $piece = $Spot.Range.Characters($Hit.Index + 1, $Hit.Length)
    $piece.Text = ConvertTo-WrittenText $New
}

function Get-SlideMark($Slide) {
    <# 장 하나의 표 — 도형 수와 글 칸(표 칸 · 묶음 안까지)의 글. 들인 장은 받는 덱의 디자인을 입어도 이 표가 같다. 날짜 · 바닥글 · 장
       번호 자리표시자는 뺀다 — 그 글은 장이 선 자리 · 날마다 달라져, 넣은 장이 제 파일의 장과 달리 보인다 #>
    $spots = New-Object System.Collections.ArrayList
    $count = 0
    foreach ($shape in $Slide.Shapes) {
        if (Test-ShiftingHolder $shape) { continue }
        $count++
        foreach ($leaf in (Get-PptLeafShapes -Shapes @($shape))) { Add-ShapeSpots $leaf '' $spots }
    }
    return "$count`f" + (@($spots | ForEach-Object { Get-Text $_ }) -join "`f")
}

function Read-DeckSpots($Document) {
    <# 장마다 글 자리와 그 글 — @{ Spots(장 차례대로 Get-SlideSpots 의 목록); Texts(장 차례대로 글 열); Unseen(장 차례대로 못 본 자리 수) }. 글은
       한 번만 읽는다 #>
    $spots = @(); $texts = @(); $unseen = @()
    foreach ($slide in $Document.Slides) {
        $script:UnseenSpots = 0
        $list = Get-SlideSpots $slide ("장 " + $slide.SlideIndex)
        $spots += , $list
        $texts += , @(foreach ($spot in $list) { Get-Text $spot })
        $unseen += $script:UnseenSpots
    }
    return @{ Spots = $spots; Texts = $texts; Unseen = $unseen }
}

function Find-GuardSlides($Texts, [string]$Guard) {
    <# 표지 조각이 나오는 장 번호들(1 부터) — 글 자리 하나 안에서 맞춘다(빈칸 수는 너그럽게 — Get-Pattern). 셈 #>
    $pattern = Get-Pattern $Guard
    for ($i = 0; $i -lt $Texts.Count; $i++) {
        if (@($Texts[$i] | Where-Object { [regex]::IsMatch($_, $pattern) }).Count) { $i + 1 }
    }
}

function Get-GuardMiss($On, [int]$Slide, [string]$Text) {
    <# 표지(``Text`` — 그 장에만 나오는 글 조각)가 장 ``Slide`` 하나에만 나오면 빈 글자, 아니면 까닭 — 어느 장에도 없다 · 여러 장에 나온다 · 다른 장에 있다.
       ``On`` 은 표지가 나오는 장들(Find-GuardSlides). 번호가 밀렸거나 읽기가 낡은 판을 다른 장을 고치기 전에 거르는 말이다 #>
    if (-not @($On).Count) { return "장 $Slide 의 「$Text」 가 어느 장에도 없다" }
    if (@($On).Count -gt 1) { return "「$Text」 가 장 $(@($On) -join ' · ') 에 나온다 — 그 장에만 나오는 조각을 준다" }
    if ($On[0] -eq $Slide) { return '' }
    return "「$Text」 는 장 $Slide 이 아니라 장 $($On[0]) 에 있다"
}

function Get-SlideOrder($Document) {
    <# 덱의 장 ID 차례 — 장이 밀려도 ID 는 그대로라, 고치기 전 · 고친 뒤 · 되돌린 뒤의 차례를 견주는 자다 #>
    return @(foreach ($slide in $Document.Slides) { [int]$slide.SlideID })
}

function Find-SlideLinks($Document, $Ids) {
    <# 덱의 장 안 이동 링크(Hyperlinks — SubAddress 가 「장 ID,번호,제목」) 가운데 ``Ids``(장 ID 들)의 장을 가리키는 것마다 @{ On(링크가 놓인 장 번호);
       To(가리키는 장 ID) } — 가리켜지는 그 장들에 놓인 링크는 뺀다. 문서를 안 건드린다 #>
    foreach ($slide in $Document.Slides) {
        if ($Ids -contains [int]$slide.SlideID) { continue }
        foreach ($link in $slide.Hyperlinks) {
            $sub = ''
            try { $sub = [string]$link.SubAddress } catch { }
            if ($sub -match '^(\d+),' -and $Ids -contains [int]$Matches[1]) { @{ On = [int]$slide.SlideIndex; To = [int]$Matches[1] } }
        }
    }
}

# ── 장 안 표 — 고르기 · 덮인 칸 · 칸 글 ───────────────────────────────────────────────────────

function Get-PptTablePick($Document, $SlideNo, $TableNo) {
    <# 장 번호 · 그 장의 표 번호(읽기의 차례 — Get-PptSlideTables · $null 이면 그 장의 하나뿐인 표)를 열린 덱의 표로 푼다 — @{ Slide; Shape;
       Table; Where(「장 S 표 T」) }, 못 고르면 그 까닭(글자). 문서를 안 건드린다 #>
    $count = [int]$Document.Slides.Count
    if ([int]$SlideNo -lt 1 -or [int]$SlideNo -gt $count) { return ($PICK_OUTSIDE -f '장', $SlideNo, $count) }
    $slide = $Document.Slides.Item([int]$SlideNo)
    $tables = @(Get-PptSlideTables $slide)
    if (-not $tables.Count) { return "장 $SlideNo 에 표가 없다" }
    if ($null -eq $TableNo) {
        if ($tables.Count -gt 1) { return "장 $SlideNo 에 표가 $($tables.Count) 개다 — table 로 몇째 표인지 준다(읽은 글의 그 장 표 번호 — 위에서 아래 · 왼쪽에서 오른쪽 차례)" }
        $TableNo = 1
    }
    if ([int]$TableNo -gt $tables.Count) { return "장 $SlideNo 에 표 $TableNo 이 없다 — 그 장의 표는 1 ~ $($tables.Count)" }
    $shape = $tables[[int]$TableNo - 1].Shape
    return @{ Slide = $slide; Shape = $shape; Table = $shape.Table; Where = "장 $SlideNo 표 $TableNo" }
}

function Get-CellBoxAt($Table, [int]$Row, [int]$Col) {
    <# 표의 (행, 열) 칸 상자(씨앗 Get-PptCellBox) — 표 밖이면 $null #>
    if ($Row -lt 1 -or $Col -lt 1 -or $Row -gt $Table.Rows.Count -or $Col -gt $Table.Columns.Count) { return $null }
    return (Get-PptCellBox $Table.Cell($Row, $Col).Shape)
}

function Test-PptCovered($Table, [int]$Row, [int]$Col) {
    <# 그 칸이 합친 칸의 덮인 자리인가 — 왼쪽이나 위 칸과 상자가 같다(씨앗 Test-PptSameBox — 읽기의 Get-PptTableCells 가 빈 글로 두는 자리) #>
    $box = Get-CellBoxAt $Table $Row $Col
    return ((Test-PptSameBox $box (Get-CellBoxAt $Table $Row ($Col - 1))) -or (Test-PptSameBox $box (Get-CellBoxAt $Table ($Row - 1) $Col)))
}

function Get-PptCellOwner($Table, [int]$Row, [int]$Col) {
    <# 덮인 칸을 덮은 합친 칸의 첫 칸 @(행, 열) — 왼쪽 · 위로 상자가 같은 동안 거슬러 간다. 덮이지 않은 칸은 저 자신이다 #>
    while ($true) {
        $box = Get-CellBoxAt $Table $Row $Col
        if (Test-PptSameBox $box (Get-CellBoxAt $Table $Row ($Col - 1))) { $Col--; continue }
        if (Test-PptSameBox $box (Get-CellBoxAt $Table ($Row - 1) $Col)) { $Row--; continue }
        return , @($Row, $Col)
    }
}

function Get-PptCellText($Table, [int]$Row, [int]$Col) {
    <# 칸 글 — 문단 끝은 CR 이다 #>
    return [string]$Table.Cell($Row, $Col).Shape.TextFrame.TextRange.Text
}

function Set-PptCellText($Table, [int]$Row, [int]$Col, [string]$Text) {
    <# 칸 글을 통째로 쓴다 — 새 글은 칸 첫 글자의 꼴을 입는다(빈 칸이면 칸의 문단 꼴). 줄바꿈은 문단 끝으로(ConvertTo-WrittenText) #>
    $Table.Cell($Row, $Col).Shape.TextFrame.TextRange.Text = ConvertTo-WrittenText $Text
}

# ── 표가 장에 드나 — 진짜 밑 · 덮는 도형 ──────────────────────────────────────────────────────

function Get-PptTableBottom($Shape) {
    <# 표의 진짜 밑(pt) — 행마다 max(저장된 높이, 칸 글 높이 + 위아래 여백)의 합 + 표 위치. ⚠ 칸에 글을 쓴 뒤에도 COM 의 행 · 표 높이는
       그대로이고 다시 열어야 커져, 저장된 높이만 보면 장 밖으로 넘친 표를 못 본다. 덮인 칸 · 세로로 합친 칸의 글 높이는 안 센다 #>
    $table = $Shape.Table
    $rows, $cols = [int]$table.Rows.Count, [int]$table.Columns.Count
    $sum = 0.0
    for ($r = 1; $r -le $rows; $r++) {
        $height = [double]$table.Rows.Item($r).Height
        for ($c = 1; $c -le $cols; $c++) {
            if (Test-PptCovered $table $r $c) { continue }
            if (Test-PptSameBox (Get-CellBoxAt $table $r $c) (Get-CellBoxAt $table ($r + 1) $c)) { continue }
            $frame = $table.Cell($r, $c).Shape.TextFrame
            $need = [double]$frame.TextRange.BoundHeight + [double]$frame.MarginTop + [double]$frame.MarginBottom
            if ($need -gt $height) { $height = $need }
        }
        $sum += $height
    }
    return [double]$Shape.Top + $sum
}

function Get-PptShapeWord($Shape) {
    <# 말에 적을 도형 이름 — 「이름: 글 앞머리」(글이 없으면 이름만) #>
    $text = ''
    try { if ($Shape.HasTextFrame -eq $MSO_TRUE) { $text = ([string]$Shape.TextFrame.TextRange.Text).Trim() } } catch { }
    if ($text.Length -gt $PPT_SHAPE_WORD_MAX) { $text = $text.Substring(0, $PPT_SHAPE_WORD_MAX) + '…' }
    if ($text) { return "$($Shape.Name): $text" }
    return [string]$Shape.Name
}

function Get-PptFitRefusal($Document, $Slide, $Shape, [double]$OldBottom, [double]$NewBottom) {
    <# 고친 표(``Shape`` — 진짜 밑이 ``OldBottom`` 에서 ``NewBottom`` 으로 왔다)가 장 밖으로 넘치거나 전에 안 닿던 도형을 덮으면 그 까닭(글자),
       아니면 $null. 이미 넘쳐 있던 표는 더 키울 때만 거절하고 그렇게 말한다. 덮이는 도형은 표 가로 안에 서고 위가 옛 밑과 새 밑 사이인 것 — 빈 자리표시자(쇼에
       안 보인다)는 뺀다. 문서를 안 건드린다 #>
    $height = [double]$Document.PageSetup.SlideHeight
    if ($NewBottom -gt $height + $PPT_FIT_SLACK_PT) {
        if ($OldBottom -gt $height + $PPT_FIT_SLACK_PT) {
            if ($NewBottom -le $OldBottom + $PPT_FIT_SLACK_PT) { return $null }   # 이미 넘던 표를 키우지 않는 고침(줄이기)은 받는다
            return "표가 이미 장 밖으로 넘쳐 있었다(표 밑 $($PPT_PT_FORMAT -f $OldBottom)pt / 장 높이 $($PPT_PT_FORMAT -f $height)pt) — 고치면 표 밑이 $($PPT_PT_FORMAT -f $NewBottom)pt 다"
        }
        return "표가 장 밖으로 넘친다 — 고친 뒤 표 밑 $($PPT_PT_FORMAT -f $NewBottom)pt / 장 높이 $($PPT_PT_FORMAT -f $height)pt(고치기 전 $($PPT_PT_FORMAT -f $OldBottom)pt). 다시 열어야 보이는 넘침이다"
    }
    $left, $right = [double]$Shape.Left, ([double]$Shape.Left + [double]$Shape.Width)
    foreach ($other in $Slide.Shapes) {
        if ($other.Id -eq $Shape.Id) { continue }
        try {
            if ($other.Type -eq $MSO_PLACEHOLDER -and $other.HasTextFrame -eq $MSO_TRUE -and -not $other.TextFrame.HasText) { continue }
            $top = [double]$other.Top
            if ([double]$other.Left -ge $right -or [double]$other.Left + [double]$other.Width -le $left) { continue }
            if ($top -lt $OldBottom - $PPT_FIT_SLACK_PT -or $top -ge $NewBottom - $PPT_FIT_SLACK_PT) { continue }
        } catch { continue }
        return "표가 밑 도형 「$(Get-PptShapeWord $other)」 을 덮는다 — 고친 뒤 표 밑 $($PPT_PT_FORMAT -f $NewBottom)pt / 그 도형 위 $($PPT_PT_FORMAT -f $top)pt"
    }
    return $null
}

function Invoke-PptFitEdit($Document, $Tables, $Progress, [scriptblock]$Write, [scriptblock]$Undo, $UndoWords, [string]$Advice) {
    <# 장 안 표를 고치고 장에 드나 잰다(Invoke-MeasuredEdit) — 표 둘 이상에 걸친 고침도 한 판이다. ``Tables`` 는 고칠 표마다 @{ Pick(Get-PptTablePick) ·
       Before(고치기 전 진짜 밑 — Get-PptTableBottom) · Prefix(까닭 앞에 붙일 말 — 없으면 빈 글) }(잰 뒤 After 가 선다). ``Write`` 가 고치고 ``Undo`` 가
       되돌린다. 장에 들면 $null, 안 들면 되돌리고 그 까닭과 이르는 길(``Advice``)을 글자로 낸다. 워드의 Invoke-WordRecord 에 맞서는 자리다 #>
    $done = Invoke-MeasuredEdit $Document (Test-Clean $Document) $Progress {
        [void](& $Write)
        foreach ($t in $Tables) {
            $t.After = Get-PptTableBottom $t.Pick.Shape
            $why = Get-PptFitRefusal $Document $t.Pick.Slide $t.Pick.Shape $t.Before $t.After
            if ($why) { return @{ Why = "$($t.Prefix)$why. $Advice" } }
        }
        return @{ Why = $null }
    } $Undo $UndoWords $MSO_TRUE
    return $done.Why
}
