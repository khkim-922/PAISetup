<#
    읽은 글 · 벗긴 파일 · 뜬 그림을 어느 폴더에 어떤 이름으로 남기고, 파일이 바뀌었으면 다시 읽고 그대로면 앱 없이 남긴 것으로 답하나를 가른다 — 뜬 그림을 줄이는 걸음도 여기 있고, 긴 변의 기본은 설정 저장소의 `seeds/check` 가 정한다. 제
    값(남긴 글자 · 문서 자리 · 고름 열쇠 · 남긴 그림 · 그림 줄이기의 값과 말)을 머리에 든다. 실어도 아무것도 안 돈다. 싣개 office-read.ps1 과 그림 뜨는 입구 둘이 바탕(office-base.ps1) 다음에 싣는다.
#>

# ── 값 — 남긴 글자의 자리 · 꼴 ──────────────────────────────────────────────────────────
# 남길 자리를 바꾸는 환경값
$KEPT_TEXT_DIR_ENV = 'DRM_READ_TEXT_DIR'
# 설치기가 심는 사용자 데이터 뿌리와 그 아래 이 스킬의 폴더 — 규칙의 원본은 스킬 ep-login 의 scripts/data_root.py 다
$DATA_ROOT_ENV = 'PAISETUP_DATA_ROOT'
$KEPT_TEXT_DATA_ROOT_DIR = 'drm-office-read'
$KEPT_PRINT_CHARS = 12                 # 지문 — SHA-256 의 앞 몇 자
# 남긴 글의 꼴의 판($KEPT_TEXT_FORMAT) · 글 파일의 확장자($KEPT_TEXT_EXT) · 머리와 글자를 가르는 줄($KEPT_SPLIT)은 바탕(office-base.ps1)이
# answer.json 에서 싣는다 — 문서함 손과 함께 쓴다

# ── 문서 자리 — 남긴 글자 곁의 폴더 「파일 이름.지문」에 구조 한 장 · 고른 글 · 평문 파일 · 그림을 둔다 ──────────────────
# 재료 이름의 머리 — 구조 한 장 「outline.md」 · 고른 글 「read.<고름>.md」. 온 판 글은 폴더 곁의 「파일 이름.지문.md」 그대로다. 무엇이
# 놓였나는 이 이름들로 폴더를 보고 센다
$PLACE_OUTLINE = 'outline'
$PLACE_READ = 'read'
# 평문 파일 「plain.<고름>.<평문 확장자>」 — 같은 고름의 벗긴 파일이라 읽을 글의 부름 · 벗기기(-Plain)가 같은 이름에 놓는다. 벗기기는 그
# 부름의 목차 글 「plain.<고름>.md」 도 곁에 둔다. 쪽 고름이면 쪽마다 「.p<쪽>」 꼬리($PLAIN_PAGE_TAG — 바탕이 answer.json 에서 싣는다)가
# 확장자 앞에 붙는다
$PLACE_PLAIN = 'plain'
# 고름 열쇠 — 고름이 없는 부름의 낱말 · 파일 이름에 싣는 고름 글의 한도 · 뒤에 붙이는 고름 글 지문(SHA-256)의 앞 몇 자. 지문이 고름
# 글 그대로를 재므로, 파일 이름에 못 드는 글자를 바꿔 적거나 잘라도 다른 고름이 같은 이름으로 서지 않는다
$PICK_KEY_ALL = 'all'
$PICK_KEY_CHARS = 60  # 남긴 파일 이름에 싣는 고른 것(시트 · 쪽 · 범위)의 글자 수
$PICK_KEY_PRINT_CHARS = 8

# 줄이는 손에 한 번에 넘기는 그림 이름 글자 수의 한도 — 명령 줄 하나는 cmd 를 거치면 8,191 자까지다(python 이 .cmd · .bat 껍데기로
# 깔린 PC 가 그렇다 · 바로 뜨는 exe 는 32,767 자). 줄이는 손의 경로와 인자 몫을 남긴 값이고, 그림이 많아 넘으면 묶음을 나눠 부른다
$SHRINK_ARGS_MAX_CHARS = 6000  # 한 번에 줄이는 그림 이름을 다 합친 글자 수의 한도(넘으면 나눠 부른다)
# 줄이는 손의 홈 자리(씨앗) — 찾는 자리이자 못 찾았을 때 대는 자리다
$SHRINK_HOME_SEED = '.claude/seeds/check/_check/_shrink.py'
# 그림 줄이기의 경고 — 줄이는 손이 없다 · 앞서 남은 WebP 를 못 지웠다({0} 까닭 · {1} 그 WebP) · 줄이는 손을 못 띄웠다({0} 까닭) ·
# 진 그림이 있다({0} 그 수). 못 줄인 그림은 PNG 로 나간다
$SHRINK_MISSING = '줄이는 부품을 못 찾았다 — 원본 치수 그대로 낸다 (~/{0})'
$SHRINK_STALE_LEFT = '앞서 남은 그림을 못 지워 줄이지 않는다({0}) — {1}'
$SHRINK_LAUNCH_FAILED = '줄이는 손을 못 띄웠다: {0}'
$SHRINK_LOST = '그림 {0} 장의 줄이기가 졌다 — 원본 치수 그대로 낸다. 위 오류를 본다 (흔한 까닭은 PIL 이 없는 것: python -m pip install pillow)'

