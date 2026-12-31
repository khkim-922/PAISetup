# Microsoft Graph 에 한 번 붙어 받은 요청을 차례로 낸다. 부르는 쪽은 teams_graph.py 하나다 — 시한도 그쪽이 재고 이 프로세스를 끝낸다.
# 부르는 꼴: teams_graph.ps1 check | login | run <권한,권한> [답을 기다릴 초] [이미 받았는지 알고 싶은 권한,권한]   (Windows PowerShell 5.1 · 모듈 Microsoft.Graph.Authentication)
# 받는 것(run 의 표준 입력, ASCII 줄): 요청마다 JSON 한 줄 {method, path(v1.0 아래 — beta/ 로 시작하면 beta 의 것), body(참이면 본문이 다음 줄 하나로 온다), send(보낼 파일), save(받을 자리)}.
#   본문을 따로 받는 것은 이 셸의 JSON 풀이가 큰 글(그림)을 못 받아서다. 입력이 닫히면 끝난다
# 내는 것(표준 출력, UTF-8 줄): 모듈을 실으면 loaded · 로그인에 들어가면 connecting(여기서 멎으면 창이 사람을 기다리는 것이다) · 붙으면 connected 와 {state: ok, account, tenant, granted(물은 권한 가운데 이미 받은 것 — 계정이 받은 것은 청하지 않아도 함께 온다)} · 요청마다 내기 직전에 sending 과 JSON 한 줄 {state, …}
#   state — module(모듈이 없다) · login(못 붙었다) · broken(보내기 전에 깨졌다) · http(답이 왔다 — status · body 는 서버의 글 그대로) ·
#   offline(망이나 로그인 서버가 잠깐 안 된다 — 안 갔다) · lost(낸 뒤 답을 못 받았다)
# 종료 값은 늘 0 이다 — sending 뒤에 JSON 없이 끝났으면 부르는 쪽이 「갔는지 모른다」로 읽는다.
param([ValidateSet('check', 'login', 'run')][string]$Mode = 'check', [string]$Wanted = 'ChatMessage.Send', [int]$AnswerSeconds = 60, [string]$Known = '')

$ErrorActionPreference = 'Stop'
$ProgressPreference = 'SilentlyContinue'
$WarningPreference = 'SilentlyContinue'      # 경고도 표준 출력에 섞인다
$Module = if ($env:TEAMS_GRAPH_MODULE) { $env:TEAMS_GRAPH_MODULE } else { 'Microsoft.Graph.Authentication' }   # 시험장은 대역 모듈의 자리를 준다
$Scopes = $Wanted -split ','
$Server = 'https://graph.microsoft.com/'
$App = '14d82eec-204b-4c2f-b7e8-296a70dab67e'      # 모듈이 로그인하는 앱 — 허락이 이 번호에 쌓인다
$Record = Join-Path ([Environment]::GetFolderPath('UserProfile')) '.mg\mg.authrecord.json'      # 모듈이 어느 계정으로 붙을지 읽는 자리
$WindowsMs = 15000      # 윈도의 로그인이 답하기까지
# 서버에 붙기도 전에 진 까닭 — 이 상태만 「안 갔다」고 말할 수 있다
$NotReached = 'NameResolutionFailure', 'ProxyNameResolutionFailure', 'ConnectFailure', 'TrustFailure', 'SecureChannelFailure'
$Out = [Console]::OpenStandardOutput()

function Write-Line([string]$Text) {
  $bytes = [Text.Encoding]::UTF8.GetBytes($Text + "`n")
  $Out.Write($bytes, 0, $bytes.Length)
  $Out.Flush()
}

function Write-Answer([hashtable]$Answer) { Write-Line (ConvertTo-Json -InputObject $Answer -Compress) }

function Exit-With([hashtable]$Answer) {
  Write-Answer $Answer
  exit 0
}

function Test-NotReached([Exception]$Problem) {
  for ($e = $Problem; $e; $e = $e.InnerException) {
    if ($e -is [Net.WebException] -and $NotReached -contains [string]$e.Status) { return $true }
    if ($e.IsRetryable -eq $true) { return $true }      # 윈도의 로그인이 망 · 서버가 잠깐 안 된다고 댄 것(MSAL 의 칸)
  }
  return $false
}

# 이 PC 의 윈도에 든 회사 로그인으로 창 없이 붙을 수 있으면 모듈이 읽을 기록을 적는다 — 기록이 없는 모듈은 산 로그인이 있어도 바로 창을 띄운다.
# 못 붙거나(회사 계정이 없다 · 허락을 안 받았다 · 옛 모듈이라 부품이 없다) 앞에 붙었던 계정(환경 변수 TEAMS_GRAPH_ACCOUNT)과 다르면 아무것도 안 적고, 모듈이 하던 대로 간다
function Use-WindowsLogin {
  if ((Test-Path -LiteralPath $Record) -or -not ('Microsoft.Identity.Client.Broker.BrokerExtension' -as [type])) { return }
  try {
    $windows = New-Object Microsoft.Identity.Client.BrokerOptions ([Microsoft.Identity.Client.BrokerOptions+OperatingSystems]::Windows)
    $builder = [Microsoft.Identity.Client.PublicClientApplicationBuilder]::Create($App).WithAuthority('https://login.microsoftonline.com/organizations', $true)
    $client = [Microsoft.Identity.Client.Broker.BrokerExtension]::WithBroker($builder, $windows).Build()
    $limit = New-Object Threading.CancellationTokenSource $WindowsMs
    $got = $client.AcquireTokenSilent([string[]]@($Scopes | ForEach-Object { $Server + $_ }), [Microsoft.Identity.Client.PublicClientApplication]::OperatingSystemAccount).ExecuteAsync($limit.Token).GetAwaiter().GetResult()
    if ($env:TEAMS_GRAPH_ACCOUNT -and $env:TEAMS_GRAPH_ACCOUNT -ne $got.Account.HomeAccountId.Identifier) { return }      # 다른 계정으로 글이 나가면 안 된다 — 어느 계정인지는 사람이 창에서 고른다
    $json = ConvertTo-Json -Compress -InputObject ([ordered]@{ username = $got.Account.Username; authority = $got.Account.Environment; homeAccountId = $got.Account.HomeAccountId.Identifier; tenantId = $got.TenantId; clientId = $App; version = '1.0' })
    $null = New-Item -ItemType Directory -Force (Split-Path $Record)
    [IO.File]::WriteAllText($Record, $json)      # 계정이 누구인가만 든다 — 토큰은 안 적는다
  } catch { return }
}

