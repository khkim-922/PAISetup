"""다 지은 회의 한 장을 화면으로 그리고, 아뜰리에가 종이 한 장에 앉힐 글로 바꾼다 — 절마다 어떤 모양으로 서나, 해석과 「자세히」의 모양, 표, 근거 링크를 몇 개까지 펴고 몇 통부터 한 이름으로 접나가 여기서 정해진다. 쓰는 약속은
`SKILL.md` 「한 장의 꼴」이 든다. 겉은 검토서와 같은 틀(스킬 daily-brief 의 `paper_text`)이다. 근거의 번호(`{M3 F1}`)는 사람이 부르는 이름과 여는 길로 바꿔 세우고, 확인한 범위는 글이 아니라 묶음의 기록에서 짓는다."""

from __future__ import annotations

import datetime as dt
import itertools
import pathlib
import re
from dataclasses import replace
from html import escape

from letter_files import for_reader
from mail_lines import bare as bare_subject
from meeting_bundle import Bundle
from meeting_draft import DEEPER, GONE, LEFT, MORE, QUIET, READING, REFS, SETTLES, SHOWN, STUCK, THINK, TRAP, WAY, Item, Line, Page, line_of
from meeting_find import DATED, day_said, heard
from meeting_sources import BESIDE, EVENT, FILE, MAIL, MET, TALK, WEB, Source, day_word
from paper_text import HEAD, fold, framed, kind_of, row, table, words
from render_base import mail_url

MAILS = "메일"                                    # 제목이 저마다 다른 메일을 접은 이름
LINKS_MOST, SAME_LEAST = 6, 3                    # 한 줄에 풀어 세우는 근거의 수 · 넘쳤을 때 한 이름으로 접는 같은 제목의 메일의 수
PACKS = itertools.count(1)                       # 접은 근거마다의 번호 — 같은 메일들을 두 번 대도 제 목록을 연다
SHORT_MOST = 2                                   # 종이의 한 줄에 풀어 세우는 근거의 수 — 거기서는 눌러 열 것이 없어 누구의 언제 말인가만 선다
KIND, SCOPE = "회의 한 장", "확인한 범위"
SIGNED = str.maketrans({"-": "−", "*": "×", "/": "÷"})   # 화면에 서는 셈의 부호


# ── 근거 ───────────────────────────────────────────────────────────────────

def link(b: Bundle, s: Source) -> str:
    """근거 하나 — 여는 길이 있으면 링크다. 마우스를 대면 메일 제목이 선다."""
    href, title = opens(b, s), escape((s.head or s.label).split(" — ")[0], quote=True)
    return f'<a href="{escape(href, quote=True)}" target="_blank" rel="noopener noreferrer" title="{title}">{escape(s.label)}</a>' if href else f'<span title="{title}">{escape(s.label)}</span>'


def opens(b: Bundle, s: Source) -> str:
    """그 자료를 여는 길 — 메일은 웹메일, 받아 둔 첨부와 지난 회의록은 그 파일, 문서함 것은 보기 링크, 회사 밖의 쪽은 그 주소. 없으면 빈 글."""
    if s.link:
        return s.link
    if s.kind in (FILE, MET) and s.path and pathlib.Path(s.path).is_file():
        return pathlib.Path(s.path).resolve().as_uri()
    mail = s if s.kind == MAIL else b.of(s.of)
    return mail_url(b.mailbox, mail.key) if mail and b.mailbox else ""


def links(b: Bundle, found: list[Source]) -> list[str]:
    """근거들의 이름 — `LINKS_MOST` 를 넘으면 제목이 같은 메일을 한 이름으로 접고, 그래도 넘으면 남은 메일도 하나로 접는다."""
    if len(found) <= LINKS_MOST:
        return [link(b, s) for s in found]
    same: dict[str, list[Source]] = {}
    for s in found:
        same.setdefault(topic(b, s) if s.kind == MAIL else s.id, []).append(s)
    packs = {k: v for k, v in same.items() if len(v) >= SAME_LEAST}
    alone = [s for v in same.values() if len(v) < SAME_LEAST for s in v]
    mails = [s for s in alone if s.kind == MAIL]
    if len(packs) + len(alone) > LINKS_MOST and len(mails) >= SAME_LEAST:
        packs[MAILS], alone = [*packs.get(MAILS, []), *mails], [s for s in alone if s.kind != MAIL]
    return [*(pack(b, name, v) for name, v in packs.items()), *(link(b, s) for s in alone)]


