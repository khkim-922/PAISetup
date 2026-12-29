"""로그인 Edge 에 보고 창을 새 탭으로 열고, 같은 날 먼저 지은 창은 쓰시던 것이 아니면 닫고, 열린 창에 남은 누름과 표시를 읽어 오고 답을 그 창에 적는다 — 누름마다 무엇을 하나는 `presses` 와 그 곁 파일이 정한다. 부르는 곳은 늘 이 PC 의
디버깅 포트(`brief_const.EDGE_HOST`)다 — 메일함에 닿지 않는다.

창의 저장소는 file: 창끼리 하나다(Chromium) — 어느 보고 창에 붙어도 같은 칸을 읽는다.
"""

from __future__ import annotations

import base64
import collections
import contextlib
import datetime as dt
import hashlib
import http.client
import json
import os
import pathlib
import re
import socket
import shutil
import struct
import subprocess
import time
import urllib.parse

import brief_const as C
import clock as T
import proc_base as P
from brief_files import is_window, made_of

EP_PLACES = pathlib.Path(__file__).resolve().parents[2] / "ep-login" / "scripts" / "places.json"   # 형제 스킬 ep-login 이 내준 값 파일 — 읽기만 한다
EP_PORT_WINDOW = EP_PLACES.with_name("port_window.js")   # 형제 스킬 ep-login 의 손 — 로그인 Edge 에 사람의 평소 Edge 로그인을 빌려 준다
TIMEOUT_S = 5                                    # Edge 에 보낸 명령 하나의 답을 기다리는 시한(초) — 페이지가 바쁘면(문서를 싣는 동안) 식은 이보다 오래 막힌다
EVENTS_KEPT = 256                                # 명령의 답을 기다리는 사이 온 사건을 들고 있는 수 — 영역을 안 켜도 Target 사건은 오니 오래된 것부터 버린다
LEND_TIMEOUT_S = 60                              # 빌려 주기 한 판의 시한 — 쿠키 떠내기 · 메일 확인 · 창 띄우기가 몇 초에서 열몇 초다
EDGE_TIMEOUT_S = 2                               # 새 탭을 청하는 한 번의 시한 — 못 받으면 기본 브라우저로 간다
LOAD_WAIT_S = 3                                  # 뒤 탭으로 연 보고 창이 file: 문서가 되기를 기다리는 끝
LOAD_STEP_S = 0.1  # 그 창이 섰나를 다시 보는 사이(초)
SEEN_S = 0.5                                     # 한 걸음 안에서 창을 읽은 답을 다시 쓰는 사이 — 창 곁의 손의 걸음(1초)보다 짧다

# 창의 localStorage 를 읽고 쓰는 식 — 창에서 받은 글로 식을 짓지 않는다. 쓰는 식은 이 손이 지은 JSON 한 덩이만 인자로 받는다
def read_expr(prefixes: list[str]) -> str:
    """열쇠가 `prefixes` 의 하나로 시작하는 칸을 (열쇠, 값)의 JSON 으로 내는 식."""
    return ("JSON.stringify(Object.keys(localStorage).filter(function (k) { return %s.some(function (p) { return k.indexOf(p) === 0; }); })"
            ".map(function (k) { return [k, localStorage.getItem(k)]; }))") % json.dumps(prefixes)


WRITE_EXPR = ("(function (rows) { rows.forEach(function (r) { localStorage.setItem(r[0], r[1]); });"
              " window.dispatchEvent(new StorageEvent(\"storage\")); return rows.length; })(%s)")
QUIET_WRITE = "(function (rows) { rows.forEach(function (r) { localStorage.setItem(r[0], r[1]); }); return rows.length; })(%s)"
# ↑ 숨 표처럼 창이 다시 그릴 까닭이 없는 쓰기 — 저장소 사건을 안 일으킨다(그 창은 2초마다 스스로 숨 표를 읽는다)
SWAP_WRITE = ("(function (k, was, now) { if (localStorage.getItem(k) !== was) return false; localStorage.setItem(k, now); return true; })"
              "(%s, %s, %s)")
