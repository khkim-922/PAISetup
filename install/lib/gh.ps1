#region 도구별 · gh — GitHub CLI 자격을 한 번 써 보고, 로그인 코드 창을 띄운다

# gh 자격이 쓸 수 있게 섰나 — 그 자격으로 `gh api user` 한 번을 보내 0 으로 끝나면 참이다. gh 가 안 서거나 `$GhStatusCap` 을
#   넘기면 거짓이고, 넘김은 `$script:ProbeTimedOut` 에 남아 부르는 자리가 그 수로 「못 쟀다」를 가른다(`Test-ClaudeLoggedIn` 과
#   같은 규율). 환경변수 토큰(`$GhEnvTokens`)이 서 있으면 gh 는 그것을 쓰므로 이 판정도 그것을 잰다 — 그 토큰이 가린 키링
#   로그인의 생사는 `Get-GhKeyringState` 가 따로 잰다(끝 검증).
# ⚠ **`gh auth status` 의 종료코드로 묻지 않는다** — 그 코드는 「하나라도 쓸 수 있나」가 아니라 「계정 목록이 다 멀쩡한가」에
#   가까워, 곁에 자격 깨진 항목이 하나 있으면 쓸 수 있는 자격이 서 있어도 0 이 아니다. 알고 싶은 것은 clone 과 세션 훅이 쓸
#   자격이 있나이고, 답하는 자는 그 자격으로 보내는 실제 요청이다(규범 [State Over Event]).
# 망이 끊긴 자리는 「없다」와 갈라 적는다 — 「로그인하라」는 말을 망 끊긴 사람에게 하면 엉뚱한 데를 고치러 간다. `gh api` 는
#   자격 없이는 어떤 길도(`rate_limit` 도) 안 열어 줘 망과 자격이 같은 코드로 오므로, 가르는 자는 `Test-Reach` 다(`Get-GhLoginGo`).
function Test-GhLoggedIn {
  if (-not (Test-Runs 'gh' '--version')) { return $false }
  $log = [IO.Path]::GetTempFileName()
  try {
    $rc = Invoke-LoggedCapped 'gh' @('api', 'user', '--jq', '.login') $log $GhStatusCap -Quiet
    if ($rc -eq -2) { Add-ProbeOverflow 'gh api user' $GhStatusCap }
    return ($rc -eq 0)
  } finally { Remove-Item -LiteralPath $log, "$log.err" -ErrorAction SilentlyContinue }
}

# gh 가 쓰는 자격이 이 PC 의 로그인 범위(`$GhLoginScopes`)를 다 들었나 — 그 자격으로 `gh api -i user` 한 번을 보내 GitHub 가
#   답 머리 `X-OAuth-Scopes` 에 적어 주는 범위와 견준다. 범위가 모자란 자격은 VDI 와 같은 범위 조합에 서 있어 VDI 로그온마다
#   밀려나므로, 부르는 쪽(`Get-GhLoginGo`)이 이 PC 의 범위로 다시 로그인시킨다.
# 내는 것 — $true(다 들었다) · $false(모자란다) · $null(못 쟀다 — gh 가 안 서거나 · 한도를 넘거나 · 머리가 없다). 못 쟀으면
#   부르는 쪽은 창을 안 띄운다 — 로그인이 선 PC 에 까닭 없이 창을 띄우지 않는다(`Get-GhLoginGo` 머리말의 규율).
function Test-GhScopesHeld {
  if (-not (Test-Runs 'gh' '--version')) { return $null }
  $log = [IO.Path]::GetTempFileName()
  try {
    $rc = Invoke-LoggedCapped 'gh' @('api', '-i', 'user') $log $GhStatusCap -Quiet
    if ($rc -eq -2) { Add-ProbeOverflow 'gh api -i user' $GhStatusCap }
    if ($rc -ne 0) { return $null }
    $head = @(Get-Content -LiteralPath $log -Encoding UTF8 -ErrorAction SilentlyContinue) |
      Where-Object { $_ -match '^\s*X-OAuth-Scopes\s*:' } | Select-Object -First 1
    if (-not $head) { return $null }
    $held = @((($head -split ':', 2)[1]) -split ',' | ForEach-Object { $_.Trim().ToLowerInvariant() } | Where-Object { $_ })
    foreach ($want in ($GhLoginScopes -split ',')) {
      if ($held -notcontains $want.Trim().ToLowerInvariant()) { return $false }
    }
    return $true
  } finally { Remove-Item -LiteralPath $log, "$log.err" -ErrorAction SilentlyContinue }
}

# gh 가 키링의 로그인보다 먼저 쓰는 환경변수 토큰 — 이것이 선 셸에서는 `gh auth login` 이 로그인을 안 받는다.
$GhEnvTokens = @('GH_TOKEN', 'GITHUB_TOKEN')
# Copilot CLI 가 저장한 로그인보다 먼저 쓰는 토큰 — 로그인 프로세스에서만 빼고, 사용자가 영속으로 둔 값은 삭제하지 않는다.
$CopilotAuthTokenNames = @('COPILOT_GITHUB_TOKEN') + $GhEnvTokens
$CopilotLoginRecordHeader = 'copilot-oauth-completed-v1'
$CopilotLoginChildExitCode = 90
$CopilotLoginRecordExitCode = 91

# 키링을 재는 한 번(`gh auth status` — GitHub 에 한 번 묻는다)에 주는 한도. 즉답 프로브(`$ProbeCap`)보다 길다 — 망을 한 번 탄다.
$GhStatusCap = 30

# gh 키링 로그인 하나만 잰다 — 개인 쪽 gh · git 이 쓰는 설정 저장소 로그인이다. Copilot CLI 자체 로그인은 따로
#   저장하므로(`Start-CopilotLoginProcess`) 이 함수와 판정을 섞지 않는다. 환경변수 토큰이 있으면 gh 도 그것을 먼저 쓰니
#   `$GhEnvTokens` 를 이 호출 동안만 이 프로세스에서 빼고 묻고 되돌린다(사용자 · 기계 범위의 값은 안 건드린다).
# 내는 것 — @{ State = 'ok' | 'invalid' | 'none' | 'unmeasured'; Why = 까닭 }. 판정은 gh 의 JSON(`gh auth status --json hosts`)
#   의 `state` 가 든다 — `success` 면 산다. `error` 는 gh 가 「The token in keyring is invalid」를 내는 상태인데 망이 끊겨도
#   나므로, GitHub 가 토큰을 401 로 거절했을 때(`error` 칸)만 무효로 친다. 로그인이 없으면 hosts 가 빈다.
function Get-GhKeyringState {
  if (-not (Test-Runs 'gh' '--version')) { return @{ State = 'unmeasured'; Why = 'gh 를 찾을 수 없음' } }
  $saved = @{}
  foreach ($n in $GhEnvTokens) {
    $saved[$n] = [Environment]::GetEnvironmentVariable($n, 'Process')
    [Environment]::SetEnvironmentVariable($n, $null, 'Process')
  }
  # 울타리를 두른 손(`Invoke-LoggedCapped`)으로 부른다 — 멎은 gh 하나가 설치를 끝없이 세우지 않게 한다(`Test-Runs` 머리말).
  $log = [IO.Path]::GetTempFileName()
  try {
    $rc = Invoke-LoggedCapped 'gh' @('auth', 'status', '--hostname', 'github.com', '--active', '--json', 'hosts') $log $GhStatusCap -Quiet
    $said = @(Get-Content -LiteralPath $log -Encoding UTF8 -ErrorAction SilentlyContinue)
  } finally {
    foreach ($n in $GhEnvTokens) { [Environment]::SetEnvironmentVariable($n, $saved[$n], 'Process') }
    Remove-Item -LiteralPath $log, "$log.err" -ErrorAction SilentlyContinue
  }
  if ($rc -eq -2) { return @{ State = 'unmeasured'; Why = "gh auth status 가 ${GhStatusCap}초 안에 끝나지 않아 중지함" } }
  if ($rc -ne 0) { return @{ State = 'unmeasured'; Why = "gh auth status 가 종료 코드 $rc 로 끝남" } }
  try { $hosts = (($said -join "`n") | ConvertFrom-Json).hosts } catch { return @{ State = 'unmeasured'; Why = 'gh 의 응답을 JSON 으로 읽지 못함' } }
  $acct = @($hosts.'github.com') | Select-Object -First 1
  if (-not $acct) { return @{ State = 'none'; Why = '' } }
  if ($acct.state -eq 'success') { return @{ State = 'ok'; Why = '' } }
  if ($acct.state -eq 'error' -and "$($acct.error)" -match '\b401\b') { return @{ State = 'invalid'; Why = '' } }
  $err = "$($acct.error)" -replace '\s+', ' '
  if ($err.Length -gt 120) { $err = $err.Substring(0, 120) + ' …' }
  return @{ State = 'unmeasured'; Why = "gh 가 GitHub 에 확인하지 못함 — $($acct.state)$(if ($err) { ": $err" })" }
}

