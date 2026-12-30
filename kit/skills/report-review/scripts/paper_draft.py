"""지은 검토서의 글을 결론 · 절 · 짚은 것과 그 근거 줄로 풀어 읽는다 — 절의 이름, 줄 앞에 다는 이름(물으실 말 · 자료 · 바깥 · 미확인 …), 어떤 줄이 「미확인」이 되나, 카드에 옮길 물음의 차례가 여기서 정해진다. 쓰는 약속은 `SKILL.md` 가 든다."""

from __future__ import annotations

import dataclasses
import re

from paper_text import BOLD, HEAD, NAMED, POINT, Group, groups

TURN, HOLD, WAYS, ALSO, KNOW, RANGE, LEFT = ("결정이 갈리는 곳", "결정을 받치는 곳", "이렇게 정하실 수 있습니다", "함께 물으실 것", "알고 계실 것", "대 본 것과 못 본 것",
                                               "싣지 않은 것")
POINTED = (TURN, HOLD, ALSO, KNOW)               # 짚은 것(`###`)이 드는 절 — 물음은 화면에서도 카드에서도 이 차례다
ASK, THEN, FILE, OUT, GUESS, OPEN, OTHER = "물으실 말", "이 답이면", "자료", "바깥", "미확인", "아직 모르는 것", "달리 보면"
GROUNDS = (FILE, OUT, GUESS)                         # 근거의 갈래 — 어디까지 믿으실 수 있나가 여기서 나온다
FOLDED = {FILE: "자료에서", OUT: "회사 밖 자료에서", GUESS: "확인 안 된 것", OPEN: OPEN, OTHER: OTHER}   # 펴면 서는 줄의 이름
FIELD = re.compile(rf"^\**({'|'.join((ASK, THEN, *FOLDED))})\**\s*[:：]\**\s*(.+)$")   # 이름을 굵게 적어도 그 이름이다
SEEN = re.compile(r"\s*\{([^{}]*\b[RS]\d+[^{}]*)\}")   # 두 눈의 어느 발견을 실었나 — 맞춰 보는 표시라 화면에는 안 선다


@dataclasses.dataclass
class Point:
    """짚은 것 하나 — 한 문장 · 그 까닭의 글 · 이름 붙은 줄들 · 이름 붙은 줄 뒤에 온 덩이(표 따위)."""
    head: str
    said: list[str] = dataclasses.field(default_factory=list)
    fields: list[tuple[str, str]] = dataclasses.field(default_factory=list)
    rest: list[Group] = dataclasses.field(default_factory=list)

    def of(self, name: str) -> list[str]:
        """그 이름의 줄들."""
        return [v for k, v in self.fields if k == name]

    def doubt(self) -> str:
        """대 보지 못한 것에 기대나 — 자료나 바깥에서 본 것뿐이면 빈 글(무엇에서 봤나는 펴면 선다)."""
        kinds = {k for k, _ in self.fields if k in GROUNDS}
        return "" if GUESS not in kinds else "일부 미확인" if len(kinds) > 1 else GUESS


@dataclasses.dataclass
class Review:
    """검토서 한 장 — 결론 · 그 아래 글 · 절마다 짚은 것이나 덩이들(적힌 차례)."""
    title: str
    top: list[Group]
    points: dict[str, list[Point]]
    plain: dict[str, list[Group]]


def read(text: str) -> Review:
    """검토서 글 → Review. 약속에 없는 절도 잃지 않고 `plain` 에 든다."""
    got = Review("", [], {}, {})
    name, point = "", None
    for kind, lines in groups(SEEN.sub("", text)):
        level, words_ = HEAD.match(lines[0]).groups() if kind == "head" else ("", "")
        if len(level) == 1 and not got.title:
            got.title = words_.strip()
        elif len(level) in (1, 2):                   # 둘째 `#` 는 약속에 없는 절로 선다
            name, point = words_.strip(), None
        elif level and name in POINTED:
            point = Point(words_.strip())
            got.points.setdefault(name, []).append(point)
        elif point is None:
            (got.plain.setdefault(name, []) if name else got.top).append((kind, lines))
        else:
            take(point, kind, lines)
    return got


def take(p: Point, kind: str, lines: list[str]) -> None:
    """짚은 것 아래 덩이 하나를 제 칸에 넣는다."""
    if kind == "para" and not p.fields:
        p.said.append(" ".join(lines))
        return
    if kind != "point":
        p.rest.append((kind, lines))
        return
    loose: list[str] = []
    for x in lines:                                  # 이름 없는 줄은 앞 근거의 이어진 글이고, 물으실 말 뒤면 물음이 아니라 접히는 글이다
        m = FIELD.match(POINT.match(x)[2])
        if m:
            p.fields.append((m[1], m[2]))
        elif p.fields and p.fields[-1][0] in FOLDED:
            p.fields.append((p.fields[-1][0], POINT.match(x)[2]))
        else:
            loose.append(x)
    if loose:
        p.rest.append((kind, loose))


def named(r: Review) -> tuple[str, str]:
    """무슨 보고의 검토서인가 — (보고 이름, 나머지). 결론 아래 첫 줄이 「보고 이름 · 보고한 분 · 정하실 것」 이다. 없으면 빈 글 둘."""
    first = next((" ".join(lines) for kind, lines in r.top if kind == "para"), "")
    name, _, rest = first.partition(" · ")
    return name, rest


def to_lay(text: str) -> str:
    """한 장에 앉힐 글 — 맞춰 보는 표시와 싣지 않은 것을 걷고, 종이에서 못 누르는 링크는 이름만 남긴다."""
    kept = re.sub(rf"^##\s+{LEFT}\s*$.*?(?=^#{{1,2}}\s|\Z)", "", SEEN.sub("", text), flags=re.M | re.S)
    return NAMED.sub(r"\1", kept).strip() + "\n"


def bare(text: str) -> str:
    """굵게 표시를 뗀 글."""
    return BOLD.sub(r"\1", text)


def questions(r: Review) -> list[str]:
    """카드에 옮길 물음 — 첫 물음은 화면의 「물으실 말」에서도 첫째다."""
    return [bare(x) for name in POINTED for p in r.points.get(name, []) for x in p.of(ASK)]
