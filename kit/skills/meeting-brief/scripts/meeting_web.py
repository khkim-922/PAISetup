"""회의 한 장이 근거로 댈 회사 밖의 웹 쪽 하나를 열어 글만 뽑는다 — 열 초 안에 답이 없거나, 글이 거의 없거나, 글자가 깨졌거나, 웹 글이 아닌 파일이면 못 연 까닭을 댄다. 아무 값도 싣지 않은 GET 하나뿐이다."""

from __future__ import annotations

import http.client
import re
import urllib.request
import zlib
from html.parser import HTMLParser
from urllib.parse import quote, urlsplit

import cli

OPEN_S, BYTES_MOST = 10, 5_000_000               # 웹 쪽 하나를 여는 시한(초) · 받는 크기의 끝(바이트) — 짓는 쪽이 기다린다
SPARSE = 200                                     # 이보다 짧으면 글이 스크립트로 그려지는 쪽이다
PACKED = b"\x1f\x8b"                              # gzip 의 머리 — 안 청해도 눌러 보내는 쪽이 있다
BROKEN_MOST = 0.01                               # 못 읽은 글자가 이보다 많으면 글이 아니다
CHARSET = re.compile(rb"charset\s*=\s*[\"']?([\w-]+)", re.I)
SKIPPED = {"script", "style", "noscript", "svg", "template", "nav", "select", "button", "footer"}
BREAKS = {"p", "div", "li", "tr", "br", "h1", "h2", "h3", "h4", "h5", "table", "section", "article", "dt", "dd", "title"}


class Words(HTMLParser):
    """쪽의 제목과 글 — 덩이마다 한 줄이다. 링크뿐인 줄은 차림표라 뺀다."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.lines, self.title, self.idle, self.in_title, self.in_link = [["", ""]], "", [], False, False   # 줄마다 (글, 링크 밖의 글)

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        """안 읽는 요소는 건너뛰고, 덩이면 새 줄을 연다."""
        if tag in SKIPPED:
            self.idle.append(tag)
        self.in_title, self.in_link = tag == "title" and not self.idle, self.in_link or tag == "a"
        if tag in BREAKS:
            self.lines.append(["", ""])
        elif tag in ("td", "th"):
            self.lines[-1][0] += " | "

    def handle_endtag(self, tag: str) -> None:
        """건너뛰던 요소가 끝났나 — 안 닫고 겹쳐 연 것은 함께 닫는다."""
        if tag in self.idle:
            del self.idle[self.idle.index(tag):]
        self.in_title, self.in_link = False, self.in_link and tag != "a"
        if tag in BREAKS:
            self.lines.append(["", ""])

    def handle_data(self, data: str) -> None:
        """글."""
        if self.in_title:
            self.title += data
        elif not self.idle:
            self.lines[-1][0] += data
            self.lines[-1][1] += "" if self.in_link else data


def opened(url: str) -> tuple[str, str]:
    """그 쪽의 (제목, 글) — 못 열면 까닭을 든 `cli.Stop`."""
    try:
        parts = urlsplit(url)
    except ValueError as exc:                      # 「http://[bad」 처럼 괄호가 안 닫힌 주소
        raise cli.Stop(f"웹 주소가 아니다: {url}", 2) from exc
    if parts.scheme not in ("http", "https") or not parts.hostname:
        raise cli.Stop(f"웹 주소가 아니다: {url}", 2)
    try:
        with urllib.request.urlopen(urllib.request.Request(quote(url, safe=":/?#[]@!$&'()*+,;=%~"), headers={"User-Agent": "Mozilla/5.0"}), timeout=OPEN_S) as got:
            kind, raw = got.headers.get_content_type(), got.read(BYTES_MOST)
            named = got.headers.get_content_charset()
    except (OSError, ValueError, http.client.HTTPException) as exc:   # URLError · HTTPError · 시한은 다 OSError 다
        raise cli.Stop(f"못 열었다({getattr(exc, 'code', '') or type(exc).__name__}) — 같은 내용의 다른 쪽을 찾는다") from exc
    if kind not in ("text/html", "text/plain", "application/xhtml+xml"):
        raise cli.Stop(f"글로 못 푸는 꼴이다({kind}) — 같은 내용의 웹 쪽을 찾는다")
    text = decoded(unpacked(raw), named)
    if text.count("\ufffd") > len(text) * BROKEN_MOST:
        raise cli.Stop("글자가 깨져 읽을 수 없는 쪽이다 — 같은 내용의 다른 쪽을 찾는다")
    title, said = ("", text.strip()) if kind == "text/plain" else read(text)
    if len(said) < SPARSE:
        raise cli.Stop("글이 거의 없는 쪽이다 — 같은 내용의 다른 쪽을 찾는다")
    return title, said


def read(html: str) -> tuple[str, str]:
    """웹 쪽의 (제목, 사람이 읽는 글)."""
    page = Words()
    page.feed(html)
    page.close()
    return " ".join(page.title.split()), "\n".join(filter(None, (" ".join(x.split()).strip(" |") for x, own in page.lines if own.strip())))


def unpacked(raw: bytes) -> bytes:
    """눌러 보낸 쪽이면 편 것 — 앞만 받았으면 받은 데까지다."""
    if not raw.startswith(PACKED):
        return raw
    try:
        return zlib.decompressobj(wbits=31).decompress(raw, BYTES_MOST)
    except zlib.error:
        return raw


def decoded(raw: bytes, named: str | None) -> str:
    """쪽의 글 — 머리나 쪽이 댄 글자 꼴로, 안 맞으면 한글 쪽이 쓰는 둘로."""
    told = CHARSET.search(raw[:4096])
    for name in filter(None, (named, told and told[1].decode("ascii"), "utf-8", "cp949")):
        try:
            return raw.decode(name)
        except (LookupError, UnicodeDecodeError):
            continue
    return raw.decode("utf-8", "replace")
