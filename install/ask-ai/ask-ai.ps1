# 끝까지 되지 않은 설치를 이 PC 에서 도는 AI 에게 맡긴다 — 설치 창 · 자동 업데이트 진행 창 · 콘솔이 같이 쓴다.
#
#   부르는 꼴
#     ask-ai.ps1                                  도는 AI 를 찾아 맡길지 묻고, 이 콘솔에서 연다
#     ask-ai.ps1 -Find [-Prefer claude,codex]     도는 AI 하나를 찾아 한 줄로 낸다 — `ai|열쇠|이름` · 없으면 `none|`
#     ask-ai.ps1 -Run <열쇠> [-Log <기록>] [-Keep]   그 AI 를 첫 말과 함께 이 콘솔에서 연다. `-Keep` 은 설치 폴더가 곧 지워지는 판이다
#     ask-ai.ps1 -Mail <글 파일> [-Open]           제작자에게 보낼 메일을 보인다 · `-Open` 이면 메일 쓰는 창까지 연다
#     ask-ai.ps1 -Issue <글 파일> [-Open]          공개 이슈로 나갈 글을 가려서 보인다 · `-Open` 이면 등록하는 페이지까지 연다
#   글 파일은 UTF-8 이고 첫 줄이 제목, 나머지가 본문이다.
#   종료 값 — 0 됐다 · 1 못 했다(까닭을 찍는다).
#
# AI 가 무엇을 하고 무엇을 안 하나는 곁의 `ask-ai.md` 한 장이 든다 — 첫 말은 그 파일과 기록의 자리만 댄다. 어느 문으로 들어와도 같은 글을 읽는다.
# ⚠ **여기서는 아무것도 안 보낸다** — 메일 창 · 이슈 페이지를 채워 열 뿐이고, 보내기와 등록은 사람이 누른다.
[CmdletBinding(PositionalBinding = $false)]
param([switch]$Find, [string]$Run, [string]$Log, [string]$Prefer, [switch]$Keep, [string]$Mail, [string]$Issue, [switch]$Open)

$ErrorActionPreference = 'Stop'
$OutputEncoding = [Text.Encoding]::UTF8
try { [Console]::OutputEncoding = [Text.Encoding]::UTF8 } catch { }

$AskDir     = $PSScriptRoot
$KitRoot    = Split-Path -Parent (Split-Path -Parent $AskDir)
$RecordRoot = Join-Path $env:LOCALAPPDATA 'Claude Code Setup'
$LogDir     = Join-Path $RecordRoot 'logs'

