<#
.SYNOPSIS
    워드 · PDF 의 쪽, 워드의 표, 엑셀의 시트 · 차트 · 그림 · 도형을 그림 파일로 뜬다 — 엑셀 시트가 몇 행 · 몇 열을 넘으면 안 뜨나, 숨긴 것과 못 뜬 것을 뭐라고 알리나, 같은 부름이면 앞서 뜬 그림으로 답하기가 여기서 정해지고, PDF 의 쪽은
    `acrobat-pages` 가, 덱의 장은 `capture_slides` 가 받는다.

.DESCRIPTION
    워드 · PDF 는 쪽마다, 엑셀은 시트 탭 차례대로 시트째 차트 · 시트 사용 영역 · 시트 위 도형마다, 워드의 표는 표마다 한 장을 떠서
    줄인 WebP 로 낸다(-Width 는 그리는 폭 · 못 줄이면 PNG). 원본을 저장하거나 DRM 을 풀지 않는다 — 디스크를 안 거치는 길이다(references/DESIGN.md).
    PDF 는 워드로 변환하지 않고 Acrobat(Reader) 창에 그린 쪽을 받는다 — 쪽 번호가 PDF 자신의 쪽이고, 표 그림은 따로 안 뜨며(쪽 그림에
    든다), -Width 대신 화면에 쪽이 통째로 드는 크기다. 그동안 Acrobat 창이 화면 맨 뒤에 떴다 닫힌다.
    read-drm.ps1 의 글자가 그림 · 도형 · 머리글 · 배치를 놓칠 때 쓴다. 클립보드를 쓰므로 하던 복사는 사라진다.
    워드 · 엑셀의 띄우고 여는 것을 뜨는 걸음은 읽기 입구(read-drm.ps1)와 같은 멈춤 지킴(Invoke-WithStallGuard)이 감싼다 — 앱이 파일에서
    서면 같은 말로 끊는다. PDF(Acrobat) 길은 감싸지 않는다.

    -Pictures 는 엑셀의 차트 · 그림만 하나씩 뜬다. 워드 · 덱의 원본 그림은 뜨지 않는다 — read-drm.ps1 -Plain 이 놓은 평문 파일을 풀어(공식
    안내의 zipfile) media 폴더에서 받는다. 덱의 장은 capture_slides.ps1 이 찍는다. PDF 는 -Pictures 를 안 받는다.

    뜬 그림은 남긴 글자 곁의 폴더에 남기고, 같은 파일을 같은 부름(-Pictures · -Pages · -Width · -MaxEdge)으로 다시 부르면 앱을 안
    띄우고 그 그림으로 답한다. -OutDir 를 주면 그 폴더에도 한 벌 놓아 그 경로를 낸다. -NoKeep 은 남기지도 쓰지도 않고 -OutDir(없으면
    임시 폴더 아래 drm-pages)에만 뜨며, 같은 부름의 기록을 걷는다 — 잘못 떠서 남은 그림은 -NoKeep 한 판으로 물린다.
    내는 것 — 요약 한 줄 뒤 그림마다 한 줄(딱지가 있으면 「경로  ← 딱지」).

    문서함(ECM) 에이전트가 받은 파일은 -EcmGated 없이는 앱을 띄우기 전에 멈춘다 — 그 깃발은 스킬 company-ecm 의 손이 등급 문을 지난
    답에서만 이른다.

.EXAMPLE
    powershell -NoProfile -File capture_pages.ps1 -Path report.pdf
    powershell -NoProfile -File capture_pages.ps1 -Path report.docx -Pages "1,3"
    powershell -NoProfile -File capture_pages.ps1 -Path sales.xlsx -Pages "2"
#>
[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)][string]$Path,
    # 뜰 번호 — 워드 · PDF 는 쪽, 엑셀은 뜰 것(시트째 차트 · 사용 영역 · 도형, -Pictures 면 차트 · 그림)의 차례 번호. 쉼표나 공백으로
    # 여럿(「2,5」), 비우면 전부. 범위 밖 번호가 있으면 멈춘다
    [string]$Pages,
    # 뜬 그림을 한 벌 더 놓을 폴더 — -NoKeep 이면 여기에만 뜬다(안 주면 임시 폴더 아래 drm-pages)
    [string]$OutDir,
    # 그리는 폭(픽셀) — 워드의 쪽 · 표와 엑셀 그림. PDF 는 화면에 쪽이 통째로 드는 크기라 이 값을 안 쓴다
    [ValidateRange(400, 4000)][int]$Width = 1600,
    # 줄인 뒤 긴 변 픽셀 — 안 주면 줄이는 손의 기본 눈금이다. 그림의 값은 치수가 정하므로 작은 글자를 더 크게 봐야 할 때만 올린다
    [ValidateRange(0, 4000)][int]$MaxEdge = 0,
    # 엑셀의 차트 · 그림만 하나씩 뜬다(시트 사용 영역 · 도형은 안 뜬다)
    [switch]$Pictures,
    # 뜬 그림을 남기지도, 남긴 그림을 쓰지도 않는다 — -OutDir(없으면 임시 폴더)에만 뜬다
    [switch]$NoKeep,
    # 문서함(ECM) 에이전트가 받은 파일도 뜬다 — 스킬 company-ecm 의 손이 등급 문을 지난 답에서 이를 때만 준다(office-base.ps1 의 Assert-EcmGateOpen)
    [switch]$EcmGated
)

$ErrorActionPreference = 'Stop'
# 화면 줄은 UTF-8 이다 — 안 걸면 콘솔의 코드 페이지(한국어 윈도우는 949)로 나가, 그것을 UTF-8 로 읽는 셸(Git Bash)에서 그림 경로가 깨진다
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
. (Join-Path $PSScriptRoot 'office-session.ps1')
# 띄우기 · 끝내기 · 남긴 자리와 지문 · 그림 줄이기 · PDF 의 Acrobat 쪽 받기 — 읽는 조각(싣개 office-read.ps1)은 안 싣는다
foreach ($piece in @('office-values.ps1', 'office-base.ps1', 'office-keep.ps1', 'acrobat-pages.ps1')) { . (Join-Path $PSScriptRoot $piece) }
# 낸 경고를 모아 둔다 — 남긴 그림으로 답할 때 그 판의 경고를 다시 내야 빠진 것이 보인다(Save-ShotRecord 가 받는다).
# 같은 이름의 함수가 cmdlet 보다 먼저 잡혀, 이 스크립트와 실은 부품의 경고가 다 여기를 지난다
$Warned = New-Object System.Collections.Generic.List[string]
function Write-Warning([string]$Message) { $Warned.Add($Message); Microsoft.PowerShell.Utility\Write-Warning $Message }
Add-Type -AssemblyName System.Drawing

