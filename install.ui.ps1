# 설치 창 — 값을 받고 옵션을 고르게 한 뒤 몸통(`install.ps1`)을 돌리고, 몸통이 찍는 줄로 진행을 보여 준다.
#
#   부르는 꼴  `install.cmd` · `Setup.exe` 가 `powershell -File install.ui.ps1 [-NoDevTools | -DevTools] [-PersonalFor <도구,…>]
#              [-WithPersonalConfig] [-NoUpgrade]` 로 띄운다. 나머지 스위치는 사람이 칠 것이 아니다(바로 아래).
#   내는 것    몸통을 `-Yes -EnvFile <임시 값 파일>` 로 돌려 판정을 창에 띄우고, 기록을
#              `%LOCALAPPDATA%\Claude Code Setup\logs\install-<시각>.log` 로 남긴다. 화면이 못 서면(WPF 를 못 싣는 PC ·
#              STA 가 아닌 셸 · 창을 짓다 진 판) 콘솔에서 몸통을 돌린다.
#   종료 값    선언에 없는 낱말은 2 · 몸통이 옆에 없으면 1 · 콘솔 갈래는 몸통의 값 · 그 밖은 0(판정은 창이 말한다).
#
# 여기에는 설치 로직이 없다 — 무엇을 어떻게 깔지는 `install.ps1` 한 자리가 든다. 로직을 여기 옮기면 화면 갈래와 콘솔
#   갈래가 서로 다른 코드를 타고 한쪽만 고쳐진다.
# ⚠ **진행 막대의 신호는 몸통이 이미 찍는 `[n/N]` 줄이다** — 통로를 따로 내면 걸음이 늘 때 한쪽만 고쳐져 막대가 조용히
#   안 찬다. 분모도 그 줄에서 받으므로(N 은 몸통의 `$Steps` 표 길이) 걸음이 늘어도 여기는 고칠 것이 없다. 읽는 줄 꼴은
#   `Step-Line` 이 든다.
# 화면은 WPF 다(PAISetup #53 · claude-config 결정 0167) — .NET Framework 에 든 어셈블리 셋만 실어 남의 DLL 이 없고, 창이 화면 배율을
#   알아(시스템 DPI 인식) 125 · 150 % 에서 윈도가 늘려 흐리게 하지 않는다. 꼴은 곁의 `install/ui/window.xaml`, 옷은 `install/ui/theme.xaml`
#   이 들고(옷은 자동 업데이트 진행 창과 함께 쓴다), 여기는 칸을 채우고 움직인다.
# ⚠ **창이 못 서도 설치는 돈다** — 창을 짓다 무엇이 져도 새 콘솔에서 같은 깃발로 잇고(`Open-PlainRun`), 뜬 뒤에 그리는 손이 져도 도는
#   설치와 그 기록은 그대로 간다(`Watch-WindowFaults`).

# 사람이 칠 것이 아닌 스위치 둘:
#   `-NoConsole` — 「이 프로세스에는 보여 줄 콘솔이 없다」는 상태. 이 파일이 제 자신을 숨김으로 다시 띄울 때와 `Setup.exe` 가
#     띄울 때(그쪽은 처음부터 콘솔을 안 붙인다) 넘긴다. 아래 「검은 창을 없애는 자리」가 읽는다.
#     ⚠ **사건이 아니라 상태로 묻는다.** 「다시 띄워졌나」로 물으면 exe 갈래가 그 물음에 안 걸려 콘솔이 없는데도 한 번 더
#       띄운다 — 창은 하나만 뜨니 안 보이고 0.5 초만 조용히 샌다.
#   `-Unattended` — 로그온 자동 실행이 새 판의 `Setup.exe` 를 푸는 자로만 쓸 때 넘긴다. 아래 「무인 갈래」가 든다.
param([switch]$NoDevTools, [switch]$WithPersonalConfig, [string]$PersonalFor, [switch]$NoUpgrade, [switch]$NoConsole, [switch]$Unattended,
      [switch]$DevTools)

$ErrorActionPreference = 'Stop'
# 첫 일이다 — PowerShell 7 터미널에서 띄운 판도 5.1 의 모듈로 돌게 한다(까닭은 그 파일). 곁 파일이 없는 판(압축 안에서 연 판)은 아래에서 까닭을 말한다
if ([IO.File]::Exists("$PSScriptRoot/install/lib/own-shell.ps1")) {
  . "$PSScriptRoot/install/lib/own-shell.ps1"
  Use-OwnShell $PSCommandPath $PSBoundParameters $args; if ($PSEdition -eq 'Core') { exit $LASTEXITCODE }
}
# ⚠ **콘솔 인코딩은 던지게 두지 않는다.** 출력이 파일로 돌려진 채 뜨면 그 줄이 걸릴 수 있고, 위 `Stop` 이 그 자리에서
#   끝내 **한 줄도 안 찍힌 채 죽는다.** 인코딩은 편의지 조건이 아니다.
$OutputEncoding = [System.Text.Encoding]::UTF8
try { [Console]::OutputEncoding = [System.Text.Encoding]::UTF8 } catch { }

# ── 선언에 없는 낱말 거름 — **창을 띄우기 전에 멈춘다** ─────────────────────────────────────
# 이 파일도 고급 스크립트가 아니라 선언에 없는 낱말이 `$args` 로 떨어져 말없이 지나간다 — `install.cmd` · `Setup.exe` 가 사람이
#   친 낱말을 그대로 넘기므로 오타 깃발이 여기 닿는다. ⚠ **인코딩 강제 뒤, 점 부름 앞에 선다** — 점으로 실은 조각 안에서는 `$args` 가
#   그 조각의 인자라 거름이 죽고, 인코딩 앞에 두면 파일로 돌려진 출력에서 이 줄이 시스템 코드페이지(cp949)로 나간다.
#   이름 없이 남은 낱말은 `param` 칸에 자리로 묶여 여기 닿지 않는다.
# ⚠ **`-NoConsole` 판은 빨간 줄이 찍힐 곳이 없다** — `Setup.exe` 는 콘솔 없이 띄우고 기다리지 않으므로(claude-config `Setup.c` 끝)
#   말할 수 있는 것은 이 창 하나다. 콘솔에서 친 낱말은 제 자신을 `-NoConsole` 로 되띄우기 전에 여기서 걸리니 창은 exe 갈래에만 선다.
#   `-Unattended` 는 사람이 없는 로그온 자리라 창을 안 띄운다. 창을 못 실어도 멈추는 것은 그대로다.
if ($args.Count) {
  $said = "모르는 낱말 — $($args -join ' · ') — 이 설치기에 없는 낱말이라 아무것도 돌리지 않고 멈춥니다"
  if ($NoConsole -and -not $Unattended) {
    # 깃발 목록은 `param` 칸에서 뽑는다 — 사람이 칠 것이 아닌 둘은 뺀다
    $flags = @($MyInvocation.MyCommand.Parameters.Keys | Where-Object { $_ -notin 'NoConsole', 'Unattended' } | ForEach-Object { "-$_" })
    try {
      Add-Type -AssemblyName PresentationFramework -ErrorAction Stop
      [void][Windows.MessageBox]::Show("$said." + [Environment]::NewLine + [Environment]::NewLine +
        "쓸 수 있는 깃발: $($flags -join ' · ')", '설치', 'OK', 'Error')
    } catch { }
  }
  Write-Host "! $said (쓸 수 있는 깃발은 이 파일 머리와 param 칸)" -ForegroundColor Red
  exit 2
}

$Here   = Split-Path -Parent $MyInvocation.MyCommand.Path
$Engine = Join-Path $Here 'install.ps1'
$AskAi  = Join-Path $Here 'install\ask-ai\ask-ai.ps1'   # 끝까지 되지 않은 설치를 이 PC 의 AI 에게 맡기는 손
# 로컬 페이지를 기본 브라우저로 여는 손(`Open-InBrowser`)은 곁의 조각이 든다 — 설치 몸통과 같이 쓴다
$OpenPageLib = Join-Path $Here 'open-page.ps1'
if (Test-Path -LiteralPath $OpenPageLib) { . $OpenPageLib }

# ── 콘솔에 남은 글을 사람이 읽을 틈 ────────────────────────────────────────────
# `Hold-Console [말]` — 말을 띄우고 Enter 를 기다린다. 못 읽는 콘솔이면 그냥 지난다. 내는 것 없음.
# ⚠ **`install.cmd` 에는 `pause` 가 없다** — 설치 창의 [닫기] 가 뒤의 콘솔까지 닫아야 해서다. 그래서 읽을 것이 남는 콘솔
#   갈래는 끝나기 전에 이것을 부른다 — 안 부르면 한 줄 찍고 창째로 사라져, 사람은 아무 일도 안 일어난 줄 안다.
# 화면이 선 갈래에서는 안 부른다 — 결과는 창 안에 있고 창을 닫는 것이 곧 끝내는 동작이라, 멈추면 안 닫히는 콘솔이 남는다.
function Hold-Console([string]$Said = '완료되었습니다 — Enter 를 누르면 닫힙니다') {
  try { Read-Host $Said | Out-Null } catch { }
}

if (-not (Test-Path -LiteralPath $Engine)) {
  Write-Host "install.ps1 을 같은 폴더에서 찾을 수 없습니다: $Here" -ForegroundColor Red
  Write-Host '압축을 모두 푼 폴더에서 실행했는지 확인하세요 — 압축 파일 안에서 바로 실행하면 같은 폴더의 파일을 찾지 못합니다.'
  Hold-Console
  exit 1
}

# ── 무인 갈래 — **창을 안 띄우고 바로 나간다** ─────────────────────────────────
# ⚠ **이것은 「무인으로 설치한다」가 아니다.** 로그온 자동 실행이 새 판을 받았을 때 `Setup.exe` 를 **푸는 자로만** 쓰는
#   자리다 — exe 는 짐을 `<판>\` 에 푼 뒤 이 파일을 띄우고 **기다리지 않고 나간다**(claude-config `Setup.c` 맨 끝 곁말). 여기서
#   설치를 시작하면 부르는 쪽은 끝난 줄 알고 「완료」를 찍는다 — **거짓 초록이다.** 푸는 일은 이 줄에 닿기 전에 끝났으니 조용히
#   비키고, 새 판으로 설치하는 것은 부르는 쪽(`autorun.ps1`)이 제 로그 안에서 든다.
if ($Unattended) { exit 0 }

# ── 창이 받은 깃발 — **넘기는 줄은 이 배열 하나다** ─────────────────────────────
# 사람이 이 창에 준 깃발(파일 머리 「부르는 꼴」) 가운데 켠 것만 든다. 받는 자리가 셋이다 — 콘솔 갈래의 몸통 · 제 자신 되띄우기 ·
#   새 판 묻기가 띄우는 새 `Setup.exe`(그 exe 는 제 인자를 그대로 새 창에 붙인다). 셋이 같은 줄을 받아야 어느 길로 넘어가도 깃발이
#   안 샌다.
# ⚠ **켠 스위치 · 빈 값이 아닌 것만 넣는다** — Windows PowerShell 5.1 의 `-File` 은 `-NoDevTools:False` 를 스위치로 못 바꾸고
#   (인자 변환 오류), 빈 `-PersonalFor` 는 값이 떨어져 「인자가 없다」로 진다 — 둘 다 받는 쪽이 아예 안 뜬다.
# 사람이 칠 것이 아닌 둘(`-NoConsole` · `-Unattended`)은 안 든다 — 이 프로세스의 상태라 받는 자리마다 따로 정한다.
$PassArgs = @(
  if ($NoDevTools)         { '-NoDevTools' }
  if ($DevTools)           { '-DevTools' }
  if ($WithPersonalConfig) { '-WithPersonalConfig' }
  if ($PersonalFor)        { '-PersonalFor'; $PersonalFor }
  if ($NoUpgrade)          { '-NoUpgrade' }
)

# ── 화면이 설 수 있나 ───────────────────────────────────────────────────────────
# 못 서면 말하고 같은 콘솔에서 몸통을 돌린다 — 화면이 안 서는 것과 설치가 안 되는 것은 다른 명제인데, 말없이 내려가면
#   사람은 「화면이 뜨는 줄 알았는데 왜」에서 멈춘다.
# 남기는 이름 — `$uiOk` · `$uiWhy`
function Test-WpfReady {
$uiOk = $true
try {
  # ⚠ **STA 가 아니면 화면을 안 세운다** — WPF 창은 STA 실에서만 선다. 이 파일을 띄우는 둘(`install.cmd` · `Setup.exe`)은 다
  #   `powershell -File` 이라 Windows PowerShell 5.1 의 기본값 STA 로 서지만, `-MTA` 로 불린 판에서 창을 지으면 그 자리에서
  #   던지고 사람은 아무것도 못 본다 — 그 판은 아래 콘솔 갈래로 간다.
  if ([Threading.Thread]::CurrentThread.GetApartmentState() -ne 'STA') { throw 'STA 가 아닌 셸이다' }
  # 창을 짓다 진 판이 다시 띄운 콘솔이다(`Open-PlainRun`) — 창을 또 짓지 않는다. 표지는 바로 지워 몸통과 그 자식에게 안 물려준다.
  if ($env:PAISETUP_UI_PLAIN) { $env:PAISETUP_UI_PLAIN = $null; throw '콘솔에서 이어 달라는 판이다' }
  Add-Type -AssemblyName PresentationFramework, PresentationCore, WindowsBase -ErrorAction Stop
  # ⚠ **소프트웨어 그리기로 고정한다 — 창을 하나라도 짓기 전에.** 하드웨어 그리기 창은 화면 복사(사람이 찍어 보내는 화면 ·
  #   PrintWindow)에 내용이 빈 흰 판으로 찍혔다(PAISetup #52 실측). 정적인 서식이라 잃는 것이 없다.
  [Windows.Media.RenderOptions]::ProcessRenderMode = [Windows.Interop.RenderMode]::SoftwareOnly
} catch { $uiOk = $false; $uiWhy = $_.Exception.Message }
}
. Test-WpfReady

# ── 인자를 한 줄로 싸는 자 — **규칙은 이 파일에 하나다** ────────────────────────
# `Quote-Argv <인자 배열>` → 낱낱을 큰따옴표로 싼 한 줄. 이 파일이 `powershell.exe` 를 띄우는 자리(제 자신을 되띄우기 · 콘솔로 잇기 ·
# 몸통 띄우기)가 다 이 함수를 지난다 — 같은 꼴로 띄우므로 규칙이 둘일 수 없다(PAISetup #3).
#
# 스위치까지 다 싼다 — 따옴표는 파워셸의 인자 맞추기 **전에** 벗겨지므로 `"-NoProfile"` 도 스위치로 서고, 곧바로 띄운 판과
#   `cmd` 를 한 겹 지난 판이 같다.
# ⚠ **골라 싸면 모자란다.** 몸통 줄은 `cmd` 에 넘어가므로 `&` · `^` · 괄호가 든 경로는 안 싸면 cmd 가 거기서 명령을
#   자른다 — **빈칸이 없어도 그렇다.** 다 싸면 자리마다 다른 문자 집합을 맞출 까닭이 없어진다.
function Quote-Argv([string[]]$Argv) {
  ($Argv | ForEach-Object { '"' + $_ + '"' }) -join ' '
}

# ── 기록이 쌓이는 자리 — **이 파일에 한 번만 적는다** ───────────────────────────
# 쓰는 자(`Save-RunLog`)와 거기로 가는 문(왼쪽 띠의 「설치기록」 링크)이 같은 자리를 가리켜야 한다 — 자리를 둘에
# 적으면 옮기는 날 한쪽만 고쳐지고, 링크는 기록이 있는데도 「아직 기록이 없습니다」로 답한다.
# 판 폴더 밖이다 — 까닭은 `Save-RunLog` 머리말이 든다.
$LogDir = Join-Path $env:LOCALAPPDATA 'Claude Code Setup\logs'
$WindowLog = Join-Path $LogDir 'window.log'

# `Save-WindowFault <무엇이 졌나>` — 창이 진 까닭을 `$LogDir\window.log` 에 한 줄 더한다. 진 창은 화면에 말을 못 남기므로, 창이 성한 판과 콘솔로 넘어간
#   판을 뒤에 가를 물건이 이 파일이다(없으면 진 적이 없다). 못 써도 그냥 간다. 내는 것 없음.
function Save-WindowFault([string]$Why) {
  try {
    New-Item -ItemType Directory -Path $LogDir -Force -ErrorAction Stop | Out-Null
    Add-Content -LiteralPath $WindowLog -Value "$(Get-Date -Format 'yyyy-MM-dd HH:mm:ss') $Why" -Encoding UTF8 -ErrorAction Stop
  } catch { }
}

# ── 창을 못 짓는 판 — **콘솔에서 잇는다** ──────────────────────────────────────
# `Open-PlainRun` — 이 파일을 새 콘솔 창에서 같은 깃발로 다시 띄운다(표지 `PAISETUP_UI_PLAIN` 이 아래 콘솔 갈래로 보낸다). 내는 것 — 띄웠나.
# ⚠ **새 콘솔이어야 한다.** `Setup.exe` 와 아래 되띄우기는 이 프로세스를 콘솔 창 없이 띄운다 — 여기서 그대로 몸통을 돌리면 묻는 줄도 찍는
#   줄도 안 보이는 곳에 선다. `Start-Process` 는 셸로 띄워 새 콘솔 창을 받는다.
$SelfPath = $MyInvocation.MyCommand.Path
function Open-PlainRun {
  try {
    $env:PAISETUP_UI_PLAIN = '1'
    Start-Process -FilePath (Get-Process -Id $PID).Path -ArgumentList (Quote-Argv (@('-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', $SelfPath) + $PassArgs)) | Out-Null
    return $true
  } catch { return $false } finally { $env:PAISETUP_UI_PLAIN = $null }
}
# 아래에서 던진 것을 다 받는 마지막 울타리다. 창을 짓다 졌으면 콘솔로 잇는다. 몸통이 이미 도는 중이면(창이 도중에 진 판) 두 번 돌리지 않고
#   끝나기를 기다려 기록을 옮기고 키가 든 임시 파일을 지운다.
trap {
  Save-WindowFault "창이 서지 못함 — $($_.Exception.Message) ($($_.InvocationInfo.ScriptLineNumber)번째 줄)"
  if ($script:proc) { try { $script:proc.WaitForExit(); Close-RunFiles } catch { } }
  elseif (-not (Open-PlainRun)) { Write-Host "! 설치 창을 열지 못함 — $($_.Exception.Message)" -ForegroundColor Red }
  exit 1
}

if (-not $uiOk) {
  Save-WindowFault "콘솔에서 진행 — $uiWhy"
  if ($NoConsole -and (Open-PlainRun)) { exit 0 }
  Write-Host '설치 창을 열 수 없어 콘솔에서 진행합니다.' -ForegroundColor Yellow
  # ⚠ **몸통을 제 프로세스로 띄운다 — 이 프로세스 안에서 부르지 않는다.** 빗장을 쥔 설치를 찾는 두 자(몸통의 `Find-EngineHolders` ·
  #   로그온 자동 실행의 가드)는 명령줄에 `install.ps1` 이 든 파워셸만 본다. 안에서 부르면 명령줄이 이 파일 이름이라 둘 다 못 보고,
  #   빗장에 막힌 다음 판이 쥔 쪽을 못 댄다. 같은 콘솔을 물려받으므로 묻는 줄 · 찍는 줄은 그대로다. 넘기는 깃발은 위 `$PassArgs` 다.
  $engineArgs = @('-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', $Engine) + $PassArgs
  & (Get-Process -Id $PID).Path @engineArgs
  # ⚠ **판정을 먼저 집는다.** `Hold-Console` 뒤에 읽으면 그 사이에 도는 것이 `$LASTEXITCODE`
  #   를 갈아치울 수 있고, 그러면 **몸통이 진 판이 0 으로 보고된다.**
  $rc = $LASTEXITCODE
  # 끝까지 못 갔으면 같은 콘솔에서 이 PC 의 AI 에게 맡길지 묻는다
  if ($rc -ne 0 -and (Test-Path -LiteralPath $AskAi)) { & (Get-Process -Id $PID).Path -NoProfile -ExecutionPolicy Bypass -File $AskAi }
  Hold-Console
  exit $rc
}

# ── 검은 창을 없애는 자리 — **제 자신을 숨김으로 다시 띄우고 빠진다** ───────────
# `install.cmd` 가 연 콘솔을 설치 화면 뒤에 남기지 않는다 — 콘솔 없이(`CreateNoWindow`) 제 자신을 `-NoConsole` 로 다시 띄우고
# 이 프로세스는 0 으로 나간다. 못 띄우면 그냥 이 창에서 간다 — 검은 창 하나 때문에 설치를 막지 않는다.
#
# ⚠ **위 `$uiOk` 갈래보다 뒤에 선다.** 화면을 못 세우는 PC 는 이 줄에 닿기 전에 콘솔로 빠지므로 안 보이는 창에 대고
#   말하는 일이 없다 — 앞에 두면 그 갈래가 숨은 창에 찍고 죽어, 사람은 아무 일도 안 일어난 줄 안다.
# ⚠ **숨김은 만들 때 준다 — 뜬 뒤에 숨기지 않는다.** Windows Terminal 이 콘솔을 들면 `GetConsoleWindow()` 는 진짜 창이
#   아니라 `PseudoConsoleWindow` 를 돌려주고, 거기 건 `ShowWindow(SW_HIDE)` 는 **참을 돌려주고 아무것도 안 한다** — 거짓 초록이다.
# ⚠ **`CreateNoWindow` 여야 한다 — `-WindowStyle Hidden` 이 아니다.** `-WindowStyle Hidden` 은 「첫 창을 숨겨라」를 프로세스
#   시작값에 박아, 그 숨김이 콘솔에서 멈추지 않고 **설치 화면까지 번진다**(창은 서는데 안 보인다). `start /min` 의 최소화도
#   같은 축이다 — 창 상태를 물려주는 자를 쓰지 않는다. `CreateNoWindow` 는 「콘솔을 붙이지 마라」라 창 상태를 안 건드리고,
#   설치 화면은 제 크기로 가운데 뜬다.
# ⚠ **숨었나는 `Visible` 로 잰다 — `WindowState` 가 아니다.** 숨은 창도 `Normal` 이라 그 값으로 재면 초록으로 읽힌다.
if (-not $NoConsole) {
  $again = @('-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', $SelfPath, '-NoConsole') + $PassArgs
  try {
    $psi = New-Object Diagnostics.ProcessStartInfo
    $psi.FileName         = (Get-Process -Id $PID).Path     # 지금 나를 돌린 그 파워셸
    $psi.Arguments        = Quote-Argv $again
    $psi.WorkingDirectory = $Here
    $psi.UseShellExecute  = $false
    $psi.CreateNoWindow   = $true
    [void][Diagnostics.Process]::Start($psi)
    exit 0
  } catch { }
}

# ── 몸통에서 빌려 쓰는 손 — **몸통의 함수를 그대로 싣는다** ────────────────────────────
# 지시 줄(`Read-Directive`) · 값 줄(`Read-EnvFile`) · 이 폴더의 판(`Read-DistVersion` — 곁의 `VERSION` 한 줄)을 읽는 규칙은 몸통 하나가 든다 — 여기 옮겨 적으면 규칙을 고치는 날 창과 몸통이
#   같은 파일에서 다른 값을 읽는다. `-Describe` 로 받지 않는 까닭은 값 줄에 사람이 적어 둔 키(`ANTHROPIC_AUTH_TOKEN`)가 들 수 있어서다 —
#   키가 표준 출력을 지나게 두지 않는다. 프로세스를 나무째 끄는 손(`Stop-ProbeTree`)도 몸통의 것이다 — 남의 프로세스를 안 끄는 규칙이 거기 있다.
#   몸통 파일을 구문으로 읽어 그 함수들의 정의만 이 창에 세운다(자동 실행 몸통이 엔진에서 자리 재기를 떼어 쓰는 것과 같은 꼴). 몸통을
#   통째로 점으로 부르면 몸통이 돌아 버린다.
# 못 세우면 빈 손으로 선다 — 지시는 없고 값 파일은 빈 표다. 그 판은 아래 `-Describe` 도 못 받아 창이 설치를 안 받는다. 파일마다 따로
#   읽는다 — 하나를 못 읽어도 다른 파일의 손은 선다.
$EngineFns = @{ 'install.ps1' = 'Read-Directive', 'Read-EnvFile', 'Read-DistVersion'; 'install/lib/process.ps1' = 'Stop-ProbeTree' }
foreach ($from in $EngineFns.Keys) {
  try {
    $engineAst = [System.Management.Automation.Language.Parser]::ParseFile((Join-Path $Here $from), [ref]$null, [ref]$null)
    foreach ($fnName in $EngineFns[$from]) {
      $fnAst = $engineAst.Find({ param($x) $x -is [System.Management.Automation.Language.FunctionDefinitionAst] -and $x.Name -eq $fnName }.GetNewClosure(), $true)
      if ($fnAst) { . ([scriptblock]::Create($fnAst.Extent.Text)) }
    }
  } catch { }
}
if (-not (Get-Command Read-Directive -CommandType Function -ErrorAction SilentlyContinue)) { function Read-Directive { return $null } }
if (-not (Get-Command Read-EnvFile -CommandType Function -ErrorAction SilentlyContinue)) { function Read-EnvFile { return @{} } }
if (-not (Get-Command Read-DistVersion -CommandType Function -ErrorAction SilentlyContinue)) { function Read-DistVersion { return '' } }
# 이 폴더가 몇 판인가 — 창 제목에 띄우고 새 판과 견준다. 없으면 빈 값이다 — 보여 주는 값이지 설치의 조건이 아니다.
$DistVersion = Read-DistVersion $Here

# ── 옆에 온 값 파일 — 회사 공통값은 이미 채워져 온다 ────────────────────────────
# 뽑는 자(claude-config `scripts/build-dist.sh`)가 자리 파일에서 파생해 넣는다. 사람은 키만 넣으면 된다. 지난번에 고른 것은 값 파일이
#   아니라 몸통이 내준다(아래 「지난번에 고른 것」).
$EnvPath = Join-Path $Here 'install.env'
$Preset  = Read-EnvFile $EnvPath
$UpdateRepo = Read-Directive $EnvPath 'update-repo'   # 새 판 묻기와 「변경 내역」이 쓴다

