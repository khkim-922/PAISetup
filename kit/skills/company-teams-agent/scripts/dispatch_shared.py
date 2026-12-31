"""보낸 방에 공유된 파일과 링크의 목록을 그 방의 에이전트가 읽을 자리에 적고, 에이전트가 고른 파일을 받아 그 자리를 건넨다.

부르는 꼴::

    listed(sheet)                      # 목록을 새로 적는다 — 방의 대화가 차례를 열 때마다
    at(sheet)                          # 그 목록의 자리
    opened(sheet, ids, by)             # 그 번호의 글에 붙은 파일을 받아 그 대화에 자리를 전한다 — ``by`` 는 누구의 말로 받나

⚠ 목록도 받기도 파견서의 방 하나만 본다 — 켠 사람의 다른 채팅은 번호를 대도 안 열린다.
"""

from __future__ import annotations

import pathlib

import dispatch_book as B
from dispatch_files import placed
from dispatch_place import GOT, LIST
from dispatch_scene import here
from dispatch_sheet import Sheet
from teams_rooms import stamp
from teams_shared import Shared, first, shared

HEAD = "「{room}」에 공유된 파일과 링크 — {since} 부터의 것이다. 그 앞에 공유된 것은 이 PC 에 없어 여기 안 섰다(Teams 의 그 방 「공유됨」 탭에는 있을 수 있다). 새것부터다."
KINDS = "「파일」은 번호로 받는다. 「문서함」은 열쇠를 스킬 company-ecm 에 준다 — 그 스킬이 없으면 여쭌다. 「링크」에는 문서가 아닌 주소도 섞여 있다."
NONE = "「{room}」의 글이 이 PC 에 아직 없어 목록을 못 지었다. 공유된 것이 없다는 뜻이 아니다."
NAMELESS = "(제목 없음)"
GOT_THEM = "받으라고 한 파일이다. 읽고 방에서 이어 답한다."
NOT_HERE = "- {id}: 이 방에 그 번호의 파일이 없다. 목록을 다시 본다"


def at(sheet: Sheet) -> pathlib.Path:
    return B.folder(sheet.boss or sheet.id) / GOT / LIST


def listed(sheet: Sheet) -> None:
    ms, path = here(sheet.conv), at(sheet)
    head = [HEAD.format(room=sheet.room, since=stamp(first(ms))), KINDS] if ms else [NONE.format(room=sheet.room)]
    path.parent.mkdir(parents=True, exist_ok=True)
    B.swap(path, "\n".join([*head, "", *map(_row, reversed(shared(ms)))]) + "\n")


def _row(x: Shared) -> str:
    return " | ".join(filter(None, (f"- {x.id}", stamp(x.at), x.who, x.kind, x.name or NAMELESS, x.link, f"열쇠 {x.key}" if x.key else "")))


def opened(sheet: Sheet, ids: tuple[int, ...], by: str) -> None:
    there = {m.id: m for m in here(sheet.conv) if m.files}
    lines = [line for id in ids for line in (placed(there[id], B.folder(sheet.id) / GOT)[0] if id in there else [NOT_HERE.format(id=id)])]
    B.told_to(sheet.id, "\n".join([GOT_THEM, *lines]), by)
