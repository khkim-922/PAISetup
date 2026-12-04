<#
    편집으로 열린 오피스 문서 하나를 그 창 안에서 고치고 저장한다 — 창은 닫지 않는다(올리기는 checkin 이 한다).

    부르는 꼴:
        powershell -NoProfile -ExecutionPolicy Bypass -File change_doc.ps1 -Path <받은 파일> -App Word|Excel|PPT -Ops <JSON 파일>
            [-WaitSeconds 30]

    ops — {"replace": [{"old": 옛 조각, "new": 새 조각}…], "insert": [평문 파일 경로…], "after": 장 · 시트 번호 | null,
           "rebuild": 평문 파일 경로 | null, "drop_pivots": 참 · 거짓, "sheets": 평문 파일 경로 | null}
      - replace — 옛 조각은 문서 글자에 **꼭 한 번** 나와야 한다(한 문단 · 한 칸 안. 빈칸 · 탭 · 줄 안 빈칸의 수는 너그럽게 맞춘다).
        바꾼 글은 그 자리 첫 글자의 서식을 따른다. 파워포인트는 장마다 글 칸 · 표 칸 · 묶음 안, 워드는 본문 · 글상자 · 머리글 같은 이야기
        모두, 엑셀은 시트마다 값 칸을 센다 — 엑셀의 수식 칸에 걸리면 안 고친다
      - insert — 평문 파일을 열린 문서로 옮긴다. 파워포인트는 그 덱의 장 모두를 ``after`` 장 뒤에(없으면 끝에, 옮긴 장은 받는 덱의
        디자인을 따른다), 엑셀은 시트 모두를 ``after`` 시트 뒤에(0 이면 맨 앞), 워드는 본문 끝에(``after`` 를 안 받는다)
      - rebuild — 열린 문서의 내용을 평문 파일 하나의 것으로 통째로 갈아 끼운다(홀로만 온다). 엑셀은 그 파일의 시트를 차례 · 이름 ·
        숨김 그대로 세우고 옛 시트 · 통합 문서 이름을 걷는다 — 시트 사이 수식과 그 파일의 이름은 이 통합 문서 안을 가리킨다. 파워포인트는
        그 파일의 장(메모까지)을 차례대로 세우고 옛 장 · 구역을 걷는다 — 장은 열린 덱의 마스터 · 장 크기를 입는다(그 파일의 마스터와
        장마다 칠한 바탕은 안 따라온다). 워드는 본문을 그 파일의 본문으로 갈아 낸다 — 머리글 · 쪽 설정(끝 구역)과 같은 이름의 스타일은 열린
        문서의 것이 남는다. 엑셀에 피벗이 있으면 ``drop_pivots`` 가 참일 때만 갈아 끼운다(새 파일은 피벗을 못 싣는다)
      - sheets — 엑셀만 · 홀로 온다. 평문 통합 문서의 시트마다 이름이 같은 시트의 **내용**을 갈아 끼운다 — 시트는 그대로 두어 다른
        시트의 수식 · 이름이 계속 가리킨다. 그 시트를 원본으로 쓰는 피벗은 원본을 같은 열 · 새 끝 행까지 다시 걸어 새로 고친다. 자동
        필터는 풀고 갈아 끼운 뒤 조건 없이 다시 건다. 새로 고친 피벗이 이웃 칸을 덮거나 오류 칸이 새로 나면 옛 판으로 되돌리고 멈춘다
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
# 마지막 칸 찾기는 형제 스킬 drm-office-read 의 조각이 든다 — 읽는 손과 같은 함수를 쓴다(그 스킬이 곁에 깔린다)
. (Join-Path $PSScriptRoot '..\..\drm-office-read\scripts\excel-extent.ps1')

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
$XL_DATABASE = 1                   # 피벗 캐시 갈래 — 워크시트 범위
$XL_CELL_FORMULAS = -4123          # SpecialCells — 수식 칸
$XL_ERRORS = 16                    # SpecialCells — 그 가운데 오류 값
$XL_SHEET_HIDDEN = 0               # 비켜 둔 옛 시트는 창에 안 보이게
$XL_SHEET_VISIBLE = -1             # 창에 보이는 시트 — 숨긴 시트는 활성으로 못 세운다
# 피벗 원본 글(R1C1) — 「시트!R1C1:R9C2」 · 「'시트 이름'!R1C1:R9C2」, 열 통째면 「시트!C1:C3」. 이름 · 표 · 바깥 자료는 안 맞는다
$PIVOT_SOURCE = "^(?:'((?:[^']|'')+)'|([^'!\[\]]+))!(?:R(\d+)C(\d+):R(\d+)C(\d+)|C(\d+):C(\d+))$"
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

