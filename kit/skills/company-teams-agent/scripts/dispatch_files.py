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
UNSAFE = re.compile(r'[<>:"/\\|?*\x00-\x1f]')


def placed(m: T.Message, folder: pathlib.Path) -> tuple[list[str], list[pathlib.Path]]:
    here = folder / str(m.id)
    shown = Shown(here)
    marks = shown.marks(m)
    left = [(name, link) for name, link in m.files if not _seat(name, here).is_file()]
    missed = _missed(left, here) if left else {}
    return [*marks, *(MISSED.format(name=name, why=missed[name]) if name in missed else FILE.format(path=_seat(name, here).as_posix()) for name, _ in m.files)], shown.paths


def _seat(name: str, here: pathlib.Path) -> pathlib.Path:
    return here / UNSAFE.sub("_", name)


def _missed(files: list[tuple[str, str]], here: pathlib.Path) -> dict[str, str]:
    """파일을 받아 놓고, 못 받은 것마다의 까닭을 낸다."""
    here.mkdir(parents=True, exist_ok=True)
    missed, shut = {}, ""
    for name, link in files:
        if not shut:      # 로그인이 없어 못 받은 것은 나머지도 같다
            with G.Line("files", answer_s=FETCH_S) as line:      # 답이 끊긴 줄은 더 못 써 파일마다 연다
                got = F.fetch(line, link, _seat(name, here))
            S.note(f"dispatch file {got.state}")
            shut = G.sign_in(got.state)
        if shut or got.state != "sent":
            missed[name] = shut or got.why or got.state
    return missed
