"""이 PC 의 문서함 에이전트에게 문서 받아 띄우기 · 편집취소 · 새 파일 올리기를 시킨다 — 받는 파일이 커지는 동안은 더 기다리고 멈추면 그만두기, 새로 선 파일 가운데 어느 것을 그 문서로 치나, 에이전트가 말이 없을 때 이르는 말, 로그인이 빠졌다고 답하면 쓰던 로그인을 건네고(`agent_login`) 같은 말을 다시 해 보는 것이 여기서 정해지고,
기다리는 초는 `ecm_base` 가 든다. 바깥: 이 PC 의 에이전트(웹소켓)와 그 받는 자리 — 문서함 서버에는 안 닿는다."""

from __future__ import annotations

import base64
import hashlib
import json
import os
import pathlib
import re
import socket
import sys
import time
import unicodedata
import urllib.error
import urllib.parse
import urllib.request
from collections.abc import Callable, Iterator
from contextlib import AbstractContextManager

import agent_login
from ecm_base import (AGENT_ACTION_EDIT, AGENT_ACTION_VIEW, AGENT_CANCEL, AGENT_DOWNLOAD, AGENT_FIELD_SEPARATOR, AGENT_NO_USER, AGENT_OK, AGENT_SYSTEM, AGENT_TIMEOUT,
    AGENT_UPLOAD, AgentDown, AgentError, AgentTimeout, ArgsError, CHECKOUT_FOLDER, EcmError, OFFICE_BY_EXT, DEFAULT_AGENT, DEFAULT_DOCS_ROOT, FILE_TIMEOUT, LOCK_PREFIX, NAME_QUIET, POLL, RECEIVE_QUIET, REGISTER_ROW, Ticket,
    UPLOAD_SLOWEST, VIEW_FOLDER, WS_GUID, _object_id, agent_docs_root, ep_session)


# 그 문서가 붙은 메일을 찾아 쥐는 손(``ecm_mail.holding``) — 그 길에 닿았을 때만 부른다
MailNote = Callable[[], AbstractContextManager]
# 화면이 여는 두 길을 사람에게 이르는 말 — 뒤에 「받았다」 · 「봤지만 못 받았다: 까닭」 이 붙는다
LINK_WORD = "사람이 첨부를 누를 때처럼 보기 링크를 접은 창에 열어"
MAIL_WORD = "이 문서가 붙은 메일을 접은 창에 열고 첨부를 더블클릭해"


def _ws_frame(payload: bytes, opcode: int) -> bytes:
    """보내는 쪽 웹소켓 틀 하나 — FIN · ``opcode`` 에 길이를 달고 바이트를 무작위 가리개로 덮는다."""
    head = bytes([0x80 | opcode])
    size = len(payload)
    if size < 126:
        head += bytes([0x80 | size])
    elif size < 1 << 16:
        head += bytes([0x80 | 126]) + size.to_bytes(2, "big")
    else:
        head += bytes([0x80 | 127]) + size.to_bytes(8, "big")
    mask = os.urandom(4)
    return head + mask + bytes(b ^ mask[i % 4] for i, b in enumerate(payload))


class _Reader:
    """웹소켓 답을 바라는 바이트 수만큼씩 꺼내는 받기 버퍼 — 머리 뒤에 이미 받은 몫(``buffered``)부터 쓴다. 소켓 시한이 차면
    ``keep_waiting()`` 이 참인 동안 한 시한씩 더 기다린다(받은 몫은 버퍼에 남는다)."""
    def __init__(self, sock: socket.socket, buffered: bytes = b"", keep_waiting=None):
        self.sock, self.buf, self.keep_waiting = sock, buffered, keep_waiting

    def take(self, n: int) -> bytes:
        """``n`` 바이트가 찰 때까지 소켓에서 받아 앞의 ``n`` 바이트를 낸다 — 그 전에 연결이 닫히면 ``AgentError``."""
        while len(self.buf) < n:
            try:
                chunk = self.sock.recv(65536)
            except socket.timeout:
                if self.keep_waiting is not None and self.keep_waiting():
                    continue
                raise
            if not chunk:
                raise AgentError("ECM 에이전트가 답 없이 연결을 닫았다")
            self.buf += chunk
        out, self.buf = self.buf[:n], self.buf[n:]
        return out


