#region 환경 — 사용자 환경변수를 심고 걷고, 걷어도 되는 값인지 가리고(회사 키는 값으로), 회사 키를 이 사용자만 푸는 암호로 두고, PATH 를 태우고 사용자 PATH 에 덧대고(pip 사용자 자리를 묻는다), 워드의 PDF 변환 안내를 끈다

# ── 배선이 먼저다 ────────────────────────────────────────────────────────────────
# ⚠ **winget 이 심은 PATH 는 이 창에 안 걸린다** — 이 창이 winget 보다 먼저 떴다. 배선 없이 물으면 깔린 것도 「없음」이
#   나와 재설치로 새므로, 묻기 전에도 설치 직후에도 다시 태운다(`Update-RuntimePath`).
# 이 창의 PATH 앞에 그 자리를 끼운다(`-Back` 이면 끝에 붙인다) — 있는 폴더이고 아직 안 든 자리만. 여러 번 불려도 PATH 가 안 분다.
function Add-ToPath([string]$Dir, [switch]$Back) {
  if (-not $Dir) { return }
  # ⚠ **재기 전에 편다.** 레지스트리 읽기는 `REG_EXPAND_SZ` 만 펴 주므로 `REG_SZ` 로 앉은 PATH 는 `%USERPROFILE%\…` 를 원문
  #   그대로 넘기고, `Test-Path -LiteralPath` 는 그 글자를 그대로 찾아 멀쩡한 폴더를 조용히 버린다 — 「깔았는데 안 잡힌다」로만
  #   보인다.
  $Dir = [Environment]::ExpandEnvironmentVariables($Dir)
  # ⚠ **묻는 것부터 거절당하는 자리가 기계 PATH 에 섞여 있다** — SYSTEM 프로필 아래의 `…\WindowsApps` 는 일반 사용자의
  #   `Test-Path` 에 UnauthorizedAccessException 을 던지고, `Stop` 아래서 그것은 아무것도 묻기 전에 설치 전체를 죽인다. 못
  #   읽는 것과 없는 것은 답이 같다 — PATH 에 안 더한다.
  try { if (-not (Test-Path -LiteralPath $Dir -ErrorAction Stop)) { return } } catch { return }
  # 여러 번 불려도 PATH 가 안 분다. 끝의 `\` 는 안 가린다 — 레지스트리 줄(`…\Python314\`)과 이 창이 물려받은 줄(Git Bash 가 띄운 창은
  #   `…\Python314`)이 같은 자리인데 다르게 보면 그 자리를 앞에 또 끼워 차례가 바뀐다.
  $key = $Dir.TrimEnd('\')
  if (@($env:PATH -split ';' | Where-Object { $_.TrimEnd('\') -eq $key }).Count) { return }
  if ($Back) { $env:PATH = "$($env:PATH.TrimEnd(';'));$Dir" } else { $env:PATH = "$Dir;$env:PATH" }
}

# 여러 자리를 이 창의 PATH 앞에 그 차례 그대로 끼운다 — 뒤에서부터 끼워야 앞 자리가 앞에 선다. 하나씩 앞에 끼우면 차례가 거꾸로
#   되어, 사용자 PATH 에 `Python314` 다음 `Python312` 가 선 PC 에서 이 창의 `python` 이 옛 판이 된다.
function Add-ToPathFront([string[]]$Dirs) {
  $ds = @($Dirs)
  for ($i = $ds.Count - 1; $i -ge 0; $i--) { Add-ToPath $ds[$i] }
}

# npm 전역 자리(`$NpmGlobalDir`)를 npm 에 한 번 묻는다 — 답을 얻으면 그 값으로 바꾸고(`State = 'asked'`) 다시 안 묻는다. npm 이 이 창에
#   아직 없으면(맨바닥 PC 의 Node 앞) 안 묻고 다음 부름에 맡긴다. 진 물음은 `unmeasured` 와 까닭을 남기고 다시 안 묻는다 — 배선은 한
#   회차에 열 번 남짓 불려, 멎는 npm 을 부름마다 다시 띄우면 울타리(`$ProbeCap`)가 그만큼 쌓인다. 윈도에서는 `prefix` 가 곧 명령
#   껍데기(`.cmd` · `.ps1`)가 서는 폴더다(전역 패키지는 그 아래 `node_modules`).
function Update-NpmGlobalDir {
  if ($script:NpmGlobalAsk.State -ne 'unasked') { return }
  if (-not (Get-Command npm -ErrorAction SilentlyContinue)) { return }
  $log = [IO.Path]::GetTempFileName()
  try {
    $rc = Invoke-LoggedCapped 'npm' @('prefix', '-g') $log $ProbeCap -Quiet
    if ($rc -eq -2) { Add-ProbeOverflow 'npm prefix -g' $ProbeCap }
    $dir = ("$(@(Get-Content -LiteralPath $log -Encoding UTF8 -ErrorAction SilentlyContinue | Where-Object { "$_".Trim() })[0])").Trim()
    if ($rc -ne 0) {
      $script:NpmGlobalAsk = @{ State = 'unmeasured'; Probe = 'npm prefix -g'; Why = $(if ($rc -eq -2) { '' } else { Format-ProbeWhy $rc $ProbeCap }) }
    } elseif (-not $dir) {
      $script:NpmGlobalAsk = @{ State = 'unmeasured'; Probe = 'npm prefix -g'; Why = '글자를 안 내' }
    } else {
      $script:NpmGlobalDir = $dir
      $script:NpmGlobalAsk = @{ State = 'asked'; Probe = ''; Why = '' }
    }
  } finally { Remove-Item -LiteralPath $log, "$log.err" -ErrorAction SilentlyContinue }
}

# 이 창의 PATH 를 다시 태운다 — 기계 · 사용자 PATH(레지스트리)를 덧대고, 아는 설치 자리를 이름으로 덧댄다. 레지스트리가
#   본이고 이름 박은 목록은 보험이다 — 이 창이 뜬 뒤 깔린 것의 PATH 는 레지스트리에만 있다. 덧대기라 이 창이 들고 있던 자리는 안
#   잃는다.
function Update-RuntimePath {
  # ⚠ **순서가 뜻이다 — 레지스트리가 먼저, 이름이 나중.** `Add-ToPath` 는 앞에 끼우므로 나중에 부른 쪽이 앞에 선다 — 사용자
  #   PATH 의 `WindowsApps` 에 스토어행 파이썬 껍데기가 있어도 진짜 파이썬이 그 앞에 서야 한다.
  # winget 이 PATH 에 안 심는 CLI 자리(`$Clis` 의 `PathDir`)는 그보다 먼저 이 창 **끝**에 붙인다 — 그 폴더에 남의 `python.exe` 가 같이
  #   서서(LibreOffice) 앞에 끼우면 진짜 파이썬을 가린다. 먼저 붙여야 그 자리가 사용자 PATH 에 이미 심긴 판에도 아래 레지스트리
  #   읽기가 「이미 있다」로 지나가 앞으로 못 당긴다.
  foreach ($pd in @($Clis | Where-Object { $_.PathDir })) { Add-ToPath $pd.PathDir -Back }
  foreach ($sc in @('Machine','User')) {
    $v = [Environment]::GetEnvironmentVariable('Path', $sc)
    if ($v) { Add-ToPathFront ($v -split ';') }
  }
  # 이름의 보험은 공용 프로그램 표의 `Dirs` 가 든다 — 판 줄이 든 자리(파이썬 폴더)는 「준비」의 「판 줄」 칸이 채운 뒤의 글자다. 채우기
  #   전에 불리면 그 자리는 없는 폴더라 안 더해진다.
  foreach ($runApp in @($Apps)) { foreach ($runDir in @($runApp.Dirs)) { Add-ToPath $runDir } }
  # npm 전역 자리 — 여기서는 이 창만 태운다. 새 터미널이 보게 사용자 PATH 에 심는 것은 마무리의 「사용자 범위 명령 자리」다.
  #   위에서 Node 자리를 태운 뒤라야 맨바닥 PC 의 Node 를 깐 다음 부름에서 npm 이 잡혀 물을 수 있다.
  Update-NpmGlobalDir
  Add-ToPath $NpmGlobalDir
  # ⚠ **`agy` 의 winget 사본 자리는 여기 안 적는다** — winget 이 portable 을 깔며 제 자리를 사용자 PATH 에 넣고 위 레지스트리 읽기가
  #   태운다. 이름으로 박으면 저쪽이 자리를 옮길 때(폴더 이름에 소스 해시가 든다) 조용히 어긋난다. 공식 판 목록으로 깐 자리는 행의
  #   `PathDir` 라 위 `PathDir` 줄이 붙인다. 확장이 따로 둔 사본(`~/.gemini/bin`)은 박지 않는다 — 그쪽이 앞에 서서 진짜 CLI 를 가린다.
}

# ── 영구 사용자 PATH — **새 터미널이 볼 자리에 한 자리를 덧댄다** ─────────────────
# 위 배선은 이 창의 `$env:PATH` 만 고친다 — 설치가 끝나면 그 자리는 사라진다. 이 설치가 깐 것을 새 터미널이 이름만으로
#   부르려면 그 자리가 사용자 PATH(`HKCU\Environment` 의 `Path`)에 서 있어야 한다. 아래 넷이 그 값을 읽고 · 재고 · 알리고 ·
#   덧댄다. 기계 PATH 는 안 쓴다 — 관리자 권한이 들고 그 PC 의 다른 사용자에게 번진다.

# 사용자 PATH 의 원문과 값의 꼴 — `@{ Raw; Kind }`, 값이 없으면 둘 다 `$null` 이다. 덧대는 손과 끝 검증이 같이 읽는다.
# ⚠ **글자 그대로 읽는다**(`DoNotExpandEnvironmentNames`). 펴서 읽은 것을 되쓰면 남의 `%USERPROFILE%\…` 가 지금 이 PC 의
#   경로로 굳는다.
function Get-UserPath([string]$SubKey = 'Environment') {
  $k = [Microsoft.Win32.Registry]::CurrentUser.OpenSubKey($SubKey, $false)
  if (-not $k) { return @{ Raw = $null; Kind = $null } }
  try {
    if (@($k.GetValueNames()) -notcontains 'Path') { return @{ Raw = $null; Kind = $null } }
    return @{ Raw  = $k.GetValue('Path', $null, [Microsoft.Win32.RegistryValueOptions]::DoNotExpandEnvironmentNames)
              Kind = $k.GetValueKind('Path') }
  } finally { $k.Close() }
}

# 목록(`;` 로 이은 PATH 글자)에 그 자리가 서 있나 — 자리마다 **펴서** 견준다. 대소문자를 안 가리고 앞뒤 빈칸과 끝의
#   `\` · `/` 를 뗀다 — `%APPDATA%\npm` 과 `C:\Users\…\AppData\Roaming\npm\` 은 같은 자리다.
function Test-PathListHas([string]$List, [string]$Dir) {
  $norm = { param([string]$p) [Environment]::ExpandEnvironmentVariables($p).Trim().TrimEnd('\', '/') }
  $want = & $norm $Dir
  if (-not $want) { return $false }
  foreach ($e in ($List -split ';')) {
    if ($e.Trim() -and ((& $norm $e) -ieq $want)) { return $true }
  }
  return $false
}

# 열린 프로그램에 「환경이 바뀌었다」를 알린다 — 탐색기가 이 알림을 받아 제 환경을 레지스트리에서 다시 짓고, 그 뒤 시작
#   메뉴 · 작업 표시줄에서 여는 터미널이 새 PATH 를 받는다. 레지스트리에 쓰기만 하면 다음 로그온까지 아무도 모른다.
# ⚠ **`[Environment]::SetEnvironmentVariable` 로 알리지 않는다** — 그 손은 알리기 앞에 값을 `REG_SZ` 로 되써서
#   `REG_EXPAND_SZ` 의 `%…%` 자리를 깬다. 알림만 따로 보내고, 멎은 창은 건너뛴다.
# 알렸으면 참이다. 못 알렸어도(정책이 `Add-Type` 을 막는 PC 등) 쓴 값은 다음 로그온부터 선다.
function Send-EnvChanged {
  $broadcast     = [IntPtr]0xffff   # HWND_BROADCAST — 모든 최상위 창
  $settingChange = 0x1a             # WM_SETTINGCHANGE
  $skipHung      = 0x2              # SMTO_ABORTIFHUNG — 멎은 창은 안 기다린다
  $waitMs        = 1000             # 창 하나를 기다리는 한도
  try {
    if (-not ('PAISetup.EnvNotice' -as [type])) {
      Add-Type -Namespace PAISetup -Name EnvNotice -MemberDefinition @'
[DllImport("user32.dll", CharSet = CharSet.Unicode, SetLastError = true)]
public static extern IntPtr SendMessageTimeout(IntPtr hWnd, uint msg, UIntPtr wParam, string lParam, uint flags, uint timeout, out UIntPtr result);
'@
    }
    $res = [UIntPtr]::Zero
    return ([PAISetup.EnvNotice]::SendMessageTimeout($broadcast, $settingChange, [UIntPtr]::Zero, 'Environment', $skipHung, $waitMs, [ref]$res) -ne [IntPtr]::Zero)
  } catch { return $false }
}

# 환경변수 하나의 한도 — 윈도우 API 가 받는 끝 널까지의 글자 수다. 사용자 PATH 에 덧댈 때 새 프로세스의 PATH 가 이것을 못 넘는다.
$EnvVarMax = 32767

# 사용자 PATH 끝에 그 자리를 **없을 때만** 덧댄다 — `@{ Did = 'kept' | 'added' | 'toolong' | 'failed'; Notified; Len; Err }`.
#   · 남의 자리는 한 글자도 안 바꾼다 — 원문 끝에 `;<자리>` 를 붙여 되쓸 뿐이라 빈 자리 · 겹친 자리 · 차례가 그대로다. 값이
#     없으면 지어 쓴다
#   · 편 경로로 심는다(`C:\Users\…\npm` — `%APPDATA%\npm` 이 아니다). 값이 `REG_SZ` 인 PC 에서도 서고, 로그온 때 `APPDATA` 가
#     서 있나에 기대지 않는다
#   · 길이 — 새 프로세스가 받는 PATH 는 기계 PATH 와 사용자 PATH 를 이어 편 것이고 `$EnvVarMax` 를 못 넘는다. 덧대면 넘는 PC
#     에서는 안 쓰고 `toolong` 을 낸다
# ⚠ **값의 꼴을 지킨다** — `REG_EXPAND_SZ` 는 `REG_EXPAND_SZ` 로, `REG_SZ` 는 `REG_SZ` 로 되쓴다(바꾸면 남의 `%…%` 자리가
#   깨지거나 굳는다). 지을 때는 윈도우가 사용자 PATH 에 쓰는 꼴인 `REG_EXPAND_SZ` 로 짓는다.
# 쓰고 나면 알린다(`$Notify` — 기본은 `Send-EnvChanged`). `$SubKey` · `$MachinePath` · `$Notify` 는 검사가 버릴 자리와 대역을
#   넣는 손잡이다 — 설치는 기본값으로 부른다.
function Add-ToUserPath([string]$Dir,
                        [string]$SubKey = 'Environment',
                        [string]$MachinePath = [Environment]::GetEnvironmentVariable('Path', 'Machine'),
                        [scriptblock]$Notify = { Send-EnvChanged }) {
  try {
    $entry = [Environment]::ExpandEnvironmentVariables($Dir).Trim().TrimEnd('\', '/')
    if (-not $entry) { throw '추가할 경로가 비어 있음' }
    $now = Get-UserPath $SubKey
    $raw = [string]$now.Raw
    if (Test-PathListHas $raw $entry) { return @{ Did = 'kept' } }
    $new = if (-not $raw) { $entry } elseif ($raw.EndsWith(';')) { $raw + $entry } else { "$raw;$entry" }
    $len = [Environment]::ExpandEnvironmentVariables("$MachinePath;$new").Length
    if ($len -ge $EnvVarMax) { return @{ Did = 'toolong'; Len = $len } }
    $kind = if ($now.Kind) { $now.Kind } else { [Microsoft.Win32.RegistryValueKind]::ExpandString }
    $k = [Microsoft.Win32.Registry]::CurrentUser.CreateSubKey($SubKey)
    try { $k.SetValue('Path', $new, $kind) } finally { $k.Close() }
    return @{ Did = 'added'; Notified = [bool](& $Notify) }
  } catch {
    return @{ Did = 'failed'; Err = $_ }
  }
}

# ── 새 터미널 — **다시 로그인한 뒤 새로 연 창이 보는 것** ─────────────────
# 이 창에서 잰 「돈다」는 새 터미널의 답이 아니다 — 이 창의 PATH 는 레지스트리 위에 이름 박은 보험(`Update-RuntimePath`)을 얹었고, 이 창은
#   Bypass 로 떠 그 값이 `PSExecutionPolicyPreference` 로 자식에게까지 물린다(끝의 「연다」가 띄운 VS Code 의 터미널도 그렇다). 아래 손은
#   새 창이 읽는 자리(레지스트리)만 읽는다. 「사용자 범위 명령 자리」와 끝 검증이 부른다.

# 새 터미널의 PATH 에 그 자리가 섰나 — 새 프로세스는 기계 PATH 와 사용자 PATH 를 이어 받으므로 둘 다 펴서 견준다(`Test-PathListHas`).
function Test-NewShellPathHas([string]$Dir) {
  return ((Test-PathListHas ([string][Environment]::GetEnvironmentVariable('Path', 'Machine')) $Dir) -or
          (Test-PathListHas ([string](Get-UserPath).Raw) $Dir))
}

# 실행 정책 범위의 차례 — 그룹 정책 둘이 먼저, 그다음 현재 사용자 · 기계. `Process` 는 이 창의 것이라 안 든다.
$ShellPolicyScopes = 'MachinePolicy', 'UserPolicy', 'CurrentUser', 'LocalMachine'

# 새로 연 PowerShell 의 실행 정책 — `@{ State = yes · unmeasured; Value; Scope; Blocks; Probe; Why }`.
# ⚠ **범위 없이 묻는 `Get-ExecutionPolicy` 는 이 창의 `Process`(Bypass)를 답해 늘 열려 보인다** — 범위마다 묻고 처음 정해진 값을 쓴다.
#   다 비었으면(또는 `Default`) 윈도의 기본값이다 — 클라이언트 Restricted · 서버 RemoteSigned. `Blocks` 는 npm 이 까는 서명 없는 로컬
#   `.ps1` 을 막나다(Restricted · AllSigned).
function Get-ShellScriptPolicy {
  try {
    $value = if ((Get-ItemProperty -LiteralPath 'HKLM:\SYSTEM\CurrentControlSet\Control\ProductOptions' -ErrorAction Stop).ProductType -eq 'WinNT') { 'Restricted' } else { 'RemoteSigned' }
    $scope = '윈도 기본값'
    foreach ($s in $ShellPolicyScopes) {
      $v = "$(Get-ExecutionPolicy -Scope $s -ErrorAction Stop)"
      if ($v -ne 'Undefined') { $scope = $s; if ($v -ne 'Default') { $value = $v }; break }
    }
    return @{ State = 'yes'; Value = $value; Scope = $scope; Blocks = ($value -eq 'Restricted' -or $value -eq 'AllSigned') }
  } catch {
    return @{ State = 'unmeasured'; Probe = 'Get-ExecutionPolicy -List'; Why = '오류를 던져' }
  }
}

# 새 터미널이 그 이름을 어디서 집나 — `@{ Path; Ps1 }`, 못 집으면 `$null`. 새 터미널의 PATH(기계 다음 사용자)를 차례대로 펴서 폴더마다
#   PATHEXT 의 꼴과 `.ps1` 을 보고, 처음 걸린 폴더에서 멈춘다. `Ps1` 은 그 폴더에 `<이름>.ps1` 이 섰나다 — PowerShell 은 PATH 차례가
#   먼저이고 한 폴더 안에서는 `.ps1` 을 집는다(cmd · Git Bash 는 안 집는다). 이름이 꼴을 들었으면(`soffice.com`) 그 이름 그대로만 본다.
# ⚠ **묻기부터 거절당하는 자리가 있다** — SYSTEM 프로필의 `…\WindowsApps` 는 `Test-Path` 에 예외를 던진다. 못 읽는 것은 없는 것과 답이 같다.
# `$List` 는 검사가 버릴 PATH 를 넣는 손잡이다 — 설치는 기본값(새 터미널의 PATH)으로 부른다.
function Find-NewShellCommand([string]$Name,
                              [string]$List = "$([Environment]::GetEnvironmentVariable('Path', 'Machine'));$([string](Get-UserPath).Raw)") {
  $bare  = -not [IO.Path]::GetExtension($Name)
  $tails = if ($bare) { @("$env:PATHEXT".ToLowerInvariant() -split ';' | Where-Object { $_ }) } else { @('') }
  foreach ($e in ($List -split ';')) {
    $dir = [Environment]::ExpandEnvironmentVariables($e).Trim().TrimEnd('\', '/')
    if (-not $dir) { continue }
    try {
      $ps1 = $bare -and (Test-Path -LiteralPath "$dir\$Name.ps1" -PathType Leaf -ErrorAction Stop)
      foreach ($t in $tails) {
        if (Test-Path -LiteralPath "$dir\$Name$t" -PathType Leaf -ErrorAction Stop) { return @{ Path = "$dir\$Name$t"; Ps1 = $ps1 } }
      }
      if ($ps1) { return @{ Path = "$dir\$Name.ps1"; Ps1 = $true } }
    } catch { continue }
  }
  return $null
}

# 새 터미널에서 그 이름이 풀려 도나 — `@{ State = yes · no · unmeasured; Say; Probe; Why }`. `Say` 는 진 까닭이고 칸 이름 곁에 붙는다.
#   띄우지 않는다 — 일부 CLI 는 첫 실행에 초기화 작업을 한다. 예외 하나 — 집은 것이 앱 실행 별칭 자리(`…\Microsoft\WindowsApps\`)
#   면 그 경로로 `$Arg` 를 띄워 0 으로 끝나야 선다. 스토어행 `python` 껍데기는 진짜가 없을 때 0 아닌 값을 낸다(`Measure-Runs` 의 예외와
#   같은 자). 그 폴더에 `.ps1` 이 섰고 실행 정책(`$Policy` — `Get-ShellScriptPolicy` 의 답)이 막으면 PowerShell 에서 진다.
function Measure-NewShellCommand([string]$Name, [string]$Arg, $Policy) {
  $hit = Find-NewShellCommand $Name
  if (-not $hit) {
    $here = Get-Command $Name -ErrorAction SilentlyContinue | Select-Object -First 1
    $tail = if ($here -and $here.Source) { " · 이 창에서는 $(Split-Path -Parent $here.Source) 에서 찾음 — 설치 창에서만 보이는 위치" } else { '' }
    return @{ State = 'no'; Say = "새 터미널의 PATH 에 ``$Name`` 이 없음$tail" }
  }
  if ($hit.Path -like '*\Microsoft\WindowsApps\*') {
    $probe = "$($hit.Path) $Arg"
    $rc = Invoke-ProbeCapped $hit.Path $Arg $ProbeCap
    if ($rc -eq -2) { Add-ProbeOverflow $probe $ProbeCap; return @{ State = 'unmeasured'; Probe = $probe; Why = '' } }
    if ($rc -ne 0)  { return @{ State = 'no'; Say = "새 터미널은 앱 실행 별칭($($hit.Path))을 찾는데 실행되지 않음 — 스토어 바로 가기임" } }
  }
  if ($hit.Ps1) {
    if ($Policy.State -ne 'yes') { return @{ State = 'unmeasured'; Probe = $Policy.Probe; Why = $Policy.Why } }
    if ($Policy.Blocks) { return @{ State = 'no'; Say = "PowerShell 은 $Name.ps1 을 찾는데 실행 정책($($Policy.Value) · $($Policy.Scope))이 막음 — cmd · Git Bash 에서는 실행됨" } }
  }
  return @{ State = 'yes'; Say = '' }
}

# 새 터미널 판정(`Measure-NewShellCommand`)을 끝 검증의 칸으로 — 못 쟀으면 「못 쟀다」 칸, 아니면 진 까닭을 이름 곁에 붙인다.
#   진 칸은 알림(`Advice` — `[!]`)이다. 새 터미널에서 안 서는 까닭(사람의 PATH · 회사 정책 · AllSigned)은 이 설치가 일부러 안 바꾸는
#   자리라 실패로 안 센다 — 세면 종료코드가 1 이라 자동 실행이 도장을 못 찍고 로그온과 밤마다 설치를 통째로 되풀이한다. 이 설치가
#   고칠 자리(사용자 PATH 심기 · 실행 정책 올리기)가 진 것은 `$Fails` 와 PATH 칸이 빨강으로 든다.
function New-NewShellRow([string]$Label, $M) {
  if ($M.State -eq 'unmeasured') { return @{ Name = $Label; State = 'unmeasured'; Probe = $M.Probe; Why = $M.Why } }
  return @{ Name = $(if ($M.Say) { "$Label — $($M.Say)" } else { $Label }); Ok = ($M.State -eq 'yes'); Advice = ($M.State -ne 'yes') }
}

# pip 가 사용자 자리에 까는 명령의 폴더 — 이 설치와 넘긴 훅이 쓰는 그 `python`(PATH 의 것)에 `sysconfig` 의 사용자 꼴(`nt_user`)로 묻는다.
#   `@{ State = yes · no · unmeasured; Dir; Probe; Why }`(`Add-UnmeasuredStep` 의 꼴) — python 이 이 창에 없으면 `no` 다. 띄우는 것은 python
#   하나이고 울타리를 두른다. 폴더가 아직 없어도 그 자리를 낸다 — 있나는 부르는 쪽이 본다.
#   글자는 인터프리터가 선 뒤의 출력이라 DRM 이 끼는 PC 에서도 안 잃는다( — `Get-Ver` 곁말).
# ⚠ **작업 폴더의 같은 이름 모듈을 안 집는다** — `-c` 는 작업 폴더(`''`)를 `sys.path` 맨 앞에 둬, 그 폴더의 `sysconfig.py` 가 돈다.
#   `-I` 는 `PYTHONUSERBASE` 까지 버려 다른 답을 내고 `-P` 는 3.11 앞 판이 못 받으므로, 빈 자리를 지운 뒤 가져온다(`sys` 는 내장이라 안 집힌다).
$PipUserScriptsCode = "import sys;sys.path[:]=[p for p in sys.path if p];import sysconfig;print(sysconfig.get_path('scripts','nt_user'))"
function Measure-PipUserScripts {
  $runs = Measure-Runs 'python' '--version'
  if ($runs -eq 'no') { return @{ State = 'no'; Dir = ''; Probe = ''; Why = '' } }
  if ($runs -ne 'yes') { return @{ State = 'unmeasured'; Dir = ''; Probe = 'python --version'; Why = '' } }
  $probe = "python -c `"$PipUserScriptsCode`""
  $log = [IO.Path]::GetTempFileName()
  try {
    $rc = Invoke-LoggedCapped 'python' @('-c', $PipUserScriptsCode) $log $ProbeCap -Quiet
    if ($rc -eq -2) { Add-ProbeOverflow $probe $ProbeCap; return @{ State = 'unmeasured'; Dir = ''; Probe = $probe; Why = '' } }
    if ($rc -ne 0)  { return @{ State = 'unmeasured'; Dir = ''; Probe = $probe; Why = (Format-ProbeWhy $rc $ProbeCap) } }
    $dir = ("$(@(Get-Content -LiteralPath $log -Encoding UTF8 -ErrorAction SilentlyContinue | Where-Object { "$_".Trim() })[0])").Trim()
    if (-not $dir)  { return @{ State = 'unmeasured'; Dir = ''; Probe = $probe; Why = '글자를 안 내' } }
    return @{ State = 'yes'; Dir = $dir; Probe = ''; Why = '' }
  } finally { Remove-Item -LiteralPath $log, "$log.err" -ErrorAction SilentlyContinue }
}

# 이 값이 로컬 프록시를 가리키나 — 이름이 아니라 값에서 판다: 절대 주소이고 갈래가 http(s) 이고 호스트가 루프백이면 참이다.
#   「무엇을 걷나」만 답한다 — 「누구 것인가」까지 합쳐 「걷어도 되나」를 내는 것은 `Test-OurProxyEntry` 이고, 걷는 자리는 그것만
#   부른다. 이름 표(`$Vars`)로는 안 가른다 — 그 표는 물을 것의 표라 값 파일이 더 실어 보낸 이름을 못 덮는다.
#   루프백이 근거인 까닭 — 이 설치기는 루프백이 아닌 주소에 프록시를 안 세우고, 루프백 게이트웨이 갈래는 사내에서만 선다
#   (「키와 값」의 「사외로 간 자리의 사내 잔재」 칸과 같은 근거).
#   못 읽는 글자를 예외에 맡기지 않는다 — `[Uri]'아무 글자'` 는 상대 주소로 서고 그 위의 `.IsLoopback` 은 5.1 에서 오류 없이
#   `$null` 을 준다. 절대 주소일 때만 묻는다.
# ⚠ **갈래(scheme)를 반드시 묻는다** — `[Uri]` 는 `C:\Users\…\node-ca.pem` 을 호스트가 빈 `file:///C:/…` 로 세워 `IsLoopback` 이
#   참이다. 안 물으면 `NODE_EXTRA_CA_CERTS` 같은 경로 값까지 프록시 주소로 읽어 CA 배선을 걷는다.
function Test-ProxyValue([string]$Value) {
  if (-not $Value) { return $false }
  $u = $null
  try { $u = [Uri]$Value } catch { return $false }
  if (-not ($u -and $u.IsAbsoluteUri)) { return $false }
  if ($u.Scheme -ne 'http' -and $u.Scheme -ne 'https') { return $false }
  return [bool]$u.IsLoopback
}

# 이 이름 · 값 쌍을 우리가 걷어도 되나 — 프록시 걷기가 묻는 것 전부가 여기 산다. 걷는 자리(사용자 환경 · `settings.json` 의
#   `env`)는 다 이 함수를 부른다 — 판정이 한 자리에 살아야 새 걷는 자리가 생겨도 울타리를 빠뜨리지 않는다.
# ⚠ **묻는 것이 둘이고 둘 다 서야 한다 — 값 하나로는 못 걷는다.**
#     · 무엇을 걷나 → 값이 루프백 http 인가 (`Test-ProxyValue`)
#     · 누구 것인가 → 값 파일이 그 이름을 드는가 (`$FromFile`)
#   값만 물으면 사람이 넣어 둔 `HTTP_PROXY = http://127.0.0.1:3128` 이나 제 로컬 개발 서버 주소가 사외 판정 한 번에 되돌릴
#   자리 없이 사라진다.
# 값 파일이 비면 아무것도 안 걷는다 — 우리가 실은 이름을 모르면 누구 것인지를 못 판다(`install.env` 없이 이 파일만 떼어 돌리는
#   갈래). 재는 자리(끝 검증)는 이 문을 안 부른다 — 그쪽은 틀려도 판정이 틀릴 뿐이고, 여기는 틀리면 값이 죽는다.
function Test-OurProxyEntry([string]$Name, [string]$Value, [hashtable]$FromFile) {
  if (-not $FromFile) { return $false }
  if (-not $FromFile.ContainsKey($Name)) { return $false }
  return (Test-ProxyValue $Value)
}

# 사내 전용 이름을 우리가 걷어도 되나 — 이름이 `$InsideOnly`(「준비」)에 들고 값 파일이 그 이름을 들면 참이다. 값 파일이 비면
#   거짓이다(`Test-OurProxyEntry` 와 같은 까닭).
function Test-OurInsideOnlyEntry([string]$Name, [hashtable]$FromFile) {
  if (-not $FromFile) { return $false }
  if ($InsideOnly -notcontains $Name) { return $false }
  return $FromFile.ContainsKey($Name)
}

# 이 게이트웨이 주소가 우리 것인가 — 받는 것: 주소 · 우리 주소들(`$OurGatewayUrls` · 「키와 값」의 「회사 키」 칸이 모은다). 그 가운데
#   하나와 글자까지 같을 때만 참이다. ⚠ 루프백이라는 것은 근거가 아니다 — 사람이 제 로컬 프록시(LiteLLM 따위)와 그 키를 같은 이름에
#   두므로, 루프백을 우리 것으로 보면 사외에서 그 짝을 걷고 그 키를 회사 키로 세워 사내 판이 회사 키 이름 셋에 심는다.
#   사용자 환경(「사외로 간 자리의 사내 잔재」)과 홈 `settings.json` 의 `env`(「회사 키」 칸 · 「Claude 홈 설정」)가 이 함수 하나로 묻는다 —
#   판정이 두 자리에 살면 한쪽만 낡는다.
function Test-OurGatewayUrl([string]$Value, [string[]]$OurUrls) {
  if (-not $Value) { return $false }
  return [bool](@($OurUrls | Where-Object { $_ -and $_ -ceq $Value }).Count)
}

# 회사 키 — 이 판이 회사 키로 아는 값(`$script:CompanyKeys`)을 모으고, 어떤 값이 그 가운데 하나인가를 묻는다. 회사 키는 남이 같은 값을
#   가질 수 없어, 값이 같다는 것이 곧 우리 것이라는 근거다 — 걷는 자리(사용자 환경 · 홈 `settings.json` 의 `env`)는 다 이 물음
#   하나로 가른다. 무엇을 아는 값으로 세우나는 「키와 값」의 「회사 키」 칸이 든다. 빈 값은 안 세운다 · 글자까지 같아야 같다.
function Add-CompanyKey([string]$Key) {
  if (-not $Key) { return }
  if ($null -eq $script:CompanyKeys) { $script:CompanyKeys = New-Object System.Collections.Generic.List[string] }
  if (-not $script:CompanyKeys.Contains($Key)) { $script:CompanyKeys.Add($Key) }
}
function Test-CompanyKey([string]$Value) {
  return [bool]($Value -and $null -ne $script:CompanyKeys -and $script:CompanyKeys.Contains($Value))
}

# 안티그래비티 설정의 인증 방식 줄이 우리가 심은 회사 연결인가 — 받는 것: 그 설정을 읽은 것(`ConvertFrom-Json` 의 결과 · 빈 파일이면
#   $null). 내는 것: 회사 연결이면 $true. 값이 회사 값(`$AgyProvider`)이라는 것만으로는 안 선다 — 그 값은 agy 의 API 키 갈래라 제 Gemini
#   키를 둔 사람도 같은 줄을 쓴다. 그래서 키가 가른다: 남은 `GEMINI_API_KEY`(사용자 환경 · 없으면 머신 환경)가
#   회사 키이거나(`Test-CompanyKey`) 아예 없으면 회사 연결이고, 다른 키면 사람의 갈래다. 「사내 연결」의 「안 세우는 도구」 칸이 걷기
#   앞에서, 끝 검증이 같은 자로 묻는다 — 「키와 값」이 회사 키 사본을 걷은 뒤라야(사외는 「사외로 간 자리의 사내 잔재」 · 사내는 「안 세우는
#   회사 키 이름」) 「남은」 키다.
function Test-AgyCompanyLink($Settings) {
  if (-not $Settings) { return $false }
  $mp = $Settings.PSObject.Properties['modelProvider']
  if (-not ($mp -and $mp.Value -is [string] -and $mp.Value -ceq $AgyProvider)) { return $false }
  $k = [Environment]::GetEnvironmentVariable('GEMINI_API_KEY', 'User')
  if (-not $k) { $k = [Environment]::GetEnvironmentVariable('GEMINI_API_KEY', 'Machine') }
  return [bool]((-not $k) -or (Test-CompanyKey $k))
}

# 회사 키 덩이의 꼴 — 이 사용자만 푸는 Windows DPAPI(`ProtectedData` · CurrentUser)로 싸거나(`-Protect`) 푼다. 쓰는 손과 읽는 손이 이
#   함수 하나로 같은 꼴을 쓴다 — 목적 글(entropy)이 두 자리에 살면 한쪽만 바뀐 날 덩이가 안 풀린다. 못 풀면 던진다.
function Convert-CompanyKeyBlob([byte[]]$Bytes, [switch]$Protect) {
  Add-Type -AssemblyName System.Security
  $purpose = [Text.Encoding]::UTF8.GetBytes('PAISetup company key')
  $scope = [Security.Cryptography.DataProtectionScope]::CurrentUser
  if ($Protect) { return , [Security.Cryptography.ProtectedData]::Protect($Bytes, $purpose, $scope) }
  return , [Security.Cryptography.ProtectedData]::Unprotect($Bytes, $purpose, $scope)
}

# 회사 키 덩이를 읽는다 — 받는 것: 덩이 자리. 내는 것: @{ Key = <푼 키 · 없으면 ''>; Why = <못 푼 까닭 · 풀었거나 없으면 ''> }.
#   다른 사용자 · 다른 PC 의 덩이나 깨진 덩이처럼 **못 푸는 덩이와 풀어도 키가 아닌 덩이는 지운다** — 남기면 판마다 같은 줄이 서고
#   다시 쓸 자리도 막힌다. 파일을 못 읽은 것(잠김)은 안 지우고 까닭만 낸다. 지우기도 못 하면 넘어간다. 평문 바이트는 다 쓰면 지운다.
function Read-CompanyKeyBlob([string]$Path) {
  if (-not (Test-Path -LiteralPath $Path -PathType Leaf)) { return @{ Key = ''; Why = '' } }
  $plain = $null
  try {
    $enc = [IO.File]::ReadAllBytes($Path)
  } catch { return @{ Key = ''; Why = (Say-Why $_) } }
  try {
    $plain = Convert-CompanyKeyBlob $enc
    $key = [Text.Encoding]::UTF8.GetString($plain)
    # 키가 아닌 평문 — 빈 것 · 빈칸뿐인 것 · 앞에 BOM(U+FEFF)이 붙은 것. ⚠ BOM 은 순서 견줌(ordinal)으로 찾는다 — 문화권 견줌은 그
    #   글자를 건너뛰어 아무 글에나 「붙었다」고 답하고, `-ceq` 도 `<BOM>키` 를 키와 같다고 본다.
    if ($key.Trim().Length -and -not $key.StartsWith([string][char]0xFEFF, [StringComparison]::Ordinal)) { return @{ Key = $key; Why = '' } }
    $why = '키가 아닌 값 (비었거나 공백뿐이거나 앞에 BOM 이 붙음)'
  } catch { $why = Say-Why $_ } finally { if ($plain) { [Array]::Clear($plain, 0, $plain.Length) } }
  try { Remove-Item -LiteralPath $Path -Force -ErrorAction SilentlyContinue } catch { }
  return @{ Key = ''; Why = $why }
}

# 회사 키 덩이를 이 키로 맞춘다 — 받는 것: 덩이 표(`Read-CompanyKeyBlob` 이 낸 것 · 쓰면 그 `Key` 를 고친다) · 덩이 자리 · 키 · 쓴 줄의
#   덧말. 덩이가 이미 그 키면 안 쓴다. 디스크에 닿는 것은 암호문뿐이다 — 곁 파일(`.new`)에 쓴 뒤 갈아 끼운다. 내는 것: 맞췄으면 $true.
#   진 것은 노란 줄이다 — 키는 아직 사용자 환경에 있어 이 판은 안 진다. 진 판의 곁 파일 치우기도 못 하면 넘어간다(다음 판이 덮어쓴다).
# ⚠ **갈아 끼우기의 곁 사본 자리는 `[NullString]::Value` 다** — 5.1 은 .NET 의 `string` 자리에 넘긴 `$null` 을 빈 글로 바꿔,
#   `File.Replace` 가 「The path is not of a legal form」으로 진다. 그러면 덩이가 처음 쓴 키에 묶여 새 키를 못 받는다.
function Save-CompanyKeyBlob([hashtable]$Blob, [string]$Path, [string]$Key, [string]$Said) {
  if (-not $Key) { return $false }
  if ($Key -ceq $Blob.Key) { return $true }
  $plain = $null
  $side = "$Path.new"
  try {
    $plain = [Text.Encoding]::UTF8.GetBytes($Key)
    $enc = Convert-CompanyKeyBlob $plain -Protect
    New-Item -ItemType Directory -Path (Split-Path $Path -Parent) -Force | Out-Null
    [IO.File]::WriteAllBytes($side, $enc)
    if (Test-Path -LiteralPath $Path) { [IO.File]::Replace($side, $Path, [NullString]::Value) } else { [IO.File]::Move($side, $Path) }
    $Blob.Key = $Key
    Write-Host "  회사 키 — $Said ($Path)" -ForegroundColor Green
    return $true
  } catch {
    $err = $_
    try { Remove-Item -LiteralPath $side -Force -ErrorAction SilentlyContinue } catch { }
    Write-Host "  ! 회사 키를 설치 폴더에 보관하지 못함 — $(Say-Why $err) · 사외에서 제거되면 사내로 돌아왔을 때 다시 입력해야 합니다" -ForegroundColor Yellow
    return $false
  } finally { if ($plain) { [Array]::Clear($plain, 0, $plain.Length) } }
}

# 사용자 환경변수로 심는다 — `HKCU\Environment` 에 써서 새로 뜨는 프로세스부터 걸리고, 이 창에도 심어 끝 검증이 방금 넣은 값을
#   본다. 심은 것은 `$script:Planted` 에 모이고, 진 것은 빨간 줄과 `$Fails` 다. 심기 전의 사용자 값과 달랐으면
#   `$script:PlantedNew` 의 그 이름이 참이다 — 업데이트 · 자동 실행은 같은 값을 다시 심으므로 거짓이고, 처음 넣거나 바꾼 실행만 참이다.
#   `setx` 를 안 쓴다 — 값이 1024자를 넘으면 못 쓰는데 토큰은 그보다 길 수 있다. .NET 쪽에는 그 한도가 없고 설정 바뀜 알림도 돈다.
function Plant-Var([string]$Name, [string]$Value) {
  try {
    $script:PlantedNew[$Name] = ([Environment]::GetEnvironmentVariable($Name, 'User') -cne $Value)
    [Environment]::SetEnvironmentVariable($Name, $Value, 'User')
    Set-Item -Path "Env:$Name" -Value $Value
    # 자리가 그러라고 하면 「Claude 홈 설정」 걸음이 이 표의 값을 홈 설정에도 민다 — 한 번 정한 값을 두 자리로 민다(키와 맡기기
    #   러너 값은 빼고 — 그 걸음의 `env` 칸).
    $script:Planted[$Name] = $Value
    Write-Host "  $Name — 설정함" -ForegroundColor Green
  } catch {
    Write-Host "  ! $Name 설정 실패 — $(Say-Why $_)" -ForegroundColor Red
    $script:Fails.Add("$Name 설정")
  }
}

# 사용자 환경변수를 걷는다(이 창에서도) — 받는 것: 이름 · 걷은 줄에 붙일 까닭(없으면 사외라 안 쓴다). 진 것은 빨간 줄과 `$Fails` 다.
function Remove-UserVar([string]$Name, [string]$Why = '사외에서는 사용 안 함') {
  try {
    [Environment]::SetEnvironmentVariable($Name, $null, 'User')
    Remove-Item -Path "Env:$Name" -ErrorAction SilentlyContinue   # 이 창에서도 걷는다 (Plant-Var 와 짝)
    Write-Host "  $Name — 제거함 ($Why)" -ForegroundColor Green
  } catch {
    Write-Host "  ! $Name 제거 실패 — $(Say-Why $_)" -ForegroundColor Red
    $script:Fails.Add("$Name 제거")
  }
}

# 사용자 환경의 이 이름이 회사 키를 들면 걷는다 — 우리 것인가는 이름이 아니라 값으로 가른다(`Test-CompanyKey`). 다른 값은 사람이 둔
#   것이라 두고 그 이름을 댄다. 받는 것: 이름 · 걷은 줄에 붙일 까닭. 진 것은 `Remove-UserVar` 가 든다.
function Remove-CompanyKeyCopy([string]$Name, [string]$Why) {
  $cur = [Environment]::GetEnvironmentVariable($Name, 'User')
  if (-not $cur) { return }
  if (Test-CompanyKey $cur) { Remove-UserVar $Name $Why }
  else { Write-Host "  $Name — 설치기가 넣은 키가 아니라 유지" }
}

# 다른 자리의 값을 걷는다 — 받는 것: 자리마다 `[ordered]@{<이름> = <값>}` 인 표 · 이 자리. 이 자리 표에 없는 이름이 다른 자리
#   표의 값과 글자까지 같게 사용자 환경에 남았을 때만 걷는다 — 자리를 옮긴 PC(노트북)에 앞 자리의 값이 남으면 러너가 안 잰
#   길로 나간다. 값이 다르면 사람이 고친 것이라 안 건드린다. 진 것은 빨간 줄과 `$Fails` 다.
function Remove-OtherSiteVars([hashtable]$BySite, [string]$Site) {
  foreach ($s in $BySite.Keys) {
    if ($s -eq $Site) { continue }
    foreach ($k in $BySite[$s].Keys) {
      if ($BySite[$Site].Contains($k)) { continue }
      if ([Environment]::GetEnvironmentVariable($k, 'User') -ne $BySite[$s][$k]) { continue }
      try {
        [Environment]::SetEnvironmentVariable($k, $null, 'User')
        Remove-Item -Path "Env:$k" -ErrorAction SilentlyContinue   # 이 창에서도 걷는다 (Plant-Var 와 짝)
        Write-Host "  $k — 제거함 (다른 네트워크 환경의 값)" -ForegroundColor Green
      } catch {
        Write-Host "  ! $k 제거 실패 — $(Say-Why $_)" -ForegroundColor Red
        $script:Fails.Add("$k 제거")
      }
    }
  }
}

# 이번 판이 세우지 않는 맡기기의 러너 값을 걷는다 — 받는 것: 자리마다 `[ordered]@{<이름> = <값>}` 인 표 · 걷은 줄에 붙일 까닭. 어느
#   자리 표의 그 이름 값과 글자까지 같게 사용자 환경에 남았을 때만 걷고, 다른 값은 사람이 둔 것이라 두고 그 이름을 댄다. 진 것은
#   `Remove-UserVar` 가 든다.
function Remove-OurRunnerVars([hashtable]$BySite, [string]$Why) {
  $vals = Get-SiteValues @(, $BySite)
  foreach ($k in @($vals.Keys | Sort-Object)) {
    $cur = [Environment]::GetEnvironmentVariable($k, 'User')
    if (-not $cur) { continue }
    if ($vals[$k] -ccontains $cur) { Remove-UserVar $k $Why }
    else { Write-Host "  $k — 설치기가 넣은 값이 아니라 유지" }
  }
}

# ── 워드의 PDF 변환 안내 — 스킬 `drm-office-read` 의 숨은 워드가 그 창에 갇히지 않게 ─────────────
# 워드로 PDF 를 열면 「PDF 를 편집할 수 있는 문서로 바꾼다」 안내창이 뜬다. 그 스킬은 워드를 숨겨 띄우므로 창이 아무도
#   못 누르는 자리에 떠, 워드가 멈춘 채 RPC 가 끊긴다(`0x800706BE`). `DisplayAlerts` · `ConfirmConversions` 로는 이 창이
#   안 눌리고, 끄는 것은 창의 「이 메시지를 다시 표시 안 함」이 쓰는 값 하나다(판 16.0).
# 사람이 PDF 를 워드로 열 때도 그 안내가 안 뜨게 되므로, 심는 자리가 설치 기록에 그 뜻을 한 줄로 밝힌다. 값 자리
#   (`$WordPdfQuiet`)는 표 조각(`install/tables.ps1`)이 들고, 심는 손과 끝 검증이 그 한 자리를 본다.

# 깔린 워드의 판 목록(`16.0` 따위) — 오피스가 HKCU 에 판마다 설정을 두는 자리의 이름이고, 워드가 제 `Version` 으로 내는 값이기도
#   하다(스킬이 그 값으로 이 자리를 찾는다). 뿌리 넷(64비트 · 32비트 `WOW6432Node` · 클릭 투 런의 가상 레지스트리 둘)에서 판마다
#   `Word\InstallRoot` 의 `Path` 를 읽고, 그 자리에 WINWORD.EXE 가 있는 판만 센다 — 지운 오피스는 판 키를 남긴다.
# ⚠ **`Word.Application.N` 이름으로 세지 않는다** — 요즘 오피스도 기존 이름 `Word.Application.8` 을 같이 둔다.
function Get-WordVersions([string[]]$Bases = @(
    'HKLM:\SOFTWARE\Microsoft\Office',
    'HKLM:\SOFTWARE\WOW6432Node\Microsoft\Office',
    'HKLM:\SOFTWARE\Microsoft\Office\ClickToRun\REGISTRY\MACHINE\Software\Microsoft\Office',
    'HKLM:\SOFTWARE\Microsoft\Office\ClickToRun\REGISTRY\MACHINE\Software\Wow6432Node\Microsoft\Office')) {
  $found = @()
  foreach ($b in $Bases) {
    foreach ($k in @(Get-ChildItem -LiteralPath $b -ErrorAction SilentlyContinue)) {
      if ($k.PSChildName -notmatch '^\d+\.\d+$') { continue }
      $dir = $null
      try { $dir = [string](Get-ItemProperty -LiteralPath (Join-Path $k.PSPath 'Word\InstallRoot') -Name Path -ErrorAction Stop).Path } catch { continue }
      if ($dir -and (Test-Path -LiteralPath (Join-Path $dir 'WINWORD.EXE') -PathType Leaf)) { $found += $k.PSChildName }
    }
  }
  @($found | Sort-Object -Unique)
}

# 한 판의 값 자리와 지금 값 — 심는 손과 재는 손이 같이 쓴다. 값이 없으면 `Now` 가 `$null` 이다.
function Get-WordPdfQuietAt([string]$Version) {
  $key = Join-Path $WordPdfQuiet.Office "$Version\Word\Options"
  $now = $null
  try { $now = (Get-ItemProperty -LiteralPath $key -Name $WordPdfQuiet.Name -ErrorAction Stop).($WordPdfQuiet.Name) } catch { }
  @{ Key = $key; Now = $now }
}

# 판마다 끈다 — 판마다 `@{ Version; Did = 'set' | 'kept' | 'failed'; Err }` 하나를 돌려준다. 판이 없으면 아무것도 안 쓴다.
#   1 이면 안 쓰고(기록이 「이미 꺼져 있다」를 참으로 말한다), 없거나 다른 값이면 1(DWORD)로 둔다 — 1 이 아닌 값은 모두 「안내가
#   뜬다」이고, 0 은 대개 갓 선 기본값이다.
# ⚠ **키는 없을 때만 짓는다** — `New-Item -Force` 는 이미 있는 레지스트리 키를 비우고 다시 지어 그 자리의 워드 설정이 다 날아간다.
#   없는 윗 키는 같은 줄이 같이 짓는다.
function Set-WordPdfQuiet([string[]]$Versions) {
  foreach ($v in $Versions) {
    $at = Get-WordPdfQuietAt $v
    if ($at.Now -eq 1) { @{ Version = $v; Did = 'kept' }; continue }
    try {
      if (-not (Test-Path -LiteralPath $at.Key)) { New-Item -Path $at.Key -Force | Out-Null }
      New-ItemProperty -LiteralPath $at.Key -Name $WordPdfQuiet.Name -PropertyType DWord -Value 1 -Force | Out-Null
      @{ Version = $v; Did = 'set' }
    } catch {
      @{ Version = $v; Did = 'failed'; Err = $_ }
    }
  }
}

# 끝 검증의 한 줄 — 판마다 지금 값을 되읽어 다 1 이면 [O]. **판이 없으면 줄을 안 낸다** — 워드가 없는 PC 는 고칠 것이
#   없는데, [X] 로 찍으면 멀쩡한 설치가 빨갛게 끝난다.
function Get-WordPdfQuietCheck([string[]]$Versions) {
  if (-not $Versions -or -not $Versions.Count) { return }
  $on = @($Versions | Where-Object { (Get-WordPdfQuietAt $_).Now -ne 1 })
  @{ Name = ("워드 PDF 변환 안내 끔 ($($WordPdfQuiet.Name) = 1 · 워드 $($Versions -join ' · ')" +
             $(if ($on.Count) { ' — 1 이 아닌 버전: ' + ($on -join ' · ') } else { '' }) + ')')
     Ok   = ($on.Count -eq 0) }
}

#endregion 환경
