<#
    편집으로 열린 오피스 문서 하나를 그 창 안에서 고치고 저장한다 — 창은 닫지 않는다(올리기는 checkin 이 한다).

    부르는 꼴:
        powershell -NoProfile -ExecutionPolicy Bypass -File change_doc.ps1 -Path <받은 파일> -App Word|Excel|PPT -Ops <JSON 파일>
            [-WaitSeconds 30]

    ops — {"replace": [{"old": 옛 조각, "new": 새 조각}…], "insert": [평문 파일 경로…], "after": 장 · 시트 번호 | null,
           "rebuild": 평문 파일 경로 | null}
      - replace — 옛 조각은 문서 글자에 **꼭 한 번** 나와야 한다(한 문단 · 한 칸 안. 빈칸 · 탭 · 줄 안 빈칸의 수는 너그럽게 맞춘다).
        바꾼 글은 그 자리 첫 글자의 서식을 따른다. 파워포인트는 장마다 글 칸 · 표 칸 · 묶음 안, 워드는 본문 · 글상자 · 머리글 같은 이야기
        모두, 엑셀은 시트마다 값 칸을 센다 — 엑셀의 수식 칸에 걸리면 안 고친다
      - insert — 평문 파일을 열린 문서로 옮긴다. 파워포인트는 그 덱의 장 모두를 ``after`` 장 뒤에(없으면 끝에, 옮긴 장은 받는 덱의
        디자인을 따른다), 엑셀은 시트 모두를 ``after`` 시트 뒤에(0 이면 맨 앞), 워드는 본문 끝에(``after`` 를 안 받는다)
      - rebuild — 열린 문서의 내용을 평문 파일 하나의 것으로 통째로 갈아 끼운다(홀로만 온다). 엑셀은 그 파일의 시트를 차례 · 이름 ·
        숨김 그대로 세우고 옛 시트 · 통합 문서 이름을 걷는다 — 시트 사이 수식과 그 파일의 이름은 이 통합 문서 안을 가리킨다. 파워포인트는
        그 파일의 장(메모까지)을 차례대로 세우고 옛 장 · 구역을 걷는다 — 장은 열린 덱의 마스터 · 장 크기를 입는다(그 파일의 마스터와
        장마다 칠한 바탕은 안 따라온다). 워드는 본문을 그 파일의 본문으로 갈아 낸다 — 머리글 · 쪽 설정(끝 구역)과 같은 이름의 스타일은 열린
        문서의 것이 남는다
      - 다 비면 저장 안 된 고침이 있을 때만 저장한다(올리기 미리 보기가 창의 판을 디스크에 세운다)

    내는 것: 표준 출력에 JSON 한 줄({"found":…,"applied":[{"op":…,"where":…}…],"saved":…,"why":…}, 갈아 끼우다 멈췄으면
    "rebuild":{"reached":어디까지 갔나의 글,"window":창의 상태 untouched · touched · restored · rebuilt}). 종료 값 0 고치고 저장했다 · 2 시한 안에 그 문서가 안
    떴다 · 3 못 고칠 까닭이 있어 **아무것도 안 고쳤다**(why) · 1 고치다 멈췄다(applied 까지 고쳤고 저장하지 않았다 — 창에 그 판이 떠
    있다).

    못 고칠 까닭(조각이 0 번 · 여러 번 · 수식 칸 · 넣을 자리 밖 · 구조나 보호로 잠긴 문서)을 다 가린 뒤에야 문서를 건드린다 — 반쯤 고친
    판을 안 남긴다. 조각 바꾸기가 먼저고 끼워 넣기가 뒤다 — 조각은 원래 문서를 가리키는 말이다. 갈아 끼우기는 새 것을 다 들인 뒤에야 옛
    것을 걷고, 들이다 멈추면 들인 것을 걷어 창의 문서를 옛 판으로 되돌린다. 저장은 다 된 뒤 끝에 한 번이다. 찾는 손은 곁의
    office_doc.ps1 이 든다.
#>
[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)][string]$Path,
    [Parameter(Mandatory = $true)][ValidateSet('Word', 'Excel', 'PPT')][string]$App,
    [Parameter(Mandatory = $true)][string]$Ops,
    [int]$WaitSeconds = 30
)

