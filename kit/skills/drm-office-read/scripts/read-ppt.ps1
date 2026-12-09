<#
    drm-office-read 의 파워포인트 읽기 — 구조 묻기(장 수 · 장 제목) · 고른 장의 도형 받기와, 그것을 짓기와 엮는 읽기 손(읽을 글 · 구조 한
    장)을 든다.
    바깥은 열린 덱 하나다. 실어도 아무것도 안 돈다. 싣개 office-read.ps1 이 싣는다.
#>

function Get-PptCellBox {
    <# 표 칸 도형의 자리 상자 @(왼, 위, 너비, 높이)(pt). 못 읽으면 $null — 그 칸은 합친 칸으로 안 가른다 #>
    param($CellShape)
    try { return , @([double]$CellShape.Left, [double]$CellShape.Top, [double]$CellShape.Width, [double]$CellShape.Height) }
    catch { return $null }
}

function Test-PptSameBox {
    <# 두 상자가 $PPT_CELL_SAME_PT 안으로 같나 — 파워포인트 개체 모형에는 합침 여부 속성이 없어, 같은 상자가 곧 같은 합친 칸이다 #>
    param($A, $B)
    if ($null -eq $A -or $null -eq $B) { return $false }
    for ($i = 0; $i -lt 4; $i++) { if ([Math]::Abs($A[$i] - $B[$i]) -gt $PPT_CELL_SAME_PT) { return $false } }
    return $true
}

function Get-PptSlideTitle($Slide) {
    <# 장 제목 — 제목 자리표시자의 글, 없으면(빈 레이아웃에 글상자로 제목을 지은 덱) 장에서 가장 위에 놓인 글 든 도형의 첫 줄. 위가 같으면
       왼쪽 것 #>
    try { if ($Slide.Shapes.HasTitle) { $t = ([string]$Slide.Shapes.Title.TextFrame.TextRange.Text).Trim(); if ($t) { return $t } } } catch { }
    $best = $null
    foreach ($s in $Slide.Shapes) {
        try {
            if (-not ($s.HasTextFrame -and $s.TextFrame.HasText)) { continue }
            $ph = 0; try { if ($s.Type -eq $MSO_PLACEHOLDER) { $ph = [int]$s.PlaceholderFormat.Type } } catch { }
            if ($PPT_NOT_TITLE -contains $ph) { continue }   # 날짜 · 바닥글 · 장 번호는 장마다 같아 제목이 못 된다
            if ($null -eq $best -or $s.Top -lt $best.Top - $PPT_TITLE_SAME_PT -or ([Math]::Abs($s.Top - $best.Top) -le $PPT_TITLE_SAME_PT -and $s.Left -lt $best.Left)) { $best = $s }
        } catch { }
    }
    if ($null -eq $best) { return '' }
    $first = (([string]$best.TextFrame.TextRange.Text) -split "[`r`n$([char]11)]" | Where-Object { $_.Trim() } | Select-Object -First 1)
    return $(if ($first) { $first.Trim() } else { '' })
}

function Get-PptSlideCount {
    <# 덱의 장 수를 묻는다. 조회(덱) #>
    param($Pres)
    return [int]$Pres.Slides.Count
}

function Get-PptSlideTitles {
    <# 장마다 번호와 제목(Get-PptSlideTitle)을 묻는다. 조회(덱). 내는 것: 장마다 [pscustomobject]@{ Index; Title } #>
    param($Pres)
    foreach ($slide in $Pres.Slides) { [pscustomobject]@{ Index = $slide.SlideIndex; Title = (Get-PptSlideTitle $slide) } }
}

function Get-PptSeatedShapes {
    <# 장의 낱 도형(묶음 안까지)을 위 → 아래 · 왼 → 오른 · 같은 자리면 만든 차례로 세운다 — 묶음 안 도형도 장의 자리를 주므로 편 뒤 한
       번에 세운다. 조회(덱). 내는 것: [pscustomobject]@{ Shape; Top; Left; Z } 들 #>
    param($Slide)
    $z = 0
    $seated = foreach ($leaf in (Get-PptLeafShapes -Shapes $Slide.Shapes)) {
        $z++
        $top = 0.0; $left = 0.0
        try { $top = [double]$leaf.Top; $left = [double]$leaf.Left } catch { }
        [pscustomobject]@{ Shape = $leaf; Top = $top; Left = $left; Z = $z }
    }
    return @($seated | Sort-Object Top, Left, Z)
}

