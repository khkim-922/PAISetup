#region 앱 열기 — 끝에 띄울 앱을 찾고, 이미 돌고 있으면 끌지 묻고 끈다

# VS Code 를 띄울 손잡이 — @{ Name; Exe; Dir; Proc }, 못 찾으면 `$null`. PATH 의 `code` 는 `…\bin\code.cmd` 라 띄우면 콘솔이 번쩍여,
#   한 층 올라가 `Code.exe` 를 판다. 자리를 이름으로 박지 않는다 — 박으면 배선(`Update-RuntimePath`)의 목록과 사본이 되고, 부르는
#   쪽이 `code` 가 도는 판(`$hasCode`)에만 오므로 PATH 에서 못 파는 갈래에는 닿지 않는다.
function Find-VSCode {
  $c = Get-Command code -ErrorAction SilentlyContinue
  if (-not $c -or -not $c.Source) { return $null }
  # ⚠ **빈 것을 `Join-Path` 에 넘기지 않는다** — `Stop` 이 그 자리에서 던지는데, 여기는 설치의 마지막 칸이라 멀쩡히 끝난 설치가
  #   실패로 보고된다.
  $vsRoot = Split-Path (Split-Path $c.Source -Parent) -Parent
  if (-not $vsRoot) { return $null }
  $exe = Join-Path $vsRoot 'Code.exe'
  if (-not (Test-Path -LiteralPath $exe)) { return $null }
  return @{ Name = 'VS Code'; Exe = $exe; Dir = $vsRoot
            Proc = [IO.Path]::GetFileNameWithoutExtension($exe) }
}

