"""shellcheck 한 판 — 표가 shellcheck 에 맡긴 규칙만 골라 대상 셸 스크립트에 돌린 찾은 것.

모든 수준(``-S style``)에서 표의 규칙만 낸다(``--include``) — 문이 그 규칙을 드나는 칸을 가르는 조각이 문의 ``-S`` 로 따로 가른다. 셔뱅이
없는 파일은 shellcheck 가 고르는 방언 그대로 읽는다. 파일이 많으면 명령 줄 길이 안에서 나눠 돌린다 — 규칙이 다 파일 하나 안에서 선다.
찾은 것의 규칙 이름은 ``shellcheck:SC<번호>`` 다.
"""
from __future__ import annotations

import json

from control import Control, row_with
from rules import rules_of
from sweep_base import Field
from tool_base import Finding, Mirror, call, find_exe, mirror, once

NAME = "shellcheck"
INSTALL = "winget install --id koalaman.shellcheck"  # 이 PC 에 없을 때 깔 명령 — 훑기가 INSTALL 줄로 대고, 깔지는 사람이 고른다
ARGV_CHARS = 20000       # 한 번에 넘기는 파일 이름 글자 수 — 윈도 명령 줄 한도(32767) 아래


def _run(fld: Field) -> list[Finding]:
    """대상 셸 스크립트가 든 임시 마당에 shellcheck 를 — 없으면 ``Absent``."""
    exe = find_exe(NAME)
    m = mirror(fld, "targets")
    out = []
    for batch in batches([fld.rel(p) for p in fld.targets if p.suffix == ".sh"]):
        r = call([exe, "-f", "json1", "-S", "style", "--include", ",".join(rules_of(NAME)), *batch], cwd=m.root, ok=(0, 1))
        out += parse(r.stdout, m)
    return out


def batches(rels: list[str]) -> list[list[str]]:
    """파일 이름들을 명령 줄 길이(``ARGV_CHARS``) 안의 묶음으로."""
    out: list[list[str]] = []
    for rel in rels:
        if not out or sum(len(x) + 1 for x in out[-1]) + len(rel) > ARGV_CHARS:
            out.append([])
        out[-1].append(rel)
    return out


def parse(stdout: str, m: Mirror) -> list[Finding]:
    """shellcheck 의 json1 보고 → 찾은 것."""
    out = []
    for d in json.loads(stdout or "{}").get("comments", []):
        path = m.back(d["file"])
        if path is not None:
            out.append(Finding(path, d["line"], f"{NAME}:SC{d['code']}", d["message"], d.get("endLine", 0)))
    return out


def findings(fld: Field) -> list[Finding]:
    """shellcheck 가 찾은 것 — 한 판에 한 번 돈다."""
    return once(fld, NAME, _run)


CONTROLS = {
    "unused": [
        Control("+ unused.sh 는 안 쓴 변수를 든다(SC2034)", "unused/pos", row_with("STD", "shellcheck:SC2034", "unused.sh"), NAME),
    ],
    "dead": [
        Control("+ dead.sh 의 never 는 아무도 안 부른다(SC2329)", "dead/pos", row_with("STD", "shellcheck:SC2329", "dead.sh"), NAME),
    ],
}