function Get-PptTableCells {
    <# 표 도형의 칸 글을 행마다 받는다 — 합친 칸의 덮인 자리는 빈 글(첫 칸과 같은 글 · 같은 상자를 돌려주어, 비워 두어야 값이 칸 수만큼
       안 더해진다). 칸을 읽다 지면 그때까지 다 받은 행과 진 자리를 낸다 — 표지 없이 앞 행만 내면 표 전부로 읽힌다. 조회(덱).
       내는 것: @{ Rows = 행마다 칸 글 열을 든 List; Cut = 진 자리와 까닭(글) · 다 읽었으면 빈 글 } #>
    param($Shape)
    $rows = New-Object System.Collections.Generic.List[object]
    $cut = ''
    $r = 1; $c = 1
    try {
        # 속성 받기가 지면 던지지 않고 $null 이 온다 — 빈 표 · 빈 칸으로 읽히지 않게 그 값을 진 자리로 돌린다
        $tbl = $Shape.Table
        if ($null -eq $tbl -or $null -eq $tbl.Rows -or $null -eq $tbl.Columns) { throw $PPT_CELL_NULL }
        $boxes = @{}
        for ($r = 1; $r -le $tbl.Rows.Count; $r++) {
            $rowCells = @()
            for ($c = 1; $c -le $tbl.Columns.Count; $c++) {
                $cellShape = $tbl.Cell($r, $c).Shape
                $box = Get-PptCellBox $cellShape
                $boxes["$r,$c"] = $box
                if ((Test-PptSameBox $box $boxes["$r,$($c - 1)"]) -or (Test-PptSameBox $box $boxes["$($r - 1),$c"])) {
                    $rowCells += ''
                    continue
                }
                $range = $cellShape.TextFrame.TextRange
                if ($null -eq $range) { throw $PPT_CELL_NULL }
                $rowCells += [string]$range.Text
            }
            $rows.Add($rowCells)
        }
    } catch { $cut = $PPT_TABLE_CUT -f $r, $c, $_.Exception.Message }
    return @{ Rows = $rows; Cut = $cut }
}

function Get-PptChartTitleText {
    <# 차트 제목 글(앞뒤 빈칸을 걷은 것) — 없거나 못 읽으면 빈 글. 조회(차트) #>
    param($Chart)
    try { if ($Chart.HasTitle) { return ([string]$Chart.ChartTitle.Text).Trim() } } catch { }
    return ''
}

function Get-PptChartData {
    <# 차트의 계열마다 이름과 값 배열, 항목(가로축) 배열과 제목을 받는다 — 값은 계열마다 배열로 한 번에(XValues · Values). 값을 한 계열도
       못 받았거나(깨진 외부 연결 · 값을 안 주는 차트) 못 읽으면 $null — 그 차트는 글 밖에 세여 그림으로 뜬다. 조회(차트).
       차트 데이터 통합문서(ChartData.Activate)는 엑셀을 띄우므로 안 쓴다. 내는 것: @{ Cats; Series = @(@{ Name; Values }); Title } #>
    param($Chart)
    try {
        # 계열은 번호로 받는다 — SeriesCollection() 을 foreach 로 돌면 PowerShell 이 빈 열로 받는다
        $series = @(); $n = [int]$Chart.SeriesCollection().Count; for ($i = 1; $i -le $n; $i++) { $series += $Chart.SeriesCollection($i) }
        if (-not $series.Count) { return $null }
        $cats = @(); try { $cats = @($series[0].XValues) } catch { }
        $got = 0
        $list = @()
        foreach ($s in $series) {
            $vals = @(); try { $vals = @($s.Values) } catch { }
            if ($vals.Count) { $got++ }
            $list += @{ Name = [string]$s.Name; Values = $vals }
        }
        if (-not $got) { return $null }
    } catch { return $null }
    return @{ Cats = $cats; Series = $list; Title = (Get-PptChartTitleText $Chart) }
}

function Get-PptNotes($Slide) {
    <# 발표자 노트의 글 — 노트 쪽의 본문 자리(placeholder 2)를 한 번 묻는다(앞뒤 빈칸을 걷은 날글). 없으면 빈 글. 조회(덱) #>
    try {
        if (-not $Slide.HasNotesPage) { return '' }
        foreach ($ph in $Slide.NotesPage.Shapes.Placeholders) {
            if ([int]$ph.PlaceholderFormat.Type -eq $PPT_NOTES_BODY -and $ph.HasTextFrame -and $ph.TextFrame.HasText) {
                return ([string]$ph.TextFrame.TextRange.Text).Trim()
            }
        }
    } catch { }
    return ''
}

