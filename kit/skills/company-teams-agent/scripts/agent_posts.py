"""방에 선 글을 모델이 읽을 꼴로 짓는다 — 채팅 모드와 업무 모드가 함께 쓴다. 글자만 옮기면 모델은 그림 · 파일 · 옮겨 온 글이 함께 왔다는 것도, 글이 잘렸다는 것도 모른다. 파일도 망도 안 연다.

부르는 꼴::

    parts = beside(m, files, pictures=lines) # 친 말 말고 함께 온 것(옮겨 온 글 · 그림 · 파일)의 줄들. ``files`` 는 파일을 대는 틀 — ``{names}`` · ``{conv}`` · ``{id}``,
                                             # ``pictures`` 는 그림 자리에 적을 줄들(``agent_pictures``) — 안 주면 그림을 안 건네는 글이라 못 본다고 적는다
    text = whole(m, files)                   # 글 하나를 통째로 — 줄바꿈까지. 아무것도 못 읽는 글이면 ""
    lines, first = rows(among, 1500, 8000)   # 글마다 한 줄(언제 · 누가 · 무엇에 답장했나 · 글), 새 글부터 합이 ``total`` 에 드는 만큼과 그 가운데 처음 것 — 없으면 None
"""

from __future__ import annotations

from collections.abc import Callable

import teams_cache as T
import teams_rooms as R
from agent_marks import ORIGINAL_CHARS

BOXED = "[옮겨 온 글]\n{text}\n[옮겨 온 글 끝]"
PICTURED = "[그림 — 볼 수 없다]"
NAMES = "[붙은 파일: {names}]"
UNREAD = "(그림이나 파일뿐이라 읽지 못한 글)"
REPLIES = "「{preview}」에 답장: "
PREVIEW_CHARS = 60
EARLIER = "[이 방에서 앞서 오간 글]\n{lines}\n[글 끝]"      # ``rows`` 의 줄들을 두르는 틀


def cut(text: str, most: int) -> str:
    return text if len(text) <= most else f"{text[:most].rstrip()} …(뒤 {len(text) - most}자 줄임)"


def beside(m: T.Message, files: str = NAMES, most: int = ORIGINAL_CHARS, pictures: list[str] | None = None) -> list[str]:
    return [*([BOXED.format(text=cut(m.boxed, most))] if m.boxed else []),
            *(pictures if pictures is not None else [PICTURED] if m.pictured else []),
            *([files.format(names=" · ".join(name for name, _ in m.files), conv=m.conv, id=m.id)] if m.files else [])]


def whole(m: T.Message, files: str = NAMES, pictures: list[str] | None = None) -> str:
    return "\n".join(filter(None, (cut(m.words, ORIGINAL_CHARS), *beside(m, files, pictures=pictures))))


def row(m: T.Message, who: str, most: int, files: str = NAMES) -> str:
    """글 하나는 한 줄이다 — 줄을 바꿔 적은 글이 남의 줄로 읽히지 않게."""
    said = " ".join(" ".join(filter(None, (cut(m.words, most), *beside(m, files, most)))).split())
    preview = " ".join(m.preview.split())
    return f"({R.stamp(m.at)} {who}) {REPLIES.format(preview=cut(preview, PREVIEW_CHARS)) if preview else ''}{said or UNREAD}"


def rows(among: list[T.Message], most: int, total: int, who: Callable[[T.Message], str] = lambda m: m.sender, files: str = NAMES) -> tuple[str, T.Message | None]:
    lines, first, left = [], None, total
    for x in reversed(among):
        line = row(x, who(x), most, files)
        if (left := left - len(line)) < 0:
            break
        lines, first = [line, *lines], x
    return "\n".join(lines), first