# ── 고를 제품 · 지난번에 고른 것 · 몸통만 아는 사실 — **목록도 기본값도 기록도 자리도 몸통이 든다** ─────────────────────
# 여기 옮겨 적지 않고 몸통에 묻는다 — `-Describe` 가 내는 줄(꼴과 뜻은 몸통의 「`-Describe` 갈래」 머리말이 든다). 옮겨 적으면 제품이
#   늘 때 한쪽만 고쳐져 「골랐는데 안 깔린다」로만 보이고, 기록 자리 · 꼴을 창이 다시 지으면 창을 띄운 폴더에 따라 기록을 못 찾고,
#   자리 · 규칙 · 기본값을 창이 다시 지으면 같은 PC 가 창 회차와 로그온 회차에서 다른 자리 · 다른 칸으로 돈다(PAISetup #46).
# ⚠ **자식으로 띄워 묻는다.** 이 창 안에서 그 파일을 부르면 저쪽의 `exit` 가 **이 창까지** 끌고 나간다.
$Choices = @()
# 이 자리에서 안 내놓는 제품(키 → 참) — 몸통의 `product-here|키|no`(`Test-ProductHere`). 칸은 제자리에 두고 잠근다(결정 0167).
$NotHere = @{}
# 사내에서 회사 키를 쓰는 제품(키 → 참) — 몸통의 `product-gateway|키`(제품 표의 `Gateway`). 고른 제품에 이것이 하나도 없으면 사내
#   키 칸이 비어도 설치를 받는다(`Test-KeyNeeded`).
$GatewayProducts = @{}
# 이 자리에서 VS Code 확장으로 깔리는 제품(키 → 참) — 몸통의 `product-vscode|키`(확장 표 `$Extensions`). 사내(`$VsRequired`)에서 고른
#   제품에 이것이 하나라도 있으면 VS Code 칸을 켠 채 잠근다(`Test-VsCodeNeeded`).
$VsCodeProducts = @{}
# 저장소를 받는 자리 — 몸통이 내준다(바로 아래 곁말). 못 받으면 빈 값이고, 그때 아래 저장소 칸은 링크 대신 글자만 세운다.
$RepoRoot = ''
# 지난번에 고른 것 — 이름 → 값(몸통의 기록 꼴 그대로 · 「하나도 안 고름」은 `none`). 못 받으면 빈 표고 칸은 기본값으로 선다.
$Recorded = @{}
# 이 PC 에 맡겨 둔 회사 키가 있나(몸통의 회사 키 덩이 · 값은 안 온다). 있으면 사내 키 칸이 비어도 설치를 받는다 — 몸통이 그 덩이를
#   풀어 심는다. 못 받으면 없는 것으로 읽는다 — 키 칸을 비운 채 누르면 지금처럼 막는다.
$KeySaved = $false
# 이 PC 의 자리(`inside` · `outside`) — 몸통이 잰 것을 받는다. 못 받거나 몸통이 못 정했으면 자리가 빈 값이고 까닭이
#   `$SiteWhy` 에 서며, 창은 설치를 안 받는다(아래 「자리를 못 정한 판」). 창은 따로 안 잰다.
$Site = ''; $SiteWhy = '설치기에서 네트워크 환경 정보를 받지 못함 (install.ps1 -Describe)'
# 이 자리에서 VS Code 확장 제품을 고르면 VS Code 가 필수인가 · 깃발 없는 판의 자동 실행 · 데스크탑 앱 행이 어디서 깔리나(키 → yes · outside · no)
$VsRequired = $false; $AutoRunOn = $false; $AppHere = @{}
# 제작자 칸의 도구(도구 · 제품 · 글자) · 「올리기」 칸이 드는 VC++ 런타임 판 · 앱 이름
$PersonalTools = @(); $VcRuntimeMin = ''; $AppName = ''
# 사람이 보는 차례 — 왼쪽 띠의 칸(열쇠 · 이름 · 하는 말) · 걸음 이름 → 칸 · 묶음 → 지나는 칸들(몸통의 `$Stages` · `Get-RunStages`). 못 받으면 띠가
#   비고 걸음 이름만 보인다 — 설치는 그대로 돈다.
$StageRows = @(); $StepStage = @{}; $RunStages = @{}
# 홈 폴더가 이번 로그온에 새로 선 PC 인가(몸통의 `Test-FreshProfile` — 로그오프하면 비워지는 VDI 를 가리는 자다). 참이면 첫 쪽에도 저장소
#   칸이 선다. 처음 로그온한 새 PC 도 참이라, 단정하지 않는 말로 권한다.
$FreshHome = $false
# 몸통이 끝까지 답했나 — 종료 값과, 칸이 기대는 줄(`site|` · `vscode|` · `autorun|`)을 받았나. 아래 묻기 끝에서 가른다.
$DescribeRc = $null; $DescribeSeen = @{}
# -Describe 를 물어 몸통의 사실과 지난 기록을 받는다
# 남기는 이름 — `$AppName` · `$AutoRunOn` · `$Choices` · `$FreshHome` · `$KeySaved` · `$PersonalTools` · `$RepoRoot` · `$Site` · `$SiteWhy` · `$StageRows` · `$VcRuntimeMin` · `$VsRequired`
function Read-EngineFacts {
try {
  # 지금 나를 돌린 그 파워셸로 묻는다 — 되띄우기 · 몸통 띄우기와 같은 꼴이다. 이름(`powershell`)으로 부르면 PATH 가 깨진 PC 에서 이
  #   자리만 못 띄운다.
  $raw = & (Get-Process -Id $PID).Path -NoProfile -ExecutionPolicy Bypass -File $Engine -Describe
  $DescribeRc = $LASTEXITCODE
  foreach ($ln in @($raw)) {
    if ("$ln" -match '^\s*product\|([a-z0-9-]+)\|(.+?)\|(on|off)\s*$') {
      $Choices += ,@{ Key = $Matches[1]; Label = $Matches[2]; On = ($Matches[3] -eq 'on') }
    }
    # 이 자리는 받아 쓴다 — 화면이 `~/repos` 를 제 글자로 박으면 몸통이 자리를 옮기는 날 설치는 새 데로 받는데 화면은
    #   다른 데를 연다.
    elseif ("$ln" -cmatch '^\s*product-here\|([a-z0-9-]+)\|no\s*$') { $NotHere[$Matches[1]] = $true }
    elseif ("$ln" -cmatch '^\s*product-gateway\|([a-z0-9-]+)\s*$') { $GatewayProducts[$Matches[1]] = $true }
    elseif ("$ln" -cmatch '^\s*product-vscode\|([a-z0-9-]+)\s*$') { $VsCodeProducts[$Matches[1]] = $true }
    elseif ("$ln" -match '^\s*config-repo-root\|(.+?)\s*$') { $RepoRoot = $Matches[1] }
    elseif ("$ln" -match '^\s*record\|([a-z-]+)\|(.+?)\s*$') { $Recorded[$Matches[1]] = $Matches[2] }
    elseif ("$ln" -match '^\s*company-key\|(yes|no)\s*$') { $KeySaved = ($Matches[1] -eq 'yes') }
    # 몸통만 아는 사실 — 글자를 가려 맞춘다(`-cmatch`). 몸통이 내는 꼴 그대로가 아니면(대문자 · 빈 프로브) 안 받은 줄이다.
    elseif ("$ln" -cmatch '^\s*site\|(inside|outside)\|(.+?)\s*$') { $Site = $Matches[1]; $SiteWhy = ''; $DescribeSeen['site'] = $true }
    elseif ("$ln" -cmatch '^\s*site\|error\|(.+?)\s*$') { $Site = ''; $SiteWhy = $Matches[1]; $DescribeSeen['site'] = $true }
    elseif ("$ln" -cmatch '^\s*vscode\|(required|optional)\s*$') { $VsRequired = ($Matches[1] -ceq 'required'); $DescribeSeen['vscode'] = $true }
    elseif ("$ln" -cmatch '^\s*autorun\|(on|off)\s*$') { $AutoRunOn = ($Matches[1] -ceq 'on'); $DescribeSeen['autorun'] = $true }
    elseif ("$ln" -cmatch '^\s*app\|([a-z0-9-]+)\|(yes|outside|no)\s*$') { $AppHere[$Matches[1]] = $Matches[2] }
    elseif ("$ln" -cmatch '^\s*personal\|([a-z0-9-]+)\|([a-z0-9-]+)\|(.+?)\s*$') {
      $PersonalTools += ,@{ Key = $Matches[1]; Pick = $Matches[2]; Label = $Matches[3] }
    }
    elseif ("$ln" -cmatch '^\s*vcruntime-min\|(.+?)\s*$') { $VcRuntimeMin = $Matches[1] }
    elseif ("$ln" -cmatch '^\s*app-name\|(.+?)\s*$') { $AppName = $Matches[1] }
    elseif ("$ln" -cmatch '^\s*fresh-home\|yes\s*$') { $FreshHome = $true }
    elseif ("$ln" -cmatch '^\s*stage\|([a-z]+)\|([^|]+)\|(.+?)\s*$') { $StageRows += ,@{ Key = $Matches[1]; Label = $Matches[2]; Say = $Matches[3] } }
    elseif ("$ln" -cmatch '^\s*step\|([^|]+)\|([a-z]+)\s*$') { $StepStage[$Matches[1]] = $Matches[2] }
    elseif ("$ln" -cmatch '^\s*run\|([a-z]+)\|([a-z,]+)\s*$') { $RunStages[$Matches[1]] = @($Matches[2] -split ',') }
  }
  # ⚠ **몸통이 끝까지 답하지 않았으면 자리를 못 받은 판이다** — 0 으로 안 끝났거나 `site|` · `vscode|` · `autorun|` 가운데 하나라도
  #   없으면 `site|error` 와 같이 잠근다. 중간에 끊긴 답을 그대로 쓰면 못 받은 칸이 기본값(자동 실행 끔)으로 서, 그대로 누른 판이
  #   `-NoAutoRun` 을 넘겨 사람이 안 끈 자동 실행을 걷고 끈 기록까지 적는다.
  if ($DescribeRc -ne 0 -or -not ($DescribeSeen['site'] -and $DescribeSeen['vscode'] -and $DescribeSeen['autorun'])) {
    $missing = @('site', 'vscode', 'autorun' | Where-Object { -not $DescribeSeen[$_] })
    $Site = ''
    $SiteWhy = "설치기의 응답이 불완전함 (install.ps1 -Describe 종료 코드 $DescribeRc$(if ($missing.Count) { ' · 빠진 항목 ' + ($missing -join ', ') }))"
  }
} catch {
  # 못 띄웠거나 답을 읽다 던졌다 — 자리를 못 받은 판으로 잠그고 진 것을 한 줄로 말한다(아래 「자리를 못 정한 판」이 띄운다). 삼키면
  #   제품 목록 없이 기본값 칸이 서고, 그대로 누른 판이 `-Pick` 없이 몸통을 띄워 사람이 끈 제품을 되살린다.
  $Site = ''
  $SiteWhy = "설치기에서 정보를 받지 못함 (install.ps1 -Describe — $(("$($_.Exception.Message)" -split '\r?\n')[0]))"
}
}
. Read-EngineFacts
# 앱 이름이 안 왔으면(몸통에 못 물은 판) 그 판은 설치를 안 받는다 — 상자 제목에만 쓰는 이름이라 일반 낱말로 선다.
if (-not $AppName) { $AppName = '설치' }

# ── 지난번에 고른 것 — 칸의 첫 상태 ─────────────────────────────────────────────
# ⚠ **칸은 이것으로 채운다 — 없을 때만 기본값이다.** 설치가 끝날 때 「다음에는 이것을 누르면 됩니다」로 보낸 사람이 창을 다시
#   열었는데 기본값이 뜨면, 그대로 누르는 순간 그 사람이 켰던 제품 · VS Code · 제작자 칸이 꺼진 채로 다시 적혀 자동 실행이 그것들을
#   조용히 안 올린다. 다 끈 제품도 기록이다(`Pick` 이 빈 목록) — 기록이 없는 것(`$null`)과 가른다.
# `-NoDevTools` 는 화면에 칸이 없다 — 기록이 끔이면 아래 [설치 시작]이 그대로 넘긴다(창을 `-DevTools` 로 띄운 판은 안 넘긴다).
$Saved = @{ Pick = $null; NoVsCode = $null; NoDevTools = ($Recorded['devtools'] -eq 'no'); Personal = @(); Repo = $null; GatewayUrl = '' }
if ($Recorded.ContainsKey('pick'))     { $Saved.Pick = @($Recorded['pick'] -split '[,\s]+' | Where-Object { $_ -and $_ -ne 'none' }) }
if ($Recorded.ContainsKey('vscode'))   { $Saved.NoVsCode = ($Recorded['vscode'] -eq 'no') }
if ($Recorded.ContainsKey('personal')) { $Saved.Personal = @($Recorded['personal'] -split '[,\s]+' | Where-Object { $_ -and $_ -ne 'none' }) }
if ($Recorded.ContainsKey('config-repo')) { $Saved.Repo = $(if ($Recorded['config-repo'] -ne 'none') { $Recorded['config-repo'] } else { '' }) }
if ($Recorded['gateway-url'] -and $Recorded['gateway-url'] -ne 'none') { $Saved.GatewayUrl = $Recorded['gateway-url'] }

# ── 화면 ────────────────────────────────────────────────────────────────────────
# 왼쪽 띠가 늘 어디인가를 말한다 — 누르기 전에는 설정의 목차(설치 · 설치할 도구 · 내 저장소 · 자세히 설정), 누른 뒤에는 설치의 차례다.
#   오른쪽은 고른 쪽 하나, 아래 띠는 단추와 「무엇이 빠졌나」다. 문서 링크 · 기록 · 걷어내기는 왼쪽 띠 아래에 산다.
# 회사 PC 의 첫 쪽은 물음 하나로 연다 — API 키로 쓰나, Copilot 으로 쓰나. 회사에서는 하나만 쓰는 사람도 둘 다 쓰는 사람도 있어 켜고 끄는
#   칸 둘이고, 그 아래(키 칸 · 무엇이 설치되나)는 다 그 답을 따른다. 사외에는 그 물음이 없다 — 다 제 계정으로 붙는다.
# 칸은 스타일만으로 그린다 — 남의 테마 DLL 을 안 싣는다(claude-config 결정 0167). 다크 모드는 안 한다 — .NET Framework 의 WPF 에는
#   시스템 테마를 따르는 사전이 없어 붓을 두 벌 둬야 한다.
# ⚠ **자리 수를 박지 않는다.** 줄 · 칸은 쌓는 판(StackPanel · WrapPanel · Grid)이 자리를 잡는다 — 글을 고치거나 링크를 더해도 셈이 없다.
$UiDir = Join-Path $Here 'install\ui'
$readUi = { param([string]$Name) [IO.File]::ReadAllText((Join-Path $UiDir $Name), [Text.Encoding]::UTF8) }
$F = [Windows.Markup.XamlReader]::Parse((& $readUi 'window.xaml').Replace('<!--THEME-->', (& $readUi 'theme.xaml')))
function Get-El([string]$Name) { $F.FindName($Name) }
# 색 — 스크립트가 칠하는 자리의 이름 → 옷(`theme.xaml`)의 열쇠. 색의 진본은 옷 하나다.
$Brush = @{ Ok = 'Teal'; Bad = 'Rust'; Ask = 'Ask'; Muted = 'Muted'; Ink = 'Ink'; Sun = 'Sun'; BadBg = 'RustBg'; Grey = 'Edge'; GreyBg = 'GreyBg'
            RailNote = 'RailNote'; RailLine = 'RailLine'; RailEdge = 'RailEdge'; RailBad = 'RailBad' }
foreach ($k in @($Brush.Keys)) { $Brush[$k] = $F.FindResource($Brush[$k]) }
$Brush.White = [Windows.Media.Brushes]::White

# ── 한국어 줄바꿈 — WPF 는 한글을 글자마다 끊는다 ─────────────────────────────────
# `Join-Words <글>` → 낱말 단위로만 끊기는 글. 한글 글자 사이에 폭 없는 이음표(U+2060)를, 라틴 낱말과 그 토씨 사이에 안 끊기는 빈칸을
#   넣는다. 화면에 그리는 글에만 쓴다 — 넣는 칸 · 기록 · 되읽는 글에는 안 쓴다.
# `Set-Words <칸 이름 · 칸> <글> [색]` — 글 칸에 그렇게 이은 글을 넣는다.
$WordJoin = [string][char]0x2060
function Join-Words([string]$Text) {
  $t = [regex]::Replace($Text, '(?<=[A-Za-z0-9+]) (?=(를|을|이|가|은|는|에|에서|로|으로|와|과|의|도|만|라는|입니다)(\s|[.,]|$))', [string][char]0xA0)
  [regex]::Replace($t, '(?<=[\uAC00-\uD7A3A-Za-z0-9\]」)])(?=[\uAC00-\uD7A3.,」])', $WordJoin)
}
function Set-Words($El, [string]$Text, [string]$Tone) {
  if ($El -is [string]) { $El = Get-El $El }
  $El.Text = Join-Words $Text
  if ($Tone) { $El.Foreground = $Brush[$Tone] }
}
# XAML 에 적힌 글도 한 번 잇는다
function Join-Tree($Node) {
  if ($Node -is [Windows.Controls.TextBlock]) { foreach ($r in @($Node.Inlines)) { if ($r -is [Windows.Documents.Run]) { $r.Text = Join-Words $r.Text } } }
  foreach ($c in @([Windows.LogicalTreeHelper]::GetChildren($Node))) { if ($c -is [Windows.DependencyObject]) { Join-Tree $c } }
}
Join-Tree $F
# `Set-Shown <켬> <칸 이름…>` — 칸을 세우거나 접는다
function Set-Shown([bool]$On, [string[]]$Names) { foreach ($n in $Names) { (Get-El $n).Visibility = $(if ($On) { 'Visible' } else { 'Collapsed' }) } }

# ── 뜬 뒤에 그리는 손이 진 판 ────────────────────────────────────────────────────
# ⚠ **창 손 하나가 던져도 창을 안 닫는다** — 안 받으면 그 예외가 `ShowDialog` 를 끝내, 도는 설치를 두고 창이 사라진다. 까닭은 기록 칸에
#   적고, 몸통이 안 도는 때면 다시 누를 수 있게 둔다.
function Watch-WindowFaults {
$F.Dispatcher.Add_UnhandledException({
  param($sender, $e)
  $e.Handled = $true
  try {
    Save-WindowFault "창 오류 — $($e.Exception.Message)"
    Add-Log "! 창 오류 — $($e.Exception.Message)"
    if (-not $script:proc) {
      if ($Site) { $bGo.Enabled = $true }
      if ($script:view -eq 'run') { Show-View 'form' }
      Set-Status '창에서 오류가 났습니다. 다시 눌러 보시고, 또 나면 창을 닫고 새로 여세요.' 'Bad'
    }
  } catch { }
})
}
. Watch-WindowFaults

