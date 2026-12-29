"""검토서 화면에 무엇이 어떤 차례로 서나를 정해 그린다 — 결론 · 걸리는 것 · 받치는 것 · 정하실 길 · 물으실 말 · 알고 계실 것 · 확인한 범위이고, 근거는 접어 두며 못 대 본 것에는 「미확인」을 단다."""

from __future__ import annotations

import dataclasses
import re

from paper_text import BOLD, HEAD, POINT, Group, block, groups, sourced, words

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


# ── 그리기 ─────────────────────────────────────────────────────────────────

def said(p: Point) -> str:
    """왜 그런지의 글."""
    return "".join(f"<p>{words(x)}</p>" for x in p.said)


def grounds(p: Point) -> str:
    """접어 두는 것 — 근거와, 달리 보는 쪽의 말."""
    rows = [(k, v) for k, v in p.fields if k in FOLDED]
    tags = [f'<b class="tag">{FOLDED[k]}</b>' if n == 0 or rows[n - 1][0] != k else "" for n, (k, _) in enumerate(rows)]
    return "".join(f"<p>{t}{(sourced if k in (OUT, OTHER) else words)(v)}</p>" for t, (k, v) in zip(tags, rows)) + "".join(block(*g) for g in p.rest)


def fold(top: str, mark: str, why: str) -> str:
    """접힌 한 칸 — 화면의 접는 자리는 다 이 꼴이다. 접을 것이 없으면 글만 선다."""
    small = f" <small>{mark}</small>" if mark else ""
    return f'<details><summary>{top}{small}</summary><div class="why">{why}</div></details>' if why else f"<p>{top}{small}</p>"


def weighed(p: Point) -> str:
    """걸리는 것 · 받치는 것 — 까닭까지 선다. 물으실 말은 한자리(`asks`)에 모인다."""
    why = grounds(p)
    return f'<h3>{words(p.head)}</h3>{said(p)}{fold("근거", p.doubt(), why) if why else ""}'


def lines_of(p: Point, name: str, css: str) -> str:
    """이름 붙은 줄들의 글."""
    return "".join(f'<p class="{css}">{words(x)}</p>' for x in p.of(name))


def ask(p: Point, whole: bool) -> str:
    """물으실 말 하나 — 물음 · 어떤 답이면 어떻게. `whole` 이면 왜 묻나도 여기 접힌다(걸리는 것 · 받치는 것의 까닭은 제 칸에 서 있다)."""
    if not p.of(ASK):
        return f"<li>{fold(words(p.head), p.doubt(), said(p) + grounds(p))}</li>"
    why = fold(words(p.head), p.doubt(), said(p) + grounds(p)) if whole else ""
    return f'<li>{lines_of(p, ASK, "ask")}{lines_of(p, THEN, "then")}{why}</li>'


def asks(r: Review) -> str:
    """보고한 분께 하실 말을 한자리에 — 걸리는 것 · 받치는 것의 물음, 그 뒤가 저 혼자 선 물음이다."""
    got = [ask(p, name == ALSO) for name in POINTED if name != KNOW for p in r.points.get(name, []) if name == ALSO or p.of(ASK)]
    return f'<ol class="asks">{"".join(got)}</ol>' if got else ""


def line(p: Point) -> str:
    """한 줄로 서는 것 — 누르시면 나머지가 펴진다."""
    return f'<li>{fold(words(p.head), p.doubt(), said(p) + lines_of(p, ASK, "ask") + lines_of(p, THEN, "then") + grounds(p))}</li>'


def row(name: str, inner: str, css: str = "") -> str:
    """이름 하나와 그 내용 — 화면의 한 칸. 내용이 없으면 안 선다."""
    return f'<section class="row {css}"><h2>{words(name)}</h2><div>{inner}</div></section>' if inner else ""


def named(r: Review) -> tuple[str, str]:
    """무슨 보고의 검토서인가 — (보고 이름, 나머지). 결론 아래 첫 줄이 「보고 이름 · 보고한 분 · 정하실 것」 이다. 없으면 빈 글 둘."""
    first = next((" ".join(lines) for kind, lines in r.top if kind == "para"), "")
    name, _, rest = first.partition(" · ")
    return name, rest


def hero(r: Review) -> str:
    """머리 — 이 글이 무엇인가. 보고 이름이 제목이고, 결론은 그 아래 첫 칸이 든다."""
    name, rest = named(r)
    kind = "<p>보고 검토서</p>" if name else ""
    return f'<header>{kind}<h1>{words(name or "보고 검토서")}</h1>{f"<p>{words(rest)}</p>" if rest else ""}</header>'


def draw(r: Review) -> str:
    """Review → `<main>` 안의 HTML."""
    plain = {n: "".join(block(*g) for g in got) for n, got in r.plain.items()}
    known = "".join(map(line, r.points.get(KNOW, [])))
    first = next((g for g in r.top if g[0] == "para"), None)
    out = [hero(r), row("결론", f'<p class="verdict">{words(r.title)}</p>' + "".join(block(*g) for g in r.top if g is not first)),
           row("걸리는 것", "".join(map(weighed, r.points.get(TURN, []))), "turn"),
           row("받치는 것", "".join(map(weighed, r.points.get(HOLD, [])))),
           row("정하실 길", plain.get(WAYS, "")),
           row("물으실 말", asks(r)),
           row(KNOW, f"<ul>{known}</ul>" if known else ""),
           *(row(n, got) for n, got in plain.items() if n not in (WAYS, RANGE, LEFT))]
    if RANGE in plain:                                   # 멀쩡한 보고면 무엇을 대 봤나가 곧 믿으실 까닭이라 펴 둔다
        out.append(row("확인한 범위", fold(RANGE, "", plain[RANGE]) if TURN in r.points else plain[RANGE]))
    return '<article class="points">\n' + "\n".join(x for x in out if x) + "\n</article>"


def bare(text: str) -> str:
    """굵게 표시를 뗀 글."""
    return BOLD.sub(r"\1", text)


def questions(r: Review) -> list[str]:
    """카드에 옮길 물음 — 첫 물음은 화면의 「물으실 말」에서도 첫째다."""
    return [bare(x) for name in POINTED for p in r.points.get(name, []) for x in p.of(ASK)]
