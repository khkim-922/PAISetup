# PAISetup 로그온 자동 실행의 진행 창 — 자동 실행 몸통이 설치를 실제로 할 때 띄우고, 설치기가 몸통 곁에 쓴다.
# 부르는 꼴: powershell -NoProfile -ExecutionPolicy Bypass -File <이 파일> -Log <이 회차 기록> -WatchPid <몸통 PID> -From <지금 판>
# 하는 일: 그 기록을 따라 읽어 설치가 이미 찍는 줄만 갈라 주 화면 오른쪽 아래의 작은 창에 지금 걸음 · 막대 · 마지막 한 줄을 보인다.
#   읽는 줄과 그 꼴의 주인 — 걸음 머리줄 `[n/N] 이름`(설치기 `Get-StepTitle`) · 걸음 마침 줄 `── [n/N] 이름 — 완료 (N초)`
#   (`Write-Elapsed`) · 걸음 멎음 줄 `! [n/N] 이름 — 중단됨: …`(`Write-StepFault`) · `=== 검증` · `완료하지 못함` ·
#   `── 설치 완료` · `── 설치를 완료하지 못함`(설치기 끝) · 몸통의 `install.ps1 실행: <판>` · `새 판 <판> 을 받는다` · `=== PAISetup 자동 실행 완료 (코드 N) ===`(몸통 `Log`).
#   꼴이 어긋나면 설치는 멀쩡히 돌고 이 창의 막대만 선다.
# 안 하는 것: 설치에 아무것도 안 넘기고 빗장을 안 쥔다. 기록은 쓰기 · 지우기를 막지 않게 연다. 무엇이 지든 조용히 나간다 — 몸통은
#   이 창을 기다리지 않는다.
# 끝: 몸통이 `자동 실행 완료 (코드 0)` 을 적으면 「완료」를 보이고 몇 초 뒤 스스로 닫는다. 0 이 아니거나 그 줄 없이 몸통이 끝나면
#   「완료하지 못함 — 기록 보기」를 보이고 사람이 누를 때까지 남는다. 그때 고른 AI 에게 맡길 수 있으면 「<이름> 에게 맡기기」(로그인 전이면
#   「<이름> 에 로그인하고 맡기기」)가 앞에 서고, 없으면 기록을 보낼 곳을 댄다. 「숨기기」는 이 창만 닫고 설치는 그대로 간다.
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
# 화면 가장자리에서 띄우는 거리(WPF 단위 · 100 % 화면의 픽셀).
$Edge = 12
# 첫 머리줄이 오기 전 막대의 분모 — 설치기가 이 파일을 쓸 때 설치 전체가 도는 걸음 수(`$Steps` 의 묶음 전용이 아닌 행)로 채운다. 머리줄(`[n/N]`)이 오면 그 분모로 간다.
$StepsDefault = [int]'@@STEPS@@'
# 사람이 보는 차례 — 칸마다 `하는 말|걸음 이름,걸음 이름`(설치기의 `$Stages` · `$Steps`). 걸음 이름으로 지금 칸을 가려 그 말을 보이고, 왼쪽 점이 그만큼 켜진다.
$Stages = @('@@STAGES@@' -split ';' | Where-Object { $_ } | ForEach-Object { $say, $names = $_ -split '\|', 2; @{ Say = $say; Steps = @("$names" -split ',') } })
# 창의 꼴 — 설치기가 `progress.xaml` 과 설치 창의 옷을 끼운다. 꽃은 설치 폴더의 아이콘이고, 그 폴더가 걷혔으면 안 그린다.
$IconPath = '@@ICON@@'
$WindowXaml = @'
@@WINDOW@@
'@

# 주소 가리기 `Hide-Address` — 아래 자리에 설치기가 `install/ui/hide-address.ps1` 을 끼운다.
# @@HIDE@@