# ── 칸의 낱말 — **설치 로직이 쓰는 이름은 도구를 안 탄다** ─────────────────────────
# `Add-FormFace <칸>` — 칸에 `Enabled` · `Checked`(켜고 끄는 칸) · `Text`(가린 키 칸) 를 그 칸의 WPF 이름(`IsEnabled` ·
#   `IsChecked` · `Password`)으로 잇는다. 내는 것 없음.
# ⚠ **[설치 시작]이 넘길 값을 모으는 문장 · 칸의 첫 상태를 짓는 문장은 이 낱말로 쓴다.** 그 문장들은 회차 기록 · 자리 · 자동 실행
#   검사(claude-config `check-dist-records` · `-site` · `-stall-guard`)가 이 파일에서 떼어 같은 낱말의 대역 칸 위에 돌린다 — WPF 이름을
#   그대로 쓰면 검사의 대역과 창이 다른 말을 해, 검사가 초록이어도 창이 무엇을 넘기는지는 아무도 안 잰 것이 된다.
function Add-FormFace($El) {
  Add-Member -InputObject $El -MemberType ScriptProperty -Name Enabled -Force `
    -Value { [bool]$this.IsEnabled } -SecondValue { param($v) $this.IsEnabled = [bool]$v }
  if ($El -is [Windows.Controls.Primitives.ToggleButton]) {
    Add-Member -InputObject $El -MemberType ScriptProperty -Name Checked -Force `
      -Value { [bool]$this.IsChecked } -SecondValue { param($v) $this.IsChecked = [bool]$v }
  }
  if ($El -is [Windows.Controls.PasswordBox]) {
    Add-Member -InputObject $El -MemberType ScriptProperty -Name Text -Force `
      -Value { [string]$this.Password } -SecondValue { param($v) $this.Password = [string]$v }
  }
}

# `Set-Box <칸> <켬>` — 코드가 칸을 켜고 끈다. `Add-Hand <칸> <할 일>` — 사람이 칸을 켜고 끄면 할 일을 한다(칸을 `$sender` 로 준다).
# ⚠ **`Click` 으로 듣지 않는다** — 화면 낭독기 같은 보조 도구(UI 자동화)는 켜짐만 바꾸고 `Click` 을 안 낸다. 그러면 켜진 듯 보이는데 아무 일도 안
#   일어난다. 켜짐이 바뀐 것을 듣고, 코드가 바꾼 것은 `$script:quiet` 로 가른다.
$script:quiet = $false
function Set-Box($El, [bool]$On) {
  $was = $script:quiet; $script:quiet = $true
  try { $El.IsChecked = $On } finally { $script:quiet = $was }
}
function Add-Hand($El, [scriptblock]$Do) {
  $El.Resources['Hand'] = $Do
  $run = { param($sender) if (-not $script:quiet) { & $sender.Resources['Hand'] $sender } }
  $El.Add_Checked($run); $El.Add_Unchecked($run)
}

# 제목이 판을 든다 — 사람이 「내가 몇 판을 들고 있나」를 볼 자리다(제목줄 · 왼쪽 띠의 이름 아래).
# 남기는 이름 — 없음
function Set-WindowFace {
$F.Title = if ($DistVersion) { "$AppName — $DistVersion" } else { $AppName }
(Get-El 'AppTitle').Text = $AppName
if ($DistVersion) { (Get-El 'VerText').Text = $DistVersion } else { (Get-El 'VerText').Visibility = 'Collapsed' }
# 제목줄과 작업표시줄의 얼굴 — 없으면 파워셸 아이콘이 서서 「이게 무슨 창인가」를 한 번 더 묻게 한다. 파일이 없거나 못 읽으면 그냥
#   간다 — 그림 한 장 때문에 설치를 막지 않는다.
$IconPath = Join-Path $Here 'setup-icon.ico'
if (Test-Path -LiteralPath $IconPath) {
  try { $F.Icon = [Windows.Media.Imaging.BitmapFrame]::Create((New-Object Uri $IconPath)) } catch { }
}
# 왼쪽 띠의 꽃 — 같은 아이콘의 큰 그림(128 칸)이다. 배율 200 % 에서도 안 흐리다
try {
  $frames = [Windows.Media.Imaging.BitmapDecoder]::Create((New-Object Uri $IconPath), 'None', 'OnLoad').Frames
  (Get-El 'Flower').Source = @($frames | Where-Object { $_.PixelWidth -ge 128 } | Sort-Object PixelWidth)[0]
} catch { }
# 창은 화면의 일하는 자리보다 커지지 않는다 — 넘치면 오른쪽 몸만 스크롤하고 아래 띠(단추)는 늘 보인다. 값은 WPF 단위(1/96 인치)라 배율을
#   따로 셈하지 않는다.
$wa = [Windows.SystemParameters]::WorkArea
$F.MaxHeight = $wa.Height
if ($F.Width -gt $wa.Width) { $F.Width = $wa.Width }
}
. Set-WindowFace

# ── 값 ──────────────────────────────────────────────────────────────────────────
# 주소는 사람이 넣을 것이 아니다 — 회사 안에서 모두 같은 값이라 입력칸으로 두면 저마다 다르게 칠 자리를 연다(한 글자만
#   달라도 안 닿는데 화면은 멀쩡하다). 값이 같이 왔으면 보여만 주고, 안 왔을 때만 입력칸으로 뜬다. 진본은 `install.env` 다.
$urlPreset = [string]$Preset['ANTHROPIC_BASE_URL']

# 자리가 값보다 먼저다 — 배포본은 사내 값을 들고 오는데 그 폴더를 사외 PC 에서 돌리기도 한다. 그때 주소와 키를 물으면 안 쓸
#   것을 넣으라는 꼴이고, 넣으면 안 닿는 곳을 가리킨 채 「설정됐다」로 보인다. 자리는 위 `-Describe` 가 준 것이다(몸통의 `Measure-Site`).
#   자리를 못 정한 판은 사외가 아니다 — 칸은 사내 꼴로 서고 설치는 안 받는다(아래 「자리를 못 정한 판」).
$offsite = ($Site -eq 'outside')

# ⚠ **판은 하나다 — 자리가 칸을 세우거나 걷지 않는다**(claude-config 결정 0167). 자리가 가르는 칸은 제자리에 둔 채 잠그고 짧은
#   까닭을 단다. 자리를 말하는 것은 오른쪽 위의 배지 하나다 — 칸 안에서 자리 · 주소를 다시 말하지 않는다(주소는 창 어디에도 안 띄운다).
# 자리 배지 — 이 PC 가 어디 있나만 말한다. 무엇으로 붙나는 고른 도구가 가르므로 여기서 말하면 거짓이 된다(사내에서 Copilot 만 쓰는 판).
# 남기는 이름 — 없음
function Show-SiteBadge {
$siteBadge = Get-El 'SiteBadge'; $siteDot = Get-El 'SiteDot'; $siteText = Get-El 'SiteText'
if ($Site -eq 'inside') {
  $siteText.Text = '사내 네트워크입니다'
} elseif ($offsite) {
  $siteBadge.Background = $Brush.GreyBg; $siteDot.Fill = $Brush.Grey; $siteText.Foreground = $Brush.Muted
  $siteText.Text = '사외 네트워크입니다'
} else {
  $siteBadge.Background = $Brush.BadBg; $siteDot.Fill = $Brush.Bad; $siteText.Foreground = $Brush.Bad
  $siteText.Text = '네트워크 환경을 판단하지 못했습니다'
}
}
. Show-SiteBadge

# ── 회사 PC 의 두 길 — 회사 키를 쓰는 제품과 안 쓰는 제품이 다 있을 때만 묻는다 ──────────────────
# 어느 제품이 회사 키를 쓰나는 몸통이 댄다(`product-gateway|`). 사외 · 자리를 못 정한 판 · 몸통이 그 줄을 하나도 안 낸 판 · 한쪽 제품이 하나도
#   없는 판은 묻지 않고 도구를 한 줄로 세운다 — 물음이 거짓이 된다.
# `$split` — 도구를 두 갈래로 갈라 세우나 · `$Ways` — 첫 쪽이 두 길을 묻나.
$split = [bool]$GatewayProducts.Count -and -not $offsite
$keyList = @($Choices | Where-Object { -not $split -or $GatewayProducts[$_.Key] })
$freeList = @($Choices | Where-Object { $split -and -not $GatewayProducts[$_.Key] })
$Ways = [bool]($Site -and $split -and $keyList.Count -and $freeList.Count)

# 회사 키 없이 고를 수 있는 제품의 글자 — `GitHub Copilot` 처럼 ` · ` 로 잇는다. 받는 것 없음(`$Choices` · `$NotHere` ·
#   `$GatewayProducts` 를 읽는다) · 내는 것 글자. 몸통이 `product-gateway|` 줄을 안 냈으면 빈 글자다 — 어느 제품이 키를 쓰는지 모른다.
function Get-KeylessLabels {
  if (-not $GatewayProducts.Count) { return '' }
  return (@($Choices | Where-Object { -not $GatewayProducts[$_.Key] -and -not $NotHere[$_.Key] } | ForEach-Object { $_.Label }) -join ' · ')
}

# 주소 칸은 짐이 주소를 안 들 때만 선다 — 자리가 아니라 짐이 가른다(사내 · 사외가 같은 판이다). 짐이 들면 보여 주지도 않는다 — 그
#   값은 이 PC 의 로컬 프록시 자리라 사람이 볼 까닭이 없다. 안 들 때 지난번에 친 주소(몸통의 기록)를 넣어 둔다 — 키 칸이 이 기계에
#   심긴 키를 넣어 두는 것과 같은 결이다. 사외는 칸을 잠그고 비운다(아래 키 칸과 같다).
# 남기는 이름 — `$keyHintText`(막힌 글을 걷을 때 되돌릴 평소 글) · `$tKey` · `$tUrl`
function Initialize-KeyFields {
$tUrl = $null
if (-not $urlPreset) {
  $gwBox = Get-El 'GwBox'
  Set-Shown $true 'GwRow'
  if ($offsite) { $gwBox.IsEnabled = $false } else { $tUrl = $gwBox; $tUrl.Text = $Saved.GatewayUrl }
}

$tKey = $null
$defaultKey = [string]$Preset['ANTHROPIC_AUTH_TOKEN']
if (-not $defaultKey) {
  # 이미 심긴 회사 키를 읽어 온다 — 파일에 없어도 환경에 있으면 다시 칠 까닭이 없다.
  # ⚠ **같은 이름만 본다.** `OPENAI_API_KEY` · `GEMINI_API_KEY` 는 회사 키에서 파생된 사본이지 진본이 아니라(몸통의 「회사
  #   키의 다른 이름 둘」 칸이 한 방향으로만 심는다), 거꾸로 읽으면 제 OpenAI 키를 넣어 둔 사람의 값이 이 칸에 들어온다 — 칸이
  #   가려져 있어 **무엇이 찼는지 본인도 못 본다.** 몸통이 `GOOGLE_API_KEY` 에 대고 세운 「남의 값은 안 걷는다」와 같은 축이다.
  $defaultKey = [Environment]::GetEnvironmentVariable('ANTHROPIC_AUTH_TOKEN', 'User')
  if (-not $defaultKey) { $defaultKey = $env:ANTHROPIC_AUTH_TOKEN }
}
# 키 칸은 어느 자리에서나 선다 — 사외는 잠그고 비운 채 짧은 까닭만 단다(자리를 다시 말하지 않는다 · 그 말은 배지가 든다).
$keyHint = Get-El 'KeyHint'
if ($offsite) {
  (Get-El 'KeyBox').IsEnabled = $false
  $keyHintText = '사외에서는 쓰지 않습니다. 내 계정으로 로그인합니다.'
} else {
  $tKey = Get-El 'KeyBox'
  Add-FormFace $tKey
  $tKey.Text = [string]$defaultKey
  # 「채워져 있다」는 둘 다 찼을 때만 하는 말이다 — 주소가 빈 채로 다 찼다고 하면, 누른 사람은 [설치 시작]의 「둘 다 넣거나 둘 다
  #   비워야」에 막혀 안내가 거짓이 된다. 맡겨 둔 회사 키(`$KeySaved`)가 있으면 키 칸이 비어도 그 막음이 안 선다. 짐이 주소를 들면 주소
  #   칸이 없으니 주소를 말하지 않는다.
  # 「Copilot 만 쓰면 비워 둔다」는 두 길을 묻지 않는 판에만 단다 — 묻는 판은 키 칸이 API 키 쪽 안에만 서서 그 말이 필요 없다.
  $urlShown = if ($urlPreset) { $urlPreset } else { $Saved.GatewayUrl }
  $keyless = if ($Ways) { '' } else { Get-KeylessLabels }
  $keyHintText = if ($defaultKey -and $urlPreset) { 'API 키가 채워져 있습니다.' }
                 elseif ($defaultKey -and $urlShown) { '주소와 API 키가 채워져 있습니다.' }
                 elseif ($KeySaved -and $urlShown) { '비워 두시면 이 PC 에 보관된 회사 키를 씁니다.' }
                 elseif ($urlPreset)  { 'P-GPT 앱에서 받은 키를 붙여 넣으세요.' + $(if ($keyless) { " $keyless 만 쓰시면 비워 두셔도 됩니다." }) }
                 elseif ($urlShown)   { '주소는 채워져 있습니다. API 키만 넣어 주세요.' }
                 elseif ($defaultKey) { 'API 키는 이 PC 에 있던 값입니다. 회사 주소를 넣어 주세요.' }
                 elseif ($KeySaved)   { '회사 주소를 넣어 주세요. 키는 이 PC 에 보관된 것을 씁니다.' }
                 else                 { '회사 주소와 API 키를 넣어 주세요.' }
}
Set-Words $keyHint $keyHintText
}
. Initialize-KeyFields

# ── 내 저장소 주소 (선택) — 「내 저장소」 칸 ─────────────────────────────────────────
# 이 칸이 드는 일은 저장소를 「받아 둔다」 하나다 — 훅을 든 설정 저장소를 전제로 이름 짓지 않는다. 보통 사람은 그런 저장소가
#   없고, 이름이 전제를 깔면 안 맞는 사람이 「나는 못 쓰는 칸」으로 읽고 지나친다.
# 넣어도 위 키 칸은 그대로 산다 — 설치는 자리만 보고 전부 세우고 저장소는 그 뒤에 받는다. 받은 뿌리에 SessionStart 훅
#   (`.claude/hooks/session-start.sh`)이 있으면 `--install` 로 불러 사람에게 딸린 것을 잇게 하고, 없으면 받아 둔 것으로 끝난다.
# 여럿은 빈칸으로 가른다 — 주소에는 빈칸이 없다. 배포본에는 이 값이 안 실려 온다 — 남에게 갈 파일에 내 저장소 주소를 박지 않는다.
# 글에 「git 주소」 · 「GitHub 주소」라 적지 않는다 — 설치는 `git clone` 을 그대로 불러 사내 GitLab 같은 주소도 받으므로
#   「GitHub」는 코드보다 좁고, `git` 은 도구 이름이라 사람이 제 주소가 그건지 못 가른다. 사람이 하는 일(저장소 페이지 주소를
#   붙여 넣기)을 적는다.
$tRepo = Get-El 'RepoBox'
# ⚠ **지난번에 넣은 주소(몸통의 기록)로 채운다 — 기록이 없을 때만 옆에 온 값 파일을 본다.** 키 칸이 환경변수로 되돌아가는 것과
#   같은 결이다. 이 주소는 배포본에 안 실려 와 한 번 넣은 사람에게만 있다. 칸이 비어 뜨고 그대로 누르면 **그 판은 저장소를 안
#   본다** — `config-repo` 는 화면이 적는 이름이라(아래 [설치 시작]) 빈 칸이 곧 「저장소 없음」이고, 몸통은 그것을 다음 회차의 기록으로 남긴다.
$tRepo.Text = if ($null -ne $Saved.Repo) { [string]$Saved.Repo } else { [string](Read-Directive $EnvPath 'config-repo') }

# ── 옵션 칸 ─────────────────────────────────────────────────────────────────────
# 제품 칸의 글자도 기본값도 몸통이 준 것을 그대로 쓴다 — 여기서 다시 지으면 두 벌이 된다. 한 칸이 그 제품의 CLI · 확장 ·
# 데스크탑 앱을 통째로 든다 — 확장은 아래 VS Code 칸까지 켜야 선다. **뺀 것은 아무 데도 안 깔린다.** 이 자리에서 안 내놓는 제품
# (제품 표의 `When`)은 몸통이 `product-here|키|no` 를 내 칸을 잠근다(아래 `$NotHere`).
# 사내에서는 칩이 두 갈래로 선다 — 가르는 까닭은 위 「회사 PC 의 두 길」이 든다.
# `Get-AppNoteText <제품들>` — 그 갈래 칩들이 까는 것의 한 줄. 받는 것 `$Choices` 의 원소 목록 · 내는 것 글자.
function Get-AppNoteText($List) {
  # 제품 칸이 까는 것은 바로 그 줄 아래 적는다 — 확장은 빼고. 확장은 VS Code 칸이 켜졌을 때만 깔리므로 그 칸의 글이 든다.
  #   이 줄이 VS Code 칸 아래 서면 그 칸의 설명으로 읽혀 「VS Code 를 켜면 CLI · 데스크탑 앱이 깔린다」로 보인다.
  # 이 자리에서 깔리는 것만 말한다 — 다른 자리에서만 깔리는 데스크탑 앱은 말하지 않는다. 글은 몸통이 행마다 낸 답(`-Describe` 의
  #   `app|키|yes·outside·no` — 몸통의 `Test-DesktopAppHere`)에서 짓는다 — 짐의 `#desktop-app` 과 행의 `When` 을 창이 따로 풀면 이
  #   자리에서 깔리는 행을 빠뜨린다(PAISetup #46 ⑤).
  # 이 자리에서 안 내놓는 제품은 세지 않는다 — 그 칸은 잠겨 아무것도 안 깔린다.
  $live   = @($List | Where-Object { -not $NotHere[$_.Key] })
  $appYes = @($live | Where-Object { $AppHere[$_.Key] -eq 'yes' })
  if (-not $appYes.Count) { return '선택한 도구의 CLI 가 설치됩니다.' }
  if (-not @($live | Where-Object { $AppHere[$_.Key] -eq 'outside' }).Count) { return '선택한 도구의 CLI · 데스크탑 앱이 설치됩니다.' }
  return "선택한 도구의 CLI 가 설치됩니다 — $(@($appYes | ForEach-Object { $_.Label }) -join ' · ') 는 데스크탑 앱도 설치됩니다."
}
# 남기는 이름 — `$cApps` · `$cVsc`
function Initialize-ProductBoxes {
$cApps = @()
$cVsc  = $null
if ($Choices.Count) {
  foreach ($choice in $Choices) {
    $chips = Get-El $(if ($freeList -contains $choice) { 'FreeChips' } else { 'AppChips' })
    $c = New-Object Windows.Controls.Primitives.ToggleButton
    $c.Style = $F.FindResource('Chip')
    $c.Content = $choice.Label
    $c.Tag = $choice.Key
    Add-FormFace $c
    # 두 길을 묻는 첫 설치는 아무것도 안 켜 두고 기다린다 — 켜 두면 키가 없는 사람이 안 쓰는 길에서 막힌다. 길을 켜면 그 길의 기본
    #   도구가 켜진다(`Set-Way`). 이 자리에서 안 내놓는 제품은 사람이 못 켜므로 기본값 그대로 둔다 — 고른 기록으로만 넘어간다.
    $c.Checked = if ($null -ne $Saved.Pick) { $Saved.Pick -contains $choice.Key } elseif ($Ways) { [bool]($choice.On -and $NotHere[$choice.Key]) } else { [bool]$choice.On }
    # 이 자리에서 안 내놓는 제품 — 칸은 제자리에 두고 잠그며 「사내 지원 전」 배지를 단다. 고른 기록은 그대로 보이고 그대로 넘어간다 —
    #   몸통이 이 자리에서는 안 깔고 기록은 둔다(`$PickHeld`). 사람이 여기서 못 바꾸는 것은 지금까지와 같다.
    if ($NotHere[$choice.Key]) {
      $c.Enabled = $false
      $face = New-Object Windows.Controls.StackPanel   # 두 줄 — 반 칸 너비에서 배지가 안 잘리게 이름 아래에 단다
      $name = New-Object Windows.Controls.TextBlock; $name.Text = $choice.Label
      $badge = New-Object Windows.Controls.Border; $badge.Background = $Brush.GreyBg; $badge.CornerRadius = New-Object Windows.CornerRadius(8)
      $badge.Padding = New-Object Windows.Thickness(6, 0, 6, 1); $badge.Margin = New-Object Windows.Thickness(0, 3, 0, 0); $badge.HorizontalAlignment = 'Left'
      $badgeText = New-Object Windows.Controls.TextBlock; $badgeText.Text = '사내 지원 전'; $badgeText.FontSize = 11; $badgeText.Foreground = $Brush.Muted
      $badge.Child = $badgeText
      [void]$face.Children.Add($name); [void]$face.Children.Add($badge)
      $c.Content = $face
      $c.ToolTip = '이 네트워크 환경에서는 설치하지 않습니다 — 선택 기록은 그대로 유지합니다.'
    }
    [void]$chips.Children.Add($c)
    $cApps += ,$c
  }

  Set-Words 'AppNote' (Get-AppNoteText $keyList)
  if ($freeList.Count) { Set-Words 'FreeAppNote' (Get-AppNoteText $freeList) }

  # 필수인 판(사내에서 VS Code 확장으로 깔리는 제품을 골랐다)은 켠 채로 잠근다 — 몸통이 칸과 상관없이 깐다(`-Describe` 의
  #   `vscode|required` · `product-vscode|키` · 몸통의 `Test-VsCodeRequired`). 글에 「필수」라 적었으니 못 꺼야 그 글이 참이다. 잠금은 제품
  #   칸을 누를 때마다 다시 정한다(`Sync-VsCodeBox`).
  # 필수가 아닌 판의 기본은 끔이다 — 데스크탑 앱 · CLI 만으로 서는 판이라 VS Code 를 안 받아도 된다. 지난번에 고른 것(`$Saved`)이 있으면
  #   그것을 따른다.
  $cVsc = Get-El 'VscBox'
  Add-FormFace $cVsc
  # 사람의 값 — 참 · 거짓 · 기록 없음(`$null`). 기록 없음은 풀린 칸에서 끔으로 서고, 잠긴 칸에서는 「끔」을 안 넘긴다.
  $script:VscWant = if ($null -ne $Saved.NoVsCode) { -not $Saved.NoVsCode } else { $null }
} else {
  # 몸통에 못 물은 판 — 칩도 VS Code 칸도 못 세운다(그 판은 설치를 안 받는다).
  Set-Shown $false 'Tracks'
}
# 오른쪽 갈래에 설 제품이 없으면(갈래를 못 가른 판 포함) 그 칸을 접고 왼쪽이 줄을 다 쓴다.
if (-not $freeList.Count) {
  (Get-El 'FreeTrack').Visibility = 'Collapsed'
  [Windows.Controls.Grid]::SetColumnSpan((Get-El 'KeyTrack'), 3)
}
if (-not $split) { Set-Shown $false 'KeyTrackHead' }
else {
  # 갈래마다 한 줄 — 무엇으로 붙나. 오른쪽의 「VS Code 없이」는 그 갈래 제품이 이 자리에서 VS Code 확장으로 안 깔릴 때만 붙인다
  #   (`$VsCodeProducts`) — 확장 표에 행이 생기면 말이 저절로 빠진다.
  Set-Words 'KeyTrackNote' 'P-GPT API 키로 연결합니다'
  $freeVs = [bool]@($freeList | Where-Object { $VsCodeProducts[$_.Key] }).Count
  Set-Words 'FreeTrackNote' "API 키$(if (-not $freeVs) { ' · VS Code' }) 없이 씁니다"
  # 사내 수동 설치는 Copilot 전용 OAuth 를 열어 회사 계정을 따로 저장한다. 설정 저장소용 gh 개인 로그인은 그대로다.
  Set-Words 'FreeLogin' '처음에는 회사 계정(EP아이디_PFM) 로그인 창이 열립니다. 이미 로그인하셨으면 건너뜁니다. 개인 GitHub 로그인은 그대로 둡니다.'
}
Set-Words 'ToolsLead' $(if ($Ways) { '첫 화면에서 켠 것이 여기에도 켜져 있습니다. 도구를 하나씩 빼거나 더하실 수 있습니다.' } else { '켠 도구만 설치합니다. 처음이시면 이대로 두셔도 됩니다.' })
}
. Initialize-ProductBoxes

# 로그온할 때 · 밤마다 자동 실행 — 작업 스케줄러가 로그온 때와 매일 새벽 설치 몸통을 다시 돌려(작업 이름은 몸통의
#   `$AutoRunTaskName` · `$AutoRunNightTaskName`) 깔린 것을 최신으로 올리고 환경을 다시 맞춘다 — 하루 한 번. 설치본 자신도 `#update-repo` 의 최신 릴리스를
#   받아 지문을 대조한 뒤 그 판으로 간다(몸통의 「부팅 시 자동 실행」 칸).
# 글에 「백그라운드」라고 적지 않는다 — 로그온 회차가 설치를 실제로 하면 작은 진행 창이 떠서 도는 것이 보인다.
# 칸의 첫 상태는 몸통이 깃발 없는 판에 내릴 답이다(`-Describe` 의 `autorun|on·off` — 몸통의 `Get-AutoRunDefault`) — 작업이 서
#   있나 · 짐의 `#autorun` · 사람이 끈 기록을 창이 따로 읽어 규칙을 다시 지으면 지시가 `no` 인 판에서 창은 켠 채 뜨고 로그온 회차는
#   걷는다(PAISetup #46 ③). 몸통에 못 물은 판은 꺼진 채 뜬다 — 그 판은 설치를 안 받는다.
# 남기는 이름 — `$cAuto` · `$cPers` · `$cUpg` · `$lSrc`
function Initialize-OptionBoxes {
$cAuto = Get-El 'AutoBox'
Add-FormFace $cAuto
$cAuto.Checked = $AutoRunOn

# 이미 깔린 것도 올리는 칸(기본 켬) — 집 · 회사 PC 처럼 프로필이 남는 기계는 프로그램이 이미 다 있어, 「있으면 건너뛴다」만
#   두면 판이 영영 안 올라간다. 비영속 VDI 는 늘 맨바닥이라 이 칸이 안 걸린다.
# 괄호는 이 칸이 못 막는 하나다 — 몸통의 `-NoUpgrade` 칸별 설명과 같은 말이고, 판은 몸통의 `$VcRuntimeMin` 을 `-Describe` 로 받는다.
$cUpg = Get-El 'UpgBox'
Add-FormFace $cUpg
if ($VcRuntimeMin) { (Get-El 'UpgWhy').Text = Join-Words "  · 꺼도 VC++ 런타임이 $VcRuntimeMin 보다 낮으면 업데이트" }
$cUpg.Checked = -not $NoUpgrade

# 제작자 칸 — **도구마다 고른다**(결정 0099). 칸 이름은 하는 일(「규범 · 룰 · 스킬을 받을 모델」)로 박고, 무엇이 가나(출처)는 칸
#   바로 아래 한 줄이 저장소 칸을 따라 말한다(`Sync-PersonalSource`) — 같은 칸이 저장소 주소 하나로 뜻이 바뀌는데(결정 0107: 비면
#   설치 묶음의 제작자 세트, 차면 설치 끝에 그 저장소의 배포가 고른 도구 홈에 푼다) 그것이 화면에 안 보이면 숨은 설정이 된다(#53).
#   고른 것은 몸통이 사용자 환경변수 `PAISETUP_PERSONAL` 로 심어 설정 저장소의 배포 · 세션 훅도 같은 값을 따른다.
# **첫 상태 — 기록이 있으면 기록, 없으면 다 켠다.** 칸은 제품 칸을 따라 서므로 고른 도구만 켜진 채 뜬다 — 어느 도구로 일하든 같은
#   규율 · 스킬을 받아, 문서 · DRM 일이 도구마다 다르게 돌지 않는다. 다 끈 기록(`personal=none`)도 기록이다 — 기록이 없는 것과 가른다.
# 제품 칸을 켜면 그 도구의 칸도 켠다(아래 제품 칸 손) — 새로 고른 도구가 꺼진 칸으로 서면 사람이 「자세히 설정」을 열어 봐야 안다.
#   켠 뒤 사람이 끈 칸은 그 값이 남는다.
# 제품 칸에서 안 고른 도구는 끈다 — 깔 홈이 없다. 꺼진 칸은 켜져 있어도 넘기지 않는다.
$lSrc = Get-El 'CfgSource'
$personalWant = if ($PersonalFor) { @($PersonalFor -split '[,\s]+' | Where-Object { $_ }) }
                elseif ($WithPersonalConfig) { @('claude') }
                elseif ($Recorded.ContainsKey('personal')) { @($Saved.Personal) }
                else { @($PersonalTools | ForEach-Object { $_.Key }) }
$cPers = @()
# 제작자 칸마다 사람이 고른 값(도구 → 참 · 거짓) — 짝 제품을 끄면 칸은 꺼진 채 잠기고, 다시 켜면 이 값이 돌아온다(`Sync-PersonalBoxes`).
$PersWant = @{}
$persPanel = Get-El 'PersPanel'
# 칸은 몸통의 제작자 도구 표(`-Describe` 의 `personal|도구|제품|글자` 줄)에서 짓는다 — 도구 이름 ↔ 제품은 그 표 하나가 든다.
foreach ($pt in $PersonalTools) {
  $c = New-Object Windows.Controls.CheckBox
  $c.Content = $pt.Label
  $c.Margin = New-Object Windows.Thickness(0, 2, 18, 2)
  $c.Tag = $pt
  Add-FormFace $c
  $c.Checked = $personalWant -contains $pt.Key
  $PersWant[$pt.Key] = [bool]$c.Checked
  [void]$persPanel.Children.Add($c)
  $cPers += ,$c
}
}
. Initialize-OptionBoxes
# `Test-PersonalBoxLive <제작자 칸>` → 그 칸이 지금 사나: 짝 제품 칸을 골랐나(제품 칸이 없는 판이면 늘 참). 칸의 켜짐
#   (`Sync-PersonalBoxes`)과 [설치 시작]이 넘길 값이 둘 다 이 함수에 묻는다.
# ⚠ **넘길 값을 칸의 `Enabled` 로 고르지 않는다** — 칸을 잠그는 판([설치 시작]이 도는 동안)에 켜짐이 거짓으로 읽혀, 무엇을 골라도
#   빈 값이 넘어간다.
function Test-PersonalBoxLive($c) {
  $prod = @($cApps | Where-Object { [string]$_.Tag -eq $c.Tag.Pick }) | Select-Object -First 1
  return [bool]((-not $cApps.Count) -or ($prod -and $prod.Checked))
}
# 제품 칸과 묶는다 — 그 제품을 끄면 이 칸도 체크가 빠진 채 잠긴다(고른 값은 `$PersWant` 에 남아 다시 켜면 돌아온다). 체크를 둔 채
#   잠그면 깔리지도 않는 칸이 켜져 보이고 끌 수도 없다. 이 자리에서 안 내놓는 제품(`$NotHere`)의 칸은 제품 칸처럼 고른 값을 보인 채
#   잠근다 — 고른 기록은 그대로 넘어가며, 몸통이 이 자리에서는 심지도 걷지도 않는다(`$PickHeld`).
function Sync-PersonalBoxes {
  foreach ($c in $cPers) {
    $live = Test-PersonalBoxLive $c
    $c.Enabled = $live -and -not $NotHere[$c.Tag.Pick]
    Set-Box $c ($live -and $PersWant[$c.Tag.Key])
  }
}

# `Get-RepoName <저장소 칸 글>` → 첫 주소의 저장소 이름(끝마디 · `.git` 뗌), 여럿이면 「이름 외 N개」, 비었으면 ''.
function Get-RepoName([string]$Urls) {
  $u = @("$Urls".Trim() -split '\s+' | Where-Object { $_ })
  if (-not $u.Count) { return '' }
  $n = (($u[0].TrimEnd('/') -split '[/:\\]') | Where-Object { $_ } | Select-Object -Last 1) -replace '\.git$', ''
  if ($u.Count -gt 1) { "$n 외 $($u.Count - 1)개" } else { $n }
}
# 목차의 「자세히 설정」 아래 한 줄 — 자동 실행(작업 스케줄러에 작업을 세우는 일이라 맨 앞) · 규범이 어디서 오나. 다 적은 글은 풍선말이 든다.
$navAdv = Get-El 'NavAdv'
function Update-AdvSummary {
  $pers = @($cPers | Where-Object { $_.Checked -and (Test-PersonalBoxLive $_) } | ForEach-Object { [string]$_.Content })
  $src  = if (Get-RepoName $tRepo.Text) { '내 저장소' } else { '제작자' }
  # 고른 도구가 없으면 규범을 받을 데도 없다 — 「안 받음」이라 하면 꺼 둔 것으로 읽힌다
  $picked = [bool]@($cApps | Where-Object { $_.Checked }).Count
  $navAdv.Tag = "$(if ($cAuto.Checked) { '자동 업데이트 켬' } else { '자동 업데이트 끔' })$(if ($pers.Count) { " · 규범: $src" } elseif ($picked) { ' · 규범 안 받음' })"
  $navAdv.ToolTip = @(
    $(if ($cAuto.Checked) { '자동 업데이트 켬' } else { '자동 업데이트 끔' })
    $(if ($cUpg.Checked) { '설치된 것도 업데이트' } else { '설치된 것은 유지' })
    $(if ($pers.Count) { "규범: $($pers -join ' · ') ← $src" } else { '규범: 안 받음' })
  ) -join '  ·  '
}
# 출처 줄 — 무엇이 깔리나를 한 문장으로, 저장소 칸을 따라 바뀐다. 칸 이름은 그대로다.
function Sync-PersonalSource {
  $name = Get-RepoName $tRepo.Text
  $srcSay = if ($name) { "설정 저장소를 넣었으니, 선택한 모델에 내 규범 · 룰 · 스킬($name)이 설치됩니다" }
            else { '설정 저장소를 넣지 않았으니, 선택한 모델에 제작자의 규범 · 룰 · 스킬이 설치됩니다' }
  Set-Words 'CfgSourceText' $srcSay
  $lSrc.ToolTip = "$srcSay`n`n$cfgTip"
  Sync-Home
}
# 새로 켠 도구의 제작자 칸은 켠 채로 선다
function Reset-PersonalWant([string]$Product) { foreach ($p in @($cPers | Where-Object { $_.Tag.Pick -eq $Product })) { $PersWant[$p.Tag.Key] = $true } }
# 도구를 고른 것이 바뀐 뒤 — 거기 기대는 칸을 다 맞춘다(제작자 칸 · VS Code 칸 · 첫 쪽)
function Sync-Picks { Sync-PersonalBoxes; Sync-VsCodeBox; Sync-Home }
foreach ($a in $cApps) {
  Add-Hand $a {
    param($sender)
    if ($sender.IsChecked) { Reset-PersonalWant ([string]$sender.Tag) }
    Sync-Picks
  }
}
foreach ($b in @($cAuto, $cUpg)) { Add-Hand $b { Sync-Home } }
foreach ($b in $cPers) { Add-Hand $b { param($sender) if ($sender.IsEnabled) { $PersWant[$sender.Tag.Key] = [bool]$sender.IsChecked }; Sync-Home } }
$tRepo.Add_TextChanged({ Sync-PersonalSource })

