<#
    덱에서 장 제목 · 글 상자 · 표 · 차트 값 · 발표자 노트를 장에 놓인 차례대로 받아 온다 — 제목 칸이 없는 장의 제목 고르기, 값을 못 꺼낸 차트와 글 없는 그림을 몇 개 빠졌다고 세나가 여기서 정해지고, 글로 적는 꼴은 `shape-text` 가 든다.
    바깥은 열린 덱 하나다. 실어도 아무것도 안 돈다. 싣개 office-read.ps1 이 싣는다. 표 칸 받기(Get-PptTableCells)는 씨앗의 빌린 사본 office-ppt-table.ps1, 낱 도형 훑기(Get-PptLeafShapes ·
    Get-PptSeatedShapes)는 홀로 서는 조각 ppt-shapes.ps1 이고 둘 다 여기서 싣는다.
#>

. (Join-Path $PSScriptRoot 'office-ppt-table.ps1')
. (Join-Path $PSScriptRoot 'ppt-shapes.ps1')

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
    <# 장마다 번호 · 제목(Get-PptSlideTitle) · 숨긴 장인가를 묻는다. 조회(덱). 내는 것: 장마다 [pscustomobject]@{ Index; Title; Hidden } #>
    param($Pres)
    foreach ($slide in $Pres.Slides) { [pscustomobject]@{ Index = $slide.SlideIndex; Title = (Get-PptSlideTitle $slide); Hidden = (Test-PptSlideHidden $slide) } }
}

function Test-PptSlideHidden($Slide) {
    <# 쇼에서 건너뛰는 숨긴 장인가 — 못 물으면 거짓. 조회(덱) #>
    try { return [bool]$Slide.SlideShowTransition.Hidden } catch { return $false }
}

function Add-PptComments {
    <# 고른 장(비면 전부)의 검토 의견 수를 글 밖(-Into)의 comments 에 더한다 — 의견의 글은 안 받는다. 조회(덱) #>
    param([hashtable]$Into, $Pres, [int[]]$Slides = @())
    foreach ($slide in $Pres.Slides) {
        if (Test-Picked -Picked $Slides -Item $slide.SlideIndex) { Add-Count $Into 'comments' { $slide.Comments.Count } }
    }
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
       차트 데이터 통합문서(ChartData.Activate)는 엑셀을 띄우므로 안 쓴다. 산점도 · 거품은 계열마다 X 가 다를 수 있어 그 계열의 것(X)도 받는다.
       내는 것: @{ Cats; Series = @(@{ Name; Values; X(산점도 · 거품의 계열만) }); Title; Bubble = 거품 차트인가 } #>
    param($Chart)
    try {
        # 계열은 번호로 받는다 — SeriesCollection() 을 foreach 로 돌면 PowerShell 이 빈 열로 받는다
        $series = @(); $n = [int]$Chart.SeriesCollection().Count; for ($i = 1; $i -le $n; $i++) { $series += $Chart.SeriesCollection($i) }
        if (-not $series.Count) { return $null }
        $cats = @(); try { $cats = @($series[0].XValues) } catch { }
        $got = 0
        $bubble = $false
        $list = @()
        foreach ($s in $series) {
            $vals = @(); try { $vals = @($s.Values) } catch { }
            if ($vals.Count) { $got++ }
            $one = @{ Name = [string]$s.Name; Values = $vals }
            $type = 0; try { $type = [int]$s.ChartType } catch { }
            if ($PPT_XY_TYPES -contains $type) { try { $one.X = @($s.XValues) } catch { } }
            if ($PPT_BUBBLE_TYPES -contains $type) { $bubble = $true }
            $list += $one
        }
        if (-not $got) { return $null }
    } catch { return $null }
    return @{ Cats = $cats; Series = $list; Title = (Get-PptChartTitleText $Chart); Bubble = $bubble }
}

