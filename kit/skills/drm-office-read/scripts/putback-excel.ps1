<#
    엑셀을 고치는 손들이 함께 쓰는 판정을 든다 — 칸의 글을 화면에 보이는 꼴로 찾고 쓰기, 보호 · 병합 · 필터 · 배열 수식 · 피벗 · 표에 걸린 칸을 거절하는 말, 고친 뒤 값이 바뀐 수식 칸 찾기, 갈아 끼우면 잃을 꾸밈으로 무엇을 세나, 같은 이름이 다른
    범위를 가리키나가 여기서 정해진다. 엑셀의 바꿀 것 둘 넘게가 함께 빌린다. 함수와 값만 든다. 앞에 실릴 조각: office-values.ps1 · putback-base.ps1 · office-session.ps1 · excel-extent.ps1.
#>

$XL_LINK_EXCEL = 1                 # 엑셀 연결 갈래 — 통합 문서
$XL_DATABASE = 1                   # 피벗 캐시 갈래 — 워크시트 범위
$OLD_SHEET = '~put-old-'           # 걷을 옛 시트가 비켜 서는 이름 — 새 파일의 시트 이름과 안 부딪친다
$RUN_MARK_LENGTH = 6               # 비킨 이름에 붙이는 판 표의 길이 — 시트 이름 한도(31 자) 안에 든다
# 피벗 원본 글(R1C1) — 「시트!R1C1:R9C2」 · 「'시트 이름'!R1C1:R9C2」, 열 통째면 「시트!C1:C3」. 이름 · 표 · 바깥 자료는 안 맞는다
$PIVOT_SOURCE = "^(?:'((?:[^']|'')+)'|([^'!\[\]]+))!(?:R(\d+)C(\d+):R(\d+)C(\d+)|C(\d+):C(\d+))$"
$XL_TEXT_FORMAT = '@'              # Range.NumberFormat — 텍스트 칸(여기 쓴 「=」 글은 수식이 안 된다)
$XL_TEXT_MARK = "'"                # 글의 머리에 붙이면 앱이 수로 읽는 글도 글로 둔다 — 엑셀에 칠 때와 같은 표
$XL_CODE_TEXT = '^0\d+$|^\d{16,}$'    # 수로 읽히지만 수로 들면 글자를 잃는 번호(숫자만인 글) — 앞자리 0 · 엑셀의 열다섯 자리를 넘는 것. 「09:30」 · 「05-12-19」 는 시각 · 날짜다
$XL_DIGIT = '\d'                    # 숫자가 하나도 없는 글은 앱이 수로 안 읽는다 — 묻지 않는다
$XL_FONT_FACTS = 'Name', 'Size', 'Bold', 'Italic', 'Underline', 'Strikethrough', 'Color', 'Superscript', 'Subscript'   # 칸 안 일부만 다르면 앱이 빈 값(DBNull)을 주는 글꼴 속성
$XL_EVALUATE_MAX = 255             # 시트에 묻는 식(Evaluate)이 받는 글자 수
$SHOWN_NARROW = '^#+$'             # 열이 좁아 수가 안 들어간 칸의 화면 글
$XL_CELL_TYPE_FORMULAS = -4123     # SpecialCells — 수식 칸
$XL_CELL_TYPE_ALL_VALIDATION = -4174   # SpecialCells — 입력 규칙이 걸린 칸
$XL_CELL_TYPE_SAME_VALIDATION = -4175  # SpecialCells — 그 칸과 같은 입력 규칙이 걸린 칸
$XL_SHIFT_DOWN = -4121
$MSO_CHART, $MSO_COMMENT, $MSO_FORM_CONTROL = 3, 4, 8   # Shape.Type — 차트 · 칸 메모 · 양식 컨트롤(단추 · 목록)
$XL_FORMAT_FROM_LEFT_OR_ABOVE = 0  # 넣은 행이 위 행의 서식을 받는다 — 곧 본보기 행으로 덮는다
$XL_ERROR_MARK = '#오류 '          # 수식 칸 값 사진(Get-FormulaValues)에서 오류 값의 머리 — 같은 수와 안 섞인다
# 수 칸에 맞은 조각의 새 글을 앱이 수로 못 읽을 때 — 글로 쓰면 그 칸이 말없이 글 칸이 된다. {0} 칸 자리, {1} 새 글
$NUMBER_CELL_UNREAD = '수 칸 {0} 의 새 글 「{1}」 을 엑셀이 수로 못 읽는다 — 글로 쓰면 그 칸이 합계 · 정렬에서 빠진다. ' +
                      '수로 읽히는 꼴(1,500 · 2026-12-19 · 15%)로 주거나, 글로 두려면 cells 로 머리에 「''」 를 붙여 쓴다'
# 바꾼 새 글이 수로 읽히는데 칸에는 글로 남았을 때 결과의 자리에 붙는 말 — 뒤는 표시 형식이 텍스트가 아닌 칸에만 붙인다
$NUMBER_KEPT_AS_TEXT = ' — 글로 든 칸이라 새 값도 글이다(합계가 빼고 센다)'
$NUMBER_KEPT_WAY = '. 수로 세려면 cells 로 따옴표 없는 수를 쓴다'
$XL_BASE_WORDS = @{ $true = '1904'; $false = '1900' }   # Workbook.Date1904 → 날짜의 기준
# 평문 파일과 이 통합 문서의 날짜 기준이 다를 때 — {0} 그 파일, {1} 그 파일의 기준, {2} 이 통합 문서의 기준, {3} openpyxl 의 기준 이름
$DATE_BASE_DIFFERS = '{0} 의 날짜 기준은 {1} 년인데 이 통합 문서는 {2} 년이다 — 엑셀의 날짜는 그 기준부터 센 수라, 그대로 들이면 날짜가 네 해 하루 어긋난 채 ' +
                     '말없이 선다. 평문 파일을 {2} 년 기준으로 다시 지어 부른다: openpyxl 로 그 파일을 열어 wb.epoch = {3}(openpyxl.utils.datetime)를 세우고 ' +
                     '저장하면 날짜 칸이 그 기준의 수로 옮는다(pandas 로 지을 때는 engine="openpyxl" 을 준 ' +
                     'ExcelWriter 의 book.epoch — 다른 engine 은 그 값을 말없이 흘린다)'
$XL_EPOCH_NAMES = @{ $true = 'CALENDAR_MAC_1904'; $false = 'CALENDAR_WINDOWS_1900' }

# 원본을 모르는 피벗이 고칠 자리를 읽을 수 있나를 못 가릴 때 — 고치는 손가락 모두가 손대기 전에 같은 말로 거절한다. {0} 은 앱이 못 준 것
$PIVOT_UNKNOWN_REFUSAL = '{0} — 고칠 자리를 그 피벗이 읽나를 못 가려 아무것도 안 고쳤다'

# ── 칸의 글 자리 ────────────────────────────────────────────────────────────────────────

function Get-ExcelSpots($Document) {
    <# 통합 문서의 글 자리 — 시트마다 값 칸의 @{ Where; Sheet; Row; Col; Text; Formula(수식 칸인가); Number(수 칸인가) } 의 목록(ArrayList).
       Text 는 글 칸 · 수식 칸이면 수식 글, 수 칸(수식 아닌 수 · 날짜 · 백분율)이면 화면 꼴(Get-ShownTexts — 읽기가 보인 「1,200」 ·
       「2026-12-18」 · 「15%」)이다. 화면에 아무 글도 안 보이는 수 칸은 자리가 아니다 #>
    $out = New-Object System.Collections.ArrayList
    foreach ($sheet in $Document.Worksheets) {
        # 끝 칸을 못 센 시트는 못 본 자리로 센다 — 조각이 「없다」는 말에 그 수가 붙는다(Find-Pieces)
        try { $range = Get-SheetDataRange $sheet } catch { $script:UnseenSpots++; continue }
        if ($null -eq $range) { continue }
        $formulas = Get-CellGrid $range 'Formula'
        $stored = Get-CellGrid $range 'Value2'
        $rows, $cols = $formulas.GetLength(0), $formulas.GetLength(1)
        # 시트 이름 · 칸 주소를 칸마다 앱에 묻지 않는다 — 글자가 든 칸이 수만이면 그 물음이 이 훑기의 거의 전부다
        $head = [string]$sheet.Name + '!'
        $letters = @('') + @(for ($c = 1; $c -le $cols; $c++) { ConvertTo-ColumnLetters $c })
        $isNumber = [Array]::CreateInstance([bool], [int[]]@($rows, $cols), [int[]]@(1, 1))
        for ($r = 1; $r -le $rows; $r++) {
            for ($c = 1; $c -le $cols; $c++) {
                $value = $formulas[$r, $c]
                $isNumber[$r, $c] = ($value -is [string] -and $value -and -not $value.StartsWith('=') -and (Test-StoredNumber $stored[$r, $c]))
            }
        }
        $shown = Get-ShownTexts $sheet $isNumber
        for ($r = 1; $r -le $rows; $r++) {
            for ($c = 1; $c -le $cols; $c++) {
                $value = $formulas[$r, $c]
                if (-not ($value -is [string] -and $value)) { continue }
                # 수 칸은 값 통째로만 맞춘다 — 안 그러면 짧은 수가 긴 수의 가운데에 맞아 다른 수가 말없이 선다(Find-PieceSpots)
                $number = $isNumber[$r, $c]
                $text = if ($number) { $shown["$r,$c"] } else { $value }
                if (-not $text) { continue }
                [void]$out.Add(@{ Where = $head + $letters[$c] + $r;
                                  Sheet = $sheet; Row = $r; Col = $c; Text = $text; Formula = $value.StartsWith('='); Number = $number })
            }
        }
    }
    return , $out
}