# 남긴 그림의 꼴 — 줄인 WebP 만 남긴 것으로 친다(PNG 로 남은 그림은 줄이기가 졌다 — 다시 떠서 한 번 더 줄여 본다)
$KEPT_SHOT_EXT = '.webp'
# 남기지 않는 판에 그림을 놓을 임시 자리의 하위 폴더 — 쪽 · 표 · 엑셀 그림(capture_pages) · 덱의 장(capture_slides)
$SHOT_TEMP_PAGES = 'drm-pages'
$SHOT_TEMP_SLIDES = 'drm-slides'

# ── 남긴 글자 — 같은 바이트의 문서는 앱을 다시 안 띄우고 남긴 글자로 답한다 ──────────────────────
# 규칙은 여기 한 자리다 — 자리의 값은 이 머리, 꼴의 값(글 파일 확장자 · 가르는 줄 · 꼴의 판)은 바탕이 answer.json 에서 싣는다
# 남긴 파일 둘째 줄의 끝 — 쓰는 쪽(Write-KeptFile)과 읽는 쪽(Test-StaleText)이 같은 글자를 쓴다. 꼴의 판($KEPT_TEXT_FORMAT)은 바탕이 answer.json 에서 싣는다
$KEPT_FORMAT_TAIL = " · 꼴 $KEPT_TEXT_FORMAT"

function Get-KeptTextDir {
    <# 남길 자리 — 환경값 $KEPT_TEXT_DIR_ENV, 없으면 데이터 뿌리 $DATA_ROOT_ENV 아래 $KEPT_TEXT_DATA_ROOT_DIR, 그것도 없으면
       ~/.drm-read-text. 뿌리의 규칙은 data_root.py 를 손으로 든 거울이다. 조회(환경값) #>
    $fromEnv = [Environment]::GetEnvironmentVariable($KEPT_TEXT_DIR_ENV)
    if ($fromEnv) { return $fromEnv }
    $root = [Environment]::GetEnvironmentVariable($DATA_ROOT_ENV)
    if ($root -and $root.Trim()) { return [IO.Path]::Combine($root.Trim(), $KEPT_TEXT_DATA_ROOT_DIR) }   # Join-Path 는 이 PC 에 없는 드라이브면 던진다
    return (Join-Path $HOME '.drm-read-text')
}

function Get-KeptPrint {
    # 파일 바이트의 지문. 다른 프로세스가 독점으로 쥔 파일이면 던진다 — 부르는 쪽이 「지문 없음 · 읽기만」으로 받는다
    param([Parameter(Mandatory = $true)][string]$LiteralPath)
    # ⚠ -ErrorAction Stop — Get-FileHash 는 모듈 함수라 부르는 쪽의 Stop 을 안 물려받아, 잠긴 파일에 날 오류를 화면에 찍고 $null 을 낸다
    return (Get-FileHash -LiteralPath $LiteralPath -Algorithm SHA256 -ErrorAction Stop).Hash.Substring(0, $KEPT_PRINT_CHARS).ToLower()
}

function Read-KeptFile {
    <# 남긴 꼴(머리 두 줄 · 가르는 줄 · 글자)의 파일 하나를 푼다 → @{ Path; Line(읽을 때의 한 줄); Text } — 못 읽거나 · 가르는 줄이 없거나 ·
       글자가 비었거나 · 읽는 꼴($Name 의 확장자가 표에 있다)의 글인데 지금 꼴 앞의 판이 남긴 것이면(Test-StaleText) $null. 던지지 않는다.
       조회(남긴 자리). 빈 글자를 남긴 것으로 치면 그 문서는 다시는 앱으로 안 읽힌다 #>
    param([string]$Path, [string]$Name = '')
    try {
        $raw = [System.IO.File]::ReadAllText($Path, [System.Text.Encoding]::UTF8)
        $at = $raw.IndexOf($KEPT_SPLIT)
        if ($at -lt 0) { return $null }
        $text = $raw.Substring($at + $KEPT_SPLIT.Length)
        if (-not $text.Trim()) { return $null }
        if ($Name -and $null -ne (Get-ExtensionApp -LiteralPath $Name) -and (Test-StaleText -Text $text -Head $raw.Substring(0, $at))) { return $null }
        return @{ Path = $Path; Line = ($raw.Substring(0, $at) -split "`n")[0].Trim(); Text = $text }
    } catch { return $null }
}