function Get-PptNotes($Slide) {
    <# 발표자 노트의 글 — 노트 쪽의 본문 자리(Get-PptNotesBody)의 앞뒤 빈칸을 걷은 날글. 없거나 못 물으면 빈 글. 조회(덱) #>
    try {
        $body = Get-PptNotesBody $Slide
        if ($null -ne $body -and $body.HasTextFrame -and $body.TextFrame.HasText) { return ([string]$body.TextFrame.TextRange.Text).Trim() }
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

function Get-PptShapeHas {
    <# 이 도형이 글 · 표 · 차트 가운데 무엇을 가졌나 — @{ Text; Table; Chart; Bare }(Bare 는 셋 다 거짓 — 글 밖의 낱 도형). 읽을 글(Get-PptSlideContent)과
       구조 한 장(Measure-PptVisual)이 「글 밖 낱 도형」을 같은 뜻으로 세게 하는 한 자리다. 도형을 못 읽으면 던진다 — 던짐은 부르는 쪽이 든다. 조회(도형) #>
    param($Shape)
    $has = @{
        Text  = [bool]($Shape.HasTextFrame -and $Shape.TextFrame.HasText)
        Table = [bool]($Shape.HasTable -ne 0)
        Chart = [bool]($Shape.HasChart -ne 0)
    }
    $has.Bare = -not ($has.Text -or $has.Table -or $has.Chart)
    return $has
}

function Get-PptSlideContent {
    <# 고른 장마다 낱 도형을 자리 차례로 세워 글 · 표 칸 · 차트 값을 항목으로, 노트를 날글로 받는다(고름이 비면 전부). 조회(덱).
       내는 것: 장마다 [pscustomobject]@{ Index; Hidden = 숨긴 장인가; Items = 항목 @{ Kind = Text | Table | Chart | ChartNoValues; Top; Left; Text | Rows | Data } 들;
       Bare = 글 · 표 · 차트가 없는 낱 도형 수; Notes } #>
    param($Pres, [int[]]$Slides = @())
    foreach ($slide in $Pres.Slides) {
        if (-not (Test-Picked -Picked $Slides -Item $slide.SlideIndex)) { continue }
        $items = New-Object System.Collections.Generic.List[object]
        $bare = 0
        foreach ($seat in @(Get-PptSeatedShapes $slide)) {
            $shape = $seat.Shape
            $has = Get-PptShapeHas $shape
            if ($has.Text) {
                $items.Add(@{ Kind = 'Text'; Top = $seat.Top; Left = $seat.Left; Text = [string]$shape.TextFrame.TextRange.Text })
            }
            if ($has.Table) {
                $cells = Get-PptTableCells $shape
                $items.Add(@{ Kind = 'Table'; Top = $seat.Top; Left = $seat.Left; Rows = $cells.Rows; Cut = $cells.Cut })
            }
            if ($has.Chart) { $items.Add((New-PptChartItem -Chart $shape.Chart -Top $seat.Top -Left $seat.Left)) }
            if ($has.Bare) { $bare++ }   # 글 · 표 · 차트가 없는 낱 도형 — 그림 · 도형이라 글 밖에 센다
        }
        [pscustomobject]@{ Index = $slide.SlideIndex; Hidden = (Test-PptSlideHidden $slide); Items = $items; Bare = $bare; Notes = (Get-PptNotes $slide) }
    }
}

function Measure-PptReadVisual {
    <# 받은 장들(Get-PptSlideContent)의 글 밖 — 글 · 표 · 차트가 없는 낱 도형(images — 그림과 도형을 안 가른다) · 값을 못 꺼낸 차트(charts)
       · 끝까지 못 읽은 표(tables — 그 뒤는 글에 없어 장 그림으로 본다). 받을 때 걸은 도형으로 세어 장을 다시 안 걷는다. 0 인 열쇠는 안
       든다. 셈 #>
    param($Slides)
    $c = @{}
    foreach ($slide in $Slides) {
        if ($slide.Bare) { $c['images'] = [int]$c['images'] + $slide.Bare }
        foreach ($item in $slide.Items) {
            if ($item.Kind -eq 'ChartNoValues') { $c['charts'] = [int]$c['charts'] + 1 }
            if ($item.Kind -eq 'Table' -and $item.Cut) { $c['tables'] = [int]$c['tables'] + 1 }
        }
    }
    return $c
}

function Read-WithPPT {
    <# 파워포인트 문서 하나를 읽는 걸음을 엮는다 — 열기 → 장 수 → 고른 장 확인 → 장 제목 목차 짓기 → 고른 장 받기 → 글 짓기 → 글 밖
       셈(검토 의견 수까지) → 닫기. 받는 것: -App -LiteralPath [-Slides 읽을 장 번호 — 비면 전부 · 범위 밖이면 장 수를 대며 던진다].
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
        $visual = Measure-PptReadVisual -Slides $content
        Add-PptComments -Into $visual -Pres $pres -Slides $Slides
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
        $visual = Measure-PptVisual $pres
        Add-PptComments -Into $visual -Pres $pres
        return @{ Text = $out.ToString(); Visual = $visual; Slides = $count }
    } finally {
        Close-OwnedDocument $session
    }
}

function Measure-PptVisual {
    <# 구조 한 장의 글 밖 — 덱의 장마다 글 없는 낱 도형을 센다(글이 든 도형 · 표 · 차트는 안 센다 — 구조 한 장은 차트 값을 안 꺼내 값 없는
       차트를 가리지 않는다). 그림과 도형을 안 가르고 images 하나에 센다. 읽을 글은 받으며 센다(Measure-PptReadVisual). 조회(덱) #>
    param($Pres)
    $c = @{}
    foreach ($slide in $Pres.Slides) {
        foreach ($shape in (Get-PptLeafShapes -Shapes $slide.Shapes)) {
            try {
                $has = Get-PptShapeHas $shape
                if (-not $has.Bare) { continue }
            } catch { }
            $c['images'] = [int]$c['images'] + 1
        }
    }
    return $c
}
