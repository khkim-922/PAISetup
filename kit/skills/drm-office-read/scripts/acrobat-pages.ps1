<#
    감긴 PDF 의 고른 쪽을 따로 띄운 Acrobat 창에 그려 쪽만 잘라 그림으로 받는다 — 뜨기 · 응답 · 그리기를 몇 초씩 기다리나, 쪽이 통째로 드는 확대, 쪽 일부만 받혔다 · 그런 쪽이 없다는 말이 여기서 정해지고, 그림의 글을 읽는 것은
    `ocr-image` 가 한다. 판독 손(read-scan.ps1)과 그림 뜨는 입구 둘(capture_pages.ps1 의 PDF 쪽 · capture_slides.ps1 의 그림 견줌)이 함께 빌린다 — 제 값을 머리에 든다. 바깥은 이 판이 /n 으로 띄운
    Acrobat 프로세스 나무와 그 창이다 — 사람이 연 Acrobat 창은 안 건드린다. 실어도 아무것도 안 돈다 — 형은 처음 부를 때(Initialize-ScanTypes) 한 번 짓는다. 앞 조각에서 읽는 이름: 바탕(office-base.ps1)이 싣는 씨앗
    office-job.ps1 의 [DrmRead.Job](띄운 Acrobat 을 판의 Job 에 넣는다). 왜 이 길인가 · 깨지기 쉬운 자리는 references/DESIGN.md 「스캔본 쪽 판독」이 든다.
#>

# ── 값 — Acrobat 창 · 기다림 · 쪽 자르기 ──────────────────────────────────────────────────────
# 리더 실행 파일 — App Paths 의 이름(차례대로), Program Files 아래 찾을 폴더
$ACROBAT_EXE_NAMES = @('AcroRd32.exe', 'Acrobat.exe')
$ACROBAT_PROGRAM_DIR = 'Adobe'
# 이 판이 띄운 Acrobat 의 프로세스 나무로 셀 이름 — 띄운 프로세스와 그 자손 가운데 이 이름만 끝낸다
$ACROBAT_PROCESS_NAMES = @('AcroRd32', 'Acrobat', 'AcroCEF', 'RdrCEF', 'AdobeCollabSync')
# 창 — 문서 틀 창의 클래스 · 문서 칸(쪽을 그리는 칸)의 이름 · 쪽 칸과 확대 칸의 클래스(Win32 편집 칸 — 바꿀 때마다 Acrobat 이 새로 짓는다)
$ACROBAT_FRAME_CLASS = 'AcrobatSDIWindow'
$ACROBAT_PAGE_VIEW = 'AVPageView'
$ACROBAT_EDIT_CLASS = 'Edit'
# 알림 창의 클래스 — 없는 쪽을 열라 하면 Acrobat 이 이 창으로 알린다
$DIALOG_CLASS = '#32770'
# 열기 인자 — /n 은 사람이 연 Acrobat 에 붙지 않고 따로 뜬 판, /A 의 page · zoom 은 고른 쪽과 확대율(%)이다. view=Fit 은 따로 뜬 판에서 안 먹는다
$ACROBAT_OPEN_ARGS = '/n /A "{0}" "{1}"'
$ACROBAT_OPEN_PAGE = 'page={0}'
$ACROBAT_OPEN_PAGE_ZOOM = 'page={0}&zoom={1}'
# 기다림의 한도(초) — 감긴 큰 파일은 Fasoo 가 풀고 첫 쪽을 그리는 데 오래 걸린다. 쪽을 그리는 동안과 띄운 뒤 한 번 Acrobat 은 한동안 메시지를 안 받는다
$ACROBAT_OPEN_SEC = 180  # 감긴 PDF 가 Acrobat 에 열리기를 기다리는 한도(초)
$ACROBAT_BUSY_SEC = 120  # Acrobat 이 응답하지 않을 때 기다리는 한도(초)
$ACROBAT_SETTLE_SEC = 30  # 쪽이 넘어가고 그림이 멎기를 기다리는 한도(초)
$ACROBAT_EXIT_SEC = 60  # 띄운 Acrobat 이 꺼지기를 기다리는 한도(초)
$ACROBAT_RESEND_SEC = 5
# 응답을 묻는 한 번의 한도 · 다시 보는 틈(ms)
$ACROBAT_PING_MS = 1000
$ACROBAT_POLL_MS = 400
# 쪽 칸에 넣은 값이 그대로 남아 있으면 받은 것으로 치기까지의 틈(ms) — 쪽 칸은 넣은 글과 받은 꼴이 같아, 이 틈 동안 Acrobat 이 칸을 새로
# 지으면(받았다) 그 새 칸으로 가른다
$ACROBAT_EDIT_GRACE_MS = 1500
# PrintWindow — 창이 앞에 없어도 DWM 이 그린 그대로 받는 깃발 · 한 번의 한도(ms)
$PW_RENDERFULLCONTENT = 2
$ACROBAT_CAPTURE_MS = 120000
# 창 띄우기 · 보이기 — 앞에 안 띄우고 최소화로 청한다(앱이 따르는지는 앱 몫) · 최소화로 떴으면 앞에 안 띄우고 되살린다
$SW_SHOWMINNOACTIVE = 7
$SW_SHOWNOACTIVATE = 4
# 문서 칸에 보내는 키 — End 는 마지막 쪽으로 간다(쪽 수를 읽는 데 쓴다)
$VK_END = 0x23
# 확대율 — 재는 확대(차례로 써서 쪽이 통째로 든 첫 확대에서 쪽 크기를 픽셀로 잰다) · 쓸 수 있는 폭
$SCAN_PROBE_ZOOMS = @(50, 25)
$SCAN_ZOOM_MIN = 10  # 쪽을 창에 맞출 때 쓰는 확대율의 아래 끝(%)
$SCAN_ZOOM_MAX = 400  # 쪽을 창에 맞출 때 쓰는 확대율의 위 끝(%)
# 쪽을 맞출 때 문서 칸 아래에 남기는 띠(96 dpi 기준 픽셀 · 화면 배율만큼 늘린다)와 둘레 여백 — 떠 있는 Acrobat 도구 막대가 문서 칸 아래를
# 덮는 판이 있어, 쪽 끝이 그 밑에 깔리면 끝 줄이 깨진다
$SCAN_BOTTOM_BAND_PX = 96  # 쪽 끝 줄이 Acrobat 도구 막대에 안 가리게 아래에 비우는 픽셀(배율 100% 기준)
$SCAN_EDGE_PX = 16
# 쪽 자르기 — 바탕 줄로 볼 밝기 폭 · 바탕 색과 같다고 볼 차 · 종이처럼 흰 바탕은 바탕으로 안 친다(쪽 안 여백을 잘못 본 것이다)
$SCAN_BG_SPREAD = 6
$SCAN_BG_NEAR = 8
$SCAN_BG_MAX = 238
# 쪽이 통째인가 — 상태 막대의 쪽 크기 글(「210 x 297 밀리미터」)에서 읽은 세로/가로 비와 자른 쪽의 비가 이만큼 안에서 맞으면 통째다
$PAGE_SIZE_PATTERN = '([\d.,]+)\s*x\s*([\d.,]+)\s*\S+'
$SCAN_ASPECT_SLACK = 0.03
# 그림이 멎었다고 보는 두 그림의 차(64x64 밝기 평균 차 · 0~255) — Acrobat 쪽(Wait-ScanSettled)과 슬라이드쇼 장(capture_slides)이 함께 쓴다
$SHOT_STILL_DIFF = 0.3
# 말
$SCAN_NO_ACROBAT = 'Acrobat(Reader) 실행 파일을 못 찾았다 — 스캔본 판독은 Acrobat 창에 그린 쪽을 받는다. 찾아본 곳: {0}'
$SCAN_OPEN_TIMEOUT = 'Acrobat 문서 창이 {0} 초 안에 안 섰다{1}'
$SCAN_DIALOG = 'Acrobat 이 알림 창을 띄웠다(닫았다): {0} — 대개 없는 쪽이다. 쪽 수는 사람이 Acrobat 에서 본 「N / 전체」 로 다시 묻는다'
$SCAN_BUSY = 'Acrobat 창이 {0} 초 동안 응답하지 않는다'
$SCAN_NO_VIEW = 'Acrobat 창에 문서 칸({0})이 없다'
$SCAN_CAPTURE_FAILED = 'Acrobat 창을 그림으로 못 받았다: {0}'
$SCAN_ZOOM_MISSED = '확대 칸이 {0}% 에 안 섰다(지금 {1}) — Acrobat 이 확대 바꾸기를 안 받았다'
$SCAN_NO_PAGE_COUNT = '이 Acrobat 은 쪽 수를 못 읽는다(쪽 칸이 Win32 로 안 잡히는 새 화면) — -Pages "<쪽>,<쪽>" 로 쪽을 골라 부른다'
$SCAN_FIT_FAILED = '쪽 크기를 못 쟀다 — 확대 {0}% 어디서도 쪽이 문서 칸에 통째로 안 들었다(쪽 둘레의 바탕이 안 보인다)'
$SCAN_PAGE_MISSED = '쪽 칸이 {0} 에 안 섰다(지금 {1}) — 그 쪽이 없거나 Acrobat 이 쪽 옮기기를 안 받았다'
$SCAN_PAGE_PARTIAL = '쪽 {0} 은 쪽 일부만 받혔다 — 문서 칸이 쪽을 다 못 담았다. 판독 글에 빠진 줄이 있을 수 있어 쪽 그림을 본다'
$SCAN_BLANK_SHOT = '쪽 {0} 의 그림이 한 색이다 — 창이 화면 밖이거나 가려져 검게 받혔을 수 있다'

