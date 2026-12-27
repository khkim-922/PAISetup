#region 도구별 · 로컬 프록시 — 살았나 · 회사 키를 받아 주나 재고, 끄고, 돌릴 파이썬과 판 번호를 가린다

# 로컬 프록시의 건강 답(JSON)을 3초 안에 받아 낸다 — 못 받으면 `$null`.
function Get-ProxyHealth([string]$Url) {
  try { return Invoke-RestMethod -Uri $Url -TimeoutSec 3 } catch { return $null }
}

# 게이트웨이가 이 키를 받아 주나 — `<Base>/v1/models`(모델 목록 조회) 에 키를 실어 한 번 묻고 HTTP 코드를 낸다(못 갔으면 0).
# 모델을 안 부른다 — 키를 알아보는 데까지다. 200 이어도 예산이 막힌 키일 수 있어, 회사 키가 쓸 수 있나는 아래 `Start-KeyAsk` 로 잰다.
function Test-GatewayKey([string]$Base, [string]$Token) {
  $hdr = @{ 'x-api-key' = $Token; 'Authorization' = "Bearer $Token"; 'anthropic-version' = '2023-06-01' }
  try {
    $r = Invoke-WebRequest -Uri ($Base.TrimEnd('/') + '/v1/models') -Method Get -Headers $hdr -TimeoutSec 15 -UseBasicParsing
    return [int]$r.StatusCode
  } catch {
    try { return [int]$_.Exception.Response.StatusCode } catch { return 0 }
  }
}

# 회사 키로 지금 모델이 답하나 — Claude 가운데 가장 싼 하이쿠를 한 번 실제로 부른다(출력 16토큰 · 다시 안 묻는다). 키가 있어도 그 달 예산이 막혔거나 회수된 PC 가 있고,
#   예산이 막힌 것은 모델을 불러야 드러난다. 키 하나에 예산도 하나라, 이 답 하나가 그 키를 쓰는 도구 전부의 답이다.
# `Start-KeyAsk <주소> <키> <모델>` → 묻는 중인 것. 안 기다린다 — 그 사이 다른 것을 잴 수 있다. `Read-KeyAsk <묻는 중인 것>` → 답을 기다려 `@{ State; Code }`.
#   State — works 답했다 · budget 그 달 예산이 막혔다 · refused 키를 안 받는다(401 · 403) · silent 답이 안 왔다(`$KeyAskSec` 초를 넘김 · 끊긴 답 ·
#   모델의 답이 아닌 글 · 5xx) · unreachable 그 주소에 못 붙었다(틀린 주소도) · error 다른 거절(Code 가 그 HTTP 코드). 어느 판에도 안 던진다.
#   5xx 가 silent 인 것은 로컬 프록시가 게이트웨이에 못 닿으면 502, 게이트웨이가 제때 답을 안 내면 500 으로 답해서다.
# ⚠ **예산과 상관없는 429(분당 한도)는 works 다** — 키도 예산도 살아 있고 잠깐 뒤면 풀리며, 도구가 스스로 기다렸다 다시 보낸다. 둘은 오류 문구로 가른다
#   (문구의 진본은 짐의 프록시 `SPEND_LIMIT_MARKERS`).
$KeyAskSec = 12   # 하이쿠보다 느린 소넷도 짧은 부름은 2–5초에 답이 온다(짐의 프록시 `CLASSIFIER_HEAD_WAIT_SEC` 곁말) — 그 갑절을 넘긴 것은 안 답하는 것으로 본다
function Start-KeyAsk([string]$Base, [string]$Token, [string]$Model) {
  Add-Type -AssemblyName System.Net.Http
  $to = $null
  if (-not [Uri]::TryCreate(($Base.TrimEnd('/') + '/v1/messages'), [UriKind]::Absolute, [ref]$to) -or $to.Scheme -notmatch '^https?$') { return @{ Task = $null; Http = $null } }
  $http = New-Object Net.Http.HttpClient
  $http.Timeout = [TimeSpan]::FromSeconds($KeyAskSec)
  $ask = New-Object Net.Http.HttpRequestMessage ([Net.Http.HttpMethod]::Post), $to
  foreach ($h in @{ 'x-api-key' = $Token; 'Authorization' = "Bearer $Token"; 'anthropic-version' = '2023-06-01' }.GetEnumerator()) { [void]$ask.Headers.TryAddWithoutValidation($h.Key, $h.Value) }
  $body = @{ model = $Model; max_tokens = 16; messages = @(@{ role = 'user'; content = 'hi' }) } | ConvertTo-Json -Depth 5 -Compress
  $ask.Content = New-Object Net.Http.StringContent $body, ([Text.Encoding]::UTF8), 'application/json'
  @{ Task = $http.SendAsync($ask); Http = $http }
}
function Read-KeyAsk($Ask) {
  if (-not $Ask.Task) { return @{ State = 'unreachable'; Code = 0 } }
  try {
    $got = $Ask.Task.GetAwaiter().GetResult()
    $code = [int]$got.StatusCode
    $said = [Text.Encoding]::UTF8.GetString($got.Content.ReadAsByteArrayAsync().GetAwaiter().GetResult())
    $state = if ($code -eq 200 -and $said -match '"type"\s*:\s*"message"') { 'works' }
             elseif ($code -eq 401 -or $code -eq 403) { 'refused' }
             elseif ($code -eq 429) { if ("$said $(try { ($said | ConvertFrom-Json).error.message } catch { })" -match '비용 한도|spend limit') { 'budget' } else { 'works' } }
             elseif ($code -ge 500 -or $code -eq 200) { 'silent' }
             else { 'error' }
    return @{ State = $state; Code = $code }
  } catch {
    for ($e = $_.Exception; $e; $e = $e.InnerException) {
      if ($e -is [Net.WebException] -and "$($e.Status)" -in 'ConnectFailure', 'NameResolutionFailure', 'ProxyNameResolutionFailure') { return @{ State = 'unreachable'; Code = 0 } }
    }
    return @{ State = 'silent'; Code = 0 }
  } finally { $Ask.Http.Dispose() }
}
# `Get-GatewayModel <모델 목록> <계열>` → 목록(`$ModelPicker`)에서 그 계열(haiku · sonnet)의 첫 이름을 게이트웨이의 점 철자로 낸다 — 프록시를 지나든 바로
#   붙든 통한다. `Get-KeyAskModel <모델 목록>` → 키를 물을 모델의 이름.
function Get-GatewayModel($Picker, [string]$Family) { @($Picker | Where-Object { $_.model -match $Family })[0].model -replace '-(\d+)-(\d+)$', '-$1.$2' }
function Get-KeyAskModel($Picker) { Get-GatewayModel $Picker 'haiku' }

