"""회사 스킬의 명령을 부르는 머리를 짓고, 부르려는 명령이 연 꼴에 맞고 막은 꼴에 안 맞는지 가른다. 무엇을 여나는 나의 Teams 에이전트(company-teams-agent)의 ``dispatch_terms`` 가 든다:
정한 시각의 보고와 맡긴 일은 사람이 건 자기 일이라 대화와 같은 허락으로 돈다.

    head = run(script)                       # 「python -X utf8 -I "C:/…"」
    ok = allowed(["python", …], policy)      # policy 는 {"permissions": {"allow": ["Bash(…)"], "deny": […]}}. 꼴 끝의 「 *」는 뒤에 인자가 온다
"""

from __future__ import annotations

import fnmatch
import pathlib

RULE_HEAD, RULE_TAIL = "Bash(", ")"
ANY_TAIL = " *"                          # 열린 꼴 끝의 「 *」 — 뒤에 인자가 와도 되고, 명령만 써도 된다(Claude 의 권한 규칙과 같은 뜻)
QUOTED_IF = (" ", "\t", "/", "\\")       # 이 글자가 든 낱말은 따옴표에 싸서 잰다 — 열린 꼴은 경로를 「"C:/…"」 꼴로 싸 둔다


# ── 부르는 머리 ───────────────────────────────────────────────────────────

def run(script: pathlib.Path) -> str:
    """그 파이썬 스크립트를 부르는 명령의 머리. 경로는 「C:/…」 꼴로 따옴표에 싼다 — Git Bash 와 파이썬이 함께 읽는다."""
    return f'python -X utf8 -I "{script.as_posix()}"'


# ── 대는 자 ─────────────────────────────────────────────────────────────────

def rules(policy: dict, key: str) -> list[str]:
    """권한 파일의 한 갈래(allow · deny)에서 `Bash(…)` 의 안쪽만."""
    got = ((policy.get("permissions") or {}).get(key)) or []
    return [r[len(RULE_HEAD):-len(RULE_TAIL)] for r in got if isinstance(r, str) and r.startswith(RULE_HEAD) and r.endswith(RULE_TAIL)]


def rendered(tokens: list[str]) -> tuple[str, str]:
    """명령줄 낱말 → (따옴표 꼴, 맨 꼴). 경로의 「\\」는 「/」로 잰다 — 열린 꼴은 「C:/…」 꼴이고, 셸은 어느 쪽으로도 친다."""
    flat = [t.replace("\\", "/") for t in tokens]
    quoted = " ".join(f'"{t}"' if any(c in t for c in QUOTED_IF) else t for t in flat)
    return quoted, " ".join(flat)


def opened(text: str, pattern: str) -> bool:
    """열린 꼴 하나에 맞나 — 끝이 「 *」면 명령만 써도 맞는다."""
    return fnmatch.fnmatchcase(text, pattern) or (pattern.endswith(ANY_TAIL) and text == pattern[:-len(ANY_TAIL)])


def allowed(tokens: list[str], policy: dict) -> bool:
    """막은 꼴에 하나도 안 맞고(따옴표 꼴 · 맨 꼴 어느 쪽으로도) 열린 꼴 하나에 맞으면 참 — 막은 꼴이 열린 꼴보다 앞선다."""
    if not tokens:
        return False
    quoted, plain = rendered(tokens)
    if any(fnmatch.fnmatchcase(t, d) for d in rules(policy, "deny") for t in (quoted, plain)):
        return False
    return any(opened(quoted, a) for a in rules(policy, "allow"))
