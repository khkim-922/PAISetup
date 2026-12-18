<#
    drm-office-read 입히는 손의 워드 바탕 — 워드 문서의 글 자리(이야기마다 · 목차 밖)와 그 자리에 조각 쓰기 · 본문 글 · 목차 새로 고치기, 그리고
    워드의 짜임을 고치는 바꿀 것(표 행 · 본문 · 표 칸)이 함께 쓰는 실행 취소 묶음 · 사진 · 손대기 전 거절 · 셈 필드를 든다.
    함수와 값만 든다.
    앞에 실릴 조각: putback-ops.ps1 · putback-base.ps1.

    목차 — 목차 필드의 글은 제목을 되풀이한 것이라 조각을 세는 자리에서 뺀다(안 빼면 목차가 있는 문서의 제목은 늘 두 번 나온다). 대신 글을 바꾼
    손이 목차를 새로 고친다(Update-WordContents) — 바뀐 제목 · 밀린 쪽 번호가 목차에 선다.
    실행 취소 묶음 — 짜임을 고치는 손은 걸음을 사용자 지정 실행 취소 묶음 하나에 담는다(Invoke-WordRecord). 고치다 멈추면 그 묶음을 한 번
    되돌려(Undo) 손대기 전의 사진(Get-WordSnapshot — 본문 글 · 표 수)과 견주고, 같으면 되돌린 판(restored)이다. 사람의 창에는 그 묶음이 실행
    취소 한 칸으로 남는다.
#>

$WD_FIND_STOP = 0
$STORY_WORD = @{ 1 = '본문'; 2 = '각주'; 3 = '미주'; 4 = '메모'; 5 = '글상자'; 6 = '머리글'; 7 = '머리글'; 8 = '바닥글'; 9 = '바닥글';
                 10 = '머리글'; 11 = '바닥글' }
$WD_MAIN_STORY = 1                   # StoryType — 본문(wdMainTextStory)
$WD_FIELD_FORMULA = 34               # Field.Type — 셈 필드(= SUM(ABOVE) 따위 · wdFieldFormula)
$WD_OUTLINE_BODY = 10                # Paragraph.OutlineLevel — 본문 글(wdOutlineLevelBodyText). 그보다 작으면 목차에 드는 제목이다

# ── 글 자리 · 조각 쓰기 ───────────────────────────────────────────────────────────────────

function Get-WordSpots($Document) {
    <# 워드 문서의 글 자리 — 이야기(본문 · 글상자 · 머리글 따위)마다 @{ Where; Range } 의 목록(ArrayList). 본문은 목차 필드를 뺀 토막들로
       낸다(Get-WordContentsSpans) #>
    $out = New-Object System.Collections.ArrayList
    $tocs = @(Get-WordContentsSpans $Document)
    foreach ($s in @(Get-WordStoryRanges $Document)) {
        $word = $STORY_WORD[[int]$s.StoryType]
        $where = if ($word) { $word } else { '이야기 ' + $s.StoryType }
        if ([int]$s.StoryType -eq $WD_MAIN_STORY -and $tocs.Count) {
            $at = [int]$s.Start
            foreach ($toc in $tocs) {
                if ($toc.Start -gt $at) { [void]$out.Add(@{ Where = $where; Range = $Document.Range($at, $toc.Start) }) }
                $at = [Math]::Max($at, $toc.End)
            }
            if ([int]$s.End -gt $at) { [void]$out.Add(@{ Where = $where; Range = $Document.Range($at, [int]$s.End) }) }
        } else {
            [void]$out.Add(@{ Where = $where; Range = $s })
        }
    }
    return , $out
}

function Get-WordStoryRanges($Document) {
    <# 문서의 모든 이야기(본문 · 머리글 · 바닥글 · 각주 · 글상자)의 범위 — 이어진 이야기(머리글 · 바닥글의 구역별 판)는 NextStoryRange 로만 닿는다 #>
    foreach ($story in @($Document.StoryRanges)) {
        $s = $story
        while ($null -ne $s) { $s; $s = $s.NextStoryRange }
    }
}

