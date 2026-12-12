<#
    오피스 씨앗 — 끝내기: 사람의 문서를 세어(Measure-PersonDocuments) 남은 것이 없고 이 판이 띄운 앱만 끄고(Close-OfficeApps), Quit 뒤에
    남은 제 프로세스를 끝내며, 살려 두는 앱에는 띄울 때 건 값을 되돌린다. 함수만 들고 실어도 아무것도 안 돈다.
    ⚠ **빌려 온 자다** — 진본은 claude-config `seeds/office/office-end.ps1`(같은 저장소 · 같은 판)이고,
      고침은 **진본에서 받는다** — 이 사본을 손으로 고치지 않는다.

    ⚠ 진본은 claude-config `seeds/office/office-end.ps1` 한 자리다 — 받는 쪽은 스킬 drm-office-read `scripts/office-end.ps1`(같은 저장소의 빌린
    사본)이다. 씨앗의 규율과 받는 꼴은 `seeds/office/README.md` 가 든다.
#>

# ── 사람의 문서 — 앱을 끌지 가르는 「사람의 문서가 남았나」의 한 자리 ────────────────────────────────────────
# 사람의 문서 = 창이 하나라도 보이는 문서 + 보호된 보기 창. 두 끝이 한 정의에 든다:
#  · 엑셀은 시작 폴더의 개인 매크로 통합 문서(PERSONAL.XLSB 따위)를 창을 숨겨 싣는다 — 사람이 셸로 띄운 엑셀에서 그것까지 세면 사람이 연
#    문서가 다 닫혀도 앱이 영영 안 꺼진다. 그래서 엑셀은 창이 보이는 통합 문서만 센다(워드 · 파워포인트에는 그런 숨은 문서가 없어 모음의 수다)
#  · 보호된 보기(인터넷에서 받은 파일 · 메일 첨부)로 열린 창은 문서 모음에 안 든다 — 세지 않으면 사람이 보던 창이 앱째 사라진다
# 앱을 끄는 손(Exit-OfficeApp · 스킬 company-ecm 의 닫는 손)은 다 이 정의로 센다
# ⚠ 속성 받기가 지면 PowerShell 은 던지지 않고 $null 을 준다(COM 도 같다 — 메서드만 던진다). $null 의 Count 는 0 이라 catch 로만 지키면 못 센
#   모음이 「0 개」로 읽혀 사람의 문서가 남은 앱을 끈다 — 모음 · 창 상태는 받은 값이 $null 인가로 「못 셌다」를 가른다

function Release-ComObject($Object) {
    <# COM 참조 하나를 놓는다 — $null 이거나 이미 놓은 것이면 할 일이 없다(던지지 않는다) #>
    if ($null -ne $Object) { try { [void][Runtime.InteropServices.Marshal]::ReleaseComObject($Object) } catch { } }
}

function Get-OpenDocuments {
    <# 그 앱의 열린 문서 모음(COM 개체 그대로). ⚠ 쉼표로 감싸 모음째 낸다 — 풀려 나가면 문서가 하나 남았을 때 .Count 가
       0 으로 읽혀 사람의 문서가 남은 앱을 끈다 #>
    param($Application, [ValidateSet('Word', 'Excel', 'PPT')][string]$Kind)
    switch ($Kind) {
        'Word'  { return , $Application.Documents }
        'Excel' { return , $Application.Workbooks }
        'PPT'   { return , $Application.Presentations }
    }
}

function Test-PersonDocument($Document, [ValidateSet('Word', 'Excel', 'PPT')][string]$Kind) {
    <# 그 문서가 사람의 문서인가 — 엑셀은 창이 하나라도 보이는 통합 문서, 워드 · 파워포인트는 다. 창을 못 물으면(창 모음 · 보임이 $null ·
       던짐) 사람의 것으로 본다(안전한 쪽). 조회(문서) #>
    if ($Kind -ne 'Excel') { return $true }
    $shown = $false
    try {
        $windows = $Document.Windows
        if ($null -eq $windows) { return $true }
        foreach ($window in $windows) { if ($window.Visible -ne $false) { $shown = $true }; Release-ComObject $window }
    } catch { return $true }
    return $shown
}

