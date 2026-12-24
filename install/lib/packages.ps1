#region 깔기 — winget 을 되살리고, 프로그램 · VS Code 확장 · CLI · VC++ 런타임이 있나 묻고 깔고 올린다

# ── winget 을 되살려 본다 — 없다고 바로 물러나기 전에 ────────────────────────────
# 되살아나 불리면 `$true`, 두 갈래가 다 지면 무엇을 시도했고 무엇에 걸렸는지 적고 `$false` 를 낸다(정책이 사이드로딩을 막은
#   기계는 우리가 넘을 자리가 아니다). 갈래는 이 차례로 간다:
#   · GitHub 릴리스 — winget 본체(App Installer 꾸러미)와 딸린 것을 최신 릴리스에서 받아 이 사용자에게 깐다. 사내 프록시도 GitHub 릴리스
#     자산을 통과시킨다
#   · PowerShell 모듈 — 마이크로소프트가 문서에 적어 둔 길. PSGallery 의 WinGet 모듈을 받아 `Repair-WinGetPackageManager` 를 돌린다.
#     그 명령도 같은 꾸러미를 GitHub 에서 받으므로, 모듈을 받는 몫(NuGet 공급자 · PSGallery)만큼 앞 갈래보다 길다 — 앞 갈래가 진 판의
#     물러설 자리다
#   비영속 VDI 는 로그인마다 프로필이 새로 나서 이 함수가 회차마다 돈다 — 갈래마다 걸린 초가 세부 기록에 남는다(아래 `$tier`).
# GitHub 릴리스 갈래가 받는 자리와 두 파일 이름 — 최신 릴리스의 받는 주소에서 이름으로 바로 받는다(그 갈래의 머리말).
$WingetRelSite   = 'https://github.com/microsoft/winget-cli/releases/latest/download'
$WingetRelDeps   = 'DesktopAppInstaller_Dependencies.zip'
$WingetRelBundle = 'Microsoft.DesktopAppInstaller_8wekyb3d8bbwe.msixbundle'
function Restore-Winget {
  Write-Host '  winget 이 없음 — 복구를 시도합니다.' -ForegroundColor Yellow
  # ⚠ **TLS 1.2 는 함수 머리에서 세운다 — 두 갈래가 다 HTTPS 를 탄다.** 5.1 의 기본은 기계에 따라 아직 SSL3/TLS1.0 이고 PSGallery
  #   는 TLS 1.2 아래로 안 받아, 한 갈래에서만 세우면 다른 갈래가 「망이 죽었다」로 진다. 덮어쓰지 않고 더한다 — 대입하면 그
  #   기계가 쓰던 더 높은 판(TLS 1.3)을 지운다.
  try {
    [Net.ServicePointManager]::SecurityProtocol =
      [Net.ServicePointManager]::SecurityProtocol -bor [Net.SecurityProtocolType]::Tls12
  } catch { }

  # 진행 막대도 같은 까닭으로 함수 머리에서 끈다 — 5.1 은 막대를 그리느라 내려받기가 몇 배 느려진다. 함수 안의 대입은 그 함수
  #   안에서만 서고 나오면 저절로 돌아오므로 되돌리는 손이 없다.
  $ProgressPreference = 'SilentlyContinue'

  # 갈래를 넘기는 기준은 「깔았다」가 아니라 「불리나」다 — AppX 는 깔려도 이 세션의 PATH 에 안 잡힐 수 있고, 창은 뜰 때 환경을
  #   한 번 복사하므로 밟은 뒤마다 PATH 를 레지스트리에서 새로 읽고 다시 묻는다.
  $reach = {
    Update-RuntimePath      # 레지스트리 두 범위를 다시 태우는 자 — 사본을 여기 또 두지 않는다
    [bool](Get-Command winget -ErrorAction SilentlyContinue)
  }
  # 갈래마다 걸린 초를 세부 기록에 한 줄로 남긴다(`Add-RunSpan`) — 갈래의 `finally` 가 부르므로 되살린 갈래 · 진 갈래 · 던진 갈래가 다
  #   한 줄씩이다. 갈래의 이름이 그 줄의 이름이다 — 차례가 바뀌어도 회차끼리 견줄 수 있게 번호를 안 단다.
  $tier = { param([string]$What, [string]$Said, $Sw) try { Add-RunSpan "winget 복구 $What" $Said $Sw.Elapsed.TotalSeconds } catch { } }

  # GitHub 릴리스에서 받아 깐다
  # 걸음마다 제 실패 문장(`$step`)을 들고 catch 가 그것을 그대로 쓴다 — 받기 · 풀기 · 깔기가 한 문장으로 뭉개지면 다 받고 깔다 진
  #   것도 망 탓으로 읽힌다. 문장을 통째로 드는 것은 조사를 붙여 짓지 않게 하려는 것이다. 받기 문장은 주소를 든다 — 이름이 바뀌어
  #   404 로 지면 그 주소가 까닭이다.
  # ⚠ **자산 목록을 API 로 묻지 않는다.** 로그인 없는 GitHub API 는 출구 IP 하나에 시간당 60 번이라, 출구를 여럿이 같이 쓰는
  #   회사망 · VDI 에서는 남이 쓴 몫에 걸려 403 이 난다. 이 갈래가 도는 PC 에는 winget 도 gh 도 없어 로그인한 길로 물을 수도 없다.
  #   받을 두 파일은 이름이 판마다 같아(v1.9 부터) 최신 릴리스의 받는 주소(`$WingetRelSite`)에서 이름으로 바로 받는다. 라이선스
  #   파일은 안 받는다 — 이 사용자에게만 까는 `Add-AppxPackage` 는 그것을 안 쓴다.
  $step = 'GitHub 다운로드 방법 실패'
  $tierSw = [Diagnostics.Stopwatch]::StartNew(); $tierSaid = '실패'
  try {
    Write-Host '    · GitHub 릴리스에서 다운로드를 시도합니다'
    $step = '다운로드 폴더를 만들지 못함'
    $work = Join-Path ([IO.Path]::GetTempPath()) "winget-$PID"
    New-Item -ItemType Directory -Path $work -Force | Out-Null

    # 딸린 것이 먼저다 — 없으면 본체 설치가 그 자리에서 진다
    $z = Join-Path $work 'dep.zip'
    $step = "종속 패키지 zip 을 다운로드하지 못함 ($WingetRelSite/$WingetRelDeps)"
    Say-Get 'winget 딸린 것' @{ name = $WingetRelDeps }
    Get-Download "$WingetRelSite/$WingetRelDeps" $z
    $step = '종속 패키지 zip 압축을 풀지 못함'
    Expand-Archive -LiteralPath $z -DestinationPath (Join-Path $work 'dep') -Force
    $step = '종속 패키지를 설치하지 못함'
    $deps = @(Get-ChildItem (Join-Path $work 'dep') -Recurse -Filter '*.appx' |
              Where-Object { $_.FullName -match 'x64' })
    # 하나도 못 골랐으면 그것부터 말한다 — 고를 것이 없는 것과 다 깐 것은 화면에서 똑같이 조용하고, 본체 설치가 「딸린 것이
    #   없다」로 진다. zip 은 `x64/` · `x86/` · `arm64/` 에 `.appx` 를 든다 — 0 이면 저쪽 꼴이 바뀐 것이니 사람이 본다.
    if (-not $deps.Count) {
      Write-Host '      ! 종속 패키지에서 x64 용을 찾지 못함 — 본체 설치가 실패할 수 있음' `
        -ForegroundColor Yellow
    } else {
      Say-Busy 'winget 종속 패키지' 'install' @("$($deps.Count)개")
    }
    foreach ($d in $deps) {
      # 하나가 져도 다음 것으로 간다 — 더 새것이 깔린 기계는 윈도우가 무는데 그건 「할 일 없음」이다. 삼키지는 않고 이름과
      #   사유를 댄다 — 본체가 지는 가장 흔한 원인이 여기다.
      try { Add-AppxPackage -Path $d.FullName -ErrorAction Stop }
      catch { Write-Host "        ($($d.Name) — $(Say-Why $_))" }
    }
    $depPaths = @($deps | ForEach-Object { $_.FullName })

    $b = Join-Path $work $WingetRelBundle
    $step = "winget 본체를 다운로드하지 못함 ($WingetRelSite/$WingetRelBundle)"
    Say-Get 'winget' @{ name = $WingetRelBundle }
    Get-Download "$WingetRelSite/$WingetRelBundle" $b
    # 깔기는 수백 MB 를 푸는 동안 한 글자도 안 내므로 들어가기 전에 말한다 — 조용하면 사람은 멎은 줄 알고 창을 닫는다.
    Say-Busy 'winget' 'install' @('몇 분 걸릴 수 있음')
    $step = 'winget 본체를 설치하지 못함'
    # 딸린 것을 같이 넘긴다(마이크로소프트가 적어 둔 꼴) — 위에서 하나씩 깐 뒤에도 판 맞추기를 윈도우가 하게 하고, 위 걸음이 다
    #   져도 여기서 한 번 더 선다.
    if ($depPaths.Count) { Add-AppxPackage -Path $b -DependencyPath $depPaths -ErrorAction Stop }
    else                 { Add-AppxPackage -Path $b -ErrorAction Stop }
    Remove-Item $work -Recurse -Force -ErrorAction SilentlyContinue

    if (& $reach) {
      Write-Host '  winget 복구함 (GitHub 최신 릴리스)' -ForegroundColor Green
      $tierSaid = '복구함'
      return $true
    }
    Write-Host '    · 설치했지만 winget 을 찾을 수 없음 — 다음 방법을 시도합니다'
    $tierSaid = '설치했지만 찾지 못함'
  } catch {
    Write-Host "    · $step — $(Say-Why $_)"
    $tierSaid = "실패 — $step"
  } finally { & $tier 'GitHub 릴리스' $tierSaid $tierSw }

  # 마이크로소프트가 적어 둔 길 — PSGallery 의 WinGet 모듈이 스스로 고친다. `-AllUsers` 는 관리자를 타므로, 안 되면 그것 없이
  #   한 번 더 — 제 계정에만 서도 쓸 수 있다.
  $tierSw = [Diagnostics.Stopwatch]::StartNew(); $tierSaid = '실패'
  try {
    Write-Host '    · PowerShell 모듈로 복구를 시도합니다 (PSGallery)'
    # 있으면 안 받는다 — 깔린 모듈을 `-Force` 로 다시 깔면 윈도우가 「쓰는 중이라 못 바꾼다」로 문다.
    if (Get-Module -ListAvailable -Name Microsoft.WinGet.Client) {
      Write-Host '      (모듈이 이미 있음 — 다운로드 건너뜀)'
    } else {
      # 받기가 져도 Repair 로 간다 — Repair 는 모듈만 있으면 서므로, 준비의 실패(프록시의 504 등)가 본 걸음을 막지 않게 갈래를
      #   끊는다.
      $getSw = [Diagnostics.Stopwatch]::StartNew(); $getSaid = '실패'
      try {
        Install-PackageProvider -Name NuGet -Force -ErrorAction Stop | Out-Null
        Install-Module -Name Microsoft.WinGet.Client -Force -Repository PSGallery `
          -ErrorAction Stop | Out-Null
        $getSaid = '받음'
      } catch {
        Write-Host "      (모듈 다운로드 실패 — $(Say-Why $_)) — 기존 모듈로 시도합니다"
      } finally { & $tier 'PowerShell 모듈 중 모듈 받기 (NuGet · PSGallery)' $getSaid $getSw }
    }
    try { Repair-WinGetPackageManager -AllUsers -ErrorAction Stop }
    catch { Repair-WinGetPackageManager -ErrorAction Stop }
    if (& $reach) {
      Write-Host '  winget 복구함 (Repair-WinGetPackageManager)' -ForegroundColor Green
      $tierSaid = '복구함'
      return $true
    }
    Write-Host '    · 모듈은 실행됐지만 winget 을 찾을 수 없음 — 새 창에서는 찾을 수 있음'
    $tierSaid = '실행했지만 찾지 못함'
  } catch {
    Write-Host "    · 모듈로 복구 실패 — $(Say-Why $_)"
  } finally { & $tier 'PowerShell 모듈 Repair-WinGetPackageManager (받기 포함)' $tierSaid $tierSw }

  return $false
}

# 「올릴 것」 표의 글(`$Text`)에 그 앱(`$App` 의 Id · Name)이 걸리나 — 참 · 거짓. Id 가 표에서 잘릴 수 있어 Id 든 이름이든 걸리면
#   참이다(헛되게 한 번 더 묻는 값은 시간뿐이고, 안 물어 낡은 판이 서는 값은 고장이다).
# ⚠ **낱말째 건다 — 글자 조각으로 걸지 않는다.** `-like "*Git*"` 꼴은 `Logitech Options` 한 줄에도 걸려 최신인 Git 을 매번
#   「올릴 것」으로 세운다. 셋 중 하나면 센다:
#   · Id 가 통째로 — 앞뒤가 Id 글자(영숫자·점)가 아니다. `Git.Git` 이 `Git.GitLFS` 에 안 걸린다
#   · 잘린 Id — 표가 `Microsoft.VisualStud…` 처럼 줄였으면 그 앞토막이 우리 Id 의 머리다
#   · 이름 칸 — 줄 첫머리에 이름이 서고 **칸 간격(빈칸 둘 이상)이나 줄임표가 뒤따른다.** 그래서
#     `Git` 은 `GitHub CLI` 에, `Python` 은 `Python Launcher` 에 안 걸린다. 이름 뒤 칸에 잘리지 않은 남의 Id 가 서 있으면 그 줄은
#     같은 이름의 다른 꾸러미다 — `Node.js` 는 `OpenJS.NodeJS` 줄에 안 걸린다. 걸면 깔린 적 없는 우리 Id 를 올리려다 winget 이
#     「깔린 꾸러미 없음」으로 진다
function Test-UpgradeRow([string]$Text, [hashtable]$App) {
  $id   = [regex]::Escape($App.Id)
  $name = [regex]::Escape($App.Name)
  if ($Text -match "(?<![\w.])$id(?![\w.])") { return $true }
  foreach ($m in [regex]::Matches($Text, "(?m)^\s*$name(?:\s{2,}(\S*)|…|\s*$)")) {
    $next = $m.Groups[1].Value
    if ($next -and $next.Contains('.') -and -not $next.EndsWith('…') -and $next -ne $App.Id) { continue }
    return $true
  }
  foreach ($m in [regex]::Matches($Text, '(?<![\w.])([\w.\-+]{8,})…')) {
    if ($App.Id.StartsWith($m.Groups[1].Value, [StringComparison]::OrdinalIgnoreCase)) { return $true }
  }
  return $false
}

# 할 일을 가른다 — 설치 갈래(프로그램 · 데스크탑 앱 · npm CLI · winget CLI · VS Code 확장)가 다 이 한 자리에 묻는다. 갈래마다
#   다른 것은 재는 손과 하는 손뿐이다.
#   받는 것 — `$Installed` 깔렸나(`yes` · `no` · `unmeasured`) · `$Current` 깔린 판 · `$Latest` 최신 판(빈 글자는 「모른다」) ·
#     `$Listed` 맨 앞에서 한 번에 받은 「올릴 것」 목록의 답(`$true` 목록에 있다 · `$false` 목록을 받았는데 없다 · `$null` 못 받았거나
#     그 목록에 안 묻는 갈래) · `$CanAsk` 판을 모를 때 그 도구에 올리기를 물어도 되나(winget `upgrade` 는
#     판을 안 내린다 · npm 은 묻는 것이 곧 다시 받기다) · `$NoUpgrade` 올리기를 안 하는 판(`-NoUpgrade` · 올릴 도구가 없다 · 그 행이
#     안 올린다)
#   내는 것 — `hold` 손대지 않는다(「안 한 걸음」) · `install` 깐다 · `present` 있음 · `latest` 최신 · `upgrade` 올린다 ·
#     `upcheck` 올릴 것이 있는지 모르는 채 묻는다 · `keep` 깔린 것을 두고 노란 줄로 말한다
# ⚠ **`install` 은 `no` 에서만 난다.** 깔린 것 위에 새로 깔면 그 도구 목록의 판으로 간다 — 그 판은 앱이 스스로 올린 판보다 늦을 수
#   있어 앱을 내린다. 모르는 값도 `hold` 다.
# ⚠ **판을 모르는 것은 「다르다」가 아니다.** 빈 판을 다르다로 읽으면 npm 은 매 실행 다시 받는다 — 두 판을 다 알 때만 견준다.
function Get-InstallAction([string]$Installed, [string]$Current, [string]$Latest, $Listed, [bool]$CanAsk, [bool]$NoUpgrade) {
  if ($Installed -eq 'no')  { return 'install' }
  if ($Installed -ne 'yes') { return 'hold' }
  if ($NoUpgrade)           { return 'present' }
  if ($null -ne $Listed)    { if ($Listed) { return 'upgrade' } else { return 'latest' } }
  if ($Current -and $Latest) {
    # 깔린 판 글자는 꼴이 셋이다 — `2.1.273 (Claude Code)` · `codex-cli 0.154.0` · `0.60.0`. 그래서 등호로 못 재고 「깔린 글자가
    #   최신 판을 낱말로 품나」로 잰다. 경계를 `\b` 로 안 잡는다 — 점을 경계로 쳐서 `1.2.1.273` 이 `2.1.273` 을 품은 것이 된다.
    if ($Current -match "(?<![\w.])$([regex]::Escape($Latest))(?![\w.])") { return 'latest' }
    # 깔린 판이 같거나 높으면 올리지 않는다 — 최신 판을 내는 쪽이 판을 되돌렸을 때 내려 깔지 않게. 둘 중 하나라도 판으로 못 읽으면
    #   위의 낱말 대조만 든다.
    $c = ConvertTo-Ver $Current
    $l = ConvertTo-Ver $Latest
    if ($c -and $l -and $c -ge $l) { return 'latest' }
    return 'upgrade'
  }
  if ($CanAsk) { return 'upcheck' }
  return 'keep'
}

# 판 글자에서 `n.n[.n[.n]]` 첫 토막을 `[version]` 으로 — 못 읽으면 `$null`. 글자 꼴은 도구마다 다르다(`2.1.273 (Claude Code)` ·
#   `codex-cli 0.154.0` · `v22.11.0` · `git version 2.47.1.windows.1`). 앞뒤가 숫자 · 점이 아닌 자리만 잡아 `1.2.1.273` 의 꼬리를
#   따로 떼지 않는다. 세 마디 판 뒤에 낱말 하나와 수가 붙은 꼴(`2.47.1.windows.2` — 같은 바탕 판의 다시 지은 판)은 그 수를 넷째 마디로
#   읽는다 — 벤더가 같은 판을 `2.47.1.2` 로 내므로, 떼고 읽으면 다시 지은 판(대개 보안 고침)을 영영 안 올리거나 늘 다시 깐다.
function ConvertTo-Ver([string]$Text) {
  if ($Text -match '(?<![\d.])(\d+\.\d+\.\d+)\.[A-Za-z]+\.(\d+)(?![\d.])') {
    try { return [version]"$($Matches[1]).$($Matches[2])" } catch { }
  }
  if ($Text -match '(?<![\d.])(\d+(?:\.\d+){1,3})(?!\.?\d)') {
    try { return [version]$Matches[1] } catch { }
  }
  return $null
}

# 맨 앞에서 한 번에 받은 「올릴 것」 목록(`$upgradable`)의 답 — `$null` 은 목록을 못 받았다는 뜻이라 「없다」로 안 읽는다.
function Get-Listed([string]$Id) {
  if ($null -eq $upgradable) { return $null }
  return ($upgradable -contains $Id)
}

# winget 으로 올린다 — 할 일이 `upgrade` · `upcheck` 일 때 winget 갈래(프로그램 · 데스크탑 앱 · winget CLI)가 부른다. `$Act` 가
#   걸음 줄의 낱말이다. `upgrade` 만 부르고 `install` 은 안 부른다 — winget `upgrade` 는 깔린 판보다 낮은 판으로 안 간다.
# ⚠ **종료코드를 판정에 안 쓴다** — 올릴 것이 없어도 winget 은 0 이 아닌 값을 낸다. 올랐나는 앞뒤 판이 가른다(`Write-UpgradeResult`).
function Invoke-WingetUpgrade([string]$Label, [string]$Id, [string]$Source, [string]$Act, [string[]]$Notes = @()) {
  Say-Busy $Label $Act (@('winget') + $Notes)
  $log = [System.IO.Path]::GetTempFileName()
  Invoke-Logged 'winget' (@('upgrade','--id',$Id,'--source',$Source) + $WGOpts) $log | Out-Null
  Remove-Item $log -ErrorAction SilentlyContinue
}

# 행의 글자 칸에 판 줄을 채운다 — 행(표 · 목록 안까지 내려간다)의 글자에 든 `{line}` 은 `$Line`(`3.14`)으로, `{line_nodot}` 은 점을 뺀
#   글자(`314` — CPython 의 `py_version_nodot` 꼴)로 바꾼다. 받은 마디를 그 자리에서 고치고 그 마디를 낸다. 「준비」의 「판 줄」 칸이 부른다.
function Set-RowLine($Node, [string]$Line) {
  if ($Node -is [string]) { return $Node.Replace('{line_nodot}', $Line.Replace('.', '')).Replace('{line}', $Line) }
  if ($Node -is [hashtable]) { foreach ($k in @($Node.Keys)) { $Node[$k] = Set-RowLine $Node[$k] $Line }; return $Node }
  if ($Node -is [array]) { return , @(foreach ($x in $Node) { Set-RowLine $x $Line }) }
  return $Node
}

# 행의 길 목록 — `Ways` 를 안 적은 행은 winget 하나다(`$Apps` 머리의 「길 목록」). 부르는 쪽은 `@(…)` 로 받는다.
function Get-RowWays($Row) {
  $w = @($Row.Ways | Where-Object { $_ })
  if ($w.Count) { return $w }
  return @(@{ Via = 'winget' })
}