# 로컬 프록시를 끈다 — 그 포트(루프백)를 듣는 파이썬 프로세스와 명령줄에 그 프록시 파일 이름(`$Leaf` — 값 파일의 `#gateway-proxy`
#   에서 지은 `$ProxyFile`)을 든 남은 파이썬 프로세스를 끄고 0.5초 기다린다. 못 하는 것은 조용히 넘긴다.
function Stop-ProxyOnPort([int]$Port, [string]$Leaf) {
  try {
    $owners = @(Get-NetTCPConnection -LocalAddress '127.0.0.1' -LocalPort $Port -State Listen -ErrorAction SilentlyContinue |
                Select-Object -ExpandProperty OwningProcess -Unique)
    foreach ($o in $owners) {
      $pr = Get-Process -Id $o -ErrorAction SilentlyContinue
      if ($pr -and $pr.ProcessName -match '^pythonw?$') { Stop-Process -Id $o -Force -ErrorAction SilentlyContinue }
    }
    # 포트를 안 듣는 남은 프로세스(죽은 자식의 부모 껍데기 등)도 끈다
    if ($Leaf) {
      Get-CimInstance Win32_Process -Filter "Name='pythonw.exe' or Name='python.exe'" -ErrorAction SilentlyContinue |
        Where-Object { $_.CommandLine -like "*$Leaf*" } |
        ForEach-Object { Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue }
    }
    Start-Sleep -Milliseconds 500
  } catch { }
}

