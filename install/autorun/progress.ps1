# PAISetup 로그온 자동 실행의 진행 창 — 자동 실행 몸통이 설치를 실제로 할 때 띄우고, 설치기가 몸통 곁에 쓴다.
# 부르는 꼴: powershell -NoProfile -ExecutionPolicy Bypass -File <이 파일> -Log <이 회차 기록> -WatchPid <몸통 PID> -From <지금 판>
# 하는 일: 그 기록을 따라 읽어 설치가 이미 찍는 줄만 갈라 주 화면 오른쪽 아래의 작은 창에 지금 걸음 · 막대 · 마지막 한 줄을 보인다.
#   읽는 줄과 그 꼴의 주인 — 걸음 머리줄 `[n/N] 이름`(설치기 `Get-StepTitle`) · 걸음 마침 줄 `── [n/N] 이름 — 완료 (N초)`
#   (`Write-Elapsed`) · 걸음 멎음 줄 `! [n/N] 이름 — 중단됨: …`(`Write-StepFault`) · `=== 검증` · `완료하지 못함` ·
#   `── 설치 완료`(설치기 끝) · 몸통의 `install.ps1 실행: <판>` · `새 판 <판> 을 받는다` · `=== PAISetup 자동 실행 완료 (코드 N) ===`(몸통 `Log`).
#   꼴이 어긋나면 설치는 멀쩡히 돌고 이 창의 막대만 선다.
# 안 하는 것: 설치에 아무것도 안 넘기고 빗장을 안 쥔다. 기록은 쓰기 · 지우기를 막지 않게 연다. 무엇이 지든 조용히 나간다 — 몸통은
#   이 창을 기다리지 않는다.
# 끝: 몸통이 `자동 실행 완료 (코드 0)` 을 적으면 「완료」를 보이고 몇 초 뒤 스스로 닫는다. 0 이 아니거나 그 줄 없이 몸통이 끝나면
#   「완료하지 못함 — 기록 보기」를 보이고 사람이 누를 때까지 남는다. 「숨기기」는 이 창만 닫고 설치는 그대로 간다.
param([string]$Log, [int]$WatchPid, [string]$From, [switch]$Detached)
$ErrorActionPreference = 'Stop'

# ⚠ **몸통의 프로세스 나무에서 빠진다** — 몸통이 띄운 첫 회는 같은 인자에 `-Detached` 를 붙여 저를 한 번 더 띄우고 바로 나간다. 뒤
#   회차의 멎음 가드는 몸통과 그 자손의 CPU 로 멎었나를 가르는데(몸통의 `Get-Tree` · `Get-TreeCpu`), 이 창이 자손으로 남으면 창의 틱이
#   멎은 회차를 「움직인다」로 읽혀 영영 안 거둔다. 부모가 끝난 창은 그 나무에 안 닿는다.
if (-not $Detached) {
  try {
    $psi = New-Object Diagnostics.ProcessStartInfo
    $psi.FileName = [Diagnostics.Process]::GetCurrentProcess().MainModule.FileName
    $psi.Arguments = '-NoProfile -ExecutionPolicy Bypass -File "{0}" -Log "{1}" -WatchPid {2} -From "{3}" -Detached' -f $PSCommandPath, $Log, $WatchPid, $From
    $psi.UseShellExecute = $false
    $psi.CreateNoWindow = $true
    [void][Diagnostics.Process]::Start($psi)
  } catch { }
  exit 0
}

# 틱 — 기록이 자랄 때는 1초마다, 이 초 넘게 조용하면 5초마다 읽는다.
$TickFastMs = 1000
$TickSlowMs = 5000
$QuietSec   = 120
# 「끝났다」를 보이고 닫기까지의 초.
$CloseOkSec = 4
# 창 크기와 화면 가장자리에서 띄우는 거리(픽셀 · 100 % 화면 기준).
$WinW = 360
$WinH = 112
$Edge = 12
# 첫 머리줄이 오기 전 막대의 분모 — 설치기가 이 파일을 쓸 때 설치 전체가 도는 걸음 수(`$Steps` 의 묶음 전용이 아닌 행)로 채운다. 머리줄(`[n/N]`)이 오면 그 분모로 간다.
$StepsDefault = [int]'@@STEPS@@'