# 이번에 고른 제품으로 VS Code 가 필수인가 — 받는 것 없음(`$VsRequired` · `$VsCodeProducts` · `$cApps` 를 읽는다) · 내는 것 참 · 거짓.
#   몸통이 `product-vscode|` 줄을 하나도 안 냈거나 제품 칸이 없으면 자리만 본다 — 모르는 판은 필수로 둔다.
function Test-VsCodeNeeded {
  if (-not $VsRequired) { return $false }
  if (-not $VsCodeProducts.Count -or -not $cApps.Count) { return $true }
  return [bool]@($cApps | Where-Object { $_.Checked -and $VsCodeProducts[[string]$_.Tag] -and -not $NotHere[[string]$_.Tag] }).Count
}
# VS Code 칸을 고른 제품에 맞춘다 — 필수면 켠 채 잠그고, 아니면 풀어 사람의 값(`$VscWant` · 처음은 지난 기록 · 없으면 끔)으로 돌린다. 잠긴 동안
#   사람의 값은 그대로 둔다 — 확장 제품을 끄면 잠그기 전 값이 다시 선다. 받는 것 없음 · 내는 것 없음.
function Sync-VsCodeBox {
  if (-not $cVsc) { return }
  $need = Test-VsCodeNeeded
  $vsLabels = @($Choices | Where-Object { $VsCodeProducts[$_.Key] -and -not $NotHere[$_.Key] } | ForEach-Object { $_.Label }) -join ' · '
  (Get-El 'VscWhy').Text = Join-Words $(if ($need) { "사내에서 $(if ($vsLabels) { "$vsLabels 확장" } else { '도구 확장' })에 필수" }
                           elseif ($VsRequired) { "선택$(if ($vsLabels) { " (사내에서 켜면 필수: $vsLabels)" })" }
                           elseif ($offsite) { '사외는 선택' } else { '사외는 선택, 사내는 확장으로 쓰는 도구를 고르면 필수' })
  $cVsc.Enabled = -not $need
  Set-Box $cVsc ($need -or $script:VscWant)
}
if ($cVsc) {
  Add-Hand $cVsc { if ($cVsc.Enabled) { $script:VscWant = [bool]$cVsc.Checked }; Sync-Home }
  . Sync-VsCodeBox
}

$log = Get-El 'Log'; $logFold = Get-El 'LogFold'
# 접힌 동안 온 줄은 끝으로 못 내려 두므로, 펼친 뒤 한 번 내린다 — 볼 것은 늘 끝에 있다
$logFold.Add_Checked({ [void]$log.Dispatcher.BeginInvoke([Windows.Threading.DispatcherPriority]::Background, [Action]{ $log.ScrollToEnd() }) })

# ── 후버로 조금 더 내린다 ────────────────────────────────────────────────────────
# 툴팁은 「무엇을 하는 칸인가」와 갈래 둘, 그리고 더 볼 데가 있다는 것만 든다 — 자세한 것은 옆 링크의 안내 한 장이 든다. 같은
#   글을 두 벌 두면 고칠 때 한쪽만 고쳐진다. 꺼진 칸에도 뜬다(`ShowOnDisabled`).
$tipText = @'
입력한 git 저장소를 이 PC 에 다운로드합니다 — 코드 저장소와 설정 저장소 모두.
저장소마다 내 폴더 아래 repos\<저장소 이름> 에 받으며, 「저장소 폴더」를 누르면 그 폴더가
열립니다. 여러 개는 공백으로 구분합니다. 프로그램·확장·CLI·키·프록시는
이 항목과 상관없이 모두 설치됩니다.

코드 저장소는 다운로드로 끝납니다. 설정 저장소는 한 단계가 더 있습니다:

다운로드한 뒤 두 경우로 나뉘며, 기준은 파일 하나입니다 —
받은 저장소 최상위의 .claude/hooks/session-start.sh 입니다.

  · 이 파일이 있는 저장소가 있으면  --install 로 실행합니다. 이후는 그 저장소가 진행합니다
  · 어디에도 없으면      다운로드만 하고 끝냅니다

설정 저장소가 무엇인지는 「설정 저장소 안내」에 있습니다. 만드는 일은 AI 가 합니다 —
설치를 마친 뒤 「설정 저장소 만들자」라고 말하시면 됩니다.
'@
$cfgTip = @'
선택한 모델의 홈에 규범 · 룰 · 스킬을 설치합니다. 「설치할 도구」에서 선택한 것만 켜집니다.
설정 저장소를 입력하면 내 것이, 입력하지 않으면 제작자의 것이 설치됩니다 — 입력했다면 설치 마지막에
그 저장소의 deploy 가 선택한 모델의 홈에 그 저장소의 것을 설치합니다. 끈 모델에는 어느 쪽도
설치되지 않습니다.
'@
foreach ($t in @(@{ El = $tRepo; Text = $tipText }, @{ El = (Get-El 'RepoWhat'); Text = $tipText }, @{ El = (Get-El 'RepoNote'); Text = $tipText },
                 @{ El = (Get-El 'CfgLabel'); Text = $cfgTip }, @{ El = $lSrc; Text = $cfgTip })) {
  $t.El.ToolTip = $t.Text
  [Windows.Controls.ToolTipService]::SetShowDuration($t.El, 30000)   # 긴 글이라 오래 띄운다
  [Windows.Controls.ToolTipService]::SetShowOnDisabled($t.El, $true)
}

# ── 링크 — 파일 · 폴더 · 페이지를 연다 ───────────────────────────────────────────
# 링크 글은 「무엇이 있는 데인가」만 든다 — 「열기」 · 「위치」를 안 붙인다. 없으면 무엇이 어디에 없는지를 경로까지 대고 말한다 —
#   눌렀는데 아무 일도 안 나면 사람은 「내 컴퓨터가 이상한가」에서 멈춘다.
# `Open-Thing <경로> <무엇 — 이름만, 토씨 없이> [-Folder] [-Page] [-Fragment <자리>]` — 폴더는 탐색기로, 페이지(`.html`)는 기본
#   브라우저(`Open-InBrowser` — `-Fragment` 를 주면 그 자리로)로, 나머지는 그 파일의 기본 프로그램으로 연다. 없거나 못 열면 그 말을
#   경로와 함께 한다. 내는 것 없음.
function Open-Thing([string]$Path, [string]$What, [switch]$Folder, [switch]$Page, [string]$Fragment) {
  if (-not (Test-Path -LiteralPath $Path)) {
    [void][Windows.MessageBox]::Show($F, "$What — 이 폴더에 없습니다" + [Environment]::NewLine + $Path, $AppName, 'OK', 'Warning')
    return
  }
  try {
    if ($Folder) { Start-Process -FilePath 'explorer.exe' -ArgumentList ('"' + $Path + '"') | Out-Null }
    elseif ($Page -and (Get-Command Open-InBrowser -ErrorAction SilentlyContinue)) { Open-InBrowser $Path $Fragment }
    else { Start-Process -FilePath $Path | Out-Null }
  } catch {
    [void][Windows.MessageBox]::Show($F, "$What — 못 열었습니다: $($_.Exception.Message)" + [Environment]::NewLine + $Path,
      $AppName, 'OK', 'Warning')
  }
}

# 「알아보기」 — 누르기 전에 읽을 것(소개 영상 · 제공기능 · 설치흐름 · 바뀐 것). 스위치 없이 놓이는 것(사내 문서 · 씨앗)일수록 누르기 전에 말한다 — 그 말은 「제공기능」
#   페이지가 든다(결정 0091). 무엇이 어디에 놓이나의 진본은 install.ps1 「공용 자산」 걸음과 `INSTALLED.md` 라 목록을 여기 옮기지 않는다.
# 소개 영상 — 같은 안내 페이지를 맨 위 두 영상이 이어서 도는 주소(`#play`)로 연다. 영상은 짐에 없고 그 페이지가 깃허브에 올린 파일을 튼다 —
#   주소를 이 창에 또 적지 않는다.
# 남기는 이름 — `$ReleaseList`(「변경 내역」 링크를 누를 때 읽는다)
function Connect-Links {
(Get-El 'LnkVideo').Add_Click({ Open-Thing (Join-Path $Here 'features.html') '안내 페이지(features.html)' -Page -Fragment 'play' })
(Get-El 'LnkFeat').Add_Click({ Open-Thing (Join-Path $Here 'features.html') '안내 페이지(features.html)' -Page })
# 설치 흐름 그림 — 같은 폴더의 `install-flow.svg`(README 가 든 그 그림).
(Get-El 'LnkFlow').Add_Click({ Open-Thing (Join-Path $Here 'install-flow.svg') '설치 흐름 그림(install-flow.svg)' })
# 「변경 내역」 — 판을 다 든 릴리스 목록을 연다. 주소는 값 파일의 `#update-repo` 에서 짓고, 그 줄이 없으면 링크를 잠그고 까닭을 단다.
$ReleaseList = if ($UpdateRepo) { "https://github.com/$UpdateRepo/releases" } else { $null }
$lnkNews = Get-El 'LnkNews'
if ($ReleaseList) {
  $lnkNews.Add_Click({
    try { Start-Process -FilePath $ReleaseList | Out-Null }
    catch {
      [void][Windows.MessageBox]::Show($F, "릴리스 목록을 못 열었습니다 — $($_.Exception.Message)", $AppName, 'OK', 'Warning')
    }
  })
} else {
  $lnkNews.IsEnabled = $false
  $lnkNews.ToolTip = '설치 패키지의 설정 파일에 #update-repo 가 없어 열 수 없습니다'
}

# 「저장소 폴더」 — 경로를 글자로 띄우지 않고 눌러서 열어 보여 준다. 경로는 사람마다 길이가 달라 한 줄을 넘고, `~` · `<>` 같은 기호는
#   받는 사람이 제 PC 의 어디인지 못 읽는다. 「설치 위치」라 적지 않는다 — 여기는 저장소를 받는 폴더고, 설치가 짐을 푸는 곳
#   (`%LOCALAPPDATA%\Claude Code Setup\<판>`)은 딴 데다.
# 자리를 모르면(몸통이 `config-repo-root` 를 못 내준 판) 누를 데가 없으니 글이 자리를 말하고 링크를 잠근다.
$lnkRepo = Get-El 'LnkRepo'
if ($RepoRoot) {
  $lnkRepo.Add_Click({
    # 아직 없는 것이 정상이다(저장소를 한 번도 안 받은 PC) — 여기서 만들지 않고(설치가 제 때 만든다) 그 말을 경로와 함께 한다.
    if (Test-Path -LiteralPath $RepoRoot) { Open-Thing $RepoRoot '저장소 폴더' -Folder }
    else {
      [void][Windows.MessageBox]::Show($F, '아직 없습니다 — 주소를 입력하고 설치하면 이 위치에 만들어집니다.' + [Environment]::NewLine + $RepoRoot,
        $AppName, 'OK', 'Information')
    }
  })
} else {
  $lnkRepo.IsEnabled = $false
  $lnkRepo.ToolTip = '내 폴더 아래 repos 에 다운로드합니다'
}
# 안내 한 장 — `config-repo-howto.html` 은 이 스크립트와 같은 폴더에 같이 온다.
(Get-El 'LnkHowto').Add_Click({ Open-Thing (Join-Path $Here 'config-repo-howto.html') '설정 저장소 안내(config-repo-howto.html)' })
# 출처 줄 끝의 「?」 — 곁의 `INSTALLED.md` 를 연다. 그 글의 「설치 창의 칸 › 제작자 칸」이 이 칸을 든다. 파일 하나라 그 절로 바로
#   뛰지는 못해 절 이름은 툴팁이 말한다.
$lnkCfgDoc = Get-El 'LnkCfgDoc'
$lnkCfgDoc.ToolTip = 'INSTALLED.md 를 엽니다 — 「설치 창의 칸 › 제작자 칸」'
$lnkCfgDoc.Add_Click({ Open-Thing (Join-Path $Here 'INSTALLED.md') '설치 안내(INSTALLED.md)' })

# ── 기록 폴더로 가는 문 — 왼쪽 띠 아래 ──────────────────────────────────────────
# 창을 닫은 뒤에 물어볼 거리가 남을 때의 문이다 — 기록은 회차마다 파일로 남는데(`Save-RunLog`), `%LOCALAPPDATA%` 를 손으로
#   칠 줄 모르는 사람도 화면에서 닿게 한다. 폴더만 열지 않고 가장 최근 파일(쓴 시각)을 집어 준다 — 열어 놓고 고르게 하면 지난
#   기록을 보고 말한다. 없으면 그 말을 한다(설치를 한 번도 안 돌린 PC 에서는 폴더가 없는 것이 정상이다).
(Get-El 'LnkLog').Add_Click({
  if (Test-Path -LiteralPath $LogDir) {
    # ⚠ **`/select,` 뒤에 빈칸을 두지 않는다** — explorer 는 그 꼴 그대로를 본다.
    $latest = Get-ChildItem -LiteralPath $LogDir -Filter 'install-*.log' -File -ErrorAction SilentlyContinue |
              Sort-Object LastWriteTime -Descending | Select-Object -First 1
    $argv = if ($latest) { '/select,"' + $latest.FullName + '"' } else { '"' + $LogDir + '"' }
    try { Start-Process -FilePath 'explorer.exe' -ArgumentList $argv | Out-Null }
    catch {
      [void][Windows.MessageBox]::Show($F, "기록 폴더를 못 열었습니다 — $($_.Exception.Message)" + [Environment]::NewLine + $LogDir,
        $AppName, 'OK', 'Warning')
    }
  } else {
    [void][Windows.MessageBox]::Show($F, '아직 기록이 없습니다 — 설치를 한 번 실행하면 이 폴더에 남습니다.' + [Environment]::NewLine + $LogDir,
      $AppName, 'OK', 'Information')
  }
})
}
. Connect-Links

# ── 쪽 — 오른쪽에 무엇이 서나 ───────────────────────────────────────────────────
$bar = Get-El 'Bar'
$runTitle = Get-El 'RunTitle'
$bGo = Get-El 'BGo'
Add-FormFace $bGo
$bClose = Get-El 'BClose'
$NavNames = 'NavHome', 'NavTools', 'NavRepo', 'NavAdv'
$script:view = 'form'; $script:nav = 'NavHome'
# `Show-View <쪽>` — `form`(고르는 쪽) · `run`(설치하는 중) · `done`(끝난 뒤) · `remove`(걷어내기). 왼쪽 띠는 고르는 쪽과 걷어내기에서 목차,
#   도는 동안과 끝난 뒤에는 차례다. 아래 띠의 단추도 쪽을 따른다. 내는 것 없음.
function Show-View([string]$View) {
  $script:view = $View
  $live = $View -in 'run', 'done'
  # 걷어내기가 돈 창은 목차로 안 돌아간다(`Complete-Run`)
  Set-Shown (-not $live -and -not $script:gone) 'Nav'
  Set-Shown ($live -or $script:gone) 'Stages'; Set-Shown $live 'RunCard'
  Set-Shown ($View -eq 'form') 'Form'
  Set-Shown ($View -eq 'run') 'Running'
  Set-Shown ($View -eq 'done') 'Done'; Set-Shown (($View -eq 'done' -and -not $script:gone) -or ($View -eq 'form' -and $script:ended)) 'BBack'
  (Get-El 'BBack').Content = $(if ($View -eq 'form') { '방금 결과 보기' } else { '설정으로 돌아가기' })
  Set-Shown ($View -eq 'remove') 'RemovePage', 'BRemove', 'BKeep'
  Set-Shown ($View -in 'form', 'done' -and -not $script:gone) 'BGo'
  Set-Shown ($View -ne 'remove') 'BClose'
  (Get-El 'LnkRemove').IsEnabled = $View -ne 'run'
  $bGo.Content = $(if ($View -eq 'done' -and -not $script:runKind) { '다시 설치' } else { '설치 시작' })
  # 다 됐거나 걷어내기 · 바꾸기를 한 판은 닫는 것이 다음 일이고, 그 밖에는 설치가 할 일이다 — 진한 단추와 Enter 가 같은 단추를 가리킨다.
  $closeFirst = $View -eq 'done' -and ($script:wellDone -or $script:runKind -or $script:reopen)
  $bGo.Style = $F.FindResource($(if ($closeFirst) { 'Secondary' } else { 'Primary' }))
  $bClose.Style = $F.FindResource($(if ($closeFirst) { 'Primary' } else { 'Secondary' }))
  $bGo.IsDefault = -not $closeFirst; $bClose.IsDefault = $closeFirst
  if ($View -eq 'remove') { foreach ($n in $NavNames) { Set-Box (Get-El $n) $false } } else { Set-Box (Get-El $script:nav) $true }
  if ($View -ne 'form') { $bGo.Opacity = 1; Set-Status '' }
  (Get-El 'Scroll').ScrollToTop()
}
# 목차 — 누른 칸의 쪽을 연다. 방향키로 옮기면 옮긴 칸이 곧 열린다(Tab 으로 들어온 것만으로는 안 바뀐다).
function Open-Nav([string]$Name) {
  $script:nav = $Name
  Set-Box (Get-El $Name) $true
  if ($script:view -ne 'form') { Show-View 'form'; Sync-Home } else { (Get-El 'Scroll').ScrollToTop() }
}
foreach ($n in $NavNames) {
  $r = Get-El $n
  Add-Hand $r { param($sender) if ($sender.IsChecked) { Open-Nav $sender.Name } }
  $r.Add_GotKeyboardFocus({ param($sender, $e) if ($e.OldFocus -is [Windows.Controls.RadioButton]) { Open-Nav $sender.Name } })
}

# `Set-Status <글> [색]` — 아래 띠의 상태 줄. 두 줄까지 서고 더 긴 글은 줄임표로 끊기며 전문은 풍선말이 든다 — 알림이 창을 안 늘린다.
$statusText = Get-El 'StatusText'
function Set-Status([string]$Text, [string]$Tone = 'Muted') {
  Set-Words $statusText $Text $Tone
  $statusText.FontWeight = $(if ($Tone -eq 'Bad') { 'Bold' } else { 'Normal' })
  $statusText.ToolTip = $(if ($Text) { $Text } else { $null })
}
# 주소 가리기 `Hide-Address` — 자동 업데이트의 진행 창과 한 벌이다(설치기가 거기에도 끼운다).
. (Join-Path $Here 'install/ui/hide-address.ps1')
# ── 자리를 못 정한 판 — 설치를 안 받는다 ─────────────────────────────────────────
# 몸통이 자리를 못 정했으면(`site|error|까닭`) · 몸통에 못 물었으면 그 까닭을 빨갛게 띄우고 [설치 시작]을 잠근다 — 그대로 누르면 몸통도
#   같은 까닭으로 멈추고, 창이 한 갈래를 골라 넘기면 사내 PC 의 회사 연결을 걷거나 닿지 않는 주소를 심는다(PAISetup #46).
if (-not $Site) {
  $siteErr = "네트워크 환경(사내 · 사외)을 판단하지 못해 설치할 수 없습니다. 설치 파일(Setup.exe)을 새로 받아 다시 실행하세요. 이유: $(Hide-Address $SiteWhy)" +
             ' · 설정 파일을 직접 만들었다면 #site-probe = 호스트:포트 줄을 넣으세요.'
  $bGo.Enabled = $false
}

# ── 첫 쪽 — 무엇으로 쓰나 · 무엇이 설치되나 · 무엇이 빠졌나 ──────────────────────────────
# 고른 것의 진본은 도구 칸(`$cApps`) 하나다. 두 길의 켬 · 왼쪽 띠의 작은 글 · 설치될 것의 줄은 다 거기서 난다 — 「설치할 도구」에서 하나씩
#   골라도 첫 쪽과 늘 맞는다.
$wayKey = Get-El 'WayKey'; $wayFree = Get-El 'WayFree'
Add-FormFace $wayKey; Add-FormFace $wayFree
# 길을 끌 때 켜져 있던 도구 — 다시 켜면 그대로 돌아온다
$WayKept = @{}
# `Get-WayBoxes <회사 키 쪽인가>` → 그 길의 도구 칸들
function Get-WayBoxes([bool]$ByKey) { @($cApps | Where-Object { [bool]$GatewayProducts[[string]$_.Tag] -eq $ByKey }) }
# `Set-Way <회사 키 쪽인가> <켬>` — 길 하나를 켜고 끈다. 켜면 끌 때 켜져 있던 도구, 없으면 몸통의 기본 도구(기본이 하나도 없는 길은 다)를
#   켠다. 이 자리에서 안 내놓는 제품은 끌 때 안 건드린다 — 고른 기록을 사람이 여기서 못 바꾸는 것은 도구 칸과 같다.
function Set-Way([bool]$ByKey, [bool]$On) {
  $boxes = Get-WayBoxes $ByKey
  if ($On) {
    $want = @($WayKept[$ByKey] | Where-Object { $_ })
    $fresh = -not $want.Count -and -not $PersonalFor -and -not $WithPersonalConfig   # 껐다 켠 길과 깃발로 정한 판은 규범을 받을 모델을 되돌리지 않는다
    if (-not $want.Count) { $want = @($Choices | Where-Object { $_.On } | ForEach-Object { $_.Key }) }
    $wake = @($boxes | Where-Object { $want -contains [string]$_.Tag })
    if (-not $wake.Count) { $wake = @($boxes | Where-Object { -not $NotHere[[string]$_.Tag] }) }
    foreach ($b in $wake) { if (-not $b.Checked) { Set-Box $b $true; if ($fresh) { Reset-PersonalWant ([string]$b.Tag) } } }
  } else {
    $WayKept[$ByKey] = @($boxes | Where-Object { $_.Checked } | ForEach-Object { [string]$_.Tag })
    foreach ($b in $boxes) { if (-not $NotHere[[string]$b.Tag]) { Set-Box $b $false } }
  }
  Sync-Picks
}
Add-Hand $wayKey { Set-Way $true $wayKey.Checked }
Add-Hand $wayFree { Set-Way $false $wayFree.Checked }
if ($Ways) {
  Set-Shown $true 'Ways'; Set-Shown $false 'KeyRow'
  # 키 칸은 「API 키로 쓰기」 안에 산다 — 둘 다 켠 사람이 Copilot 도 키가 든다고 읽지 않게
  $keyPart = Get-El 'KeyPart'; (Get-El 'KeyRow').Child = $null; (Get-El 'KeySlot').Child = $keyPart
  Set-Words 'WayKeyTools' (@($keyList | ForEach-Object { $_.Label }) -join ' · ')
  Set-Words 'WayKeySay' "P-GPT 앱에서 받은 키로 $(if (@($keyList | Where-Object { $VsCodeProducts[$_.Key] }).Count) { 'VS Code 에서 ' })씁니다"
  Set-Words 'WayFreeTools' (@($freeList | ForEach-Object { $_.Label }) -join ' · ')
  Set-Words 'WayFreeSay' '회사 계정으로 씁니다. 키가 필요 없습니다'
  Set-Words 'WayFreeNeed' '넣을 것이 없습니다. 설치하는 동안 회사 계정(EP아이디_PFM) 로그인 창이 열립니다. 이미 로그인하셨으면 건너뜁니다.'
}
# 로그오프하면 비워지는 PC 는 늘 첫 설치로 열리고, 저장소 주소를 설치할 때마다 넣는다 — 쪽을 안 옮기고 넣게 저장소 칸이 첫 쪽에도 선다
Set-Shown ([bool]$Site -and $FreshHome) 'FreshRow'
if (-not $Site) { Set-Shown $false 'KeyRow' }   # 설치를 못 하는 판에 키를 넣으라고 하지 않는다

