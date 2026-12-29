"""vulture 한 판 — 참조 나무의 파이썬 전부를 함께 읽혀 대상 파일의 안 쓰는 함수 · 이름을 찾고, 틀린 줄은 받은 허용 목록으로 거른다.

대상 밖의 검사 · 훅 · 스크립트가 부르는 이름도 쓰인 것으로 보게 참조 나무를 다 넘긴다. 문턱은 vulture 기본값(확신 60 부터 다)이고, 헛줄은
vulture 의 허용 목록(쓰인 이름을 든 파이썬 파일 — ``--allow``)으로 든다. 안 쓴 import 는 「안 쓴 import · 변수」 축(ruff F401)이 들어 걷는다.
찾은 것의 규칙 이름은 ``vulture:<갈래>`` — 갈래는 vulture 의 말 그대로(function · class · method · property · attribute · variable ·
import), 닿지 않는 줄은 ``unreachable``, 늘 참이거나 거짓인 조건은 ``condition`` 이다.
"""
from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

from control import Control, none_with, row_with
from sweep_base import Field
from tool_base import Absent, Finding, Mirror, call, find_exe, install_cmd, mirror

NAME = "vulture"
INSTALL = install_cmd("vulture")
LINE = re.compile(r"^(?P<path>.+?):(?P<line>\d+): (?P<what>.+?) \((?P<conf>\d+)% confidence")
EXIT_FOUND = 3
OK_EXIT = (0, 1, EXIT_FOUND)   # vulture 의 종료 값 — 0 없음 · 1 못 읽은 파일 · 3 찾았다


def kind(what: str) -> str:
    """vulture 의 말 앞머리 → 갈래."""
    if what.startswith("unused "):
        return what.split()[1]
    return "unreachable" if what.startswith("unreachable") else "condition"


def _no_module(r: subprocess.CompletedProcess) -> bool:
    """vulture 가 이 해석기에 모듈이 없다고 말했나 — 종료 값 1 에 ``No module named``."""
    return r.returncode == 1 and "No module named" in r.stderr


def run(fld: Field) -> list[Finding]:
    """참조 나무의 파이썬이 든 임시 마당에 vulture 를 한 번 — 이 해석기 · PATH · ``tool_homes`` 어디에도 없으면 ``Absent``."""
    if not any(p.suffix == ".py" for p in fld.targets):
        return []
    m = mirror(fld, "refs-py")
    args = [".", *map(str, fld.allow)]
    r = call([sys.executable, "-m", NAME, *args], cwd=m.root, ok=OK_EXIT)
    if _no_module(r):
        # 이 해석기에 모듈이 없으면 PATH · ``tool_homes`` 의 실행 파일로 — vulture 는 코드를 정적으로만 읽어 해석기 판이 달라도 셈은 같다
        r = call([find_exe(NAME), *args], cwd=m.root, ok=OK_EXIT)
        if _no_module(r):
            raise Absent(f"{NAME} 없음")
    return parse(r.stdout, m, set(fld.targets))


def parse(stdout: str, m: Mirror, targets: set[Path]) -> list[Finding]:
    """vulture 의 줄 → 찾은 것 — 참조 나무 전부를 읽혔으니 대상 파일에 선 것만 남긴다."""
    out = []
    for raw in stdout.splitlines():
        hit = LINE.match(raw)
        path = m.back(hit["path"]) if hit else None
        if path in targets:
            out.append(Finding(path, int(hit["line"]), f"{NAME}:{kind(hit['what'])}", f"{hit['what']} ({hit['conf']}%)"))
    return out


CONTROLS = {
    "dead": [
        Control("+ dead.py 의 orphan 은 아무도 안 부른다", "dead/pos", row_with("STD", "vulture:function", "dead.py"), NAME),
        Control("- dead.py 의 kept 는 곁의 caller.py 가 부른다", "dead/pos", none_with("STD", "vulture:", "'kept'"), NAME),
    ],
}
