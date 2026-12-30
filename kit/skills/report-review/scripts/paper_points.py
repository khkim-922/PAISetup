"""검토서 화면에 무엇이 어떤 차례로 서나를 정해 그린다 — 결론 · 걸리는 것 · 받치는 것 · 정하실 길 · 물으실 말 · 알고 계실 것 · 확인한 범위이고, 근거는 접어 두며 못 대 본 것에는 「미확인」을 단다."""

from __future__ import annotations

from paper_draft import ALSO, ASK, FOLDED, HOLD, KNOW, LEFT, OTHER, OUT, POINTED, RANGE, THEN, TURN, WAYS, Point, Review, named
from paper_text import block, fold, row, sourced, words


def said(p: Point) -> str:
    """왜 그런지의 글."""
    return "".join(f"<p>{words(x)}</p>" for x in p.said)


def grounds(p: Point) -> str:
    """접어 두는 것 — 근거와, 달리 보는 쪽의 말."""
    rows = [(k, v) for k, v in p.fields if k in FOLDED]
    tags = [f'<b class="tag">{FOLDED[k]}</b>' if n == 0 or rows[n - 1][0] != k else "" for n, (k, _) in enumerate(rows)]
    return "".join(f"<p>{t}{(sourced if k in (OUT, OTHER) else words)(v)}</p>" for t, (k, v) in zip(tags, rows)) + "".join(block(*g) for g in p.rest)


def weighed(p: Point) -> str:
    """걸리는 것 · 받치는 것 — 까닭까지 선다. 물으실 말은 한자리(`asks`)에 모이고, 물음이 없으면 어떤 답이면 어떻게가 여기 선다."""
    why, then = grounds(p), "" if p.of(ASK) else lines_of(p, THEN, "then")
    return f'<h3>{words(p.head)}</h3>{said(p)}{then}{fold("근거", p.doubt(), why) if why else ""}'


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
