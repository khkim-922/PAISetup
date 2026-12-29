<#
    워드 · PDF 의 쪽 수, 머리말과 그 쪽, 표가 시작하는 쪽, 글에 못 담긴 그림 · 도형의 수를 열린 워드에 묻고 구조 한 장을 낸다 — 본문 글은 `strip` 이 벗겨 `plain_text` 가 짓는다. 글 밖 세기(Measure-WordVisual — 벗긴
    글에 못 담기는 그림 · 도형 · 메모 · 고친 흔적)도 여기 선다. 워드 · PDF 의 글은 벗기는 손(strip.ps1)이 벗긴 패키지에서 짓는다 — 벗긴 패키지는 쪽을 안 싣는다. 바깥은 열린 워드 문서 하나다(PDF 도 워드가 변환해 연다). 실어도 아무것도
    안 돈다. 싣개 office-read.ps1 이 싣는다.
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

function Get-WordTablePages {
    <# 겉 표(본문의 Document.Tables — 표 · 글상자 안의 표는 안 든다)마다 그 표가 시작하는 쪽 — 문서 차례. 표 첫 자리의 접힌 범위에 쪽을
       묻는다(표 범위 통째에 물으면 끝 쪽이 온다). 쪽 수를 센 뒤라 레이아웃을 다시 안 한다. 못 물으면 빈 열 — 표 목록의 쪽 칸이 「?」 다. 조회(문서) #>
    param($Doc)
    try { return @(foreach ($t in $Doc.Tables) { $at = [int]$t.Range.Start; [int]$Doc.Range($at, $at).Information($WD_PAGE_NUMBER) }) }
    catch { return @() }
}

function Get-WordPageBound {
    <# 쪽 $Page 의 자리 — 그 쪽 첫 자리와 다음 쪽 첫 자리(끝 쪽은 문서 끝). 조회(문서). 내는 것: @{ Page; Start; End } #>
    param($Doc, [int]$Page, [int]$Pages)
    $from = [int]$Doc.GoTo($WD_GOTO_PAGE, $WD_GOTO_ABSOLUTE, $Page).Start
    $to = if ($Page -lt $Pages) { [int]$Doc.GoTo($WD_GOTO_PAGE, $WD_GOTO_ABSOLUTE, $Page + 1).Start } else { [int]$Doc.Content.End }
    # 쪽 수만큼 가지 못하면 GoTo 가 끝 쪽을 다시 준다 — 끝이 처음보다 앞서지 않게 둔다(빈 쪽으로 선다)
    return @{ Page = $Page; Start = $from; End = [Math]::Max($from, $to) }
}

function Format-WordOutlineText {
    <# 읽을 글 맨 위의 목차 — 쪽 수 · 머리말과 그 쪽(사람이 보는 워드 레이아웃의 쪽 — 벗긴 패키지는 쪽을 안 싣는다). 조회(문서) #>
    param($Doc, [int]$Count, [int[]]$Pages = @(), [bool]$Converted)
    $out = [System.Text.StringBuilder]::new()
    Add-WordOutline -Out $out -Count $Count -Heads @(Get-WordOutline $Doc) -Pages $Pages -Converted $Converted
    return $out.ToString()
}

function Read-WordOutline {
    <# 워드 · PDF 문서 하나의 구조 한 장을 내는 걸음을 엮는다 — (PDF 면 안내창 값 확인) 열기(글자 파일로 연 판은 거기서 던진다) → 쪽 수 →
       머리말 → 목차 짓기 → 온 글 받기(글로 짓지 않는다 — 비었나에만 쓴다) → 닫기. 「글 밖」은 안 센다 — 글을 받은 부름의 셈이다.
       받는 것: -App -LiteralPath. 내는 것: @{ Text = 목차; Pages; Empty; Converted } #>
    param($App, [string]$LiteralPath)
    $isPdf = Test-PdfPath -LiteralPath $LiteralPath
    if ($isPdf) { Assert-WordPdfQuiet -App $App -Remedy $WORD_PDF_REMEDY }
    $session = Open-ReadOnlyWord -App $App -LiteralPath $LiteralPath
    $doc = $session.Document
    try {
        $count = Get-WordPageCount -Doc $doc
        $body = [string]$doc.Content.Text
        return @{ Text = (Format-WordOutlineText -Doc $doc -Count $count -Converted $isPdf); Pages = $count; Empty = (Test-TextEmpty -Text $body); Converted = $isPdf }
    } finally {
        Close-OwnedDocument $session
    }
}

function Measure-WordVisual {
    <# 워드 문서의 글 밖 — 벗긴 패키지의 글(pandoc)에 못 담기는 그림 · 도형(차트는 글 안 그림 · 떠 있는 도형으로 세인다 — 그 글에서 표지 없이
       빠진다)과, 그 글이 말없이 빼는 검토 메모 · 고친 흔적(지운 글)의 수. 표 · 수식 · 필드는 그 글에 든다. -Bounds(고른 쪽들의 자리 @{ Start; End })를 주면 그 쪽들의 것만 센다 #>
    param($Doc, $Bounds = @())
    $c = @{}
    # ⚠ 빈 열을 if 식으로 넘기면 $null 이 오고 @($null) 은 한 칸이다 — 빈 칸을 걸러야 「안 골랐다」가 선다
    $Bounds = @($Bounds | Where-Object { $_ })
    if (-not $Bounds.Count) {
        Add-Count $c 'images' { $Doc.InlineShapes.Count }
        Add-Count $c 'shapes' { $Doc.Shapes.Count }
        Add-Count $c 'comments' { $Doc.Comments.Count }
        Add-Count $c 'revisions' { $Doc.Revisions.Count }
        return $c
    }
    foreach ($bound in $Bounds) {
        $range = $Doc.Range($bound.Start, $bound.End)
        Add-Count $c 'images' { $range.InlineShapes.Count }
        Add-Count $c 'shapes' { $range.ShapeRange.Count }
        Add-Count $c 'comments' { $range.Comments.Count }
        Add-Count $c 'revisions' { $range.Revisions.Count }
    }
    return $c
}
