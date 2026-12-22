# GitHub Copilot 데스크탑을 창 없이 트레이에 띄운다 — 작업 스케줄러의 로그온 작업(`@@TASK@@`)이 부르고, 설치기가 쓴다.
# 내는 것 — 곁의 `@@LAST@@` 한 줄(때 · 끝). 늘 0 으로 끝난다.
# 앱에는 숨긴 채 시작하는 인자가 없고 창 모양(`-WindowStyle`)도 안 따른다 — 띄운 뒤 창을 숨기고, 앱이 다 뜨면 닫기를 보낸다. 앱은
#   닫기를 받으면 트레이로 내려간다(앱 설정의 기본값). 사람이 그 설정을 꺼 두었으면 닫기로 꺼지므로 아예 안 띄운다.
# ⚠ **다 뜨기 전에 닫기를 보내면 앱이 꺼진다** — 트레이로 내려가는 설정을 아직 안 읽었다. 숨기기만 하고 닫기를 안 보내면 앱은 창이
#   보인다고 알아 트레이에서 다시 열 때 안 나타난다. 그래서 둘을 차례로 다 한다.
# 걷는 조건 — 앱이 숨긴 채 시작하는 길을 내면 이 몸통 대신 그 길을 쓴다.
$ErrorActionPreference = 'Stop'
$AppName     = '@@APP@@'          # 윈도우 설치 목록의 이름
$TaskName    = '@@TASK@@'
$WindowClass = 'Tauri Window'     # 앱의 본 창
$StartedMark = 'GitHub Copilot app started'   # 앱 기록 — 이 판의 첫 줄
$ReadyMark   = '[startup-timing]'             # 앱 기록 — 화면이 다 떴다
$WindowSec   = 120                # 본 창이 서기까지의 울타리
$ReadySec    = 120                # 다 떴다는 줄까지의 울타리 — 넘기면(앱이 그 줄을 안 쓰는 판) 다 뜬 것으로 보고 닫는다
$CloseSec    = 15                 # 닫기를 받은 앱이 꺼지나 보는 울타리
$InstallMin  = 110                # 도는 설치의 끝을 기다리는 울타리(분) — 작업의 시간 제한은 머리 없는 콘솔만 끝내고 이 몸통은 남긴다
$InstallPoll = 5                  # 설치가 끝났나 다시 보는 틈(초)
$WindowPoll  = 15                 # 창을 다시 보는 틈(밀리초) — 짧을수록 창이 덜 비친다

function Write-Last([string]$Said) {
  try { [IO.File]::WriteAllText((Join-Path $PSScriptRoot '@@LAST@@'), ((Get-Date -Format 'yyyy-MM-dd HH:mm') + " $Said"), [Text.Encoding]::UTF8) } catch { }
}

# 도는 설치가 끝나기를 기다린다 — 설치는 앱이 떠 있으면 저장소 목록 · 신뢰 심기를 다음 설치로 미루고, 앱을 올릴 때 떠 있는 앱을 끈다.
#   우리 설치인가는 설치기의 자(`Get-EngineKind` — 설치기가 아래 줄에 심는다)로 가르고, 로그온 회차의 문지기는 곁의 파일로 안다.
#   내는 것 — 다 끝났나. 울타리를 넘기면 거짓이다.
# @@ENGINE@@
function Wait-Install {
  $gate = Join-Path $PSScriptRoot '@@GATE@@'
  $until = (Get-Date).AddMinutes($InstallMin)
  while (@(Get-CimInstance Win32_Process -Filter "Name='powershell.exe'" -Property CommandLine -ErrorAction SilentlyContinue |
           Where-Object { "$($_.CommandLine)".IndexOf($gate, [StringComparison]::OrdinalIgnoreCase) -ge 0 -or (Get-EngineKind $_) }).Count) {
    if ((Get-Date) -ge $until) { return $false }
    Start-Sleep -Seconds $InstallPoll
  }
  return $true
}

# 다른 회차가 이미 이 일을 하고 있나를 가르는 잠금 — 쥐었으면 참이고, 이 프로세스가 끝나면 풀린다.
function Enter-Turn {
  $script:Turn = New-Object Threading.Mutex($false, "Local\$TaskName")
  try { return $script:Turn.WaitOne(0) } catch [Threading.AbandonedMutexException] { return $true }
}

# 앱의 실행 파일 — 설치 목록이 댄 자리에서 찾고, 없으면 빈 글자다.
function Find-App {
  foreach ($root in 'HKCU:\Software', 'HKLM:\Software', 'HKLM:\Software\WOW6432Node') {
    foreach ($e in @(Get-ItemProperty "$root\Microsoft\Windows\CurrentVersion\Uninstall\*" -ErrorAction SilentlyContinue | Where-Object { $_.DisplayName -ceq $AppName })) {
      $exe = "$($e.DisplayIcon)".Trim().Trim('"')
      if ($exe -like '*.exe' -and (Test-Path -LiteralPath $exe -PathType Leaf)) { return $exe }
    }
  }
  return ''
}