# ↑ 누름을 맡는 쓰기 — 창이 그 사이 맺었으면 안 맡는다(맺은 누름을 손이 하면 「못 열었다 · 못 맡김」 뒤에 일이 된다)
WHERE_EXPR = "location.protocol"
TYPING_EXPR = '!!(document.getElementById("ask-in") || {}).value || document.activeElement.matches("input[type=text], textarea")'
# ↑ 「비서에게 부탁하기」에 남은 글이나 커서가 선 글 칸 — 보내시기 전의 글은 저장소에 안 남아 창을 닫으면 사라진다
USED_KEYS = [C.RUN_PREFIX, C.TASK_PREFIX, C.PICK_PREFIX, C.CAL_PREFIX]   # 끝이 그 창에만 서는 칸 — 메일 · 결재 창 · 대화를 연 누름은 열리면 끝이라 안 든다
WS_GUID = "258EAFA5-E914-47DA-95CA-C5AB0DC85B11"   # RFC 6455 의 고정값 — 손잡기 답을 재는 데 쓴다
BROWSER_PATH = re.compile(r"^ws://[^/]+(/devtools/browser/[A-Za-z0-9._-]+)$")


class EdgeGone(Exception):
    """로그인 Edge 에 못 닿았거나 그 답이 꼴이 아니다 — 표시는 그 Edge 에 남는다."""


class NoEdge(EdgeGone):
    """처음부터 로그인 Edge 에 못 닿았다(주고받다 멈춘 것과 다른 끝) — 표시는 그 Edge 에 남는다."""


class PageThrew(EdgeGone):
    """창에서 보낸 식이 넘어졌다 — Edge 와의 이음은 멀쩡하고 그 페이지의 코드가 던졌다. 글은 페이지가 낸 예외의 설명이다."""


class NoWindow(Exception):
    """열린 보고 창(file: 탭)이 없다 — 새로 열지 않는 부름(시계 판의 고름 받기 `clock_round.window_choices`)이 받는다."""


# ── 디버깅 포트 — 브라우저 자리의 CDP 웹소켓 하나 ─────────────────────────────