$SCAN_TYPES_SOURCE = @'
using System;
using System.Collections.Generic;
using System.Drawing;
using System.Drawing.Imaging;
using System.Runtime.InteropServices;
using System.Text;
using System.Threading;

namespace DrmScan {
public static class Win {
  public delegate bool EnumProc(IntPtr h, IntPtr l);
  [DllImport("user32.dll")] static extern bool EnumWindows(EnumProc p, IntPtr l);
  [DllImport("user32.dll")] static extern bool EnumChildWindows(IntPtr h, EnumProc p, IntPtr l);
  [DllImport("user32.dll")] static extern uint GetWindowThreadProcessId(IntPtr h, out uint pid);
  [DllImport("user32.dll", CharSet = CharSet.Unicode)] static extern int GetWindowText(IntPtr h, StringBuilder s, int n);
  [DllImport("user32.dll", CharSet = CharSet.Unicode)] static extern int GetClassName(IntPtr h, StringBuilder s, int n);
  [DllImport("user32.dll")] public static extern bool IsWindowVisible(IntPtr h);
  [DllImport("user32.dll")] public static extern bool IsWindow(IntPtr h);
  [DllImport("user32.dll")] public static extern bool IsIconic(IntPtr h);
  [DllImport("user32.dll")] public static extern IntPtr GetForegroundWindow();
  [DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr h);
  [DllImport("user32.dll")] public static extern bool ShowWindow(IntPtr h, int cmd);
  [DllImport("user32.dll")] static extern bool GetWindowRect(IntPtr h, out RECT r);
  [DllImport("user32.dll")] static extern bool SetWindowPos(IntPtr h, IntPtr after, int x, int y, int cx, int cy, uint f);
  [DllImport("user32.dll")] static extern bool PrintWindow(IntPtr h, IntPtr hdc, uint f);
  [DllImport("user32.dll")] static extern bool PostMessage(IntPtr h, uint m, IntPtr w, IntPtr l);
  [DllImport("user32.dll", CharSet = CharSet.Unicode)] static extern IntPtr SendMessageTimeout(IntPtr h, uint m, IntPtr w, StringBuilder l, uint f, uint ms, out IntPtr r);
  [DllImport("user32.dll", CharSet = CharSet.Unicode, EntryPoint = "SendMessageTimeoutW")] static extern IntPtr SendMessageTimeoutS(IntPtr h, uint m, IntPtr w, string l, uint f, uint ms, out IntPtr r);
  [DllImport("user32.dll")] static extern IntPtr SetProcessDpiAwarenessContext(IntPtr v);
  [DllImport("user32.dll")] static extern bool SetProcessDPIAware();
  [DllImport("user32.dll")] static extern uint GetDpiForWindow(IntPtr h);
  [DllImport("kernel32.dll", CharSet = CharSet.Unicode, SetLastError = true)]
  static extern bool CreateProcessW(string app, StringBuilder cmd, IntPtr pa, IntPtr ta, bool inherit, uint flags, IntPtr env, string dir, ref STARTUPINFO si, out PROCESS_INFORMATION pi);
  [DllImport("kernel32.dll")] static extern bool CloseHandle(IntPtr h);
  [StructLayout(LayoutKind.Sequential)] struct RECT { public int L, T, R, B; }
  [StructLayout(LayoutKind.Sequential, CharSet = CharSet.Unicode)] struct STARTUPINFO {
    public int cb; public string lpReserved; public string lpDesktop; public string lpTitle;
    public int dwX, dwY, dwXSize, dwYSize, dwXCountChars, dwYCountChars, dwFillAttribute, dwFlags;
    public short wShowWindow, cbReserved2; public IntPtr lpReserved2, hStdInput, hStdOutput, hStdError; }
  [StructLayout(LayoutKind.Sequential)] struct PROCESS_INFORMATION { public IntPtr hProcess, hThread; public int dwProcessId, dwThreadId; }

  // 창의 좌표 · 그림 크기를 실제 픽셀로 받는다 — 안 그러면 배율이 100 % 가 아닌 화면에서 창 크기와 PrintWindow 그림이 어긋난다
  public static void DpiAware() {
    try { if (SetProcessDpiAwarenessContext(new IntPtr(-4)) != IntPtr.Zero) return; } catch { }
    try { SetProcessDPIAware(); } catch { }
  }
  public static uint Dpi(IntPtr h) { try { return GetDpiForWindow(h); } catch { return 0; } }
  public static List<IntPtr> Tops() { var l = new List<IntPtr>(); EnumWindows((h, x) => { l.Add(h); return true; }, IntPtr.Zero); return l; }
  public static List<IntPtr> Kids(IntPtr p) { var l = new List<IntPtr>(); EnumChildWindows(p, (h, x) => { l.Add(h); return true; }, IntPtr.Zero); return l; }
  public static string Text(IntPtr h) { var s = new StringBuilder(512); GetWindowText(h, s, 512); return s.ToString(); }
  public static string Class(IntPtr h) { var s = new StringBuilder(256); GetClassName(h, s, 256); return s.ToString(); }
  public static int Pid(IntPtr h) { uint p; GetWindowThreadProcessId(h, out p); return (int)p; }
  public static int[] Rect(IntPtr h) { RECT r; GetWindowRect(h, out r); return new int[] { r.L, r.T, r.R - r.L, r.B - r.T }; }

  // 창이 메시지를 받는지 — 바쁜 창에 PrintWindow · WM_GETTEXT 를 보내면 부른 쪽도 같이 멈춘다
  public static bool Responsive(IntPtr h, uint ms) { IntPtr r; return SendMessageTimeoutS(h, 0, IntPtr.Zero, null, 0x0002, ms, out r) != IntPtr.Zero; }
  public static string GetText(IntPtr h, uint ms) {
    var s = new StringBuilder(256); IntPtr r;
    return SendMessageTimeout(h, 0x000D, new IntPtr(256), s, 0x0002, ms, out r) == IntPtr.Zero ? null : s.ToString(); }
  // 편집 칸에 글을 넣고 Enter — 앞에 안 띄운 창에도 간다(키 입력은 앞 창으로 가서 안 쓴다)
  public static bool SetTextEnter(IntPtr h, string t, uint ms) {
    IntPtr r; if (SendMessageTimeoutS(h, 0x000C, IntPtr.Zero, t, 0x0002, ms, out r) == IntPtr.Zero) return false;
    PostMessage(h, 0x0100, new IntPtr(0x0D), new IntPtr(0x001C0001));
    PostMessage(h, 0x0102, new IntPtr(0x0D), new IntPtr(0x001C0001));
    PostMessage(h, 0x0101, new IntPtr(0x0D), new IntPtr(unchecked((int)0xC01C0001)));
    return true; }
  public static void PostClose(IntPtr h) { PostMessage(h, 0x0010, IntPtr.Zero, IntPtr.Zero); }
  // 키 하나를 그 창에 보낸다(앞에 안 띄운다) — 문서 칸은 보낸 End 로 마지막 쪽에 간다
  public static void PostKey(IntPtr h, int vk) {
    PostMessage(h, 0x0100, new IntPtr(vk), new IntPtr(0x00000001));
    PostMessage(h, 0x0101, new IntPtr(vk), new IntPtr(unchecked((int)0xC0000001))); }
  [DllImport("user32.dll")] static extern int GetDlgCtrlID(IntPtr h);
  [DllImport("user32.dll")] static extern IntPtr GetDlgItem(IntPtr h, int id);
  [DllImport("user32.dll")] static extern IntPtr SendMessageTimeout(IntPtr h, uint m, IntPtr w, IntPtr l, uint f, uint ms, out IntPtr r);
  // 알림 창의 기본 단추를 누른다 — Acrobat 의 알림은 제 대화 상자라 WM_CLOSE · 취소 명령을 안 받는다. 기본 단추(DM_GETDEFID)가 없으면 첫 보이는
  // 단추다. 단추의 BN_CLICKED 를 대화 상자에 보낸다(앞에 안 띄운다). 내는 것: 누른 단추가 있었나
  public static bool PressDefault(IntPtr dlg, uint ms) {
    IntPtr r; IntPtr btn = IntPtr.Zero; int id = 0;
    if (SendMessageTimeout(dlg, 0x0400, IntPtr.Zero, IntPtr.Zero, 0x0002, ms, out r) != IntPtr.Zero && ((r.ToInt64() >> 16) & 0xFFFF) == 0x534B) {
      id = (int)(r.ToInt64() & 0xFFFF); btn = GetDlgItem(dlg, id); }
    if (btn == IntPtr.Zero || !IsWindowVisible(btn)) {
      foreach (var k in Kids(dlg)) { if (Class(k) == "Button" && IsWindowVisible(k) && Text(k).Length > 0) { btn = k; id = GetDlgCtrlID(k); break; } } }
    if (btn == IntPtr.Zero) return false;
    PostMessage(dlg, 0x0111, new IntPtr(id & 0xFFFF), btn); return true; }
  public static void Move(IntPtr h, int x, int y, int w, int hh) { SetWindowPos(h, IntPtr.Zero, x, y, w, hh, 0x0010 | 0x0004); }       // NOACTIVATE|NOZORDER
  public static void MoveToBottom(IntPtr h, int x, int y, int w, int hh) { SetWindowPos(h, new IntPtr(1), x, y, w, hh, 0x0010); }  // HWND_BOTTOM · NOACTIVATE

