"""세션을 시작할 때 이 PC 가 어느 자리(사내 · 사외 · VDI · 리모트)이고 코어와 남은 메모리가 얼마인지 한 줄로 알린다 — VDI 의 홈이 로그오프하면 사라지나와, 일을 몇이나 나란히 돌릴지는 이 수로 정하라는 말이 여기서 정해진다. 재는 손은 이 파일
하나다.

    python machine.py        # 세션 시작 줄 — 자리 · 논리 코어 · 메모리(잰 때와 함께) · 나란히 돌릴 일을 정하는 법

부르는 곳 — 세션 시작 훅(조각 `session-start/machine-line.sh`)이 이 줄을 세션에 싣고, 맡길 곳 조회(`carriers.py`)는 `capacity()` 를
불러 제 줄에 싣고, 무거운 일을 띄우기 직전의 모델은 줄이 댄 명령으로 다시 잰다.
읽는 것 — `PAISETUP_SITE`(설치기가 심는다) · 운영체제가 답하는 값 · 홈 폴더가 선 때. 망에 안 닿고 프로세스를 안 띄우고 아무것도 안 쓴다.
못 잰 칸은 「못 쟀다」로 적고 나머지를 낸다. 종료 — 늘 0.
⚠ 줄에 호스트 · 사람 이름을 싣지 않는다 — 다시 재는 명령의 경로도 홈을 `$HOME` 으로 적는다.
"""
import os
import shutil
import sys
import time
from pathlib import Path

GB = 2 ** 30
UNMEASURED = '못 쟀다'

# 홈 폴더가 이번 로그온에 섰다고 보는 폭(초) — 프로필은 로그온 시각의 앞뒤로 선다. 배포본 설치기의 `Test-FreshProfile` 과 같은 폭이다
FRESH_HOME_SECONDS = 15 * 60  # 홈이 이번 로그온에 새로 섰다고 보는 폭(초)
# Horizon 이 VDI 세션에 남기는 자취 — 접속한 쪽의 값(이름의 앞토막)과 VDI 쪽 에이전트의 열쇠. 접속하는 쪽 PC 에는 곁의 `Client` 열쇠만 선다
HORIZON_SESSION_KEY = 'Volatile Environment'
HORIZON_SESSION_PREFIX = 'ViewClient_'
HORIZON_AGENT_KEY = r'SOFTWARE\VMware, Inc.\VMware VDM\Agent'
# `PAISETUP_SITE` → (망의 이름, VDI 가 아닌 PC 의 이름)
SITES = {'inside': ('사내', '회사 PC(사내)'), 'outside': ('사외', '집 PC(사외이고 VDI 가 아니다)')}
SITE_UNKNOWN = ('사내 · 사외 모름', 'VDI 가 아닌 PC(사내 · 사외 모름)')
STORE_ALIASES = 'WindowsApps'   # 앱 실행 별칭이 서는 폴더 — 스토어로 깐 진짜 파이썬도 여기라 도는 해석기의 자리와 견준다

HOW_TO_USE = ('나란히 돌릴 일의 수는 어림하지 말고 이 수로 정한다 — 재지 않고 「PC 에 부담」이라며 일을 미루거나 줄이지 않는다. '
              '남은 메모리는 잰 때의 값이라, 무거운 일을 띄우기 직전에 다시 잰다')


def memory():
    """(전체, 남은) 물리 메모리 바이트 — 윈도는 GlobalMemoryStatusEx, 그 밖에는 /proc/meminfo 의 MemTotal · MemAvailable. 못 읽으면 None."""
    try:
        if sys.platform == 'win32':
            import ctypes

            class MemoryStatusEx(ctypes.Structure):
                _fields_ = [('dwLength', ctypes.c_ulong), ('dwMemoryLoad', ctypes.c_ulong),
                            ('ullTotalPhys', ctypes.c_ulonglong), ('ullAvailPhys', ctypes.c_ulonglong),
                            ('ullTotalPageFile', ctypes.c_ulonglong), ('ullAvailPageFile', ctypes.c_ulonglong),
                            ('ullTotalVirtual', ctypes.c_ulonglong), ('ullAvailVirtual', ctypes.c_ulonglong),
                            ('ullAvailExtendedVirtual', ctypes.c_ulonglong)]

            status = MemoryStatusEx()
            status.dwLength = ctypes.sizeof(status)
            if ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(status)):
                return status.ullTotalPhys, status.ullAvailPhys
            return None
        rows = dict(line.split(':', 1) for line in Path('/proc/meminfo').read_text().splitlines())
        return tuple(int(rows[name].split()[0]) * 1024 for name in ('MemTotal', 'MemAvailable'))
    except Exception:
        return None


def capacity():
    """논리 코어 수와 메모리(전체 · 남은 것 · 잰 때) 한 토막."""
    got = memory()
    mem = f'{got[0] / GB:.1f} GB 가운데 {got[1] / GB:.1f} GB 남음({time.strftime("%m-%d %H:%M")})' if got else UNMEASURED
    return f'논리 코어 {os.cpu_count() or UNMEASURED} · 메모리 {mem}'


