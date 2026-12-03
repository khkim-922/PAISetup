"""biome 한 판 — 표가 biome 에 맡긴 규칙만 켠 설정으로 대상 JS 에 한 번 돌린 찾은 것.

설정은 임시 마당의 뿌리에 이 판이 짓는다 — 저장소의 biome 설정은 안 읽고, 규칙의 문턱은 biome 기본값이다. 모듈 고리 규칙은 프로젝트의
파일을 다 훑어야 서서 마당 뿌리를 프로젝트 뿌리로 쓴다. 찾은 것의 규칙 이름은 ``biome:<묶음>/<규칙>`` 이다.
"""
from __future__ import annotations

import json
import re
from urllib.parse import unquote

from control import Control, row_with
from rules import rules_of
from sweep_base import Field
from tool_base import SKIPPED, Finding, Mirror, call, find_exe, mirror, once

NAME = "biome"
INSTALL = "npm install -g @biomejs/biome"  # 이 PC 에 없을 때 깔 명령 — 훑기가 INSTALL 줄로 대고, 깔지는 사람이 고른다
CONFIG = "biome.json"     # 임시 마당 뿌리에 둔다 — 고리 규칙은 설정이 선 프로젝트 뿌리 아래만 훑는다
# github 꼴 보고 한 줄 — ::warning title=lint/<묶음>/<규칙>,file=<URL 꼴 경로>,line=..,endLine=..,col=..::<말>. 읽지 못한 파일은
# title=parse 다
LINE = re.compile(r"^::\w+ title=(?:lint/(?P<rule>[^,]+)|(?P<parse>parse)),file=(?P<file>[^,]+),line=(?P<line>\d+),endLine=(?P<end>\d+)[^:]*::(?P<text>.*)$")


def config(rules: list[str]) -> dict:
    """규칙마다 기본 문턱으로 켠 설정 — 나머지 규칙 · 포매터 · 갈무리 · VCS 는 끈다."""
    groups: dict[str, dict[str, str]] = {}
    for r in rules:
        group, name = r.split("/", 1)
        groups.setdefault(group, {})[name] = "warn"
    return {"vcs": {"enabled": False}, "formatter": {"enabled": False}, "assist": {"enabled": False},
            "linter": {"enabled": True, "rules": {"preset": "none", **groups}}}


def _run(fld: Field) -> list[Finding]:
    """대상 JS 가 든 임시 마당에 biome 를 한 번 — 없으면 ``Absent``."""
    exe = find_exe("biome")
    if not any(p.suffix in (".js", ".mjs") for p in fld.targets):
        return []
    m = mirror(fld, "targets")
    (m.root / CONFIG).write_text(json.dumps(config(rules_of(NAME))), encoding="utf-8")
    r = call([exe, "lint", "--reporter=github", "--colors=off", "--max-diagnostics=none", "."], cwd=m.root, ok=(0, 1))
    out = parse(r.stdout, m)
    if r.returncode and not out:
        raise RuntimeError(f"biome 가 {r.returncode} 로 졌는데 찾은 줄이 없다 — {' / '.join(r.stderr.strip().splitlines()[-3:])}")
    return out


def parse(stdout: str, m: Mirror) -> list[Finding]:
    """biome 의 github 꼴 보고 줄 → 찾은 것 — 자리는 URL 꼴이라 풀어 되돌린다. 읽지 못한 파일(파싱 오류)은 그 파일 하나에
    ``biome:skipped`` 한 줄."""
    out, unread = [], set()
    for raw in stdout.splitlines():
        hit = LINE.match(raw)
        path = m.back(unquote(hit["file"])) if hit else None
        if path is None:
            continue
        if hit["parse"]:
            if path not in unread:
                unread.add(path)
                out.append(Finding(path, int(hit["line"]), f"{NAME}:{SKIPPED}", hit["text"].strip()))
            continue
        out.append(Finding(path, int(hit["line"]), f"{NAME}:{hit['rule']}", hit["text"].strip(), int(hit["end"])))
    return out


def findings(fld: Field) -> list[Finding]:
    """biome 가 찾은 것 — 한 판에 한 번 돈다."""
    return once(fld, NAME, _run)


CONTROLS = {
    "unused": [
        Control("+ unused.js 는 안 쓴 변수를 든다", "unused/pos", row_with("STD", "biome:correctness/noUnusedVariables", "unused.js"), NAME),
        Control("+ broken.js 는 파싱 오류라 biome 가 못 읽은 파일로 선다", "unused/unread", row_with("SKIP", NAME, "broken.js"), NAME),
    ],
    "swallow": [
        Control("+ eat.js 의 catch 는 비었다", "swallow/pos", row_with("STD", "biome:suspicious/noEmptyBlockStatements", "eat.js"), NAME),
    ],
    "complexity": [
        Control("+ tangle.js 의 sortOut 은 인지 복잡도가 기본 문턱을 넘는다", "complexity/pos",
                row_with("STD", "biome:complexity/noExcessiveCognitiveComplexity", "tangle.js"), NAME),
    ],
    "cycles": [
        Control("+ ring_a.js ↔ ring_b.js 는 서로 싣는다", "cycles/pos", row_with("STD", "biome:suspicious/noImportCycles", "ring_a.js"), NAME),
    ],
}