# 데스크탑 앱을 띄울 손잡이 — 이 판에서 선 앱(`$script:InstalledAppRows`) 가운데 시작 메뉴에서 찾은 것마다 @{ Name; AppId;
#   Proc = 프로세스 이름 후보; App; Dir = 설치 폴더(못 팠으면 빈 값) } 를 다 낸다(하나만 고르지 않는다 — 고르면 그 차례가 표 행
#   순서에 숨는다).
#   자리를 묻지 않고 윈도우에 앱을 묻는다(`Get-StartApps` — 띄울 수 있는 앱과 그 손잡이를 꼴과 상관없이 같은 답으로 낸다). 스토어
#   꼴(MSIX)로 깔리면 실행 파일도 `Uninstall` 등록도 시작 메뉴 `.lnk` 도 안 생기고 실물 자리(`WindowsApps`)는 권한으로 막혀 경로로는
#   못 찾는다. 찾을 이름은 표의 `App` 칸이 든다.
#   고른 것이 아니라 이 판에서 선 것을 훑는다 — 고른 것으로 훑으면 사내에서 안 깐 앱(`When = offsite`)을 「못 찾았다」로
#   찍는다. 부르는 쪽도 같은 자에 묻는다.
function Find-DesktopApps {
  $rows = @($script:InstalledAppRows.Values)
  if (-not $rows) { return @() }                # 이 판에서 선 데스크탑 앱이 없다
  # 막 깐 앱은 시작 메뉴에 늦게 설 수 있다 — 다 찾으면 바로 나가고, 못 찾은 것이 남을 때만 2초 틈으로 다섯 번까지 묻는다(이미 선
  #   기계는 기다리지 않는다).
  $all = @()
  for ($try = 0; $try -lt 5; $try++) {
    try {
      $all = @(Get-StartApps -ErrorAction Stop)
    } catch { return @() }                      # 이 윈도우에 그 물음이 없다
    $lack = @($rows | Where-Object { $w = $_.App; -not @($all | Where-Object { $_.Name -like "*$w*" })[0] })
    if (-not $lack) { break }
    Start-Sleep -Seconds 2
  }
  # 바로가기 꼴의 대상 실행 파일 — 시작 메뉴가 손잡이마다 안다. 스토어 꼴은 바로가기가 아니라 비어 있다.
  $linkTarget = @{}
  try {
    foreach ($i in (New-Object -ComObject Shell.Application).NameSpace('shell:AppsFolder').Items()) {
      $t = [string]$i.ExtendedProperty('System.Link.TargetParsingPath')
      if ($t -and $t.EndsWith('.exe', [StringComparison]::OrdinalIgnoreCase)) { $linkTarget[[string]$i.Path] = $t }
    }
  } catch { }
  $out = @()
  foreach ($appPick in $rows) {
    $a = @($all | Where-Object { $_.Name -like "*$($appPick.App)*" })[0]
    if (-not ($a -and $a.AppID)) { continue }
    $want = $appPick.App; $label = $appPick.Label
    # 프로세스 이름은 후보 목록이다 — 손잡이에서 판 것 하나와 앱 이름 하나(`Get-Process -Name` 은 목록을 받는다). 손잡이의 꼴이
    #   셋이라(스토어 꼴 `앱_해시!앱` 의 `_` 앞 · 바로가기 꼴의 파일 이름 · Squirrel 설치본 `com.squirrel.<패키지>.<실행파일>` 의
    #   마지막 마디) 손잡이 하나로는 못 판다 — 세 꼴 다 실행 파일이 곧 앱 이름(`claude`)이라 앱 이름을 더하면 셋이 덮인다. 떠 있는
    #   앱을 「안 떴다」로 읽으면 묻지도 끄지도 않고 띄워, 도는 앱은 창만 앞으로 올 뿐 낡은 채로 남는다.
    $fromId = if ($a.AppID -match '!') { ($a.AppID -split '_')[0] }
              else { [IO.Path]::GetFileNameWithoutExtension($a.AppID) }
    $procs = @($fromId, $want) | Where-Object { $_ } | Select-Object -Unique
    # ⚠ **이름만으로는 그 앱인지 못 가른다 — 설치 폴더를 같이 든다.** `claude` 라는 이름에는 데스크탑 앱 말고도 VS Code 확장이
    #   띄우는 CLI(`…\resources\native-binary\claude.exe`)와 데스크탑이 품은 Claude Code(`%APPDATA%\Claude\claude-code\…\claude.exe`)가
    #   걸린다. 이름만 물으면 VS Code 가 떠 있는 것만으로 방금 깐 데스크탑이 「이미 실행되었다」로 빠져 안 뜨고, 「끈다」를 누르면
    #   확장과 터미널의 Claude Code 세션까지 죽인다. 폴더를 못 판 꼴은 `Dir` 가 비고, 그때는 이름으로만 묻는다.
    $dir = $null
    if ($a.AppID -match '^([^!]+)!') {
      # 스토어 꼴 — 손잡이 앞마디가 패키지 가족 이름이다. 그 패키지의 설치 자리를 윈도우에 묻는다.
      $fam = $Matches[1]
      try {
        $pkg = @(Get-AppxPackage -Name ($fam -replace '_[^_]+$', '') -ErrorAction Stop |
                 Where-Object { $_.PackageFamilyName -eq $fam })[0]
        if ($pkg) { $dir = [string]$pkg.InstallLocation }
      } catch { }
    } elseif ($a.AppID -match '^com\.squirrel\.([^.]+)\.') {
      # Squirrel 꼴 — `%LOCALAPPDATA%\<패키지>\app-<판>\` 아래에서 돈다(위 곁말의 셋째 꼴).
      $dir = Join-Path $env:LOCALAPPDATA $Matches[1]
    } elseif ($linkTarget[$a.AppID]) {
      # 바로가기 꼴 — 바로가기가 가리키는 실행 파일이 곧 그 앱이라 이름도 폴더도 그 파일에서 읽는다. 손잡이 · 앱 이름에서 짐작하지
      #   않는다 — GitHub Copilot 은 손잡이가 `com.github.githubapp` 이고 실물이 `github.exe` 라 어느 쪽에서도 안 나온다.
      $exe = $linkTarget[$a.AppID]
      $procs = @([IO.Path]::GetFileNameWithoutExtension($exe))
      $dir = Split-Path -Parent $exe
    }
    $out += @{ Name = $label; AppId = $a.AppID; Proc = @($procs); App = $want; Dir = $dir }
  }
  return @($out)
}

