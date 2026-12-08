"""표본 — 맨 위에 이름 붙은 상수 · 표 대입만 든 모듈(선언이라 흐름이 아니다)."""
import re
from typing import Callable

__all__ = ["LIMIT"]
LIMIT = 3
NAMES = ("a", "b")
TABLE = {
    "a": 1,
    "b": 2,
}
PATTERN = re.compile(r"\d+")
ROWS = [dict(name=n) for n in NAMES]
LOW, HIGH = 1, 9
_PRIVATE_LIMIT: int = 5
Check = Callable[[int], bool]
