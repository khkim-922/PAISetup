# `-Night` — 밤 작업이 부른 회차다. 아래 「하루 한 번 · 자리」 칸이 자리를 안 바꾸게 다룬다. 없으면 로그온 회차다.
param([switch]$Night)
$ErrorActionPreference = 'SilentlyContinue'

# ⚠ **이 창의 빠른 편집(QuickEdit)을 끈다** — 켜져 있으면 창을 한 번 누르는 것만으로 선택 모드가 되어(제목에 「선택」) 이 창에
#   글을 쓰는 쪽이 전부 멈춘다. 사람이 안 지켜보는 창이라 멎은 줄도 모르고, 로그도 그 줄에서 끊긴다.
#   입력 모드에서 그 비트 하나만 내리고 나머지는 그대로 둔다. 창 없이 돌아 콘솔이 아니면 모드를 못 읽으므로 그냥 지나간다 — 이
#   칸이 져도 설치는 간다.
# 남기는 이름 — 없음
function Disable-QuickEdit {
try {
  Add-Type -Namespace PAISetup -Name ConsoleMode -MemberDefinition @"
[DllImport("kernel32.dll")] public static extern IntPtr GetStdHandle(int n);
[DllImport("kernel32.dll")] public static extern bool GetConsoleMode(IntPtr h, out uint m);
[DllImport("kernel32.dll")] public static extern bool SetConsoleMode(IntPtr h, uint m);
"@
  $conIn = [PAISetup.ConsoleMode]::GetStdHandle(-10)
  $conMode = [uint32]0
  if ([PAISetup.ConsoleMode]::GetConsoleMode($conIn, [ref]$conMode)) {
    # 0x40 = ENABLE_QUICK_EDIT_MODE. 0x80(ENABLE_EXTENDED_FLAGS) 이 서 있어야 이 비트를 내린 값이 먹는다.
    if ($conMode -band 0x40) { $conMode = $conMode - 0x40 }
    [void][PAISetup.ConsoleMode]::SetConsoleMode($conIn, ($conMode -bor 0x80))
  }
} catch { }
}
. Disable-QuickEdit

$setupRoot = Join-Path $env:LOCALAPPDATA 'Claude Code Setup'
$logDir    = Join-Path $setupRoot 'logs'
if (-not (Test-Path -LiteralPath $logDir)) { New-Item -ItemType Directory -Path $logDir -Force | Out-Null }
# 이름에 PID 를 넣는다 — 부팅 뒤 밤 회차와 로그온 회차는 같은 초에 설 수 있고, 그러면 두 회차가 한 기록에 섞인다.
$logFile   = Join-Path $logDir ("autorun-" + (Get-Date -Format 'yyyyMMdd-HHmmss') + "-$PID.log")

# ⚠ **기록은 읽기를 나눠 여는 덧붙이기(`[IO.File]::AppendAllText`)로 쓴다** — `Add-Content` 는 다른 프로세스가 읽으려고 연 파일에
#   못 쓰고(진행 창 · 사람이 연 기록 · 뒤 회차의 가드가 첫 줄을 읽는 사이), 이 몸통의 `SilentlyContinue` 아래서 그 줄을 조용히 버린다.
#   아래 자식 설치기의 줄을 받는 자리도 같은 자로 쓴다. 새 파일의 첫 줄에는 BOM 이 선다(`Add-Content -Encoding UTF8` 과 같다).
function Log([string]$msg) {
  $line = "[{0}] {1}" -f (Get-Date -Format 'yyyy-MM-dd HH:mm:ss'), $msg
  Write-Host $line
  try { [IO.File]::AppendAllText($logFile, $line + "`r`n", [System.Text.Encoding]::UTF8) } catch { }
}

# 첫 줄에 제 PID 를 적는다 — 뒤 회차의 가드가 이 기록을 이 회차가 글자를 내는 자리로 찾는다(아래 `Find-RunOutput`).
$runKind = if ($Night) { '야간 작업' } else { '로그온 작업' }
Log "=== PAISetup 자동 실행 시작 (PID $PID) · $runKind ==="

# 기록은 최근 것만 둔다 — 건너뛰는 회차도 기록을 하나씩 남기므로 시작마다 거둔다. 지금 회차의 기록은 가장 새것이라 남는다.
#   이름의 PID 가 아직 살아 있는 기록은 안 거둔다 — 아래 가드는 멎은 회차를 그 기록으로 가르므로(`Find-RunOutput`), 지우면 그
#   회차를 영영 못 거둔다. PID 를 남이 물려받았으면 한 벌 더 남을 뿐이다.
$keepLogs = 15
try {
  $livePids = @{}
  foreach ($lp in @(Get-Process -ErrorAction SilentlyContinue)) { $livePids[[int]$lp.Id] = $true }
  Get-ChildItem -LiteralPath $logDir -Filter 'autorun-*.log' -File -ErrorAction Stop | Sort-Object LastWriteTime -Descending |
    Select-Object -Skip $keepLogs |
    Where-Object { -not ($_.Name -match '-(\d+)\.log$' -and $livePids.ContainsKey([int]$Matches[1])) } |
    ForEach-Object { Remove-Item -LiteralPath $_.FullName -Force -ErrorAction SilentlyContinue }
} catch { }

# 지난 회차의 끝을 이 기록에 옮긴다 — 머리 없는 콘솔은 종료 코드를 작업 스케줄러에 안 넘겨, 작업의 「마지막 실행 결과」는 진 회차도
#   0 이다. 진 것은 다음 회차의 기록에서 보인다.
$lastFile = Join-Path $setupRoot '.autorun-last'
if (Test-Path -LiteralPath $lastFile) {
  try {
    $prevSaid = (Get-Content -LiteralPath $lastFile -Raw -Encoding UTF8 -ErrorAction Stop).Trim()
    if ($prevSaid -match '\s(\S+)$' -and $Matches[1] -ne '0') { Log "! 지난 실행이 성공하지 못함 — $prevSaid" }
    else { Log "지난 실행 — $prevSaid" }
  } catch { }
}

# 「오늘 끝났다」 — 자동 실행이 설치를 0 으로 끝내고 적은 `.autorun-stamp` 의 날짜가 이 PC 의 오늘인 것이다. 사람이 누른 설치는 이
#   몸통을 안 지나므로 이 가름 없이 늘 돈다. 밤 회차는 여기서 바로 물러난다 — 가드도 자리 재기도 안 거친다. 로그온 회차의 가름은
#   아래 「하루 한 번 · 자리」 칸이 든다.
$stampFile = Join-Path $setupRoot '.autorun-stamp'
$doneAt = $null
if (Test-Path -LiteralPath $stampFile) {
  try { $doneAt = [datetime]((Get-Content -LiteralPath $stampFile -Raw -Encoding UTF8 -ErrorAction Stop).Trim()) } catch { $doneAt = $null }
}
$doneToday = [bool]($doneAt -and $doneAt.Date -eq (Get-Date).Date)
if ($Night -and $doneToday) {
  Log "오늘 이미 자동 실행이 끝났습니다 ($($doneAt.ToString('HH:mm'))). 야간 실행은 건너뜁니다."
  exit 0
}

function Normalize-Version([string]$v) {
  $v = ($v -replace '^[vV]', '').Trim()
  $parts = $v -split '\.'
  while ($parts.Count -lt 4) { $parts += '0' }
  return [version]($parts[0..3] -join '.')
}

