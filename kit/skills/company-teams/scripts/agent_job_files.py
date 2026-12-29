"""함께 쓰는 폴더 하나를 여러 PC 에서 같게 맞춘다 — 온 파일을 놓고, 이 PC 에서 바뀐 파일을 골라 보내고, 둘이 함께 고친 것은 「이름 (김민수 님 판)」으로 곁에 남긴다. 그 폴더 밖에는 아무것도 안 쓰고 안 읽는다. 무엇이 줄로 오가는지는 모른다.

부르는 꼴::

    files = Files(book)                       # ``book`` 은 ``agent_job_book.Book``
    files.fits(rel)                           # 다른 PC 가 적어 보낸 자리가 이 폴더 안의 것인가
    files.round(job, lines, send)             # 한 판 — ``lines`` 는 보낼 줄마다 아직 건너가는 중인 파일의 열쇠들, ``send(line, rel, sha, bases, path)`` 는 보내는 손. 놓을 것도 보낼 것도 안 남았으면 참
    files.has(job)                            # 이 PC 의 것 — 열쇠 → 지문
    files.both(job)                           # 앞서 물은 뒤로 둘이 함께 고쳐 곁에 따로 놓은 것 — (폴더 안 자리, 보낸 분, 곁에 놓은 이름)들
    files.held(job)                           # 다른 프로그램이 열고 있어 아직 못 바꾼 파일의 수

- 리더의 것이 기준이다. 온 판의 앞 판이 지금 내 것이면 갈아 끼운다. 둘이 함께 고쳤으면 리더는 제 것을 두고 온 것을 「이름 (김민수 님 판)」으로 곁에 놓고, 제 것을 돌려보낸다
- 리더에게 온 것이 이미 지나온 판이면 묵은 것이다 — 안 놓고 제 것을 돌려보낸다
- 리더가 아닌 쪽은 내 고침을 리더가 본 뒤에 보낸 것만 놓는다. 그 전에 온 것은 들고 있고, 리더가 내 고침을 보고 다시 보내면 그것이 그 자리를 잇는다
- 일이 끝난 뒤에 고친 것은 안 보낸다. 끝날 때까지 못 가른 것은 리더가 아니어도 곁에 놓는다
- 지운 것은 안 건너간다. 두 판 내리 그대로인 파일만 보낸다 — 아직 쓰는 중인 파일이 반쪽으로 가지 않게
"""

from __future__ import annotations

import contextlib
import hashlib
import os
import pathlib
import re
import shutil
import uuid
from collections.abc import Callable, Iterator

import teams_graph as G
from agent_job_book import Book, Job, key
from agent_link_files import fit, safe

PASSING = re.compile(r"~\$.*|.*\.(?:tmp|part|partial|crdownload)|thumbs\.db|desktop\.ini", re.I)      # 프로그램이 잠깐 두는 것 — 오피스의 잠금 · 저장하는 중의 파일 · 받는 중의 파일 · 윈도의 것
AT_ONCE = 50                  # 한 줄에 함께 띄우는 파일의 끝 — 큰 폴더를 통째로 떠 두지 않고, 뒤에 선 부탁이 오래 안 기다린다
Send = Callable[[str, str, str, list[str], pathlib.Path], None]


