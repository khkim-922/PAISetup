"""표본 — 홈 아래 자리를 든 사본 상수. 원본은 갈 곳 표의 route 줄이다."""
from pathlib import Path

SKILLS_PARENT = Path.home() / ".agents"                     # 스킬 홈의 부모 — 원본은 tool-homes.conf 의 route skills codex
AGY_SKILLS = Path.home() / ".gemini" / "config" / "skills"  # 스킬 홈 — 원본은 tool-homes.conf 의 route skills agy
STALE_SKILLS = Path.home() / ".old" / "skills"              # 스킬 홈 — 원본은 tool-homes.conf 의 route skills agy
