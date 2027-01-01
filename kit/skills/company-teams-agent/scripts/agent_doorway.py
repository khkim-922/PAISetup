"""에이전트가 방에 들고 날 때의 대사와 그림 — 켠 사람이 정한 것만 에이전트의 자료 폴더에 두고, 방에 올릴 글로 낸다. 안 정했으면 아무것도 안 낸다. 올리지는 않는다.

부르는 꼴 — ``at`` 은 들어갈 때 ``COMES`` · 나갈 때 ``GOES`` 다::

    got = kept(bot, at)                  # Cue(line, picture) — 안 정한 것은 "" 와 None. ``bot`` 은 따로 등록한 에이전트의 id, 나의 에이전트면 ""
    got = keep(bot, at, line, picture)   # 준 것만 바꾼다 — None 은 그대로 두고 "" 는 걷는다. ``picture`` 는 GIF 파일의 자리고, Teams 의 글에 못 넣는 것이면 ``Refused``
    what = told(got)                     # 사람에게 보이는 말 — 「대사」 · 그림. 정한 것이 없으면 ""
    got = of(name, bot, conv, at)        # 그 이름의 에이전트가 그 방에서 쓸 것 — 제 이름으로 등록하지 않은 에이전트면 빈 것
    text = said(got)                     # 방에 올릴 글 — 정한 것이 없으면 ""
"""

from __future__ import annotations

import os
import pathlib
from typing import NamedTuple

import agent_settings as S
import teams_bot as C
import teams_graph as G
from teams_folder import load, of_bot, save, unlocked
from teams_rooms import Refused

COMES, GOES = "entrance", "farewell"      # 자료 폴더의 파일 이름이기도 하다
WITH_FILE = "[파일 {path}]"      # 글에 파일을 붙이는 줄 — ``agent_voice`` 가 읽는다

MOST_BYTES, MOST_PX = 1_000_000, 1024      # 에이전트의 글에 들어가는 그림의 위 — Teams 가 정한 것이다
LIMITS = f"{MOST_BYTES // 1_000_000} MB · 가로세로 {MOST_PX} 픽셀 안의 GIF 여야 방의 글에 들어간다"


class Cue(NamedTuple):
    line: str = ""
    picture: pathlib.Path | None = None


def _picture(bot: str, at: str) -> pathlib.Path:
    return G.home() / of_bot(bot, f"{at}.gif")


def _line(bot: str, at: str) -> str:
    return of_bot(bot, f"{at}.json")


def kept(bot: str, at: str) -> Cue:
    path = _picture(bot, at)
    return Cue(load(_line(bot, at), {}).get("line", ""), path if path.is_file() else None)


def _fits(gif: bytes) -> None:
    if gif[:6] not in (b"GIF87a", b"GIF89a"):
        raise Refused(f"GIF 파일이 아니다 — {LIMITS}")
    wide, high = (int.from_bytes(gif[at:at + 2], "little") for at in (6, 8))
    if len(gif) > MOST_BYTES or max(wide, high) > MOST_PX:
        raise Refused(f"그림이 {len(gif) / 1_000_000:.1f} MB · {wide}x{high} 다 — {LIMITS}. 줄여서 다시 준다")


def keep(bot: str, at: str, line: str | None, picture: str | None) -> Cue:
    if picture:
        try:
            gif = pathlib.Path(picture).read_bytes()
        except OSError as e:
            raise Refused(f"그림 파일을 못 읽었다({e.strerror}): {picture}") from None
        _fits(gif)
        path = _picture(bot, at)
        path.with_suffix(".tmp").write_bytes(gif)
        unlocked(lambda: os.replace(path.with_suffix(".tmp"), path))
    elif picture is not None:
        _picture(bot, at).unlink(missing_ok=True)
    if line is not None:
        save(_line(bot, at), {"line": line.strip()})
    return kept(bot, at)


def told(got: Cue) -> str:
    return " · ".join(filter(None, (got.line and f"「{got.line}」", "그림" if got.picture else "")))


def of(name: str, bot: str, conv: str, at: str) -> Cue:
    borrowed = not bot and name != S.alias_of(conv)      # 나의 에이전트의 얼굴을 빌려 말하는 다른 이름의 파견이다
    return Cue() if borrowed or not C.face_name(bot) else kept(bot, at)


def said(got: Cue) -> str:
    return "\n".join(filter(None, (got.line, WITH_FILE.format(path=got.picture) if got.picture else "")))
