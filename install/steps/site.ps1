# 걸음 「사내 연결」의 몸 — 설치기(`install.ps1`)가 이 걸음의 문 · 경계 안에서 점으로 싣는다. 층 · 하는 일 · 앞에서 받는 것 ·
#   안 하는 것은 설치기의 걸음 머리가 든다. 설치기와 한 범위에서 돌아 설치기의 값 · 손을 그대로 쓰고, 지은 값을 뒤 걸음에 남긴다.

Assert-StepsDone 'keys'   # 자리(`$useGateway`)와 심은 주소 · 키(`$Planted`)로 회사 설정을 심고 걷는다
# ── 로컬 프록시 — **사내에서 Claude Code 와 Codex 가 지나는 문** ─────────────
# 왜 프록시인가 — 게이트웨이에 바로 붙으면 Claude Code 의 Read 그림이 안 실리고 WebSearch 가 0건이며 Opus 5 가 `temperature` ·
#   `top_p` 를 400 으로 거절한다(claude-config #226). Codex 의 내장 검색은 게이트웨이에 없는 경로로 나간다. 다 클라이언트 파일을
#   못 고치는 자리라 사이에 한 겹을 둔다. 안티그래비티는 이 문을 안 지나고 게이트웨이에 바로 붙는다 —
#   프록시가 안 떠도 선다. 프록시가 무엇을 고치고 무엇은 안 건드리는지는 그 폴더의 README 가 든다(`posco/pgpt-proxy/`).
# 프록시는 로그 · pid 를 제 곁에 쓰므로 홈 사본(「공용 자산」 걸음이 까는 `~/.claude/posco/`)에서 바로 띄우지 않고 실행 폴더로
#   복사해 띄운다. 로그인마다 띄우는 것은 작업 스케줄러의 감시 작업(`$ProxyTaskName`)이고, 사용자 Run 키 등록은 걷는다.
# ⚠ **이미 도는 것을 함부로 안 죽인다.** 동료 설치본이 같은 프록시를 같은 포트에 띄워 둔 PC 가 있다. `/health` 의 판이 이 판
#   이상이면 그대로 쓰고, 낡았으면 그 포트를 잡은 파이썬만 끄고 새로 띄운다.
# 포트 · 주소는 심은 `ANTHROPIC_BASE_URL` 에서 판다 — 파일에 못박힌 18901 을 여기 또 적으면 사본이다.

