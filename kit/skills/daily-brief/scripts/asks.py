"""보고 창 머리의 「비서에게 부탁하기」 — 친 말을 채운 대화를 그 사람이 쓰는 앱에 연다: VS Code 의 작업 폴더 창의 Claude Code, Copilot 앱, 그 앱이
없으면 새 콘솔 창의 Copilot CLI. 어느 앱이 먼저인가는 곁의 `app_choice.py` 가 가른다. 일일 보고 스킬의 여는 손.

창 곁의 손(곁의 `presses.py`)이 창의 부탁(localStorage `brief_const.ASK_KEY`)을 거둬 `take` 를 부르고, 끝을 그 창에 돌려 적는다. 창을 지을 때
`opener` 가 칸을 세울지 정한다. 모델은 이 길에 없다 — 친 말을 읽어 무엇을 가르지 않고, 정해 둔 주소 둘(`LINK_HEAD` · `APP_LINK_HEAD`)만 연다.
말은 입력 칸에 채워질 뿐 보내지지 않는다 — 엔터는 사람이 친다.

VS Code 판의 차례 — VS Code 를 등록된 `vscode:` 처리기에서 찾는다 · 확장과 작업 폴더가 있나 본다 · 첫마디를 짓는다 · 두 번 인코딩해 길이를 본다 ·
`Code.exe <작업 폴더>` · VS Code 창들 가운데 z 차례 맨 위 창의 제목이 작업 폴더를 대기를 기다린다(천장만 둔다) · 주소를 연다 · 그 창을 앞에
세워 본다(Windows 가 안 들어주면 작업 표시줄 단추를 깜빡인다 — 흉내 낸 입력은 안 쓴다).
주소만 열면 VS Code 는 마지막으로 올라온 창(다른 폴더 · 되살린 지난 창)에 연다 — 그래서 폴더 창을 먼저 올린다. 확장은 VS Code 가 한 번 푼
query 를 다시 풀어, 한 번만 인코딩하면 `&` 에서 잘리고 `+` 는 빈칸이 되고 `%` 가 끼면 한글까지 깨진다 — 그래서 두 번 인코딩한다.
Copilot 앱 판 — 앱이 등록한 `ghapp:` 처리기에 말을 한 번 인코딩해 건넨다. 앱이 「새 세션을 열까」를 먼저 묻고, 허락하면 말이 채워진다. 그 세션은
작업 폴더에서 돌지 않아 첫마디에 작업 폴더의 자리를 댄다.
Copilot CLI 판 — 부탁 글을 작업 폴더의 `ASK_DIR` 에 한 장 쓰고, `copilot [--resume=<세션>] -i "<그 글을 읽으라는 한 줄>"` 을 새 콘솔로 띄운다.
Copilot CLI 는 말을 채워 두는 길이 없어 `-i` 로 바로 보낸다. ⚠ npm 이 깐 copilot 은 `.cmd` 셔틀이라 cmd.exe 가 인자를 다시 읽는다 — 친 말을
인자로 넘기면 「&」 뒤가 명령으로 돈다. 그래서 인자에는 우리가 지은 한 줄(파일 자리)만 싣고, 그 자리에 cmd.exe 가 읽는 글자가 들면 안 띄운다.
무엇을 지키고 왜 그런가는 `references/DESIGN.md` 「비서에게 부탁하기」가 든다.
"""

from __future__ import annotations

import contextlib
import os
import pathlib
import re
import secrets
import shutil
import subprocess
import sys
import time
import urllib.parse
from datetime import datetime
from typing import Iterator, NamedTuple

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))   # 곁의 brief_const.py · 보고 글 읽기 · store.py — `-I` 로 돌아도 싣는다
import brief_const as C  # noqa: E402
from app_choice import choice, user_env, wanted  # noqa: E402
from cli_answer import copilot_program  # noqa: E402 — 대답하는 Copilot CLI 만 「있다」(VS Code 의 발판은 진짜가 없으면 못 띄운다)
from brief_inline import plain  # noqa: E402
from detach import start_detached  # noqa: E402
from brief_text import parse  # noqa: E402
import store as S  # noqa: E402

