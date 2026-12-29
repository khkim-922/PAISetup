<#
    덱의 목차와 장 글(자리 꼬리표 · 표 줄 · 차트 표 · 장마다 끝에 붙는 발표자 노트), 워드 구조 한 장의 목차, 스캔본 판독 글을 AI 가 읽을 글로 적는 꼴을 정한다 — 워드 · 엑셀의 본문은 벗긴 파일에서 `plain_text` 가 짓는다. 바깥이 없어 앱 없이 돈다. 실어도
    아무것도 안 돈다. 싣개 office-read.ps1 이 싣는다. 글은 부르는 쪽의 StringBuilder 에 줄로 더한다 — 줄 끝은 AppendLine 의 것이다. 어떤 꼴이 어떤 쓰임에 맞나는 여기서 안 가른다 — 무엇을 받아 어느 꼴로 볼지는 모델이 부름으로
    정한다.
#>

# 목차 · 표의 칸 글에 든 | 를 \| 로 적는다 — 칸을 가르지 않게. 말
function Format-OutlineCell([string]$Value) { $Value.Replace('|', '\|') }

function Format-PptBreaks([string]$Text, [string]$With) {
    <# 파워포인트 글의 문단 끝 · 문단 안 줄 나눔($PPT_BREAKS)을 -With 로 바꾼다 — 줄 하나에 담는 자리(목차 · 표 칸 · 노트)와 줄을 살리는
       자리(글 도형)가 바꿀 글만 다르다. 말 #>
    foreach ($b in $PPT_BREAKS) { $Text = $Text.Replace($b, $With) }
    return $Text
}

function Format-HeadText([string]$Text) {
    <# 목차 한 줄에 싣는 머리말 — $WORD_HEAD_CHARS 자를 넘으면 앞머리와 「…」. 개요 수준이 선 긴 본문 문단(번호 매긴 문단 따위)도 머리말로
       걸린다. 말 #>
    if ($Text.Length -gt $WORD_HEAD_CHARS) { return $Text.Substring(0, $WORD_HEAD_CHARS) + '…' }
    return $Text
}

function Add-WordOutline {
    <# 워드 구조 한 장(쪽 수 · 머리말)을 「## 목차」 표(쪽 · 머리말 — 수준만큼 들여 쓴다)로 짓는다 — 머리말이 없으면 쪽으로 고르라는 줄.
       -Converted(PDF 를 워드가 변환해 연 판)면 쪽 수에 그 꼬리표와, 쪽 번호가 PDF 자신의 것과 어긋날 수 있다는 줄을 단다. 말 #>
    param([System.Text.StringBuilder]$Out, [int]$Count, $Heads, [int[]]$Pages = @(), [bool]$Converted = $false)
    $picked = if ($Pages.Count) { " · 고른 쪽 $($Pages -join ', ')" } else { '' }
    $tag = if ($Converted) { " $PDF_PAGES_TAG" } else { '' }
    [void]$Out.AppendLine("$OUTLINE_HEAD — 쪽 $Count 쪽$tag · 머리말 $($Heads.Count)$picked")
    if ($Converted) { [void]$Out.AppendLine("($PDF_PAGES_NOTE)") }
    if ($Heads.Count) {
        [void]$Out.AppendLine('| 쪽 | 머리말 |')
        [void]$Out.AppendLine('|---|---|')
        foreach ($h in $Heads) { [void]$Out.AppendLine("| $($h.Page) | $('　' * ($h.Level - 1))$(Format-OutlineCell (Format-HeadText $h.Text)) |") }
    } else {
        [void]$Out.AppendLine("(머리말이 없다 — 개요 수준이 선 문단이 없는 문서다. 쪽으로 고른다)")
    }
    [void]$Out.AppendLine('')
}

function Add-ScanText {
    <# 판독한 쪽들(@{ Page; Text; Shot; Notes })을 「## 목차」 한 줄 · 판독 글이라는 줄과 쪽마다 「### 쪽 N」 · 그 쪽 그림의 이름 · 받다 난 경고 · 판독 글로 잇는다.
       쪽 번호는 PDF 자신의 쪽이다(Acrobat 이 그 쪽을 그렸다). 그림 이름은 폴더 없이 적는다 — 폴더는 부름의 끝 줄이 이른다. 말 #>
    param([System.Text.StringBuilder]$Out, $Parts, [int[]]$Pages)
    [void]$Out.AppendLine("$OUTLINE_HEAD — 판독 쪽 $($Pages -join ', ')")
    [void]$Out.AppendLine("($SCAN_NOTE)")
    [void]$Out.AppendLine('')
    foreach ($part in $Parts) {
        [void]$Out.AppendLine("${PART_HEAD}쪽 $($part.Page)")
        [void]$Out.AppendLine(($SCAN_SHOT_LINE -f $part.Shot))
        foreach ($note in @($part.Notes | Where-Object { $_ })) { [void]$Out.AppendLine(($SCAN_NOTE_LINE -f $note)) }
        if ($part.Text) { [void]$Out.AppendLine($part.Text) }
    }
}

