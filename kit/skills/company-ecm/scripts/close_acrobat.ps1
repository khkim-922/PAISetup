<#
    읽느라 Adobe Reader · Acrobat 에 띄운 pdf 탭을 앞에 있는 동안만 Ctrl+W 로 닫는다 — 사람의 탭이 앞에 서면 안 건드리고 남겨 두었다가 다음에 닫고, 남은 탭이 없으면 앱도 끄며, 새로 선 탭 가운데 어느 것을 이번 pdf 로 보나와 키를
    몇 번까지 다시 보내나가 여기서 정해진다.

    부르는 꼴:
        powershell -NoProfile -File close_acrobat.ps1 -Peek [-ProcessNames AcroRd32,Acrobat]
        powershell -NoProfile -File close_acrobat.ps1 -Path <받은 파일> -Names "<탭>|<탭>…"
            -Instance <PID>:<시작 시각> [-Before "<PID>:<시작 시각>|<탭 자리들>|<앞 제목>"] [-WaitSeconds 30] [-ProcessNames AcroRd32,Acrobat]

    탭 하나는 「제목<TAB>탭 자리」로 가리킨다 — 제목은 창 제목의 앞 탭 자리(Reader 는 pdf 에 문서 제목이 있으면 파일 이름 대신 그것을
    띄운다)이고, 탭 자리는 그 탭의 자식 창(``AVPageView``) 핸들이다. 제목은 겹치지만(「슬라이드 1」) 탭 자리는 탭마다 하나라, 같은 제목의
    사람 탭을 모델 탭으로 읽지 않는다. 앞 탭의 자리를 못 가리면(보이는 ``AVPageView`` 가 하나가 아니면) 제목만 쓴다.

    ``-Peek`` 은 받기 전에 부른다 — 떠 있는 Reader 의 인스턴스 · 탭 자리들(쉼표로 잇는다) · 앞 탭 제목을 「인스턴스|자리들|제목」 한 줄로
    내고 끝난다(Reader 가 없으면 「0:0||」 · 그때는 무거운 형 짓기를 안 한다). 그 줄을 닫을 때 ``-Before`` 로 넘기면, 같은 인스턴스에
    받기 전에 없던 탭 하나가 앞에 서거나 Reader 가 새로 떠 탭이 서는 순간을 이번 파일의 탭으로 받는다 — 앞 탭이 바뀐 것만 보면 사람이 그
    사이 누른 제 탭을 이번 파일로 받는다. 앞 제목이 파일 이름이어도 받기 전부터 있던 탭이면 안 받는다(같은 문서를 사람이 열어 두었을 수
    있다). ``-Before`` 가 없으면 앞 제목이 파일 이름이 될 때만 받는다.

    ``-Names`` 는 모델이 연 탭들(장부 — close.json 의 ``name_sep`` 로 잇는다)이고, ``-Instance`` 는 그 장부가 묶인 Reader 인스턴스(PID 와 시작 시각의
    FILETIME)다. 떠 있는 Reader 가 그 인스턴스가 아니면 장부는 버리고 이번 탭만 모델 것으로 센다 — 장부는 부르는 쪽(ecm_windows.py)이 들고, 이
    손은 받고 낼 뿐이다. ``-ProcessNames`` 는 찾을 프로세스 이름(쉼표로 잇는다) — 검사가 가짜 Reader 이름을 줄 때만 바꾼다.

    내는 것: 표준 출력 끝 줄에 JSON 한 줄 — ``found`` · ``closed``(이번 탭을 닫았나) · ``quit`` · ``left``(남은 탭이 있으면 1 · 없으면 0 ·
    Reader 를 못 찾았으면 -1)에 ``title``(이번 탭으로 받은 제목 — 못 받았으면 빈 글자) · ``closed_names``(이번에 닫은 탭) ·
    ``left_names``(못 닫아 장부에 남길 탭) · ``counted``(닫은 탭마다 탭 수를 세어 닫혔나를 봤나 — 거짓이면 탭 수를 못 세 키 하나로 닫은 것으로 쳤다) ·
    ``responding``(끝에 Reader 가 메시지에 답했나 — 꺼졌거나 못 찾았으면 참) · ``pid`` · ``started``(지금 Reader 인스턴스 — 없으면 0) · ``instance``(그 둘의 열쇠
    「PID:시작 시각」 — 장부가 그대로 받아 다음 ``-Instance`` 로 준다)를 더한다. 종료 값은 곁의 close.json 의 ``exit`` 가 든다 — closed
    이번 탭을 닫았다 · not-found 시한 안에 Reader 나 그 탭이 안 떴다 · not-front 사람의 탭이 앞이라 이번 탭을 못 닫았다. 1 은 닫다가
    실패했다(앞의 말 한 줄 뒤에 그때까지의 JSON 을 낸다 — Reader 가 응답하지 않았으면 그 말에 「응답하지 않」이 든다).

    Reader 는 문서 목록 COM · 받아 주는 DDE · 탭의 UI Automation 이 없어 앞 탭만 다룬다 — 창 제목 「<앞 탭 제목> - Adobe …」로 앞 탭을
    읽고, 창을 앞에 세워 Ctrl+W 로 그 탭 하나씩 닫는다(받은 파일은 읽기 전용이라 저장을 안 묻는다). 닫혔나는 탭 수(``AVPageView`` 의
    수)가 줄었나로 보고, Reader 가 답하는 동안 안 줄었으면 키를 다시 보낸다. Reader 가 답하지 않으면(UI 스레드가 멈췄다) 키를 안
    보내고, 보낸 뒤 멈췄으면 다시 안 보낸다 — 멈춘 창에 쌓인 키는 깨어난 뒤 한꺼번에 먹어 그 아래 사람 탭까지 닫는다. 그 창이 없는 앱이면
    키 하나를 보내고 닫은 것으로 친다(``counted`` 거짓) — 같은 제목이 앞에 남으면 그 아래 사람 탭일 수 있어 거기서 멈춘다. 잰 근거는
    ``../references/SOURCES.md``.

    ⚠ 받은 파일을 셸로 다시 열어 앞 탭으로 세우지 않는다 — 떠 있는 Reader 에 파일을 넘기는 길이 DDE 라 오류 창을 띄우고 멈춘다.
    키를 보내기 직전에 앞 창과 앞 탭을 다시 본다 — 사람이 그 사이 다른 창 · 탭을 누르면 Ctrl+W 가 그리로 간다.
