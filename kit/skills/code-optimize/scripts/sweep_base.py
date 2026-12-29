"""훑는 마당 — 어느 폴더를 빼고(남의 라이브러리 · 날짜 기록 · 표본) 어느 파일을 재나를 고르고, 파일마다 임자 단위와 자리를 댄다.

손가락은 이 마당(``Field``) 하나를 받아 일한다. 단위는 뿌리 바로 아래 폴더 하나씩이고 뿌리에 바로 놓인 파일은 단위 ``.`` 이다.
대상은 뿌리 아래의 코드 파일이고, 닿음을 찾는 참조 나무는 뿌리를 품은 저장소(``.git`` 이 선 가장 가까운 윗 폴더) 전체다 — 저장소
밖이면 뿌리 하나다. 두 나무 모두 ``skipped`` 가 고른 폴더(``SKIP_DIRS`` · 날짜 이름의 기록 폴더 · 표본 폴더)를 뺀다. 자리 글은 참조 나무 뿌리에서 본 경로다. 파일은 읽기만 한다.
"""
from __future__ import annotations

import os
import re
from pathlib import Path

LANG = {".py": "py", ".js": "js", ".mjs": "js", ".sh": "sh", ".ps1": "ps1"}   # 대상 코드 파일의 확장자 → 언어
LANGS = ("py", "js", "sh", "ps1")
CODE_EXT = tuple(LANG)
TEXT_EXT = CODE_EXT + (".cjs", ".json", ".conf", ".toml", ".md", ".txt", ".bat", ".cmd", ".psm1", ".psd1", ".xml", ".yml", ".yaml", ".html")
# 남의 도구(`office` · `upstream` 은 스킬 안에 든 Anthropic 공식 스킬의 상류 판) · 생성물 · 다른 작업 트리 · 문서 폴더 · 심은 표본 — 문서가 이름을 대는 것은 코드가 닿는 것이 아니고, 표본은 일부러 심은 결함이다
SKIP_DIRS = {".git", "vendor", "office", "upstream", "node_modules", "__pycache__", ".ruff_cache", ".venv", "venv", "graphify-out", "worktrees", "docs", "fixtures"}
DATED = re.compile(r"\d{4}-\d{2}-\d{2}")   # 이름이 연-월-일 꼴인 폴더(``compound`` 아래 하루치 기록) — 그날의 기록이라 코드의 현재가 아니다
SPECIMEN_SUFFIX = "_fixtures"                # 심은 표본 폴더의 이름 꼬리 — ``fixtures`` 와 같은 몫이라 같이 빼고, 자검 날에는 ``specimens`` 로 켠다
LOOSE = "."                 # 뿌리에 바로 놓인 파일의 단위
CHECK_MARK = "(검사)"       # 대상 밖 검사 파일이 경로에 단위 이름을 들면 그 단위의 검사다 — 임자 글 뒤에 붙는다
OUTSIDE = "밖:"             # 대상 밖 파일의 임자 머리 — 뒤에 참조 나무 뿌리 아래 첫 폴더가 붙는다
CHECK_DIRS = {"_check", "tests", "test", "__tests__"}
CHECK_NAME = re.compile(r"^(?:test_|Test-|check_|check-)|(?:_test|\.test|\.spec)\.\w+$")
# 단위가 다른 단위에 내주는 이름 · 글의 표 — 단위 폴더에서 본 자리. 표만 든 글이라 아무 코드도 싣지 않는다
HANDOUT = Path("scripts") / "handout.py"
SNIPPET = 120              # 줄 글 칸의 가장 긴 길이


def repo_of(root: Path) -> Path:
    """뿌리를 품은 저장소 — ``.git``(폴더든 작업 트리의 파일이든)이 선 가장 가까운 윗 폴더. 없으면 뿌리 그대로."""
    for d in (root, *root.parents):
        if (d / ".git").exists():
            return d
    return root


def skipped(name: str, specimens: bool = False) -> bool:
    """훑기가 안 들어가는 폴더 이름인가 — ``SKIP_DIRS`` · 날짜 이름의 기록 폴더 · 표본 폴더(``fixtures`` · ``*_fixtures``).
    ``specimens`` 가 켜지면 표본 폴더만 들어간다(도구가 제 표본을 읽는 자검 날) — 남의 도구 · 기록 폴더는 그대로 뺀다."""
    if specimens and (name == "fixtures" or name.endswith(SPECIMEN_SUFFIX)):
        return False
    return name in SKIP_DIRS or name.endswith(SPECIMEN_SUFFIX) or bool(DATED.fullmatch(name))