function Get-PersonDocumentNames {
    <# 그 앱에 남은 사람의 문서(Test-PersonDocument)와 보호된 보기 창의 이름들 — 앱을 안 끈 까닭을 사람이 알게. 못 물으면 던진다.
       조회(앱) #>
    param($Application, [ValidateSet('Word', 'Excel', 'PPT')][string]$Kind)
    $names = @()
    $documents = Get-OpenDocuments -Application $Application -Kind $Kind
    try {
        foreach ($doc in $documents) {
            if (Test-PersonDocument -Document $doc -Kind $Kind) { $names += [string]$doc.Name }
            Release-ComObject $doc
        }
    } finally { Release-ComObject $documents }
    # 보호된 보기 창의 이름은 창 제목이다 — 엑셀은 파일 이름, 워드는 「이름 (제한된 보기)」를 준다. 그 모음을 못 물으면 못 셌다는 줄을 단다
    $views = $null
    try { $views = $Application.ProtectedViewWindows } catch { }
    if ($null -eq $views) { $names += $PROTECTED_VIEWS_UNSEEN; $views = @() }
    foreach ($window in $views) {
        try { $names += [string]$window.Caption } catch { }
        Release-ComObject $window
    }
    return , $names
}

function Measure-PersonDocuments {
    <# 그 앱에 남은 사람의 문서 수 — 사람의 문서(Test-PersonDocument)와 보호된 보기 창. 못 세면 -1 — 부르는 쪽은 -1 이면 앱을 안 끈다
       (남은 숨은 앱은 정리할 수 있지만 닫힌 사람의 문서는 못 되돌린다). 워드 · 파워포인트는 문서마다 안 묻고 모음의 수를 쓴다. 조회(앱) #>
    param($Application, [ValidateSet('Word', 'Excel', 'PPT')][string]$Kind)
    try {
        $documents = Get-OpenDocuments -Application $Application -Kind $Kind
        if ($null -eq $documents) { return -1 }
        try {
            if ($Kind -ne 'Excel') {
                $count = $documents.Count
                if ($null -eq $count) { return -1 }   # 수를 못 받았다 — 0 으로 읽으면 사람의 문서가 남은 앱을 끈다
            }
            else {
                $count = 0
                foreach ($doc in $documents) { if (Test-PersonDocument -Document $doc -Kind $Kind) { $count++ }; Release-ComObject $doc }
            }
        } finally { Release-ComObject $documents }
        # 창마다 묻지 않고 모음의 수다 — 세기는 이름이 안 든다. 모음을 못 받으면 -1 이다: 0 으로 두면 보호된 보기 창만 남은 앱을 끈다
        $views = $Application.ProtectedViewWindows
        if ($null -eq $views -or $null -eq $views.Count) { return -1 }
        return ([int]$count + [int]$views.Count)
    } catch { return -1 }
}

function Restore-OfficeValues {
    <# 살려 두는 앱에 띄울 때 건 무인 값($OFFICE_QUIET)을 걸기 전의 값(-Restore — 값 이름 → 값)으로 되돌린다. 못 되돌린 값은 넘긴다.
       끌 앱에는 부르지 않는다 — 경고를 되살린 뒤 Quit 하면 묻는 창에 묶일 수 있다. 앱을 고친다 #>
    param($App, [hashtable]$Restore = @{})
    foreach ($name in @($Restore.Keys)) { try { $App.$name = $Restore[$name] } catch { } }
}

function Exit-OfficeApp {
    <# 남은 사람의 문서(Measure-PersonDocuments)가 없고 이 판이 띄운 앱일 때만 끈다 — 붙은 앱(-WasRunning · 띄우기 전부터 있던 사람의 앱)은
       세 앱 모두 안 끈다. 끄지 않았으면 거짓을 돌려준다. 끄지 않는 앱은 띄울 때 건 값을 되돌리고(-Restore), 문서가 남았거나 못 세어 살려 두는
       이 판의 워드 · 엑셀은 보이게 해 둔다 — 숨긴 채 띄운 앱이라 사람의 문서가 그 안에서 숨은 채 남는다. 붙은 앱의 창은 안 건드린다 #>
    param($App, [ValidateSet('Word', 'Excel', 'PPT')][string]$Kind, [bool]$WasRunning = $false, [hashtable]$Restore = @{})
    if ($null -eq $App) { return $false }
    $open = Measure-PersonDocuments -Application $App -Kind $Kind
    # 못 셌으면(-1) 안 끈다 — 남은 숨은 앱은 정리할 수 있지만 닫힌 사람의 문서는 못 되돌린다
    $quit = ($open -eq 0) -and -not $WasRunning
    if ($quit) {
        try { $App.Quit() } catch { }
    } else {
        Restore-OfficeValues -App $App -Restore $Restore
        if (-not $WasRunning -and $open -ne 0 -and $Kind -ne 'PPT') {
            # 숨은 앱에 남은 문서는 사람이 보지도 닫지도 저장하지도 못한다 — 못 센 판(-1)도 문서가 남았을 수 있어 보이게 한다. 파워포인트는
            # 숨기기를 거부해 창이 이미 보인다
            try { if (-not $App.Visible) { $App.Visible = $true } } catch { }
        }
    }
    Release-ComObject $App
    return $quit
}

