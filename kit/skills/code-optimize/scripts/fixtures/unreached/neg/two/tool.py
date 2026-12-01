"""표본 — 모든 정의가 이름 표 · 속성 · 이어 부르기로 닿는 손."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from top import shared  # noqa: E402

HANDS = ("named_one",)


class Box:
    def used(self) -> int:
        return 1


def named_one() -> int:
    return 1


def main() -> int:
    return Box().used() + getattr(sys.modules[__name__], HANDS[0])() + shared()


if __name__ == "__main__":
    raise SystemExit(main())