function Get-WordContentsSpans($Document) {
    <# 본문의 목차 필드마다 @{ Start; End } — 필드 통째(목차 글과 그 안의 쪽 번호 필드까지), 앞에서부터 #>
    @(foreach ($toc in $Document.TablesOfContents) { @{ Start = [int]$toc.Range.Start; End = [int]$toc.Range.End } }) | Sort-Object { $_.Start }
}

function Update-WordContents($Document) {
    <# 문서의 목차를 다 새로 고친다 — 바뀐 제목 · 밀린 쪽 번호가 목차에 선다. 목차가 없으면 할 일이 없다 #>
    foreach ($toc in @($Document.TablesOfContents)) { [void]$toc.Update() }
}

function Find-WordHit($Spot, [System.Text.RegularExpressions.Match]$Hit) {
    <# 자리(``Spot``)에 맞은 조각의 범위 — 이야기 글의 자리와 Range 의 자리는 필드 · 숨은 글에서 어긋나, 맞은 글 그대로를 그 자리 안에서
       찾아 간다. 워드 찾기는 ^ 를 특수 글자(^p 따위)로 읽는다 — ^^ 로 풀어 글자 그대로 찾는다. 못 찾으면 던진다 #>
    $found = $Spot.Range.Duplicate
    $found.Find.ClearFormatting()
    if (-not $found.Find.Execute(($Hit.Value -replace '\^', '^^'), $true, $false, $false, $false, $false, $true, $WD_FIND_STOP)) {
        throw "워드가 맞은 글을 다시 못 찾았다: $($Hit.Value)"
    }
    return $found
}

function Set-WordPiece($Spot, [System.Text.RegularExpressions.Match]$Hit, [string]$New) {
    <# 워드 자리에 맞은 조각을 새 글로 쓴다 — 그 조각이 본문의 제목 문단(개요 수준이 있는 문단)에 있으면 목차를 새로 고친다(목차가 바뀐 제목을
       따른다). 제목이 아닌 조각에서는 목차를 안 건드린다 — 사람이 손본 목차는 새로 고치면 그 손질을 잃는다 #>
    $found = Find-WordHit $Spot $Hit
    $heading = [int]$found.StoryType -eq $WD_MAIN_STORY -and [int]$found.Paragraphs.Item(1).OutlineLevel -lt $WD_OUTLINE_BODY
    $found.Text = ConvertTo-WrittenText $New
    if ($heading) { Update-WordContents $found.Document }
}

$WORD_BODY_TRIM = "`r", "`n", ' ', "`t", "`f"   # 본문 글을 견줄 때 끝에서 걷는 글자 — 문단 끝 · 빈칸 · 구역 나눔. 본문 끝에 넣은 파일의 이미 들었나가 같은 걷기로 견준다

function Get-BodyText($Document) {
    <# 워드 본문의 글 — 끝의 문단 끝 · 빈칸을 걷은 것($WORD_BODY_TRIM). 본문 끝에 넣은 파일은 그 앞에 문단 끝이 선다 #>
    return ([string]$Document.Content.Text).TrimEnd($WORD_BODY_TRIM)
}

# ── 짜임을 고치는 손이 함께 쓰는 것 — 손대기 전 거절 · 사진 · 실행 취소 묶음 · 셈 필드 ───────────────────────────────

