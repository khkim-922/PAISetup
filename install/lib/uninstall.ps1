#region 걷어내기 — 걷어내기 묶음(`-Only uninstall`)의 끝 걸음과 마지막 정리가 부르는 손
# 무엇을 어느 갈래로 걷나는 걷어내기 표(`$UninstallAlways` · `$UninstallAsk` · `$UninstallKeep`)가 든다. 여기 손들은 그 표의 한 줄이나
#   늘 걷는 갈래의 한 자리를 걷는다. 우리 것이라는 근거(설치 기록의 값 · 바이트 · 우리 이름 · 가리키는 곳)가 서는 것만 걷고, 안 서면
#   두고 그 자리를 댄다. 진 것은 빨간 줄 · `$Fails` 다 — 걷어내기는 이어 간다.

# 물어서 걷는 것 한 줄이 무엇을 드나 — 미리 보기의 줄이 쓴다(확인 창 · 안내 글의 목록이 그 줄에서 난다). 내는 것: 「 · 」로 이은 이름들.
# 프로그램 이름 끝의 괄호 덧말(`poppler (PDF 를 그림으로)`)은 뗀다 — 설치 줄에서는 왜 까는지를 알리지만, 지울지 고르는 한 줄에서는
#   이름만으로 알아보고 덧말이 줄을 두세 줄로 늘린다.
function Get-UninstallAskWhat($Item) {
  $programs = @($Item.Npm) + @($Item.Winget) + @($Item.Desktop) + @($Item.Ext)
  $names = @($programs | Where-Object { $_ } | ForEach-Object { $_.Label -replace '\s*\([^)]*\)$', '' })
  $names += @($Item.Tasks | Where-Object { $_ } | ForEach-Object { "예약 작업 $($_.Path)$($_.Name)" })
  $names += @($Item.Dirs | Where-Object { $_ } | ForEach-Object { ConvertTo-LedgerAt $_ })
  $names += @($Item.Files | Where-Object { $_ } | ForEach-Object { ConvertTo-LedgerAt $_ })
  return (@($names | Where-Object { $_ }) -join ' · ')
}

# 폴더 하나를 통째로 지운다 — 없으면 아무것도 안 한다. 내는 것: 지웠으면 참. 진 것은 빨간 줄 · `$Fails`.
function Remove-OwnedDir([string]$Path, [string]$Label) {
  if (-not $Path -or -not (Test-Path -LiteralPath $Path)) { return $false }
  try {
    Remove-Item -LiteralPath $Path -Recurse -Force -ErrorAction Stop
    Write-Host "  $Label — 지움 ($Path)" -ForegroundColor Green
    return $true
  } catch {
    Write-Host "  ! $Label — 지우지 못함: $(Say-Why $_) ($Path)" -ForegroundColor Red
    $script:Fails.Add("$Label (지우지 못함)")
    return $false
  }
}

