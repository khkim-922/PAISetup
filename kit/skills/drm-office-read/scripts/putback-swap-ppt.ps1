<#
    덱의 장 하나를 고친 평문 덱의 장으로 간다(`swap`) — 옛 장에 칠한 바탕을 새 장에 되살리고, 번호와 함께 준 글이 그 장에만 나오지 않으면 갈지 않으며, 이미 간 장은 장에 남긴 태그로 알아본다. 차트 자료 · 그림 · 장 안 짜임처럼 조각 바꾸기로 못
    고치는 장을 평문 덱에서 고친 뒤 그 장만 들이는 길이다. 함수와 값만 든다. 앞에 실릴 조각: office-values.ps1 · putback-ops.ps1 · putback-base.ps1 · office-session.ps1 · putback-ppt.ps1.

    ops — {"swap": [{"slide": 갈 장, "text": "그 장의 글 조각", "from": 평문 덱 경로, "from_slide": 그 덱의 장 | 없음(= slide)}…]}
      - 장 번호는 읽은 글의 「장 N」 이다. ``text`` 는 갈 장에만 나오는 글 조각(빈칸 수는 너그럽게 · 노트까지)이다 — 번호가 밀렸거나
        읽기가 낡았으면 다른 장을 갈기 전에 거절한다. 갈아도 장 수 · 차례는 그대로라 여러 장을 한 부름에 준다
      - 새 장은 옛 장 바로 뒤에 들여(옛 장의 구역에 선다) 옛 장을 지운다. 들인 장은 받는 덱의 마스터 · 레이아웃을 입고 평문 덱 장의 글 ·
        노트 · 숨김 · 전환을 든다. 들이기는 장에 칠한 바탕을 떨군다 — 옛 장의 바탕을 새 장에 다시 입힌다: 마스터를 따르면 따르게, 한 색이면
        그 색으로, 그 밖(그라데이션 · 무늬 · 그림 · 질감)은 옛 장의 바탕만 그림으로 떠 입힌다. 「배경 그래픽 숨기기」도 옛 장대로다
      - 다 들인 뒤 새 장마다 그 표(Get-SlideMark)가 평문 덱 장의 것과 같나 · 바탕이 옛 장대로인가를 재고, 어긋나면 들인 장을 걷고 멈춘다.
        옛 장 지우기는 맨 끝이다. 다른 장에서 옛 장으로 가던 링크는 옛 장과 함께 끊긴다 — 그 장들을 결과의 where 에 댄다
      - 다시 부름 — 간 장에는 평문 덱 파일의 지문과 장 번호를 장 태그로 남긴다. 갈 장이 이미 같은 태그를 들었으면 이미 든 것이다(글이 같아도
        차트 자료 · 그림만 고친 장은 태그로만 가려진다). 하나라도 있으면 아무것도 안 갈고 「이미 들었다」로 거절하고 아직 안 든 장을 댄다
      - 못 고칠 까닭: 번호 · 빈 표지 · 같은 장 두 번 · 평문 덱이 없거나 덱이 아니다(문서 없이), 장이 덱 · 평문 덱
        밖 · 표지가 그 장에만 나오지 않는다 · 옛 장의 바탕을 그림으로 못 떴다(문서 안)
      - 멈춤 — 옛 장을 지우기 전이면 들인 장을 걷어 restored, 지우다 멈추면 touched
#>

