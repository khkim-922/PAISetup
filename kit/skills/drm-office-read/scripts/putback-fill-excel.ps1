<#
    drm-office-read 입히는 손의 범위 붓기(fill · 엑셀) — 평문 통합 문서의 한 범위에서 값 · 수식만 열린 시트의 꾸민 영역에 붓는다. 칸의 꾸밈 ·
    병합 · 입력 규칙 · 조건부 서식과 시트의 차트 · 피벗은 사람이 꾸민 그대로다 — 다달이 자료를 새로 채우는 보고서의 길이다. 셈은 평문 파일에서
    공식 안내로 하고, 이 손은 그 결과를 범위째 붓기만 한다.
    함수와 값만 든다.
    앞에 실릴 조각: putback-ops.ps1 · putback-base.ps1 · office-session.ps1 · excel-extent.ps1 · putback-excel.ps1.

    ops — {"fill": {"sheet": 시트 이름, "area": 꾸민 영역, "from": 평문 파일, "from_sheet": 평문의 시트, "range": 평문의 범위} | null}
      보기: {"sheet": "보고", "area": "B5:G104", "from": "C:/작업/11월.xlsx", "range": "A2:F121"}
      - ``area`` 는 사람이 꾸민 자료 영역(읽은 글의 행 · 열 그대로 — 머리 줄 · 합계 줄은 뺀다), ``range`` 는 평문 시트(``from_sheet`` —
        평문에 시트가 하나뿐이면 안 줘도 된다)의 붓을 범위다. 열 수가 같아야 한다. 범위의 칸마다 영역의 왼쪽 위부터 같은 자리에 붓는다 — 수 ·
        참거짓 · 날짜(수)는 그대로, 빈 칸은 비움, 수식은 자리를 따라 옮고(R1C1 — 범위 안 칸만 읽는 수식만 받는다), 글은 글로 든다. 앱이 수로 읽는 글(「1,500」)은 손대기 전에
        거절한다 — 글로 둘 것은 평문 칸 머리에 「'」 를 붙인다(cells 와 같은 표)
      - 범위가 영역보다 짧으면 남는 영역 행의 값 칸(수식 칸은 둔다)을 비운다 — 지난 판의 행이 남지 않게. 길면 모자란 행만큼 영역 끝 행 앞에
        행을 넣어 영역 안에서 늘린다 — 끝 앞 행을 본보기로 꾸밈 · 병합 · 입력 규칙 · 영역 밖 열의 수식째 본뜨고, 영역을 읽는 합계 · 조건부 서식 ·
        차트 계열이 앱의 행 넣기로 함께 늘어난다. 늘리려면 영역이 두 행 넘어야 한다(한 행 영역은 안에 넣을 자리가 없다)
      - 영역의 수식 칸에 값이나 빈 칸을 부으면 사람이 꾸민 셈이 말없이 지워지므로 손대기 전에 거절한다 — 그 열은 평문 범위에서 빼고 앞뒤로 나눠
        붓거나, 평문에 같은 수식을 지어 붓는다
      - 부은 뒤 셈하는 자리를 잰다(cells 와 같다) — 값이 바뀐 수식 칸과 원본이 부은 행을 품는 피벗을 결과에 싣고, 부은 수식 칸이 오류 값을 내거나
        다른 수식 칸에 새 오류 값이 서거나 부은 칸이 입력 규칙에 어긋나면 넣은 행을 걷고 영역을 옛 값으로 되돌린 뒤 거절한다
      - 다시 부름 — 영역 왼쪽 위부터 범위가 그대로 들었고 남는 영역 행에 값이 없으면 「이미 들었다」로 거절한다(늘린 판을 또 늘리지 않는다)
      - 못 고칠 까닭: 시트 이름 · 영역 · 범위의 꼴 · 열 수가 다르다 · 한 행 영역을 늘려야 한다 · 평문 파일이 없다 ·
        엑셀 꼴이 아니다(문서 없이), 시트가 없다 · 평문 파일을 못 연다 · 평문 시트가 없거나 여럿인데 안 줬다 · 범위가 비었다 · 평문 칸의 오류 값 ·
        앱이 수로 읽는 글 · 범위 밖(다른 시트 · 절대 참조 · 범위 밖 칸)을 읽는 수식 · 수식 칸을 덮는다 · 영역 전체(비울 남는 행까지)에 바탕의 칸
        거절(병합 꼬리 · 범위 밖으로 걸친 병합 · 잠긴 칸 · 필터로 숨은 행 · 배열 수식 · 피벗 · 표 안 수식) · 늘릴 때 시트 보호 · 필터 · 넣을 자리를 가로지르는 병합 · 여러 행 병합의 본보기 · 앱이 행을 못 넣는다(문서 안)
#>

$FILL_ADDRESS = '^([A-Z]{1,3})([1-9][0-9]{0,6}):([A-Z]{1,3})([1-9][0-9]{0,6})$'   # area · range — 「B5:G104」 꼴(대문자로 읽는다)
$FILL_FILE_TERMS = @('부을', '받는다')   # 까닭 글이 붓을 평문 파일을 이르는 말 — (파일 앞, 받는 꼴의 끝)
$FILL_DIGIT = '\d'                       # 수로 읽힐 수 있는 글 — 숫자가 하나도 없는 글은 앱이 수로 안 읽는다
$XL_CELL_TYPE_CONSTANTS = 2              # SpecialCells — 수식이 아닌 값 칸
# 수식의 R1C1 참조 하나 — r · c 는 행 · 열 몫(없으면 통째), ro · co 는 [상대] · 절대 번호 · 빈 글(같은 행 · 열). 함수 이름(ROUND · COUNT) ·
# 이름(Rate)은 바로 뒤의 글자 · 「(」 로 걸러진다
$FILL_R1C1_REF = '(?<![A-Za-z0-9_.\]])(?:(?<r>R(?<ro>\[-?\d+\]|\d+)?)(?<c>C(?<co>\[-?\d+\]|\d+)?)?|(?<c>C(?<co>\[-?\d+\]|\d+)?))(?![A-Za-z0-9_(\[])'

