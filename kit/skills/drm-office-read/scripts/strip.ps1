<#
    drm-office-read 의 벗기기 — 열린 앱에서 감긴 문서를 메모리로 받아 공식 안내가 읽는 평문 파일(.docx · .xlsx · .pptx)로 짓고, 워드 · 엑셀은
    그 파일에서 읽을 글도 짓는다. 저장하지 않는다 — 오피스로 저장한 파일은 다시 감기고 워드 저장은 매달린다. 메모리의 문 셋: 워드 · PDF 는
    WordOpenXML 속성(Flat OPC — 쪽 고름이면 그 쪽 범위의 것), 덱은 장째 복사한 클립보드의 발표 패키지, 엑셀은 시트마다 고른 창의 Formula ·
    Value2 격자와 Value(11) 를 받아 짓는 손(plain_build.py)이 짓는다. 큰 시트에서 받을 창은 받기 전에 엑셀에게 정한다(시트 창 짓기).
    바깥은 열린 앱 하나와 짓는 손(파이썬)이다. 실어도 아무것도 안 돈다. 싣개 office-read.ps1 이 싣는다.
#>

function Save-PlainFile {
    <# 파일 하나를 그 앱의 벗기는 손으로 보내 평문 파일을 임시 자리에 짓는다 — 차례만 엮는다. 받는 것: -App -AppName -LiteralPath
       [-Mode 부름의 갈래 — Plain(벗기기만) · Text(읽을 글도) · Outline(구조 한 장 — 엑셀)] [-Picks 고름(Get-ReadPicks) — 없으면 통째].
       내는 것: 앱의 손이 낸 것에 Files(지은 평문 파일마다 @{ Path; Tag — 쪽 고름의 「.p<쪽>」 꼬리 · 아니면 빈 글 }) · Ext · TempDir(지은
       임시 자리 — 놓지 않을 판은 부르는 쪽이 Remove-PlainTemp 로 걷는다)를 더한 것 —
       워드 @{ Text; Converted; Empty; Pages; Visual } · 엑셀 @{ Text; Sheets; Dropped; ChartSheets; Partial; Count } · 덱 @{ Slides }.
       못 지으면 던진다(짓는 손의 끝 줄 · 클립보드 · 꼴 까닭) #>
    param($App, [string]$AppName, [string]$LiteralPath, [string]$Mode = 'Plain', $Picks = @{ Sheets = @(); Ranges = @(); Pages = @(); MaxCells = $XL_CELLS_NO_LIMIT })
    $plain = New-PlainBuildPath -LiteralPath $LiteralPath -Ext $PLAIN_EXT[$AppName]
    try {
        switch ($AppName) {
            'Word'  { $got = Save-PlainWord -App $App -LiteralPath $LiteralPath -Plain $plain -Mode $Mode -Pages $Picks.Pages -Tables @($Picks.Tables | Where-Object { $_ }) }
            'Excel' { $got = Save-PlainExcel -App $App -LiteralPath $LiteralPath -Plain $plain -Mode $Mode -Picks $Picks }
            'PPT'   { $got = Save-PlainDeck -App $App -LiteralPath $LiteralPath -Plain $plain }
        }
    } catch {
        # 진 판의 임시 자리는 놓인 것이 아니다 — 걷고 까닭은 그대로 올린다
        Remove-PlainTemp -Dir (Split-Path -Parent $plain)
        throw
    }
    $got.Ext = $PLAIN_EXT[$AppName]
    $got.TempDir = Split-Path -Parent $plain
    return $got
}

function New-PlainBuildPath {
    <# 평문 파일을 지을 임시 자리 「<임시>\drm-read\<이름>-<표>-<시각>\<파일 이름><평문 확장자>」 — 폴더를 짓고 경로를 낸다. 내려놓는 쪽이
       문서 자리 · -OutDir 로 베끼고, 둘 다 아니면 이 자리가 곧 놓인 자리다. 표(무작위)를 다는 까닭 — 다른 폴더의 같은 이름 파일 둘을 한 초 안에
       벗기면 시각만으로는 한 자리에 겹쳐 앞 파일의 평문이 뒤 파일로 덮인다. 파일 #>
    param([string]$LiteralPath, [string]$Ext)
    $name = [IO.Path]::GetFileName($LiteralPath)
    $mark = [guid]::NewGuid().ToString('N').Substring(0, $PLAIN_BUILD_MARK_CHARS)
    $dir = Get-TempShotDir -Sub $PLAIN_TEMP_SUB -Stem ("{0}-{1}" -f [IO.Path]::GetFileNameWithoutExtension($name), $mark)
    [void](New-Item -ItemType Directory -Path $dir -Force)
    return (Join-Path $dir "$name$Ext")
}

function Remove-PlainTemp {
    <# 평문 파일을 지은 임시 자리를 통째로 걷는다 — 베껴 놓았거나 · 놓지 않을 판이거나 · 진 판. 못 걷어도 던지지 않는다(임시 자리다). 파일 #>
    param([string]$Dir)
    if ($Dir) { Remove-Item -LiteralPath $Dir -Recurse -Force -ErrorAction SilentlyContinue }
}

function Invoke-PlainBuild {
    <# 짓는 손(plain_build.py)으로 평문 파일을 짓는 걸음을 엮는다 — 일감 파일 쓰기(Write-PlainWorks) → 짓는 손 부르기(Invoke-PlainBuilder · 일감은
       끝나면 져도 지운다) → 섰나 가르기(Assert-PlainBuilt). -Works 마다 @{ Content = 일감 글; Plain = 낼 파일 }, -Text 를 주면 그 자리에 읽을 글도
       짓는다(-Pages — 낼 파일 차례대로 그 쪽 번호). 내는 것: 짓는 손이 표준 출력에 낸 한 줄 JSON(엑셀 글의 셈 — @{ sheets; partial; built }) ·
       없으면 $null #>
    param([ValidateSet('docx', 'xlsx')][string]$Kind, $Works, [string]$Text = '', [int[]]$Pages = @(), [int[]]$Tables = @(), [int[]]$TablePages = @())
    $argv = @($Kind) + @(Write-PlainWorks -Works $Works)
    if ($Text) { $argv += $PLAIN_TEXT_ARG, $Text }
    $argv += @(Get-NumberArgs -Pages $Pages -Tables $Tables -TablePages $TablePages)
    try { $said = Invoke-PlainBuilder -Argv $argv }
    finally { foreach ($work in @($Works)) { Remove-Item -LiteralPath "$($work.Plain)$PLAIN_WORK_EXT" -Force -ErrorAction SilentlyContinue } }
    return (Assert-PlainBuilt -Said $said -Works $Works -Text $Text)
}

function Get-NumberArgs {
    <# 짓는 손의 번호 인자 — 쪽 고름 · 표 고름 · 겉 표마다의 쪽 가운데 준 것만 「인자 1,2,3」 짝으로. 셈 #>
    param([int[]]$Pages = @(), [int[]]$Tables = @(), [int[]]$TablePages = @())
    if ($Pages.Count) { $PLAIN_PAGES_ARG; ($Pages -join ',') }
    if ($Tables.Count) { $PLAIN_TABLES_ARG; ($Tables -join ',') }
    if ($TablePages.Count) { $PLAIN_TABLE_PAGES_ARG; ($TablePages -join ',') }
}

