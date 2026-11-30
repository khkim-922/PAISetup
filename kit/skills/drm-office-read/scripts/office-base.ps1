<#
    drm-office-read 의 바탕 — 확장자 표 · 읽기 전용 열기 · 앱 띄우기 · 끝내기와 Job · 머리 바이트 · 문서함 문 · 번호 고름 · 글 밖 셈을 든다.
    실으면 곁의 값 파일 handler.json 에서 확장자 표를, answer.json 에서 답의 꼴을 읽고(못 읽거나 비면 던진다) Job · 창 C# 형을 한 번
    짓는 것 말고는 아무것도 안 돈다.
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

# ── 답의 꼴 — 곁의 값 파일 answer.json 의 네 값(못 읽거나 빠지면 던진다) ────────────────────────
$answerShape = Get-Content -LiteralPath $ANSWER_FILE -Raw -Encoding UTF8 -ErrorAction Stop | ConvertFrom-Json
$UNREADABLE_HEAD, $DATA_EXT, $SCAN_SHOT_NAME, $OUTLINE_HEAD = $answerShape.unreadable_head, $answerShape.data_ext,
    $answerShape.scan_shot_name, $answerShape.outline_head
Remove-Variable answerShape
if (-not ($UNREADABLE_HEAD -and $DATA_EXT -and $SCAN_SHOT_NAME -and $OUTLINE_HEAD)) { throw "답의 꼴이 다 안 섰다: $ANSWER_FILE — 스킬 drm-office-read 를 다시 깐다" }

function Get-ExtensionApp {
    <# 경로의 확장자를 여는 앱 이름(Word · Excel · PPT)을 확장자 표에서 찾는다 — 표에 없으면 $null. 셈 #>
    param([string]$LiteralPath)
    return $HANDLER[[System.IO.Path]::GetExtension($LiteralPath).ToLower()]
}

function Test-PdfPath {
    <# 경로의 확장자가 .pdf 인가 — PDF 는 워드가 변환해 연다(안내창 값을 먼저 보고 날글로 읽었나를 본다). 셈 #>
    param([string]$LiteralPath)
    return ([System.IO.Path]::GetExtension($LiteralPath).ToLower() -eq '.pdf')
}

# ── 읽기 전용으로 열기 — 새로 연 것인가를 든 세션을 낸다(office-session.ps1 의 Open-OwnedDocument) ───────────────
# 저장은 하지 않는다 — ReadOnly 를 켜야 원본에 쓰기 잠금이 안 걸리고 DRM 이 수정으로 보지 않는다. 사람이 연 것을 돌려받았으면 닫지도 않는다

function Open-ReadDocument {
    <# 문서 열기(Open-OwnedDocument)를 부르고, 앱이 그 파일을 못 열었으면 예외에 표지($OPEN_FAILED_KEY)를 달아 다시 던진다 — 부르는 쪽이
       「앱이 파일을 못 열었다」와 「연 뒤에 진 것」(없는 시트 · 범위 밖 쪽)을 가른다. 오피스 문서 #>
    param([string]$Kind, $Collection, [scriptblock]$Open)
    try { return (Open-OwnedDocument -Kind $Kind -Collection $Collection -Open $Open) }
    catch { $_.Exception.Data[$OPEN_FAILED_KEY] = $true; throw }
}

function Test-OpenFailed($ErrorRecord) {
    <# 그 실패가 앱이 파일을 못 연 것인가(Open-ReadDocument 의 표지). 셈 #>
    return [bool]($ErrorRecord.Exception.Data -and $ErrorRecord.Exception.Data.Contains($OPEN_FAILED_KEY))
}

function Open-ReadOnlyWord {
    <# 워드 문서(PDF 포함)를 읽기 전용으로 연다 — 경로 · ConfirmConversions=$false · ReadOnly=$true, -OffRecent 면 AddToRecentFiles=$false
       까지. 워드 문서 #>
    param($App, [string]$LiteralPath, [bool]$OffRecent = $false)
    $open = if ($OffRecent) { { $App.Documents.Open($LiteralPath, $false, $true, $false) } } else { { $App.Documents.Open($LiteralPath, $false, $true) } }
    return (Open-ReadDocument -Kind 'Word' -Collection $App.Documents -Open $open)
}

