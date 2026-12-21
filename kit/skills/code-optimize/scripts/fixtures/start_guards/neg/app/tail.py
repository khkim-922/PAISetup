"""표본 — 제 폴더를 경로 끝에 붙인 뒤 곁의 모듈을 싣는 손."""
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parent))

import kin  # noqa: E402

print(kin.value())
