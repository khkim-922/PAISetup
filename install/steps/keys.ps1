# 걸음 「키와 값」의 몸 — 설치기(`install.ps1`)가 이 걸음의 문 · 경계 안에서 점으로 싣는다. 층 · 하는 일 · 앞에서 받는 것 ·
#   안 하는 것은 설치기의 걸음 머리가 든다. 설치기와 한 범위에서 돌아 설치기의 값 · 손을 그대로 쓰고, 지은 값을 뒤 걸음에 남긴다.

# 맡기기 모델 — agy · Codex 러너가 고를 모델을 맡기기 모델 표(짐의 스킬 `agent-envelope` 폴더의 `models.conf`)에서 옮겨
#   사용자 환경변수로 심는다. 자리 · 도구 · 무게마다 무엇을 대나와 그 까닭은 표가 들고, 여기는 이
#   자리(`$ModelSite`)의 줄을 러너의 자리 값으로 옮기기만 한다(`Read-ModelTable`). 표는 이 설치가 홈에 놓는 그 스킬의 것이다.
# 표를 못 읽으면 모델 값을 안 건드리고 빨갛게 끝낸다 — 말없이 지나가면 러너가 이전 값으로 돌고 설치는 초록이다.
# 맡기기를 안 세우는 판도 표를 읽는다 — 그 판은 `Remove-OurRunnerVars` 가 표의 값으로 앞 판이 심은 우리 값을 가려 걷고, 「Claude
#   홈 설정」이 같은 표로 settings.json 의 러너 사본을 가른다. 그 판에서 못 읽은 것은 노란 줄이다 — 심을 것이 없고 걷을 것만 못 가린다.
# ⚠ **다른 자리의 값은 우리가 심은 글자 그대로일 때만 걷는다**(`Remove-OtherSiteVars`).
$ModelTable = Read-ModelTable (Join-Path $KitSkills 'agent-envelope\models.conf')
if ($ModelTable.Why -and ($wantAgyDelegate -or $wantCcBg)) {
  Write-Host "  ! 위임 모델 표를 읽지 못함 — agy · Codex 모델 값을 변경하지 않음 ($($ModelTable.Why))" -ForegroundColor Red
  $Fails.Add("위임 모델 표 ($($ModelTable.Why))")
} elseif ($ModelTable.Why) {
  Write-Host "  ! 위임 모델 표를 읽지 못함 — 사용하지 않는 위임의 이전 모델 값을 구분할 수 없어 정리하지 않음 ($($ModelTable.Why))" -ForegroundColor Yellow
}
# agy — 래퍼(스킬 `agy-background`)가 읽는다
$AgyModelVarsBySite = $ModelTable.Agy
$AgyModelVars       = $AgyModelVarsBySite[$ModelSite]
# agy 맡기기 모델 값을 이 자리 것으로 심거나 안 세우는 판의 우리 값을 걷는다
# 남기는 이름 — 없음
function Set-AgyModelVars {
if ($wantAgyDelegate) {
  foreach ($k in $AgyModelVars.Keys) {
    if ([Environment]::GetEnvironmentVariable($k, 'User') -eq $AgyModelVars[$k]) {
      Write-Host "  $k — 이미 설정됨"
    } else {
      Plant-Var $k $AgyModelVars[$k]
    }
  }
  Remove-OtherSiteVars $AgyModelVarsBySite $ModelSite
} else {
  # 안 세우는 맡기기 — 끈 기능의 값도 심은 손이 걷는다(우리 값 그대로인 것만 · 사람 값은 둔다)
  Remove-OurRunnerVars $AgyModelVarsBySite 'agy 위임을 사용하지 않음'
}
}
. Set-AgyModelVars

# Codex · Copilot — 위 `$CcBgVars`(이 자리의 것)에 표가 이 자리에 준 Codex 모델(맡기기 · 기본)을 더해 심는다. 래퍼(스킬
#   `codex-copilot-background`)가 읽는다. 두 자리가 다 드는 이름은 덮으면 끝이고, 한 자리에만 선 Codex 모델은 agy 와 같은 손이
#   걷는다.
foreach ($s in @($ModelTable.Codex.Keys)) {
  foreach ($k in $ModelTable.Codex[$s].Keys) { $CcBgVarsBySite[$s][$k] = $ModelTable.Codex[$s][$k] }
}
# Codex · Copilot 맡기기 값을 이 자리 것으로 심거나 안 세우는 판의 우리 값을 걷는다
# 남기는 이름 — 없음
function Set-CcBgModelVars {
if ($wantCcBg) {
  foreach ($k in $CcBgVars.Keys) {
    if ([Environment]::GetEnvironmentVariable($k, 'User') -eq $CcBgVars[$k]) {
      Write-Host "  $k — 이미 설정됨"
    } else {
      Plant-Var $k $CcBgVars[$k]
    }
  }
  Remove-OtherSiteVars $CcBgVarsBySite $ModelSite
} else {
  Remove-OurRunnerVars $CcBgVarsBySite 'Codex · Copilot 위임을 사용하지 않음'
}
}
. Set-CcBgModelVars
# 래퍼가 Codex 를 샌드박스 없이 띄우게 되어 안 읽는 자리 값 — 앞 판이 심은 값(`unelevated`) 그대로면 걷고, 다르면 사람이 둔 것이라 둔다
if ([Environment]::GetEnvironmentVariable('CC_BG_CODEX_WIN_SANDBOX', 'User') -eq 'unelevated') {
  Remove-UserVar 'CC_BG_CODEX_WIN_SANDBOX' '래퍼가 Codex 를 샌드박스 없이 띄워 안 읽음'
}