function ConvertTo-ColumnLetters([int]$Col) {
    <# 열 번호 → 열 글자(1 → A · 27 → AA). 셈 #>
    $text = ''
    while ($Col -gt 0) {
        $rest = ($Col - 1) % 26
        $text = [string][char](65 + $rest) + $text
        $Col = ($Col - 1 - $rest) / 26
    }
    return $text
}

function Test-StoredNumber($Value) {
    <# 칸에 든 값(Value2)이 수인가 — 앱은 수 · 날짜를 Double 로, 오류를 Int32 로, 참거짓을 Boolean 으로 준다. 셈 #>
    return ($Value -is [double])
}

function Get-ShownTexts($Sheet, $IsNumber) {
    <# 수 칸(``IsNumber`` — A1 부터의 [행, 열] 참거짓)마다 화면 꼴 — 「행,열」 → 앞뒤 빈칸을 걷은 글. 열마다 수 칸이 이어진 토막을 한 번에
       묻는다 — 토막의 표시 형식이 하나면 앱의 TEXT 로 한 번(칸마다 묻는 것보다 수백 배 싸다), 섞였으면 칸마다(Get-CellShown).
       ⚠ 칸의 화면 글(Range.Text)은 열이 좁으면 「###」 이다 — TEXT 는 열 너비와 상관없이 표시 형식의 글을 내 읽기(xl_shown)가 보인 꼴과 같다 #>
    $out = @{}
    for ($c = 1; $c -le $IsNumber.GetLength(1); $c++) {
        $r = 1
        while ($r -le $IsNumber.GetLength(0)) {
            if (-not $IsNumber[$r, $c]) { $r++; continue }
            $top = $r
            while ($r -le $IsNumber.GetLength(0) -and $IsNumber[$r, $c]) { $r++ }
            Add-RunShown $out $Sheet $top ($r - 1) $c
        }
    }
    return $out
}

function Add-RunShown($Out, $Sheet, [int]$Top, [int]$Bottom, [int]$Col) {
    <# 한 열의 수 칸 토막(``Top`` ~ ``Bottom`` 행)의 화면 꼴을 ``Out``(「행,열」 → 글)에 더한다. 표시 형식이 하나면 시트에 TEXT(토막, 형식)를
       한 번 묻고, 형식이 섞였거나(앱은 빈 값을 준다) 그 물음이 지면(형식이 길다 · 오류 값) 칸마다 묻는다 #>
    $run = $Sheet.Range($Sheet.Cells.Item($Top, $Col), $Sheet.Cells.Item($Bottom, $Col))
    $format = $run.NumberFormat
    $texts = $null
    if ($format -is [string]) {
        $ask = 'TEXT(' + $run.Address($false, $false) + ',"' + $format.Replace('"', '""') + '")'
        if ($ask.Length -le $XL_EVALUATE_MAX) {
            $got = $Sheet.Evaluate($ask)
            if ($got -is [array]) { $texts = $got }
            elseif ($got -is [string]) { $texts = [Array]::CreateInstance([object], [int[]]@(1, 1), [int[]]@(1, 1)); $texts[1, 1] = $got }
        }
    }
    for ($r = $Top; $r -le $Bottom; $r++) {
        $Out["$r,$Col"] = if ($null -ne $texts) { ([string]$texts[($r - $Top + 1), 1]).Trim() } else { Get-CellShown $Sheet.Cells.Item($r, $Col) }
    }
}

function Get-CellShown($Cell) {
    <# 칸 하나의 화면 꼴 — 앞뒤 빈칸을 걷은 칸의 화면 글. 열이 좁아 「###」 이면 앱의 TEXT 로 값과 표시 형식에서 짓는다 #>
    $text = [string]$Cell.Text
    if ($text -match $SHOWN_NARROW) { $text = [string]$Cell.Application.WorksheetFunction.Text($Cell.Value2, $Cell.NumberFormat) }
    return $text.Trim()
}

function ConvertFrom-ShownNumber($Sheet, [string]$Text) {
    <# 사람이 칸에 친 것처럼 앱이 글을 수로 읽으면 그 수(Double), 못 읽으면 $null — 「1,500」 · 「2026-12-19」 · 「20%」 · 「₩1,500」 을 앱의
       읽기 규칙(이 PC 의 지역 설정)으로 푼다. 숫자가 없는 글은 묻지 않는다. 시트에 「--"글"」 을 묻기만 해 문서를 안 건드린다 #>
    if ($Text -notmatch $XL_DIGIT) { return $null }
    $ask = '--"' + $Text.Trim().Replace('"', '""') + '"'
    if ($ask.Length -gt $XL_EVALUATE_MAX) { return $null }
    $got = $Sheet.Evaluate($ask)
    if ($got -is [double]) { return $got }
    return $null
}

function Get-ExcelPieceRefusal($Plan) {
    <# 입힐 조각(``Plan`` — Find-Pieces) 가운데 수 칸에 맞은 것의 새 글을 앱이 수로 못 읽으면 그 까닭(글자), 아니면 $null. 다 가린 뒤에야
       입혀, 앞 조각이 창에 든 채 멈추지 않는다. 시트에 묻기만 해 문서를 안 건드린다 #>
    foreach ($step in @($Plan | Where-Object { -not $_.Already -and $_.Spot.Number })) {
        if ($null -eq (ConvertFrom-ShownNumber $step.Spot.Sheet $step.New)) { return ($NUMBER_CELL_UNREAD -f $step.Spot.Where, $step.New) }
    }
    return $null
}

function Set-ExcelPiece($Spot, [System.Text.RegularExpressions.Match]$Hit, [string]$New) {
    <# 엑셀 칸 자리에 맞은 조각을 새 글로 쓴다. 글 칸은 처음 읽은 칸 글로 칸을 다시 짓고(사람이 칸에 친 것과 같다 — 다만 글로 남아야 할
       글(Test-StaysText)은 머리 「'」 로 글로 둔다), 칸 안의 일부만 꾸민 글이었으면
       그 꾸밈을 잃었다고, 번호가 아닌 수가 글로 남았으면 합계가 뺀다고 ``Spot.Note`` 에 적는다. 수 칸(조각이 화면 꼴 통째다)은 새 글을 앱이 수로 읽은 값을 써 표시 형식을 그대로 둔다. 앱이 수로 못 읽는 새 글은 손대기 전에 Get-ExcelPieceRefusal 이
       가렸다 — 그래도 못 읽으면 칸을 안 건드리고 던진다 #>
    $cell = $Spot.Sheet.Cells.Item($Spot.Row, $Spot.Col)
    if ($Spot.Number) {
        $number = ConvertFrom-ShownNumber $Spot.Sheet $New
        if ($null -eq $number) { throw ($NUMBER_CELL_UNREAD -f $Spot.Where, $New) }
        $cell.Value2 = [double]$number
        return
    }
    if (@($XL_FONT_FACTS | Where-Object { $cell.Font.$_ -is [DBNull] }).Count) { $Spot.Note = ' — 칸 안의 일부만 꾸민 글꼴 · 색은 사라지고 칸이 한 꼴이 됐다' }
    $text = $Spot.Text.Substring(0, $Hit.Index) + $New + $Spot.Text.Substring($Hit.Index + $Hit.Length)
    if (Test-StaysText $Spot.Sheet $cell $Spot.Text $text) { $cell.Value2 = $XL_TEXT_MARK + $text } else { $cell.Formula = $text }
    if ($text.Trim() -notmatch $XL_CODE_TEXT -and $cell.Value2 -is [string] -and $null -ne (ConvertFrom-ShownNumber $Spot.Sheet $text)) {
        $Spot.Note = [string]$Spot.Note + $NUMBER_KEPT_AS_TEXT + $(if ($cell.NumberFormat -eq $XL_TEXT_FORMAT) { '' } else { $NUMBER_KEPT_WAY })
    }
}