$SWAP_FILE_TERMS = @('갈아 낄', '받는다')   # 까닭 글이 평문 덱을 이르는 말 — (파일 앞, 받는 꼴의 끝)
$MSO_FILL_SOLID = 1                        # Fill.Type 의 한 색(msoFillSolid) — 그 밖은 그림으로 떠 입힌다
$MSO_FILL_PICTURE = 6                      # Fill.Type 의 그림(msoFillPicture) — 떠 입힌 바탕의 꼴
$SWAP_SHOT_PX_PER_PT = 2                   # 바탕을 그림으로 뜰 때 포인트당 화소 — 화면 · 인쇄에서 계단이 안 보이는 만큼
$SWAP_SHOT_NAME = 'swap-background.png'    # 뜬 바탕 그림의 임시 이름(확장자가 꼴을 정한다)
$SWAP_TAG = 'DRM_OFFICE_READ_SWAP'         # 간 장에 남기는 장 태그 — 값은 평문 덱 파일의 지문 / 장 번호(다시 부름을 가린다)
$SWAP_BACKGROUND_WORDS = @{ master = '바탕은 마스터를 따른다'; solid = '칠한 색 바탕을 되살렸다'; picture = '바탕을 그림으로 떠 되살렸다' }
# 간 장으로 가던 다른 장의 링크 — {0} 그 링크가 놓인 장 번호들
$SWAP_LINKS_CUT = ' · 장 {0} 에서 이 장으로 가던 링크가 끊겼다: 사람이 창에서 새 장으로 다시 건다'
$SWAP_UNDO_WORDS = @{ Restored = '들인 장을 걷어 옛 판으로 되돌렸다'; Stuck = '들인 장을 다 못 걷었다. 창의 덱에 새 장이 든 채다' }

# ── ops — 읽기 · 문서 없이 가리기 ──────────────────────────────────────────────────────────

function Read-SwapSpec($Raw) {
    <# ops JSON 의 swap → @{ Swap(항목 @{ Slide; Text; From(전체 경로); FromSlide(안 주면 Slide) } 들 — 개체가 아닌 항목은 $false · 칸이 없으면
       $null) } #>
    if ($null -eq $Raw.swap) { return @{ Swap = $null } }
    return @{ Swap = @(foreach ($item in @($Raw.swap | Where-Object { $null -ne $_ })) {
        if ($item -isnot [System.Management.Automation.PSCustomObject]) { $false; continue }
        $from = if ($null -eq $item.from_slide) { $item.slide } else { $item.from_slide }
        @{ Slide = $item.slide; Text = $item.text; From = (ConvertTo-FullPath $item.from); FromSlide = $from }
    }) }
}

function Get-SwapRefusal($Ops, [string]$Kind) {
    <# 장 갈아 끼우기(``Ops.Swap`` — Read-SwapSpec)를 문서 없이 가린 못 할 까닭(글자) — 없으면 $null. 번호 · 표지 · 같은 장 두 번 · 평문 덱을 본다 #>
    $items = @($Ops.Swap)
    if (-not $items.Count) { return 'swap 에 갈 장을 하나는 준다' }
    foreach ($item in $items) {
        if ($item -isnot [hashtable]) { return 'swap 은 장마다 {"slide", "text", "from", "from_slide"} 개체다' }
        foreach ($key in 'Slide', 'FromSlide') {
            $n = $item[$key]
            if (-not (Test-OpsNumber $n 1)) { return 'swap 의 slide · from_slide 는 1 부터의 장 번호다' }
        }
        $why = Get-GuardShapeRefusal 'swap' '항목' $item.Text
        if ($why) { return $why }
        if (-not $item.From) { return 'swap 의 from(고친 평문 덱 경로)이 비었다' }
    }
    foreach ($n in @($items | ForEach-Object { [int]$_.Slide }) | Group-Object | Where-Object { $_.Count -gt 1 }) { return "장 $($n.Name) 을 두 번 간다" }
    return (Get-PlainFileRefusal @($items | ForEach-Object { $_.From } | Select-Object -Unique) $SWAP_FILE_TERMS $Kind)
}

# ── 손 ──────────────────────────────────────────────────────────────────────────────────