$PICTURE_KINDS = @('Chart', 'Picture')   # 엑셀에서 「그림만」이 뜨는 갈래
# 엑셀 뜰 것의 갈래 → 딱지의 낱말
$KIND_WORD = @{ Chart = '차트'; Picture = '그림'; Shape = '도형' }
$XL_SCREEN = 1         # CopyPicture Appearance — 화면에 보이는 대로
$XL_PICTURE = -4147    # CopyPicture Format — 벡터 그림(EMF)
$MSO_COMMENT = 4       # Shape.Type — 메모는 그림이 아니라 글이다
$SHEET_PICTURE_MAX_ROWS = 200   # 엑셀 시트를 한 장으로 뜨는 행 수의 한도(넘으면 글자가 못 읽을 만큼 작아져 안 뜨고 알린다) — 값은 상류를 따랐다
$SHEET_PICTURE_MAX_COLS = 40  # 엑셀 시트를 한 장으로 뜨는 열 수의 한도(넘으면 안 뜨고 알린다)
$WD_COLLAPSE_START = 1          # Range.Collapse — 표가 시작하는 자리로 접는다
$WD_PRINT_VIEW = 3              # View.Type — 인쇄 모양(wdPrintView). 쪽 그림은 이 모양에서 쪽마다 선다
$MSO_CHART = 3
$MSO_LINKED_PICTURE = 11
$MSO_PICTURE = 13
$PNG_HEAD = [byte[]](0x89, 0x50, 0x4E, 0x47)   # PNG 파일의 머리 바이트 — 쓴 그림이 PNG 인가를 본다
# 복사한 그림(EMF)이 클립보드에 오르기를 기다리는 한도와 틈(ms) — 앱은 복사한 것을 늦게 올리기도 한다. 한도까지 안 오르면 그 그림은
# 「클립보드가 비었다」로 건너뛴다(DRM 이 복사를 막는 PC 는 그림마다 이만큼 기다린다)
$CLIP_WAIT_MS = 2000  # 복사한 그림이 클립보드에 오르기를 기다리는 한도(ms · 넘으면 그 그림을 건너뛴다)
$CLIP_POLL_MS = 100
# 남긴 그림의 기록 한 장 — 첫 줄이 요약, 그 뒤가 그림 이름(탭 뒤에 딱지)과 이 머리로 시작하는 그 판의 경고다
$SHOT_WARNING = '!'
# 그림 · 기록의 이름 — 번호와 폭 꼬리(남기는 판에서만 「.w<폭>[.e<긴 변>]」)
$SHOT_RECORD_NAME = 'shots-{0}{1}{2}.txt'
$EXCEL_VISUAL_NAME = 'item-{0:D3}{1}.png'
$WORD_PAGE_NAME = 'page-{0:D3}{1}.png'
$WORD_TABLE_NAME = 'table-{0:D2}{1}.png'

# ── 말 — 멈춤 말 · 경고 · 요약 ─────────────────────────────────────────
$DECK_NOT_HERE = ('덱은 이 스크립트가 안 뜹니다 — 장은 capture_slides.ps1 로 찍고, 장 안의 원본 그림은 read-drm.ps1 -Plain 의 평문 .pptx 를 ' +
                  '풀어(zipfile) media 폴더에서 받습니다.')
$WORD_PICTURES_PLAIN = ('워드의 그림만 뜨는 길은 없습니다 — 원본 그림은 read-drm.ps1 -Plain 의 평문 .docx 를 풀어(zipfile) word/media 에서 ' +
                        '받고, 배치는 -Pictures 없이 쪽 그림으로 봅니다.')
$PDF_NO_PICTURES = 'PDF 는 그림만 뜨는 길이 없습니다 — -Pictures 없이 쪽 그림으로 뜹니다.'
$PDF_PAGES_OWN = '쪽은 PDF 자신의 쪽이다(Acrobat 이 그렸다) — read-drm.ps1 의 글은 워드 변환 쪽이라 번호가 어긋날 수 있어, 그림 속 내용으로 맞춘다'
$UNSUPPORTED_FORMAT = '페이지 캡처를 지원하지 않는 형식입니다: {0}'
$RECORD_DROP_FAILED = '앞서 남긴 기록을 못 걷었다({0}) — 다음 부름이 그 그림으로 답할 수 있다'
$KEEP_DIR_FAILED = '남길 자리를 못 지었다({0}) — 이번에는 남기지 않고 뜬다'
$RECORD_SAVE_FAILED = '뜬 것의 기록을 못 남겼다({0}) — 다음에 한 번 더 뜬다'
$KEPT_SHOTS_LINE = '[남긴 그림] {0} — 같은 파일을 같은 부름으로 앞서 떠 앱을 안 띄웠다(다시 뜨려면 -NoKeep)'
$KEPT_WARNING_AGAIN = '앞서 뜰 때 — {0}'
$SUMMARY_PICTURES = '그림 {0}장'
$SUMMARY_PAGES_TABLES = '페이지 {0}장 · 표 {1}장'
$SUMMARY_PAGES = '페이지 {0}장'
$EXCEL_EMPTY = '통합문서에 그림으로 뜰 시트 · 차트 · 그림 · 도형이 없습니다.'
$EXCEL_HIDDEN = '그림 {0} ({1}) 은 숨겨져 있어 건너뜁니다 — 숨긴 것은 그림으로 복사되지 않는다.'
$EXCEL_SHEET_STATE_UNREAD = '시트 {0} 의 보이기 값을 엑셀이 안 줬다(숨었는지 모른다) — 보이는 것으로 보고 떠 본다'
$EXCEL_COPY_FAILED = '그림 {0} ({1}) 을 복사하지 못해 건너뜁니다: {2}'
$EXCEL_CLIPBOARD_EMPTY = '그림 {0} ({1}) — 복사는 됐는데 클립보드에 그림이 없어 건너뜁니다.'
$EXCEL_ALL_EMPTY = '보이는 그림 {0}장이 다 복사는 됐는데 클립보드가 비었습니다 — 보호 문서의 복사를 DRM 이 막는 PC 로 보인다.'
$EXCEL_NO_PICTURES = '통합문서에 뜰 차트 · 그림이 없습니다(고른 번호 안에) — -Pictures 없이 부르면 시트 사용 영역과 도형까지 뜹니다.'
$EXCEL_NONE = '그림을 한 장도 못 떴습니다 — 위 경고를 본다.'
$USED_RANGE_NULL = '쓰인 범위(UsedRange)가 빈 값으로 왔다'
$EXCEL_SHEET_UNREAD ='그림 {0} ({1}) — 엑셀이 그 시트의 쓰인 범위를 안 줘 못 떴습니다(비었는지 모른다): {2}'
$EXCEL_ALL_UNREAD = '그림을 한 장도 못 떴습니다 — 쓰인 범위를 못 읽은 시트 {0} 장이 있다(비었는지 모른다 · 위 경고를 본다).'
$WORD_NO_PAGES = 'Word가 문서 페이지를 만들지 못했습니다.'
$WORD_TABLE_EMPTY = '표 {0} — 복사는 됐는데 클립보드에 그림이 없어 건너뜁니다.'
$WORD_TABLE_FAILED = '표 {0} 를 그림으로 못 떠 건너뜁니다: {1}'
$SHEET_TOO_BIG = '시트 {0} 은 사용 영역이 {1}행 × {2}열이라 그림으로 안 뜬다 — 글자는 read-drm.ps1 이 읽는다.'