# ── ops — 읽기 · 문서 없이 가리기 ──────────────────────────────────────────────────────────

function ConvertFrom-FillAddress([string]$Address) {
    <# 「B5:G104」 → @{ Top; Left; Bottom; Right; Rows; Cols } — 꼴이 아니거나 끝이 앞보다 앞이면 $null. 셈 #>
    if ($Address -cnotmatch $FILL_ADDRESS) { return $null }
    $number = { param([string]$Letters) $n = 0; foreach ($ch in $Letters.ToCharArray()) { $n = $n * 26 + ([int]$ch - [int][char]'A' + 1) }; $n }
    $box = @{ Left = (& $number $Matches[1]); Top = [int]$Matches[2]; Right = (& $number $Matches[3]); Bottom = [int]$Matches[4] }
    if ($box.Right -lt $box.Left -or $box.Bottom -lt $box.Top) { return $null }
    $box.Rows = $box.Bottom - $box.Top + 1
    $box.Cols = $box.Right - $box.Left + 1
    return $box
}

function Read-FillSpec($Raw) {
    <# ops JSON 의 fill → @{ Fill(@{ Sheet; Area(대문자 글); From(전체 경로); FromSheet; Range(대문자 글) } — 칸이 없으면 $null) }. 꼴은
       Get-FillRefusal 이 가린다 #>
    $Fill = $Raw.fill
    if ($null -eq $Fill) { return @{ Fill = $null } }
    return @{ Fill = @{ Sheet = [string]$Fill.sheet; Area = ([string]$Fill.area).Trim().ToUpperInvariant(); From = (ConvertTo-FullPath $Fill.from)
                        FromSheet = [string]$Fill.from_sheet; Range = ([string]$Fill.range).Trim().ToUpperInvariant() } }
}

function Get-FillRefusal($Ops, [string]$Kind) {
    <# 범위 붓기(``Ops.Fill`` — Read-FillSpec)를 문서 없이 가린 못 할 까닭(글자) — 없으면 $null. 시트 이름 · 영역 · 범위의 꼴과 열 수 · 한 행
       영역을 늘려야 하나 · 평문 파일(있나 · 비었나 · 엑셀 꼴인가)을 본다 #>
    $Fill = $Ops.Fill
    if (-not $Fill.Sheet) { return 'fill 의 sheet(부을 시트 이름)가 비었다' }
    $area = ConvertFrom-FillAddress $Fill.Area
    if ($null -eq $area) { return "fill 의 area 「$($Fill.Area)」 는 꾸민 영역의 범위(B5:G104)가 아니다" }
    $range = ConvertFrom-FillAddress $Fill.Range
    if ($null -eq $range) { return "fill 의 range 「$($Fill.Range)」 는 평문 시트의 범위(A2:F121 — 시트는 from_sheet 로 준다)가 아니다" }
    if ($range.Cols -ne $area.Cols) { return "fill 의 range 는 $($range.Cols) 열인데 area 는 $($area.Cols) 열이다 — 열 수를 맞춰 준다" }
    if ($range.Rows -gt $area.Rows -and $area.Rows -lt 2) {
        return "fill 의 range($($range.Rows) 행)가 한 행 영역보다 길다 — 영역 안에 행을 넣을 자리가 없다. area 를 두 행 넘게(자료 행 전부) 준다"
    }
    if (-not $Fill.From) { return 'fill 의 from(부을 평문 파일)이 비었다' }
    return (Get-PlainFileRefusal @($Fill.From) $FILL_FILE_TERMS $Kind)
}

# ── 손 ──────────────────────────────────────────────────────────────────────────────────

function Invoke-Fill($Application, $Document, $Ops, $Run) {
    <# 바꿀 것 표의 손(계약은 putback-ops.ps1 머리) — 물음 창(행 넣기)을 끈 채 범위를 붓고(Set-FillFromFile) 고친 것 한 줄을 ``Run.Applied`` 에,
       이미 들었으면 ``Run.Already`` 에 더한다 #>
    $done = Invoke-ExcelQuiet $Application { Set-FillFromFile $Application $Document $Ops.Fill $Run.State }
    return (Add-HandAnswer $Run 'fill' $done @{ counted = @($done.Counted); file = $Ops.Fill.From })
}

# ── 칸 내용 — 범위째 읽고 범위째 쓴다 ────────────────────────────────────────────────────────

function Get-BlockRange($Sheet, [int]$Top, [int]$Left, [int]$Rows, [int]$Cols) {
    <# 시트의 네모 범위 — ``Top`` · ``Left`` 에서 ``Rows`` × ``Cols`` #>
    return , $Sheet.Range($Sheet.Cells.Item($Top, $Left), $Sheet.Cells.Item($Top + $Rows - 1, $Left + $Cols - 1))
}

