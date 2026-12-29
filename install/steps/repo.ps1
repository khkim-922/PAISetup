# 걸음 「설정 저장소」의 몸 — 설치기(`install.ps1`)가 이 걸음의 문 · 경계 안에서 점으로 싣는다. 층 · 하는 일 · 앞에서 받는 것 ·
#   안 하는 것은 설치기의 걸음 머리가 든다. 설치기와 한 범위에서 돌아 설치기의 값 · 손을 그대로 쓰고, 지은 값을 뒤 걸음에 남긴다.

# 기존 설치본 훅을 든 받은 저장소 — 아래 넘길 자리를 고르는 줄이 채우고, 끝의 요약이 그 가운데 세션마다 도는 것을 알린다. 받은 저장소(`$got`)는
#   걸음 끝의 작업 루트 훑기가 건너뛸 목록이라 칸이 비어도 서 있어야 한다.
$oldHooks = @(); $got = @()
# 받은 저장소의 훅으로 넘기나 — 넘길 자리를 고르는 줄 끝에서 선다. 부름은 칸 밖에 선다.
$handOff = $false
# 훅은 bash 몸통이라 Git Bash 로 부른다. 칸이 비어도 찾는다 — 걸음 끝의 `--plant` 가 쓴다.
$bash = Find-GitBash
# 주소(`$repoUrl` · `$configRepoUrls`)와 자리(`Get-ConfigRepoDir`)는 「설정 저장소의 주소와 자리」 칸에서 한 벌로 섰다.
if (-not $repoUrl) {
  Write-Host '  건너뜀 — install.env 에 #config-repo 가 없음'
} elseif (-not (Test-Runs 'git' '--version')) {
  Write-Host '  ! git 을 찾을 수 없어 다운로드할 수 없음' -ForegroundColor Red
  $Fails.Add('개인 값 저장소 (git 을 찾을 수 없음)')
} else {
  # ⚠ **받는 자리를 값 파일로 고르게 하지 않는다** — 넘겨받는 쪽은 형제 저장소를 제 선언의 `ROOT`(`$HOME/repos`)로 찾고 값
  #   파일을 안 보므로, 여기만 딴 데로 받으면 저쪽이 `~/repos` 에서 찾다 죽는다. 자리를 옮기는 법은 「홈 아래 우리가 쓰는 자리」
  #   칸이 든다.
  New-Item -ItemType Directory -Path $configRepoRoot -Force | Out-Null

  # ── GitHub CLI 로그인 — **받기 직전, 개인 계정이 서야 하는 자리** ─────────────
  # 로그인의 답은 개인 값을 받기 바로 앞에서 받는다 — 이 칸이 개인 계정이 있어야 서는 칸이라서다. 창은 「프로그램」 걸음이 gh 가
  #   선 바로 뒤 숨은 자식에 앞당겨 띄우고(`Start-GhLoginChild`) 이 칸은 그 답을 받는다 — 이 프로세스에서 창을
  #   열면 사람을 기다리는 동안 회사 환경(확장 · CLI · 키 · 프록시 · 회사 설정)까지 멎는다. 앞서 안 띄운 판(조건이 그때 안 섰다)과
  #   자식이 창을 못 세운 판만 이 자리에서 띄운다. 창의 한도는 `$GhLoginWait` 하나다.
  # 저장소를 넣은 사람만 묻는다 — gh 는 바로 아래 비공개 저장소 받기와 그 뒤 세션 훅이 쓰고, 저장소를 안 넣은 사람에게 띄우면
  #   GitHub 가입부터 하라는 말이 된다. 그 조건은 이 칸이 `#config-repo` 가 있을 때만 돌아 이미 섰고, 아래 조건은 개발 도구를 끈
  #   사람(gh 가 안 깔린다)과 주소가 다 GitHub 밖인 사람(이 PC 의 bare 폴더 — `$configRepoOnGitHub`)을 든다.
  # 토큰을 전제하지 않는다 — 모두의 길은 브라우저에 넣는 일회용 코드 하나이고, 개인 토큰을 이미 든 사람은 「이미 서 있다」로
  #   지나간다. 코드는 팝업이 든다 — 설치 창 기록에만 찍으면 스크롤에 묻힌다. 창 하나가 코드 · 남은 시간 · 브라우저 열기 · 복사를
  #   들고, 로그인이 서면 스스로 닫힌다.
  # 서면 git 자격도 같이 맡긴다(`gh auth setup-git`) — 그래야 아래 clone 이 자격 창을 또 안 띄운다.
  # 안 누른 것은 실패가 아니다 — 시간이 다 가거나 [건너뛰기]면 「비었다」로 두고 간다. 아래 clone 이 제 자격 창을 띄우므로 길은
  #   안 막힌다(「사외 Claude 구독 로그인」 칸과 같은 규율).

  # GitHub 로그인의 답을 받는다 — 앞당긴 자식 · 이 자리 팝업
  # 남기는 이름 — `$script:GhLoginChild`
  function Receive-GhLogin {
  $ghLoggedIn = $false
  if (-not $configRepoOnGitHub) {
    Write-Host ''
    Write-Host '  GitHub CLI 로그인 — 건너뜀 · GitHub 주소가 아님' -ForegroundColor Cyan
  } elseif (-not $NoDevTools) {
    # 이 구간을 따로 잰다 — 이 자리에서 창을 띄운 판은 사람이 코드를 누를 때까지 멎어, 안 가르면 그 대기가 「저장소 걸음이
    #   느리다」로 읽힌다. 앞당겨 띄운 판은 남은 기다림만 든다.
    $tGh = Get-Took
    Write-Host ''
    Write-Host '  GitHub CLI 로그인' -ForegroundColor Cyan
    # 이 자리에서 창을 띄울 판을 잴까 — 앞서 띄운 창이 답을 냈으면(섰든 안 섰든) 다시 안 띄운다
    $ghHere = $true
    if ($script:GhLoginChild -and $script:GhLoginChild.Proc) {
      $ghAns = Wait-GhLoginChild $script:GhLoginChild
      $script:GhLoginChild = $null
      if (@('ok', 'no', 'late') -contains $ghAns.Said) {
        $ghHere = $false
        if ($ghAns.Said -eq 'late') {
          Write-Host "  ! 앞서 연 로그인 창이 제한 시간(${GhLoginWait}초 + ${GhLoginGrace}초) 안에 끝나지 않아 닫음" -ForegroundColor Yellow
        }
        $ghTimedBefore = $script:ProbeTimedOut.Count
        if (Test-GhLoggedIn) {
          $ghLoggedIn = $true
          if ($ghEarlyGo -eq 'rescope' -and $ghAns.Said -ne 'ok') { Write-Host "  $GhRescopeMissed" -ForegroundColor Yellow }
          else { Write-Host '  로그인 완료' -ForegroundColor Green }
          $null = Get-Quiet 'gh' @('auth','setup-git')
        } elseif ($script:ProbeTimedOut.Count -gt $ghTimedBefore) {
          Write-Host "  ! 로그인 상태를 확인하지 못함 — gh api user 가 ${GhStatusCap}초 안에 끝나지 않음" -ForegroundColor Yellow
        } else {
          Write-Host "  ! 로그인되지 않음 — 새 터미널에서 gh auth login -s $GhLoginScopes 을 실행하세요 (저장소 다운로드 때는 git 이 자체 로그인 창을 엽니다)" -ForegroundColor Yellow
        }
      } else {
        $why = if ($ghAns.Said -like 'err *') { $ghAns.Said.Substring(4) } elseif ($ghAns.Err) { $ghAns.Err } else { '응답 없이 끝남' }
        Write-Host "  ! 앞서 연 로그인 창에서 로그인되지 않음 — $why · 지금 다시 확인합니다" -ForegroundColor Yellow
      }
    } elseif ($script:GhLoginChild) {
      Write-Host "  ! 앞서 로그인 창을 열지 못함 — $($script:GhLoginChild.Why) · 지금 확인합니다" -ForegroundColor Yellow
      $script:GhLoginChild = $null
    }
    # 「프로그램」 걸음에서 잰 답을 다시 쓰지 않고 여기서 잰다 — 그 사이 「키와 값」 걸음이 이 프로세스의 환경변수(`$GhEnvTokens` 도
    #   값 파일에 들면 든다)를 심거나 걷어, 그때의 「이미 섰다」가 지금도 참인지 모른다.
    if ($ghHere) {
      switch (Get-GhLoginGo) {
        'nogh' {
          Write-Host '  ! gh 를 찾을 수 없어 로그인을 시작할 수 없음 — 위 프로그램 단계를 확인하세요' -ForegroundColor Yellow
        }
        'already' {
          $ghLoggedIn = $true
          Write-Host '  이미 로그인됨'
          $null = Get-Quiet 'gh' @('auth','setup-git')
        }
        'unmeasured' {
          # 아래 clone 은 제 자격 창을 띄운다
          Write-Host "  ! 로그인 상태를 확인하지 못함 — gh api user 가 ${GhStatusCap}초 안에 끝나지 않음 · 로그인 창을 열지 않음" -ForegroundColor Yellow
        }
        'night' {
          Write-Host '  ! 야간 자동 실행이라 로그인 창을 열지 않음 — 다음 로그온이나 설치 창에서 엽니다' -ForegroundColor Yellow
        }
        'noreach' {
          # 창을 아끼고 말만 한다 — 아래 clone 은 제 자격 창을 띄우므로 길이 막히지는 않는다(안 누른 것과 같은 규율)
          Write-Host '  ! github.com 에 연결할 수 없어 로그인 상태를 확인하지 못함 — 계정 문제가 아니라 네트워크 문제입니다' -ForegroundColor Yellow
        }
        default {
          # open · rescope 가 여기 온다
          $ghRescope = ($_ -eq 'rescope')
          if ($ghRescope) { Write-Host "  $GhRescopeWhy" -ForegroundColor Yellow }
          Write-Host "  로그인 창을 열었습니다 — 작은 창에 뜬 코드를 브라우저의 GitHub 에 넣으세요 (최대 ${GhLoginWait}초)" -ForegroundColor Yellow
          $gl = [IO.Path]::GetTempFileName()
          $login = $null
          try {
            $login = Start-GhLoginProcess $gl
            $ghLoggedIn = Show-GhLoginWindow $gl $login $GhLoginWait -Rescope:$ghRescope
            if ($ghLoggedIn) {
              Write-Host '  로그인 완료' -ForegroundColor Green
              $null = Get-Quiet 'gh' @('auth','setup-git')
            } elseif ($ghRescope) {
              # 기존 자격은 그대로 서 있어 아래 clone 이 그것을 쓴다
              Stop-GhLoginProcess $login
              $ghLoggedIn = $true
              Write-Host "  $GhRescopeMissed" -ForegroundColor Yellow
              $null = Get-Quiet 'gh' @('auth','setup-git')
            } else {
              Stop-GhLoginProcess $login
              Write-Host "  ! 로그인되지 않음 — 새 터미널에서 gh auth login -s $GhLoginScopes 을 실행하세요 (저장소 다운로드 때는 git 이 자체 로그인 창을 엽니다)" -ForegroundColor Yellow
            }
          } catch {
            Stop-GhLoginProcess $login
            Write-Host "  ! 로그인을 시작하지 못함 — $(Say-Why $_)" -ForegroundColor Yellow
          }
          Remove-Item $gl, "$gl.err" -ErrorAction SilentlyContinue
        }
      }
    }
    # 갈래(앞서 띄운 창의 답 · gh 없음 · 이미 섬 · 못 잼 · 망 못 닿음 · 이 자리의 팝업)가 다 지나는 자리라 여기 하나면 된다.
    Write-Took 'GitHub CLI 로그인' $tGh
  }
  }
  . Receive-GhLogin

  # 주소를 여럿 받는다(빈칸으로 가른다) — 받을 저장소 목록의 진본이 받는 사람 저장소에 없으면 여기 적을 수밖에 없다. 주소에는
  #   빈칸이 없어 가르는 자로 안전하다. 가르는 줄은 「설정 저장소의 주소와 자리」 칸(`$configRepoUrls`)에 있다.

  # 받기의 실패는 받기의 실패로 낸다 — 계정 · 인증 · 주소가 틀려 못 받은 것을 「훅이 없다」로 내면 사람은 받아진 적도 없는
  #   저장소를 뒤진다.
  # ⚠ git 의 말은 버리지도 합치지도 않고 파일에 잡아 질 때만 편다 — 합치면 `Stop` 이 던지고, 버리면 단서가 사라진다.
  # 하나가 져도 나머지를 계속 받는다 — 첫 실패로 멈추면 성한 저장소까지 못 받고 까닭도 하나만 본다.
  # 남기는 이름 — `$checks` · `$got`
  function Get-ConfigRepos {
  $got = @()
  foreach ($u in $configRepoUrls) {
    $dest = Get-ConfigRepoDir $u
    $log = [IO.Path]::GetTempFileName()
    # 저장소마다 가른다 — 받는 양이 저장소마다 크게 달라, 합만 보면 어느 것이 먹는지 안 보인다.
    $tRepo = Get-Took
    # 받아 둔 폴더가 다른 주소에서 온 것이면(끝 이름이 같은 다른 저장소 · 포크) 옆으로 옮겨 두고 칸의 주소에서 새로 받는다 — 그대로 당기면
    #   칸의 주소는 조용히 무시되고 기존 저장소가 그 자리에 남는다. 옮기기만 하고 지우지 않는다 — 그 폴더에는 사람의 작업이 있을 수 있다.
    #   origin 을 못 읽으면(origin 이 없다 · git 이 답을 못 낸다) 옮기지 않는다 — 다른 저장소인지 모른 채 사람의 폴더를 치우지 않는다.
    #   못 옮기면(쓰는 중인 파일) 그 저장소는 이번에 안 받고 빨갛게 말한다 — 기록은 새 주소라 다음 회차가 다시 옮긴다.
    if (Test-Path -LiteralPath (Join-Path $dest '.git')) {
      $origin = @(Get-Quiet 'git' @('-C', $dest, 'remote', 'get-url', 'origin'))
      if ($LASTEXITCODE -eq 0 -and $origin.Count -and "$($origin[0])".Trim() -and -not (Test-SameRepoUrl "$($origin[0])" $u)) {
        $aside = '{0}.before-{1}' -f $dest, (Get-Date -Format 'yyyyMMdd-HHmmss')
        try {
          Move-Item -LiteralPath $dest -Destination $aside -ErrorAction Stop
          Write-Host "  ↺ $(Split-Path $dest -Leaf) — 받아 둔 폴더가 다른 주소($("$($origin[0])".Trim() -replace $UrlCredential, '***@'))에서 온 것이라 옆으로 옮기고 새 주소에서 받음" -ForegroundColor Yellow
          Write-Host "      옮긴 자리: $aside (지우지 않음 — 필요 없으면 직접 지우세요)"
        } catch {
          Write-Host "  ! $(Split-Path $dest -Leaf) — 받아 둔 폴더가 다른 주소에서 온 것인데 옆으로 옮기지 못해 새 주소에서 받지 않음: $(Say-Why $_)" -ForegroundColor Red
          Write-Host "      그 폴더를 연 프로그램(VS Code · 터미널)을 닫고 다시 실행하세요 — $dest"
          $Fails.Add("개인 값 저장소 (주소가 바뀐 옛 폴더를 옮기지 못함: $dest)")
          Remove-Item $log -ErrorAction SilentlyContinue
          continue
        }
      }
    }
    if (Test-Path -LiteralPath (Join-Path $dest '.git')) {
      Say-Busy (Split-Path $dest -Leaf) 'upgrade' @('git pull', $dest)
      $rc = Invoke-Logged 'git' @('-C', $dest, 'pull', '--ff-only') $log
      # 진 당김을 막은 것이 다 DRM 이 감싼 사본이면 백업하고 되돌린 뒤 한 번 더 당긴다(`Clear-RepoDrmWrapped`). 망이 끊겨 진 판은 막는
      #   파일이 없다는 답(0 · 줄 없음)이 와 다시 안 당긴다.
      $drm = $null
      if ($rc -ne 0) {
        $drm = Clear-RepoDrmWrapped $dest $bash
        if ($drm.Code -eq 0 -and $drm.Lines.Count) {
          Write-Host '  ↺ DRM 으로 암호화된 파일이 업데이트를 막아, 암호화된 파일을 백업하고 커밋된 버전으로 되돌린 뒤 다시 업데이트합니다' -ForegroundColor Yellow
          $drm.Lines | ForEach-Object { Write-Host "      $_" }
          $rc = Invoke-Logged 'git' @('-C', $dest, 'pull', '--ff-only') $log
        }
      }
      # pull 이 져도 실패로 세지 않는다 — 저장소는 이미 있어 넘길 자리가 살아 있고, 망이 끊긴 VDI 에서 받아 둔 판으로라도 훅이
      #   도는 것이 낫다. 이 설치기보다 기존 설치기 세대면 아래 넘길 자리를 고르는 줄이 가른다(`Get-SessionHookGen`). 진 것은 줄로 말한다.
      # 사람의 손질(감싼 사본이 아닌 것)이 막았으면 끝 검증의 알림 칸(`[!]`)으로도 올린다 — 고칠 때까지 날마다 같은 자리에서 지는데,
      #   이 걸음의 노란 줄은 기록에 묻힌다. 빨강으로는 안 센다 — 그 손질을 커밋할지 버릴지는 사람이 정한다.
      $got += $dest
      if ($rc -ne 0) {
        Write-Host '  ! pull 실패 — 이미 받아 둔 버전으로 진행' -ForegroundColor Yellow
        Show-Log $log
        if ($drm -and $drm.Code -eq 1) {
          $drm.Lines | ForEach-Object { Write-Host "      $_" }
          Write-Host "    수정한 내용을 커밋하거나 되돌린 뒤 설치를 다시 실행하세요 — 확인: git -C `"$dest`" status" -ForegroundColor Yellow
          $checks += @{ Name = "$(Split-Path $dest -Leaf) 업데이트 — 커밋하지 않은 수정 사항 때문에 이전 버전에 머물러 있음 (git -C `"$dest`" status)"; Ok = $false; Advice = $true }
        } elseif ($drm -and $drm.Code -ne 0) {
          $why = if ($drm.Lines.Count) { $drm.Lines -join ' · ' } else { '홈 씨앗의 세션 훅 본체를 실행하지 못함' }
          Write-Host "    DRM 으로 암호화된 파일인지 확인하지 못함 — $why" -ForegroundColor Yellow
        }
      }
      Write-Took ((Split-Path $dest -Leaf) + ' 업데이트 (git pull)') $tRepo
    } else {
      Say-Busy (Split-Path $dest -Leaf) 'fetch' @('git clone', $dest)
      # 이 안내는 우리가 찍는다 — 자격 관리자의 「브라우저에서 마치라」는 줄은 영어로 흘러 지나가(아래 `Invoke-Logged`), 안 찍으면
      #   사람은 창이 왜 떴는지 모른 채 설치가 멈춘 줄 안다.
      Write-Host '    GitHub 로그인 창이 뜰 수 있습니다 — 브라우저에서 로그인을 완료해 주세요' -ForegroundColor Yellow
      $rc = Invoke-Logged 'git' @('clone', $u, $dest) $log
      # ⚠ 종료코드만 믿지 않는다 — 0 으로 끝났는데 `.git` 이 안 선 판을 여기서 거른다.
      if ($rc -eq 0 -and (Test-Path -LiteralPath (Join-Path $dest '.git'))) {
        $got += $dest
      } else {
        Write-Host "  ! 다운로드 실패 — 주소 · 계정 · 네트워크를 확인하세요  ($($u -replace $UrlCredential, '***@'))" -ForegroundColor Red
        Show-Log $log
        $Fails.Add("개인 값 저장소 (다운로드 실패: $($u -replace $UrlCredential, '***@'))")
      }
      # 받기는 자격 창이 뜰 수 있어 여기도 사람 대기가 섞인다 — 진 판도 찍는다(진 데 든 시간도 시간이다).
      Write-Took ((Split-Path $dest -Leaf) + ' 다운로드 (git clone)') $tRepo
    }
    Remove-Item $log -ErrorAction SilentlyContinue
  }
  }
  . Get-ConfigRepos

  # 넘길 자리는 순서가 아니라 훅으로 찾는다 — 받아 온 것 가운데 넘겨도 되는 훅을 든 첫 저장소다. 「첫째가 설정 저장소」 같은
  #   규칙은 사람이 순서를 기억해야 하고, 기억해야 하는 것은 그 순간에 안 걸린다.
  # 이 설치기보다 기존 설치기 세대의 우리 사본은 그대로는 넘길 자리가 아니다 — 넘기면 「도구별 홈」이 손으로 놓은 것을 제 사본으로
  #   덮는다. 그래서 넘기기 전에 셋을 한다:
  #   · 가른다 — 훅마다 우리 것인가 · 꼴 · 세대(`Get-SessionHookGen`)
  #   · 간다 — 형제 꼴의 기존 사본은 이 실행이 깐 홈 씨앗의 지금 판으로 간다(`Invoke-HookRefresh` → `Update-OurRepoFiles`). 그 사본은
  #     기존 설치 · 배포가 놓은 우리 파일이고, 저장소를 이 칸에 넣은 사람은 거기 우리 설정을 맡긴 것이다. 설정 저장소 꼴은 그 사람이
  #     씨앗을 떠 만든 저장소거나 claude-config 클론이라 안 간다
  #   · 본다 — 우리 훅이면 넘겼을 때 잡힐 설정 저장소가 지금 판인가(`Get-ConfigRootGen`)
  #   못 넘기는 것은 건너 그 뒤의 넘겨도 되는 훅으로 넘긴다.
  # ⚠ **한 실행에 훅 하나만 부르고 나머지는 이름으로 말한다** — 둘을 잇달아 부르면 뒤엣것이 앞엣것의 키 · 설정을 사람이 안 정한
  #   순서로 덮는다. 훅은 제 자리에서 전역 저장소를 찾아 형제까지 밀므로 하나만 불러도 나머지가 선다.
  $hookRel = '.claude\hooks\session-start.sh'
  $seedDir = $ConfigSeedHome
  $hookGen = @($got | ForEach-Object { Get-SessionHookGen $_ } | Where-Object { $_ })
  foreach ($g in @($hookGen | Where-Object { $_.Ours -and -not $_.Current -and $_.Shape -eq 'sibling' })) { Invoke-HookRefresh $g $seedDir }
  if ($bash) {
    foreach ($g in @($hookGen | Where-Object { $_.Ours -and $_.Current })) {
      $c = Get-ConfigRootGen $g.Repo $bash (Join-Path $seedDir '.githooks\claude-config-path.sh')
      if (-not $c.Current) { $g.Blocked = $c.Why; $g.Fix = $c.Fix }
    }
  }
  $bootRepos = @($hookGen | Where-Object { -not $_.Ours -or ($_.Current -and -not $_.Blocked) } | ForEach-Object { $_.Repo })
  $oldHooks = @($hookGen | Where-Object { $_.Ours -and (-not $_.Current -or $_.Blocked) })
  $dest = $bootRepos | Select-Object -First 1
  $boot = if ($dest) { Join-Path $dest $hookRel } else { $null }

  # 간 저장소마다 「갈았다」 줄 — 쓰다 져 기존 설치본으로 남은 것은 안 댄다(그것은 아래 「넘기지 않는다」 줄이 든다).
  foreach ($g in @($hookGen | Where-Object { $_.Refreshed.Count -and $_.Current })) { Write-RefreshLine $g }
  # 못 넘긴 것은 실패로 세지 않는다(`Write-HookNotice`) — 저장소와 까닭과 그 까닭에 맞는 고치는 길을 댄다.
  foreach ($o in $oldHooks) { Write-HookNotice $o '이 저장소의 훅은 실행하지 않음' }

  if (-not $got) {
    # 실패는 위에서 까닭과 함께 이미 셌다 — 또 세면 한 사고가 둘로 보고된다. 사슬이 끊긴 것만 말한다(안 말하면 훅이 돈 줄 안다).
    Write-Host '  넘겨줄 저장소가 없어 훅을 실행하지 않음'
  } elseif (-not $boot) {
    # 실패가 아니다(칸 머리의 「없으면」) — 훅을 기대한 사람이 속지 않게 안 돈 것을 이름으로 말한다.
    Write-Host "  다운로드함 — $($got.Count)개" -ForegroundColor Green
    $got | ForEach-Object { Write-Host "     $_" }
    if ($oldHooks) { Write-Host '    실행할 수 있는 훅이 든 저장소가 없어 훅을 실행하지 않았습니다 — 이유는 위 「이 저장소의 훅은 실행하지 않음」 줄에 있습니다.' }
    else           { Write-Host "    어느 저장소에도 $hookRel 가 없어 훅을 실행하지 않았습니다." }
    Write-Host "    자동화까지 쓰려면 $ConfigSeedHome 를 복사해 그 이름으로 두세요."
  } elseif (-not $bash) {
    Write-Host '  ! Git Bash 를 찾지 못함' -ForegroundColor Red
    $Fails.Add('개인 값 저장소 (Git Bash 없음)')
  } else {
    if ($got.Count -gt 1) {
      Write-Host "  다운로드함 — $($got.Count)개" -ForegroundColor Green
      $got | ForEach-Object { Write-Host "     $_" }
    }
    if ($bootRepos.Count -gt 1) {
      Write-Host "  ! 실행할 수 있는 훅이 든 저장소가 $($bootRepos.Count)개 — 첫 번째만 실행합니다" -ForegroundColor Yellow
      $bootRepos | Select-Object -Skip 1 | ForEach-Object { Write-Host "     실행하지 않은 저장소: $_" }
    }
    $handOff = $true
  }
}
# Codex 데스크탑은 여기서 닫지 않는다 — 이번 실행이 띄운 창에서 사람이 로그인하는 중일 수 있고, 마치기 전에 닫으면 그 로그인이 날아가
#   다시 띄운 창이 또 묻는다. 그 앱이 떠 있으면 아래 두 부름(넘긴 훅의 `--install` · 홈 씨앗의 `--plant`)은 그 상태 파일
#   (`~/.codex/.codex-global-state.json` — 작업 루트 저장소 0126 · 새 대화 기본 권한 0127)을 미루고, 「연다」 칸이 로그인이 선 것을 본
#   뒤에만 닫고 심고 다시 띄운다.
if ($handOff) {
  Write-Host "  저장소 훅 실행 — $boot --install" -ForegroundColor Green
  Write-Host ''
  # `--install` 은 리모트 Setup script 가 부르는 것과 같은 갈래다 — 지문을 안 보고 깐다. 맨바닥 VDI 의 첫 판(형제 저장소 clone)은
  #   세션 훅의 시간 한도가 아니라 여기서 진다. 이 한 부름에 형제 clone · 전역 도구 · 배포 · 저장소 설치 · 진단이 다 들어 있고,
  #   저쪽이 제 안을 가르는 줄을 내므로 여기는 그 전체를 감싼 값 하나만 잰다.
  #   몸통의 줄은 러너로 받아 자식 줄의 문(`Show-ChildLine`)을 지나게 한다 — 화면에는 경보 줄(❌ · `!`)만 서고, 원문은 세부 기록에 남는다.
  $tHook = Get-Took
  $hookLog = [IO.Path]::GetTempFileName()
  $hookRc = Invoke-Logged $bash @(($boot -replace '\\','/'), '--install') $hookLog
  Remove-Item -LiteralPath $hookLog -ErrorAction SilentlyContinue
  if ($hookRc -ne 0) { $Fails.Add("훅 --install (exit $hookRc)") }
  Write-Took '훅 --install 전체' $tHook
}
# ── 작업 루트 훑기 — 칸에서 안 받은 저장소의 기존 사본과, 걷은 우리 훅의 남은 등록 ──────────────
# 칸이 비어도 돈다 — 칸에 저장소를 안 넣은 동료도 기존 설치 · 배포가 놓은 우리 훅을 작업 저장소에 든다. 칸에서 받은 저장소의 기존 사본은
#   위에서 다뤘고, 걷은 우리 훅의 등록은 받은 것이든 아니든 여기서 지운다.
#   넘긴 훅의 배포가 형제를 먼저 맞추도록 넘기기 뒤에 선다 — 배포가 맞춘 형제는 지금 판으로 읽혀 지나간다. 무엇을 하고 안 하나는
#   `Invoke-WorkRootScan` 이 든다.
$scanHooks = Invoke-WorkRootScan $configRepoRoot $got $personalAny $ConfigSeedHome
# ── 심기만 — PC 마다 홈 씨앗의 `--plant` (부르는 차례는) ──────────────────────────────────
# 칸이 비어도 돈다 — 설정 저장소를 안 받은 PC 는 이 부름 말고는 홈 SessionStart 훅 · 폴더 신뢰 · 데스크탑 상태를 심는 길이 없다.
#   넘긴 훅의 `--install` 이 이미 심었어도 또 부른다 — 같은 값을 다시 쓸 뿐이고(겹쳐 안 쌓인다), 넘긴 훅이 남의 것이거나 중간에 져도
#   심긴다. 훑기 뒤에 선다 — 훑기가 간 기존 사본이 지금 판의 표지를 든 뒤라야 거는 대상에 든다.
# 못 부른 것(Git Bash · 홈 씨앗의 훅이 없다)은 노란 줄로만 낸다 — Git Bash 가 없는 것은 「프로그램」 걸음이 셌거나 개발 도구를
#   끈 PC(`-NoDevTools`)가 고른 몫이고, 홈 씨앗이 모자라면 끝 검증의 씨앗 줄이 [X] 다. 불렀는데 0 이 아니면 센다. 0 은 「다
#   심었다」가 아니다 — 미룬 칸과 걸 저장소가 없는 루트도 0 이다. 무엇을 심고 미뤘나는 몸통이 찍는 줄이 든다.
# 작업 폴더를 심기 바로 앞에 짓는다 — 몸통이 그때 있는 그 폴더에 신뢰를 걸고, 끝의 VS Code 가 그 폴더로 뜬다(`$script:WorkDir`). 그 자리는
#   바로 사용자 환경값으로 남긴다 — 끝 검증이 `$script:WorkDir` 가 섰나로 이 두 줄이 돌았나를 가른다.
$script:WorkDir = New-WorkDir $configRepoRoot $configRepoUrls
Set-WorkDirVar $script:WorkDir
$plant = Invoke-Plant $bash $configRepoRoot
if (-not $plant.Ran) { Write-Host "  ! 설정 적용 — $($plant.Why) · 홈 훅 · 신뢰 · 데스크탑 상태를 설정하지 못함" -ForegroundColor Yellow }
elseif (-not $plant.Ok) { $Fails.Add("설정 적용 --plant ($($plant.Why))") }
# ── 메일 비서 작업 다시 겨누기 — 걸린 일일 보고 시계 · 켜 둔 Teams 에이전트 · 아뜰리에 읽는 손을 이번 판이 깐 한 홈으로 다시 겨눈다(`Invoke-SecretaryAdopt`) ──────────
# ⚠ **스킬이 마지막으로 놓인 뒤에 돈다** — 설정 저장소가 있는 PC 는 위 `--install` 의 배포가 개인 층을 이번 판으로 채우고 홈에 다시
#   놓는다. 「도구별 홈」 걸음 안에서 부르면 아직 기존 설치본인 개인 층 사본을 불러, 그 판에 없는 문은 실패하고 있는 문은 기존 코드로 돈다.
#   「도구별 홈」이 이번 실행에 안 들면(바꾸기 묶음) 홈에 놓인 것이 없어 안 부른다.
# 데이터 자리(`Sync-DataRoot` — 사내 PC 의 회사 스킬 데이터를 D 의 한 뿌리로 옮기고 심는다)가 그 앞에 같은 까닭으로 선다 — 옮긴 뒤 읽어 보는
#   명령 · 새 자리로 다시 거는 시계가 이번 판의 사본이어야 하고, 옮기기가 시계를 새 자리로 걸고 뿌리를 심은 뒤라야 `adopt` 가 새 자리를 이
#   홈의 시계로 읽는다.
if (Test-StepOn 'tools') { Sync-DataRoot; Invoke-SecretaryAdopt }
