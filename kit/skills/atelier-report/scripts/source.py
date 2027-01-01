"""보고의 원문 글 · 그 안의 그림 · 첨부를 이 PC 에서 읽어 서버가 받는 꼴로 바꾸고, 서버가 지은 판을 임시 폴더에 파일로 남긴다 — 파일이 없거나 그림으로 실을 수 없는 꼴이면 멈춘다.

- 원문 — 글 파일의 그림 줄 ``![캡션](경로)`` 이 이 PC 의 파일이면 그 자리에 박는다(경로는 원문 파일의 폴더에서 푼다 · 바깥 주소는
  글자 그대로). ``.html`` · ``.htm`` 은 갈아입히기라 통짜로 싣고, 추천은 옷을 걷은 짜임(``undressed``)을 본다
- 첨부 — 파일마다 원본 바이트를 서버의 ``files[]`` 한 칸으로 싣는다. 갈래(인라인 · 그림 …)는 서버가 매긴다. 잠긴(DRM) 문서만 원본 대신
  이 PC 에서 읽은 글과 그림을 싣는다(읽는 손은 부르는 쪽이 넘긴다 — ``locked.read``)
- 받은 판 — ``<임시 폴더>/OUT_ROOT/<문서>-v<N>.html`` · 장표 판은 곁에 ``.pdf``
"""

from __future__ import annotations

import base64
import mimetypes
import os
import pathlib
import re
import tempfile
from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime

from locked import is_locked
from stop import EXIT_CONFIG, Stop

OUT_ROOT = "atelier-report"        # 받은 HTML 의 자리 — 임시 폴더 아래
REDRESS_SUFFIXES = (".html", ".htm")  # 완성 HTML 원문 — 서버의 갈아입히기(`redress`)로 보낸다
# 원문 글의 그림 줄 — 표준 마크다운 그림 문법. 경로는 `(<…>)` 로 감싼 꼴이 먼저다(괄호 · 빈칸이 든 경로).
SOURCE_IMAGE = re.compile(r"!\[([^\]]*)\]\(\s*(?:<([^>]+)>|([^)]+?))\s*\)")
OUTSIDE_REF = re.compile(r"^(?:https?:|data:|cid:)", re.I)   # 이 PC 의 파일이 아닌 그림 줄 — 글자 그대로 둔다
# 박는 꼴 · 이름표 — atelier `app/assemble.py` 의 박힌 그림 계약의 손사본(SOURCES.md 「빌린 것」).
# ⚠ 이름표가 `EMBED_MIME` 꼴을 벗어나면 저쪽이 그림으로 못 접어 base64 가 글자로 봉투에 샌다 — 보내기 전에 여기서 막는다.
EMBED_TAG = '<img src="data:{mime};base64,{data}">'
EMBED_MIME = re.compile(r"image/[a-z.+-]+")
# 저쪽이 그림으로 실을 수 있는 바이트의 머리(WebP 는 `raster` 가 따로 본다) — 저쪽은 이름표가 아니라 속으로 가려, 이름만 그림인
# 파일(EMF · WMF · SVG)은 못 접힌다
RASTER_HEADS = (b"\x89PNG\r\n\x1a\n", b"\xff\xd8\xff", b"GIF87a", b"GIF89a", b"BM", b"II*\x00", b"MM\x00*")
_INVISIBLE = re.compile(r"<!--.*?-->|<(style|script)\b.*?</\1\s*>", re.S | re.I)
_BODY = re.compile(r"<body\b[^>]*>(.*)</body\s*>", re.S | re.I)
_OLD_DRESS = re.compile(r"""<link\b[^>]*>|\sstyle\s*=\s*(?:"[^"]*"|'[^']*')|\ssrc\s*=\s*(?:"data:[^"]*"|'data:[^']*')""", re.I)
MAIL_HAND = ("company-mail", "scripts", "mail.py")   # 형제 스킬 company-mail 의 손 — 스킬 홈에 이 스킬과 나란히 깔린다
SITE_ENV, OUTSIDE = "PAISETUP_SITE", "outside"     # 설치기가 잰 자리 값 — 회사 밖이면 회사 메일이 없다


@dataclass(frozen=True)
class Source:
    """렌더에 실을 원문 한 벌 — 렌더 글 · 추천이 볼 글 · 박은 그림 파일 이름들 · 갈아입히기인가."""

    text: str
    advise_on: str
    images: tuple[str, ...]
    redress: bool


