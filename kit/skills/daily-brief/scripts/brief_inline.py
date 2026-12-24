"""보고 글 한 줄 안의 꼴을 읽는다 — 고정 글자 · 메일 · 사람 · 방 · 결재 문서 · 절 링크 · 표지 · 굵게(`INLINE`). 맨글자(`plain`) · 첫 메일 번호(`first_unid`) ·
번호를 남긴 맨글자(`with_numbers`) · 글자로 쓴 주소의 수(`url_count`). 파일 · 망에 닿지 않는다. 꼴의 원본은 스킬 폴더의 `lane.md` 「보고 글의 꼴」이다.
"""

from __future__ import annotations

import re
from collections.abc import Callable

UNID_HEX = r"[0-9A-Fa-f]{32}"                     # 메일 번호의 꼴 — 보고 글 · 맞춤 파일 · 대화의 명령 · 창의 스크립트가 다 이 글로 짓는다
UNID = re.compile(rf"^{UNID_HEX}$")               # 메일 번호 하나 — 링크가 되는 것은 이 꼴의 번호뿐이다
APPROVAL_ID = r"[0-9A-Za-z]+\.\d+\.\d+\.\d+"        # 결재 문서 id 의 꼴 — 형제 스킬 company-approval 의 `iams.KEY`(「문서id.1.1.1」)와 같은 꼴. 창의 손은 홀로 서야 해(검사 「홀로 선다」) 그
# 원본을 못 싣는다 — 어긋나도 창 곁의 손이 보고 글에 선 id 만 넘기고 결재 손이 제 꼴로 다시 거른다
APPROVAL = re.compile(rf"^{APPROVAL_ID}$")
OVER = re.compile(r"\{!([^{}\n]{1,40})\}")         # 붉은 표지(기한 지남) — 사람별의 그 일 곁에도 단다
PILL = re.compile(r"\{!?([^{}\n]{1,40})\}")        # 표지 하나 — 붉은 것이든 회색이든

# 링크 글의 한 글자 — 대괄호 밖의 글자, 또는 속에 대괄호가 없는 대괄호 한 묶음. 메일 · 사람 · 방 · 절 링크가 다 이 꼴로 글을 읽는다
LABEL = r"(?:[^\[\]\n]|\[[^\[\]\n]*\])"
PERSON_REF = r"[^()\n]*"                          # 사람 링크의 주소 자리 — 줄 안의 링크와 사람 칸 읽기(`brief_people`)가 같은 꼴로 읽는다
SECTION_KIND = r"[a-z]+"                          # 절 링크의 종류 자리 — 줄 안의 링크와 절 머리 읽기(`brief_sections`)가 같은 꼴로 읽는다

# 줄 안의 꼴 — 왼쪽부터 먼저 걸린 것. 고정 글자는 속을 안 읽고, 링크 글과 굵게는 속을 한 번 더 읽는다
INLINE = re.compile(
    r"`(?P<code>[^`\n]+)`"
    rf"|\[(?P<label>{LABEL}*)\]\(mail:(?P<ref>[^()\s]*)\)"
    rf"|\[(?P<plabel>{LABEL}+)\]\(person:(?P<pref>{PERSON_REF})\)"
    rf"|\[(?P<rlabel>{LABEL}+)\]\(room:(?P<rref>[^()\s]*)\)"
    rf"|\[(?P<alabel>{LABEL}+)\]\(approval:(?P<aref>[^()\s]*)\)"
    rf"|\[(?P<slabel>{LABEL}+)\]\(section:(?P<sref>{SECTION_KIND})\)"
    r"|\{(?P<over>!?)(?P<pill>[^{}\n]{1,40})\}"
    r"|\*\*(?P<bold>(?:(?!\*\*).)+)\*\*"
)
URLISH = re.compile(r"(?i)\b(?:https?|ftp|file|javascript|data|vbscript|mailto):")


def url_count(text: str) -> int:
    """글에 쓴 주소(링크로 짓지 않고 글자로 두는 것)의 수."""
    return len(URLISH.findall(text))