function Test-StaysText($Sheet, $Cell, [string]$Old, [string]$New) {
    <# 글 칸(``Old`` 를 글로 들었다)에 다시 쓸 글(``New``)을 머리 「'」 로 글로 두어야 하나 — 그냥 쓰면 앱이 사람이 친 것처럼 읽어 다른 것이 되는
       글이다: 옛 글도 수로 읽히는데 글로 든 칸(「2026-11」 → 「2026-12」 가 날짜가 된다), 앞자리 0 · 긴 번호($XL_CODE_TEXT), 「- 납기」 처럼 수식으로
       읽히는 머리. 글이던 칸이 수가 되는 고침(「미정」 → 「1,500」)은 사람이 친 것처럼 수로 든다. 텍스트 칸은 그냥 써도 글이다 #>
    if ($Cell.NumberFormat -eq $XL_TEXT_FORMAT) { return $false }
    if ($null -eq (ConvertFrom-ShownNumber $Sheet $New)) { return $New -match '^[-+@]' }
    return ($New.Trim() -match $XL_CODE_TEXT) -or ($null -ne (ConvertFrom-ShownNumber $Sheet $Old))
}

# ── 손대기 전 가드 ──────────────────────────────────────────────────────────────────────

function Get-StructureRefusal($Document) {
    <# 시트를 들이거나 걷는 바꿀 것을 손대기 전에 — 통합 문서의 구조가 보호됐으면 까닭(글자), 아니면 $null. 시트를 들이고 걷는 손이 맨 앞에서
       부른다 — 다른 거절보다 앞이어야 같은 문서에 같은 말이 난다 #>
    if ($Document.ProtectStructure) { return '통합 문서의 구조가 보호돼 시트를 걷고 들일 수 없다 — 사람이 보호를 풀거나 창에서 고친다' }
    return $null
}

function Get-DateBaseRefusal($Document, $Come1904, [string]$Label) {
    <# 평문 파일(``Label`` — 까닭 글이 이르는 말)의 날짜 기준(``Come1904`` — 그 통합 문서의 Date1904)이 이 통합 문서와 다르면 까닭(글자), 같으면 $null.
       칸 · 시트를 옮기는 앱은 날짜를 새 기준으로 안 고친다. 평문의 수가 날짜인가는 받는 칸의 표시 형식까지 봐야 갈려, 날짜 칸이 안 보여도 거절한다 #>
    $come, $have = [bool]$Come1904, [bool]$Document.Date1904
    if ($come -eq $have) { return $null }
    return ($DATE_BASE_DIFFERS -f $Label, $XL_BASE_WORDS[$come], $XL_BASE_WORDS[$have], $XL_EPOCH_NAMES[$have])
}

function Invoke-ExcelQuiet($Application, [scriptblock]$Step) {
    <# 엑셀 물음 창(링크 · 호환 · 이름 부딪침 · 시트 걷기 · 행 넣기)을 끄고 ``Step`` 을 부른 뒤 그 값을 되돌린다 — 물음 창이 손을 묶지 않게.
       ``Step`` 의 답을 낸다. 문서함 판의 엑셀은 사람의 것이라 끈 채 끊기면(부르는 쪽의 시한) 그 값이 남는다 — 물음이 뜨는 바꿀 것만 부른다 #>
    $alerts = $Application.DisplayAlerts
    $Application.DisplayAlerts = $false
    try { return (& $Step) } finally { $Application.DisplayAlerts = $alerts }
}

function Test-MergeTail($Cell, [int]$Col) {
    <# 칸(``Col`` 열)이 병합 안인데 병합의 첫 열이 아닌가 — 그런 칸은 값을 받지 않는다 #>
    return ([bool]$Cell.MergeCells -and [int]$Cell.MergeArea.Column -ne $Col)
}

function Get-PlanSheet($Document, [string]$Name) {
    <# 고칠 시트 — 이름 ``Name`` 의 워크시트, 없으면 있는 시트를 댄 까닭(글자). 문서를 안 건드린다 #>
    $sheet = $null
    try { $sheet = $Document.Worksheets.Item($Name) } catch { }
    if ($null -eq $sheet) { return "시트 「$Name」 가 없다 — 있는 시트: $(@($Document.Worksheets | ForEach-Object { [string]$_.Name }) -join ' · ')" }
    return $sheet
}

function Get-SheetLockRefusal($Sheet, [string]$What) {
    <# 시트의 행 짜임을 바꾸기 전에 — 보호됐거나 자동 필터가 행을 숨겼으면 까닭(글자), 아니면 $null. ``What`` 은 막힌 일(「행을 넣을」) #>
    $name = [string]$Sheet.Name
    if ($Sheet.ProtectContents) { return "시트 「$name」 가 보호돼 $What 수 없다 — 사람이 보호를 풀거나 창에서 고친다" }
    if ($Sheet.FilterMode) { return "시트 「$name」 의 자동 필터가 행을 숨겼다 — 숨은 행 사이에서는 자리가 어긋난다. 사람이 필터를 다 풀어 보인 뒤 다시 부른다" }
    return $null
}

# ── 칸 쓰기 ────────────────────────────────────────────────────────────────────────────

function Get-ColumnNumber($Sheet, [string]$Col) {
    <# 열 글자(A · AA)의 열 번호 — 앱이 모르는 열이면 까닭(글자) #>
    try { return [int]$Sheet.Range("${Col}1").Column } catch { return "열 「$Col」 이 엑셀에 없다" }
}

function Test-CellHolds($Cell, $Value, [bool]$Literal = $false) {
    <# 칸이 그 값(글 · 수 · 참거짓 · null · ``=`` 수식)을 들었나 — 이미 들었나를 가린다. ``Literal`` 은 ``=`` 로 시작해도 글이라는 표시다. 글과 수식은 글자가
       같아도 다른 것이라, 수식을 청하면 수식 칸만 · 글을 청하면 수식 아닌 칸만 든 것이다 #>
    if ($null -eq $Value -or ($Value -is [string] -and $Value -eq '')) { return $null -eq $Cell.Value2 }
    # 앱은 수식 글을 고쳐 둔다(함수 이름을 대문자로) — 대소문자를 안 가린다
    if ($Value -is [string] -and -not $Literal -and $Value.StartsWith('=')) {
        return [bool]$Cell.HasFormula -and ([string]$Cell.Formula) -eq $Value
    }
    if ($Value -is [string] -and [bool]$Cell.HasFormula) { return $false }
    return (Test-StoredHolds $Cell.Value2 $Value)
}

function Test-StoredHolds($Now, $Value) {
    <# 저장된 값(``Now`` — Value2)이 ops 의 값(글 · 참거짓 · 수)을 들었나 — 글은 대소문자까지 같고, 참거짓은 참거짓끼리, 수는 Double 로 견준다. 셈 #>
    if ($Value -is [string]) { return $Now -is [string] -and $Now -ceq $Value }
    if ($Value -is [bool]) { return $Now -is [bool] -and $Now -eq $Value }
    return $Now -is [double] -and $Now -eq [double]$Value
}

function Test-CellValid($Cell) {
    <# 칸의 값이 그 칸의 입력 규칙에 맞나 — 입력 규칙이 없는 칸도 참이다 #>
    $valid = $true
    try { $valid = [bool]$Cell.Validation.Value } catch { }   # 입력 규칙이 없는 칸도 참을 준다
    return $valid
}

function Set-CellTo($Cell, $Value) {
    <# 칸에 값을 쓴다 — null · 빈 글은 비우고, ``=`` 로 시작하면 수식, 글은 글로(앞에 「'」 를 붙여 앱이 수 · 날짜로 바꾸지 않게),
       수 · 참거짓은 그대로. 칸은 병합의 첫 칸이거나 병합 밖이다(부르는 쪽이 가렸다) #>
    if ($null -eq $Value -or ($Value -is [string] -and $Value -eq '')) { Clear-CellContent $Cell; return }
    if ($Value -is [string] -and $Value.StartsWith('=')) { $Cell.Formula = $Value; return }
    if ($Value -is [string]) { $Cell.Value2 = $XL_TEXT_MARK + $Value; return }
    if ($Value -is [bool]) { $Cell.Value2 = $Value; return }
    $Cell.Value2 = [double]$Value
}

