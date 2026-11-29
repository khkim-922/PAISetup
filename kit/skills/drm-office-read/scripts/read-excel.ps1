<#
    drm-office-read 의 엑셀 읽기 — 구조 묻기 · 고른 시트 확인 · 시트 안 범위 풀기 · 칸 몫 나누기 · 값 받기(칸마다의 꼴 · 읽을 글은 칸마다
    저장된 서식까지)와, 그것을 짓기와 엮는 갈래마다의 읽기 손(읽을 글 · 구조 한 장 · 셈할 자료)을 든다. 글 밖 셈은 고른 시트의 것이다.
    바깥은 열린 통합문서 하나다. 실어도 아무것도 안 돈다. 싣개 office-read.ps1 이 싣는다.
#>

function Get-ExcelSheetExtent {
    <# 시트의 실제 자료 범위 — 값 · 수식이 든 마지막 행 · 열을 엑셀의 찾기(뒤에서 · 값으로)로 묻는다. 사용 영역(UsedRange)을 안 쓰는 까닭 —
       서식 · 지운 칸이 시트 끝까지 끌려 있으면 사용 영역이 자료의 수천 배가 되어, 그 값을 받고 칸마다 도는 데 몇 분이 든다.
       내는 것: @{ Rows; Cols; Address } — 빈 시트는 Rows · Cols 가 0. 범위는 A1 에서 마지막 행 · 열까지다(앞쪽 빈 줄도 든다) #>
    param($Sheet)
    $lastRow = 0; $lastCol = 0
    try {
        $after = $Sheet.Cells.Item(1, 1)
        $r = $Sheet.Cells.Find('*', $after, $XL_LOOK_IN_FORMULAS, $XL_LOOK_AT_PART, $XL_BY_ROWS, $XL_PREVIOUS)
        $c = $Sheet.Cells.Find('*', $after, $XL_LOOK_IN_FORMULAS, $XL_LOOK_AT_PART, $XL_BY_COLUMNS, $XL_PREVIOUS)
        if ($r) { $lastRow = [int]$r.Row }
        if ($c) { $lastCol = [int]$c.Column }
    } catch { }
    $address = ''
    if ($lastRow -gt 0 -and $lastCol -gt 0) { $address = $Sheet.Range($Sheet.Cells.Item(1, 1), $Sheet.Cells.Item($lastRow, $lastCol)).Address($false, $false) }
    return @{ Rows = $lastRow; Cols = $lastCol; Address = $address }
}

function Test-ExcelGridSheet {
    <# 칸이 있는 시트인가 — 시트의 칸 모음(Cells)이 있나를 묻는다. 시트째 차트는 그 속성이 없어 빈 값이 온다. 조회(시트)
       ⚠ 칸 모음의 수(Cells.Count)로 가르지 않는다 — 칸 시트에서는 그 수가 Int32 를 넘어 빈 값이 오고, 차트 시트에서는 빈 값의 Count 가
       0 이라 어느 쪽도 지지 않는다 #>
    param($Sheet)
    try { return ($null -ne $Sheet.Cells) } catch { return $false }
}

