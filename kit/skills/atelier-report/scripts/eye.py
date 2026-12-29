"""고치기 전에 모델에게 보일 지면을 이 PC 의 창 없는 브라우저로 찍어 돌려주고, 찍을 부품(playwright · PIL)이 깔렸나를 본다 — 찍는 코드는 아뜰리에 서버의 것을 받아 돌린다.

부르는 꼴: ``ready()`` 는 찍을 부품이 이 PC 에 깔렸나, ``shoot(door, job)`` 은 일감 하나를 찍은 답(``shot`` 이나 못 찍은 까닭 ``why``)이다.
브라우저는 창 없이 떴다 닫힌다 — 사람의 브라우저 · 로그인 · 프로필에는 안 닿는다.
"""

from __future__ import annotations

import importlib
import json
import site
import sys
from importlib.machinery import PathFinder

import door as doors
import kit

SHOOTER = "app.pcshot"               # 꾸러미 속 입구
PARTS = ("playwright", "PIL")        # 그 코드가 부르는 파이썬 패키지


def ready() -> bool:
    """찍을 부품이 다 깔렸나 — 떠 있는 동안 깔려도 다음 물음부터 선다."""
    importlib.invalidate_caches()
    # 늘 떠 있는 손은 `-I` 로 떠 사용자 자리를 안 본다 — 꾸러미를 돌리는 파이썬은 본다
    places = [*sys.path, site.getusersitepackages()]
    return all(PathFinder.find_spec(part, places) for part in PARTS)


def shoot(door: doors.Door, job: dict) -> dict:
    """일감 하나를 찍는다. ``within`` 은 서버가 기다리는 초다 — 넘긴 그림은 받을 쪽이 없다."""
    return kit.run(door.reader_kit(), SHOOTER, [], json.dumps(job["order"], ensure_ascii=False), job["within"])
