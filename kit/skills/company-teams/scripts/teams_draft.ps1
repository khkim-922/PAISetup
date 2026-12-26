# Teams 방 하나의 입력칸에 글 · 파일을 넣는다. 넣기만 하고 Enter 는 사람이 누른다. 부르는 쪽은 company_teams.py draft 하나다.
# 받는 것(환경 변수): TEAMS_DRAFT_ROOM 방 열쇠 · TEAMS_DRAFT_NAMES 창 제목에 있어야 할 방 이름(줄마다 하나) · TEAMS_DRAFT_TEXT 글(비어도 된다) ·
#   TEAMS_DRAFT_FILES 붙여 넣을 파일(줄마다 하나 · 비면 글만) — 클립보드로 붙이고 있던 것은 돌려놓는다
# 내는 것: 표준 출력 마지막 줄에 상태 낱말 — ok · differs · unseen · lost · no_window · no_box · not_empty · not_front

$ErrorActionPreference = 'Stop'
. (Join-Path $PSScriptRoot 'teams_clip.ps1')
Add-Type -AssemblyName UIAutomationClient, UIAutomationTypes
Add-Type @'
using System;
using System.Runtime.InteropServices;
using System.Text;
using System.Threading;
public static class TeamsKeys {
  [StructLayout(LayoutKind.Sequential)] struct MouseInput { public int x, y; public uint data, flags, time; public IntPtr extra; }
  [StructLayout(LayoutKind.Sequential)] struct KeyInput { public ushort vk, scan; public uint flags, time; public IntPtr extra; }
  [StructLayout(LayoutKind.Explicit)] struct Either { [FieldOffset(0)] public MouseInput mouse; [FieldOffset(0)] public KeyInput key; }
  [StructLayout(LayoutKind.Sequential)] struct Input { public uint type; public Either either; }
  [DllImport("user32.dll")] static extern uint SendInput(uint n, Input[] inputs, int size);
  [DllImport("user32.dll")] public static extern IntPtr GetForegroundWindow();
  [DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr h);

  [StructLayout(LayoutKind.Sequential)] struct Point { public int x, y; }
  [DllImport("user32.dll")] static extern bool GetCursorPos(out Point p);
  [DllImport("user32.dll")] static extern bool SetCursorPos(int x, int y);
  [DllImport("user32.dll")] public static extern bool SetProcessDPIAware();
  [DllImport("user32.dll")] static extern bool IsIconic(IntPtr h);
  [DllImport("user32.dll")] static extern bool ShowWindow(IntPtr h, int how);
  [DllImport("user32.dll")] static extern IntPtr WindowFromPoint(Point p);
  [DllImport("user32.dll")] static extern IntPtr GetAncestor(IntPtr h, uint which);

  // 최소화된 창을 편다 — SetForegroundWindow 는 안 펴고, 접힌 창의 칸은 포커스도 자리도 없다. 폈으면 참
  public static bool Restore(IntPtr h) { return IsIconic(h) && ShowWindow(h, 9); }

  // 칸 가운데를 한 번 누르고 마우스를 제자리로 돌린다 — UIA 의 SetFocus 는 칸이 포커스를 가졌다고 답해도 편집기에 캐럿을 두지 않을 때가 있다.
  // 그 자리에 보이는 것이 그 창일 때만 누른다 — 앞에 못 섰거나 다른 창이 덮었으면 남의 창을 누르게 된다
  public static bool Click(IntPtr window, int x, int y) {
    Point back;
    if (GetAncestor(WindowFromPoint(new Point { x = x, y = y }), 2) != window) return false;
    if (!GetCursorPos(out back) || !SetCursorPos(x, y)) return false;
    var press = new Input[] { new Input { type = 0 }, new Input { type = 0 } };
    press[0].either.mouse = new MouseInput { flags = 2 };
    press[1].either.mouse = new MouseInput { flags = 4 };
    bool ok = SendInput(2, press, Marshal.SizeOf(typeof(Input))) == 2;
    Thread.Sleep(100);
    SetCursorPos(back.x, back.y);
    return ok;
  }