function Get-RebuildRefusal($Document, [string]$File, [bool]$PivotsMayGo) {
    <# 갈아 끼우기 전에 못 할 까닭(글자) — 없으면 $null. 문서를 안 건드린다. ``PivotsMayGo`` 가 거짓이면 엑셀의 피벗도 까닭이다 —
       통째로 갈아 끼우면 사라지고, 사람이 필터를 바꿔 가며 보던 것이라 말없이 잃으면 안 된다 #>
    if (-not (Test-Path -LiteralPath $File -PathType Leaf)) { return "갈아 끼울 파일이 없다: $File" }
    if ([bool]$Document.ReadOnly) { return '문서가 읽기 전용으로 열려 저장할 수 없다 — edit 가 연 창인지 본다' }
    if ($App -eq 'Excel' -and $Document.ProtectStructure) {
        return '통합 문서의 구조가 보호돼 시트를 걷고 들일 수 없다 — 사람이 보호를 풀거나 창에서 고친다'
    }
    if ($App -eq 'Excel' -and -not $PivotsMayGo) {
        $pivots = @(Get-AllPivots $Document)
        if ($pivots.Count) {
            $where = (@($pivots | ForEach-Object { $_.Sheet }) | Select-Object -Unique) -join ' · '
            return "피벗 $($pivots.Count) 개($where)가 있어 통째로 갈아 끼우면 사라진다 — 데이터 시트만 바꾸면 --sheets-from 으로 그 시트만 " +
                   '갈아 끼운다(피벗은 남아 원본을 다시 건다). 피벗을 버려도 된다고 사람이 답했으면 --drop-pivots 를 붙여 다시 부른다'
        }
    }
    if ($App -eq 'Word' -and $Document.ProtectionType -ne $WD_NO_PROTECTION) {
        return '문서가 보호돼 본문을 바꿀 수 없다 — 사람이 보호를 풀거나 창에서 고친다'
    }
    return $null
}

