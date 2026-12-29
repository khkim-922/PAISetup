"""같은 일을 두 프로그램이 함께 하지 않게 파일 하나로 잠그고, 남이 쥐었으면 바로 물러나거나 정한 때까지 기다린다 — 쥔 프로그램이 죽으면 잠금도 풀린다. 손이 죽으면 OS 가 푼다 — 시각으로 푸는 잠금과 달리 죽은 손을 「도는 중」으로 잘못 읽지 않는다."""

from __future__ import annotations

import contextlib
import os
import pathlib
import time

STEP_S = 0.2                                    # 남이 쥔 잠금을 다시 쥐어 보는 사이


class OsLock:
    """파일 하나의 잠금 — `take` 는 안 기다리고 `take_by` 는 때까지 기다린다."""

    def __init__(self, path: pathlib.Path):
        self.path, self.file = path, None

    def take(self) -> bool:
        """잠금을 쥐어 본다 — 쥐었으면 True, 다른 손이 쥐었거나 파일을 못 열면 False."""
        try:
            f = open(self.path, "a+b")
        except OSError:
            return False
        try:
            lock_first_byte(f, True)
        except OSError:
            f.close()
            return False
        self.file = f
        return True

    def take_by(self, until: float) -> bool:
        """`until`(`time.monotonic` 의 때)까지 기다려 쥔다 — 못 쥐었으면 False. 이미 지난 때면 한 번만 해 본다."""
        while not self.take():
            if time.monotonic() >= until:
                return False
            time.sleep(STEP_S)
        return True

    def release(self) -> None:
        """쥔 잠금을 풀고 파일을 닫는다 — 안 쥐었으면 아무것도 안 한다."""
        if self.file is None:
            return
        with contextlib.suppress(OSError):
            lock_first_byte(self.file, False)
        self.file.close()
        self.file = None


def lock_first_byte(f, on: bool) -> None:
    """열린 파일의 첫 바이트를 기다리지 않고 잠그거나(`on`) 푼다 — OS 마다의 부름이 이 한 자리다. 못 하면(다른 손이 쥐었다) OSError."""
    f.seek(0)
    if os.name == "nt":
        import msvcrt
        msvcrt.locking(f.fileno(), msvcrt.LK_NBLCK if on else msvcrt.LK_UNLCK, 1)
    else:
        import fcntl
        fcntl.flock(f.fileno(), (fcntl.LOCK_EX | fcntl.LOCK_NB) if on else fcntl.LOCK_UN)