# 이 행이 지금 탈 벤더 길 — 길 목록에서 판을 읽는 벤더 길(`Read` 가 든 것) 가운데 이 PC 에서 탈 수 있는 첫 길을 낸다. 없으면 `$null`
#   이고 부르는 쪽은 winget 으로 간다. x64 가 아니면 어느 길도 안 탄다 — 기계의 판은 `PROCESSOR_ARCHITEW6432` 가 먼저다(32 비트
#   파워셸에서는 `PROCESSOR_ARCHITECTURE` 가 x86 으로 보인다).
#   · 깔 때(`$Installed` 가 `yes` 가 아니거나 행에 `Cmd` 가 없다) — 기계 범위 행(`Scope='machine'`)은 승격 문의 답으로 길을 가른다. 승격이
#     안 설 때만 타는 길(`NoElevation`)은 `denied` 에서만, 나머지 길(기계 범위 설치본)은 `denied` 가 아닐 때만 탄다 — 한 PC 의 사본이 두
#     범위로 갈리지 않게. 그 밖의 행은 첫 길이다. 자리를 모르는 데스크탑 앱도 이 가름을 탄다
#   · 깔린 것 위(`Cmd` 가 서는 자리) — 그 자리가 길의 `Over`(그 길의 설치본이 서는 폴더들) 밑일 때만 탄다. `Over` 를 안 든 길은 사용자
#     범위(`%LOCALAPPDATA%` 밑)이고, 앱 실행 별칭 자리(`…\Microsoft\WindowsApps\` — 스토어 꼴 앱)는 뺀다. 설치본은 제가 서는 자리의 사본만
#     제자리로 올리고, 다른 자리에 깔린 것 위에 돌리면 두 벌이 된다. `Over` 자리가 링크면 안 탄다. 승격 문은 부르는 쪽이 지난다.
function Get-VendorWay($Row, [string]$Installed = '') {
  $arch = if ($env:PROCESSOR_ARCHITEW6432) { $env:PROCESSOR_ARCHITEW6432 } else { $env:PROCESSOR_ARCHITECTURE }
  if ($arch -ne 'AMD64') { return $null }
  $ways = @(Get-RowWays $Row | Where-Object { $_.Via -eq 'vendor' -and $_.Read })
  if (-not $ways.Count) { return $null }
  if ($Installed -ne 'yes' -or -not $Row.Cmd) {
    $denied = $null
    foreach ($w in $ways) {
      if ($w.NoElevation -or $Row.Scope -eq 'machine') {
        if ($null -eq $denied) { $denied = (Get-ElevationGo (Read-ElevationState) (Test-Attended)) -eq 'denied' }
        if ([bool]$w.NoElevation -ne $denied) { continue }
      }
      return $w
    }
    return $null
  }
  $src = "$((Get-Command $Row.Cmd -ErrorAction SilentlyContinue | Select-Object -First 1).Source)"
  if (-not $src) { return $null }
  foreach ($w in $ways) {
    if ($w.Over) {
      foreach ($o in @($w.Over)) {
        $od = [Environment]::ExpandEnvironmentVariables("$o").TrimEnd('\')
        if ($src -notlike "$od\*") { continue }
        # 그 자리가 링크면 판 관리자(nvm-windows 따위)가 판마다 갈아 끼우는 자리라 타지 않는다 — 설치본을 돌리면 그 관리자의 판을 덮는다
        $it = Get-Item -LiteralPath $od -Force -ErrorAction SilentlyContinue
        if ($it -and ($it.Attributes -band [IO.FileAttributes]::ReparsePoint)) { continue }
        return $w
      }
    } elseif ($src -like "$env:LOCALAPPDATA\*" -and $src -notlike '*\Microsoft\WindowsApps\*') { return $w }
  }
  return $null
}

# 벤더에 한 번 묻는다 — 받지 않는다. 내는 것 `@{ Code; Location; Text }` — `Code` 는 HTTP 상태(못 물었으면 0) · `Location` 은 넘김 주소
#   (넘김을 따라가지 않는다 — 판은 넘김 주소에서 읽는다) · `Text` 는 `-Body` 일 때 200 의 몸통 앞 `$VendorPageMax` 바이트(UTF-8)다. `-Body`
#   가 아니면 HEAD 다. 한 번에 `$VendorHeadCap` 초 — 넘기면 못 물은 것이다.
function Invoke-VendorAsk([string]$Url, [switch]$Body) {
  $o = @{ Code = 0; Location = ''; Text = '' }
  $res = $null
  try {
    $req = [Net.HttpWebRequest]::Create($Url)
    $req.AllowAutoRedirect = $false
    $req.Method = if ($Body) { 'GET' } else { 'HEAD' }
    $req.UserAgent = 'PAISetup'
    $req.Timeout = $VendorHeadCap * 1000
    $req.ReadWriteTimeout = $VendorHeadCap * 1000
    try { $res = $req.GetResponse() } catch [Net.WebException] { $res = $_.Exception.Response }
    # HEAD 를 안 받는 자리(405 — Claude 의 MSIX 넘김)는 GET 으로 한 번 더 묻는다. 넘김(30x)은 몸 없이 오고 몸은 200 일 때만 읽는다
    if (-not $Body -and $res -and [int]$res.StatusCode -eq 405) {
      $res.Close(); $res = $null
      $req = [Net.HttpWebRequest]::Create($Url)
      $req.AllowAutoRedirect = $false
      $req.Method = 'GET'
      $req.UserAgent = 'PAISetup'
      $req.Timeout = $VendorHeadCap * 1000
      $req.ReadWriteTimeout = $VendorHeadCap * 1000
      try { $res = $req.GetResponse() } catch [Net.WebException] { $res = $_.Exception.Response }
    }
    if (-not $res) { return $o }
    $o.Code = [int]$res.StatusCode
    $o.Location = [string]$res.Headers['Location']
    if ($Body -and $o.Code -eq 200) {
      $in = $res.GetResponseStream()
      $buf = New-Object byte[] $VendorPageMax
      $got = 0
      while ($got -lt $buf.Length -and ($n = $in.Read($buf, $got, $buf.Length - $got)) -gt 0) { $got += $n }
      $o.Text = [Text.Encoding]::UTF8.GetString($buf, 0, $got)
    }
  } catch { } finally { if ($res) { $res.Close() } }
  return $o
}

# 벤더의 지금 최신 판과 그 판을 받을 주소 — 길(`$Way`)의 `Read` 꼴로 읽는다(`$Apps` 머리의 「길 목록」). 내는 것 `@{ Ver; Url; Sha512 }` —
#   `Ver` 가 비면 판을 못 읽은 것이고(부르는 쪽이 winget 목록으로 물러선다), `Url` 이 비면 받을 주소도 모른다. `redirect` 는 판을 못 읽어도
#   받을 주소(`Url` 그대로)는 안다. `Sha512` 는 피드 · 판 목록이 댄 지문(base64)이고, `index` 꼴과 `Sums` 를 든 `github` 꼴은 `Sha256`(16진)을 더 낸다. 받을 주소를 못 지은 꼴(`listing` · `feed` · `github` · `pointer`)은 판도
#   비운다 — 판만 읽고 못 받는 길로 올리기를 가르면 회차마다 받으러 나갔다 진다.
# 판은 `n.n.n[.n]` 첫 토막이다 — 넘김 주소에서는 경로만 읽는다(호스트에는 판이 없고 경로의 지문(16진)에는 점이 없다).
# 이 손은 앱 이름을 모른다 — 새 앱은 꼴이 맞으면 행 하나로 선다. 망에 묻는 것은 `Invoke-VendorAsk` 하나다.
function Get-VendorLatest($Way) {
  $found = @{ Ver = ''; Url = ''; Sha512 = '' }
  $verIn = { param([string]$Text) if ($Text -match '(?<![\d.])(\d+(?:\.\d+){2,3})(?!\.?\d)') { $Matches[1] } else { '' } }
  switch ("$($Way.Read)") {
    'redirect' {
      $found.Url = $Way.Url
      $a = Invoke-VendorAsk $Way.Url
      if ($a.Location) { try { $found.Ver = & $verIn (New-Object Uri ([Uri]$Way.Url), $a.Location).AbsolutePath } catch { } }
      if ($Way.Sibling) {
        $found.Url = ''
        if ($found.Ver) {
          try {
            $at = (New-Object Uri ([Uri]$Way.Url), $a.Location).GetLeftPart('Path')
            $sib = $at -replace '\.[^./]+$', "$($Way.Sibling)"
            if ($sib -ne $at) { $found.Url = $sib }
          } catch { }
        }
        if (-not $found.Url) { $found.Ver = '' }
      }
    }
    'pointer' {
      # 벤더가 최신 설치본의 주소를 글로 낸다(`Pointer` 의 첫 줄). 판은 그 주소의 파일 이름에서 읽는다 — 경로의 앞 마디(태그
      #   `v2.56.1.windows.2`)에서 읽으면 다시 지은 판의 넷째 마디(`2.56.1.2` 의 `2`)를 잃어 그 판을 영영 안 올린다. 깔린 판
      #   (`2.56.1.windows.2`)은 `ConvertTo-Ver` 가 같은 네 마디로 읽는다. https 주소가 아니면 둘 다 비운다
      $a = Invoke-VendorAsk $Way.Pointer -Body
      $u = "$(@("$($a.Text)" -split "`r?`n" | Where-Object { "$_".Trim() })[0])".Trim()
      if ($u -like 'https://*') {
        try { $ver = & $verIn ([Uri]$u).Segments[-1]; if ($ver) { $found.Ver = $ver; $found.Url = $u } } catch { }
      }
    }
    'github' {
      # 태그는 넘김 주소의 끝마디다(`…/releases/tag/v26.09.0-0`). `{tag}` 는 머리 `v` 를 뗀 글자다 — 자산 이름이 그 꼴이다.
      #   `Sums` 를 든 길은 같은 릴리스의 SHA-256 목록 자산에서 받을 자산의 줄이 지문이다 — 그 줄이 없으면 판도 비운다
      $a = Invoke-VendorAsk "https://github.com/$($Way.Repo)/releases/latest"
      if ($a.Location -match '/releases/tag/([^/?#]+)$') {
        $tag = [Uri]::UnescapeDataString($Matches[1])
        $ver = & $verIn $tag
        # 두 마디 판만 내는 릴리스(pandoc `3.15`)는 태그가 통째로 판일 때만 받는다 — 경로 · 이름 속의 두 마디 토막은 판이 아닐 수 있다
        if (-not $ver -and $tag -match '^v?(\d+\.\d+)$') { $ver = $Matches[1] }
        $bare = $tag -replace '^v', ''
        $asset = $Way.Asset.Replace('{tag}', $bare)
        $sha = ''
        if ($ver -and $Way.Sums) {
          # 자산 주소는 저장 자리로 넘긴다 — 묻는 손은 넘김을 안 따라가니 https 로 넘기는 한 번만 따라간다
          $sums = Invoke-VendorAsk "https://github.com/$($Way.Repo)/releases/download/$tag/$($Way.Sums.Replace('{tag}', $bare))" -Body
          if ($sums.Code -ge 300 -and $sums.Code -lt 400 -and "$($sums.Location)" -like 'https://*') { $sums = Invoke-VendorAsk $sums.Location -Body }
          if ($sums.Text -match "(?m)^([0-9a-fA-F]{64})\s+\*?$([regex]::Escape($asset))\s*$") { $sha = $Matches[1].ToUpperInvariant() } else { $ver = '' }
        }
        if ($ver) {
          $found.Ver = $ver
          $found.Url = "https://github.com/$($Way.Repo)/releases/download/$tag/$asset"
          if ($sha) { $found.Sha256 = $sha }
        }
      }
    }
    'listing' {
      # 판 폴더(`href="n.n.n/"`)를 판 줄(`Line` — `3.14`)로 거르고 높은 판부터 `$VendorListTries` 개만 받을 파일이 있나 묻는다. 판 줄을 판으로
      #   못 읽으면(채우지 못한 `{line}`) 묻지 않는다 — 거르지 않으면 다른 줄의 판을 고른다.
      $line = $null
      if ($Way.Line) { try { $line = [version]"$($Way.Line)" } catch { return $found } }
      $a = Invoke-VendorAsk $Way.List -Body
      $vers = @([regex]::Matches($a.Text, 'href="(\d+\.\d+\.\d+)/"') | ForEach-Object { [version]$_.Groups[1].Value } |
                Where-Object { -not $line -or ($_.Major -eq $line.Major -and $_.Minor -eq $line.Minor) } | Sort-Object -Descending -Unique)
      foreach ($v in @($vers | Select-Object -First $VendorListTries)) {
        $u = $Way.Url.Replace('{ver}', "$v")
        $code = (Invoke-VendorAsk $u).Code
        if ($code -eq 200 -or ($code -ge 300 -and $code -lt 400)) { $found.Ver = "$v"; $found.Url = $u; break }
      }
    }
    'feed' {
      # electron-builder 의 `latest-*.yml` — 머리의 `version:`, `files:` 의 첫 `- url:` 과 그 항목의 `sha512:`(들여 쓴 줄). 주소가 이름뿐이면
      #   피드 자리에 잇는다
      $a = Invoke-VendorAsk $Way.Feed -Body
      $ver = ''; $url = ''; $sha = ''
      foreach ($l in @($a.Text -split "`r?`n")) {
        if (-not $ver -and $l -match '^version:\s*[''"]?([^''"\s]+)') { $ver = & $verIn $Matches[1] }
        elseif (-not $url -and $l -match '^\s*-\s*url:\s*[''"]?([^''"\s]+)') { $url = $Matches[1] }
        elseif ($url -and -not $sha -and $l -match '^\s+sha512:\s*[''"]?([^''"\s]+)') { $sha = $Matches[1] }
      }
      if ($ver -and $url) {
        try {
          $found.Url = (New-Object Uri ([Uri]$Way.Feed), $url).AbsoluteUri
          $found.Ver = $ver
          $found.Sha512 = $sha
        } catch { }
      }
    }
    'manifest' {
      # 앱의 판 목록 JSON — `version` · `url` · `sha512`(16진 128 자). 지문은 피드와 같은 꼴(base64)로 바꿔 울타리가 한 자로 잰다.
      #   셋 가운데 하나라도 비거나 꼴이 아니면 판도 비운다 — 지문 없이 받는 길을 열지 않는다
      $a = Invoke-VendorAsk $Way.Manifest -Body
      $j = $null
      try { $j = ConvertFrom-Json -InputObject $a.Text -ErrorAction Stop } catch { }
      $hex = "$($j.sha512)"
      if ($j -and "$($j.url)" -like 'https://*' -and $hex -match '^[0-9a-fA-F]{128}$') {
        $ver = & $verIn "$($j.version)"
        if ($ver) {
          $bytes = New-Object byte[] 64
          for ($i = 0; $i -lt 64; $i++) { $bytes[$i] = [Convert]::ToByte($hex.Substring($i * 2, 2), 16) }
          $found.Ver = $ver
          $found.Url = "$($j.url)"
          $found.Sha512 = [Convert]::ToBase64String($bytes)
        }
      }
    }
    'index' {
      # 항목을 글자로 떼어 읽는다 — 목록이 읽는 끝(`$VendorPageMax`)보다 길어 몸통 전체는 JSON 으로 안 풀린다. 항목 안에는 중괄호가 없다.
      #   맨 앞 항목은 대개 LTS 가 아닌 새 판(시험판 포함)이라 `lts` 로 거른다. 지문을 못 읽으면 판도 비운다 — 지문 없이 받는 길을 열지 않는다
      $a = Invoke-VendorAsk $Way.Index -Body
      foreach ($m in [regex]::Matches($a.Text, '\{[^{}]*\}')) {
        $e = $null
        try { $e = ConvertFrom-Json -InputObject $m.Value -ErrorAction Stop } catch { continue }
        if (-not $e.lts -or @($e.files) -notcontains $Way.File) { continue }
        $ver = & $verIn "$($e.version)"
        if (-not $ver) { continue }
        $url = $Way.Url.Replace('{ver}', $ver)
        $sums = Invoke-VendorAsk $Way.Sums.Replace('{ver}', $ver) -Body
        $name = [regex]::Escape(($url -split '/')[-1])
        if ($sums.Text -match "(?m)^([0-9a-fA-F]{64})\s+\*?$name\s*$") {
          $found.Ver = $ver
          $found.Url = $url
          $found.Sha256 = $Matches[1].ToUpperInvariant()
        }
        break
      }
    }
  }
  return $found
}

# 미러 여러 곳의 받기 빠르기를 한꺼번에 잰다 — 곳마다 앞 `$VendorMirrorProbe` 바이트를 동시에 받아 보고, 내는 것은 받은 주소의 차례
#   그대로 곳마다 초당 바이트다(못 받았으면 0). 마감은 하나다 — 띄운 때부터 `$VendorMirrorCap` 초가 지나면 덜 받은 곳도 그때까지 받은
#   양으로 잰다. 곳마다의 초는 그 곳이 끝난 때(다 받았다 · 졌다 · 마감)까지다. https 로 물은 것이 http 로 넘겨지면 0 이다(`Get-Download`
#   와 같은 자).
# 한 스레드에서 돈다 — 곳마다 응답 머리(`GetResponseAsync`)와 읽기(`ReadAsync`)를 띄워 두고 짧은 틈마다 끝난 것만 거둬 다음 읽기를
#   띄운다. 곳마다 차례로 재면 느린 곳마다 마감을 다 써 잰 곳의 수만큼 늘어난다.
function Measure-VendorMirrors([string[]]$Urls) {
  $sw = [Diagnostics.Stopwatch]::StartNew()
  $ps = @(foreach ($u in $Urls) {
    $p = @{ Url = $u; Req = $null; Head = $null; Res = $null; In = $null; Read = $null; Got = 0; Sec = 0.0; Done = $false; Bad = $false
            Buf = (New-Object byte[] 65536) }
    try {
      $p.Req = [Net.HttpWebRequest]::Create($u)
      $p.Req.UserAgent = 'PAISetup'
      $p.Req.AddRange(0, [int]$VendorMirrorProbe - 1)
      $p.Head = $p.Req.GetResponseAsync()
    } catch { $p.Done = $true; $p.Bad = $true }
    $p
  })
  try {
    while ($sw.Elapsed.TotalSeconds -lt $VendorMirrorCap -and @($ps | Where-Object { -not $_.Done }).Count) {
      foreach ($p in $ps) {
        if ($p.Done) { continue }
        try {
          # 끝난 읽기는 이 틈에 다 비운다 — 틈마다 읽기 하나만 거두면 잰 빠르기가 회선이 아니라 틈의 길이에 묶인다
          while ($true) {
            if (-not $p.Res) {
              if (-not $p.Head.IsCompleted) { break }
              if ("$($p.Head.Status)" -ne 'RanToCompletion') { $p.Bad = $true; throw '응답 머리를 받지 못함' }
              $p.Res = $p.Head.Result
              if ($p.Url -like 'https:*' -and $p.Res.ResponseUri.Scheme -ne 'https') { $p.Bad = $true; throw 'http 로 넘겨짐' }
              $p.In = $p.Res.GetResponseStream()
            } else {
              if (-not $p.Read.IsCompleted) { break }
              if ("$($p.Read.Status)" -ne 'RanToCompletion') { throw '읽다 끊김' }
              $k = [int]$p.Read.Result
              $p.Got += [Math]::Max(0, $k)
              if ($k -le 0 -or $p.Got -ge $VendorMirrorProbe) { $p.Done = $true; $p.Sec = $sw.Elapsed.TotalSeconds; break }
            }
            $p.Read = $p.In.ReadAsync($p.Buf, 0, $p.Buf.Length)
          }
        } catch { $p.Done = $true; $p.Sec = $sw.Elapsed.TotalSeconds }
      }
      # 다음 틈은 걸린 일 하나가 끝나는 대로 연다(길어야 20ms)
      $wait = @(foreach ($p in $ps) { if (-not $p.Done) { if ($p.Res) { $p.Read } else { $p.Head } } }) | Where-Object { $_ }
      if ($wait) { [void][Threading.Tasks.Task]::WaitAny([Threading.Tasks.Task[]]@($wait), 20) }
    }
  } finally {
    foreach ($p in $ps) {
      if (-not $p.Done) { $p.Sec = $sw.Elapsed.TotalSeconds }
      try { if ($p.Req) { $p.Req.Abort() } } catch { }
      try { if ($p.Res) { $p.Res.Close() } } catch { }
    }
  }
  return @(foreach ($p in $ps) { if (-not $p.Bad -and $p.Got -gt 0 -and $p.Sec -gt 0) { [double]($p.Got / $p.Sec) } else { 0.0 } })
}

# 받을 곳을 미러에서 고른다 — 받을 주소(`$Url`)의 Metalink(`<주소>.meta4`)에서 원본 지문(SHA-256)과 순위대로 선 https 미러를 읽고, 앞
#   `$VendorMirrorTries` 곳의 빠르기를 한꺼번에 재(`Measure-VendorMirrors`) 가장 빠른 곳을 낸다. 내는 것 `@{ Url; Sha256; Speed; Tried }` — 목록을
#   못 읽었거나, 지문이 없거나, 잰 곳이 다 0 이면 `$null` 이다(부르는 쪽이 다음 길로 간다). 지문이 없으면 고르지 않는다 — 미러의 파일을
#   원본과 맞출 자가 그것뿐이다.
#   목록 읽기부터 고르기까지 걸린 초와 곳마다의 빠르기를 세부 기록에 한 줄로 남긴다(`Add-RunSpan`) — 재기만 하고 고르는 것은 안 바꾼다.
#   사내 VDI 맨바닥에서 「CLI」 걸음의 받기 앞 몫을 가른다.
function Get-VendorMirror([string]$Url) {
  $sw = [Diagnostics.Stopwatch]::StartNew()
  $best = $null; $seen = @(); $said = '미러 순위나 원본 해시를 읽지 못함'
  try {
    $a = Invoke-VendorAsk "$Url.meta4" -Body
    if ($a.Code -ne 200 -or $a.Text -notmatch '<hash type="sha-256">([0-9a-fA-F]{64})</hash>') { return $null }
    $sha = $Matches[1].ToLowerInvariant()
    $urls = @([regex]::Matches($a.Text, '<url\b[^>]*\bpriority="(\d+)"[^>]*>(https://[^<]+)</url>') |
              Sort-Object { [int]$_.Groups[1].Value } | ForEach-Object { [Net.WebUtility]::HtmlDecode($_.Groups[2].Value) } |
              Select-Object -First $VendorMirrorTries)
    $speeds = @(Measure-VendorMirrors $urls)
    for ($i = 0; $i -lt $urls.Count; $i++) {
      $u = $urls[$i]; $bps = $speeds[$i]
      $seen += '{0} {1:N1} MB/s' -f $(try { ([Uri]$u).Host } catch { $u }), ($bps / 1MB)
      if ($bps -gt 0 -and (-not $best -or $bps -gt $best.Speed)) { $best = @{ Url = $u; Sha256 = $sha; Speed = $bps; Tried = $urls.Count } }
    }
    $said = if ($best) { "고름 $(try { ([Uri]$best.Url).Host } catch { $best.Url })" } else { '잰 곳이 모두 응답 없음' }
    return $best
  } finally {
    try { Add-RunSpan "미러 빠르기 재기 — $(($Url -split '/')[-1]) · $($seen.Count)곳 ($($seen -join ', '))" $said $sw.Elapsed.TotalSeconds } catch { }
  }
}

# 받은 파일이 그 벤더의 것인가 — 맞으면 빈 글자, 아니면 어긋난 까닭. 길(`$Way`)이 울타리 하나를 꼭 든다( — winget 의 지문 대신
#   서는 울타리):
#   · `Signer` — Authenticode 서명이 유효하고 서명자 인증서의 CN 이 그 이름일 때만 맞다
#   · `Unsigned` — 서명이 없는 배포라고 행이 까닭을 적은 길. 받은 주소가 https 일 때만 맞다(넘김이 http 로 내려앉으면 받는 손이 던진다 ·
#     `Get-Download`)
#   피드가 지문을 댔으면(`$Found.Sha512`) 받은 파일의 SHA512 도, Metalink · SHA-256 목록이 댔으면(`$Found.Sha256`) SHA-256 도 같아야 한다. 울타리를
#   안 든 길은 어긋난 것이다.
function Test-VendorFence([string]$Path, $Way, $Found) {
  if ($Way.Signer) {
    try { $sig = Get-AuthenticodeSignature -LiteralPath $Path } catch { return "서명을 읽지 못함 — $(Say-Why $_)" }
    $cn = if ("$($sig.SignerCertificate.Subject)" -match '^CN=(?:"([^"]+)"|([^,]+))') { "$($Matches[1])$($Matches[2])" } else { '' }
    if ("$($sig.Status)" -ne 'Valid') { return "서명 상태가 $($sig.Status)" }
    if ($cn -ne $Way.Signer) { return "서명자가 $(if ($cn) { $cn } else { '(없음)' }) — $($Way.Signer) 이어야 함" }
  } elseif ($Way.Unsigned) {
    if ("$($Found.Url)" -notlike 'https://*') { return "서명 없는 다운로드인데 주소가 https 가 아님 ($($Found.Url))" }
  } else {
    return '행에 울타리(서명자 · 서명 없는 까닭)가 없다'
  }
  if ($Found.Sha512) {
    $got = ''
    try {
      $fs = [IO.File]::OpenRead($Path)
      try { $got = [Convert]::ToBase64String([Security.Cryptography.SHA512]::Create().ComputeHash($fs)) } finally { $fs.Dispose() }
    } catch { return "해시를 계산하지 못함 — $(Say-Why $_)" }
    if ($got -cne $Found.Sha512) { return '받은 파일의 SHA512 가 피드의 값과 다름' }
  }
  if ($Found.Sha256) {
    $got = ''
    try { $got = (Get-FileHash -LiteralPath $Path -Algorithm SHA256).Hash } catch { return "해시를 계산하지 못함 — $(Say-Why $_)" }
    if ($got -ne $Found.Sha256) { return '받은 파일의 SHA-256 이 원본 서버의 값과 다름' }
  }
  return ''
}

# ── 막 쓴 실행 파일 — **백신 검사가 잠시 쥔 동안은 기다린다** ──────────────────────────
# 실시간 검사(V3 따위)는 막 쓰인 서명 없는 실행 파일을 검사하는 몇 초 동안 그 파일의 실행을 접근 거부(Win32 5)로 막고, 그 파일이 든
#   폴더의 이름 바꾸기를 접근 거부나 사용 중(공유 위반 32)으로 막는다. 벤더 길(`Install-VendorZip` · `Install-VendorExe`)이 막 풀거나 둔
#   실행 파일을 띄워 재고(`Measure-FreshRuns`) 고정 자리로 옮기는(`Move-FreshDir`) 두 손이 그 두 까닭일 때만 다시 해 본다 — 다른 실패는
#   지금처럼 바로 진다. 한 손이 기다리는 끝(간격 × (판 수 − 1) — 14초)은 「도나」 한 번의 한도(`$ProbeCap`)보다 짧게 둔다 — 그보다 오래
#   쥐면 멎은 것과 못 가르고, 진 판은 다음 길(winget — 받고 까는 데 몇 분)이 받으니 기다림을 더 늘려 얻는 것이 적다.
$VendorLockTries = 8
$VendorLockGapMs = 2000

# 진 것이 잠김(접근 거부 5 · 공유 위반 32)인가 — 오류 기록이나 예외를 받아 안쪽 사슬을 다 본다. 띄우기(`Win32Exception`)는 그 번호로,
#   파일 · 폴더 손(`IOException` · `UnauthorizedAccessException`)은 HRESULT 의 Win32 꼴(0x8007xxxx)의 아래 토막으로 가린다.
function Test-LockedFileError($Err) {
  for ($e = $(if ($Err -is [Management.Automation.ErrorRecord]) { $Err.Exception } else { $Err }); $e; $e = $e.InnerException) {
    $code = if ($e -is [ComponentModel.Win32Exception]) { $e.NativeErrorCode }
            elseif (($e.HResult -band 0xFFFF0000) -eq 0x80070000) { $e.HResult -band 0xFFFF }
            else { -1 }
    if ($code -eq 5 -or $code -eq 32) { return $true }
  }
  return $false
}

# 한 번 해 보는 손(`$Try` — 섰으면 `$null`, 졌으면 진 것 하나를 낸다)을 잠김일 때만 `$VendorLockGapMs` 뒤 다시 부르고, `$VendorLockTries`
#   판까지 간다. 마지막 판의 답을 낸다. 처음 잠겼을 때 한 줄을 남긴다 — 그 몇 초의 침묵을 멎음으로 읽지 않게.
function Invoke-UntilUnlocked([string]$What, [scriptblock]$Try) {
  for ($i = 1; ; $i++) {
    $err = & $Try
    if (-not $err -or $i -ge $VendorLockTries -or -not (Test-LockedFileError $err)) { return $err }
    if ($i -eq 1) {
      Write-Host ('      · {0} — 파일이 잠겨 있음 (백신 검사 중일 수 있음) · {1}초 간격으로 {2}번까지 다시 시도' -f $What, ($VendorLockGapMs / 1000), ($VendorLockTries - 1)) -ForegroundColor DarkGray
    }
    Start-Sleep -Milliseconds $VendorLockGapMs
  }
}

# 막 쓴 실행 파일이 도나(`Measure-Runs` 의 세 값) — 띄우기가 잠김으로 졌으면 풀릴 때까지 다시 띄운다. 띄우기의 예외는 `Measure-Runs` 가
#   부른 울타리 손이 `$script:ProbeLaunch` 에 남긴다.
function Measure-FreshRuns([string]$Cmd, [string]$Arg) {
  $box = @{ Runs = '' }
  $null = Invoke-UntilUnlocked '새 버전의 첫 실행' {
    $box.Runs = Measure-Runs $Cmd $Arg
    if ($box.Runs -eq 'unmeasured' -and $script:ProbeLaunch) { $script:ProbeLaunch.Err } else { $null }
  }
  return $box.Runs
}

# 막 쓴 사본의 폴더를 고정 자리로 옮긴다 — 섰으면 `$null`, 졌으면 그 오류 기록이다. 통째 이름 바꾸기(`[IO.Directory]::Move`)다 —
#   `Move-Item` 은 이름 바꾸기가 지면 파일을 하나씩 옮기다 걸린 자리에서 멈춰 반쯤 옮긴 사본을 고정 자리에 남기고, 그 뒤 다시 옮기면 그
#   안으로 들어간다.
function Move-FreshDir([string]$From, [string]$To) {
  return Invoke-UntilUnlocked '새 버전을 그 위치로 옮기기' { try { [IO.Directory]::Move($From, $To); $null } catch { $_ } }
}

# 벤더 zip 을 고정 자리(`$Way.Unzip.Dir`)에 갈아 끼운다 — 내는 것 `@{ Rc; Why }`(`Rc` 0 이면 새 사본이 섰고 돈다 · `$null` 이면 `Why` 가
#   까닭). 곁 자리(`<Dir>.new-*`)에 풀고, 그 안의 판 폴더(`Root` 의 `{ver}` 틀 · 없으면 푼 자리 자체)에서 행의 명령(`PathDir` 자리의 `Cmd` · 행의 `Arg`)이 도는 것을
#   잰 뒤에만 기존 자리를 곁(`<Dir>.old-*`)으로 비키고 판 폴더를 그 이름으로 옮긴다 — 같은 볼륨이라 이름 바꾸기다. 못 돌거나 못 비키면
#   기존 사본을 그대로 둔다 — 재기와 옮기기는 백신 검사가 막 쓴 실행 파일을 쥔 동안 기다린다(`Measure-FreshRuns` · `Move-FreshDir`).
#   남은 곁 자리는 우리 이름이므로 먼저 걷는다. 길이 `Unzip.Write` 를 들면 재기 전에 그 파일들을 판 폴더 안에
#   쓴다 — 못 쓰면 기존 사본을 그대로 둔다. 행의 `PathDir` 는 `Dir` 이거나 그 밑이어야 한다 — 그 자리를
#   새 사본 안에서 잰다(판 폴더에 실행 파일이 바로 든 zip 은 `PathDir` 가 `Dir` 다).
function Install-VendorZip([string]$Zip, $Row, $Way, $Found) {
  $dir = [Environment]::ExpandEnvironmentVariables("$($Way.Unzip.Dir)").TrimEnd('\')
  $bin = [Environment]::ExpandEnvironmentVariables("$($Row.PathDir)").TrimEnd('\')
  $atDir = $bin -ieq $dir
  if (-not $atDir -and -not $bin.StartsWith("$dir\", [StringComparison]::OrdinalIgnoreCase)) { return @{ Rc = $null; Why = "행의 PathDir($bin)가 압축 해제 위치($dir)나 그 아래가 아님" } }
  $rel = if ($atDir) { '' } else { $bin.Substring($dir.Length + 1) }
  $parent = Split-Path -Parent $dir
  $leaf = Split-Path -Leaf $dir
  $mark = [guid]::NewGuid().ToString('N').Substring(0, 8)
  $stage = Join-Path $parent "$leaf.new-$mark"
  $old = Join-Path $parent "$leaf.old-$mark"
  try {
    try {
      New-Item -ItemType Directory -Path $parent -Force | Out-Null
      foreach ($left in @(Get-ChildItem -LiteralPath $parent -Directory -ErrorAction SilentlyContinue |
                          Where-Object { $_.Name -like "$leaf.new-*" -or $_.Name -like "$leaf.old-*" })) {
        Remove-Item -LiteralPath $left.FullName -Recurse -Force -ErrorAction SilentlyContinue
      }
      # 5.1 은 막대를 그리느라 풀기가 몇 배 느려진다 — 함수 안의 대입이라 나오면 저절로 돌아온다
      $ProgressPreference = 'SilentlyContinue'
      Expand-Archive -LiteralPath $Zip -DestinationPath $stage -Force
    } catch { return @{ Rc = $null; Why = "zip 압축을 풀지 못함 — $(Say-Why $_)" } }
    # `Root` 가 없는 길은 zip 이 머리 폴더 없이 파일을 바로 담은 꼴이라 푼 자리 자체가 새 사본이다
    $root = if ($Way.Unzip.Root) { Join-Path $stage ("$($Way.Unzip.Root)".Replace('{ver}', $Found.Ver)) } else { $stage }
    if (-not (Test-Path -LiteralPath $root -PathType Container)) { return @{ Rc = $null; Why = "zip 안에 $(Split-Path -Leaf $root) 가 없음" } }
    if ($Way.Unzip.Write) {
      foreach ($w in @($Way.Unzip.Write.Keys)) {
        $at = Join-Path $root $w
        try {
          New-Item -ItemType Directory -Path (Split-Path -Parent $at) -Force | Out-Null
          [IO.File]::WriteAllText($at, "$($Way.Unzip.Write[$w])`n")
        } catch { return @{ Rc = $null; Why = "새 버전에 설정 파일($w)을 쓰지 못함 — $(Say-Why $_)" } }
      }
    }
    $arg = if ($Row.Arg) { $Row.Arg } else { '--version' }
    $probe = if ($rel) { Join-Path (Join-Path $root $rel) $Row.Cmd } else { Join-Path $root $Row.Cmd }
    $runs = Measure-FreshRuns $probe $arg
    if ($runs -ne 'yes') {
      $runWhy = if ($runs -eq 'no') { '그 위치에 없어' } else { Get-ProbeWhy "$probe $arg" }
      return @{ Rc = $null; Why = "새 버전이 실행되지 않음 — ``$($Row.Cmd) $arg`` 이 ${runWhy}서 이전 버전을 그대로 유지" }
    }
    if (Test-Path -LiteralPath $dir) {
      try { Rename-Item -LiteralPath $dir -NewName (Split-Path -Leaf $old) -ErrorAction Stop }
      catch { return @{ Rc = $null; Why = "이전 버전을 옮기지 못함 (사용 중일 수 있음) — $(Say-Why $_)" } }
    }
    $moveErr = Move-FreshDir $root $dir
    if ($moveErr) {
      if (Test-Path -LiteralPath $old) { Rename-Item -LiteralPath $old -NewName $leaf -ErrorAction SilentlyContinue }
      return @{ Rc = $null; Why = "새 버전을 그 위치로 옮기지 못함 — $(Say-Why $moveErr)" }
    }
    Remove-Item -LiteralPath $old -Recurse -Force -ErrorAction SilentlyContinue
    return @{ Rc = 0; Why = '' }
  } finally {
    Remove-Item -LiteralPath $stage -Recurse -Force -ErrorAction SilentlyContinue
  }
}

# 벤더 실행 파일 하나를 고정 자리(`$Way.Exe.Dir`)에 갈아 끼운다 — 내는 것과 갈아 끼우는 차례는 `Install-VendorZip` 과 같다. 곁 자리
#   (`<Dir>.new-*`)에 행의 `Cmd` 이름으로 두고 인터넷 표시를 걷은 뒤(`Unblock-File` — 남기면 띄울 때 경고가 사람을 기다린다) 도는 것을 잰
#   다음에만 기존 자리를 비킨다. 행의 `PathDir` 는 `Dir` 와 같아야 한다 — 그 자리가 PATH 에 서는 이름의 자리다.
function Install-VendorExe([string]$Exe, $Row, $Way, $Found) {
  $dir = [Environment]::ExpandEnvironmentVariables("$($Way.Exe.Dir)").TrimEnd('\')
  $bin = [Environment]::ExpandEnvironmentVariables("$($Row.PathDir)").TrimEnd('\')
  if ($bin -ne $dir) { return @{ Rc = $null; Why = "행의 PathDir($bin)가 실행 파일 위치($dir)와 다름" } }
  $parent = Split-Path -Parent $dir
  $leaf = Split-Path -Leaf $dir
  $mark = [guid]::NewGuid().ToString('N').Substring(0, 8)
  $stage = Join-Path $parent "$leaf.new-$mark"
  $old = Join-Path $parent "$leaf.old-$mark"
  try {
    try {
      New-Item -ItemType Directory -Path $parent -Force | Out-Null
      foreach ($left in @(Get-ChildItem -LiteralPath $parent -Directory -ErrorAction SilentlyContinue |
                          Where-Object { $_.Name -like "$leaf.new-*" -or $_.Name -like "$leaf.old-*" })) {
        Remove-Item -LiteralPath $left.FullName -Recurse -Force -ErrorAction SilentlyContinue
      }
      New-Item -ItemType Directory -Path $stage -Force | Out-Null
      $probe = Join-Path $stage "$($Row.Cmd).exe"
      Copy-Item -LiteralPath $Exe -Destination $probe -Force -ErrorAction Stop
      Unblock-File -LiteralPath $probe -ErrorAction SilentlyContinue
    } catch { return @{ Rc = $null; Why = "실행 파일을 임시 위치에 두지 못함 — $(Say-Why $_)" } }
    # 「없다」만 버린다 — 서명 · 지문이 맞은 큰 실행 파일의 첫 실행은 보안 검사가 붙어 확인 시한(`$ProbeCap`)을 넘길 수 있고, 그 판에
    #   버리면 같은 파일을 winget 으로 한 번 더 받는다. 넘긴 판은 그대로 두고 끝 검증이 이름으로 다시 잰다
    $arg = if ($Row.Arg) { $Row.Arg } else { '--version' }
    $runs = Measure-FreshRuns (Join-Path $stage $Row.Cmd) $arg
    if ($runs -eq 'no') { return @{ Rc = $null; Why = "새 버전이 그 위치에 없음 — 이전 버전을 그대로 유지" } }
    if ($runs -ne 'yes') { Write-Host "      · 새 버전의 첫 실행 확인이 $(Get-ProbeWhy "$(Join-Path $stage $Row.Cmd) $arg")서 — 서명 · 지문이 맞아 그대로 둔다" -ForegroundColor DarkGray }
    if (Test-Path -LiteralPath $dir) {
      try { Rename-Item -LiteralPath $dir -NewName (Split-Path -Leaf $old) -ErrorAction Stop }
      catch { return @{ Rc = $null; Why = "이전 버전을 옮기지 못함 (사용 중일 수 있음) — $(Say-Why $_)" } }
    }
    $moveErr = Move-FreshDir $stage $dir
    if ($moveErr) {
      if (Test-Path -LiteralPath $old) { Rename-Item -LiteralPath $old -NewName $leaf -ErrorAction SilentlyContinue }
      return @{ Rc = $null; Why = "새 버전을 그 위치로 옮기지 못함 — $(Say-Why $moveErr)" }
    }
    Remove-Item -LiteralPath $old -Recurse -Force -ErrorAction SilentlyContinue
    return @{ Rc = 0; Why = '' }
  } finally {
    Remove-Item -LiteralPath $stage -Recurse -Force -ErrorAction SilentlyContinue
  }
}

# 던진 것이 「사람이 승인 창에서 물렸다」(Win32 오류 1223 `ERROR_CANCELLED`)인가. 윈도 파워셸 5.1 의 `Start-Process` 는 그 오류를 안에
#   싣지 않고 제 예외(`InvalidOperationException`)로 바꿔 던지며 오류의 글만 제 글에 옮긴다 — 그래서 그 글로 가린다. 글은 이 PC 의 언어로
#   같은 OS 가 짓는다. 오류를 그대로 던지는 자리(`Win32Exception`)는 번호로 가린다.
function Test-ElevationRefused($ErrorRecord) {
  $cancelled = [ComponentModel.Win32Exception]::new(1223).Message
  for ($e = $ErrorRecord.Exception; $e; $e = $e.InnerException) {
    if ($e -is [ComponentModel.Win32Exception]) { return $e.NativeErrorCode -eq 1223 }
    if ("$($e.Message)".Contains($cancelled)) { return $true }
  }
  return $false
}

# 벤더 길 하나로 받아 깐다 — 프로그램 · 데스크탑 앱 · winget CLI 가 이 한 손을 쓴다. `$Found`(`Get-VendorLatest` 의 답 · 판을 안 읽는 길은
#   `@{ Url = 길의 Url }`)의 주소에서 받아 울타리(`Test-VendorFence`)를 지나면 설치본을 무음으로 돌리거나(`SilentArgs`) 고정 자리에
#   푼다(`Unzip` · `Install-VendorZip`) · MSI 를 돌린다(`Msi`). 설치본과 MSI 는 행이 기계 범위(`Scope='machine'`)일 때만 승격으로
#   돌린다 — 사용자 범위 MSI(pandoc)에 승인 창을 띄우지 않고, 기계 범위 설치본은 winget 이 그 꾸러미에 하듯 승격으로 돈다. 승격을 걸어도
#   되나는 부르는 쪽이 문(`Test-ElevationDoor`)으로 먼저 가른다. 미러 순위를 든 길(`Mirrors`)은 받기 전에 받을 곳을 고르고
#   (`Get-VendorMirror`) 그 지문을 울타리에 더한다.
#   내는 것 `@{ Rc; Why }` — `Rc` 0 이면 섰다(zip 은 새 사본이 도는 것까지 쟀다 · MSI 는 다시 시작해야 끝나는 값도 섰다로 친다), 0 이
#   아니면 설치본이 낸 값, `$null` 이면 받을 곳 고르기 · 받기 · 울타리 · 띄우기 · 풀기에서 졌고 `Why` 가 까닭이다. 0 이 아니면 그 까닭을
#   노란 한 줄로 남긴다 — 부르는 쪽은 다음 길로 간다. 다만 `Stop` 이 참이면(사람이 승인 창에서 물렸다) 다음 길로 가지 않는다 — winget
#   길도 같은 승인 창을 한 번 더 띄운다.
#   받는 파일 이름은 행의 이름에서 짓는다(`<이름>Setup.exe` · `.zip` · `.msi`) — 받아 놓을 이름이 사람에게 뜻이 있게.
function Invoke-VendorWay([string]$Label, $Row, $Way, $Found, [string]$Act) {
  $base = @($Row.App, $Row.Name, $Row.Key, $Row.Cmd) | Where-Object { $_ } | Select-Object -First 1
  $ext = if ($Way.Unzip) { '.zip' } elseif ($Way.Msi) { '.msi' } else { '.exe' }
  $elev = $Row.Scope -eq 'machine'
  $file = Join-Path ([IO.Path]::GetTempPath()) (("$base" -replace '[^\w.-]', '') + 'Setup' + $ext)
  $r = @{ Rc = $null; Why = ''; Stop = $false }
  try {
    $m = $null
    if (-not $Found.Url) { $r.Why = '공식 다운로드 주소를 확인하지 못함' }
    elseif ($Way.NeedsVcRuntime -and (Measure-VcRuntime).State -ne 'yes') { $r.Why = 'VC++ 런타임이 없어 공식 버전이 실행되지 않음 — 필요한 구성 요소를 함께 설치하는 winget 으로 설치' }
    elseif ($Way.Mirrors -eq 'metalink' -and -not ($m = Get-VendorMirror $Found.Url)) { $r.Why = '미러 순위나 원본 해시를 읽지 못했거나 측정한 미러가 모두 응답하지 않음' }
    else {
      if ($m) {
        $Found = @{ Ver = $Found.Ver; Url = $m.Url; Sha512 = $Found.Sha512; Sha256 = $m.Sha256 }
        Write-Host ('      · 미러 {0} — {1:N1} MB/s ({2}곳 측정)' -f ([Uri]$m.Url).Host, ($m.Speed / 1MB), $m.Tried) -ForegroundColor DarkGray
      }
      # 이 PC 에 같은 파일이 이미 있으면(`Local`) 그 지문이 공식 값과 맞을 때만 받기 대신 쓴다 — 떠 있는 프로그램의 파일도 읽기는 된다.
      #   못 읽거나 안 맞으면 지운 뒤 받는다
      $reused = ''
      if ($Found.Sha512) {
        foreach ($cand in @($Way.Local | Where-Object { $_ } | ForEach-Object { [Environment]::ExpandEnvironmentVariables("$_") })) {
          if (-not (Test-Path -LiteralPath $cand -PathType Leaf)) { continue }
          try { Copy-Item -LiteralPath $cand -Destination $file -Force -ErrorAction Stop } catch { continue }
          if (-not (Test-VendorFence $file $Way $Found)) { $reused = $cand; break }
          Remove-Item -LiteralPath $file -ErrorAction SilentlyContinue
        }
      }
      if ($reused) { Write-Host "      · 이 PC 에 받아 둔 같은 파일을 씀 — $reused (공식 SHA512 와 같음)" -ForegroundColor DarkGray }
      else {
        try {
          Say-Busy $Label 'fetch' @((Split-Path $file -Leaf), $(if ($Found.Ver) { "$($Found.Ver)" } else { '' }))
          Get-Download $Found.Url $file
        } catch { $r.Why = "공식 주소에서 다운로드하지 못함 — $(Say-Why $_)" }
        if (-not $r.Why) { $bad = Test-VendorFence $file $Way $Found; if ($bad) { $r.Why = "공식 파일을 사용하지 않음 — $bad" } }
      }
      if (-not $r.Why) {
        if ($Way.Unzip) {
          Say-Busy $Label $Act @('공식 zip', [Environment]::ExpandEnvironmentVariables("$($Way.Unzip.Dir)"))
          $r = Install-VendorZip $file $Row $Way $Found
        } elseif ($Way.Exe) {
          Say-Busy $Label $Act @('공식 실행 파일', [Environment]::ExpandEnvironmentVariables("$($Way.Exe.Dir)"))
          $r = Install-VendorExe $file $Row $Way $Found
        } elseif ($Way.Msi) {
          Say-Busy $Label $Act @('공식 MSI', $(if ($elev) { '승인 창이 뜰 수 있음' }), '몇 분 걸릴 수 있음')
          try {
            $msiArgs = @('/i', "`"$file`"") + @($Way.SilentArgs)
            # winget 과 같은 빗장을 쥔다 — 윈도우는 MSI 를 PC 에서 한 번에 하나만 돌려(`1618`), 뒤에서 도는 행 자식(pandoc · LibreOffice)의
            #   MSI 가 겹치면 진다. winget 이 돌리던 때는 winget 의 빗장이 둘을 줄 세웠다
            $msiLock = Enter-WingetLock
            try {
              $r.Rc = $(if ($elev) { Start-Process -FilePath 'msiexec.exe' -ArgumentList $msiArgs -Verb RunAs -PassThru -Wait }
                        else { Start-Process -FilePath 'msiexec.exe' -ArgumentList $msiArgs -PassThru -Wait }).ExitCode
            } finally { Exit-WingetLock $msiLock }
            if ($MsiRcReboot -contains $r.Rc) { Write-Host '      · PC 를 다시 시작하면 설치가 마무리됩니다' -ForegroundColor Yellow; $r.Rc = 0 }
            if ($r.Rc -ne 0) { $r.Why = "공식 MSI 가 종료 코드 $($r.Rc) 로 끝남" }
          } catch { $r.Why = "공식 MSI 를 실행하지 못함 (승인 창을 취소했을 수 있음) — $(Say-Why $_)"; $r.Stop = Test-ElevationRefused $_ }
        } else {
          Say-Busy $Label $Act @('공식 설치 파일', $(if ($elev) { '승인 창이 뜰 수 있음' }), '몇 분 걸릴 수 있음')
          try {
            $r.Rc = $(if ($elev) { Start-Process -FilePath $file -ArgumentList $Way.SilentArgs -Verb RunAs -PassThru -Wait }
                      else { Start-Process -FilePath $file -ArgumentList $Way.SilentArgs -PassThru -Wait }).ExitCode
            if ($r.Rc -ne 0) { $r.Why = "공식 설치 파일이 종료 코드 $($r.Rc) 로 끝남" }
          } catch { $r.Why = "공식 설치 파일을 실행하지 못함 — $(Say-Why $_)"; $r.Stop = Test-ElevationRefused $_ }
        }
      }
    }
  } finally { Remove-Item -LiteralPath $file -ErrorAction SilentlyContinue }
  if ($r.Rc -ne 0) { Write-Host "      · $($r.Why)" -ForegroundColor Yellow }
  return $r
}

# 행을 깔 때 걸을 길 — 길 목록(`Get-RowWays`)에서 winget 길 · 판 없는 고정 주소 길과, 판을 읽는 벤더 길 가운데 이 PC 에서 탈 한
#   길(`Get-VendorWay`)만 차례 그대로 남긴다. 판을 읽는 길이 여럿인 행은 승격 · 깔린 자리에 따라 그 가운데 하나만 이 PC 에 맞는다.
function Get-WalkWays($Row, [string]$Installed) {
  $vw = Get-VendorWay $Row $Installed
  return @(Get-RowWays $Row | Where-Object { $_.Via -eq 'winget' -or -not $_.Read -or $_ -eq $vw })
}

# 이 길로 가면 승격 문을 지나야 하나 — 기계 범위 길 가운데 사용자 범위 벤더 길(zip · 실행 파일)이 아닌 것이다. 범위는 길의 `Scope` 가
#   먼저고, 없으면 행의 `Scope` 다 — 길마다 범위가 다른 행(사용자 범위 zip 과 기계 범위 winget)은 행이 아니라 길에 단다.
#   winget 길은 winget 이 있을 때만 그렇다 — 없으면 그 길은 안 돈다.
function Test-MachineWay($Row, $Way) {
  if (-not $Way) { return $false }
  $scope = if ($Way.Scope) { $Way.Scope } else { $Row.Scope }
  if ($scope -ne 'machine') { return $false }
  if ($Way.Via -eq 'winget') { return -not $noWinget }
  return -not ($Way.Unzip -or $Way.Exe)
}

# 깔린 행을 올리기 전의 승격 문 — 올릴 길이 기계 범위면 문(`Test-ElevationDoor`)을 지나야 하고, 못 지나면 `$false` 다. 벤더 판으로 가른
#   `upgrade` 는 그 벤더 길이 올리고, 판을 모르는 `upcheck` · 벤더 판을 못 읽은 판 · 제 갱신기 행은 winget 길로 친다.
#   winget 길의 범위는 표가 아니라 깔린 자리가 가른다 — 이름으로 서는 실행 파일이 기계 범위 자리(`Test-MachineCopy`) 밑이면 그 사본을 올리는
#   winget 도 승인을 부른다. 올릴 길을 깔린 자리로 고르는 것(`Get-VendorWay`)과 같은 자다.
function Test-UpgradeDoor([string]$Label, $Row, $Route, [string]$Act) {
  $way = if ($Act -eq 'upgrade' -and $Route.Via -eq 'vendor') { $Route.Way } else { @{ Via = 'winget' } }
  $machine = (Test-MachineWay $Row $way) -or ($way.Via -eq 'winget' -and -not $noWinget -and (Test-MachineCopy $Row))
  return (-not $machine) -or (Test-ElevationDoor $Label $Act (Test-Attended) $false)
}

# 행의 명령이 이름으로 서는 실행 파일이 기계 범위 자리(`Program Files` 둘) 밑인가. 명령이 없거나 안 서면 거짓이다.
function Test-MachineCopy($Row) {
  if (-not $Row.Cmd) { return $false }
  $src = "$((Get-Command $Row.Cmd -ErrorAction SilentlyContinue | Select-Object -First 1).Source)"
  if (-not $src) { return $false }
  foreach ($pf in @($env:ProgramFiles, ${env:ProgramFiles(x86)}, $env:ProgramW6432)) {
    if ($pf -and $src -like "$($pf.TrimEnd('\'))\*") { return $true }
  }
  return $false
}

# 길 목록을 앞에서부터 걸어 행 하나를 깐다 — 프로그램 · winget CLI · 데스크탑 앱 · 앱의 짝 · VC++ 런타임의 깔기가 이 한 손을 쓴다.
#   받는 것: `$Ways`(걸을 길 — `Get-WalkWays`) · `$Winget`(winget 길에서 winget 을 돌리는 손 — 기록 파일 경로를 받아 종료 값을 낸다 · 곁말과
#   울타리는 그 손의 몫) · `$Stood`(길 하나를 마칠 때마다 이 판의 답을 받아 섰나를 낸다) · `$Halt`(이 종료 값이면 다음 길도 같은 자리에서
#   서므로 멈춘다) · `$Door`(기계 범위 길(`Test-MachineWay`) 앞에서 한 번 묻는 승격 문 — 안 주면 부르는 쪽이 이미 지났다).
#   판을 읽는 벤더 길은 그 판을 읽고, 판 없는 고정 주소 길은 그 주소로 받는다(`Invoke-VendorWay`). winget 이 없으면 winget 길은 건너뛴다.
#   진 길 뒤에 길이 남았으면 「다음 방법으로」 한 줄을 남긴다. 사람이 승인 창에서 물렸으면 다음 길로 가지 않는다 — winget 도 같은 창을 또 띄운다.
#   내는 것 `@{ Won; Via; Rc; Why; Log; Refused; Closed }` — `Won` 선 길(없으면 `$null`) · `Via` 마지막으로 돈 길의 꼴(`winget` · `vendor` ·
#   안 돌았으면 빈 글자) · `Rc` · `Why` 그 길의 답 · `Log` winget 의 기록 파일(지우기는 부르는 쪽 몫) · `Refused` 승인 창에서 물렸다 ·
#   `Closed` 승격 문이 닫혔다(그 까닭은 문이 찍었다).
# ⚠ **`$Winget` · `$Stood` 는 부르는 쪽 범위의 값을 읽는다** — 이 손의 이름(`$res` · `$walk` · `$way` · `$wi` · `$wf` · `$wv` 와 인자)과 겹치는
#   이름을 그 손에서 쓰면 이 손의 값을 읽는다.
function Invoke-RowWays([string]$Label, $Row, $Ways, [string]$Act, [scriptblock]$Winget, [scriptblock]$Stood, $Halt = @(), [scriptblock]$Door) {
  $res = @{ Won = $null; Via = ''; Rc = $null; Why = ''; Log = $null; Refused = $false; Closed = $false }
  $walk = @($Ways | Where-Object { $_ -and ($_.Via -ne 'winget' -or -not $noWinget) })
  for ($wi = 0; $wi -lt $walk.Count; $wi++) {
    $way = $walk[$wi]
    if ($Door -and (Test-MachineWay $Row $way)) {
      if (-not (& $Door)) { $res.Closed = $true; break }
      $Door = $null
    }
    if ($way.Via -eq 'winget') {
      if ($res.Log) { Remove-Item -LiteralPath $res.Log, "$($res.Log).err" -ErrorAction SilentlyContinue }
      $res.Log = [IO.Path]::GetTempFileName()
      $res.Rc = @(& $Winget $res.Log)[-1]; $res.Why = ''; $res.Via = 'winget'
    } else {
      $wf = if ($way.Read) { Get-VendorLatest $way } else { @{ Ver = ''; Url = $way.Url; Sha512 = '' } }
      $wv = Invoke-VendorWay $Label $Row $way $wf $Act
      $res.Rc = $wv.Rc; $res.Why = $wv.Why; $res.Via = 'vendor'
      if ($wv.Stop) { $res.Refused = $true; break }
    }
    if (& $Stood $res) { $res.Won = $way; break }
    if ($null -ne $res.Rc -and @($Halt) -contains $res.Rc) { break }
    if ($wi -lt $walk.Count - 1) { Write-Host ('      · 이 방법은 실패{0} — 다음 방법으로' -f $(if ($null -ne $res.Rc) { " (종료 코드 $($res.Rc))" } else { '' })) }
  }
  return $res
}

# 깔린 행을 무엇이 올리나 — 프로그램 · 데스크탑 앱 · winget CLI 가 이 한 자리에 묻고, 답을 판정 표(`Get-InstallAction`)에 넣는다(결정
#   0145 · 0179). 내는 것 `@{ Via; Way; Found; Listed; Off; Ahead }`:
#   · `Via` — `none`(올리지 않는다 — `-NoUpgrade` 이거나 행의 `Upgrade` 가 none) · `updater`(제 갱신기 — 그 파일이 있을 때. `Exe` 가 없는
#     CLI 행은 그 명령이 선 자리다) ·
#     `vendor`(벤더 판을 읽었다 — `Found.Ver` 가 표의 최신 판이다 · `Way` 가 그 길) · `winget`(「올릴 것」 목록의 답 `Listed` 가 가른다)
#   · `Off` — 표의 「올리기 안 함」. `none` 이거나, winget 길인데 winget 이 없을 때다 — 갱신기와 벤더 길은 winget 없이 돈다
#   · `Ahead` — 벤더 판으로 가른 행을 winget 목록도 「올릴 것」으로 댄다(`Write-WingetAhead`)
#   깔리지 않았거나 못 잰 행(`$Installed` 가 `yes` 가 아니다)은 묻지 않는다 — 표가 그 자리를 가른다.
function Get-UpgradeRoute($Row, [string]$Installed) {
  $r = @{ Via = 'winget'; Way = $null; Found = @{ Ver = ''; Url = ''; Sha512 = '' }; Listed = $null; Off = $false; Ahead = $false }
  if ($Installed -ne 'yes') { return $r }
  if ($NoUpgrade -or $Row.Upgrade.Via -eq 'none') { $r.Via = 'none'; $r.Off = $true; return $r }
  if ($Row.Upgrade.Via -eq 'updater') {
    $upExe = if ($Row.Upgrade.Exe) { [Environment]::ExpandEnvironmentVariables("$($Row.Upgrade.Exe)") }
             else { "$((Get-Command $Row.Cmd -ErrorAction SilentlyContinue | Select-Object -First 1).Source)" }
    if ($upExe -and (Test-Path -LiteralPath $upExe)) { $r.Via = 'updater'; return $r }
    if ($Row.Upgrade.Msix -and (Find-MsixInstall $Row.Upgrade.Msix.Family)) {
      $r.Via = 'msix'; $r.Found = Get-VendorLatest @{ Read = 'redirect'; Url = $Row.Upgrade.Msix.Url }; return $r
    }
  }
  $r.Way = Get-VendorWay $Row $Installed
  if ($r.Way) {
    $r.Found = Get-VendorLatest $r.Way
    if ($r.Found.Ver) { $r.Via = 'vendor'; $r.Ahead = [bool](Get-Listed $Row.Id); return $r }
  }
  $r.Listed = Get-Listed $Row.Id
  $r.Off = [bool]$noWinget
  return $r
}

# 깔린 행을 올린다 — 판정 표가 `upgrade` · `upcheck` 를 낸 갈래(프로그램 · 데스크탑 앱 · winget CLI)가 부른다. 벤더 판으로 가른 `upgrade`
#   면 그 길에서 받고(`Invoke-VendorWay`), 판을 모르는 채(`upcheck` — 받으면 같은 판을 회차마다 다시 깐다)거나 벤더 길이 지면 winget 이
#   올린다. winget 이 없으면 노란 줄 하나다. 벤더 길이 섰으면 참이다 — 올랐나는 부르는 쪽이 앞뒤 판으로 가른다(`Write-UpgradeResult`).
function Invoke-RowUpgrade([string]$Label, $Row, $Route, [string]$Act, [string]$Source = 'winget', [string[]]$Notes = @()) {
  if ($Act -eq 'upgrade' -and $Route.Via -eq 'vendor') {
    $vr = Invoke-VendorWay $Label $Row $Route.Way $Route.Found 'upgrade'
    if ($vr.Rc -eq 0) { return $true }
    if ($vr.Stop) { return $false }
  }
  if ($noWinget) { Write-Host "  ! $Label — winget 이 없어 업데이트하지 못함" -ForegroundColor Yellow; return $false }
  Invoke-WingetUpgrade $Label $Row.Id $Source $Act $Notes
  return $false
}

# 벤더 판으로 「최신」인 행을 winget 목록은 「올릴 것」으로 댄다 — winget 이 더 높은 판을 댄다는 말이다. 노란 줄만 남기고 winget 으로는
#   안 올린다 — 거기까지 가면 winget 사본이 틀린 날 같은 판을 회차마다 다시 까는 고리가 다시 돈다. 벤더가 늦는지 winget 이
#   틀렸는지는 사람이 본다.
function Write-WingetAhead([string]$Label, $Route) {
  if ($Route.Via -eq 'vendor' -and $Route.Ahead) {
    Write-Host "  ! $Label — winget 목록은 이보다 높은 버전을 업데이트 대상으로 표시 · 공식 버전 $($Route.Found.Ver) 을 따르고 winget 으로는 업데이트하지 않음" -ForegroundColor Yellow
  }
}

# 벤더 사본으로 갈음한 winget 사본을 걷는다 — 「프로그램은 지우지 않는다」의 예외 하나다(행의 `RetireWinget`). 부르는 쪽이 조건 셋을 다
#   세운 뒤에만 부른다: 같은 도구를 더 높은 벤더 판으로 갈았다(`upgrade` 로 벤더 길이 섰다) · 새 사본이 도는 것을 쟀다(zip 길은 갈기 전에
#   잰다) · 갈기 전에 돌던 사본이 winget 꾸러미 자리(`%LOCALAPPDATA%\Microsoft\WinGet\`)에 있었다. 걷는 것은 이 행의 winget id 하나다
#   (`--id … --exact`). 못 걷으면 노란 줄과 손으로 칠 명령이다.
function Remove-WingetCopy($Row) {
  $hand = "winget uninstall --id $($Row.Id) --exact --source winget"
  if ($noWinget) { Write-Host "  ! $($Row.Label) — winget 이 없어 winget 사본을 제거하지 못함 · 직접 실행: $hand" -ForegroundColor Yellow; return }
  Say-Busy $Row.Label 'remove' @('winget', "$($Row.Id) — 공식 버전으로 교체됨")
  $log = [IO.Path]::GetTempFileName()
  $rc = Invoke-LoggedCapped 'winget' @('uninstall', '--id', $Row.Id, '--exact', '--source', 'winget', '--silent',
                                       '--accept-source-agreements', '--disable-interactivity') $log $WingetRemoveCap
  if ($rc -eq -2) { Add-ProbeOverflow "winget uninstall --id $($Row.Id)" $WingetRemoveCap }
  if ($rc -eq 0) { Write-Host "  $($Row.Label) — winget 사본 제거함 ($($Row.Id))" }
  else {
    Write-Host "  ! $($Row.Label) — winget 사본을 제거하지 못함 (winget 이 $(Format-ProbeWhy $rc $WingetRemoveCap)서) · 직접 실행: $hand" -ForegroundColor Yellow
    Show-Log $log 3
  }
  Remove-Item -LiteralPath $log, "$log.err" -ErrorAction SilentlyContinue
}

# 벤더 zip 사본이 그 이름으로 잡히나 — 다른 자리의 같은 이름이 PATH 앞에 서 있으면 노란 줄로 그 자리를 댄다. 새 터미널도 같은 차례로
#   찾는다(사용자 PATH 의 앞 줄이 이긴다).
function Write-ShadowedCopy($Row) {
  $src = "$((Get-Command $Row.Cmd -ErrorAction SilentlyContinue | Select-Object -First 1).Source)"
  $bin = [Environment]::ExpandEnvironmentVariables("$($Row.PathDir)").TrimEnd('\')
  if ($src -and -not $src.StartsWith("$bin\", [StringComparison]::OrdinalIgnoreCase)) {
    Write-Host "  ! $($Row.Label) — 새 버전은 $bin 에 설치됐지만 명령 이름으로는 $src 가 먼저 실행됨 · 그 사본을 지우거나 PATH 에서 빼세요" -ForegroundColor Yellow
  }
}

# 꾸러미 가족(`이름_게시자id`)으로 등록된 MSIX 하나 — 없거나 못 물으면 `$null`.
# ⚠ **함수 이름에 `Get-Msix…` · `Add-Msix…` 꼴을 쓰지 않는다** — Appx 모듈이 그 이름들을 Appx 명령의 별칭으로 내고, 별칭은 함수보다
#   먼저 잡힌다. 모듈이 실린 뒤(첫 `Get-AppxPackage` 뒤)부터 우리 함수 대신 별칭이 불려 빈 값이 난다.
function Find-MsixInstall([string]$Family) {
  try { return @(Get-AppxPackage -Name ($Family -replace '_[^_]+$', '') -ErrorAction Stop | Where-Object { $_.PackageFamilyName -eq $Family })[0] }
  catch { return $null }
}

# MSIX 꼴로 선 앱(행의 `Upgrade.Msix`)을 벤더 최신 판으로 올린다 — 앱이 떠 있으면 닫고 세운 뒤 다시 띄운다.
#   앱이 제 안에서 받아 둔 판(떠 있어 등록이 미뤄진 꾸러미 — `WindowsApps\<이름>_<판>_x64__<게시자id>`)이 있으면 그것을 등록하고, 없으면
#   벤더 MSIX 를 받아 단다. 둘 다 `-ForceApplicationShutdown` 이다 — 떠 있는 판 위에는 윈도우가 등록을 미뤄 판이 안 선다.
# ⚠ **밤 자동 실행은 떠 있는 앱을 닫지 않는다** — 밤에 맡겨 둔 세션이 그 앱 안에서 돈다. 다음 로그온 판이 올린다.
function Update-MsixApp($A, [string]$Before, $Found) {
  $mx = $A.Upgrade.Msix
  $cur = ConvertTo-Ver $Before
  $new = ConvertTo-Ver $Found.Ver
  if (-not $new) { Write-Host "  설치되어 있음 $(Format-VerPart $Before) · ! 공식 MSIX 의 최신 버전을 확인하지 못함" -ForegroundColor Yellow; return }
  if ($cur -and $cur -ge $new) { Write-Host "  최신 버전 $(Format-VerPart $Before)"; return }
  $name = $mx.Family -replace '_[^_]+$', ''
  $running = @(Get-Process -Name $mx.App -ErrorAction SilentlyContinue | Where-Object { "$($_.Path)" -like "*\WindowsApps\$($name)_*" })
  if ($running.Count -and $NightRun) {
    Write-Host "  ! 새 버전 $($Found.Ver) 있음 — 앱이 실행 중이라 야간 자동 실행은 앱을 닫지 않음 · 다음 로그온 때 업데이트합니다" -ForegroundColor Yellow
    return
  }
  $full = '{0}_{1}.{2}.{3}.{4}_x64__{5}' -f $name, $new.Major, $new.Minor, [Math]::Max(0, $new.Build), [Math]::Max(0, $new.Revision), ($mx.Family -replace '^.*_', '')
  $file = $null
  try {
    if (Test-Path -LiteralPath (Join-Path $env:ProgramFiles "WindowsApps\$full")) {
      Say-Busy $A.Label 'upgrade' @('다운로드한 버전으로 설치', $(if ($running.Count) { '앱을 닫은 뒤' } else { '' }))
      Add-AppxPackage -RegisterByFamilyName -MainPackage $full -ForceApplicationShutdown -ErrorAction Stop
    } else {
      $file = Join-Path ([IO.Path]::GetTempPath()) "$name-$($Found.Ver).msix"
      Say-Busy $A.Label 'fetch' @((Split-Path $file -Leaf), "$($Found.Ver)")
      Get-Download $Found.Url $file $AppUpdaterCap
      Say-Busy $A.Label 'upgrade' @('MSIX', $(if ($running.Count) { '앱을 닫은 뒤' } else { '' }))
      Add-AppxPackage -Path $file -ForceApplicationShutdown -ErrorAction Stop
    }
  } catch {
    Write-Host "  ! $($A.Label) — MSIX 업데이트 실패 · $(Say-Why $_)" -ForegroundColor Red
    $script:Fails.Add("$($A.Label) (MSIX 업데이트)")
  } finally { if ($file) { Remove-Item -LiteralPath $file -ErrorAction SilentlyContinue } }
  $after = [string](Find-MsixInstall $mx.Family).Version
  Write-UpgradeResult $A.Label $Before $after
  if ($running.Count) {
    try { Start-Process "shell:AppsFolder\$($mx.Family)!$($mx.App)"; Write-Host '     실행 중이던 앱을 다시 실행함' }
    catch { Write-Host "  ! 앱을 다시 실행하지 못함 — 시작 메뉴에서 여세요 · $(Say-Why $_)" -ForegroundColor Yellow }
  }
}

# 앱의 제 갱신기(행의 `Upgrade` — `Via = 'updater'`)를 한 번 부르고 결과 한 줄을 낸다 — 갱신기 파일이 없으면 `$false`, 불렀으면 `$true`.
#   새 판이 없으면 갱신기는 받지 않고 끝난다. 새 판은 앱을 다시 열 때 뜬다 — 떠 있는 앱은 제 판 그대로라 그 말을 붙인다.
function Invoke-AppUpdater($A, [string]$Before) {
  $exe = [Environment]::ExpandEnvironmentVariables($A.Upgrade.Exe)
  if (-not (Test-Path -LiteralPath $exe)) { return $false }
  Say-Busy $A.Label 'upgrade' @('앱 자체 업데이트', "현재 $(if ($Before) { $Before } else { '버전 모름' })")
  $log = [IO.Path]::GetTempFileName()
  $rc = Invoke-LoggedCapped $exe @($A.Upgrade.Args) $log $AppUpdaterCap
  if ($rc -eq -2) { Add-ProbeOverflow "$exe $($A.Upgrade.Args -join ' ')" $AppUpdaterCap }
  $after = (Measure-DesktopApp $A).Ver
  if ($rc -ne 0) {
    Write-Host "  ! 앱 자체 업데이트가 $(Format-ProbeWhy $rc $AppUpdaterCap) — 버전은 앱이 직접 업데이트합니다 $(Format-VerPart $after)" -ForegroundColor Yellow
    Show-Log $log 3
  } else {
    Write-UpgradeResult $A.Label $Before $after
    if ($after -and $Before -and $after -ne $Before) { Write-Host '     앱을 다시 열면 새 버전으로 실행됩니다' }
  }
  Remove-Item -LiteralPath $log, "$log.err" -ErrorAction SilentlyContinue
  return $true
}

# CLI 의 제 갱신기(행의 `Upgrade` — `Via = 'updater'` · `Exe` 없이 `Args` 만)를 그 명령으로 한 번 부르고 결과 한 줄을 낸다. 갱신기는 새 판이
#   없으면 받지 않고 끝난다. 지거나 울타리를 넘기면 노란 줄과 로그 끝이다 — 깔린 CLI 는 그대로 서 있으니 실패로 안 센다.
function Invoke-CliUpdater($C, [string]$Before, [string]$VerArg) {
  $exe = "$((Get-Command $C.Cmd -ErrorAction SilentlyContinue | Select-Object -First 1).Source)"
  Say-Busy $C.Label 'upgrade' @('자체 업데이트', "현재 $(if ($Before) { $Before } else { '버전 모름' })")
  $log = [IO.Path]::GetTempFileName()
  $rc = Invoke-LoggedCapped $exe @($C.Upgrade.Args) $log $AppUpdaterCap
  if ($rc -eq -2) { Add-ProbeOverflow "$($C.Cmd) $($C.Upgrade.Args -join ' ')" $AppUpdaterCap }
  $after = Get-Ver $C.Cmd $VerArg
  if ($rc -ne 0) {
    Write-Host "  ! $($C.Label) — 자체 업데이트가 $(Format-ProbeWhy $rc $AppUpdaterCap) — 설치된 버전 그대로 $(Format-VerPart $after)" -ForegroundColor Yellow
    Show-Log $log 3
  } else {
    Write-UpgradeResult $C.Label $Before $after
  }
  Remove-Item -LiteralPath $log, "$log.err" -ErrorAction SilentlyContinue
}

# winget 으로 올리기를 물은 뒤의 한 줄 — 프로그램 · 데스크탑 앱 · winget CLI 가 이 한 자리를 쓴다.
# ⚠ **앞 판을 못 읽었으면 「올렸다」로 안 찍는다** — 빈 글자와 읽힌 판은 늘 다르므로 그 비교가 참이 되어, 올린 적 없는 자리에
#   ` -> 3.14.7` 이 선다( 처럼 앞 판이 삼켜진 회차). 둘 다 읽혔을 때만 견주고, 한쪽이라도 비면 「최신」에 읽힌 판을 대거나
#   못 읽음을 말한다(`Format-VerPart`).
# `$Act` 는 판정 표가 낸 할 일이다(`Get-InstallAction`). `upgrade` 는 올릴 판이 있다고 잰 판이라, 두 판이 다 읽혔는데 같으면 「최신」이라
#   쓰지 않고 바뀌지 않았다고만 쓴다 — 설치본이 물러났을 수도(떠 있는 앱 · 취소된 조용한 설치), winget 목록의 판이 설치본과 어긋나 늘
#   올릴 것으로 뜨는 것일 수도 있어 경보로 올리지 않는다. `upcheck` · 빈 글자는 올릴 것이 있는지 모르는 채 물은 판이라 같은 판이 곧 최신이다.
function Write-UpgradeResult([string]$Name, [string]$before, [string]$after, [string]$Act = '') {
  if ($after -and $before -and $after -ne $before) {
    Write-Host "  $Name — 업데이트 완료 ($before → $after)" -ForegroundColor Green
  } elseif ($Act -eq 'upgrade' -and $after -and $before) {
    Write-Host "  $Name — 버전 그대로 $(Format-VerPart $before) · 새 버전으로 바뀌지 않음 (설치 프로그램의 출력은 세부 기록에 있음)"
  } else {
    $shown = if ($after) { $after } else { $before }
    Write-Host "  $Name — 최신 버전 $(Format-VerPart $shown)"
  }
}

# 윈도우 설치 목록(제어판 「앱」 · 레지스트리 `Uninstall`)의 항목 — `@{ Name = DisplayName; Ver = DisplayVersion; Key = 항목 열쇠 이름;
#   Loc = InstallLocation; Uninst = UninstallString; Icon = DisplayIcon }` 를 다 낸다(뒤의 셋은 적힌 글자 그대로).
#   사용자 범위(HKCU)와 기계 범위(HKLM), 64 · 32 비트 두 보기를 다 본다 — 32 비트 파워셸에서도 64 비트 보기를 열도록 경로가
#   아니라 `RegistryView` 로 연다. 못 여는 가지는 건너뛴다.
function Get-UninstallEntries {
  $out = @()
  foreach ($hive in 'CurrentUser', 'LocalMachine') {
    foreach ($view in 'Registry64', 'Registry32') {
      $base = $null; $k = $null
      try {
        $base = [Microsoft.Win32.RegistryKey]::OpenBaseKey($hive, $view)
        $k = $base.OpenSubKey('SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall')
        if ($k) {
          foreach ($n in $k.GetSubKeyNames()) {
            $s = $null
            try {
              $s = $k.OpenSubKey($n)
              if ($s) {
                $dn = [string]$s.GetValue('DisplayName')
                if ($dn) {
                  $out += @{ Name = $dn; Ver = [string]$s.GetValue('DisplayVersion'); Key = $n; Loc = [string]$s.GetValue('InstallLocation')
                             Uninst = [string]$s.GetValue('UninstallString'); Icon = [string]$s.GetValue('DisplayIcon') }
                }
              }
            } catch { } finally { if ($s) { $s.Close() } }
          }
        }
      } catch { } finally { if ($k) { $k.Close() }; if ($base) { $base.Close() } }
    }
  }
  return $out
}

# 윈도우 설치 목록이 댄 자리에서 행의 명령이 선 폴더 — 못 찾으면 빈 글자. 벤더 길과 winget 길을 함께 든 행의 `PathDir` 는 벤더 길의
#   자리라, winget 으로 깔린 판의 자리를 모른다 — winget 은 휴대용 꾸러미가 아니면 설치본을 제 기본 자리에 돌리고(qpdf 의 설치본은
#   `Program Files\qpdf`), 그 설치본이 PATH 를 안 들면 명령이 이름으로 안 선다. 행마다 둘째 경로를 적지 않는다 — 판 · 설치본이 바뀌면
#   어긋난다. 설치본이 남긴 기록을 읽는다(`Get-UninstallEntries` — winget 도 깔린 것을 이 목록으로 안다):
#   · 항목 — 이름(`DisplayName` · 항목 열쇠 = winget 의 ProductCode)이 행의 winget 꾸러미 이름(`Id` 의 첫 점 뒤)을 든 것. 영숫자만 대소문자
#     없이 견준다. 이름을 보는 까닭 — 다른 프로그램이 같은 이름의 실행 파일을 제 폴더에 싣고, 그 폴더를 PATH 에 세우면 그 프로그램의 다른
#     실행 파일까지 선다
#   · 자리 — 그 항목의 `InstallLocation`, 지우기 명령(`UninstallString`) · 아이콘(`DisplayIcon`)이 가리키는 파일의 폴더. 그 폴더 바로 밑이나
#     그 `bin` 밑에 명령의 실행 파일(`Cmd` — 꼴이 없으면 `.exe`)이 서면 그 폴더다
function Find-InstalledCmdDir($Row) {
  $want = ("$($Row.Id)" -replace '^[^.]*\.', '').ToLowerInvariant() -replace '[^a-z0-9]', ''
  if (-not $want -or -not $Row.Cmd) { return '' }
  $exe = if ([IO.Path]::GetExtension("$($Row.Cmd)")) { "$($Row.Cmd)" } else { "$($Row.Cmd).exe" }
  foreach ($u in @(Get-UninstallEntries)) {
    $named = @("$($u.Name)", "$($u.Key)" | Where-Object { ($_.ToLowerInvariant() -replace '[^a-z0-9]', '').Contains($want) })
    if (-not $named.Count) { continue }
    $dirs = @("$($u.Loc)".Trim().Trim('"'))
    foreach ($cmdLine in @($u.Uninst, $u.Icon)) {
      # 따옴표로 싼 경로 · `.exe` 까지의 경로(뒤의 인자를 뗀다) · 아이콘의 `,번호` 를 뗀 파일의 폴더다. `MsiExec.exe /X{…}` 는 폴더가 없다
      $f = "$cmdLine".Trim()
      if ($f -match '^"([^"]+)"') { $f = $Matches[1] } elseif ($f -match '^(.+?\.exe)(\s|,|$)') { $f = $Matches[1] }
      $f = $f -replace ',\s*-?\d+$', ''
      if ($f) { $dirs += Split-Path -Parent $f }
    }
    foreach ($d in @($dirs | Where-Object { $_ } | ForEach-Object { [Environment]::ExpandEnvironmentVariables($_).TrimEnd('\') } | Select-Object -Unique)) {
      foreach ($at in @($d, "$d\bin")) {
        try { if (Test-Path -LiteralPath "$at\$exe" -PathType Leaf -ErrorAction Stop) { return $at } } catch { continue }
      }
    }
  }
  return ''
}

# 행의 명령이 이 창에서 이름으로 안 서는데 설치 목록이 댄 자리에 서 있으면(`Find-InstalledCmdDir`) 그 폴더를 이 창의 PATH 끝과 사용자
#   PATH 끝에 심는다 — winget CLI 를 재기 전과 깐 뒤(`Install-WingetCli`)에 부른다. 재기 전에 심어야 PATH 밖에 깔린 것을 「없다」로 읽고 그
#   위에 다시 깔지 않는다. 사용자 PATH 에 심어야 새 터미널이 이름으로 부르고, 뒤에서 깐 행(`Back` — 자식의 창)이 찾은 자리가 부모에 닿는다
#   (부모는 거둔 뒤 레지스트리에서 PATH 를 다시 태운다). 사용자 PATH 끝에 붙여 새 터미널에서 기계 PATH 와 앞선 사용자 줄 뒤에 선다 —
#   다음 회차부터 이 창은 사용자 PATH 줄을 다 앞에 태우므로(`Update-RuntimePath`) 그 폴더도 이 창에서는 앞에 선다. 찾는 폴더가 이름이 맞는
#   항목의 바로 밑 · `bin` 뿐이라 남의 흔한 이름(python 따위)을 든 폴더가 잡힐 길은 좁다. 못 심으면 빨간 줄 · `$Fails` 다 — 새 터미널에서
#   그 명령이 안 선다.
function Add-InstalledCmdDir($C) {
  if (Get-Command $C.Cmd -ErrorAction SilentlyContinue) { return }
  $dir = Find-InstalledCmdDir $C
  if (-not $dir) { return }
  Add-ToPath $dir -Back
  $up = Add-ToUserPath $dir
  if ($up.Did -eq 'added') {
    Write-Host "  $($C.Label) — 설치된 위치를 Windows 앱 목록에서 찾아 사용자 PATH 에 추가함 ($dir) · 새로 여는 터미널부터 ``$($C.Cmd)`` 를 이름만으로 실행할 수 있음" -ForegroundColor Green
    if (-not $up.Notified) { Write-Host '    ! 실행 중인 프로그램에 변경을 알리지 못함 — 다음 로그온부터 새 터미널에 적용됨' -ForegroundColor Yellow }
  } elseif ($up.Did -ne 'kept') {
    $why = if ($up.Did -eq 'toolong') { 'PATH 가 {0:N0}자로 환경 변수 길이 제한({1:N0})을 넘음' -f $up.Len, $EnvVarMax } else { Say-Why $up.Err }
    Write-Host "  ! $($C.Label) — 설치된 위치($dir)를 사용자 PATH 에 추가하지 못함 — $why" -ForegroundColor Red
    $Fails.Add("$($C.Label) 폴더 (사용자 PATH)")
  }
}

# 짐의 데스크탑 앱 스위치를 읽는다 — 받는 것은 `#desktop-app` 의 값(없으면 빈 값), 내는 것은 @{ When = `:` 앞 낱말(offsite · yes ·
#   그 밖은 아무것도 안 깐다); Extra = `:` 뒤 목록(이제 안 쓴다 — 「데스크탑 앱 설치」 칸이 그것을 말하고 지나간다) }.
function Read-DesktopAppSwitch([string]$Directive) {
  if ($Directive -and $Directive -match '^\s*([A-Za-z]+)\s*:\s*(.*?)\s*$') { return @{ When = $Matches[1]; Extra = $Matches[2].Trim() } }
  return @{ When = [string]$Directive; Extra = '' }
}

# 데스크탑 앱 행이 이 자리에서 깔리나 — 받는 것은 `$DesktopApps` 의 행 · 스위치(`Read-DesktopAppSwitch` 의 `When`) · 사외인가, 내는
#   것은 참 · 거짓. 스위치 `yes` 는 행을 안 보고 깔고, `offsite` 는 행의 `When`(안 적으면 `offsite`)을 따른다 — `any` 는 늘, `offsite`
#   는 사외에서만. 「데스크탑 앱 설치」 칸과 `-Describe` 의 `app|` 줄이 이 한 자를 쓴다(설치 창의 안내 줄이 그 줄로 선다).
function Test-DesktopAppHere($Row, [string]$When, [bool]$Offsite) {
  $rowWhen = if ($Row.When) { $Row.When } else { 'offsite' }
  return [bool]($When -eq 'yes' -or ($When -eq 'offsite' -and ($rowWhen -eq 'any' -or $Offsite)))
}

# 제품을 이 자리에서 내놓나 — 받는 것은 `$Products` 의 행 · 사외인가, 내는 것은 참 · 거짓. 행의 `When` 이 `offsite` 면 사외에서만이고
#   그 밖(안 적음 · `any`)은 늘이다. `-Describe` 의 `product|` 줄과 「자리」 칸 뒤의 `$PickHeld` 가 이 한 자를 쓴다.
function Test-ProductHere($Row, [bool]$Offsite) {
  return [bool]($Row.When -ne 'offsite' -or $Offsite)
}

# 데스크탑 앱이 깔렸나를 세 값으로 잰다 — `@{ State = yes · no · unmeasured; Ver = 깔린 판(모르면 빈 글자); Probe = 못 잰 물음;
#   Why = 그 물음이 어떻게 졌나(`Add-UnmeasuredStep` 의 꼴) }`.
#   묻는 차례 — 시작 메뉴(`App`) → 윈도우의 설치 목록(`Reg` — `Uninstall` 의 `DisplayName` · `Appx` — 꾸러미 가족) → winget 목록.
#   하나라도 찾으면 `yes` 다. GUI 앱이라 `--version` 을 부를 이름이 없어 `Measure-Runs` 를 못 쓴다.
# ⚠ **이름은 「있다」만 세운다.** 시작 메뉴 이름과 `DisplayName` 은 벤더가 바꾸는 글자라, 못 찾은 것이 없는 것이 아니다. 「없다」는
#   꾸러미의 정체가 세운다 — `Appx` 행은 그 가족(게시자에 묶인 이름이고 그 행의 꼴이 그것뿐이다)이, 나머지는 `winget list --exact`
#   가 「깔린 꾸러미가 없다」(`$WingetNotInstalled`)로 답할 때만이다. winget 이 없거나 다른 값으로 지면 `unmeasured` 다 — 소스
#   인증서(`0x8A15005E`) · 인덱싱 지연이 흔하다.
#   `Appx` 행에는 winget 목록을 안 묻는다 — msstore 소스는 깔린 스토어 꼴 앱에 「안 깔렸다」를 내고, 막힌 회선에서는 열리지도 않는다.
# ⚠ **winget 에는 `--exact` 를 준다** — 없으면 Id 가 글자 조각으로 걸려 `Google.Antigravity` 가 `Google.AntigravityCLI` 에 「있음」을
#   낸다. 같은 까닭으로 `Reg` 는 이름 전체에 거는 `-like` 꼴이다 — `Antigravity CLI` 가 데스크탑 앱 곁에 선다.
function Measure-DesktopApp($A) {
  $hit = $false; $ver = ''
  try {
    $s = @(Get-StartApps -ErrorAction Stop | Where-Object { $_.Name -like "*$($A.App)*" })[0]
    if ($s) {
      $hit = $true
      # 스토어 꼴 손잡이(`가족!앱`)면 그 꾸러미의 판을 읽는다 — 판을 못 읽어도 「있다」는 그대로다.
      if ("$($s.AppID)" -match '^([^!]+)!') {
        $fam = $Matches[1]
        try { $ver = [string](@(Get-AppxPackage -Name ($fam -replace '_[^_]+$', '') -ErrorAction Stop |
                                Where-Object { $_.PackageFamilyName -eq $fam })[0].Version) } catch { }
      }
    }
  } catch { }
  if ($A.Reg) {
    $e = @(Get-UninstallEntries | Where-Object { $_.Name -like $A.Reg })[0]
    if ($e) { $hit = $true; if (-not $ver) { $ver = $e.Ver } }
  }
  if ($hit) { return @{ State = 'yes'; Ver = $ver; Probe = ''; Why = '' } }
  if ($A.Appx) {
    $probe = "Get-AppxPackage $($A.Appx)"
    try {
      $pkg = @(Get-AppxPackage -Name ($A.Appx -replace '_[^_]+$', '') -ErrorAction Stop |
               Where-Object { $_.PackageFamilyName -eq $A.Appx })[0]
    } catch { return @{ State = 'unmeasured'; Ver = ''; Probe = $probe; Why = '오류를 던져' } }
    if ($pkg) { return @{ State = 'yes'; Ver = [string]$pkg.Version; Probe = ''; Why = '' } }
    return @{ State = 'no'; Ver = ''; Probe = ''; Why = '' }
  }
  $probe = "winget list --id $($A.Id) --exact --source $($A.Source)"
  if (-not $A.Id -or $noWinget) { return @{ State = 'unmeasured'; Ver = ''; Probe = $probe; Why = 'winget 이 없어 안 불려' } }
  # `$WingetListCap` 울타리를 두른다 — 멎은 `winget list` 하나가 설치를 영구히 세우지 않게. 넘기면 「못 쟀다」다.
  $tl = [IO.Path]::GetTempFileName()
  $rc = Invoke-LoggedCapped 'winget' @('list','--id',$A.Id,'--exact','--source',$A.Source) $tl $WingetListCap -Quiet
  $txt = "$(Get-Content -LiteralPath $tl -Raw -Encoding UTF8 -ErrorAction SilentlyContinue)"
  Remove-Item -LiteralPath $tl, "$tl.err" -ErrorAction SilentlyContinue
  if ($rc -eq -2) { Add-ProbeOverflow $probe $WingetListCap }
  if ($rc -eq 0) {
    # 판은 표에서 Id 바로 뒤 칸이다 — 이름 칸은 빈칸을 품을 수 있어 Id 로 줄을 잡는다. Id 가 잘려 찍혔으면 판을 모른다.
    $m = [regex]::Match($txt, "(?m)(?<![\w.])$([regex]::Escape($A.Id))\s+(\S+)")
    return @{ State = 'yes'; Ver = $(if ($m.Success) { $m.Groups[1].Value } else { '' }); Probe = ''; Why = '' }
  }
  if ($rc -eq $WingetNotInstalled) { return @{ State = 'no'; Ver = ''; Probe = ''; Why = '' } }
  return @{ State = 'unmeasured'; Ver = ''; Probe = $probe; Why = (Format-ProbeWhy $rc $WingetListCap) }
}

# 깔렸나를 참 · 거짓으로 — 깐 뒤 「섰나」를 다시 묻는 자리가 쓴다. 못 잰 것은 거짓이다.
function Test-DesktopApp($A) {
  return ((Measure-DesktopApp $A).State -eq 'yes')
}

# WebView2 런타임의 판 — EdgeUpdate 의 `Clients\<$WebView2Guid>` 세 자리(기계 32 · 64 비트 보기 · 사용자)에서 `pv` 를 읽어 처음
#   것을 내고, 없으면 빈 글자다.
function Test-WebView2 {
  foreach ($p in @("HKLM:\SOFTWARE\WOW6432Node\Microsoft\EdgeUpdate\Clients\$WebView2Guid",
                   "HKLM:\SOFTWARE\Microsoft\EdgeUpdate\Clients\$WebView2Guid",
                   "HKCU:\SOFTWARE\Microsoft\EdgeUpdate\Clients\$WebView2Guid")) {
    try {
      $pv = (Get-ItemProperty -LiteralPath $p -Name pv -ErrorAction Stop).pv
      if ($pv) { return $pv }
    } catch { }
  }
  return ''
}

# 짝(`Requires` 의 winget id) 하나가 이 PC 에 섰나 — 내는 것 @{ Ver = 선 판(없으면 빈 글자); What = 화면에 댈 이름 }. 「데스크탑 앱」
#   걸음(짝이 안 선 행은 그 창에서 깐다)과 `Install-Requires` 가 이 한 자를 쓴다. 재는 자는 짝마다 다르다 — 짝이 늘면 여기에 한 갈래를 더한다.
# ⚠ **모르는 id 는 재지 않고 「안 섰다」다** — 「못 쟀다」를 「있다」로 접으면 설치가 조용히 안 서고, 그 실패는 앱 쪽에서 엉뚱한 사유로
#   나타난다. 그래서 그 짝은 늘 깐다.
function Measure-Require([string]$Id) {
  if ($Id -eq 'Microsoft.EdgeWebView2Runtime') { return @{ Ver = (Test-WebView2); What = 'WebView2 런타임' } }
  return @{ Ver = ''; What = $Id }
}

# 앱의 짝(`Requires`)을 먼저 세운다 — 다 있거나 섰으면 `$true`, 하나라도 못 세우면 빨간 줄 · `$Fails` 와 함께 `$false`.
#   짝마다 길 목록은 `$RequireRows` 의 그 id 행이 든다(공식 고정 주소의 설치본이 앞 · winget 이 뒤). 행이 없는 id 는 winget 하나다.
#   섰나는 길마다 `Measure-Require` 로 다시 잰다 — 설치본이 0 으로 끝나도 안 섰으면 다음 길로 간다. 재는 자가 없는 id(행이 없다)는 winget 이
#   0 으로 끝났나가 가른다.
function Install-Requires($A) {
  foreach ($id in @($A.Requires)) {
    if (-not $id) { continue }
    $have = Measure-Require $id
    if ($have.Ver) { Write-Host ('      · {0} — 설치되어 있음 {1}' -f $have.What, (Format-VerPart $have.Ver)); continue }
    $what = $have.What
    $req = $RequireRows[$id]
    $ways = if ($req) { Get-WalkWays $req '' } else { @(@{ Via = 'winget' }) }
    if ($noWinget -and -not @($ways | Where-Object { $_.Via -ne 'winget' }).Count) {
      Write-Host '      ! winget 이 없어 필요한 구성 요소를 설치할 수 없음 — 이 앱도 실행되지 않음' -ForegroundColor Red
      $script:Fails.Add("$($A.Label) (필요한 구성 요소 $id — winget 없음)")
      return $false
    }
    $res = Invoke-RowWays $what $req $ways 'install' {
      param($log)
      Say-Busy $what 'install' @('winget', "$($A.Label) 에 필요")
      Invoke-Logged 'winget' (@('install','--id',$id) + $WG) $log
    } { param($s) [bool]((Measure-Require $id).Ver -or (-not $req -and $s.Rc -eq 0)) }
    $rl = $res.Log
    if (-not $res.Won) {
      # 사유를 우리가 분류하지 않는다 — winget 이면 뱉은 끝 줄을 그대로 내고(`Show-Log`), 벤더 길이면 그 까닭을 낸다.
      $how = if ($null -eq $res.Rc) { $res.Why } else { "종료 코드 $($res.Rc)" }
      Write-Host ("      ! 필요한 구성 요소 설치 실패 ($how)$(if ($rl) { ' — 마지막 출력:' })") -ForegroundColor Red
      if ($rl) { Show-Log $rl 5; Remove-Item -LiteralPath $rl, "$rl.err" -ErrorAction SilentlyContinue }
      $script:Fails.Add("$($A.Label) (필요한 구성 요소 $id)")
      return $false
    }
    if ($rl) { Remove-Item -LiteralPath $rl, "$rl.err" -ErrorAction SilentlyContinue }
    Write-Host '      · 필요한 구성 요소 설치 완료'
  }
  return $true
}

# 데스크탑 앱 한 행(`$DesktopApps`)을 재고 할 일대로 깔거나 올린다 — 섰거나 이미 있으면 `$script:InstalledAppRows` 에, 이번에 깔았으면
#   `$script:JustInstalledApps` 에 남기고, 못 깔면 빨간 줄 · `$Fails`, 못 쟀으면 `Add-UnmeasuredStep` 이다.
#   실패를 우리가 분류하지 않는다 — 막히는 방식이 앱마다 다르고(소스 인증서 · 회선 정책 · 인자) 코드표로 옮기면 한 기계에서 본
#   것이 규칙 행세를 한다. 도구가 뱉은 끝 줄을 그대로 낸다(`Show-Log`).
function Install-DesktopApp($A) {
  Write-Host ''
  Write-Host "  $($A.Label)" -ForegroundColor Cyan
  $m = Measure-DesktopApp $A
  # 올리는 길은 한 자리가 가른다(`Get-UpgradeRoute`) — 갱신기 · 벤더 판 · winget 목록 · 올리지 않음. 깔 때는 길 목록을 앞에서부터 간다.
  $route = Get-UpgradeRoute $A $m.State
  $deskAct = Get-InstallAction $m.State $m.Ver $route.Found.Ver $route.Listed $true $route.Off
  $ways = @(Get-RowWays $A)
  # winget 을 안 타는 길이 있으면 winget 이 없어도 여기서 안 끝낸다. 깔린 앱은 winget 없이도 「있음」이다.
  if (($deskAct -eq 'install' -or $deskAct -eq 'hold') -and $noWinget -and -not @($ways | Where-Object { $_.Via -ne 'winget' }).Count) {
    Write-Host '  ! winget 이 없어 설치할 수 없음' -ForegroundColor Red
    $script:Fails.Add("$($A.Label) (winget 없음)")
    return
  }
  # ⚠ **못 쟀으면 깔지도 올리지도 않는다** — 못 잰 것을 「없다」로 읽으면 깔린 앱 위에 `winget install` 을 돌려 winget 목록의 판으로
  #   내린다.
  if ($deskAct -eq 'hold') {
    Add-UnmeasuredStep $A.Label $m.Probe '설치도 업데이트도 하지 않음' $m.Why
    return
  }
  if ($deskAct -ne 'install') {
    if ($deskAct -eq 'present')    { Write-Host "  설치되어 있음 $(Format-VerPart $m.Ver)" }
    # 제 갱신기가 있는 행은 winget 이 아니라 그것이 올린다 — 갱신기 파일이 없는 PC(다른 꼴로 깔린 앱)는 길이 가른 대로 간다.
    elseif ($route.Via -eq 'updater') { [void](Invoke-AppUpdater $A $m.Ver) }
    elseif ($route.Via -eq 'msix') { Update-MsixApp $A $m.Ver $route.Found }
    elseif ($deskAct -eq 'latest') { Write-Host "  최신 버전 $(Format-VerPart $m.Ver)"; Write-WingetAhead $A.Label $route }
    elseif ($deskAct -eq 'upgrade' -or $deskAct -eq 'upcheck') {
      [void](Invoke-RowUpgrade $A.Label $A $route $deskAct $A.Source)
      Write-UpgradeResult $A.Label $m.Ver (Measure-DesktopApp $A).Ver $deskAct
    }
    $script:InstalledAppRows[$A.Label] = $A
    return
  }
  # 짝이 먼저다 — 앱이 없을 때만 온다(앱이 섰으면 짝도 선 것이라 위에서 나갔다). 짝이 지면 앱을 시도하지 않는다 — 시도하면
  #   실패가 앱 이름으로 찍혀 까닭이 한 겹 숨는다.
  if ($A.Requires -and -not (Install-Requires $A)) { return }
  # 길 목록을 앞에서부터 간다 — 지면 다음 길이다. 판을 읽는 벤더 길은 이 PC 에서 탈 때만(`Get-WalkWays`) 가고, 늘 최신을 받는다.
  #   받기 · 울타리 · 돌리기에서 진 까닭은 그 길의 답(`Why`)이 든다 — 못 받은 것과 받았는데 진 것은 다른 명제라, 섞으면 회선이 막은
  #   자리에서 「설치가 실패했다」만 남는다.
  $res = Invoke-RowWays $A.Label $A (Get-WalkWays $A $m.State) 'install' {
    param($log)
    # 오래 걸리는 걸음은 들어가기 전에 말한다 — winget 은 `--silent` 로 수백 MB 를 받는 1~2분 동안 화면을 안 바꿔, 「도는 중」과
    #   「멈췄다」가 같은 화면이 된다. 소스는 기본(`winget`)이 아닐 때만 댄다(「winget · winget」이 안 찍히게).
    $src = if ($A.Source -and $A.Source -ne 'winget') { "winget · $($A.Source)" } else { 'winget' }
    Say-Busy $A.Label 'install' @($src, '수백 MB · 1~2분 걸릴 수 있음')
    Invoke-Logged 'winget' (@('install','--id',$A.Id,'--source',$A.Source) + $WGOpts) $log
  } { param($s) Test-DesktopApp $A }
  $won = $res.Won
  $rc = $res.Rc
  $wayWhy = $res.Why
  $al = $res.Log
  if (Test-DesktopApp $A) {
    Write-Host '  설치 완료' -ForegroundColor Green
    $script:JustInstalledApps[$A.App] = $true
    $script:InstalledAppRows[$A.Label] = $A
    # winget 이 깐 판은 벤더보다 늦을 수 있다 — 제 갱신기가 있는 행은 깐 자리에서 바로 최신으로 올린다. 판을 읽는 벤더 길로 섰으면 이미
    #   최신이라 안 부른다.
    if ($A.Upgrade.Via -eq 'updater' -and -not ($won -and $won.Via -eq 'vendor' -and $won.Read)) { [void](Invoke-AppUpdater $A (Measure-DesktopApp $A).Ver) }
  } elseif ($null -eq $rc -and $wayWhy) {
    # 마지막 길이 받기 · 울타리 · 띄우기에서 졌다 — 그 까닭은 위 노란 줄이 댔다.
    Write-Host "  ! 설치 실패 — 마지막 방법도 실패: $wayWhy" -ForegroundColor Red
    $script:Fails.Add("$($A.Label) ($wayWhy)")
  } elseif ($rc -eq 0) {
    # 종료 0 인데 앱이 없다 = 설치본이 제 일을 남에게 넘긴 것이다(스토어 스텁이 스토어 창을 띄우고 빠지는 갈래). 「설치 실패」로
    #   찍으면 거짓이고 사람이 눌러야 할 일 때문에 설치가 빨갛게 끝난다 — 진짜 실패는 0 이 아닌 값을 낸다.
    Write-Host '  · 창이 열렸습니다 — [다운로드]를 누르면 설치됩니다' -ForegroundColor Yellow
    Write-Host '     설치기는 그 창을 기다릴 수 없습니다 (넘겨받은 프로세스가 이미 끝남). 설치한 뒤 다시 실행하면 「설치되어 있음」으로 넘어갑니다.'
  } else {
    Write-Host ('  ! 설치 실패 — 종료 코드 {0}' -f $rc) -ForegroundColor Red
    # 설치본이 제 로그를 남기는 갈래면 그 끝 줄을 댄다 — 회선이 막은 자리에서는 막았다는 말이 그 안에 그대로 들어 있다.
    $log = $al
    if ($A.Log) {
      $own = [Environment]::ExpandEnvironmentVariables($A.Log)
      if (Test-Path -LiteralPath $own) { $log = $own }
    }
    if ($log) { Show-Log $log }
    $script:Fails.Add($A.Label)
  }
  if ($al) { Remove-Item -LiteralPath $al, "$al.err" -ErrorAction SilentlyContinue }
}

# ── 표의 한 행을 숨은 자식에서 깐다 — 오래 걸리는 행을 뒤 걸음과 겹쳐 돌릴 때 ─────────────────────────
# 쓰는 자리는 둘이다(`$RowChildKinds`) — 「데스크탑 앱」 걸음이 앱 여럿을 동시에 깔 때(`desktop`)와, 「CLI」 걸음이 표에서 `Back` 을 든
#   winget CLI 를 「Claude 플러그인」 걸음 끝까지 뒤에서 깔 때(`cli`)다.
# 자식은 이 몸통을 `-RowOnly <요청 파일>` 로 다시 띄운 것이다 — 라이브러리만 읽고 빗장 앞에서 그 갈래의 까는 손(`Run`) 한 번을 돌린 뒤
#   결과를 파일에 적고 나간다. 부모의 상태(`$Fails` · 깐 목록 · 못 잰 걸음 · 넘김)는 자식이 못 고치므로 결과 파일로 돌려받아 부모가
#   거둘 때 덧붙인다. 띄우기 · 기다리기 · 나무째 거두기는 백그라운드 부름(`Start-BackRun` · `Complete-BackRun` · `Stop-BackRuns`)이 든다.
# 세 손이 짝이다 — 같은 파일 이름(`<임시 폴더>\paisetup-<갈래>-<열쇠>-<8자>` 뒤에 `.json` 요청 · `.result.json` 결과 · `.detail.log` 세부
#   기록)을 쓴다.
#   `Start-RowChild` (부모) — 요청을 적고 자식을 띄운다. 요청은 부모가 이미 가른 값이다: 갈래 · 행의 열쇠 · winget 이 없나 · 올리기를
#     끄나 · 밤 회차인가 · 사람이 있나를 가르는 깃발 둘(`-Yes` · `-NoLaunch`) · 맨 앞에서 받은 「올릴 것」 목록(`$upgradable` — 못 받았으면
#     `null`).
#   `Invoke-RowChild` (자식) — 요청을 읽어 그 값을 이 프로세스의 같은 이름에 두고 그 갈래의 `Run` 을 돌린다. 화면 줄은 정보
#     스트림(`6>&1`)으로 받아 글 · 색 · 줄바꿈 없음을 그대로 적는다. 결과 — @{ Kind; Key; Lines = @(@{ T; C; N }); Fails; Installed; Just;
#     Unmeasured; Overflow; ProbeWhy; Threw; Sec }. `Installed` · `Just` 는 데스크탑 앱 갈래가 채우는 두 목록(`InstalledAppRows` ·
#     `JustInstalledApps`)에 그 행이 섰나다 — CLI 갈래는 그 목록을 안 건드려 늘 거짓이다. `Threw` 는 던진 까닭(파일:줄)이고 `Sec` 은 그 한
#     판의 초다. 다 쓴 뒤 이름을 옮긴다 — 부모는 파일이 있으면 답이 다 섰다고 읽는다. 세부 기록은 요청의 `.detail.log` 에 쓰고, 그 판의
#     초(`Add-RunSpan`)도 거기 남긴다.
#   `Complete-RowChild` (부모) — 그 행의 부름을 거두고(아직 돌면 기다리는 줄 · `Complete-BackRun`) 자식의 세부 기록을 부모의 것에
#     잇고, 화면 줄을 받은 그대로 다시 찍은 뒤 상태를 덧붙인다. 결과가 없으면(자식이 못 떴거나 죽었다) 빨간 줄 · `$Fails` 와 자식이 낸 끝
#     줄이다 — 다음 설치가 다시 잰다. 자식을 아예 못 띄웠으면 그 행을 이 창에서 깐다.
# ⚠ **자식의 진척 줄은 끄고 띄운다**(`$DownloadTicks`) — 화면 줄은 거둘 때 한꺼번에 찍혀, 받는 중의 눈금은 지난 일이 된다.
# ⚠ **자식이 바꾼 이 창의 환경은 부모에 안 온다** — 자식이 깔며 태운 PATH(`Update-RuntimePath`)는 자식 것이다. 깐 것을 이 창에서 부를
#   자리는 거둔 뒤 PATH 를 다시 태운다(「Claude 플러그인」 걸음 끝 · 「마무리」 끝의 CLI 거두기).
# ⚠ **자식은 표에 손으로 적힌 행만 안다** — 「준비」가 표에 덧붙이는 행(값 파일의 `#npm-global` 이 드는 npm CLI)은 자식에 없다. 그런 행을
#   이 길에 태우면 자식이 「표에 없는 열쇠」로 던진다.
# 갈래 표 — `Rows` 는 그 갈래의 표(이 몸통 머리의 손으로 적힌 표), `Run` 은 행 하나를 받아 재고 까는 함수의 이름(`& $kind.Run $row`),
#   `Span` 은 세부 기록의 구간 이름 머리다.
# ⚠ `Run` 은 함수 이름(글자)으로 든다 — 부름(`{ Install-DesktopApp $r }`)으로 적으면 이 줄이 그 함수를 부르는 흐름 문장으로 읽혀, 「데스크탑
#   칸은 하나」를 재는 검사(claude-config `check-dist-tool-autorun.ps1` 의 P5)가 둘로 센다.
$RowChildKinds = @{
  desktop = @{ Rows = { $DesktopApps }; Run = 'Install-DesktopApp'; Span = '데스크탑 앱' }
  cli     = @{ Rows = { $Clis };        Run = 'Install-WingetCli';  Span = 'CLI' }
}

function Start-RowChild([string]$Kind, $Row, [string]$Engine) {
  $stem = Join-Path ([IO.Path]::GetTempPath()) ("paisetup-$Kind-" + $Row.Key + '-' + [guid]::NewGuid().ToString('N').Substring(0, 8))
  $req = [ordered]@{ Kind = $Kind; Key = $Row.Key; NoWinget = [bool]$noWinget; NoUpgrade = [bool]$NoUpgrade; NightRun = [bool]$NightRun
                     Yes = [bool]$Yes; NoLaunch = [bool]$NoLaunch
                     Upgradable = $upgradable; Result = "$stem.result.json"; Detail = "$stem.detail.log" }
  [IO.File]::WriteAllText("$stem.json", ($req | ConvertTo-Json -Depth 4), (New-Object Text.UTF8Encoding($false)))
  $ps = Join-Path $env:SystemRoot 'System32\WindowsPowerShell\v1.0\powershell.exe'
  Start-BackRun $Row.Label $ps @('-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', $Engine, '-RowOnly', "$stem.json") `
    -Label $Row.Label -Keep @{ Stem = $stem; Clean = @("$stem.json", "$stem.result.json", "$stem.result.json.tmp", "$stem.detail.log") }
}

function Invoke-RowChild([string]$RequestFile) {
  $req = [IO.File]::ReadAllText($RequestFile, [Text.Encoding]::UTF8) | ConvertFrom-Json
  $out = [ordered]@{ Kind = "$($req.Kind)"; Key = "$($req.Key)"; Lines = @(); Fails = @(); Installed = $false; Just = $false
                     Unmeasured = @(); Overflow = @(); ProbeWhy = @{}; Threw = ''; Sec = 0.0 }
  # ⚠ `List[hashtable]` 을 `ToArray()` 로 꺼낸다 — `List[object]` 를 `@(…)` 로 싸면 이 파워셸(5.1)이 「Argument types do not match」로 던진다
  $lines = New-Object System.Collections.Generic.List[hashtable]
  $sw = [Diagnostics.Stopwatch]::StartNew()
  $span = "$($req.Kind)"
  try {
    $kind = $RowChildKinds["$($req.Kind)"]
    if (-not $kind) { throw "행 자식 갈래 표에 없는 갈래 — $($req.Kind)" }
    $span = $kind.Span
    $row = @(& $kind.Rows | Where-Object { $_.Key -eq $req.Key })[0]
    if (-not $row) { throw "$($kind.Span) 표에 없는 열쇠 — $($req.Key)" }
    $script:DetailLog        = "$($req.Detail)"
    $script:noWinget         = [bool]$req.NoWinget
    $script:NoUpgrade        = [bool]$req.NoUpgrade
    $script:NightRun         = [bool]$req.NightRun
    # 승인 창을 누를 사람이 있나(`Test-Attended`)는 이 두 깃발로 가른다 — 자식은 몸통 인자를 안 받아, 안 실으면 로그온 자동 실행(`-Yes
    #   -NoLaunch`)의 자식도 「사람이 있다」로 읽고 무인 회차에서 승인 창을 띄운다
    $script:Yes              = [bool]$req.Yes
    $script:NoLaunch         = [bool]$req.NoLaunch
    $script:upgradable       = if ($null -eq $req.Upgradable) { $null } else { , @($req.Upgradable | ForEach-Object { "$_" }) }
    $script:DownloadTicks    = $false
    $script:JustInstalledApps = @{}
    $script:InstalledAppRows  = @{}
    # 막대를 끈다 — 자식은 부모의 콘솔을 같이 쓴다(받기 · MSIX 세우기가 그 위에 막대를 그린다)
    $ProgressPreference = 'SilentlyContinue'
    try {
      & { & $kind.Run $row } 6>&1 | ForEach-Object {
        $m = if ($_ -is [Management.Automation.InformationRecord]) { $_.MessageData } else { $_ }
        if ($m -is [Management.Automation.HostInformationMessage]) {
          $lines.Add(@{ T = "$($m.Message)"; C = $(if ($null -ne $m.ForegroundColor) { "$($m.ForegroundColor)" } else { '' }); N = [bool]$m.NoNewLine })
        } else { $lines.Add(@{ T = "$m"; C = ''; N = $false }) }
      }
    } finally {
      $out.Sec = $sw.Elapsed.TotalSeconds
      try { Add-RunSpan "$span — $($row.Label)" '받기 · 설치 · 올리기 한 판 (백그라운드)' $out.Sec } catch { }
    }
    # 데스크탑 앱 갈래만 이 두 목록을 채운다 — CLI 행은 `App` 칸이 없어, 빈 이름을 열쇠로 물으면 던진다
    $out.Installed = [bool]$script:InstalledAppRows.ContainsKey("$($row.Label)")
    $out.Just      = [bool]($row.App -and $script:JustInstalledApps.ContainsKey($row.App))
  } catch {
    $at = ''
    try { $ii = $_.InvocationInfo; if ($ii -and $ii.ScriptName) { $at = ' ({0}:{1})' -f (Split-Path -Leaf $ii.ScriptName), $ii.ScriptLineNumber } } catch { }
    $out.Threw = "$(Say-Why $_)$at"
  } finally {
    $out.Lines      = $lines.ToArray()
    $out.Fails      = @($Fails)
    $out.Unmeasured = @($script:UnmeasuredSteps)
    $out.Overflow   = @($script:ProbeTimedOut)
    $out.ProbeWhy   = $script:ProbeWhy
    [IO.File]::WriteAllText("$($req.Result).tmp", ($out | ConvertTo-Json -Depth 6), (New-Object Text.UTF8Encoding($false)))
    Move-Item -LiteralPath "$($req.Result).tmp" -Destination "$($req.Result)" -Force
  }
}

function Complete-RowChild([string]$Kind, $Row) {
  $name = $Row.Label
  if (-not (Test-BackRun $name)) { return }
  $stem    = $script:BackRuns[$name].Keep.Stem
  $started = [bool]$script:BackRuns[$name].Proc
  $stray   = New-Object System.Collections.Generic.List[string]
  $done    = Complete-BackRun $name { param($l) $stray.Add($l) }
  $res = $null
  try { $res = [IO.File]::ReadAllText("$stem.result.json", [Text.Encoding]::UTF8) | ConvertFrom-Json } catch { }
  try {
    if ($script:DetailLog -and (Test-Path -LiteralPath "$stem.detail.log")) {
      [IO.File]::AppendAllText($script:DetailLog, [IO.File]::ReadAllText("$stem.detail.log", [Text.Encoding]::UTF8), (New-Object Text.UTF8Encoding($false)))
    }
  } catch { }
  try {
    if ($res) {
      if (-not @($res.Lines).Count) { Write-Host ''; Write-Host "  $($Row.Label)" -ForegroundColor Cyan }
      foreach ($l in @($res.Lines)) {
        $c = "$($l.C)"
        if ($c) { Write-Host "$($l.T)" -ForegroundColor $c -NoNewline:([bool]$l.N) } else { Write-Host "$($l.T)" -NoNewline:([bool]$l.N) }
      }
      foreach ($l in $stray) { Show-ChildLine $l }
      if ($res.Threw) {
        Write-Host "  ! $($Row.Label) — 중단됨: $($res.Threw) · 이 항목의 나머지는 건너뜀 (다음 설치에서 다시 확인)" -ForegroundColor Red
        $script:Fails.Add("$($Row.Label) (중단됨)")
      }
      Write-Host ('    · 백그라운드에서 진행함 — {0}초' -f [int]$res.Sec) -ForegroundColor DarkGray
      foreach ($f in @($res.Fails)) { if ("$f") { $script:Fails.Add("$f") } }
      if ($res.Installed) { $script:InstalledAppRows[$Row.Label] = $Row }
      if ($res.Just) { $script:JustInstalledApps[$Row.App] = $true }
      foreach ($u in @($res.Unmeasured)) {
        if ($u) { $script:UnmeasuredSteps.Add(@{ Step = "$($u.Step)"; Probe = "$($u.Probe)"; Held = "$($u.Held)"; Why = "$($u.Why)"; Redo = "$($u.Redo)" }) }
      }
      foreach ($o in @($res.Overflow)) { if ($o) { $script:ProbeTimedOut.Add(@{ Probe = "$($o.Probe)"; Site = [int]$o.Site; Cap = [int]$o.Cap }) } }
      if ($res.ProbeWhy) { foreach ($p in $res.ProbeWhy.PSObject.Properties) { $script:ProbeWhy[$p.Name] = "$($p.Value)" } }
    } elseif (-not $started) {
      Write-Host ''
      Write-Host "  ! $($Row.Label) — 백그라운드로 띄우지 못해 여기서 설치합니다 ($((Get-Content -LiteralPath $done.Log -Raw -ErrorAction SilentlyContinue).Trim()))" -ForegroundColor Yellow
      $kind = $RowChildKinds[$Kind]
      $daSw = [Diagnostics.Stopwatch]::StartNew()
      try { & $kind.Run $Row }
      finally { try { Add-RunSpan "$($kind.Span) — $($Row.Label)" '받기 · 설치 · 올리기 한 판' $daSw.Elapsed.TotalSeconds } catch { } }
    } else {
      Write-Host ''
      Write-Host "  $($Row.Label)" -ForegroundColor Cyan
      Write-Host "  ! 백그라운드 설치의 결과를 받지 못함 (종료 코드 $($done.Rc)) — 마지막 출력:" -ForegroundColor Red
      Show-Log $done.Log 5
      $script:Fails.Add("$($Row.Label) (백그라운드 설치의 결과를 받지 못함 — 다음 설치에서 다시 확인)")
    }
  } finally {
    Remove-Item -LiteralPath (@($done.Log) + @($done.Keep.Clean)) -ErrorAction SilentlyContinue
  }
}

# 깔린 확장과 그 판 — `@{ Vers = @{ Id = 판 }; Why = '' }`. 못 읽었으면 `Vers` 가 `$null` 이고 `Why` 가 그 까닭이다
#   (`Add-UnmeasuredStep` 의 꼴): 못 읽은 목록을 빈 목록으로 읽으면 깔린 확장을 「없다」로 보고 다시 깐다.
#   `$ExtListCap` 울타리를 두른다 — 멎은 `code` 하나가 설치를 영구히 세우지 않게. 넘기면 「못 쟀다」다.
function Get-ExtVersions {
  $log = [IO.Path]::GetTempFileName()
  try {
    $script:ProbeLaunch = $null
    $rc = Invoke-LoggedCapped 'code' @('--list-extensions','--show-versions') $log $ExtListCap -Quiet
    if ($rc -eq -2) { Add-ProbeOverflow 'code --list-extensions --show-versions' $ExtListCap }
    if ($rc -ne 0) { return @{ Vers = $null; Why = (Format-ProbeWhy $rc $ExtListCap $script:ProbeLaunch) } }
    $m = @{}
    foreach ($l in @(Get-Content -LiteralPath $log -Encoding UTF8 -ErrorAction SilentlyContinue)) {
      if ($l -match '^(.+)@([^@]+)$') { $m[$Matches[1]] = $Matches[2] }
    }
    return @{ Vers = $m; Why = '' }
  } finally { Remove-Item -LiteralPath $log, "$log.err" -ErrorAction SilentlyContinue }
}

# 고른 확장을 까는 한 자리 — 확장마다 같은 걸음을 적으면 함정(곧바로 물으면 아직 없다 · 인증서면 다른 병이다)을 사본마다
#   따로 지켜야 한다. 이 손과 `Complete-Extension` 이 한 쌍이다 — 이 손은 할 일을 가르고 빠진 확장의 묶음을 백그라운드로
#   띄우며(`Start-BackRun`), 거두기 · 깔았나 재기 · 결과 줄은 저 손이 든다. 할 일이 `hold` 인 행은 「안 한 걸음」(`Add-UnmeasuredStep`),
#   그 밖에 `install` 이 아닌 행은 결과 줄만 여기서 찍고, 못 깐 확장은 저 손의 빨간 줄 · `$Fails` 다.
# 빠진 확장은 `code` 한 번에 넘긴다(`--install-extension` 여럿) — `code` 를 띄울 때마다 node 가 새로 서고
#   마켓플레이스에 한 번 묻는 값이 VDI 에서 몇 초씩이라 확장 수만큼 쌓인다. 깔았나도 목록 한 번으로 잰다. `--force` 는 같은 판을
#   다시 받지 않는다(`already installed` 만 찍는다) — 느린 것은 `code` 를 띄우는 횟수다.
#   띄우기 앞에 한 줄을 찍는다 — 무엇을 백그라운드로 깔고 결과가 어디서 서는지를 댄다. 안 찍으면 이 걸음이 「완료」로 끝난 뒤 확장이
#   어디로 갔는지 화면이 말하지 않는다.
# `$Rows` 는 고른 확장의 행(`Id` · `Label`), `$Acts` 는 「VS Code 확장」 걸음이 행마다 `Get-InstallAction` 에서 받은 할 일이다
#   (`Id` → 할 일) — 깔린 확장은 `present` 라 판(`$Before`)만 찍는다(올리기는 VS Code 의 자동 갱신 몫). `$Probe` · `$Why` 는 못 쟀을 때
#   댈 물음과 그 까닭이다(`Add-UnmeasuredStep` 의 꼴).
# `code` 가 확장을 깔고 올리며 뱉는 줄 가운데 「받기 시작」만 진행 줄로 옮긴다 — 묶음 한 번이 끝나야 결과 줄이 서므로 그동안 무엇을
#   받는지 한 줄씩 댄다. 판정은 안 한다 — 깔았나는 뒤의 목록이 잰다. 이름은 확장 표(`$Extensions`)의 `Label` 로 옮기고, 표에 없는
#   것(딸려 오는 확장)은 안 낸다. 「받았다」 줄 · 모르는 줄(node 경고 · 머리 줄)도 안 낸다 — 확장마다 뒤의 결과 줄이 같은 말을 한다.
function Show-ExtProgress([string]$Line) {
  $name = { param($id) $r = @($Extensions | Where-Object { $_.Id -eq $id })[0]; if ($r) { $r.Label } }
  if ($Line -match "^Installing extension '([^']+)'") {
    $n = & $name $Matches[1]
    if ($n) { Write-Host "    · $n — 다운로드 중" -ForegroundColor DarkGray }
  }
}

function Install-Extension($Rows, [hashtable]$Acts, [hashtable]$Before, [string]$Probe, [string]$Why) {
  $todo = @()
  foreach ($x in @($Rows)) {
    $Id = $x.Id; $Label = $x.Label; $Act = $Acts[$Id]
    if ($Act -eq 'hold') {
      Add-UnmeasuredStep $Label $Probe '설치도 업데이트도 하지 않음' $Why
      continue
    }
    if ($Act -ne 'install') {
      Write-Host "  $Label — 설치되어 있음 $(Format-VerPart $Before[$Id])"
      continue
    }
    $todo += ,$x
  }
  if (-not $todo.Count) { return }
  $xa = @(); foreach ($x in $todo) { $xa += '--install-extension', $x.Id }
  Say-Busy (@($todo | ForEach-Object { $_.Label }) -join ' · ') 'background' @('code', '결과는 「공용 자산」 단계 끝에서 표시')
  Start-BackRun 'extensions' 'code' ($xa + '--force') -Label 'VS Code 확장' -Keep $todo
}

# 백그라운드로 띄운 확장 묶음을 거두고 깔았나를 잰다 — 「VS Code 확장」 걸음이 띄운 것(`Install-Extension`)의 나머지 반이다. 띄운 것이
#   없으면(빠진 확장이 없었다 · 그 걸음이 띄우기 전에 멎었다) 아무것도 안 한다. 부르는 자리는 흐름의 한 곳 — 「공용 자산」 걸음 경계의
#   `finally` 다(까닭은 그 자리). 그 사이 「CLI」 ~ 「공용 자산」 걸음이 겹쳐 돈다 — 그 걸음들은 `code` 를 안 부르고 VS Code 의 확장 폴더 ·
#   신뢰 목록을 안 건드린다.
# 묶음이 지면 하나씩 다시 깐다 — 묶음의 종료 값 하나로는 어느 확장이 졌는지 몰라서다. 하나만 넘긴 묶음은 다시 안 깐다. 다시 깔기는
#   앞에서 돈다(진 판에만 서는 갈래다). 결과 줄 · 실패 줄 · `$Fails` 는 앞에서 깔던 때와 같은 글이다.
function Complete-Extension {
  if (-not (Test-BackRun 'extensions')) { return }
  Write-Host ''
  Write-Host '  VS Code 확장 — 백그라운드 설치 결과' -ForegroundColor Cyan
  # 거둘 때는 아무 줄도 다시 안 찍는다 — 진행 줄은 「…중」 꼴이라 끝난 뒤에는 거짓이고, 진 판의 끝 줄은 아래 실패 줄이 편다
  $done = Complete-BackRun 'extensions' { }
  $todo = @($done.Keep)
  $ids = @($todo | ForEach-Object { $_.Id })
  $rc = $done.Rc; $xl = $done.Log
  $rcs = @{}; $logs = @{}
  if ($rc -ne 0 -and $todo.Count -gt 1) {
    Write-Host "  (확장 $($todo.Count)개를 한 번에 설치하다가 code 가 종료 코드 $rc 로 끝남 — 하나씩 다시 설치합니다)"
    foreach ($x in $todo) {
      Say-Busy $x.Label 'install' @('code')
      $logs[$x.Id] = [IO.Path]::GetTempFileName()
      $rcs[$x.Id]  = Invoke-Logged 'code' @('--install-extension',$x.Id,'--force') $logs[$x.Id] ${function:Show-ExtProgress}
    }
  } else {
    foreach ($x in $todo) { $rcs[$x.Id] = $rc; $logs[$x.Id] = $xl }
  }
  # ⚠ **곧바로 물으면 아직 없을 수 있다** — VS Code 가 떠 있으면 설치가 그 인스턴스로 넘어가고 명령은 바로 돌아와, 그때 목록을
  #   물으면 멀쩡한 설치가 실패로 찍힌다. 몇 초를 두고 다시 묻는다.
  # 묻는 한 번마다 `$ExtListCap` 울타리를 두른다. 목록을 못 읽었으면(넘김 · 0 아닌 값) 더 안 묻고 「깔았나를 못 쟀다」로
  #   남긴다 — 못 읽은 목록은 빈 목록이 아니다.
  $listExt = {
    $ll = [IO.Path]::GetTempFileName()
    try {
      $script:ProbeLaunch = $null
      $lrc = Invoke-LoggedCapped 'code' @('--list-extensions') $ll $ExtListCap -Quiet
      @{ Rc = $lrc; Launch = $script:ProbeLaunch; Ids = @(Get-Content -LiteralPath $ll -Encoding UTF8 -ErrorAction SilentlyContinue | ForEach-Object { "$_".Trim() }) }
    } finally { Remove-Item -LiteralPath $ll, "$ll.err" -ErrorAction SilentlyContinue }
  }
  #   다시 묻기는 깐 확장이 다 뜰 때까지 다섯 번 · 2초 틈이다 — 느린 `code` 에서도 그 횟수는 묻는다(끝 시각으로 자르면 한 번이 몇 초 걸리는
  #   PC 에서 다시 묻기가 한두 번으로 줄어 늦게 뜬 확장을 「설치 실패」로 찍는다). 목록을 못 읽은 물음이 하나라도 나면 그 자리에서 멈춘다 —
  #   넘김이 횟수의 곱으로 쌓이지 않는다.
  $ls = & $listExt
  $missing = { @($ids | Where-Object { $ls.Ids -notcontains $_ }).Count }
  for ($i = 0; $i -lt 5 -and (& $missing) -and $ls.Rc -eq 0; $i++) {
    Start-Sleep -Seconds 2
    $ls = & $listExt
  }
  # 넘김은 물음 하나에 한 줄이다 — 목록은 확장 모두가 한 번에 물었다.
  if ($ls.Rc -eq -2 -and (& $missing)) { Add-ProbeOverflow 'code --list-extensions' $ExtListCap }
  foreach ($x in $todo) {
    $Id = $x.Id; $Label = $x.Label; $rc = $rcs[$Id]; $xlog = $logs[$Id]
    if ($ls.Ids -notcontains $Id -and $ls.Rc -ne 0) {
      Add-UnmeasuredStep $Label 'code --list-extensions' '설치 여부를 확인하지 못함' (Format-ProbeWhy $ls.Rc $ExtListCap $ls.Launch)
    } elseif ($ls.Ids -contains $Id) {
      Write-Host "  $Label — 설치 완료" -ForegroundColor Green
    } else {
      # 까닭을 편다 — 「! 설치 실패」 한 줄만 내면 다음 사람이 열어 볼 자리가 없다.
      Write-Host "  ! $Label 설치 실패 (code 종료 코드 $rc) — 마지막 출력:" -ForegroundColor Red
      Show-Log $xlog
      Write-Host '     10초를 기다려도 설치 목록에 나타나지 않았습니다.'
      # 인증서면 다른 병이다 — 「self signed certificate」 는 VS Code 의 흠이 아니라 길에 TLS 를 가로채는 장비가 있는데 Node 가
      #   그 CA 를 모른다는 말이다. 안 짚으면 사람은 VS Code 를 다시 깔러 간다.
      $said = (Get-Content -LiteralPath $xlog -ErrorAction SilentlyContinue) -join "`n"
      if ($said -match 'self.signed certificate|unable to (verify|get local issuer)|UNABLE_TO_|CERT_') {
        Write-Host '     ↑ 인증서 문제입니다 — 연결 경로에 TLS 를 가로채는 장비가 있는데 Node 가 그 CA 를 모릅니다.' -ForegroundColor Yellow
        Write-Host '        VS Code 를 다시 설치해도 해결되지 않습니다. 위 「Node 신뢰 배선」 항목을 먼저 확인하세요.'
      }
      Write-Host '     VS Code 가 열려 있으면 모두 닫고 다시 실행하세요.'
      Write-Host "     직접 설치하려면:  code --install-extension $Id --force"
      $Fails.Add("VS Code 확장 ($Label)")
    }
  }
  Remove-Item -LiteralPath (@($xl) + @($logs.Values) | Select-Object -Unique) -ErrorAction SilentlyContinue
}

# 씨앗이 드는 파이썬 패키지를 까는 부름을 백그라운드로 띄운다 — 받는 것: 값 파일의 `#pip-packages` 이름들. `-Now` 는 띄운 자리에서 바로
#   거두는 판(「공용 자산」 걸음이 앞에서 띄운 것이 없을 때)이라 「설치 중」 줄을 찍는다. 거두기 · 결과 줄은 `Complete-PipPackages` 가 든다.
#   무엇을 왜 까는지는 「공용 자산」 걸음의 「씨앗이 드는 파이썬 패키지」 칸이 든다.
# ⚠ **못 쟀으면 건너뛰지 않는다** — 넘김을 「없다」로 읽고 건너뛰면 값 파일이 청한 패키지가 끝 검증에도 안 잡힌 채 초록으로 끝난다.
#   「안 한 걸음」으로 남긴다.
# ⚠ **`pip` 가 아니라 `python -m pip` 로 깐다.** `pip` 를 따로 부르면 어느 파이썬의 것인지 PATH 가 따로 정해, 부품을 부르는 `python` 과
#   갈릴 수 있다.
# ⚠ **빈 작업 폴더에서 부른다**(`-EmptyCwd`) — `-m` 은 작업 폴더를 `sys.path` 맨 앞에 둬, 그 폴더의 `pip.py` · `pip/` 가 돈다. `-P` 는 3.11
#   앞 판이 못 받고 `-I` 는 사용자 자리(`--user` 꼴 설치의 자리)를 버린다.
# 막힌 망에 오래 붙잡히지 않게 기다림과 되풀이를 줄인다(`--timeout 15 --retries 1`). `--no-compile` 은 깐 `.py` 마다 `.pyc` 를 미리 쓰지
#   않는다 — 작은 파일 수천 개(numpy · onnxruntime · lxml)를 쓰는 몫이 VDI 에서 크고, 첫 `import` 가 그 파일만 한 번 짓는다. 그 첫 짓기가
#   쓰는 자리는 패키지가 깔린 자리라 사용자가 쓸 수 있다 — 설치기의 파이썬은 사용자 범위(`InstallAllUsers=0`)고, 기본 자리에 못 쓰는
#   파이썬이면 pip 가 사용자 자리(`--user` 꼴 · 「사용자 범위 명령 자리」 칸)로 물러선다.
function Start-PipPackages([string[]]$Pkgs, [switch]$Now) {
  $names = $Pkgs -join ' · '
  $pipPython = Measure-Runs 'python' '--version'
  if ($pipPython -eq 'unmeasured') { Add-UnmeasuredStep "파이썬 패키지($names)" 'python --version' '설치하지 않음'; return }
  if ($pipPython -ne 'yes') { Write-Host "  파이썬 패키지($names) — 건너뜀: 이 창에서 python 이 실행되지 않음"; return }
  if ($Now) { Say-Busy "파이썬 패키지($names)" 'install' @('pip') }
  else      { Say-Busy "파이썬 패키지($names)" 'background' @('pip', '결과는 「공용 자산」 단계에서 표시') }
  $pipArgs = @('-m', 'pip', 'install', '--disable-pip-version-check', '--no-input', '--no-compile',
               '--timeout', '15', '--retries', '1') + $Pkgs
  # 기다리는 줄은 앞서 띄운 판에만 찍는다 — 바로 거두는 판(`-Now`)은 바로 위 줄이 이미 「설치 중」이다
  $label = if ($Now) { '' } else { '파이썬 패키지' }
  Start-BackRun 'pip' 'python' $pipArgs -EmptyCwd -Label $label -Keep $names
}

# 백그라운드로 띄운 파이썬 패키지 부름을 거두고 결과 줄을 찍는다 — 띄운 것이 없으면 아무것도 안 한다. 부르는 자리는 「공용 자산」 걸음
#   경계의 `finally` 하나다 — 그 걸음이 도중에 멎어도 거둬, 뒤 걸음(설정 저장소의 훅이 `pip install --user` 를 부른다)과 겹치지 않는다.
# 못 깔아도 빨강으로 안 끝낸다 — 회사망이 패키지 저장소를 막는 자리가 있고, 없으면 줄이기가 「PIL 이 없다」와 까는 명령을 대며 원본
#   치수로 물러나 조용히 무너지지 않는다. 말은 하고 뱉은 끝 줄을 편다. 거둘 때 다시 찍는 줄은 pip 의 경고 · 오류 머리 줄(`WARNING:` ·
#   `ERROR:`)을 `Show-ChildLine` 에 넘긴 것 — 화면에는 그 가운데 경보만 오른다. 진행 줄(`Collecting` · `Installing collected packages`)은
#   안 찍는다 — 「…중」 꼴이라 끝난 뒤에는 거짓이다.
function Complete-PipPackages {
  if (-not (Test-BackRun 'pip')) { return }
  $done = Complete-BackRun 'pip' { param($l) if ($l -match '^(WARNING|ERROR):') { Show-ChildLine $l } }
  $names = "$($done.Keep)"
  if ($done.Rc -eq 0) {
    Write-Host "  파이썬 패키지 — 설치 완료 ($names)" -ForegroundColor Green
  } else {
    Write-Host "  ! 파이썬 패키지($names) — 설치 실패 (종료 코드 $($done.Rc)). 그림 축소 기능은 원본 크기로 대신합니다 · 마지막 출력:" -ForegroundColor Yellow
    Show-Log $done.Log
  }
  Remove-Item -LiteralPath $done.Log -ErrorAction SilentlyContinue
}

# Teams 로 보내기 · 답장이 쓰는 PowerShell 모듈(`$GraphModule`)을 이 PC 에 까나 — 그 스킬이 가는 도구 홈이 하나라도 있으면 참이다. 조건은
#   스킬 표가 든다(`Get-FreeSkillNames` — 고른 제품 · 사내에서만): 여기 다시 적으면 스킬은 갔는데 모듈이 안 오는 PC 가 생긴다.
function Test-GraphModuleWanted {
  foreach ($t in $FreeSkillHomes.Keys) {
    if (-not $FreeSkillHomes[$t].Hold -and @(Get-FreeSkillNames $t) -contains $GraphModuleSkill) { return $true }
  }
  return $false
}

# 그 모듈을 재고 까는 자식을 백그라운드로 띄운다 — 받는 것: 자식의 파일 자리(`install/graph-module.ps1`). 있나 · 받기 · 열리나는 자식이 다
#   든다. `-Now` 는 띄운 자리에서 바로 거두는 판이다(`Start-PipPackages` 와 같다). 거두기 · 결과 줄은 `Complete-GraphModule` 이 든다.
# 내 계정(`CurrentUser`)에 깔아 관리자 승인이 안 뜬다. 자리는 윈도가 대는 「문서」 폴더라, OneDrive 로 옮긴 PC 도 PowerShell 이 그대로 찾는다.
function Start-GraphModule([string]$Hand, [switch]$Now) {
  if ($Now) { Say-Busy $GraphModuleLabel 'install' @($GraphModule.Name) }
  else      { Say-Busy $GraphModuleLabel 'background' @($GraphModule.Name, '결과는 「공용 자산」 단계에서 표시') }
  $ps = Join-Path $env:SystemRoot 'System32\WindowsPowerShell\v1.0\powershell.exe'
  Start-BackRun 'graph-module' $ps @('-NoProfile', '-NonInteractive', '-ExecutionPolicy', 'Bypass', '-File', $Hand,
                                     '-Name', $GraphModule.Name, '-MinVersion', $GraphModule.Version) `
    -CapSec $GraphModuleCap -Label $(if ($Now) { '' } else { $GraphModuleLabel })
}

# 띄운 것을 거두고 결과 줄을 찍는다 — 띄운 것이 없으면 아무것도 안 한다. 부르는 자리는 「공용 자산」 걸음 경계의 `finally` 하나다.
#   끝 검증 칸이 읽을 답을 `$script:GraphModuleSaid` 에 남긴다 — @{ Ok; Say }.
# 못 깔아도 빨강이 아니다 — 갤러리를 막는 망이 있고, 그 기능 하나 말고는 설치가 다 선다. 자식의 글은 세부 기록이 든다.
# 장부에는 이번에 우리가 깐 것만 적는다(자리 `module` · 그 안의 자리는 판 · 값은 모듈 폴더) — 걷어내기가 그 줄의 판만 지워, 전부터 있던 모듈은
#   사람 것으로 남는다. 판마다 한 줄이라 까는 판을 올린 뒤에도 앞서 깐 판을 함께 걷는다.
function Complete-GraphModule {
  if (-not (Test-BackRun 'graph-module')) { return }
  $said = New-Object System.Collections.Generic.List[string]
  $done = Complete-BackRun 'graph-module' { param($l) if ($l -like 'graph-module|*') { $said.Add($l) } }
  $c = if ($said.Count) { $said[$said.Count - 1].Split('|') } else { @('', '', '', '') }
  $name = $GraphModule.Name
  $put = @($said | Where-Object { $_ -clike 'graph-module|put|*' }) | Select-Object -Last 1
  if ($put) {   # 깔았는데 안 열리거나 열어 보다 멈춘 것도 우리가 깐 것이다
    $p = $put.Split('|')
    $L = Read-RunLedger $ClaudePlantLedger
    Set-LedgerRow $L 'module' $p[2] $name $GraphModuleBy $p[3]
    $null = Save-PlantLedger $L
  }
  if ($done.Rc -eq 0 -and $c[1] -cin @('present', 'installed')) {
    $script:GraphModuleSaid = @{ Ok = $true; Say = "$name $($c[2])" }
    if ($c[1] -ceq 'present') { Write-Host "  $GraphModuleLabel — 이미 있음 ($name $($c[2]))" }
    else { Write-Host "  $GraphModuleLabel — 설치 완료 ($name $($c[2]) · 처음 보낼 때 본인 로그인이 한 번 필요합니다)" -ForegroundColor Green }
  } else {
    $why = if ($done.Rc -eq -2) { "${GraphModuleCap}초 안에 끝나지 않아 중지함" }
           elseif ($c[1] -ceq 'failed') { $c[2] }
           else { "설치가 결과를 남기지 않고 끝남 (종료 코드 $($done.Rc))" }
    if ($why.Length -gt 260) { $why = $why.Substring(0, 260).TrimEnd() + '…' }
    $script:GraphModuleSaid = @{ Ok = $false; Say = $name }
    Write-Host "  ! $GraphModuleLabel — 준비하지 못해 Teams 로 보내기 · 답장이 안 됩니다: $why · 다음 설치에서 다시 시도합니다" -ForegroundColor Yellow
  }
  Remove-Item -LiteralPath $done.Log -ErrorAction SilentlyContinue
}

# npm 이 제 기록에 적은 그 패키지들 — 패키지 이름마다 `@{ State = yes · no · unmeasured; Ver = 깔린 판(모르면 빈 글자); Probe; Why }`
#   (`Add-UnmeasuredStep` 의 꼴)를 든 표. `npm ls -g <pkg…> --depth=0 --json` 의 `dependencies.<pkg>` 가 있으면 `yes`, JSON 을 냈는데
#   없으면 `no` 다. npm 으로 깐 CLI 가 깔렸나와 그 판은 이 자 하나가 잰다 — 「CLI」 걸음과 끝 검증이 같이 쓴다.
# 고른 패키지를 한 번에 묻는다 — npm 을 띄울 때마다 node 가 새로 서는 값이 패키지 수만큼 쌓인다. 이름을 넘겨
#   거르는 것은 하나씩 물을 때와 같다: 넘긴 이름의 꼴(있는 것만 `dependencies` 에 · 맨바닥의 `ENOENT`)이 하나씩 물을 때와 같고
#   (npm 11), 넘긴 이름 밖의 전역 패키지는 이 물음에 안 든다. 물음이 지면 넘긴 패키지가 다 그 하나에 걸린 못 잼이다.
# ⚠ **그 CLI 를 띄워 재지 않는다** — 첫 실행에 제 짐을 푸는 CLI 는 첫 `--version` 이 울타리(`$ProbeCap`)를 넘겨, npm 이 성공한
#   설치가 「설치 실패」 · 끝 검증 `[?]` 로 선다. 이 기록의 글자는 node 가 다 선 뒤에 나와 DRM 이 끼는 PC 에서도 안
#   잃는다.
# ⚠ **종료코드로 안 가른다** — npm 은 그 패키지가 없거나 전역 폴더에 군더더기가 있으면 1 로 끝나면서도 JSON 은 온전히 낸다. 못
#   띄웠거나 npm 이 오류를 적었으면 `unmeasured` 다 — 「없다」가 아니다. 넘겼으면 아래 전역 폴더로 다시 재고, 그것도 못
#   재야 `unmeasured` 다. 넘김의 `Why` 는 비운다(`Add-UnmeasuredStep` 이 `$ProbeCap` 넘김 글로 채운다).
# 맨바닥 PC 의 `ENOENT` 는 「없다」다 — 전역 폴더(`$NpmGlobalDir`)는 첫 `npm install -g` 가 만들어, 그 전에는 npm 이 그 자리를 못
#   읽고 `error.code = ENOENT` 를 적는다. 그때 전역 패키지가 사는 폴더를 묻고(`$askRoot`), 그 폴더가 정말 없으면 깔린 것이
#   없다는 잰 값이다. 폴더가 있는데 `ENOENT` 거나 그 물음이 졌으면 그대로 못 쟀다다.
# ⚠ **돌았는데 JSON 이 없으면 한 번 더 묻고, 그래도 없으면 전역 폴더를 직접 읽는다**. Fasoo DRM 이 끼는 회사 PC 는
#   금방 끝나는 짧은 실행의 stdout 을 삼킬 수 있다( 의 python 과 같은 그림) — 그 한 번으로 CLI 깔기가 통째로 빠졌다. 폴더가
#   없으면 깔린 것이 없고, 있으면 패키지 폴더가 곧 npm 이 `ls` 로 읽는 기록이다(판은 그 `package.json`). 폴더를 못 물었으면 못 쟀다고
#   남기되, 까닭에 마지막 판의 종료 값 · stdout · stderr 끝 줄을 단다. 진 판마다 받은 글 원문은 세부 기록에 남긴다 — 재는 부름이라
#   러너(`-Quiet`)는 안 남긴다.
# ⚠ **넘겨도 다시 묻지 않고 전역 폴더를 직접 읽는다** — 맨바닥 PC 에서는 이 물음이 그 판에 막 깐 node 의 첫 npm 이라(캐시를 처음
#   세우고 백신이 새 파일을 훑는다) 다른 설치와 겹치면 울타리를 넘는다. 그 한 번에 CLI 깔기가 통째로 빠지면 뒤의 로그인 · 훅 신뢰 ·
#   브라우저 MCP 가 줄줄이 진다. 같은 npm 을 또 띄우면 울타리만 한 번 더 먹는다. 폴더로 잰 판은 넘김을 끝 검증의 넘김 목록에 안
#   올린다 — 못 잰 것이 없다. 폴더도 못 물었을 때만 이 물음의 넘김으로 남긴다.
function Measure-NpmGlobal([string[]]$Pkgs) {
  $probe  = "npm ls -g $($Pkgs -join ' ') --depth=0 --json"
  $lsArgs = @('ls','-g') + $Pkgs + @('--depth=0','--json')
  # 물음 하나가 낸 값을 넘긴 패키지마다 — 판은 없다
  $each = { param([string]$State, [string]$P, [string]$W) $m = @{}; foreach ($k in $Pkgs) { $m[$k] = @{ State = $State; Ver = ''; Probe = $P; Why = $W } }; $m }
  # JSON 을 못 받은 판의 까닭 — 「``명령`` 이 …」 뒤에 이어 읽힌다. 글은 한 줄로 자르고 주소에 박힌 자격은 가린다
  $cut  = { param([string]$S) $s = "$S".Trim(); if ($UrlCredential) { $s = $s -replace $UrlCredential, '***@' }; if ($s.Length -gt 120) { $s.Substring(0, 120) + '…' } else { $s } }
  $miss = { param($Rc, [string]$Out, [string]$Err)
    $bits = @(('종료 값 {0} (0x{0:X8})' -f $Rc), "stdout $([Text.Encoding]::UTF8.GetByteCount("$Out")) B")
    $o1 = @("$Out" -split "`r?`n" | Where-Object { $_.Trim() })
    if ($o1.Count) { $bits += "stdout 첫 줄 「$(& $cut $o1[0])」" }
    $e1 = @("$Err" -split "`r?`n" | Where-Object { $_.Trim() })
    $bits += if ($e1.Count) { "stderr 끝 줄 「$(& $cut $e1[-1])」" } else { 'stderr 없음' }
    "JSON 을 안 내($($bits -join ' · '))" }
  # `npm ls` 를 한 번 묻는다 — @{ Rc; J; Miss }. 돌았는데 JSON 이 없는 판만 `Miss` 가 선다
  $ask = {
    $log = [IO.Path]::GetTempFileName()
    $took = [Diagnostics.Stopwatch]::StartNew()
    try {
      $rc = Invoke-LoggedCapped 'npm' $lsArgs $log $ProbeCap -Quiet
      $out = ''; $err = ''
      try { $out = [IO.File]::ReadAllText($log, [Text.Encoding]::UTF8) } catch { }
      try { $err = [IO.File]::ReadAllText("$log.err", [Text.Encoding]::UTF8) } catch { }
      $j = $null; $why = ''
      if ($rc -ne -1 -and $rc -ne -2) {
        if ("$out".Trim()) { try { $j = $out | ConvertFrom-Json } catch { } }
        if (-not $j) {
          $why = & $miss $rc $out $err
          try { Add-RunDetail 'npm' $lsArgs $rc $took.Elapsed.TotalSeconds @($log, "$log.err") 'JSON 없음' } catch { }
        }
      }
      @{ Rc = $rc; J = $j; Miss = $why }
    } finally { Remove-Item -LiteralPath $log, "$log.err" -ErrorAction SilentlyContinue }
  }
  # 전역 패키지가 사는 폴더 — @{ Rc; Root }. 배선이 이미 물은 전역 자리(`npm prefix -g`)가 있으면 node 를 다시 띄우지 않고 그 아래
  #   `node_modules` 다(윈도의 npm 꼴). 없으면 `npm root -g` 에 묻는다. 못 물었으면 `Root` 가 빈 글자다
  $askRoot = {
    if ($script:NpmGlobalAsk -and $script:NpmGlobalAsk.State -eq 'asked') { return @{ Rc = 0; Root = (Join-Path $NpmGlobalDir 'node_modules') } }
    $rl = [IO.Path]::GetTempFileName()
    try {
      $rrc  = Invoke-LoggedCapped 'npm' @('root','-g') $rl $ProbeCap -Quiet
      $root = ("$(@(Get-Content -LiteralPath $rl -Encoding UTF8 -ErrorAction SilentlyContinue | Where-Object { "$_".Trim() })[0])").Trim()
    } finally { Remove-Item -LiteralPath $rl, "$rl.err" -ErrorAction SilentlyContinue }
    if ($rrc -eq -2) { Add-ProbeOverflow 'npm root -g' $ProbeCap }
    @{ Rc = $rrc; Root = $(if ($rrc -eq 0) { $root } else { '' }) }
  }
  $r = & $ask
  if ($r.Miss) { $r = & $ask }
  if ($r.Rc -eq -1) { return (& $each 'unmeasured' $probe (Format-ProbeWhy $r.Rc $ProbeCap)) }
  $j = $r.J
  if (-not $j) {
    $over = $r.Rc -eq -2
    $gr = & $askRoot
    if (-not $gr.Root) {
      if ($over) { Add-ProbeOverflow "npm ls -g $($Pkgs -join ' ')" $ProbeCap; return (& $each 'unmeasured' $probe '') }
      if ($gr.Rc -eq -2) { return (& $each 'unmeasured' 'npm root -g' '') }
      return (& $each 'unmeasured' $probe "두 번 다 $($r.Miss)")
    }
    $how = if ($over) { "${ProbeCap}초 안에 안 끝나" } else { 'JSON 을 두 번 못 받아' }
    try { Add-RunSpan 'npm 기록' "$how 전역 폴더($($gr.Root))를 직접 읽음" 0 } catch { }
    if (-not (Test-Path -LiteralPath $gr.Root)) { return (& $each 'no' '' '') }
    $m = @{}
    foreach ($k in $Pkgs) {
      $pd = Join-Path $gr.Root $k
      if (-not (Test-Path -LiteralPath $pd)) { $m[$k] = @{ State = 'no'; Ver = ''; Probe = ''; Why = '' }; continue }
      $v = ''
      try { $v = ("$((Get-Content -LiteralPath (Join-Path $pd 'package.json') -Raw -Encoding UTF8 -ErrorAction Stop | ConvertFrom-Json).version)").Trim() } catch { }
      $m[$k] = @{ State = 'yes'; Ver = $v; Probe = ''; Why = '' }
    }
    return $m
  }
  if ($j.error) {
    if ("$($j.error.code)" -eq 'ENOENT') {
      $gr = & $askRoot
      if ($gr.Rc -eq -2) { return (& $each 'unmeasured' 'npm root -g' '') }
      if ($gr.Root -and -not (Test-Path -LiteralPath $gr.Root)) { return (& $each 'no' '' '') }
    }
    return (& $each 'unmeasured' $probe '오류를 적어')
  }
  $m = @{}
  foreach ($k in $Pkgs) {
    $d = if ($j.dependencies) { $j.dependencies.$k } else { $null }
    $m[$k] = if (-not $d) { @{ State = 'no'; Ver = ''; Probe = ''; Why = '' } }
             else { @{ State = 'yes'; Ver = ("$($d.version)").Trim(); Probe = ''; Why = '' } }
  }
  return $m
}

# npm 이 「깔았다」 한 CLI 가 진짜 실행 파일 대신 자리표시만 들었나 — `@{ State; Probe; Why }`. 행의 `NativeBin` 파일이 4 KB 밑이면
#   `yes`(꾸러미의 postinstall 이 자리표시로 보는 문턱과 같다)이고, 그보다 크거나 없거나 행에 `NativeBin` 이 없으면 `no` 다 — 깔렸나는
#   npm 의 기록이 든다. npm 전역 자리를 못 물었으면(`$script:NpmGlobalAsk` 가 `asked` 가 아니다) `unmeasured` 와 그 물음 · 까닭이다
#    — 그때의 `$NpmGlobalDir` 는 물러선 값이라 그 PC 의 전역 자리가 아닐 수 있고, 거기 없는 파일은 「자리표시 아님」이 아니다.
# ⚠ **띄워서 재지 않는다** — 자리표시는 실행 파일이 아니라 띄우면 윈도가 「지원되지 않는 16비트 응용 프로그램」 창을 띄운다.
function Measure-NpmNativeStub($Row) {
  if (-not $Row.NativeBin) { return @{ State = 'no'; Probe = ''; Why = '' } }
  if ($script:NpmGlobalAsk.State -ne 'asked') { return @{ State = 'unmeasured'; Probe = $script:NpmGlobalAsk.Probe; Why = $script:NpmGlobalAsk.Why } }
  $stub = $false
  try {
    $f = Join-Path (Join-Path (Join-Path $NpmGlobalDir 'node_modules') $Row.Pkg) $Row.NativeBin
    $stub = ((Get-Item -LiteralPath $f -ErrorAction Stop).Length -lt 4096)
  } catch { }
  return @{ State = $(if ($stub) { 'yes' } else { 'no' }); Probe = ''; Why = '' }
}

# npm 으로 까는 한 자리 — 확장과 같은 까닭이다. `$Rows` 는 고른 npm CLI 의 행(`Pkg` · `Cmd` · `Label`)이다. 깔렸나 · 깔린 판은 npm 의
#   기록(`Measure-NpmGlobal`)이 재고 그 CLI 를 띄우지 않는다. 할 일은 CLI 마다 한 표(`Get-InstallAction`)가 가른다.
#   못 깐 CLI 는 빨간 줄 · `$Fails`, 못 올린 CLI 는 노란 줄이다.
# 할 일이 같은 CLI 는 npm 한 번에 넘긴다 — npm 을 띄울 때마다 node 가 새로 서고 레지스트리를 풀이하는 값이 CLI
#   마다 쌓인다. 묻기도 한 번씩이다: `npm --version` 하나 · 기록 읽기는 깔기 앞뒤로 하나씩. 최신 판을 묻는 `npm view` 는 패키지 하나만
#   받아 깔린 CLI 마다 묻는다.
#   묶음이 지면 하나씩 다시 깐다 — npm 은 묶음 안의 하나가 지면 묶음을 다 되돌린다. 하나씩 깔아야 진 CLI 가 제 이름 · 제 종료 값 ·
#   제 끝 줄로 서고 나머지는 깔린다. 하나만 넘긴 묶음은 다시 안 깐다.
function Install-NpmCli($Rows) {
  # ⚠ **npm 을 못 쟀으면 손대지 않는다** — 기록을 못 읽은 채 깔면 깔린 것 위에 다시 깔고, 「있음」으로 끝내면 올리기가
  #   조용히 빠진다. 하지도 건너뛰지도 않고 끝 검증에 남긴다.
  $npmRuns = Measure-Runs 'npm' '--version'
  if ($npmRuns -eq 'unmeasured') {
    foreach ($r in @($Rows)) { Add-UnmeasuredStep $r.Label 'npm --version' '설치 여부를 확인하지 않고 설치도 업데이트도 하지 않음' }
    return
  }
  if ($npmRuns -ne 'yes') {
    # npm 이 없으면 기록도 깔 길도 없다 — 그 이름이 서 있으면(npm 밖에서 깐 것) 있음으로 두고, 없으면 못 깐다. 이름은 찾기만 하고 안 띄운다.
    #   명령이 없는 꾸러미 행(`Module`)은 찾을 이름이 없어 못 깐 것이다.
    foreach ($r in @($Rows)) {
      if ($r.Cmd -and (Get-Command $r.Cmd -ErrorAction SilentlyContinue)) {
        Write-Host "  $($r.Label) — 설치되어 있음 $(Format-VerPart '') — npm 이 실행되지 않아 버전을 확인하지 못함"
      } else {
        Write-Host "  ! npm 이 없어 $($r.Label) 를 설치할 수 없음 — Node.js 설치를 먼저 확인하세요" -ForegroundColor Red
        $Fails.Add("$($r.Label) (npm 을 찾을 수 없음)")
      }
    }
    return
  }
  $recs = Measure-NpmGlobal @($Rows | ForEach-Object { $_.Pkg })
  $todo = @{ upgrade = @(); install = @() }
  foreach ($r in @($Rows)) {
    $Pkg = $r.Pkg; $Label = $r.Label
    $rec = $recs[$Pkg]
    $b = $rec.Ver; $rv = ''; $vrc = 0
    # 기록에는 섰는데 자리표시만 든 CLI 는 「최신」이어도 다시 깐다 — 같은 판을 다시 받으면 빠진 선택 꾸러미가 들어온다.
    #   자리표시인지 못 쟀으면 그 행은 다시 받지도 올리지도 않고 안 한 걸음으로 남긴다.
    $stub = if ($rec.State -eq 'yes') { Measure-NpmNativeStub $r } else { @{ State = 'no' } }
    if ($stub.State -eq 'unmeasured') {
      Add-UnmeasuredStep $Label $stub.Probe '실제 실행 파일이 있는지 모르는 채로 다시 다운로드도 업데이트도 하지 않음' $stub.Why
      continue
    }
    if ($stub.State -eq 'yes') {
      Write-Host "  ! $Label — 실제 실행 파일이 없고 빈 껍데기만 있음 · 다시 설치합니다" -ForegroundColor Yellow
      $spec = if ($b) { "$Pkg@$b" } else { $Pkg }
      $todo['install'] += ,@{ Pkg = $Pkg; Cmd = $r.Cmd; Label = $Label; Spec = $spec; Before = $b; Latest = ''; NativeBin = $r.NativeBin }
      continue
    }
    if ($rec.State -eq 'yes' -and -not $NoUpgrade) {
      Say-Busy $Label 'upcheck' @('npm', "현재 $(Format-VerPart $b)")     # 나가는 명령 앞의 한 줄 — 확장 칸과 같은 까닭
      # 먼저 묻고 다르면 깐다 — 판정하려고 `npm install` 을 돌리면 같은 판이어도 풀이 · 받기 · 링크를 다시 밟고, 판 하나 묻는 GET 은
      #   판 하나를 묻는 GET 은 짧게 끝나지만 멎을 수 있어 `$NpmViewCap` 울타리를 두른다. 넘기면 최신 판을 「못 쟀다」다.
      # ⚠ **묻는 것도 `@latest` 로 묻는다** — install 이 보는 태그와 다른 것을 물으면 엉뚱한 판과 견주게 되고, 그 어긋남은 「올렸는데
      #   또 올린다」로만 드러난다.
      $vl  = [IO.Path]::GetTempFileName()
      $vrc = Invoke-LoggedCapped 'npm' @('view',"$Pkg@latest",'version') $vl $NpmViewCap -Quiet
      $rvo = @(Get-Content -LiteralPath $vl -Encoding UTF8 -ErrorAction SilentlyContinue | Where-Object { "$_".Trim() })[0]
      Remove-Item -LiteralPath $vl, "$vl.err" -ErrorAction SilentlyContinue
      if ($vrc -eq -2) { Add-ProbeOverflow "npm view $Pkg@latest version" $NpmViewCap }
      $rv  = if ($vrc -eq 0) { ("$rvo").Trim() } else { '' }
    }
    $cliAct = Get-InstallAction $rec.State $b $rv $null $false ([bool]$NoUpgrade)
    if ($cliAct -eq 'hold') {
      Add-UnmeasuredStep $Label $rec.Probe '설치도 업데이트도 하지 않음' $rec.Why
    } elseif ($cliAct -eq 'present') {
      Write-Host "  $Label — 설치되어 있음 $(Format-VerPart $b)"
    } elseif ($cliAct -eq 'latest') {
      Write-Host "  $Label — 최신 버전 $(Format-VerPart $b)"
    } elseif ($cliAct -eq 'keep') {
      # 여기서 지는 것을 실패로 세지 않는다 — 그 CLI 는 이미 깔려 깔린 판으로 돈다(저장소 `pull` 이 졌을 때와 같은 규율: 말은 하되
      #   빨강으로 안 끝낸다). 「최신」이라고도 안 찍는다 — 낡은 판이 도는 것과 못 가른다. 판을 모르면 다시 받지 않는다 — 못 닿는
      #   레지스트리에는 install 도 못 닿는다.
      if ($vrc -eq -2) {
        Write-Host "  $Label — 설치되어 있음 $(Format-VerPart $b)"
        Add-UnmeasuredStep "$Label 업데이트" "npm view $Pkg@latest version" '최신인지 모르는 채로 업데이트하지 않음' (Format-ProbeWhy $vrc $NpmViewCap)
      } elseif (-not $b) {
        Write-Host "  ! $Label — 설치된 버전을 확인하지 못함 (``npm ls -g`` 결과에 버전 없음) · 설치된 그대로 진행" -ForegroundColor Yellow
      } else {
        Write-Host "  ! $Label — 레지스트리에서 최신 버전을 확인하지 못함 (npm view 종료 코드 $vrc) · 기존 버전 $b 로 진행" -ForegroundColor Yellow
      }
    } elseif ($cliAct -eq 'upgrade' -or $cliAct -eq 'install') {
      # 깔기는 `install` 일 때만이다 — 이 갈래가 안 내는 할 일이 와도 깔린 것 위에 다시 깔지 않는다. 올리기는 묻은 태그(`@latest`)를
      #   그대로 받는다 — 위 `npm view` 와 같은 까닭.
      $spec = if ($cliAct -eq 'upgrade') { "$Pkg@latest" } else { $Pkg }
      $todo[$cliAct] += ,@{ Pkg = $Pkg; Cmd = $r.Cmd; Label = $Label; Spec = $spec; Before = $b; Latest = $rv; NativeBin = $r.NativeBin }
    }
  }

  # 할 일마다 npm 한 번 — 묶음이 지면 하나씩. 낸 값과 뱉은 글은 CLI 마다 든다(묶음이 섰으면 묶음의 것).
  # ⚠ **종료코드를 안 버린다 — 여기는 winget 자리가 아니다.** winget 은 「올릴 것 없음」에도 0 이 아닌 값을 내지만 npm 은 지면
  #   지는 값을 낸다. 버리고 판만 견주면 설치가 죽은 판에서도 판이 안 바뀌었으니 「최신」이 찍힌다.
  $ran = @()
  foreach ($act in 'upgrade', 'install') {
    $grp = @($todo[$act])
    if (-not $grp.Count) { continue }
    $notes = @('npm')
    if ($act -eq 'upgrade') {
      $notes += @($grp | ForEach-Object { if ($grp.Count -gt 1) { "$($_.Label) $($_.Before) → $($_.Latest)" } else { "$($_.Before) → $($_.Latest)" } })
    }
    Say-Busy (@($grp | ForEach-Object { $_.Label }) -join ' · ') $act $notes
    $nl  = [IO.Path]::GetTempFileName()
    $nrc = Invoke-Logged 'npm' (@('install','-g') + @($grp | ForEach-Object { $_.Spec })) $nl
    if ($nrc -ne 0 -and $grp.Count -gt 1) {
      Write-Host "  (CLI $($grp.Count)개를 한 번에 설치하다가 npm 이 종료 코드 $nrc 로 끝남 — 하나씩 다시 설치합니다)"
      foreach ($g in $grp) {
        Say-Busy $g.Label $act @('npm')
        $g.Log = [IO.Path]::GetTempFileName()
        $g.Rc  = Invoke-Logged 'npm' @('install','-g',$g.Spec) $g.Log
      }
    } else {
      foreach ($g in $grp) { $g.Rc = $nrc; $g.Log = $nl }
    }
    foreach ($g in $grp) { $g.Act = $act }
    $ran += $grp
    if ($grp[0].Log -ne $nl) { Remove-Item -LiteralPath $nl -ErrorAction SilentlyContinue }
  }
  if (-not $ran.Count) { return }
  # npm 이 0 으로 끝났어도 진짜 실행 파일이 빠졌을 수 있다 — 선택 꾸러미 받기가 지면 npm 은 그것을 실패로 안 센다. 그 CLI 만
  #   한 번 다시 받고(다시 받으면 대개 들어온다), 그래도 자리표시면 실패다. 자리표시인지 못 쟀으면 다시 받지 않고 안 한 걸음으로
  #   남긴다 — 깔기 결과 줄은 그대로 선다.
  $oldLogs = @()
  foreach ($g in @($ran | Where-Object { $_.Rc -eq 0 })) {
    $stub = Measure-NpmNativeStub $g
    if ($stub.State -eq 'unmeasured') {
      Add-UnmeasuredStep $g.Label $stub.Probe '실제 실행 파일이 있는지 모르는 채로 다시 다운로드하지 않음' $stub.Why
      continue
    }
    if ($stub.State -ne 'yes') { continue }
    Write-Host "  ! $($g.Label) — npm 은 설치했다고 하지만 실제 실행 파일이 없음 · 한 번 다시 다운로드합니다" -ForegroundColor Yellow
    Say-Busy $g.Label 'install' @('npm')
    $oldLogs += $g.Log
    $g.Log = [IO.Path]::GetTempFileName()
    $g.Rc  = Invoke-Logged 'npm' @('install','-g',$g.Spec) $g.Log
    if ($g.Rc -eq 0 -and (Measure-NpmNativeStub $g).State -eq 'yes') { $g.Stub = $true }
  }
  # ⚠ **깔고 나서 한 번 더 태운다** — npm 전역 자리(`$NpmGlobalDir`)는 첫 설치가 만드는 폴더라, 맨바닥 PC 에서는 앞의 배선이 조용히 지나가고
  #   PATH 가 빈 채로 남는다. 두 번째부터는 폴더가 있어 안 드러난다.
  Update-RuntimePath
  $after = Measure-NpmGlobal @($ran | ForEach-Object { $_.Pkg })
  foreach ($g in $ran) {
    $Pkg = $g.Pkg; $Label = $g.Label; $b = $g.Before; $nrc = $g.Rc; $nl = $g.Log
    if ($g.Stub) {
      Write-Host "  ! $Label 설치 실패 (npm 은 성공으로 끝났지만 두 번 모두 실제 실행 파일이 설치되지 않음 — $($g.NativeBin) 가 빈 껍데기) — 마지막 출력:" -ForegroundColor Red
      Show-Log $nl
      Write-Host "     새 터미널에서:  npm install -g $($g.Spec)"
      $Fails.Add("$Label (실제 실행 파일 없음)")
      continue
    }
    if ($g.Act -eq 'upgrade') {
      $a = $after[$Pkg].Ver
      if ($a -and $a -ne $b) { Write-Host "  $Label — 업데이트 완료 ($b → $a)" -ForegroundColor Green }
      elseif ($nrc -ne 0) {
        Write-Host "  ! $Label — 업데이트 실패 (npm 종료 코드 $nrc) · 기존 버전 $b 로 진행 — 마지막 출력:" -ForegroundColor Yellow
        Show-Log $nl
      }
      else { Write-Host "  $Label — 최신 버전 $(Format-VerPart $b)" }
      continue
    }
    # 깔렸나는 npm 이 0 으로 끝났고 그 기록에 섰나다. 판을 못 쟀으면 깔린 것은 그대로 깔린 것이다 — 「설치 실패」로 안 찍는다.
    $got = $after[$Pkg]
    if ($nrc -eq 0 -and $got.State -eq 'yes' -and $got.Ver) {
      Write-Host "  $Label — 설치 완료 $(Format-VerPart $got.Ver)" -ForegroundColor Green
    } elseif ($nrc -eq 0 -and $got.State -ne 'no') {
      $gotWhy = if ($got.State -eq 'yes') { 'npm 결과에 버전 없음' }
                else { "``$($got.Probe)`` 이 $(if ($got.Why) { $got.Why } else { "${ProbeCap}초 안에 안 끝나" })서" }
      Write-Host "  $Label — 설치 완료 · 버전 확인 안 됨 ($gotWhy) — npm 은 성공으로 끝남" -ForegroundColor Yellow
    } else {
      $failWhy = if ($nrc -ne 0) { "npm 종료 코드 $nrc" } else { 'npm 은 성공으로 끝났지만 설치 목록에 없음' }
      Write-Host "  ! $Label 설치 실패 ($failWhy) — 마지막 출력:" -ForegroundColor Red
      Show-Log $nl
      $Fails.Add($Label)
    }
  }
  Remove-Item -LiteralPath (@(@($ran | ForEach-Object { $_.Log }) + $oldLogs) | Select-Object -Unique) -ErrorAction SilentlyContinue
}

# 값 파일의 `#npm-global` 한 줄을 CLI 표(`$Clis`)의 npm 행으로 — `@{ Row; Why }`, 못 읽으면 `Row` 없이 까닭만 낸다. 줄은 뽑는 자
#   (claude-config `scripts/build-dist.sh`)가 전역 도구 선언의 `npm-global` 절 하나로 짓는 `<절> dist=<값> package=<값> [probe=<값>]
#   [probe-target=<값>] [wiring=<값>]` 이고, 칸의 뜻은 그 선언의 머리말이 든다. 같은 칸이 둘이면 앞의 것이다.
#   `dist` — 누가 받나: `all` 늘(`Always`) · `maker` 제작자 칸(`Maker`) · 제품 키(`$ProductKeys`)를 쉼표로 이은 목록 그 제품들(`For`).
#     그 밖은 못 읽은 줄이다
#   `probe` — `exec-on-path` · `exec-npm-bin` 은 명령(`Cmd`), `node-resolvable` 은 `require` 로 부르는 꾸러미(`Module`)다
#   `wiring = node-link` — `probe-target` 을 Node 가 보는 홈 자리에 잇는다(`Link` · `Install-NodeHomeLink`)
function ConvertFrom-NpmDirective([string]$Line, [string[]]$ProductKeys) {
  $parts = @("$Line".Trim() -split '\s+' | Where-Object { $_ })
  if (-not $parts.Count -or $parts[0] -match '=') { return @{ Why = '항목 이름 없음' } }
  $name = $parts[0]
  $f = @{}
  foreach ($p in @($parts | Select-Object -Skip 1)) {
    if ($p -notmatch '^([a-z-]+)=(.+)$') { return @{ Why = "$name — 키=값 형식이 아님 ($p)" } }
    if (-not $f.ContainsKey($Matches[1])) { $f[$Matches[1]] = $Matches[2] }
  }
  if (-not $f['package'])      { return @{ Why = "$name — package 없음" } }
  if (-not $f['probe-target']) { return @{ Why = "$name — probe-target 없음" } }
  $row = @{ Label = $name; Pkg = $f['package'] }
  if ($f['dist'] -eq 'all')                     { $row.Always = $true }
  elseif ($f['dist'] -eq 'maker')               { $row.Maker = $true }
  elseif (@($f['dist'] -split ',' | Where-Object { $ProductKeys -notcontains $_ }).Count -eq 0) { $row.For = @($f['dist'] -split ',') }
  else                                          { return @{ Why = "$name — 알 수 없는 dist 값 ($($f['dist']))" } }
  if ($f['probe'] -eq 'node-resolvable')        { $row.Module = $f['probe-target'] }
  elseif ($f['probe'] -in 'exec-on-path', 'exec-npm-bin') { $row.Cmd = $f['probe-target'] }
  else                                          { return @{ Why = "$name — 알 수 없는 probe 값 ($($f['probe']))" } }
  if ($f['wiring'] -eq 'node-link') { $row.Link = $f['probe-target'] }
  return @{ Row = $row }
}

# 행의 `Link` 이름을 Node 가 보는 홈 자리(`$NodeHomeModules`)에 잇는다 — 정션이라 관리자 권한이 안 든다. 그 자리의 꼴로 가른다(설정
#   저장소를 붙인 PC 의 세션 훅 `wire_node_home` 과 같은 표 — 둘이 한 자리를 서로 걷지 않게):
#     없다                        잇는다
#     가리키는 것이 없는 링크        걷고 다시 잇는다 — 걷어도 잃는 것이 없다(npm 전역 자리가 옮겨 갔다 등)
#     그 전역 사본을 가리키는 링크    둔다
#     그 밖의 것                   안 덮는다 — 사람이 둔 사본이나 다른 자리의 판일 수 있다. 노란 줄만 내고, 풀리나는 끝 검증이 잰다
#   npm 전역 자리를 못 물었으면 잇지 않고 「안 한 걸음」으로 남긴다. npm 이 이 창에 없거나 전역에 그 꾸러미가 없으면 아무것도 안 한다 —
#   그 줄은 npm 갈래(`Install-NpmCli`)가 이미 냈다. 못 이으면 빨간 줄 · `$Fails` 다.
# ⚠ **PS 5.1 은 가리키는 것이 없는 정션에도 `Test-Path` 가 참이다** — 링크인지는 속성(ReparsePoint)으로, 살았나는 그 `Target` 으로 잰다.
# ⚠ 이 자리는 CommonJS `require` 만 푼다 — ESM `import` 는 Node 전역 폴더를 안 본다.
function Install-NodeHomeLink($Rows) {
  if (-not $NodeHomeModules) {
    foreach ($r in @($Rows)) {
      Write-Host "  ! $($r.Label) — 홈 폴더에 연결할 수 없음: Node 가 볼 홈 폴더(USERPROFILE)가 비어 있음" -ForegroundColor Red
      $Fails.Add("$($r.Label) (홈 폴더 연결 — 홈 폴더 없음)")
    }
    return
  }
  if ($script:NpmGlobalAsk.State -eq 'unmeasured') {
    foreach ($r in @($Rows)) { Add-UnmeasuredStep "$($r.Label) 홈 폴더 연결" $script:NpmGlobalAsk.Probe '홈 폴더에 연결하지 않음' $script:NpmGlobalAsk.Why }
    return
  }
  if ($script:NpmGlobalAsk.State -ne 'asked') { return }
  foreach ($r in @($Rows)) {
    $g = Join-Path (Join-Path $NpmGlobalDir 'node_modules') ($r.Link -replace '/', '\')
    if (-not (Test-Path -LiteralPath $g -PathType Container)) { continue }
    $l = Join-Path $NodeHomeModules ($r.Link -replace '/', '\')
    try {
      $it = Get-Item -LiteralPath $l -Force -ErrorAction SilentlyContinue
      if ($it -and ($it.Attributes -band [IO.FileAttributes]::ReparsePoint)) {
        $to = "$(@($it.Target)[0])".TrimEnd('\')
        if ($to -and (Test-Path -LiteralPath $to)) {
          if ($to -ieq $g.TrimEnd('\')) { Write-Host "  $($r.Label) — 홈 폴더에 연결되어 있음"; continue }
          Write-Host "  ! $($r.Label) — $l 이 다른 위치($to)를 가리키고 있어 덮어쓰지 않음 · 저장소 밖 스크립트는 그쪽을 사용하며, 이 설치기는 그쪽을 업데이트하지 않음" -ForegroundColor Yellow
          continue
        }
        [IO.Directory]::Delete($l)   # 정션만 걷힌다 — 따라 들어가지 않는다
        $it = $null
      }
      if ($it) {
        Write-Host "  ! $($r.Label) — $l 에 다른 파일이 있어 덮어쓰지 않음 · 저장소 밖 스크립트는 그쪽을 사용하며, 이 설치기는 그쪽을 업데이트하지 않음" -ForegroundColor Yellow
        continue
      }
      New-Item -ItemType Directory -Path (Split-Path -Parent $l) -Force -ErrorAction Stop | Out-Null
      New-Item -ItemType Junction -Path $l -Target $g -ErrorAction Stop | Out-Null
      Write-Host "  $($r.Label) — 홈 폴더에 연결함 ($l)" -ForegroundColor Green
    } catch {
      Write-Host "  ! $($r.Label) — 홈 폴더에 연결하지 못함 ($l): $($_.Exception.Message)" -ForegroundColor Red
      $Fails.Add("$($r.Label) (홈 폴더 연결)")
    }
  }
}

# 그 꾸러미를 저장소 밖의 `require` 가 푸나 — `@{ State = yes · no · unmeasured; Probe; Why }`(`Add-UnmeasuredStep` 의 꼴). 끝 검증이 부른다.
#   NODE_PATH 를 이 물음에서만 걷는다 — 남은 것은 Node 전역 폴더라, 홈 배선이 안 섰으면 여기서 진다. `no` 는 Node 가 「그런 모듈이 없다」
#   (`MODULE_NOT_FOUND`)를 적었을 때만이다 — 다른 까닭으로 진 것은 없는 것이 아니라 못 잰 것이다.
function Measure-NodeResolvable([string]$Module) {
  $probe = "node -e <require.resolve> $Module"
  $log = [IO.Path]::GetTempFileName()
  $np = $env:NODE_PATH
  try {
    Remove-Item Env:NODE_PATH -ErrorAction SilentlyContinue
    $rc = Invoke-LoggedCapped 'node' @('-e', $NodeResolveCode, $Module) $log $ProbeCap -Quiet
    if ($rc -eq -2) { Add-ProbeOverflow $probe $ProbeCap; return @{ State = 'unmeasured'; Probe = $probe; Why = '' } }
    if ($rc -eq 0) { return @{ State = 'yes'; Probe = ''; Why = '' } }
    $err = "$(Get-Content -LiteralPath "$log.err" -Raw -Encoding UTF8 -ErrorAction SilentlyContinue)"
    if ($rc -gt 0 -and $err -match 'MODULE_NOT_FOUND') { return @{ State = 'no'; Probe = ''; Why = '' } }
    return @{ State = 'unmeasured'; Probe = $probe; Why = (Format-ProbeWhy $rc $ProbeCap) }
  } finally {
    if ($null -ne $np) { $env:NODE_PATH = $np }
    Remove-Item -LiteralPath $log, "$log.err" -ErrorAction SilentlyContinue
  }
}

# winget 이 내주는 CLI(`$Clis` 의 `Via='winget'` 행)를 재고 할 일대로 깔거나 올린다. 깔렸으면 프로그램처럼 「올릴 것」 목록이
#   가른다(`Get-InstallAction`). 깔고도 이름이 안 서면 빨간 줄 · `$Fails` 다.
#   재는 자는 `winget list` 가 아니라 행의 `Arg`(없으면 `--version`)다 — CLI 는 사람이 쓸 이름이 실제로 서는가가 판정이라(winget 이 「깔았다」 해도
#   PATH 에 안 서면 못 쓴다), GUI 라 PATH 로 못 재는 데스크탑 앱(`Measure-DesktopApp`)과 다르다. 제 갱신기를 든 행(`Upgrade`)은
#   어느 길로 깔렸든 그 갱신기가 올린다(`Invoke-CliUpdater`) — winget 은 깔 때만 쓴다(`$Clis` 곁말).
#   `Scope` 가 `machine` 인 행(MSI)은 「프로그램」 걸음의 기계 범위 행과 같은 문(`Test-ElevationDoor`)을 지난다.
#   벤더 길(`Ways`)이 있는 행은 그 길이 앞이다 — 올리기는 `Get-UpgradeRoute`, 깔기는 벤더 길 다음 winget 이다. zip 으로 고정 자리에 선
#   사본이 갈음한 winget 사본은 행이 `RetireWinget` 을 들 때만 걷는다(`Remove-WingetCopy`의 조건 셋).
# 깐 뒤 한 번만 잰다 — 프로그램 걸음이 기다리는 까닭(winget 이 일을 떼어 놓고 먼저 돌아온다)은 exe 설치본(VS Code)에서 본 것이고, 이 표의
#   winget 줄은 winget 이 제 손으로 푸는 휴대용 꾸러미와 msiexec 가 끝까지 도는 MSI 다 — 이 꼴에서 먼저 돌아온 것은 아직 못 봤다. 벤더 zip 은
#   이 손이 푼 뒤에 잰다.
function Install-WingetCli($C) {
  $arg = if ($C.Arg) { $C.Arg } else { '--version' }
  # PATH 밖에 깔린 사본(winget 설치본이 PATH 를 안 든 자리)은 재기 전에 PATH 에 세운다 — 안 세우면 「없다」로 읽고 그 위에 다시 깐다
  Add-InstalledCmdDir $C
  # ⚠ **못 쟀으면 깔지 않는다** — 넘김이나 선 이름의 실패를 「없다」로 읽으면 깔린 것 위에 `winget install` 을 돌린다.
  $cliRuns = Measure-Runs $C.Cmd $arg
  $b = if ($cliRuns -eq 'yes') { Get-Ver $C.Cmd $arg } else { '' }
  $route = Get-UpgradeRoute $C $cliRuns
  $cliAct = Get-InstallAction $cliRuns $b $route.Found.Ver $route.Listed $true $route.Off
  if ($cliAct -eq 'hold') {
    Add-UnmeasuredStep $C.Label "$($C.Cmd) $arg" '설치도 업데이트도 하지 않음' '' "winget install --id $($C.Id) --force"
    return
  }
  if ($cliAct -eq 'present') { Write-Host "  $($C.Label) — 설치되어 있음 $(Format-VerPart $b)"; return }
  if ($cliAct -eq 'latest')  { Write-Host "  $($C.Label) — 최신 버전 $(Format-VerPart $b)"; Write-WingetAhead $C.Label $route; return }
  # 기계 범위 길은 승격 문을 지난다 — 올리기는 올릴 길이 가르고(`Test-UpgradeDoor`), 깔기는 길을 걷는 손이 그 길 앞에서 묻는다
  if ($cliAct -eq 'upgrade' -or $cliAct -eq 'upcheck') {
    if (-not (Test-UpgradeDoor $C.Label $C $route $cliAct)) { return }
    if ($route.Via -eq 'updater') { Invoke-CliUpdater $C $b $arg; return }
    $srcBefore ="$((Get-Command $C.Cmd -ErrorAction SilentlyContinue | Select-Object -First 1).Source)"
    # 고정 자리의 벤더 사본이 이미 그 판이면 다시 받지 않는다 — 이름으로 잰 판은 앞 PATH 줄의 winget 사본 것이라, 그 사본을 못 걷은
    #   PC 는 이 가름이 없으면 회차마다 같은 zip 을 받는다. 그 사본이 판을 찍었으면 도는 것도 잰 것이라 아래 걷기의 조건이 선다.
    $placed = if ($cliAct -eq 'upgrade' -and $route.Via -eq 'vendor' -and $route.Way.Unzip -and $C.PathDir) {
      Join-Path ([Environment]::ExpandEnvironmentVariables("$($C.PathDir)")) $C.Cmd } else { '' }
    $placedVer = if ($placed -and (Test-Path -LiteralPath "$placed.exe")) { ConvertTo-Ver (Get-Ver $placed $arg) } else { $null }
    $foundVer = ConvertTo-Ver $route.Found.Ver
    $vendorDid = if ($placedVer -and $foundVer -and $placedVer -ge $foundVer) { $true }
                 else { Invoke-RowUpgrade $C.Label $C $route $cliAct 'winget' @("지금 $b") }
    if ($vendorDid -and $route.Way.RetireWinget -and $cliAct -eq 'upgrade' -and $srcBefore -like "$env:LOCALAPPDATA\Microsoft\WinGet\*") {
      Remove-WingetCopy $C
    }
    Update-RuntimePath
    if ($vendorDid -and $route.Way.Unzip) { Write-ShadowedCopy $C }
    Write-UpgradeResult $C.Label $b (Get-Ver $C.Cmd $arg) $cliAct
    return
  }
  if ($cliAct -ne 'install') { return }
  # 길 목록을 앞에서부터 간다 — 벤더 길이 늘 최신이라 앞이고, 판을 못 읽었거나 진 길은 winget 이 받는다.
  $res = Invoke-RowWays $C.Label $C (Get-WalkWays $C $cliRuns) 'install' {
    param($log)
    # 기계 범위 MSI 는 받고 까는 몇 분이 조용하다 — 「프로그램」 걸음처럼 미리 말한다(그 침묵을 멎음으로 읽고 창을 닫는다)
    Say-Busy $C.Label 'install' @('winget', $(if ($C.Scope -eq 'machine') { '몇 분간 출력이 없을 수 있음' }))
    Invoke-Logged 'winget' (@('install','--id',$C.Id) + $WG) $log
  } { param($s) $s.Rc -eq 0 } @() { Test-ElevationDoor $C.Label 'install' (Test-Attended) $true }
  if ($res.Closed) { return }
  if ($res.Refused) {
    Write-Host "  ! $($C.Label) — 관리자 승인을 받지 못해 설치하지 않음 · 승인할 수 있을 때 설치를 다시 실행하세요" -ForegroundColor Red
    $Fails.Add("CLI ($($C.Label) — 관리자 승인 없음)")
    return
  }
  if (-not $res.Won -and $noWinget) {
    Write-Host "  ! winget 이 없어 $($C.Label) 를 설치할 수 없음" -ForegroundColor Red
    $Fails.Add("$($C.Label) (winget 없음)")
    return
  }
  $placed = if ($res.Won -and $res.Won.Via -eq 'vendor') { $res.Won } else { $null }
  $wl = $res.Log
  $rc = $res.Rc
  # 깐 직후에는 이 창이 그 자리를 모른다 — winget 이 portable 을 심으며 손댄 PATH 는 레지스트리에만 있고, 벤더 zip 의 자리(`PathDir`)는
  #   배선이 이 창 끝에 붙인다. winget 설치본이 PATH 를 안 든 자리는 설치 목록에서 찾아 심는다(`Add-InstalledCmdDir`).
  Update-RuntimePath
  Add-InstalledCmdDir $C
  if ($placed -and ($placed.Unzip -or $placed.Exe)) { Write-ShadowedCopy $C }
  if (Test-Runs $C.Cmd $arg) {
    Write-Host "  $($C.Label) — 설치 완료 $(Format-VerPart (Get-Ver $C.Cmd $arg))" -ForegroundColor Green
  } else {
    # 「됐다는데 안 잡힌다」를 「안 됐다」와 갈라 적는다 — winget 이 PATH 를 안 들어 준 자리이고, 다음에 어디를 팔지가 갈린다.
    $how = if ($placed) { '공식 버전을 설치했지만' } else { "설치가 종료 코드 $rc 로 끝났지만" }
    Write-Host "  ! $($C.Label) — $how $($C.Cmd) 를 찾을 수 없음$(if ($wl) { ' — 마지막 출력:' })" -ForegroundColor Red
    if ($wl) { Show-Log $wl }
    Write-Host "     새 터미널에서 다시 확인하고, 그래도 없으면:  winget install --id $($C.Id) --source winget"
    $Fails.Add("CLI ($($C.Label))")
  }
  if ($wl) { Remove-Item $wl -ErrorAction SilentlyContinue }
}

# VC++ 런타임 파일의 자리 — 64 비트 `System32` 의 `msvcp140.dll`.
# ⚠ **32 비트 파워셸은 `System32` 를 `SysWOW64`(32 비트 런타임)로 돌려 읽는다** — 그 판에서는 `Sysnative` 로 64 비트 자리를 연다.
function Get-VcRuntimeDll {
  $sys = if ([Environment]::Is64BitOperatingSystem -and -not [Environment]::Is64BitProcess) { 'Sysnative' } else { 'System32' }
  return (Join-Path (Join-Path $env:SystemRoot $sys) $VcRuntime.Dll)
}

# 깔린 VC++ 런타임의 판을 그 파일에서 읽는다 — 아무것도 안 띄운다. `@{ State; Ver; Probe; Why }`(`Add-UnmeasuredStep` 의 꼴) — 파일이
#   없으면 `no`, 판을 읽으면 `yes`, 파일이 있는데 판을 못 읽으면 `unmeasured` 다. `$Path` 는 검사가 대역 파일을 넣는 손잡이다.
function Measure-VcRuntime([string]$Path = (Get-VcRuntimeDll)) {
  $probe = "$Path 의 파일 판"
  try {
    if (-not (Test-Path -LiteralPath $Path -PathType Leaf -ErrorAction Stop)) { return @{ State = 'no'; Ver = ''; Probe = ''; Why = '' } }
    $v = [Diagnostics.FileVersionInfo]::GetVersionInfo($Path)
    if ($v.FileMajorPart -le 0) { return @{ State = 'unmeasured'; Ver = ''; Probe = $probe; Why = '판 칸이 비어' } }
    return @{ State = 'yes'; Ver = ('{0}.{1}.{2}.{3}' -f $v.FileMajorPart, $v.FileMinorPart, $v.FileBuildPart, $v.FilePrivatePart); Probe = ''; Why = '' }
  } catch { return @{ State = 'unmeasured'; Ver = ''; Probe = $probe; Why = '오류를 던져' } }
}

# 관리자 승격이 이 PC 에서 어떻게 나나를 읽는다 — 상태만 읽고 아무것도 안 띄운다. `@{ Token; Lua; AdminPrompt; UserPrompt; AdminMode }`.
#   `Token` — `elevated`(이미 승격된 토큰) · `filtered`(관리자인데 걸러진 토큰 — 관리자 그룹이 거부 전용으로 든다) · `standard`(관리자
#   그룹이 없다) · 빈 글자(못 읽었다). 나머지 넷은 `HKLM\SOFTWARE\Microsoft\Windows\CurrentVersion\Policies\System` 의 `EnableLUA` ·
#   `ConsentPromptBehaviorAdmin` · `ConsentPromptBehaviorUser` · `TypeOfAdminApprovalMode` 값이고 없으면 `$null` 이다. 하나라도 던지면
#   `Token` 을 비운다 — 못 읽은 것은 창이 뜨는 판으로 친다(`Get-ElevationGo`).
function Read-ElevationState {
  $s = @{ Token = ''; Lua = $null; AdminPrompt = $null; UserPrompt = $null; AdminMode = $null }
  $base = $null; $k = $null
  try {
    $id = [Security.Principal.WindowsIdentity]::GetCurrent()
    $admins = 'S-1-5-32-544'   # BUILTIN\Administrators
    $token = if ((New-Object Security.Principal.WindowsPrincipal $id).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)) { 'elevated' }
             elseif (@($id.Claims | Where-Object { $_.Type -eq [Security.Claims.ClaimTypes]::DenyOnlySid -and $_.Value -eq $admins }).Count) { 'filtered' }
             else { 'standard' }
    $s.Token = $token
    $base = [Microsoft.Win32.RegistryKey]::OpenBaseKey('LocalMachine', 'Registry64')
    $k = $base.OpenSubKey('SOFTWARE\Microsoft\Windows\CurrentVersion\Policies\System', $false)
    if (-not $k) { return $s }   # 키가 없으면 값이 다 없는 것이다 — 기본값으로 읽힌다
    $s.Lua         = $k.GetValue('EnableLUA', $null)
    $s.AdminPrompt = $k.GetValue('ConsentPromptBehaviorAdmin', $null)
    $s.UserPrompt  = $k.GetValue('ConsentPromptBehaviorUser', $null)
    $s.AdminMode   = $k.GetValue('TypeOfAdminApprovalMode', $null)
  } catch {
    $s.Token = ''
  } finally { if ($k) { $k.Close() }; if ($base) { $base.Close() } }
  return $s
}

# 기계 범위 설치(관리자 승격)를 이 판에서 걸어도 되나 — `go`(건다) · `later`(승인 창이 뜨는데 누를 사람이 없다 — 사람이 있는 판으로
#   미룬다) · `denied`(이 PC 에서는 승격이 안 선다). `$State` 는 `Read-ElevationState` 의 꼴, `$Attended` 는 승인 창을 눌러 줄 사람이 있는
#   판인가다.
# 창이 뜨나는 상태로 가른다 — 무인 판인가 하나로 안 가른다. 관리자를 정책이 묻지 않고 올리는 PC(`ConsentPromptBehaviorAdmin` 0)는
#   무인 판에서도 승격이 조용히 서고, 창이 뜨는 PC 의 무인 판만 그 창 앞에서 사람을 기다리며 선다. 못 읽었으면
#   창이 뜨는 판으로 친다 — 무인 판을 세우는 것보다 한 판 미루는 것이 싸다.
# 값의 뜻( — Microsoft 「User Account Control settings and configuration」 · 「Administrator protection」 · Policy CSP):
#   `ConsentPromptBehaviorAdmin` 0 은 관리자를 묻지 않고 올린다 · 1~5 는 묻는다 · 없으면 5
#   `ConsentPromptBehaviorUser` 0 은 표준 사용자의 승격을 자동으로 거절한다 · 1 · 3 은 관리자 자격을 묻는다 · 없으면 3
#   `EnableLUA` 0 은 승인 모드가 꺼진 PC 다 — 관리자는 늘 승격된 토큰이고(`elevated`) 표준 사용자는 승격할 길이 없다 · 없으면 1
#   `TypeOfAdminApprovalMode` 2 는 관리자 보호 — 승격마다 사람이 확인한다(자동 승격이 없다) · 없으면 1
function Get-ElevationGo($State, [bool]$Attended) {
  $way = 'prompt'
  if ($State.Token -eq 'elevated') { $way = 'silent' }
  elseif ($State.Token -eq 'filtered') { if ($State.AdminMode -ne 2 -and $State.AdminPrompt -eq 0) { $way = 'silent' } }
  elseif ($State.Token -eq 'standard') { if ($State.Lua -eq 0 -or $State.UserPrompt -eq 0) { $way = 'denied' } }
  if ($way -eq 'silent') { return 'go' }
  if ($way -eq 'denied') { return 'denied' }
  if ($Attended) { return 'go' }
  return 'later'
}

# 승인 창을 눌러 줄 사람이 있는 판인가 — 창 없이 돈 판(로그온 자동 실행이 늘 넘기는 `-Yes -NoLaunch` · 끝의 「제공기능」 칸과 같은
#   가름)이 아니고 누를 사람이 있는 세션(`UserInteractive` · `Ask-Restart` 와 같은 자)일 때다. 기계 범위 설치의 문이 이 답을 받는다.
function Test-Attended {
  return [bool]((-not ($Yes -and $NoLaunch)) -and [Environment]::UserInteractive)
}

# 기계 범위 설치(관리자 승격)의 문 — 프로그램 · winget CLI · VC++ 런타임이 이 한 손을 지난다. 걸어도 되면 참이고, 아니면
#   까닭 한 줄을 찍고 거짓을 낸다(`Get-ElevationGo` 의 답대로):
#   · `later` — 승인 창이 뜨는 PC 인데 누를 사람이 없는 판. 노란 줄이다 — 설치 창으로 다시 누르면 승인 창이 한 번 뜨고, 그 사이 빠진
#     것은 끝 검증이 든다
#   · `denied` — 이 PC 는 승격이 안 선다(표준 사용자의 자동 거절 · 승인 모드가 꺼진 PC). 걸면 회차마다 진다. `$Must`(안 하면 깨진 채로
#     남는 일 — 없는 것 깔기 · 문턱 아래 VC++)면 빨간 줄 · `$Fails` 이고 IT 에 요청할 것을 댄다. 아니면(깔린 것 올리기) 노란 줄이다 —
#     깔린 것은 그대로 돈다
#   `$Why` 는 줄 머리에 붙일 지금 상태 · `$Ask` 는 IT 에 요청할 이름(비면 `$Label`) · `$Hand` 는 사람이 손으로 칠 명령 · `$Still` 은 못
#   했을 때 그대로 서는 것이다.
function Test-ElevationDoor([string]$Label, [string]$Act, [bool]$Attended, [bool]$Must,
                            [string]$Why = '', [string]$Ask = '', [string]$Hand = '', [string]$Still = '') {
  $go = Get-ElevationGo (Read-ElevationState) $Attended
  if ($go -eq 'go') { return $true }
  $did = if ($Act -eq 'install') { '설치하지 않음' } else { '업데이트하지 않음' }
  $head = if ($Why) { "$Why · " } else { '' }
  $tail = (@($Still, $(if ($Hand) { "직접 실행: $Hand" })) | Where-Object { $_ } | ForEach-Object { " · $_" }) -join ''
  if ($go -eq 'later') {
    Write-Host "  ! $Label — ${head}관리자 승인 창이 뜨는 PC 인데 승인할 사람이 없는 실행이라 $did · 설치 창에서 다시 실행하면 승인 창이 한 번 뜹니다$tail" -ForegroundColor Yellow
    return $false
  }
  $ask = if ($Ask) { $Ask } else { $Label }
  $line = "  ! $Label — ${head}이 PC 는 관리자 권한을 얻을 수 없어 $did$tail · IT 에 「$ask」 설치를 요청하세요"
  if ($Must) {
    Write-Host $line -ForegroundColor Red
    $Fails.Add("$Label (관리자 권한을 얻을 수 없는 PC — IT 에 요청)")
  } else {
    Write-Host $line -ForegroundColor Yellow
  }
  return $false
}

# VC++ 런타임을 `$VcRuntimeMin` 이상으로 세운다 — 판은 그 파일에서 읽고(`Measure-VcRuntime`), 할 일은 한 표(`Get-InstallAction`)가 가르고,
#   승격은 `Get-ElevationGo` 가 가른다. `$Attended` 는 승인 창을 눌러 줄 사람이 있는 판인가다. 오르면 초록 한 줄, 못 올리면 그 까닭 ·
#   그대로 서는 것 · 사람이 할 일을 한 줄로 말하고 `$Fails` 에 하나를 넣는다 — 승인 창이 뜨는데 사람이 없는 판은 노란 줄만 낸다(끝 검증의
#   `[X]` 가 그 판의 빨강을 든다).
# ⚠ **올랐나는 파일이 가른다 — winget 이 낸 값이 아니다.** 낸 값은 안 오른 까닭의 말만 고른다(`$VcRedistRc*`).
# ⚠ **`-NoUpgrade` 로 안 건너뛴다** — 새 판을 따라가는 일이 아니라 그 판 아래에서 죽는 것을 막는 일이다(Node 신뢰 배선과 같은 규율).
function Install-VcRuntime([bool]$Attended) {
  $L = $VcRuntime.Name
  $hand = "winget install --id $($VcRuntime.Id) --exact --source winget"
  $m = Measure-VcRuntime
  # 「올릴 것인가」의 답은 winget 목록이 아니라 문턱이 든다
  $below = if ($m.State -eq 'yes') { [version]$m.Ver -lt $VcRuntimeMin } else { $null }
  $act = Get-InstallAction $m.State $m.Ver '' $below $false $false
  if ($act -eq 'hold') { Add-UnmeasuredStep $L $m.Probe '설치도 업데이트도 하지 않음' $m.Why; return }
  if ($act -eq 'latest') { Write-Host "  $L — 설치되어 있음 $(Format-VerPart $m.Ver) · $VcRuntimeMin 이상"; return }
  if ($act -ne 'install' -and $act -ne 'upgrade') { return }
  $now = if ($m.Ver) { "현재 $($m.Ver)" } else { '없음' }
  $still = '나머지 설치는 계속 진행 · 이 런타임이 필요한 파이썬 패키지(markitdown · PPT 검수)만 이 PC 에서 실행되지 않음'
  $ways = @(Get-RowWays $VcRuntime)
  if ($noWinget -and -not @($ways | Where-Object { $_.Via -ne 'winget' }).Count) {
    Write-Host "  ! $L — $now · $VcRuntimeMin 보다 낮은데 winget 이 없어 업데이트할 수 없음 · $still · IT 에 「Microsoft Visual C++ 재배포 가능 패키지(x64) $VcRuntimeMin 이상」을 요청하세요" -ForegroundColor Red
    $Fails.Add("$L (winget 없음)")
    return
  }
  if (-not (Test-ElevationDoor $L $act $Attended $true "$now · $VcRuntimeMin 보다 낮음" "Microsoft Visual C++ 재배포 가능 패키지(x64) $VcRuntimeMin 이상" $hand $still)) { return }
  # 길 목록을 앞에서부터 간다 — 공식 고정 주소의 설치본이 먼저고 winget 이 뒤다. 길마다 그 뒤의 파일 판을 다시 재서, 섰으면 멈춘다.
  #   설치본이 「다시 시작해야 끝난다」 · 「승인 창에서 물렸다」를 냈으면 다음 길도 같은 자리에서 서므로 넘어가지 않는다. 받기 · 울타리에서
  #   진 벤더 길(`Rc` 가 `$null`)과 0 이나 다른 값을 내고도 파일이 그대로인 길은 다음 길로 간다. 승격 문은 위에서 지났다.
  $res = Invoke-RowWays $L $VcRuntime $ways $act {
    param($log)
    Say-Busy $L $act @('winget', $now, '관리자 승인이 필요할 수 있음')
    $wrc = Invoke-LoggedCapped 'winget' (@('install','--id',$VcRuntime.Id) + $WG) $log $VcRedistCap
    if ($wrc -eq -2) { Add-ProbeOverflow "winget install --id $($VcRuntime.Id)" $VcRedistCap }
    $wrc
  } { param($s) $a = Measure-VcRuntime; $a.State -eq 'yes' -and [version]$a.Ver -ge $VcRuntimeMin } (@($VcRedistRcReboot) + @($VcRedistRcCancelled))
  # 승인 창에서 물렸으면 물림 값으로 센다 — 아래 「관리자 승인 없음」 줄이 든다
  $rc = if ($res.Refused) { 1223 } else { $res.Rc }
  $via = if ($res.Via -eq 'vendor') { '공식 설치 파일' } else { 'winget' }
  $who = if ($res.Via -eq 'vendor') { '공식 설치 파일이' } else { 'winget 이' }
  $vendorWhy = $res.Why
  $log = $res.Log
  $after = Measure-VcRuntime
  if ($after.State -eq 'yes' -and [version]$after.Ver -ge $VcRuntimeMin) {
    if ($m.Ver) { Write-Host "  $L — 업데이트 완료 ($($m.Ver) → $($after.Ver))" -ForegroundColor Green }
    else        { Write-Host "  $L — 설치 완료 $(Format-VerPart $after.Ver)" -ForegroundColor Green }
  } else {
    $fileNow = if ($after.State -eq 'yes') { "파일 버전 $($after.Ver)" } elseif ($after.State -eq 'no') { '파일 없음' } else { '파일 버전 확인 안 됨' }
    if ($null -eq $rc) {
      # 벤더 길이 받기 · 울타리에서 졌고 winget 이 없다 — 그 까닭은 위 노란 줄이 댔다
      Write-Host "  ! $L — $now · $VcRuntimeMin 보다 낮은데 공식 설치 파일로 업데이트하지 못했고($vendorWhy) winget 이 없음 · $still · IT 에 「Microsoft Visual C++ 재배포 가능 패키지(x64) $VcRuntimeMin 이상」을 요청하세요" -ForegroundColor Red
      $Fails.Add("$L (공식 설치 파일 실패 · winget 없음)")
    } elseif ($rc -eq -2) {
      Write-Host "  ! $L — 업데이트 실패: winget 이 $(Format-ProbeWhy $rc $VcRedistCap)서 중지함 (승인 창이 응답을 기다렸을 수 있음) · $fileNow · $still · 설치 창에서 다시 실행하거나 직접 실행: $hand" -ForegroundColor Red
      $Fails.Add("$L (winget 이 ${VcRedistCap}초 안에 끝나지 않음)")
    } elseif ($VcRedistRcReboot -contains $rc) {
      Write-Host "  ! $L — $who PC 를 다시 시작해야 완료된다고 함 ($(Format-ProbeWhy $rc 0)서) · $fileNow · 다시 시작한 뒤 설치를 다시 실행하세요 · $still" -ForegroundColor Red
      $Fails.Add("$L (PC 다시 시작 필요)")
    } elseif ($VcRedistRcCancelled -contains $rc) {
      Write-Host "  ! $L — 관리자 승인을 받지 못해 업데이트하지 못함 ($now) · $still · 승인할 수 있을 때 설치를 다시 실행하거나 직접 실행: $hand" -ForegroundColor Red
      $Fails.Add("$L (관리자 승인 없음)")
    } elseif ($VcRedistRcNewer -contains $rc) {
      Write-Host "  ! $L — $who 같거나 더 새 버전이 이미 설치되어 있다고 하지만 $fileNow — PC 다시 시작이 필요할 수 있음 · 다시 시작해도 그대로면 「설정 → 앱」에서 Microsoft Visual C++ 2015-2022 재배포 가능 패키지(x64)를 「수정」하세요 · $still" -ForegroundColor Red
      $Fails.Add("$L ($via 결과는 설치됨이지만 파일은 이전 버전)")
    } else {
      Write-Host "  ! $L — 업데이트 실패 ($who $(Format-ProbeWhy $rc 0)서) · $fileNow · $still$(if ($log) { ' — 마지막 출력:' })" -ForegroundColor Red
      if ($log) { Show-Log $log }
      Write-Host "     직접 실행:  $hand"
      $Fails.Add("$L ($via 종료 코드 $rc)")
    }
  }
  if ($log) { Remove-Item -LiteralPath $log, "$log.err" -ErrorAction SilentlyContinue }
}

#endregion 깔기