$ErrorActionPreference = 'Stop'
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
. (Join-Path $PSScriptRoot 'office_doc.ps1')

$SPACE = '[ \t 　]+'      # 조각 안의 빈칸 한 무리 — 화면에 보이는 빈칸의 수 · 꼴이 달라도 맞춘다(줄은 안 건넌다)
$MSO_GROUP = 6                     # 파워포인트 도형 갈래 — 묶음
$MSO_TRUE = -1
$WD_FIND_STOP = 0
$WD_COLLAPSE_END = 0
$STORY_WORD = @{ 1 = '본문'; 2 = '각주'; 3 = '미주'; 4 = '메모'; 5 = '글상자'; 6 = '머리글'; 7 = '머리글'; 8 = '바닥글'; 9 = '바닥글';
                 10 = '머리글'; 11 = '바닥글' }
$WD_NO_PROTECTION = -1
$XL_FORMULAS = -4123               # 엑셀 찾기 — 수식 글에서
$XL_PART = 2                       # 엑셀 찾기 — 칸 글의 일부
$XL_LINK_EXCEL = 1                 # 엑셀 연결 갈래 — 통합 문서
$XL_VISIBLE = -1
$XL_NO_LINK_UPDATE = 0             # 엑셀 열기 — 바깥 연결을 새로 고치지 않는다
$OLD_SHEET = '~ecm-old-'           # 걷을 옛 시트가 비켜 서는 이름 — 새 파일의 시트 이름과 안 부딪친다
$RUN_MARK_LENGTH = 6               # 비킨 이름에 붙이는 판 표의 길이 — 시트 이름 한도(31 자) 안에 든다
$SOURCE_COPY_PREFIX = 'ecm-rebuild-'   # 새 통합 문서를 여는 임시 사본의 이름 머리
# 갈아 끼우다 멈춘 창의 상태 — 결과 줄의 rebuild.window. 읽는 쪽은 ecm.py 의 REBUILD_WINDOW_* 다
$WINDOW_UNTOUCHED = 'untouched'    # 창의 문서를 안 건드렸다
$WINDOW_TOUCHED = 'touched'        # 옛 것과 새 것이 섞인 채다
$WINDOW_RESTORED = 'restored'      # 건드렸다가 옛 판으로 되돌렸다
$WINDOW_REBUILT = 'rebuilt'        # 새 내용으로 다 갈아 끼웠다(저장은 아직)
# 앱마다 갈아 끼우는 손. ⚠ PowerShell 변수 이름은 대소문자를 안 가린다 — 몸의 $rebuild(파일 경로)와 다른 이름이어야 한다
$REBUILD_HAND = @{ 'Excel' = 'Set-WorkbookFrom'; 'PPT' = 'Set-DeckFrom'; 'Word' = 'Set-BodyFrom' }

function Write-Result([bool]$Found, $Applied, [bool]$Saved, [string]$Why, $Rebuild = $null) {
    $result = @{ found = $Found; applied = @($Applied); saved = $Saved; why = $Why }
    if ($null -ne $Rebuild) { $result.rebuild = $Rebuild }
    Write-Output ($result | ConvertTo-Json -Compress -Depth 4)
}

function Get-Pattern([string]$Old) {
    return ((($Old.Trim() -split $SPACE) | ForEach-Object { [regex]::Escape($_) }) -join $SPACE)
}

# ── 글이 든 자리 — 앱마다 { Where; Text; Set(새 판의 글) } 를 낸다 ─────────────────────────

function Add-ShapeSpots($Shape, [string]$Where, $Out) {
    try { if ($Shape.Type -eq $MSO_GROUP) { foreach ($s in $Shape.GroupItems) { Add-ShapeSpots $s $Where $Out }; return } } catch { }
    try {
        if ($Shape.HasTable -eq $MSO_TRUE) {
            $table = $Shape.Table
            for ($r = 1; $r -le $table.Rows.Count; $r++) {
                for ($c = 1; $c -le $table.Columns.Count; $c++) {
                    [void]$Out.Add(@{ Where = "$Where 표 $r 행 $c 열"; Range = $table.Cell($r, $c).Shape.TextFrame.TextRange })
                }
            }
            return
        }
    } catch { }
    try { if ($Shape.HasTextFrame -eq $MSO_TRUE) { [void]$Out.Add(@{ Where = $Where; Range = $Shape.TextFrame.TextRange }) } } catch { }
}

