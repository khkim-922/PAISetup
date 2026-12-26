"""보고에 걸린 분들을 회사 주소록이 어떻게 적나(`Folk`). 보고를 마무리하는 손(`unattended/faces.py`)이 물어 사용자 폴더에 적고(`write`), 창을 짓는 손이 읽는다(`read`). 주소록에 없는 분의 이름은 보고가
적은 그대로, 조직은 보고가 적은 회사 이름이나 메일 주소의 도메인이다 — 이름이나 서명에서 짐작하지 않는다.
"""

from __future__ import annotations

import pathlib
import re
from dataclasses import asdict, dataclass, field

import store as S

FILE = "daily-brief-people.json"
SINCE_PART = re.compile(r"^\d{1,2}/\d{1,2}(?:\([^)]*\))?(?:부터)?$|부터$")   # 사람 뒤 괄호의 「12/24부터」 — 조직이 아니다


@dataclass(frozen=True)
class Folk:
    """주소록의 한 분 — 이름 · 직책(없으면 직급) · 조직(우리 회사면 부서, 다른 회사면 회사)."""
    name: str
    title: str = ""
    org: str = ""


@dataclass(frozen=True)
class Known:
    """아는 분들 — 주소(소문자) → `Folk`, 내 주소, 사람을 안 댄 일의 메일마다 보낸 분(번호 → 주소 · 이름)."""
    people: dict[str, Folk] = field(default_factory=dict)
    me: str = ""
    wrote: dict[str, tuple[str, str]] = field(default_factory=dict)

    def of(self, address: str) -> Folk | None:
        """그 주소의 분 — 주소록에 없었으면 None."""
        return self.people.get(address.casefold())


def read(folder: pathlib.Path) -> Known:
    """적어 둔 분들 — 없거나 못 읽으면 빈 것(이름은 보고가 적은 그대로 선다)."""
    try:
        got = S.read_json(folder / FILE) or {}
        return Known({a: Folk(**p) for a, p in (got.get("people") or {}).items()}, got.get("me") or "",
                     {u: (a, n) for u, (a, n) in (got.get("wrote") or {}).items()})
    except (S.Unreadable, TypeError, AttributeError, ValueError):
        return Known()


def write(folder: pathlib.Path, known: Known) -> None:
    """아는 분들을 적는다."""
    rows = {"format": 1, "me": known.me, "people": {a: asdict(p) for a, p in sorted(known.people.items())}, "wrote": known.wrote}
    S.write_json(folder / FILE, rows)


def org_of(address: str, folk: Folk | None, note: str) -> str:
    """그분의 조직 — 주소록의 것, 없으면 보고가 이름 뒤 괄호에 적은 것, 그도 없으면 메일 주소의 도메인."""
    if folk and folk.org:
        return folk.org
    said = [x.strip() for x in note.split("·") if x.strip() and not SINCE_PART.search(x.strip())]
    return said[0] if said else address.rpartition("@")[2].casefold()
