<#
    drm-office-read 워드 표 자리 — 읽은 글의 「## 표 목록」 번호와 표 격자의 자리(행 · 열)를 열린 워드 문서의 표 · 칸으로 푼다. 입히는 손의
    워드 표 행 더하기(rows) · 칸 쓰기(cell)가 함께 싣는다. 홀로 실린다 — 함수와 값만 들고, 앞 조각에서 읽는 이름이 없다.

    약속 — 표 번호 N 은 통째 읽기의 표 목록 번호이고 Document.Tables(N) 이다(본문의 겉 표를 문서 차례로 — 글상자 · 머리글 · 다른 표 안의 표는
    안 센다). 쪽을 골라 읽은(-Pages) 번호는 고른 쪽 안의 차례라 이 번호와 다르다 — 이 조각은 그것을 못 가려, 자리 글(Format-WordTableWhere)이
    표 앞 글을 되울려 다른 표가 골린 것이 보이게 한다. 행은 표의 첫 행(머리 행)부터 1, 열은 표 격자의 열(합친 칸의 덮인 자리도 한 열)이다 —
    읽은 글의 격자와 같다.
    짜임(머리 반복 · 합친 칸 · 칸 안의 표 · 내용 컨트롤 · 필드 · 그림)은 표 범위의 WordOpenXML 에서 읽는다 — COM 은 세로로 합친 칸이 든 표의
    행(Rows.Item)을 못 집고, 가로로 합친 칸이 든 행에서는 Cell(r, c) 의 c 가 격자 열이 아니라 그 행의 칸 차례다.
#>

$WORD_TABLE_LEAD_SHOWN = 30          # 자리 글에 되울리는 표 앞 글의 글자 수 — 넘으면 「…」
$WORD_TABLE_LEAD_LOOK = 8            # 표 앞 글을 찾아 거슬러 보는 문단 수 — 그 안에 글 있는 문단이 없으면 첫 행이 대신 선다
$WORD_TABLE_FIRST_ROW = '(첫 행) '   # 앞 글이 없을 때 첫 행 글 앞에 붙이는 말
$WD_PARAGRAPH_UNIT = 4               # Range.Previous 의 단위 — 문단(wdParagraph)
$WD_WITHIN_TABLE = 12                # Range.Information — 표 안인가(wdWithInTable)
$W_MAIN = 'http://schemas.openxmlformats.org/wordprocessingml/2006/main'
$W_OFF = @('0', 'false', 'off')      # 켜고 끄는 속성의 「끔」 값

# ── 표 고르기 ─────────────────────────────────────────────────────────────────────────

function Resolve-WordTable($Document, [int]$Number) {
    <# 표 목록 번호 → @{ Table; Number; Lead(표 앞 글 — Get-WordTableLead) }, 없는 번호면 그 까닭(글자) #>
    $count = [int]$Document.Tables.Count
    if ($count -eq 0) { return "이 문서에 표가 없다(표 $Number)" }
    if ($Number -lt 1 -or $Number -gt $count) {
        return "표 $Number 이 없다 — 이 문서의 표는 1 ~ $count 이다. 쪽을 골라 읽은(-Pages) 표 번호는 고른 쪽 안의 차례라 다르다 — 통째로 읽은 표 목록의 번호를 준다"
    }
    $table = $Document.Tables.Item($Number)
    return @{ Table = $table; Number = $Number; Lead = (Get-WordTableLead $Document $table) }
}

function Get-WordTableRevisionRefusal($Table, [string]$Head) {
    <# 표(``Head`` — Format-WordTableWhere 의 자리 글)에 남은 수정(변경 내용 추적)이 있으면 까닭(글자), 없으면 $null — 고침이 수정에 섞여 이미 들었나 ·
       되돌림이 어긋난다 #>
    if ([int]$Table.Range.Revisions.Count) { return "$Head 에 남은 수정(변경 내용 추적)이 있다 — 사람이 수정을 받아들이거나 거부한 뒤 다시 부른다" }
    return $null
}

