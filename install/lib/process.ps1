#region 프로세스 — 네이티브 명령을 부르고, 빗장을 쥔 설치기와 작업 스케줄러의 작업을 묻는다



# 빗장을 쥔 쪽을 찾는다 — 우리 설치 몸통 · 배포(`Get-EngineKind` 가 `install` · `deploy`)인 다른 파워셸 프로세스의 목록을 낸다(못 물으면
#   빈 목록). 이름(`powershell.exe`)만으로 고르면 치고 있는 이 창과 화면 껍데기까지 든다. 배포는 설치의 손자로 서서 홈 사본을 쓰고, 그
#   설치가 끝나도 고아로 남아 파일을 쥘 수 있다 — 그것만 돌아도 겹침이다. 자동 실행 몸통은 안 센다 — 그것이 이 몸통을
#   자식으로 띄우므로, 세면 자동 실행이 띄운 설치가 제 부모를 겹침으로 읽고 물러난다. `install.ui.ps1` 은 빗장을 안 쥐고 그 이름에 안 걸린다.
function Find-EngineHolders {
  try {
    @(Get-CimInstance Win32_Process -Filter "Name='powershell.exe' OR Name='pwsh.exe'" -ErrorAction Stop |
        Where-Object { $_.ProcessId -ne $PID -and @('install', 'deploy') -contains (Get-EngineKind $_) })
  } catch { @() }
}

# 쥔 쪽 한 줄 — 화면과 물음창이 같은 문장을 쓴다. 무엇인지(설치 · 배포)를 댄다 — 번호만으로는 사람이 고아 배포를 못 알아본다.
function Format-EngineHolder($H) {
  $what = switch (Get-EngineKind $H) { 'install' { '설치' } 'deploy' { '배포(deploy.ps1)' } default { [string]$H.Name } }
  '  PID {0} · {1} · {2} 시작 · {3}분째' -f
    $H.ProcessId, $what, $H.CreationDate.ToString('HH:mm:ss'),
    [int]((Get-Date) - $H.CreationDate).TotalMinutes
}

# ── 프록시가 밖에 남기는 자리 둘 — **이름은 여기 한 자리다** ─────────────────────
# ⚠ **심는 자와 걷는 자가 같은 이름을 봐야 한다.** 아래 「로컬 프록시」 칸이 이 자리들을 만들고 「사외로 간 자리의 사내 잔재」 칸이
#   걷는다 — 두 자리에 글자를 따로 박으면 한쪽만 고쳐지는 날 걷는 손이 딴 자리를 지우고 진짜 잔재는 그대로 돈다. 지우는 손은 헛도는
#   줄도 안 남긴다.
$ProxyRunName  = 'PGPTProxy'          # HKCU\...\Run 의 등록 이름 (남은 자동 실행 항목 정리용)
$ProxyTaskName = 'PGPTProxy-Watchdog' # 작업 스케줄러의 프록시 감시 작업 이름
$ProxyDirName  = 'PGPT-Proxy'         # %LOCALAPPDATA% 아래 실행 폴더 이름

# ── 엔진의 Job — 설치 몸통이 띄운 자손 전부를 한 이름으로 묶는다 ─────────────────────────────
# 부모 PID 를 따라가는 나무는 중간 고리가 먼저 죽으면 그 아래를 놓친다 — Git Bash 의 훅이 띄운 git · bash 가 부모를 잃은 채 끈 설치의
#   출력 통로를 쥐고 남으면, 그 설치를 부른 자동 실행이 끝을 못 낸다. Windows 는 Job 에 든 프로세스가 띄운 자식을 같은
#   Job 에 넣으므로, 몸통이 처음에 제 자신을 이름 있는 Job(`Get-EngineJobName`)에 넣어 두면 끄는 쪽이 그 이름으로 자손 전부를 센다.
# 둘 다 지면 빈 값이다 — 정책이 `Add-Type` 을 막거나 Job 을 못 지은 PC 는 예전처럼 부모 PID 의 나무만 끈다.
# 엔진 하나의 Job 이름 — 넣는 쪽과 세는 쪽이 이 한 자리를 쓴다
function Get-EngineJobName([int]$EnginePid) { "Local\PAISetup-Engine-Job-$EnginePid" }
function Import-EngineJobType {
  if ('PAISetup.EngineJob' -as [type]) { return $true }
  try {
    Add-Type -TypeDefinition @'
using System;
using System.Runtime.InteropServices;
namespace PAISetup {
  public static class EngineJob {
    [DllImport("kernel32.dll", CharSet = CharSet.Unicode, SetLastError = true)] static extern IntPtr CreateJobObject(IntPtr attr, string name);
    [DllImport("kernel32.dll", CharSet = CharSet.Unicode, SetLastError = true)] static extern IntPtr OpenJobObject(uint access, bool inherit, string name);
    [DllImport("kernel32.dll", SetLastError = true)] static extern bool AssignProcessToJobObject(IntPtr job, IntPtr proc);
    [DllImport("kernel32.dll")] static extern IntPtr GetCurrentProcess();
    [DllImport("kernel32.dll", SetLastError = true)] static extern bool QueryInformationJobObject(IntPtr job, int cls, IntPtr info, int len, IntPtr ret);
    [DllImport("kernel32.dll")] static extern bool CloseHandle(IntPtr h);
    // 제 프로세스를 새 이름 있는 Job 에 넣고 그 손잡이를 낸다(쥔 동안 이름이 산다). 못 하면 0
    public static IntPtr Enter(string name) {
      IntPtr j = CreateJobObject(IntPtr.Zero, name);
      if (j == IntPtr.Zero) return IntPtr.Zero;
      if (!AssignProcessToJobObject(j, GetCurrentProcess())) { CloseHandle(j); return IntPtr.Zero; }
      return j;
    }
    // 그 이름의 Job 에 든 PID 들 — Job 이 없으면 null (JOB_OBJECT_QUERY = 4 · JobObjectBasicProcessIdList = 3)
    public static int[] Members(string name) {
      IntPtr j = OpenJobObject(4, false, name);
      if (j == IntPtr.Zero) return null;
      int cap = 4096; IntPtr buf = Marshal.AllocHGlobal(8 + cap * IntPtr.Size);
      try {
        Marshal.WriteInt32(buf, 0, cap);
        if (!QueryInformationJobObject(j, 3, buf, 8 + cap * IntPtr.Size, IntPtr.Zero)) return null;
        int n = Marshal.ReadInt32(buf, 4); int[] r = new int[n];
        for (int i = 0; i < n; i++) r[i] = (int)Marshal.ReadIntPtr(buf, 8 + i * IntPtr.Size);
        return r;
      } finally { Marshal.FreeHGlobal(buf); CloseHandle(j); }
    }
  }
}
'@ -ErrorAction Stop
    return $true
  } catch { return $false }
}
# 설치 몸통이 빗장을 잡은 뒤 한 번 부른다 — 손잡이를 `$script:EngineJob` 에 쥐어 몸통이 끝날 때까지 이름을 살린다.
function Enter-EngineJob {
  if (-not (Import-EngineJobType)) { return }
  try { $script:EngineJob = [PAISetup.EngineJob]::Enter((Get-EngineJobName $PID)) } catch { }
}
# 그 엔진의 Job 에 든 PID — Job 이 없거나(옛 판 · 배포 · Job 을 못 지은 PC) 못 읽으면 빈 목록
function Get-EngineJobMembers([int]$EnginePid) {
  if (-not (Import-EngineJobType)) { return @() }
  try { $m = [PAISetup.EngineJob]::Members((Get-EngineJobName $EnginePid)); if ($m) { return @($m) } } catch { }
  return @()
}