function Get-Spots($Document) {
    <# 글이 든 자리들 — 파워포인트 · 워드는 TextRange · Range, 엑셀은 칸(시트 · 행 · 열 · 수식인가) #>
    $out = New-Object System.Collections.ArrayList
    switch ($App) {
        'PPT' {
            foreach ($slide in $Document.Slides) {
                foreach ($shape in $slide.Shapes) { Add-ShapeSpots $shape ("장 " + $slide.SlideIndex) $out }
            }
        }
        'Word' {
            foreach ($story in $Document.StoryRanges) {
                $s = $story
                while ($null -ne $s) {
                    $word = $STORY_WORD[[int]$s.StoryType]
                    [void]$out.Add(@{ Where = $(if ($word) { $word } else { '이야기 ' + $s.StoryType }); Range = $s })
                    $s = $s.NextStoryRange
                }
            }
        }
        'Excel' {
            foreach ($sheet in $Document.Worksheets) {
                $used = $sheet.UsedRange
                $formulas = $used.Formula
                $rows, $cols, $top, $left = $used.Rows.Count, $used.Columns.Count, $used.Row, $used.Column
                for ($r = 1; $r -le $rows; $r++) {
                    for ($c = 1; $c -le $cols; $c++) {
                        $value = if ($rows -eq 1 -and $cols -eq 1) { $formulas } else { $formulas[$r, $c] }
                        if ($value -is [string] -and $value) {
                            [void]$out.Add(@{ Where = $sheet.Name + '!' + $sheet.Cells.Item($top + $r - 1, $left + $c - 1).Address($false, $false);
                                              Sheet = $sheet; Row = $top + $r - 1; Col = $left + $c - 1; Text = $value;
                                              Formula = $value.StartsWith('=') })
                        }
                    }
                }
            }
        }
    }
    return , $out
}

function Get-Text($Spot) {
    if ($App -eq 'Excel') { return $Spot.Text }
    try { return [string]$Spot.Range.Text } catch { return '' }
}

function Set-Piece($Spot, [System.Text.RegularExpressions.Match]$Hit, [string]$New) {
    switch ($App) {
        'PPT' {
            $piece = $Spot.Range.Characters($Hit.Index + 1, $Hit.Length)
            $piece.Text = ($New -replace "`r?`n", "`r")
        }
        'Word' {
            # 이야기 글의 자리와 Range 의 자리는 필드 · 숨은 글에서 어긋난다 — 맞은 글 그대로를 그 이야기 안에서 찾아 간다.
            # 워드 찾기는 ^ 를 특수 글자(^p 따위)로 읽는다 — ^^ 로 풀어 글자 그대로 찾는다
            $found = $Spot.Range.Duplicate
            $found.Find.ClearFormatting()
            if (-not $found.Find.Execute(($Hit.Value -replace '\^', '^^'), $true, $false, $false, $false, $false, $true, $WD_FIND_STOP)) {
                throw "워드가 맞은 글을 다시 못 찾았다: $($Hit.Value)"
            }
            $found.Text = ($New -replace "`r?`n", "`r")
        }
        'Excel' {
            $text = $Spot.Text.Substring(0, $Hit.Index) + $New + $Spot.Text.Substring($Hit.Index + $Hit.Length)
            $Spot.Sheet.Cells.Item($Spot.Row, $Spot.Col).Formula = $text   # 사람이 칸에 친 것과 같다 — 수는 수로 선다
        }
    }
}

