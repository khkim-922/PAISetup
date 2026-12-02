#region 심기 · 제공기능 — 홈 씨앗 몸통의 `--plant` 를 부르고, 처음 까는 PC 에서 설치 끝에 「제공기능」을 한 번 연다

# 작업 폴더를 짓는다 — 작업 루트(`$Root`) 아래 `$WorkDirName` 하나. 있으면 그대로 쓰고 안의 것은 읽지도 바꾸지도 않는다(git 저장소여도
#   같다). 심기보다 앞에 선다 — 몸통은 그때 있는 폴더에만 신뢰를 건다.
#   · 받을 저장소 가운데 이름이 같은 것이 있으면 안 짓는다 — 그 자리는 clone 몫이다(`Get-ConfigRepoDir` 가 같은 이름을 쓴다)
#   · 같은 이름의 파일이 서 있으면 안 짓고 알린다
#   · 비영속 VDI(`Test-FreshProfile`)에서 새로 지었으면, 로그오프하면 안의 파일이 사라진다고 한 줄 붙인다 — 「정해진 폴더에
#     두었으니 남는다」고 믿기 쉬운 자리다
# 받는 것 — 작업 루트 · 받을 저장소 주소들. 내는 것 — 쓸 수 있는 작업 폴더의 전체 경로 · 못 세웠으면 빈 글. 실패로 안 센다 — 덤이다.
function New-WorkDir([string]$Root, [string[]]$RepoUrls) {
  $dir = Join-Path $Root $WorkDirName
  if (@($RepoUrls | Where-Object { [IO.Path]::GetFileNameWithoutExtension($_) -ieq $WorkDirName }).Count) { return '' }
  if (Test-Path -LiteralPath $dir -PathType Leaf) {
    Write-Host "  ! 작업 폴더 — 같은 이름의 파일이 있어 만들지 않음 ($dir)" -ForegroundColor Yellow
    return ''
  }
  try {
    $made = -not (Test-Path -LiteralPath $dir -PathType Container)
    [void][IO.Directory]::CreateDirectory($dir)
    if ($made) {
      Write-Host "  작업 폴더를 만듦 — $dir" -ForegroundColor Green
      if ((Test-FreshProfile) -eq $true) {
        Write-Host '     이 PC 는 로그오프하면 홈 폴더가 새로 서는 VDI 라, 이 폴더에 둔 파일도 함께 사라집니다 — 남길 것은 다른 곳에 옮기세요' -ForegroundColor Yellow
      }
    }
    return $dir
  } catch {
    Write-Host "  ! 작업 폴더를 만들지 못함 — $(Say-Why $_)" -ForegroundColor Yellow
    return ''
  }
}

# 작업 폴더의 자리를 사용자 환경값(`$WorkDirVar`)으로 남긴다 — 이 값의 원본은 설치기다. 읽는 쪽(보고 창의 여는 손 · 맡긴 일을 띄우는 손)은 경로를
#   제 안에 안 든다. 받는 것 — 이번에 세운 작업 폴더(`New-WorkDir` 의 답 — 못 세웠으면 빈 글). 내는 것 없음.
#   · 세웠으면 그 경로를 심는다 — 다른 값이 있으면 덮는다(다른 `PAISETUP_*` 값과 같다). 홈 폴더가 바뀌어 자리가 옮겨 간 판도 새 자리로 덮고,
#     옛 폴더는 안 건드린다
#   · 못 세웠으면 이 설치가 세우는 자리(`$configRepoRoot` 아래 `$WorkDirName`)를 든 값만 걷는다 — 그 자리에 받은 저장소나 같은 이름의 파일이
#     섰으면 그 값은 작업 폴더가 아닌 것을 가리킨다. 다른 값은 사람이 둔 것이라 두고 알린다
# 진 것은 `Plant-Var` · `Remove-UserVar` 가 빨간 줄과 `$Fails` 로 낸다.
function Set-WorkDirVar([string]$Dir) {
  $cur = [Environment]::GetEnvironmentVariable($WorkDirVar, 'User')
  if ($Dir) {
    if ($cur -eq $Dir) {
      Set-Item -Path "Env:$WorkDirVar" -Value $Dir
      Write-Host "  $WorkDirVar — 이미 설정됨 ($Dir)"
    } else { Plant-Var $WorkDirVar $Dir }
    return
  }
  if (-not $cur) { return }
  if ($cur -eq (Join-Path $configRepoRoot $WorkDirName)) { Remove-UserVar $WorkDirVar '작업 폴더를 만들지 않은 설치' }
  else { Write-Host "  $WorkDirVar — 설치기가 넣은 값이 아니라 유지 ($cur)" }
}

