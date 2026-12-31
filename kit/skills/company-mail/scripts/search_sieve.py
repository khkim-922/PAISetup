"""찾은 줄을 보낸 분과 날짜로 거른다 — 한글 이름이면 주소록에서 그 사람의 영문 이름 · 주소까지 견주고, 주소면 주소로만 가른다. 때를 모르는 줄은 숨기지 않는다."""

from __future__ import annotations

import datetime
import re

import ep_command as EP_COMMAND
from mail_args import company_of
from mail_stop import EXIT_CONFIG, Stop, from_ep
from mail_sweep import since_time


def seoul_stamp(found_date: str, form: str = "%Y%m%dT%H%M%S") -> str:
    """검색 줄의 시각(UTC ``YYYYMMDDTHHMMSS,cc Z``)을 서울 시각 ``form`` 꼴로 — 기본은 보기 줄의 정렬 칸(``date_sort``)과 견줄
    ``YYYYMMDDTHHMMSS``. 못 읽으면 빈 글자."""
    try:
        at = datetime.datetime.strptime(found_date[:15], "%Y%m%dT%H%M%S").replace(tzinfo=datetime.timezone.utc)
    except ValueError:
        return ""
    return at.astimezone(EP_COMMAND.SEOUL).strftime(form)


def bound_time(text: str, flag: str, *, end: bool = False) -> str:
    """--since · --until 의 글 → 보기의 시각 꼴(``YYYY-MM-DD HH:MM:SS`` · 서울). 날짜만 주면 그날의 처음(``end`` 면 끝)이다.
    꼴이 아니면 짐작하지 않고 멈춘다."""
    raw = (text or "").strip()
    if EP_COMMAND.DATE_FORM.fullmatch(raw):
        try:
            day = EP_COMMAND.date_of(raw, f"{flag} 는")
        except EP_COMMAND.Stop as exc:
            raise from_ep(exc) from exc
        return f"{day.isoformat()} {'23:59:59' if end else '00:00:00'}"
    try:
        return since_time(raw)
    except Stop as exc:
        raise Stop(EXIT_CONFIG, f"{flag} 는 「YYYY-MM-DD」 나 「YYYY-MM-DD HH:MM」 꼴의 서울 날짜 · 시각이다: {raw!r}. "
                                f"다음: {EP_COMMAND.today_word()}이니 거기서 세어 준다", stepped=True) from exc


