#region 도구별 · 브라우저 MCP — 고른 도구에 우리 크로미움을 물린 playwright MCP 를 달고 안 고른 도구에서 걷는다

# 고른 제품 키 → 어댑터(`browser-mcp.py`)의 도구 이름. 표 밖의 제품은 브라우저 MCP 와 무관하다.
$BrowserMcpHosts = [ordered]@{ claude = 'claude'; codex = 'codex'; antigravity = 'agy'; copilot = 'copilot' }
# 브라우저 받기(`get-browser.sh`)의 울타리(초) — 받는 것이 크로미움 스냅숏 하나(수백 MB)라 느린 회선에서도 끝나는 값이다.
#   넘기면 노랑으로 남기고 잇는다 — 어댑터는 브라우저가 없으면 안 단다.
$BrowserGetCap = 900
# 끝 검증의 어댑터 `check` 의 울타리(초) — 그 안에서 도는 실행기 확인 판이 제 울타리 120 초를 들고, 넘기면 나무째 끊는 데 15 초를
#   더 쓴다. 등록 파일 읽기는 순간이다. 넘기면 [?] 다.
$BrowserMcpCheckCap = 240

# Git Bash — 짐의 bash 몸통(브라우저 받기 · 「설정 저장소」 걸음의 심기)을 부르는 자리들이 같이 찾는다. 못 찾으면 빈 값.
function Find-GitBash {
  @("$env:ProgramFiles\Git\bin\bash.exe", "$env:LOCALAPPDATA\Programs\Git\bin\bash.exe") |
    Where-Object { Test-Path -LiteralPath $_ } | Select-Object -First 1
}

# 어댑터를 한 번 부른다 — `@{ Rc; Lines }`(-2 는 `$CapSec` 을 넘겨 나무째 거뒀다). 줄 계약은 어댑터의 머리말이 든다.
#   install · remove 는 어댑터가 도구 CLI 마다 제 울타리를 두르므로 울타리 없이 부르고, 줄을 받는 즉시 `$OnLine`(번역 손)으로 찍는다 —
#   안 주면 조용히 받기만 한다. `check`(울타리를 준 부름)는 늘 조용하다.
function Invoke-BrowserMcp([string]$Adapter, [string[]]$AdapterArgs, [int]$CapSec = 0, [scriptblock]$OnLine) {
  $log = [IO.Path]::GetTempFileName()
  $pyArgs = @('-X', 'utf8', $Adapter) + $AdapterArgs
  $rc = if ($CapSec -gt 0) { Invoke-LoggedCapped 'python' $pyArgs $log $CapSec -Quiet }
        else { Invoke-Logged 'python' $pyArgs $log $OnLine -Quiet:(-not $OnLine) }
  $lines = @(Get-Content -LiteralPath $log -Encoding UTF8 -ErrorAction SilentlyContinue | ForEach-Object { "$_".Trim() } | Where-Object { $_ })
  Remove-Item -LiteralPath $log, "$log.err" -ErrorAction SilentlyContinue
  return @{ Rc = $rc; Lines = $lines }
}

# 어댑터의 install · remove 줄 하나를 이 설치기의 꼴로 찍는다. SKIP 은 노랑 — 꾸러미나 브라우저가 없어 안 단 것이라, 그 까닭
#   (「CLI」 걸음의 playwright 줄 · 위 브라우저 받기 줄)이 이미 찍혔다. 꼴 밖의 줄(CHANGED= · 파이썬이 못 뜬 까닭)은 안 찍는다 —
#   진 판은 `Show-BrowserMcpLines` 가 종료 값으로 센다.
# `CHANGE=<도구> <동사>` 는 한국어 한 줄로 옮긴다 — 동사 목록은 어댑터 머리말의 줄 계약이 든다. 그대로 찍으면 `codex timeout` 처럼
#   「시간을 넘겼다」로 읽힌다(뜻은 「도구 시간 한도를 맞췄다」다). 모르는 동사는 그대로 낸다.
function Show-BrowserMcpLine([string]$Label, [string]$Line) {
  $hostName = @{ claude = 'Claude'; codex = 'Codex'; agy = 'agy'; copilot = 'Copilot' }
  $verb = @{ add = ' 에 등록함'; readd = ' 에 다시 등록함'; fix = ' 등록을 수정함'; remove = ' 에서 제거함'
             timeout = ' 의 도구 시간 제한(tool_timeout_sec)을 설정함' }
  $ln = "$Line".Trim()
  if ($ln -like 'CHANGE=*') {
    $c = $ln.Substring('CHANGE='.Length)
    $say = if ($c -match '^(\S+) (\S+)$' -and $verb.ContainsKey($Matches[2])) {
      $h = if ($hostName.ContainsKey($Matches[1])) { $hostName[$Matches[1]] } else { $Matches[1] }
      "$h$($verb[$Matches[2]])"
    } else { $c }
    Write-Host "  $Label — $say" -ForegroundColor Green
  }
  elseif ($ln -like 'WARN=*')  { Write-Host "  ! $Label — $($ln.Substring('WARN='.Length))" -ForegroundColor Yellow }
  elseif ($ln -like 'SKIP=*')  { Write-Host "  ! $Label — 등록하지 않음: $($ln.Substring('SKIP='.Length))" -ForegroundColor Yellow }
  elseif ($ln -like 'ERROR=*') { Write-Host "  ! $Label — $($ln.Substring('ERROR='.Length))" -ForegroundColor Yellow }
}

