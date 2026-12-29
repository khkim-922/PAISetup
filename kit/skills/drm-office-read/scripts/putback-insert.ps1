<#
    평문 파일의 장 · 시트 · 본문을 끼워 넣는다(`insert`) — 덱과 엑셀은 준 번호 뒤(안 주면 끝)에, 워드는 본문 끝에만 넣고, 같은 내용이 그 자리에 이미 들었거나 엑셀의 같은 이름이 다른 범위를 가리키면 멈춘다. 입히는 손은
    putback-patch.ps1 의 Invoke-Patch 다(조각 바꾸기와 함께 입힌다). 함수와 값만 든다. 앞에 실릴 조각: putback-base.ps1 · excel-extent.ps1 · 그 앱의 바탕(putback-<앱>.ps1).

    ops — {"insert": [평문 파일 경로…], "after": 장 · 시트 번호 | null}
      - 평문 파일을 열린 문서로 옮긴다. 파워포인트는 그 덱의 장 모두를 ``after`` 장 뒤에(없으면 끝에, 옮긴 장은 받는 덱의
        디자인을 따른다), 엑셀은 시트 모두를 ``after`` 시트 뒤에(0 이면 맨 앞 · 숨긴 시트는 숨긴 채 · 들인 차트 · 수식은 이 통합 문서
        안을 가리킨다. 이름이 같은 시트가 있으면 들인 시트가 「이름 (2)」 로 선다. 넣을 파일의 통합 문서 이름이 이 통합 문서에 다른 뜻으로 있으면 손대기
        전에 멈춘다 — 들이면 이 통합 문서의 뜻이 남아 그 이름을 쓰는 들인 수식이 말없이 다른 범위를 셈한다),
        워드는 본문 끝에(``after`` 를 안 받는다. 넣은 글에 제목 문단이 있으면 목차를 새로 고친다)
      - 다시 부름 — 내용(장의 도형 수와 글 · 시트의 이름과 수식 글 — 같은 파일의 시트를 가리키는 자리는 앱이 겹친 이름을 「이름 (2)」 로
        세워도 같은 것으로 본다 · 문단 경계에 선 본문 글)이 앞 부름이 넣었을 자리(after 뒤 · 문서 끝)에 그대로 있는 넣을 파일은 이미 든 것이다
      - 못 고칠 까닭: 넣을 파일이 없다 · 비었다 · 그 앱의 꼴이 아니다 · after 만 왔다 · after 가 0 부터의 번호가 아니다 · 워드에 after(문서 없이),
        넣을 자리 밖 · 엑셀 구조 보호 · 엑셀 날짜의 기준(1900 · 1904)이 다르다 · 엑셀 통합 문서 이름의 다른 뜻(문서 안)
#>

$INSERT_FILE_TERMS = @('넣을', '넣는다')   # 까닭 글이 넣을 파일을 이르는 말 — (파일 앞, 받는 꼴의 끝)

# ── ops — 읽기 · 문서 없이 가리기 ──────────────────────────────────────────────────────────

function Read-InsertSpec($Raw) {
    <# ops JSON 의 insert · after → @{ Insert(전체 경로들 — 빈 줄은 뺀다); After } #>
    return @{ Insert = @($Raw.insert | Where-Object { $_ } | ForEach-Object { ConvertTo-FullPath $_ }); After = $Raw.after }
}

function Get-InsertRefusal($Ops, [string]$Kind) {
    <# 넣을 파일(있나 · 비었나 · 그 앱의 꼴인가)과 after 의 짝 · 자리를 문서 없이 가린 못 할 까닭(글자) — 없으면 $null. after 가 장 · 시트 수
       안인가는 문서를 열어야 알아 입히기가 가린다(Get-InsertPlaceRefusal) #>
    $why = Get-PlainFileRefusal $Ops.Insert $INSERT_FILE_TERMS $Kind
    if ($why) { return $why }
    if ($null -ne $Ops.After) {
        if (-not $Ops.Insert.Count) { return 'after 는 insert 와 함께만 준다' }
        if (-not (Test-OpsNumber $Ops.After 0)) { return "after 「$($Ops.After)」 는 장 · 시트 번호가 아니다 — 시트 이름이 아니라 몇째인가를 0(맨 앞)부터의 수로 준다" }
        if ($Kind -eq 'Word') { return '워드는 본문 끝에만 넣는다 — after 를 빼고 준다' }
    }
    return $null
}

