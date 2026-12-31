<#
    고친 문서를 닫으면 뜨는 「편집완료」 창을 기다려, 늘 다음 판을 고르고 수정 내용을 적어 저장을 누른다 — 다음 판이 꼭 하나로 안 가려지면 아무것도 안 누르고, 문서를 닫는 일은 앞서 `close_view.ps1` 이, 판이 올랐나 보고 사람에게 말하는 일은
    `ecm_checkin.py` 가 한다.

    부르는 꼴:
        powershell -NoProfile -File checkin_window.ps1 -ObjectId <16 hex> -Desc <수정 내용> -Current <지금 판>
            [-WaitSeconds 60] [-FindOnly]

    내는 것: 표준 출력에 JSON 한 줄({"found":…,"choices":[…],"picked":…,"saved":…,"closed":…}). 종료 값 0 올렸다(창이 닫혔다 ·
    ``-FindOnly`` 면 창이 떠 있다) · 2 시한 안에 그 문서의 창이 안 떴다 · 1 창은 떴는데 다음 판을 못 가렸거나 칸을 못 채웠다
    (``saved`` 거짓 — 아무것도 안 보냈다. ``choices`` 가 비었으면 칸을 못 읽은 것이라 새 프로세스로 다시 부르면 읽힌다), 또는
    저장을 보냈는데 창이 시한 안에 안 닫혔다(``saved`` 참 — 다시 누르지 않는다).

    창 속 웹 화면은 UI Automation 에 단추가 안 보여 WM_HTML_GETOBJECT 로 문서 개체를 받는다. 창 주소의 ``MS_OBJECT_ID`` 가 맞는
    창만 다룬다 — 다른 문서의 창은 사람의 것이다. ⚠ 판 라디오의 기본은 지금 판(덮어쓰기)이라, 지금 판보다 큰 값이 꼭 하나일 때만
    그것을 누르고 아니면 아무것도 안 보낸다.
#>
[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)][ValidatePattern('^[0-9A-Fa-f]{16}$')][string]$ObjectId,
    [Parameter(Mandatory = $true)][string]$Desc,
    [Parameter(Mandatory = $true)][string]$Current,
    [int]$WaitSeconds = 60,
    [switch]$FindOnly
)

$ErrorActionPreference = 'Stop'
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8

$CHOICE_NAME = 'choice_version'
$DESC_ID = 'version_desc'
$SAVE_CALL = 'setTimeout(function(){ fn_save(); }, 0);'   # 타이머로 부른다 — 화면이 확인 창을 띄워도 이 손이 묶이지 않는다
$POLL_MS = 500
$CLOSE_SECONDS = 30   # 저장 함수를 부른 뒤 창이 닫히기(올리기가 끝나기)를 기다리는 시한
$FIELD_SECONDS = 2    # 창을 잡은 뒤 판 라디오 · 수정 내용 칸이 읽히기를 이 프로세스가 기다리는 시한

if (-not ('EcmSeed.IeWindows' -as [type])) {
    Add-Type -TypeDefinition @'
using System;
using System.Collections.Generic;
using System.Runtime.InteropServices;
using System.Text;
namespace EcmSeed {
    public static class IeWindows {
        delegate bool EnumProc(IntPtr hwnd, IntPtr param);
        [DllImport("user32.dll")] static extern bool EnumWindows(EnumProc proc, IntPtr param);
        [DllImport("user32.dll")] static extern bool EnumChildWindows(IntPtr parent, EnumProc proc, IntPtr param);
        [DllImport("user32.dll", CharSet = CharSet.Unicode)] static extern int GetClassName(IntPtr hwnd, StringBuilder name, int size);
        [DllImport("user32.dll", CharSet = CharSet.Unicode)] static extern uint RegisterWindowMessage(string name);
        [DllImport("user32.dll")] static extern IntPtr SendMessageTimeout(IntPtr hwnd, uint msg, IntPtr w, IntPtr l, uint flags, uint ms, out IntPtr result);
        [DllImport("oleacc.dll")] static extern int ObjectFromLresult(IntPtr result, ref Guid iid, IntPtr w, [MarshalAs(UnmanagedType.IUnknown)] out object found);
        static string ClassOf(IntPtr hwnd) { var s = new StringBuilder(64); GetClassName(hwnd, s, 64); return s.ToString(); }
        // 이 데스크톱의 모든 Internet Explorer_Server 창의 문서 개체(IHTMLDocument2)
        public static object[] Documents() {
            var panes = new List<IntPtr>();
            EnumWindows((top, _) => {
                EnumChildWindows(top, (child, __) => { if (ClassOf(child) == "Internet Explorer_Server") panes.Add(child); return true; }, IntPtr.Zero);
                return true;
            }, IntPtr.Zero);
            var docs = new List<object>();
            uint msg = RegisterWindowMessage("WM_HTML_GETOBJECT");
            Guid iid = new Guid("626FC520-A41E-11CF-A731-00A0C9082637");
            foreach (var pane in panes) {
                IntPtr result;
                SendMessageTimeout(pane, msg, IntPtr.Zero, IntPtr.Zero, 2, 2000, out result);
                object doc;
                if (result != IntPtr.Zero && ObjectFromLresult(result, ref iid, IntPtr.Zero, out doc) == 0 && doc != null) docs.Add(doc);
            }
            return docs.ToArray();
        }
    }
}
'@
}

function Write-Result([bool]$Found, $Choices, [string]$Picked, [bool]$Saved, [bool]$Closed) {
    Write-Output (@{ found = $Found; choices = @($Choices); picked = $Picked; saved = $Saved; closed = $Closed } | ConvertTo-Json -Compress)
}