# 판 폴더 — 몸통과 짐(`install.env`)이 다 선 것만 센다. 반만 풀린 폴더를 가장 높은 판으로 고르면 `#update-repo` · `#site-probe` 를
#   못 읽어 새 판을 영영 안 묻고, 몸통도 짐 없이 돈다. 아래 가드가 엔진의 자를 떼어 오려고 먼저 부른다.
function Find-Versions {
  return @(Get-ChildItem -Path $setupRoot -Directory -ErrorAction SilentlyContinue |
    Where-Object { $_.Name -match '^\d+(\.\d+)+' -and (Test-Path (Join-Path $_.FullName 'install.ps1')) -and (Test-Path (Join-Path $_.FullName 'install.env')) } |
    Sort-Object { Normalize-Version $_.Name } -Descending)
}

# 엔진에서 그 이름들의 함수 정의 글을 이름 차례로 낸다. 하나라도 못 찾으면 빈 목록. 가드(엔진 알아보기)와 「하루 한 번 · 자리」 칸이 쓴다.
function Get-EngineFunctionText([string]$Engine, [string[]]$Names) {
  $tk = $null; $er = $null
  $ast = [System.Management.Automation.Language.Parser]::ParseFile($Engine, [ref]$tk, [ref]$er)
  $texts = New-Object System.Collections.ArrayList
  foreach ($n in $Names) {
    $fn = $ast.Find({ param($x) $x -is [System.Management.Automation.Language.FunctionDefinitionAst] -and $x.Name -eq $n }.GetNewClosure(), $true)
    if (-not $fn) { return }
    [void]$texts.Add($fn.Extent.Text)
  }
  $texts
}

# ── 단일 실행 가드 및 쿨다운 (겹침 방지) ───────────────────────────
# 로그온 · 밤 작업과 밖의 부팅 자동화가 연달아 돌거나 겹치면 같은 설치를 두 번 하거나 설치기의 빗장(Mutex)에 걸린다.
# 1) 다른 autorun 또는 install 프로세스가 있으면 멎었나 잰다 — 멎었다고 가르지 못한 것이 하나라도 있으면 즉시 종료한다.
# 2) 다 멎었으면 거두고 제 일을 잇는다.
# 3) 최근 10분 내에 이미 성공적으로 완료되었으면 건너뛴다.
# ⚠ **「도는 것」과 「멎은 것」을 가른다** — 있나만 보면 설치 하나가 멎을 때 이 PC 의 자동 실행이 영구히 물러난다. 스케줄 작업은
#   `State: Ready` · `LastTaskResult: 0` 으로 초록이라 작업 쪽을 봐도 단서가 없다.
# 여기는 물을 사람이 없어 기계가 가린다(설치기의 빗장 칸은 PID 와 경과를 대고 사람에게 묻는다). 가르는 자는 둘이다 — 그 회차가
#   낸 글자가 한도를 넘게 안 자랐나, 그 프로세스와 자손이 CPU 를 쓰나. 둘 다 섰으면 멎은 것이다.
# ⚠ 기본값은 「안 거둔다」다 — 의심스러운 것을 거두면 빗장이 막으려던 반쪽 상태를 우리가 만든다. 그래서 가르지 못한 것은
#   물러난다. 글자를 내는 자리가 없는 회차(콘솔로 깐 설치)는 CPU 하나로 가르지 않고 늘 둔다.
$myPid = $PID
$myProc = Get-CimInstance Win32_Process -Filter "ProcessId = $myPid" -ErrorAction SilentlyContinue
$parentPid = if ($myProc) { $myProc.ParentProcessId } else { 0 }
# 「우리 엔진인가」는 엔진의 자(`Get-EngineKind`)를 떼어 와 가른다 — 설치 몸통의 겹침 찾기와 같은 자다(같은 규칙을 여기 옮겨 적으면
#   한쪽만 낡는다). 그 자가 우리 설치 몸통 · 자동 실행 몸통 · 설정 저장소의 배포를 다 알아보고, 같은 이름의 남 스크립트와 로그인 창 자식(`-GhLoginOnly`)은
#   뺀다. 떼어 올 엔진은 가장 높은 판 폴더의 몸통이다(아래 새 판 받기가 돌릴 그 몸통).
# ⚠ 못 들였으면 넓게 센다 — 명령줄에 세 이름(`install.ps1` · `autorun.ps1` · `deploy.ps1`)을 든 것을 다 우리 것으로 본다. 못 가른 것을 세는 쪽이
#   가드의 기본값(물러난다)과 같고, 그 판은 기록에 그렇다고 남는다.
# 거둔 뒤 다시 재는 자리도 같은 자로 잰다.
$engineRuleOk = $false
try {
  $ruleEngine = @(Find-Versions)[0]
  if ($ruleEngine) {
    $ruleNames = @('Get-EngineKind')
    $ruleDef = @(Get-EngineFunctionText (Join-Path $ruleEngine.FullName 'install.ps1') $ruleNames)
    if ($ruleDef.Count -eq 1) { . ([scriptblock]::Create($ruleDef[0])); $engineRuleOk = $true }
  }
} catch { $engineRuleOk = $false }
if (-not $engineRuleOk) { Log "! 실행 중인 설치를 구분하는 함수(Get-EngineKind)를 최신 버전 설치기에서 불러오지 못함 — 명령줄에 install.ps1 · autorun.ps1 · deploy.ps1 이 든 프로세스를 모두 셉니다" }
function Get-OtherEngines {
  @(Get-CimInstance Win32_Process -Filter "Name='powershell.exe' OR Name='pwsh.exe'" -ErrorAction SilentlyContinue |
    Where-Object { $_.ProcessId -ne $myPid -and $_.ProcessId -ne $parentPid -and $(
      if ($engineRuleOk) { [bool](Get-EngineKind $_) }
      else { "$($_.CommandLine)" -match '(?i)(install|autorun|deploy)\.ps1' -and "$($_.CommandLine)" -notlike '*-GhLoginOnly*' }) })
}
$otherEngines = @(Get-OtherEngines)

# 멎었다고 보는 한도 — 그 회차의 글자가 이 분을 넘게 안 자랐어야 고아로 본다. 사람이 묻는 창 앞에서
#   자리를 비운 설치를 멎은 것과 가를 길이 없어(관리자 승인 창은 그 프로세스 나무 밖에 뜬다) 점심 ·
#   회의만큼 비워도 안 걸리게 넉넉히 둔다.
$orphanMin = 180
# 한 번 재는 창과, 그 사이 프로세스 나무가 쓴 CPU 가 이 초를 넘으면 「움직였다」로 보는 값.
#   두 번 재어 견준다 — 한 번의 사진으로는 느린 것과 멎은 것이 같아 보인다.
$stallWindowSec = 20
$stallCpuSec    = 0.05
$taskkillExe    = Join-Path $env:SystemRoot 'System32\taskkill.exe'

# 지금 도는 프로세스 전부를 PID 로 찾는 표. 못 읽으면 던진다(부르는 쪽이 「못 쟀다」로 받는다).
function Get-ProcTable {
  $t = @{}
  foreach ($x in @(Get-CimInstance Win32_Process -ErrorAction Stop)) { $t[[int]$x.ProcessId] = $x }
  return $t
}