# ── 그림 하나 받기 · 쓰기 ──────────────────────────────────────────────

function ConvertTo-PageNumbers([string]$Value, [int]$Count, [string]$Unit = '쪽') {
    # 뜰 번호를 고름에서 푼다 — 비면 전부. 범위 밖 번호가 하나라도 있으면 그 번호를 대며 던진다(읽는 부품의 Assert-PickInRange — 장 찍기 ·
    # 읽기와 같은 정책: 틀린 번호가 조용히 지나가면 부른 쪽은 고른 것을 다 뜬 줄 안다)
    if ([string]::IsNullOrWhiteSpace($Value)) { return @(1..$Count) }
    # 고름을 번호로 푸는 것은 읽는 부품이 든다 — 번호가 아닌 낱말이면 거기서 그 낱말을 대며 던지고, 겹친 번호는 한 번만 온다
    $Numbers = @(ConvertTo-NumberList -Value $Value -Name 'Pages')
    Assert-PickInRange -Picked $Numbers -Count $Count -Unit $Unit
    return $Numbers
}

function ConvertFrom-MetafileBits([byte[]]$Bits, [int]$TargetWidth) {
    # 메타파일 바이트를 폭 $TargetWidth 의 흰 바탕 비트맵으로 그린다
    $Memory = New-Object System.IO.MemoryStream(, $Bits)
    try {
        $Meta = New-Object System.Drawing.Imaging.Metafile($Memory)
        try {
            if ($Meta.Width -le 0 -or $Meta.Height -le 0) { throw '페이지 그림의 치수가 비었습니다.' }
            $Height = [int][Math]::Round($TargetWidth * $Meta.Height / $Meta.Width)
            $Bitmap = New-Object System.Drawing.Bitmap($TargetWidth, $Height)
            $Graphics = [System.Drawing.Graphics]::FromImage($Bitmap)
            try {
                $Graphics.Clear([System.Drawing.Color]::White)
                $Graphics.DrawImage($Meta, (New-Object System.Drawing.Rectangle(0, 0, $TargetWidth, $Height)))
            } finally {
                $Graphics.Dispose()
            }
            return $Bitmap
        } finally {
            $Meta.Dispose()
        }
    } finally {
        $Memory.Dispose()
    }
}

function Test-Png([string]$LiteralPath) {
    <# 파일 머리가 PNG 의 머리($PNG_HEAD)인가. 조회(파일) #>
    # ⚠ 머리 바이트는 열째 온다(Read-HeadBytes 가 감싸 낸다) — @() 로 싸면 열 하나를 든 열이 되어 글자가 「System.Byte[]」 다
    return (((Read-HeadBytes -LiteralPath $LiteralPath -Count $PNG_HEAD.Count) -join ',') -eq ($PNG_HEAD -join ','))
}

# 뜬 비트맵을 PNG 로 쓰고 그 경로를 낸다. 받은 비트맵은 여기서 놓는다. 줄이기는 여기서 안 한다 — 줄이는 손은 프로세스를 띄우므로
# 앱을 다 끝낸 뒤 Complete-Shots 가 뜬 것 전부를 한 번에 줄인다
function Save-Shot($Bitmap, [string]$Target) {
    try { $Bitmap.Save($Target, [Drawing.Imaging.ImageFormat]::Png) } finally { $Bitmap.Dispose() }
    if (-not (Test-Png $Target)) { throw "PNG 머리가 아닌 결과가 생겼습니다: $Target" }
    return $Target
}

function Test-PictureType([int]$Type) {
    <# 도형 꼴 값이 그림인가 — 그림 · 연결된 그림. 셈 #>
    return ($Type -eq $MSO_PICTURE -or $Type -eq $MSO_LINKED_PICTURE)
}

# ── 엑셀의 그림 ─────────────────────────────────────────────────────────

function Get-ShapeKind([int]$Type) {
    <# 엑셀 도형 꼴 값의 갈래 — Chart · Picture · Shape. 셈 #>
    if ($Type -eq $MSO_CHART) { return 'Chart' }
    if (Test-PictureType $Type) { return 'Picture' }
    return 'Shape'
}