# 끝 검증의 gh 로그인 줄 — `Get-GhKeyringState` 의 답을 사람이 읽을 줄로 옮긴다. 받는 것 — 그 답 · 사용자 · 기계 범위에
#   선 환경변수 토큰의 이름들. 내는 것 — @{ Ok = 살아 있나; Lines = 줄들 }. 무효 · 없음이면 되살리는 명령을 붙이고, 이름이
#   있으면 그 셸에서 먼저 비우는 명령을 더한다(값은 안 싣는다).
function Get-GhKeyringLines($St, [string[]]$TokenVars) {
  $fix = @("    새 터미널에서 gh auth login -s $GhLoginScopes 을 한 번 실행하면 됩니다")
  if (@($TokenVars).Count) {
    $fix += ("    환경변수 토큰($(@($TokenVars) -join ' · '))이 설정된 셸에서는 gh 가 키링 로그인을 쓰지 않습니다 — 그 셸에서 먼저 지우세요" +
             "(PowerShell: Remove-Item $((@($TokenVars) | ForEach-Object { "Env:$_" }) -join ', '))")
  }
  switch ($St.State) {
    'ok'      { return @{ Ok = $true;  Lines = @('  [O] gh 로그인 (설정 저장소 · git 용 키링 — 환경 변수 토큰을 제외하고 확인)') } }
    'invalid' { return @{ Ok = $false; Lines = @('  ! gh 로그인이 유효하지 않음 — 키링의 토큰이 만료됨 (대개 다른 기기에서 같은 범위로 gh 에 로그인했기 때문입니다)') + $fix } }
    'none'    { return @{ Ok = $false; Lines = @('  ! gh 로그인 없음 — 설정 저장소의 clone 과 git push 에 쓰는 로그인입니다') + $fix } }
    default   { return @{ Ok = $false; Lines = @("  ! gh 로그인 — 확인하지 못함 ($($St.Why))") } }
  }
}

# Copilot CLI 전용 OAuth 로그인은 gh 키링 로그인과 갈라 둔다. `copilot login` 은 1.0.113+ 의 설치판에서 지원하는 공식
#   명령이고, `/login` 은 그 명령의 대화형 슬래시 진입점이다. `/user list` · `/user switch` 는 설치판의 명령 도움말이
#   지원한다고 확인하지 않았으므로 설치기에서는 쓰지 않는다.
function Test-CopilotLoginSupported {
  if (-not (Test-Runs 'copilot' '--version')) { return $false }
  $log = [IO.Path]::GetTempFileName()
  try {
    $rc = Invoke-LoggedCapped 'copilot' @('login', '--help') $log $ProbeCap -Quiet
    if ($rc -eq -2) { Add-ProbeOverflow 'copilot login --help' $ProbeCap; return $false }
    $said = (Get-Content -LiteralPath $log -Encoding UTF8 -ErrorAction SilentlyContinue | Out-String)
    return ($rc -eq 0 -and $said -match 'Authenticate with Copilot')
  } finally {
    Remove-Item -LiteralPath $log, "$log.err" -ErrorAction SilentlyContinue
  }
}

# 프로세스 · 사용자 · 기계 범위에 선 Copilot 토큰의 이름과 범위만 돌려준다. 값은 읽어도 저장하거나 찍지 않는다.
function Get-CopilotTokenOverrides {
  foreach ($name in $CopilotAuthTokenNames) {
    foreach ($scope in 'Process', 'User', 'Machine') {
      if ([Environment]::GetEnvironmentVariable($name, $scope)) {
        @{ Name = $name; Scope = $scope }
      }
    }
  }
}

# 이 설치기가 끝낸 Copilot OAuth 기록을 읽는다. 공개 CLI 상태 명령이 없으므로 계정 · 토큰 값 대신 OAuth 프로세스의
#   종료 0 만 표지로 남긴다. 파일이 없다는 상태는 새 로그인 후보로, 다 읽은 표지가 아닌 파일은 못 잰 상태로 가른다.
function Get-CopilotLoginRecord([string]$Path) {
  try {
    if (-not $Path) { return @{ State = 'none'; Why = '' } }
    if (-not (Test-Path -LiteralPath $Path -ErrorAction Stop)) { return @{ State = 'none'; Why = '' } }
    if (-not (Test-Path -LiteralPath $Path -PathType Leaf -ErrorAction Stop)) {
      return @{ State = 'unmeasured'; Why = '완료 기록 경로가 파일이 아님' }
    }
    $said = (Get-Content -LiteralPath $Path -Encoding UTF8 -Raw -ErrorAction Stop).Trim()
    if ($said -eq $CopilotLoginRecordHeader) { return @{ State = 'ok'; Why = '' } }
    return @{ State = 'unmeasured'; Why = '완료 기록의 형식이 맞지 않음' }
  } catch {
    return @{ State = 'unmeasured'; Why = $(($_.Exception.Message -split '\r?\n')[0]) }
  }
}

# 같은 폴더 안의 임시 파일을 완성한 뒤 이름만 바꾼다 — 읽는 회차가 빈 파일을 완료 기록으로 보면 안 된다.
function Write-CopilotLoginRecord([string]$Path) {
  if (-not $Path) { throw 'Copilot 로그인 완료 기록 경로가 비어 있음' }
  $parent = Split-Path -Parent $Path
  if (-not (Test-Path -LiteralPath $parent -PathType Container)) {
    New-Item -ItemType Directory -Path $parent -Force -ErrorAction Stop | Out-Null
  }
  if ((Test-Path -LiteralPath $Path -ErrorAction Stop) -and
      -not (Test-Path -LiteralPath $Path -PathType Leaf -ErrorAction Stop)) {
    throw 'Copilot 로그인 완료 기록 경로가 파일이 아님'
  }
  $temp = "$Path.$PID.$([guid]::NewGuid().ToString('N')).tmp"
  try {
    Set-Content -LiteralPath $temp -Value $CopilotLoginRecordHeader -Encoding UTF8 -ErrorAction Stop
    if (Test-Path -LiteralPath $Path -PathType Leaf -ErrorAction Stop) {
      [IO.File]::Replace($temp, $Path, [System.Management.Automation.Language.NullString]::Value)
    } else {
      [IO.File]::Move($temp, $Path)
    }
  } finally {
    Remove-Item -LiteralPath $temp -Force -ErrorAction SilentlyContinue
  }
}

function Get-CopilotLoginGo([string]$RecordPath, $TokenOverrides) {
  $record = Get-CopilotLoginRecord $RecordPath
  if ($record.State -eq 'unmeasured') { return @{ State = 'record-unmeasured'; Why = $record.Why; Path = $RecordPath } }
  if ($record.State -eq 'ok') {
    if (@($TokenOverrides).Count) { return @{ State = 'record-override'; Why = '' } }
    return @{ State = 'already'; Why = '' }
  }
  return @{ State = 'open'; Why = '' }
}

