# 끝까지 되지 않은 설치를 이 PC 에서 도는 AI 에게 맡긴다 — 설치 창 · 자동 업데이트 진행 창 · 콘솔이 같이 쓴다.
#
#   부르는 꼴
#     ask-ai.ps1                                  도는 AI 를 찾아 맡길지 묻고, 이 콘솔에서 연다
#     ask-ai.ps1 -Find [-Prefer claude,codex]     도는 AI 하나를 찾아 한 줄로 낸다 — `ai|열쇠|이름` · 없으면 `none|` · 오래 걸려 다 못 봤으면 `late|`
#     ask-ai.ps1 -Run <열쇠> [-Log <기록>]          그 AI 를 첫 말과 함께 이 콘솔에서 연다
#     ask-ai.ps1 -Mail <글 파일> [-Open]           제작자에게 보낼 메일을 보인다 · `-Open` 이면 메일 쓰는 창까지 연다
#     ask-ai.ps1 -Issue <글 파일> [-Open]          공개 이슈로 나갈 글을 가려서 보인다 · `-Open` 이면 등록하는 페이지까지 연다
#   글 파일은 UTF-8 이고 첫 줄이 제목, 나머지가 본문이다.
#   종료 값 — 0 됐다 · 1 못 했다(까닭을 찍는다).
#
# AI 가 무엇을 하고 무엇을 안 하나는 곁의 `ask-ai.md` 한 장이 든다 — 첫 말은 그 파일과 기록의 자리만 댄다. 어느 문으로 들어와도 같은 글을 읽는다.
# ⚠ **여기서는 아무것도 안 보낸다** — 메일 창 · 이슈 페이지를 채워 열 뿐이고, 보내기와 등록은 사람이 누른다.
[CmdletBinding(PositionalBinding = $false)]
param([switch]$Find, [string]$Run, [string]$Log, [string]$Prefer, [string]$Mail, [string]$Issue, [switch]$Open)

$ErrorActionPreference = 'Stop'
$OutputEncoding = [Text.Encoding]::UTF8
try { [Console]::OutputEncoding = [Text.Encoding]::UTF8 } catch { }

$AskDir     = $PSScriptRoot
$KitRoot    = Split-Path -Parent (Split-Path -Parent $AskDir)
$RecordRoot = Join-Path $env:LOCALAPPDATA 'Claude Code Setup'
$LogDir     = Join-Path $RecordRoot 'logs'

#region 몸통에서 빌리는 손 — 재는 규칙을 여기 또 적지 않는다
# 울타리 두른 부름 · 게이트웨이에 키 묻기 · Claude 로그인 묻기 · 주소 가리기는 함수만 든 조각이라 통째로 싣는다.
. (Join-Path $AskDir 'ask-hands.ps1')
foreach ($lib in 'lib/process.ps1', 'lib/local-proxy.ps1', 'lib/claude.ps1', 'ui/hide-address.ps1') { . (Join-Path $KitRoot "install/$lib") }
# `Import-Part <파일> <이름…>` → 그 파일의 함수 · 맨 위 값의 글. 맨 위에 할 일이 있는 파일(몸통 · gh)에서는 이름으로 떼어 싣는다.
function Import-Part([string]$File, [string[]]$Names) {
  $ast = [Management.Automation.Language.Parser]::ParseFile((Join-Path $KitRoot $File), [ref]$null, [ref]$null)
  $hit = foreach ($s in $ast.EndBlock.Statements) {
    if ($s -is [Management.Automation.Language.FunctionDefinitionAst] -and $Names -contains $s.Name) { $s.Extent.Text }
    elseif ($s -is [Management.Automation.Language.AssignmentStatementAst] -and $Names -contains $s.Left.Extent.Text) { $s.Extent.Text }
  }
  [scriptblock]::Create($hit -join "`n")
}
. (Import-Part 'install.ps1' 'Read-Directive', 'Read-EnvFile')
. (Import-Part 'install/lib/gh.ps1' '$GhEnvTokens', '$CopilotAuthTokenNames', '$CopilotLoginRecordHeader', 'Get-CopilotLoginRecord', 'Get-CopilotTokenOverrides')
#endregion