function Get-ExcelStructure {
    <# 시트마다 이름 · 칸 시트인가 · 실제 자료 범위 · 숨김을 묻는다 — 값은 안 받는다(시트 수만큼의 짧은 물음이다). 조회(통합문서).
       내는 것: 시트마다 [pscustomobject]@{ Sheet; Name; Grid; Rows; Cols; Address; Hidden; Take = 0; State; Row0 = 1; Col0 = 1; Range = '';
       Slices } — Take 는 칸 몫 나누기가, State 는 Set-SheetStates 가, Slices(그 시트의 범위 조각)는 New-RangeSlices 가 채운다. 받는 자리는
       Row0 · Col0 에서 Take 행 · Cols 열이다(시트 통째는 A1 부터) #>
    param($Book)
    foreach ($sheet in $Book.Sheets) {
        $grid = Test-ExcelGridSheet $sheet
        $ext = if ($grid) { Get-ExcelSheetExtent $sheet } else { @{ Rows = 0; Cols = 0; Address = '' } }
        New-ExcelReadItem -Sheet $sheet -Name ([string]$sheet.Name) -Grid $grid -Rows $ext.Rows -Cols $ext.Cols -Address $ext.Address `
                          -Hidden (Test-ExcelSheetHidden $sheet)
    }
}

function New-ExcelReadItem {
    <# 받을 몫을 짓는 한 칸 — 시트 하나나 그 안의 범위 조각 하나의 꼴(시트 통째는 Row0 · Col0 이 1 이고 Range 가 빈 글, 조각은 받는 자리의
       첫 행 · 열과 주소). 그 시트의 범위 조각을 다는 Slices 는 시트에만 있다. 셈 #>
    param($Sheet, [string]$Name, [bool]$Grid, [int]$Rows, [int]$Cols, [string]$Address, [bool]$Hidden, [int]$Row0 = 1, [int]$Col0 = 1,
          [string]$Range = '')
    # ⚠ if 식으로 받지 않는다 — 빈 목록은 출력에서 풀려 $null 이 된다
    $slices = $null
    if (-not $Range) { $slices = [System.Collections.Generic.List[object]]::new() }
    [pscustomobject]@{ Sheet = $Sheet; Name = $Name; Grid = $Grid; Rows = $Rows; Cols = $Cols; Address = $Address; Hidden = $Hidden
                       Take = 0; State = ''; Row0 = $Row0; Col0 = $Col0; Range = $Range; Slices = $slices }
}

function Get-PickedSheetNames {
    <# 고름이 이름으로 댄 시트 — -Sheets 의 이름과 범위 고름의 시트 이름. 셈 #>
    param([string[]]$Sheets = @(), $Ranges = @())
    @($Sheets) + @($Ranges | ForEach-Object { $_.Sheet }) | Where-Object { $_ }
}

function Get-RangeOverlap {
    <# 주소 하나를 시트에서 엑셀에게 풀게 하고 그 시트의 자료 범위($Extent)와 겹치는 자리를 묻는다 — 행만 · 열만 · 넘친 주소가 다 자료 안으로
       잘린다. 엑셀이 못 읽는 주소 · 덩이가 여럿인 주소 · 겹침 없음이면 고름 글($Text)을 대며 던진다. 조회(시트).
       내는 것: @{ Row0; Col0; Rows; Cols; Address } #>
    param($Sheet, [string]$Address, [string]$Extent, [string]$Text)
    try { $want = $Sheet.Range($Address) } catch { throw ($RANGE_BAD -f $Text) }
    if ([int]$want.Areas.Count -gt 1) { throw ($RANGE_AREAS -f $Text) }
    $cut = $Sheet.Application.Intersect($want, $Sheet.Range($Extent))
    if ($null -eq $cut) { throw ($RANGE_OUTSIDE -f $Text, $Extent) }
    return @{ Row0 = [int]$cut.Row; Col0 = [int]$cut.Column; Rows = [int]$cut.Rows.Count; Cols = [int]$cut.Columns.Count
              Address = [string]$cut.Address($false, $false) }
}

function Assert-RangeSheetHasCells {
    <# 범위를 고른 시트에 칸이 있나 — 시트의 읽히는 상태(Get-SheetReadState)가 차트 시트 · 비었다면 고름 글을 대며 던진다. 셈 #>
    param($Sheet, [string]$Text)
    switch (Get-SheetReadState $Sheet) {
        'Chart' { throw ($RANGE_CHART -f $Text) }
        'Empty' { throw ($RANGE_EMPTY -f $Text) }
    }
}

function New-RangeSlices {
    <# 범위 고름마다 그 시트의 자료와 겹친 자리(Get-RangeOverlap)를 받을 조각(New-ExcelReadItem)으로 지어 고른 차례대로 낸다 — 칸 없는
       시트면 던진다(Assert-RangeSheetHasCells). 조회(시트) #>
    param($Plan, $Ranges = @())
    foreach ($pick in @($Ranges)) {
        $sheet = $Plan | Where-Object { $_.Name -eq $pick.Sheet } | Select-Object -First 1
        Assert-RangeSheetHasCells -Sheet $sheet -Text $pick.Text
        $cut = Get-RangeOverlap -Sheet $sheet.Sheet -Address $pick.Address -Extent $sheet.Address -Text $pick.Text
        New-ExcelReadItem -Sheet $sheet.Sheet -Name $sheet.Name -Grid $true -Rows $cut.Rows -Cols $cut.Cols -Address $sheet.Address `
                          -Hidden $sheet.Hidden -Row0 $cut.Row0 -Col0 $cut.Col0 -Range $cut.Address
    }
}