function Add-PptOutline {
    <# 파워포인트 구조 한 장(장 번호 · 제목)을 「## 목차」 표(장 · 제목 · 읽은 것)로 짓는다 — 제목 안 줄 나눔은 빈칸으로, 숨긴 장은 꼬리표를 단다. -TitlesOnly 면
       장 글을 안 받은 부름이라 읽은 것이 「제목만」이다. 말 #>
    param([System.Text.StringBuilder]$Out, [int]$Count, $Titles, [int[]]$Slides = @(), [switch]$TitlesOnly)
    [void]$Out.AppendLine("$OUTLINE_HEAD — 장 $Count 장")
    [void]$Out.AppendLine('| 장 | 제목 | 읽은 것 |')
    [void]$Out.AppendLine('|---|---|---|')
    foreach ($t in $Titles) {
        $title = Format-PptBreaks $t.Title ' '
        $state = if ($TitlesOnly) { '제목만' } elseif (Test-Picked -Picked $Slides -Item $t.Index) { '읽음' } else { '안 고름' }
        $hidden = if ($t.Hidden) { $PPT_HIDDEN_TAG } else { '' }
        [void]$Out.AppendLine("| $($t.Index) | $(Format-OutlineCell $title.Trim())$hidden | $state |")
    }
    [void]$Out.AppendLine('')
}

function Format-PptChartTitle([string]$Title) {
    <# 차트 제목을 차트 줄 꼬리 「 · 제목」 꼴로 — 제목이 없으면 빈 글. 말 #>
    if ($Title) { return " · $(Format-OutlineCell $Title)" }
    return ''
}

function Format-PptChartRows {
    <# 받은 차트 값(Get-PptChartData)을 표 줄로 — 머리 줄은 항목(가로축 · 첫 계열의 것), 줄마다 계열 이름과 값. 산점도 · 거품에서 X 가 첫
       계열과 다른 계열은 그 X 를 값 줄 바로 위에 따로 적는다 — 안 적으면 값이 남의 X 에 붙는다. 거품이면 크기를 안 실었다고 끝에 이른다. 말 #>
    param($Data)
    $rows = @()
    $rows += '| 계열 | ' + (($Data.Cats | ForEach-Object { Format-OutlineCell ([string]$_) }) -join ' | ') + ' |'
    $rows += '|---|' + ('---|' * [Math]::Max(1, $Data.Cats.Count))
    $shared = @($Data.Cats | ForEach-Object { [string]$_ }) -join "`n"
    foreach ($s in $Data.Series) {
        if ($null -ne $s.X -and (@($s.X | ForEach-Object { [string]$_ }) -join "`n") -cne $shared) {
            $rows += "| $(Format-OutlineCell ($PPT_SERIES_X -f $s.Name)) | " + (@($s.X | ForEach-Object { Format-OutlineCell ([string]$_) }) -join ' | ') + ' |'
        }
        $cells = $s.Values | ForEach-Object { if ($_ -is [double]) { $_.ToString('R', $INV) } else { [string]$_ } }
        $rows += "| $(Format-OutlineCell $s.Name) | " + ($cells -join ' | ') + ' |'
    }
    if ($Data.Bubble) { $rows += $PPT_BUBBLE_NOTE }
    return $rows
}

function Add-PptSlidesText {
    <# 받은 장들(Get-PptSlideContent)을 글로 짓는다 — 자리 꼬리표 설명 한 줄(표 · 줄이 나뉜 노트가 들었으면 그 줄의 설명도) 뒤 장마다 「### 장 N」(숨긴 장은 꼬리표를 단다), 항목마다 [위 · 왼] 꼬리표를 앞세운
       글 줄 · 표(「[위 · 왼] 표 K」 — K 는 그 장의 표를 자리 차례로 센 번호 · 행마다 한 줄, 칸이 다 빈 행도 · 끝까지 못 읽은 표는 진 자리
       한 줄) · 차트 줄, 끝에 노트 줄. 값을 못 꺼낸 차트(ChartNoValues)는 줄을 안 세운다(글 밖에 센다). 말 #>
    param([System.Text.StringBuilder]$Out, $Slides)
    [void]$Out.AppendLine($PPT_SEAT_LEGEND)
    if (@($Slides | ForEach-Object { $_.Items } | Where-Object { $_.Kind -eq 'Table' }).Count) { [void]$Out.AppendLine(($PPT_TABLE_LEGEND -f $CELL_BREAK)) }
    if (@($Slides | Where-Object { (Format-PptBreaks $_.Notes $PPT_NOTES_BREAK) -ne $_.Notes }).Count) { [void]$Out.AppendLine(($PPT_NOTES_LEGEND -f $PPT_NOTES_TAG, $PPT_NOTES_BREAK)) }
    foreach ($slide in $Slides) {
        [void]$Out.AppendLine("${PART_HEAD}장 $($slide.Index)$(if ($slide.Hidden) { $PPT_HIDDEN_TAG })")
        $tableNo = 0
        foreach ($item in $slide.Items) {
            $tag = $PPT_SEAT_TAG -f $item.Top, $item.Left
            switch ($item.Kind) {
                'Text' {
                    [void]$Out.AppendLine("$tag $(Format-PptBreaks $item.Text ([Environment]::NewLine))")
                }
                'Table' {
                    $tableNo++
                    [void]$Out.AppendLine(($PPT_TABLE_HEAD -f $tag, $tableNo))
                    foreach ($row in $item.Rows) {
                        $rowCells = @(foreach ($cell in $row) { Format-OutlineCell (Format-PptBreaks $cell $CELL_BREAK) })
                        [void]$Out.AppendLine('| ' + ($rowCells -join ' | ') + ' |')
                    }
                    if ($item.Cut) { [void]$Out.AppendLine(($PPT_TABLE_CUT -f $item.Cut.Row, $item.Cut.Col, $item.Cut.Reason)) }
                }
                'Chart' {
                    [void]$Out.AppendLine("$tag 차트$(Format-PptChartTitle $item.Data.Title)")
                    foreach ($row in (Format-PptChartRows $item.Data)) { [void]$Out.AppendLine($row) }
                }
            }
        }
        $notes = Format-PptBreaks $slide.Notes $PPT_NOTES_BREAK
        if ($notes) { [void]$Out.AppendLine("$PPT_NOTES_TAG $notes") }
    }
}
