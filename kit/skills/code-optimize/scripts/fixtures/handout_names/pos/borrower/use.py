"""표본 — 표 밖의 이름을 가져가고 표가 없는 단위를 싣는 손."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "lender" / "scripts"))
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "plainfolk"))

from lend import given, hidden  # noqa: E402
from plain import plain_word  # noqa: E402


def main() -> int:
    return given() + hidden() + len(plain_word())


if __name__ == "__main__":
    raise SystemExit(main())
