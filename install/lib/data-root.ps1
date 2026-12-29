#region 데이터 자리 — 사내 PC 의 회사 스킬 데이터를 D 드라이브의 한 뿌리(`PAISETUP_DATA_ROOT`)에 모으고, C 에 쌓인 것을 한 번 옮긴다

# 회사 스킬은 데이터 자리를 저마다 정한다 — 사용자 환경의 데이터 뿌리가 있으면 그 아래 제 이름의 폴더, 없으면 `%LOCALAPPDATA%` · 홈 아래의
#   옛 자리다(스킬마다 제 환경 변수가 그보다 이긴다). 사내 PC 는 C 가 좁고 고를 곳이 D 하나라 설치가 묻지 않고 뿌리를 `D:\paisetup-data` 로
#   심는다. 사외 PC · 고정 D 가 없는 사내 PC 는 안 심고 그렇다고 한 줄 남긴다.
# 뿌리는 옮기기가 끝난 뒤에 심는다 — 먼저 심으면 스킬이 빈 새 자리를 읽어 원장 · 비서 기록이 둘로 갈린다. 옮기기는 다 아니면 하나도 안
#   한다: 한 자리라도 쓰는 중이면 아무것도 안 옮기고 그렇다고 말한다 — 다음 설치(로그온 · 밤 자동 실행)가 다시 옮긴다.
# 옛 자리에는 새 자리를 가리키는 이음(junction)을 남긴다 — 옛 절대 경로를 든 것(설치 전에 뜬 세션 · 앱의 환경, 걸린 작업의 명령줄, 열린
#   보고 창, 파일 안에 적힌 경로)이 옮긴 뒤에도 같은 데이터에 닿는다. 데이터는 D 에 있어 C 는 더 안 준다.
#   옛 데이터가 없던 자리에도 이음을 세운다 — 뿌리를 심기 전에 뜬 프로세스가 옛 자리에 새로 쓰면 기록이 둘로 갈린다.
# 받는 것 — `$inside`(자리 갈래) · 뿌리의 이름과 자리 · 비서 작업 폴더와 시계 작업 이름(`$DataRootVar` · `$DataRootDrive` · `$DataRootLeaf` ·
#   `$SecretaryTaskPath` · `$ClockTaskLeaf` — `install/tables.ps1`, 걷어내기 표와 함께 쓴다) · 홈 표(`$FreeSkillHomes` — `Get-SecretaryHome`) ·
#   `$ClockEntry` · `$ScanEntry`(`mail-tasks.ps1`) · `$Uninstalling` · `$Fails`. 부르는 자리는 「설정 저장소」 걸음 끝, 메일 비서 작업 다시 겨누기
#   앞이다 — 다시 거는 시계와 옮긴 뒤 읽어 보는 명령은 이번 판이 홈에 놓은 사본이어야 한다.

# 옮기는 동안 옛 자리의 이름 — 같은 볼륨 안의 이름 바꾸기라 한 번에 서고, 그 안의 파일을 쥔 프로세스가 있으면 거절된다
$DataMovingTail    = '.paisetup-moving'
# 붙잡은 비서 작업의 기록 — 설치기 기록 폴더(`$RecordRoot`) 아래 파일. 옮기느라 끈 작업과 로그온 문지기가 붙잡은 작업의 이름이 들고,
#   데이터 자리 걸음이 끝에 이 기록대로 다시 켠다(설치가 옮기다 꺼졌으면 다음 설치가) — 안 그러면 꺼진 작업을 사람이 끈 것으로 읽어 아침
#   보고가 다시 안 돈다. D 의 뿌리에 두지 않는다 — 물러난 판에 빈 뿌리가 남는다.
$DataTasksOffLeaf  = '.paisetup-tasks-off'
# 옮길 것이 쓰는 중이라 물러난 표지 — 설치기 기록 폴더 아래 파일. 로그온 문지기가 이 표지를 보고 일일 보고가 뜨기 전에 비서 작업을
#   붙잡는다 — 로그온 뒤 보고가 띄운 로그인 창 Edge · 보고 창이 다음 설치의 옮기기를 또 막는다. 데이터 자리 걸음이 판마다 걷고, 쓰는 중이라
#   물러난 판만 다시 쓴다.
$DataMovePendingLeaf = '.paisetup-data-pending'
$LedgerEntry       = 'bi-matrix-data\scripts\bim.py'
# 데이터 자리를 쓰는 스킬 — 이 스킬의 스크립트를 명령줄에 든 프로세스가 돌면 옮기지 않는다
$DataSkillDirs     = @('bi-matrix-data', 'mailbox-scan', 'mailbox-tidy', 'mailbox-work', 'daily-brief', 'meeting-brief', 'report-review', 'company-work',
                       'ep-login', 'company-mail', 'company-regulation', 'company-board', 'company-ecm', 'drm-office-read')

