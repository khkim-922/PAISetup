<#
    세 앱에 같은 규칙을 든다 — 글 조각이 문서에 꼭 한 번 나오나와 없거나 여러 번일 때의 말, 빈칸을 어디까지 같게 보나, 같은 부름을 다시 받으면 하는 「이미 들었다」, 고치다 어긋나면 되돌리고 하는 말, 넣을 평문 파일의 꼴, 결과에 자리를 몇 곳까지 대나가
    여기서 정해진다. 세 앱의 바꿀 것 여럿이 함께 빌린다(조각 바꾸기 · 끼워 넣기 · 갈아 끼우기 둘 · 장의 표 · 장 짜임의 본뜬 장 조각 · 워드 본문 한 절의 자리 조각). 손이 함께 쓰는 ops 읽기 · 거절 말 · 답 싣기(Add-HandAnswer ·
    ConvertTo-Ops* · Test-Ops* · Get-Rows*Refusal · Get-GuardShapeRefusal · Get-CountersWord · Format-ShownList · New-AlreadyAnswer)과 고치다 멈추면 되돌린다는 약속
    (Invoke-MeasuredEdit · Invoke-WithUndo)도 여기 든다. 함수와 값만 든다 — 실어도 값 넣기 말고는 아무것도 안 돈다. 앞에 실릴 조각: putback-ops.ps1 · 세션 조각 office-session.ps1(문서를 고르는 판 —
    앱을 여는 손가락 Open-SourceCopy · Close-SourceCopy 는 그 판에만 불린다). 입구의 $App(이 판의 앱)을 읽는다.
#>

$PIECE_SPACE = '[ \t\u00A0\u3000]+'   # 조각 안의 빈칸 한 무리(빈칸 · 탭 · 줄 안 빈칸 · 전각 빈칸) — 화면에 보이는 빈칸의 수 · 꼴이 달라도 맞춘다(줄은 안 건넌다)
$PIECE_LINE_BREAK = '[\r\n\v]'      # 조각은 한 문단 · 한 칸 안이다 — 줄바꿈이 든 조각은 받지 않는다
$WORD_FIND_MAX = 255                # 워드 찾기가 받는 글자 수 — 조각이 길면 워드가 못 찾는다
$SOURCE_COPY_PREFIX = 'put-source-'    # 새 통합 문서를 여는 임시 사본의 이름 머리
$UnseenSpots = 0          # 글을 못 읽은 자리의 수 — 자리를 훑는 손(Add-ShapeSpots · 앱의 Get-*Spots · Get-Text)이 이 범위에 더한다
$XL_COLUMN = '^[A-Z]{1,3}$'   # 엑셀 열 글자 — A1 주소의 열 몫
$XL_ROW_MAX = 1048576          # 엑셀 시트의 행 수
$COUNTERS_SHOWN_MAX = 8       # 목록(셈하는 자리 따위)을 말에 몇 개까지 적나 — 넘으면 수만 붙인다
$ROWS_COUNT_IN, $ROWS_COUNT_OUT = 'in', 'out'   # rows 의 count — 셈하는 자리를 결과에 싣나(in) · 있으면 넣은 행을 걷고 거절하나(out — 기본)
$ROWS_ALREADY_ADVICE = '같은 행을 한 벌 더 넣으려면 그 행 뒤를 after 로 준다'   # 이미 든 행 더하기(엑셀 · 워드)에 이르는 길
$CELL_TEXT_REFUSAL = 'cell 의 text 는 글이나 수다 — 칸을 비우려면 빈 글("")을 준다'   # 표 칸 쓰기(워드 · 파워포인트)
# 평문 파일(임시 사본)을 오피스가 못 열었을 때의 말 머리 — 뒤에 앱의 까닭을 붙인다
$SOURCE_COPY_UNOPENED = '그 파일을 오피스가 못 열었다: '
# 워드에서 맞은 글이 서로 걸친 조각 둘(「가나」 · 「나다」) — {0} · {1} 조각, {2} 자리
$PIECES_OVERLAP = '조각 「{0}」 와 「{1}」 가 {2} 에서 서로 걸친 자리에 맞는다 — 앞 조각을 바꾸면 뒤 조각이 사라진다. 둘을 한 조각으로 잇거나 한 부름에 하나씩 준다'
# 엑셀 칸 · 파워포인트 글 상자 하나에 조각 둘 — {0} · {1} 조각, {2} 자리
$PIECES_SHARE_SPOT = '조각 「{0}」 와 「{1}」 가 한 자리({2})에 든다 — 한 칸 · 한 글 상자에는 한 부름에 조각 하나씩 준다(앞 조각을 입힌 뒤 다시 부른다)'

