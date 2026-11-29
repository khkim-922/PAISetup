<#
    drm-office-read 의 워드 · PDF 읽기 — 구조 묻기(쪽 수 · 머리말) · 쪽마다 글과 표의 행 받기(워드의 표지 글자를 읽을 글의 글자로 고른다)와,
    그것을 짓기와 엮는 읽기 손(읽을 글 · 구조 한 장)을 든다.
    바깥은 열린 워드 문서 하나다(PDF 도 워드가 변환해 연다). 실어도 아무것도 안 돈다. 싣개 office-read.ps1 이 싣는다.
#>

function Get-WordPageCount {
    <# 문서의 쪽 수를 묻는다. 조회(문서) #>
    param($Doc)
    return [int]$Doc.ComputeStatistics($WD_STAT_PAGES)
}

function Get-WordOutline {
    <# 머리말 목록 — @(@{ Level; Text(날글 — 목차 한 줄로 줄이는 것은 짓기의 Format-HeadText); Page }). 문단마다 묻지 않고 개요 수준이 선 문단만 찾기(Find · 서식의 개요 수준)로 건너뛴다 — 문단
       고리는 문단 수만큼 COM 을 넘어 큰 문서에서 몇 분이다. 머리말 스타일이 아니라 개요 수준으로 찾아, 사용자 스타일로 지은 머리말도 든다
       ⚠ 열을 풀어 낸다 — 부르는 쪽은 @( ) 로 받는다. 머리말이 꼭 하나면 낱 개체가 오고, PowerShell 5.1 의 낱 PSCustomObject 는 Count 가
       비어 목차가 「머리말 」 · 「머리말이 없다」로 선다 #>
    param($Doc)
    $heads = @()
    for ($lvl = 1; $lvl -le $WORD_HEAD_DEPTH; $lvl++) {
        $r = $Doc.Content
        $f = $r.Find
        try {
            $f.ClearFormatting(); $f.Text = ''; $f.Format = $true; $f.Forward = $true; $f.Wrap = 0
            $f.ParagraphFormat.OutlineLevel = $lvl
            while ($f.Execute()) {
                # 서식만으로 찾으면 같은 수준이 잇단 문단들이 한 범위로 온다 — 문단마다 가른다(그 범위 안만 돈다)
                foreach ($para in $r.Paragraphs) {
                    $text = ([string]$para.Range.Text) -replace '[\r\n\v\a\f]', ' '
                    $text = $text.Trim()
                    if ($text) { $heads += [pscustomobject]@{ Level = $lvl; Text = $text; Page = [int]$para.Range.Information($WD_PAGE_NUMBER); Start = [int]$para.Range.Start } }
                }
                $r.Collapse(0)
                if ($r.Start -ge $Doc.Content.End - 1) { break }
            }
        } finally {
            # 찾기 설정은 워드가 문서를 넘어 기억한다 — 사람이 열어 둔 문서를 빌렸으면 그 사람의 찾기에 남지 않게 되돌린다
            try { $f.ClearFormatting(); $f.Format = $false } catch { }
        }
    }
    return @($heads | Sort-Object Start)
}

function Get-WordPageBound {
    <# 쪽 $Page 의 자리 — 그 쪽 첫 자리와 다음 쪽 첫 자리(끝 쪽은 문서 끝). 조회(문서). 내는 것: @{ Page; Start; End } #>
    param($Doc, [int]$Page, [int]$Pages)
    $from = [int]$Doc.GoTo($WD_GOTO_PAGE, $WD_GOTO_ABSOLUTE, $Page).Start
    $to = if ($Page -lt $Pages) { [int]$Doc.GoTo($WD_GOTO_PAGE, $WD_GOTO_ABSOLUTE, $Page + 1).Start } else { [int]$Doc.Content.End }
    # 쪽 수만큼 가지 못하면 GoTo 가 끝 쪽을 다시 준다 — 끝이 처음보다 앞서지 않게 둔다(빈 쪽으로 선다)
    return @{ Page = $Page; Start = $from; End = [Math]::Max($from, $to) }
}