function Invoke-Swap($Application, $Document, $Ops, $Run) {
    <# 바꿀 것 표의 손(계약은 putback-ops.ps1 머리) — 평문 덱을 한 번씩 연 판으로 갈 장마다 자리를 가리고(Get-SwapPlan) 이미 든 장을 본 뒤
       (Get-SwapAlready) 갈아 끼운다(Write-Swaps). 연 평문 덱은 끝에 닫는다 #>
    $sources = @{}
    try {
        foreach ($file in @($Ops.Swap | ForEach-Object { $_.From } | Select-Object -Unique)) { $sources[$file] = Open-SourceCopy $Application $file }
        $plan = Get-SwapPlan $Document $Ops.Swap $sources
        if ($plan -is [string]) { return $plan }
        $repeat = Get-SwapAlready $plan
        if ($repeat) { return (Add-HandAnswer $Run 'swap' $repeat) }
        $why = Get-SwapGuardRefusal $plan
        if ($why) { return $why }
        return (Write-Swaps $Document $plan $Run)
    } finally {
        foreach ($source in $sources.Values) { Close-SourceCopy $source }
    }
}

function Get-SwapPlan($Document, $Items, $Sources) {
    <# 갈 장마다 @{ Slide; Text; From; FromSlide; Id(옛 장 ID); Old(옛 장); SrcMark(평문 덱 장의 표); Key(남길 태그 값); Already(옛 장이 그 태그를
       들었다); On(표지가 나오는 장 번호들);
       Background(master · solid · picture — 옛 장 바탕을 되살리는 길); Where } 들, 장이 덱 · 평문 덱 밖이면 그 까닭(글자). 문서를 안 건드린다 #>
    $deck = Read-DeckSpots $Document
    $count = $deck.Texts.Count
    $prints = @{}
    $plan = @()
    foreach ($item in $Items) {
        $s, $f = [int]$item.Slide, [int]$item.FromSlide
        if ($s -gt $count) { return ($PICK_OUTSIDE -f '장', $s, $count) }
        $book = $Sources[$item.From].Book
        $label = Get-FileLabel $SWAP_FILE_TERMS[0] $item.From
        if ($f -gt [int]$book.Slides.Count) { return "$label 에 장 $f 이 없다 — 그 덱은 1 ~ $($book.Slides.Count) 장이다" }
        $old = $Document.Slides.Item($s)
        $srcMark = Get-SlideMark $book.Slides.Item($f)
        if (-not $prints.ContainsKey($item.From)) { $prints[$item.From] = (Get-FileHash -Algorithm SHA256 -LiteralPath $item.From).Hash }
        $key = "$($prints[$item.From])/$f"
        $background = if ([int]$old.FollowMasterBackground -eq $MSO_TRUE) { 'master' }
                      elseif ([int]$old.Background.Fill.Type -eq $MSO_FILL_SOLID) { 'solid' } else { 'picture' }
        $plan += @{ Slide = $s; Text = $item.Text; From = $item.From; FromSlide = $f; Id = [int]$old.SlideID; Old = $old; SrcMark = $srcMark; Key = $key
                    Already = [string]$old.Tags.Item($SWAP_TAG) -ceq $key; On = @(Find-GuardSlides $deck.Texts $item.Text); Background = $background
                    Where = "장 $s 「$($item.Text)」 ← $label 장 $f" }
    }
    return , $plan
}

function Get-SwapAlready($Plan) {
    <# 이미 이 평문 덱의 그 장으로 간 장이 하나라도 있으면 그 답(New-AlreadyAnswer — 아직 안 든 장을 댄다), 없으면 $null #>
    $already = @($Plan | Where-Object { $_.Already })
    if (-not $already.Count) { return $null }
    $entries = @($already | ForEach-Object { @{ op = 'swap'; where = $_.Where } })
    $left = @($Plan | Where-Object { -not $_.Already } | ForEach-Object { "장 $($_.Slide)" })
    return (New-AlreadyAnswer $entries (@($already | ForEach-Object { $_.Where }) -join ' · ') $left '장')
}

function Get-SwapGuardRefusal($Plan) {
    <# 표지가 갈 장에만 나오지 않는 장이 있으면 그 까닭(글자), 없으면 $null — 번호가 밀렸거나 읽기가 낡은 판을 다른 장을 갈기 전에 거른다 #>
    $bad = @($Plan | ForEach-Object { Get-GuardMiss $_.On $_.Slide $_.Text } | Where-Object { $_ })
    if (-not $bad.Count) { return $null }
    return "번호가 덱과 안 맞는다 — $($bad -join ' · '). 아무것도 안 고쳤다. 읽은 번호가 낡았으면 덱을 다시 읽어 지금 번호로 부른다"
}