class Cdp:
    """로그인 Edge 의 디버깅 포트와 웹소켓 하나로 주고받는 이음. 부르는 곳은 늘 `brief_const.EDGE_HOST` 다 — 디버깅 포트의 답에 든 주소에서는 길(path)만 쓴다."""

    def __init__(self, port: int):
        self.next_id = 0
        self.rest = b""
        self.events: collections.deque = collections.deque(maxlen=EVENTS_KEPT)   # 답을 기다리는 사이 온 사건 — `wait_event` 가 먼저 본다
        try:
            status, body = asked("GET", "/json/version", port, TIMEOUT_S)
            info = json.loads(body.decode("utf-8")) if status == 200 else {}
            m = BROWSER_PATH.match(str(info.get("webSocketDebuggerUrl") or ""))
            if not m:
                raise EdgeGone("디버깅 포트가 브라우저 자리를 안 댔다")
            self.sock = socket.create_connection((C.EDGE_HOST, port), timeout=TIMEOUT_S)
            self._handshake(port, m.group(1))
        except (OSError, http.client.HTTPException, ValueError) as exc:
            raise EdgeGone(str(exc)) from exc

    def _handshake(self, port: int, path: str) -> None:
        """웹소켓을 연다 — 안 받으면 EdgeGone. Origin 을 안 싣는다 — Chromium 은 Origin 이 든 손잡기만 --remote-allow-origins 로 거른다."""
        key = base64.b64encode(os.urandom(16)).decode("ascii")
        self.sock.sendall((f"GET {path} HTTP/1.1\r\nHost: {C.EDGE_HOST}:{port}\r\nUpgrade: websocket\r\nConnection: Upgrade\r\n"
                           f"Sec-WebSocket-Key: {key}\r\nSec-WebSocket-Version: 13\r\n\r\n").encode("ascii"))
        while b"\r\n\r\n" not in self.rest:
            self._fill()
        head, self.rest = self.rest.split(b"\r\n\r\n", 1)
        lines = head.decode("latin-1").split("\r\n")
        want = base64.b64encode(hashlib.sha1((key + WS_GUID).encode("ascii")).digest()).decode("ascii")
        accept = [v.split(":", 1)[1].strip() for v in lines[1:] if v.lower().startswith("sec-websocket-accept:")]
        if lines[0].split(" ")[1:2] != ["101"] or accept != [want]:
            raise EdgeGone(f"웹소켓 손잡기를 안 받았다({lines[0][:60]})")

    def _fill(self) -> None:
        """웹소켓에서 받은 바이트를 남은 몫에 덧붙인다 — 끊겼으면 EdgeGone."""
        chunk = self.sock.recv(65536)
        if not chunk:
            raise EdgeGone("웹소켓이 끊겼다")
        self.rest += chunk

    def _take(self, n: int) -> bytes:
        """받은 바이트의 앞 `n` 바이트를 떼어 낸다 — 모자라면 더 받는다."""
        while len(self.rest) < n:
            self._fill()
        out, self.rest = self.rest[:n], self.rest[n:]
        return out

    def _send(self, opcode: int, payload: bytes) -> None:
        """웹소켓 틀 하나를 보낸다. 늘 가린다(mask) — RFC 6455 가 손님 쪽에 시키는 것이다."""
        mask = os.urandom(4)
        n = len(payload)
        if n < 126:
            size = bytes([0x80 | n])
        elif n < 1 << 16:
            size = bytes([0x80 | 126]) + struct.pack(">H", n)
        else:
            size = bytes([0x80 | 127]) + struct.pack(">Q", n)
        self.sock.sendall(bytes([0x80 | opcode]) + size + mask + bytes(b ^ mask[i % 4] for i, b in enumerate(payload)))

    def _message(self) -> str:
        """웹소켓 글 하나를 받는다 — 조각을 잇고, 핑에는 퐁으로 답하고, 닫힘이면 EdgeGone."""
        parts: list[bytes] = []
        while True:
            b0, b1 = self._take(2)
            n = b1 & 0x7F
            if n == 126:
                n = struct.unpack(">H", self._take(2))[0]
            elif n == 127:
                n = struct.unpack(">Q", self._take(8))[0]
            mask = self._take(4) if b1 & 0x80 else b""
            data = self._take(n)
            if mask:
                data = bytes(b ^ mask[i % 4] for i, b in enumerate(data))
            opcode = b0 & 0x0F
            if opcode == 0x8:
                raise EdgeGone("Edge 가 웹소켓을 닫았다")
            if opcode == 0x9:
                self._send(0xA, data)
            elif opcode in (0x0, 0x1, 0x2):
                parts.append(data)
                if b0 & 0x80:
                    return b"".join(parts).decode("utf-8")

    def call(self, method: str, params: dict | None = None, session: str | None = None) -> dict:
        """명령 하나를 보내고 같은 번호의 답을 기다린다 — 사이에 오는 사건은 `events` 에 둔다. CDP 가 오류로 답하면 EdgeGone."""
        self.next_id += 1
        msg: dict = {"id": self.next_id, "method": method, "params": params or {}}
        if session:
            msg["sessionId"] = session
        try:
            self._send(0x1, json.dumps(msg).encode("utf-8"))
            while True:
                got = json.loads(self._message())
                if got.get("id") == self.next_id:
                    break
                if "method" in got:
                    self.events.append(got)
        except (OSError, ValueError) as exc:
            raise EdgeGone(f"{method}: {exc}") from exc
        if "error" in got:
            raise EdgeGone(f"{method}: {got['error']}")
        return got.get("result") or {}

    def wait_event(self, method: str, session: str | None, seconds: float, match=lambda params: True) -> dict:
        """사건 하나(`method` · 그 탭 · `match(params)` 가 참)를 `seconds` 안에 기다려 그 params 를 낸다 — 명령의 답을 기다리는 사이 온 것부터
        본다. 문서를 싣는 동안 페이지에 식을 보내면 그 식은 싣기가 끝날 때까지 막힌다 — 상태를 식으로 묻지 않고 브라우저가 내는 사건을
        받는다. 못 받으면 EdgeGone."""
        end = time.monotonic() + seconds
        while True:
            for ev in list(self.events):
                if ev.get("method") == method and ev.get("sessionId") == session and match(ev.get("params") or {}):
                    self.events.remove(ev)
                    return ev.get("params") or {}
            left = end - time.monotonic()
            if left <= 0:
                raise EdgeGone(f"{method}: {seconds}초 안에 안 왔다")
            try:
                self.sock.settimeout(left)   # 기다리는 끝은 부른 쪽의 것이다 — 한 명령의 끝(TIMEOUT_S)으로 자르면 사건 사이의 틈에서 끊긴다
                got = json.loads(self._message())
            except TimeoutError as exc:
                raise EdgeGone(f"{method}: {seconds}초 안에 안 왔다") from exc
            except (OSError, ValueError) as exc:
                raise EdgeGone(f"{method}: {exc}") from exc
            finally:
                with contextlib.suppress(OSError):
                    self.sock.settimeout(TIMEOUT_S)
            if "method" in got:
                self.events.append(got)

    def evaluate(self, session: str, expr: str):
        """탭(`session`)에서 식 하나를 돌려 그 값을 낸다 — 식이 넘어지면 EdgeGone."""
        res = self.call("Runtime.evaluate", {"expression": expr, "returnByValue": True}, session)
        if "exceptionDetails" in res:
            d = res["exceptionDetails"]
            said = str((d.get("exception") or {}).get("description") or d.get("text") or "").strip().splitlines()
            raise PageThrew("창에서 식이 넘어졌다: " + (said[0][:200] if said else ""))
        return (res.get("result") or {}).get("value")

    def close(self) -> None:
        """닫힘 틀을 보내고 소켓을 닫는다 — 이미 끊겼으면 그대로 둔다."""
        try:
            self._send(0x8, b"")
            self.sock.close()
        except OSError:
            pass


