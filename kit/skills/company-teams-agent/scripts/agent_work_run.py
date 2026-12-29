"""정식 명령줄 대화 한 차례를 띄워 끝까지 읽는다 — 답이 나오는 대로 넘기고, 멈추라면 자식까지 끊는다. 방도 업무 모드도 모른다. 스스로 다시 띄우지 않는다.

부르는 꼴::

    run = Run(tool)                                    # ``tool`` 은 ``agent_work_tool.TOOLS`` 가운데 하나
    end = run.go(session, new, text, cwd, answered)    # 끝날 때까지 돈다 — 답마다 ``answered(글)`` 을 부른다. ``look=True`` 면 보기만 하는 차례고, ``source`` 는 새 대화가
                                                       # 복제할 대화, ``model`` 은 고른 모델, ``named(번호)`` 는 도구가 대화의 번호를 지어 댈 때 부른다, ``pictures`` 는 이 글에 붙일 그림들
    run.stop(STOPPED)                                  # 다른 스레드에서 — 곧 ``go`` 가 그 까닭으로 돌아온다
    run.seconds() · run.doing · run.answers · run.touched      # 도는 동안 — 지난 초 · 지금 하는 일 · 낸 답의 수 · 도구를 하나라도 썼나
"""

from __future__ import annotations

import json
import pathlib
import queue
import subprocess
import threading
import time
from collections import deque
from collections.abc import Callable, Iterator, Sequence
from types import ModuleType
from typing import Any, NamedTuple

import agent_work_tool as W
from agent_work_heard import Heard
from launch_base import step_down  # 일일 보고의 자리는 agent_beside 가 sys.path 에 넣었다
from talk_line import CEILING_S, Job

LOOK_S = 1.0
TAIL_S = 5.0                       # 프로그램이 끝난 뒤 남은 출력을 기다리는 끝 — 살려 둔 창이 출력을 쥐고 있으면 닫히지 않는다
TOLD_LINES = 20                    # 사건이 아닌 줄(오류 글)의 끝을 이만큼 든다
DONE, STOPPED, OFF, TOO_LONG, FAILED, NO_SESSION = "done", "stopped", "off", "too_long", "failed", "no_session"
REFUSED = "refused"                # 그 모델을 안 내준다 — 아무것도 안 했다


class End(NamedTuple):
    how: str
    why: str = ""          # 못 마친 까닭 — 아는 것이면 다음 걸음을 든 말, 모르면 그 도구가 낸 말
    opened: bool = False   # 대화가 섰나 — 다음에 이을 수 있다