function Test-StaleText([string]$Text, [string]$Head) {
    <# 읽는 꼴의 남긴 글이 지금 꼴 앞의 판이 남긴 것인가 — 머리(가르는 줄 앞)의 둘째 줄이 지금 꼴의 판(「 · 꼴 $KEPT_TEXT_FORMAT」)으로 안 끝나거나
       글이 목차로 시작하지 않으면 참이다. 참이면 앱으로 다시 읽어 새 판으로 덮는다. 글을 들여다보아 옛 꼴을 가르지 않는다 — 옛 꼴의 글(격자 표 ·
       표 목록 없는 표)과 지금 꼴이 표를 못 가른 판의 글이 같아 보여, 들여다보면 그 판을 끝없이 다시 읽는다. 셈 #>
    $second = @($Head -split "`n")
    if ($second.Count -lt 2 -or -not $second[1].TrimEnd().EndsWith($KEPT_FORMAT_TAIL)) { return $true }
    return (-not $Text.TrimStart([char]0xFEFF).StartsWith($OUTLINE_HEAD))
}

function Write-KeptFile {
    <# 글자를 남긴 꼴(읽을 때의 한 줄 · 원본과 뽑은 때와 꼴의 판 · 가르는 줄 · 글자)로 쓴다 — BOM 없는 UTF-8. 못 쓰면 던진다. 파일 #>
    param([string]$Path, [string]$Line = '', [string]$Source = '', [string]$Text = '')
    $stamp = Get-Date -Format 'yyyy-MM-dd HH:mm'
    [System.IO.File]::WriteAllText($Path, "$Line`n원본 $Source · 뽑은 때 $stamp$KEPT_FORMAT_TAIL$KEPT_SPLIT$Text", (New-Object System.Text.UTF8Encoding($false)))
}

function Find-KeptText {
    # 그 지문으로 남긴 글자 가운데 쓸 수 있는 첫째(이름 차례) → @{ Path; Line(읽을 때의 한 줄); Text } — 없거나 못 쓰는 것이면(Read-KeptFile) $null. 조회(남긴 자리).
    # 던지지 않는다 — 부르는 쪽은 앱으로 읽으면 된다
    param([Parameter(Mandatory = $true)][string]$Print, [string]$Name = '')
    try {
        $dir = Get-KeptTextDir
        if (-not (Test-Path -LiteralPath $dir -PathType Container)) { return $null }
        # 이름만 바뀐 문서는 같은 지문의 글이 이름마다 쌓인다 — 첫째가 옛 꼴이어도 지금 꼴의 글이 곁에 있으면 그것을 낸다
        foreach ($hit in @(Get-ChildItem -LiteralPath $dir -File -Filter "*.$Print$KEPT_TEXT_EXT" -ErrorAction Stop | Sort-Object Name)) {
            $kept = Read-KeptFile -Path $hit.FullName -Name $Name
            if ($null -ne $kept) { return $kept }
        }
        return $null
    } catch { return $null }
}

function Find-KeptListing {
    <# 표마다의 쪽을 이을 온 판 글의 경로 — 답으로 쓸 수 있는 글(Find-KeptText), 없으면 같은 지문으로 가장 나중에 남긴 글, 그것도 없으면 빈 글자.
       앞 판의 꼴이라 답으로 못 쓰는 글도 같은 바이트의 문서에서 나왔으니 표 목록의 쪽은 맞다 — 목록이 없거나 표 수가 다르면 짓는 손이 「?」 로
       둔다. 조회(남긴 자리) #>
    param([string]$Print, [string]$Name)
    $kept = Find-KeptText -Print $Print -Name $Name
    if ($null -ne $kept) { return $kept.Path }
    $latest = Get-ChildItem -LiteralPath (Get-KeptTextDir) -File -Filter "*.$Print$KEPT_TEXT_EXT" -ErrorAction SilentlyContinue |
              Sort-Object LastWriteTime | Select-Object -Last 1
    return [string]$latest.FullName
}