# 심기만 — 홈 씨앗의 세션 훅을 `--plant <작업 루트>` 로 부른다(claude-config 결정 0134 · 부르는 자리와 차례는 결정 0135). 저장소를
#   받았든 안 받았든 같은 홈 씨앗을 부른다 — 홈 씨앗은 늘 서 있고, 몸통은 거기서 홈 훅 · 고른 도구의 폴더 신뢰 · 데스크탑 상태를 심는다.
# 작업 루트는 저장소를 받는 자리(`$configRepoRoot` — `Get-ConfigRepoDir` 가 받는 자리를 짓는 그 값)를 그대로 받는다. 몸통은 받은 글자를
#   `pwd` 로만 굳혀(대소문자 · 짧은 이름은 그대로) 홈 훅 명령에 박으므로, 받은 저장소의 `--install` 이 제 자리에서 잡는 루트와 글자가
#   다르면 두 부름이 설치마다 그 명령을 번갈아 갈아 심는다(결정 0032). 없으면 부르는 동안만 짓는다 — 몸통은 없는 루트에 아무것도 안
#   심는다(2로 끝난다). 이 부름이 지은 루트가 끝에 비어 있으면 걷는다 — 칸이 빈 PC 에 빈 `~/repos` 를 남기지 않는다(claude-config 결정
#   0138). 심은 홈 훅은 그 자리가 없어도 0 으로 끝나고, 사람이 그 자리에 저장소를 두면 그때부터 훑는다. 작업 폴더(`New-WorkDir`)가
#   앞서 섰으면 루트가 이미 있어 이 짓기 · 걷기는 안 걸린다 — 작업 폴더를 못 세운 판의 몫으로 남는다.
# ⚠ **루트는 `/` 꼴로 끝의 구분자 없이 넘긴다** — 5.1 은 빈칸이 든 인자를 따옴표로 싸는데 끝의 `\` 가 닫는 따옴표를 글자로 만들어
#   bash 에 `…\"` 가 간다(그러면 몸통이 그 자리로 못 들어가 2로 끝난다). 훅 자리도 `--install` 처럼 `/` 꼴로 넘긴다.
# 내는 것 — @{ Ran = 불렀나; Ok = 0 으로 끝났나; Why = 안 불렀거나 0 이 아닌 까닭 }. 실패로 셀지는 부르는 쪽이 든다.
function Invoke-Plant([string]$Bash, [string]$Root) {
  $hook = Join-Path $ConfigSeedHooks 'session-start.sh'
  if (-not $Bash) { return @{ Ran = $false; Ok = $false; Why = 'Git Bash 없음' } }
  if (-not (Test-Path -LiteralPath $hook -PathType Leaf)) { return @{ Ran = $false; Ok = $false; Why = "홈 씨앗에 훅이 없음 ($hook)" } }
  $rootArg = ($Root -replace '\\', '/').TrimEnd('/')
  $t = Get-Took
  $made = -not (Test-Path -LiteralPath $Root)
  try {
    New-Item -ItemType Directory -Path $Root -Force | Out-Null
    Write-Host "  설정 적용 — $hook --plant $rootArg" -ForegroundColor Green
    Write-Host ''
    # 몸통의 줄은 러너로 받아 자식 줄의 문(`Show-ChildLine`)을 지나게 한다 — 함수 안에서 그냥 부르면 bash 의 stdout 이 이 함수가 내는
    #   값에 섞인다. 화면에는 경보 줄(진 까닭)만 서고 원문은 세부 기록이 든다. 러너는 종료값을 돌려준다.
    $plantLog = [IO.Path]::GetTempFileName()
    try { $rc = Invoke-Logged $Bash @(($hook -replace '\\', '/'), '--plant', $rootArg) $plantLog }
    finally { Remove-Item -LiteralPath $plantLog -ErrorAction SilentlyContinue }
  } catch {
    return @{ Ran = $true; Ok = $false; Why = (Say-Why $_) }
  } finally {
    # 지은 루트를 비었을 때만 걷는다 — 폴더 하나만 지우는 `Directory.Delete` 는 무엇이 들었으면 던지고 아무것도 안 지운다
    if ($made) { try { [IO.Directory]::Delete($Root) } catch { } }
  }
  Write-Took '설정 적용 (--plant)' $t
  @{ Ran = $true; Ok = ($rc -eq 0); Why = "exit $rc" }
}