#>
[CmdletBinding()]
param(
    [switch]$Peek,
    [string]$Path,
    [string]$Names = '',
    [string]$Instance = '0:0',
    [string]$Before = '',
    [int]$WaitSeconds = 30,
    [string]$ProcessNames = 'AcroRd32,Acrobat'     # Reader · Acrobat(Pro) — ProgId 는 default_app.py 의 .pdf 줄
)

$ErrorActionPreference = 'Stop'
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8

$TITLE_TAIL = ' - Adobe '                      # 창 제목 「<문서 이름> - Adobe Acrobat …」의 이음매
# 종료 값(창의 상태 → 값)과 -Names · -Before 를 가르는 글자는 곁의 값 파일 close.json 이 든다 — 부르는 쪽(ecm_windows.py)이 같은 파일에서 읽는다.
# 못 읽으면 던진다(깨진 설치)
$CLOSE = Get-Content -LiteralPath (Join-Path $PSScriptRoot 'close.json') -Raw -Encoding UTF8 -ErrorAction Stop | ConvertFrom-Json
$CLOSE_EXIT, $NAME_SEP = $CLOSE.exit, $CLOSE.name_sep
Remove-Variable CLOSE
$VIEW_SEP = "`t"                               # 탭 하나 안에서 제목과 탭 자리를 가르는 글자 — 창 제목에 안 든다
$NO_READER = '0:0'                             # Reader 가 없을 때 내는 인스턴스 열쇠 — 실제 인스턴스 열쇠와 안 겹친다
$POLL_MS = 500
$SETTLE_MS = 2000                              # 빈 Reader 를 끈 뒤 다 꺼지기를 보는 눈금(ms · 다섯 배까지 기다린다)
$KEY_WAIT_MS = 10000                           # Ctrl+W 하나 뒤 탭이 줄 때까지 · 키를 보내기 전 Reader 가 답할 때까지 — 큰 pdf 를 그리는 동안 늦다
$KEY_TRIES = 3                                 # Reader 가 답하는데 탭이 안 줄면 같은 앞 탭에 키를 다시 보내는 횟수(탭 수로 잴 때만)
$ANSWER_MS = 1000                              # Reader 가 메시지 하나에 답하기를 기다리는 시한 — 넘기면 멈춘 것으로 친다
$TAB_VIEW = 'AVPageView'                       # Reader 가 탭마다 하나씩 세우는 자식 창의 글자