# 겹친 엔진 하나를 나무째 끈다 — 사람이 겹침 물음에 「끝내고 새로 시작」을 골랐을 때만 부른다. 받는 것: Win32_Process 하나.
# 내는 것: @{ Ended = 끝난 것들의 한 줄; Left = 못 끝낸 것들의 한 줄 } — 둘 다 끄는 명령의 답이 아니라 **다시 잰** 답이다. 뿌리만 끄면
#   그 손자(배포)가 살아남아 파일을 쥔 채 다음 설치를 깬다.
# 나무는 그 프로세스와, 부모보다 늦게 선 자식을 따라간 자손이다 — 부모 PID 만 따르면(`taskkill /T`) 그 PID 를 앞서 쓴 죽은 프로세스의
#   고아(먼저 선 남)까지 끈다(`Stop-ProbeTree` 와 같은 자). 뿌리를 먼저 끈다 — 자식부터 끄면 그 끝을 기다리던
#   뿌리가 다음 걸음으로 가 새 자식을 띄운다. 하나마다 끄기 직전에 시작 시각을 다시 본다 — 그 사이 PID 가 남에게 갔을 수 있다.
# ⚠ 프로세스 목록을 못 읽으면 뿌리만 끄고 「자손을 못 쟀다」를 Left 에 둔다 — 못 본 자손이 살았는지 모르는 채 들어가지 않는다.
function Stop-HolderTree($Holder) {
  $rootId = [int]$Holder.ProcessId
  $same = {
    param($n)
    $h = $null
    try { $h = Get-Process -Id ([int]$n.ProcessId) -ErrorAction Stop; return ([Math]::Abs(($h.StartTime - $n.CreationDate).TotalMilliseconds) -lt 1) }
    catch { return $false } finally { if ($h) { $h.Dispose() } }
  }
  # 물음 창이 떠 있는 사이 겹친 엔진이 끝나 PID 가 남에게 갔으면 그 남의 자식을 따라가지 않는다 — 끝난 것으로 본다
  if (-not (& $same $Holder)) { return @{ Ended = @('PID {0} (이미 종료됨)' -f $rootId); Left = @() } }
  $all = $null; $why = ''
  try { $all = @(Get-CimInstance Win32_Process -Property ProcessId, ParentProcessId, CreationDate, Name, CommandLine -OperationTimeoutSec 10 -ErrorAction Stop) }
  catch { $why = ($_.Exception.Message -split '\r?\n')[0] }
  $nodes = New-Object System.Collections.ArrayList
  [void]$nodes.Add($Holder)
  if ($null -ne $all) {
    $kids = @{}
    foreach ($x in $all) {
      $pp = [int]$x.ParentProcessId
      if (-not $kids.ContainsKey($pp)) { $kids[$pp] = New-Object System.Collections.ArrayList }
      [void]$kids[$pp].Add($x)
    }
    # 사람의 것 — 로컬 프록시는 설치가 띄웠어도 그 PC 의 Claude 세션이 기대어 돈다(같이 끄면 세션이 다 끊긴다 · 새 판이 낡은 것만 갈아
    #   띄운다). 창을 든 것은 설치가 띄운 브라우저(gh 로그인) · VS Code · 데스크탑 앱이다. 둘 다 넣지도 그 밑으로 내려가지도 않는다
    $spare = {
      param($c)
      if ($ProxyDirName -and [string]$c.CommandLine -like "*\$ProxyDirName\*") { return $true }
      $win = $null
      try { $win = Get-Process -Id ([int]$c.ProcessId) -ErrorAction Stop; return ($win.MainWindowHandle -ne [IntPtr]::Zero) }
      catch { return $false } finally { if ($win) { $win.Dispose() } }
    }
    $spared = New-Object System.Collections.ArrayList
    for ($i = 0; $i -lt $nodes.Count; $i++) {
      $n = $nodes[$i]
      if (-not $kids.ContainsKey([int]$n.ProcessId)) { continue }
      foreach ($c in $kids[[int]$n.ProcessId]) {
        $seen = @($nodes | Where-Object { [int]$_.ProcessId -eq [int]$c.ProcessId }).Count
        if ([int]$c.ProcessId -eq [int]$n.ProcessId -or $c.CreationDate -lt $n.CreationDate -or $seen) { continue }
        if (& $spare $c) { [void]$spared.Add($c); continue }
        [void]$nodes.Add($c)
      }
    }
    # 부모를 잃은 자손 — 그 엔진의 Job 에 든 것 가운데 위 나무에 안 걸린 것을 더한다(`Enter-EngineJob`). 사람의 것과 그 밑(부모 PID 로
    #   이어지는 늦게 선 자손)은 Job 에 들었어도 뺀다 — VS Code 의 도우미 프로세스는 창이 없다. 사람의 것의 뿌리는 나무에서 만난 것과
    #   Job 에서 만난 것 둘 다다 — 띄운 손(`code.cmd`)이 끝나 부모를 잃은 VS Code 는 Job 에서만 만난다.
    $members = @(Get-EngineJobMembers $rootId)
    if ($members.Count) {
      $byId = @{}; foreach ($x in $all) { $byId[[int]$x.ProcessId] = $x }
      $have = @{}; foreach ($n in $nodes) { $have[[int]$n.ProcessId] = $true }
      $orphans = @(foreach ($m in $members) {
        $c = $byId[[int]$m]
        if ($c -and -not $have.ContainsKey([int]$m) -and $c.CreationDate -ge $Holder.CreationDate) { $c }
      })
      foreach ($c in $orphans) { if (-not $spared.Contains($c) -and (& $spare $c)) { [void]$spared.Add($c) } }
      for ($i = 0; $i -lt $spared.Count; $i++) {
        $s = $spared[$i]
        if (-not $kids.ContainsKey([int]$s.ProcessId)) { continue }
        foreach ($c in $kids[[int]$s.ProcessId]) {
          if ($c.CreationDate -ge $s.CreationDate -and -not $spared.Contains($c)) { [void]$spared.Add($c) }
        }
      }
      $keep = @{}; foreach ($s in $spared) { $keep[[int]$s.ProcessId] = $true }
      foreach ($c in $orphans) {
        if ($keep.ContainsKey([int]$c.ProcessId) -or $have.ContainsKey([int]$c.ProcessId)) { continue }
        [void]$nodes.Add($c); $have[[int]$c.ProcessId] = $true
      }
    }
  }
  foreach ($n in $nodes) {
    if (& $same $n) { try { Stop-Process -Id ([int]$n.ProcessId) -Force -ErrorAction Stop } catch { } }
  }
  $alive = @($nodes)
  for ($t = 0; $t -lt 10 -and $alive.Count; $t++) {
    if ($t) { Start-Sleep -Milliseconds 500 }
    $alive = @($alive | Where-Object { & $same $_ })
  }
  $label = {
    param($n)
    $what = Get-EngineKind $n
    if (-not $what) { $what = [string]$n.Name }
    'PID {0} ({1})' -f $n.ProcessId, $what
  }
  $ended = @($nodes | Where-Object { $alive -notcontains $_ } | ForEach-Object { & $label $_ })
  $left  = @($alive | ForEach-Object { & $label $_ })
  if ($why) { $left += "PID $rootId 의 자손 (프로세스 목록을 읽지 못해 확인하지 못함 — $why)" }
  return @{ Ended = $ended; Left = $left }
}

# 이 폴더 밑에서 지금 누가 쥔 파일 — 홀로 열기(`FileShare.None`)가 「다른 프로세스가 쓰는 중」으로 지는 파일이다. 겹침을 끝낸 뒤
#   그 나무가 쥐던 잠금이 풀렸나를 잰다 — 멈춘 배포는 홈 씨앗 파일을 0 바이트로 쥔 채 섰다. 잠깐 쥐는 손(백신
#   검사)에 헛걸리지 않게 진 파일만 사이를 두고 다시 연다. 없는 파일(그 사이 지워졌다) · 권한으로 못 여는 파일은 쥔 것이 아니다.
# 받는 것: 폴더 · 다시 여는 횟수 · 사이(밀리초). 내는 것: 쥔 파일의 자리들(폴더가 없으면 빈 목록).
function Find-LockedFiles([string]$Root, [int]$Tries = 3, [int]$GapMs = 1000) {
  if (-not (Test-Path -LiteralPath $Root -PathType Container)) { return @() }
  $left = @(Get-ChildItem -LiteralPath $Root -Recurse -File -Force -ErrorAction SilentlyContinue | ForEach-Object { $_.FullName })
  for ($t = 0; $t -lt $Tries -and $left.Count; $t++) {
    if ($t) { Start-Sleep -Milliseconds $GapMs }
    $left = @(foreach ($p in $left) {
      $fs = $null
      try { $fs = [IO.File]::Open($p, 'Open', 'Read', 'None') }
      catch [IO.FileNotFoundException] { } catch [IO.DirectoryNotFoundException] { } catch [IO.IOException] { $p } catch { }
      finally { if ($fs) { $fs.Dispose() } }
    })
  }
  return $left
}

# 판을 한 줄로 읽는다 — 명령 · 인자를 받아 나가는 글의 첫 줄을 낸다. 못 읽거나 `$ProbeCap` 을 넘기면 빈 글자이고, 넘김은
#   끝 검증의 넘김 목록에 남는다(`Add-ProbeOverflow`). 판은 화면에만 쓰므로 판정은 안 바뀐다. 「도나」가 `yes` 를 낸 뒤 같은
#   명령을 다시 부르는 자리라 울타리를 두른다.
# `$VerArgs` — 판을 찍는 인자가 「도나」의 인자와 다른 행(`$Apps` 의 `VerArgs`)이 준다. 비면 `$Arg` 하나로 부른다.
function Get-Ver([string]$Cmd, [string]$Arg, [string[]]$VerArgs = @()) {
  $log = [IO.Path]::GetTempFileName()
  $verArgv = if (@($VerArgs).Count) { @($VerArgs) } else { @($Arg) }
  try {
    $rc = Invoke-LoggedCapped $Cmd $verArgv $log $ProbeCap -Quiet
    if ($rc -eq -2) { Add-ProbeOverflow "$Cmd $($verArgv -join ' ')" $ProbeCap }
    $o = @(Get-Content -LiteralPath $log -Encoding UTF8 -ErrorAction SilentlyContinue | Where-Object { "$_".Trim() })
    # 판을 stderr 로 찍는 도구(poppler 의 pdftoppm)가 있다 — stdout 이 비면 stderr 쪽을 읽는다. 판정은 종료 코드가 들고 여기는 글자만 든다
    if (-not $o.Count) { $o = @(Get-Content -LiteralPath "$log.err" -Encoding UTF8 -ErrorAction SilentlyContinue | Where-Object { "$_".Trim() }) }
  } finally { Remove-Item -LiteralPath $log, "$log.err" -ErrorAction SilentlyContinue }
  return ("$(@($o) | Select-Object -First 1)").Trim()
}

# 판 번호를 결과 줄의 괄호에 넣는다 — 비면 `(판을 못 읽었다)` 를 낸다. 빈 괄호 `()` 는 「값만 못 읽었다」와 「판정이
#   틀렸다」를 못 갈라 사람이 고장을 의심한다(못 잰 자리는 제 상태를 말한다 —). 판정은 안 바꾼다.
function Format-VerPart([string]$Ver) {
  if ("$Ver".Trim()) { return "($Ver)" }
  return '(버전 확인 안 됨)'
}

# ── winget 은 이 PC 에서 한 번에 하나 — 설치 몸통과 그 몸통이 띄운 행 자식(`-RowOnly` — 데스크탑 앱 · CLI)이 같은 이름의 빗장을 쥔다 ─────────
# winget 둘이 겹쳐 도는 것은 winget 이 약속하지 않는 꼴이다 — 소스 색인 · 받아 둔 설치본 자리를 같이 쓴다. 그래서 winget 을 부르는 두
#   러너(`Invoke-Logged` · `Invoke-LoggedCapped`)가 부르기 앞에서 이 빗장을 쥐고 끝나면 놓는다 — 울타리 초는 쥔 뒤부터 센다. winget 이 아닌
#   부름은 이 두 손을 안 부른다.
#   `Enter-WingetLock` — 빗장을 쥐고 놓을 손잡이를 낸다. 남이 쥐고 있으면 기다리는 줄을 한 번 찍고 반 초씩 기다린다(Ctrl+C 를 받게).
#     빗장을 못 지으면 `$null` 을 내고 쥐지 않은 채 간다 — 빗장은 겹침을 막는 손이지 설치를 막을 자리가 아니다.
#   `Exit-WingetLock` — 쥔 빗장을 놓는다. `$null` 이면 아무것도 안 한다.
# ⚠ **버려진 빗장은 잡힌 것이다** — 쥔 자식이 거둬지면(`Stop-BackRuns`) `WaitOne` 이 던지는데, 그때 소유권은 이쪽에 넘어와 있다(「준비」의
#   단일 실행 빗장과 같다).
$WingetLockName = 'Local\PAISetup-Winget-Lock'
function Enter-WingetLock {
  $m = $null
  try { $m = New-Object Threading.Mutex($false, $WingetLockName) } catch { return $null }
  $got = $false
  try { $got = $m.WaitOne(0) } catch { $got = $true }
  if (-not $got) {
    Say-Busy 'winget' 'wait' @('다른 설치가 winget 을 쓰는 중')
    while (-not $got) { try { $got = $m.WaitOne(500) } catch { $got = $true } }
  }
  return $m
}
function Exit-WingetLock($Lock) {
  if (-not $Lock) { return }
  try { $Lock.ReleaseMutex() } catch { }
  $Lock.Dispose()
}

