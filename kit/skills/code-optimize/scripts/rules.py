"""축마다 무엇을 어느 도구의 어느 규칙으로 재나의 표 — 빈 예외 처리 · 안 쓰는 이름 · 긴 함수 같은 축에 규칙을 더하고 빼는 자리이며, 읽는 표준 도구가 없는 칸도 든다.

훑기가 부르는 표준 도구와 규칙은 이 표 한 장에서 나온다 — 규칙을 골라 부르는 도구 부름은 제 도구의 규칙을 여기서 모으고(``rules_of`` —
vulture 는 고를 규칙이 없어 다 돌리고 갈래로 거른다), 칸을 가르는 조각은 축마다 여기서 읽는다. 규칙의 문턱은 그 도구의 기본값이라 이 표는
문턱을 안 든다 — 이 저장소의 셈에 맞춰 바꾸면 분모가 우리 손의 자로 돌아간다. 우리 더하기 손가락은 입구(``sweep.py``)가 축에 붙인다. 표만 든 글이라 말의 목록(``sweep_base.LANGS``) 밖에는 아무것도
안 싣는다.
"""
from __future__ import annotations

from dataclasses import dataclass, field

from sweep_base import LANGS


@dataclass(frozen=True)
class Std:
    """표준 도구 칸 — 도구 이름과 그 축이 쓰는 규칙(도구가 찾은 것에 다는 이름 그대로)."""
    tool: str
    rules: tuple[str, ...]


@dataclass(frozen=True)
class Elsewhere:
    """다른 축이 같은 규칙으로 줄을 내는 칸 — 그 축과, 이 축에서 그 규칙이 못 재는 몫."""
    axis: str
    note: str


@dataclass(frozen=True)
class Nobody:
    """읽는 표준 도구가 없는 칸 — 까닭."""
    why: str


@dataclass(frozen=True)
class Axis:
    """축 하나 — 사람이 읽는 이름, 그 셈이 분모가 되는 읽는 자의 축 글자(``references/axes.md`` 의 A ~ O), 언어마다의 표준 칸, 그 축이
    뜻을 갖는 언어."""
    title: str
    ruler: str
    std: dict[str, Std | Elsewhere | Nobody] = field(default_factory=dict)
    langs: tuple[str, ...] = LANGS


NO_STANDARD = "표준 도구 없음"

AXES: dict[str, Axis] = {
    "unused": Axis("안 쓴 import · 변수", "B", {
        "py": Std("ruff", ("F401", "F841")),
        "js": Std("biome", ("correctness/noUnusedVariables",)),
        "sh": Std("shellcheck", ("SC2034",)),
        "ps1": Std("pssa", ("PSUseDeclaredVarsMoreThanAssignments",)),
    }),
    "dead": Axis("죽은 정의", "B", {
        "py": Std("vulture", ("function", "class", "method", "property", "attribute", "variable", "unreachable", "condition")),
        "js": Elsewhere("unused", "biome noUnusedVariables 가 모듈 안의 안 쓴 함수까지 낸다 · 내보낸 이름이 쓰이나는 못 잼"),
        "sh": Std("shellcheck", ("SC2329",)),
        "ps1": Nobody(NO_STANDARD + "(PSScriptAnalyzer 에 안 부른 함수 규칙이 없다)"),
    }),
    "copies": Axis("같은 몸", "B · D", {
        "py": Std("jscpd", ("python",)),
        "js": Std("jscpd", ("javascript",)),
        "sh": Std("jscpd", ("bash",)),
        "ps1": Std("jscpd", ("powershell",)),
    }),
    "swallow": Axis("삼킨 오류", "K", {
        "py": Std("ruff", ("BLE001", "S110", "S112", "SIM105")),
        "js": Std("biome", ("suspicious/noEmptyBlockStatements",)),
        "sh": Nobody(NO_STANDARD + "(shellcheck 에 오류를 버리는 꼴의 규칙이 없다)"),
        "ps1": Std("pssa", ("PSAvoidUsingEmptyCatchBlock",)),
    }),
    "complexity": Axis("긴 · 얽힌 조각", "C", {
        "py": Std("ruff", ("C901", "PLR0912", "PLR0915")),
        "js": Std("biome", ("complexity/noExcessiveCognitiveComplexity",)),
        "sh": Nobody(NO_STANDARD),
        "ps1": Nobody(NO_STANDARD + "(PSScriptAnalyzer 에 길이 · 복잡도 규칙이 없다)"),
    }),
    "top_flow": Axis("맨 위 흐름", "C"),
    "cycles": Axis("모듈 고리 · 단위 건너 싣기", "C · D", {
        "py": Nobody("이 PC 에 표준 도구가 없다(pylint R0401 · import-linter 를 들이지 않았다)"),
        "js": Std("biome", ("suspicious/noImportCycles",)),
    }),
    "handout": Axis("내준 이름", "D", langs=("py", "js")),
    "entries": Axis("입구 약속", "G"),
    "start_guards": Axis("파이썬 시작 지키기", "N", langs=("py",)),
    "history": Axis("이력 주석", "A · F"),
    "mirrors": Axis("자칭 사본", "B · H"),
}

# 표가 shellcheck 에 맡긴 규칙의 수준 — 조각의 -S 가 그 규칙을 드나 가를 때 쓴다. 원본은 ShellCheck 위키의 규칙 쪽
# (https://www.shellcheck.net/wiki/SC2034 꼴)이고, 표에 shellcheck 규칙을 더하면 여기에 그 수준을 함께 적는다 — 없는 규칙은 문이 안 든다고 친다
SHELLCHECK_LEVEL = {"SC2034": "warning", "SC2329": "info"}


def rules_of(tool: str) -> list[str]:
    """그 도구에 표가 맡긴 규칙 전부 — 표의 차례대로, 겹치지 않게."""
    out: list[str] = []
    for ax in AXES.values():
        for cell in ax.std.values():
            if isinstance(cell, Std) and cell.tool == tool:
                out += [r for r in cell.rules if r not in out]
    return out
