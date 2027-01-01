# 끝까지 되지 않은 설치나 처음 셋팅을 이 PC 에서 도는 AI 에게 맡긴다 — 설치 창 · 자동 업데이트 진행 창 · 콘솔이 같이 쓴다.
#
#   부르는 꼴
#     ask-ai.ps1                                  도는 AI 를 찾아 맡길지 묻고, 이 콘솔에서 연다
#     ask-ai.ps1 -Find [-Prefer claude,codex]     맡길 AI 하나를 찾아 한 줄로 낸다 — 바로 되면 `ai|열쇠|이름|까닭|권함` · 로그인만 남았으면
#                                                 `signin|…` · 없으면 `none|…` · 오래 걸려 다 못 봤으면 `late|…`. 까닭은 회사 API 를 못 쓴
#                                                 까닭의 열쇠(`Get-KeyWhyWord`)이고, 권함은 안 고른 `copilot` 을 권할 판에만 찬다
#     ask-ai.ps1 -Run <열쇠> [-SignIn] [-Log <기록>] 그 AI 를 첫 말과 함께 이 콘솔에서 연다 · `-SignIn` 이면 로그인부터 한다
#     ask-ai.ps1 -Run <열쇠> [-SignIn] -Setup [-Log <기록>]  그 AI 의 앱(VS Code · Copilot 앱)에 처음 셋팅(일일 보고 · 나의 Teams 에이전트)의 대화를
#                                                 연다 · 앱에 못 열면 이 콘솔에서 연다. 기록을 주면 설치가 안 된 부분은 콘솔 창에서 따로 맡긴다
#     ask-ai.ps1 -Mail <글 파일> [-Open]           제작자에게 보낼 메일을 보인다 · `-Open` 이면 메일 쓰는 창까지 연다
#     ask-ai.ps1 -Issue <글 파일> [-Open]          공개 이슈로 나갈 글을 가려서 보인다 · `-Open` 이면 등록하는 페이지까지 연다
#   글 파일은 UTF-8 이고 첫 줄이 제목, 나머지가 본문이다.
#   종료 값 — 0 됐다 · 1 못 했다(까닭을 찍는다).
#
# AI 가 무엇을 하고 무엇을 안 하나는 곁의 `ask-ai.md` 한 장이 든다 — 첫 말은 그 파일과 기록의 자리만 댄다. 어느 문으로 들어와도 같은 글을 읽는다.
# ⚠ **여기서는 아무것도 안 보낸다** — 메일 창 · 이슈 페이지를 채워 열 뿐이고, 보내기와 등록은 사람이 누른다.
[CmdletBinding(PositionalBinding = $false)]
param([switch]$Find, [string]$Run, [switch]$SignIn, [switch]$Setup, [string]$Log, [string]$Prefer, [string]$Mail, [string]$Issue, [switch]$Open)

$ErrorActionPreference = 'Stop'
# 첫 일이다 — PowerShell 7 터미널에서 띄운 판도 5.1 의 모듈로 돌게 한다(까닭은 그 파일)
. "$PSScriptRoot/../lib/own-shell.ps1"
Use-OwnShell $PSCommandPath $PSBoundParameters; if ($PSEdition -eq 'Core') { exit $LASTEXITCODE }
$OutputEncoding = [Text.Encoding]::UTF8
try { [Console]::OutputEncoding = [Text.Encoding]::UTF8 } catch { }

$AskDir     = $PSScriptRoot
$KitRoot    = Split-Path -Parent (Split-Path -Parent $AskDir)
$RecordRoot = Join-Path $env:LOCALAPPDATA 'Claude Code Setup'
$LogDir     = Join-Path $RecordRoot 'logs'
$FirstDay   = Join-Path $KitRoot 'kit\skills\company-work\scripts\first_day.py'   # 처음 셋팅의 대화를 앱에 여는 손 — 방금 깐 판과 같은 사본이다
$OpenAppCap = 120   # 그 손을 기다리는 울타리(초) — 손이 창이 서기를 기다리는 천장보다 길다. 넘겨서 거두면 그 손이 띄운 앱까지 꺼진다

#region 몸통에서 빌리는 손 — 재는 규칙을 여기 또 적지 않는다
# 울타리 두른 부름 · 게이트웨이에 키 묻기 · Claude 로그인 묻기 · 주소 가리기는 함수만 든 조각이라 통째로 싣는다.
. (Join-Path $AskDir 'ask-hands.ps1')
foreach ($lib in 'lib/process.ps1', 'lib/local-proxy.ps1', 'lib/claude.ps1', 'lib/open-apps.ps1', 'ui/hide-address.ps1') { . (Join-Path $KitRoot "install/$lib") }
# `Import-Part <파일> <이름…>` → 그 파일의 함수 · 맨 위 값의 글. 맨 위에 할 일이 있는 파일(몸통 · gh)에서는 이름으로 떼어 싣는다.
function Import-Part([string]$File, [string[]]$Names) {
  $ast = [Management.Automation.Language.Parser]::ParseFile((Join-Path $KitRoot $File), [ref]$null, [ref]$null)
  $hit = foreach ($s in $ast.EndBlock.Statements) {
    if ($s -is [Management.Automation.Language.FunctionDefinitionAst] -and $Names -contains $s.Name) { $s.Extent.Text }
    elseif ($s -is [Management.Automation.Language.AssignmentStatementAst] -and $Names -contains $s.Left.Extent.Text) { $s.Extent.Text }
  }
  [scriptblock]::Create($hit -join "`n")
}
. (Import-Part 'install.ps1' 'Read-Directive', 'Read-EnvFile', 'Test-Reach', 'Measure-Site', '$ModelPicker')
. (Import-Part 'install/tables.ps1' '$Products')
. (Import-Part 'install/lib/packages.ps1' 'Test-ProductHere')
. (Import-Part 'install/lib/gh.ps1' '$GhEnvTokens', '$CopilotAuthTokenNames', '$CopilotLoginRecordHeader', 'Test-CopilotLoginSupported', 'Get-CopilotLoginRecord', 'Write-CopilotLoginRecord')
#endregion