# ── 넣을 자리 · 들이기 ───────────────────────────────────────────────────────────────────

function Get-InsertPlaceRefusal($Document, $After) {
    <# 끼워 넣을 자리의 끝 번호(장 · 시트 수)와 받는 ``after`` 가 맞나 — 틀리면 까닭(글자). 워드에 after 를 준 것은 ops 거절이 앞서 가렸다 #>
    switch ($App) {
        'PPT'   { $count = $Document.Slides.Count; $what = '장' }
        'Excel' { $count = $Document.Sheets.Count; $what = '시트' }
        'Word'  { return $null }
    }
    if ($null -ne $After -and ([int]$After -lt 0 -or [int]$After -gt $count)) {
        return "after $After 는 이 문서의 $what 수($count) 밖이다 — 0 부터 $count 까지"
    }
    return $null
}

function Add-FromFile($Application, $Document, [string]$File, $Read, [ref]$After) {
    <# 넣을 파일 하나를 ``After`` 뒤(없으면 끝)에 들이고 자리 글을 낸다 — ``After`` 를 들인 끝으로 옮긴다. 엑셀은 앞서 읽은 판(``Read`` —
       Open-InsertSource)의 서식 파일 판으로 들인다(못 읽었으면 다시 열어 같은 까닭으로 멈춘다) #>
    switch ($App) {
        'PPT' {
            $at = if ($null -eq $After.Value) { $Document.Slides.Count } else { [int]$After.Value }
            $added = $Document.Slides.InsertFromFile($File, $at)
            $After.Value = $at + [int]$added
            return "장 $($at + 1) 부터 $added 장"
        }
        'Excel' {
            $at = if ($null -eq $After.Value) { $Document.Sheets.Count } else { [int]$After.Value }
            $count = Import-SourceSheets $Application $Document $File $at $(if ($Read) { $Read.Template })
            $After.Value = $at + $count
            return "시트 $($at + 1) 부터 $count 개"
        }
        'Word' {
            # 끝 문단에 글이 있으면 빈 문단을 먼저 세운다 — 본문 끝은 마지막 문단 표 앞이라, 그대로 넣으면 넣은 파일의 첫 문단이 문서의
            # 끝 문단에 붙는다
            if (([string]$Document.Paragraphs.Last.Range.Text).TrimEnd("`r")) { $Document.Content.InsertParagraphAfter() }
            $end = $Document.Content
            $end.Collapse($WD_COLLAPSE_END)
            $from = [int]$Document.Content.End - 1
            $end.InsertFile($File)
            if (-not [int]$Document.TablesOfContents.Count) { return '본문 끝' }
            # 개요 수준이 다 본문인 글이면 목차에 들 제목이 없다(섞이면 앱은 다른 수를 준다) — 사람이 손본 목차를 안 건드린다
            if ([int]$Document.Range($from, [int]$Document.Content.End).ParagraphFormat.OutlineLevel -eq $WD_OUTLINE_BODY) { return '본문 끝' }
            Update-WordContents $Document
            return '본문 끝 · 목차를 새로 고쳤다'
        }
    }
}

function Get-InsertDateRefusal($Document, $Files, $Reads) {
    <# 엑셀 끼워 넣기 — 넣을 파일들(``Files`` — 읽은 판은 ``Reads``) 가운데 날짜의 기준이 이 문서와 다른 것이 있으면 까닭(글자), 없으면 $null
       (Get-DateBaseRefusal). 못 연 파일은 건너뛴다 — 들이는 걸음이 같은 까닭으로 멈춘다. 문서를 안 건드린다 #>
    foreach ($file in $Files) {
        if (-not $Reads[$file]) { continue }
        $why = Get-DateBaseRefusal $Document $Reads[$file].Date1904 (Get-FileLabel $INSERT_FILE_TERMS[0] $file)
        if ($why) { return $why }
    }
    return $null
}

