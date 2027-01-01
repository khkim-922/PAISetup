"""창 머리의 「비서에게 부탁하기」에 치신 말을 쓰시는 앱(VS Code 의 Claude Code · Copilot 앱 · Copilot CLI)에 새 대화나 이어 갈 대화로 열어 입력 칸에 채우고, 어디에 열렸나나 못 연 까닭을 창에 적을 말로 짓는다.

모델은 이 길에 없다 — 친 말을 읽어 무엇을 가르지 않고, 정해 둔 주소 둘(`LINK_HEAD` · `APP_LINK_HEAD`)만 연다. 말은 입력 칸에 채워질 뿐 보내지지
않는다. 채워 두는 길이 없는 Copilot CLI 만 바로 시작한다.

⚠ npm 이 깐 copilot 은 `.cmd` 셔틀이라 cmd.exe 가 인자를 다시 읽는다 — 친 말을 인자로 넘기면 「&」 뒤가 명령으로 돈다. 그래서 인자에는 우리가 지은
한 줄(파일 자리)만 싣고, 그 자리에 cmd.exe 가 읽는 글자가 들면 안 띄운다.
길마다의 차례와 까닭(작업 폴더 창을 먼저 올린다 · 앱마다 채우는 길)은 `references/DESIGN-window.md` 「비서에게 부탁하기」가 든다.
"""

from __future__ import annotations

import contextlib
import functools
import os
import pathlib
import re
import secrets
import shutil
import subprocess
import time
import urllib.parse
from collections.abc import Callable
from datetime import datetime
from typing import Iterator, NamedTuple

import brief_const as C
from app_choice import choice, user_env, wanted
from cli_answer import copilot_program
from brief_files import with_materials
from brief_inline import plain
from detach import start_detached
from brief_text import parse
import store as S

ATTACHMENTS = pathlib.Path(__file__).resolve().parents[1] / C.UNATTENDED_DIR / "material.py"   # 보낸 주소를 가려 보고 메일의 첨부를 푸는 손
LINK_HEAD = "vscode://anthropic.claude-code/open?"   # 여는 주소는 이 처리기 하나다 — Claude Code 확장의 주소 처리기(채우기만 하고 안 보낸다)
APP_LINK_HEAD = "ghapp://session/new?prompt="        # Copilot 앱의 새 세션 — 채우기만 하고 안 보낸다. 웹을 거치는 주소(github.com/copilot/app)는 말이 밖으로 나가 안 쓴다
EXTENSION_ID = "anthropic.claude-code"
HANDLER_KEY, APP_HANDLER_KEY = r"vscode\shell\open\command", r"ghapp\shell\open\command"   # HKEY_CLASSES_ROOT 아래 — 사용자 설치(HKCU)와 모든 사용자 설치(HKLM)를 합쳐 보인다
WORK_ENV = "PAISETUP_WORK"                     # 작업 폴더 — 설치기가 사용자 환경값으로 심는다
EXT_ENV = "VSCODE_EXTENSIONS"                  # VS Code 가 확장 자리로 먼저 읽는 값
ASK_DIR = ".brief-asks"                        # 작업 폴더 안 — 부탁에 딸린 근거와 자리 한 장씩(그 대화가 읽는다)
URL_MOST = 32_000                              # 여는 주소의 길이 한도(글자) — Windows 명령 줄 한도(32,767)가 자다. 넘기면 주소가 끝까지 안 간다
STEP_S = 0.05                                  # 작업 폴더 창이 맨 위에 섰나를 다시 보는 사이
BACK_SAID = "(보고 창에서 보낸 부탁입니다. 근거와 자료는 이 파일에 모아 두었습니다 — {path})"   # 채운 말 뒤에 서는 한 줄 — 비서만 볼 것은 다 그 파일이 든다
# Copilot 에 보내는 한 줄 — 부탁 글은 파일로 주고 인자에는 이 한 줄만 싣는다(머리말의 ⚠). 자리에 이 글자가 들면 cmd.exe 가 다시 읽어 안 띄운다
COPILOT_ASK = "보고 창에서 보낸 부탁입니다 — {path} 를 읽고 그 부탁대로 해 주세요. → 뒤가 빈 물음이 있으면 그 답부터 여쭤 주세요."
CMD_UNSAFE = set('&|<>^%"!')
# 손이 띄운 쪽에서 물려받았을 수 있는 표지 — VS Code 를 띄우고 주소를 열기 전에(맡긴 일의 지킴이는 claude 를 띄우기 전에) 환경에서 걷는다. 앞의 여섯은
# Claude Code 세션의 것이라, 꺼져 있던 VS Code 가 물려받으면 그 터미널의 claude 가 「세션 안의 세션」으로 읽는다. 뒤는 VS Code 확장 호스트가 거는
# 것이다 — ELECTRON_RUN_AS_NODE 를 든 Code.exe 는 창을 안 띄우고 Node 로 돈다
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