function Add-TabsType {
    if ('EcmSeed.Tabs' -as [type]) { return }
    Add-Type -TypeDefinition @'
using System;
using System.Text;
using System.Collections.Generic;
using System.Runtime.InteropServices;
namespace EcmSeed {
    public static class Tabs {
        delegate bool Visit(IntPtr hwnd, IntPtr arg);
        [DllImport("user32.dll")] static extern bool EnumChildWindows(IntPtr parent, Visit visit, IntPtr arg);
        [DllImport("user32.dll", CharSet = CharSet.Unicode)] static extern int GetWindowText(IntPtr hwnd, StringBuilder text, int size);
        [DllImport("user32.dll")] static extern bool IsWindowVisible(IntPtr hwnd);
        [DllImport("user32.dll")] static extern IntPtr SendMessageTimeout(IntPtr hwnd, uint msg, IntPtr w, IntPtr l, uint flags, uint ms, out IntPtr result);
        // 그 글자를 든 자식 창들(핸들) — Reader 는 탭마다 AVPageView 하나를 세운다. 앞 탭의 것만 보인다
        public static List<long> Views(IntPtr top, string word, bool visibleOnly) {
            var found = new List<long>();
            EnumChildWindows(top, (h, _) => {
                var t = new StringBuilder(64);
                GetWindowText(h, t, 64);
                if (t.ToString() == word && (!visibleOnly || IsWindowVisible(h))) found.Add(h.ToInt64());
                return true;
            }, IntPtr.Zero);
            return found;
        }
        // 창의 스레드가 메시지 하나(WM_NULL)에 시한 안에 답하나 — 멈춘 창이면 거짓(SMTO_ABORTIFHUNG)
        public static bool Answers(IntPtr hwnd, uint ms) {
            IntPtr result;
            return SendMessageTimeout(hwnd, 0, IntPtr.Zero, IntPtr.Zero, 0x2, ms, out result) != IntPtr.Zero;
        }
    }
}
'@
}

function Add-ForegroundType {
    if ('EcmSeed.Foreground' -as [type]) { return }
    Add-Type -TypeDefinition @'
using System;
using System.Runtime.InteropServices;
namespace EcmSeed {
    public static class Foreground {
        [DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr hwnd);
        [DllImport("user32.dll")] public static extern IntPtr GetForegroundWindow();
        [DllImport("user32.dll")] public static extern bool ShowWindow(IntPtr hwnd, int cmd);
        [DllImport("user32.dll")] public static extern bool IsIconic(IntPtr hwnd);
        [DllImport("user32.dll")] static extern uint GetWindowThreadProcessId(IntPtr hwnd, IntPtr pid);
        [DllImport("user32.dll")] static extern bool AttachThreadInput(uint from, uint to, bool attach);
        [DllImport("kernel32.dll")] static extern uint GetCurrentThreadId();
        // 앞 창을 쥔 스레드에 입력을 잠깐 붙여 앞을 넘겨받는다 — 붙지 않으면 Windows 가 남이 띄운 창을 앞에 못 세우게 막는다
        public static bool Bring(IntPtr hwnd) {
            uint me = GetCurrentThreadId(), front = GetWindowThreadProcessId(GetForegroundWindow(), IntPtr.Zero);
            bool attached = front != 0 && front != me && AttachThreadInput(me, front, true);
            try { BringWindowToTop(hwnd); SetForegroundWindow(hwnd); }
            finally { if (attached) AttachThreadInput(me, front, false); }
            return GetForegroundWindow() == hwnd;
        }
        [DllImport("user32.dll")] static extern bool BringWindowToTop(IntPtr hwnd);
    }
}
'@
}