def topic(b: Bundle, s: Source) -> str:
    """그 메일이 무엇인가 — 제목에서 회의 이름 · 날 · 괄호를 걷은 말. 남는 것이 없으면 「메일」이다."""
    title = DATED.sub(" ", bare_subject(s.head.split(" — ")[0]).replace(b.meeting.title, " "))
    return " ".join(re.sub(r"[\[\]()【】]", " ", title).split()).strip(" ·-:,") or MAILS


def pack(b: Bundle, name: str, mails: list[Source]) -> str:
    """메일 여럿을 한 이름으로 — 「회의 결과 51통 · 1/6~12/22」. 누르면 하나씩 여는 목록이 뜬다."""
    rows = sorted(mails, key=lambda s: s.day)
    days = [dt.date.fromisoformat(s.day) for s in rows if s.day]
    slash = lambda d: ("" if d.year == dt.date.today().year else f"{d.year}/") + f"{d.month}/{d.day}"  # noqa: E731
    span = f" · {slash(days[0])}~{slash(days[-1])}" if days else ""
    key = f"pack{next(PACKS)}"
    return (f'<button type="button" class="pack" popovertarget="{key}">{escape(name)} {len(rows)}통{span}</button>'
            f'<span class="packed" id="{key}" popover>{"".join(link(b, s) for s in rows)}</span>')


def cited(b: Bundle, line: Line) -> str:
    """줄 끝에 작은 글로 서는 근거 — 셈한 수면 그 식까지."""
    found = links(b, [s for r in dict.fromkeys(line.refs) if (s := b.of(r))])
    return f' <small class="src">{" · ".join([*found, *(escape(x.translate(SIGNED)) for x in line.sums)])}</small>' if found or line.sums else ""


def told(b: Bundle, line: Line) -> str:
    """줄 하나의 HTML."""
    return words(line.text) + cited(b, line)


def headed(b: Bundle, x: Item) -> str:
    """짚은 것의 머리 — 아래 줄들이 이미 댄 근거는 머리에 되풀이하지 않는다. 한 이름으로 접힐 만큼 많으면 다 둔다 — 빼면 접은 수와 폭이 머리의 말과 어긋난다."""
    below = {r for line in x.lines()[1:] for r in line.refs} if len(x.head.refs) <= LINKS_MOST else set()
    return told(b, Line(x.head.text, [r for r in x.head.refs if r not in below], x.head.sums))


# ── 그리기 ─────────────────────────────────────────────────────────────────

def listed(b: Bundle, items: list[Item]) -> str:
    """한 줄로 서는 것들."""
    return "<ul>" + "".join(f"<li>{told(b, x.head)}{under(b, x)}</li>" for x in items) + "</ul>"


def under(b: Bundle, x: Item) -> str:
    """머리 아래의 것 — 까닭의 글, 저마다의 말(세로줄), 비서의 해석(바탕색), 무엇이 있으면 풀리나, 표, 접히는 줄의 차례다. 세 갈래가 겉으로 갈려야 무엇이 사실인지 보인다."""
    out = [f"<p>{told(b, s)}</p>" for s in x.said]
    out += [f'<p class="side">{f"<b>{words(k)}</b> " if k else ""}{told(b, v)}</p>' for k, v in x.subs if k not in (READING, SETTLES, DEEPER)]
    out += [grid(b, x.rows)] if x.rows else []
    out += [f'<p class="read"><b>비서의 해석</b> {told(b, v)}</p>' for v in x.of(READING)]
    out += [f'<p class="then"><b>{SETTLES}</b> {told(b, v)}</p>' for v in x.of(SETTLES)]
    deep = "".join(f"<p>{told(b, v)}</p>" for v in x.of(DEEPER))
    return "".join(out) + (fold(DEEPER, "", deep) if deep else "")


def grid(b: Bundle, rows: list[str]) -> str:
    """숫자의 표 — 칸에는 수만 서고, 칸마다 댄 근거는 표 아래 한 줄에, 셈은 그 아래 접혀 선다."""
    lines = [line_of(r) for r in rows]
    refs, sums = [r for x in lines for r in x.refs], [s for x in lines for s in x.sums]
    return table([x.text for x in lines]) + (f'<p>{cited(b, Line("", refs))}</p>' if refs else "") + (fold("셈", "", "".join(f"<p>{escape(s.translate(SIGNED))}</p>" for s in dict.fromkeys(sums))) if sums else "")