# 네이티브 명령을 돌려 모든 스트림을 `$LogPath`(BOM 붙은 UTF-8 — 읽는 쪽 `Get-Content` 가 BOM 으로 가린다)에 잡고, 줄이 나오는
#   대로 줄을 받는 손에 넘긴다 — 종료코드를 내고, 못 부르면 -1 이다. 실패했을 때 그 파일의 끝 줄을 다시 펴는 것은 부르는 쪽의 몫이다.
# **하는 부름은 손에 넘기고, 재는 부름(판정용 조회 — `--version` · `list` · `status` · `--check`)은 `-Quiet` 다.** 손은 `$OnLine`(줄 꼴이
#   정해진 도구가 제 번역 손을 넘긴다)이고, 안 주면 `Show-ChildLine` 이다 — 그 손은 경보 줄만 화면에 올린다(허락 목록). 기본값이
#   허락 목록인 까닭 — 새로 붙는 도구의 상투 문구가 화면에 새지 않는다. 멈춘 듯 보이는 구간은 항목 줄의 곁말(「몇 분 조용할 수 있다」)과
#   설치 창의 흐른 초 · 「오래 걸리는 중」이 든다.
# 하는 부름(`-Quiet` 아님)은 끝난 뒤 세부 기록에 명령 · 종료 값 · 걸린 초 · 받은 글 원문을 남긴다(`Add-RunDetail`).
function Invoke-Logged([string]$File, [string[]]$CmdArgs, [string]$LogPath, [scriptblock]$OnLine, [switch]$Quiet) {
  # ⚠ **여기서만 `Stop` 을 푼다.** 네이티브의 stderr 는 `*>&1` 로 합쳐도 오류 레코드로 올라와 바깥의 `Stop` 이 그
  #   자리에서 던진다 — 경고 한 줄이 설치를 끊는다. 판정은 종료코드가 들고, 글자는 파일에 쌓아 실패했을 때 다시 편다.
  $prev = $ErrorActionPreference
  $ErrorActionPreference = 'Continue'
  if (-not $OnLine -and -not $Quiet) { $OnLine = ${function:Show-ChildLine} }
  $lock = if ($File -eq 'winget') { Enter-WingetLock } else { $null }
  $w = $null; $rc = -1; $took = [Diagnostics.Stopwatch]::StartNew()
  try {
    $w = New-Object IO.StreamWriter($LogPath, $false, (New-Object Text.UTF8Encoding($true)))
    & $File @CmdArgs *>&1 | ForEach-Object { $s = "$_"; $w.WriteLine($s); $w.Flush(); if ($OnLine) { & $OnLine $s } }
    $rc = $LASTEXITCODE
  }
  catch { $rc = -1 }
  finally {
    if ($lock) { Exit-WingetLock $lock }
    if ($w) { $w.Dispose() }
    $ErrorActionPreference = $prev
    if (-not $Quiet) { try { Add-RunDetail $File $CmdArgs $rc $took.Elapsed.TotalSeconds @($LogPath) } catch { } }
  }
  return $rc
}

# 하는 부름 한 번을 세부 기록(`$script:DetailLog`)에 덧붙인다 — 명령 · 받은 글 원문 전체 · 종료 값 · 걸린 초. 화면의 거름
#   (`Show-ChildLine`)은 화면에만 걸리고 여기는 다 남는다. `$Paths` 는 러너가 받은 파일(stdout · stderr 차례)이다.
#   주소에 박힌 자격(`https://사람:토큰@`)은 명령 · 곁말 · 글에서 다 가린다 — 못 띄운 까닭의 곁말은 띄우려던 줄을 그대로 든다. 세부 기록 자리가 안 섰으면 아무것도 안 한다.
#   `$Note` 는 머리 줄 끝의 대괄호 곁말이다 — 백그라운드 부름(`Complete-BackRun`)이 띄운 시각과 거둘 때 기다린 초를 단다.
function Add-RunDetail([string]$File, [string[]]$CmdArgs, $Rc, [double]$Sec, [string[]]$Paths, [string]$Note = '') {
  if (-not $script:DetailLog) { return }
  $hide = $UrlCredential
  $sb = New-Object Text.StringBuilder
  $tail = if ($Note) { " [$($Note -replace $hide, '***@')]" } else { '' }
  [void]$sb.AppendLine("──── $(Get-Date -Format 'HH:mm:ss') $(((@($File) + @($CmdArgs)) -join ' ') -replace $hide, '***@')$tail")
  for ($i = 0; $i -lt @($Paths).Count; $i++) {
    if (-not (Test-Path -LiteralPath $Paths[$i])) { continue }
    $t = [IO.File]::ReadAllText($Paths[$i], [Text.Encoding]::UTF8) -replace $hide, '***@'
    if (-not $t) { continue }
    if ($i) { [void]$sb.AppendLine('── stderr') }
    [void]$sb.Append($t)
    if (-not $t.EndsWith("`n")) { [void]$sb.AppendLine() }
  }
  [void]$sb.AppendLine(('──── 종료 {0} · {1:N1}초' -f $Rc, $Sec))
  [IO.File]::AppendAllText($script:DetailLog, $sb.ToString(), (New-Object Text.UTF8Encoding($false)))
}

# 부름 하나가 아닌 구간 하나를 세부 기록에 한 줄로 남긴다 — `──── 시각 구간 · 무엇 · 결과 · N초`. 화면에는 안 찍는다. 재기만 하는
#   자리(winget 되살리기의 갈래마다 · 받기 전 미러 빠르기 재기)가 부른다 — 그 구간은 파워셸 명령 · 웹 요청 여럿이라 `Add-RunDetail` 의
#   「명령 · 원문 · 종료 값」 꼴이 안 맞는다. 세부 기록 자리가 안 섰으면 아무것도 안 한다.
function Add-RunSpan([string]$What, [string]$Said, [double]$Sec) {
  if (-not $script:DetailLog) { return }
  $line = ('──── {0} 구간 · {1} · {2} · {3:N1}초' -f (Get-Date -Format 'HH:mm:ss'), $What, $Said, $Sec) -replace $UrlCredential, '***@'
  [IO.File]::AppendAllText($script:DetailLog, "$line`r`n", (New-Object Text.UTF8Encoding($false)))
}

# 자라는 로그 파일에서 지난번 뒤로 붙은 줄을 `$OnLine` 에 넘긴다 — 울타리 손(`Invoke-LoggedCapped`)이 기다리는 동안 부른다.
#   `$Tail` 은 @{ Path; Pos = 읽은 바이트; Rest = 줄 끝을 아직 못 본 꼬리 } 이고 이 손이 고쳐 쓴다. 끝난 뒤의 마지막 판은
#   `-Flush` 로 꼬리까지 넘긴다. 못 읽으면 조용히 지나간다 — 흘리기는 덤이고 판정은 종료코드가 든다.
function Read-LogTail([hashtable]$Tail, [scriptblock]$OnLine, [switch]$Flush) {
  $n = 0
  try {
    $fs = [IO.File]::Open($Tail.Path, 'Open', 'Read', 'ReadWrite')
    try {
      $null = $fs.Seek($Tail.Pos, 'Begin')
      $buf = New-Object byte[] ([Math]::Max(0, $fs.Length - $Tail.Pos))
      if ($buf.Length) { $n = $fs.Read($buf, 0, $buf.Length) }
    } finally { $fs.Dispose() }
  } catch { return }
  $text = $Tail.Rest
  if ($n) { $Tail.Pos += $n; $text += [Text.Encoding]::UTF8.GetString($buf, 0, $n) }
  $parts = $text -split "`r?`n"
  $Tail.Rest = if ($Flush) { '' } else { $parts[-1] }
  $last = if ($Flush) { $parts.Count } else { $parts.Count - 1 }
  for ($i = 0; $i -lt $last; $i++) { if ($parts[$i]) { & $OnLine $parts[$i] } }
}

# 네이티브 명령을 판정만 하려고 돌린다 — stdout 은 줄 배열로 내고 stderr 는 버린다. 종료코드는 `$LASTEXITCODE` 에 남는다
#   (못 부르면 -1). 울타리가 없어 자식을 끝까지 기다린다 — 멎을 수 있는 「도나」는 `Measure-Runs` 로 묻는다.
# ⚠ **맨 `2>$null` 은 이 함수 하나에만 산다.** 버리는 것도 파워셸이 stderr 를 건드리는 자리라 `Stop` 아래서는 그 줄이 오류
#   레코드가 되어 설치를 끊는다(로그인 안 된 gh 의 안내 한 줄로도). 다른 자리는 뽑기 검사(claude-config `scripts/build-dist.sh`)가
#   막는다.
function Get-Quiet([string]$File, [string[]]$CmdArgs) {
  $prev = $ErrorActionPreference
  $ErrorActionPreference = 'Continue'
  try { return @(& $File @CmdArgs 2>$null) }
  catch { $global:LASTEXITCODE = -1; return @() }
  finally { $ErrorActionPreference = $prev }
}