  // 띄운다 — wShowWindow 로 「앞에 안 띄우고 최소화」를 청한다. 내는 것: 프로세스 Id
  public static int Launch(string exe, string args, short show) {
    var si = new STARTUPINFO(); si.cb = Marshal.SizeOf(typeof(STARTUPINFO)); si.dwFlags = 0x1; si.wShowWindow = show;
    PROCESS_INFORMATION pi; var cmd = new StringBuilder("\"" + exe + "\" " + args);
    if (!CreateProcessW(exe, cmd, IntPtr.Zero, IntPtr.Zero, false, 0, IntPtr.Zero, null, ref si, out pi))
      throw new System.ComponentModel.Win32Exception(Marshal.GetLastWin32Error());
    CloseHandle(pi.hThread); CloseHandle(pi.hProcess); return pi.dwProcessId; }

  // PrintWindow 를 한도 안에서 — 넘기면 null(그 스레드는 버린다). STA 스레드를 따로 세운다(스레드 풀에서 부르면 Acrobat 이 멈춘 채 남는다)
  public static Bitmap Capture(IntPtr h, uint flag, int timeoutMs, out string err) {
    err = null; var r = Rect(h);
    if (r[2] <= 0 || r[3] <= 0) { err = "창 크기 0 (" + r[2] + "x" + r[3] + ")"; return null; }
    var bmp = new Bitmap(r[2], r[3], PixelFormat.Format32bppArgb); bool ok = false;
    var th = new Thread(() => { using (var g = Graphics.FromImage(bmp)) { IntPtr dc = g.GetHdc(); ok = PrintWindow(h, dc, flag); g.ReleaseHdc(dc); } });
    th.SetApartmentState(ApartmentState.STA); th.IsBackground = true; th.Start();
    if (!th.Join(timeoutMs)) { err = "PrintWindow 가 " + (timeoutMs / 1000) + " 초 안에 안 돌아왔다"; return null; }
    if (!ok) { err = "PrintWindow 가 false"; bmp.Dispose(); return null; }
    return bmp; }
}

public static class Img {
  static byte[] Lum(Bitmap b, out int w, out int hh) {
    w = b.Width; hh = b.Height; var lum = new byte[w * hh];
    var d = b.LockBits(new Rectangle(0, 0, w, hh), ImageLockMode.ReadOnly, PixelFormat.Format32bppArgb); var row = new byte[d.Stride];
    for (int y = 0; y < hh; y++) { Marshal.Copy(d.Scan0 + y * d.Stride, row, 0, d.Stride);
      for (int x = 0; x < w; x++) { int i = x * 4; lum[y * w + x] = (byte)((row[i + 2] * 299 + row[i + 1] * 587 + row[i] * 114) / 1000); } }
    b.UnlockBits(d); return lum; }

  // 두 그림이 얼마나 다른가 — 64x64 로 줄인 밝기의 평균 절대 차(0~255)
  public static double Diff(Bitmap a, Bitmap b) {
    using (var sa = new Bitmap(a, 64, 64)) using (var sb = new Bitmap(b, 64, 64)) {
      int w, h; var la = Lum(sa, out w, out h); var lb = Lum(sb, out w, out h); double s = 0;
      for (int i = 0; i < la.Length; i++) s += Math.Abs(la[i] - lb[i]); return s / la.Length; } }

  // 그림이 한 색인가 — 밝기 폭이 spread 안이면 참(검게 받힌 창 · 빈 그림)
  public static bool Flat(Bitmap b, int spread) {
    int w, h; var lum = Lum(b, out w, out h); int mn = 255, mx = 0;
    foreach (var v in lum) { if (v < mn) mn = v; if (v > mx) mx = v; } return mx - mn <= spread; }

  // 쪽 자리 [x, y, w, h, 위에 바탕이 있나, 아래에 바탕이 있나] — 못 찾으면 null.
  // Acrobat 이 쪽 둘레 · 쪽 사이에 칠하는 바탕은 한 색이라, 밝기 폭이 spread 안인 행 · 열 가운데 가장 흔한 밝기가 바탕 색이다.
  // 바탕 행이 아닌 행이 가장 길게 이어진 띠가 한 쪽이고(이어 보기에서 아래 쪽이 조금 비쳐도 그 쪽은 짧은 띠라 빠진다 · 같은 길이면 위의 것),
  // 그 띠 안에서 바탕 열이 아닌 열의 테두리가 쪽 너비다. 쪽 안의 흰 여백은 바탕보다 밝아 안 깎인다 — 가장 흔한 한결같은 줄이
  // bgMax 보다 희면 쪽 안 여백을 바탕으로 잘못 본 것이라 못 찾은 것으로 친다
  public static int[] TrimToPage(Bitmap b, int spread, int near, int bgMax) {
    int w, hh; var lum = Lum(b, out w, out hh); if (w < 20 || hh < 20) return null;
    var rowU = new bool[hh]; var rowM = new int[hh]; var votes = new long[256];
    for (int y = 0; y < hh; y++) { int mn = 255, mx = 0; long s = 0; for (int x = 0; x < w; x++) { int v = lum[y * w + x]; if (v < mn) mn = v; if (v > mx) mx = v; s += v; }
      rowU[y] = mx - mn <= spread; rowM[y] = (int)(s / w); if (rowU[y]) votes[rowM[y]] += w; }
    for (int x = 0; x < w; x++) { int mn = 255, mx = 0; long s = 0; for (int y = 0; y < hh; y++) { int v = lum[y * w + x]; if (v < mn) mn = v; if (v > mx) mx = v; s += v; }
      if (mx - mn <= spread) votes[(int)(s / hh)] += hh; }
    int bg = -1; long best = 0; for (int i = 0; i < 256; i++) if (votes[i] > best) { best = votes[i]; bg = i; }
    if (bg < 0 || bg > bgMax) return null;
    int runStart = -1, bestStart = -1, bestLen = 0;
    for (int y = 0; y <= hh; y++) {
      bool page = y < hh && !(rowU[y] && Math.Abs(rowM[y] - bg) <= near);
      if (page && runStart < 0) runStart = y;
      if (!page && runStart >= 0) { if (y - runStart > bestLen) { bestLen = y - runStart; bestStart = runStart; } runStart = -1; } }
    if (bestLen <= 0) return null;
    int x0 = -1, x1 = -1;
    for (int x = 0; x < w; x++) { int mn = 255, mx = 0; long s = 0;
      for (int y = bestStart; y < bestStart + bestLen; y++) { int v = lum[y * w + x]; if (v < mn) mn = v; if (v > mx) mx = v; s += v; }
      bool bgCol = mx - mn <= spread && Math.Abs((int)(s / bestLen) - bg) <= near;
      if (!bgCol) { if (x0 < 0) x0 = x; x1 = x; } }
    if (x0 < 0) return null;
    return new int[] { x0, bestStart, x1 - x0 + 1, bestLen, bestStart > 0 ? 1 : 0, bestStart + bestLen < hh ? 1 : 0 }; }
}
}
'@

