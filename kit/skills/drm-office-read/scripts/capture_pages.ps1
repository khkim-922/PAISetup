<#
.SYNOPSIS
    DRM 환경에서 Word 문서와 PDF의 페이지를, 엑셀 통합문서의 차트·그림·도형을 그림(줄인 WebP)으로 꺼낸다.

.DESCRIPTION
    워드 · PDF 는 쪽마다, 엑셀은 시트 탭 차례대로 시트째 차트 · 시트 사용 영역 · 시트 위 도형마다, 워드의 표는 표마다 한 장을 떠서
    줄인 WebP 로 낸다(-Width 는 그리는 폭 · 못 줄이면 PNG). 원본을 저장하거나 DRM 을 풀지 않는다 — 디스크를 안 거치는 길이다(references/DESIGN.md).
    PDF 는 워드로 변환하지 않고 Acrobat(Reader) 창에 그린 쪽을 받는다 — 쪽 번호가 PDF 자신의 쪽이고, 표 그림은 따로 안 뜨며(쪽 그림에
    든다), -Width 대신 화면에 쪽이 통째로 드는 크기다. 그동안 Acrobat 창이 화면 맨 뒤에 떴다 닫힌다.
    read-drm.ps1 의 글자가 그림 · 도형 · 머리글 · 배치를 놓칠 때 쓴다. 클립보드를 쓰므로 하던 복사는 사라진다.

    -Pictures 는 문서 안의 그림만 하나씩 뜬다 — 덱(.pptx · .ppt)은 장마다의 그림 도형, 워드는 그림, 엑셀은 차트 · 그림만. 이때
    -Pages 는 덱에서 장 번호다. PDF 는 안 받는다.

    뜬 그림은 남긴 글자 곁의 폴더에 남기고, 같은 파일을 같은 부름(-Pictures · -Pages · -Width · -MaxEdge)으로 다시 부르면 앱을 안
    띄우고 그 그림으로 답한다. -OutDir 를 주면 그 폴더에도 한 벌 놓아 그 경로를 낸다. -NoKeep 은 남기지도 쓰지도 않고 -OutDir(없으면
    임시 폴더 아래 drm-pages)에만 뜨며, 같은 부름의 기록을 걷는다 — 잘못 떠서 남은 그림은 -NoKeep 한 판으로 물린다.
    내는 것 — 요약 한 줄 뒤 그림마다 한 줄(딱지가 있으면 「경로  ← 딱지」).

    문서함(ECM) 에이전트가 받은 파일은 -EcmGated 없이는 앱을 띄우기 전에 멈춘다 — 그 깃발은 스킬 company-ecm 의 손이 등급 문을 지난
    답에서만 이른다.

.EXAMPLE
    powershell -NoProfile -ExecutionPolicy Bypass -File capture_pages.ps1 -Path report.pdf
    powershell -NoProfile -ExecutionPolicy Bypass -File capture_pages.ps1 -Path report.docx -Pages "1,3"
    powershell -NoProfile -ExecutionPolicy Bypass -File capture_pages.ps1 -Path sales.xlsx -Pages "2"
    powershell -NoProfile -ExecutionPolicy Bypass -File capture_pages.ps1 -Path deck.pptx -Pictures -Pages "3,5"
#>
[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)][string]$Path,
    [string]$Pages,
    [string]$OutDir,
    [ValidateRange(400, 4000)][int]$Width = 1600,
    # 줄인 뒤 긴 변 픽셀 — 안 주면 줄이는 손의 기본 눈금이다. 그림의 값은 치수가 정하므로 작은 글자를 더 크게 봐야 할 때만 올린다
    [ValidateRange(0, 4000)][int]$MaxEdge = 0,
    # 문서 안의 그림만 하나씩 뜬다(쪽 · 표 · 시트 사용 영역은 안 뜬다) — 덱(.pptx · .ppt)은 이 값일 때만 받는다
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
. (Join-Path $PSScriptRoot 'office-read.ps1')      # 띄우기 · 끝내기 · 남긴 자리와 지문 · 그림 줄이기
# 낸 경고를 모아 둔다 — 남긴 그림으로 답할 때 그 판의 경고를 다시 내야 빠진 것이 보인다(Save-ShotRecord · Open-ShotRecord 가 받는다).
# 같은 이름의 함수가 cmdlet 보다 먼저 잡혀, 이 스크립트와 실은 부품의 경고가 다 여기를 지난다
$Warned = New-Object System.Collections.Generic.List[string]
function Write-Warning([string]$Message) { $Warned.Add($Message); Microsoft.PowerShell.Utility\Write-Warning $Message }
Add-Type -AssemblyName System.Drawing
Add-Type -ReferencedAssemblies System.Drawing @"
using System;
using System.Drawing;
using System.IO;
using System.Runtime.InteropServices;
using System.Threading;
// Win32 로 직접 연다 — WinForms Clipboard 는 STA 를 요구하고 EMF 를 못 꺼낸다.
public static class DrmClipboard {
    const uint CF_ENHMETAFILE = 14;
    [DllImport("user32.dll")] static extern bool OpenClipboard(IntPtr owner);
    [DllImport("user32.dll")] static extern bool CloseClipboard();
    [DllImport("user32.dll")] static extern bool EmptyClipboard();
    [DllImport("user32.dll")] static extern IntPtr GetClipboardData(uint format);
    [DllImport("gdi32.dll")] static extern uint GetEnhMetaFileBits(IntPtr metafile, uint size, byte[] buffer);
    // 다른 프로세스가 잠깐 쥐고 있을 수 있어 몇 번 다시 연다.
    static bool Open() {
        for (int i = 0; i < 20; i++) { if (OpenClipboard(IntPtr.Zero)) return true; Thread.Sleep(50); }
        return false;
    }
    public static bool Clear() {
        if (!Open()) return false;
        try { return EmptyClipboard(); } finally { CloseClipboard(); }
    }
    public static byte[] EnhMetaFileBits() {
        if (!Open()) return null;
        try {
            IntPtr handle = GetClipboardData(CF_ENHMETAFILE);
            if (handle == IntPtr.Zero) return null;
            uint size = GetEnhMetaFileBits(handle, 0, null);
            if (size == 0) return null;
            byte[] bits = new byte[size];
            GetEnhMetaFileBits(handle, size, bits);
            return bits;
        } finally { CloseClipboard(); }
    }
    const uint CF_BITMAP = 2;
    [DllImport("user32.dll", CharSet = CharSet.Unicode)] static extern uint RegisterClipboardFormat(string name);
    [DllImport("kernel32.dll")] static extern IntPtr GlobalLock(IntPtr memory);
    [DllImport("kernel32.dll")] static extern bool GlobalUnlock(IntPtr memory);
    [DllImport("kernel32.dll")] static extern UIntPtr GlobalSize(IntPtr memory);
    // 그림 도형을 복사한 뒤의 클립보드 그림 — PNG(오피스가 올리는 등록 형식) 먼저, 없거나 못 풀면 비트맵. 둘 다 없으면 null 이고
    // 부르는 쪽이 메타파일로 간다. 형식 하나를 못 풀어도 다음 형식으로 간다 — 감긴 문서의 PNG 를 못 푸는 PC 가 있다(상류의 난간)
    public static Bitmap Picture() {
        if (!Open()) return null;
        try {
            try {
                IntPtr memory = GetClipboardData(RegisterClipboardFormat("PNG"));
                int size = memory == IntPtr.Zero ? 0 : (int)GlobalSize(memory).ToUInt64();
                IntPtr at = size > 0 ? GlobalLock(memory) : IntPtr.Zero;
                if (at != IntPtr.Zero) {
                    try {
                        byte[] bytes = new byte[size];
                        Marshal.Copy(at, bytes, 0, size);
                        using (MemoryStream stream = new MemoryStream(bytes))
                        using (Bitmap read = new Bitmap(stream)) return new Bitmap(read);
                    } finally { GlobalUnlock(memory); }
                }
            } catch { }
            try {
                IntPtr handle = GetClipboardData(CF_BITMAP);
                if (handle != IntPtr.Zero) return Image.FromHbitmap(handle);
            } catch { }
            return null;
        } finally { CloseClipboard(); }
    }
}
"@