function Clear-CellContent($Cell) {
    <# 칸의 값만 비운다(서식은 남는다). ⚠ 병합의 첫 칸 하나만 비우면 앱이 던진다 — 병합이면 병합 전체를 비운다 #>
    if ($Cell.MergeCells) { [void]$Cell.MergeArea.ClearContents() } else { [void]$Cell.ClearContents() }
}

function ConvertTo-CellInput($Value) {
    <# ops 가 칸에 주는 값 → @{ Value(머리의 「'」 를 뗀 것); Literal(그 「'」 가 있었나 — 있으면 「=」 로 시작해도 글이다) }. 셈 #>
    $literal = $Value -is [string] -and $Value.StartsWith($XL_TEXT_MARK)
    return @{ Value = $(if ($literal) { $Value.Substring($XL_TEXT_MARK.Length) } else { $Value }); Literal = $literal }
}

function Get-NumberTextRefusal($Sheet, $Given, [string]$Where) {
    <# 칸에 줄 값(``Given`` — ConvertTo-CellInput)이 앱이 수로 읽는 글이면 그 까닭(글자), 아니면 $null. ``Where`` 는 까닭 머리의 자리(「B5 에」)다. 수로 들면
       글자를 잃는 번호($XL_CODE_TEXT)에는 글로 두는 길만 댄다. 문서를 안 건드린다 #>
    $value = $Given.Value
    if ($Given.Literal -or $value -isnot [string] -or $value.StartsWith('=')) { return $null }
    $number = ConvertFrom-ShownNumber $Sheet $value
    if ($null -eq $number) { return $null }
    if ($value.Trim() -match $XL_CODE_TEXT) {
        return "$Where 준 글 「$value」 를 엑셀은 수 $number 로 읽는다 — 수로 들면 앞자리 0 이나 열다섯 자리 뒤 숫자를 잃는 번호다. " +
               "「$XL_TEXT_MARK$value」 처럼 머리에 「$XL_TEXT_MARK」 를 붙여 글로 준다"
    }
    return "$Where 준 글 「$value」 를 엑셀은 수 $number 로 읽는다 — 글로 들면 합계가 그 칸을 말없이 빼고 센다. 수로 쓰려면 " +
           "따옴표 없는 수 $number 를(칸의 표시 형식대로 보인다), 글로 두려면 「$XL_TEXT_MARK$value」 처럼 머리에 「$XL_TEXT_MARK」 를 붙여 준다"
}

function Write-CellValues($Spots) {
    <# 칸마다 값을 쓴다(Set-CellTo) — 앱이 쓰기를 막으면(수식 꼴이 틀렸다 따위) 그 까닭 하나(글자)를 내고 멈춘다. 다 쓰면 아무것도 안 낸다 #>
    foreach ($spot in $Spots) {
        try {
            # 「'」 로 밝힌 글은 「=」 로 시작해도 글이다 — 칸 쓰기 손(Set-CellTo)은 「=」 글을 수식으로 쓴다
            if ($spot.Literal) { $spot.Cell.Value2 = $XL_TEXT_MARK + $spot.Value } else { Set-CellTo $spot.Cell $spot.Value }
        }
        catch { return "$($spot.Address) 에 「$($spot.Value)」 를 엑셀이 안 받았다: $($_.Exception.Message)" }
    }
}

function Get-CellsProblems($Written) {
    <# 쓴 칸(``Written`` — 이 부름이 값을 바꾼 칸)을 되돌릴 까닭들(글자) — 오류 값 · 입력 규칙 어긋남. 없으면 빈 모음 #>
    foreach ($spot in $Written) {
        if ($spot.Cell.HasFormula -and $spot.Cell.Value2 -is [int]) { "$($spot.Address) 의 수식이 오류 값 $([string]$spot.Cell.Text) 를 낸다" }
        if ($null -ne $spot.Value) {
            if (-not (Test-CellValid $spot.Cell)) { "$($spot.Address) 의 값 「$($spot.Value)」 이 그 칸의 입력 규칙에 안 맞는다" }
        }
    }
}

function Get-TextFormatRefusal($Cell, [string]$Lead = '') {
    <# 수식을 줄 칸의 표시 형식이 텍스트면 못 쓸 까닭(글자) — 아니면 $null. 앱은 거기 쓴 수식을 셈하지 않는 글로 두고, 셈하던 수식도 고쳐 쓰면 글이
       된다. 표시 형식은 사람의 것이라 바꾸지 않는다. ``Lead`` 는 까닭의 칸 주소 앞에 붙일 말이다 #>
    if ($Cell.NumberFormat -ne $XL_TEXT_FORMAT) { return $null }
    return "$Lead$($Cell.Address($false, $false)) 의 표시 형식이 텍스트라 수식을 쓰면 셈하지 않고 글로 남는다 — 사람이 창에서 표시 형식을 바꾼 뒤 다시 부른다"
}

function Get-RangeRefusal($Sheet, [int]$Top, [int]$Left, [int]$Rows, [int]$Cols, [scriptblock]$Given, [scriptblock]$Formula) {
    <# 시트의 네모 범위(``Top`` · ``Left`` 에서 ``Rows`` × ``Cols``)에 값 · 수식을 쓰기 전에 못 쓸 까닭(글자) — 없으면 $null. ``Given`` ·
       ``Formula`` 는 (행, 열 — 범위 안 1 부터) → 그 칸에 값을 주나 · 수식을 주나. 칸 쓰기 · 범위 붓기가 함께 쓰는 한 벌이다: 값을 주는 병합 꼬리 ·
       범위 밖으로 걸친 병합(칸 둘 넘는 범위만 — 칸 하나에 쓰면 병합의 첫 칸이 병합째 받는다) · 보호된 시트의 잠긴 칸 · 자동 필터가 숨긴 행 ·
       배열 수식 · 피벗 안 · 수식을 주는 텍스트 칸 · 수식을 주는 표(ListObject) 안 칸. 범위째 물어 없으면 칸을 안 훑고, 있을 때만 그 칸을 찾는다. 문서를 안 건드린다 #>
    $bottom, $right = ($Top + $Rows - 1), ($Left + $Cols - 1)
    $one = $Rows * $Cols -eq 1
    # 칸 하나면 칸이다 — 범위째 묻는 속성(병합 · 잠금 · 배열)은 칸과 범위가 같은 이름이다
    $block = if ($one) { $Sheet.Cells.Item($Top, $Left) } else { $Sheet.Range($Sheet.Cells.Item($Top, $Left), $Sheet.Cells.Item($bottom, $right)) }
    $cellAt = { param($r, $c) $Sheet.Cells.Item($Top + $r - 1, $Left + $c - 1) }
    $name = [string]$Sheet.Name
    # 범위째 물은 참거짓 속성은 칸마다 다르면 빈 값(DBNull)을 준다 — 거짓이 아니면 칸을 훑는다
    if ($block.MergeCells -ne $false) {
        for ($r = 1; $r -le $Rows; $r++) { for ($c = 1; $c -le $Cols; $c++) {
            $cell = & $cellAt $r $c
            if (-not $cell.MergeCells) { continue }
            $area = $cell.MergeArea
            $address = [string]$cell.Address($false, $false)
            $head = [string]$area.Cells.Item(1, 1).Address($false, $false)
            $span = [string]$area.Address($false, $false)
            if (-not $one -and ($area.Row -lt $Top -or $area.Column -lt $Left -or $area.Row + $area.Rows.Count - 1 -gt $bottom -or
                                $area.Column + $area.Columns.Count - 1 -gt $right)) {
                return "$address 의 병합($span)이 쓸 범위 밖으로 걸친다 — 병합째 범위에 들게 범위를 준다"
            }
            if ($head -ne $address -and (& $Given $r $c)) { return "$address 는 병합($span) 안의 첫 칸이 아니다 — 병합의 첫 칸 $head 에 준다" }
        } }
    }
    if ($Sheet.ProtectContents -and $block.Locked -ne $false) {
        for ($r = 1; $r -le $Rows; $r++) { for ($c = 1; $c -le $Cols; $c++) {
            $cell = & $cellAt $r $c
            if ($cell.Locked) { return "$($cell.Address($false, $false)) 는 보호된 시트 「$name」 의 잠긴 칸이다 — 사람이 보호를 풀거나 창에서 고친다" }
        } }
    }
    if ($Sheet.FilterMode) {
        for ($r = 1; $r -le $Rows; $r++) {
            $cell = & $cellAt $r 1
            if ($cell.EntireRow.Hidden) { return "$($cell.Address($false, $false)) 는 자동 필터가 숨긴 행에 있다 — 미리 보기에서 안 보인다. 사람이 필터를 풀어 보인 뒤 다시 부른다" }
        }
    }
    if ($block.HasArray -ne $false) {
        for ($r = 1; $r -le $Rows; $r++) { for ($c = 1; $c -le $Cols; $c++) {
            $cell = & $cellAt $r $c
            if ($cell.HasArray) { return "$($cell.Address($false, $false)) 는 배열 수식($($cell.CurrentArray.Address($false, $false))) 안이다 — 사람이 창에서 배열 수식째 고친다" }
        } }
    }
    # 칸마다 표시 형식이 다르면 범위째 물은 것이 글자가 아니다
    if ($block.NumberFormat -isnot [string] -or $block.NumberFormat -eq $XL_TEXT_FORMAT) {
        for ($r = 1; $r -le $Rows; $r++) { for ($c = 1; $c -le $Cols; $c++) {
            if (-not (& $Formula $r $c)) { continue }
            $why = Get-TextFormatRefusal (& $cellAt $r $c)
            if ($why) { return $why }
        } }
    }
    foreach ($pt in @($Sheet.PivotTables())) {
        $hit = $Sheet.Application.Intersect($pt.TableRange2, $block)
        if ($null -ne $hit) { return "$($hit.Cells.Item(1, 1).Address($false, $false)) 는 피벗 「$($pt.Name)」 안이다 — 피벗 값은 원본을 고치고 새로 고친다" }
    }
    for ($i = 1; $i -le $Sheet.ListObjects.Count; $i++) {
        $table = $Sheet.ListObjects.Item($i)
        $hit = $Sheet.Application.Intersect($table.Range, $block)
        if ($null -eq $hit) { continue }
        # ⚠ 표의 열에 수식을 쓰면 앱이 그 열의 다른 행까지 같은 수식으로 덮는다(계산된 열) — 쓴 칸만 되돌려서는 못 걷는다
        for ($r = $hit.Row; $r -lt $hit.Row + $hit.Rows.Count; $r++) { for ($c = $hit.Column; $c -lt $hit.Column + $hit.Columns.Count; $c++) {
            if (& $Formula ($r - $Top + 1) ($c - $Left + 1)) {
                return "$($Sheet.Cells.Item($r, $c).Address($false, $false)) 는 표 「$($table.Name)」 안이다 — 표의 열에 수식을 쓰면 엑셀이 그 열 전체를 같은 " +
                       '수식으로 채운다. 사람이 창에서 고친다'
            }
        } }
    }
    return $null
}

