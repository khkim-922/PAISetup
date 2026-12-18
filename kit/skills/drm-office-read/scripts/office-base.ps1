<#
    drm-office-read 의 바탕 — 확장자 표 · 파일 머리 읽기 · 문서함 문 · 번호 고름 · 글 밖 셈 · 숨긴 시트를 든다.
    앱 띄우기 · Job · 멈춤 지킴 · 클립보드 한 판은 씨앗의 빌린 사본(office-launch.ps1 · office-job.ps1 · office-stall.ps1 ·
    office-clipboard.ps1)을 여기서 싣고, 열기 · 끝내기 · 끝 정리는 세션 조각(office-session.ps1)이 싣는다.
    실으면 곁의 값 파일 handler.json 에서 확장자 표를, answer.json 에서 답의 꼴을 읽고(못 읽거나 비면 던진다) Job · 창 C# 형을 한 번
    짓는 것 말고는 아무것도 안 돈다 — 클립보드의 C# 형은 처음 부를 때 짓는다.
    싣개 office-read.ps1 이 값 자리 다음에 싣고, 그림 뜨는 입구 둘(capture_pages.ps1 · capture_slides.ps1)과 입히는 손의 -Open(change_doc.ps1)도 싣는다.
#>

# 띄우기 · Job · 멈춤 지킴 · 클립보드 한 판(그림 뜨기와 덱 벗기기가 함께 쓴다) — 씨앗의 빌린 사본이다(진본 seeds/office/). 실으면 Job · 창
# C# 형을 한 번 짓는다 — 클립보드 형은 처음 부를 때 짓는다
. (Join-Path $PSScriptRoot 'office-job.ps1')
. (Join-Path $PSScriptRoot 'office-launch.ps1')
. (Join-Path $PSScriptRoot 'office-stall.ps1')
. (Join-Path $PSScriptRoot 'office-clipboard.ps1')

# ── 확장자 표 — 곁의 값 파일 handler.json 의 handler 를 해시로 싣는다 ────────────────────────
# 못 읽거나 표가 비면 싣는 자리에서 던진다 — 빈 표로 서서 모든 파일을 「못 읽는 꼴」로 세는 것보다 깨진 설치를 바로 드러낸다
$HANDLER = @{}
$handlerTable = (Get-Content -LiteralPath $HANDLER_FILE -Raw -Encoding UTF8 -ErrorAction Stop | ConvertFrom-Json).$HANDLER_KEY
if ($handlerTable) {
    foreach ($pair in $handlerTable.PSObject.Properties) { $HANDLER[$pair.Name] = [string]$pair.Value }
}
Remove-Variable handlerTable
if ($HANDLER.Count -eq 0) { throw "확장자 표가 없다: $HANDLER_FILE 의 $HANDLER_KEY — 스킬 drm-office-read 를 다시 깐다" }

