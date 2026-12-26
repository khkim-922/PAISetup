"""메일 한 장의 평문 짝 — 지은 본문(HTML)을 읽어 줄로(`plain_of`). 절의 머리는 빈 줄 뒤 「■ 」, 일의 머리는 빈 줄 뒤에 서고, 한 줄짜리 나란한 칸은 이어 선다. 눈으로만 보는 막대(`aria-hidden`)는 뺀다.
파일 · 망에 닿지 않는다.
"""

from __future__ import annotations

from html.parser import HTMLParser

BLOCKS = {"p", "h1", "h2", "h3", "table", "tr", "details", "summary"}   # 줄이 끊기는 요소
HEADS = {"h2": "■ ", "summary": "■ ", "h3": ""}                          # 앞에 빈 줄이 서는 머리와 그 표
GAP = " · "                                             # 한 줄로 잇는 칸 사이


class Plain(HTMLParser):
    """본문을 읽으며 줄을 모은다."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.lines: list[str] = []
        self.now = ""
        self.idle = ""                            # 지금 건너뛰는 요소 — 같은 요소가 그 안에 다시 안 든다

    def cut(self) -> None:
        """지금 줄을 닫는다."""
        words = " ".join(self.now.split()).removesuffix(GAP.rstrip()).rstrip()
        self.lines += [words] if words else []
        self.now = ""

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        """줄이 끊기는 요소면 새 줄, 머리면 그 앞에 빈 줄과 표, 앞 칸의 글이 남은 칸이면 이을 표."""
        if self.idle or dict(attrs).get("aria-hidden") == "true":
            self.idle = self.idle or tag
            return
        if tag in BLOCKS:
            self.cut()
        if tag in HEADS:
            self.lines.append("")
            self.now = HEADS[tag]
        self.now += "\n" if tag == "br" else ""
        if tag == "td" and self.now.strip():
            self.now += GAP

    def handle_endtag(self, tag: str) -> None:
        """줄이 끊기는 요소가 끝나면 그 줄을 닫는다."""
        if self.idle:
            self.idle = "" if tag == self.idle else self.idle
            return
        if tag in BLOCKS:
            self.cut()

    def handle_data(self, data: str) -> None:
        """글."""
        self.now += "" if self.idle else data


def plain_of(body: str) -> str:
    """본문 HTML → 평문 짝(끝에 줄바꿈 하나)."""
    reader = Plain()
    reader.feed(body)
    reader.close()
    reader.cut()
    return "\n".join(reader.lines).strip("\n") + "\n"
