"""저장소의 문(커밋 · 푸시 게이트)이 이미 막는 표준 규칙 — 문의 선언과 그 도구의 설정에서 읽는다.

문이 든 칸은 훑기가 다시 세지 않는다. 저장소는 마당의 참조 나무 뿌리(안 주면 뿌리를 품은 저장소)다. 읽는 것:
- 문의 선언 ``.githooks/gates.conf`` 의 ``[pre-commit]`` · ``[pre-push]`` 에 선 조각 이름 — ``python``(ruff) · ``javascript``(biome) ·
  ``shellcheck``. 선언에 없는 도구는 문이 안 든다
- ruff — 파이썬 조각과 같은 차례로 설정을 고르고(저장소 뿌리 설정 · ``.claude/ruff.global.toml`` · ruff 기본), 그 설정으로 켜지는 규칙은
  ruff 에게 묻는다(``--show-settings``) — ``extend`` · ``select`` · ``ignore`` 를 푸는 일은 도구의 몫이다
- biome — 뿌리의 ``biome.jsonc`` · ``biome.json`` 의 ``linter.rules`` 에서 수준을 ``error`` 로 적은 규칙만. JS 조각은 경고에 안 지므로
  그보다 낮은 수준 · 수준을 안 적은 추천 묶음의 규칙은 문이 안 막는다
- shellcheck — 조각 ``.githooks/gates.d/shellcheck.sh`` 의 ``-S``(없으면 모든 수준)와 ``-e``. 조각 파일이 저장소에 없으면 문이 무엇을 재나를
  못 읽은 것이라 든다고 안 친다 — 훑기가 센다
저장소 파일은 읽기만 하고, ruff 에게 물을 때 쓰는 빈 파일은 이 판의 임시 자리에 둔다.
"""
from __future__ import annotations

import json
import re
from collections.abc import Callable
from pathlib import Path

from control import Control, none_with, row_with
from rules import SHELLCHECK_LEVEL
from sweep_base import Field
from tool_base import call, find_exe, scratch

MEMO_KEY = "gates"
GATE_OF = {"ruff": "python", "biome": "javascript", "shellcheck": "shellcheck"}   # 도구 → 그 도구를 부르는 문 조각
STAGES = ("pre-commit", "pre-push")
LEVELS = ("style", "info", "warning", "error")     # shellcheck 수준 — 뒤로 갈수록 무겁다

Holds = Callable[[str], bool]
NOTHING: tuple[Holds, str] = (lambda rule: False, "")      # 문이 아무 규칙도 안 든다 — 조각 · 설정이 없다


def stage_pieces(repo: Path) -> set[str]:
    """문의 선언이 커밋 · 푸시 문에 세운 조각 이름 — 선언이 없으면 빈 모음."""
    conf = repo / ".githooks" / "gates.conf"
    if not conf.is_file():
        return set()
    out, section = set(), ""
    for raw in conf.read_text(encoding="utf-8", errors="replace").splitlines():
        line = raw.split("#", 1)[0].strip()
        if line.startswith("[") and line.endswith("]"):
            section = line[1:-1]
        elif section in STAGES and re.fullmatch(r"[\w-]+", line):
            out.add(line)
    return out


def ruff_config(repo: Path) -> Path | None:
    """파이썬 조각이 쓰는 ruff 설정 — 뿌리의 ``ruff.toml`` · ``.ruff.toml`` · ``[tool.ruff`` 절이 든 ``pyproject.toml`` 이 먼저, 없으면 전역 배포본,
    그것도 없으면 None(ruff 기본)."""
    for name in ("ruff.toml", ".ruff.toml"):
        if (repo / name).is_file():
            return repo / name
    pyproject = repo / "pyproject.toml"
    if pyproject.is_file() and re.search(r"^\[tool\.ruff", pyproject.read_text(encoding="utf-8", errors="replace"), re.M):
        return pyproject
    glob = repo / ".claude" / "ruff.global.toml"
    return glob if glob.is_file() else None


def enabled_codes(settings: str) -> set[str]:
    """ruff ``--show-settings`` 의 ``linter.rules.enabled = [ 이름 (코드), ... ]`` 에서 코드만."""
    block = re.search(r"^linter\.rules\.enabled = \[(.*?)^\]", settings, re.M | re.S)
    return set(re.findall(r"\(([A-Z]+\d+)\)", block.group(1))) if block else set()


def ruff_gate(fld: Field, repo: Path) -> tuple[Holds, str]:
    """ruff 문이 드는 규칙과 그 설정 자리 — 고른 설정으로 켜지는 규칙을 ruff 에게 묻는다. ruff 가 없으면 ``Absent``."""
    exe = find_exe("ruff")
    cfg = ruff_config(repo)
    probe = scratch(fld) / "ruff-gate"
    probe.mkdir(exist_ok=True)
    (probe / "probe.py").write_text("", encoding="utf-8")
    how = ["--config", str(cfg)] if cfg else ["--isolated"]
    r = call([exe, "check", "--no-cache", "--show-settings", *how, "probe.py"], cwd=probe)
    on = enabled_codes(r.stdout)
    if not on:
        raise RuntimeError("ruff --show-settings 에서 켜진 규칙 목록을 못 읽었다")
    return (lambda rule: rule in on), (cfg.relative_to(repo).as_posix() if cfg else "ruff 기본")