function Read-LaidTables {
    <# 앞서 놓인 평문 .docx(-Files — 쪽 고름이면 고른 쪽 차례)에서 고른 표(-Tables)의 글을 짓는다 — 앱을 안 띄운다. 짓는 손의 표 갈래
       ($PLAIN_TABLES_KIND)가 임시 자리에 쓴 글을 읽고 걷는다. 쪽 고름이 아닌 판의 표 쪽은 놓인 패키지에 없어, 앞서 지은 읽을 글(-ListedFrom —
       앱으로 읽은 판의 표 목록이 워드가 센 쪽을 든다)에서 잇는다 — 없으면 「?」 다. 내는 것: @{ Text; Tables = 겉 표 수 }. 못 지으면 짓는
       손의 끝 줄로 던진다(없는 표 번호 따위). 파일 · 프로세스 #>
    param([string[]]$Files, [int[]]$Tables, [int[]]$Pages = @(), [string]$ListedFrom = '')
    $md = Join-Path ([IO.Path]::GetTempPath()) ('drm-tables-{0}{1}' -f [guid]::NewGuid().ToString('N'), $KEPT_TEXT_EXT)
    $argv = @($PLAIN_TABLES_KIND) + @($Files) + @($PLAIN_TEXT_ARG, $md) + @(Get-NumberArgs -Pages $Pages -Tables $Tables)
    if ($ListedFrom) { $argv += $PLAIN_PAGES_FROM_ARG, $ListedFrom }
    try {
        $summary = Assert-PlainBuilt -Said (Invoke-PlainBuilder -Argv $argv) -Works @() -Text $md
        return @{ Text = (Read-PlainText $md); Tables = [int]$summary.tables }
    } finally { Remove-Item -LiteralPath $md -Force -ErrorAction SilentlyContinue }
}

function Write-PlainWorks {
    <# 일감마다 낼 파일 곁의 「<낼 파일>.work」(BOM 없는 UTF-8)로 쓰고 짓는 손의 인자 짝(일감 · 낼 파일)을 낸다 — 큰 글을 관으로 넘기면
       PowerShell 5.1 의 $OutputEncoding(기본 ASCII)이 한글을 깬다. 파일 #>
    param($Works)
    foreach ($work in @($Works)) {
        $file = "$($work.Plain)$PLAIN_WORK_EXT"
        [IO.File]::WriteAllText($file, $work.Content, (New-Object System.Text.UTF8Encoding($false)))
        $file, $work.Plain
    }
}

function Invoke-PlainBuilder {
    <# 짓는 손을 한 번 띄워 그 말을 받는다 — 파이썬이 없으면 던진다. 내는 것: @{ Code = 종료 값; Out = 표준 출력 줄들; Err = 오류 흐름 줄들 }. 프로세스 #>
    param($Argv)
    if (-not (Get-Command python -ErrorAction SilentlyContinue)) { throw $PLAIN_NO_PYTHON }
    # 파이썬의 오류 흐름 줄이 이 프로세스를 멈추지 않게 — 진 것은 종료 값으로 가른다. 배포본 검사가 같은 줄의 Continue 만 보므로 한 줄로 둔다
    $ErrorActionPreference = 'Continue'; $said = @(& python -X utf8 $PLAIN_BUILD @Argv 2>&1)
    return @{ Code = $LASTEXITCODE; Out = @($said | Where-Object { $_ -isnot [Management.Automation.ErrorRecord] } | ForEach-Object { "$_" })
              Err = @($said | Where-Object { $_ -is [Management.Automation.ErrorRecord] } | ForEach-Object { "$_" }) }
}

function Assert-PlainBuilt {
    <# 짓는 손이 섰나 — 종료 0 이고 낼 파일 · 글이 다 섰어야 한다(칸 시트가 없어 평문을 안 지었다고 셈이 이르면 낼 파일은 없어도 된다).
       아니면 그 손의 끝 줄을 대며 던진다. 내는 것: 표준 출력의 셈 JSON · 없으면 $null. 셈(파일이 있나) #>
    param($Said, $Works, [string]$Text)
    $line = @($Said.Out | Where-Object { $_.StartsWith('{') }) | Select-Object -Last 1
    $summary = if ($line) { $line | ConvertFrom-Json } else { $null }
    $want = @(@($Works | Where-Object { -not ($summary -and $summary.built -eq $false) } | ForEach-Object { $_.Plain }) + @($Text | Where-Object { $_ }))
    $missing = @($want | Where-Object { -not (Test-Path -LiteralPath $_ -PathType Leaf) })
    if ($Said.Code -ne 0 -or $missing.Count) {
        $last = @(@($Said.Err) + @($Said.Out) | Where-Object { $_.Trim() }) | Select-Object -Last 1
        throw ($PLAIN_BUILD_FAILED -f $(if ($last) { $last } else { "종료 $($Said.Code)" }))
    }
    return $summary
}

function Read-PlainText {
    <# 짓는 손이 지은 읽을 글 — BOM 없는 UTF-8. 파일 #>
    param([string]$Path)
    return [IO.File]::ReadAllText($Path, [Text.Encoding]::UTF8)
}

# ── 워드 · PDF — WordOpenXML 속성(Flat OPC)을 되감는다 ─────────────────────────────────────────

function Save-PlainWord {
    <# 워드 · PDF 하나를 벗기는 걸음을 엮는다 — (PDF 면 안내창 값 확인) 읽기 전용 열기(글자 파일로 연 판은 거기서 던진다) → (쪽 고름 ·
       읽을 글이면) 쪽 수와 고른 쪽 자리(Get-WordPageBounds) → (읽을 글이면) 목차(Format-WordOutlineText) · 글 밖 셈 → 패키지(Get-WordPackages) ·
       글이 비었나(Get-WordBodyText — 스캔본일 수 있다는 표지) → 닫기 → 짓는 손(docx · 읽을 글이면 pandoc 글도) → 목차와 글.
       쪽 고름이면 쪽마다 그 쪽 범위의 패키지 하나다(Get-PlainPageFiles) — 글은 쪽마다 「### 쪽 N」 머리를 단다. 통째 읽을 글이면 겉 표마다의
       쪽(Get-WordTablePages)을 짓는 손에 넘겨 표 목록에 싣는다. 표 고름(-Tables)이면 글은 목차 없이 고른 표의 글이다(목차 · 글 밖을 안 센다).
       내는 것: @{ Files; Text = 목차와 글(읽을 글일 때); Converted = PDF 를 워드가 변환했나; Empty; Pages = 쪽 수(셌을 때); Visual;
       Tables = 겉 표 수(읽을 글일 때) } #>
    param($App, [string]$LiteralPath, [string]$Plain, [string]$Mode, [int[]]$Pages = @(), [int[]]$Tables = @())
    $isPdf = Test-PdfPath -LiteralPath $LiteralPath
    if ($isPdf) { Assert-WordPdfQuiet $App }
    $reading = $Mode -eq 'Text'
    $picking = $reading -and $Tables.Count
    $count = 0; $bounds = @(); $outline = ''; $visual = @{}; $tablePages = @()
    $session = Open-ReadOnlyWord -App $App -LiteralPath $LiteralPath
    try {
        $doc = $session.Document
        if ($reading -or $Pages.Count) {
            $count = Get-WordPageCount -Doc $doc
            $bounds = @(Get-WordPageBounds -Doc $doc -Pages $Pages -Count $count)
        }
        if ($reading -and -not $picking) {
            $outline = Format-WordOutlineText -Doc $doc -Count $count -Pages $Pages -Converted $isPdf
            $visual = Measure-WordVisual -Doc $doc -Bounds $bounds
        }
        if ($reading -and -not $Pages.Count) { $tablePages = @(Get-WordTablePages -Doc $doc) }
        $packages = @(Get-WordPackages -Doc $doc -Bounds $bounds)
        $empty = Test-TextEmpty -Text (Get-WordBodyText -Doc $doc -Bounds $bounds)
    } finally { Close-OwnedDocument $session }
    $files = @(Get-PlainPageFiles -Plain $Plain -Packages $packages)
    $md = if ($reading) { "$Plain$KEPT_TEXT_EXT" } else { '' }
    $summary = Invoke-PlainBuild -Kind docx -Works @($files | ForEach-Object { @{ Content = $_.Content; Plain = $_.Path } }) -Text $md `
                                 -Pages @($files | Where-Object { $_.Page } | ForEach-Object { $_.Page }) -Tables $(if ($picking) { $Tables } else { @() }) `
                                 -TablePages $tablePages
    $text = if ($md) { $outline + (Read-PlainText $md) } else { '' }
    $tableCount = if ($summary) { [int]$summary.tables } else { 0 }
    return @{ Files = @($files | ForEach-Object { @{ Path = $_.Path; Tag = $_.Tag } }); Text = $text; Converted = $isPdf; Empty = $empty; Pages = $count
              Visual = $visual; Tables = $tableCount }
}

