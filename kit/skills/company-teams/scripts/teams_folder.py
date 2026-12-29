"""Teams 자료 폴더(``teams_graph.home``)의 JSON 파일을 읽고 갈아 끼운다 — 채팅 손과 Teams 에이전트의 프로그램들이 한 폴더를 함께 쓴다.

부르는 꼴::

    value = load("config.json", {})         # 없으면 준 빈 것
    save("config.json", value)              # 통째로 갈아 끼운다 — 읽는 쪽은 늘 온전한 파일을 본다
    unlocked(do)                            # 다른 프로그램이 그 순간 쥔 파일을 읽거나 갈아 끼우는 일 — 풀릴 때까지 다시 한다
    with HELD: …                            # 읽고 고쳐 쓰는 동안 쥔다 — 한 프로그램 안의 줄들 사이에서만 선다
    name = of_bot(id, "face.json")          # 그 에이전트의 파일 이름 — 나의 에이전트는 "" 이라 이름 그대로다
"""

from __future__ import annotations

import contextlib
import json
import os
import threading
import time
from collections.abc import Callable
from typing import Any

import teams_graph as G

HELD = threading.RLock()     # 파일을 읽고 고쳐 쓰는 동안 쥔다
TRIES, AGAIN_S = 200, 0.05     # 다른 프로세스가 그 순간 갈아 끼우거나 읽는 파일은 잠깐 뒤 풀린다


def of_bot(bot: str, name: str) -> str:
    return f"clerks/{bot}/{name}" if bot else name


def unlocked(do: Callable[[], Any]) -> Any:
    """윈도는 갈아 끼우는 순간의 파일을 열거나, 누가 연 파일을 갈아 끼우면 거절한다 — 풀릴 때까지 다시 한다."""
    for _ in range(TRIES):
        with contextlib.suppress(PermissionError):
            return do()
        time.sleep(AGAIN_S)
    return do()


def load(name: str, empty: dict) -> dict:
    try:
        with HELD:
            return json.loads(unlocked(lambda: (G.home() / name).read_text(encoding="utf-8")))
    except FileNotFoundError:
        return empty


def save(name: str, value: dict) -> None:
    with HELD:
        tmp = G.home() / f"{name}.tmp"
        tmp.write_text(json.dumps(value, ensure_ascii=False), encoding="utf-8")
        unlocked(lambda: os.replace(tmp, G.home() / name))
