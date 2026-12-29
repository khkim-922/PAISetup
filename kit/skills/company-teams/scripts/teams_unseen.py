"""이 PC 의 프로세스 하나가 여는 창을 뜨는 대로 감춘다 — 화면에도 작업 표시줄에도 안 선다. 창은 살아 있어 그 안의 화면은 그대로 돈다.

부르는 꼴::

    keep_unseen(pid, over)      # ``over``(``threading.Event``)가 설 때까지 돈다 — 제 스레드에서 부른다

접어서 띄운 Edge 도 작업 표시줄에는 서고, 그 화면이 스스로 여는 창은 보통 크기로 사람 앞에 뜬다. 잰 것은 references/SOURCES.md 「지우기 — 웹 Teams」 가 든다.
"""

from __future__ import annotations

import ctypes
import threading
from ctypes import wintypes

LOOK_S = 0.02                 # 새 창을 다시 보는 틈 — 사람 눈에 안 띌 만큼
HIDE = 0                      # SW_HIDE
_user32 = ctypes.WinDLL("user32")
_Each = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
_user32.EnumWindows.argtypes = _Each, wintypes.LPARAM
_user32.GetWindowThreadProcessId.argtypes = wintypes.HWND, ctypes.POINTER(wintypes.DWORD)
_user32.IsWindowVisible.argtypes = (wintypes.HWND,)
_user32.ShowWindow.argtypes = wintypes.HWND, ctypes.c_int


def keep_unseen(pid: int, over: threading.Event) -> None:
    owner = wintypes.DWORD()

    def hide(window: int, _: int) -> bool:
        _user32.GetWindowThreadProcessId(window, ctypes.byref(owner))
        if owner.value == pid and _user32.IsWindowVisible(window):
            _user32.ShowWindow(window, HIDE)
        return True
    each = _Each(hide)
    while not over.wait(LOOK_S):
        _user32.EnumWindows(each, 0)