# ── 행 넣기 — 빈 행을 넣고 걷는다(행 더하기 · 범위 붓기가 함께 쓴다) ─────────────────────────────────

function Add-SheetRows($Plan) {
    <# 넣을 자리(``Plan`` — @{ Sheet; At; N } — ``At`` 부터 ``N`` 행)에 빈 행을 넣는다 — 아래 행은 밀리고 새 행은 위 행의 서식을 받는다(곧 본보기 행으로 덮는다).
       앱이 막으면 까닭(글자), 넣었으면 $null.
       ⚠ 되돌리는 걸음(Invoke-MeasuredEdit) 밖에서 부른다 — 앱이 못 넣은 판을 걷으면(Remove-AddedRows) 그 자리의 사람 행이 지워진다 #>
    $sheet = $Plan.Sheet
    try { [void]$sheet.Range($sheet.Rows.Item($Plan.At), $sheet.Rows.Item($Plan.At + $Plan.N - 1)).EntireRow.Insert($XL_SHIFT_DOWN, $XL_FORMAT_FROM_LEFT_OR_ABOVE) }
    catch { return "엑셀이 시트 「$($sheet.Name)」 $($Plan.At) 행 앞에 행을 못 넣었다(표 · 피벗 · 배열 수식이 그 자리를 가로지르면 앱이 막는다): $($_.Exception.Message)" }
    return $null
}

function Remove-AddedRows($Plan) {
    <# 넣은 행(``Plan.At`` 부터 ``Plan.N`` 행)을 걷는다 — 걷었으면 참. 행을 넣기 전의 시트로 돌아간다(옮았던 수식 · 범위도 제자리로 온다) #>
    $sheet = $Plan.Sheet
    try {
        [void]$sheet.Range($sheet.Rows.Item($Plan.At), $sheet.Rows.Item($Plan.At + $Plan.N - 1)).EntireRow.Delete()
        return $true
    } catch { return $false }
}

# ── 셈하는 자리 — 수식 칸 값의 사진 · 피벗 원본 ────────────────────────────────────────────

function Get-FormulaValues($Document, [string]$Skip = '', [int]$Top = 0, [int]$Bottom = 0) {
    <# 통합 문서의 수식 칸마다 값 — 「시트 이름」 탭 「행」 탭 「열」 → 값의 글(오류 값은 $XL_ERROR_MARK 를 머리에 단다). 시트 ``Skip`` 의
       ``Top`` ~ ``Bottom`` 행은 뺀다(안 주면 다 든다). 읽기 전에 시트마다 두 번 셈한다 — 셈을 손으로 돌리는 문서에서도 다른 시트를
       거친 값까지 지금 값이다. 수식 칸은 앱에 물어 고르고(SpecialCells), 앱이 던지면(수식 칸이 없다 · 보호된 시트 · 그 밖) 자료 범위
       (Get-SheetDataRange)의 수식 글을 통째로 읽어 고른다 — 던짐의 까닭을 「수식 칸 없음」으로 읽지 않는다. 끝 칸을 못 세면 던진다 #>
    foreach ($pass in 1, 2) { foreach ($ws in @($Document.Worksheets)) { [void]$ws.Calculate() } }
    $values = @{}
    foreach ($ws in @($Document.Worksheets)) {
        $name = [string]$ws.Name
        $cells = $null
        try { $cells = $ws.UsedRange.SpecialCells($XL_CELL_TYPE_FORMULAS) } catch { }
        if ($null -ne $cells) {
            foreach ($area in @($cells.Areas)) {
                Add-GridValues $values $name (Get-CellGrid $area 'Value2') $null ([int]$area.Row) ([int]$area.Column) $Skip $Top $Bottom
            }
            continue
        }
        # 쓰인 범위가 아니라 자료 범위다 — 서식이 시트 끝까지 끌린 시트에서 쓰인 범위는 자료의 수천 배다(Get-SheetLastCell 머리)
        $data = Get-SheetDataRange $ws
        if ($null -eq $data) { continue }
        Add-GridValues $values $name (Get-CellGrid $data 'Value2') (Get-CellGrid $data 'Formula') 1 1 $Skip $Top $Bottom
    }
    return $values
}

function Get-CellKey([string]$Sheet, [int]$Row, [int]$Col) {
    <# 수식 칸 값의 사진(Get-FormulaValues)이 칸을 가리키는 열쇠 — 「시트」 탭 「행」 탭 「열」. Get-ChangedFormulas 가 같은 꼴을 푼다 #>
    return "$Sheet`t$Row`t$Col"
}

function Add-GridValues($Values, [string]$Name, $Grid, $Formulas, [int]$AreaTop, [int]$AreaLeft, [string]$Skip, [int]$Top, [int]$Bottom) {
    <# 격자(``Grid`` — Get-CellGrid 의 값)의 칸 값을 ``Values`` 에 더한다 — 열쇠는 Get-FormulaValues 의 꼴, 오류 값(앱은 Int32 로 준다)은
       $XL_ERROR_MARK 를 머리에 단다. ``Formulas``(같은 범위의 수식 글 격자)를 주면 수식 칸만, 안 주면 다 더한다. 시트 ``Skip`` 의 ``Top`` ~
       ``Bottom`` 행은 뺀다 #>
    for ($r = 1; $r -le $Grid.GetLength(0); $r++) {
        $row = $AreaTop + $r - 1
        if ($Name -eq $Skip -and $row -ge $Top -and $row -le $Bottom) { continue }
        for ($c = 1; $c -le $Grid.GetLength(1); $c++) {
            if ($null -ne $Formulas -and -not ([string]$Formulas[$r, $c]).StartsWith('=')) { continue }
            $value = $Grid[$r, $c]
            $Values[(Get-CellKey $Name $row ($AreaLeft + $c - 1))] = if ($value -is [int]) { "$XL_ERROR_MARK$value" } else { [string]$value }
        }
    }
}

