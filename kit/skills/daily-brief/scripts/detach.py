"""창 곁의 손이나 대화 앱처럼 부른 프로그램이 끝나도 살아 있어야 하는 것을 떼어 띄우는 인자를 내고, 작업 묶음 밖으로 못 띄우면 묶음 안에서라도 다시 해 본다. 이 파일은 아무것도 안 띄운다 — 띄우는 부름은 부르는 쪽이 든다.

    subprocess.Popen(cmd, **detached())            # 창 없이 · 다른 묶음으로
    failed = start_detached(lambda kw: subprocess.Popen(cmd, **kw))   # 작업 묶음 밖으로 먼저, 묶음이 안 놓아 주면 묶음 안에서라도
"""

from __future__ import annotations

import subprocess
import sys
from typing import Any, Callable

import proc_base as P


def detached() -> dict[str, Any]:
    """창 없이, 부른 프로세스와 다른 묶음으로 띄우는 인자."""
    if sys.platform == "win32":
        return {"creationflags": P.quiet()["creationflags"] | subprocess.CREATE_NEW_PROCESS_GROUP}
    return {"start_new_session": True}


def detached_tries() -> list[dict[str, Any]]:
    """떼어 띄우는 인자를 시도할 차례 — 부른 손이 든 작업 묶음(job)이 닫혀도 살게 묶음 밖으로 먼저, 묶음이 안 놓아 주면(`OSError`) 묶음
    안에서라도 띄운다."""
    base = detached()
    if sys.platform != "win32":
        return [base]
    return [{"creationflags": base["creationflags"] | subprocess.CREATE_BREAKAWAY_FROM_JOB}, base]


def start_detached(start: Callable[[dict[str, Any]], Any]) -> OSError | None:
    """`start(인자)` 를 떼어 띄우는 인자의 차례(`detached_tries`)대로 해 본다 — 띄웠으면 None, 다 못 띄웠으면 마지막 OSError."""
    failed = None
    for kw in detached_tries():
        try:
            start(kw)
            return None
        except OSError as exc:
            failed = exc
    return failed