#region 맡길 AI — 사람이 고른 것에서, 지금 재서 안다
# `Update-SessionEnv` — 환경변수를 레지스트리의 지금 값으로 맞춘다. 설치 창은 설치 앞에 떠서 방금 심은 키 · PATH 를 모르고, 걷어낸 뒤에는
#   걷힌 회사 연결을 아직 든다. 회사 연결 이름은 레지스트리에 없으면 비운다. 내는 것 없음.
function Update-SessionEnv {
  $path = @()
  foreach ($scope in 'User', 'Machine') {
    $vars = [Environment]::GetEnvironmentVariables($scope)
    foreach ($n in $vars.Keys) {
      if ($n -ieq 'Path') { $path += "$($vars[$n])" -split ';' }
      elseif ($scope -eq 'User') { Set-Item -LiteralPath "env:$n" -Value $vars[$n] }
    }
  }
  foreach ($n in 'ANTHROPIC_BASE_URL', 'ANTHROPIC_AUTH_TOKEN', 'OPENAI_API_KEY', 'GEMINI_API_KEY', 'GOOGLE_GEMINI_BASE_URL') {
    if (-not ([Environment]::GetEnvironmentVariable($n, 'User') -or [Environment]::GetEnvironmentVariable($n, 'Machine'))) { Remove-Item -LiteralPath "env:$n" -ErrorAction SilentlyContinue }
  }
  # npm 의 전역 자리는 도중에 멈춘 설치가 아직 PATH 에 못 심었을 수 있다
  $env:Path = (@($path + (Join-Path $env:APPDATA 'npm') + ($env:Path -split ';')) | Where-Object { $_ } | Select-Object -Unique) -join ';'
}
# `Test-SignedIn <CLI> <묻는 인자>` → 제 계정으로 로그인돼 있나. 「API 키로 로그인됨」이면 던진다 — 그 키가 받아들여지는지는 안 잰 것이라 된다고도,
#   로그인하라고도 못 한다(로그인하면 그 사람의 키 로그인을 덮는다). 넘김은 `$script:ProbeTimedOut` 에 남는다.
function Test-SignedIn([string]$Cmd, [string[]]$Ask) {
  $log = [IO.Path]::GetTempFileName()
  try {
    $rc = Invoke-LoggedCapped $Cmd $Ask $log $ProbeCap -Quiet
    if ($rc -eq -2) { Add-ProbeOverflow "$Cmd $Ask" $ProbeCap }
    if ((Get-Content -LiteralPath $log, "$log.err" -ErrorAction SilentlyContinue | Out-String) -match 'API key') { throw "$Cmd — 제 API 키로 로그인돼 있음" }
    $rc -eq 0
  } finally { Remove-Item -LiteralPath $log, "$log.err" -ErrorAction SilentlyContinue }
}
# `Get-*Link` → 그 도구에 걸린 회사 연결 `@{ Base; Token }` · 안 걸렸으면 `$null`(제 계정으로 붙는다).
function Get-ClaudeLink {
  $file = Join-Path $env:USERPROFILE '.claude\settings.json'
  $kept = try { ([IO.File]::ReadAllText($file, [Text.Encoding]::UTF8) | ConvertFrom-Json).env } catch { $null }
  # 홈 설정의 `env` 가 환경변수를 덮는다 — Claude Code 가 읽는 차례다
  $base, $token, $key = foreach ($n in 'ANTHROPIC_BASE_URL', 'ANTHROPIC_AUTH_TOKEN', 'ANTHROPIC_API_KEY') { if ($kept.$n) { $kept.$n } else { [string][Environment]::GetEnvironmentVariable($n) } }
  # 회사 안내서를 보고 손으로 연결한 PC 는 키를 `ANTHROPIC_API_KEY` 에 둔다 — 둘 다 있으면 Claude Code 처럼 앞엣것을 쓴다
  if ($base) { @{ Base = $base; Token = $(if ($token) { $token } else { $key }) } }
}
function Get-CodexLink {
  $home_ = if ($env:CODEX_HOME) { $env:CODEX_HOME } else { Join-Path $env:USERPROFILE '.codex' }
  $toml = try { [IO.File]::ReadAllText((Join-Path $home_ 'config.toml'), [Text.Encoding]::UTF8) } catch { '' }
  $top = ($toml -split '(?m)^\s*\[', 2)[0]
  if ($top -match '(?m)^\s*model_provider\s*=\s*"([^"]+)"' -and
      $toml -match ('(?ms)^\s*\[model_providers\."?' + [regex]::Escape($Matches[1]) + '"?\](.*?)(?=^\s*\[|\z)')) {
    $table = $Matches[1]
    $base = if ($table -match '(?m)^\s*base_url\s*=\s*"([^"]+)"') { $Matches[1] }
    $name = if ($table -match '(?m)^\s*env_key\s*=\s*"([^"]+)"') { $Matches[1] }
    if ($base -and $name) { @{ Base = $base; Token = [Environment]::GetEnvironmentVariable($name) } }
  }
}
function Get-AgyLink { if ($env:GEMINI_API_KEY -and $env:GOOGLE_GEMINI_BASE_URL) { @{ Base = $env:GOOGLE_GEMINI_BASE_URL; Token = $env:GEMINI_API_KEY } } }
# Copilot 은 로그인 상태를 묻는 명령이 없다 — 로그인을 끝까지 지켜본 기록으로 안다(설치와 아래 `Invoke-SignIn` 이 남긴다)
$CopilotRecord = Join-Path $RecordRoot 'copilot-login.ok'
# 첫 말을 받는 꼴(`Say`) — claude · codex 는 자리 인자, 나머지 둘은 `-i`(첫 말을 받고 대화를 잇는다). 첫 말이 늘 `--add-dir` 앞이다 — claude 의 그
#   깃발은 뒤에 오는 낱말을 다 폴더로 읽는다. `LinkArgs` 는 회사 연결로 열 때만 붙는다 — 회사 키로는 소넷으로 연다. `SignIn` 은 제 계정으로
#   로그인하는 명령, `Drop` 은 이 콘솔에서 빼고 여는 환경변수다 — Copilot 은 저장한 로그인보다 그 토큰들을 먼저 써서, 다른 일에 둔 GitHub
#   토큰이 있으면 로그인이 안 먹는다.
# 줄의 차례가 맡기는 차례다 — 회사 키를 쓰는 도구가 앞이고 Copilot 이 끝이다.
# `Get-SonnetArgs <연결>` — 하이픈 이름은 로컬 프록시만 게이트웨이의 이름으로 바꿔 준다. 게이트웨이에 바로 붙은 PC 는 게이트웨이의 이름으로 연다.
#   사외에 남은 연결은 그 서버가 어떤 이름을 아는지 몰라, 그 사람이 정해 둔 모델 그대로 연다.
function Get-SonnetArgs($Link) {
  if ((Get-Site) -ne 'inside') { return }
  '--model'
  if ($Link.Base -match '^https?://(127\.0\.0\.1|localhost)[:/]') { @($ModelPicker | Where-Object { $_.model -match 'sonnet' })[0].model } else { Get-GatewayModel $ModelPicker 'sonnet' }
}
$Ais = @(
  @{ Key = 'claude';      Label = 'Claude';      Cmd = 'claude';  Link = ${function:Get-ClaudeLink}; SignedIn = { Test-ClaudeLoggedIn };                 Say = @();     AddDir = $true
     LinkArgs = ${function:Get-SonnetArgs}; SignIn = 'auth', 'login'; Drop = @() }
  @{ Key = 'codex';       Label = 'Codex';       Cmd = 'codex';   Link = ${function:Get-CodexLink};  SignedIn = { Test-SignedIn 'codex' 'login', 'status' };  Say = @();     AddDir = $false
     LinkArgs = {}; SignIn = @('login'); Drop = @() }
  @{ Key = 'antigravity'; Label = 'Antigravity'; Cmd = 'agy';     Link = ${function:Get-AgyLink};    SignedIn = { Test-SignedIn 'agy' 'login', '--status' };  Say = @('-i'); AddDir = $true
     LinkArgs = {}; SignIn = @('login'); Drop = @() }
  @{ Key = 'copilot';     Label = 'Copilot';     Cmd = 'copilot'; Link = {};                         SignedIn = { (Get-CopilotLoginRecord $CopilotRecord).State -eq 'ok' }; Say = @('-i'); AddDir = $true
     LinkArgs = {}; SignIn = 'login', '--web-flow', '--host', 'https://github.com'; Drop = $CopilotAuthTokenNames }
)
# `Get-AiState <AI>` → `key` 회사 연결이 걸렸다(그 키가 답하나는 `Get-KeyAnswer` 가 안다) · `works` 제 계정으로 로그인돼 있다 · `signin` 도는데 로그인
#   전이다 · 빈 글 안 권한다(안 뜬다 · 제 API 키로 쓴다 · 로그인 명령이 없는 판이다). 답이 늦어 끊은 것도 빈 글이다 — 늦은 것을 「로그인 전」으로 읽지 않는다. 회사 연결이 걸렸으면 로그인을 안 묻는다 —
#   그 연결이 로그인보다 앞서 쓰여, 로그인해도 안 풀린다.
function Get-AiState($Ai) {
  $slow = $script:ProbeTimedOut.Count
  try {
    if (-not (Test-Runs $Ai.Cmd '--version')) { return '' }
    if (& $Ai.Link) { return 'key' }
    if (& $Ai.SignedIn) { return 'works' }
    if ($Ai.Key -eq 'copilot' -and -not (Test-CopilotLoginSupported)) { return '' }
  } catch { return '' }
  if ($script:ProbeTimedOut.Count -gt $slow) { '' } else { 'signin' }
}
# `Start-KeyAnswer <연결>` — 그 키가 답하나 묻기 시작한다. `Get-KeyAnswer <연결>` → 답을 기다려 `works` 나 못 쓰는 까닭(`Get-KeyWhyWord` 의 열쇠).
#   키마다 한 번만 묻는다 — 예산도 회수도 키에 걸린다. 그 주소에 못 붙었거나 5xx 로 바로 답한 판(로컬 프록시가
#   안 떴거나 고장이다)만 다른 주소를 쓰는 도구가 제 주소로 다시 묻는다. 끝까지 답이 없던 키는 또 안 기다린다.
# 사내에서만 모델을 불러 본다 — 밖에서는 회사 키를 쓸 일이 없고, 제 돈으로 쓰는 키에 시험 부름을 안 보낸다(모델 목록으로 키만 본다).
$script:keyAsks = @{}
function Start-KeyAnswer($Link) {
  $held = $script:keyAsks[$Link.Token]; $base = $Link.Base -replace '/v1/?$', ''
  if ($held -and -not ($held.Quick -and $held.Base -ne $base)) { return }
  $new = @{ Base = $base; State = ''; Ask = $null; Quick = $false }
  if ((Get-Site) -eq 'inside') { $new.Ask = Start-KeyAsk $base $Link.Token (Get-KeyAskModel $ModelPicker) }
  else { $new.State = switch (Test-GatewayKey $base $Link.Token) { 200 { 'works' } 401 { 'refused' } 403 { 'refused' } 0 { 'unreachable' } { $_ -ge 500 } { 'silent' } default { 'error' } } }
  $script:keyAsks[$Link.Token] = $new
}
function Get-KeyAnswer($Link) {
  if (-not $Link.Token) { return 'missing' }
  Start-KeyAnswer $Link
  $held = $script:keyAsks[$Link.Token]
  if (-not $held.State) { $got = Read-KeyAsk $held.Ask; $held.State = $got.State; $held.Quick = $got.State -eq 'unreachable' -or ($got.State -eq 'silent' -and $got.Code) }
  $held.State
}
# `Get-Site` → 이 PC 의 지금 자리(`inside` · `outside` · 못 재면 빈 글). 한 번 재고 든다.
function Get-Site {
  if ($null -eq $script:siteNow) { $script:siteNow = [string](Measure-Site (Read-Directive (Join-Path $KitRoot 'install.env') 'site-probe')).Site }
  $script:siteNow
}
# `Get-SignInWay <열쇠>` → 이 자리에서 그 도구가 붙는 길 — `own` 제 계정 · `key` 회사 키 · 빈 글 이 자리에서 안 내놓는 도구.
function Get-SignInWay([string]$Key) {
  $row = $Products | Where-Object { $_.Key -eq $Key }
  $off = (Get-Site) -eq 'outside'
  if (-not (Test-ProductHere $row $off)) { '' } elseif ($off -or -not $row.Gateway) { 'own' } else { 'key' }
}
# `Get-LastPick` → 가장 나중 설치가 고른 도구(쉼표로 이은 글). 도중에 멈춘 판도 적어 두는 기록이 먼저고, 없으면 끝까지 간 판의 기록이다.
function Get-LastPick { foreach ($f in 'last-pick.env', 'choices.env') { $p = (Read-EnvFile (Join-Path $RecordRoot $f))['pick']; if ($p) { return $p } } }
# `Find-Ai [-Not <열쇠>]` → 맡길 AI 하나(위 표의 행에 `NeedSignIn` 칸을 더한 것) · 없으면 `$null`. 사람이 고른 것(`-Prefer` · 없으면
#   `Get-LastPick`)이 먼저고, 차례는 — 고른 것 가운데 바로 되는 것 · 고른 것 가운데 로그인만 남은 것 · 안 고른 것 가운데 바로 되는 것. 사내의 「API 키로
#   쓰기 · Copilot 으로 쓰기」는 고른 도구가 그대로 든다(창의 그 칸이 켜는 것이 그 도구들이다).
# 회사 키의 답을 기다리는 동안 나머지 도구를 재 둔다 — 답이 안 오는 키가 다음 길까지 늦추지 않게.
# 남기는 이름 — `$script:keyWhy` 회사 API 를 못 쓴 까닭의 열쇠 · `$script:tip` 안 고른 Copilot 을 권할 판이면 `copilot` · `$script:findLate` 맡길 것을
#   못 만났는데 안 잰 것이나 답이 늦어 끊은 것이 있다(「없다」가 아니라 「못 봤다」). 1분을 넘기면 남은 것을 안 잰다 — 하나를 재는 데 길면 1분이라
#   창이 기다리는 끝(`Read-AskFind`) 앞에 답이 선다.
function Find-Ai([string]$Not) {
  Update-SessionEnv
  $since = [Diagnostics.Stopwatch]::StartNew(); $script:findLate = $false; $slow = $script:ProbeTimedOut.Count
  $script:keyWhy = ''; $script:tip = ''
  $want = if ($Prefer) { $Prefer } else { Get-LastPick }
  $want = @("$want" -split '[,\s]+')
  $states = @{}; $signIn = $null
  foreach ($chosen in $true, $false) {
    $round = @($Ais | Where-Object { ($want -contains $_.Key) -eq $chosen -and $_.Key -ne $Not })
    foreach ($ai in $round) {
      if ($since.Elapsed.TotalSeconds -gt 60) { $script:findLate = -not $signIn; return $signIn }
      if (-not $states.ContainsKey($ai.Key)) { $states[$ai.Key] = Get-AiState $ai }
      $row = $ai.Clone(); $row.NeedSignIn = $false
      $why = ''
      if ($states[$ai.Key] -eq 'works') { return $row }
      if ($states[$ai.Key] -eq 'key') {
        $link = & $ai.Link
        if ($link.Token) {
          Start-KeyAnswer $link
          foreach ($other in $round) {
            $ask = $script:keyAsks[$link.Token].Ask
            if (-not $ask.Task -or $ask.Task.IsCompleted) { break }
            if (-not $states.ContainsKey($other.Key)) { $states[$other.Key] = Get-AiState $other }
          }
        }
        $why = Get-KeyAnswer $link
        if ($why -eq 'works') { $script:keyWhy = ''; return $row }
      } elseif ($chosen -and $states[$ai.Key] -eq 'signin') {
        $way = Get-SignInWay $ai.Key
        if ($way -eq 'own' -and -not $signIn) { $row.NeedSignIn = $true; $signIn = $row }
        elseif ($way -eq 'key') { $why = 'missing' }
      }
      # 키가 직접 낸 답(예산 · 거절)이 「못 붙었다 · 못 찾았다」보다 앞선다
      if ($why -and (-not $script:keyWhy -or ($why -in 'budget', 'refused' -and $script:keyWhy -notin 'budget', 'refused'))) { $script:keyWhy = $why }
    }
    if ($signIn) { return $signIn }
  }
  if ($script:keyWhy -and $want -notcontains 'copilot' -and (Get-Site) -eq 'inside') { $script:tip = 'copilot' }
  $script:findLate = $script:ProbeTimedOut.Count -gt $slow
}
#endregion

