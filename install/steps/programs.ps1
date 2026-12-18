# 걸음 「프로그램」의 몸 — 설치기(`install.ps1`)가 이 걸음의 문 · 경계 안에서 점으로 싣는다. 층 · 하는 일 · 앞에서 받는 것 ·
#   안 하는 것은 설치기의 걸음 머리가 든다. 설치기와 한 범위에서 돌아 설치기의 값 · 손을 그대로 쓰고, 지은 값을 뒤 걸음에 남긴다.

foreach ($app in $Apps) {
  $appSkip = Get-AppSkip $app
  if ($appSkip) {
    Write-Host "  $($app.Name) — 건너뜀 ($appSkip)"
    continue
  }
  if ($NoDevTools -and $app.Need -eq 'dev') {
    Write-Host "  $($app.Name) — 개발 도구를 제외했지만 필요해서 설치 ($($needPythonWhy -join ' · '))"
  }
  # 할 일은 한 자리(`Get-InstallAction`)가 가른다. 올리는 길은 `Get-UpgradeRoute` 가 가른다 — 벤더 판을 읽은 줄은 그 판이 최신 판이고,
  #   못 읽은 줄은 맨 앞에서 한 번에 받은 「올릴 것」 목록이(못 받았으면 앱마다 묻는다) 가른다. winget 목록은 남이 옮겨 적는 사본이라 새
  #   판에 늦고, 판 번호와 설치본이 어긋난 채 머물면 같은 판을 회차마다 다시 깐다.
  # ⚠ **못 쟀으면 깔지도 올리지도 않는다** — 넘김이나 선 이름의 실패를 「없다」로 읽으면 깔린 것 위에 `winget install` 을 돌린다(
  #   0145 · 0151).
  $appRuns = Measure-Runs $app.Cmd $app.Arg
  $before  = if ($appRuns -eq 'yes') { Get-Ver $app.Cmd $app.Arg $app.VerArgs } else { '' }
  $route   = Get-UpgradeRoute $app $appRuns
  $appAct  = Get-InstallAction $appRuns $before $route.Found.Ver $route.Listed $true $route.Off
  if ($appAct -eq 'hold') {
    Add-UnmeasuredStep $app.Name "$($app.Cmd) $($app.Arg)" '설치도 업데이트도 하지 않음' '' "winget install --id $($app.Id) --force"
    continue
  }
  if ($appAct -eq 'present') { Write-Host "  $($app.Name) — 설치되어 있음 $(Format-VerPart $before)"; continue }
  if ($appAct -eq 'latest')  { Write-Host "  $($app.Name) — 최신 버전 $(Format-VerPart $before)"; Write-WingetAhead $app.Name $route; continue }
  # 기계 범위 행 — 승격이 이 판에 안 서면 걸지 않는다(사람을 기다리며 서지 않게 · 회차마다 지지 않게 과 같은 문). 사용자 범위 벤더 길
  #   (zip · 실행 파일)로 가는 판은 승격이 안 들어 여기서 문을 안 지나고, 그 길이 져 winget 으로 물러설 때 지난다(아래 깔기 칸).
  $vw = if ($appAct -eq 'install') { Get-VendorWay $app $appRuns } else { $null }
  #   올리기는 벤더 길이 실제로 도는 `upgrade` 만이다 — 판을 모르는 `upcheck` 는 곧장 winget 으로 가서 문을 지나야 한다.
  $userWay = [bool](($vw -and ($vw.Unzip -or $vw.Exe)) -or ($appAct -eq 'upgrade' -and $route.Via -eq 'vendor' -and ($route.Way.Unzip -or $route.Way.Exe)))
  #   winget 이 없는 PC 도 기계 범위 벤더 길(MSI)로 갈 판이면 문을 지난다 — 둘 다 없으면 아래 「winget 없음」 줄이 든다.
  $machineVia = [bool]((-not $noWinget) -or $vw -or ($appAct -eq 'upgrade' -and $route.Via -eq 'vendor'))
  if ($app.Scope -eq 'machine' -and $machineVia -and -not $userWay -and -not (Test-ElevationDoor $app.Name $appAct (Test-Attended) ($appAct -eq 'install'))) { continue }
  if ($appAct -eq 'upgrade' -or $appAct -eq 'upcheck') {
    # VS Code 설치본은 VS Code 가 떠 있으면 조용한 설치에서 스스로 취소한다 — 걸어도 판이 그대로라 건너뛴다. 경보로 올리지 않는다 —
    #   VS Code 는 제 손으로 올라가 사람이 할 일이 없다. 닫지도 않는다 — 이 설치기를 VS Code 의 터미널에서 돌리는 자리가 있다.
    if ($app.Need -eq 'vscode' -and (Test-AppUp (Find-VSCode))) {
      Write-Host "  $($app.Name) — 실행 중이라 업데이트 건너뜀 $(Format-VerPart $before) · VS Code 가 스스로 업데이트합니다"
      continue
    }
    [void](Invoke-RowUpgrade $app.Name $app $route $appAct 'winget' @("지금 $before"))
    Update-RuntimePath
    Write-UpgradeResult $app.Name $before (Get-Ver $app.Cmd $app.Arg $app.VerArgs) $appAct
    continue
  }
  if ($appAct -ne 'install') { continue }

  # 벤더 길이 있으면 거기서 먼저 깐다 — 늘 최신이다. 판을 못 읽었거나 받기 · 울타리 · 설치본이 지면 winget 으로 간다.
  $rc = $null
  $via = 'winget'
  $log = $null
  if ($vw) {
    $found = Get-VendorLatest $vw
    if (-not $found.Url) { Write-Host '      · 공식 버전을 확인하지 못함 — winget 으로 설치' -ForegroundColor Yellow }
    else {
      $vr = Invoke-VendorWay $app.Name $app $vw $found 'install'
      if ($vr.Rc -eq 0) { $rc = 0; $via = '공식 설치 파일' }
      elseif ($vr.Stop) {
        # 사람이 승인 창에서 물렸다 — winget 으로 가면 같은 창이 한 번 더 뜬다
        Write-Host "  ! $($app.Name) — 관리자 승인을 받지 못해 설치하지 않음 · 승인할 수 있을 때 설치를 다시 실행하세요" -ForegroundColor Red
        $Fails.Add("$($app.Name) (관리자 승인 없음)")
        continue
      }
    }
  }
  if ($null -eq $rc) {
    if ($noWinget) {
      Write-Host "  ! $($app.Name) — 설치되어 있지 않은데 winget 이 없어 설치할 수 없음" -ForegroundColor Red
      $Fails.Add("$($app.Name) (winget 없음)")
      continue
    }
    if ($userWay -and $app.Scope -eq 'machine' -and -not (Test-ElevationDoor $app.Name $appAct (Test-Attended) $true)) { continue }

    # 받는 몇 분 동안은 화면이 조용하다 — winget 의 줄은 경보 말고는 화면에 안 올린다(`Show-ChildLine`). 그 침묵이 멎은 것과
    #   구분이 안 돼, 조용할 수 있다고 미리 말한다.
    Say-Busy $app.Name 'install' @('winget', '몇 분간 출력이 없을 수 있음')
    $log = [System.IO.Path]::GetTempFileName()
    # ⚠ **종료코드를 안 버린다.** 판정은 프로브가 들지만(winget 은 「올릴 것 없음」에도 0 이 아닌 값을 낸다), 프로브가 끝내 못 잡았을
    #   때 「깔렸는데 이 창이 못 잡는다」와 「진짜 못 깔았다」를 가르는 자가 이것뿐이다.
    $rc = Invoke-Logged 'winget' (@('install','--id',$app.Id) + $WG) $log
  }
  Update-RuntimePath
  # 한 번 재고 포기하지 않는다 — winget 이 일을 떼어 놓고 먼저 돌아오는 자리가 있어, 곧바로 물으면 아직 안 선 것을 「실패」로
  #   찍는다. 이미 선 기계는 첫 물음에 서므로 느려지지 않는다. 기다리는 동안 배선을 다시 태운다 — 그 폴더는 설치가 끝나면서 생긴다.
  # ⚠ **끝 시각으로 센다 — 묻는 횟수로 세지 않는다.** 한 번 묻는 데 울타리(`$ProbeCap`)까지 걸릴 수 있어, 횟수로 세면
  #   기다림이 그 곱으로 는다. 끝 시각을 넘긴 뒤에는 더 묻지 않으므로 넘는 몫은 한 번의 물음뿐이다.
  #   10초는 즉답하는 물음을 0.75초 틈으로 여남은 번 되풀이할 길이다 — 먼저 돌아온 설치가 서기를 기다리는 「몇 초」다.
  $ok = $false
  $waitEnd = (Get-Date).AddSeconds(10)
  while ($true) {
    if (Test-Runs $app.Cmd $app.Arg) { $ok = $true; break }
    if ((Get-Date) -ge $waitEnd) { break }
    Start-Sleep -Milliseconds 750
    Update-RuntimePath
  }
  if ($ok) {
    Write-Host "  $($app.Name) — 설치 완료" -ForegroundColor Green
  } elseif ($rc -eq 0) {
    # 거짓 빨강을 덜되 초록으로 넘기지는 않는다 — winget 이 성공이라 했는데 이 창이 못 잡는 것은 흔히 PATH 가 새 프로세스부터
    #   서기 때문이다. 못 잡은 것은 남기고 사유만 바꾼다 — 「설치 실패」로 적으면 멀쩡히 깔린 것을 찾아 헤맨다.
    Write-Host "  ! $($app.Name) — 설치는 끝났지만 ($via) 이 창에서는 찾을 수 없음 (새 창에서는 찾을 수 있음)" -ForegroundColor Yellow
    $Fails.Add("$($app.Name) (설치됐지만 이 창에서 찾을 수 없음 — 새 창에서 확인)")
  } else {
    Write-Host "  ! $($app.Name) 설치 실패 (winget 종료 코드 $rc) — 마지막 출력:" -ForegroundColor Red
    Show-Log $log 5
    $Fails.Add("$($app.Name) 설치")
  }
  if ($log) { Remove-Item $log -ErrorAction SilentlyContinue }
}