# 시트 탭 차례대로 — 시트째 차트는 그 시트 하나가 한 장이고, 일반 시트는 그 위 도형마다 한 장이다.
# 묶은 도형은 묶음 하나가 한 장이다. 숨긴 것은 복사해도 클립보드가 비므로 따로 표시한다.
function Get-ExcelVisuals($Book) {
    $ChartSheets = @{}
    foreach ($Chart in $Book.Charts) { $ChartSheets[$Chart.Name] = $true }
    foreach ($Sheet in $Book.Sheets) {
        $SheetHidden = Test-ExcelSheetHidden $Sheet
        if ($null -eq $SheetHidden) { Write-Warning ($EXCEL_SHEET_STATE_UNREAD -f $Sheet.Name); $SheetHidden = $false }   # 숨었으면 뜨기가 비어 그 경고가 선다
        if ($ChartSheets.ContainsKey($Sheet.Name)) {
            [pscustomobject]@{ Source = $Sheet; Label = "$($Sheet.Name) · 시트째 차트"; Kind = 'Chart'; Hidden = $SheetHidden }
            continue
        }
        # 시트 사용 영역 한 장 — 셀 배치 · 서식 · 병합을 본다(상류에서 빌렸다 · references/SOURCES.md)
        if (-not $SheetHidden) {
            try {
                $Used = $Sheet.UsedRange
                if ($null -eq $Used) { throw $USED_RANGE_NULL }   # 속성 받기가 지면 던지지 않고 $null 이 온다 — 0 행으로 읽으면 말없이 빠진다
                $Rows = [int]$Used.Rows.Count
                $Cols = [int]$Used.Columns.Count
                if ($Rows -gt $SHEET_PICTURE_MAX_ROWS -or $Cols -gt $SHEET_PICTURE_MAX_COLS) {
                    Write-Warning ($SHEET_TOO_BIG -f $Sheet.Name, $Rows, $Cols)
                } elseif ($Rows * $Cols -gt 1) {
                    $Address = ([string]$Used.Address()).Replace('$', '')
                    [pscustomobject]@{ Source = $Used; Label = "$($Sheet.Name)!$Address · 시트"; Kind = 'Sheet'; Hidden = $false }
                }
            } catch {
                # 못 읽은 시트도 자리 하나를 지킨다 — 빼면 그 시트가 말없이 빠지고, 다른 것이 없으면 통합 문서가 「비었다」로 읽힌다
                [pscustomobject]@{ Source = $null; Label = "$($Sheet.Name) · 시트"; Kind = 'Unread'; Hidden = $false; Why = $_.Exception.Message }
            }
        }
        foreach ($Shape in $Sheet.Shapes) {
            if ($Shape.Type -eq $MSO_COMMENT) { continue }
            $Hidden = $SheetHidden
            # 「선택 창」에서 눈을 끈 도형 — 보임을 못 받은 빈 값은 [int] 로 0(끔)이 되니 숨긴 것으로 안 친다(뜨기를 해 보고 진 까닭을 이른다)
            $Visible = $null
            try { $Visible = $Shape.Visible } catch { }
            if ($null -ne $Visible -and [int]$Visible -eq $MSO_FALSE) { $Hidden = $true }
            $Kind = Get-ShapeKind $Shape.Type
            [pscustomobject]@{ Source = $Shape; Label = "$($Sheet.Name)!$($Shape.Name) · $($KIND_WORD[$Kind])"; Kind = $Kind; Hidden = $Hidden }
        }
    }
}

function Test-ExcelVisualWanted {
    <# 이 부름이 그 뜰 것을 뜨나 — -Pictures 면 차트 · 그림만. 번호는 전체 차례 그대로 둔다 — 갈래가 달라도 같은 그림은 같은 번호다. 셈 #>
    param($Item, [bool]$Pictures)
    return (-not $Pictures -or $PICTURE_KINDS -contains $Item.Kind)
}

function Get-CopiedPicture([scriptblock]$Copy) {
    <# 클립보드 한 판(씨앗 Invoke-ClipboardPass — 비우기 → -Copy → 벡터 그림이 오르기를 기다려 받기 → 비우기)의 EMF 바이트 — 안 오르면
       $null. 못 비우거나 복사가 지면 던진다. 끝에 비워 보호 문서의 그림을 클립보드에 안 남긴다. 클립보드 #>
    Invoke-ClipboardPass -Copy $Copy -Take { Wait-ClipboardEmf -TimeoutMs $CLIP_WAIT_MS -PollMs $CLIP_POLL_MS }
}

function Save-ExcelVisual {
    <# 엑셀의 뜰 것 하나를 클립보드로 복사시켜 메타파일을 폭 $TargetWidth 의 PNG 로 쓴다. 클립보드 · 파일.
       내는 것: @{ State = Saved | Failed | Empty; Path } — 못 복사했으면(양식 컨트롤처럼 그림으로 못 내는 것 · 클립보드를 남이 쥐어 못
       비웠다) Failed, 복사는 됐는데 클립보드에 안 오르면 Empty 이고 둘 다 경고한다. 한 장이 비었다고 DRM 으로 단정하지 않는다 — 보이는
       것이 다 비었을 때만 그렇게 말한다 #>
    param($Item, [int]$Number, [string]$Target, [int]$TargetWidth)
    try {
        # Range 는 값을 돌려준다 — 한 판이 복사의 답을 버린다
        $Bits = Get-CopiedPicture -Copy { $Item.Source.CopyPicture($XL_SCREEN, $XL_PICTURE) }
    } catch {
        Write-Warning ($EXCEL_COPY_FAILED -f $Number, $Item.Label, $_.Exception.Message)
        return @{ State = 'Failed' }
    }
    if ($null -eq $Bits) {
        Write-Warning ($EXCEL_CLIPBOARD_EMPTY -f $Number, $Item.Label)
        return @{ State = 'Empty' }
    }
    $Bitmap = ConvertFrom-MetafileBits $Bits $TargetWidth
    return @{ State = 'Saved'; Path = (Save-Shot $Bitmap $Target) }
}

function Assert-ExcelShotsMade {
    <# 엑셀 그림을 한 장도 못 떴으면 까닭 갈래 — 보이는 것이 다 클립보드가 비었다 · 쓰인 범위를 못 읽은 시트가 있다 · 고른 번호에 차트 · 그림이
       없다 · 그 밖 — 를 대며 던진다. 셈 #>
    param([int]$Made, [int]$Empty, [int]$Unread, [bool]$Pictures)
    if ($Made -gt 0) { return }
    if ($Empty -gt 0) { throw ($EXCEL_ALL_EMPTY -f $Empty) }
    if ($Unread -gt 0) { throw ($EXCEL_ALL_UNREAD -f $Unread) }
    if ($Pictures) { throw $EXCEL_NO_PICTURES }
    throw $EXCEL_NONE
}