$proxyHealthUrl = $null
if ($wantProxy) {
  Write-Host ''
  Write-Host '  로컬 프록시' -ForegroundColor Cyan
  $proxySrc = Join-Path $Here $proxyRel
  $baseUrl  = $Planted['ANTHROPIC_BASE_URL']
  if (-not (Test-Path -LiteralPath $proxySrc)) {
    Write-Host "  ! 프록시 파일이 이 폴더에 없음 — $proxyRel" -ForegroundColor Red
    $Fails.Add('로컬 프록시 (파일 없음)')
  } elseif (-not $baseUrl) {
    Write-Host '  ! ANTHROPIC_BASE_URL 이 설정되지 않아 프록시 주소를 알 수 없음' -ForegroundColor Red
    $Fails.Add('로컬 프록시 (주소 없음)')
  } else {
    $u = $null
    try { $u = [Uri]$baseUrl } catch { }
    if (-not $u -or -not $u.IsLoopback) {
      # 주소가 루프백이 아니면 프록시를 띄워도 아무도 안 지난다 — 세우지 않고 말한다.
      Write-Host "  ! ANTHROPIC_BASE_URL 이 루프백 주소가 아님 ($baseUrl) — 프록시를 실행하지 않음" -ForegroundColor Yellow
      Write-Host '     프록시를 거치려면 설정 파일의 주소를 127.0.0.1 로 지정하세요 (결정 0041)'
    } else {
      $proxyHealthUrl = "http://$($u.Host):$($u.Port)/health"
      $pyw = Get-RealPythonW
      if (-not $pyw -or -not (Test-Path -LiteralPath $pyw)) {
        Write-Host '  ! pythonw.exe 를 찾지 못함 — 위 「프로그램」 단계의 Python 설치 결과를 먼저 확인하세요' -ForegroundColor Red
        $Fails.Add('로컬 프록시 (Python 없음)')
      } else {
        # 실행 폴더에 둘 프록시 판을 고른다 — 우리 판과 이미 놓인 더 높은 판 가운데
        # 남기는 이름 — `$keepPair` · `$ourVer` · `$proxyDir` · `$proxyPath` · `$setPair` · `$setVer` · `$watchdogPath` · `$watchdogSrc`
        function Select-ProxyVersion {
        $proxyDir  = Join-Path $env:LOCALAPPDATA $ProxyDirName
        $proxyPath = Join-Path $proxyDir $ProxyFile
        $ourPair = Get-ProxyVer (Get-Content -LiteralPath $proxySrc -Raw -Encoding UTF8)
        $ourVer = '{0}.{1}' -f $ourPair[0], $ourPair[1]
        $watchdogSrc = Join-Path (Split-Path $proxySrc -Parent) 'watchdog.ps1'
        $watchdogPath = Join-Path $proxyDir 'watchdog.ps1'

        # ⚠ **판을 쓰기 앞에 견준다** — 실행 폴더에 둘 것은 그 폴더의 파일과 이 짐의 것 가운데 새 판이다. 견주기 전에 베끼면, 더 옛
        #   짐(남은 zip · 기존 바탕화면 폴더)을 직접 돌린 PC 에서 실행 폴더가 기존 설치본으로 덮여 감시자가 다음에 띄우는 것이 기존 설치본이 된다.
        #   도는 판은 끌지만 가른다 — 실행 폴더에 남을 판보다 낡았을 때만 끄고 그 판으로 새로 띄운다. 도는 판이 더 새로워도 실행 폴더는
        #   이 가름대로 둔다(감시자가 다시 띄울 것은 실행 폴더의 파일이다). 프록시와 감시자는 한 짐에서 온 짝이라 함께 둔다 — 실행 폴더의
        #   판을 두는 판은 감시자가 없을 때만 이 짐의 것을 놓는다.
        $keepPair = $null
        if (Test-Path -LiteralPath $proxyPath -PathType Leaf) {
          $diskPair = $null
          try { $diskPair = Get-ProxyVer (Get-Content -LiteralPath $proxyPath -Raw -Encoding UTF8) } catch { $diskPair = $null }
          if ($diskPair -and (($diskPair[0] -gt $ourPair[0]) -or (($diskPair[0] -eq $ourPair[0]) -and ($diskPair[1] -gt $ourPair[1])))) {
            $keepPair = $diskPair
          }
        }
        $setPair = if ($keepPair) { $keepPair } else { $ourPair }
        $setVer  = '{0}.{1}' -f $setPair[0], $setPair[1]
        }
        . Select-ProxyVersion
        # 떠 있는 프록시가 고른 판 이상인가 재서, 띄울지 · 낡은 것을 끌지 정한다
        # 남기는 이름 — `$proxyStale` · `$runVer` · `$start`
        function Test-ProxyUpToDate {
        $up = Get-ProxyHealth $proxyHealthUrl
        $start = $true
        $proxyStale = $false
        if ($up) {
          # 도는 판이 낸 `version` — `15.4` 꼴이거나, 이전 프록시 판의 정수 하나다(`ConvertFrom-ProxyHealthVer` 가 둘 다 받는다).
          $runVer = [string]$up.version
          if (Test-ProxyVerAtLeast (ConvertFrom-ProxyHealthVer $runVer) $setPair) {
            Write-Host "  이미 실행 중 — v$runVer · 그대로 사용"
            $start = $false
          } else {
            $proxyStale = $true
          }
        }
        }
        . Test-ProxyUpToDate
        # 실행 폴더에 고른 판의 프록시 · 감시 파일을 놓는다
        # 남기는 이름 — 없음
        function Copy-ProxyFiles {
        New-Item -ItemType Directory -Path $proxyDir -Force | Out-Null
        if ($keepPair) {
          Write-Host "  실행 폴더 — $proxyDir (실행 폴더의 버전 v$setVer 이 설치 패키지의 v$ourVer 보다 새로워 덮어쓰지 않음)"
          if (-not (Test-Path -LiteralPath $watchdogPath) -and (Test-Path -LiteralPath $watchdogSrc)) {
            Copy-Item -LiteralPath $watchdogSrc -Destination $watchdogPath -Force
          }
        } else {
          Copy-Item -LiteralPath $proxySrc -Destination $proxyPath -Force
          if (Test-Path -LiteralPath $watchdogSrc) {
            Copy-Item -LiteralPath $watchdogSrc -Destination $watchdogPath -Force
          }
          Write-Host "  실행 폴더 — $proxyDir (v$ourVer)"
        }
        }
        . Copy-ProxyFiles
        # ⚠ **새 파일을 놓은 뒤에 끈다** — 감시 작업(`$ProxyTaskName`)은 5초마다 프록시가 안 돌면 실행 폴더의 파일로 다시 띄운다. 끄고
        #   나서 베끼면 그 틈에 깬 감시자가 기존 파일을 띄우고, 이 판이 띄운 새 판은 포트를 기다리다(프록시의 bind 재시도 15초) 물러난다.
        # 남기는 이름 — 없음
        function Start-ProxyAtVersion {
        if ($proxyStale) {
          Write-Host "  이전 버전 프록시 v$runVer 실행 중 — 종료하고 v$setVer 로 다시 실행합니다"
          Stop-ProxyOnPort $u.Port $ProxyFile
        }
        if ($start) {
          # 실행 폴더의 판(`$setPair`)이 도는 것을 봐야 띄웠다고 한다 — 떴나만 보면 기존 설치본이 그 포트를 쥔 채 초록이 된다. 기존 설치본이 보이면
          #   한 번 더 끄고 띄운다(이 판이 띄운 새 프로세스도 명령줄로 같이 꺼진다). 한 판의 기다림은 프록시의 bind 재시도(15초)를 넘긴다.
          $up = $null
          $atSet = $false
          for ($round = 1; $round -le 2; $round++) {
            if ($round -gt 1) {
              if ($atSet -or -not $up) { break }   # 다시 띄우는 것은 기존 설치본이 쥔 자리뿐이다 — 아예 안 떴으면 아래 줄이 말한다
              Stop-ProxyOnPort $u.Port $ProxyFile
            }
            Start-Process -FilePath $pyw -ArgumentList ('"' + $proxyPath + '"') -WindowStyle Hidden | Out-Null
            for ($i = 0; $i -lt 40 -and -not $atSet; $i++) {
              Start-Sleep -Milliseconds 500
              $up = Get-ProxyHealth $proxyHealthUrl
              $atSet = [bool]$up -and (Test-ProxyVerAtLeast (ConvertFrom-ProxyHealthVer ([string]$up.version)) $setPair)
            }
          }
          if ($atSet) { Write-Host "  실행함 — $($u.Host):$($u.Port) v$($up.version)" -ForegroundColor Green }
          elseif ($up) {
            $pidSaid = if ($up.pid) { " · PID $($up.pid)" } else { '' }
            Write-Host "  ! 이전 버전 v$($up.version) 이 계속 실행 중 — 종료하지 못함 (포트 $($u.Port)$pidSaid) · 실행 폴더는 v$setVer 라 다음 로그인부터 새 버전이 실행됩니다" -ForegroundColor Red
            $Fails.Add("로컬 프록시 (이전 버전 v$($up.version) 이 계속 실행 중)")
          }
          else {
            Write-Host "  ! 실행되지 않음 — $proxyDir\proxy.log 를 확인하세요 (다른 프로그램이 포트를 쓰고 있을 수 있음)" -ForegroundColor Red
            $Fails.Add('로컬 프록시 (실행 안 됨)')
          }
        }
        }
        . Start-ProxyAtVersion

        # 기존 HKCU\Run\PGPTProxy 일회성 등록은 제거하고, 작업 스케줄러 감시 작업으로 승격한다.
        # 남기는 이름 — 없음
        function Register-ProxyWatchdog {
        $runKey = 'HKCU:\Software\Microsoft\Windows\CurrentVersion\Run'
        try {
          if (Get-ItemProperty -Path $runKey -Name $ProxyRunName -ErrorAction SilentlyContinue) {
            Remove-ItemProperty -Path $runKey -Name $ProxyRunName -ErrorAction SilentlyContinue
            Write-Host "  기존 자동시작 — 제거함 (HKCU Run · $ProxyRunName)"
          }
        } catch { }

        try {
          # ── 이 감시자는 **창을 받을 자리 없이** 선다 ──────────────────────────────
          # ⚠ **`-WindowStyle Hidden` 은 이 자리에서 안 먹는다 — 숨기지 않고 창이 날 자리를 없앤다(`S4U`).** `powershell.exe` 는
          #   콘솔 프로그램이라 띄우는 자리에 콘솔이 붙고, 로그온 와중에는 숨기기가 그 붙임을 못 따라잡는다. `S4U` 는 그 세션에
          #   데스크톱이 없어 콘솔이 붙을 데가 없다(부팅 라인 `AtelierServer` 가 같은 꼴로 돈다).
          # ⚠ **창 핸들을 세어 재지 않는다.** 콘솔 창은 그 프로세스의 `MainWindowHandle` 로 안 올라오는 자리가 있어, 창 집합의
          #   차이로 보면 보이는 창이 떠 있는데도 「새 창 없음」이 나온다. 재려면 자식에게 `GetConsoleWindow` · `IsWindowVisible` 을
          #   직접 묻는다.
          # 이 감시자는 화면에 쓸 것이 없다 — 5초마다 프록시 생존만 보고 사유는 `watchdog.log` 에 적는다. 창이 남으면 내용 없이 안
          #   닫히는 창이 되어, 로그아웃까지 끝나기를 기다리는 창으로 읽힌다.
          $action = New-ScheduledTaskAction -Execute "powershell.exe" `
                      -Argument "-NoProfile -NonInteractive -ExecutionPolicy Bypass -File `"$watchdogPath`" -ProxyPath `"$proxyPath`" -PythonPath `"$pyw`""
          $trigger = New-ScheduledTaskTrigger -AtLogOn -User $env:USERNAME
          $principal = New-ScheduledTaskPrincipal -UserId $env:USERNAME -LogonType S4U -RunLevel Limited
          $settings = New-ScheduledTaskSettingsSet -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -StartWhenAvailable `
                        -RestartCount 999 -RestartInterval (New-TimeSpan -Minutes 1) -ExecutionTimeLimit ([TimeSpan]::Zero)

          Register-ScheduledTask -TaskName $ProxyTaskName -Action $action -Trigger $trigger `
                                 -Principal $principal -Settings $settings `
                                 -Description "PGPT proxy watchdog supervisor" -Force | Out-Null
          # ⚠ **이미 도는 회차를 거절하는 것은 결함이 아니다 — 그 코드를 보고 작업을 다시 걸지 않는다.** 이 작업은 수명이 무한
          #   (`ExecutionTimeLimit` 0)이고 겹침 정책이 `IgnoreNew` 라, 앞 회차가 사는 중에 부르면 「요청을 거부했습니다」
          #   (`0x800710E0`)가 마지막 결과로 남는다 — 규칙대로 물러난 것이고 감시자는 멀쩡히 돈다.
          Start-ScheduledTask -TaskName $ProxyTaskName -ErrorAction SilentlyContinue
          Write-Host "  감시 작업 — 로그인할 때마다 창 없이 실행되도록 등록하고 시작함 (작업 스케줄러 · $ProxyTaskName)" -ForegroundColor Green
        } catch {
          Write-Host "  ! 감시 작업 스케줄러 등록 실패 — $(Say-Why $_)" -ForegroundColor Red
          $Fails.Add('로컬 프록시 (감시 작업)')
        }
        }
        . Register-ProxyWatchdog
      }
    }
  }
}

