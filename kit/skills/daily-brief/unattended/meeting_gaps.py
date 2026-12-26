"""지은 회의 한 장을 묶음의 자료에 맞대어 고칠 데를 낸다(`gaps`) — 없는 근거를 댔나, 근거를 안 달았나, 적은 숫자와 따온 글이 그 근거에 정말 있나, 셈이 맞나, 회의 이름이 걸린 메일을
말없이 빠뜨렸나, 읽는 분께 무엇을 하시라고 시켰나, 놓치기 쉬운 것이 무엇에 기대고 무엇이 있으면 풀리는지를 댔나. 회의에서 말로 옮기실 글이라 틀린 숫자 하나가 그분을 곤란하게 한다. 파일 · 망에 닿지 않는다.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from decimal import Decimal

from doubts import MADE_UP, NUMBER, SCALE_WORDS, SCALES, found, lines_of, meet, number, numbers_in, reckoned
from meeting_bundle import Bundle, day_said
from meeting_page import DEEPER, GONE, LEFT, MORE, NONE, QUIET, READING, SETTLES, SHOWN, STUCK, THINK, TRAP, WAY, Item, Line, Page
from meeting_sources import MAIL

MOST = {WAY: 7, STUCK: 3, TRAP: 3, QUIET: 4, MORE: 3, THINK: 3, GONE: 4}   # 절마다 서는 수 — 넘치면 읽는 분이 무엇이 먼저인지 다시 가르셔야 한다
GROUNDED = (WAY, STUCK, TRAP, QUIET, MORE)        # 사실을 말하는 절 — 짚은 것마다 근거가 선다
AIM, TOP = 1100, 1400                            # 펴지 않고 서는 글(빈칸 빼고)의 겨냥과 끝
TOLD = re.compile(r"[가-힣]*(?:십시오|하세요|시면 됩니다|시면 좋|셔야 (?:합|하)|시는 (?:것이|게|편이|쪽이)|권합니다|권해 드|추천합|추천드)[가-힣]*")   # 읽는 분께 시키거나 권하는 말
OURS = (READING, SETTLES, DEEPER, "")            # 비서의 줄 — 그 밖의 이름이 붙은 줄은 그분의 말이라, 그분이 권하고 시킨 것을 그대로 옮긴다
CLOCK = re.compile(r"(?<!\d)([01]?\d|2[0-3]):([0-5]\d)(?!\d)")
SMALL = re.compile(r"^(?:[1-9]|1[0-2])$")          # 단위 없이 선 작은 수 — 「1안」 · 「둘 가운데 2」 같은 차례의 말이다
SCALED = re.compile(rf"({NUMBER.pattern})\s*({SCALE_WORDS})")
MONTHS = {m: n for n, m in enumerate(("jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"), 1)}
MONTH_NAME = r"(jan(?=uary\b|\b)|feb(?=ruary\b|\b)|mar(?=ch\b|\b)|apr(?=il\b|\b)|may\b|jun(?=e\b|\b)|jul(?=y\b|\b)|aug(?=ust\b|\b)|sep(?=tember\b|t\b|\b)|oct(?=ober\b|\b)|nov(?=ember\b|\b)|dec(?=ember\b|\b))"
MONTH = re.compile(rf"\b{MONTH_NAME}[a-z]*\.?,?\s+\d{{1,4}}\b|\b\d{{1,2}}\s+{MONTH_NAME}", re.I)   # 영어 글의 달 — 「Sep 30, 2025」 「3 February」
ABROAD = {"mn": 10 ** 6, "million": 10 ** 6, "bn": 10 ** 9, "billion": 10 ** 9}
ABROAD_SCALED = re.compile(rf"({NUMBER.pattern})\s*({'|'.join(ABROAD)})\b", re.I)   # 영어 글의 크기 — 「$100mn」 은 1억이다
SCALE = re.compile(rf"\s*({SCALE_WORDS})")      # 숫자에 붙어 크기를 바꾸는 말 — 「125억」
ROUGH_BEFORE = re.compile(r"(?<![가-힣])(?:약|대략|거의|얼추)\s*$")   # 둥글린 값이라는 표지 — 숫자 앞의 말
ROUGH_AFTER = re.compile(r"\s*(?:[가-힣A-Za-z%/]{1,5}\s?){0,2}?(?:쯤|가량|정도|안팎|남짓|내외)")   # 숫자와 단위 뒤의 말
YEAR = r"(?<![\d,.])(?:19|20)\d\d"
DATES = re.compile(rf"""{YEAR}(?:-\d\d-\d\d|\.\s?\d\d?(?:\.\s?\d\d?)?)(?!\d) | {YEAR}\s?년 | (?<!\d)\d\d?월(?:\s?\d\d?일)? | (?<![\d/])\d\d?/\d\d?(?![\d/]) | (?<!\d)\d\d?:\d\d(?!\d)
    | {YEAR}(?!\d|[.,]\d|\s*(?:%|톤|원|억|만|천|달러|위안|유로|엔|명|건|개|대|통|곳|배|시간|㎥|㎡|㎏|(?:t|kg|g|m|mm|cm|km|L|kW|MW|MWh|kWh|EA|ea|USD|KRW)\b))""", re.X)   # 날과 해 — 「198일」 같은 동안은 크기다
ROUGH_MOST = Decimal("0.05")                     # 둥글린 값이 제 값에서 벗어나도 되는 몫
UNITED = re.compile(rf"단위\s*[:：]?\s*[^\s\d()\[\]]{{0,4}}?({SCALE_WORDS})")     # 표 머리의 크기 — 「(단위: 억원)」
UNIT = re.compile(r"\s*(?:%|억|만|천|원|톤|t\b|배|년|개월|월|주|일|시|분|건|명|통|곳|대|p\b|포인트)")
QUOTED = re.compile(r"[「“\"]([^「」“”\"]{6,})[」”\"]")


def gaps(b: Bundle, p: Page) -> list[str]:
    """고칠 데 — 빈 목록이면 다 맞다."""
    spots = standing_on(p)
    known = Known(b, spots)
    return list(dict.fromkeys([*misshapen(p), *steering(p), *([sized(p)] if standing(p) > TOP else []), *(x for name in p.parts if name in GROUNDED for x in unfounded(name, p.parts[name])),
                               *(x for s in spots for x in known.wrong(s)), *silent(b, p)]))


def misshapen(p: Page) -> list[str]:
    """절과 줄의 꼴이 약속과 다른 데."""
    out = [] if p.title.text else ["첫 줄에 「# 」 로 한마디가 없다"]
    out += [f"「{n}」 은 약속에 없는 절이다 — 쓸 수 있는 것: {' · '.join((*SHOWN, LEFT))}" for n in p.parts if n not in (*SHOWN, LEFT)]
    out += [f"「{n}」 에는 {most} 개까지다 — 지금 {len(p.parts[n])} 개. 가장 무거운 것만 둔다" for n, most in MOST.items() if len(p.parts.get(n, [])) > most]
    if not p.parts.get(TRAP):
        out.append(f"「{TRAP}」 절이 없다 — 맞대어 보고 없었으면 「- {NONE}: 무엇과 무엇을 맞대어 봤나」 한 줄을 둔다")
    out += [f"{TRAP} 「{short(x.head.text)}」 에 「{SETTLES}」 줄이 없다 — 무엇이 있으면 알 수 있는지 적는다. 알 길이 없으면 함정이 아니다" for x in p.parts.get(TRAP, []) if not x.none() and not x.of(SETTLES)]
    return out + [f"{name} 「{short(x.head.text)}」 이 어느 것에 딸린 줄인지 모른다 — 「### 」 머리 아래에 둔다" for name, items in p.parts.items() for x in items if x.head.named()[0] in (READING, SETTLES, DEEPER)]


def steering(p: Page) -> list[str]:
    """읽는 분께 시키거나 권하는 비서의 말."""
    return [f"{name or '한마디'} 「{short(x.text)}」 의 「{m[0]}」 — 읽는 분께 시키거나 권하는 말이다. 사실이나 해석으로 고친다" for name, x in ours(p) if (m := TOLD.search(QUOTED.sub("", x.text)))]


def sized(p: Page) -> str:
    """펴지 않고 서는 글이 얼마인가 — 겨냥(`AIM`)을 넘겼으면 맞대는 눈을 세우기 전에 줄이게 한다. 끝(`TOP`)을 넘기면 이 말이 곧 고칠 데다."""
    size = standing(p)
    return f"펴지 않고 서는 글 {size}자" + (f" — 겨냥은 {AIM}자이고 {TOP}자를 넘으면 한 장이 안 선다. 넘었거나 맞대는 눈을 아직 안 세웠으면(그 눈이 짚은 것을 더하면 더 길어진다) 되풀이한 말과 가벼운 것부터 걷는다" if size > AIM else "")


@dataclass(frozen=True)
class Spot:
    """맞댈 줄 하나 — 절 · 줄 · 기대는 근거의 번호 · 표의 칸이면 그 자리의 이름과 가로줄에서 빌린 식."""
    part: str
    line: Line
    refs: list[str]
    cell: str = ""
    lent: list[str] = field(default_factory=list)

    def at(self) -> str:
        """고칠 데를 짚는 말."""
        return f"{self.part}{f' 표의 「{short(self.cell)}」 칸' if self.cell else ''} 「{short(self.line.text)}」"


def standing_on(p: Page) -> list[Spot]:
    """맞댈 줄 전부 — 제 근거를 안 댄 줄은 그 짚은 것의 근거에 기댄다. 표는 칸마다 하나라, 옆 칸의 근거에 있는 수를 제 것으로 안 넘긴다. 줄 앞에 붙은 이름도 화면에 서는 글이라 함께 든다."""
    out = [Spot("한마디", x, x.refs or [r for t in p.top for r in t.refs]) for x in (p.title, *p.top)]
    for name, items in p.parts.items():
        for x in items:
            out += [Spot(name, line, line.refs or x.refs()) for line in (x.head, *x.said, *(v for _, v in x.subs))]
            out += [Spot(name, line, refs, at, lent) for at, line, refs, lent in x.cells()]
            out += [Spot(name, Line(who), said.refs or x.refs()) for who, said in x.subs if who not in OURS]
    return out


def ours(p: Page) -> list[tuple[str, Line]]:
    """(절, 비서의 글로 선 줄) 전부 — 저마다의 말과 「싣지 않은 것」은 뺀다."""
    return [("", x) for x in (p.title, *p.top)] + [(name, v) for name, items in p.parts.items() if name != LEFT for x in items for v in (x.head, *x.said, *(v for k, v in x.subs if k in OURS))]


def standing(p: Page) -> int:
    """펴지 않고 서는 글자 수 — 빈칸을 뺀다. 「자세히」와 「싣지 않은 것」은 접힌다."""
    lines = [p.title, *p.top]
    for name, items in p.parts.items():
        for x in items if name != LEFT else ():
            deep = x.of(DEEPER)
            lines += [v for v in x.lines() if v not in deep]
    return len("".join("".join(x.text for x in lines).split()))


def unfounded(name: str, items: list[Item]) -> list[str]:
    """근거를 안 단 짚은 것 — 놓치기 쉬운 것이 없다는 줄은 근거가 없는 것이 맞다."""
    return [f"{name} {f'「{short(x.head.text)}」' if x.head.text else '표'} 에 근거가 없다 — 줄 끝에 {{M3}} 꼴로 자료의 번호를 단다" for x in items if not (x.refs() or x.none())]


def silent(b: Bundle, p: Page) -> list[str]:
    """본 폭 안에서 회의 이름이 제목에 걸렸는데 싣지도 뺐다고 하지도 않은 메일 — 그 앞의 것은 골라 읽는 것이라, 몇 통을 읽었나만 한 장이 댄다."""
    used = p.refs()
    gone = [s for s in b.kind(MAIL) if s.named and s.text and not (s.day and s.day < b.since) and s.id not in used]
    return [f"회의 이름이 걸린 메일이 어디에도 없다 — {' · '.join(f'{s.id}({s.label})' for s in gone)}. 근거로 달거나, 「{LEFT}」 에 까닭과 함께 적는다(남에게 보이면 안 되는 것이면 까닭 없이 번호만 — 화면에 안 선다)"] if gone else []


def short(text: str) -> str:
    """고칠 줄을 짚는 말."""
    return text if len(text) <= 40 else text[:40] + "…"


class Known:
    """자료마다의 글과 그 글에 든 수 — 줄이 댄 근거의 것만 맞댄다. `spots` 는 한 장의 줄 전부다."""

    def __init__(self, b: Bundle, spots: list[Spot]):
        self.b, self.kept, self.made = b, {}, set()
        self.always = self.numbers(f"{day_said(b.meeting)} {b.made[:10]}")   # 회의의 때와 지은 날은 어느 줄에나 설 수 있다
        self.vouch([(x, self.by_eye(s.refs)) for s in spots for x in s.line.sums])

    def vouch(self, sums: list[tuple[str, bool]]) -> None:
        """선 식이 낸 값(`made`)을 모은다 — 다른 식이 받아 쓴다. 자료의 수에서 시작해 선 것에만 기대 넓히므로, 식이 제 수나 서로의 수를 받쳐 주지 못한다."""
        left = list(sums)
        while held := [x for x in left if not self.miscount(*x)]:
            left = [x for x in left if x not in held]
            self.made |= {n for x, _ in held for n in numbers_in(x.partition("=")[2])}

    def miscount(self, claim: str, by_eye: bool) -> str:
        """식 하나가 틀린 까닭 — 맞으면 빈 글."""
        return miscounted(claim, None if by_eye else self.of([])[0] | self.made)

    def by_eye(self, refs: list[str]) -> bool:
        """그림 · PDF 가 든 근거인가."""
        return any((s := self.b.of(r)) and s.by_eye() for r in refs)

    @staticmethod
    def numbers(text: str) -> set:
        """그 글의 수 — 「90억」은 9,000,000,000 이기도 하고, 시각은 「15:00」이 「3시」로도 불린다. 영어로 적힌 달과 크기도 우리말로 옮긴 수를 내고, 표 머리에 「단위: 억원」 이 섰으면 그 크기로도 낸다."""
        abroad = {number(m[1]) * ABROAD[m[2].lower()] for m in ABROAD_SCALED.finditer(text)} | {Decimal(MONTHS[(m[1] or m[2]).lower()]) for m in MONTH.finditer(text)}
        united = {n * SCALES[u] for u in set(UNITED.findall(text)) for n in numbers_in(text)}
        return numbers_in(text) | abroad | united | {number(m[1]) * SCALES[m[2]] for m in SCALED.finditer(text)} | {number(str(v)) for h, m in CLOCK.findall(text) for v in (int(h), int(h) % 12 or 12, int(m))}

    def text(self, key: str) -> str:
        """근거 하나의 글 — 부르는 이름과 머리까지."""
        s = self.b.of(key)
        return "\n".join((s.label, s.head, s.text)) if s else ""

    def of(self, refs: list[str]) -> tuple[set, set, list[str]]:
        """근거들의 (수, 둥글린 값을 댈 수, 맞댈 줄들) — 날과 해는 둥글린 값이 안 기댄다(「2,000톤쯤」 이 2026년에 걸린다)."""
        key = tuple(refs)
        if key not in self.kept:
            texts = [self.text(r) for r in refs or [s.id for s in self.b.sources]]
            self.kept[key] = (self.always.union(*map(self.numbers, texts)), set().union(*(self.numbers(DATES.sub(" ", x)) for x in texts)), lines_of("\n".join(texts)))
        return self.kept[key]

    def wrong(self, s: Spot) -> list[str]:
        """줄 하나의 어긋난 데."""
        at, line, by_eye = s.at(), s.line, self.by_eye(s.refs)
        out = self.miscited(at, s.part, line) + [f"{at} 의 셈 「{x}」 — {why}" for x in line.sums if (why := self.miscount(x, by_eye))]
        if by_eye:                                 # 그림 · PDF 의 수와 글은 맞댈 글이 없다 — 식의 셈만 본다
            return out
        numbers, sizes, rows = self.of(s.refs)
        sums = set().union(*map(numbers_in, (*line.sums, *s.lent)))
        return out + (stray(at, line, numbers | sums, sizes | sums) if s.part != LEFT else []) + unquoted(at, line, rows)

    def miscited(self, at: str, name: str, line: Line) -> list[str]:
        """자료에 없거나 아직 안 읽은 근거를 댄 데."""
        gone = [r for r in line.refs if self.b.of(r) is None]
        blank = [r for r in line.refs if (s := self.b.of(r)) and not s.text]
        out = [f"{at} 이 댄 {' · '.join(gone)} 은 자료에 없는 번호다"] if gone else []
        return out + ([f"{at} 이 댄 {' · '.join(blank)} 은 아직 안 읽은 자료다 — `more` 로 연 뒤 댄다"] if blank and name != LEFT else [])


def stray(at: str, line: Line, known: set, sizes: set) -> list[str]:
    """근거와 셈의 수(`known`)에 없고, 거기 있는 크기(`sizes`)를 둥글린 것도 아닌 수."""
    out = [m.group() for m in NUMBER.finditer(line.text) if not (fits(m, line.text) or known & {number(m.group()), sized_up(m, line.text)} or rounded(m, line.text, sizes))]
    return [f"{at} 의 {' · '.join(dict.fromkeys(out))} 이 댄 근거에 없다 — 근거를 바로 달거나, 셈한 값이면 {{셈 1100-800=300}} 꼴로 식을, 둥글린 값이면 「쯤」을 단다"] if out else []


def sized_up(m: re.Match, text: str) -> Decimal:
    """뒤에 붙은 크기까지 센 수 — 「125억」 은 12,500,000,000 이다."""
    scale = SCALE.match(text[m.end():])
    return number(m.group()) * (SCALES[scale[1]] if scale else 1)


def rounded(m: re.Match, text: str, known: set) -> bool:
    """둥글렸다고 밝힌 수(「2,200톤쯤」 · 「약 125억」)가 근거의 수를 그 자리에서 반올림한 것인가."""
    if not (ROUGH_BEFORE.search(text[:m.start()]) or ROUGH_AFTER.match(text[m.end():])):
        return False
    value = sized_up(m, text)
    return bool(value) and any(abs(value - k) <= min(last_place(value) / 2, k * ROUGH_MOST) for k in known)


def last_place(value: Decimal) -> Decimal:
    """그 수가 0 아닌 숫자로 끝나는 자리 — 2,200 은 100, 13.5 는 0.1 이다."""
    return Decimal(1).scaleb(value.normalize().as_tuple().exponent)


def unquoted(at: str, line: Line, rows: list[str]) -> list[str]:
    """근거의 줄들에 그대로 없는 따온 글."""
    return [f"{at} 의 따온 글 「{short(q)}」 이 댄 근거에 그대로 없다 — 글자 그대로 옮기거나 따옴표를 뺀다" for q in QUOTED.findall(line.text) if not found(q, rows)]


def fits(m: re.Match, text: str) -> bool:
    """근거에 안 대도 되는 수인가 — 단위 없이 선 작은 수."""
    return bool(SMALL.match(m.group())) and not UNIT.match(text[m.end():])


def miscounted(claim: str, known: set | None) -> str:
    """식 하나가 틀린 까닭 — 맞으면 빈 글. 식의 수는 다 자료나 다른 식이 낸 값(`known` — None 이면 맞댈 글이 없는 자료다)에 있어야 하고, 셈한 값은 반올림 안에서 맞아야 한다."""
    if (got := reckoned(claim)) is None:
        return "숫자와 + - * / 만으로 「식 = 값」 꼴로 적는다"
    m, left, right = got
    missing = [x for x in NUMBER.findall(m["left"]) if known is not None and number(x) not in known | MADE_UP]
    if missing:
        return f"{' · '.join(missing)} 이 자료에 없다"
    return "" if meet(left, right) else "셈이 안 맞는다"
