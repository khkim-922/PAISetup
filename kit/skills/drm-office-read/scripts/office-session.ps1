<#
    drm-office-read 의 열린 문서 찾기 — 떠 있는 앱에서 열린 문서 하나를 전체 경로로 찾는 손(입히는 손 · company-ecm 의 닫는 손이 쓴다)과,
    사람이 열어 둔 오피스와 문서를 건드리지 않는 씨앗 조각(열기 · 끝내기 · 끝 정리)을 싣는 자리다. 찾기의 값은 이 머리가 든다.
    점 소싱으로 싣는다:  . (Join-Path $PSScriptRoot 'office-session.ps1') — 값 자리(office-values.ps1)는 함수를 부르기 전에 실려 있으면 된다.
    함수만 들고 실어도 아무것도 안 돈다 — 창을 훑는 C# 형은 찾기를 처음 부를 때 짓는다. 왜 이 규칙인가는 `references/DESIGN.md`
    「사람의 앱과 문서」가 든다.
    사람의 문서 세기 · 끝내기(office-end.ps1) · 새로 연 문서인가를 든 열기(office-open.ps1) · 끝 정리(office-tidy.ps1)는 씨앗의 빌린
    사본이고 여기서 싣는다 — 셋 다 함수만 들어 C# 형을 안 짓는다.
#>

. (Join-Path $PSScriptRoot 'office-end.ps1')
. (Join-Path $PSScriptRoot 'office-open.ps1')
. (Join-Path $PSScriptRoot 'office-tidy.ps1')

# 앱의 맨 위 창 class → 그 안의 문서 칸 창 class. 문서 칸에서 받는 개체가 그 앱의 창 개체다(.Application 이 앱)
$OFFICE_WINDOW_CLASS = @{ 'Word' = @('OpusApp', '_WwG'); 'Excel' = @('XLMAIN', 'EXCEL7'); 'PPT' = @('PPTFrameClass', 'mdiClass') }
# 열린 문서를 시한 안에 다시 찾는 틈(ms) — 받은 파일을 띄우는 앱이 아직 문서 목록을 못 세운 동안
$OFFICE_FIND_POLL_MS = 500
# 시한 끝의 마지막 판에 떠 있는 앱의 문서 목록을 못 받았다 — 「없다」가 아니라 「모른다」다. {0} 앱 · {1} 앱의 까닭
$OFFICE_FIND_UNREAD = ('떠 있는 {0} 의 문서 목록을 시한 안에 못 받아 그 문서가 열렸는지 모른다 — 앱이 바쁘다(칸을 고치는 중이거나 대화 ' +
                       '상자가 떠 있다). 그 앱의 일이 끝난 뒤 다시 부른다: {1}')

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
       Document }, 시한 끝까지 없으면 $null. 시한 끝의 마지막 판에 떠 있는 앱 하나라도 문서 목록을 못 받았으면 $null 이 아니라
       $OFFICE_FIND_UNREAD 로 던진다 — 그 앱에 열려 있을 수 있어 「없다」가 아니다. 찾지 못한 앱 · 문서의 참조는 놓는다. ⚠ 앱의 다른
       문서는 사람의 것이라 전체 경로가 같은 문서 하나만 다룬다 #>
    param([ValidateSet('Word', 'Excel', 'PPT')][string]$Kind, [string]$Path, [int]$WaitSeconds = 0)
    $full = [System.IO.Path]::GetFullPath($Path)
    $deadline = (Get-Date).AddSeconds($WaitSeconds)
    while ($true) {
        $unread = $null                    # 이 판에 목록을 못 받은 앱의 까닭 — 앱이 아직 뜨는 중이면 다음 판에 다시 본다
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
            } catch { $unread = $_.Exception.Message }
            Release-ComObject $documents
            if ($null -ne $match) { return @{ Application = $application; Document = $match } }
            Release-ComObject $application
        }
        if ((Get-Date) -ge $deadline) {
            if ($null -ne $unread) { throw ($OFFICE_FIND_UNREAD -f $Kind, $unread) }
            return $null
        }
        Start-Sleep -Milliseconds $OFFICE_FIND_POLL_MS
    }
}

function Test-Clean($Document) {
    <# 저장 안 된 고침이 없나 — 파워포인트는 MsoTriState(-1 참)로 답한다. 못 읽으면 고침이 있는 것으로 본다(안전한 쪽) #>
    try { return [bool]$Document.Saved } catch { return $false }
}
