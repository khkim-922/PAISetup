"""Copilot 으로 짓는 사람 없는 보고가 부르는 명령을 하나씩 거른다 — 권한 파일의 열린 꼴에 맞고 막은 꼴에 안 맞는 것만 돌리고, 아니면 돌리지 않았다는 말과 종료 값 126 으로 막는다. 입구 이름은 brief-hand 이고, 권한 파일은 Claude 가
`--settings` 로 받는 것과 같은 파일이다.

    python -X utf8 -I brief_hand.py --policy <권한 파일> [--check] <명령> <인자> …

이름표(`brief-hand.ps1` · `brief-hand`)가 `--policy` 를 앞에 붙여 부른다 — 모델이 붙인 `--policy` 는 명령의 일부가 되어 안 맞는다.
`--check` 는 돌리지 않고 판정만 낸다(열림 0 · 막힘 1).
종료 값 — 돌린 명령의 종료 값 · 막혔으면 126 · 권한 파일을 못 읽었으면 125 · 열린 명령을 띄우지 못했으면 127."""

from __future__ import annotations

import fnmatch
import json
import subprocess
import sys

EXIT_REFUSED, EXIT_NO_POLICY, EXIT_NOT_FOUND = 126, 125, 127
RULE_HEAD, RULE_TAIL = "Bash(", ")"
ANY_TAIL = " *"                          # 열린 꼴 끝의 「 *」 — 뒤에 인자가 와도 되고, 명령만 써도 된다(Claude 의 권한 규칙과 같은 뜻)
QUOTED_IF = (" ", "\t", "/", "\\")       # 이 글자가 든 낱말은 따옴표에 싸서 잰다 — 열린 꼴은 경로를 「"C:/…"」 꼴로 싸 둔다
REFUSED_HEAD = "brief-hand: 이 명령은 열린 꼴이 아니라 돌리지 않았다"   # 이 말의 머리와 `EXIT_REFUSED` 를 Copilot 의 부탁 글 둘이 댄다
REFUSED = (REFUSED_HEAD + " — 부탁 글의 열린 명령 꼴 그대로(경로 · 따옴표까지) 「brief-hand」 뒤에 "
           "적고, 다른 명령을 잇지 않는다: {text}")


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


def main(argv: list[str]) -> int:
    if len(argv) < 2 or argv[0] != "--policy":
        print("brief-hand: --policy <권한 파일> 이 맨 앞에 없다", file=sys.stderr)
        return EXIT_NO_POLICY
    try:
        with open(argv[1], encoding="utf-8-sig") as f:
            policy = json.load(f)
        if not isinstance(policy, dict):
            raise ValueError("꼴")
    except (OSError, ValueError) as exc:
        print(f"brief-hand: 권한 파일을 못 읽었다 — {exc}", file=sys.stderr)
        return EXIT_NO_POLICY
    rest = argv[2:]
    check = bool(rest) and rest[0] == "--check"
    tokens = rest[1:] if check else rest
    ok = allowed(tokens, policy)
    if check:
        return 0 if ok else 1
    if not ok:
        print(REFUSED.format(text=rendered(tokens)[0]), file=sys.stderr)
        return EXIT_REFUSED
    sys.stdout.flush()
    try:
        return subprocess.run(tokens, check=False).returncode
    except OSError as exc:
        print(f"brief-hand: {tokens[0]} 을 띄우지 못했다 — {exc}", file=sys.stderr)
        return EXIT_NOT_FOUND


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