function Save-KeptText {
    # 뽑은 글자를 「이름.지문.md」로 남기고 그 경로를 낸다. 남길 자리(New-KeepDir 가 앞서 지었다)에 못 쓰면 던진다 — 부르는 쪽이 「못 남겼다」로 받고
    # 읽기는 잇는다(글자는 이미 뽑혔고, 못 남긴 것은 다음에 한 번 더 읽힐 뿐이다)
    param([Parameter(Mandatory = $true)][string]$Name, [Parameter(Mandatory = $true)][string]$Print,
          [string]$Line = '', [string]$Source = '', [string]$Text = '')
    $path = Get-KeptTextPath -Name $Name -Print $Print
    Write-KeptFile -Path $path -Line $Line -Source $Source -Text $Text
    return $path
}

function Get-KeptTextPath {
    <# 남긴 글자 「이름.지문.md」 의 경로 — 남길 자리 아래. 셈(환경값) #>
    param([string]$Name, [string]$Print)
    return (Join-Path (Get-KeptTextDir) ('{0}.{1}{2}' -f $Name, $Print, $KEPT_TEXT_EXT))
}

# ── 문서 자리의 재료 — 구조 한 장 · 고른 글 · 평문 파일을 고름을 열쇠로 그 문서의 폴더에 둔다 ──────────────────
# 폴더는 남긴 그림과 같은 「파일 이름.지문」(Get-KeptShotDir)이다. 무엇이 놓였나는 따로 적지 않는다 — 폴더의 파일이 곧 상태다

function Get-PickKey {
    <# 고름 글(sheets=…;range=…;… — 빈 글이면 고름 없음)을 파일 이름에 싣는 열쇠로 — 고름이 없으면 $PICK_KEY_ALL, 있으면 파일 이름에 못
       드는 글자를 _ 로 바꿔 $PICK_KEY_CHARS 자로 줄인 것 뒤에 「~」와 고름 글 그대로의 지문을 붙인다(바꿔 적거나 잘라도 다른 고름이 같은
       이름으로 서지 않는다). 셈 #>
    param([string]$Canon)
    if (-not $Canon) { return $PICK_KEY_ALL }
    $safe = ($Canon -replace '[\\/:*?"<>|\s!]', '_')
    if ($safe.Length -gt $PICK_KEY_CHARS) { $safe = $safe.Substring(0, $PICK_KEY_CHARS) }
    $sha = [System.Security.Cryptography.SHA256]::Create()
    try { $hash = -join ($sha.ComputeHash([System.Text.Encoding]::UTF8.GetBytes($Canon)) | ForEach-Object { $_.ToString('x2') }) }
    finally { $sha.Dispose() }
    return "$safe~$($hash.Substring(0, $PICK_KEY_PRINT_CHARS))"
}

function Get-LaidStem {
    <# 부름의 글이 문서 자리에서 갖는 이름(확장자 앞) — 문서 자리에 안 놓는 부름(-Place 거짓 — 온 판 글이나 남기지 않는 판)은 $null,
       구조만은 $PLACE_OUTLINE, 벗기기는 평문 파일과 같은 이름(Get-SideStem), 그 밖은 「$PLACE_READ.<열쇠>」. 셈 #>
    param([bool]$Place, [string]$Mode, [string]$Canon)
    if (-not $Place) { return $null }
    switch ($Mode) {
        'Outline' { return $PLACE_OUTLINE }
        'Plain' { return (Get-SideStem -Canon $Canon) }
    }
    return "$PLACE_READ.$(Get-PickKey -Canon $Canon)"
}

function Get-SideStem {
    <# 그 고름의 평문 파일이 문서 자리에서 갖는 이름(꼬리 · 확장자 앞) 「$PLACE_PLAIN.<열쇠>」 — 같은 고름이면 읽을 글의 부름 · 벗기기가 같은
       파일을 놓는다. 셈 #>
    param([string]$Canon)
    return "$PLACE_PLAIN.$(Get-PickKey -Canon $Canon)"
}

function Get-LaidName {
    <# 문서 자리 글 재료의 파일 이름 — 재료 이름(확장자 앞)에 $KEPT_TEXT_EXT. 셈 #>
    param([string]$Stem)
    return "$Stem$KEPT_TEXT_EXT"
}

