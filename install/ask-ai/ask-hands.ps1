# `ask-ai.ps1` 과 그것을 부르는 창이 같이 쓰는 손 — 설치 창과 자동 업데이트 진행 창이 한 벌로 쓴다(설치기가 진행 창에는 글째 끼운다).
#   창을 안 멈추게 찾기는 숨은 자식에게 맡기고, 부르는 창의 타이머가 답을 거둔다.
# `Start-AskFind <ask-ai.ps1> [고른 제품]` → 찾는 중인 자식. 못 띄우면 `$null` 이다.
function Start-AskFind([string]$Script, [string]$Prefer) {
  if (-not $Script -or -not (Test-Path -LiteralPath $Script)) { return $null }
  try {
    $psi = New-Object Diagnostics.ProcessStartInfo
    $psi.FileName = [Diagnostics.Process]::GetCurrentProcess().MainModule.FileName
    $psi.Arguments = '-NoProfile -ExecutionPolicy Bypass -File "{0}" -Find{1}' -f $Script, $(if ($Prefer) { " -Prefer `"$Prefer`"" })
    $psi.WorkingDirectory = $env:SystemRoot
    $psi.UseShellExecute = $false; $psi.CreateNoWindow = $true
    $psi.RedirectStandardInput = $true; $psi.RedirectStandardOutput = $true; $psi.RedirectStandardError = $true
    $psi.StandardOutputEncoding = [Text.Encoding]::UTF8
    $p = [Diagnostics.Process]::Start($psi)
    $p.StandardInput.Close(); $null = $p.StandardError.ReadToEndAsync()
    return @{ Proc = $p; Line = $p.StandardOutput.ReadLineAsync(); Since = [Diagnostics.Stopwatch]::StartNew() }
  } catch { return $null }
}
# `Read-AskFind <찾는 중인 자식>` → 아직이면 `$null`, 끝났으면 @{ Key; Label; Late } — 도는 AI 가 없으면 앞 둘이 빈 글이고, 못 물었거나 다 못
#   봤으면 Late 도 참이다. 답 줄이 오는 대로 믿는다 — 재던 CLI 가 남긴 자식이 출력 통로를 쥐고 있으면 그 끝은 안 온다.
function Read-AskFind($Finding) {
  $late = @{ Key = ''; Label = ''; Late = $true }
  if (-not $Finding) { return $late }
  while ($Finding.Line.IsCompleted) {
    $line = if ($Finding.Line.IsFaulted) { $null } else { $Finding.Line.Result }
    if ($null -eq $line -or $line -ceq 'late|') { return $late }
    if ($line -ceq 'none|') { return @{ Key = ''; Label = ''; Late = $false } }
    if ($line -match '^ai\|([a-z]+)\|(.+)$') { return @{ Key = $Matches[1]; Label = $Matches[2].Trim(); Late = $false } }
    $Finding.Line = $Finding.Proc.StandardOutput.ReadLineAsync()
  }
  if ($Finding.Since.Elapsed.TotalSeconds -lt 150) { return $null }
  try { $Finding.Proc.Kill() } catch { }
  return $late
}
# `Open-AskAi <ask-ai.ps1> <열쇠> <기록> [-Keep]` — 새 콘솔 창에서 그 AI 를 연다. 못 띄우면 던진다. 내는 것 없음.
#   `-Keep` 은 걷어낸 뒤라 이 창이 닫히면 설치 폴더가 지워지는 판이다 — 사본을 먼저 지어 거기서 연다. 새 콘솔의 현재 폴더는 늘 설치 폴더
#   밖이다: 어느 프로그램의 현재 폴더인 동안에는 윈도우가 그 폴더를 못 지운다.
function Open-AskAi([string]$Script, [string]$Key, [string]$Log, [switch]$Keep) {
  if ($Keep) { $Script = Join-Path (Copy-AskKit (Split-Path -Parent (Split-Path -Parent (Split-Path -Parent $Script)))) 'install\ask-ai\ask-ai.ps1' }
  $line = '-NoProfile -ExecutionPolicy Bypass -File "{0}" -Run {1}{2}' -f $Script, $Key, $(if ($Log) { " -Log `"$Log`"" })
  Start-Process -FilePath (Join-Path $env:SystemRoot 'System32\WindowsPowerShell\v1.0\powershell.exe') -ArgumentList $line -WorkingDirectory $env:SystemRoot | Out-Null
}
# `Copy-AskKit <설치 폴더>` → 맡기는 데 드는 파일만 옮긴 임시 폴더(설치 폴더와 같은 짜임).
# ⚠ 값 파일은 지시 줄(`#…`)만 옮긴다 — 사람이 거기 키를 적어 뒀을 수 있다.
function Copy-AskKit([string]$KitRoot) {
  $to = Join-Path ([IO.Path]::GetTempPath()) 'paisetup-ask-ai'
  foreach ($d in 'install\lib', 'install\ui') { New-Item -ItemType Directory -Path (Join-Path $to $d) -Force -ErrorAction Stop | Out-Null }
  Copy-Item -LiteralPath (Join-Path $KitRoot 'install\ask-ai') -Destination (Join-Path $to 'install') -Recurse -Force -ErrorAction Stop
  foreach ($f in 'install.ps1', 'VERSION', 'TROUBLESHOOTING.md', 'UNINSTALL.md', 'install\ui\hide-address.ps1', 'install\lib\process.ps1', 'install\lib\local-proxy.ps1', 'install\lib\claude.ps1', 'install\lib\gh.ps1') {
    Copy-Item -LiteralPath (Join-Path $KitRoot $f) -Destination (Join-Path $to $f) -Force -ErrorAction Stop
  }
  $directives = @(Get-Content -LiteralPath (Join-Path $KitRoot 'install.env') -Encoding UTF8 | Where-Object { $_ -match '^\s*#' })
  [IO.File]::WriteAllLines((Join-Path $to 'install.env'), [string[]]$directives, (New-Object Text.UTF8Encoding $false))
  $to
}
# `Get-LastRunLog <기록 폴더>` → 설치를 실제로 한 가장 나중 판의 기록(창 · 콘솔의 `install-*` · 자동 실행의 `autorun-*`). 없으면 빈 글이다.
#   자동 실행은 건너뛴 회차에도 기록을 남긴다 — 그것을 집으면 그 앞에서 실패한 판이 가려진다.
function Get-LastRunLog([string]$LogDir) {
  foreach ($f in Get-ChildItem -LiteralPath $LogDir -Filter '*.log' -File -ErrorAction SilentlyContinue | Where-Object { $_.Name -match '^(install|autorun)-' } | Sort-Object LastWriteTime -Descending) {
    if ($f.Name -like 'install-*' -or (Select-String -LiteralPath $f.FullName -SimpleMatch 'install.ps1 실행:' -Encoding UTF8 -Quiet)) { return $f.FullName }
  }
  return ''
}
