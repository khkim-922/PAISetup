"""표본 — 표가 하나도 없는 뿌리에서 단위를 넘어 싣는 손."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "right"))

from other import other_word  # noqa: E402


def main() -> int:
    return len(other_word())


if __name__ == "__main__":
    raise SystemExit(main())
