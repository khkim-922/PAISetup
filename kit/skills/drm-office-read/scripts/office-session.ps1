<#
    drm-office-read 스크립트들이 함께 쓰는 오피스 세션 규칙 — 사람이 열어 둔 오피스와 문서는 건드리지 않는다. 떠 있는 앱에서 열린
    문서 하나를 전체 경로로 찾는 손도 여기 선다(입히는 손 · company-ecm 의 닫는 손이 쓴다).
    점 소싱으로 싣는다:  . (Join-Path $PSScriptRoot 'office-session.ps1') — 값 자리(office-values.ps1)는 함수를 부르기 전에 실려 있으면 된다.
    함수만 들고 실어도 아무것도 안 돈다 — 창을 훑는 C# 형은 찾기를 처음 부를 때 짓는다. 왜 이 규칙인가는 `references/DESIGN.md`
    「사람의 앱과 문서」가 든다.
#>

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

# 오피스 창마다 문서 칸의 앱 개체를 받는 C# — Get-RunningOfficeApps 가 처음 부를 때 짓는다
$OFFICE_WINDOWS_SOURCE = @'
using System;
using System.Collections.Generic;
using System.Runtime.InteropServices;
using System.Text;
namespace DrmRead {
    public static class OfficeWindows {
        delegate bool EnumProc(IntPtr hwnd, IntPtr param);
        [DllImport("user32.dll")] static extern bool EnumWindows(EnumProc proc, IntPtr param);
        [DllImport("user32.dll")] static extern bool EnumChildWindows(IntPtr parent, EnumProc proc, IntPtr param);
        [DllImport("user32.dll", CharSet = CharSet.Unicode)] static extern int GetClassName(IntPtr hwnd, StringBuilder name, int size);
        [DllImport("oleacc.dll")] static extern int AccessibleObjectFromWindow(IntPtr hwnd, uint id, ref Guid iid,
            [MarshalAs(UnmanagedType.IDispatch)] out object found);
        const uint OBJID_NATIVEOM = 0xFFFFFFF0;
        static string ClassOf(IntPtr hwnd) { var s = new StringBuilder(256); GetClassName(hwnd, s, 256); return s.ToString(); }
        // 맨 위 창 class 가 frame 인 창마다, class 가 pane 인 첫 자식 창의 개체 하나
        public static object[] Find(string frame, string pane) {
            var found = new List<object>();
            EnumWindows((top, _) => {
                if (ClassOf(top) != frame) return true;
                EnumChildWindows(top, (child, __) => {
                    if (ClassOf(child) != pane) return true;
                    Guid iid = new Guid("00020400-0000-0000-C000-000000000046");   // IDispatch
                    object o;
                    if (AccessibleObjectFromWindow(child, OBJID_NATIVEOM, ref iid, out o) == 0 && o != null) { found.Add(o); return false; }
                    return true;
                }, IntPtr.Zero);
                return true;
            }, IntPtr.Zero);
            return found.ToArray();
        }
    }
}
'@

function Get-RunningOfficeApps {
    <# 그 앱의 떠 있는 인스턴스들 — 창에서 받은 것과 ROT 의 것. 같은 앱이 둘로 들 수 있지만 찾는 쪽이 문서를 찾으면 거기서 멈춘다.
       ⚠ 셸이 띄운 오피스는 포커스를 잃기 전까지 ROT 에 안 올라 GetActiveObject 가 못 본다 — 그래서 오피스 창마다
       AccessibleObjectFromWindow(OBJID_NATIVEOM)로 앱을 받는다 #>
    param([ValidateSet('Word', 'Excel', 'PPT')][string]$Kind)
    if (-not ('DrmRead.OfficeWindows' -as [type])) { Add-Type -TypeDefinition $OFFICE_WINDOWS_SOURCE }
    $apps = @()
    $classes = $OFFICE_WINDOW_CLASS[$Kind]
    foreach ($window in @([DrmRead.OfficeWindows]::Find($classes[0], $classes[1]))) {
        try { $apps += $window.Application } catch { }
        Release-ComObject $window
    }
    try { $apps += [Runtime.InteropServices.Marshal]::GetActiveObject($OFFICE_COM_NAME[$Kind]) } catch { }
    return $apps
}

function Find-OpenDocument {
    <# 떠 있는 그 앱에서 전체 경로가 $Path 인 열린 문서를 $WaitSeconds 안에 찾는다(0 이면 한 번만 본다) — 찾으면 @{ Application;
       Document }, 못 찾으면 $null. 찾지 못한 앱 · 문서의 참조는 놓는다. ⚠ 앱의 다른 문서는 사람의 것이라 전체 경로가 같은 문서 하나만
       다룬다 #>
    param([ValidateSet('Word', 'Excel', 'PPT')][string]$Kind, [string]$Path, [int]$WaitSeconds = 0)
    $full = [System.IO.Path]::GetFullPath($Path)
    $deadline = (Get-Date).AddSeconds($WaitSeconds)
    while ($true) {
        foreach ($application in @(Get-RunningOfficeApps -Kind $Kind)) {
            $match = $null
            $documents = $null
            try {
                $documents = Get-OpenDocuments -Application $application -Kind $Kind
                foreach ($doc in $documents) {
                    $name = ''
                    try { $name = [System.IO.Path]::GetFullPath([string]$doc.FullName) } catch { }
                    if ($name -and [string]::Equals($name, $full, [StringComparison]::OrdinalIgnoreCase)) { $match = $doc; break }
                    Release-ComObject $doc
                }
            } catch { }   # 앱이 아직 뜨는 중이면 목록이 안 선다 — 다음 판에 다시 본다
            Release-ComObject $documents
            if ($null -ne $match) { return @{ Application = $application; Document = $match } }
            Release-ComObject $application
        }
        if ((Get-Date) -ge $deadline) { return $null }
        Start-Sleep -Milliseconds $OFFICE_FIND_POLL_MS
    }
}