function Save-ExcelVisuals {
    <# 엑셀 통합문서의 그림을 뜨는 걸음을 엮는다 — 띄우고 열기 → 뜰 것 목록 → 고른 번호마다 하나 뜨기(-Pictures 거르기 · 숨김은 건너뛴다)
       → 닫기 → 하나도 못 떴으면 멈춤. 띄우고 여는 것을 뜨는 걸음 · 그 그림들을 뜬 것을 모두 멈춤 지킴(Invoke-WithStallGuard — -AppPid 는
       이 판이 띄운 그 앱)이 감싼다: 앱은 못 여는 파일에서 오류 없이 몇 분을 서 있다. 내는 것: @{ Path; Label } 들 #>
    param([IO.FileInfo]$File, [string]$Selection, [string]$Out, [string]$Tag, [int]$TargetWidth, [bool]$Pictures, [hashtable]$SpawnedPids, [IntPtr]$Job)
    $Excel = $null
    $BookSession = $null
    $Made = @()
    $Empty = @()
    $Unread = 0
    try {
        $Excel = New-OfficeApp -AppName 'Excel' -SpawnedPids ([ref]$SpawnedPids) -Job $Job
        $AppPid = Get-SpawnedPid -SpawnedPids $SpawnedPids -AppName 'Excel'
        # 지킴이가 본문을 제 자리에서 돌려 본문의 대입은 여기로 안 돌아온다 — 끊겨도 닫기 · 셈이 읽게 본문은 이 표의 칸만 고친다
        $Run = @{ BookSession = $null; Made = @(); Empty = @(); Unread = 0 }
        $body = {
            $Run.BookSession = Open-ReadOnlyBook -App $Excel -LiteralPath $File.FullName
            $Items = @(Get-ExcelVisuals $Run.BookSession.Document)
            if ($Items.Count -lt 1) { throw $EXCEL_EMPTY }
            foreach ($Number in (ConvertTo-PageNumbers $Selection $Items.Count '그림')) {
                $Item = $Items[$Number - 1]
                if (-not (Test-ExcelVisualWanted -Item $Item -Pictures $Pictures)) { continue }
                if ($Item.Hidden) { Write-Warning ($EXCEL_HIDDEN -f $Number, $Item.Label); continue }
                if ($Item.Kind -eq 'Unread') { Write-Warning ($EXCEL_SHEET_UNREAD -f $Number, $Item.Label, $Item.Why); $Run.Unread++; continue }
                $Got = Save-ExcelVisual -Item $Item -Number $Number -Target (Join-Path $Out ($EXCEL_VISUAL_NAME -f $Number, $Tag)) -TargetWidth $TargetWidth
                if ($Got.State -eq 'Saved') { $Run.Made += [pscustomobject]@{ Path = $Got.Path; Label = $Item.Label } }
                elseif ($Got.State -eq 'Empty') { $Run.Empty += $Item.Label }
            }
        }
        Invoke-WithStallGuard -AppPid $AppPid -Job $Job -Body $body | Out-Null
    } finally {
        if ($Run) { $BookSession = $Run.BookSession; $Made = @($Run.Made); $Empty = @($Run.Empty); $Unread = $Run.Unread }
        Close-OwnedDocument $BookSession
        Close-OfficeRun -AppByName @{ Excel = $Excel } -SpawnedPids $SpawnedPids -Job $Job -Paths @($File.FullName)
    }
    Assert-ExcelShotsMade -Made $Made.Count -Empty $Empty.Count -Unread $Unread -Pictures $Pictures
    return $Made
}

# ── 워드의 그림 ──────────────────────────────────────────────────

function Open-WordWindow {
    <# 문서를 앞으로 올려 그 창을 낸다. 워드 문서 #>
    param($Doc)
    $Doc.Activate()
    return $Doc.ActiveWindow
}

function Set-WordPrintView {
    <# 창을 인쇄 모양으로 돌린다 — 이미 그 모양이면 둔다. 워드 문서 #>
    param($Window)
    if ($Window.View.Type -ne $WD_PRINT_VIEW) { $Window.View.Type = $WD_PRINT_VIEW }
}

function Get-WordShotPageCount {
    <# 인쇄 모양 창틀의 쪽 수 — 쪽이 하나도 안 섰으면 던진다. 조회(문서) #>
    param($Pane)
    $Count = [int]$Pane.Pages.Count
    if ($Count -lt 1) { throw $WORD_NO_PAGES }
    return $Count
}

function Get-WordPane($Window) {
    <# 창의 첫 창틀 — 인쇄 모양의 쪽들이 여기 선다. 조회(문서) #>
    return $Window.Panes.Item(1)
}

function Save-WordPages {
    <# 고른 쪽마다 쪽 그림(메타파일)을 받아 폭 $TargetWidth 의 PNG 로 쓰고 그 경로를 낸다. 워드 문서 · 파일 #>
    param($Pane, [int[]]$Selected, [string]$Out, [string]$Tag, [int]$TargetWidth)
    foreach ($Number in $Selected) {
        $Bits = [byte[]]$Pane.Pages.Item($Number).EnhMetaFileBits
        $Bitmap = ConvertFrom-MetafileBits $Bits $TargetWidth
        Save-Shot $Bitmap (Join-Path $Out ($WORD_PAGE_NAME -f $Number, $Tag))
    }
}

function Test-TableOnPages {
    <# 워드 표가 고른 쪽(-Selected) 가운데 하나에서 시작하나 — 표 첫 자리의 쪽 번호로 본다. 조회(워드 문서) #>
    param($Table, [int[]]$Selected)
    $Start = $Table.Range.Duplicate
    $Start.Collapse($WD_COLLAPSE_START)
    return ($Selected -contains [int]$Start.Information($WD_PAGE_NUMBER))
}

function Save-WordTables {
    <# 표마다 클립보드로 받아 PNG 로 쓰고 그 경로를 낸다 — 쪽을 골랐으면(-Pages) 그 쪽에서 시작하는 표만. 표는 EnhMetaFileBits 가 없어
       클립보드로 받는다(쪽 그림보다 크게 본다 · 상류에서 빌렸다 · references/SOURCES.md). 한 표가 지면 경고하고 넘어간다. 워드 문서 · 클립보드 #>
    param($Doc, [int[]]$Selected, [string]$Pages, [string]$Out, [string]$Tag, [int]$TargetWidth)
    $TableCount = [int]$Doc.Tables.Count
    for ($Index = 1; $Index -le $TableCount; $Index++) {
        $Table = $Doc.Tables.Item($Index)
        try {
            if ($Pages -and -not (Test-TableOnPages -Table $Table -Selected $Selected)) { continue }
            $Bits = Get-CopiedPicture -Copy { $Table.Range.CopyAsPicture() }
            if ($null -eq $Bits) { Write-Warning ($WORD_TABLE_EMPTY -f $Index); continue }
            $Bitmap = ConvertFrom-MetafileBits $Bits $TargetWidth
            Save-Shot $Bitmap (Join-Path $Out ($WORD_TABLE_NAME -f $Index, $Tag))
        } catch {
            Write-Warning ($WORD_TABLE_FAILED -f $Index, $_.Exception.Message)
        } finally {
            Release-ComObject $Table
        }
    }
}

function Close-WordShots {
    <# 워드 그림 뜨기의 끝 정리를 엮는다 — 창틀과 창을 놓고 · 이 판이 연 문서를 닫고 · 판의 끝 정리(씨앗 Close-OfficeRun — 앱 끝내기 ·
       그 파일의 복구 항목 · 잠금 파일) #>
    param($Pane, $Window, $DocSession, $Word, [hashtable]$SpawnedPids, [IntPtr]$Job, [string]$LiteralPath)
    Release-ComObject $Pane
    Release-ComObject $Window
    Close-OwnedDocument $DocSession
    Close-OfficeRun -AppByName @{ Word = $Word } -SpawnedPids $SpawnedPids -Job $Job -Paths @($LiteralPath)
}

