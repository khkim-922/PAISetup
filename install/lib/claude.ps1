#region 도구별 · Claude — 구독 로그인을 재고, 끝 검증이 Claude 홈 설정의 훅 등록을 되읽는다

# Claude 구독 로그인이 섰나 — `claude auth status` 가 `"loggedIn": true` 를 내면 참이다. CLI 가 안 서거나 넘기면 거짓이다.
#   `--version` 이 선 뒤 다시 부르는 자리라 `$ProbeCap` 울타리를 두르고(#26), 넘김은 `$script:ProbeTimedOut` 에 남아 부르는 자리가
#   그 수로 「못 쟀다」를 가른다 — 거짓을 「로그인 안 됨」으로 읽어 창을 띄우지 않게.
function Test-ClaudeLoggedIn {
  if (-not (Test-Runs 'claude' '--version')) { return $false }
  $log = [IO.Path]::GetTempFileName()
  try {
    $rc = Invoke-LoggedCapped 'claude' @('auth','status') $log $ProbeCap -Quiet
    if ($rc -eq -2) { Add-ProbeOverflow 'claude auth status' $ProbeCap; return $false }
    $said = (Get-Content -LiteralPath $log -Encoding UTF8 -ErrorAction SilentlyContinue | Out-String)
    return ($said -match '"loggedIn"\s*:\s*true')
  } catch { return $false }
  finally { Remove-Item -LiteralPath $log, "$log.err" -ErrorAction SilentlyContinue }
}

# Claude 훅 껍데기의 등록 머리말 — {열쇠: 값}. 파일을 못 읽으면 $null.
# 꼴과 뜻은 짐의 갈 곳 표(`tool-homes.conf`) 머리의 hook 꼴이 든다 — 맨 위(셔뱅 줄 다음)에 잇달아 선 `# <열쇠> = <값>` 줄들이고, 그
#   꼴이 아닌 줄에서 끝난다. 등록을 짓는 것은 손(`tool-homes.py`)이고, 여기는 끝 검증이 그 등록을 손과 따로 재려고 읽는다.
function Get-HookHead([string]$Path) {
  $lines = $null
  try { $lines = [IO.File]::ReadAllLines($Path) } catch { return $null }
  $head = @{}
  for ($i = 0; $i -lt $lines.Count; $i++) {
    if ($i -eq 0 -and $lines[0].StartsWith('#!')) { continue }
    $m = [regex]::Match($lines[$i], '^# ([A-Za-z]+(?:\.[A-Za-z]+)?) = (\S.*?)\s*$')
    if (-not $m.Success) { break }
    $head[$m.Groups[1].Value] = $m.Groups[2].Value
  }
  return $head
}

