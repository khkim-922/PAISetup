<#
    drm-office-read 의 바탕 — 확장자 표 · 읽기 전용 열기와 여는 실패의 갈래 · 앱 띄우기 · 멈춤 지킴 · 끝내기와 Job · 머리 바이트 · 문서함 문 ·
    번호 고름 · 글 밖 셈 · 클립보드 한 판 · 값 격자의 JSON 고리를 든다.
    실으면 곁의 값 파일 handler.json 에서 확장자 표를, answer.json 에서 답의 꼴을 읽고(못 읽거나 비면 던진다) Job · 창 C# 형을 한 번
    짓는 것 말고는 아무것도 안 돈다 — 클립보드 · JSON 고리의 C# 형은 처음 부를 때 짓는다.
    싣개 office-read.ps1 이 값 자리 다음에 싣는다.
#>

# ── 띄운 앱은 이 프로세스에 묶는다 ───────────────────────────────────────
# 오피스는 COM 서버라 이 프로세스의 자식이 아니다 — 끊긴 판에도 숨은 앱이 안 남게 띄운 PID 를 Job(KILL_ON_JOB_CLOSE)에 넣는다.
# 한 프로세스에 두 번 실려도 선다 — 같은 이름의 형을 두 번 더하면 Add-Type 이 진다
if (-not ('DrmRead.Job' -as [type])) {
    Add-Type -Namespace DrmRead -Name Job -MemberDefinition @'
[DllImport("kernel32.dll", SetLastError = true)] public static extern IntPtr CreateJobObject(IntPtr attrs, string name);
[DllImport("kernel32.dll", SetLastError = true)] public static extern bool SetInformationJobObject(IntPtr job, int infoClass, IntPtr info, uint size);
[DllImport("kernel32.dll", SetLastError = true)] public static extern bool AssignProcessToJobObject(IntPtr job, IntPtr process);
[DllImport("kernel32.dll", SetLastError = true)] public static extern IntPtr OpenProcess(uint access, bool inherit, int pid);
[DllImport("kernel32.dll", SetLastError = true)] public static extern bool CloseHandle(IntPtr handle);
const uint TerminateAndSetQuota = 0x0101;   // PROCESS_TERMINATE | PROCESS_SET_QUOTA — Job 에 넣는 데 드는 권한
// 프로세스 하나를 Job 에 넣는다 — 못 열거나 못 넣으면 거짓. 띄운 앱과 멈춤 지킴의 변환 엔진이 함께 쓴다
public static bool Enroll(IntPtr job, int pid) {
    IntPtr h = OpenProcess(TerminateAndSetQuota, false, pid);
    if (h == IntPtr.Zero) return false;
    try { return AssignProcessToJobObject(job, h); } finally { CloseHandle(h); }
}
'@
}
if (-not ('DrmRead.Window' -as [type])) {
    Add-Type -Namespace DrmRead -Name Window -MemberDefinition @'
[DllImport("user32.dll")] public static extern uint GetWindowThreadProcessId(IntPtr window, out uint processId);
'@
}

# ── 확장자 표 — 곁의 값 파일 handler.json 의 handler 를 해시로 싣는다 ────────────────────────
# 못 읽거나 표가 비면 싣는 자리에서 던진다 — 빈 표로 서서 모든 파일을 「못 읽는 꼴」로 세는 것보다 깨진 설치를 바로 드러낸다
$HANDLER = @{}
$handlerTable = (Get-Content -LiteralPath $HANDLER_FILE -Raw -Encoding UTF8 -ErrorAction Stop | ConvertFrom-Json).$HANDLER_KEY
if ($handlerTable) {
    foreach ($pair in $handlerTable.PSObject.Properties) { $HANDLER[$pair.Name] = [string]$pair.Value }
}
Remove-Variable handlerTable
if ($HANDLER.Count -eq 0) { throw "확장자 표가 없다: $HANDLER_FILE 의 $HANDLER_KEY — 스킬 drm-office-read 를 다시 깐다" }

# ── 답의 꼴 — 곁의 값 파일 answer.json 의 값(못 읽거나 빠지면 던진다) ────────────────────────
$answerShape = Get-Content -LiteralPath $ANSWER_FILE -Raw -Encoding UTF8 -ErrorAction Stop | ConvertFrom-Json
$UNREADABLE_HEAD, $SCAN_SHOT_NAME, $OUTLINE_HEAD = $answerShape.unreadable_head, $answerShape.scan_shot_name, $answerShape.outline_head
# 읽을 글 파일의 확장자(.md 다 — Fasoo 는 .txt · .csv 는 감싸고 .md · .json 은 평문으로 둔다) · 남긴 파일에서 머리와 글자를 가르는 줄 ·
# 워드 쪽 고름의 평문 꼬리 — 문서함 손이 같은 값으로 -OutDir 의 글 · 곁 파일을 고르고 제 남긴 글을 짓는다
$KEPT_TEXT_EXT, $KEPT_SPLIT, $PLAIN_PAGE_TAG = $answerShape.text_ext, $answerShape.kept_split, $answerShape.plain_page_tag
# 남긴 글의 꼴의 판 — 남긴 파일 둘째 줄 끝에 「 · 꼴 N」 으로 적고, 읽는 꼴의 글은 이 판이 아니면 낡은 것으로 다시 읽는다(Test-StaleText).
# 읽을 글의 꼴이 바뀌면 answer.json 에서 올린다 — 문서함 손도 같은 값으로 제 남긴 글의 낡음을 가른다
$KEPT_TEXT_FORMAT = [int]$answerShape.text_format
if ($KEPT_TEXT_FORMAT -lt 1) { throw "답의 꼴에 text_format 이 없다: $ANSWER_FILE — 스킬 drm-office-read 를 다시 깐다" }
$KEPT_FORMAT_TAIL = " · 꼴 $KEPT_TEXT_FORMAT"          # 남긴 파일 둘째 줄의 끝 — 쓰는 쪽(Write-KeptFile)과 읽는 쪽(Test-StaleText)이 같은 글자를 쓴다
# 앱 → 벗긴 평문 파일의 확장자 — 문서함 손이 같은 값으로 -OutDir 의 곁 파일을 고른다
$PLAIN_EXT = @{}
if ($answerShape.plain_ext) { foreach ($pair in $answerShape.plain_ext.PSObject.Properties) { $PLAIN_EXT[$pair.Name] = [string]$pair.Value } }
Remove-Variable answerShape
if (-not ($UNREADABLE_HEAD -and $SCAN_SHOT_NAME -and $OUTLINE_HEAD -and $PLAIN_EXT.Count -and $KEPT_TEXT_EXT -and $KEPT_SPLIT -and $PLAIN_PAGE_TAG)) { throw "답의 꼴이 다 안 섰다: $ANSWER_FILE — 스킬 drm-office-read 를 다시 깐다" }

