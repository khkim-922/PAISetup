# 걸음 「도구별 홈」의 몸 — 설치기(`install.ps1`)가 이 걸음의 문 · 경계 안에서 점으로 싣는다. 층 · 하는 일 · 앞에서 받는 것 ·
#   안 하는 것은 설치기의 걸음 머리가 든다. 설치기와 한 범위에서 돌아 설치기의 값 · 손을 그대로 쓰고, 지은 값을 뒤 걸음에 남긴다.

# 고른 도구 · 고른 제품 · 자리 — 손(`tool-homes.py`) · 설정 저장소의 배포(`deploy.ps1`) · 세션 훅이 같은 값을 읽는다. 제작자 칸은 어느
# 도구 홈을 개인화할지를, 고른 제품은 어느 도구에 우리 훅을 놓을지를 정한다. 자리는 맡기는 세션이 맡기기 모델 표(스킬
# `agent-envelope`)에서 읽을 자리 줄이다 — 「키와 값」이 러너의 자리 값을 고른 그 줄이다. 셋 다 이 걸음에 심어 settings.json 의
# env 로 안 밀린다 — 밀리면 자리를 옮긴 PC 에서 앞선 자리가 그 파일에 남아 사용자 값을 가린다.
foreach ($pv in @(@{ Name = 'PAISETUP_PERSONAL'; Value = $PersonalValue }, @{ Name = 'PAISETUP_PICK'; Value = $PickValue },
                  @{ Name = 'PAISETUP_SITE'; Value = $ModelSite })) {
  if ([Environment]::GetEnvironmentVariable($pv.Name, 'User') -eq $pv.Value) {
    # ⚠ **이 프로세스의 값도 맞춘다** — 뒤의 설정 저장소 배포(「설정 저장소」 걸음)는 이 프로세스의 자식이라 그 값을 물려받는다.
    #   지금의 배포는 사용자 값을 먼저 읽지만, 포크한 설정 저장소는 사람이 당기기 전까지 프로세스 값을 먼저 읽는 판을 든다 — 오래
    #   떠 있던 앱에서 부르면 프로세스에 앞선 값이 남아, 그 판의 배포가 끈 도구로 읽고 개인화를 걷는다. 그런 포크가 남는 동안 든다.
    Set-Item -Path "Env:$($pv.Name)" -Value $pv.Value
    Write-Host "  $($pv.Name) — 이미 설정됨 ($($pv.Value))"
  } else {
    Plant-Var $pv.Name $pv.Value
  }
}
# ── 규범 · 룰 · 에이전트 · 스킬 · Claude 훅 등록 — 짐의 손(`tool-homes.py`)이 표준 층을 채우고 도구 홈에 놓는다 ──
# 무엇이 어느 홈에 어떤 꼴로 가나 · 칸을 끈 도구와 뺀 제품에서 무엇을 걷나는 손과 그 표(`tool-homes.conf`)가 든다 — 손의 머리말.
# 설정 저장소를 넣었어도 비켜서지 않는다 — 그 저장소의 배포가 채운 개인 층이 항목마다 이기고, 놓기는 이긴 층의 손이 한다.
# ⚠ **두 값을 심은 뒤에 부른다** — 손은 사용자 환경의 `PAISETUP_PERSONAL` · `PAISETUP_PICK`(바로 위에서 심었다)을 읽는다.
# 손이 짐에 없으면 빨강이다 — 짐이 깨졌다는 뜻이라, 건너뛰고 초록으로 끝나면 아무도 모른다.
# 켠 칸이 없고 Claude 를 안 골랐고 python 이 안 서면 건너뛴다 — 그때 손이 할 일은 끈 칸 · 뺀 제품의 우리 것 걷기뿐이다. 칸을 켰거나
#   Claude 를 골랐으면 python 은 「프로그램」 걸음이 `-NoDevTools` 여도 깔았으므로(`$needPythonWhy`), 여기서 안 서면 빨강이다.
# ⚠ **python 을 못 쟀으면 건너뛰지 않는다** — 넘김을 「없다」로 읽고 건너뛰면 끈 칸 · 뺀 제품의 우리 것이 안 걷힌 채
#   초록으로 끝난다. 손을 부르지도 건너뛰지도 않고 「안 한 걸음」으로 남긴다.
$toolHomesHand   = Join-Path $Kit 'tool-homes.py'
$toolHomesProbe  = Measure-Runs 'python' '--version'
$toolHomesPython = ($toolHomesProbe -eq 'yes')
$toolHomesOn     = [bool]($personalAny -or $hostClaude -or $toolHomesPython)
# 손(tool-homes.py)을 부를지 가르고 불러 결과를 말한다
# 남기는 이름 — 없음
function Sync-ToolHomes {
if (-not $toolHomesOn -and $toolHomesProbe -ne 'unmeasured') {
  Write-Host '  규범 · 룰 · 에이전트 · 스킬 — 건너뜀 (python 이 실행되지 않고, 켠 제작자 칸도 선택한 Claude 도 없음)'
} elseif (-not (Test-Path -LiteralPath $toolHomesHand -PathType Leaf)) {
  Write-Host "  ! 규범 · 룰 · 에이전트 · 스킬 — 설치 패키지에 없음 ($toolHomesHand)" -ForegroundColor Red
  $Fails.Add('규범 · 룰 · 에이전트 · 스킬 (설치 패키지에 없음)')
} elseif ($toolHomesProbe -eq 'unmeasured') {
  Add-UnmeasuredStep '규범 · 룰 · 에이전트 · 스킬' 'python --version' '설치 도구를 실행하지 않음 — 설치도, 해제한 항목 · 제외한 제품의 정리도 하지 않음'
} elseif (-not $toolHomesPython) {
  Write-Host '  ! 규범 · 룰 · 에이전트 · 스킬 — python 이 실행되지 않아 설치하지 못함' -ForegroundColor Red
  $Fails.Add('규범 · 룰 · 에이전트 · 스킬 (python 없음)')
} else {
  Say-Busy '규범 · 룰 · 에이전트 · 스킬' $(if ($Uninstalling) { 'remove' } else { 'install' }) @('tool-homes.py')
  $th = Invoke-ToolHomes $toolHomesHand @('sync', '--layer', 'standard', '--from', $Kit)
  if ($th.Rc -ne 0 -or $th.Errors.Count) {
    Write-Host "  ! 규범 · 룰 · 에이전트 · 스킬 — 일부를 설치하지 못함 (종료 코드 $($th.Rc))" -ForegroundColor Red
    $Fails.Add('규범 · 룰 · 에이전트 · 스킬 (일부 설치 실패)')
  } elseif ($th.Changes.Count -and $Uninstalling) {
    Write-Host "  규범 · 룰 · 에이전트 · 스킬 — 걷음 (파일 $($th.Changes.Count)개 · 우리가 놓은 그대로인 것만 지우고 고친 것은 ~/.paisetup/backups 로 옮김)" -ForegroundColor Green
  } elseif ($th.Changes.Count) {
    Write-Host "  규범 · 룰 · 에이전트 · 스킬 — 업데이트함 (파일 $($th.Changes.Count)개 · 제작자 칸 $PersonalValue · 선택한 제품 $PickValue)" -ForegroundColor Green
  } else {
    Write-Host "  규범 · 룰 · 에이전트 · 스킬 — 이미 최신 상태 (제작자 칸 $PersonalValue · 선택한 제품 $PickValue)"
  }
}
}
. Sync-ToolHomes