function New-PptChartItem {
    <# 차트 하나의 항목 — 값을 받았으면 Kind 가 Chart 이고 Data 를 든다, 못 받았으면 ChartNoValues(글 밖에 세여 그림으로 뜬다). 조회(차트) #>
    param($Chart, [double]$Top, [double]$Left)
    $data = Get-PptChartData $Chart
    if ($null -eq $data) { return @{ Kind = 'ChartNoValues'; Top = $Top; Left = $Left } }
    return @{ Kind = 'Chart'; Top = $Top; Left = $Left; Data = $data }
}

function Get-PptSlideContent {
    <# 고른 장마다 낱 도형을 자리 차례로 세워 글 · 표 칸 · 차트 값을 항목으로, 노트를 날글로 받는다(고름이 비면 전부). 조회(덱).
       내는 것: 장마다 [pscustomobject]@{ Index; Items = 항목 @{ Kind = Text | Table | Chart | ChartNoValues; Top; Left; Text | Rows | Data } 들;
       Notes } #>
    param($Pres, [int[]]$Slides = @())
    foreach ($slide in $Pres.Slides) {
        if (-not (Test-Picked -Picked $Slides -Item $slide.SlideIndex)) { continue }
        $items = New-Object System.Collections.Generic.List[object]
        foreach ($seat in @(Get-PptSeatedShapes $slide)) {
            $shape = $seat.Shape
            if ($shape.HasTextFrame -and $shape.TextFrame.HasText) {
                $items.Add(@{ Kind = 'Text'; Top = $seat.Top; Left = $seat.Left; Text = [string]$shape.TextFrame.TextRange.Text })
            }
            if ($shape.HasTable -ne 0) {
                $cells = Get-PptTableCells $shape
                $items.Add(@{ Kind = 'Table'; Top = $seat.Top; Left = $seat.Left; Rows = $cells.Rows; Cut = $cells.Cut })
            }
            if ($shape.HasChart -ne 0) { $items.Add((New-PptChartItem -Chart $shape.Chart -Top $seat.Top -Left $seat.Left)) }
        }
        [pscustomobject]@{ Index = $slide.SlideIndex; Items = $items; Notes = (Get-PptNotes $slide) }
    }
}

function Measure-PptChartsLeft {
    <# 받은 장들에서 값을 못 꺼낸 차트의 수 — 글 밖 셈이 받는다. 셈 #>
    param($Slides)
    $left = 0
    foreach ($slide in $Slides) { foreach ($item in $slide.Items) { if ($item.Kind -eq 'ChartNoValues') { $left++ } } }
    return $left
}

function Measure-PptTablesCut {
    <# 받은 장들에서 끝까지 못 읽은 표의 수 — 그 뒤는 글에 없어 글 밖에 센다(장 그림으로 본다). 셈 #>
    param($Slides)
    $cut = 0
    foreach ($slide in $Slides) { foreach ($item in $slide.Items) { if ($item.Kind -eq 'Table' -and $item.Cut) { $cut++ } } }
    return $cut
}

function Read-WithPPT {
    <# 파워포인트 문서 하나를 읽는 걸음을 엮는다 — 열기 → 장 수 → 고른 장 확인 → 장 제목 목차 짓기 → 고른 장 받기 → 글 짓기 → 글 밖
       셈 → 닫기. 받는 것: -App -LiteralPath [-Slides 읽을 장 번호 — 비면 전부 · 범위 밖이면 장 수를 대며 던진다].
       내는 것: @{ Text; Visual(고른 장이면 그 장들의 것); Slides = 장 수 } #>
    param($App, [string]$LiteralPath, [int[]]$Slides = @())
    # 사람이 같은 파일을 열어 두었으면 그 발표를 돌려받는다 — 읽기만 하고 닫지 않는다(office-session.ps1)
    $session = Open-ReadOnlyDeck -App $App -LiteralPath $LiteralPath
    $pres = $session.Document
    try {
        $count = Get-PptSlideCount -Pres $pres
        Assert-PickInRange -Picked $Slides -Count $count -Unit '장'
        $out = [System.Text.StringBuilder]::new()
        Add-PptOutline -Out $out -Count $count -Titles @(Get-PptSlideTitles -Pres $pres) -Slides $Slides
        $content = @(Get-PptSlideContent -Pres $pres -Slides $Slides)
        Add-PptSlidesText -Out $out -Slides $content
        $visual = Measure-PptVisual $pres -ChartsLeft (Measure-PptChartsLeft -Slides $content) -Slides $Slides
        $cut = Measure-PptTablesCut -Slides $content
        if ($cut) { $visual['tables'] = $cut }
        return @{ Text = $out.ToString(); Visual = $visual; Slides = $count }
    } finally {
        Close-OwnedDocument $session
    }
}