function Get-ExtensionApp {
    <# 경로의 확장자를 여는 앱 이름(Word · Excel · PPT)을 확장자 표에서 찾는다 — 표에 없으면 $null. 셈 #>
    param([string]$LiteralPath)
    return $HANDLER[[System.IO.Path]::GetExtension($LiteralPath).ToLower()]
}

function Test-PdfPath {
    <# 경로의 확장자가 .pdf 인가 — PDF 는 워드가 변환해 연다(안내창 값을 먼저 본다). 셈 #>
    param([string]$LiteralPath)
    return ([System.IO.Path]::GetExtension($LiteralPath).ToLower() -eq '.pdf')
}

# ── 열기 — 새로 연 것인가를 든 세션을 낸다(office-session.ps1 의 Open-OwnedDocument). 읽는 입구는 읽기 전용(입히는 손의 쓰기 열기는 change_doc.ps1) ─────
# 저장은 하지 않는다 — ReadOnly 를 켜야 원본에 쓰기 잠금이 안 걸리고 DRM 이 수정으로 보지 않는다. 사람이 연 것을 돌려받았으면 닫지도 않는다

function Open-ReadDocument {
    <# 문서 열기(Open-OwnedDocument)를 부르고, 앱이 그 파일을 못 열었으면 예외에 표지($OPEN_FAILED_KEY)를 달아 다시 던진다 — 부르는 쪽이
       「앱이 파일을 못 열었다」와 「연 뒤에 진 것」(없는 시트 · 범위 밖 쪽)을 가른다. 오피스 문서 #>
    param([string]$Kind, $Collection, [scriptblock]$Open)
    try { return (Open-OwnedDocument -Kind $Kind -Collection $Collection -Open $Open) }
    catch { $_.Exception.Data[$OPEN_FAILED_KEY] = $true; throw }
}

function Get-OpenFailure($ErrorRecord) {
    <# 읽다 진 실패 하나를 갈래 낱말 하나로 — Stalled(멈춤 지킴이 끊었다 · $STALL_KEY 표지) · AppGone(표지 없이 COM 이 끊긴 꼴 —
       $RPC_GONE_HRESULTS · 앱이 열다 끝났다) · Unopened(앱이 파일을 못 열었다 · $OPEN_FAILED_KEY 표지) · Other. 형 있는 표지와 HResult 로
       가르고 오류 글은 안 본다 — 끊긴 앱의 RPC 오류는 열기 중에 나면 「못 열었다」 표지도 달고 와 그 앞에서 가른다. 셈 #>
    $exception = $ErrorRecord.Exception
    $marks = $exception.Data
    if ($marks -and $marks.Contains($STALL_KEY)) { return 'Stalled' }
    if (Test-RpcGone $exception) { return 'AppGone' }
    if ($marks -and $marks.Contains($OPEN_FAILED_KEY)) { return 'Unopened' }
    return 'Other'
}

function Test-RpcGone($Exception) {
    <# 그 예외(감싼 안쪽까지)가 앱이 끝나 COM 이 끊긴 꼴($RPC_GONE_HRESULTS)인가. 셈 #>
    for ($e = $Exception; $e; $e = $e.InnerException) { if ($RPC_GONE_HRESULTS -contains $e.HResult) { return $true } }
    return $false
}

function Assert-WordDocument($Document) {
    <# 워드가 연 것이 문서인가 — 워드는 못 알아본 파일(감긴 봉투 · 변환 못 한 PDF)을 오류 없이 글자 파일로 주워 담는다. 워드가 제가 무엇으로
       읽었나 적어 두는 SaveFormat 이 글자 파일 꼴($WD_TEXTISH_FORMATS)이면 「못 열었다」 표지($OPEN_FAILED_KEY)를 달아 던진다 — 성공으로
       세면 봉투의 바이트가 글 · 평문 파일로 나간다. 못 읽으면 문서로 본다(던지지 않는다) #>
    $format = $null
    try { $format = [int]$Document.SaveFormat } catch { return }
    if ($WD_TEXTISH_FORMATS -contains $format) {
        $failure = [System.InvalidOperationException]::new("워드가 문서로 못 열고 글자 파일로 주워 담았다(SaveFormat $format) — 성공으로 세지 않는다")
        $failure.Data[$OPEN_FAILED_KEY] = $true
        throw $failure
    }
}

function Open-ReadOnlyWord {
    <# 워드 문서(PDF 포함)를 읽기 전용으로 연다 — 경로 · ConfirmConversions=$false · ReadOnly=$true, -OffRecent 면 AddToRecentFiles=$false
       까지. 워드가 문서로 못 열고 글자 파일로 주워 담았으면(Assert-WordDocument) 제가 연 그것을 닫고 「못 열었다」 표지로 던진다 —
       워드를 읽기로 여는 길(읽을 글 · 구조 한 장 · 벗기기 · 쪽 그림)이 다 여기를 지난다. 워드 문서 #>
    param($App, [string]$LiteralPath, [bool]$OffRecent = $false)
    $open = if ($OffRecent) { { $App.Documents.Open($LiteralPath, $false, $true, $false) } } else { { $App.Documents.Open($LiteralPath, $false, $true) } }
    $session = Open-ReadDocument -Kind 'Word' -Collection $App.Documents -Open $open
    try { Assert-WordDocument $session.Document }
    catch { Close-OwnedDocument $session; throw }
    return $session
}

function Open-ReadOnlyBook {
    <# 통합문서를 읽기 전용으로 연다 — 경로 · UpdateLinks=0 · ReadOnly=$true. 엑셀 #>
    param($App, [string]$LiteralPath)
    return (Open-ReadDocument -Kind 'Excel' -Collection $App.Workbooks -Open { $App.Workbooks.Open($LiteralPath, $XL_NO_LINK_UPDATE, $true) })
}

function Open-ReadOnlyDeck {
    <# 덱을 읽기 전용으로 연다 — 경로 · ReadOnly=$true · Untitled=$false · WithWindow(쇼를 띄울 때만 창과 함께). 파워포인트 #>
    param($App, [string]$LiteralPath, [bool]$WithWindow = $false)
    return (Open-ReadDocument -Kind 'PPT' -Collection $App.Presentations -Open { $App.Presentations.Open($LiteralPath, $true, $false, $WithWindow) })
}

function New-OfficeJob {
    <# 끝내기 규칙을 켠 Job 손잡이를 낸다 — 못 만들면 Zero 를 내고 알린다(그때는 PID 로만 쫓는다) #>
    [CmdletBinding()]
    param()
    $job = [DrmRead.Job]::CreateJobObject([IntPtr]::Zero, $null)
    if ($job -eq [IntPtr]::Zero) { Write-Warning $JOB_CREATE_FAILED; return $job }
    if (-not (Set-OfficeJobKill -Job $job -On $true)) { Write-Warning $JOB_KILL_FAILED }
    return $job
}

