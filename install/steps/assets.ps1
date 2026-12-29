# 걸음 「공용 자산」의 몸 — 설치기(`install.ps1`)가 이 걸음의 문 · 경계 안에서 점으로 싣는다. 층 · 하는 일 · 앞에서 받는 것 ·
#   안 하는 것은 설치기의 걸음 머리가 든다. 설치기와 한 범위에서 돌아 설치기의 값 · 손을 그대로 쓰고, 지은 값을 뒤 걸음에 남긴다.

# ⚠ **씨앗은 거울로 깐다 — 덮어쓰기가 아니다.** `Copy-Item -Recurse -Force` 는 원본에 없는 파일을 안 지운다. 진본에서 부품
#   하나를 걷어도 한 번 깐 기계에는 영영 남고, 씨앗은 있으면 복사되는 자리라 걷힌 것이 계속 새 프로젝트로 퍼진다(「값 파일 이름의 장부」
#   칸의 「심기는 더하기만 한다」와 같은 병).
# ⚠ **설정 저장소가 미는 자리에서는 비켜선다.** 그 저장소의 배포(`deploy.ps1`)와 세션 훅이 `deploy.seeds.conf` 에 적힌 폴더를 저장소
#   최신판으로 같은 자리에 민다 — 둘 다 깔면 이 칸이 릴리스 판으로 되돌리고 저쪽이 다시 미는 일이 자동 실행마다 되풀이되어, 매번
#   「덮어씀」과 백업 폴더가 쌓이고 판 줄(`seeds/.version`)이 튄다. 무엇을 미나는 저장소의 선언(`deploy.seeds.conf` — 배포 · 세션 훅이
#   같은 줄을 읽는다)을 읽는다 — 목록을 따로 들면 저쪽이 폴더를 더하거나 뺀 날 조용히 어긋난다. 홈에 없는 파일은 짐이 아니라 그
#   저장소의 것으로 채운다 — 끝 검증이 그 저장소와 견주고, 저장소를 안 받은 판에는 뒤에서 덮어 줄 배포가 없다. 비켜선 자리에서 원본이 걷은 파일을 걷는 손은 저쪽 배포다(`deploy.ps1` 씨앗 칸).
# ⚠ **`posco` 는 거울이 아니라 장부로 맞춘다** . 그 자리에는 남의 파일이 같이 산다 — 프록시가 제 곁에
#   `opus5_proxy.pid` 와 `proxy.log` 를 쓰고, 시험이 제 결과를 쓴다. 거울로 걷으면 그 파일을 지운다. 그래서 덮어 깔고, 우리가 놓았다고
#   장부에 적은 파일 가운데 원본에서 빠진 것만 걷는다(`Sync-AssetLedger`).
$envAssets = @(
  @{ From = Join-Path $Here 'posco';         To = Join-Path $homeDir 'posco'; Mirror = $false; Ledger = $true
     Name = '사내 환경 문서'; Desc = '게이트웨이·API·오류 기록 — 연동하기 전에 읽어 보세요' }
  @{ From = Join-Path $Here 'seeds\gateway'; To = Join-Path $homeDir 'seeds\gateway'; Mirror = $true
     Name = '게이트웨이 씨앗'; Desc = '새 프로젝트를 시작할 때 복사해서 씁니다' }
  @{ From = Join-Path $Here 'seeds\check';   To = Join-Path $homeDir 'seeds\check'; Mirror = $true
     Name = '검사 씨앗';       Desc = '검사 부품과 모든 저장소에서 쓰는 커밋 게이트 원본 — 저장소의 사본은 이곳을 가리킵니다' }
  # 이것도 스위치를 안 둔다 — 설치 창의 「설정 저장소」 칸을 쓸 사람만 보지만, 칸을 채우려면 저장소가 이미 있어야 하고 그 저장소를
  #   만드는 골든이 이것이다. 켜는 칸으로 두면 안 켠 사람은 그 칸을 채울 길을 못 찾는다.
  @{ From = Join-Path $Here 'seeds\config-repo'; To = $ConfigSeedHome; Mirror = $true
     Name = '설정 저장소 씨앗'; Desc = '「설정 저장소」 항목에 쓸 저장소를 만드는 기본 틀' }
  # 사내 메일을 보내고 읽는 손은 씨앗이 아니라 스킬 company-mail 의 `scripts/` 가 든다 — 스킬 짐으로 깔린다.
)
# ── 홈 씨앗의 임자 — 찾는 자 하나가 정한다 (`Get-OwnedHome`) ──────────────────────────────────
# 찾는 자는 이 짐의 것을 부른다(`Get-ConfigRootGen` — 「설정 저장소」 걸음이 넘길 자리를 재는 그 손) — 홈 사본은 이 걸음이 바로 아래에서
#   같은 판으로 깐다. 처음 까는 판은 저장소가 아직 없어 임자가 없고, 뒤따르는 배포가 새 판으로 덮는다 — 끝 검증이 그때의 임자를 다시 묻는다.
# 묻다 졌으면 노란 줄을 내고 설치 묶음 판으로 깐다 — 비켜서면 임자 없는 PC 의 씨앗이 영영 안 바뀐다.
# 남기는 이름 — `$homeOwners` · `$ownedHome` · `$ownerBash` · `$ownerFinder`
function Install-EnvAssets {
$ownerBash   = Find-GitBash
$ownerFinder = Join-Path $Here 'seeds\config-repo\.githooks\claude-config-path.sh'
$homeOwners = Get-OwnedHome $ownerBash $ownerFinder $configRepoUrls $configRepoRoot
if ($homeOwners.Why -and -not $homeOwners.Roots.Count) { Write-Host "  ! 씨앗을 관리하는 설정 저장소를 확인하지 못함 — 설치 패키지 버전으로 설치 ($($homeOwners.Why))" -ForegroundColor Yellow }
$ownedHome = $homeOwners.Map
foreach ($a in $envAssets) {
  if (-not (Test-Path -LiteralPath $a.From)) { Write-Host "  $($a.Name) — 이 폴더에 없음"; continue }
  $a.Rel = $a.To.Substring($homeDir.Length).TrimStart('\')
  $owner = $ownedHome[$a.Rel]
  $ownFiles = if ($owner) { Get-TrackedFiles (Join-Path $owner $a.Rel) }
  # 추적 파일을 못 물었는데 홈도 비었으면 짐으로 깐다 — 빈 채로 두면 이 씨앗을 읽는 뒤 걸음이 멎는다
  if ($owner -and ($ownFiles -or @(Get-ChildItem -LiteralPath $a.To -Recurse -File -ErrorAction SilentlyContinue).Count)) {
    $a.Owner = $owner
    # 장부의 그 자리 줄은 걷는다 — 그 자리는 이제 저쪽이 미는 판이라, 줄을 두면 임자가 사라진 뒤의 판이 저쪽이 고친 파일을 사람 것으로 읽는다
    if ($a.Ledger) { $null = Sync-AssetLedger $a -Drop }
    try {
      $filled = Copy-MissingFiles (Join-Path $owner $a.Rel) $a.To $ownFiles
      Write-Host "  $($a.Name) — $(if ($filled) { "없던 파일 ${filled}개를 설정 저장소에서 채움" } else { '건너뜀 (설정 저장소에서 관리)' })" -ForegroundColor Green
    } catch {
      Write-Host "  ! $($a.Name) — 없는 파일을 설정 저장소에서 채우지 못함: $(Say-Why $_)" -ForegroundColor Red
      $Fails.Add("$($a.Name) (설정 저장소에서 채우기)")
    }
    Write-Host "     $owner"
    continue
  }
  # ⚠ **못 걷었으면 실패로 센다.** 복사는 그대로 해 모자란 것은 채우지만, 걷기가 진 자리에는 걷힌 부품이 남고 끝 검증은 모자란
  #   것만 물어 여분을 안 문다 — `$Fails` 에 안 적으면 거울이 안 선 판이 초록으로 통과한다.
  if ($a.Mirror -and (Test-Path -LiteralPath $a.To)) {
    try { Remove-Item -LiteralPath $a.To -Recurse -Force -ErrorAction Stop }
    catch {
      Write-Host "  ! $($a.Name) 이전 사본을 제거하지 못함 — $(Say-Why $_)" -ForegroundColor Red
      $Fails.Add("$($a.Name) (이전 사본 제거)")
    }
  }
  New-Item -ItemType Directory -Path $a.To -Force | Out-Null
  Copy-Item -Path (Join-Path $a.From '*') -Destination $a.To -Recurse -Force
  $swept = if ($a.Ledger) { Sync-AssetLedger $a } else { 0 }
  Write-Host "  $($a.Name) — $(if ($a.Mirror) { '복사함' } elseif ($swept) { "설치 완료 (원본에서 빠진 파일 ${swept}개 정리)" } else { '설치 완료' })" -ForegroundColor Green
  Write-Host "     $($a.To)"
  Write-Host "     $($a.Desc)"
}
}
. Install-EnvAssets

# ── 걷은 씨앗 — 진본이 씨앗 표에서 뺀 폴더를 홈에서 걷는다 ──────────────
# 표에서 줄만 빼면 이미 깐 홈의 사본은 아무도 안 걷어, 낡은 손이 그 자리에서 조용히 계속 불린다. 목록은 짐의 `kit\deploy.seeds.retired.conf`
#   다 — 설정 저장소(claude-config)의 같은 이름 선언을 뽑는 자가 그대로 싣고, 그 저장소의 배포 · 세션 훅이 같은 줄을 읽는다. 여기 이름을
#   늘어놓지 않는다 — 늘어놓으면 표에서 폴더를 뺀 날 이 칸만 낡는다.
# 지우지 않고 폴더째 옮긴다(`~/.claude/backups/install-seeds-<시각>/`) — 거울로 깔던 자리라 폴더째 우리 것이었지만, 지난 설치 뒤 사람이
#   둔 파일이 함께 들 수 있다(걷힌 룰과 같은 까닭).
# 비켜서는 자리가 셋이다 — 이 설치가 그 폴더를 방금 깔았다(`$envAssets` — 두 목록이 어긋났다 · 걷으면 설치마다 깔고 걷는다), 설정 저장소가
#   그 폴더를 아직 민다(`$ownedHome` — 그 저장소가 이 짐보다 기존 설치본이다), 설정 저장소가 홈 씨앗의 원본이다(그 뿌리에 `deploy.seeds.conf`) —
#   그쪽 배포 · 세션 훅이 그 저장소 이력으로 저장소가 놓은 파일만 걷고 사람의 파일은 둔다. 두 손이 같은 폴더를 다른 자로 걷지 않게 한다.
# 남기는 이름 — 없음
function Move-RetiredSeeds {
$retiredList = Join-Path $Kit 'deploy.seeds.retired.conf'
$seedSource = @($homeOwners.Roots | Where-Object { Test-Path -LiteralPath (Join-Path $_ 'deploy.seeds.conf') -PathType Leaf }) | Select-Object -First 1
if (-not (Test-Path -LiteralPath $retiredList -PathType Leaf)) {
  Write-Host "  ! 걷은 씨앗 목록이 설치 패키지에 없음 — 홈에 남은 옛 씨앗 폴더를 확인하지 못함 ($retiredList)" -ForegroundColor Red
  $Fails.Add('걷은 씨앗 목록 (설치 패키지에 없음)')
} else {
  $retiredBk = $null
  foreach ($ln in (Get-Content -LiteralPath $retiredList -Encoding UTF8)) {
    $rel = (($ln -replace '#.*$', '').Trim()) -replace '/', '\'
    if (-not $rel) { continue }
    $at = Join-Path $homeDir $rel
    if (-not (Test-Path -LiteralPath $at -PathType Container)) { continue }
    if (@($envAssets | Where-Object { $_.To -ieq $at }).Count) {
      Write-Host "  ! 걷은 씨앗 $rel — 이 설치가 까는 폴더라 걷지 않음 (설치 패키지의 두 목록이 어긋남)" -ForegroundColor Yellow
      continue
    }
    $owner = $ownedHome[$rel]
    if (-not $owner) { $owner = $seedSource }
    if ($owner) {
      Write-Host "  걷은 씨앗 $rel — 건너뜀 (설정 저장소에서 관리)" -ForegroundColor Green
      Write-Host "     $owner"
      continue
    }
    if (-not $retiredBk) { $retiredBk = Get-FreePath (Join-Path (Join-Path $homeDir 'backups') ('install-seeds-' + (Get-Date -Format 'yyyyMMdd-HHmmss'))) }
    $to = Join-Path $retiredBk $rel
    try {
      New-Item -ItemType Directory -Path (Split-Path $to -Parent) -Force -ErrorAction Stop | Out-Null
      Move-Item -LiteralPath $at -Destination $to -ErrorAction Stop
      Write-Host "  걷은 씨앗 $rel — 더 이상 쓰지 않는 씨앗이라 제거함 (옮긴 위치: $to)" -ForegroundColor Green
    } catch {
      Write-Host "  ! 걷은 씨앗 $rel 을 옮기지 못함 — $(Say-Why $_) ($at)" -ForegroundColor Red
      $Fails.Add("걷은 씨앗 $rel (옮기기)")
    }
  }
}
}
. Move-RetiredSeeds

# ── 씨앗의 판 줄 — 홈 사본이 **어느 판에서 왔나**를 그 자리에 남긴다 ──────────────
# 홈 사본을 진본으로 믿고 재는 자가 있다(`seeds/check/_check/borrowed_check.py`) — 홈 뿌리는 git 나무가 아니라 판을 물을 데가
#   없어, 이 줄이 없으면 그 자는 오늘 날짜를 내고 낡은 홈과 견준 초록이 최신처럼 읽힌다.
# 여기가 적는 것은 릴리스 판이다 — 설정 저장소를 든 사람 자리에서는 같은 파일에 세션 훅 몸통(`session-start-body.sh`) ·
#   `deploy.ps1` 이 커밋 해시를 적는다. 값은 둘이어도 묻는 물음(「이 홈 사본이 어디서 왔나」)은 같다.
# ⚠ **판이 그대로면 안 쓴다.** 날짜 칸은 「이 판이 홈에 깔린 날」이고 돌린 날이 아니다 — 자동 실행이 매일 도는 자리라, 매번
#   덮으면 그 날짜가 늘 오늘이라 낡음을 말하지 않는다. 씨앗을 민 뒤에 적어야 「그 판이 깔렸다」가 참이다.
# ⚠ **씨앗 하나라도 설정 저장소가 들면 안 쓴다** — 그 자리의 판 줄은 저쪽 배포가 커밋 해시로 적는다. 여기서 판 번호로 덮으면
#   위 비켜서기를 해도 이 한 줄이 매번 튄다.
# 남기는 이름 — 없음
function Write-SeedVersionLine {
$seedRoot = Join-Path $homeDir 'seeds'
$seedOwned = [bool]@($envAssets | Where-Object { $_.Owner -and $_.To -like "$seedRoot\*" }).Count
if ((Test-Path -LiteralPath $seedRoot) -and $DistVersion -and -not $seedOwned) {
  $seedVerFile = Join-Path $seedRoot '.version'
  $seedVerNow = ''
  if (Test-Path -LiteralPath $seedVerFile) {
    try {
      $seedVerNow = (([string](Get-Content -LiteralPath $seedVerFile -TotalCount 1 -Encoding UTF8)) `
                      -replace "^﻿", '').Trim().Split(' ')[0]
    } catch { $seedVerNow = '' }
  }
  if ($seedVerNow -ne $DistVersion) {
    # ⚠ **BOM 없이 쓴다** — 읽는 자가 파이썬이고, 그 세 바이트가 판 번호 앞에 붙으면
    #   화면에는 멀쩡히 찍히고 견주는 자리에서만 안 맞는다.
    $seedVerLine = "$DistVersion $(Get-Date -Format 'yyyy-MM-dd')`n"
    [IO.File]::WriteAllText($seedVerFile, $seedVerLine, (New-Object Text.UTF8Encoding($false)))
    Write-Host "  씨앗 버전 — $DistVersion" -ForegroundColor Green
  }
}
}
. Write-SeedVersionLine

# ── 씨앗이 드는 파이썬 패키지 — **부품이 오는 자리에 의존성도 온다** ──────
# 검사 씨앗의 그림 줄이기(`_shrink.py`)가 PIL 을 든다. 씨앗은 스위치를 안 타고 누구의 PC 에나 서므로
# 의존성도 규범·룰·스킬 칸이 아니라 여기 선다.
# 이름은 이 파일에 없다 — 값 파일의 `#pip-packages = 이름 …` 이 들고(「준비」가 `$pipPkgs` 로 읽는다), 몸통은 까는 법만 안다
#   (`#gateway-proxy` · `#codex-config` 와 같은 결). 읽는 값 파일은 배포본의 것이다(`$DistEnvFile` 곁말).
# 까는 부름은 「프로그램」 걸음 끝에서 백그라운드로 띄워 두었다(`Start-PipPackages` — 까는 법 · `--no-compile` 의 까닭은 그 머리말이 든다).
#   여기서는 그 결과를 거둔다 — 거두기는 이 걸음 경계의 `finally` 다(`Complete-PipPackages`). 그 걸음이 띄우기 전에 멎었으면 여기서 띄우고
#   바로 거둔다.
#   이미 있으면 pip 가 망에 안 묻고 끝나 로그온 자동 실행이 매번 불러도 된다.
if ($pipPkgs -and -not $pipAsked) {
  Start-PipPackages $pipPkgs -Now
  $pipAsked = $true
}

# ── Teams 로 보내기 · 답장이 쓰는 PowerShell 모듈 — 「프로그램」 걸음이 띄우기 전에 멎은 판만 여기서 띄운다. 거두기는 위와 같이 `finally` 다 ──
if (-not $graphAsked -and (Test-GraphModuleWanted)) {
  Start-GraphModule $graphHand -Now
  $graphAsked = $true
}