#region 맡긴다 — 로그인이 남았으면 그것부터 하고, 첫 말을 들려 이 콘솔에서 연다
# 맡길 기록 — 가장 나중 판의 것이고, 없으면 창이 남긴 까닭(`window.log`)이다. 다 없으면 빈 글이다.
function Get-LatestLog {
  $run = Get-LastRunLog $LogDir
  if ($run) { return $run }
  [string](Get-Item -LiteralPath (Join-Path $LogDir 'window.log') -ErrorAction SilentlyContinue).FullName
}
# 첫 말 — 안내와 기록의 자리만 댄다. 명령줄로 건너가는 글이라 짧게 두고 큰따옴표를 안 쓴다.
function Get-FirstWords([string]$Root, [string]$LogPath) {
  "PAISetup 설치가 끝까지 되지 않았습니다. 먼저 $Root\install\ask-ai\ask-ai.md 를 읽고, 거기 적힌 대로 저를 도와주세요." +
    $(if ($LogPath) { " 이번 설치 기록은 $LogPath 입니다." })
}
# `Get-FaultTalk <AI> <기록>` · `Get-SetupTalk` → 그 대화를 여는 데 드는 것 @{ At 여는 폴더; Words 첫 말; More 덧붙일 인자; Say 열기 전에 사람에게 할 말 }.
#   덜 끝난 설치는 기록이 든 폴더에서 연다 — 읽을 것이 다 그 아래에 있다. 처음 셋팅은 사람이 일하는 작업 폴더에서 연다(안 지은 PC 면 사용자 폴더).
function Get-FaultTalk($Ai, [string]$LogPath) {
  $at = if (Test-Path -LiteralPath $RecordRoot) { $RecordRoot } else { $env:USERPROFILE }
  @{ At = $at; Words = Get-FirstWords $KitRoot $LogPath
     More = @(if ($Ai.AddDir -and -not "$KitRoot\".StartsWith("$at\", 'OrdinalIgnoreCase')) { '--add-dir', $KitRoot })
     Say = '고치기 전에 무엇을 할지 먼저 말씀드립니다', '같은 문제가 다른 분께 또 생기지 않게 제작자에게 보낼 글도 써 드립니다. 보시고 좋다고 하신 뒤에만 나갑니다' }
}
function Get-SetupTalk {
  $at = if ($env:PAISETUP_WORK -and (Test-Path -LiteralPath $env:PAISETUP_WORK -PathType Container)) { $env:PAISETUP_WORK } else { $env:USERPROFILE }
  @{ At = $at; Words = '처음 셋팅하자. 스킬 company-work 의 first-day.md 를 읽고 그 차례대로 해 주세요.'; More = @()
     Say = '무엇을 켜 드리는지 먼저 말씀드리고 여쭙습니다', '에이전트를 부르실 이름을 미리 생각해 두시면 됩니다' }
}
# `Remove-Tokens <AI>` — 그 AI 의 저장한 로그인보다 앞서 쓰이는 환경변수를 이 콘솔에서만 뺀다. 사용자 · 기계 범위의 값은 그대로다. 내는 것 없음.
function Remove-Tokens($Ai) { foreach ($n in $Ai.Drop) { Remove-Item -LiteralPath "env:$n" -ErrorAction SilentlyContinue } }
# `Invoke-SignIn <AI>` — 제 계정 로그인을 이 콘솔에서 하고, 됐나를 `$script:signedIn` 에 적는다. 그 사이 이미 로그인돼 있으면 안 묻는다.
# ⚠ **아무것도 안 돌려준다**(`Open-Ai` 의 ⚠ 와 같다). 로그인을 그만두는 Ctrl+C 는 그 CLI 만 끝낸다 — 이 콘솔까지 닫히면 기록을 보낼 곳을 못 말한다.
function Invoke-SignIn($Ai) {
  Remove-Tokens $Ai
  if ((Get-AiState $Ai) -eq 'works') { $script:signedIn = $true; return }
  $who = if ($Ai.Key -eq 'copilot' -and (Get-Site) -eq 'inside') { '회사 계정(EP아이디_PFM)으로 로그인하세요' } else { '쓰시는 계정으로 로그인하세요' }
  Write-Host ''
  Write-Host "  먼저 $($Ai.Label) 에 로그인합니다. 브라우저가 열리면 $who" -ForegroundColor Cyan
  Write-Host '  · 로그인을 마치고 이 창으로 돌아오시면 그대로 이어집니다'
  Write-Host '  · 그만두시려면 이 창에서 Ctrl+C 를 누르세요'
  Write-Host ''
  if (-not ('PAISetupAsk.Break' -as [type])) {
    Add-Type -TypeDefinition 'namespace PAISetupAsk { public static class Break { static void Keep(object s, System.ConsoleCancelEventArgs e) { e.Cancel = true; } public static void Hold() { System.Console.CancelKeyPress += Keep; } public static void Free() { System.Console.CancelKeyPress -= Keep; } } }'
  }
  $argv = $Ai.SignIn
  [PAISetupAsk.Break]::Hold()
  try { & $Ai.Cmd @argv; $rc = $LASTEXITCODE }
  catch { Write-Host "  ! $($Ai.Label) — $($_.Exception.Message)" -ForegroundColor Red; $rc = -1 }
  finally { [PAISetupAsk.Break]::Free() }
  # Copilot 은 로그인 명령의 종료 값이 유일한 답이다 — 설치가 읽는 그 기록을 남긴다. 못 남겨도 로그인은 된 것이다.
  if ($Ai.Key -eq 'copilot') { $script:signedIn = $rc -eq 0; if ($script:signedIn) { try { Write-CopilotLoginRecord $CopilotRecord } catch { } } }
  # 나머지는 다시 물어 가른다 — 로그인은 0 으로 끝났는데 그 물음만 늦어 끊겼으면 로그인된 것으로 본다
  else { $now = Get-AiState $Ai; $script:signedIn = $now -eq 'works' -or ($rc -eq 0 -and -not $now) }
}
# `Open-Ai <AI> <기록>` — 그 AI 와의 대화가 끝날 때까지 안 돌아오고, 열렸나를 `$script:opened` 에 적는다. 어디서
#   무슨 말로 여나는 `Get-FaultTalk` · `Get-SetupTalk` 가 든다.
# ⚠ **아무것도 안 돌려준다** — 이 함수나 이것을 부르는 함수(`Start-Ask`)의 답을 `if` · `=` · 파이프로 받으면 그 AI 의 화면 출력이 콘솔이
#   아니라 그 답으로 들어가, 사람 앞에는 빈 창만 선다.
function Open-Ai($Ai, [string]$LogPath) {
  $link = & $Ai.Link
  $talk = if ($Setup) { Get-SetupTalk } else { Get-FaultTalk $Ai $LogPath }
  Write-Host ''
  Write-Host "  $($Ai.Label) 대화를 엽니다. 이 창에서 이야기하시면 됩니다." -ForegroundColor Cyan
  Write-Host '  · 이 폴더를 믿느냐고 영어로 물으면(trust) Enter 를 누르세요'
  foreach ($s in $talk.Say) { Write-Host "  · $s" }
  if ($link) { Write-Host '  · 한도를 넘었다거나 키가 맞지 않다는 말만 나오면 /exit 를 쳐서 끝내세요. 다른 길을 찾아 드립니다' }
  Write-Host ''
  $argv = @(if ($link) { & $Ai.LinkArgs $link }) + @($Ai.Say) + @($talk.Words) + @($talk.More)
  $took = [Diagnostics.Stopwatch]::StartNew()
  Remove-Tokens $Ai
  Push-Location -LiteralPath $talk.At
  try { & $Ai.Cmd @argv; $rc = $LASTEXITCODE }
  catch { Write-Host "  ! $($Ai.Label) — $($_.Exception.Message)" -ForegroundColor Red; $rc = -1 }
  finally { Pop-Location }
  # 한참 이야기하다 끊은 것은 열린 것이다 — 뜨자마자 진 것만 가른다
  $script:opened = $rc -eq 0 -or $took.Elapsed.TotalSeconds -gt 30
}
# `Wait-FreshVsCode` → VS Code 를 새로 띄울 수 있나. 설치 전부터 떠 있던 VS Code 는 방금 심은 키와 확장을 몰라, 사람이 닫기를 기다린다 — 저장 안 한
#   것이 있을 수 있어 여기서 안 끈다. 닫지 않겠다고 하시면 거짓이다.
function Wait-FreshVsCode {
  $code = Find-VSCode; $run = Get-LastRunLog $LogDir
  if (-not $code -or -not $run) { return $true }
  $since = (Get-Item -LiteralPath $run).CreationTime
  $old = { @(Get-AppProcs $code | Where-Object { $_.StartTime -and $_.StartTime -lt $since }).Count -gt 0 }
  while (& $old) {
    Write-Host ''
    Write-Host '  VS Code 가 설치 전부터 열려 있어 방금 설치한 것을 아직 모릅니다' -ForegroundColor Yellow
    if ((Read-Host '  하시던 것을 저장하고 VS Code 창을 모두 닫은 뒤 Enter 를 누르세요 (n = 닫지 않고 이 창에서 하기)') -match '^\s*(n|ㅜ|아니)') { return $false }
    for ($i = 0; $i -lt 10 -and (& $old); $i++) { Start-Sleep -Milliseconds 500 }   # 창을 닫아도 프로세스는 조금 뒤에 나간다
  }
  $true
}
# `Open-InApp <AI>` → 처음 셋팅의 대화를 그 AI 의 앱에 열었나. 첫 말은 채우기만 한다 — 보내는 것은 사람이다. 못 열었으면 까닭을 찍고 거짓이다.
function Open-InApp($Ai) {
  $app = Get-SetupApp $Ai.Key
  if (-not $app) { return $false }
  if ($app -eq 'VS Code' -and -not (Wait-FreshVsCode)) { return $false }
  Write-Host ''
  Write-Host "  ${app}에 대화를 여는 중입니다…" -ForegroundColor Cyan
  $log = [IO.Path]::GetTempFileName()
  try {
    $rc = Invoke-LoggedCapped 'python' @('-X', 'utf8', '-I', '-B', $FirstDay, '--open', $Ai.Key, '--say', (Get-SetupTalk).Words) $log $OpenAppCap -Quiet
    $said = [string](@(Get-Content -LiteralPath $log -Encoding UTF8 | Where-Object { $_.Trim() }) | Select-Object -Last 1)
  } catch { $rc = -1; $said = $_.Exception.Message }
  finally { Remove-Item -LiteralPath $log, "$log.err" -ErrorAction SilentlyContinue }
  if ($rc -eq 0) { Write-Host "  $said"; return $true }
  Write-Host "  ! ${app}에 열지 못해 이 창에서 엽니다$(if ($said) { " — $said" })" -ForegroundColor Yellow
  $false
}
# AI 없이 하는 길 — 회사 API 를 못 쓴 까닭이 있으면 그것부터 말하고, 기록을 제작자에게 보낸다. 처음 셋팅이면 나중에 잇는 길을 말한다.
function Write-NoAi([string]$LogPath) {
  if ($Setup) {
    Write-Host ''
    Write-Host "  $(if ($script:keyWhy -and -not $LogPath) { "$(Get-KeyWhyWord $script:keyWhy). $(Get-TipWord $script:tip) " })쓰시는 AI 가 답하게 되면 그 대화창에 「처음 셋팅하자」라고 적으세요. 같은 차례로 켭니다"
    if (-not $LogPath) { return }
  }
  $to = Read-Directive (Join-Path $KitRoot 'install.env') 'contact'
  Write-Host ''
  if ($script:keyWhy) { Write-Host "  $(Get-KeyWhyWord $script:keyWhy). $(Get-TipWord $script:tip)" -ForegroundColor Yellow }
  Write-Host "  $(if ($to) { "아래 기록 파일을 $to 로" } else { '아래 기록 파일을 설치 파일을 보내 준 사람에게' }) 보내 주세요. 문제가 풀렸어도 보내 주시면 다음 판에서 고칩니다. 키는 들어 있지 않습니다." -ForegroundColor Yellow
  if ($LogPath) { Write-Host "  $LogPath" }
}
# `Test-KeyStillAnswers <AI>` → 대화가 끝난 뒤 그 AI 의 회사 키가 거절되지 않나(회사 연결이 없으면 참). 한도 안내만 남기고 멈춘 도구도 제 화면은
#   멀쩡히 열어 둬, 얼마나 오래 떠 있었나로는 이야기가 됐는지 모른다. 예산 · 회수만 거짓이다 — 한 번 답이 늦은 것으로 잘 끝난 대화를 실패로
#   말하지 않는다. 거짓이면 까닭을 `$script:keyWhy` 에 적는다.
function Test-KeyStillAnswers($Ai) {
  Update-SessionEnv   # 대화 도중에 키를 갈았을 수 있다
  $link = & $Ai.Link
  if (-not $link) { return $true }
  $script:keyAsks = @{}; $why = Get-KeyAnswer $link
  if ($why -notin 'budget', 'refused') { return $true }
  $script:keyWhy = $why; $false
}
# `Start-Ask <AI> <기록>` — 연다. 못 열었거나 회사 키가 답하지 않은 AI 는 한 번 건너뛰고 다음으로 맡길 것을 권하며, 그것도 없거나 로그인을 못
#   마쳤으면 사람이 할 일을 말한다. 종료 값은 `$script:askRc` 에 적는다(`Open-Ai` 의 ⚠).
#   처음 셋팅은 앱에 먼저 열고, 설치가 안 된 부분까지 맡았으면 그것은 콘솔 창 하나가 따로 든다 — 앱에 열렸으면 이 콘솔, 셋팅이 이 콘솔을 쓰면 새 콘솔이다.
#   이 콘솔에서 할 이야기가 안 남았으면 `$script:inApp` 이 참이다.
function Start-Ask($Ai, [string]$LogPath) {
  if (-not $LogPath -and -not $Setup) { $LogPath = Get-LatestLog }
  $script:askRc = 0; $script:inApp = $false
  foreach ($next in $true, $false) {
    if ($Ai.NeedSignIn) {
      Invoke-SignIn $Ai
      if (-not $script:signedIn) { Write-Host ''; Write-Host "  ! $($Ai.Label) 로그인을 마치지 못해 맡기지 못했습니다" -ForegroundColor Yellow; break }
    }
    if ($Setup -and (Open-InApp $Ai)) {
      if (-not $LogPath) { $script:inApp = $true; return }
      $script:Setup = $false
      $Host.UI.RawUI.WindowTitle = $FaultTitle
      Write-Host '  설치가 안 된 부분은 이 창에서 봅니다'
    } elseif ($Setup -and $LogPath) { Open-AskAi $PSCommandPath $Ai.Key $LogPath; $LogPath = '' }
    Open-Ai $Ai $LogPath
    $answers = Test-KeyStillAnswers $Ai
    if ($script:opened -and $answers) { return }
    Write-Host ''
    Write-Host "  ! $($Ai.Label) — $(if ($answers) { '열지 못했습니다' } else { Get-KeyWhyWord $script:keyWhy })$(if ($next) { '. 다른 길을 찾아봅니다' })" -ForegroundColor Yellow
    $was = $script:keyWhy
    $Ai = if ($next) { Find-Ai -Not $Ai.Key }
    if (-not $script:keyWhy) { $script:keyWhy = $was }
    if (-not $Ai -or -not (Confirm-Ask $Ai)) { break }
  }
  Write-NoAi $LogPath
  $script:askRc = 1
}
function Confirm-Ask($Ai) { (Read-Host "  $($Ai.Label) 에$(if ($Ai.NeedSignIn) { ' 로그인하고' } else { '게' }) 맡길까요? (Enter = 네 · n = 아니요)") -notmatch '^\s*(n|ㅜ|아니)' }
#endregion

#region 내보낸다 — 가리고, 보이고, 쓰는 창을 연다
# `Hide-Secret <글>` → 키를 가린 글. 이 PC 에 심긴 키의 값 그대로와, 키처럼 생긴 글자를 본다.
function Hide-Secret([string]$Text) {
  foreach ($n in 'ANTHROPIC_AUTH_TOKEN', 'ANTHROPIC_API_KEY', 'OPENAI_API_KEY', 'GEMINI_API_KEY', 'GH_TOKEN', 'GITHUB_TOKEN', 'COPILOT_GITHUB_TOKEN') {
    foreach ($scope in 'Process', 'User', 'Machine') {
      $v = [Environment]::GetEnvironmentVariable($n, $scope)
      if ("$v".Length -ge 8) { $Text = $Text.Replace($v, '〈키〉') }
    }
  }
  [regex]::Replace($Text, '(?i)\b(sk-[\w-]{8,}|gh[pousr]_\w{16,}|github_pat_\w{16,}|bearer\s+[\w.~+/=-]{8,}|[0-9a-f]{8}(-[0-9a-f]{4}){3}-[0-9a-f]{12}|[0-9a-f]{32,})', '〈키〉')
}
# `Hide-Private <글>` → 공개된 자리에 낼 글. 키에 더해 메일 · 주소 · 회사 도메인 · 공유 폴더 · 사람의 폴더 · 이 PC 와 계정의 이름을 가린다.
#   글자의 꼴과 이 PC 의 이름으로 가리므로 사람 이름 · 부서 이름은 못 가린다 — 그것은 글을 쓰는 AI 와 보는 사람의 몫이다.
function Hide-Private([string]$Text) {
  $kitEnv = Join-Path $KitRoot 'install.env'
  $Text = Hide-Secret $Text
  $Text = [regex]::Replace($Text, '[\w.+-]+@[\w-]+(\.[\w-]+)+', '〈메일〉')
  $Text = [regex]::Replace($Text, '(?i)[a-z]:([\\/]+)users\1[^\\/:*?"<>|\r\n]+', '~')
  # 공유 폴더 — 칸 이름의 빈칸은 뒤에 `\` 가 또 오거나 확장자로 끝날 때만 이름으로 본다(문장의 빈칸에서 멈춘다). 겹쳐 적힌 `\\\\` · `\\?\UNC\` ·
  #   `//서버/공유` 도 같은 것이다. 사람의 폴더를 먼저 가려야 한 줄에 함께 있을 때 드라이브 글자가 안 먹힌다.
  $seg = '[^\\/:*?"<>|~\r\n]'
  $Text = [regex]::Replace($Text, "(?i)(?<![:\w/\\])(?:\\{2,}(?:[?.]\\+UNC\\+|(?![?.]\\))|//)[\w.$-]+[\\/]+(?:$seg+[\\/]+)*(?:$seg*?\.[a-z0-9]{1,5}(?![a-z0-9])|[^\s\\/:*?`"<>|~]*)", '〈공유 폴더〉')
  $Text = Hide-Address $Text
  $domains = @("$(Read-Directive $kitEnv 'contact')" -replace '^.*@') + @("$(Read-Directive $kitEnv 'site-probe')" -replace ':\d+$' -replace '^.*?([\w-]+\.[\w-]+)$', '$1') + $env:USERDNSDOMAIN
  foreach ($d in $domains | Where-Object { $_ }) { $Text = [regex]::Replace($Text, "(?i)[\w.-]*$([regex]::Escape($d))", '〈주소〉') }
  $Text = [regex]::Replace($Text, '(?<![\d.])(\d{1,3}\.){3}\d{1,3}(?![\d.])', '〈주소〉')
  $repo = "$((Read-EnvFile (Join-Path $RecordRoot 'choices.env'))['config-repo'])" -split '[/\s]+' | Where-Object { $_ -match '^[\w.-]{3,}$' -and $_ -notmatch '^(www\.)?github\.com$' }
  foreach ($w in @($env:USERNAME, $env:COMPUTERNAME, $env:USERDOMAIN) + $repo | Where-Object { "$_".Length -ge 3 }) {
    $Text = [regex]::Replace($Text, "(?i)(?<![A-Za-z0-9])$([regex]::Escape($w))(?![A-Za-z0-9])", '〈이름〉')
  }
  $Text
}
# `Read-Letter <글 파일>` → @{ Title; Body }. 없거나 비었으면 던진다.
function Read-Letter([string]$Path) {
  $title, $body = ([IO.File]::ReadAllText((Resolve-Path -LiteralPath $Path).ProviderPath, [Text.Encoding]::UTF8)).Trim() -split '\r?\n', 2
  if (-not $title -or -not "$body".Trim()) { throw "글 파일에 제목(첫 줄)과 본문이 다 있어야 합니다 — $Path" }
  @{ Title = ($title -replace '^#+\s*').Trim(); Body = $body.Trim() }
}
# `Set-Copied <글>` → 붙여 넣을 수 있게 복사해 뒀나
function Get-KitVersion { $v = try { [IO.File]::ReadAllText((Join-Path $KitRoot 'VERSION')).Trim() } catch { '' }; if ($v) { $v } else { '판 모름' } }
# `Get-RunFacts` → 리포트 끝에 늘 붙는 사실 한 묶음 — 설치 프로그램과 윈도우의 판 · 자리 · 고른 도구. 못 읽은 것은 모른다고 적는다.
function Get-RunFacts {
  $os = Get-ItemProperty 'HKLM:\SOFTWARE\Microsoft\Windows NT\CurrentVersion' -ErrorAction SilentlyContinue
  $log = if ($Log) { $Log } else { Get-LatestLog }
  $site = if ($log) { Select-String -LiteralPath $log -Pattern '네트워크 환경 = (사내|사외)' -Encoding UTF8 -ErrorAction SilentlyContinue | Select-Object -Last 1 }
  $pick = Get-LastPick
  "설치 프로그램 $(Get-KitVersion) · Windows $(if ([int]$os.CurrentBuildNumber -ge 22000) { 11 } else { 10 }) $($os.EditionID) $($os.CurrentBuildNumber).$($os.UBR) · $(if ($site) { $site.Matches[0].Groups[1].Value } else { '사내외 모름' }) · 고른 도구 $(if ($pick) { $pick } else { '모름' })"
}
function Set-Copied([string]$Text) { try { Set-Clipboard -Value $Text; $true } catch { $false } }
# 채운 글을 주소에 실어 연다. 길이가 `$Max` 를 넘으면 본문은 비우고 붙여 넣으라고 한다 — 본문은 늘 복사해 둔다.
function Get-FilledUrl([string]$Head, [string]$TitleName, $Letter, [int]$Max) {
  $url = $Head + $TitleName + '=' + [Uri]::EscapeDataString($Letter.Title) + '&body='
  $full = $url + [Uri]::EscapeDataString($Letter.Body)
  if ($full.Length -le $Max) { @{ Url = $full; Filled = $true } } else { @{ Url = $url + [Uri]::EscapeDataString('(여기에 Ctrl+V 로 붙여 넣으세요)'); Filled = $false } }
}
function Show-Letter([string]$To, $Letter) {
  Write-Host "받는 곳: $To"
  Write-Host "제목: $($Letter.Title)"
  Write-Host ''
  Write-Host $Letter.Body
  Write-Host ''
}
# `Send-Letter mail|issue <글 파일>` → 종료 값. 나갈 글 그대로를 찍고, `-Open` 이면 메일 창 · 이슈 페이지를 채워 연다.
function Send-Letter([string]$Kind, [string]$Path) {
  $letter = Read-Letter $Path
  $letter.Title = "[설치 $(Get-KitVersion)] $($letter.Title -replace '^\[설치[^\]]*\]\s*')"
  $letter.Body = "$($letter.Body)`n`n$(Get-RunFacts)"
  $kitEnv = Join-Path $KitRoot 'install.env'
  $to = Read-Directive $kitEnv $(if ($Kind -eq 'mail') { 'contact' } else { 'update-repo' })
  if (-not $to) { throw "설치 파일의 install.env 에 받는 곳이 없습니다 — $kitEnv" }
  $hide = if ($Kind -eq 'mail') { ${function:Hide-Secret} } else { ${function:Hide-Private} }
  foreach ($k in 'Title', 'Body') { $letter[$k] = & $hide $letter[$k] }
  Show-Letter $(if ($Kind -eq 'mail') { $to } else { "github.com/$to 의 이슈 (누구나 볼 수 있습니다)" }) $letter
  if (-not $Open) { Write-Host '[아직 아무 데도 나가지 않았습니다. 위 글을 그대로 보여 드리고, 좋다고 하시면 같은 명령에 -Open 을 붙이세요]'; return 0 }

  $copied = Set-Copied $letter.Body
  $page = if ($Kind -eq 'mail') { Get-FilledUrl "mailto:${to}?" 'subject' $letter 1900 } else { Get-FilledUrl "https://github.com/$to/issues/new?" 'title' $letter 7000 }
  $paste = if ($copied) { '본문은 복사해 두었습니다(Ctrl+V)' } else { '본문을 복사하지 못했으니 위 글을 직접 복사하세요' }
  if ($Kind -eq 'mail' -and -not (Test-MailApp)) { Write-Host "이 PC 에는 메일 프로그램이 정해져 있지 않습니다. 쓰시는 메일에서 $to 로 새 메일을 쓰고 붙여 넣으세요 — $paste"; return 0 }
  Start-Process -FilePath $page.Url | Out-Null
  if ($Kind -eq 'mail') { Write-Host "메일 쓰는 창을 열었습니다. 설치 기록 파일을 붙이고 [보내기]를 누르셔야 나갑니다$(if (-not $page.Filled) { " — $paste" })" }
  else { Write-Host "이슈 쓰는 페이지를 열었습니다. GitHub 에 로그인하고 [Create]를 누르셔야 등록됩니다$(if (-not $page.Filled) { " — $paste" })" }
  return 0
}
# `mailto:` 를 받을 프로그램이 있나 — 없이 열면 윈도우가 「앱을 고르세요」 창을 띄워 사람이 막힌다
function Test-MailApp {
  $pick = (Get-ItemProperty -Path 'HKCU:\Software\Microsoft\Windows\Shell\Associations\UrlAssociations\mailto\UserChoice' -ErrorAction SilentlyContinue).ProgId
  $open = (Get-ItemProperty -Path "Registry::HKEY_CLASSES_ROOT\$(if ($pick) { $pick } else { 'mailto' })\shell\open\command" -ErrorAction SilentlyContinue)
  [bool]($open.'(default)' -or $open.DelegateExecute)
}
#endregion

if ($Find) {
  $ai = Find-Ai
  $kind = if ($ai) { if ($ai.NeedSignIn) { 'signin' } else { 'ai' } } elseif ($script:findLate -and -not $script:keyWhy) { 'late' } else { 'none' }
  Write-Output ($kind, $ai.Key, $ai.Label, $script:keyWhy, $script:tip -join '|')
  exit 0
}
if ($Mail -or $Issue) {
  try { exit (Send-Letter $(if ($Mail) { 'mail' } else { 'issue' }) "$Mail$Issue") }
  catch { Write-Host "! $($_.Exception.Message)" -ForegroundColor Red; exit 1 }
}
$FaultTitle = '설치가 안 된 부분 맡기기'
if ($Run) {
  $Host.UI.RawUI.WindowTitle = if ($Setup) { '처음 셋팅' } else { $FaultTitle }
  Update-SessionEnv
  $ai = $Ais | Where-Object { $_.Key -eq $Run }
  if (-not $ai) { Write-Host "! 모르는 AI — $Run ($(@($Ais.Key) -join ' · '))" -ForegroundColor Red; exit 1 }
  $ai.NeedSignIn = [bool]$SignIn
  Start-Ask $ai $Log
  if ($script:inApp) { exit 0 }
  Write-Host ''
  try { Read-Host '  Enter 를 누르면 이 창이 닫힙니다' | Out-Null } catch { }
  exit $script:askRc
}
# 콘솔에서 아무 인자 없이 부른 판
Write-Host ''
Write-Host '  맡길 수 있는 AI 를 찾고 있습니다…'
$ai = Find-Ai
if ($ai -and $script:keyWhy) { Write-Host "  $(Get-KeyWhyWord $script:keyWhy)" -ForegroundColor Yellow }
if (-not $ai) { Write-Host $(if ($script:keyWhy) { '  지금 맡길 수 있는 AI 가 없습니다' } elseif ($script:findLate) { '  이 PC 에서 쓸 수 있는 AI 가 있는지 확인하지 못했습니다' } else { '  이 PC 에는 아직 쓸 수 있는 AI 가 없습니다' }); Write-NoAi $(if ($Log) { $Log } else { Get-LatestLog }); exit 1 }
if (-not (Confirm-Ask $ai)) { Write-NoAi $(if ($Log) { $Log } else { Get-LatestLog }); exit 0 }
Start-Ask $ai $Log
exit $script:askRc