function Get-LaidTextPath {
    <# 문서 자리 글의 경로 — 그 문서의 자리 폴더 + 「<Stem>.md」. 셈 #>
    param([string]$Name, [string]$Print, [string]$Stem)
    return (Join-Path (Get-KeptShotDir -Name $Name -Print $Print) (Get-LaidName -Stem $Stem))
}

function Save-PlacedText {
    <# 재료의 글을 문서 자리의 「<Stem>.md」로 남긴 꼴(Write-KeptFile)로 쓰고 그 경로를 낸다 — 폴더가 없으면 짓는다. 못 쓰면 던진다.
       남긴 자리 #>
    param([string]$Dir, [string]$Stem, [string]$Line = '', [string]$Source = '', [string]$Text = '')
    [void](New-Item -ItemType Directory -Path $Dir -Force)
    $path = Join-Path $Dir (Get-LaidName -Stem $Stem)
    Write-KeptFile -Path $path -Line $Line -Source $Source -Text $Text
    return $path
}

function Find-LaidText {
    <# 앞서 놓은 글 → @{ Path; Line; Text } — 이름이 없으면(Stem 이 빔) 그 지문의 온 판 글(Find-KeptText), 있으면 문서 자리의 「<Stem>.md」.
       없으면 $null · 던지지 않는다. 조회(남긴 자리) #>
    param([string]$Print, [string]$File, [string]$Stem)
    if (-not $Stem) { return (Find-KeptText -Print $Print -Name $File) }
    return (Read-KeptFile -Path (Get-LaidTextPath -Name ([IO.Path]::GetFileName($File)) -Print $Print -Stem $Stem) -Name $File)
}

function Find-LaidSides {
    <# 앞서 놓은 평문 파일 — 문서 자리의 「<SideStem><꼬리>」 가운데 있는 것마다 @{ Path; Tag(쪽 고름의 「.p<쪽>」 · 아니면 빈 글) }(-Suffixes
       차례 · 꼬리는 「.xlsx」 · 「.p2.docx」 꼴). 조회(남긴 자리) #>
    param([string]$Print, [string]$File, [string]$SideStem, [string[]]$Suffixes = @())
    $dir = Get-KeptShotDir -Name ([IO.Path]::GetFileName($File)) -Print $Print
    foreach ($suffix in $Suffixes) {
        $side = Join-Path $dir "$SideStem$suffix"
        if (Test-Path -LiteralPath $side -PathType Leaf) { @{ Path = $side; Tag = [IO.Path]::GetFileNameWithoutExtension($suffix) } }
    }
}

function Get-PlaceHoldings {
    <# 문서 하나의 자리에 무엇이 놓였나 — 폴더의 파일 이름과 곁의 온 판 글을 보고 센다(따로 적은 기록이 없다). 조회(남긴 자리).
       내는 것: @{ Dir; Whole = 지금 꼴의 온 판 글 경로 · 없으면 $null; Outline = 구조 한 장의 파일 이름 · 없으면 $null; Reads; Plain(평문 파일);
       Pictures(남긴 그림으로 치는 것 — Test-KeptShotName) } #>
    param([string]$Name, [string]$Print)
    $dir = Get-KeptShotDir -Name $Name -Print $Print
    $whole = Find-KeptText -Print $Print -Name $Name
    $files = @()
    try { if (Test-Path -LiteralPath $dir -PathType Container) { $files = @(Get-ChildItem -LiteralPath $dir -File -ErrorAction Stop | ForEach-Object { $_.Name }) } } catch { }
    $outline = Get-LaidName -Stem $PLACE_OUTLINE
    return @{
        Dir = $dir
        Whole = $(if ($whole) { $whole.Path } else { $null })
        Outline = $(if ($files -contains $outline) { $outline } else { $null })
        Reads = @($files | Where-Object { $_ -like (Get-LaidName -Stem "$PLACE_READ.*") }).Count
        Plain = @($files | Where-Object { $_ -like "$PLACE_PLAIN.*" -and $PLAIN_EXT.Values -contains [IO.Path]::GetExtension($_) }).Count
        Pictures = @($files | Where-Object { Test-KeptShotName $_ }).Count
    }
}