class Run:
    def __init__(self, tool: ModuleType, began: float = 0) -> None:
        """``began`` 은 앞의 실행에 이어지는 차례일 때 그것이 시작한 때(``Run.began``)."""
        self.doing, self.answers, self.touched, self.stopping = "", 0, False, ""      # 끝의 것은 멈추라고 받은 까닭 — 아직이면 ""
        self.opening, self.shown = "", False      # 일을 시작하며 적은 첫 말 · 방에 올렸나
        self.began = began or time.monotonic()
        self._tool, self._held = tool, threading.Lock()
        self._job: Job | None = None
        self._pictured = False

    def seconds(self) -> float:
        return time.monotonic() - self.began

    def stop(self, how: str) -> None:
        with self._held:
            self.stopping = self.stopping or how
            if self._job:
                self._job.kill()

    def go(self, session: str, new: bool, text: str, cwd: pathlib.Path, answered: Callable[[str], None], look: bool = False, source: str = "",
           model: str = "", named: Callable[[str], None] = lambda session: None, pictures: Sequence[pathlib.Path] = ()) -> End:
        """모델의 단계를 이 계정에 안 열면 다음 단계로 다시 띄운다 — 대화가 서기 전의 거절이라 두 번 하는 일이 없다."""
        cli = W.program(self._tool)
        line, given = W.talk(self._tool, cli, session, new, look, source, cwd), ((self._tool.opening(bool(source)) if new else "") + text).encode("utf-8")
        line, self._pictured = line._replace(before=[*line.before, *self._tool.attached(pictures)]), bool(pictures)

        def start(model: list[str]) -> End:
            return self._once(line.with_model(model), given, cwd, new and not source, answered, named)
        return step_down(W.tries(self._tool, cli, model), start, lambda end: end.how == REFUSED)[0]

    def _once(self, cmd: list[str], given: bytes, cwd: pathlib.Path, new: bool, answered: Callable[[str], None], named: Callable[[str], None]) -> End:
        with self._held:
            if self.stopping:
                return End(self.stopping)
            self._job = job = Job()
            proc = job.open(cmd, cwd, W.env(self._tool))
        rows: queue.Queue[str | None] = queue.Queue()
        threading.Thread(target=_read, args=(proc.stdout, rows), daemon=True).start()
        try:
            proc.stdin.write(given)
            proc.stdin.close()
        except OSError:
            pass                      # 읽기 전에 끝났다 — 까닭은 낸 줄에 있다
        try:
            return self._follow(proc, rows, new, answered, named)
        finally:
            with self._held:
                self._job = None
            job.free()

    def _follow(self, proc: subprocess.Popen[bytes], rows: queue.Queue[str | None], new: bool, answered: Callable[[str], None],
                named: Callable[[str], None]) -> End:
        reader, told, opened, wrong = self._tool.Reader(self._pictured), deque(maxlen=TOLD_LINES), False, ""
        before = self.answers
        for row in self._until_over(proc, rows):
            event = _event(row)
            if event is None:
                told.append(row.strip())
            else:
                got = reader.heard(event)
                if got.session:
                    named(got.session)
                opened, wrong = True, self._take(got, wrong, answered)
        code = proc.wait()
        if not self.stopping and not wrong and self.answers == before:
            wrong = self._take(reader.ended(code), wrong, answered)
        return self._end(" ".join(filter(None, [wrong, *told])) if wrong else "", opened, new)

    def _until_over(self, proc: subprocess.Popen[bytes], rows: queue.Queue[str | None]) -> Iterator[str]:
        """나온 줄을 끝날 때까지 — 너무 오래 돌면 끊는다."""
        left = TAIL_S
        while True:
            try:
                row = rows.get(timeout=LOOK_S)
            except queue.Empty:
                if self.seconds() > CEILING_S:
                    self.stop(TOO_LONG)
                if proc.poll() is not None and (left := left - LOOK_S) <= 0:
                    return
                continue
            if row is None:
                return
            yield row

    def _take(self, got: Heard, wrong: str, answered: Callable[[str], None]) -> str:
        """읽은 것 하나를 넘기고, 이때까지의 못 마친 까닭을 낸다 — 뒤에 답이 오면 앞의 까닭은 지나간 것이다."""
        self.doing, self.touched = got.doing or self.doing, self.touched or bool(got.doing)
        self.opening = self.opening or got.said.strip()
        if got.answer is not None:
            self.answers, self.doing, wrong = self.answers + 1, "", ""
            answered(got.answer)
        return got.failed or wrong

    def _end(self, told: str, opened: bool, new: bool) -> End:
        if self.stopping or not told:
            return End(self.stopping or DONE, opened=opened)
        if self._tool.REFUSED.search(told) and not self.touched:
            return End(REFUSED, told[:300], opened)
        known = next((why for seen, why in self._tool.REASONS if seen.search(told)), "")
        if not known and not new and self._tool.NO_SESSION.search(told):
            return End(NO_SESSION)
        return End(FAILED, known or told[:300], opened)


def _event(row: str) -> dict[str, Any] | None:
    """사건 줄이면 그 사건 — 도구가 낸 다른 글이면 None."""
    try:
        event = json.loads(row)
    except ValueError:
        return None
    return event if isinstance(event, dict) else None


def _read(out: Any, rows: queue.Queue[str | None]) -> None:
    for row in out:
        rows.put(row.decode("utf-8", "replace"))
    rows.put(None)
