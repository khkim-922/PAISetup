"""답에 붙일 문서함 문서 — 모델은 답에 표지(``[문서함 링크 <문서 열쇠>]`` · ``[문서함 파일 <문서 열쇠>]``)만 적고, 문서를 받아 오는 것은 이 손이다.

부르는 꼴::

    text, papers = taken(answer)      # 표지를 걷은 글, 붙일 것들
    got = brought(papers)             # ``Brought(links, files, said)`` — 붙일 링크 · 파일과, 못 붙인 까닭의 말

모델이 대는 것은 문서 열쇠뿐이다 — 이 PC 의 자리도 보낼 방도 못 댄다. 등급에서 멈춘 문서(기밀 · 핵심기술 · 등급 모름)는
받지 않고 링크로만 붙인다. 링크는 문서함이 권한 있는 사람에게만 연다.
"""

from __future__ import annotations

import re
from typing import NamedTuple

import teams_ecm as E
from teams_ecm import Stop
from teams_graph import unasked

MARK = re.compile(r"[ \t]*\[문서함 (링크|파일) ([0-9a-fA-F]{16})\][ \t]*\n?")
MOST = 5                  # 답 하나에 붙이는 문서의 위
GATED = 7                 # 문서함 손이 등급에서 멈춘 종료 값
HOW = """- 문서함 문서를 이 방에 붙여 달라고 하면 look 의 company-ecm 으로 찾아, 답에 「[문서함 링크 <16 자리 문서 열쇠>]」를 한 줄로 적는다 — 그 자리에 그 문서의 링크가 붙는다. 파일로 달라고 할 때만 「[문서함 파일 <열쇠>]」로 적는다. 비슷한 문서가 여럿이면 붙이지 말고 이름을 늘어놓고 고르게 한다.
"""


class Brought(NamedTuple):
    links: list[tuple[str, str]]
    files: list[tuple[str, str]]
    said: list[str]


def taken(answer: str) -> tuple[str, list[tuple[str, str]]]:
    return MARK.sub("", answer).strip(), list(dict.fromkeys(MARK.findall(answer)))[:MOST]


def _filed(key: str, files: list[tuple[str, str]]) -> str:
    """문서를 받아 ``files`` 에 더한다 — 파일로는 못 붙이는 문서면 그 까닭의 말을 낸다."""
    if unasked("files"):
        return "파일로 붙이는 허락이 아직 없어 링크로 올립니다."
    try:
        files.append(E.file_of(key))
    except Stop as e:
        if e.code != GATED:
            raise
        return "보안등급 때문에 파일로는 못 붙여 링크로 올립니다."
    return ""


def brought(papers: list[tuple[str, str]]) -> Brought:
    got = Brought([], [], [])
    for kind, key in papers:
        try:
            why = _filed(key, got.files) if kind == "파일" else ""
            if kind == "링크" or why:
                got.links.append(E.link_of(key))
                got.said.append(why)
        except Stop:
            got.said.append("그 문서를 문서함에서 못 받았습니다.")
    return got._replace(said=[w for w in dict.fromkeys(got.said) if w])


def links_of(papers: list[tuple[str, str]]) -> Brought:
    """같은 문서를 다 링크로 — 파일로 붙이기를 회사가 막은 판의 다른 길이다."""
    return brought([("링크", key) for _, key in papers])