# 그 프로세스와 자손 — 자식은 부모보다 늦게 선 것만 잇는다. 부모 PID 만 따라가면 그 PID 를 앞서 쓴
#   죽은 부모의 자식(먼저 선 남)이 끼어, 재기에도 거두기에도 남이 든다.
# 내는 것 — Win32_Process 목록, 뿌리가 맨 앞. 뿌리가 표에 없으면 빈 목록.
function Get-Tree($Table, [int]$RootId) {
  $kids = @{}
  foreach ($x in $Table.Values) {
    $pp = [int]$x.ParentProcessId
    if (-not $kids.ContainsKey($pp)) { $kids[$pp] = New-Object System.Collections.ArrayList }
    [void]$kids[$pp].Add($x)
  }
  $tree = New-Object System.Collections.ArrayList
  $seen = @{}
  $todo = New-Object System.Collections.Queue
  if ($Table.ContainsKey($RootId)) { $todo.Enqueue($Table[$RootId]) }
  while ($todo.Count) {
    $n = $todo.Dequeue()
    $key = '{0}@{1}' -f $n.ProcessId, $n.CreationDate.Ticks
    if ($seen.ContainsKey($key)) { continue }
    $seen[$key] = $true
    [void]$tree.Add($n)
    if ($kids.ContainsKey([int]$n.ProcessId)) {
      foreach ($c in $kids[[int]$n.ProcessId]) {
        if ($c.ProcessId -ne $n.ProcessId -and $c.CreationDate -ge $n.CreationDate) { $todo.Enqueue($c) }
      }
    }
  }
  return @($tree)
}

# 그 프로세스와 자손의 CPU 초 — 설치는 일을 자식(git · npm · winget)에 맡기고 그 끝을 기다리므로,
#   제 CPU 만 보면 일하는 설치가 멎은 것으로 보인다.
# 내는 것 — @{ "<PID>@<시작 시각>" = CPU 초 }. 두 번 잰 것의 열쇠가 다르면 그 사이 자식이 서거나 졌다.
function Get-TreeCpu($Table, [int]$RootId) {
  $cpu = @{}
  foreach ($n in (Get-Tree $Table $RootId)) {
    # Win32_Process 의 두 시간은 100 나노초 단위다.
    $cpu['{0}@{1}' -f $n.ProcessId, $n.CreationDate.Ticks] = ([double]$n.KernelModeTime + [double]$n.UserModeTime) / 1e7
  }
  return $cpu
}

# 그 회차가 글자를 내는 자리 — 제 자리와 부모를 본다.
#   · 화면 껍데기는 몸통을 cmd 로 띄우며 출력을 `claude-setup-<번호>.out` 로 돌린다 — 그 경로는 cmd 의 명령줄에 든다
#   · 자동 실행은 설치의 출력을 제 기록에 받아 적고, 그 기록의 첫 줄에 제 PID 를 적는다(위 「시작」 줄)
# 그 프로세스가 서기 전에 쓰인 파일은 안 집는다 — 그 PID 를 앞서 쓴 남의 것이다.
# 내는 것 — 파일 경로, 없으면 $null(그 회차는 멎음을 가를 축이 없다).
function Find-RunOutput($Proc, $Table) {
  $logsByPid = @{}
  foreach ($l in @(Get-ChildItem -LiteralPath $logDir -Filter 'autorun-*.log' -File -ErrorAction SilentlyContinue)) {
    $head = Get-Content -LiteralPath $l.FullName -TotalCount 1 -Encoding UTF8 -ErrorAction SilentlyContinue
    if ("$head" -match '\(PID (\d+)\)') { $logsByPid[[int]$Matches[1]] = @($logsByPid[[int]$Matches[1]]) + $l.FullName }
  }
  $cur = $Proc
  for ($up = 0; $up -lt 2 -and $cur; $up++) {
    $files = @($logsByPid[[int]$cur.ProcessId])
    if ("$($cur.CommandLine)" -match '"([^"]*\\claude-setup-\d+\.out)"') { $files += $Matches[1] }
    foreach ($f in $files) {
      if (-not $f) { continue }
      $it = Get-Item -LiteralPath $f -ErrorAction SilentlyContinue
      if ($it -and $it.LastWriteTime -ge $cur.CreationDate) { return $it.FullName }
    }
    $next = $Table[[int]$cur.ParentProcessId]
    if (-not $next -or $next.CreationDate -gt $cur.CreationDate) { break }
    $cur = $next
  }
  return $null
}

# 한 프로세스의 사진 한 장 — 프로세스 표를 한 번 읽어 그것이 아직 그것인지, 그 회차가 글자를 내는 자리의 크기 · 고친 시각,
#   그 프로세스 나무의 CPU 를 담는다.
# 받는 것 — 그 프로세스(Win32_Process) · 글자를 내는 자리(앞 사진이 찾은 것 — 비었으면 이 사진이 찾는다).
# 내는 것 — @{ Here = 같은 PID 에 같은 시작 시각인가; Out = 글자를 내는 자리 또는 $null; Length · Written = 그 파일의 크기 ·
#   고친 시각; At = 잰 시각; Cpu = `Get-TreeCpu` 의 답 }. 없어졌으면 @{ Here = $false } 뿐이다. 표나 파일을 못 읽으면 던진다.
function Read-EngineSample($Proc, [string]$Out) {
  $t = Get-ProcTable
  $r = $t[[int]$Proc.ProcessId]
  if (-not $r -or $r.CreationDate -ne $Proc.CreationDate) { return @{ Here = $false } }
  if (-not $Out) { $Out = Find-RunOutput $r $t }
  $s = @{ Here = $true; Out = $Out }
  if ($Out) {
    $f = Get-Item -LiteralPath $Out -ErrorAction Stop
    $s.Length = $f.Length; $s.Written = $f.LastWriteTime
  }
  $s.At = Get-Date
  $s.Cpu = Get-TreeCpu $t ([int]$Proc.ProcessId)
  return $s
}

