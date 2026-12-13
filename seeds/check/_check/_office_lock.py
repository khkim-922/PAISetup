"""오피스 검사 잠금 — 오피스(워드 · 엑셀 · 파워포인트 · 그 PDF 변환 엔진)를 띄우거나 그 이름의 대역을 띄우는 검사가 한 PC 에서 한 번에
하나만 그 자리를 쓰게 한다. 저장소 · 세션 · 밤 판을 가리지 않는 한 자물쇠다.

부르는 꼴::

    import _office_lock
    with _office_lock.hold("pptx 판정", busy=Unmeasured):   # 오피스를 띄우는 판을 감싼다
        ...
    _office_lock.take("pptx_com_check", busy=Unmeasured)    # 모듈째 도는 검사 — 이 프로세스가 끝날 때까지 쥔다

내는 것 — 없다. 쥐는 동안 이 프로세스와 그 아래 프로세스가 자리를 쓴다. 남이 쥐었으면 놓기를 기다리며 쥔 쪽(번호 · 명령 줄 · 쥔 때)을
찍고, ``WAIT_S`` 안에 못 받으면 ``busy(까닭)`` 을 올린다 — 받는 쪽이 「못 쟀다」로 맺게 그 저장소의 못 쟀다 예외를 준다(기본 ``Busy``).
한 프로세스가 한도를 한 번 넘기면 그 뒤 부름은 기다리지 않고 같은 까닭으로 바로 올린다 — 판정마다 쥐는 검사가 판정 수만큼 한도를
되풀이하지 않는다.
윈도가 아니면 아무것도 안 한다 — 오피스가 없어 나눌 자리도 없다.

왜 한 자리인가 — 파워포인트는 한 PC(로그온 세션)에 인스턴스가 하나라 실행 파일에 준 문서가 다른 판의 숨은 앱으로 넘어가고, 그 앱을 쥔
판이 끄거나 쥐어 안 꺼지게 한다. 판의 뒷정리 · 멈춤 지킴은 「이 판에 새로 뜬 그 이름의 프로세스」를 끝내므로 다른 판이 띄운 오피스 ·
엔진 · 그 이름의 대역까지 끝낸다. 둘 다 앱의 경계를 넘는다(워드 판의 뒷정리가 엑셀 판의 엑셀을 끝낸다) — 그래서 앱마다가 아니라 하나다.

자물쇠 — 세션 안 이름 붙은 뮤텍스(``MUTEX``)다. 쥔 스레드가 죽거나 프로세스가 끊기면 OS 가 곧바로 「버려진 뮤텍스」로 넘겨 다음
기다리는 쪽이 받는다 — 죽은 검사가 뒤 판을 막지 않는다. 기다림은 뮤텍스의 상태 위에서 하고, ``SAY_EVERY_S`` 는 찍는 틈일 뿐이다.
쥔 쪽의 이름표는 곁 파일(``holder_file()``)에 적는다 — 보여 주기만 하고 판정은 안 한다(못 읽어도 잠금은 선다).

다시 들어오기 — 쥔 프로세스 안의 겹친 부름은 바로 지난다(스레드가 달라도 — 한 판이다). 쥔 프로세스가 띄운 아래 프로세스(밤 판이 부른
검사)는 환경변수 ``MARK_ENV`` 로 받은 표지 이름의 이벤트가 살아 있으면 지난다 — 쥔 쪽이 놓거나 죽으면 그 이벤트가 사라져, 물려받은
변수만 남은 늦은 프로세스는 새로 기다린다.
⚠ 바깥 판(처음 쥔 ``hold``)은 들어간 스레드에서 나온다 — 뮤텍스는 스레드가 쥔다.
⚠ 쥔 쪽이 끊겼는데 그 아래 프로세스가 살아 돌면 다음 판이 그 곁에서 돈다 — 끊는 쪽(밤 판의 시한)은 프로세스 나무째 끊는다.
"""

from __future__ import annotations

import atexit
import contextlib
import datetime
import json
import os
import pathlib
import subprocess
import sys
import tempfile
import time
import uuid