function ConvertFrom-WordMarks([string]$Text) {
    <# 워드 글의 표지 글자를 읽을 글의 글자로 고른다($WD_MARK_TEXT) — 문단 끝 · 줄 나눔은 줄 나눔, 쪽 나눔과 표 밖 칸 끝 글자는 지운다. 셈 #>
    foreach ($mark in $WD_MARK_TEXT.Keys) { $Text = $Text.Replace($mark, $WD_MARK_TEXT[$mark]) }
    return $Text
}

function Split-WordRowTokens {
    <# 표 글을 칸 끝 표지로 가른 조각들을 행마다의 칸으로 묶는다 — $Widths 는 행마다 칸 수다. 조각은 행마다 「칸 수 + 행 끝 하나」라, 그
       수가 안 맞으면(표 안 표) 행 끝을 못 가려 칸을 다 한 행에 담고 Exact 가 거짓이다. 셈. 내는 것: @{ Rows = 행마다 string[] 의 List; Exact } #>
    param([string[]]$Tokens, [int[]]$Widths)
    $rows = [System.Collections.Generic.List[object]]::new()
    $need = ($Widths | Measure-Object -Sum).Sum + $Widths.Count
    if ($Tokens.Count -ne $need) {
        $rows.Add([string[]]@($Tokens | Where-Object { $_ }))
        return @{ Rows = $rows; Exact = $false }
    }
    $at = 0
    foreach ($width in $Widths) {
        $rows.Add([string[]]$Tokens[$at..($at + $width - 1)])
        $at += $width + 1                    # 행 끝 표지 하나를 건너뛴다
    }
    return @{ Rows = $rows; Exact = $true }
}

function Get-WordRowWidths {
    <# 고르지 않은 표(합친 칸)의 행마다 칸 수 — 칸마다의 행 번호(RowIndex)를 세어. 칸 수만큼 COM 을 넘으므로 고른 표에는 안 부른다. 조회(표) #>
    param($Table)
    $widths = New-Object int[] ([int]$Table.Rows.Count)
    foreach ($cell in $Table.Range.Cells) { $widths[[int]$cell.RowIndex - 1]++ }
    return , $widths
}

function Get-WordTableRows {
    <# 표 하나의 행마다 칸 글 — 표 글을 한 번(Range.Text) 받아 칸 끝 표지로 가르고, 행 끝은 표의 짜임이 가른다: 고른 표(Uniform)는 행마다
       열 수, 아니면 칸마다의 행 번호(Get-WordRowWidths). 칸 글은 표지 글자를 고른 글이다. 조회(표). 내는 것: Split-WordRowTokens 의 꼴 #>
    param($Table)
    $tokens = @(([string]$Table.Range.Text).Split([string[]]@($WD_CELL_END), [StringSplitOptions]::None))
    if ($tokens.Count -and $tokens[-1] -eq '') { $tokens = @($tokens | Select-Object -SkipLast 1) }
    $tokens = @(foreach ($token in $tokens) { ConvertFrom-WordMarks $token })
    $widths = if ([bool]$Table.Uniform) { @(, [int]$Table.Columns.Count * [int]$Table.Rows.Count) } else { Get-WordRowWidths -Table $Table }
    return (Split-WordRowTokens -Tokens $tokens -Widths $widths)
}

function Get-WordTables {
    <# 쪽 자리들($Bounds)과 겹치는 문서의 겉 표마다 자리와 행 — 겹치지 않는 표는 칸을 안 받는다. 조회(문서).
       내는 것: 표마다 @{ Start; End; Rows; Exact } #>
    param($Doc, $Bounds)
    foreach ($table in $Doc.Tables) {
        $range = $table.Range
        $start = [int]$range.Start; $end = [int]$range.End
        if (-not @($Bounds | Where-Object { $_.Start -lt $end -and $_.End -gt $start }).Count) { continue }
        $got = Get-WordTableRows -Table $table
        @{ Start = $start; End = $end; Rows = $got.Rows; Exact = $got.Exact }
    }
}