function Find-Pieces($Spots, $Replace) {
    <# 바꿀 조각마다 꼭 한 자리 — @{ Spot; Hit; New; Old } 들. 하나라도 0 번 · 여러 번 · 수식 칸이면 그 까닭(글자)을 낸다 #>
    $plan = @()
    foreach ($pair in $Replace) {
        $old, $new = [string]$pair.old, [string]$pair.new
        $pattern = Get-Pattern $old
        $hits = @()
        foreach ($spot in $Spots) {
            foreach ($m in [regex]::Matches((Get-Text $spot), $pattern)) { $hits += @{ Spot = $spot; Hit = $m } }
        }
        if ($hits.Count -eq 0) { return "「$old」 이 문서 글자에 없다 — 화면에 보이는 글자 그대로, 한 문단 · 한 칸 안의 조각을 준다" }
        if ($hits.Count -gt 1) {
            $where = (@($hits | ForEach-Object { $_.Spot.Where }) | Select-Object -Unique) -join ' · '
            return "「$old」 이 문서에 $($hits.Count) 번 나온다($where) — 앞뒤 글을 더 붙여 한 번만 나오는 조각을 준다"
        }
        if ($App -eq 'Excel' -and $hits[0].Spot.Formula) {
            return "「$old」 이 수식 칸($($hits[0].Spot.Where))에 있다 — 수식은 안 고친다. 사람이 그 칸을 화면에서 고친다"
        }
        $plan += @{ Spot = $hits[0].Spot; Hit = $hits[0].Hit; New = $new; Old = $old }
    }
    return , $plan
}

function Get-InsertPlace($Document, $After) {
    <# 끼워 넣을 자리의 끝 번호(장 · 시트 수)와 받는 ``after`` 가 맞나 — 틀리면 까닭(글자) #>
    switch ($App) {
        'PPT'   { $count = $Document.Slides.Count; $what = '장' }
        'Excel' { $count = $Document.Sheets.Count; $what = '시트' }
        'Word'  { if ($null -ne $After) { return '워드는 본문 끝에만 넣는다 — --after 를 빼고 준다' }; return $null }
    }
    if ($null -ne $After -and ([int]$After -lt 0 -or [int]$After -gt $count)) {
        return "--after $After 는 이 문서의 $what 수($count) 밖이다 — 0 부터 $count 까지"
    }
    return $null
}

function Add-FromFile($Application, $Document, [string]$File, [ref]$After) {
    switch ($App) {
        'PPT' {
            $at = if ($null -eq $After.Value) { $Document.Slides.Count } else { [int]$After.Value }
            $added = $Document.Slides.InsertFromFile($File, $at)
            $After.Value = $at + [int]$added
            return "장 $($at + 1) 부터 $added 장"
        }
        'Excel' {
            $alerts = $Application.DisplayAlerts
            $Application.DisplayAlerts = $false   # 원본 통합 문서의 링크 · 호환 물음이 이 손을 묶지 않게 — 끝나면 되돌린다
            try {
                $source = $Application.Workbooks.Open($File, 0, $true)
                try {
                    $at = if ($null -eq $After.Value) { $Document.Sheets.Count } else { [int]$After.Value }
                    $count = $source.Sheets.Count
                    if ($at -eq 0) { $source.Sheets.Copy($Document.Sheets.Item(1)) }
                    else { $source.Sheets.Copy([System.Reflection.Missing]::Value, $Document.Sheets.Item($at)) }
                    $After.Value = $at + $count
                    return "시트 $($at + 1) 부터 $count 개"
                } finally { $source.Close($false); Release $source }
            } finally { $Application.DisplayAlerts = $alerts }
        }
        'Word' {
            $end = $Document.Content
            $end.Collapse($WD_COLLAPSE_END)
            $end.InsertFile($File)
            return '본문 끝'
        }
    }
}

# ── 내용 갈아 끼우기 — 앱마다 손 하나 ──────────────────────────────────────────────────────
# 손은 (앱, 문서, 파일, 걸음 판 @{ reached; window })을 받아 무엇으로 갈아 끼웠나 한 줄을 낸다. reached 는 어디까지 갔나의 글, window 는
# 창의 상태($WINDOW_*)다. 엑셀 · 파워포인트 손은 새 것을 다 들인 뒤에야 옛 것을 걷고, 들이다 멈추면 들인 것을 걷어 창의 문서를 옛 판으로
# 되돌린 뒤 다시 던진다. 워드 손은 한 걸음이라 되돌릴 걸음이 없다. 저장은 손이 안 한다 — 몸이 끝에 한 번 한다.