def ws_exchange(url: str, text: str, *, timeout: float = AGENT_TIMEOUT, keep_waiting=None) -> str:
    """웹소켓 하나를 열어 글 한 줄을 보내고 첫 글 답을 낸다(RFC 6455 의 쓰는 몫만). 답이 ``timeout`` 안에 안 오면 ``keep_waiting()``
    에 묻고, 참이면 ``timeout`` 을 한 번 더 기다린다 — 거짓이면(또는 없으면) ``AgentTimeout``."""
    sock, parts = agent_socket(url, timeout)
    with sock:
        try:
            rest = ws_upgrade(sock, parts)
            sock.sendall(_ws_frame(text.encode("utf-8"), 0x1))
            answer = ws_first_text(sock, _Reader(sock, rest, keep_waiting))
        except socket.timeout as exc:
            raise AgentTimeout(f"ECM 에이전트가 {timeout:.0f} 초 안에 답하지 않았다"
                               + (" — 그동안 받는 자리의 파일이 안 커졌다" if keep_waiting is not None else "")) from exc
        except OSError as exc:
            raise AgentError(f"ECM 에이전트와 주고받다 끊겼다: {exc}") from exc
    if AGENT_NO_USER in answer:
        raise AgentDown(f"ECM 에이전트에 EP 로그인의 사용자 정보가 없다(답: {bare(answer)[:200]})")
    return answer


def agent_socket(url: str, timeout: float) -> tuple[socket.socket, urllib.parse.SplitResult]:
    """에이전트 주소(ws://…)의 포트에 TCP 연결을 연다 — (소켓, 푼 주소). 주소 꼴이 아니면 ``AgentError``, 그 포트를 듣는 것이 없으면
    ``AgentDown``."""
    parts = urllib.parse.urlsplit(url)
    if parts.scheme != "ws" or not parts.hostname:
        raise AgentError(f"에이전트 주소(ws://…)가 아니다: {url}")
    try:
        return socket.create_connection((parts.hostname, parts.port or 80), timeout=timeout), parts
    except OSError as exc:
        raise AgentDown(f"ECM 에이전트에 못 닿았다({url}) — 그 포트를 듣는 것이 없다: {exc}") from exc


def ws_upgrade(sock: socket.socket, parts: urllib.parse.SplitResult) -> bytes:
    """연 연결을 웹소켓으로 올린다(RFC 6455 의 여는 몫) — 머리 뒤에 이미 받은 바이트를 낸다. 에이전트가 안 받거나 답 열쇠가 틀리면
    ``AgentError``."""
    key = base64.b64encode(os.urandom(16)).decode("ascii")
    sock.sendall((f"GET {parts.path or '/'} HTTP/1.1\r\nHost: {parts.hostname}:{parts.port or 80}\r\nUpgrade: websocket\r\n"
                  f"Connection: Upgrade\r\nSec-WebSocket-Key: {key}\r\nSec-WebSocket-Version: 13\r\n\r\n").encode("ascii"))
    head = b""
    while b"\r\n\r\n" not in head:
        chunk = sock.recv(4096)
        if not chunk:
            raise AgentError("ECM 에이전트가 웹소켓 머리 없이 닫았다")
        head += chunk
    head, rest = head.split(b"\r\n\r\n", 1)
    lines = head.decode("latin-1").split("\r\n")
    if " 101 " not in lines[0] + " ":
        raise AgentError(f"ECM 에이전트가 웹소켓을 안 받았다: {lines[0]}")
    accept = base64.b64encode(hashlib.sha1((key + WS_GUID).encode("ascii")).digest()).decode("ascii")
    headers = {k.strip().lower(): v.strip() for k, v in (l.split(":", 1) for l in lines[1:] if ":" in l)}
    if headers.get("sec-websocket-accept") != accept:
        raise AgentError("ECM 에이전트의 웹소켓 답 열쇠가 틀렸다")
    return rest