function Add-HandAnswer($Run, [string]$Op, $Done, $Fields = @{}) {
    <# 손(Invoke-*)의 일이 낸 답(``Done`` — @{ Why; Already; Where … })을 손 계약(putback-ops.ps1)대로 ``Run`` 에 싣는다 — Already 의 줄들은 Run.Already 에,
       못 할 까닭이면 그 글자를 내고, 아니면 고친 것 한 줄(op · where 와 ``Fields``)을 Run.Applied 에 더하고 빈 글자를 낸다 #>
    if ($Done.Already) { $Run.Already.AddRange(@($Done.Already)) }
    if ($Done.Why) { return $Done.Why }
    [void]$Run.Applied.Add(@{ op = $Op; where = $Done.Where } + $Fields)
    return ''
}

# ── 되돌리며 고친다 — 손은 고치는 걸음과 되돌리는 걸음만 준다 ───────────────────────────────────

function Invoke-Undo($Document, [bool]$WasClean, $Progress, [scriptblock]$BackBlock, $SavedMark) {
    <# 되돌리고(``BackBlock`` — 옛 판과 같으면 참) 되돌렸나를 낸다 — 되돌렸으면 창의 상태를 세우고, 저장된 판(``WasClean``)이었으면 저장된 판으로 둔다(사람에게
       저장할 고침이 있다고 묻지 않고, 다시 부름이 「저장 안 한 고침」 에 막히지 않게). ``SavedMark`` 는 앱이 받는 참이다 #>
    if (-not (& $BackBlock)) { return $false }
    $Progress.window = $WINDOW_RESTORED
    if ($WasClean) { $Document.Saved = $SavedMark }
    return $true
}

function Invoke-WithUndo($Document, [bool]$WasClean, $Progress, [scriptblock]$EditBlock, [scriptblock]$BackBlock, $UndoWords, $SavedMark = $true) {
    <# 고치는 걸음(``EditBlock``)을 돌려 그것이 낸 것을 낸다. 멈추면 되돌리고(Invoke-Undo) 까닭 뒤에 되돌렸나를 실어 던진다 — 말은
       ``UndoWords``(@{ Restored; Stuck })다. ``WasClean`` 은 문서를 처음 건드리기 전의 저장된 판이었나(Test-Clean)다.
       ⚠ 걸음은 부른 손의 변수를 이 함수를 건너 읽는다 — 이 함수 · Invoke-Undo · Invoke-MeasuredEdit 의 매개변수 · 변수와 같은 이름은 가려진다. 걸음 안에서
       넣은 변수는 밖에 안 남으니 낼 것은 걸음이 내는 사전에 담는다 #>
    try { return (& $EditBlock) }
    catch {
        $cause = $_.Exception.Message
        throw "$cause — $(if (Invoke-Undo $Document $WasClean $Progress $BackBlock $SavedMark) { $UndoWords.Restored } else { $UndoWords.Stuck })"
    }
}

