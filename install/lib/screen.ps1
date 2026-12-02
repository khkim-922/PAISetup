#region 화면 — 진행 · 걸린 시간 · 실패 까닭 · 로그 끝 줄을 찍고, 물음창을 띄운다

# 걸음 하나가 끝난 줄 — `── 글자 — 완료 (N초)` 를 찍고 시계의 눈금(`SwMark`)을 지금으로 옮긴다. 걸음 경계에서만 부른다.
function Write-Elapsed([string]$Text) {
  $now = [int]$Sw.Elapsed.TotalSeconds
  Write-Host ("  ── $Text — 완료 (" + ($now - $script:SwMark) + "초)") -ForegroundColor DarkGray
  $script:SwMark = $now
}

# ── 걸음 **안**의 한 구간 — 걸음 경계를 안 옮긴다 ─────────────────────────────────
# 받는 것 — 이름 · 시작 누적 초(`Get-Took`). `· 이름 — N초` 한 줄을 찍기만 하고 `SwMark` 는 안 건드린다.
# ⚠ **걸음 안에서는 `Write-Elapsed` 를 부르지 않는다** — 저쪽은 `SwMark` 를 옮기므로 그 걸음의 값이 이미 센 구간만큼 깎이고,
#   걸음별 합이 총계와 맞는다는 보증(`$Sw` 곁말)이 조용히 깨진다.
# 구간은 걸음의 부분집합이라 합이 걸음과 안 맞는 것이 정상이다 — 남는 몫이 곧 아직 안 가른 몫이다.
function Write-Took([string]$Text, [int]$From) {
  Write-Host ("    · $Text — " + ([int]$Sw.Elapsed.TotalSeconds - $From) + "초") -ForegroundColor DarkGray
}

# 지금 누적 초 — `Write-Took` 에 넘길 시작 값을 집는다. 부르는 쪽이 이름 있는 변수에 받아
# 둬야 구간이 어디서 시작했는지가 코드에 남는다.
function Get-Took { [int]$Sw.Elapsed.TotalSeconds }

# ── 물음창 — **묻는 자리가 둘이라 띄우기는 한 자리가 든다** ──────────────────────
# 받는 것 — 제목 · 본문. 예/아니요 창을 띄우고 「예」면 `$true` 를 낸다. 「누를 사람이 있나」는 부르는 쪽이 잰다.
# ⚠ **임자 없는 물음창은 뒤로 숨는다** — 안 보이는 창을 아무도 안 눌러 설치가 영영 안 끝난다(확인창이 VS Code 뒤에 숨는다).
#   작업표시줄에 안 남는 1px 창을 먼저 활성화해 메시지박스를 앞으로 가져온다.
function Show-AskDialog([string]$Title, [string]$Message) {
  Add-Type -AssemblyName System.Windows.Forms
  $owner = New-Object Windows.Forms.Form
  $owner.ShowInTaskbar = $false
  $owner.StartPosition = 'Manual'
  $owner.Size = New-Object Drawing.Size(1, 1)
  $work = [Windows.Forms.Screen]::PrimaryScreen.WorkingArea
  $owner.Location = New-Object Drawing.Point(
    ($work.Left + [int]($work.Width / 2)),
    ($work.Top  + [int]($work.Height / 2)))
  $owner.Opacity = 0
  $owner.TopMost = $true
  try {
    $owner.Show()
    $owner.Activate()
    $owner.BringToFront()
    return ([Windows.Forms.MessageBox]::Show(
      $owner, $Message, $Title, 'YesNo', 'Warning') -eq 'Yes')
  } finally { $owner.Dispose() }
}

# 실패 사유 한 줄 — 오류 레코드를 받아 `갈래 : 글`(160자까지)을 낸다. 까닭을 대는 자리라 읽히게 잘라 준다.
#   가로채는 프록시는 오류를 HTML 페이지 통째로, 줄바꿈 없이 주기도 한다 — 그대로 찍으면 표시가 줄을 먹고 정작 아는 것
#   (`504 Gateway Time-out`)이 묻힌다. 그래서 표시를 걷고 · 빈칸을 접고 · 길이를 문다.
#   갈래 이름(`WebException` · `UnauthorizedAccessException`)이 「망이냐 권한이냐」를 가르므로 앞에 붙인다.
function Say-Why($ErrorRecord) {
  $e = $null
  try { $e = $ErrorRecord.Exception } catch { }
  $t = ''
  if ($e) { $t = [string]$e.Message }
  if (-not $t) { return '(이유 없음)' }
  $t = $t -replace '<[^>]*>', ' '                 # 표시를 걷는다
  $t = ($t -replace '\s+', ' ').Trim()            # 줄바꿈·연속 빈칸을 하나로 접는다
  if ($t.Length -gt 160) { $t = $t.Substring(0, 160).TrimEnd() + '…' }
  if (-not $t) { $t = '(글자 없는 사유)' }
  $kind = ''
  if ($e) { $kind = $e.GetType().Name }
  if ($kind) { return "$kind : $t" }
  return $t
}