# ── 칸 없이 까는 스킬 — 위 `$FreeSkills` · `$FreeSkillHomes` ─────────────────────────
# 도구 홈마다 `Install-FreeSkills` 한 번 — 그 도구가 제작자 칸에 들면 아무것도 안 한다(그 홈은 위 손이 쓴다). 무엇을 깔고
#   걷나 · 우리 것이 무엇인가는 그 함수의 곁말이 든다.
# ⚠ **손 다음에 돈다** — 칸은 설치 창이 바꾸므로 넘겨받기가 이 한 판 안에서 끝난다: 끈 홈은 손이 제 것을 걷은 뒤 여기서
#   칸 없이 까는 것을 깔고, 켠 홈은 손이 이 걸음의 사본을 처음 만남으로 받아 그 기록을 옮긴다.
foreach ($t in $FreeSkillHomes.Keys) { Install-FreeSkills $t }

# ── 걷힌 회사 기준 룰을 홈에서 걷는다 ─────────────────────────────────────────
# 회사 코딩 기준은 스킬 `inhouse-app` 이 든다.
#   룰을 놓는 손(`tool-homes.py`)은 제 기록(`placed.tsv`)에 든 파일만 걷어, 기록이 서기 전에 깐 그 룰은 홈에 남아 사내 앱의 폴더를
#   만질 때마다 실린다 — 그것을 여기서 걷는다. 1.30.0 으로 깐 홈이 남는 동안 든다.
# ⚠ **구운 표식이 머리에 있는 것만 걷는다 — 앞 20줄을 본다.** 같은 이름을 사람이 손수 두었을 수 있다. 표식은 굽는 자가 머리말
#   바로 뒤 주석에 박던 문장이고, 공통 규약 룰은 머리말의 경로가 여섯 줄이라 표식이 11번째 줄에 선다 — 앞 몇 줄만 읽으면 그 한 장이
#   안 걷힌다.
# 제작자 칸을 안 켠 판에서도 돈다 — 켜고 깐 사람이 이번에 끄고 돌려도 걷혀야 한다. 지우지 않고 옮긴다
#   (`~/.claude/backups/install-rules-<시각>/`) — 스킬 걷기와 같은 까닭이다.
$retiredRuleMark = '생성물 — scripts/pull-vibecoding.sh 가 씨앗의'
$ruleHome = Join-Path $homeDir 'rules'
$staleRules = @(Get-ChildItem -LiteralPath $ruleHome -Filter 'futurem-*.md' -File -ErrorAction SilentlyContinue |
  Where-Object {
    -not (Test-Path -LiteralPath (Join-Path $Kit "norms\rules\$($_.Name)")) -and
    (@(Get-Content -LiteralPath $_.FullName -TotalCount 20 -Encoding UTF8 -ErrorAction SilentlyContinue) -join "`n").Contains($retiredRuleMark)
  })
if ($staleRules.Count -gt 0) {
  $bk = Join-Path (Join-Path $homeDir 'backups') ("install-rules-" + (Get-Date -Format 'yyyyMMdd-HHmmss'))
  New-Item -ItemType Directory -Path $bk -Force | Out-Null
  foreach ($r in $staleRules) {
    Move-Item -LiteralPath $r.FullName -Destination (Join-Path $bk $r.Name) -Force
    Write-Host "  룰 $($r.Name) — 스킬로 바뀌어 제거함 (옮긴 위치: $bk)" -ForegroundColor Green
  }
}