function Test-Clean($Document) {
    <# 저장 안 된 고침이 없나 — 파워포인트는 MsoTriState(-1 참)로 답한다. 못 읽으면 고침이 있는 것으로 본다(안전한 쪽) #>
    try { return [bool]$Document.Saved } catch { return $false }
}

function Open-OwnedDocument {
    <# $Open 으로 문서를 열고, 열기 전후 $Collection 의 수로 새로 연 것인지 가린다. 새로 열었으면 Owned 가 참 —
       사람이 이미 연 문서를 돌려받았으면 거짓이고, 그 문서에는 Saved 를 안 찍는다. 수를 하나라도 못 받았으면($null — 아래 「사람의 문서」
       머리의 ⚠) 새로 열었다고 못 하니 거짓이다(안전한 쪽 — 남은 숨은 문서는 정리할 수 있지만 닫힌 사람의 고침은 못 되돌린다) #>
    param([ValidateSet('Word', 'Excel', 'PPT')][string]$Kind, $Collection, [scriptblock]$Open)
    $before = $Collection.Count
    $doc = & $Open
    $after = $Collection.Count
    $owned = ($null -ne $before -and $null -ne $after -and [int]$after -gt [int]$before)
    if ($owned) { try { $doc.Saved = $true } catch { } }
    return [pscustomobject]@{ Kind = $Kind; Document = $doc; Owned = $owned }
}

function Close-OwnedDocument($Session) {
    <# 새로 연 문서만 저장하지 않고 닫는다. 사람의 문서는 COM 참조만 놓는다 #>
    if (-not $Session -or $null -eq $Session.Document) { return }
    if ($Session.Owned) {
        try { $Session.Document.Saved = $true } catch { }
        if ($Session.Kind -eq 'PPT') { try { $Session.Document.Close() } catch { } }      # 인자가 없다
        else { try { $Session.Document.Close($false) } catch { } }                        # SaveChanges=$false
    }
    Release-ComObject $Session.Document
    $Session.Document = $null
}

function Assert-WordPdfQuiet($App) {
    <# 워드로 PDF 를 열기 전에 부른다 — 변환 안내창을 끄는 값이 없으면 던진다(숨은 워드가 그 창에 갇혀 멈춘다).
       그 값은 사람의 워드 동작도 바꾸므로 심지 않고 알린다 #>
    $version = '16.0'
    try { $version = [string]$App.Version } catch { }
    $key = "HKCU:\Software\Microsoft\Office\$version\Word\Options"
    $value = $null
    try { $value = (Get-ItemProperty -LiteralPath $key -Name DisableConvertPdfWarning -ErrorAction Stop).DisableConvertPdfWarning } catch { }
    if ($value -ne 1) {
        throw ("이 PC 는 워드의 PDF 변환 안내창이 안 꺼져 있다 — 숨은 워드가 그 창에 갇혀 멈추므로 열지 않았다. " +
               "PAISetup 설치를 다시 돌리면(로그온 자동 실행도) 그 값을 1 로 둔다. 아니면 $key 의 DisableConvertPdfWarning 을 " +
               "1 로 두거나, 워드로 PDF 를 한 번 열어 「이 메시지를 다시 표시 안 함」을 체크한다.")
    }
}

function Test-RecoveryEntry {
    <# 복구 항목 하나(값 이름 · 값 바이트)가 $FileNames 의 파일 것인가 — 값 이름이나 값(UTF-16 글)에 그 파일 이름이 들었나로 가린다.
       글자 그대로 견준다 — 파일 이름의 「[ ]」 가 와일드카드로 읽히면 다른 파일의 항목이 걸린다 #>
    param([string]$EntryName, [byte[]]$EntryBytes, [string[]]$FileNames)
    $entryText = ''
    if ($EntryBytes) { try { $entryText = [System.Text.Encoding]::Unicode.GetString($EntryBytes) } catch { } }
    foreach ($fileName in $FileNames) {
        if (-not $fileName) { continue }
        if ($EntryName.IndexOf($fileName, [StringComparison]::OrdinalIgnoreCase) -ge 0) { return $true }
        if ($entryText.IndexOf($fileName, [StringComparison]::OrdinalIgnoreCase) -ge 0) { return $true }
    }
    return $false
}