# 공식 Copilot OAuth 프로세스를 환경 토큰 없이 띄운다. 저장된 gh 개인 자격은 건드리지 않으며, 토큰 환경변수는 띄우는
#   동안만 이 프로세스에서 빼고 되돌린다 — 셸 실행은 자식 환경을 따로 못 준다. 완료 기록 경로가 있으면 OAuth 를 감싼
#   PowerShell 이 끝나기 전에 기록을 써, 브라우저를 닫고 설치 창이 먼저 끝난 뒤에도 재실행이 상태를 읽게 한다. 그 PowerShell 이
#   이 파일을 실을 자리는 설치기 파일의 자리(`$InstallerPath`)에서 짓는다.
# ⚠ **셸 실행(`UseShellExecute`)으로 띄운다** — 아니면 자식이 설치 창의 기록 파일 손잡이를 물려받아, 사람이 로그인을 마칠
#   때까지 설치 창이 그 파일을 못 지운다.
# 입출력은 NUL 이다 — 숨은 콘솔을 주면 CLI 가 사람이 못 보는 창에 물음을 띄우고 기다릴 수 있다.
function Start-CopilotLoginProcess([string]$Command = 'copilot', [string]$RecordPath = '') {
  $native = $null
  $childEnv = @{}
  if ($RecordPath) {
    $body = @'
$library = $env:PAISETUP_COPILOT_GH_LIBRARY
$command = $env:PAISETUP_COPILOT_LOGIN_COMMAND
$record = $env:PAISETUP_COPILOT_LOGIN_RECORD
$childFailed = [int]$env:PAISETUP_COPILOT_CHILD_EXIT_CODE
$recordFailed = [int]$env:PAISETUP_COPILOT_RECORD_EXIT_CODE
Remove-Item Env:PAISETUP_COPILOT_GH_LIBRARY, Env:PAISETUP_COPILOT_LOGIN_COMMAND,
  Env:PAISETUP_COPILOT_LOGIN_RECORD, Env:PAISETUP_COPILOT_CHILD_EXIT_CODE,
  Env:PAISETUP_COPILOT_RECORD_EXIT_CODE -ErrorAction SilentlyContinue
try {
  . $library
  & $command login --web-flow --host https://github.com
  $rc = $LASTEXITCODE
} catch {
  exit $childFailed
}
if ($rc -ne 0) { exit $rc }
try {
  Write-CopilotLoginRecord $record
} catch {
  exit $recordFailed
}
exit 0
'@
    $encoded = [Convert]::ToBase64String([Text.Encoding]::Unicode.GetBytes($body))
    $native = New-NativeStart 'powershell.exe' (Join-NativeArgs @(
      '-NoProfile', '-NonInteractive', '-ExecutionPolicy', 'Bypass', '-EncodedCommand', $encoded
    ))
    $childEnv['PAISETUP_COPILOT_GH_LIBRARY'] = Join-Path (Split-Path -Parent $InstallerPath) 'install/lib/gh.ps1'
    $childEnv['PAISETUP_COPILOT_LOGIN_COMMAND'] = $Command
    $childEnv['PAISETUP_COPILOT_LOGIN_RECORD'] = $RecordPath
    $childEnv['PAISETUP_COPILOT_CHILD_EXIT_CODE'] = "$CopilotLoginChildExitCode"
    $childEnv['PAISETUP_COPILOT_RECORD_EXIT_CODE'] = "$CopilotLoginRecordExitCode"
  } else {
    $native = New-NativeStart $Command (Join-NativeArgs @('login', '--web-flow', '--host', 'https://github.com'))
  }
  if (-not $native) { throw "Copilot CLI 실행기를 띄울 수 없음 ($Command)" }
  $psi = New-Object System.Diagnostics.ProcessStartInfo
  $psi.FileName        = Join-Path $env:SystemRoot 'System32\cmd.exe'
  $psi.Arguments       = '/d /s /c ""' + $native.FileName + '" ' + $native.Arguments + ' <NUL >NUL 2>&1"'
  $psi.UseShellExecute = $true
  $psi.WindowStyle     = 'Hidden'
  $held = @{}
  foreach ($name in $CopilotAuthTokenNames) { $held[$name] = [Environment]::GetEnvironmentVariable($name, 'Process') }
  foreach ($name in $childEnv.Keys) { $held[$name] = [Environment]::GetEnvironmentVariable($name, 'Process') }
  try {
    foreach ($name in $CopilotAuthTokenNames) { [Environment]::SetEnvironmentVariable($name, $null, 'Process') }
    foreach ($name in $childEnv.Keys) { [Environment]::SetEnvironmentVariable($name, $childEnv[$name], 'Process') }
    $p = [Diagnostics.Process]::Start($psi)
  } finally {
    foreach ($name in $held.Keys) { [Environment]::SetEnvironmentVariable($name, $held[$name], 'Process') }
  }
  if (-not $p) { throw 'Copilot 로그인 프로세스를 시작하지 못함' }
  return $p
}

# 끝 검증이 프로세스의 상태와 영속 환경변수 우선권을 판정한다. 저장된 계정 이름은 CLI 의 공개 상태 명령이 없어
#   확인하지 않으므로 OAuth 종료 코드 0 을 「회사 계정」이 아니라 OAuth 완료로만 읽는다.
function Get-CopilotLoginResult([Diagnostics.Process]$Proc, $TokenOverrides, [string]$RecordPath = '') {
  if (-not $Proc) { return @{ State = 'not-started'; Ok = $false } }
  try {
    if (-not $Proc.HasExited) { return @{ State = 'pending'; Ok = $false } }
    if ($RecordPath -and $Proc.ExitCode -eq $CopilotLoginChildExitCode) {
      return @{ State = 'start-failed'; Ok = $false; ExitCode = $Proc.ExitCode }
    }
    if ($RecordPath -and $Proc.ExitCode -eq $CopilotLoginRecordExitCode) {
      return @{ State = 'record-failed'; Ok = $false; ExitCode = $Proc.ExitCode }
    }
    if ($Proc.ExitCode -ne 0) { return @{ State = 'failed'; Ok = $false; ExitCode = $Proc.ExitCode } }
  } catch {
    return @{ State = 'unmeasured'; Ok = $false; Why = $(($_.Exception.Message -split '\r?\n')[0]) }
  }
  if (@($TokenOverrides).Count) { return @{ State = 'override'; Ok = $false } }
  return @{ State = 'ok'; Ok = $true }
}

# 저장 로그인보다 먼저 쓰이는 토큰을 지우는 명령을 사람이 읽을 줄로 낸다 — 현재 터미널 한 줄과 선 범위마다 한 줄. 값은 안 싣는다.
function Get-TokenRemoveLines($TokenOverrides) {
  $names = @($TokenOverrides | ForEach-Object { $_.Name } | Sort-Object -Unique)
  "    현재 터미널: Remove-Item $(@($names | ForEach-Object { "Env:$_" }) -join ', ')"
  foreach ($o in @($TokenOverrides)) {
    $admin = if ($o.Scope -eq 'Machine') { ' (관리자 PowerShell)' } else { '' }
    "    {0} 환경변수{1}: [Environment]::SetEnvironmentVariable('{2}', `$null, '{0}')" -f $o.Scope, $admin, $o.Name
  }
}

