<#
    워드 본문의 한 절을 고친다(`body`) — 꼭 한 번 나오는 글 조각의 문단 뒤에 평문 파일을 넣거나, 두 조각 문단 사이를 평문 파일로 갈거나 지운 뒤 목차를 새로 고치고, 조각이 표 안이거나 그 사이에 구역 나눔 · 메모 · 다른 곳이 가리키는 책갈피가 있으면
    손대지 않고 멈춘다. 자리 밖의 본문 · 머리글 · 구역 설정은 그대로 둔다. 함수와 값만 든다. 앞에 실릴 조각: putback-ops.ps1 · putback-base.ps1 · putback-word.ps1 · word-tables.ps1.

    ops — {"body": {"after": 자리 조각, "file": 평문 .docx}} 또는 {"body": {"from": 자리 조각, "to": 자리 조각, "file": 평문 .docx | null}}
      - 자리 조각은 조각 바꾸기의 옛 조각처럼 맞춘다(화면에 보이는 글자 · 빈칸 수는 너그럽게 · 한 문단 안) — 문서 전체(목차 글은
        빼고)에서 꼭 한 번, 본문에, 표 밖이어야 한다. after 는 그 문단 바로 뒤에 넣는다. from · to 는 두 문단 **사이**의 문단(표 포함)을 걷고
        file 이 있으면 그 자리에 넣는다(null 이면 지우기만) — 두 자리 문단은 남는다. 넣는 파일의 그림 · 표 · 꼴은 그대로 들고, 받는 문서의
        쪽 설정 · 머리글은 안 바뀐다. 고친 뒤 목차를 새로 고친다
      - 넣은 뒤 짜임을 잰다 — 표 수가 (걷은 뒤 표 수 + 넣는 파일의 표 수)이고, 넣은 첫 문단이 (파일이 표로 시작하지 않으면) 표 밖이고, 넣은 덩이
        뒤가 원래 뒤따르던 문단이다(넣은 글이 다음 표의 첫 칸에 드는 함정). 어긋나면 되돌리고 멈춘다
      - 다시 부름 — after: 자리 문단 뒤의 글이 넣는 파일의 본문 글로 시작한다. 갈아 끼우기: 두 자리 사이의 글이 넣는 파일의 본문 글이다. 지우기:
        두 자리 사이에 빈 문단뿐이다. 그러면 「이미 들었다」로 거절한다
      - 못 고칠 까닭: after 와 from · to 의 짝 · 조각의 꼴 · 넣는 파일의 꼴(문서 없이), 변경 내용 추적 · 사용자 지정
        실행 취소 기록 중 · 조각이 0 번 · 여러 번 · 본문 밖 · 표 안 · 구역 나눔으로 끝나는 문단 · to 가 from 뒤의 다른 문단이 아니다 · 구간이 구역
        나눔을 건넌다 · 구간에 메모 · 남은 수정 · 구간 안의 책갈피를 구간 밖 필드(REF · PAGEREF · NOTEREF · HYPERLINK — 목차 안 것은 빼고:
        목차는 새로 고칠 때 다시 선다)가 가리킨다 · 넣는 파일이 비었다 · 구역이 둘 넘는다 · 자리 조각을 품는다(문서 안)

    applied · already 의 줄: {"op":"body","where":…,"file":넣는 파일 | null}.
#>

$BODY_FILE_TERMS = @('넣을', '받는다')   # 까닭 글이 넣는 파일을 이르는 말 — (파일 앞, 받는 꼴의 끝)
$BODY_SECTION_END = "`f"               # 구역 나눔으로 끝나는 문단의 끝 글자
$BODY_LINK_FIELD = 88                  # Field.Type — 링크 필드(HYPERLINK · wdFieldHyperlink)
$BODY_REF_TYPES = @(3, 37, 72, $BODY_LINK_FIELD)   # 책갈피를 가리키는 필드 — REF · PAGEREF · NOTEREF · HYPERLINK(wdFieldType)
$BODY_REF_NAME = '^\s*(?:(?:REF|PAGEREF|NOTEREF)\s+)?"?([^\s"\\]+)'   # 필드 글에서 가리키는 책갈피 이름 — REF 는 낱말 없이 이름만으로도 선다
$BODY_LINK_NAME = '\\l\s+"?([^\s"]+)'   # HYPERLINK 필드 글의 문서 안 자리(\l) 이름