# ── 답의 꼴 — 곁의 값 파일 answer.json 의 값(못 읽거나 빠지면 던진다) ────────────────────────
$answerShape = Get-Content -LiteralPath $ANSWER_FILE -Raw -Encoding UTF8 -ErrorAction Stop | ConvertFrom-Json
$UNREADABLE_HEAD, $SCAN_SHOT_NAME, $OUTLINE_HEAD = $answerShape.unreadable_head, $answerShape.scan_shot_name, $answerShape.outline_head
# 읽을 글 파일의 확장자(.md 다 — Fasoo 는 .txt · .csv 는 감싸고 .md · .json 은 평문으로 둔다) · 남긴 파일에서 머리와 글자를 가르는 줄 ·
# 워드 쪽 고름의 평문 꼬리 — 문서함 손이 같은 값으로 -OutDir 의 글 · 곁 파일을 고르고 제 남긴 글을 짓는다
$KEPT_TEXT_EXT, $KEPT_SPLIT, $PLAIN_PAGE_TAG = $answerShape.text_ext, $answerShape.kept_split, $answerShape.plain_page_tag
# 읽을 글의 쪽 · 장 · 시트 머리(본문 조각은 다 이 머리로 시작한다) · 칸 안 줄 나눔 — 워드 · 엑셀 본문을 짓는 plain_text.py 도 같은 값을 읽는다
$PART_HEAD, $CELL_BREAK = $answerShape.part_head, $answerShape.cell_break
# 남긴 글의 꼴의 판 — 남긴 파일 둘째 줄 끝에 「 · 꼴 N」 으로 적고, 읽는 꼴의 글은 이 판이 아니면 낡은 것으로 다시 읽는다(Test-StaleText).
# 읽을 글의 꼴이 바뀌면 answer.json 에서 올린다 — 문서함 손도 같은 값으로 제 남긴 글의 낡음을 가른다
$KEPT_TEXT_FORMAT = [int]$answerShape.text_format
if ($KEPT_TEXT_FORMAT -lt 1) { throw "답의 꼴에 text_format 이 없다: $ANSWER_FILE — 스킬 drm-office-read 를 다시 깐다" }
# 앱 → 벗긴 평문 파일의 확장자 — 문서함 손이 같은 값으로 -OutDir 의 곁 파일을 고른다
$PLAIN_EXT = @{}
if ($answerShape.plain_ext) { foreach ($pair in $answerShape.plain_ext.PSObject.Properties) { $PLAIN_EXT[$pair.Name] = [string]$pair.Value } }
Remove-Variable answerShape
if (-not ($UNREADABLE_HEAD -and $SCAN_SHOT_NAME -and $OUTLINE_HEAD -and $PLAIN_EXT.Count -and $KEPT_TEXT_EXT -and $KEPT_SPLIT -and $PLAIN_PAGE_TAG -and $PART_HEAD -and $CELL_BREAK)) { throw "답의 꼴이 다 안 섰다: $ANSWER_FILE — 스킬 drm-office-read 를 다시 깐다" }

# 「글 밖」 셈에서 묻다 진 항목의 값 — 0(없다)과 다른 「모른다」. 0 으로 두면 「글자가 전부다」로 읽혀 그림을 안 뜬다. 머리 줄 꼬리 ·
# 벗기기가 이 값을 「못 셌다」로 이른다
$VISUAL_UNCOUNTED = -1

function Get-ExtensionApp {
    <# 경로의 확장자를 여는 앱 이름(Word · Excel · PPT)을 확장자 표에서 찾는다 — 표에 없으면 $null. 셈 #>
    param([string]$LiteralPath)
    return $HANDLER[[System.IO.Path]::GetExtension($LiteralPath).ToLower()]
}

function Test-PdfPath {
    <# 경로의 확장자가 .pdf 인가 — PDF 는 워드가 변환해 연다(안내창 값을 먼저 본다). 셈 #>
    param([string]$LiteralPath)
    return ([System.IO.Path]::GetExtension($LiteralPath).ToLower() -eq '.pdf')
}

function Read-HeadBytes {
    <# 파일 머리 $Count 바이트. 오피스가 열어 쥔 파일도 읽게 쓰기 · 지우기를 함께 허락해 연다 —
       `ReadAllBytes` 는 그 파일에서 공유 위반으로 진다. #>
    param([string]$LiteralPath, [int]$Count)
    $fs = [System.IO.File]::Open($LiteralPath, 'Open', 'Read', 'ReadWrite, Delete')
    try {
        $buf = New-Object byte[] $Count
        $n = 0
        while ($n -lt $Count) { $r = $fs.Read($buf, $n, $Count - $n); if ($r -le 0) { break }; $n += $r }
        if ($n -lt $Count) { $buf = if ($n -eq 0) { [byte[]]@() } else { $buf[0..($n - 1)] } }
        return ,[byte[]]$buf
    } finally { $fs.Dispose() }
}

# ── 번호 고름 — 글자 뽑기의 -Slides · -Pages 와 그림을 뜨는 손 둘(capture_pages.ps1 의 -Pages · capture_slides.ps1 의 -Slides)이
# 같은 꼴(쉼표 · 공백으로 나눈 번호)을 받는다 — 그 꼴은 풀기(ConvertTo-NumberList) 한 자리가 가린다 ──────────

