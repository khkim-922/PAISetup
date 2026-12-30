"""사람의 화면에 Teams 창을 띄운다 — 회의의 참가 화면을 데스크톱 Teams 앱에 여는 주소가 여기 한 자리에서 정해진다.

``join_uri(참가 링크)`` 는 앱이 받는 주소(``msteams:``)를 낸다 — https 링크를 그대로 열면 사람의 Edge 에 탭이 선다. ``open_uri`` 는 등록된 처리기에 주소를
넘긴다. 시험장이 환경값 ``TEAMS_LINK_SINK`` 를 채웠으면 열지 않고 그 파일에 한 줄(``at`` · ``argv``) 적는다 — 부른 쪽은 같은 답을 받는다.
"""

from __future__ import annotations

import json
import os
import pathlib
import re
from datetime import datetime
from urllib.parse import unquote

SINK_ENV = "TEAMS_LINK_SINK"
JOIN = re.compile(r"/(?:l/meetup-join|meet)/[^\s\"'<>]+")      # 참가 링크의 두 꼴 — 긴 것과 짧은 것


def join_uri(link: str) -> str:
    """참가 링크 → 앱의 주소. 메일이 감싼 링크는 벗긴다. 참가 링크가 아니면 빈 글자다."""
    while not (hit := JOIN.search(link)) and (bare := unquote(link)) != link:
        link = bare
    return f"msteams:{hit[0]}" if hit else ""


def open_uri(uri: str) -> None:
    """못 열면 ``OSError``."""
    sink = os.environ.get(SINK_ENV, "").strip()
    if not sink:
        os.startfile(uri)
        return
    path = pathlib.Path(sink)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as f:
        f.write(json.dumps({"at": datetime.now().astimezone().isoformat(timespec="seconds"), "argv": [uri]}, ensure_ascii=False) + "\n")