# ── ops — 읽기 · 문서 없이 가리기 ──────────────────────────────────────────────────────────

function Read-BodySpec($Raw) {
    <# ops JSON 의 body → @{ Body(@{ Shape(개체였나); After; From; To; File(전체 경로 · 없거나 null 이면 빈 글자); FileGiven(file 열쇠가 있나) } —
       칸이 없으면 $null) } #>
    $b = $Raw.body
    if ($null -eq $b) { return @{ Body = $null } }
    if ($b -isnot [System.Management.Automation.PSCustomObject]) { return @{ Body = @{ Shape = $false } } }
    return @{ Body = @{ Shape = $true; After = $b.after; From = $b.from; To = $b.to; File = (ConvertTo-FullPath $b.file)
                        FileGiven = [bool]$b.PSObject.Properties['file'] } }
}

function Get-BodyRefusal($Ops, [string]$Kind) {
    <# 본문 한 절(``Ops.Body``)을 문서 없이 가린 못 할 까닭(글자) — 없으면 $null. after 하나 · from 과 to 둘의 짝, 조각의 꼴(빈 글 · 줄바꿈 · 워드
       찾기 글자 수 · 두 조각이 같거나 서로 품음), 넣는 파일(넣기 · 갈아 끼우기에 있고 · 비지 않은 · 워드 꼴)을 본다 #>
    $b = $Ops.Body
    if (-not $b.Shape) { return 'body 는 {"after": 자리 조각, "file": 평문 파일} 이나 {"from", "to", "file"} 개체다' }
    $given = @('After', 'From', 'To' | Where-Object { $null -ne $b[$_] })
    $insert = ($given -join ',') -eq 'After'
    if (-not $insert -and ($given -join ',') -ne 'From,To') { return 'body 는 after 하나(그 문단 뒤에 넣기), 또는 from 과 to 둘(그 사이 갈아 끼우기 · 지우기)을 준다' }
    $pieces = @(foreach ($key in $given) { $b[$key] })
    foreach ($p in $pieces) {
        if ($p -isnot [string] -or -not $p.Trim()) { return 'body 의 자리 조각이 비었다 — 본문에 꼭 한 번 나오는 글 조각을 준다' }
        if ($p -match $PIECE_LINE_BREAK) { return "자리 조각 「$p」 에 줄바꿈이 들었다 — 한 문단 안의 조각을 준다" }
        if ($p.Trim().Length -gt $WORD_FIND_MAX) { return "워드는 $WORD_FIND_MAX 자가 넘는 조각을 못 찾는다 — 더 짧은 자리 조각을 준다" }
    }
    if (-not $insert) {
        $from, $to = $b.From.Trim(), $b.To.Trim()
        if ($from.Contains($to) -or $to.Contains($from)) { return "from 「$from」 과 to 「$to」 가 같거나 한쪽이 다른 쪽을 품는다 — 서로 다른 두 문단의 조각을 준다" }
    }
    if ($insert -and -not $b.File) { return 'after 에 넣을 평문 파일(file)을 준다' }
    if (-not $insert -and -not $b.FileGiven) { return 'from · to 사이에 넣을 평문 파일(file)을 준다 — 사이를 지우기만 하려면 file 을 null 로 준다' }
    if ($b.File) { return (Get-PlainFileRefusal @($b.File) $BODY_FILE_TERMS $Kind) }
    return $null
}

# ── 자리 — 조각 문단 · 구간 · 넣는 파일 ────────────────────────────────────────────────────────