function Invoke-MeasuredEdit($Document, [bool]$WasClean, $Progress, [scriptblock]$EditBlock, [scriptblock]$BackBlock, $UndoWords, $SavedMark = $true) {
    <# 고치고 재어 어긋나면 되돌린다 — ``EditBlock`` 이 낸 사전을 그대로 내고, 그 사전에 Why 가 섰으면 되돌린 뒤 @{ Why(까닭 — 되돌렸다. 아무것도 안
       고쳤다) } 를 낸다. 못 되돌리면 던진다. 나머지는 Invoke-WithUndo #>
    $Progress.window = $WINDOW_TOUCHED
    $done = Invoke-WithUndo $Document $WasClean $Progress $EditBlock $BackBlock $UndoWords $SavedMark
    if (-not $done.Why) { return $done }
    if (-not (Invoke-Undo $Document $WasClean $Progress $BackBlock $SavedMark)) { throw "$($done.Why) — $($UndoWords.Stuck)" }
    return @{ Why = "$($done.Why) — $($UndoWords.Restored). 아무것도 안 고쳤다" }
}

function ConvertTo-OpsMap($Object, [switch]$Upper) {
    <# ops JSON 의 개체 → 열쇠의 차례를 지킨 사전(``Upper`` 면 열쇠를 대문자로) — 개체가 아니면 $false(꼴은 부르는 쪽 Check 가 가린다). 대소문자만
       다른 열쇠는 ConvertFrom-Json 이 먼저 던진다 #>
    if ($Object -isnot [System.Management.Automation.PSCustomObject]) { return $false }
    $map = [ordered]@{}
    foreach ($p in $Object.PSObject.Properties) { $map[$(if ($Upper) { $p.Name.ToUpperInvariant() } else { $p.Name })] = $p.Value }
    return $map
}

function ConvertTo-OpsLines($Values, [switch]$Upper) {
    <# ops 의 values(행마다 개체) → 행마다 사전의 목록 — 개체가 아닌 행은 $false(ConvertTo-OpsMap) #>
    return , @(foreach ($row in @($Values)) { ConvertTo-OpsMap $row -Upper:$Upper })
}

function Test-OpsScalar($Value, [switch]$Bool) {
    <# ops 가 칸에 주는 값 하나의 형 — 글 · 수(int · long · double · decimal), ``Bool`` 이면 참거짓도. 셈. 값을 쓰는 손(Set-CellTo · Set-WordCellText ·
       Test-CellHolds)이 다룰 줄 아는 형과 함께 바뀐다 #>
    return ($Value -is [string] -or $Value -is [int] -or $Value -is [long] -or $Value -is [double] -or $Value -is [decimal] -or ($Bool -and $Value -is [bool]))
}

function Test-OpsNumber($Value, [int]$Least) {
    <# ops 의 번호가 ``Least`` 부터의 정수인가 — JSON 이 수를 int · long 으로 준다. 셈 #>
    return ($Value -is [int] -or $Value -is [long]) -and $Value -ge $Least
}

function Get-RowsValuesRefusal($Lines, [string]$KeyName, [string]$KeyPattern, [string]$BadKey, [string]$Unit, [switch]$Bool) {
    <# rows 의 values(``Lines`` — ConvertTo-OpsLines)를 문서 없이 가린 못 할 까닭(글자) — 없으면 $null. 행이 하나는 든다 · 행마다 사전 · 행마다 값이 하나는
       든다 · 열쇠의 꼴(``KeyPattern``) · 값의 형(글 · 수, ``Bool`` 이면 참거짓도 — Test-OpsScalar). 앱마다 다른 것은 말뿐이다 — ``KeyName``(열 글자 · 열 번호 ·
       칸 차례) · ``BadKey``(열쇠가 틀렸을 때의 풀이) · ``Unit``(열 · 칸) #>
    if (-not @($Lines).Count) { return 'rows 의 values 에 넣을 행을 하나는 준다' }
    foreach ($cells in $Lines) {
        if ($cells -isnot [System.Collections.IDictionary]) { return "rows 의 values 는 행마다 {${KeyName}: 값} 이다" }
        if (-not @($cells.Values | Where-Object { $null -ne $_ -and [string]$_ -ne '' }).Count) { return 'rows 의 values 에 값이 하나도 없는 행이 있다 — 행마다 값을 하나는 준다' }
        foreach ($col in $cells.Keys) {
            if ($col -cnotmatch $KeyPattern) { return "rows 의 values 열쇠 「$col」 는 $BadKey" }
            $v = $cells[$col]
            if ($null -ne $v -and -not (Test-OpsScalar $v -Bool:$Bool)) { return "rows 의 values 의 $col $Unit 값은 글 · 수 · $(if ($Bool) { '참거짓 · ' })null 이다" }
        }
    }
    return $null
}