# 네이티브 명령을 **그 파일의 꼴대로** 띄울 채비를 짓는다 — `Process.Start` 로 띄우는 두 울타리(`Invoke-ProbeCapped` ·
#   `Invoke-LoggedCapped`)가 이것 하나를 쓴다. 이름이 안 서거나 띄울 파일이 아니면 `$null` 이다.
# ⚠ **윈도우가 프로세스로 만드는 것은 실행 파일뿐이다.** `Get-Command` 가 집은 자리를 그대로 넘기면 npm 이 깐 `.ps1`
#   껍데기(`npm` · `claude` · `codex` · `copilot`)는 띄우기부터 `Win32Exception`(193)으로 지고, 그 판정은 「없다」로 읽혀
#   깔린 것을 다시 깔러 간다. 파워셸 연산자(`&`)는 그 꼴을 알아서 돌리지만 울타리를 두를 손잡이를 안 준다. 그래서 꼴마다
#   그 꼴을 읽는 호스트에 맡긴다:
#     `.ps1`        — Windows PowerShell 에 `-NoProfile -ExecutionPolicy Bypass -File` 로
#     `.cmd` `.bat` — `cmd.exe /d /s /c` 로. `/d` 는 사람이 걸어 둔 cmd 의 AutoRun 을 안 태우고, `/s` 는 바깥 따옴표
#                     한 쌍만 걷어 안의 따옴표를 그대로 둔다
#     그 밖          — 그대로
# 인자는 MSVCRT 규칙으로 싼 한 줄이다(`Join-NativeArgs` 가 짓는다) — 세 호스트가 다 그 규칙으로 낱낱을 가른다. 따옴표 안의
#   `%` 와 큰따옴표는 cmd 가 못 지켜 그 글자를 든 인자는 `.cmd` 에 못 넘긴다(지금 부르는 자리에는 없다).
# ⚠ **stdin 은 돌려 받고, 부르는 쪽이 띄운 직후 닫는다**(`$p.StandardInput.Close()`). npm 이 깐 `.ps1` 껍데기는 들어오는 것이
#   있으면(`$MyInvocation.ExpectingInput`) 끝까지 읽고서야 node 를 부른다 — 물려주면 이 설치기의 stdin 이 안 닫히는 파이프인
#   판(다른 프로그램이 부른 판)에서 `npm --version` 이 그 끝을 기다리다 울타리를 넘긴다.
function New-NativeStart([string]$File, [string]$ArgLine) {
  $c = $null
  try { $c = Get-Command $File -ErrorAction Stop | Select-Object -First 1 } catch { return $null }
  if ($c.CommandType -eq 'Alias') { $c = $c.ResolvedCommand }
  if ($c.CommandType -ne 'Application' -and $c.CommandType -ne 'ExternalScript') { return $null }
  $path = $c.Source
  $ext  = [IO.Path]::GetExtension($path).ToLowerInvariant()
  $tail = if ($ArgLine) { ' ' + $ArgLine } else { '' }
  # ⚠ **npm 이 곁에 `.cmd` 를 같이 깔았으면 그쪽으로 띄운다.** `.ps1` 껍데기는 부른 exe 가 아예 안 떠도(자리표시 파일 ·
  #   깨진 바이너리) `exit $LASTEXITCODE` 가 0 을 내, 깨진 CLI 가 「돈다」로 서고 그 뒤 걸음이 그 CLI 를 부른다. `.cmd` 는
  #   같은 실패를 0 이 아닌 값으로 낸다. `.cmd` 가 못 지키는 글자(`%` · 낱 안의 큰따옴표)를 든 인자면 `.ps1` 그대로다.
  if ($ext -eq '.ps1' -and $ArgLine -notmatch '%|\\"') {
    $cmdSib = [IO.Path]::ChangeExtension($path, '.cmd')
    if (Test-Path -LiteralPath $cmdSib -PathType Leaf) { $path = $cmdSib; $ext = '.cmd' }
  }
  $psi  = New-Object System.Diagnostics.ProcessStartInfo
  if ($ext -eq '.ps1') {
    $psi.FileName  = Join-Path $env:SystemRoot 'System32\WindowsPowerShell\v1.0\powershell.exe'
    $psi.Arguments = '-NoProfile -ExecutionPolicy Bypass -File "' + $path + '"' + $tail
  } elseif ($ext -eq '.cmd' -or $ext -eq '.bat') {
    $psi.FileName  = Join-Path $env:SystemRoot 'System32\cmd.exe'
    $psi.Arguments = '/d /s /c ""' + $path + '"' + $tail + '"'
  } else {
    $psi.FileName  = $path
    $psi.Arguments = $ArgLine
  }
  $psi.UseShellExecute        = $false
  $psi.RedirectStandardInput  = $true
  $psi.RedirectStandardOutput = $true
  $psi.RedirectStandardError  = $true
  return $psi
}

# 인자 낱낱을 한 줄로 싼다 — `ProcessStartInfo.ArgumentList` 가 이 파워셸(5.1 · .NET Framework)에 없어서다. 빈칸 · 따옴표 ·
#   cmd 연산자(`& | < > ^`)가 든 낱과 빈 낱만 MSVCRT 규칙으로 감싼다. 감싸도 MSVCRT 를 따르는 쪽은 같은 낱을 받는다.
function Join-NativeArgs([string[]]$CmdArgs) {
  return (@($CmdArgs) | ForEach-Object {
    if ("$_" -ne '' -and "$_" -notmatch '[\s"&|<>^]') { "$_" }
    else { '"' + (("$_" -replace '(\\*)"', '$1$1\"') -replace '(\\+)$', '$1$1') + '"' }
  }) -join ' '
}

# `Invoke-Logged` 와 같은 일에 시간 울타리(`$CapSec`)를 두른다 — 0 이상이면 그 종료코드 · -1 은 못 불렀다 · -2 는 넘겨서 나무째
#   거뒀다. 글자는 `$LogPath`(stdout)와 `$LogPath.err`(stderr) 둘에 붓는다.
# 칸이 제 몫을 스스로 지킨다 — 갱신을 바깥 명령에 맡기는 칸은 걸리는 시간이 밀린 양에 달려, 한 호출이 부르는 쪽 울타리를
#   혼자 다 먹을 수 있다. 부르는 쪽 울타리는 어느 칸이 먹었나를 모르고 거두면 안 돈 칸까지 잃으므로, 느린 칸 하나만 포기하고
#   뒤 칸이 돌게 한다. 포기해도 되는 칸(갱신)과 안 되는 칸(설치)은 부르는 쪽이 가린다.
# ⚠ **`Start-Process -PassThru` 로 띄우지 않는다** — 그것이 주는 Process 는 손잡이를 안 쥐어, 잡기 전에 자식이 끝나면
#   `ExitCode` 가 빈 값이다. `Process.Start` 는 띄우는 순간의 손잡이를 쥔다.
# 두 스트림을 파이프로 받아 `CopyToAsync` 가 파일에 붓는다(파워셸 스레드 없이 돈다) — 늘 읽으므로 파이프 버퍼가 차서 자식이
#   멈추지 않는다. `cmd /c … >` 로 감싸 파일로 돌리지 않는다 — 그러면 `Kill()` 이 자식 대신 cmd 만 죽인다.
# 나무째 거둔다 — `code` · `npm` 류는 제 자식을 띄우고 껍데기(`.cmd` · `.ps1`)는 그 호스트가 부모로 서서, 부모만 죽이면
#   손자가 남아 돈다. `Kill($true)` 는 이 파워셸(5.1 · .NET Framework)에 없어 `Stop-ProbeTree` 가 든다.
# 줄 넘기기는 `Invoke-Logged` 와 같은 규칙이다 — 하는 부름은 손에 넘기고 재는 부름은 `-Quiet`, 손은 `$OnLine` 이고 없으면 `Show-ChildLine`.
#   기다리는 동안 두 파일에 붙은 줄을 그 손에 넘긴다(`Read-LogTail` · 반 초 틈) — stderr 도 읽는다: git · npm · 셸 손은 진행을 거기 쓴다.
function Invoke-LoggedCapped([string]$File, [string[]]$CmdArgs, [string]$LogPath, [int]$CapSec, [scriptblock]$OnLine, [switch]$Quiet) {
  # 띄운 결과는 `Invoke-ProbeCapped` 와 같은 꼴로 `$script:ProbeLaunch` 에 남는다 — -1 의 까닭은 부르는 쪽이 `Format-ProbeWhy` 로 가른다
  $script:ProbeLaunch = @{ Started = $false; Err = $null; Line = $File }
  $psi = New-NativeStart $File (Join-NativeArgs $CmdArgs)
  if (-not $psi) { return -1 }
  if (-not $OnLine -and -not $Quiet) { $OnLine = ${function:Show-ChildLine} }
  $lock = if ($File -eq 'winget') { Enter-WingetLock } else { $null }
  $rc = -1; $took = [Diagnostics.Stopwatch]::StartNew()
  # 자식이 끝난 뒤 파이프의 꼬리를 다 붓기까지 기다리는 한도 — 그 끝은 파이프를 쥔 손자까지 다 나가야 온다.
  # 거둔 갈래는 안 기다린다 — 꼬리를 읽을 자리가 없고, 살아남은 손자가 울타리를 늘린다.
  $drainMs = 5000
  $sink = @()
  try {
    # 흘릴 때는 파일에 버퍼를 안 둔다 — 파일 스트림의 버퍼(4 KB)가 차기 전에는 짧은 줄이 파일에 안 닿아 `Read-LogTail` 이 못 본다
    $bufSize = if ($OnLine) { 1 } else { 4096 }
    $sink = @(New-Object IO.FileStream($LogPath, 'Create', 'Write', 'ReadWrite', $bufSize))
    $sink += New-Object IO.FileStream("$LogPath.err", 'Create', 'Write', 'ReadWrite', $bufSize)
    $p = [Diagnostics.Process]::Start($psi)
    $script:ProbeLaunch.Started = $true
    $p.StandardInput.Close()
    $pump = @($p.StandardOutput.BaseStream.CopyToAsync($sink[0]),
              $p.StandardError.BaseStream.CopyToAsync($sink[1]))
    $done = $false
    if ($OnLine) {
      $tails = @(@{ Path = $LogPath; Pos = 0; Rest = '' }, @{ Path = "$LogPath.err"; Pos = 0; Rest = '' })
      $until = (Get-Date).AddSeconds($CapSec)
      while (-not ($done = $p.WaitForExit(500)) -and (Get-Date) -lt $until) { foreach ($t in $tails) { Read-LogTail $t $OnLine } }
    } else { $done = $p.WaitForExit($CapSec * 1000) }
    if ($done) {
      try { $null = [Threading.Tasks.Task]::WaitAll($pump, $drainMs) } catch { }
      if ($OnLine) { foreach ($s in $sink) { $s.Flush() }; foreach ($t in $tails) { Read-LogTail $t $OnLine -Flush } }
      $rc = $p.ExitCode
    } else {
      try { Stop-ProbeTree $p } catch { }
      try { if (-not $p.HasExited) { $p.Kill() } } catch { }
      $rc = -2
    }
  } catch {
    $rc = -1
    $script:ProbeLaunch.Err = $_.Exception
    $script:ProbeLaunch.Line = "$($psi.FileName) $($psi.Arguments)"
  }
  finally {
    if ($lock) { Exit-WingetLock $lock }
    foreach ($s in $sink) { try { $s.Dispose() } catch { } }
    # 세부 기록은 파일을 닫은 뒤에 읽는다 — 쓰는 손이 쥔 동안은 읽기가 공유 위반으로 진다. -1 은 그 까닭을 머리 줄에 단다
    if (-not $Quiet) {
      try {
        $note = if ($rc -eq -1) { Format-ProbeWhy $rc $CapSec $script:ProbeLaunch } else { '' }
        Add-RunDetail $File $CmdArgs $rc $took.Elapsed.TotalSeconds @($LogPath, "$LogPath.err") $note
      } catch { }
    }
  }
  return $rc
}