function Save-BackgroundShot($Document, $Slide) {
    <# 장의 바탕만 그림 파일로 뜬다 — 장을 본떠 도형을 다 지우고 배경 그래픽을 숨긴 뒤 내보내고 그 본뜬 장을 지운다. 그림 파일 경로를 낸다.
       못 뜨면 던진다(본뜬 장은 지운다) #>
    $copy = $Slide.Duplicate().Item(1)
    try {
        for ($i = $copy.Shapes.Count; $i -ge 1; $i--) { $copy.Shapes.Item($i).Delete() }
        $copy.DisplayMasterShapes = $MSO_FALSE
        $path = New-SourceTempPath $SWAP_SHOT_NAME
        $setup = $Document.PageSetup
        $copy.Export($path, 'PNG', [int]([double]$setup.SlideWidth * $SWAP_SHOT_PX_PER_PT), [int]([double]$setup.SlideHeight * $SWAP_SHOT_PX_PER_PT))
        return $path
    } finally { $copy.Delete() }
}

function Set-SwapBackground($Step, $New) {
    <# 들인 장(``New``)에 옛 장(``Step.Old``)의 바탕을 입힌다 — 「배경 그래픽 숨기기」와, 바탕 길(``Step.Background``)대로 마스터 따르기 · 한 색(테마
       색이면 테마 색 · 밝기째) · 뜬 그림(``Step.Shot``) #>
    $old = $Step.Old
    $New.DisplayMasterShapes = $old.DisplayMasterShapes
    if ($Step.Background -eq 'master') { $New.FollowMasterBackground = $MSO_TRUE; return }
    $New.FollowMasterBackground = $MSO_FALSE
    $fill = $New.Background.Fill
    if ($Step.Background -eq 'picture') { $fill.UserPicture($Step.Shot); return }
    $from = $old.Background.Fill
    $fill.Solid()
    if ([int]$from.ForeColor.ObjectThemeColor -gt 0) {
        $fill.ForeColor.ObjectThemeColor = $from.ForeColor.ObjectThemeColor
        $fill.ForeColor.Brightness = $from.ForeColor.Brightness
    } else { $fill.ForeColor.RGB = $from.ForeColor.RGB }
    $fill.Transparency = $from.Transparency
}

function Test-SwapBackground($Step, $New) {
    <# 들인 장의 바탕이 옛 장대로인가 — 마스터 따르기 · 배경 그래픽 숨기기가 같고, 한 색이면 색 · 투명도가, 뜬 그림이면 그림 채움이다 #>
    $old = $Step.Old
    if ([int]$New.FollowMasterBackground -ne [int]$old.FollowMasterBackground -or [int]$New.DisplayMasterShapes -ne [int]$old.DisplayMasterShapes) { return $false }
    switch ($Step.Background) {
        'master'  { return $true }
        'solid'   { return [int]$New.Background.Fill.ForeColor.RGB -eq [int]$old.Background.Fill.ForeColor.RGB -and
                           [Math]::Abs([double]$New.Background.Fill.Transparency - [double]$old.Background.Fill.Transparency) -lt 0.01 }
        'picture' { return [int]$New.Background.Fill.Type -eq $MSO_FILL_PICTURE }
    }
}