function Get-WordRowAt {
    <# 표 $Table 에서 자리 $At 에 시작하거나 그 뒤에 처음 시작하는 행의 번호(1 부터) — 표 앞이면 1, 표 끝 뒤면 행 수 + 1. 행 끝을 못 가린
       표(Exact 거짓)는 통째로 시작한 쪽에 선다. 조회(문서) #>
    param($Doc, $Table, [int]$At)
    if ($At -le $Table.Start) { return 1 }
    if ($At -ge $Table.End -or -not $Table.Exact) { return $Table.Rows.Count + 1 }
    # 그 자리가 칸으로 안 풀리면(행 끝 표지 위 따위) 표의 남은 행은 시작한 쪽에 선다 — 쪽 하나 때문에 문서를 통째로 잃지 않는다
    try {
        $cell = $Doc.Range($At, $At).Cells.Item(1)
        $row = [int]$cell.RowIndex
        if ([int]$cell.ColumnIndex -eq 1 -and [int]$cell.Range.Start -eq $At) { return $row }
        return $row + 1
    } catch { return $Table.Rows.Count + 1 }
}

function Get-WordPageItems {
    <# 쪽마다 읽을 것을 문서 차례로 — 표 밖 글(Prose · 표지 글자를 고른 글)과 표의 행(Row · 칸 글). 행은 그 행이 시작하는 쪽에 선다(쪽을
       넘는 표는 쪽마다 갈린다). 조회(문서). 받는 것: -Bounds(Get-WordPageBound 들) -Tables(Get-WordTables). 내는 것: 쪽마다 @{ Page; Items } #>
    param($Doc, $Bounds, $Tables)
    foreach ($bound in $Bounds) {
        $items = [System.Collections.Generic.List[object]]::new()
        $cursor = $bound.Start
        foreach ($table in @($Tables | Where-Object { $_.Start -lt $bound.End -and $_.End -gt $bound.Start })) {
            if ($table.Start -gt $cursor) {
                $items.Add(@{ Kind = 'Prose'; Text = (ConvertFrom-WordMarks ([string]$Doc.Range($cursor, [Math]::Min($table.Start, $bound.End)).Text)) })
            }
            $from = Get-WordRowAt -Doc $Doc -Table $table -At $bound.Start
            $to = Get-WordRowAt -Doc $Doc -Table $table -At $bound.End
            for ($r = $from; $r -lt $to; $r++) { $items.Add(@{ Kind = 'Row'; Cells = $table.Rows[$r - 1] }) }
            $cursor = [Math]::Max($cursor, [Math]::Min($table.End, $bound.End))
        }
        if ($cursor -lt $bound.End) { $items.Add(@{ Kind = 'Prose'; Text = (ConvertFrom-WordMarks ([string]$Doc.Range($cursor, $bound.End).Text)) }) }
        @{ Page = $bound.Page; Items = $items }
    }
}

function Get-WordHead {
    <# 문서 머리 글 — 워드가 PDF 를 날글로 읽었나(Assert-PdfConverted)를 가린다. 조회(문서) #>
    param($Doc)
    return [string]$Doc.Range(0, [Math]::Min(64, $Doc.Content.End)).Text
}

function Get-WordText {
    <# 고른 쪽들(고름이 비면 모든 쪽)의 읽을 것을 쪽마다 받는다 — 쪽 자리 → 그 쪽들과 겹치는 표의 행 → 쪽마다 표 밖 글과 행. 조회(문서).
       내는 것: @{ Parts = 쪽마다 @{ Page; Items }; Bounds = 쪽 자리들; Body = 받은 글을 이은 것; Head } #>
    param($Doc, [int[]]$Pages = @(), [int]$Count)
    $want = if ($Pages.Count) { $Pages } elseif ($Count -gt 0) { 1..$Count } else { @() }
    $bounds = @(foreach ($p in $want) { Get-WordPageBound -Doc $Doc -Page $p -Pages $Count })
    $parts = @(Get-WordPageItems -Doc $Doc -Bounds $bounds -Tables @(Get-WordTables -Doc $Doc -Bounds $bounds))
    $body = -join @(foreach ($part in $parts) { foreach ($item in $part.Items) { if ($item.Kind -eq 'Row') { $item.Cells -join ' ' } else { $item.Text } } })
    return @{ Parts = $parts; Bounds = $bounds; Body = $body; Head = (Get-WordHead -Doc $Doc) }
}

function Get-WordBody {
    <# 온 글을 한 번에 받는다(쪽 · 표로 안 가른다) — 구조 한 장이 비었나 · 날글로 읽은 PDF 만 가린다. 조회(문서). 내는 것: @{ Body; Head } #>
    param($Doc)
    $body = [string]$Doc.Content.Text
    return @{ Body = $body; Head = $body }
}