  static Input Key(ushort vk, ushort scan, uint flags) {
    var i = new Input { type = 1 };
    i.either.key = new KeyInput { vk = vk, scan = scan, flags = flags };
    return i;
  }

  public static bool Paste() {
    var keys = new Input[] { Key(0x11, 0, 0), Key(0x56, 0, 0), Key(0x56, 0, 2), Key(0x11, 0, 2) };
    return SendInput(4, keys, Marshal.SizeOf(typeof(Input))) == 4;
  }

  [StructLayout(LayoutKind.Sequential)] struct Rect { public int left, top, right, bottom; }
  [StructLayout(LayoutKind.Sequential)] struct Threads { public int size, flags; public IntPtr active, focus, capture, menu, move, caret; public Rect area; }
  [DllImport("user32.dll")] static extern bool GetGUIThreadInfo(uint thread, ref Threads info);
  [DllImport("user32.dll", CharSet = CharSet.Unicode)] static extern bool PostMessageW(IntPtr h, uint message, IntPtr w, IntPtr l);
  [DllImport("user32.dll", CharSet = CharSet.Unicode)] static extern int GetClassName(IntPtr h, StringBuilder name, int n);

  // 글은 타건(SendInput)이 아니라 입력 창에 글자(WM_CHAR)로 부친다 — 타건은 끝 바이트가 54 인 글자(더 · 커)가 T 로 깨진다.
  // 줄바꿈만 Shift+Enter 타건이다(Enter 는 전송이다). 부친 글이 타건을 앞지르니 타건 앞뒤로 쉰다
  public static bool Type(string text) {
    var info = new Threads { size = Marshal.SizeOf(typeof(Threads)) };
    var name = new StringBuilder(64);
    if (!GetGUIThreadInfo(0, ref info) || GetClassName(info.focus, name, 64) == 0 || !name.ToString().StartsWith("Chrome_")) return false;
    var breakLine = new Input[] { Key(0x10, 0, 0), Key(0x0D, 0, 0), Key(0x0D, 0, 2), Key(0x10, 0, 2) };
    foreach (char c in text) {
      if (c == '\n') {
        Thread.Sleep(200);
        if (SendInput(4, breakLine, Marshal.SizeOf(typeof(Input))) != 4) return false;
        Thread.Sleep(200);
      } else if (!PostMessageW(info.focus, 0x0102, (IntPtr)c, (IntPtr)1)) return false;
    }
    return true;
  }
}
'@

$Auto = [System.Windows.Automation.AutomationElement]
# UIA 의 칸 자리는 실제 화소다 — 마우스도 같은 화소로 움직이게
[void][TeamsKeys]::SetProcessDPIAware()

function Find-Room([string[]]$names) {
  foreach ($p in Get-Process ms-teams -ErrorAction SilentlyContinue) {
    if ($p.MainWindowHandle -eq 0) { continue }
    $title = $p.MainWindowTitle -replace '\s+', ' '
    foreach ($name in $names) {
      # 캐시의 이름과 창 제목은 빈칸 수가 다를 수 있다
      $name = $name -replace '\s+', ' '
      if ($title.Contains("| $name |")) { return $p.MainWindowHandle }
    }
  }
}

function Find-Box($window) {
  $edit = New-Object System.Windows.Automation.PropertyCondition($Auto::ControlTypeProperty, [System.Windows.Automation.ControlType]::Edit)
  foreach ($e in $Auto::FromHandle($window).FindAll('Descendants', $edit)) {
    if ($e.Current.AutomationId -like 'new-message-*') { return $e }
  }
}

function Strip([string]$s) { $s -replace '[\s\p{Cf}]', '' }

# 빈 칸은 안내 글(칸의 이름)을 글로 내고 뒤에 폭 없는 글자(U+2060 따위)를 달기도 한다 — 빈칸 · 서식 글자를 뺀 나머지만 견준다
function Read-Box($box) {
  $text = Strip $box.GetCurrentPattern([System.Windows.Automation.TextPattern]::Pattern).DocumentRange.GetText(-1)
  if ($text -eq (Strip $box.Current.Name)) { return '' }
  return $text
}