# ── 남긴 그림 — 같은 바이트의 문서에서 앞서 뜬 그림은 앱을 다시 안 띄우고 그 그림으로 답한다 ──────────────────
# 자리는 남긴 글자 곁의 폴더 「파일 이름.지문」이다. 그림의 이름과 무엇을 떴나의 기록은 뜨는 손이 든다
function Get-KeptShotDir {
    # 그 지문의 그림 폴더 경로 — 이미 있으면 그것(이름이 달라도 지문이 같으면 같은 문서다), 없으면 「이름.지문」 자리. 짓지는 않는다
    param([Parameter(Mandatory = $true)][string]$Name, [Parameter(Mandatory = $true)][string]$Print)
    $dir = Get-KeptTextDir
    try {
        if (Test-Path -LiteralPath $dir -PathType Container) {
            $hit = Get-ChildItem -LiteralPath $dir -Directory -Filter "*.$Print" -ErrorAction Stop | Sort-Object Name | Select-Object -First 1
            if ($hit) { return $hit.FullName }
        }
    } catch { }
    return (Join-Path $dir ('{0}.{1}' -f $Name, $Print))
}

function Get-DocKeepDir {
    <# 문서 하나의 남긴 그림 자리 — 그 파일 바이트의 지문으로 찾는다(짓지 않는다). 쥔 파일이면 던진다(Get-KeptPrint). 파일 · 남긴 자리 #>
    param([string]$LiteralPath)
    return (Get-KeptShotDir -Name ([IO.Path]::GetFileName($LiteralPath)) -Print (Get-KeptPrint -LiteralPath $LiteralPath))
}

function Format-EdgeTag([int]$MaxEdge) {
    <# 남긴 그림 이름의 긴 변 꼬리 「.e<긴 변>」 — 긴 변을 안 줬으면(0) 빈 글이다(줄이는 손의 기본 눈금이라 달 값이 없다). 셈 #>
    if ($MaxEdge -gt 0) { return ".e$MaxEdge" }
    return ''
}

function Test-KeptShotName([string]$Name) {
    <# 남긴 그림으로 칠 이름인가 — 줄인 WebP 만이다. 셈 #>
    return ($Name -like "*$KEPT_SHOT_EXT")
}

function Open-DocKeepDir {
    <# 문서 하나의 남긴 그림 자리를 짓고 그 경로를 낸다 — 못 지으면 경고하고(말 $Failed 는 부르는 손의 것 · {0} 에 까닭) $null 을 낸다
       (이번에는 남기지 않고 뜬다). 남긴 자리 #>
    param([string]$LiteralPath, [string]$Failed)
    try {
        $dir = Get-DocKeepDir -LiteralPath $LiteralPath
        [void](New-Item -ItemType Directory -Path $dir -Force)
        return $dir
    } catch {
        Write-Warning ($Failed -f $_.Exception.Message)
        return $null
    }
}

function Remove-KeptShots {
    <# 다시 뜨는 판(-NoKeep) — 문서 하나의 남긴 그림 자리에서 이름이 무늬(정규식) $Match 에 맞는 파일을 걷는다. 안 걷으면 잘못 떠서
       남은 그림이 다음 부름에 다시 답으로 나온다. 못 걷으면 경고한다(말 $Failed 는 부르는 손의 것). 남긴 자리 #>
    param([string]$LiteralPath, [string]$Match, [string]$Failed)
    try {
        $dir = Get-DocKeepDir -LiteralPath $LiteralPath
        if (Test-Path -LiteralPath $dir -PathType Container) {
            Get-ChildItem -LiteralPath $dir -File | Where-Object { $_.Name -match $Match } | Remove-Item -Force
        }
    } catch {
        Write-Warning ($Failed -f $_.Exception.Message)
    }
}

# ── 남기지 않는 판의 그림 자리 · -OutDir 로 베끼기 — 그림을 뜨는 손 둘이 같은 꼴로 쓴다 ──────────────────

function Get-TempShotDir {
    <# 남기지 않는 판에 그림을 놓을 임시 자리 「<임시 폴더>\<하위 폴더>\<이름>-<시각>」을 짓는다 — 짓기만 하고 폴더는 안 만든다.
       현재 폴더로 떨구면 그 폴더가 저장소이거나 표본 폴더일 때 산출물이 섞인다. 셈(시계) #>
    param([string]$Sub, [string]$Stem)
    return (Join-Path ([IO.Path]::GetTempPath()) ("{0}\{1}-{2}" -f $Sub, $Stem, (Get-Date -Format 'yyyyMMdd-HHmmss')))
}

function Open-ShotOutDir {
    <# 뜬 그림을 놓을 폴더 — 남기는 판은 남긴 자리 $KeepDir, 아니면 -OutDir(없으면 임시 자리 $Sub\<$Stem>-<시각>)를 지어 그 온전한
       경로. 파일 #>
    param([string]$KeepDir, [string]$OutDir, [string]$Sub, [string]$Stem)
    if ($KeepDir) { return $KeepDir }
    if (-not $OutDir) { $OutDir = Get-TempShotDir -Sub $Sub -Stem $Stem }
    return (New-Item -ItemType Directory -Path $OutDir -Force).FullName
}

