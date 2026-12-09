# PAISetup 자동 실행의 문지기 — 작업 스케줄러의 로그온 · 밤 작업이 부르고, 설치기가 쓴다.
param([switch]$Night)
$ErrorActionPreference = 'SilentlyContinue'
$body  = Join-Path $PSScriptRoot 'autorun.ps1'
$psExe = Join-Path $env:SystemRoot 'System32\WindowsPowerShell\v1.0\powershell.exe'
# 비서 작업 붙잡기 — 지난 설치가 회사 스킬 데이터를 옮기려다 쓰는 중이라 물러났으면(표지 `@@PENDING@@`) 로그온 회차는 몸통보다 먼저 켜진
#   비서 작업을 끄고 그 이름을 붙잡은 작업의 기록(`@@HELD@@`)에 더한다 — 로그온 바로 뒤 일일 보고가 띄우는 로그인 창 Edge · 보고 창이 다시
#   옮기기를 막지 않게. 설치의 데이터 자리 걸음이 기록대로 다시 켜고 보고를 한 판 돌린다. 몸통이 그 걸음까지 안 갔으면(건너뛴 회차 · 진 설치)
#   몸통 뒤에 여기서 같은 기록대로 켜고 돌린다 — 안 그러면 아침 보고가 꺼진 채 남는다.
$pending = Join-Path $PSScriptRoot '@@PENDING@@'
$held    = Join-Path $PSScriptRoot '@@HELD@@'
$tasks   = '@@TASKPATH@@'
function Read-Held { @(Get-Content -LiteralPath $held -ErrorAction SilentlyContinue | Where-Object { "$_".Trim() }) }
if (-not $Night) {
  if (-not (Test-Path -LiteralPath $body)) { exit 0 }
  if (Test-Path -LiteralPath $pending) {
    $on = @(Get-ScheduledTask -TaskPath $tasks -ErrorAction SilentlyContinue | Where-Object { $_.State -ne 'Disabled' } | ForEach-Object { $_.TaskName })
    if ($on.Count) {
      try {
        [IO.File]::WriteAllLines($held, [string[]]@(@(Read-Held) + $on | Select-Object -Unique))
        foreach ($n in $on) { Disable-ScheduledTask -TaskPath $tasks -TaskName $n -ErrorAction SilentlyContinue | Out-Null }
      } catch { }
    }
  }
  $env:PAISETUP_AUTORUN_VIEWER = '1'
  & $psExe -NoProfile -ExecutionPolicy Bypass -File $body
  $rc = $LASTEXITCODE
  # 다른 설치가 돌고 있으면(부팅 뒤 놓친 밤 회차가 몇 초 먼저 섰다 — 몸통은 그래서 물러났다) 기록을 그 설치에 남긴다 — 그 설치의 데이터 자리
  #   걸음이 옮긴 뒤 켠다. 여기서 켜면 옮기는 도중에 보고가 떠 옛 자리를 쓴다.
  $others = @(Get-CimInstance Win32_Process -Property ProcessId, CommandLine -ErrorAction SilentlyContinue |
              Where-Object { $_.ProcessId -ne $PID -and "$($_.CommandLine)" -match '(?i)\\(install|autorun|deploy)\.ps1' })
  $left = if ($others.Count) { @() } else { @(Read-Held) }
  if ($left.Count) {
    $all = $true
    foreach ($n in $left) { if (-not (Enable-ScheduledTask -TaskPath $tasks -TaskName $n -ErrorAction SilentlyContinue)) { $all = $false } }
    if ($all) { Remove-Item -LiteralPath $held -Force -ErrorAction SilentlyContinue }
    if ($left -contains '@@CLOCK@@') { Start-ScheduledTask -TaskPath $tasks -TaskName '@@CLOCK@@' -ErrorAction SilentlyContinue }
  }
  exit $rc
}
if (Test-Path -LiteralPath $body) {
  $text = $null
  try { $text = [IO.File]::ReadAllText($body) } catch {
    $why = (($_.Exception.Message -split "`r?`n")[0]) -replace '\s+', ' '
    try { [IO.File]::WriteAllText((Join-Path $PSScriptRoot '.autorun-last'), ((Get-Date -Format 'yyyy-MM-dd HH:mm') + " 밤 문지기 — 몸통을 못 읽어 건너뜀 ($why) 코드 unreadable"), [Text.Encoding]::UTF8) } catch { }
    exit 1
  }
  if ($text.Contains('@@MARKER@@')) {
    & $psExe -NoProfile -ExecutionPolicy Bypass -File $body -Night
    exit $LASTEXITCODE
  }
}
Unregister-ScheduledTask -TaskName '@@TASK@@' -Confirm:$false
exit 0