def ws_first_text(sock: socket.socket, reader: "_Reader") -> str:
    """틀을 읽어 첫 글 · 바이너리 틀의 몸을 낸다 — 핑에는 퐁으로 답하고, 닫는 틀이 먼저 오면 ``AgentError``. 받으면 닫는 틀을 보낸다."""
    while True:
        b0, b1 = reader.take(2)
        size = b1 & 0x7F
        if size == 126:
            size = int.from_bytes(reader.take(2), "big")
        elif size == 127:
            size = int.from_bytes(reader.take(8), "big")
        mask = reader.take(4) if b1 & 0x80 else b""
        payload = reader.take(size)
        if mask:
            payload = bytes(b ^ mask[i % 4] for i, b in enumerate(payload))
        opcode = b0 & 0x0F
        if opcode == 0x9:
            sock.sendall(_ws_frame(payload, 0xA))
        elif opcode == 0x8:
            raise AgentError("ECM 에이전트가 답 없이 웹소켓을 닫았다")
        elif opcode in (0x1, 0x2):
            try:
                sock.sendall(_ws_frame(b"", 0x8))
            except OSError:
                pass
            return payload.decode("utf-8", "replace")


def download_line(ticket: Ticket, action: str) -> str:
    """받기 한 줄을 짓는다 — 열기 표의 값에 제어 글자가 들면 보내지 않고 ``AgentError``."""
    fields = (ticket.doc_id, ticket.object_id, ticket.file_name)
    if any(ch < " " for f in fields for ch in f):
        raise AgentError("열기 답의 값에 제어 글자가 들어 있어 에이전트에 보내지 않는다")
    return AGENT_FIELD_SEPARATOR.join((AGENT_DOWNLOAD, ticket.doc_id, ticket.object_id, action, ticket.file_name, AGENT_SYSTEM))


def bare(answer: str) -> str:
    """에이전트 답 한 줄의 낱말 — 앞뒤 빈칸과 감싼 따옴표를 뗀다(답이 따옴표째 올 수 있다)."""
    return answer.strip().strip('"')


def no_answer_word(exc: AgentError, action: str) -> str:
    """받기 줄에 에이전트가 말이 없을 때의 말 — 메일 쪽지의 머리 열쇠로 불렀을 때만 다시 받는 길을 이르고, 이미 받은 열쇠면 화면으로 넘긴다."""
    # 열기 표는 왔는데 에이전트가 말이 없다 — 메일 쪽지의 머리 열쇠가 화면이 여는 링크 쪽 열쇠와 다를 때 머리 열쇠로 열면 이렇다.
    # attachment --save 가 낸 열쇠는 이미 링크 쪽 열쇠라, 그 열쇠로 다시 받으라 이르면 같은 열쇠로 같은 시한을 되풀이한다.
    # 사람이 첨부를 눌러 연 파일은 등급 문을 안 지났다 — 그 파일을 모델이 읽으라고 이르지 않는다(references/DESIGN.md
    # 「기밀 · 핵심기술 문서는 묻고 받는다」)
    again = ("메일 쪽지에서 바로 뽑은 열쇠였으면 company-mail 의 attachment --save 가 낸 열쇠(화면이 여는 링크 쪽 열쇠)로 한 번 다시 "
             "부른다. 이미 attachment --save 가 낸 열쇠면 다시 받지 않는다 — 같은 열쇠로 같은 시한을 되풀이할 뿐이다. 사람이 ECM "
             "화면에서 그 문서를 연다")
    if action == AGENT_ACTION_VIEW:
        again += (" — 그렇게 내려온 파일은 등급 문을 안 지나 스킬 drm-office-read 로 열지 않는다")
    return f"{exc} — {again}"


def same_letters(name: str) -> str:
    """파일 이름을 견줄 꼴로 — 한글을 모아 쓴 꼴(NFC) · 소문자. 서버가 준 이름과 디스크에 선 이름은 같은 글자를 달리 적을 수 있다."""
    return unicodedata.normalize("NFC", name).casefold()