def turns(b: Bundle, items: list[Item]) -> str:
    """지나온 길 — 숫자의 표가 먼저 서고, 굽이마다 때가 왼쪽에 · 무엇이 바뀌었나가 오른쪽에 선다."""
    out = "".join(grid(b, x.rows) + under(b, replace(x, rows=[])) for x in items if x.rows and not x.head.text)
    rows = [(x, *x.head.named()) for x in items if x.head.text]
    return out + ("<ol class=\"way\">" + "".join(f"<li><b>{words(when)}</b><div><p>{told(b, said)}</p>{under(b, x)}</div></li>" for x, when, said in rows) + "</ol>" if rows else "")


def weighed(b: Bundle, items: list[Item]) -> str:
    """짚은 것마다 머리 한 문장과 그 아래의 것."""
    return "".join(f"<p>따로 짚을 것을 찾지 못했습니다. {told(b, x.head.named()[1])}</p>" if x.none() else f"<h3>{headed(b, x)}</h3>{under(b, x)}" for x in items)


DRAWS = {WAY: turns, STUCK: weighed, TRAP: weighed, QUIET: listed, MORE: weighed, THINK: listed, GONE: listed}


def seats(b: Bundle) -> list[str]:
    """회의의 이름 아래 설 줄들 — 때와 곳 · 같은 때에 겹친 일정 · 모이는 분들."""
    m = b.meeting
    others = [b.call(p["name"], p.get("email", "")) for p in m.people if p["name"] not in (b.me.get("name"), m.organizer)]
    host = f"{b.call(m.organizer)}(부르신 분)" if m.organizer and m.organizer != b.me.get("name") else ""
    who = " · ".join(filter(None, [host, *others[:8]])) + (f" 외 {len(others) - 8}분" if len(others) > 8 else "")
    return [x for x in (" · ".join(filter(None, (day_said(m), m.place))), " · ".join(b.clash), who) if x]


def header(b: Bundle) -> str:
    """머리 — 회의의 이름과 그 아래 줄들."""
    return f"<header><p>{KIND}</p><h1>{escape(b.meeting.title)}</h1>{''.join(f'<p>{escape(x)}</p>' for x in seats(b))}</header>"


def scope(b: Bundle, p: Page) -> str:
    """확인한 범위 — 무엇을 보고 못 봤고 무엇을 뺐나. 번호뿐인 「싣지 않은 것」은 적으면 안 되는 자료라 화면에 안 선다."""
    left = [x for x in p.parts.get(LEFT, []) if not x.head.bare()]
    return "".join(f"<p>{escape(x)}</p>" for x in scoped(b, p)) + (f"<p><b class=\"tag\">{LEFT}</b></p>" + "".join(f"<p>{told(b, x.head)}</p>" for x in left) if left else "")


def scoped(b: Bundle, p: Page) -> list[str]:
    """무엇을 봤고 무엇을 못 봤나의 줄들 — 묶음의 기록에서 짓는다."""
    rows = [f"본 것 — {looked(b)}", f"못 연 것 — {shut}" if (shut := unopened(b, p.hidden())) else "", *map(heard, b.lost), f"이름이 비슷한 다른 채팅방은 읽지 않았습니다 — {' · '.join(b.rooms)}" if b.rooms else ""]
    return [x for x in rows if x]


def built_from(b: Bundle) -> str:
    """언제까지 온 무엇으로 지었나 — 한 구절."""
    upto = f"{day_word(dt.date.fromisoformat(b.seen[:10]))} {b.seen[11:]}까지 온 메일과 " if b.seen else ""
    return f"{upto}일정 · 문서로 지었습니다"


def looked(b: Bundle) -> str:
    """본 것을 갈래마다 센 말. 제목만 본 문서는 수만 댄다 — 다른 일의 문서 이름을 회의에 들고 들어가실 까닭이 없다."""
    mails, docs, past, web, met = b.kind(MAIL), b.docs(), sum(1 for s in b.kind(EVENT)[1:] if s.head != BESIDE), len(b.kind(WEB)), len(b.kind(MET))
    heads, read, waits = sum(1 for s in mails if not s.text and not s.lost), sum(1 for s in docs if s.text), sum(1 for s in docs if s.waits)
    days = sorted(s.day for s in mails if s.text and s.day)
    reach = "~".join(dict.fromkeys(day_word(dt.date.fromisoformat(x)) for x in (days[0], days[-1]))) if days else ""
    return " · ".join(filter(None, (f"메일 {sum(1 for s in mails if s.text)}통의 글{f'({reach})' if reach else ''}", f"제목만 본 메일 {heads}통" if heads else "", f"문서 {read}건의 글" if read else "", f"제목만 본 문서 {waits}건" if waits else "",
                                   f"지난 회의록 {met}건" if met else "", "회의 채팅방" if any(s.text for s in b.kind(TALK)) else "", f"지난 일정 {past}건" if past > 0 else "", f"회사 밖의 쪽 {web}곳" if web else "")))


