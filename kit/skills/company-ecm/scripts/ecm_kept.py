"""한 번 뽑은 글자 · 쪽 그림 · 평문을 이 PC 에 문서 열쇠마다 한 장으로 남기고, 같은 것을 다시 물으면 그 장을 내준다.

남긴 장은 지우지 않는다 — 치우는 것은 사람이다. 고른 쪽 · 시트가 다르면 다른 장이다(``picked_suffix``). 남긴 글도 낼 때는 등급 문을 지난다(그 문은 ``ecm_read`` 가 세운다)."""

from __future__ import annotations

import hashlib
import pathlib
import re
import time
from dataclasses import dataclass

from ecm_base import (KEPT_FORMAT_WORD, KEPT_SOURCE_WORD, KEPT_WHEN_WORD, OBJECT_ID, OUTLINE_HEAD, READER_APPS, READER_SUFFIXES, TEXT_EXT,
    TEXT_FORMAT, TEXT_SPLIT)
from kept_papers import text_dir


SHOTS_DIR_SUFFIX = ".pages"      # 판독한 쪽 그림을 고른 글자 장 곁에 둘 폴더의 꼬리 — 「<장 이름>.pages」

PICKED_WORD = ".picked"   # 고른 읽기(--sheets · --slides)가 남기는 장의 꼬리 — 뒤에 고름 지문(``picked_suffix``)이 붙어 고름마다 한 장이다
NO_SUMMARY = "[읽음]"      # 읽는 손의 한 줄이 없을 때 그 자리에 세우는 말
PICK_PRINT_CHARS = 8      # 고른 읽기(시트 · 쪽)로 남긴 파일 이름 끝에 붙는 지문의 글자 수 — 읽는 손에 넘길 고름 인자(SHA-256)의 앞 몇 자


@dataclass(frozen=True)
class Kept:
    """남긴 글자 장 하나를 한 번 읽어 푼 것 — 쓰는 쪽은 ``keep_text``, 푸는 쪽은 ``read_kept_file``."""
    path: pathlib.Path
    head: str
    text: str
    received: pathlib.Path | None   # 머리가 가리키는 받은 파일의 자리 — 머리에 없으면 None

    @property
    def fresh_format(self) -> bool:
        """지금 읽는 손의 꼴로 남긴 장인가 — 머리 끝에 꼴의 판(``TEXT_FORMAT``)이 선다."""
        return self.head.rstrip().endswith(KEPT_FORMAT_WORD.format(TEXT_FORMAT))


def newest_kept(pattern: str) -> pathlib.Path | None:
    """``text_dir()`` 에서 그 무늬의 남긴 장 가운데 가장 새로 쓴 것 — 문서 이름이 바뀌면 같은 열쇠의 장이 새 이름으로 하나 더 선다."""
    return max(text_dir().glob(pattern), key=lambda p: (p.stat().st_mtime_ns, p.name), default=None)


def kept_text(object_id: str) -> Kept | None:
    """그 문서 열쇠로 남겨 둔 온 판 글자 — 한 번 찾아 한 번 읽는다. 없으면 None. 판이 오르면 열쇠가 바뀌므로 열쇠가 같으면 같은 판의
    글자다. 읽는 손이 받는 꼴(``READER_SUFFIXES``)의 글이 지금 읽는 손의 꼴이 아니면(``stale_reader_text``) 없는 셈이다 — 다시 받아 새
    판으로 덮는다."""
    if not OBJECT_ID.match(object_id):
        return None
    found = newest_kept(f"*-{object_id.lower()}{TEXT_EXT}")
    if found is None:
        return None
    kept = read_kept_file(found)
    if kept.received is not None and kept.received.suffix.lower() in READER_SUFFIXES and stale_reader_text(kept):
        return None
    return kept


def picked_suffix(picks: tuple[str, ...]) -> str:
    """고른 읽기가 남기는 장의 꼬리 — ``PICKED_WORD`` 와 고름 인자의 지문. 같은 고름은 같은 장이라 다음 부름이 그 장으로 답하고, 다른 고름은
    서로 안 덮는다. 열쇠에 고름 인자를 빠짐없이 넣는다 — 빠진 고름은 다른 시트의 글을 조용히 낸다."""
    print_ = hashlib.sha256("\x1f".join(picks).encode("utf-8")).hexdigest()[:PICK_PRINT_CHARS]
    return f"{PICKED_WORD}.{print_}"


def kept_picked(object_id: str, picks: tuple[str, ...]) -> Kept | None:
    """그 문서 열쇠 · 고름으로 남겨 둔 고른 글자 — 없거나 지금 꼴의 판이 아니면 None. 판이 오르면 열쇠가 바뀌므로 열쇠와 고름이 같으면 같은 글이다."""
    if not OBJECT_ID.match(object_id) or not picks:
        return None
    found = newest_kept(f"*-{object_id.lower()}{picked_suffix(picks)}{TEXT_EXT}")
    if found is None:
        return None
    kept = read_kept_file(found)
    return kept if kept.fresh_format else None   # 다른 꼴의 손이 남긴 장은 다시 받는다


def stale_reader_text(kept: Kept) -> bool:
    """받는 꼴의 남긴 글이 지금 읽는 손의 꼴이 아닌가 — 목차(``OUTLINE_HEAD``)가 없거나 머리 끝이 꼴의 판(``KEPT_FORMAT_WORD`` ·
    ``TEXT_FORMAT``)이 아니면 낡았다 — 다른 꼴의 손이 남긴 글이라 목차 · 표 목록을 믿지 못한다."""
    return not kept.text.lstrip("\ufeff").startswith(OUTLINE_HEAD) or not kept.fresh_format