function Save-WordShots {
    <# 워드 문서의 그림을 뜨는 걸음을 엮는다 — 띄우고 열고 인쇄 모양 · 쪽 수 → 고른 쪽 → 쪽마다와 표마다 → 끝 정리. 띄우고 여는 것을 쪽
       그림 · 표까지 뜬 것을 모두 멈춤 지킴(Invoke-WithStallGuard — -AppPid 는 이 판이 띄운 그 앱)이 감싼다: 앱은 못 여는 파일에서 오류 없이
       몇 분을 서 있다. 내는 것: @{ Pages = 쪽 그림 경로들; Tables = 표 그림 경로들 } #>
    param([IO.FileInfo]$File, [string]$Pages, [string]$Out, [string]$Tag, [int]$TargetWidth, [hashtable]$SpawnedPids, [IntPtr]$Job)
    $Word = $null
    $DocSession = $null
    $Window = $null
    $Pane = $null
    $Made = @()
    $Tables = @()
    try {
        $Word = New-OfficeApp -AppName 'Word' -SpawnedPids ([ref]$SpawnedPids) -Job $Job
        $AppPid = Get-SpawnedPid -SpawnedPids $SpawnedPids -AppName 'Word'
        # 지킴이가 본문을 제 자리에서 돌려 본문의 대입은 여기로 안 돌아온다 — 끊겨도 끝 정리가 읽게 본문은 이 표의 칸만 고친다
        $Run = @{ DocSession = $null; Window = $null; Pane = $null; Made = @(); Tables = @() }
        $body = {
            $Run.DocSession = Open-ReadOnlyWord -App $Word -LiteralPath $File.FullName -OffRecent $true
            $Doc = $Run.DocSession.Document
            $Run.Window = Open-WordWindow -Doc $Doc
            Set-WordPrintView -Window $Run.Window
            $Run.Pane = Get-WordPane $Run.Window
            $Selected = @(ConvertTo-PageNumbers $Pages (Get-WordShotPageCount -Pane $Run.Pane))
            $Run.Made = @(Save-WordPages -Pane $Run.Pane -Selected $Selected -Out $Out -Tag $Tag -TargetWidth $TargetWidth)
            $Run.Tables = @(Save-WordTables -Doc $Doc -Selected $Selected -Pages $Pages -Out $Out -Tag $Tag -TargetWidth $TargetWidth)
        }
        Invoke-WithStallGuard -AppPid $AppPid -Job $Job -Body $body | Out-Null
    } finally {
        if ($Run) { $DocSession = $Run.DocSession; $Window = $Run.Window; $Pane = $Run.Pane; $Made = @($Run.Made); $Tables = @($Run.Tables) }
        Close-WordShots -Pane $Pane -Window $Window -DocSession $DocSession -Word $Word -SpawnedPids $SpawnedPids -Job $Job -LiteralPath $File.FullName
    }
    return @{ Pages = $Made; Tables = $Tables }
}

function Save-PdfShots {
    <# PDF 의 쪽 그림을 뜨는 걸음을 엮는다 — 준비 → Acrobat 창에서 고른 쪽(비면 다) 받기(Save-AcrobatPages) → 끝 정리
       (Job 손잡이를 닫는다 — 남은 이 판의 Acrobat 이 있으면 함께 끝난다). 내는 것: @{ Path; Label = $null } 들 #>
    param([IO.FileInfo]$File, [string]$Pages, [string]$Out, [string]$Tag, [IntPtr]$Job)
    try {
        $session = New-AcrobatSession -Job $Job
        $picked = @(ConvertTo-NumberList -Value $Pages -Name 'Pages')
        foreach ($shot in @(Save-AcrobatPages -Session $session -LiteralPath $File.FullName -Pages $picked -Dir $Out -NameFormat $WORD_PAGE_NAME -Tag $Tag)) {
            [pscustomobject]@{ Path = $shot.Png; Label = $null }
        }
    } finally {
        Close-OfficeRun -Job $Job
    }
}

function Join-WordShotVisuals {
    <# 워드 그림 뜨기의 결과를 맺을 뜬 것 열로 — 쪽 그림 · 표 그림(딱지 없음). 셈 #>
    param($Shots)
    @(@($Shots.Pages) + @($Shots.Tables) | ForEach-Object { [pscustomobject]@{ Path = $_; Label = $null } })
}

function Format-WordShotSummary {
    <# 워드 그림 뜨기의 요약 — 표가 있으면 쪽 · 표 수, 아니면 쪽 수. 말 #>
    param($Shots)
    if (@($Shots.Tables).Count) { return ($SUMMARY_PAGES_TABLES -f @($Shots.Pages).Count, @($Shots.Tables).Count) }
    return ($SUMMARY_PAGES -f @($Shots.Pages).Count)
}

# ── 남긴 그림 기록 · 내기 ────────────────────────────────────────────────
# 끝까지 선 부름마다 기록 한 장을 남긴 자리에 둔다 — 부름(갈래 · 쪽 고름 · 폭 · 준 긴 변)으로 가리는 까닭은 references/DESIGN.md

function Get-ShotRecordName {
    <# 이 부름의 기록 이름 「shots-<갈래><쪽 고름>.w<폭>[.e<긴 변>].txt」(갈래는 -Pictures 일 때 pic-)과 그림 이름에 다는 폭 꼬리. 셈.
       내는 것: @{ Name; Tag } — 꼬리 덕에 치수가 다른 부름의 그림과 안 겹친다 #>
    param([string]$Pages, [bool]$Pictures, [int]$Width, [int]$MaxEdge)
    $Picked = ("$Pages" -replace '\D+', '_').Trim('_')
    if (-not $Picked) { $Picked = 'all' }
    $Tag = ".w$Width" + (Format-EdgeTag -MaxEdge $MaxEdge)
    return @{ Name = ($SHOT_RECORD_NAME -f $(if ($Pictures) { 'pic-' } else { '' }), $Picked, $Tag); Tag = $Tag }
}

function New-NoShotRecord {
    <# 남기지 않는 판의 기록 자리 — 남긴 자리도 기록도 그림 꼬리도 없다. 셈 #>
    return @{ KeepDir = $null; Record = $null; Tag = '' }
}