def jsonc(text: str) -> object:
    """주석(``//`` · ``/* */``)과 끝의 쉼표를 걷은 JSON — 문자열 안은 그대로 둔다."""
    out, i, n, quote = [], 0, len(text), False
    while i < n:
        ch = text[i]
        if quote:
            out.append(ch)
            if ch == "\\" and i + 1 < n:
                out.append(text[i + 1])
                i += 1
            elif ch == '"':
                quote = False
        elif ch == '"':
            quote = True
            out.append(ch)
        elif text.startswith("//", i):
            i = text.find("\n", i)
            i = n if i < 0 else i
            continue
        elif text.startswith("/*", i):
            i = text.find("*/", i + 2)
            i = n if i < 0 else i + 2
            continue
        else:
            out.append(ch)
        i += 1
    return json.loads(re.sub(r",(\s*[}\]])", r"\1", "".join(out)))


def biome_gate(fld: Field, repo: Path) -> tuple[Holds, str]:
    """biome 문이 드는 규칙(``묶음/규칙``)과 그 설정 자리 — 수준을 ``error`` 로 적은 규칙만. 설정이 없으면 아무것도 안 든다(문 조각이 설정
    없이 안 돈다)."""
    p = next((repo / n for n in ("biome.jsonc", "biome.json") if (repo / n).is_file()), None)
    if p is None:
        return NOTHING
    linter = jsonc(p.read_text(encoding="utf-8")).get("linter", {})
    rules = linter.get("rules", {})

    def holds(rule: str) -> bool:
        if linter.get("enabled") is False:
            return False
        group, name = rule.split("/", 1)
        v = rules.get(group, {}).get(name) if isinstance(rules.get(group), dict) else None
        level = v.get("level") if isinstance(v, dict) else v
        return level == "error"
    return holds, p.name


def shellcheck_gate(fld: Field, repo: Path) -> tuple[Holds, str]:
    """shellcheck 문이 드는 규칙(``SC<번호>``)과 그 조각 자리 — 조각의 ``-S`` 수준 이상이고 ``-e`` 로 안 뺀 것."""
    piece = repo / ".githooks" / "gates.d" / "shellcheck.sh"
    if not piece.is_file():
        return NOTHING
    text = piece.read_text(encoding="utf-8", errors="replace")
    m = re.search(r"(?:-S\s*|--severity[= ])(error|warning|info|style)\b", text)
    floor = LEVELS.index(m.group(1)) if m else 0
    off = {f"SC{c.removeprefix('SC')}" for grp in re.findall(r"(?:-e\s*|--exclude[= ])((?:SC)?\d+(?:,(?:SC)?\d+)*)", text)
           for c in grp.split(",")}

    def holds(rule: str) -> bool:
        return rule in SHELLCHECK_LEVEL and LEVELS.index(SHELLCHECK_LEVEL[rule]) >= floor and rule not in off
    return holds, ".githooks/gates.d/shellcheck.sh"


READERS = {"ruff": ruff_gate, "biome": biome_gate, "shellcheck": shellcheck_gate}


def holder(fld: Field, tool: str) -> tuple[Holds, str]:
    """그 도구의 규칙을 문이 드나 가르는 판정과, 든다면 그 근거 글(``<조각> 조각 · <설정 자리>``) — 한 판에 한 번 읽는다. 문의 설정을 못
    읽으면(도구 없음 · 넘어짐 · 깨진 설정) 그 예외를 내고, 한 번 난 것은 다시 낸다."""
    cache: dict[str, object] = fld.memo.setdefault(MEMO_KEY, {})
    if tool not in cache:
        repo = fld.refs
        gate = GATE_OF.get(tool)
        try:
            if gate is None or gate not in stage_pieces(repo):
                cache[tool] = NOTHING
            else:
                holds, where = READERS[tool](fld, repo)
                cache[tool] = (holds, f"{gate} 조각 · {where}" if where else "")
        except Exception as exc:                  # 무엇이 넘어져도 칸 하나의 일이다 — 부르는 쪽이 못 잼으로 낸다
            cache[tool] = exc
    got = cache[tool]
    if isinstance(got, Exception):
        raise got
    return got


CONTROLS = {
    "unused": [
        Control("+ 문의 선언에 python 조각이 서고 뿌리 설정이 잇는 전역 설정이 F 를 고르면 F401 은 문이 든다", "unused/gated",
                row_with("CELL", "py", "문", "F401", "ruff.toml"), "ruff"),
        Control("+ 잇는 전역 설정이 F841 을 빼면 F841 은 문이 안 들어 훑기가 센다", "unused/gated",
                row_with("CELL", "py", "표준", "F841"), "ruff"),
        Control("+ 문의 선언에 javascript 조각이 서고 biome.jsonc 가 noUnusedVariables 를 error 로 켜면 JS 칸은 문이 든다", "unused/gated",
                row_with("CELL", "js", "문", "biome.jsonc")),
        Control("+ 푸시 문의 shellcheck 조각이 -S warning 이면 SC2034(warning)는 문이 든다", "unused/gated",
                row_with("CELL", "sh", "문", "shellcheck.sh")),
        Control("- 문이 든 규칙(F401)의 줄은 다시 안 센다", "unused/gated", none_with("STD", "ruff:F401"), "ruff"),
    ],
    "swallow": [
        Control("+ 전역 설정이 B 를 골라도 BLE001 은 B 묶음이 아니라 훑기가 센다", "unused/gated",
                row_with("CELL", "py", "표준", "BLE001"), "ruff"),
        Control("+ biome.jsonc 가 noEmptyBlockStatements 를 warn 으로 켜면 JS 조각은 그것에 안 져 훑기가 센다", "unused/gated",
                row_with("CELL", "js", "표준", "noEmptyBlockStatements"), "biome"),
    ],
}
