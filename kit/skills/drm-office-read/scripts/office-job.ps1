<#
    오피스 씨앗 — 띄운 앱을 이 프로세스에 묶는 Job(KILL_ON_JOB_CLOSE)과 그 손잡이 닫기. 실으면 Job C# 형을 한 번 짓는다(이미 있으면
    안 짓는다). 값(office-com-values.ps1)은 함수를 부르기 전에 실려 있으면 된다.
    ⚠ **빌려 온 자다** — 진본은 claude-config `seeds/office/office-job.ps1`(같은 저장소 · 같은 판)이고,
      고침은 **진본에서 받는다** — 이 사본을 손으로 고치지 않는다.

    ⚠ 진본은 claude-config `seeds/office/office-job.ps1` 한 자리다 — 받는 쪽은 스킬 drm-office-read `scripts/office-job.ps1`(같은 저장소의 빌린
    사본)이다. 씨앗의 규율과 받는 꼴은 `seeds/office/README.md` 가 든다.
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

function Close-OfficeJob {
    <# 판의 Job 손잡이를 닫는다 — Quit 을 안 한 앱(-QuitOf 가 거짓)의 프로세스가 살아 있으면 먼저 끝내기 규칙을 끈다(안 끄면 살려 둔 앱이 이
       프로세스와 함께 끝난다). 앱을 못 받은 판(인자가 빈 판)도 그 프로세스가 살아 있어 여기 걸려 안 끝낸다. 프로세스 #>
    param([IntPtr]$Job, [hashtable]$QuitOf, [hashtable]$SpawnedPids)
    $keptAlive = $false                    # Quit 을 안 한 앱의 프로세스가 살아 있나
    foreach ($spawn in @(Get-SpawnedEntries -SpawnedPids $SpawnedPids)) {
        if ($QuitOf[$spawn.App]) { continue }
        if (Test-PidNamed -Id $spawn.Id -AppName $spawn.App) { $keptAlive = $true }
    }
    if ($keptAlive -and -not (Set-OfficeJobKill -Job $Job -On $false)) {
        Write-Warning 'Job 의 끝내기 규칙을 못 껐다 — 살려 둔 앱이 이 프로세스와 함께 끝날 수 있다'
    }
    [void][DrmRead.Job]::CloseHandle($Job)
}
