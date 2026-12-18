<#
    평문 파일을 오피스 문서 하나에 입히고 저장한다 — 조각 바꾸기 · 끼워 넣기 · 통째 갈아 끼우기 · 시트 갈아 끼우기 · 행 더하기. 감긴 문서도 오피스 창
    안에서 고쳐 저장하면 감긴 채 남는다.

    부르는 꼴:
        powershell -NoProfile -File change_doc.ps1 -Path <파일> -App Word|Excel|PPT -Ops <JSON 파일>
            [-WaitSeconds 30 | -Open]
        powershell -NoProfile -File change_doc.ps1 -CheckOnly -App Word|Excel|PPT -Ops <JSON 파일>

    대상 — 부르는 쪽이 아는 사실을 인자로 받는다.
      - 기다림(기본 · 문서함) — 다른 손이 그 파일을 창에 띄우는 중이다. 떠 있는 앱에서 전체 경로가 같은 문서를 ``WaitSeconds`` 안에
        찾아 그 창에서 고치고 저장한다. 창은 닫지 않는다(문서함은 올리기가 닫는다)
      - ``-Open``(로컬 파일) — 한 번 찾아 열린 창이 있으면 그 창에서(사람의 저장 안 한 고침이 있으면 손대기 전에 멈춘다), 없으면 숨은
        앱을 띄워 쓰기로 열고 고쳐 저장한 뒤 닫는다. 사람의 다른 문서와 앱은 그대로 둔다(office-session.ps1 의 규칙). 문서함 에이전트가 받은
        파일 · 입힐 수 없는 꼴(PDF 따위) · 그 앱의 꼴이 아닌 파일은 받지 않는다
      - ``-CheckOnly`` — 문서 없이 가릴 못 할 까닭(아래 ops 의 꼴 · 그 앱이 받는가)만 가려 done · refused 로 끝난다. 값 자리 하나만 싣는다

    ops — {"replace": [{"old": 옛 조각, "new": 새 조각}…], "insert": [평문 파일 경로…], "after": 장 · 시트 번호 | null,
           "rebuild": 평문 파일 경로 | null, "drop_pivots": 참 · 거짓, "sheets": 평문 파일 경로 | null,
           "rows": {"sheet": 시트 이름, "like": 본보기 행, "after": 그 행 뒤에 넣는다, "values": [{열 글자: 값…}…], "count": "out" | "in"} | null}
      - replace — 옛 조각은 문서 글자에 **꼭 한 번** 나와야 한다(한 문단 · 한 칸 안. 빈칸 · 탭 · 줄 안 빈칸의 수는 너그럽게 맞춘다).
        바꾼 글은 그 자리 첫 글자의 서식을 따른다. 파워포인트는 장마다 글 칸 · 표 칸 · 묶음 안, 워드는 본문 · 글상자 · 머리글 같은 이야기
        모두, 엑셀은 시트마다 값 칸을 센다 — 엑셀의 수식 칸에 걸리면 안 고친다. 조각끼리 겹치면 받지 않는다. 새 글 안에 든 옛 조각
        (「총액 120 억」 → 「총액 120 억 (확정)」)은 이미 바뀐 자리라 안 센다
      - 다시 부름 — 시간 초과 뒤 같은 부름을 다시 받아도 문서에는 한 번만 든다. 옛 조각이 새 글 안에만 남은 조각, 내용(장의 도형 수와 글 ·
        시트의 이름과 수식 글 — 같은 파일의 시트를 가리키는 자리는 앱이 겹친 이름을 「이름 (2)」 로 세워도 같은 것으로 본다 · 문단 경계에 선 본문 글)이 앞 부름이 넣었을 자리(after 뒤 · 문서 끝)에 그대로 있는 넣을 파일은 이미 든
        것이다 — 하나라도 있으면 아무것도 안 고치고 「이미 들었다」로 거절한다(반만 든 판도 — 아직 안 든 것을 댄다). 새 글이 옛 조각을
        안 품는 짝은 이미 바꿨나를 글로 못 가려 「없다」에 새 글의 자리를 붙인다
      - insert — 평문 파일을 열린 문서로 옮긴다. 파워포인트는 그 덱의 장 모두를 ``after`` 장 뒤에(없으면 끝에, 옮긴 장은 받는 덱의
        디자인을 따른다), 엑셀은 시트 모두를 ``after`` 시트 뒤에(0 이면 맨 앞 · 숨긴 시트는 숨긴 채 · 들인 차트 · 수식은 이 통합 문서
        안을 가리킨다. 이름이 같은 시트가 있으면 들인 시트가 「이름 (2)」 로 선다. 넣을 파일의 통합 문서 이름이 이 통합 문서에 다른 뜻으로 있으면 손대기
        전에 멈춘다 — 들이면 이 통합 문서의 뜻이 남아 그 이름을 쓰는 들인 수식이 말없이 다른 범위를 셈한다),
        워드는 본문 끝에(``after`` 를 안 받는다)
      - rebuild — 열린 문서의 내용을 평문 파일 하나의 것으로 통째로 갈아 끼운다(홀로만 온다). 엑셀은 그 파일의 시트를 차례 · 이름 ·
        숨김 그대로 세우고 옛 시트 · 통합 문서 이름을 걷는다 — 시트 사이 수식과 그 파일의 이름은 이 통합 문서 안을 가리킨다. 파워포인트는
        그 파일의 장(메모까지)을 차례대로 세우고 옛 장 · 구역을 걷는다 — 장은 열린 덱의 마스터 · 장 크기를 입는다(그 파일의 마스터와
        장마다 칠한 바탕은 안 따라온다). 워드는 본문을 그 파일의 본문으로 갈아 낸다 — 머리글 · 쪽 설정(끝 구역)과 같은 이름의 스타일은 열린
        문서의 것이 남는다. 엑셀에 피벗이 있으면 ``drop_pivots`` 가 참일 때만 갈아 끼운다(새 파일은 피벗을 못 싣는다)
      - sheets — 엑셀만 · 홀로 온다. 평문 통합 문서의 시트마다 이름이 같은 시트의 **내용**을 갈아 끼운다 — 시트는 그대로 두어 다른
        시트의 수식 · 이름이 계속 가리킨다. 그 시트를 원본으로 쓰는 피벗은 원본을 같은 열 · 새 끝 행까지 다시 걸어 새로 고친다. 자동
        필터는 풀고 갈아 끼운 뒤 조건 없이 다시 건다. 새로 고친 피벗이 이웃 칸을 덮거나 오류 칸이 새로 나면 옛 판으로 되돌리고 멈춘다.
        새 파일의 통합 문서 이름이 이 통합 문서에 다른 뜻으로 있으면 손대기 전에 멈춘다(옮긴 수식이 이 통합 문서의 뜻을 셈한다)
      - rows — 엑셀만 · 홀로 온다. ``after`` 행 뒤에 values 의 행 수만큼 행을 넣고, 넣은 행마다 ``like`` 행을 통째로 본뜬 뒤(서식 · 높이 ·
        병합 · 입력 규칙 · 수식 — 수식은 새 자리를 가리키게 옮는다) 글 칸을 비우고 values 를 쓴다. 값은 글 · 수 · 참거짓 · null(비움)이고, 글은
        글로 들며(앱이 수 · 날짜로 바꾸지 않는다) ``=`` 로 시작하면 영어 함수 이름 · A1 꼴의 수식이다. 안 준 열은 비고 본보기의 수식은 남는다.
        넣은 뒤 새 행을 셈하는 자리(수식 칸 · 피벗 원본)를 잰다 — 새 행에 시험 값을 넣어 값이 바뀐 수식 칸을 센다(다른 시트 · 이름 · 열 통째
        참조가 다 걸린다). ``count`` 가 out(기본 — 예시 행이 실적 · 목표로 셈해지지 않는다)인데 셈하는 자리가 있으면 넣은 행을 걷고 그 자리를
        대며 거절한다. in 이면 셈하는 자리를 결과에 싣는다. 시트가 없거나 보호됐거나 자동 필터가 행을 숨겼거나, 본보기 행이 비었거나 여러
        행 병합에 들거나, 넣을 자리가 병합을 가로지르거나 값의 열이 병합의 첫 열이 아니면 손대기 전에 멈춘다. 넣을 자리 바로 밑에 같은 값의
        행들이 이미 있으면 「이미 들었다」로 거절한다
      - 다 비면 저장 안 된 고침이 있을 때만 저장한다(문서함의 올리기 미리 보기가 창의 판을 디스크에 세운다)
      - 파일 경로는 부르는 자리 기준의 상대 경로도 받는다

    내는 것: 표준 출력에 JSON 한 줄({"found":…,"opened":…,"applied":[{"op":…,"where":…}…],"saved":…,"why":…}, 갈아 끼우다 멈췄으면
    "rebuild":{"reached":어디까지 갔나의 글,"window":창의 상태}, 이미 들어 거절했으면 "already":[{"op":…,"where":…}…]). ``opened`` 는 이
    손이 문서를 제가 열었나(-Open 에서 열린 창이 없던 판)다.
    종료 값과 창 상태 낱말은 곁의 값 파일 putback.json 의 열쇠로 이른다 — done 고치고 저장했다 · not_found 시한 안에 그 문서가 안 떴다 ·
    refused 못 고칠 까닭이 있어 **아무것도 안 고쳤다**(why — 문서를 찾기 전의 까닭이면 found 가 거짓이다) · stopped 고치다 멈췄다(applied
    까지 고쳤고 저장하지 않았다 — 찾은 창이면 그 판이 창에 떠 있고, 제가 연 문서면 저장 없이 닫아 디스크의 판이 그대로다). 창 상태는
    untouched(안 건드렸다) · touched(옛 것과 새 것이 섞였다) · restored(옛 판으로 되돌렸다) · rebuilt(다 갈아 끼우고 저장만 못 했다)다.

    못 고칠 까닭(ops 의 꼴 · 읽기 전용 · 구조나 보호로 잠긴 문서 · 이미 든 것 · 조각이 0 번 · 여러 번 · 수식 칸 · 넣을 자리 밖 · 엑셀 통합
    문서 이름의 다른 뜻)을 다 가린 뒤에야
    문서를 건드린다 — 반쯤 고친 판을 안 남긴다. 조각 바꾸기가 먼저고 끼워 넣기가 뒤다 — 조각은 원래 문서를 가리키는 말이다. 갈아
    끼우기는 새 것을 다 들인 뒤에야 옛 것을 걷고, 들이다 멈추면 들인 것을 걷어 문서를 옛 판으로 되돌린다. 저장은 다 된 뒤 끝에
    한 번이다. 찾는 손 · 사람의 앱과 문서의 규칙은 office-session.ps1, 띄우기 · 끝내기는 office-base.ps1 이 든다.
#>
[CmdletBinding(DefaultParameterSetName = 'Put')]
param(
    [Parameter(Mandatory = $true, ParameterSetName = 'Put')][string]$Path,
    [Parameter(Mandatory = $true)][ValidateSet('Word', 'Excel', 'PPT')][string]$App,
    [Parameter(Mandatory = $true)][string]$Ops,
    [Parameter(ParameterSetName = 'Put')][int]$WaitSeconds = 30,
    [Parameter(ParameterSetName = 'Put')][switch]$Open,
    [Parameter(Mandatory = $true, ParameterSetName = 'Check')][switch]$CheckOnly
)

$ErrorActionPreference = 'Stop'
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
. (Join-Path $PSScriptRoot 'office-values.ps1')
if (-not $CheckOnly) {
    # 가리기만 하는 판은 값 자리만 싣는다 — 띄우기(바탕)는 제가 여는 판에만 실어, 문서함 판은 그 C# 형을 안 짓는다
    if ($Open) { . (Join-Path $PSScriptRoot 'office-base.ps1') }
    . (Join-Path $PSScriptRoot 'office-session.ps1')
    . (Join-Path $PSScriptRoot 'excel-extent.ps1')
}

# ── 값 파일 putback.json — 종료 값 · 창 상태 낱말 · 입힐 꼴. 못 읽거나 빠지면 그 자리에서 던진다(깨진 설치) ──────────────
$putBack = Get-Content -LiteralPath $PUTBACK_FILE -Raw -Encoding UTF8 -ErrorAction Stop | ConvertFrom-Json
$EXIT_DONE, $EXIT_STOPPED, $EXIT_NOT_FOUND, $EXIT_REFUSED = $putBack.exit.done, $putBack.exit.stopped, $putBack.exit.not_found,
    $putBack.exit.refused