function Read-BlockContent($Range) {
    <# 범위의 칸 내용 — @{ Rows; Cols; Value(Value2 격자 — 1 부터); R1C1(FormulaR1C1 격자); Formula(「행,열」 → 참 — 수식 칸) }. 수식 칸은 R1C1
       글이 「=」 로 서고 값이 그 글과 다른 칸이다. ⚠ 머리 「'」 로 둔 글 「=…」 도 R1C1 이 「=…」 라 값으로 가린다 — 앱의 수식 칸 고르기
       (SpecialCells)는 보호된 시트에서 던져 「수식 없음」과 못 가른다 #>
    $value = Get-CellGrid $Range 'Value2'
    $r1c1 = Get-CellGrid $Range 'FormulaR1C1'
    $rows, $cols = $value.GetLength(0), $value.GetLength(1)
    $formula = @{}
    for ($r = 1; $r -le $rows; $r++) {
        for ($c = 1; $c -le $cols; $c++) {
            $text, $v = $r1c1[$r, $c], $value[$r, $c]
            if ($text -is [string] -and $text.StartsWith('=') -and -not ($v -is [string] -and $v -ceq $text)) { $formula["$r,$c"] = $true }
        }
    }
    return @{ Rows = $rows; Cols = $cols; Value = $value; R1C1 = $r1c1; Formula = $formula }
}

function Get-CellEntry($Content, [int]$R, [int]$C, [bool]$Mark) {
    <# 범위째 쓰는 배열(FormulaR1C1)의 한 칸 — 수식은 R1C1 글(자리를 따라 옮는다), 수 · 참거짓은 그대로, 빈 칸은 빈 값(칸을 비운다), 글은
       ``Mark`` 면 머리 「'」 를 붙인다(앱이 수 · 날짜 · 수식으로 안 바꾸게 — 붓는 판), 아니면 그대로(되돌리는 판 — 앱이 다르게 읽은 칸은
       Restore-TextCells 가 다시 쓴다) #>
    if ($Content.Formula["$R,$C"]) { return $Content.R1C1[$R, $C] }
    $v = $Content.Value[$R, $C]
    if ($Mark -and $v -is [string]) { return $XL_TEXT_MARK + $v }
    return $v
}

function Get-EntryArray($Content, [int]$Rows, [bool]$Mark) {
    <# 칸 내용(``Content`` — Read-BlockContent 꼴)의 앞 ``Rows`` 행을 범위째 쓰는 배열(0 부터 세는 object[,])로 — 칸은 Get-CellEntry #>
    $array = New-Object 'object[,]' $Rows, $Content.Cols
    for ($r = 1; $r -le $Rows; $r++) { for ($c = 1; $c -le $Content.Cols; $c++) { $array[($r - 1), ($c - 1)] = Get-CellEntry $Content $r $c $Mark } }
    return , $array
}

function Test-SameEntry($Want, [int]$R, [int]$C, $Have, [int]$HR, [int]$HC) {
    <# 두 칸 내용의 한 칸이 같은가 — 둘 다 수식이면 R1C1 글이(앱이 함수 이름을 고쳐 두어 대소문자는 안 가린다), 둘 다 값이면 값과 형이 같다 #>
    $wantFormula, $haveFormula = [bool]$Want.Formula["$R,$C"], [bool]$Have.Formula["$HR,$HC"]
    if ($wantFormula -ne $haveFormula) { return $false }
    if ($wantFormula) { return ([string]$Want.R1C1[$R, $C]) -eq ([string]$Have.R1C1[$HR, $HC]) }
    $a, $b = $Want.Value[$R, $C], $Have.Value[$HR, $HC]
    if ($null -eq $a -or $null -eq $b) { return $null -eq $a -and $null -eq $b }
    if ($a -is [string] -or $b -is [string]) { return $a -is [string] -and $b -is [string] -and $a -ceq $b }
    return $a.GetType() -eq $b.GetType() -and $a -eq $b
}

function Restore-TextCells($Sheet, $Range, $Old) {
    <# 되돌려 쓴 범위(``Range``)에서 옛 판(``Old`` — Read-BlockContent)이 글이던 칸 가운데 앱이 수 · 수식으로 읽은 칸을 머리 「'」 로 다시 쓴다 #>
    $now = Get-CellGrid $Range 'Value2'
    for ($r = 1; $r -le $Old.Rows; $r++) {
        for ($c = 1; $c -le $Old.Cols; $c++) {
            $v = $Old.Value[$r, $c]
            if ($Old.Formula["$r,$c"] -or $v -isnot [string]) { continue }
            if ($now[$r, $c] -isnot [string] -or $now[$r, $c] -cne $v) { $Sheet.Cells.Item($Range.Row + $r - 1, $Range.Column + $c - 1).Value2 = $XL_TEXT_MARK + $v }
        }
    }
}

# ── 계획 — 평문 범위 · 꾸민 영역 · 못 할 까닭(문서를 안 건드린다) ──────────────────────────────────

function Get-FillSourceSheet($Book, [string]$Name) {
    <# 평문 통합 문서의 붓을 시트 — 이름(``Name``)의 워크시트, 안 줬으면 하나뿐인 워크시트. 없거나 여럿인데 안 줬으면 있는 시트를 댄 까닭(글자) #>
    $names = @($Book.Worksheets | ForEach-Object { [string]$_.Name })
    if ($Name) {
        if ($names -notcontains $Name) { return "평문 파일에 시트 「$Name」 가 없다 — 있는 시트: $($names -join ' · ')" }
        return $Book.Worksheets.Item($Name)
    }
    if ($names.Count -ne 1) { return "평문 파일에 시트가 $($names.Count) 개다($($names -join ' · ')) — 붓을 시트를 from_sheet 로 준다" }
    return $Book.Worksheets.Item(1)
}