# ── 맡기기 러너 값의 장부 — 표에서 빠지거나 `-` 가 된 이름 · 값이 바뀐 이름은 장부로 걷는다 ─────────────────
# 위 두 손은 오늘 표의 값으로만 우리 것을 가른다 — 표에서 빠진 이름과 표가 값을 바꾼 이름의 저장된 값은 그 손이 못 본다. 장부 손이 그 몫을
#   든다: 오늘 표의 어느 자리 값과 같은 것은 위 손의 몫으로 두고(`-Owned`), 장부의 우리 값 그대로인 나머지를 걷는다. 심는 것은 위 고리가
#   이미 했다 — 장부 손은 그것을 적고, 대소문자만 다른 값을 맞춘다(그 고리는 대소문자를 안 가려 「이미 맞다」로 지난다). 표를 못 읽은
#   판은 안 걷는다 — 그 판의 선언이 반쪽이다.
# 사용자 환경을 읽고 쓰는 손 셋 — 「값 파일 이름의 장부」 칸도 쓴다. 심기 · 걷기는 `Plant-Var` · `Remove-UserVar` 가 들고 줄도 그 둘이 찍는다.
$Ledger = Read-PlantLedger $ClaudePlantLedger
$script:LedgerMigrating = $Ledger.Migrating   # 이 판이 장부를 처음 세우나 — 판에 한 번 정한다(`Read-RunLedger`)
if ($Ledger.Why) { Write-Host "  ! 설치 기록을 읽지 못함 ($($Ledger.Why)) — 이번에는 설정만 하고 기록에 따른 정리는 하지 않음 ($ClaudePlantLedger)" -ForegroundColor Yellow }
$UserEnvGet    = { param($n) $v = [Environment]::GetEnvironmentVariable($n, 'User'); if ($v) { $v } else { $null } }
$UserEnvSet    = { param($n, $v) $f0 = $script:Fails.Count; Plant-Var $n $v; $script:Fails.Count -eq $f0 }
$UserEnvRemove = { param($n, $v) $f0 = $script:Fails.Count; Remove-UserVar $n '이전 설치가 설정한 값 · 이번에는 사용 안 함'; $script:Fails.Count -eq $f0 }
foreach ($g in @(@{ By = 'agy-model'; On = $wantAgyDelegate; Want = $AgyModelVars; Known = (Get-SiteValues @(, $AgyModelVarsBySite)) },
                 @{ By = 'ccbg';      On = $wantCcBg;        Want = $CcBgVars;     Known = (Get-SiteValues @(, $CcBgVarsBySite)) })) {
  $RunnerKnown = $g.Known
  $null = Sync-Planted -Ledger $Ledger -Place 'user-env' -At 'HKCU' -By $g.By -Want $(if ($g.On -and $g.Want) { $g.Want } else { [ordered]@{} }) `
            -Complete (-not $ModelTable.Why) -Get $UserEnvGet -Set $UserEnvSet -Remove $UserEnvRemove `
            -Owned { param($n, $c) @($RunnerKnown[$n]) -ccontains $c }
}

# ── 값 — 파일이 들면 읽고, 없으면 묻는다 ─────────────────────────────────────
# ⚠ **`#config-repo` 가 있어도 여기서 받는다.** 회사 키는 설치 창(또는 `install.env`)이 받고 이 파일이 심는다 — 저장소에 넘기면
#   설치 몸통이 없는 저장소를 쓰는 사람은 키가 어디에도 안 심긴다. 저장소가 드는 것은 사람에게 딸린 것(개인 키 · 형제 저장소)이다.
# 값 줄은 짐의 것이고, 사람이 넣은 키 · 주소만 얹는다(`Read-RunValues`).
$fromFile  = Read-RunValues $DistEnvFile $EnvFile $TypedGatewayUrl
if ($fromFile.Count -gt 0) { Write-Host "  install.env 설정값 $($fromFile.Count)개" }

# 게이트웨이를 쓰나 — **자리에서 난다**(「준비」의 `$inside`). 사내면 쓰고, 사외면 값 파일이 주소를 들어도 안 쓴다.
# ⚠ **주소로 가르지 않는다.** 사내인데 주소가 없는 판(사외로 처음 깐 PC 의 사내 회차)을 「게이트웨이를 안 쓰는 자리」로 읽으면
#   아래 「사외로 간 자리의 사내 잔재」 칸이 회사 PC 의 감시 작업 · 프록시를 걷고 구독 로그인도 안 서서, 아무 데도 못 붙은 채
#   끝난다. 그 판은 아래 표 갈래가 주소를 묻고(콘솔) · 비었으면 「미입력」 빨강으로 끝난다 — 회사 키를 쓰는 제품을 골랐을 때만이다
#   (`$needGateway`). 감시 작업을 심는 문(`$wantProxy`)과 걷는 문(「로컬 프록시 걷기」)이 이 한 사실과 고른 제품을 묻는다.
# ⚠ **자리가 값보다 먼저다.** 배포본은 사내용으로 뽑혀 그 값 파일을 사외 PC 에서 돌리는 일이 난다 — 사내에 안 닿는 자리에 사내
#   주소를 심으면 안 닿는 곳을 가리킨 채 「설정됐다」로 보인다.
$useGateway = $inside
# 값 파일이 든 게이트웨이 값 — **버리기 전에 쥔다.** 아래 「사외로 간 자리의 사내 잔재」 칸이 「사용자 환경에 남은 이것이 우리
#   것인가」를 이 값으로 가른다 — 버린 뒤에는 남의 키와 우리 키를 못 갈라 걷어도 되는 것만 걷을 수 없다.
$ourGateway = @{}
if ($useGateway) {
  Write-Host "  사내 — 게이트웨이 사용"
} else {
  Write-Host "  사외 — 게이트웨이 사용 안 함"
  Write-Host '    구독 계정 로그인으로 사용합니다 (claude auth login)'
  # 값 파일이 든 사내 값을 버린다 — 안 버리면 아래 루프가 그대로 심는다.
  foreach ($v in $Vars) {
    if (-not $v.Gateway) { continue }
    if ($fromFile[$v.Name]) { $ourGateway[$v.Name] = $fromFile[$v.Name] }
    $fromFile.Remove($v.Name)
  }
}

# ── 회사 키 — 이 판이 회사 키로 아는 값 · 우리 게이트웨이 주소 · 설치기 폴더에 둔 덩이 ─────────────────
# 걷는 자리(아래 「안 세우는 회사 키 이름」 · 「사외로 간 자리의 사내 잔재」 칸 · 「Claude 홈 설정」의 `env`)는 이름도 「이번 판에
#   심었나」도 「주소가 있나」도 아니라 값으로 우리 것을 가른다(`Test-CompanyKey`). 아는 값은 값 파일이 든 키 · 덩이의 키 · 게이트웨이를
#   쓰는 판의 사용자 환경 키와 이번에 심은 키 · 사외 판에서 우리 주소와 짝으로 선 키다(사용자 환경의 짝은 「사외로 간 자리의 사내 잔재」
#   칸이, 홈 settings.json 의 짝은 이 칸 끝이 더한다).
# 덩이(`$CompanyKeyBlob`)는 자리가 바뀌어도 키를 잃지 않게 둔다 — 키를 심은 사내 판이 맞추고, 사외 판이 사용자 환경에서 키를
#   걷기 바로 앞에 쓰고, 값 파일에도 환경에도 키가 없는 사내 판이 풀어 심는다. 이 사용자만 푸는 암호라 평문은 디스크에 안 닿는다.
$script:CompanyKeys = New-Object System.Collections.Generic.List[string]
$keyBlob = Read-CompanyKeyBlob $CompanyKeyBlob
if ($keyBlob.Why) {
  Write-Host "  ! 설치 폴더에 보관한 회사 키를 열지 못함 ($($keyBlob.Why)) — 사내에서 키가 없으면 설치 창에 다시 입력하세요" -ForegroundColor Yellow
}
Add-CompanyKey $fromFile['ANTHROPIC_AUTH_TOKEN']
Add-CompanyKey $ourGateway['ANTHROPIC_AUTH_TOKEN']
Add-CompanyKey $keyBlob.Key
if ($useGateway) { Add-CompanyKey ([Environment]::GetEnvironmentVariable('ANTHROPIC_AUTH_TOKEN', 'User')) }