function Find-Window {
    foreach ($doc in @([EcmSeed.IeWindows]::Documents())) {
        $url = ''
        try { $url = [string]$doc.url } catch { }
        if ($url -match 'checkoutcheckin' -and $url -match ('MS_OBJECT_ID=' + $ObjectId + '(&|$)')) { return $doc }
    }
    return $null
}

function Wait-Window([datetime]$Until) {
    <# 그 문서의 편집완료 창(Find-Window)이 뜰 때까지 기다려 그 문서 개체를 낸다 — 시한까지 안 뜨면 $null #>
    $window = $null
    while ((Get-Date) -lt $Until -and $null -eq $window) {
        try { $window = Find-Window } catch { }
        if ($null -eq $window) { Start-Sleep -Milliseconds $POLL_MS }
    }
    return $window
}

function Wait-Fields($Window, [datetime]$Deadline) {
    <# 창의 판 라디오들과 수정 내용 칸이 읽힐 때까지 기다려 @{ Radios; DescBox } 를 낸다 — 시한($FIELD_SECONDS 뒤 · 창 시한 -Deadline 을
       안 넘는다)까지 못 읽으면 읽은 만큼(라디오가 둘 아래 · 칸이 $null).
       ⚠ 창이 다 실리기 전에 문서 개체를 만진 프로세스는 다 실린 뒤에도 칸을 못 읽는다(0x800A01B6) — 오래 기다리지 않고 종료 1 로
       나가면 부르는 쪽이 새 프로세스로 다시 붙는다 #>
    $until = (Get-Date).AddSeconds($FIELD_SECONDS)
    if ($until -gt $Deadline) { $until = $Deadline }
    $radios = @()
    $descBox = $null
    while ((Get-Date) -lt $until) {
        try {
            # IE 의 칸 모음은 PowerShell 이 펼치지 못한다(@() 가 빈다) — length · item(i) 로 꺼낸다
            $found = $Window.getElementsByName($CHOICE_NAME)
            $radios = @(for ($i = 0; $i -lt $found.length; $i++) { $found.item($i) })
            $descBox = $Window.getElementById($DESC_ID)
        } catch { }
        if ($radios.Count -ge 2 -and $null -ne $descBox) { break }
        Start-Sleep -Milliseconds $POLL_MS
    }
    return @{ Radios = $radios; DescBox = $descBox }
}

function Split-Version([string]$Text) {
    if ($Text -match '^\s*(\d+)\.(\d+)\s*$') { return @([int]$Matches[1], [int]$Matches[2]) }
    return $null
}

function Select-NextVersion($Radios, [string]$Version) {
    <# 다음 판 — 지금 판($Version)보다 큰 값이 꼭 하나인 라디오. 판은 「큰 수.작은 수」라 수 둘로 견준다(0.10 > 0.9). 꼭 하나가 아니면 $null #>
    $now = Split-Version $Version
    $larger = @($Radios | Where-Object {
        $v = Split-Version ([string]$_.value)
        $null -ne $now -and $null -ne $v -and ($v[0] -gt $now[0] -or ($v[0] -eq $now[0] -and $v[1] -gt $now[1]))
    })
    if ($larger.Count -ne 1) { return $null }
    return $larger[0]
}

function Send-Checkin($Window, $Next, $DescBox) {
    <# 고른 다음 판($Next)을 누르고 수정 내용($Desc)을 적어 화면의 저장 함수를 부른다 — 눌렀는데 그 라디오가 안 골라졌으면 아무것도 안
       보내고 거짓, 보냈으면 참 #>
    $Next.click()
    if (-not $Next.checked) { return $false }
    $DescBox.value = $Desc.Trim()   # 줄표로 시작하는 글은 부르는 쪽이 앞에 빈칸을 두고 넘긴다
    $Window.parentWindow.execScript($SAVE_CALL, 'JavaScript')
    return $true
}

function Wait-Closed {
    <# 저장 함수를 부른 뒤 창이 닫히기(올리기가 끝나기)를 시한($CLOSE_SECONDS)까지 기다린다 — 닫혔으면 참 #>
    $closeBy = (Get-Date).AddSeconds($CLOSE_SECONDS)
    while ((Get-Date) -lt $closeBy) {
        Start-Sleep -Milliseconds $POLL_MS
        $still = $null
        try { $still = Find-Window } catch { }
        if ($null -eq $still) { return $true }
    }
    return $false
}

# ── 몸 — 창 기다리기 → 칸 기다리기 → 다음 판 고르기 → 채우고 저장 → 닫히기 기다리기 ──────────────────────────────────
$deadline = (Get-Date).AddSeconds($WaitSeconds)
$window = Wait-Window $deadline
if ($null -eq $window) { Write-Result $false @() '' $false $false; exit 2 }
if ($FindOnly) { Write-Result $true @() '' $false $false; exit 0 }

$fields = Wait-Fields $window $deadline
$choices = @($fields.Radios | ForEach-Object { [string]$_.value })
if ($fields.Radios.Count -lt 2 -or $null -eq $fields.DescBox) { Write-Result $true $choices '' $false $false; exit 1 }

$next = Select-NextVersion $fields.Radios $Current
if ($null -eq $next) { Write-Result $true $choices '' $false $false; exit 1 }
if (-not (Send-Checkin $window $next $fields.DescBox)) { Write-Result $true $choices ([string]$next.value) $false $false; exit 1 }

$closed = Wait-Closed
Write-Result $true $choices ([string]$next.value) $true $closed
if ($closed) { exit 0 } else { exit 1 }
