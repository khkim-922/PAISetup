<#
    오피스 씨앗 — 멈춤 지킴: 이 판이 띄운 앱이 파일에서 서면 끊고(Invoke-WithStallGuard), 지키던 앱이 본문 도중 끝나면 그 실패에
    표지를 단다. 함수와 감시 글($STALL_WATCH)만 들고 실어도 아무것도 안 돈다.
    ⚠ **빌려 온 자다** — 진본은 claude-config `seeds/office/office-stall.ps1`(같은 저장소 · 같은 판)이고,
      고침은 **진본에서 받는다** — 이 사본을 손으로 고치지 않는다.

    ⚠ 진본은 claude-config `seeds/office/office-stall.ps1` 한 자리다 — 받는 쪽은 스킬 drm-office-read `scripts/office-stall.ps1`(같은 저장소의 빌린
    사본)이다. 씨앗의 규율과 받는 꼴은 `seeds/office/README.md` 가 든다.
#>

function Step-StallWindow {
    <# 멈춤 판정 — CPU 표본 하나를 받아 창을 옮기고 끊을 때인가를 낸다. 받는 것 — -Window(창 상태 · 처음은 빈 표 · 이 함수만 고친다) ·
       -CpuMs(지켜보는 프로세스들의 지금 CPU 시간 합 · ms) · -AtMs(그 표본의 시각 · 한 시계의 ms) · -StallMs(창) · -MinCpuMs(문턱). 내는
       것 — 끊을 때면 참. 첫 표본과, 창을 연 뒤 표본마다 는 몫을 쌓아 -MinCpuMs 에 닿은 표본이 창을 새로 연다 — 나아감을 끊기보다 먼저
       본다. 못 닿고 -StallMs 가 차면 끊는다. 바깥에 안 닿는다 — 표본을 재고 끊는 것은 감시($STALL_WATCH)의 몫이다.
       ⚠ 합은 줄 수 있다 — 지켜보던 프로세스(PDF 엔진 따위)가 끝나면 그 CPU 가 합에서 빠진다. 그래서 창을 연 합과 견주지 않고 표본 사이의
         는 몫만 쌓는다 — 견주면 끝난 프로세스가 쓴 만큼을 다시 쌓을 때까지 창이 안 열려, 나아가는 읽기를 멈춤으로 끊는다. 준 표본은 0 을
         쌓는다(창을 열지도 늦추지도 않는다) #>
    param([hashtable]$Window, [double]$CpuMs, [long]$AtMs, [int]$StallMs, [int]$MinCpuMs)
    if ($Window.ContainsKey('Last')) { $Window.Gained += [Math]::Max(0, $CpuMs - $Window.Last) }
    $Window.Last = $CpuMs
    if (-not $Window.ContainsKey('Since') -or $Window.Gained -ge $MinCpuMs) {
        $Window.Gained = 0
        $Window.Since = $AtMs
        return $false
    }
    return (($AtMs - $Window.Since) -ge $StallMs)
}

# 멈춤 지킴의 감시 — 같은 프로세스의 런스페이스가 돈다. 이 판이 띄운 앱 · 그 판에 새로 뜬 PDF 변환 엔진 · 부르는 스레드의 CPU 시간을 더해
# 주기마다 멈춤 판정(Step-StallWindow)에 넘기고, 끊을 때면 새 엔진과 앱을 끝내고 $state.Stalled 를 세운다. 앱 번호가 없으면(사람의 앱에
# 붙었다 · 못 가렸다) 앱은 끊지 않고, 새 엔진이 사는 동안만 엔진 · 엔진을 띄우는 앱($EngineHost 이름의 프로세스 — 읽기만 한다) · 스레드로
# 판정해 엔진만 끝낸다 — 엔진이 쉬는 사이 앱이 일하는 판을 멈춤으로 안 읽는다. 엔진이 끝나면 막힌 앱이 새 엔진으로 다시 해 보므로 감시는 그 판이
# 끝날 때까지 이어 본다. 새 엔진이 없는 동안은 창을 비운다(끊을 것이 없다). 그 판의 엔진은 사람의 앱 것이라 Job 에 안 넣는다. 띄운 판의 새 엔진은 보이는 대로 Job 에
# 넣는다 — COM 이 따로 띄워 저절로 안 들고, 부르는 쪽이 시한으로 이 프로세스를 끊어도 함께 끝나야 그 PDF 를 안 쥔 채 남는다. 부르는 스레드를 더하는 까닭 —
# 앱이 쉬는 동안 이쪽이 받은 값을 짓는 것도 나아가는 것이다(COM 을 기다리는 스레드는 CPU 가 서 있다)
$STALL_WATCH = @'
param([string]$Decide, $State, [int]$AppPid, [int]$ThreadId, [int[]]$EnginesBefore, [string]$EngineName, [string]$EngineHost, [IntPtr]$Job,
      [int]$StallMs, [int]$MinCpuMs, [int]$PollMs, [IO.TextWriter]$ProgressTo, [string]$Mark, [string]$AliveMark)