class SenderMatch:
    """보낸 분 거르기 — 사람이 준 말(``said``)과, 주소록에서 그 이름이 꼭 같은 사람들의 영문 이름 · 주소를 함께 견준다. 메일의 보낸
    분 칸은 한글 이름 대신 영문 이름만 들기도 해서, 준 글자만 견주면 그 사람의 메일을 못 찾는다. 대소문자 · 영문 이름의 낱말 차례는
    안 가린다(``Haneul Seo`` · ``Seo Haneul``). 주소를 주면(``addr``) 주소로만 가른다 — 이름은 주소가 안 온 줄을 미리 거르는 데만 쓴다."""

    def __init__(self, said: str, people=(), note: str = ""):
        self.said = said.strip()
        self.addr = self.said.casefold() if "@" in self.said else ""
        self.people = list(people)
        self.note = note           # 주소록에 못 물었을 때 그 까닭 — 준 글자로만 견줬다
        self.keys = list(dict.fromkeys(k for k in [self.said.casefold()]
                                       + [x.strip().casefold() for p in self.people for x in (p.name_eng, p.email)] if k))

    def hits(self, *parts: str) -> bool:
        """준 칸들의 글에 견줄 말 하나가 들었나 — 대소문자를 안 가리고, 여러 낱말인 말은 낱말 차례도 안 가린다."""
        hay = "\n".join(x or "" for x in parts).casefold()
        words = set(re.split(r"[\s,.]+", hay))
        return any(k in hay or (" " in k and set(k.split()) <= words) for k in self.keys)

    def named(self, name: str, eng: str) -> bool:
        """그 이름이 주소록에서 찾은 사람의 이름(한글 · 영문)인가."""
        return any(x and x.casefold() in (p.name.strip().casefold(), p.name_eng.strip().casefold())
                   for p in self.people for x in ((name or "").strip(), (eng or "").strip()))

    def holds(self, *parts: str) -> bool:
        """찾는 주소가 그 줄의 칸에 들었나 — 밖의 꼴로 온 줄은 이름 칸에 「이름 <주소>」 째 든다."""
        return any(self.addr in (x or "").casefold() for x in parts)

    def maybe(self, name: str, eng: str, addr: str = "") -> bool:
        """주소를 채우기 앞의 거르기 — 주소로 찾는데 그 줄에 주소가 없으면, 주소록의 그 사람 이름과 같은 줄을 남기고 주소록에 없는 주소면
        다 남긴다(뒤에 ``sure`` 가 가른다)."""
        if not self.addr:
            return self.hits(name, eng, addr)
        return self.holds(name, eng, addr) or (not addr and (self.named(name, eng) or not self.people))

    def sure(self, name: str, eng: str, addr: str = "") -> bool:
        """주소를 채운 뒤의 거르기 — 끝내 주소를 모르는 줄은 주소록의 그 사람 이름과 같을 때만 남긴다."""
        if not self.addr:
            return self.hits(name, eng, addr)
        return self.holds(name, eng, addr) or (not addr and self.named(name, eng))

    def word(self) -> str:
        """무엇으로 견줬나 — 사람 말로."""
        more = [" · ".join(x for x in (p.name_eng, p.email, "퇴직" if p.retired else "") if x) for p in self.people]
        return f"「{self.said}」" + (f"(주소록의 그 사람 — {' / '.join(more)})" if more else "")


def sender_match(args, box, inbox) -> SenderMatch | None:
    """--from → 보낸 분 거르기. 주소가 아니면 주소록에 그 이름을 물어 이름이 꼭 같은 사람들을 함께 견준다(재직하는 분이 없을 때만 퇴직한 분) — 못 물으면 준
    글자로만 견주고 그 까닭을 든다(못 찾았을 때 다음 걸음이 그 까닭을 댄다). 주소면 그 주소의 사람을 물어 이름을 안다 — 검색 줄 · 폴더
    줄에는 주소가 없다."""
    said = (args.sender or "").strip()
    if not said:
        return None
    try:
        if "@" in said:
            return SenderMatch(said, [p for p in box.find_exact(said, company_of(args)) if p.email.casefold() == said.casefold()])
        found = box.find_people(said, company_of(args))
    except inbox.SessionExpired:
        raise
    except inbox.MailboxError as exc:
        return SenderMatch(said, note=f"주소록에 못 물어 「{said}」 글자 그대로만 견줬다({exc})")
    named = [p for p in found if said in (p.name.strip(), p.name_eng.strip())]
    return SenderMatch(said, [p for p in named if not p.retired] or named)


def search_bounds(args) -> tuple[str, str]:
    """--since · --until → 보기의 시각 꼴(``bound_time``) — (처음, 끝), 안 준 쪽은 빈 글자. 세션 앞의 거름과 찾기 손이 이 한 자리로 셈한다."""
    return (bound_time(args.since, "--since") if args.since else "",
            bound_time(args.until, "--until", end=True) if args.until else "")


def in_bounds(stamp: str, lo: str, hi: str) -> bool:
    """서울 시각 ``stamp``(``YYYY-MM-DD HH:MM:SS``)가 찾는 범위(``search_bounds`` 의 처음 · 끝 — 빈 글자면 그쪽은 열렸다) 안인가. 시각을
    모르는 줄(빈 글자)은 늘 든다 — 찾는 사람에게 숨은 메일은 아무도 모르는 해이고, 더 든 한 줄은 보인다. 낱말 검색 · 색인 밖 새 메일 ·
    낱말 없는 찾기가 이 한 자로 가른다."""
    return not stamp or ((not lo or stamp >= lo) and (not hi or stamp <= hi))
