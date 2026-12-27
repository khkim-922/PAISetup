<#
    오피스 씨앗 — 앱 하나를 띄워(New-OfficeApp) 이 판이 띄운 프로세스를 가리고 띄움 기록(-SpawnedPids)에 번호 · 시작 시각 · 붙었나 ·
    되돌릴 값을 적는다. 실으면 창 C# 형을 한 번 짓는다(이미 있으면 안 짓는다). Job 은 office-job.ps1, 끝내기는 office-end.ps1 이 든다.
    ⚠ **빌려 온 자다** — 진본은 claude-config `seeds/office/office-launch.ps1`(같은 저장소 · 같은 판)이고,
      고침은 **진본에서 받는다** — 이 사본을 손으로 고치지 않는다.

    ⚠ 진본은 claude-config `seeds/office/office-launch.ps1` 한 자리다 — 받는 쪽은 스킬 drm-office-read `scripts/office-launch.ps1`(같은 저장소의 빌린
    사본)이다. 씨앗의 규율과 받는 꼴은 `seeds/office/README.md` 가 든다.
#>

if (-not ('DrmRead.Window' -as [type])) {
    Add-Type -Namespace DrmRead -Name Window -MemberDefinition @'
[DllImport("user32.dll")] public static extern uint GetWindowThreadProcessId(IntPtr window, out uint processId);
'@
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
    <# 앱 하나를 COM 으로 띄워 낸다 — 값은 안 건다(붙었나를 안 뒤 Set-OfficeLaunch 가 건다). ⚠ 파워포인트는 하나만 떠, 떠 있었으면 그 앱에
       붙는다 — 워드도 떠 있는 워드에 붙을 수 있다. 오피스 프로세스 #>
    param([string]$AppName)
    return (New-Object -ComObject $OFFICE_COM_NAME[$AppName])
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

function Test-AppAttached {
    <# 띄운 앱이 띄우기 전부터 있던 앱에 붙은 것인가(이 판이 안 띄웠다). 셈 — 뒤 번호(-AppPid)를 물었으면 그것이 앞 번호에 있나, 못 물었으면
       새 번호가 하나도 안 늘었나(워드는 문서 창 전에는 번호를 못 묻는다). 프로세스 이름만 세지 않는 까닭 — Quit 뒤에도 남은 껍데기 프로세스가
       있으면 새로 띄운 앱까지 「사람의 것」으로 읽혀 안 꺼진다 #>
    param([int[]]$Before = @(), [int[]]$After = @(), [int]$AppPid)
    if ($AppPid) { return ($Before -contains $AppPid) }
    return (@($After | Where-Object { $Before -notcontains $_ }).Count -eq 0)
}

function Add-SpawnedPid {
    <# 이 판이 띄운 프로세스 하나를 띄움 기록(-SpawnedPids)에 번호 → @{ App; Start } 로 적는다 — 번호는 OS 가 남에게 다시 주고 시작 시각은
       안 다시 준다. 시작 시각을 못 물으면 $null 로 적고, 그 번호는 끝내지도 지키지도 않는다(Test-SpawnedAlive). 조회(프로세스) · 표를 고친다 #>
    param([hashtable]$SpawnedPids, [int]$Id, [string]$AppName)
    $start = $null
    try { $start = (Get-Process -Id $Id -ErrorAction Stop).StartTime } catch { }
    $SpawnedPids[$Id] = @{ App = $AppName; Start = $start }
}

function Get-SpawnedEntries {
    <# 띄움 기록에서 이 판이 띄운 프로세스만 — @{ Id; App; Start } 들. 앱 이름 열쇠(그 앱의 띄움 — Get-AppLaunch)는 건너뛰고, 값이 앱 이름
       글자 하나인 옛 꼴은 시작 시각 없이 읽는다. 셈 #>
    param([hashtable]$SpawnedPids)
    foreach ($entry in @($SpawnedPids.GetEnumerator())) {
        if ($entry.Key -is [string]) { continue }
        $value = $entry.Value
        if ($value -is [hashtable]) { @{ Id = [int]$entry.Key; App = [string]$value.App; Start = $value.Start } }
        else { @{ Id = [int]$entry.Key; App = [string]$value; Start = $null } }
    }
}

function Set-OfficeLaunch {
    <# 띄운 앱 하나에 무인으로 쓸 값($OFFICE_QUIET)을 걸고 그 띄움을 기록(-SpawnedPids 의 앱 이름 열쇠 → @{ Attached; Restore })에 적는다 —
       걸기 전의 값을 읽어 두어 끝에서 앱을 살려 두는 판에 되돌린다(Exit-OfficeApp). 이 판이 띄운 워드 · 엑셀은 숨기고, 붙은 앱(-Attached)은
       창을 안 건드린다 — 사람이 보던 앱이 눈앞에서 사라진다. 파워포인트는 숨기기를 거부한다. 못 읽은 값($null — 속성 받기가 지면 던지지 않고
       $null 이 온다)은 안 되돌리고, 못 건 값은 넘긴다. 앱 · 표를 고친다 #>
    param($App, [string]$AppName, [bool]$Attached, [hashtable]$SpawnedPids)
    $quiet = $OFFICE_QUIET[$AppName]
    $restore = @{}
    foreach ($name in @($quiet.Keys)) {
        $old = $null
        try { $old = $App.$name } catch { }
        if ($null -ne $old) { $restore[$name] = $old }
    }
    if (-not $Attached -and $AppName -ne 'PPT') { try { $App.Visible = $false } catch { } }
    foreach ($name in @($quiet.Keys)) { try { $App.$name = $quiet[$name] } catch { } }
    $SpawnedPids[$AppName] = @{ Attached = $Attached; Restore = $restore }
}

function Get-AppLaunch {
    <# 띄움 기록에서 그 앱의 띄움 — @{ Attached; Restore }. 기록이 없으면(앱을 못 띄운 판 · 손으로 지은 기록) 이 판이 띄운 앱 · 되돌릴 값
       없음이다. 셈 #>
    param([hashtable]$SpawnedPids, [string]$AppName)
    $launch = $SpawnedPids[$AppName]
    if ($launch -is [hashtable]) { return $launch }
    return @{ Attached = $false; Restore = @{} }
}

function Test-DeckMaximized {
    <# 사람이 파워포인트를 최대화해 쓰던가 — 파워포인트가 사용자 설정(AppMaximized)에 적어 둔 창 상태. 뜨는 순간 덮이니 띄우기 앞에 부른다.
       값이 없거나 못 읽으면 거짓이다. 조회(레지스트리) #>
    foreach ($installed in @(Get-ChildItem -LiteralPath $OFFICE_USER_ROOT -ErrorAction SilentlyContinue)) {
        $key = Join-Path $installed.PSPath 'PowerPoint\Options'
        if ((Get-ItemProperty -LiteralPath $key -Name AppMaximized -ErrorAction SilentlyContinue).AppMaximized -eq 1) { return $true }
    }
    return $false
}

function New-OfficeApp {
    <# 앱 하나를 띄워 돌려주는 걸음을 엮는다(부르는 쪽이 재사용한다) — 앞 번호 → 띄우기 → 뒤 번호 → 이 판의 번호 가리기 → 번호 적기 · Job
       넣기 → 붙었나 가리기 → 값 걸기와 띄움 적기(Set-OfficeLaunch) → 파워포인트의 최대화
       돌려주기. 이 판이 띄운 프로세스만 -SpawnedPids 에 번호 → @{ App; Start }(Add-SpawnedPid)로 더하고 Job 에 넣는다 — 못 가린 프로세스는 안 넣는다(넣으면 사람의 문서가 함께 끝난다 · 가르는 법은
       references/DESIGN.md). 붙었나 · 되돌릴 값은 같은 기록의 앱 이름 열쇠에 둔다 — 끝에서 Close-OfficeApps 가 붙은 앱을 안 끄고 값을
       되돌린다. 부르는 쪽 범위에는 아무것도 안 쓴다. 값 걸기가 Job 넣기 뒤인 까닭 — 거는 사이 지더라도 띄운 앱이 Job 밖에 안 남는다 #>
    [CmdletBinding()]
    param([string]$AppName, [ref]$SpawnedPids, [IntPtr]$Job)
    $beforePids = @(Get-OfficePids -AppName $AppName)
    $maximized = ($AppName -eq 'PPT') -and (Test-DeckMaximized)
    $a = Start-OfficeComApp -AppName $AppName
    $afterPids = @(Get-OfficePids -AppName $AppName)
    $appPid = Get-OfficeAppPid -App $a -AppName $AppName
    $spawned = Select-SpawnedPids -Before $beforePids -After $afterPids -AppPid $appPid
    if ($spawned.Unsure) { Write-Warning ($OFFICE_SPAWN_UNSURE -f $AppName) }
    foreach ($id in $spawned.Pids) { Add-SpawnedPid -SpawnedPids $SpawnedPids.Value -Id $id -AppName $AppName }
    if ($Job -ne [IntPtr]::Zero -and $spawned.Pids.Count -gt 0) { Join-OfficeJob -Job $Job -Pids $spawned.Pids }   # Job 없이(Zero) 부르는 쪽은 office-job.ps1 을 안 싣는다 — office-end 의 Close-OfficeJob 과 같은 막기
    $attached = Test-AppAttached -Before $beforePids -After $afterPids -AppPid $appPid
    Set-OfficeLaunch -App $a -AppName $AppName -Attached $attached -SpawnedPids $SpawnedPids.Value
    # 창 없이 뜬 파워포인트는 「보통 창」을 사람의 설정에 적는다 — 최대화를 돌려줘 다음에 여는 사람의 창이 작게 뜨지 않게 한다(창은 안 보이는 채다).
    # ⚠ 레지스트리를 직접 되쓰지 않는다 — 패키지 앱(Claude 데스크톱) 안에서 쓴 값은 그 앱의 사본에만 남는다
    if ($maximized -and -not $attached) { try { $a.WindowState = 3 } catch { } }   # ppWindowMaximized
    return $a
}

function Get-SpawnedPid {
    <# 이 판이 띄운 그 앱의 살아 있는 PID — 띄움 기록에서 그 앱 것으로 아직 그 프로세스인 것(Test-SpawnedAlive) 하나, 없으면 0(못 가렸거나
       사람의 앱에 붙었다 · 끊겨 끝났다). 조회(프로세스) #>
    param([hashtable]$SpawnedPids, [string]$AppName)
    foreach ($spawn in @(Get-SpawnedEntries -SpawnedPids $SpawnedPids)) {
        if ($spawn.App -eq $AppName -and (Test-SpawnedAlive -Id $spawn.Id -AppName $AppName -Start $spawn.Start)) { return $spawn.Id }
    }
    return 0
}

