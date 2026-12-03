# 걸음 「CLI」의 몸 — 설치기(`install.ps1`)가 이 걸음의 문 · 경계 안에서 점으로 싣는다. 층 · 하는 일 · 앞에서 받는 것 ·
#   안 하는 것은 설치기의 걸음 머리가 든다. 설치기와 한 범위에서 돌아 설치기의 값 · 손을 그대로 쓰고, 지은 값을 뒤 걸음에 남긴다.

if (-not $CliPicks) { Write-Host '  선택한 제품이 없어 CLI 를 설치하지 않음' }
$wingetCliPicks = @($CliPicks | Where-Object { $_.Via -eq 'winget' })
# 뒤로 보낼 행은 이 걸음 맨 앞에서 띄운다 — 아래 npm · 다른 winget CLI 와도 겹친다(winget 부름끼리는 winget 빗장이 차례를 세운다).
#   이 흐름을 다른 스크립트가 떼어 돌리면 자식이 그 스크립트를 띄우므로 다 이 창에서 깐다(「데스크탑 앱」 걸음의 같은 가름).
$cliBack = @(if ([IO.Path]::GetFileName("$InstallerPath") -ieq 'install.ps1') { $wingetCliPicks | Where-Object { $_.Back } })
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

# 사외는 여기서 로그인 길을 댄다 — 프로그램은 섰고 자격만 사람 몫이라는 것을 한 줄로 둔다. 사내에서 심은 회사 연결이 남아 있으면 그
#   로그인이 안 서는데, 그 연결은 「사내 연결」 걸음의 「안 세우는 도구」 칸이 걷고 못 걷으면 그 칸이 제 줄을 세운다.
if (-not $inside) {
  Write-Host '  사외 — Codex 는 `codex login`(ChatGPT), 안티그래비티는 `agy` 첫 실행 때 Google 로그인으로 사용합니다 · 사내에서 설정한 회사 연결은 「사내 연결」 단계에서 정리합니다'
}
# Copilot CLI 는 따로 로그인하지 않고 gh 로그인을 쓴다 — 그 로그인이 서 있나는 끝 검증의 gh 로그인
#   줄이 잰다(`Get-GhKeyringLines`).