function Clear-OwnedRecovery {
    <# 오피스가 죽으며 남긴 복구 기록($OFFICE_RECOVERY_KEYS — 문서 복구 · 시작 항목) 가운데 $Paths 의 파일 것만 지운다 — 같은 자리에 사람의
       복구 자료가 있다. 시작 항목이 남으면 다음에 그 파일을 열 때 워드가 숨은 「그래도 여시겠습니까」 창에 묶인다. 오피스의 모든 판을 훑고,
       못 읽거나 못 지운 항목은 건너뛴다(던지지 않는다) #>
    param([string[]]$Paths = @())
    $ownedNames = @($Paths | Where-Object { $_ } | ForEach-Object { Split-Path -Path $_ -Leaf })
    if ($ownedNames.Count -eq 0) { return }
    $officeVersions = @(Get-ChildItem -Path 'HKCU:\Software\Microsoft\Office' -ErrorAction SilentlyContinue |
                        Where-Object { $_.PSChildName -match '^\d+\.\d+$' })
    foreach ($officeVersion in $officeVersions) {
        foreach ($appKey in @('PowerPoint', 'Word', 'Excel')) {
            foreach ($recoveryName in $OFFICE_RECOVERY_KEYS) {
                $recoveryKey = "HKCU:\Software\Microsoft\Office\$($officeVersion.PSChildName)\$appKey\Resiliency\$recoveryName"
                if (-not (Test-Path -LiteralPath $recoveryKey)) { continue }
                try {
                    $recoveryItem = Get-Item -LiteralPath $recoveryKey -ErrorAction SilentlyContinue
                    if (-not $recoveryItem) { continue }
                    foreach ($valueName in $recoveryItem.GetValueNames()) {
                        $valueBytes = $null
                        try { $valueBytes = [byte[]]$recoveryItem.GetValue($valueName) } catch { }
                        if (Test-RecoveryEntry -EntryName $valueName -EntryBytes $valueBytes -FileNames $ownedNames) {
                            Remove-ItemProperty -LiteralPath $recoveryKey -Name $valueName -Force -ErrorAction SilentlyContinue
                        }
                    }
                } catch { }
            }
        }
    }
}

# ── 사람의 문서 — 앱을 끌지 가르는 「사람의 문서가 남았나」의 한 자리 ────────────────────────────────────────
# 사람의 문서 = 창이 하나라도 보이는 문서 + 보호된 보기 창. 두 끝이 한 정의에 든다:
#  · 엑셀은 시작 폴더의 개인 매크로 통합 문서(PERSONAL.XLSB 따위)를 창을 숨겨 싣는다 — 사람이 셸로 띄운 엑셀에서 그것까지 세면 사람이 연
#    문서가 다 닫혀도 앱이 영영 안 꺼진다. 그래서 엑셀은 창이 보이는 통합 문서만 센다(워드 · 파워포인트에는 그런 숨은 문서가 없어 모음의 수다)
#  · 보호된 보기(인터넷에서 받은 파일 · 메일 첨부)로 열린 창은 문서 모음에 안 든다 — 세지 않으면 사람이 보던 창이 앱째 사라진다
# 앱을 끄는 손(Exit-OfficeApp · 스킬 company-ecm 의 닫는 손)은 다 이 정의로 센다
# ⚠ 속성 받기가 지면 PowerShell 은 던지지 않고 $null 을 준다(COM 도 같다 — 메서드만 던진다). $null 의 Count 는 0 이라 catch 로만 지키면 못 센
#   모음이 「0 개」로 읽혀 사람의 문서가 남은 앱을 끈다 — 모음 · 창 상태는 받은 값이 $null 인가로 「못 셌다」를 가른다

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

function Exit-OfficeApp {
    <# 남은 사람의 문서(Measure-PersonDocuments)가 없고 사람이 쓰던 파워포인트에 붙은 것이 아닐 때만 끈다. 끄지 않았으면 거짓을 돌려준다.
       문서가 남았거나 못 세어 살려 두는 워드 · 엑셀은 보이게 해 둔다 — 숨긴 채 띄운 앱이라 사람의 문서가 그 안에서 숨은 채 남는다 #>
    param($App, [ValidateSet('Word', 'Excel', 'PPT')][string]$Kind, [bool]$WasRunning = $false)
    if ($null -eq $App) { return $false }
    $open = Measure-PersonDocuments -Application $App -Kind $Kind
    # 못 셌으면(-1) 안 끈다 — 남은 숨은 앱은 정리할 수 있지만 닫힌 사람의 문서는 못 되돌린다
    $quit = ($open -eq 0) -and -not ($Kind -eq 'PPT' -and $WasRunning)
    if ($quit) {
        try { $App.Quit() } catch { }
    } elseif ($open -ne 0 -and $Kind -ne 'PPT') {
        # 숨은 앱에 남은 문서는 사람이 보지도 닫지도 저장하지도 못한다 — 못 센 판(-1)도 문서가 남았을 수 있어 보이게 한다. 파워포인트는
        # 숨기기를 거부해 창이 이미 보인다
        try { if (-not $App.Visible) { $App.Visible = $true } } catch { }
    }
    Release-ComObject $App
    return $quit
}