# Copilot 로그인 결과를 사람이 바로 고칠 수 있는 줄로 옮긴다.
function Get-CopilotLoginLines($Result, $TokenOverrides) {
  $account = '회사 계정: EP아이디_PFM'
  $overrides = @($TokenOverrides)
  $names = @($overrides | ForEach-Object { $_.Name } | Sort-Object -Unique)
  $fix = @(
    '    새 터미널에서 실행: copilot login --web-flow --host https://github.com'
    "    $account"
    '    Copilot 대화 안에서는 /login 도 같은 인증 진입점입니다'
  )
  switch ($Result.State) {
    'ok' {
      return @{ Ok = $true; Lines = @(
        "  [O] Copilot OAuth 로그인 완료 — $account 로 승인했는지 브라우저에서 확인하세요"
        '      gh 개인 로그인과 별도 저장된 Copilot 자격이며, 종료 코드로 계정 이름까지 확인하지는 않습니다'
      ) }
    }
    'already' {
      return @{ Ok = $true; Lines = @(
        '  [O] Copilot OAuth 로그인 이미 완료됨 — 저장된 완료 기록을 읽어 브라우저를 열지 않음'
        "      인증이 풀렸으면 새 터미널에서 실행: copilot login --web-flow --host https://github.com ($account)"
      ) }
    }
    'record-override' {
      return @{ Ok = $false; Lines = @(
        "  ! Copilot 로그인 완료 기록은 있지만 $($names -join ' · ') 환경변수가 저장 자격보다 먼저 선택됩니다 — 브라우저를 열지 않음"
        "    새 터미널을 열기 전에 이 값들을 지우고, $account 로 다시 실행하세요"
      ) + (Get-TokenRemoveLines $overrides) + $fix }
    }
    'record-unmeasured' {
      $recordPath = if ($Result.Path) { $Result.Path -replace "'", "''" } else { '' }
      $removeRecord = if ($recordPath) {
        @("    손상된 설치 기록을 지운 뒤 다시 설치: Remove-Item -LiteralPath '$recordPath'")
      } else {
        @()
      }
      return @{ Ok = $false; Lines = @(
        "  ! Copilot OAuth 완료 기록을 확인하지 못함 — 브라우저를 열지 않음 ($($Result.Why))"
      ) + $removeRecord + $fix }
    }
    'override' {
      return @{ Ok = $false; Lines = @(
        "  ! Copilot OAuth 는 끝났지만 $($names -join ' · ') 환경변수가 다음 실행에서 저장 자격보다 먼저 선택됩니다"
        "    새 터미널을 열기 전에 이 값들을 지우고, $account 로 다시 실행하세요"
      ) + (Get-TokenRemoveLines $overrides) + $fix }
    }
    'pending' {
      return @{ Ok = $false; Lines = @(
        "  ! Copilot OAuth 로그인이 아직 끝나지 않음 — 브라우저에서 $account 로 승인하세요"
      ) + $fix }
    }
    'failed' {
      return @{ Ok = $false; Lines = @(
        "  ! Copilot OAuth 로그인 프로세스가 종료 코드 $($Result.ExitCode) 로 끝남"
      ) + $fix }
    }
    'start-failed' {
      return @{ Ok = $false; Lines = @(
        '  ! Copilot OAuth 로그인 프로세스를 시작하지 못함'
      ) + $fix }
    }
    'record-failed' {
      return @{ Ok = $false; Lines = @(
        '  ! Copilot OAuth 는 끝났지만 다음 설치에서 다시 열지 않게 할 완료 기록을 쓰지 못함'
      ) + $fix }
    }
    'unmeasured' {
      return @{ Ok = $false; Lines = @(
        "  ! Copilot OAuth 로그인 상태를 확인하지 못함 ($($Result.Why))"
      ) + $fix }
    }
    default {
      return @{ Ok = $false; Lines = @('  ! Copilot OAuth 로그인을 시작하지 못함') + $fix }
    }
  }
}

