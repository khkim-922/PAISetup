"""심기 도우미들이 함께 쓰는 바탕 — 같은 상태 기계의 같은 부품을 한 자리에 둔다. 쓰는 도우미는 `agy-desktop-projects.py` ·
`copilot-desktop-projects.py` · `vscode-trust.py` · `codex-hook-trust.py` 다.

도우미는 앱이 떠 있나를 재고, 우리 기록(본 뿌리의 글 목록)을 읽고, 앱의 파일을 옆에 쓴 뒤 이름 바꾸기로 넣고, 한 줄 계약으로 멈춘다.
그 네 부품이 여기 있고, 도우미마다 다른 것(어느 실행 파일이 앱인가 · 기록 자리 · 앱의 파일 꼴)은 도우미가 든다.

도우미는 이 파일을 제 곁에서 경로로 싣는다(이름에 `-` 가 들어 import 문으로는 못 부른다) — 그래서 이 파일은 도우미 곁에 함께 실린다.

신뢰 열쇠를 심는 도우미 셋은 경로를 디스크의 철자로 견준다(`disk_key` · `disk_roots`) — 윈도는 같은 폴더를 8.3 짧은 이름(`RUNNER~1`)으로도
긴 이름으로도 부르고, `abspath` · `normpath` 는 짧은 이름을 펴지 않는다. 앱이 제 규칙(글자 그대로)으로 견주는 자리를 흉내 내는 곳은
일부러 안 쓴다. 검사는 이것을 안 불러 쓰고 제 자를 따로 든다 — 검사가 원본을 불러 쓰면 원본이 틀려도 초록이다.

내주는 이름: `Stop` · `error` · `any_process_image` · `read_seen_list` · `replace_into` · `disk_key` · `disk_roots`.
"""

import contextlib
import json
import os
import tempfile

PROCESS_QUERY_LIMITED_INFORMATION = 0x1000
PID_SLOTS, IMAGE_CHARS = 8192, 32768


def disk_key(path):
    """견주기 · 열쇠용 철자 — 링크와 짧은 이름을 편 절대 경로를 윈도면 소문자 · 역슬래시로."""
    return os.path.normcase(os.path.realpath(os.fspath(path)))


def disk_roots(paths):
    """같은 자리를 한 번만 — {disk_key: 편 경로}. 받은 차례를 잇는다."""
    out = {}
    for p in paths:
        real = os.path.realpath(os.fspath(p))
        out.setdefault(disk_key(real), real)
    return out


class Stop(Exception):
    """한 줄 계약으로 멈춘다 — `line` 이 표준 출력에 그대로 갈 줄이다."""
    def __init__(self, line):
        super().__init__(line)
        self.line = line


def error(kind, detail):
    return Stop(f'ERROR={kind}:{detail}')


def any_process_image(is_target):
    """`is_target(실행 파일 경로)` 가 참인 프로세스가 떠 있나 — 윈도 밖 · 목록을 못 읽을 때는 None. 프로세스마다 실행 파일 경로를 묻는다
    (같은 사용자의 것만 열린다)."""
    if os.name != 'nt':
        return None
    import ctypes
    from ctypes import wintypes
    psapi, k32 = ctypes.WinDLL('psapi'), ctypes.WinDLL('kernel32')
    k32.OpenProcess.restype = wintypes.HANDLE
    k32.OpenProcess.argtypes = (wintypes.DWORD, wintypes.BOOL, wintypes.DWORD)
    k32.QueryFullProcessImageNameW.argtypes = (wintypes.HANDLE, wintypes.DWORD, wintypes.LPWSTR,
                                               ctypes.POINTER(wintypes.DWORD))
    k32.CloseHandle.argtypes = (wintypes.HANDLE,)
    pids, got = (wintypes.DWORD * PID_SLOTS)(), wintypes.DWORD()
    if not psapi.EnumProcesses(pids, ctypes.sizeof(pids), ctypes.byref(got)):
        return None
    buf = ctypes.create_unicode_buffer(IMAGE_CHARS)
    for pid in pids[:got.value // ctypes.sizeof(wintypes.DWORD)]:
        h = k32.OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION, False, pid)
        if not h:
            continue
        try:
            n = wintypes.DWORD(IMAGE_CHARS)
            if k32.QueryFullProcessImageNameW(h, 0, buf, ctypes.byref(n)) and is_target(buf.value):
                return True
        finally:
            k32.CloseHandle(h)
    return False


def read_seen_list(path):
    """우리 기록(글 목록) — 없으면 빈 것. 못 읽거나 글 목록이 아니면 None 이다(부르는 쪽이 미룬다 — 「본 적 없음」으로 읽으면 사람이 뺀
    저장소를 다시 넣는다)."""
    try:
        with open(path, encoding='utf-8') as f:
            got = json.load(f)
    except FileNotFoundError:
        return set()
    except (OSError, ValueError):   # 잠겼다 · 폴더다 · 깨졌다
        return None
    return set(got) if isinstance(got, list) and all(isinstance(s, str) for s in got) else None


def replace_into(directory, dest, text):
    """`directory` 에 임시 파일로 쓰고 이름 바꾸기로 `dest` 에 넣는다 — 지켜보는 쪽이 반쯤 쓴 파일을 안 읽는다. 못 쓰면 임시 파일을 안
    남기고 OSError 를 올린다."""
    fd, tmp = tempfile.mkstemp(dir=directory, prefix='.paisetup-', suffix='.tmp')
    try:
        with os.fdopen(fd, 'w', encoding='utf-8', newline='') as f:
            f.write(text)
        os.replace(tmp, dest)
    except BaseException:
        with contextlib.suppress(OSError):
            os.unlink(tmp)
        raise