def read_source(path_word: str) -> Source:
    """원문 파일을 읽어 `Source` 로 — 파일이 없거나 비었으면 `Stop`(설정). ``.html`` 이면 `html_source`, 아니면 그림 줄을 박는다."""
    path = pathlib.Path(path_word).expanduser()
    if not path.is_file():
        raise Stop(EXIT_CONFIG, f"원문 파일이 없다: {path}", "보고 글을 UTF-8 글 파일로 쓰고 그 경로를 준다")
    text = decoded(path).strip()
    if not text:
        raise Stop(EXIT_CONFIG, "원문이 비었다", "보고 글을 채운다")
    if path.suffix.lower() in REDRESS_SUFFIXES:
        return html_source(text)
    # 추천은 글만 보고 고른다 — 박은 판은 렌더에만 싣는다(추천 문은 그림을 안 접어 base64 가 글자로 간다)
    with_images, images = embed_images(text, path.parent)
    return Source(with_images, text, tuple(images), False)


def decoded(path: pathlib.Path) -> str:
    """글 파일의 글자 — UTF-8(BOM 이 있어도), 아니면 옛 한글 꼴(cp949). 메모장 · 옛 시스템이 내보낸 HTML 이 그 꼴이다. 둘 다 아니면 `Stop`(설정)."""
    raw = path.read_bytes()
    for code in ("utf-8-sig", "cp949"):
        try:
            return raw.decode(code)
        except UnicodeDecodeError:
            continue
    raise Stop(EXIT_CONFIG, f"원문을 글자로 못 읽었다(UTF-8 도 옛 한글 꼴도 아니다): {path}", "그 파일을 UTF-8 로 다시 저장해 그 경로를 준다")


def piece(path_word: str) -> str:
    """바꿀 글 한 조각을 든 파일의 글자 — 편집기가 붙인 끝 줄바꿈은 걷는다. 없는 파일이면 `Stop`(설정)."""
    path = pathlib.Path(path_word).expanduser()
    if not path.is_file():
        raise Stop(EXIT_CONFIG, f"바꿀 글을 든 파일이 없다: {path}", "옛 글과 새 글을 UTF-8 글 파일 하나씩에 쓰고 그 경로를 준다")
    return decoded(path).replace("\r\n", "\n").rstrip("\n")


def html_source(text: str) -> Source:
    """완성 HTML 한 판을 갈아입히기 원문으로 — 통짜로 싣고(벗기면 절 · 표 · 그림의 짜임을 모델이 못 본다), 추천은 옷을 걷은 짜임을 본다."""
    return Source(text, undressed(text), (), True)


def raster(raw: bytes) -> bool:
    """그 바이트가 아뜰리에가 그림으로 실을 수 있는 꼴인가 — 파일 머리로 가린다."""
    return raw.startswith(RASTER_HEADS) or (raw[:4] == b"RIFF" and raw[8:12] == b"WEBP")


def embed_images(source: str, base: pathlib.Path) -> tuple[str, list[str]]:
    """원문 글의 그림 줄을 제 줄의 박힌 그림 태그로 바꾼다(캡션은 아랫줄 글자) — (바꾼 글, 박은 파일 이름들).
    파일이 없거나 이름표를 못 얻거나 `raster` 가 아니면 `Stop`(설정 오류)."""
    names = []

    def embed(m):
        caption, ref = m.group(1).strip(), (m.group(2) or m.group(3)).strip()
        if OUTSIDE_REF.match(ref):
            return m.group(0)
        path = pathlib.Path(ref).expanduser()
        path = path if path.is_absolute() else base / path
        if not path.is_file():
            raise Stop(EXIT_CONFIG, f"원문이 가리킨 그림 파일이 없다: {path}",
                       "경로를 바로잡는다 — 원문 파일의 폴더에서 풀고, 괄호가 든 경로는 (<경로>) 로 감싼다")
        mime = (mimetypes.guess_type(path.name)[0] or "").lower()
        raw = path.read_bytes()
        if not EMBED_MIME.fullmatch(mime) or not raster(raw):
            raise Stop(EXIT_CONFIG, f"그림으로 실을 수 없는 파일이다: {path.name}",
                       "PNG 나 JPEG 로 바꿔 그 경로를 원문에 적는다")
        names.append(path.name)
        tag = EMBED_TAG.format(mime=mime, data=base64.b64encode(raw).decode("ascii"))
        return "\n\n" + tag + ("\n" + caption if caption else "") + "\n\n"

    return SOURCE_IMAGE.sub(embed, source), names