. ([scriptblock]::Create($Decide))
function Join-NewEngines($Engines, $Joined) {
    # 새로 본 엔진을 Job 에 넣는다 — 한 엔진은 한 번
    foreach ($engine in $Engines) {
        if ($Joined.ContainsKey($engine.Id) -or $Job -eq [IntPtr]::Zero) { continue }
        $Joined[$engine.Id] = $true
        [void][DrmRead.Job]::Enroll($Job, $engine.Id)
    }
}
function Measure-WatchedCpu($Apps, $Engines) {
    # 앱들 · 새 엔진 · 부르는 스레드의 CPU 시간 합(ms)
    $cpu = 0
    foreach ($app in $Apps) { try { $cpu += $app.TotalProcessorTime.TotalMilliseconds } catch { } }
    foreach ($engine in $Engines) { try { $cpu += $engine.TotalProcessorTime.TotalMilliseconds } catch { } }
    try { $cpu += @([Diagnostics.Process]::GetCurrentProcess().Threads | Where-Object { $_.Id -eq $ThreadId })[0].TotalProcessorTime.TotalMilliseconds } catch { }
    return $cpu
}
function Get-WatchedApps {
    # CPU 를 볼 앱 프로세스들 — 띄운 판은 그 앱 하나(끝났으면 $null), 붙은 판은 엔진을 띄우는 앱 이름의 프로세스들(읽기만 한다)
    if (-not $AppPid) { return , @(Get-Process -Name $EngineHost -ErrorAction SilentlyContinue) }
    $own = @(Get-Process -Id $AppPid -ErrorAction SilentlyContinue)
    if ($own.Count) { return , $own }
    return $null
}
function Stop-StalledRun($Engines) {
    # 멈춘 판을 끊는다 — 새 엔진들과, 띄운 판이면 그 앱. 사람의 앱은 안 끊는다
    foreach ($engine in $Engines) { Stop-Process -Id $engine.Id -Force -ErrorAction SilentlyContinue }
    if ($AppPid) { Stop-Process -Id $AppPid -Force -ErrorAction SilentlyContinue }
}
$joined = @{}
$window = @{}
$clock = [Diagnostics.Stopwatch]::StartNew()
while ($true) {
    $engines = @(Get-Process -Name $EngineName -ErrorAction SilentlyContinue | Where-Object { $EnginesBefore -notcontains $_.Id })
    $apps = Get-WatchedApps
    if ($null -eq $apps) { return }
    if ($AppPid) { Join-NewEngines -Engines $engines -Joined $joined }
    if (-not $AppPid -and $engines.Count -eq 0) { $window.Clear() }   # 붙은 판에 새 엔진이 없으면 끊을 것이 없다
    else {
        $sinceBefore = $window.Since
        if (Step-StallWindow -Window $window -CpuMs (Measure-WatchedCpu -Apps $apps -Engines $engines) -AtMs $clock.ElapsedMilliseconds -StallMs $StallMs -MinCpuMs $MinCpuMs) {
            $State.Stalled = $true
            Stop-StalledRun -Engines $engines
            if ($AppPid) { return }
            $window.Clear()                                            # 붙은 판은 앱이 새 엔진으로 다시 해 보므로 이어 본다
        } elseif ($ProgressTo -and $window.Since -ne $sinceBefore) {
            # 창을 새로 열었다 — 이 감시가 나아감을 쟀다. 바깥(부르는 프로세스를 지키는 쪽)에 그 판정을 넘긴다. 못 쓰면 지킴은 그대로 돈다
            try { $ProgressTo.WriteLine($Mark); $ProgressTo.Flush() } catch { }
        }
    }
    if ($ProgressTo -and $AppPid) {
        # 띄운 판 — 이 감시가 살아 그 앱의 멈춤을 쥐고 있다. 바깥은 이 줄이 오는 동안 대본을 안 끊는다(판정은 여기 한 자리다)
        try { $ProgressTo.WriteLine($AliveMark); $ProgressTo.Flush() } catch { }
    }
    Start-Sleep -Milliseconds $PollMs
}
'@