# 설치될 것의 한 줄 — 그림 글자 · 글 · 고치러 가는 링크(칸 이름)
function Add-PlanRow([string]$Glyph, [string]$Text, [string]$Link, [string]$Nav) {
  $dock = New-Object Windows.Controls.DockPanel; $dock.Margin = '0,6'
  if ($Link) {
    $l = New-Object Windows.Controls.Button; $l.Style = $F.FindResource('Link'); $l.Content = $Link; $l.Tag = $null; $l.VerticalAlignment = 'Center'; $l.Margin = '12,0,0,0'
    $l.Uid = $Nav
    $l.Add_Click({ param($sender) Open-Nav $sender.Uid; [void](Get-El $sender.Uid).Focus() })
    [Windows.Controls.DockPanel]::SetDock($l, 'Right'); [void]$dock.Children.Add($l)
  }
  $g = New-Object Windows.Controls.TextBlock; $g.Style = $F.FindResource('Glyph'); $g.Text = $Glyph; $g.Foreground = $Brush.Ok; $g.Margin = '2,0,12,0'
  $t = New-Object Windows.Controls.TextBlock; $t.Style = $F.FindResource('Body'); Set-Words $t $Text
  [void]$dock.Children.Add($g); [void]$dock.Children.Add($t); [void](Get-El 'PlanRows').Children.Add($dock)
}
# 이 PC 에 지난번 고른 것이 있나 — 창을 띄운 채 한 판을 마쳐도 참이 된다
$script:chosenBefore = $null -ne $Saved.Pick
$script:lastPick = $null   # 지난번에 고른 도구 — 첫 쪽을 처음 그릴 때와 이 창에서 설치를 마친 뒤 다시 적는다
# `Get-HomePick` → 지금 고른 것 `@{ On = 켠 제품의 열쇠들; Mark = 지난번과 견줄 표지(다 꺼도 빈 글자가 아니다); Labels = 그 글자들; ByKey · ByFree = 두 길이 켜졌나; Repo = 저장소 이름; Block = 못 누르는 까닭 }`.
#   첫 쪽을 그리는 아래 손들이 함께 읽는다. 이 자리에서 안 내놓는 제품은 안 센다.
function Get-HomePick {
  $on = @($cApps | Where-Object { $_.Checked -and -not $NotHere[[string]$_.Tag] } | ForEach-Object { [string]$_.Tag })
  @{ On = $on; Mark = "=$($on -join ',')"
     Labels = @($Choices | Where-Object { $on -contains $_.Key } | ForEach-Object { $_.Label })
     ByKey = [bool]@($on | Where-Object { $GatewayProducts[$_] }).Count
     ByFree = [bool]@($on | Where-Object { -not $GatewayProducts[$_] }).Count
     Repo = Get-RepoName $tRepo.Text
     Block = Get-StartBlock '' $(if ($offsite) { '' } elseif ($tUrl) { $tUrl.Text.Trim() } else { $urlPreset }) $(if ($tKey) { $tKey.Text.Trim() } else { '' }) '' }
}
# 왼쪽 띠 — 목차 칸마다의 작은 글과 풍선말
function Show-NavNotes($Pick) {
  $none = if ($script:chosenBefore) { '고른 도구 없음' } else { '아직 고르지 않음' }
  (Get-El 'NavHome').Tag = if ($Ways) { if ($Pick.On.Count) { @($(if ($Pick.ByKey) { 'API 키' }), $(if ($Pick.ByFree) { 'Copilot' }) | Where-Object { $_ }) -join ' · ' } else { $none } } elseif ($offsite) { '내 계정' } else { $null }
  $short = $Pick.Labels -join ' · '
  $navTools = Get-El 'NavTools'
  $navTools.Tag = if (-not $short) { $none } elseif ($Pick.Labels.Count -gt 2) { "도구 $($Pick.Labels.Count)개" } else { $short }
  $navTools.ToolTip = $(if ($short) { $short } else { $null })
  $navRepo = Get-El 'NavRepo'
  $navRepo.Tag = if ($Pick.Repo) { $Pick.Repo } elseif ($FreshHome) { '넣지 않음' } else { '비워 두셔도 됩니다' }
  $navRepo.ToolTip = $(if ($Pick.Repo) { $Pick.Repo } else { $null })
}
# 큰 글 — 무엇을 하면 되나
function Show-Guide($Pick) {
  $block = $Pick.Block
  if (-not $Site) { Set-Words 'Guide' '지금은 설치할 수 없습니다'; Set-Words 'Lead' $siteErr 'Bad' }
  elseif ($script:chosenBefore -and $script:lastPick -and $script:lastPick -ne $Pick.Mark) {
    Set-Words 'Guide' '고르신 대로 설치합니다'; Set-Words 'Lead' $(if ($block) { "$($block.Short)." } else { '지난번과 다르게 고르셨습니다. [설치 시작]을 누르시면 그대로 맞춥니다.' })
  }
  elseif ($script:chosenBefore) {
    Set-Words 'Guide' '지난번에 고르신 그대로입니다'
    Set-Words 'Lead' $(if ($block.At -in 'key', 'url') { "$(if ($block.At -eq 'url') { '회사 주소' } else { 'API 키' })만 넣으시면 최신으로 맞출 수 있습니다. 쓰시는 것이 바뀌었으면 고쳐 주세요." } else { '[설치 시작]을 누르시면 최신으로 맞춥니다. 쓰시는 것이 바뀌었으면 고쳐 주세요.' })
  }
  elseif ($Ways) { Set-Words 'Guide' '회사에서 무엇으로 쓰시나요?'; Set-Words 'Lead' '하나만 쓰셔도, 둘 다 쓰셔도 됩니다. 쓰시는 것을 모두 켜 주세요.' }
  else {
    Set-Words 'Guide' $(if ($block.At -eq 'url') { '회사 주소만 넣으면 설치할 수 있습니다' } elseif ($block) { 'API 키만 넣으면 설치할 수 있습니다' } else { '바로 설치할 수 있습니다' })
    Set-Words 'Lead' 'Claude 같은 AI 도구와, 그 도구에 필요한 프로그램을 한 번에 설치합니다.'
  }
}
# 설치하면 어떻게 되나 — 고르기 전에는 조용히 기다린다
function Show-Plan($Pick) {
  $wait = $Pick.Block.At -eq 'way'
  Set-Shown $wait 'PlanWait'; Set-Shown ([bool]$Site -and -not $wait) 'PlanHead', 'PlanRows'
  (Get-El 'PlanRows').Children.Clear()
  $code = $cVsc -and $cVsc.Checked
  $labels = $Pick.Labels
  $josa = if ($labels.Count -and $labels[-1] -match 'Copilot$') { '을' } else { '를' }
  Add-PlanRow ([string][char]0xE71D) $(if ($labels.Count) { "$($labels -join ' · ') $josa 설치합니다.$(if ($code) { ' VS Code 도 함께 설치합니다.' })" } elseif ($code) { 'AI 도구 없이 VS Code 와 필요한 프로그램만 설치합니다.' } else { 'AI 도구 없이 필요한 프로그램만 설치합니다.' }) '도구 고르기' 'NavTools'
  if ($offsite -and $Pick.On -contains 'claude') { Add-PlanRow ([string][char]0xE77B) '설치하는 동안 내 Claude 계정으로 로그인하는 창이 열립니다. 이미 로그인하셨으면 건너뜁니다.' }
  if ($Pick.Repo -and -not $FreshHome) { Add-PlanRow ([string][char]0xE896) "내 저장소 $($Pick.Repo) 다운로드도 함께 합니다." '내 저장소' 'NavRepo' }
  Add-PlanRow ([string][char]0xE895) $(if ($cAuto.Checked) { '날마다 저절로 최신 버전으로 맞춥니다.' } else { '자동으로 업데이트하지 않습니다. 최신으로 맞추시려면 이 창을 다시 여세요.' }) '자세히 설정' 'NavAdv'
  if (-not $cUpg.Checked) { Add-PlanRow ([string][char]0xE72E) '이미 설치된 프로그램은 지금 버전 그대로 둡니다.' '자세히 설정' 'NavAdv' }
}
# 아래 띠 — 빠진 것을 단추 곁에서 말한다. 단추는 흐리게 서되 눌린다(누르면 그 칸이 붉어진다).
function Show-StartBar($Block) {
  $bGo.Opacity = $(if ($Block) { 0.45 } else { 1 })
  if ($Site) { Set-Status $(if ($Block) { $Block.Short } else { '' }) }
}
# 첫 쪽 · 왼쪽 띠의 작은 글 · 아래 띠를 지금 고른 것에 맞춘다. 받는 것 없음 · 내는 것 없음.
function Sync-Home {
  if ($script:view -ne 'form') { return }
  Clear-Block
  Update-AdvSummary
  $pick = Get-HomePick
  if ($script:chosenBefore -and -not $script:lastPick) { $script:lastPick = $pick.Mark }
  if ($Ways) { Set-Box $wayKey $pick.ByKey; Set-Box $wayFree $pick.ByFree }
  Show-NavNotes $pick
  Show-Guide $pick
  Show-Plan $pick
  Show-StartBar $pick.Block
}

# ── 돌리는 자 ───────────────────────────────────────────────────────────────────
# 몸통의 출력을 파일로 받고 타이머가 그 파일을 **따라 읽는다.** 타이머는 창의 디스패처가 돌리므로 `ShowDialog()` 안에서도
#   산다. 읽는 쪽은 파일을 열어 둔 채 `ReadLine()` 이 null 을 낼 때까지 읽고 다음 틱에 잇는다 — 자식이 쓰는 중인 파일이라
#   공유 열기다(`Open-Tail`).
# ⚠ **`Register-ObjectEvent -Action` 을 안 쓴다.** 그 블록은 파워셸이 한가할 때만 도는데, 창이 떠 있는 동안 런스페이스는
#   `ShowDialog()` 를 실행 중이라 **창이 닫힐 때까지 핸들러가 한 번도 안 불린다** — 기록 칸이 비고, `[n/N]` 을 못 봐 막대 구간이
#   0/0 이고, 심장박동(`segHi > segLo`)도 안 선다.
# 첫 `[n/N]` 앞의 준비 몫(막대 0–이 값). 걸음들은 이 값부터 100 까지를 나눠 갖는다 — 두 구간이 겹치면 준비가 길어진 판(winget
#   되살리기 · 판 대조)에서 막대가 준비 끝까지 올랐다가 첫 걸음 줄에서 0 으로 돌아간다.
$PrepShare = 8
# 끝 확인의 몫 — 걸음을 다 마쳐도 확인이 몇 분 돌아, 다 찬 막대 앞에서 기다리게 하지 않는다
$VerifyShare = 8
# 회차를 넘어 남는 것 — 도는 몸통 · 끝난 화면이 있나 · 걷어낸 창인가 · 게이트웨이가 안 받아 준 키(몸통은 새로 심은 키만 물어, 같은 키로 다시 돈 판은 창이 기억한다)
$script:proc = $null; $script:ended = $false; $script:gone = $false; $script:badKey = $null
# `Reset-RunState <묶음> <키>` — 한 회차가 쌓는 것을 비운다. 지난 회차의 글(마무리 문장 · 남은 것)이 이번 화면에 서면 방금 한 일과 다른 말이 된다.
#   막대의 구간은 준비 몫으로 연다 — 첫 `[n/N]` 앞에도 할 일이 있고(winget 되살리기), 구간이 비면 조용한 동안 막대가 0 에 박힌다.
function Reset-RunState([string]$Only, [string]$Key) {
  $script:runKind = $Only; $script:runKey = $Key
  $script:runNoun = if ($Only -eq 'uninstall') { '걷어내기' } elseif ($Only) { '바꾸기' } else { '설치' }   # 「… 완료 · …를 완료하지 못했습니다」 글이 쓴다
  $script:segLo = 0; $script:segHi = $PrepShare; $script:idle = 0   # 막대가 지금 미는 구간 · 조용한 틱 수
  $script:step = ''; $script:topic = ''; $script:last = ''          # 몇째 걸음 · 마지막 머리 · 항목 줄(흐름 줄은 그 뒤에 붙는다) · 화면에 설 마지막 말
  $script:done = ''; $script:sw = $null                             # 몸통의 마무리 문장 · 흐른 시간
  $script:stageKeys = @($RunStages[$(if ($Only) { $Only } else { 'all' })] | Where-Object { $_ }); $script:stageAt = 0; $script:stageEnd = ''   # 왼쪽 띠의 차례(`Show-Stages`)
  $script:logins = @(); $script:next = @(); $script:left = @(); $script:side = @(); $script:inNext = $false; $script:inLeft = $false; $script:inSide = $false   # 열린 로그인 창의 할 말 · 다음에 할 일 · 다 못 한 것 · 못 깐 부가 기능
  $script:bang = ''; $script:bangs = @(); $script:verified = $false; $script:wellDone = $false; $script:reopen = $false
  $script:firstSetup = $false                                       # 몸통이 「처음 셋팅」을 권했나
  $script:runLog = ''; $script:runEnd = '창을 닫아 멈춤'             # 이 판의 기록 파일 · 어떻게 끝났나(몸통이 끝까지 가면 종료 코드로 바뀐다)
}
Reset-RunState

# 기록 칸에 한 줄 — 늘 끝으로 내린다(WPF 글 칸은 스스로 안 내린다).
function Add-Log([string]$line) {
  $log.AppendText($line + "`r`n")
  $log.ScrollToEnd()
}

# 이번에 고른 제품이 사내 회사 키를 쓰나 — 받는 것 없음(`$cApps` · `$GatewayProducts` 를 읽는다) · 내는 것 참 · 거짓. 몸통이
#   `product-gateway|` 줄을 하나도 안 냈거나 제품 칸이 없으면 참이다 — 모르는 판은 키를 요구한다.
function Test-KeyNeeded {
  if (-not $GatewayProducts.Count -or -not $cApps.Count) { return $true }
  return [bool]@($cApps | Where-Object { $_.Checked -and $GatewayProducts[[string]$_.Tag] -and -not $NotHere[[string]$_.Tag] }).Count
}

# `Get-StartBlock <묶음> <주소> <키> <저장소>` → 지금 못 누르는 까닭 하나(`@{ At = 칸; Short = 단추 곁의 말; Say = 그 칸 아래의 말 }`) · 없으면 `$null`.
#   [설치 시작] · [바꾸기]와 첫 쪽의 「무엇이 빠졌나」가 같은 자를 쓴다. `At` 은 way(두 길) · key · url · repo 다.
# ⚠ **비어 있는 것은 안 막는다** — 사외는 둘 다 비우는 것이 맞는 답이다. 막는 것은 **반만 넣은 것** 하나다: 한쪽만 있으면 게이트웨이가 안
#   서는데 화면은 멀쩡해 보인다. 주소만 있고 키 칸이 빈 것은 이 PC 에 맡겨 둔 회사 키(`$KeySaved`)가 있으면 반이 아니다 — 몸통이 그 키를
#   풀어 심는다. 회사 키를 쓰는 제품을 하나도 안 고른 판도 반이 아니다 — 몸통이 그 판에서는 키를 안 묻는다(`Test-KeyNeeded`).
# 바꾸기는 바꿀 값이 있어야 한다 — 빈 칸으로 누르면 몸통이 있던 값을 그대로 다시 심어 아무것도 안 바뀐다.
# 두 길을 묻는 첫 설치에 아무 도구도 안 고른 것은 아직 답하지 않은 것이다. 고른 기록이 있는 PC 에서 다 끈 것은 사람의 뜻이라 받는다.
function Get-StartBlock([string]$Only, [string]$Url, [string]$Key, [string]$Repo) {
  if ($Only -eq 'key' -and -not $Key) { return @{ At = 'key'; Short = 'API 키를 넣어 주세요'; Say = '바꿀 API 키를 입력하세요.' } }
  if ($Only -eq 'repo' -and -not $Repo) { return @{ At = 'repo'; Short = '저장소 주소를 넣어 주세요'; Say = '받을 저장소 주소를 입력하세요.' } }
  if (-not $Only -and $Ways -and -not $script:chosenBefore -and -not @($cApps | Where-Object { $_.Checked -and -not $NotHere[[string]$_.Tag] }).Count) {
    return @{ At = 'way'; Short = '쓰시는 것을 골라 주세요'; Say = '' }
  }
  if ($Only -in 'repo', 'uninstall' -or $offsite) { return $null }
  if ($Url -and -not $Key -and -not $KeySaved -and (Test-KeyNeeded)) {
    $kl = if ($Ways) { '' } else { Get-KeylessLabels }
    return @{ At = 'key'; Short = 'API 키를 넣어 주세요'
              Say = $(if ($urlPreset) { 'API 키를 입력하세요. 키가 없으면 연결할 수 없습니다.' + $(if ($kl) { " 키 없이 설치하려면 $kl 만 고르세요." }) } else { '주소와 API 키는 둘 다 입력하거나 둘 다 비워 두세요.' }) }
  }
  # 주소 없는 짐에서 회사 키를 쓰는 도구를 하나도 안 골랐으면 이 PC 에 있던 키는 안 넘긴다(`Start-Run`) — 쓸 도구가 없는 키 때문에 주소를 묻지 않는다.
  if ($Key -and -not $Url -and ($Only -or (Test-KeyNeeded))) { return @{ At = 'url'; Short = '회사 주소를 넣어 주세요'; Say = '주소와 API 키는 둘 다 입력하거나 둘 다 비워 두세요.' } }
  return $null
}
# `Show-Block <까닭>` — 그 칸이 선 쪽을 열고 칸을 붉게 한 뒤 손을 보낸다. 상자를 띄우지 않는다 — 고칠 자리에서 말한다. 칸을 고치면 풀린다(`Clear-Block`).
$repoNote = Get-El 'RepoNote'; $repoNoteText = $repoNote.Text
$script:blocked = $false
function Show-Block($Block) {
  Open-Nav $(if ($Block.At -eq 'repo') { 'NavRepo' } else { 'NavHome' })
  $script:blocked = $true
  Set-Status "$($Block.Short)" 'Bad'
  switch ($Block.At) {
    'way'  { foreach ($n in 'WayKeyCard', 'WayFreeCard') { (Get-El $n).BorderBrush = $Brush.Bad }; [void]$wayKey.Focus() }
    'key'  { (Get-El 'KeyBox').Tag = 'bad'; Set-Words $keyHint $Block.Say 'Bad'; [void](Get-El 'KeyBox').Focus() }
    'url'  { (Get-El 'GwBox').Tag = 'bad'; Set-Words $keyHint $Block.Say 'Bad'; [void](Get-El 'GwBox').Focus() }
    'repo' { $tRepo.Tag = 'bad'; Set-Words $repoNote $Block.Say 'Bad'; [void]$tRepo.Focus() }
  }
}
function Clear-Block {
  if (-not $script:blocked) { return }
  $script:blocked = $false
  foreach ($n in 'WayKeyCard', 'WayFreeCard') { (Get-El $n).ClearValue([Windows.Controls.Border]::BorderBrushProperty) }
  foreach ($n in 'KeyBox', 'GwBox', 'RepoBox') { (Get-El $n).Tag = $null }
  Set-Words $keyHint $keyHintText 'Muted'
  $repoNote.Text = $repoNoteText; $repoNote.Foreground = $Brush.Muted
}
if ($tKey) {
  $tKey.Add_PasswordChanged({
    if (-not $tKey.Text -and $defaultKey -and -not $KeySaved) { $script:keyHintText = 'P-GPT 앱에서 받은 키를 붙여 넣으세요.'; Set-Words $keyHint $keyHintText 'Muted' }
    Sync-Home
  })
}
if ($tUrl) { $tUrl.Add_TextChanged({ Sync-Home }) }

# `Start-Run [묶음]` — 몸통을 띄운다. 묶음을 안 주면 설치 전체([설치 시작])이고, `key` · `repo` 는 그 칸 곁 [바꾸기]다(몸통의 `-Only` ·
#   어느 걸음이 도는지는 몸통의 `$OnlyBundles` 가 든다). 내는 것 없음 — 막으면 그 칸에서 까닭을 말하고 안 띄운다.
# 바꾸기는 그 칸의 값과 자리만 넘긴다 — 제품 · 제작자 칸 · 자동 실행 같은 고른 것은 몸통이 지난번 기록으로 채운다. 넘기면 묶음 밖 걸음이
#   안 도는데 기록만 새 선택으로 바뀌어, 깔지 않은 것이 깔린 것으로 남는다. 키 바꾸기는 저장소 줄을, 저장소 바꾸기는 키 줄을 안 넘긴다 —
#   안 넘긴 저장소는 기록이 채우고, 키는 그 묶음이 안 읽는다.
#   `uninstall` 은 「걷어내기」다 — 걷어내기 쪽에서 고른 물어서 걷는 열쇠(`$RemoveKeys`)를 `-Remove` 로 넘기고, 칸의 값은 안 넘긴다. 자리를 못
#   정한 판도 받는다(몸통이 재지 않고 사외로 본다).
function Start-Run([string]$Only, [string[]]$RemoveKeys = @()) {
  # 자리를 못 정한 판은 안 받는다 — 단추는 이미 잠겼고(위 「자리를 못 정한 판」), 여기는 그 잠금이 풀린 자리의 마지막 울타리다.
  if (-not $Site -and $Only -ne 'uninstall') { return }
  $url = if ($offsite) { '' } elseif ($tUrl) { $tUrl.Text.Trim() } else { $urlPreset }
  $key = if ($tKey) { $tKey.Text.Trim() } else { '' }
  $repo = $tRepo.Text.Trim()
  # 쓸 도구도 주소도 없는 키는 안 넘긴다 — 짝인 판정이 `Get-StartBlock` 에 있다
  if ($key -and -not $url -and -not $Only -and -not (Test-KeyNeeded)) { $key = '' }
  $block = Get-StartBlock $Only $url $key $repo
  if ($block) { Show-Block $block; return }
  # 도는 동안 고르는 칸들은 접고 「설치하는 중」 쪽이 앞에 선다 — 접힌 칸은 못 만지므로 따로 잠그지 않는다.
  Reset-RunState $Only $key
  Hide-Ask
  $bGo.Enabled = $false
  $log.Clear(); $logFold.IsChecked = $false; $bar.Value = 0
  Set-Words $runTitle $(if ($Only -eq 'uninstall') { '걷어내는 중' } elseif ($Only) { '바꾸는 중' } else { '설치하는 중' }) 'Ink'
  Show-View 'run'
  try { Show-Progress; Show-Stages } catch { Add-Log "! 진행 화면을 그리지 못함 — $($_.Exception.Message)" }
  $script:sw = [Diagnostics.Stopwatch]::StartNew()

  # 값은 임시 파일로 건넨다(`-EnvFile`) — 몸통이 값을 받는 길을 하나로 둔다. 화면용 통로를 따로 내면 두 갈래가 서로 다른
  #   코드를 탄다. 키가 들어 있어 끝나면 지운다(타이머 · 창 닫기).
  $script:tmpEnv = [IO.Path]::Combine([IO.Path]::GetTempPath(), "claude-setup-$PID.env")
  $lines = New-Object System.Collections.Generic.List[string]
  # 넘기는 것은 이 회차에 사람이 넣은 것과 화면이 잰 것뿐이다 — 주소 · 키 · 저장소 주소 · 자리(`#site`). 짐의 값 줄과 지시는 몸통이
  #   제 짐(이 폴더의 `install.env`)에서 읽어 옮기지 않는다 — 화면으로 깐 사람과 `install.ps1` 을 직접 돌린 사람이 같은 짐의 값으로
  #   선다(파일 머리 「여기에는 설치 로직이 없다」 · 몸통 머리 「짐의 사실을 읽는 값 파일」).
  # 빈 값은 안 적는다 — 줄이 없는 것이 「안 넣었다」다. 저장소 칸을 비운 것은 몸통이 「저장소 없음」으로 기록한다(`-Pick` 을 준 판).
  if ($Only -notin 'repo', 'uninstall') {
    if ($url) { $lines.Add("ANTHROPIC_BASE_URL=$url") }
    if ($key) { $lines.Add("ANTHROPIC_AUTH_TOKEN=$key") }
  }
  if ($repo -and $Only -notin 'key', 'uninstall') { $lines.Add("#config-repo = $repo") }
  # ⚠ **이 창이 칸을 지은 자리를 몸통에 넘긴다(`#site`).** 몸통은 다시 재고, 이 값과 다르면 아무것도 안 심고 「창을 연 뒤 자리가
  #   바뀌었다」로 멈춘다 — 창을 연 뒤 망이 바뀌면(무선 전환 · 회사망 재인증) 여기서 받은 키를 몸통이 버리거나 사외 칸이 안 받은
  #   주소 없이 게이트웨이를 써, **둘 다 초록으로 끝나기 때문이다.**
  if ($Site) { $lines.Add('#site = ' + $Site) }
  Set-Content -LiteralPath $script:tmpEnv -Value $lines -Encoding UTF8

  $argv = @('-NoProfile','-ExecutionPolicy','Bypass','-File', $Engine, '-Yes',
            '-EnvFile', $script:tmpEnv)
  if ($Only) {
    $argv += @('-Only', $Only)
    if ($RemoveKeys.Count) { $argv += @('-Remove', ($RemoveKeys -join ',')) }
  } else {
  # `-NoDevTools` 는 화면에 칸이 없다 — Claude Code 를 깔러 온 사람에게 git · python · gh 는 옵션이 아니다. 이 껍데기를
  #   `-NoDevTools` 로 부른 사람의 뜻과, 지난번 기록의 끔(`$Saved.NoDevTools`)을 그대로 넘긴다 — 안 넘기면 바탕화면 아이콘처럼
  #   깃발 없이 띄운 창이 git · gh 를 깔고 그 기록을 지운다. 되돌리는 길은 이 껍데기를 `-DevTools` 로 부르는 것이다(`Setup.exe -DevTools`)
  #   — 그 판은 기록의 끔을 안 넘긴다.
  if ($DevTools) { $argv += '-DevTools' }
  elseif ($NoDevTools -or $Saved.NoDevTools) { $argv += '-NoDevTools' }
  # 제작자 칸 — 산 칸 가운데 고른 것만. 하나도 없으면 안 넘긴다(`-ChoicesFull` 을 준 판에서 몸통은 안 준 것을 「없음」으로 읽는다)
  $persPicked = @($cPers | Where-Object { $_.Checked -and (Test-PersonalBoxLive $_) } | ForEach-Object { $_.Tag.Key })
  if ($persPicked.Count) { $argv += @('-PersonalFor', ($persPicked -join ',')) }
  if (-not $cUpg.Checked) { $argv += '-NoUpgrade' }
  if ($cAuto.Checked)     { $argv += '-AutoRun' }
  else                    { $argv += '-NoAutoRun' }
  # ⚠ **하나도 안 골라도 인자를 준다 — `-Pick none`.** 안 주면 몸통이 「이번 판은 고른 것을 안 넘겼다」로 읽어 지난 기록이나 표의
  #   기본값으로 **사람이 방금 다 끈 것을 되살린다** — 빈 값과 부재는 다른 명제다. 빈 글자로 넘기지 않는다 — 파워셸 5.1 의 `-File` 은
  #   빈 인자를 떨궈 「Missing an argument for parameter 'Pick'」으로 몸통이 안 뜬다. `none` 은 몸통의 `$ChoiceNone` 이다.
  # `-ChoicesFull` — 이 판은 칸에서 고른 것을 다 넘긴다. 안 주면 몸통이 안 넘긴 것(켠 VS Code · 끈 제작자 칸 · 비운 저장소)을 지난
  #   기록으로 채운다. 제품 칸이 선 판에서만 준다 — 몸통이 기록을 못 내준 판(제품 칸이 없다)은 칸이 기록이 아닌 기본값이라 기록과 합친다.
  if ($cApps.Count) {
    $picked = @($cApps | Where-Object { $_.Checked } | ForEach-Object { [string]$_.Tag })
    $argv += @('-Pick', $(if ($picked.Count) { $picked -join ',' } else { 'none' }), '-ChoicesFull')
  }
  # VS Code — 잠근 칸(사내에서 확장 제품을 골랐다)은 칸이 아니라 사람의 값(`$VscWant`)을 넘긴다 — 사람이 끈 기록이 있을 때만 끔이다.
  #   몸통은 그 판이면 칸과 상관없이 깔고 넘긴 값을 기록에 둔다 — 사외로 나가거나 확장 제품을 다 끄면 그 값이 다시 선다.
  if ($cVsc -and $(if (Test-VsCodeNeeded) { $script:VscWant -eq $false } else { -not $cVsc.Checked })) { $argv += '-NoVsCode' }
  }

  # 싸는 규칙은 위 `Quote-Argv` 하나다 — 되띄우기 자리와 같은 자를 쓴다.
  $argLine = Quote-Argv $argv

  $base = [IO.Path]::Combine([IO.Path]::GetTempPath(), "claude-setup-$PID")
  $script:outFile = "$base.out"; $script:errFile = "$base.err"
  $script:rdOut = $null; $script:rdErr = $null

  # 나가는 것과 오류는 두 파일로 받고 타이머가 둘 다 읽는다 — `Save-RunLog` 는 둘 사이에 경계를 박는다.
  # 무엇을 돌리는지 먼저 찍는다 — 자식이 한 줄도 안 뱉는 판에서 「멈췄나 안 떴나」를 가를 자리가 된다.
  Add-Log "실행: $argLine"
  Add-Log ''

  # ⚠ **`Start-Process -PassThru` 로 띄우지 않는다.** `-Wait` 없이 받은 그 객체는 자식이 끝나도 `ExitCode` 가 0 이 아니라
  #   **없다**(null) — 아래 `$rc -eq 0` 이 성공한 설치에서도 거짓이 되어 창이 「끝내지 못했습니다 (코드 )」로 끝난다. `-Wait` 는
  #   메시지 루프를 세우므로 화면은 못 건다.
  # 그래서 `Diagnostics.Process` 를 직접 띄운다 — 핸들을 쥐어 종료코드를 든다. 그 객체는 파일로 못 돌리므로(파이프만 준다)
  #   `cmd /c` 를 한 겹 두고 리다이렉트를 cmd 에 시킨다 — OS 가 돌려 `Write-Host` 줄까지 파일에 담기고, cmd 는 자식의 종료코드를
  #   그대로 물려준다. `CreateNoWindow` 라 창은 새로 안 뜬다.
  # ⚠ **표준입력까지 준다 — `0<NUL`.** `CreateNoWindow` 로 띄운 자식은 콘솔이 없고 나가는 것만 `1>` · `2>` 로 돌렸으므로
  #   표준입력이 빈 손잡이가 된다. 그것이 사슬을 타고 끝까지 내려가 자식을 다시 띄우는 자리에서 진다 — `python -m venv` 가 pip 을
  #   깔 때 `[WinError 6]` 으로 지고, 설치는 그것을 안은 채 초록으로 끝난다. NUL 은 성한 손잡이라 복제가 선다. 훅도 제 자리에서
  #   같은 것을 막는다 — 여기는 파이썬 밖의 자식까지 같이 구한다.
  try {
    $psExe   = (Get-Process -Id $PID).Path
    $cmdLine = '/d /s /c ""' + $psExe + '" ' + $argLine +
               ' 0<NUL 1>"' + $script:outFile + '" 2>"' + $script:errFile + '""'
    $psi = New-Object Diagnostics.ProcessStartInfo
    $psi.FileName        = (Join-Path $env:SystemRoot 'System32\cmd.exe')
    $psi.Arguments       = $cmdLine
    $psi.UseShellExecute = $false
    $psi.CreateNoWindow  = $true
    $script:proc = [Diagnostics.Process]::Start($psi)
  } catch {
    # 예외를 삼키지 않고 말한다 — 삼키면 창이 「시작합니다」에서 굳고 아무도 까닭을 모른다.
    Add-Log "! 실행하지 못함 — $($_.Exception.Message)"
    $script:stageEnd = 'stopped'
    Show-Finish '실행하지 못했습니다' "$($script:runNoun)를 시작하지 못했습니다. 아래 기록에 까닭이 있습니다." @() '[설정으로 돌아가기]를 누르고 다시 해 보세요. 그래도 안 되면 설치 파일(Setup.exe)을 새로 받아 다시 실행하세요.' 'Bad'
    $logFold.IsChecked = $true
    Close-RunFiles
    Save-WindowFault "$($script:runNoun)를 시작하지 못함 — $($_.Exception.Message)"
    Show-Ask $WindowLog
    return
  }

  # 기록은 이 창의 「설치하는 중」 칸이 든다 — 몸통은 콘솔 없이 돌고(`CreateNoWindow`), 같은 캡처를 따로 흘리는 창을 더 띄우지
  #   않는다. 끝난 뒤의 기록은 「설치기록」이 집어 준다(결정 0167).
  $timer.Start()
}

