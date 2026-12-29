"""Copilot 의 파견이 연 명령만 돌게 하는 입구 — Copilot 은 명령의 첫 낱말만 가리므로, 연 명령을 다 이 이름 하나로 부르게 하고 여기서 하나씩 댄다.

부르는 꼴::

    gate = Gate(folder, commands, closed)    # 어디에 무엇을 여나 — 아직 아무것도 안 적는다
    placed(gate)                             # 이름표와 연 명령의 표를 적는다. 도는 차례가 읽는 표라, 그 차례를 띄우는 순간에만 부른다
    env = found(env, gate)                   # 셸이 ``NAME`` 을 그 이름표로 찾게 한 환경

이름표가 이 파일을 ``dispatch_gate.py <표> <명령> <인자> …`` 로 띄운다. 종료 값은 돌린 명령의 것이고, 열지 않은 명령이면 126, 띄우지 못했으면 127 이다.
"""

from __future__ import annotations

import json
import os
import pathlib
import subprocess
import sys
from typing import NamedTuple

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import agent_beside  # noqa: E402,F401 — 일일 보고의 자리를 sys.path 에 넣는다
from brief_hand import allowed  # noqa: E402
from dispatch_words import ASK  # noqa: E402

NAME, OPENED = "dispatch-hand", "opened.json"
CLOSED, MISSING = 126, 127
REFUSED = f"이 명령은 이 파견에 열려 있지 않아 돌리지 않았다. 자리 글의 「열린 명령」 꼴 그대로 부르고, 거기 없으면 [{ASK}] 으로 여쭌다"


class Gate(NamedTuple):
    at: pathlib.Path
    commands: list[str]
    closed: list[str]


def placed(gate: Gate) -> None:
    """⚠ 이름표는 .ps1 이다 — .cmd 는 인자를 한 번 더 읽어, 인자에 든 ``&`` 뒤가 입구를 안 거친 명령이 된다. 파이프도 UTF-8 로 세운다 — PowerShell 5.1 은 ASCII 로 바꾼다."""
    at, commands, closed = gate
    at.mkdir(parents=True, exist_ok=True)
    (at / OPENED).write_text(json.dumps({"permissions": {"allow": [f"Bash({x})" for x in commands], "deny": [f"Bash({x})" for x in closed]}}, ensure_ascii=False), encoding="utf-8")
    python, here = (str(x).replace("'", "''") for x in (pathlib.Path(sys.executable).with_name("python.exe"), pathlib.Path(__file__).resolve()))
    (at / f"{NAME}.ps1").write_text("$OutputEncoding = [System.Text.UTF8Encoding]::new($false)\ntry { [Console]::OutputEncoding = $OutputEncoding } catch {}\n"
                                    f"$input | & '{python}' -X utf8 -I '{here}' (Join-Path $PSScriptRoot '{OPENED}') @args\nexit $LASTEXITCODE\n", encoding="utf-8-sig")


def found(env: dict[str, str], gate: Gate) -> dict[str, str]:
    key = next((k for k in env if k.upper() == "PATH"), "PATH")
    return {**env, key: os.pathsep.join(filter(None, (str(gate.at), env.get(key, ""))))}


def main(table: str, *command: str) -> int:
    if not allowed(list(command), json.loads(pathlib.Path(table).read_text(encoding="utf-8"))):
        print(REFUSED, file=sys.stderr)
        return CLOSED
    try:
        return subprocess.run(command, check=False).returncode
    except OSError as e:
        print(f"{command[0]} 을 띄우지 못했다 — {e}", file=sys.stderr)
        return MISSING


if __name__ == "__main__":
    sys.exit(main(*sys.argv[1:]))