# 우리 게이트웨이 주소(`Test-OurGatewayUrl` 이 견주는 것) — 이번 값 파일이 든 주소(사외면 버리기 전에 쥔 `$ourGateway`)와 이 판 짐의 값
#   파일(`$DistEnvFile`)이 든 주소다. 짐을 같이 보는 것은 사외 창이 주소를 안 넘기기 때문이다. 그 밖의 주소는 루프백이어도 사람 것이다.
$OurGatewayUrls = @(@($ourGateway['ANTHROPIC_BASE_URL'], (Read-EnvFile $DistEnvFile)['ANTHROPIC_BASE_URL']) | Where-Object { $_ })

# 사외 판은 홈 settings.json 의 `env` 에서 우리 주소와 짝으로 선 키(v1.x 가 그 파일에 민 짝)도 회사 키로 세운다 — 사용자 환경의 별칭을
#   가르는 「사외로 간 자리의 사내 잔재」 칸보다 앞에 알아야 한 판으로 걷힌다(그 파일을 걷는 「Claude 홈 설정」은 그 뒤에 돈다). 덩이가
#   비었으면 여기서 둔다 — 사용자 환경의 키가 이미 걷힌 PC 는 그 파일이 키를 든 마지막 자리다. 읽기만 하고, 못 읽으면 넘어간다(그 걸음이
#   빨갛게 문다).
if (-not $useGateway) {
  $homePair = $null
  try { $homePair = (Get-Content -LiteralPath (Join-Path $homeDir 'settings.json') -Raw -Encoding UTF8 -ErrorAction Stop | ConvertFrom-Json).env } catch { }
  if ($homePair -and $homePair.PSObject.Properties['ANTHROPIC_AUTH_TOKEN'] -and $homePair.PSObject.Properties['ANTHROPIC_BASE_URL'] -and
      (Test-OurGatewayUrl ([string]$homePair.ANTHROPIC_BASE_URL) $OurGatewayUrls)) {
    $pairKey = [string]$homePair.ANTHROPIC_AUTH_TOKEN
    Add-CompanyKey $pairKey
    if (-not $keyBlob.Key) { $null = Save-CompanyKeyBlob $keyBlob $CompanyKeyBlob $pairKey '제거하기 전에 설치 폴더에 이 사용자만 열 수 있게 암호화해 보관함 · 사내로 돌아오면 다시 설정합니다' }
  }
}

# 표의 값을 심는다 — 비었으면 환경 · 덩이에서 받고 그래도 없으면 묻는다
# 남기는 이름 — 없음
function Set-TableValues {
foreach ($v in $Vars) {
  if ($Uninstalling) { continue }   # 걷어내기는 심을 것이 없다 — 남은 우리 값은 아래 장부 · 「사내 잔재」 칸이 걷는다
  $val = $fromFile[$v.Name]

  # 파일에 없는 비밀은 환경변수에 이미 심긴 값을 쓴다 — 사람이 매번 다시 칠 까닭이 없고, 자동 실행이 키 없는 값 파일로 서는 것도
  #   이 줄 덕이다. 묻는 것은 `Secret` 이다 — 환경에서 되읽는 것은 사람마다 다른 키뿐이고, 주소는 짐의 사실이라(`Read-RunValues`) 환경에 남은 저장된 주소로 메우지 않는다.
  # ⚠ **같은 이름만 본다 — 별칭은 안 본다.** `OPENAI_API_KEY` · `GEMINI_API_KEY` 는 회사 키에서 파생된 사본이다(아래 「회사 키의
  #   다른 이름 둘」 칸이 한 방향으로만 심는다). 거꾸로 읽으면 제 OpenAI 키를 넣어 둔 사람의 값이 회사 키 자리에 심기는데, 칸이
  #   가려져 있어 무엇이 들어갔는지 아무도 못 본다.
  if (-not $val -and $v.Secret -and $useGateway) {
    $envVal = [Environment]::GetEnvironmentVariable($v.Name, 'User')
    if (-not $envVal) { $envVal = [Environment]::GetEnvironmentVariable($v.Name, 'Process') }
    if ($envVal) {
      $val = $envVal
      Write-Host "  $($v.Name) — 환경 변수에 있는 값 사용" -ForegroundColor Cyan
    } elseif ($v.Name -ceq 'ANTHROPIC_AUTH_TOKEN' -and $keyBlob.Key) {
      # 사외 판이 걷고 덩이로 둔 키 — 다시 묻지 않고 심는다. 별칭 둘은 아래 칸이 심은 키에서 다시 짓는다.
      $val = $keyBlob.Key
      Write-Host "  $($v.Name) — 설치 폴더에 암호화해 보관한 회사 키 사용" -ForegroundColor Cyan
    }
  }

  # 게이트웨이를 안 쓰는 자리에서는 그쪽 이름을 아예 안 본다
  if ($v.Gateway -and -not $useGateway) { continue }
  # 사내 전용 이름도 같다 — 아래 「값 파일이 든 나머지 이름」 칸과 같은 문(`$InsideOnly`)을 묻는다
  if (-not $useGateway -and ($InsideOnly -contains $v.Name)) {
    if ($val) { Write-Host "  $($v.Name) — 건너뜀 (사내 전용)" -ForegroundColor Yellow }
    continue
  }
  # 게이트웨이를 쓰는 제품을 안 고른 사내 판은 빈 게이트웨이 값을 묻지도 빨갛게 내지도 않는다 — 있는 값은 그대로 심어, 앞 판이 심은
  #   값을 장부가 걷지 않고 다음에 그 제품을 고르는 판이 다시 묻지 않는다.
  if (-not $val -and $v.Gateway -and -not $needGateway) {
    Write-Host "  $($v.Name) — 비어 있음 (회사 키를 쓰는 도구를 고르지 않음)"
    continue
  }

  if (-not $val -and -not $Yes) {
    Write-Host ''
    Write-Host "  $($v.Name)" -ForegroundColor Yellow
    Write-Host "    $($v.Desc)"
    if (-not $v.Gateway) { Write-Host '    (없으면 그냥 Enter)' }
    if ($v.Secret) {
      $sec = Read-Host '    >' -AsSecureString
      $bstr = [Runtime.InteropServices.Marshal]::SecureStringToBSTR($sec)
      $val  = [Runtime.InteropServices.Marshal]::PtrToStringBSTR($bstr)
      [Runtime.InteropServices.Marshal]::ZeroFreeBSTR($bstr)
    } else {
      $val = Read-Host '    >'
    }
    if ($val) { $val = $val.Trim() }
  }

  # ⚠ **빈 값은 안 심는다.** 심으면 판정이 「있다」로 뒤집혀 부재가 조용해진다.
  if (-not $val) {
    if ($v.Gateway -and $useGateway) {
      Write-Host "  ! $($v.Name) 이 비어 있음 — 이 값이 없으면 확장이 게이트웨이에 연결할 수 없습니다" -ForegroundColor Red
      $Fails.Add("$($v.Name) 미입력")
    }
    continue
  }

  Plant-Var $v.Name $val
}
}
. Set-TableValues