# 사진들로 판정한다 — 표도 파일도 시계도 안 읽는다. 「멎었다」는 그 회차의 글자가 한도를 넘게 안 자랐고, 두 사진 사이 프로세스
#   나무가 그대로이며 CPU 도 문턱만큼 안 움직였을 때뿐이다. 나머지는 다 「둔다」다.
# 받는 것 — 그 프로세스의 시작 시각 · 사진을 찍기 전의 시각 · 지금까지의 사진(`Read-EngineSample`, 0 ~ 2 장) · 한도(분) · CPU 문턱(초).
# 내는 것 — @{ Verdict = 'stalled' | 'hold' | 'gone'; Why = 로그에 적을 까닭 }. 사진이 더 있어야 가를 수 있으면 $null 이다 — 두 장이면
#   늘 판정을 낸다. 'gone' 은 재기 전이나 재는 사이에 끝난 것이다 — 일하는 것으로 세지 않고 목록에서 뺀다.
function Get-EngineVerdict([datetime]$Born, [datetime]$Now, $Samples, [double]$OrphanMin, [double]$CpuSec) {
  $Samples = @($Samples)
  if (-not $Samples.Count) {
    if (($Now - $Born).TotalMinutes -lt $OrphanMin) { return @{ Verdict = 'hold'; Why = "한도(${OrphanMin}분)가 안 됐다 — 안 잰다" } }
    return $null
  }
  $s1 = $Samples[0]
  if (-not $s1.Here) { return @{ Verdict = 'gone'; Why = '재기 전에 끝났다 (목록에서 뺀다)' } }
  if (-not $s1.Out) { return @{ Verdict = 'hold'; Why = '글자를 내는 자리가 없어 멎었나를 못 가른다 — 안 거둔다' } }
  $quietMin = ($s1.At - $s1.Written).TotalMinutes
  if ($quietMin -lt $OrphanMin) {
    return @{ Verdict = 'hold'; Why = ('글자가 {0}분 전에 자랐다 — 안 거둔다' -f [int]$quietMin) }
  }
  if ($Samples.Count -lt 2) { return $null }
  $s2 = $Samples[1]
  if (-not $s2.Here) { return @{ Verdict = 'gone'; Why = '재는 사이에 끝났다 (목록에서 뺀다)' } }
  if ($s2.Length -ne $s1.Length -or $s2.Written -ne $s1.Written) {
    return @{ Verdict = 'hold'; Why = '재는 사이에 글자가 자랐다 — 일하고 있다' }
  }
  $c1 = $s1.Cpu; $c2 = $s2.Cpu
  $moved = 0.0
  $changed = $c1.Count -ne $c2.Count
  foreach ($k in $c1.Keys) {
    if ($c2.ContainsKey($k)) { $moved += $c2[$k] - $c1[$k] } else { $changed = $true }
  }
  if ($changed) { return @{ Verdict = 'hold'; Why = '재는 사이에 자식이 서거나 졌다 — 일하고 있다' } }
  if ($moved -ge $CpuSec) {
    return @{ Verdict = 'hold'; Why = ('재는 사이에 프로세스 나무의 CPU 가 {0:N2}초 움직였다 — 일하고 있다' -f $moved) }
  }
  return @{ Verdict = 'stalled'; Why = ('글자가 {0}분째 안 자라고 프로세스 나무({1}개)의 CPU 도 안 움직인다 (멎은 것으로 본다)' -f [int]$quietMin, $c2.Count) }
}

# 한 프로세스를 재어 판정한다 — 판정(`Get-EngineVerdict`)이 사진을 더 달라는 동안 사진(`Read-EngineSample`)을 찍고, 둘째 사진은
#   재는 창(`$stallWindowSec`)을 둔 뒤에 찍는다.
# 내는 것 — `Get-EngineVerdict` 의 판정. 사진을 못 찍으면 「둔다」다.
function Measure-Engine($Proc) {
  try {
    $samples = @()
    while (-not ($v = Get-EngineVerdict $Proc.CreationDate (Get-Date) $samples $orphanMin $stallCpuSec)) {
      if ($samples.Count) { Start-Sleep -Seconds $stallWindowSec }
      $out = if ($samples.Count) { $samples[0].Out } else { '' }
      $samples += , (Read-EngineSample $Proc $out)
    }
    return $v
  } catch {
    # 못 재면 안 거둔다 — 못 본 것을 끝내지 않는다(사람용 가드와 같은 규율).
    return @{ Verdict = 'hold'; Why = "못 쟀다 — 안 거둔다 ($(($_.Exception.Message -split '\r?\n')[0]))" }
  }
}

# 그것이 아직 있나 — 같은 PID 에 같은 시작 시각이어야 그것이다. 못 재면 있는 것으로 본다.
function Test-Alive($Proc) {
  try {
    $now = Get-CimInstance Win32_Process -Filter "ProcessId = $([int]$Proc.ProcessId)" -ErrorAction Stop
    return [bool]($now -and $now.CreationDate -eq $Proc.CreationDate)
  } catch { return $true }
}

# 멎은 것 하나를 나무째 거두고, 끄는 명령의 답이 아니라 **다시 잰 것**으로 답한다.
# ⚠ 끄는 명령의 성공을 믿지 않는다 — `Stop-Process -Force` 가 성공을 돌려주고도 프로세스가 목록에 남을 수 있다. `taskkill` 은
#   져도 안 던지므로 종료코드를 읽는다.
# ⚠ 끄는 것은 지금 재어 시작 시각으로 확인한 나무(`Get-Tree`)의 PID 하나하나다 — `taskkill /T` 는 부모 PID 만
#   따라가 그 PID 를 앞서 쓴 죽은 부모의 자식(먼저 선 남)까지 끈다. 뿌리를 먼저 끈다 — 자식부터 끄면 그 끝을
#   기다리던 뿌리가 다음 걸음으로 가 새 자식을 띄운다. 하나마다 끄기 직전에 아직 그것인지 다시 본다.
# 내는 것 — @{ Gone = 다시 쟀을 때 뿌리가 없나; Why = 진 명령과 그 말의 첫 줄 }. 다시 재지 못하면 남은 것으로 본다.
function Stop-Engine($Proc) {
  # 먼저 거둔 나무에 딸려 이미 끝났으면 끄지 않는다 — 그 PID 를 남이 물려받았을 수 있다.
  if (-not (Test-Alive $Proc)) { return @{ Gone = $true; Why = '끄기 전에 이미 없었다' } }
  $why = @()
  $tree = @()
  try { $tree = @(Get-Tree (Get-ProcTable) ([int]$Proc.ProcessId)) } catch { $why += "나무를 못 읽어 뿌리만 끈다 — $(($_.Exception.Message -split '\r?\n')[0])" }
  if (-not $tree) { $tree = @($Proc) }
  foreach ($n in $tree) {
    if (-not (Test-Alive $n)) { continue }
    $nid = [int]$n.ProcessId
    try { & $taskkillExe /PID $nid /F 2>$null | Out-Null; if ($LASTEXITCODE -ne 0) { $why += "taskkill 이 $LASTEXITCODE 로 끝났다 (PID $nid)" } } catch { $why += "taskkill 을 못 불렀다 (PID $nid) — $(($_.Exception.Message -split '\r?\n')[0])" }
    if (Test-Alive $n) {
      try { Stop-Process -Id $nid -Force -ErrorAction Stop } catch { $why += "Stop-Process (PID $nid) — $(($_.Exception.Message -split '\r?\n')[0])" }
    }
  }
  $gone = $false
  for ($i = 0; $i -lt 6; $i++) {
    if (-not (Test-Alive $Proc)) { $gone = $true; break }
    Start-Sleep -Milliseconds 500
  }
  return @{ Gone = $gone; Why = ($why -join ' · ') }
}

