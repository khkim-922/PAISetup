<#
    오피스 씨앗 — 클립보드 한 판(Invoke-ClipboardPass: 비우기 → 복사 → 그 형식이 오르기를 기다려 받기 → 비우기)과 받는 손 셋(등록 형식의
    바이트 Wait-ClipboardBytes · 비트맵을 PNG 로 Wait-ClipboardPng · 벡터 그림(EMF)의 바이트 Wait-ClipboardEmf). Win32 클립보드를 직접 여는 C# 형(DrmClipboard — 비우기 · 등록 형식 ·
    벡터 그림(EMF) · 비트맵 PNG)은 처음 부를 때 한 번 짓는다(Initialize-ClipboardType). 값은 office-com-values.ps1 이 들고, 실어도 아무것도
    안 돈다.
    ⚠ **빌려 온 자다** — 진본은 claude-config `seeds/office/office-clipboard.ps1`(같은 저장소 · 같은 판)이고,
      고침은 **진본에서 받는다** — 이 사본을 손으로 고치지 않는다.

    ⚠ 진본은 claude-config `seeds/office/office-clipboard.ps1` 한 자리다 — 받는 쪽은 스킬 drm-office-read `scripts/office-clipboard.ps1`(같은 저장소의
    빌린 사본)이다. 씨앗의 규율과 받는 꼴은 `seeds/office/README.md` 가 든다.
#>

# 클립보드는 PC 에 하나다 — 한 판은 비우고 복사하고 받고 다시 비운다. 프로세스 사이의 차례는 이 조각이 안 든다: 그 사이 다른 복사가
# 끼어들면 받는 쪽이 제 것인지 가린다(덱 패키지는 장 수로 따위). 한 프로세스 안의 여러 스레드가 함께 쓰는 판의 담도 부르는 쪽이 든다

function Initialize-ClipboardType {
    <# Win32 클립보드를 직접 여는 C# 형(DrmClipboard)을 짓는다 — 이미 있으면 안 짓는다(한 프로세스에서 여러 번 부르는 쪽이 있다).
       WinForms Clipboard 는 STA 를 요구하고 EMF 를 못 꺼낸다. 형이 하는 일: 비우기(Clear) · 벡터 그림의 바이트(EnhMetaFileBits) · 등록
       형식 하나의 바이트(Bytes) · 비트맵을 PNG 바이트로(Png). 못 열거나 그 형식이 없으면 거짓 · null. 형 짓기(이 프로세스 안) #>
    if ('DrmClipboard' -as [type]) { return }
    Add-Type -ReferencedAssemblies System.Drawing -TypeDefinition @"
using System;
using System.IO;
using System.Runtime.InteropServices;
using System.Threading;
public static class DrmClipboard {
    const uint CF_BITMAP = 2;
    const uint CF_ENHMETAFILE = 14;
    [DllImport("user32.dll")] static extern bool OpenClipboard(IntPtr owner);
    [DllImport("user32.dll")] static extern bool CloseClipboard();
    [DllImport("user32.dll")] static extern bool EmptyClipboard();
    [DllImport("user32.dll")] static extern IntPtr GetClipboardData(uint format);
    [DllImport("gdi32.dll")] static extern uint GetEnhMetaFileBits(IntPtr metafile, uint size, byte[] buffer);
    // 다른 프로세스가 잠깐 쥐고 있을 수 있어 몇 번 다시 연다.
    static bool Open() {
        for (int i = 0; i < 20; i++) { if (OpenClipboard(IntPtr.Zero)) return true; Thread.Sleep(50); }
        return false;
    }
    public static bool Clear() {
        if (!Open()) return false;
        try { return EmptyClipboard(); } finally { CloseClipboard(); }
    }
    public static byte[] EnhMetaFileBits() {
        if (!Open()) return null;
        try {
            IntPtr handle = GetClipboardData(CF_ENHMETAFILE);
            if (handle == IntPtr.Zero) return null;
            uint size = GetEnhMetaFileBits(handle, 0, null);
            if (size == 0) return null;
            byte[] bits = new byte[size];
            GetEnhMetaFileBits(handle, size, bits);
            return bits;
        } finally { CloseClipboard(); }
    }
    [DllImport("user32.dll", CharSet = CharSet.Unicode)] static extern uint RegisterClipboardFormat(string name);
    [DllImport("kernel32.dll")] static extern IntPtr GlobalLock(IntPtr memory);
    [DllImport("kernel32.dll")] static extern bool GlobalUnlock(IntPtr memory);
    [DllImport("kernel32.dll")] static extern UIntPtr GlobalSize(IntPtr memory);
    // 등록 형식 하나의 바이트 그대로 — 덱을 장째 복사한 발표 패키지(pptx) 따위. 없거나 못 풀면 null
    public static byte[] Bytes(string name) {
        if (!Open()) return null;
        try {
            IntPtr memory = GetClipboardData(RegisterClipboardFormat(name));
            if (memory == IntPtr.Zero) return null;
            int size = (int)GlobalSize(memory).ToUInt64();
            IntPtr at = size > 0 ? GlobalLock(memory) : IntPtr.Zero;
            if (at == IntPtr.Zero) return null;
            try {
                byte[] bytes = new byte[size];
                Marshal.Copy(at, bytes, 0, size);
                return bytes;
            } finally { GlobalUnlock(memory); }
        } finally { CloseClipboard(); }
    }
    // 비트맵을 PNG 바이트로 — 앱이 비트맵 · DIB 로 올린 그림(시스템이 비트맵을 지어 준다). 클립보드를 쥔 동안 베껴 지어, 닫은 뒤의 손잡이에
    // 기대지 않는다. 없으면 null
    public static byte[] Png() {
        if (!Open()) return null;
        try {
            IntPtr handle = GetClipboardData(CF_BITMAP);
            if (handle == IntPtr.Zero) return null;
            using (var image = System.Drawing.Image.FromHbitmap(handle))
            using (var stream = new MemoryStream()) {
                image.Save(stream, System.Drawing.Imaging.ImageFormat.Png);
                return stream.ToArray();
            }
        } finally { CloseClipboard(); }
    }
}
"@
}