# AI 에게 맡기는 손 `Start-AskFind` · `Read-AskFind` · `Get-KeyWhyWord` · `Get-TipWord` · `Get-AskWord` · `Open-AskAi` — 아래 자리에 설치기가 `install/ask-ai/ask-hands.ps1` 을 끼운다.
# 그 도구는 설치 폴더에 있고, 폴더가 걷혔으면 맡기는 길도 안 선다. 보낼 곳은 설치 묶음의 값(`#contact`)이다.
$AskScript = '@@ASK@@'
$Contact   = '@@CONTACT@@'
# @@ASKHANDS@@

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
  $text = Hide-Address $line.Trim()   # 이 창에 서는 글이다 — 원문은 기록 파일이 든다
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
    # 지금 걸음 칸이 사람 말로 옮긴 줄은 마지막 한 줄에 또 안 든다 — 몸통의 기록 말투라 바로 위의 되풀이가 된다
    if ($text -match '^새 판 (\S+) 을 받는다') { $script:to = $Matches[1]; $script:cell = "새 버전 $($Matches[1]) 을 받고 있습니다"; $script:last = '' }
    elseif ($text -match '^install\.ps1 실행: (\S+)') { $script:to = $Matches[1]; $script:cell = '설치를 준비하고 있습니다'; $script:last = '' }
    elseif ($text -match '^=== PAISetup 자동 실행 완료 \(코드 (\S+)\) ===') { $script:rc = $Matches[1] }
    return
  }
  if ($line -match '^\[(\d+)/(\d+)\]\s*(.*)$') {
    $script:steps = [int]$Matches[2]; $script:done = [int]$Matches[1] - 1
    $script:cell = "$($Matches[3]) ($($Matches[1])/$($Matches[2]))"
    $at = "($($Matches[1])/$($Matches[2]))"; $name = $Matches[3].Trim()
    for ($i = 0; $i -lt $Stages.Count; $i++) {
      if ($Stages[$i].Steps -contains $name) { if ($i -gt $script:stage) { $script:stage = $i }; $script:cell = "$($Stages[$i].Say) $at" }
    }
  } elseif ($line -match '^\s*── \[(\d+)/(\d+)\] .* — 완료 \(') {
    $script:steps = [int]$Matches[2]; $script:done = [int]$Matches[1]
  } elseif ($line -match '^\s*! \[(\d+)/(\d+)\] .* — 중단됨') {
    $script:steps = [int]$Matches[2]; $script:done = [int]$Matches[1]; $script:hurt = $true
  } elseif ($line -match '^=== 검증') {
    $script:done = $script:steps; $script:stage = $Stages.Count - 1
    $script:cell = if ($Stages.Count) { $Stages[-1].Say } else { '검증' }
  } elseif ($line -match '^완료하지 못함') {
    $script:hurt = $true
  } elseif ($line -match '^── 설치( 완료|를 완료하지 못함) \(') {
    $script:done = $script:steps; $script:cell = '마무리하고 있습니다'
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
    'ok'  { $lCell.Text = '완료'; $lCell.Foreground = $Tone.Ok; $lCell.FontWeight = 'Bold'; $lLast.Text = '이 창은 곧 닫힙니다' }
    'bad' { $lCell.Text = '완료하지 못함 — 기록 보기'; $lCell.Foreground = $Tone.Bad; $lCell.FontWeight = 'Bold'; $bar.Foreground = $Tone.Bad }
    default {
      $lCell.Text = $script:cell
      $lCell.Foreground = if ($script:hurt) { $Tone.Bad } else { $Tone.Ink }
      $lLast.Text = $script:last
    }
  }
  for ($i = 0; $i -lt $dots.Children.Count; $i++) {
    $dots.Children[$i].Fill = if ($script:final -eq 'ok') { $Tone.Sun }
                              elseif ($script:final -eq 'bad' -and $i -eq [Math]::Max(0, $script:stage)) { $Tone.BadDot }
                              elseif ($i -le $script:stage) { $Tone.Sun } else { $Tone.Dim }
  }
}