def unopened(b: Bundle, hidden: set[str]) -> str:
    """열려다 못 연 것 — 번호로만 뺀 자료(`hidden`)와 거기 붙은 첨부는 이름도 안 댄다."""
    return " · ".join(f"{s.label} — {why_shut(s)}" for s in (*b.docs(), *b.kind(MAIL), *b.kind(TALK)) if s.lost and not s.waits and not {s.id, s.of} & hidden)


def why_shut(s: Source) -> str:
    """못 연 까닭을 읽으시는 분의 말로 — 손이 낸 글은 모델이 읽는 자리(`자료.md`)에만 남는다."""
    return "읽지 못했습니다" if s.kind == MAIL else s.lost if s.kind == TALK else for_reader(s.lost)


def body(b: Bundle, p: Page) -> str:
    """`<main>` 안의 HTML."""
    first = f'<p class="verdict">{words(p.title.text)}{cited(b, p.title)}</p>' + "".join(f"<p>{told(b, x)}</p>" for x in p.top)
    out = [header(b), row("한마디로", first), *(row(n, DRAWS[n](b, p.parts[n]), "turn" if n in (STUCK, TRAP) else "") for n in SHOWN if p.parts.get(n)),
           row(SCOPE, fold(built_from(b), "", scope(b, p)))]
    return '<article class="points meeting">\n' + "\n".join(x for x in out if x) + "\n</article>"


def page(b: Bundle, p: Page) -> str:
    """여는 HTML 한 장."""
    return framed(f"{b.meeting.title} — {KIND}", body(b, p))


# ── 앉힐 글 ─────────────────────────────────────────────────────────────────

def to_lay(b: Bundle, p: Page, text: str) -> str:
    """아뜰리에가 한 장에 앉힐 글 — 지은 글 그대로에 회의의 머리 줄을 세우고, 근거의 번호를 짧은 말(「노은채 12/24」)로 바꾼다. 표의 근거는 표 아래 한 줄에 모으고, 싣지 않은 것은 걷고, 확인한 범위를 끝에 단다."""
    out, under_table, shown = [], [], True
    for raw in [*text.splitlines(), ""]:
        kind = kind_of(raw)
        level, name = HEAD.match(raw).groups() if kind == "head" else ("", "")
        shown = name.strip() != LEFT if level in ("#", "##") else shown
        if under_table and kind != "row":
            out += ["", f"표의 근거{short(b, under_table)}", ""]
            under_table = []
        if not shown:
            continue
        if kind == "row":
            under_table.append(line_of(raw))
            out.append(REFS.sub("", raw))
        else:
            out.append(REFS.sub("", raw).rstrip() + ("" if level == "#" else short(b, [line_of(raw)])))
        if level == "#":                         # 한마디의 근거는 본문이 든다
            out += ["", " · ".join([b.meeting.title, *seats(b)]), ""]
    return "\n".join([*out, f"## {SCOPE}", *(f"- {x}" for x in (built_from(b), *scoped(b, p)))]) + "\n"


def short(b: Bundle, lines: list[Line]) -> str:
    """줄들의 근거를 종이에 설 짧은 말로 — `SHORT_MOST` 를 넘으면 나머지는 수만 대고, 셈한 수면 그 식까지 댄다. 근거가 없으면 빈 글."""
    names = list(dict.fromkeys(s.label for x in lines for r in x.refs if (s := b.of(r))))
    more = f" 외 {len(names) - SHORT_MOST}건" if len(names) > SHORT_MOST else ""
    said = [*filter(None, [" · ".join(names[:SHORT_MOST]) + more]), *dict.fromkeys(s.translate(SIGNED) for x in lines for s in x.sums)]
    return f" ({' · '.join(said)})" if said else ""