function Get-WordTableLead($Document, $Table) {
    <# 표 앞 글 — 표 바로 앞에서 거슬러 처음 글 있는 문단(표 안 문단에 닿으면 멈춘다), 없으면 「(첫 행) 칸 · 칸」. 자리 글에 되울릴 만큼만 #>
    $at = [int]$Table.Range.Start
    $lead = ''
    if ($at -gt 0) {
        $p = $Document.Range($at - 1, $at - 1).Paragraphs.Item(1).Range
        for ($k = 0; $k -lt $WORD_TABLE_LEAD_LOOK -and $null -ne $p; $k++) {
            if ([bool]$p.Information($WD_WITHIN_TABLE)) { break }
            $text = (([string]$p.Text) -replace '\s+', ' ').Trim()
            if ($text) { $lead = $text; break }
            $p = $p.Previous($WD_PARAGRAPH_UNIT, 1)
        }
    }
    if (-not $lead) {
        $first = @((Get-WordTableShape $Table).Rows[0].Cells | ForEach-Object { $_.Text } | Where-Object { $_ })
        $lead = $WORD_TABLE_FIRST_ROW + ($first -join ' · ')
    }
    if ($lead.Length -gt $WORD_TABLE_LEAD_SHOWN) { $lead = $lead.Substring(0, $WORD_TABLE_LEAD_SHOWN).TrimEnd() + '…' }
    return $lead
}

function Format-WordTableWhere($Picked) {
    <# 자리 글의 표 머리 — 「표 N(앞 글 「…」)」. ``Picked`` 는 Resolve-WordTable 의 답 #>
    return "표 $($Picked.Number)(앞 글 「$($Picked.Lead)」)"
}

# ── 표의 짜임 — WordOpenXML ──────────────────────────────────────────────────────────────

function Get-WordTableShape($Table) {
    <# 표 하나의 짜임 — @{ Rows(행마다 @{ Header; Cells(칸마다 @{ Col(격자 첫 열 · 1 부터); Span; VMerge('restart' · 'continue' · 빈 글);
       Text; Busy(칸에 든 것 — '표' · '내용 컨트롤' · '필드' · '그림') }) }); Columns(격자 열 수); Wide(가로로 합친 칸이 있나) }. 표 범위의
       WordOpenXML 에서 읽는다 — 그 표에 바로 든 행만(내용 컨트롤 · 사용자 XML 감싸개 안 포함, 칸 안의 표는 안 센다) #>
    $xml = [xml]([string]$Table.Range.WordOpenXML)
    $ns = New-Object System.Xml.XmlNamespaceManager $xml.NameTable
    $ns.AddNamespace('w', $W_MAIN)
    $tbl = $xml.SelectSingleNode('//w:body/w:tbl', $ns)
    if ($null -eq $tbl) { throw '표의 짜임(WordOpenXML)을 못 읽었다' }
    $rows = New-Object System.Collections.ArrayList
    $wide = $false
    $widest = 0
    foreach ($tr in @(Get-WordXmlChildren $tbl 'tr')) {
        $header = $tr.SelectSingleNode('w:trPr/w:tblHeader', $ns)
        $col = 1 + (Get-WordXmlNumber $tr.SelectSingleNode('w:trPr/w:gridBefore', $ns) 0)
        $cells = New-Object System.Collections.ArrayList
        foreach ($tc in @(Get-WordXmlChildren $tr 'tc')) {
            $span = Get-WordXmlNumber $tc.SelectSingleNode('w:tcPr/w:gridSpan', $ns) 1
            if ($span -gt 1 -or $null -ne $tc.SelectSingleNode('w:tcPr/w:hMerge', $ns)) { $wide = $true }
            $v = $tc.SelectSingleNode('w:tcPr/w:vMerge', $ns)
            $vmerge = if ($null -eq $v) { '' } elseif ($v.GetAttribute('val', $W_MAIN) -eq 'restart') { 'restart' } else { 'continue' }
            $busy = @()
            if ($tc.SelectSingleNode('.//w:tbl', $ns)) { $busy += '표' }
            if ($tc.SelectSingleNode('.//w:sdt', $ns)) { $busy += '내용 컨트롤' }
            if ($tc.SelectSingleNode('.//w:fldChar | .//w:fldSimple', $ns)) { $busy += '필드' }
            if ($tc.SelectSingleNode('.//w:drawing | .//w:pict | .//w:object', $ns)) { $busy += '그림' }
            $text = (@($tc.SelectNodes('.//w:t', $ns) | ForEach-Object { $_.InnerText }) -join '').Trim()
            [void]$cells.Add(@{ Col = $col; Span = $span; VMerge = $vmerge; Text = $text; Busy = $busy })
            $col += $span
        }
        $widest = [Math]::Max($widest, $col - 1)
        [void]$rows.Add(@{ Header = ($null -ne $header -and $W_OFF -notcontains $header.GetAttribute('val', $W_MAIN)); Cells = $cells })
    }
    $grid = @($tbl.SelectNodes('w:tblGrid/w:gridCol', $ns)).Count
    return @{ Rows = $rows; Columns = [Math]::Max($grid, $widest); Wide = $wide }
}