function Get-WordPageBounds {
    <# 고른 쪽들이 쪽 수 안인가 보고(아니면 던진다) 쪽마다의 자리(Get-WordPageBound)를 낸다. 조회(문서) #>
    param($Doc, [int[]]$Pages = @(), [int]$Count)
    Assert-PickInRange -Picked $Pages -Count $Count -Unit '쪽'
    foreach ($page in $Pages) { Get-WordPageBound -Doc $Doc -Page $page -Pages $Count }
}

function Get-WordBodyText {
    <# 받은 글 — 쪽 고름이면 그 쪽들의 글을 이은 것, 아니면 문서 전체의 글. 글이 비었나를 가르는 데만 쓴다. 조회(문서) #>
    param($Doc, $Bounds = @())
    if (@($Bounds).Count) { return (-join @($Bounds | ForEach-Object { [string]$Doc.Range($_.Start, $_.End).Text })) }
    return [string]$Doc.Content.Text
}

function Get-PlainPageFiles {
    <# 패키지마다 지을 평문 파일 — 쪽 고름의 패키지는 「<이름>.p<쪽><확장자>」(Tag 「.p<쪽>」), 통째는 -Plain 그대로. 셈.
       내는 것: 패키지마다 @{ Path; Tag; Content; Page } #>
    param([string]$Plain, $Packages)
    foreach ($package in @($Packages)) {
        $tag = if ($package.Page) { $PLAIN_PAGE_TAG -f $package.Page } else { '' }
        $name = "$([IO.Path]::GetFileNameWithoutExtension($Plain))$tag$([IO.Path]::GetExtension($Plain))"
        @{ Path = (Join-Path (Split-Path -Parent $Plain) $name); Tag = $tag; Content = $package.Flat; Page = $package.Page }
    }
}

function Get-WordPackages {
    <# 벗길 워드 패키지 — 쪽 고름(-Bounds — Get-WordPageBound 들)이면 쪽마다 그 쪽 범위의 WordOpenXML(@{ Page; Flat }), 아니면 문서 전체의 것
       하나(Page 0). 조회(문서) #>
    param($Doc, $Bounds = @())
    if (-not @($Bounds).Count) { return @{ Page = 0; Flat = [string]$Doc.WordOpenXML } }
    foreach ($bound in $Bounds) { @{ Page = $bound.Page; Flat = [string]$Doc.Range($bound.Start, $bound.End).WordOpenXML } }
}

# ── 덱 — 장째 복사한 클립보드의 발표 패키지 ─────────────────────────────────────────

function Save-PlainDeck {
    <# 덱 하나를 벗기는 걸음을 엮는다 — 읽기 전용 · 창 없이 열기 → 클립보드 한 판(장째 복사 → 발표 패키지 받기) → 닫기 → 그 패키지가 이 덱의
       것인가(Assert-SlidesPackage) → 평문 파일로 쓰기. 내는 것: @{ Slides = 장 수; Files = 지은 평문 파일 하나 } #>
    param($App, [string]$LiteralPath, [string]$Plain)
    $session = Open-ReadOnlyDeck -App $App -LiteralPath $LiteralPath
    try {
        $deck = $session.Document
        $count = [int]$deck.Slides.Count
        $bytes = Invoke-ClipboardPass -Copy { $deck.Slides.Range().Copy() } -Take { Wait-ClipboardBytes -Format $PPT_SLIDES_FORMAT }
    } finally { Close-OwnedDocument $session }
    Assert-SlidesPackage -Bytes $bytes -Slides $count
    [IO.File]::WriteAllBytes($Plain, $bytes)
    return @{ Slides = $count; Files = @(@{ Path = $Plain; Tag = '' }) }
}

function Wait-ClipboardBytes {
    <# 클립보드에 등록 형식 $Format 의 바이트가 오르기를 $PPT_CLIP_WAIT_MS 안에서 기다려 낸다 — 앱이 복사한 것을 늦게 올릴 때가 있다. 안
       오르면 $null. 클립보드 #>
    param([string]$Format)
    $watch = [Diagnostics.Stopwatch]::StartNew()
    while ($true) {
        $bytes = [DrmClipboard]::Bytes($Format)
        if ($bytes) { return , $bytes }
        if ($watch.ElapsedMilliseconds -ge $PPT_CLIP_WAIT_MS) { return $null }
        Start-Sleep -Milliseconds $PPT_CLIP_POLL_MS
    }
}

function Assert-SlidesPackage {
    <# 받은 발표 패키지가 이 덱의 것인가 — 바이트가 있고 zip(머리 PK)이며 장 파트의 수가 덱의 장 수와 같아야 한다. 그 사이 사람의 복사가
       끼어든 판을 거른다. 어긋나면 던진다. 셈 #>
    param([byte[]]$Bytes, [int]$Slides)
    if (-not $Bytes -or $Bytes.Length -lt $ZIP_HEAD.Length -or [Text.Encoding]::ASCII.GetString($Bytes, 0, $ZIP_HEAD.Length) -cne $ZIP_HEAD) {
        throw ($PLAIN_CLIP_EMPTY -f $PPT_SLIDES_FORMAT)
    }
    Add-Type -AssemblyName System.IO.Compression
    $zip = New-Object System.IO.Compression.ZipArchive((New-Object System.IO.MemoryStream(, $Bytes)), [System.IO.Compression.ZipArchiveMode]::Read)
    try { $parts = @($zip.Entries | Where-Object { $_.FullName -match $PPT_SLIDE_PART }).Count }
    finally { $zip.Dispose() }
    if ($parts -ne $Slides) { throw ($PLAIN_CLIP_MIXED -f $parts, $Slides) }
}

# ── 엑셀 — 시트 창을 정하고, 창마다 칸 격자 · Value(11) 를 받아 짓는 손이 짓는다 ─────────────────────────────────────────

