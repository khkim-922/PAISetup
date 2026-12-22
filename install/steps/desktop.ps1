# 걸음 「데스크탑 앱」의 몸 — 설치기(`install.ps1`)가 이 걸음의 문 · 경계 안에서 점으로 싣는다. 층 · 하는 일 · 앞에서 받는 것 ·
#   안 하는 것은 설치기의 걸음 머리가 든다. 설치기와 한 범위에서 돌아 설치기의 값 · 손을 그대로 쓰고, 지은 값을 뒤 걸음에 남긴다.

# 짐의 `#desktop-app` 을 읽는다(`Read-DesktopAppSwitch` — `-Describe` 의 `app|` 줄도 같은 손을 지난다). `:` 뒤 목록은 위 머리말대로
#   말하고 지나간다.
$wantApp   = Read-Directive $DistEnvFile 'desktop-app'
$appSwitch = Read-DesktopAppSwitch $wantApp
$appWhen   = $appSwitch.When
if ($appSwitch.Extra) {
  Write-Host ''
  Write-Host ('  ! #desktop-app 의 : 뒤 목록은 더 이상 쓰지 않음 — 설치할 항목은 제품 선택으로 정합니다 (지정한 값: {0})' -f
              $appSwitch.Extra) -ForegroundColor Yellow
}
$appPicks = @($DesktopApps | Where-Object { $PickKeys -contains $_.Key })
# Copilot 데스크탑이 이 걸음 앞에 떠 있었나 — 올리는 설치본이 떠 있는 앱을 끈다. 「부팅 시 자동 실행」의 `Sync-CopilotTrayTask` 가 밤 회차
#   끝에 다시 띄울지를 이 값으로 가른다.
$copilotWasUp = [bool]@(Get-Process -Name 'github' -ErrorAction SilentlyContinue | Where-Object { $_.Path -like '*\GitHub Copilot\github.exe' }).Count

