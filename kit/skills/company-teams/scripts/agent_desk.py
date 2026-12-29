"""방에서 하던 일감 대화를 사용자가 자리에서 이어 가게 이 PC 에 연다 — Claude 면 VS Code 의 작업 폴더 창에, 그 길이 없거나 Copilot · Codex 면 새 콘솔 창에. 여는 몸은 일일 보고의
부탁 단추(``asks``)와 같다.

부르는 꼴::

    got = open_last(conv)      # 그 방의(안 주면 가장 나중의) 대화를 연다 — {"room", "opened"}. 열 것이 없거나 그 방에서 일하는 중이면 Refused

방이 그 대화를 쥔 채 쉬고 있으면 먼저 내어 받는다(지켜보는 손이 놓는다) — 한 대화에 두 자리가 적으면 엉킨다. 연 뒤에 방에서 또 이으면 그때는 방이 복제해 쓴다.
"""

from __future__ import annotations

import os
import pathlib
import subprocess
import time

import agent_run as B
import agent_settings as S
import agent_watch
import agent_work_tool as W
import teams_rooms as R
from agent_work_book import LEAVE, Book, clear, rows
import asks as K  # 일일 보고의 자리는 agent_skills 가 sys.path 에 넣었다
from brief_const import CLI_CLAUDE
from detach import start_detached

NONE = "방에서 하던 대화가 없다"
BUSY = "{room}에서 시킨 일을 아직 하는 중이다 — 끝난 뒤에, 또는 그 방에 「멈춰」라고 적은 뒤에 연다. 두 자리에서 함께 하면 대화가 엉킨다"
LEAVE_S = 20              # 지켜보는 손이 방을 놓기를 기다리는 끝 — 손은 몇 초마다 본다
BY_CODE, BY_WINDOW = "VS Code 에 그 대화를 열었다", "새 창에 그 대화를 열었다 — 그 창에 이어서 적으시면 된다"


def open_last(conv: str | None) -> dict[str, str]:
    held = {c: row for c, row in rows().items() if row["opened"] and conv in (None, c)}
    if not held:
        raise R.Refused(NONE)
    at = max(held, key=lambda c: (held[c]["on"], held[c]["last"]))
    row, room = held[at], S.called_room(at)
    if not _taken_from(at):
        raise R.Refused(BUSY.format(room=room))
    tool, work = W.TOOLS[row["tool"]], W.folder_of(row["folder"] or K.work_value())
    K.shed_marks()
    by_code = tool.KIND == CLI_CLAUDE and K.claude_ready() and _in_code(work, row["session"])
    if not by_code:
        _in_console(tool, work, row["session"])
    return {"room": room, "opened": BY_CODE if by_code else BY_WINDOW}


def _taken_from(conv: str) -> bool:
    """방이 그 대화를 놓았나 — 쉬고 있으면 놓게 하고 자리에서 연 것으로 적는다. 손이 안 돌면 여기서 적는다."""
    if not agent_watch.watching():
        clear(conv)
        Book().opened_at_desk(conv)
        return True
    end = time.time() + LEAVE_S
    while time.time() < end:
        row = rows()[conv]
        if not row["on"] and row["at_desk"]:
            return True
        if row["on"] and (row["now"] or row["waiting"]):
            return False
        S.save(LEAVE, {conv: True})
        time.sleep(1)
    return False


def _in_code(work: pathlib.Path, session: str) -> bool:
    window, _, _ = K.folder_front(K.vscode_exe(), work, lambda: None)
    if window is None:
        return False
    os.startfile(K.link("", session))
    K.bring_forward(window)
    return True


def _in_console(tool, work: pathlib.Path, session: str) -> None:
    cmd = [str(W.program(tool).path), *tool.at_desk(session)]
    with K.token_free():
        failed = start_detached(lambda kw: subprocess.Popen(cmd, close_fds=True, cwd=str(work), **K.console(kw)))
    if failed is not None:
        raise B.Failed("그 대화의 창을 띄우지 못했습니다", str(failed))