LINK_HEAD = "vscode://anthropic.claude-code/open?"   # 여는 주소는 이 처리기 하나다 — Claude Code 확장의 주소 처리기(채우기만 하고 안 보낸다)
APP_LINK_HEAD = "ghapp://session/new?prompt="        # Copilot 앱의 새 세션 — 채우기만 하고 안 보낸다. 웹을 거치는 주소(github.com/copilot/app)는 말이 밖으로 나가 안 쓴다
EXTENSION_ID = "anthropic.claude-code"
HANDLER_KEY, APP_HANDLER_KEY = r"vscode\shell\open\command", r"ghapp\shell\open\command"   # HKEY_CLASSES_ROOT 아래 — 사용자 설치(HKCU)와 모든 사용자 설치(HKLM)를 합쳐 보인다
WORK_ENV = "PAISETUP_WORK"                     # 작업 폴더 — 설치기가 사용자 환경값으로 심는다
EXT_ENV = "VSCODE_EXTENSIONS"                  # VS Code 가 확장 자리로 먼저 읽는 값
URL_MOST = 32_000                              # 여는 주소의 끝 — Windows 명령 줄 한도(32,767)가 자다. 넘기면 주소가 끝까지 안 간다
STEP_S = 0.05                                  # 작업 폴더 창이 맨 위에 섰나를 다시 보는 사이
# Copilot 에 보내는 한 줄 — 부탁 글은 파일로 주고 인자에는 이 한 줄만 싣는다(머리말의 ⚠). 자리에 이 글자가 들면 cmd.exe 가 다시 읽어 안 띄운다
COPILOT_ASK = "보고 창에서 보낸 부탁입니다 — {path} 를 읽고 그 부탁대로 해 주세요. → 뒤가 빈 물음이 있으면 그 답부터 여쭤 주세요."
CMD_UNSAFE = set('&|<>^%"!')
# 손이 띄운 쪽에서 물려받았을 수 있는 표지 — VS Code 를 띄우고 주소를 열기 전에(맡긴 일의 지킴이는 claude 를 띄우기 전에) 손의 환경에서 걷는다.
# 앞의 여섯은 이 PC 에서 도는 Claude Code 세션의 것이다(창 곁의 손을 대화가 띄웠으면 손이 든다) —
# 꺼져 있던 VS Code 가 물려받으면 그 터미널에서 띄운 claude 가 「세션 안의 세션」으로
# 읽는다(확장이 제 손을 띄울 때 걷는 이름과 같다). 뒤는 VS Code 확장 호스트가 제 아래 프로세스에 거는 것이다(대화가 VS Code 의 Claude Code
# 였으면 손까지 내려온다) — ELECTRON_RUN_AS_NODE 를 든 Code.exe 는 창을 안 띄우고 Node 로 돈다
CARRIED_MARKS = ("CLAUDECODE", "CLAUDE_CODE_CHILD_SESSION", "CLAUDE_CODE_ENTRYPOINT", "CLAUDE_CODE_SSE_PORT", "TRACEPARENT", "TRACESTATE",
                 "ELECTRON_RUN_AS_NODE", "VSCODE_IPC_HOOK", "VSCODE_IPC_HOOK_CLI", "VSCODE_PID", "VSCODE_CWD", "VSCODE_NLS_CONFIG",
                 "VSCODE_HANDLES_UNCAUGHT_ERRORS", "VSCODE_ESM_ENTRYPOINT", "VSCODE_CODE_CACHE_PATH", "VSCODE_CRASH_REPORTER_PROCESS_TYPE")

OPENED, NO_VSCODE, NO_WORK, TOO_LONG, NOT_READY, FAILED = C.OPENED, "novscode", "nowork", "toolong", "notready", "failed"
APP_ALLOW = "앱이 새 세션을 열지 물으면(Start a new session?) Allow 를 누르시고, 채워 둔 말을 확인하신 뒤 보내시면 비서가 시작합니다."
COPILOT_OPENED = ("Copilot 을 새 창에 열고 부탁을 보냈습니다 · {when} — 작업 폴더에서 돕니다. 창이 뒤에 떴으면 작업 표시줄에서 그 창을 "
                  "누르세요. 보낸 글: {path}")
