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
#   고른 것이 아니라 이 판에서 선 것을 훑는다(0059) — 고른 것으로 훑으면 사내에서 안 깐 앱(`When = offsite`)을 「못 찾았다」로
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
#   표준입력을 NUL 로 돌린다) `Read-Host` 가 못 서므로 물음창(`Show-AskDialog` · #17)으로 묻는다.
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

#endregion 앱 열기
