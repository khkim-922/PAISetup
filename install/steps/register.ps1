# 걸음 「Claude 플러그인」의 몸 — 설치기(`install.ps1`)가 이 걸음의 문 · 경계 안에서 점으로 싣는다. 층 · 하는 일 · 앞에서 받는 것 ·
#   안 하는 것은 설치기의 걸음 머리가 든다. 설치기와 한 범위에서 돌아 설치기의 값 · 손을 그대로 쓰고, 지은 값을 뒤 걸음에 남긴다.


# ── Anthropic 공식 스킬 — **연결이 끼어들 칸을 다 지난 뒤에 돈다** ────────────────────────
# 받기는 Claude 구독 로그인을 안 든다 — 구독 로그인이 없는 사내 PC 에서도 깔린다(사용자 실측). 「CLI」 걸음이 아니라 여기서 도는 것은
#   마켓플레이스를 받는 연결 때문이다 — 사내는 「로컬 프록시」 칸 · 「Claude 홈 설정」 걸음이 연결 값을 세우므로 그 뒤에 둔다.
# 공식 마켓플레이스 `anthropics/skills` 의 플러그인 `example-skills`(skill-creator · frontend-design · mcp-builder · webapp-testing
#   등 열둘)를 받는다. 같은 마켓의 나머지는 안 받는다 — `claude-api` 는 Claude Code 바이너리에 같은 스킬이 묶여 받으면 어느 PC
#   에서나 두 벌이 되고, `academy-guide` · `discernment-nudge` 는 답의 끝에 끼어든다.
# `document-skills`(pptx · docx · xlsx · pdf)는 안 받고, 깔려 있으면 지운다(`Retired`) — 같은 안내가 짐의 report-plan · deck-build
#   안(`office/`)에 들고, 스킬 목록에 따로 뜨면 보고를 워드 · 엑셀로 쓰는 부탁이 report-plan 의 관문을 건너뛴다. 이 설치기가 깔던
#   플러그인이라 지우는 것도 이 걸음의 몫이다. 꺼져 있어도 지운다 — 꺼진 것도 목록 밖으로 나가야 문이 하나로 선다.
# 같은 스킬이 다른 통로로도 온다 — claude.ai 구독 로그인 PC 는 계정 동기화가 문서 넷과 skill-creator 를 `anthropic-skills:<이름>`
#   으로 싣는다. 동기화본은 로그인한 Claude Code 가 돌 때 생겨 설치기가 못 건드린다 — 끄는 법은 설치 안내(`INSTALLED.md`)가 든다.
# 먼저 묻고 없는 것만 깐다 — 자동 실행이 날마다 이 걸음을 지나므로 판정은 `plugin list --json` 한 번이다. 행마다 `id` 와
#   `enabled` 를 읽는다. ⚠ **꺼진 플러그인은 켜지 않는다** — 켜는 명령만 찍는다. 사람이 끈 것을 날마다 되살리면 그 사람의 결정을
#   설치기가 뒤집는다.
# ⚠ **`-y` 를 안 넘긴다** — 그 스위치는 마켓플레이스가 선언한 명령을 대신 승인한다. 이 플러그인들은 git 에서 받는 꼴이라 필요
#   없고, 모르는 명령을 대신 승인하는 손을 두지 않는다.
# 지면 실패로 세지 않는다 — 공식 스킬 없이도 Claude Code 는 돈다. 사내망이 GitHub 을 막는 자리에서 날 수 있어 말은 하고 빨강으로
#   안 끝낸다.
$OfficialSkills = @{ Source = 'anthropics/skills'; Market = 'anthropic-agent-skills'; Plugins = @('example-skills'); Retired = @('document-skills') }
$officialIds = @($OfficialSkills.Plugins | ForEach-Object { "$_@$($OfficialSkills.Market)" })
$officialRetiredIds = @($OfficialSkills.Retired | ForEach-Object { "$_@$($OfficialSkills.Market)" })
$officialHand = "     손으로:  claude plugin marketplace add $($OfficialSkills.Source)  →  " +
                (@($officialIds | ForEach-Object { "claude plugin install $_" }) -join '  →  ')