$bGo.Add_Click({ Start-Run '' })

# ── [바꾸기] — 키 칸 · 저장소 칸 곁 ───────────────────────────────────────────────
# 지난 설치 기록이 있을 때만 켠다 — 몸통의 바꾸기는 그 기록 위에서만 돌고(없으면 멈춘다), 기록이 없는 PC 는 설치 전체가 선 적이 없다.
# 키 단추는 키 칸과 같이 사외에서 꺼진다. 저장소 단추는 칸이 비면 꺼진다 — 빈 주소로 받을 저장소가 없다(저장소를 빼는 것은 설치 전체의 몫).
# 바꾸기는 그 칸의 값만 쓴다 — 다른 칸에서 바꾼 것은 [설치 시작]이 든다. 툴팁이 그 말을 한다.
$bKeySwap = Get-El 'BKeySwap'; Add-FormFace $bKeySwap
$bRepoSwap = Get-El 'BRepoSwap'; Add-FormFace $bRepoSwap
$script:swapReady = [bool]($Site -and $Recorded.Count)
$swapNoRecord = '설치를 한 번 마친 뒤에 쓸 수 있습니다'
# 이 창에서 설치 전체를 마치면 그 기록이 서므로 그때 켠다(`Show-RunResult`).
# 두 길을 묻는 첫 설치에서는 아예 접는다 — 아직 바꿀 것이 없고, 좁은 칸에서 키 칸의 자리를 먹는다.
function Update-KeySwap {
  Set-Shown ($script:swapReady -or -not $Ways) 'BKeySwap'
  $bKeySwap.Enabled = $script:swapReady -and -not $offsite
  $bKeySwap.ToolTip = if ($offsite) { '사외에서는 키를 쓰지 않습니다' } elseif (-not $script:swapReady) { $swapNoRecord } else {
    '이 키만 다시 넣습니다 — 키와 값 · 사내 연결 · Claude 홈 설정 단계만 실행합니다 (다른 칸의 변경은 [설치 시작]으로)' }
}
Update-KeySwap
function Update-RepoSwap {
  $bRepoSwap.Enabled = $script:swapReady -and [bool]$tRepo.Text.Trim()
  $bRepoSwap.ToolTip = if (-not $script:swapReady) { $swapNoRecord } elseif (-not $tRepo.Text.Trim()) { '저장소 주소를 입력하면 쓸 수 있습니다' } else {
    '이 주소에서만 다시 받습니다 — 설정 저장소 단계만 실행합니다 (주소가 바뀌었으면 옛 폴더는 옆으로 옮겨 둡니다)' }
}
Update-RepoSwap
$tRepo.Add_TextChanged({ Update-RepoSwap })
$bKeySwap.Add_Click({ Start-Run 'key' })
$bRepoSwap.Add_Click({ Start-Run 'repo' })

# ── 걷어내기 — 무엇을 걷나 보고 고르는 쪽이 먼저다 ──────────────────────────────────────────────
# 무엇을 걷고 · 묻고 · 남기나는 몸통의 걷어내기 표가 든다 — 창은 `-Only uninstall -Preview` 의 줄(`remove|always|…` · `remove|ask|열쇠|…` ·
#   `remove|keep|…`)로 칸을 짓기만 한다. 물어서 걷는 칸은 꺼진 채로 뜬다 — 프로그램은 설치 전부터 쓰던 것일 수 있고 기록은 사람의 자료다.
# 도는 중에는 안 받는다 — 두 몸통이 한 홈을 같이 고치게 된다(몸통의 빗장이 기다리게 하지만 창이 막는 편이 덜 헷갈린다).
# `Read-UninstallPlan` — 몸통의 미리 보기 줄을 읽어 `@{ Always = @(@(이름, 무엇)…); Ask = @(@(열쇠, 이름, 무엇)…); Keep = @(@(이름, 까닭)…) }`
#   로 낸다. 몸통을 못 부르면 셋 다 빈다.
function Read-UninstallPlan {
  $raw = @()
  try { $raw = @(& (Get-Process -Id $PID).Path -NoProfile -ExecutionPolicy Bypass -File $Engine -Only uninstall -Preview) } catch { }
  $plan = @{ Always = @(); Ask = @(); Keep = @() }
  # ⚠ 칸 이름을 `$f` 로 두지 않는다 — 파워셸 이름은 대소문자를 안 가려 창(`$F`)을 가린다.
  foreach ($ln in $raw) {
    $cols = "$ln".Split('|')
    if ($cols.Count -ge 4 -and $cols[0] -ceq 'remove' -and $cols[1] -ceq 'always') { $plan.Always += ,@($cols[2], $cols[3]) }
    elseif ($cols.Count -ge 5 -and $cols[0] -ceq 'remove' -and $cols[1] -ceq 'ask') { $plan.Ask += ,@($cols[2], $cols[3], $cols[4]) }
    elseif ($cols.Count -ge 4 -and $cols[0] -ceq 'remove' -and $cols[1] -ceq 'keep') { $plan.Keep += ,@($cols[2], $cols[3]) }
  }
  $plan
}

# `Open-RemovePage` — 걷어내기 쪽을 연다. 차례는 사람이 판단하는 차례다 — 무엇을 골라서 지우나(고르는 칸 — 유일하게 손댈 자리) → 무엇이 늘
#   지워지나 · 무엇이 남나(접힌 채 개수 · 펼치면 무엇이 드나). [걷어내기]는 Enter 에 안 묶고 손은 [취소]에 둔다 — 되돌릴 수 없는 단추가 기본이면
#   손버릇에 눌린다. 목록을 못 받았으면 상자로 말하고 안 연다.
function Open-RemovePage {
  if ($script:view -ne 'remove') { $script:removeFrom = $script:view }   # 취소하면 열기 전 화면으로 돌아간다 — 끝난 화면이면 그 결과로
  $F.Cursor = [Windows.Input.Cursors]::Wait
  try { $plan = Read-UninstallPlan } finally { $F.Cursor = $null }
  if (-not $plan.Always.Count) {
    [void][Windows.MessageBox]::Show($F, '설치기에서 걷어낼 목록을 받지 못했습니다 — 설치 파일(Setup.exe)을 새로 받아 다시 실행하세요.', $AppName, 'OK', 'Warning')
    return
  }
  $askRows = Get-El 'AskRows'; $askRows.Children.Clear()
  foreach ($p in @(@($plan.Always, 'Always'), @($plan.Keep, 'Keep'))) {
    $rows = Get-El "$($p[1])Rows"; $rows.Children.Clear(); (Get-El "$($p[1])Fold").IsChecked = $false
    (Get-El "$($p[1])Count").Text = "$(@($p[0]).Count)개"
    Set-Words "$($p[1])Names" (@($p[0] | ForEach-Object { $_[0] }) -join ' · ')
    foreach ($it in $p[0]) {
      $h = New-Object Windows.Controls.TextBlock; $h.TextWrapping = 'Wrap'; Set-Words $h $it[0]
      $d = New-Object Windows.Controls.TextBlock; $d.Style = $F.FindResource('Note'); $d.Margin = '0,1,0,8'; Set-Words $d $it[1]
      [void]$rows.Children.Add($h); [void]$rows.Children.Add($d)
    }
  }
  # 고르는 칸 — 첫 줄은 이름, 둘째 줄은 왜 묻나(몸통 표의 「무엇 — 까닭」 가운데 첫 ` — ` 뒤). 무엇이 드나는 풍선말이 든다
  foreach ($q in $plan.Ask) {
    $what, $why = "$($q[2])" -split ' — ', 2
    $c = New-Object Windows.Controls.CheckBox; $c.Tag = $q[0]; $c.Margin = '0,3,14,3'; $c.ToolTip = $what
    $sp = New-Object Windows.Controls.StackPanel
    $h = New-Object Windows.Controls.TextBlock; $h.TextWrapping = 'Wrap'; Set-Words $h $q[1]; [void]$sp.Children.Add($h)
    $d = New-Object Windows.Controls.TextBlock; $d.Style = $F.FindResource('Note'); $d.FontSize = 11.5; $d.LineHeight = 16; Set-Words $d $(if ($why) { $why } else { $what }); [void]$sp.Children.Add($d)
    $c.Content = $sp; [Windows.Automation.AutomationProperties]::SetName($c, $q[1])
    Add-Hand $c { Update-RemoveTally }
    [void]$askRows.Children.Add($c)
  }
  Show-View 'remove'; Update-RemoveTally
  [void](Get-El 'BKeep').Focus()
}
function Get-RemoveKeys { @((Get-El 'AskRows').Children | Where-Object { $_.IsChecked } | ForEach-Object { [string]$_.Tag }) }
# 아래 띠는 누르면 무엇이 일어나나를 한 줄로 든다 — 고를 때마다 바뀐다
function Update-RemoveTally {
  $n = @(Get-RemoveKeys).Count
  Set-Status $(if ($n) { "항상 지우는 것과 고른 ${n}개를 지웁니다" } else { '항상 지우는 것만 지웁니다' })
}
(Get-El 'LnkRemove').Add_Click({
  if ($script:proc -and -not $script:proc.HasExited) { return }
  Open-RemovePage
})
(Get-El 'BRemove').Add_Click({ Start-Run 'uninstall' @(Get-RemoveKeys) })
function Close-RemovePage { if ($script:removeFrom -eq 'done') { Show-View 'done'; [void]$bClose.Focus() } else { Open-Nav 'NavHome'; [void](Get-El 'NavHome').Focus() } }
(Get-El 'BKeep').Add_Click({ Close-RemovePage })
# 걷어내기 쪽의 Esc 는 취소다 — `IsCancel` 단추는 창째 닫으므로 글쇠로 받는다
$F.Add_PreviewKeyDown({ param($sender, $e) if ($e.Key -eq 'Escape' -and $script:view -eq 'remove') { $e.Handled = $true; Close-RemovePage } })
# 끝난 화면과 고르는 화면을 오간다 — 고르러 간 사람이 방금 결과(남은 것 · 다음에 할 일)를 잃지 않게 돌아오는 단추도 그 자리에 선다
(Get-El 'BBack').Add_Click({
  if ($script:view -eq 'form') { Show-View 'done'; [void](Get-El 'BBack').Focus(); return }
  Open-Nav 'NavHome'; [void]$bGo.Focus()
  # 받아 주지 않은 키가 그대로 있으면 그 칸부터 보인다. 막지는 않는다 — 게이트웨이가 틀렸을 수도 있다.
  if ((Test-KeyRefused) -and $tKey.Text.Trim() -ceq $script:badKey) { Show-Block @{ At = 'key'; Short = 'API 키를 확인해 주세요'; Say = '회사 게이트웨이가 이 키를 받아 주지 않았습니다. 새 키를 넣어 주세요.' } }
})

# ── 몸통이 찍은 한 줄을 읽는 자 ────────────────────────────────────────────────
# 줄 꼴은 몸통이 사람에게 찍는 그대로다 — `[n/N] 이름` 은 걸음 구간 · `=== 검증` 은 확인 구간 · `── 다음에 할 일` 아래의 `  n. 할 일 — 덧말` 은 마친 화면의
#   할 일 · `완료하지 못함` 아래의 `  - 이름 (까닭)` 과 검증의 `  [X]` · `  [?]` 는 남은 것 · `=== 끝 === <문장>` 은 마무리 문장이다. 나머지는 구간 안의 낱줄이다.
# `Enter-Step <몇째> <모두> <이름>` — 걸음 머리줄. 막대의 구간 · 걸음 글 · 왼쪽 띠를 그 걸음으로 옮긴다.
# 걸음 안에서도 막대가 올라간다 — 머리줄에서만 옮기면 제일 오래 걸리는 첫 걸음 내내 0% 다. 걸음의 시작과 끝을 잡아 두고 낱줄마다 끝을
#   향해 조금씩 민다(`Push-Bar`).
function Enter-Step([int]$No, [int]$All, [string]$Name) {
  $span = 100 - $PrepShare - $VerifyShare
  $script:segLo = [int]($PrepShare + ($No - 1) * $span / $All)
  $script:segHi = [int]($PrepShare + $No * $span / $All)
  # 막대는 뒤로 안 간다 — 구간을 고쳐도 머리줄 하나가 막대를 끌어내리지 못하게 둔다.
  $bar.Value = [Math]::Max($bar.Value, $script:segLo)
  $script:step = "${All}단계 중 ${No}단계 · $Name"; $script:last = ''; $script:topic = ''; $script:bang = ''
  Set-StageAt $StepStage[$Name]
}
# `Enter-Verify` — 검증 머리줄. 걸음이 다 지났다 — 열린 로그인 창의 알림도 여기까지다(몸통이 결과를 그 앞에서 잰다).
function Enter-Verify {
  $script:segLo = 100 - $VerifyShare; $script:segHi = 100
  $bar.Value = [Math]::Max($bar.Value, $script:segLo)
  $script:step = '설치된 것을 하나씩 확인하는 중'; $script:last = ''; $script:topic = ''
  $script:verified = $true; $script:logins = @()
  Set-StageAt 'verify'
}
# `Enter-List <머리줄>` — 뒤에 오는 줄을 어느 목록(다음에 할 일 · 못 깐 부가 기능 · 다 못 한 것)으로 모을지 정한다
function Enter-List([string]$Head) {
  if ($Head -match '^── 다음에 할 일') { $script:inNext = $true; $script:next = @() }
  elseif ($Head -match '^빠졌거나 확인하지 못한 부가 기능') { $script:inSide = $true; $script:side = @() }
  else {
    # 걷어내기는 이 목록을 두 번 찍고 뒤엣것이 앞엣것을 다 든다 — 새 머리줄이 서면 앞 목록의 줄은 버린다
    $script:inLeft = $true; $script:left = @($script:left | Where-Object { $_.Checked })
  }
}
# `Enter-End <마무리 문장>` — 끝 줄. 목록을 닫고 문장을 남긴다. 문장은 몸통의 것을 그대로 쓴다 — 몸통이 갈래마다 다른 말을 한다(창을 띄웠나 · 떠 있어서
#   안 띄웠나 · 못 찾았나 · 안 띄우기로 했나). 사본을 두면 갈래가 늘 때 한쪽만 낡고, 낡은 줄은 멀쩡한 설치를 딴 데로 보낸다.
function Enter-End([string]$Say) { $script:done = $Say; $script:inNext = $false; $script:inLeft = $false; $script:inSide = $false }
# `Read-ListLine <줄>` — 다음에 할 일과 다 못 한 것을 모은다
function Read-ListLine([string]$Line) {
  # 목록은 머리줄 바로 아래 이어진 줄까지다 — 그 뒤의 다른 안내도 `  - ` 로 줄을 세운다(옛 훅이 남은 저장소)
  if ($Line -notmatch '^  - ') { $script:inLeft = $false; $script:inSide = $false }
  if ($script:inNext -and $Line -match '^  \d+\. (.+)$') { $script:next += $Matches[1] }
  elseif ($script:inSide -and $Line -match '^  - (.+)$') { $script:side += $Matches[1] }
  elseif ($script:inLeft -and $Line -match '^  - (.+)$') { Add-Left $Matches[1] 'bad' }
  elseif ($Line -match '^  \[X\] (.+)$') { Add-Left $Matches[1] 'bad' $true }
  elseif ($Line -match '^  \[\?\] (.+)$') { Add-Left $Matches[1] 'ask' $true }
}
# `Read-LoginLine <줄>` — 열린 로그인 창의 할 말을 세우고 걷는다
function Read-LoginLine([string]$Line) {
  if ($Line -match '^\s*로그인 창을 열었습니다 — (.+)$') {
    # 기다리는 한도가 적힌 알림(`최대 N초`)은 그때까지만 선다. 나머지는 확인을 시작할 때까지다(`Enter-Verify`).
    $what = $Matches[1] -replace '\s*· 설치는 계속 진행됩니다.*$', ''
    $script:logins += ,@{ Say = "$($what -replace '\s*\(최대 \d+초\)\s*$', '')."; Until = $(if ($what -match '최대 (\d+)초') { (Get-Date).AddSeconds([int]$Matches[1]) } else { [DateTime]::MaxValue }) }
  }
  # 한도가 있는 알림(GitHub 코드 창)은 결과 줄이 오면 걷는다 — 그 창은 이미 없다
  elseif ($Line -match '^\s*(! )?(앞서 연 로그인 창에서 )?로그인(되지 않음| 완료$)') { $script:logins = @($script:logins | Where-Object { $_.Until -eq [DateTime]::MaxValue }) }
}
# `Read-FaultLine <줄>` — 끝난 화면이 까닭으로 쓸 `!` 줄을 모은다
function Read-FaultLine([string]$Line) {
  if ($Line -match '^\s*! (.+)$') { $script:bang = $Matches[1].Trim(); $script:bangs += $script:bang }
}
# `Read-KeyVerdict <줄>` — 게이트웨이가 이 회차의 키를 받아 줬나를 적어 둔다
function Read-KeyVerdict([string]$Line) {
  if ($Line -match '^\s*! 회사 키 — 게이트웨이가 이 키를 받아 주지 않음') { $script:badKey = $script:runKey }
  elseif ($Line -match '^\s*\[O\] 회사 키 — 게이트웨이가 받아 줌') { $script:badKey = $null }
}
# `Push-Bar` — 낱줄 하나만큼 막대를 민다. 구간 끝의 한 칸 앞까지만이다 — 끝을 미리 채우면 다음 칸이 뒤로 가는 꼴이 된다.
function Push-Bar {
  if ($script:segHi -gt $script:segLo -and $bar.Value -lt ($script:segHi - 1)) {
    $stepBy = [Math]::Max(1, [int](($script:segHi - $script:segLo) / 6))
    $bar.Value = [Math]::Min($script:segHi - 1, $bar.Value + $stepBy)
  }
}
# `Set-LastSaid <줄>` — 「지금 하는 일」에 설 말. 막대만 움직이면 무슨 일인지는 여전히 모른다. 앞 공백이 셋 이상인 줄은 흐름 줄(자식이 낸 줄 ·
#   받는 진행 · 세부 줄)이라 주제를 갈지 않고 그 뒤에 붙인다 — 「설치 성공」만 떠 어느 프로그램인지 잃지 않게. 붙일 때 주제는 끝의
#   괄호 곁말을 떼고 40자에서 자른다. 들여쓰기 꼴은 몸통의 `Show-ChildLine` 머리말이 든다.
function Set-LastSaid([string]$Line) {
  if ($Line -match '^\s{3,}\S' -and $script:topic) {
    $head = $script:topic -replace '\s*\([^()]*\)\s*$', ''
    if ($head.Length -gt 40) { $head = $head.Substring(0, 40) + '…' }
    $script:last = "$head — $($Line.Trim())"
  }
  else { $script:topic = $Line.Trim(); $script:last = $script:topic }
}
# `Step-Line <줄>` — 한 줄을 기록 칸에 옮기고, 줄 꼴에 맞는 손에 건넨다. 내는 것 없음.
function Step-Line([string]$raw) {
  Add-Log $raw
  $line = Hide-Address $raw   # 원문은 기록 칸만 든다 — 아래에서 쌓는 글은 다 화면에 선다
  if ($line -match '^\[(\d+)/(\d+)\]\s*(.*)$') { Enter-Step $Matches[1] $Matches[2] $Matches[3].Trim() }
  elseif ($line -match '^=== 검증') { Enter-Verify }
  elseif ($line -match '^\s*처음 셋팅 — ') { $script:firstSetup = $true }
  elseif ($line -match '^=== 끝 ===\s*(.+)$') { Enter-End $Matches[1].Trim() }
  elseif ($line -match '^(── 다음에 할 일|빠졌거나 확인하지 못한 부가 기능|완료하지 못함|걷어내기를 다 마치지 못함)') { Enter-List $line }
  else {
    Read-ListLine $line; Read-LoginLine $line; Read-FaultLine $line; Read-KeyVerdict $line
    if ($line.Trim()) { Push-Bar; Set-LastSaid $line }
  }
}
# `Add-Left <이름 (까닭) · 이름 — 까닭> <bad · ask> <검증이 낸 줄인가>` — 다 못 한 것 하나를 모은다. 같은 사고를 검증의 `[X]` 와 요약의 `  - ` 줄이 저마다
#   댄다 — 요약의 줄은 이름이 같거나(`Git (winget 없음)` · `ANTHROPIC_AUTH_TOKEN 설정`) 괄호 안 첫 이름이 같으면(`VS Code 확장 (Codex 확장)` · `CLI (Codex CLI — 승인 없음)`) 그
#   검증 줄의 까닭으로 붙고, 짝이 없으면 제 줄로 선다. 요약의 줄끼리는 안 합친다 — 앞 이름이 같아도 다른 사고다.
function Add-Left([string]$Text, [string]$Tone, [bool]$Checked) {
  $name = $Text.Trim(); $why = ''
  # 까닭은 끝까지 이어지는 괄호 하나이거나 첫 ` — ` 뒤다. 괄호 안에도 ` — ` 이 들어, 글 끝에서 닫히는 괄호를 먼저 본다.
  $open = $name.IndexOf(' ('); $dash = $name.IndexOf(' — '); $depth = 0; $shut = -1
  if ($open -gt 0 -and ($dash -lt 0 -or $open -lt $dash)) {
    for ($i = $open + 1; $i -lt $name.Length -and $shut -lt 0; $i++) {
      if ($name[$i] -eq '(') { $depth++ } elseif ($name[$i] -eq ')') { $depth--; if (-not $depth) { $shut = $i } }
    }
  }
  if ($shut -gt 0 -and $shut -eq $name.Length - 1) { $why = $name.Substring($open + 2, $shut - $open - 2); $name = $name.Substring(0, $open) }
  elseif ($dash -gt 0) { $why = $name.Substring($dash + 3); $name = $name.Substring(0, $dash) }
  $item, $itemWhy = $why -split ' — ', 2
  $same = @($script:left | Where-Object { $_.Checked -and $_.Name -eq $(if ($Checked) { $name } else { $name -replace ' (설정|설치)$' }) })[0]
  if (-not $same -and -not $Checked -and $item) { $same = @($script:left | Where-Object { $_.Checked -and $_.Name -eq $item })[0]; if ($same) { $why = $itemWhy } }
  if (-not $same) { $script:left += ,@{ Name = $name; Why = $why; Tone = $Tone; Checked = $Checked } }
  elseif (-not $same.Why) { $same.Why = $why }
  elseif ($why -and -not $same.Why.Contains($why)) { $same.Why = "$($same.Why) · $why" }
}