function Read-PptOutline {
    <# 파워포인트 문서 하나의 구조 한 장을 내는 걸음을 엮는다 — 열기 → 장 수 → 장 제목 목차 짓기(읽은 것 「제목만」) → 글 밖 셈 → 닫기.
       장 글 · 표 · 차트 값은 안 받는다 — 그래서 값을 못 꺼낸 차트 수는 글 밖에 안 든다. 받는 것: -App -LiteralPath.
       내는 것: @{ Text = 목차; Visual; Slides = 장 수 } #>
    param($App, [string]$LiteralPath)
    $session = Open-ReadOnlyDeck -App $App -LiteralPath $LiteralPath
    $pres = $session.Document
    try {
        $count = Get-PptSlideCount -Pres $pres
        $out = [System.Text.StringBuilder]::new()
        Add-PptOutline -Out $out -Count $count -Titles @(Get-PptSlideTitles -Pres $pres) -TitlesOnly
        return @{ Text = $out.ToString(); Visual = (Measure-PptVisual $pres); Slides = $count }
    } finally {
        Close-OwnedDocument $session
    }
}

function Get-PptLeafShapes {
    <# 도형 모음을 묶음(msoGroup 6 · 묶음이 든 개체 틀 14) 안까지 편 낱 도형의 열 — 안 펴면 묶음 안 글과 그림이 빠진다. 깊이 상한을
       넘는 묶음은 도형 하나로 센다. 빌린 규격 — sejuone-cloud/pgpt-one-click-connect `office-com-read/scripts/read-office.ps1` 의
       `Write-PPTShape`(2ef0ddb3f65c). 손으로 따라간다 #>
    param($Shapes, [int]$Depth = 0)
    foreach ($shape in $Shapes) {
        $isGroup = $false
        try {
            $isGroup = ($shape.Type -eq $MSO_GROUP)
            if (-not $isGroup -and $shape.Type -eq $MSO_PLACEHOLDER) { $isGroup = ([int]$shape.PlaceholderFormat.ContainedType -eq $MSO_GROUP) }
        } catch { }
        if ($isGroup -and $Depth -lt $PPT_GROUP_DEPTH_MAX) {
            $items = $null
            try { $items = $shape.GroupItems } catch { }
            if ($items) { Get-PptLeafShapes -Shapes $items -Depth ($Depth + 1); continue }
        }
        $shape
    }
}

function Measure-PptVisual {
    <# 장마다 글 없는 낱 도형을 센다 — 글이 든 도형과 표는 글자 추출이 이미 담았다. 그림과 도형을 안 가르고 images 하나에 센다.
       $ChartsLeft 는 읽은 장에서 값을 못 꺼낸 차트 수다 — 차트는 읽으며 값을 꺼냈으니(Read-WithPPT) 여기서 다시 묻지 않는다.
       -Slides(고른 장 번호)를 주면 그 장들의 것만 센다 #>
    param($Pres, [int]$ChartsLeft = 0, [int[]]$Slides = @())
    $c = @{}
    if ($ChartsLeft) { $c['charts'] = $ChartsLeft }
    foreach ($slide in $Pres.Slides) {
        if (-not (Test-Picked -Picked $Slides -Item ([int]$slide.SlideIndex))) { continue }
        foreach ($shape in (Get-PptLeafShapes -Shapes $slide.Shapes)) {
            try {
                if ($shape.HasTable -ne 0) { continue }
                if ($shape.HasTextFrame -and $shape.TextFrame.HasText) { continue }
                if ($shape.HasChart -ne 0) { continue }   # 차트의 셈은 $ChartsLeft 가 든다
            } catch { }
            $c['images'] = [int]$c['images'] + 1
        }
    }
    return $c
}