function Find-BodyAnchor($Spots, $Texts, [string]$Piece) {
    <# 자리 조각이 든 문단 — @{ Para(그 문단 범위); Piece }, 못 쓰는 자리면 그 까닭(글자). 조각이 꼭 한 번(목차 글 밖) · 본문 · 표 밖 · 구역
       나눔으로 안 끝나는 문단이어야 한다. 문서를 안 건드린다 #>
    $found = Find-PieceSpots -Spots $Spots -Texts $Texts -Old $Piece -New ''
    $hits = @($found.Hits)
    if (-not $hits.Count) {
        $unseen = if ($script:UnseenSpots) { " — 글을 못 읽은 자리 $($script:UnseenSpots) 곳은 못 봤다" } else { '' }
        return "자리 조각 「$Piece」 이 문서 글자에 없다$unseen — 화면에 보이는 글자 그대로, 한 문단 안의 조각을 준다(목차 글은 안 센다)"
    }
    if ($hits.Count -gt 1) {
        $where = (@($hits | ForEach-Object { $_.Spot.Where }) | Select-Object -Unique) -join ' · '
        return "자리 조각 「$Piece」 이 문서에 $($hits.Count) 번 나온다($where) — 앞뒤 글을 더 붙여 한 번만 나오는 조각을 준다"
    }
    $spot = $hits[0].Spot
    if ($spot.Where -ne $STORY_WORD[$WD_MAIN_STORY]) { return "자리 조각 「$Piece」 이 본문 밖($($spot.Where))에 있다 — 본문 문단의 조각을 준다" }
    $range = Find-WordHit $spot $hits[0].Hit
    if ([bool]$range.Information($WD_WITHIN_TABLE)) { return "자리 조각 「$Piece」 이 표 안에 있다 — 표 밖 문단의 조각을 준다(표 칸은 cell · rows 로 고친다)" }
    $para = $range.Paragraphs.Item(1).Range
    if (([string]$para.Text).EndsWith($BODY_SECTION_END)) { return "자리 조각 「$Piece」 의 문단이 구역 나눔으로 끝난다 — 그 앞뒤 문단의 조각을 준다" }
    return @{ Para = $para; Piece = $Piece }
}

function Read-BodySource($Application, [string]$File, $Pieces) {
    <# 넣는 파일을 임시 사본으로 한 번 열어 @{ Text(본문 글 — Get-BodyText); Tables; Paragraphs; Pictures; Table(표로 시작하나) } 을 낸다, 못 넣는
       파일이면 그 까닭(글자) — 비었다 · 구역이 둘 넘는다(구역 나눔이 받는 문서에 든다) · 자리 조각(``Pieces``)을 품는다(넣은 뒤 그 조각이 두 번
       나와 다시 부름이 자리를 못 가린다 · 걷은 자리 문단이 넣은 글에서 되풀이된다) #>
    $label = Get-FileLabel $BODY_FILE_TERMS[0] $File
    $source = Open-SourceCopy $Application $File
    try {
        $book = $source.Book
        $read = @{ Text = (Get-BodyText $book); Tables = [int]$book.Tables.Count; Paragraphs = [int]$book.Paragraphs.Count
                   Pictures = [int]$book.InlineShapes.Count; Table = [bool]$book.Paragraphs.Item(1).Range.Information($WD_WITHIN_TABLE)
                   Sections = [int]$book.Sections.Count }
    } finally { Close-SourceCopy $source }
    if (-not $read.Text -and -not $read.Tables -and -not $read.Pictures) { return "$label 의 본문이 비었다 — 지우기만 하려면 from · to 에 file 을 null 로 준다" }
    if ($read.Sections -gt 1) { return "$label 에 구역이 $($read.Sections) 개다 — 구역 나눔이 받는 문서의 쪽 설정을 가른다. 구역 하나짜리 파일을 준다" }
    foreach ($p in $Pieces) {
        if ($read.Text -match (Get-Pattern $p)) { return "$label 이 자리 조각 「$p」 을 품는다 — 자리 문단은 남으니 넣는 파일에서 그 문단을 빼고 준다" }
    }
    return $read
}