function Find-ReaderInstance {
    <# 창이 선 Reader 프로세스 하나 — Reader 는 사용자 하나에 창 하나로 뜨고 문서는 그 안의 탭이다. 없으면 $null #>
    foreach ($name in ($ProcessNames -split ',')) {
        $p = Get-Process -Name $name.Trim() -ErrorAction SilentlyContinue | Where-Object { $_.MainWindowHandle -ne [IntPtr]::Zero } |
            Select-Object -First 1
        if ($p) { return $p }
    }
    return $null
}

function Get-InstanceKey($Reader) {
    <# 인스턴스의 열쇠 「PID:시작 시각(FILETIME)」 — PID 만으로는 Reader 가 다시 떠 같은 수를 받은 판을 못 가른다 #>
    if (-not $Reader) { return $NO_READER }
    return '{0}:{1}' -f $Reader.Id, $Reader.StartTime.ToFileTimeUtc()
}

function Get-FrontName($Reader) {
    <# 앞 탭의 제목 — 창 제목에 문서 이름이 없으면(탭 0) 빈 글자. 장부의 탭들을 잇는 글자($NAME_SEP)가 제목에 들면 빈칸으로 바꾼다 —
       장부의 제목도 견줄 앞 탭도 다 이 함수에서 나와 같은 꼴로 견준다 #>
    $Reader.Refresh()
    $title = [string]$Reader.MainWindowTitle
    $at = $title.LastIndexOf($TITLE_TAIL)
    if ($at -lt 0) { return '' }
    return $title.Substring(0, $at).Replace($NAME_SEP, ' ')
}

function Get-Views($Reader) {
    <# 탭 자리들 — 탭마다 서는 자식 창(``$TAB_VIEW``)의 핸들. 그 창이 없는 앱이면 빈 목록 #>
    if ($Reader.HasExited) { return , @() }
    return , @([EcmSeed.Tabs]::Views($Reader.MainWindowHandle, $TAB_VIEW, $false))
}

function Get-Front($Reader) {
    <# 앞 탭 — 제목과 그 탭 자리(보이는 ``$TAB_VIEW`` 가 하나일 때 그 핸들 · 아니면 0). 제목이 비면 탭이 0 이다 #>
    $title = Get-FrontName $Reader
    $view = 0
    if ($title -and -not $Reader.HasExited) {
        $shown = @([EcmSeed.Tabs]::Views($Reader.MainWindowHandle, $TAB_VIEW, $true))
        if ($shown.Count -eq 1) { $view = $shown[0] }
    }
    return [pscustomobject]@{ Title = $title; View = [long]$view }
}

function Get-TabId($Front) {
    <# 장부에 적는 탭 하나 — 자리를 알면 「제목<TAB>자리」 · 모르면 제목 #>
    if ($Front.View) { return '{0}{1}{2}' -f $Front.Title, $VIEW_SEP, $Front.View }
    return $Front.Title
}

function Test-SameTab([string]$Entry, $Front) {
    <# 장부의 탭 하나가 지금 앞 탭인가 — 자리가 적힌 탭은 제목과 자리가 다 같아야 하고, 제목만 적힌 탭(자리를 못 가린 판 · 아직 못 받은
       파일 이름)은 제목이 같으면 된다. 제목은 대소문자를 안 가린다(창 제목과 파일 이름의 글꼴이 다를 수 있다) #>
    if (-not $Front.Title) { return $false }
    $title, $view = $Entry -split $VIEW_SEP, 2
    if ($null -ne $view) { return ($title -eq $Front.Title -and [long]$view -eq $Front.View) }
    return $title -eq $Front.Title
}