function Get-RebuildRefusal($Document, [string]$File) {
    <# 갈아 끼우기 전에 못 할 까닭(글자) — 없으면 $null. 문서를 안 건드린다 #>
    if (-not (Test-Path -LiteralPath $File -PathType Leaf)) { return "갈아 끼울 파일이 없다: $File" }
    if ([bool]$Document.ReadOnly) { return '문서가 읽기 전용으로 열려 저장할 수 없다 — edit 가 연 창인지 본다' }
    if ($App -eq 'Excel' -and $Document.ProtectStructure) {
        return '통합 문서의 구조가 보호돼 시트를 걷고 들일 수 없다 — 사람이 보호를 풀거나 창에서 고친다'
    }
    if ($App -eq 'Word' -and $Document.ProtectionType -ne $WD_NO_PROTECTION) {
        return '문서가 보호돼 본문을 바꿀 수 없다 — 사람이 보호를 풀거나 창에서 고친다'
    }
    return $null
}

function Get-BookNames($Document) {
    <# 통합 문서 범위의 이름들 — 되돌릴 때 다시 세울 @{ Name; RefersTo; Visible }. 시트 범위 이름(「시트!이름」)은 시트와 함께 가고 온다 #>
    foreach ($n in @($Document.Names)) {
        if ($n.Name -notmatch '!') { @{ Name = $n.Name; RefersTo = $n.RefersTo; Visible = [bool]$n.Visible } }
        Release $n
    }
}

function Remove-BookNames($Document) {
    <# 통합 문서 범위의 이름을 걷는다 — 남기면 새 파일의 같은 이름이 들어올 때 옛 뜻이 이겨 옛 시트를 걷는 순간 #REF! 가 된다.
       앱이 걷기를 거절하는 숨은 이름은 둔다 #>
    foreach ($n in @($Document.Names)) {
        if ($n.Name -notmatch '!') { try { $n.Delete() } catch { } }
        Release $n
    }
}

function Move-OldSheetsAside($Document) {
    <# 옛 시트를 걷기 전까지 비켜 서는 이름으로 바꾼다 — 새 파일의 시트 이름이 그대로 서고, 새 파일의 이름이 옛 시트에 붙지 않게.
       판마다 다른 표를 붙인다 — 앞 판이 옛 시트를 다 못 걷고 멈춘 창에서 다시 불러도 남은 비킨 이름과 안 부딪친다 #>
    $run = [guid]::NewGuid().ToString('N').Substring(0, $RUN_MARK_LENGTH)
    $i = 0
    foreach ($s in @($Document.Sheets)) { $i++; $s.Name = "$OLD_SHEET$run-$i"; Release $s }
}

function Find-SourceRef($Document, [string]$SourceName) {
    <# 그 파일(통합 문서 이름 ``SourceName``)을 가리키는 이름 · 수식 칸 · 차트 계열의 처음 하나 — 자리(글자), 없으면 빈 글자 #>
    $mark = "[$SourceName]"
    foreach ($n in @($Document.Names)) {
        $hit, $name = ([string]$n.RefersTo).Contains($mark), $n.Name
        Release $n
        if ($hit) { return "이름 $name" }
    }
    $charts = @()
    foreach ($ws in @($Document.Worksheets)) {
        $cell = $ws.UsedRange.Find($mark, [Type]::Missing, $XL_FORMULAS, $XL_PART)
        if ($null -ne $cell) { return $ws.Name + '!' + $cell.Address($false, $false) }
        foreach ($o in @($ws.ChartObjects())) { $charts += @{ Where = "$($ws.Name) 의 차트"; Chart = $o.Chart } }
    }
    foreach ($c in @($Document.Charts)) { $charts += @{ Where = "차트 시트 $($c.Name)"; Chart = $c } }
    foreach ($c in $charts) {
        foreach ($s in @($c.Chart.SeriesCollection())) {
            $formula = ''
            try { $formula = [string]$s.Formula } catch { }   # 계열 꼴에 따라 수식을 못 읽는 것이 있다 — 그런 계열은 칸을 안 가리킨다
            if ($formula.Contains($mark)) { return $c.Where }
        }
    }
    return ''
}

