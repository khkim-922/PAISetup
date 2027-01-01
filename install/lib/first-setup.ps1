#region 처음 셋팅 권하기 — 사내에서 처음 설치를 마친 분께 일일 보고와 나의 Teams 에이전트를 켜시겠느냐고 한 번 권한다

# 켜는 일은 스킬 company-work 의 `first-day.md` 차례대로 AI 와의 대화가 한다. 여기는 권할 PC 인가만 가른다 — 묻지 않고 켜지 않는다.
#   권하는 곳은 설치 창의 끝난 화면(아래 줄을 보고 [처음 셋팅 시작]을 세운다)과 콘솔의 이 줄 하나다.
# 권할 PC 는 넷이 다 맞아야 한다:
#   · 사내에서 한 처음 설치다 — 고른 것의 기록이 하나도 없던 사내 회차만 깔기 전에 `$FirstSetupRecord` 를 남긴다. 덜 끝난 판도 권하되(창이 안
#     된 부분과 묶어 여쭌다) 기록을 남겨 다시 돌린 판이 잇고, 다 끝난 판이 한 번 물으면 답이 무엇이든 지운다
#   · 지금도 사내다(`$inside` — 이번에 잰 자리)
#   · 사람이 보고 있다 — 자동 실행은 `-NoLaunch` 로 돈다
#   · 두 기능을 하나도 안 쓰신다 — `first_day.py --json` 의 `fresh`. 못 물었으면 권하지 않는다

$FirstSetupEntry = 'company-work\scripts\first_day.py'
$FirstSetupCap   = 60     # 상태를 묻는 울타리(초) — 형제 명령 넷을 차례로 묻는다
# ⚠ 줄의 머리(「처음 셋팅 — 」)를 설치 창의 `Step-Line` 이 읽는다
$FirstSetupSay   = '  처음 셋팅 — 일일 보고와 나의 Teams 에이전트를 아직 안 켰습니다. AI 대화에서 「처음 셋팅하자」라고 적으시면 한 번에 켭니다'

# 두 기능을 하나도 안 쓰시고 마다하신 적도 없나. 스킬이 안 깔렸거나 못 물었으면 거짓이다.
function Test-FirstSetupFresh {
  $at = Get-SecretaryHome $FirstSetupEntry
  if (-not $at) { return $false }
  $log = [IO.Path]::GetTempFileName()
  try {
    $rc = Invoke-LoggedCapped 'python' @('-X', 'utf8', '-I', (Join-Path $at.Skills $FirstSetupEntry), '--json') $log $FirstSetupCap -Quiet
    if ($rc -ne 0) { return $false }
    $last = @(Get-Content -LiteralPath $log -Encoding UTF8 | Where-Object { $_.Trim() }) | Select-Object -Last 1
    return (($last | ConvertFrom-Json).fresh -eq $true)
  }
  finally { Remove-Item -LiteralPath $log, "$log.err" -ErrorAction SilentlyContinue }
}

# 권할 PC 면 줄 하나를 낸다. 다 끝난 판이 물었으면 기록을 지운다. 내는 것 없음.
function Show-FirstSetup {
  if (-not $inside -or $Only -or $NoLaunch -or -not (Test-Path -LiteralPath $FirstSetupRecord)) { return }
  try { if (Test-FirstSetupFresh) { Write-Host $FirstSetupSay -ForegroundColor Cyan } }
  finally { if (-not (Test-HalfDone)) { Remove-Item -LiteralPath $FirstSetupRecord -Force -ErrorAction SilentlyContinue } }
}

#endregion 처음 셋팅 권하기
