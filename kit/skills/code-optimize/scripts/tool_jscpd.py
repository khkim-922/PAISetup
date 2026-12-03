"""jscpd 한 판 — 대상 파일의 같은 몸(복사 구간)을 표가 맡긴 형식마다 찾은 것.

임시 마당을 통째로 한 번 훑는다 — 같은 몸은 파일 사이에서 서서 나눠 돌리지 않는다. 문턱은 jscpd 기본값(50 토큰 · 5 줄)이다. jscpd 는
npm 전역에 깐 실행 파일을 부른다 — 없으면 「없음」이다. 보고는 이 판의 임시 자리에 쓴다.
찾은 것의 규칙 이름은 ``jscpd:<형식>`` 이고, 짝 자리를 든다.
"""
from __future__ import annotations

import json
from pathlib import Path

from control import Control, row_with
from rules import rules_of
from sweep_base import Field
from tool_base import Absent, Finding, Mirror, call, find_exe, mirror, once, scratch

NAME = "jscpd"
INSTALL = "npm install -g jscpd"  # 이 PC 에 없을 때 깔 명령 — 훑기가 INSTALL 줄로 대고, 깔지는 사람이 고른다
REPORT = "jscpd-report.json"


def _run(fld: Field) -> list[Finding]:
    """대상 파일이 든 임시 마당에 jscpd 를 한 번 — jscpd 가 없으면 ``Absent``."""
    exe = find_exe(NAME)
    m = mirror(fld, "targets")
    report = scratch(fld) / NAME
    r = call([exe, "--silent", "--no-tips", "--reporters", "json", "--output", str(report),
              "--format", ",".join(rules_of(NAME)), "."], cwd=m.root, ok=(0, 1))
    if not (report / REPORT).is_file():
        if r.returncode:
            raise RuntimeError(f"{NAME} 가 {r.returncode} 로 졌고 보고를 안 남겼다")
        return []
    return parse((report / REPORT).read_text(encoding="utf-8"), m)


def parse(text: str, m: Mirror) -> list[Finding]:
    """jscpd 의 JSON 보고 → 찾은 것 — 같은 몸 하나에 한 줄, 짝 자리를 든다."""
    out = []
    for d in json.loads(text).get("duplicates", []):
        a, b = d["firstFile"], d["secondFile"]
        pa, pb = m.back(a["name"]), m.back(b["name"])
        if pa is None or pb is None:
            continue
        text = f"{d.get('lines', 0)} 줄 · {d.get('tokens', 0)} 토큰"
        out.append(Finding(pa, a["startLoc"]["line"], f"{NAME}:{d['format']}", text, a["endLoc"]["line"],
                           (pb, b["startLoc"]["line"], b["endLoc"]["line"])))
    return out


def findings(fld: Field) -> list[Finding]:
    """jscpd 가 찾은 같은 몸 — 한 판에 한 번 돈다."""
    return once(fld, NAME, _run)


def covered(fld: Field) -> set[tuple[Path, int]]:
    """jscpd 의 복사 구간에 든 (파일, 줄) — 다른 손가락이 그 줄을 다시 안 내게. jscpd 가 없으면 빈 모음."""
    try:
        found = findings(fld)
    except (Absent, RuntimeError):
        return set()
    out: set[tuple[Path, int]] = set()
    for f in found:
        out |= {(f.path, n) for n in range(f.line, (f.end or f.line) + 1)}
        if f.pair:
            out |= {(f.pair[0], n) for n in range(f.pair[1], f.pair[2] + 1)}
    return out


CONTROLS = {
    "copies": [
        Control(f"+ {lang} 의 두 파일은 기본 문턱을 넘는 같은 몸을 든다", "copies/pos", row_with("CLONE", f"jscpd:{fmt}", f"twin_{lang}"), NAME)
        for lang, fmt in (("py", "python"), ("js", "javascript"), ("sh", "bash"), ("ps1", "powershell"))
    ],
}