function Get-RowsCountRefusal([string]$Counting) {
    <# rows 의 count(엑셀 · 워드)가 받는 낱말인가 — 아니면 까닭(글자), 맞으면 $null #>
    if ($ROWS_COUNT_IN, $ROWS_COUNT_OUT -notcontains $Counting) { return "rows 의 count 는 $ROWS_COUNT_OUT(셈하지 않는다 — 기본) · $ROWS_COUNT_IN 이다" }
    return $null
}

function Format-ShownList($Items, [string]$Unit) {
    <# 목록(``Items`` — 글들)을 잘린 목록 한 토막으로 — 앞 $COUNTERS_SHOWN_MAX 개를 「 · 」으로 잇고, 넘치면 「 외 남은 수 <Unit>」을
       붙인다. 셈 #>
    $Items = @($Items)
    $shown = @($Items | Select-Object -First $COUNTERS_SHOWN_MAX) -join ' · '
    $more = if ($Items.Count -gt $COUNTERS_SHOWN_MAX) { " 외 $($Items.Count - $COUNTERS_SHOWN_MAX) $Unit" } else { '' }
    return "$shown$more"
}

function Get-CountersWord($Counters) {
    <# 셈하는 자리들을 말 한 토막으로 — 많으면 앞 $COUNTERS_SHOWN_MAX 개와 수 #>
    $Counters = @($Counters)
    if (-not $Counters.Count) { return '셈하는 자리 없음' }
    return "셈하는 자리 $(Format-ShownList $Counters '곳')"
}

function New-AlreadyAnswer($Entries, [string]$What, $Left = @(), [string]$Noun = '', [string]$Advice = '') {
    <# 다시 부름의 「이미 들었다」 답 @{ Why; Already } — Add-HandAnswer 가 싣는다. ``Entries`` 는 Run.Already 의 줄들, ``What`` 은 이미 든 것의 글, ``Left`` 는
       아직 안 든 것들(없으면 안 댄다), ``Noun`` 은 그것을 이르는 말(칸 · 장 · 것), ``Advice`` 는 두 번 넣으려는 부름에 이르는 길. 시간 초과 뒤 같은 부름을
       다시 받은 판의 답이라 바꿀 것마다 한 말이어야 한다 #>
    $why = "이미 들었다 — $What. 앞 부름이 고친 판이라 아무것도 안 고쳤다"
    if (@($Left).Count) { $why += ". 아직 안 든 ${Noun}: $(@($Left) -join ' · ') — 그것만 다시 부른다" }
    if ($Advice) { $why += "($Advice)" }
    return @{ Why = $why; Already = @($Entries) }
}

function ConvertTo-OpsText($Value) {
    <# ops 의 값(글 · 수 · null)을 문서에 쓸 글로 — 수는 자리와 상관없는 꼴(소수점은 점), null 은 빈 글. 셈 #>
    if ($null -eq $Value) { return '' }
    if ($Value -is [string]) { return $Value }
    return [string]::Format([Globalization.CultureInfo]::InvariantCulture, '{0}', $Value)
}

function Get-GuardShapeRefusal([string]$Op, [string]$Item, $Text) {
    <# 장을 확인할 표지(``Text``)의 꼴을 문서 없이 가린 못 할 까닭(글자) — 없으면 $null. ``Op`` 는 바꿀 것, ``Item`` 은 그 항목을 이르는 말이다 #>
    if ($Text -isnot [string] -or -not $Text.Trim()) { return "$Op 의 ${Item}마다 text(그 장에만 나오는 글 조각)를 준다 — 번호가 밀렸으면 다른 장을 건드리기 전에 멈추는 표지다" }
    if ($Text -match $PIECE_LINE_BREAK) { return "$Op 의 text 「$Text」 에 줄바꿈이 들었다 — 한 문단 안의 조각을 준다" }
    return $null
}

