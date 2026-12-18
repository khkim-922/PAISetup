<#
    drm-office-read 입히는 손의 장 짜임(slides · 파워포인트) — 있는 장을 본떠 새 장을 세우고(clone), 장을 옮기고(move), 장을 지운다(drop).
    함수와 값만 든다.
    앞에 실릴 조각: office-values.ps1 · putback-ops.ps1 · putback-base.ps1 · putback-ppt.ps1.

    ops — {"slides": {"clone": [{"like": 본뜰 장, "text": "그 장의 글 조각", "after": 그 장 뒤에 세운다, "replace": [{"old", "new"}…]}…],
                      "move": [{"slide": 옮길 장, "text": "…", "after": 그 장 뒤로}…], "drop": [{"slide": 지울 장, "text": "…"}…]}}
      - 세 목록은 함께 올 수 있고 하나는 든다. 모든 번호는 이 부름 전에 읽은 덱의 「장 N」 이고 after 0 은 맨 앞이다. 항목마다
        ``text`` 는 그 장에만 나오는 글 조각(빈칸 수는 너그럽게 · 노트까지)이다 — 번호가 밀렸거나 읽기가 낡았으면 다른 장을 건드리기 전에
        거절한다. 손대기 전에 모든 번호를 장 ID 로 묶어, 부름 안에서 번호가 밀려도 다른 장에 닿지 않는다
      - 차례: 본뜨기 → 옮기기 → 지우기. 본뜬 장은 바탕 · 레이아웃 · 노트 · 태그째 본뜰 장과 같고, 같은 자리 뒤에 여럿을 세우면 목록 차례로
        선다. replace 는 본뜬 새 장 안에만 닿는다(옛 조각은 본뜰 장에서 꼭 한 번 나와야 한다 — 조각 바꾸기의 규칙). 다 고친 뒤 장 ID 의 차례가
        계획과 같나 · 표지 글이 계획한 자리에 있나 · 본뜰 장이 그대로인가를 재고, 어긋나면 되돌리고 멈춘다
      - 다시 부름 — 덱이 이 부름을 다 입은 판(장 수 · 본뜬 장의 글 · 옮긴 장의 자리 · 지운 장의 표지가 없음이 계획과 같다)이면 「이미
        들었다」로 거절하고 항목마다 already 에 싣는다. 지우기만 든 부름은 끝 판을 가릴 수 없어(표지가 없는 것은 잘못 준 표지와 같다) 거절만 한다. 반쯤 든 판 · 번호가 낡은 판은 거절만 한다 — 지울 장의 표지가 어느 장에도 없으면
        다른 장을 지우지 않고 그렇게 말한다
      - 못 고칠 까닭: 꼴 · 빈 표지 · 한 장을 두 번 옮기거나 지움 · 옮기고 지움 · 본뜰 장이나 자리 장이 지울 장 · 제자리 옮기기 · 옮길 장을
        다른 항목의 자리로 씀 · 조각의 꼴(문서 없이), 번호가 덱 밖 · 표지가 그 장에 없거나 여러 장에 있다 · 조각이 본뜰 장에 꼭 한 번이
        아니다 · 남은 장의 링크가 지울 장을 가리킨다 · 모든 장을 지운다(문서 안)
      - 멈춤 — 본뜬 장을 지우고 옮긴 장을 거꾸로 되옮겨 restored 로 멈춘다. 지우기는 맨 끝이고 되돌릴 길이 없어, 지우다 멈추면 touched 와
        reached 에 지우던 장을 남긴다
      - applied · already 줄마다 {op: "slides", do: "clone" | "move" | "drop", where} — where 의 장 번호는 다 고친 뒤의 덱 번호다
#>

$SLIDES_LISTS = 'clone', 'move', 'drop'   # slides 의 목록 — 걸음의 차례다

# ── ops — 읽기 · 문서 없이 가리기 ──────────────────────────────────────────────────────────