#region 몸통에서 빌리는 손 — 재는 규칙을 여기 또 적지 않는다
# 울타리 두른 부름 · 게이트웨이에 키 묻기 · Claude 로그인 묻기 · 주소 가리기는 함수만 든 조각이라 통째로 싣는다.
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
  (Invoke-ProbeCapped 'codex' 'login status' $ProbeCap) -eq 0
}
function Test-AgyWorks {
  if (-not (Test-Runs 'agy' '--version')) { return $false }
  if ($env:GEMINI_API_KEY -and $env:GOOGLE_GEMINI_BASE_URL) { return Test-GatewayAnswer $env:GOOGLE_GEMINI_BASE_URL $env:GEMINI_API_KEY }
  # 로그인 상태를 묻는 명령이 없다 — 제 계정으로 모델 목록을 받아 오나로 잰다
  $said = [IO.Path]::GetTempFileName()
  try { (Invoke-LoggedCapped 'agy' @('models') $said $ProbeCap -Quiet) -eq 0 -and (Get-Content -LiteralPath $said -Raw) -match '(?m)^gemini-\S+\t' }
  finally { Remove-Item -LiteralPath $said, "$said.err" -ErrorAction SilentlyContinue }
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
#   만나면 멈춘다. 재다 던진 것은 안 도는 것이다.
function Find-Ai([string]$Not) {
  Update-SessionEnv
  $want = if ($Prefer) { $Prefer } else { (Read-EnvFile (Join-Path $RecordRoot 'choices.env'))['pick'] }
  $want = @("$want" -split '[,\s]+')
  foreach ($ai in @($Ais | Where-Object { $want -contains $_.Key }) + @($Ais | Where-Object { $want -notcontains $_.Key })) {
    if ($ai.Key -eq $Not) { continue }
    $works = try { & $ai.Works } catch { $false }
    if ($works) { return $ai }
  }
}
#endregion

#region 맡긴다 — 첫 말을 들려 이 콘솔에서 연다
# 가장 나중 기록 — 설치 창 · 콘솔의 `install-*` 과 자동 실행의 `autorun-*` 가운데서 고르고, 없으면 창이 남긴 까닭(`window.log`)이다. 다 없으면 빈 글이다.
function Get-LatestLog {
  $all = @(Get-ChildItem -LiteralPath $LogDir -Filter '*.log' -File -ErrorAction SilentlyContinue)
  $run = $all | Where-Object { $_.Name -match '^(install|autorun)-' } | Sort-Object LastWriteTime -Descending | Select-Object -First 1
  if ($run) { $run.FullName } else { [string]($all | Where-Object Name -eq 'window.log').FullName }
}
# `Copy-AskKit` → 이 도구가 도는 데 드는 파일만 옮긴 임시 폴더(설치 폴더와 같은 짜임). 걷어내기가 창이 닫히면 설치 폴더를 지워, 그 뒤에도 AI 가
#   안내와 손을 찾게 한다. ⚠ 값 파일은 지시 줄(`#…`)만 옮긴다 — 사람이 거기 키를 적어 뒀을 수 있다.
function Copy-AskKit {
  $to = Join-Path ([IO.Path]::GetTempPath()) 'paisetup-ask-ai'
  foreach ($d in 'install\lib', 'install\ui') { New-Item -ItemType Directory -Path (Join-Path $to $d) -Force | Out-Null }
  Copy-Item -LiteralPath $AskDir -Destination (Join-Path $to 'install') -Recurse -Force
  foreach ($f in 'install.ps1', 'VERSION', 'TROUBLESHOOTING.md', 'UNINSTALL.md', 'install\ui\hide-address.ps1', 'install\lib\process.ps1', 'install\lib\local-proxy.ps1', 'install\lib\claude.ps1', 'install\lib\gh.ps1') {
    Copy-Item -LiteralPath (Join-Path $KitRoot $f) -Destination (Join-Path $to $f) -Force
  }
  $directives = @(Get-Content -LiteralPath (Join-Path $KitRoot 'install.env') -Encoding UTF8 | Where-Object { $_ -match '^\s*#' })
  [IO.File]::WriteAllLines((Join-Path $to 'install.env'), [string[]]$directives, (New-Object Text.UTF8Encoding $false))
  $to
}
# 첫 말 — 안내와 기록의 자리만 댄다. 명령줄로 건너가는 글이라 짧게 두고 큰따옴표를 안 쓴다.
function Get-FirstWords([string]$Root, [string]$LogPath) {
  "PAISetup 설치가 끝까지 되지 않았습니다. 먼저 $Root\install\ask-ai\ask-ai.md 를 읽고, 거기 적힌 대로 저를 도와주세요." +
    $(if ($LogPath) { " 이번 설치 기록은 $LogPath 입니다." })
}
# `Open-Ai <AI> <기록>` → 열렸나. 그 AI 와의 대화가 끝날 때까지 안 돌아온다. 설치 기록이 든 폴더에서 연다 — 읽을 것이 다 그 아래에 있다.
function Open-Ai($Ai, [string]$LogPath) {
  $root = if ($Keep) { Copy-AskKit } else { $KitRoot }
  $at = if (Test-Path -LiteralPath $RecordRoot) { $RecordRoot } else { $env:USERPROFILE }
  $more = if ($Ai.AddDir -and -not "$root\".StartsWith("$at\", 'OrdinalIgnoreCase')) { @('--add-dir', $root) } else { @() }
  Write-Host ''
  Write-Host "  $($Ai.Label) 대화를 엽니다. 이 창에서 이야기하시면 됩니다." -ForegroundColor Cyan
  Write-Host '  · 이 폴더를 믿느냐고 영어로 물으면(trust) Enter 를 누르세요'
  Write-Host '  · 고치기 전에 무엇을 할지 먼저 말씀드립니다. 메일과 이슈는 내용을 보시고 좋다고 하신 뒤에만 준비합니다'
  Write-Host ''
  $argv = @($Ai.Say) + @(Get-FirstWords $root $LogPath) + $more
  $took = [Diagnostics.Stopwatch]::StartNew()
  Push-Location -LiteralPath $at
  try { & $Ai.Cmd @argv; $rc = $LASTEXITCODE }
  catch { Write-Host "  ! $($Ai.Label) — $($_.Exception.Message)" -ForegroundColor Red; $rc = -1 }
  finally { Pop-Location }
  # 한참 이야기하다 끊은 것은 열린 것이다 — 뜨자마자 진 것만 가른다
  $rc -eq 0 -or $took.Elapsed.TotalSeconds -gt 30
}
# AI 없이 하는 길 — 기록을 제작자에게 보낸다
function Write-NoAi([string]$LogPath) {
  $to = Read-Directive (Join-Path $KitRoot 'install.env') 'contact'
  Write-Host ''
  Write-Host "  $(if ($to) { "아래 기록 파일을 $to 로" } else { '아래 기록 파일을 설치 파일을 보내 준 사람에게' }) 보내 주세요. 키는 들어 있지 않습니다." -ForegroundColor Yellow
  if ($LogPath) { Write-Host "  $LogPath" }
}
# `Start-Ask <AI> <기록>` → 종료 값. 못 연 AI 는 한 번 건너뛰고 다음으로 도는 것을 권하며, 그것도 없으면 사람이 할 일을 말한다.
function Start-Ask($Ai, [string]$LogPath) {
  if (-not $LogPath) { $LogPath = Get-LatestLog }
  if (Open-Ai $Ai $LogPath) { return 0 }
  Write-Host "  ! $($Ai.Label) — 열지 못했습니다. 이 PC 의 다른 AI 를 찾아봅니다" -ForegroundColor Yellow
  $other = Find-Ai -Not $Ai.Key
  if ($other -and (Confirm-Ask $other) -and (Open-Ai $other $LogPath)) { return 0 }
  Write-NoAi $LogPath
  return 1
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
  $Text = [regex]::Replace($Text, '\\\\(?![.?]\\)[\w.$-]+(\\[\w.$-]+)+', '〈공유 폴더〉')
  $Text = Hide-Address $Text
  $domains = @("$(Read-Directive $kitEnv 'contact')" -replace '^.*@') + @("$(Read-Directive $kitEnv 'site-probe')" -replace ':\d+$' -replace '^.*?([\w-]+\.[\w-]+)$', '$1') + $env:USERDNSDOMAIN
  foreach ($d in $domains | Where-Object { $_ }) { $Text = [regex]::Replace($Text, "(?i)[\w.-]*$([regex]::Escape($d))", '〈주소〉') }
  $Text = [regex]::Replace($Text, '(?<![\d.])(\d{1,3}\.){3}\d{1,3}(?![\d.])', '〈주소〉')
  $Text = [regex]::Replace($Text, '(?i)[a-z]:([\\/]+)users\1[^\\/:*?"<>|\r\n]+', '~')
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
  Write-Output $(if ($ai) { "ai|$($ai.Key)|$($ai.Label)" } else { 'none|' })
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
  $rc = Start-Ask $ai $Log
  Write-Host ''
  try { Read-Host '  Enter 를 누르면 이 창이 닫힙니다' | Out-Null } catch { }
  exit $rc
}
# 콘솔에서 아무 인자 없이 부른 판
Write-Host ''
Write-Host '  이 PC 에서 쓸 수 있는 AI 를 찾고 있습니다…'
$ai = Find-Ai
if (-not $ai) { Write-Host '  이 PC 에는 아직 쓸 수 있는 AI 가 없습니다'; Write-NoAi $(if ($Log) { $Log } else { Get-LatestLog }); exit 1 }
if (-not (Confirm-Ask $ai)) { Write-NoAi $(if ($Log) { $Log } else { Get-LatestLog }); exit 0 }
exit (Start-Ask $ai $Log)