function ConvertTo-FullPath($Path) {
    <# ops 의 평문 파일 경로를 부르는 자리 기준의 전체 경로로 — 비었으면 빈 글자. 오피스는 제 작업 폴더 기준으로 읽는다. 셈 #>
    if ($Path) { return [IO.Path]::GetFullPath([string]$Path) }
    return ''
}

# ── 조각 맞추기 — 앱의 자리(Get-Spots)에 옛 조각이 어디 맞나 ─────────────────────────────────

function Get-Pattern([string]$Old) {
    <# 옛 조각 → 찾는 무늬 — 글자는 그대로, 빈칸 한 무리는 빈칸 무늬($PIECE_SPACE)로. 셈 #>
    return ((($Old.Trim() -split $PIECE_SPACE) | ForEach-Object { [regex]::Escape($_) }) -join $PIECE_SPACE)
}

function Get-Text($Spot) {
    <# 자리의 글 — 못 읽으면(던짐 · $null) 빈 글이고 못 본 자리로 센다($script:UnseenSpots) #>
    if ($App -eq 'Excel') { return $Spot.Text }
    $text = $null
    try { $text = $Spot.Range.Text } catch { }
    if ($null -eq $text) { $script:UnseenSpots++; return '' }
    return [string]$text
}

function ConvertTo-WrittenText([string]$New) {
    <# 새 조각이 문서에 쓰인 뒤의 글 — 파워포인트 · 워드는 줄바꿈을 문단 끝(CR)으로 쓴다(Set-Piece). 엑셀 칸은 그대로다 #>
    if ($App -eq 'Excel') { return $New }
    return ($New -replace "`r?`n", "`r")
}

function Find-PieceSpots($Spots, $Texts, [string]$Old, [string]$New) {
    <# 조각 하나가 자리마다(-Texts 는 -Spots 의 한 번 읽은 글) 어디 맞나 — @{ Hits(@{ Spot; Hit; At(자리의 차례) } 들); InNew(새 글 안에만 든 자리);
       NewAt(새 글이 있는 자리); Written(새 글의 무늬 — 지우는 조각이면 빈 글) }. 새 글 안에 든 옛 조각(새 글이 옛 조각을 품는 짝)은 이미
       바뀐 자리라 Hits 에 안 센다 #>
    $pattern = Get-Pattern $Old
    $written = if ($New.Trim()) { Get-Pattern (ConvertTo-WrittenText $New) } else { '' }   # 지우는 조각은 이미 들었나를 글로 못 가린다
    $hits = @()
    $inNew = @()
    $newAt = @()
    $partNumber = @()
    for ($i = 0; $i -lt $Texts.Count; $i++) {
        $spot = $Spots[$i]
        $whole = [bool]$spot.Number   # 수 칸은 조각이 칸 글 통째일 때만 맞는다 — 일부만 바꾸면 다른 수가 말없이 선다
        $covers = if ($written) { @([regex]::Matches($Texts[$i], $written) | Where-Object { -not $whole -or $_.Length -eq $Texts[$i].Length }) } else { @() }
        if ($covers.Count) { $newAt += $spot.Where }
        foreach ($m in [regex]::Matches($Texts[$i], $pattern)) {
            if ($whole -and $m.Length -ne $Texts[$i].Length) { $partNumber += "$($spot.Where)($($Texts[$i]))"; continue }
            if (@($covers | Where-Object { $_.Index -le $m.Index -and $_.Index + $_.Length -ge $m.Index + $m.Length }).Count) { $inNew += $spot.Where; continue }
            $hits += @{ Spot = $spot; Hit = $m; At = $i }
        }
    }
    return @{ Hits = $hits; InNew = $inNew; NewAt = $newAt; Written = $written; PartNumber = $partNumber }
}

