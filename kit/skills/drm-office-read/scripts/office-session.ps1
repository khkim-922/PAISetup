<#
    drm-office-read 스크립트들이 함께 쓰는 오피스 세션 규칙 — 사람이 열어 둔 오피스와 문서는 건드리지 않는다. 떠 있는 앱에서 열린
    문서 하나를 전체 경로로 찾는 손도 여기 선다(입히는 손 · company-ecm 의 닫는 손이 쓴다).
    점 소싱으로 싣는다:  . (Join-Path $PSScriptRoot 'office-session.ps1') — 값 자리(office-values.ps1)는 함수를 부르기 전에 실려 있으면 된다.
    함수만 들고 실어도 아무것도 안 돈다 — 창을 훑는 C# 형은 찾기를 처음 부를 때 짓는다. 왜 이 규칙인가는 `references/DESIGN.md`
    「사람의 앱과 문서」가 든다.
    사람의 문서 세기 · 끝내기(office-end.ps1) · 새로 연 문서인가를 든 열기(office-open.ps1) · 끝 정리(office-tidy.ps1)는 씨앗의 빌린
    사본이고 여기서 싣는다 — 셋 다 함수만 들어 C# 형을 안 짓는다.
#>

. (Join-Path $PSScriptRoot 'office-end.ps1')
. (Join-Path $PSScriptRoot 'office-open.ps1')
. (Join-Path $PSScriptRoot 'office-tidy.ps1')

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