function Join-SheetSlices {
    <# 범위 조각마다 그 시트(이름이 같은 구조 한 장의 칸)의 Slices 에 단다 — 목차가 시트 줄에 그 시트의 범위를 이르게. 셈 #>
    param($Plan, $Slices = @())
    foreach ($slice in @($Slices)) { ($Plan | Where-Object { $_.Name -eq $slice.Name } | Select-Object -First 1).Slices.Add($slice) }
}

function Assert-SheetsExist {
    <# 고른 시트 이름이 구조 한 장에 다 있는지 보고, 없으면 있는 이름을 대며 던진다 — 고름이 비면 볼 것이 없다. 셈 #>
    param($Plan, [string[]]$Sheets = @())
    if (-not $Sheets.Count) { return }
    $names = @($Plan | ForEach-Object { $_.Name })
    $missing = @($Sheets | Where-Object { $names -notcontains $_ })
    if ($missing.Count) { throw ($XL_NO_SUCH_SHEET -f ($missing -join ', '), ($names -join ', ')) }
}

function Select-WholeSheets {
    <# 통째로 받을 칸 시트 — 값이 든 칸 시트 가운데 -Sheets 로 고른 것. -Sheets 없이 범위만 골랐으면 없고, 아무것도 안 골랐으면 전부다. 셈 #>
    param($Plan, [string[]]$Sheets = @(), $Ranges = @())
    if (-not $Sheets.Count -and @($Ranges).Count) { return }
    $Plan | Where-Object { $_.Grid -and $_.Rows -gt 0 -and (Test-Picked -Picked $Sheets -Item $_.Name) }
}

function Set-ExcelShares {
    <# 칸 한도를 작은 것부터 나눠 받을 시트 · 범위 조각마다 받을 행 수(Take)를 정한다 — 넘친 것도 앞 $XL_PEEK_ROWS 행은 받는다. 셈.
       작은 것부터인 까닭 — 큰 시트 하나가 앞에 섰다고 뒤의 작은 시트들이 못 읽히지 않게. $MaxCells 0 은 한도 없음이다
       ⚠ 남은 몫은 [long] 끼리만 견준다 — 한도 없음의 남은 몫은 [long] 의 끝값이라, Max 에 [int] 0 을 섞으면 PowerShell 이 Int32 겹을
       골라 그 값을 못 바꾸고 진다 #>
    param($Items, [int]$MaxCells)
    $left = if ($MaxCells -gt 0) { [long]$MaxCells } else { [long]::MaxValue }
    foreach ($p in @($Items | Sort-Object { [long]$_.Rows * $_.Cols })) {
        $fit = [long][Math]::Floor($left / $p.Cols)
        $p.Take = [int][Math]::Min([long]$p.Rows, [Math]::Max([long]$XL_PEEK_ROWS, $fit))
        $left = [Math]::Max([long]0, $left - [long]$p.Take * $p.Cols)
    }
}

function Set-PeekShares {
    <# 구조 한 장의 몫 — 받을 시트마다 앞 $Rows 행(시트가 그보다 짧으면 다)을 받을 행 수(Take)로 둔다. 셈 #>
    param($Items, [int]$Rows)
    foreach ($p in @($Items)) { $p.Take = [int][Math]::Min($p.Rows, $Rows) }
}

function Get-SheetReadState {
    <# 시트 · 범위 조각 하나가 이 부름에서 어떻게 읽히나를 이름으로 — Chart(칸 없는 시트) · Empty · Ranged(통째로는 안 받고 범위 조각만)
       · NotPicked · Part(앞 행만) · Whole. 셈 #>
    param($Sheet)
    if (-not $Sheet.Grid) { return 'Chart' }
    if ($Sheet.Rows -eq 0) { return 'Empty' }
    if ($Sheet.Take -eq 0 -and $Sheet.Slices -and $Sheet.Slices.Count) { return 'Ranged' }
    if ($Sheet.Take -eq 0) { return 'NotPicked' }
    if ($Sheet.Take -lt $Sheet.Rows) { return 'Part' }
    return 'Whole'
}

