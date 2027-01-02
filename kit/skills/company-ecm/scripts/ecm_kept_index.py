"""남긴 글자(.md)의 본문과 메타데이터를 이 PC에 SQLite 하나로 색인해 질의로 찾게 한다.

남긴 장은 열쇠로만 다시 찾을 수 있었다 — 쌓인 글자 가운데 질의에 맞는 것을 열쇠 없이 찾으려면 인덱스가 필요하다.
인덱스 파일은 남긴 글자 폴더(`text_dir()`) 안에 두고, 채울 때만 서버를 묻는다(``index-kept``) — 찾는 쪽은 인덱스만 읽는다(``search-kept``).
FTS5 · 임베딩은 쓰지 않는다 — 조사 붙은 낱말과 2자 낱말이 한국어로 깨지므로 평문 본문에 파이썬으로 부분 문자열을 잰다.

    index_kept(ecm) -> IndexSummary   # 장을 훑어 채운다 — 본문은 바뀐 장만 다시 쓰고, 메타데이터는 매 판 열쇠마다 한 번씩 서버를 묻는다
    search_kept(words, ...)           # 인덱스에서만 찾는다 — 세션 없이
"""

from __future__ import annotations

import pathlib
import sqlite3
import time
from contextlib import closing, contextmanager
from dataclasses import dataclass
from typing import Iterator

from ecm_base import ArgsError, CLASSIFIED_LEVELS, EcmError, EXIT_OK, level_name
from ecm_kept import read_kept_file
from kept_papers import KEPT_NAME, text_dir


INDEX_FILE = "kept-index.sqlite"      # 남긴 글자 폴더 안에 두는 인덱스 파일 — 남긴 장(.md) 이름과 안 겹친다
WAIT_S = 5                            # 다른 손이 쓰는 동안 기다리는 한도(초) — kept_letters 선례
TABLE = ("create table if not exists kept(path text primary key, object_id text not null, picked int not null, "
         "title text not null, version text not null, security_level text not null, open_flag text not null, "
         "core int not null, folder_path text not null, cabinet text not null, tags text not null, "
         "kept_at text not null, mtime_ns int not null, size int not null, body text not null) without rowid")

TITLE_WEIGHT = 10                     # 제목에 낱말이 들면 — 본문보다 먼저 본다
TAG_WEIGHT = 5                        # 태그에 낱말이 들면
BODY_CAP = 20                         # 본문의 낱말 개수를 이 수에서 멈춘다 — 한 장이 점수만 부풀지 않게
DEFAULT_LIMIT = 10                    # 검색 한 판이 내는 줄 수
SNIPPET_CHARS = 40                    # 발췌가 낱말 앞뒤로 가져오는 글자 수


@dataclass(frozen=True)
class KeptRow:
    """인덱스의 줄 하나 — 남긴 장의 파일과, 빌드 때 서버에서 읽은 메타데이터와, 본문."""
    path: pathlib.Path
    object_id: str
    picked: bool
    title: str
    version: str
    security_level: str
    open_flag: str
    core: bool
    folder_path: str
    cabinet: str
    tags: str
    kept_at: str
    mtime_ns: int
    size: int
    body: str


@dataclass(frozen=True)
class ScoredHit:
    """검색의 한 줄 — 채점한 장과 점수, 등급 문을 지난 판에만 실는 발췌(없으면 None)."""
    row: KeptRow
    score: int
    snippet: str | None
    gated: bool


@dataclass(frozen=True)
class IndexSummary:
    """한 판의 채움 결과 — 훑은 장 수와 새로 · 갱신 · 그대로 · 걷은 수, 서버를 못 물은 열쇠와 까닭."""
    scanned: int
    added: int
    updated: int
    skipped: int
    removed: int
    failed: tuple[tuple[str, str], ...] = ()


def index_path() -> pathlib.Path:
    """인덱스 파일의 자리 — 남긴 글자 폴더 안."""
    return text_dir() / INDEX_FILE