function Resolve-ShotCopyDir {
    <# 남긴 자리에서 떴고 -OutDir 를 받았으면 그 폴더를 짓고 온전한 경로를 낸다 — 아니면 $null(베끼지 않는다). 파일 #>
    param([string]$KeepDir, [string]$OutDir)
    if (-not ($KeepDir -and $OutDir)) { return $null }
    return (New-Item -ItemType Directory -Path $OutDir -Force).FullName
}

function Copy-ShotFile {
    <# 남긴 그림 하나를 베낄 폴더에 그 이름으로 베끼고 베낀 경로를 낸다. 파일 #>
    param([string]$Source, [string]$Dir, [string]$Name)
    $dest = Join-Path $Dir $Name
    Copy-Item -LiteralPath $Source -Destination $dest -Force
    return $dest
}

# ── 평문 파일을 놓기 — 문서 자리 · -OutDir ──────────────────

function Copy-PlainFile {
    <# 지은 · 놓인 평문 파일을 폴더의 「<이름><평문 확장자>」로 베끼고(폴더가 없으면 짓는다) 그 경로를 낸다 — 문서 자리에는 이름이 재료
       이름(「plain.<고름>」 · 쪽 고름이면 「.p<쪽>」 꼬리까지), -OutDir 에는 파일 이름(「a.xlsx」 → 「a.xlsx.xlsx」)이다. 파일 #>
    param([string]$Source, [string]$Dir, [string]$Name)
    [void](New-Item -ItemType Directory -Path $Dir -Force)
    $path = Join-Path $Dir ($Name + [IO.Path]::GetExtension($Source))
    Copy-Item -LiteralPath $Source -Destination $path -Force
    return $path
}

# ── 그림 줄이기 — 뜬 PNG 를 씨앗의 줄이는 손으로 무손실 WebP 로 ──────────────────────────────────

function New-ShotPathMap {
    <# PNG 경로마다 나갈 경로를 그 PNG 자신으로 둔 해시 — 줄이기 전의 나갈 자리다. 셈 #>
    param([string[]]$Png = @())
    $map = @{}
    foreach ($shot in $Png) { $map[$shot] = $shot }
    return $map
}

function Get-WebpPath {
    <# PNG 경로의 WebP 짝 경로(확장자만 바꾼다). 셈 #>
    param([string]$Png)
    return [System.IO.Path]::ChangeExtension($Png, $KEPT_SHOT_EXT)
}

function Find-ShrinkTool {
    <# 줄이는 손(씨앗 _shrink.py)의 경로 — 홈의 씨앗, 없으면 저장소의 자리(이 폴더에서 네 층 위). 못 찾으면 $null. 조회(파일) #>
    @(
        (Join-Path $HOME $SHRINK_HOME_SEED),
        (Join-Path $PSScriptRoot '..\..\..\..\seeds\check\_check\_shrink.py')
    ) | Where-Object { Test-Path -LiteralPath $_ } | Select-Object -First 1
}

function Remove-StaleWebp {
    <# 그 PNG 짝의 WebP 가 앞서 남아 있으면 지운다 — 지웠거나 없으면 $null, 못 지웠으면 그 까닭 글. 파일.
       ⚠ 줄였나를 WebP 가 생겼나로 가르므로 넘기기 전에 지운다 — 안 지우면 줄이는 손이 통째로 진 판에 앞서 남은 그림이 줄인 것으로 세어진다 #>
    param([string]$Webp)
    try {
        if (Test-Path -LiteralPath $Webp) { Remove-Item -LiteralPath $Webp -Force }
        return $null
    } catch { return $_.Exception.Message }
}

function Clear-StaleWebps {
    <# 줄일 PNG 마다 짝 WebP 의 앞서 남은 것을 걷고, 걷은(또는 없던) PNG 만 낸다 — 못 걷은 것은 경고하고 줄이지 않는다. 파일 #>
    param([string[]]$Png = @())
    foreach ($shot in $Png) {
        $webp = Get-WebpPath $shot
        $stuck = Remove-StaleWebp -Webp $webp
        if ($stuck) { Write-Warning ($SHRINK_STALE_LEFT -f $stuck, $webp); continue }
        $shot
    }
}