$WordExtensions = @('.pdf', '.docx', '.doc', '.rtf')
$ExcelExtensions = @('.xlsx', '.xlsm', '.xls')
$DeckExtensions = @('.pptx', '.ppt')   # 그림만 뜰 때만 받는다 — 장 전체는 capture_slides.ps1 이 찍는다
$PICTURE_KINDS = @('Chart', 'Picture')   # 엑셀에서 「그림만」이 뜨는 갈래
# 엑셀 뜰 것의 갈래 → 딱지의 낱말
$KIND_WORD = @{ Chart = '차트'; Picture = '그림'; Shape = '도형' }
$PICTURE_MISS_MAX = 2   # 그림 복사가 잇달아 이만큼 지면 그 문서에서는 더 안 뜬다 — 복사가 막힌 PC 에서 그림마다 헛돈다(값은 상류를 따랐다)
$CLIPBOARD_TRIES = 5    # 복사 뒤 클립보드에서 그림을 읽어 보는 횟수 — 오피스가 그림을 늦게 올릴 때가 있다
$CLIPBOARD_WAIT_MS = 200
$XL_SCREEN = 1         # CopyPicture Appearance — 화면에 보이는 대로
$XL_PICTURE = -4147    # CopyPicture Format — 벡터 그림(EMF)
$MSO_COMMENT = 4       # Shape.Type — 메모는 그림이 아니라 글이다
$MSO_FALSE = 0         # Shape.Visible — 「선택 창」에서 눈을 끈 도형
$SHEET_PICTURE_MAX_ROWS = 200   # 사용 영역이 이보다 크면 한 장에 담긴 글자가 못 읽을 만큼 작아진다 — 값은 상류를 따랐다
$SHEET_PICTURE_MAX_COLS = 40
$WD_COLLAPSE_START = 1          # Range.Collapse — 표가 시작하는 자리로 접는다
$WD_PRINT_VIEW = 3              # View.Type — 인쇄 모양(wdPrintView). 쪽 그림은 이 모양에서 쪽마다 선다
$MSO_CHART = 3
$MSO_LINKED_PICTURE = 11
$MSO_PICTURE = 13
# 남긴 그림의 기록 한 장 — 첫 줄이 요약, 그 뒤가 그림 이름(탭 뒤에 딱지)과 이 머리로 시작하는 그 판의 경고다
$SHOT_WARNING = '!'
# 그림 · 기록의 이름 — 번호와 폭 꼬리(남기는 판에서만 「.w<폭>[.e<긴 변>]」)
$SHOT_RECORD_NAME = 'shots-{0}{1}{2}.txt'
$DECK_PICTURE_NAME = 'slide-{0:D3}-pic-{1:D2}{2}.png'
$EXCEL_VISUAL_NAME = 'item-{0:D3}{1}.png'
$WORD_PICTURE_NAME = 'picture-{0:D2}{1}.png'
$WORD_PAGE_NAME = 'page-{0:D3}{1}.png'
$WORD_TABLE_NAME = 'table-{0:D2}{1}.png'

