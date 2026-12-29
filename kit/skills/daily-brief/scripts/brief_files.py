"""보고 창(.html)과 보고 글(.md)의 파일 이름에 지은 날과 시각을 넣고 되읽어, 폴더에서 남은 보고들을 지은 차례로 고르고 카드의 「자료」 이름을 그 파일의 온 자리로 바꾼다. 이름의 원본은 `brief_const.FILE_NAME` 이다. 파일은 열지
않는다."""

from __future__ import annotations

import datetime as dt
import pathlib
import re

from brief_const import FILE_NAME, MAT_ID, MAT_SHEET, MAT_SHELF

WINDOW_SUFFIX = pathlib.PurePath(FILE_NAME).suffix   # 보고 창 — 「.html」
TEXT_SUFFIX = ".md"                                  # 창 곁에 같은 이름으로 남는 보고 글
BRIEF_PREFIX = FILE_NAME.partition("{")[0]           # 「brief-」 — 폴더에서 보고 글을 고를 때 먼저 거른다
MATERIAL = re.compile(rf"(자료:? )({MAT_ID})(?![\w-])")   # 카드의 칸(「자료 <이름>」)과 넘길 값(「자료: <이름>」)


def made_of(name: str) -> dt.datetime | None:
    """보고 창(.html) · 보고 글(.md)의 이름에서 지은 때 — 이 PC 의 시각(`FILE_NAME` 이 그렇게 짓는다). 꼴이 아니면 None."""
    shape = FILE_NAME.replace("{:", "").replace("}", "").removesuffix(WINDOW_SUFFIX)
    for suffix in (WINDOW_SUFFIX, TEXT_SUFFIX):
        try:
            return dt.datetime.strptime(name, shape + suffix)
        except ValueError:
            continue
    return None


def text_name(made: dt.datetime) -> str:
    """그때 지은 보고 글의 파일 이름."""
    return pathlib.PurePath(FILE_NAME.format(made)).with_suffix(TEXT_SUFFIX).name


def with_materials(folder: pathlib.Path, text: str) -> str:
    """글에 선 자료 묶음의 이름을 그 자료 한 장의 온 자리로 — 대화와 맡은 실행에 넘기기 바로 앞에 부른다. 보고 글과 창에는 이름만 선다."""
    return MATERIAL.sub(lambda m: f"{m[1]}{(folder.resolve() / MAT_SHELF / m[2] / MAT_SHEET).as_posix()}", text)


def is_window(name: str) -> bool:
    """파일 이름이 보고 창의 이름(`FILE_NAME` 꼴 · .html)인가 — 누른 창 · 열린 탭 · 창의 보고 글을 찾는 자리가 이 한 자로 가른다."""
    return name.endswith(WINDOW_SUFFIX) and made_of(name) is not None


def kept_briefs(folder: pathlib.Path) -> list[pathlib.Path]:
    """폴더에 남은 보고 글 — 이름이 `FILE_NAME` 꼴(.md)인 것만, 이름 차례(곧 지은 때의 차례)로. 폴더가 없으면 빈 것."""
    return sorted((f for f in folder.glob(f"{BRIEF_PREFIX}*{TEXT_SUFFIX}") if made_of(f.name)), key=lambda f: f.name)
