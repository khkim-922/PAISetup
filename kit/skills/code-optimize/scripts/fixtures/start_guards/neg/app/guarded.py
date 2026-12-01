"""표본 — 표준 출력을 세우고 제 폴더를 먼저 넣는 손."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import kin  # noqa: E402


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    print("안녕", kin.value())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
