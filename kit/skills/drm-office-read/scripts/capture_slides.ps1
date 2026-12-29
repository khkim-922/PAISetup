<#
.SYNOPSIS
    덱의 고른 장(안 주면 첫 장)을 슬라이드쇼로 띄워 지면만 화면에서 찍는다 — 쇼 창이 앞으로 안 나오면 엉뚱한 창을 찍지 않고 멈추고, 장마다 그림이 멎기를 얼마나 기다리나, 앞서 찍은 장을 다시 쓰나가 여기서 정해진다.

.DESCRIPTION
    슬라이드쇼로 화면에 띄우고 `Graphics.CopyFromScreen()` 으로 화면 버퍼를 읽어 지면만 집고, 줄인 WebP 로 낸다(못 줄이면 PNG).
    DRM 필터가 디스크에 쓰는 산출물(`Slide.Export()` · PDF 변환)을 가로채서 디스크를 안 거친다. 찍는 동안 화면을 가져간다.
    내는 것 — 장 차례대로 그림 경로 한 줄씩. 걸리기 쉬운 자리(전경 잠금 · 화면 배율 · 띠 · 발표자 보기)는 references/DESIGN.md.

.PARAMETER Path
    캡처할 .pptx 경로.

.PARAMETER Slides
    캡처할 슬라이드 번호. 쉼표나 공백으로 여럿 준다 (예: "3,8"). 생략하면 1번만.
    번호가 아닌 낱말(범위 "3-5" 따위)이 있으면 그 낱말을 대며 멈춘다 — 읽는 부품의 ConvertTo-NumberList 가 푼다.

