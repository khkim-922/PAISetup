"""Teams 의 다른 방에 보낸 에이전트에게 열어 줄 수 있는 회사 스킬의 읽는 명령을 표로 들고, 부르려는 명령이 연 꼴에 맞고 막은 꼴에 안 맞는지 가른다. 나의 Teams 에이전트
(company-teams-agent)만 쓴다: 정한 시각의 보고와 맡긴 일은 사람이 건 자기 일이라 대화와 같은 허락으로 돈다.

    opens = commands(places)                 # 열린 꼴 — 끝의 「 *」는 뒤에 인자가 온다
    ok = allowed(["python", …], policy)      # policy 는 {"permissions": {"allow": ["Bash(…)"], "deny": […]}}
"""

from __future__ import annotations

import fnmatch
import json
import pathlib

import unattended_const as C

RULE_HEAD, RULE_TAIL = "Bash(", ")"
ANY_TAIL = " *"                          # 열린 꼴 끝의 「 *」 — 뒤에 인자가 와도 되고, 명령만 써도 된다(Claude 의 권한 규칙과 같은 뜻)
QUOTED_IF = (" ", "\t", "/", "\\")       # 이 글자가 든 낱말은 따옴표에 싸서 잰다 — 열린 꼴은 경로를 「"C:/…"」 꼴로 싸 둔다
# 손의 자리 이름 → 읽는 명령. 감긴 문서를 읽는 손 `drm` 은 PowerShell 이라 따로 선다(`drm_command`)
READS = {"mail": ("session *", "folders *", "rules *", "list *", "read *", "read-many *", "summary *", "search *"),
         "directory": ("find *",),
         "calendar": ("show *", "calendars *", "event *", "preview *"),      # preview 는 값과 열쇠만 낸다 — 일정은 안 바뀐다
         "meeting": ("mine *", "free *", "rooms *"),
         "identity": ("lookup *",),                                          # show · pull 은 로그인 손을 띄운다
         "approval": ("box *", "read *", "leaves *"),
         "ecm": ("read *", "search *")}


# ── 읽는 명령의 표 ───────────────────────────────────────────────────────────

def run(script: pathlib.Path) -> str:
    """그 파이썬 스크립트를 부르는 명령의 머리. 경로는 「C:/…」 꼴로 따옴표에 싼다 — Git Bash 와 파이썬이 함께 읽는다."""
    return f'python -X utf8 -I "{script.as_posix()}"'


def shown_head(skill: pathlib.Path) -> str:
    """감긴 문서를 읽는 스킬이 내준 부르는 머리(`DRM_VALUES` 의 `call`) — 모델이 그 스킬 글대로 칠 꼴이다. 못 읽으면 빈 글자(그 명령을 안 연다)."""
    try:
        head = json.loads((skill / pathlib.Path(*C.DRM_VALUES)).read_text(encoding="utf-8-sig")).get("call")
    except (OSError, ValueError, AttributeError):
        return ""
    return " ".join(head) if isinstance(head, list) and all(isinstance(w, str) for w in head) else ""


def commands(p: dict[str, pathlib.Path]) -> list[str]:
    """그 자리들(`claude_launch.places`)에서 여는 읽는 명령."""
    got = [f"{run(p[name])} {r}" for name, reads in READS.items() if name in p for r in reads]
    head = shown_head(p["drm_skill"]) if "drm" in p else ""
    return [*got, *([f'{head} "{p["drm"].as_posix()}" *'] if head else []), f"{run(p['reader'])} *"]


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