function Get-PieceRefusal([string]$Old, [string]$New, $Found) {
    <# 조각 하나의 찾은 자리(Find-PieceSpots)가 꼭 한 자리가 아니거나 수식 칸이면 그 까닭(글자), 아니면 $null. 0 번이면서 새 글이 옛 조각을
       안 품는 짝은 옛 조각이 없고 새 글이 있어도 앞 부름이 바꾼 것인지 옛 조각을 잘못 준 것인지 글로 못 가려, 「없다」에 새 글의 자리를 붙인다.
       수식 칸인가는 자리가 든다 — 엑셀 칸 자리만 Formula 를 든다 #>
    $hits = @($Found.Hits)
    if ($hits.Count -eq 0) {
        $unseen = if ($script:UnseenSpots) { " — 글을 못 읽은 자리 $($script:UnseenSpots) 곳은 못 봤다" } else { '' }
        $gone = if (-not $Found.Written) { ' — 지우는 조각이면 앞 부름이 이미 지웠을 수 있다' }
                elseif ($Found.NewAt.Count) { " — 새 글 「$New」 은 $(@($Found.NewAt | Select-Object -Unique) -join ' · ') 에 있다: 앞 부름이 바꿨으면 문서는 이미 그 판이다" }
                else { '' }
        if (@($Found.PartNumber).Count) {
            $gone += " — 수 칸 $(@($Found.PartNumber | Select-Object -Unique) -join ' · ') 의 값 일부로만 나온다: 수 칸은 칸의 값 통째를 옛 조각으로 준다"
        }
        return "「$Old」 이 문서 글자에 없다$unseen$gone — 화면에 보이는 글자 그대로, 한 문단 · 한 칸 안의 조각을 준다"
    }
    if ($hits.Count -gt 1) {
        $where = (@($hits | ForEach-Object { $_.Spot.Where }) | Select-Object -Unique) -join ' · '
        return "「$Old」 이 문서에 $($hits.Count) 번 나온다($where) — 앞뒤 글을 더 붙여 한 번만 나오는 조각을 준다"
    }
    if ($hits[0].Spot.Formula) {
        return "「$Old」 이 수식 칸($($hits[0].Spot.Where))에 있다 — 수식은 안 고친다. 사람이 그 칸을 화면에서 고친다"
    }
    return $null
}

function Find-Pieces($Spots, $Replace, $Texts = $null) {
    <# 바꿀 조각마다 꼭 한 자리 — @{ Spot; Hit; At(자리의 차례); New; Old; Already } 들. 조각마다 맞는 자리를 찾고(Find-PieceSpots) 옛 조각이 새 글 안에만
       있으면 이미 든 조각이다(Already 참 · Where 는 그 자리) — 같은 부름을 다시 받은 판이다. 그 밖에 꼭 한 자리가 아니거나 수식 칸이면 그
       까닭(글자 — Get-PieceRefusal)을 낸다. 자리마다 글은 한 번만 읽는다(조각마다 다시 읽으면 앱을 그만큼 더 오가고, 못 읽은 자리의 수가
       부풀어 센다) — ``Texts`` 를 주면 부르는 쪽이 이미 읽은 그 글을 쓴다. 그래서 엑셀 칸 · 파워포인트 글 상자 하나에 든 조각 둘은 입히는
       손이 거절한다(Get-SharedSpotRefusal). 워드는 조각마다 그 이야기 안에서 맞은 글을 다시 찾아 가(Set-WordPiece), 서로 걸친 두 조각만
       거절한다 #>
    $plan = @()
    $texts = @(if ($null -ne $Texts) { $Texts } else { foreach ($spot in $Spots) { Get-Text $spot } })
    foreach ($pair in $Replace) {
        $old, $new = [string]$pair.old, [string]$pair.new
        $found = Find-PieceSpots -Spots $Spots -Texts $texts -Old $old -New $new
        if ($found.Hits.Count -eq 0 -and $found.InNew.Count) {
            $plan += @{ Old = $old; New = $new; Already = $true; Where = (@($found.InNew | Select-Object -Unique) -join ' · ') }
            continue
        }
        $why = Get-PieceRefusal -Old $old -New $new -Found $found
        if ($why) { return $why }
        $plan += @{ Spot = $found.Hits[0].Spot; Hit = $found.Hits[0].Hit; At = $found.Hits[0].At; New = $new; Old = $old; Already = $false }
    }
    return , $plan
}