# 울타리를 넘긴 프로브를 나무째 거둔다 — 두 울타리 손(`Invoke-LoggedCapped` · `Invoke-ProbeCapped`)이 쓴다. 거둠의 성공은
#   기다리지 않는다. 프로세스 목록을 못 읽으면 던진다 — 부르는 쪽이 뿌리만 끈다.
# ⚠ **자손은 부모보다 늦게 선 것만 잇는다** — 부모 PID 만 따라가면(`taskkill /T`) 그 PID 를 앞서 쥐었다 죽은 프로세스의 고아
#   (먼저 시작된 프로세스)까지 끈다.
# 뿌리를 먼저 쥔 손잡이(`$Proc`)로 끈다 — PID 를 남이 물려받았을 틈이 없고, 자식부터 끄면 그 끝을 기다리던 뿌리가 새 자식을
#   띄운다. 자손은 끄기 직전에 손잡이를 다시 쥐고 시작 시각이 목록의 것과 같을 때만 끈다 — 그 사이 PID 가 남에게 갔을 수 있다.
function Stop-ProbeTree([Diagnostics.Process]$Proc) {
  # 프로세스 목록 묻기에도 한도를 둔다 — 멎은 WMI 하나가 거둠을 세우면 울타리가 제 몫을 못 한다. 넘기면 던지고 부르는 쪽이 뿌리만 끈다
  $all = @(Get-CimInstance Win32_Process -Property ProcessId, ParentProcessId, CreationDate -OperationTimeoutSec 10 -ErrorAction Stop)
  $kids = @{}
  foreach ($x in $all) {
    $pp = [int]$x.ParentProcessId
    if (-not $kids.ContainsKey($pp)) { $kids[$pp] = New-Object System.Collections.ArrayList }
    [void]$kids[$pp].Add($x)
  }
  $tree = New-Object System.Collections.ArrayList
  $todo = New-Object System.Collections.Queue
  $root = @($all | Where-Object { [int]$_.ProcessId -eq $Proc.Id }) | Select-Object -First 1
  if ($root) { $todo.Enqueue($root) }
  while ($todo.Count) {
    $n = $todo.Dequeue()
    if (-not $kids.ContainsKey([int]$n.ProcessId)) { continue }
    foreach ($c in $kids[[int]$n.ProcessId]) {
      if ($c.ProcessId -ne $n.ProcessId -and $c.CreationDate -ge $n.CreationDate -and -not $tree.Contains($c)) { [void]$tree.Add($c); $todo.Enqueue($c) }
    }
  }
  try { if (-not $Proc.HasExited) { $Proc.Kill() } } catch { }
  foreach ($c in $tree) {
    $h = $null
    try {
      $h = Get-Process -Id ([int]$c.ProcessId) -ErrorAction Stop
      if ([Math]::Abs(($h.StartTime - $c.CreationDate).TotalMilliseconds) -lt 1) { $h.Kill() }
    } catch { } finally { if ($h) { $h.Dispose() } }
  }
}

# ── 백그라운드 부름 — 띄워 두고 뒤 걸음을 잇다가, 정한 자리에서 거둔다 ──────────────────────────
# 서로 안 기대는 오래 걸리는 부름(VS Code 확장 묶음 · 씨앗의 파이썬 패키지 · 표의 한 행을 까는 자식 `Start-RowChild`)을 뒤 걸음과
#   겹쳐 돌린다 — 사내 VDI 는 프로세스 띄우기와 작은 파일 쓰기가 느려, 확장 묶음과 파이썬 패키지를 앞에서 기다리면
#   설치가 오래 걸릴 수 있다. 띄우기 · 거두기는 이 넷이 든다.
#   `Start-BackRun` — 이름 · 명령 · 인자를 받아 띄우고 `$script:BackRuns` 에 그 이름으로 둔다. 같은 이름이 서 있으면 던진다.
#     `-EmptyCwd` 면 이 회차의 빈 폴더(`%TEMP%\claude-setup-<이름>-<PID>`)를 지어 그 안에서 띄우고 거둘 때 지운다. `-CapSec` 이 0 보다
#     크면 띄운 때부터 그 초가 울타리다(0 이면 끝까지 기다린다). `-Label` 은 거둘 때 아직 돌고 있으면 기다리는 줄에 댈 이름이다(비면 그
#     줄을 안 찍는다). `-Keep` 은 거두는 쪽이 받을 값이다. 못 띄우면 그 까닭을 기록 파일에 적어 둔다 — 거두면 -1 이다.
#   `Test-BackRun` — 그 이름이 아직 안 거둔 채 서 있나.
#   `Complete-BackRun` — 그 이름을 거둔다: 끝(울타리가 있으면 그 남은 몫, `-Within` 을 주면 그 초 안)까지 기다리고, 넘기면 나무째 거둔다.
#     안 끝났으면 띄울 때의 `-Label` 로 기다리는 줄을 한 번 찍는다 — `-Within` 을 준 거둠(나가는 길)은 부르는 쪽이 제 줄을 찍는다. 받은
#     글은 그때 한 번에 `$OnLine` 에 넘기고(없으면 `Show-ChildLine`) 세부 기록에 한 판을 남긴다. 내는 것 @{ Rc; Log; Sec; Keep } — `Rc` 는
#     `Invoke-LoggedCapped` 와 같은 값(0 이상 종료 값 · -1 못 띄웠다 · -2 넘겨서 거뒀다), `Log` 는 stdout 뒤에 stderr 를 이은 BOM 붙은 UTF-8
#     파일(지우는 것은 부르는 쪽이다), `Sec` 은 자식이 실제로 돈 초다. 서 있지 않은 이름이면 `$null`.
#   `Stop-BackRuns` — 아직 안 거둔 것을 다 거둔다. 정한 자리 앞에서 몸통이 나가는 길(`Stop-RunLog`)이 부른다.
# 띄우는 꼴 · 울타리 · 나무째 거두기는 `Invoke-LoggedCapped` 와 같은 손(`New-NativeStart` · `Process.Start` · `Stop-ProbeTree`)이 든다.
# ⚠ **자식의 글은 거둘 때 찍는다** — 띄운 동안 화면에 쓰면 뒤 걸음의 머리줄 · 진행 줄 사이에 끼어, 화면 껍데기가 그 줄을 엉뚱한 걸음의
#   주제 뒤에 붙인다. 진행 줄(`Show-ExtProgress` 의 「다운로드 중」)은 「…중」 꼴이라 거둔 뒤에 찍으면 거짓이 되므로, 거둘 때는 경보만
#   올린다.
# ⚠ **띄운 것은 몸통이 나가기 전에 다 거둔다** — 고아로 남은 `code` · `pip` 는 다음 회차의 같은 부름과 겹쳐 같은 폴더에 쓰고, 화면 기록은
#   그 끝을 못 남긴다. 흐름은 정한 자리에서 거두고, 그 앞에서 나가는 길(잡히지 않은 던짐의 `trap`)은 `Stop-RunLog` 가 거둔다.
# 이 넷은 `$script:BackRuns` 가 없어도(첫 부름 전) 선다 — 칸 경계 검사가 흐름만 떼어 이 손을 부른다.
function Start-BackRun([string]$Name, [string]$File, [string[]]$CmdArgs, [int]$CapSec = 0, [switch]$EmptyCwd, [string]$Label = '', $Keep) {
  if ($null -eq $script:BackRuns) { $script:BackRuns = [ordered]@{} }
  if ($script:BackRuns.Contains($Name)) { throw "백그라운드 부름 — 이미 띄운 이름: $Name" }
  $log = [IO.Path]::GetTempFileName()
  $run = @{ Name = $Name; File = $File; Args = @($CmdArgs); Cap = $CapSec; Log = $log; At = (Get-Date); Keep = $Keep; Label = $Label
            Took = [Diagnostics.Stopwatch]::StartNew(); Proc = $null; Pump = @(); Sink = @(); Cwd = '' }
  $script:BackRuns[$Name] = $run
  try {
    $psi = New-NativeStart $File (Join-NativeArgs $CmdArgs)
    if (-not $psi) { throw "$File 을 이 창에서 띄울 수 없음" }
    if ($EmptyCwd) {
      $cwd = Join-Path ([IO.Path]::GetTempPath()) "claude-setup-$Name-$PID"
      try { New-Item -ItemType Directory -Path $cwd -Force -ErrorAction Stop | Out-Null }
      catch { throw "빈 작업 폴더를 만들지 못해 실행하지 않음 ($cwd) — $($_.Exception.Message)" }
      $run.Cwd = $cwd
      $psi.WorkingDirectory = $cwd
    }
    # 파일 버퍼는 기본 크기다 — 이 글은 거둘 때 닫힌 파일에서 읽으므로, 흘려 읽는 `Invoke-LoggedCapped`(1 바이트)처럼 바로 닿을 까닭이 없다
    $run.Sink = @(New-Object IO.FileStream($log, 'Create', 'Write', 'ReadWrite', 4096))
    $run.Sink += New-Object IO.FileStream("$log.err", 'Create', 'Write', 'ReadWrite', 4096)
    $p = [Diagnostics.Process]::Start($psi)
    $p.StandardInput.Close()
    $run.Proc = $p
    $run.Pump = @($p.StandardOutput.BaseStream.CopyToAsync($run.Sink[0]),
                  $p.StandardError.BaseStream.CopyToAsync($run.Sink[1]))
  } catch {
    foreach ($s in $run.Sink) { try { $s.Dispose() } catch { } }
    $run.Sink = @()
    try { [IO.File]::WriteAllText($log, "백그라운드로 띄우지 못함 — $(Say-Why $_)") } catch { }
  }
}

function Test-BackRun([string]$Name) {
  return [bool]($script:BackRuns -and $script:BackRuns.Contains($Name))
}