function ConvertTo-NumberList {
    <# 쉼표나 공백으로 나눈 번호 고름 → 정수 열(준 차례 · 겹친 번호는 한 번). 번호가 아닌 낱말이 있으면 그 낱말을 대며 던진다 — 조용히
       버리면 일부만 뜬다. 빈 고름은 빈 열이고 그 뜻과 범위 밖 가름은 부르는 쪽 몫이다. $Name 은 실패 문구에 대는 인자 이름이다 #>
    param([string]$Value, [Parameter(Mandatory = $true)][string]$Name)
    $list = @()
    foreach ($token in ($Value -split '[,\s]+' | Where-Object { $_ })) {
        if ($token -notmatch '^\d+$') {
            throw "-$Name 는 쉼표나 공백으로 나눈 번호만 받는다(예: 1,3,5 — 범위는 번호를 낱낱이 적는다) — 번호가 아닌 낱말: $token"
        }
        $parsed = [int]$token
        if ($list -notcontains $parsed) { $list += $parsed }
    }
    return $list
}

function ConvertTo-RangeList {
    <# 시트 안 범위 고름(/ 로 이은 「시트!A1 주소」)을 고름 열로 푼다 — 마지막 ! 앞이 시트 이름(시트 이름에 ! 가 들 수 있다 · 엑셀 표기의
       작은따옴표 「'시트'!A1」 은 벗긴다), 뒤가 주소다. ! 가 없거나 앞뒤가 빈 고름이면 그 고름을 대며 던진다. 주소가 엑셀이 읽는 꼴인가는
       시트를 연 뒤 엑셀이 가른다. 셈. 내는 것: 고름마다 @{ Sheet; Address; Text } #>
    param([string]$Value)
    foreach ($text in ($Value -split '/' | Where-Object { $_ })) {
        $at = $text.LastIndexOf('!')
        if ($at -lt 1 -or $at -eq $text.Length - 1) { throw ($RANGE_NO_SHEET -f $text) }
        $sheet = $text.Substring(0, $at)
        if ($sheet.Length -ge 2 -and $sheet.StartsWith("'") -and $sheet.EndsWith("'")) { $sheet = $sheet.Substring(1, $sheet.Length - 2).Replace("''", "'") }
        @{ Sheet = $sheet; Address = $text.Substring($at + 1); Text = $text }
    }
}

function Test-Picked {
    <# 고른 것 가운데 하나인가 — 고름이 비면 다 고른 것이다. 셈 #>
    param([object[]]$Picked = @(), $Item)
    return (-not $Picked.Count -or $Picked -contains $Item)
}

function Assert-PickInRange {
    <# 고른 번호가 다 1 ~ 수 안인지 보고, 아니면 범위 밖 번호와 단위 낱말(쪽 · 장)을 넣어 던진다. 셈 #>
    param([int[]]$Picked = @(), [int]$Count, [string]$Unit)
    $outside = @($Picked | Where-Object { $_ -lt 1 -or $_ -gt $Count })
    if ($outside.Count) { throw ($PICK_OUTSIDE -f $Unit, ($outside -join ', '), $Count) }
}

function Get-EcmDocsRoot {
    # 문서함 에이전트가 받은 파일을 두는 자리 — company-ecm 손의 agent_docs_root 와 같은 차례(환경변수 → 값 파일)로
    # 읽는다. 환경변수가 없는데 값 파일을 못 읽거나 열쇠가 비면 $ECM_PLACES_BROKEN 으로 던진다 — 받은 파일인지 모르는 판은 문을 닫는다
    $fromEnv = "$([Environment]::GetEnvironmentVariable($ECM_DOCS_ROOT_ENV))".Trim()
    if ($fromEnv) { return $fromEnv }
    try {
        $value = "$((Get-Content -LiteralPath $ECM_PLACES -Raw -Encoding UTF8 -ErrorAction Stop | ConvertFrom-Json).$ECM_PLACES_KEY)".Trim()
        if (-not $value) { throw "열쇠 $ECM_PLACES_KEY 가 비었다" }
    } catch { throw ($ECM_PLACES_BROKEN -f $ECM_PLACES, $_.Exception.Message) }
    return $value
}