# ── Codex 훅 — 씨앗 예시의 우리 훅을 config.toml 에 병합한다 ─────────
# 무엇을 거나는 예시(`codex-hooks.example.toml`)가 든다 — 여기 이름을 늘어놓지 않는다. 늘어놓으면 예시에 훅이 는 날 이 글만 낡는다.
# 두 자리 다 돈다 — 사내는 위 틀이 이미 같은 블록을 들어 고칠 것이 없고, 사외는 사람이 쓴 설정에 우리 항목만
# 얹는다. 병합 규칙의 진본은 씨앗의 `codex-hook-install.py` · `codex-hooks.example.toml` 이다 — 우리 항목만
# 갈고 남의 훅 · 다른 표는 뜻 그대로 두며, 결과가 그 뜻으로 다시 읽힐 때만 쓴다. 못 알아보는 꼴로 적힌
# 이벤트는 건너뛰고(SKIP), 끝 검증이 그 빠진 배선을 [X] 로 알린다.
# ⚠ **stderr 를 합치지 않는다** — 맨 위 규칙(`2>&1`). 글자는 `Invoke-Logged` 가 파일로 받고(화면에는 경보 줄만), 실패하면 끝 줄을 다시 편다.
if ($PickKeys -contains 'codex') {
  $codexHookDir = $ConfigSeedHooks
  $codexHookPlant = Join-Path $codexHookDir 'codex-hook-install.py'
  $codexHookExample = Join-Path $ConfigSeedHome 'codex-hooks.example.toml'
  if (-not (Test-Path -LiteralPath $codexHookPlant) -or -not (Test-Path -LiteralPath $codexHookExample)) {
    Write-Host '  ! Codex 훅 — 씨앗에 병합 도구나 예시가 없어 등록하지 않음' -ForegroundColor Red
    $Fails.Add('Codex 훅 (씨앗 없음)')
  } elseif (($codexHookPython = Measure-Runs 'python' '--version') -eq 'unmeasured') {
    Add-UnmeasuredStep 'Codex 훅' 'python --version' '등록도 건너뛰기도 하지 않음'
  } elseif ($codexHookPython -ne 'yes') {
    Write-Host '  ! Codex 훅 — python 이 실행되지 않아 등록하지 않음' -ForegroundColor Red
    $Fails.Add('Codex 훅 (python 없음)')
  } else {
    # Codex 훅을 config.toml 에 병합한다
    # 남기는 이름 — 없음
    function Sync-CodexHooks {
    $codexHookLog = [IO.Path]::GetTempFileName()
    try {
      $codexHookRc = Invoke-Logged 'python' @('-X', 'utf8', $codexHookPlant, '--config', $CodexCfg, '--example', $codexHookExample) $codexHookLog
      $codexHookOut = @(Get-Content -LiteralPath $codexHookLog -ErrorAction SilentlyContinue |
                        ForEach-Object { "$_".Trim() } | Where-Object { $_ })
      if ($codexHookRc -ne 0) {
        Write-Host '  ! Codex 훅 병합 실패 — config.toml 은 그대로입니다. 마지막 출력:' -ForegroundColor Red
        Show-Log $codexHookLog
        $Fails.Add('Codex 훅 (config.toml 병합 실패)')
      } else {
        $skipped = @($codexHookOut | Where-Object { $_ -like 'SKIP=*' })
        if ($skipped.Count) {
          Write-Host "  ! Codex 훅 — 알아볼 수 없는 형식의 이벤트는 변경하지 않음: $($skipped -join ' ')" -ForegroundColor Yellow
        } elseif ($codexHookOut -contains 'CHANGED=1') {
          Write-Host '  Codex 훅 — 씨앗 예시(codex-hooks.example.toml)의 훅을 config.toml 에 등록함' -ForegroundColor Green
          $codexHookBak = @($codexHookOut | Where-Object { $_ -like 'BACKUP=*' }) | Select-Object -First 1
          if ($codexHookBak) { Write-Host "     변경 전 파일은 $($codexHookBak.Substring(7)) 에 백업함" }
        } else {
          Write-Host '  Codex 훅 — 이미 등록됨'
        }
      }
    } finally { Remove-Item -LiteralPath $codexHookLog -ErrorAction SilentlyContinue }
    }
    . Sync-CodexHooks
    # ── 신뢰 — Codex 를 고르면 우리 훅에 신뢰까지 적는다 ──
    # Codex 는 신뢰한 사용자 훅만 돌린다 — 대화형 시작은 묻지만 `codex exec`(다른 도구가 Codex 에 일을 맡기는 길)는
    # 말없이 건너뛴다. 배선만 세우면 고른 기능이 반쯤 죽은 채 끝나서, 신뢰 적기까지가 이 칸의 일이다. 씨앗의
    # `codex-hook-trust.py` 가 Codex 제 설정 쓰기로 우리 훅에만 적는다 — 남의 훅 · 사람이 끈 우리 훅은 둔다.
    # 해시는 Codex 가 낸 값을 그대로 되돌려 적을 뿐이다. 화면에는 적은 수만 찍고, 적은 명령은 세부 기록에 남는다.
    # 홈은 Codex 가 고르는 차례(`CODEX_HOME` → `~/.codex`)를 그대로 따른다 — Codex 가 실제로 읽는 설정에 적는다.
    # 끝 검증이 같은 손(`status`)으로 Codex 가 읽은 상태를 다시 잰다 — 여기서 못 적었으면 거기서 [X] 로 남는다.
    # 남기는 이름 — 없음
    function Set-CodexHookTrust {
    $codexTrustPlant = Join-Path $codexHookDir 'codex-hook-trust.py'
    if (-not (Test-Path -LiteralPath $codexTrustPlant)) {
      Write-Host '  ! Codex 훅 신뢰 — 씨앗에 신뢰 등록 도구가 없어 등록하지 못함' -ForegroundColor Red
      $Fails.Add('Codex 훅 신뢰 (씨앗 없음)')
    } else {
      $codexTrustLog = [IO.Path]::GetTempFileName()
      try {
        $codexTrustRc = Invoke-Logged 'python' @('-X', 'utf8', $codexTrustPlant, 'trust', '--example', $codexHookExample) $codexTrustLog
        $codexTrustOut = @(Get-Content -LiteralPath $codexTrustLog -Encoding UTF8 -ErrorAction SilentlyContinue |
                           ForEach-Object { "$_".Trim() } | Where-Object { $_ })
      } finally { Remove-Item -LiteralPath $codexTrustLog -ErrorAction SilentlyContinue }
      $codexTrustNow = @($codexTrustOut | Where-Object { $_ -like 'TRUSTED_NOW=*' })
      if ($codexTrustNow.Count) { Write-Host "  Codex 훅 신뢰 — 등록함 (훅 $($codexTrustNow.Count)개)" -ForegroundColor Green }
      if ($codexTrustRc -eq 0) {
        if (-not $codexTrustNow.Count) { Write-Host '  Codex 훅 신뢰 — 이미 등록됨' }
      } else {
        $codexTrustWhy = @($codexTrustOut | Where-Object { $_ -like 'UNMEASURED=*' -or $_ -like 'ERROR=*' }) | Select-Object -Last 1
        Write-Host "  ! Codex 훅 신뢰 — 등록하지 못함 ($(if ($codexTrustWhy) { $codexTrustWhy } else { "종료 코드 $codexTrustRc" })). Codex 를 열어 새 훅을 한 번 신뢰해 주세요" -ForegroundColor Red
        $Fails.Add('Codex 훅 신뢰 (등록 실패)')
      }
    }
    }
    . Set-CodexHookTrust
  }
} else {
  # 안 골랐으면 우리 훅만 걷는다 — 병합기의 걷기 판이 뒤 항목의 자리(신뢰 열쇠)를 그대로 두고, Codex 가 적은 신뢰
  #   (`[hooks.state]`)는 안 건드린다. 병합기는 고친 결과를 TOML 로 다시 읽어 뜻을 잰 뒤에만 써서 파이썬 3.11(`tomllib`)이 든다.
  Remove-UnpickedHooks 'Codex 훅' $CodexCfg @((Join-Path $ConfigSeedHooks 'codex-hook-install.py')) `
                       @('--config', $CodexCfg, '--remove') @('-I', '-c', 'import tomllib') '파이썬 3.11 이상(tomllib)이'
}

# ── agy 훅 — 씨앗 어댑터의 우리 훅을 ~/.gemini/config/hooks.json 에 얹는다 ─────────────────
# 안티그래비티를 고르면 선다 — 자리는 안 가린다(사내 agy CLI 도 같은 홈 설정을 읽는다). 배선의 진본은 씨앗의
# `agy-hooks.py` 다: 우리 이름(`paisetup-…`)의 항목만 얹고 남의 항목은 두며, 사람이 끈 우리 항목은 꺼진 채 둔다.
# ⚠ **씨앗 자리의 것을 부른다** — 배선 명령에 부른 파일의 절대 경로가 박힌다. 이 폴더의 사본을 부르면 내려받은
#   임시 폴더를 가리키게 된다.
# 홈 훅 가운데 무엇이 agy 에 가고 나머지가 왜 안 가나는 어댑터의 머리말(`wanted()`)이 든다 — 여기 이름을 늘어놓지 않는다.
$agyHookPlant = Join-Path $ConfigSeedHooks 'agy-hooks.py'
$AgyHooksCfg  = Join-Path $env:USERPROFILE '.gemini\config\hooks.json'
# agy 훅을 hooks.json 에 얹거나 걷는다
# 남기는 이름 — 없음
function Sync-AgyHooks {
if ($hostAgy) {
  if (-not (Test-Path -LiteralPath $agyHookPlant)) {
    Write-Host '  ! agy 훅 — 씨앗에 연결 도구가 없어 등록하지 않음' -ForegroundColor Red
    $Fails.Add('agy 훅 (씨앗 없음)')
  } elseif (($agyHookPython = Measure-Runs 'python' '--version') -eq 'unmeasured') {
    Add-UnmeasuredStep 'agy 훅' 'python --version' '등록도 건너뛰기도 하지 않음'
  } elseif ($agyHookPython -ne 'yes') {
    Write-Host '  ! agy 훅 — python 이 실행되지 않아 등록하지 않음' -ForegroundColor Red
    $Fails.Add('agy 훅 (python 없음)')
  } else {
    $agyHookLog = [IO.Path]::GetTempFileName()
    try {
      $agyHookRc = Invoke-Logged 'python' @('-X', 'utf8', $agyHookPlant, 'install', '--config', $AgyHooksCfg) $agyHookLog
      $agyHookOut = @(Get-Content -LiteralPath $agyHookLog -ErrorAction SilentlyContinue |
                      ForEach-Object { "$_".Trim() } | Where-Object { $_ })
      if ($agyHookRc -ne 0) {
        Write-Host '  ! agy 훅 — 등록 실패 · hooks.json 은 그대로입니다. 마지막 출력:' -ForegroundColor Red
        Show-Log $agyHookLog
        $Fails.Add('agy 훅 (hooks.json 병합 실패)')
      } elseif ($agyHookOut -contains 'CHANGED=1') {
        Write-Host '  agy 훅 — 씨앗 연결 도구(agy-hooks.py)의 훅을 hooks.json 에 등록함' -ForegroundColor Green
        $agyHookBak = @($agyHookOut | Where-Object { $_ -like 'BACKUP=*' }) | Select-Object -First 1
        if ($agyHookBak) { Write-Host "     변경 전 파일은 $($agyHookBak.Substring(7)) 에 백업함" }
      } else {
        Write-Host '  agy 훅 — 이미 등록됨'
      }
    } finally { Remove-Item -LiteralPath $agyHookLog -ErrorAction SilentlyContinue }
  }
} else {
  # 안 골랐으면 우리 이름(`paisetup-…`)의 항목만 걷는다 — 어댑터의 걷기 판. 고치기 전 원본을 떠 두는 손은 곁의 Codex 병합기라
  #   둘 다 있어야 부른다.
  Remove-UnpickedHooks 'agy 훅' $AgyHooksCfg @($agyHookPlant, (Join-Path $ConfigSeedHooks 'codex-hook-install.py')) `
                       @('remove', '--config', $AgyHooksCfg) @('--version') 'python 이'
}
}
. Sync-AgyHooks

