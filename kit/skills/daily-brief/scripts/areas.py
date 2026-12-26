"""업무 파일(work.md)이 가른 업무의 갈래를 읽는다(`read` → `Areas`) — 갈래의 이름들과, 일마다 어느 갈래인가. 보고의 줄은 그 일의 메일 번호로 제 갈래를 찾고(`of`), 업무 파일에 없는
일(결재 · 회의 · 약속)은 보고가 `업무:` 칸에 적은 이름이 갈래에 있을 때만 거기 든다. 갈래를 짓는 것은 스킬 mailbox-work 이고, 여기는 읽기만 한다.
"""

from __future__ import annotations

import pathlib
import re
from dataclasses import dataclass, field

import store as S
from brief_inline import UNID_HEX
from brief_sections import section_rows
from secretary_base import WORK_FILE, decode
from work_facts import AREA_ROW, AREA_TAG, AREAS, DATES, TASKS

FIELD = "업무"                                    # 보고의 카드가 제 갈래를 적는 칸


@dataclass(frozen=True)
class Areas:
    """업무의 갈래 — 이름들(업무 파일에 선 차례)과 메일 번호(큰 글자)마다의 갈래."""
    names: tuple[str, ...] = ()
    by_mail: dict[str, str] = field(default_factory=dict)

    def of(self, mails: list[str], written: str = "") -> str:
        """줄 하나의 갈래 — 그 줄을 연 메일부터 근거로 단 메일의 차례로, 없으면 적힌 이름. 어디에도 안 들면 빈 글."""
        found = next((self.by_mail[m.upper()] for m in mails if m.upper() in self.by_mail), "")
        return found or (written.strip() if written.strip() in self.names else "")


def read(folder: pathlib.Path) -> Areas:
    """업무 파일의 갈래들 — 파일이 없거나 못 읽거나 갈래를 아직 안 가른 파일이면 빈 것(목록이 머리 없이 선다)."""
    try:
        text = decode(S.read_bytes(folder / WORK_FILE) or b"")
    except S.Unreadable:
        return Areas()
    names = tuple(dict.fromkeys(m["name"].strip() for row in section_rows(text, AREAS) for m in [re.match(AREA_ROW, row)] if m))
    return Areas(names, {**tagged(section_rows(text, DATES), names), **tagged(section_rows(text, TASKS), names)})


def tagged(rows: list[str], names: tuple[str, ...]) -> dict[str, str]:
    """갈래를 단 줄의 메일 번호마다 그 갈래 — 일을 작은 제목(`###`)으로 세운 파일이면 제목에 단 갈래가 그 밑의 줄에 걸린다."""
    out: dict[str, str] = {}
    over = ""
    for row in rows:
        tag = re.search(AREA_TAG, row)
        own = tag["name"].strip() if tag and tag["name"].strip() in names else ""
        over = own if row.startswith("#") else over
        for unid in re.findall(UNID_HEX, row) if own or over else ():
            out.setdefault(unid.upper(), own or over)
    return out