function Read-SlidesSpec($Raw) {
    <# ops JSON 의 slides → @{ Slides(@{ IsObject; Clone; Move; Drop — 목록마다 항목 @{ Like; Slide; After; Text; Replace } 들, 개체가 아닌 항목은
       $false } — 칸이 없으면 $null) }. 꼴은 Get-SlidesRefusal 이 가린다 #>
    $s = $Raw.slides
    if ($null -eq $s) { return @{ Slides = $null } }
    $spec = @{ IsObject = $s -is [System.Management.Automation.PSCustomObject] }
    foreach ($list in $SLIDES_LISTS) {
        $items = if ($spec.IsObject) { @($s.$list | Where-Object { $null -ne $_ }) } else { @() }
        $spec[$list] = @(foreach ($item in $items) {
            if ($item -isnot [System.Management.Automation.PSCustomObject]) { $false; continue }
            @{ Like = $item.like; Slide = $item.slide; After = $item.after; Text = $item.text; Replace = @($item.replace | Where-Object { $null -ne $_ }) }
        })
    }
    return @{ Slides = $spec }
}

function Get-SlidesRefusal($Ops, [string]$Kind) {
    <# 장 짜임(``Ops.Slides`` — Read-SlidesSpec)을 문서 없이 가린 못 할 까닭(글자) — 없으면 $null. 꼴 · 번호 · 표지 · 항목 사이의 부딪침 · 본뜬
       장에 입힐 조각의 꼴을 본다 #>
    $spec = $Ops.Slides
    if (-not $spec.IsObject) { return 'slides 는 {"clone": […], "move": […], "drop": […]} 개체다' }
    if (-not ($spec.Clone.Count + $spec.Move.Count + $spec.Drop.Count)) { return 'slides 에 clone · move · drop 항목을 하나는 준다' }
    $fields = @{ clone = @(@('Like', 1), @('After', 0)); move = @(@('Slide', 1), @('After', 0)); drop = @(, @('Slide', 1)) }
    foreach ($list in $SLIDES_LISTS) {
        foreach ($item in $spec[$list]) {
            if ($item -isnot [hashtable]) { return "slides 의 $list 는 항목마다 개체다" }
            foreach ($field in $fields[$list]) {
                if (-not (Test-OpsNumber $item[$field[0]] $field[1])) { return "slides 의 $list 항목의 $($field[0].ToLowerInvariant()) 는 $($field[1]) 부터의 장 번호다" }
            }
            if ($item.Text -isnot [string] -or -not $item.Text.Trim()) { return "slides 의 $list 항목마다 text(그 장에만 나오는 글 조각)를 준다 — 번호가 밀렸으면 다른 장을 건드리기 전에 멈추는 표지다" }
            if ($item.Text -match $PIECE_LINE_BREAK) { return "slides 의 text 「$($item.Text)」 에 줄바꿈이 들었다 — 한 문단 안의 조각을 준다" }
        }
    }
    foreach ($item in $spec.Clone) {
        if ($item.Replace.Count) { $why = Get-PieceShapeRefusal $item.Replace $Kind; if ($why) { return "본뜰 장 $($item.Like) 의 replace: $why" } }
    }
    $drops = @($spec.Drop | ForEach-Object { [int]$_.Slide })
    $moves = @($spec.Move | ForEach-Object { [int]$_.Slide })
    foreach ($n in $drops | Group-Object | Where-Object { $_.Count -gt 1 }) { return "장 $($n.Name) 을 두 번 지운다" }
    foreach ($n in $moves | Group-Object | Where-Object { $_.Count -gt 1 }) { return "장 $($n.Name) 을 두 번 옮긴다 — 한 번에 갈 자리를 준다" }
    foreach ($n in $moves) { if ($drops -contains $n) { return "장 $n 을 옮기고 지운다 — 하나만 준다" } }
    foreach ($item in $spec.Clone) {
        if ($drops -contains [int]$item.Like) { return "본뜰 장 $($item.Like) 이 지울 장이다" }
        if ($drops -contains [int]$item.After) { return "자리 장 $($item.After) 이 지울 장이다 — 남는 장 뒤를 after 로 준다" }
    }
    foreach ($item in $spec.Move) {
        if ($drops -contains [int]$item.After) { return "자리 장 $($item.After) 이 지울 장이다 — 남는 장 뒤를 after 로 준다" }
        if ([int]$item.After -eq [int]$item.Slide -or [int]$item.After -eq [int]$item.Slide - 1) { return "장 $($item.Slide) 을 장 $($item.After) 뒤로 옮기면 제자리다" }
    }
    # 옮길 장을 다른 항목의 자리로 쓰면 그 자리가 옮기기 전인지 뒤인지 갈린다
    $anchors = @(@($spec.Clone) + @($spec.Move) | ForEach-Object { [int]$_.After })
    foreach ($n in $moves) { if ($anchors -contains $n) { return "장 $n 을 옮기면서 다른 항목의 자리(after)로 쓴다 — 따로 부른다" } }
    return $null
}