function Set-OfficeJobKill {
    <# Job 의 끝내기 규칙을 켜거나($On) 끈다 — 끈 뒤 손잡이를 닫으면 묶인 앱은 산다 #>
    param([IntPtr]$Job, [bool]$On)
    if ($Job -eq [IntPtr]::Zero) { return $false }
    # JOBOBJECT_EXTENDED_LIMIT_INFORMATION — LimitFlags 는 x64 · x86 모두 16 바이트 자리, 구조 크기는 포인터 크기가 가른다
    $size = if ([IntPtr]::Size -eq 8) { 144 } else { 112 }
    $info = [Runtime.InteropServices.Marshal]::AllocHGlobal($size)
    try {
        for ($i = 0; $i -lt $size; $i++) { [Runtime.InteropServices.Marshal]::WriteByte($info, $i, 0) }
        $flags = if ($On) { 0x2000 } else { 0 }                                  # JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE
        [Runtime.InteropServices.Marshal]::WriteInt32($info, 16, $flags)
        return [DrmRead.Job]::SetInformationJobObject($Job, 9, $info, [uint32]$size)   # JobObjectExtendedLimitInformation
    } finally { [Runtime.InteropServices.Marshal]::FreeHGlobal($info) }
}

function Join-OfficeJob {
    <# 띄운 PID 들을 Job 에 넣는다 — 못 넣은 것은 알린다 #>
    [CmdletBinding()]
    param([IntPtr]$Job, [int[]]$Pids)
    if ($Job -eq [IntPtr]::Zero) { return }
    foreach ($id in $Pids) {
        if (-not [DrmRead.Job]::Enroll($Job, $id)) { Write-Warning "띄운 오피스(PID $id)를 Job 에 못 넣었다 — 끊기면 남을 수 있다" }
    }
}

function Read-HeadBytes {
    <# 파일 머리 $Count 바이트. 오피스가 열어 쥔 파일도 읽게 쓰기 · 지우기를 함께 허락해 연다 —
       `ReadAllBytes` 는 그 파일에서 공유 위반으로 진다. #>
    param([string]$LiteralPath, [int]$Count)
    $fs = [System.IO.File]::Open($LiteralPath, 'Open', 'Read', 'ReadWrite, Delete')
    try {
        $buf = New-Object byte[] $Count
        $n = 0
        while ($n -lt $Count) { $r = $fs.Read($buf, $n, $Count - $n); if ($r -le 0) { break }; $n += $r }
        if ($n -lt $Count) { $buf = if ($n -eq 0) { [byte[]]@() } else { $buf[0..($n - 1)] } }
        return ,[byte[]]$buf
    } finally { $fs.Dispose() }
}

function Get-FileHead {
    <# 파일 머리 8바이트를 눈으로 읽을 꼴로. DRM 이 감쌌으면 `. DRMONE` 처럼 나온다. #>
    param([string]$LiteralPath)
    $bytes = Read-HeadBytes $LiteralPath 8
    $n = $bytes.Length
    if ($n -eq 0) { return '(빈 파일)' }
    -join ($bytes[0..($n - 1)] | ForEach-Object {
        if ($_ -ge 32 -and $_ -lt 127) { [char]$_ } else { '.' }
    })
}

function Test-PlainFormat {
    <# 감기지 않은 원래 형식인가. 감겼으면 $false — 그때만 이 부품이 값을 낸다. #>
    param([string]$LiteralPath)
    $bytes = Read-HeadBytes $LiteralPath 4
    if ($bytes.Length -lt 4) { return $false }
    $sig = -join ($bytes[0..3] | ForEach-Object { [char]$_ })
    return ($sig -eq '%PDF' -or $sig.StartsWith('PK') -or $sig.StartsWith('{\rt') -or
            ($bytes[0] -eq 0xD0 -and $bytes[1] -eq 0xCF))   # 옛 오피스 OLE
}

function Get-OfficeAppPid {
    <# 앱 개체 뒤의 프로세스 PID — 그 앱의 창 손잡이에게 묻는다. 못 물으면 0 이다(워드는 문서 창이 열리기 전에 창 손잡이를 안 준다) #>
    param($App, [string]$AppName)
    $handle = 0
    try {
        switch ($AppName) {
            'Word'  { $handle = [long]$App.ActiveWindow.Hwnd }
            'Excel' { $handle = [long]$App.Hwnd }
            'PPT'   { $handle = [long]$App.HWND }
        }
    } catch { return 0 }
    if (-not $handle) { return 0 }
    $owner = [uint32]0
    [void][DrmRead.Window]::GetWindowThreadProcessId([IntPtr]$handle, [ref]$owner)
    return [int]$owner
}

function Get-OfficePids {
    <# 그 앱 이름의 오피스 프로세스 번호들. 조회(프로세스) #>
    param([string]$AppName)
    Get-Process -Name $PROCESS_OF[$AppName] -ErrorAction SilentlyContinue | Select-Object -ExpandProperty Id
}

function Start-OfficeComApp {
    <# 앱 하나를 COM 으로 띄워 낸다 — 워드 · 엑셀은 숨기고 경고창 · 매크로를 끈다. 오피스 프로세스 #>
    param([string]$AppName)
    switch ($AppName) {
        'Word' {
            $a = New-Object -ComObject $OFFICE_COM_NAME['Word']
            $a.Visible = $false
            $a.DisplayAlerts = 0          # wdAlertsNone — 변환 대화창이 뜨면 무인 실행이 멈춘다
            try { $a.AutomationSecurity = $MSO_AUTOMATION_FORCE_DISABLE } catch { }
        }
        'Excel' {
            $a = New-Object -ComObject $OFFICE_COM_NAME['Excel']
            $a.Visible = $false
            $a.DisplayAlerts = $false
            try { $a.AutomationSecurity = $MSO_AUTOMATION_FORCE_DISABLE } catch { }
        }
        'PPT' {
            # ⚠ 파워포인트는 Visible=$false 를 거부하고 하나만 뜬다(그 앱만 그렇다) — 떠 있었으면 그 앱에 붙는다.
            $a = New-Object -ComObject $OFFICE_COM_NAME['PPT']
            # 매크로 끔은 여기 안 건다 — 붙은 자리가 사람의 앱이면 건 값이 그 앱에 남는다
        }
    }
    return $a
}