# ── 브라우저 MCP — 고른 도구에 `playwright` 서버를 달고, 안 고른 도구에서 우리 것만 걷는다 ─────────
# 서버는 「CLI」 걸음이 깐 전역 playwright 에 들어 있고, 브라우저는 씨앗의 `get-browser.sh`(구글 스냅숏)가 받는다. 무엇을 어떻게
#   다나 · 우리 것을 무엇으로 가리나 · 꾸러미나 브라우저가 없으면 안 다는 것은 씨앗의 어댑터 `browser-mcp.py` 의 머리말이 든다.
# ⚠ **씨앗 자리의 것을 부른다** — 등록에 곁의 실행기(`browser-mcp.mjs`)의 절대 경로가 박힌다. 이 폴더의 사본을 부르면 내려받은
#   임시 폴더를 가리키게 된다(agy 훅과 같은 까닭).
# 브라우저를 못 받아도 설치는 잇는다 — 노랑 한 줄을 남기고, 어댑터가 브라우저가 없으면 안 달고 SKIP 을 낸다.
# 개발 도구를 끈 PC(`-NoDevTools`)에 Git Bash 가 없으면 받기를 건너뛴다 — 받는 손이 Git Bash 로 도는데 Git 을 안 까는 것은 그
#   사람이 고른 몫이다. 그래서 어댑터가 브라우저가 없어 안 단 것(SKIP)은 건너뜀으로 찍고 끝 검증 칸도 안 세운다
#   (`$browserMcpSkipped`). 브라우저가 이미 있으면 어댑터가 그대로 달고 끝 검증도 그대로 잰다.
$browserMcpSkipped = $false
$browserGetSkipped = $false
$browserMcpPlant = Join-Path $ConfigSeedHooks 'browser-mcp.py'
$browserGet      = Join-Path $ConfigSeedHome '.claude\get-browser.sh'
# 이 자리에서 안 내놓는 제품(`$PickHeld`)은 어느 쪽에도 안 든다 — 달지도 걷지도 않는다.
$browserMcpOn    = @($BrowserMcpHosts.Keys | Where-Object { $PickKeys -contains $_ }    | ForEach-Object { $BrowserMcpHosts[$_] })
$browserMcpOff   = @($BrowserMcpHosts.Keys | Where-Object { $PickKeys -notcontains $_ -and $PickHeld -notcontains $_ } | ForEach-Object { $BrowserMcpHosts[$_] })
# python 은 `Measure-Runs` 로 묻는다 — 넘김을 「없다」로 읽으면 멀쩡한 PC 가 빨강이 된다.
$browserMcpPython = Measure-Runs 'python' '--version'
# 브라우저 MCP 가 쓸 브라우저(크로미움)를 받는다
# 남기는 이름 — `$browserGetSkipped`
function Get-McpBrowser {
if ($browserMcpOn.Count) {
  $gitBash = Find-GitBash
  if (-not $gitBash -and $NoDevTools) {
    Write-Host '  브라우저(크로미움) — 건너뜀 (-NoDevTools · 다운로드 스크립트가 Git Bash 로 실행됨)'
    $browserGetSkipped = $true
  } elseif (-not $gitBash) {
    Write-Host '  ! 브라우저(크로미움) — Git Bash 가 없어 다운로드하지 못함' -ForegroundColor Yellow
  } elseif (-not (Test-Path -LiteralPath $browserGet)) {
    Write-Host "  ! 브라우저(크로미움) — 씨앗에 다운로드 스크립트가 없음 ($browserGet)" -ForegroundColor Red
    $Fails.Add('브라우저 받기 (씨앗 없음)')
  } else {
    Say-Busy '브라우저(크로미움)' 'fetch' @('get-browser.sh · 없을 때만 다운로드')
    $gbLog = [IO.Path]::GetTempFileName()
    $gbRc = Invoke-LoggedCapped $gitBash @(($browserGet -replace '\\', '/')) $gbLog $BrowserGetCap
    # 받은 자리 · 판은 받는 손의 줄이 위에 이미 흘렀다 — 결과 줄은 그 줄을 되풀이하지 않고 섰다는 것만 말한다
    if ($gbRc -eq 0) {
      Write-Host '  브라우저(크로미움) — 준비됨'
    } elseif ($gbRc -eq -2) {
      Write-Host "  ! 브라우저(크로미움) — ${BrowserGetCap}초 안에 다운로드하지 못해 중지함" -ForegroundColor Yellow
    } else {
      Write-Host "  ! 브라우저(크로미움) — 다운로드 실패 (종료 코드 $gbRc) — 마지막 출력:" -ForegroundColor Yellow
      Show-Log $gbLog
    }
    Remove-Item -LiteralPath $gbLog, "$gbLog.err" -ErrorAction SilentlyContinue
  }
}
}
. Get-McpBrowser
# 고른 도구에 브라우저 MCP 를 달고 안 고른 도구에서 걷는다
# 남기는 이름 — `$browserMcpLater` · `$browserMcpSkipped`
function Sync-BrowserMcp {
if (-not (Test-Path -LiteralPath $browserMcpPlant)) {
  if ($browserMcpOn.Count) {
    Write-Host '  ! 브라우저 MCP — 씨앗에 등록 도구가 없어 등록하지 않음' -ForegroundColor Red
    $Fails.Add('브라우저 MCP (씨앗 없음)')
  }
} elseif ($browserMcpPython -eq 'unmeasured') {
  if ($browserMcpOn.Count)      { Add-UnmeasuredStep '브라우저 MCP' 'python --version' '등록도 제거도 하지 않음' }
  elseif ($browserMcpOff.Count) { Add-UnmeasuredStep '브라우저 MCP 제거' 'python --version' '설치기 등록을 제거하지 않음' }
} elseif ($browserMcpPython -ne 'yes') {
  if ($browserMcpOn.Count) {
    Write-Host '  ! 브라우저 MCP — python 이 실행되지 않아 등록하지 않음' -ForegroundColor Red
    $Fails.Add('브라우저 MCP (python 없음)')
  } else {
    Write-Host '  ! 브라우저 MCP — 선택하지 않았지만 python 이 실행되지 않아 설치기 등록을 제거하지 못함' -ForegroundColor Yellow
  }
} else {
  # 줄은 받는 즉시 옮겨 찍는다. 브라우저를 안 받은 판(`-NoDevTools`)만 조용히 받는다 — 그 판의 SKIP 은 아래 「건너뜀」 한 줄이 대신
  #   말하므로, 흘리면 노란 「안 달았다」가 먼저 서 버린다. 그 판이 건너뜀이 아니면(진 판) 모은 줄을 뒤에서 옮겨 찍는다.
  # agy 가 「CLI」 걸음에서 아직 뒤로 깔리는 중이면 그 도구의 등록만 거둔 뒤(「Claude 플러그인」 걸음 끝)로 미룬다 — 어댑터는 도구 제
  #   CLI 로 달아, 그 명령이 PATH 에 아직 없는 맨바닥 PC 에서 그 도구를 「못 달았다」로 센다.
  $browserMcpLater = @()
  if (-not $browserGetSkipped -and $browserMcpOn -contains 'agy' -and @($cliBackPath | Where-Object { $_.Cmd -eq 'agy' }).Count -and
      -not (Get-Command agy -ErrorAction SilentlyContinue)) { $browserMcpLater = @('agy') }
  $browserMcpNow = @($browserMcpOn | Where-Object { $browserMcpLater -notcontains $_ })
  if ($browserMcpLater.Count) { Write-Host '  브라우저 MCP (agy) — 안티그래비티 CLI 를 백그라운드에서 설치하는 중이라 설치가 끝난 뒤 등록함' }
  if ($browserMcpNow.Count) {
    $bmFlow = if ($browserGetSkipped) { $null } else { { param($l) Show-BrowserMcpLine '브라우저 MCP' $l } }
    $bmInstall = Invoke-BrowserMcp $browserMcpPlant (@('install') + @($browserMcpNow | ForEach-Object { '--host', $_ })) -OnLine $bmFlow
    $browserMcpSkipped = $browserGetSkipped -and $bmInstall.Rc -eq 0 -and @($bmInstall.Lines | Where-Object { $_ -like 'SKIP=*' }).Count -gt 0
    if ($browserMcpSkipped) { Write-Host '  브라우저 MCP — 건너뜀 (-NoDevTools · 브라우저를 다운로드하지 않아 등록하지 않음)' }
    else                    { Show-BrowserMcpLines '브라우저 MCP' $bmInstall -Replay:(-not $bmFlow) }
  }
  if ($browserMcpOff.Count) {
    $bmRemove = Invoke-BrowserMcp $browserMcpPlant (@('remove') + @($browserMcpOff | ForEach-Object { '--host', $_ })) -OnLine { param($l) Show-BrowserMcpLine '브라우저 MCP 걷기' $l }
    Show-BrowserMcpLines '브라우저 MCP 걷기' $bmRemove
  }
}
}
. Sync-BrowserMcp

