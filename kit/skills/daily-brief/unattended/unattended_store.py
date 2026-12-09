"""사람 없는 실행의 JSON 파일 — 비서 넷이 함께 드는 파일 바탕(`store_base`)의 쓰기 · 읽기 위에 이 폴더가 기대는 일(띄운 기록 읽기 · 줄만 받기)을 얹는
한 자리. 바꿔 끼우는 몸은 바탕에 하나다 — 여기는 그 몸을 다시 짓지 않는다.

    data = read_json(path)          # 없으면 None · 있는데 못 읽으면 `Unreadable`(`broken` — 글이 꼴이 아니다)
    write_json(path, data)          # 다 쓴 뒤 바꿔 끼운다 — 못 쓰면 OSError
    rows = read_jsonl(path)         # 덧붙인 줄들 — 반쯤 써진 끝 줄 · 깨진 줄은 건너뛴다
"""

from __future__ import annotations

import pathlib
from typing import Any

from store_base import Unreadable, read_json, write_json  # noqa: F401 — 이 폴더가 `st.` 로 부른다
from store_base import read_jsonl as _read_jsonl


def read_jsonl(path: pathlib.Path) -> list[dict[str, Any]]:
    """덧붙인 줄 전부(옛것부터) — 빈 줄 · 반쯤 써진 끝 줄 · 깨진 줄은 건너뛴다. 파일이 없으면 빈 것, 있는데 못 읽으면 `Unreadable`."""
    return _read_jsonl(path)[0]