function Select-SpawnedPids {
    <# 띄우기 앞뒤의 프로세스 번호와 앱 개체 뒤의 번호로 이 판이 띄운 번호를 가린다. 셈.
       내는 것: @{ Pids; Unsure } — 뒤 번호를 물었으면 새 번호 가운데 그것, 못 물었으면 새 번호가 하나일 때만 그것. 못 물었는데 새 번호가
       여럿이면 띄우는 사이 사람이 연 앱이 섞였다는 뜻이라 아무것도 안 고르고 Unsure 가 참이다 #>
    param([int[]]$Before = @(), [int[]]$After = @(), [int]$AppPid)
    $new = @($After | Where-Object { $Before -notcontains $_ })
    if ($AppPid) { return @{ Pids = @($new | Where-Object { $_ -eq $AppPid }); Unsure = $false } }
    if ($new.Count -gt 1) { return @{ Pids = @(); Unsure = $true } }
    return @{ Pids = $new; Unsure = $false }
}

function Test-PptWasRunning {
    <# 붙은 파워포인트가 띄우기 전부터 있던 프로세스인가. 셈 — 뒤 번호를 물었으면 그것이 앞 번호에 있나, 못 물었으면 앞 번호가 있었나.
       프로세스 이름만 세지 않는 까닭 — Quit 뒤에도 남은 껍데기 프로세스가 있으면 새로 띄운 앱까지 「사람의 것」으로 읽혀 안 꺼진다 #>
    param([int[]]$Before = @(), [int]$AppPid)
    if ($AppPid) { return ($Before -contains $AppPid) }
    return ($Before.Count -gt 0)
}

function New-OfficeApp {
    <# 앱 하나를 띄워 돌려주는 걸음을 엮는다(부르는 쪽이 재사용한다) — 앞 번호 → 띄우기 → 뒤 번호 → 이 판의 번호 가리기 → (파워포인트면
       원래 떠 있었나) → 번호 적기 · Job 넣기. 이 판이 띄운 프로세스만 $SpawnedPids(PID → 앱 이름)에 더하고 Job 에 넣는다 — 못 가린
       프로세스는 안 넣는다(넣으면 사람의 문서가 함께 끝난다 · 가르는 법은 references/DESIGN.md).
       파워포인트가 원래 떠 있었나는 부르는 쪽 스크립트 범위의 $PptWasRunning 에 둔다 — 끝에서 Close-OfficeApps 에 넘겨 그 앱을 안 끈다 #>
    [CmdletBinding()]
    param([string]$AppName, [ref]$SpawnedPids, [IntPtr]$Job)
    $beforePids = @(Get-OfficePids -AppName $AppName)
    $a = Start-OfficeComApp -AppName $AppName
    $afterPids = @(Get-OfficePids -AppName $AppName)
    $appPid = Get-OfficeAppPid -App $a -AppName $AppName
    $spawned = Select-SpawnedPids -Before $beforePids -After $afterPids -AppPid $appPid
    if ($spawned.Unsure) { Write-Warning ($OFFICE_SPAWN_UNSURE -f $AppName) }
    if ($AppName -eq 'PPT') { $script:PptWasRunning = Test-PptWasRunning -Before $beforePids -AppPid $appPid }
    foreach ($id in $spawned.Pids) { $SpawnedPids.Value[$id] = $AppName }
    if ($spawned.Pids.Count -gt 0) { Join-OfficeJob -Job $Job -Pids $spawned.Pids }
    return $a
}

function Get-SpawnedPid {
    <# 이 판이 띄운 그 앱의 살아 있는 PID — $SpawnedPids(PID → 앱 이름)에서 그 앱 것으로 아직 그 앱인 것 하나, 없으면 0(못 가렸거나 사람의
       앱에 붙었다 · 끊겨 끝났다). 조회(프로세스) #>
    param([hashtable]$SpawnedPids, [string]$AppName)
    foreach ($entry in @($SpawnedPids.GetEnumerator())) {
        if ([string]$entry.Value -eq $AppName -and (Test-SpawnedAlive -Id ([int]$entry.Key) -AppName $AppName)) { return [int]$entry.Key }
    }
    return 0
}

function Test-SpawnedAlive {
    <# 이 판이 띄운 그 PID 가 아직 그 앱인가 — 끝난 PID 를 다른 프로세스가 물려받았으면 이름이 다르다. 조회(프로세스) #>
    param([int]$Id, [string]$AppName)
    $left = Get-Process -Id $Id -ErrorAction SilentlyContinue
    return [bool]($left -and $left.ProcessName -eq $PROCESS_OF[$AppName])
}

function Test-AppAnswers($App) {
    <# 앱 개체가 아직 살아 있나 — 멈춤 지킴이 끊었거나 스스로 끝난 앱은 부름마다 COM 이 끊긴 꼴($RPC_GONE_HRESULTS)로 진다. 그 밖의 오류(창을
       띄워 바쁜 앱의 거절 따위)는 산 것으로 본다 — 죽은 것으로 읽어 새로 띄우면 바쁜 옛 앱이 끝내기 밖에 숨은 채 남는다. 조회(앱) #>
    try { [void]$App.Name; return $true }
    catch { return -not (Test-RpcGone $_.Exception) }
}

function Clear-GoneSpawnedPids {
    <# $SpawnedPids(PID → 앱 이름)에서 끝난 프로세스를 걷는다 — 끊긴 앱을 새로 띄우기 전에 부른다. 끝난 PID 는 OS 가 남에게 다시 주므로,
       남겨 두면 멈춤 지킴 · 끝내기가 그 번호를 물려받은 사람의 앱을 이 판의 것으로 읽는다. 조회(프로세스) · 표를 고친다 #>
    param([hashtable]$SpawnedPids)
    foreach ($entry in @($SpawnedPids.GetEnumerator())) {
        if (-not (Test-SpawnedAlive -Id ([int]$entry.Key) -AppName ([string]$entry.Value))) { $SpawnedPids.Remove($entry.Key) }
    }
}

function Step-StallWindow {
    <# 멈춤 판정 — CPU 표본 하나를 받아 창을 옮기고 끊을 때인가를 낸다. 받는 것 — -Window(창 상태 · 처음은 빈 표 · 이 함수만 고친다) ·
       -CpuMs(지켜보는 CPU 시간의 합 · 누적 ms) · -AtMs(그 표본의 시각 · 한 시계의 ms) · -StallMs(창) · -MinCpuMs(문턱). 내는 것 — 끊을
       때면 참. 첫 표본과, 창을 연 표본보다 CPU 가 -MinCpuMs 만큼 는 표본이 창을 새로 연다 — 나아감을 끊기보다 먼저 본다. 못 늘고
       -StallMs 가 차면 끊는다. 바깥에 안 닿는다 — 표본을 재고 끊는 것은 감시($STALL_WATCH)의 몫이다 #>
    param([hashtable]$Window, [double]$CpuMs, [long]$AtMs, [int]$StallMs, [int]$MinCpuMs)
    if (-not $Window.ContainsKey('Base') -or ($CpuMs - $Window.Base) -ge $MinCpuMs) {
        $Window.Base = $CpuMs
        $Window.Since = $AtMs
        return $false
    }
    return (($AtMs - $Window.Since) -ge $StallMs)
}