# ── 도는 동안의 얼굴 ────────────────────────────────────────────────────────────
# `Set-StageAt <칸 열쇠>` — 차례를 그 칸으로 옮긴다. 뒤로는 안 간다 — 뒤 걸음과 겹쳐 돈 걸음의 줄이 늦게 와도 차례가 되돌아가지 않는다.
function Set-StageAt([string]$Key) {
  $at = [array]::IndexOf([string[]]$script:stageKeys, $Key)
  if ($at -gt $script:stageAt) { $script:stageAt = $at; Show-Stages }
}
# 왼쪽 띠의 차례 — 지난 칸은 노란 체크, 지금 칸은 노란 고리, 남은 칸은 빈 고리, 진 칸은 붉은 느낌표다. 설치 전체의 끝에는 「쓰기 시작」이 선다.
#   `$script:stageEnd` — 도는 중 '' · 다 됨 `ok` · 남은 것이 있음 `bad` · 도중에 멈춤 `stopped` · 결과를 모름 `unknown`.
function Show-Stages {
  $rail = Get-El 'Stages'; $rail.Children.Clear()
  $names = @($script:stageKeys | ForEach-Object { $k = $_; @($StageRows | Where-Object { $_.Key -eq $k } | ForEach-Object { $_.Label })[0] })
  $last = $script:runKind -eq '' -and $names.Count
  for ($i = 0; $i -lt $names.Count; $i++) {
    $how = if ($script:stageEnd -eq 'ok') { 'done' }
           elseif ($script:stageEnd -in 'bad', 'stopped' -and $i -eq $script:stageAt) { 'bad' }
           elseif ($i -lt $script:stageAt) { 'done' } elseif ($i -eq $script:stageAt -and -not $script:stageEnd) { 'now' } else { 'todo' }
    $sub = switch ($how) { 'done' { if ($script:stageEnd -in 'bad', 'stopped') { '지남' } else { '마침' } } 'now' { '하는 중' } 'bad' { if ($script:stageEnd -eq 'stopped') { '여기서 멈춤' } else { "$(@($script:left).Count)가지가 남음" } } default { '' } }
    Add-StageRow $names[$i] $sub $how ($i -eq $names.Count - 1 -and -not $last)
  }
  if ($last) { Add-StageRow '쓰기 시작' $(if ($script:stageEnd -eq 'ok') { '여기입니다' } else { '' }) $(if ($script:stageEnd -eq 'ok') { 'now' } else { 'todo' }) $true }
}
function Add-StageRow([string]$Name, [string]$Sub, [string]$How, [bool]$Last) {
  $g = New-Object Windows.Controls.Grid; $g.Height = 58
  foreach ($len in (New-Object Windows.GridLength 34), (New-Object Windows.GridLength 1, 'Star')) { $cd = New-Object Windows.Controls.ColumnDefinition; $cd.Width = $len; $g.ColumnDefinitions.Add($cd) }
  if (-not $Last) {
    $ln = New-Object Windows.Controls.Border; $ln.Width = 2; $ln.HorizontalAlignment = 'Left'; $ln.Margin = '10,22,0,0'
    $ln.Background = $(if ($How -eq 'done') { $Brush.Sun } else { $Brush.RailLine }); [void]$g.Children.Add($ln)
  }
  $b = New-Object Windows.Controls.Border; $b.Width = 22; $b.Height = 22; $b.CornerRadius = 11; $b.HorizontalAlignment = 'Left'; $b.VerticalAlignment = 'Top'
  $m = New-Object Windows.Controls.TextBlock; $m.FontFamily = 'Segoe MDL2 Assets'; $m.FontSize = 10; $m.HorizontalAlignment = 'Center'; $m.VerticalAlignment = 'Center'
  switch ($How) {
    'done' { $b.Background = $Brush.Sun; $m.Text = [string][char]0xE73E; $m.Foreground = $Brush.Ink }
    'now'  { $b.BorderBrush = $Brush.Sun; $b.BorderThickness = 3 }
    'bad'  { $b.Background = $Brush.RailBad; $m.Text = '!'; $m.FontFamily = 'Segoe UI'; $m.FontWeight = 'Bold'; $m.FontSize = 13; $m.Foreground = $Brush.White }
    default { $b.BorderBrush = $Brush.RailEdge; $b.BorderThickness = 1.5 }
  }
  $b.Child = $m; [void]$g.Children.Add($b)
  $s = New-Object Windows.Controls.StackPanel; [Windows.Controls.Grid]::SetColumn($s, 1)
  $t = New-Object Windows.Controls.TextBlock; $t.Text = $Name; $t.FontSize = 14; $t.Margin = '0,1,0,0'; $t.Foreground = $(if ($How -eq 'todo') { $Brush.RailNote } else { $Brush.White })
  if ($How -in 'now', 'bad') { $t.FontWeight = 'Bold' }
  $u = New-Object Windows.Controls.TextBlock; $u.Text = $Sub; $u.FontSize = 11.5; $u.Foreground = $Brush.RailNote; $u.TextTrimming = 'CharacterEllipsis'
  [void]$s.Children.Add($t); [void]$s.Children.Add($u); [void]$g.Children.Add($s); [void](Get-El 'Stages').Children.Add($g)
}
# 도는 동안의 글 — 지금 칸이 하는 말 · 흐른 시간 · 몇째 걸음과 마지막 줄 · 로그인 알림. 타이머가 틱마다 부른다.
$CalmText = '다른 일을 하셔도 됩니다. 로그인하거나 허용해 달라는 창이 뜨면 그때만 눌러 주세요.'
function Show-Progress {
  $key = $(if ($script:step) { @($script:stageKeys)[$script:stageAt] })
  $say = @($StageRows | Where-Object { $_.Key -eq $key } | ForEach-Object { $_.Say })[0]
  Set-Words 'State' $(if ($say) { $say } elseif ($script:step) { "$($script:runNoun)를 진행하고 있습니다" } else { '준비하고 있습니다' })
  $sec = if ($script:sw) { [int]$script:sw.Elapsed.TotalSeconds } else { 0 }
  (Get-El 'Elapsed').Text = if ($sec -ge 60) { "$([Math]::Floor($sec / 60))분 $($sec % 60)초 지남" } else { "${sec}초 지남" }
  (Get-El 'Detail').Text = @($script:step, $script:last | Where-Object { $_ }) -join ' — '
  $now = Get-Date
  $open = @($script:logins | Where-Object { $_.Until -gt $now } | ForEach-Object { $_.Say })
  Set-Shown ([bool]$open.Count) 'LoginNote'
  if ($open.Count) { Set-Words 'LoginText' (($open -join "`n") + "`n이미 마치셨으면 그대로 두시면 됩니다. 설치는 계속됩니다.") }
  # 오래 조용하면 그 사실을 말한다 — 「멈춘 것 같다」를 사람이 혼자 판정하지 않게.
  Set-Words 'Calm' $(if ($script:idle -ge 400) { '오래 걸리고 있습니다. 큰 파일을 내려받는 중일 수 있으니 창을 그대로 두세요.' } else { $CalmText })   # 400틱 ≈ 60초
}

# `Open-Tail <경로>` → 공유 열기한 UTF-8 StreamReader, 파일이 없거나 못 열면 `$null`. 자식이 **쓰는 중인** 파일을 읽으므로
#   쓰기를 막지 않게 연다.
# ⚠ **지우기까지 열어 준다(`Delete`).** 읽개가 아직 쥐고 있어도 캡처를 지우는 자리(타이머 끝 · 창 닫기)가 지지 않게 한다 — 지우기는
#   조용히 지는 자리라(`-ErrorAction SilentlyContinue`) 지면 캡처가 임시 폴더에 눌러앉는다. 이 창은 지우기 전에 늘 닫는다.
function Open-Tail([string]$Path) {
  if (-not (Test-Path -LiteralPath $Path)) { return $null }
  try {
    $fs = New-Object IO.FileStream($Path, [IO.FileMode]::Open,
            [IO.FileAccess]::Read, ([IO.FileShare]::ReadWrite -bor [IO.FileShare]::Delete))
    return New-Object IO.StreamReader($fs, [Text.Encoding]::UTF8)
  } catch { return $null }
}

# `Pump-Tail <읽개>` → 읽은 줄 수(읽개가 없으면 0). 열린 만큼 읽어 줄마다 `Step-Line` 에 넘기고, 읽을 것이 없으면 다음 틱에
#   이어 읽는다.
function Pump-Tail($Reader) {
  $n = 0
  if (-not $Reader) { return 0 }
  while ($true) {
    $line = $Reader.ReadLine()
    if ($null -eq $line) { break }
    # 한 줄을 그리다 져도 다음 줄은 읽는다 — 기록 칸에는 이미 들었다
    try { Step-Line $line } catch { }
    $n++
  }
  return $n
}

# ── 창이 닫혀도 사는 기록 ───────────────────────────────────────────────────────
# `Save-RunLog` — 몸통의 두 캡처를 지우기 **전에** `$LogDir\install-<시각>.log` 한 파일로 옮긴다(로그 폴더가 없으면 만든다). 이미 지운 뒤
#   다시 불리면 아무것도 안 쓴다. 내는 것 없음 — 화면에 뜬 줄은 창과 함께 죽으므로, 끝난 뒤 어느 걸음에서 무슨 일이 있었나를
#   물을 물건이 이것이다.
# ⚠ **키는 이 파일에 안 들어온다 — 옮기는 것은 나가는 것 · 오류 둘뿐이다.** 값을 나르는 것은 임시 env 파일 하나고, 몸통이 값을
#   찍는 자리는 이름만 든다(`Plant-Var` 는 `"  $Name — 심었다"`). 비밀 칸은 화면 갈래에서 아예 안 물어지고(`-Yes`), 콘솔 갈래에서도
#   `-AsSecureString` 이라 되울리지 않는다. 키가 든 임시 env 는 무조건 지운다.
# 못 써도 닫는 길을 막지 않는다.
# 끝 줄은 그 판이 어떻게 끝났나(`$script:runEnd`)다 — 창을 닫았다 다시 열어도 그 판이 끝까지 갔나를 안다(`Get-LastFault`). 옮긴 자리는 `$script:runLog` 다.
# 자리는 판 폴더 밖이다 — 판마다 새 폴더가 나므로(`…\Claude Code Setup\<판>\`) 그 안에 두면 다음 판이 지난 기록을 못 보고, 판
#   폴더를 지우라는 안내가 기록까지 같이 지운다.
$RunEndMark = '──────── 끝난 꼴 ────────'
function Save-RunLog {
  if (-not @($script:outFile, $script:errFile | Where-Object { $_ -and (Test-Path -LiteralPath $_) }).Count) { return }
  try {
    New-Item -ItemType Directory -Path $LogDir -Force -ErrorAction Stop | Out-Null
    # 자식이 방금까지 쥐던 파일이라 공유 열기로 읽는다(`Open-Tail`)
    $said = @(foreach ($p in $script:outFile, $script:errFile) { $r = Open-Tail $p; if ($r) { try { $r.ReadToEnd() } finally { $r.Dispose() } } else { '' } })
    $path = Join-Path $LogDir ('install-' + (Get-Date -Format 'yyyyMMdd-HHmmss') + '.log')
    Set-Content -LiteralPath $path -Value (($said -join "`r`n──────── 여기부터 오류 통로(stderr) ────────`r`n") + "`r`n$RunEndMark $($script:runEnd)`r`n") -Encoding UTF8 -NoNewline -ErrorAction Stop
    $script:runLog = $path
  } catch { }
}

# 몸통의 두 캡처를 기록으로 옮기고(`Save-RunLog`) 키가 든 임시 파일 셋(넘긴 값 · 나가는 것 · 오류)을 지운다 — 끝난 판의 타이머와 창
#   닫기가 부른다. 내는 것 없음.
# ⚠ **키가 든 임시 파일을 반드시 지운다.** 남기면 사람 임시 폴더에 평문으로 눌러앉는다.
function Close-RunFiles {
  Save-RunLog   # 지우기 전에 옮긴다 — 나가는 것·오류는 여기가 마지막 독자다 (`Save-RunLog` 머리말)
  foreach ($tmpFile in @($script:tmpEnv, $script:outFile, $script:errFile)) {
    if ($tmpFile -and (Test-Path -LiteralPath $tmpFile)) {
      Remove-Item -LiteralPath $tmpFile -Force -ErrorAction SilentlyContinue
    }
  }
}

# 끝난 몸통을 닫는다 — 남은 출력을 거두고 타이머 · 읽는 손 · 기록 · 임시 파일을 정리한다. 내는 것 — 몸통의 종료 코드(못 읽으면 `$null`).
function Close-Run {
  Start-Sleep -Milliseconds 150      # 마지막 쓰기가 파일에 닿을 틈
  Pump-Tail $script:rdOut | Out-Null
  Pump-Tail $script:rdErr | Out-Null
  $timer.Stop()
  $rc = $script:proc.ExitCode
  $script:runEnd = if ($null -eq $rc) { '종료 코드를 못 읽음' } else { "종료 코드 $rc" }
  foreach ($r in @($script:rdOut, $script:rdErr)) {
    if ($r) { try { $r.Dispose() } catch { } }
  }
  $script:rdOut = $null; $script:rdErr = $null
  Close-RunFiles
  $script:proc = $null
  if ($script:sw) { $script:sw.Stop() }
  $rc
}

# 할 일 · 남은 것의 한 줄 — 동그란 표지 · 굵은 말 · 덧말
function Add-NextRow([string]$Mark, [string]$Head, [string]$Sub, [string]$Tone = 'Ok') {
  $dock = New-Object Windows.Controls.DockPanel; $dock.Margin = '0,6'
  $b = New-Object Windows.Controls.Border; $b.Width = 28; $b.Height = 28; $b.CornerRadius = 14; $b.Margin = '0,1,14,0'; $b.VerticalAlignment = 'Top'; $b.Background = $Brush[$Tone]
  $n = New-Object Windows.Controls.TextBlock; $n.Text = $Mark; $n.Foreground = $Brush.White; $n.FontWeight = 'Bold'; $n.HorizontalAlignment = 'Center'; $n.VerticalAlignment = 'Center'; $b.Child = $n
  $s = New-Object Windows.Controls.StackPanel; $s.VerticalAlignment = 'Center'
  $h = New-Object Windows.Controls.TextBlock; $h.FontSize = 14.5; $h.FontWeight = 'Bold'; $h.TextWrapping = 'Wrap'; Set-Words $h $Head; [void]$s.Children.Add($h)
  if ($Sub) { $u = New-Object Windows.Controls.TextBlock; $u.Style = $F.FindResource('Note'); $u.FontSize = 12.5; Set-Words $u $Sub; [void]$s.Children.Add($u) }
  [void]$dock.Children.Add($b); [void]$dock.Children.Add($s); [void](Get-El 'NextRows').Children.Add($dock)
}
# `Show-Finish <제목> <첫 말> <줄들(@(표지, 말, 덧말, 색))> <끝말> <제목 색>` — 끝난 화면을 세우고 단추를 푼다. 내는 것 없음.
function Show-Finish([string]$Title, [string]$Lead, [object[]]$Rows, [string]$Tail, [string]$Tone = 'Ink') {
  Set-Words $runTitle $Title $Tone
  Set-Words 'DoneLead' $Lead
  (Get-El 'NextRows').Children.Clear()
  foreach ($r in $Rows) { Add-NextRow $r[0] $r[1] $r[2] $r[3] }
  Set-Words 'DoneTail' $Tail; Set-Shown ([bool]$Tail) 'DoneTail'
  $bGo.Enabled = [bool]$Site; $script:ended = $true
  Show-Stages; Show-View 'done'
  if (Test-KeyRefused) { [void](Get-El 'BBack').Focus() }
  elseif ($bClose.IsDefault -or -not $bGo.Enabled) { [void]$bClose.Focus() } else { [void]$bGo.Focus() }
}
# 이 창에서 돈 마지막 판의 키가 게이트웨이가 안 받아 준 키인가
function Test-KeyRefused { $null -ne $script:badKey -and $script:runKey -ceq $script:badKey -and $script:runKind -in '', 'key' }
$BadKeySay = 'API 키를 다시 넣어 주세요 — 회사 게이트웨이가 이 키를 받아 주지 않았습니다'
# `Get-NextRows` → 마친 화면의 줄들(`Show-Finish` 가 받는 꼴) — 몸통이 준 다음에 할 일. 받아 주지 않은 키가 있으면 그것이 먼저다.
function Get-NextRows {
  $next = @($script:next); $i = 0
  if ((Test-KeyRefused) -and "$next" -notmatch 'API 키를 다시 넣어') { $next = @($BadKeySay) + $next }
  foreach ($n in $next) { $i++; $head, $sub = $n -split ' — ', 2; ,@("$i", $head, $(if ($sub) { "$sub$(if ($sub -notmatch '[.?!]$') { '.' })" }), 'Ok') }
}
# `Get-SideRows` → 못 깐 부가 기능의 줄들(`Show-Finish` 가 받는 꼴) — 셋까지와 그 까닭. 없어도 고른 도구는 쓸 수 있어 완료 화면에서도 노란 표지다.
function Get-SideRows {
  $side = @($script:side)
  foreach ($l in ($side | Select-Object -First 3)) { $name, $why = $l -split ' — ', 2; ,@('!', "부가 기능 — $name", $(if ($why) { "$why$(if ($why -notmatch '[.?!]$') { '.' })" }), 'Ask') }
  if ($side.Count -gt 3) { ,@('…', "그 밖에 부가 기능 $($side.Count - 3)개가 더 있습니다", '아래 기록의 「빠졌거나 확인하지 못한 부가 기능」에 이름이 있습니다.', 'Muted') }
}
# `Set-HomeInstalled` — 설치 전체를 마친 창의 첫 쪽을 「지난번에 고른 것이 있는 PC」로 돌리고 [바꾸기]를 푼다
function Set-HomeInstalled {
  $script:chosenBefore = $true; $script:lastPick = $null; $script:swapReady = [bool]$Site; Update-KeySwap; Update-RepoSwap
}
# `Get-BangWhy <그 이름으로 난 ! 줄> <이름>` → 까닭. 줄 끝의 「마지막 출력:」은 기록에서 뒤따르는 줄들의 머리말이라 뗀다 — 화면에는 그 줄들이 없다.
function Get-BangWhy([string]$Line, [string]$Name) {
  $say = $Line -replace '[ .·—]*마지막 출력:$'
  if ($say -match ' — ') { ($say -split ' — ', 2)[1] } else { $say.Substring($Name.Length).Trim() }
}
# `Get-FaultRows` → 완료하지 못한 화면의 줄들(`Show-Finish` 가 받는 꼴) — 남은 것 넷까지와 그 까닭, 남은 것의 이름이 없으면 멈춘 까닭 한 줄.
#   까닭을 하나도 못 받았으면 빈 목록이다 — 지어 내지 않는다.
function Get-FaultRows {
  $left = @($script:left)
  $rows = @(foreach ($l in ($left | Select-Object -First 4)) { ,@($(if ($l.Tone -eq 'ask') { '?' } else { '!' }), $l.Name, $l.Why, $(if ($l.Tone -eq 'ask') { 'Ask' } else { 'Bad' })) })
  # 까닭을 안 댄 줄은 도는 동안 같은 이름으로 난 `!` 줄에서 채운다
  foreach ($r in $rows) {
    if (-not $r[2]) { $hit = @($script:bangs | Where-Object { $_ -match "^$([regex]::Escape($r[1]))(?!\w)[^—]* — (.+)$" })[-1]; if ($hit) { $r[2] = Get-BangWhy $hit $r[1] } }
  }
  if ($left.Count -gt 4) { $rows += ,@('…', "그 밖에 $($left.Count - 4)가지가 더 있습니다", '아래 기록의 [X] · [?] 줄에 이름이 있습니다.', 'Muted') }
  # 남은 것의 이름 없이 멈췄으면(빗장 · 자리 바뀜 · 준비에서 진 판) 몸통의 마지막 `!` 줄이 까닭이다.
  if (-not $left.Count -and $script:bang) { $rows = @(, @('!', $script:bang, '', 'Bad')) }
  if (Test-KeyRefused) { $head, $sub = $BadKeySay -split ' — ', 2; $rows = @(, @('!', $head, "$sub.", 'Bad')) + $rows }
  $rows
}
# ── 이 PC 의 AI 에게 맡긴다 — 완료하지 못한 화면 · 지난 설치가 끝나지 않은 첫 쪽 · 처음 셋팅을 권하는 끝난 화면 ──────────────────────
# 카드 하나(`AskCard`)가 두 자리를 오간다. 누구에게 맡기나는 사람이 고른 도구가 정하고, 그것이 지금 되나는 재서 안다(`ask-ai.ps1 -Find`) —
#   실패한 설치 뒤에는 고른 것이 안 떴거나 키가 안 받아들여졌을 수 있다. 고른 것이 로그인만 남았으면 로그인부터 하는 단추가 서고, 맡길 것이
#   없으면 단추를 안 세우고 기록을 보내는 길을 말한다.
. (Join-Path $Here 'install/ask-ai/ask-hands.ps1')
$Contact = Read-Directive $EnvPath 'contact'
$script:ask = @{ Log = ''; Key = ''; Label = ''; SignIn = $false; Home = $false; Setup = $false; Finding = $null; Head = '' }
$askTimer = New-Object Windows.Threading.DispatcherTimer
$askTimer.Interval = [TimeSpan]::FromMilliseconds(300)
$SetupHead = '일일 보고와 나의 Teams 에이전트를 켜 보세요'
# `Show-Ask <기록> [첫 쪽의 머리말] [-Setup]` — 맡길 AI 를 찾기 시작한다. 머리말을 주면 첫 쪽에 서고, 첫 쪽은 답이 올 때까지 카드를 안 세운다.
#   `-Setup` 이면 처음 셋팅을 맡기고, 기록까지 주면 설치가 안 된 부분을 묶어 할지 여쭌다. 내는 것 없음.
function Show-Ask([string]$Log, [string]$HomeHead, [switch]$Setup) {
  Hide-Ask
  $script:ask = @{ Log = $Log; Key = ''; Label = ''; SignIn = $false; Home = [bool]$HomeHead; Setup = [bool]$Setup; Head = $HomeHead
                   Finding = Start-AskFind $AskAi (@($cApps | Where-Object { $_.Checked } | ForEach-Object { [string]$_.Tag }) -join ',') }
  $card = Get-El 'AskCard'; $slot = Get-El $(if ($HomeHead) { 'HomeAsk' } else { 'DoneAsk' })
  $card.Parent.Child = $null; $slot.Child = $card
  $card.Margin = if ($HomeHead) { '0,0,0,14' } else { '0,8,0,4' }
  if (-not $HomeHead) {
    Set-Words 'AskHead' $(if ($Setup -and -not $Log) { $SetupHead } else { '이 문제를 이어서 볼 AI 를 찾고 있습니다' })
    Set-Words 'AskSay' '고르신 AI 가 이 PC 에서 되는지 확인합니다. 잠시만 기다려 주세요.'
    Set-Shown $true 'AskCard'
  }
  $askTimer.Start()
}
# 카드를 걷고, 찾는 중이면 그것도 끈다 — 재느라 뜬 CLI 가 남아 있으면 뒤이은 설치가 그 파일을 못 갈아 끼운다. 내는 것 없음.
function Hide-Ask {
  $askTimer.Stop()
  $finding = $script:ask.Finding; $script:ask.Finding = $null
  if ($finding -and $finding.Proc -and -not $finding.Proc.HasExited) { try { Stop-ProbeTree $finding.Proc } catch { try { $finding.Proc.Kill() } catch { } } }
  Set-Shown $false 'AskCard', 'BAsk', 'BAskSetup', 'BAskFault', 'BAskLog', 'BAskAddr'
}
# `Set-AskFound <찾은 것(`Read-AskFind` 의 꼴)>` — 카드를 답에 맞춘다. 내는 것 없음.
function Set-AskFound($Found) {
  $a = $script:ask; $a.Key = $Found.Key; $a.Label = $Found.Label; $a.SignIn = [bool]$Found.SignIn
  $why = Get-KeyWhyWord $Found.Why
  $app = Get-SetupApp $a.Key; $both = [bool]($a.Setup -and $a.Log -and $a.Key)
  (Get-El 'BAsk').Style = $F.FindResource($(if ($a.Setup) { 'Primary' } else { 'Secondary' }))
  if ($both) {
    Set-Words 'AskHead' '설치가 안 된 부분도 AI 에게 함께 맡길까요?'
    Set-Words 'AskSay' "$(if ($why) { "$why. " })$(if ($a.SignIn) { "$($a.Label) 에 로그인한 뒤, " })설치가 안 된 부분은 새 창에서 AI 가 까닭을 찾아 여쭤보고 고칩니다. 일일 보고와 나의 Teams 에이전트는 $(if ($app) { "${app}에" } else { '다른 창에' }) 따로 여는 대화에서 켭니다. 나중에 하시려면 AI 대화창에 「처음 셋팅하자」라고 적으시면 됩니다."
    (Get-El 'BAsk').Content = '둘 다 시작'
  } elseif ($a.Setup -and -not $a.Log) {
    Set-Words 'AskHead' $SetupHead
    Set-Words 'AskSay' "아침마다 메일과 일정에서 보실 것을 골라 드리고, 채팅으로 시키신 일을 합니다. $(if ($a.Key) { "누르시면 $(if ($a.SignIn) { "$($a.Label) 에 로그인한 뒤 " })$(if ($app) { "${app}에" } else { '새 창에' }) 대화가 열립니다. 에이전트의 이름만 정하시면 나머지는 안내해 드립니다. 나중에 하시려면 AI 대화창에" } else { "$(if ($why) { "$why. " })쓰시는 AI 의 대화창에" }) 「처음 셋팅하자」라고 적으시면 됩니다."
    (Get-El 'BAsk').Content = '처음 셋팅 시작'
  } elseif ($a.Key) {
    Set-Words 'AskHead' $(if ($a.Home) { $a.Head } elseif ($a.SignIn) { "$($a.Label) 에 로그인해 주세요" } else { "$($a.Label) 에게 이어서 맡길 수 있습니다" })
    Set-Words 'AskSay' "$(if ($why) { "$why. " })$(if ($a.SignIn) { "누르시면 새 창에서 $(if ($Site -eq 'inside') { '회사 계정(EP아이디_PFM)' } else { '쓰시는 계정' })으로 로그인하고 바로 이어집니다. 까닭을 찾아 여쭤보고 고치고, 제작자에게 보낼 글도 써 드립니다." } else { '맡기시면 까닭을 찾아 여쭤보고 고칩니다. 같은 문제가 다른 분께 또 생기지 않도록 제작자에게 보낼 글도 써 드립니다. 보낼지는 보고 정하시면 됩니다.' })"
    (Get-El 'BAsk').Content = Get-AskWord $a.Label $a.SignIn
  } else {
    Set-Words 'AskHead' $(if ($a.Home) { $a.Head } else { '설치 기록을 제작자에게 보내 주세요' })
    Set-Words 'AskSay' "$(if ($why) { "$why$(if ($Found.Tip) { ". $(Get-TipWord $Found.Tip)" })" } elseif ($Found.Late) { '이 PC 에서 쓸 수 있는 AI 가 있는지 확인하지 못했습니다' } else { '이 PC 에는 아직 쓸 수 있는 AI 가 없습니다' }). 기록 파일을 $(if ($Contact) { "$Contact 로" } else { '설치 파일을 보내 준 사람에게' }) 보내 주세요. 문제가 풀렸어도 보내 주시면 다음 판에서 고칩니다. 파일에 키는 들어 있지 않습니다.$(if ($a.Setup) { ' 일일 보고와 나의 Teams 에이전트는 AI 가 답하게 되면 그 대화창에 「처음 셋팅하자」라고 적으시면 켭니다.' })"
  }
  Set-Shown ([bool]$a.Key) 'BAsk'; Set-Shown $both 'BAskSetup', 'BAskFault'
  Set-Shown (-not $a.Key -and $a.Log) 'BAskLog'; Set-Shown (-not $a.Key -and $Contact -and $a.Log) 'BAskAddr'
  (Get-El 'BAskAddr').Content = '메일 주소 복사'
  Set-Shown $true 'AskCard'
}
$askTimer.Add_Tick({
  $found = Read-AskFind $script:ask.Finding
  if ($found) { $askTimer.Stop(); Set-AskFound $found }
})
# `Invoke-Ask <기록> [-Setup]` — 찾은 AI 를 열고 카드에 다음에 하실 일을 적는다. 기록을 주면 설치가 안 된 부분을, `-Setup` 이면 처음 셋팅을 맡긴다. 내는 것 없음.
function Invoke-Ask([string]$Log, [switch]$Setup) {
  $a = $script:ask
  try { Open-AskAi $AskAi $a.Key $Log -SignIn:$a.SignIn -Keep:$script:gone -Setup:$Setup } catch { Save-WindowFault "$($a.Label) 를 띄우지 못함 — $($_.Exception.Message)"; Set-AskFound @{ Key = ''; Label = ''; Late = $true }; return }
  $app = if ($Setup) { Get-SetupApp $a.Key }
  $say = @($(if ($a.SignIn) { "새 창에서 $($a.Label) 로그인부터 합니다. 브라우저에서 로그인을 마치고 그 창으로 돌아오시면 이어집니다." }))
  if ($app) { $say += "처음 셋팅은 ${app}에 열립니다. 입력 칸에 채워 둔 말을 확인하고 Enter 를 누르시면 시작합니다. 칸이 비어 있으면 「처음 셋팅하자」라고 적으세요. 창이 안 보이면 작업 표시줄에서 누르시면 됩니다." }
  if ($Log -or -not $app) { $say += "$(if ($Log) { '설치가 안 된 부분은' } else { '처음 셋팅은' }) 새 창에서 이야기하시면 됩니다. 그 창이 폴더를 믿느냐고 영어로 물으면(trust) Enter 를 누르세요." }
  Set-Words 'AskSay' (($say | Where-Object { $_ }) -join ' ')
}
(Get-El 'BAsk').Add_Click({ Invoke-Ask $script:ask.Log -Setup:$script:ask.Setup })
(Get-El 'BAskSetup').Add_Click({ Invoke-Ask '' -Setup })
(Get-El 'BAskFault').Add_Click({ Invoke-Ask $script:ask.Log })
(Get-El 'BAskLog').Add_Click({ try { Start-Process -FilePath 'explorer.exe' -ArgumentList ('/select,"' + $script:ask.Log + '"') | Out-Null } catch { Open-Thing $LogDir '기록 폴더' -Folder } })
(Get-El 'BAskAddr').Add_Click({ (Get-El 'BAskAddr').Content = $(try { [Windows.Clipboard]::SetText($Contact); '복사했습니다' } catch { '복사하지 못했습니다' }) })
# `Get-LastFault` → 가장 나중 설치(창 · 자동 실행)가 끝까지 가지 못했으면 그 기록의 자리, 아니면 빈 글. 어떻게 끝났나를 안 적은 기록(도는 중 ·
#   콘솔에서 돌린 판)은 모르는 것이라 빈 글이다.
function Get-LastFault {
  $last = Get-LastRunLog $LogDir
  if (-not $last) { return '' }
  $end = try { "$(Get-Content -LiteralPath $last -Tail 5 -Encoding UTF8 -ErrorAction Stop)" } catch { '' }
  if ($end -match "$RunEndMark (?!종료 코드 0\b)|=== PAISetup 자동 실행 완료 \(코드 (?!0\))") { return $last }
  return ''
}