# 코드 창 — 코드가 나올 때까지 「기다리는 중」이고, 나오면 코드가 크게 선다. 남은 시간을 초마다 고쳐 찍고 5초마다 로그인이
# 섰나 재서, 서면 닫는다. 돌려주는 값은 섰나(참/거짓).
# ⚠ **남은 시간은 벽시계로 센다** — 틱을 세면 틱 사이에 낀 일만큼 창이 한도보다 오래 산다. 앞당겨 띄운 자식은 부모가 벽시계로
#   거두므로(`Wait-GhLoginChild`), 창이 그보다 늦게 닫히면 사람이 코드를 넣는 중에 거둬진다.
# 틱 안에서 로그인을 기다리지 않는다 — 재기(`gh api user`)는 틱이 띄우고 다음 틱들이 끝을 본다(`Start-GhLoginProbe`). 기다리면
#   그동안 창이 얼고 남은 시간도 안 준다. 판정은 `Test-GhLoggedIn` 과 같다(0 으로 끝나면 섰다) · 한도는 `$GhStatusCap`.
# 손잡이는 닫힘(closure)으로 넘긴다 — 폼 이벤트의 스크립트 블록은 이 함수의 변수를 못 보므로 `GetNewClosure()` 가 그 순간의 참조를
#   물려주고, 상태는 해시테이블이라 안에서 고친 것이 밖에 남는다.
# ⚠ **닫힘 안에서 이 몸통의 함수를 이름으로 부르지 않는다** — 닫힘의 부모는 전역 범위라, 몸통이 `-Command "& { & … }"` 로
#   뜬 자리(로그인 자식 · `Invoke-GhLoginChild`)에서는 스크립트 범위의 함수가 안 보여 틱마다 「인식되지 않습니다」로 진다.
#   함수 블록(`${function:…}`)을 변수로 잡아 넘기면 그 블록은 몸통의 범위에서 돈다.
# `-Raised` — 가운데 위쪽에 선다. 설치가 같은 때 띄우는 물음창(`Show-AskDialog`)은 화면 한가운데에 서므로, 앞당겨 띄운 창(`Invoke-GhLoginChild`)이
#   그 자리를 덮지 않고 둘이 다 보이게 한다. 둘 다 맨 위(TopMost) 창이라 어느 것도 다른 창 뒤로 숨지 않는다.
# `-Rescope` — 로그인이 이미 선 PC 에서 이 PC 의 범위로 다시 받는 판(`Get-GhLoginGo` 의 rescope). 기존 자격으로도 `gh api user` 가 서므로
#   틱의 재기를 안 띄우고 로그인 프로세스가 끝나기를 기다리며, 섰나는 새 자격이 범위를 다 들었나(`Test-GhScopesHeld`)로 가른다.
function Show-GhLoginWindow([string]$OutFile, [System.Diagnostics.Process]$Proc, [int]$Wait, [switch]$Raised, [switch]$Rescope) {
  Add-Type -AssemblyName System.Windows.Forms
  Add-Type -AssemblyName System.Drawing
  # 옷은 설치 창과 같은 색 · 글자다. 이 몸통의 자식은 화면 배율을 몰라 윈도가 통째로 늘려 그리므로 자리는 100 % 의 픽셀로 적는다.
  $tint = { param([string]$c) [Drawing.ColorTranslator]::FromHtml($c) }
  $f = New-Object Windows.Forms.Form
  $f.Text = 'GitHub 로그인'; $f.TopMost = $true; $f.StartPosition = 'CenterScreen'
  $f.FormBorderStyle = 'FixedDialog'; $f.MaximizeBox = $false; $f.MinimizeBox = $false
  $f.AutoScaleMode = 'None'; $f.BackColor = [Drawing.Color]::White; $f.ForeColor = & $tint '#14282B'
  $f.Font = New-Object Drawing.Font('Malgun Gothic', 12, [Drawing.GraphicsUnit]::Pixel)
  $f.ClientSize = New-Object Drawing.Size(440, 218)
  if ($Raised) {
    # 창 아래 끝을 화면 가운데보다 `$GhLoginRaise` 만큼 위에 둔다 — 작은 화면에서는 작업 영역 위 끝에 붙는다
    $work = [Windows.Forms.Screen]::PrimaryScreen.WorkingArea
    $top  = $work.Top + [int]($work.Height / 2) - $f.Height - $GhLoginRaise
    $f.StartPosition = 'Manual'
    $f.Location = New-Object Drawing.Point(($work.Left + [int](($work.Width - $f.Width) / 2)), [Math]::Max($work.Top + 8, $top))
  }
  $pic = New-Object Windows.Forms.PictureBox
  $pic.Location = New-Object Drawing.Point(20, 16); $pic.Size = New-Object Drawing.Size(34, 34); $pic.SizeMode = 'Zoom'
  try {
    $ico = Join-Path $Here 'setup-icon.ico'
    $f.Icon = New-Object Drawing.Icon($ico)
    $pic.Image = (New-Object Drawing.Icon($ico, 64, 64)).ToBitmap()
  } catch { }
  $l1 = New-Object Windows.Forms.Label
  $l1.Text = '브라우저의 GitHub 창에 이 코드를 넣고 승인해 주세요.'
  $l1.Font = New-Object Drawing.Font('Malgun Gothic', 13, [Drawing.FontStyle]::Bold, [Drawing.GraphicsUnit]::Pixel)
  $l1.TextAlign = 'MiddleLeft'
  $l1.Location = New-Object Drawing.Point(62, 16); $l1.Size = New-Object Drawing.Size(366, 34)
  $slot = New-Object Windows.Forms.Panel
  $slot.BackColor = & $tint '#DDEBEA'; $slot.Location = New-Object Drawing.Point(20, 62); $slot.Size = New-Object Drawing.Size(400, 58)
  $tCode = New-Object Windows.Forms.TextBox
  $tCode.ReadOnly = $true; $tCode.TextAlign = 'Center'; $tCode.BorderStyle = 'None'; $tCode.BackColor = $slot.BackColor; $tCode.ForeColor = $f.ForeColor
  $tCode.Font = New-Object Drawing.Font('Malgun Gothic', 16, [Drawing.GraphicsUnit]::Pixel)
  $tCode.Text = '코드를 기다리는 중 …'
  $tCode.Location = New-Object Drawing.Point(8, 18); $tCode.Size = New-Object Drawing.Size(384, 40)
  $slot.Controls.Add($tCode)
  $codeFont = New-Object Drawing.Font('Consolas', 30, [Drawing.FontStyle]::Bold, [Drawing.GraphicsUnit]::Pixel)
  $lLeft = New-Object Windows.Forms.Label
  $lLeft.Text = "남은 시간 ${Wait}초"; $lLeft.ForeColor = & $tint '#4D6064'
  $lLeft.Location = New-Object Drawing.Point(20, 128); $lLeft.Size = New-Object Drawing.Size(400, 20)
  $x = 20
  $bOpen, $bCopy, $bSkip = foreach ($face in @('브라우저 열기', 124), @('코드 복사', 100), @('건너뛰기', 100)) {
    $b = New-Object Windows.Forms.Button
    $b.Text = $face[0]; $b.FlatStyle = 'Flat'; $b.BackColor = [Drawing.Color]::White; $b.FlatAppearance.BorderColor = & $tint '#7A9093'
    $b.Location = New-Object Drawing.Point($x, 166); $b.Size = New-Object Drawing.Size($face[1], 34); $x += $face[1] + 8
    $b
  }
  # 진한 단추는 할 일 하나다
  $bOpen.BackColor = & $tint '#17545A'; $bOpen.ForeColor = [Drawing.Color]::White; $bOpen.FlatAppearance.BorderColor = $bOpen.BackColor
  $bOpen.Font = New-Object Drawing.Font($f.Font, [Drawing.FontStyle]::Bold)
  $f.Controls.AddRange(@($pic, $l1, $slot, $lLeft, $bOpen, $bCopy, $bSkip))
  $firstProbe = if ($Rescope) { [double]::MaxValue } else { 5 }
  $state = @{ Code = ''; Ok = $false; Clock = [Diagnostics.Stopwatch]::StartNew(); NextProbe = $firstProbe; Probe = $null; ProbeClock = $null }
  $probeCap = $GhStatusCap
  $startProbe = ${function:Start-GhLoginProbe}
  $stopProbe  = ${function:Stop-GhLoginProbe}
  $bOpen.Add_Click({ Start-Process 'https://github.com/login/device' | Out-Null })
  $bCopy.Add_Click({ if ($state.Code) { try { Set-Clipboard -Value $state.Code } catch { } } }.GetNewClosure())
  $bSkip.Add_Click({ $f.Close() }.GetNewClosure())
  $timer = New-Object Windows.Forms.Timer; $timer.Interval = 1000
  $timer.Add_Tick({
    $left = $Wait - [int][Math]::Floor($state.Clock.Elapsed.TotalSeconds)
    $lLeft.Text = "남은 시간 $([Math]::Max(0, $left))초 — 로그인되면 이 창은 저절로 닫힙니다"
    if (-not $state.Code) {
      $said = ''
      foreach ($p in @($OutFile, "$OutFile.err")) {
        if (Test-Path -LiteralPath $p) { $said += (Get-Content -LiteralPath $p -Raw -ErrorAction SilentlyContinue) }
      }
      if ($said -match '([A-Z0-9]{4}-[A-Z0-9]{4})') {
        $state.Code = $Matches[1]; $tCode.Font = $codeFont; $tCode.Top = 10; $tCode.Text = $state.Code; $tCode.SelectAll()
        # 코드가 오면 브라우저를 사람 대신 열고 코드를 클립보드에도 둔다 — gh 자신은 콘솔 없는 자식이라 못 여는 판이 있다. 버튼
        #   둘은 브라우저가 안 뜬 판의 손잡이로 남긴다.
        try { Set-Clipboard -Value $state.Code } catch { }
        try { Start-Process 'https://github.com/login/device' | Out-Null } catch { }
      }
    }
    if ($state.Probe) {
      if ($state.Probe.HasExited) {
        $ok = ($state.Probe.ExitCode -eq 0)
        $state.Probe.Dispose(); $state.Probe = $null
        if ($ok) { $state.Ok = $true; $f.Close(); return }
      } elseif ($state.ProbeClock.Elapsed.TotalSeconds -ge $probeCap) {
        & $stopProbe $state.Probe
        $state.Probe = $null
      }
    } elseif ($state.Clock.Elapsed.TotalSeconds -ge $state.NextProbe) {
      $state.NextProbe = $state.Clock.Elapsed.TotalSeconds + 5
      $state.Probe = & $startProbe
      $state.ProbeClock = [Diagnostics.Stopwatch]::StartNew()
    }
    # 로그인 프로세스가 끝났으면(섰든 졌든) 닫는다 — 섰나는 닫은 뒤 한 번 더 잰다
    if (($Proc -and $Proc.HasExited) -or $left -le 0) { $f.Close() }
  }.GetNewClosure())
  $f.Add_Shown({ $f.Activate(); $timer.Start() }.GetNewClosure())
  $f.Add_FormClosed({ $timer.Stop() }.GetNewClosure())
  [void]$f.ShowDialog()
  if ($state.Probe) {
    Stop-GhLoginProbe $state.Probe
    $state.Probe = $null
  }
  if ($Rescope) { return ((Test-GhScopesHeld) -eq $true) }
  if (-not $state.Ok) { $state.Ok = Test-GhLoggedIn }
  return $state.Ok
}

# 창의 틱이 띄우는 「로그인이 섰나」 한 번 — `gh api user` 를 띄우고 기다리지 않고 돌려준다(끝은 부르는 쪽이 `HasExited` 로 본다).
#   못 띄우면 `$null`. 글자는 버린다 — 판정은 종료 코드다. 두 스트림을 끝까지 비워 자식이 파이프 버퍼에 막히지 않게 한다.
function Start-GhLoginProbe {
  $psi = New-NativeStart 'gh' (Join-NativeArgs @('api', 'user', '--jq', '.login'))
  if (-not $psi) { return $null }
  try {
    $p = [Diagnostics.Process]::Start($psi)
    $p.StandardInput.Close()
    $null = $p.StandardOutput.BaseStream.CopyToAsync([IO.Stream]::Null)
    $null = $p.StandardError.BaseStream.CopyToAsync([IO.Stream]::Null)
    return $p
  } catch { return $null }
}

