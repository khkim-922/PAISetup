"""검토서가 너무 길거나 약속에서 벗어났나를 잰다 — 펴지 않고 서는 글의 길이, 절마다 짚는 수, 빠진 근거 줄과 「물으실 말」, 두 눈(반대하는 눈 · 편드는 눈)이 찾았는데 안 실린 것을 고칠 말로 낸다. 두 눈의 글(`EYES`)만 읽는다."""

from __future__ import annotations

import pathlib
import re
from collections import Counter

from paper_points import ALSO, ASK, GROUNDS, HOLD, KNOW, LEFT, RANGE, SEEN, THEN, TURN, WAYS, Point, Review, bare, named

EYES = ("반대하는 눈.md", "편드는 눈.md")          # 두 눈이 제 글을 적어 두는 이름 — 자료 묶음의 「글」 폴더
FOUND = re.compile(r"^[\s>|*#-]*([RS]\d+)\b", re.M)   # 눈의 글에서 발견 하나가 서는 줄
MOST = {TURN: 1, HOLD: 1, ALSO: 3}                # 검토서의 절마다 짚을 수 있는 가장 많은 수 — 넘치면 읽는 분이 무엇이 먼저인지 다시 가르셔야 한다
PER_DECISION = (TURN, HOLD)                       # 정하실 것이 둘이면 결정마다 따로 세는 절
DECISION = re.compile(r"^\[([^\[\]]+)\]")          # 제목 머리의 결정 이름 — 「[감산 승인] …」
STANDING_AIM, STANDING_MAX = 700, 800                # 검토서에서 펴지 않고 서는 글자 수(빈칸 빼고)의 겨냥과 끝 — 몇 자 넘친 것으로 다시 쓰게 하지 않는다
STANDING_MORE = 350                               # 정하실 것이 하나 늘 때마다 느는 글


def standing_size(r: Review) -> int:
    """펴지 않고 서는 글자 수(빈칸 빼고)."""
    open_ones = [x for n in MOST for p in r.points.get(n, []) for x in (p.head, *(p.said if n != ALSO else ()), *p.of(ASK), *p.of(THEN))]
    lines = [x for g in (r.top, r.plain.get(WAYS, [])) for _, rows in g for x in rows]
    return len("".join("".join([r.title, *lines, *open_ones, *(p.head for p in r.points.get(KNOW, []))]).split()))


def tagged(p: Point) -> str:
    """제목 머리에 단 결정 이름 — 정하실 것이 하나면 안 달아 빈 글이다."""
    m = DECISION.match(bare(p.head))
    return m[1] if m else ""


def decisions(r: Review) -> dict[str, str]:
    """제목에 단 이름 → 그 결정. 보고 이름 줄의 정하실 것에 선 이름만 든다. 거기서 빈칸만 두고 이어진 이름들(「감산」 「승인」)은 한 결정의 조각이다."""
    _, _, asked = bare(named(r)[1]).partition(" · ")
    names = {x for n in PER_DECISION for p in r.points.get(n, []) if (x := tagged(p)) and x in asked}
    out: dict[str, str] = {}
    whole, end = "", 0
    for x in sorted(names, key=asked.index):
        at = asked.index(x)
        if not whole or asked[end:at].strip():
            whole = x
        out[x], end = whole, at + len(x)
    return out


def crowded(r: Review, n: str, of: dict[str, str]) -> str:
    """절 하나에 짚은 것이 넘치나."""
    ones = r.points.get(n, [])
    each = Counter(of.get(tagged(p), "") if n in PER_DECISION else "" for p in ones)
    if max(each.values(), default=0) <= MOST[n] and ("" not in each or len(each) == 1):
        return ""
    more = " 정해 달라는 것이 둘인 보고면 제목 머리마다 「[결정 이름]」 을 달아 결정마다 하나씩 세우고, 그 이름을 보고 이름 줄의 정하실 것에도 나눠 적는다" if n in PER_DECISION else ""
    return f"「{n}」에는 {MOST[n]} 개까지다 — 지금 {len(ones)} 개. 가장 무거운 것만 두고 나머지는 한 단 아래 절로 내린다.{more}"


def shape_gaps(r: Review) -> list[str]:
    """글의 꼴에서 벗어난 데."""
    of = decisions(r)
    out = [x for n in MOST if (x := crowded(r, n, of))]
    out += [f"「{n}」 절이 약속대로가 아니다 — 절 이름은 적힌 그대로 쓰고, 짚은 것마다 「###」 제목을 단다" for n in r.plain if n not in (WAYS, RANGE, LEFT)]
    for name, ones in r.points.items():
        out += [f"「{bare(p.head)}」에 근거의 줄({' · '.join(GROUNDS)})이 없다" for p in ones if not any(p.of(k) for k in GROUNDS)]
        out += [f"「{bare(p.head)}」에 「{ASK}」 줄이 없다" for p in ones if name in (TURN, ALSO) and not p.of(ASK)]
    size = standing_size(r)
    more = STANDING_MORE * max(0, len(set(of.values())) - 1)
    if size > STANDING_MAX + more:
        out.append(f"펴지 않고 서는 글이 {size} 자다 — {STANDING_AIM + more} 자쯤으로. 앞에서 한 말을 걷고, 무게가 가벼운 것은 「{KNOW}」 로 내린다")
    return out


def lost(text: str, folder: pathlib.Path) -> list[str]:
    """두 눈의 발견 가운데 검토서가 어디에도 안 실은 것. 눈의 글이 없으면 그것을 말한다."""
    kept = {x for m in SEEN.finditer(text) for x in re.findall(r"[RS]\d+", m[1])}
    out = []
    for name in EYES:
        if not (folder / name).is_file():
            out.append(f"눈의 글이 없다 — {(folder / name).as_posix()}. 그 눈이 돌려준 글을 고치지 말고 거기에 둔다")
            continue
        found = dict.fromkeys(FOUND.findall((folder / name).read_text(encoding="utf-8-sig")))
        gone = [x for x in found if x not in kept]
        if gone:
            out.append(f"「{name}」의 {' · '.join(gone)} 이 어디에도 없다 — 실은 줄 끝에 {{R5 S2}} 꼴로 번호를 하나씩 달거나, 「{LEFT}」 에 까닭을 적는다")
    return out
