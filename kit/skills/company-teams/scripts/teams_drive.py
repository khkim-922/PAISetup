"""내 OneDrive 와 내가 열 수 있는 팀 사이트 · 다른 분 OneDrive 의 파일을 찾고 받고, 내 OneDrive 에 새 파일이나 다음 판을 올린다 — 붙은 줄(``teams_graph.Line``) 위에서 돈다.

부르는 꼴::

    got, items, more = find(line, "9월 물량표", 0)     # 이름과 본문에 그 말이 든 파일 — ``Item`` 의 목록과, 뒤가 더 있나
    got, item = look(line, item.file)                  # 파일 하나의 지금 — 폴더면 ``folder`` 가 참
    got, item = seat(line, "보고/주간", "표.xlsx")      # 내 OneDrive 의 그 자리에 선 것 — 비었으면 None
    got = receive(line, item.file, to)                 # 내 PC 의 파일로
    got, item = add(line, path, "보고/주간", "표.xlsx") · replace(line, path, item.file)
    got, drive = my_drive(line)                        # 내 OneDrive 의 열쇠 — ``item.drive`` 와 견준다

``got`` 은 ``Outcome`` 이고 ``sent`` 가 됐다는 뜻이다. 파일은 「드라이브/항목」 열쇠(``file``)로만 가리킨다. 무엇에 올려도 되나는 부르는 쪽이 가른다.
"""

from __future__ import annotations

import pathlib
import urllib.parse
from datetime import datetime
from typing import NamedTuple

from teams_files import saved
from teams_graph import Line, Outcome

PAGE = 25                    # 한 번에 받는 찾은 파일의 수
FIELDS = "?$select=id,name,size,webUrl,eTag,lastModifiedDateTime,lastModifiedBy,parentReference,folder"
SENT = "sent"


class Item(NamedTuple):
    file: str                # 「드라이브/항목」
    name: str
    link: str
    at: str                  # 마지막으로 고친 때
    who: str                 # 마지막으로 고친 분
    size: int | None         # 찾은 답에는 없을 수 있다
    version: str             # 고쳐지면 달라지는 표
    folder: bool

    @property
    def drive(self) -> str:
        return self.file.partition("/")[0]


def find(line: Line, words: str, start: int) -> tuple[Outcome, list[Item], bool]:
    got = line.ask("POST", "search/query", {"requests": [{"entityTypes": ["driveItem"], "query": {"queryString": words}, "from": start, "size": PAGE}]})
    boxes = [box for answer in got.body.get("value", []) for box in answer.get("hitsContainers", [])]
    items = [_item({"id": hit.get("hitId", ""), **hit.get("resource", {})}) for box in boxes for hit in box.get("hits", [])]
    return got, items, any(box.get("moreResultsAvailable") for box in boxes)


def look(line: Line, file: str) -> tuple[Outcome, Item]:
    got = line.ask("GET", _path(file) + FIELDS)
    return got, _item(got.body)


def seat(line: Line, folder: str, name: str = "") -> tuple[Outcome, Item | None]:
    """``name`` 이 없으면 그 폴더 자체다."""
    got = line.ask("GET", f"{_mine(folder, name)}{FIELDS}")
    if got.status == 404:
        return got._replace(state=SENT), None
    return got, _item(got.body)


def receive(line: Line, file: str, to: pathlib.Path) -> Outcome:
    return saved(line, f"{_path(file)}/content", to)


def add(line: Line, path: pathlib.Path, folder: str, name: str) -> tuple[Outcome, Item]:
    """그 자리가 그 사이 찼으면 서버가 거절한다 — 덮지 않는다."""
    got = line.ask("PUT", f"{_mine(folder, name)}/content?@microsoft.graph.conflictBehavior=fail", send=str(path))
    return got, _item(got.body)


def replace(line: Line, path: pathlib.Path, file: str) -> tuple[Outcome, Item]:
    got = line.ask("PUT", f"{_path(file)}/content", send=str(path))
    return got, _item(got.body)


def my_drive(line: Line) -> tuple[Outcome, str]:
    got = line.ask("GET", "me/drive?$select=id")
    return got, got.body.get("id", "")


def _path(file: str) -> str:
    drive, _, item = file.partition("/")
    return f"drives/{_quoted(drive)}/items/{_quoted(item)}"


def _mine(*parts: str) -> str:
    """내 OneDrive 의 그 자리 — 맨 위 폴더는 자리로 못 가리키고 따로 부른다."""
    inside = "/".join(_quoted(x) for part in parts for x in part.replace("\\", "/").split("/") if x)
    return f"me/drive/root:/{inside}:" if inside else "me/drive/root"


def _quoted(text: str) -> str:
    return urllib.parse.quote(text, safe="")


def _item(said: dict) -> Item:
    by, at = ((said.get("lastModifiedBy") or {}).get("user") or {}).get("displayName", ""), said.get("lastModifiedDateTime", "")
    return Item(f"{(said.get('parentReference') or {}).get('driveId', '')}/{said.get('id', '')}", said.get("name", ""), said.get("webUrl", ""),
                datetime.fromisoformat(at).astimezone().strftime("%Y-%m-%d %H:%M") if at else "", by, said.get("size"), said.get("eTag", ""), "folder" in said)