function Close-OfficeApps {
    <# 판이 쓴 앱들을 끝낸다 — 판의 끝에서 남은 프로세스를 강제로 끝내는 자리다(멈춤 지킴은 끊을 때 제 자리에서 끝낸다). 부르기 전에 이 판이
       연 문서를 닫는다(Close-OwnedDocument).
       받는 것 — -AppByName(앱 이름 → 앱 개체 · $null 은 건너뛴다) · -SpawnedPids(띄움 기록 — 번호와 앱마다의 띄움) · -Job(없으면 Zero) ·
       -PptWasRunning(옛 인자 — 참이면 파워포인트를 붙은 앱으로 본다 · 붙었나는 띄움 기록이 든다). 내는 것은 없고,
       부른 뒤 앱 개체와 -Job 은 못 쓴다. 차례(Quit — Exit-RunApps → 남은 제 프로세스 끝내기 — Stop-QuitSpawned → Job 닫기 — Close-OfficeJob)와 까닭은
       references/DESIGN.md 「끝내는 판정」.
       ⚠ 고급 함수여야 한다 — 단순 함수는 못 묶인 인자를 말없이 버려, 앱을 하나도 안 받은 판의 Job 이 사람의 문서째 끝낸다 #>
    [CmdletBinding()]
    param([hashtable]$AppByName = @{}, [hashtable]$SpawnedPids = @{}, [IntPtr]$Job = [IntPtr]::Zero, [bool]$PptWasRunning = $false)
    $quitOf = Exit-RunApps -AppByName $AppByName -SpawnedPids $SpawnedPids -PptWasRunning $PptWasRunning
    Stop-QuitSpawned -QuitOf $quitOf -SpawnedPids $SpawnedPids
    if ($Job -ne [IntPtr]::Zero) { Close-OfficeJob -Job $Job -QuitOf $quitOf -SpawnedPids $SpawnedPids }
}

function Exit-RunApps {
    <# 판이 쓴 앱마다 Exit-OfficeApp(사람의 것이 안 남았고 이 판이 띄운 앱이면 Quit)을 부르고 COM 참조를 거둔 뒤 앱 이름 → Quit 했나를 낸다 —
       거짓이면 문서가 남았거나(또는 못 세어) 붙은 앱이라 살려 둔 것. 붙었나 · 되돌릴 값은 띄움 기록(Get-AppLaunch)에서 읽는다.
       -AppByName 의 $null 은 건너뛴다. 오피스 프로세스 #>
    param([hashtable]$AppByName, [hashtable]$SpawnedPids = @{}, [bool]$PptWasRunning)
    $quitOf = @{}
    foreach ($kind in @($AppByName.Keys)) {
        if ($null -eq $AppByName[$kind]) { continue }
        $launch = Get-AppLaunch -SpawnedPids $SpawnedPids -AppName $kind
        $attached = [bool]$launch.Attached -or (($kind -eq 'PPT') -and $PptWasRunning)
        $quitOf[$kind] = [bool](Exit-OfficeApp -App $AppByName[$kind] -Kind $kind -WasRunning $attached -Restore $launch.Restore)
    }
    [GC]::Collect()
    [GC]::WaitForPendingFinalizers()
    return $quitOf
}

function Stop-QuitSpawned {
    <# Quit 한 앱(-QuitOf 가 참)의, 이 판이 띄운 프로세스가 시한($OFFICE_EXIT_WAIT_MS) 안에 안 끝나면 강제로 끝낸다. 프로세스 #>
    param([hashtable]$QuitOf, [hashtable]$SpawnedPids)
    $quitPids = @(Get-SpawnedEntries -SpawnedPids $SpawnedPids | Where-Object { $QuitOf[$_.App] })   # Quit 한 앱의, 이 판이 띄운 프로세스
    $alive = { @($quitPids | Where-Object { Test-SpawnedAlive -Id $_.Id -AppName $_.App -Start $_.Start }) }
    $watch = [Diagnostics.Stopwatch]::StartNew()
    while (@(& $alive).Count -gt 0 -and $watch.ElapsedMilliseconds -lt $OFFICE_EXIT_WAIT_MS) {
        Start-Sleep -Milliseconds $OFFICE_EXIT_POLL_MS
    }
    foreach ($left in @(& $alive)) { Stop-Process -Id $left.Id -Force -ErrorAction SilentlyContinue }
}