def undressed(source: str) -> str:
    """완성 HTML 의 본문에서 옛 옷(주석 · style · script · link · 인라인 style)과 박힌 그림 바이트를 걷은 것 — 옛 옷은 추천을 옛 디자인 쪽으로
    끌고, 구조 태그는 추천이 읽을 신호라 남긴다. 화면의 `redressAdviseSource` 와 같은 재료다."""
    body = _BODY.search(source)
    return _OLD_DRESS.sub("", _INVISIBLE.sub("", body.group(1) if body else source)).strip()


def attachments(paths: list[str], read_locked: Callable[[list[pathlib.Path]], list[dict]]) -> list[dict]:
    """첨부 파일들을 서버의 ``files[]`` 칸(name · type · data(base64) · bytes)으로 — 없는 파일이 있으면 `Stop`(설정).

    잠긴 문서의 칸은 ``read_locked`` 가 한 번에 읽어 온 글 · 그림이고 ``data`` 가 빈다. ``inspected`` 는 서버가 원본에서 다시 안 뽑게 하는 표다."""
    files, locked = [], {}
    for word in paths:
        path = pathlib.Path(word).expanduser()
        if not path.is_file():
            raise Stop(EXIT_CONFIG, f"첨부 파일이 없다: {path}", "경로를 바로잡아 다시 준다")
        raw = path.read_bytes()
        if is_locked(raw):
            locked[len(files)] = path
        files.append({"name": path.name, "type": mimetypes.guess_type(path.name)[0] or "application/octet-stream",
                      "data": base64.b64encode(raw).decode("ascii"), "bytes": len(raw)})
    if locked:
        for at, row in zip(locked, read_locked(list(locked.values())), strict=True):
            files[at] |= {"data": "", "text": row["text"], "figures": row["figures"], "inspected": True}
    return files


def keep_html(doc: str, version: int, raw: bytes, suffix: str = ".html") -> pathlib.Path:
    """판 바이트를 임시 폴더의 ``OUT_ROOT/<문서>-v<N><suffix>`` 로 쓰고 그 경로를 낸다 — 문서 이름의 파일 이름에 못 쓰는 글자는 「_」.
    장표 판의 PDF 도 같은 자리에 ``.pdf`` 로 앉는다. 그 자리의 HTML 이 받은 것과 다르면(사람이 손으로 고쳤다) 먼저 곁으로 옮긴다(`set_aside`)."""
    folder = pathlib.Path(tempfile.gettempdir()) / OUT_ROOT
    folder.mkdir(parents=True, exist_ok=True)
    safe = re.sub(r'[\\/:*?"<>|\s]+', "_", doc).strip("_") or "doc"
    path = folder / f"{safe}-v{version}{suffix}"
    if suffix == ".html":
        set_aside(path, raw)
    path.write_bytes(raw)
    return path


def set_aside(path: pathlib.Path, raw: bytes) -> None:
    """그 자리의 파일이 새로 쓸 바이트와 다르면 고친 때를 단 이름으로 곁에 옮기고 그 자리를 한 줄로 댄다 — 손으로 고친 것이 말없이 덮이지 않게."""
    if not path.is_file() or path.read_bytes() == raw:
        return
    aside = path.with_name(f"{path.stem}-앞의것-{datetime.fromtimestamp(path.stat().st_mtime):%m%d-%H%M%S}{path.suffix}")
    path.replace(aside)
    print(f"그 자리의 HTML 이 서버의 판과 달라 옮겨 두었다: {aside}", flush=True)


def outside() -> bool:
    """이 PC 가 회사 밖 자리인가 — 설치기가 심은 자리 값으로 가린다."""
    return os.environ.get(SITE_ENV, "").strip() == OUTSIDE


def mail_hand() -> pathlib.Path:
    """곁의 메일 손 스크립트 자리 — 이 스킬과 함께 깔린다. 불러 오지 않고 가리키기만 한다."""
    return pathlib.Path(__file__).resolve().parents[2].joinpath(*MAIL_HAND)