@contextmanager
def opened() -> Iterator[sqlite3.Connection]:
    """인덱스 파일을 열어 한 번에 맺는다 — 없으면 짓는다."""
    folder = text_dir()
    folder.mkdir(parents=True, exist_ok=True)
    with closing(sqlite3.connect(folder / INDEX_FILE, timeout=WAIT_S)) as db, db:
        db.execute(TABLE)
        yield db


def cmd_index_kept(args, ecm) -> int:
    """남긴 글자를 인덱스에 채운다 — 창도 에이전트도 안 쓴다."""
    folder = text_dir()
    if not folder.is_dir():
        print(f"남긴 글자 폴더가 없다: {folder} — read 로 한 번이라도 읽으면 생긴다")
        return EXIT_OK
    summary = index_kept(ecm)
    print(f"인덱스 {index_path()} — 장 {summary.scanned}건 훑음: 새로 {summary.added} · 갱신 {summary.updated} · 그대로 {summary.skipped} · 걷음 {summary.removed}")
    for key, why in summary.failed:
        print(f"  실패 {key} — {why} (다음 index-kept 가 다시 묻는다)")
    return EXIT_OK


def index_kept(ecm) -> IndexSummary:
    """남긴 글자 폴더의 `.md`를 훑어 인덱스를 채운다 — 파일이 그대로면 본문은 건드리지 않고, 사라진 파일의 줄은 걷는다.

    메타데이터는 매 판 다시 읽는다 — 파일이 그대로여도 서버에서 등급이 바뀌었을 수 있어,
    같은 열쇠의 장이 여러 개여도 이번 판에 한 번만 ``doc_state``(판 · 등급 · 이름) + ``property_page``(폴더 · 문서함 · 태그)로 서버를 묻는다.
    그대로인 장은 바뀐 자리만 갱신하고, 새로 읽기에 실패하면 옛 줄은 남기고 실패로 낸다(다음 판에 다시 묻는다).
    한 장이 실패해도 그 장만 실패로 남기고 나머지는 채운다."""
    folder = text_dir()
    scanned, seen = 0, set()
    added = updated = skipped = removed = 0
    failed: list[tuple[str, str]] = []
    meta_cache: dict[str, dict] = {}
    with opened() as db:
        for path in sorted(folder.glob("*.md")):
            match = KEPT_NAME.search(path.name)
            if not match:
                continue
            scanned += 1
            seen.add(path)
            try:
                stat = path.stat()
                current = _row_by_path(db, path)
                if current is not None and current.mtime_ns == stat.st_mtime_ns and current.size == stat.st_size:
                    try:
                        changed = _refresh_meta(db, current, _meta_for(ecm, match[1], meta_cache))
                    except EcmError as exc:
                        failed.append((match[1], str(exc)))   # 옛 줄은 남긴다 — 다음 판에 다시 묻는다
                        continue
                    if changed:
                        updated += 1
                    else:
                        skipped += 1
                    continue
                body = read_kept_file(path).text
                meta = _meta_for(ecm, match[1], meta_cache)
                _store(db, path, match, stat, body, meta)
            except (EcmError, OSError, ValueError, sqlite3.Error) as exc:
                failed.append((match[1], str(exc)))
                seen.discard(path)   # 실패한 장은 옛 줄을 남기지 않는다 — 파일과 안 맞는 본문을 내지 않는다
                continue
            if current is None:
                added += 1
            else:
                updated += 1
        db.commit()   # 채운 줄은 걷기 전에 맺는다 — 걷기가 실패해도 채움이 남는다
        try:
            removed = _drop_missing(db, seen)
        except sqlite3.Error as exc:
            failed.append(("", str(exc)))
            removed = 0
    return IndexSummary(scanned, added, updated, skipped, removed, tuple(failed))


def _row_by_path(db: sqlite3.Connection, path: pathlib.Path) -> KeptRow | None:
    row = db.execute("select * from kept where path = ?", (str(path),)).fetchone()
    return _to_row(row) if row else None


