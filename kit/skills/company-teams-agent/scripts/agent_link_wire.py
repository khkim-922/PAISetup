"""두 PC 의 우편함을 HTTP 로 맞춘다 — 한쪽이 문을 열고(``Host``) 다른 쪽이 두드린다(``call``). 어느 쪽이 문을 열어도 오가는 것은 같다. 무엇이 오가는지는 모른다.

부르는 꼴::

    host = Host(book, met) · host.port · host.close()      # 이 PC 의 문 — ``book`` 은 ``agent_link_book.Book``. 붙은 부탁마다 ``met[id]`` 에 마지막 때(초)를 적는다
    where = call(book, id, addresses, port)           # 상대의 문을 두드려 보낼 것을 보내고 받을 것을 받는다 — 닿은 주소, 못 닿았으면 ""
    addresses()                                       # 다른 PC 가 이 PC 에 붙을 주소들 — 밖으로 나가는 길의 것이 먼저다

두드리는 말은 셋이다 — ``POST /<부탁>`` 은 {got, items} 를 서로 바꾸고, ``PUT`` · ``GET /<부탁>/<몇째>/<파일>`` 은 그 앞뒤로 파일을 나른다. 부탁의 열쇠를 모르는 물음에는 404 다.
"""

from __future__ import annotations

import contextlib
import http.client
import json
import os
import pathlib
import re
import shutil
import socket
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any

import agent_settings as S
from agent_link_book import Book

PORT = 8770                   # 먼저 잡아 보는 문 — 이미 쓰는 PC 면 빈 것을 잡고, 방에 적는 주소가 그것을 든다
KNOCK_S, CARRY_S = 3, 60      # 문이 열리나 기다리는 끝 · 붙은 뒤 상대가 멈춘 것으로 보는 끝(초)
MOST_ADDRESSES = 3
NOWHERE = "192.0.2.1"         # 표준이 예시용으로 비워 둔 주소(RFC 5737) — 어느 PC 의 것도 아니다
PATH = re.compile(r"/([0-9a-f]{32})(?:/(\d{1,6})/(\d{1,3}))?")
WRONG = (OSError, http.client.HTTPException, ValueError, KeyError, TypeError)      # 못 닿았거나, 그 자리에 있는 것이 우리 에이전트가 아니다


def addresses() -> tuple[str, ...]:
    found = []
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
        with contextlib.suppress(OSError):
            s.connect((NOWHERE, 1))      # 아무것도 안 나간다 — 나간다면 어느 주소로 나갈지만 정해진다
            found.append(s.getsockname()[0])
    with contextlib.suppress(OSError):
        found += [info[4][0] for info in socket.getaddrinfo(socket.gethostname(), None, socket.AF_INET)]
    return tuple(x for x in dict.fromkeys(found) if not x.startswith(("127.", "169.254.", "0.")))[:MOST_ADDRESSES]


# ── 문을 여는 쪽 ──────────────────────────────────────────────────────────

class _Server(ThreadingHTTPServer):
    daemon_threads = True
    allow_reuse_address = False      # ⚠ 윈도에서 켜면 이미 다른 프로그램이 쓰는 포트도 잡혀, 붙는 쪽이 어느 것에 닿을지 모른다

    def handle_error(self, request: Any, client_address: Any) -> None:
        """상대가 도중에 끊었다 — 다음에 두드릴 때 잇는다."""


class Host:
    def __init__(self, book: Book, met: dict[str, float]) -> None:
        handler = type("Door", (_Door,), {"book": book, "met": met})
        try:
            self._server = _Server(("0.0.0.0", PORT), handler)
        except OSError:
            self._server = _Server(("0.0.0.0", 0), handler)
        self.port: int = self._server.server_address[1]
        threading.Thread(target=self._server.serve_forever, daemon=True).start()
        S.note(f"link host {self.port}")

    def close(self) -> None:
        self._server.shutdown()
        self._server.server_close()