# 옮길 자리 — 이름(뿌리 아래 폴더 — 스킬이 읽는 이름) · 옛 자리 · 그 스킬의 자리를 사람이 따로 정하는 환경 변수(서 있으면 그 자리는 안
#   옮긴다). 지난 판이 이름만 바꾸고 멎었으면(옛 자리가 없고 옛 사본만 있다) 먼저 옛 이름으로 되돌린다. 내는 것: 자리마다 `New` ·
#   `Moving`(옮기는 동안의 이름) · `State`(`Get-PlaceState`)를 더한 표.
function Get-DataPlaces([string]$Root) {
  $lad = $env:LOCALAPPDATA; $up = $env:USERPROFILE
  foreach ($p in @(@{ Name = 'bi-matrix';          Old = (Join-Path $lad 'bi-matrix');          Own = 'BIM_LEDGER' },
                   @{ Name = 'mail-secretary';     Old = (Join-Path $lad 'mail-secretary');     Own = 'MAIL_SECRETARY_HOME' },
                   @{ Name = 'ep-login';           Old = (Join-Path $lad 'ep-login');           Own = '' },
                   @{ Name = 'company-mail';       Old = (Join-Path $up '.company-mail');       Own = 'MAIL_ORG_CACHE_DIR' },
                   @{ Name = 'company-regulation'; Old = (Join-Path $up '.company-regulation'); Own = 'REGULATION_INDEX_DIR' },
                   @{ Name = 'company-board';      Old = (Join-Path $up '.company-board');      Own = '' },
                   @{ Name = 'company-ecm';        Old = (Join-Path $up '.company-ecm-text');   Own = 'ECM_TEXT_DIR' },
                   @{ Name = 'drm-office-read';    Old = (Join-Path $up '.drm-read-text');      Own = 'DRM_READ_TEXT_DIR' })) {
    $p.New = [IO.Path]::Combine($Root, $p.Name)
    $p.Moving = $p.Old + $DataMovingTail
    if (-not (Test-Path -LiteralPath $p.Old) -and (Test-Path -LiteralPath $p.Moving)) {
      try { [IO.Directory]::Move($p.Moving, $p.Old) } catch { }
    }
    $p.State = Get-PlaceState $p
    $p
  }
}

# 한 자리의 지금 — kept(사람이 그 스킬의 자리를 따로 정했다) · none(옮길 것이 없다) · done(옛 자리가 새 자리를 가리키는 이음이다) ·
#   finish(이음은 섰는데 옛 사본이 남았다 — 지난 판이 다 못 지웠다) · move(옮긴다) · clash(옛 자리와 새 자리에 다 데이터가 있다 · 옛 자리가
#   다른 데를 가리키는 이음이다 · 폴더가 아니다 — 어느 쪽이 맞는지 설치가 못 가른다).
function Get-PlaceState([hashtable]$P) {
  if ($P.Own -and "$([Environment]::GetEnvironmentVariable($P.Own, 'User'))$([Environment]::GetEnvironmentVariable($P.Own, 'Process'))") { return 'kept' }
  $old = Get-Item -LiteralPath $P.Old -Force -ErrorAction SilentlyContinue
  $moving = Test-Path -LiteralPath $P.Moving
  if ($old -and $old.LinkType -eq 'Junction') {
    if (-not (Test-SamePath "$(@($old.Target)[0])" $P.New)) { return 'clash' }
    return $(if ($moving) { 'finish' } else { 'done' })
  }
  if (-not $old) { return 'none' }
  if ($moving -or -not $old.PSIsContainer) { return 'clash' }
  if (@(Get-ChildItem -LiteralPath $P.New -Force -ErrorAction SilentlyContinue).Count) { return 'clash' }
  return 'move'
}