function New-Line([int]$Y, [bool]$Bold) {
  $l = New-Object Windows.Forms.Label
  $l.AutoSize = $false; $l.AutoEllipsis = $true
  $l.Location = New-Object Drawing.Point(12, $Y); $l.Size = New-Object Drawing.Size(($WinW - 26), 18)
  if ($Bold) { $l.Font = New-Object Drawing.Font($font, [Drawing.FontStyle]::Bold) }
  $pane.Controls.Add($l); return $l
}

function New-Link([string]$Text, [int]$X) {
  $a = New-Object Windows.Forms.LinkLabel
  $a.Text = $Text; $a.AutoSize = $true; $a.Location = New-Object Drawing.Point($X, 88)
  $pane.Controls.Add($a); return $a
}

function Open-Log {
  if (-not $Log -or -not (Test-Path -LiteralPath $Log)) { return $null }
  try {
    $fs = New-Object IO.FileStream($Log, [IO.FileMode]::Open, [IO.FileAccess]::Read, ([IO.FileShare]::ReadWrite -bor [IO.FileShare]::Delete))
    return New-Object IO.StreamReader($fs, [Text.Encoding]::UTF8)
  } catch { return $null }
}

# 한 줄을 상태에 반영한다. 몸통의 `Log` 줄은 `[날짜 시각] ` 머리를 떼고 읽는다 — 설치의 줄은 그 머리 없이 그대로 온다.
function Step-Line([string]$Raw) {
  $line = $Raw.TrimEnd("`r").TrimStart([char]0xFEFF)
  $own = $false
  if ($line -match '^\[\d{4}-\d\d-\d\d \d\d:\d\d:\d\d\] (.*)$') { $line = $Matches[1]; $own = $true }
  $text = $line.Trim()
  if (-not $text) { return }
  # 마지막 한 줄은 머리줄(걸음 · 검증)을 안 든다 — 그 글은 바로 위 지금 걸음 칸이 이미 든다.
  #   설치의 흐름 줄(자식이 낸 줄 · 받는 진행 — 앞 공백 셋 이상, 꼴은 설치기의 `Show-ChildLine` 머리말)은 주제(마지막 항목 줄)를 갈지 않고
  #   그 뒤에 붙인다 — 「설치 성공」만 떠 어느 프로그램인지 잃지 않게. 주제는 끝의 괄호 곁말을 떼고 40자에서 자른다(설치 창의 같은 칸과 같은 꼴).
  if ($own -or $line -notmatch '^(\[\d+/\d+\]|=== 검증)') {
    if (-not $own -and $line -match '^\s{3,}\S' -and $script:topic) {
      $head = $script:topic -replace '\s*\([^()]*\)\s*$', ''
      if ($head.Length -gt 40) { $head = $head.Substring(0, 40) + '…' }
      $script:last = "$head — $text"
    }
    else { $script:last = $text; if (-not $own) { $script:topic = $text } }
  }
  if ($own) {
    if ($text -match '^새 판 (\S+) 을 받는다') { $script:to = $Matches[1]; $script:cell = "새 버전 $($Matches[1]) 다운로드 중" }
    elseif ($text -match '^install\.ps1 실행: (\S+)') { $script:to = $Matches[1]; $script:cell = '준비' }
    elseif ($text -match '^=== PAISetup 자동 실행 완료 \(코드 (\S+)\) ===') { $script:rc = $Matches[1] }
    return
  }
  if ($line -match '^\[(\d+)/(\d+)\]\s*(.*)$') {
    $script:steps = [int]$Matches[2]; $script:done = [int]$Matches[1] - 1
    $script:cell = "[$($Matches[1])/$($Matches[2])] $($Matches[3])"
  } elseif ($line -match '^\s*── \[(\d+)/(\d+)\] .* — 완료 \(') {
    $script:steps = [int]$Matches[2]; $script:done = [int]$Matches[1]
  } elseif ($line -match '^\s*! \[(\d+)/(\d+)\] .* — 중단됨') {
    $script:steps = [int]$Matches[2]; $script:done = [int]$Matches[1]; $script:hurt = $true
  } elseif ($line -match '^=== 검증') {
    $script:done = $script:steps; $script:cell = '검증'
  } elseif ($line -match '^완료하지 못함') {
    $script:hurt = $true
  } elseif ($line -match '^── 설치 완료') {
    $script:done = $script:steps; $script:cell = '마무리'
  }
}