function Get-WordXmlChildren($Node, [string]$Name) {
    <# 요소의 바로 아래 ``Name``(w: 이름) 요소들 — 감싸개(내용 컨트롤 · 사용자 XML)는 들어가 보고, 다른 표 · 속성 요소는 안 들어간다 #>
    foreach ($child in @($Node.ChildNodes)) {
        if ($child.NamespaceURI -ne $W_MAIN) { continue }
        if ($child.LocalName -eq $Name) { $child; continue }
        if ('tbl', 'tblPr', 'tblGrid', 'trPr', 'tcPr', 'tblPrEx', 'p' -contains $child.LocalName) { continue }
        Get-WordXmlChildren $child $Name
    }
}

function Get-WordXmlNumber($Node, [int]$Default) {
    <# w:val 수 속성 — 요소가 없거나 수가 아니면 ``Default`` #>
    if ($null -eq $Node) { return $Default }
    $n = 0
    if ([int]::TryParse($Node.GetAttribute('val', $W_MAIN), [ref]$n)) { return $n }
    return $Default
}

# ── 칸 · 행 ──────────────────────────────────────────────────────────────────────────

function Find-WordShapeCell($Shape, [int]$Row, [int]$Col) {
    <# 짜임(``Shape``)의 ``Row`` 행에서 격자 열 ``Col`` 을 덮는 칸 — @{ Cell(짜임의 칸); Index(그 행의 칸 차례 · 1 부터 — COM Cell 의 열);
       Covered(합친 칸의 첫 열이 아니다) }, 그 열에 칸이 없으면 $null #>
    $cells = $Shape.Rows[$Row - 1].Cells
    for ($k = 0; $k -lt $cells.Count; $k++) {
        $c = $cells[$k]
        if ($Col -ge $c.Col -and $Col -lt $c.Col + $c.Span) { return @{ Cell = $c; Index = $k + 1; Covered = ($Col -ne $c.Col) } }
    }
    return $null
}