# ── 계획 — 번호를 장 ID 의 차례로 흉내 낸다 ─────────────────────────────────────────────────

function Get-SlidesPlan([int]$Count, $Spec) {
    <# 장 ``Count`` 개 덱에 장 짜임(``Spec``)을 입힌 차례를 흉내 낸다 — 장은 「s 번호」, 본뜬 장은 「c 차례」 표지로 센다. 같은 자리 뒤에 서는 것은
       걸음 차례(본뜨기 목록 → 옮기기 목록)로 줄 선다. 내는 것: @{ Steps(@{ Do; Item(목록 안 차례 · 0 부터); Token; Like; To(그 걸음 뒤의 자리 ·
       1 부터) } 들 — 본뜨기 · 옮기기 · 지우기 차례); PreDrop(지우기 전의 표지 차례); Final(다 고친 뒤의 표지 차례) }. 셈 #>
    $list = New-Object System.Collections.Generic.List[string]
    for ($i = 1; $i -le $Count; $i++) { $list.Add("s$i") }
    $last = @{}
    $place = {
        param([string]$Token, [int]$After)
        $at = if ($last.ContainsKey($After)) { $list.IndexOf($last[$After]) + 1 } elseif ($After -eq 0) { 0 } else { $list.IndexOf("s$After") + 1 }
        $list.Insert($at, $Token)
        $last[$After] = $Token
        return $at + 1
    }
    $steps = New-Object System.Collections.ArrayList
    for ($k = 0; $k -lt $Spec.Clone.Count; $k++) {
        $item = $Spec.Clone[$k]
        $to = & $place "c$k" ([int]$item.After)
        [void]$steps.Add(@{ Do = 'clone'; Item = $k; Token = "c$k"; Like = "s$($item.Like)"; To = $to })
    }
    for ($k = 0; $k -lt $Spec.Move.Count; $k++) {
        $item = $Spec.Move[$k]
        [void]$list.Remove("s$($item.Slide)")
        $to = & $place "s$($item.Slide)" ([int]$item.After)
        [void]$steps.Add(@{ Do = 'move'; Item = $k; Token = "s$($item.Slide)"; To = $to })
    }
    $preDrop = @($list)
    for ($k = 0; $k -lt $Spec.Drop.Count; $k++) {
        [void]$list.Remove("s$($Spec.Drop[$k].Slide)")
        [void]$steps.Add(@{ Do = 'drop'; Item = $k; Token = "s$($Spec.Drop[$k].Slide)" })
    }
    return @{ Steps = $steps; PreDrop = $preDrop; Final = @($list) }
}

# ── 본뜬 장의 글 ────────────────────────────────────────────────

function Get-ClonePieces($Spots, $Texts, $Replace, [int]$Like) {
    <# 본뜰 장의 글 자리(``Spots`` · ``Texts``)에서 replace 의 조각마다 꼭 한 자리 — @{ Index(자리 차례); Hit; Old; New } 들, 못 입히면 그
       까닭(글자). 조각 바꾸기의 자리 규칙(Find-Pieces · Get-SharedSpotRefusal)을 그대로 쓴다 — 다만 본뜬 장은 새 장이라 새 글 안에만 든
       조각은 「이미 든 것」이 아니라 바꿀 것이 없는 조각이다 #>
    $plan = Find-Pieces $Spots $Replace $Texts
    if ($plan -is [string]) { return "본뜰 장 $Like 의 replace: $plan" }
    $inNew = @($plan | Where-Object { $_.Already } | Select-Object -First 1)
    if ($inNew.Count) { return "본뜰 장 $Like 에서 「$($inNew[0].Old)」 은 새 글 「$($inNew[0].New)」 안에만 있다 — 본뜬 장에 바꿀 것이 없다" }
    $why = Get-SharedSpotRefusal $plan
    if ($why) { return "본뜰 장 $Like 의 replace: $why" }
    $spotList = @($Spots)
    return , @(foreach ($step in $plan) { @{ Index = [array]::IndexOf($spotList, $step.Spot); Hit = $step.Hit; Old = $step.Old; New = $step.New } })
}