function Test-SpawnedAlive {
    <# 이 판이 띄운 그 프로세스가 아직 사나 — 그 번호에 산 프로세스가 있고, 이름이 그 앱이며, 시작 시각이 적어 둔 -Start 와 같다. 끝난 번호는
       OS 가 남에게 다시 주어 이름만으로는 사람의 같은 앱에 맞는다. 적은 시각이 없거나 그 프로세스의 시각을 못 물으면 거짓이다 — 못 끝내는
       것이 사람의 앱을 끝내는 것보다 낫다. 끝내기 · 멈춤 지킴 · 기록 걷기가 이것으로 가른다. 조회(프로세스) #>
    param([int]$Id, [string]$AppName, $Start)
    if ($null -eq $Start) { return $false }
    $left = Get-Process -Id $Id -ErrorAction SilentlyContinue
    if (-not $left -or $left.ProcessName -ne $PROCESS_OF[$AppName]) { return $false }
    try { return (-not $left.HasExited -and $left.StartTime -eq $Start) } catch { return $false }
}

function Test-PidNamed {
    <# 그 번호에 그 앱 이름의 산 프로세스가 있나 — 시작 시각은 안 본다. 살려 둘 앱이 남았나를 묻는 자리(Close-OfficeJob)가 쓴다: 거기서 「있다」로
       잘못 읽으면 Job 의 끝내기 규칙을 괜히 끌 뿐이고, 「없다」로 잘못 읽으면 살려 둔 앱이 사람의 문서째 끝난다. 조회(프로세스) #>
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
    <# 띄움 기록에서 끝난 프로세스를 걷는다 — 끊긴 앱을 새로 띄우기 전에 부른다. 끝난 PID 는 OS 가 남에게 다시 주므로, 남겨 두면 멈춤 지킴 ·
       끝내기가 그 번호를 물려받은 사람의 앱을 이 판의 것으로 읽는다. 시작 시각을 못 적은 번호는 그 이름의 프로세스가 없을 때만 걷는다 —
       살려 둘 앱이 남았나(Close-OfficeJob)를 그 번호로 묻는다. 조회(프로세스) · 표를 고친다 #>
    param([hashtable]$SpawnedPids)
    foreach ($spawn in @(Get-SpawnedEntries -SpawnedPids $SpawnedPids)) {
        if ($null -eq $spawn.Start) { $gone = -not (Test-PidNamed -Id $spawn.Id -AppName $spawn.App) }
        else { $gone = -not (Test-SpawnedAlive -Id $spawn.Id -AppName $spawn.App -Start $spawn.Start) }
        if ($gone) { $SpawnedPids.Remove($spawn.Id) }
    }
}