function Get-BodyRangeRefusal($Document, $Plan) {
    <# 걷을 구간(``Plan.Between`` — 두 자리 문단 사이)의 못 할 까닭(글자) — 없으면 $null. 두 자리가 다른 구역에 있다(구간이 구역 나눔을 건넌다 —
       구간 끝이 다음 구역의 시작이면 구간 범위의 구역 수로는 안 보인다) · 메모 · 남은 수정 · 구간 밖 필드가 가리키는 책갈피(Find-BodyCrossRefs).
       빈 구간은 그 밖에 볼 것이 없다. 문서를 안 건드린다 #>
    $Between = $Plan.Between
    if ([int]$Plan.From.Para.Sections.Item(1).Index -ne [int]$Plan.To.Para.Sections.Item(1).Index) { return '두 자리 사이에 구역 나눔이 있다 — 걷으면 구역(쪽 설정 · 머리글)이 합쳐진다. 구역 안의 두 문단을 준다' }
    if ([int]$Between.End -le [int]$Between.Start) { return $null }
    if ([int]$Between.Comments.Count) { return "두 자리 사이에 메모 $($Between.Comments.Count) 개가 있다 — 걷으면 함께 사라진다. 사람이 메모를 정리한 뒤 다시 부른다" }
    if ([int]$Between.Revisions.Count) { return '두 자리 사이에 남은 수정(변경 내용 추적)이 있다 — 사람이 받아들이거나 거부한 뒤 다시 부른다' }
    $refs = @(Find-BodyCrossRefs $Document $Between)
    if ($refs.Count) {
        return "두 자리 사이의 책갈피를 구간 밖 필드가 가리킨다($(Format-ShownList $refs '곳')) — 걷으면 그 참조가 다음 갱신에 「책갈피가 정의되어 있지 않습니다」로 깨진다. 사람이 참조를 고친 뒤 다시 부른다"
    }
    return $null
}

function Find-BodyCrossRefs($Document, $Between) {
    <# 구간 안에 통째로 든 책갈피(숨은 것까지)를 가리키는 구간 밖 필드마다 「「필드 글」」 — 모든 이야기(본문 · 머리글 · 바닥글 · 각주 · 글상자)의
       필드를 본다. 목차 안 필드는 뺀다 — 목차를 새로 고치면 다시 선다. 숨은 책갈피 보기는 문서 설정이라 읽은 뒤 되돌린다 #>
    $from, $to = [int]$Between.Start, [int]$Between.End
    $shown = [bool]$Document.Bookmarks.ShowHidden
    try {
        $Document.Bookmarks.ShowHidden = $true
        $inside = @(foreach ($b in @($Document.Bookmarks)) { if ([int]$b.Range.Start -ge $from -and [int]$b.Range.End -le $to) { [string]$b.Name } })
    } finally { $Document.Bookmarks.ShowHidden = $shown }
    if (-not $inside.Count) { return }
    $tocs = @(Get-WordContentsSpans $Document)
    foreach ($f in @(Get-WordStoryFields $Document)) {
        if ($BODY_REF_TYPES -notcontains [int]$f.Type) { continue }
        $at = [int]$f.Code.Start
        if ([int]$f.Code.StoryType -eq $WD_MAIN_STORY) {
            if ($at -ge $from -and $at -lt $to) { continue }
            if (@($tocs | Where-Object { $at -ge $_.Start -and $at -lt $_.End }).Count) { continue }
        }
        $code = ([string]$f.Code.Text).Trim()
        $m = [regex]::Match($code, $(if ([int]$f.Type -eq $BODY_LINK_FIELD) { $BODY_LINK_NAME } else { $BODY_REF_NAME }), 'IgnoreCase')
        if ($m.Success -and $inside -contains $m.Groups[1].Value) { "「$code」" }
    }
}

function Get-WordStoryFields($Document) {
    <# 문서의 모든 이야기(본문 · 머리글 · 바닥글 · 각주 · 글상자)의 필드 — Document.Fields 는 본문만 든다 #>
    foreach ($s in @(Get-WordStoryRanges $Document)) { foreach ($f in @($s.Fields)) { $f } }
}