# ── 밤 회차와 로그온 회차가 겹치면 한쪽으로 기운다 ──────────────────────────────
# 밤 회차는 고아 한도(`$orphanMin`)보다 어린 것이 돌고 있으면 재지도 거두지도 않고 물러난다 — 그날 몫은 다른 회차가 든다. 그보다
#   늙은 것만 있으면 아래 가드로 가 멎었나 재고 거둔다 — 안 그러면 다시 부팅하지 않는 PC 에서 멎은 설치를 아무도 안 거둔다
#   (작업이 시간 한도로 끝나도 머리 없는 콘솔 밑의 손자는 남는다).
# 로그온 회차가 막 선 밤 회차만 만나면 그것이 끝나기를 잠깐 기다린다. 부팅 뒤에는 놓친 밤 회차와 로그온 회차가 몇 초 사이로
#   서는데, 밤 회차는 자리가 다르면 몇 초 안에 건너뛰고 자리를 바꿀 수 있는 것은 로그온 회차뿐이다 — 둘 다 물러나면 그날 아무도
#   안 돈다. 기다려도 남아 있으면 밤 회차가 설치를 하는 중이고, 아래 가드가 로그온 회차를 물린다.
$nightYoungSec = 120
$nightWaitSec  = 30
$youngOthers = @($otherEngines | Where-Object { ((Get-Date) - $_.CreationDate).TotalMinutes -lt $orphanMin })
if ($Night -and $youngOthers) {
  Log "다른 자동 실행 또는 설치가 진행 중이라 야간 실행을 중단합니다 ($($youngOthers.ProcessId -join ', '))."
  exit 0
}
# 막 선 밤 회차만 돌면 끝나기를 잠깐 기다리고 겹친 엔진을 다시 센다
# 남기는 이름 — `$otherEngines`
function Wait-YoungNight {
if ($otherEngines) {
  $youngNight = @($otherEngines | Where-Object {
    "$($_.CommandLine)" -match '\s-Night(\s|$)' -and ((Get-Date) - $_.CreationDate).TotalSeconds -lt $nightYoungSec })
  if ($youngNight.Count -eq $otherEngines.Count) {
    Log "방금 시작된 야간 실행이 있습니다 ($($youngNight.ProcessId -join ', ')) — 끝나기를 최대 ${nightWaitSec}초 기다립니다."
    $waitUntil = (Get-Date).AddSeconds($nightWaitSec)
    while ((Get-Date) -lt $waitUntil -and @($youngNight | Where-Object { Test-Alive $_ }).Count) { Start-Sleep -Milliseconds 500 }
    $otherEngines = @(Get-OtherEngines)
  }
}
}
. Wait-YoungNight

if ($otherEngines) {
  Log "다른 자동 실행 또는 설치 프로세스가 있습니다 ($($otherEngines.ProcessId -join ', ')). 멈춘 상태인지 확인합니다..."
  $stalled = @()
  $held    = @()
  foreach ($e in $otherEngines) {
    $m = Measure-Engine $e
    $ageMin = [int]((Get-Date) - $e.CreationDate).TotalMinutes
    Log "  PID $($e.ProcessId) · $($e.CreationDate.ToString('HH:mm:ss')) 시작 · ${ageMin}분째 — $($m.Why)"
    if ($m.Verdict -eq 'stalled') { $stalled += $e }
    elseif ($m.Verdict -ne 'gone') { $held += $e }
  }

  # 멎었다고 가르지 못한 것이 하나라도 있으면 물러난다 — 겹치면 반쪽 상태가 남는다.
  if ($held) {
    Log "멈췄다고 판단할 수 없는 프로세스가 $($held.Count)개 있어 겹치지 않도록 중단합니다 ($($held.ProcessId -join ', '))."
    exit 0
  }

  if ($stalled) {
    # 다 멎었으면 거두고 잇는다. 「거뒀다」는 다시 재어 없을 때만 적는다(위 `Stop-Engine`).
    foreach ($e in $stalled) {
      $k = Stop-Engine $e
      $said = if ($k.Why) { " ($($k.Why))" } else { '' }
      if ($k.Gone) { Log "  PID $($e.ProcessId) 종료함 — 다시 확인하니 없음$said" }
      else { Log "  ! PID $($e.ProcessId) 종료하지 못함 — 다시 확인해도 있음$said" }
    }
    # 거둔 뒤 가드가 보는 것 전부를 다시 잰다 — 거두는 사이 새로 선 것도 여기서 걸린다.
    $stillThere = @(Get-OtherEngines)
    if ($stillThere) {
      Log "! 종료한 뒤 다시 확인했지만 $($stillThere.Count)개가 남아 있습니다 ($($stillThere.ProcessId -join ', ')). 중단합니다 — 다음 자동 실행 때 다시 확인합니다."
      exit 0
    }
    Log "멈춘 프로세스를 모두 종료했습니다. 자동 실행을 계속합니다."
  } else {
    Log "확인하는 동안 모두 끝났습니다. 자동 실행을 계속합니다."
  }
}

if (Test-Path -LiteralPath $stampFile) {
  try {
    $lastRun = [datetime](Get-Content -LiteralPath $stampFile -Encoding UTF8 -ErrorAction Stop)
    $elapsed = (Get-Date) - $lastRun
    if ($elapsed.TotalMinutes -ge 0 -and $elapsed.TotalMinutes -lt 10) {
      Log "최근 $([int]$elapsed.TotalMinutes)분 전에 이미 자동 실행이 완료되었습니다. 건너뜁니다."
      exit 0
    }
  } catch { }
}

$versionDirs = Find-Versions

if (-not $versionDirs) {
  Log "! 설치본 폴더를 찾지 못했습니다"
  exit 1
}

# 새 판을 받기 **전에** 지금 가장 높은 판의 짐을 한 번 짚는다 — 아래 갱신 칸이 `#update-repo` 를 여기서 읽는다. 그 줄은 짐의
#   사실이라 짐에서 읽는다 — 뿌리에는 사람이 고른 것의 기록만 산다(설치기의 「회차를 넘기는 기록의 자리」).
$targetEnvProbe = Join-Path $versionDirs[0].FullName 'install.env'

# ── 하루 한 번 · 자리 — 밤 회차는 자리를 안 바꾼다 ────────────────────────────
# 「지난 설치의 자리」는 설치가 남긴 `.autorun-site` 다 — `inside` · `outside`, 자리에 기대는 걸음을 도는 동안은 `switching`. 사람이
#   누른 설치도 적는다.
# 「지금 자리」는 다음에 돌 엔진의 자리 재기(`Read-Directive` · `Test-Reach` · `Measure-Site`)를 떼어 와 잰다 — 설치 · 설치 창과 같은
#   자다(같은 규칙을 여기 옮겨 적으면 한쪽만 낡는다). 떼어 온 셋은 알려진 답으로 먼저 시험하고, 못 들였거나 시험에 지면 `unmeasured` 다.
#   짐의 `#site-probe` 가 없거나 꼴이 틀리면 `broken` 이고 그 까닭을 빨간 줄로 남긴다 — 그 짐의 설치도 같은 까닭으로 멈춘다.
# 가름 —
#   · 밤 회차: 지금 자리가 잰 값(`inside` · `outside`)이고 지난 설치와 같을 때만 잇고, 그 자리를 박는다(아래 「자리를 박는다」).
#     나머지는 아무것도 안 바꾸고 건너뛴다 — 집에서 깨어 있는 회사 노트북이 사외로 읽어 게이트웨이 값을 걷으면 다음 날 회사에서 그
#     값 없이 서기 때문이다
#   · 로그온 회차: 오늘 끝났으면 건너뛰되, 지금 자리를 재어 지난 설치와 다를 때만 다시 돈다 — 자리를 바꾸는 것은 로그온 회차와
#     사람이 누른 설치의 몫이다. 못 쟀으면 건너뛴다
#   · 지난 설치가 사내였던 로그온 회차: 「사외」로 읽히면 프로브에 닿을 때까지 @@SITEWAIT@@ 초까지 다시 잰다 — 로그온 바로 뒤는 망이
#     덜 서 있어 사내 PC 도 「사외」로 읽히고, 그 판정으로 설치가 돌면 게이트웨이 값을 걷는다. 기다림은 끝 시각으로 센다. 끝까지
#     안 닿으면 「사외」 그대로 간다(사내 노트북을 집에서 켠 판). 뒤의 설치는 제 손으로 다시 재므로 여기서 박지 않는다
$siteFile = Join-Path $setupRoot '.autorun-site'
$siteWord = @{ inside = '사내'; outside = '사외'; switching = '전환 중 멈춤'; unmeasured = '확인하지 못함'; broken = '판단하지 못함' }