def walk(top: Path, exts: tuple[str, ...], specimens: bool = False) -> list[Path]:
    """``top`` 아래에서 ``exts`` 로 끝나는 파일 — ``skipped`` 폴더는 안 들어간다."""
    out = []
    for d, dirs, files in os.walk(top):
        dirs[:] = sorted(x for x in dirs if not skipped(x, specimens))
        out += [Path(d) / f for f in sorted(files) if f.endswith(exts)]
    return out


class Field:
    """훑는 마당 하나 — 뿌리 · 참조 나무 뿌리 · 단위 · 대상 파일 · 읽은 글 · 표준 도구의 허용 목록과, 한 판 안에서 축들이 함께 쓰는 셈의
    자리(``memo``)."""

    def __init__(self, root: Path, refs: Path | None = None, allow: tuple[Path, ...] = (), specimens: bool = False):
        self.root = root.resolve()
        self.specimens = specimens                         # 표본 폴더(``fixtures`` · ``*_fixtures``)도 훑나 — 기본은 뺀다
        self.refs = (refs or repo_of(self.root)).resolve()
        self.allow = tuple(p.resolve() for p in allow)     # 표준 도구의 허용 목록 파일(vulture 꼴) — 헛줄을 그 도구의 법으로 든다
        self.skill_mode = any(self.root.glob("*/SKILL.md"))
        self.units = sorted(d.name for d in self.root.iterdir() if d.is_dir() and not skipped(d.name, specimens))
        self.targets = walk(self.root, CODE_EXT, specimens)
        self.memo: dict[str, object] = {}
        self._texts: dict[Path, str] = {}
        self._trees: dict[tuple[str, ...], list[Path]] = {}

    def read(self, path: Path) -> str:
        """파일 글 — UTF-8 로 읽고 깨진 바이트는 대체 글자로 둔다(훑기가 멈추지 않게). 한 판에 한 번만 읽는다."""
        if path not in self._texts:
            self._texts[path] = path.read_text(encoding="utf-8", errors="replace").lstrip("﻿")
        return self._texts[path]

    def tree_files(self, exts: tuple[str, ...] = TEXT_EXT) -> list[Path]:
        """참조 나무에서 ``exts`` 로 끝나는 파일."""
        if exts not in self._trees:
            self._trees[exts] = walk(self.refs, exts, self.specimens)
        return self._trees[exts]

    def rel(self, path: Path) -> str:
        """자리 글 — 참조 나무 뿌리에서 본 경로."""
        return path.relative_to(self.refs).as_posix()

    @staticmethod
    def snippet(line: str) -> str:
        """줄 글 칸 — 앞뒤 빈칸을 걷고 ``SNIPPET`` 자까지, 탭은 빈칸으로(칸 가르기를 안 깨게)."""
        return line.strip()[:SNIPPET].replace("\t", " ")

    def unit_dir(self, unit: str) -> Path:
        """단위의 폴더 — 단위 ``.`` 는 뿌리다."""
        return self.root if unit == LOOSE else self.root / unit

    def owner(self, path: Path) -> str:
        """파일의 임자 — 대상이면 단위 이름, 대상 밖 검사 파일이 경로에 단위 이름을 들면 ``<단위>(검사)``, 그 밖은 ``밖:<첫 폴더>``."""
        try:
            parts = path.relative_to(self.root).parts
        except ValueError:
            parts = None
        if parts is not None:
            return parts[0] if len(parts) > 1 else LOOSE
        outer = path.relative_to(self.refs).parts
        if self.is_check(path):
            unit = next((p for p in outer[:-1] if p in self.units), None)
            if unit:
                return unit + CHECK_MARK
        return OUTSIDE + (outer[0] if len(outer) > 1 else LOOSE)

    def is_check(self, path: Path) -> bool:
        """검사 파일인가 — 검사 폴더(``CHECK_DIRS``) 아래이거나 이름이 검사 꼴(``CHECK_NAME``)이다."""
        parts = path.relative_to(self.refs).parts
        return any(p in CHECK_DIRS for p in parts[:-1]) or bool(CHECK_NAME.search(parts[-1]))

    def unit_docs(self, unit: str) -> list[Path]:
        """단위의 글 — 스킬 묶음이면 ``SKILL.md`` 와 ``references/*.md``, 아니면 단위 안의 ``*.md``."""
        base = self.unit_dir(unit)
        if self.skill_mode:
            return [p for p in [base / "SKILL.md", *sorted((base / "references").glob("*.md"))] if p.is_file()]
        if unit == LOOSE:
            return sorted(p for p in base.glob("*.md") if p.is_file())
        return walk(base, (".md",), self.specimens)
