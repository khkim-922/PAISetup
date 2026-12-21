"""표본 — 잴 뿌리를 인자로 받고, 안 주면 제 폴더를 넣은 뒤 곁의 모듈을 싣는 손."""
import sys
from pathlib import Path

ROOT = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))

import kin  # noqa: E402

print(kin.value())
