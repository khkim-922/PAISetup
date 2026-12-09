"""주석과 단위 글에 선 이력 줄(날짜 · 이슈 번호 · 결정 번호 · 커밋 해시 · 「옛」 꼴)을 센다.

자는 「주석 · 다시 쓰는 글은 지금 상태만 든다 — 경위는 커밋 · 결정 기록이 든다」 이다.
줄 — 갈래마다의 뜻과 칸은 ``COLS`` 가 든다(훑기가 ``COLS`` 줄로 찍는다).
대상: 주석은 대상 코드 파일의 주석 · 머리 글. 글은 코드가 든 단위의 글(스킬 묶음이면 ``SKILL.md`` · ``references/*.md``, 아니면 단위 안의
``*.md``) — 펜스 코드 블록 안은 안 본다. 빌린 판을 대는 글(``SOURCES.md``)의 줄은 갈래를 ``출처`` 로 단다 — 빌린 판을 커밋 해시로 대는
것은 시키는 꼴이라 이력과 갈라 읽는다.
못 보는 것: 낱말 없이 이력을 말하는 문장(「A 를 B 로 바꿨다」), 잰 값(숫자만으로는 이력과 계약을 못 가른다), 코드 줄 안의 문자열.
"""
from __future__ import annotations

import re
from collections import Counter

from control import Control, no_rows, row_with
from source_text import comment_lines
from sweep_base import Field

COLS = {   # 이 손가락이 내는 줄의 갈래 → 뜻과 칸 — 훑기가 COLS 줄로 찍는다
    "HIST": "자리 · 갈래(주석 · 글 · 출처) · 걸린 꼴들 · 줄 글",
    "FILE": "파일 · 갈래 · 줄 수 — 많은 차례로",
    "SUMMARY": "꼴마다 수 · 줄 수와 갈래마다의 수 · 파일 수",
}

READS = ("py", "js", "sh", "ps1")
ASIDE = ("FILE", "SUMMARY")   # 셈 줄 — 축 머리는 ``HIST`` 만 센다

SOURCES_DOC = "SOURCES.md"
PATTERNS = {
    "날짜": r"\b20\d\d-\d\d(?:-\d\d)?\b|\b\d{1,2}월\s?\d{1,2}일",
    "이슈": r"(?<![\w&])#\d{2,4}\b|이슈\s?#?\d{2,4}\b|issue\s?#?\d+",
    "결정": r"결정\s?\d{3,4}\b|\(\s?0\d{3}\s?[)·,]|\bADR[- ]?\d+|decision\s\d{3,4}",
    "해시": r"[`(]([0-9a-f]{7,10})[`)]",
    "옛꼴": r"(?<![가-힣])옛(?:\s|날|판|길|꼴|이름|자리)|예전|이전 판|했더니|previously|formerly|used to\b|no longer|\bwas changed",
}
COLOR_LINE = re.compile(r"background|color|border|fill|stroke|rgb|색")   # ``#000`` 같은 색 값은 이슈 번호가 아니다
COMPILED = {k: re.compile(v, re.I if k == "옛꼴" else 0) for k, v in PATTERNS.items()}


def hits(line: str) -> list[str]:
    """그 줄에 걸린 꼴들 — 해시는 숫자와 글자를 함께 든 것만, 색 값 줄의 ``#숫자`` 는 이슈로 안 센다."""
    out = []
    for k, rx in COMPILED.items():
        for m in rx.finditer(line):
            if k == "해시" and not (re.search(r"\d", m.group(1)) and re.search(r"[a-f]", m.group(1))):
                continue
            if k == "이슈" and COLOR_LINE.search(line):
                continue
            out.append(k)
            break
    return out


def run(fld: Field) -> list[list[str]]:
    """이력 줄 · 파일마다의 수 · 합계."""
    rows: list[list[str]] = []

    def add(path_rel: str, line: int, kind: str, text: str) -> None:
        got = hits(text)
        if got:
            rows.append(["HIST", f"{path_rel}:{line}", kind, ",".join(got), fld.snippet(text)])
    for f in fld.targets:
        found = comment_lines(fld.read(f), f.suffix)
        for i in sorted(found):
            add(fld.rel(f), i, "주석", found[i])
    for unit in sorted({fld.owner(f) for f in fld.targets}):
        for doc in fld.unit_docs(unit):
            fence = False
            for i, ln in enumerate(fld.read(doc).splitlines(), 1):
                if ln.lstrip().startswith("```"):
                    fence = not fence
                    continue
                if not fence:
                    add(fld.rel(doc), i, "출처" if doc.name == SOURCES_DOC else "글", ln)
    per_file = Counter((r[1].rsplit(":", 1)[0], r[2]) for r in rows)
    out = rows + [["FILE", r, kind, str(n)] for (r, kind), n in sorted(per_file.items(), key=lambda x: (-x[1], x[0]))]
    by = Counter(k for r in rows for k in r[3].split(","))
    kinds = Counter(r[2] for r in rows)
    out.append(["SUMMARY", " · ".join(f"{k} {v}" for k, v in sorted(by.items())),
                f"줄 {len(rows)} (주석 {kinds['주석']} · 글 {kinds['글']} · 출처 {kinds['출처']})", f"파일 {len(per_file)}"])
    return out


CONTROLS = [
    Control("+ 주석의 날짜", "history/pos", row_with("HIST", "stamped.py", "주석", "날짜")),
    Control("+ 주석의 이슈 번호", "history/pos", row_with("HIST", "stamped.py", "주석", "이슈")),
    *(Control(f"+ {name} 의 줄 주석에 선 날짜", "history/pos", row_with("HIST", name, "주석", "날짜"))
      for name in ("stamped.js", "stamped.sh", "stamped.ps1")),
    Control("+ 단위 글의 「옛 판」", "history/pos", row_with("HIST", "README.md", "글", "옛꼴")),
    Control("- 색 값(#000) · 코드 줄의 날짜 글 · 지금 꼴 주석은 안 건다", "history/neg", no_rows("HIST")),
]