function Get-ChangedFormulas($Before, $Base, $After) {
    <# 수식 칸 값의 사진 셋(Get-FormulaValues — 고치기 전 두 번 · 고친 뒤)에서 값이 바뀐 칸 — @{ Sheet; Row; Col; Error(고친 뒤 오류 값인가) }
       들. 고치기 전 두 사진이 다른 칸(NOW · RAND 같은 휘발 함수)은 뺀다. 고친 뒤 사진에 없는 칸(그 사이 걷힌 칸)은 안 센다 #>
    foreach ($key in $Base.Keys) {
        if ($Before[$key] -cne $Base[$key] -or -not $After.ContainsKey($key) -or $After[$key] -ceq $Base[$key]) { continue }
        $ws, $r, $c = $key -split "`t"
        @{ Sheet = $ws; Row = [int]$r; Col = [int]$c; Error = ([string]$After[$key]).StartsWith($XL_ERROR_MARK) -and -not ([string]$Base[$key]).StartsWith($XL_ERROR_MARK) }
    }
}

function Get-EditReach($Document, $Probe, $After, [scriptblock]$IsMine) {
    <# 고침이 닿은 다른 수식 칸 — @{ Problems(새로 오류 값이 된 칸을 대는 까닭 — 없으면 빈 모음); Moved(값이 바뀐 칸의 「시트!A1」 글들) }. ``Probe`` 는 고치기
       전의 두 사진(@{ Before; Base }), ``After`` 는 고친 뒤의 사진(Get-FormulaValues), ``IsMine`` 은 칸(@{ Sheet; Row; Col })을 받아 이 고침이 쓴 칸인가를
       낸다 — 쓴 칸은 뺀다 #>
    $cells = @(Get-ChangedFormulas $Probe.Before $Probe.Base $After | Where-Object { -not (& $IsMine $_) })
    $broken = @($cells | Where-Object { $_.Error })
    $problems = @(if ($broken.Count) { "다른 수식 칸이 오류 값이 됐다 — $(@(Get-CellWords $Document $broken) -join ' · ')" })
    return @{ Problems = $problems; Moved = @(Get-CellWords $Document $cells) }
}

function Get-GrownProblems($Document, $Old, $After, $Plan) {
    <# 행을 넣은 고침이 새로 오류 값으로 만든 수식 칸을 대는 까닭 — 없으면 아무것도 안 낸다. ``Old`` 는 행을 넣기 **전**의 사진, ``After`` 는 다 고친 뒤의
       사진(Get-FormulaValues), ``Plan`` 은 넣은 자리(@{ Sheet; At; N })다 — 넣은 행 밑의 칸은 넣은 수만큼 올려 견준다. 넣은 뒤에 뜬 바탕 사진과
       견주면(Get-EditReach) 본뜬 수식이 빈 칸을 읽어 낸 오류와 그것을 더한 합계의 오류가 바탕에 이미 들어 안 걸린다. 넣은 행의 칸은 안 센다 #>
    $name = [string]$Plan.Sheet.Name
    $broken = @(foreach ($key in $After.Keys) {
        if (-not ([string]$After[$key]).StartsWith($XL_ERROR_MARK)) { continue }
        $ws, $r, $c = $key -split "`t"
        $was = [int]$r
        if ($ws -eq $name -and $was -ge $Plan.At) {
            if ($was -lt $Plan.At + $Plan.N) { continue }
            $was -= $Plan.N
        }
        if (([string]$Old[(Get-CellKey $ws $was $c)]).StartsWith($XL_ERROR_MARK)) { continue }
        @{ Sheet = $ws; Row = [int]$r; Col = [int]$c }
    })
    if (-not $broken.Count) { return }
    "행을 넣은 뒤 다른 수식 칸이 오류 값이 됐다 — $(Format-ShownList @(Get-CellWords $Document $broken) '곳'). 넣은 행에 본뜬 수식이 빈 칸을 읽어 난 오류면 그 칸의 값을 함께 준다"
}

function Get-CellWords($Document, $Cells) {
    <# 칸들(@{ Sheet; Row; Col } 들)을 「시트!A1」 글들로 — 시트 · 행 · 열 차례 #>
    @($Cells | Sort-Object { $_.Sheet }, { $_.Row }, { $_.Col } | ForEach-Object {
        "$($_.Sheet)!$([string]$Document.Worksheets.Item($_.Sheet).Cells.Item($_.Row, $_.Col).Address($false, $false))"
    })
}

function Get-PivotsOver($Document, [string]$Sheet, $Spans, $Skip = @()) {
    <# 원본이 시트 ``Sheet`` 의 ``Spans``(@{ Top; Bottom } 들 — 행 묶음) 가운데 하나를 품는 피벗들 — 묶음 차례마다 「피벗 「이름」(놓인 시트)」 글들(여러
       묶음에 걸리면 되풀이). 피벗은 새로 고칠 때에야 값이 바뀌어 수식 값 견주기에 안 걸린다 — 원본 범위로 가린다. 피벗마다 원본을 한 번만 묻는다.
       원본을 모르는 피벗은 던진다(Get-PivotSourceText). ``Skip``(시트 이름들)에 놓인 피벗은 안 묻는다 — 그 시트와 함께 사라질 피벗이다 #>
    $pivots = @(foreach ($p in @(Get-AllPivots $Document)) {
        if ($Skip -contains $p.Sheet) { continue }
        $text = Get-PivotSourceText $p.Table $p.Sheet
        if (-not $text) { continue }
        $rows = Get-SourceRows $Document $text
        if ($null -eq $rows -or $rows.Sheet -ne $Sheet) { continue }
        @{ Rows = $rows; Word = "피벗 「$($p.Table.Name)」($($p.Sheet))" }
    })
    foreach ($span in @($Spans)) {
        foreach ($p in $pivots) {
            if ($p.Rows.Top -le $span.Bottom -and ($p.Rows.Bottom -eq 0 -or $p.Rows.Bottom -ge $span.Top)) { $p.Word }
        }
    }
}

function Get-PivotRefusal($Document, [string]$Sheet, $Spans, [ref]$Found, $Skip = @()) {
    <# 손대기 전의 길목 — 고칠 행 묶음(``Spans``)을 읽는 피벗을 묻다가 원본을 모르는 피벗이 던지면 거절하는 글($PIVOT_UNKNOWN_REFUSAL), 아니면
       $null. 읽는 피벗 글들은 ``Found`` 에 싣는다(안 받으면 버린다). ``Skip`` 은 Get-PivotsOver 의 것이다. 문서를 안 건드린다 #>
    try { $words = @(Get-PivotsOver $Document $Sheet $Spans $Skip) | Select-Object -Unique }
    catch { return ($PIVOT_UNKNOWN_REFUSAL -f $_.Exception.Message) }
    if ($null -ne $Found) { $Found.Value = @($words) }
    return $null
}

# ── 갈아 끼우면 사라질 꾸밈 ──────────────────────────────────────────────────────────────────

function Get-DesignLoss($Document, $Names, [bool]$Objects) {
    <# 시트들(``Names`` — 이름들, $null 이면 모든 워크시트와 차트 시트)을 갈면 사라질 사람의 꾸밈 — 「차트 N 개(시트 …)」 · 「표 N 개(…)」 ·
       「그림 · 도형 N 개(…)」(``Objects`` 면 — 시트째 걷는 판) · 「메모 N 개(…)」 · 「입력 규칙(…)」 · 「조건부 서식(…)」 글들, 없으면 빈 모음. 입력 규칙은 걸린 칸을 앱에 묻는다
       (SpecialCells — 없으면 던진다). ⚠ 보호된 시트는 그 물음 자체를 앱이 거절해 「없다」와 못 가른다 — 있다고 본다(꾸밈을 말없이 잃지
       않게). 문서를 안 건드린다 #>
    $found = [ordered]@{ '차트' = @{}; '표' = @{}; '그림 · 도형' = @{}; '메모' = @{}; '입력 규칙' = @{}; '조건부 서식' = @{} }
    $sheets = if ($null -eq $Names) { @($Document.Worksheets) } else { @($Names | ForEach-Object { $Document.Worksheets.Item($_) }) }
    foreach ($ws in $sheets) {
        $name = [string]$ws.Name
        if ($Objects) {
            if ($ws.ChartObjects().Count) { $found['차트'][$name] = [int]$ws.ChartObjects().Count }
            if ($ws.ListObjects.Count) { $found['표'][$name] = [int]$ws.ListObjects.Count }
            $drawn = @(@($ws.Shapes) | Where-Object { Test-DrawnShape $_ }).Count
            if ($drawn) { $found['그림 · 도형'][$name] = $drawn }
        }
        # 답글이 달리는 메모는 옛 메모 모음에 안 들고 따로 있다 — 그 모음이 없는 옛 엑셀은 빈 값을 준다
        $notes = [int]$ws.Comments.Count + [int]$ws.CommentsThreaded.Count
        if ($notes) { $found['메모'][$name] = $notes }
        $rules = $false
        try { $rules = $null -ne $ws.Cells.SpecialCells($XL_CELL_TYPE_ALL_VALIDATION) } catch { $rules = [bool]$ws.ProtectContents }
        if ($rules) { $found['입력 규칙'][$name] = 1 }
        if ($ws.Cells.FormatConditions.Count) { $found['조건부 서식'][$name] = 1 }
    }
    if ($Objects -and $null -eq $Names) { foreach ($c in @($Document.Charts)) { $found['차트']["차트 시트 $($c.Name)"] = 1 } }
    foreach ($kind in $found.Keys) {
        $at = $found[$kind]
        if (-not $at.Count) { continue }
        $count = ($at.Values | Measure-Object -Sum).Sum
        $label = if ($kind -eq '입력 규칙' -or $kind -eq '조건부 서식') { $kind } else { "$kind $count 개" }
        "$label($(@($at.Keys) -join ' · '))"
    }
}

