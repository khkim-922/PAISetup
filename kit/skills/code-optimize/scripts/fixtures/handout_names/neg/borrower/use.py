"""표본 — 표에 선 이름만 가져가는 손."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "lender" / "scripts"))

import lend  # noqa: E402


class Mine:
    mine = 1


def lend_value(lend: Mine) -> int:   # 모듈 lend 와 같은 이름의 지역 값 — 그 .mine 은 lender 의 이름이 아니다
    return lend.mine


def main() -> int:
    return lend.given() + lend_value(Mine())


if __name__ == "__main__":
    raise SystemExit(main())