function Add-SwapSlide($Document, $Step, [System.Collections.ArrayList]$Added) {
    <# 평문 덱 장 하나를 옛 장 바로 뒤에 들이고(옛 장의 구역에 선다) ID 를 ``Added`` 에 적은 뒤 옛 장의 바탕을 입히고 다시 부름의 태그를 남긴다. 들인 장의 표가 평문 덱 장의
       것과 다르거나 바탕이 옛 장대로가 아니면 던진다 #>
    $at = [int]$Document.Slides.FindBySlideID($Step.Id).SlideIndex
    [void]$Document.Slides.InsertFromFile($Step.From, $at, $Step.FromSlide, $Step.FromSlide)
    $new = $Document.Slides.Item($at + 1)
    [void]$Added.Add([int]$new.SlideID)
    Set-SwapBackground $Step $new
    if ((Get-SlideMark $new) -cne $Step.SrcMark) { throw "들인 장($($Step.Where))의 글 · 도형이 평문 덱 장과 다르다" }
    if (-not (Test-SwapBackground $Step $new)) { throw "들인 장($($Step.Where))의 바탕이 옛 장대로 서지 않았다" }
    $new.Tags.Add($SWAP_TAG, $Step.Key)
}

function Write-Swaps($Document, $Plan, $Run) {
    <# 갈 장들을 갈아 끼운다 — 그림으로 뜰 바탕을 먼저 뜨고(못 뜨면 아무것도 안 고치고 그 까닭을 낸다 — 뜨던 장이 남았으면 던진다), 새 장을 다 들여 재고(어긋나거나 멈추면
       들인 장을 걷어 던진다 — Invoke-WithUndo), 맨 끝에 옛 장을 지운다(지우다 멈추면 touched 로 던진다). 고친 장마다 ``Run.Applied`` 에 더하고
       ``Run.State`` 를 세운다. 저장은 안 한다 #>
    $clean = Test-Clean $Document
    $before = (Get-SlideOrder $Document) -join ','
    $links = @(Find-SlideLinks $Document @($Plan | ForEach-Object { $_.Id }))   # 새 장을 들이기 전에 센다 — 장 번호가 안 밀린 판이다
    $Run.State.window = $WINDOW_TOUCHED
    $added = New-Object System.Collections.ArrayList
    try {
        foreach ($step in @($Plan | Where-Object { $_.Background -eq 'picture' })) {
            $Run.State.reached = "$($step.Where) — 옛 장의 바탕을 그림으로 뜨는 중"
            try { $step.Shot = Save-BackgroundShot $Document $step.Old }
            catch {
                $why = "장 $($step.Slide) 의 바탕을 그림으로 못 떴다($($_.Exception.Message))"
                # 뜨려고 본뜬 장은 Save-BackgroundShot 이 지운다 — 남았으면 덱이 옛 판이 아니다
                if (-not (Invoke-Undo $Document $clean $Run.State { ((Get-SlideOrder $Document) -join ',') -eq $before } $MSO_TRUE)) { throw "$why — $($SWAP_UNDO_WORDS.Stuck)" }
                return "$why — 갈면 그 바탕을 잃는다. 아무것도 안 고쳤다. 사람이 창에서 고친다"
            }
        }
        Invoke-WithUndo $Document $clean $Run.State {
            foreach ($step in $Plan) {
                $Run.State.reached = "$($step.Where) — 새 장을 들이는 중"
                Add-SwapSlide $Document $step $added
            }
        } {
            try { foreach ($id in $added) { $Document.Slides.FindBySlideID($id).Delete() } } catch { }
            ((Get-SlideOrder $Document) -join ',') -eq $before
        } $SWAP_UNDO_WORDS $MSO_TRUE
    } finally {
        foreach ($step in $Plan) { if ($step.Shot) { Remove-Item -LiteralPath $step.Shot -ErrorAction SilentlyContinue } }
    }
    foreach ($step in $Plan) {
        $Run.State.reached = "$($step.Where) — 옛 장을 지우는 중"
        $Document.Slides.FindBySlideID($step.Id).Delete()
        $from = @($links | Where-Object { $_.To -eq $step.Id } | ForEach-Object { $_.On } | Select-Object -Unique)
        $cut = if ($from.Count) { $SWAP_LINKS_CUT -f ($from -join ' · ') } else { '' }
        [void]$Run.Applied.Add(@{ op = 'swap'; where = "$($step.Where) — $($SWAP_BACKGROUND_WORDS[$step.Background])$cut" })
    }
    return ''
}