# ── 바탕 — 형 짓기 · 리더 찾기 · 이 판의 프로세스 나무 ──────────────────────────────────

function Initialize-ScanTypes {
    <# 창 · 그림 손가락의 C# 형을 한 번 짓고(이미 있으면 안 짓는다) 이 프로세스가 실제 픽셀로 창을 보게 한다. 형 #>
    if (-not ('DrmScan.Win' -as [type])) {
        Add-Type -AssemblyName System.Drawing, System.Windows.Forms
        Add-Type -ReferencedAssemblies System.Drawing -TypeDefinition $SCAN_TYPES_SOURCE
    }
    [DrmScan.Win]::DpiAware()
}

function Find-AcrobatExe {
    <# Acrobat(Reader) 실행 파일의 온전한 경로 — App Paths(사용자 · 기계 · 32 비트 자리) → .pdf 의 여는 앱 → Program Files 아래 Adobe 폴더
       차례로 본다. 못 찾으면 본 곳을 대며 던진다. 조회(레지스트리 · 파일) #>
    $looked = @()
    foreach ($name in $ACROBAT_EXE_NAMES) {
        foreach ($key in @("HKCU:\SOFTWARE\Microsoft\Windows\CurrentVersion\App Paths\$name", "HKLM:\SOFTWARE\Microsoft\Windows\CurrentVersion\App Paths\$name",
                           "HKLM:\SOFTWARE\WOW6432Node\Microsoft\Windows\CurrentVersion\App Paths\$name")) {
            $exe = ([string](Get-ItemProperty -LiteralPath $key -ErrorAction SilentlyContinue).'(default)').Trim('"')
            if ($exe -and (Test-Path -LiteralPath $exe -PathType Leaf)) { return $exe }
        }
        $looked += "App Paths $name"
    }
    try {
        $prog = (Get-ItemProperty 'HKCU:\Software\Microsoft\Windows\CurrentVersion\Explorer\FileExts\.pdf\UserChoice' -ErrorAction SilentlyContinue).ProgId
        if (-not $prog) { $prog = [Microsoft.Win32.Registry]::ClassesRoot.OpenSubKey('.pdf').GetValue('') }
        $cmd = [string][Microsoft.Win32.Registry]::ClassesRoot.OpenSubKey("$prog\shell\open\command").GetValue('')
        $m = [regex]::Match($cmd, '^\s*"([^"]+)"|^\s*(\S+)')
        $exe = if ($m.Groups[1].Success) { $m.Groups[1].Value } else { $m.Groups[2].Value }
        $isAcrobat = $ACROBAT_EXE_NAMES -contains [IO.Path]::GetFileName($exe)
        if ($isAcrobat -and (Test-Path -LiteralPath $exe -PathType Leaf)) { return $exe }
    } catch { }
    $looked += '.pdf 의 여는 앱'
    foreach ($root in @($env:ProgramFiles, ${env:ProgramFiles(x86)}) | Where-Object { $_ }) {
        $hit = Get-ChildItem -LiteralPath (Join-Path $root $ACROBAT_PROGRAM_DIR) -Recurse -Depth 4 -Include $ACROBAT_EXE_NAMES -ErrorAction SilentlyContinue |
               Select-Object -First 1
        if ($hit) { return $hit.FullName }
    }
    $looked += "Program Files\$ACROBAT_PROGRAM_DIR"
    throw ($SCAN_NO_ACROBAT -f ($looked -join ' · '))
}

function Update-ScanTree {
    <# -Pids(이 판이 띄운 프로세스 Id 의 HashSet)에 지금 살아 있는 Acrobat 프로세스 가운데 그 자손을 더한다. 조회(프로세스) #>
    param([System.Collections.Generic.HashSet[int]]$Pids)
    $filter = ($ACROBAT_PROCESS_NAMES | ForEach-Object { "Name='$_.exe'" }) -join ' OR '
    $procs = @(Get-CimInstance Win32_Process -Filter $filter | Select-Object ProcessId, ParentProcessId)
    do {
        $added = $false
        foreach ($p in $procs) {
            if (-not $Pids.Contains([int]$p.ProcessId) -and $Pids.Contains([int]$p.ParentProcessId)) { [void]$Pids.Add([int]$p.ProcessId); $added = $true }
        }
    } while ($added)
}

function Get-ScanAlive {
    <# -Pids 가운데 아직 살아 있는 Acrobat 프로세스(이름이 $ACROBAT_PROCESS_NAMES 인 것 — 끝난 Id 를 다른 프로세스가 물려받았으면 뺀다). 조회 #>
    param([System.Collections.Generic.HashSet[int]]$Pids)
    @($Pids | Where-Object { $p = Get-Process -Id $_ -ErrorAction SilentlyContinue; $p -and ($ACROBAT_PROCESS_NAMES -contains $p.ProcessName) })
}

function New-AcrobatSession {
    <# Acrobat 으로 쪽을 받는 한 판의 준비 — 형을 세우고 리더를 찾는다. 못 찾으면 던진다(그 판의 PDF 는 부르는 쪽이 실패로 센다).
       -Job 을 주면 띄운 Acrobat 을 그 Job 에 넣는다 — 부르는 쪽이 시한으로 이 프로세스를 끊어도 Acrobat 이 함께 끝난다. 내는 것: @{ Exe; Job } #>
    param([IntPtr]$Job = [IntPtr]::Zero)
    Initialize-ScanTypes
    return @{ Exe = (Find-AcrobatExe); Job = $Job }
}

# ── 창 — 이 판이 띄운 Acrobat 의 문서 창 하나(보기)를 띄우고 · 두고 · 닫는다 ─────────────────────────────
# 보기는 @{ Frame(틀 창) · Pids(띄운 프로세스 나무) · OrigRect(뜬 자리 — 닫기 전에 되돌린다) · Page · Zoom(보기가 선 쪽과 확대율 —
# 확대 0 은 Acrobat 이 고른 확대) } 이다

function Get-PageViewWindow {
    <# 틀 창 안의 문서 칸(쪽을 그리는 칸) 가운데 가장 큰 보이는 것 — 없으면 $null. 조회(창) #>
    param([IntPtr]$Frame)
    $best = $null; $area = 0
    foreach ($k in [DrmScan.Win]::Kids($Frame)) {
        if (-not [DrmScan.Win]::IsWindowVisible($k) -or [DrmScan.Win]::Text($k) -ne $ACROBAT_PAGE_VIEW) { continue }
        $r = [DrmScan.Win]::Rect($k)
        if ($r[2] * $r[3] -gt $area) { $area = $r[2] * $r[3]; $best = $k }
    }
    return $best
}

function Find-ViewFrame {
    <# -Pids 의 프로세스가 낸 보이는 틀 창 가운데 문서 칸이 선 것 — 없으면 $null. -Before(띄우기 전에 있던 창)는 뺀다. 조회(창) #>
    param([System.Collections.Generic.HashSet[int]]$Pids, [System.Collections.Generic.HashSet[long]]$Before)
    foreach ($h in [DrmScan.Win]::Tops()) {
        if ($Before.Contains($h.ToInt64()) -or -not [DrmScan.Win]::IsWindowVisible($h)) { continue }
        if ([DrmScan.Win]::Class($h) -ne $ACROBAT_FRAME_CLASS -or -not $Pids.Contains([DrmScan.Win]::Pid($h))) { continue }
        if (Get-PageViewWindow -Frame $h) { return $h }
    }
    return $null
}

function Wait-ScanResponsive {
    <# 틀 창이 메시지를 다시 받을 때까지 기다린다 — Acrobat 은 쪽을 그리는 동안과 띄운 뒤 한 번 한동안 메시지를 안 받는다. 그 사이 Acrobat
       이 알림 창을 띄우면(없는 쪽 · 막는 안내) 기다리지 않고 그 창을 닫고 던진다(Assert-NoDialog). 한도($ACROBAT_BUSY_SEC)를 넘기거나 창이
       없어지면 던진다. 조회(창) #>
    param([IntPtr]$Frame)
    $watch = [Diagnostics.Stopwatch]::StartNew()
    while ($watch.Elapsed.TotalSeconds -lt $ACROBAT_BUSY_SEC) {
        if (-not [DrmScan.Win]::IsWindow($Frame)) { break }
        Assert-NoDialog -Frame $Frame
        if ([DrmScan.Win]::Responsive($Frame, $ACROBAT_PING_MS)) { return }
    }
    throw ($SCAN_BUSY -f $ACROBAT_BUSY_SEC)
}