function Set-Final([string]$Why) {
  if ($script:rc -eq '0' -and -not $Why) {
    $script:final = 'ok'; $script:done = $script:steps; $script:closeAt = (Get-Date).AddSeconds($CloseOkSec)
  } else {
    $script:final = 'bad'
    $lLast.Text = if ($Why) { $Why } else { "종료 코드 $($script:rc) — 남은 문제는 기록 끝에서 확인하세요" }
    $script:finding = Start-AskFind $AskScript
    $script:asking = $true
  }
}
# 찾기가 끝났으면 링크나 보낼 곳을 세운다. 내는 것 — 끝났나.
function Complete-AskFind {
  $found = Read-AskFind $script:finding
  if (-not $found) { return $false }
  $script:asking = $false
  $why = Get-KeyWhyWord $found.Why
  if ($found.Key) {
    $aAsk.Content = Get-AskWord $found.Label $found.SignIn; $aAsk.Visibility = 'Visible'
    $script:askKey = $found.Key; $script:askSignIn = $found.SignIn
    if ($why) { $lLast.Text = $why }
  } elseif ($Contact) {
    $lLast.Text = "$(if ($why) { "$why. " })기록 파일을 $Contact 로 보내 주세요"
    $lLast.ToolTip = @($(if ($why) { Get-TipWord $found.Tip } else { '이 PC 에서 쓸 수 있는 AI 를 찾지 못했습니다' }), '문제가 풀렸어도 보내 주시면 다음 판에서 고칩니다. 파일에 키는 들어 있지 않습니다' | Where-Object { $_ }) -join '. '
  }
  # 까닭은 한 줄에 다 안 든다 — 접어 보인다(창은 커져도 아래 끝에 붙어 있다)
  if ($why) { $lLast.TextWrapping = 'Wrap' }
  return $true
}