FAIL_HEAD = "대화를 열지 못했습니다 — "
WORDS = {
    "front": "VS Code 에 대화를 열었습니다 · {when} — 입력 칸에 채워 둔 말을 확인하시고 Enter 를 누르시면 비서가 시작합니다.",
    "behind": ("VS Code 에 대화를 열었습니다 · {when} — 그 창은 이 창 뒤에 떠 있습니다. 작업 표시줄에서 깜빡이는 VS Code 를 누르시면 "
               "입력 칸에 채워 둔 말이 보이고, 확인하시고 Enter 를 누르시면 비서가 시작합니다."),
    "app_front": "Copilot 앱을 열었습니다 · {when} — " + APP_ALLOW,
    "app_behind": "Copilot 앱을 열었습니다 · {when} — 그 창은 이 창 뒤에 떠 있을 수 있습니다. 작업 표시줄에서 Copilot 을 누르시고, " + APP_ALLOW,
    NO_VSCODE: FAIL_HEAD + C.ASK_NO_VSCODE,
    "unsafe": FAIL_HEAD + "작업 폴더 경로({path})에 Copilot 에 넘길 수 없는 글자가 있습니다. 쓰시는 대화 창에서 말씀해 주세요.",
    NO_WORK: FAIL_HEAD + "작업 폴더{where}가 없습니다. 설치 프로그램(PAI Setup)을 다시 돌리시면 생깁니다.",
    TOO_LONG: FAIL_HEAD + "말이 너무 길어 대화 앱에 넘길 수 없습니다. 줄여서 다시 눌러 주세요.",
    NOT_READY: FAIL_HEAD + "VS Code 의 작업 폴더 창이 서지 않았습니다. VS Code 에서 작업 폴더({path})를 열어 보시고 다시 눌러 주세요.",
    FAILED: FAIL_HEAD + "대화 앱을 여는 데서 멈췄습니다({why}). 다시 눌러 주세요.",
    "app_unseen": FAIL_HEAD + "Copilot 앱의 창이 서지 않았습니다. 앱을 열어 보시고 다시 눌러 주세요.",
}


# ── 찾기 — VS Code · 확장 · 작업 폴더 ─────────────────────────────────────────

def handler_exe(key: str) -> pathlib.Path | None:
    """등록된 주소 처리기(`key`)의 실행 파일(`"…\\Code.exe" --open-url -- "%1"` 의 첫 칸) — 없거나 그 파일이 없으면 None."""
    try:
        import winreg
        with winreg.OpenKey(winreg.HKEY_CLASSES_ROOT, key) as k:
            command = str(winreg.QueryValueEx(k, "")[0])
    except (ImportError, OSError):
        return None
    m = re.match(r'\s*(?:"([^"]+)"|(\S+))', command)
    exe = pathlib.Path(m.group(1) or m.group(2)) if m else None
    return exe if exe and exe.is_file() else None


def vscode_exe() -> pathlib.Path | None:
    """등록된 `vscode:` 처리기의 실행 파일 — 없으면 None."""
    return handler_exe(HANDLER_KEY)


def copilot_app() -> pathlib.Path | None:
    """등록된 `ghapp:` 처리기의 실행 파일(Copilot 데스크톱 앱) — 없으면 None."""
    return handler_exe(APP_HANDLER_KEY)


def extension_dir() -> pathlib.Path:
    """VS Code 가 확장을 찾는 자리 — VS Code 가 고르는 차례 그대로: `VSCODE_EXTENSIONS` · 홈의 `.vscode/extensions`. 설치판(사용자 · 모든
    사용자 설치 — 등록된 `vscode:` 처리기가 서는 판)은 휴대 판의 값(VSCODE_PORTABLE)을 안 읽는다."""
    given = os.environ.get(EXT_ENV, "").strip()
    return pathlib.Path(given) if given else pathlib.Path.home() / ".vscode" / "extensions"


def has_extension() -> bool:
    """VS Code 확장 폴더에 Claude Code 확장(`EXTENSION_ID`)이 깔렸나."""
    return any((p / "package.json").is_file() for p in extension_dir().glob(EXTENSION_ID + "-*"))


def claude_ready() -> bool:
    """VS Code 의 Claude Code 로 열 수 있나 — 등록된 VS Code 와 그 Claude Code 확장이 있다."""
    return vscode_exe() is not None and has_extension()


class Way(NamedTuple):
    """부탁을 여는 길 — 앱(`C.CLI_CLAUDE` · `C.COPILOT_APP` · `C.CLI_COPILOT` · 없으면 "")과 그 실행 파일."""
    app: str
    exe: pathlib.Path | None


def claude_way() -> Way | None:
    """VS Code 의 Claude Code 로 여는 길 — 없으면 None."""
    return Way(C.CLI_CLAUDE, vscode_exe()) if claude_ready() else None