class Files:
    def __init__(self, book: Book) -> None:
        self._book = book
        self._glimpsed: dict[str, dict[str, tuple[int, int]]] = {}      # 앞 판에 본 크기와 고친 때
        self._both: dict[str, list[tuple[str, str, str]]] = {}

    def fits(self, rel: str) -> bool:
        parts = rel.split("/")
        return all(map(safe, parts)) and not PASSING.fullmatch(parts[-1])

    def has(self, job: Job) -> dict[str, str]:
        return {k: sha for k, (*_, sha) in job.have.items()}

    def both(self, job: Job) -> list[tuple[str, str, str]]:
        return self._both.pop(job.id, [])

    def held(self, job: Job) -> int:
        return sum(x["held"] for x in list(job.owed.values()))

    def round(self, job: Job, lines: dict[str, set[str]], send: Send) -> bool:
        for x in list(job.owed.values()):
            if not job.over:
                self._settle(job, x)
        self._look(job)
        agreed = {line: job.agreed[line] for line in lines if line in job.agreed}      # 그 사이 줄이 바뀌면 옛것에 적힌다 — 새 줄은 처음부터 다시 맞춘다
        self._give(job, lines, agreed, send)
        there = [job.have.get(k) for k, (_, at) in self._glimpsed[job.id].items() if not _late(job, at)]
        return not (job.owed or job.crossed) and all(x and x[1] >= 0 and all(theirs.get(key(x[0])) == x[3] for theirs in agreed.values()) for x in there)

    # ── 온 것 ─────────────────────────────────────────────────────────────

    def _settle(self, job: Job, x: dict) -> None:
        try:
            end = self._placed(job, x)
            x["held"] = False
        except OSError:                                # 다른 프로그램이 열고 있거나 자리가 없다 — 다음 판에 다시 한다
            x["held"], end = True, None
        if end:
            end(job, x)

    def _placed(self, job: Job, x: dict) -> Callable[[Job, dict], None] | None:
        """그 파일을 맺는 법 — 아직 더 기다리면 None."""
        path = self._at(job, x["rel"])
        if path is None:
            return self._book.dropped                  # 폴더 안의 지름길을 거쳐 밖으로 나가는 자리다
        old = job.have.get(key(x["rel"]))
        now = old[3] if old and old[1:3] == _marks(path) else _sha(path)
        k = key(x["rel"])
        if job.leads:
            takes, stale = now in ("", x["sha"], *x["bases"]), x["sha"] in job.past.get(k, [])
        else:
            mine, *under = job.sent.get(k, [None])
            takes, stale = now == x["sha"] or mine in (None, *x["bases"]) and now in ("", mine, job.agreed.get(x["line"], {}).get(k)), x["sha"] in under
        if takes:
            _swap(path, now, x)
        elif stale:                                    # 리더가 아니면 이미 이 위에 고쳐 보냈다
            return self._book.settled if job.leads else self._book.dropped
        elif job.leads or job.done:
            beside, there = _beside(path, x)
            _swap(beside, there, x)
            if not there and job.leads:                # 이어 고치시는 것은 다시 안 알린다. 리더의 PC 하나만 알린다
                self._both.setdefault(job.id, []).append((x["rel"], x["who"], beside.name))
        else:
            return None
        return self._book.settled

    def _at(self, job: Job, rel: str) -> pathlib.Path | None:
        root = pathlib.Path(job.folder)
        path = root / rel
        return path if path.resolve().is_relative_to(root.resolve()) else None

    # ── 내 것 ─────────────────────────────────────────────────────────────

    def _look(self, job: Job) -> None:
        """폴더에 지금 있는 것을 장부에 적는다 — 크기나 고친 때가 달라진 것만 읽는다."""
        before, seen = self._glimpsed.get(job.id, {}), {}
        have = {}
        for path, rel, size, at in _walked(pathlib.Path(job.folder)):
            k = key(rel)
            seen[k], old = (size, at), job.have.get(k)
            if old and old[1:3] == [size, at]:
                have[k] = old
            elif before.get(k) == (size, at) and (sha := _readable(path)):
                have[k] = [rel, size, at, sha]
            elif old:
                have[k] = [old[0], -1, -1, old[3]]      # 바뀌는 중이다 — 다 바뀐 뒤에 다시 읽는다
        self._glimpsed[job.id] = seen
        self._book.saw(job, have)

    def _give(self, job: Job, lines: dict[str, set[str]], agreed: dict[str, dict[str, str]], send: Send) -> None:
        for k, (rel, size, at, sha) in list(job.have.items()):
            to = [line for line, theirs in agreed.items() if size >= 0 and (theirs.get(k) != sha or f"{line}/{k}" in job.crossed) and (job.done or k not in lines[line] and len(lines[line]) < AT_ONCE)]
            if not to or job.over or _late(job, at):
                continue
            with _snapped(pathlib.Path(job.folder) / rel, sha) as path:
                for line in to if path else ():
                    bases = [agreed[line][k]] if k in agreed[line] else [] if job.leads else job.past.get(k, [])
                    send(line, rel, sha, bases, path)
                    self._book.gave(job, line, k, sha, bases)
                    lines[line].add(k)


