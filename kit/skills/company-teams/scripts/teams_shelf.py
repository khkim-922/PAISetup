"""Teams 캐시에서 푼 것을 이 프로세스의 메모리에 들고 있다가, 다시 읽을 때 새로 선 것만 푼다. 푼 글을 파일로 쓰지 않는다. 꼴을 푸는 법은 ``teams_cache`` 가 든다.

부르는 꼴::

    cache = shelf.read()        # 받아 둔 글과 방 전부(``Cache``) — 부르는 쪽은 고치지 않는다
    new = shelf.heard()         # 앞서 이 부름이 낸 뒤로 로그에 붙은 글 — 처음이면 로그에 든 글 전부

- 테이블(``.ldb``)은 한 번 쓰면 안 바뀐다 — 이름과 크기가 같으면 푼 것을 그대로 쓴다. 로그(``.log``)는 뒤에 붙기만 한다 — 다 온 묶음까지 읽고 그 자리부터 잇는다
- 앱이 로그를 갈면(압축) 그 사이의 글은 테이블에 있다 — ``heard`` 는 그때 전부를 낸다. 앞서 낸 글이 다시 올 수 있어 부르는 쪽이 글의 id 로 가른다
- 원본은 바이트를 읽는 동안만 연다 — 앱이 쓰는 중이라 붙잡지 않는다. 읽는 사이 앱이 파일을 갈아 끼우면 다시 읽는다
"""

from __future__ import annotations

import os
import pathlib
import threading
from dataclasses import dataclass, field
from itertools import chain

import teams_cache as T

PACKAGE = "MSTeams_8wekyb3d8bbwe"
DB_DIR = ("LocalCache", "Microsoft", "MSTeams", "EBWebView", "WV2Profile_tfw", "IndexedDB",
          "https_teams.microsoft.com_0.indexeddb.leveldb")
ENV_DB = "TEAMS_CACHE_DIR"        # 캐시 폴더를 바로 대는 자리 — 검사의 가짜 캐시 · 프로필이 다른 PC
TRIES = 3                   # 읽는 사이 앱이 파일을 갈아 끼우면 다시 읽는 수


def cache_dir() -> pathlib.Path:
    """캐시 폴더 — ``TEAMS_CACHE_DIR`` 이 있으면 그 자리, 없으면 이 사용자의 새 Teams 패키지 자리."""
    if os.environ.get(ENV_DB):
        p = pathlib.Path(os.environ[ENV_DB])
    else:
        base = os.environ.get("LOCALAPPDATA")
        if not base:
            raise T.CacheError("LOCALAPPDATA 가 없다 — Windows 의 새 Teams 앱 자리를 못 찾는다")
        p = pathlib.Path(base, "Packages", PACKAGE, *DB_DIR)
    if not p.is_dir():
        raise T.CacheError(f"Teams 앱의 캐시 폴더가 없다: {p} — 새 Teams 앱이 이 PC 에 깔려 로그인된 적이 있어야 한다")
    return p


@dataclass
class _Table:
    size: int
    rows: list[T.Row]


@dataclass
class _Log:
    at: int = 0                                          # 다 온 묶음의 끝 — 다음에 읽을 자리
    rows: list[T.Row] = field(default_factory=list)
    told: int = 0                                        # ``heard`` 가 낸 줄의 수


class Shelf:
    def __init__(self) -> None:
        self._held = threading.RLock()
        self._empty(pathlib.Path())

    def _empty(self, folder: pathlib.Path) -> None:
        self._folder, self._cache = folder, None
        self._tables: dict[str, _Table] = {}
        self._logs: dict[str, _Log] = {}
        self._heard: list[str] = []                      # ``heard`` 가 마지막으로 본 로그의 이름

    def _here(self) -> pathlib.Path:
        folder = cache_dir()
        if folder != self._folder:
            self._empty(folder)
        return folder

    def _names(self, folder: pathlib.Path, suffix: str = "") -> list[str]:
        return sorted(f.name for f in folder.iterdir() if f.suffix in ((suffix,) if suffix else (".ldb", ".log")))

    def _follow(self, path: pathlib.Path) -> None:
        """로그의 뒤에 붙은 것만 읽어 더한다."""
        log = self._logs.setdefault(path.name, _Log())
        if path.stat().st_size <= log.at:
            return
        with open(path, "rb") as f:
            f.seek(log.at)
            added, log.at = T.log_rows(f.read(), log.at)
        if added:
            log.rows += added
            self._cache = None

    def _refresh(self, folder: pathlib.Path) -> None:
        """들고 있는 것을 지금 폴더에 맞춘다 — 읽는 사이 파일이 갈렸으면 다시 맞춘다."""
        for _ in range(TRIES):
            names = self._names(folder)
            try:
                raw = {n: (folder / n).read_bytes() for n in names if n.endswith(".ldb") and not self._has(folder / n)}
                for name in names:
                    if name.endswith(".log"):
                        self._follow(folder / name)
            except OSError:
                continue
            if self._names(folder) != names:
                continue
            gone = (self._tables.keys() | self._logs.keys()) - set(names)
            for name in gone:
                self._tables.pop(name, None)
                self._logs.pop(name, None)
            for name, data in raw.items():
                self._tables[name] = _Table(len(data), T.table_rows(data))
            if raw or gone:
                self._cache = None
            return
        raise T.CacheError("캐시를 읽는 동안 Teams 앱이 파일을 거듭 갈아 끼웠다 — 잠시 뒤 다시 부른다")

    def _has(self, path: pathlib.Path) -> bool:
        held = self._tables.get(path.name)
        return held is not None and held.size == path.stat().st_size

    def read(self) -> T.Cache:
        with self._held:
            self._refresh(self._here())
            if self._cache is None:
                held = [self._tables[n].rows for n in sorted(self._tables)] + [self._logs[n].rows for n in sorted(self._logs)]
                if not held:
                    raise T.CacheError("캐시 폴더에 테이블(.ldb) · 로그(.log)가 없다")
                self._cache = T.gathered(chain.from_iterable(held))
            return self._cache

    def heard(self) -> list[T.Message]:
        with self._held:
            folder = self._here()
            names = self._names(folder, ".log")
            if self._heard and names != self._heard:
                got = self.read().messages
            else:
                for name in names:
                    self._follow(folder / name)
                new = [row for n in names for row in self._logs[n].rows[self._logs[n].told:]]
                got = T.messages_in(item for _, _, kind, item in new if kind == T.PUT)
            self._heard = names
            for log in self._logs.values():
                log.told = len(log.rows)
            return got


shelf = Shelf()             # 이 프로세스의 하나 — 듣는 손과 답하는 줄이 함께 쓴다