# ── GitHub 로그인 창을 앞당겨 띄운다 — gh 가 선 바로 뒤, 숨은 자식에 ─────────────────────
# 코드 창은 사람을 기다리는 동안 제 프로세스를 세운다(`ShowDialog()`). 「설정 저장소」 걸음에서 이 프로세스로 열면 그 사이 설치가 멎으므로,
#   이 몸통을 `-GhLoginOnly` 로 다시 띄워 그 안에서 열고 설치는 잇는다. 답은 「설정 저장소」 걸음의 로그인 칸이 받는다.
# gh 는 위 `$Apps` 의 마지막 줄이라 이보다 앞은 없고, 뒤로 남은 걸음(VC++ · 확장 · 데스크탑 앱 · CLI …)이 창의 한도를 덮는다.
# 띄우는 조건은 그 칸과 같다 — `#config-repo` 에 GitHub 주소가 있고(`$configRepoOnGitHub`) · git 이 닿고 · 개발 도구를 켰고 · 창을
#   띄울 판(`Get-GhLoginGo`)일 때. 안 띄운 판은 그 칸이 제 자리에서 다시 잰다.
$script:GhLoginChild = $null
$ghEarlyGo = if ($configRepoOnGitHub -and -not $NoDevTools -and (Test-Runs 'git' '--version')) { Get-GhLoginGo } else { '' }
if ($GhLoginOpens -contains $ghEarlyGo) {
  $script:GhLoginChild = Start-GhLoginChild $InstallerPath
  if ($script:GhLoginChild.Proc) {
    if ($ghEarlyGo -eq 'rescope') { Write-Host "  $GhRescopeWhy" -ForegroundColor Yellow }
    Write-Host "  GitHub 로그인 — 창을 열었습니다 · 코드는 팝업에 표시 (최대 ${GhLoginWait}초) · 설치는 계속 진행됩니다" -ForegroundColor Yellow
  }
}

