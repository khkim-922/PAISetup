#region 메일 비서 작업 다시 겨누기 — 걸린 일일 보고 시계 · 켜 둔 Teams 에이전트 · 아뜰리에 읽는 손이 업데이트 뒤에도 지금 판 스킬로 돌게 한다

# 메일 비서가 거는 작업은 일일 보고 시계 하나다. 그 시계(`\mail-secretary\daily-brief`)는
#   걸 때 한 홈의 입구와 회사 메일 손의 절대 경로를 명령줄에 굳혀, 그 홈이 이번 판을 못 받았거나 걷혔으면 기존 코드를 부르거나 아무것도 못 부른
#   채 조용히 돈다 — 그래서 설치가 다시 겨눈다. 이번 판이 깐 홈 하나를 골라 그 홈에서만 daily-brief 의 `unattended/clock.py adopt` 를 부른다.
#   무엇을 다시 걸지는 `adopt` 가 혼자 정한다 — 이 설치기는 부르고 끝 줄을 옮길 뿐이다. `adopt` 는 여러 번 불러도 같고 건너뛴 갈래는 0 이다.
#   계약(인자 · 끝 줄 · 종료 값)은 daily-brief 의 `references/DESIGN.md` 「사람 없는 실행의 문」이 든다.
# ⚠ **한 홈에서만 부른다** — 홈마다 부르면 홈끼리 서로 제 쪽으로 시계를 다시 겨눈다.
# ⚠ **홈에 깔린 사본을 부른다 — 짐의 사본이 아니다.** `adopt` 는 제 곁의 입구 · 손을 「이 홈」으로 본다 — 짐의 사본을 부르면 작업을 짐
#   자리로 겨눈다. 부르는 자리는 「설정 저장소」 걸음 끝이다 — 개인 층이 홈에 마지막으로 놓은 뒤라야 이번 판의 사본이다.
# 나의 Teams 에이전트(company-teams-agent)도 같은 까닭으로 같은 문을 부른다 — 켜 둔 에이전트는 뜬 때의 코드로 계속 돌고, 로그인할 때 다시 띄우는 작업도 한
#   홈의 경로를 굳혀 든다. `teams_ai.py adopt` 가 켜 둔 에이전트만 하던 일을 마치는 대로 새 판으로 바꿔 띄우고 작업을 이 홈으로 건다. 켠 적이 없으면 끝 줄이 없다.
#   도는 에이전트는 명령줄이 아니라 자료 폴더의 잠금으로 찾으므로, 옛 자리(`company-teams\scripts`)에서 뜬 것도 새 자리의 `adopt` 가 넘겨받는다.
# 아뜰리에 읽는 손(atelier-report — 화면에 붙인 잠긴 문서를 이 PC 의 오피스로 읽는다)도 같은 문이다. 사람이 켜는 것이 아니라 스킬이 깔린 PC 면
#   선다 — `pc_reader.py adopt` 가 작업을 걸고 바로 띄운다. 작업 스케줄러에서 꺼 둔 것은 그쪽이 안 건드린다.

# 시계 · 스캔의 입구 — 스킬 자리 아래 상대 경로. 데이터 자리 옮기기(`data-root.ps1`)도 이 입구로 시계를 다시 걸고 비서 자리를 읽어 본다.
$ClockEntry = 'daily-brief\unattended\clock.py'
$ScanEntry  = 'mailbox-scan\scripts\scan.py'
$BotEntry   = 'company-teams-agent\scripts\teams_ai.py'
$ReaderEntry = 'atelier-report\scripts\pc_reader.py'

# 부를 홈 하나 — 홈 표(`$FreeSkillHomes`)의 차례에서 이번 판이 건드린(`Hold` 아님) 홈 가운데 그 입구(스킬 자리 아래 상대 경로 · 없으면
#   시계 입구)가 깔린 첫째. 내는 것은 `Skills`(그 홈의 스킬 자리) · `Who`(그 자리를 쓰는 홈들의 화면 이름) — 깔린 데가 없으면 $null.
function Get-SecretaryHome([string]$Entry = $ClockEntry) {
  $entry = $Entry
  $pick  = $null
  foreach ($t in $FreeSkillHomes.Keys) {
    $h = $FreeSkillHomes[$t]
    if ($h.Hold -or -not $h.Place) { continue }
    $skills = $h.Place.Skills
    if (-not $pick) {
      if (-not (Test-Path -LiteralPath (Join-Path $skills $entry) -PathType Leaf)) { continue }
      $pick = @{ Skills = $skills; Who = @() }
    }
    if ($skills -eq $pick.Skills) { $pick.Who += $h.Label }
  }
  return $pick
}