# 멈춤 지킴의 감시 — 같은 프로세스의 런스페이스가 돈다. 이 판이 띄운 앱 · 그 판에 새로 뜬 PDF 변환 엔진 · 부르는 스레드의 CPU 시간을 더해
# 주기마다 멈춤 판정(Step-StallWindow)에 넘기고, 끊을 때면 새 엔진과 앱을 끝내고 $state.Stalled 를 세운다. 새 엔진은 보이는 대로 Job 에
# 넣는다 — COM 이 따로 띄워 저절로 안 들고, 부르는 쪽이 시한으로 이 프로세스를 끊어도 함께 끝나야 그 PDF 를 안 쥔 채 남는다. 부르는 스레드를 더하는 까닭 —
# 앱이 쉬는 동안 이쪽이 받은 값을 짓는 것도 나아가는 것이다(COM 을 기다리는 스레드는 CPU 가 서 있다)
$STALL_WATCH = @'
param([string]$Decide, $State, [int]$AppPid, [int]$ThreadId, [int[]]$EnginesBefore, [string]$EngineName, [IntPtr]$Job, [int]$StallMs, [int]$MinCpuMs,
      [int]$PollMs)
. ([scriptblock]::Create($Decide))
function Join-NewEngines($Engines, $Joined) {
    # 새로 본 엔진을 Job 에 넣는다 — 한 엔진은 한 번
    foreach ($engine in $Engines) {
        if ($Joined.ContainsKey($engine.Id) -or $Job -eq [IntPtr]::Zero) { continue }
        $Joined[$engine.Id] = $true
        [void][DrmRead.Job]::Enroll($Job, $engine.Id)
    }
}
function Measure-WatchedCpu($App, $Engines) {
    # 앱 · 새 엔진 · 부르는 스레드의 CPU 시간 합(ms)
    $cpu = $App.TotalProcessorTime.TotalMilliseconds
    foreach ($engine in $Engines) { try { $cpu += $engine.TotalProcessorTime.TotalMilliseconds } catch { } }
    try { $cpu += @([Diagnostics.Process]::GetCurrentProcess().Threads | Where-Object { $_.Id -eq $ThreadId })[0].TotalProcessorTime.TotalMilliseconds } catch { }
    return $cpu
}
$joined = @{}
$window = @{}
$clock = [Diagnostics.Stopwatch]::StartNew()
while ($true) {
    $app = Get-Process -Id $AppPid -ErrorAction SilentlyContinue
    if (-not $app) { return }
    $engines = @(Get-Process -Name $EngineName -ErrorAction SilentlyContinue | Where-Object { $EnginesBefore -notcontains $_.Id })
    Join-NewEngines -Engines $engines -Joined $joined
    $cpu = Measure-WatchedCpu -App $app -Engines $engines
    if (Step-StallWindow -Window $window -CpuMs $cpu -AtMs $clock.ElapsedMilliseconds -StallMs $StallMs -MinCpuMs $MinCpuMs) {
        $State.Stalled = $true
        foreach ($engine in $engines) { Stop-Process -Id $engine.Id -Force -ErrorAction SilentlyContinue }
        Stop-Process -Id $AppPid -Force -ErrorAction SilentlyContinue
        return
    }
    Start-Sleep -Milliseconds $PollMs
}
'@

function Invoke-WithStallGuard {
    <# -Body 를 부르는 동안 앱이 나아가나를 지킨다 — 감시(Start-StallWatch)가 $OFFICE_STALL_SEC 동안 CPU 가 안 는 것을 보면 이 판이 띄운
       앱(-AppPid)과 그 판에 새로 뜬 $PDF_ENGINE_PROCESS 를 끝낸다(끊은 뒤 늦게 뜬 엔진은 Stop-LateEngines 가 한 번 더 쓸어 끝낸다). 그러면 본문에서 막혀 있던 COM 부름이 RPC 오류로 돌아오고, 그 실패를
       「멈춰 끊었다」 표지($STALL_KEY)를 단 예외로 바꿔 던진다. 본문이 낸 것을 그대로 낸다.
       -AppPid 가 0 이면(PID 를 못 가렸거나 사람의 앱에 붙었다) 지키지 않고 본문만 부른다 — 남의 앱을 끊지 않는다. 오피스 프로세스 #>
    param([int]$AppPid, [IntPtr]$Job = [IntPtr]::Zero, [scriptblock]$Body)
    if (-not $AppPid) { return (& $Body) }
    $state = [hashtable]::Synchronized(@{ Stalled = $false })
    $enginesBefore = [int[]]@(Get-Process -Name $PDF_ENGINE_PROCESS -ErrorAction SilentlyContinue | ForEach-Object { $_.Id })
    $watch = Start-StallWatch -AppPid $AppPid -Job $Job -State $state -EnginesBefore $enginesBefore
    try { return (& $Body) }
    catch {
        if (-not $state.Stalled) { throw }
        Stop-LateEngines -Before $enginesBefore
        $cut = [System.TimeoutException]::new(($STALL_CUT -f $OFFICE_STALL_SEC))
        $cut.Data[$STALL_KEY] = $true
        throw $cut
    } finally {
        Stop-StallWatch $watch
    }
}

function Start-StallWatch {
    <# 멈춤 감시 런스페이스($STALL_WATCH)를 띄워 그 손잡이를 낸다 — 끊으면 -State.Stalled 를 참으로 둔다. 런스페이스 #>
    param([int]$AppPid, [IntPtr]$Job, [hashtable]$State, [int[]]$EnginesBefore)
    $watch = [powershell]::Create()
    # 런스페이스는 이 파일의 함수를 못 본다 — 멈춤 판정을 그 글째(-Decide) 넘겨 감시가 제 안에 세운다. 검사와 감시가 한 정의를 부른다.
    # ⚠ 판정을 앞 문장(AddStatement)으로 세우지 않는다 — 그러면 감시를 멈출 때 이 프로세스가 말없이 통째로 끝나기도 한다(다음 파일 · 끝 줄이 없다)
    [void]$watch.AddScript($STALL_WATCH).AddParameters(@{
        Decide = "function Step-StallWindow {${function:Step-StallWindow}}"
        State = $State; AppPid = $AppPid; ThreadId = [AppDomain]::GetCurrentThreadId(); EnginesBefore = $EnginesBefore
        EngineName = $PDF_ENGINE_PROCESS; Job = $Job; StallMs = $OFFICE_STALL_SEC * 1000; MinCpuMs = $OFFICE_STALL_MIN_CPU_MS
        PollMs = $OFFICE_STALL_POLL_MS })
    [void]$watch.BeginInvoke()
    return $watch
}