function Open-ReadOnlyBook {
    <# 통합문서를 읽기 전용으로 연다 — 경로 · UpdateLinks=0 · ReadOnly=$true. 엑셀 #>
    param($App, [string]$LiteralPath)
    return (Open-ReadDocument -Kind 'Excel' -Collection $App.Workbooks -Open { $App.Workbooks.Open($LiteralPath, 0, $true) })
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
        $h = [DrmRead.Job]::OpenProcess(0x0101, $false, $id)        # PROCESS_TERMINATE | PROCESS_SET_QUOTA
        if ($h -eq [IntPtr]::Zero -or -not [DrmRead.Job]::AssignProcessToJobObject($Job, $h)) {
            Write-Warning "띄운 오피스(PID $id)를 Job 에 못 넣었다 — 끊기면 남을 수 있다"
        }
        if ($h -ne [IntPtr]::Zero) { [void][DrmRead.Job]::CloseHandle($h) }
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
            $a = New-Object -ComObject Word.Application
            $a.Visible = $false
            $a.DisplayAlerts = 0          # wdAlertsNone — 변환 대화창이 뜨면 무인 실행이 멈춘다
            try { $a.AutomationSecurity = $MSO_AUTOMATION_FORCE_DISABLE } catch { }
        }
        'Excel' {
            $a = New-Object -ComObject Excel.Application
            $a.Visible = $false
            $a.DisplayAlerts = $false
            try { $a.AutomationSecurity = $MSO_AUTOMATION_FORCE_DISABLE } catch { }
        }
        'PPT' {
            # ⚠ 파워포인트는 Visible=$false 를 거부하고 하나만 뜬다(그 앱만 그렇다) — 떠 있었으면 그 앱에 붙는다.
            $a = New-Object -ComObject PowerPoint.Application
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

function Close-OfficeApps {
    <# 판이 쓴 앱들을 끝낸다 — 프로세스를 강제로 끝내는 줄은 여기뿐이다. 부르기 전에 이 판이 연 문서를 닫는다(Close-OwnedDocument).
       받는 것 — -AppByName(앱 이름 → 앱 개체 · $null 은 건너뛴다) · -SpawnedPids · -Job(없으면 Zero) · -PptWasRunning. 내는 것은 없고,
       부른 뒤 앱 개체와 -Job 은 못 쓴다. 차례(Quit → 남은 제 프로세스 끝내기 → Job 닫기)와 까닭은 references/DESIGN.md 「끝내는 판정」.
       ⚠ 고급 함수여야 한다 — 단순 함수는 못 묶인 인자를 말없이 버려, 앱을 하나도 안 받은 판의 Job 이 사람의 문서째 끝낸다 #>
    [CmdletBinding()]
    param([hashtable]$AppByName = @{}, [hashtable]$SpawnedPids = @{}, [IntPtr]$Job = [IntPtr]::Zero, [bool]$PptWasRunning = $false)
    $quitOf = @{}                          # 앱 이름 → Quit 했나. 거짓이면 문서가 남아(또는 못 세어) 살려 둔 것
    foreach ($kind in @($AppByName.Keys)) {
        if ($null -eq $AppByName[$kind]) { continue }
        $quitOf[$kind] = [bool](Exit-OfficeApp -App $AppByName[$kind] -Kind $kind -WasRunning (($kind -eq 'PPT') -and $PptWasRunning))
    }
    [GC]::Collect()
    [GC]::WaitForPendingFinalizers()

    $quitPids = @{}                        # Quit 한 앱의, 이 판이 띄운 PID → 프로세스 이름
    foreach ($entry in @($SpawnedPids.GetEnumerator())) {
        if ($quitOf[[string]$entry.Value]) { $quitPids[[int]$entry.Key] = $PROCESS_OF[[string]$entry.Value] }
    }
    # 그 PID 가 아직 그 앱인가 — 끝난 PID 를 다른 프로세스가 물려받았으면 이름이 다르다
    $alive = {
        @($quitPids.Keys | Where-Object {
            $left = Get-Process -Id $_ -ErrorAction SilentlyContinue
            $left -and $left.ProcessName -eq $quitPids[$_]
        })
    }
    $watch = [Diagnostics.Stopwatch]::StartNew()
    while (@(& $alive).Count -gt 0 -and $watch.ElapsedMilliseconds -lt $OFFICE_EXIT_WAIT_MS) {
        Start-Sleep -Milliseconds $OFFICE_EXIT_POLL_MS
    }
    foreach ($id in @(& $alive)) { Stop-Process -Id $id -Force -ErrorAction SilentlyContinue }

    if ($Job -ne [IntPtr]::Zero) {
        $keptAlive = $false                # Quit 을 안 한 앱의 프로세스가 살아 있나 — 앱을 못 받은 판(인자가 빈 판)도 여기 걸려 안 끝낸다
        foreach ($entry in @($SpawnedPids.GetEnumerator())) {
            if ($quitOf[[string]$entry.Value]) { continue }
            $left = Get-Process -Id ([int]$entry.Key) -ErrorAction SilentlyContinue
            if ($left -and $left.ProcessName -eq $PROCESS_OF[[string]$entry.Value]) { $keptAlive = $true }
        }
        if ($keptAlive -and -not (Set-OfficeJobKill -Job $Job -On $false)) {
            Write-Warning 'Job 의 끝내기 규칙을 못 껐다 — 살려 둔 앱이 이 프로세스와 함께 끝날 수 있다'
        }
        [void][DrmRead.Job]::CloseHandle($Job)
    }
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
    # 문서함 에이전트가 받은 파일을 두는 자리 — company-ecm 손의 agent_docs_root 와 같은 차례(환경변수 → 값 파일)로 읽는다. 값 파일을 못
    # 읽으면 $null(거르지 않는다) — 값 파일은 이 스킬과 함께 깔리므로 깨진 설치에서만 그렇다
    $fromEnv = "$([Environment]::GetEnvironmentVariable($ECM_DOCS_ROOT_ENV))".Trim()
    if ($fromEnv) { return $fromEnv }
    try {
        $value = "$((Get-Content -LiteralPath $ECM_PLACES -Raw -Encoding UTF8 -ErrorAction Stop | ConvertFrom-Json).$ECM_PLACES_KEY)".Trim()
    } catch { return $null }
    if ($value) { return $value }
    return $null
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

# ── 글 밖에 있는 것을 센다 ────────────────────────────────────────────────
# 「글로 담기지 않는 것이 몇 개 있나」를 문서 자신에게 묻는다 — 0 이면 그림이 필요 없다(글자 수로 못 가르는 까닭은 references/DESIGN.md).
# 못 묻는 항목은 0 으로 둔다 — 판의 차이로 없는 속성이 있다. 열쇠는 영어(머리말의 계약)다
function Add-Count {
    param([hashtable]$Into, [string]$Key, [scriptblock]$Get)
    try {
        $v = [int](& $Get)
        if ($v -gt 0) { $Into[$Key] = [int]$Into[$Key] + $v }
    } catch { }
}

function Measure-WordVisual {
    <# 워드 문서의 글 밖 — -Bounds(고른 쪽들의 자리 @{ Start; End })를 주면 그 쪽들의 것만 센다: 표는 그 쪽에서 시작하는 것(그림 뜨기의 표와
       같은 셈), 나머지는 그 쪽의 범위에 든 것 #>
    param($Doc, $Bounds = @())
    $c = @{}
    # ⚠ 빈 열을 if 식으로 넘기면 $null 이 오고 @($null) 은 한 칸이다 — 빈 칸을 걸러야 「안 골랐다」가 선다
    $Bounds = @($Bounds | Where-Object { $_ })
    if (-not $Bounds.Count) {
        Add-Count $c 'tables'   { $Doc.Tables.Count }
        Add-Count $c 'images'   { $Doc.InlineShapes.Count }
        Add-Count $c 'shapes'   { $Doc.Shapes.Count }
        Add-Count $c 'formulas' { $Doc.OMaths.Count }
        Add-Count $c 'fields'   { $Doc.Fields.Count }
        return $c
    }
    foreach ($bound in $Bounds) {
        $range = $Doc.Range($bound.Start, $bound.End)
        Add-Count $c 'tables'   { @($range.Tables | Where-Object { [int]$_.Range.Start -ge $bound.Start }).Count }
        Add-Count $c 'images'   { $range.InlineShapes.Count }
        Add-Count $c 'shapes'   { $range.ShapeRange.Count }
        Add-Count $c 'formulas' { $range.OMaths.Count }
        Add-Count $c 'fields'   { $range.Fields.Count }
    }
    return $c
}

function Test-ExcelSheetHidden {
    <# 시트의 보이기 값이 「보임」이 아닌가 — 숨김 · 아주 숨김이면 참, 못 물으면 거짓. 조회(시트) #>
    param($Sheet)
    try { return ([int]$Sheet.Visible -ne $XL_SHEET_VISIBLE) } catch { return $false }
}

function Measure-ExcelVisual {
    <# 엑셀 통합문서의 글 밖 — -Sheets(고른 시트 이름)를 주면 그 시트들의 것만 센다(범위 고름이면 그 범위의 시트) #>
    param($Book, [string[]]$Sheets = @())
    $c = @{}
    foreach ($sheet in $Book.Sheets) {
        if (-not (Test-Picked -Picked $Sheets -Item ([string]$sheet.Name))) { continue }
        $charts = 0; $pictures = 0; $shapes = 0
        try { $charts = [int]$sheet.ChartObjects().Count } catch { }
        try { $pictures = [int]$sheet.Pictures().Count } catch { }
        try { $shapes = [int]$sheet.Shapes.Count } catch { }
        # Shapes 는 차트 · 그림까지 든다 — 빼지 않으면 한 차트가 「차트」와 「도형」으로 두 번 선다
        Add-Count $c 'shapes' { $shapes - $charts - $pictures }
        Add-Count $c 'charts' { $charts }
        Add-Count $c 'images' { $pictures }
    }
    Add-Count $c 'charts' { @($Book.Charts | Where-Object { Test-Picked -Picked $Sheets -Item ([string]$_.Name) }).Count }   # 시트째 차트 — 위 고리가 안 센다
    return $c
}

function Get-PptLeafShapes {
    <# 도형 모음을 묶음(msoGroup 6 · 묶음이 든 개체 틀 14) 안까지 편 낱 도형의 열 — 안 펴면 묶음 안 글과 그림이 빠진다. 깊이 상한을
       넘는 묶음은 도형 하나로 센다. 빌린 규격 — sejuone-cloud/pgpt-one-click-connect `office-com-read/scripts/read-office.ps1` 의
       `Write-PPTShape`(2ef0ddb3f65c). 손으로 따라간다 #>
    param($Shapes, [int]$Depth = 0)
    foreach ($shape in $Shapes) {
        $isGroup = $false
        try {
            $isGroup = ($shape.Type -eq $MSO_GROUP)
            if (-not $isGroup -and $shape.Type -eq $MSO_PLACEHOLDER) { $isGroup = ([int]$shape.PlaceholderFormat.ContainedType -eq $MSO_GROUP) }
        } catch { }
        if ($isGroup -and $Depth -lt $PPT_GROUP_DEPTH_MAX) {
            $items = $null
            try { $items = $shape.GroupItems } catch { }
            if ($items) { Get-PptLeafShapes -Shapes $items -Depth ($Depth + 1); continue }
        }
        $shape
    }
}

function Measure-PptVisual {
    <# 장마다 글 없는 낱 도형을 센다 — 글이 든 도형과 표는 글자 추출이 이미 담았다. 그림과 도형을 안 가르고 images 하나에 센다.
       $ChartsLeft 는 읽은 장에서 값을 못 꺼낸 차트 수다 — 차트는 읽으며 값을 꺼냈으니(Read-WithPPT) 여기서 다시 묻지 않는다.
       -Slides(고른 장 번호)를 주면 그 장들의 것만 센다 #>
    param($Pres, [int]$ChartsLeft = 0, [int[]]$Slides = @())
    $c = @{}
    if ($ChartsLeft) { $c['charts'] = $ChartsLeft }
    foreach ($slide in $Pres.Slides) {
        if (-not (Test-Picked -Picked $Slides -Item ([int]$slide.SlideIndex))) { continue }
        foreach ($shape in (Get-PptLeafShapes -Shapes $slide.Shapes)) {
            try {
                if ($shape.HasTable -ne 0) { continue }
                if ($shape.HasTextFrame -and $shape.TextFrame.HasText) { continue }
                if ($shape.HasChart -ne 0) { continue }   # 차트의 셈은 $ChartsLeft 가 든다
            } catch { }
            $c['images'] = [int]$c['images'] + 1
        }
    }
    return $c
}
