"""표본 — 표에 선 이름만 가져가는 손."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "lender" / "scripts"))

from lend import given  # noqa: E402


def main() -> int:
    return given()


if __name__ == "__main__":
    raise SystemExit(main())