$siteLast = ''
if (Test-Path -LiteralPath $siteFile) {
  try { $siteLast = (Get-Content -LiteralPath $siteFile -Raw -Encoding UTF8 -ErrorAction Stop).Trim() } catch { $siteLast = '' }
}

# 재는 값 파일은 지금 가장 높은 판의 짐(`install.env`)이다 — 설치(그 판의 몸통)도 프로브를 제 짐에서 읽는다. 아래 새 판 받기가
#   판을 바꾸면 설치는 새 짐의 프로브를 읽고, 밤 회차는 여기서 잰 자리를 박아 넘긴다(`#site`) — 설치는 다시 재고, 박은 자리와 다르면
#   아무것도 안 심고 멈춘다(밤 회차는 자리를 안 바꾼다). 파일을 못 읽으면 못 잰 것이다.
$siteEnv = Join-Path $versionDirs[0].FullName 'install.env'
$siteNow = ''
$siteHold = (-not $Night) -and $siteLast -eq 'inside'
# 지금 자리를 엔진의 자로 잰다 — 떼어 온 손을 먼저 시험하고, 사내였던 로그온 회차는 망을 기다린다
# 남기는 이름 — `$siteNow`
function Measure-SiteNow {
if ($Night -or $doneToday -or $siteHold) {
  $siteNow = 'unmeasured'
  $siteWhy = ''
  $defs = $null
  try { $defs = @(Get-EngineFunctionText (Join-Path $versionDirs[0].FullName 'install.ps1') @('Read-Directive', 'Test-Reach', 'Measure-Site')) } catch { $defs = $null }
  if ($defs.Count -eq 3) {
    # 이 스크립트 범위에 선다 — 함수 안에서 세우면 그 함수가 끝날 때 같이 사라진다.
    foreach ($d in $defs) { try { . ([scriptblock]::Create($d)) } catch { } }
    $selfOk = $false
    $selfFile = Join-Path $setupRoot ".autorun-selftest-$PID.env"
    $selfL = $null
    try {
      Set-Content -LiteralPath $selfFile -Value @('#autorun-selftest = ok') -Encoding UTF8 -ErrorAction Stop
      $selfL = New-Object Net.Sockets.TcpListener([Net.IPAddress]::Loopback, 0)
      $selfL.Start()
      $selfAt = '127.0.0.1:' + $selfL.LocalEndpoint.Port
      $selfOk = ((Read-Directive $selfFile 'autorun-selftest') -eq 'ok') -and ((Test-Reach $selfAt) -eq $true) -and
                ((Measure-Site $selfAt).Site -eq 'inside')
    } catch { $selfOk = $false } finally {
      if ($selfL) { $selfL.Stop() }
      Remove-Item -LiteralPath $selfFile -Force -ErrorAction SilentlyContinue
    }
    if ($selfOk) {
      $fact = $null
      $probe = ''
      try { $probe = Read-Directive $siteEnv 'site-probe'; $fact = Measure-Site $probe } catch { $fact = $null }
      if ($siteHold -and $fact -and $fact.Site -eq 'outside') {
        Log "사내 확인 주소에 아직 닿지 않음 — 네트워크 연결을 기다립니다 (최대 @@SITEWAIT@@초)"
        $holdEnd = (Get-Date).AddSeconds([int]'@@SITEWAIT@@')
        while ($fact.Site -eq 'outside' -and (Get-Date) -lt $holdEnd) {
          Start-Sleep -Seconds 2
          try { $fact = Measure-Site $probe } catch { $fact = $null; break }
        }
      }
      if ($fact -and $fact.Site) { $siteNow = $fact.Site }
      elseif ($fact) { $siteNow = 'broken'; $siteWhy = $fact.Why }
    }
  }
  $nowSaid  = if ($siteWord[$siteNow]) { $siteWord[$siteNow] } else { $siteNow }
  $lastSaid = if ($siteWord[$siteLast]) { $siteWord[$siteLast] } elseif ($siteLast) { $siteLast } else { '기록 없음' }
  Log "네트워크 환경 — 현재 $nowSaid · 지난 설치 $lastSaid"
  if ($siteWhy) { Log "! 네트워크 환경을 판단하지 못함 — $siteWhy · 이 설치 패키지로 설치해도 같은 이유로 중단됩니다 (설치 파일을 새로 받으세요)" }
}
}
. Measure-SiteNow
$measured = ($siteNow -eq 'inside' -or $siteNow -eq 'outside')
$sameSite = $measured -and ($siteNow -eq $siteLast)

$pinSite = ''
if ($doneToday -and -not ($measured -and -not $sameSite)) {
  Log "오늘 이미 자동 실행이 끝났습니다 ($($doneAt.ToString('HH:mm'))). 건너뜁니다."
  exit 0
}
if ($Night) {
  if (-not $sameSite) {
    Log "야간 실행은 네트워크 환경을 바꾸지 않습니다 — 현재 네트워크 환경이 지난 설치와 같은지 확인되지 않아 아무것도 바꾸지 않고 건너뜁니다 (네트워크 환경은 로그온 실행이나 설치 창에서 바뀝니다)."
    exit 0
  }
  if ($siteNow -eq 'inside' -or $siteNow -eq 'outside') { $pinSite = $siteNow }
}