# `Show-Front` — 창을 다른 창들 위에 한 번 올린다. 설치가 깐 프로그램이 제 창을 띄워 덮고 있어도 덜 끝났다는 화면이나 처음 셋팅의 단추가 마지막에 보이게 한다. 사람이
#   내려 둔 창은 그대로 두고, 늘 위에 두지도 않는다. 내는 것 없음.
# ⚠ **입력은 안 빼앗는다**(`Activate` 를 안 부른다) — 다른 일을 치던 사람의 Enter 가 기본 단추 [다시 설치]를 누른다.
function Show-Front { if ($F.IsVisible) { $F.Topmost = $true; $F.Topmost = $false } }
# 끝난 판의 결과를 종료 코드로 말한다. 받는 것 — 종료 코드(`$null` 은 「못 읽었다」). 내는 것 없음.
function Show-RunResult($rc) {
  # ⚠ **끝났다고 됐다고 하지 않는다.** 몸통이 하나라도 못 세우면 0 이 아닌 값으로 끝나고,
  #   그것을 안 재고 「완료」를 찍으면 안 선 기계가 성공으로 보고된다.
  # 「못 읽었다」를 「실패했다」로 뭉치지 않는다 — 종료코드가 없는 것은 실패가 아니라 재는 자가 고장났다는 뜻이라, 같은
  #   문장으로 말하면 멀쩡한 설치가 실패로 보고된다.
  if ($null -eq $rc) {
    $script:stageEnd = 'unknown'; $logFold.IsChecked = $true
    Show-Finish '끝났지만 결과를 확인하지 못했습니다' '종료 코드를 읽지 못했습니다. 아래 기록의 마지막 줄을 확인해 주세요.' @() '' 'Bad'
    Show-Ask $script:runLog -Setup:$script:firstSetup
  } elseif ($rc -eq 0) {
    $bar.Value = 100; $script:stageEnd = 'ok'; $script:wellDone = $true
    if (-not $script:runKind) { Set-HomeInstalled }
    $rows = @(Get-NextRows)
    # 할 일을 못 받았으면 몸통의 마무리 문장을, 그것도 없으면(`=== 끝 ===` 줄 전에 끊긴 판) 지어 내지 않고 기록을 보라고 한다 — 안 한 일을
    #   했다고 말하지 않게.
    $lead = if ($rows.Count) { '이제 이렇게 하시면 됩니다.' } elseif ($script:done) { $script:done } else { '완료되었습니다 — 기록의 마지막 줄을 확인하세요.' }
    $sideRows = @(Get-SideRows)
    if ($sideRows.Count) { $lead = "$lead 일부 부가 기능은 빠졌거나 확인하지 못했지만 고르신 도구는 쓸 수 있습니다. 다음에 설치를 다시 실행하거나 자동 업데이트가 돌 때 다시 시도합니다." }
    Show-Finish "$($script:runNoun) 완료" $lead ($rows + $sideRows) $(if (-not $script:runKind) { '무엇을 시킬 수 있는지는 왼쪽 아래 「제공기능」에 모여 있습니다.' } elseif ($script:gone) { '다시 설치하시려면 이 창을 닫고 설치 파일(Setup.exe)을 여세요.' })
    if ($script:firstSetup) { Show-Ask '' -Setup }
  } else {
    $script:stageEnd = if ($script:verified -and @($script:left).Count) { 'bad' } else { 'stopped' }; $logFold.IsChecked = $true
    $left = @($script:left)
    $rows = @(Get-FaultRows)
    $reopen = -not $left.Count -and $script:bang -match '창을 다시 여세요'; $script:reopen = $reopen
    $lead = if ($left.Count) { "아래 $($left.Count)가지가 남았습니다.$(if ($script:verified) { ' 나머지는 확인했습니다.' })" } else { '도중에 멈췄습니다.' }
    $again = if ($script:runKind -in 'key', 'repo') { '[설정으로 돌아가기]를 누르고 그 칸 곁의 [바꾸기]를 다시 눌러 보세요. 자세한 것은 아래 기록에 있습니다.' }
             elseif ($script:runKind -eq 'uninstall') { '아래 기록에서 같은 이름의 줄을 보시고, 왼쪽 아래 「걷어내기」로 다시 하실 수 있습니다.' + $(if ($script:gone) { ' 다시 설치하시려면 이 창을 닫고 설치 파일(Setup.exe)을 여세요.' }) }
             elseif ($rows.Count -and -not $left.Count) { $(if ($reopen) { '이 창을 닫고 설치 파일(Setup.exe)이나 바탕화면의 아이콘으로 다시 여세요.' } else { '위 까닭을 풀고 [다시 설치]를 눌러 보세요.' }) + ' 자세한 것은 아래 기록에 있습니다.' }
             else { '[다시 설치]를 한 번 눌러 보세요. 여러 번 설치해도 괜찮습니다. ' + $(if ($rows.Count) { '그래도 남으면 아래 기록에서 같은 이름의 줄을 보세요.' } else { '또 멈추면 아래 기록의 마지막 줄을 보세요.' }) }
    Show-Finish "$($script:runNoun)를 완료하지 못했습니다" $lead ($rows + @(Get-SideRows)) "$again (종료 코드 $rc)" 'Bad'
    Show-Ask $script:runLog -Setup:$script:firstSetup
  }
}

# 몸통이 끝난 판의 마무리 — 타이머가 몸통이 끝난 틱에 한 번 부른다. 내는 것 없음.
# ⚠ 끝난 화면을 그리다 져도 단추와 기록은 돌려준다 — 안 그러면 다 끝난 설치가 「설치하는 중」에 굳는다.
function Complete-Run {
  $rc = Close-Run
  if ($rc -ne 0 -or $script:firstSetup) { Show-Front }   # `$null`(못 읽음)도 덜 끝난 쪽이다
  # 걷어내기가 돈 창에서는 다시 설치하지 않는다 — 몸통이 이 창이 닫히기를 기다렸다가 창이 선 설치 폴더를 지운다(`Remove-UninstallLast`)
  #   걷기 전에 멈춘 판(다른 설치가 도는 중)은 아무것도 안 지웠으니 그대로 쓴다.
  $script:gone = $script:runKind -eq 'uninstall' -and $script:verified
  try { Show-RunResult $rc } catch {
    Save-WindowFault "끝난 화면을 그리지 못함 — $($_.Exception.Message)"
    Add-Log "! 끝난 화면을 그리지 못함 — $($_.Exception.Message)"
    $script:view = 'done'
    $runTitle.Text = if ($rc -eq 0) { "$($script:runNoun) 완료" } else { "$($script:runNoun)를 완료하지 못했습니다" }
    $logFold.IsChecked = $true
    Set-Shown $false 'Running'; Set-Shown (-not $script:gone) 'BGo', 'BBack'
    $bGo.Enabled = [bool]$Site
  }
}

# ── 파일을 따라 읽는 타이머 — 화면 실에서만 화면을 만진다 ──────────────────────
$timer = New-Object Windows.Threading.DispatcherTimer
$timer.Interval = [TimeSpan]::FromMilliseconds(150)
$timer.Add_Tick({
  if (-not $script:rdOut) { $script:rdOut = Open-Tail $script:outFile }
  if (-not $script:rdErr) { $script:rdErr = Open-Tail $script:errFile }
  $got = (Pump-Tail $script:rdOut) + (Pump-Tail $script:rdErr)

  # 줄이 안 나오는 동안에도 막대가 산다 — winget 이 도는 몇 분은 한 줄도 안 나와, 낱줄만 눈금으로 쓰면 사람은 멈춘 줄 안다.
  #   조용하면 천천히 민다. 미는 끝은 이 걸음의 끝 한 칸 앞이라 다음 걸음을 침범하지 않는다.
  if ($got -gt 0) {
    $script:idle = 0
  } else {
    $script:idle++
    # ⚠ 밀고 나서 `idle` 을 0 으로 되돌리지 않는다 — 「오래 걸리고 있습니다」 줄이(`Show-Progress`) 그 값으로 얼마나 조용했나를 센다. 12 틱마다
    #   한 칸씩 미는 것은 나머지로 가른다.
    if (($script:idle % 12) -eq 0 -and $script:segHi -gt $script:segLo -and
        $bar.Value -lt ($script:segHi - 1)) {
      $bar.Value = $bar.Value + 1
    }
  }

  # ⚠ 그리다 져도 아래 「끝났나」까지는 간다 — 못 가면 다 끝난 설치 앞에서 창이 영영 「설치하는 중」이다.
  if ($script:sw) { try { Show-Progress } catch { } }

  if ($script:proc -and $script:proc.HasExited) { Complete-Run }
})

# 창을 닫을 때 도는 자식을 두고 가지 않는다 — 물어서 「예」면 나무째 끄고, 기록을 옮긴 뒤 임시 파일을 지운다.
$F.Add_Closing({
  if ($script:proc -and -not $script:proc.HasExited) {
    $ans = [Windows.MessageBox]::Show($F, "$($script:runNoun)가 진행 중입니다. 중지하고 닫을까요?", $AppName, 'YesNo', 'Warning')
    if ($ans -ne 'Yes') { $_.Cancel = $true; return }
    # ⚠ **나무째 끈다.** `$script:proc` 는 몸통이 아니라 그것을 감싼 `cmd.exe` 라, 그것만 죽이면 **몸통 PowerShell 과 그
    #   자식(winget · npm)이 남아 계속 돈다** — 창은 사라졌는데 뒤에서 설치가 이어지고, 다음 판은 빗장에 막힌다.
    # ⚠ 함수를 못 실었거나 프로세스 목록을 못 읽으면 뿌리만 끈다 — 부모 PID 만 따라가면 그 PID 를 앞서 쥐었던 프로세스의 자식(탐색기 따위)까지 끈다.
    try { Stop-ProbeTree $script:proc } catch { try { $script:proc.Kill() } catch { } }
  }
  # 끝까지 못 간 판이야말로 기록이 필요하다 — 여기서도 지우기 전에 옮긴다
  Close-RunFiles
})
# ── 새 판이 있나 — 창이 뜬 뒤에 배경으로 물어본다 ──────────────────────────────
# 앞을 막지 않는다 — 묻는 데 몇 초가 들 수 있어(사내 프록시가 막으면 시간이 다 갈 때까지) 창이 먼저 서고 이것은 딴 실에서
#   돈다. 답은 타이머(`upTimer`)가 화면 실에서 집는다.
#   ⚠ **딴 실에서 창을 만지면 그 자리에서 죽는다** — 창은 타이머 안에서만 만진다.
# 「못 물었다」를 「최신이다」로 읽지 않는다 — 못 물었으면 왼쪽 띠의 판 줄이 「새 버전 확인 안 됨」을 들고, 「최신」은 물어서 그렇다는
#   답을 받았을 때만 단다. 막힌 망에서 조용히 최신이라고 하면 낡은 판을 든 사람이 낡은 줄 모른 채 간다.
# 자리를 여기 안 박는다 — 값 파일의 `#update-repo` 가 든다. 박으면 이 파일이 특정 저장소의 것이 되어 남에게 그대로 못 준다
#   (`#site-probe` · `#config-repo` 와 같은 결).
$script:upPs = $null
$script:upHandle = $null
# 묻고 재는 손은 곁의 조각(`update-check.ps1`)이 든다 — 자동 실행도 같은 자를 부른다. 여기 붙박이로 두면 그쪽이 베껴 손사본
# 둘이 된다. 조각이 없으면 안 묻는다 — 새 판을 못 보는 것보다 창이 안 서는 것이 값이 크다.
$UpdateLib = Join-Path $Here 'update-check.ps1'

if ($UpdateRepo -and $DistVersion -and (Test-Path -LiteralPath $UpdateLib)) {
  try {
    $script:upPs = [powershell]::Create()
    # ⚠ **딴 실이라 이 파일의 함수를 모른다** — 그 실 안에서 조각을 제 손으로 읽는다. 바로 부르면 `catch` 가 삼켜 새 판을
    #   조용히 못 본다.
    [void]$script:upPs.AddScript({
      param($lib, $repo, $mine)
      try { . $lib; return Measure-NewerRelease -Repo $repo -Mine $mine } catch { return $null }
    })
    [void]$script:upPs.AddArgument($UpdateLib)
    [void]$script:upPs.AddArgument($UpdateRepo)
    [void]$script:upPs.AddArgument($DistVersion)
    $script:upHandle = $script:upPs.BeginInvoke()
  } catch { $script:upPs = $null; $script:upHandle = $null }
}

# `$script:upFound` — 거둔 새 판(`Measure-NewerRelease` 의 `Found`). 물을 때까지 든다 — 설치가 도는 동안 온 답은 여기서 기다린다.
$script:upFound = $null
$script:upTimer = New-Object Windows.Threading.DispatcherTimer
$script:upTimer.Interval = [TimeSpan]::FromMilliseconds(400)
$script:upTimer.Add_Tick({
  # 답을 한 번 거둔다 — 왼쪽 띠의 판 줄은 거둔 그 틱에 고친다(설치가 도는 중이어도)
  if ($script:upHandle) {
    if (-not $script:upHandle.IsCompleted) { return }
    $probe = $null
    try { $probe = @($script:upPs.EndInvoke($script:upHandle))[0] } catch { }
    try { $script:upPs.Dispose() } catch { }
    $script:upPs = $null; $script:upHandle = $null
    # 왼쪽 띠의 판 줄이 답을 든다 — 물음창은 새 판일 때만 뜨므로, 못 물은 판은 여기서만 보인다
    $verText = Get-El 'VerText'
    if ($probe -and $probe.State -eq 'latest') { $verText.Text = "$DistVersion · 최신 버전" }
    elseif (-not $probe -or $probe.State -ne 'newer') {
      $why = if ($probe -and $probe.Why) { $probe.Why } else { '확인 함수를 실행하지 못함' }
      $verText.Text = "$DistVersion · 새 버전 확인 안 됨"
      (Get-El 'VerText').ToolTip = "새 버전이 있는지 확인하지 못했습니다 — $why`n「변경 내역」에서 최신 버전 번호를 볼 수 있습니다."
    }
    if ($probe -and $probe.State -eq 'newer') {
      $script:upFound = $probe.Found
      $verText.Text = "$DistVersion · 새 버전 $($script:upFound.Ver) 있음"
    }
  }
  if (-not $script:upFound) { $script:upTimer.Stop(); return }
  # ⚠ **설치 회차가 열려 있는 동안은 안 묻는다 — 타이머는 돌려 둔 채 기다린다.** 도는 중에 물으면 「예」가 새 `Setup.exe` 를 띄우고
  #   이 창을 닫으려다 닫기 손의 「멈추고 닫을까요」에 걸린다 — 아니오면 창이 둘 서고 새 몸통은 빗장에 막힌다. 회차가 닫히는 것은
  #   파일을 따라 읽는 타이머의 끝 갈래가 `$script:proc` 를 비울 때라(끝 판정 · 기록 옮기기 뒤), 끝난 화면이 선 다음 틱에 묻는다.
  #   그 전에 창을 닫으면 다음 실행이 다시 묻는다.
  if ($script:proc) { return }
  $script:upTimer.Stop()
  if ($script:gone) { return }   # 방금 걷어낸 사람에게 새 판을 깔겠냐고 안 묻는다
  $found = $script:upFound
  $script:upFound = $null

  $size = if ($found.Size) { ' (약 {0:N0}MB)' -f ($found.Size / 1MB) } else { '' }
  $ans = [Windows.MessageBox]::Show($F,
    "새 버전 $($found.Ver) 이 나왔습니다. 현재 버전은 $DistVersion 입니다.`n`n" +
    "새 버전으로 설치할까요?`n다운로드하는 동안 이 창이 잠시 멈춥니다$size.",
    $AppName, 'YesNo', 'Question')
  if ($ans -ne 'Yes') { return }

  # 받아서 재는 손은 곁의 조각이 든다(`update-check.ps1`) — **왜 해시가 이 자리를 드는지**도
  # 거기 곁말이 든다. 여기가 드는 것은 **진 까닭마다 사람에게 뭐라 할까** 하나다.
  $F.Cursor = [Windows.Input.Cursors]::Wait
  $F.IsEnabled = $false
  try { . $UpdateLib } catch { }
  $v = $null
  try { $v = Get-VerifiedSetup -Found $found }
  catch { $v = @{ Ok = $false; Status = 'download-failed'; Detail = $_.Exception.Message } }
  $F.IsEnabled = $true
  $F.Cursor = $null

  if (-not $v.Ok) {
    # 「못 쟀다」와 「다르다」를 한 말로 묶지 않는다 — 앞은 대조할 값이 릴리스에 없거나 못 읽은 것이고(`no-hash-asset` ·
    #   `hash-unreadable`) 뒤는 받은 것이 어긋난 것이다(`hash-mismatch`). 사람이 할 일이 서로 다르다.
    $say = "새 버전을 다운로드하지 못했습니다. 현재 버전으로 계속 진행해도 됩니다.`n`n$($v.Detail)"
    $ico = 'Warning'
    if ($v.Status -eq 'no-hash-asset' -or $v.Status -eq 'hash-unreadable') {
      $say = "새 버전 파일을 확인하지 못했습니다 — $($v.Detail).`n`n" +
             "다운로드한 파일이 맞는지 대조할 값이 없어 실행하지 않았습니다. 현재 버전으로 계속 진행해도 됩니다."
    } elseif ($v.Status -eq 'hash-mismatch') {
      $ico = 'Error'
      $say = "다운로드한 파일이 릴리스에 게시된 값과 다릅니다 — 실행하지 않았습니다.`n`n" +
             "파일: $($v.Path)`n릴리스 게시 값: $($v.Want)`n다운로드한 파일 값: $($v.Have)`n`n" +
             "현재 버전으로 계속 진행해도 됩니다."
    }
    [void][Windows.MessageBox]::Show($F, $say, $AppName, 'OK', $ico)
    return
  }

  # 이 창이 받은 깃발을 새 판에 그대로 넘긴다(`$PassArgs`) — 새 `Setup.exe` 는 제 인자를 새 창에 붙이므로, 안 넘기면 `-DevTools` ·
  #   `-PersonalFor` 같은 사람의 뜻이 판을 건너며 사라진다. 싸는 규칙은 `Quote-Argv` 하나다. 넘길 것이 없으면 인자를 안 준다 —
  #   `Start-Process` 는 빈 `-ArgumentList` 를 받지 않는다.
  $relaunch = @{ FilePath = $v.Path }
  if ($PassArgs.Count) { $relaunch.ArgumentList = Quote-Argv $PassArgs }
  Start-Process @relaunch | Out-Null
  # 이 창을 닫는다 — 새 판이 제 화면을 띄우므로 둘이 같이 서 있으면 어느 것에 값을 넣었는지가 흐려진다.
  $F.Close()
})

# 닫기는 `IsCancel` 하나로 닫는다 — 클릭에서 또 닫으면 `ShowDialog` 의 취소 명령이 한 번 더 닫아 「멈추고 닫을까요」가 두 번 뜬다

# 처음 그려진 뒤 한 번 — 새 판 묻기를 집는 타이머를 켜고, 할 일이 있는 칸으로 손을 보낸다.
$script:shown = $false
$F.Add_ContentRendered({
  if ($script:shown) { return }
  $script:shown = $true
  if ($script:upHandle) { $script:upTimer.Start() }
  if (-not $Site) { Save-WindowFault "설치를 시작할 수 없음 — $SiteWhy"; Show-Ask $WindowLog '설치를 시작할 수 없습니다' }
  elseif ($fault = Get-LastFault) { Show-Ask $fault '지난번에 설치 프로그램이 일을 다 마치지 못했습니다' }
  # 빈 칸이 있으면 거기로 간다 — 주소 칸이 먼저다. 키가 채워져 왔다고 곧장 단추로 보내면, 비어 있는 주소 칸을 건너뛴 채 손이
  #   [설치 시작] 위에 놓인다.
  # 두 길을 묻는 첫 설치는 그 물음이 먼저다. 고른 길에 키 칸이 없으면(Copilot 만) 안 보이는 칸으로 안 보낸다.
  if ($Ways -and -not $script:chosenBefore)                       { [void]$wayKey.Focus() }
  elseif ($tUrl -and $tUrl.IsVisible -and -not $tUrl.Text.Trim()) { [void]$tUrl.Focus() }
  elseif ($tKey -and $tKey.IsVisible -and -not $tKey.Text.Trim()) { [void]$tKey.Focus() }
  else { [void]$bGo.Focus() }
})
Sync-PersonalBoxes    # 제작자 칸의 켜짐을 제품 칸 첫 상태에 맞춘다
Sync-PersonalSource   # 출처 줄을 저장소 칸 첫 값에 맞추고, 첫 쪽 · 왼쪽 띠를 그린다
Show-View 'form'
[void]$F.ShowDialog()