function Get-InsertNameRefusal($Document, $Files, $Reads) {
    <# 엑셀 끼워 넣기 — 넣을 파일들(``Files`` — 읽은 판은 ``Reads`` · Open-InsertSources)의 통합 문서 이름이 이 문서나 앞서 넣을 파일에 다른 뜻으로 있으면
       까닭(글자), 없으면 빈 글자. 시트 범위 이름은 제 시트와 함께 와 그 시트 안에서만 풀려 안 부딪친다. 시트를 안 가리키는 이름(상수 · 바깥
       참조)은 글이 같으면 같은 뜻이다. 못 연 파일은 건너뛴다 — 들이는 걸음이 같은 까닭으로 멈춘다. 문서를 안 건드린다 #>
    $have = New-NameTable $Document
    foreach ($file in $Files) {
        if (-not $Reads[$file]) { continue }
        $clash = Find-NameClash $have $Reads[$file].Names (Get-FileLabel $INSERT_FILE_TERMS[0] $file)
        if ($clash) { return $clash }
    }
    return ''
}

# ── 이미 든 넣을 파일 — 같은 부름을 다시 받으면 넣을 파일의 내용이 앞 부름이 넣은 자리에 그대로 있다 ──────────────────
# 내용과 자리를 함께 본다 — 내용만 보면 덱에 이미 있는 빈 장 · 맺음 장을 처음 넣는 부름까지 거절한다. 자리는 앞 부름이 넣었을 곳이다:
# after 를 줬으면 그 뒤부터 파일 차례대로, 안 줬으면(끝에 넣기 · 워드) 문서 끝에 파일 차례대로 붙은 꼴. 엑셀은 숨긴 시트의 사본을 준
# 자리 앞에 세우므로 그 덩이 안에서는 차례를 안 본다. 문서를 안 건드린다

function Get-SheetMark($Sheet) {
    <# 시트 하나의 표 — 칸 시트는 자료 범위(Get-SheetDataRange)의 칸마다 수식 글, 빈 시트 · 시트째 차트는 그 갈래만. 끝 칸을 못 세면 어느
       것과도 안 맞는 표다 #>
    if (-not (Test-ExcelGridSheet $Sheet)) { return 'chart' }
    try { $range = Get-SheetDataRange $Sheet } catch { return [guid]::NewGuid().ToString() }
    if ($null -eq $range) { return 'empty' }
    $grid = Get-CellGrid $range 'Formula'
    # 변수에 담아 흘려야 칸마다 풀린다 — 부름째 흘리면 격자 하나가 한 덩이로 온다
    return "$($grid.GetLength(0)),$($grid.GetLength(1))`f" + (@($grid | ForEach-Object { [string]$_ }) -join "`f")
}

function Get-InsertUnits($Source) {
    <# 넣을 파일(``Source`` — Open-SourceCopy 로 연 것)이 문서에 들이는 낱 — 파워포인트는 장마다 표(Get-SlideMark), 엑셀은 시트마다
       @{ Name; Mark }(Get-SheetMark 를 그 파일의 시트 이름으로 무리 꼴(ConvertTo-GroupMark)로 고친 것), 워드는 본문 글 하나(비면 없다). 낱의
       목록(ArrayList)을 낸다 #>
    $units = New-Object System.Collections.ArrayList
    switch ($App) {
        'PPT'   { foreach ($slide in @($Source.Book.Slides)) { [void]$units.Add((Get-SlideMark $slide)) } }
        'Excel' {
            $sheets = @($Source.Book.Sheets)
            $own = @{}
            foreach ($sheet in $sheets) { $own[[string]$sheet.Name] = [string]$sheet.Name }
            foreach ($sheet in $sheets) { [void]$units.Add(@{ Name = [string]$sheet.Name; Mark = (ConvertTo-GroupMark (Get-SheetMark $sheet) $own) }) }
        }
        'Word'  { $text = Get-BodyText $Source.Book; if ($text) { [void]$units.Add($text) } }
    }
    return , $units
}