function Complete-BackRun([string]$Name, [scriptblock]$OnLine, [int]$Within = -1) {
  if (-not (Test-BackRun $Name)) { return $null }
  $run = $script:BackRuns[$Name]
  if (-not $OnLine) { $OnLine = ${function:Show-ChildLine} }
  $p = $run.Proc
  $rc = -1
  $waited = [Diagnostics.Stopwatch]::StartNew()
  try {
    if ($p) {
      # 기다릴 끝 — 울타리의 남은 몫과 `-Within` 가운데 이른 것. 둘 다 없으면 끝까지다
      $left = [double]::PositiveInfinity
      if ($run.Cap -gt 0) { $left = [Math]::Max(0, $run.Cap - $run.Took.Elapsed.TotalSeconds) }
      if ($Within -ge 0) { $left = [Math]::Min($left, $Within) }
      if (-not $p.HasExited -and $run.Label -and $Within -lt 0) {
        Say-Busy $run.Label 'wait' @('백그라운드에서 실행 중', "$([int]$run.Took.Elapsed.TotalSeconds)초째")
      }
      # 반 초씩 기다린다 — 끝까지 한 번에 기다리는 .NET 부름은 그동안 Ctrl+C 를 못 받는다
      while (-not $p.WaitForExit(500) -and $waited.Elapsed.TotalSeconds -lt $left) { }
      if ($p.HasExited) {
        try { $null = [Threading.Tasks.Task]::WaitAll($run.Pump, 5000) } catch { }
        $rc = $p.ExitCode
      } else {
        try { Stop-ProbeTree $p } catch { }
        try { if (-not $p.HasExited) { $p.Kill() } } catch { }
        $rc = -2
      }
    }
  } catch { $rc = -1 }
  finally {
    foreach ($s in $run.Sink) { try { $s.Dispose() } catch { } }
    if ($run.Cwd) { Remove-Item -LiteralPath $run.Cwd -Recurse -Force -ErrorAction SilentlyContinue }
    $script:BackRuns.Remove($Name)
  }
  # 걸린 초는 자식이 실제로 돈 초다 — 거둔 때까지로 재면 겹쳐 돈 걸음의 몫이 섞여 무엇이 느렸나를 못 가른다. 제 발로 끝난 자식만 그
  #   프로세스의 시각으로 잰다 — 방금 나무째 거둔 자식은 끝 시각이 0(1601년)으로 읽혀 음수가 나므로 띄운 때부터 거둔 때까지다
  $sec = $run.Took.Elapsed.TotalSeconds
  if ($p -and $rc -ge 0 -and $p.HasExited) { try { $t = ($p.ExitTime - $p.StartTime).TotalSeconds; if ($t -ge 0) { $sec = $t } } catch { } }
  $note = '백그라운드 · {0:HH:mm:ss} 에 띄움 · 거둘 때 {1:N1}초 기다림' -f $run.At, $waited.Elapsed.TotalSeconds
  try { Add-RunDetail $run.File $run.Args $rc $sec @($run.Log, "$($run.Log).err") $note } catch { }
  # 두 흐름을 BOM 붙은 UTF-8 한 파일로 잇는다 — 앞에서 부르던 손(`Invoke-Logged`)의 기록 꼴이다. 진 판의 끝 줄(`Show-Log` — 인코딩을 안 박고
  #   BOM 으로 가린다)과 까닭 가르기가 stderr 의 글까지 본다. 차례는 stdout 다음 stderr 다
  try {
    $both = (@($run.Log, "$($run.Log).err") | ForEach-Object {
      $t = if (Test-Path -LiteralPath $_) { [IO.File]::ReadAllText($_, [Text.Encoding]::UTF8) } else { '' }
      if ($t -and -not $t.EndsWith("`n")) { $t + "`r`n" } else { $t }
    }) -join ''
    [IO.File]::WriteAllText($run.Log, $both, (New-Object Text.UTF8Encoding($true)))
  } catch { }
  Remove-Item -LiteralPath "$($run.Log).err" -ErrorAction SilentlyContinue
  foreach ($l in @(Get-Content -LiteralPath $run.Log -Encoding UTF8 -ErrorAction SilentlyContinue)) { if ("$l".Trim()) { & $OnLine "$l" } }
  return @{ Rc = $rc; Log = $run.Log; Sec = $sec; Keep = $run.Keep }
}

# 정한 자리 앞에서 몸통이 나갈 때 — 아직 안 거둔 부름마다 `$BackRunExitWait` 초까지 끝을 기다리고, 넘기면 나무째 거둔다. 화면과 세부
#   기록에 한 판씩 남긴다. 반쯤 깐 꾸러미가 남지 않게 끄기보다 기다리기가 먼저다. 이 손은 안 던진다 — 나가는 길의 `trap` 안에서도 돈다.
#   기다림의 끝은 하나다 — 부름마다 따로 `$BackRunExitWait` 를 주면 둘이 남았을 때 차례로 기다려 그 곱절을 선다. 그동안 다른 부름도 같이
#   돌고 있으므로 한 마감으로 다 거둔다.
#   띄울 때의 `-Keep` 이 `Clean`(지울 파일 목록)을 든 해시면 그 파일도 지운다 — 정한 자리의 거두는 손이 읽고 지우던 것(데스크탑 앱 자식의
#   요청 · 결과 · 세부 기록)이라 이 길에서는 아무도 안 지운다.
function Stop-BackRuns {
  if (-not $script:BackRuns) { return }
  $until = [Diagnostics.Stopwatch]::StartNew()
  foreach ($n in @($script:BackRuns.Keys)) {
    try {
      $left = [Math]::Max(0, [int]($BackRunExitWait - $until.Elapsed.TotalSeconds))
      Write-Host "  ! 백그라운드 작업 「$n」 — 설치가 도중에 끝나 이 작업이 끝나기를 기다립니다 (최대 ${left}초)" -ForegroundColor Yellow
      $r = Complete-BackRun $n $null $left
      # 거둔 값만 댄다 — 깔았나를 재는 손(`Complete-Extension` · `Complete-PipPackages`)은 이 길에서 안 돌아, 결과는 다음 설치가 다시 잰다
      $said = if ($r.Rc -eq -2) { "${left}초 안에 끝나지 않아 중지함" } else { "끝남 (종료 코드 $($r.Rc))" }
      Write-Host "    · 백그라운드 작업 「$n」 — $said · 결과는 다음 설치에서 다시 확인" -ForegroundColor Yellow
      $clean = @(if ($r.Keep -is [hashtable] -and $r.Keep.Clean) { @($r.Keep.Clean) })
      Remove-Item -LiteralPath (@($r.Log, "$($r.Log).err") + $clean) -ErrorAction SilentlyContinue
    } catch { }
  }
}

# 「도나」를 묻는 한 번에 주는 한도 — `--version` 류의 즉답에 20초면 넉넉하다. 느린 기계를 재는 값이 아니라 멈춤을 가르는
#   값이다: 짧게 잡으면 멀쩡한 자리가 「못 쟀다」로 남아 설치가 성공으로 안 끝나고, 길게 잡아도 잃는 것은 멎은 한 자리의
#   그 초뿐이라 의심스러우면 길게 잡는다. 넘기면 한 번 다시 재므로(`$ProbeTries`) 정말 멎은 물음 하나가 쓰는 초는 이 값의 그 배다.
$ProbeCap = 20
# `Measure-Runs` 가 울타리를 넘긴 물음을 띄우는 판의 수 — 보안 에이전트가 띄우기를 가끔 울타리 언저리만큼 붙드는 PC 가 있어, 넘김
#   한 번을 「못 쟀다」로 굳히지 않고 한 번 더 띄운다. 그 멈춤이 한 판에 두 번 겹칠 일은 드물고, 늘리면 정말 멎은 PC 의 기다림만 는다.
$ProbeTries = 2
# 할 일을 가르려고 「무엇이 깔렸나 · 무엇을 올릴까」를 묻는 바깥 명령의 한도 — 넘기면 「못 쟀다」다. 위와 같이 멈춤을 가르는 값이라
#   의심스러우면 길게 둔다.
$WingetListCap = 120   # winget 의 첫 부름은 원본을 새로 받느라 수십 초를 쓰고, 막힌 소스를 붙든 사내 회선에서는 더 쓴다
$NpmViewCap    = 60    # 레지스트리에 판 하나를 묻는 GET 이라 평소 1초 안팎이다 — 느린 프록시를 넉넉히 덮는다
$ExtListCap    = 60    # `code` 가 node 를 띄워 깔린 확장을 읽는다 — VDI 에서 몇 초씩 걸리는 자리라 `--version` 울타리보다 길게 둔다
$VendorHeadCap = 15    # 벤더에 판을 묻는 요청 한 번(`Invoke-VendorAsk` — 넘김 주소 · 목록 쪽 · 피드) — 받지 않으므로 평소 1초 안팎이다. 넘기면 「모른다」로 winget 목록에 물러선다
$VendorPageMax = 1MB   # 판을 읽으려고 GET 하는 쪽(목록 · 피드)에서 읽는 몸통의 끝 — 목록 쪽이 수십 KB 다. 넘는 꼬리는 안 읽는다
$VendorListTries = 3   # 목록 쪽(`listing`)에서 받을 파일이 있나를 HEAD 로 묻는 판의 수 — 높은 판부터 묻는다. 보안 고침만 낸 판이 이보다 많이 이어지면 winget 으로 물러선다
$VendorMirrorTries = 8      # 미러 순위(`Mirrors = 'metalink'`)에서 빠르기를 재는 곳의 수 — 가까운 곳부터. 순위는 묻는 쪽의 대륙 미러를 앞에 세운다
$VendorMirrorProbe = 4MB    # 한 곳을 재려고 받는 앞 토막 — 작으면 연결을 여는 시간만 잰다
$VendorMirrorCap   = 4      # 곳들을 한꺼번에 재는 마감 초 — 넘기면 그때까지 받은 양으로 잰다. 고르기 전체가 Metalink 한 번 묻기와 이 초 안팎이다
$DownloadParts    = 8       # 큰 것을 나눠 받는 연결 수(`Get-DownloadParts`) — 연결 하나의 빠르기를 묶는 길(먼 지연 · 프록시)에서는 연결 수를 늘려도 회선이 포화되어 속도가 나아지지 않는다.
$DownloadSplitMin = 20MB    # 이보다 작은 것은 한 연결로 받는다 — 조각을 여는 값이 받는 시간을 넘는다. 수십 MB 대의 벤더 zip(qpdf 약 23MB)이 나눠 받는 쪽에 든다
# 받는 동안 진척 줄(10% 눈금 · 25 MB 눈금)을 찍나 — 받는 자 둘(`Get-Download` · `Get-DownloadParts`)이 읽는다. 백그라운드 자식(`-RowOnly`)은
#   끄고 돈다 — 그 줄은 거둘 때 한꺼번에 다시 찍혀 「지금 받는 중」이 아니라 지난 눈금만 늘어놓는다. 끝 줄(「다운로드 완료」)은 늘 찍는다.
$DownloadTicks = $true
$ClaudePluginCap = 60  # `claude plugin list` · `plugin marketplace list` — node 로 선 CLI 가 플러그인 기록을 읽는다. 첫 실행에 초기화 작업이 걸릴 수 있어 여유를 둔다.
# 끝 검증이 묻는 바깥 명령의 한도 — 넘기면 그 칸이 「못 쟀다」다. 위와 같이 멈춤을 가르는 값이라 의심스러우면 길게 둔다.
$ToolHomesCheckCap = 120   # 손(`tool-homes.py check`)이 도구 홈 넷의 규범 · 룰 · 에이전트 · 스킬을 표와 견준다 — 파일을 읽기만 하는데, 느린 디스크와 보안 소프트가 낀 VDI 를 넉넉히 덮는다
# 상태를 바꾸는 바깥 명령의 한도 — 넘기면 거두고 「못 했다」로 간다. 무인 판이 사람을 기다리는 창 앞에서 영영 서지 않게 한다.
$VcRedistCap   = 900   # VC++ 재배포 패키지를 받고(17.8 MB) 까는 한 번 — 사내 회선의 받기와 승인 창을 누를 사람의 몫까지 넉넉히 덮는다
$AppUpdaterCap = 900   # 제 갱신기(`Invoke-AppUpdater` · `Invoke-CliUpdater`)가 새 판을 받아 펼치는 한 번 — Claude 의 통짜 꾸러미가 수백 MB 라 사내 회선의 받기를 넉넉히 덮는다
$WingetRemoveCap = 300 # 벤더 사본이 갈음한 winget 휴대용 꾸러미 하나를 걷는 한 번(`Remove-WingetCopy`) — 파일을 지우고 PATH 줄을 걷는다. 원본을 새로 받는 첫 부름까지 덮는다
$BackRunExitWait = 300 # 설치가 도중에 끝날 때 안 거둔 백그라운드 부름(`Stop-BackRuns`)의 끝을 기다리는 초 — 백그라운드 작업이 오래 걸릴 수 있어 제한 시간을 둔다. 넘기면 나무째 거둔다.