function Invoke-WithStallGuard {
    <# -Body 를 부르는 동안 앱이 나아가나를 지킨다 — 감시(Start-StallWatch)가 $OFFICE_STALL_SEC 동안 CPU 가 안 는 것을 보면 이 판이 띄운
       앱(-AppPid)과 그 판에 새로 뜬 $PDF_ENGINE_PROCESS 를 끝낸다(끊은 뒤 늦게 뜬 엔진은 Stop-LateEngines 가 한 번 더 쓸어 끝낸다). 그러면 본문에서 막혀 있던 COM 부름이 RPC 오류로 돌아오고, 그 실패를
       「멈춰 끊었다」 표지($STALL_KEY)를 단 예외로 바꿔 던진다. 본문이 낸 것을 그대로 낸다.
       끊지 않았는데 본문이 진 사이 그 앱 프로세스가 끝났으면 그 예외에 「앱이 끝났다」 표지($APP_GONE_KEY)를 달아 다시 던진다 — 끝난 앱에 대고
       부른 COM 은 HResult 셋($RPC_GONE_HRESULTS) 밖의 꼴로도 진다. 지키기 앞에 그 프로세스의 손잡이를 쥐어 둔다 — 쥔 동안 그 번호가 남에게
       안 가, 끝났나가 그 프로세스의 것이다.
       -AppPid 가 0 이면(PID 를 못 가렸거나 사람의 앱에 붙었다) 앱은 끊지 않고 그 판에 새로 뜬 엔진만 지켜 끊는다 — 막힌 COM 부름은 엔진이
       끝나면 앱이 다시 해 보거나 지고 돌아온다. 그 판은 엔진을 끊은 적이 있고 본문이 「못 열었다」 표지($OPEN_FAILED_KEY)로 질 때만 「멈춰
       끊었다」다 — 엔진은 열기의 변환에만 서고, 앱이 다시 해 연 뒤의 다른 실패는 그 실패다. 늦게 뜬 엔진 쓸기도 안 한다(사람의 앱 것이다).
       -ProgressTo 를 주면 감시가 나아감을 잴 때마다 그 글 줄에 $STALL_PROGRESS_MARK 한 줄을 쓴다 — 이 프로세스를 밖에서 지키는 쪽이 같은
       판정을 다시 재지 않고 받는다. 붙은 판은 새 엔진이 사는 동안만 재므로, 새 엔진 없이 멎은 판(사람 앱의 모달 창)에는 줄이 안 나간다.
       띄운 판(-AppPid 가 있다)은 감시가 한 바퀴 돌 때마다 $STALL_ALIVE_MARK 한 줄도 쓴다 — 그 앱의 멈춤은 이 감시가 쥐므로, 밖은 이
       줄이 오는 동안 기다리고 감시가 죽었거나 지킴 밖에서 선 대본(줄이 끊긴다)만 끊는다.
       오피스 프로세스 #>
    param([int]$AppPid, [IntPtr]$Job = [IntPtr]::Zero, [scriptblock]$Body, [IO.TextWriter]$ProgressTo = $null)
    $watched = if ($AppPid) { Open-WatchedProcess -Id $AppPid } else { $null }
    $state = [hashtable]::Synchronized(@{ Stalled = $false })
    $enginesBefore = [int[]]@(Get-Process -Name $PDF_ENGINE_PROCESS -ErrorAction SilentlyContinue | ForEach-Object { $_.Id })
    $watch = Start-StallWatch -AppPid $AppPid -Job $Job -State $state -EnginesBefore $enginesBefore -ProgressTo $ProgressTo
    try { return (& $Body) }
    catch {
        if (-not (Test-StallCause -Stalled $state.Stalled -AppPid $AppPid -Exception $_.Exception)) {
            if (Test-WatchedExited $watched) { $_.Exception.Data[$APP_GONE_KEY] = $true }
            throw
        }
        if ($AppPid) { Stop-LateEngines -Before $enginesBefore }
        $cut = [System.TimeoutException]::new(($STALL_CUT -f $OFFICE_STALL_SEC))
        $cut.Data[$STALL_KEY] = $true
        throw $cut
    } finally {
        Stop-StallWatch $watch
        if ($null -ne $watched) { $watched.Dispose() }
    }
}