function Wait-For([scriptblock]$look) {
  # 횟수가 아니라 시각으로 끊는다 — 큰 창은 한 번 훑는 데 몇 초가 들고, 부른 쪽의 시한에 죽으면 클립보드를 못 돌려놓는다
  $until = (Get-Date).AddSeconds(20)
  do {
    $found = & $look
    if ($found) { return $found }
    Start-Sleep -Milliseconds 500
  } while ((Get-Date) -lt $until)
}

# 파일 이름이 창에 뜬 수 — 붙여 넣기 앞뒤를 견준다(같은 이름이 앞의 글에도 있을 수 있다)
function Measure-Shown($window, [string]$name) {
  $all = $Auto::FromHandle($window).FindAll('Descendants', [System.Windows.Automation.Condition]::TrueCondition)
  return @($all | Where-Object { $_.Current.Name -like "*$([WildcardPattern]::Escape($name))*" }).Count
}

# Teams 가 클립보드에서 읽는 동안은 돌려놓지 않는다 — 다 뜬 것을 보거나 시한이 찬 뒤다. 다 떴으면 참
function Add-File($window, [string[]]$paths, [scriptblock]$ready) {
  # $ready 가 부른 자리의 $names(방 이름)를 읽는다 — 여기서 같은 이름을 쓰면 그것을 가린다
  $titles = @($paths | ForEach-Object { [IO.Path]::GetFileName($_) })
  $before = @{}
  foreach ($name in $titles) { $before[$name] = Measure-Shown $window $name }
  $kept = Copy-Clipboard
  try {
    Write-ClipFile $paths
    if (-not (& $ready) -or -not [TeamsKeys]::Paste()) { return $false }
    return [bool](Wait-For { -not ($titles | Where-Object { (Measure-Shown $window $_) -le $before[$_] }) })
  } finally { Restore-Clipboard $kept }
}

function Add-Draft {
  $names = $env:TEAMS_DRAFT_NAMES -split "`n"
  # 이미 그 방이 떠 있으면 다시 열지 않는다 — 다시 해 보는 동안 앞 창을 빼앗지 않게
  $window = Find-Room $names
  if (-not $window) {
    Start-Process "msteams:/l/chat/$($env:TEAMS_DRAFT_ROOM)/conversations"
    $window = Wait-For { Find-Room $names }
    if (-not $window) { return 'no_window' }
    # 제목이 먼저 바뀌고 입력칸이 뒤따라 갈린다
    Start-Sleep -Seconds 1
  }
  $box = Wait-For { Find-Box $window }
  if (-not $box) { return 'no_box' }
  if (Read-Box $box) { return 'not_empty' }

  if ([TeamsKeys]::Restore($window)) { Start-Sleep -Seconds 1 }
  [void][TeamsKeys]::SetForegroundWindow($window)
  $box.SetFocus()
  $r = $box.Current.BoundingRectangle
  if (-not [TeamsKeys]::Click($window, [int]($r.X + $r.Width / 2), [int]($r.Y + $r.Height / 2))) { return 'not_front' }
  Start-Sleep -Milliseconds 300
  $ready = { [TeamsKeys]::GetForegroundWindow() -eq $window -and (Find-Room $names) -and $box.Current.HasKeyboardFocus }
  if (-not (& $ready)) { return 'not_front' }

  $text = $env:TEAMS_DRAFT_TEXT
  $files = @($env:TEAMS_DRAFT_FILES -split "`n" | Where-Object { $_ })
  $put = 'ok'
  if ($text) {
    $typed = [TeamsKeys]::Type($text)
    $want = Strip $text
    if (-not ($typed -and (Wait-For { (Read-Box $box) -eq $want }))) {
      if (-not (Read-Box $box)) { return 'lost' }
      $put = 'differs'
    }
  }
  if ($files -and -not (Add-File $window $files $ready)) { return 'unseen' }
  return $put
}

Add-Draft
