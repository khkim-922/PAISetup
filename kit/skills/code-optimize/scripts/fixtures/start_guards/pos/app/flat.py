"""표본 — `__main__` 갈래 없이 맨 위에서 도는 손이 뿌리만 넣고 곁의 모듈을 싣는다."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import kin  # noqa: E402

print(kin.value())
sys.exit(0)