function Resolve-WordCell($Table, $Shape, [int]$Row, [int]$Col) {
    <# 격자 자리(행 ``Row`` · 열 ``Col``)의 칸 — @{ Cell(COM 칸); Shape(짜임의 칸) }, 못 쓰는 자리면 그 까닭(글자). 범위 밖 · 가로로 합친 칸의
       덮인 자리 · 세로로 합친 칸의 덮인 자리(합친 칸의 첫 행을 댄다)를 가린다 #>
    $rows = $Shape.Rows.Count
    if ($Row -lt 1 -or $Row -gt $rows) { return "$Row 행이 없다 — 이 표는 1 ~ $rows 행이다(머리 행이 1)" }
    if ($Col -lt 1 -or $Col -gt $Shape.Columns) { return "$Col 열이 없다 — 이 표는 1 ~ $($Shape.Columns) 열이다" }
    $hit = Find-WordShapeCell $Shape $Row $Col
    if ($null -eq $hit) { return "$Row 행에는 $Col 열 자리에 칸이 없다(그 행이 짧다)" }
    if ($hit.Covered) { return "$Row 행 $Col 열은 왼쪽 칸과 합친 칸의 덮인 자리다 — 합친 칸의 첫 열 $($hit.Cell.Col) 을 준다" }
    if ($hit.Cell.VMerge -eq 'continue') {
        $top = $Row
        while ($top -gt 1) {
            $up = Find-WordShapeCell $Shape ($top - 1) $Col
            $top--
            if ($null -eq $up -or $up.Cell.VMerge -ne 'continue') { break }
        }
        return "$Row 행 $Col 열은 위 칸과 합친 칸의 덮인 자리다 — 합친 칸의 첫 행 $top 을 준다"
    }
    return @{ Cell = $Table.Cell($Row, $hit.Index); Shape = $hit.Cell }
}

function Get-WordRowRange($Document, $Table, [int]$Row, [int]$Cells) {
    <# ``Row`` 행 통째의 범위(행 끝 표지까지) — 행의 첫 칸 시작부터 끝 칸(``Cells`` 째) 끝 다음까지. 세로로 합친 칸이 든 표는 Rows.Item 이
       던져 칸으로 집는다(그 행의 첫 칸 · 끝 칸이 덮인 자리가 아니어야 한다 — 부르는 쪽이 가린다) #>
    $start = [int]$Table.Cell($Row, 1).Range.Start
    $end = [int]$Table.Cell($Row, $Cells).Range.End
    return $Document.Range($start, $end + 1)
}

function Get-WordFieldPlace($Document, $Field) {
    <# 필드가 선 자리의 말 — 표 안이면 「표 N R 행」(N 은 겉 표의 표 목록 번호), 밖이면 「본문」 #>
    $code = $Field.Code
    if (-not [bool]$code.Information($WD_WITHIN_TABLE)) { return '본문' }
    $at = [int]$code.Start
    $n = 0
    foreach ($t in @($Document.Tables)) {
        $n++
        if ($at -ge [int]$t.Range.Start -and $at -lt [int]$t.Range.End) { return "표 $n $([int]$code.Cells.Item(1).RowIndex) 행" }
    }
    return '표 안'
}

function Get-WordCellText($Cell) {
    <# 칸의 글 — 끝의 칸 표지(CR · BEL)를 뗀 것. 칸 안 문단 경계는 CR 로 남는다 #>
    return ([string]$Cell.Range.Text) -replace "\r?\a$", ''
}

function ConvertTo-WordCellText($Value) {
    <# 칸에 쓸 값 → 글. 수는 문화에 안 매인 꼴(1500 · 1.5), 글은 줄바꿈을 문단 끝(CR)으로, null 은 빈 글 #>
    if ($null -eq $Value) { return '' }
    if ($Value -is [string]) { return ($Value -replace "`r?`n", "`r") }
    return ([System.Convert]::ToString($Value, [System.Globalization.CultureInfo]::InvariantCulture))
}

function Set-WordCellText($Cell, [string]$Text) {
    <# 칸의 글을 통째로 바꾼다 — 칸 표지 앞까지를 새 글로. 새 글은 그 칸 첫 글자의 꼴을 입는다(빈 칸이면 칸 문단의 꼴) #>
    $range = $Cell.Range
    [void]$range.MoveEnd(1, -1)
    $range.Text = $Text
}