def cli_way() -> Way | None:
    """Copilot CLI 로 여는 길 — 대답하는 것이 없으면 None."""
    program = copilot_program()
    return Way(C.CLI_COPILOT, program) if program else None


def copilot_way() -> Way | None:
    """Copilot 으로 여는 길 — 말을 채워 두는 앱이 먼저, 없으면 CLI. 둘 다 없으면 None."""
    app = copilot_app()
    return Way(C.COPILOT_APP, app) if app else cli_way()


def way_of(folder: pathlib.Path | None) -> Way:
    """새 부탁을 여는 길 — 쓰시는 앱(`app_choice.wanted`)이 먼저고 가릴 것이 없으면 Claude 가 먼저다. 그 앱이 없으면 다른 앱으로 연다 — 창의 설명과
    연 뒤의 말이 어느 앱인지 댄다. 둘 다 없으면 앱이 ""."""
    ways = (copilot_way, claude_way) if wanted(folder).kind == C.CLI_COPILOT else (claude_way, copilot_way)
    return ways[0]() or ways[1]() or Way("", None)


def way_back(cli: str) -> Way | None:
    """이어 갈 대화를 여는 길 — 세션은 그것을 낸 명령줄(`cli`)에만 있다. 그 앱이 없으면 None."""
    return {C.CLI_CLAUDE: claude_way, C.CLI_COPILOT: cli_way}.get(cli, lambda: None)()


def can_choose(folder: pathlib.Path | None) -> bool:
    """창에서 앱을 고르게 하나 — 이미 고르셨거나, 두 앱의 명령줄이 다 이 PC 에 있을 때. 하나뿐이면 고를 것이 없다."""
    return bool(choice(folder)) or (shutil.which(C.CLI_CLAUDE) is not None and copilot_program() is not None)


def openers(folder: pathlib.Path | None) -> dict[str, str]:
    """창에서 앱을 고르는 PC(`can_choose`)에서 고르심마다 새 부탁을 여는 앱 — {갈래: 앱}. 창이 고르심을 따라 설명을 바꾼다. 고를 것이 없으면 빈 것."""
    if not can_choose(folder):
        return {}
    claude, copilot = claude_way(), copilot_way()
    return {C.CLI_CLAUDE: (claude or copilot or Way("", None)).app, C.CLI_COPILOT: (copilot or claude or Way("", None)).app}


def opener(folder: pathlib.Path | None) -> str:
    """새 부탁을 여는 앱(`way_of`) — 없으면 빈 글(부탁 칸이 안 선다). 작업 폴더는 누를 때 본다(없으면 그 까닭을 창에 적는다)."""
    return way_of(folder).app


def work_value() -> str:
    """작업 폴더로 적힌 글 그대로 — 안 심겼으면 ""."""
    return user_env(WORK_ENV, os.environ.get(WORK_ENV, ""))


def work_folder() -> tuple[pathlib.Path | None, str]:
    """(작업 폴더, 받은 값) — 값이 없거나 그 폴더가 없으면 폴더 자리가 None."""
    raw = work_value().strip().strip('"')
    if not raw:
        return None, ""
    path = pathlib.Path(raw)
    return (path if path.is_dir() else None), raw


# ── 첫마디 · 주소 ────────────────────────────────────────────────────────────

def prefill(words: str, title: str, brief: pathlib.Path | None) -> str:
    """입력 칸에 채울 글 — 친 말, 빈 줄, 어느 보고 창에서 보낸 부탁인가, 그 보고 글의 자리. 친 말은 고치지 않는다."""
    lines = [words, "", f"— {title} 창에서 보낸 부탁입니다" if title else "— 보고 창에서 보낸 부탁입니다"]
    return "\n".join(lines + ([f"· 보고 글: {brief}"] if brief else []))


def link(text: str, session: str = "", app: str = C.CLI_CLAUDE) -> str:
    """여는 주소. Copilot 앱(`app`)이면 글을 한 번 인코딩한 새 세션의 주소다. VS Code 의 Claude Code 면 글을 두 번 퍼센트 인코딩한다(VS Code 가 한 번 · 확장이 한 번 푼다). `session` 을 주면 그 대화를 이어 연다(뒤에서 돈 실행의
    세션 — 확장의 세션 목록에 드는 것만 이어진다: 작업 폴더에서 돌았고, 띄운 쪽 이름이 프로그램의 것(`sdk-*`)이 아니다. 목록에 없으면 확장은
    새 대화를 연다)."""
    if app == C.COPILOT_APP:
        return APP_LINK_HEAD + urllib.parse.quote(text, safe="")
    head = LINK_HEAD + (f"session={urllib.parse.quote(session, safe='')}&" if session else "")
    return head + "prompt=" + urllib.parse.quote(urllib.parse.quote(text, safe=""), safe="")