function Invoke-ClipboardPass {
    <# 클립보드 한 판 — 비우기 → 복사(-Copy) → 받기(-Take 의 답을 낸다) → 비우기. 못 비우면 복사 전에 $CLIP_CLEAR_FAILED 로 던진다 —
       남의 것이나 앞 판의 것을 제 것으로 받는다. 복사 · 받기가 던지면 그대로 던진다(부르는 쪽이 메모리 부족 따위를 가른다). 끝의 비우기는
       늘 한다 — 복사한 문서 조각이 사람의 붙여넣기로 새지 않게. ⚠ 받은 것을 쉼표로 감싸 낸다 — 바이트 열을 그대로 내면 PowerShell 이
       바이트마다 풀어 낸다. 클립보드 #>
    param([scriptblock]$Copy, [scriptblock]$Take)
    Initialize-ClipboardType
    if (-not [DrmClipboard]::Clear()) { throw $CLIP_CLEAR_FAILED }
    try {
        [void](& $Copy)
        $taken = & $Take
        if ($null -eq $taken) { return $null }
        return , $taken
    } finally { [void][DrmClipboard]::Clear() }
}

function Wait-ClipboardData {
    <# -Read 가 답을 낼 때까지 -PollMs 틈으로 묻고 그 답을 낸다 — 앱은 복사한 것을 늦게 올리기도 한다. -TimeoutMs 안에 안 오르면 $null.
       ⚠ -Read 는 바이트 열을 쉼표로 감싸 내고, 없으면 아무것도 안 낸다 — 감싸지 않은 열은 바이트마다 풀리고, 감싼 $null 은 「답이 있다」로
       읽힌다. 셈(-Read 가 바깥에 닿는다) #>
    param([scriptblock]$Read, [int]$TimeoutMs, [int]$PollMs)
    $watch = [Diagnostics.Stopwatch]::StartNew()
    while ($true) {
        $got = & $Read
        if ($null -ne $got) { return , $got }
        if ($watch.ElapsedMilliseconds -ge $TimeoutMs) { return $null }
        Start-Sleep -Milliseconds $PollMs
    }
}

function Wait-ClipboardBytes {
    <# 클립보드에 등록 형식 -Format 의 바이트가 오르기를 -TimeoutMs 안에서 -PollMs 틈으로 기다려 낸다(덱을 장째 복사한 발표 패키지 따위).
       안 오르면 $null. 클립보드 #>
    param([string]$Format, [int]$TimeoutMs, [int]$PollMs)
    Initialize-ClipboardType
    Wait-ClipboardData -Read { $bytes = [DrmClipboard]::Bytes($Format); if ($null -ne $bytes) { , $bytes } } -TimeoutMs $TimeoutMs -PollMs $PollMs   # 문으로 부른다 — 괄호로 받아 내면 바이트 열이 풀린다
}

function Wait-ClipboardPng {
    <# 클립보드에 비트맵이 오르기를 -TimeoutMs 안에서 -PollMs 틈으로 기다려 PNG 바이트로 낸다 — 앱이 그림을 비트맵 · DIB 로 올리는 복사
       (엑셀 CopyPicture 의 비트맵 꼴 · 파워포인트 도형 Copy 따위). 벡터 그림(EMF)만 올리는 복사는 안 받는다. 안 오르면 $null. 클립보드 #>
    param([int]$TimeoutMs, [int]$PollMs)
    Initialize-ClipboardType
    Wait-ClipboardData -Read { $png = [DrmClipboard]::Png(); if ($null -ne $png) { , $png } } -TimeoutMs $TimeoutMs -PollMs $PollMs   # 문으로 부른다 — 괄호로 받아 내면 바이트 열이 풀린다
}

function Wait-ClipboardEmf {
    <# 클립보드에 벡터 그림(EMF)이 오르기를 -TimeoutMs 안에서 -PollMs 틈으로 기다려 그 바이트로 낸다 — 앱이 그림을 EMF 로 올리는 복사
       (엑셀 CopyPicture 의 그림 꼴 · 워드 CopyAsPicture 따위). 비트맵만 올리는 복사는 안 받는다. 안 오르면 $null. 클립보드 #>
    param([int]$TimeoutMs, [int]$PollMs)
    Initialize-ClipboardType
    Wait-ClipboardData -Read { $bits = [DrmClipboard]::EnhMetaFileBits(); if ($null -ne $bits) { , $bits } } -TimeoutMs $TimeoutMs -PollMs $PollMs   # 문으로 부른다 — 괄호로 받아 내면 바이트 열이 풀린다
}
