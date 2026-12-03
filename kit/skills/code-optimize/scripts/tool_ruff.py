"""ruff 한 판 — 표가 ruff 에 맡긴 규칙을 다 골라 대상 파이썬에 한 번 돌린 찾은 것.

규칙의 문턱은 ruff 기본값이고 저장소의 ruff 설정은 안 읽는다(``--isolated``) — 문이 든 규칙을 가르는 일은 칸을 가르는 조각이 문의 설정에서
따로 한다. 찾은 것의 규칙 이름은 ``ruff:<코드>`` 다.
"""
from __future__ import annotations

import json

from control import Control, row_with
from rules import rules_of
from sweep_base import Field
from tool_base import SKIPPED, Finding, Mirror, call, find_exe, mirror, once

NAME = "ruff"
INSTALL = "python -m pip install --user ruff"  # 이 PC 에 없을 때 깔 명령 — 훑기가 INSTALL 줄로 대고, 깔지는 사람이 고른다
SYNTAX = "invalid-syntax"      # ruff 가 읽지 못한 파일에 다는 코드 — 규칙이 아니라 문법 오류다


def _run(fld: Field) -> list[Finding]:
    """대상 파이썬이 든 임시 마당에 ruff 를 한 번 — 없으면 ``Absent``."""
    exe = find_exe("ruff")
    if not any(p.suffix == ".py" for p in fld.targets):
        return []
    m = mirror(fld, "targets")
    r = call([exe, "check", "--no-cache", "--isolated", "--exit-zero", "--output-format", "json",
              "--select", ",".join(rules_of(NAME)), "."], cwd=m.root)
    return parse(r.stdout, m)


def parse(stdout: str, m: Mirror) -> list[Finding]:
    """ruff 의 JSON 보고 → 찾은 것 — 마당 밖 자리는 버리고, 문법 오류(규칙 없는 말 · ``invalid-syntax``)는 그 파일 하나에 ``ruff:skipped`` 한 줄."""
    out, unread = [], set()
    for d in json.loads(stdout or "[]"):
        path = m.back(d.get("filename", ""))
        if path is None:
            continue
        code = d.get("code")
        if code in (None, "", SYNTAX):
            if path not in unread:
                unread.add(path)
                out.append(Finding(path, d["location"]["row"], f"{NAME}:{SKIPPED}", d.get("message", "")))
            continue
        out.append(Finding(path, d["location"]["row"], f"{NAME}:{code}", d.get("message", ""),
                           (d.get("end_location") or {}).get("row", 0)))
    return out


def findings(fld: Field) -> list[Finding]:
    """ruff 가 찾은 것 — 한 판에 한 번 돈다."""
    return once(fld, NAME, _run)


CONTROLS = {
    "unused": [
        Control("+ unused.py 는 안 쓴 import 를 든다(F401)", "unused/pos", row_with("STD", "ruff:F401", "unused.py"), NAME),
        Control("+ unused.py 는 안 쓴 지역 변수를 든다(F841)", "unused/pos", row_with("STD", "ruff:F841", "unused.py"), NAME),
        Control("+ broken.py 는 문법 오류라 ruff 가 못 읽은 파일로 선다", "unused/unread", row_with("SKIP", NAME, "broken.py"), NAME),
    ],
    "swallow": [
        Control("+ eat.py 는 다 잡는 except 에서 넘어간다(BLE001 · S110)", "swallow/pos", row_with("STD", "ruff:S110", "eat.py"), NAME),
        Control("+ eat.py 는 다 잡는 except 를 돌며 넘긴다(S112)", "swallow/pos", row_with("STD", "ruff:S112", "eat.py"), NAME),
        Control("+ eat.py 는 맨 except 를 받아 잇는다(BLE001)", "swallow/pos", row_with("STD", "ruff:BLE001", "eat.py"), NAME),
        Control("+ eat.py 는 좁은 예외를 pass 로 넘긴다 — contextlib.suppress 감(SIM105)", "swallow/pos", row_with("STD", "ruff:SIM105", "eat.py"), NAME),
    ],
    "complexity": [
        Control("+ tangle.py 의 sort_out 은 갈래가 기본 문턱을 넘는다(C901 · PLR0912)", "complexity/pos",
                row_with("STD", "ruff:C901", "tangle.py"), NAME),
        Control("+ tangle.py 의 sort_out 은 갈래 수가 기본 문턱을 넘는다(PLR0912)", "complexity/pos", row_with("STD", "ruff:PLR0912", "tangle.py"), NAME),
        Control("+ long_walk.py 의 walk 는 문장 수가 기본 문턱을 넘는다(PLR0915)", "complexity/pos", row_with("STD", "ruff:PLR0915", "long_walk.py"), NAME),
    ],
}