function Pump {
  if (-not $script:reader) { $script:reader = Open-Log }
  if (-not $script:reader) { return $false }
  $chunk = $script:reader.ReadToEnd()
  if (-not $chunk) { return $false }
  $parts = ($script:pending + $chunk) -split "`n"
  # 줄끝 없이 끝난 조각은 다음 틱에 이어 읽는다 — 쓰는 쪽이 한 줄을 다 쓰기 전에 읽었을 수 있다.
  $script:pending = $parts[-1]
  for ($i = 0; $i -lt $parts.Count - 1; $i++) { Step-Line $parts[$i] }
  return $true
}

function Show-State {
  $lTitle.Text = if ($script:to -and $script:to -ne $From) { "PAISetup 자동 업데이트 · $From → $($script:to)" } else { "PAISetup 자동 점검 · $From" }
  $bar.Maximum = [Math]::Max(1, $script:steps)
  $bar.Value = [Math]::Max(0, [Math]::Min($bar.Maximum, $script:done))
  switch ($script:final) {
    'ok'  { $lCell.Text = '완료'; $lCell.ForeColor = [Drawing.Color]::ForestGreen; $lLast.Text = '이 창은 곧 닫힙니다' }
    'bad' { $lCell.Text = '완료하지 못함 — 기록 보기'; $lCell.ForeColor = [Drawing.Color]::Firebrick }
    default {
      $lCell.Text = $script:cell
      $lCell.ForeColor = if ($script:hurt) { [Drawing.Color]::Firebrick } else { [Drawing.Color]::Black }
      $lLast.Text = $script:last
    }
  }
}

function Set-Final([string]$Why) {
  if ($script:rc -eq '0' -and -not $Why) {
    $script:final = 'ok'; $script:done = $script:steps; $script:closeAt = (Get-Date).AddSeconds($CloseOkSec)
  } else {
    $script:final = 'bad'
    $lLast.Text = if ($Why) { $Why } else { "종료 코드 $($script:rc) — 남은 문제는 기록 끝에서 확인하세요" }
  }
}