function Get-OutsideReference([string]$R1C1, [int]$Row, [int]$Col, [int]$Rows, [int]$Cols) {
    <# 붓을 수식(``R1C1`` — 범위의 ``Row`` 행 ``Col`` 열, 범위는 ``Rows`` × ``Cols``)이 범위 밖을 읽으면 그 참조 글, 아니면 $null — 다른 시트 ·
       통합 문서(「!」) · 절대 행 · 열(R2C3 · C3) · 열 · 행 통째 · 범위 밖으로 가는 상대 참조. 부으면 그 참조가 받는 시트 · 통합 문서의 다른 칸을
       셈해 오류 없이 틀린 값이 선다. 따옴표 안 글은 안 본다. 이름(정의된 이름)은 가리지 못한다. 셈 #>
    $text = [regex]::Replace($R1C1, '"(?:[^"]|"")*"', '""')
    if ($text.Contains('!')) { return $text }
    foreach ($m in [regex]::Matches($text, $FILL_R1C1_REF)) {
        $rowPart, $colPart = $m.Groups['r'], $m.Groups['c']
        if (-not $rowPart.Success -or -not $colPart.Success) { return $m.Value }   # 행 · 열 통째
        foreach ($part in @(@{ Group = $m.Groups['ro']; At = $Row; Max = $Rows }, @{ Group = $m.Groups['co']; At = $Col; Max = $Cols })) {
            $offset = [string]$part.Group.Value
            if ($offset -match '^\d+$') { return $m.Value }                         # 절대 행 · 열
            $to = $part.At + $(if ($offset) { [int]$offset.Trim('[', ']') } else { 0 })
            if ($to -lt 1 -or $to -gt $part.Max) { return $m.Value }
        }
    }
    return $null
}

function Get-PourContent($Sheet, $From, $Range) {
    <# 붓을 칸 내용 — 평문 시트(``From``)의 범위(``Range`` — ConvertFrom-FillAddress)를 Read-BlockContent 꼴로, 글은 머리 「'」 를 뗀 글로 낸다.
       못 부을 까닭이면 그 글자: 범위가 다 비었다 · 오류 값 칸 · 앱이 수로 읽는 글(머리 「'」 도 칸의 글 표도 없는 숫자 든 글 — 받는 시트
       ``Sheet`` 의 읽기 규칙으로 묻는다). 평문 사본만 읽는다 #>
    $content = Read-BlockContent (Get-BlockRange $From $Range.Top $Range.Left $Range.Rows $Range.Cols)
    $label = "평문 「$($From.Name)」"
    $filled = $false
    for ($r = 1; $r -le $content.Rows; $r++) {
        for ($c = 1; $c -le $content.Cols; $c++) {
            $v = $content.Value[$r, $c]
            if ($null -ne $v -or $content.Formula["$r,$c"]) { $filled = $true }
            if ($content.Formula["$r,$c"]) {
                $outside = Get-OutsideReference ([string]$content.R1C1[$r, $c]) $r $c $content.Rows $content.Cols
                if ($null -ne $outside) {
                    $at = [string]$From.Cells.Item($Range.Top + $r - 1, $Range.Left + $c - 1).Address($false, $false)
                    return "$label $at 의 수식이 범위 밖($outside — 다른 시트 · 절대 참조 · 범위 밖 칸)을 읽는다 — 부으면 받는 시트의 다른 칸을 " +
                           '셈해 틀린 값이 오류 없이 선다. 평문에서 셈해 값으로 넣거나 범위 안 칸만 읽게 짓는다'
                }
            }
            if ($content.Formula["$r,$c"] -or ($v -isnot [string] -and $v -isnot [int])) { continue }
            $at = [string]$From.Cells.Item($Range.Top + $r - 1, $Range.Left + $c - 1).Address($false, $false)
            if ($v -is [int]) { return "$label $at 이 오류 값 칸이다 — 평문에서 셈을 고쳐 값을 넣은 뒤 다시 부른다" }
            if ($v.StartsWith($XL_TEXT_MARK)) { $content.Value[$r, $c] = $v.Substring($XL_TEXT_MARK.Length); continue }
            if ($v -notmatch $FILL_DIGIT) { continue }
            $number = ConvertFrom-ShownNumber $Sheet $v
            # 칸의 글 표(앱이 저장한 「'」)는 수로 읽히는 글에만 묻는다 — 칸마다 묻는 값을 줄인다
            if ($null -ne $number -and [string]$From.Cells.Item($Range.Top + $r - 1, $Range.Left + $c - 1).PrefixCharacter -ne $XL_TEXT_MARK) {
                return "$label $at 의 글 「$v」 를 엑셀은 수 $number 로 읽는다 — 글로 들면 합계가 그 칸을 말없이 빼고 센다. 평문에 수로 넣거나, 글로 " +
                       "두려면 「$XL_TEXT_MARK$v」 처럼 머리에 「$XL_TEXT_MARK」 를 붙여 넣는다"
            }
        }
    }
    if (-not $filled) { return "$label 의 범위 $($From.Cells.Item($Range.Top, $Range.Left).Address($false, $false)) 부터가 다 비었다 — 범위를 확인한다" }
    return $content
}