#region 이 PC 에서 도는 AI — 고른 것이 아니라 지금 재서 안다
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
# `Test-GatewayAnswer <주소> <키>` → 그 게이트웨이가 지금 그 키를 받아 주나. 로컬 프록시를 지나는 주소면 프록시가 도나까지 함께 잰다.
function Test-GatewayAnswer([string]$Base, [string]$Token) {
  [bool]($Base -and $Token) -and (Test-GatewayKey ($Base -replace '/v1/?$', '') $Token) -eq 200
}
# `Test-SignedIn <CLI> <묻는 인자>` → 제 계정으로 로그인돼 있나. 「API 키로 로그인됨」은 아니다 — 그 답은 키가 심겨 있다는 것뿐이고 그 키가
#   받아들여지는지는 안 잰 것이다. 넘김은 `$script:ProbeTimedOut` 에 남는다.
function Test-SignedIn([string]$Cmd, [string[]]$Ask) {
  $log = [IO.Path]::GetTempFileName()
  try {
    $rc = Invoke-LoggedCapped $Cmd $Ask $log $ProbeCap -Quiet
    if ($rc -eq -2) { Add-ProbeOverflow "$Cmd $Ask" $ProbeCap }
    $rc -eq 0 -and (Get-Content -LiteralPath $log, "$log.err" -ErrorAction SilentlyContinue | Out-String) -notmatch 'API key'
  } finally { Remove-Item -LiteralPath $log, "$log.err" -ErrorAction SilentlyContinue }
}
function Test-ClaudeWorks {
  $file = Join-Path $env:USERPROFILE '.claude\settings.json'
  $kept = try { ([IO.File]::ReadAllText($file, [Text.Encoding]::UTF8) | ConvertFrom-Json).env } catch { $null }
  # 홈 설정의 `env` 가 환경변수를 덮는다 — Claude Code 가 읽는 차례다
  $base, $token = foreach ($n in 'ANTHROPIC_BASE_URL', 'ANTHROPIC_AUTH_TOKEN') { if ($kept.$n) { $kept.$n } else { [string][Environment]::GetEnvironmentVariable($n) } }
  if ($base) { (Test-Runs 'claude' '--version') -and (Test-GatewayAnswer $base $token) } else { Test-ClaudeLoggedIn }
}
function Test-CodexWorks {
  if (-not (Test-Runs 'codex' '--version')) { return $false }
  $home_ = if ($env:CODEX_HOME) { $env:CODEX_HOME } else { Join-Path $env:USERPROFILE '.codex' }
  $toml = try { [IO.File]::ReadAllText((Join-Path $home_ 'config.toml'), [Text.Encoding]::UTF8) } catch { '' }
  $top = ($toml -split '(?m)^\s*\[', 2)[0]
  if ($top -match '(?m)^\s*model_provider\s*=\s*"([^"]+)"' -and
      $toml -match ('(?ms)^\s*\[model_providers\."?' + [regex]::Escape($Matches[1]) + '"?\](.*?)(?=^\s*\[|\z)')) {
    $table = $Matches[1]
    $base = if ($table -match '(?m)^\s*base_url\s*=\s*"([^"]+)"') { $Matches[1] }
    $name = if ($table -match '(?m)^\s*env_key\s*=\s*"([^"]+)"') { $Matches[1] }
    if ($base -and $name) { return Test-GatewayAnswer $base ([Environment]::GetEnvironmentVariable($name)) }
  }
  Test-SignedIn 'codex' 'login', 'status'
}
function Test-AgyWorks {
  if (-not (Test-Runs 'agy' '--version')) { return $false }
  if ($env:GEMINI_API_KEY -and $env:GOOGLE_GEMINI_BASE_URL) { return Test-GatewayAnswer $env:GOOGLE_GEMINI_BASE_URL $env:GEMINI_API_KEY }
  Test-SignedIn 'agy' 'login', '--status'
}
function Test-CopilotWorks {
  # 상태를 묻는 명령이 없다 — 설치가 로그인을 끝까지 지켜본 기록으로 안다. 토큰 환경변수가 서 있으면 그 로그인이 안 쓰여 모른다.
  (Get-CopilotLoginRecord (Join-Path $RecordRoot 'copilot-login.ok')).State -eq 'ok' -and
    -not @(Get-CopilotTokenOverrides).Count -and (Test-Runs 'copilot' '--version')
}
# 첫 말을 받는 꼴 — claude · codex 는 자리 인자, 나머지 둘은 `-i`(첫 말을 받고 대화를 잇는다). 첫 말이 늘 `--add-dir` 앞이다 — claude 의 그
#   깃발은 뒤에 오는 낱말을 다 폴더로 읽는다.
$Ais = @(
  @{ Key = 'claude';      Label = 'Claude';      Cmd = 'claude';  Works = ${function:Test-ClaudeWorks};  Say = @();     AddDir = $true }
  @{ Key = 'codex';       Label = 'Codex';       Cmd = 'codex';   Works = ${function:Test-CodexWorks};   Say = @();     AddDir = $false }
  @{ Key = 'antigravity'; Label = 'Antigravity'; Cmd = 'agy';     Works = ${function:Test-AgyWorks};     Say = @('-i'); AddDir = $true }
  @{ Key = 'copilot';     Label = 'Copilot';     Cmd = 'copilot'; Works = ${function:Test-CopilotWorks}; Say = @('-i'); AddDir = $true }
)
# `Find-Ai [-Not <열쇠>]` → 도는 AI 하나(위 표의 행) · 없으면 `$null`. 사람이 고른 것(`-Prefer` · 없으면 지난 설치의 기록)부터 재고, 도는 것을
#   만나면 멈춘다. 재다 던진 것은 안 도는 것이다. 1분을 넘기면 남은 것을 안 잰다 — 하나를 재는 데 길면 1분이라 창이
#   기다리는 끝(`Read-AskFind`) 앞에 답이 선다. 도는 것을 못 만났는데 안 잰 것이나 답이 늦어 끊은 것이 있으면 `$script:findLate` 를 세운다 —
#   「없다」가 아니라 「못 봤다」다.
function Find-Ai([string]$Not) {
  Update-SessionEnv
  $since = [Diagnostics.Stopwatch]::StartNew(); $script:findLate = $false; $slow = $script:ProbeTimedOut.Count
  $want = if ($Prefer) { $Prefer } else { (Read-EnvFile (Join-Path $RecordRoot 'choices.env'))['pick'] }
  $want = @("$want" -split '[,\s]+')
  foreach ($ai in @($Ais | Where-Object { $want -contains $_.Key }) + @($Ais | Where-Object { $want -notcontains $_.Key })) {
    if ($ai.Key -eq $Not) { continue }
    if ($since.Elapsed.TotalSeconds -gt 60) { $script:findLate = $true; return }
    $works = try { & $ai.Works } catch { $false }
    if ($works) { return $ai }
  }
  $script:findLate = $script:ProbeTimedOut.Count -gt $slow
}
#endregion