# 창의 재기 하나를 거두고 놓는다 — 나무째(`Stop-ProbeTree`), 프로세스 목록을 못 읽어 그것이 던지면 뿌리만 끈다(그 머리말이 부르는 쪽에 맡긴 몫).
#   뿌리만 끄면 껍데기(`.cmd` · `.ps1`)로 선 gh 의 손자가 남는다. 창의 스레드에서 돌아 목록 묻기가 멎으면 창이 그 한도
#   (`Stop-ProbeTree` 의 10초)만큼 어는데, 거두는 것은 재기가 `$GhStatusCap` 을 넘겼거나 창이 닫힐 때뿐이라 그 값을 받는다.
function Stop-GhLoginProbe([Diagnostics.Process]$Probe) {
  if (-not $Probe) { return }
  try {
    if (-not $Probe.HasExited) {
      try { Stop-ProbeTree $Probe } catch { try { if (-not $Probe.HasExited) { $Probe.Kill() } } catch { } }
    }
  } finally { $Probe.Dispose() }
}

# 코드 창이 사람을 기다리는 한도(초) — Claude 로그인 칸과 같은 값
$GhLoginWait = 180
# gh 로그인이 기본 범위(repo · read:org · gist) 위로 더 받는 범위 — `workflow` 가 없으면 `.github/workflows/` 를 고친 커밋의
#   push 를 GitHub 가 거절한다. 로그인 창(`Start-GhLoginProcess`)과 사람에게 주는 되살리는 명령이 이 값을 같이 쓴다.
#   이미 로그인이 선 PC 도 그 자격이 이 범위를 다 들었나 재서(`Test-GhScopesHeld`), 모자라면 이 범위로 로그인 창을 다시 연다
#   (`Get-GhLoginGo` 의 rescope) — 범위를 가르기 전에 선 로그인이나 손으로 친 로그인이 VDI 와 같은 조합에 남지 않게 한다.
# 영속 PC 는 `read:user`(프로필 읽기 — 어느 도구도 안 쓴다)를 하나 더 받는다. GitHub 는 같은 사용자 · 같은 앱 · 같은 범위 조합의
#   토큰을 열 개까지만 두고, 넘치면 가장 덜 쓴 것을 끊는다(OAuth 앱 문서의 토큰 한도). 비영속 VDI 는 로그온마다 새 토큰을 내므로
#   범위가 같으면 밤새 안 쓴 회사 데스크톱의 토큰을 밀어낸다 — 조합을 갈라 VDI 토큰은 저희끼리만 밀어내게 한다. VDI 는 범위를
#   그대로 두고(`$GhLoginScopesFresh`), 못 가리면 VDI 쪽이다 — 갈라지기 전과 같은 범위라 아무것도 잃지 않는다.
$GhLoginScopesFresh = 'workflow'
$GhLoginScopesKept  = 'workflow,read:user'
# 홈 폴더가 이 로그온에 섰다고 보는 폭(분) — 비영속 VDI 는 로그온 때 홈이 서고 곧 탐색기가 뜬다
$GhLoginFreshMinutes = 15

# 비영속 VDI 인가 — 홈 폴더가 이번 로그온 무렵에 새로 섰다. 로그온 시각은 이 세션의 탐색기가 뜬 시각으로 본다(탐색기가 다시
#   떠도 홈은 기존 시각이라 영속 PC 는 그대로 「아니다」다).
# 내는 것 — $true(이번 로그온에 선 홈) · $false(앞서 선 홈) · $null(못 쟀다 — 이 세션에 탐색기가 없거나 읽기가 졌다)
function Test-FreshProfile {
  try {
    $session = (Get-Process -Id $PID -ErrorAction Stop).SessionId
    $shell = @(Get-Process explorer -ErrorAction Stop | Where-Object { $_.SessionId -eq $session } | Sort-Object StartTime)
    if ($shell.Count -eq 0 -or -not $shell[0].StartTime) { return $null }
    $born = (Get-Item -LiteralPath $env:USERPROFILE -Force -ErrorAction Stop).CreationTime
    return ($born -ge $shell[0].StartTime.AddMinutes(-$GhLoginFreshMinutes))
  } catch { return $null }
}

$GhLoginScopes = if ((Test-FreshProfile) -eq $false) { $GhLoginScopesKept } else { $GhLoginScopesFresh }
# 앞당겨 띄운 자식에게 창의 한도 위로 더 주는 초 — 창은 자식이 뜬 때부터 벽시계로 `$GhLoginWait` 에 닫히고(`Invoke-GhLoginChild`),
#   그 뒤 남는 것은 로그인을 한 번 더 재는 몫(`Test-GhLoggedIn` — `$ProbeCap` + `$GhStatusCap`)과 끝나는 몫이다. 이것까지 넘기면
#   「설정 저장소」 걸음이 자식을 거둔다.
$GhLoginGrace = 90
# `-Raised` 창의 아래 끝과 화면 가운데 사이(픽셀) — 화면 한가운데 선 물음창의 위쪽 절반을 비켜 선다
$GhLoginRaise = 140

# 로그인 창을 띄울 판인가 — 「설정 저장소」 걸음의 로그인 칸과 「프로그램」 걸음의 앞당긴 띄우기가 같은 자를 쓴다.
# 내는 것 — `open`(띄운다) · `rescope`(서 있지만 자격이 이 PC 의 범위를 다 안 들었다 — 그 범위로 띄운다) · `nogh`(gh 가 안 닿는다) ·
#   `already`(이 PC 의 범위로 서 있다 · 범위를 못 쟀으면 여기다) · `unmeasured`(섰나를 울타리 안에 못 쟀다) · `night`(밤 자동 실행 ·
#   창을 안 띄운다) · `noreach`(github.com 에 못 닿는다). 그 칸 바깥의 조건(`#config-repo` · git · 개발 도구)은 부르는 쪽이 든다.
#   못 쟀으면 · 망이 막혔으면 창을 안 띄운다 — 로그인이 선 PC 에 창을 띄우거나 못 열릴 브라우저를 사람에게 기다리게 하는 꼴이고,
#   거짓인 까닭이 망이면 사람은 엉뚱한 데를 고치러 간다(Claude 로그인 칸과 같은 규율).
function Get-GhLoginGo {
  if (-not (Test-Runs 'gh' '--version')) { return 'nogh' }
  $timedBefore = $script:ProbeTimedOut.Count
  if (Test-GhLoggedIn) {
    if ((Test-GhScopesHeld) -ne $false) { return 'already' }
    if ($NightRun) { return 'night' }
    return 'rescope'
  }
  if ($script:ProbeTimedOut.Count -gt $timedBefore) { return 'unmeasured' }
  if ($NightRun) { return 'night' }
  if (-not (Test-Reach 'github.com:443')) { return 'noreach' }
  return 'open'
}

# 로그인 창을 띄울 답인가 — `Get-GhLoginGo` 의 답 가운데 창을 여는 둘. 앞당겨 띄우는 자리와 「설정 저장소」 칸이 같은 자를 쓴다.
$GhLoginOpens = @('open', 'rescope')
# rescope 로 창을 열 때 사람에게 까닭을 대는 줄 — 로그인이 선 PC 에 창이 뜨는 까닭이다
$GhRescopeWhy = "이 PC 의 gh 로그인 범위가 다른 PC(VDI)와 같아 서로 로그인을 끊습니다 — 이 PC 의 범위($GhLoginScopes)로 다시 로그인합니다"
# rescope 창에서 새 로그인이 안 섰을 때의 줄 — 기존 자격은 살아 있어 이번 설치는 그것으로 가고, 다음 설치가 창을 다시 연다
$GhRescopeMissed = "! gh 로그인 범위를 바꾸지 못함 — 지금 로그인을 그대로 쓰고, 다음 설치에서 다시 엽니다"