function Open-ShotRecord {
    <# 남긴 그림 자리를 짓고 이 부름의 기록 자리와 그림 꼬리를 낸다 — 못 지으면 경고하고 남기지 않는 판(New-NoShotRecord)을 낸다(기록이 없는 판이라
       그 경고는 안 담긴다). 남긴 자리 #>
    param([IO.FileInfo]$File, [string]$Pages, [bool]$Pictures, [int]$Width, [int]$MaxEdge)
    $KeepDir = Open-DocKeepDir -LiteralPath $File.FullName -Failed $KEEP_DIR_FAILED
    if (-not $KeepDir) { return (New-NoShotRecord) }
    $Named = Get-ShotRecordName -Pages $Pages -Pictures $Pictures -Width $Width -MaxEdge $MaxEdge
    return @{ KeepDir = $KeepDir; Record = (Join-Path $KeepDir $Named.Name); Tag = $Named.Tag }
}

function Remove-ShotRecord {
    <# 다시 뜨는 판(-NoKeep) — 이 부름의 기록을 걷는다. 안 걷으면 잘못 떠서 남은 그림이 다음 부름에 다시 답으로 나온다. 못 걷으면 경고한다(이 부름은 기록이
       없어 그 경고는 안 담긴다). 남긴 자리 #>
    param([IO.FileInfo]$File, [string]$Pages, [bool]$Pictures, [int]$Width, [int]$MaxEdge)
    $Name = (Get-ShotRecordName -Pages $Pages -Pictures $Pictures -Width $Width -MaxEdge $MaxEdge).Name
    Remove-KeptShots -LiteralPath $File.FullName -Match ('^' + [regex]::Escape($Name) + '$') -Failed $RECORD_DROP_FAILED
}

function Read-ShotRecord {
    <# 이 부름의 기록을 읽는다 — 없으면 $null. 내는 것: @{ Summary = 첫 줄; Shots = @{ Name; Label } 들; Warnings = 그 판의 경고들 }.
       못 읽으면 빈 기록이다. 남긴 자리 #>
    param([string]$Record)
    if (-not $Record -or -not (Test-Path -LiteralPath $Record)) { return $null }
    $Lines = @()
    try { $Lines = @([IO.File]::ReadAllLines($Record, [Text.Encoding]::UTF8)) } catch { }
    $Shots = @($Lines | Select-Object -Skip 1 | Where-Object { $_ -and -not $_.StartsWith($SHOT_WARNING) } | ForEach-Object {
        $Name, $Label = $_ -split "`t", 2
        [pscustomobject]@{ Name = $Name; Label = $Label }
    })
    $Warnings = @($Lines | Where-Object { $_.StartsWith($SHOT_WARNING) } | ForEach-Object { $_.Substring($SHOT_WARNING.Length) })
    return @{ Summary = $(if ($Lines.Count) { $Lines[0] } else { $null }); Shots = $Shots; Warnings = $Warnings }
}

function Test-ShotsKept {
    <# 기록의 그림이 하나 이상이고 다 WebP 로 남은 자리에 있나 — 그래야 앱을 안 띄우고 그 그림으로 답한다. PNG 로 남은 그림(줄이기가 졌다)은
       남긴 것으로 안 친다. 남긴 자리 #>
    param($Kept, [string]$KeepDir)
    if ($null -eq $Kept -or $Kept.Shots.Count -eq 0) { return $false }
    $Gone = @($Kept.Shots | Where-Object { -not (Test-KeptShotName $_.Name) -or -not (Test-Path -LiteralPath (Join-Path $KeepDir $_.Name)) })
    return ($Gone.Count -eq 0)
}

function Write-KeptShotsNote {
    <# 남긴 그림으로 답하는 판의 머리 줄과, 앞서 뜰 때의 경고를 다시 낸다 — 그래야 빠진 것이 보인다(이 판의 경고 모음에는 안 담는다). 말 #>
    param([string]$Name, $Warnings)
    Write-Output ($KEPT_SHOTS_LINE -f $Name)
    foreach ($Line in $Warnings) { Microsoft.PowerShell.Utility\Write-Warning ($KEPT_WARNING_AGAIN -f $Line) }
}

function Save-ShotRecord {
    <# 끝까지 선 부름을 기록 한 장에 적는다 — 요약 · 그림 이름(탭 뒤 딱지) · 그 판의 경고. 줄이기가 져서 PNG 로 나간 그림이 있으면 안
       적는다(다음에 다시 떠서 줄이기를 한 번 더 해 본다 · capture_slides.ps1 과 같은 가름). 못 적어도 뜬 그림은 낸다. 남긴 자리 #>
    param([string]$Record, [string]$Summary, $Shots, $Warned)
    if (-not $Record) { return }
    if (@($Shots | Where-Object { -not (Test-KeptShotName $_.Name) }).Count) { return }
    try {
        $Lines = @($Summary)
        $Lines += @($Shots | ForEach-Object { if ($_.Label) { "{0}`t{1}" -f $_.Name, $_.Label } else { $_.Name } })
        $Lines += @($Warned | ForEach-Object { $SHOT_WARNING + ($_ -replace '\s*[\r\n]+\s*', ' ') })
        [IO.File]::WriteAllLines($Record, [string[]]$Lines, (New-Object System.Text.UTF8Encoding($false)))
    } catch {
        Microsoft.PowerShell.Utility\Write-Warning ($RECORD_SAVE_FAILED -f $_.Exception.Message)
    }
}

function Format-ShotLines {
    <# 뜬 것의 줄 — 요약 한 줄 「요약 — 자리」 뒤 그림마다 한 줄(딱지가 있으면 「경로  ← 딱지」). 말 #>
    param([string]$Summary, $Shots, [string]$Where)
    "{0} — {1}" -f $Summary, $Where
    foreach ($Shot in $Shots) {
        $Full = Join-Path $Where $Shot.Name
        if ($Shot.Label) { "{0}  ← {1}" -f $Full, $Shot.Label } else { $Full }
    }
}

function Write-Shots {
    <# 뜬 것을 낸다 — 남긴 자리에서 떴고 -OutDir 를 받았으면 그 폴더로 베껴 그 경로를 내고, 아니면 뜬 자리의 경로를 낸다 #>
    param([string]$Summary, $Shots, [string]$From, [string]$KeepDir, [string]$OutDir)
    $Where = $From
    $CopyDir = Resolve-ShotCopyDir -KeepDir $KeepDir -OutDir $OutDir
    if ($CopyDir) {
        $Where = $CopyDir
        foreach ($Shot in $Shots) { [void](Copy-ShotFile -Source (Join-Path $From $Shot.Name) -Dir $CopyDir -Name $Shot.Name) }
    }
    Format-ShotLines -Summary $Summary -Shots $Shots -Where $Where
}