function Save-PlainExcel {
    <# 통합 문서 하나를 벗기는 걸음을 엮는다 — 읽기 전용 열기 → 시트 창(Get-SheetWindows — 갈래 · 고름 · 칸 한도) → 칸 JSON 받기
       (Get-PlainBook) → 닫기 → 짓는 손(xlsx · 벗기기만이 아니면 읽을 글도 — 그때는 칸 시트가 없어도 목차만으로 선다). 내는 것: Get-PlainBook
       의 것에서 Json 을 빼고 Files(지었으면) · Text ·
       Partial(다 못 읽은 시트 · 범위 수) · Unread(자료 범위를 못 세어 평문에 안 실은 고른 시트 수) · Count(시트 수)를 더한 것 #>
    param($App, [string]$LiteralPath, [string]$Plain, [string]$Mode, $Picks)
    $session = Open-ReadOnlyBook -App $App -LiteralPath $LiteralPath
    try {
        $windows = Get-SheetWindows -Book $session.Document -Mode $Mode -Sheets $Picks.Sheets -Ranges $Picks.Ranges -MaxCells $Picks.MaxCells
        $got = Get-PlainBook -Book $session.Document -Windows $windows
    } finally { Close-OwnedDocument $session }
    $md = if ($Mode -ne 'Plain') { "$Plain$KEPT_TEXT_EXT" } else { '' }
    $summary = Invoke-PlainBuild -Kind xlsx -Works @(@{ Content = $got.Json; Plain = $Plain }) -Text $md
    $got.Remove('Json')
    # 차트 시트만 고른 판은 칸 시트가 없어 평문을 안 짓는다 — 글은 목차만으로 선다
    $got.Files = @(@{ Path = $Plain; Tag = '' } | Where-Object { Test-Path -LiteralPath $_.Path -PathType Leaf })
    $got.Text = if ($md) { Read-PlainText $md } else { '' }
    $got.Partial = if ($summary) { [int]$summary.partial } else { 0 }
    $got.Unread = @($windows.Sheets | Where-Object { $_.Picked -and $_.Rows -eq $XL_EXTENT_UNREAD }).Count   # 평문에 안 실린 못 센 시트
    $got.Count = @($windows.Sheets).Count
    return $got
}

function Get-PlainBook {
    <# 열린 통합 문서에서 짓는 손이 읽는 칸 JSON 을 받는 걸음을 엮는다 — 고른 칸 시트마다 창의 칸 받기(Get-PlainSheet) → 평문에 안 실리는
       것 세기(Get-PlainDropped) → 칸 JSON 잇기(Join-PlainBookJson — 정의된 이름 · 창 계획까지) → 목차의 시트 줄(Get-PlainSheetRows). 창
       (-Windows — Get-SheetWindows)을 안 주면 시트마다 통째다. 조회(통합 문서).
       내는 것: @{ Json; Sheets = 고른 시트마다 @{ Name; Address; Hidden; Grid }; Dropped; ChartSheets } #>
    param($Book, $Windows = $null)
    if (-not $Windows) { $Windows = Get-SheetWindows -Book $Book -Mode 'Plain' }
    Initialize-DataShaper
    $picked = @($Windows.Sheets | Where-Object { $_.Picked })
    # 자료 범위를 못 센 시트는 안 짓는다 — 빈 시트로 지으면 평문이 그 시트를 「비었다」로 이른다(목차의 줄이 못 셌다를 이른다)
    $parts = @(foreach ($item in @($picked | Where-Object { $_.Grid -and $_.Rows -ne $XL_EXTENT_UNREAD })) {
        Get-PlainSheet -Item $item -Slices @($Windows.Slices | Where-Object { $_.Name -eq $item.Name })
    })
    return @{ Json = (Join-PlainBookJson -Book $Book -Parts $parts -Plan (ConvertTo-WindowPlan -Windows $Windows))
              Sheets = @(Get-PlainSheetRows -Picked $picked -Slices $Windows.Slices); Dropped = (Get-PlainDropped -Book $Book -Parts $parts)
              ChartSheets = @($picked | Where-Object { -not $_.Grid }).Count }
}

function Get-PlainDropped {
    <# 고른 칸 시트에서 평문에 안 실리는 것의 셈(Measure-ExcelVisual) — 칸 메모는 도형으로 세이지만 평문에 실려 도형 수에서 뺀다. 고른 칸
       시트가 없으면 셀 것이 없다(빈 고름은 Measure-ExcelVisual 에서 「다」다 — 차트 시트는 따로 센다). 조회(통합 문서) #>
    param($Book, $Parts)
    if (-not @($Parts).Count) { return @{} }
    $dropped = Measure-ExcelVisual -Book $Book -Sheets @($Parts | ForEach-Object { $_.Name })
    $comments = [int](@($Parts | ForEach-Object { $_.Comments }) | Measure-Object -Sum).Sum
    if ($dropped.ContainsKey('shapes')) {
        $dropped['shapes'] = [int]$dropped['shapes'] - $comments
        if ($dropped['shapes'] -le 0) { $dropped.Remove('shapes') }
    }
    return $dropped
}

function Join-PlainBookJson {
    <# 시트마다의 칸 JSON 과 고른 시트의 정의된 이름(Get-PlainNames) · 창 계획을 짓는 손이 읽는 한 글로 잇는다. 조회(통합 문서) #>
    param($Book, $Parts, [string]$Plan)
    $names = Get-PlainNames -Book $Book -Sheets @($Parts | ForEach-Object { $_.Name })
    return '{"sheets": [' + (@($Parts | ForEach-Object { $_.Json }) -join ",`n") + '], "names": ' + $names + ', "plan": ' + $Plan + "}`n"
}

function Get-PlainSheetRows {
    <# 목차에 댈 고른 시트마다의 줄 — 이름 · 칸 시트인가 · 받은 범위(통째면 그 시트의 자료 범위 · 범위 고름만이면 그 조각들 · 자료 범위를 못
       셌으면 그 말) · 숨김. 셈 #>
    param($Picked, $Slices)
    foreach ($item in $Picked) {
        $address = if ($item.Rows -eq $XL_EXTENT_UNREAD) { $PLAIN_SHEET_UNREAD }
                   elseif ($item.Whole) { $item.Address } else { (@($Slices | Where-Object { $_.Name -eq $item.Name } | ForEach-Object { $_.Range }) -join ', ') }
        @{ Name = $item.Name; Grid = $item.Grid; Address = $address; Hidden = $item.Hidden }
    }
}

function Get-PlainSheet {
    <# 칸 시트 하나를 짓는 손이 읽는 꼴로 받는다 — 그 시트의 창(통째 창과 범위 조각)마다 덩이 하나(Get-PlainBlock), 보이기 값 · 메모
       (Get-PlainComments) · 자동 필터 범위. 격자는 C# 고리(DrmRead.DataShaper)로 JSON 글로. 조회(시트).
       내는 것: @{ Name; Json = 칸 JSON 의 시트 하나; Comments = 메모 수 } #>
    param($Item, $Slices = @())
    $sheet = $Item.Sheet
    $blocks = @(foreach ($window in @(@($Item.Whole) + @($Slices) | Where-Object { $_ -and $_.Take -gt 0 })) { Get-PlainBlock -Sheet $sheet -Window $window })
    $state = $XL_SHEET_STATE[[int]$sheet.Visible]
    if (-not $state) { $state = $XL_SHEET_STATE[$XL_SHEET_VISIBLE] }
    $filter = 'null'
    try { if ($sheet.AutoFilterMode) { $filter = [DrmRead.DataShaper]::Text([string]$sheet.AutoFilter.Range.Address($false, $false)) } } catch { }
    $notes = Get-PlainComments -Sheet $sheet
    $json = '{"name": ' + [DrmRead.DataShaper]::Text($Item.Name) + ', "state": "' + $state + '", "blocks": [' + ($blocks -join ', ') +
            '], "comments": ' + $notes.Json + ', "filter": ' + $filter + '}'
    return @{ Name = $Item.Name; Json = $json; Comments = $notes.Count }
}