try {
  try { [Diagnostics.Process]::GetCurrentProcess().PriorityClass = 'BelowNormal' } catch { }
  Add-Type -AssemblyName System.Windows.Forms, System.Drawing
  # 앞으로 안 가져오는 맨 위 창 — 뜰 때도 눌릴 때도 일하는 창의 입력을 안 빼앗는다. `TopMost` 속성은 안 쓴다 — 그 설정이 창을
  #   앞 창으로 만든다. 맨 위는 창 꼴(WS_EX_TOPMOST)로 준다.
  Add-Type -ReferencedAssemblies System.Windows.Forms, System.Drawing -TypeDefinition @"
public class PAISetupProgressForm : System.Windows.Forms.Form {
  protected override bool ShowWithoutActivation { get { return true; } }
  protected override System.Windows.Forms.CreateParams CreateParams {
    get {
      System.Windows.Forms.CreateParams p = base.CreateParams;
      p.ExStyle |= 0x08000000 | 0x00000008 | 0x00000080; // WS_EX_NOACTIVATE · WS_EX_TOPMOST · WS_EX_TOOLWINDOW
      return p;
    }
  }
}
"@
  [Windows.Forms.Application]::EnableVisualStyles()

  $script:watch = $null
  try { $script:watch = [Diagnostics.Process]::GetProcessById($WatchPid); $null = $script:watch.Handle } catch { $script:watch = $null }

  $script:reader  = $null
  $script:pending = ''
  $script:to      = ''
  $script:cell    = '새 판이 있는지 보는 중'
  $script:last    = ''
  $script:topic   = ''   # 마지막 한 줄의 주제 — 설치의 항목 줄. 흐름 줄(앞 공백 셋 이상)은 이것을 안 갈고 뒤에 붙는다
  $script:steps   = $StepsDefault
  $script:done    = 0
  $script:hurt    = $false
  $script:rc      = $null
  $script:final   = ''
  $script:closeAt = $null
  $script:grewAt  = Get-Date

  # 창과 그 칸(제목 · 단계 · 막대 · 마지막 줄 · 링크 둘)을 짓는다
  # 남기는 이름 — `$aHide` · `$aLog` · `$bar` · `$f` · `$font` · `$lCell` · `$lLast` · `$lTitle` · `$pane`
  function New-ProgressForm {
  $font = New-Object Drawing.Font('Malgun Gothic', 12, [Drawing.GraphicsUnit]::Pixel)
  $f = New-Object PAISetupProgressForm
  $f.Text = 'PAISetup 자동 업데이트'
  $f.FormBorderStyle = 'None'
  $f.ShowInTaskbar = $false
  $f.StartPosition = 'Manual'
  $f.Font = $font
  $f.Size = New-Object Drawing.Size($WinW, $WinH)
  $wa = [Windows.Forms.Screen]::PrimaryScreen.WorkingArea
  $f.Location = New-Object Drawing.Point(($wa.Right - $WinW - $Edge), ($wa.Bottom - $WinH - $Edge))
  $f.BackColor = [Drawing.Color]::FromArgb(170, 170, 170)
  $f.Padding = New-Object Windows.Forms.Padding(1)
  $pane = New-Object Windows.Forms.Panel
  $pane.Dock = 'Fill'
  $pane.BackColor = [Drawing.Color]::White
  $f.Controls.Add($pane)

  $lTitle = New-Line 8 $true
  $lCell  = New-Line 30 $false
  $bar = New-Object Windows.Forms.ProgressBar
  $bar.Location = New-Object Drawing.Point(12, 52); $bar.Size = New-Object Drawing.Size(($WinW - 26), 10)
  $bar.Minimum = 0; $bar.Maximum = $StepsDefault
  $pane.Controls.Add($bar)
  $lLast = New-Line 68 $false
  $lLast.ForeColor = [Drawing.Color]::DimGray
  $aLog  = New-Link '기록 보기' ($WinW - 128)
  $aHide = New-Link '숨기기' ($WinW - 62)
  }
  . New-ProgressForm

  $timer = New-Object Windows.Forms.Timer
  $timer.Interval = $TickFastMs
  $timer.Add_Tick({
    try {
      if ($script:final) {
        if ($script:closeAt -and (Get-Date) -ge $script:closeAt) { $timer.Stop(); $f.Close() }
        return
      }
      $gone = $true
      try { $gone = (-not $script:watch) -or $script:watch.HasExited } catch { $gone = $true }
      if (Pump) { $script:grewAt = Get-Date; $timer.Interval = $TickFastMs }
      elseif (((Get-Date) - $script:grewAt).TotalSeconds -gt $QuietSec) { $timer.Interval = $TickSlowMs }
      if ($null -ne $script:rc) { Set-Final '' }
      elseif ($gone) {
        # 끝난 뒤에 쓴 줄까지 마저 읽고 가른다.
        [void](Pump)
        if ($script:pending) { Step-Line $script:pending; $script:pending = '' }
        if ($null -ne $script:rc) { Set-Final '' } else { Set-Final '자동 실행이 완료 표시 없이 끝남 — 기록 끝을 확인하세요' }
      }
      Show-State
      if ($script:final -eq 'bad') { $timer.Stop() }
      elseif ($script:final -eq 'ok') { $timer.Interval = $TickFastMs }
    } catch { }
  })

  $aLog.Add_LinkClicked({
    try { Start-Process -FilePath $Log } catch { try { Start-Process -FilePath 'notepad.exe' -ArgumentList ('"' + $Log + '"') } catch { } }
    if ($script:final -eq 'bad') { $f.Close() }
  })
  $aHide.Add_LinkClicked({ $f.Close() })
  $f.Add_Shown({ Show-State; $timer.Start() })

  [void](Pump)
  Show-State
  [Windows.Forms.Application]::Run($f)
} catch { }
try { if ($script:reader) { $script:reader.Dispose() } } catch { }
exit 0