function Assert-EcmGateOpen {
    <# 그림을 뜨는 손의 문서함 문 — 받는 자리 밑의 파일을 깃발(-Gated) 없이 주면 「파일 이름 — 거절 말」로 던진다. 앱을 띄우기 전에
       부른다(등급을 모르는 문서함 받은 파일은 안 연다). 글자 뽑기는 던지지 않고 실패 줄로 세므로 이것을 안 쓴다. 셈 #>
    param([string]$LiteralPath, [bool]$Gated)
    if (-not $Gated -and (Test-EcmAgentFile -LiteralPath $LiteralPath -Root (Get-EcmDocsRoot))) {
        throw "$([System.IO.Path]::GetFileName($LiteralPath)) — $ECM_REFUSAL"
    }
}

function Test-EcmAgentFile {
    # 그 경로가 받는 자리($Root — 부르는 쪽이 Get-EcmDocsRoot 로 한 번 읽어 준다) 밑인가. 자리를 모르거나 경로를 못 풀면 거짓
    param([Parameter(Mandatory = $true)][string]$LiteralPath, [string]$Root)
    if (-not $Root) { return $false }
    try {
        $full = [IO.Path]::GetFullPath($LiteralPath)
        $base = [IO.Path]::GetFullPath($Root).TrimEnd([char[]]'\/') + [IO.Path]::DirectorySeparatorChar
    } catch { return $false }
    return $full.StartsWith($base, [StringComparison]::OrdinalIgnoreCase)
}

# ── 읽는 조각들이 함께 쓰는 셈 — 글 밖 세기(read-word.ps1 · strip.ps1 의 Measure-*Visual 이 쓰는 Add-Count) · 빈 글 · 숨은 시트 가림 ──
# 「글로 담기지 않는 것이 몇 개 있나」를 문서 자신에게 묻는다 — 0 이면 그림이 필요 없다(글자 수로 못 가르는 까닭은 references/DESIGN.md).
# 판의 차이로 없는 속성은 던지지 않고 빈 값으로 와 0 이다. 묻다 진 항목은 0 과 다른 값($VISUAL_UNCOUNTED — 이 파일 머리)으로 남는다.
# 열쇠는 영어(머리말의 계약)다
function Add-Count {
    <# -Get 이 센 수를 -Into 의 -Key 에 더한다(0 이면 열쇠를 안 세운다). -Get 이 던지면 그 열쇠는 $VISUAL_UNCOUNTED 가 되고, 한 번 못 센
       열쇠는 뒤의 셈이 더해지지 않는다(일부만 센 합은 수가 아니다). 셈 #>
    param([hashtable]$Into, [string]$Key, [scriptblock]$Get)
    try { $v = [int](& $Get) } catch { $Into[$Key] = $VISUAL_UNCOUNTED; return }
    if ($Into[$Key] -eq $VISUAL_UNCOUNTED -or $v -le 0) { return }
    $Into[$Key] = [int]$Into[$Key] + $v
}

function Test-TextEmpty {
    <# 받은 글에 글자 · 숫자가 하나도 없나(쪽 나눔 · 문단 끝만이면 참) — 스캔본일 수 있다는 표지다. 가르는 일은 사람에게 묻는다. 셈 #>
    param([string]$Text)
    return ($Text -notmatch '[\p{L}\p{N}]')
}

function Get-ExcelSheetVisible {
    <# 시트의 보이기 값(-1 보임 · 0 숨김 · 2 아주 숨김) — 못 읽으면 $null(속성 받기가 지면 던지지 않고 빈 값이 온다 — [int] 로 바꾸면 0
       「숨김」이 된다). 조회(시트) #>
    param($Sheet)
    try { $visible = $Sheet.Visible } catch { return $null }
    if ($null -eq $visible) { return $null }
    return [int]$visible
}

function Test-ExcelSheetHidden {
    <# 시트의 보이기 값이 「보임」이 아닌가 — 숨김 · 아주 숨김이면 참, 보이면 거짓, 못 읽으면 $null. 못 읽은 판을 어떻게 이를지는 부르는
       쪽이 가른다. 조회(시트) #>
    param($Sheet)
    $visible = Get-ExcelSheetVisible $Sheet
    if ($null -eq $visible) { return $null }
    return ($visible -ne $XL_SHEET_VISIBLE)
}