# ── VS Code 창 — 표준 라이브러리(ctypes)의 Win32 만. 프로세스 목록 · 명령 줄은 안 읽는다 ─────────────

def _user32():
    """창을 묻고 앞으로 올리는 user32 의 Win32 함수를 인자 · 반환 꼴을 매겨 싣는다."""
    import ctypes
    import ctypes.wintypes as wt
    u = ctypes.WinDLL("user32", use_last_error=True)
    u.GetForegroundWindow.restype = wt.HWND
    u.GetWindowTextLengthW.argtypes = [wt.HWND]
    u.GetWindowTextW.argtypes = [wt.HWND, wt.LPWSTR, ctypes.c_int]
    u.GetWindowThreadProcessId.argtypes = [wt.HWND, ctypes.POINTER(wt.DWORD)]
    u.IsWindowVisible.argtypes = [wt.HWND]
    u.GetWindow.argtypes = [wt.HWND, ctypes.c_uint]
    u.GetWindow.restype = wt.HWND
    u.SetForegroundWindow.argtypes = [wt.HWND]
    return u


def _image(pid: int) -> str:
    """프로세스 번호 `pid` 의 실행 파일 경로 — 못 물으면 빈 글."""
    import ctypes
    import ctypes.wintypes as wt
    k = ctypes.WinDLL("kernel32", use_last_error=True)
    k.OpenProcess.restype = wt.HANDLE
    k.QueryFullProcessImageNameW.argtypes = [wt.HANDLE, wt.DWORD, wt.LPWSTR, ctypes.POINTER(wt.DWORD)]
    h = k.OpenProcess(0x1000, False, pid)          # PROCESS_QUERY_LIMITED_INFORMATION — 실행 파일의 이름만 묻는다
    if not h:
        return ""
    try:
        buf = ctypes.create_unicode_buffer(1024)
        n = wt.DWORD(len(buf))
        return buf.value if k.QueryFullProcessImageNameW(h, 0, buf, ctypes.byref(n)) else ""
    finally:
        k.CloseHandle(h)


def top_window(exe: pathlib.Path) -> tuple[int, str] | None:
    """그 앱의 창들 가운데 z 차례 맨 위 — (핸들, 제목). 그 실행 파일이 띄운, 보이고 제목이 있는 맨 위 창(주인 없는 창)만 센다. 없으면 None."""
    import ctypes
    import ctypes.wintypes as wt
    u = _user32()
    want = os.path.normcase(str(exe))
    found: list[tuple[int, str]] = []

    def each(hwnd, _):
        if not u.IsWindowVisible(hwnd) or u.GetWindow(hwnd, 4):     # GW_OWNER — 대화 상자 따위는 안 센다
            return True
        n = u.GetWindowTextLengthW(hwnd)
        if not n:
            return True
        pid = wt.DWORD()
        u.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
        if os.path.normcase(_image(pid.value)) != want:
            return True
        buf = ctypes.create_unicode_buffer(n + 1)
        u.GetWindowTextW(hwnd, buf, n + 1)
        found.append((int(hwnd), buf.value))
        return False                               # EnumWindows 는 z 차례 위에서부터 낸다 — 첫 것이 맨 위다
    u.EnumWindows(ctypes.WINFUNCTYPE(wt.BOOL, wt.HWND, wt.LPARAM)(each), 0)
    return found[0] if found else None


def names_folder(title: str, name: str) -> bool:
    """제목이 그 폴더를 대나 — VS Code 설정 `window.title` 의 기본 꼴(「편집기 - 폴더 - Visual Studio Code」 · 「폴더 - Visual Studio Code」)."""
    return f" - {name} - " in title or title.startswith(f"{name} - ")


def shed_marks() -> None:
    """손의 환경에서 물려받은 표지(`CARRIED_MARKS`)를 걷는다 — 손이 띄우는 VS Code 와 손이 여는 주소(ShellExecute 가 손의 환경을 넘긴다)가
    다 이 환경을 받는다. 사람이 둔 VS Code 의 값(VSCODE_APPDATA · VSCODE_EXTENSIONS)은 그대로 둔다."""
    for name in [k for k in os.environ if k.upper() in CARRIED_MARKS]:
        os.environ.pop(name, None)