MUTEX = r"Local\office-check-lock"        # 로그온 세션 하나의 이름 — 파워포인트 한 인스턴스의 범위와 같다
MARK_ENV = "OFFICE_CHECK_LOCK_MARK"        # 쥔 프로세스가 아래 프로세스에 넘기는 표지 이벤트 이름
# 기다리는 한도 — 가장 오래 쥐는 판(밤 판이 검사 하나를 끊는 시한 30 분과 그 뒷정리)보다 넉넉히. 넘기면 「못 쟀다」다
WAIT_S = 60 * 60
SAY_EVERY_S = 60                           # 기다리는 동안 쥔 쪽을 다시 찍는 틈
CMDLINE_CHARS = 300                        # 이름표에 적는 명령 줄의 길이

_WAIT_OBJECT_0, _WAIT_ABANDONED, _WAIT_TIMEOUT = 0x0, 0x80, 0x102
_SYNCHRONIZE = 0x00100000

_depth = 0     # 이 프로세스가 쥔 겹 — 0 이면 안 쥐었다
_gave_up = ""  # 이 프로세스가 한도를 넘겨 못 받은 까닭 — 서면 뒤 부름은 다시 기다리지 않는다


class Busy(RuntimeError):
    """잠금을 한도 안에 못 받았다 · 못 기다렸다 — 받는 쪽이 「못 쟀다」로 맺는다."""


def holder_file() -> pathlib.Path:
    """쥔 쪽의 이름표 자리 — 저장소 · 세션 밖의 사용자 자리."""
    return pathlib.Path(os.environ.get("LOCALAPPDATA") or tempfile.gettempdir()) / "office-check-lock.json"


def _kernel():
    import ctypes
    from ctypes import wintypes

    k = ctypes.WinDLL("kernel32", use_last_error=True)
    k.CreateMutexW.argtypes = (ctypes.c_void_p, wintypes.BOOL, wintypes.LPCWSTR)
    k.CreateMutexW.restype = wintypes.HANDLE
    k.CreateEventW.argtypes = (ctypes.c_void_p, wintypes.BOOL, wintypes.BOOL, wintypes.LPCWSTR)
    k.CreateEventW.restype = wintypes.HANDLE
    k.OpenEventW.argtypes = (wintypes.DWORD, wintypes.BOOL, wintypes.LPCWSTR)
    k.OpenEventW.restype = wintypes.HANDLE
    k.WaitForSingleObject.argtypes = (wintypes.HANDLE, wintypes.DWORD)
    k.WaitForSingleObject.restype = wintypes.DWORD
    k.ReleaseMutex.argtypes = (wintypes.HANDLE,)
    k.CloseHandle.argtypes = (wintypes.HANDLE,)
    return k, ctypes.get_last_error


