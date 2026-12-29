"""띄워 둔 프로그램이 아직 도는지 · 언제 떴는지를 묻고, 끝나기를 기다리거나 끝낸다 — 끝난 번호를 다른 프로그램이 받았으면 뜬 때로 가려 건드리지 않는다. 끝난 번호를 남이 받은 것은 뜬 때로 가린다.

    alive = process_alive(pid, process_born(pid))
"""

from __future__ import annotations

import contextlib
import os
import sys
from collections.abc import Iterator
from typing import Any

STILL_ACTIVE = 259                                               # 윈도 GetExitCodeProcess 가 도는 프로세스에 내는 값
NO_SUCH_PROCESS = 87                                             # ERROR_INVALID_PARAMETER — OpenProcess 가 그런 번호의 프로세스가 없을 때 내는 값
QUERY_LIMITED = 0x1000                                           # PROCESS_QUERY_LIMITED_INFORMATION — 같은 사용자의 프로세스를 묻는 권한
SYNCHRONIZE = 0x00100000                                         # 그 프로세스의 끝을 기다리는 권한
TERMINATE = 0x0001                                               # 그 프로세스를 끝내는 권한


def process_born(pid: Any) -> int | None:
    """그 번호의 프로세스가 뜬 때(윈도 FILETIME 의 정수) — 번호와 함께 적어 두면 끝난 프로세스의 번호를 남이 받은 것을 가린다. 윈도 밖이거나
    못 물었으면 None."""
    if sys.platform != "win32" or not isinstance(pid, int) or pid <= 0:
        return None
    with opened(pid, QUERY_LIMITED) as (kernel, handle):
        return _born(kernel, handle) if handle else None


@contextlib.contextmanager
def opened(pid: int, access: int) -> Iterator[tuple[Any, Any]]:
    """윈도에서 그 번호의 프로세스를 `access` 권한으로 연 (kernel32, 손잡이 · 못 열었으면 0) — 나갈 때 연 손잡이를 닫는다. 못 연 까닭은
    곧바로 `ctypes.get_last_error()` 가 든다."""
    import ctypes
    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    handle = kernel.OpenProcess(access, False, pid)
    try:
        yield kernel, handle
    finally:
        if handle:
            kernel.CloseHandle(handle)


def _born(kernel: Any, handle: Any) -> int | None:
    """열린 프로세스가 뜬 때 — GetProcessTimes 의 첫 값. 못 물었으면 None."""
    import ctypes
    times = [ctypes.c_ulonglong() for _ in range(4)]
    return times[0].value if kernel.GetProcessTimes(handle, *(ctypes.byref(t) for t in times)) else None


def process_alive(pid: Any, born: Any = None) -> bool | None:
    """그 프로세스가 아직 도나 — 모르면 None(번호가 없다 · 「없는 번호」가 아닌 까닭으로 못 물었다). 모르는 것을 끝났다고 읽으면 도는 보고 곁에 하나를
    더 띄운다. 뜬 때(`born`)를 주면 그 번호를 남이 받은 것을 가린다 — 바쁜 PC 는 끝난 번호를 몇 초 안에 남에게 준다."""
    if not isinstance(pid, int) or pid <= 0:
        return None
    if sys.platform == "win32":
        import ctypes
        with opened(pid, QUERY_LIMITED) as (kernel, handle):
            if not handle:
                return False if ctypes.get_last_error() == NO_SUCH_PROCESS else None
            if isinstance(born, int) and _born(kernel, handle) not in (None, born):
                return False
            code = ctypes.c_ulong()
            return bool(kernel.GetExitCodeProcess(handle, ctypes.byref(code))) and code.value == STILL_ACTIVE
    try:
        os.kill(pid, 0)                                          # POSIX 의 0 은 묻기만 한다
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    return True


def wait_end(pid: Any, born: Any, limit_s: float) -> None:
    """그 프로세스가 끝나기를 기다린다 — 끝나거나 `limit_s` 가 지나면 돌아온다. 그 번호의 지금 프로세스가 다른 때(`born`)에 떴으면 이미 끝난
    것이다. 윈도 밖이거나 그 프로세스를 못 열면 기다리지 않는다."""
    if sys.platform != "win32" or not isinstance(pid, int) or pid <= 0:
        return
    with opened(pid, SYNCHRONIZE | QUERY_LIMITED) as (kernel, handle):
        if handle and not (isinstance(born, int) and _born(kernel, handle) not in (None, born)):
            kernel.WaitForSingleObject(handle, int(limit_s * 1000))


def end_process(pid: int, born: int, limit_s: float) -> bool:
    """`born` 에 뜬 그 프로세스를 끝내고 끝나기를 기다린다 — 끝났으면 참. 그 번호의 지금 프로세스가 다른 때에 떴으면 안 건드리고 거짓이다. 윈도에서만 한다."""
    if process_born(pid) != born:
        return False
    with opened(pid, TERMINATE) as (kernel, handle):
        if not handle or not kernel.TerminateProcess(handle, 1):
            return False
    wait_end(pid, born, limit_s)
    return process_alive(pid, born) is False