function Test-Answers($Reader) {
    <# Reader 의 창이 메시지에 답하나 — 멈췄으면(UI 스레드가 안 돈다) 거짓 #>
    if ($Reader.HasExited) { return $false }
    return [EcmSeed.Tabs]::Answers($Reader.MainWindowHandle, $ANSWER_MS)
}

function Wait-ForTab([string]$Name, [string]$Before, [datetime]$Deadline) {
    <# 에이전트가 띄운 이번 파일의 탭이 앞에 설 때까지 기다린다 — 앞 제목이 파일 이름이거나(``-Before`` 때 있던 탭은 뺀다), ``-Before`` 를 받았으면 새로 뜬 Reader 에
       탭이 섰거나 같은 인스턴스에 받기 전에 없던 탭 하나가 앞에 섰을 때다(앞 탭의 자리를 못 가리는 앱이면 탭이 하나 늘고 앞 제목이
       바뀌었을 때). (Reader, 받은 앞 탭)을 내고, 시한이 끝나면 (마지막에 본 Reader 또는 $null, $null)을 낸다 #>
    $beforeKey, $beforeViews, $beforeTitle = if ($Before) { $Before -split [regex]::Escape($NAME_SEP), 3 } else { '', '', '' }
    $known = @($beforeViews -split ',' | Where-Object { $_ } | ForEach-Object { [long]$_ })
    $seen = $null
    while ((Get-Date) -lt $Deadline) {
        $seen = Find-ReaderInstance
        if ($seen) {
            $front = Get-Front $seen
            # 받기 전부터 있던 탭 — 이름이 같아도 이번 파일이 아니다(탭 자리를 못 가리는 앱이면 View 가 0 이라 안 걸린다)
            $old = $front.View -and $known -contains $front.View -and (Get-InstanceKey $seen) -eq $beforeKey
            if ($front.Title -eq $Name -and -not $old) { return $seen, $front }
            if ($Before -and $front.Title) {
                if ((Get-InstanceKey $seen) -ne $beforeKey) { return $seen, $front }
                $views = Get-Views $seen
                $added = @($views | Where-Object { $known -notcontains $_ })
                $fresh = if ($front.View) { $added.Count -eq 1 -and $added[0] -eq $front.View }
                         else { $added.Count -eq 1 -and $front.Title -ne $beforeTitle }
                if ($fresh) { return $seen, $front }
            }
        }
        Start-Sleep -Milliseconds $POLL_MS
    }
    return $seen, $null
}

function Select-OwnedTabs([string]$Key, [string[]]$Ledger, [string]$Bound, [string]$This, [string]$Placeholder) {
    <# 모델 것으로 셀 탭들 — 장부가 지금 인스턴스(열쇠 $Key)에 묶였을 때만 장부를 쓰고, 아니면 이번 탭 하나다. 이번 탭을 받았으면 부르는
       쪽이 먼저 적어 둔 파일 이름($Placeholder)은 뺀다 — 이번 탭이 그 자리를 갈음한다 #>
    $owned = New-Object 'System.Collections.Generic.List[string]'
    $source = if ($Key -eq $Bound) { $Ledger } else { @() }
    foreach ($n in @($source) + $This) {
        if ($n -and $n -ne $Placeholder -and $owned -notcontains $n) { $owned.Add($n) }
    }
    if ($This -eq $Placeholder -and $owned -notcontains $This) { $owned.Add($This) }
    return , $owned
}