function Test-TextEmpty {
    <# 받은 글에 글자 · 숫자가 하나도 없나(쪽 나눔 · 문단 끝만이면 참) — 스캔본일 수 있다는 표지다. 가르는 일은 사람에게 묻는다. 셈 #>
    param([string]$Text)
    return ($Text -notmatch '[\p{L}\p{N}]')
}

function Read-WithWord {
    <# 워드 · PDF 문서 하나를 읽는 걸음을 엮는다 — (PDF 면 안내창 값 확인) 열기 → 쪽 수 → 고른 쪽 확인 → 머리말 → 목차 짓기 → 쪽마다
       글 받기 → 글 짓기 → (PDF 면 날글 막기) → 비었나 · 글 밖 셈(고른 쪽이면 그 쪽들의 것) → 닫기. 받는 것: -App -LiteralPath [-Pages
       읽을 쪽 번호 — 비면 전부 · 범위 밖이면 쪽 수를 대며 던진다]. 내는 것: @{ Text; Visual; Pages = 쪽 수; Empty = 글이 비었나;
       Converted = PDF 를 변환해 읽었나 } #>
    param($App, [string]$LiteralPath, [int[]]$Pages = @())
    # 사람이 같은 파일을 열어 두었으면 그 문서를 돌려받는다 — 읽기만 하고 닫지 않는다(office-session.ps1)
    $isPdf = Test-PdfPath -LiteralPath $LiteralPath
    if ($isPdf) { Assert-WordPdfQuiet $App }
    $session = Open-ReadOnlyWord -App $App -LiteralPath $LiteralPath
    $doc = $session.Document
    try {
        $count = Get-WordPageCount -Doc $doc
        Assert-PickInRange -Picked $Pages -Count $count -Unit '쪽'
        $heads = @(Get-WordOutline $doc)
        $out = [System.Text.StringBuilder]::new()
        Add-WordOutline -Out $out -Count $count -Heads $heads -Pages $Pages -Converted $isPdf
        $got = Get-WordText -Doc $doc -Pages $Pages -Count $count
        Add-WordText -Out $out -Got $got
        if ($isPdf) { Assert-PdfConverted $got.Head }
        $scope = @()
        if ($Pages.Count) { $scope = $got.Bounds }
        return @{ Text = $out.ToString(); Visual = (Measure-WordVisual -Doc $doc -Bounds $scope); Pages = $count
                  Empty = (Test-TextEmpty -Text $got.Body); Converted = $isPdf }
    } finally {
        Close-OwnedDocument $session    # SaveChanges=$false — 원본을 절대 안 고친다
    }
}

function Read-WordOutline {
    <# 워드 · PDF 문서 하나의 구조 한 장을 내는 걸음을 엮는다 — (PDF 면 안내창 값 확인) 열기 → 쪽 수 → 머리말 → 목차 짓기 → 온 글 받기
       (글로 짓지 않는다 — 날글 막기 · 비었나에만 쓴다) → (PDF 면 날글 막기) → 비었나 · 글 밖 셈 → 닫기. 받는 것: -App -LiteralPath.
       내는 것: @{ Text = 목차; Visual; Pages; Empty; Converted } #>
    param($App, [string]$LiteralPath)
    $isPdf = Test-PdfPath -LiteralPath $LiteralPath
    if ($isPdf) { Assert-WordPdfQuiet $App }
    $session = Open-ReadOnlyWord -App $App -LiteralPath $LiteralPath
    $doc = $session.Document
    try {
        $count = Get-WordPageCount -Doc $doc
        $out = [System.Text.StringBuilder]::new()
        Add-WordOutline -Out $out -Count $count -Heads @(Get-WordOutline $doc) -Converted $isPdf
        $got = Get-WordBody -Doc $doc
        if ($isPdf) { Assert-PdfConverted $got.Head }
        return @{ Text = $out.ToString(); Visual = (Measure-WordVisual -Doc $doc); Pages = $count; Empty = (Test-TextEmpty -Text $got.Body)
                  Converted = $isPdf }
    } finally {
        Close-OwnedDocument $session
    }
}