def asked(method: str, path: str, port: int, timeout: float) -> tuple[int, bytes]:
    """디버깅 포트의 HTTP 물음 하나 — (상태 값, 몸)."""
    conn = http.client.HTTPConnection(C.EDGE_HOST, port, timeout=timeout)
    try:
        conn.request(method, path)
        got = conn.getresponse()
        return got.status, got.read()
    finally:
        conn.close()


def port() -> int:
    """로그인 Edge 의 디버깅 포트 — `EDGE_DEBUG_PORT` 의 첫 것(쉼표로 여럿일 수 있다), 꼴이 아니면 스킬 ep-login 의 입구가 여는 포트."""
    got = (os.environ.get("EDGE_DEBUG_PORT", "").split(",")[0]).strip()
    if got.isdigit() and 0 < int(got) < 65536:
        return int(got)
    return int(json.loads(EP_PLACES.read_text(encoding="utf-8"))["edge_port"])


def lend() -> None:
    """로그인 Edge(포트 창)에 사람의 평소 Edge 로그인을 빌려 준다 — 메일 링크가 사람의 세션으로 열린다. 포트 창이 없으면 그 손이 로그인 없이 띄운다.
    못 빌렸으면(평소 쿠키가 안 선다 · node 가 없다 · 시한) 아무것도 안 하고 돌아간다."""
    node = shutil.which("node")
    if not node:
        return
    with contextlib.suppress(OSError, ValueError, KeyError, subprocess.SubprocessError):   # 포트를 못 읽어도(값 파일 없음 · 꼴) 빌리기 전의 길로 간다
        env = dict(os.environ, EDGE_DEBUG_PORT=str(port()))
        subprocess.run([node, str(EP_PORT_WINDOW)], env=env, capture_output=True, timeout=LEND_TIMEOUT_S, check=False, **P.quiet())