function Test-StallCause {
    <# 본문의 실패가 멈춰 끊은 탓인가 — 감시가 끊은 적이 있고(-Stalled), 띄운 판이거나 붙은 판의 실패가 「못 열었다」 표지($OPEN_FAILED_KEY)를
       달았을 때. 붙은 판은 엔진만 끊어 앱이 다시 해 열 수 있어, 연 뒤의 다른 실패는 그 실패다(엔진은 열기의 변환에만 선다). 셈 #>
    param([bool]$Stalled, [int]$AppPid, [Exception]$Exception)
    if (-not $Stalled) { return $false }
    return ([bool]$AppPid -or ($Exception.Data -and $Exception.Data.Contains($OPEN_FAILED_KEY)))
}

function Open-WatchedProcess {
    <# 지킬 프로세스를 그 손잡이째 낸다 — 손잡이를 쥔 동안 OS 가 그 번호를 남에게 안 준다. 못 열면 $null(끝났나를 안 가린다). 프로세스 #>
    param([int]$Id)
    try {
        $process = Get-Process -Id $Id -ErrorAction Stop
        [void]$process.Handle
        return $process
    } catch { return $null }
}

function Test-WatchedExited($Process) {
    <# 손잡이를 쥔 그 프로세스가 끝났나 — 없거나 못 물으면 거짓(「앱이 끝났다」로 안 가른다). 조회(프로세스) #>
    if ($null -eq $Process) { return $false }
    try { return [bool]$Process.HasExited } catch { return $false }
}

function Start-StallWatch {
    <# 멈춤 감시 런스페이스($STALL_WATCH)를 띄워 그 손잡이를 낸다 — 끊으면 -State.Stalled 를 참으로 둔다. 런스페이스 #>
    param([int]$AppPid, [IntPtr]$Job, [hashtable]$State, [int[]]$EnginesBefore, [IO.TextWriter]$ProgressTo = $null)
    $watch = [powershell]::Create()
    # 런스페이스는 이 파일의 함수를 못 본다 — 멈춤 판정을 그 글째(-Decide) 넘겨 감시가 제 안에 세운다. 검사와 감시가 한 정의를 부른다.
    # ⚠ 판정을 앞 문장(AddStatement)으로 세우지 않는다 — 그러면 감시를 멈출 때 이 프로세스가 말없이 통째로 끝나기도 한다(다음 파일 · 끝 줄이 없다)
    [void]$watch.AddScript($STALL_WATCH).AddParameters(@{
        Decide = "function Step-StallWindow {${function:Step-StallWindow}}"
        State = $State; AppPid = $AppPid; ThreadId = [AppDomain]::GetCurrentThreadId(); EnginesBefore = $EnginesBefore
        EngineName = $PDF_ENGINE_PROCESS; EngineHost = $PROCESS_OF[$PDF_ENGINE_HOST]; Job = $Job; StallMs = $OFFICE_STALL_SEC * 1000; MinCpuMs = $OFFICE_STALL_MIN_CPU_MS
        PollMs = $OFFICE_STALL_POLL_MS; ProgressTo = $ProgressTo; Mark = $STALL_PROGRESS_MARK; AliveMark = $STALL_ALIVE_MARK })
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