# ── Codex · 안티그래비티 설정 — **Codex 는 틀에서 파생한다** ─────────────
# 값을 여기 안 적는다 — 값 파일이 가리키는 틀(`#codex-config`)이 회사가 실제로 쓰는 설정의 사본이라, 틀을 고치면 설치가 따라온다.
# ⚠ **사람 것을 안 덮는다.** Codex 는 틀의 자리만 틀의 값으로 맞춘다(씨앗의 `codex-config-merge.py` — 무엇을 어떻게
#   맞추나는 그 머리말이 든다). 그 파일에는 Codex 가 적는 훅 · 폴더 신뢰와 사람 키도 살아, 통째로 갈면 그것이 사라진다.
#   파일이 없을 때만 틀을 그대로 쓴다.
# ⚠ **문에 두 제품을 다 적는다 — 안티그래비티가 이 칸 안에 산다.** 문이 Codex 만 물으면 안티그래비티만 켠
#   자리에서 칸이 통째로 건너뛰어지는데, 끝의 검증은 `$wantAgy` 로 따로 물어 그 항목이 늘 빨갛게 끝난다.
# 이 판이 회사 키로 안 세우는 도구는 사내에서 심은 연결을 걷는다 — 아래 「안 세우는 도구」 칸이 까닭을 든다.
if ($useGateway -and ($wantCodex -or $wantAgy)) {
  Write-Host ''
  # 제목은 이번에 실제로 서는 것만 든다 — 안 켠 제품 이름을 부르면 그것도 깔린 줄로 읽힌다.
  $cfgWho = @()
  if ($wantCodex)  { $cfgWho += 'Codex' }
  if ($wantAgy)    { $cfgWho += '안티그래비티' }
  Write-Host ('  ' + ($cfgWho -join ' · ') + ' 설정') -ForegroundColor Cyan
  $noBom = New-Object Text.UTF8Encoding($false)
  # Codex config.toml 을 회사 틀에 맞춘다
  # 남기는 이름 — 없음
  function Sync-CodexCompanyConfig {
  if ($wantCodex) {
    $src = Join-Path $Here $codexTpl
    $dst = $CodexCfg
    # python 은 병합기를 부를 갈래에서만 세 값으로 묻는다 — 못 잰 것을 「python 없음」 빨강으로 읽지 않는다
    $cmPython = if ((Test-Path -LiteralPath $src) -and (Test-Path -LiteralPath $dst) -and (Test-Path -LiteralPath $CodexCfgMerge)) { Measure-Runs 'python' '--version' } else { '' }
    if (-not (Test-Path -LiteralPath $src)) {
      Write-Host "  ! Codex 설정 템플릿이 이 폴더에 없음 — $codexTpl" -ForegroundColor Red
      $Fails.Add('Codex 설정 (템플릿 없음)')
    } elseif (-not (Test-Path -LiteralPath $dst)) {
      $w = Write-FileSafely $dst ($noBom.GetBytes([string](Get-Content -LiteralPath $src -Raw -Encoding UTF8))) $null
      if ($w.Did -ceq 'written') { Write-Host '  Codex config.toml — 템플릿으로 저장함 (키는 파일이 아니라 OPENAI_API_KEY 에서 읽음)' -ForegroundColor Green }
      elseif ($w.Did -ceq 'raced' -or $w.Did -ceq 'overrun' -or $w.Did -ceq 'linked') { Write-Host "  ! Codex config.toml — $($w.Why) · 현재 내용 유지 (다음 설치에서 템플릿 항목을 맞춤)" -ForegroundColor Yellow }
      else { Write-Host "  ! Codex config.toml — 템플릿으로 저장하지 못함 ($($w.Why))" -ForegroundColor Red; $Fails.Add('Codex 설정 (템플릿 저장 실패)') }
    } elseif (-not (Test-Path -LiteralPath $CodexCfgMerge)) {
      Write-Host "  ! Codex config.toml — 템플릿 병합 도구가 이 폴더에 없어 변경하지 않음 ($CodexCfgMerge)" -ForegroundColor Red
      $Fails.Add('Codex 설정 (템플릿 병합 도구 없음)')
    } elseif ($cmPython -eq 'unmeasured') {
      Add-UnmeasuredStep 'Codex config.toml 템플릿 적용' 'python --version' '적용도 건너뛰기도 하지 않음'
    } elseif ($cmPython -ne 'yes') {
      Write-Host '  ! Codex config.toml — python 이 실행되지 않아 템플릿을 적용하지 못함 (변경하지 않음)' -ForegroundColor Red
      $Fails.Add('Codex 설정 (python 없음)')
    } else {
      $cmLog = [IO.Path]::GetTempFileName()
      $cmRc = Invoke-Logged 'python' @('-X', 'utf8', $CodexCfgMerge, '--config', $dst, '--template', $src) $cmLog
      $cmOut = @(Get-Content -LiteralPath $cmLog -Encoding UTF8 -ErrorAction SilentlyContinue |
                 ForEach-Object { "$_".Trim() } | Where-Object { $_ })
      if ($cmRc -ne 0) {
        Write-Host '  ! Codex config.toml — 템플릿을 적용하지 못함 · 파일은 그대로입니다. 마지막 출력:' -ForegroundColor Red
        Show-Log $cmLog
        $Fails.Add('Codex 설정 (템플릿 병합 실패)')
      } elseif ($cmOut -contains 'CHANGED=1') {
        $cmSet = @($cmOut | Where-Object { $_ -like 'SET=*' } | ForEach-Object { $_.Substring('SET='.Length) })
        Write-Host "  Codex config.toml — 템플릿 항목을 적용함 ($($cmSet -join ' · ')) · 다른 키와 표는 그대로 유지" -ForegroundColor Green
        $cmBak = @($cmOut | Where-Object { $_ -like 'BACKUP=*' }) | Select-Object -First 1
        if ($cmBak) { Write-Host "     변경 전 파일은 $($cmBak.Substring('BACKUP='.Length)) 에 백업함" }
      } else {
        Write-Host '  Codex config.toml — 이미 설정됨'
      }
      Remove-Item -LiteralPath $cmLog -ErrorAction SilentlyContinue
    }
  }
  }
  . Sync-CodexCompanyConfig
  # ── 안티그래비티 — **로그인 대신 회사 키로 세운다** ─────────
  # 손잡이는 확장이 아니라 `agy` 가 든다 — 확장 설정에는 주소 자리가 없고, `agy` 는 `modelProvider: "gemini"` 를 두고
  #   `GEMINI_API_KEY` 를 환경에 두면 로그인 없이 서며 `GOOGLE_GEMINI_BASE_URL` 로 주소를 돌린다(`agy` 체인지로그).
  # ⚠ **키를 이 파일에 안 쓴다**(PAISetup #2) — 평문 키는 새는 자리만 늘린다. `agy` 는 `GEMINI_API_KEY` 를 환경에서 읽고,
  #   「회사 키의 다른 이름 둘」 칸이 그 이름을 이미 심는다. 여기 쓸 것은 인증 방식 한 줄뿐이다.
  # 주소도 여기 안 쓴다 — `agy` 는 `GOOGLE_GEMINI_BASE_URL` 을 환경에서 읽어 「값 파일이 든 나머지 이름」 칸이 심은 값을 그대로
  #   본다. 파일에 또 적으면 같은 사실이 두 자리에 산다.
  # 사람 것은 둔다 — 우리가 더하는 것은 `modelProvider` 하나다. 그 줄을 지우면 로그인 갈래로 돌아간다(`agy` 문서).
  # 남기는 이름 — 없음
  function Set-AgyCompanyProvider {
  if ($wantAgy) {
    $dst = $AgyCfg
    $a = $null
    $agyOld = $null
    $agyBroken = $false
    if (Test-Path -LiteralPath $dst) {
      try { $agyOld = [IO.File]::ReadAllBytes($dst); $agyText = Read-TextOf $agyOld; if ($agyText.Trim()) { $a = $agyText | ConvertFrom-Json } } catch {
        Write-Host '  ! 안티그래비티 settings.json 을 읽지 못함 (형식 오류) — 변경하지 않음' -ForegroundColor Red
        $Fails.Add('안티그래비티 설정 (settings.json 형식 오류)')
        $agyBroken = $true
      }
    } else { $a = [pscustomobject]@{} }
    if (-not $agyBroken) {
      # 맞나는 그 키 하나를 보고 가른다 — 통째 JSON 글을 견주지 않는다. `Add-Member -Force` 는 있던 키를 지우고 끝에 다시 붙여, 값이
      #   같아도 그 키가 끝이 아니면 글이 달라져 매번 다시 쓰게 된다. 있으면 그 자리에서 값만 고쳐 사람 키의 차례를 둔다.
      if ($null -eq $a) { $a = [pscustomobject]@{} }   # 빈 파일은 `ConvertFrom-Json` 이 아무것도 안 낸다
      $mp = $a.PSObject.Properties['modelProvider']
      if ($mp -and $mp.Value -is [string] -and $mp.Value -ceq $AgyProvider) {
        Write-Host '  안티그래비티 settings.json — 이미 설정됨'
      } else {
        if ($mp) { $mp.Value = $AgyProvider } else { $a | Add-Member -NotePropertyName 'modelProvider' -NotePropertyValue $AgyProvider }
        $after = $a | ConvertTo-Json -Depth 10
        $w = Write-FileSafely $dst ($noBom.GetBytes($after)) $agyOld
        if ($w.Did -ceq 'written') { Write-Host '  안티그래비티 settings.json — 저장함 (modelProvider · 키와 주소는 환경 변수에서 읽음)' -ForegroundColor Green }
        elseif ($w.Did -ceq 'raced' -or $w.Did -ceq 'overrun' -or $w.Did -ceq 'linked') { Write-Host "  ! 안티그래비티 settings.json — $($w.Why) · 현재 내용 유지 (다음 설치에서 맞춤)" -ForegroundColor Yellow }
        else { Write-Host "  ! 안티그래비티 settings.json 을 저장하지 못함 — $($w.Why)" -ForegroundColor Red; $Fails.Add('안티그래비티 설정 (저장 실패)') }
      }
    }
  }
  }
  . Set-AgyCompanyProvider
}
# ── 안 세우는 도구 — **사내에서 심은 회사 연결을 걷는다** ─────────
# 그 도구를 회사 키로 안 세우는 판(`$wantNeed` 의 그 칸이 거짓 — 사외이거나, 사내에서 그 제품을 껐거나 짐이 `#codex-config` 를 뺐다)은
#   그 연결이 읽는 회사 키 사본이 없다 — 사외는 「사외로 간 자리의 사내 잔재」 칸이, 사내는 「안 세우는 회사 키 이름」 칸이 걷는다.
#   설정 파일의 연결이 남으면 Codex 는 사외에서 닿지 않는 주소로, 사내에서 키 없이 게이트웨이로 가고 agy 는 키가 없어 안 떠, 로그인을
#   해도 안 선다. 그래서 문은 키 사본을 걷는 문과 같은 `$wantNeed` 다 — 다른 문을 물으면 한쪽만 걷힌다.
# ⚠ **우리 값 그대로인 것만 걷는다** — 무엇을 심었나의 기록이 없어 값이 회사 값과 같다는 것이 근거다. Codex 는 병합기의 걷기 판
#   (`--remove-provider` — 무엇을 걷고 무엇을 두나는 그 머리말)이, agy 는 `modelProvider` 가 회사 값이고 남은 키가 회사 키이거나 없을
#   때만(`Test-AgyCompanyLink` — 그 값은 사람의 API 키 갈래이기도 하다). 사람이 고친 값은 두고 그 이름을 댄다. 남은 키를 읽는 것은
#   키 사본을 걷는 칸(「키와 값」)이 이 걸음 앞에 돌아서다.
# 고른 제품을 따로 안 묻는다 — 연결은 파일에 남아 그 도구를 다시 띄우는 날 살아난다. 파일이 없으면 짓지 않는다. 짐에 회사 틀이 없으면
#   무엇이 회사 값인지 몰라 Codex 는 안 건드린다. 그 도구를 다시 회사 키로 세우는 판이 위 칸에서 다시 심는다.
if (-not ($wantNeed['codex'] -and $wantNeed['gemini'])) {   # 둘 가운데 하나라도 회사 키로 안 세운다
  $offCodex = [bool]((-not $wantNeed['codex']) -and $codexTpl -and (Test-Path -LiteralPath $CodexCfg -PathType Leaf))
  $offAgy   = [bool]((-not $wantNeed['gemini']) -and (Test-Path -LiteralPath $AgyCfg -PathType Leaf))
  if ($offCodex -or $offAgy) {
    Write-Host ''
    # 제목은 이번에 걷기를 보는 도구만 든다 — 사내에서 세우는 도구 이름을 부르면 그것도 걷힌 줄로 읽힌다.
    $offWho = @()
    if ($offCodex) { $offWho += 'Codex' }
    if ($offAgy)   { $offWho += '안티그래비티' }
    Write-Host ('  ' + ($offWho -join ' · ') + " 회사 연결 ($OffLinkWhy)") -ForegroundColor Cyan
  }
  # Codex 회사 연결을 걷는다
  # 남기는 이름 — 없음
  function Remove-CodexCompanyLink {
  if ($offCodex) {
    $src = Join-Path $Here $codexTpl
    $ocPython = if ((Test-Path -LiteralPath $src) -and (Test-Path -LiteralPath $CodexCfgMerge)) { Measure-Runs 'python' '--version' } else { '' }
    if (-not (Test-Path -LiteralPath $src)) {
      Write-Host "  ! Codex config.toml — 회사 설정 템플릿이 이 폴더에 없어 회사 연결이 남아 있는지 확인하지 못함 · 변경하지 않음 ($codexTpl)" -ForegroundColor Yellow
    } elseif (-not (Test-Path -LiteralPath $CodexCfgMerge)) {
      Write-Host "  ! Codex config.toml — 템플릿 병합 도구가 이 폴더에 없어 회사 연결을 제거하지 못함 ($CodexCfgMerge)" -ForegroundColor Red
      $Fails.Add('Codex 설정 (템플릿 병합 도구 없음)')
    } elseif ($ocPython -eq 'unmeasured') {
      Add-UnmeasuredStep 'Codex 회사 연결 제거' 'python --version' '제거도 건너뛰기도 하지 않음'
    } elseif ($ocPython -ne 'yes') {
      Write-Host '  ! Codex config.toml — python 이 실행되지 않아 회사 연결을 제거하지 못함 · 남아 있으면 Codex 가 로그인 대신 그 연결을 써서 실패합니다' -ForegroundColor Yellow
    } else {
      $cmLog = [IO.Path]::GetTempFileName()
      $cmRc = Invoke-Logged 'python' @('-X', 'utf8', $CodexCfgMerge, '--config', $CodexCfg, '--template', $src, '--remove-provider') $cmLog
      $cmOut = @(Get-Content -LiteralPath $cmLog -Encoding UTF8 -ErrorAction SilentlyContinue |
                 ForEach-Object { "$_".Trim() } | Where-Object { $_ })
      if ($cmRc -ne 0) {
        Write-Host '  ! Codex config.toml — 회사 연결을 제거하지 못함 · 파일은 그대로입니다. 마지막 출력:' -ForegroundColor Red
        Show-Log $cmLog
        $Fails.Add('Codex 설정 (회사 연결 제거 실패)')
      } else {
        if ($cmOut -contains 'CHANGED=1') {
          $cmUnset = @($cmOut | Where-Object { $_ -like 'UNSET=*' } | ForEach-Object { $_.Substring('UNSET='.Length) })
          Write-Host "  Codex config.toml — 회사 연결을 제거함 ($($cmUnset -join ' · ')) · 다른 키와 표는 그대로 유지" -ForegroundColor Green
          $cmBak = @($cmOut | Where-Object { $_ -like 'BACKUP=*' }) | Select-Object -First 1
          if ($cmBak) { Write-Host "     변경 전 파일은 $($cmBak.Substring('BACKUP='.Length)) 에 백업함" }
        } else {
          Write-Host '  Codex config.toml — 회사 연결 없음'
        }
        $cmKept = @($cmOut | Where-Object { $_ -like 'KEPT=*' } | ForEach-Object { $_.Substring('KEPT='.Length) })
        # 틀과 다른 표는 사람이 고친 것만이 아니다 — 기존 설치본의 틀이 심은 표도 틀의 값이 바뀐 뒤에는 다르다. 그래서 고친 사람을 단정하지
        #   않고 한 판에 한 줄로만 댄다.
        if ($cmKept.Count) {
          Write-Host "  ! Codex config.toml — 회사 제공자 표에 템플릿과 다른 키가 있어 표는 유지 ($($cmKept -join ' · ')) · 사용자가 고쳤거나 이전 버전 템플릿입니다. 맨 위의 회사 제공자 선택(model_provider)은 제거합니다 — 그 표를 고르는 프로필이 있으면 직접 고치세요" -ForegroundColor Yellow
        }
      }
      Remove-Item -LiteralPath $cmLog -ErrorAction SilentlyContinue
    }
  }
  }
  . Remove-CodexCompanyLink
  # agy 회사 연결을 걷는다
  # 남기는 이름 — 없음
  function Remove-AgyCompanyLink {
  if ($offAgy) {
    $a = $null
    $agyOld = $null
    $agyBroken = $false
    try { $agyOld = [IO.File]::ReadAllBytes($AgyCfg); $agyText = Read-TextOf $agyOld; if ($agyText.Trim()) { $a = $agyText | ConvertFrom-Json } } catch {
      Write-Host '  ! 안티그래비티 settings.json 을 읽지 못함 (형식 오류) — 변경하지 않음' -ForegroundColor Red
      $Fails.Add('안티그래비티 설정 (settings.json 형식 오류)')
      $agyBroken = $true
    }
    $mp = if ($a) { $a.PSObject.Properties['modelProvider'] } else { $null }
    if (Test-AgyCompanyLink $a) {
      $a.PSObject.Properties.Remove('modelProvider')
      $w = Write-FileSafely $AgyCfg ((New-Object Text.UTF8Encoding($false)).GetBytes(($a | ConvertTo-Json -Depth 10))) $agyOld
      if ($w.Did -ceq 'written') { Write-Host '  안티그래비티 settings.json — 회사 연결(modelProvider)을 제거함 · 처음 실행할 때 Google 로그인으로 사용합니다' -ForegroundColor Green }
      elseif ($w.Did -ceq 'raced' -or $w.Did -ceq 'overrun' -or $w.Did -ceq 'linked') { Write-Host "  ! 안티그래비티 settings.json — $($w.Why) · 현재 내용 유지 (다음 설치에서 제거)" -ForegroundColor Yellow }
      else { Write-Host "  ! 안티그래비티 settings.json — 회사 연결을 제거하지 못함 ($($w.Why))" -ForegroundColor Red; $Fails.Add('안티그래비티 설정 (회사 연결 제거 실패)') }
    } elseif ($mp -and $mp.Value -is [string] -and $mp.Value -ceq $AgyProvider) {
      Write-Host '  안티그래비티 settings.json — modelProvider 유지 · GEMINI_API_KEY 가 회사 키가 아니라 사용자 본인의 API 키로 판단'
    } elseif (-not $agyBroken) {
      Write-Host '  안티그래비티 settings.json — 회사 연결 없음'
    }
  }
  }
  . Remove-AgyCompanyLink
}