function Test-AppRunning([string]$Exe) {
  return [bool]@(Get-Process -Name ([IO.Path]::GetFileNameWithoutExtension($Exe)) -ErrorAction SilentlyContinue | Where-Object { $_.Path -ieq $Exe }).Count
}

# 앱 설정을 읽고 창을 찾고 숨기고 닫는 손 — 컴파일이 지면 아래 `try` 가 받아 까닭을 남긴다.
function Import-TrayTypes {
Add-Type @'
using System; using System.Text; using System.Runtime.InteropServices;
public static class AppSettings {
  const string Lib = "winsqlite3.dll";   // 윈도우에 든 SQLite
  [DllImport(Lib)] static extern int sqlite3_open_v2(byte[] file, out IntPtr db, int flags, IntPtr vfs);
  [DllImport(Lib)] static extern int sqlite3_busy_timeout(IntPtr db, int ms);
  [DllImport(Lib)] static extern int sqlite3_prepare_v2(IntPtr db, byte[] sql, int n, out IntPtr st, IntPtr tail);
  [DllImport(Lib)] static extern int sqlite3_step(IntPtr st);
  [DllImport(Lib)] static extern int sqlite3_column_int(IntPtr st, int i);
  [DllImport(Lib)] static extern int sqlite3_finalize(IntPtr st);
  [DllImport(Lib)] static extern int sqlite3_close(IntPtr db);
  // 첫 줄 첫 칸의 수 — 못 읽었으면 -1. 읽기 전용으로 연다.
  public static int Count(string file, string sql) {
    IntPtr db, st = IntPtr.Zero;
    try {
      if (sqlite3_open_v2(Encoding.UTF8.GetBytes(file + "\0"), out db, 1, IntPtr.Zero) != 0) { sqlite3_close(db); return -1; }
      try {
        sqlite3_busy_timeout(db, 3000);
        if (sqlite3_prepare_v2(db, Encoding.UTF8.GetBytes(sql + "\0"), -1, out st, IntPtr.Zero) != 0) return -1;
        return sqlite3_step(st) == 100 ? sqlite3_column_int(st, 0) : -1;
      } finally { sqlite3_finalize(st); sqlite3_close(db); }
    } catch (DllNotFoundException) { return -1; }
  }
}
public static class TrayWindow {
  delegate bool Each(IntPtr h, IntPtr l);
  [DllImport("user32.dll")] static extern bool EnumWindows(Each e, IntPtr l);
  [DllImport("user32.dll")] static extern uint GetWindowThreadProcessId(IntPtr h, out uint p);
  [DllImport("user32.dll", CharSet = CharSet.Unicode)] static extern int GetClassName(IntPtr h, StringBuilder s, int n);
  [DllImport("user32.dll")] static extern bool ShowWindowAsync(IntPtr h, int n);
  [DllImport("user32.dll")] static extern bool PostMessage(IntPtr h, uint m, IntPtr w, IntPtr l);
  [DllImport("user32.dll")] public static extern bool IsWindowVisible(IntPtr h);
  public static IntPtr Find(int pid, string cls) {
    IntPtr found = IntPtr.Zero;
    EnumWindows((h, l) => {
      uint p; GetWindowThreadProcessId(h, out p);
      if (p != (uint)pid) return true;
      var s = new StringBuilder(256); GetClassName(h, s, s.Capacity);
      if (s.ToString() != cls) return true;
      found = h; return false;
    }, IntPtr.Zero);
    return found;
  }
  public static void Hide(IntPtr h) { ShowWindowAsync(h, 0); }                            // SW_HIDE
  public static void Close(IntPtr h) { PostMessage(h, 0x0010, IntPtr.Zero, IntPtr.Zero); } // WM_CLOSE
}
'@
}

function Get-AppHome { if ($env:COPILOT_HOME) { $env:COPILOT_HOME } else { Join-Path $env:USERPROFILE '.copilot' } }

# 사람이 앱 설정에서 트레이를 꺼 두었나 — 둘 가운데 하나만 꺼도 닫기가 앱을 끈다. 설정이 없거나 못 읽으면 앱의 기본값(켜짐)으로 본다.
function Test-TrayOff {
  $db = Join-Path (Get-AppHome) 'data.db'
  if (-not (Test-Path -LiteralPath $db -PathType Leaf)) { return $false }
  return ([AppSettings]::Count($db, "select count(*) from user_settings where kind='settings' and deleted=0 and name in ('window.trayMenu','window.closeToTray') and lower(value)='false'") -gt 0)
}