function Set-SheetStates {
    <# 칸 몫을 나눈 뒤 시트마다 읽히는 상태(Get-SheetReadState)를 한 번 셈해 구조 한 장의 State 에 둔다 — 목차 · 시트 글 · 셈이 그 이름만
       본다. 셈 #>
    param($Plan)
    foreach ($p in $Plan) { $p.State = Get-SheetReadState $p }
}

function Get-PartialSheetCount {
    <# 앞 행만 받는 시트의 수. 셈 #>
    param($Plan)
    return @($Plan | Where-Object { $_.State -eq 'Part' }).Count
}

function Select-SheetsToRead {
    <# 값을 받을 시트 — 받을 행이 있는(다 · 앞 행만) 시트를 구조 한 장의 차례로. 셈 #>
    param($Plan)
    $Plan | Where-Object { $_.State -in 'Part', 'Whole' }
}

function Get-ExcelValues {
    <# 시트의 ($Row0, $Col0) 에서 $Rows 행 · $Cols 열 범위 값을 칸마다의 꼴로 한 번에 받고(Get-ExcelTypedValues) 칸마다 저장된 서식을 한 번에
       붙인다(Get-ExcelCellFormats) — 값이 없으면 $null. 조회(시트). 칸마다 COM 을 넘으면 칸 수만큼 프로세스를 오가므로 둘 다 범위째 한 번이다.
       내는 것: @{ Values = object[,]; Formats = 서식 코드들(겹친 것은 한 번); FormatAt = int[,](칸마다 Formats 의 자리); Rows; Cols } #>
    param($Sheet, [int]$Rows, [int]$Cols, [int]$Row0 = 1, [int]$Col0 = 1)
    $range = Get-ExcelBlock -Sheet $Sheet -Rows $Rows -Cols $Cols -Row0 $Row0 -Col0 $Col0
    $got = Get-ExcelTypedValues -Range $range
    if ($got.Empty) { return $null }
    $formats = Get-ExcelCellFormats -Range $range -Rows $Rows -Cols $Cols
    return @{ Values = $got.Grid; Formats = $formats.Codes; FormatAt = $formats.At; Rows = $Rows; Cols = $Cols }
}

function Get-ExcelCellFormats {
    <# 범위의 칸마다 저장된 서식 코드를 한 번에 받는다 — XML 스프레드시트 덩이(Value(xlRangeValueXMLSpreadsheet))를 풀어(ConvertFrom-CellFormatXml).
       Range.NumberFormat 을 안 쓰는 까닭은 references/DESIGN.md 「칸 서식」. 조회(범위). 내는 것: ConvertFrom-CellFormatXml 의 꼴 #>
    param($Range, [int]$Rows, [int]$Cols)
    # Value 는 인자 있는 속성이라 속성 받기로 부른다(Get-ExcelTypedValues 와 같다). 덩이를 못 받거나 못 풀면 칸마다 서식 없음(값 그대로)으로
    # 읽기를 잇는다 — 서식은 수 칸의 꼴만 고르는 것이라 그것 때문에 시트 글을 통째로 잃지 않는다
    try {
        $xml = [string][System.__ComObject].InvokeMember('Value', [Reflection.BindingFlags]::GetProperty, $null, $Range, @($XL_RANGE_VALUE_XMLSS))
        return (ConvertFrom-CellFormatXml -Xml $xml -Rows $Rows -Cols $Cols)
    } catch {
        return @{ Codes = @(''); At = (New-Object 'int[,]' $Rows, $Cols) }
    }
}