function Get-FrameDialogs {
    <# 틀 창의 프로세스가 띄운 보이는 알림 창(대화 상자 클래스) — @(@{ Hwnd; Text = 제목과 안의 글 }). 조회(창) #>
    param([IntPtr]$Frame)
    $owner = [DrmScan.Win]::Pid($Frame)
    @(foreach ($h in [DrmScan.Win]::Tops()) {
        if ([DrmScan.Win]::Class($h) -ne $DIALOG_CLASS -or -not [DrmScan.Win]::IsWindowVisible($h) -or [DrmScan.Win]::Pid($h) -ne $owner) { continue }
        $words = @([DrmScan.Win]::Kids($h) | Where-Object { [DrmScan.Win]::Class($_) -eq 'Static' } | ForEach-Object { [DrmScan.Win]::Text($_).Trim() } |
                   Where-Object { $_ })
        @{ Hwnd = $h; Text = ((@([DrmScan.Win]::Text($h)) + $words) -join ' — ') }
    })
}

function Assert-NoDialog {
    <# 이 판의 Acrobat 이 알림 창을 띄웠으면 그 창의 기본 단추를 눌러 닫고 그 글을 대며 던진다 — 알림 창은 Acrobat 을 붙잡아 쪽 옮기기 ·
       닫기가 안 먹는다. 없으면 아무것도 안 한다. 창 #>
    param([IntPtr]$Frame)
    $dialogs = @(Get-FrameDialogs -Frame $Frame)
    if ($dialogs.Count -eq 0) { return }
    foreach ($d in $dialogs) { [void][DrmScan.Win]::PressDefault($d.Hwnd, $ACROBAT_PING_MS) }
    throw ($SCAN_DIALOG -f (($dialogs | ForEach-Object { $_.Text } | Select-Object -Unique) -join ' / '))
}

function Open-AcrobatView {
    <# Acrobat 을 /n 으로 따로 띄워 PDF 를 고른 쪽(-Zoom 을 주면 그 확대율)으로 열고, 문서 칸이 선 틀 창이 응답할 때까지 기다린다 — 띄우는 사이
       앞 창을 가져갔으면 돌려놓고, 최소화로 떴으면 앞에 안 띄우고 되살린다. 한도 안에 창이 안 서거나 선 창이 응답하지 않으면(알림 창 포함) 띄운 것을 닫고 던진다. 창 · 프로세스.
       내는 것: 보기 @{ Frame; Pids; OrigRect = $null; Page; Zoom } #>
    param($Session, [string]$LiteralPath, [int]$Page, [int]$Zoom = 0)
    $open = if ($Zoom -gt 0) { $ACROBAT_OPEN_PAGE_ZOOM -f $Page, $Zoom } else { $ACROBAT_OPEN_PAGE -f $Page }
    $prevFg = [DrmScan.Win]::GetForegroundWindow()
    $before = New-Object System.Collections.Generic.HashSet[long]
    foreach ($h in [DrmScan.Win]::Tops()) { [void]$before.Add($h.ToInt64()) }
    $pids = New-Object System.Collections.Generic.HashSet[int]
    $launched = [DrmScan.Win]::Launch($Session.Exe, ($ACROBAT_OPEN_ARGS -f $open, $LiteralPath), $SW_SHOWMINNOACTIVE)
    [void]$pids.Add($launched)
    # 그 뒤에 뜬 자손은 Job 을 물려받는다. 못 넣으면 그대로 간다 — 정상으로 끝나는 판은 Close-AcrobatView 가 닫는다
    if ($Session.Job -ne [IntPtr]::Zero) { [void][DrmRead.Job]::Enroll($Session.Job, $launched) }
    $view = @{ Frame = [IntPtr]::Zero; Pids = $pids; OrigRect = $null; Page = $Page; Zoom = $Zoom }
    $watch = [Diagnostics.Stopwatch]::StartNew()
    while ($watch.Elapsed.TotalSeconds -lt $ACROBAT_OPEN_SEC) {
        Update-ScanTree -Pids $pids
        $frame = Find-ViewFrame -Pids $pids -Before $before
        if ($frame) { $view.Frame = $frame; break }
        if (@(Get-ScanAlive -Pids $pids).Count -eq 0) { break }
        Start-Sleep -Milliseconds $ACROBAT_POLL_MS
    }
    Restore-Foreground -Previous $prevFg -Pids $pids
    if ($view.Frame -eq [IntPtr]::Zero) {
        $seen = Get-ViewDialogs -Pids $pids -Before $before
        Close-AcrobatView -View $view
        throw ($SCAN_OPEN_TIMEOUT -f $ACROBAT_OPEN_SEC, $seen)
    }
    try {
        if ([DrmScan.Win]::IsIconic($view.Frame)) { [void][DrmScan.Win]::ShowWindow($view.Frame, $SW_SHOWNOACTIVATE) }
        Wait-ScanResponsive -Frame $view.Frame
    } catch { Close-AcrobatView -View $view; throw }
    return $view
}

function Restore-Foreground {
    <# 앞 창이 이 판의 Acrobat 으로 넘어갔으면 띄우기 전의 앞 창으로 돌려놓는다 — 사람이 치던 글이 Acrobat 으로 가지 않게. 창 #>
    param([IntPtr]$Previous, [System.Collections.Generic.HashSet[int]]$Pids)
    $fg = [DrmScan.Win]::GetForegroundWindow()
    if ($fg -eq [IntPtr]::Zero -or -not $Pids.Contains([DrmScan.Win]::Pid($fg))) { return }
    if ($Previous -ne [IntPtr]::Zero -and [DrmScan.Win]::IsWindow($Previous)) { [void][DrmScan.Win]::SetForegroundWindow($Previous) }
}

function Get-ViewDialogs {
    <# 문서 창이 안 선 판의 실패 말 꼬리 — 이 판의 프로세스가 띄운 보이는 창의 제목(막는 대화 상자 · 로그인 창). 없으면 빈 글. 조회(창) #>
    param([System.Collections.Generic.HashSet[int]]$Pids, [System.Collections.Generic.HashSet[long]]$Before)
    $titles = @(foreach ($h in [DrmScan.Win]::Tops()) {
        if ($Before.Contains($h.ToInt64()) -or -not [DrmScan.Win]::IsWindowVisible($h) -or -not $Pids.Contains([DrmScan.Win]::Pid($h))) { continue }
        "[$([DrmScan.Win]::Class($h))] $([DrmScan.Win]::Text($h))"
    })
    if ($titles.Count -eq 0) { return '' }
    return ' — 뜬 창: ' + ($titles -join ' / ')
}

function Set-CaptureSeat {
    <# 보기를 받을 자리에 둔다 — 주 화면의 일하는 자리를 다 채우되 맨 뒤에(사람의 창 아래). 화면 밖에 두지 않는다 — 화면 밖 창을 검게 받는
       PC 가 있다. 뜬 자리를 보기의 OrigRect 에 적어 닫기 전에 되돌린다(Acrobat 은 마지막으로 닫힌 창의 자리를 다음 문서에 쓴다). 창 #>
    param($View)
    $View.OrigRect = [DrmScan.Win]::Rect($View.Frame)
    $wa = [System.Windows.Forms.Screen]::PrimaryScreen.WorkingArea
    [DrmScan.Win]::MoveToBottom($View.Frame, $wa.Left, $wa.Top, $wa.Width, $wa.Height)
    Wait-ScanResponsive -Frame $View.Frame
}

