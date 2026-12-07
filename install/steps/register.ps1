# 걸음 「Claude 플러그인」의 몸 — 설치기(`install.ps1`)가 이 걸음의 문 · 경계 안에서 점으로 싣는다. 층 · 하는 일 · 앞에서 받는 것 ·
#   안 하는 것은 설치기의 걸음 머리가 든다. 설치기와 한 범위에서 돌아 설치기의 값 · 손을 그대로 쓰고, 지은 값을 뒤 걸음에 남긴다.


﻿﻿# ── Anthropic 공식 플러그인 거두기 ─────────────────────────────────────────────────────────────
# 공식 마켓플레이스 `anthropics/skills` 의 플러그인 둘을 깔려 있으면 켜졌든 꺼졌든 지우고, 그 마켓 등록도 걷는다. 새로 받는 것은
#   없다. 이 설치기가 깔고 등록하던 것이라 걷는 것도 이 걸음의 몫이다. 꺼져 있어도 지운다 — 사람이 다시 켜면 같은 갈림이 돌아온다.
#   - `document-skills`(pptx · docx · xlsx · pdf) — 같은 안내가 짐의 report-plan · deck-build 안(`office/`)에 들고, 스킬 목록에 따로
#     뜨면 보고를 워드 · 엑셀로 쓰는 부탁이 report-plan 의 관문을 건너뛴다
#   - `example-skills`(예제 열둘) — 설명 열둘이 모든 세션의 스킬 목록 예산을 먹어 다른 스킬의 설명을 떨군다. 스킬 만들기 안내
#     (skill-creator)는 짐의 skill-from-standard 안에 사본이 든다
#   - 마켓 등록 — 거기서 받는 플러그인이 이제 없다. 업무 플러그인은 짐의 work-plugins 가 제 길로 찾아 쓴다
# 같은 스킬이 다른 통로로도 온다 — claude.ai 구독 로그인 PC 는 계정 동기화가 문서 넷과 skill-creator 를 `anthropic-skills:<이름>`
#   으로 싣는다. 동기화본은 로그인한 Claude Code 가 돌 때 생겨 설치기가 못 건드린다 — 끄는 법은 설치 안내(`INSTALLED.md`)가 든다.
# 판정은 목록 두 번(`plugin list --json` · `plugin marketplace list --json`)이다 — 자동 실행이 날마다 이 걸음을 지난다.
# 지면 실패로 세지 않는다 — 남아도 Claude Code 는 돈다. 말과 손으로 할 명령은 찍고 빨강으로 안 끝낸다.
$OfficialSkills = @{ Market = 'anthropic-agent-skills'
                     Retired = [ordered]@{ 'document-skills' = '같은 안내가 report-plan · deck-build 안에 있음'
                                           'example-skills'  = '스킬 목록 자리를 덜려고 거둠' } }
$officialRetiredIds = @($OfficialSkills.Retired.Keys | ForEach-Object { "$_@$($OfficialSkills.Market)" })
$officialHand = '     손으로:  claude plugin list  →  깔려 있으면  ' +
                (@($officialRetiredIds | ForEach-Object { "claude plugin uninstall $_" }) -join '  ·  ') +
                "  →  claude plugin marketplace remove $($OfficialSkills.Market)"
