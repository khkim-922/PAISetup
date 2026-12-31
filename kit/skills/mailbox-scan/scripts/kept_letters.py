"""한 번 읽은 메일의 본문과 그 메일에 붙은 문서함 문서의 열쇠를 이 PC 에 남긴다 — 다시 읽을 때 서버에서 또 안 받고, 쌓인 메일을 본문의 말로 찾게 하고, 메일함에서 사라진 메일의 본문을 걷는다. 받아 둔 것의 자리도 여기서 정한다. 원본만 고친다 —
게이트(`regen`)가 mailbox-scan 에 바이트째 베낀다: 남기는 것은 메일 읽기(`mail_body.mail_text`), 찾고 걷는 것은 메일함 스캔이다. 표준 라이브러리와 곁의 `data_root` 밖은 안 싣는다.

    keep(unid, Kept(text, hidden, images, files, links))   # 남긴다 — 못 남기면 sqlite3.Error · OSError
    kept(unid)                                      # 남긴 것 · 없거나 링크 없이 남긴 줄이면 None — 그 한 통만 새로 받아 채운다
    texts()                                         # {번호: 첨부 이름과 본문} — 남긴 것 다
    keep_papers(unid, papers)                       # 그 메일에 붙은 문서함 문서들 — {"name", "key"}
    papers()                                        # {번호: [(문서 열쇠, 이름)…]} — 글은 문서함 읽기가 따로 남긴다
    keep_only(unids)                                # 이 메일들의 것만 두고 나머지를 걷는다
"""

from __future__ import annotations

import json
import os
import pathlib
import sqlite3
from collections.abc import Collection, Iterable, Iterator
from contextlib import closing, contextmanager
from typing import NamedTuple

from data_root import data_home

ORG_CACHE_DIR = ".company-mail"        # 받아 둔 것의 자리 — 홈 아래(임시 폴더는 정리 도구가 지운다)
DATA_ROOT_DIR = "company-mail"         # 데이터 뿌리(설치기가 심는다) 아래의 자리 이름 — ``ORG_CACHE_DIR`` 의 점 없는 이름
LETTERS_FILE = "letters.db"            # 여러 손이 함께 쓴다 — 보고가 여러 통을 나란히 읽어, 잠금이 있는 SQLite 파일 하나로 둔다
WAIT_S = 5                             # 다른 손이 쓰는 동안 기다리는 한도(초)
TABLE = "create table if not exists letter(unid text primary key, text text not null, hidden int not null, images text not null, files text not null, links text) without rowid"
PAPERS_TABLE = "create table if not exists paper(unid text not null, key text not null, name text not null, primary key(unid, key)) without rowid"


class Kept(NamedTuple):
    """메일 한 통의 본문 — 글 · 걷은 숨긴 덩이 수 · 본문 그림의 주소 · 첨부의 이름 · 링크의 (글, 주소)."""
    text: str
    hidden: int = 0
    images: tuple[str, ...] = ()
    files: tuple[str, ...] = ()
    links: tuple[tuple[str, str], ...] = ()


def cache_dir() -> pathlib.Path:
    """받아 둔 것(본문 · 조직도 · 메일함 주소)의 자리 — ``MAIL_ORG_CACHE_DIR`` 이 있으면 그 폴더, 없으면 ``PAISETUP_DATA_ROOT``
    뿌리의 ``company-mail``, 그것도 없으면 홈 아래 ``ORG_CACHE_DIR``."""
    root = os.environ.get("MAIL_ORG_CACHE_DIR", "").strip()
    if root:
        return pathlib.Path(root)
    return data_home(DATA_ROOT_DIR, pathlib.Path.home() / ORG_CACHE_DIR)


@contextmanager
def opened() -> Iterator[sqlite3.Connection]:
    """남긴 본문의 파일을 열어 한 번에 맺는다 — 없으면 짓는다."""
    folder = cache_dir()
    folder.mkdir(parents=True, exist_ok=True)
    with closing(sqlite3.connect(folder / LETTERS_FILE, timeout=WAIT_S)) as db, db:
        db.execute(TABLE)
        db.execute(PAPERS_TABLE)
        with_links(db)
        yield db


def with_links(db: sqlite3.Connection) -> None:
    """링크 칸이 없는 옛 파일에 그 칸을 더한다 — 있던 줄은 빈 채(null)로 두어 찾기는 그대로 되고, 읽을 때 그 한 통만 새로 받는다. 옛 파일을 든 PC 가 없으면 걷는다."""
    missing = lambda: "links" not in {row[1] for row in db.execute("pragma table_info(letter)")}  # noqa: E731
    if missing():
        db.execute("begin immediate")                # 나란히 연 손이 그사이 더했을 수 있어, 쓰기를 쥔 뒤 다시 본다
        if missing():
            db.execute("alter table letter add column links text")


def keep(unid: str, letter: Kept) -> None:
    """한 통을 남긴다 — 이미 있으면 새것으로 바꾼다."""
    with opened() as db:
        db.execute("insert or replace into letter(unid, text, hidden, images, files, links) values(?, ?, ?, ?, ?, ?)",
                   (unid.upper(), letter.text, letter.hidden, json.dumps(letter.images), "\n".join(letter.files), json.dumps(letter.links, ensure_ascii=False)))


def kept(unid: str) -> Kept | None:
    """남긴 한 통 — 없거나 링크 없이 남긴 줄이면 None."""
    with opened() as db:
        row = db.execute("select text, hidden, images, files, links from letter where unid = ? and links is not null", (unid.upper(),)).fetchone()
    return Kept(row[0], row[1], tuple(json.loads(row[2])), tuple(row[3].splitlines()), tuple(map(tuple, json.loads(row[4])))) if row else None


def texts() -> dict[str, str]:
    """남긴 것 다 — 번호마다 첨부의 이름과 본문을 이은 글."""
    with opened() as db:
        return {unid: f"{files}\n{text}" for unid, files, text in db.execute("select unid, files, text from letter")}


def keep_papers(unid: str, papers: Iterable[dict[str, str]]) -> None:
    """그 메일에 붙은 문서함 문서들의 열쇠와 이름을 남긴다."""
    with opened() as db:
        db.executemany("insert or replace into paper values(?, ?, ?)", [(unid.upper(), p["key"].lower(), p["name"]) for p in papers])


def papers() -> dict[str, list[tuple[str, str]]]:
    """남긴 것 다 — 번호마다 붙은 문서함 문서의 (열쇠, 이름)들."""
    got: dict[str, list[tuple[str, str]]] = {}
    with opened() as db:
        for unid, key, name in db.execute("select unid, key, name from paper"):
            got.setdefault(unid, []).append((key, name))
    return got


def keep_only(unids: Collection[str]) -> None:
    """`unids` 의 것만 두고 나머지를 걷는다."""
    with opened() as db:
        for table in ("letter", "paper"):
            extra = [row for row in db.execute(f"select distinct unid from {table}") if row[0] not in unids]
            db.executemany(f"delete from {table} where unid = ?", extra)
