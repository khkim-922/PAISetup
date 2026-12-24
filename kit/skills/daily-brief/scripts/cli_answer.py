"""Copilot CLI 가 이 PC 에서 대답하나 — 찾기만이 아니라 한 번 띄워 본다. 창 머리의 부탁(`asks`)과 사람 없는 실행(`launch_base` ·
`brief_schedule`)이 함께 쓰는 한 자리다.

PATH 에서 찾은 copilot 이 진짜 Copilot CLI 라는 보장이 없다 — VS Code 는 진짜를 찾아 넘겨 주는 발판(`bin/copilot-shim/copilot.exe`)을 PATH 에
싣고, 진짜가 없으면 그 발판은 터미널이 아닌 자리에서 「못 찾았다」로 끝난다. 그래서 `--version` 에 다른 종료 값을 낸 것은 「없다」다. 시한까지
안 끝난 것은 「있다」다 — 떴는데 늦은 것이라(막 로그온한 바쁜 PC), 없다고 하면 그 시각의 보고를 잃는다.

    found = copilot_program()        # PATH 의 copilot(`COPILOT_NAMES` 차례) 가운데 대답하는 첫 것 — 없으면 None
    ok = answers(path)               # 그 실행 파일이 `--version` 에 종료 0 으로 대답하나(늦으면 참)
"""

from __future__ import annotations

import pathlib
import shutil
import subprocess

import brief_const as C
from proc_base import quiet


def answers(program: pathlib.Path) -> bool:
    """그 실행 파일이 `--version` 에 종료 0 으로 대답하나 — 표준 입력을 닫고 창 없이 한 번 띄운다. 못 띄우면 거짓, 시한을 넘기면 참이다."""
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
