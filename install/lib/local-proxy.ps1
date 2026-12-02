#region 도구별 · 로컬 프록시 — 살았나 · 문을 여나 재고, 끄고, 돌릴 파이썬과 판 번호를 가린다

# 로컬 프록시의 건강 답(JSON)을 3초 안에 받아 낸다 — 못 받으면 `$null`.
function Get-ProxyHealth([string]$Url) {
  try { return Invoke-RestMethod -Uri $Url -TimeoutSec 3 } catch { return $null }
}

# 게이트웨이가 prefill(assistant 로 끝나는 메시지)을 받아 주나 — `<Base>/v1/messages` 에 보내 HTTP 코드를 낸다(못 갔으면 0).
# ⚠ **횟수 · 틈은 매개변수로 받고(기본값은 `$DoorTries` · `$DoorGapMs`) 한 번 아래로 안 내린다** — 값이 안 선 자리에서 루프가 한
#   번도 안 돌면 요청 없이 0 이 나와, 「못 닿았다」와 「안 물어봤다」가 같은 값이 된다.
function Test-PrefillDoor([string]$Base, [string]$Token, [string]$Model,
                          [int]$Tries = $DoorTries, [int]$GapMs = $DoorGapMs) {
  if ($Tries -lt 1) { $Tries = 1 }
  $body = @{ model = $Model; max_tokens = 8
             messages = @(@{ role = 'user'; content = 'hi' }, @{ role = 'assistant'; content = 'prefill' }) } |
          ConvertTo-Json -Depth 5 -Compress
  $hdr = @{ 'x-api-key' = $Token; 'Authorization' = "Bearer $Token"; 'anthropic-version' = '2023-06-01' }
  # 다시 묻나는 받은 것의 뜻이 정한다 — 게이트웨이가 prefill 을 두고 판정한 것(200 열렸다 · 4xx 거절했다)이면 멈추고, 그 판정에
  #   닿지도 못한 것(5xx 상류가 끊었다 · 429 한도라 돌려보냈다 · 0 못 갔다)만 다시 묻는다.
  # ⚠ **429 밖의 4xx 를 다시 묻지 않는다** — 400 이 이 검사가 찾는 그 결함이라(결정 0041) 재시도로 덮으면 재는 자가 제가 재려던 것을
  #   지운다. 늦게 빨강인 편이 가짜 초록보다 낫다. 429 는 판정이 아니라 「아직 못 물었다」라 끝 검증이 [?] 로 찍는다.
  $code = 0
  for ($i = 1; $i -le $Tries; $i++) {
    if ($i -gt 1) { Start-Sleep -Milliseconds $GapMs }
    try {
      $r = Invoke-WebRequest -Uri ($Base.TrimEnd('/') + '/v1/messages') -Method Post -Headers $hdr `
             -ContentType 'application/json' -Body ([Text.Encoding]::UTF8.GetBytes($body)) -TimeoutSec 120 -UseBasicParsing
      $code = [int]$r.StatusCode
    } catch {
      $code = 0
      try { $code = [int]$_.Exception.Response.StatusCode } catch { }
    }
    if (-not (($code -eq 0) -or ($code -eq 429) -or ($code -ge 500))) { break }
  }
  return $code
}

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
    # 포트를 안 듣는 남은 프로세스(죽은 자식의 부모 껍데기 등)도 끈다 (#21)
    if ($Leaf) {
      Get-CimInstance Win32_Process -Filter "Name='pythonw.exe' or Name='python.exe'" -ErrorAction SilentlyContinue |
        Where-Object { $_.CommandLine -like "*$Leaf*" } |
        ForEach-Object { Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue }
    }
    Start-Sleep -Milliseconds 500
  } catch { }
}

# 와치독이 띄울 진짜 `pythonw.exe` 자리를 낸다(못 찾으면 `$null`) — 파이썬은 존재가 아니라 불러 보고 고른다(결정 0028 · #51 · #75 ·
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
#   든 옛 프록시는 0 · 0 이 되어 새 판이 늘 이긴다 — 갈아 끼우는 쪽으로 기운다(반대로 두면 옛 프록시가 영영 안 바뀐다).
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

# 도는 프록시가 `/health` 로 낸 판(`version`)을 같은 두 수로 읽는다 — `33.7` 꼴이면 @(33, 7), 옛 프록시의 정수 한 칸이나 못 읽은 글은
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