function ConvertFrom-CellFormatXml {
    <# XML 스프레드시트 덩이를 칸마다의 서식 코드로 푼다 — 스타일마다의 서식(내장 서식의 이름은 $XL_NAMED_FORMAT 의 대표 코드로), 행 · 칸의
       자리는 ss:Index 가 건너뛴 빈 칸 · 행의 ss:Span 이 이은 빈 행을 세고 가로 병합(ss:MergeAcross)이 다음 칸을 민다. 칸에 스타일이 없으면 그
       행의 것, 그것도 없으면 그 열(Column)의 것, 다 없으면 Default 스타일의 서식이다. 칸 고리는
       인라인 C#(DrmRead.CellFormats — 부를 때 한 번 짓는다)이 돈다. 셈. 내는 것: @{ Codes = 서식 코드들(0 번은 Default 의 것); At = int[,] } #>
    param([string]$Xml, [int]$Rows, [int]$Cols)
    Initialize-CellFormatReader
    $read = [DrmRead.CellFormats]::Read($Xml, $Rows, $Cols)
    $codes = @(foreach ($code in [string[]]$read[0]) { if ($XL_NAMED_FORMAT.ContainsKey($code)) { $XL_NAMED_FORMAT[$code] } else { $code } })
    return @{ Codes = $codes; At = $read[1] }
}

function Initialize-CellFormatReader {
    <# XML 스프레드시트의 칸 서식을 푸는 C# 형(DrmRead.CellFormats)을 짓는다 — 이미 있으면 안 짓는다(한 프로세스에서 여러 번 부르는 쪽이 있다).
       Read(xml, 행 수, 열 수) → object[]{ string[] 서식 코드들(0 번은 Default 스타일의 것 · 겹친 것은 한 번), int[,] 칸마다 그 자리 }.
       형 짓기(이 프로세스 안) #>
    if ('DrmRead.CellFormats' -as [type]) { return }
    Add-Type -ReferencedAssemblies System.Xml -TypeDefinition @'
using System;
using System.Collections.Generic;
using System.IO;
using System.Xml;
namespace DrmRead {
public static class CellFormats {
    const string SS = "urn:schemas-microsoft-com:office:spreadsheet";

    static int Seat(List<string> codes, string code) {
        int at = codes.IndexOf(code);
        if (at < 0) { codes.Add(code); at = codes.Count - 1; }
        return at;
    }

    static int Number(XmlReader r, string name, int fallback) {
        string s = r.GetAttribute(name, SS);
        int n;
        return (s != null && int.TryParse(s, out n)) ? n : fallback;
    }

    public static object[] Read(string xml, int rows, int cols) {
        var styleCode = new Dictionary<string, string>();
        var codes = new List<string>();
        var at = new int[rows, cols];
        var colStyle = new string[cols];       // 열마다의 스타일(Column) — 칸 · 행에 스타일이 없을 때 쓴다
        var cells = new List<int[]>();          // 행 · 열 · (스타일은 아래 sids)
        var sids = new List<string>();
        string style = null, rowStyle = null;
        int ri = 0, ci = 0, rowSpan = 0, colAt = 0;
        // 글 칸의 제어 글자(&#1; · &#11;)가 덩이에 들 수 있다 — 글자 검사를 끈다(읽는 것은 스타일 · 자리의 속성뿐이다)
        var settings = new XmlReaderSettings { DtdProcessing = DtdProcessing.Ignore, IgnoreWhitespace = true, CheckCharacters = false };
        using (var r = XmlReader.Create(new StringReader(xml), settings)) {
            while (r.Read()) {
                if (r.NodeType != XmlNodeType.Element || r.NamespaceURI != SS) continue;
                switch (r.LocalName) {
                    case "Style":
                        style = r.GetAttribute("ID", SS);
                        if (style != null && !styleCode.ContainsKey(style)) styleCode[style] = "";
                        break;
                    case "NumberFormat":
                        if (style != null) styleCode[style] = r.GetAttribute("Format", SS) ?? "";
                        break;
                    case "Column": {
                        colAt = Number(r, "Index", colAt + 1);
                        int span = Number(r, "Span", 0);
                        string sid = r.GetAttribute("StyleID", SS);
                        for (int k = colAt; k <= colAt + span; k++) if (sid != null && k >= 1 && k <= cols) colStyle[k - 1] = sid;
                        colAt += span;
                        break;
                    }
                    case "Row":
                        ri = Number(r, "Index", ri + 1 + rowSpan);   // 앞 행의 Span 은 그만큼 같은 빈 행이 이어진 것이다
                        rowSpan = Number(r, "Span", 0);
                        rowStyle = r.GetAttribute("StyleID", SS);
                        ci = 0;
                        break;
                    case "Cell": {
                        ci = Number(r, "Index", ci + 1);
                        string sid = r.GetAttribute("StyleID", SS) ?? rowStyle ?? (ci >= 1 && ci <= cols ? colStyle[ci - 1] : null);
                        if (sid != null && ri >= 1 && ri <= rows && ci >= 1 && ci <= cols) { cells.Add(new int[] { ri - 1, ci - 1 }); sids.Add(sid); }
                        ci += Number(r, "MergeAcross", 0);
                        break;
                    }
                }
            }
        }
        string fallback;
        if (!styleCode.TryGetValue("Default", out fallback)) fallback = "";
        Seat(codes, fallback);
        for (int i = 0; i < cells.Count; i++) {
            string code;
            if (!styleCode.TryGetValue(sids[i], out code)) code = fallback;
            at[cells[i][0], cells[i][1]] = Seat(codes, code);
        }
        return new object[] { codes.ToArray(), at };
    }
}
}
'@
}