# 본 창이 보이는 대로 숨기고 그 손잡이를 낸다 — 안 섰으면 0 이다. 앱이 창을 세운 뒤에 보이게 하므로 보인 것을 보고 숨긴다.
function Hide-MainWindow($App) {
  $until = (Get-Date).AddSeconds($WindowSec)
  while (-not $App.HasExited -and (Get-Date) -lt $until) {
    $h = [TrayWindow]::Find($App.Id, $WindowClass)
    if ($h -ne [IntPtr]::Zero -and [TrayWindow]::IsWindowVisible($h)) {
      while ([TrayWindow]::IsWindowVisible($h) -and -not $App.HasExited -and (Get-Date) -lt $until) { [TrayWindow]::Hide($h); Start-Sleep -Milliseconds $WindowPoll }
      return $h
    }
    Start-Sleep -Milliseconds $WindowPoll
  }
  return [IntPtr]::Zero
}

# 이 판의 앱 기록에 다 떴다는 줄이 섰나 — 기록 이름은 프로세스 번호로 서서 번호가 다시 쓰이면 앞 판의 줄이 남아 있을 수 있어, 마지막
#   시작 줄 뒤만 본다. 못 읽었으면 아직이다.
function Test-AppReady([string]$Log) {
  try {
    $fs = New-Object IO.FileStream($Log, [IO.FileMode]::Open, [IO.FileAccess]::Read, ([IO.FileShare]::ReadWrite -bor [IO.FileShare]::Delete))
    try { $text = (New-Object IO.StreamReader($fs, [Text.Encoding]::UTF8)).ReadToEnd() } finally { $fs.Dispose() }
  } catch { return $false }
  $from = $text.LastIndexOf($StartedMark, [StringComparison]::Ordinal)
  return ($from -ge 0 -and $text.IndexOf($ReadyMark, $from, [StringComparison]::Ordinal) -ge 0)
}

function Wait-AppReady($App) {
  $log = Join-Path (Get-AppHome) "logs\github-app.$($App.Id).log"
  $until = (Get-Date).AddSeconds($ReadySec)
  while (-not $App.HasExited -and (Get-Date) -lt $until) {
    if (Test-AppReady $log) { return $true }
    Start-Sleep -Milliseconds 250
  }
  return $false
}

try {
  if (-not (Enter-Turn)) { exit 0 }
  $installDone = Wait-Install
  # 기다린 설치가 사외로 보고 걷었거나 사람이 껐으면 안 띄운다. 걷힌 판은 기록도 안 남긴다 — 걷어낸 폴더에 파일이 되살아난다.
  # ⚠ 켜짐은 `Settings.Enabled` 로 본다 — `State` 는 꺼 두어도 이 회차가 도는 동안 Running 이다.
  $task = Get-ScheduledTask -TaskName $TaskName -ErrorAction SilentlyContinue
  if (-not $task) { exit 0 }
  if (-not $task.Settings.Enabled) { Write-Last '띄우지 않음 — 작업이 꺼져 있음'; exit 0 }
  if (-not $installDone) { Write-Last '띄우지 않음 — 도는 설치가 끝나지 않음'; exit 0 }
  $exe = Find-App
  if (-not $exe) { Write-Last '띄우지 않음 — 앱이 깔려 있지 않음'; exit 0 }
  if (Test-AppRunning $exe) { Write-Last '띄우지 않음 — 이미 실행 중'; exit 0 }
  Import-TrayTypes
  if (Test-TrayOff) { Write-Last '띄우지 않음 — 앱 설정에서 트레이를 꺼 둠'; exit 0 }
  $app = Start-Process -FilePath $exe -PassThru
  $window = Hide-MainWindow $app
  if ($window -eq [IntPtr]::Zero) { Write-Last '띄웠지만 창을 찾지 못해 그대로 둠'; exit 0 }
  $ready = Wait-AppReady $app
  if ($app.HasExited) { Write-Last '띄웠지만 앱이 스스로 끝남'; exit 0 }
  if ([TrayWindow]::IsWindowVisible($window)) { Write-Last '띄웠고 그 사이 창이 열려 그대로 둠'; exit 0 }
  [TrayWindow]::Close($window)
  $how = if ($ready) { '' } else { ' (다 떴다는 앱 기록을 못 봐 시한에 닫음)' }
  if ($app.WaitForExit($CloseSec * 1000)) { Write-Last "앱이 꺼짐 — 닫기를 받고 트레이로 내려가지 않음$how" }
  else { Write-Last "트레이에 띄움$how" }
} catch {
  Write-Last ('실패 — ' + ((($_.Exception.Message -split "`r?`n")[0]) -replace '\s+', ' '))
}
exit 0