function Get-CloneTexts($Texts, $Pieces) {
    <# 본뜰 장의 글 열(``Texts``)에 조각(``Pieces`` — Get-ClonePieces)을 입힌 글 열 — 본뜬 장이 들어야 할 글이다. 셈 #>
    $out = @($Texts)
    foreach ($p in $Pieces) {
        $t = $out[$p.Index]
        $out[$p.Index] = $t.Substring(0, $p.Hit.Index) + (ConvertTo-WrittenText $p.New) + $t.Substring($p.Hit.Index + $p.Hit.Length)
    }
    return , $out
}

function Test-SameTexts($A, $B) {
    <# 두 글 열이 같은가(차례 · 대소문자까지). 셈 #>
    if (@($A).Count -ne @($B).Count) { return $false }
    for ($i = 0; $i -lt @($A).Count; $i++) { if ([string]@($A)[$i] -cne [string]@($B)[$i]) { return $false } }
    return $true
}

function Get-StepWhere($Spec, $Plan, $Step) {
    <# 걸음 하나의 자리 글 — 장 번호는 다 고친 뒤의 덱 번호(``Plan.Final``)다. 셈 #>
    $at = [array]::IndexOf(@($Plan.Final), $Step.Token) + 1
    switch ($Step.Do) {
        'clone' { $item = $Spec.Clone[$Step.Item]; return "장 $at(장 $($item.Like) 「$($item.Text)」 을 본떴다 · 조각 $($item.Replace.Count) 곳)" }
        'move'  { $item = $Spec.Move[$Step.Item]; return "장 $($item.Slide) 「$($item.Text)」 → 장 $at" }
        'drop'  { $item = $Spec.Drop[$Step.Item]; return "장 $($item.Slide) 「$($item.Text)」 지움" }
    }
}

function Test-SlidesDone($Deck, $Spec) {
    <# 덱(``Deck`` — Read-DeckSpots)이 이 부름을 다 입은 판인가 — 그렇다면 걸음마다 @{ op; do; where } 들, 아니면 $null(지우기만 든 부름도). 옛 장 수를 지금 장 수에서
       거꾸로 셈해 계획을 흉내 내고(Get-SlidesPlan), 지운 장의 표지는 어느 장에도 없고 · 옮긴 장의 표지는 그 끝 자리에만 있고 · 본뜰 장의
       표지가 그 끝 자리에 있으며 본뜬 장의 글이 본뜰 장에 조각을 입힌 글과 같아야 한다. 문서를 안 건드린다 #>
    # 지우기만 든 부름은 끝 판을 가릴 수 없다 — 표지가 어느 장에도 없는 것은 앞 부름이 지웠어도 표지를 잘못 줬어도 같다
    if (-not ($Spec.Clone.Count + $Spec.Move.Count)) { return $null }
    $count = $Deck.Texts.Count - $Spec.Clone.Count + $Spec.Drop.Count
    if ($count -lt 1) { return $null }
    $numbers = @($Spec.Clone | ForEach-Object { $_.Like; $_.After }) + @($Spec.Move | ForEach-Object { $_.Slide; $_.After }) + @($Spec.Drop | ForEach-Object { $_.Slide })
    if (@($numbers | Where-Object { [int]$_ -gt $count }).Count) { return $null }
    $plan = Get-SlidesPlan $count $Spec
    $final = @($plan.Final)
    foreach ($step in $plan.Steps) {
        $at = [array]::IndexOf($final, $step.Token) + 1
        switch ($step.Do) {
            'drop' { if (@(Find-GuardSlides $Deck.Texts $Spec.Drop[$step.Item].Text).Count) { return $null } }
            'move' {
                # 옮긴 장을 본뜬 장도 그 표지를 든다 — 옮긴 장의 끝 자리 밖에는 그 장을 본뜬 장의 자리만 허락한다
                $copies = @($plan.Steps | Where-Object { $_.Do -eq 'clone' -and $_.Like -eq $step.Token } | ForEach-Object { [array]::IndexOf($final, $_.Token) + 1 })
                $on = @(Find-GuardSlides $Deck.Texts $Spec.Move[$step.Item].Text)
                if ($on -notcontains $at -or @($on | Where-Object { $_ -ne $at -and $copies -notcontains $_ }).Count) { return $null }
            }
            'clone' {
                $item = $Spec.Clone[$step.Item]
                $like = [array]::IndexOf($final, $step.Like) + 1
                if (@(Find-GuardSlides $Deck.Texts $item.Text) -notcontains $like) { return $null }
                $pieces = Get-ClonePieces $Deck.Spots[$like - 1] $Deck.Texts[$like - 1] $item.Replace $like
                if ($pieces -is [string]) { return $null }
                if (-not (Test-SameTexts $Deck.Texts[$at - 1] (Get-CloneTexts $Deck.Texts[$like - 1] $pieces))) { return $null }
            }
        }
    }
    return @(foreach ($step in $plan.Steps) { @{ op = 'slides'; do = $step.Do; where = (Get-StepWhere $Spec $plan $step) } })
}