# 로그 파일의 끝 줄(빈 줄 빼고 `$Lines` 줄까지)을 들여 찍는다. 비면 비었다고 말한다 — 부르는 자리마다 바로 앞줄이 「뱉은 끝
#   줄」을 약속하므로, 조용히 끝나면 화면이 잘린 것처럼 읽힌다. 「글자 없이 졌다」는 명령이 아예 못 떴다는 단서다.
function Show-Log([string]$LogPath, [int]$Lines = 8) {
  $t = @()
  if (Test-Path -LiteralPath $LogPath) {
    $t = @(Get-Content -LiteralPath $LogPath -Tail $Lines -ErrorAction SilentlyContinue |
           Where-Object { $_ -and $_.Trim() })
  }
  if ($t.Count) { $t | ForEach-Object { Write-Host "      $($_ -replace $UrlCredential, '***@')" } }
  else { Write-Host '      (출력 없음 — 명령이 아무것도 출력하지 않고 실패함)' }
}

# 바깥 명령의 줄 가운데 화면에 올리는 것 — **경보 줄만**(허락 목록). 이 설치기 · 형제 훅의 경보 머리(`❌` · `✗` · `! `)와 도구들이
#   오류에 붙이는 머리(`error` · `fatal` · `npm ERR!` · `Traceback`)다. 대소문자를 가린다 — `warning` · 상투 문구(winget 의 라이선스 ·
#   해시 · 「설치 성공」, npm 의 `warn`)는 경보가 아니다.
$ChildLineAlarm = '^\s*(❌|✗|! )|^\s*(error|ERROR|Error|fatal|FATAL)\b|^\s*npm (ERR!|error)|^Traceback '
# 색 · 창 제목을 바꾸는 이스케이프(CSI · OSC) — 화면에 글자로 남지 않게 걷는다.
$ChildLineEscape = '\x1b\[[0-9;?]*[A-Za-z]|\x1b\][^\x07\x1b]*(\x07|\x1b\\)'
# 주소에 박힌 자격(`https://사람:토큰@`) — 자식이 낸 글을 화면 · 기록에 옮기는 자리(`Show-ChildLine` · `Show-Log` · `Add-RunDetail`)가
#   `***@` 로 가린다. git 은 받기가 지면 그 주소를 그대로 찍는다.
$UrlCredential = '(?<=://)[^/@\s]+@'

# 바깥 명령이 낸 한 줄을 받는 기본 손 — 자식 줄이 화면에 닿는 문은 이것 하나다(러너 둘이 `$OnLine` 없이 불렸을 때 · 훅 몸통에 넘긴
#   판까지). **화면에는 `$ChildLineAlarm` 에 걸린 줄만 올린다** — 흔한 설치기처럼 화면은 항목 · 결과 · 경보를 들고, 원문은 세부 기록
#   (`Add-RunDetail`)이 다 든다. 진 부름의 끝 줄은 부르는 자리가 `Show-Log` 로 편다. 사람에게 보일 이정표가 따로 있는 도구는 제 번역 손
#   (`Show-ExtProgress` · `Show-ToolHomesLine` · `Show-BrowserMcpLine`)을 `$OnLine` 으로 넘긴다. 백그라운드 부름은 거둘 때 받은 글을 이
#   손에 넘긴다(`Complete-BackRun`).
#   · `\r` 로 덮어쓴 줄은 끝 판만 보고, 이스케이프를 걷는다
#   · 올리는 줄은 6칸 들여 빨강으로 찍는다
# ⚠ **6칸 들여쓰기를 걷지 않는다** — 설치 창 · 자동 실행 진행 창이 앞 공백 셋 이상인 줄을 흐름 줄로 읽어 상태 글의 주제를 안 갈고,
#   머리줄은 `^\[n/N\]` 로 읽는다(자식이 `[1/4] …` 를 찍어도 막대가 안 뛴다).
function Show-ChildLine([string]$Line) {
  $s = @("$Line" -split "`r" | ForEach-Object { (($_ -replace $ChildLineEscape, '') -replace $UrlCredential, '***@').TrimEnd() } | Where-Object { $_.Trim() })
  if (-not $s.Count -or $s[-1] -cnotmatch $ChildLineAlarm) { return }
  Write-Host "      $($s[-1].Trim())" -ForegroundColor Red
}