function Get-ExcelDataValues {
    <# 시트의 ($Row0, $Col0) 에서 $Rows 행 · $Cols 열 범위 값을 칸마다의 꼴로 한 번에 받는다(Get-ExcelTypedValues) — 빈 칸 하나짜리도 2 차원
       열이다. 조회(시트). 내는 것: @{ Values = object[,]; Range = 받은 범위의 A1 주소 } #>
    param($Sheet, [int]$Rows, [int]$Cols, [int]$Row0 = 1, [int]$Col0 = 1)
    $range = Get-ExcelBlock -Sheet $Sheet -Rows $Rows -Cols $Cols -Row0 $Row0 -Col0 $Col0
    return @{ Values = (Get-ExcelTypedValues -Range $range).Grid; Range = [string]$range.Address($false, $false) }
}

function Get-ExcelTypedValues {
    <# 범위 값을 칸마다의 꼴로 한 번에(Value(xlRangeValueDefault)) 받는다 — 엑셀이 칸마다 제 서식대로 날짜 칸은 날짜(DateTime), 통화 칸은
       십진수로 준다. 「이 칸이 날짜인가」는 이 답 한 자리다(읽을 글 · 셈할 자료가 다 이것으로 받는다). 조회(범위).
       내는 것: @{ Grid = object[,](칸 하나짜리도 2 차원); Empty = 칸 하나짜리 범위가 빈 칸인가 } #>
    param($Range)
    # Value 는 인자 있는 속성이라 PowerShell 5.1 의 COM 꾸러미가 인자를 못 넘긴다 — 속성 받기로 부른다
    $vals = [System.__ComObject].InvokeMember('Value', [Reflection.BindingFlags]::GetProperty, $null, $Range, @($XL_RANGE_VALUE_DEFAULT))
    return @{ Grid = (ConvertTo-ValueGrid $vals); Empty = ($null -eq $vals) }
}

function Get-ExcelBlock {
    <# 시트의 ($Row0, $Col0) 에서 $Rows 행 · $Cols 열의 범위 개체 — 값은 안 받는다. 조회(시트)
       ⚠ 쉼표로 감싸 낸다 — 범위 개체는 칸 모음이라 그대로 내면 PowerShell 이 칸마다 풀어 낸다 #>
    param($Sheet, [int]$Rows, [int]$Cols, [int]$Row0 = 1, [int]$Col0 = 1)
    return , $Sheet.Range($Sheet.Cells.Item($Row0, $Col0), $Sheet.Cells.Item($Row0 + $Rows - 1, $Col0 + $Cols - 1))
}

function ConvertTo-ValueGrid {
    <# 범위 값 받기의 답을 2 차원 열로 — 칸 하나짜리 범위는 엑셀이 낱값으로 주므로 1 × 1 열에 담는다. 셈 #>
    param($Values)
    if ($Values -is [Array]) { return , $Values }
    $one = New-Object 'object[,]' 1, 1
    $one[0, 0] = $Values
    return , $one
}