function Get-SharedSpotRefusal($Plan) {
    <# 엑셀 칸 · 파워포인트 글 상자 하나에 입힐 조각이 둘 이상이면 그 까닭(글자), 아니면 $null — 그 둘은 처음 읽은 글로 칸을 다시 짓거나(엑셀)
       처음 글의 자리 번호로 고쳐(파워포인트), 둘째 조각이 첫 조각의 고침을 지운다(Find-Pieces 머리). 워드는 조각마다 다시 찾아 가, 맞은
       글이 서로 걸친 둘만 거절한다 #>
    $placed = @($Plan | Where-Object { -not $_.Already })
    for ($i = 0; $i -lt $placed.Count; $i++) {
        for ($j = $i + 1; $j -lt $placed.Count; $j++) {
            if (-not [object]::ReferenceEquals($placed[$i].Spot, $placed[$j].Spot)) { continue }
            if ($App -ne 'Word') { return ($PIECES_SHARE_SPOT -f $placed[$i].Old, $placed[$j].Old, $placed[$i].Spot.Where) }
            $a, $b = $placed[$i].Hit, $placed[$j].Hit
            if ($a.Index -lt $b.Index + $b.Length -and $b.Index -lt $a.Index + $a.Length) { return ($PIECES_OVERLAP -f $placed[$i].Old, $placed[$j].Old, $placed[$i].Spot.Where) }
        }
    }
    return $null
}

# ── 문서 없이 가리기 — 조각 · 평문 파일의 꼴 ─────────────────────────────────────────────