class _Door(BaseHTTPRequestHandler):
    book: Book
    met: dict[str, float]
    timeout = CARRY_S

    def log_message(self, *_: object) -> None:
        """화면이 없다."""

    def _asked(self, file: bool) -> tuple[str, int, int] | None:
        """(부탁, 몇째, 파일) — 모르는 부탁이거나 꼴이 다르면 404 로 답하고 None."""
        found = PATH.fullmatch(self.path)
        if not found or bool(found[2]) != file or not self.book.get(found[1]):
            self._say(404)
            return None
        self.met[found[1]] = time.time()
        return found[1], int(found[2] or 0), int(found[3] or 0)

    def _say(self, status: int, body: bytes = b"") -> None:
        self.send_response(status)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_POST(self) -> None:
        if not (asked := self._asked(file=False)):
            return
        id = asked[0]
        said = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))))
        self.book.passed(id, int(said["got"]))
        self.book.takes(id, said["items"])
        self._say(200, _trade(self.book, id))

    def do_PUT(self) -> None:
        if asked := self._asked(file=True):
            _keep(self.rfile, int(self.headers.get("Content-Length", 0)), self.book.path(*asked, out=False))
            self._say(200)

    def do_GET(self) -> None:
        if not (asked := self._asked(file=True)):
            return
        with open(self.book.path(*asked, out=True), "rb") as f:
            self.send_response(200)
            self.send_header("Content-Length", str(os.fstat(f.fileno()).st_size))
            self.end_headers()
            shutil.copyfileobj(f, self.wfile)


# ── 두드리는 쪽 ───────────────────────────────────────────────────────────

def call(book: Book, id: str, where: tuple[str, ...], port: int) -> str:
    for address in where:
        try:
            while _exchange(book, id, address, port):      # 받은 것이 있으면 받았다고 한 번 더 두드린다
                pass
            return address
        except WRONG:
            continue
    return ""


def _exchange(book: Book, id: str, address: str, port: int) -> bool:
    """한 번 주고받는다 — 새로 받은 것이 있었으면 참."""
    for item in book.unsent(id):
        for i in range(len(item["files"])):
            with open(book.path(id, item["n"], i, out=True), "rb") as f:
                _ask(address, port, "PUT", f"/{id}/{item['n']}/{i}", f)
    said = json.loads(_ask(address, port, "POST", f"/{id}", _trade(book, id)))
    book.passed(id, int(said["got"]))
    for item in said["items"]:
        for i in range(len(item["files"])):
            path = book.path(id, int(item["n"]), i, out=False)
            if int(item["n"]) > book.get(id).got and not path.is_file():
                _ask(address, port, "GET", f"/{id}/{int(item['n'])}/{i}", into=path)
    return book.takes(id, said["items"])


def _ask(address: str, port: int, how: str, path: str, body: Any = None, into: pathlib.Path | None = None) -> bytes:
    """물음 하나 — 200 이 아니면 OSError. 회사 프록시 설정을 안 따른다: 사내 PC 끼리는 바로 붙는다."""
    line = http.client.HTTPConnection(address, port, timeout=KNOCK_S)
    try:
        line.connect()
        line.sock.settimeout(CARRY_S)
        size = os.fstat(body.fileno()).st_size if hasattr(body, "fileno") else len(body or b"")
        line.request(how, path, body, {"Content-Length": str(size)})
        got = line.getresponse()
        if got.status != 200:
            raise OSError(f"{how} {got.status}")
        if into is None:
            return got.read()
        _keep(got, int(got.headers.get("Content-Length", 0)), into)
        return b""
    finally:
        line.close()


# ── 함께 쓰는 것 ──────────────────────────────────────────────────────────

def _trade(book: Book, id: str) -> bytes:
    return json.dumps({"got": book.get(id).got, "items": book.unsent(id)}, ensure_ascii=False).encode("utf-8")


def _keep(source: Any, size: int, path: pathlib.Path) -> None:
    """``size`` 바이트를 다 받은 뒤에만 그 자리에 세운다 — 덜 온 파일은 온 것이 아니다."""
    part = path.with_name(f"{path.name}.{threading.get_ident()}.part")
    left = size
    try:
        with open(part, "wb") as f:
            while left and (piece := source.read(min(left, 1 << 20))):
                f.write(piece)
                left -= len(piece)
        if left:
            raise OSError("도중에 끊겼다")
        os.replace(part, path)
    finally:
        part.unlink(missing_ok=True)