function Get-ExcelReadData {
    <# 받을 시트 · 조각마다 값을 칸마다의 꼴로 받는다(Get-ExcelDataValues) — 받을 차례대로. 내는 것: 받은 것마다 @{ Name; Range; Values } #>
    param($Read)
    foreach ($p in @($Read)) {
        $got = Get-ExcelDataValues -Sheet $p.Sheet -Rows $p.Take -Cols $p.Cols -Row0 $p.Row0 -Col0 $p.Col0
        @{ Name = $p.Name; Range = $got.Range; Values = $got.Values }
    }
}

function Get-ExcelReadPlan {
    <# 엑셀 한 부름의 받을 몫을 짓는 걸음을 엮는다 — 구조 묻기 → 고른 시트 확인 → 범위 조각 → 통째로 받을 시트와 조각의 칸 몫 나누기 →
       조각을 그 시트에 달기 → 상태 → 받을 차례 · 다 못 읽은 수. 받는 것: -Book [-Sheets] [-Ranges 범위 고름(ConvertTo-RangeList)] [-MaxCells]. 내는 것:
       @{ Plan = 시트마다(구조 한 장); Read = 값을 받을 시트 · 조각(시트 차례 뒤 고른 차례); Partial = 앞 행만 받는 수 } #>
    param($Book, [string[]]$Sheets = @(), $Ranges = @(), [int]$MaxCells)
    $plan = @(Get-ExcelStructure -Book $Book)
    Assert-SheetsExist -Plan $plan -Sheets @(Get-PickedSheetNames -Sheets $Sheets -Ranges $Ranges)
    $slices = @(New-RangeSlices -Plan $plan -Ranges $Ranges)
    Join-SheetSlices -Plan $plan -Slices $slices
    Set-ExcelShares -Items (@(Select-WholeSheets -Plan $plan -Sheets $Sheets -Ranges $Ranges) + $slices) -MaxCells $MaxCells
    $all = @($plan) + $slices
    Set-SheetStates -Plan $all
    return @{ Plan = $plan; Read = @(Select-SheetsToRead -Plan $all); Partial = (Get-PartialSheetCount -Plan $all) }
}

function Get-ExcelPeekPlan {
    <# 구조 한 장의 받을 몫을 짓는 걸음을 엮는다 — 구조 묻기 → 값이 든 칸 시트마다 앞 $XL_OUTLINE_ROWS 행 → 시트 상태 → 받을 차례.
       내는 것: @{ Plan; Read } #>
    param($Book)
    $plan = @(Get-ExcelStructure -Book $Book)
    Set-PeekShares -Items @(Select-WholeSheets -Plan $plan) -Rows $XL_OUTLINE_ROWS
    Set-SheetStates -Plan $plan
    return @{ Plan = $plan; Read = @(Select-SheetsToRead -Plan $plan) }
}

function Add-ExcelReadText {
    <# 받을 시트마다 값을 받아(Get-ExcelValues) 시트 글로 짓는다(Add-ExcelSheetText) — 받을 차례대로 #>
    param([System.Text.StringBuilder]$Out, $Read)
    foreach ($p in @($Read)) {
        Add-ExcelSheetText -Out $Out -Sheet $p -Got (Get-ExcelValues -Sheet $p.Sheet -Rows $p.Take -Cols $p.Cols -Row0 $p.Row0 -Col0 $p.Col0)
    }
}

