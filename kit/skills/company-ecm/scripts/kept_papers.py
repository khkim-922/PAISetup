"""한 번 읽은 문서함 문서의 글이 이 PC 어디에 남나를 정하고, 남은 글을 문서 열쇠로 내준다. 원본만 고친다 — 게이트(`regen`)가 mailbox-scan 에 바이트째 베낀다: 남기는 것은 문서함 읽기(`ecm_kept.keep_text`), 찾기에
함께 견주는 것은 메일함 스캔이다. 표준 라이브러리와 곁의 `data_root` 밖은 안 싣는다. ⚠ 이 글은 등급 문을 안 지난다 —
견주기만 하고 모델에 내지 않는다. 읽을 것은 `ecm.py read` 가 등급을 다시 묻고 낸다.

    text_dir()        # 남긴 글의 자리
    texts(keys)       # {문서 열쇠: 글} — 남아 있는 것만. 시트 · 쪽을 골라 읽어 여러 장이면 이어서 낸다
"""

from __future__ import annotations

import os
import pathlib
import re
from collections.abc import Collection

from data_root import data_home

TEXT_DIR = "~/.company-ecm-text"       # 남긴 글의 자리 — 홈 아래(저장소 밖 · 임시 폴더 정리에 안 걸린다)
TEXT_DIR_ENV = "ECM_TEXT_DIR"
DATA_ROOT_DIR = "company-ecm"          # 데이터 뿌리(설치기가 심는다) 아래의 자리 이름
KEPT_NAME = re.compile(r"-([0-9a-f]{16})(?:\.picked\.[0-9a-f]+)?\.md\Z")   # 남긴 장의 이름 끝 — 문서 열쇠와, 골라 읽은 장의 꼬리
HEAD_END = "\n---\n"                   # 남긴 장의 머리(읽은 때 · 받은 자리)와 글을 가르는 줄


def text_dir() -> pathlib.Path:
    """남긴 글의 자리 — 환경변수 ``ECM_TEXT_DIR`` 이 이기고, 없으면 데이터 뿌리의 ``DATA_ROOT_DIR``, 뿌리도 없으면 ``TEXT_DIR``."""
    own = os.environ.get(TEXT_DIR_ENV, "").strip()
    return pathlib.Path(own).expanduser() if own else data_home(DATA_ROOT_DIR, pathlib.Path(TEXT_DIR).expanduser())


def texts(keys: Collection[str]) -> dict[str, str]:
    """`keys`(소문자 열쇠) 가운데 글이 남아 있는 문서마다 그 글 — 머리는 뗀다. 자리가 없으면 빈 것이다."""
    got: dict[str, str] = {}
    folder = text_dir()
    for path in sorted(folder.iterdir()) if keys and folder.is_dir() else ():
        if (named := KEPT_NAME.search(path.name)) and named[1] in keys:
            text = path.read_text(encoding="utf-8", errors="replace")
            got[named[1]] = f"{got.get(named[1], '')}\n{text.split(HEAD_END, 1)[-1]}".strip()
    return got