# ⚠ **두 문을 한 `-and` 로 묶지 않는다** — 묶으면 「Claude 를 안 골랐다」와 「골랐는데 `claude` 가 안 선다」가 똑같이 한 글자
#   없이 지나간다. 앞엣것은 조용해야 맞지만 뒤엣것은 지울 것을 못 본 자리라 말해야 한다.
$wantOfficialSkills = $PickKeys -contains 'claude'
# 머리는 고른 판에만 선다 — 안 고른 판에 빈 머리만 찍히면 「왜 비었나」를 찾게 된다.
if ($wantOfficialSkills) {
  Write-Host ''
  Write-Host 'Anthropic 공식 플러그인 거두기' -ForegroundColor Cyan
}
# ⚠ **못 쟀으면 그 명령을 다시 부르지 않는다** — 까닭(넘김 · 종료 값)은 `Measure-Runs` 가 남긴 것을 찍는다. 울타리 없는 손으로 다시
#   부르면 넘긴 명령이 거기서 설치를 세운다. 건너뛰지도 않고 「안 한 걸음」으로 남긴다.
$officialClaude = if ($wantOfficialSkills) { Measure-Runs 'claude' '--version' } else { '' }
if ($officialClaude -eq 'unmeasured') {
  Add-UnmeasuredStep 'Anthropic 공식 플러그인 거두기' 'claude --version' '깔렸는지 확인하지 않아 지우지도 않음'
  Write-Host $officialHand
  $wantOfficialSkills = $false
} elseif ($wantOfficialSkills -and $officialClaude -ne 'yes') {
  # `no` 는 그 이름이 이 창에 없다는 것뿐이다 — 이름이 서는데 진 판은 위 갈래가 그 종료 값과 함께 든다.
  Write-Host '  ! Anthropic 공식 플러그인 거두기 — 건너뜀: claude 가 이 창의 PATH 에 없음 · 위 CLI 결과를 먼저 확인하세요' -ForegroundColor Yellow
  Write-Host $officialHand
  $wantOfficialSkills = $false
}
if ($wantOfficialSkills) {
  # 목록을 묻는 두 물음에 울타리를 두른다 — `--version` 이 선 뒤 다시 부르는 자리라 멎으면 설치의 멈춤이 돌아온다. 넘기면 못 잰
  #   것이라 걷지 않고 「안 한 걸음」으로 남긴다. 걷는 부름(`plugin uninstall` · `marketplace remove`)에는 안 두른다 — 걷다 거두면
  #   반쯤 걷힌 자리가 남는다.
  $askClaude = { param([string[]]$A)
    $cl = [IO.Path]::GetTempFileName()
    try {
      $crc = Invoke-LoggedCapped 'claude' $A $cl $ClaudePluginCap -Quiet
      if ($crc -eq -2) { Add-ProbeOverflow "claude $($A -join ' ')" $ClaudePluginCap }
      @{ Rc = $crc; Text = (@(Get-Content -LiteralPath $cl -Encoding UTF8 -ErrorAction SilentlyContinue) -join "`n") }
    } finally { Remove-Item -LiteralPath $cl, "$cl.err" -ErrorAction SilentlyContinue }
  }
  # 목록 행마다 한 칸(`id` · `name`)의 값들 — 0 으로 끝나 낸 JSON 글에서 읽는다. 못 읽으면 $null(못 잰 것)이다.
  # ⚠ **빈 글은 못 잰 것이다** — PowerShell 5.1 의 `ConvertFrom-Json` 은 빈 글에 던지지 않고 빈 값을 내, 그대로 두면 「아무것도
  #   없다」로 읽혀 깔린 것을 못 걷은 채 조용히 지나간다. 빈 목록은 `[]` 로 온다.
  # ⚠ **배열을 파이프로 한 번 더 풀어 센다** — 같은 판의 `ConvertFrom-Json` 은 JSON 배열을 한 덩어리로 내, 그대로 돌면 행이
  #   아니라 배열 하나를 돈다. 낼 때는 거꾸로 앞에 `,` 를 붙여 배열째 낸다 — 안 붙이면 빈 배열이 풀려 $null(못 잰 것)이 된다.
  $readKeys = { param($Ask, [string]$Key)
    if ($Ask.Rc -ne 0) { return $null }
    try { $parsed = ConvertFrom-Json -InputObject $Ask.Text -ErrorAction Stop } catch { return $null }
    if ($null -eq $parsed) { return $null }
    , @($parsed | ForEach-Object { $_ } | Where-Object { $_ -and $_.$Key } | ForEach-Object { [string]$_.$Key })
  }
  $whyOf = { param($Ask) if ($Ask.Rc -eq 0) { '출력을 JSON 으로 읽을 수 없어' } else { Format-ProbeWhy $Ask.Rc $ClaudePluginCap } }
  # 걷는 부름 하나 — 0 이면 초록 줄, 지면 노란 줄 · 마지막 출력 · 손으로 할 명령. 지는 것은 설치 실패로 세지 않는다
  $retire = { param([string[]]$A, [string]$Done)
    $ul = [IO.Path]::GetTempFileName()
    try {
      $urc = Invoke-Logged 'claude' $A $ul
      if ($urc -eq 0) { Write-Host "  Anthropic 공식 플러그인 — $Done" -ForegroundColor Green }
      else {
        Write-Host "  ! Anthropic 공식 플러그인 — 걷기 실패 ($urc): $($A[-1]) · Claude Code 는 그대로 사용할 수 있음 — 마지막 출력:" -ForegroundColor Yellow
        Show-Log $ul
        Write-Host "     손으로:  claude $($A -join ' ')"
      }
    } finally { Remove-Item -LiteralPath $ul -ErrorAction SilentlyContinue }
  }
  $pl = & $askClaude @('plugin','list','--json')
  $have = & $readKeys $pl 'id'
  if ($null -eq $have) {
    Add-UnmeasuredStep 'Anthropic 공식 플러그인 거두기' 'claude plugin list --json' '깔렸는지 확인하지 못해 지우지 않음' (& $whyOf $pl)
    Write-Host $officialHand
  } else {
    $gone = @($officialRetiredIds | Where-Object { $have -contains $_ })
    if (-not $gone.Count) { Write-Host '  Anthropic 공식 플러그인 — 지울 것 없음' }
    foreach ($id in $gone) { & $retire @('plugin','uninstall',$id) "제거함: $id · $($OfficialSkills.Retired[$id.Split('@')[0]])" }
    # 마켓 등록 — 플러그인을 다 본 뒤에 걷는다. 등록을 먼저 걷으면 그 마켓의 플러그인이 받은 곳을 잃은 채 남는다
    $mk = & $askClaude @('plugin','marketplace','list','--json')
    $markets = & $readKeys $mk 'name'
    if ($null -eq $markets) {
      Add-UnmeasuredStep 'Anthropic 공식 플러그인 거두기' 'claude plugin marketplace list --json' '마켓 등록을 확인하지 못해 걷지 않음' (& $whyOf $mk)
      Write-Host $officialHand
    } elseif ($markets -contains $OfficialSkills.Market) {
      & $retire @('plugin','marketplace','remove',$OfficialSkills.Market) "마켓 등록을 걷음: $($OfficialSkills.Market) · 거기서 받는 플러그인이 없음"
    }
  }
}

# agy 의 Google 로그인은 회사 설정이 안 서는 자리의 몫이다 — 사내는 회사 키로 게이트웨이를 타서(`$wantAgy` · 「Codex · 안티그래비티
#   설정」 칸) 로그인 없이 agy 맡기기가 선다.
if ($wantAgyDelegate -and -not $wantAgy) {
  Write-Host '  agy 에 아직 로그인하지 않았다면 터미널에서 agy 를 한 번 실행해 Google 계정으로 로그인하세요'
}