# ── 묻지 않고 돌기 — 고른 도구마다 그 도구 제 승인 설정을 심는다 ─────────────────────
# 설치 창에 칸이 없다 — 그 도구를 고르면 선다(Codex 만 아직 사외에서만). Claude 의 기본 권한 모드는 「Claude 홈 설정」의 표가 든다.
# 무엇을 심나 — 그 도구가 대화형에서 사람에게 묻는 대신 스스로 진행하게 하는 제 설정 하나씩이다. 폴더 신뢰(세션 훅) · 러너 허락
#   (Claude 홈 설정) · 헤드리스의 건너뛰기 깃발(부르는 쪽)과는 다른 층이다. 값마다 무엇을 여나는 이 든다.
#   * agy CLI — `toolPermission = always-proceed`. 앱의 값은 CLI 에 안 먹어 둘 다 심는다
#   * agy 앱 — Turbo 의 세 칸. 셋이 한 스위치라 한 줄이다
#   * Copilot CLI — `defaultPermissionMode = allow-all`, 그 위에 `defaultMode = autopilot`. 대화형 시작에만 먹고 `-p` 맡기기에는 안 간다
#   * Codex CLI — `approvals_reviewer = auto_review`(「Approve for me」). 샌드박스를 넘는 요청을 사람 대신 검토자가
#     가른다. 샌드박스 모드는 안 심는다 — 사용자 단에 두면 신뢰하지 않은 폴더까지 열린다. `approval_policy` 가 서 있으면 사람이
#     승인 층을 정한 것이라 둔다. 데스크탑 앱에는 앱이 권한을 저장하기 전, 곧 첫 샌드박스 설정이 `auto` 를 적기 전까지만 먹는다 —
#     데스크탑의 「나 대신 승인」은 Codex 가 닫힌 채 도는 심기(「설정 저장소」 걸음의 `--install` · `--plant`, 끝의 다시 띄우기
#     동의 뒤의 `--plant`)가 그 상태 파일에 쓴다
# 심은 값은 장부(`$ClaudePlantLedger`)에 적는다 — 사람이 같은 값을 둔 것과 글자로는 안 갈려, 우리 것은 장부에 든 값 그대로인 것뿐이다
#   ( 의 고침). 판이 `Set` 값을 바꾸면 장부의 저장된 값 그대로인 키만 새 값으로 가고(심는 손 앞에서 — 그래야 그 손이
#   「이미 맞다」로 읽는다), 그 도구를 빼거나 그 자리가 안 심게 되면(사내의 Codex 줄) 장부의 값 그대로인 키를 걷는다. 사람이 바꾼 값은
#   두고 이름을 댄다. 장부를 처음 세우는 판은 지금 값이 이 표의 값 그대로인 키를 우리 것으로 받는다 — 그 앞 판들이 기록 없이 심었다.
#   끄는 길은 그 도구의 설정에서 다른 값을 고르는 것이다(다음 설치가 그 값을 안 덮는다).
# Copilot 홈은 Copilot 이 고르는 차례(`COPILOT_HOME` → `~/.copilot`)를 따른다 — 세션 훅이 폴더 신뢰를 거는 자리와 같다.
$CopilotCfg = Join-Path $(if ($env:COPILOT_HOME) { $env:COPILOT_HOME } else { Join-Path $env:USERPROFILE '.copilot' }) 'settings.json'
$ToolAutoRun = @(
  @{ Label = 'agy CLI'; Want = [bool]$hostAgy; Path = $AgyCfg; Under = ''
     Set = [ordered]@{ toolPermission = 'always-proceed' } }
  @{ Label = 'agy 앱(Turbo)'; Want = [bool]$hostAgy; Path = (Join-Path $env:USERPROFILE '.gemini\config\config.json'); Under = 'userSettings'
     Set = [ordered]@{ autoExecutionPolicy          = 'CASCADE_COMMANDS_AUTO_EXECUTION_EAGER'
                       enableTerminalSandbox        = $false
                       nonWorkspaceFileAccessPolicy = 'AGENT_SETTING_POLICY_ALLOW' } }
  # `Hold` — 고른 제품을 이 자리에서 안 내놓는 판(`$PickHeld`)은 심지도 걷지도 않는다
  @{ Label = 'Copilot CLI'; Want = [bool]($PickKeys -contains 'copilot'); Hold = [bool]($PickHeld -contains 'copilot'); Path = $CopilotCfg; Under = ''
     Set = [ordered]@{ defaultPermissionMode = 'allow-all' } }
  # Autopilot — 새 대화형 세션이 첫 프롬프트에서 일을 끝까지 스스로 잇는 모드다(`-p` · 서버 · ACP 실행에는 안 먹는다). 승인이
  #   `allow-all` 일 때만 심는다 — 사람이 `manual` 을 골랐는데 Autopilot 이면 새 세션마다 그 확인이 뜬다. 바로 위 줄이 심은 뒤에
  #   재므로 그 줄 뒤에 선다. 모드는 승인 층이 아니라 승인 줄을 안 막는다.
  @{ Label = 'Copilot CLI(Autopilot)'; Want = [bool]($PickKeys -contains 'copilot'); Hold = [bool]($PickHeld -contains 'copilot'); Path = $CopilotCfg; Under = ''
     Set = [ordered]@{ defaultMode = 'autopilot' }; Need = [ordered]@{ defaultPermissionMode = 'allow-all' } }
  # Codex 는 사외에서만 심는다 — 사내 Codex 는 게이트웨이로 가 검토자가 쓸 모델이 그 목록에 없을 수 있고, 그러면 샌드박스를 넘는
  #   요청마다 검토가 져 묻는 것보다 나쁘다. 사내 PC 에서 검토가 서는 것을 재면 `-not $inside` 를 걷는다.
  @{ Label = 'Codex'; Want = [bool]($hostCodex -and -not $inside); Path = $CodexCfg; Under = ''; Toml = $true
     Set = [ordered]@{ approvals_reviewer = 'auto_review' }; Guard = @('approval_policy', 'approvals_reviewer') }
)
# 도구 설정 파일 하나(`$ToolDoc` — `Open-ToolDoc`)를 장부 손이 읽고 고치는 손 셋 — 아래 세 칸이 같이 쓴다. 파일은 그 칸이 다 고친 뒤 한 번 쓴다
#   (`Save-ToolDoc`). 못 쓰면 그 자리의 장부 줄을 고치기 앞으로 되돌린다 — 장부가 실물보다 앞서지 않게.
$ToolDocGet    = { param($n) Get-ToolDocValue $ToolDoc $n }
$ToolDocSet    = { param($n, $v) Set-ToolDocValue $ToolDoc $n $v }
$ToolDocRemove = { param($n, $v) Remove-ToolDocValue $ToolDoc $n }
$Ledger = Read-RunLedger $ClaudePlantLedger
$autoWant = @{}   # 그 안의 자리 → 이번 판에 선 키 → 장부 칸 글(압축 JSON)
$autoHold = @{}   # 그 안의 자리 → 이번 판에 못 가른 키(안 걷는다 — 못 읽었거나 조건이 안 섰다)
# 줄마다 그 도구 제 승인 설정을 장부로 심고 이 자리가 안 심는 줄을 모은다
# 남기는 이름 — 없음
function Sync-ToolAutoRun {
foreach ($r in @($ToolAutoRun | Where-Object { $_.Want })) {
  $at = ConvertTo-LedgerAt $r.Path $r.Under
  if (-not $autoWant.ContainsKey($at)) { $autoWant[$at] = [ordered]@{}; $autoHold[$at] = @() }
  $vals = [ordered]@{}
  foreach ($k in $r.Set.Keys) { $vals[$k] = [string]($r.Set[$k] | ConvertTo-Json -Compress) }
  # 판이 값을 바꿨으면 장부의 기존 우리 값 그대로인 키를 새 값으로 — 심는 손 앞에서. 처음 세우는 장부는 이 표의 값 그대로인 키를 받는다
  $snap = Get-LedgerSlice $Ledger @('tool') $at
  # 처음 세우는 장부가 받는 것은 이 줄의 값 그대로인 키뿐이고, `Set` 밖의 지키는 키(Codex 의 `approval_policy`)가 서 있으면 아무것도 안 받는다 —
  #   그 키는 사람이 승인 층을 정했다는 표지라, 곁의 우리 값과 같은 키도 그 사람이 고른 것으로 본다(`Set-ToolAutoRun` 의 「한 줄은 한 스위치」)
  $guardOut = @(@($r.Guard) | Where-Object { $_ -and $r.Set.Keys -notcontains $_ })
  $ToolDoc = Open-ToolDoc $r.Path $r.Under ([bool]$r.Toml) (@($r.Set.Keys) + $guardOut)
  if (-not $ToolDoc.Why) {
    $guardSet = @($guardOut | Where-Object { $null -ne (Get-ToolDocValue $ToolDoc $_) })
    $null = Sync-Planted -Ledger $Ledger -Place 'tool' -At $at -By 'autorun' -Want $vals -Names @($vals.Keys) -Mode 'guard' -Plant $false -Complete $false `
              -Adopt $(if ($Ledger.Migrating -and -not $guardSet.Count) { @($vals.Keys) } else { @() }) -Get $ToolDocGet -Set $ToolDocSet -Remove $ToolDocRemove `
              -Where "자동 승인 · $($r.Label)" -Speak
    $sv = Save-ToolDoc $ToolDoc
    if ($sv.Did -cne 'same' -and $sv.Did -cne 'written') {
      Set-LedgerSlice $Ledger @('tool') $at $snap
      Write-Host "  ! 자동 승인 · $($r.Label) — 이전 설치 값을 새 값으로 바꾸지 못함 ($($sv.Why)) · 변경하지 않음 ($($r.Path))" -ForegroundColor Yellow
    }
  }
  $res = Set-ToolAutoRun $r
  $ours = @($r.Set.Keys | ForEach-Object { "$_ = $($r.Set[$_] | ConvertTo-Json -Compress)" }) -join ' · '
  switch ($res.Did) {
    'set'  { Write-Host "  자동 승인 · $($r.Label) — 설정함 ($ours)" -ForegroundColor Green }
    'kept' {
      if ((@($res.Have) -join ' · ') -ceq $ours) { Write-Host "  자동 승인 · $($r.Label) — 이미 설정됨" }
      else { Write-Host "  자동 승인 · $($r.Label) — 사용자가 정한 값($($res.Have -join ' · '))이라 유지" }
    }
    'skipped' { Write-Host "  자동 승인 · $($r.Label) — 건너뜀 ($($res.Why))" }
    'raced'   { Write-Host "  ! 자동 승인 · $($r.Label) — $($res.Why) · 이번에는 저장하지 않음 ($($r.Path))" -ForegroundColor Yellow }
    'linked'  { Write-Host "  ! 자동 승인 · $($r.Label) — $($res.Why) · 이 위치는 직접 맞춰 주세요 ($($r.Path))" -ForegroundColor Yellow }
    'unmeasured' { Add-UnmeasuredStep "자동 승인 · $($r.Label)" $res.Probe '설정도 건너뛰기도 하지 않음' $res.Why }
    default {
      Write-Host "  ! 자동 승인 · $($r.Label) — $($res.Why) · 변경하지 않음 ($($r.Path))" -ForegroundColor Red
      $Fails.Add("자동 승인 · $($r.Label) ($($res.Why))")
    }
  }
  if ($res.Did -eq 'set') { foreach ($k in $vals.Keys) { Set-LedgerRow $Ledger 'tool' $at $k 'autorun' $vals[$k] } }
  if ($res.Did -eq 'set' -or $res.Did -eq 'kept') { foreach ($k in $vals.Keys) { $autoWant[$at][$k] = $vals[$k] } }
  else { $autoHold[$at] += @($vals.Keys) }
}
# 안 고른 줄 · 그 자리가 안 심는 줄 · 표에서 빠진 키 — 장부에 든 우리 값 그대로면 걷는다(사람이 바꾼 값은 두고 이름을 댄다). `Hold` 줄의
#   키는 안 걷는다.
foreach ($r in @($ToolAutoRun | Where-Object { $_.Hold })) {
  $at = ConvertTo-LedgerAt $r.Path $r.Under
  if (-not $autoHold.ContainsKey($at)) { $autoHold[$at] = @() }
  $autoHold[$at] += @($r.Set.Keys)
}
}
. Sync-ToolAutoRun
# 안 고른 줄 · 빠진 키의 우리 값을 걷는다
# 남기는 이름 — 없음
function Remove-ToolAutoRunLeft {
$autoAts = @(@($autoWant.Keys) + @($Ledger.Rows | Where-Object { $_.Place -ceq 'tool' -and $_.By -ceq 'autorun' } | ForEach-Object { $_.At }) | Sort-Object -Unique)
foreach ($at in $autoAts) {
  $want = if ($autoWant.ContainsKey($at)) { $autoWant[$at] } else { [ordered]@{} }
  $hold = if ($autoHold.ContainsKey($at)) { @($autoHold[$at]) } else { @() }
  $gone = @(Find-LedgerRows $Ledger 'tool' $at 'autorun' | Where-Object { -not $want.Contains($_.Name) -and $hold -cnotcontains $_.Name } | ForEach-Object { $_.Name })
  if (-not $gone.Count) { continue }
  $where = ConvertFrom-LedgerAt $at
  $snap = Get-LedgerSlice $Ledger @('tool') $at
  $ToolDoc = Open-ToolDoc $where.Path $where.Under ($where.Path -like '*.toml') $gone
  $res = Sync-Planted -Ledger $Ledger -Place 'tool' -At $at -By 'autorun' -Want ([ordered]@{}) -Names $gone -Mode 'guard' -Plant $false -Complete $true `
           -Get $ToolDocGet -Set $ToolDocSet -Remove $ToolDocRemove -Where "자동 승인 · $($where.Path)" -Speak
  if ($res.Unread.Count -or $res.Failed.Count) {
    Write-Host "  ! 자동 승인 — 이전 설치가 설정한 값($(@($res.Unread) + @($res.Failed) -join ' · '))을 제거하지 못함$(if ($ToolDoc.Why) { " ($($ToolDoc.Why))" }) · 다음 설치에서 다시 확인 ($($where.Path))" -ForegroundColor Yellow
  }
  $sv = Save-ToolDoc $ToolDoc
  if ($sv.Did -cne 'same' -and $sv.Did -cne 'written') {
    Set-LedgerSlice $Ledger @('tool') $at $snap
    Write-Host "  ! 자동 승인 — 이전 설치가 설정한 값을 제거하지 못함 ($($sv.Why)) · 변경하지 않음 ($($where.Path))" -ForegroundColor Yellow
  }
}
}
. Remove-ToolAutoRunLeft

# ── Copilot 훅 — 씨앗 어댑터의 우리 항목을 Copilot 설정(`settings.json`)의 hooks 에 얹는다 ─────────────────
# Copilot 을 고르면 선다. 무엇을 싣나 · 우리 항목을 무엇으로 가리나 · 남의 항목과 그 파일의 다른 열쇠를 어떻게 두나는 씨앗의
#   `copilot-hooks.py` 머리말이 든다 — 여기 이름을 늘어놓지 않는다.
# ⚠ **씨앗 자리의 것을 회차마다 부른다** — 등록에 부른 파일의 경로와 부른 해석기(`sys.executable`)가 박힌다. 이 폴더의 사본을 부르면
#   내려받은 임시 폴더를 가리키고, 회차마다 다시 불러야 해석기가 옮긴 PC 에서도 등록이 따라간다(같으면 안 쓴다).
# ⚠ **묻지 않고 돌기 뒤에 돈다** — 같은 파일을 바로 위 칸(`$ToolAutoRun` 의 Copilot 두 줄)이 PowerShell 의 JSON 으로 다시 짓는다.
#   어댑터는 남의 열쇠 · 들여쓰기 · BOM 을 두고 우리 항목만 고쳐 쓰므로 뒤에 두면 그 파일의 마지막 쓰기가 등록을 제 꼴로 남긴다. 두 손
#   다 쓰기 직전에 파일을 새로 읽어 앞 손이 쓴 것을 잃지 않고, 끝 검증이 두 몫을 따로 되읽는다.
# 이 자리에서 안 내놓는 판(`$PickHeld`)은 심지도 걷지도 않는다.
$copilotHookPlant = Join-Path $ConfigSeedHooks 'copilot-hooks.py'
# Copilot 훅을 settings.json 에 얹거나 걷는다
# 남기는 이름 — `$copilotHookPython`
function Sync-CopilotHooks {
if ($PickKeys -contains 'copilot') {
  if (-not (Test-Path -LiteralPath $copilotHookPlant)) {
    Write-Host '  ! Copilot 훅 — 씨앗에 연결 도구가 없어 등록하지 않음' -ForegroundColor Red
    $Fails.Add('Copilot 훅 (씨앗 없음)')
  } elseif (($copilotHookPython = Measure-Runs 'python' '--version') -eq 'unmeasured') {
    Add-UnmeasuredStep 'Copilot 훅' 'python --version' '등록도 건너뛰기도 하지 않음'
  } elseif ($copilotHookPython -ne 'yes') {
    Write-Host '  ! Copilot 훅 — python 이 실행되지 않아 등록하지 않음' -ForegroundColor Red
    $Fails.Add('Copilot 훅 (python 없음)')
  } else {
    $copilotHookLog = [IO.Path]::GetTempFileName()
    try {
      $copilotHookRc = Invoke-Logged 'python' @('-X', 'utf8', $copilotHookPlant, 'install', '--config', $CopilotCfg) $copilotHookLog
      $copilotHookOut = @(Get-Content -LiteralPath $copilotHookLog -Encoding UTF8 -ErrorAction SilentlyContinue |
                          ForEach-Object { "$_".Trim() } | Where-Object { $_ })
      $copilotHookWhy = @($copilotHookOut | Where-Object { $_ -like 'ERROR=*' }) | Select-Object -First 1
      if ($copilotHookRc -ne 0 -or $copilotHookWhy) {
        Write-Host "  ! Copilot 훅 — 등록 실패 · settings.json 은 그대로입니다$(if ($copilotHookWhy) { " ($($copilotHookWhy.Substring('ERROR='.Length)))" }). 마지막 출력:" -ForegroundColor Red
        Show-Log $copilotHookLog
        $Fails.Add('Copilot 훅 (settings.json 병합 실패)')
      } elseif ($copilotHookOut -contains 'CHANGED=1') {
        Write-Host '  Copilot 훅 — 씨앗 연결 도구(copilot-hooks.py)의 훅을 settings.json 에 등록함' -ForegroundColor Green
        $copilotHookBak = @($copilotHookOut | Where-Object { $_ -like 'BACKUP=*' }) | Select-Object -First 1
        if ($copilotHookBak) { Write-Host "     변경 전 파일은 $($copilotHookBak.Substring('BACKUP='.Length)) 에 백업함" }
      } else {
        Write-Host '  Copilot 훅 — 이미 등록됨'
      }
    } finally { Remove-Item -LiteralPath $copilotHookLog -ErrorAction SilentlyContinue }
  }
} elseif ($PickHeld -notcontains 'copilot') {
  # 안 골랐으면 우리 항목(인자에 `copilot-hooks.py` 가 선 것)만 걷는다 — 어댑터의 걷기 판. 고치기 전 원본을 떠 두는 손은 곁의 Codex
  #   병합기라 둘 다 있어야 부른다.
  Remove-UnpickedHooks 'Copilot 훅' $CopilotCfg @($copilotHookPlant, (Join-Path $ConfigSeedHooks 'codex-hook-install.py')) `
                       @('remove', '--config', $CopilotCfg) @('--version') 'python 이'
}
}
. Sync-CopilotHooks