# ── 말 — 멈춤 말 · 경고 · 요약 ─────────────────────────────────────────
$DECK_NEEDS_PICTURES = '덱의 장 전체는 capture_slides.ps1 로 찍습니다 — 이 스크립트는 -Pictures(장 안의 그림만)일 때만 덱을 받습니다.'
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
$DECK_EMPTY = '덱에 슬라이드가 없습니다.'
$DECK_PICTURE_LABEL = '슬라이드 {0} · {1}'
$DECK_COPY_BLOCKED = '그림 복사가 잇달아 {0} 번 져 슬라이드 {1} 뒤로는 더 뜨지 않습니다 — 같은 명령을 다시 부르지 말고 장 전체를 capture_slides.ps1 로 찍습니다.'
$DECK_NONE = '그림을 한 장도 못 떴습니다 — 고른 장에 그림 도형이 없거나, 위 경고대로 복사가 막혔습니다.'
$EXCEL_EMPTY = '통합문서에 그림으로 뜰 시트 · 차트 · 그림 · 도형이 없습니다.'
$EXCEL_HIDDEN = '그림 {0} ({1}) 은 숨겨져 있어 건너뜁니다 — 숨긴 것은 그림으로 복사되지 않는다.'
$EXCEL_COPY_FAILED = '그림 {0} ({1}) 을 복사하지 못해 건너뜁니다: {2}'
$EXCEL_CLIPBOARD_EMPTY = '그림 {0} ({1}) — 복사는 됐는데 클립보드에 그림이 없어 건너뜁니다.'
$EXCEL_ALL_EMPTY = '보이는 그림 {0}장이 다 복사는 됐는데 클립보드가 비었습니다 — 보호 문서의 복사를 DRM 이 막는 PC 로 보인다.'
$EXCEL_NO_PICTURES = '통합문서에 뜰 차트 · 그림이 없습니다(고른 번호 안에) — -Pictures 없이 부르면 시트 사용 영역과 도형까지 뜹니다.'
$EXCEL_NONE = '그림을 한 장도 못 떴습니다 — 위 경고를 본다.'
$WORD_NO_PAGES = 'Word가 문서 페이지를 만들지 못했습니다.'
$WORD_HELD_BY_PERSON = '이 문서는 사람이 워드로 열어 두었습니다 — 그림만 뜨려면 문서 안의 선택을 옮겨야 해서 뜨지 않습니다. -Pictures 없이 쪽 그림으로 뜹니다.'
$WORD_PICTURE_LABEL = '쪽 {0} · 그림 {1}'
$WORD_COPY_BLOCKED = '그림 복사가 잇달아 {0} 번 져 그림 {1} 뒤로는 더 뜨지 않습니다 — 같은 명령을 다시 부르지 말고 -Pictures 없이 쪽 그림으로 뜹니다.'
$WORD_NONE = '그림을 한 장도 못 떴습니다 — 문서(고른 쪽)에 그림이 없거나, 위 경고대로 복사가 막혔습니다.'
$WORD_TABLE_EMPTY = '표 {0} — 복사는 됐는데 클립보드에 그림이 없어 건너뜁니다.'
$WORD_TABLE_FAILED = '표 {0} 를 그림으로 못 떠 건너뜁니다: {1}'
$COPY_CLEAR_FAILED = '{0} — 클립보드를 못 비워 건너뜁니다.'
$COPY_FAILED = '{0} — 복사하지 못해 건너뜁니다: {1}'
$COPY_NOTHING = '{0} — 복사는 됐는데 클립보드에 읽을 그림이 없어 건너뜁니다.'
$SHAPE_READ_FAILED = '도형 하나를 읽지 못해 건너뜁니다: {0}'
$SHEET_TOO_BIG = '시트 {0} 은 사용 영역이 {1}행 × {2}열이라 그림으로 안 뜬다 — 글자는 read-drm.ps1 이 읽는다.'

# ── 그림 하나 받기 · 쓰기 ──────────────────────────────────────────────

function Release-Com($Object) {
    # COM 개체를 놓는다 — 못 놓으면 그대로 둔다
    if ($null -ne $Object) {
        try { [void][Runtime.InteropServices.Marshal]::FinalReleaseComObject($Object) } catch { }
    }
}

function ConvertTo-PageNumbers([string]$Value, [int]$Count, [string]$Unit = '쪽') {
    # 뜰 번호를 고름에서 푼다 — 비면 전부, 범위 밖은 경고하고 건너뛰며 남는 것이 없으면 멈춘다
    if ([string]::IsNullOrWhiteSpace($Value)) { return @(1..$Count) }
    $Numbers = @()
    # 고름을 번호로 푸는 것은 읽는 부품이 든다 — 번호가 아닌 낱말이면 거기서 그 낱말을 대며 던지고, 겹친 번호는 한 번만 온다
    foreach ($Number in @(ConvertTo-NumberList -Value $Value -Name 'Pages')) {
        if ($Number -lt 1 -or $Number -gt $Count) {
            Write-Warning "$Unit $Number 는 범위 밖이라 건너뜁니다(전체 $Count $Unit)."
            continue
        }
        $Numbers += $Number
    }
    if ($Numbers.Count -eq 0) { throw "선택한 ${Unit}이 문서 범위 안에 없습니다(전체 $Count $Unit)." }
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
    # 파일 머리가 PNG 인가
    $Head = New-Object byte[] 8
    $Stream = [IO.File]::OpenRead($LiteralPath)
    try { [void]$Stream.Read($Head, 0, 8) } finally { $Stream.Dispose() }
    return ($Head[0] -eq 0x89 -and $Head[1] -eq 0x50 -and $Head[2] -eq 0x4E -and $Head[3] -eq 0x47)
}

# 뜬 비트맵을 PNG 로 쓰고 그 경로를 낸다. 받은 비트맵은 여기서 놓는다. 줄이기는 여기서 안 한다 — 줄이는 손은 프로세스를 띄우므로
# 앱을 다 끝낸 뒤 Complete-Shots 가 뜬 것 전부를 한 번에 줄인다
function Save-Shot($Bitmap, [string]$Target) {
    try { $Bitmap.Save($Target, [Drawing.Imaging.ImageFormat]::Png) } finally { $Bitmap.Dispose() }
    if (-not (Test-Png $Target)) { throw "PNG 머리가 아닌 결과가 생겼습니다: $Target" }
    return $Target
}

# ── 그림만 — 문서 안의 그림 도형을 하나씩 복사시켜 클립보드에서 받는다(-Pictures) ──────────────────────────
# 상류 office-com-read 의 「-What Pictures」 에서 빌렸다(references/SOURCES.md) — 덱은 Shape.Copy, 워드는 그림을 고른 뒤
# Selection.CopyAsPicture 다(Range.CopyAsPicture 는 그림에서 클립보드를 비워 둔다)