$WINDOW_UNTOUCHED, $WINDOW_TOUCHED, $WINDOW_RESTORED, $WINDOW_REBUILT = $putBack.window.untouched, $putBack.window.touched,
    $putBack.window.restored, $putBack.window.rebuilt
$PUT_BACK_APP = @{}
foreach ($pair in @($putBack.app_of_ext.PSObject.Properties)) { $PUT_BACK_APP[$pair.Name] = [string]$pair.Value }
Remove-Variable putBack, pair -ErrorAction SilentlyContinue
if ($null -eq $EXIT_REFUSED -or -not $WINDOW_REBUILT -or -not $PUT_BACK_APP.Count) { throw "입히기 값이 다 안 섰다: $PUTBACK_FILE — 스킬 drm-office-read 를 다시 깐다" }
# 앱마다 갈아 끼우는 손. ⚠ PowerShell 변수 이름은 대소문자를 안 가린다 — 손 안의 지역 이름과 겹치지 않게 짓는다
$REBUILD_HAND = @{ 'Excel' = 'Set-WorkbookFrom'; 'PPT' = 'Set-DeckFrom'; 'Word' = 'Set-BodyFrom' }
$UnseenSpots = 0          # 글을 못 읽은 자리의 수 — 자리를 훑는 손(Add-ShapeSpots · Get-Spots · Get-Text)이 이 범위에 더한다

function Write-Result([bool]$Found, $Applied, [bool]$Saved, [string]$Why, $Rebuild = $null, [bool]$Opened = $false, $Already = @()) {
    $result = @{ found = $Found; opened = $Opened; applied = @($Applied); saved = $Saved; why = $Why }
    if (@($Already).Count) { $result.already = @($Already) }
    if ($null -ne $Rebuild) { $result.rebuild = $Rebuild }
    Write-Output ($result | ConvertTo-Json -Compress -Depth 4)
}

function New-AsidePrefix {
    <# 이 판의 옛 시트가 비켜 서는 이름의 머리 — 판마다 다른 표를 붙인다. 앞 판이 옛 시트를 다 못 걷고 멈춘 창에서 다시 불러도 남은 비킨
       이름과 안 부딪친다 #>
    return "$OLD_SHEET$([guid]::NewGuid().ToString('N').Substring(0, $RUN_MARK_LENGTH))-"
}

function Get-Pattern([string]$Old) {
    return ((($Old.Trim() -split $PIECE_SPACE) | ForEach-Object { [regex]::Escape($_) }) -join $PIECE_SPACE)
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
    # 글 칸을 못 물은 도형은 못 본 자리로 센다 — 조각이 「없다」는 말에 그 수를 붙인다(Find-Pieces). 속성 받기가 지면 던지지 않고 $null 이
    # 오므로 그 값으로도 가른다
    $hasText = $null
    try { $hasText = $Shape.HasTextFrame } catch { }
    if ($null -eq $hasText) { $script:UnseenSpots++; return }
    if ($hasText -eq $MSO_TRUE) { [void]$Out.Add(@{ Where = $Where; Range = $Shape.TextFrame.TextRange }) }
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
                # 끝 칸을 못 센 시트는 못 본 자리로 센다 — 조각이 「없다」는 말에 그 수가 붙는다(Find-Pieces)
                try { $range = Get-SheetDataRange $sheet } catch { $script:UnseenSpots++; continue }
                if ($null -eq $range) { continue }
                $formulas = Get-CellGrid $range 'Formula'
                for ($r = 1; $r -le $formulas.GetLength(0); $r++) {
                    for ($c = 1; $c -le $formulas.GetLength(1); $c++) {
                        $value = $formulas[$r, $c]
                        if ($value -is [string] -and $value) {
                            [void]$out.Add(@{ Where = $sheet.Name + '!' + $sheet.Cells.Item($r, $c).Address($false, $false);
                                              Sheet = $sheet; Row = $r; Col = $c; Text = $value; Formula = $value.StartsWith('=') })
                        }
                    }
                }
            }
        }
    }
    return , $out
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

function Set-Piece($Spot, [System.Text.RegularExpressions.Match]$Hit, [string]$New) {
    switch ($App) {
        'PPT' {
            $piece = $Spot.Range.Characters($Hit.Index + 1, $Hit.Length)
            $piece.Text = ConvertTo-WrittenText $New
        }
        'Word' {
            # 이야기 글의 자리와 Range 의 자리는 필드 · 숨은 글에서 어긋난다 — 맞은 글 그대로를 그 이야기 안에서 찾아 간다.
            # 워드 찾기는 ^ 를 특수 글자(^p 따위)로 읽는다 — ^^ 로 풀어 글자 그대로 찾는다
            $found = $Spot.Range.Duplicate
            $found.Find.ClearFormatting()
            if (-not $found.Find.Execute(($Hit.Value -replace '\^', '^^'), $true, $false, $false, $false, $false, $true, $WD_FIND_STOP)) {
                throw "워드가 맞은 글을 다시 못 찾았다: $($Hit.Value)"
            }
            $found.Text = ConvertTo-WrittenText $New
        }
        'Excel' {
            $text = $Spot.Text.Substring(0, $Hit.Index) + $New + $Spot.Text.Substring($Hit.Index + $Hit.Length)
            $Spot.Sheet.Cells.Item($Spot.Row, $Spot.Col).Formula = $text   # 사람이 칸에 친 것과 같다 — 수는 수로 선다
        }
    }
}

function Find-Pieces($Spots, $Replace) {
    <# 바꿀 조각마다 꼭 한 자리 — @{ Spot; Hit; New; Old; Already } 들. 조각마다 맞는 자리를 찾고(Find-PieceSpots) 옛 조각이 새 글 안에만
       있으면 이미 든 조각이다(Already 참 · Where 는 그 자리) — 같은 부름을 다시 받은 판이다. 그 밖에 꼭 한 자리가 아니거나 수식 칸이면 그
       까닭(글자 — Get-PieceRefusal)을 낸다. 자리마다 글은 한 번만 읽는다(조각마다 다시 읽으면 앱을 그만큼 더 오가고, 못 읽은 자리의 수가
       부풀어 센다) — 그래서 엑셀 칸 · 파워포인트 글 상자 하나에 든 조각 둘은 입히는 손이 거절한다(Get-SharedSpotRefusal). 워드는 조각마다
       그 이야기 안에서 맞은 글을 다시 찾아 간다(Set-Piece) #>
    $plan = @()
    $texts = @(foreach ($spot in $Spots) { Get-Text $spot })
    foreach ($pair in $Replace) {
        $old, $new = [string]$pair.old, [string]$pair.new
        $found = Find-PieceSpots -Spots $Spots -Texts $texts -Old $old -New $new
        if ($found.Hits.Count -eq 0 -and $found.InNew.Count) {
            $plan += @{ Old = $old; New = $new; Already = $true; Where = (@($found.InNew | Select-Object -Unique) -join ' · ') }
            continue
        }
        $why = Get-PieceRefusal -Old $old -New $new -Found $found
        if ($why) { return $why }
        $plan += @{ Spot = $found.Hits[0].Spot; Hit = $found.Hits[0].Hit; New = $new; Old = $old; Already = $false }
    }
    return , $plan
}

function Find-PieceSpots($Spots, $Texts, [string]$Old, [string]$New) {
    <# 조각 하나가 자리마다(-Texts 는 -Spots 의 한 번 읽은 글) 어디 맞나 — @{ Hits(@{ Spot; Hit } 들); InNew(새 글 안에만 든 자리);
       NewAt(새 글이 있는 자리); Written(새 글의 무늬 — 지우는 조각이면 빈 글) }. 새 글 안에 든 옛 조각(새 글이 옛 조각을 품는 짝)은 이미
       바뀐 자리라 Hits 에 안 센다 #>
    $pattern = Get-Pattern $Old
    $written = if ($New.Trim()) { Get-Pattern (ConvertTo-WrittenText $New) } else { '' }   # 지우는 조각은 이미 들었나를 글로 못 가린다
    $hits = @()
    $inNew = @()
    $newAt = @()
    for ($i = 0; $i -lt $Texts.Count; $i++) {
        $spot = $Spots[$i]
        $covers = if ($written) { @([regex]::Matches($Texts[$i], $written)) } else { @() }
        if ($covers.Count) { $newAt += $spot.Where }
        foreach ($m in [regex]::Matches($Texts[$i], $pattern)) {
            if (@($covers | Where-Object { $_.Index -le $m.Index -and $_.Index + $_.Length -ge $m.Index + $m.Length }).Count) { $inNew += $spot.Where; continue }
            $hits += @{ Spot = $spot; Hit = $m }
        }
    }
    return @{ Hits = $hits; InNew = $inNew; NewAt = $newAt; Written = $written }
}

function Get-PieceRefusal([string]$Old, [string]$New, $Found) {
    <# 조각 하나의 찾은 자리(Find-PieceSpots)가 꼭 한 자리가 아니거나 수식 칸이면 그 까닭(글자), 아니면 $null. 0 번이면서 새 글이 옛 조각을
       안 품는 짝은 옛 조각이 없고 새 글이 있어도 앞 부름이 바꾼 것인지 옛 조각을 잘못 준 것인지 글로 못 가려, 「없다」에 새 글의 자리를 붙인다 #>
    $hits = @($Found.Hits)
    if ($hits.Count -eq 0) {
        $unseen = if ($script:UnseenSpots) { " — 글을 못 읽은 자리 $($script:UnseenSpots) 곳은 못 봤다" } else { '' }
        $gone = if (-not $Found.Written) { ' — 지우는 조각이면 앞 부름이 이미 지웠을 수 있다' }
                elseif ($Found.NewAt.Count) { " — 새 글 「$New」 은 $(@($Found.NewAt | Select-Object -Unique) -join ' · ') 에 있다: 앞 부름이 바꿨으면 문서는 이미 그 판이다" }
                else { '' }
        return "「$Old」 이 문서 글자에 없다$unseen$gone — 화면에 보이는 글자 그대로, 한 문단 · 한 칸 안의 조각을 준다"
    }
    if ($hits.Count -gt 1) {
        $where = (@($hits | ForEach-Object { $_.Spot.Where }) | Select-Object -Unique) -join ' · '
        return "「$Old」 이 문서에 $($hits.Count) 번 나온다($where) — 앞뒤 글을 더 붙여 한 번만 나오는 조각을 준다"
    }
    if ($App -eq 'Excel' -and $hits[0].Spot.Formula) {
        return "「$Old」 이 수식 칸($($hits[0].Spot.Where))에 있다 — 수식은 안 고친다. 사람이 그 칸을 화면에서 고친다"
    }
    return $null
}

function Get-SharedSpotRefusal($Plan) {
    <# 엑셀 칸 · 파워포인트 글 상자 하나에 입힐 조각이 둘 이상이면 그 까닭(글자), 아니면 $null — 그 둘은 처음 읽은 글로 칸을 다시 짓거나(엑셀)
       처음 글의 자리 번호로 고쳐(파워포인트), 둘째 조각이 첫 조각의 고침을 지운다(Find-Pieces 머리). 워드는 조각마다 다시 찾아 가 안 본다 #>
    if ($App -eq 'Word') { return $null }
    $placed = @($Plan | Where-Object { -not $_.Already })
    for ($i = 0; $i -lt $placed.Count; $i++) {
        for ($j = $i + 1; $j -lt $placed.Count; $j++) {
            if ([object]::ReferenceEquals($placed[$i].Spot, $placed[$j].Spot)) {
                return ($PIECES_SHARE_SPOT -f $placed[$i].Old, $placed[$j].Old, $placed[$i].Spot.Where)
            }
        }
    }
    return $null
}

function Get-InsertPlace($Document, $After) {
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
            $end.InsertFile($File)
            return '본문 끝'
        }
    }
}

# ── 이미 든 넣을 파일 — 같은 부름을 다시 받으면 넣을 파일의 내용이 앞 부름이 넣은 자리에 그대로 있다 ──────────────────
# 내용과 자리를 함께 본다 — 내용만 보면 덱에 이미 있는 빈 장 · 맺음 장을 처음 넣는 부름까지 거절한다. 자리는 앞 부름이 넣었을 곳이다:
# after 를 줬으면 그 뒤부터 파일 차례대로, 안 줬으면(끝에 넣기 · 워드) 문서 끝에 파일 차례대로 붙은 꼴. 엑셀은 숨긴 시트의 사본을 준
# 자리 앞에 세우므로 그 덩이 안에서는 차례를 안 본다. 문서를 안 건드린다