function Get-AllPivots($Document) {
    <# 통합 문서의 피벗마다 @{ Table; Sheet(놓인 시트 이름); Source(원본 글 · 못 읽으면 빈 글자); Cache(캐시 번호) } #>
    foreach ($ws in @($Document.Worksheets)) {
        foreach ($pt in @($ws.PivotTables())) {
            $source = ''
            try { $source = [string]$pt.SourceData } catch { }   # OLAP · 데이터 모델 원본은 글로 못 읽는다 — 시트를 안 가리킨다
            @{ Table = $pt; Sheet = [string]$ws.Name; Source = $source; Cache = [int]$pt.CacheIndex }
        }
    }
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
    <# 새 파일을 가리키는 것이 하나도 없는데 남은 연결 표(시트를 옮길 때 앱이 남긴다)를 걷는다. 걷은 뒤에도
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

function Import-SourceSheets($Document, [string]$File) {
    <# 새 통합 문서(``File``)의 시트를 서식 파일로 삼아 맨 앞에 한 번에 들이고 들인 수를 낸다 — 시트 · 통합 문서 이름 · 차트 계열이 처음부터
       이 통합 문서 안을 가리킨다. ⚠ 새 파일을 통합 문서로 열어 시트를 복사하면 차트가 그 파일로 가는 연결 표를 남기고, 그 표는 아무것도
       안 가리켜도 BreakLink 로 안 걷혀 저장된 파일에 바깥 연결이 선다 #>
    $before = [int]$Document.Sheets.Count
    [void]$Document.Sheets.Add($Document.Sheets.Item(1), [Type]::Missing, [Type]::Missing, $File)
    return [int]$Document.Sheets.Count - $before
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
    try {
        try {
            $Progress.window = $WINDOW_TOUCHED
            $Progress.reached = '옛 시트 이름을 비켜 세우는 중'
            Move-OldSheetsAside $Document
            Remove-BookNames $Document
            $count = Import-SourceSheets $Document $File
            $Progress.reached = "새 시트 $count 개를 들였다"
            $left = Find-SourceRef $Document ([IO.Path]::GetFileName($File))
            if ($left) { throw "새 시트가 그 파일을 바깥으로 가리킨다($left)" }
            if (-not (Remove-OrphanLink $Document ([IO.Path]::GetFullPath($File)))) { throw '그 파일로 가는 연결 표를 못 걷었다' }
        } catch {
            if ($Progress.window -eq $WINDOW_TOUCHED -and (Undo-WorkbookFrom $Document $old $names)) { $Progress.window = $WINDOW_RESTORED }
            throw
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

# ── 시트 내용만 갈아 끼우기 — 시트는 그대로 두어 다른 시트의 수식 · 이름과 피벗이 계속 가리킨다 ──────────────────
# 손(Set-SheetsFrom)은 계획(Get-SheetsPlan)을 받아 시트마다 옛 내용을 비켜 두고 새 내용을 옮긴 뒤 피벗 원본을 다시 건다. 피벗을 새로
# 고친 판이 이웃 칸을 덮었거나 오류 칸을 새로 냈으면 옛 판으로 되돌리고 던진다. ⚠ 엑셀은 경고를 끈 채 피벗이 커지면 아래 · 옆 칸을
# 묻지 않고 덮는다 — 그래서 새로 고치기 전에 피벗 둘레를 떠 두고 뒤에 견준다.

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

function Get-NamedSourceSheet($Document, [string]$SourceData) {
    <# 피벗 원본 글이 이 통합 문서의 이름이면 그 이름이 가리키는 시트 이름, 아니면 빈 글자 #>
    try { return [string]$Document.Names.Item($SourceData).RefersToRange.Worksheet.Name } catch { return '' }
}

function Get-HeaderText($Sheet, $Source) {
    <# 피벗 원본의 머리 줄(필드 이름들) — 탭으로 이은 글 #>
    $values = $Sheet.Range($Sheet.Cells.Item($Source.Top, $Source.Left), $Sheet.Cells.Item($Source.Top, $Source.Right)).Value2
    if ($Source.Left -eq $Source.Right) { return [string]$values }
    return (@(for ($c = 1; $c -le $Source.Right - $Source.Left + 1; $c++) { [string]$values[1, $c] }) -join "`t")
}

function Get-SheetsPlan($Document, $Source) {
    <# 갈아 끼울 시트와 다시 걸 피벗 — @{ Targets; Groups }, 못 할 까닭이 있으면 그 글자. 문서도 새 파일도 안 건드린다.
       Targets: 시트마다 @{ Name; Sheet; From(새 파일의 시트); Address(새 내용의 자리); LastRow(새 끝 행); OldLast(옛 끝 행);
                Filter(옛 자동 필터 범위 · 없으면 빈 글자); Refilter(옛 필터의 머리 줄 · 열에서 끝을 옮긴 새 범위 · 없으면 빈 글자) }
       Groups: 캐시마다 @{ Target; Source(옛 원본 범위); Bottom(새 끝 행); Tables; Version } — 같은 캐시의 피벗은 새 캐시 하나를
       함께 쓴다. 원본 끝이 옛 시트 끝과 떨어져 있었으면(아래 합계 줄을 뺀 원본) 그 간격을 새 끝에서도 지킨다 #>
    if ($Source.Sheets.Count -ne $Source.Worksheets.Count) { return '새 파일에 차트 시트가 있다 — 데이터 시트만 든 통합 문서를 준다' }
    $targets = [ordered]@{}
    foreach ($from in @($Source.Worksheets)) {
        $name = [string]$from.Name
        $sheet = $null
        try { $sheet = $Document.Worksheets.Item($name) } catch { }
        if ($null -eq $sheet) { return "새 파일의 시트 「$name」 이 이 통합 문서에 없다 — 새 시트는 --insert-from 으로 넣는다" }
        if ($sheet.ProtectContents) { return "시트 「$name」 이 보호돼 내용을 바꿀 수 없다 — 사람이 보호를 풀거나 창에서 고친다" }
        if ($sheet.PivotTables().Count) { return "시트 「$name」 에 피벗이 있다 — 피벗이 놓인 시트는 갈아 끼우지 않는다(데이터 시트만 준다)" }
        if ($sheet.ListObjects.Count) {
            return "시트 「$name」 에 표(ListObject)가 있다 — 표가 든 시트는 갈아 끼우지 않는다. 사람이 표를 범위로 바꾸거나 창에서 고친다"
        }
        $used = $from.UsedRange
        $last = (Get-SheetLastCell $from).Row
        $oldLast = (Get-SheetLastCell $sheet).Row
        $filter = ''; $refilter = ''
        if ($sheet.AutoFilterMode) {
            # 필터도 피벗 원본처럼 끝을 옮긴다 — 옛 필터가 아래 합계 줄을 뺐으면 새 판에서도 뺀다
            $f = $sheet.AutoFilter.Range
            $filter = [string]$f.Address($false, $false)
            $end = [Math]::Max($f.Row, $f.Row + $f.Rows.Count - 1 + $last - $oldLast)
            $refilter = [string]$sheet.Range($sheet.Cells.Item($f.Row, $f.Column),
                                             $sheet.Cells.Item($end, $f.Column + $f.Columns.Count - 1)).Address($false, $false)
        }
        $targets[$name] = @{ Name = $name; Sheet = $sheet; From = $from; Address = [string]$used.Address($false, $false)
                             LastRow = $last; OldLast = $oldLast; Filter = $filter; Refilter = $refilter }
    }
    $groups = @{}
    foreach ($p in @(Get-AllPivots $Document)) {
        $old = Get-PivotSourceSheet $p.Source
        if ($null -eq $old) {
            if ($targets.Contains((Get-NamedSourceSheet $Document $p.Source))) {
                return "피벗 「$($p.Table.Name)」($($p.Sheet))의 원본이 이름 「$($p.Source)」 이다 — 이 손은 범위로 건 원본만 다시 건다. " +
                       '사람이 원본을 범위로 바꾸거나 창에서 고친다'
            }
            continue
        }
        if (-not $targets.Contains($old.Sheet)) { continue }
        $t = $targets[$old.Sheet]
        $bottom = if ($old.Whole) { $t.LastRow } else { $old.Bottom + $t.LastRow - $t.OldLast }
        if ($bottom -le $old.Top) { return "새 시트 「$($t.Name)」 에 피벗 「$($p.Table.Name)」 의 머리 줄($($old.Top) 행) 아래 자료가 없다" }
        if ((Get-HeaderText $t.Sheet $old) -ne (Get-HeaderText $t.From $old)) {
            return "새 시트 「$($t.Name)」 의 $($old.Top) 행 머리가 피벗 「$($p.Table.Name)」 의 필드 이름과 다르다 — 피벗 배치가 깨진다. " +
                   '같은 자리에 같은 머리를 두고 다시 짓는다'
        }
        if (-not $groups.ContainsKey($p.Cache)) {
            $groups[$p.Cache] = @{ Target = $t; Source = $old; Bottom = $bottom; Tables = @(); Version = [int]$p.Table.PivotCache().Version }
        }
        $groups[$p.Cache].Tables += $p.Table
    }
    return @{ Targets = @($targets.Values); Groups = @($groups.Values) }
}

function Get-ErrorCells($Sheet) {
    <# 시트의 수식 칸 가운데 오류 값인 칸의 자리(「행,열」)들 — 없으면 빈 모음 #>
    $cells = $null
    try { $cells = $Sheet.UsedRange.SpecialCells($XL_CELL_FORMULAS, $XL_ERRORS) } catch { return @() }   # 하나도 없으면 앱이 던진다
    return @(foreach ($c in @($cells.Cells)) { "$($c.Row),$($c.Column)" })
}

function Get-Neighbours($Sheet) {
    <# 피벗이 놓인 시트의 피벗 밖 칸을 떠 둔다 — @{ Sheet; Cells(「행,열」 → 수식 글); Formats(「행,열」 → 표시 형식); Top; Left; Bottom;
       Right(그 칸들의 테두리); Errors(오류 칸 자리들) }. 피벗 칸은 새로 고치면 바뀌는 것이 맞아 안 뜬다. 표시 형식은 되돌릴 때 글자
       칸이 수로 서지 않게 수식 글보다 먼저 세운다 #>
    $boxes = @(foreach ($pt in @($Sheet.PivotTables())) {
        $r = $pt.TableRange2
        @{ T = $r.Row; L = $r.Column; B = $r.Row + $r.Rows.Count - 1; R = $r.Column + $r.Columns.Count - 1 }
    })
    $used = $Sheet.UsedRange
    $formulas = $used.Formula
    $rows, $cols, $top, $left = $used.Rows.Count, $used.Columns.Count, $used.Row, $used.Column
    $cells = @{}
    $formats = @{}
    $edge = @{ Top = [int]::MaxValue; Left = [int]::MaxValue; Bottom = 0; Right = 0 }
    for ($i = 1; $i -le $rows; $i++) {
        for ($j = 1; $j -le $cols; $j++) {
            $value = if ($rows -eq 1 -and $cols -eq 1) { $formulas } else { $formulas[$i, $j] }
            if ($null -eq $value -or [string]$value -eq '') { continue }
            $row = $top + $i - 1
            $col = $left + $j - 1
            $inside = $false
            foreach ($b in $boxes) { if ($row -ge $b.T -and $row -le $b.B -and $col -ge $b.L -and $col -le $b.R) { $inside = $true; break } }
            if ($inside) { continue }
            $cells["$row,$col"] = [string]$value
            $formats["$row,$col"] = $Sheet.Cells.Item($row, $col).NumberFormat
            $edge.Top = [Math]::Min($edge.Top, $row); $edge.Left = [Math]::Min($edge.Left, $col)
            $edge.Bottom = [Math]::Max($edge.Bottom, $row); $edge.Right = [Math]::Max($edge.Right, $col)
        }
    }
    return @{ Sheet = $Sheet; Cells = $cells; Formats = $formats; Top = $edge.Top; Left = $edge.Left; Bottom = $edge.Bottom; Right = $edge.Right
              Errors = @(Get-ErrorCells $Sheet) }
}

function Get-FormulaGrid($Shot) {
    <# 떠 둔 칸들의 테두리 안의 지금 수식 글 — (행, 열) 로 읽는 scriptblock. 칸마다 앱에 묻지 않고 한 번에 읽는다 #>
    $sheet = $Shot.Sheet
    $grid = $sheet.Range($sheet.Cells.Item($Shot.Top, $Shot.Left), $sheet.Cells.Item($Shot.Bottom, $Shot.Right)).Formula
    $one = $Shot.Top -eq $Shot.Bottom -and $Shot.Left -eq $Shot.Right
    return { param($row, $col) if ($one) { [string]$grid } else { [string]$grid[($row - $Shot.Top + 1), ($col - $Shot.Left + 1)] } }.GetNewClosure()
}

function Find-Collision($Shots) {
    <# 피벗을 새로 고친 뒤 — 떠 둔 칸이 바뀌었거나 오류 칸이 새로 났으면 그 자리와 까닭(글자), 아니면 빈 글자 #>
    foreach ($shot in $Shots) {
        $sheet = $shot.Sheet
        if ($shot.Cells.Count) {
            $now = Get-FormulaGrid $shot
            foreach ($key in $shot.Cells.Keys) {
                $row, $col = [int[]]($key -split ',')
                if ((& $now $row $col) -ne $shot.Cells[$key]) {
                    return "$($sheet.Name)!$($sheet.Cells.Item($row, $col).Address($false, $false)) 를 피벗이 덮었다"
                }
            }
        }
        foreach ($key in @(Get-ErrorCells $sheet)) {
            if ($shot.Errors -notcontains $key) {
                $row, $col = [int[]]($key -split ',')
                return "$($sheet.Name)!$($sheet.Cells.Item($row, $col).Address($false, $false)) 에 오류가 새로 났다(피벗이 커져 수식 · 펼침을 막았다)"
            }
        }
    }
    return ''
}

function Restore-Neighbours($Shots) {
    <# 떠 둔 칸 가운데 바뀐 것을 떠 둔 수식 글로 되돌린다 — 피벗 원본을 옛 범위로 되돌린 뒤에 부른다 #>
    foreach ($shot in $Shots) {
        if (-not $shot.Cells.Count) { continue }
        $now = Get-FormulaGrid $shot
        foreach ($key in $shot.Cells.Keys) {
            $row, $col = [int[]]($key -split ',')
            if ((& $now $row $col) -ne $shot.Cells[$key]) {
                $cell = $shot.Sheet.Cells.Item($row, $col)
                $cell.NumberFormat = $shot.Formats[$key]
                $cell.Formula = $shot.Cells[$key]
            }
        }
    }
}

function Save-SheetAside($Document, $Sheet, [string]$Name) {
    <# 시트의 옛 내용을 숨긴 사본 시트로 비켜 두고 그 사본을 낸다 — 사본은 시트 곁에 선다. 다른 시트의 수식 · 피벗은 사본이 아니라
       그 시트를 계속 가리킨다 #>
    $before = @{}
    foreach ($s in @($Document.Sheets)) { $before[[string]$s.Name] = $true }
    $Sheet.Copy([System.Reflection.Missing]::Value, $Sheet)
    # ⚠ 숨긴 시트의 사본은 「뒤에」를 줘도 그 앞에 선다 — 자리가 아니라 새로 선 이름으로 찾는다
    $aside = @($Document.Sheets) | Where-Object { -not $before.ContainsKey([string]$_.Name) } | Select-Object -First 1
    $aside.Name = $Name
    $aside.Visible = $XL_SHEET_HIDDEN
    return $aside
}

function Copy-SheetContent($Sheet, $From, [string]$Address, [string]$FilterAt) {
    <# 시트의 칸을 다 비우고 ``From`` 의 쓰인 범위를 같은 자리(``Address``)로 옮긴다 — 값과 칸 서식이 함께 와서 글자 칸은 글자로 선다.
       자동 필터를 먼저 걷어 걸러진 행이 다 보인 판에 옮기고, ``FilterAt``(범위 주소)이 있으면 거기에 조건 없이 다시 건다.
       열 너비 · 사람이 숨긴 행은 시트의 것이 남는다. ⚠ 걸러진 범위를 복사하면 보이는 행만 온다 — ``From`` 의 필터도 걷는다(``From`` 은
       새 파일의 읽기 전용 사본이거나 비켜 둔 옛 시트라 사람의 것이 아니다) #>
    if ($From.AutoFilterMode) { $From.AutoFilterMode = $false }
    if ($Sheet.AutoFilterMode) { $Sheet.AutoFilterMode = $false }
    [void]$Sheet.Cells.Clear()
    [void]$From.UsedRange.Copy($Sheet.Range($Address))
    if ($FilterAt) { [void]$Sheet.Range($FilterAt).AutoFilter() }
}

function Set-PivotSources($Document, $Groups, [bool]$Back) {
    <# 캐시마다 새 캐시를 지어 그 피벗들에 건다 — 열은 옛 원본 그대로, 끝 행은 새 내용의 끝(``Back`` 이면 옛 원본의 끝). 같은 캐시를 쓰던
       피벗은 새 캐시 하나를 함께 쓴다. 거는 순간 피벗이 새로 고쳐진다. 열 통째 원본은 다시 걸지 않고 캐시만 새로 고친다. ⚠ 앱은 다른 피벗이 이미 받은 캐시로 ChangePivotCache 하는 것을
       거절해, 둘째부터는 캐시 번호를 옮겨 붙인다 — 아무도 안 쓰게 된 옛 캐시는 앱이 걷고 번호를 다시 매기니 번호는 그때마다 첫 피벗에서 읽는다 #>
    foreach ($g in $Groups) {
        $old = $g.Source
        $first = $g.Tables[0]
        if ($old.Whole) { [void]$first.PivotCache().Refresh(); continue }   # 열 통째 원본은 새 행을 이미 품는다
        $bottom = if ($Back) { $old.Bottom } else { $g.Bottom }
        $data = "'" + ($g.Target.Name -replace "'", "''") + "'!R$($old.Top)C$($old.Left):R$($bottom)C$($old.Right)"
        $first.ChangePivotCache($Document.PivotCaches().Create($XL_DATABASE, $data, $g.Version))
        foreach ($pt in @($g.Tables | Select-Object -Skip 1)) { $pt.CacheIndex = $first.CacheIndex }
    }
}

function Undo-SheetsFrom($Document, $Done, $Groups, $Shots, [string]$SourceFullName) {
    <# 갈아 끼운 시트(``Done``)를 비켜 둔 사본의 내용으로 되돌리고 사본을 걷은 뒤, 피벗 원본을 옛 범위로 되돌리고 피벗이 덮은 칸을 다시
       세운다 — 옮긴 수식이 남긴 새 파일로의 연결 표도 걷는다. 다 되돌렸으면 $true. 자동 필터는 옛 범위에 조건 없이 다시 선다(옛 조건은 안 돌아온다) #>
    try {
        for ($i = $Done.Count - 1; $i -ge 0; $i--) {
            $t = $Done[$i]
            Copy-SheetContent $t.Sheet $t.Aside $t.Aside.UsedRange.Address($false, $false) $t.Filter
            $t.Aside.Delete()
        }
        Set-PivotSources $Document $Groups $true
        Restore-Neighbours $Shots
        return (Remove-OrphanLink $Document $SourceFullName)
    } catch { return $false }
}

function Set-SheetsFrom($Application, $Document, $Plan, $Progress) {
    <# 계획(Get-SheetsPlan)의 시트마다 내용을 갈아 끼우고 피벗 원본을 다시 걸어 새로 고친다. 피벗이 이웃 칸을 덮었거나 오류 칸을 새로
       냈으면 옛 판으로 되돌리고 던진다. 무엇을 바꿨나 한 줄을 낸다 #>
    $alerts = $Application.DisplayAlerts
    $Application.DisplayAlerts = $false   # 이름이 부딪치거나 시트를 걷을 때의 물음이 이 손을 묶지 않게 — 끝나면 되돌린다
    $run = [guid]::NewGuid().ToString('N').Substring(0, $RUN_MARK_LENGTH)
    $done = New-Object System.Collections.ArrayList
    $hosts = @{}
    foreach ($g in $Plan.Groups) { foreach ($pt in $g.Tables) { $hosts[[string]$pt.Parent.Name] = $pt.Parent } }
    $pivots = @($Plan.Groups | ForEach-Object { $_.Tables }).Count
    $source = [string]$Plan.Targets[0].From.Parent.FullName   # 옮긴 수식이 이 파일을 가리키면 바깥 연결이 선다
    try {
        $shots = @(foreach ($h in $hosts.Values) { Get-Neighbours $h })
        try {
            foreach ($t in $Plan.Targets) {
                $Progress.window = $WINDOW_TOUCHED
                $Progress.reached = "시트 「$($t.Name)」 의 옛 내용을 비켜 두는 중"
                $t.Aside = Save-SheetAside $Document $t.Sheet "$OLD_SHEET$run-$($done.Count + 1)"
                [void]$done.Add($t)
                $Progress.reached = "시트 「$($t.Name)」 에 새 내용을 옮기는 중"
                Copy-SheetContent $t.Sheet $t.From $t.Address $t.Refilter
            }
            if (@($Document.LinkSources($XL_LINK_EXCEL)) -contains $source) {
                throw ('새 파일의 수식이 그 파일의 다른 시트를 가리켜 사라질 임시 파일로의 바깥 연결이 섰다 — 데이터 시트는 값으로 짓거나 ' +
                       '같은 시트 안만 가리키게 짓는다')
            }
            $Progress.reached = "시트 $($done.Count) 개를 갈아 끼우고 피벗 $pivots 개의 원본을 다시 거는 중"
            Set-PivotSources $Document $Plan.Groups $false
            $hit = Find-Collision $shots
            if ($hit) { throw "$hit — 사람이 피벗 둘레를 비우거나 창에서 고친다" }
        } catch {
            if ($Progress.window -eq $WINDOW_TOUCHED -and (Undo-SheetsFrom $Document $done $Plan.Groups $shots $source)) {
                $Progress.window = $WINDOW_RESTORED
            }
            throw
        }
        foreach ($t in $done) { $t.Aside.Delete() }
        $Progress.window = $WINDOW_REBUILT
        $Progress.reached = "시트 $($done.Count) 개를 갈아 끼우고 피벗 $pivots 개를 새로 고쳤다"
        $shown = @($done | Where-Object { $_.Sheet.Visible -eq $XL_SHEET_VISIBLE } | Select-Object -First 1)
        if ($shown.Count) { [void]$shown[0].Sheet.Activate() }   # 숨긴 데이터 시트는 활성으로 못 세운다
        $filtered = @($done | Where-Object { $_.Filter }).Count
        return "시트 $($done.Count) 개($(@($done | ForEach-Object { $_.Name }) -join ' · ')) · 피벗 $pivots 개의 원본을 새 끝 행까지 다시 걸었다" +
               $(if ($filtered) { " · 자동 필터는 조건 없이 다시 걸었다" } else { '' })
    } finally {
        $Application.DisplayAlerts = $alerts
    }
}

$spec = Get-Content -Raw -Encoding UTF8 -LiteralPath $Ops | ConvertFrom-Json
$replace = @($spec.replace | Where-Object { $null -ne $_ })
$insert = @($spec.insert | Where-Object { $_ })
$after = $spec.after
$rebuild = [string]$spec.rebuild
$dropPivots = [bool]$spec.drop_pivots
$sheets = [string]$spec.sheets
$progress = @{ reached = ''; window = $WINDOW_UNTOUCHED }

$found = Find-OpenDocument $Path $WaitSeconds
if ($null -eq $found) { Write-Result $false @() $false ''; exit 2 }
$application, $doc = $found.Application, $found.Document
$applied = @()
try {
    if ($rebuild) {
        # 갈아 끼우기는 홀로 온다 — 그 파일이 문서 전체라 조각 · 끼워 넣기를 함께 안 본다
        $why = Get-RebuildRefusal $doc $rebuild $dropPivots
        if ($why) { Write-Result $true @() $false $why; exit 3 }
        $where = & $REBUILD_HAND[$App] $application $doc $rebuild $progress
        $applied += @{ op = 'rebuild'; where = $where; file = $rebuild }
    } elseif ($sheets) {
        # 시트만 갈아 끼우기도 홀로 온다 — 새 파일의 시트가 그 시트들의 내용 전체다
        $why = Get-RebuildRefusal $doc $sheets $true
        if ($why) { Write-Result $true @() $false $why; exit 3 }
        $alerts = $application.DisplayAlerts
        $application.DisplayAlerts = $false   # 새 파일을 열 때의 링크 · 호환 물음이 이 손을 묶지 않게
        $source = $null
        try {
            $source = Open-SourceCopy $application $sheets
            $sheetPlan = Get-SheetsPlan $doc $source.Book
            if ($sheetPlan -is [string]) { Write-Result $true @() $false $sheetPlan; exit 3 }
            $where = Set-SheetsFrom $application $doc $sheetPlan $progress
        } finally {
            Close-SourceCopy $source
            $application.DisplayAlerts = $alerts
        }
        $applied += @{ op = 'sheets'; where = $where; file = $sheets }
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
    Write-Result $true $applied $false ('고치다 멈췄다: ' + $_.Exception.Message) $(if ($rebuild -or $sheets) { $progress } else { $null })
    exit 1
} finally {
    Release $doc; Release $application
}