# 요청 하나 — 답의 표를 낸다
function Send-Request($Job, [string]$Body) {
  $path = if ($Job.path.StartsWith('beta/')) { $Job.path } else { 'v1.0/' + $Job.path }
  $ask = @{ Method = $Job.method; Uri = $Server + $path; SkipHttpErrorCheck = $true }
  # ⚠ OutputType 을 줘도 모듈은 text/plain 의 답을 글자로 풀어 낸다(상태 값도 바이트도 잃는다) — 파일은 모듈이 바로 적게 하고 상태 값은 따로 받는다
  if ($Job.save) { $ask.OutputFilePath = $Job.save; $ask.StatusCodeVariable = 'status' } else { $ask.OutputType = 'HttpResponseMessage' }
  if ($Job.body) { $ask.Body = $Body; $ask.ContentType = 'application/json' }
  # ⚠ 모듈은 파일 자리를 와일드카드로 푼다 — [보고] 같은 이름은 감싸야 그 파일로 읽는다
  if ($Job.send) { $ask.InputFilePath = [WildcardPattern]::Escape($Job.send); $ask.ContentType = 'application/octet-stream' }
  try {
    $answer = Invoke-MgGraphRequest @ask
    if ($Job.save) {      # 거절이면 받은 파일에 든 것이 서버의 까닭이다
      return @{ state = 'http'; status = $status; body = $(if ($status -eq 200) { '' } else { [IO.File]::ReadAllText($Job.save) }) }
    }
    $status = [int]$answer.StatusCode
  } catch [Management.Automation.ParameterBindingException], [Management.Automation.CommandNotFoundException] {
    return @{ state = 'broken'; why = $_.Exception.Message }      # 이 모듈 판에 없는 명령 · 인자 — 요청이 안 나갔다
  } catch {
    $state = if (Test-NotReached $_.Exception) { 'offline' } else { 'lost' }
    return @{ state = $state; why = $_.Exception.Message }
  }
  $said = ''
  try { $said = $answer.Content.ReadAsStringAsync().Result } catch { $said = '' }   # 갔나는 상태 값이 말한다 — 본문은 곁들임이다
  return @{ state = 'http'; status = $status; body = $said }
}

if ($Mode -eq 'login') { $Host.UI.RawUI.WindowTitle = 'Teams — 회사 계정으로 로그인하고 허락해 주세요' }

try { Import-Module $Module } catch {
  if ($_.FullyQualifiedErrorId -like 'Modules_ModuleNotFound*') { Exit-With @{ state = 'module' } }
  Exit-With @{ state = 'broken'; why = $_.Exception.Message }
}

Write-Line 'loaded'
Use-WindowsLogin
Write-Line 'connecting'
# 저장된 로그인으로 조용히 붙는다 — 로그인이 없거나 끊겼으면 이 줄이 로그인 창을 띄울 수 있어, 부르는 쪽이 시한을 넘긴 프로세스를 끝낸다
try {
  Connect-MgGraph -Scopes $Scopes -ContextScope CurrentUser -NoWelcome | Out-Null
  $context = Get-MgContext
  $missing = @($Scopes | Where-Object { $context.Scopes -notcontains $_ })
} catch {
  $state = if (Test-NotReached $_.Exception) { 'offline' } else { 'login' }      # 망이 끊긴 것은 로그인이 끊긴 것이 아니다
  Exit-With @{ state = $state; why = $_.Exception.Message }
}
if ($missing) { Exit-With @{ state = 'login'; why = "$($missing -join ' · ') 동의가 없다" } }
# ⚠ 모듈은 429 · 503 · 504 를 스스로 다시 보낸다(기본 세 번) — 이미 간 글이 두 번 갈 수 있어 끈다
if ($Mode -eq 'run') {
  try { Set-MgRequestContext -MaxRetry 0 -ClientTimeout $AnswerSeconds | Out-Null } catch { Exit-With @{ state = 'broken'; why = $_.Exception.Message } }
}
Write-Line 'connected'
Write-Answer @{ state = 'ok'; account = [string]$context.Account; tenant = [string]$context.TenantId; granted = @($Known -split ',' | Where-Object { $_ -and $context.Scopes -contains $_ }) }

while ($Mode -eq 'run' -and ($line = [Console]::In.ReadLine())) {
  $job = ConvertFrom-Json $line
  $body = if ($job.body) { [Console]::In.ReadLine() } else { '' }
  Write-Line 'sending'
  Write-Answer (Send-Request $job $body)
}