# 하는 중인 일 한 줄 — `이름 — 동작 … (곁말)`. 동작은 `$BusyVerbs` 의 열쇠이고, 표에 없으면 던진다.
function Say-Busy([string]$What, [string]$Do, [string[]]$Notes = @()) {
  if (-not $BusyVerbs.Contains($Do)) { throw "Say-Busy — 모르는 동작: $Do" }
  $n = @($Notes | Where-Object { $_ })
  $tail = if ($n.Count) { ' (' + ($n -join ' · ') + ')' } else { '' }
  Write-Host ('  {0} — {1} …{2}' -f $What, $BusyVerbs[$Do], $tail)
}

# 받으러 나가기 전에 **무엇을 얼마나** 받는지 댄다 — 느린 링크에서 「멎었나 도나」를 가르는
# 것이 이 한 줄이다. 크기를 안 주는 자리도 있어 그때는 이름만 댄다.
function Say-Get([string]$What, $Asset) {
  $mb = 0
  try { $mb = [double]$Asset.size / 1MB } catch { }
  $size = if ($mb -gt 0) { '{0:N1} MB' -f $mb } else { '' }
  Say-Busy $What 'fetch' @($Asset.name, $size)
}

# ── 걸음의 머리줄과 마침 줄 — 위 `$Steps` 표에서 짓는다 ─────────────────────────────────
# `Get-StepTitle` 은 열쇠를 받아 `[번호/분모] 이름` 을 내고, 표에 없는 열쇠는 던진다. 번호와 분모는 이번 실행이 도는 걸음(`$StepsOn`)
#   안에서 센다 — 「바꾸기」 묶음은 [1/3] 부터 [3/3] 까지 막대를 채운다. 안 도는 걸음은 이름만 낸다(머리줄 꼴에 안 걸린다).
#   `Enter-Step` 은 빈 줄 하나 뒤에 그 줄을 찍고, `Exit-Step` 은 같은 글자로 걸린 초 한 줄을 찍는다(`Write-Elapsed`).
# ⚠ **머리줄의 꼴을 바꾸지 않는다** — 화면 껍데기가 그 줄을 `^\[(\d+)/(\d+)\]\s*(.*)$` 로 읽어 막대를 밀고 셋째 묶음을
#   걸음 이름으로 쓴다. 꼴이 어긋나면 설치는 멀쩡히 돌고 막대만 멈춘다. 로그온 자동 실행의 진행 창(`$AutoRunProgress`)도 이
#   줄과 마침 줄(`Write-Elapsed`) · 멎음 줄(`Write-StepFault`)을 기록에서 같은 꼴로 읽는다.
function Get-StepTitle([string]$Key) {
  $row = @($Steps | Where-Object { $_.Key -ceq $Key })
  if (-not $row.Count) { throw "걸음 표에 없는 열쇠 — $Key" }
  $on = @(Get-StepsOn)
  $at = [array]::IndexOf([string[]]$on, $Key)
  if ($at -lt 0) { return $row[0].Title }
  return ('[{0}/{1}] {2}' -f ($at + 1), $on.Count, $row[0].Title)
}

# 이번 실행이 도는 걸음 열쇠들 — `$StepsOn` 이고, 그것이 없는 자리(이 파일의 함수만 떼어 싣는 자리)는 표의 걸음 전부다.
function Get-StepsOn {
  if ($script:StepsOn) { return $script:StepsOn }
  return @($Steps | ForEach-Object { $_.Key })
}

# 이 실행이 그 걸음을 도나 — 받는 것: 걸음 열쇠들. 다 돌 때만 참이다. 흐름의 걸음 문과 끝 검증의 칸 문이 묻는다 — 칸이 읽는 값을 지은
#   걸음이 안 돌았으면 그 칸은 빈 값을 재 거짓 [X] 를 내거나 조용히 빠진다.
function Test-StepOn([string[]]$Keys) {
  $on = @(Get-StepsOn)
  foreach ($k in $Keys) { if ($on -notcontains $k) { return $false } }
  return $true
}

function Enter-Step([string]$Key) {
  $script:StepNow = $Key
  Write-Host ''
  Write-Host (Get-StepTitle $Key) -ForegroundColor Cyan
}

function Exit-Step([string]$Key) {
  Write-Elapsed (Get-StepTitle $Key)
  $script:StepNow = ''
}

