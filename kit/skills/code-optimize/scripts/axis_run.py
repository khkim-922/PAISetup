"""축 하나를 마당에 돌린 줄 — 언어마다 누가 재나(``CELL``)와 도구가 없어 「못 잼」인 칸을 가르고, 표준 도구와 우리 더하기 손가락이 찾은 줄을 내며, 결과 첫머리의 낱말 풀이도 든다.

칸의 「누가」 낱말과 그 뜻은 ``WHO_MEANS``, 이 파일이 내는 줄의 칸은 ``COLS`` 가 든다 — 훑기가 그 둘을 ``LEGEND`` · ``COLS`` 줄로 찍는다.
대상에 파일이 있는 언어만 칸을 낸다. 도구가 읽지 못한 파일은 칸 글에 그 수가 붙는다. 더하기 손가락의 줄은 그 손가락의 꼴 그대로이고,
손가락이 낸 ``UNREAD`` 언어 · 까닭 줄은 그 언어의 「못 잼」 칸이 된다. 도구나 손가락이 넘어지면 그 칸은 「못 잼」이고 ``ERROR`` 줄이 곁에
서며, 축은 넘어진 것으로 돌아간다 — 셈을 믿지 않는다.
"""
from __future__ import annotations

from types import ModuleType

import gates
import tool_biome
import tool_jscpd
import tool_pssa
import tool_ruff
import tool_shellcheck
import tool_vulture
from rules import AXES, Elsewhere, Nobody, Std
from sweep_base import LANG, LANGS, Field
from tool_base import SKIPPED, Absent, Finding, once

TOOLS: dict[str, ModuleType] = {m.NAME: m for m in (tool_ruff, tool_vulture, tool_biome, tool_shellcheck, tool_pssa, tool_jscpd)}
UNREAD = "읽는 도구 없음"
STD_ROW, CLONE_ROW = "STD", "CLONE"   # 표준 도구가 찾은 것 · 그 가운데 짝이 있는 같은 몸
SKIP_ROW = "SKIP"          # 표준 도구가 읽지 못한 파일(문법 오류 따위) — 도구 · 자리 · 도구의 말. 그 파일은 그 칸에서 안 재였다
ERROR_ROW = "ERROR"        # 도구나 손가락이 넘어진 줄 — 축 · 무엇이 어떻게
ASIDE = (SKIP_ROW, ERROR_ROW)   # 축 머리가 안 세는 이 파일의 줄 — 후보가 아니다. 손가락은 제 셈 줄을 제 ``ASIDE`` 로 댄다
UNREAD_ROW = "UNREAD"      # 더하기 손가락이 「이 언어는 이 판에 못 읽었다」를 내는 줄 — 언어 · 까닭. 칸으로 옮긴다
INSTALL_ROW = "INSTALL"    # 이 PC 에 없어 칸을 못 잰 표준 도구 — 도구 · 깔기 명령 · 그 도구가 잴 축. 깔지는 사람이 고른다
GATE, STANDARD, ADDED, ELSEWHERE, NOT_MEASURED = "문", "표준", "더하기", "다른 축", "못 잼"   # 칸의 「누가」 낱말
WHO_MEANS = {
    GATE: "저장소의 커밋 · 푸시 문이 이미 막는 규칙이라 다시 안 센다 — 문을 지나 들어온 코드에는 없다",
    STANDARD: "표준 도구를 그 도구의 기본값으로 돌린 셈 — 줄마다 자리를 열어 결함인가를 가른다",
    ADDED: "표준이 못 보는 자리의 우리 손가락 — 무엇을 재나는 칸 글이 댄다",
    ELSEWHERE: "그 언어에서는 다른 축의 규칙이 이 축의 몫까지 낸다 — 그 축의 줄을 본다",
    NOT_MEASURED: "읽는 표준 도구가 없거나 이 PC 에 없다 — 0 이 아니다. 그 언어는 손으로 읽는다",
}
COLS = {
    "CELL": "축 · 언어 · 누가(LEGEND 줄) · 무엇 · 줄 수",
    STD_ROW: "도구:규칙 · 자리 · 도구의 말",
    CLONE_ROW: "도구:형식 · 자리 · 짝 자리 · 크기",
    SKIP_ROW: "도구 · 자리 · 도구의 말 — 그 파일은 그 칸에서 안 재였다",
    ERROR_ROW: "축 · 무엇이 어떻게 — 그 축의 셈은 믿지 않는다",
    INSTALL_ROW: "도구 · 깔기 명령 · 그 도구가 잴 축 — 깔지는 사람이 고른다",
}
WHO, WHAT = 3, 4           # 칸 줄에서 「누가」 · 「무엇」 의 자리 번호 — 읽는 쪽이 자리 번호로 읽는다


