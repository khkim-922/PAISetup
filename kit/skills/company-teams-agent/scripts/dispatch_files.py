"""방의 글에 붙은 그림과 파일을 받아 파견의 폴더에 놓고, 그 자리를 글에 적을 줄로 낸다.

부르는 꼴::

    lines, pictures = placed(m, folder)      # 글에 적을 줄들과 그림 파일들 — 못 받은 것은 못 받았다고 적는다
"""

from __future__ import annotations

import pathlib
import re

import agent_settings as S
import teams_cache as T
import teams_files as F
import teams_graph as G
from agent_pictures import Shown

FETCH_S = 60
FILE = "[붙은 파일 — {path}]"
MISSED = "[붙은 파일 — {name}: 못 받았다. {why}]"
UNASKED = "켠 사람의 PC 에서 회사 계정의 파일 허락이나 로그인을 이어야 한다"
UNSAFE = re.compile(r'[<>:"/\\|?*\x00-\x1f]')


def placed(m: T.Message, folder: pathlib.Path) -> tuple[list[str], list[pathlib.Path]]:
    here = folder / str(m.id)
    shown = Shown(here)
    marks = shown.marks(m)
    return [*marks, *(_received(name, link, here) for name, link in m.files)], shown.paths


def _received(name: str, link: str, here: pathlib.Path) -> str:
    path = here / UNSAFE.sub("_", name)
    if not path.is_file():
        if G.unasked("files") or G.login_needed():      # 붙어 보면 허락 창이 뜬다
            return MISSED.format(name=name, why=UNASKED)
        here.mkdir(parents=True, exist_ok=True)
        with G.Line("files", answer_s=FETCH_S) as line:
            got = F.fetch(line, link, path)
        S.note(f"dispatch file {got.state}")
        if got.state != "sent":
            return MISSED.format(name=name, why=got.why or got.state)
    return FILE.format(path=path.as_posix())