function ConvertTo-GroupMark([string]$Mark, $Names) {
    <# 시트 표(Get-SheetMark)의 수식 칸 글에서 한 무리(넣을 파일 하나 · 받는 쪽의 그 덩이)의 시트를 가리키는 자리를 그 시트의 낱 이름
       표지(「§낱 이름§!」)로 고쳐 쓴다 — ``Names`` 는 실제 시트 이름 → 낱 이름. 앱은 들이는 시트의 이름이 받는 쪽과 겹치면 「이름 (2)」 로
       세우고 그 시트를 가리키는 들인 수식도 따라 고쳐(「데이터!」 → 「'데이터 (2)'!」), 같은 내용이 받는 쪽에서 다른 글이 된다 — 두 쪽을 이
       꼴로 맞춰 견준다. 수식 칸(「=」 로 서는 글)의 가리킴만 고친다 — 글 따옴표 안(「INDIRECT("데이터!B1")」)과 다른 통합 문서의
       가리킴(「[보고.xlsx]데이터!」)은 앱이 안 고치니 두 쪽 모두 그대로 둔다. 셈 #>
    $order = @($Names.Keys | Sort-Object { $_.Length } -Descending)   # 긴 이름부터 — 「데이터」가 「데이터 (2)」 안을 먼저 고치지 않게
    $parts = $Mark -split "`f"
    for ($i = 0; $i -lt $parts.Count; $i++) {
        if (-not $parts[$i].StartsWith('=')) { continue }
        # 「"」 로 가르면 짝수 자리가 따옴표 밖이다 — 글 안의 「""」 는 빈 조각 하나라 짝이 안 어긋난다
        $pieces = $parts[$i] -split '"'
        for ($k = 0; $k -lt $pieces.Count; $k += 2) {
            foreach ($actual in $order) {
                $token = "§$($Names[$actual])§!"
                $pieces[$k] = $pieces[$k].Replace("'" + ($actual -replace "'", "''") + "'!", $token)
                $pieces[$k] = [regex]::Replace($pieces[$k], "(?<![\p{L}\p{N}_.'§\]])" + [regex]::Escape($actual) + '!', $token.Replace('$', '$$'))
            }
        }
        $parts[$i] = $pieces -join '"'
    }
    return ($parts -join "`f")
}

function Test-SheetNameOf([string]$Actual, [string]$Unit) {
    <# 받는 쪽 시트 이름(``Actual``)이 낱 이름(``Unit``)으로 들었을 이름인가 — 같은 이름이거나, 앱이 겹친 이름을 세운 「낱 이름 (N)」. 셈 #>
    return ($Actual -eq $Unit -or $Actual -match ('^' + [regex]::Escape($Unit) + ' \(\d+\)$'))
}

function Get-BlockUnitNames($Block, $Units) {
    <# 받는 쪽 덩이(``Block`` — @{ Index; Name } 들)의 시트마다 그것으로 들었을 낱의 이름 — 실제 이름 → 낱 이름. 같은 이름이 먼저고, 앱이
       겹쳐 세운 「낱 이름 (N)」 이 다음이다. 어느 낱과도 안 맞는 시트는 안 든다. 셈 #>
    $map = @{}
    foreach ($b in $Block) {
        $unit = @($Units | Where-Object { $_.Name -eq $b.Name }) + @($Units | Where-Object { Test-SheetNameOf $b.Name $_.Name }) |
            Select-Object -First 1
        if ($null -ne $unit) { $map[$b.Name] = $unit.Name }
    }
    return $map
}

function New-DocMarks($Document) {
    <# 받는 문서의 표 판 — @{ Deck(파워포인트 — 장 표들, 처음에 한 번 센다); Sheets(엑셀 — 시트 번호 → 표, 처음 견줄 때 한 번 센다) }.
       덩이를 맞춰 볼 때마다 같은 시트를 다시 세지 않게 한 판에 하나를 짓는다 #>
    $deck = if ($App -eq 'PPT') { @(foreach ($slide in @($Document.Slides)) { Get-SlideMark $slide }) } else { @() }
    return @{ Deck = $deck; Sheets = @{} }
}

function Get-DocSheetMark($Document, $Marks, [int]$Index) {
    <# 받는 문서의 ``Index`` 번 시트 표(Get-SheetMark) — 표 판(``Marks`` — New-DocMarks)에 없을 때만 센다 #>
    if (-not $Marks.Sheets.ContainsKey($Index)) { $Marks.Sheets[$Index] = Get-SheetMark $Document.Sheets.Item($Index) }
    return $Marks.Sheets[$Index]
}