# 어댑터 한 번의 끝 — ERROR 가 있거나 종료 값이 0 이 아니면 `Add-RowFail` 로 세고, 바꾼 것도 경고도 없으면 「이미 맞다」를 찍는다.
#   `-Replay` 는 줄을 흘리지 않고 받은 판이 쓴다 — 모은 줄을 여기서 `Show-BrowserMcpLine` 으로 다시 옮겨 찍는다.
function Show-BrowserMcpLines([string]$Label, $Result, [switch]$Replay) {
  if ($Replay) { foreach ($ln in @($Result.Lines)) { Show-BrowserMcpLine $Label $ln } }
  if ($Result.Rc -ne 0 -or @($Result.Lines | Where-Object { $_ -like 'ERROR=*' }).Count) {
    Add-RowFail $SideParts.Browser "$Label 실패 (종료 코드 $($Result.Rc))"
  } elseif ($Result.Lines -contains 'CHANGED=0' -and -not @($Result.Lines | Where-Object { $_ -match '^(WARN|SKIP)=' }).Count) {
    Write-Host "  $Label — 이미 설정됨"
  }
}

# 끝 검증 한 칸 — 어댑터의 `check` 를 한 번 부른다: 고른 도구의 등록 꼴 · 안 고른 도구에 우리 등록이 없나 · 실행기를 MCP 로
#   띄워 이동 · 그림 한 장(「우리 크로미움이 여기서 뜨나」 — 띄우는 꼴이 지난번에 뜬 꼴과 다를 때만 · 같으면 `LIVE=same`). 0 맞다 `[O]` ·
#   1 어긋났다 `[X]` · 2 못 쟀다 `[?]`.
function Get-BrowserMcpCheck([string]$Adapter, [string[]]$Picked, [string[]]$Unpicked) {
  $name = '브라우저 MCP'
  if (-not (Test-Path -LiteralPath $Adapter -PathType Leaf)) { return @{ Name = "$name (씨앗에 등록 도구가 없음: $Adapter)"; Ok = $false } }
  $hostArgs = @()
  foreach ($h in $Picked)   { $hostArgs += @('--host', $h) }
  foreach ($h in $Unpicked) { $hostArgs += @('--gone', $h) }
  $r = Invoke-BrowserMcp $Adapter (@('check') + $hostArgs) $BrowserMcpCheckCap
  if ($r.Rc -eq -2) {
    Add-ProbeOverflow 'browser-mcp.py check' $BrowserMcpCheckCap
    return @{ Name = $name; State = 'unmeasured'; Probe = 'browser-mcp.py check'; Why = "${BrowserMcpCheckCap}초 안에 안 끝나" }
  }
  $said = @($r.Lines | Where-Object { $_ -match '^(DIFF|UNMEASURED)=' -or $_ -like 'LIVE=fail*' } | ForEach-Object { $_ -replace '^[A-Z]+=', '' })
  $live = @($r.Lines | Where-Object { $_ -like 'LIVE=ok*' } | ForEach-Object { $_.Substring('LIVE=ok '.Length) }) | Select-Object -First 1
  $same = @($r.Lines | Where-Object { $_ -like 'LIVE=same*' }).Count
  if ($r.Rc -eq 0 -and -not $live -and $same) { return @{ Name = "$name (등록 정상 · 실행 방식이 지난번 확인과 같아 브라우저를 다시 띄우지 않음)"; Ok = $true } }
  if ($r.Rc -eq 0) { return @{ Name = "$name (등록 정상 · 브라우저 실행 확인$(if ($live) { " — $live" }))"; Ok = $true } }
  if ($r.Rc -eq 2) { return @{ Name = "$name ($($said -join ' · '))"; State = 'unmeasured'; Probe = 'browser-mcp.py check'; Why = '끝까지 확인하지 못해' } }
  $why = if ($said.Count) { $said -join ' · ' } elseif ($r.Rc -eq -1) { 'python 을 실행하지 못함' } else { "종료 $($r.Rc)" }
  return @{ Name = "$name ($why)"; Ok = $false }
}

#endregion 도구별 · 브라우저 MCP