# ── 짐의 키 줄을 이번에 심은 키로 맞춘다 — 자동 실행이 저장된 키를 되살리지 않게 ─────────────────────────────
# 자동 실행은 키를 넘기지 않아 키를 짐의 값 파일 → 사용자 환경 차례로 읽는다(`Read-RunValues` · 위 고리). 짐에 키를 적어 둔 PC 에서 창에
#   새 키를 넣으면 이번 판은 새 키를 심지만, 다음 로그온 · 밤 회차는 짐의 저장된 키를 다시 심는다. 그래서 넘겨받은 키가 짐의 키와 다르면 짐의
#   그 줄을 새 키로 고친다 — 다음 회차가 읽는 원본이 사람이 마지막으로 넣은 키 하나가 된다.
# 짐이 키를 안 들면(배포본의 기본 — 키 줄이 비었다) 안 건드린다 — 그 PC 는 사용자 환경이 원본이다. 짐이 따로 없는 판(넘겨받은 파일이 곧
#   짐)도 안 건드린다. 그 줄 말고는 바이트 그대로 둔다.
# 남기는 이름 — 없음
function Sync-DistKeyLine {
$distKey = [string](Read-EnvFile $DistEnvFile)['ANTHROPIC_AUTH_TOKEN']
$plantedKey = [string]$Planted['ANTHROPIC_AUTH_TOKEN']
if ($useGateway -and $DistEnvFile -ne $EnvFile -and $distKey -and $plantedKey -and $distKey -cne $plantedKey) {
  try {
    $distOld = [IO.File]::ReadAllBytes($DistEnvFile)
    $hasBom = $distOld.Length -ge 3 -and $distOld[0] -eq 0xEF -and $distOld[1] -eq 0xBB -and $distOld[2] -eq 0xBF
    $distText = (New-Object Text.UTF8Encoding($false)).GetString($distOld, $(if ($hasBom) { 3 } else { 0 }), $distOld.Length - $(if ($hasBom) { 3 } else { 0 }))
    $distNew = [regex]::Replace($distText, '(?m)^(\s*ANTHROPIC_AUTH_TOKEN\s*=)[^\r\n]*', { param($m) $m.Groups[1].Value + $plantedKey })
    $distBytes = [byte[]](@($(if ($hasBom) { (New-Object Text.UTF8Encoding($true)).GetPreamble() })) + @((New-Object Text.UTF8Encoding($false)).GetBytes($distNew)))
    $distWrote = Write-FileSafely $DistEnvFile $distBytes $distOld
    if ($distWrote.Did -ceq 'written' -or $distWrote.Did -ceq 'unlinked') {
      Write-Host '  ANTHROPIC_AUTH_TOKEN — 설치 폴더의 install.env 키도 새 키로 바꿈 (자동 실행이 이전 키를 다시 설정하지 않게)' -ForegroundColor Cyan
    } elseif ($distWrote.Did -cne 'same') {
      throw $distWrote.Why
    }
  } catch {
    Write-Host "  ! 설치 폴더의 install.env 키를 새 키로 바꾸지 못함 — $(Say-Why $_)" -ForegroundColor Red
    Write-Host "      그대로 두면 다음 자동 실행이 이전 키를 다시 설정합니다 — 그 파일의 ANTHROPIC_AUTH_TOKEN 줄을 직접 고치세요: $DistEnvFile"
    $Fails.Add('설치 폴더의 install.env 키 (새 키로 바꾸지 못함)')
  }
}
}
. Sync-DistKeyLine

# ── 값 파일이 든 나머지 이름 — **몸통이 모르는 것도 심는다** ────────────────
# 위 표(`$Vars`)는 「물을 것」이라 회사 공통 설정을 다 들지 않는다 — 표에 있는 것만 심으면 파일이 실어 보낸 나머지가 조용히
#   버려진다. 그래서 표를 안 보고 파일을 본다.
# ⚠ **여기에도 자리 게이트가 선다.** 위 표 갈래는 `Gateway` 표시로 사외를 거르지만 이 칸에는 그 표시가 없다 — 사외로 판정한
#   기계에 프록시 주소(루프백 값)를 심으면 프로그램은 멀쩡히 서고 나갈 때만 죽은 포트로 나간다. 가르는 것은
#   표시가 아니라 값이다(`Test-ProxyValue`) — 값 파일은 늘어나고 표는 안 늘어난다.
$known = $Vars | ForEach-Object { $_.Name }
foreach ($k in $fromFile.Keys) {
  if ($known -contains $k) { continue }
  if ($Uninstalling) { continue }   # 걷어내기는 심을 것이 없다
  $val = $fromFile[$k]
  if (-not $val) { continue }
  if (-not $useGateway -and (Test-ProxyValue $val)) {
    Write-Host "  $k — 건너뜀 (사외에서는 프록시를 쓰지 않음: $val)" -ForegroundColor Yellow
    continue
  }
  if (-not $useGateway -and ($InsideOnly -contains $k)) {
    Write-Host "  $k — 건너뜀 (사내 전용)" -ForegroundColor Yellow
    continue
  }
  Plant-Var $k $val
}