function Stop-LateEngines {
    <# 감시가 끊은 뒤에 뜬 엔진도 끝낸다 — 끊는 때의 표본에 없던 엔진(늦게 뜬 것 · -Before 밖)은 감시가 못 보고, 남으면 그 PDF 를 쥔다. 프로세스 #>
    param([int[]]$Before)
    foreach ($late in @(Get-Process -Name $PDF_ENGINE_PROCESS -ErrorAction SilentlyContinue | Where-Object { $Before -notcontains $_.Id })) {
        Stop-Process -Id $late.Id -Force -ErrorAction SilentlyContinue
        [void]$late.WaitForExit($OFFICE_EXIT_WAIT_MS)
    }
}

function Stop-StallWatch($Watch) {
    <# 감시 런스페이스를 멈추고 놓는다 — 감시가 진 판은 오류 줄로만 알린다(Write-Error 는 부르는 쪽의 'Stop' 아래서 읽기째 던지고, 지킴이 빠진
       것은 읽기의 실패가 아니다). 런스페이스 #>
    # 멈추기 전에 본다 — 멈춘 뒤에는 상태가 감시의 오류를 가릴 수 있다
    $fault = if ($Watch.InvocationStateInfo.State -eq 'Failed') { $Watch.InvocationStateInfo.Reason }
             elseif ($Watch.Streams.Error.Count -gt 0) { $Watch.Streams.Error[0].Exception }
    $Watch.Stop()
    $Watch.Dispose()
    if ($fault) { $Host.UI.WriteErrorLine(($STALL_WATCH_FAILED -f $fault.Message)) }
}

function Close-OfficeApps {
    <# 판이 쓴 앱들을 끝낸다 — 판의 끝에서 남은 프로세스를 강제로 끝내는 자리다(멈춤 지킴은 끊을 때 제 자리에서 끝낸다). 부르기 전에 이 판이
       연 문서를 닫는다(Close-OwnedDocument).
       받는 것 — -AppByName(앱 이름 → 앱 개체 · $null 은 건너뛴다) · -SpawnedPids · -Job(없으면 Zero) · -PptWasRunning. 내는 것은 없고,
       부른 뒤 앱 개체와 -Job 은 못 쓴다. 차례(Quit — Exit-RunApps → 남은 제 프로세스 끝내기 — Stop-QuitSpawned → Job 닫기 — Close-OfficeJob)와 까닭은
       references/DESIGN.md 「끝내는 판정」.
       ⚠ 고급 함수여야 한다 — 단순 함수는 못 묶인 인자를 말없이 버려, 앱을 하나도 안 받은 판의 Job 이 사람의 문서째 끝낸다 #>
    [CmdletBinding()]
    param([hashtable]$AppByName = @{}, [hashtable]$SpawnedPids = @{}, [IntPtr]$Job = [IntPtr]::Zero, [bool]$PptWasRunning = $false)
    $quitOf = Exit-RunApps -AppByName $AppByName -PptWasRunning $PptWasRunning
    Stop-QuitSpawned -QuitOf $quitOf -SpawnedPids $SpawnedPids
    if ($Job -ne [IntPtr]::Zero) { Close-OfficeJob -Job $Job -QuitOf $quitOf -SpawnedPids $SpawnedPids }
}

function Exit-RunApps {
    <# 판이 쓴 앱마다 Exit-OfficeApp(사람의 것이 안 남았으면 Quit)을 부르고 COM 참조를 거둔 뒤 앱 이름 → Quit 했나를 낸다 — 거짓이면 문서가
       남아(또는 못 세어) 살려 둔 것. -AppByName 의 $null 은 건너뛴다. 오피스 프로세스 #>
    param([hashtable]$AppByName, [bool]$PptWasRunning)
    $quitOf = @{}
    foreach ($kind in @($AppByName.Keys)) {
        if ($null -eq $AppByName[$kind]) { continue }
        $quitOf[$kind] = [bool](Exit-OfficeApp -App $AppByName[$kind] -Kind $kind -WasRunning (($kind -eq 'PPT') -and $PptWasRunning))
    }
    [GC]::Collect()
    [GC]::WaitForPendingFinalizers()
    return $quitOf
}

function Stop-QuitSpawned {
    <# Quit 한 앱(-QuitOf 가 참)의, 이 판이 띄운 프로세스가 시한($OFFICE_EXIT_WAIT_MS) 안에 안 끝나면 강제로 끝낸다. 프로세스 #>
    param([hashtable]$QuitOf, [hashtable]$SpawnedPids)
    $quitPids = @{}                        # Quit 한 앱의, 이 판이 띄운 PID → 앱 이름
    foreach ($entry in @($SpawnedPids.GetEnumerator())) {
        if ($QuitOf[[string]$entry.Value]) { $quitPids[[int]$entry.Key] = [string]$entry.Value }
    }
    $alive = { @($quitPids.Keys | Where-Object { Test-SpawnedAlive -Id $_ -AppName $quitPids[$_] }) }
    $watch = [Diagnostics.Stopwatch]::StartNew()
    while (@(& $alive).Count -gt 0 -and $watch.ElapsedMilliseconds -lt $OFFICE_EXIT_WAIT_MS) {
        Start-Sleep -Milliseconds $OFFICE_EXIT_POLL_MS
    }
    foreach ($id in @(& $alive)) { Stop-Process -Id $id -Force -ErrorAction SilentlyContinue }
}

function Close-OfficeJob {
    <# 판의 Job 손잡이를 닫는다 — Quit 을 안 한 앱(-QuitOf 가 거짓)의 프로세스가 살아 있으면 먼저 끝내기 규칙을 끈다(안 끄면 살려 둔 앱이 이
       프로세스와 함께 끝난다). 앱을 못 받은 판(인자가 빈 판)도 그 프로세스가 살아 있어 여기 걸려 안 끝낸다. 프로세스 #>
    param([IntPtr]$Job, [hashtable]$QuitOf, [hashtable]$SpawnedPids)
    $keptAlive = $false                    # Quit 을 안 한 앱의 프로세스가 살아 있나
    foreach ($entry in @($SpawnedPids.GetEnumerator())) {
        if ($QuitOf[[string]$entry.Value]) { continue }
        if (Test-SpawnedAlive -Id ([int]$entry.Key) -AppName ([string]$entry.Value)) { $keptAlive = $true }
    }
    if ($keptAlive -and -not (Set-OfficeJobKill -Job $Job -On $false)) {
        Write-Warning 'Job 의 끝내기 규칙을 못 껐다 — 살려 둔 앱이 이 프로세스와 함께 끝날 수 있다'
    }
    [void][DrmRead.Job]::CloseHandle($Job)
}