.PARAMETER OutDir
    이미지를 더 둘 폴더. 찍은 장은 남긴 자리(아래 「남긴 그림」)에 남고, 이 값을 주면 그 폴더에도
    `slide-<장>` 으로 한 벌 놓아 그 경로를 낸다. `-NoKeep` 일 때는 여기에만 찍고, 생략하면 임시 폴더
    아래 `drm-slides\<덱 이름>-<시각>\` 을 짓는다 — 현재 폴더로 떨구면 그 폴더가 저장소이거나
    표본 폴더일 때 산출물이 섞인다.

.PARAMETER NoKeep
    찍은 그림을 남기지도, 남긴 그림을 쓰지도 않는다. 짓는 중인 덱의 검수처럼 저장할 때마다
    바이트가 달라지는 덱은 판마다 한 벌씩 쌓이므로 이 값으로 찍는다. 같은 덱에서 앞서 남긴 그 장은
    걷으니, 잘못 찍혀 남은 그림(빈 첫 화면 · 엉뚱한 창)은 이 값 한 판으로 물린다.

.PARAMETER MaxEdge
    줄인 뒤 긴 변 픽셀. 안 주면 줄이는 손의 기본 눈금을 따른다 — 눈금의 값은 그 손이 든다(읽는 부품의 Convert-ShotsToWebp).
    비전 토큰은 치수가 정한다(`⌈가로/28⌉ × ⌈세로/28⌉`) — 작은 글자를 더 크게 봐야 할 때만 올린다.
    준 값은 남긴 그림의 이름에 붙어(`.e<긴 변>`), 눈금이 다른 판의 그림과 안 섞인다.

.PARAMETER EcmGated
    문서함(ECM) 에이전트가 받은 파일도 찍는다. 이 값 없이 그 폴더의 덱을 주면 파워포인트를 띄우기 전에 멈춘다 — 이 스킬은 문서의
    보안등급을 모른다. 스킬 company-ecm 의 손이 등급 문을 지난 답에서 이를 때만 준다(바탕 office-base.ps1 의 Assert-EcmGateOpen).

.EXAMPLE
    powershell -File capture_slides.ps1 -Path out.pptx -Slides "3,8"
#>
[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)][string]$Path,
    [string]$Slides = "1",
    [string]$OutDir,
    [int]$MaxEdge = 0,         # 0 = 줄이는 손의 기본 눈금
    [int]$Wait = 4000,         # 장마다 그림이 다 그려지기를 기다리는 한도(ms) — 그림이 멎으면 먼저 찍는다(Wait-SlideDrawn)
    # 찍은 그림을 남기지도, 남긴 그림을 쓰지도 않는다 — -OutDir(없으면 임시 폴더)에만 찍는다
    [switch]$NoKeep,
    [switch]$EcmGated          # 문서함 에이전트가 받은 파일도 찍는다 — 위 .PARAMETER EcmGated
)

$ErrorActionPreference = 'Stop'
# 화면 줄은 UTF-8 이다 — 안 걸면 콘솔의 코드 페이지(한국어 윈도우는 949)로 나가, 그것을 UTF-8 로 읽는 셸(Git Bash)에서 그림 경로가 깨진다
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
. (Join-Path $PSScriptRoot 'office-session.ps1')
# 띄우기 · 끝내기 · 남긴 자리와 지문 · 그림 줄이기 · 그림 견줌(Acrobat 쪽 받기의 형) — 읽는 조각(싣개 office-read.ps1)은 안 싣는다
foreach ($piece in @('office-values.ps1', 'office-base.ps1', 'office-keep.ps1', 'acrobat-pages.ps1')) { . (Join-Path $PSScriptRoot $piece) }
Add-Type -AssemblyName System.Windows.Forms, System.Drawing
Add-Type @"
using System;
using System.Runtime.InteropServices;
public class Fg {
  [DllImport("user32.dll")] public static extern IntPtr GetForegroundWindow();
  [DllImport("user32.dll")] public static extern int GetWindowThreadProcessId(IntPtr h, out int pid);
  [DllImport("user32.dll")] public static extern bool SetProcessDPIAware();
  public static int Pid() {
    int pid; GetWindowThreadProcessId(GetForegroundWindow(), out pid); return pid;
  }
}
"@
# ⚠ 화면 배율이 100 % 가 아니면 DPI 를 모르는 프로세스의 Screen.Bounds 는 논리 치수(2560 → 2048)인데 CopyFromScreen 은
# 실제 픽셀을 집어, 지면의 왼쪽 위만 찍힌다. 치수를 읽기 전에 실제 픽셀로 맞춘다
[void][Fg]::SetProcessDPIAware()

# 쇼 창을 기다리는 횟수와 틈(ms) — 바로 물으면 null 이 온다
$SHOW_WAIT_TRIES = 25  # 슬라이드쇼 창이 뜨기를 다시 묻는 횟수
$SHOW_WAIT_MS = 300  # 슬라이드쇼 창을 다시 묻기까지의 틈(ms)
# 쇼 창을 앞으로 올려 보는 횟수와 걸음 사이의 틈(ms) — Alt 로 전경 잠금을 푼 뒤 · 앞으로 올린 뒤 · 올라왔나를 다시 보는 틈
$FRONT_TRIES = 6  # 쇼 창을 앞으로 올려 보는 횟수(다 해도 안 올라오면 찍지 않고 멈춘다)
$ALT_SETTLE_MS = 250
$ACTIVATE_SETTLE_MS = 350
$FRONT_POLL_MS = 50
# 장 그림을 집는 틈(ms) · 그림이 그대로여야 멎은 것으로 보는 동안(ms — 느린 넘기기 효과는 한 틈 사이에 거의 안 바뀌어, 한 틈의 견줌으로는
# 효과 가운데를 멎은 것으로 읽는다) · 한 색으로 볼 밝기 폭(0~255 — 그려지기 전의 빈 쇼 창은 한 색이다). 멎었다고 볼 차는 Acrobat 쪽 받기(acrobat-pages.ps1)의 $SHOT_STILL_DIFF
$DRAWN_POLL_MS = 150  # 장이 다 그려졌나를 다시 보는 틈(ms)
$DRAWN_STILL_MS = 600  # 그림이 이만큼 그대로면 다 그려진 것으로 보고 찍는다(ms)
$BLANK_SPREAD = 4
# 쇼 포인터 꼴 — 늘 숨김(ppSlideShowPointerAlwaysHidden)
$PP_POINTER_HIDDEN = 3
# 장 그림의 이름 — 꼬리는 남기는 판에만 단다: 애니메이션을 끄고 찍은 장의 표지($SHOWN_TAG)와, 긴 변을 줬으면 그 값(안 준 판은 줄이는 손의 기본
# 눈금이라 달 값이 없다)
$SLIDE_NAME = 'slide-{0}{1}'
# 눌러야 나타나는 글 · 그림까지 다 나타난 채 찍은 장의 표지 — 남긴 그림은 이 표지가 있는 것만 답으로 쓴다. 표지가 없는 그림(사람이 열어 둔 덱을 찍은 것
# 따위)은 무엇이 빠졌는지 모른다
$SHOWN_TAG = '.shown'
# 그 장으로 남긴 것 전부 — 표지가 있든 없든, 긴 변을 안 준 판(slide-<장>.shown.webp)과 준 판(slide-<장>.shown.e<긴 변>.webp). 다른 장 · 그림만 뜬 것은 안 걸린다
$KEPT_SLIDE_PATTERN = '^' + ($SLIDE_NAME -f '{0}', ('({0})?(\.e\d+)?' -f [regex]::Escape($SHOWN_TAG))) + [regex]::Escape($KEPT_SHOT_EXT) + '$'

# ── 말 ─────────────────────────────────────────────────────────────────
$NO_SLIDES = 'Slides 에 슬라이드 번호가 없다'
$KEEP_DIR_FAILED = '남길 자리를 못 지었다({0}) — 이번에는 남기지 않고 찍는다'
$KEPT_DROP_FAILED = '앞서 남긴 그림을 못 걷었다({0}) — 다음 부름이 그 그림으로 답할 수 있다'
$KEPT_SLIDES_LINE = '  남긴 그림 {0}장 — 같은 덱에서 앞서 찍어 다시 안 찍었다 · {1} (다시 찍으려면 -NoKeep)'
$SHOW_NOT_UP = '슬라이드쇼 창이 뜨지 않았다 — 보호된 보기로 열렸는지 본다 (기다림 {0:N1} 초 · 쇼 창 {1} · 마지막 오류: {2})'
$SHOW_COUNT_UNKNOWN = '못 읽음'
$NO_ERROR = '없음'
$CLIP_WHOLE_SCREEN = '지면 치수를 못 읽어 화면을 통째로 찍는다 ({0}x{1}) — 띠까지 값을 문다'
$CLIP_PAGE_ONLY = '  지면만 집는다 — {0}x{1} @ {2},{3}   (화면 {4}x{5} · 띠 {6:N0}%)'
$ANIMATION_KEPT = '사람이 열어 둔 덱이라 그 덱의 애니메이션 설정을 안 바꿨다 — 눌러야 나타나는 글 · 그림은 빠진 채 찍힌다. 다음 부름은 이 그림으로 답하지 않는다. 다 보이게 찍으려면 덱을 닫고 다시 부른다'
$SHOW_NOT_FRONT = '슬라이드쇼 창이 전경으로 오지 않았다 — 다른 창이 찍힐 자리라 멈춘다'

# ── 남긴 장 그림 ────────────────────────────────────────────────────────
# 남긴 글자 곁의 폴더(Get-KeptShotDir)에 「slide-<장>.shown.webp」(-MaxEdge 를 준 판은 「slide-<장>.shown.e<긴 변>.webp」)가 있는 장은 안 찍는다.
# PNG 로 남은 장(줄이기가 졌다)은 남긴 것으로 치지 않는다 — 다시 찍어 줄이기를 한 번 더 해 본다

function Assert-SlidesGiven([int[]]$Slides) {
    <# 찍을 장 번호가 하나라도 있나 — 없으면 던진다. 셈 #>
    if ($Slides.Count -eq 0) { throw $NO_SLIDES }
}

function Get-KeptSlidesMatch([int[]]$Slides) {
    <# 고른 장으로 남긴 그림 전부의 이름 무늬 — 장마다의 무늬($KEPT_SLIDE_PATTERN)를 「또는」으로 잇는다. 셈 #>
    return ((@($Slides | ForEach-Object { '(?:' + ($KEPT_SLIDE_PATTERN -f $_) + ')' })) -join '|')
}

function Get-SlideTag {
    <# 장 그림 이름의 꼬리 — 남기는 판이면 다 나타난 채 찍은 표지($SHOWN_TAG)와, 긴 변을 줬을 때 「.e<긴 변>」. -Shown 이 거짓이면(사람이 열어 둔
       덱이라 애니메이션을 못 껐다) 표지를 뺀다. 남기지 않는 판은 빈 글. 셈 #>
    param([string]$KeepDir, [int]$MaxEdge, [bool]$Shown = $true)
    if (-not $KeepDir) { return '' }
    return "$(if ($Shown) { $SHOWN_TAG })$(Format-EdgeTag -MaxEdge $MaxEdge)"
}

function Get-SlideStem([int]$N, [string]$Tag) {
    <# 장 그림의 이름(확장자 없이). 셈 #>
    return ($SLIDE_NAME -f $N, $Tag)
}

function Find-KeptSlides {
    <# 남긴 자리에 그 꼬리(-Tag — Get-SlideTag)의 WebP 로 남은 장을 찾는다 — 내는 것: 장 번호 → 그림 경로 해시(남기지 않는 판은 빈 해시). 남긴 자리 #>
    param([string]$KeepDir, [int[]]$Slides, [string]$Tag)
    $found = @{}
    if (-not $KeepDir) { return $found }
    foreach ($n in $Slides) {
        $keptShot = Join-Path $KeepDir ((Get-SlideStem $n $Tag) + $KEPT_SHOT_EXT)
        if (Test-Path -LiteralPath $keptShot) { $found[$n] = $keptShot }
    }
    return $found
}

function Select-SlidesToShoot {
    <# 찍을 장 — 고른 장 가운데 남긴 그림이 없는 것(한 번씩). 셈 #>
    param([int[]]$Slides, [hashtable]$Result)
    $Slides | Where-Object { -not $Result.ContainsKey($_) } | Select-Object -Unique
}

function Write-KeptSlidesNote([int]$Count, [string]$KeepDir) {
    <# 남긴 그림으로 답한 장이 있으면 그 수와 자리를 이른다. 말 #>
    if ($Count -gt 0) { Write-Host ($KEPT_SLIDES_LINE -f $Count, $KeepDir) }
}

function Write-Shots {
    <# 낼 그림을 장 차례대로 낸다 — 남긴 그림 셈을 이르고, 남긴 자리에서 찍었고 -OutDir 를 받았으면 그 폴더로 「slide-<장>」 으로 베껴 그
       경로를 낸다 #>
    param([int[]]$Slides, [hashtable]$Result, [int]$KeptCount, [string]$KeepDir, [string]$OutDir)
    Write-KeptSlidesNote -Count $KeptCount -KeepDir $KeepDir
    $copyTo = Resolve-ShotCopyDir -KeepDir $KeepDir -OutDir $OutDir
    foreach ($n in $Slides) {
        $shot = $Result[$n]
        if (-not $shot) { continue }
        if ($copyTo) { $shot = Copy-ShotFile -Source $shot -Dir $copyTo -Name (Get-SlideStem $n ([IO.Path]::GetExtension($shot))) }
        Write-Output $shot
    }
}

function Set-ShotResults {
    <# 찍은 장마다 나갈 그림(줄였으면 WebP)을 장 번호 → 그림 해시에 둔다. 셈 #>
    param([hashtable]$Result, $Made, [hashtable]$Converted)
    foreach ($shot in $Made) { $Result[$shot.N] = $Converted[$shot.Png] }
}

# ── 장 찍기 ─────────────────────────────────────────────────────────────

function Start-SlideShow {
    <# 발표자 보기를 끄고 쇼를 띄운다 — 모니터가 둘이면 파워포인트가 발표자 보기를 띄워 이 창에는 잘린 슬라이드와 다음 장 미리보기가
       찍히므로 쇼를 띄우기 전에 끈다. 애니메이션도 끈다 — 장으로 바로 넘기면 누르기 전의 상태라, 눌러야 나타나는 글 · 그림이 빠진 채 찍힌다.
       이 판이 연 덱(-Owned)만이다: 그 설정은 덱에 남아 사람의 덱을 고친 것이 된다(그 판은 그렇다고 경고한다). 파워포인트 #>
    param($Pres, [bool]$Owned)
    $Pres.SlideShowSettings.ShowPresenterView = 0
    if ($Owned) { $Pres.SlideShowSettings.ShowWithAnimation = 0 } else { Write-Warning $ANIMATION_KEPT }
    $Pres.SlideShowSettings.Run() | Out-Null
}

function Wait-SlideShowWindow {
    <# 슬라이드쇼 창이 설 때까지 기다려 그 창을 낸다 — 못 서면 기다린 시간 · 쇼 창 수 · 마지막 오류를 대며 던진다(늦었나 · 안 섰나 ·
       무슨 오류였나가 실패 말에 남게). 파워포인트 #>
    param($Pres, $Ppt)
    $watch = [Diagnostics.Stopwatch]::StartNew()
    $lastError = $null
    $show = $null
    for ($i = 0; $i -lt $SHOW_WAIT_TRIES -and $null -eq $show; $i++) {
        Start-Sleep -Milliseconds $SHOW_WAIT_MS
        try { $show = $Pres.SlideShowWindow } catch { $show = $null; $lastError = $_.Exception.Message }
    }
    if ($null -eq $show) {
        $showCount = try { $Ppt.SlideShowWindows.Count } catch { $SHOW_COUNT_UNKNOWN }
        throw ($SHOW_NOT_UP -f ($watch.ElapsedMilliseconds / 1000.0), $showCount, $(if ($lastError) { $lastError } else { $NO_ERROR }))
    }
    return $show
}

function Get-PrimaryScreen {
    <# 주 화면의 네모(실제 픽셀 — 맨 위에서 DPI 인식으로 돌렸다). 조회(화면) #>
    return [System.Windows.Forms.Screen]::PrimaryScreen.Bounds
}

function Get-SlideClip {
    <# 화면 크기와 지면 치수(PageSetup)로 집을 네모를 셈한다 — 「복판에 비율 맞춰」 규칙. 지면 치수를 못 읽으면 화면 통째다.
       ⚠ 띠를 픽셀 색으로 찾지 않는다 — 어두운 지면과 안 갈려 다크 표지를 잘라먹는다. 읽었나는 결과 치수가 아니라 PageKnown 이 든다.
       셈(덱의 지면 치수를 묻는다). 내는 것: @{ Rect; PageKnown; Band = 화면에서 띠가 차지하는 % } #>
    param($Pres, $Screen)
    $pageKnown = $false
    $clip = [System.Drawing.Rectangle]::new($Screen.X, $Screen.Y, $Screen.Width, $Screen.Height)
    try {
        $slideW = [double]$Pres.PageSetup.SlideWidth
        $slideH = [double]$Pres.PageSetup.SlideHeight
        if ($slideW -gt 0 -and $slideH -gt 0) {
            $k  = [Math]::Min($Screen.Width / $slideW, $Screen.Height / $slideH)
            $dw = [int][Math]::Round($slideW * $k)
            $dh = [int][Math]::Round($slideH * $k)
            $clip = [System.Drawing.Rectangle]::new(
                ($Screen.X + [int][Math]::Round(($Screen.Width  - $dw) / 2)),
                ($Screen.Y + [int][Math]::Round(($Screen.Height - $dh) / 2)),
                $dw, $dh)
            $pageKnown = $true
        }
    } catch { }
    $band = 100.0 - (100.0 * $clip.Width * $clip.Height / ($Screen.Width * $Screen.Height))
    return @{ Rect = $clip; PageKnown = $pageKnown; Band = $band }
}

function Write-ClipNote {
    <# 무엇을 집었나를 이른다 — 「지면만 집었나」를 눈으로 되묻지 않게. 지면 치수를 못 읽었으면 화면 통째라고 경고한다. 말 #>
    param($Clip, $Screen)
    if (-not $Clip.PageKnown) {
        Write-Warning ($CLIP_WHOLE_SCREEN -f $Screen.Width, $Screen.Height)
        return
    }
    Write-Host ($CLIP_PAGE_ONLY -f $Clip.Rect.Width, $Clip.Rect.Height, $Clip.Rect.X, $Clip.Rect.Y, $Screen.Width, $Screen.Height, $Clip.Band)
}

function Get-ShowHandle {
    <# 쇼 창의 손잡이 — 비어 오는 판은 Zero. 파워포인트 #>
    param($Show)
    $handle = [IntPtr]::Zero
    try { $handle = [IntPtr][long]$Show.HWND } catch { }
    return $handle
}

function Hide-ShowPointer {
    <# 쇼의 마우스 포인터를 늘 숨긴다 — 포인터가 보이는 동안 쇼는 왼쪽 아래에 조작 막대(앞 · 뒤 · 펜 · 확대)를 띄우고, 몇 초가 지나야 흐려진다.
       그림이 멎자마자 찍으면 그 막대가 지면에 함께 찍힌다. 못 숨기면(오래된 앱) 그대로 둔다. 파워포인트 #>
    param($Show)
    try { $Show.View.PointerType = $PP_POINTER_HIDDEN } catch { }
}

function Get-ShowSlideIndex {
    <# 쇼가 지금 선 장 번호 — 못 읽으면 0. 파워포인트 #>
    param($Show)
    try { return [int]$Show.View.Slide.SlideIndex } catch { return 0 }
}

function Select-ShowSlide {
    <# 쇼를 그 장으로 넘긴다. 파워포인트 #>
    param($Show, [int]$N)
    $Show.View.GotoSlide($N)
}

function Test-ShowFront {
    <# 앞에 있는 창이 이 슬라이드쇼 창인가 — 쇼 창의 손잡이로 가린다(프로세스 Id 만 보면 같은 파워포인트의 다른 덱 창도 지나간다).
       쇼 창 손잡이가 비어 오는 판에서는 프로세스 Id 로 본다. 조회(전경 창) #>
    param([IntPtr]$ShowHandle, [int]$AppPid)
    if ($ShowHandle -ne [IntPtr]::Zero) { return ([Fg]::GetForegroundWindow() -eq $ShowHandle) }
    return ([Fg]::Pid() -eq $AppPid)
}

function Wait-ShowFront {
    <# 쇼 창을 전경으로 올리고 올라왔는지 **확인한다** — 이미 앞이면 그대로, 아니면 Alt(전경 잠금 해제) · 앞으로 올리기 · 쇼 창 짚기를
       되풀이하며 올라오기를 본다. 안 올라오면 다른 창이 찍히는데 파일은 멀쩡히 생긴다. 내는 것: 올라왔나. 전경 창 #>
    param($Ws, $Show, [IntPtr]$ShowHandle, [int]$AppPid)
    for ($try = 0; $try -lt $FRONT_TRIES; $try++) {
        if (Test-ShowFront -ShowHandle $ShowHandle -AppPid $AppPid) { return $true }
        $Ws.SendKeys('%')                   # Alt 한 번 = 전경 잠금 해제
        Start-Sleep -Milliseconds $ALT_SETTLE_MS
        $Ws.AppActivate($AppPid) | Out-Null
        Start-Sleep -Milliseconds $ACTIVATE_SETTLE_MS
        $Ws.AppActivate($AppPid) | Out-Null
        try { $Show.Activate() } catch { }  # 프로세스 Id 로는 그 프로세스의 다른 덱 창이 올라올 수 있다 — 쇼 창을 짚어 올린다
        $watch = [Diagnostics.Stopwatch]::StartNew()
        while ($watch.ElapsedMilliseconds -lt $ACTIVATE_SETTLE_MS -and -not (Test-ShowFront -ShowHandle $ShowHandle -AppPid $AppPid)) {
            Start-Sleep -Milliseconds $FRONT_POLL_MS
        }
    }
    return (Test-ShowFront -ShowHandle $ShowHandle -AppPid $AppPid)
}

function Get-ScreenClip {
    <# 화면 버퍼에서 네모만큼 집은 그림 — DRM 필터가 디스크에 쓰는 산출물을 가로채서 디스크를 안 거친다. 화면. 내는 것: Bitmap(부르는 쪽이 놓는다) #>
    param($Rect)
    $bmp = New-Object System.Drawing.Bitmap $Rect.Width, $Rect.Height
    $g = [System.Drawing.Graphics]::FromImage($bmp)
    try { $g.CopyFromScreen($Rect.Location, [System.Drawing.Point]::Empty, $Rect.Size) } finally { $g.Dispose() }
    return $bmp
}

function Test-SlideDrawn {
    <# 멎은 그림이 다 그린 장인가 — 한 색이 아니고(그려지기 전의 빈 쇼 창), 앞 장의 그림(-Before · 없으면 $null)과 다르다(넘기기가 아직 안
       그려졌다). 셈 #>
    param($Bmp, $Before)
    if ([DrmScan.Img]::Flat($Bmp, $BLANK_SPREAD)) { return $false }
    return ($null -eq $Before -or [DrmScan.Img]::Diff($Before, $Bmp) -ge $SHOT_STILL_DIFF)
}

function Wait-SlideDrawn {
    <# 넘긴 장이 다 그려질 때까지 지면을 틈($DRAWN_POLL_MS)마다 집어 다 그린 그림을 낸다 — 그림이 $DRAWN_STILL_MS 동안 그대로이고(바뀌면 그
       그림부터 다시 잰다) 다 그린 장(Test-SlideDrawn)이면 그것이다. 한도(-Wait ms)에 닿으면 마지막 그림을 낸다(같은 장이 둘 이어지거나 한
       색인 장은 한도까지 기다린다). 화면. 내는 것: Bitmap #>
    param($Rect, [int]$Wait, $Before)
    $watch = [Diagnostics.Stopwatch]::StartNew()
    $anchor = Get-ScreenClip -Rect $Rect
    $since = 0
    while ($true) {
        Start-Sleep -Milliseconds $DRAWN_POLL_MS
        $bmp = Get-ScreenClip -Rect $Rect
        $now = $watch.ElapsedMilliseconds
        if ([DrmScan.Img]::Diff($anchor, $bmp) -ge $SHOT_STILL_DIFF) {
            $anchor.Dispose(); $anchor = $bmp; $since = $now
            if ($now -ge $Wait) { return $anchor }
            continue
        }
        if (($now - $since -ge $DRAWN_STILL_MS -and (Test-SlideDrawn -Bmp $bmp -Before $Before)) -or $now -ge $Wait) { $anchor.Dispose(); return $bmp }
        $bmp.Dispose()
    }
}

function Get-SlideShot {
    <# 넘긴 장의 다 그린 그림 — 쇼 창을 앞으로 올리고(Wait-ShowFront) 그림이 멎기를 기다린 뒤(Wait-SlideDrawn) 쇼 창이 아직 앞인가를 본다.
       기다린 사이 다른 창이 올라왔으면 다시 올려 다시 받고, $FRONT_TRIES 번에 못 받으면 던진다. 내는 것: Bitmap #>
    param($Ws, $Show, [IntPtr]$ShowHandle, [int]$AppPid, $Rect, [int]$Wait, $Before)
    for ($try = 0; $try -lt $FRONT_TRIES; $try++) {
        if (-not (Wait-ShowFront -Ws $Ws -Show $Show -ShowHandle $ShowHandle -AppPid $AppPid)) { break }
        $bmp = Wait-SlideDrawn -Rect $Rect -Wait $Wait -Before $Before
        if (Test-ShowFront -ShowHandle $ShowHandle -AppPid $AppPid) { return $bmp }
        $bmp.Dispose()
    }
    throw $SHOW_NOT_FRONT
}

function New-ShellKeys {
    <# 전경 창을 올리고 키를 보내는 WScript.Shell 개체를 짓는다. 셸 #>
    return (New-Object -ComObject WScript.Shell)
}

function Get-SlidePngPath([string]$OutRoot, [int]$N, [string]$Tag) {
    <# 찍은 장을 쓸 PNG 경로 — 줄인 뒤 같은 이름의 WebP 가 남는다. 셈 #>
    return (Join-Path $OutRoot ((Get-SlideStem $N $Tag) + '.png'))
}

function Close-SlideShow {
    <# 장 찍기의 끝 정리를 엮는다 — 쇼를 닫고 · 이 판이 연 덱을 닫고 · 판의 끝 정리(씨앗 Close-OfficeRun — 앱 끝내기 · 그 덱의 복구
       항목 · 잠금 파일. 찍는 사이 사람이 연 덱이 남았으면 앱을 살려 둔다) #>
    param($Show, $Session, $Ppt, [hashtable]$SpawnedPids, [IntPtr]$Job, [string]$LiteralPath)
    if ($null -ne $Show) { try { $Show.View.Exit() } catch { } }
    Close-OwnedDocument $Session
    Close-OfficeRun -AppByName @{ PPT = $Ppt } -SpawnedPids $SpawnedPids -Job $Job -Paths @($LiteralPath)
}

function Invoke-SlideShots {
    <# 쇼를 띄워 찍을 장마다 쇼 창을 앞으로 올리고 지면을 집는 걸음을 엮는다 — 띄우고 열기 → 장 번호를 덱의 장 수에 대기(밖이면 쇼 없이
       「그런 장이 없다」로 던진다) → 쇼 띄우기 → 쇼 창 기다리기 → 포인터 숨기기 → 지면 자리 셈과 그 말 → 장마다(넘기기 → 다 그린 그림 받기 → 쓰기) → 끝 정리.
       띄우고 여는 것을 장들을 찍은 것을 모두 멈춤 지킴(Invoke-WithStallGuard — -AppPid 는 이 판이 띄운 그 앱)이 감싼다: 앱은 못 여는 파일에서
       오류 없이 몇 분을 서 있다. 화면을 가져간다. 내는 것: @{ N = 장 번호; Png } 들 #>
    param([string]$Full, [int[]]$Shoot, [string]$OutRoot, [string]$KeepDir, [int]$MaxEdge, [int]$Wait, [hashtable]$SpawnedPids, [IntPtr]$Job)
    $ws = $null
    $ppt = $null
    $session = $null
    $show = $null
    $made = @()
    $last = $null                          # 앞 장의 그림 — 다음 장이 그려졌나를 그것과 견준다
    try {
        Initialize-ScanTypes               # 그림 견줌(DrmScan.Img)의 형 — Acrobat 쪽 받기와 한 정의다
        $ws = New-ShellKeys
        $ppt = New-OfficeApp -AppName 'PPT' -SpawnedPids ([ref]$SpawnedPids) -Job $Job
        $guardPid = Get-SpawnedPid -SpawnedPids $SpawnedPids -AppName 'PPT'   # 지킬 앱 — 본문의 $appPid(창을 앞으로 올릴 앱)와 다르다
        # 지킴이가 본문을 제 자리에서 돌려 본문의 대입은 여기로 안 돌아온다 — 끊겨도 끝 정리가 읽게 본문은 이 표의 칸만 고친다
        $Run = @{ Session = $null; Show = $null; Last = $null; Made = @() }
        $body = {
            # 창과 함께 연다 — 사람이 연 덱이면 그 발표로 쇼만 띄우고 안 닫는다
            $Run.Session = Open-ReadOnlyDeck -App $ppt -LiteralPath $Full -WithWindow $true
            $pres = $Run.Session.Document
            # 쇼를 띄우기 전에 장 번호를 덱에 댄다 — 범위 밖 번호는 쇼의 넘기기에서 날 COM 오류로 지고 앞서 찍은 장까지 버려진다
            Assert-PickInRange -Picked $Shoot -Count ([int]$pres.Slides.Count) -Unit '장'
            Start-SlideShow -Pres $pres -Owned $Run.Session.Owned
            $tag = Get-SlideTag -KeepDir $KeepDir -MaxEdge $MaxEdge -Shown $Run.Session.Owned
            $Run.Show = Wait-SlideShowWindow -Pres $pres -Ppt $ppt
            Hide-ShowPointer -Show $Run.Show
            $screen = Get-PrimaryScreen
            $clip = Get-SlideClip -Pres $pres -Screen $screen
            Write-ClipNote -Clip $clip -Screen $screen
            $showHandle = Get-ShowHandle -Show $Run.Show
            $appPid = Get-OfficeAppPid -App $ppt -AppName 'PPT'   # 앞으로 올릴 프로세스 — 앱의 창 손잡이에게 묻는다
            foreach ($n in $Shoot) {
                if ($null -eq $Run.Last -and (Get-ShowSlideIndex -Show $Run.Show) -ne $n) {
                    # 넘기기 전에 선 장의 그림 — 첫 장도 「앞 장과 다르다」로 넘기기가 그려졌나를 본다(안 그러면 덜 넘어간 앞 장이 그대로 찍힌다)
                    $Run.Last = Get-SlideShot -Ws $ws -Show $Run.Show -ShowHandle $showHandle -AppPid $appPid -Rect $clip.Rect -Wait $Wait -Before $null
                }
                Select-ShowSlide -Show $Run.Show -N $n
                $shot = Get-SlideShot -Ws $ws -Show $Run.Show -ShowHandle $showHandle -AppPid $appPid -Rect $clip.Rect -Wait $Wait -Before $Run.Last
                $png = Get-SlidePngPath -OutRoot $OutRoot -N $n -Tag $tag
                $shot.Save($png, [System.Drawing.Imaging.ImageFormat]::Png)
                if ($Run.Last) { $Run.Last.Dispose() }
                $Run.Last = $shot
                $Run.Made += [pscustomobject]@{ N = $n; Png = $png }
            }
        }
        Invoke-WithStallGuard -AppPid $guardPid -Job $Job -Body $body | Out-Null
    } finally {
        if ($Run) { $session = $Run.Session; $show = $Run.Show; $last = $Run.Last; $made = @($Run.Made) }
        if ($last) { $last.Dispose() }
        # 끄고 끝내는 판정은 씨앗이 든다 — 붙은 파워포인트가 사람의 것이었나는 New-OfficeApp 이 띄움 기록(-SpawnedPids)에 적는다
        Close-SlideShow -Show $show -Session $session -Ppt $ppt -SpawnedPids $SpawnedPids -Job $Job -LiteralPath $Full
    }
    return $made
}

# ── 입구 — 문서함 문 → 번호 → 남긴 장 → 장 찍기 → 맺기 ──────────────────────────────
# 문서함 문 · 번호 풀기는 앱을 띄우기 전이다
$full = (Resolve-Path -LiteralPath $Path).Path
Assert-EcmGateOpen -LiteralPath $full -Gated $EcmGated
$slideList = @(ConvertTo-NumberList -Value $Slides -Name 'Slides')    # 번호가 아닌 낱말이면 그 낱말을 대며 던진다
Assert-SlidesGiven -Slides $slideList

if ($NoKeep) {
    Remove-KeptShots -LiteralPath $full -Match (Get-KeptSlidesMatch -Slides $slideList) -Failed $KEPT_DROP_FAILED
    $keepDir = $null
} else {
    $keepDir = Open-DocKeepDir -LiteralPath $full -Failed $KEEP_DIR_FAILED
}
$result = Find-KeptSlides -KeepDir $keepDir -Slides $slideList -Tag (Get-SlideTag -KeepDir $keepDir -MaxEdge $MaxEdge)   # 장 번호 → 낼 그림
$keptCount = $result.Count
$toShoot = @(Select-SlidesToShoot -Slides $slideList -Result $result)
if ($toShoot.Count -eq 0) {
    Write-Shots -Slides $slideList -Result $result -KeptCount $keptCount -KeepDir $keepDir -OutDir $OutDir
    return
}

# 앞서 죽은 PowerPoint 가 남긴 복구 항목 중 이 덱의 것만 지운다 — 남아 있으면 복구 창이 먼저 떠 슬라이드쇼가 서지 않는다
Clear-OwnedRecovery -Paths @($full)
$outRoot = Open-ShotOutDir -KeepDir $keepDir -OutDir $OutDir -Sub $SHOT_TEMP_SLIDES -Stem ([IO.Path]::GetFileNameWithoutExtension($full))

# 띄움 기록 — 이 판이 띄운 PID → @{ App; Start } · 앱 이름 → 붙었나 · 되돌릴 값. 파워포인트는 하나만 떠, 붙은 자리가 사람이 쓰던 앱이면
# New-OfficeApp 이 여기 적어 끝에서 그 앱을 안 끈다
$spawnedPids = @{}
$officeJob = New-OfficeJob
$made = @(Invoke-SlideShots -Full $full -Shoot $toShoot -OutRoot $outRoot -KeepDir $keepDir -MaxEdge $MaxEdge -Wait $Wait -SpawnedPids $spawnedPids -Job $officeJob)

# 찍은 장을 한 번에 줄인다 — 못 줄인 장은 PNG 로 나가고 남긴 것으로 안 친다(위 「남긴 장 그림」)
$converted = Convert-ShotsToWebp -Png @($made | ForEach-Object { $_.Png }) -MaxEdge $MaxEdge
Set-ShotResults -Result $result -Made $made -Converted $converted
Write-Shots -Slides $slideList -Result $result -KeptCount $keptCount -KeepDir $keepDir -OutDir $OutDir