def _refresh_meta(db: sqlite3.Connection, current: KeptRow, meta: dict) -> bool:
    """그대로인 장의 메타데이터만 다시 맞춘다 — 본문 · 남은 시각 · 파일 표시는 손대지 않는다. 바뀐 것이 있으면 그 자리만 갱신하고 ``True``."""
    values = (meta["title"], meta["version"], meta["security_level"], meta["open_flag"], meta["core"],
              meta["folder_path"], meta["cabinet"], meta["tags"])
    if values == (current.title, current.version, current.security_level, current.open_flag,
                  1 if current.core else 0, current.folder_path, current.cabinet, current.tags):
        return False
    db.execute("update kept set title = ?, version = ?, security_level = ?, open_flag = ?, core = ?, "
               "folder_path = ?, cabinet = ?, tags = ? where path = ?", (*values, str(current.path)))
    return True


def _meta_for(ecm, object_id: str, cache: dict[str, dict]) -> dict:
    """그 열쇠의 메타데이터 — 이번 판에 읽은 값이 있으면 그걸, 없으면 서버에서 읽어 이번 판에 남긴다."""
    if object_id in cache:
        return cache[object_id]
    state = ecm.doc_state(object_id)
    page = ecm.property_page(object_id)
    security = state.security
    meta = {"title": state.title, "version": state.version,
            "security_level": security.level if security else "", "open_flag": security.open_flag if security else "",
            "core": 1 if security and security.core else 0,
            "folder_path": page.inputs.get("MS_FOLDER_PATH", "").strip(),
            "cabinet": page.inputs.get("MS_CABINET_NAME", "").strip(),
            "tags": page.inputs.get("MS_TAG_LIST", "").strip()}
    cache[object_id] = meta
    return meta


def _store(db: sqlite3.Connection, path: pathlib.Path, match, stat, body: str, meta: dict) -> None:
    """한 장을 인덱스에 쓴다 — 같은 파일이 있으면 새것으로 바꾼다."""
    db.execute("insert or replace into kept values(?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
               (str(path), match[1], 1 if ".picked." in match.group(0) else 0,
                meta["title"], meta["version"], meta["security_level"], meta["open_flag"], meta["core"],
                meta["folder_path"], meta["cabinet"], meta["tags"],
                time.strftime("%Y-%m-%d %H:%M", time.localtime(stat.st_mtime)), stat.st_mtime_ns, stat.st_size, body))


def _drop_missing(db: sqlite3.Connection, seen: set[pathlib.Path]) -> int:
    """훑은 폴더에 없는 파일의 줄을 걷는다 — 남긴 장은 사람이 치우는 것이지만 인덱스는 파일이 진본이다."""
    extra = [row[0] for row in db.execute("select path from kept") if pathlib.Path(row[0]) not in seen]
    db.executemany("delete from kept where path = ?", [(p,) for p in extra])
    return len(extra)


def _to_row(row) -> KeptRow:
    """인덱스의 줄(``select *`` 순서) → ``KeptRow``."""
    return KeptRow(pathlib.Path(row[0]), row[1], bool(row[2]), row[3], row[4], row[5], row[6], bool(row[7]),
                   row[8], row[9], row[10], row[11], row[12], row[13], row[14])


