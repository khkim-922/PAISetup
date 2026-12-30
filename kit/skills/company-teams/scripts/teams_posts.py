"""방에 선 글 하나를 모델이 읽을 한 줄로 짓는다. 글자만 옮기면 모델은 그림 · 파일 · 옮겨 온 글이 함께 왔다는 것도, 글이 잘렸다는 것도 모른다. 파일도 망도 안 연다.

부르는 꼴::

    line = row(m, who, most)      # 언제 · 누가 · 그리고 told
    text = told(m)                # 무엇에 답장했나 · 글 · 함께 온 것 — ``most`` 를 주면 글마다 그 글자 수까지
"""

from __future__ import annotations

import teams_cache as T
import teams_rooms as R

BOXED = "[옮겨 온 글]\n{text}\n[옮겨 온 글 끝]"
PICTURED = "[그림 — 볼 수 없다]"
NAMES = "[붙은 파일: {names}]"
UNREAD = "(그림이나 파일뿐이라 읽지 못한 글)"
REPLIES = "「{preview}」에 답장: "
PREVIEW_CHARS = 60


def cut(text: str, most: int | None) -> str:
    return text if most is None or len(text) <= most else f"{text[:most].rstrip()} …(뒤 {len(text) - most}자 줄임)"


def _beside(m: T.Message, most: int | None) -> list[str]:
    """친 말 말고 함께 온 것의 줄들."""
    return [*([BOXED.format(text=cut(m.boxed, most))] if m.boxed else []), *([PICTURED] if m.pictured else []),
            *([NAMES.format(names=" · ".join(name for name, _ in m.files))] if m.files else [])]


def told(m: T.Message, most: int | None = None) -> str:
    """글 하나는 한 줄이다 — 줄을 바꿔 적은 글이 남의 줄로 읽히지 않게."""
    said = " ".join(" ".join(filter(None, (cut(m.words, most), *_beside(m, most)))).split())
    preview = " ".join(m.preview.split())
    return f"{REPLIES.format(preview=cut(preview, PREVIEW_CHARS)) if preview else ''}{said or UNREAD}"


def row(m: T.Message, who: str, most: int) -> str:
    return f"({R.stamp(m.at)} {who}) {told(m, most)}"