# `gh auth login` 을 숨은 cmd 자식으로 띄운다 — 코드 창(`Show-GhLoginWindow`)이 `$OutFile` 과 `$OutFile.err` 에서 코드를 읽는다.
# ⚠ **gh 는 「Enter 를 누르면 브라우저를 연다」고 묻고 기다린다** — 콘솔이 없는 자식이라 `echo.` 로 빈 줄 하나를 넣어 준다(안 넣으면
#   영영 선다). gh 는 코드를 오류 스트림에 찍으므로 두 스트림을 파일 둘로 받는다(한 파일로 합치는 꼴은 뽑기 검사가 막는다 —
#   파워셸 파일 안의 `2>&1` 은 네이티브 stderr 를 오류로 둔갑시킨다).
function Start-GhLoginProcess([string]$OutFile) {
  $ghExe = (Get-Command gh -ErrorAction Stop).Source
  $cmdArgs = '/d /s /c "echo.| "' + $ghExe + '" auth login --hostname github.com --git-protocol https --scopes ' + $GhLoginScopes + ' --web > "' + $OutFile + '" 2> "' + $OutFile + '.err""'
  $p = Start-Process -FilePath (Join-Path $env:SystemRoot 'System32\cmd.exe') -ArgumentList $cmdArgs -WindowStyle Hidden -PassThru
  # 손잡이를 지금 쥔다 — 쥐고 있는 동안 이 PID 는 남에게 안 간다(`Stop-GhLoginProcess` 가 끝남을 믿고 나무를 따라갈 자리)
  $null = $p.Handle
  $p
}

# 로그인이 띄우는 것 가운데 거둘 이름 — 앞당긴 자식(powershell) · cmd · gh · 그 콘솔 호스트(창이 재려고 띄운 gh 와 그 껍데기도 든다)
$GhLoginKillNames = @('powershell.exe', 'cmd.exe', 'gh.exe', 'conhost.exe')

# 안 선 로그인을 거둔다 — 뿌리와, 그 아래 `$GhLoginKillNames` 에 든 이름만 나무를 따라 끈다. 목록을 못 읽으면 뿌리만 끈다.
# ⚠ **브라우저는 안 끈다.** 창(코드가 오면 연다)과 gh(`--web`)가 브라우저를 띄우고, 브라우저가 안 떠 있던 PC 에서는 그 브라우저가
#   이 나무 안에서 선다. 나무째 끄면 사람이 쓰던 브라우저 창까지 닫힌다. 이름 목록 밖의 것은 끄지도 그 아래로 내려가지도 않는다.
#   자손은 부모보다 늦게 선 것만 잇고, 뿌리를 먼저 끄고, 자손은 끄기 직전에 시작 시각을 다시 본다 — `Stop-ProbeTree` 와 같은 까닭이다.
#   끝난 뿌리는 나무를 안 따라간다 — 그 PID 는 이미 남의 것일 수 있다. cmd 는 gh 가 끝나야 끝나고(`cmd /c` 의 파이프), 앞당긴 자식은
#   제 로그인을 거두고 끝나므로 끝난 뿌리 아래 거둘 것이 없다. 뿌리는 손잡이를 쥔 Process 로 받는다(`Start-GhLoginProcess` ·
#   `Start-GhLoginChild`) — 쥔 동안은 `HasExited` 가 참이고 PID 가 안 간다.
function Stop-GhLoginProcess([System.Diagnostics.Process]$Proc) {
  if (-not $Proc) { return }
  try { if ($Proc.HasExited) { return } } catch { return }
  $tree = New-Object System.Collections.ArrayList
  try {
    $all = @(Get-CimInstance Win32_Process -Property ProcessId, ParentProcessId, CreationDate, Name -OperationTimeoutSec 10 -ErrorAction Stop)
    $kids = @{}
    foreach ($x in $all) {
      $pp = [int]$x.ParentProcessId
      if (-not $kids.ContainsKey($pp)) { $kids[$pp] = New-Object System.Collections.ArrayList }
      [void]$kids[$pp].Add($x)
    }
    $todo = New-Object System.Collections.Queue
    $root = @($all | Where-Object { [int]$_.ProcessId -eq $Proc.Id }) | Select-Object -First 1
    if ($root) { $todo.Enqueue($root) }
    while ($todo.Count) {
      $n = $todo.Dequeue()
      if (-not $kids.ContainsKey([int]$n.ProcessId)) { continue }
      foreach ($c in $kids[[int]$n.ProcessId]) {
        if ($c.ProcessId -ne $n.ProcessId -and $c.CreationDate -ge $n.CreationDate -and
            $GhLoginKillNames -contains "$($c.Name)".ToLowerInvariant() -and -not $tree.Contains($c)) {
          [void]$tree.Add($c); $todo.Enqueue($c)
        }
      }
    }
  } catch { }
  try { if (-not $Proc.HasExited) { $Proc.Kill() } } catch { }
  foreach ($c in $tree) {
    $h = $null
    try {
      $h = Get-Process -Id ([int]$c.ProcessId) -ErrorAction Stop
      if ([Math]::Abs(($h.StartTime - $c.CreationDate).TotalMilliseconds) -lt 1) { $h.Kill() }
    } catch { } finally { if ($h) { $h.Dispose() } }
  }
}

# 자식 쪽 — 이 몸통이 `-GhLoginOnly` 로 떴을 때 하는 일의 전부다. 창 하나를 띄우고 답 한 줄을 결과 파일에 적는다:
#   `ok`(창 안에서 섰다) · `no`(시간이 다 갔거나 [건너뛰기]) · `err <까닭>`(창을 못 세웠다 — 부모가 제 자리에서 다시 띄운다).
# ⚠ **답을 다 쓴 뒤 이름을 옮긴다** — 부모는 파일이 있으면 답이 다 섰다고 읽는다. 반쯤 쓴 파일을 읽지 않게 한다.
#   `gh auth setup-git` 은 부모가 한다 — 자격을 맡기는 일은 저장소를 받는 자리 바로 앞이 제자리다.
function Invoke-GhLoginChild([string]$ResultFile) {
  $said  = 'err 이유를 기록하지 못함'
  $gl    = [IO.Path]::GetTempFileName()
  $login = $null
  try {
    # 부모는 창을 열 답(`$GhLoginOpens`)일 때만 이 자식을 띄우므로, 이미 서 있으면 rescope 다
    $rescope = [bool](Test-GhLoggedIn)
    $login = Start-GhLoginProcess $gl
    # 창의 한도는 부모가 이 자식을 띄운 때부터 센다 — 부모가 그때부터 UTC 로 재어 거두므로(`Start-GhLoginChild` 의 `Deadline`),
    #   라이브러리를 읽느라 늦게 선 몫만큼 창이 짧아져야 둘이 같은 끝을 본다
    # 두 시각을 다 UTC 로 견준다 — 지역 시각은 서머타임 · 시간대가 바뀌면 그 차만큼 어긋난다
    $age   = [int]([DateTime]::UtcNow - (Get-Process -Id $PID).StartTime.ToUniversalTime()).TotalSeconds
    $said  = if (Show-GhLoginWindow $gl $login ([Math]::Max(1, $GhLoginWait - $age)) -Raised -Rescope:$rescope) { 'ok' } else { 'no' }
  } catch {
    $said = 'err ' + (Say-Why $_)
  } finally {
    if ($said -ne 'ok') { Stop-GhLoginProcess $login }
    Remove-Item -LiteralPath $gl, "$gl.err" -ErrorAction SilentlyContinue
  }
  [IO.File]::WriteAllText("$ResultFile.tmp", $said, (New-Object Text.UTF8Encoding($false)))
  Move-Item -LiteralPath "$ResultFile.tmp" -Destination $ResultFile -Force
}