@contextlib.contextmanager
def token_free() -> Iterator[None]:
    """Copilot 을 띄우는 동안만 저장된 로그인을 가리는 값(`C.COPILOT_DROP_ENV`)을 손의 환경에서 걷는다 — 나가면 되돌린다(VS Code 도 이 환경을
    받는다)."""
    held = {k: os.environ.pop(k) for k in C.COPILOT_DROP_ENV if k in os.environ}
    try:
        yield
    finally:
        os.environ.update(held)


def raise_folder(exe: pathlib.Path, work: pathlib.Path) -> None:
    """`Code.exe <작업 폴더>` — 그 폴더 창이 있으면 VS Code 창들 맨 위로 올리고, 없으면 새 창으로 연다. 기다리지 않는다. 꺼져 있던 VS Code 를
    이 부름이 띄우면 그 VS Code 가 손보다 오래 산다 — 손이 든 작업 묶음(job)에서 떼어 띄운다."""
    cmd = [str(exe), str(work)]
    failed = start_detached(lambda kw: subprocess.Popen(cmd, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                                                        close_fds=True, cwd=str(work), **kw))
    if failed is not None:
        raise failed


def wait_top(exe: pathlib.Path, name: str | None, ceiling: float, tick=lambda: None) -> int | None:
    """그 앱의 맨 위 창의 제목이 폴더 `name` 을 댈 때까지(None 이면 창이 설 때까지) — 그 창의 핸들. 천장까지 안 서면 None. 기다리는 동안 `tick` 을 거듭 부른다(손이 살아 있다는
    숨 표 — 꺼져 있던 앱이 뜨는 동안 창이 손을 없다고 읽지 않게)."""
    end = time.monotonic() + ceiling
    while True:
        top = top_window(exe)
        if top and (name is None or names_folder(top[1], name)):
            return top[0]
        if time.monotonic() >= end:
            return None
        tick()
        time.sleep(STEP_S)


def bring_forward(hwnd: int) -> bool:
    """그 창을 앞에 세워 본다 — 섰으면 True. Windows 는 사람이 다른 창을 쓰는 동안 뒤의 프로세스가 앞 창을 바꾸는 것을 막는다. 그때는 그 창의
    작업 표시줄 단추를 그 창이 앞에 설 때까지 깜빡인다(FlashWindowEx). 흉내 낸 입력은 쓰지 않는다."""
    import ctypes
    import ctypes.wintypes as wt
    u = _user32()
    if u.SetForegroundWindow(hwnd) and int(u.GetForegroundWindow() or 0) == hwnd:
        return True

    class FLASHWINFO(ctypes.Structure):
        _fields_ = [("cbSize", wt.UINT), ("hwnd", wt.HWND), ("dwFlags", wt.DWORD), ("uCount", wt.UINT), ("dwTimeout", wt.DWORD)]
    flash_all_until_front = 0x3 | 0xC              # FLASHW_ALL · FLASHW_TIMERNOFG
    u.FlashWindowEx(ctypes.byref(FLASHWINFO(ctypes.sizeof(FLASHWINFO), hwnd, flash_all_until_front, 0, 0)))
    return False


# ── 부탁 하나 ───────────────────────────────────────────────────────────────

def brief_of(folder: pathlib.Path, page: str) -> tuple[str, pathlib.Path | None]:
    """누른 창(`page` — 그 창의 파일 이름)의 보고 이름과 보고 글의 자리 — 그 글이 없으면(`store.page_brief`) ("", None)."""
    got = S.page_brief(folder, page)
    if got is None:
        return "", None
    md, text = got
    return plain(parse(text).title or "").strip(), md.resolve()


def folder_front(exe: pathlib.Path, work: pathlib.Path, tick) -> tuple[int | None, str, str]:
    """VS Code 의 작업 폴더 창을 맨 위에 세운다 — 주소는 맨 위 창에 열린다. 내는 것 — (그 창의 핸들, "", "") 이나 (None, 끝, 그 창에 적을 말)."""
    try:
        raise_folder(exe, work)
    except OSError as exc:
        return None, FAILED, WORDS[FAILED].format(why=type(exc).__name__)
    hwnd = wait_top(exe, work.name, C.ASK_OPEN_CEILING_S, tick)
    return (hwnd, "", "") if hwnd is not None else (None, NOT_READY, WORDS[NOT_READY].format(path=work))