function Get-PreRow($Plan, [int]$I) {
    <# 붓는 범위의 ``I`` 째 행(1 부터)이 늘리기 전 시트의 어느 행의 꼴을 입나 — 영역 끝 앞까지는 제 행, 넣는 행은 본보기 행(``Plan.Like``), 마지막
       행은 영역 끝 행(``Plan.At`` — 넣은 행에 밀린다). 늘리지 않으면 제 행이다 #>
    $before = $Plan.At - $Plan.Area.Top
    if (-not $Plan.Add -or $I -le $before) { return $Plan.Area.Top + $I - 1 }
    if ($I -le $before + $Plan.Add) { return $Plan.Like }
    return $Plan.At
}

function Get-GrowRefusal($Plan) {
    <# 영역 끝 행 앞에 행을 넣기 전에 못 할 까닭(글자) — 없으면 $null. 시트 보호 · 필터 · 본보기 행이 여러 행 병합에 든다(넣을 자리 — 본보기
       행과 영역 끝 행 사이 — 를 가로지르는 병합은 다 여기 걸린다). 문서를 안 건드린다 #>
    $sheet = $Plan.Sheet
    $why = Get-SheetLockRefusal $sheet '행을 넣을'
    if ($why) { return $why }
    if ($sheet.Rows.Item($Plan.Like).MergeCells -eq $false) { return $null }
    for ($c = 1; $c -le $Plan.LastCol; $c++) {
        $cell = $sheet.Cells.Item($Plan.Like, $c)
        if (-not $cell.MergeCells) { continue }
        $area = $cell.MergeArea
        if ($area.Rows.Count -gt 1) {
            return "본보기 행 $($Plan.Like) 이 여러 행 병합($($area.Address($false, $false)))에 들어 넣을 자리를 가로지른다 — 한 행짜리 자료 행이 영역 끝 앞에 서게 영역을 준다"
        }
    }
    return $null
}

function Get-OverwriteRefusal($Plan, $Target) {
    <# 꾸민 영역의 수식 칸에 값 · 빈 칸을 붓게 되면 그 칸들을 댄 까닭(글자) — 없으면 $null. ``Target`` 은 늘리기 전 영역 행들의 칸 내용
       (Read-BlockContent — 영역 첫 행부터)이고, 붓는 행마다 그 행이 입는 꼴의 행(Get-PreRow)과 견준다 #>
    $hits = New-Object System.Collections.ArrayList
    $sheet = $Plan.Sheet
    for ($i = 1; $i -le $Plan.S; $i++) {
        $pre = (Get-PreRow $Plan $i) - $Plan.Area.Top + 1
        for ($c = 1; $c -le $Plan.Pour.Cols; $c++) {
            if ($Target.Formula["$pre,$c"] -and -not $Plan.Pour.Formula["$i,$c"]) {
                [void]$hits.Add([string]$sheet.Cells.Item($Plan.Area.Top + $i - 1, $Plan.Area.Left + $c - 1).Address($false, $false))
            }
        }
    }
    if (-not $hits.Count) { return $null }
    $shown = @($hits | Select-Object -First $COUNTERS_SHOWN_MAX) -join ' · '
    return "꾸민 영역의 수식 칸 $shown$(if ($hits.Count -gt $COUNTERS_SHOWN_MAX) { " 외 $($hits.Count - $COUNTERS_SHOWN_MAX) 칸" }) 에 값을 붓게 된다 — 사람이 " +
           '꾸민 셈이 말없이 지워진다. 그 열은 평문 범위에서 빼고 앞뒤로 나눠 붓거나, 평문에 같은 수식을 지어 붓는다'
}

