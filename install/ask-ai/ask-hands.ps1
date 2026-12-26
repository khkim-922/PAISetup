# 창에서 `ask-ai.ps1` 을 부르는 손 — 설치 창과 자동 업데이트 진행 창이 한 벌로 쓴다(설치기가 진행 창에는 글째 끼운다). 창을 안 멈추게
#   찾기는 숨은 자식에게 맡기고, 부르는 창의 타이머가 답을 거둔다.
# `Start-AskFind <ask-ai.ps1> [고른 제품]` → 찾는 중인 자식. 못 띄우면 `$null` 이다.
function Start-AskFind([string]$Script, [string]$Prefer) {
  if (-not $Script -or -not (Test-Path -LiteralPath $Script)) { return $null }
  try {
    $psi = New-Object Diagnostics.ProcessStartInfo
    $psi.FileName = [Diagnostics.Process]::GetCurrentProcess().MainModule.FileName
    $psi.Arguments = '-NoProfile -ExecutionPolicy Bypass -File "{0}" -Find{1}' -f $Script, $(if ($Prefer) { " -Prefer `"$Prefer`"" })
    $psi.UseShellExecute = $false; $psi.CreateNoWindow = $true
    $psi.RedirectStandardInput = $true; $psi.RedirectStandardOutput = $true; $psi.RedirectStandardError = $true
    $psi.StandardOutputEncoding = [Text.Encoding]::UTF8
    $p = [Diagnostics.Process]::Start($psi)
    $p.StandardInput.Close(); $null = $p.StandardError.ReadToEndAsync()
    return @{ Proc = $p; Said = $p.StandardOutput.ReadToEndAsync(); Since = [Diagnostics.Stopwatch]::StartNew() }
  } catch { return $null }
}
# `Read-AskFind <찾는 중인 자식>` → 아직이면 `$null`, 끝났으면 @{ Key; Label } — 도는 AI 가 없거나 못 물었으면 둘 다 빈 글이다. 1분을 넘기면 그만둔다.
function Read-AskFind($Finding) {
  $none = @{ Key = ''; Label = '' }
  if (-not $Finding) { return $none }
  if (-not $Finding.Proc.HasExited) {
    if ($Finding.Since.Elapsed.TotalSeconds -lt 60) { return $null }
    try { $Finding.Proc.Kill() } catch { }
    return $none
  }
  if ($Finding.Said.Wait(500) -and $Finding.Said.Result -match '(?m)^ai\|([a-z]+)\|([^|\r\n]+)') { return @{ Key = $Matches[1]; Label = $Matches[2].Trim() } }
  return $none
}
# `Open-AskAi <ask-ai.ps1> <열쇠> <기록> [-Keep]` — 새 콘솔 창에서 그 AI 를 연다. 못 띄우면 던진다. 내는 것 없음.
function Open-AskAi([string]$Script, [string]$Key, [string]$Log, [switch]$Keep) {
  $line = '-NoProfile -ExecutionPolicy Bypass -File "{0}" -Run {1}{2}{3}' -f $Script, $Key, $(if ($Log) { " -Log `"$Log`"" }), $(if ($Keep) { ' -Keep' })
  Start-Process -FilePath (Join-Path $env:SystemRoot 'System32\WindowsPowerShell\v1.0\powershell.exe') -ArgumentList $line | Out-Null
}