function Get-ScanEdits {
    <# 틀 창의 쪽 칸과 확대 칸 — 보이는 Win32 편집 칸 가운데 글이 숫자인 것이 쪽 칸, 「숫자%」 인 것이 확대 칸이다. Acrobat 은 값을 바꿀 때마다
       칸을 새로 지어 손잡이가 바뀐다 — 넣기 전마다 다시 찾는다. 새 화면의 Acrobat 은 칸이 Win32 로 안 잡혀 둘 다 $null 이다. 조회(창).
       -Skip 은 방금 글을 넣은 칸이다 — Acrobat 이 받기 전까지 그 칸은 넣은 글 그대로라(확대 칸에 넣은 「50」 은 쪽 칸처럼 보인다) 가르지 않는다.
       내는 것: @{ Page; PageValue; Zoom; ZoomValue } #>
    param([IntPtr]$Frame, [IntPtr]$Skip = [IntPtr]::Zero)
    $found = @{ Page = $null; PageValue = 0; Zoom = $null; ZoomValue = 0 }
    foreach ($k in [DrmScan.Win]::Kids($Frame)) {
        if ($k -eq $Skip -or [DrmScan.Win]::Class($k) -ne $ACROBAT_EDIT_CLASS -or -not [DrmScan.Win]::IsWindowVisible($k)) { continue }
        $t = [DrmScan.Win]::GetText($k, $ACROBAT_PING_MS)
        if ($null -eq $t) { continue }
        $t = $t.Trim()
        if (-not $found.Page -and $t -match '^\d+$') { $found.Page = $k; $found.PageValue = [int]$t }
        elseif (-not $found.Zoom -and $t -match '^(\d+)([.,]\d+)?\s*%$') { $found.Zoom = $k; $found.ZoomValue = [int]$Matches[1] }
    }
    return $found
}

function Close-AcrobatView {
    <# 보기를 닫는다 — 틀 창을 뜬 자리로 되돌리고 WM_CLOSE → 문서만 닫히고 앱이 숨은 채 남으면 숨은 틀에 한 번 더 → 한도 뒤에도 남은
       제 나무의 프로세스만 끝낸다. 사람이 연 Acrobat 은 -Pids 에 없어 안 닿는다. 던지지 않는다. 창 · 프로세스 #>
    param($View)
    if (-not $View -or -not $View.Pids) { return }
    try {
        Update-ScanTree -Pids $View.Pids
        Close-ViewDialogs -Pids $View.Pids
        if ($View.Frame -ne [IntPtr]::Zero -and $View.OrigRect -and [DrmScan.Win]::IsWindow($View.Frame)) {
            $r = $View.OrigRect
            [DrmScan.Win]::Move($View.Frame, $r[0], $r[1], $r[2], $r[3])
        }
        Send-ViewClose -Pids $View.Pids -Visible $true
        $watch = [Diagnostics.Stopwatch]::StartNew(); $resent = $false
        while ($watch.Elapsed.TotalSeconds -lt $ACROBAT_EXIT_SEC -and @(Get-ScanAlive -Pids $View.Pids).Count -gt 0) {
            if (-not $resent -and $watch.Elapsed.TotalSeconds -gt $ACROBAT_RESEND_SEC) { Send-ViewClose -Pids $View.Pids -Visible $false; $resent = $true }
            Start-Sleep -Milliseconds $ACROBAT_POLL_MS
            Update-ScanTree -Pids $View.Pids
            Close-ViewDialogs -Pids $View.Pids
        }
    } catch { }
    foreach ($id in @(Get-ScanAlive -Pids $View.Pids)) { Stop-Process -Id $id -Force -ErrorAction SilentlyContinue }
}

function Close-ViewDialogs {
    <# -Pids 의 보이는 알림 창을 다 닫는다(기본 단추) — 알림 창이 떠 있으면 틀 창의 닫기가 안 먹는다. 창 #>
    param([System.Collections.Generic.HashSet[int]]$Pids)
    foreach ($h in [DrmScan.Win]::Tops()) {
        if ([DrmScan.Win]::Class($h) -eq $DIALOG_CLASS -and [DrmScan.Win]::IsWindowVisible($h) -and $Pids.Contains([DrmScan.Win]::Pid($h))) { [void][DrmScan.Win]::PressDefault($h, $ACROBAT_PING_MS) }
    }
}

function Send-ViewClose {
    <# -Pids 의 틀 창에 WM_CLOSE 를 보낸다 — -Visible 이면 보이는 틀만, 아니면 숨은 틀까지. 창 #>
    param([System.Collections.Generic.HashSet[int]]$Pids, [bool]$Visible)
    foreach ($h in [DrmScan.Win]::Tops()) {
        if ([DrmScan.Win]::Class($h) -ne $ACROBAT_FRAME_CLASS -or -not $Pids.Contains([DrmScan.Win]::Pid($h))) { continue }
        if ($Visible -and -not [DrmScan.Win]::IsWindowVisible($h)) { continue }
        [DrmScan.Win]::PostClose($h)
    }
}

# ── 그림 — 응답을 기다려 받고 · 그림이 멎을 때까지 · 쪽만 자른다 ─────────────────────────────

function Get-ScanShot {
    <# 틀 창 하나를 그림으로 받는다 — 응답할 때까지 기다린 뒤 PrintWindow(앞에 안 띄운다). 못 받으면 던진다. 창. 내는 것: Bitmap #>
    param([IntPtr]$Frame)
    Wait-ScanResponsive -Frame $Frame
    $err = $null
    $bmp = [DrmScan.Win]::Capture($Frame, $PW_RENDERFULLCONTENT, $ACROBAT_CAPTURE_MS, [ref]$err)
    if (-not $bmp) { throw ($SCAN_CAPTURE_FAILED -f $err) }
    return $bmp
}

function Wait-ScanSettled {
    <# 다시 그리기가 끝난 그림 — 틈을 두고 받은 두 그림의 차가 $SHOT_STILL_DIFF 아래가 될 때까지 받는다. 한도($ACROBAT_SETTLE_SEC)에
       닿으면 마지막 그림을 낸다. 창. 내는 것: Bitmap #>
    param([IntPtr]$Frame)
    $watch = [Diagnostics.Stopwatch]::StartNew(); $prev = $null
    while ($true) {
        $bmp = Get-ScanShot -Frame $Frame
        if ($prev) {
            $still = $prev.Width -eq $bmp.Width -and $prev.Height -eq $bmp.Height -and [DrmScan.Img]::Diff($prev, $bmp) -lt $SHOT_STILL_DIFF
            $prev.Dispose()
            if ($still -or $watch.Elapsed.TotalSeconds -ge $ACROBAT_SETTLE_SEC) { return $bmp }
        }
        $prev = $bmp
        Start-Sleep -Milliseconds $ACROBAT_POLL_MS
    }
}

function Get-PageAspect {
    <# 지금 쪽의 세로/가로 비 — 상태 막대의 쪽 크기 글(「210 x 297 밀리미터」 · 「8.50 x 11.00 in」)에서 읽는다. 단위는 안 본다(비만 쓴다).
       글이 없으면(새 화면의 Acrobat) 0. 조회(창) #>
    param([IntPtr]$Frame)
    foreach ($k in [DrmScan.Win]::Kids($Frame)) {
        if ([DrmScan.Win]::Class($k) -ne 'Static') { continue }
        $m = [regex]::Match([DrmScan.Win]::Text($k), $PAGE_SIZE_PATTERN)
        if (-not $m.Success) { continue }
        $w = [double]::Parse(($m.Groups[1].Value -replace ',', '.'), [Globalization.CultureInfo]::InvariantCulture); $h = [double]::Parse(($m.Groups[2].Value -replace ',', '.'), [Globalization.CultureInfo]::InvariantCulture)
        if ($w -gt 0) { return $h / $w }
    }
    return 0
}

function Test-WholePage {
    <# 잘라 낸 쪽이 통째인가 — 쪽 크기 글의 비(-Aspect)를 알면 자른 쪽의 비가 그 비와 $SCAN_ASPECT_SLACK 안에서 맞나로, 모르면 쪽 위와 아래에
       바탕이 다 보이나로 가른다. 마지막 쪽은 Acrobat 이 문서 칸 아래에 붙여 그려 아래 바탕이 없으므로, 비로 가르는 쪽이 맞다. 셈 #>
    param([int]$Width, [int]$Height, [double]$Aspect, [bool]$BgAbove, [bool]$BgBelow)
    if ($Aspect -gt 0 -and $Width -gt 0) { return ([Math]::Abs(($Height / [double]$Width) / $Aspect - 1) -le $SCAN_ASPECT_SLACK) }
    return ($BgAbove -and $BgBelow)
}