# 그 앱의 프로세스 — 이름으로 모으고, 설치 폴더를 알면 **그 아래에서 도는 것만** 남긴다(까닭은
# `Find-DesktopApps` 의 `Dir` 곁말). 경로를 못 읽는 프로세스(다른 권한)는 그 앱이라고 치지 않는다.
function Get-AppProcs($App) {
  if (-not $App -or -not $App.Proc) { return @() }
  $ps = @(Get-Process -Name $App.Proc -ErrorAction SilentlyContinue)
  if (-not $App.Dir) { return $ps }
  $root = ([string]$App.Dir).TrimEnd('\') + '\'
  return @($ps | Where-Object {
    $p = $null
    try { $p = $_.Path } catch { }
    $p -and $p.StartsWith($root, [StringComparison]::OrdinalIgnoreCase)
  })
}

# 그 앱이 이미 도나.
function Test-AppUp($App) {
  return (@(Get-AppProcs $App).Count -gt 0)
}

# 이미 돌고 있는 앱을 끌지 사람에게 묻는다 — 「끈다」면 참이다. 이 창에는 콘솔이 없어(화면 껍데기가 `CreateNoWindow` 로 띄우고
#   표준입력을 NUL 로 돌린다) `Read-Host` 가 못 서므로 물음창(`Show-AskDialog`)으로 묻는다.
function Ask-Restart([string]$AppName) {
  # ⚠ **묻는 자리를 가르는 것은 `-Yes` 가 아니라 「누를 사람이 있나」다** — 화면 껍데기는 사람을 앞에 두고도 몸통을 늘 `-Yes` 로
  #   부른다. `-Yes` 로 이 물음을 지우면 화면으로 깐 사람이 안 물어지고, 떠 있던 낡은 창이 남는데 사람은 재시작한 줄 안다.
  # 세션 0(서비스 · 「로그온하지 않아도 실행」 스케줄러 · CI)에는 누를 사람이 없어 모달 앞에서 설치가 선다 — `UserInteractive` 가
  #   그 둘을 가른다(껍데기는 사람 데스크탑 위라 참). 안 묻는 쪽의 답은 「안 끈다」다 — 설치가 제 손으로 끄면 사람이 띄워 둔 창과
  #   저장 안 한 것이 말없이 날아간다.
  if (-not [Environment]::UserInteractive) {
    Write-Host '  물어볼 수 없는 환경 (세션 0 · 서비스 · 스케줄러) — 묻지 않고 그대로 유지'
    return $false
  }
  Write-Host '  종료할지 묻습니다 — 창이 뜹니다'
  $msg = "$AppName — 이미 돌고 있습니다.`n`n" +
         "지금 껐다 새로 열까요?`n" +
         "돌던 것은 방금 깔린 것(키 · 세션 훅)을 모릅니다.`n`n" +
         "저장 안 한 것이 있으면 먼저 저장하고 눌러 주세요."
  return (Show-AskDialog $AppName $msg)
}

# 그 앱을 끈다 — 곱게 먼저(창 닫기 · 5초까지), 안 나가면 세게(Kill). 다 나갔으면 참이다.
#   곱게가 먼저인 까닭 — VS Code 는 창을 닫으라 하면 저장을 묻는다. 세게가 있는 까닭 — 데스크탑은 창을 닫아도 트레이로 내려갈 뿐
#   안 나간다. 이름이 같은 자식들(VS Code 의 창 · 확장 · GPU, 데스크탑의 프로세스 여럿)까지 다 들되, 그 앱의 것만 끈다 — 이름이
#   같은 남(확장이 띄운 CLI 등)은 `Get-AppProcs` 가 걸러 준다.
function Stop-App($App) {
  foreach ($p in @(Get-AppProcs $App)) {
    if ($p.MainWindowHandle -ne 0) { $null = $p.CloseMainWindow() }
  }
  # 5초까지 기다리되 나가면 바로 넘어간다 — 안 기다려도 될 때 기다리지 않는다.
  for ($i = 0; $i -lt 10 -and (Test-AppUp $App); $i++) { Start-Sleep -Milliseconds 500 }
  foreach ($p in @(Get-AppProcs $App)) {
    try { $p.Kill() } catch { }
  }
  for ($i = 0; $i -lt 6 -and (Test-AppUp $App); $i++) { Start-Sleep -Milliseconds 500 }
  return (-not (Test-AppUp $App))
}

# `Get-NextSteps` → 설치를 마친 사람이 할 일의 줄들(`  1. 할 일 — 덧말`). 몸통이 `$NextStepsHead` 줄 아래에 그대로 찍고, 설치 창의 마친
#   화면이 그 줄로 할 일을 보인다 — 창이 제 글로 다시 지으면 자리 · 고른 도구 · 연 앱이 갈리는 날 한쪽만 낡는다.
# 받는 것 — 자리 · 고른 제품 열쇠 · 떠 있는 앱 이름(이번에 연 것 · 깔리며 제가 뜬 것) · 다시 열지 않아 낡은 채 떠 있는 앱 이름 · VS Code 를
#   쓰나 · 「바꾸기」 묶음인가 · 끝 확인에서 새 키가 낸 답(`Read-KeyAsk` 의 State · 안 물었으면 빈 글). 화면을 안 만지고 묻지도 않는다.
$NextStepsHead = '── 다음에 할 일'
function Get-NextSteps([bool]$Offsite, [string[]]$Picks, [string[]]$Opened, [string[]]$Stale, [bool]$VsCode, [switch]$Changing, [string]$KeyState) {
  $todo = @()
  if ($KeyState -eq 'refused') { $todo += 'API 키를 다시 넣어 주세요 — 회사 게이트웨이가 이 키를 받아 주지 않았습니다. 설정으로 돌아가 키를 고치고 곁의 [바꾸기]를 누르시면 됩니다' }
  if ($KeyState -in 'budget', 'silent') {
    $todo += "$(if ($KeyState -eq 'budget') { 'API 키의 이번 달 예산이 다 찼습니다 — 예산이 풀릴 때까지 API 키로 쓰는 도구는 답하지 않습니다' } else { 'API 키로 물어도 답이 오지 않았습니다 — 계속 그러면 API 키로 쓰는 도구는 답하지 않습니다' }). $(if ($Picks -contains 'copilot') { 'Copilot 은 그대로 쓰실 수 있습니다' } else { '그동안 쓰시려면 설정으로 돌아가 「Copilot 으로 쓰기」도 켜고 설치하시면 됩니다' })"
  }
  # 데스크탑 앱은 창을 닫아도 트레이에 남고, VS Code 는 창을 다 닫으면 꺼진다
  $tray = @($Stale | Where-Object { $_ -ne 'VS Code' })
  if ($tray) { $todo += "$($tray -join ' · ') 앱을 완전히 끄고 새로 여세요 — 시계 옆 트레이에서 꺼야 합니다. 창만 닫으면 방금 설치한 것이 적용되지 않습니다" }
  if ($Stale -contains 'VS Code') { $todo += 'VS Code 창을 모두 닫고 새로 여세요 — 열려 있던 창에는 방금 설치한 것이 적용되지 않습니다' }
  # 사외는 내 계정으로 로그인하는 것이 먼저다. 데스크탑 앱은 창에서 바로 묻는다.
  $apps = @($Opened | Where-Object { $_ -ne 'VS Code' })
  if ($Offsite -and $apps) { $todo += "열린 앱마다 내 계정으로 로그인하세요 — $($apps -join ' · ')" }
  # VS Code 의 두 아이콘 — 이름과 자리가 「소개 영상」이 보여 주는 그대로다
  $icons = @($(if ($Picks -contains 'claude') { 'Claude' }), $(if ($Picks -contains 'codex') { 'Codex' }) | Where-Object { $_ })
  if ($VsCode -and $icons) {
    $also = if ($icons.Count -gt 1) { 'Codex 는 바로 옆 아이콘입니다. ' }
    $where = if ($Opened -contains 'VS Code') { 'VS Code' } elseif ($Stale -contains 'VS Code') { '새로 연 VS Code' } else { 'VS Code 를 열고' }
    $todo += "$where 오른쪽 위의 $($icons[0]) 아이콘을 누르세요 — ${also}아이콘이 안 보이면 왼쪽 아래 Restricted Mode 를 누르고 Trust 를 고르세요"
  }
  if (-not $Offsite -and -not $Changing -and $Picks -contains 'copilot') { 
    $where = if ($Opened -contains 'GitHub Copilot 데스크탑') { '열린 GitHub Copilot 앱에서' } else { '시작 메뉴에서 GitHub Copilot 을 열고' }
    $todo += "$where 회사 계정으로 로그인하세요 — 계정은 EP아이디_PFM 입니다. 이미 로그인하셨으면 그대로 쓰시면 됩니다"
  }
  if (-not $Offsite -and $Picks -contains 'antigravity' -and -not $icons) { $todo += '새 터미널에서 agy 를 실행하세요' }
  if ($todo.Count -and -not $Changing) { $todo += '하고 싶은 일을 평소 말로 적으세요 — 「이 폴더에 무엇이 있는지 설명해 줘」처럼 적으시면 됩니다' }
  # ChatGPT 라는 이름으로 서는 Codex 를 시작 메뉴에서 못 찾는다
  if ($Offsite -and $Opened -contains 'Codex 데스크탑' -and -not $Changing) { $todo += '다음부터는 시작 메뉴에서 여세요 — Codex 데스크탑은 ChatGPT 라는 이름으로 있습니다' }
  $n = 0
  foreach ($t in $todo) { $n++; "  $n. $t" }
}

#endregion 앱 열기
