"""PATH 에서 찾은 Copilot CLI 를 한 번 띄워 정말 대답하는 것만 쓰게 한다 — 시한까지 안 끝나면 늦게 뜨는 것으로 보고 있는 것으로 친다. PATH 에서 찾은 copilot 이 진짜라는 보장이 없다: VS Code 는 진짜를 찾아 넘겨 주는
발판(`bin/copilot-shim/copilot.exe`)을 PATH 에 싣고, 진짜가 없으면 그 발판은 터미널이 아닌 자리에서 「못 찾았다」로 끝난다."""

from __future__ import annotations

import pathlib
import shutil
import subprocess

import brief_const as C
from proc_base import quiet


def answers(program: pathlib.Path) -> bool:
    """그 실행 파일이 `--version` 에 종료 0 으로 대답하나. 시한까지 안 끝난 것은 참이다 — 떴는데 늦은 것이라(막 로그온한 바쁜 PC), 없다고 하면 그
    시각의 보고를 잃는다."""
    try:
        done = subprocess.run([str(program), "--version"], stdin=subprocess.DEVNULL, capture_output=True,
                              timeout=C.COPILOT_ANSWER_TIMEOUT_S, **quiet())
    except subprocess.TimeoutExpired:
        return True
    except OSError:
        return False
    return done.returncode == 0


def copilot_program() -> pathlib.Path | None:
    """PATH 의 Copilot CLI(`COPILOT_NAMES` 차례) 가운데 대답하는 첫 것 — 없으면 None."""
    found = dict.fromkeys(pathlib.Path(w) for w in map(shutil.which, C.COPILOT_NAMES) if w)   # 이름 둘이 같은 파일에 닿으면 한 번만 띄운다
    return next((p for p in found if answers(p)), None)
