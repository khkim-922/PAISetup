"""사람 없는 보고가 치려는 명령이 막는 줄에 드는가 — 앱이 명령을 돌리기 직전에 부르는 훅이고, 드는 명령이면 그렇다고 말하며 막는다. 막는 줄의 원본은 `unattended_const.OUTSIDE_DENY` 다. 앱의 막는 줄은 적힌 글자에만 대니, 스크립트
자리를 변수에 담거나 따옴표 · `\\` 를 달리 쓴 명령은 여기서 편 글에 같은 줄을 댄다.

    {"tool_input": {"command": …}} | python -X utf8 -I outside.py      # 종료 0 돌린다 · 2 막는다(까닭은 표준 오류)

명령 글 안에서 정한 변수만 편다. 돌면서 정해지는 자리(반복문의 변수 · 파일에 써서 부르는 명령)는 못 본다."""

from __future__ import annotations

import fnmatch
import json
import pathlib
import re
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent / "scripts"), str(HERE)]   # 같은 스킬의 바탕(scripts/)을 먼저 · 곁의 모듈 — `-I` 로 돌아도 싣는다
import state  # noqa: E402
import unattended_const as C  # noqa: E402
from secretary_base import utf8_out  # noqa: E402

SET = re.compile(r"""(?:^|[\s;&(])\$?(\w+)\s*=\s*("[^"]*"|'[^']*'|[^\s;&|]+)""")   # bash 의 `S=…` 와 PowerShell 의 `$S = …`
USED = re.compile(r"\$\{?(\w+)\}?")
JOINTS = re.compile(r"\n|;|&&|\|\|?|&")
EXIT_RUN, EXIT_SHUT = 0, 2
SHUT = "막았다 — 답할 사람이 없는 보고에서 돌리지 않기로 한 명령이다: {row}. 바꾸거나 보내는 일이면 보고의 줄로 올려 사용자가 누르시게 하고, 나머지 명령은 그대로 돌린다"


def rows(ecm_off: bool) -> list[str]:
    """막는 줄 — 문서함 읽기를 꺼 두셨으면 그 손을 통째로."""
    return [*C.OUTSIDE_DENY, *([C.ECM_DENY_ALL] if ecm_off else [])]


def spread(command: str) -> str:
    """변수를 펴고 따옴표를 걷고 `\\` 를 `/` 로 바꾼 글."""
    held: dict[str, str] = {}
    fill = lambda text: USED.sub(lambda m: held.get(m[1], m[0]), text)   # noqa: E731
    for m in SET.finditer(command):
        held[m[1]] = fill(m[2].strip("\"'"))
    return re.sub(r"[ \t]+", " ", re.sub(r"[\"']", "", fill(command)).replace("\\", "/"))


def shut_by(command: str, shut: list[str]) -> str:
    """그 명령을 막는 줄 — 없으면 빈 글."""
    plain = [d.removeprefix("Bash(").removesuffix(")").replace('"', "").replace("'", "") for d in shut]
    return next((d for part in JOINTS.split(spread(command)) for d in plain if fnmatch.fnmatchcase(part, d)), "")


def main() -> int:
    """앱이 준 부름 하나를 가른다."""
    command = str((json.loads(sys.stdin.buffer.read()).get("tool_input") or {}).get("command") or "")
    row = shut_by(command, rows(state.ecm_shut()))
    if row:
        print(SHUT.format(row=row.strip("*")), file=sys.stderr)
    return EXIT_SHUT if row else EXIT_RUN


if __name__ == "__main__":
    utf8_out()
    sys.exit(main())