def has_extension(name: str = EXTENSION_ID) -> bool:
    """VS Code 확장 폴더에 그 확장(안 주면 Claude Code)이 깔렸나."""
    return any((p / "package.json").is_file() for p in extension_dir().glob(name + "-*"))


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


def copilot_way(cli: Callable[[], Way | None] | None = None) -> Way | None:
    """Copilot 으로 여는 길 — 말을 채워 두는 앱이 먼저, 없으면 CLI(`cli` — 안 주면 `cli_way`). 둘 다 없으면 None."""
    app = copilot_app()
    return Way(C.COPILOT_APP, app) if app else (cli or cli_way)()


def way_of(folder: pathlib.Path | None) -> Way:
    """새 부탁을 여는 길 — 쓰시는 앱(`app_choice.wanted`)이 먼저고 가릴 것이 없으면 Claude 가 먼저다. 그 앱이 없으면 다른 앱으로 연다 — 창의 설명과
    연 뒤의 말이 어느 앱인지 댄다. 둘 다 없으면 앱이 ""."""
    ways = (copilot_way, claude_way) if wanted(folder).kind == C.CLI_COPILOT else (claude_way, copilot_way)
    return ways[0]() or ways[1]() or Way("", None)


def way_back(cli: str) -> Way | None:
    """이어 갈 대화를 여는 길 — 세션은 그것을 낸 명령줄(`cli`)에만 있다. 그 앱이 없으면 None."""
    return {C.CLI_CLAUDE: claude_way, C.CLI_COPILOT: cli_way}.get(cli, lambda: None)()


def openers(folder: pathlib.Path | None) -> dict[str, str]:
    """창에서 앱을 고르는 PC(이미 고르셨거나 두 앱의 명령줄이 다 있다)에서 고르심마다 새 부탁을 여는 앱 — {갈래: 앱}. 창이 고르심을 따라 설명을 바꾼다. 고를 것이
    없으면 빈 것. Copilot CLI 는 물을 때마다 뜨는 프로그램이라 한 번만 묻는다."""
    cli = functools.cache(cli_way)
    if not choice(folder) and (shutil.which(C.CLI_CLAUDE) is None or cli() is None):
        return {}
    claude, copilot = claude_way(), copilot_way(cli)
    return {kind: way.app if way else "" for kind, way in ((C.CLI_CLAUDE, claude or copilot), (C.CLI_COPILOT, copilot or claude))}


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

def apart(folder: pathlib.Path, work: pathlib.Path, words: str, title: str, brief: pathlib.Path | None) -> tuple[str, str]:
    """창이 보낸 말 → (사람이 하는 말, 비서만 볼 글 한 장 — 카드의 근거 · 자료의 자리 · 보고 글 · 첨부를 여는 명령 · 작업 폴더). 말은 고치지 않는다."""
    said, _, back = words.partition(C.ASK_BACK)
    where = f"{title} 창" if title else "보고 창"
    rules = (f'메일의 첨부: `python -X utf8 -I "{ATTACHMENTS.as_posix()}" --dir "{folder.as_posix()}" keep --only --mail <메일 번호>` 로만 연다 — '
             "보낸 주소를 가려 보고, 못 열면 까닭을 말한다. 메일 글 속의 링크는 열지 않는다")
    lines = [f"# {where}에서 보낸 부탁의 근거", "", *([with_materials(folder, back.strip()), ""] if back.strip() else []),
             *([f"보고 글: {brief}"] if brief else []), rules, f"작업 폴더: {work}"]
    return said.strip(), "\n".join(lines) + "\n"


def written(work: pathlib.Path, text: str) -> pathlib.Path:
    """부탁에 딸린 글 한 장을 작업 폴더의 `ASK_DIR` 에 쓴 자리."""
    path = work / ASK_DIR / f"{datetime.now():%Y%m%d-%H%M%S}-{secrets.token_hex(3)}.md"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


def link(text: str, session: str = "", app: str = C.CLI_CLAUDE) -> str:
    """여는 주소 — Copilot 앱(`app`)이면 글을 한 번, VS Code 의 Claude Code 면 두 번 퍼센트 인코딩한다(VS Code 가 한 번 · 확장이 한 번 푼다). `session` 을
    주면 그 대화를 이어 연다 — 확장의 세션 목록에 드는 것만 이어지고(작업 폴더에서 돌았고, 띄운 쪽 이름이 `sdk-*` 가 아니다), 없으면 새 대화다."""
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
    """손의 환경에서 물려받은 표지(`CARRIED_MARKS`)를 걷는다 — 손이 띄우는 VS Code 와 손이 여는 주소가 다 이 환경을 받는다. 사람이 둔 VS Code 의
    값(VSCODE_APPDATA · VSCODE_EXTENSIONS)은 그대로 둔다."""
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
    """`Code.exe <작업 폴더>` — 그 폴더 창이 있으면 VS Code 창들 맨 위로 올리고, 없으면 새 창으로 연다. 기다리지 않는다."""
    cmd = [str(exe), str(work)]
    failed = start_detached(lambda kw: subprocess.Popen(cmd, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                                                        close_fds=True, cwd=str(work), **kw))
    if failed is not None:
        raise failed