def received_for(files, ticket: Ticket) -> list[pathlib.Path]:
    """받는 자리에 선 파일들 가운데 이 표의 문서인 것 — 이름이 표의 파일 이름과 같거나(``same_letters``) 그 문서 열쇠가 든 것(이름이 같은
    것이 앞). 사람이 문서함 화면에서 그 사이 연 문서도 같은 자리에 서서, 새로 선 것만으로는 이 부름의 것이라 못 한다."""
    want = same_letters(ticket.file_name)
    mine = [f for f in files if same_letters(f.name) == want or ticket.object_id.lower() in f.name.lower()]
    return sorted(mine, key=lambda f: (same_letters(f.name) != want, f.name))


KEY_IN_NAME = re.compile(r"(?<![0-9a-f])[0-9a-f]{16}(?![0-9a-f])")   # 파일 이름(소문자)에 든 문서 열쇠


def keyless(files, ticket: Ticket) -> list[pathlib.Path]:
    """받는 자리에 선 파일들 가운데 어느 문서의 것인지 이름이 말하지 않는 것 — 다른 문서의 열쇠가 없고(표의 이름에 든 16 자리는 다른 문서로
    안 친다) 확장자가 표와 같다. 에이전트가 이름의 글자를 바꿔 적었으면(「/」 → 「_」 · 붙은 「(1)」) 이 문서의 파일이 여기 든다."""
    ext, own = pathlib.PurePath(same_letters(ticket.file_name)).suffix, set(KEY_IN_NAME.findall(ticket.file_name.lower()))
    return sorted(f for f in files if f.suffix.casefold() == ext and not set(KEY_IN_NAME.findall(f.name.lower())) - own)


def size_now(path: pathlib.Path) -> int:
    """디스크의 그 파일 크기 — 못 재면 -1."""
    try:
        return path.stat().st_size
    except OSError:
        return -1


def checkout_file(path: pathlib.Path, object_id: str, docs_root=None) -> pathlib.Path:
    """에이전트가 그 문서를 편집으로 받은 파일인가 — 받는 자리의 층(``Agent.received`` 가 훑는 <계정>\\<폴더>\\<시각 번호>\\<파일>)에서
    폴더가 ``CHECKOUT_FOLDER`` 이고 이름에 그 문서 열쇠가 든 파일. 아니면 ``ArgsError``, 오피스 꼴이 아니면 ``EcmError``. 편집 패스는
    여러 부름을 건너므로 모델이 이 경로를 들고 다닌다 — 손이 부를 때마다 다시 잰다."""
    path = pathlib.Path(path)
    root = pathlib.Path(docs_root) if docs_root else agent_docs_root()
    try:
        inside = path.resolve().relative_to(root.resolve()).parts
    except ValueError:
        inside = ()
    if len(inside) != 4 or inside[1].lower() != CHECKOUT_FOLDER.lower() or object_id.lower() not in path.name.lower():
        raise ArgsError(f"그 문서({object_id})를 편집으로 받은 파일(…\\{CHECKOUT_FOLDER}\\…)이 아니다: {path} — edit 가 낸 경로를 그대로 준다")
    if path.suffix.lower() not in OFFICE_BY_EXT:
        raise EcmError(f"이 꼴({path.suffix})은 오피스로 고쳐 올리지 못한다 — ECM 화면에서 편집완료를 누른다", stepped=True)
    return path