# ── Copilot 스킬 설명 한도 — 사용자 환경변수 `SKILL_CHAR_BUDGET` ─────────────────────────────────────
# Copilot 은 세션에 싣는 스킬 설명 목록을 이 글자 수에서 자른다 — 기본 한도로는 짐 · 저장소의 스킬이 다 안 실려, 잘린 스킬은 이름을
#   불러도 안 열린다. 값은 지금 짐의 스킬 설명이 다 들어가고 남는 크기다. 머리(`COPILOT_`)가 없는 이름이지만 이 설치기가 까는 다른
#   도구는 이 이름을 안 읽는다.
# 장부의 `user-env` 줄(심은 손 `copilot-skills`)로 맞춘다 — 사람이 둔 값은 안 덮고(guard), Copilot 을 빼면 장부의 값 그대로일 때만
#   걷는다. 이 자리에서 안 내놓는 판(`$PickHeld`)은 심지도 걷지도 않는다(`-Hold`).
# 「Claude 홈 설정」 뒤인 이 걸음에 심는다 — 그 앞에서 심으면 그 걸음의 env 밀기가 Claude 의 settings.json 에도 민다. 사용자 환경을
#   읽고 쓰는 손은 「키와 값」의 셋이라 그 걸음이 손을 짓기 전에 멎은 판은 안 맞춘다.
$CopilotSkillBudget = [ordered]@{ SKILL_CHAR_BUDGET = '60000' }
$budgetWant = if ($PickKeys -contains 'copilot') { $CopilotSkillBudget } else { [ordered]@{} }
$budgetHold = if ($PickHeld -contains 'copilot') { [string[]]@($CopilotSkillBudget.Keys) } else { [string[]]@() }
if ($budgetWant.Count -or @(Find-LedgerRows $Ledger 'user-env' 'HKCU' 'copilot-skills').Count) {
  if (-not $UserEnvGet) {
    Write-Host '  ! Copilot 스킬 설명 한도 — 「키와 값」 단계가 끝나지 않아 맞추지 않음 (다음 설치에서 다시 진행)' -ForegroundColor Yellow
  } else {
    $null = Sync-Planted -Ledger $Ledger -Place 'user-env' -At 'HKCU' -By 'copilot-skills' -Want $budgetWant -Mode 'guard' -Hold $budgetHold `
              -Get $UserEnvGet -Set $UserEnvSet -Remove $UserEnvRemove -Label @{ SKILL_CHAR_BUDGET = 'Copilot 스킬 설명 한도(SKILL_CHAR_BUDGET)' } `
              -SayKept -ShowValue
  }
}