function Get-ShrinkBundles {
    <# 줄일 PNG 들을 줄이는 손 한 번씩에 넘길 묶음으로 가른다 — 한 폴더의 그림을 그 폴더에서 이름만으로 넘기고(경로째 넘기면 명령 줄이
       금세 찬다), 폴더가 바뀌거나 글자 한도($SHRINK_ARGS_MAX_CHARS)를 넘을 때만 묶음이 갈린다. 셈.
       내는 것: 묶음 @{ Dir; Pairs = (PNG 이름, WebP 이름, …); Chars } 들 #>
    param([string[]]$Png = @())
    $bundle = $null
    foreach ($shot in $Png) {
        $webp = Get-WebpPath $shot
        $shotDir = [System.IO.Path]::GetDirectoryName($shot)
        if (-not $shotDir) { $shotDir = (Get-Location).ProviderPath }
        # 이름 앞의 「.\」 — 「-」 로 시작하는 이름이 줄이는 손의 인자 이름으로 읽히지 않는다
        $pair = @(('.\' + [System.IO.Path]::GetFileName($shot)), ('.\' + [System.IO.Path]::GetFileName($webp)))
        $cost = $pair[0].Length + $pair[1].Length + 6    # 짝 하나가 명령 줄에서 차지하는 글자 — 따옴표와 빈칸까지
        if ($null -eq $bundle -or $bundle.Dir -ne $shotDir -or ($bundle.Chars + $cost) -gt $SHRINK_ARGS_MAX_CHARS) {
            if ($null -ne $bundle) { $bundle }
            $bundle = @{ Dir = $shotDir; Pairs = @(); Chars = 0 }
        }
        $bundle.Pairs += $pair
        $bundle.Chars += $cost
    }
    if ($null -ne $bundle) { $bundle }
}

function Invoke-ShrinkBundle {
    <# 묶음 하나를 줄이는 손 한 번에 넘긴다 — 그 폴더로 옮겨 이름만으로. 종료 값은 안 본다(한 짝이 져도 남은 짝은 구워지므로 결과는
       짝마다 파일로 가른다). 못 띄우면 경고한다. 프로세스 #>
    param([string]$Shrink, $Bundle, [int]$MaxEdge = 0)
    $edge = @()
    if ($MaxEdge -gt 0) { $edge = @('--max-edge', $MaxEdge) }
    $pairs = $Bundle.Pairs
    Push-Location -LiteralPath $Bundle.Dir
    try { python -X utf8 $Shrink --batch @pairs @edge | Out-Null }
    catch { Write-Warning ($SHRINK_LAUNCH_FAILED -f $_.Exception.Message) }
    finally { Pop-Location }
}

function Complete-ShrinkResults {
    <# 넘긴 PNG 마다 WebP 짝이 생겼으면 PNG 를 지우고 나갈 경로를 WebP 로 바꾼다 — 못 줄인 그림의 수를 낸다. 파일 #>
    param([string[]]$Png = @(), [hashtable]$Converted)
    $lost = 0
    foreach ($shot in $Png) {
        $webp = Get-WebpPath $shot
        if (Test-Path -LiteralPath $webp) {
            Remove-Item -LiteralPath $shot -Force
            $Converted[$shot] = $webp
        } else { $lost++ }
    }
    return $lost
}

function Convert-ShotsToWebp {
    <# 뜬 PNG 들을 줄이는 손(씨앗 _shrink.py --batch)으로 무손실 WebP 로 바꾸는 걸음을 엮는다 — 줄이는 손 찾기 → 짝마다 남은 WebP 걷기 →
       묶음 셈 → 묶음마다 부르기 → 결과 가르기. 받는 것: -Png 경로들 [-MaxEdge 줄인 뒤 긴 변]. 내는 것: PNG 경로 → 나갈 경로(못 줄였으면
       그 PNG) 해시. 못 줄인 그림은 경고하고 PNG 그대로 둔다 #>
    param([string[]]$Png = @(), [int]$MaxEdge = 0)
    $converted = New-ShotPathMap -Png $Png
    if ($Png.Count -eq 0) { return $converted }
    $shrink = Find-ShrinkTool
    if (-not $shrink) {
        Write-Warning ($SHRINK_MISSING -f $SHRINK_HOME_SEED)
        return $converted
    }
    $sent = @(Clear-StaleWebps -Png $Png)
    foreach ($bundle in @(Get-ShrinkBundles -Png $sent)) { Invoke-ShrinkBundle -Shrink $shrink -Bundle $bundle -MaxEdge $MaxEdge }
    $lost = Complete-ShrinkResults -Png $sent -Converted $converted
    if ($lost -gt 0) { Write-Warning ($SHRINK_LOST -f $lost) }
    return $converted
}