try {
  try { [Diagnostics.Process]::GetCurrentProcess().PriorityClass = 'BelowNormal' } catch { }
  Add-Type -AssemblyName PresentationFramework, PresentationCore, WindowsBase
  # 소프트웨어로 그린다 — 원격 세션 · GPU 드라이버가 얇은 VDI 에서 그려지는 쪽이 정해진다(설치 창과 같다)
  [Windows.Media.RenderOptions]::ProcessRenderMode = 'SoftwareOnly'
  # 일하는 창의 입력을 안 빼앗는다 — 뜰 때는 창 꼴의 `ShowActivated=False` 가, 눌릴 때는 이 윈도 꼴이 막는다. 못 걸면 누를 때만 앞으로 온다.
  try {
    Add-Type -Namespace PAISetupProgress -Name Win -MemberDefinition @"
[System.Runtime.InteropServices.DllImport("user32.dll")] public static extern int GetWindowLong(System.IntPtr h, int i);
[System.Runtime.InteropServices.DllImport("user32.dll")] public static extern int SetWindowLong(System.IntPtr h, int i, int v);
"@
  } catch { }

  $script:watch = $null
  try { $script:watch = [Diagnostics.Process]::GetProcessById($WatchPid); $null = $script:watch.Handle } catch { $script:watch = $null }

  $script:reader  = $null
  $script:pending = ''
  $script:to      = ''
  $script:cell    = '새 버전이 있는지 보고 있습니다'
  $script:stage   = -1
  $script:last    = ''
  $script:topic   = ''   # 마지막 한 줄의 주제 — 설치의 항목 줄. 흐름 줄(앞 공백 셋 이상)은 이것을 안 갈고 뒤에 붙는다
  $script:steps   = $StepsDefault
  $script:done    = 0
  $script:hurt    = $false
  $script:rc      = $null
  $script:final   = ''
  $script:closeAt = $null
  $script:finding = $null
  $script:asking  = $false
  $script:askKey  = ''
  $script:askSignIn = $false
  $script:grewAt  = Get-Date

  # 창과 그 칸(제목 · 단계 · 막대 · 마지막 줄 · 링크 셋)을 짓는다
  # 남기는 이름 — `$aAsk` · `$aHide` · `$aLog` · `$bar` · `$dots` · `$f` · `$lCell` · `$lLast` · `$lTitle` · `$Tone`
  function New-ProgressForm {
  $f = [Windows.Markup.XamlReader]::Parse($WindowXaml)
  $lTitle = $f.FindName('Title'); $lCell = $f.FindName('Cell'); $bar = $f.FindName('Bar'); $lLast = $f.FindName('Last')
  $aAsk = $f.FindName('AAsk'); $aLog = $f.FindName('ALog'); $aHide = $f.FindName('AHide'); $dots = $f.FindName('Dots')
  # 색의 진본은 몸통이 창의 꼴에 끼워 준 옷(`theme.xaml`)이다
  $Tone = @{ Ok = 'Teal'; Bad = 'Rust'; Ink = 'Ink'; Sun = 'Sun'; Dim = 'RailEdge'; BadDot = 'RailBad' }
  foreach ($k in @($Tone.Keys)) { $Tone[$k] = $f.FindResource($Tone[$k]) }
  foreach ($s in $Stages) { $e = New-Object Windows.Shapes.Ellipse; $e.Width = 6; $e.Height = 6; $e.Margin = '2,0'; [void]$dots.Children.Add($e) }
  try {
    $frames = [Windows.Media.Imaging.BitmapDecoder]::Create((New-Object Uri $IconPath), 'None', 'OnLoad').Frames
    $f.FindName('Flower').Source = @($frames | Where-Object { $_.PixelWidth -ge 64 } | Sort-Object PixelWidth)[0]
  } catch { }
  $f.Add_SourceInitialized({
    try {
      $h = (New-Object Windows.Interop.WindowInteropHelper $f).Handle
      [void][PAISetupProgress.Win]::SetWindowLong($h, -20, ([PAISetupProgress.Win]::GetWindowLong($h, -20) -bor 0x08000000 -bor 0x00000080))   # WS_EX_NOACTIVATE · WS_EX_TOOLWINDOW
    } catch { }
  })
  # 오른쪽 아래에 붙인다 — 글자 크기가 높이를 바꿔도 자리가 안 넘친다
  $f.Add_SizeChanged({
    $wa = [Windows.SystemParameters]::WorkArea
    $f.Left = $wa.Right - $f.ActualWidth - $Edge; $f.Top = $wa.Bottom - $f.ActualHeight - $Edge
  })
  }
  . New-ProgressForm

  $timer = New-Object Windows.Threading.DispatcherTimer
  $timer.Interval = [TimeSpan]::FromMilliseconds($TickFastMs)
  $timer.Add_Tick({
    try {
      if ($script:final) {
        if ($script:closeAt -and (Get-Date) -ge $script:closeAt) { $timer.Stop(); $f.Close() }
        if ($script:asking -and (Complete-AskFind)) { $timer.Stop() }
        return
      }
      $gone = $true
      try { $gone = (-not $script:watch) -or $script:watch.HasExited } catch { $gone = $true }
      if (Pump) { $script:grewAt = Get-Date; $timer.Interval = [TimeSpan]::FromMilliseconds($TickFastMs) }
      elseif (((Get-Date) - $script:grewAt).TotalSeconds -gt $QuietSec) { $timer.Interval = [TimeSpan]::FromMilliseconds($TickSlowMs) }
      if ($null -ne $script:rc) { Set-Final '' }
      elseif ($gone) {
        # 끝난 뒤에 쓴 줄까지 마저 읽고 가른다.
        [void](Pump)
        if ($script:pending) { Step-Line $script:pending; $script:pending = '' }
        if ($null -ne $script:rc) { Set-Final '' } else { Set-Final '자동 실행이 완료 표시 없이 끝남 — 기록 끝을 확인하세요' }
      }
      Show-State
      if ($script:final) { $timer.Interval = [TimeSpan]::FromMilliseconds($TickFastMs) }
    } catch { }
  })

  $aLog.Add_Click({
    try { Start-Process -FilePath $Log } catch { try { Start-Process -FilePath 'notepad.exe' -ArgumentList ('"' + $Log + '"') } catch { } }
    if ($script:final -eq 'bad') { $f.Close() }
  })
  $aAsk.Add_Click({ try { Open-AskAi $AskScript $script:askKey $Log -SignIn:$script:askSignIn; $f.Close() } catch { $aAsk.Visibility = 'Collapsed' } })
  $aHide.Add_Click({ $f.Close() })
  $f.Add_ContentRendered({ Show-State; $timer.Start() })

  [void](Pump)
  Show-State
  [void]$f.ShowDialog()
} catch { }
try { if ($script:reader) { $script:reader.Dispose() } } catch { }
exit 0