function Get-SlideMark($Slide) {
    <# 장 하나의 표 — 도형 수와 글 칸(표 칸 · 묶음 안까지)의 글. 들인 장은 받는 덱의 디자인을 입어도 이 표가 같다. 날짜 · 바닥글 · 장
       번호 자리표시자는 뺀다 — 그 글은 장이 선 자리 · 날마다 달라져, 넣은 장이 제 파일의 장과 달리 보인다 #>
    $spots = New-Object System.Collections.ArrayList
    $count = 0
    foreach ($shape in $Slide.Shapes) {
        $kind = 0
        try { if ($shape.Type -eq $MSO_PLACEHOLDER) { $kind = [int]$shape.PlaceholderFormat.Type } } catch { }
        if ($PPT_NOT_TITLE -contains $kind) { continue }
        $count++
        Add-ShapeSpots $shape '' $spots
    }
    return "$count`f" + (@($spots | ForEach-Object { Get-Text $_ }) -join "`f")
}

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

function Get-BodyText($Document) {
    <# 워드 본문의 글 — 끝의 문단 끝 · 빈칸을 걷은 것. 본문 끝에 넣은 파일은 그 앞에 문단 끝이 선다 #>
    return ([string]$Document.Content.Text).TrimEnd("`r", "`n", ' ', "`t", "`f")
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

function Get-BlockUnitNames($Block, $Units) {
    <# 받는 쪽 덩이(``Block`` — @{ Index; Name } 들)의 시트마다 그것으로 들었을 낱의 이름 — 실제 이름 → 낱 이름. 같은 이름이 먼저고, 앱이
       겹쳐 세운 「낱 이름 (N)」 이 다음이다. 어느 낱과도 안 맞는 시트는 안 든다. 셈 #>
    $map = @{}
    foreach ($b in $Block) {
        $unit = @($Units | Where-Object { $_.Name -eq $b.Name }) + @($Units | Where-Object { $b.Name -match ('^' + [regex]::Escape($_.Name) + ' \(\d+\)$') }) |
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
            if ($names.Contains($n) -or -not ($n -eq $unit.Name -or $n -match ('^' + [regex]::Escape($unit.Name) + ' \(\d+\)$'))) { return $false }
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
        $rest = $rest.Substring(0, $before).TrimEnd("`r", "`n", ' ', "`t", "`f")
    }
    $where = New-Object System.Collections.ArrayList
    foreach ($list in $UnitLists) { [void]$where.Add('본문 끝') }
    return @{ Where = $where }
}

function Open-InsertSource($Application, [string]$File) {
    <# 넣을 파일을 임시 사본으로 한 번 열어 이 판이 그 파일에서 쓰는 것을 함께 낸다 — @{ Units(Get-InsertUnits); Names(엑셀 — 통합 문서
       이름의 뜻 · Get-NameMeanings); Template(엑셀 — 들일 서식 파일 판 · Save-ShownTemplate) }. 못 열면 $null 이다(들이는 걸음이 다시 열어
       같은 까닭으로 멈춘다). 차례가 뜻이다 — 낱을 받고 서식 파일 판을 저장한 뒤에야 이름의 뜻을 묻는다(묻기가 사본의 시트 이름을 바꾼다).
       서식 파일 판의 임시 파일은 부르는 쪽이 걷는다(Close-InsertSources) #>
    $source = $null
    try { $source = Open-SourceCopy $Application $File } catch { return $null }
    try {
        $read = @{ Units = (Get-InsertUnits $source); Names = @(); Template = $null }
        if ($App -eq 'Excel') {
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

function Get-AlreadyRefusal($Plan, $Inserted) {
    <# 이미 든 것이 하나라도 있으면 까닭(글자)과 이미 든 것의 목록 @{ Why; Already(@{ op; where; … } 들) }, 없으면 $null — 이미 든 조각
       (Find-Pieces 의 Already) · 넣을 파일(Find-InsertedFiles). 반만 든 판(앞 부름이 고치다 끊겼다)도 다 거절하고 아직 안 든 것을 댄다 —
       나머지만 입히면 부른 쪽이 무엇이 들었나를 모른다 #>
    $already = @()
    $left = @()
    foreach ($step in $Plan) {
        if ($step.Already) { $already += @{ op = 'replace'; where = $step.Where; old = $step.Old; new = $step.New } }
        else { $left += "조각 「$($step.Old)」" }
    }
    foreach ($file in $Inserted.Keys) {
        if ($Inserted[$file]) { $already += @{ op = 'insert'; where = $Inserted[$file]; file = $file } }
        else { $left += Get-FileLabel 'insert' $file }
    }
    if (-not $already.Count) { return $null }
    $what = @($already | ForEach-Object {
        if ($_.op -eq 'replace') { "조각 「$($_.old)」 → 「$($_.new)」($($_.where))" } else { "$(Get-FileLabel 'insert' $_.file)($($_.where))" }
    }) -join ' · '
    $why = "이미 들었다 — $what. 앞 부름이 고친 판이라 아무것도 안 고쳤다"
    if ($left.Count) { $why += ". 아직 안 든 것: $($left -join ' · ') — 그것만 다시 부른다" }
    return @{ Why = $why; Already = $already }
}

# ── 내용 갈아 끼우기 — 앱마다 손 하나 ──────────────────────────────────────────────────────
# 손은 (앱, 문서, 파일, 걸음 판 @{ reached; window })을 받아 무엇으로 갈아 끼웠나 한 줄을 낸다. reached 는 어디까지 갔나의 글, window 는
# 창의 상태($WINDOW_*)다. 엑셀 · 파워포인트 손은 새 것을 다 들인 뒤에야 옛 것을 걷고, 들이다 멈추면 들인 것을 걷어 창의 문서를 옛 판으로
# 되돌린 뒤 다시 던진다. 워드 손은 한 걸음이라 되돌릴 걸음이 없다. 저장은 손이 안 한다 — 몸이 끝에 한 번 한다.

function Get-PivotRefusal($Document) {
    <# 엑셀을 통째로 갈아 끼우면 사라질 피벗이 있나 — 있으면 까닭(글자), 없으면 $null. 사람이 필터를 바꿔 가며 보던 것이라 말없이 잃으면
       안 된다. 문서를 안 건드린다 #>
    $pivots = @(Get-AllPivots $Document)
    if (-not $pivots.Count) { return $null }
    $where = (@($pivots | ForEach-Object { $_.Sheet }) | Select-Object -Unique) -join ' · '
    return "피벗 $($pivots.Count) 개($where)가 있어 통째로 갈아 끼우면 사라진다 — 데이터 시트만 바꾸면 sheets 로 그 시트만 " +
           '갈아 끼운다(피벗은 남아 원본을 다시 건다). 피벗을 버려도 된다고 사람이 답했으면 drop_pivots 를 참으로 다시 부른다'
}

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

function Get-InsertNameRefusal($Document, $Files, $Reads) {
    <# 엑셀 끼워 넣기 — 넣을 파일들(``Files`` — 읽은 판은 ``Reads`` · Open-InsertSources)의 통합 문서 이름이 이 문서나 앞서 넣을 파일에 다른 뜻으로 있으면
       까닭(글자), 없으면 빈 글자. 시트 범위 이름은 제 시트와 함께 와 그 시트 안에서만 풀려 안 부딪친다. 시트를 안 가리키는 이름(상수 · 바깥
       참조)은 글이 같으면 같은 뜻이다. 못 연 파일은 건너뛴다 — 들이는 걸음이 같은 까닭으로 멈춘다. 문서를 안 건드린다 #>
    $have = New-NameTable $Document
    foreach ($file in $Files) {
        if (-not $Reads[$file]) { continue }
        $clash = Find-NameClash $have $Reads[$file].Names (Get-FileLabel 'insert' $file)
        if ($clash) { return $clash }
    }
    return ''
}

function New-NameTable($Document) {
    <# 받는 쪽 이름 판 — 이 문서의 통합 문서 범위 이름 → @{ RefersTo; Own(거짓 — 이 문서의 시트는 들어오지 않는다); From } (Find-NameClash 가 받는다) #>
    $table = @{}
    foreach ($n in @(Get-NameMeanings $Document $false)) { $table[$n.Name] = @{ RefersTo = $n.RefersTo; Own = $false; From = '이 문서' } }
    return $table
}

function Get-FileLabel([string]$Op, [string]$File) {
    <# 까닭 글에서 평문 파일을 이르는 말 — 「넣을 파일 「이름」」 #>
    return "$($PUT_BACK_FILE_WORD[$Op][0]) 파일 「$([IO.Path]::GetFileName($File))」"
}

function Remove-BookNames($Document) {
    <# 통합 문서 범위의 이름을 걷는다 — 남기면 새 파일의 같은 이름이 들어올 때 옛 뜻이 이겨 옛 시트를 걷는 순간 #REF! 가 된다.
       앱이 걷기를 거절하는 숨은 이름은 둔다 #>
    foreach ($n in @($Document.Names)) {
        if ($n.Name -notmatch '!') { try { $n.Delete() } catch { } }
        Release-ComObject $n
    }
}

function Move-OldSheetsAside($Document) {
    <# 옛 시트를 걷기 전까지 비켜 서는 이름(New-AsidePrefix)으로 바꾼다 — 새 파일의 시트 이름이 그대로 서고, 새 파일의 이름이 옛 시트에
       붙지 않게 #>
    $aside = New-AsidePrefix
    $i = 0
    foreach ($s in @($Document.Sheets)) { $i++; $s.Name = "$aside$i"; Release-ComObject $s }
}

function Find-SourceRef($Document, [string]$SourceName) {
    <# 그 파일(통합 문서 이름 ``SourceName``)을 가리키는 이름 · 수식 칸 · 차트 계열의 처음 하나 — 자리(글자), 없으면 빈 글자 #>
    $mark = "[$SourceName]"
    foreach ($n in @($Document.Names)) {
        $hit, $name = ([string]$n.RefersTo).Contains($mark), $n.Name
        Release-ComObject $n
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
            Release-ComObject $s
        }
        Remove-BookNames $Document
        $whole = $true
        foreach ($n in $Names) {
            # 이름마다 따로 — 앱이 걷기를 거절해 남아 있는 숨은 이름(_xlfn. 따위)은 다시 세우기도 거절한다. 남아 있으면 되돌린 것이다
            try { Release-ComObject ($Document.Names.Add($n.Name, $n.RefersTo, $n.Visible)) }
            catch { if (-not (@($Document.Names | ForEach-Object { $_.Name }) -contains $n.Name)) { $whole = $false } }
        }
        return $whole
    } catch { return $false }
}

function Open-SourceCopy($Application, [string]$File) {
    <# 평문 파일을 겹치지 않는 이름의 임시 사본으로 읽기 전용 · 창 없이 연다 — 이름이 같은 통합 문서는 함께 못 연다. @{ Book; Copy } 를
       낸다(Book 은 이 앱($App)의 문서다) #>
    $copy = Join-Path ([IO.Path]::GetTempPath()) ($SOURCE_COPY_PREFIX + [guid]::NewGuid().ToString('N') + [IO.Path]::GetExtension($File))
    Copy-Item -LiteralPath $File -Destination $copy
    $missing = [Type]::Missing
    try {
        $book = switch ($App) {
            'Excel' { $Application.Workbooks.Open($copy, $XL_NO_LINK_UPDATE, $true) }
            'PPT'   { $Application.Presentations.Open($copy, $MSO_TRUE, $MSO_FALSE, $MSO_FALSE) }   # 읽기 전용 · 제목 있음 · 창 없이
            # 변환 묻지 않음 · 읽기 전용 · 최근 문서에 안 올림 · (암호 · 되돌리기 · 꼴 따위는 기본) · 창 없이
            'Word'  { $Application.Documents.Open($copy, $false, $true, $false, $missing, $missing, $missing, $missing, $missing, $missing, $missing, $false) }
        }
        return @{ Book = $book; Copy = $copy }
    } catch { Remove-Item -LiteralPath $copy -ErrorAction SilentlyContinue; throw }
}

function Close-SourceCopy($Source) {
    <# 연 임시 사본을 저장 없이 닫고 지운다 — 안 열렸으면($null) 할 일이 없다 #>
    if ($null -eq $Source) { return }
    try { if ($App -eq 'PPT') { $Source.Book.Close() } else { $Source.Book.Close($false) } }   # 파워포인트의 Close 는 인자가 없다
    finally { Release-ComObject $Source.Book; Remove-Item -LiteralPath $Source.Copy -ErrorAction SilentlyContinue }
}

function New-ShownTemplate($Application, [string]$File) {
    <# 그 파일을 임시 사본으로 열어 서식 파일 판(Save-ShownTemplate)을 짓고 사본을 닫는다 #>
    $source = Open-SourceCopy $Application $File
    try { return (Save-ShownTemplate $source.Book $File) } finally { Close-SourceCopy $source }
}

function Save-ShownTemplate($Book, [string]$File) {
    <# 서식 파일로 들일 판 — @{ File(들일 파일); States(새 파일의 시트마다 보임 값 · 차례대로); Temp(지은 임시 파일 · 없으면 $null) }.
       숨긴 시트가 없으면 그 파일(``File``) 그대로, 있으면 연 사본(``Book``)의 시트를 다 보이게 해 임시 파일로 저장한 것이다. ⚠ 앱은 숨긴
       시트가 든 파일을 서식 파일로 안 받는다(Sheets.Add 가 던진다) — 들인 뒤 보임 값을 되돌린다(Set-SheetStates) #>
    $states = @(foreach ($s in @($Book.Sheets)) { [int]$s.Visible })
    if (-not @($states | Where-Object { $_ -ne $XL_SHEET_VISIBLE }).Count) { return @{ File = $File; States = $states; Temp = $null } }
    foreach ($s in @($Book.Sheets)) { if ([int]$s.Visible -ne $XL_SHEET_VISIBLE) { $s.Visible = $XL_SHEET_VISIBLE } }
    $temp = Join-Path ([IO.Path]::GetTempPath()) ($SOURCE_COPY_PREFIX + [guid]::NewGuid().ToString('N') + [IO.Path]::GetExtension($File))
    $Book.SaveAs($temp, $Book.FileFormat)
    return @{ File = $temp; States = $states; Temp = $temp }
}

function Set-SheetStates($Sheets, $States) {
    <# 들인 시트(``Sheets`` — 차례대로)에 새 파일의 보임 값(``States``)을 되돌린다 — 숨긴 시트 · 아주 숨긴 시트가 그대로 선다 #>
    if ($Sheets.Count -ne $States.Count) { throw "들인 시트 $($Sheets.Count) 개가 새 파일의 시트 $($States.Count) 개와 다르다" }
    for ($i = 0; $i -lt $States.Count; $i++) {
        if ($States[$i] -ne $XL_SHEET_VISIBLE) { $Sheets[$i].Visible = $States[$i] }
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

function Remove-OldSheets($Document, [int]$Keep) {
    <# 맨 앞 ``Keep`` 개 뒤의 시트 — 비켜 선 옛 시트 — 를 걷는다 #>
    for ($i = $Document.Sheets.Count; $i -gt $Keep; $i--) { $Document.Sheets.Item($i).Delete() }
}

function Show-FirstSheet($Document, [int]$Count) {
    <# 맨 앞 ``Count`` 개 시트 가운데 처음 보이는 것을 앞에 세우고 그 이름들을 낸다 — 창이 새 내용을 보이게(못 세워도 내용은 섰다) #>
    $sheets = @(1..$Count | ForEach-Object { $Document.Sheets.Item($_) })
    $first = $sheets | Where-Object { $_.Visible -eq $XL_SHEET_VISIBLE } | Select-Object -First 1
    if ($null -ne $first) { try { [void]$first.Activate() } catch { } }
    return @($sheets | ForEach-Object { $_.Name })
}

function Set-WorkbookFrom($Application, $Document, [string]$File, $Progress) {
    <# 열린 통합 문서의 시트와 통합 문서 이름을 그 파일의 것으로 갈아 끼운다 — 옛 것을 비켜 세우고 새 것을 들인 뒤, 새 파일을 가리키는 것이
       하나도 없을 때만 옛 시트를 걷는다. 들이다 멈추면 옛 판으로 되돌린다 #>
    $old = @($Document.Sheets | ForEach-Object { $_.Name })   # 되돌릴 때의 옛 시트 이름 · 통합 문서 이름
    $names = @(Get-BookNames $Document)
    try {
        $Progress.window = $WINDOW_TOUCHED
        $Progress.reached = '옛 시트 이름을 비켜 세우는 중'
        Move-OldSheetsAside $Document
        Remove-BookNames $Document
        $count = Import-SourceSheets $Application $Document $File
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
# 손(Set-SheetsFromFile)은 새 파일을 임시 사본으로 열어 계획(시트 대상 Get-SheetTargets · 피벗 묶음 Get-PivotGroups)을 짓고,
# Set-SheetsFromPlan 이 시트마다 옛 내용을 비켜 두고 새 내용을 옮긴 뒤 피벗 원본을 다시 건다. 피벗을 새로 고친 판이 이웃 칸을 덮었거나
# 오류 칸을 새로 냈으면 옛 판으로 되돌리고 던진다. ⚠ 엑셀은 경고를 끈 채 피벗이 커지면 아래 · 옆 칸을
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
    $values = Get-CellGrid $Sheet.Range($Sheet.Cells.Item($Source.Top, $Source.Left), $Sheet.Cells.Item($Source.Top, $Source.Right)) 'Value2'
    return (@(for ($c = 1; $c -le $Source.Right - $Source.Left + 1; $c++) { [string]$values[1, $c] }) -join "`t")
}

function Get-SheetTargets($Document, $Source) {
    <# 갈아 끼울 시트들 — 이름 → @{ Name; Sheet; From(새 파일의 시트); Address(새 내용의 자리); LastRow(새 끝 행); OldLast(옛 끝 행);
       Filter(옛 자동 필터 범위 · 없으면 빈 글자); Refilter(옛 필터의 머리 줄 · 열에서 끝을 옮긴 새 범위 · 없으면 빈 글자) } 의 차례 있는
       사전, 못 할 까닭이 있으면 그 글자. 문서도 새 파일도 안 건드린다 #>
    if ($Source.Sheets.Count -ne $Source.Worksheets.Count) { return '새 파일에 차트 시트가 있다 — 데이터 시트만 든 통합 문서를 준다' }
    $targets = [ordered]@{}
    foreach ($from in @($Source.Worksheets)) {
        $name = [string]$from.Name
        $sheet = $null
        try { $sheet = $Document.Worksheets.Item($name) } catch { }
        if ($null -eq $sheet) { return "새 파일의 시트 「$name」 이 이 통합 문서에 없다 — 새 시트는 insert 로 넣는다" }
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
    return $targets
}

function Get-PivotGroups($Document, $Targets) {
    <# 갈아 끼울 시트(``Targets`` — Get-SheetTargets)를 원본으로 쓰는 피벗을 캐시마다 묶는다 — @{ Target; Source(옛 원본 범위);
       Bottom(새 끝 행); Tables; Version } 들, 못 할 까닭이 있으면 그 글자. 같은 캐시의 피벗은 새 캐시 하나를 함께 쓴다. 원본 끝이 옛 시트
       끝과 떨어져 있었으면(아래 합계 줄을 뺀 원본) 그 간격을 새 끝에서도 지킨다. 문서를 안 건드린다 #>
    $groups = @{}
    foreach ($p in @(Get-AllPivots $Document)) {
        # 원본을 모르는 피벗은 갈아 끼울 시트를 가리키는지도 모른다 — 손대기 전이라 거절로 낸다
        try { $source = Get-PivotSourceText $p.Table $p.Sheet } catch { return "$($_.Exception.Message) — 손대지 않았다" }
        $old = Get-PivotSourceSheet $source
        if ($null -eq $old) {
            if ($Targets.Contains((Get-NamedSourceSheet $Document $source))) {
                return "피벗 「$($p.Table.Name)」($($p.Sheet))의 원본이 이름 「$source」 이다 — 이 손은 범위로 건 원본만 다시 건다. " +
                       '사람이 원본을 범위로 바꾸거나 창에서 고친다'
            }
            continue
        }
        if (-not $Targets.Contains($old.Sheet)) { continue }
        $t = $Targets[$old.Sheet]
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
    return , @($groups.Values)
}

function Get-ErrorCells($Sheet) {
    <# 시트의 수식 칸 가운데 오류 값인 칸의 자리(「행,열」)들 — 없으면 빈 모음. 자료 범위(Get-SheetDataRange)의 값과 수식 글을 한 번씩 받아,
       값이 오류(앱은 오류 값을 Int32 로 준다 — 수는 Double 이다)이고 수식 글이 「=」 로 서는 칸을 고른다 — 피벗 칸 · 상수 칸은 수식이 아니라,
       새로 고친 피벗이 제 안에 낸 오류(계산 필드의 #DIV/0! 따위)는 안 센다. 끝 칸을 못 세거나 값을 못 받으면 던진다 — 「없다」로 읽으면 피벗이
       새로 낸 오류를 되돌리는 가드가 눈을 감는다. 자료 범위는 끝 칸이 차 있어 빈 값은 앱이 안 준 것이다(Get-CellGrid -Required) #>
    $range = Get-SheetDataRange $Sheet
    if ($null -eq $range) { return @() }
    $values = Get-CellGrid $range 'Value2' -Required
    $formulas = Get-CellGrid $range 'Formula' -Required
    return @(for ($r = 1; $r -le $values.GetLength(0); $r++) {
        for ($c = 1; $c -le $values.GetLength(1); $c++) {
            if ($values[$r, $c] -is [int] -and ([string]$formulas[$r, $c]).StartsWith('=')) { "$r,$c" }
        }
    })
}

function Get-Neighbours($Sheet) {
    <# 피벗이 놓인 시트의 피벗 밖 칸을 떠 둔다 — @{ Sheet; Cells(「행,열」 → 수식 글); Formats(「행,열」 → 표시 형식); Top; Left; Bottom;
       Right(그 칸들의 테두리); Errors(오류 칸 자리들) }. 피벗 칸은 새로 고치면 바뀌는 것이 맞아 안 뜬다. 표시 형식은 되돌릴 때 글자
       칸이 수로 서지 않게 수식 글보다 먼저 세운다 #>
    $boxes = @(foreach ($pt in @($Sheet.PivotTables())) {
        $r = $pt.TableRange2
        @{ T = $r.Row; L = $r.Column; B = $r.Row + $r.Rows.Count - 1; R = $r.Column + $r.Columns.Count - 1 }
    })
    $range = Get-SheetDataRange $Sheet   # 끝 칸을 못 세면 던진다 — 떠 두지 못한 둘레는 되돌리기 가드가 못 본다(Get-PivotShots 가 거절로 낸다)
    $formulas = if ($null -eq $range) { $null } else { Get-CellGrid $range 'Formula' }
    $rows, $cols = $(if ($null -eq $formulas) { 0, 0 } else { $formulas.GetLength(0), $formulas.GetLength(1) })
    $cells = @{}
    $formats = @{}
    $edge = @{ Top = [int]::MaxValue; Left = [int]::MaxValue; Bottom = 0; Right = 0 }
    for ($row = 1; $row -le $rows; $row++) {
        for ($col = 1; $col -le $cols; $col++) {
            $value = $formulas[$row, $col]
            if ($null -eq $value -or [string]$value -eq '') { continue }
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
    $grid = Get-CellGrid $sheet.Range($sheet.Cells.Item($Shot.Top, $Shot.Left), $sheet.Cells.Item($Shot.Bottom, $Shot.Right)) 'Formula'
    return { param($row, $col) [string]$grid[($row - $Shot.Top + 1), ($col - $Shot.Left + 1)] }.GetNewClosure()
}

function Get-ChangedCells($Shot) {
    <# 떠 둔 칸 가운데 지금 수식이 떠 둔 것과 다른 칸들 — 칸마다 @{ Key; Row; Col } #>
    if (-not $Shot.Cells.Count) { return }
    $now = Get-FormulaGrid $Shot
    foreach ($key in $Shot.Cells.Keys) {
        $row, $col = [int[]]($key -split ',')
        if ((& $now $row $col) -ne $Shot.Cells[$key]) { @{ Key = $key; Row = $row; Col = $col } }
    }
}

function Find-Collision($Shots) {
    <# 피벗을 새로 고친 뒤 — 떠 둔 칸이 바뀌었거나 오류 칸이 새로 났으면 그 자리와 까닭(글자), 아니면 빈 글자 #>
    foreach ($shot in $Shots) {
        $sheet = $shot.Sheet
        $changed = @(Get-ChangedCells $shot)
        if ($changed.Count) { return "$($sheet.Name)!$($sheet.Cells.Item($changed[0].Row, $changed[0].Col).Address($false, $false)) 를 피벗이 덮었다" }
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
        foreach ($changed in @(Get-ChangedCells $shot)) {
            $cell = $shot.Sheet.Cells.Item($changed.Row, $changed.Col)
            $cell.NumberFormat = $shot.Formats[$changed.Key]
            $cell.Formula = $shot.Cells[$changed.Key]
        }
    }
}

function Save-SheetAside($Document, $Sheet, [string]$Name) {
    <# 시트의 옛 내용을 숨긴 사본 시트로 비켜 두고 그 사본을 낸다 — 사본은 시트 곁에 선다. 다른 시트의 수식 · 피벗은 사본이 아니라
       그 시트를 계속 가리킨다 #>
    $aside = (Get-AddedSheets $Document { $Sheet.Copy([System.Reflection.Missing]::Value, $Sheet) }) | Select-Object -First 1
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
       피벗은 새 캐시 하나를 함께 쓴다. 거는 순간 피벗이 새로 고쳐진다. ⚠ 앱은 다른 피벗이 이미 받은 캐시로 ChangePivotCache 하는 것을
       거절해, 둘째부터는 캐시 번호를 옮겨 붙인다 — 아무도 안 쓰게 된 옛 캐시는 앱이 걷고 번호를 다시 매기니 번호는 그때마다 첫 피벗에서 읽는다 #>
    foreach ($g in $Groups) {
        $old = $g.Source
        $first = $g.Tables[0]
        if ($old.Whole) { [void]$first.PivotCache().Refresh(); continue }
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

function Get-PivotShots($Groups) {
    <# 피벗 묶음(``Groups``)의 피벗이 놓인 시트마다 둘레를 떠 둔다(Get-Neighbours) — 떠 둔 판들, 못 뜨면 그 까닭(글자 — 손대기 전이라 거절로
       낸다. 둘레를 모르면 피벗을 새로 고친 판을 가리지 못한다). 문서를 안 건드린다 #>
    $hosts = @{}
    foreach ($g in $Groups) { foreach ($pt in $g.Tables) { $hosts[[string]$pt.Parent.Name] = $pt.Parent } }
    try { return , @(foreach ($h in $hosts.Values) { Get-Neighbours $h }) }
    catch { return "피벗 둘레를 못 떠 뒀다 — $($_.Exception.Message) · 손대지 않았다" }
}

function Set-SheetsFromPlan($Document, $Targets, $Groups, $Shots, $Progress) {
    <# 계획(시트 대상 ``Targets`` · 피벗 묶음 ``Groups`` · 떠 둔 피벗 둘레 ``Shots``)의 시트마다 내용을 갈아 끼우고 피벗 원본을 다시 걸어 새로
       고친다. 피벗이 이웃 칸을 덮었거나 오류 칸을 새로 냈으면 옛 판으로 되돌리고 던진다. 무엇을 바꿨나 한 줄을 낸다 #>
    $aside = New-AsidePrefix
    $done = New-Object System.Collections.ArrayList
    $pivots = @($Groups | ForEach-Object { $_.Tables }).Count
    $source = [string]@($Targets.Values)[0].From.Parent.FullName   # 옮긴 수식이 이 파일을 가리키면 바깥 연결이 선다
    try {
        foreach ($t in $Targets.Values) {
            $Progress.window = $WINDOW_TOUCHED
            $Progress.reached = "시트 「$($t.Name)」 의 옛 내용을 비켜 두는 중"
            $t.Aside = Save-SheetAside $Document $t.Sheet "$aside$($done.Count + 1)"
            [void]$done.Add($t)
            $Progress.reached = "시트 「$($t.Name)」 에 새 내용을 옮기는 중"
            Copy-SheetContent $t.Sheet $t.From $t.Address $t.Refilter
        }
        if (@($Document.LinkSources($XL_LINK_EXCEL)) -contains $source) {
            throw ('새 파일의 수식이 그 파일의 다른 시트를 가리켜 사라질 임시 파일로의 바깥 연결이 섰다 — 데이터 시트는 값으로 짓거나 ' +
                   '같은 시트 안만 가리키게 짓는다')
        }
        $Progress.reached = "시트 $($done.Count) 개를 갈아 끼우고 피벗 $pivots 개의 원본을 다시 거는 중"
        Set-PivotSources $Document $Groups $false
        $hit = Find-Collision $Shots
        if ($hit) { throw "$hit — 사람이 피벗 둘레를 비우거나 창에서 고친다" }
    } catch {
        if ($Progress.window -eq $WINDOW_TOUCHED -and (Undo-SheetsFrom $Document $done $Groups $Shots $source)) {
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
}

function Set-SheetsFromFile($Application, $Document, [string]$File, $Progress) {
    <# 새 통합 문서(``File``)의 시트마다 이름이 같은 시트의 내용을 갈아 끼운다 — 새 파일을 임시 사본으로 열어(Open-SourceCopy) 시트
       대상 · 피벗 묶음을 짓고 피벗 둘레를 떠 둔 뒤(Get-PivotShots), 못 할 까닭이 없으면 갈아 끼운 뒤 사본을 닫는다. @{ Why(못 할 까닭 — 문서를 안 건드렸다); Where(무엇을
       바꿨나 한 줄) } 가운데 하나를 낸다. 갈아 끼우다 멈추면 던진다(Set-SheetsFromPlan) #>
    $source = $null
    # 새 파일을 못 여는 것은 문서를 건드리기 전이라 거절이다 — 던지면 몸이 「고치다 멈췄다」로 올려 부르는 쪽이 창의 판을 의심한다
    try { $source = Open-SourceCopy $Application $File } catch { return @{ Why = ('그 파일을 오피스가 못 열었다: ' + $_.Exception.Message) } }
    try {
        $targets = Get-SheetTargets $Document $source.Book
        if ($targets -is [string]) { return @{ Why = $targets } }
        $groups = Get-PivotGroups $Document $targets
        if ($groups -is [string]) { return @{ Why = $groups } }
        # 시트가 그대로 서니 새 파일의 이름은 같은 이름의 시트를 가리킨다 — 글이 같으면 뜻도 같다(Own 거짓)
        $clash = Find-NameClash (New-NameTable $Document) @(Get-NameMeanings $source.Book $false) (Get-FileLabel 'sheets' $File)
        if ($clash) { return @{ Why = $clash } }
        $shots = Get-PivotShots $groups
        if ($shots -is [string]) { return @{ Why = $shots } }
        return @{ Where = (Set-SheetsFromPlan $Document $targets $groups $shots $Progress) }
    } finally {
        Close-SourceCopy $source
    }
}

# ── 행 더하기 — 본보기 행을 본떠 같은 시트에 행을 넣고 값을 쓴다 ─────────────────────────────────────────────
# 손(Add-LikeRows)은 시트와 자리를 가리고(Get-RowsPlan) 이미 들었나를 본 뒤(Test-RowsIn), 행을 넣어 본보기 행을 입히고(Copy-LikeRow) 새 행을
# 셈하는 자리를 잰다(Get-RowsCounters). 셈하지 말라(out)는데 셈하는 자리가 있으면 넣은 행을 걷고 거절한다. 꾸밈 · 병합 · 입력 규칙 ·
# 수식의 자리 옮김은 앱이 행을 넣고 본뜨는 동작에 그대로 맡긴다 — 평문 파일로 다시 지으면 그것들을 잃는다.

function Get-RowsPlan($Document, $Rows) {
    <# 행 더하기의 자리 — @{ Sheet; At(넣을 첫 행); N(넣을 행 수); Like(본보기 행); LastCol(자료 끝 열); Columns(열 글자 → 열 번호) }, 못 할
       까닭이 있으면 그 글자. 시트(있나 · 보호 · 필터로 숨은 행) · 본보기 행(자료 안 · 비었나 · 여러 행 병합) · 넣을 자리(자료 안 · 병합을
       가로지르나) · 값의 열(앱이 아는 열인가 · 병합의 첫 열인가)을 본다. 문서를 안 건드린다 #>
    $sheet = $null
    try { $sheet = $Document.Worksheets.Item($Rows.Sheet) } catch { }
    if ($null -eq $sheet) { return "시트 「$($Rows.Sheet)」 가 없다 — 있는 시트: $(@($Document.Worksheets | ForEach-Object { [string]$_.Name }) -join ' · ')" }
    $name = [string]$sheet.Name
    if ($sheet.ProtectContents) { return "시트 「$name」 가 보호돼 행을 넣을 수 없다 — 사람이 보호를 풀거나 창에서 고친다" }
    if ($sheet.FilterMode) { return "시트 「$name」 의 자동 필터가 행을 숨겼다 — 숨은 행 사이에서는 넣을 자리가 어긋난다. 사람이 필터를 다 풀어 보인 뒤 다시 부른다" }
    $last = Get-SheetLastCell $sheet
    if (-not $last.Row) { return "시트 「$name」 가 비었다 — 본뜰 행이 없다" }
    $like, $after = [int]$Rows.Like, [int]$Rows.After
    if ($like -gt $last.Row) { return "본보기 행 $like 이 시트 「$name」 의 자료 끝($($last.Row) 행) 밖이다" }
    if ($after -gt $last.Row) { return "after $after 이 시트 「$name」 의 자료 끝($($last.Row) 행) 밖이다 — 끝에 붙이려면 $($last.Row) 를 준다" }
    $likeRange = $sheet.Range($sheet.Cells.Item($like, 1), $sheet.Cells.Item($like, $last.Col))
    if (-not $sheet.Application.WorksheetFunction.CountA($likeRange)) { return "본보기 행 $like 이 비었다 — 값이나 수식이 든 입력 행을 준다" }
    $at = $after + 1
    for ($c = 1; $c -le $last.Col; $c++) {
        $cell = $sheet.Cells.Item($like, $c)
        if ($cell.MergeCells -and $cell.MergeArea.Rows.Count -gt 1) {
            return "본보기 행 $like 이 여러 행 병합($($cell.MergeArea.Address($false, $false)))에 든다 — 한 행짜리 입력 행을 본보기로 준다"
        }
        $below = $sheet.Cells.Item($at, $c)
        if ($below.MergeCells -and $below.MergeArea.Row -lt $at) {
            return "$after 행과 $at 행이 병합($($below.MergeArea.Address($false, $false)))으로 이어져 그 사이에 넣으면 병합이 늘어난다 — 병합 밖의 자리를 준다"
        }
    }
    $columns = [ordered]@{}
    foreach ($col in @($Rows.Lines | ForEach-Object { $_.Keys }) | Select-Object -Unique) {
        $n = 0
        try { $n = [int]$sheet.Range("${col}1").Column } catch { }
        if (-not $n) { return "열 「$col」 이 엑셀에 없다" }
        $cell = $sheet.Cells.Item($like, $n)
        if ($cell.MergeCells -and [int]$cell.MergeArea.Column -ne $n) {
            return "$col 열은 본보기 행의 병합($($cell.MergeArea.Address($false, $false))) 안이다 — 병합의 첫 열에 값을 준다"
        }
        $columns[$col] = $n
    }
    return @{ Sheet = $sheet; At = $at; N = $Rows.Lines.Count; Like = $like; LastCol = $last.Col; Columns = $columns }
}

function Test-CellHolds($Cell, $Value) {
    <# 칸이 그 값(rows 의 값 — 글 · 수 · 참거짓 · null · ``=`` 수식)을 들었나 — 이미 들었나를 가린다 #>
    if ($null -eq $Value -or ($Value -is [string] -and $Value -eq '')) { return $null -eq $Cell.Value2 }
    # 앱은 수식 글을 고쳐 둔다(함수 이름을 대문자로) — 대소문자를 안 가린다
    if ($Value -is [string] -and $Value.StartsWith('=')) { return ([string]$Cell.Formula) -eq $Value }
    $now = $Cell.Value2
    if ($Value -is [string]) { return $now -is [string] -and $now -ceq $Value }
    if ($Value -is [bool]) { return $now -is [bool] -and $now -eq $Value }
    return $now -is [double] -and $now -eq [double]$Value
}

function Set-CellTo($Cell, $Value) {
    <# 칸에 rows 의 값을 쓴다 — null · 빈 글은 비우고, ``=`` 로 시작하면 수식, 글은 글로(앞에 「'」 를 붙여 앱이 수 · 날짜로 바꾸지 않게),
       수 · 참거짓은 그대로. 칸은 병합의 첫 칸이거나 병합 밖이다(Get-RowsPlan 이 가렸다) #>
    if ($null -eq $Value -or ($Value -is [string] -and $Value -eq '')) { Clear-CellContent $Cell; return }
    if ($Value -is [string] -and $Value.StartsWith('=')) { $Cell.Formula = $Value; return }
    if ($Value -is [string]) { $Cell.Value2 = "'" + $Value; return }
    if ($Value -is [bool]) { $Cell.Value2 = $Value; return }
    $Cell.Value2 = [double]$Value
}

function Clear-CellContent($Cell) {
    <# 칸의 값만 비운다(서식은 남는다). ⚠ 병합의 첫 칸 하나만 비우면 앱이 던진다 — 병합이면 병합 전체를 비운다 #>
    if ($Cell.MergeCells) { [void]$Cell.MergeArea.ClearContents() } else { [void]$Cell.ClearContents() }
}

function Test-RowsIn($Plan, $Rows) {
    <# 넣을 자리(``Plan.At`` 부터)의 행들이 values 를 다 들었나 — 앞 부름(시간 초과로 끊긴 판 따위)이 이미 넣은 자리다. 문서를 안 건드린다 #>
    $sheet = $Plan.Sheet
    for ($i = 0; $i -lt $Plan.N; $i++) {
        $cells = $Rows.Lines[$i]
        foreach ($col in $cells.Keys) {
            if (-not (Test-CellHolds $sheet.Cells.Item($Plan.At + $i, $Plan.Columns[$col]) $cells[$col])) { return $false }
        }
    }
    return $true
}

function Get-InputCells($Sheet, [int]$Row, [int]$LastCol) {
    <# 한 행의 값을 받는 칸들 — 1 열부터 ``LastCol`` 까지, 수식 칸과 병합의 첫 칸이 아닌 칸은 뺀다 #>
    for ($c = 1; $c -le $LastCol; $c++) {
        $cell = $Sheet.Cells.Item($Row, $c)
        if ($cell.HasFormula) { continue }
        if ($cell.MergeCells -and [int]$cell.MergeArea.Column -ne $c) { continue }
        $cell
    }
}

function Copy-LikeRow($Sheet, [int]$Like, [int]$Row, [int]$LastCol) {
    <# ``Like`` 행을 ``Row`` 행에 통째로 본뜨고(서식 · 높이 · 병합 · 입력 규칙 · 수식 — 수식은 새 자리를 가리키게 옮는다) 글 칸을 비운다 #>
    [void]$Sheet.Rows.Item($Like).Copy($Sheet.Rows.Item($Row))
    foreach ($cell in @(Get-InputCells $Sheet $Row $LastCol)) { if ($null -ne $cell.Value2) { Clear-CellContent $cell } }
}

function Get-FormulaValues($Document, [string]$Skip, [int]$Top, [int]$Bottom) {
    <# 통합 문서의 수식 칸마다 값 — 「시트 이름」 탭 「행」 탭 「열」 → 값의 글. 시트 ``Skip`` 의 ``Top`` ~ ``Bottom`` 행(넣은 행 — 제 수식은
       셈하는 자리가 아니다)은 뺀다. 읽기 전에 시트마다 두 번 셈한다 — 셈을 손으로 돌리는 문서에서도 다른 시트를 거친 값까지 지금 값이다 #>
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
        } elseif ($ws.ProtectContents) {
            # ⚠ 보호된 시트에서는 SpecialCells 가 수식 칸이 있어도 던진다 — 쓰인 범위의 수식 글 · 값을 통째로 읽어 수식 칸만 고른다
            $used = $ws.UsedRange
            Add-GridValues $values $name (Get-CellGrid $used 'Value2') (Get-CellGrid $used 'Formula') ([int]$used.Row) ([int]$used.Column) $Skip $Top $Bottom
        }   # 보호 안 된 시트가 던지면 수식 칸이 없다
    }
    return $values
}

function Add-GridValues($Values, [string]$Name, $Grid, $Formulas, [int]$AreaTop, [int]$AreaLeft, [string]$Skip, [int]$Top, [int]$Bottom) {
    <# 격자(``Grid`` — Get-CellGrid 의 값)의 칸 값을 ``Values`` 에 더한다 — 열쇠는 Get-FormulaValues 의 꼴. ``Formulas``(같은 범위의 수식 글
       격자)를 주면 수식 칸만, 안 주면 다 더한다. 시트 ``Skip`` 의 ``Top`` ~ ``Bottom`` 행은 뺀다 #>
    for ($r = 1; $r -le $Grid.GetLength(0); $r++) {
        $row = $AreaTop + $r - 1
        if ($Name -eq $Skip -and $row -ge $Top -and $row -le $Bottom) { continue }
        for ($c = 1; $c -le $Grid.GetLength(1); $c++) {
            if ($null -ne $Formulas -and -not ([string]$Formulas[$r, $c]).StartsWith('=')) { continue }
            $Values["$Name`t$row`t$($AreaLeft + $c - 1)"] = [string]$Grid[$r, $c]
        }
    }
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

function Get-RowsPivots($Document, [string]$Sheet, [int]$Top, [int]$Bottom) {
    <# 원본이 넣은 행(시트 ``Sheet`` 의 ``Top`` ~ ``Bottom``)을 품는 피벗들 — 「피벗 「이름」(놓인 시트)」 글들. 피벗은 새로 고칠 때에야 값이 바뀌어
       수식 값 견주기에 안 걸린다 — 원본 범위로 가린다. 원본을 모르는 피벗은 던진다(Get-PivotSourceText) #>
    foreach ($p in @(Get-AllPivots $Document)) {
        $text = Get-PivotSourceText $p.Table $p.Sheet
        if (-not $text) { continue }
        $rows = Get-SourceRows $Document $text
        if ($null -eq $rows -or $rows.Sheet -ne $Sheet) { continue }
        if ($rows.Top -le $Bottom -and ($rows.Bottom -eq 0 -or $rows.Bottom -ge $Top)) { "피벗 「$($p.Table.Name)」($($p.Sheet))" }
    }
}

function Get-RowsCounters($Document, $Plan, $Lines) {
    <# 넣은 행(``Plan`` — Get-RowsPlan, 행은 이미 들었다)을 셈하는 자리 — 수식 칸 주소(「시트!A1」)와 피벗 글들. 값이 바뀐 수식 칸을 두 번
       센다 — 넣은 행의 값 받는 칸에 시험 값을 넣었을 때(범위에 드나 — SUM · COUNT 류)와 진짜 값(``Lines`` — rows 의 values)을 쓴 뒤(조건 · 최댓값 류 — SUMIF ·
       MAX). 다른 시트 · 이름 · 열 통째 참조가 다 걸린다. 시험 전에 두 번 떠 서로 다른 칸(NOW · RAND 같은 휘발 함수)은 뺀다. 끝나면 넣은 행에
       진짜 값이 들어 있다 #>
    $sheet, $first = $Plan.Sheet, $Plan.At
    $last = $first + $Plan.N - 1
    $name = [string]$sheet.Name
    $before = Get-FormulaValues $Document $name $first $last
    $base = Get-FormulaValues $Document $name $first $last
    $probes = @(for ($r = $first; $r -le $last; $r++) { Get-InputCells $sheet $r $Plan.LastCol })
    foreach ($cell in $probes) { $cell.Value2 = [double]$ROWS_PROBE }
    try { $probed = Get-FormulaValues $Document $name $first $last }
    finally { foreach ($cell in $probes) { Clear-CellContent $cell } }
    Write-RowValues $Plan $Lines
    $written = Get-FormulaValues $Document $name $first $last
    $cells = @(foreach ($key in $base.Keys) {
        if ($before[$key] -cne $base[$key] -or ($probed[$key] -ceq $base[$key] -and $written[$key] -ceq $base[$key])) { continue }
        $ws, $r, $c = $key -split "`t"
        @{ Sheet = $ws; Row = [int]$r; Col = [int]$c }
    })
    $words = @($cells | Sort-Object { $_.Sheet }, { $_.Row }, { $_.Col } | ForEach-Object {
        $at = [string]$Document.Worksheets.Item($_.Sheet).Cells.Item($_.Row, $_.Col).Address($false, $false)
        "$($_.Sheet)!$at"
    })
    return @($words) + @(Get-RowsPivots $Document $name $first $last)
}

function Write-RowValues($Plan, $Lines) {
    <# 넣은 행마다 values(``Lines``)의 열에 값을 쓴다(Set-CellTo) #>
    for ($i = 0; $i -lt $Plan.N; $i++) {
        $cells = $Lines[$i]
        foreach ($col in $cells.Keys) { Set-CellTo $Plan.Sheet.Cells.Item($Plan.At + $i, $Plan.Columns[$col]) $cells[$col] }
    }
}

function Remove-AddedRows($Plan) {
    <# 넣은 행(``Plan.At`` 부터 ``Plan.N`` 행)을 걷는다 — 걷었으면 참. 행을 넣기 전의 시트로 돌아간다(옮았던 수식 · 범위도 제자리로 온다) #>
    $sheet = $Plan.Sheet
    try {
        [void]$sheet.Range($sheet.Rows.Item($Plan.At), $sheet.Rows.Item($Plan.At + $Plan.N - 1)).EntireRow.Delete()
        return $true
    } catch { return $false }
}

function Get-CountersWord($Counters) {
    <# 셈하는 자리들을 말 한 토막으로 — 많으면 앞 $ROWS_SHOWN_MAX 개와 수 #>
    if (-not $Counters.Count) { return '셈하는 자리 없음' }
    $shown = @($Counters | Select-Object -First $ROWS_SHOWN_MAX) -join ' · '
    $more = if ($Counters.Count -gt $ROWS_SHOWN_MAX) { " 외 $($Counters.Count - $ROWS_SHOWN_MAX) 곳" } else { '' }
    return "셈하는 자리 $shown$more"
}

function Add-LikeRows($Document, $Rows) {
    <# 행 더하기(``Rows`` — Read-RowsSpec) — @{ Where; Counted(셈하는 자리 글들) } 를 내고, 못 할 까닭이 있으면 @{ Why } (이미 들었으면
       Already 도). 까닭을 다 가린 뒤에야 행을 넣고, 셈하지 말라는데 셈하는 자리가 있으면 넣은 행을 걷고 Why 를 낸다. 고치다 멈추면 넣은
       행을 걷어 보고, 걷었나를 말에 실어 던진다. 저장은 안 한다 #>
    $plan = Get-RowsPlan $Document $Rows
    if ($plan -is [string]) { return @{ Why = $plan } }
    $name = [string]$plan.Sheet.Name
    $where = "시트 「$name」 $($plan.At) 행부터 $($plan.N) 행(본보기 $($plan.Like) 행)"
    if (Test-RowsIn $plan $Rows) {
        return @{ Why = "이미 들었다 — $where 자리에 같은 값의 행이 있다. 아무것도 안 고쳤다(같은 행을 한 벌 더 넣으려면 그 행 뒤를 after 로 준다)"
                  Already = @{ op = 'rows'; where = $where } }
    }
    $clean = Test-Clean $Document
    $sheet = $plan.Sheet
    try { [void]$sheet.Range($sheet.Rows.Item($plan.At), $sheet.Rows.Item($plan.At + $plan.N - 1)).EntireRow.Insert($XL_SHIFT_DOWN, $XL_FORMAT_FROM_LEFT_OR_ABOVE) }
    catch { return @{ Why = "엑셀이 시트 「$name」 $($plan.At) 행에 행을 못 넣었다(표 · 피벗 · 배열 수식이 그 자리를 가로지르면 앱이 막는다): $($_.Exception.Message)" } }
    try {
        $like = if ($plan.Like -ge $plan.At) { $plan.Like + $plan.N } else { $plan.Like }
        for ($i = 0; $i -lt $plan.N; $i++) { Copy-LikeRow $sheet $like ($plan.At + $i) $plan.LastCol }
        $counters = @(Get-RowsCounters $Document $plan $Rows.Lines)
    } catch {
        $cause = $_.Exception.Message
        if (Remove-AddedRows $plan) { throw "$cause — 넣은 행을 걷어 옛 판으로 되돌렸다" }
        throw "$cause — 넣은 행을 못 걷었다. 창의 시트에 반쯤 쓴 행이 든 채다"
    }
    if ($Rows.Counting -eq $ROWS_COUNT_OUT -and $counters.Count) {
        if (-not (Remove-AddedRows $plan)) { throw "새 행을 셈하는 자리가 있다($(Get-CountersWord $counters)) — 넣은 행을 못 걷었다. 창의 시트에 행이 든 채다" }
        if ($clean) { $Document.Saved = $true }   # 걷은 판은 넣기 전과 같다 — 사람에게 저장할 고침이 있다고 묻지 않게
        return @{ Why = "새 행을 셈하는 자리가 있어 넣은 행을 걷었다 — $(Get-CountersWord $counters). 예시 행이 실적 · 목표로 셈해진다. " +
                        '합계 범위 밖(범위 끝 행의 바로 밑 · 합계 줄 아래)을 after 로 주거나, 셈해도 되면 count 를 in 으로 다시 부른다. 아무것도 안 고쳤다' }
    }
    return @{ Where = "$where — $(Get-CountersWord $counters)"; Counted = $counters }
}

# ── ops — 읽기 · 문서 없이 가리기 ──────────────────────────────────────────────────────────────

function Read-PutBackOps([string]$File) {
    <# ops JSON 파일 → @{ Replace(@{old; new} 들); Insert(전체 경로들); After; Rebuild; DropPivots; Sheets; Rows(Read-RowsSpec) } — 빈 칸은
       빈 모음 · 빈 글자 · $null. 평문 파일 경로는 부르는 자리 기준의 전체 경로로 푼다(오피스는 제 작업 폴더 기준으로 읽는다) #>
    $spec = Get-Content -Raw -Encoding UTF8 -LiteralPath $File | ConvertFrom-Json
    $full = { param($p) if ($p) { [IO.Path]::GetFullPath([string]$p) } else { '' } }
    return @{ Replace = @($spec.replace | Where-Object { $null -ne $_ }); Insert = @($spec.insert | Where-Object { $_ } | ForEach-Object { & $full $_ })
              After = $spec.after; Rebuild = (& $full $spec.rebuild); DropPivots = [bool]$spec.drop_pivots; Sheets = (& $full $spec.sheets)
              Rows = (Read-RowsSpec $spec.rows) }
}

function Read-RowsSpec($Rows) {
    <# ops 의 rows 칸 → @{ Sheet; Like; After; Lines(행마다 열 글자(대문자) → 값의 차례 있는 사전 — 사전이 아닌 행은 $false); Counting } —
       칸이 없으면 $null. 꼴은 Get-RowsRefusal 이 가린다 #>
    if ($null -eq $Rows) { return $null }
    $values = @(foreach ($row in @($Rows.values)) {
        if ($row -isnot [System.Management.Automation.PSCustomObject]) { $false; continue }
        $cells = [ordered]@{}
        foreach ($p in $row.PSObject.Properties) { $cells[$p.Name.ToUpperInvariant()] = $p.Value }
        $cells
    })
    $count = if ($null -eq $Rows.count) { $ROWS_COUNT_OUT } else { [string]$Rows.count }
    return @{ Sheet = [string]$Rows.sheet; Like = $Rows.like; After = $Rows.after; Lines = $values; Counting = $count }
}

function Get-RowsRefusal($Rows) {
    <# 행 더하기(``Rows`` — Read-RowsSpec)를 문서 없이 가린 못 할 까닭(글자) — 없으면 $null. 시트 이름 · 행 번호 · 값의 꼴 · count 를 본다 #>
    if (-not $Rows.Sheet) { return 'rows 의 sheet(넣을 시트 이름)가 비었다' }
    foreach ($key in 'Like', 'After') {
        $n = $Rows[$key]
        if (-not ($n -is [int] -or $n -is [long]) -or $n -lt 1) { return "rows 의 $($key.ToLowerInvariant()) 는 1 부터의 행 번호다" }
    }
    if (-not $Rows.Lines.Count) { return 'rows 의 values 에 넣을 행을 하나는 준다' }
    foreach ($cells in $Rows.Lines) {
        if ($cells -isnot [System.Collections.IDictionary]) { return 'rows 의 values 는 행마다 {열 글자: 값} 이다' }
        $given = @($cells.Values | Where-Object { $null -ne $_ -and [string]$_ -ne '' })
        if (-not $given.Count) { return 'rows 의 values 에 값이 하나도 없는 행이 있다 — 행마다 값을 하나는 준다' }
        foreach ($col in $cells.Keys) {
            if ($col -cnotmatch $ROWS_COLUMN) { return "rows 의 values 열쇠 「$col」 는 열 글자(A · B · AA)가 아니다" }
            $v = $cells[$col]
            if ($null -ne $v -and -not ($v -is [string] -or $v -is [bool] -or $v -is [int] -or $v -is [long] -or $v -is [double] -or $v -is [decimal])) {
                return "rows 의 values 의 $col 열 값은 글 · 수 · 참거짓 · null 이다"
            }
        }
    }
    if ($ROWS_COUNT_IN, $ROWS_COUNT_OUT -notcontains $Rows.Counting) { return "rows 의 count 는 $ROWS_COUNT_OUT(셈하지 않는다 — 기본) · $ROWS_COUNT_IN 이다" }
    return $null
}

function Get-OpsRefusal($Ops, [string]$Kind) {
    <# 문서 없이 가릴 못 할 까닭(글자) — 없으면 $null. 그 앱(``Kind``)이 받는 바꿀 것인가 · 홀로 오는 갈아 끼우기 · drop_pivots 의 짝 ·
       조각(비었나 · 줄바꿈 · 같은 글 · 워드 찾기 글자 수 · 조각끼리 겹침) · 평문 파일(있나 · 비었나 · 그 앱의 꼴인가) · after 의 짝과
       자리를 본다. 문서 안에서 조각이 몇 번 나오나 · after 가 장 · 시트 수 안인가는 문서를 열어야 알아 입히기가 가린다. 아무것도 안
       건드린다 #>
    # ops 의 열쇠는 바꿀 것의 이름 그대로다(해시 열쇠는 대소문자를 안 가린다) — 바꿀 것마다 받은 것 · 평문 파일을 그 이름으로 꺼낸다
    $files = [ordered]@{}
    foreach ($op in $PUT_BACK_FILE_WORD.Keys) { $files[$op] = @(@($Ops[$op]) | Where-Object { $_ }) }
    foreach ($op in $PUT_BACK_OP_APPS.Keys) {
        if (@(@($Ops[$op]) | Where-Object { $_ }).Count -and $PUT_BACK_OP_APPS[$op] -notcontains $Kind) {
            return "이 문서($Kind)에는 바꿀 것 $op 를 못 한다 — $($PUT_BACK_OP_APPS[$op] -join ' · ') 만 받는다"
        }
    }
    # 조각은 옛 문서를 가리키는 말이고 끼워 넣기는 옛 문서에 덧붙인다 — 문서나 시트 내용 전체를 갈아 끼우는 판에는 설 자리가 없다
    $swap = if ($Ops.Rebuild) { 'rebuild' } elseif ($Ops.Sheets) { 'sheets' } else { '' }
    if ($swap -and ($Ops.Replace.Count -or $Ops.Insert.Count -or $null -ne $Ops.After -or ($Ops.Rebuild -and $Ops.Sheets))) {
        return "$swap 은 홀로 준다 — 그 파일이 갈아 끼울 내용 전체다. 고칠 것은 그 파일을 지을 때 다 넣는다"
    }
    if ($Ops.DropPivots -and -not $Ops.Rebuild) { return 'drop_pivots 는 rebuild 와 함께만 준다 — 통째로 갈아 끼우며 피벗을 버려도 된다는 답이다' }
    if ($null -ne $Ops.Rows) {
        # 행 더하기는 셈하는 자리를 넣은 행만 두고 잰다 — 다른 고침이 함께 들면 그 고침의 값 바뀜이 새 행의 셈으로 읽힌다
        if ($Ops.Replace.Count -or $Ops.Insert.Count -or $null -ne $Ops.After -or $Ops.Rebuild -or $Ops.Sheets) {
            return 'rows 는 홀로 준다 — 다른 고침은 따로 부른다'
        }
        $why = Get-RowsRefusal $Ops.Rows
        if ($why) { return $why }
    }
    $olds = @($Ops.Replace | ForEach-Object { ([string]$_.old).Trim() })
    $news = @($Ops.Replace | ForEach-Object { [string]$_.new })
    for ($i = 0; $i -lt $olds.Count; $i++) {
        if (-not $olds[$i]) { return '바꿀 조각이 비었다' }
        if ($olds[$i] -match $PIECE_LINE_BREAK) { return "「$($olds[$i])」 에 줄바꿈이 들었다 — 한 문단 · 한 칸 안의 조각을 준다(문단마다 따로 준다)" }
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
    $family = @($PUT_BACK_APP.Keys | Where-Object { $PUT_BACK_APP[$_] -eq $Kind } | Sort-Object)
    foreach ($op in $files.Keys) {
        $what, $does = $PUT_BACK_FILE_WORD[$op]
        foreach ($file in $files[$op]) {
            if (-not (Test-Path -LiteralPath $file -PathType Leaf) -or (Get-Item -LiteralPath $file).Length -eq 0) { return "$what 파일이 없거나 비었다: $file" }
            $ext = [IO.Path]::GetExtension($file).ToLower()
            if ($family -notcontains $ext) { return "$what 파일의 꼴($ext)이 이 문서($Kind)에 안 맞는다 — $($family -join ' · ') 만 $does" }
        }
    }
    if ($null -ne $Ops.After) {
        if (-not $Ops.Insert.Count) { return 'after 는 insert 와 함께만 준다' }
        if ([int]$Ops.After -lt 0) { return 'after 는 0(맨 앞)부터다' }
        if ($Kind -eq 'Word') { return '워드는 본문 끝에만 넣는다 — after 를 빼고 준다' }
    }
    return $null
}

# ── 대상 — 고르기 · 거절 · 놓기 ────────────────────────────────────────────────────────────────

function Get-OpenRefusal([string]$Path, [string]$Kind) {
    <# -Open 으로 받은 파일을 손대기 전에 못 할 까닭(글자) — 없으면 $null. 파일이 없다 · 입힐 수 없는 꼴(PDF 따위) · 그 앱의 꼴이 아니다 ·
       문서함 에이전트가 받은 파일이다 #>
    if (-not (Test-Path -LiteralPath $Path -PathType Leaf)) { return "입힐 파일이 없다: $Path" }
    $ext = [IO.Path]::GetExtension($Path).ToLower()
    $of = $PUT_BACK_APP[$ext]
    if (-not $of) { return "이 꼴($ext)은 입히지 못한다 — $(@($PUT_BACK_APP.Keys | Sort-Object) -join ' · ') 만" }
    if ($of -ne $Kind) { return "이 파일($ext)은 $of 문서다 — -App $of 로 준다" }
    try { $ecmRoot = Get-EcmDocsRoot } catch { return $_.Exception.Message }   # 받는 자리를 모르면 문을 닫는다
    if (Test-EcmAgentFile -LiteralPath $Path -Root $ecmRoot) { return $PUT_BACK_ECM_REFUSAL }
    return $null
}

function Open-WritableDocument {
    <# 문서를 쓰기로 연다 — 입히는 손이 고쳐 저장할 문서다(워드는 최근 문서에 안 올린다 · 엑셀은 바깥 연결을 새로 고치지 않는다 · 파워포인트는
       창 없이). 새로 연 것인가를 든 세션을 낸다(Open-OwnedDocument). 다른 쪽이 쥔 파일은 앱이 읽기 전용으로 여니 부르는 쪽이 ReadOnly 를
       본다. 읽기 입구의 열기 실패 표지는 안 단다 #>
    param($App, [ValidateSet('Word', 'Excel', 'PPT')][string]$Kind, [string]$LiteralPath)
    $documents = Get-OpenDocuments -Application $App -Kind $Kind
    $open = switch ($Kind) {
        'Word'  { { $documents.Open($LiteralPath, $false, $false, $false) } }
        'Excel' { { $documents.Open($LiteralPath, $XL_NO_LINK_UPDATE, $false) } }
        'PPT'   { { $documents.Open($LiteralPath, $false, $false, $false) } }
    }
    return (Open-OwnedDocument -Kind $Kind -Collection $documents -Open $open)
}

function Select-PutBackTarget([string]$Path, [string]$Kind, [bool]$Open, [int]$WaitSeconds) {
    <# 입힐 문서 — @{ Kind; Application; Document; Run(제가 열었으면 @{ Session; Spawned; Job } · 찾은 창이면 $null) }, 못 찾으면 $null.
       기다림 판은 열린 그 문서를 시한 안에 찾는다. -Open 판은 한 번 찾아 있으면 그 창, 없으면 숨은 앱을 띄워(New-OfficeApp) 쓰기로 연다
       — 열다 지면 띄운 앱을 끝내고 던진다 #>
    $found = Find-OpenDocument -Kind $Kind -Path $Path -WaitSeconds $(if ($Open) { 0 } else { $WaitSeconds })
    if ($null -ne $found) { return @{ Kind = $Kind; Application = $found.Application; Document = $found.Document; Run = $null } }
    if (-not $Open) { return $null }
    $spawned = @{}
    $job = New-OfficeJob
    $application = New-OfficeApp -AppName $Kind -SpawnedPids ([ref]$spawned) -Job $job
    try { $session = Open-WritableDocument -App $application -Kind $Kind -LiteralPath $Path }
    catch {
        Close-OfficeRun -AppByName @{ $Kind = $application } -SpawnedPids $spawned -Job $job -Paths @($Path)
        throw
    }
    return @{ Kind = $Kind; Application = $application; Document = $session.Document; Run = @{ Session = $session; Spawned = $spawned; Job = $job } }
}

function Get-DocumentRefusal($Document, $Ops, [bool]$KeepUnsaved) {
    <# 고른 문서에 입히기 전에 못 할 까닭(글자) — 없으면 $null. 읽기 전용(저장할 수 없다) · 엑셀 구조 보호(시트를 들이고 걷는 바꿀 것) ·
       워드 보호, ``KeepUnsaved`` 면 사람의 저장 안 한 고침(우리 저장에 함께 실려 떼어 낼 수 없다). 문서를 안 건드린다 #>
    if ([bool]$Document.ReadOnly) {
        return '문서가 읽기 전용으로 열려 저장할 수 없다 — 다른 사람 · 앱이 그 파일을 쥐었거나 편집 권한이 없으면 오피스가 읽기 전용으로 연다'
    }
    if ($KeepUnsaved -and -not (Test-Clean $Document)) {
        return '열린 창에 저장 안 한 고침이 있다 — 입히고 저장하면 그 고침이 함께 저장된다. 사람이 그 창을 저장하거나 닫은 뒤 다시 부른다'
    }
    if ($App -eq 'Excel' -and $Document.ProtectStructure -and ($Ops.Insert.Count -or $Ops.Rebuild -or $Ops.Sheets)) {
        return '통합 문서의 구조가 보호돼 시트를 걷고 들일 수 없다 — 사람이 보호를 풀거나 창에서 고친다'
    }
    if ($App -eq 'Word' -and $Document.ProtectionType -ne $WD_NO_PROTECTION) {
        return '문서가 보호돼 본문을 바꿀 수 없다 — 사람이 보호를 풀거나 창에서 고친다'
    }
    return $null
}

function Close-PutBackTarget($Target) {
    <# 고른 문서를 놓는다 — 찾은 창이면 참조만 놓고, 제가 열었으면 저장 없이 닫고(Close-OwnedDocument) 띄운 앱을 끝낸다(Close-OfficeRun).
       저장은 앞서 끝났다 — 멈춘 판의 고침은 여기서 버려져 디스크의 판이 그대로다 #>
    if ($null -eq $Target.Run) { Release-ComObject $Target.Document; Release-ComObject $Target.Application; return }
    # 복구 항목 · 잠금 파일은 제가 연 문서의 것만 걷는다 — 돌려받은 사람의 문서면 그 흔적은 사람의 것이다
    $paths = if ($Target.Run.Session.Owned) { @([string]$Target.Document.FullName) } else { @() }
    Close-OwnedDocument $Target.Run.Session
    Close-OfficeRun -AppByName @{ $Target.Kind = $Target.Application } -SpawnedPids $Target.Run.Spawned -Job $Target.Run.Job -Paths $paths
}

# ── 입히기 — 바꿀 것마다의 손을 고른다 ─────────────────────────────────────────────────────────

function Invoke-PutBack($Application, $Document, $Ops, $Applied, $Already, $Progress) {
    <# 고른 문서에 ops 를 입힌다 — 고친 것마다 ``Applied``(목록)에 더하고, 못 할 까닭(문서를 연 뒤에야 아는 것 — 이미 든 조각 · 넣을 파일(그것은
       ``Already``(목록)에도 더한다) · 피벗 · 조각 수 · 수식 칸 · 넣을 자리 · 통합 문서 이름의 다른 뜻 · 시트 계획 · 행 더하기의 자리와 셈하는 자리)이 있으면 아무것도 안 고치고 그 글자를 낸다(없으면 빈 글자). 고치다 멈추면 던진다 — 갈아 끼우기는
       ``Progress`` 에 어디까지 갔나와 창의 상태를 남긴다. 저장은 안 한다 #>
    if ($Ops.Rebuild) {
        if ($App -eq 'Excel' -and -not $Ops.DropPivots) { $why = Get-PivotRefusal $Document; if ($why) { return $why } }
        $where = & $REBUILD_HAND[$App] $Application $Document $Ops.Rebuild $Progress
        [void]$Applied.Add(@{ op = 'rebuild'; where = $where; file = $Ops.Rebuild })
        return ''
    }
    if ($Ops.Sheets) {
        $done = Set-SheetsFromFile $Application $Document $Ops.Sheets $Progress
        if ($done.Why) { return $done.Why }
        [void]$Applied.Add(@{ op = 'sheets'; where = $done.Where; file = $Ops.Sheets })
        return ''
    }
    if ($null -ne $Ops.Rows) {
        $done = Add-LikeRows $Document $Ops.Rows
        if ($done.Already) { [void]$Already.Add($done.Already) }
        if ($done.Why) { return $done.Why }
        [void]$Applied.Add(@{ op = 'rows'; where = $done.Where; counted = @($done.Counted) })
        return ''
    }
    # 못 고칠 까닭을 다 가린다 — 하나라도 걸리면 아무것도 안 건드린다
    $plan = @()
    if ($Ops.Replace.Count) {
        $plan = Find-Pieces (Get-Spots $Document) $Ops.Replace
        if ($plan -is [string]) { return $plan }
        $why = Get-SharedSpotRefusal $plan
        if ($why) { return $why }
    }
    # 넣을 파일은 한 판에 한 번 연다 — 이미 들었나 · 이름의 뜻 · 들일 서식 파일 판을 그 한 번에서 받는다
    $reads = if ($Ops.Insert.Count) { Open-InsertSources $Application $Ops.Insert } else { [ordered]@{} }
    try {
        # 이미 든 것은 다른 거절보다 앞에 가린다 — 앞 부름이 들인 시트의 이름은 아래 이름 판정에 「다른 뜻」으로 걸린다
        $inserted = if ($Ops.Insert.Count) { Find-InsertedFiles $Document $Ops.Insert $reads $Ops.After } else { [ordered]@{} }
        $repeat = Get-AlreadyRefusal $plan $inserted
        if ($repeat) { $Already.AddRange(@($repeat.Already)); return $repeat.Why }
        if ($Ops.Insert.Count) { $why = Get-InsertPlace $Document $Ops.After; if ($why) { return $why } }
        if ($Ops.Insert.Count -and $App -eq 'Excel') { $why = Get-InsertNameRefusal $Document $Ops.Insert $reads; if ($why) { return $why } }
        foreach ($step in $plan) {
            Set-Piece $step.Spot $step.Hit $step.New
            [void]$Applied.Add(@{ op = 'replace'; where = $step.Spot.Where; old = $step.Old; new = $step.New })
        }
        $place = $Ops.After
        foreach ($file in $Ops.Insert) {
            $where = Add-FromFile $Application $Document $file $reads[$file] ([ref]$place)
            [void]$Applied.Add(@{ op = 'insert'; where = $where; file = $file })
        }
        return ''
    } finally {
        Close-InsertSources $reads
    }
}

function Exit-Refused([string]$Why) {
    <# 문서를 찾기 전의 거절로 끝낸다 — 결과 줄(찾지 않았다 · 아무것도 안 고쳤다)을 내고 거절의 종료 값으로 이 스크립트를 끝낸다 #>
    Write-Result $false @() $false $Why
    exit $EXIT_REFUSED
}

# ── 몸 — ops 읽기 → (-Open 이면 파일 거절) → ops 거절 → 대상 고르기 → 문서 거절 → 입히기 → 저장 → 놓기 → 결과 ─────────────────────
# 파일 거절이 ops 거절보다 앞이다 — 앱을 띄우지 않고 재는 검사가 파일 거절을 지난 손을 ops 거절의 말로 가른다

# ⚠ 변수 이름은 대소문자를 안 가린다 — 읽은 ops 를 인자 $Ops(파일 경로 · 글자 형)에 다시 담으면 글자로 바뀐다
$spec = Read-PutBackOps $Ops
if ($Open) {
    $Path = [IO.Path]::GetFullPath($Path)
    $why = Get-OpenRefusal $Path $App
    if ($why) { Exit-Refused $why }
}
$why = Get-OpsRefusal $spec $App
if ($why) { Exit-Refused $why }
if ($CheckOnly) { Write-Result $false @() $false ''; exit $EXIT_DONE }
try { $target = Select-PutBackTarget $Path $App $Open $WaitSeconds }
catch {
    if (-not $Open) { throw }   # 기다림 판이 찾다 진 것은 바꿀 것의 꼴이 아니라 이 PC 의 탓이다 — 결과 줄 없이 멈춘 판으로 올린다
    Exit-Refused ('오피스가 그 파일을 못 열었다: ' + $_.Exception.Message)
}
if ($null -eq $target) { Write-Result $false @() $false ''; exit $EXIT_NOT_FOUND }

# 제가 연 문서인가 — 쓰기로 열기가 사람이 이미 연 문서를 돌려줬으면(Owned 거짓) 그 문서는 사람의 것이라 찾은 창과 같이 다룬다
$opened = $null -ne $target.Run -and $target.Run.Session.Owned
$applied = New-Object System.Collections.ArrayList
$already = New-Object System.Collections.ArrayList
$progress = @{ reached = ''; window = $WINDOW_UNTOUCHED }
$code, $why, $saved = $EXIT_DONE, '', $false
try {
    $alerts = $null
    if ($App -eq 'Excel' -and ($spec.Insert.Count -or $spec.Rebuild -or $spec.Sheets -or $null -ne $spec.Rows)) {
        # 파일을 들이는 바꿀 것과 행 더하기만 — 링크 · 호환 · 이름 부딪침 · 시트 걷기 · 행 넣기의 물음 창이 이 손을 묶지 않게 하고 저장 앞에서 되돌린다. 문서함
        # 판의 엑셀은 사람의 것이라 끈 채 끊기면(부르는 쪽의 시한) 그 값이 남는다 — 조각 바꾸기는 물음이 안 떠 끄지 않는다
        $alerts = $target.Application.DisplayAlerts
        $target.Application.DisplayAlerts = $false
    }
    try {
        $why = Get-DocumentRefusal $target.Document $spec ($Open -and -not $opened)
        if (-not $why) { $why = Invoke-PutBack $target.Application $target.Document $spec $applied $already $progress }
    } finally {
        if ($null -ne $alerts) { $target.Application.DisplayAlerts = $alerts }
    }
    if ($why) { $code = $EXIT_REFUSED }
    elseif ($applied.Count -or -not (Test-Clean $target.Document)) { $target.Document.Save(); $saved = $true }
} catch {
    $code, $why = $EXIT_STOPPED, ('고치다 멈췄다: ' + $_.Exception.Message)
} finally {
    Close-PutBackTarget $target
}
$state = if ($code -eq $EXIT_STOPPED -and ($spec.Rebuild -or $spec.Sheets)) { $progress } else { $null }
Write-Result $true $applied $saved $why $state $opened $already
exit $code
