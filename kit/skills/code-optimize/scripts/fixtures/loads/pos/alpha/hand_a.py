"""표본 — 단위 alpha 의 손. 경로를 지어 단위 beta 의 모듈을 싣는다."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "beta"))

from beta_core import shared_name  # noqa: E402


def main() -> int:
    return len(shared_name())


if __name__ == "__main__":
    raise SystemExit(main())