function Get-PieceShapeRefusal($Pairs, [string]$Kind) {
    <# 조각 짝들(``Pairs`` — @{old; new} 들)을 문서 없이 가린 못 할 까닭(글자) — 없으면 $null. 비었나 · 줄바꿈 · 새 글(new)이 왔나
       (빈 글은 지우기다) · 같은 글 · 워드 찾기 글자 수 · 조각끼리 겹침을 본다 #>
    $olds = @($Pairs | ForEach-Object { ([string]$_.old).Trim() })
    $news = @($Pairs | ForEach-Object { [string]$_.new })
    for ($i = 0; $i -lt $olds.Count; $i++) {
        if (-not $olds[$i]) { return '바꿀 조각이 비었다' }
        if ($olds[$i] -match $PIECE_LINE_BREAK) { return "「$($olds[$i])」 에 줄바꿈이 들었다 — 한 문단 · 한 칸 안의 조각을 준다(문단마다 따로 준다)" }
        if ($null -eq @($Pairs)[$i].new) { return "「$($olds[$i])」 를 바꿀 새 글(new)이 없다 — 열쇠 이름을 본다. 조각을 지우려면 new 를 빈 글("""")로 준다" }
        if ($olds[$i] -ceq $news[$i]) { return "「$($olds[$i])」 를 같은 글로 바꾸라고 했다" }
        if ($Kind -eq 'Word' -and $olds[$i].Length -gt $WORD_FIND_MAX) { return "워드는 $WORD_FIND_MAX 자가 넘는 조각을 못 찾는다 — 더 짧은 조각을 준다" }
    }
    # 조각끼리 겹치면 앞 조각을 바꾼 판에서 뒤 조각이 다른 자리에 걸린다 — 문서를 한 번만 세는 손은 그 차례를 못 가린다
    for ($i = 0; $i -lt $olds.Count; $i++) {
        for ($j = 0; $j -lt $olds.Count; $j++) {
            if ($i -eq $j) { continue }
            if ($olds[$j].Contains($olds[$i])) { return "조각 「$($olds[$i])」 가 다른 조각 「$($olds[$j])」 안에 든다 — 한 부름에 하나씩 준다" }
            if ($news[$j].Contains($olds[$i])) { return "조각 「$($olds[$i])」 가 다른 조각의 새 글 「$($news[$j])」 안에 든다 — 한 부름에 하나씩 준다" }
        }
    }
    return $null
}

function Get-PlainFileRefusal($Files, $Terms, [string]$Kind) {
    <# 평문 파일들(``Files`` — 전체 경로)을 문서 없이 가린 못 할 까닭(글자) — 없으면 $null. 있나 · 비었나 · 그 앱(``Kind``)의 꼴인가를 본다.
       ``Terms`` 는 그 바꿀 것이 파일을 이르는 말 (파일 앞, 받는 꼴의 끝) #>
    $what, $does = $Terms
    $family = @($PUT_BACK_APP.Keys | Where-Object { $PUT_BACK_APP[$_] -eq $Kind } | Sort-Object)
    foreach ($file in $Files) {
        if (-not (Test-Path -LiteralPath $file -PathType Leaf) -or (Get-Item -LiteralPath $file).Length -eq 0) { return "$what 파일이 없거나 비었다: $file" }
        $ext = [IO.Path]::GetExtension($file).ToLower()
        if ($family -notcontains $ext) { return "$what 파일의 꼴($ext)이 이 문서($Kind)에 안 맞는다 — $($family -join ' · ') 만 $does" }
    }
    return $null
}

function Get-FileLabel([string]$What, [string]$File) {
    <# 까닭 글에서 평문 파일을 이르는 말 — 「넣을 파일 「이름」」. ``What`` 은 그 바꿀 것이 파일 앞에 붙이는 말 #>
    return "$What 파일 「$([IO.Path]::GetFileName($File))」"
}

# ── 평문 파일의 임시 사본 — 읽기 전용 · 창 없이 열고 닫기 ───────────────────────────────────

function New-SourceTempPath([string]$File) {
    <# 평문 파일과 같은 확장자의 겹치지 않는 임시 파일 자리 — 이름이 같은 통합 문서는 함께 못 열어, 사본 · 서식 파일 판이 다 이 이름을 쓴다 #>
    return (Join-Path ([IO.Path]::GetTempPath()) ($SOURCE_COPY_PREFIX + [guid]::NewGuid().ToString('N') + [IO.Path]::GetExtension($File)))
}

function Open-SourceCopy($Application, [string]$File) {
    <# 평문 파일을 겹치지 않는 이름의 임시 사본으로 읽기 전용 · 창 없이 연다 — 씨앗의 읽기 전용 열기(워드는 빈 암호를 줘 암호 걸린 파일이
       숨은 워드에 암호 창을 안 띄우고 곧 지고, 글자 파일로 주워 담은 것은 「못 열었다」로 던진다). @{ Book; Copy; Session } 을 낸다(Book 은
       이 앱($App)의 문서 · Session 은 Close-SourceCopy 가 닫을 세션) #>
    $copy = New-SourceTempPath $File
    Copy-Item -LiteralPath $File -Destination $copy
    try {
        $session = switch ($App) {
            'Excel' { Open-ReadOnlyBook -App $Application -LiteralPath $copy }
            'PPT'   { Open-ReadOnlyDeck -App $Application -LiteralPath $copy }
            'Word'  { Open-ReadOnlyWord -App $Application -LiteralPath $copy -OffRecent $true -Hidden $true }
        }
        # 임시 사본은 이 손이 지은 이름이라 사람의 문서일 수 없다 — 문서 수를 못 세어 「새로 연 것」을 못 가렸어도 닫게 제 것으로 든다
        $session.Owned = $true
        return @{ Book = $session.Document; Copy = $copy; Session = $session }
    } catch { Remove-Item -LiteralPath $copy -ErrorAction SilentlyContinue; throw }
}

function Close-SourceCopy($Source) {
    <# 연 임시 사본을 저장 없이 닫고(씨앗 Close-OwnedDocument) 지운다 — 안 열렸으면($null) 할 일이 없다 #>
    if ($null -eq $Source) { return }
    try { Close-OwnedDocument $Source.Session }
    finally { Remove-Item -LiteralPath $Source.Copy -ErrorAction SilentlyContinue }
}