# ── 끝 정리 — 앱을 끝낸 뒤 이 판이 연 파일의 흔적을 걷는다 ──────────────────────────────
function Remove-OwnedLockFiles {
    <# 이 판이 연 파일마다 오피스가 죽으며 못 지운 잠금 파일(~$이름)을 걷는다 — 남으면 다음에 그 파일을 열 때 「다른 사람이 쓰는 중」으로
       열린다. 못 지우면 둔다. 파일 #>
    param([string[]]$Paths = @())
    foreach ($target in $Paths) {
        $parentDir = Split-Path -Path $target -Parent
        $fileName = Split-Path -Path $target -Leaf
        $lockFile = Join-Path $parentDir ("~$" + $fileName)
        if (Test-Path -LiteralPath $lockFile) {
            Remove-Item -LiteralPath $lockFile -Force -ErrorAction SilentlyContinue
        }
    }
}

function Close-OfficeRun {
    <# 판의 끝 정리를 엮는다 — 앱 끝내기(Close-OfficeApps) → 이 판이 연 파일의 복구 항목 걷기 → 잠금 파일 걷기. 사람의 복구 자료와
       파일은 둔다. 받는 것은 Close-OfficeApps 의 넷과 -Paths(이 판이 연 파일들)다 #>
    [CmdletBinding()]
    param([hashtable]$AppByName = @{}, [hashtable]$SpawnedPids = @{}, [IntPtr]$Job = [IntPtr]::Zero, [bool]$PptWasRunning = $false,
          [string[]]$Paths = @())
    Close-OfficeApps -AppByName $AppByName -SpawnedPids $SpawnedPids -Job $Job -PptWasRunning $PptWasRunning
    Clear-OwnedRecovery -Paths $Paths
    Remove-OwnedLockFiles -Paths $Paths
}

# ── 번호 고름 — 글자 뽑기의 -Slides · -Pages 와 그림을 뜨는 손 둘(capture_pages.ps1 의 -Pages · capture_slides.ps1 의 -Slides)이
# 같은 꼴(쉼표 · 공백으로 나눈 번호)을 받는다 — 그 꼴의 두 조각(풀기 · 꼴인가)이 여기 나란히 선다 ──────────
function Test-NumberPick([string]$Pages) {
    <# 고름이 비었거나 번호 · 쉼표 · 빈칸만인가 — ConvertTo-NumberList 가 받는 꼴이다. 셈 #>
    return (-not $Pages -or $Pages -match '^[\d,\s]+$')
}

function ConvertTo-NumberList {
    <# 쉼표나 공백으로 나눈 번호 고름 → 정수 열(준 차례 · 겹친 번호는 한 번). 번호가 아닌 낱말이 있으면 그 낱말을 대며 던진다 — 조용히
       버리면 일부만 뜬다. 빈 고름은 빈 열이고 그 뜻과 범위 밖 가름은 부르는 쪽 몫이다. $Name 은 실패 문구에 대는 인자 이름이다 #>
    param([string]$Value, [Parameter(Mandatory = $true)][string]$Name)
    $list = @()
    foreach ($token in ($Value -split '[,\s]+' | Where-Object { $_ })) {
        if ($token -notmatch '^\d+$') {
            throw "-$Name 는 쉼표나 공백으로 나눈 번호만 받는다(예: 1,3,5 — 범위는 번호를 낱낱이 적는다) — 번호가 아닌 낱말: $token"
        }
        $parsed = [int]$token
        if ($list -notcontains $parsed) { $list += $parsed }
    }
    return $list
}

function ConvertTo-RangeList {
    <# 시트 안 범위 고름(/ 로 이은 「시트!A1 주소」)을 고름 열로 푼다 — 마지막 ! 앞이 시트 이름(시트 이름에 ! 가 들 수 있다 · 엑셀 표기의
       작은따옴표 「'시트'!A1」 은 벗긴다), 뒤가 주소다. ! 가 없거나 앞뒤가 빈 고름이면 그 고름을 대며 던진다. 주소가 엑셀이 읽는 꼴인가는
       시트를 연 뒤 엑셀이 가른다. 셈. 내는 것: 고름마다 @{ Sheet; Address; Text } #>
    param([string]$Value)
    foreach ($text in ($Value -split '/' | Where-Object { $_ })) {
        $at = $text.LastIndexOf('!')
        if ($at -lt 1 -or $at -eq $text.Length - 1) { throw ($RANGE_NO_SHEET -f $text) }
        $sheet = $text.Substring(0, $at)
        if ($sheet.Length -ge 2 -and $sheet.StartsWith("'") -and $sheet.EndsWith("'")) { $sheet = $sheet.Substring(1, $sheet.Length - 2).Replace("''", "'") }
        @{ Sheet = $sheet; Address = $text.Substring($at + 1); Text = $text }
    }
}

function Test-Picked {
    <# 고른 것 가운데 하나인가 — 고름이 비면 다 고른 것이다. 셈 #>
    param([object[]]$Picked = @(), $Item)
    return (-not $Picked.Count -or $Picked -contains $Item)
}

function Assert-PickInRange {
    <# 고른 번호가 다 1 ~ 수 안인지 보고, 아니면 범위 밖 번호와 단위 낱말(쪽 · 장)을 넣어 던진다. 셈 #>
    param([int[]]$Picked = @(), [int]$Count, [string]$Unit)
    $outside = @($Picked | Where-Object { $_ -lt 1 -or $_ -gt $Count })
    if ($outside.Count) { throw ($PICK_OUTSIDE -f $Unit, ($outside -join ', '), $Count) }
}

function Get-EcmDocsRoot {
    # 문서함 에이전트가 받은 파일을 두는 자리 — company-ecm 손의 agent_docs_root · DRM 길잡이 훅과 같은 차례(환경변수 → 값 파일)로
    # 읽는다. 환경변수가 없는데 값 파일을 못 읽거나 열쇠가 비면 $ECM_PLACES_BROKEN 으로 던진다 — 받은 파일인지 모르는 판은 문을 닫는다
    $fromEnv = "$([Environment]::GetEnvironmentVariable($ECM_DOCS_ROOT_ENV))".Trim()
    if ($fromEnv) { return $fromEnv }
    try {
        $value = "$((Get-Content -LiteralPath $ECM_PLACES -Raw -Encoding UTF8 -ErrorAction Stop | ConvertFrom-Json).$ECM_PLACES_KEY)".Trim()
        if (-not $value) { throw "열쇠 $ECM_PLACES_KEY 가 비었다" }
    } catch { throw ($ECM_PLACES_BROKEN -f $ECM_PLACES, $_.Exception.Message) }
    return $value
}