def open_copilot(program: pathlib.Path, work: pathlib.Path, text: str, session: str, when: str) -> tuple[str, str]:
    """Copilot CLI 판 — 부탁 글을 작업 폴더의 `ASK_DIR` 에 쓰고 `copilot [--resume=<세션>] -i <한 줄>` 을 작업 폴더에서 새 콘솔로 떼어 띄운다. 기다리지
    않는다. 내는 것 — (끝, 그 창에 적을 말). 자리에 cmd.exe 가 읽는 글자(`CMD_UNSAFE`)가 들면 아무것도 안 쓰고 안 띄운다."""
    path = work / C.ASK_DIR / f"{datetime.now():%Y%m%d-%H%M%S}-{secrets.token_hex(3)}.md"
    line = COPILOT_ASK.format(path=path.as_posix())
    if CMD_UNSAFE & set(line):
        return FAILED, WORDS["unsafe"].format(path=work)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    cmd = [str(program), *([f"--resume={session}"] if session else []), "-i", line]
    with token_free():
        failed = start_detached(lambda kw: subprocess.Popen(cmd, close_fds=True, cwd=str(work), **console(kw)))
    if failed is not None:
        return FAILED, WORDS[FAILED].format(why=type(failed).__name__)
    return OPENED, COPILOT_OPENED.format(when=when, path=path)


def console(kw: dict) -> dict:
    """떼어 띄우는 인자에서 창 없는 깃발을 걷고 새 콘솔 창을 세운다 — 사람이 그 창에서 Copilot 과 이어 말한다."""
    if os.name != "nt":
        return kw
    return {**kw, "creationflags": (kw.get("creationflags", 0) & ~subprocess.CREATE_NO_WINDOW) | subprocess.CREATE_NEW_CONSOLE}


def take(folder: pathlib.Path, words: str, page: str, when: str, tick=lambda: None, session: str = "", cli: str = "") -> tuple[str, str]:
    """부탁 하나를 연다 — (끝, 그 창에 적을 말). `words` 는 친 말 그대로, `page` 는 누른 창의 파일 이름, `when` 은 말에 넣을 연 때, `tick` 은
    앱의 창을 기다리는 동안 거듭 부를 것, `session` 은 이어 갈 대화(없으면 새 대화), `cli` 는 그 세션을 낸 명령줄. 여는 길 — 이어 갈 대화면 그것을
    낸 앱(`way_back`), 그 앱이 없거나 새 부탁이면 쓰시는 앱(`way_of` — 세션은 안 잇는다). 길 · 작업 폴더 · 주소의 길이를 먼저 보고, 하나라도 아니면
    아무것도 안 띄운다. 부작용 — 이 프로세스의 환경에서 물려받은 표지를 걷는다(`shed_marks`)."""
    back = way_back(cli) if session else None
    app, exe = back or way_of(folder)
    if not app:
        return NO_VSCODE, WORDS[NO_VSCODE]
    work, raw = work_folder()
    if work is None:
        return NO_WORK, WORDS[NO_WORK].format(where=f"({raw})" if raw else "")
    text = prefill(words, *brief_of(folder, page))
    session = session if back else ""
    if app == C.CLI_COPILOT:
        shed_marks()
        return open_copilot(exe, work, text, session, when)
    by_app = app == C.COPILOT_APP
    url = link(f"{text}\n· 작업 폴더: {work}" if by_app else text, session, app)
    if len(url) > URL_MOST:
        return TOO_LONG, WORDS[TOO_LONG]
    shed_marks()
    hwnd = None
    if not by_app:
        hwnd, end, said = folder_front(exe, work, tick)
        if hwnd is None:
            return end, said
    try:
        with token_free() if by_app else contextlib.nullcontext():
            os.startfile(url)                      # ShellExecute — 등록된 처리기(VS Code · Copilot 앱)가 손의 환경을 물려받는다
    except (OSError, ValueError) as exc:
        return FAILED, WORDS[FAILED].format(why=type(exc).__name__)
    hwnd = hwnd or wait_top(exe, None, C.ASK_OPEN_CEILING_S, tick)
    if hwnd is None:
        return NOT_READY, WORDS["app_unseen"]
    return OPENED, WORDS[("app_" if by_app else "") + ("front" if bring_forward(hwnd) else "behind")].format(when=when)