# ── 회사 키의 다른 이름 둘 — **한 번 받은 것을 이름만 바꿔 심는다** ─────────────
# 회사 키는 하나인데 읽는 이름이 셋이다 — Claude Code 는 `ANTHROPIC_AUTH_TOKEN`, Codex CLI 는 `config.toml` 의 `env_key` 가 가리키는
#   `OPENAI_API_KEY`, 안티그래비티(`agy`)는 `GEMINI_API_KEY`. 세 번 묻지 않고 한 번 받아 파생한다.
# ⚠ **필요한 것만 심는다.** 그 CLI 를 안 세우는 자리(사외)에 이 이름을 심으면, 같은
#   이름을 다른 뜻으로 쓰는 도구(구글 직결 키)가 회사 키를 집어 조용히 죽는다.
$KeyAliases = @(
  @{ Name='OPENAI_API_KEY'; Need='codex';  Tool='Codex' }
  @{ Name='GEMINI_API_KEY'; Need='gemini'; Tool='안티그래비티' }
)
if ($useGateway -and $Planted['ANTHROPIC_AUTH_TOKEN']) {
  # 심은 키를 회사 키로 세우고 덩이를 맞춘다 — 사외로 나가 사용자 환경에서 걷힌 뒤 돌아온 판이 이 덩이에서 받는다.
  Add-CompanyKey $Planted['ANTHROPIC_AUTH_TOKEN']
  $null = Save-CompanyKeyBlob $keyBlob $CompanyKeyBlob $Planted['ANTHROPIC_AUTH_TOKEN'] '설치 폴더에 이 사용자만 열 수 있게 암호화해 보관함 · 사외에서 제거되어도 사내로 돌아오면 다시 설정합니다'
  foreach ($k in $KeyAliases) {
    if (-not $wantNeed[$k.Need]) { continue }
    Plant-Var $k.Name $Planted['ANTHROPIC_AUTH_TOKEN']
  }
  # ── 회사 키를 제치는 이름 하나 — **말은 하고 지우지는 않는다** ──
  # `GOOGLE_API_KEY` 가 남아 있으면 `agy` 가 회사 키를 제치고 그쪽을 집는다
  #   («Both GOOGLE_API_KEY and GEMINI_API_KEY are set. Using GOOGLE_API_KEY.») — 답은 오는데 게이트웨이가 아니라 구글에서 온다.
  # 지우지는 않는다 — 우리가 심은 이름이 아니라 구글 직결 키의 제 이름이라, 걷으면 그 사람의 다른 일이 죽는다(「사외로 간 자리의
  #   사내 잔재」 칸의 「남의 값은 안 걷는다」와 같은 자). 화면에 찍어 두어, 회사 키로 안 서는 사람이 열어 볼 자리를 남긴다.
  if ($wantNeed['gemini'] -and [Environment]::GetEnvironmentVariable('GOOGLE_API_KEY', 'User')) {
    Write-Host '  ! GOOGLE_API_KEY 가 사용자 환경 변수에 있음 — 안티그래비티가 회사 키 대신 이 키를 사용합니다' -ForegroundColor Yellow
    Write-Host '     Google 에 직접 연결하는 키의 공식 이름이라 설치기가 지우지 않습니다. 회사 게이트웨이로 쓰려면 직접 지우세요 (시스템 환경 변수)'
  }
}

# ── 안 세우는 회사 키 이름 — **그 도구를 회사 키로 안 세우면 회사 키 사본을 걷는다** ────────────
# 위 칸은 필요한 이름에만 심어, 그 제품을 끄거나 회사 설정 틀(`#codex-config`)이 빠진 판에는 앞 판이 심은 사본이 그대로 남는다 —
#   남은 회사 키를 OpenAI · 구글이 정한 그 이름으로 그 회사에 바로 붙는 도구가 집는다. 우리 것인가는 값으로 가른다(`Test-CompanyKey`) —
#   사람이 그 이름에 둔 제 키는 두고 이름을 댄다. 사외 판은 아래 「사외로 간 자리의 사내 잔재」 칸이 든다(그 칸이 우리 주소와 짝인
#   키를 회사 키로 세운 뒤에 걷어야 한다). 그 도구 설정 파일의 회사 연결은 「사내 연결」의 「안 세우는 도구」 칸이 같은 문으로 걷는다.
if ($useGateway) {
  foreach ($k in $KeyAliases) {
    if ($wantNeed[$k.Need]) { continue }
    Remove-CompanyKeyCopy $k.Name "회사 키 사본 · 이번 설치는 $($k.Tool) 에 회사 키를 쓰지 않음"
  }
}

# ── 홈 `settings.json` 에 안 미는 이름 — **키는 환경변수에만 산다** (PAISetup #2) ────────────
# ⚠ **목록을 손으로 적지 않는다.** 키는 하나인데 이름이 셋이라(위 「회사 키의 다른 이름 둘」), 손으로 적으면 넷째 이름이 느는 날
#   이 목록만 안 늘어 그 하나가 조용히 파일로 샌다. 표에서 파생한다 — 비밀이라고 표가 말한 것(`Secret`)과 그 다른 이름들(`$KeyAliases`)이다.
$SettingsEnvSkip = @($Vars | Where-Object { $_.Secret } | ForEach-Object { $_.Name }) +
                   @($KeyAliases | ForEach-Object { $_.Name })