# 울타리를 넘긴 프로브 — **넘김 하나가 한 줄이다.** 같은 명령이 여러 자리에서 넘기면 그 수만큼 서고, 줄마다 명령(`Probe`) ·
#   부른 자리(`Site` — 이 파일의 행) · 한도(`Cap`)를 든다. 끝 검증이 이것을 명령마다 「몇 자리 · 몇 번」으로 센다.
# ⚠ **두 목록 다 `List[hashtable]` 이다** — `List[object]` 는 `@(…)` 로 싸는 순간 이 파워셸(5.1)이 「Argument types do not
#   match」로 던진다.
$script:ProbeTimedOut = New-Object System.Collections.Generic.List[hashtable]
# 넘김 때문에 하지도 건너뛰지도 않은 걸음(`Add-UnmeasuredStep`) — 끝 검증이 「안 한 걸음」 `[?]` 로 찍는다.
$script:UnmeasuredSteps = New-Object System.Collections.Generic.List[hashtable]
# `Measure-Runs` 가 `unmeasured` 를 낸 물음(「명령 인자」 글자)마다 그 까닭 — 「``명령`` 이 …」 뒤에 이어 읽히는 꼴(`Format-ProbeWhy`).
#   못 잰 줄을 찍는 두 자리(`Add-UnmeasuredStep` · 끝 검증의 `[?]` 칸)가 `Get-ProbeWhy` 로 읽는다.
$script:ProbeWhy = @{}
# 이 판에서 `yes` 를 낸 물음 — 열쇠는 「명령 인자|집은 실행 파일 자리|그 파일의 고친 시각」이다. `Measure-Runs` 가 같은 물음을 다시 띄우지 않고 읽는다.
$script:ProbeYes = @{}

# 「그 명령이 도나」를 세 값으로 잰다 — 명령 · 인자 · 부른 행(`$Site`, 없으면 이 함수를 부른 행)을 받아 `yes`(0 으로 끝났다) ·
#   `no`(그 이름이 이 창에 없다) · `unmeasured`(이름은 서는데 울타리를 넘겼거나 · 못 띄웠거나 · 0 아닌 값으로 끝났다)를 낸다.
#   넘김은 `$script:ProbeTimedOut` 에, 못 잰 까닭은 `$script:ProbeWhy` 에 남는다. 설치기의 「도나」는 다 이 자를 거친다.
# `$ProbeCap` 울타리를 두른다 — 보안 소프트가 낀 PC 에서 `--version` 하나가 안 돌아오면 울타리 없는 부름(`Get-Quiet`)은 그
#   걸음에서 설치를 영영 세운다. 멈추는 까닭은 우리 밖이라 쫓지 않고, 멈춰도 설치가 끝나게 한다.
# ⚠ **「없다」는 이름이 없을 때만이다 — 선 이름이 진 것과 넘김은 「못 쟀다」다**. 그것을
#   「없다」로 읽으면 깔린 것 위에 `winget install` 을 건다. 부재에 기대 상태를 바꾸는 자리(깔기 · 올리기나 걷기를
#   건너뛰기)는 참 · 거짓이 아니라 이 세 값으로 묻고, `unmeasured` 면 하지도 건너뛰지도 않고 `Add-UnmeasuredStep` 으로 남긴다.
# 예외 하나 — 윈도우의 앱 실행 별칭 자리(`…\Microsoft\WindowsApps\`)에서 0 아닌 값으로 끝났거나 못 띄운 것은 「없다」다. 윈도우가
#   거기 두는 스토어행 `python` 껍데기는 진짜가 없을 때 0 아닌 값을 내라고 있는 것이고, 낡아 못 띄우는 별칭도 같다 — 못
#   쟀다로 읽으면 그 PC 에 파이썬이 영영 안 깔린다. 넘김은 거기서도 못 쟀다다. 스토어로 깐 진짜 파이썬도 그 자리에 서므로,
#   그것이 지면 winget 판을 곁에 하나 더 깐다.
# 한 판 안에서는 묻는 수가 멈춤의 확률을 곱한다 — 띄우기가 가끔 붙들리는 PC 에서 같은 물음을 자리마다 새로 띄우면 그 가운데 한 번이
#   그 자리의 단계를 뺀다. 그래서 둘을 한다:
#   · `yes` 는 그 판 동안 기억한다(`$script:ProbeYes`) — 같은 명령 · 인자가 같은 실행 파일로 풀리고 그 파일이 그대로면 다시 안 띄운다.
#     판 도중에 `yes` 가 거짓이 될 길은 둘이다 — 다른 실행 파일을 집거나(PATH 가 바뀜), 같은 자리의 파일을 올리기가 다시 쓴 것(갱신기 ·
#     winget · npm 이 제자리에 덮는다). 열쇠에 자리와 그 파일의 고친 시각을 함께 넣어 둘 다 새로 잰다.
#   · 넘김은 `$ProbeTries` 판까지 다시 띄운다 — 0 이면 `yes` 이고 넘김으로 안 남는다. 0 아닌 끝 · 못 띄움은 다시 안 띄운다(즉답이라
#     일시 멈춤의 꼴이 아니다).
#   `no` · `unmeasured` 는 기억하지 않는다 — 깐 뒤 다시 묻는 자리가 새로 깐 것을 `yes` 로 읽어야 한다.
function Measure-Runs([string]$Cmd, [string]$Arg, [int]$Site = 0) {
  if (-not $Site) { $Site = $MyInvocation.ScriptLineNumber }
  $c = Get-Command $Cmd -ErrorAction SilentlyContinue | Select-Object -First 1
  if (-not $c) { return 'no' }
  $probe = "$Cmd $Arg"
  $stamp = try { (Get-Item -LiteralPath $c.Source -ErrorAction Stop).LastWriteTimeUtc.Ticks } catch { '' }
  $known = "$probe|$($c.Source)|$stamp"
  if ($script:ProbeYes.ContainsKey($known)) { return 'yes' }
  for ($try = 1; $try -le $ProbeTries; $try++) {
    # 울타리 손을 갈아 끼운 판(검사의 대역)은 띄운 결과를 안 남긴다 — 앞 부름의 것을 읽지 않게 비우고 부른다
    $script:ProbeLaunch = $null
    $took = [Diagnostics.Stopwatch]::StartNew()
    $rc = Invoke-ProbeCapped $Cmd $Arg $ProbeCap
    if ($rc -eq 0) { $script:ProbeYes[$known] = $true; return 'yes' }
    $why = Format-ProbeWhy $rc $ProbeCap $script:ProbeLaunch
    $again = ($rc -eq -2 -and $try -lt $ProbeTries)
    # 진 판은 세부 기록에 한 줄 — 풀린 자리 · 종료 값 · 까닭, 다시 재는 판이면 그 말도. 선 판은 안 적는다(재는 부름은 기록에 안
    #   남기는 규칙): 진 것이 다 남으므로 그 판에 같은 이름의 줄이 없으면 그 앞뒤의 물음은 섰다
    try { Add-RunDetail $Cmd @($Arg) $rc $took.Elapsed.TotalSeconds @() "프로브 · $($c.Source) · $why$(if ($again) { ' · 다시 잼' })" } catch { }
    if (-not $again) { break }
  }
  if ($rc -eq -2) { $script:ProbeTimedOut.Add(@{ Probe = $probe; Site = $Site; Cap = $ProbeCap }) }
  elseif ("$($c.Source)" -like '*\Microsoft\WindowsApps\*') { return 'no' }
  $script:ProbeWhy[$probe] = $why
  return 'unmeasured'
}

# `Measure-Runs` 가 그 물음에 `unmeasured` 를 낸 까닭 — 남은 것이 없으면 울타리 넘김 글이다.
function Get-ProbeWhy([string]$Probe) {
  if ($script:ProbeWhy -and $script:ProbeWhy.ContainsKey($Probe)) { return $script:ProbeWhy[$Probe] }
  return "${ProbeCap}초 안에 안 끝나"
}

# 「그 명령이 도나」를 참 · 거짓으로 — `Measure-Runs` 가 `yes` 일 때만 참이다. 스무 자리 넘게 `if` 의 조건으로 쓴다.
# ⚠ **거짓은 「없다」가 아니다** — 넘김도, 선 이름이 진 것도 거짓이다. 거짓에 기대 깔거나 일을 빼는 자리는 이 자가 아니라
#   `Measure-Runs` 로 묻는다. 넘긴 것은 그 자리와 함께 `$script:ProbeTimedOut` 에 남아 끝 검증이 센다.
function Test-Runs([string]$Cmd, [string]$Arg) {
  return ((Measure-Runs $Cmd $Arg $MyInvocation.ScriptLineNumber) -eq 'yes')
}