function Get-SlidesGuardRefusal($Deck, $Spec) {
    <# 이 부름의 번호가 지금 덱에 맞나 — 번호가 덱 밖이거나 표지가 그 장에만 나오지 않으면 그 까닭(글자), 맞으면 $null. 반쯤 고친 판 · 낡은 읽기를
       여기서 거른다 — 지울 장의 표지가 어느 장에도 없으면 다른 장을 지우지 않고 그렇게 말한다. 문서를 안 건드린다 #>
    $count = $Deck.Texts.Count
    $bad = @()
    foreach ($list in $SLIDES_LISTS) {
        foreach ($item in $Spec[$list]) {
            $n = if ($list -eq 'clone') { [int]$item.Like } else { [int]$item.Slide }
            if ($n -gt $count) { return ($PICK_OUTSIDE -f '장', $n, $count) }
            if ([int]$item.After -gt $count) { return ($PICK_OUTSIDE -f '장', $item.After, $count) }
            $on = @(Find-GuardSlides $Deck.Texts $item.Text)
            if ($on.Count -eq 1 -and $on[0] -eq $n) { continue }
            $bad += if (-not $on.Count -and $list -eq 'drop') { "지울 장 $n 의 「$($item.Text)」 가 어느 장에도 없다(앞 부름이 지웠으면 그 장은 이미 없다 — 다른 장은 안 지운다)" }
                    else { Get-GuardMiss $on $n $item.Text }
        }
    }
    if (-not $bad.Count) { return $null }
    return "번호가 덱과 안 맞는다 — $($bad -join ' · '). 아무것도 안 고쳤다. 덱이 앞 부름이 반쯤 고친 판이거나 읽은 번호가 낡았다 — " +
           '남은 항목만 다시 부르지 말고 덱을 다시 읽어 지금 번호로 부른다(창에 반쯤 고친 판이 떠 있으면 사람이 창을 보고 되돌린다)'
}

function Get-DropLinkRefusal($Document, $Spec, $Ids) {
    <# 남는 장의 링크(Hyperlinks — 장 안 이동은 SubAddress 가 「장 ID,번호,제목」)가 지울 장을 가리키면 그 까닭(글자), 아니면 $null. ``Ids`` 는 장
       차례대로 장 ID. 문서를 안 건드린다 #>
    $drops = @{}
    foreach ($item in $Spec.Drop) { $drops[[int]$Ids[[int]$item.Slide - 1]] = $item }
    foreach ($slide in $Document.Slides) {
        if ($drops.ContainsKey([int]$slide.SlideID)) { continue }
        foreach ($link in $slide.Hyperlinks) {
            $sub = ''
            try { $sub = [string]$link.SubAddress } catch { }
            if ($sub -match '^(\d+),' -and $drops.ContainsKey([int]$Matches[1])) {
                $item = $drops[[int]$Matches[1]]
                return "장 $($slide.SlideIndex) 의 링크가 지울 장 $($item.Slide) 「$($item.Text)」 을 가리킨다 — 지우면 링크가 끊긴다. 사람이 링크를 고친 뒤 다시 부른다"
            }
        }
    }
    return $null
}

# ── 손 ──────────────────────────────────────────────────────────────────────────────────