# 설치 기록의 자산 파일(자리 `file` · 심은 손 `assets`)을 걷는다 — 놓은 바이트 그대로인 파일만 지우고, 바뀐 것은 사람이 고친 것이라 두고
#   알린다. 지운 뒤 빈 폴더는 그 자리(기록의 그 안의 자리) 아래에서 위로 걷는다. 장부를 못 읽으면 아무것도 안 지운다(노란 줄).
function Remove-LedgerFiles {
  $L = Read-PlantLedger $ClaudePlantLedger
  if ($L.Why) { Write-Host "  ! 홈에 깐 자료 — 설치 기록을 읽지 못해 정리하지 않음 ($($L.Why))" -ForegroundColor Yellow; return }
  $rows = @($L.Rows | Where-Object { $_.Place -ceq 'file' -and $_.By -ceq 'assets' })
  $gone = 0; $kept = @(); $roots = @{}
  foreach ($r in $rows) {
    $root = (ConvertFrom-LedgerAt $r.At).Path
    $roots[$root] = $true
    $p = Join-Path $root $r.Name
    if (-not (Test-Path -LiteralPath $p -PathType Leaf)) { continue }
    try {
      if ((Get-FileHash -LiteralPath $p -Algorithm SHA256 -ErrorAction Stop).Hash -ceq $r.Value) { Remove-Item -LiteralPath $p -Force -ErrorAction Stop; $gone++ }
      else { $kept += $p }
    } catch {
      Write-Host "  ! 홈에 깐 자료 — 지우지 못함: $(Say-Why $_) ($p)" -ForegroundColor Red
      $script:Fails.Add('홈에 깐 자료 (지우지 못함)')
    }
  }
  foreach ($root in $roots.Keys) {
    if (-not (Test-Path -LiteralPath $root -PathType Container)) { continue }
    foreach ($d in @(Get-ChildItem -LiteralPath $root -Recurse -Directory -Force -ErrorAction SilentlyContinue | Sort-Object { $_.FullName.Length } -Descending) + @(Get-Item -LiteralPath $root -Force)) {
      if (-not @(Get-ChildItem -LiteralPath $d.FullName -Force -ErrorAction SilentlyContinue).Count) { Remove-Item -LiteralPath $d.FullName -Force -ErrorAction SilentlyContinue }
    }
  }
  if ($gone) { Write-Host "  홈에 깐 자료 — 설치한 그대로인 파일 ${gone}개 지움 ($(@($roots.Keys | ForEach-Object { ConvertTo-LedgerAt $_ }) -join ' · '))" -ForegroundColor Green }
  foreach ($k in $kept) { Write-Host "  ! $k — 설치한 뒤 바뀐 파일이라 남김" -ForegroundColor Yellow }
  # 그 자리에 남은 기록 밖의 파일 — 설정 저장소의 배포 · 사람 · 도는 프로그램이 둔 것이라 두고 수만 댄다.
  foreach ($root in $roots.Keys) {
    $other = @(Get-ChildItem -LiteralPath $root -Recurse -File -Force -ErrorAction SilentlyContinue | Where-Object { $kept -notcontains $_.FullName })
    if ($other.Count) { Write-Host "  $(ConvertTo-LedgerAt $root) — 설치 기록에 없는 파일 $($other.Count)개는 남김 (설정 저장소 · 사람이 둔 것)" }
  }
}