function Get-FillPlan($Document, $Fill, $Source) {
    <# 범위 붓기의 계획 — @{ Sheet; Area(영역 — ConvertFrom-FillAddress); S(붓는 행 수); Add(늘릴 행 수); At(넣을 첫 행 — 영역 끝 행); Like(본보기 행);
       LastCol(행 본뜨기의 끝 열); Pour(붓는 칸 내용 — Get-PourContent); Old(옛 영역의 칸 내용 — 되돌릴 때 쓴다); Label(평문 범위의 이름) },
       못 할 까닭이면 그 글자. 받는 시트 · 평문 시트 · 평문 칸 · 늘리기 · 바탕의 칸 거절(Get-RangeRefusal — 붓는 행마다 그 행이 입는 꼴의 행에
       댄다) · 수식 칸 덮기를 다 가린다. 문서를 안 건드린다 #>
    $sheet = Get-PlanSheet $Document $Fill.Sheet
    if ($sheet -is [string]) { return $sheet }
    $from = Get-FillSourceSheet $Source.Book $Fill.FromSheet
    if ($from -is [string]) { return $from }
    $area, $range = (ConvertFrom-FillAddress $Fill.Area), (ConvertFrom-FillAddress $Fill.Range)
    $pour = Get-PourContent $sheet $from $range
    if ($pour -is [string]) { return $pour }
    $add = [Math]::Max(0, $range.Rows - $area.Rows)
    $last = Get-SheetLastCell $sheet
    $plan = @{ Sheet = $sheet; Area = $area; S = $range.Rows; Add = $add; At = $area.Bottom; Like = $area.Bottom - 1; LastCol = [Math]::Max([int]$last.Col, $area.Right)
               Pour = $pour; Label = "「$([IO.Path]::GetFileName($Fill.From))」 $($from.Name)!$($Fill.Range)" }
    if ($add) { $why = Get-GrowRefusal $plan; if ($why) { return $why } }
    $plan.Old = Read-BlockContent (Get-BlockRange $sheet $area.Top $area.Left $area.Rows $area.Cols)
    # 늘리기 전 영역의 행마다 — 그 꼴을 입는 붓는 행들이 값 · 수식을 주나(병합 꼬리 · 표 안 수식을 가린다). 범위가 짧으면 남는 영역 행의 값
    # 칸은 비우므로 그것도 쓰는 칸이다 — 영역 전체를 가린다(잠긴 칸 · 필터로 숨은 행 · 배열 수식 · 피벗이 남는 행에 있어도 손대기 전에 선다)
    $given, $formula = @{}, @{}
    for ($r = $plan.S + 1; $r -le $area.Rows; $r++) {
        for ($c = 1; $c -le $area.Cols; $c++) { if (-not $plan.Old.Formula["$r,$c"] -and $null -ne $plan.Old.Value[$r, $c]) { $given["$r,$c"] = $true } }
    }
    for ($i = 1; $i -le $plan.S; $i++) {
        $pre = (Get-PreRow $plan $i) - $area.Top + 1
        for ($c = 1; $c -le $area.Cols; $c++) {
            if ($null -ne $pour.Value[$i, $c] -or $pour.Formula["$i,$c"]) { $given["$pre,$c"] = $true }
            if ($pour.Formula["$i,$c"]) { $formula["$pre,$c"] = $true }
        }
    }
    $why = Get-RangeRefusal $sheet $area.Top $area.Left $area.Rows $area.Cols { param($r, $c) $given["$r,$c"] }.GetNewClosure() `
                                                                             { param($r, $c) $formula["$r,$c"] }.GetNewClosure()
    if ($why) { return $why }
    $why = Get-OverwriteRefusal $plan $plan.Old
    if ($why) { return $why }
    return $plan
}

function Test-FillIn($Plan) {
    <# 영역 왼쪽 위부터 붓는 범위가 그대로 들었고, 범위가 영역보다 짧으면 남는 영역 행에 값 칸이 없나 — 앞 부름(시간 초과로 끊긴 판 따위)이 이미 부은
       자리다. 늘린 판은 늘어난 영역에 범위가 그대로 들었다. 문서를 안 건드린다 #>
    $area = $Plan.Area
    $now = Read-BlockContent (Get-BlockRange $Plan.Sheet $area.Top $area.Left ([Math]::Max($Plan.S, $area.Rows)) $area.Cols)
    for ($r = 1; $r -le $now.Rows; $r++) {
        for ($c = 1; $c -le $now.Cols; $c++) {
            if ($r -le $Plan.S) { if (-not (Test-SameEntry $Plan.Pour $r $c $now $r $c)) { return $false } }
            elseif (-not $now.Formula["$r,$c"] -and $null -ne $now.Value[$r, $c]) { return $false }
        }
    }
    return $true
}

# ── 붓기 · 재기 · 되돌리기 ───────────────────────────────────────────────────────────────────

function Get-PouredBox($Plan) {
    <# 부은 뒤의 영역 — @{ Top; Bottom; Left; Right }(늘렸으면 늘어난 영역). 셈하는 자리 · 새 오류를 셀 때 이 안의 칸은 뺀다 #>
    $area = $Plan.Area
    return @{ Top = $area.Top; Bottom = $area.Top + [Math]::Max($Plan.S, $area.Rows) - 1; Left = $area.Left; Right = $area.Right }
}

function Test-InBox($Box, [string]$SheetName, $Cell) {
    <# 칸(@{ Sheet; Row; Col } — Get-ChangedFormulas)이 받는 시트의 그 영역(``Box`` — Get-PouredBox) 안인가 #>
    return $Cell.Sheet -eq $SheetName -and $Cell.Row -ge $Box.Top -and $Cell.Row -le $Box.Bottom -and $Cell.Col -ge $Box.Left -and $Cell.Col -le $Box.Right
}

function Copy-LikeBlock($Plan) {
    <# 넣은 행들(``Plan.At`` 부터 ``Plan.Add`` 행)에 본보기 행(``Plan.Like``)을 한 번에 통째로 본뜨고(서식 · 높이 · 병합 · 입력 규칙 · 수식 — 수식은
       새 자리를 가리키게 옮는다) 값 칸을 비운다 — 영역의 값은 곧 붓고, 영역 밖 값 칸이 본보기 행의 값을 안 들고 남게. 행마다 본뜨고 칸마다
       비우면 행 수천 개에 몇 분이 든다. 늘리는 시트는 보호가 없다(Get-GrowRefusal) — 값 칸 고르기(SpecialCells)가 던지면 값 칸이 없는 것이다.
       ⚠ 병합의 첫 칸 하나만 비우면 앱이 던진다 — 그때는 칸마다 병합째 비운다 #>
    $sheet = $Plan.Sheet
    $rows = $sheet.Range($sheet.Rows.Item($Plan.At), $sheet.Rows.Item($Plan.At + $Plan.Add - 1))
    [void]$sheet.Rows.Item($Plan.Like).Copy($rows)
    $values = $null
    try { $values = $rows.SpecialCells($XL_CELL_TYPE_CONSTANTS) } catch { return }
    try { [void]$values.ClearContents() }
    catch { foreach ($cell in @($values.Cells)) { if ($null -ne $cell.Value2) { Clear-CellContent $cell } } }
}

function Write-Fill($Plan) {
    <# 늘린 뒤의 영역에 붓는 배열을 범위째 한 번에 쓰고, 범위가 영역보다 짧으면 남는 영역 행의 값 칸을 비운다(수식 칸은 둔다 · 병합은 병합째) #>
    $area = $Plan.Area
    (Get-BlockRange $Plan.Sheet $area.Top $area.Left $Plan.S $area.Cols).FormulaR1C1 = (Get-EntryArray $Plan.Pour $Plan.S $true)
    for ($r = $Plan.S + 1; $r -le $area.Rows; $r++) {
        for ($c = 1; $c -le $area.Cols; $c++) {
            if ($Plan.Old.Formula["$r,$c"] -or $null -eq $Plan.Old.Value[$r, $c]) { continue }
            Clear-CellContent $Plan.Sheet.Cells.Item($area.Top + $r - 1, $area.Left + $c - 1)
        }
    }
}

function Get-InvalidCells($Range) {
    <# 범위에서 값이 그 칸의 입력 규칙에 안 맞는 칸들의 주소 — 입력 규칙이 걸린 칸만 앱에 묻는다(SpecialCells — 걸린 칸이 없으면 던진다).
       ⚠ 보호된 시트는 그 물음 자체를 앱이 거절해 「규칙 없음」과 못 가른다 — 값이 든 칸마다 묻는다. ⚠ 칸 하나짜리 범위의 SpecialCells 는 시트
       전체를 고른다 #>
    $cells = $null
    if ([int]$Range.Count -gt 1) {
        try { $cells = @(foreach ($a in @($Range.SpecialCells($XL_CELL_TYPE_ALL_VALIDATION).Areas)) { foreach ($cell in @($a.Cells)) { $cell } }) }
        catch { if (-not $Range.Worksheet.ProtectContents) { return } }
    }
    if ($null -eq $cells) { $cells = @(foreach ($cell in @($Range.Cells)) { if ($null -ne $cell.Value2) { $cell } }) }
    foreach ($cell in $cells) {
        if ($null -eq $cell.Value2) { continue }
        if (-not (Test-CellValid $cell)) { [string]$cell.Address($false, $false) }
    }
}

function Get-FillProblems($Document, $Plan, $Probe, $After) {
    <# 부은 뒤 되돌릴 까닭들(글자) — 부은 수식 칸의 오류 값 · 입력 규칙 어긋남 · 영역 밖 수식 칸에 새로 선 오류 값(``Probe`` 의 두 사진과 ``After``
       — Get-FormulaValues). 없으면 빈 모음 #>
    $sheet, $area = $Plan.Sheet, $Plan.Area
    $range = Get-BlockRange $sheet $area.Top $area.Left $Plan.S $area.Cols
    $now = Get-CellGrid $range 'Value2'
    $broken = @(foreach ($key in $Plan.Pour.Formula.Keys) {
        $r, $c = [int[]]($key -split ',')
        if ($now[$r, $c] -is [int]) { $sheet.Cells.Item($area.Top + $r - 1, $area.Left + $c - 1) }
    }) | Select-Object -First $COUNTERS_SHOWN_MAX
    $broken = @($broken)
    if ($broken.Count) { "부은 수식이 오류 값을 낸다 — $(@($broken | ForEach-Object { "$($_.Address($false, $false)) $([string]$_.Text)" }) -join ' · ')" }
    $invalid = @(Get-InvalidCells $range)
    if ($invalid.Count) { "부은 값이 그 칸의 입력 규칙에 안 맞는다 — $(@($invalid | Select-Object -First $COUNTERS_SHOWN_MAX) -join ' · ')" }
    $box, $name = (Get-PouredBox $Plan), [string]$sheet.Name
    $errors = @(Get-ChangedFormulas $Probe.Before $Probe.Base $After | Where-Object { $_.Error -and -not (Test-InBox $box $name $_) })
    if ($errors.Count) { "다른 수식 칸이 오류 값이 됐다 — $(@(Get-CellWords $Document $errors) -join ' · ')" }
}

function Get-FillCounters($Document, $Plan, $Probe, $After) {
    <# 부은 영역을 셈하는 자리 — 값이 바뀐 수식 칸(영역 안은 뺀다)의 「시트!A1」 글들과 원본이 영역 행을 품는 피벗 글들 #>
    $box, $name = (Get-PouredBox $Plan), [string]$Plan.Sheet.Name
    $moved = @(Get-ChangedFormulas $Probe.Before $Probe.Base $After | Where-Object { -not (Test-InBox $box $name $_) })
    try { $pivots = @(Get-PivotsOver $Document $name @(@{ Top = $box.Top; Bottom = $box.Bottom })) }
    catch { $pivots = @("$($_.Exception.Message) — 부은 행을 그 피벗이 읽나를 못 가렸다") }
    return @(Get-CellWords $Document $moved) + $pivots
}

function Undo-Fill($Plan, [bool]$Grown) {
    <# 붓기를 되돌린다 — 넣은 행을 걷고(``Grown``) 옛 영역(``Plan.Old``)을 범위째 다시 쓴 뒤 앱이 수 · 수식으로 읽은 글 칸을 고쳐 쓴다. 다 되돌렸으면
       (지금 영역이 옛 판과 칸마다 같으면) 참 #>
    $sheet, $area = $Plan.Sheet, $Plan.Area
    try {
        if ($Grown -and -not (Remove-AddedRows @{ Sheet = $sheet; At = $Plan.At; N = $Plan.Add })) { return $false }
        $range = Get-BlockRange $sheet $area.Top $area.Left $area.Rows $area.Cols
        $range.FormulaR1C1 = (Get-EntryArray $Plan.Old $area.Rows $false)
        Restore-TextCells $sheet $range $Plan.Old
        $now = Read-BlockContent $range
        for ($r = 1; $r -le $area.Rows; $r++) {
            for ($c = 1; $c -le $area.Cols; $c++) { if (-not (Test-SameEntry $Plan.Old $r $c $now $r $c)) { return $false } }
        }
        return $true
    } catch { return $false }
}

function Set-Fill($Document, $Plan, $Progress) {
    <# 계획(``Plan`` — Get-FillPlan)대로 붓는다 — @{ Where; Counted } 를 내고, 부은 뒤 오류 · 입력 규칙에 걸리면 되돌리고 @{ Why }, 앱이 행을 못 넣으면
       (손대기 전) @{ Why }. 고치다 멈추면 되돌려 보고 되돌렸나를 말에 실어 던진다 — ``Progress``(@{ reached; window })에 어디까지 갔나와 창의 상태를
       남긴다. 저장은 안 한다 #>
    $sheet, $area = $Plan.Sheet, $Plan.Area
    $box = Get-PouredBox $Plan
    $where = "시트 「$($sheet.Name)」 $([string]$sheet.Cells.Item($box.Top, $box.Left).Address($false, $false)):" +
             "$([string]$sheet.Cells.Item($box.Bottom, $box.Right).Address($false, $false)) ← $($Plan.Label)($($Plan.S) 행)"
    $clean = Test-Clean $Document
    $grown = $false
    if ($Plan.Add) {
        try { Add-SheetRows @{ Sheet = $sheet; At = $Plan.At; N = $Plan.Add } }
        catch { return @{ Why = "엑셀이 시트 「$($sheet.Name)」 $($Plan.At) 행 앞에 행을 못 넣었다(표 · 피벗 · 배열 수식이 그 자리를 가로지르면 앱이 막는다): $($_.Exception.Message)" } }
        $grown = $true
    }
    $Progress.window = $WINDOW_TOUCHED
    $Progress.reached = "$where 을 붓는 중"
    try {
        if ($Plan.Add) { Copy-LikeBlock $Plan }
        $probe = @{ Before = (Get-FormulaValues $Document '' 0 0); Base = (Get-FormulaValues $Document '' 0 0) }
        Write-Fill $Plan
        $after = Get-FormulaValues $Document '' 0 0
        $problems = @(Get-FillProblems $Document $Plan $probe $after)
        $counters = if ($problems.Count) { @() } else { @(Get-FillCounters $Document $Plan $probe $after) }
    } catch {
        $cause = $_.Exception.Message
        if (Undo-Fill $Plan $grown) { $Progress.window = $WINDOW_RESTORED; throw "$cause — 넣은 행을 걷고 영역을 옛 값으로 되돌렸다" }
        throw "$cause — 영역을 다 못 되돌렸다. 창의 시트에 반쯤 부은 영역이 든 채다"
    }
    if ($problems.Count) {
        if (-not (Undo-Fill $Plan $grown)) { throw "$($problems -join ' · ') — 영역을 다 못 되돌렸다. 창의 시트에 반쯤 부은 영역이 든 채다" }
        if ($clean) { $Document.Saved = $true }   # 되돌린 판은 붓기 전과 같다 — 사람에게 저장할 고침이 있다고 묻지 않게
        return @{ Why = "부은 영역을 옛 값으로 되돌렸다 — $($problems -join ' · '). 아무것도 안 고쳤다" }
    }
    $grew = if ($Plan.Add) { " · 영역 끝 앞에 $($Plan.Add) 행을 넣어 늘렸다" } else { '' }
    $cleared = if ($Plan.S -lt $area.Rows) { " · 남은 영역 $($area.Rows - $Plan.S) 행의 값을 비웠다" } else { '' }
    return @{ Where = "$where$grew$cleared — $(Get-CountersWord $counters)"; Counted = $counters }
}

function Set-FillFromFile($Application, $Document, $Fill, $Progress) {
    <# 범위 붓기(``Fill`` — Read-FillSpec 의 Fill) — 평문 파일을 임시 사본으로 열어(Open-SourceCopy) 계획을 짓고(Get-FillPlan) 이미 들었나를 본 뒤
       (Test-FillIn) 붓고(Set-Fill) 사본을 닫는다. @{ Where; Counted } · @{ Why(못 할 까닭 — 문서를 안 건드렸거나 되돌렸다); Already } 를 낸다.
       붓다 멈추면 던진다 #>
    $source = $null
    # 평문 파일을 못 여는 것은 문서를 건드리기 전이라 거절이다
    try { $source = Open-SourceCopy $Application $Fill.From } catch { return @{ Why = ($SOURCE_COPY_UNOPENED + $_.Exception.Message) } }
    try {
        $plan = Get-FillPlan $Document $Fill $source
        if ($plan -is [string]) { return @{ Why = $plan } }
        if (Test-FillIn $plan) {
            $box = Get-PouredBox $plan
            $where = "시트 「$($plan.Sheet.Name)」 $([string]$plan.Sheet.Cells.Item($box.Top, $box.Left).Address($false, $false)) 부터 $($plan.Label)"
            return @{ Why = "이미 들었다 — $where 가 그대로 들었다. 아무것도 안 고쳤다"; Already = @{ op = 'fill'; where = $where } }
        }
        return (Set-Fill $Document $plan $Progress)
    } finally {
        Close-SourceCopy $source
    }
}