# 두 경로가 같은 자리인가 — 대소문자 · 끝의 `\` 를 고르고, 둘 다 있으면 줄임 꼴(8.3)까지 맞춰 견준다(작업의 명령줄은 어느 꼴로든 적힌다).
function Test-SamePath([string]$A, [string]$B) {
  if (-not $A -or -not $B) { return $false }
  try { if ([IO.Path]::GetFullPath($A).TrimEnd('\') -ieq [IO.Path]::GetFullPath($B).TrimEnd('\')) { return $true } } catch { return $false }
  $sa = Get-ShortPath $A; $sb = Get-ShortPath $B
  return [bool]($sa -and $sb -and $sa -ieq $sb)
}

# 있는 폴더의 줄임 꼴(8.3) 경로 — 없거나 못 물으면 $null.
function Get-ShortPath([string]$Path) {
  try { return (New-Object -ComObject Scripting.FileSystemObject).GetFolder($Path).ShortPath } catch { return $null }
}

# 명령줄에서 찾을 옛 자리들 — 긴 꼴과 줄임 꼴을 작은 글자 · `\` 로.
function Get-PlaceMarks($Places) {
  @(foreach ($p in $Places) { $p.Old; Get-ShortPath $p.Old }) | Where-Object { $_ } | ForEach-Object { $_.ToLowerInvariant().TrimEnd('\') }
}

# 경로가 그 자리의 새 자리에 닿나 — 새 자리 아래거나, 새 자리를 가리키는 이음이 선 옛 자리 아래다.
function Test-UnderPlace([string]$Path, [hashtable]$P) {
  if (-not $Path) { return $false }
  $full = try { [IO.Path]::GetFullPath($Path) } catch { return $false }
  $under = { param($base) $full -ieq $base -or $full.StartsWith("$base\", [StringComparison]::OrdinalIgnoreCase) }
  if (& $under $P.New) { return $true }
  $old = Get-Item -LiteralPath $P.Old -Force -ErrorAction SilentlyContinue
  return [bool]((& $under $P.Old) -and $old -and $old.LinkType -eq 'Junction' -and (Test-SamePath "$(@($old.Target)[0])" $P.New))
}

# ── 바깥에 닿는 손 — 드라이브 · 프로세스 목록 · 작업 스케줄러 · 시계 다시 걸기 · 스킬의 읽기 ──

# 그 자리가 이 PC 의 고정 드라이브로 서 있나(망 드라이브 · 빈 광학 드라이브 · USB 로 꽂은 디스크는 아니다 — 외장 USB 디스크도 「고정」으로
#   보여 디스크의 연결 꼴까지 묻는다). 못 물으면 아니라고 본다.
function Test-FixedDrive([string]$Root) {
  try {
    $d = New-Object IO.DriveInfo $Root
    if ($d.DriveType -ne [IO.DriveType]::Fixed -or -not $d.IsReady) { return $false }
    $bus = (Get-Partition -DriveLetter $d.Name[0] -ErrorAction Stop | Get-Disk -ErrorAction Stop).BusType
    return ("$bus" -and "$bus" -ne 'USB')
  } catch { return $false }
}

# 이 PC 의 프로세스 — 이름 · 번호 · 명령줄(남의 프로세스는 명령줄이 비어 온다). 못 읽으면 던진다.
function Get-DataProcs { @(Get-CimInstance Win32_Process -Property Name, ProcessId, CommandLine -ErrorAction Stop) }

# 메일 비서 작업 폴더의 작업들 — @{ Name; Enabled; Arguments }. 폴더가 없으면 빈 목록, 작업 스케줄러에 못 물으면 던진다.
function Get-SecretaryTasks {
  try { $got = @(Get-ScheduledTask -TaskPath $SecretaryTaskPath -ErrorAction Stop) }
  catch { if ($_.FullyQualifiedErrorId -like 'CmdletizationQuery_NotFound*') { return @() }; throw }
  @($got | ForEach-Object { @{ Name = $_.TaskName; Enabled = ($_.State -ne 'Disabled'); Arguments = (@($_.Actions | ForEach-Object { $_.Arguments }) -join ' ') } })
}

# 작업 하나를 켜고 끈다 — 못 하면 던진다.
function Set-SecretaryTaskOn([string]$Name, [bool]$On) {
  if ($On) { Enable-ScheduledTask -TaskPath $SecretaryTaskPath -TaskName $Name -ErrorAction Stop | Out-Null }
  else { Disable-ScheduledTask -TaskPath $SecretaryTaskPath -TaskName $Name -ErrorAction Stop | Out-Null }
}

# 작업 하나를 지금 한 판 돌린다 — 못 하면 던진다.
function Start-SecretaryTask([string]$Name) { Start-ScheduledTask -TaskPath $SecretaryTaskPath -TaskName $Name -ErrorAction Stop }

# 붙잡은 작업의 기록 — 이름들(없으면 빈 목록). 뿌리 아래에 남은 기록(그 자리에 기록을 두던 판이 옮기다 꺼졌다)은 이 기록에 합치고 걷는다 —
#   안 읽으면 그 작업이 꺼진 채 남아 아침 보고가 멎는다.
function Read-HeldTasks {
  $here = Join-Path $RecordRoot $DataTasksOffLeaf
  $atRoot = [IO.Path]::Combine($DataRootDrive, $DataRootLeaf, $DataTasksOffLeaf)
  if (Test-Path -LiteralPath $atRoot) {
    try {
      Add-HeldTasks @(Get-Content -LiteralPath $atRoot -ErrorAction Stop)
      Remove-Item -LiteralPath $atRoot -Force -ErrorAction Stop
    } catch { }
  }
  @(Get-Content -LiteralPath $here -ErrorAction SilentlyContinue | Where-Object { "$_".Trim() })
}

# 붙잡은 작업의 기록에 이름을 더한다 — 있던 이름과 합쳐 쓴다. 못 쓰면 던진다.
function Add-HeldTasks([string[]]$Names) {
  $here = Join-Path $RecordRoot $DataTasksOffLeaf
  $had = @(Get-Content -LiteralPath $here -ErrorAction SilentlyContinue)
  $all = @(@($had) + @($Names) | Where-Object { "$_".Trim() } | Select-Object -Unique)
  New-Item -ItemType Directory -Path $RecordRoot -Force -ErrorAction Stop | Out-Null
  [IO.File]::WriteAllLines($here, [string[]]$all)
}

# 시계를 새 자리로 다시 건다 — 그 홈의 `clock.py register --dir <새 자리>`. 보고 시각표는 사용자 폴더에 있어 `--at` 없이 부르면 그대로다.
#   내는 것: 종료 값(0 아니면 마지막 출력을 편다).
function Invoke-ClockRegister([string]$Clock, [string]$Dir) {
  $log = [IO.Path]::GetTempFileName()
  try {
    $rc = Invoke-Logged 'python' @('-X', 'utf8', '-I', $Clock, 'register', '--dir', $Dir) $log
    if ($rc -ne 0) { Show-Log $log }
    return $rc
  } finally { Remove-Item -LiteralPath $log -ErrorAction SilentlyContinue }
}

# 스킬의 읽기 한 번 — 입구를 python 으로 부르고 마지막 줄의 JSON 을 낸다. 못 돌았거나 JSON 이 아니면 $null.
function Invoke-DataRead([string]$Entry, [string[]]$CmdArgs) {
  $log = [IO.Path]::GetTempFileName()
  try {
    if ((Invoke-Logged 'python' (@('-X', 'utf8', '-I', $Entry) + $CmdArgs) $log -Quiet) -ne 0) { return $null }
    $last = @(Get-Content -LiteralPath $log -Encoding UTF8 -ErrorAction SilentlyContinue | Where-Object { "$_".Trim() }) | Select-Object -Last 1
    try { return ($last | ConvertFrom-Json) } catch { return $null }
  } finally { Remove-Item -LiteralPath $log -ErrorAction SilentlyContinue }
}

# ── 손가락 ──

# 옛 자리를 쓰는 프로세스 — 받는 것: 프로세스 목록 · 옮길 자리들. 명령줄에 옛 자리나 데이터 스킬의 스크립트 폴더가 든 프로세스를
#   「이름(번호)」 로 낸다. Edge 는 옛 자리를 프로필(`--user-data-dir`)로 든 것만 센다 — 평소 Edge 가 주소로 연 보고 창은 이음이 받친다.
function Find-DataHolders($Procs, $Places) {
  $marks = @(Get-PlaceMarks $Places)
  $skills = @($DataSkillDirs | ForEach-Object { "\skills\$_\" })
  $on = { param($text, $list) [bool]@($list | Where-Object { $text.Contains($_) }).Count }
  foreach ($x in @($Procs)) {
    $cl = "$($x.CommandLine)".ToLowerInvariant().Replace('/', '\')
    if (-not $cl) { continue }
    $hit = if ("$($x.Name)" -ieq 'msedge.exe') {
      ($cl -match '--user-data-dir=(?:"([^"]+)"|(\S+))') -and (& $on "$($Matches[1])$($Matches[2])" $marks)
    } else { (& $on $cl $marks) -or (& $on $cl $skills) }
    if ($hit) { "$($x.Name)($($x.ProcessId))" }
  }
}

# 쓰는 중인가 — 옛 자리를 쓰는 프로세스를 까닭 글로 낸다. 프로세스 목록을 못 읽은 것도 까닭이다. 쓰는 중이 아니면 빈 값. 옛 자리를
#   명령줄에 든 작업(보고 뒤 로그인을 돌려줄 한 번만의 작업 따위)은 안 막는다 — 옮긴 뒤 이음이 그 경로를 새 자리로 잇는다.
function Get-DataBusy($Places) {
  try { $procs = Get-DataProcs } catch { return "프로세스 목록을 못 읽음 ($(Say-Why $_))" }
  $who = @(Find-DataHolders $procs $Places)
  if ($who.Count) { return "회사 스킬이 그 데이터를 쓰는 중 ($($who -join ' · '))" }
  return ''
}

# 시계가 옛 비서 자리를 `--dir` 로 들었나 — 들었으면 그 작업을 낸다. 옮기기 전에 잰다(옛 자리가 있어야 줄임 꼴까지 견준다).
function Find-ClockOnPlace($Tasks, [hashtable]$P) {
  foreach ($t in @($Tasks)) {
    if ($t.Name -eq $ClockTaskLeaf -and "$($t.Arguments)" -match '--dir "([^"]*)"' -and (Test-SamePath $Matches[1] $P.Old)) { return $t }
  }
  return $null
}

# 옛 사본 → 새 자리 — robocopy(긴 경로 · 시각을 지킨다). 새 자리에 더 새 파일이 있으면 두고(`/XO` — 이음을 지나 먼저 쓴 것), 사본 안의
#   이음은 안 따라간다(`/XJ`). 복사 뒤 같은 명령을 목록 꼴(`/L`)로 다시 물어 옮길 것이 하나도 안 남았을 때만 $true — 새 자리에만 있는
#   파일(`/XX` — 이음을 지나 스킬이 새로 쓴 것)은 목록에 안 세운다.
function Copy-DataPlace([string]$From, [string]$To) {
  $common = @($From, $To, '/E', '/XO', '/XJ', '/R:2', '/W:1', '/NP', '/NJH', '/NJS', '/NDL')
  & robocopy @common '/COPY:DAT' '/DCOPY:T' | Out-Null
  if ($LASTEXITCODE -ge 8) { return $false }
  $left = @(& robocopy @common '/L' '/XX' '/NC' '/NS' '/FP' | Where-Object { "$_".Trim() })
  return ($LASTEXITCODE -lt 8 -and -not $left.Count)
}

# 폴더를 통째로 지운다 — `rd` 는 안의 이음을 따라가지 않고 이음만 지운다. 내는 것: 다 지웠나.
function Remove-DataTree([string]$Path) {
  if (Test-Path -LiteralPath $Path) { & cmd.exe /d /c "rd /s /q `"$Path`" 2>nul" | Out-Null }
  return -not (Test-Path -LiteralPath $Path)
}

# 되돌린다 — 이음을 걷고(링크만 — 새 자리의 내용은 안 따라간다), 이번에 지은 새 자리를 지우고, 옛 사본을 옛 이름으로 돌린다. 못 되돌린
#   자리는 빨간 줄과 `$Fails` 다 — 옛 데이터는 옛 사본 이름으로 그대로 있다.
#   ⚠ 받은 목록을 `@()` 로 감싸지 않는다 — 5.1 은 빈 `List[object]` 를 감싸다 「Argument types do not match」로 던진다.
function Undo-DataMove($Done) {
  foreach ($p in $Done) {
    try {
      $o = Get-Item -LiteralPath $p.Old -Force -ErrorAction SilentlyContinue
      if ($o -and $o.LinkType -eq 'Junction') { [IO.Directory]::Delete($p.Old, $false) }
      if ($p.Made) { $null = Remove-DataTree $p.New }
      [IO.Directory]::Move($p.Moving, $p.Old)
    } catch {
      Write-Host "  ! 데이터 자리 — $($p.Old) 를 되돌리지 못함: $(Say-Why $_) · 옛 데이터는 $($p.Moving) 에 그대로 있음" -ForegroundColor Red
      $script:Fails.Add("데이터 자리 ($($p.Name) 되돌리기)")
    }
  }
}

# 옮긴다 — 옮길 자리(`move`)마다 옛 자리를 옛 사본 이름으로 바꿔 보고(쥔 파일이 있으면 거절된다 — 쓰는 중이다), 다 바뀌면 옛 자리에 새 자리를
#   가리키는 이음을 세우고 옛 사본을 새 자리로 복사한다. 지난 판의 옛 사본이 남은 자리(`finish`)도 다시 복사해 맞춘다.
#   내는 것: @{ Done = 이름을 바꾼 자리들 } · @{ Busy = 쓰는 중인 옛 자리 } · @{ Why = 진 까닭 } — 뒤의 둘은 손댄 자리를 다 되돌린 뒤다.
function Move-DataPlaces($Places) {
  $done = New-Object System.Collections.Generic.List[object]
  try {
    foreach ($p in @($Places | Where-Object { $_.State -eq 'move' })) {
      try { [IO.Directory]::Move($p.Old, $p.Moving) } catch { Undo-DataMove $done; return @{ Busy = $p.Old } }
      $done.Add($p)
    }
    foreach ($p in $done) {
      $p.Made = -not (Test-Path -LiteralPath $p.New)
      New-Item -ItemType Directory -Path $p.New -Force -ErrorAction Stop | Out-Null
      New-Item -ItemType Junction -Path $p.Old -Target $p.New -ErrorAction Stop | Out-Null
    }
    foreach ($p in @($Places | Where-Object { $_.State -in 'move', 'finish' })) {
      if (-not (Copy-DataPlace $p.Moving $p.New)) { throw "복사가 다 끝나지 않음 ($($p.Moving) → $($p.New))" }
    }
    return @{ Done = $done }
  } catch { Undo-DataMove $done; return @{ Why = (Say-Why $_) } }
}

# 스킬이 읽는 데이터 — 원장(`bim.py status` 의 원장 파일 · 받아 둔 원장 이름들)과 비서(`scan.py status --json --dry-run` 의 사용자 폴더 · 마지막
#   판). 이번 판이 깐 홈에 그 입구가 없으면 그 칸은 없다. 둘 다 서버 · 작업 스케줄러에 안 묻고 아무것도 안 쓴다.
function Read-DataSkills {
  $r = @{}
  $h = Get-SecretaryHome $LedgerEntry
  if ($h -and ($j = Invoke-DataRead (Join-Path $h.Skills $LedgerEntry) @('status'))) {
    $r['bi-matrix'] = @{ Path = "$($j.file)"; Facts = (ConvertTo-Json @(@($j.ledgers.PSObject.Properties | ForEach-Object { $_.Name }) | Sort-Object) -Compress) }
  }
  $h = Get-SecretaryHome $ScanEntry
  if ($h -and ($j = Invoke-DataRead (Join-Path $h.Skills $ScanEntry) @('status', '--json', '--dry-run'))) {
    $r['mail-secretary'] = @{ Path = "$($j.home)"; Facts = (ConvertTo-Json $j.last_run -Compress) }
  }
  return $r
}

# 옮긴 뒤의 읽기가 옮기기 전과 같은 데이터를 새 자리에서 내나 — 옮긴 자리 가운데 옮기기 전에 읽힌 칸만 견준다. 내는 것: 어긋난 칸의 글.
function Compare-DataReads($Before, $After, $Places) {
  foreach ($p in @($Places)) {
    $b = $Before[$p.Name]; if (-not $b) { continue }
    $a = $After[$p.Name]
    if (-not $a) { "$($p.Name) 를 못 읽음" }
    elseif (-not (Test-UnderPlace $a.Path $p)) { "$($p.Name) 가 새 자리가 아닌 $($a.Path) 를 읽음" }
    elseif ($a.Facts -cne $b.Facts) { "$($p.Name) 가 옮기기 전과 다른 데이터를 읽음 ($($b.Facts) → $($a.Facts))" }
  }
}

# ── 손 ──

# 옮기고 뿌리를 심는다 — 비서 작업을 끄고 · 쓰는 중이면 물러나고 · 읽어 두고 · 옮기고 · 시계를 새 자리로 다시 걸고 · 뿌리를 심고 · 다시
#   읽어 견주고 · 맞으면 옛 사본을 지운다. 끈 작업은 붙잡은 작업의 기록에 더해 두고 켜지 않는다 — 부르는 `Sync-DataRoot` 가 끝에 기록대로
#   켠다(사람이 끈 시계는 기록에 안 들어 다시 건 뒤에도 끈 채다). 쓰는 중이라 물러나면 물러난 표지를 쓴다. 뿌리 폴더는 옮기기로 정한 뒤에 짓는다.
#   받는 것: 자리 표(`Get-DataPlaces`) · 뿌리. 내는 것: 뿌리를 심었나. 물러난 판은 노란 줄, 진 판은 빨간 줄과 `$Fails` 다.
function Move-DataRoot($Places, [string]$Root) {
  $wait = { param($why) Write-Host "  데이터 자리 — 이번에는 옮기지 않음: $why · 지금 자리 그대로이고 다음 설치(로그온 · 밤 자동 실행)가 다시 옮김" -ForegroundColor Yellow }
  # 쓰는 중이라 물러난 판 — 표지를 남겨 다음 로그온 문지기가 일일 보고가 뜨기 전에 비서 작업을 붙잡게 한다. 문지기는 자동 실행을 켠 PC 에만
  #   있다(로그온 작업) — 없으면 쓰는 것을 닫고 설치를 다시 누르라고 말한다.
  $busyWait = { param($why)
    Set-Content -LiteralPath (Join-Path $RecordRoot $DataMovePendingLeaf) -Value $why -Encoding UTF8 -ErrorAction SilentlyContinue
    $gate = Get-ScheduledTask -TaskName $AutoRunTaskName -ErrorAction SilentlyContinue
    & $wait "$why · $(if ($gate) { '다음 로그온에 일일 보고보다 먼저 옮김' } else { '그 프로그램을 닫고 설치를 다시 누르면 옮김' })" }
  $moving = @($Places | Where-Object { $_.State -eq 'move' })
  $py = Measure-Runs 'python' '--version'
  if ($py -eq 'unmeasured') { & $wait "python 이 도는지 확인하지 못함 — 옮긴 뒤 스킬로 읽어 볼 수 없음"; return $false }
  try { $tasks = @(Get-SecretaryTasks) } catch { & $wait "작업 스케줄러에 메일 비서 작업을 묻지 못함 ($(Say-Why $_))"; return $false }
  $sec = @($moving | Where-Object { $_.Name -eq 'mail-secretary' })
  $clock = if ($sec.Count) { Find-ClockOnPlace $tasks $sec[0] } else { $null }
  $clockHome = Get-SecretaryHome
  if ($clock -and ($py -ne 'yes' -or -not $clockHome)) { & $wait "일일 보고 시계를 새 자리로 다시 걸 입구(python · $ClockEntry)가 없음"; return $false }
  $clockOn = [bool]($clock -and $clock.Enabled)   # 끄기 전에 적는다 — 다시 건 시계는 켜진 채 서서, 사람이 꺼 둔 시계면 다시 끈다
  try {
    $toOff = @($tasks | Where-Object { $_.Enabled })
    Add-HeldTasks @($toOff | ForEach-Object { $_.Name })
    foreach ($t in $toOff) { Set-SecretaryTaskOn $t.Name $false }
    $busy = if ($moving.Count) { Get-DataBusy $moving } else { '' }
    if ($busy) { & $busyWait $busy; return $false }
    $before = if ($py -eq 'yes') { Read-DataSkills } else { @{} }
    $m = Move-DataPlaces $Places
    if ($m.Busy) { & $busyWait "다른 프로그램이 $($m.Busy) 안의 파일을 쥐고 있음"; return $false }
    if ($m.Why) {
      Write-Host "  ! 데이터 자리 — 옮기다 멈추고 지금 자리로 되돌림: $($m.Why)" -ForegroundColor Red
      $script:Fails.Add('데이터 자리 (옮기기)'); return $false
    }
    if ($clock) {
      $rc = Invoke-ClockRegister (Join-Path $clockHome.Skills $ClockEntry) $sec[0].New
      if ($rc -ne 0) {
        Undo-DataMove $m.Done
        Write-Host "  ! 데이터 자리 — 일일 보고 시계를 새 자리로 못 걸어(종료 코드 $rc) 지금 자리로 되돌림" -ForegroundColor Red
        $script:Fails.Add('데이터 자리 (시계 다시 걸기)'); return $false
      }
      if (-not $clockOn) { Set-SecretaryTaskOn $clock.Name $false }
    }
    Plant-Var $DataRootVar $Root
    $after = if ($py -eq 'yes') { Read-DataSkills } else { @{} }
    $bad = @(Compare-DataReads $before $after @($Places | Where-Object { $_.State -in 'move', 'finish' }))
    if ($bad.Count) {
      Write-Host "  ! 데이터 자리 — 옮긴 뒤 읽기가 어긋남: $($bad -join ' · ') · 옛 데이터는 $DataMovingTail 이름으로 남겨 둠" -ForegroundColor Red
      $script:Fails.Add('데이터 자리 (옮긴 뒤 읽기)'); return $true
    }
    $left = @(foreach ($p in @($Places | Where-Object { $_.State -in 'move', 'finish' })) { if (-not (Remove-DataTree $p.Moving)) { $p.Moving } })
    if ($left.Count) { Write-Host "  ! 데이터 자리 — 옛 사본을 다 못 지움($($left -join ' · ')) · 다음 설치가 다시 지움" -ForegroundColor Yellow }
    return $true
  } catch {
    Write-Host "  ! 데이터 자리 — $(Say-Why $_)" -ForegroundColor Red
    $script:Fails.Add('데이터 자리'); return $false
  }
}

# 끈 비서 작업을 다시 켠다 — 받는 것: 작업 이름들. 못 켠 작업은 빨간 줄과 `$Fails` 다. 내는 것: 다 켰나(그래야 부르는 쪽이 끈 기록을 지운다).
function Restore-TasksOff([string[]]$Names) {
  $all = $true
  foreach ($n in @($Names | Where-Object { $_ })) {
    try { Set-SecretaryTaskOn $n $true }
    catch {
      Write-Host "  ! 데이터 자리 — 예약 작업 $SecretaryTaskPath$n 을 다시 켜지 못함: $(Say-Why $_)" -ForegroundColor Red
      $script:Fails.Add("데이터 자리 ($n 다시 켜기)"); $all = $false
    }
  }
  return $all
}

# 붙잡은 비서 작업을 기록대로 다시 켜고, 일일 보고 시계가 그 안에 있었으면 지금 한 판 돌린다 — 붙잡는 동안 놓친 보고가 기다리지 않고
#   선다(판은 띄울 때인지 스스로 가린다). 다 켰으면 기록을 지운다. 못 켠 작업은 빨간 줄과 `$Fails` 다(`Restore-TasksOff`).
function Resume-HeldTasks {
  $held = @(Read-HeldTasks)
  if (-not $held.Count) { return }
  if (-not (Restore-TasksOff $held)) { return }
  Remove-Item -LiteralPath (Join-Path $RecordRoot $DataTasksOffLeaf) -Force -ErrorAction SilentlyContinue
  if ($held -contains $ClockTaskLeaf) {
    try { Start-SecretaryTask $ClockTaskLeaf }
    catch { Write-Host "  ! 데이터 자리 — 일일 보고를 바로 한 판 돌리지 못함: $(Say-Why $_) · 다음 주기에 돈다" -ForegroundColor Yellow }
  }
}

# 옛 데이터가 없던 자리(`none`)에 새 자리를 짓고 옛 자리에 그리로 가는 이음을 세운다 — 뿌리를 심기 전에 뜬 프로세스가 옛 자리에 새로
#   써도 새 자리에 쌓인다. 못 세운 자리는 노란 줄이다(다음 설치가 다시 세운다).
function Join-EmptyPlaces($Places) {
  foreach ($p in @($Places | Where-Object { $_.State -eq 'none' })) {
    try {
      New-Item -ItemType Directory -Path $p.New -Force -ErrorAction Stop | Out-Null
      New-Item -ItemType Junction -Path $p.Old -Target $p.New -ErrorAction Stop | Out-Null
    } catch { Write-Host "  ! 데이터 자리 — $($p.Old) 에 새 자리로 가는 이음을 못 세움: $(Say-Why $_)" -ForegroundColor Yellow }
  }
}

# 걸음 — 데이터 뿌리를 정해 옮기고 심는다(이 파일 머리말). 사외 · 고정 D 가 없는 사내 · 사람이 다른 뿌리를 둔 PC 는 그대로 두고 한 줄 남긴다.
#   옛 자리와 새 자리에 다 데이터가 있는 자리가 있으면 아무것도 안 옮기고 그 자리를 댄다. 옛 데이터가 없는 자리에는 이음만 세우고, 옮길 것이
#   없으면 뿌리만 심는다. 어느 갈래로 끝나든 붙잡은 비서 작업(옮기느라 끈 것 · 로그온 문지기가 붙잡은 것 · 옮기다 꺼진 지난 판이 남긴 것)을
#   끝에 다시 켜고 일일 보고를 한 판 돌린다(`Resume-HeldTasks`). 물러난 표지는 판마다 걷고, 쓰는 중이라 물러난 판만 다시 쓴다.
#   받는 것 — `$RecordRoot`(설치기 기록 폴더 — 붙잡은 작업의 기록 · 물러난 표지가 산다) · `$AutoRunTaskName`(물러난 판의 말을 가른다) · 위
#   `Move-DataRoot` 가 받는 것.
#   걷어내기에서는 안 돈다 — 옮긴 데이터 · 이음 · 뿌리 값은 사람의 데이터와 그 자리라 남긴다.
function Sync-DataRoot {
  if ($Uninstalling) { return }
  Remove-Item -LiteralPath (Join-Path $RecordRoot $DataMovePendingLeaf) -Force -ErrorAction SilentlyContinue
  try { Sync-DataPlaces } finally { Resume-HeldTasks }
}

# 걸음의 몸 — 뿌리를 정해 자리를 재고 옮기거나 심는다. 붙잡은 작업은 안 푼다(부르는 `Sync-DataRoot` 가 끝에 푼다).
function Sync-DataPlaces {
  $have = [Environment]::GetEnvironmentVariable($DataRootVar, 'User')
  if (-not $inside) { Write-Host "  데이터 자리 — 사외 PC 라 지금 자리 그대로$(if ($have) { " ($DataRootVar = $have)" })"; return }
  if (-not (Test-FixedDrive $DataRootDrive)) { Write-Host "  데이터 자리 — 고정 D 드라이브가 없어 지금 자리(%LOCALAPPDATA% · 홈 폴더) 그대로"; return }
  $root = [IO.Path]::Combine($DataRootDrive, $DataRootLeaf)
  if ($have -and -not (Test-SamePath $have $root)) { Write-Host "  데이터 자리 — 사람이 정한 $DataRootVar 그대로 ($have)"; return }
  $places = @(Get-DataPlaces $root)
  $clash = @($places | Where-Object { $_.State -eq 'clash' })
  if ($clash.Count) {
    Write-Host "  ! 데이터 자리 — 옮기지 않음: 옛 자리와 새 자리가 엇갈림($(@($clash | ForEach-Object { "$($_.Old) · $($_.New)" }) -join ' / ')) · 남길 쪽을 정해 다른 쪽을 치우면 다음 설치가 옮김" -ForegroundColor Yellow
    return
  }
  Join-EmptyPlaces $places
  $todo = @($places | Where-Object { $_.State -in 'move', 'finish' })
  if ($todo.Count) { if (-not (Move-DataRoot $places $root)) { return } }
  elseif (-not $have) { Plant-Var $DataRootVar $root }
  else { Set-Item -Path "Env:$DataRootVar" -Value $have }
  $say = { param($s) @($places | Where-Object { $_.State -eq $s } | ForEach-Object { $_.Name }) -join ' · ' }
  $parts = @(@{ S = 'move'; W = '옮김' }, @{ S = 'done'; W = '이미 옮김' }, @{ S = 'none'; W = '빈 자리 이음' }, @{ S = 'kept'; W = '사람이 정한 자리 그대로' }) |
           ForEach-Object { $n = & $say $_.S; if ($n) { "$($_.W): $n" } }
  Write-Host "  데이터 자리 — $root$(if ($parts) { " ($($parts -join ' / '))" })" -ForegroundColor Green
}

#endregion 데이터 자리