function Test-BodyIn($Document, $Plan, $Source) {
    <# 앞 부름이 이미 고친 판인가 — after: 자리 문단 뒤의 글이 넣는 파일의 본문 글로 시작한다. 갈아 끼우기: 두 자리 사이의 글(끝 문단 끝을 걷은
       것)이 넣는 파일의 본문 글이다. 지우기: 두 자리 사이에 빈 문단 · 빈칸뿐이다. 문서를 안 건드린다 #>
    if ($null -ne $Source -and -not $Source.Text) { return $false }   # 글 없는 파일(그림만)은 글로 못 가린다
    if (-not $Plan.To) {
        $tail = [string]$Document.Range([int]$Plan.From.Para.End, [int]$Document.Content.End).Text
        return $tail.StartsWith($Source.Text, [StringComparison]::Ordinal)
    }
    $between = ([string]$Plan.Between.Text).TrimEnd($WORD_BODY_TRIM)
    if ($null -eq $Source) { return -not ($between -replace '\s', '') }
    return $between -ceq $Source.Text
}

function Remove-BodyRange($Document, $Plan) {
    <# 두 자리 문단 사이를 걷는다. ⚠ 구간이 표와 꼭 같으면 워드는 칸의 글만 비우고 표 틀을 둔다 — 남은 표는 표째 지우고, 그래도 남으면 던진다 #>
    [void]$Plan.Between.Delete()
    $rest = $Document.Range([int]$Plan.From.Para.End, [int]$Plan.To.Para.Start)
    for ($i = [int]$rest.Tables.Count; $i -ge 1; $i--) { [void]$rest.Tables.Item($i).Delete() }
    $left = [int]$Document.Range([int]$Plan.From.Para.End, [int]$Plan.To.Para.Start).Tables.Count
    if ($left) { throw "두 자리 사이의 표 $left 개를 못 걷었다" }
}

function Add-BodyFile($Document, $Anchor, [string]$File, $Source) {
    <# 자리 문단(``Anchor`` — 범위) 바로 뒤에 넣는 파일을 들이고 짜임을 잰다 — 자리 문단의 끝 표지 바로 앞에서 문단을 갈라 그 사이에 파일을
       넣고, 남은 빈 문단(자리 문단의 옛 끝 표지)을 걷는다. 자리 문단 끝에 바로 넣으면 뒤따르는 표의 첫 칸에 든다. 잰 짜임(표 수 · 넣은 첫
       문단이 표 밖인가 · 넣은 덩이 뒤가 원래 뒤 문단인가 · 자리 문단 글)이 어긋나면 던진다 #>
    $start, $end = [int]$Anchor.Start, [int]$Anchor.End
    $anchorText = [string]$Document.Range($start, $end).Text
    $last = $end -ge [int]$Document.Content.End
    $next = if ($last) { $null } else { $Document.Range($end, $end).Paragraphs.Item(1).Range }
    $nextFacts = if ($last) { '' } else { "$([bool]$next.Information($WD_WITHIN_TABLE))`t$([string]$next.Text)" }
    $tables = [int]$Document.Tables.Count
    $at = $end - 1
    $Document.Range($at, $at).InsertParagraphAfter()
    $before = [int]$Document.Content.End
    $Document.Range($at + 1, $at + 1).InsertFile($File)
    $grew = [int]$Document.Content.End - $before
    $helper = $Document.Range($at + 1 + $grew, $at + 1 + $grew).Paragraphs.Item(1).Range
    if ([string]$helper.Text -ne "`r") { throw "넣은 뒤 남는 빈 문단이 그 자리에 없다(「$(([string]$helper.Text).Trim())」)" }
    [void]$helper.Delete()
    $bad = @()
    if ([int]$Document.Tables.Count -ne $tables + $Source.Tables) { $bad += "표 수 $($Document.Tables.Count)(바란 수 $($tables + $Source.Tables))" }
    if ([bool]$Document.Range($at + 1, $at + 1).Information($WD_WITHIN_TABLE) -ne $Source.Table) { $bad += '넣은 첫 문단의 표 안 · 밖' }
    if (-not $last) {
        $after = $Document.Range($at + 1 + $grew, $at + 1 + $grew).Paragraphs.Item(1).Range
        if ("$([bool]$after.Information($WD_WITHIN_TABLE))`t$([string]$after.Text)" -cne $nextFacts) { $bad += '넣은 덩이 뒤가 원래 뒤 문단이 아니다' }
    }
    if ([string]$Document.Range($start, $at + 1).Text -cne $anchorText) { $bad += '자리 문단의 글' }
    if ($bad.Count) { throw "넣은 짜임이 어긋났다 — $($bad -join ' · ')" }
}