class Agent:
    """PC 의 ECM 에이전트 — 받은 파일을 기본 앱으로 열고(보기 · 편집), 새 문서로 올릴 파일을 서버 임시 자리에 올린다."""

    def __init__(self, url: str = DEFAULT_AGENT, docs_root=DEFAULT_DOCS_ROOT, lend: Callable[[], Iterator[str]] | None = None):
        """``lend`` 는 에이전트에 로그인이 빠졌을 때 쓰던 로그인을 건네는 손(``agent_login.screens``) — 없으면 건네지 않고 멈춘다."""
        self.url = url
        self.docs_root = pathlib.Path(docs_root)
        self.lend = lend

    @classmethod
    def from_env(cls) -> "Agent":
        """환경변수 ``ECM_AGENT_URL``(비면 ``DEFAULT_AGENT``)과 받는 자리(``agent_docs_root``)로, 쓰던 로그인을 건넬 줄 아는 에이전트
        하나를 짓는다."""
        return cls(os.environ.get("ECM_AGENT_URL", "").strip() or DEFAULT_AGENT, agent_docs_root(), agent_login.screens)

    def _logged_in(self, ask: Callable):
        """에이전트에 한마디를 하고 그 답을 낸다. 로그인이 빠졌다면(``AgentDown``) 쓰던 로그인을 건네는 화면마다 ``SCREEN_WAIT`` 동안 같은 말을
        다시 해 본다 — 로그인이 빠진 에이전트는 그 말을 아무것도 하지 않고 물리므로 되풀이해도 두 번 하는 일이 없다. 끝내 안 되면 해 본 것을
        단 ``AgentDown`` 이고, 그 뒤로는 다시 건네지 않는다."""
        try:
            return ask()
        except AgentDown as exc:
            if self.lend is None:
                raise
            down = exc
        lend, self.lend, opened = self.lend, None, []
        try:
            for name in lend():
                opened.append(name)
                end = time.monotonic() + agent_login.SCREEN_WAIT
                while time.monotonic() < end:
                    time.sleep(POLL)
                    try:
                        got = ask()
                    except AgentDown as exc:
                        down = exc
                        continue
                    print(f"문서함 에이전트에 로그인이 빠져 있어 쓰던 로그인으로 {' · '.join(opened)} 화면을 열었고, {name} 화면 뒤에 이어졌다 — 새로 로그인하지 "
                          "않았다. 그 탭은 닫아도 된다", file=sys.stderr)
                    self.lend = lend      # 포트가 사용자 정보보다 먼저 설 수 있다 — 포트만 본 뒤의 말도 다시 건넬 수 있어야 한다
                    return got
            why = f"쓰던 로그인으로 {' · '.join(opened)} 화면을 열어 봤지만 안 이어졌다"
        except agent_login.NothingToLend as exc:
            why = str(exc)
        raise AgentDown(f"{down} — {why}") from down

    def ensure_listening(self) -> None:
        """에이전트 포트를 듣는 것이 있나만 본다(연결을 열었다 바로 닫는다) — 쓰던 로그인을 건네고도 없으면 ``AgentDown``. 서버에서 잠그기 전에 불러, 받지 못할
        판에 사람이 모르는 잠금을 남기지 않는다."""
        self._logged_in(lambda: agent_socket(self.url, AGENT_TIMEOUT)[0].close())

    def received(self, folder: str) -> set[pathlib.Path]:
        """``<받는 자리>\\<계정>\\<folder>\\<시각 번호>\\`` 아래 받은 파일들(잠금 파일 ``~$`` 은 뺀다)."""
        found: set[pathlib.Path] = set()
        if not self.docs_root.is_dir():
            return found
        for account in self.docs_root.iterdir():
            place = account / folder
            if not place.is_dir():
                continue
            for stamp in place.iterdir():
                if stamp.is_dir():
                    found.update(f for f in stamp.iterdir() if f.is_file() and not f.name.startswith(LOCK_PREFIX))
        return found

    def newest_edit_file(self, object_id: str) -> pathlib.Path | None:
        """편집으로 받은 그 문서의 가장 새 파일(오피스 꼴) — 지금 잠금은 가장 새로 받은 판의 것이다. 없으면 None."""
        mine = [f for f in self.received(CHECKOUT_FOLDER) if object_id.lower() in f.name.lower() and f.suffix.lower() in OFFICE_BY_EXT]
        return max(mine, key=lambda f: f.stat().st_mtime, default=None)

    def _download(self, ticket: Ticket, action: str, folder: str, file_timeout: float, link: str = "", mail: MailNote | None = None) -> pathlib.Path:
        """에이전트에 받기 한 줄을 보내고, ``folder`` 아래 새로 생긴 받은 파일이 다 쓰일 때까지 기다려 그 경로를 낸다.
        받은 파일 이름은 짓지 않는다 — 편집 열기는 이름 끝에 열쇠 · 계정을 한 번 더 붙여 받는다.

        에이전트는 파일을 다 쓴 뒤에 OK 를 낸다 — 큰 파일은 받는 데 1 분을 넘긴다(references/SOURCES.md 의 ``RECEIVE_QUIET`` 줄). 그래서 OK 를
        ``RECEIVE_QUIET`` 씩 기다리되 그동안 받는 자리의 새 파일이 커졌으면 한 번 더 기다린다.
        에이전트가 끝내 말이 없으면 무응답이다 — 이 문서의 파일이 안 섰으면 쓰던 로그인이 살았나를 보고 화면이 여는 길(``link`` · ``mail``)로 더 받아 보고(``_unanswered``), 파일이
        섰으면 그 파일은 받다 멈춘 것일 수 있어(다 받은 크기를 이 손은 모른다) 읽지 않고 그렇게 이른다."""
        line = download_line(ticket, action)
        before = self.received(folder)
        try:
            answer = self._logged_in(lambda: ws_exchange(self.url, line, timeout=RECEIVE_QUIET, keep_waiting=self._growing(folder, before)))
        except AgentTimeout as exc:
            landed = received_for(self.received(folder) - before, ticket)
            if not landed:
                return self._unanswered(exc, ticket, action, folder, file_timeout, link, mail)
            raise AgentError(f"{exc} — 받는 자리에 {landed[0].name} 이 섰지만 에이전트가 받기를 끝냈다고 하지 않아 다 받은 파일인지 모른다"
                             " — 읽지 않는다. 다시 부른다", stepped=True) from exc
        if bare(answer) != AGENT_OK:
            raise AgentError(f"ECM 에이전트가 OK 대신 이렇게 답했다: {answer[:200]}")
        return self._wait_received(folder, before, ticket, file_timeout)

    def _unanswered(self, exc: AgentTimeout, ticket: Ticket, action: str, folder: str, file_timeout: float, link: str, mail: MailNote | None) -> pathlib.Path:
        """받기 줄에 에이전트가 말이 없었고 받은 파일도 없다 — 쓰던 로그인이 살았나를 지금 다시 보고 가른다. 살았으면 화면이 여는 길로 받아 그 경로를 낸다: 보기 링크
        (``link``)를 먼저, 그것으로 어떻게든 못 받으면 그 문서가 붙은 메일에서 첨부를 두 번 누른다(``mail``). 끊겼으면
        로그인을 세우는 걸음이 붙는 ``AgentDown``, 그 밖에는 본 것을 단 ``no_answer_word`` 로 멈춘다. 로그인을 건넬 줄 모르는 에이전트(``lend`` 없음)는 안 본다."""
        if self.lend is None:
            raise AgentError(no_answer_word(exc, action), stepped=True) from exc
        gone, why = agent_login.lost()
        if gone:
            raise AgentDown(f"{exc} — 쓰던 로그인을 다시 보니 끊겨 있다({why})") from exc
        seen = f"쓰던 로그인이 살았나는 못 봤다({why})" if why else "쓰던 로그인은 지금 다시 봐도 살아 있어 새로 로그인할 일이 아니다"
        if link and not why:
            try:
                return self._through_window(ep_session.LinkWindow(link), LINK_WORD, ticket, folder, file_timeout)
            except (ep_session.NotOpened, AgentError) as more:
                seen += f". {LINK_WORD} 봤지만 못 받았다: {more}"
        if mail and not why:
            try:
                with mail() as note:
                    return self._through_window(ep_session.LinkWindow(note.url, note.press), MAIL_WORD, ticket, folder, file_timeout)
            except (ep_session.NotOpened, EcmError) as more:
                seen += f". {MAIL_WORD} 봤지만 못 받았다: {more}"
        raise AgentError(f"{no_answer_word(exc, action)}. {seen}", stepped=True) from exc

    def _through_window(self, screen: ep_session.LinkWindow, way: str, ticket: Ticket, folder: str, file_timeout: float) -> pathlib.Path:
        """쓰던 로그인으로 접은 창(``screen``)을 열어, 그 화면이 에이전트에 시킨 받기의 답을 듣는다. OK 면 받은 파일의 경로, 거절이나 무응답이면
        화면이 띄운 알림 글까지 단 ``AgentError``. 화면이 받기 말고 에이전트에 한 말은 넘긴다. ``way`` 는 이 길을 사람에게 이르는 말이다."""
        before = self.received(folder)
        asked, notes, grew = "", [], self._growing(folder, before)
        with screen as window:
            end = time.monotonic() + RECEIVE_QUIET
            while True:
                got = window.heard(end - time.monotonic())
                if got is None:
                    if grew():
                        end = time.monotonic() + RECEIVE_QUIET
                        continue
                    raise AgentError(" · ".join(["에이전트가 받기를 끝냈다고 하지 않았다" if asked else "그 화면이 에이전트에 받기를 시키지 않았다", *notes]))
                if "said" in got:
                    notes.append(f"그 화면: {' '.join(got['said'].split())[:200]}")
                elif "sent" in got and got["sent"].startswith(AGENT_DOWNLOAD + AGENT_FIELD_SEPARATOR):
                    asked = got["on"]
                elif "heard" in got and got["on"] == asked:
                    break
        if bare(got["heard"]) != AGENT_OK:
            raise AgentError(" · ".join([f"에이전트의 답: {bare(got['heard'])[:200]}", *notes]))
        path = self._wait_received(folder, before, ticket, file_timeout)
        print(f"에이전트가 바로는 말이 없어 {way} 받았다. 새로 로그인하지 않았고 그 창은 닫았다", file=sys.stderr)
        return path

    def _growing(self, folder: str, before: set[pathlib.Path]):
        """물을 때마다 ``folder`` 아래 ``before`` 에 없던 파일들의 크기가 지난번에 물었을 때보다 커졌나를 내는 손 — 첫 물음은 0 바이트에
        견준다. 받기가 나아가는 흔적이다."""
        last = {"total": 0}

        def grew() -> bool:
            total = 0
            for f in self.received(folder) - before:
                try:
                    total += f.stat().st_size
                except OSError:
                    pass
            grown, last["total"] = total > last["total"], total
            return grown
        return grew

    def _wait_received(self, folder: str, before: set[pathlib.Path], ticket: Ticket, file_timeout: float) -> pathlib.Path:
        """``folder`` 아래 ``before`` 에 없던 이 문서의 파일(``received_for``)이 생겨 크기가 두 번 같게 볼 때까지 기다려 그 경로를 낸다 —
        시한을 넘기면 ``AgentError``. 다른 문서의 파일만 섰으면 그것을 집지 않고 이름을 댄다.

        이 문서의 것은 없고 이름으로 못 가리는 파일(``keyless``)만 서서 ``NAME_QUIET`` 동안 그대로면 시한을 다 안 기다린다 — 보기는 그 사이
        새로 선 파일이 그것 하나뿐일 때 받고, 여럿이면 멈춘다. 편집은 하나여도 안 받는다 — 고치기 · 올리기 · 편집취소가 다 이름 속 열쇠로
        그 문서를 알아봐, 받아도 못 올리고 남의 문서면 그 문서를 고친다."""
        deadline, quiet = time.monotonic() + file_timeout, min(NAME_QUIET, file_timeout / 2)
        last, since = [], time.monotonic()
        while time.monotonic() < deadline:
            fresh = self.received(folder) - before
            mine = received_for(fresh, ticket)
            seen = [(f, size_now(f)) for f in mine[:1] or sorted(fresh)]
            if not seen or seen != last or any(size <= 0 for _, size in seen):
                last, since = seen, time.monotonic()
            elif mine:
                return mine[0]
            elif time.monotonic() - since >= quiet and (loose := keyless(fresh, ticket)):
                if folder == VIEW_FOLDER and len(fresh) == 1:
                    return loose[0]
                raise AgentError(f"ECM 에이전트가 OK 를 냈는데 받는 자리에 선 {', '.join(sorted(f.name for f in fresh))} 에 이 문서의 열쇠가 든 "
                                 "이름이 없어, 이 문서의 파일인지 못 가려 안 썼다 — 떠 있는 그 창은 사람이 보고 닫는다")
            time.sleep(POLL)
        others = ", ".join(sorted(f.name for f in self.received(folder) - before))
        raise AgentError(f"ECM 에이전트가 OK 를 냈는데 {file_timeout:.0f} 초 안에 {self.docs_root} 아래 {folder} 에 이 문서의 받은 파일이 안 생겼다"
                         + (f"(그 사이 선 {others} 은 이름에 이 문서의 열쇠가 없어 안 썼다)" if others else ""))

    def download_view(self, ticket: Ticket, *, link: str = "", mail: MailNote | None = None,
                      file_timeout: float = FILE_TIMEOUT) -> pathlib.Path:
        """보기로 받는다 — 읽기 전용으로 뜬다. ``link`` 는 그 문서의 보기 링크, ``mail`` 은 그 문서가 붙은 메일 — 에이전트가 말이 없을 때 화면이 여는 길로 더 받아
        본다(``_unanswered``)."""
        return self._download(ticket, AGENT_ACTION_VIEW, VIEW_FOLDER, file_timeout, link, mail)

    def download_edit(self, ticket: Ticket, *, file_timeout: float = FILE_TIMEOUT) -> pathlib.Path:
        """편집으로 받는다 — ``Ecm.checkout`` 으로 잠근 뒤에만 부른다. 읽기 쓰기로 뜬다."""
        return self._download(ticket, AGENT_ACTION_EDIT, CHECKOUT_FOLDER, file_timeout)

    def cancel(self, object_id: str) -> str:
        """편집취소의 에이전트 한 줄 — 잠금을 풀고 편집으로 받은 자리를 정리한다. 답(OK · 「현재 파일을 사용 중입니다.」 ·
        java.lang.Exception: CancelCheckOut)을 그대로 낸다 — 판정은 부르는 쪽이 다시 읽은 잠금으로 한다."""
        line = AGENT_FIELD_SEPARATOR.join((AGENT_CANCEL, _object_id(object_id)))
        return bare(self._logged_in(lambda: ws_exchange(self.url, line)))

    def upload_new(self, path: pathlib.Path) -> tuple[str, str]:
        """새 문서로 올릴 파일을 서버 임시 자리에 올린다 — 화면의 등록 저장이 먼저 부르는 줄. (서버 자리, 서버 파일 이름)을 낸다.
        로컬 파일은 지우지 않는다(화면은 설정에 따라 지운다 — 이 손은 그 걸음을 안 한다). 답은 파일 크기에 맞춰 기다린다
        (``UPLOAD_SLOWEST``) — 에이전트는 올리기를 끝낸 뒤에 답한다."""
        text = str(path)
        if any(ch < " " or ch == "|" for ch in text):
            raise AgentError("올릴 파일 경로에 제어 글자나 「|」가 들어 에이전트에 보내지 않는다")
        line, timeout = AGENT_UPLOAD + AGENT_FIELD_SEPARATOR + REGISTER_ROW + "|" + text, AGENT_TIMEOUT + path.stat().st_size / UPLOAD_SLOWEST
        answer = self._logged_in(lambda: ws_exchange(self.url, line, timeout=timeout))
        try:
            got = json.loads(answer)
        except json.JSONDecodeError as exc:
            raise AgentError(f"ECM 에이전트가 올림 답 대신 이렇게 답했다: {answer[:200]}") from exc
        server_path, server_file = str(got.get("SERVERPATH", "")), str(got.get("SERVERFILE", ""))
        if got.get("LISTID") != REGISTER_ROW or not server_path or not server_file:
            raise AgentError(f"ECM 에이전트의 올림 답에 서버 자리가 없다: {answer[:200]}")
        return server_path, server_file