function Assert-EcmGateOpen {
    <# 그림을 뜨는 손의 문서함 문 — 받는 자리 밑의 파일을 깃발(-Gated) 없이 주면 「파일 이름 — 거절 말」로 던진다. 앱을 띄우기 전에
       부른다(등급을 모르는 문서함 받은 파일은 안 연다). 글자 뽑기는 던지지 않고 실패 줄로 세므로 이것을 안 쓴다. 셈 #>
    param([string]$LiteralPath, [bool]$Gated)
    if (-not $Gated -and (Test-EcmAgentFile -LiteralPath $LiteralPath -Root (Get-EcmDocsRoot))) {
        throw "$([System.IO.Path]::GetFileName($LiteralPath)) — $ECM_REFUSAL"
    }
}

function Test-EcmAgentFile {
    # 그 경로가 받는 자리($Root — 부르는 쪽이 Get-EcmDocsRoot 로 한 번 읽어 준다) 밑인가. 자리를 모르거나 경로를 못 풀면 거짓
    param([Parameter(Mandatory = $true)][string]$LiteralPath, [string]$Root)
    if (-not $Root) { return $false }
    try {
        $full = [IO.Path]::GetFullPath($LiteralPath)
        $base = [IO.Path]::GetFullPath($Root).TrimEnd([char[]]'\/') + [IO.Path]::DirectorySeparatorChar
    } catch { return $false }
    return $full.StartsWith($base, [StringComparison]::OrdinalIgnoreCase)
}

# ── 읽는 조각들이 함께 쓰는 셈 — 글 밖 세기(strip.ps1 · read-ppt.ps1 의 Measure-*Visual 이 쓰는 Add-Count) · 빈 글 · 숨은 시트 가림 ──
# 「글로 담기지 않는 것이 몇 개 있나」를 문서 자신에게 묻는다 — 0 이면 그림이 필요 없다(글자 수로 못 가르는 까닭은 references/DESIGN.md).
# 못 묻는 항목은 0 으로 둔다 — 판의 차이로 없는 속성이 있다. 열쇠는 영어(머리말의 계약)다
function Add-Count {
    param([hashtable]$Into, [string]$Key, [scriptblock]$Get)
    try {
        $v = [int](& $Get)
        if ($v -gt 0) { $Into[$Key] = [int]$Into[$Key] + $v }
    } catch { }
}

function Test-TextEmpty {
    <# 받은 글에 글자 · 숫자가 하나도 없나(쪽 나눔 · 문단 끝만이면 참) — 스캔본일 수 있다는 표지다. 가르는 일은 사람에게 묻는다. 셈 #>
    param([string]$Text)
    return ($Text -notmatch '[\p{L}\p{N}]')
}

function Test-ExcelSheetHidden {
    <# 시트의 보이기 값이 「보임」이 아닌가 — 숨김 · 아주 숨김이면 참, 못 물으면 거짓. 조회(시트) #>
    param($Sheet)
    try { return ([int]$Sheet.Visible -ne $XL_SHEET_VISIBLE) } catch { return $false }
}

# ── 클립보드 형 — 그림 뜨기(capture_pages.ps1)와 덱 벗기기의 한 판(strip.ps1 의 Invoke-ClipboardPass)이 함께 쓴다 ──────────────────────────────────────
# 클립보드는 PC 에 하나다 — 한 판은 비우고 복사하고 받고 다시 비운다. 프로세스 사이의 차례는 없다: 그 사이 다른 복사가 끼어들면 받는
# 쪽이 제 것인지 가린다(덱 벗기기는 장 수로)

function Initialize-Clipboard {
    <# Win32 클립보드를 직접 여는 C# 형(DrmClipboard)을 짓는다 — 이미 있으면 안 짓는다(한 프로세스에서 여러 번 부르는 쪽이 있다).
       WinForms Clipboard 는 STA 를 요구하고 EMF 를 못 꺼낸다. 형 짓기(이 프로세스 안) #>
    if ('DrmClipboard' -as [type]) { return }
    Add-Type -TypeDefinition @"
using System;
using System.Runtime.InteropServices;
using System.Threading;
public static class DrmClipboard {
    const uint CF_ENHMETAFILE = 14;
    [DllImport("user32.dll")] static extern bool OpenClipboard(IntPtr owner);
    [DllImport("user32.dll")] static extern bool CloseClipboard();
    [DllImport("user32.dll")] static extern bool EmptyClipboard();
    [DllImport("user32.dll")] static extern IntPtr GetClipboardData(uint format);
    [DllImport("gdi32.dll")] static extern uint GetEnhMetaFileBits(IntPtr metafile, uint size, byte[] buffer);
    // 다른 프로세스가 잠깐 쥐고 있을 수 있어 몇 번 다시 연다.
    static bool Open() {
        for (int i = 0; i < 20; i++) { if (OpenClipboard(IntPtr.Zero)) return true; Thread.Sleep(50); }
        return false;
    }
    public static bool Clear() {
        if (!Open()) return false;
        try { return EmptyClipboard(); } finally { CloseClipboard(); }
    }
    public static byte[] EnhMetaFileBits() {
        if (!Open()) return null;
        try {
            IntPtr handle = GetClipboardData(CF_ENHMETAFILE);
            if (handle == IntPtr.Zero) return null;
            uint size = GetEnhMetaFileBits(handle, 0, null);
            if (size == 0) return null;
            byte[] bits = new byte[size];
            GetEnhMetaFileBits(handle, size, bits);
            return bits;
        } finally { CloseClipboard(); }
    }
    [DllImport("user32.dll", CharSet = CharSet.Unicode)] static extern uint RegisterClipboardFormat(string name);
    [DllImport("kernel32.dll")] static extern IntPtr GlobalLock(IntPtr memory);
    [DllImport("kernel32.dll")] static extern bool GlobalUnlock(IntPtr memory);
    [DllImport("kernel32.dll")] static extern UIntPtr GlobalSize(IntPtr memory);
    // 등록 형식 하나의 바이트 그대로 — 덱을 장째 복사한 발표 패키지(pptx) 따위. 없거나 못 풀면 null
    public static byte[] Bytes(string name) {
        if (!Open()) return null;
        try {
            IntPtr memory = GetClipboardData(RegisterClipboardFormat(name));
            if (memory == IntPtr.Zero) return null;
            int size = (int)GlobalSize(memory).ToUInt64();
            IntPtr at = size > 0 ? GlobalLock(memory) : IntPtr.Zero;
            if (at == IntPtr.Zero) return null;
            try {
                byte[] bytes = new byte[size];
                Marshal.Copy(at, bytes, 0, size);
                return bytes;
            } finally { GlobalUnlock(memory); }
        } finally { CloseClipboard(); }
    }
}
"@
}