function Get-PlainBlock {
    <# 창 하나를 짓는 손이 읽는 덩이로 받는다 — 창의 받을 행(Take)을 끝 열 · 끝 행 밖으로 걸친 병합까지 넓힌 범위(Get-WindowReach)에 Formula ·
       Value2 격자(Get-CellGrid)를 한 번씩, Value(11) 를 한 번. 칸마다 묻지 않는다 — 칸 수만큼 프로세스를 오가 큰 시트에서 몇 분이다. 조회(시트).
       내는 것: 덩이 JSON 글 {"origin", "formulas", "values", "xml"} #>
    param($Sheet, $Window)
    $first = $Sheet.Cells.Item($Window.Row0, $Window.Col0)
    $range = Get-WindowReach -Sheet $Sheet -Range $Sheet.Range($first, $Sheet.Cells.Item($Window.Row0 + $Window.Take - 1, $Window.Col0 + $Window.Cols - 1))
    $formulas = ConvertTo-JsonRows (Get-CellGrid $range 'Formula')
    $values = ConvertTo-JsonRows (Get-CellGrid $range 'Value2')
    # Value 는 인자 있는 속성이라 속성 받기로 부른다(PowerShell 5.1 의 COM 꾸러미가 인자를 못 넘긴다)
    $xml = [string][System.__ComObject].InvokeMember('Value', [Reflection.BindingFlags]::GetProperty, $null, $range, @($XL_RANGE_VALUE_XMLSS))
    return '{"origin": [' + $Window.Row0 + ', ' + $Window.Col0 + '], "formulas": ' + $formulas + ', "values": ' + $values + ', "xml": ' +
           [DrmRead.DataShaper]::Text($xml) + '}'
}

function Get-WindowReach {
    <# 창 범위를 그 끝 열 · 끝 행 밖으로 걸친 병합의 끝까지 넓힌다 — 범위 XML 은 범위 안에 다 든 병합만 싣는다(자료 열보다 넓게 병합한 표 머리가
       평문에서 빠진다). 끝 열 · 끝 행의 띠에서 병합 영역을 찾아(Get-BandMerges) 그 끝까지 넓히고, 넓힌 끝에 또 걸친 병합이 없을 때까지
       되풀이한다. 조회(시트)
       ⚠ 쉼표로 감싸 낸다 — 범위 개체는 칸 모음이라 그대로 내면 PowerShell 이 칸마다 풀어 낸다 #>
    param($Sheet, $Range)
    while ($true) {
        $top = [int]$Range.Row; $left = [int]$Range.Column
        $rows = [int]$Range.Rows.Count; $cols = [int]$Range.Columns.Count
        $bottom = $top + $rows - 1; $right = $left + $cols - 1
        $reach = @(@(Get-BandMerges -Sheet $Sheet -Row $top -Col $right -Count $rows -Across $false) +
                   @(Get-BandMerges -Sheet $Sheet -Row $bottom -Col $left -Count $cols -Across $true))
        $toRow = [Math]::Max($bottom, [int](@($reach | ForEach-Object { $_.Bottom }) + 0 | Measure-Object -Maximum).Maximum)
        $toCol = [Math]::Max($right, [int](@($reach | ForEach-Object { $_.Right }) + 0 | Measure-Object -Maximum).Maximum)
        if ($toRow -eq $bottom -and $toCol -eq $right) { return , $Range }
        $Range = $Sheet.Range($Sheet.Cells.Item($top, $left), $Sheet.Cells.Item($toRow, $toCol))
    }
}

function Get-BandMerges {
    <# 한 줄 띠(-Row · -Col 에서 -Count 칸 — -Across 면 가로, 아니면 세로)에 걸린 병합 영역마다 그 끝 @{ Bottom; Right } — 띠에 병합이 있나를
       엑셀에 묻고(MergeCells — 없으면 거짓 · 섞였으면 빈 값), 있으면 반씩 좁혀 첫 병합 칸을 찾아 그 영역 뒤부터 다시 묻는다. 묻는 수는 병합 수
       × 띠 길이의 로그다 — 칸마다 묻지 않는다. 조회(시트) #>
    param($Sheet, [int]$Row, [int]$Col, [int]$Count, [bool]$Across)
    $cellAt = { param([int]$i) if ($Across) { $Sheet.Cells.Item($Row, $Col + $i) } else { $Sheet.Cells.Item($Row + $i, $Col) } }
    $merged = { param([int]$from, [int]$to) $m = $Sheet.Range((& $cellAt $from), (& $cellAt $to)).MergeCells; -not ($m -is [bool] -and -not $m) }
    $at = 0
    while ($at -lt $Count -and (& $merged $at ($Count - 1))) {
        $lo = $at; $hi = $Count - 1
        while ($lo -lt $hi) {
            $mid = [int][Math]::Floor(($lo + $hi) / 2)
            if (& $merged $lo $mid) { $hi = $mid } else { $lo = $mid + 1 }
        }
        $area = (& $cellAt $lo).MergeArea
        $end = @{ Bottom = [int]$area.Row + [int]$area.Rows.Count - 1; Right = [int]$area.Column + [int]$area.Columns.Count - 1 }
        $end
        $at = if ($Across) { $end.Right - $Col + 1 } else { $end.Bottom - $Row + 1 }
    }
}

function Get-PlainComments {
    <# 시트의 칸 메모를 다 — 시트의 메모 모음을 한 번 훑는다(메모 하나에 두 번). Value(11) 는 받은 범위 안의 메모만 싣는데, 값이 없는 칸의
       메모는 끝 칸 밖에 설 수 있다. 스레드 메모는 옛 메모 모음에 안 들고 CommentsThreaded 에 따로 있어 그것도 훑는다 — 답글은 본문 뒤에
       줄을 바꿔 잇는다(그 모음을 모르는 엑셀이면 건너뛴다). 조회(시트). 내는 것: @{ Json = [{"row", "col", "text", "author"}] 글; Count } #>
    param($Sheet)
    $items = @()
    try {
        foreach ($comment in $Sheet.Comments) {
            $cell = $comment.Parent
            $items += '{"row": ' + [int]$cell.Row + ', "col": ' + [int]$cell.Column + ', "text": ' + [DrmRead.DataShaper]::Text([string]$comment.Text()) +
                      ', "author": ' + [DrmRead.DataShaper]::Text([string]$comment.Author) + '}'
        }
    } catch { }
    try {
        foreach ($thread in $Sheet.CommentsThreaded) {
            $cell = $thread.Parent
            $lines = @([string]$thread.Text())
            foreach ($reply in $thread.Replies) { $lines += ([string]$reply.Author.Name + ': ' + [string]$reply.Text()) }
            $items += '{"row": ' + [int]$cell.Row + ', "col": ' + [int]$cell.Column + ', "text": ' + [DrmRead.DataShaper]::Text($lines -join "`n") +
                      ', "author": ' + [DrmRead.DataShaper]::Text([string]$thread.Author.Name) + '}'
        }
    } catch { }
    return @{ Json = '[' + ($items -join ', ') + ']'; Count = $items.Count }
}