function Test-DrawnShape($Shape) {
    <# 시트의 도형 하나가 사람이 놓은 그림 · 도형 · 단추인가 — 차트 · 칸 메모는 따로 세어 빼고, 앱이 필터 · 드롭다운에 세우는 목록 컨트롤(놓인 칸이
       없다)도 뺀다 #>
    $kind = [int]$Shape.Type
    if ($kind -eq $MSO_CHART -or $kind -eq $MSO_COMMENT) { return $false }
    if ($kind -ne $MSO_FORM_CONTROL) { return $true }
    try { return $null -ne $Shape.TopLeftCell } catch { return $false }
}

# ── 피벗 원본 ──────────────────────────────────────────────────────────────────────────

function Get-AllPivots($Document) {
    <# 통합 문서의 피벗마다 @{ Table; Sheet(놓인 시트 이름); Cache(캐시 번호) } #>
    foreach ($ws in @($Document.Worksheets)) {
        foreach ($pt in @($ws.PivotTables())) { @{ Table = $pt; Sheet = [string]$ws.Name; Cache = [int]$pt.CacheIndex } }
    }
}

function Get-PivotSourceText($Table, [string]$Sheet) {
    <# 피벗 원본의 글 — 캐시가 워크시트 범위 원본($XL_DATABASE)이면 그 글(범위 · 이름 · 표)이고, 바깥 · 데이터 모델 원본은 글로 못 읽어 빈
       글자다(시트를 안 가리킨다). 원본 꼴이나 범위 원본의 글을 엑셀이 안 주면 던진다 — 원본을 모르는 피벗은 다시 걸지도 그 둘레를 지키지도
       못한다. 속성 받기가 지면 던지지 않고 빈 값이 오므로 그 값으로도 가른다 #>
    $kind = $null
    try { $kind = $Table.PivotCache().SourceType } catch { }
    if ($null -eq $kind) { throw "피벗 「$($Table.Name)」($Sheet)의 원본 꼴을 엑셀이 안 줬다 — 원본을 모르면 다시 걸지도 둘레를 지키지도 못한다" }
    if ([int]$kind -ne $XL_DATABASE) { return '' }
    $source = $null
    try { $source = [string]$Table.SourceData } catch { }
    if (-not $source) { throw "피벗 「$($Table.Name)」($Sheet)의 원본 범위를 엑셀이 안 줬다 — 원본을 모르면 다시 걸지도 둘레를 지키지도 못한다" }
    return $source
}

function Get-PivotSourceSheet([string]$SourceData) {
    <# 피벗 원본 글이 이 통합 문서의 시트 범위면 @{ Sheet; Top; Left; Bottom; Right; Whole }, 아니면 $null(이름 · 표 · 바깥 자료).
       열 통째(``Whole``)면 머리는 1 행이고 끝 행이 없다 — 새 행을 저절로 품으니 다시 걸지 않고 새로 고치기만 한다 #>
    $m = [regex]::Match($SourceData, $PIVOT_SOURCE)
    if (-not $m.Success) { return $null }
    $sheet = if ($m.Groups[1].Success) { $m.Groups[1].Value -replace "''", "'" } else { $m.Groups[2].Value }
    if ($m.Groups[7].Success) {
        return @{ Sheet = $sheet; Top = 1; Left = [int]$m.Groups[7].Value; Bottom = 0; Right = [int]$m.Groups[8].Value; Whole = $true }
    }
    return @{ Sheet = $sheet; Top = [int]$m.Groups[3].Value; Left = [int]$m.Groups[4].Value
              Bottom = [int]$m.Groups[5].Value; Right = [int]$m.Groups[6].Value; Whole = $false }
}

function Get-SourceRows($Document, [string]$Source) {
    <# 피벗 원본 글이 가리키는 시트 행 — @{ Sheet; Top; Bottom(열 통째면 0) }, 시트 범위 · 이름 · 표(ListObject)가 아니면 $null #>
    $range = Get-PivotSourceSheet $Source
    if ($null -ne $range) { return @{ Sheet = $range.Sheet; Top = $range.Top; Bottom = $range.Bottom } }
    $target = $null
    try { $target = $Document.Names.Item($Source).RefersToRange } catch { }
    if ($null -eq $target) {
        foreach ($ws in @($Document.Worksheets)) {
            foreach ($table in @($ws.ListObjects)) { if ([string]$table.Name -eq $Source) { $target = $table.Range } }
        }
    }
    if ($null -eq $target) { return $null }
    return @{ Sheet = [string]$target.Worksheet.Name; Top = [int]$target.Row; Bottom = [int]$target.Row + [int]$target.Rows.Count - 1 }
}

# ── 통합 문서 이름 ──────────────────────────────────────────────────────────────────────

function Get-BookNames($Document) {
    <# 통합 문서 범위의 이름들 — 되돌릴 때 다시 세울 @{ Name; RefersTo; Visible }. 시트 범위 이름(「시트!이름」)은 시트와 함께 가고 온다 #>
    foreach ($n in @($Document.Names)) {
        if ($n.Name -notmatch '!') { @{ Name = $n.Name; RefersTo = $n.RefersTo; Visible = [bool]$n.Visible } }
        Release-ComObject $n
    }
}

function Get-NameMeanings($Book, [bool]$Own) {
    <# 통합 문서 범위 이름마다 뜻 — @{ Name; RefersTo; Own(그 통합 문서의 시트를 가리키나) } 들. ``Own`` 이 거짓이면 다 거짓이다.
       시트를 가리키나는 글을 풀지 않고 앱에게 묻는다 — 시트 이름을 모두 비킨 이름으로 바꿔 RefersTo 가 따라 바뀌면 시트를 가리킨다
       (따옴표 든 시트 이름 · OFFSET 같은 수식 이름도 앱이 푼다). 시트 이름을 다 못 바꾸면(구조 보호) 시트 참조의 표(「!」)가 든 이름은
       시트를 가리킨다고 친다 — 부딪치면 멈추는 쪽이다. ⚠ 시트 이름을 바꾸므로 사람의 문서가 아닌 임시 사본(Open-SourceCopy)에만
       ``Own`` 을 준다 #>
    $names = @(Get-BookNames $Book)
    if (-not $Own) { return @($names | ForEach-Object { @{ Name = $_.Name; RefersTo = $_.RefersTo; Own = $false } }) }
    $moved = $true
    try { Move-OldSheetsAside $Book } catch { $moved = $false }
    $after = @{}
    foreach ($n in @(Get-BookNames $Book)) { $after[$n.Name] = $n.RefersTo }
    return @($names | ForEach-Object {
        $own = $after[$_.Name] -cne $_.RefersTo -or (-not $moved -and ([string]$_.RefersTo).Contains('!'))
        @{ Name = $_.Name; RefersTo = $_.RefersTo; Own = $own }
    })
}

