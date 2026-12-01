"""표본 — only_tested 를 부르는 검사."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "one"))

from tool import only_tested  # noqa: E402

assert only_tested() == 4
