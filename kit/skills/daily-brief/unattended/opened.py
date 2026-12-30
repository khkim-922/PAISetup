"""메일의 첨부를 받아 읽을 글로 바꾼다 — 바로 풀리는 파일과 오래 걸리는 것(문서함 문서 · 감긴 문서)을 가르고, PDF · 그림 · 텍스트는 풀지 않고 원본을 그대로 읽게 하며, 오피스 문서를 푸는 것은 `office_text` 가 한다. 푼 글은 준 폴더의
`글/` 에, 받은 원본은 `원본/` 에 둔다. 보고를 짓기 앞서 챙기는 판(`ahead`)과 올라온 보고의 자료를 묶는 손(`material`)이 함께 쓴다."""

from __future__ import annotations

import hashlib
import pathlib
import re
from dataclasses import dataclass

import office_text as O
import store as S
from company import drm_text, ecm_text, mail_answer

ORIGINALS, TEXTS = "원본", "글"
AS_IS = (".pdf", ".png", ".jpg", ".jpeg", ".txt", ".md", ".csv")   # 글로 안 풀고 원본을 바로 열어 읽는 꼴
ECM_SHUT = "문서함 읽기가 꺼져 있다"
NAME_MOST = 80                                  # 푼 글의 파일 이름에 남기는 글자


@dataclass
class Doc:
    """푼 글 하나 — 사람이 부르는 이름 · 읽을 자리와 원본의 자리(준 폴더에서 본 길) · 못 풀었으면 까닭."""
    name: str
    text: str = ""
    original: str = ""
    why: str = ""


def received(place: pathlib.Path, unid: str) -> tuple[dict[pathlib.Path, str], list[tuple[str, str]]]:
    """메일의 첨부를 받는다 — (바로 붙은 파일마다 메일이 붙인 이름, 문서함 것의 (이름, 열쇠)들). 문서는 아직 안 연다. 파일은 이번에 남긴 자리만 읽는다 — 폴더에는 전에
    받은 같은 첨부가 다른 이름으로 남아 있을 수 있다."""
    here = place / ORIGINALS
    here.mkdir(parents=True, exist_ok=True)
    got = mail_answer(["attachment", unid, "--save", "all", "--out", str(here)])
    return dict(sorted({here / pathlib.PurePath(f["path"]).name: f["name"] for f in got["saved"]}.items())), [(k["name"], k["key"]) for k in got["keys"]]


def quick(place: pathlib.Path, path: pathlib.Path) -> Doc | None:
    """받은 파일 하나 — 여기서 풀리면 푼 것, 감겼거나 옛 꼴이면 None. PDF · 그림은 원본이 곧 읽을 자리다."""
    original = path.relative_to(place).as_posix()
    if path.suffix.lower() in AS_IS and not wrapped(path):
        return Doc(path.name, original, original)
    try:
        return Doc(path.name, write_text(place, path.name, O.read(path)), original)
    except (O.CannotRead, OSError):
        return None


def slow(place: pathlib.Path, name: str, key: str = "") -> str:
    """문서함 문서(`key`)나 받아 둔 감긴 문서를 풀어 적은 자리 — 못 열면 `CannotRead`(로그인이 없으면 `NoSession`)나 OSError."""
    text = ecm_text(key) if key else drm_text(place / ORIGINALS / name, place / TEXTS / f"{name}.drm")   # 확장자까지 — 이름이 같은 다른 꼴의 문서와 폴더를 안 나눈다
    return write_text(place, name, text, key)


def wrapped(path: pathlib.Path) -> bool:
    """PDF 가 감긴 문서인가 — 머리가 PDF 의 것이 아니다."""
    return path.suffix.lower() == ".pdf" and not path.read_bytes()[:1024].lstrip().startswith(b"%PDF")


def write_text(place: pathlib.Path, name: str, text: str, key: str = "") -> str:
    """글 한 장을 적는다 — 준 폴더에서 본 길을 낸다. 이름이 같은 문서함 문서(`key`)와 앞이 같은 긴 이름은 끝의 표지로 가른다 — 같은 자리에 쓰면 뒤 문서가 앞 문서를 덮는다."""
    plain = re.sub(r"[^0-9A-Za-z가-힣._-]+", "-", name).strip("-")
    apart = key or (name if len(plain) > NAME_MOST else "")
    mark = f"-{hashlib.sha256(apart.encode()).hexdigest()[:8]}" if apart else ""
    path = place / TEXTS / f"{plain[:NAME_MOST]}{mark}.md"
    path.parent.mkdir(parents=True, exist_ok=True)
    S.replace(path, text.encode("utf-8"))
    return path.relative_to(place).as_posix()