#region 맡긴다 — 첫 말을 들려 이 콘솔에서 연다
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
# `Open-Ai <AI> <기록>` — 그 AI 와의 대화가 끝날 때까지 안 돌아오고, 열렸나를 `$script:opened` 에 적는다. 설치 기록이 든 폴더에서 연다 — 읽을
#   것이 다 그 아래에 있다.
# ⚠ **아무것도 안 돌려준다** — 이 함수나 이것을 부르는 함수(`Start-Ask`)의 답을 `if` · `=` · 파이프로 받으면 그 AI 의 화면 출력이 콘솔이
#   아니라 그 답으로 들어가, 사람 앞에는 빈 창만 선다.
function Open-Ai($Ai, [string]$LogPath) {
  $at = if (Test-Path -LiteralPath $RecordRoot) { $RecordRoot } else { $env:USERPROFILE }
  $more = if ($Ai.AddDir -and -not "$KitRoot\".StartsWith("$at\", 'OrdinalIgnoreCase')) { @('--add-dir', $KitRoot) } else { @() }
  Write-Host ''
  Write-Host "  $($Ai.Label) 대화를 엽니다. 이 창에서 이야기하시면 됩니다." -ForegroundColor Cyan
  Write-Host '  · 이 폴더를 믿느냐고 영어로 물으면(trust) Enter 를 누르세요'
  Write-Host '  · 고치기 전에 무엇을 할지 먼저 말씀드립니다'
  Write-Host '  · 같은 문제가 다른 분께 또 생기지 않게 제작자에게 보낼 글도 써 드립니다. 보시고 좋다고 하신 뒤에만 나갑니다'
  Write-Host ''
  $argv = @($Ai.Say) + @(Get-FirstWords $KitRoot $LogPath) + $more
  $took = [Diagnostics.Stopwatch]::StartNew()
  Push-Location -LiteralPath $at
  try { & $Ai.Cmd @argv; $rc = $LASTEXITCODE }
  catch { Write-Host "  ! $($Ai.Label) — $($_.Exception.Message)" -ForegroundColor Red; $rc = -1 }
  finally { Pop-Location }
  # 한참 이야기하다 끊은 것은 열린 것이다 — 뜨자마자 진 것만 가른다
  $script:opened = $rc -eq 0 -or $took.Elapsed.TotalSeconds -gt 30
}
# AI 없이 하는 길 — 기록을 제작자에게 보낸다
function Write-NoAi([string]$LogPath) {
  $to = Read-Directive (Join-Path $KitRoot 'install.env') 'contact'
  Write-Host ''
  Write-Host "  $(if ($to) { "아래 기록 파일을 $to 로" } else { '아래 기록 파일을 설치 파일을 보내 준 사람에게' }) 보내 주세요. 문제가 풀렸어도 보내 주시면 다음 판에서 고칩니다. 키는 들어 있지 않습니다." -ForegroundColor Yellow
  if ($LogPath) { Write-Host "  $LogPath" }
}
# `Start-Ask <AI> <기록>` — 연다. 못 연 AI 는 한 번 건너뛰고 다음으로 도는 것을 권하며, 그것도 없으면 사람이 할 일을 말한다. 종료 값은
#   `$script:askRc` 에 적는다(`Open-Ai` 의 ⚠).
function Start-Ask($Ai, [string]$LogPath) {
  if (-not $LogPath) { $LogPath = Get-LatestLog }
  $script:askRc = 0
  Open-Ai $Ai $LogPath
  if ($script:opened) { return }
  Write-Host "  ! $($Ai.Label) — 열지 못했습니다. 이 PC 의 다른 AI 를 찾아봅니다" -ForegroundColor Yellow
  $other = Find-Ai -Not $Ai.Key
  if ($other -and (Confirm-Ask $other)) { Open-Ai $other $LogPath; if ($script:opened) { return } }
  Write-NoAi $LogPath
  $script:askRc = 1
}
function Confirm-Ask($Ai) { (Read-Host "  $($Ai.Label) 에게 맡길까요? (Enter = 네 · n = 아니요)") -notmatch '^\s*(n|ㅜ|아니)' }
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
  $pick = (Read-EnvFile (Join-Path $RecordRoot 'choices.env'))['pick']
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
  Write-Output $(if ($ai) { "ai|$($ai.Key)|$($ai.Label)" } elseif ($script:findLate) { 'late|' } else { 'none|' })
  exit 0
}
if ($Mail -or $Issue) {
  try { exit (Send-Letter $(if ($Mail) { 'mail' } else { 'issue' }) "$Mail$Issue") }
  catch { Write-Host "! $($_.Exception.Message)" -ForegroundColor Red; exit 1 }
}
if ($Run) {
  $Host.UI.RawUI.WindowTitle = '설치에서 남은 문제 맡기기'
  Update-SessionEnv
  $ai = $Ais | Where-Object { $_.Key -eq $Run }
  if (-not $ai) { Write-Host "! 모르는 AI — $Run ($(@($Ais.Key) -join ' · '))" -ForegroundColor Red; exit 1 }
  Start-Ask $ai $Log
  Write-Host ''
  try { Read-Host '  Enter 를 누르면 이 창이 닫힙니다' | Out-Null } catch { }
  exit $script:askRc
}
# 콘솔에서 아무 인자 없이 부른 판
Write-Host ''
Write-Host '  이 PC 에서 쓸 수 있는 AI 를 찾고 있습니다…'
$ai = Find-Ai
if (-not $ai) { Write-Host $(if ($script:findLate) { '  이 PC 에서 쓸 수 있는 AI 가 있는지 확인하지 못했습니다' } else { '  이 PC 에는 아직 쓸 수 있는 AI 가 없습니다' }); Write-NoAi $(if ($Log) { $Log } else { Get-LatestLog }); exit 1 }
if (-not (Confirm-Ask $ai)) { Write-NoAi $(if ($Log) { $Log } else { Get-LatestLog }); exit 0 }
Start-Ask $ai $Log
exit $script:askRc
