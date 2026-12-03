# PAISetup 자동 실행의 문지기 — 작업 스케줄러의 로그온 · 밤 작업이 부르고, 설치기가 쓴다.
param([switch]$Night)
$ErrorActionPreference = 'SilentlyContinue'
$body  = Join-Path $PSScriptRoot 'autorun.ps1'
$psExe = Join-Path $env:SystemRoot 'System32\WindowsPowerShell\v1.0\powershell.exe'
if (-not $Night) {
  if (-not (Test-Path -LiteralPath $body)) { exit 0 }
  $env:PAISETUP_AUTORUN_VIEWER = '1'
  & $psExe -NoProfile -ExecutionPolicy Bypass -File $body
  exit $LASTEXITCODE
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