function Remove-OrphanLink($Document, [string]$SourceFullName) {
    <# 새 파일을 가리키는 것이 하나도 없는데 남은 연결 표(시트를 옮길 때 앱이 남긴다 — 차트가 든 시트에서 났다)를 걷는다. 걷은 뒤에도
       남았으면 $false #>
    foreach ($link in @($Document.LinkSources($XL_LINK_EXCEL))) {
        if ($link -eq $SourceFullName) { $Document.BreakLink($link, $XL_LINK_EXCEL) }
    }
    return -not (@($Document.LinkSources($XL_LINK_EXCEL)) -contains $SourceFullName)
}

function Undo-WorkbookFrom($Document, $Old, $Names) {
    <# 들인 시트(맨 앞의 늘어난 수)를 걷고 옛 시트 이름 · 통합 문서 이름을 되돌린다 — 다 되돌렸으면 $true #>
    try {
        for ($i = $Document.Sheets.Count - $Old.Count; $i -ge 1; $i--) { $Document.Sheets.Item($i).Delete() }
        for ($i = 1; $i -le $Old.Count; $i++) {
            $s = $Document.Sheets.Item($i)
            if ($s.Name -ne $Old[$i - 1]) { $s.Name = $Old[$i - 1] }
            Release $s
        }
        Remove-BookNames $Document
        $whole = $true
        foreach ($n in $Names) {
            # 이름마다 따로 — 앱이 걷기를 거절해 남아 있는 숨은 이름(_xlfn. 따위)은 다시 세우기도 거절한다. 남아 있으면 되돌린 것이다
            try { Release ($Document.Names.Add($n.Name, $n.RefersTo, $n.Visible)) }
            catch { if (-not (@($Document.Names | ForEach-Object { $_.Name }) -contains $n.Name)) { $whole = $false } }
        }
        return $whole
    } catch { return $false }
}

function Open-SourceCopy($Application, [string]$File) {
    <# 새 통합 문서를 겹치지 않는 이름의 임시 사본으로 읽기 전용으로 연다 — 이름이 같은 통합 문서는 함께 못 연다. @{ Book; Copy } 를 낸다 #>
    $copy = Join-Path ([IO.Path]::GetTempPath()) ($SOURCE_COPY_PREFIX + [guid]::NewGuid().ToString('N') + [IO.Path]::GetExtension($File))
    Copy-Item -LiteralPath $File -Destination $copy
    try { return @{ Book = $Application.Workbooks.Open($copy, $XL_NO_LINK_UPDATE, $true); Copy = $copy } }
    catch { Remove-Item -LiteralPath $copy -ErrorAction SilentlyContinue; throw }
}

function Close-SourceCopy($Source) {
    <# 연 임시 사본을 저장 없이 닫고 지운다 — 안 열렸으면($null) 할 일이 없다 #>
    if ($null -eq $Source) { return }
    try { $Source.Book.Close($false) } finally { Release $Source.Book; Remove-Item -LiteralPath $Source.Copy -ErrorAction SilentlyContinue }
}

function Import-SourceSheets($Document, $Source) {
    <# 새 통합 문서의 시트를 한 번에 맨 앞에 들이고 들인 수를 낸다 — 함께 옮긴 시트끼리의 수식은 서로를 가리킨다. 들어온 통합 문서
       이름은 새 파일을 바깥 통합 문서로 가리키므로, 같은 이름의 시트가 선 이 통합 문서로 돌린다(그런 이름이 없으면 앱이 거절한다 —
       남았는지는 부른 쪽이 Find-SourceRef 로 본다) #>
    $Source.Sheets.Copy($Document.Sheets.Item(1))
    try { $Document.ChangeLink($Source.FullName, $Document.FullName, $XL_LINK_EXCEL) } catch { }
    return [int]$Source.Sheets.Count
}

function Remove-OldSheets($Document, [int]$Keep) {
    <# 맨 앞 ``Keep`` 개 뒤의 시트 — 비켜 선 옛 시트 — 를 걷는다 #>
    for ($i = $Document.Sheets.Count; $i -gt $Keep; $i--) { $Document.Sheets.Item($i).Delete() }
}