function Find-UnitBlock($Document, $Marks, [int]$Start, $Units) {
    <# 문서의 ``Start`` 번째(0 부터) 장 · 시트부터 ``Units`` 만큼이 그 낱과 같은가 — 같으면 자리 글, 아니면 빈 글자. 파워포인트는 장 표가
       차례대로 같아야 하고, 엑셀은 그 덩이 안에 낱마다 같은 이름(앱이 「이름 (2)」 로 세운 것도) · 같은 표의 시트가 따로 있어야 한다.
       표는 표 판(``Marks`` — New-DocMarks)에서 읽고, 엑셀은 덩이의 시트를 낱 이름으로 가리킨 무리 꼴(ConvertTo-GroupMark)로 견준다 #>
    if (-not $Units.Count -or $Start -lt 0) { return '' }
    if ($App -eq 'PPT') {
        if ($Start + $Units.Count -gt $Marks.Deck.Count) { return '' }
        for ($k = 0; $k -lt $Units.Count; $k++) { if ($Marks.Deck[$Start + $k] -cne $Units[$k]) { return '' } }
        return "장 $($Start + 1) 부터 $($Units.Count) 장"
    }
    if ($Start + $Units.Count -gt $Document.Sheets.Count) { return '' }
    $block = @(for ($i = $Start + 1; $i -le $Start + $Units.Count; $i++) { @{ Index = $i; Name = [string]$Document.Sheets.Item($i).Name } })
    $group = Get-BlockUnitNames $block $Units
    $groupMarks = @{}   # 덩이 시트 번호 → 무리 꼴 표 — 이 덩이 안에서 시트마다 한 번 고쳐 쓴다
    $names = New-Object System.Collections.ArrayList
    foreach ($unit in $Units) {
        $hit = $block | Where-Object {
            $n = $_.Name
            if ($names.Contains($n) -or -not (Test-SheetNameOf $n $unit.Name)) { return $false }
            if (-not $groupMarks.ContainsKey($_.Index)) { $groupMarks[$_.Index] = ConvertTo-GroupMark (Get-DocSheetMark $Document $Marks $_.Index) $group }
            $groupMarks[$_.Index] -ceq $unit.Mark
        } | Select-Object -First 1
        if ($null -eq $hit) { return '' }
        [void]$names.Add($hit.Name)
    }
    return "시트 $($names -join ' · ')"
}

function Find-TailBlocks($Document, $Marks, [int]$Total, $UnitLists) {
    <# 낱 덩이들(``UnitLists`` — 파일 차례)이 문서 끝에 차례대로 붙어 있나 — 붙었으면 @{ Where = 덩이마다 자리 글 }, 아니면 $null #>
    $start = $Total
    foreach ($list in $UnitLists) { $start -= $list.Count }
    $where = New-Object System.Collections.ArrayList
    foreach ($list in $UnitLists) {
        $at = Find-UnitBlock $Document $Marks $start $list
        if (-not $at) { return $null }
        [void]$where.Add($at)
        $start += $list.Count
    }
    return @{ Where = $where }
}

function Find-BodyTail([string]$Body, $UnitLists) {
    <# 워드 — 넣을 파일들의 본문 글(``UnitLists`` — 파일마다 글 하나 · 차례대로)이 본문 끝에 문단 경계로 차례대로 붙어 있나 — 붙었으면
       @{ Where = 파일마다 자리 글 }, 아니면 $null #>
    $rest = $Body
    for ($k = $UnitLists.Count - 1; $k -ge 0; $k--) {
        if (-not $UnitLists[$k].Count) { return $null }
        $text = [string]$UnitLists[$k][0]
        if (-not $rest.EndsWith($text, [StringComparison]::Ordinal)) { return $null }
        $before = $rest.Length - $text.Length
        if ($before -gt 0 -and $rest[$before - 1] -ne "`r") { return $null }
        $rest = $rest.Substring(0, $before).TrimEnd($WORD_BODY_TRIM)
    }
    $where = New-Object System.Collections.ArrayList
    foreach ($list in $UnitLists) { [void]$where.Add('본문 끝') }
    return @{ Where = $where }
}