# Node 가 보는 홈 자리(`$NodeHomeModules`)의 연결 가운데 npm 전역 자리를 가리키는 것만 걷는다 — 연결만 걷고 너머의 실물은 안 지운다.
#   ⚠ **`Remove-Item -Recurse` 를 정션에 쓰지 않는다** — 파워셸 5.1 은 정션 너머로 내려가 실물을 지운다. 비재귀 `Directory.Delete` 는
#   정션 자체만 걷는다. 걷은 뒤 그 자리가 비면 그 폴더도 걷는다.
function Remove-NodeHomeLinks {
  if (-not $NodeHomeModules -or -not (Test-Path -LiteralPath $NodeHomeModules)) { return }
  $globalMods = [IO.Path]::GetFullPath((Join-Path $NpmGlobalDir 'node_modules')).TrimEnd('\') + '\'
  $cands = @(Get-ChildItem -LiteralPath $NodeHomeModules -Force -ErrorAction SilentlyContinue)
  $cands += @($cands | Where-Object { $_.PSIsContainer -and $_.Name.StartsWith('@') -and -not ($_.Attributes -band [IO.FileAttributes]::ReparsePoint) } |
              ForEach-Object { Get-ChildItem -LiteralPath $_.FullName -Force -ErrorAction SilentlyContinue })
  $gone = @()
  foreach ($c in $cands) {
    if (-not ($c.Attributes -band [IO.FileAttributes]::ReparsePoint)) { continue }
    $t = @($c.Target | Where-Object { $_ }) | Select-Object -First 1
    if (-not $t) { continue }
    $tFull = try { [IO.Path]::GetFullPath([string]$t).TrimEnd('\') + '\' } catch { '' }
    if (-not $tFull.StartsWith($globalMods, [StringComparison]::OrdinalIgnoreCase)) { continue }
    try { [IO.Directory]::Delete($c.FullName); $gone += $c.Name }
    catch { Write-Host "  ! Node 홈 연결 — 걷지 못함: $(Say-Why $_) ($($c.FullName))" -ForegroundColor Red; $script:Fails.Add('Node 홈 연결 (걷지 못함)') }
  }
  foreach ($d in @(Get-ChildItem -LiteralPath $NodeHomeModules -Directory -Force -ErrorAction SilentlyContinue | Where-Object { $_.Name.StartsWith('@') }) + @(Get-Item -LiteralPath $NodeHomeModules -Force)) {
    if (-not ($d.Attributes -band [IO.FileAttributes]::ReparsePoint) -and -not @(Get-ChildItem -LiteralPath $d.FullName -Force -ErrorAction SilentlyContinue).Count) {
      Remove-Item -LiteralPath $d.FullName -Force -ErrorAction SilentlyContinue
    }
  }
  if ($gone.Count) { Write-Host "  Node 홈 연결 — 걷음 ($($gone -join ' · ') · 연결만 · npm 전역의 실물은 남김)" -ForegroundColor Green }
}

# 회사 인증서 사본 — 홈의 `node-ca.pem` 과 그것을 가리키는 `NODE_EXTRA_CA_CERTS` 를 걷는다. 그 값이 다른 파일을 가리키면 사람 것이라 둔다.
function Remove-NodeCa {
  $pem = Join-Path $homeDir 'node-ca.pem'
  $cur = [Environment]::GetEnvironmentVariable('NODE_EXTRA_CA_CERTS', 'User')
  if ($cur) {
    $same = try { [IO.Path]::GetFullPath($cur) -ieq [IO.Path]::GetFullPath($pem) } catch { $false }
    if ($same) { Remove-UserVar 'NODE_EXTRA_CA_CERTS' '설치가 넣은 회사 인증서 연결' }
    else { Write-Host "  ! NODE_EXTRA_CA_CERTS — 설치가 넣은 값이 아니라 남김 ($cur)" -ForegroundColor Yellow }
  }
  if (Test-Path -LiteralPath $pem -PathType Leaf) {
    try { Remove-Item -LiteralPath $pem -Force -ErrorAction Stop; Write-Host "  회사 인증서 사본 — 지움 ($(ConvertTo-LedgerAt $pem))" -ForegroundColor Green }
    catch { Write-Host "  ! 회사 인증서 사본 — 지우지 못함: $(Say-Why $_)" -ForegroundColor Red; $script:Fails.Add('회사 인증서 사본 (지우지 못함)') }
  }
}

# 앞 판이 깐 Teams 보내기 모듈 — 장부에 줄이 있는 판만 지우고 그 줄을 걷는다. 「공용 자산」과 걷어내기가 부른다. 줄이 없으면 사람 것이라 둔다.
#   다른 모듈이 기대는 판은 PowerShellGet 이 거절하니 그때부터 사람 것으로 넘긴다. 로그인은 모듈이 따로 보관하는 사람의 것이라 안 건드린다 —
#   끊는 법은 안내 글이 든다.
function Remove-GraphModule {
  $L = Read-RunLedger $ClaudePlantLedger
  $rows = @($L.Rows | Where-Object { $_.Place -ceq 'module' -and $_.By -ceq $GraphModuleBy })
  if ($L.Why -or -not $rows.Count) { return }   # 못 읽었다는 말은 장부를 먼저 읽는 걸음이 이미 했다
  foreach ($r in $rows) {
    $label = "$GraphModuleLabel ($($r.Name) $($r.At))"
    try {
      if (Test-Path -LiteralPath $r.Value -PathType Container) {   # 아니면 사람이 먼저 지웠다
        Uninstall-Module -Name $r.Name -RequiredVersion $r.At -ErrorAction Stop | Out-Null
        Write-Host "  $label — 이제 쓰지 않아 지움" -ForegroundColor Green
      }
    } catch {
      if ("$($_.FullyQualifiedErrorId)" -notlike 'UnableToUninstallAsOtherModulesNeedThisModule*') {
        # 설치에서는 줄이 남아 다음 설치가 다시 지우고, 걷어내기가 끝나면 장부도 지워져 다시 못 오니 손으로 칠 명령을 댄다
        $next = if ($Uninstalling) { "열린 PowerShell 창을 닫고 새 창에서 치세요: Uninstall-Module $($r.Name) -RequiredVersion $($r.At)" } else { '쓰지 않는 것이라 남아 있어도 괜찮습니다 · 다음 설치에서 다시 지웁니다' }
        Write-Host "  ! $label — 지우지 못함: $(Say-Why $_) · $next" -ForegroundColor $(if ($Uninstalling) { 'Red' } else { 'Yellow' })
        if ($Uninstalling) { $script:Fails.Add("$GraphModuleLabel (지우지 못함)") }
        continue
      }
      Write-Host "  ! $label — 다른 모듈이 함께 쓰고 있어 남김" -ForegroundColor Yellow
    }
    [void]$L.Rows.Remove($r)
  }
  $null = Save-PlantLedger $L
}

# 바탕화면 · 시작 메뉴의 설치기 바로 가기 — 지금 이름(`$AppName`)과 기존 이름(`$OldLnkNames`) 가운데 설치기(`…\Claude Code Setup\Setup.exe`)를
#   가리키는 것만 걷는다. 같은 이름이어도 다른 곳을 가리키면 사람 것이라 둔다.
function Remove-OurShortcuts {
  $launcher = Join-Path $RecordRoot 'Setup.exe'
  $gone = @()
  try { $sh = New-Object -ComObject WScript.Shell } catch { Write-Host "  ! 바로 가기 — 확인하지 못함: $(Say-Why $_)" -ForegroundColor Yellow; return }
  foreach ($dir in @([Environment]::GetFolderPath('Desktop'), [Environment]::GetFolderPath('Programs'))) {
    if (-not $dir -or -not (Test-Path -LiteralPath $dir)) { continue }
    foreach ($n in @(@($AppName) + @($OldLnkNames) | Where-Object { $_ } | Select-Object -Unique)) {
      $lnk = Join-Path $dir "$n.lnk"
      if (-not (Test-Path -LiteralPath $lnk -PathType Leaf)) { continue }
      $target = try { [string]$sh.CreateShortcut($lnk).TargetPath } catch { '' }
      if ($target -and $target -ieq $launcher) {
        try { Remove-Item -LiteralPath $lnk -Force -ErrorAction Stop; $gone += $lnk }
        catch { Write-Host "  ! 바로 가기 — 지우지 못함: $(Say-Why $_) ($lnk)" -ForegroundColor Red; $script:Fails.Add('바로 가기 (지우지 못함)') }
      } else { Write-Host "  ! $lnk — 설치기를 가리키지 않아 남김" -ForegroundColor Yellow }
    }
  }
  if ($gone.Count) { Write-Host "  바로 가기 — 지움 ($(@($gone | ForEach-Object { Split-Path -Leaf (Split-Path -Parent $_) }) -join ' · '))" -ForegroundColor Green }
}

# winget 으로 깐 것 하나를 지운다 — 받는 것: 화면 이름 · winget Id. 내는 것: 'gone' · 'absent' · 'failed'. winget 이 없으면 failed 다.
#   「깔린 것이 없다」(0x8A150014)는 실패가 아니라 없는 것이다. 지우는 판은 winget 의 조용한 지우기다(설치본마다 창이 뜰 수 있다).
function Remove-WingetPackage([string]$Label, [string]$Id) {
  if ($noWinget -or -not (Get-Command winget -ErrorAction SilentlyContinue)) {
    Write-Host "  ! $Label — winget 이 없어 지우지 못함 (설정 › 앱에서 직접 지우세요)" -ForegroundColor Red
    $script:Fails.Add("$Label (winget 없음)"); return 'failed'
  }
  Say-Busy $Label 'remove' @('winget uninstall', $Id)
  $log = [IO.Path]::GetTempFileName()
  try {
    $rc = Invoke-Logged 'winget' @('uninstall', '--id', $Id, '--exact', '--silent', '--accept-source-agreements', '--disable-interactivity') $log
    if ($rc -eq 0) { Write-Host "  $Label — 지움 (winget · $Id)" -ForegroundColor Green; return 'gone' }
    if ($rc -eq -1978335212) { Write-Host "  $Label — 깔려 있지 않음"; return 'absent' }
    Write-Host "  ! $Label — 지우지 못함 (winget 종료 코드 $rc · $Id)" -ForegroundColor Red
    Show-Log $log
    $script:Fails.Add("$Label (지우지 못함)"); return 'failed'
  } finally { Remove-Item -LiteralPath $log, "$log.err" -ErrorAction SilentlyContinue }
}

# 떠 있는 파이썬 손을 자식까지 끈다 — 받는 것: 화면 이름 · 명령줄의 정규식. 떠 있지 않으면 말이 없다. 다시 재어 남았거나 목록을 못 읽었으면
#   빨간 줄 · `$Fails` 다. 그 손이 쥔 폴더는 윈도가 못 지우게 막으므로 스킬 · 기록 폴더를 걷기 전에 부른다.
function Stop-ResidentProcs([string]$Label, [string]$Like) {
  $find = { @(Get-CimInstance Win32_Process -Filter "Name='pythonw.exe' or Name='python.exe'" -OperationTimeoutSec 10 -ErrorAction Stop | Where-Object { [string]$_.CommandLine -match $Like }) }
  try {
    $up = @(& $find)
    if (-not $up.Count) { return }
    foreach ($p in $up) { $null = Stop-HolderTree $p }
    $left = @(& $find)
  } catch { Write-Host "  ! $Label — 떠 있는지 확인하지 못함: $(Say-Why $_)" -ForegroundColor Red; $script:Fails.Add("$Label (끄지 못함)"); return }
  if (-not $left.Count) { Write-Host "  $Label — 끔" -ForegroundColor Green; return }
  Write-Host "  ! $Label — 끄지 못함 (작업 관리자에서 끝낸 뒤 걷어내기를 다시 누르세요: PID $(@($left | ForEach-Object { $_.ProcessId }) -join ' · '))" -ForegroundColor Red
  $script:Fails.Add("$Label (끄지 못함)")
}

# 걷어내기 표의 한 줄을 걷는다 — 물어서 걷는 줄은 사람이 고른 열쇠만, 늘 걷는 줄은 작업이 든 것만 부른다. 한 줄의 갈래마다 걷고, 진 것은 그 줄의 빨간 줄 · `$Fails` 다.
function Invoke-UninstallAsk($Item) {
  Write-Host ''
  Write-Host "  $($Item.Label)" -ForegroundColor Cyan
  if (@($Item.Npm | Where-Object { $_ }).Count) {
    if (-not (Get-Command npm -ErrorAction SilentlyContinue)) {
      Write-Host "  ! npm 이 없어 지우지 못함 — $(@($Item.Npm | ForEach-Object { $_.Label }) -join ' · ')" -ForegroundColor Red
      $script:Fails.Add("$($Item.Label) (npm 없음)")
    } else {
      $have = Measure-NpmGlobal @($Item.Npm | ForEach-Object { $_.Pkg })
      foreach ($r in $Item.Npm) {
        if ($have[$r.Pkg].State -eq 'no') { Write-Host "  $($r.Label) — 깔려 있지 않음"; continue }
        Say-Busy $r.Label 'remove' @('npm uninstall -g', $r.Pkg)
        $log = [IO.Path]::GetTempFileName()
        try {
          $rc = Invoke-Logged 'npm' @('uninstall', '-g', $r.Pkg) $log
          if ($rc -eq 0) { Write-Host "  $($r.Label) — 지움 (npm 전역 · $($r.Pkg))" -ForegroundColor Green }
          else { Write-Host "  ! $($r.Label) — 지우지 못함 (npm 종료 코드 $rc)" -ForegroundColor Red; Show-Log $log; $script:Fails.Add("$($r.Label) (지우지 못함)") }
        } finally { Remove-Item -LiteralPath $log, "$log.err" -ErrorAction SilentlyContinue }
      }
    }
  }
  foreach ($w in @($Item.Winget | Where-Object { $_ })) { $null = Remove-WingetPackage $w.Label $w.Id }
  foreach ($d in @($Item.Desktop | Where-Object { $_ })) {
    if ($d.Appx) {
      $pk = @(Get-AppxPackage -ErrorAction SilentlyContinue | Where-Object { $_.PackageFamilyName -eq $d.Appx })
      if (-not $pk.Count) { Write-Host "  $($d.Label) — 깔려 있지 않음"; continue }
      try { $pk | Remove-AppxPackage -ErrorAction Stop; Write-Host "  $($d.Label) — 지움 (앱 패키지 · $($d.Appx))" -ForegroundColor Green }
      catch { Write-Host "  ! $($d.Label) — 지우지 못함: $(Say-Why $_)" -ForegroundColor Red; $script:Fails.Add("$($d.Label) (지우지 못함)") }
    } elseif ($d.Id) { $null = Remove-WingetPackage $d.Label $d.Id }
  }
  if (@($Item.Ext | Where-Object { $_ }).Count) {
    if (-not (Get-Command code -ErrorAction SilentlyContinue)) {
      Write-Host '  VS Code 가 없어 확장을 지우지 않음 (VS Code 를 지웠으면 확장도 함께 사라짐)'
    } else {
      $installed = @(Get-Quiet 'code' @('--list-extensions') | ForEach-Object { "$_".Trim() })
      foreach ($x in $Item.Ext) {
        if ($installed -notcontains $x.Id) { Write-Host "  $($x.Label) — 깔려 있지 않음"; continue }
        $log = [IO.Path]::GetTempFileName()
        try {
          $rc = Invoke-Logged 'code' @('--uninstall-extension', $x.Id) $log
          if ($rc -eq 0) { Write-Host "  $($x.Label) — 지움 ($($x.Id))" -ForegroundColor Green }
          else { Write-Host "  ! $($x.Label) — 지우지 못함 (종료 코드 $rc)" -ForegroundColor Red; Show-Log $log; $script:Fails.Add("$($x.Label) (지우지 못함)") }
        } finally { Remove-Item -LiteralPath $log, "$log.err" -ErrorAction SilentlyContinue }
      }
    }
  }
  foreach ($t in @($Item.Tasks | Where-Object { $_ })) {
    try {
      if (Get-ScheduledTask -TaskPath $t.Path -TaskName $t.Name -ErrorAction SilentlyContinue) {
        Unregister-ScheduledTask -TaskPath $t.Path -TaskName $t.Name -Confirm:$false -ErrorAction Stop
        Write-Host "  작업 $($t.Path)$($t.Name) — 등록 해제함" -ForegroundColor Green
      }
    } catch { Write-Host "  ! 작업 $($t.Path)$($t.Name) — 등록 해제 실패: $(Say-Why $_)" -ForegroundColor Red; $script:Fails.Add("작업 $($t.Name) (해제 실패)") }
  }
  foreach ($l in @($Item.Procs | Where-Object { $_ })) { Stop-ResidentProcs $Item.Label $l }   # 작업을 지운 뒤 · 폴더를 지우기 전
  foreach ($d in @($Item.Dirs | Where-Object { $_ })) { $null = Remove-OwnedDir $d $Item.Label }
  foreach ($f in @($Item.Files | Where-Object { $_ })) {
    if (-not (Test-Path -LiteralPath $f)) { continue }
    try { Remove-Item -LiteralPath $f -Force -ErrorAction Stop; Write-Host "  $($Item.Label) — 지움 ($f)" -ForegroundColor Green }
    catch { Write-Host "  ! $($Item.Label) — 지우지 못함: $(Say-Why $_) ($f)" -ForegroundColor Red; $script:Fails.Add("$($Item.Label) (지우지 못함)") }
  }
}

# 마지막 정리 — 다른 손이 다 돈 뒤(끝 검증까지)에 걷는다: 고른 도구 값(`PAISETUP_*` — 손 · 세션 훅이 읽는다) · `~/.paisetup`(백업 폴더는
#   남긴다 — 걷어내기 동안 사람이 고친 파일을 손이 그리로 옮겼다) · 설치 폴더(`%LOCALAPPDATA%\Claude Code Setup` — 설치 기록 · 고른 것의
#   기록 · 펴 둔 묶음). 설치 폴더의 `logs` 는 남기고, 회사 키 사본은 물어서 걷는 줄(`key-blob`)을 골랐을 때만 걷는다.
# 지금 도는 판의 폴더(`$Here`)와 그 곁 `Setup.exe` 는 이 창과 설치 창이 쥐고 있어 지금 못 지운다 — 숨은 파워셸 하나를 띄워 이 실행과
#   설치 창이 끝나기를(프로세스가 사라지기를) 기다렸다가 지운다. 그 사이 PC 를 끄면 그 폴더가 남는다 — 다시 걷어내기를 누르면 지운다.
function Remove-UninstallLast {
  Write-Host ''
  Write-Host '  마지막 정리' -ForegroundColor Cyan
  foreach ($n in @('PAISETUP_PERSONAL', 'PAISETUP_PICK', 'PAISETUP_SITE', 'PAISETUP_UNITS', $WorkDirVar)) {
    if ([Environment]::GetEnvironmentVariable($n, 'User')) { Remove-UserVar $n '설치가 넣은 고른 도구 값' }
  }
  $pai = Join-Path $env:USERPROFILE '.paisetup'
  if (Test-Path -LiteralPath $pai) {
    $keepBak = Join-Path $pai 'backups'
    $left = @()
    foreach ($c in @(Get-ChildItem -LiteralPath $pai -Force -ErrorAction SilentlyContinue)) {
      if ($c.Name -ieq 'backups') { continue }
      try { Remove-Item -LiteralPath $c.FullName -Recurse -Force -ErrorAction Stop } catch { $left += $c.FullName }
    }
    if (-not (Test-Path -LiteralPath $keepBak)) { Remove-Item -LiteralPath $pai -Force -ErrorAction SilentlyContinue }
    if ($left.Count) { Write-Host "  ! ~/.paisetup — 일부를 지우지 못함 ($($left -join ' · '))" -ForegroundColor Red; $script:Fails.Add('~/.paisetup (일부를 지우지 못함)') }
    elseif (Test-Path -LiteralPath $keepBak) { Write-Host "  ~/.paisetup — 지움 · 백업 폴더는 남김 ($keepBak)" -ForegroundColor Green }
    else { Write-Host '  ~/.paisetup — 지움' -ForegroundColor Green }
  }
  # 걷는 손들이 백업 자리로 쓰려고 지은 폴더가 비었으면 걷는다 — 옮긴 것이 있으면 사람의 것이라 둔다.
  $claudeBak = Join-Path $homeDir 'backups'
  if ((Test-Path -LiteralPath $claudeBak -PathType Container) -and -not @(Get-ChildItem -LiteralPath $claudeBak -Force -ErrorAction SilentlyContinue).Count) {
    Remove-Item -LiteralPath $claudeBak -Force -ErrorAction SilentlyContinue
  }
  $root = $RecordRoot
  if (Test-Path -LiteralPath $root) {
    $hereFull = try { [IO.Path]::GetFullPath($Here).TrimEnd('\') } catch { '' }
    $keep = @('logs') + @(if ($RemoveKeys -notcontains 'key-blob') { Split-Path -Leaf $CompanyKeyBlob })
    # 남긴 것의 말 — 그 자리에 실제로 있는 것만 댄다.
    $keptSaid = @(@{ Name = 'logs'; Say = '설치 기록 파일' }, @{ Name = (Split-Path -Leaf $CompanyKeyBlob); Say = '회사 키 사본' } |
                  Where-Object { $keep -icontains $_.Name -and (Test-Path -LiteralPath (Join-Path $root $_.Name)) } | ForEach-Object { $_.Say })
    $keptTail = if ($keptSaid.Count) { " · 남긴 것: $($keptSaid -join ' · ')" } else { '' }
    $later = @()
    foreach ($c in @(Get-ChildItem -LiteralPath $root -Force -ErrorAction SilentlyContinue)) {
      if ($keep -icontains $c.Name) { continue }
      if ($c.FullName.TrimEnd('\') -ieq $hereFull) { $later += $c.FullName; continue }
      try { Remove-Item -LiteralPath $c.FullName -Recurse -Force -ErrorAction Stop } catch { $later += $c.FullName }
    }
    if ($later.Count) {
      # 기다릴 프로세스 — 이 실행과 그 위 사슬(설치 창이 띄운 cmd · 설치 창)이다. 사라지면 지운다(정해 둔 시간이 아니라 그 상태를 본다).
      $watch = @($PID)
      $p = Get-CimInstance Win32_Process -Filter "ProcessId = $PID" -ErrorAction SilentlyContinue
      for ($i = 0; $i -lt 2 -and $p -and $p.ParentProcessId; $i++) {   # 두 단계까지 — 더 오르면 탐색기를 기다린다
        $watch += [int]$p.ParentProcessId
        $p = Get-CimInstance Win32_Process -Filter "ProcessId = $($p.ParentProcessId)" -ErrorAction SilentlyContinue
      }
      $q = { param($s) "'" + ($s -replace "'", "''") + "'" }
      $body = "`$ErrorActionPreference = 'SilentlyContinue'`n" +
              "while (@($(@($watch | ForEach-Object { "$_" }) -join ',') | ForEach-Object { Get-Process -Id `$_ -ErrorAction SilentlyContinue }).Count) { Start-Sleep -Seconds 2 }`n" +
              (@($later | ForEach-Object { "Remove-Item -LiteralPath $(& $q $_) -Recurse -Force" }) -join "`n") + "`n" +
              "Remove-Item -LiteralPath `$PSCommandPath -Force`n"
      $cleaner = Join-Path ([IO.Path]::GetTempPath()) ("paisetup-cleanup-" + [guid]::NewGuid().ToString('N').Substring(0, 8) + '.ps1')
      try {
        [IO.File]::WriteAllText($cleaner, $body, (New-Object Text.UTF8Encoding($true)))
        Start-Process -FilePath (Join-Path $env:SystemRoot 'System32\WindowsPowerShell\v1.0\powershell.exe') -WindowStyle Hidden `
          -ArgumentList @('-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', "`"$cleaner`"") | Out-Null
        Write-Host "  설치 폴더 — 지움 · 지금 쓰는 판의 폴더는 이 창을 닫으면 지움$keptTail ($root)" -ForegroundColor Green
      } catch {
        Write-Host "  ! 설치 폴더 — 지금 쓰는 판의 폴더를 나중에 지울 준비를 못 함: $(Say-Why $_) — 창을 닫은 뒤 직접 지우세요 ($($later -join ' · '))" -ForegroundColor Yellow
      }
    } else {
      Write-Host "  설치 폴더 — 지움$keptTail ($root)" -ForegroundColor Green
    }
  }
}

#endregion 걷어내기