# 「제공기능」(곁의 `features.html`)을 그 PC 에서 한 번만 연다 — 설치 창 · 콘솔 · 로그온 자동 실행 어느 판이든 설치 끝에서다(claude-config
#   결정 0147 덧붙임). 판이 올라도 다시 안 연다 — 다시 볼 길은 설치 창의 「제공기능」 링크다. 다만 페이지를 통째로 새로 지은 판
#   (`$FeaturesRenewed`) 앞의 판만 본 PC 는 한 번 더 연다 — 다시 통째로 지으면 그 값을 올린다. 옛 제작자 칸 알림 창을 띄운 판
#   (`$NoticeShown`)은 그 창이 닫힐 때 연다(결정 0099) — 두 번 안 연다.
# 기록은 설치본 자리(`%LOCALAPPDATA%\Claude Code Setup`)의 한 줄 — 본 판(`큰.작은`)이다. 읽히는 기록의 판이 `$FeaturesRenewed` 와 같거나
#   크면 본 것이다(옛 기록 — 큰 판의 수 하나 · 0135 — 는 그 큰 판의 .0 으로 읽는다). 알림 창을 띄운 판도 적는다. 열지 못했으면 안 적는다 — 다음 설치가 다시 연다. 못 읽는 기록은 없는 것으로
#   본다. 파일 이름(`features.major`)은 옛 기록을 이어 읽으려고 그대로 둔다.
# 내는 것 — 한 낱말: opened · notice · seen · nopage · failed · nover. 화면 줄은 부르는 쪽이 든다.
$FeaturesRenewed = [version]'2.4'   # 제공기능 페이지를 통째로 새로 지은 판 — 이 앞 판만 본 PC 는 한 번 더 연다
function Open-FeaturesOnce([string]$Version, [bool]$NoticeShown, [string]$Record, [string]$Page) {
  if ($Version -notmatch '^(\d+)\.(\d+)') { return 'nover' }
  $now = [version]"$($Matches[1]).$($Matches[2])"
  $seen = $null
  try {
    if (Test-Path -LiteralPath $Record -PathType Leaf) {
      $txt = ([IO.File]::ReadAllText($Record) -replace "^$([char]0xFEFF)", '').Trim()
      if ($txt -match '^\d+\.\d+$') { $seen = [version]$txt }
      elseif ($txt -match '^\d+$')  { $seen = [version]"$txt.0" }
    }
  } catch { $seen = $null }
  if ($seen -and $seen -ge $FeaturesRenewed) { return 'seen' }
  $how = 'notice'
  if (-not $NoticeShown) {
    if (-not (Test-Path -LiteralPath $Page -PathType Leaf)) { return 'nopage' }
    try { Open-InBrowser $Page; $how = 'opened' } catch { return 'failed' }
  }
  try {
    New-Item -ItemType Directory -Path (Split-Path -Parent $Record) -Force | Out-Null
    $mark = if ($now -ge $FeaturesRenewed) { $now } else { $FeaturesRenewed }   # 2.4 앞 판이 적은 기록을 다음 판마다 「안 봤다」로 읽지 않게
    [IO.File]::WriteAllText($Record, "$($mark.Major).$($mark.Minor)", (New-Object Text.UTF8Encoding($false)))
  } catch { }
  $how
}

#endregion 심기 · 제공기능