function Open-InsertSource($Application, [string]$File) {
    <# 넣을 파일을 임시 사본으로 한 번 열어 이 판이 그 파일에서 쓰는 것을 함께 낸다 — @{ Units(Get-InsertUnits); Date1904(엑셀 — 날짜의 기준이 1904 인가);
       Names(엑셀 — 통합 문서 이름의 뜻 · Get-NameMeanings); Template(엑셀 — 들일 서식 파일 판 · Save-ShownTemplate) }. 못 열면 $null 이다(들이는 걸음이 다시 열어
       같은 까닭으로 멈춘다). 차례가 뜻이다 — 낱을 받고 서식 파일 판을 저장한 뒤에야 이름의 뜻을 묻는다(묻기가 사본의 시트 이름을 바꾼다).
       서식 파일 판의 임시 파일은 부르는 쪽이 걷는다(Close-InsertSources) #>
    $source = $null
    try { $source = Open-SourceCopy $Application $File } catch { return $null }
    try {
        $read = @{ Units = (Get-InsertUnits $source); Names = @(); Template = $null; Date1904 = $false }
        if ($App -eq 'Excel') {
            $read.Date1904 = [bool]$source.Book.Date1904
            $read.Template = Save-ShownTemplate $source.Book $File
            $read.Names = @(Get-NameMeanings $source.Book $true)
        }
        return $read
    } finally { Close-SourceCopy $source }
}

function Open-InsertSources($Application, $Files) {
    <# 넣을 파일마다 Open-InsertSource — 파일 경로 → 읽은 판(못 열었으면 $null)의 차례 있는 사전 #>
    $reads = [ordered]@{}
    foreach ($file in $Files) { $reads[$file] = Open-InsertSource $Application $file }
    return $reads
}

function Close-InsertSources($Reads) {
    <# 읽은 판들(``Reads`` — Open-InsertSources)이 지은 서식 파일 판의 임시 파일을 걷는다 — 이미 걷혔으면 할 일이 없다 #>
    foreach ($read in @($Reads.Values)) {
        if ($read -and $read.Template -and $read.Template.Temp) { Remove-Item -LiteralPath $read.Template.Temp -ErrorAction SilentlyContinue }
    }
}

function Find-InsertedFiles($Document, $Files, $Reads, $After) {
    <# 넣을 파일마다 앞 부름이 이미 넣은 자리 — 파일 경로 → 자리(글자 · 안 들었으면 빈 글자)의 차례 있는 사전. ``After`` 를 줬으면 그 뒤부터
       파일 차례대로 덩이마다 맞춰 보고 처음 안 맞는 파일에서 멈춘다. 안 줬으면(끝에 넣기 · 워드) 앞에서부터 가장 많은 파일이 차례대로 문서
       끝에 붙은 꼴을 찾는다 — 반만 든 판(앞 파일만 들었다)도 가린다. 넣을 파일의 낱은 읽은 판(``Reads`` — Open-InsertSources)에서 받는다.
       못 연 파일 · 빈 파일은 안 든 것으로 둔다(들이는 걸음이 같은 까닭으로 멈춘다). 문서를 안 건드린다 #>
    $out = [ordered]@{}
    $units = @{}
    foreach ($file in $Files) {
        $out[$file] = ''
        # ⚠ if 식으로 담지 않는다 — 식의 출력은 목록을 풀어, 낱 하나인 목록이 그 낱(해시)이 된다
        $units[$file] = New-Object System.Collections.ArrayList
        if ($Reads[$file]) { $units[$file] = $Reads[$file].Units }
    }
    $marks = New-DocMarks $Document
    if ($App -ne 'Word' -and $null -ne $After) {
        $cursor = [int]$After
        foreach ($file in $Files) {
            $where = Find-UnitBlock $Document $marks $cursor $units[$file]
            if (-not $where) { break }
            $out[$file] = $where
            $cursor += $units[$file].Count
        }
        return $out
    }
    $total = if ($App -eq 'PPT') { $marks.Deck.Count } elseif ($App -eq 'Excel') { [int]$Document.Sheets.Count } else { 0 }
    $body = if ($App -eq 'Word') { Get-BodyText $Document } else { '' }
    for ($i = $Files.Count; $i -ge 1; $i--) {
        $lists = New-Object System.Collections.ArrayList
        for ($k = 0; $k -lt $i; $k++) { [void]$lists.Add($units[$Files[$k]]) }
        $found = if ($App -eq 'Word') { Find-BodyTail $body $lists } else { Find-TailBlocks $Document $marks $total $lists }
        if ($null -eq $found) { continue }
        for ($k = 0; $k -lt $i; $k++) { $out[$Files[$k]] = $found.Where[$k] }
        break
    }
    return $out
}
