"""메일 명령의 답 하나를 어디서 끊나를 정한다 — 줄과 본문을 몇 바이트 안에 싣고, 뒤에 붙는 줄(첨부 · 확인 열쇠 · 다음 걸음)에 얼마를 남기나."""

from __future__ import annotations

import contextlib
import io
import sys

import ep_command as EP_COMMAND
import ep_session as EP_SESSION

DEFAULT_MAX_CHARS = 20000     # 읽기 · 편집 화면의 판이 내는 본문 글자 상한
TAIL_BYTES = 2500             # 본문 뒤에 찍는 줄(첨부 · 확인 열쇠 · 다음 걸음)에 남겨 두는 몫 — 본문이 길어도 그 줄들이 한도 안에 든다
OUT_BYTES = EP_SESSION.OUT_BYTES                  # 답 하나의 크기 — 형제 스킬 ep-login 의 한 자리(까닭은 그 자리의 주석)


def fit_lines(lines: list[str], count: int | None, room: int) -> int:
    """앞에서부터 낼 줄 수 — ``count`` 줄(None 이면 상한 없음)과 ``room`` 바이트(줄마다 줄바꿈 하나를 더해) 안에서. 첫 줄은 늘 낸다."""
    printed = 0
    for line in lines:
        if count is not None and printed >= count:
            break
        room -= len(line.encode("utf-8")) + 1
        if room < 0 and printed:
            break
        printed += 1
    return printed


@contextlib.contextmanager
def counted():
    """그 사이 찍은 글을 그대로 내보내고 그 바이트 수를 ``["bytes"]`` 에 든다 — 뒤에 낼 본문의 몫을 재는 자리다."""
    box, buf = {"bytes": 0}, io.StringIO()
    try:
        with contextlib.redirect_stdout(buf):
            yield box
    finally:
        box["bytes"] = len(buf.getvalue().encode("utf-8"))
        sys.stdout.write(buf.getvalue())


def fit_body(text: str, start: int, most: int, room: int) -> int:
    """본문을 start 째 글자부터 most 자까지 내되 room 바이트를 안 넘는 끝 자리 — 한글은 한 자가 3 바이트라 글자 수로는 못 맞춘다.
    남은 글이 있으면 줄 끝에서 끊는다(그러려고 반 넘게 물러서야 하면 그 자리에서 끊는다) — 끊는 법은 ``ep_command.fit_end`` 가 든다."""
    return EP_COMMAND.fit_end(text, start, max(1, most), lambda end: len(text[start:end].encode("utf-8")) - room)


def lines_bytes(lines) -> int:
    """줄들이 답에서 차지하는 바이트 — 줄마다 줄바꿈 하나를 더한다."""
    return sum(len(x.encode("utf-8")) + 1 for x in lines)