function Get-PageCrop {
    <# 창 그림에서 쪽만 자른다 — 문서 칸의 자리를 잘라 그 안에서 바탕과 다른 테두리(쪽)를 찾고, 통째인가를 가른다(Test-WholePage). 테두리를
       못 찾으면 문서 칸 그대로다. 창 · 셈.
       내는 것: @{ Bitmap(쪽 · 부르는 쪽이 버린다); Whole; PaneW; PaneH } #>
    param([IntPtr]$Frame, $Bitmap)
    $pane = Get-PageViewWindow -Frame $Frame
    if (-not $pane) { throw ($SCAN_NO_VIEW -f $ACROBAT_PAGE_VIEW) }
    $f = [DrmScan.Win]::Rect($Frame); $p = [DrmScan.Win]::Rect($pane)
    $x = [Math]::Max(0, $p[0] - $f[0]); $y = [Math]::Max(0, $p[1] - $f[1])
    $w = [Math]::Min($p[2], $Bitmap.Width - $x); $h = [Math]::Min($p[3], $Bitmap.Height - $y)
    $view = $Bitmap.Clone((New-Object System.Drawing.Rectangle $x, $y, $w, $h), $Bitmap.PixelFormat)
    $trim = [DrmScan.Img]::TrimToPage($view, $SCAN_BG_SPREAD, $SCAN_BG_NEAR, $SCAN_BG_MAX)
    if (-not $trim) { return @{ Bitmap = $view; Whole = $false; PaneW = $w; PaneH = $h } }
    $page = $view.Clone((New-Object System.Drawing.Rectangle $trim[0], $trim[1], $trim[2], $trim[3]), $view.PixelFormat)
    $view.Dispose()
    $whole = Test-WholePage -Width $trim[2] -Height $trim[3] -Aspect (Get-PageAspect -Frame $Frame) -BgAbove ($trim[4] -eq 1) -BgBelow ($trim[5] -eq 1)
    return @{ Bitmap = $page; Whole = $whole; PaneW = $w; PaneH = $h }
}

# ── 보기 옮기기 — 확대율 · 쪽. 칸에 넣는 길이 먼저고, 칸이 없는 Acrobat 은 새 판으로 다시 연다 ────────────────────

function Reset-AcrobatView {
    <# 보기를 그 쪽 · 확대율로 새로 연 판으로 갈아 끼운다 — 새 판을 받을 자리에 두고 옛 판을 닫는다. 창 · 프로세스. 내는 것: 새 보기 #>
    param($View, $Session, [string]$LiteralPath, [int]$Page, [int]$Zoom)
    $fresh = Open-AcrobatView -Session $Session -LiteralPath $LiteralPath -Page $Page -Zoom $Zoom
    try { Set-CaptureSeat -View $fresh } catch { Close-AcrobatView -View $fresh; throw }
    Close-AcrobatView -View $View
    return $fresh
}

function Set-EditValue {
    <# 쪽 칸이나 확대 칸(-Kind Page · Zoom)에 -Value 를 넣고 Acrobat 이 받을 때까지 기다린다. 받았다는 상태는 셋 가운데 하나다 — 넣은 칸
       말고 새로 지은 그 칸이 그 값을 보인다(Acrobat 은 받으면 칸을 새로 짓는다) · 넣은 칸이 Acrobat 의 꼴로 바뀌었다(확대 칸의 「%」) · 쪽
       칸은 넣은 값 그대로 $ACROBAT_EDIT_GRACE_MS 를 지났다(쪽 칸은 넣은 글과 받은 꼴이 같다). 그 칸이 없으면(새 화면의 Acrobat) $false —
       부르는 쪽이 다시 열기로 간다. 한도($ACROBAT_SETTLE_SEC) 안에 안 서면 던진다. 창. 내는 것: 받았나(bool) #>
    param([IntPtr]$Frame, [ValidateSet('Page', 'Zoom')][string]$Kind, [int]$Value)
    $typed = (Get-ScanEdits -Frame $Frame)[$Kind]
    if (-not $typed -or -not [DrmScan.Win]::SetTextEnter($typed, [string]$Value, $ACROBAT_PING_MS)) { return $false }
    $watch = [Diagnostics.Stopwatch]::StartNew(); $seen = ''
    while ($true) {
        Wait-ScanResponsive -Frame $Frame
        $other = Get-ScanEdits -Frame $Frame -Skip $typed
        if ($other[$Kind] -and $other["${Kind}Value"] -eq $Value) { return $true }
        $seen = if ([DrmScan.Win]::IsWindow($typed)) { ([string][DrmScan.Win]::GetText($typed, $ACROBAT_PING_MS)).Trim() } else { '' }
        if ($Kind -eq 'Zoom' -and $seen -match '^(\d+)([.,]\d+)?\s*%$' -and [int]$Matches[1] -eq $Value) { return $true }
        if ($Kind -eq 'Page' -and $seen -eq [string]$Value -and $watch.ElapsedMilliseconds -ge $ACROBAT_EDIT_GRACE_MS) { return $true }
        if ($watch.Elapsed.TotalSeconds -ge $ACROBAT_SETTLE_SEC) {
            throw ($(if ($Kind -eq 'Page') { $SCAN_PAGE_MISSED } else { $SCAN_ZOOM_MISSED }) -f $Value, $seen)
        }
        Start-Sleep -Milliseconds $ACROBAT_POLL_MS
    }
}

function Set-ViewState {
    <# 보기를 (-Page 쪽 · -Zoom 확대율)에 세운다 — 두 Acrobat 이 같은 길을 가고, 다른 것은 그 상태에 닿는 법뿐이다: 칸이 있는 옛 화면은 칸에
       넣고(Set-EditValue), 칸이 없는 새 화면은 그 상태로 한 번 새로 연다(Reset-AcrobatView). 확대는 지금 확대(확대 칸이 있으면 그 값, 없으면
       보기가 아는 값)와 다를 때만 넣는다. 쪽 칸이 있으면 지금 쪽이어도 넣는다 — 그 쪽의 위가 문서 칸 위에 다시 맞는다. 칸이 없고 보기가
       이미 그 상태면 아무것도 안 한다 — 새 화면의 다시 열기는 Acrobat 을 한 번 더 띄우는 값이다. 창 · 프로세스.
       내는 것: 보기(바뀔 수 있다 · Page · Zoom 이 새 상태) #>
    param($View, $Session, [string]$LiteralPath, [int]$Page, [int]$Zoom)
    $edits = Get-ScanEdits -Frame $View.Frame
    $zoomNow = if ($edits.Zoom) { $edits.ZoomValue } else { $View.Zoom }
    $typed = ($zoomNow -eq $Zoom) -or (Set-EditValue -Frame $View.Frame -Kind Zoom -Value $Zoom)
    $typed = $typed -and (Set-EditValue -Frame $View.Frame -Kind Page -Value $Page)
    if ($typed -or ($View.Page -eq $Page -and $View.Zoom -eq $Zoom)) {
        $View.Page = $Page; $View.Zoom = $Zoom
        return $View
    }
    return (Reset-AcrobatView -View $View -Session $Session -LiteralPath $LiteralPath -Page $Page -Zoom $Zoom)
}

function Confirm-ViewPage {
    <# 보기가 -Page 쪽에 섰나 — 쪽 칸이 있으면 그 값이 그 쪽이 될 때까지 기다리고, 한도($ACROBAT_SETTLE_SEC)에 안 서면 던진다. 쪽 칸이 없는
       Acrobat 은 열기 인자(page=)로 맞춘 것을 믿는다. 조회(창) #>
    param([IntPtr]$Frame, [int]$Page)
    $watch = [Diagnostics.Stopwatch]::StartNew()
    while ($true) {
        Wait-ScanResponsive -Frame $Frame
        $edits = Get-ScanEdits -Frame $Frame
        if (-not $edits.Page -or $edits.PageValue -eq $Page) { return }
        if ($watch.Elapsed.TotalSeconds -ge $ACROBAT_SETTLE_SEC) { throw ($SCAN_PAGE_MISSED -f $Page, $edits.PageValue) }
        Start-Sleep -Milliseconds $ACROBAT_POLL_MS
    }
}

function Get-FitZoom {
    <# 쪽이 문서 칸에 통째로 드는 가장 큰 확대율(%) — 재는 확대(-ProbeZoom)에서 잰 쪽의 픽셀 크기로 비례해 셈한다(Acrobat 의 100 % 가 몇
       픽셀인가는 그 PC 의 표시 설정마다 달라 쪽 크기 글로 셈하지 않는다). 문서 칸 아래에 떠 있는 도구 막대 몫의 띠($SCAN_BOTTOM_BAND_PX)와
       둘레 여백을 남기고, 둘 다 화면 배율(-Dpi)만큼 늘린다. $SCAN_ZOOM_MIN ~ $SCAN_ZOOM_MAX 로 자른다. 셈 #>
    param([int]$PaneW, [int]$PaneH, [int]$PageW, [int]$PageH, [int]$ProbeZoom, [int]$Dpi)
    $scale = if ($Dpi -gt 0) { $Dpi / 96.0 } else { 1.0 }
    $band = $SCAN_BOTTOM_BAND_PX * $scale; $edge = $SCAN_EDGE_PX * $scale
    $byH = ($PaneH - $band - $edge) / ($PageH / [double]$ProbeZoom)
    $byW = ($PaneW - 2 * $edge) / ($PageW / [double]$ProbeZoom)
    return [int][Math]::Max($SCAN_ZOOM_MIN, [Math]::Min($SCAN_ZOOM_MAX, [Math]::Floor([Math]::Min($byH, $byW))))
}