# ── Codex 데스크탑의 샌드박스 키의 장부 ─────────────────────────────────────
# 심는 손은 「데스크탑 앱」 걸음(`Set-CodexSandboxKey` · 그 걸음이 낸 `$sbx`)이다 — 데스크탑을 깔기 앞이라 거기 산다. 여기서는 그 결과로
#   장부를 맞춘다: 이번 판에 지었거나 더했으면 우리 것으로 적고, 판이 `$CodexSandboxMode` 를 바꿨으면 장부의 저장된 값 그대로일 때 새 값으로 간다.
#   Codex 를 안 고르게 되면 장부의 값 그대로인 그 키를 걷는다(그 표에 남은 키가 없으면 머리째). 사람이 바꾼 값은 둔다.
# 고른 채 이번 판에 데스크탑을 안 깐 자리(사내)는 심지도 걷지도 않고 장부만 실물에 맞춘다(guard · 걷기 없음) — 키는 이미 깐 데스크탑이 읽고,
#   앱 · 사람이 바꾼 값을 장부에 그대로 두면 끝 검증이 판마다 거짓 빨강을 낸다. 그래서 바뀐 값 · 사라진 값은 장부에서만 뺀다.
# 남기는 이름 — 없음
function Sync-CodexSandboxLedger {
$sbxAt   = ConvertTo-LedgerAt $CodexCfg 'windows'
$sbxDid  = if ($sbx) { [string]$sbx.Did } else { '' }
$sbxOn   = ($sbxDid -ceq 'made' -or $sbxDid -ceq 'added' -or $sbxDid -ceq 'kept')
$sbxGone = -not ($PickKeys -contains 'codex')
$sbxRows = @(Find-LedgerRows $Ledger 'tool' $sbxAt 'codex-sandbox').Count
if ($sbxOn -or $sbxRows) {
  $snap = Get-LedgerSlice $Ledger @('tool') $sbxAt
  $ToolDoc = Open-ToolDoc $CodexCfg 'windows' $true @('sandbox')
  $sbxWant = [ordered]@{}
  if (-not $sbxGone) { $sbxWant['sandbox'] = [string]($CodexSandboxMode | ConvertTo-Json -Compress) }
  $res = Sync-Planted -Ledger $Ledger -Place 'tool' -At $sbxAt -By 'codex-sandbox' -Want $sbxWant -Mode 'guard' -Plant $false -Complete ($sbxOn -or $sbxGone) `
           -Adopt $(if ($sbxDid -ceq 'made' -or $sbxDid -ceq 'added' -or ($sbxOn -and $Ledger.Migrating)) { @('sandbox') } else { @() }) `
           -Get $ToolDocGet -Set $ToolDocSet -Remove $ToolDocRemove -Label @{ sandbox = 'Codex 데스크탑 · 샌드박스 키' } -Where "$CodexCfg 의 [windows]" -Speak
  if ($res.Failed.Count) { Write-Host "  ! Codex 데스크탑 · 샌드박스 키 — 이전 설치 값을 고치지 못함 (그 줄의 형식이 설치기가 쓴 형식과 다름) · 변경하지 않음 ($CodexCfg)" -ForegroundColor Yellow }
  $sv = Save-ToolDoc $ToolDoc
  if ($sv.Did -cne 'same' -and $sv.Did -cne 'written') {
    Set-LedgerSlice $Ledger @('tool') $sbxAt $snap
    Write-Host "  ! Codex 데스크탑 · 샌드박스 키 — 저장하지 못함 ($($sv.Why)) · 변경하지 않음 ($CodexCfg)" -ForegroundColor Yellow
  }
}
}
. Sync-CodexSandboxLedger
$null = Save-PlantLedger $Ledger