# 부재에 기대 상태를 바꾸는 자리가 `unmeasured` 를 받으면 부른다 — 그 자리에서 노란 줄을 찍고 끝 검증의 「안 한 걸음」에
#   남긴다. `$Step` 은 안 한 걸음의 이름, `$Probe` 는 못 잰 물음, `$Held` 는 무엇을 안 했나, `$Why` 는 그 물음이 어떻게 졌나다
#   (「``$Probe`` 이 …」 뒤에 이어 읽히는 꼴 — 비우면 `Measure-Runs` 가 그 물음에 남긴 까닭(`Get-ProbeWhy`)이다). 하나라도
#   남으면 설치는 성공이 아니다(끝 검증). `$Redo` 는 그 프로그램이 깨졌을 때 사람이 손으로 다시 까는 명령이다 — 아는 자리(winget
#   Id 를 든 행)만 넘기고, 끝 검증이 그 걸음 아래 찍는다.
#   넘김이 아닌 못 잼(winget 의 종료 값 · 던진 오류 · 도구가 없음)은 부르는 쪽이 제 까닭을 `$Why` 로 넘긴다 — 넘김 글로 찍으면
#   사람이 멎은 것을 찾아 헤맨다.
function Add-UnmeasuredStep([string]$Step, [string]$Probe, [string]$Held, [string]$Why = '', [string]$Redo = '') {
  if (-not $Why) { $Why = Get-ProbeWhy $Probe }
  $script:UnmeasuredSteps.Add(@{ Step = $Step; Probe = $Probe; Held = $Held; Why = $Why; Redo = $Redo })
  Write-Host "  ! $Step — 확인하지 못함: ``$Probe`` 이 $Why $Held (없다는 뜻은 아님)" -ForegroundColor Yellow
}

# 울타리 손(`Invoke-LoggedCapped`)이 -2 를 낸 자리가 부른다 — 넘김 한 줄(명령 · 부른 행 · 한도)을 `$script:ProbeTimedOut` 에 남겨
#   끝 검증이 센다. `Measure-Runs` 밖에서 울타리를 두른 자리(할 일을 가르는 바깥 명령)의 몫이다.
function Add-ProbeOverflow([string]$Probe, [int]$Cap) {
  $script:ProbeTimedOut.Add(@{ Probe = $Probe; Site = $MyInvocation.ScriptLineNumber; Cap = $Cap })
}

# 울타리 손이 낸 값을 「``명령`` 이 …」 뒤에 이어 읽히는 까닭으로 — -2 넘김 · -1 못 띄움 · 그 밖은 종료 값.
#   `$Launch` 는 그 부름 바로 뒤의 `$script:ProbeLaunch` 다(두 울타리 손이 남긴다). 주면 -1 을 가른다 — 자식이 섰고 예외가 없으면 자식이
#   스스로 낸 -1(강제로 꺼진 자식의 값)이고, 예외면 맨 안쪽의 갈래 · Win32 번호 · 첫 줄과 띄우려던 줄을 붙이고, 둘 다 아니면 이름이 띄울
#   실행 파일로 안 풀린 것이다 — 「띄우지 못해」만으로는 사람이 무엇이 막았나를 못 찾는다. 안 주면 -1 은 늘 못 띄움이다.
function Format-ProbeWhy([int]$Rc, [int]$Cap, $Launch = $null) {
  if ($Rc -eq -2) { return "${Cap}초 안에 안 끝나" }
  if ($Rc -ne -1) { return ('{0} (0x{0:X8}) 로 끝나' -f $Rc) }
  if (-not $Launch) { return '띄우지 못해' }
  if (-not $Launch.Err) {
    if ($Launch.Started) { return ('{0} (0x{0:X8}) 로 끝나' -f $Rc) }
    return "띄우지 못해 (이 창에서 띄울 실행 파일로 풀리지 않음 — $($Launch.Line))"
  }
  $e = $Launch.Err
  while ($e.InnerException) { $e = $e.InnerException }
  $num = if ($e -is [ComponentModel.Win32Exception]) { " $($e.NativeErrorCode)" } else { '' }
  $what = "$($e.GetType().Name)$num : $((("$($e.Message)" -split '\r?\n')[0]).Trim()) — $($Launch.Line)"
  if ($what.Length -gt 240) { $what = $what.Substring(0, 240) + '…' }
  if ($Launch.Started) { return "띄운 뒤 끝을 읽지 못해 ($what)" }
  return "띄우지 못해 ($what)"
}

# `Measure-Runs` 가 쓰는 울타리 — 종료코드만 쥐고 글자는 버린다. 내는 값은 `Invoke-LoggedCapped` 와 같다(0 이상 · -1 · -2).
#   거두는 길도 같지만 판정만 재는 자리라 임시 파일을 안 연다.
# ⚠ **파워셸 연산자(`&`)로 부르지 않는다** — `&` 로 부른 자식에는 울타리를 두를 손잡이가 없다. `Process.Start` 가 쥐어 주는
#   손잡이가 `WaitForExit(ms)` 와 거둠의 전제이고, 파일의 꼴은 `New-NativeStart` 가 가른다.
# 거둠의 성공을 기다리지 않는다 — `taskkill /T /F` 도 관리자 `Stop-Process -Force` 도 못 끄는 자식이 있다. 걸어 보고 바로 -2 를
#   내고, 손잡이를 `Dispose` 로 놓아 이 프로세스가 남은 자식에 매이지 않는다.
# 띄운 결과는 `$script:ProbeLaunch` 에 남는다 — @{ Started = 자식이 섰나; Err = 띄우거나 기다리다 던진 예외; Line = 띄우려던 줄(실행
#   파일로 안 풀렸으면 받은 이름) }. -1 은 「못 띄웠다」와 「자식이 스스로 -1 로 끝났다(다른 프로그램이 강제로 끈 자식의 값)」 둘 다라
#   값만으로는 못 가른다 — 부르는 쪽이 `Format-ProbeWhy` 에 이것을 넘겨 까닭을 가른다.
function Invoke-ProbeCapped([string]$File, [string]$Arg, [int]$CapSec) {
  $script:ProbeLaunch = @{ Started = $false; Err = $null; Line = $File }
  $psi = New-NativeStart $File $Arg
  if (-not $psi) { return -1 }
  $p = $null
  try {
    $p = [Diagnostics.Process]::Start($psi)
    $script:ProbeLaunch.Started = $true
    $p.StandardInput.Close()
    # ⚠ **두 스트림을 읽어 버린다** — 안 읽으면 파이프 버퍼가 차서 자식이 멈추고, 울타리가 우리 손으로 만든 멈춤을 잰다.
    #   비동기로 걸어 두고 결과는 안 쓴다.
    $null = $p.StandardOutput.ReadToEndAsync()
    $null = $p.StandardError.ReadToEndAsync()
    if ($p.WaitForExit($CapSec * 1000)) { return $p.ExitCode }
    try { Stop-ProbeTree $p } catch { }
    try { if (-not $p.HasExited) { $p.Kill() } } catch { }
    return -2
  } catch {
    $script:ProbeLaunch.Err = $_.Exception
    $script:ProbeLaunch.Line = "$($psi.FileName) $($psi.Arguments)"
    return -1
  }
  finally { if ($p) { try { $p.Dispose() } catch { } } }
}

# 그 이름의 예약 작업이 있나 — 못 물으면 `$false` 다(못 묻는 것과 없는 것은 다른 명제지만 부르는 자리가 둘로 할 일이 같다).
# ⚠ **`Get-ScheduledTask` 를 맨손으로 안 부른다** — 스케줄러 모듈이 없는 판의 「그런 명령이 없다」는 `-ErrorAction
#   SilentlyContinue` 로 안 막혀, `Stop` 아래서 자동 실행 한 칸 때문에 설치가 통째로 죽는다. `try` 가 받는다.
function Test-ScheduledTaskExists([string]$Name) {
  try { return [bool](Get-ScheduledTask -TaskName $Name -ErrorAction SilentlyContinue) }
  catch { return $false }
}

# 자동 실행 작업이 있나 — `Test-ScheduledTaskExists` 를 그대로 부른다.
function Test-AutoRunTask([string]$Name) {
  return (Test-ScheduledTaskExists $Name)
}

# 자동 실행 작업 셋(로그온 · 밤 · 기존 EP 로그인)을 걷는다 — 「마무리」의 자동 실행 끄기와 걷어내기가 같이 쓴다. 작업마다 따로 걷어 하나를
#   못 걷어도 나머지는 걷는다. 내는 것 — 걷은 작업 이름들. 못 걷은 것은 노란 줄이다(작업 스케줄러가 막은 PC 는 IT 몫이다).
function Remove-AutoRunTasks {
  $gone = @()
  foreach ($tn in @($AutoRunTaskName, $AutoRunNightTaskName, $AutoRunEpTaskName)) {
    try {
      if (Test-AutoRunTask $tn) {
        Unregister-ScheduledTask -TaskName $tn -Confirm:$false -ErrorAction Stop
        $gone += $tn
      }
    } catch {
      Write-Host "  ! 자동 실행 스케줄러 등록 해제 실패 ($tn) — $(Say-Why $_)" -ForegroundColor Yellow
    }
  }
  return $gone
}

# 깃발 없는 판의 자동 실행 — 짐의 `#autorun` 지시로 켬(`$true`) · 걷음(`$false` — 지시가 `no`) · 그대로 둠(`$null`)을 낸다. 「자동
#   실행을 켜나」 칸이 `-AutoRun` · `-NoAutoRun` 이 없을 때 이 답을 쓰고, `-Describe` 가 같은 답을 `autorun|on·off` 로 내 설치 창의 칸이
#   그대로 뜬다(그대로 둠은 작업이 있나로) — 창이 규칙을 따로 지으면 지시가 `no` 인 판에서 둘이 갈린다.
# ⚠ **`yes` 여도 사람이 끈 PC 는 다시 안 켠다** — 짐이 늘 `yes` 를 실어 지시만으로는 끈 것을 못 기억한다. 끈 기록(`$AutoRunOffRecord`)이
#   있고 작업이 없으면 그대로 둠이다. 작업이 서 있으면 기록보다 작업이 이긴다. 지시가 없어도 그대로 둠이다.
function Get-AutoRunDefault([string]$Directive) {
  if ($Directive -eq 'yes') {
    if (-not (Test-Path -LiteralPath $AutoRunOffRecord) -or (Test-AutoRunTask $AutoRunTaskName) -or (Test-AutoRunTask $AutoRunNightTaskName)) { return $true }
    return $null
  }
  if ($Directive -eq 'no') { return $false }
  return $null
}

#endregion 프로세스