def cell_row(axis: str, lang: str, who: str, what: str, count: str = "-") -> list[str]:
    """칸 줄 하나 — ``CELL`` 축 · 언어 · 누가 · 무엇 · 줄 수."""
    return ["CELL", axis, lang, who, what, count]


def legend_row() -> list[str]:
    """칸의 「누가」 낱말마다의 뜻 한 줄 — ``LEGEND``."""
    return ["LEGEND", " · ".join(f"{who} = {means}" for who, means in WHO_MEANS.items())]


def job(mod: ModuleType) -> str:
    """손가락이 맡은 일 — 그 모듈 머리말의 첫 문단을 한 줄로."""
    return " ".join((mod.__doc__ or "").split("\n\n")[0].split()).replace("``", "")


def present(fld: Field) -> list[str]:
    """대상에 파일이 있는 언어 — 표의 차례대로."""
    have = {LANG[p.suffix] for p in fld.targets}
    return [lang for lang in LANGS if lang in have]



def tally(cells: list[list[str]], rows: list[list[str]], adds: tuple[ModuleType, ...] = ()) -> str:
    """축 머리 줄의 셈 — 후보 줄 수에, 못 잰 칸이 있으면 그 수를 붙이고, 칸이 다 못 잰 것이면 「못 잼」. 못 잰 축의 0 이 「없다」로 안 읽히게.
    후보가 아닌 줄(이 파일과 ``adds`` 손가락들이 ``ASIDE`` 로 댄 셈 · 읽지 못함 · 넘어짐 줄)은 안 센다 — 머리 수가 곧 덜 후보의 수로 읽힌다."""
    aside = {*ASIDE, *(k for mod in adds for k in getattr(mod, "ASIDE", ()))}
    found = sum(1 for r in rows if r[0] not in aside)
    unread = sum(1 for c in cells if c[WHO] == NOT_MEASURED)
    if cells and unread == len(cells) and not found:
        return NOT_MEASURED
    return f"{found} · 못 잼 칸 {unread}" if unread else str(found)


def install_rows(lines: list[list[str]]) -> list[list[str]]:
    """「<도구> 없음」 칸에서 모은 깔 도구 — 도구마다 한 줄(도구 · 깔기 명령 · 그 도구가 잴 축). 표준이 없거나 도구가 넘어진 칸은 깔아도
    안 풀려 안 낸다."""
    need: dict[str, list[str]] = {}
    for r in lines:
        if r[0] != "CELL" or r[WHO] != NOT_MEASURED:
            continue
        tool = r[WHAT].split(maxsplit=1)[0]
        if tool in TOOLS and r[WHAT].startswith(f"{tool} 없음"):
            axes = need.setdefault(tool, [])
            axes += [] if r[1] in axes else [r[1]]
    return [[INSTALL_ROW, tool, TOOLS[tool].INSTALL, " · ".join(axes)] for tool, axes in need.items()]

def finding_row(fld: Field, f: Finding) -> list[str]:
    """찾은 것 한 줄 — 짝이 있으면 ``CLONE``, 아니면 ``STD``."""
    where = f"{fld.rel(f.path)}:{f.line}"
    if f.pair:
        other = f"{fld.rel(f.pair[0])}:{f.pair[1]}-{f.pair[2]}"
        return [CLONE_ROW, f.rule, f"{where}-{f.end}", other, f.text]
    return [STD_ROW, f.rule, where, f.text]


def picked(fld: Field, found: list[Finding], tool: str, rules: list[str], lang: str) -> list[list[str]]:
    """도구가 찾은 것 가운데 이 칸의 몫 — 고른 규칙이고 그 언어의 대상 파일에 선 것의 줄."""
    keep = {f"{tool}:{r}" for r in rules}
    targets = set(fld.targets)
    return [finding_row(fld, f) for f in found if f.rule in keep and f.path in targets and LANG.get(f.path.suffix) == lang]


def skipped(fld: Field, found: list[Finding], tool: str, lang: str) -> list[list[str]]:
    """도구가 읽지 못했다고 댄 그 언어의 대상 파일 — 파일마다 ``SKIP`` 한 줄(한 파일에 여러 말을 댔으면 처음 것)."""
    targets, first = set(fld.targets), {}
    for f in found:
        if f.rule == f"{tool}:{SKIPPED}" and f.path in targets and LANG.get(f.path.suffix) == lang:
            first.setdefault(f.path, f)
    return [[SKIP_ROW, tool, f"{fld.rel(p)}:{f.line}", f.text] for p, f in first.items()]