# 문 하나(`<입구> adopt`)를 부르고 끝 줄을 설치 줄로 옮긴다 — 끝 줄의 머리 `[<머리> — …]` 는 줄의 이름(`$Name`)이 대신 든다. 0 아닌 종료
#   값(작업 스케줄러가 거절했다 · 이 홈의 회사 메일 손이 없다 · 사용자 폴더를 못 정했다)은 빨간 줄 · 마지막 출력 · `$Fails` 다. 입구가 그
#   홈에 없으면 안 부르고, 끝 줄이 없으면(할 일이 없었다) 줄도 안 낸다.
function Invoke-SecretaryDoor([string]$Name, [string]$Entry, [string]$Head, [string]$Who, [string]$Failed) {
  if (-not (Test-Path -LiteralPath $Entry -PathType Leaf)) { return }
  $log = [IO.Path]::GetTempFileName()
  try {
    $rc = Invoke-Logged 'python' @('-X', 'utf8', '-I', $Entry, 'adopt') $log
    if ($rc -ne 0) {
      Write-Host "  ! $Name ($Who) — $Failed (종료 코드 $rc). 마지막 출력:" -ForegroundColor Red
      Show-Log $log
      $Fails.Add("$Name $Who ($Failed)")
      return
    }
    $last = @(Get-Content -LiteralPath $log -Encoding UTF8 -ErrorAction SilentlyContinue | ForEach-Object { "$_".Trim() } | Where-Object { $_ }) |
            Select-Object -Last 1
    if (-not $last) { return }
    $line = if ("$last" -match ('^\[' + [regex]::Escape($Head) + ' — (.+)\]$')) { $Matches[1] } else { "$last" }
    Write-Host "  $Name ($Who) — $line"
  }
  finally { Remove-Item -LiteralPath $log -ErrorAction SilentlyContinue }
}

# 고른 홈에서 시계 · 봇 · 읽는 손의 문을 부른다. 깔린 것이 하나도 없으면 아무것도 안 한다(python 도 안 잰다). python 을 못 쟀으면 부르지도
#   건너뛰지도 않고 「안 한 걸음」으로 남긴다.
# 짝 — 설정 저장소의 스킬 daily-brief `unattended/clock.py` · company-teams-agent `scripts/teams_ai.py` · atelier-report `scripts/pc_reader.py` 의 `adopt`.
function Invoke-SecretaryAdopt {
  $home_ = Get-SecretaryHome
  $bot   = Get-SecretaryHome $BotEntry
  $reader = Get-SecretaryHome $ReaderEntry
  # 어느 홈에도 안 남았으면(사외로 바꾼 판이 스킬을 걷었다) 작업도 걷는다 — 두면 없는 파일을 몇 분마다 부른다
  $readerStays = @($FreeSkillHomes.Values | Where-Object { $_.Place -and (Test-Path -LiteralPath (Join-Path $_.Place.Skills $ReaderEntry) -PathType Leaf) }).Count
  if (-not $readerStays -and (Get-ScheduledTask -TaskPath '\' -TaskName $ReaderTaskLeaf -ErrorAction SilentlyContinue)) {
    foreach ($item in @($UninstallAlways | Where-Object { @($_.Tasks | ForEach-Object { $_.Name }) -contains $ReaderTaskLeaf })) { Invoke-UninstallAsk $item }
  }
  if (-not $home_ -and -not $bot -and -not $reader) { return }
  $py = Measure-Runs 'python' '--version'
  if ($py -eq 'unmeasured') {
    Add-UnmeasuredStep '메일 비서 작업' 'python --version' '걸린 일일 보고 시계 · 켜 둔 Teams 에이전트 · 아뜰리에 읽는 손을 이번 판으로 바꾸지 않음'
    return
  }
  if ($py -ne 'yes') {
    Write-Host '  ! 메일 비서 작업 — python 이 실행되지 않아 시계 · Teams 에이전트 · 아뜰리에 읽는 손을 이번 판으로 바꾸지 못함' -ForegroundColor Red
    $Fails.Add('메일 비서 작업 (python 없음)')
    return
  }
  if ($home_) { Invoke-SecretaryDoor '일일 보고 시계' (Join-Path $home_.Skills $ClockEntry) '시계' ($home_.Who -join ' · ') '이번 판 스킬로 다시 겨누지 못함' }
  if ($bot) { Invoke-SecretaryDoor '나의 Teams 에이전트' (Join-Path $bot.Skills $BotEntry) 'Teams 에이전트' ($bot.Who -join ' · ') '이번 판으로 다시 켜지 못함' }
  if ($reader) { Invoke-SecretaryDoor '아뜰리에 읽는 손' (Join-Path $reader.Skills $ReaderEntry) '읽는 손' ($reader.Who -join ' · ') '로그인하면 뜨는 작업을 걸지 못함' }
}

# 에이전트가 스킬 company-teams 안에 있던 판에서 올라온 PC 만의 걸음 — 옛 자리에서 도는 에이전트는 스킬을 놓는 순간 제 글과 도구를 잃어, 「설정 저장소」 걸음 끝까지
#   두면 그 몇 분 동안 부른 말에 답하지 못한다. 그래서 스킬을 놓자마자 문을 한 번 먼저 부른다. 옛 자리에서 도는 것이 없으면 아무것도 안 한다.
#   로그인하면 뜨는 작업도 이 문이 새 자리로 건다. 4.3.1 이하로 깐 PC 가 남는 동안 든다.
function Invoke-MovedBotAdopt {
  try { $old = @(Get-CimInstance Win32_Process -Filter "Name='pythonw.exe' or Name='python.exe'" -OperationTimeoutSec 10 -ErrorAction Stop | Where-Object { [string]$_.CommandLine -match $BotOldProcLike }) }
  catch { return }     # 못 읽었으면 「설정 저장소」 걸음 끝의 문이 한다
  $bot = if ($old.Count) { Get-SecretaryHome $BotEntry } else { $null }
  if ($bot) { Invoke-SecretaryDoor '나의 Teams 에이전트' (Join-Path $bot.Skills $BotEntry) 'Teams 에이전트' ($bot.Who -join ' · ') '이번 판으로 다시 켜지 못함' }
}

#endregion 메일 비서 작업 다시 겨누기