def first_unid(text: str) -> str | None:
    """글에서 처음 걸린 메일 번호(대문자) — 링크로 서는 `[글](mail:<번호>)` 만 센다(굵게 속도). 고정 글자 속 · 번호 꼴이 아닌 것은 안 센다."""
    for m in INLINE.finditer(text):
        if m.group("ref") is not None and UNID.match(m.group("ref")):
            return m.group("ref").upper()
        if m.group("bold") is not None:
            got = first_unid(m.group("bold"))
            if got:
                return got
    return None


def plain(text: str) -> str:
    """꼴 표시를 걷은 맨글자 — 창의 이름(<title>)에 쓴다. 이스케이프는 부르는 쪽이 한다."""
    def strip(m: re.Match) -> str:
        for name in ("code", "label", "plabel", "rlabel", "alabel", "slabel", "pill", "bold"):
            if m.group(name) is not None:
                return plain(m.group(name)) if name in ("label", "plabel", "rlabel", "alabel", "slabel", "bold") else m.group(name)
        return m.group(0)
    return INLINE.sub(strip, text)


def with_numbers(text: str) -> str:
    """맨글자 — 메일 링크는 「보일 글 (메일 번호 …)」로, 사람 링크는 「이름 <주소>」로 남긴다. 대화의 첫마디가 그 메일 · 그분을 다시 묻지 않고
    찾게."""
    def keep(m: re.Match) -> str:
        if m.group("ref") is not None and UNID.match(m.group("ref")):
            return f"{m.group('label')} (메일 번호 {m.group('ref').upper()})"
        if m.group("pref") is not None:
            return f"{plain(m.group('plabel'))} <{m.group('pref').strip()}>"
        if m.group("rref") is not None:
            return f"{plain(m.group('rlabel'))} (회의실 id {m.group('rref')})"
        if m.group("aref") is not None and APPROVAL.match(m.group("aref")):
            return f"{plain(m.group('alabel'))} (결재 문서 {m.group('aref')})"
        return m.group(0)
    return " ".join(plain(INLINE.sub(keep, text)).split())


def mails_in(text: str) -> list[str]:
    """글에 링크로 선 메일 번호들(대문자 · 쓴 차례 · 겹침 없이) — `[글](mail:<번호>)` 가운데 번호 꼴인 것만. 창 곁의 손은 이 목록에 든 메일만 연다."""
    return refs_in(text, "ref", UNID, str.upper)


def mail_label(text: str, unid: str) -> str:
    """글에서 그 메일(대문자 번호)로 가는 첫 링크의 보일 글 — 없으면 빈 글. 굵게의 속도 읽는다."""
    for m in INLINE.finditer(text):
        if m.group("ref") is not None and m.group("ref").upper() == unid:
            return m.group("label")
        if m.group("bold") is not None and (got := mail_label(m.group("bold"), unid)):
            return got
    return ""


def approvals_in(text: str) -> list[str]:
    """글에 링크로 선 결재 문서 id 들(쓴 차례 · 겹침 없이) — `[글](approval:<id>)` 가운데 id 의 꼴인 것만. 창 곁의 손은 이 목록에 든 문서의 창만 띄운다."""
    return refs_in(text, "aref", APPROVAL)


def refs_in(text: str, group: str, form: re.Pattern, norm: Callable[[str], str] = str) -> list[str]:
    """글의 링크 갈래 하나(`group`)의 참조들 가운데 꼴(`form`)인 것을 `norm` 으로 고쳐 쓴 차례 · 겹침 없이 — 창이 링크를 짓는 속(굵게 · 절 표지의
    이름)도 읽는다."""
    out: list[str] = []
    for m in INLINE.finditer(text):
        ref = m.group(group)
        if ref is not None and form.match(ref) and norm(ref) not in out:
            out.append(norm(ref))
        elif m.group("bold") is not None or m.group("slabel") is not None:
            out += [x for x in refs_in(m.group("bold") or m.group("slabel"), group, form, norm) if x not in out]
    return out
