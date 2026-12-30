"""메일의 첨부를 아는 주소에서 온 것만 받아 글까지 연다 — 먼저 챙겨 둔 것이 있으면 그것을 쓰고, 오래 걸리는 문서(문서함 · 감긴 것)는 부르는 쪽이 미뤘다가 하나씩 열 수 있으며, 못 연 까닭은 읽는 분의 말로도 낸다.
올라온 보고의 자료를 묶는 손(`material`)과 회의 한 장(스킬 meeting-brief)이 함께 쓴다.

    whys = refused(폴더, 보낸 분들)           # 분마다 첨부를 안 여는 까닭 — 아는 분이면 빈 글
    files = taken(폴더, 둘 자리, 메일 번호)     # 그 메일의 첨부 — 까닭이 빈 글인 메일만 부른다
    file = opened(둘 자리, 이름, 열쇠)         # 미뤄 둔 것 하나를 연다
"""

from __future__ import annotations

import pathlib
import re
from dataclasses import dataclass, replace

import opened as OP
import senders as SD
from company import APP_SAID
from gathered import opened_ahead
from office_text import CannotRead
from secretary_base import decode

PLAIN = (".md", ".txt", ".csv")                   # 원본이 곧 글인 꼴
KEPT_HEAD = re.compile(r"\A\[.*\n문서 열쇠 .*\n---\n")   # 문서함 손이 남긴 글의 머리 — 열쇠와 이 PC 의 자리라 문서의 글이 아니다
CLOSED = "열지 못했습니다"


@dataclass
class File(OP.Doc):
    """첨부 하나 — `Doc` 의 칸에, 문서함 열쇠와 메일이 붙인 이름(파일로 남긴 이름이 다를 수 있다) · 묶음을 지은 뒤에 열었으면 그때 · 오래 걸려 아직 안 열었나(못 연 것이 아니다)."""
    key: str = ""
    waits: bool = False
    raw: str = ""
    opened: str = ""


def refused(folder: pathlib.Path, senders: list[str]) -> list[str]:
    """보낸 분마다 첨부를 안 여는 까닭 — 아는 분이면 빈 글이다. 여럿을 한 번에 가른다."""
    judged = SD.judge(folder, senders) if senders else {}
    return ["" if SD.known(how := SD.how_of(judged, x)) else SD.SHUT[how] for x in senders]


def taken(folder: pathlib.Path, place: pathlib.Path, unid: str, *, ecm: bool = True, later: bool = False) -> list[File]:
    """메일 한 통의 첨부 전부를 `place` 에 — 먼저 챙겨 둔 것이 다 열렸으면 그것을 옮겨 오고, 아니면 받는다. `ecm` 이 거짓이면 문서함 것은 안 열고 까닭만, `later` 면
    오래 걸리는 것은 안 열고 `waits` 로 둔다. 메일 손이 못 받으면 `cli.Stop` 이다."""
    if ahead := opened_ahead(folder, place, unid, ecm):
        return [File(**vars(d)) for d in ahead]
    paths, keys = OP.received(place, unid)
    return [replace(received(place, p, later), raw=raw) for p, raw in paths.items()] + [
        File(n, why=OP.ECM_SHUT) if not ecm else File(n, key=k, waits=True) if later else opened(place, n, k) for n, k in keys]


def received(place: pathlib.Path, path: pathlib.Path, later: bool) -> File:
    """받아 둔 파일 하나 — 바로 안 풀리면 연다(`later` 면 둔다)."""
    if doc := OP.quick(place, path):
        return File(**vars(doc))
    original = path.relative_to(place).as_posix()
    return File(path.name, original=original, waits=True) if later else opened(place, path.name, original=original)


def opened(place: pathlib.Path, name: str, key: str = "", original: str = "") -> File:
    """오래 걸리는 문서 하나를 연다 — 문서함 문서는 열쇠로, 감긴 파일은 받아 둔 원본에서. 못 열면 까닭이 든다."""
    try:
        return File(name, OP.slow(place, name, key), original, key=key)
    except (CannotRead, OSError) as exc:
        return File(name, original=original, why=str(exc), key=key)


def text_of(place: pathlib.Path, file: File) -> str | None:
    """연 첨부의 글 — 그림 · PDF 는 원본을 눈으로 읽을 것이라 None 이다."""
    path = place / file.text
    return KEPT_HEAD.sub("", decode(path.read_bytes())) if path.suffix.lower() in PLAIN else None


def for_reader(why: str) -> str:
    """못 연 까닭을 읽는 분의 말로 — 그분이 아시거나 하실 수 있는 까닭(모르는 주소 · 여는 앱이 없음)만 그대로 서고, 손이 낸 말은 걷는다."""
    return why if why in SD.SHUT.values() or why.startswith(APP_SAID.split("{")[0]) else CLOSED