function Read-WithExcel {
    <# 엑셀 문서 하나를 읽는 걸음을 엮는다 — 열기 → 받을 몫 → 목차 짓기 → 시트마다 값 받기와 글 짓기 → 글 밖 셈 → 닫기.
       받는 것: -App -LiteralPath [-Sheets 읽을 시트 이름 — 비면 전부 · 없는 이름이면 있는 이름을 대며 던진다] [-Ranges 시트 안 범위
       고름 — -Sheets 없이 주면 그 범위만] [-MaxCells 한 부름에 값을 받는 칸 수의 한도 — 0 이면 한도 없음]. 내는 것: @{ Text; Visual;
       Partial = 다 못 읽은 시트 · 범위 수; Sheets = 시트 수 } #>
    param($App, [string]$LiteralPath, [string[]]$Sheets = @(), $Ranges = @(), [int]$MaxCells = $XL_READ_CELLS_MAX)
    $session = Open-ReadOnlyBook -App $App -LiteralPath $LiteralPath
    $book = $session.Document
    try {
        $read = Get-ExcelReadPlan -Book $book -Sheets $Sheets -Ranges $Ranges -MaxCells $MaxCells
        $out = [System.Text.StringBuilder]::new()
        Add-ExcelOutline -Out $out -Plan $read.Plan -Partial $read.Partial -MaxCells $MaxCells
        Add-ExcelReadText -Out $out -Read $read.Read
        $visual = Measure-ExcelVisual $book -Sheets @(Get-PickedSheetNames -Sheets $Sheets -Ranges $Ranges)
        return @{ Text = $out.ToString(); Visual = $visual; Partial = $read.Partial; Sheets = $read.Plan.Count }
    } finally {
        Close-OwnedDocument $session
    }
}

function Read-ExcelData {
    <# 엑셀 문서 하나의 셈할 자료를 받는 걸음을 엮는다 — 열기 → 받을 몫(칸 한도 없이 — 고른 것을 다) → 목차 짓기(그 부름의 글은 목차뿐이다)
       → 시트 · 조각마다 값을 칸마다의 꼴로 받기 → 자료 글 짓기 → 글 밖 셈 → 닫기. 칸마다 읽을 글을 짓지 않는다 — 칸 한도는 그 글의 값을
       막는 것이라 자료에는 안 선다(앞만 받은 자료는 다 받은 것처럼 보여 합이 조용히 틀린다). 받는 것: -App -LiteralPath [-Sheets] [-Ranges].
       내는 것: @{ Text = 목차; Visual; Partial = 0; Sheets; Data = 자료 글(ConvertTo-DataJson) } #>
    param($App, [string]$LiteralPath, [string[]]$Sheets = @(), $Ranges = @())
    $session = Open-ReadOnlyBook -App $App -LiteralPath $LiteralPath
    $book = $session.Document
    try {
        $read = Get-ExcelReadPlan -Book $book -Sheets $Sheets -Ranges $Ranges -MaxCells $XL_CELLS_NO_LIMIT
        $out = [System.Text.StringBuilder]::new()
        Add-ExcelOutline -Out $out -Plan $read.Plan -Partial $read.Partial -MaxCells $XL_CELLS_NO_LIMIT
        $data = ConvertTo-DataJson -Sheets @(Get-ExcelReadData -Read $read.Read)
        $visual = Measure-ExcelVisual $book -Sheets @(Get-PickedSheetNames -Sheets $Sheets -Ranges $Ranges)
        return @{ Text = $out.ToString(); Visual = $visual; Partial = $read.Partial; Sheets = $read.Plan.Count; Data = $data }
    } finally {
        Close-OwnedDocument $session
    }
}

function Read-ExcelOutline {
    <# 엑셀 문서 하나의 구조 한 장을 내는 걸음을 엮는다 — 열기 → 구조와 시트마다 앞 몇 행의 몫 → 목차 짓기 → 안내 → 시트마다 앞 행의 글
       → 글 밖 셈 → 닫기. 시트 크기와 무관한 칸만 받는다. 받는 것: -App -LiteralPath. 내는 것: @{ Text; Visual; Partial = 0; Sheets } #>
    param($App, [string]$LiteralPath)
    $session = Open-ReadOnlyBook -App $App -LiteralPath $LiteralPath
    $book = $session.Document
    try {
        $peek = Get-ExcelPeekPlan -Book $book
        $out = [System.Text.StringBuilder]::new()
        Add-ExcelOutline -Out $out -Plan $peek.Plan -Partial 0 -MaxCells 0
        Add-ExcelOutlineNote -Out $out -Rows $XL_OUTLINE_ROWS
        Add-ExcelReadText -Out $out -Read $peek.Read
        return @{ Text = $out.ToString(); Visual = (Measure-ExcelVisual $book); Partial = 0; Sheets = $peek.Plan.Count }
    } finally {
        Close-OwnedDocument $session
    }
}