# 와치독이 띄울 진짜 `pythonw.exe` 자리를 낸다(못 찾으면 `$null`) — 파이썬은 존재가 아니라 불러 보고 고른다(
#   PAISetup#21). 후보마다 해석기에게 `sys.executable` 을 물어 런처 · 심볼릭 링크 뒤의 진짜 자리를 따고, 그 곁의 pythonw.exe 가
#   있고 WindowsApps 껍데기가 아닐 때만 고른다.
# ⚠ **런처 곁의 pythonw.exe 를 와치독에 박지 않는다** — `Get-Command` 가 잡는 첫 번째는 스토어 껍데기나 Python Manager 런처일 수
#   있고, 런처는 진짜 해석기를 자식으로 띄우고 자신도 남아 두 겹으로 선다 — 자식이 죽어도 껍데기가 남아 와치독이 안 되살린다.
function Get-RealPythonW {
  $candidates = @()
  $pyCmds = @(Get-Command python, python3, py -All -ErrorAction SilentlyContinue | Select-Object -ExpandProperty Source -Unique)
  if ($pyCmds) { $candidates += $pyCmds }
  $candidates += @(Get-ChildItem "$env:LOCALAPPDATA\Programs\Python\Python3*\python.exe" -ErrorAction SilentlyContinue | Select-Object -ExpandProperty FullName)
  $candidates += @(Get-ChildItem "$env:ProgramFiles\Python3*\python.exe" -ErrorAction SilentlyContinue | Select-Object -ExpandProperty FullName)
  $candidates += @(Get-ChildItem "$env:LOCALAPPDATA\Python\*\python.exe" -ErrorAction SilentlyContinue | Select-Object -ExpandProperty FullName)

  foreach ($c in ($candidates | Select-Object -Unique)) {
    if (-not $c -or -not (Test-Path -LiteralPath $c)) { continue }
    $real = $null
    try { $out = & $c -c "import sys; print(sys.executable)" 2>$null } catch { }
    if ($LASTEXITCODE -eq 0 -and $out) {
      $real = ($out | Select-Object -First 1).Trim()
    }

    if ($real -and (Test-Path -LiteralPath $real)) {
      $candPyw = Join-Path (Split-Path $real -Parent) 'pythonw.exe'
      if ((Test-Path -LiteralPath $candPyw) -and ($candPyw -notlike '*\Microsoft\WindowsApps\*')) {
        return $candPyw
      }
    }
  }
  return $null
}

# ── 판 번호는 두 칸이다 — **상류 판과 우리 판을 안 섞는다** ─────────────────
# 프록시 파일의 글에서 `VERSION_UPSTREAM` · `VERSION_OURS` 를 정수 둘 `@(상류, 우리)` 로 낸다 — 없는 칸은 0 이다. `VERSION` 한 칸만
#   든 기존 프록시는 0 · 0 이 되어 새 판이 늘 이긴다 — 갈아 끼우는 쪽으로 기운다(반대로 두면 기존 프록시가 영영 안 바뀐다).
# ⚠ **점 찍힌 한 줄(`15.4`)을 크기로 견주지 않는다** — 문자열로 견주면 `"9" -ge "10"` 이 참이고, `[version]` 으로 넘기면 정수 한
#   칸(`18`)이 `18.0` 으로 읽혀 낡은 것이 새것으로 보인다. 두 수를 각각 정수로 읽어 위 칸부터 차례로 견준다.
function Get-ProxyVer([string]$text) {
  $up = 0; $ours = 0
  $mu = [regex]::Match($text, '(?m)^VERSION_UPSTREAM\s*=\s*(\d+)')
  $mo = [regex]::Match($text, '(?m)^VERSION_OURS\s*=\s*(\d+)')
  if ($mu.Success) { $up = [int]$mu.Groups[1].Value }
  if ($mo.Success) { $ours = [int]$mo.Groups[1].Value }
  return @($up, $ours)
}

# 도는 프록시가 `/health` 로 낸 판(`version`)을 같은 두 수로 읽는다 — `33.7` 꼴이면 @(33, 7), 기존 프록시의 정수 한 칸이나 못 읽은 글은
#   @(0, 0)이라 늘 낡은 판으로 친다(위와 같은 쪽으로 기운다).
function ConvertFrom-ProxyHealthVer([string]$Version) {
  $m = [regex]::Match($Version, '^(\d+)\.(\d+)$')
  if ($m.Success) { return @([int]$m.Groups[1].Value, [int]$m.Groups[2].Value) }
  return @(0, 0)
}

# 두 수 판(`Get-ProxyVer` · `ConvertFrom-ProxyHealthVer` 의 꼴)이 다른 판 이상인가 — 위 칸부터 차례로 견준다.
function Test-ProxyVerAtLeast($Have, $Want) {
  return (($Have[0] -gt $Want[0]) -or (($Have[0] -eq $Want[0]) -and ($Have[1] -ge $Want[1])))
}

#endregion 도구별 · 로컬 프록시