def open_tab(uri: str) -> str | None:
    """보고 창을 로그인 Edge 의 새 탭에 연다 — 연 탭의 번호(Edge 가 안 댔으면 빈 글), 못 열었으면 None. 먼저 평소 Edge 의 로그인을
    그 Edge 에 빌려 준다(`lend`). 주소 꼬리(`VIA_EDGE`)를 달아, 누르신 표시가 거둬지는 창에서만 단추가 선다. 포트가 닫혔거나 답이 오류면 None — 부르는 쪽이 기본 브라우저로 간다."""
    lend()
    try:
        status, body = asked("PUT", "/json/new?" + uri + "?" + C.VIA_EDGE, port(), EDGE_TIMEOUT_S)   # 새 Chromium 은 PUT 만 받는다
    except (OSError, http.client.HTTPException, ValueError):
        return None
    if status != 200:
        return None
    try:
        return str(json.loads(body).get("id") or "")
    except ValueError:
        return ""


# ── 보고 창 — 붙은 탭 하나와 그 저장소 ───────────────────────────────────────────

class Tab:
    """열린 보고 창 하나 — 붙어 읽고 쓴다. `made` 는 이 손이 뒤 탭으로 연 탭이면 그 탭이다 — 닫을 때 그 탭만 닫는다(사람이 연 창은 안 닫는다)."""

    def __init__(self, cdp: Cdp, target: str, made: str | None = None):
        self.cdp, self.target, self.made = cdp, target, made
        self.last: tuple[list[str], float, list] | None = None   # `seen` 이 든 것 — 물은 열쇠들 · 읽은 때 · 답
        self.session = cdp.call("Target.attachToTarget", {"targetId": target, "flatten": True})["sessionId"]

    def filed(self) -> bool:
        """file: 문서가 섰나 — 새 탭은 about:blank 에서 옮겨 가는 동안 식이 문맥을 잃고 넘어질 수 있어, 그것도 「아직」으로 본다."""
        try:
            return self.cdp.evaluate(self.session, WHERE_EXPR) == "file:"
        except EdgeGone:
            return False

    def stand(self) -> None:
        """file: 문서가 서기를 기다린다 — `LOAD_WAIT_S` 안에 안 서면 EdgeGone."""
        end = time.monotonic() + LOAD_WAIT_S
        while not self.filed():
            if time.monotonic() > end:
                raise EdgeGone("보고 창이 file: 문서로 안 섰다")
            time.sleep(LOAD_STEP_S)

    def read(self, prefixes: list[str]) -> list:
        """저장소의 (열쇠, 값) 가운데 열쇠가 `prefixes` 의 하나로 시작하는 것. 답이 JSON 글이 아니면 EdgeGone."""
        got = self.cdp.evaluate(self.session, read_expr(prefixes)) or "[]"
        try:
            return json.loads(got)
        except (TypeError, ValueError) as exc:
            raise EdgeGone(f"창의 저장소를 읽은 답이 꼴이 아니다({type(exc).__name__})") from exc

    def seen(self, prefixes: list[str]) -> list:
        """`read` 의 답 — `SEEN_S` 안에 같은 것을 읽었고 그 뒤 이 손이 적은 것이 없으면 그 답이다. 종류마다 거두는 걸음 하나가 창을 한 번 읽는다."""
        if self.last is None or self.last[0] != prefixes or time.monotonic() - self.last[1] >= SEEN_S:
            self.last = (prefixes, time.monotonic(), self.read(prefixes))
        return self.last[2]

    def write(self, rows: list[list[str]], quiet: bool = False) -> None:
        """칸들(열쇠, 값)을 창의 저장소에 적는다 — `quiet` 면 창이 다시 그리게 하는 저장소 사건을 안 일으킨다."""
        self.last = None
        self.cdp.evaluate(self.session, (QUIET_WRITE if quiet else WRITE_EXPR) % json.dumps(rows, ensure_ascii=False))

    def swap(self, key: str, old: str | None, new: str) -> bool:
        """그 열쇠의 값이 아직 `old` 그대로면(None 은 빈 칸) `new` 로 바꾼다 — 바꿨으면 True. 창의 글 하나 안에서 읽고 쓰므로 그 사이에 창이 쓸 틈이 없다."""
        self.last = None
        return self.cdp.evaluate(self.session, SWAP_WRITE % tuple(json.dumps(x, ensure_ascii=False) for x in (key, old, new))) is True

    def close(self) -> None:
        """이 손이 뒤 탭으로 연 탭이면 그 탭을 닫는다 — 사람이 연 창은 두고, 못 닫아도 그대로 둔다."""
        if self.made:
            with contextlib.suppress(EdgeGone):
                self.cdp.call("Target.closeTarget", {"targetId": self.made})