# ── Codex 데스크탑의 샌드박스 키 — 데스크탑을 깔기 **앞에** `config.toml` 에 `[windows]` 의 `sandbox` 를 둔다 ──
# 데스크탑의 앱 서버는 뜰 때 이 키를 한 번 읽어 샌드박스 판을 굳힌다. 키 없이 뜨면 앱은 샌드박스 「첫 설정」 길을 타고, 그 길 끝에서
#   새 대화의 기본 권한을 「승인 요청」(`auto`)으로 덮어 설치가 심는 「나 대신 승인」이 사라진다. 키가 있으면 「업데이트」 길이라 권한을
#   안 쓴다(배너를 누르고 관리자 승인 한 번은 같다). 데스크탑은 깔리자마자 스스로 떠 그 서버를 세우므로 설치 앞이다.
# 값은 `elevated` — 앱이 고르는 기본이고 사외에서 선다. `unelevated` 는 승인 창이 없는 대신 샌드박스가 약하다. 사내 값은 이 칸이 아니라
#   회사 틀의 `[windows]` 가 든다(`unelevated` — 사내는 데스크탑을 안 깔아 이 손이 안 돌고, `elevated` 는 회사 로그온 정책에 막힌다).
# 사람의 것을 지킨다 — 파일이 없으면 그 두 줄로 짓고, `windows.sandbox` 가 이미 서 있으면 둔다(TOML 처럼 대소문자를 가린다). `[windows]` 가
#   있는데 `sandbox` 가 없거나, 파일을 못 읽거나(깨진 TOML · 파이썬 3.11 이상이 안 선다), 파일이 링크이거나, `CODEX_HOME` 이 다른 자리를
#   가리키면(앱이 그 자리의 설정을 읽는다) 안 건드린다. 그 밖은 원래 바이트 뒤에 그 표를 붙이되, 붙인 글을 임시 파일에서 TOML 로 읽어 원래
#   키가 뜻 그대로이고 더해진 것이 그 표 하나일 때만, 그 사이 원래 파일이 안 바뀌었을 때만 곁 사본을 두고 갈아 끼운다.
# ⚠ 점 키(`windows.sandbox = …`)로 쓰지 않고 파일 머리에 얹지도 않는다 — 회사 틀과 사람이 쓰는 꼴이 `[windows]` 표라 한 파일에 두 꼴이
#   서면 TOML 이 설정째 거절하고, 표 머리를 앞에 얹으면 그 뒤의 맨 위 키가 그 표로 들어간다.
# 짓기 · 붙이기는 갈아 끼우는 손(`Write-FileSafely`)이 든다 — 곁 사본 · 다시 견주기 · 진 판의 되돌리기는 그 손의 머리가 든다.
# 내는 것 — @{ Did = made · added · kept · raced(쓴 뒤 다른 프로그램이 고쳤다 — 그 글을 둔다) · left(안 건드렸다) · unmeasured(파이썬
#   물음이 울타리를 넘겼다 — 안 건드렸다); Have = kept 의 그 값; Why = left · raced · unmeasured 의 까닭; Probe = unmeasured 의 물음 }.
#   화면 줄은 부르는 쪽이 든다 — 못 지운 임시 사본(원래 설정을 그대로 든다) 줄만 갈아 끼우는 손이 낸다. 무엇을 심었나의 장부는 「도구별 홈」의
#   「Codex 데스크탑의 샌드박스 키의 장부」 칸이 이 결과(`$sbx`)로 맞춘다.
$CodexSandboxMode = 'elevated'
function Set-CodexSandboxKey([string]$Path) {
  $utf8 = New-Object Text.UTF8Encoding($false)
  $block = "[windows]`nsandbox = `"$CodexSandboxMode`"`n"
  if ($env:CODEX_HOME) {
    $there = try { [IO.Path]::GetFullPath($env:CODEX_HOME).TrimEnd('\') } catch { $env:CODEX_HOME }
    if ($there -ne [IO.Path]::GetFullPath((Split-Path $Path -Parent)).TrimEnd('\')) {
      return @{ Did = 'left'; Why = "CODEX_HOME($env:CODEX_HOME) 이 설정되어 있어 앱은 그 위치의 설정을 읽음" }
    }
  }
  # 링크는 짓기 앞에서 가린다 — 끊긴 링크는 「없는 파일」로 읽혀 짓기가 링크 너머에 쓴다
  $item = Get-Item -LiteralPath $Path -Force -ErrorAction SilentlyContinue
  if ($item -and ($item.Attributes -band [IO.FileAttributes]::ReparsePoint)) {
    return @{ Did = 'left'; Why = '설정 파일이 링크임 — 덮어쓰면 링크가 끊어짐' }
  }
  if (-not (Test-Path -LiteralPath $Path)) {
    $w = Write-FileSafely $Path ($utf8.GetBytes($block)) $null
    if ($w.Did -ceq 'written' -or $w.Did -ceq 'unlinked') { return @{ Did = 'made' } }
    if ($w.Did -ceq 'overrun') { return @{ Did = 'left'; Why = '지은 파일을 되읽으니 그 두 줄이 아니다' } }
    return @{ Did = 'left'; Why = $w.Why }
  }
  if (-not (Test-Path -LiteralPath $Path -PathType Leaf)) { return @{ Did = 'left'; Why = '그 자리가 파일이 아니다' } }
  $timed = $script:ProbeTimedOut.Count
  $now = Read-TomlTopKeys $Path @('windows')
  if ($null -eq $now) {
    if ($script:ProbeTimedOut.Count -gt $timed) { return @{ Did = 'unmeasured'; Probe = $TomlReadProbe; Why = (Format-ProbeWhy -2 $ProbeCap) } }
    return @{ Did = 'left'; Why = 'TOML 로 읽지 못함 (파일이 깨졌거나 Python 3.11 이상이 실행되지 않음)' }
  }
  $w = $now.PSObject.Properties['windows']
  if ($w) {
    if ($w.Value -is [System.Management.Automation.PSCustomObject] -and @($w.Value.PSObject.Properties | Where-Object { $_.Name -ceq 'sandbox' }).Count) {
      return @{ Did = 'kept'; Have = "windows.sandbox = $($w.Value.sandbox | ConvertTo-Json -Compress)" }
    }
    return @{ Did = 'left'; Why = $(if ($w.Value -is [System.Management.Automation.PSCustomObject]) { '[windows] 표에 sandbox 가 없음' } else { 'windows 가 표가 아님' }) }
  }
  $old = [IO.File]::ReadAllBytes($Path)
  $nl = if ($utf8.GetString($old).Contains("`r`n")) { "`r`n" } else { "`n" }
  $lead = if (-not $old.Length) { '' } elseif ($old[-1] -eq 10) { $nl } else { $nl + $nl }
  $new = [byte[]]($old + $utf8.GetBytes($lead + $block.Replace("`n", $nl)))
  # 붙인 글의 뜻 — 원래 표에서 `windows` 하나만 늘었나. 큰따옴표 없이 적는다(5.1 이 네이티브 인자 안의 큰따옴표를 깨뜨린다).
  $same = "import sys,tomllib;a=tomllib.load(open(sys.argv[1],'rb'));b=tomllib.load(open(sys.argv[2],'rb'));w=b.pop('windows',None);sys.exit(0 if a==b and w=={'sandbox':sys.argv[3]} else 3)"
  # 붙인 글은 곁의 임시 파일에 먼저 써 뜻을 잰 뒤에만 갈아 끼운다(`Write-FileSafely` — 끼우기 바로 앞에 원래 바이트와 다시 견주고, 지면
  #   원래 파일로 되돌린다). 쓰다 져도 원래 파일이 반쯤 잘린 채 남지 않는다.
  $probe = "$Path.paisetup-$([guid]::NewGuid().ToString('N').Substring(0, 8)).probe"
  $tl = [IO.Path]::GetTempFileName()
  try {
    [IO.File]::WriteAllBytes($probe, $new)
    # `-I` — 작업 폴더의 같은 이름 모듈(`tomllib.py` · `json.py`)을 안 집는다
    $rc = Invoke-LoggedCapped 'python' @('-I', '-X', 'utf8', '-c', $same, $Path, $probe, $CodexSandboxMode) $tl $ProbeCap -Quiet
    if ($rc -eq -2) { Add-ProbeOverflow $TomlReadProbe $ProbeCap; return @{ Did = 'unmeasured'; Probe = $TomlReadProbe; Why = (Format-ProbeWhy -2 $ProbeCap) } }
    if ($rc -ne 0) { return @{ Did = 'left'; Why = "덧붙인 결과를 다시 읽으니 의도와 다름 (python $rc)" } }
  } finally {
    Remove-Item -LiteralPath $tl, "$tl.err", $probe -ErrorAction SilentlyContinue
  }
  # 재는 사이 다른 프로그램(Codex CLI · 확장)이 고쳤으면 안 끼우고(left), 끼운 뒤 되읽은 글이 다르면 그 글을 둔다(raced)
  $w = Write-FileSafely $Path $new $old
  if ($w.Did -ceq 'written' -or $w.Did -ceq 'unlinked') { return @{ Did = 'added' } }
  if ($w.Did -ceq 'overrun') { return @{ Did = 'raced'; Why = $w.Why } }
  return @{ Did = 'left'; Why = $w.Why }
}

# ── 자리 판정 — **행마다 묻는다** ──────────────────────────────────
# 스위치의 두 값은 위 「데스크탑 앱 설치」 머리말이 든다. 안 깐 까닭을 행마다 댄다 — 같은 판에서 어떤 행은 깔리고 어떤 행은
#   안 깔려, 안 깔린 줄이 침묵하면 고른 사람이 제 선택이 죽은 줄 모른다. 안 깔 행은 깔 행보다 먼저 표 차례로 말한다.
# 행이 「언제」를 안 적으면 `offsite` 다 — 그 자는 `Test-DesktopAppHere` 하나가 든다(설치 창의 안내 줄도 그 답으로 선다).
if ($appWhen -eq 'yes' -or $appWhen -eq 'offsite') {
  # 빈 목록도 말한다 — 제품을 하나도 안 켠 판이 한 줄도 없이 지나가지 않게.
  if (-not $appPicks) {
    Write-Host ''
    Write-Host '  데스크탑 앱 — 선택한 제품이 없어 설치하지 않음'
  }
  $deskHere = @($appPicks | Where-Object { Test-DesktopAppHere $_ $appWhen $offsite })
  foreach ($da in @($appPicks | Where-Object { $deskHere -notcontains $_ })) {
    Write-Host ''
    Write-Host "  $($da.Label)" -ForegroundColor Cyan
    # 자리는 둘뿐이라(「준비」의 「자리」 칸) 안 깐 까닭은 사내 하나다.
    Write-Host '      · 건너뜀 (사내에서는 게이트웨이로 연결할 수 없음)'
  }
  # Codex 는 데스크탑의 앱 서버가 처음 뜨기 전에 샌드박스 키가 서야 한다(위 `Set-CodexSandboxKey`) — 어느 앱이든 띄우기 앞이다
  if (@($deskHere | Where-Object { $_.Key -eq 'codex' }).Count) {
    $sbx = Set-CodexSandboxKey $CodexCfg
    $sbxName = 'Codex 데스크탑 · 샌드박스 키'
    switch ($sbx.Did) {
      'made'       { Write-Host "  $sbxName — 데스크탑 설치 전에 만듦 ([windows] sandbox = `"$CodexSandboxMode`")" -ForegroundColor Green }
      'added'      { Write-Host "  $sbxName — 데스크탑 설치 전에 설정 끝에 추가함 ([windows] sandbox = `"$CodexSandboxMode`")" -ForegroundColor Green }
      'kept'       { Write-Host "  $sbxName — 이미 설정됨 ($($sbx.Have))" }
      'raced'      { Write-Host "  ! $sbxName — 설정 끝에 추가했지만 $($sbx.Why) · 현재 내용 유지 ($CodexCfg)" -ForegroundColor Yellow }
      'unmeasured' { Add-UnmeasuredStep $sbxName $sbx.Probe '저장도 건너뛰기도 하지 않음' $sbx.Why }
      default {
        Write-Host "  ! $sbxName — $($sbx.Why) · 변경하지 않음 ($CodexCfg) — 앱의 샌드박스 초기 설정이 새 대화 권한을 「승인 요청」으로 덮어쓸 수 있음" -ForegroundColor Yellow
      }
    }
  }
  # 누구를 이 창에서, 누구를 숨은 자식으로 — 행의 `Front` · MSI 길 · 안 선 짝이 가른다. MSI 는 윈도우가 PC 에서 한 번에 하나만 돌려, 그
  #   길을 든 행은 다른 설치와 겹치지 않게 이 창에서 깐다. 짝(`Requires`)이 안 선 행도 이 창에서 깐다 — 짝을 기계 범위로 깔 때 관리자
  #   승인 창이 뜰 수 있어, 그 안내 줄이 창과 같이 서야 한다(`Measure-Require`). 이 창에서 깔 행이 없으면 첫 행을 이 창에서 깐다 — 겹칠
  #   것 없이 자식을 띄우면 띄우는 값만 든다.
  # ⚠ **자식은 이 설치기(`install.ps1`)를 다시 띄운 것이다** — 이 흐름을 다른 스크립트가 떼어 돌리면(`$InstallerPath` 가 그 스크립트다)
  #   자식이 그 스크립트를 띄워 그 흐름을 되풀이한다. 그 판은 자식 없이 다 이 창에서 깐다.
  $deskBack  = @(if ([IO.Path]::GetFileName("$InstallerPath") -ieq 'install.ps1') {
    $deskHere | Where-Object { -not $_.Front -and -not @(Get-RowWays $_ | Where-Object { $_.Msi }).Count -and
                               -not @(@($_.Requires) | Where-Object { $_ -and -not (Measure-Require $_).Ver }).Count } })
  $deskFront = @($deskHere | Where-Object { $deskBack -notcontains $_ })
  if (-not $deskFront.Count -and $deskBack.Count) { $deskFront = @($deskBack[0]); $deskBack = @($deskBack | Select-Object -Skip 1) }
  if ($deskBack.Count) {
    Write-Host ''
    foreach ($da in $deskBack) { Start-RowChild 'desktop' $da $InstallerPath }
    Say-Busy (@($deskBack | ForEach-Object { $_.Label }) -join ' · ') 'background' @(
      "$(@($deskFront | ForEach-Object { $_.Label }) -join ' · ') 설치와 함께 진행", '결과는 「공용 자산」 단계 끝에 표시')
  }
  foreach ($da in $deskFront) {
    # 앱마다 받기 · 설치 · 올리기를 한 판으로 재 세부 기록에 남긴다(`Add-RunSpan` — 화면에는 안 찍는다). 숨은 자식은 같은 줄을 제 판에서
    #   남긴다(`Invoke-RowChild`) — 벤더 설치본은 `Add-RunDetail` 밖이라 이 줄이 없으면 앱마다의 몫이 안 갈린다.
    $daSw = [Diagnostics.Stopwatch]::StartNew()
    try { Install-DesktopApp $da }
    finally { try { Add-RunSpan "데스크탑 앱 — $($da.Label)" '받기 · 설치 · 올리기 한 판' $daSw.Elapsed.TotalSeconds } catch { } }
  }
}