function Find-NameClash($Have, $Come, [string]$From) {
    <# 들어올 이름(``Come`` — Get-NameMeanings)이 받는 쪽(``Have`` — 이름 → @{ RefersTo; Own; From })에 다른 뜻으로 이미 있으면 까닭(글자),
       없으면 빈 글자. 앱은 같은 이름이면 받는 쪽의 뜻을 남겨, 옮긴 수식 · 차트가 그 이름을 쓰면 말없이 받는 쪽의 범위를 셈한다. 들일
       시트를 가리키는 이름(Own)은 들이면 새 시트를 가리키니 받는 쪽의 어떤 이름과도 뜻이 다르다 — 글이 같아도 받는 쪽의 같은 이름 시트를
       가리킨다. 안 부딪친 이름은 ``Have`` 에 더해 뒤에 들어올 파일이 견준다. 해시 열쇠는 앱의 이름처럼 대소문자를 안 가린다 #>
    foreach ($n in $Come) {
        $old = $Have[$n.Name]
        if ($null -eq $old) { $Have[$n.Name] = @{ RefersTo = $n.RefersTo; Own = $n.Own; From = $From }; continue }
        if (-not ($n.Own -or $old.Own -or $n.RefersTo -cne $old.RefersTo)) { continue }
        $same = if ($n.RefersTo -ceq $old.RefersTo) { ' — 글은 같아도 들일 시트가 아니라 받는 쪽에 이미 있는 시트를 가리킨다' } else { '' }
        return "$From 의 통합 문서 이름 「$($n.Name)」($($n.RefersTo))이 $($old.From)에 다른 뜻($($old.RefersTo))으로 이미 있다$same. " +
               "입히면 앱이 $($old.From)의 뜻을 남겨, 그 이름을 쓰는 옮긴 수식 · 차트가 말없이 그 뜻으로 셈한다 — " +
               "$From 에서 그 이름을 $($old.From)에 없는 이름으로 바꿔 다시 짓는다"
    }
    return ''
}

function New-NameTable($Document) {
    <# 받는 쪽 이름 판 — 이 문서의 통합 문서 범위 이름 → @{ RefersTo; Own(거짓 — 이 문서의 시트는 들어오지 않는다); From } (Find-NameClash 가 받는다) #>
    $table = @{}
    foreach ($n in @(Get-NameMeanings $Document $false)) { $table[$n.Name] = @{ RefersTo = $n.RefersTo; Own = $false; From = '이 문서' } }
    return $table
}

# ── 시트 들이기 · 비키기 ────────────────────────────────────────────────────────────────

function New-AsidePrefix {
    <# 이 판의 옛 시트가 비켜 서는 이름의 머리 — 판마다 다른 표를 붙인다. 앞 판이 옛 시트를 다 못 걷고 멈춘 창에서 다시 불러도 남은 비킨
       이름과 안 부딪친다 #>
    return "$OLD_SHEET$([guid]::NewGuid().ToString('N').Substring(0, $RUN_MARK_LENGTH))-"
}

function Move-OldSheetsAside($Document) {
    <# 옛 시트를 걷기 전까지 비켜 서는 이름(New-AsidePrefix)으로 바꾼다 — 새 파일의 시트 이름이 그대로 서고, 새 파일의 이름이 옛 시트에
       붙지 않게 #>
    $aside = New-AsidePrefix
    $i = 0
    foreach ($s in @($Document.Sheets)) { $i++; $s.Name = "$aside$i"; Release-ComObject $s }
}

function Remove-OrphanLink($Document, [string]$SourceFullName) {
    <# 새 파일을 가리키는 것이 하나도 없는데 남은 연결 표(시트를 옮길 때 앱이 남긴다)를 걷는다. 걷은 뒤에도
       남았으면 $false #>
    foreach ($link in @($Document.LinkSources($XL_LINK_EXCEL))) {
        if ($link -eq $SourceFullName) { $Document.BreakLink($link, $XL_LINK_EXCEL) }
    }
    return -not (@($Document.LinkSources($XL_LINK_EXCEL)) -contains $SourceFullName)
}

function New-ShownTemplate($Application, [string]$File) {
    <# 그 파일을 임시 사본으로 열어 서식 파일 판(Save-ShownTemplate)을 짓고 사본을 닫는다 #>
    $source = Open-SourceCopy $Application $File
    try { return (Save-ShownTemplate $source.Book $File) } finally { Close-SourceCopy $source }
}

function Save-ShownTemplate($Book, [string]$File) {
    <# 서식 파일로 들일 판 — @{ File(들일 파일); States(새 파일의 시트마다 보임 값 · 차례대로 — 보이기 상태를 못 읽은 시트는 $null);
       Temp(지은 임시 파일 · 없으면 $null) }. 숨긴 시트가 없으면 그 파일(``File``) 그대로, 있으면 연 사본(``Book``)의 시트를 다 보이게 해
       임시 파일로 저장한 것이다. ⚠ 앱은 숨긴 시트가 든 파일을 서식 파일로 안 받는다(Sheets.Add 가 던진다) — 들인 뒤 보임 값을 되돌린다
       (Set-SheetStates). 보이기 상태를 못 읽은 시트는 건드리지 않는다(보임 값으로 덮지 않는다) — 그 시트는 들인 뒤에도 앱이 준 보임 그대로다 #>
    $sheets = @($Book.Sheets)
    $states = @(foreach ($s in $sheets) { Get-ExcelSheetVisible $s })
    if (-not @($states | Where-Object { $null -ne $_ -and $_ -ne $XL_SHEET_VISIBLE }).Count) { return @{ File = $File; States = $states; Temp = $null } }
    foreach ($s in $sheets) {
        $visible = Get-ExcelSheetVisible $s
        if ($null -ne $visible -and $visible -ne $XL_SHEET_VISIBLE) { $s.Visible = $XL_SHEET_VISIBLE }
    }
    $temp = New-SourceTempPath $File
    $Book.SaveAs($temp, $Book.FileFormat)
    return @{ File = $temp; States = $states; Temp = $temp }
}

function Set-SheetStates($Sheets, $States) {
    <# 들인 시트(``Sheets`` — 차례대로)에 새 파일의 보임 값(``States``)을 되돌린다 — 숨긴 시트 · 아주 숨긴 시트가 그대로 선다. 보이기
       상태를 못 읽은 시트(``States`` 의 $null)는 건드리지 않는다 — 앱이 준 보임 그대로다 #>
    if ($Sheets.Count -ne $States.Count) { throw "들인 시트 $($Sheets.Count) 개가 새 파일의 시트 $($States.Count) 개와 다르다" }
    for ($i = 0; $i -lt $States.Count; $i++) {
        if ($null -ne $States[$i] -and $States[$i] -ne $XL_SHEET_VISIBLE) { $Sheets[$i].Visible = $States[$i] }
    }
}

function Get-AddedSheets($Document, [scriptblock]$Add) {
    <# ``Add`` 를 부르고 그 사이 새로 선 시트들을 낸다 — 자리가 아니라 새로 선 이름으로 찾는다(앱이 숨긴 시트의 사본을 「뒤에」 줘도 그 앞에 세운다) #>
    $before = @{}
    foreach ($s in @($Document.Sheets)) { $before[[string]$s.Name] = $true }
    [void](& $Add)
    @(@($Document.Sheets) | Where-Object { -not $before.ContainsKey([string]$_.Name) })
}

function Import-SourceSheets($Application, $Document, [string]$File, [int]$After = 0, $Shown = $null) {
    <# 새 통합 문서(``File``)의 시트를 서식 파일로 삼아 ``After`` 번 시트 뒤에(0 이면 맨 앞) 한 번에 들이고 들인 수를 낸다 — 시트 · 통합
       문서 이름 · 차트 계열이 처음부터 이 통합 문서 안을 가리키고, 숨긴 시트는 숨긴 채 선다. 이름이 같은 시트가 이미 있으면 앱이 들인
       시트를 「이름 (2)」 로 세우고 들인 수식 · 차트도 그 시트를 따라간다. 같은 통합 문서 이름은 받는 쪽의 뜻이 남는다 — 끼워 넣기는
       그런 이름을 들이기 전에 가린다(Get-InsertNameRefusal). ⚠ 새 파일을 통합
       문서로 열어 시트를 복사하면 차트가 그 파일로 가는 연결 표를 남기고, 그 표는 아무것도 안 가리켜도 BreakLink 로 안 걷혀 저장된 파일에
       바깥 연결이 선다. 서식 파일 판(``Shown`` — Save-ShownTemplate)을 앞서 지었으면 그것으로 들이고(그 임시 파일은 지은 쪽이 걷는다), 아니면 여기서 짓고 들인 뒤 걷는다 #>
    $template = if ($Shown) { $Shown } else { New-ShownTemplate $Application $File }
    try {
        $added = @(Get-AddedSheets $Document {
            if ($After -eq 0) { $Document.Sheets.Add($Document.Sheets.Item(1), [Type]::Missing, [Type]::Missing, $template.File) }
            else { $Document.Sheets.Add([Type]::Missing, $Document.Sheets.Item($After), [Type]::Missing, $template.File) }
        })
        Set-SheetStates $added $template.States
        return $added.Count
    } finally {
        if (-not $Shown -and $template.Temp) { Remove-Item -LiteralPath $template.Temp -ErrorAction SilentlyContinue }
    }
}