# 부모 쪽 — 이 몸통(`$Engine` · 부르는 쪽이 제 파일 경로를 넘긴다)을 `-GhLoginOnly <결과 파일>` 로 숨겨 띄운다. 내는 것 —
#   @{ Proc; Result; Deadline; Why } — `Deadline` 은 UTC 다(자식이 제 나이를 UTC 로 재는 것과 같은 자). 못 띄웠으면 `Proc` 이 비고 `Why` 가
#   까닭을 든다.
# ⚠ **손잡이를 하나도 안 물려준다**(`CreateProcess` 의 상속 끔 · 표준 손잡이 셋은 비움). 물려주면 이 설치의 출력 파이프를 자식이
#   제 수명 동안 쥐어, 이 설치가 끝나도 읽는 쪽(자동 실행의 `… | ForEach-Object` · 화면 껍데기)이 끝을 못 받고 자식이 끝날 때까지 선다.
#   그래서 자식의 글자는 자식 파워셸이 스스로 결과 파일 곁의 `.log` 에 쓴다(`*>`) — 답이 안 섰을 때 까닭으로 편다.
# ⚠ **콘솔 없이 띄운다**(`CREATE_NO_WINDOW`) — 숨김 창(`-WindowStyle Hidden`)은 Windows Terminal 이 기본 터미널인 PC 에서 번쩍 뜬다.
function Start-GhLoginChild([string]$Engine) {
  $result = Join-Path ([IO.Path]::GetTempPath()) ('paisetup-gh-login-' + [guid]::NewGuid().ToString('N') + '.txt')
  try {
    if (-not ('PAISetupGh.Spawn' -as [type])) {
      Add-Type -Namespace PAISetupGh -Name Spawn -MemberDefinition @'
[System.Runtime.InteropServices.StructLayout(System.Runtime.InteropServices.LayoutKind.Sequential, CharSet = System.Runtime.InteropServices.CharSet.Unicode)]
public struct SI { public int cb; public string r; public string d; public string t; public int x; public int y; public int xs; public int ys; public int xc; public int yc; public int fa; public int flags; public short show; public short r2; public System.IntPtr r3; public System.IntPtr i; public System.IntPtr o; public System.IntPtr e; }
[System.Runtime.InteropServices.StructLayout(System.Runtime.InteropServices.LayoutKind.Sequential)]
public struct PI { public System.IntPtr hp; public System.IntPtr ht; public int pid; public int tid; }
[System.Runtime.InteropServices.DllImport("kernel32.dll", SetLastError = true, CharSet = System.Runtime.InteropServices.CharSet.Unicode)]
static extern bool CreateProcess(string app, System.Text.StringBuilder cmd, System.IntPtr pa, System.IntPtr ta, bool inherit, uint flags, System.IntPtr env, string dir, ref SI si, out PI pi);
[System.Runtime.InteropServices.DllImport("kernel32.dll")] public static extern bool CloseHandle(System.IntPtr h);
// 손잡이를 안 물려주고(상속 끔 · STARTF_USESTDHANDLES 에 빈 손잡이 셋) 콘솔 없이(CREATE_NO_WINDOW) 띄운다. 내는 것 — 프로세스 손잡이(부르는 쪽이 닫는다). 못 띄우면 던진다.
public static System.IntPtr StartBare(string app, string cmd, out int pid) {
  SI si = new SI(); si.cb = System.Runtime.InteropServices.Marshal.SizeOf(si); si.flags = 0x100;
  PI pi;
  if (!CreateProcess(app, new System.Text.StringBuilder(cmd), System.IntPtr.Zero, System.IntPtr.Zero, false, 0x08000000, System.IntPtr.Zero, null, ref si, out pi))
    throw new System.ComponentModel.Win32Exception(System.Runtime.InteropServices.Marshal.GetLastWin32Error());
  CloseHandle(pi.ht); pid = pi.pid; return pi.hp;
}
'@
    }
    $ps  = Join-Path $env:SystemRoot 'System32\WindowsPowerShell\v1.0\powershell.exe'
    # 파워셸은 ' 말고도 U+2018 ~ U+201B 를 작은따옴표로 읽는다 — 겹치기는 파워셸 자신의 손에 맡긴다
    $q   = { param($t) "'" + [Management.Automation.Language.CodeGeneration]::EscapeSingleQuotedStringContent($t) + "'" }
    # 던진 것(구문 오류 · 잡히지 않은 예외)은 `*>` 를 비켜 나가므로 잡아서 글로 남긴다
    $cmd = '"' + $ps + '" -NoProfile -ExecutionPolicy Bypass -Command "& { try { & ' + (& $q $Engine) + ' -GhLoginOnly ' + (& $q $result) +
           ' } catch { $_.ToString() } } *> ' + (& $q "$result.log") + '"'
    $childPid = 0
    $hp = [PAISetupGh.Spawn]::StartBare($ps, $cmd, [ref]$childPid)
    # 손잡이를 쥔 채 Process 를 잡는다 — 그 사이 끝나 PID 가 남에게 가는 틈이 없다
    try { $p = [Diagnostics.Process]::GetProcessById($childPid); $null = $p.Handle }
    finally { $null = [PAISetupGh.Spawn]::CloseHandle($hp) }
    return @{ Proc = $p; Result = $result; Why = ''; Deadline = [DateTime]::UtcNow.AddSeconds($GhLoginWait + $GhLoginGrace) }
  } catch {
    return @{ Proc = $null; Why = (Say-Why $_) }
  }
}

# 앞당겨 띄운 자식의 답을 받는다 — 남은 시간(`Deadline` 까지)만 기다리고, 넘기면 거둔다(`-Now` 면 안 기다리고 바로). 내는 것 —
#   @{ Said; Err }: `Said` 는 자식이 적은 답(`ok` · `no` · `err …`), 거뒀으면 `late`, 답 없이 끝났으면 빈 글자. `Err` 는 자식이
#   제 `.log` 에 낸 첫 줄(답이 안 섰을 때의 까닭 — 파워셸 오류 기록은 첫 줄이 말이다). 결과 파일과 곁 파일은 지운다.
function Wait-GhLoginChild($C, [switch]$Now) {
  $said = ''
  if (-not $C.Proc.HasExited) {
    $left = if ($Now) { 0 } else { [int][Math]::Ceiling(($C.Deadline - [DateTime]::UtcNow).TotalSeconds) }
    if ($left -gt 0) {
      Say-Busy 'GitHub 로그인 창' 'wait' @('앞서 연 창', "남은 시간 최대 ${left}초")
      $null = $C.Proc.WaitForExit($left * 1000)
    }
    if (-not $C.Proc.HasExited) {
      Stop-GhLoginProcess $C.Proc; $said = 'late'
      # 끝이 와야 자식이 쥔 `.log` 가 풀려 아래에서 지워진다
      $null = $C.Proc.WaitForExit(5000)
    }
  }
  if (Test-Path -LiteralPath $C.Result) {
    $said = ([string](Get-Content -LiteralPath $C.Result -Raw -Encoding UTF8 -ErrorAction SilentlyContinue)).Trim()
  }
  # `*>` 가 쓴 파일이라 BOM 이 인코딩을 댄다 — 읽는 쪽이 인코딩을 박지 않는다
  $err = @(Get-Content -LiteralPath "$($C.Result).log" -ErrorAction SilentlyContinue | Where-Object { "$_".Trim() }) | Select-Object -First 1
  Remove-Item -LiteralPath $C.Result, "$($C.Result).tmp", "$($C.Result).log" -ErrorAction SilentlyContinue
  return @{ Said = $said; Err = "$err".Trim() }
}

#endregion 도구별 · gh