function Get-PlainNames {
    <# 통합 문서의 정의된 이름 가운데 보이는 것 — 통합 문서 것과 고른 시트(-Sheets)에 한정된 것. 수식이 이름을 쓰면(=SUM(매출)) 그 정의
       없이는 칸이 어떻게 셈되나가 안 선다. 시트에 한정된 이름은 「시트!이름」 꼴로 온다(시트 이름은 작은따옴표로 감쌀 수 있다).
       JSON 열 글 — [{"name", "refers_to", "sheet"}]. 조회(통합 문서) #>
    param($Book, [string[]]$Sheets = @())
    $items = @()
    foreach ($name in $Book.Names) {
        try {
            if (-not $name.Visible) { continue }
            $full = [string]$name.Name
            $sheet = $null
            $at = $full.LastIndexOf('!')
            if ($at -gt 0) {
                $sheet = $full.Substring(0, $at).Trim("'").Replace("''", "'")
                $full = $full.Substring($at + 1)
                if ($Sheets -notcontains $sheet) { continue }
            }
            $scope = if ($sheet) { [DrmRead.DataShaper]::Text($sheet) } else { 'null' }
            $items += '{"name": ' + [DrmRead.DataShaper]::Text($full) + ', "refers_to": ' + [DrmRead.DataShaper]::Text([string]$name.RefersTo) +
                      ', "sheet": ' + $scope + '}'
        } catch { }
    }
    return '[' + ($items -join ', ') + ']'
}

# ── 시트 창 짓기 — 큰 시트에서 받을 몫을 받기 전에 엑셀에게 정한다 ─────────────────────────────────────────

function Get-SheetWindows {
    <# 엑셀 한 부름이 시트마다 받을 창을 정하는 걸음을 엮는다 — 시트마다의 자료 범위(Get-SheetItems) → 고른 시트 확인 → 범위 조각
       (New-RangeSlices) → 통째로 받을 시트의 창 → 몫 나누기(벗기기는 칸 한도 없이 · 구조 한 장은 앞 $XL_OUTLINE_ROWS 행 · 읽을 글은 칸 한도를
       작은 것부터). 받는 것: -Book -Mode(Plain · Text · Outline) [-Sheets] [-Ranges 범위 고름(ConvertTo-RangeList)] [-MaxCells].
       내는 것: @{ Mode; MaxCells; Sheets = 시트마다 [pscustomobject]@{ Sheet; Name; Grid; Rows; Cols; Address; Hidden; Picked; Whole = 창 | $null };
       Slices = 범위 조각 창들(고른 차례) } — 창은 [pscustomobject]@{ Sheet; Name; Row0; Col0; Rows; Cols; Take; Range(조각의 주소 · 통째는
       빈 글) } 이다. 창의 받는 자리는 Row0 · Col0 에서 Take 행 · Cols 열이다 #>
    param($Book, [string]$Mode, [string[]]$Sheets = @(), $Ranges = @(), [int]$MaxCells = $XL_READ_CELLS_MAX)
    $plan = @(Get-SheetItems -Book $Book)
    $pickedNames = @(Get-PickedSheetNames -Sheets $Sheets -Ranges $Ranges)
    Assert-SheetsExist -Plan $plan -Sheets $pickedNames
    $slices = @(New-RangeSlices -Plan $plan -Ranges $Ranges)
    foreach ($item in $plan) { $item.Picked = Test-Picked -Picked $pickedNames -Item $item.Name }
    foreach ($item in @(Select-WholeSheets -Plan $plan -Sheets $Sheets -Ranges $Ranges)) {
        $item.Whole = New-SheetWindow -Sheet $item.Sheet -Name $item.Name -Rows $item.Rows -Cols $item.Cols
    }
    $windows = @(@($plan | Where-Object { $_.Whole } | ForEach-Object { $_.Whole }) + $slices)
    switch ($Mode) {
        'Outline' { Set-PeekShares -Items $windows -Rows $XL_OUTLINE_ROWS }
        'Plain'   { Set-ExcelShares -Items $windows -MaxCells $XL_CELLS_NO_LIMIT }
        default   { Set-ExcelShares -Items $windows -MaxCells $MaxCells }
    }
    return @{ Mode = $Mode; MaxCells = $MaxCells; Sheets = $plan; Slices = $slices }
}

function Get-SheetItems {
    <# 시트마다 이름 · 칸 시트인가 · 자료 범위(Get-SheetExtent) · 숨김을 묻는다 — 값은 안 받는다(시트 수만큼의 짧은 물음이다). 조회(통합 문서).
       내는 것: 시트마다 [pscustomobject]@{ Sheet; Name; Grid; Rows; Cols; Address; Hidden; Picked = $false; Whole = $null } #>
    param($Book)
    foreach ($sheet in $Book.Sheets) {
        $grid = Test-ExcelGridSheet $sheet
        $ext = if ($grid) { Get-SheetExtent $sheet } else { @{ Rows = 0; Cols = 0; Address = '' } }
        [pscustomobject]@{ Sheet = $sheet; Name = [string]$sheet.Name; Grid = $grid; Rows = $ext.Rows; Cols = $ext.Cols; Address = $ext.Address
                           Hidden = (Test-ExcelSheetHidden $sheet); Picked = $false; Whole = $null }
    }
}

function Get-SheetExtent {
    <# 시트의 자료 범위(Get-SheetDataRange — A1 에서 값 · 수식이 든 마지막 칸까지 · 앞쪽 빈 줄도 든다)의 행 · 열 수와 주소. 조회(시트).
       내는 것: @{ Rows; Cols; Address } — 빈 시트는 Rows · Cols 가 0, 엑셀이 끝 칸을 못 준 시트는 $XL_EXTENT_UNREAD(못 셌다 — 목차가 「비었다」와
       가른다) #>
    param($Sheet)
    try { $range = Get-SheetDataRange $Sheet } catch { return @{ Rows = $XL_EXTENT_UNREAD; Cols = $XL_EXTENT_UNREAD; Address = '' } }
    if ($null -eq $range) { return @{ Rows = 0; Cols = 0; Address = '' } }
    return @{ Rows = [int]$range.Rows.Count; Cols = [int]$range.Columns.Count; Address = [string]$range.Address($false, $false) }
}

function New-SheetWindow {
    <# 창 하나 — 시트 통째(-Row0 · -Col0 이 1 이고 -Range 가 빈 글)나 범위 조각의 받는 자리. Take 는 몫 나누기가 채운다. 셈 #>
    param($Sheet, [string]$Name, [int]$Rows, [int]$Cols, [int]$Row0 = 1, [int]$Col0 = 1, [string]$Range = '')
    [pscustomobject]@{ Sheet = $Sheet; Name = $Name; Row0 = $Row0; Col0 = $Col0; Rows = $Rows; Cols = $Cols; Take = 0; Range = $Range }
}