def cmd_search_kept(args, ecm) -> int:
    """남긴 글자 인덱스에서 질의로 찾는다 — 세션 없이 인덱스만 읽는다."""
    words = [w for w in args.words if w.strip()]
    if not words:
        raise ArgsError("찾을 낱말을 하나는 준다 — 제목 · 본문에 부분 글자로 들어 있는 낱말이다")
    if args.kept_limit < 1:
        raise ArgsError("--limit 은 1 이상이다")
    if not index_path().is_file():
        print(f"인덱스가 없다: {index_path()} — 먼저 index-kept 로 채운다")
        return EXIT_OK
    hits = search_kept(words, folder=args.kept_folder, security=args.kept_security, limit=args.kept_limit, ai_ok=args.ai_ok)
    if not hits:
        print(f"남긴 글자 인덱스에서 0건 — 질의: {' '.join(words)}")
        print("인덱스가 낡았을 수 있다 — index-kept 로 다시 채우거나, 서버 search --text 로 찾는다")
        return EXIT_OK
    print(f"남긴 글자 인덱스에서 {len(hits)}건 — 질의: {' '.join(words)} (인덱스 등급은 빌드 때 값이다 — read 가 다시 문을 지낸다)")
    for i, hit in enumerate(hits, 1):
        row = hit.row
        if hit.gated and not args.ai_ok:
            print(f"{i:>3}. id {row.object_id}")
            print(f"     등급 문을 안 지난다 — read {row.object_id} 로 열면 묻는다")
            continue
        bits = [row.title or row.path.name, f"판 {row.version}" if row.version else "",
                f"보안 {level_name(row.security_level)}" if row.security_level else "등급 미상",
                row.cabinet or row.folder_path, f"id {row.object_id}"]
        print(f"{i:>3}. " + " · ".join(b for b in bits if b))
        if hit.snippet:
            print(f"     …{hit.snippet}…")
    print("다음: 근거를 대며 답하려면 그 줄의 열쇠로 read 를 부르면 남긴 글자로 답한다(등급 문을 다시 지난다)")
    return EXIT_OK


def search_kept(words: list[str], *, folder: str = "", security: str = "", limit: int = DEFAULT_LIMIT, ai_ok: bool = False) -> list[ScoredHit]:
    """인덱스에서 질의로 찾는다 — 낱말이 모두 제목 · 태그 · 본문에 부분 문자열로 있어야 한다.

    열쇠마다 하나만 낸다(온 판 장 우선 · 없으면 고른 장). 기밀 · 핵심기술 · 등급 미상 행은 ``ai_ok`` 가 아니면 발췌를 내지 않는다."""
    if limit < 1:
        raise ArgsError("--limit 은 1 이상이다")
    with opened() as db:
        rows = [_to_row(row) for row in db.execute("select * from kept")]
    best: dict[str, ScoredHit] = {}
    for row in rows:
        if folder and folder.lower() not in row.folder_path.lower():
            continue
        if security and row.security_level != security:
            continue
        score = _score(row, words)
        if score is None:
            continue
        gated = _gated(row)
        hit = ScoredHit(row, score, None if gated and not ai_ok else _snippet(row.body, words), gated)
        current = best.get(row.object_id)
        if current is None or (hit.row.picked, -hit.row.mtime_ns, -hit.score) < (current.row.picked, -current.row.mtime_ns, -current.score):
            best[row.object_id] = hit
    return sorted(best.values(), key=lambda hit: (-hit.score, -hit.row.mtime_ns))[:limit]


def _gated(row: KeptRow) -> bool:
    """등급 문을 안 지난 행인가 — 기밀 · 핵심기술이거나 등급을 못 읽은 줄이다."""
    return not row.security_level or row.security_level in CLASSIFIED_LEVELS or row.core


def _score(row: KeptRow, words: list[str]) -> int | None:
    """낱말마다 제목 · 태그 · 본문에 부분 문자열로 있는지 잰다 — 하나라도 없으면 None(그 장은 질의에 안 맞는다)."""
    title, tags, body = row.title.lower(), row.tags.lower(), row.body.lower()
    total = 0
    for word in words:
        low = word.lower()
        in_title, in_tags, count = low in title, low in tags, body.count(low)
        if not in_title and not in_tags and not count:
            return None
        total += TITLE_WEIGHT * in_title + TAG_WEIGHT * in_tags + min(count, BODY_CAP)
    return total


def _snippet(body: str, words: list[str]) -> str | None:
    """첫 낱말이 본문에 처음 든 자리를 앞뒤로 가져온다 — 없으면 None."""
    low = body.lower()
    starts = [(pos, word) for word in words if (pos := low.find(word.lower())) >= 0]
    if not starts:
        return None
    pos, word = min(starts)
    start = max(0, pos - SNIPPET_CHARS)
    end = min(len(body), pos + len(word) + SNIPPET_CHARS)
    return " ".join(body[start:end].split())