# 진행 창 — 머리 없는 콘솔로 뜬 로그온 회차(문지기가 `PAISETUP_AUTORUN_VIEWER=1` 을 넘긴다)는 제 창이 없다. 설치를 실제로 할 때만
#   — 가드 · 하루 한 번 · 자리를 다 지난 여기서, 새 판을 받기 전에 — 곁의 진행 창(`@@PROGRESS@@` · 설치기가 이 몸통과 함께 쓴다)을
#   띄운다. 그 창이 이 회차의 기록을 따라 읽어 걸음과 끝만 보이고 제풀에 닫힌다 — 여기서는 띄우기만 하고 기다리지도 끄지도 않는다.
#   건너뛰는 회차와 밤 회차는 아무 창도 안 띄운다.
# 창의 명령 줄에는 `autorun.ps1` · `install.ps1` 이 없다 — 있으면 가드들이 그 창을 설치로 센다.
# 콘솔 없이(`CREATE_NO_WINDOW`) 앞으로 안 가져오며(`SW_SHOWNOACTIVATE`) 띄운다 — 일하는 사람의 입력을 빼앗지 않는다. `Start-Process` 로는
#   못 한다: 숨김 창은 Windows Terminal 이 기본 터미널인 PC 에서 번쩍 뜨고, 보이기 값은 앞 창을 빼앗는다. 그래서 `CreateProcess` 에
#   깃발과 보이기 값을 직접 넘긴다.
# 못 띄우면 창 없이 잇는다 — 기록은 그대로 쓰고, 못 띄운 까닭을 기록에 한 줄 남긴다.
$progressAsked = (-not $Night -and $env:PAISETUP_AUTORUN_VIEWER -eq '1')
# 진행 창을 콘솔 없이 · 앞으로 안 가져오며 띄운다
# 남기는 이름 — 없음
function Start-ProgressWindow {
if ($progressAsked) {
  try {
    $progressScript = Join-Path $setupRoot '@@PROGRESS@@'
    if (-not (Test-Path -LiteralPath $progressScript)) { throw "진행 창 스크립트 없음 ($progressScript)" }
    Add-Type -ErrorAction Stop -Namespace PAISetup -Name Progress -MemberDefinition @"
[System.Runtime.InteropServices.StructLayout(System.Runtime.InteropServices.LayoutKind.Sequential, CharSet = System.Runtime.InteropServices.CharSet.Unicode)]
public struct SI { public int cb; public string r; public string d; public string t; public int x; public int y; public int xs; public int ys; public int xc; public int yc; public int fa; public int flags; public short show; public short r2; public System.IntPtr r3; public System.IntPtr i; public System.IntPtr o; public System.IntPtr e; }
[System.Runtime.InteropServices.StructLayout(System.Runtime.InteropServices.LayoutKind.Sequential)]
public struct PI { public System.IntPtr hp; public System.IntPtr ht; public int pid; public int tid; }
[System.Runtime.InteropServices.DllImport("kernel32.dll", SetLastError = true, CharSet = System.Runtime.InteropServices.CharSet.Unicode)]
static extern bool CreateProcess(string app, System.Text.StringBuilder cmd, System.IntPtr pa, System.IntPtr ta, bool inherit, uint flags, System.IntPtr env, string dir, ref SI si, out PI pi);
[System.Runtime.InteropServices.DllImport("kernel32.dll")] static extern bool CloseHandle(System.IntPtr h);
// 콘솔 없이(CREATE_NO_WINDOW), 앞으로 안 가져오며(STARTF_USESHOWWINDOW · SW_SHOWNOACTIVATE) 띄운다. 내는 것 — PID, 못 띄우면 0.
public static int StartQuiet(string app, string cmd) {
  SI si = new SI(); si.cb = System.Runtime.InteropServices.Marshal.SizeOf(si); si.flags = 1; si.show = 4;
  PI pi;
  if (!CreateProcess(app, new System.Text.StringBuilder(cmd), System.IntPtr.Zero, System.IntPtr.Zero, false, 0x08000000, System.IntPtr.Zero, null, ref si, out pi)) return 0;
  CloseHandle(pi.ht); CloseHandle(pi.hp); return pi.pid;
}
"@
    # 몸통 PID 를 넘긴다 — 창은 이 회차가 끝나면 따라 끝난다. 지금 판을 넘긴다 — 창이 「지금 판 → 새 판」을 그 판과 기록의 판으로 짓는다.
    $progExe = Join-Path $env:SystemRoot 'System32\WindowsPowerShell\v1.0\powershell.exe'
    $progCmd = '"{0}" -NoProfile -ExecutionPolicy Bypass -File "{1}" -Log "{2}" -WatchPid {3} -From "{4}"' -f
                 $progExe, $progressScript, $logFile, $PID, $versionDirs[0].Name
    if (-not [PAISetup.Progress]::StartQuiet($progExe, $progCmd)) { throw "CreateProcess 실패 ($([Runtime.InteropServices.Marshal]::GetLastWin32Error()))" }
  } catch {
    Log "진행 창을 열지 못함 — 창 없이 계속합니다 ($(($_.Exception.Message -split '\r?\n')[0]))"
  }
}
}
. Start-ProgressWindow
Remove-Item Env:PAISETUP_AUTORUN_VIEWER -ErrorAction SilentlyContinue

# ── 설치본 자신을 새 릴리스로 간다 ───────────────────────────────────────────
# 제품만 올리고 설치본은 그대로 두면 한 번 깐 기계가 그 판에 영영 묶인다 — 사람이 `Setup.exe` 를 누르기 전까지.
# ⚠ **`Setup.exe` 를 「푸는 자」로만 쓴다** — 그것은 짐을 `<판>\` 에 푼 뒤에 설치 화면을 띄우고 기다리지 않고 나간다(`Setup.c`
#   맨 끝 곁말). 설치를 맡기면 이 스크립트는 끝난 줄 알고 「완료」를 찍는다 — 거짓 초록이다. `-Unattended` 가 화면을 창 없이 바로
#   나가게 하고, 그 판으로 설치하는 것은 아래 원래 걸음이 든다.
# 못 물은 것을 최신으로 읽지 않는다 — 막힌 망에서는 조용히 지나가되 로그에는 적는다. 아무도 안 보는 자리라 여기 안 적으면
#   어디에도 안 남는다.
$updRepo = ''
if (Test-Path -LiteralPath $targetEnvProbe) {
  foreach ($ln in (Get-Content -LiteralPath $targetEnvProbe -Encoding UTF8 -ErrorAction SilentlyContinue)) {
    if ($ln -match '^\s*#update-repo\s*=\s*(\S+)') { $updRepo = $Matches[1]; break }
  }
}
$updLib = Join-Path $versionDirs[0].FullName 'update-check.ps1'
if ($updRepo -and (Test-Path -LiteralPath $updLib)) {
  $mine = $versionDirs[0].Name
  try { . $updLib } catch { }
  $probe = $null
  try { $probe = Measure-NewerRelease -Repo $updRepo -Mine $mine } catch { }
  if (-not $probe) { $probe = @{ State = 'unmeasured'; Why = '확인 함수(Measure-NewerRelease)를 실행하지 못함' } }
  if ($probe.State -eq 'latest') {
    Log "현재 버전으로 진행 ($mine) — 최신 버전"
  } elseif ($probe.State -eq 'no-asset') {
    Log "! 현재 버전으로 진행 ($mine) — $($probe.Why)"
  } elseif ($probe.State -ne 'newer') {
    Log "! 현재 버전으로 진행 ($mine) — 새 버전을 확인하지 못함: $($probe.Why)"
  } else {
    $found = $probe.Found
    Log "새 판 $($found.Ver) 을 받는다 (지금 $mine · 릴리스 $($found.Rel))"
    $v = $null
    try { $v = Get-VerifiedSetup -Found $found } catch { }
    if (-not $v -or -not $v.Ok) {
      $why = '알 수 없음'
      if ($v) { $why = "$($v.Status) — $($v.Detail)" }
      Log "! 새 버전을 설치하지 않음: $why"
    } else {
      Log "파일 해시 일치 ($($v.Have)) — 압축을 풉니다"
      try {
        $pr = Start-Process -FilePath $v.Path -ArgumentList '-Unattended' -Wait -PassThru -ErrorAction Stop
        if ($pr.ExitCode -ne 0) { Log "! 압축 풀기가 종료 코드 $($pr.ExitCode) 로 끝남 — 이전 버전으로 진행" }
      } catch { Log "! 압축 풀기를 시작하지 못함: $($_.Exception.Message)" }
      Remove-Item -LiteralPath $v.Path, "$($v.Path).sha256" -Force -ErrorAction SilentlyContinue
      # 푼 판이 섰나는 **다시 세어** 안다 — 「띄웠다」와 「풀렸다」는 다른 명제다.
      $versionDirs = Find-Versions
      if (-not $versionDirs) { Log "! 설치본 폴더를 찾지 못했습니다"; exit 1 }
      if ($versionDirs[0].Name -eq $mine) { Log "! 새 버전 압축이 풀리지 않음 — $mine 으로 진행" }
      else { Log "새 버전으로 진행: $($versionDirs[0].Name)" }
    }
  }
}

