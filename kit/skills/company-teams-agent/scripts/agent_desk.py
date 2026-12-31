"""방에서 하던 대화를 켠 사람이 자리에서 이어 가게 이 PC 에 연다 — Claude 면 VS Code 의 작업 폴더 창에, 그 길이 없거나 Copilot · Codex 면 새 콘솔 창에. 여는 몸은 일일 보고의
부탁 단추(``asks``)와 같다.

부르는 꼴::

    got = open_last(conv)      # 그 방의(안 주면 가장 나중의) 대화를 연다 — {"name", "room", "opened", "next"}. 열 것이 없거나 답하는 중이면 Refused

방은 그 대화를 놓는다 — 한 대화에 두 자리가 적으면 엉킨다. 방의 다음 말은 새 대화가 방의 앞 글을 읽고 잇는다.
"""

from __future__ import annotations

import os
import pathlib
import subprocess

import agent_run as B
import dispatch_app as W
import dispatch_book as DB
import dispatch_note as N
import teams_rooms as R
import asks as K  # 일일 보고의 자리는 agent_beside 가 sys.path 에 넣었다
from brief_const import CLI_CLAUDE
from detach import start_detached
from dispatch_place import NoPlace, ready

NONE = "방에서 하던 대화가 없다"
BUSY = "「{room}」에서 {name} 가 아직 답하는 중이다 — 끝난 뒤에, 또는 그 방에 「멈춰」라고 적은 뒤에 연다"
BY_CODE, BY_WINDOW = "VS Code 에 그 대화를 열었다", "새 창에 그 대화를 열었다 — 그 창에 이어서 적으시면 된다"
APART = "그 방의 다음 말은 새 대화가 방의 앞 글을 읽고 잇는다 — 여기서 하신 말은 방의 에이전트가 모른다"


def open_last(conv: str | None) -> dict[str, str]:
    held = {x.id: (x, run) for x in DB.every() if not x.boss and conv in (None, x.conv) and (run := DB.State.of(x.id)).session and run.app in W.TOOLS}
    if not held:
        raise R.Refused(NONE)
    sheet, run = max(held.values(), key=lambda x: x[1].seen)
    if run.running:
        raise R.Refused(BUSY.format(room=sheet.room, name=sheet.name))
    try:
        tool, work = W.TOOLS[run.app], ready(sheet).cwd
    except NoPlace as e:
        raise R.Refused(str(e)) from None
    K.shed_marks()
    by_code = tool.KIND == CLI_CLAUDE and K.claude_ready() and _in_code(work, run.session)
    if not by_code:
        _in_console(tool, work, run.session)
    N.hand(sheet.id, taken=True)
    return {"name": sheet.name, "room": sheet.room, "opened": BY_CODE if by_code else BY_WINDOW, "next": APART}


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