# 껍데기 하나의 등록을 홈 설정에서 되읽는다 — 끝 검증의 배선 · matcher 줄이 쓴다. 머리말의 이벤트마다 우리 꼴의 훅이 있고 그 훅이
#   가리키는 폴더에 이 껍데기가 있나, 우리 항목의 matcher 가 머리말과 같나, 우리 등록의 거름(`if`) 묶음이 머리말의 `if.<이벤트>`
#   규칙 묶음과 같나를 잰다.
#   머리말은 등록이 가리키는 폴더의 껍데기에서 읽는다 — 이긴 층(사용자 PC 는 개인 층)의 머리말로 놓였기 때문이다. 가리키는
#   껍데기가 없으면 짐의 사본(`$KitShell`)에서 읽는다.
#   우리 꼴은 표 머리의 hook 명령 꼴이다 — `<변수>="<폴더>"; [ -f "$<변수>/<껍데기>" ] || exit 0; . "$<변수>/<껍데기>"`(가드와 끝
#   주석은 없어도 된다). 같은 항목에 든 남의 훅은 안 센다.
# ⚠ **UserPromptSubmit 항목에는 matcher 키가 없어야 한다** — 그 이벤트는 matcher 를 안 받고, 키가 있으면 거는 자가 항목째
#   걸러낸다(claude-config #120). 손이 고정으로 드는 규칙이라 머리말에 안 든다.
# `$Cfg` 는 `ConvertFrom-Json` 으로 읽은 홈 설정(못 읽었으면 $null)이다. 돌려주는 것 — Events(머리말의 이벤트) · Missing(우리 훅이
#   없거나 그 훅이 껍데기 없는 폴더를 가리키는 이벤트) · BadMatcher(어긋난 matcher · 거름의 까닭) · Why(머리말을 못 읽은 까닭).
function Get-ClaudeHookWiring($Cfg, [string]$Shell, [string]$KitShell) {
  $form = '^\s*([A-Za-z_][A-Za-z0-9_]*)="([^"]*)";\s*(?:\[ -f "\$\1/([^"/]+)" \] \|\| exit 0;\s*)?\.\s+"\$\1/([^"/]+)"\s*(?:#.*)?$'
  $ours = @()
  if ($Cfg -and $Cfg.PSObject.Properties['hooks'] -and $Cfg.hooks) {
    foreach ($ev in @($Cfg.hooks.PSObject.Properties)) {
      foreach ($entry in @($ev.Value)) {
        if (-not $entry -or -not $entry.PSObject.Properties['hooks']) { continue }
        foreach ($h in @($entry.hooks)) {
          if (-not $h -or -not $h.PSObject.Properties['command']) { continue }
          $m = [regex]::Match([string]$h.command, $form)
          if (-not $m.Success -or $m.Groups[4].Value -cne $Shell) { continue }
          if ($m.Groups[3].Success -and $m.Groups[3].Value -cne $Shell) { continue }
          # 문자열로 잇는다 — `Join-Path` 는 없는 드라이브(`Q:/…`)에서 던지고, 전역 Stop 아래라 설치가 통째로 선다.
          $there = $false
          try { $there = Test-Path -LiteralPath "$($m.Groups[2].Value)/$Shell" -PathType Leaf } catch { $there = $false }
          $ours += @{ Event = $ev.Name; Entry = $entry; Folder = $m.Groups[2].Value; There = $there
                      If = $(if ($h.PSObject.Properties['if']) { [string]$h.if } else { '' }) }
        }
      }
    }
  }
  $live = @($ours | Where-Object { $_.There })
  $headAt = if ($live.Count) { "$($live[0].Folder)/$Shell" } else { $KitShell }
  $head = Get-HookHead $headAt
  $out = @{ Events = @(); Missing = @(); BadMatcher = @(); Why = '' }
  if (-not $head -or -not $head.ContainsKey('events')) {
    $out.Why = "훅 스크립트 $Shell 의 등록 정보를 읽지 못함 ($headAt)"
    return $out
  }
  $out.Events = @($head['events'].Split(',') | ForEach-Object { $_.Trim() } | Where-Object { $_ })
  foreach ($ev in $out.Events) {
    if (-not @($live | Where-Object { $_.Event -ceq $ev }).Count) { $out.Missing += $ev }
    foreach ($o in @($ours | Where-Object { $_.Event -ceq $ev })) {
      $hasKey = [bool]$o.Entry.PSObject.Properties['matcher']
      if ($ev -ceq 'UserPromptSubmit') {
        if ($hasKey) { $out.BadMatcher += "$ev 에 matcher 가 달렸다" }
        continue
      }
      $want = if ($head.ContainsKey("matcher.$ev")) { $head["matcher.$ev"] } else { $head['matcher'] }
      $got = if ($hasKey) { [string]$o.Entry.matcher } else { '<키 없음>' }
      if ($got -cne $want) { $out.BadMatcher += "$ev matcher 가 '$got' — 머리말은 '$want'" }
    }
    # 거름(`if.<이벤트>`) — 규칙마다 등록 하나다. 거는 자는 맞는 호출에만 껍데기를 띄우므로, 빠지거나 틀린 규칙은 그 호출에서
    #   훅이 조용히 안 돈다. 우리 등록의 거름 묶음이 머리말의 규칙 묶음과 같아야 한다(규칙이 없으면 거름 없는 등록 하나)
    $wantIf = @(if ($head.ContainsKey("if.$ev")) { $head["if.$ev"].Split('|') | ForEach-Object { $_.Trim() } } else { '' }) | Sort-Object
    $gotIf = @($ours | Where-Object { $_.Event -ceq $ev } | ForEach-Object { $_.If }) | Sort-Object
    if (@($gotIf).Count -and (($gotIf -join "`n") -cne ($wantIf -join "`n"))) {
      $out.BadMatcher += "$ev 거름이 $(@($gotIf).Count) 개('$(($gotIf | Select-Object -First 2) -join ''' · ''')' …) — 머리말은 $(@($wantIf).Count) 개"
    }
  }
  return $out
}

#endregion 도구별 · Claude