# ── 사외로 간 자리의 사내 잔재 — **심은 자리마다 걷는 자가 있다** ───────────────
# 위 칸들은 이번 판에 심을 목록에서만 게이트웨이 이름을 빼서, 이미 `HKCU\Environment` 에 박힌 값은 안 건드린다 — 사내에서 깐
#   PC 를 사외에서 다시 돌리면 검증은 그 이름들을 빼고(끝 검증의 `if ($useGateway)`) [O] 인데, CLI 는 남은 `ANTHROPIC_BASE_URL`
#   을 물고 닿지 않는 루프백으로 나간다. 심은 자리마다 걷는 자가 있어야 한다는 「값 파일 이름의 장부」 칸의 규율을 여기 마저 쓴다.
# ⚠ **남의 값은 안 걷는다 — 우리 것이라는 근거가 설 때만 걷는다.** 같은 이름을 제 뜻으로 쓰는 사람이 있고(제 로컬 프록시와 그 키를
#   두는 사람도), 별칭 둘은 구글 · 오픈AI 직결 키의 이름이기도 하다.
#     · 주소 — 우리 주소와 글자까지 같을 때만(`Test-OurGatewayUrl` · `$OurGatewayUrls`). 루프백이라는 것은 근거가 아니다.
#     · 키와 별칭 둘 — 주소와 떼어 값으로 가른다(`Test-CompanyKey`). 우리 주소와 짝으로 선 키는 회사 키로 세운다 — 그 짝은 이
#       설치기의 게이트웨이 갈래가 함께 심었다. 그래서 주소가 이미 없는 판(사람이 주소만 걷었거나 앞 판이 키 걷기만 졌다)도 덩이 ·
#       값 파일의 키와 같으면 걷힌다.
#   근거가 안 서면(우리 주소가 아닌 주소와 그 짝의 키 · 덩이가 없는 PC 의 홀로 남은 키) 안 걷고 그 이름을 댄다 — 끝 검증이 [X] 로
#   남겨 조용히 지나가지는 않는다.
if (-not $useGateway) {
  # 사외로 간 PC 의 사내 환경값(사내 전용 · 주소 · 키 · 별칭 · 프록시 값)을 걷는다
  # 남기는 이름 — 없음
  function Remove-OffsiteEnvResidue {
  Write-Host ''
  Write-Host '  사내 잔재' -ForegroundColor Cyan

  # 사내 전용 이름도 여기서 걷는다 — 「값 파일이 든 나머지 이름」 칸은 이번 판에 심을 목록에서만 빼서, 사내에서 한 번 깐 기계에
  #   박힌 값은 다시 깔아도 산다(「값 파일 이름의 장부」 칸이 든 그 병). 이 값들은 프로그램을 안 죽이고 화면만 좁혀 조용하다.
  foreach ($k in $InsideOnly) {
    if (-not (Test-OurInsideOnlyEntry $k $fromFile)) { continue }
    if (-not [Environment]::GetEnvironmentVariable($k, 'User')) { continue }
    Remove-UserVar $k
  }

  $oldUrl = [Environment]::GetEnvironmentVariable('ANTHROPIC_BASE_URL', 'User')
  $oldKey = [Environment]::GetEnvironmentVariable('ANTHROPIC_AUTH_TOKEN', 'User')
  $oursUrl = Test-OurGatewayUrl $oldUrl $OurGatewayUrls

  if (-not $oldUrl) {
    Write-Host '  ANTHROPIC_BASE_URL — 없음 (정리할 항목 없음)'
  } elseif (-not $oursUrl) {
    # 모르는 주소를 지우지 않되 말은 한다 — 이것이 살아 있으면 구독 로그인이 서 있어도 CLI 는 이쪽으로 나간다.
    Write-Host "  ! ANTHROPIC_BASE_URL 이 설치기가 넣은 값이 아님 — 지우지 않음 ($oldUrl)" -ForegroundColor Yellow
    Write-Host '     구독 계정으로 로그인하려면 이 변수를 직접 지우세요 (시스템 환경 변수)'
  } else {
    Remove-UserVar 'ANTHROPIC_BASE_URL'
  }

  if ($oursUrl) { Add-CompanyKey $oldKey }
  if ($oldKey -and (Test-CompanyKey $oldKey)) {
    # ⚠ **걷기 바로 앞에 덩이로 둔다** — 사용자 환경이 이 PC 에서 그 키를 든 마지막 자리라, 그냥 걷으면 사내로 돌아온 판이 다시 묻는다.
    $null = Save-CompanyKeyBlob $keyBlob $CompanyKeyBlob $oldKey '제거하기 전에 설치 폴더에 이 사용자만 열 수 있게 암호화해 보관함 · 사내로 돌아오면 다시 설정합니다'
    Remove-UserVar 'ANTHROPIC_AUTH_TOKEN'
  } elseif ($oldKey) {
    Write-Host '  ! ANTHROPIC_AUTH_TOKEN 이 설치기가 넣은 키인지 알 수 없음 — 지우지 않음' -ForegroundColor Yellow
    Write-Host '     구독 계정으로 로그인하려면 이 변수를 직접 지우세요 (시스템 환경 변수)'
  }
  foreach ($k in $KeyAliases) { Remove-CompanyKeyCopy $k.Name '사외에서는 사용 안 함 · 회사 키 사본' }

  # 표 밖의 프록시 주소도 여기서 걷는다 — 「값 파일이 든 나머지 이름」 칸이 이번 판에 안 심어도 사내에서 한 번 깐 기계에는 그 값이
  #   남는다. 걷어도 되나는 이름을 손으로 들지 않고 `Test-OurProxyEntry` 가 판다 — 두 물음(무엇을 · 누구 것인지)이 다 거기 있고,
  #   `settings.json` 칸도 같은 문을 부른다.
  foreach ($k in $fromFile.Keys) {
    if ($known -contains $k) { continue }        # 표 갈래는 바로 위에서 이미 들었다
    if (Test-OurProxyEntry $k ([Environment]::GetEnvironmentVariable($k, 'User')) $fromFile) { Remove-UserVar $k }
  }
  }
  . Remove-OffsiteEnvResidue
}

# ── 로컬 프록시 걷기 — 사외로 간 PC 와, 프록시를 지나는 제품(제품 표의 `Proxy` 칸)을 안 고른 사내 판 ────────────
# 사내 판은 짐이 프록시를 들 때만 걷는다 — 짐에 `#gateway-proxy` 가 없는 사내 판은 프록시를 모른다. 회사 키와 게이트웨이 주소는
#   위 칸들이 그대로 둔다 — 다음에 그 제품을 고르는 판이 키를 다시 묻지 않는다.
if (-not $useGateway -or ($proxyRel -and -not $wantProxy)) {
  if ($useGateway) {
    Write-Host ''
    Write-Host '  로컬 프록시' -ForegroundColor Cyan
    Write-Host '  세우지 않음 — 프록시를 거치는 도구를 고르지 않음'
  }

  # 로컬 프록시를 걷는다 — 받는 것 없음 · 내는 것 없음 · 못 걷은 것은 `$Fails` 에 더한다. 도는 프록시 프로세스는 안 끈다 — 감시
  #   작업과 자동시작이 없으면 다음 로그인부터 안 뜬다.
  # ⚠ **감시 작업과 기존 자동시작을 먼저 걷는다.** 작업 스케줄러의 감시 작업(`$ProxyTaskName`)을 먼저 멈추고 지워야, 프록시
  #   프로세스를 죽였을 때 감시자가 다시 되살리지 않는다.
  # 남기는 이름 — 없음
  function Remove-ProxyResidue {
  try {
    if (Test-ScheduledTaskExists $ProxyTaskName) {
      Stop-ScheduledTask -TaskName $ProxyTaskName -ErrorAction SilentlyContinue
      Unregister-ScheduledTask -TaskName $ProxyTaskName -Confirm:$false -ErrorAction Stop
      Write-Host "  감시 작업 — 제거함 (작업 스케줄러 · $ProxyTaskName)" -ForegroundColor Green
    }
  } catch {
    Write-Host "  ! 감시 작업 제거 실패 — $(Say-Why $_)" -ForegroundColor Red
    $Fails.Add('로컬 프록시 걷기 (감시 작업 제거)')
  }

  $runKeyPath = 'HKCU:\Software\Microsoft\Windows\CurrentVersion\Run'
  try {
    if (Get-ItemProperty -Path $runKeyPath -Name $ProxyRunName -ErrorAction SilentlyContinue) {
      Remove-ItemProperty -Path $runKeyPath -Name $ProxyRunName -ErrorAction Stop
      Write-Host "  기존 자동시작 — 제거함 (HKCU Run · $ProxyRunName)" -ForegroundColor Green
    }
  } catch {
    Write-Host "  ! 기존 자동시작 제거 실패 — $(Say-Why $_)" -ForegroundColor Red
    $Fails.Add('로컬 프록시 걷기 (자동 시작 제거)')
  }

  $oldProxyDir = Join-Path $env:LOCALAPPDATA $ProxyDirName
  if (Test-Path -LiteralPath $oldProxyDir) {
    Remove-Item -LiteralPath $oldProxyDir -Recurse -Force -ErrorAction SilentlyContinue
    if (Test-Path -LiteralPath $oldProxyDir) {
      # 못 지운 것을 지웠다고 안 한다 — 도는 프록시가 제 로그를 잡고 있으면 폴더가 남는다. 가리키는 주소와 자동시작은 걷혔으니
      #   다음 로그인부터는 안 뜬다.
      Write-Host "  ! 프록시 사본을 지우지 못함 (실행 중일 수 있음) — $oldProxyDir" -ForegroundColor Yellow
      Write-Host '     다음 로그인부터는 실행되지 않습니다 — 지금 끄려면 작업 관리자에서 pythonw 를 끝내세요'
    } else {
      Write-Host "  프록시 사본 — 제거함 ($oldProxyDir)" -ForegroundColor Green
    }
  }
  }
  . Remove-ProxyResidue
}