function Invoke-Slides($Application, $Document, $Ops, $Run) {
    <# 바꿀 것 표의 손(계약은 putback-ops.ps1 머리) — 다 입은 판인가(Test-SlidesDone) · 번호와 표지(Get-SlidesGuardRefusal) · 모든 장 지우기 ·
       본뜬 장에 입힐 조각(Get-ClonePieces) · 지울 장을 가리키는 링크(Get-DropLinkRefusal)를 다 가린 뒤에야 번호를 장 ID 로 묶어 계획대로
       입힌다(Invoke-SlidesPlan) #>
    $spec = $Ops.Slides
    $deck = Read-DeckSpots $Document
    $done = Test-SlidesDone $deck $spec
    if ($done) {
        $Run.Already.AddRange(@($done))
        return (Format-AlreadyWhy (@($done | ForEach-Object { $_.where }) -join ' · ') @() '')
    }
    $why = Get-SlidesGuardRefusal $deck $spec
    if ($why) { return $why }
    $count = $deck.Texts.Count
    if ($spec.Drop.Count -ge $count + $spec.Clone.Count) { return "덱의 장 $count 장을 다 지운다 — 장이 하나는 남아야 한다" }
    $pieces = New-Object System.Collections.ArrayList
    foreach ($item in $spec.Clone) {
        $like = [int]$item.Like
        $script:UnseenSpots = $deck.Unseen[$like - 1]   # 「없다」 말에 붙는 못 본 자리는 본뜰 장의 것이다
        $found = Get-ClonePieces $deck.Spots[$like - 1] $deck.Texts[$like - 1] $item.Replace $like
        if ($found -is [string]) { return $found }
        [void]$pieces.Add($found)
    }
    $ids = Get-SlideOrder $Document
    $why = Get-DropLinkRefusal $Document $spec $ids
    if ($why) { return $why }
    Invoke-SlidesPlan $Document $spec (Get-SlidesPlan $count $spec) $ids $deck $pieces $Run
    return ''
}

function Get-SlideTexts($Slide) {
    <# 장 하나의 글 열(Get-SlideSpots 의 차례) #>
    return , @(foreach ($spot in (Get-SlideSpots $Slide '')) { Get-Text $spot })
}

function Add-Clone($Document, $Spec, $Step, $Real, $Deck, $Pieces) {
    <# 본뜨기 한 걸음 — 본뜰 장을 Duplicate 하고(바로 뒤에 선다) 그 ID 를 ``Real`` 에 적은 뒤 계획 자리로 옮기고, 그 새 장의 글 자리에만 조각을
       입힌다. 본뜰 장의 글이 그대로이고 새 장의 글이 본뜰 장에 조각을 입힌 글과 같지 않으면 던진다 #>
    $like = [int]$Spec.Clone[$Step.Item].Like
    $new = $Document.Slides.FindBySlideID($Real[$Step.Like]).Duplicate().Item(1)
    $Real[$Step.Token] = [int]$new.SlideID
    $new.MoveTo($Step.To)
    $spots = Get-SlideSpots $new ''
    if ($spots.Count -ne $Deck.Spots[$like - 1].Count) { throw "본뜬 장의 글 자리 수($($spots.Count))가 본뜰 장 $like 의 것($($Deck.Spots[$like - 1].Count))과 다르다" }
    foreach ($p in $Pieces) { Set-PptPiece $spots[$p.Index] $p.Hit $p.New }
    if (-not (Test-SameTexts (Get-SlideTexts $Document.Slides.FindBySlideID($Real[$Step.Like])) $Deck.Texts[$like - 1])) {
        throw "본뜰 장 $like 의 글이 바뀌었다 — 조각이 본뜬 장 밖에 닿았다"
    }
    if (-not (Test-SameTexts (Get-SlideTexts $new) (Get-CloneTexts $Deck.Texts[$like - 1] $Pieces))) { throw "본뜬 장의 글이 본뜰 장 $like 에 조각을 입힌 글과 다르다" }
}

function Assert-SlidesState($Document, $Spec, $Order, $Real) {
    <# 덱의 장 ID 차례가 계획의 표지 차례(``Order`` — 「s 번호」 · 「c 차례」)와 같고, 옮긴 장 · 본뜰 장의 표지가 그 장에 있나 — 어긋나면 던진다 #>
    $want = @($Order | ForEach-Object { $Real[$_] }) -join ','
    $now = (Get-SlideOrder $Document) -join ','
    if ($now -ne $want) { throw "장 차례가 계획과 다르다(장 ID $now · 계획 $want)" }
    $marked = @($Spec.Move | ForEach-Object { @{ Token = "s$($_.Slide)"; Text = $_.Text } }) + @($Spec.Clone | ForEach-Object { @{ Token = "s$($_.Like)"; Text = $_.Text } })
    foreach ($m in $marked) {
        $texts = Get-SlideTexts $Document.Slides.FindBySlideID($Real[$m.Token])
        if (-not @(Find-GuardSlides (, $texts) $m.Text).Count) { throw "「$($m.Text)」 가 계획한 장에 없다" }
    }
}