function Get-WordEditRefusal($Application, $Document) {
    <# 짜임을 고치기 전에 문서 · 앱의 못 할 까닭(글자) — 없으면 $null. 변경 내용 추적이 켜졌다(고침이 수정으로 남아 이미 들었나 · 되돌림이
       어긋난다) · 사람이 사용자 지정 실행 취소 묶음을 기록하는 중이다(우리 묶음이 그 안에 섞인다). 문서를 안 건드린다 #>
    if ([bool]$Document.TrackRevisions) { return '변경 내용 추적이 켜져 있다 — 고침이 수정 표시로 남는다. 사람이 추적을 끄거나 창에서 고친다' }
    if ([bool]$Application.UndoRecord.IsRecordingCustomRecord) { return '워드가 사용자 지정 실행 취소 묶음을 기록하는 중이다 — 그 기록이 끝난 뒤 다시 부른다' }
    return $null
}

function Get-WordSnapshot($Document) {
    <# 손대기 전의 사진 — @{ Text(본문 글 · 필드 결과 포함); Tables(표 수); Clean(저장된 판인가) }. 되돌림이 옛 판으로 왔나를 이것과 견준다 #>
    return @{ Text = [string]$Document.Content.Text; Tables = [int]$Document.Tables.Count; Clean = [bool]$Document.Saved }
}

function Undo-WordRecord($Application, $Document, $Shot) {
    <# 열린 묶음을 닫고 맨 위 실행 취소 한 칸(우리 묶음)을 되돌린다 — 사진(``Shot``)과 같아졌으면 참이고, 저장된 판이었으면 저장된 판으로 둔다
       (사람에게 저장할 고침이 있다고 묻지 않게). 아직 사진과 같으면(아무것도 바꾸기 전에 멈췄다) 되돌리지 않는다 — 워드는 빈 묶음을 실행 취소에
       안 올려, 맨 위 칸이 사람이 앞서 한 고침이다. 짜임을 고치는 손의 걸음은 다 본문 글이나 표 수를 바꾼다 #>
    if ([bool]$Application.UndoRecord.IsRecordingCustomRecord) { $Application.UndoRecord.EndCustomRecord() }
    $untouched = ([string]$Document.Content.Text) -ceq $Shot.Text -and [int]$Document.Tables.Count -eq $Shot.Tables
    if (-not $untouched) { [void]$Document.Undo(1) }
    $same = ([string]$Document.Content.Text) -ceq $Shot.Text -and [int]$Document.Tables.Count -eq $Shot.Tables
    if ($same -and $Shot.Clean) { $Document.Saved = $true }
    return $same
}

function Invoke-WordRecord($Application, $Document, [string]$Name, $Shot, $Progress, [scriptblock]$Step) {
    <# ``Step`` 을 사용자 지정 실행 취소 묶음(이름 ``Name``) 하나에 담아 돌리고 그 출력을 낸다. ``Step`` 이 던지면 묶음을 되돌려
       (Undo-WordRecord) ``Progress.window`` 를 되돌린 판으로 세우고 그 말을 붙여 다시 던진다 — 못 되돌렸으면 섞인 판의 말을 붙인다 #>
    $Application.UndoRecord.StartCustomRecord($Name)
    try { $out = & $Step }
    catch {
        $cause = $_.Exception.Message
        if (Undo-WordRecord $Application $Document $Shot) { $Progress.window = $WINDOW_RESTORED; throw "$cause — 고친 것을 되돌려 옛 판으로 돌아왔다" }
        throw "$cause — 되돌렸는데 옛 판과 다르다. 창의 문서에 반쯤 고친 판이 든 채다"
    }
    $Application.UndoRecord.EndCustomRecord()
    return $out
}

function Get-WordFormulaFields($Range) {
    <# 범위 안의 셈 필드(= SUM(ABOVE) 따위)마다 @{ Field; Start; Code } — 문서 차례 #>
    foreach ($f in @($Range.Fields)) {
        if ([int]$f.Type -ne $WD_FIELD_FORMULA) { continue }
        @{ Field = $f; Start = [int]$f.Code.Start; Code = ([string]$f.Code.Text).Trim() }
    }
}

function Get-WordFieldResult($Field) {
    <# 셈 필드의 보이는 결과 글(빈칸을 걷은 것) #>
    return ([string]$Field.Result.Text).Trim()
}