# ── 손 — 확대를 재어 맞추고 · 쪽마다 받아 판독하고 · 글로 잇는다 ─────────────────────────────

function Measure-FitZoom {
    <# 쪽이 문서 칸에 통째로 드는 가장 큰 확대율을 재는 걸음을 엮는다 — 그 쪽 · 재는 확대에 서기(Set-ViewState) → 멎은 그림 → 쪽 자르기 →
       확대율 셈. 재는 확대들($SCAN_PROBE_ZOOMS)을 차례로 써서 쪽이 통째로 든 첫 그림으로 셈한다 — 다 안 들면 던진다(잘린 쪽으로 셈한
       확대율은 엉뚱하다). 그 확대에 서는 것은 부르는 쪽이 쪽마다 한다 — 여기서 서면 새 화면은 첫 쪽에서 같은 상태로 한 번 더 선다. 창.
       받는 것: -Seat @{ View } — 보기를 새로 열어 갈아 끼우면 그 자리에 바로 적는다. 던져도 부르는 쪽이 지금 떠 있는 보기를 닫게(새 보기를
       돌려줄 틈 없이 던지면 그 Acrobat 창이 남는다). 내는 것: 맞춤 확대율 #>
    param([hashtable]$Seat, $Session, [string]$LiteralPath, [int]$Page)
    foreach ($probe in $SCAN_PROBE_ZOOMS) {
        $Seat.View = Set-ViewState -View $Seat.View -Session $Session -LiteralPath $LiteralPath -Page $Page -Zoom $probe
        $frame = $Seat.View.Frame
        Confirm-ViewPage -Frame $frame -Page $Page
        $shot = Wait-ScanSettled -Frame $frame
        try { $crop = Get-PageCrop -Frame $frame -Bitmap $shot } finally { $shot.Dispose() }
        try {
            if (-not $crop.Whole) { continue }
            $zoom = Get-FitZoom -PaneW $crop.PaneW -PaneH $crop.PaneH -PageW $crop.Bitmap.Width -PageH $crop.Bitmap.Height -ProbeZoom $probe `
                                -Dpi ([DrmScan.Win]::Dpi($frame))
        } finally { $crop.Bitmap.Dispose() }
        return $zoom
    }
    throw ($SCAN_FIT_FAILED -f ($SCAN_PROBE_ZOOMS -join ' · '))
}

function Save-ScanPage {
    <# 보기에 선 쪽 하나를 받는 걸음을 엮는다 — 쪽 확인 → 멎은 그림 → 쪽 자르기 → -Dir 의 -Name(PNG)으로 쓰기. 쪽 일부만 받혔거나 그림이 한
       색이면 경고하고 그 말을 -Notes(목록)에도 더한다(판독 글은 그대로 낸다 — 무엇이 빠졌나는 쪽 그림이 보인다). 창 · 파일. 내는 것: PNG 경로 #>
    param([IntPtr]$Frame, [int]$Page, [string]$Dir, [string]$Name, [System.Collections.Generic.List[string]]$Notes)
    Confirm-ViewPage -Frame $Frame -Page $Page
    $shot = Wait-ScanSettled -Frame $Frame
    try { $crop = Get-PageCrop -Frame $Frame -Bitmap $shot } finally { $shot.Dispose() }
    try {
        $said = @($(if (-not $crop.Whole) { $SCAN_PAGE_PARTIAL -f $Page }), $(if ([DrmScan.Img]::Flat($crop.Bitmap, $SCAN_BG_SPREAD)) { $SCAN_BLANK_SHOT -f $Page }) |
                  Where-Object { $_ })
        foreach ($note in $said) { Write-Warning $note; if ($null -ne $Notes) { $Notes.Add($note) } }
        $png = Join-Path $Dir $Name
        $crop.Bitmap.Save($png, [System.Drawing.Imaging.ImageFormat]::Png)
        return $png
    } finally { $crop.Bitmap.Dispose() }
}

function Get-ViewPageCount {
    <# 문서의 쪽 수 — 문서 칸에 End 를 보내 마지막 쪽으로 가고, 쪽 칸이 그 값에 멎으면(응답하고 $ACROBAT_EDIT_GRACE_MS 동안 그대로) 그 값이다.
       쪽 칸이 없는 Acrobat 은 쪽 수를 못 읽어 던진다 — 쪽을 골라 부르게 한다. 보기의 쪽이 마지막 쪽으로 옮겨 간다. 창. 내는 것: 쪽 수 #>
    param($View)
    $edits = Get-ScanEdits -Frame $View.Frame
    if (-not $edits.Page) { throw $SCAN_NO_PAGE_COUNT }
    [DrmScan.Win]::PostKey((Get-PageViewWindow -Frame $View.Frame), $VK_END)
    $watch = [Diagnostics.Stopwatch]::StartNew(); $last = -1; $since = [Diagnostics.Stopwatch]::StartNew()
    while ($watch.Elapsed.TotalSeconds -lt $ACROBAT_SETTLE_SEC) {
        Wait-ScanResponsive -Frame $View.Frame
        $now = (Get-ScanEdits -Frame $View.Frame).PageValue
        if ($now -ne $last) { $last = $now; $since.Restart() }
        elseif ($now -gt 0 -and $since.ElapsedMilliseconds -ge $ACROBAT_EDIT_GRACE_MS) { $View.Page = $now; return $now }
        Start-Sleep -Milliseconds $ACROBAT_POLL_MS
    }
    throw $SCAN_NO_PAGE_COUNT
}

function Save-AcrobatPages {
    <# 감긴 PDF 하나의 쪽을 Acrobat 창에서 받는 걸음을 엮는다 — 첫 쪽 · 첫 재는 확대로 띄우기 → 받을 자리 → 맞춤 확대 재기 → (쪽을 안
       골랐으면 쪽 수) → 쪽마다(그 쪽 · 맞춤 확대에 서기 → 받기) → 닫기. 칸이 없는 새 화면은 띄움이 쪽 수 + 1 번이다(첫 띄움이 곧 재는 판이고,
       맞춤 확대로 서는 첫 쪽에서 한 번 · 그 뒤 쪽마다 한 번). 받는 것: -Session(New-AcrobatSession) -LiteralPath -Pages(준 차례 · 비면 다) -Dir(없으면 짓는다)
       -NameFormat(쪽 그림 이름 — {0} 쪽 번호 · {1} -Tag). 쪽 번호는 PDF 자신의 쪽이다. 띄운 Acrobat 은 무슨 일이 있어도 닫는다. 없는 쪽은
       Acrobat 의 알림 글로 던진다. 창 · 파일. 내는 것: @{ Page; Png; Notes = 그 쪽을 받다 난 경고들 } 들(쪽 차례) #>
    param($Session, [string]$LiteralPath, [int[]]$Pages = @(), [string]$Dir, [string]$NameFormat, [string]$Tag = '')
    [void](New-Item -ItemType Directory -Path $Dir -Force)
    $first = if ($Pages.Count) { $Pages[0] } else { 1 }
    # 떠 있는 보기는 한 자리(seat)에 둔다 — 갈아 끼우는 손이 거기 적어, 어느 걸음에서 던져도 닫는 것은 지금 떠 있는 보기다
    $seat = @{ View = (Open-AcrobatView -Session $Session -LiteralPath $LiteralPath -Page $first -Zoom $SCAN_PROBE_ZOOMS[0]) }
    try {
        Set-CaptureSeat -View $seat.View
        $zoom = Measure-FitZoom -Seat $seat -Session $Session -LiteralPath $LiteralPath -Page $first
        if ($Pages.Count -eq 0) { $Pages = @(1..(Get-ViewPageCount -View $seat.View)) }
        foreach ($page in $Pages) {
            $seat.View = Set-ViewState -View $seat.View -Session $Session -LiteralPath $LiteralPath -Page $page -Zoom $zoom
            $notes = New-Object System.Collections.Generic.List[string]
            @{ Page = $page; Png = (Save-ScanPage -Frame $seat.View.Frame -Page $page -Dir $Dir -Name ($NameFormat -f $page, $Tag) -Notes $notes); Notes = $notes }
        }
    } finally {
        Close-AcrobatView -View $seat.View
    }
}
