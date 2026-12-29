"""「기다리는 분」 · 「답 주실 분」 · 받는 분 · 참석처럼 사람을 대는 칸을 이름 · 주소 · 덧말로 읽는다 — 사람은 주소로 가르고, 링크 없이 이름만 적힌 칸은 짐작하지 않고 사람으로 안 센다. 꼴의 원본은 스킬 폴더의 `lane.md` 「보고 글의
꼴」이다."""

from __future__ import annotations

import re
from dataclasses import dataclass

from brief_inline import LABEL, PERSON_REF, listed, plain

# 사람 — 메일 링크처럼 링크 하나가 한 분이다: 「[이름 직함](person:<주소>)」. 글은 사람이 읽는 이름, 주소는 회사 손이 낸 그분의 주소(메일
# 머리 · 주소록 그대로)라 사람을 가르는 열쇠다. 사람을 대는 칸은 이 링크들을 「 · 」로 잇고, 링크 바로 뒤 괄호가 그분의 덧말이다. 꼴이 아닌
# 칸은 쓴 글로만 서고 사람으로 안 센다 — 글을 갈라 사람을 짐작하지 않는다
PERSON_ENTRY = re.compile(rf"\[(?P<name>{LABEL}+)\]\(person:(?P<addr>{PERSON_REF})\)(?:\s*\((?P<note>[^()\n]*)\))?")
PERSON_ADDR = re.compile(r'^[^\s<>"`](?:[^<>"`\n]*[^\s<>"`])?$')   # 주소의 꼴 — 빈 글 · 앞뒤 빈칸 · 꺾쇠 · 따옴표가 없다(메일 주소 · Notes 이름)
PILLS = re.compile(r"\{!?[^{}\n]*\}")                              # 칸 끝에 붙는 표지 — 사람의 꼴을 잴 때 걷는다


@dataclass(frozen=True)
class Person:
    """사람 링크 하나 — 사람이 읽는 이름(직함까지) · 그분을 가르는 주소 · 링크 뒤 괄호의 덧말."""
    name: str
    address: str
    note: str = ""

    def said(self) -> str:
        """사람이 읽는 꼴 — 「이름 직함(덧말)」."""
        return self.name + (f"({self.note})" if self.note else "")

    @property
    def untitled(self) -> str:
        """직함을 뗀 이름."""
        return self.name.split()[0]

    def cell(self) -> str:
        """사람을 대는 칸에 적는 꼴."""
        return f"[{self.name}](person:{self.address})" + (f"({self.note})" if self.note else "")


def person_of(m: re.Match) -> Person:
    """걸린 사람 링크 → 그분."""
    return Person(" ".join(plain(m["name"]).split()), m["addr"], " ".join((m["note"] or "").split()))


def people_linked(text: str) -> list[Person]:
    """글 어디에든 단 사람 링크들 — 쓴 차례로. 칸의 꼴은 안 잰다."""
    return [person_of(m) for m in PERSON_ENTRY.finditer(text) if PERSON_ADDR.match(m["addr"])]


def people_in(value: str) -> list[Person] | None:
    """사람을 대는 칸의 값 → 사람들 — 사람 링크(뒤에 괄호 덧말 하나까지)를 「 · 」로 이은 것이고 끝의 표지({…})는 걷고 잰다. 꼴이 아니면 None."""
    got = listed(PILLS.sub("", value), PERSON_ENTRY) or []
    people = [person_of(m) for m in got if PERSON_ADDR.match(m["addr"])]
    return people if people and len(people) == len(got) and all(p.name for p in people) else None