function Send-CloseTab($Reader, $Front) {
    <# Reader 가 답할 때까지 기다리고, 창을 앞에 세우고, 앞 탭이 아직 그 탭일 때만 Ctrl+W 하나를 보낸다. 답하지 않거나 못 세우거나 탭이
       바뀌었으면 던진다 #>
    $deadline = (Get-Date).AddMilliseconds($KEY_WAIT_MS)
    while (-not (Test-Answers $Reader)) {
        if ($Reader.HasExited) { throw 'Reader 가 꺼져 키를 안 보냈다' }
        if ((Get-Date) -ge $deadline) { throw "Reader 가 $($KEY_WAIT_MS / 1000) 초 동안 응답하지 않아 키를 안 보냈다" }
        Start-Sleep -Milliseconds $POLL_MS
    }
    $hwnd = $Reader.MainWindowHandle
    if ([EcmSeed.Foreground]::IsIconic($hwnd)) { [void][EcmSeed.Foreground]::ShowWindow($hwnd, 9) }   # SW_RESTORE
    [void][EcmSeed.Foreground]::Bring($hwnd)
    Start-Sleep -Milliseconds $POLL_MS
    if ([EcmSeed.Foreground]::GetForegroundWindow() -ne $hwnd) { throw 'Reader 창을 앞에 세우지 못해 키를 안 보냈다' }
    if (-not (Test-SameTab (Get-TabId $Front) (Get-Front $Reader))) { throw "키를 보내기 직전에 앞 탭이 $($Front.Title) 가 아니게 바뀌어 안 보냈다" }
    [System.Windows.Forms.SendKeys]::SendWait('^w')
}

function Close-FrontTab($Reader, $Front) {
    <# 앞 탭 하나를 닫고 닫혔나를 본다 — 탭 수를 셀 수 있으면 그 수가 줄 때까지 기다리고, 안 줄었는데 Reader 가 답하면 키를 다시 보내다
       그래도 안 줄면 던진다. 답하지 않으면 다시 안 보내고 던진다. 닫았으면 참을 낸다. 셀 수 없으면 키 하나를 보내고, 앞 탭이 바뀌었으면
       참 · 같은 제목이 앞에 남았으면 거짓을 낸다 — 키가 안 먹은 것인지 그 아래 같은 제목의 탭(사람의 것일 수 있다)인지 못 가르니 닫은
       것으로 치고 부르는 쪽이 거기서 멈춘다(장부에 남기면 다음 닫기가 그 사람 탭을 닫는다) #>
    $count = (Get-Views $Reader).Count
    if ($count -le 0) {
        $script:Counted = $false
        Send-CloseTab $Reader $Front
        $deadline = (Get-Date).AddMilliseconds($KEY_WAIT_MS)
        while ((Get-Date) -lt $deadline) {
            Start-Sleep -Milliseconds $POLL_MS
            if ($Reader.HasExited -or -not (Test-SameTab (Get-TabId $Front) (Get-Front $Reader))) { return $true }
        }
        return $false
    }
    for ($i = 0; $i -lt $KEY_TRIES; $i++) {
        Send-CloseTab $Reader $Front
        $deadline = (Get-Date).AddMilliseconds($KEY_WAIT_MS)
        while ((Get-Date) -lt $deadline) {
            Start-Sleep -Milliseconds $POLL_MS
            if ((Get-Views $Reader).Count -lt $count) { return $true }
        }
        if (-not (Test-Answers $Reader)) {
            throw "Ctrl+W 를 보낸 뒤 Reader 가 응답하지 않아 $($Front.Title) 탭이 닫혔나를 못 봤다 — 멈춘 창에 키를 더 안 보낸다"
        }
    }
    throw "Ctrl+W 를 $KEY_TRIES 번 보냈는데 $($Front.Title) 탭이 안 닫혔다"
}

function Close-OwnedTabs($Reader, $Owned, $Closed) {
    <# 앞 탭이 모델 것인 동안 그 탭을 닫는다 — 닫은 탭은 $Owned 에서 빼 $Closed 에 넣는다. 사람의 탭이 앞에 서거나 탭이 0 이면 멈춘다.
       닫혔나는 탭 수로 보므로(``Close-FrontTab``) 닫은 뒤 같은 제목이 앞에 서도 그것은 다른 탭이다 — 장부에 그 탭이 있을 때만 닫는다.
       탭 수를 못 세는 앱에서 닫은 뒤 같은 제목이 앞에 남았으면 거기서 멈춘다 #>
    while ($true) {
        $front = Get-Front $Reader
        $mine = @($Owned | Where-Object { Test-SameTab $_ $front })
        if (-not $mine) { return }
        $sure = Close-FrontTab $Reader $front
        [void]$Owned.Remove($mine[0])
        $Closed.Add($mine[0])
        if (-not $sure -or $Reader.HasExited) { return }
    }
}