function Undo-SlidesSteps($Document, $Did, $Ids) {
    <# 입힌 본뜨기 · 옮기기(``Did`` — @{ Do; Id; From } 들)를 거꾸로 되돌린다 — 옮긴 장은 옛 자리로, 본뜬 장은 지운다. 장 ID 차례가 옛 판(``Ids``)과
       같으면 참 #>
    try {
        for ($i = $Did.Count - 1; $i -ge 0; $i--) {
            $slide = $Document.Slides.FindBySlideID($Did[$i].Id)
            if ($Did[$i].Do -eq 'move') { $slide.MoveTo($Did[$i].From) } else { $slide.Delete() }
        }
        return ((Get-SlideOrder $Document) -join ',') -eq ($Ids -join ',')
    } catch { return $false }
}

function Invoke-SlidesPlan($Document, $Spec, $Plan, $Ids, $Deck, $Pieces, $Run) {
    <# 계획(``Plan`` — Get-SlidesPlan)을 장 ID 로 입힌다 — 본뜨기 · 옮기기 뒤 차례 · 표지를 재고(어긋나거나 멈추면 거꾸로 되돌려 restored 로
       던진다), 지울 장은 표지를 다시 본 뒤 맨 끝에 지운다(되돌릴 길이 없어 지우다 멈추면 touched 로 던진다). 걸음마다 ``Run.Applied`` 에 더하고
       ``Run.State`` 를 세운다. 저장은 안 한다 #>
    $real = @{}
    for ($i = 0; $i -lt $Ids.Count; $i++) { $real["s$($i + 1)"] = $Ids[$i] }
    $did = New-Object System.Collections.ArrayList
    $built = @($Plan.Steps | Where-Object { $_.Do -ne 'drop' })
    $Run.State.window = $WINDOW_TOUCHED
    try {
        foreach ($step in $built) {
            $Run.State.reached = "$(Get-StepWhere $Spec $Plan $step) 하는 중"
            if ($step.Do -eq 'clone') {
                try { Add-Clone $Document $Spec $step $real $Deck $Pieces[$step.Item] }
                finally { if ($real.ContainsKey($step.Token)) { [void]$did.Add(@{ Do = 'clone'; Id = $real[$step.Token] }) } }
            } else {
                $slide = $Document.Slides.FindBySlideID($real[$step.Token])
                [void]$did.Add(@{ Do = 'move'; Id = $real[$step.Token]; From = [int]$slide.SlideIndex })
                $slide.MoveTo($step.To)
            }
        }
        Assert-SlidesState $Document $Spec $Plan.PreDrop $real
    } catch {
        $cause = $_.Exception.Message
        if (Undo-SlidesSteps $Document $did $Ids) { $Run.State.window = $WINDOW_RESTORED; throw "$cause — 본뜬 장 · 옮긴 장을 되돌렸다" }
        throw "$cause — 다 되돌리지 못했다. 창의 덱에 반쯤 고친 장이 든 채다"
    }
    foreach ($step in $built) { [void]$Run.Applied.Add(@{ op = 'slides'; do = $step.Do; where = (Get-StepWhere $Spec $Plan $step) }) }
    foreach ($step in @($Plan.Steps | Where-Object { $_.Do -eq 'drop' })) {
        $item = $Spec.Drop[$step.Item]
        $slide = $Document.Slides.FindBySlideID($real[$step.Token])
        if (-not @(Find-GuardSlides (, (Get-SlideTexts $slide)) $item.Text).Count) { throw "지울 장 $($item.Slide) 에 「$($item.Text)」 가 없다 — 안 지웠다" }
        $Run.State.reached = "$(Get-StepWhere $Spec $Plan $step) 하는 중"
        $slide.Delete()
        [void]$Run.Applied.Add(@{ op = 'slides'; do = 'drop'; where = (Get-StepWhere $Spec $Plan $step) })
    }
    Assert-SlidesState $Document $Spec $Plan.Final $real
}