def holder() -> dict | None:
    """지금 쥔 쪽의 이름표(``pid`` · ``label`` · ``cmdline`` · ``since``) — 없거나 못 읽었으면 None."""
    try:
        info = json.loads(holder_file().read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    return info if isinstance(info, dict) else None


def holder_words(info: dict | None) -> str:
    """이름표를 사람이 읽는 한 줄로 — 없으면 그 말."""
    if not info:
        return "쥔 쪽의 이름표가 없다(막 쥐었거나 이름표를 못 적었다)"
    return f"pid {info.get('pid')} · {info.get('since')} 부터 · {info.get('label')} · {info.get('cmdline')}"


def _write_holder(label: str) -> None:
    cmdline = subprocess.list2cmdline([sys.executable, *sys.argv])
    info = {"pid": os.getpid(), "label": label, "cmdline": cmdline[:CMDLINE_CHARS],
            "since": datetime.datetime.now().isoformat(timespec="seconds")}
    path = holder_file()
    part = path.with_name(f"{path.name}.{os.getpid()}")
    try:
        part.write_text(json.dumps(info, ensure_ascii=False), encoding="utf-8")
        os.replace(part, path)
    except OSError:
        pass   # 이름표는 보여 주기만 한다 — 못 적어도 잠금은 선다


def _clear_holder() -> None:
    """제 이름표만 걷는다 — 뮤텍스를 놓기 전에 부르므로 그사이 남이 적을 수 없다."""
    info = holder()
    if info and info.get("pid") == os.getpid():
        with contextlib.suppress(OSError):
            holder_file().unlink()


def _ancestor_holds(k) -> bool:
    """윗 프로세스가 쥐고 있나 — 물려받은 표지 이벤트가 아직 살아 있으면 참이다."""
    mark = os.environ.get(MARK_ENV, "")
    if not mark.startswith(MUTEX + "."):
        return False
    handle = k.OpenEventW(_SYNCHRONIZE, False, mark)
    if not handle:
        return False
    k.CloseHandle(handle)
    return True


def _span(seconds: float) -> str:
    return f"{round(seconds / 60)}분" if seconds >= 120 else f"{round(seconds)}초"


def _acquire(k, last_error, handle, busy, wait_s: float, say) -> None:
    """뮤텍스를 받을 때까지 기다린다 — 남이 쥐었으면 쥔 쪽을 찍고, ``wait_s`` 를 넘기면 그 까닭을 ``_gave_up`` 에 두고 ``busy`` 를 올린다."""
    global _gave_up
    started = time.monotonic()
    said = None
    while True:
        left = wait_s - (time.monotonic() - started)
        got = k.WaitForSingleObject(handle, 0 if said is None else int(max(0, min(SAY_EVERY_S, left)) * 1000))
        if got == _WAIT_ABANDONED:
            say(f"· 오피스 검사 잠금 — 앞서 쥔 쪽이 놓지 않고 끝나 이어받았다({holder_words(holder())})")
            return
        if got == _WAIT_OBJECT_0:
            if said is not None:
                say(f"· 오피스 검사 잠금 — {round(time.monotonic() - started)}초 기다려 받았다")
            return
        if got != _WAIT_TIMEOUT:
            raise busy(f"오피스 검사 잠금을 못 기다렸다(WaitForSingleObject {got:#x} · WinError {last_error()})")
        info = holder()
        if left <= 0:
            _gave_up = f"오피스 검사 잠금을 {_span(wait_s)} 안에 못 받았다 — 쥔 쪽: {holder_words(info)}"
            raise busy(_gave_up)
        now = holder_words(info)
        if now != said:
            say(f"· 오피스 검사 잠금 — 다른 판이 쥐어 놓기를 기다린다(한도 {_span(wait_s)}) · 쥔 쪽: {now}")
        else:
            say(f"· 오피스 검사 잠금 — {round(time.monotonic() - started)}초째 기다린다")
        said = now


@contextlib.contextmanager
def hold(label: str | None = None, busy=Busy, wait_s: float = WAIT_S, say=None):
    """오피스 검사 잠금을 쥐고 그 안을 돈다 — 머리말의 계약. ``label`` 은 이름표에 적는 말(없으면 스크립트 이름) · ``say`` 는 찍는 손
    (기본 표준 출력에 바로)."""
    global _depth
    if sys.platform != "win32" or _depth:
        _depth += 1
        try:
            yield
        finally:
            _depth -= 1
        return
    say = say or (lambda line: print(line, flush=True))
    k, last_error = _kernel()
    if _ancestor_holds(k):
        _depth += 1
        try:
            yield
        finally:
            _depth -= 1
        return
    if _gave_up:
        raise busy(f"{_gave_up} — 이 판이 이미 한도만큼 기다려 다시 안 기다린다")
    handle = k.CreateMutexW(None, False, MUTEX)
    if not handle:
        raise busy(f"오피스 검사 잠금을 못 열었다(WinError {last_error()})")
    try:
        _acquire(k, last_error, handle, busy, wait_s, say)
        mark = f"{MUTEX}.{os.getpid()}.{uuid.uuid4().hex}"
        event = k.CreateEventW(None, True, False, mark)
        if not event:   # 표지 없이 쥐면 아래 프로세스가 쥔 쪽을 못 알아보고 한도까지 기다린다
            err = last_error()
            k.ReleaseMutex(handle)
            raise busy(f"오피스 검사 잠금의 표지를 못 세웠다(WinError {err})")
        before = os.environ.get(MARK_ENV)
        os.environ[MARK_ENV] = mark
        _write_holder(label or pathlib.Path(sys.argv[0] or "python").name)
        _depth = 1
        try:
            yield
        finally:
            _depth = 0
            if before is None:
                os.environ.pop(MARK_ENV, None)
            else:
                os.environ[MARK_ENV] = before
            _clear_holder()
            k.CloseHandle(event)
            k.ReleaseMutex(handle)
    finally:
        k.CloseHandle(handle)


def take(label: str | None = None, busy=Busy, wait_s: float = WAIT_S, say=None) -> None:
    """이 프로세스가 끝날 때까지 잠금을 쥔다 — 절이 모듈째 도는 검사의 꼴. 끝날 때 놓는다(``atexit`` — 끊기면 OS 가 놓는다)."""
    held = hold(label, busy, wait_s, say)
    held.__enter__()
    atexit.register(held.__exit__, None, None, None)