# ── 값 파일 이름의 장부 — 값 파일 · 표에서 빠진 이름은 장부로 걷는다 ─────────────────
# 심기는 더하기만 한다 — 진본이 이름 하나를 걷어도 한 번 깐 기계에는 그 값이 남아, 설치는 초록인데 어긋남은 그 사람 화면에서만 보인다.
#   그래서 이번 판에 심은 이름(`$Vars` · 값 파일의 이름 — 키와 그 별칭은 값으로 가르는 몫이라 장부 밖)을 장부에 적고, 장부에만 남은 이름을
#   걷는다 — 장부의 우리 값 그대로일 때만이고, 사람이 바꾼 값은 두고 이름을 댄다. 홈 settings.json 쪽은 「Claude 홈 설정」의 env 칸이 같은 자로 걷는다.
# 사외 판에서 오늘 짐의 값 파일이 들었는데 이 자리가 안 심는 이름(게이트웨이 · 프록시 · 사내 전용)은 위 「사외로 간 자리의 사내 잔재」 칸이
#   값으로 가른다 — 장부는 기록만 잇는다(`-Owned`). 짐의 값 파일이 없는 판은 걷지 않는다 — 그 판의 선언이 반쪽이다.
# ⚠ **우리 것은 짐의 값 파일이 든 값 그대로 심은 이름뿐이다** — 물음에 사람이 친 값(`Read-Host` · 창이 넘긴 주소)은 사람 값이라 장부에 안
#   적는다. 적으면 그 이름이 없는 값 파일로 도는 다음 판(`-Yes` · 자동 실행)이 그 값을 우리 것으로 걷는다. 그 이름은 「Claude 홈 설정」의
#   env 로도 안 민다(`$HumanValueNames`) — 밀면 우리가 적지 않은 사본이 그 파일에 남아 다음 판의 「홀로 있다」가 판마다 문다.
# 「Claude 홈 설정」도 이 값들(`$DistNames` · `$DistComplete` · `$HumanValueNames`)로 settings.json 의 env 를 가른다.
$DistComplete    = Test-Path -LiteralPath $DistEnvFile -PathType Leaf
$DistValues      = Read-EnvFile $DistEnvFile
$DistNames       = @($DistValues.Keys)
$valueNames      = @($Vars | ForEach-Object { $_.Name }) + @($fromFile.Keys)
$valuesWant      = [ordered]@{}
$HumanValueNames = @()
foreach ($k in @($Planted.Keys | Sort-Object)) {
  if ($valueNames -notcontains $k -or $SettingsEnvSkip -contains $k) { continue }
  if ($DistValues.ContainsKey($k) -and (Test-SameText $DistValues[$k] $Planted[$k])) { $valuesWant[$k] = $Planted[$k] } else { $HumanValueNames += $k }
}
# 걷어내기는 「값으로 가르는 손이 가른 이름」을 안 둔다(`-Owned` 거짓) — 그 손(「사내 잔재」)은 사내 전용 · 게이트웨이 · 프록시 이름만
#   걷어, 짐의 나머지 이름(모델 · 스위치)은 장부의 우리 값 그대로일 때 여기서 걷어야 남지 않는다.
$null = Sync-Planted -Ledger $Ledger -Place 'user-env' -At 'HKCU' -By 'values' -Want $valuesWant -Complete $DistComplete `
          -Get $UserEnvGet -Set $UserEnvSet -Remove $UserEnvRemove `
          -Owned { param($n, $c) (-not $Uninstalling) -and (-not $useGateway) -and ($DistNames -contains $n) -and -not $Planted.ContainsKey($n) }
$null = Save-PlantLedger $Ledger