# 그림 하나를 복사시켜($Copy) 폭 $TargetWidth 로 뜬다 → 뜬 PNG 의 경로. 못 뜬 그림은 어느 걸음에서 졌나를 경고로 내고 $null 이다.
# 클립보드를 못 비우면 복사로 치지 않는다 — 안 비운 채 복사가 조용히 막히면 앞 그림이 이 이름으로 남는다(상류의 난간)
function Save-CopiedPicture([scriptblock]$Copy, [string]$Target, [string]$Label, [int]$TargetWidth) {
    if (-not [DrmClipboard]::Clear()) { Write-Warning ($COPY_CLEAR_FAILED -f $Label); return $null }
    try { [void](& $Copy) } catch { Write-Warning ($COPY_FAILED -f $Label, $_.Exception.Message); return $null }
    $Bitmap = $null
    for ($Try = 0; $Try -lt $CLIPBOARD_TRIES -and $null -eq $Bitmap; $Try++) {
        if ($Try) { Start-Sleep -Milliseconds $CLIPBOARD_WAIT_MS }
        $Bitmap = [DrmClipboard]::Picture()
        if ($null -eq $Bitmap) {
            $Bits = [DrmClipboard]::EnhMetaFileBits()
            if ($null -ne $Bits) { $Bitmap = ConvertFrom-MetafileBits $Bits $TargetWidth }
        }
    }
    if ($null -eq $Bitmap) { Write-Warning ($COPY_NOTHING -f $Label); return $null }
    return (Save-Shot $Bitmap $Target)
}

function Test-PictureType([int]$Type) {
    <# 도형 꼴 값이 그림인가 — 그림 · 연결된 그림. 셈 #>
    return ($Type -eq $MSO_PICTURE -or $Type -eq $MSO_LINKED_PICTURE)
}

# 그림 도형 · 연결된 그림 · 그림이 든 개체 틀 · 묶음 안의 그림까지. 도형 하나를 읽다 져도 나머지는 낸다
function Get-PictureShapes($Shapes) {
    foreach ($Shape in @($Shapes)) {
        try {
            $Type = [int]$Shape.Type
            if (Test-PictureType $Type) { $Shape; continue }
            if ($Type -eq $MSO_PLACEHOLDER) {
                $Held = 0
                try { $Held = [int]$Shape.PlaceholderFormat.ContainedType } catch { }
                if (Test-PictureType $Held) { $Shape; continue }
            }
            if ($Type -eq $MSO_GROUP) { Get-PictureShapes $Shape.GroupItems }
        } catch {
            Write-Warning ($SHAPE_READ_FAILED -f $_.Exception.Message)
        }
    }
}

function Get-ShapeName($Shape) {
    <# 도형의 이름 — 못 읽으면 빈 글. 조회(문서) #>
    try { return [string]$Shape.Name } catch { return '' }
}

function Step-CopyMisses {
    <# 그림 하나를 뜬 결과로 잇단 실패 수를 센다 — 뜨면 0, 못 뜨면 하나 더. 잇단 실패가 $PICTURE_MISS_MAX 에 닿았나를 낸다 — 복사가 막힌
       PC 에서 그림마다 헛돌지 않게 그 문서에서 멈출 때다. 셈 #>
    param([ref]$Misses, [bool]$Saved)
    if ($Saved) { $Misses.Value = 0; return $false }
    $Misses.Value++
    return ($Misses.Value -ge $PICTURE_MISS_MAX)
}

# ── 덱의 그림 ───────────────────────────────────────────────────────────