def page(cdp: Cdp, fallback: pathlib.Path | None) -> Tab:
    """표시를 읽고 쓸 file: 탭 하나 — 열린 것이 있으면 그것, 없으면 보고 창(`fallback`)을 뒤 탭으로 열고 file: 문서가 서기를 기다린다. `fallback` 이
    없으면 새로 열지 않고 `NoWindow`. 연 탭이 서지 않으면 그 탭을 닫고 `EdgeGone`."""
    pages = [t for t in cdp.call("Target.getTargets").get("targetInfos", [])
             if t.get("type") == "page" and str(t.get("url", "")).startswith("file:")]
    made = None
    if pages:
        target = pages[0]["targetId"]
    elif fallback is None:
        raise NoWindow
    else:
        target = made = cdp.call("Target.createTarget", {"url": fallback.resolve().as_uri(), "background": True})["targetId"]
    try:
        tab = Tab(cdp, target, made)
        tab.stand()
    except EdgeGone:
        if made is not None:
            with contextlib.suppress(EdgeGone):
                cdp.call("Target.closeTarget", {"targetId": made})
        raise
    return tab


def brief_tabs(cdp: Cdp) -> list[tuple[str, str]]:
    """열린 보고 창 — (탭, 파일 이름). file: 탭 가운데 이름이 보고 창의 꼴인 것만. 새로 열지 않는다(사람의 Edge 에 탭이 뜨면 안 된다)."""
    out = []
    for t in cdp.call("Target.getTargets").get("targetInfos", []):
        url = str(t.get("url", ""))
        if t.get("type") != "page" or not url.startswith("file:"):
            continue
        name = urllib.parse.unquote(urllib.parse.urlsplit(url).path).rsplit("/", 1)[-1]
        if is_window(name):
            out.append((t["targetId"], name))
    return out


def close_older(target: str, name: str) -> tuple[int, int]:
    """막 연 보고 창(탭 `target` · 파일 이름 `name`)이 선 뒤에 같은 날 먼저 지은 보고 창의 탭을 닫는다 — (닫은 수, 둔 수). 쓰시던 창은 둔다. 새 창이
    안 섰거나 Edge 에 못 닿으면 더 닫지 않는다."""
    closed = kept = 0
    with contextlib.suppress(EdgeGone), connected() as cdp:
        older = [(t, was) for t, was in brief_tabs(cdp) if t != target and replaced(was, name)]
        if older:
            new = Tab(cdp, target)
            new.stand()
            rows = new.read(USED_KEYS)              # 저장소가 창끼리 하나라 새 창에서 읽는다 — 뒤에 잠든 탭은 답이 늦다
            for tab, was in older:
                if used(rows, was) or typing(cdp, tab):
                    kept += 1
                    continue
                cdp.call("Target.closeTarget", {"targetId": tab})
                closed += 1
    return closed, kept


def replaced(was: str, name: str) -> bool:
    """창 `was` 를 창 `name` 이 갈음하나 — 같은 날 먼저(같은 분에 다시 지으면 이름이 같다) 지은 창이다."""
    old, new = made_of(was), made_of(name)
    return old.date() == new.date() and old <= new


def used(rows: list, name: str) -> bool:
    """그 창에서 맡기거나 고르신 것이 저장소에 남았나 — 그 끝은 그 창에만 선다. 일마다의 표시(「끝난 일」 따위)는 메일 번호로 남아 새 창에도 선다."""
    own = tuple(f"{p}{name}/" for p in (C.TASK_PREFIX, C.PICK_PREFIX))
    return any(key.startswith(own) for key, _ in rows) or any(v.get("brief") == name for _, v in cells(rows, "").values())