# ⚠ **두 문을 한 `-and` 로 묶지 않는다** — 묶으면 「Claude 를 안 골랐다」와 「골랐는데 `claude` 가 안 선다」가 똑같이 한 글자
#   없이 지나간다. 앞엣것은 조용해야 맞지만 뒤엣것은 깔 것을 못 깐 자리라 말해야 한다.
$wantOfficialSkills = $PickKeys -contains 'claude'
# 머리는 고른 판에만 선다 — 안 고른 판에 빈 머리만 찍히면 「왜 비었나」를 찾게 된다.
if ($wantOfficialSkills) {
  Write-Host ''
  Write-Host 'Anthropic 공식 스킬' -ForegroundColor Cyan
}
# ⚠ **못 쟀으면 그 명령을 다시 부르지 않는다** — 까닭(넘김 · 종료 값)은 `Measure-Runs` 가 남긴 것을 찍는다. 울타리 없는 손으로 다시
#   부르면 넘긴 명령이 거기서 설치를 세운다. 건너뛰지도 않고 「안 한 걸음」으로 남긴다.
$officialClaude = if ($wantOfficialSkills) { Measure-Runs 'claude' '--version' } else { '' }
if ($officialClaude -eq 'unmeasured') {
  Add-UnmeasuredStep 'Anthropic 공식 스킬' 'claude --version' '설치 여부를 확인하지 않고 설치도 하지 않음'
  Write-Host $officialHand
  $wantOfficialSkills = $false
} elseif ($wantOfficialSkills -and $officialClaude -ne 'yes') {
  # `no` 는 그 이름이 이 창에 없다는 것뿐이다 — 이름이 서는데 진 판은 위 갈래가 그 종료 값과 함께 든다.
  Write-Host '  ! Anthropic 공식 스킬 — 건너뜀: claude 가 이 창의 PATH 에 없음 · 위 CLI 결과를 먼저 확인하세요' -ForegroundColor Yellow
  Write-Host $officialHand
  $wantOfficialSkills = $false
}
if ($wantOfficialSkills) {
  # 목록을 묻는 두 물음(`plugin list` · `plugin marketplace list`)에 울타리를 두른다 — `--version` 이 선 뒤 다시 부르는 자리라 멎으면
  #    의 멈춤이 돌아온다. 넘기면 못 잰 것이라 깔지도 건너뛰지도 않고 「안 한 걸음」으로 남긴다.
  #   받아 까는 두 부름(`marketplace add` · `plugin install`)에는 안 두른다 — 받다 거두면 반쯤 놓인 플러그인 자리가 남는다.
  $askClaude = { param([string[]]$A)
    $cl = [IO.Path]::GetTempFileName()
    try {
      $crc = Invoke-LoggedCapped 'claude' $A $cl $ClaudePluginCap -Quiet
      if ($crc -eq -2) { Add-ProbeOverflow "claude $($A -join ' ')" $ClaudePluginCap }
      @{ Rc = $crc; Text = (@(Get-Content -LiteralPath $cl -Encoding UTF8 -ErrorAction SilentlyContinue) -join "`n") }
    } finally { Remove-Item -LiteralPath $cl, "$cl.err" -ErrorAction SilentlyContinue }
  }
  # 깔린 플러그인 표 — `plugin list --json` 이 0 으로 끝나 낸 글에서 `id` → 켜졌나. 못 읽으면 $null(못 잰 것)이다.
  # ⚠ **빈 글은 못 잰 것이다** — PowerShell 5.1 의 `ConvertFrom-Json` 은 빈 글에 던지지 않고 빈 값을 내, 그대로 두면 「아무것도
  #   안 깔렸다」로 읽혀 목록을 못 받은 판에 다 다시 깐다. 깔린 것이 없는 목록은 `[]` 로 온다.
  # ⚠ **배열을 파이프로 한 번 더 풀어 센다** — 같은 판의 `ConvertFrom-Json` 은 JSON 배열을 한 덩어리로 내, 그대로 돌면 행이
  #   아니라 배열 하나를 돈다.
  $readPlugins = { param($Ask)
    if ($Ask.Rc -ne 0) { return $null }
    try { $parsed = ConvertFrom-Json -InputObject $Ask.Text -ErrorAction Stop } catch { return $null }
    if ($null -eq $parsed) { return $null }
    $t = @{}
    foreach ($r in @($parsed | ForEach-Object { $_ })) { if ($r -and $r.id) { $t[[string]$r.id] = ($r.enabled -eq $true) } }
    $t
  }
  $plWhy = { param($Ask) if ($Ask.Rc -eq 0) { '출력을 JSON 으로 읽을 수 없어' } else { Format-ProbeWhy $Ask.Rc $ClaudePluginCap } }
  $pl = & $askClaude @('plugin','list','--json')
  $have = & $readPlugins $pl
  if ($null -eq $have) {
    Add-UnmeasuredStep 'Anthropic 공식 스킬' 'claude plugin list --json' '설치 여부를 확인하지 못해 설치하지 않음' (& $plWhy $pl)
    Write-Host $officialHand
  } else {
    foreach ($id in $officialIds) {
      if (-not $have.ContainsKey($id)) { continue }
      if ($have[$id]) { Write-Host "  Anthropic 공식 스킬 — 설치되어 있음: $id" }
      else { Write-Host "  Anthropic 공식 스킬 — 설치됐지만 꺼져 있음: $id · 켜려면  claude plugin enable $id" }
    }
    # 거둔 플러그인 — 깔려 있으면 켜졌든 꺼졌든 지운다. 지는 것은 설치 실패로 세지 않는다(이 걸음의 다른 실패와 같다) — 끝 줄과
    #   손으로 할 명령을 찍는다
    foreach ($id in @($officialRetiredIds | Where-Object { $have.ContainsKey($_) })) {
      $ul = [IO.Path]::GetTempFileName()
      try {
        $urc = Invoke-Logged 'claude' @('plugin','uninstall',$id) $ul
        if ($urc -eq 0) { Write-Host "  Anthropic 공식 스킬 — 제거함: $id · 같은 안내가 report-plan · deck-build 안에 있음" -ForegroundColor Green }
        else {
          Write-Host "  ! Anthropic 공식 스킬 — 제거 실패 ($urc): $id · Claude Code 는 그대로 사용할 수 있음 — 마지막 출력:" -ForegroundColor Yellow
          Show-Log $ul
          Write-Host "     손으로:  claude plugin uninstall $id"
        }
      } finally { Remove-Item -LiteralPath $ul -ErrorAction SilentlyContinue }
    }
    $missing = @($officialIds | Where-Object { -not $have.ContainsKey($_) })
    if ($missing.Count) {
      $mk = & $askClaude @('plugin','marketplace','list')
      if ($mk.Rc -eq -2) {
        Add-UnmeasuredStep 'Anthropic 공식 스킬' 'claude plugin marketplace list' '설치하지 않음' (Format-ProbeWhy -2 $ClaudePluginCap)
        Write-Host $officialHand
      } else {
        Say-Busy 'Anthropic 공식 스킬' 'install' @('claude plugin', ($missing -join ' · '))
        # 부름마다 제 로그 — `Invoke-Logged` 는 로그를 덮어써, 하나에 모으면 앞서 진 것의 끝 줄이 뒤엣것에 지워진다.
        $logs = @{}
        $rc = 0
        if (-not $mk.Text.Contains($OfficialSkills.Market)) {
          $logs['market'] = [IO.Path]::GetTempFileName()
          $rc = Invoke-Logged 'claude' @('plugin','marketplace','add',$OfficialSkills.Source) $logs['market']
        }
        if ($rc -eq 0) {
          foreach ($id in $missing) {
            $logs[$id] = [IO.Path]::GetTempFileName()
            $irc = Invoke-Logged 'claude' @('plugin','install',$id) $logs[$id]
            if ($irc -ne 0) { $rc = $irc }
          }
        }
        $pl = & $askClaude @('plugin','list','--json')
        $have = & $readPlugins $pl
        if ($null -eq $have) {
          Add-UnmeasuredStep 'Anthropic 공식 스킬' 'claude plugin list --json' '설치 여부를 확인하지 못함' (& $plWhy $pl)
        } else {
          foreach ($id in @($missing | Where-Object { $have.ContainsKey($_) })) { Write-Host "  Anthropic 공식 스킬 — 설치 완료: $id" -ForegroundColor Green }
          $still = @($missing | Where-Object { -not $have.ContainsKey($_) })
          if ($still.Count) {
            Write-Host "  ! Anthropic 공식 스킬 — 설치 실패 ($rc): $($still -join ' · ') · Claude Code 는 그대로 사용할 수 있음 — 마지막 출력:" -ForegroundColor Yellow
            foreach ($k in @(@('market') + $still)) { if ($logs.ContainsKey($k)) { Show-Log $logs[$k] } }
            Write-Host $officialHand
          }
        }
        foreach ($f in $logs.Values) { Remove-Item -LiteralPath $f -ErrorAction SilentlyContinue }
      }
    }
  }
}

# agy 의 Google 로그인은 회사 설정이 안 서는 자리의 몫이다 — 사내는 회사 키로 게이트웨이를 타서(`$wantAgy` · 「Codex · 안티그래비티
#   설정」 칸) 로그인 없이 agy 맡기기가 선다.
if ($wantAgyDelegate -and -not $wantAgy) {
  Write-Host '  agy 에 아직 로그인하지 않았다면 터미널에서 agy 를 한 번 실행해 Google 계정으로 로그인하세요'
}