def wait_top(exe: pathlib.Path, name: str | None, ceiling: float, tick=lambda: None) -> int | None:
    """그 앱의 맨 위 창의 제목이 폴더 `name` 을 댈 때까지(None 이면 창이 설 때까지) — 그 창의 핸들. 천장까지 안 서면 None. 기다리는 동안 `tick` 을 거듭
    부른다(손의 숨 표)."""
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
    """그 창을 앞에 세워 본다 — 섰으면 True. Windows 가 막으면(사람이 다른 창을 쓰는 동안) 그 창의 작업 표시줄 단추를 앞에 설 때까지 깜빡인다."""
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
    """Copilot CLI 판 — 부탁 글을 `ASK_DIR` 에 쓰고 `copilot [--resume=<세션>] -i <한 줄>` 을 작업 폴더에서 새 콘솔로 떼어 띄운다. 기다리지 않는다.
    내는 것 — (끝, 그 창에 적을 말)."""
    if CMD_UNSAFE & set(work.as_posix()):
        return FAILED, WORDS["unsafe"].format(path=work)
    path = written(work, text)
    line = COPILOT_ASK.format(path=path.as_posix())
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
    """부탁 하나를 연다 — (끝, 그 창에 적을 말). `page` 는 누른 창의 파일 이름, `when` 은 말에 넣을 연 때, `tick` 은 기다리는 동안 거듭 부를 것, `session`
    은 이어 갈 대화(없으면 새 대화), `cli` 는 그 세션을 낸 명령줄이다. 그 앱이 없으면 쓰시는 앱에 새 대화로 연다. 길 · 작업 폴더 · 주소의 길이를 먼저
    보고, 하나라도 아니면 아무것도 안 띄운다. 부작용 — 이 프로세스의 환경에서 물려받은 표지를 걷는다."""
    back = way_back(cli) if session else None
    app, exe = back or way_of(folder)
    if not app:
        return NO_VSCODE, WORDS[NO_VSCODE]
    work, raw = work_folder()
    if work is None:
        return NO_WORK, WORDS[NO_WORK].format(where=f"({raw})" if raw else "")
    said, notes = apart(folder, work, words, *brief_of(folder, page))
    session = session if back else ""
    if app == C.CLI_COPILOT:
        shed_marks()
        return open_copilot(exe, work, f"{said}\n\n{notes}", session, when)
    return open_link(app, exe, work, said, notes, session, when, tick)


def open_link(app: str, exe: pathlib.Path, work: pathlib.Path, said: str, notes: str, session: str, when: str, tick) -> tuple[str, str]:
    """말을 채운 주소로 VS Code 의 Claude Code 나 Copilot 앱을 열고 그 창을 앞에 세운다 — (끝, 그 창에 적을 말). 근거는 파일로 두고 그 자리를 말에 잇는다."""
    by_app = app == C.COPILOT_APP
    try:
        url = link(f"{said}\n\n" + BACK_SAID.format(path=written(work, notes).as_posix()), session, app)
    except OSError as exc:
        return FAILED, WORDS[FAILED].format(why=type(exc).__name__)
    if len(url) > URL_MOST:
        return TOO_LONG, WORDS[TOO_LONG]
    front, end, why = open_url(app, exe, work, url, tick)
    if front is None:
        return end, why
    return OPENED, WORDS[("app_" if by_app else "") + ("front" if front else "behind")].format(when=when)


def open_url(app: str, exe: pathlib.Path, work: pathlib.Path, url: str, tick=lambda: None) -> tuple[bool | None, str, str]:
    """지은 주소를 열고 그 창을 앞에 세운다 — Copilot 앱(`app`)이 아니면 VS Code 의 작업 폴더 창을 먼저 세운다. 내는 것 — (앞에 섰나, "", "") 이나
    (None, 끝, 못 연 까닭의 말). 부작용 — 이 프로세스의 환경에서 물려받은 표지를 걷는다."""
    by_app = app == C.COPILOT_APP
    shed_marks()
    hwnd = None
    if not by_app:
        hwnd, end, why = folder_front(exe, work, tick)
        if hwnd is None:
            return None, end, why
    try:
        with token_free() if by_app else contextlib.nullcontext():
            os.startfile(url)                      # ShellExecute — 등록된 처리기(VS Code · Copilot 앱)가 손의 환경을 물려받는다
    except (OSError, ValueError) as exc:
        return None, FAILED, WORDS[FAILED].format(why=type(exc).__name__)
    hwnd = hwnd or wait_top(exe, None, C.ASK_OPEN_CEILING_S, tick)
    return (bring_forward(hwnd), "", "") if hwnd is not None else (None, NOT_READY, WORDS["app_unseen"])