$targetEngine = Join-Path $versionDirs[0].FullName 'install.ps1'

# 설치에 넘기는 것은 밤 회차가 박은 자리뿐이다. 짐의 줄은 설치가 제 짐에서 읽고, 사람이 고른 것은 설치가 기록에서 읽는다(설치기의
#   「회차를 넘기는 기록의 자리」) — 여기서 넘기면 넘긴 판의 사본이 다음 판에도 따라간다.
# 밤 회차가 잰 자리를 박는다 — `#site` 한 줄만 든 값 파일을 넘긴다. 설치는 그 줄과 제가 다시 잰 자리가 다르면 멈춘다. 못 박으면
#   자리를 바꿀 수 있으므로 건너뛴다.
$runArgs = @()
$pinned  = ''
if ($pinSite) {
  try {
    $pinned = Join-Path $setupRoot '.autorun-night.env'
    Set-Content -LiteralPath $pinned -Value @("#site = $pinSite") -Encoding UTF8 -ErrorAction Stop
    $runArgs = @('-EnvFile', $pinned)
    Log "네트워크 환경을 $($siteWord[$pinSite])로 고정하고 계속합니다."
  } catch {
    Log "! 네트워크 환경을 고정한 설정 파일을 만들지 못함 — 네트워크 환경이 바뀔 수 있어 건너뜁니다 ($(($_.Exception.Message -split '\r?\n')[0]))"
    exit 0
  }
}

# `-NoUpgrade` 를 안 준다 — 올리는 것이 이 자동 실행이 사는 까닭이다.
# ⚠ **`*>>` 로 안 붙인다** — 그 리다이렉션은 UTF-16 으로 써서 UTF-8 인 `Log` 줄과 한 파일에 섞이고 설치 출력만 깨진다. 한 줄씩
#   받아 같은 자로 적는다.
# ⚠ **자식의 말을 받는 인코딩을 UTF-8 로 세운다**(`$OutputEncoding` · `[Console]::OutputEncoding`) — 파워셸은 자식이 보낸 바이트를
#   `[Console]::OutputEncoding`(한국어 윈도우에서 CP949)으로 풀어 문자열을 만드는데, 자식(`install.ps1`)은 UTF-8 로 말해 첫 바이트가
#   그 자리에서 `?` 로 바뀌고 되살릴 수 없다. 파일은 UTF-8 로 멀쩡히 저장돼 글자만 죽는다 — 창이 닫힌 뒤 남는 것은 이 로그뿐이다.
$OutputEncoding = [System.Text.Encoding]::UTF8
try { [Console]::OutputEncoding = [System.Text.Encoding]::UTF8 } catch { }

Log "install.ps1 실행: $($versionDirs[0].Name)  $($runArgs -join ' ')"
# 밤 회차라는 것은 이 프로세스의 환경변수로만 넘긴다 — 설치가 사람을 부르는 걸음(로그인 · 알림 창 · 「제공기능」)을 이 값으로 건너뛴다.
#   git · gh 도 묻지 않게 한다 — 자격 창(Git Credential Manager)이나 묻는 줄에서 사람 없이 멎지 않고 바로 지게 한다.
if ($Night) {
  $env:PAISETUP_AUTORUN_NIGHT = '1'
  $env:GIT_TERMINAL_PROMPT    = '0'
  $env:GCM_INTERACTIVE        = 'never'
  $env:GH_PROMPT_DISABLED     = '1'
}
# ⚠ **자식의 stderr 도 같은 줄로 받는다(`2>&1`)** — 잡히지 않은 예외로 죽은 설치는 그 글을 stderr 로만 내므로, 안 받으면 로그에
#   종료 코드만 남는다. 이 부름만 `Continue` 아래서 돈다 — 이 몸통의 `SilentlyContinue` 아래서는 `2>&1` 이 stderr 줄을 로그에도
#   창에도 안 남기고 버린다. 그 줄은 오류 레코드로 오지만 `Stop` 이 아니라 회차를 안 끊는다(설치기의 `2>&1` 금지는 `Stop` 아래 이야기다).
#   `Continue` 는 같은 줄에서 세운다 — 배포본 뽑기의 건넴 전 문이 같은 줄만 보고 `2>&1` 을 살린다.
& { $ErrorActionPreference = 'Continue'; & powershell.exe -NoProfile -ExecutionPolicy Bypass -File $targetEngine -Yes -NoLaunch @runArgs 2>&1 } |
  ForEach-Object {
    Write-Host $_
    try { [IO.File]::AppendAllText($logFile, [string]$_ + "`r`n", [System.Text.Encoding]::UTF8) } catch { }
  }
$rc = $LASTEXITCODE
if ($pinned) { Remove-Item -LiteralPath $pinned -Force -ErrorAction SilentlyContinue }
foreach ($ev in 'PAISETUP_AUTORUN_NIGHT', 'GIT_TERMINAL_PROMPT', 'GCM_INTERACTIVE', 'GH_PROMPT_DISABLED') {
  if ($Night) { Remove-Item "Env:$ev" -ErrorAction SilentlyContinue }
}
Log "=== PAISetup 자동 실행 완료 (코드 $rc) ==="
try { [IO.File]::WriteAllText($lastFile, ("{0} {1} 코드 {2}" -f (Get-Date -Format 'yyyy-MM-dd HH:mm'), $runKind, $rc), [System.Text.Encoding]::UTF8) } catch { }

if ($rc -eq 0) {
  try { [IO.File]::WriteAllText($stampFile, (Get-Date -Format 'o'), [System.Text.Encoding]::UTF8) } catch { }
}

# 끝 말을 잠깐 두는 것은 보이는 콘솔로 뜬 회차뿐이다 — 진행 창을 부른 회차는 머리 없는 콘솔이라 볼 사람이 없고, 끝은 그 창이 든다.
if (-not $progressAsked -and [Environment]::UserInteractive) {
  Write-Host ''
  Write-Host '  PAISetup 자동 동기화가 완료되었습니다. 3초 후 창이 닫힙니다...' -ForegroundColor Green
  Start-Sleep -Seconds 3
}

# 설치본 폴더를 정리한다 — 압축 해제는 새 폴더만 만들므로, 남은 폴더를 두면 설치본마다 쌓인다.
# ⚠ **다 끝난 뒤에 지운다** — 앞에 두면 방금 부를 판을 지울 수 있다.
# 복구할 수 있도록 설치본 세 개를 남긴다.
# ⚠ 방금 돈 판은 이름이 아니라 자리로 뺀다 — 새 판을 푼 뒤 다시 센 목록에서 그것이 첫째라고 믿지 않는다.
# 남기는 이름 — 없음
function Remove-OldSetups {
try {
  $keepVersions = 3
  $stale = Find-Versions | Select-Object -Skip $keepVersions |
           Where-Object { $_.FullName -ne $versionDirs[0].FullName }
  foreach ($d in $stale) {
    Remove-Item -LiteralPath $d.FullName -Recurse -Force -ErrorAction SilentlyContinue
    if (Test-Path -LiteralPath $d.FullName) { Log "! 이전 버전을 지우지 못함 (사용 중일 수 있음): $($d.Name)" }
    else { Log "이전 버전 정리함: $($d.Name)" }
  }
} catch { }
}
. Remove-OldSetups