def keep_text(text: str, summary: str, source: pathlib.Path, object_id: str, *, suffix: str = "") -> pathlib.Path:
    """뽑은 글자를 ``text_dir()`` 에 남기고 그 경로를 낸다 — 이름은 받은 파일의 이름과 문서 열쇠, 머리는 읽는 손의 한 줄과
    열쇠 · 받은 파일의 자리 · 뽑은 때다. 같은 열쇠를 다시 받으면(``--fresh``) 같은 이름이라 그 장을 덮어쓴다 — 그 사이 문서 이름이 바뀌었으면 새 장이
    곁에 서고 찾는 쪽이 새것을 고른다(``newest_kept``). ``suffix`` 는 열쇠 뒤
    꼬리(고른 읽기의 ``PICKED_WORD``) — 꼬리가 붙은 장은 ``kept_text`` 가 안 찾아 온 판의 남긴 글자와 안 섞인다."""
    folder = text_dir()
    folder.mkdir(parents=True, exist_ok=True)
    key = object_id.lower()
    name = re.sub(r"[^\w.\-]+", "_", source.stem)[:80].strip("_") or "document"
    path = folder / f"{name}-{key}{suffix}{TEXT_EXT}"
    head = (f"{summary}\n문서 열쇠 {key}{KEPT_SOURCE_WORD}{source}{KEPT_WHEN_WORD}{time.strftime('%Y-%m-%d %H:%M')}"
            f"{KEPT_FORMAT_WORD.format(TEXT_FORMAT)}")
    path.write_text(head + TEXT_SPLIT + text, encoding="utf-8")
    return path


def read_kept_file(path: pathlib.Path) -> Kept:
    """남긴 글자 파일 하나를 한 번 읽어 ``Kept`` 로 푼다 — 쓰는 쪽(``keep_text``)과 같은 낱말(``TEXT_SPLIT`` · ``KEPT_SOURCE_WORD`` ·
    ``KEPT_WHEN_WORD``)로 읽는다. 가르는 줄이 없는 파일은 통째로 글자다."""
    head, split, text = path.read_text(encoding="utf-8").partition(TEXT_SPLIT)
    if not split:
        head, text = NO_SUMMARY, head
    _, _, rest = head.partition(KEPT_SOURCE_WORD)
    return Kept(path, head, text, pathlib.Path(rest.partition(KEPT_WHEN_WORD)[0]) if rest else None)


def keep_shots(shots: dict, text_path: pathlib.Path) -> pathlib.Path:
    """판독한 쪽 그림(이름 → 바이트)을 남긴 고른 글자 장 곁의 폴더(``SHOTS_DIR_SUFFIX``)에 쓰고 그 폴더를 낸다 — 같은 문서의 다음 판독이 같은
    이름의 쪽을 덮는다."""
    folder = text_path.with_name(text_path.stem + SHOTS_DIR_SUFFIX)
    folder.mkdir(parents=True, exist_ok=True)
    for name, body in shots.items():
        (folder / name).write_bytes(body)
    return folder


def keep_plain(plain: dict, text_path: pathlib.Path) -> list[pathlib.Path]:
    """읽는 손이 놓은 평문 파일(꼬리 → 바이트)을 남긴 글자 장 곁에 「<장 이름><꼬리>」로 쓰고 그 경로들을 낸다 — 같은 문서의 다음 읽기가
    덮는다."""
    paths = []
    for suffix, body in plain.items():
        path = text_path.with_name(text_path.stem + suffix)
        path.write_bytes(body)
        paths.append(path)
    return paths


PLAIN_KEPT_WORD = "평문 파일을 남겼다: {path} — 셈 · 수식 · 메모 · 숨김은 스킬 report-plan 0 절이 꼴마다 고르는 형식 안내로 이 파일을 읽는다"
# 엑셀을 읽었는데 곁 평문이 안 온 판(칸 한도에 잘린 시트)의 다음 걸음 — 머리 줄은 읽는 손의 깃발(-Range · -Plain)로 말하니 이 손의 깃발로 댄다
PLAIN_MISSING_WORD = ("평문 .xlsx 는 안 남았다 — 칸 한도에 잘린 시트(머리 줄의 「다 못 읽은 시트」)가 있으면 셈할 시트를 read {object_id} "
                      "--sheets \"<시트>\" --max-cells 0 으로 다시 읽어 곁에 평문을 남긴다. 시트 안 한 자리는 --range 다. 머리 줄의 -Range · -Plain 은 "
                      "읽는 손의 깃발이라 이 손은 안 받는다")
SHOTS_KEPT_WORD = "판독한 쪽 그림을 남겼다: {path} — 아래 판독 글의 「(쪽 그림 이름)」 이 이 폴더의 파일이다. 수치 · 고유명사 · 표는 그림과 대조한다"


def plain_kept_words(paths: list[pathlib.Path], received: pathlib.Path | None = None, object_id: str = "") -> str:
    """남긴 평문 파일을 이르는 줄(머리 뒤에 붙인다). 하나도 없는데 받은 파일(``received``)이 엑셀이고 열쇠가 있으면 다시 읽는 줄
    (``PLAIN_MISSING_WORD``) — 읽는 손은 엑셀의 읽을 글 곁에 평문을 놓고 칸 한도에 잘린 판만 안 놓는다. 그 밖은 빈 글."""
    if paths:
        return "".join("\n" + PLAIN_KEPT_WORD.format(path=p) for p in paths)
    if received is not None and object_id and READER_APPS.get(received.suffix.lower()) == "Excel":
        return "\n" + PLAIN_MISSING_WORD.format(object_id=object_id)
    return ""
