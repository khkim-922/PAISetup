# 걸음 「CLI」의 몸 — 설치기(`install.ps1`)가 이 걸음의 문 · 경계 안에서 점으로 싣는다. 층 · 하는 일 · 앞에서 받는 것 ·
#   안 하는 것은 설치기의 걸음 머리가 든다. 설치기와 한 범위에서 돌아 설치기의 값 · 손을 그대로 쓰고, 지은 값을 뒤 걸음에 남긴다.

if (-not $CliPicks) { Write-Host '  선택한 제품이 없어 CLI 를 설치하지 않음' }
$wingetCliPicks = @($CliPicks | Where-Object { $_.Via -eq 'winget' })
# 뒤로 보낼 행은 이 걸음 맨 앞에서 띄운다 — 아래 npm · 다른 winget CLI 와도 겹친다(winget 부름끼리는 winget 빗장이 차례를 세운다).
$cliBack = @($wingetCliPicks | Where-Object { $_.Back })
$cliBackPath = @($cliBack | Where-Object { $_.PathDir })
$cliBackLate = @($cliBack | Where-Object { -not $_.PathDir })
if ($cliBack.Count) {
  foreach ($c in $cliBack) { Start-RowChild 'cli' $c $InstallerPath }
  # 기계 범위 행이 뒤로 갔고, 이 PC 가 승격을 묻지 않고 올리지 못하는데(무인으로 넘기면 `go` 가 아니다) 누를 사람이 있는 판이면 승인
  #   창이 다른 걸음 사이에 뜬다 — 그 창이 무엇인지 여기서 미리 말한다. 묻지 않고 오르는 PC 와 사람이 없는 판(자식이 노란 줄로 미룬다)은
  #   안 말한다.
  $uacAsk = (Test-Attended) -and (Get-ElevationGo (Read-ElevationState) $false) -ne 'go'
  foreach ($grp in @(@{ Rows = $cliBackPath; Where = '「Claude 플러그인」 단계 끝' }, @{ Rows = $cliBackLate; Where = '검증 앞' })) {
    if (-not $grp.Rows.Count) { continue }
    $uacNote = if ($uacAsk -and @($grp.Rows | Where-Object { $_.Scope -eq 'machine' }).Count) { '관리자 승인 창이 뜨면 승인' } else { '' }
    Say-Busy (@($grp.Rows | ForEach-Object { $_.Label }) -join ' · ') 'background' @($uacNote, "결과는 $($grp.Where)에 표시")
  }
}
# npm CLI 는 함께 넘긴다 — 할 일이 같은 것끼리 npm 한 번에 깐다(`Install-NpmCli`). winget CLI 는 하나씩이다.
$npmCliPicks = @($CliPicks | Where-Object { $_.Via -ne 'winget' })
if ($npmCliPicks.Count) { Install-NpmCli $npmCliPicks }
# 저장소 밖의 스크립트가 `require` 로 부르는 꾸러미(`Link`)는 Node 가 보는 홈 자리에 잇는다 — npm 전역 자리는 Node 의 이름 찾기에 안 든다
$npmLinkPicks = @($npmCliPicks | Where-Object { $_.Link })
if ($npmLinkPicks.Count) { Install-NodeHomeLink $npmLinkPicks }
foreach ($c in @($wingetCliPicks | Where-Object { $cliBack -notcontains $_ })) { Install-WingetCli $c }

# 사내 Copilot 은 개인 gh 키링보다 앞서 쓸 전용 OAuth 자격을 여기서 저장한다. 버튼을 누를 사람이 없는 자동 실행
#   (`-Yes -NoLaunch`)과 밤 회차는 브라우저를 열지 않고 지나가며, attended 판에서만 계정을 고르게 한다.
$script:CopilotLogin = $null
$script:CopilotTokenOverrides = @(Get-CopilotTokenOverrides)
$script:CopilotTokenOverrideNames = @($script:CopilotTokenOverrides | ForEach-Object { $_.Name } | Sort-Object -Unique)
$script:CopilotLoginRecordPath = Join-Path $RecordRoot 'copilot-login.ok'
function Start-CopilotCompanyLogin {
if ($inside -and ($PickKeys -contains 'copilot') -and (Test-Attended) -and -not $NightRun) {
  Write-Host ''
  Write-Host '  Copilot 회사 계정 로그인' -ForegroundColor Cyan
  $go = Get-CopilotLoginGo $script:CopilotLoginRecordPath $script:CopilotTokenOverrides
  if ($go.State -ne 'open') {
    $lines = Get-CopilotLoginLines $go $script:CopilotTokenOverrides
    foreach ($line in $lines.Lines) {
      Write-Host $line -ForegroundColor $(if ($lines.Ok) { 'Green' } else { 'Yellow' })
    }
  } elseif (-not (Test-CopilotLoginSupported)) {
    Write-Host '  ! 이 Copilot CLI 에서 copilot login 을 확인하지 못함 — 판을 올린 뒤 새 터미널에서 copilot login --web-flow --host https://github.com 을 실행하세요' -ForegroundColor Yellow
    Write-Host '     회사 계정: EP아이디_PFM'
  } elseif (-not (Test-Reach 'github.com:443')) {
    Write-Host '  ! github.com 에 연결할 수 없어 Copilot 로그인 브라우저를 열지 않음' -ForegroundColor Yellow
    Write-Host '     연결되는 네트워크에서 새 터미널에 copilot login --web-flow --host https://github.com 을 실행하세요'
    Write-Host '     회사 계정: EP아이디_PFM'
  } else {
    try {
      $script:CopilotLogin = Start-CopilotLoginProcess 'copilot' $script:CopilotLoginRecordPath
      Write-Host '  로그인 창을 열었습니다 — 브라우저에서 회사 계정(EP아이디_PFM)으로 Copilot 을 승인하세요 · 설치는 계속 진행됩니다' -ForegroundColor Yellow
      Write-Host '     설정 저장소용 개인 gh 로그인은 그대로 유지되고 Copilot 자격과 섞이지 않습니다'
      if ($script:CopilotTokenOverrideNames.Count) {
        Write-Host "  ! 환경변수 토큰($($script:CopilotTokenOverrideNames -join ' · '))이 저장 자격보다 먼저 쓰입니다 — 로그인 프로세스에서만 뺐고 원래 값은 지우지 않습니다" -ForegroundColor Yellow
      }
    } catch {
      Write-Host "  ! Copilot OAuth 로그인을 시작하지 못함 — $(Say-Why $_)" -ForegroundColor Yellow
      Write-Host '     새 터미널에서 실행: copilot login --web-flow --host https://github.com'
      Write-Host '     회사 계정: EP아이디_PFM'
    }
  }
}
}
. Start-CopilotCompanyLogin

# 사외는 여기서 로그인 길을 댄다 — 프로그램은 섰고 자격만 사람 몫이라는 것을 한 줄로 둔다. 사내에서 심은 회사 연결이 남아 있으면 그
#   로그인이 안 서는데, 그 연결은 「사내 연결」 걸음의 「안 세우는 도구」 칸이 걷고 못 걷으면 그 칸이 제 줄을 세운다.
if (-not $inside) {
  $offsiteCopilot = if ($PickKeys -contains 'copilot') { 'Copilot 은 `copilot login` 또는 대화형 `/login`으로 본인 계정에 로그인하고, ' } else { '' }
  Write-Host "  사외 — ${offsiteCopilot}Codex 는 ``codex login``(ChatGPT), 안티그래비티는 ``agy`` 첫 실행 때 Google 로그인으로 사용합니다 · 사내에서 설정한 회사 연결은 「사내 연결」 단계에서 정리합니다"
}