function Get-PickedSheetNames {
    <# 고름이 이름으로 댄 시트 — -Sheets 의 이름과 범위 고름의 시트 이름. 셈 #>
    param([string[]]$Sheets = @(), $Ranges = @())
    @($Sheets) + @($Ranges | ForEach-Object { $_.Sheet }) | Where-Object { $_ }
}

function Select-WholeSheets {
    <# 통째로 받을 칸 시트 — 값이 든 칸 시트 가운데 -Sheets 로 고른 것. -Sheets 없이 범위만 골랐으면 없고, 아무것도 안 골랐으면 전부다. 셈 #>
    param($Plan, [string[]]$Sheets = @(), $Ranges = @())
    if (-not $Sheets.Count -and @($Ranges).Count) { return }
    $Plan | Where-Object { $_.Grid -and $_.Rows -gt 0 -and (Test-Picked -Picked $Sheets -Item $_.Name) }
}

function New-RangeSlices {
    <# 범위 고름마다 그 시트의 자료와 겹친 자리(Get-RangeOverlap)를 창(New-SheetWindow)으로 지어 고른 차례대로 낸다 — 칸 없는 시트 · 빈
       시트면 고름 글을 대며 던진다. 조회(시트) #>
    param($Plan, $Ranges = @())
    foreach ($pick in @($Ranges)) {
        $sheet = $Plan | Where-Object { $_.Name -eq $pick.Sheet } | Select-Object -First 1
        if (-not $sheet.Grid) { throw ($RANGE_CHART -f $pick.Text) }
        if ($sheet.Rows -eq $XL_EXTENT_UNREAD) { throw ($RANGE_UNREAD -f $pick.Text) }
        if (-not $sheet.Rows) { throw ($RANGE_EMPTY -f $pick.Text) }
        $cut = Get-RangeOverlap -Sheet $sheet.Sheet -Address $pick.Address -Extent $sheet.Address -Text $pick.Text
        New-SheetWindow -Sheet $sheet.Sheet -Name $sheet.Name -Rows $cut.Rows -Cols $cut.Cols -Row0 $cut.Row0 -Col0 $cut.Col0 -Range $cut.Address
    }
}

function Get-RangeOverlap {
    <# 주소 하나를 시트에서 엑셀에게 풀게 하고 그 시트의 자료 범위($Extent)와 겹치는 자리를 묻는다 — 행만 · 열만 · 넘친 주소가 다 자료 안으로
       잘린다. 엑셀이 못 읽는 주소 · 덩이가 여럿인 주소 · 겹침 없음이면 고름 글($Text)을 대며 던진다. 조회(시트).
       내는 것: @{ Row0; Col0; Rows; Cols; Address } #>
    param($Sheet, [string]$Address, [string]$Extent, [string]$Text)
    try { $want = $Sheet.Range($Address) } catch { throw ($RANGE_BAD -f $Text) }
    if ([int]$want.Areas.Count -gt 1) { throw ($RANGE_AREAS -f $Text) }
    $cut = $Sheet.Application.Intersect($want, $Sheet.Range($Extent))
    if ($null -eq $cut) { throw ($RANGE_OUTSIDE -f $Text, $Extent) }
    return @{ Row0 = [int]$cut.Row; Col0 = [int]$cut.Column; Rows = [int]$cut.Rows.Count; Cols = [int]$cut.Columns.Count
              Address = [string]$cut.Address($false, $false) }
}

function Set-ExcelShares {
    <# 칸 한도를 작은 것부터 나눠 창마다 받을 행 수(Take)를 정한다 — 넘친 것도 앞 $XL_PEEK_ROWS 행은 받는다. 셈.
       작은 것부터인 까닭 — 큰 시트 하나가 앞에 섰다고 뒤의 작은 시트들이 못 읽히지 않게. $MaxCells 0 은 한도 없음이다
       ⚠ 남은 몫은 [long] 끼리만 견준다 — 한도 없음의 남은 몫은 [long] 의 끝값이라, Max 에 [int] 0 을 섞으면 PowerShell 이 Int32 겹을
       골라 그 값을 못 바꾸고 진다 #>
    param($Items, [int]$MaxCells)
    $left = if ($MaxCells -gt 0) { [long]$MaxCells } else { [long]::MaxValue }
    foreach ($p in @($Items | Sort-Object { [long]$_.Rows * $_.Cols })) {
        $fit = [long][Math]::Floor($left / $p.Cols)
        $p.Take = [int][Math]::Min([long]$p.Rows, [Math]::Max([long]$XL_PEEK_ROWS, $fit))
        $left = [Math]::Max([long]0, $left - [long]$p.Take * $p.Cols)
    }
}

function Set-PeekShares {
    <# 구조 한 장의 몫 — 창마다 앞 $Rows 행(시트가 그보다 짧으면 다)을 받을 행 수(Take)로 둔다. 셈 #>
    param($Items, [int]$Rows)
    foreach ($p in @($Items)) { $p.Take = [int][Math]::Min($p.Rows, $Rows) }
}

function ConvertTo-WindowPlan {
    <# 창 계획을 글 짓기(plain_text.py)가 읽는 JSON 글로 — 갈래 · 칸 한도 · 구조 한 장의 앞 행 수, 시트마다 자료 범위(못 셌나 — unread)와 통째
       창, 범위 조각. 시트 상태(차트 시트 · 못 셌다 · 비었다 · 앞 행만 · 다 · 범위 · 안 고름)는 글 짓기가 이 꼴에서 가른다. 셈 #>
    param($Windows)
    $shape = { param($w) [ordered]@{ row0 = $w.Row0; col0 = $w.Col0; rows = $w.Rows; cols = $w.Cols; take = $w.Take; range = $w.Range } }
    $sheets = @(foreach ($s in $Windows.Sheets) {
        [ordered]@{ name = $s.Name; grid = [bool]$s.Grid; rows = $s.Rows; cols = $s.Cols; address = [string]$s.Address; hidden = [bool]$s.Hidden
                    unread = ($s.Rows -eq $XL_EXTENT_UNREAD)
                    whole = $(if ($s.Whole) { & $shape $s.Whole } else { $null }) }
    })
    $slices = @(foreach ($w in $Windows.Slices) { $one = & $shape $w; $one.sheet = $w.Name; $one })
    return ([ordered]@{ mode = $Windows.Mode; max_cells = $Windows.MaxCells; outline_rows = $XL_OUTLINE_ROWS; sheets = $sheets; slices = $slices } |
            ConvertTo-Json -Depth 6 -Compress)
}

function Measure-WordVisual {
    <# 워드 문서의 글 밖 — 벗긴 패키지의 글(pandoc)에 못 담기는 그림 · 도형(차트는 글 안 그림 · 떠 있는 도형으로 세인다 — 그 글에서 표지 없이
       빠진다). 표 · 수식 · 필드는 그 글에 든다. -Bounds(고른 쪽들의 자리 @{ Start; End })를 주면 그 쪽들의 것만 센다 #>
    param($Doc, $Bounds = @())
    $c = @{}
    # ⚠ 빈 열을 if 식으로 넘기면 $null 이 오고 @($null) 은 한 칸이다 — 빈 칸을 걸러야 「안 골랐다」가 선다
    $Bounds = @($Bounds | Where-Object { $_ })
    if (-not $Bounds.Count) {
        Add-Count $c 'images' { $Doc.InlineShapes.Count }
        Add-Count $c 'shapes' { $Doc.Shapes.Count }
        return $c
    }
    foreach ($bound in $Bounds) {
        $range = $Doc.Range($bound.Start, $bound.End)
        Add-Count $c 'images' { $range.InlineShapes.Count }
        Add-Count $c 'shapes' { $range.ShapeRange.Count }
    }
    return $c
}