# ── VC++ 런타임 — 파이썬이 서는 판이면 그 C++ 확장이 싣는 런타임을 `$VcRuntimeMin` 이상으로 세운다 ──
# 파이썬 칸과 같은 문이다 — 개발도구를 끄고 파이썬이 필요한 까닭도 없는 판에는 이 런타임을 실을 것이 없고, 기계 범위 설치라 관리자
#   승격이 드는 걸음을 괜히 걸지 않는다. 끝 검증의 그 줄도 이 값을 읽는다.
# 승인 창을 눌러 줄 사람이 있나는 기계 범위 행들과 같은 자(`Test-Attended`)가 가른다.
$wantVcRuntime = [bool](-not $NoDevTools -or $needPython)
if ($wantVcRuntime) {
  Install-VcRuntime (Test-Attended)
}

# ── Node 신뢰 배선 — **「VS Code 확장」 걸음보다 앞이다** ─────────────────────────────────
# 뒤의 두 걸음(「VS Code 확장」 · 「CLI」)이 둘 다 Node 로 내려받는다 — 뒤에 두면 이미 진 뒤에 신뢰를 잇는다.
# ⚠ **`-NoUpgrade` 로 안 건너뛴다.** 이것은 올리는 일이 아니라 서게 하는 일이고, 비영속 VDI 는 로그인마다 사용자 환경변수가 새로
#   나서 매번 다시 심어야 한다.
Write-Host ''
Write-Host '  Node 신뢰 배선' -ForegroundColor Cyan
Wire-NodeTrust

# ── 씨앗이 드는 파이썬 패키지를 백그라운드로 띄운다 — **파이썬이 선 바로 뒤다** ──────────────────────
# 거두기는 「공용 자산」 걸음이 한다 — 그 사이 「VS Code 확장」 ~ 「Claude 홈 설정」 걸음이 겹쳐 돌고, 그 걸음들이 부르는 파이썬(로컬 프록시 ·
#   Codex 설정 병합 · 샌드박스 키 재기)은 표준 라이브러리만 읽어 까는 중인 패키지를 안 건드린다. 이 걸음이 여기 오기 전에 멎었으면 그 걸음이 제 자리에서
#   띄우고 거둔다.
if ($pipPkgs) {
  Write-Host ''
  Start-PipPackages $pipPkgs
  $pipAsked = $true
}
