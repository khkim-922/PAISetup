"""방마다의 줄 — 한 방의 일은 온 차례로 하나씩, 서로 다른 방의 일은 함께 돈다. 무슨 일인지는 모른다.

부르는 꼴::

    lines = Lines(note)
    lines.put(room, job)      # 그 줄의 끝에 세우고 바로 돌아온다 — ``job()`` 은 제 차례에 따로 돈다
    lines.quiet()             # 어느 줄에도 도는 일이 없나
    lines.busy(room)          # 그 줄에 도는 일이나 기다리는 일이 있나
    lines.close()             # 아직 시작 안 한 일을 버리고, 하던 일이 끝나기를 기다린다
    lines.finish()            # 버리지 않고 다 끝나기를 기다린다
"""

from __future__ import annotations

import threading
from collections import deque
from collections.abc import Callable


class Lines:
    def __init__(self, note: Callable[[str], None]) -> None:
        self._note, self._held = note, threading.Lock()
        self._waiting: dict[str, deque[Callable[[], object]]] = {}      # 도는 줄마다 하나 — 다 비면 그 줄의 스레드도 없다
        self._threads: dict[str, threading.Thread] = {}

    def put(self, room: str, job: Callable[[], object]) -> None:
        with self._held:
            if room in self._waiting:
                self._waiting[room].append(job)
                return
            self._waiting[room] = deque([job])
            self._threads[room] = threading.Thread(target=self._run, args=(room,), daemon=True)
            self._threads[room].start()

    def _next(self, room: str) -> Callable[[], object] | None:
        with self._held:
            if self._waiting[room]:
                return self._waiting[room].popleft()
            del self._waiting[room], self._threads[room]
            return None

    def _run(self, room: str) -> None:
        while job := self._next(room):
            try:
                job()
            except Exception as e:  # noqa: BLE001 — 한 일의 실패가 그 방의 줄을 세우지 않는다
                self._note(f"line error {type(e).__name__}: {str(e)[:200]}")

    def busy(self, room: str) -> bool:
        with self._held:
            return room in self._waiting

    def quiet(self) -> bool:
        with self._held:
            return not self._waiting

    def close(self) -> None:
        with self._held:
            for line in self._waiting.values():
                line.clear()
        self.finish()

    def finish(self) -> None:
        with self._held:
            running = list(self._threads.values())
        for thread in running:
            thread.join()