function Assert-SheetsExist {
    <# 고른 시트 이름이 시트 목록(-Plan — 이름이 Name 인 칸들)에 다 있는지 보고, 없으면 있는 이름을 대며 던진다 — 고름이 비면 볼 것이 없다. 셈 #>
    param($Plan, [string[]]$Sheets = @())
    if (-not $Sheets.Count) { return }
    $names = @($Plan | ForEach-Object { $_.Name })
    $missing = @($Sheets | Where-Object { $names -notcontains $_ })
    if ($missing.Count) { throw ($XL_NO_SUCH_SHEET -f ($missing -join ', '), ($names -join ', ')) }
}

function Measure-ExcelVisual {
    <# 엑셀 통합문서의 글 밖 — -Sheets(고른 시트 이름)를 주면 그 시트들의 것만 센다(범위 고름이면 그 범위의 시트) #>
    param($Book, [string[]]$Sheets = @())
    $c = @{}
    foreach ($sheet in $Book.Sheets) {
        if (-not (Test-Picked -Picked $Sheets -Item ([string]$sheet.Name))) { continue }
        $charts = 0; $pictures = 0; $shapes = 0
        try { $charts = [int]$sheet.ChartObjects().Count } catch { }
        try { $pictures = [int]$sheet.Pictures().Count } catch { }
        try { $shapes = [int]$sheet.Shapes.Count } catch { }
        # Shapes 는 차트 · 그림까지 든다 — 빼지 않으면 한 차트가 「차트」와 「도형」으로 두 번 선다
        Add-Count $c 'shapes' { $shapes - $charts - $pictures }
        Add-Count $c 'charts' { $charts }
        Add-Count $c 'images' { $pictures }
    }
    Add-Count $c 'charts' { @($Book.Charts | Where-Object { Test-Picked -Picked $Sheets -Item ([string]$_.Name) }).Count }   # 시트째 차트 — 위 고리가 안 센다
    return $c
}

function Invoke-ClipboardPass {
    <# 클립보드 한 판 — 비우기 → 복사(-Copy) → 받기(-Take 의 답을 낸다) → 비우기. 못 비우면 복사 전에 던진다(남의 것을 제 것으로 받는다).
       끝의 비우기는 늘 한다 — 복사한 문서 조각이 사람의 붙여넣기로 새지 않게. ⚠ 받은 것을 쉼표로 감싸 낸다 — 바이트 열을 그대로 내면
       PowerShell 이 바이트마다 풀어 낸다. 클립보드 #>
    param([scriptblock]$Copy, [scriptblock]$Take)
    Initialize-Clipboard
    if (-not [DrmClipboard]::Clear()) { throw $CLIP_CLEAR_FAILED }
    try {
        [void](& $Copy)
        $taken = & $Take
        if ($null -eq $taken) { return $null }
        return , $taken
    } finally { [void][DrmClipboard]::Clear() }
}

# ── 값 격자 → JSON 고리 — 벗기는 손의 칸 격자 · 이름 · 메모를 짓는 손에 넘긴다 ─────────────────
# 칸 고리는 인라인 C# 이 돈다 — 파워셸 고리 · ConvertTo-Json 은 칸 수에 비례해 큰 시트에서 수십 초가 들고 C# 은 그 수십 분의 일이다. 형은
# 처음 부를 때 한 번 짓는다(실을 때 짓지 않는다 — 안 부르는 판이 짓는 값을 안 치른다). 격자는 Formula · Value2 라 날짜 · 통화 꼴이 안
# 온다(Value2 는 날짜 · 통화를 수로 준다)

function Initialize-DataShaper {
    <# 칸 격자의 고리를 도는 C# 형(DrmRead.DataShaper)을 짓는다 — 이미 있으면 안 짓는다(한 프로세스에서 여러 번 부르는 쪽이 있다).
       형이 하는 일: 글 하나를 JSON 글로(Text) · 받은 값 2 차원 열을 행마다 한 줄인 JSON 열로(Rows) — 수는 수, 참거짓은 true/false, 정수는
       오류 번호 표에 있으면 오류 이름, 빈 값은 null, 그 밖은 글. 형 짓기(이 프로세스 안) #>
    if ('DrmRead.DataShaper' -as [type]) { return }
    Add-Type -TypeDefinition @'
using System;
using System.Globalization;
using System.Text;
namespace DrmRead {
public static class DataShaper {
    static readonly CultureInfo Inv = CultureInfo.InvariantCulture;

    public static string Text(string s) {
        var sb = new StringBuilder(s.Length + 2);
        AppendText(sb, s);
        return sb.ToString();
    }

    static void AppendText(StringBuilder sb, string s) {
        sb.Append('"');
        foreach (char c in s) {
            switch (c) {
                case '"': sb.Append("\\\""); break;
                case '\\': sb.Append("\\\\"); break;
                case '\n': sb.Append("\\n"); break;
                case '\r': sb.Append("\\r"); break;
                case '\t': sb.Append("\\t"); break;
                default:
                    if (c < 0x20) sb.Append("\\u").Append(((int)c).ToString("x4", Inv));
                    else sb.Append(c);
                    break;
            }
        }
        sb.Append('"');
    }

    static void AppendCell(StringBuilder sb, object x, int[] codes, string[] names) {
        if (x == null) { sb.Append("null"); return; }
        if (x is double) { sb.Append(((double)x).ToString("R", Inv)); return; }
        if (x is bool) { sb.Append((bool)x ? "true" : "false"); return; }
        if (x is int) {
            int at = Array.IndexOf(codes, (int)x);
            if (at >= 0) AppendText(sb, names[at]);
            else sb.Append(((int)x).ToString(Inv));
            return;
        }
        AppendText(sb, Convert.ToString(x, Inv));
    }

    public static string Rows(object[,] v, int[] codes, string[] names) {
        int lo1 = v.GetLowerBound(0), lo2 = v.GetLowerBound(1), rows = v.GetLength(0), cols = v.GetLength(1);
        var sb = new StringBuilder("[\n");
        for (int r = 0; r < rows; r++) {
            if (r > 0) sb.Append(",\n");
            sb.Append('[');
            for (int k = 0; k < cols; k++) {
                if (k > 0) sb.Append(',');
                AppendCell(sb, v[r + lo1, k + lo2], codes, names);
            }
            sb.Append(']');
        }
        return sb.Append("\n]").ToString();
    }
}
}
'@
}

function ConvertTo-JsonRows {
    <# 받은 값 2 차원 열을 행마다 한 줄인 JSON 열 글로(DrmRead.DataShaper.Rows) — 오류 번호는 $XL_ERROR_TEXT 의 이름으로. 셈 #>
    param($Grid)
    Initialize-DataShaper
    $codes = [int[]]@($XL_ERROR_TEXT.Keys)
    $names = [string[]]@(foreach ($code in $codes) { $XL_ERROR_TEXT[$code] })
    return [DrmRead.DataShaper]::Rows($Grid, $codes, $names)
}