def _late(job: Job, at: int) -> bool:
    """허락이 끝난 뒤에 고친 것인가 — ``at`` 은 고친 때(나노초)."""
    return job.done and at > job.closed * 1e9


# ── 파일 하나 ─────────────────────────────────────────────────────────────

def _walked(root: pathlib.Path) -> Iterator[tuple[pathlib.Path, str, int, int]]:
    """(자리, 폴더 안의 이름, 크기, 고친 때) — 폴더 밖을 가리키는 지름길은 안 따라간다."""
    top = root.resolve()
    for folder, inside, names in os.walk(root):
        here = pathlib.Path(folder)
        inside[:] = [x for x in inside if safe(x) and (here / x).resolve().is_relative_to(top)]
        for name in names:
            path = here / name
            if PASSING.fullmatch(name) or not safe(name):
                continue
            if not path.is_symlink() and (marks := _marks(path)):
                yield path, path.relative_to(root).as_posix(), *marks


def _marks(path: pathlib.Path) -> list[int]:
    """크기와 고친 때 — 없으면 빈 것이다."""
    try:
        stat = path.stat()
        return [stat.st_size, stat.st_mtime_ns]
    except OSError:
        return []


def _sha(path: pathlib.Path) -> str:
    """내용의 지문 — 없는 파일이면 "". 못 읽으면 OSError."""
    try:
        with open(path, "rb") as f:
            return hashlib.file_digest(f, "sha256").hexdigest()
    except FileNotFoundError:
        return ""


def _readable(path: pathlib.Path) -> str:
    try:
        return _sha(path)
    except OSError:
        return ""


@contextlib.contextmanager
def _snapped(path: pathlib.Path, sha: str) -> Iterator[pathlib.Path | None]:
    """그 판을 떠 둔 자리 — 뜨는 사이 바뀌었거나 못 읽으면 None: 다음 판에 다시 본다."""
    copy = G.home() / f"{uuid.uuid4().hex}.snap"
    try:
        try:
            shutil.copyfile(path, copy)
            same = _sha(copy) == sha
        except OSError:
            same = False
        yield copy if same else None
    finally:
        copy.unlink(missing_ok=True)


def _swap(path: pathlib.Path, now: str, x: dict) -> None:
    """온 파일을 그 자리에 세운다 — 견준 뒤로 지금 것(``now``)이 바뀌었거나 누가 열고 있으면 OSError."""
    if now == x["sha"]:
        return
    if now:
        open(path, "r+b").close()                      # 열려 있으면 여기서 막힌다 — 큰 파일을 뜨기 전이다
    path.parent.mkdir(parents=True, exist_ok=True)
    fresh = path.with_name(f"~{x['sha'][:16]}.tmp")
    try:
        shutil.copyfile(x["path"], fresh)
        if _sha(path) != now:
            raise OSError("그 사이 바뀌었다")
        os.replace(fresh, path)
    finally:
        fresh.unlink(missing_ok=True)


def _beside(path: pathlib.Path, x: dict) -> tuple[pathlib.Path, str]:
    """함께 고친 것을 놓을 곁의 자리와 거기 지금 있는 것 — 같은 분이 이어 고치시면 그 자리를 잇는다."""
    n = 1
    while True:
        beside = path.with_name(f"{path.stem} ({fit(x['who'])} 님 판{f' {n}' if n > 1 else ''}){path.suffix}")
        now = _sha(beside)
        if not now or now in (x["sha"], *x["bases"]):
            return beside, now
        n += 1