function Show-FirstSheet($Document, [int]$Count) {
    <# 맨 앞 ``Count`` 개 시트 가운데 처음 보이는 것을 앞에 세우고 그 이름들을 낸다 — 창이 새 내용을 보이게(못 세워도 내용은 섰다) #>
    $sheets = @(1..$Count | ForEach-Object { $Document.Sheets.Item($_) })
    $first = $sheets | Where-Object { $_.Visible -eq $XL_VISIBLE } | Select-Object -First 1
    if ($null -ne $first) { try { [void]$first.Activate() } catch { } }
    return @($sheets | ForEach-Object { $_.Name })
}

function Set-WorkbookFrom($Application, $Document, [string]$File, $Progress) {
    <# 열린 통합 문서의 시트와 통합 문서 이름을 그 파일의 것으로 갈아 끼운다 — 옛 것을 비켜 세우고 새 것을 들인 뒤, 새 파일을 가리키는 것이
       하나도 없을 때만 옛 시트를 걷는다. 들이다 멈추면 옛 판으로 되돌린다 #>
    $alerts = $Application.DisplayAlerts
    $Application.DisplayAlerts = $false   # 이름이 부딪치거나 시트를 걷을 때의 물음이 이 손을 묶지 않게 — 끝나면 되돌린다
    $old = @($Document.Sheets | ForEach-Object { $_.Name })   # 되돌릴 때의 옛 시트 이름 · 통합 문서 이름
    $names = @(Get-BookNames $Document)
    $source = $null
    try {
        try {
            $source = Open-SourceCopy $Application $File
            $Progress.window = $WINDOW_TOUCHED
            $Progress.reached = '옛 시트 이름을 비켜 세우는 중'
            Move-OldSheetsAside $Document
            Remove-BookNames $Document
            $count = Import-SourceSheets $Document $source.Book
            $Progress.reached = "새 시트 $count 개를 들였다"
            $left = Find-SourceRef $Document $source.Book.Name
            if ($left) { throw "새 시트가 그 파일을 바깥으로 가리킨다($left)" }
            if (-not (Remove-OrphanLink $Document $source.Book.FullName)) { throw '그 파일로 가는 연결 표를 못 걷었다' }
        } catch {
            if ($Progress.window -eq $WINDOW_TOUCHED -and (Undo-WorkbookFrom $Document $old $names)) { $Progress.window = $WINDOW_RESTORED }
            throw
        } finally {
            Close-SourceCopy $source
        }
        $Progress.reached = "새 시트 $count 개를 들이고 옛 시트를 걷는 중"
        Remove-OldSheets $Document $count
        $Progress.window = $WINDOW_REBUILT
        $Progress.reached = "새 시트 $count 개를 들이고 옛 시트 $($old.Count) 개를 다 걷었다"
        $shown = Show-FirstSheet $Document $count
        return "시트 $count 개($($shown -join ' · ')) — 옛 시트 $($old.Count) 개를 걷었다"
    } finally {
        $Application.DisplayAlerts = $alerts
    }
}

function Set-DeckFrom($Application, $Document, [string]$File, $Progress) {
    <# 열린 덱의 장을 그 파일의 장으로 갈아 끼운다 — 그 파일의 장(메모까지)을 끝에 들인 뒤 옛 장과 구역을 걷는다. 들인 장은 이 덱의
       마스터 · 장 크기를 입는다 #>
    $old = [int]$Document.Slides.Count
    try {
        $Progress.window = $WINDOW_TOUCHED
        $Progress.reached = '새 장을 들이는 중'
        $added = [int]$Document.Slides.InsertFromFile($File, $old)
        if ($added -lt 1) { throw '그 파일에 장이 없다' }
        $Progress.reached = "새 장 $added 장을 들였다"
    } catch {
        try {
            while ($Document.Slides.Count -gt $old) { $Document.Slides.Item($Document.Slides.Count).Delete() }
            $Progress.window = $WINDOW_RESTORED
        } catch { }
        throw
    }
    $Progress.reached = "새 장 $added 장을 들이고 옛 장을 걷는 중"
    for ($i = 1; $i -le $old; $i++) { $Document.Slides.Item(1).Delete() }
    # 옛 덱의 구역 — 남기면 새 장이 옛 끝 구역의 이름 아래 선다. 그 파일의 구역은 장을 들일 때 안 따라온다
    $sections = $Document.SectionProperties
    for ($i = $sections.Count; $i -ge 1; $i--) { $sections.Delete($i, $false) }
    $Progress.window = $WINDOW_REBUILT
    $Progress.reached = "새 장 $added 장을 들이고 옛 장 $old 장을 다 걷었다"
    return "장 $added 장 — 옛 장 $old 장을 걷었다"
}