def std_cell(name: str, lang: str, cell: Std, fld: Field) -> tuple[list[list[str]], list[list[str]], bool]:
    """표준 칸 하나 — (칸 줄, 찾은 것의 줄, 넘어졌나). 문이 든 규칙은 「문」 칸만, 나머지는 도구를 불러 그 칸의 몫을 고른다. 도구가 없으면
    「못 잼」, 문의 설정 읽기나 도구가 넘어지면 「못 잼」과 ``ERROR`` 줄이다. 도구가 읽지 못한 파일은 칸 글에 그 수를 달고 ``SKIP`` 줄로 낸다."""
    label = f"{cell.tool} {' · '.join(cell.rules)}"
    try:
        holds, where = gates.holder(fld, cell.tool)
        held = [r for r in cell.rules if holds(r)]
        rest = [r for r in cell.rules if r not in held]
        found = once(fld, cell.tool, TOOLS[cell.tool].run) if rest else []
    except Absent as exc:
        return [cell_row(name, lang, NOT_MEASURED, str(exc))], [], False
    except Exception as exc:                      # 문 읽기 · 도구 · 출력 읽기 무엇이 넘어져도 이 칸만 못 잰 것이다 — 셈을 믿지 않는다
        return [cell_row(name, lang, NOT_MEASURED, label)], [[ERROR_ROW, name, f"{cell.tool}: {type(exc).__name__}: {exc}"]], True
    cells = [cell_row(name, lang, GATE, f"{cell.tool} {' · '.join(held)} — {where}")] if held else []
    if not rest:
        return cells, [], False
    label = f"{cell.tool} {' · '.join(rest)}"
    rows, skips = picked(fld, found, cell.tool, rest, lang), skipped(fld, found, cell.tool, lang)
    if skips:
        label += f" · 못 읽은 파일 {len(skips)}"
    return cells + [cell_row(name, lang, STANDARD, label, str(len(rows)))], rows + skips, False


def table_cell(name: str, lang: str, cell: Elsewhere | Nobody) -> list[str]:
    """표가 도구 없이 정한 칸 — 다른 축이 드나, 읽는 표준 도구가 없나."""
    if isinstance(cell, Elsewhere):
        return cell_row(name, lang, ELSEWHERE, f"{cell.axis} — {cell.note}")
    return cell_row(name, lang, NOT_MEASURED, cell.why)


def addition(name: str, mod: ModuleType, fld: Field, langs: list[str]) -> tuple[list[list[str]], list[list[str]], bool]:
    """더하기 손가락 하나 — (칸 줄, 그 손가락의 줄, 넘어졌나). 넘어지면 그 손가락이 읽는 말은 다 「못 잼」 이다."""
    try:
        got = mod.run(fld)
    except Exception as exc:                      # 한 손가락이 넘어져도 축의 다른 칸은 낸다 — 넘어진 것은 못 잰 것으로 댄다
        why = f"넘어졌다 — {type(exc).__name__}"
        cells = [cell_row(name, lang, NOT_MEASURED, f"{mod.__name__} — {why}") for lang in langs if lang in mod.READS]
        return cells, [[ERROR_ROW, name, f"{mod.__name__}: {type(exc).__name__}: {exc}"]], True
    unread = {r[1]: r[2] for r in got if r[0] == UNREAD_ROW}
    cells = [cell_row(name, lang, NOT_MEASURED, f"{mod.__name__} — {unread[lang]}") if lang in unread
             else cell_row(name, lang, ADDED, f"{mod.__name__} — {job(mod)}") for lang in langs if lang in mod.READS]
    return cells, [r for r in got if r[0] != UNREAD_ROW], False


def run(name: str, fld: Field, adds: tuple[ModuleType, ...] = ()) -> tuple[list[list[str]], list[list[str]], bool]:
    """축 하나 — (칸 줄, 그 밖의 줄, 넘어졌나). ``adds`` 는 이 축에 붙은 우리 더하기 손가락(``run(마당)`` · ``READS`` 언어를 낸다)."""
    ax = AXES[name]
    langs = [lang for lang in present(fld) if lang in ax.langs]
    cells, rows, broke = [], [], False
    for lang in langs:
        cell = ax.std.get(lang)
        if isinstance(cell, Std):
            c, r, b = std_cell(name, lang, cell, fld)
        else:
            c, r, b = ([table_cell(name, lang, cell)] if cell else []), [], False
        cells, rows, broke = cells + c, rows + r, broke or b
    for mod in adds:
        c, r, b = addition(name, mod, fld, langs)
        cells, rows, broke = cells + c, rows + r, broke or b
    read = {c[2] for c in cells}
    cells += [cell_row(name, lang, NOT_MEASURED, UNREAD) for lang in langs if lang not in read]
    return cells, rows, broke