def typing(cdp: Cdp, target: str) -> bool:
    """그 창에 아직 안 보내신 글이 있나 — 못 물었으면 있다고 본다."""
    try:
        return cdp.evaluate(Tab(cdp, target).session, TYPING_EXPR) is not False
    except EdgeGone:
        return True


def listening(timeout: float = EDGE_TIMEOUT_S) -> bool:
    """로그인 Edge 의 디버깅 포트가 `timeout` 초 안에 받나."""
    try:
        with socket.create_connection((C.EDGE_HOST, port()), timeout=timeout):
            return True
    except OSError:
        return False


@contextlib.contextmanager
def connected():
    """로그인 Edge 의 디버깅 포트에 붙은 동안 — 그 이음(`Cdp`)을 낸다. 못 닿으면 `NoEdge`. 나가는 길마다 이음을 닫는다."""
    try:
        cdp = Cdp(port())
    except EdgeGone as exc:
        raise NoEdge(str(exc)) from exc
    try:
        yield cdp
    finally:
        cdp.close()


@contextlib.contextmanager
def window(fallback: pathlib.Path | None):
    """열린 보고 창 하나에 붙은 동안 — 그 탭(`page` — 열린 것이 없으면 `fallback` 을 뒤 탭으로 연다)을 낸다. 못 닿으면 `NoEdge`, 창이 없고
    `fallback` 도 없으면 `NoWindow`, 주고받다 멈추면 `EdgeGone`. 나가는 길마다 이 판이 연 탭과 이음을 닫는다. `fallback` 이 있으면 포트가
    닫혔어도 그 Edge 를 창 없이 띄워(`lend`) 한 번 더 붙는다 — 사내 로그인이 평소 Edge 로 끝난 PC 에는 이 Edge 가 아침에 안 떠 있다."""
    if fallback is not None and not listening():
        lend()
    with connected() as cdp:
        tab = page(cdp, fallback)
        try:
            yield tab
        finally:
            tab.close()


def tell_open(rows) -> bool:
    """열린 보고 창에 칸들(`rows()` 의 답)을 적는다 — 창이 없거나 Edge 에 못 닿으면 아무것도 안 한다(탭을 안 연다 · `rows` 도 안 부른다).
    적었나."""
    try:
        with window(None) as tab:
            tab.write(rows())
            return True
    except (EdgeGone, NoWindow):
        return False


# ── 저장소의 칸 — 창이 남긴 값 ─────────────────────────────────────────────────

def packed(value: dict) -> str:
    """창의 저장소 칸 하나에 적을 글."""
    return json.dumps(value, ensure_ascii=False)


def cells(rows: list, prefix: str) -> dict[str, tuple[str, dict]]:
    """창에서 읽은 칸 가운데 그 머리의 것 — {열쇠의 나머지: (값 그대로, 값)}. 값이 JSON 사전이 아니면 버린다."""
    out = {}
    for row in rows if isinstance(rows, list) else []:
        if not (isinstance(row, list) and len(row) == 2 and all(isinstance(x, str) for x in row)) or not row[0].startswith(prefix):
            continue
        try:
            value = json.loads(row[1])
        except ValueError:
            continue
        if isinstance(value, dict):
            out[row[0][len(prefix):]] = (row[1], value)
    return out


def stored(rows: list, prefix: str) -> list[tuple[str, dict]]:
    """`cells` 를 (열쇠의 나머지, 값)으로 — 남긴 때 차례."""
    return sorted(((k, v) for k, (_, v) in cells(rows, prefix).items()), key=lambda t: str(t[1].get("at", "")))


def pressed_at(value: dict) -> dt.datetime | None:
    """누르신 때 — 이 PC 의 시각. 꼴이 아니면 None."""
    at = T.parse(value.get("at"))
    return at.astimezone() if at else None