function Set-BodyFrom($Application, $Document, [string]$File, $Progress) {
    <# 열린 문서의 본문을 그 파일의 본문으로 갈아 낸다 — 문서 전체 범위에 넣으면 그 자리를 파일이 갈아 내는 한 걸음이다. 머리글 · 쪽
       설정을 든 끝 문단 표는 열린 문서의 것이 남아, 본문 끝에 빈 문단 하나가 선다 #>
    $Progress.window = $WINDOW_TOUCHED
    $Progress.reached = '본문을 갈아 내는 중'
    $Document.Content.InsertFile($File)
    $Progress.window = $WINDOW_REBUILT
    $Progress.reached = '본문을 갈아 냈다'
    return "본문 — 문단 $($Document.Paragraphs.Count) 개"
}

$spec = Get-Content -Raw -Encoding UTF8 -LiteralPath $Ops | ConvertFrom-Json
$replace = @($spec.replace | Where-Object { $null -ne $_ })
$insert = @($spec.insert | Where-Object { $_ })
$after = $spec.after
$rebuild = [string]$spec.rebuild
$progress = @{ reached = ''; window = $WINDOW_UNTOUCHED }

$found = Find-OpenDocument $Path $WaitSeconds
if ($null -eq $found) { Write-Result $false @() $false ''; exit 2 }
$application, $doc = $found.Application, $found.Document
$applied = @()
try {
    if ($rebuild) {
        # 갈아 끼우기는 홀로 온다 — 그 파일이 문서 전체라 조각 · 끼워 넣기를 함께 안 본다
        $why = Get-RebuildRefusal $doc $rebuild
        if ($why) { Write-Result $true @() $false $why; exit 3 }
        $where = & $REBUILD_HAND[$App] $application $doc $rebuild $progress
        $applied += @{ op = 'rebuild'; where = $where; file = $rebuild }
    } else {
        # 못 고칠 까닭을 다 가린다 — 하나라도 걸리면 아무것도 안 건드린다
        $plan = @()
        if ($replace.Count) {
            $plan = Find-Pieces (Get-Spots $doc) $replace
            if ($plan -is [string]) { Write-Result $true @() $false $plan; exit 3 }
        }
        if ($insert.Count) {
            $why = Get-InsertPlace $doc $after
            if ($why) { Write-Result $true @() $false $why; exit 3 }
            foreach ($file in $insert) {
                if (-not (Test-Path -LiteralPath $file -PathType Leaf)) { Write-Result $true @() $false "넣을 파일이 없다: $file"; exit 3 }
            }
        }
        foreach ($step in $plan) {
            Set-Piece $step.Spot $step.Hit $step.New
            $applied += @{ op = 'replace'; where = $step.Spot.Where; old = $step.Old; new = $step.New }
        }
        $place = $after
        foreach ($file in $insert) {
            $where = Add-FromFile $application $doc ([string]$file) ([ref]$place)
            $applied += @{ op = 'insert'; where = $where; file = [string]$file }
        }
    }
    $saved = $false
    if ($applied.Count -or -not (Test-Clean $doc)) { $doc.Save(); $saved = $true }
    Write-Result $true $applied $saved ''
    exit 0
} catch {
    Write-Result $true $applied $false ('고치다 멈췄다: ' + $_.Exception.Message) $(if ($rebuild) { $progress } else { $null })
    exit 1
} finally {
    Release $doc; Release $application
}