# ── 칸 경계 — **한 칸 안의 던짐은 그 칸에서 끝난다** (PAISetup #49 ④) ─────────────────────────────────
# 몸통은 전역 `Stop` 아래 돈다. 경계가 없으면 칸 안의 쓰기 하나가 던질 때(사람이 읽기 전용으로 둔 파일 · 다른 프로세스가 공유 없이 쥔
#   파일 · 파일 이름이 선 폴더 자리) 그 뒤 걸음 · 마무리 · 끝 검증이 다 빠지고 몸통이 1 로 죽는다 — 자동 실행만 도는 PC 는 원인이 남는
#   동안 회차마다 같은 자리에서 멎는다. 그래서 흐름의 칸마다 `try` 하나가 그 칸의 몸을 두르고, 받은 던짐을 이 손이 그 칸의 빨간 줄과
#   `$Fails` 한 줄로 낸다. 다음 칸은 그대로 돈다. 칸은 열 걸음(`Enter-Step` 바로 뒤부터 `Exit-Step` 바로 앞까지 — 걸린 초 줄은 진 걸음도
#   찍는다)과 「마무리」 · 「검증」이다. 「준비」는 안 두른다 — 거기서 지면 뒤 칸이 설 바탕이 없다.
# ⚠ **경계는 쓰기마다가 아니라 칸마다다** — 쓰기마다 두르면 새로 붙는 쓰기가 또 빠진다. 제 꼴로 받는 손(`Write-FileSafely` · 칸 안의
#   `catch`)은 그대로 두고, 경계는 거기서 못 받은 것만 받는다. 흐름에 칸을 더하면 경계도 함께 짓는다.
# ⚠ 진 칸의 나머지는 안 돈다 — 그 칸이 반쯤 지은 값을 뒤 칸이 읽는다. 앞 걸음이 지은 값으로 걷거나 심는 걸음은 몸의 첫 문장에서
#   그 걸음이 끝났나 묻고(`Assert-StepsDone`), 멎었으면 통째로 안 한다 — 반쪽 값은 「없다」로 읽혀 걷기가 되고, 빠진 거름 목록은 걸러야
#   할 것을 민다. 장부는 걸음마다 디스크에서 다시 읽고 자리를 쓴 뒤에만 써서(`Read-RunLedger` · `Save-PlantLedger`) 진 걸음의 장부 줄은
#   안 남는다.
# 받는 것 — 받은 오류 기록 · 칸 열쇠(안 주면 지금 걸음 — `Enter-Step` 이 둔다). 줄에 던진 자리(파일:줄)를 단다 — 다음 회차도 같은
#   자리에서 지면 로그가 그 자리를 댄다. ⚠ **이 손은 안 던진다** — 경계의 `catch` 안이라 여기서 던지면 몸통이 그대로 죽는다.
function Write-StepFault($Err, [string]$Key = $script:StepNow) {
  $title = $Key
  try { $title = Get-StepTitle $Key } catch { }
  $at = ''
  try {
    $ii = $Err.InvocationInfo
    if ($ii -and $ii.ScriptName) { $at = '{0}:{1}' -f (Split-Path -Leaf $ii.ScriptName), $ii.ScriptLineNumber }
  } catch { }
  $where = if ($at) { " ($at)" } else { '' }
  Write-Host "  ! $title — 중단됨: $(Say-Why $Err)$where · 이 단계의 나머지는 건너뛰고 다음 단계로 넘어갑니다" -ForegroundColor Red
  $script:Fails.Add("$title (중단됨$(if ($at) { " · $at" }))")
  $script:StepFaults[$Key] = $at
}

# 앞 걸음이 끝났나 — 받는 것: 걸음 열쇠들. 그 가운데 도중에 멎은 것이 있으면 던져, 부른 걸음의 경계가 그 걸음을 빨간 줄 · `$Fails` 로
#   끝내게 한다(아무것도 안 하고). 부르는 자리는 앞 걸음이 지은 값(자리 · 심은 값 · 안 밀 이름 목록)으로 걷거나 심는 걸음의 첫 문장이다.
#   이번 실행에 안 드는 걸음(「바꾸기」 묶음 밖)도 던진다 — 그 걸음이 지을 값은 빈 채라 멎은 것과 같다. 묶음 표가 기대는 걸음을 빠뜨린 것이다.
function Assert-StepsDone([string[]]$Keys) {
  foreach ($k in $Keys) {
    if ($script:StepsOn -and $script:StepsOn -notcontains $k) {
      throw "앞 단계 「$((Get-StepTitle $k))」이 이번 실행에 들지 않아 이 단계를 건너뜀 — 그 단계가 만드는 값 없이 설정하거나 제거하지 않음 (설치 전체를 다시 실행하세요)"
    }
    if ($script:StepFaults -and $script:StepFaults.Contains($k)) {
      $t = $k
      try { $t = Get-StepTitle $k } catch { }
      throw "앞 단계 「$t」이 도중에 중단되어 이 단계를 건너뜀 — 앞 단계가 일부만 만든 값으로 설정하거나 제거하지 않음 (다음 설치에서 다시 진행)"
    }
  }
}

#endregion 화면
