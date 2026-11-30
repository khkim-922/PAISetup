<#
    drm-office-read 의 짓기 — 받은 값을 읽을 글(「## 목차」 표와 꼴마다의 본문)과 셈할 자료(JSON)로 짓는 조각을 든다. 바깥이 없어 앱 없이
    돈다. 실어도 아무것도 안 돈다(셈할 자료의 C# 형은 그 자료를 부를 때 짓는다). 싣개 office-read.ps1 이 싣는다. 글은 부르는 쪽의
    StringBuilder 에 줄로 더한다 — 줄 끝은 AppendLine 의 것이다. 어떤 꼴이 어떤 쓰임에 맞나는 여기서 안 가른다 — 무엇을 받아 어느 꼴로
    볼지는 모델이 부름으로 정한다.
#>

# 목차 · 표의 칸 글에 든 | 를 \| 로 적는다 — 칸을 가르지 않게. 말
function Format-OutlineCell([string]$Value) { $Value.Replace('|', '\|') }

function Get-Decimals([string]$Fmt) {
    <# 서식 글의 소수 자리 수(첫 「.0…」 의 0 수, 없으면 0). 셈 #>
    if ($Fmt -match '\.(0+)') { return $Matches[1].Length }
    return 0
}

function Get-CellFormatKind {
    <# 칸의 서식 코드 하나를 칸 글의 갈래와 소수 자리로 가른다 — 셈. 내는 것: @{ Kind; Decimals }.
       Kind 는 Date · DateTime · Time · Percent · Thousands · Fixed · Raw 다 — 수 칸은 시각 · 백분율 · 천 단위 · 고정 소수만 되살리고
       나머지는 값 그대로 쓴다. Date · DateTime 은 칸이 날짜인가를 가르지 않는다(그것은 받은 값이 이른다) — 날짜 칸의 글 꼴만 고른다
       (`.Text` 를 안 쓰는 까닭은 references/DESIGN.md). 따옴표 글 · 역빗금 뒤 글자 · [$-412] 꼴은 서식의 뜻이 아니라 걷고 본다.
       빌린 규격 — mail-secretary `secretary/office_read.ps1` 의 `Format-Cell`(9f9cf9b). 손으로 따라간다 #>
    param([string]$Fmt)
    $f = ($Fmt -replace '"[^"]*"', '' -replace '\\.', '' -replace '\[[^\]]*\]', '').ToLower()
    $kind = if ($f -match '[yd]') { if ($f -match 'h') { 'DateTime' } else { 'Date' } }
            elseif ($f -match 'h' -and $f -match ':') { 'Time' }
            elseif ($f -match '%') { 'Percent' }
            elseif ($f -match '#,##0') { 'Thousands' }
            elseif ($f -match '^0\.0+$') { 'Fixed' }
            else { 'Raw' }
    return @{ Kind = $kind; Decimals = (Get-Decimals $f) }
}

function Format-DateCell {
    <# 날짜 칸 하나를 날짜 글로 — 열의 갈래가 Date 면 「yyyy-MM-dd」, DateTime 이면 「yyyy-MM-dd HH:mm」, 그 밖은 시각이 0 이면 날짜만 · 아니면
       둘 다. 말 #>
    param([DateTime]$Value, [string]$Kind)
    $shape = switch ($Kind) {
        'Date' { 'yyyy-MM-dd' }
        'DateTime' { 'yyyy-MM-dd HH:mm' }
        default { if ($Value.TimeOfDay.Ticks -eq 0) { 'yyyy-MM-dd' } else { 'yyyy-MM-dd HH:mm' } }
    }
    return $Value.ToString($shape, $INV)
}

function Format-CellText {
    <# 칸마다의 꼴로 받은 값 한 칸(Get-ExcelTypedValues)을 사람이 읽는 글로 쓴다 — 빈 칸은 빈 글, 오류 칸은 오류 이름, 날짜 칸(엑셀이 날짜로
       준 칸)은 날짜 글(열의 갈래가 날짜면 날짜만 · 날짜와 시각이면 둘 다, 그 밖의 열이면 시각이 0 일 때 날짜만), 수(십진수 포함)는 그 열의
       갈래(Get-CellFormatKind)의 시각 · 백분율 · 천 단위 · 고정 소수로, 그 밖은 그대로(글 안 줄 나눔만 $CELL_BREAK). 날짜가 아닌 칸은 날짜 꼴
       열에 있어도 날짜로 안 바꾼다.
       오류 칸 표는 sejuone-cloud/pgpt-one-click-connect `office-com-read/scripts/read-office.ps1`(2ef0ddb3f65c)에서 빌렸다. 말 #>
    param($Value, $Kind)
    if ($null -eq $Value) { return '' }
    if ($Value -is [DateTime]) { return Format-DateCell -Value $Value -Kind $Kind.Kind }
    if ($Value -is [int]) { $e = $XL_ERROR_TEXT[$Value]; if ($e) { return $e } }
    if ($Value -is [decimal]) { $Value = [double]$Value }
    # 칸 안 줄 나눔은 $CELL_BREAK — 그대로 두면 표 줄 하나가 두 줄로 갈려 뒤 칸이 다음 행으로 읽힌다(워드 · 파워포인트 표와 같은 표기)
    if ($Value -isnot [double]) { return ([string]$Value -replace "\r\n|\r|\n", $CELL_BREAK) }
    $places = $Kind.Decimals
    switch ($Kind.Kind) {
        'Time'      { try { return [DateTime]::FromOADate($Value).ToString('HH:mm', $INV) } catch { return $Value.ToString('R', $INV) } }
        'Percent'   { return ($Value * 100).ToString('F' + $places, $INV) + '%' }
        'Thousands' { return $Value.ToString('N' + $places, $INV) }
        'Fixed'     { return $Value.ToString('F' + $places, $INV) }
    }
    return $Value.ToString('R', $INV)
}

function Format-SliceWord($Slice) {
    <# 목차의 읽은 것 칸에 싣는 범위 조각 하나 — 받는 자리의 주소, 앞 행만 받으면 「주소 앞 N 행만」. 말 #>
    if ($Slice.State -eq 'Part') { return "$($Slice.Range) 앞 $($Slice.Take) 행만" }
    return $Slice.Range
}

function Add-ExcelOutline {
    <# 엑셀 구조 한 장을 「## 목차」 표(번호 · 시트 · 범위 · 행 × 열 · 읽은 것)로 짓고, 다 못 읽은 시트가 있으면 그 안내를 붙인다. 말 #>
    param([System.Text.StringBuilder]$Out, $Plan, [int]$Partial, [int]$MaxCells)
    [void]$Out.AppendLine("$OUTLINE_HEAD — 시트 $($Plan.Count) 장 (범위는 값 · 수식이 든 칸까지다 — 서식만 든 빈 칸은 안 센다)")
    [void]$Out.AppendLine('| # | 시트 | 범위 | 행 × 열 | 읽은 것 |')
    [void]$Out.AppendLine('|---|---|---|---|---|')
    $i = 0
    foreach ($p in $Plan) {
        $i++
        $label = (Format-OutlineCell $p.Name) + $(if ($p.Hidden) { ' (숨김)' } else { '' })
        $state = switch ($p.State) {
            'Chart' { '차트 시트' } 'Empty' { '비었다' } 'NotPicked' { '안 고름' } 'Part' { "앞 $($p.Take) 행만" }
            'Ranged' { '범위 ' + ((@($p.Slices) | ForEach-Object { Format-SliceWord $_ }) -join ', ') } default { '다 읽음' }
        }
        [void]$Out.AppendLine("| $i | $label | $($p.Address) | $($p.Rows) × $($p.Cols) | $state |")
    }
    if ($Partial) {
        [void]$Out.AppendLine('')
        [void]$Out.AppendLine(($XL_PARTIAL_NOTE -f $Partial, $MaxCells))
    }
}

function Add-ExcelOutlineNote {
    <# 구조 한 장의 엑셀 안내 한 줄 — 시트마다 앞 몇 행만 실었다는 것과 다음 부름의 꼴(-Sheets · -Range · -Json). 말 #>
    param([System.Text.StringBuilder]$Out, [int]$Rows)
    [void]$Out.AppendLine('')
    [void]$Out.AppendLine(($XL_OUTLINE_NOTE -f $Rows))
}

function Add-ExcelSheetText {
    <# 시트 · 범위 조각 하나의 머리 「### 시트: 이름」(조각이면 「 · 범위 주소」)과 받은 값의 줄을 짓는다 — 칸마다 그 칸의 서식 갈래로 쓰고, 행을
       표 줄 하나로 묶고, 잇단 같은 줄은 한 줄과 그 수로 접는다. 받은 값이 없으면 머리만 선다. 말 #>
    param([System.Text.StringBuilder]$Out, $Sheet, $Got)
    $where = if ($Sheet.Range) { " · 범위 $($Sheet.Range)" } else { '' }
    $note = if ($Sheet.State -eq 'Part') { " (앞 $($Sheet.Take) 행 · 전체 $($Sheet.Rows) 행)" } else { '' }
    [void]$Out.AppendLine('')
    [void]$Out.AppendLine("${PART_HEAD}시트: $($Sheet.Name)$where$note")
    if ($null -eq $Got) { return }
    $vals = $Got.Values
    $rows = $Got.Rows; $cols = $Got.Cols
    $lo1 = $vals.GetLowerBound(0); $lo2 = $vals.GetLowerBound(1)
    $kinds = @(foreach ($fmt in $Got.Formats) { Get-CellFormatKind $fmt })
    $at = $Got.FormatAt
    # 같은 줄이 잇따르면 한 줄과 그 수로 접는다 — 수식을 시트 끝까지 끌어 둔 열은 빈 자료 줄마다 같은 값(0 따위)을 내, 접지 않으면 그
    # 꼬리가 글의 대부분이 된다
    $prev = $null; $repeat = 0
    for ($r = 0; $r -lt $rows; $r++) {
        $cells = New-Object string[] $cols
        for ($k = 0; $k -lt $cols; $k++) { $cells[$k] = Format-CellText -Value $vals[($r + $lo1), ($k + $lo2)] -Kind $kinds[$at[$r, $k]] }
        # 행으로 묶는다 — 셀마다 줄을 끊으면 표라는 것이 사라져 모델이 못 알아본다.
        $row = '| ' + ($cells -join ' | ') + ' |'
        if ($row -ceq $prev) { $repeat++; continue }
        if ($repeat) { [void]$Out.AppendLine(($XL_REPEAT_NOTE -f $repeat)); $repeat = 0 }
        [void]$Out.AppendLine($row)
        $prev = $row
    }
    if ($repeat) { [void]$Out.AppendLine(($XL_REPEAT_NOTE -f $repeat)) }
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

function Format-TableRow([string[]]$Cells) {
    <# 워드 표의 행 하나(칸 글은 표지 글자를 고른 글)를 표 줄 「| 칸 | 칸 |」 로 — 칸 끝의 줄 나눔은 걷고 칸 안 줄 나눔은 $CELL_BREAK(파워포인트
       표 칸과 같은 표기). 말 #>
    $shown = @(foreach ($cell in $Cells) { $cell.TrimEnd("`r", "`n").Replace([Environment]::NewLine, $CELL_BREAK) })
    return '| ' + ($shown -join ' | ') + ' |'
}

function Add-WordText {
    <# 받은 워드 글(Get-WordText)을 쪽마다 「### 쪽 N」 머리와 그 쪽의 것으로 잇는다 — 표 밖 글은 그대로(쪽 끝에서 끊긴 문단도 줄을 맺는다),
       표의 행은 표 줄(Format-TableRow). 온 판도 고른 판도 같은 꼴이다. 말 #>
    param([System.Text.StringBuilder]$Out, $Got)
    foreach ($part in $Got.Parts) {
        [void]$Out.AppendLine("${PART_HEAD}쪽 $($part.Page)")
        foreach ($item in $part.Items) {
            if ($item.Kind -eq 'Row') { [void]$Out.AppendLine((Format-TableRow $item.Cells)); continue }
            if (-not $item.Text) { continue }
            [void]$Out.Append($item.Text)
            if (-not $item.Text.EndsWith("`n")) { [void]$Out.AppendLine() }
        }
    }
}

function Add-ScanText {
    <# 판독한 쪽들(@{ Page; Text; Shot })을 「## 목차」 한 줄 · 판독 글이라는 줄과 쪽마다 「### 쪽 N」 · 그 쪽 그림의 이름 · 판독 글로 잇는다.
       쪽 번호는 PDF 자신의 쪽이다(Acrobat 이 그 쪽을 그렸다). 그림 이름은 폴더 없이 적는다 — 폴더는 부름의 끝 줄이 이른다. 말 #>
    param([System.Text.StringBuilder]$Out, $Parts, [int[]]$Pages)
    [void]$Out.AppendLine("$OUTLINE_HEAD — 판독 쪽 $($Pages -join ', ')")
    [void]$Out.AppendLine("($SCAN_NOTE)")
    [void]$Out.AppendLine('')
    foreach ($part in $Parts) {
        [void]$Out.AppendLine("${PART_HEAD}쪽 $($part.Page)")
        [void]$Out.AppendLine(($SCAN_SHOT_LINE -f $part.Shot))
        if ($part.Text) { [void]$Out.AppendLine($part.Text) }
    }
}

function Add-PptOutline {
    <# 파워포인트 구조 한 장(장 번호 · 제목)을 「## 목차」 표(장 · 제목 · 읽은 것)로 짓는다 — 제목 안 줄 나눔은 빈칸으로. -TitlesOnly 면
       장 글을 안 받은 부름이라 읽은 것이 「제목만」이다. 말 #>
    param([System.Text.StringBuilder]$Out, [int]$Count, $Titles, [int[]]$Slides = @(), [switch]$TitlesOnly)
    [void]$Out.AppendLine("$OUTLINE_HEAD — 장 $Count 장")
    [void]$Out.AppendLine('| 장 | 제목 | 읽은 것 |')
    [void]$Out.AppendLine('|---|---|---|')
    foreach ($t in $Titles) {
        $title = $t.Title
        foreach ($b in $PPT_BREAKS) { $title = $title.Replace($b, ' ') }
        $state = if ($TitlesOnly) { '제목만' } elseif (Test-Picked -Picked $Slides -Item $t.Index) { '읽음' } else { '안 고름' }
        [void]$Out.AppendLine("| $($t.Index) | $(Format-OutlineCell $title.Trim()) | $state |")
    }
    [void]$Out.AppendLine('')
}

function Format-PptChartTitle([string]$Title) {
    <# 차트 제목을 차트 줄 꼬리 「 · 제목」 꼴로 — 제목이 없으면 빈 글. 말 #>
    if ($Title) { return " · $(Format-OutlineCell $Title)" }
    return ''
}

function Format-PptChartRows {
    <# 받은 차트 값(Get-PptChartData)을 표 줄로 — 머리 줄은 항목(가로축), 줄마다 계열 이름과 값. 말 #>
    param($Data)
    $rows = @()
    $rows += '| 계열 | ' + (($Data.Cats | ForEach-Object { Format-OutlineCell ([string]$_) }) -join ' | ') + ' |'
    $rows += '|---|' + ('---|' * [Math]::Max(1, $Data.Cats.Count))
    foreach ($s in $Data.Series) {
        $cells = $s.Values | ForEach-Object { if ($_ -is [double]) { $_.ToString('R', $INV) } else { [string]$_ } }
        $rows += "| $(Format-OutlineCell $s.Name) | " + ($cells -join ' | ') + ' |'
    }
    return $rows
}

function Add-PptSlidesText {
    <# 받은 장들(Get-PptSlideContent)을 글로 짓는다 — 자리 꼬리표 설명 한 줄 뒤 장마다 「### 장 N」, 항목마다 [위 · 왼] 꼬리표를 앞세운
       글 줄 · 표 줄 · 차트 줄, 끝에 노트 줄. 값을 못 꺼낸 차트(ChartNoValues)는 줄을 안 세운다(글 밖에 센다). 말 #>
    param([System.Text.StringBuilder]$Out, $Slides)
    [void]$Out.AppendLine($PPT_SEAT_LEGEND)
    foreach ($slide in $Slides) {
        [void]$Out.AppendLine("${PART_HEAD}장 $($slide.Index)")
        foreach ($item in $slide.Items) {
            $tag = $PPT_SEAT_TAG -f $item.Top, $item.Left
            switch ($item.Kind) {
                'Text' {
                    $text = $item.Text
                    foreach ($b in $PPT_BREAKS) { $text = $text.Replace($b, [Environment]::NewLine) }
                    [void]$Out.AppendLine("$tag $text")
                }
                'Table' {
                    [void]$Out.AppendLine("$tag 표")
                    foreach ($row in $item.Rows) {
                        $rowCells = @(foreach ($cell in $row) { $c = $cell; foreach ($b in $PPT_BREAKS) { $c = $c.Replace($b, $CELL_BREAK) }; $c })
                        [void]$Out.AppendLine('| ' + ($rowCells -join ' | ') + ' |')
                    }
                }
                'Chart' {
                    [void]$Out.AppendLine("$tag 차트$(Format-PptChartTitle $item.Data.Title)")
                    foreach ($row in (Format-PptChartRows $item.Data)) { [void]$Out.AppendLine($row) }
                }
            }
        }
        $notes = $slide.Notes
        foreach ($b in $PPT_BREAKS) { $notes = $notes.Replace($b, ' / ') }
        if ($notes) { [void]$Out.AppendLine("$PPT_NOTES_TAG $notes") }
    }
}

# ── 셈할 자료 — 받은 값(칸마다의 꼴)을 JSON 글로 ─────────────────────────────────────────
# 칸 고리는 인라인 C# 이 돈다 — 파워셸 고리는 칸 수에 비례해 큰 시트에서 수십 초가 들고 C# 은 그 수십 분의 일이다. 형은 셈할 자료를
# 부를 때 한 번 짓는다(실을 때 짓지 않는다 — 셈할 자료를 안 부르는 판이 짓는 값을 안 치른다)

function Initialize-DataShaper {
    <# 셈할 자료의 칸 고리를 도는 C# 형(DrmRead.DataShaper)을 짓는다 — 이미 있으면 안 짓는다(한 프로세스에서 여러 번 부르는 쪽이 있다).
       형이 하는 일: 글 하나를 JSON 글로(Text) · 받은 값 2 차원 열을 행마다 한 줄인 JSON 열로(Rows) — 수는 수, 날짜(DateTime)는 ISO
       글(시각이 0 이면 날짜만 · 날이 엑셀의 0 일이면 시각만 · 그 밖은 둘 다, 초로 반올림), 십진수는 수, 참거짓은 true/false, 정수는
       오류 번호 표에 있으면 오류 이름, 빈 값은 null, 그 밖은 글. 형 짓기(이 프로세스 안) #>
    if ('DrmRead.DataShaper' -as [type]) { return }
    Add-Type -TypeDefinition @'
using System;
using System.Globalization;
using System.Text;
namespace DrmRead {
public static class DataShaper {
    static readonly CultureInfo Inv = CultureInfo.InvariantCulture;
    static readonly DateTime ExcelDayZero = new DateTime(1899, 12, 30);

    public static string Text(string s) {
        var sb = new StringBuilder(s.Length + 2);
        AppendText(sb, s);
        return sb.ToString();
    }

    static void AppendText(StringBuilder sb, string s) {
        sb.Append('"');
        foreach (char c in s) {
            switch (c) {
                case '"': sb.Append("\\\""); break;
                case '\\': sb.Append("\\\\"); break;
                case '\n': sb.Append("\\n"); break;
                case '\r': sb.Append("\\r"); break;
                case '\t': sb.Append("\\t"); break;
                default:
                    if (c < 0x20) sb.Append("\\u").Append(((int)c).ToString("x4", Inv));
                    else sb.Append(c);
                    break;
            }
        }
        sb.Append('"');
    }

    static void AppendDate(StringBuilder sb, DateTime d) {
        long ticks = (d.Ticks + TimeSpan.TicksPerSecond / 2) / TimeSpan.TicksPerSecond * TimeSpan.TicksPerSecond;
        var t = new DateTime(ticks);
        string shape = t.TimeOfDay.Ticks == 0 ? "yyyy-MM-dd" : (t.Date == ExcelDayZero ? "HH:mm:ss" : "yyyy-MM-ddTHH:mm:ss");
        sb.Append('"').Append(t.ToString(shape, Inv)).Append('"');
    }

    static void AppendCell(StringBuilder sb, object x, int[] codes, string[] names) {
        if (x == null) { sb.Append("null"); return; }
        if (x is double) { sb.Append(((double)x).ToString("R", Inv)); return; }
        if (x is DateTime) { AppendDate(sb, (DateTime)x); return; }
        if (x is decimal) { sb.Append(((decimal)x).ToString(Inv)); return; }
        if (x is bool) { sb.Append((bool)x ? "true" : "false"); return; }
        if (x is int) {
            int at = Array.IndexOf(codes, (int)x);
            if (at >= 0) AppendText(sb, names[at]);
            else sb.Append(((int)x).ToString(Inv));
            return;
        }
        AppendText(sb, Convert.ToString(x, Inv));
    }

    public static string Rows(object[,] v, int[] codes, string[] names) {
        int lo1 = v.GetLowerBound(0), lo2 = v.GetLowerBound(1), rows = v.GetLength(0), cols = v.GetLength(1);
        var sb = new StringBuilder("[\n");
        for (int r = 0; r < rows; r++) {
            if (r > 0) sb.Append(",\n");
            sb.Append('[');
            for (int k = 0; k < cols; k++) {
                if (k > 0) sb.Append(',');
                AppendCell(sb, v[r + lo1, k + lo2], codes, names);
            }
            sb.Append(']');
        }
        return sb.Append("\n]").ToString();
    }
}
}
'@
}

function ConvertTo-DataJson {
    <# 받은 값들을 셈할 자료 글 하나로 짓는다 — {"sheets": [{"name": 시트, "range": 받은 범위, "rows": [[칸, …], …]}, …]}. 칸의 꼴은
       Initialize-DataShaper 의 형이 정한다(오류 이름은 $XL_ERROR_TEXT). 받는 것: -Sheets 받은 것마다 @{ Name; Range; Values = object[,] }.
       셈 #>
    param($Sheets)
    Initialize-DataShaper
    $codes = [int[]]@($XL_ERROR_TEXT.Keys)
    $names = [string[]]@(foreach ($code in $codes) { $XL_ERROR_TEXT[$code] })
    $parts = foreach ($s in @($Sheets)) {
        '{"name": ' + [DrmRead.DataShaper]::Text($s.Name) + ', "range": ' + [DrmRead.DataShaper]::Text($s.Range) +
        ', "rows": ' + [DrmRead.DataShaper]::Rows($s.Values, $codes, $names) + '}'
    }
    return '{"sheets": [' + "`n" + (@($parts) -join ",`n") + "`n]}`n"
}