function ConvertTo-ShotNames {
    <# 뜬 것마다 나갈 파일 이름(줄였으면 WebP)과 딱지. 셈 #>
    param($Visuals, [hashtable]$Converted)
    $Visuals | ForEach-Object { [pscustomobject]@{ Name = (Split-Path -Leaf $Converted[$_.Path]); Label = $_.Label } }
}

function Complete-Shots {
    <# 뜬 것(@{ Path = PNG; Label })을 맺는 걸음을 엮는다 — 한 번에 줄이기 → 기록 → 내기. 앱을 다 끝낸 뒤 부른다 — 줄이는 손은 프로세스를
       띄운다. 못 줄인 그림은 PNG 로 나가고, 그런 그림이 있는 부름은 기록하지 않는다(Save-ShotRecord) #>
    param([string]$Summary, $Visuals, [string]$Out, [int]$MaxEdge, [string]$Record, $Warned, [string]$KeepDir, [string]$OutDir)
    $Converted = Convert-ShotsToWebp -Png @($Visuals | ForEach-Object { $_.Path }) -MaxEdge $MaxEdge
    $Shots = @(ConvertTo-ShotNames -Visuals $Visuals -Converted $Converted)
    Save-ShotRecord -Record $Record -Summary $Summary -Shots $Shots -Warned $Warned
    Write-Shots -Summary $Summary -Shots $Shots -From $Out -KeepDir $KeepDir -OutDir $OutDir
}

function Format-PictureSummary([int]$Count) {
    <# 그림만 뜬 판의 요약 — 그림 수. 말 #>
    return ($SUMMARY_PICTURES -f $Count)
}

function Assert-CaptureFormat {
    <# 이 확장자(그 앱 — Get-ExtensionApp)를 이 부름으로 뜨나 — 받는 꼴은 확장자 표다. 덱은 안 뜬다(장은 capture_slides.ps1 · 원본 그림은
       평문 파일) · PDF 는 그림만 뜨는 길이 없다 · 워드의 그림만은 평문 파일의 원본 그림이 든다 · 표 밖은 멈춘다. 셈 #>
    param([string]$Ext, [string]$App, [bool]$IsPdf, [bool]$Pictures)
    if ($App -eq 'PPT') { throw $DECK_NOT_HERE }
    if ($IsPdf -and $Pictures) { throw $PDF_NO_PICTURES }
    if ($App -eq 'Word' -and $Pictures) { throw $WORD_PICTURES_PLAIN }
    if (-not $App) { throw ($UNSUPPORTED_FORMAT -f $Ext) }
}

# ── 입구 — 문서함 문 → 꼴 → 남긴 그림 → 꼴별 그림 손 → 맺기 ────────────────────────
# 문서함 문은 꼴 가르기 · 앱 띄우기보다 앞이다 — 등급을 모르는 문서함 받은 파일은 안 연다
$File = Get-Item -LiteralPath $Path
Assert-EcmGateOpen -LiteralPath $File.FullName -Gated $EcmGated
$Ext = $File.Extension.ToLowerInvariant()
$App = Get-ExtensionApp -LiteralPath $File.FullName
$IsPdf = Test-PdfPath -LiteralPath $File.FullName
Assert-CaptureFormat -Ext $Ext -App $App -IsPdf $IsPdf -Pictures $Pictures
# PDF 의 쪽 그림은 Acrobat 이 그린 PDF 자신의 쪽이다 — 글(워드 변환 쪽)과 번호가 어긋날 수 있다고 먼저 이른다
if ($IsPdf) { Write-Output "($PDF_PAGES_OWN)" }

# 번호 고름의 꼴은 기록을 짓기 전에 가린다 — 번호가 아닌 낱말이면 그 낱말을 대며 멈춘다(앱도 안 띄운다)
[void](ConvertTo-NumberList -Value $Pages -Name 'Pages')
$Keep = New-NoShotRecord
$RecordArgs = @{ File = $File; Pages = $Pages; Pictures = $Pictures; Width = $Width; MaxEdge = $MaxEdge }
if ($NoKeep) { Remove-ShotRecord @RecordArgs } else { $Keep = Open-ShotRecord @RecordArgs }
$Kept = Read-ShotRecord -Record $Keep.Record
if (Test-ShotsKept -Kept $Kept -KeepDir $Keep.KeepDir) {
    Write-KeptShotsNote -Name $File.Name -Warnings $Kept.Warnings
    Write-Shots -Summary $Kept.Summary -Shots $Kept.Shots -From $Keep.KeepDir -KeepDir $Keep.KeepDir -OutDir $OutDir
    return
}
$Out = Open-ShotOutDir -KeepDir $Keep.KeepDir -OutDir $OutDir -Sub $SHOT_TEMP_PAGES -Stem $File.BaseName

# 띄우기와 끝내기는 바탕 · 씨앗이 든다(New-OfficeApp · Close-OfficeRun)
$spawnedPids = @{}                     # 띄움 기록 — 이 판이 띄운 PID → @{ App; Start } · 앱 이름 → 붙었나 · 되돌릴 값
$officeJob = New-OfficeJob
$Finish = @{ Out = $Out; MaxEdge = $MaxEdge; Record = $Keep.Record; Warned = $Warned; KeepDir = $Keep.KeepDir; OutDir = $OutDir }

if ($App -eq 'Excel') {
    $Visuals = @(Save-ExcelVisuals -File $File -Selection $Pages -Out $Out -Tag $Keep.Tag -TargetWidth $Width -Pictures $Pictures -SpawnedPids $spawnedPids -Job $officeJob)
    Complete-Shots -Summary (Format-PictureSummary $Visuals.Count) -Visuals $Visuals @Finish
    return
}

if ($IsPdf) {
    $Visuals = @(Save-PdfShots -File $File -Pages $Pages -Out $Out -Tag $Keep.Tag -Job $officeJob)
    Complete-Shots -Summary ($SUMMARY_PAGES -f $Visuals.Count) -Visuals $Visuals @Finish
    return
}

$WordShots = Save-WordShots -File $File -Pages $Pages -Out $Out -Tag $Keep.Tag -TargetWidth $Width -SpawnedPids $spawnedPids -Job $officeJob
Complete-Shots -Summary (Format-WordShotSummary -Shots $WordShots) -Visuals @(Join-WordShotVisuals -Shots $WordShots) @Finish
