"""이메일 보고에 실을 일을 고르고 줄 세운다 — 하실 일은 지난 것 · 날과 시각이 이른 것 · 날이 없는 것의 차례이고, 끝난 일과 훑고 넘긴 메일은 빼고, 조심하실 메일은 때가 적혔어도 하실 일로 안 센다. 보고 글은 창과 같이 `frame_read` 가
읽는다. 파일 · 망에 닿지 않는다."""

from __future__ import annotations

import datetime as dt
from dataclasses import dataclass

import frame_read
from brief_sections import NEWS_GROUPS, WARY, names_section
from brief_text import Report
from frame_card import NEWS, TODO
from frame_items import Place
from frame_read import Reading
from render_ink import Ink


@dataclass(frozen=True)
class Bunch:
    """하실 일의 묶음 하나 — 이름(날 · 업무의 갈래 · 사람) · 거기 드는 일 · 이름 곁의 직책 · 기한이 지난 것들인가."""
    name: str
    places: list[Place]
    title: str = ""
    late: bool = False


@dataclass
class Morning(Reading):
    """메일이 읽은 보고 하나."""

    def tab(self, name: str) -> list[Place]:
        """탭 하나에 서는 자리들 — 끝난 일과 훑고 넘긴 것은 뺀다."""
        return [p for p in self.every() if p.tab == name and p.count]

    def todo(self) -> list[Place]:
        """하실 일을 급한 차례로 — 지난 것, 날과 시각이 이른 것, 날이 없는 것. 어느 일의 것도 아닌 마감도 함께 선다. 조심하실 메일은 때가 적혔어도 하실 일이 아니다."""
        return sorted((p for p in self.tab(TODO) if not wary(p)), key=lambda p: (not p.late, p.due_day or dt.date.max, self.until(p) is None, p.due_at or dt.datetime.max))

    def until(self, p: Place) -> dt.date | None:
        """그날까지 끝내실 날 — 기한 · 마감 · 글로 적은 날. 걸린 날(`due_day`)이 약속이나 앞으로의 걸음에서 온 것이면 기한이 아니라 None 이다."""
        return p.deadline or (p.due_day if p.card is None or p.day is None else None)

    def other(self) -> list[Place]:
        """정해진 이름이 아닌 절에 선 줄들 — 무엇인지 몰라 소식으로 읽힌 것이라 하실 일이 섞였을 수 있다."""
        return [p for p in self.tab(NEWS) if p.group != NEWS and not names_section(p.group, NEWS_GROUPS)]

    def group(self, name: str) -> list[Place]:
        """소식의 묶음 하나에 선 줄들 — 머리에 덧말(「(1건)」)이 붙었어도 같은 묶음이다."""
        return [p for p in self.every() if p.tab == NEWS and names_section(p.group, name)]

    def wary(self) -> list[Place]:
        """조심하실 메일들 — 때가 적혀 하실 일의 탭에 선 것까지."""
        return [p for p in self.every() if wary(p)]


def wary(p: Place) -> bool:
    """조심하실 메일의 자리인가."""
    return names_section(p.card.sub if p.card else p.group, WARY)


def read(rep: Report, ink: Ink, now: dt.datetime) -> Morning:
    """보고 글(`rep` 를 고친다) → `Morning`. `now` 는 보고를 지은 때다."""
    return Morning(**vars(frame_read.read(rep, ink, now)))