# ── 손 ──────────────────────────────────────────────────────────────────────────────────

function Invoke-Body($Application, $Document, $Ops, $Run) {
    <# 바꿀 것 표의 손(계약은 putback-ops.ps1 머리) — 자리(Get-BodyPlan)와 넣는 파일(Read-BodySource)을 가리고 이미 들었나(Test-BodyIn)를 본
       뒤, 한 실행 취소 묶음 안에서 구간을 걷고 파일을 넣고(Add-BodyFile) 목차를 새로 고친다. 고친 것 한 줄을 ``Run.Applied`` 에, 이미 든 판이면
       ``Run.Already`` 에 더한다 #>
    $why = Get-WordEditRefusal $Application $Document
    if ($why) { return $why }
    $body = $Ops.Body
    $plan = Get-BodyPlan $Document $body
    if ($plan -is [string]) { return $plan }
    $source = $null
    if ($body.File) {
        $source = Read-BodySource $Application $body.File @($body.After, $body.From, $body.To | Where-Object { $_ })
        if ($source -is [string]) { return $source }
    }
    $file = if ($body.File) { $body.File } else { $null }
    if (Test-BodyIn $Document $plan $source) { return (Add-HandAnswer $Run 'body' (New-AlreadyAnswer @{ op = 'body'; where = $plan.Where; file = $file } $plan.Where)) }
    if ($plan.To) { $why = Get-BodyRangeRefusal $Document $plan; if ($why) { return $why } }
    $shot = Get-WordSnapshot $Document
    $Run.State.window = $WINDOW_TOUCHED
    $Run.State.reached = "$($plan.Where) 을 고치는 중"
    $taken = if ($plan.To) { [int]$plan.Between.Paragraphs.Count * [int]($plan.Between.End -gt $plan.Between.Start) } else { 0 }
    Invoke-WordRecord $Application $Document '본문 한 절' $shot $Run.State {
        if ($plan.To -and [int]$plan.Between.End -gt [int]$plan.Between.Start) { Remove-BodyRange $Document $plan }
        if ($source) { Add-BodyFile $Document $plan.From.Para $file $source }
        Update-WordContents $Document
    }
    $put = if ($source) { "문단 $($source.Paragraphs) 개 · 표 $($source.Tables) 개$(if ($source.Pictures) { " · 그림 $($source.Pictures) 개" })" } else { '' }
    $where = if (-not $plan.To) { "$($plan.Where) — $put" } elseif ($source) { "$($plan.Where) — 문단 $taken 개를 걷고 $put" } else { "$($plan.Where) 문단 $taken 개를 걷었다" }
    return (Add-HandAnswer $Run 'body' @{ Where = $where } @{ file = $file })
}

function Get-BodyPlan($Document, $Body) {
    <# 본문 한 절의 자리 — @{ From(자리 문단 — after 면 그것); To(갈아 끼우기 · 지우기의 끝 자리 · 넣기면 $null); Between(두 자리 사이 범위);
       Where }, 못 할 까닭이 있으면 그 글자. 문서를 안 건드린다 #>
    $spots = Get-WordSpots $Document
    $texts = @(foreach ($spot in $spots) { Get-Text $spot })
    $first = if ($Body.After) { $Body.After } else { $Body.From }
    $from = Find-BodyAnchor $spots $texts ([string]$first).Trim()
    if ($from -is [string]) { return $from }
    if ($Body.After) { return @{ From = $from; To = $null; Between = $null; Where = "「$($from.Piece)」 문단 뒤" } }
    $to = Find-BodyAnchor $spots $texts ([string]$Body.To).Trim()
    if ($to -is [string]) { return $to }
    if ([int]$to.Para.Start -lt [int]$from.Para.End) { return "to 「$($to.Piece)」 가 from 「$($from.Piece)」 뒤의 다른 문단이 아니다 — 앞 문단을 from, 뒤 문단을 to 로 준다" }
    return @{ From = $from; To = $to; Between = $Document.Range([int]$from.Para.End, [int]$to.Para.Start)
              Where = "「$($from.Piece)」 와 「$($to.Piece)」 사이" }
}