# ── 워드의 PDF 변환 안내 — **워드가 깔린 PC 면 자리 · 고른 제품과 상관없이 끈다** ────────────────
# 왜 끄나 · 무엇이 바뀌나는 라이브러리의 「워드의 PDF 변환 안내」 칸이 든다. 판은 깔린 워드에서 읽고(`Get-WordVersions`), 끝 검증이
#   같은 판 목록(`$WordVersions`)으로 되읽는다 — 묻는 것은 한 번이다.
# 설치 창에 칸을 두지 않는다 — 고를 것을 늘리지 않고, 심었으면 기록 한 줄이 그 뜻(사람이 PDF 를 열 때도 안내가 안 뜬다)을 밝힌다.
# 남기는 이름 — `$WordVersions`
function Sync-WordPdfNotice {
$WordVersions = @(Get-WordVersions)
if ($Uninstalling) {
  # 걷지 않는다 — 설치가 그 값을 바꿨는지 사람이 정했는지 가를 기록이 없다. 되돌리는 법은 안내 글이 든다.
  Write-Host '  워드 PDF 변환 안내 — 걷어내기는 건드리지 않음 (설치가 바꿨다는 기록이 없음 · 되돌리는 법은 UNINSTALL.md)'
} elseif (-not $WordVersions.Count) {
  Write-Host '  워드 PDF 변환 안내 — 워드가 없어 건너뜀'
} else {
  $wordDid  = @(Set-WordPdfQuiet $WordVersions)
  $wordSet  = @($wordDid | Where-Object { $_.Did -eq 'set' }  | ForEach-Object { $_.Version })
  $wordKept = @($wordDid | Where-Object { $_.Did -eq 'kept' } | ForEach-Object { $_.Version })
  $wordSaid = @()
  if ($wordSet.Count)  { $wordSaid += "끔 ($($wordSet -join ' · '))" }
  if ($wordKept.Count) { $wordSaid += "이미 꺼져 있음 ($($wordKept -join ' · '))" }
  if ($wordSet.Count) {
    Write-Host ('  워드 PDF 변환 안내 — ' + ($wordSaid -join ' · ') +
                ' — DRM 스킬이 숨겨진 워드로 PDF 를 열 때 이 안내 창에서 멈추지 않게 합니다. 직접 PDF 를 워드로 열 때도 이 안내는 더 이상 나오지 않습니다') -ForegroundColor Green
  } elseif ($wordKept.Count) {
    Write-Host ('  워드 PDF 변환 안내 — ' + ($wordSaid -join ' · '))
  }
  foreach ($wordFail in @($wordDid | Where-Object { $_.Did -eq 'failed' })) {
    Write-Host "  ! 워드 PDF 변환 안내 끄기 실패 ($($wordFail.Version)) — $(Say-Why $wordFail.Err)" -ForegroundColor Yellow
    Add-RowFail $SideParts.WordPdf "워드 $($wordFail.Version) 에서 끄지 못함"
  }
}
}
. Sync-WordPdfNotice

# ── 사외 Claude 구독 로그인 — **저장소와 세션 훅에 매지 않는다** ────────────
# 로그인은 클론한 저장소의 일이 아니다 — 저장소 칸을 비운 사람도 사외에서는 Claude CLI 자체의 자격이 필요하다. 세션 훅은 로그인한
#   Claude 세션이 열려야 돌므로 거기 두면 순서가 뒤집힌다. 비영속 VDI 가 로그인마다 부르는 이 설치기가 든다.
# 기존 로그인을 먼저 재고, 비었을 때만 브라우저 OAuth 를 띄우고 설치를 잇는다 — 사람이 브라우저에서 로그인하는 동안 설치를 세우지
#   않는다(GitHub 로그인 창과 같은 결). 섰나는 「마무리」 끝(검증 바로 앞)의 「Claude 구독 로그인 결과」 칸이 한 번 잰다(`$script:ClaudeLogin`). 사람이
#   안 누르는 것도 선택이라 안 선 것을 설치 실패로 세지 않는다.
# 띄운 로그인(숨은 `cmd` 와 그 아래 CLI)은 거두지 않는다 — 설치가 끝난 뒤에 브라우저에서 마쳐도 그 CLI 가 자격을 적는다.

# 사외 Claude 구독 로그인을 잰 뒤 비었을 때만 띄운다
# 남기는 이름 — `$script:ClaudeLogin`
function Start-ClaudeSubscriptionLogin {
$script:ClaudeLogin = $null
if ($offsite -and -not $Uninstalling) {   # 걷어내기는 사외로 보고 돌 뿐 로그인을 세우지 않는다
  Write-Host ''
  Write-Host '  Claude 구독 로그인' -ForegroundColor Cyan
  $loginTimedBefore = $script:ProbeTimedOut.Count
  if (-not (Test-Runs 'claude' '--version')) {
    Write-Host '  ! claude CLI 를 찾을 수 없어 로그인을 시작할 수 없음 — 위 CLI 설치 결과를 확인하세요' -ForegroundColor Yellow
  } elseif (Test-ClaudeLoggedIn) {
    Write-Host '  이미 로그인됨 (loggedIn=true)'
  } elseif ($script:ProbeTimedOut.Count -gt $loginTimedBefore) {
    # ⚠ **못 쟀으면 로그인 창을 안 띄운다** — 로그인이 선 PC 에 브라우저를 띄우게 된다(아래 gh 칸과 같은 규율).
    Write-Host '  ! 로그인 상태를 확인하지 못함 — 확인 명령이 제한 시간 안에 끝나지 않음 · 브라우저를 열지 않음' -ForegroundColor Yellow
    Write-Host '     새 터미널에서 claude auth status 로 확인하고, 로그인되어 있지 않으면 claude auth login 을 실행하세요'
  } elseif ($NightRun) {
    Write-Host '  ! 야간 자동 실행이라 로그인 브라우저를 열지 않음 — 다음 로그온이나 설치 창에서 엽니다' -ForegroundColor Yellow
  } elseif (-not (Test-Reach 'claude.ai:443')) {
    # 닿는지 먼저 잰다 — 로그인은 브라우저 콜백으로 끝나, 그 페이지에 못 닿으면 연 브라우저와 CLI 가 끝나지 않은 채 남는다. 닿는다고
    #   열린다는 보장은 없지만 못 닿으면 확실히 못 연다. 막혔다고 실패로 안 센다 — 로그인은 사람이 안 눌러도 되는 자리다.
    Write-Host '  ! claude.ai 에 연결할 수 없음 — 브라우저를 열지 않고 넘어감 (네트워크에서 차단됨)' -ForegroundColor Yellow
    Write-Host '     연결되는 네트워크에서 새 터미널에 claude auth login 을 실행하세요'
  } else {
    try {
      # PowerShell 에서 `claude`는 npm 이 만든 `claude.ps1`이 먼저 잡히지만, cmd 는
      # 그 파일을 실행할 수 없다. 같은 자리의 cmd shim 을 정확히 고른다.
      $cc = Get-Command claude.cmd -ErrorAction Stop
      # 설치 프로세스는 콘솔이 없고 stdin 도 NUL 이다. 로그인은 stdin 이 아니라
      # 브라우저 콜백으로 끝나므로 숨은 cmd 자식으로 띄워도 선다.
      $cmdArgs = '/d /s /c ""' + $cc.Source + '" auth login"'
      $script:ClaudeLogin = Start-Process -FilePath (Join-Path $env:SystemRoot 'System32\cmd.exe') `
                              -ArgumentList $cmdArgs -WindowStyle Hidden -PassThru
      Write-Host '  로그인 창을 열었습니다 — 브라우저에서 내 Claude 계정으로 로그인하세요 · 설치는 계속 진행됩니다 (결과는 검증 앞에서 확인)' -ForegroundColor Yellow
    } catch {
      Write-Host "  ! 로그인을 시작하지 못함 — $(Say-Why $_)" -ForegroundColor Yellow
      Write-Host '     새 터미널에서 실행하세요: claude auth login'
    }
  }
}
}
. Start-ClaudeSubscriptionLogin