function Get-LeftTabs($Reader) {
    <# 남은 탭이 있으면 1 · 없으면 0 #>
    if ($Reader.HasExited -or -not (Get-FrontName $Reader)) { return 0 }
    return 1
}

function Stop-EmptyReader($Reader, [bool]$ClosedThis) {
    <# 이번 탭을 닫았고 탭이 0 일 때만 창을 닫아 앱을 끈다 — 이번 탭을 못 봤으면 아직 뜨는 중일 수 있고, 닫은 것이 없으면 빈 창도
       사람의 것이다. 껐으면 참 #>
    if (-not $ClosedThis -or (Get-LeftTabs $Reader) -ne 0) { return $false }
    if ($Reader.HasExited) { return $true }
    if (-not $Reader.CloseMainWindow()) { return $false }
    return $Reader.WaitForExit($SETTLE_MS * 5)
}

function Write-Result([bool]$Found, [bool]$Closed, [bool]$Quit, [int]$Left, [string]$Title, $ClosedNames, $LeftNames, [string]$Key, $Reader) {
    $id, $started = $Key -split ':'
    $responding = [bool](-not $Reader -or $Reader.HasExited -or (Test-Answers $Reader))
    Write-Output (@{ found = $Found; closed = $Closed; quit = $Quit; left = $Left; title = $Title; closed_names = @($ClosedNames)
        left_names = @($LeftNames); counted = $script:Counted; responding = $responding; pid = [int]$id; started = [long]$started
        instance = $Key } | ConvertTo-Json -Compress)
}

if ($Peek) {
    $reader = Find-ReaderInstance
    if (-not $reader) { Write-Output ('{0}{1}{1}' -f $NO_READER, $NAME_SEP); exit 0 }
    Add-TabsType
    Write-Output ('{0}|{1}|{2}' -f (Get-InstanceKey $reader), ((Get-Views $reader) -join ','), (Get-FrontName $reader))
    exit 0
}
if (-not $Path) { Write-Output '-Path 나 -Peek 가 없다'; exit 1 }
Add-TabsType
Add-ForegroundType
Add-Type -AssemblyName System.Windows.Forms

$script:Counted = $true
$name = [System.IO.Path]::GetFileName([System.IO.Path]::GetFullPath($Path))
$reader, $front = Wait-ForTab $name $Before (Get-Date).AddSeconds($WaitSeconds)
$key = Get-InstanceKey $reader                  # 끈 뒤에는 시작 시각을 못 읽는다 — 먼저 잡아 둔다
$title = if ($front) { $front.Title } else { '' }
$this = if ($front) { Get-TabId $front } else { $name }   # 탭을 못 받았으면 파일 이름을 장부에 남긴다 — 그 이름이 앞에 서면 다음 닫기가 닫는다
$owned = Select-OwnedTabs $key ($Names -split [regex]::Escape($NAME_SEP)) $Instance $this $name
$closed = New-Object 'System.Collections.Generic.List[string]'
if (-not $reader) { Write-Result $false $false $false -1 $title $closed $owned $key $null; exit $CLOSE_EXIT.'not-found' }
try {
    Close-OwnedTabs $reader $owned $closed
} catch {
    Write-Output ('닫다가 실패했다: ' + $_.Exception.Message)
    Write-Result $true ($closed -contains $this) $false 1 $title $closed $owned $key $reader
    exit 1
}
$left = Get-LeftTabs $reader
$quit = Stop-EmptyReader $reader ($closed -contains $this)
Write-Result $true ($closed -contains $this) $quit $left $title $closed $owned $key $reader
if ($closed -contains $this) { exit $CLOSE_EXIT.closed }
if ($left) { exit $CLOSE_EXIT.'not-front' }
exit $CLOSE_EXIT.'not-found'