def logon_time():
    """이 윈도 세션에 로그온한 때(유닉스 초). 다시 접속해도 처음 로그온한 때다. 못 읽으면 None."""
    import ctypes
    from ctypes import wintypes

    class WtsInfo(ctypes.Structure):
        _fields_ = [('State', wintypes.DWORD), ('SessionId', wintypes.DWORD), ('Traffic', wintypes.DWORD * 6),
                    ('WinStationName', wintypes.WCHAR * 32), ('Domain', wintypes.WCHAR * 17), ('UserName', wintypes.WCHAR * 21),
                    ('ConnectTime', ctypes.c_longlong), ('DisconnectTime', ctypes.c_longlong), ('LastInputTime', ctypes.c_longlong),
                    ('LogonTime', ctypes.c_longlong), ('CurrentTime', ctypes.c_longlong)]

    current_session, session_info = wintypes.DWORD(-1), 24   # WTS_CURRENT_SESSION · WTSSessionInfo
    wts = ctypes.WinDLL('wtsapi32')
    wts.WTSFreeMemory.argtypes = [ctypes.c_void_p]
    buf, size = ctypes.c_void_p(), wintypes.DWORD()
    if not wts.WTSQuerySessionInformationW(None, current_session, session_info, ctypes.byref(buf), ctypes.byref(size)):
        return None
    try:
        if size.value < ctypes.sizeof(WtsInfo):
            return None
        filetime = ctypes.cast(buf, ctypes.POINTER(WtsInfo)).contents.LogonTime
    finally:
        wts.WTSFreeMemory(buf)
    return filetime / 1e7 - 11644473600 if filetime > 0 else None   # FILETIME(1601 년부터 · 100ns) → 유닉스 초


def fresh_home():
    """홈 폴더가 이번 로그온에 새로 섰나 — 로그온마다 홈이 비는 VDI 의 표지. True · False · 못 쟀으면 None."""
    try:
        logon = logon_time()
        home = os.stat(os.path.expanduser('~'))
        born = getattr(home, 'st_birthtime', home.st_ctime)
        return None if logon is None else born >= logon - FRESH_HOME_SECONDS
    except Exception:
        return None


def horizon():
    """Horizon VDI 안인가 — 접속한 쪽의 값이나 에이전트 열쇠가 섰나. True · False · 못 쟀으면 None.
    환경 변수가 아니라 레지스트리를 읽는다 — 도구가 띄운 셸의 환경 블록은 잘려 올 수 있다."""
    try:
        import winreg

        def session_values(path):
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, path) as key:
                subkeys, values, _ = winreg.QueryInfoKey(key)
                names = [winreg.EnumValue(key, i)[0] for i in range(values)]
                below = [winreg.EnumKey(key, i) for i in range(subkeys)]
            return names + [name for sub in below for name in session_values(path + '\\' + sub)]

        if any(name.startswith(HORIZON_SESSION_PREFIX) for name in session_values(HORIZON_SESSION_KEY)):
            return True
        try:
            winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, HORIZON_AGENT_KEY, 0, winreg.KEY_READ | winreg.KEY_WOW64_64KEY).Close()
            return True
        except FileNotFoundError:
            return False
    except Exception:
        return None


def place():
    """이 자리의 이름 한 토막 — 사내 · 사외는 `PAISETUP_SITE`, VDI 는 `horizon` 과 `fresh_home` 이 가른다. 못 가른 것은 못 갈랐다고 적는다."""
    if sys.platform != 'win32':
        return '리모트 컨테이너' if os.environ.get('CLAUDE_CODE_REMOTE') == 'true' else f'윈도가 아닌 PC({sys.platform})'
    network, plain_pc = SITES.get(os.environ.get('PAISETUP_SITE', '').strip(), SITE_UNKNOWN)
    in_horizon, fresh = horizon(), fresh_home()
    if in_horizon:
        home = {True: '홈이 이번 로그온에 새로 섰으니 로그오프하면 사라진다(남길 것은 push)', False: '홈은 앞선 로그온부터 남아 있다',
                None: f'홈이 로그오프 뒤에도 남는지는 {UNMEASURED}'}[fresh]
        return f'VDI({network}) · {home}'
    if fresh:
        return f'{network} · 홈이 이번 로그온에 새로 섰다 — 로그온마다 비는 VDI 이거나 새 PC 다(못 가르니 남길 것은 push)'
    if in_horizon is None or fresh is None:
        return f'{network} · VDI 인지는 {UNMEASURED}'
    return plain_pc


def launcher():
    """이 PC 에서 되는 파이썬 이름 — 윈도에서 `python` 이 없거나 스토어를 여는 껍데기면 `py -3`, 윈도 밖은 `python3`."""
    if sys.platform != 'win32':
        return 'python3'
    found = shutil.which('python') or ''
    stub = STORE_ALIASES in found and STORE_ALIASES not in sys.executable
    return 'python' if found and not stub else 'py -3'


def again():
    """다시 재는 명령 — 홈 아래면 `$HOME` 으로 적는다. `~` 는 PowerShell 이 프로그램에 넘길 때 안 펴고, 이 꼴은 bash 와 둘 다 편다."""
    here = Path(__file__).resolve()
    try:
        return f'{launcher()} "$HOME/{here.relative_to(Path.home().resolve()).as_posix()}"'
    except (ValueError, RuntimeError):
        return f'{launcher()} "{here.as_posix()}"'


def session_line():
    """세션 시작 줄 — 자리 · 나르는 힘 · 그 수로 정하는 법 · 다시 재는 명령."""
    return f'이 PC — {place()} · {capacity()}. {HOW_TO_USE}: `{again()}`'


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    print(session_line())
