"""상대 봇이 보낸 파일을 사람이 여는 폴더에 제 이름으로 놓는다 — 작업 폴더의 ``함께`` 아래, 날짜와 상대마다 하나다.

부르는 꼴::

    paths = placed(book, link, item)      # 놓은 자리들 — 이미 놓은 것이면 그 자리들을 다시 낸다
"""

from __future__ import annotations

import pathlib
import re
import shutil
import time

import bot_work_tool as K
from asks import work_value  # 일일 보고의 자리는 bot_skills 가 sys.path 에 넣었다
from bot_link_book import Book, Item, Link

SHARED = "함께"
PATH_MOST = 250               # 윈도가 받는 온 경로의 끝에서, 같은 이름에 붙는 번호의 몫을 뺀 것
UNFIT = re.compile(r'[<>:"/\\|?*\x00-\x1f]')


def placed(book: Book, link: Link, item: Item) -> list[pathlib.Path]:
    if not item["files"]:
        return []
    placed = item["placed"]
    folder = K.folder_of(work_value()) / SHARED / f"{time.strftime('%m-%d')} {_fit(link.who)}"
    for i, name in list(enumerate(item["files"]))[len(placed):]:
        folder.mkdir(parents=True, exist_ok=True)
        to = _free(folder, _cut(_fit(name), PATH_MOST - len(str(folder)) - 1))
        shutil.copyfile(book.path(link.id, item["n"], i, out=False), to)
        placed.append(str(to))
        book.save()                        # 하나마다 적는다 — 다음 것에서 막히면 거기서부터 잇는다
    return [pathlib.Path(p) for p in placed]


def _fit(name: str) -> str:
    """윈도가 받는 파일 이름 — 다른 PC 가 적어 보낸 이름이라 폴더를 건너가는 글자도 뺀다."""
    return UNFIT.sub("_", name).strip(" .") or "이름 없음"


def _cut(name: str, most: int) -> str:
    """긴 이름은 앞머리와 확장자만 남긴다."""
    path = pathlib.PurePath(name)
    return name if len(name) <= most else path.stem[:most - len(path.suffix)] + path.suffix


def _free(folder: pathlib.Path, name: str) -> pathlib.Path:
    path, n = folder / name, 2
    while path.exists():
        path = folder / f"{pathlib.PurePath(name).stem} ({n}){pathlib.PurePath(name).suffix}"
        n += 1
    return path