function Save-DeckPictures {
    <# 덱의 고른 장마다 그림 도형을 하나씩 뜨는 걸음을 엮는다 — 띄우고 열기 → 장 번호 풀기 → 그림마다 뜨기(잇달아 지면 멈춘다) → 닫기.
       창 없이 열어 슬라이드쇼가 없다 — 화면을 안 가져간다. 내는 것: @{ Path; Label } 들 #>
    param([IO.FileInfo]$File, [string]$Selection, [string]$Out, [string]$Tag, [int]$TargetWidth, [hashtable]$SpawnedPids, [IntPtr]$Job)
    $Ppt = $null
    $Session = $null
    $Made = @()
    $Misses = 0
    try {
        $Ppt = New-OfficeApp -AppName 'PPT' -SpawnedPids ([ref]$SpawnedPids) -Job $Job
        $Session = Open-ReadOnlyDeck -App $Ppt -LiteralPath $File.FullName
        $Deck = $Session.Document
        $Count = Get-PptSlideCount -Pres $Deck
        if ($Count -lt 1) { throw $DECK_EMPTY }
        :Slides foreach ($Number in (ConvertTo-PageNumbers $Selection $Count '슬라이드')) {
            $Index = 0
            foreach ($Picture in @(Get-PictureShapes $Deck.Slides.Item($Number).Shapes)) {
                $Index++
                $Label = $DECK_PICTURE_LABEL -f $Number, (Get-ShapeName $Picture)
                $Target = Join-Path $Out ($DECK_PICTURE_NAME -f $Number, $Index, $Tag)
                $Saved = Save-CopiedPicture { $Picture.Copy() } $Target $Label $TargetWidth
                if ($Saved) { $Made += [pscustomobject]@{ Path = $Saved; Label = $Label } }
                if (Step-CopyMisses -Misses ([ref]$Misses) -Saved ([bool]$Saved)) {
                    Write-Warning ($DECK_COPY_BLOCKED -f $PICTURE_MISS_MAX, $Number)
                    break Slides
                }
            }
        }
    } finally {
        try { [void][DrmClipboard]::Clear() } catch { }
        Close-OwnedDocument $Session
        # 붙은 파워포인트가 사람의 것이었나는 New-OfficeApp 이 이 스크립트 범위에 적는다
        Close-OfficeApps -AppByName @{ PPT = $Ppt } -SpawnedPids $SpawnedPids -Job $Job -PptWasRunning $script:PptWasRunning
    }
    if ($Made.Count -eq 0) { throw $DECK_NONE }
    return $Made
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
        if ($ChartSheets.ContainsKey($Sheet.Name)) {
            [pscustomobject]@{ Source = $Sheet; Label = "$($Sheet.Name) · 시트째 차트"; Kind = 'Chart'; Hidden = $SheetHidden }
            continue
        }
        # 시트 사용 영역 한 장 — 셀 배치 · 서식 · 병합을 본다(상류에서 빌렸다 · references/SOURCES.md)
        if (-not $SheetHidden) {
            try {
                $Used = $Sheet.UsedRange
                $Rows = [int]$Used.Rows.Count
                $Cols = [int]$Used.Columns.Count
                if ($Rows -gt $SHEET_PICTURE_MAX_ROWS -or $Cols -gt $SHEET_PICTURE_MAX_COLS) {
                    Write-Warning ($SHEET_TOO_BIG -f $Sheet.Name, $Rows, $Cols)
                } elseif ($Rows * $Cols -gt 1) {
                    $Address = ([string]$Used.Address()).Replace('$', '')
                    [pscustomobject]@{ Source = $Used; Label = "$($Sheet.Name)!$Address · 시트"; Kind = 'Sheet'; Hidden = $false }
                }
            } catch { }
        }
        foreach ($Shape in $Sheet.Shapes) {
            if ($Shape.Type -eq $MSO_COMMENT) { continue }
            $Hidden = $SheetHidden
            try { if ([int]$Shape.Visible -eq $MSO_FALSE) { $Hidden = $true } } catch { }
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

function Save-ExcelVisual {
    <# 엑셀의 뜰 것 하나를 클립보드로 복사시켜 메타파일을 폭 $TargetWidth 의 PNG 로 쓴다. 클립보드 · 파일.
       내는 것: @{ State = Saved | Failed | Empty; Path } — 못 복사했으면(양식 컨트롤처럼 그림으로 못 내는 것) Failed, 복사는 됐는데
       클립보드가 비면 Empty 이고 둘 다 경고한다. 한 장이 비었다고 DRM 으로 단정하지 않는다 — 보이는 것이 다 비었을 때만 그렇게 말한다 #>
    param($Item, [int]$Number, [string]$Target, [int]$TargetWidth)
    [void][DrmClipboard]::Clear()
    try {
        [void]$Item.Source.CopyPicture($XL_SCREEN, $XL_PICTURE)   # Range 는 값을 돌려준다 — 출력에 섞이면 그림으로 세어진다
    } catch {
        Write-Warning ($EXCEL_COPY_FAILED -f $Number, $Item.Label, $_.Exception.Message)
        return @{ State = 'Failed' }
    }
    $Bits = [DrmClipboard]::EnhMetaFileBits()
    if ($null -eq $Bits) {
        Write-Warning ($EXCEL_CLIPBOARD_EMPTY -f $Number, $Item.Label)
        return @{ State = 'Empty' }
    }
    $Bitmap = ConvertFrom-MetafileBits $Bits $TargetWidth
    return @{ State = 'Saved'; Path = (Save-Shot $Bitmap $Target) }
}

function Assert-ExcelShotsMade {
    <# 엑셀 그림을 한 장도 못 떴으면 까닭 갈래 — 보이는 것이 다 클립보드가 비었다 · 고른 번호에 차트 · 그림이 없다 · 그 밖 — 를 대며 던진다. 셈 #>
    param([int]$Made, [int]$Empty, [bool]$Pictures)
    if ($Made -gt 0) { return }
    if ($Empty -gt 0) { throw ($EXCEL_ALL_EMPTY -f $Empty) }
    if ($Pictures) { throw $EXCEL_NO_PICTURES }
    throw $EXCEL_NONE
}

function Save-ExcelVisuals {
    <# 엑셀 통합문서의 그림을 뜨는 걸음을 엮는다 — 띄우고 열기 → 뜰 것 목록 → 고른 번호마다 하나 뜨기(-Pictures 거르기 · 숨김은 건너뛴다)
       → 닫기 → 하나도 못 떴으면 멈춤. 내는 것: @{ Path; Label } 들 #>
    param([IO.FileInfo]$File, [string]$Selection, [string]$Out, [string]$Tag, [int]$TargetWidth, [bool]$Pictures, [hashtable]$SpawnedPids, [IntPtr]$Job)
    $Excel = $null
    $BookSession = $null
    $Made = @()
    $Empty = @()
    try {
        $Excel = New-OfficeApp -AppName 'Excel' -SpawnedPids ([ref]$SpawnedPids) -Job $Job

        $BookSession = Open-ReadOnlyBook -App $Excel -LiteralPath $File.FullName
        $Items = @(Get-ExcelVisuals $BookSession.Document)
        if ($Items.Count -lt 1) { throw $EXCEL_EMPTY }

        foreach ($Number in (ConvertTo-PageNumbers $Selection $Items.Count '그림')) {
            $Item = $Items[$Number - 1]
            if (-not (Test-ExcelVisualWanted -Item $Item -Pictures $Pictures)) { continue }
            if ($Item.Hidden) { Write-Warning ($EXCEL_HIDDEN -f $Number, $Item.Label); continue }
            $Got = Save-ExcelVisual -Item $Item -Number $Number -Target (Join-Path $Out ($EXCEL_VISUAL_NAME -f $Number, $Tag)) -TargetWidth $TargetWidth
            if ($Got.State -eq 'Saved') { $Made += [pscustomobject]@{ Path = $Got.Path; Label = $Item.Label } }
            elseif ($Got.State -eq 'Empty') { $Empty += $Item.Label }
        }
    } finally {
        # 보호 문서의 그림을 클립보드에 남기지 않는다
        try { [void][DrmClipboard]::Clear() } catch { }
        Close-OwnedDocument $BookSession
        Close-OfficeApps -AppByName @{ Excel = $Excel } -SpawnedPids $SpawnedPids -Job $Job
    }
    Assert-ExcelShotsMade -Made $Made.Count -Empty $Empty.Count -Pictures $Pictures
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

function Get-WordPictureSources {
    <# 워드 문서의 그림 — 글 안 그림(InlineShapes)과 떠 있는 그림 도형(Shapes 의 그림 · 연결 그림)을 그 자리(범위 · 닻)와 함께. 조회(문서) #>
    param($Doc)
    $Sources = @($Doc.InlineShapes | ForEach-Object { [pscustomobject]@{ Shape = $_; Place = $_.Range } })
    $Sources += @($Doc.Shapes | Where-Object { Test-PictureType ([int]$_.Type) } |
        ForEach-Object { [pscustomobject]@{ Shape = $_; Place = $_.Anchor } })
    return $Sources
}

function Get-PlacePage($Place) {
    <# 그 자리(범위 · 닻)가 놓인 쪽 번호 — 못 물으면 0. 조회(문서) #>
    try { return [int]$Place.Information($WD_PAGE_NUMBER) } catch { return 0 }
}

function Get-WordPane($Window) {
    <# 창의 첫 창틀 — 인쇄 모양의 쪽들이 여기 선다. 조회(문서) #>
    return $Window.Panes.Item(1)
}

function Save-WordPictures {
    <# 워드 문서의 고른 쪽 그림을 하나씩 떠 낸다 — 잇달아 지면 멈추고, 하나도 못 떴으면 던진다. 그림을 고르는(Select) 길이라 선택이 옮겨
       가므로 사람이 열어 둔 문서를 돌려받았으면 뜨지 않는다. 클립보드를 쓰면 -Clip 에 적는다. 내는 것: @{ Path; Label } 들. 워드 문서 · 클립보드 #>
    param($Word, $Doc, [bool]$Owned, [int[]]$Selected, [string]$Pages, [string]$Out, [string]$Tag, [int]$TargetWidth, $Clip)
    if (-not $Owned) { throw $WORD_HELD_BY_PERSON }
    $Shown = @()
    $Index = 0
    $Misses = 0
    foreach ($Source in @(Get-WordPictureSources -Doc $Doc)) {
        $Index++
        $Page = Get-PlacePage $Source.Place
        if ($Pages -and $Selected -notcontains $Page) { continue }
        $Label = $WORD_PICTURE_LABEL -f $Page, $Index
        $Target = Join-Path $Out ($WORD_PICTURE_NAME -f $Index, $Tag)
        $Shape = $Source.Shape
        $Clip.Used = $true
        $Saved = Save-CopiedPicture { $Shape.Select(); $Word.Selection.CopyAsPicture() } $Target $Label $TargetWidth
        if ($Saved) { $Shown += [pscustomobject]@{ Path = $Saved; Label = $Label } }
        if (Step-CopyMisses -Misses ([ref]$Misses) -Saved ([bool]$Saved)) {
            Write-Warning ($WORD_COPY_BLOCKED -f $PICTURE_MISS_MAX, $Index)
            break
        }
    }
    if ($Shown.Count -eq 0) { throw $WORD_NONE }
    return $Shown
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

function Save-WordTables {
    <# 표마다 클립보드로 받아 PNG 로 쓰고 그 경로를 낸다 — 쪽을 골랐으면 그 쪽에서 시작하는 표만. 표는 EnhMetaFileBits 가 없어 클립보드로
       받는다(쪽 그림보다 크게 본다 · 상류에서 빌렸다 · references/SOURCES.md). 한 표가 지면 경고하고 넘어간다. 클립보드를 쓰면 -Clip 에
       적는다. 워드 문서 · 클립보드 #>
    param($Doc, [int[]]$Selected, [string]$Pages, [string]$Out, [string]$Tag, [int]$TargetWidth, $Clip)
    $TableCount = [int]$Doc.Tables.Count
    for ($Index = 1; $Index -le $TableCount; $Index++) {
        $Table = $Doc.Tables.Item($Index)
        try {
            if ($Pages) {
                $Start = $Table.Range.Duplicate
                $Start.Collapse($WD_COLLAPSE_START)
                if ($Selected -notcontains [int]$Start.Information($WD_PAGE_NUMBER)) { continue }
            }
            $Clip.Used = $true
            [void][DrmClipboard]::Clear()
            [void]$Table.Range.CopyAsPicture()
            $Bits = [DrmClipboard]::EnhMetaFileBits()
            if ($null -eq $Bits) { Write-Warning ($WORD_TABLE_EMPTY -f $Index); continue }
            $Bitmap = ConvertFrom-MetafileBits $Bits $TargetWidth
            Save-Shot $Bitmap (Join-Path $Out ($WORD_TABLE_NAME -f $Index, $Tag))
        } catch {
            Write-Warning ($WORD_TABLE_FAILED -f $Index, $_.Exception.Message)
        } finally {
            Release-Com $Table
        }
    }
}

function Close-WordShots {
    <# 워드 그림 뜨기의 끝 정리를 엮는다 — 클립보드를 썼으면 비우고(보호 문서의 그림을 클립보드에 남기지 않는다) · 창틀과 창을 놓고 · 이
       판이 연 문서를 닫고 · 앱을 끝낸다 #>
    param($Clip, $Pane, $Window, $DocSession, $Word, [hashtable]$SpawnedPids, [IntPtr]$Job)
    if ($Clip.Used) { try { [void][DrmClipboard]::Clear() } catch { } }
    Release-Com $Pane
    Release-Com $Window
    Close-OwnedDocument $DocSession
    Close-OfficeApps -AppByName @{ Word = $Word } -SpawnedPids $SpawnedPids -Job $Job
}

function Save-WordShots {
    <# 워드 문서의 그림을 뜨는 걸음을 엮는다 — 띄우고 열고 인쇄 모양 · 쪽 수 → 고른 쪽 →
       그림만이면 그림 하나씩, 아니면 쪽마다와 표마다 → 끝 정리. 내는 것: @{ Pages = 쪽 그림 경로들; Tables = 표 그림 경로들;
       Pictures = @{ Path; Label } 들 } #>
    param([IO.FileInfo]$File, [string]$Pages, [bool]$Pictures, [string]$Out, [string]$Tag, [int]$TargetWidth, [hashtable]$SpawnedPids, [IntPtr]$Job)
    $Word = $null
    $DocSession = $null
    $Window = $null
    $Pane = $null
    $Clip = [pscustomobject]@{ Used = $false }
    $Made = @()
    $Tables = @()
    $Shown = @()
    try {
        $Word = New-OfficeApp -AppName 'Word' -SpawnedPids ([ref]$SpawnedPids) -Job $Job
        $DocSession = Open-ReadOnlyWord -App $Word -LiteralPath $File.FullName -OffRecent $true
        $Doc = $DocSession.Document
        $Window = Open-WordWindow -Doc $Doc
        Set-WordPrintView -Window $Window
        $Pane = Get-WordPane $Window
        $Selected = @(ConvertTo-PageNumbers $Pages (Get-WordShotPageCount -Pane $Pane))
        if ($Pictures) {
            $Shown = @(Save-WordPictures -Word $Word -Doc $Doc -Owned $DocSession.Owned -Selected $Selected -Pages $Pages -Out $Out -Tag $Tag -TargetWidth $TargetWidth -Clip $Clip)
        } else {
            $Made = @(Save-WordPages -Pane $Pane -Selected $Selected -Out $Out -Tag $Tag -TargetWidth $TargetWidth)
            $Tables = @(Save-WordTables -Doc $Doc -Selected $Selected -Pages $Pages -Out $Out -Tag $Tag -TargetWidth $TargetWidth -Clip $Clip)
        }
    } finally {
        Close-WordShots -Clip $Clip -Pane $Pane -Window $Window -DocSession $DocSession -Word $Word -SpawnedPids $SpawnedPids -Job $Job
    }
    return @{ Pages = $Made; Tables = $Tables; Pictures = $Shown }
}

function Save-PdfShots {
    <# PDF 의 쪽 그림을 뜨는 걸음을 엮는다 — 준비(판독 엔진은 안 세운다) → Acrobat 창에서 고른 쪽(비면 다) 받기(Save-AcrobatPages) → 끝 정리
       (Job 손잡이를 닫는다 — 남은 이 판의 Acrobat 이 있으면 함께 끝난다). 내는 것: @{ Path; Label = $null } 들 #>
    param([IO.FileInfo]$File, [string]$Pages, [string]$Out, [string]$Tag, [IntPtr]$Job)
    try {
        $session = New-ScanSession -Job $Job -Ocr $false
        $picked = @(ConvertTo-NumberList -Value $Pages -Name 'Pages')
        foreach ($shot in @(Save-AcrobatPages -Session $session -LiteralPath $File.FullName -Pages $picked -Dir $Out -NameFormat $WORD_PAGE_NAME -Tag $Tag)) {
            [pscustomobject]@{ Path = $shot.Png; Label = $null }
        }
    } finally {
        Close-OfficeApps -Job $Job
    }
}

function Join-WordShotVisuals {
    <# 워드 그림 뜨기의 결과를 맺을 뜬 것 열로 — 쪽 그림 · 표 그림(딱지 없음) 뒤에 그림만(딱지 있음). 셈 #>
    param($Shots)
    @(@($Shots.Pages) + @($Shots.Tables) | ForEach-Object { [pscustomobject]@{ Path = $_; Label = $null } }) + @($Shots.Pictures)
}

function Format-WordShotSummary {
    <# 워드 그림 뜨기의 요약 — 그림만이면 그림 수, 표가 있으면 쪽 · 표 수, 아니면 쪽 수. 말 #>
    param($Shots, [bool]$Pictures)
    if ($Pictures) { return (Format-PictureSummary @($Shots.Pictures).Count) }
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
    <# 남긴 그림 자리를 짓고 이 부름의 기록 자리와 그림 꼬리를 낸다 — 못 지으면 경고하고 남기지 않는 판(New-NoShotRecord)을 낸다. 그 경고는
       기록에 안 담는다(-Warned 를 비운다). 남긴 자리 #>
    param([IO.FileInfo]$File, [string]$Pages, [bool]$Pictures, [int]$Width, [int]$MaxEdge, $Warned)
    try {
        $KeepDir = Get-DocKeepDir -LiteralPath $File.FullName
        $Named = Get-ShotRecordName -Pages $Pages -Pictures $Pictures -Width $Width -MaxEdge $MaxEdge
        [void](New-Item -ItemType Directory -Path $KeepDir -Force)
        return @{ KeepDir = $KeepDir; Record = (Join-Path $KeepDir $Named.Name); Tag = $Named.Tag }
    } catch {
        Write-Warning ($KEEP_DIR_FAILED -f $_.Exception.Message)
        $Warned.Clear()
        return (New-NoShotRecord)
    }
}

function Remove-ShotRecord {
    <# 다시 뜨는 판(-NoKeep) — 이 부름의 기록을 걷는다. 안 걷으면 잘못 떠서 남은 그림이 다음 부름에 다시 답으로 나온다. 못 걷으면 경고하고
       그 경고는 기록에 안 담는다(-Warned 를 비운다). 남긴 자리 #>
    param([IO.FileInfo]$File, [string]$Pages, [bool]$Pictures, [int]$Width, [int]$MaxEdge, $Warned)
    try {
        $Record = Join-Path (Get-DocKeepDir -LiteralPath $File.FullName) (Get-ShotRecordName -Pages $Pages -Pictures $Pictures -Width $Width -MaxEdge $MaxEdge).Name
        if (Test-Path -LiteralPath $Record) { Remove-Item -LiteralPath $Record -Force }
    } catch {
        Write-Warning ($RECORD_DROP_FAILED -f $_.Exception.Message)
        $Warned.Clear()
    }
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

function Open-ShotOut {
    <# 그림을 놓을 폴더 — 남기는 판은 남긴 자리, 아니면 -OutDir(없으면 임시 자리 drm-pages\<이름>-<시각>)를 지어 그 온전한 경로. 파일 #>
    param([string]$KeepDir, [string]$OutDir, [string]$Stem)
    if ($KeepDir) { return $KeepDir }
    if (-not $OutDir) { $OutDir = Get-TempShotDir -Sub 'drm-pages' -Stem $Stem }
    return (New-Item -ItemType Directory -Path $OutDir -Force).FullName
}

function Get-ShotPaths {
    <# 뜬 것들의 PNG 경로 열. 셈 #>
    param($Visuals)
    $Visuals | ForEach-Object { $_.Path }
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
    $Converted = Convert-ShotsToWebp -Png @(Get-ShotPaths -Visuals $Visuals) -MaxEdge $MaxEdge
    $Shots = @(ConvertTo-ShotNames -Visuals $Visuals -Converted $Converted)
    Save-ShotRecord -Record $Record -Summary $Summary -Shots $Shots -Warned $Warned
    Write-Shots -Summary $Summary -Shots $Shots -From $Out -KeepDir $KeepDir -OutDir $OutDir
}

function Format-PictureSummary([int]$Count) {
    <# 그림만 뜬 판의 요약 — 그림 수. 말 #>
    return ($SUMMARY_PICTURES -f $Count)
}

function Assert-CaptureFormat {
    <# 이 확장자를 이 부름으로 뜨나 — 덱은 -Pictures 일 때만 · PDF 는 그림만 뜨는 길이 없다 · 받는 확장자 밖은 멈춘다. 셈 #>
    param([string]$Ext, [bool]$IsPdf, [bool]$Pictures)
    if ($Ext -in $DeckExtensions -and -not $Pictures) { throw $DECK_NEEDS_PICTURES }
    if ($IsPdf -and $Pictures) { throw $PDF_NO_PICTURES }
    if ($Ext -notin ($WordExtensions + $ExcelExtensions + $DeckExtensions)) { throw ($UNSUPPORTED_FORMAT -f $Ext) }
}

# ── 입구 — 문서함 문 → 꼴 → 남긴 그림 → 꼴별 그림 손 → 맺기 ────────────────────────
# 문서함 문은 꼴 가르기 · 앱 띄우기보다 앞이다 — 등급을 모르는 문서함 받은 파일은 안 연다
$File = Get-Item -LiteralPath $Path
Assert-EcmGateOpen -LiteralPath $File.FullName -Gated $EcmGated
$Ext = $File.Extension.ToLowerInvariant()
$IsPdf = Test-PdfPath -LiteralPath $File.FullName
Assert-CaptureFormat -Ext $Ext -IsPdf $IsPdf -Pictures $Pictures
# PDF 의 쪽 그림은 Acrobat 이 그린 PDF 자신의 쪽이다 — 글(워드 변환 쪽)과 번호가 어긋날 수 있다고 먼저 이른다
if ($IsPdf) { Write-Output "($PDF_PAGES_OWN)" }

# 번호가 아닌 쪽 고름은 뒤(번호 풀기)에서 까닭을 대며 멈추므로 기록을 안 짓는다
$Keep = New-NoShotRecord
$RecordArgs = @{ File = $File; Pages = $Pages; Pictures = $Pictures; Width = $Width; MaxEdge = $MaxEdge; Warned = $Warned }
if (Test-NumberPick $Pages) {
    if ($NoKeep) { Remove-ShotRecord @RecordArgs } else { $Keep = Open-ShotRecord @RecordArgs }
}
$Kept = Read-ShotRecord -Record $Keep.Record
if (Test-ShotsKept -Kept $Kept -KeepDir $Keep.KeepDir) {
    Write-KeptShotsNote -Name $File.Name -Warnings $Kept.Warnings
    Write-Shots -Summary $Kept.Summary -Shots $Kept.Shots -From $Keep.KeepDir -KeepDir $Keep.KeepDir -OutDir $OutDir
    return
}
$Out = Open-ShotOut -KeepDir $Keep.KeepDir -OutDir $OutDir -Stem $File.BaseName

# 띄우기와 끝내기는 읽는 부품이 든다(New-OfficeApp · Close-OfficeApps). 붙은 파워포인트가 사람의 것인지 New-OfficeApp 이
# $PptWasRunning 에 적는다
$PptWasRunning = $false
$spawnedPids = @{}                     # 이 판이 띄운 PID → 앱 이름
$officeJob = New-OfficeJob
$Finish = @{ Out = $Out; MaxEdge = $MaxEdge; Record = $Keep.Record; Warned = $Warned; KeepDir = $Keep.KeepDir; OutDir = $OutDir }

if ($Ext -in $DeckExtensions) {
    $Visuals = @(Save-DeckPictures -File $File -Selection $Pages -Out $Out -Tag $Keep.Tag -TargetWidth $Width -SpawnedPids $spawnedPids -Job $officeJob)
    Complete-Shots -Summary (Format-PictureSummary $Visuals.Count) -Visuals $Visuals @Finish
    return
}

if ($Ext -in $ExcelExtensions) {
    $Visuals = @(Save-ExcelVisuals -File $File -Selection $Pages -Out $Out -Tag $Keep.Tag -TargetWidth $Width -Pictures $Pictures -SpawnedPids $spawnedPids -Job $officeJob)
    Complete-Shots -Summary (Format-PictureSummary $Visuals.Count) -Visuals $Visuals @Finish
    return
}

if ($IsPdf) {
    $Visuals = @(Save-PdfShots -File $File -Pages $Pages -Out $Out -Tag $Keep.Tag -Job $officeJob)
    Complete-Shots -Summary ($SUMMARY_PAGES -f $Visuals.Count) -Visuals $Visuals @Finish
    return
}

$WordShots = Save-WordShots -File $File -Pages $Pages -Pictures $Pictures -Out $Out -Tag $Keep.Tag -TargetWidth $Width -SpawnedPids $spawnedPids -Job $officeJob
Complete-Shots -Summary (Format-WordShotSummary -Shots $WordShots -Pictures $Pictures) -Visuals @(Join-WordShotVisuals -Shots $WordShots) @Finish
