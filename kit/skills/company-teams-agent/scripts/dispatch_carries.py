"""파견이 갖고 가는 회사 기능과 빼고 가는 기능을 이름으로 가른다 — 켠 사람이 보고 넣고 뺄 것을 고르는 두 줄의 재료다.

부르는 꼴::

    got = carries(sheet)            # Carries(has, lacks) — 사람이 아는 이름이다. 무엇이 어느 성격인지는 ``roles`` 가 댄다

「빼고 가는 것」 은 앱이 실제로 막는 것만 댄다 — 파일과 명령을 안 가린 파견은 고르지 않은 스킬도 스스로 열 수 있어 뺀 것이 없다. 기능의 이름은 회사 스킬이 제 머리말에 「회사」 다음으로 적은 성격 하나다. 실은 스킬에서 뽑으니 실제로 열리는 것과 어긋나지 않는다 — 고른 스킬이 기대는 것까지 든다.
"""

from __future__ import annotations

from typing import NamedTuple

import dispatch_terms as T
from dispatch_sheet import Sheet
from skill_kinds import chosen, table

COMPANY, PART = "회사", "{kind} 일부"
PLAIN = {"굴러가는 일": "일일 보고 · 회의록", "생산": "공장 생산 실적", "숫자": "SAP 숫자", "일정": "일정 · 회의실", "코드": "사내 앱 개발", "회사 문서": "문서함"}      # 성격의 이름만으로는 방 사람이 모를 것 — 없으면 성격 그대로 쓴다
PC, JOIN = "이 PC 의 파일과 명령", ", "


class Carries(NamedTuple):
    has: str
    lacks: str


def carries(sheet: Sheet) -> Carries:
    kinds = {name: told.kinds[1] for name, told in table().items() if told.kinds[:1] == (COMPANY,) and len(told.kinds) > 1}
    loaded = set(T.loaded(sheet))
    every = sorted(set(kinds.values()))
    held = {kind: [name in loaded for name, k in kinds.items() if k == kind] for kind in every}
    has = [_plain(kind) if all(on) else PART.format(kind=_plain(kind)) for kind, on in held.items() if any(on)]
    return Carries(JOIN.join([*has, *_beyond(sheet, kinds), *sheet.tools, *([] if sheet.fenced else [PC])]), JOIN.join(_plain(kind) for kind, on in held.items() if sheet.fenced and not any(on)))


def _plain(kind: str) -> str:
    return PLAIN.get(kind, kind)


def _beyond(sheet: Sheet, kinds: dict[str, str]) -> list[str]:
    """회사 기능이 아닌 것으로 고른 말 — 고른 그대로 댄다."""
    if isinstance(sheet.skills, str) or sheet.skills[0] != "only":
        return []
    return [word for word in sheet.skills[1] if kinds.keys().isdisjoint(chosen([word])[0])]
