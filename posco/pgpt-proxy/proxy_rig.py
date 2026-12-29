"""프록시 시험 장비 — 시험 파일들이 함께 쓰는 바탕. 프록시 싣기 · 빈 포트 · 판정 찍기 · 가짜 게이트웨이와 프록시 함께 띄우기.

부르는 꼴(시험 파일 맨 위)::

    import proxy_rig
    proxy = proxy_rig.load_proxy()
    stack = proxy_rig.Stack(proxy, GatewayHandler)      # 가짜 게이트웨이 + 프록시가 이 프로세스 안에서 선다
    verdict = proxy_rig.Verdict()                       # 출력 꼴 시험: verdict.check(이름, 참거짓, 자세히)

내는 것 — 싣은 프록시 모듈 · 띄운 서버(`stack.port` 가 프록시 포트) · `OK` / `FAIL` 판정 줄.

⚠ 이 모듈을 싣는 순간 표준 출력이 못 적는 글자를 물음표로 바꾸게 된다 — 회사 콘솔(cp949)은 `—` · `✓` 같은 글자에서 print 가
터져 뒤의 검사가 아예 안 도는 일을 막는다.
시험 파일은 `python posco/pgpt-proxy/<파일>` 로 돌아 이 폴더가 `sys.path` 맨 앞에 선다 — 설치기가 베끼는 것은 프록시와 감시자뿐이라
이 모듈은 회사 PC 에 실리지 않는다.
"""
from __future__ import annotations

import http.client
import importlib.util
import json
import shutil
import socket
import sys
import tempfile
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from types import ModuleType
from urllib.parse import urlsplit

HERE = Path(__file__).resolve().parent
PROXY_FILE = "opus5_proxy.py"
# 프록시를 띄우는 파이썬 — 윈도의 가상환경 python.exe 는 진짜 파이썬을 자식으로 띄우는 껍데기라, 그것으로 띄우면 띄운 pid 와 프록시가 대는 pid 가 다르다
PYTHON = getattr(sys, "_base_executable", None) or sys.executable
CLI_MESSAGES_PATH = "/gpgpta01-gpt/v1/messages?beta=true"   # Claude Code 가 사내 PC 에서 메시지를 보내는 경로 — 쿼리까지가 실물이다
# 클라이언트가 레인의 요청에 싣는 머리 이름 — 실물(Claude Code 의 요청)에서 잰 값이다. 프록시의 상수에서 읽어 오면 그 상수가
# 틀려도 초록이다
LANE_ID_HEADER = "x-claude-code-agent-id"
LANE_PARENT_HEADER = "x-claude-code-parent-agent-id"
# 맡기기 러너(claude-background)가 띄운 `claude -p` 의 요청에 그 러너가 싣는 머리 — 러너와 맺은 약속이라 글자로 적는다
RUNNER_HEADER = "x-agent-runner"
SESSION = "aaaaaaaa-bbbb-4ccc-8ddd-eeeeeeeeeeee"
# Claude Code 의 압축 프롬프트 표본 — 프록시는 알아보는 머리 둘(`_COMPACT_*_HEAD`)만 들고, 시험은 이 표본으로 알아보나를 잰다.
# 재이는 코드가 든 글을 불러 쓰면 그 글이 틀려도 초록이다
COMPACT_TASK = (
    "Your task is to create a detailed summary of the conversation so far, "
    "paying close attention to the user's explicit requests and your previous actions."
)
COMPACT_PREAMBLE = (
    "CRITICAL: Respond with TEXT ONLY. Do NOT call any tools.\n\n"
    "- Do NOT use Read, Bash, Grep, Glob, Edit, Write, or ANY other tool.\n"
    "- You already have all the context you need in the conversation above.\n"
    "- Tool calls will be REJECTED and will waste your only turn — you will fail the task.\n"
    "- Your entire response must be plain text: an <analysis> block followed by a <summary> block.\n\n"
)

try:
    sys.stdout.reconfigure(errors="replace")
except (AttributeError, OSError):
    pass


def load_module(name: str, path: Path) -> ModuleType:
    """파일 하나를 `name` 이라는 모듈로 싣는다 — 같은 파일을 이름만 달리 여러 번 실을 수 있다."""
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def load_proxy(name: str = "proxy") -> ModuleType:
    """이 폴더의 프록시를 모듈로 싣는다."""
    return load_module(name, HERE / PROXY_FILE)


def free_port() -> int:
    """지금 비어 있는 로컬 포트 하나 — 깔린 프록시의 포트(18901)를 건드리지 않는다."""
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


def proxy_copy(prefix: str = "pgpt-proxy-") -> Path:
    """프록시를 임시 폴더에 베껴 그 폴더를 낸다 — 띄운 사본의 `proxy.log` · `opus5_proxy.pid` 가 저장소 곁에 안 남는다. 지우기는 부르는 쪽 몫."""
    work = Path(tempfile.mkdtemp(prefix=prefix))
    shutil.copy(HERE / PROXY_FILE, work / PROXY_FILE)
    return work


def sse_event(kind: str, **fields: object) -> bytes:
    """SSE 이벤트 하나 — 게이트웨이가 흘리는 꼴."""
    return ("event: " + kind + "\ndata: " + json.dumps({"type": kind, **fields}, ensure_ascii=False) + "\n\n").encode()


def wait_idle(proxy: ModuleType, seconds: float = 2.0) -> None:
    """프록시가 도는 요청을 다 끝낼 때까지 기다린다 — 끝 정리 줄(`complete`)은 응답을 보낸 뒤에 적힌다."""
    deadline = time.monotonic() + seconds
    while proxy.stats()["active_requests"] and time.monotonic() < deadline:
        time.sleep(0.01)


def ping_due(proxy: ModuleType) -> list:
    """간격이 지난 것으로 치고 데울 대화를 그 자리에서 데운다 — 고른 항목들을 낸다."""
    picked = proxy._WARMER.due(time.monotonic() + 240.0)
    for entry in picked:
        proxy.cache_warm_ping(proxy._WARMER, entry)
    return picked


class QuietHandler(BaseHTTPRequestHandler):
    """가짜 게이트웨이 · 가짜 상대의 바탕 — 요청마다 찍는 접속 기록을 끈다(`protocol_version` 은 상대 흉내마다 다르니 각자 정한다)."""

    def log_message(self, *_args: object) -> None:
        return


class Stack:
    """가짜 게이트웨이와 그 앞의 프록시를 이 프로세스 안에 세운다 — 포트는 빈 것을 받고 `stop()` 이 내린다.

    프록시 모듈의 `LOG_PATH` 를 임시 폴더로, `_UPSTREAM` 을 가짜 게이트웨이로 바꿔 끼운다(`models` 를 주면 `_GATEWAY_MODELS` 도
    그 인자 — `ttl` · `retry` · `timeout` — 로). 모델 목록 조회를 안 끄면 대시 이름 요청이 진짜 게이트웨이 주소로 목록을 물으러 간다.
    """

    def __init__(self, proxy: ModuleType, gateway_handler: type, *, models: dict | None = None, prefix: str = "pgpt-") -> None:
        self.work = tempfile.TemporaryDirectory(prefix=prefix)
        proxy.LOG_PATH = Path(self.work.name) / "proxy.log"
        self.gateway = ThreadingHTTPServer(("127.0.0.1", 0), gateway_handler)
        upstream = f"http://127.0.0.1:{self.gateway.server_port}"
        proxy._UPSTREAM = proxy.UpstreamTarget(upstream)
        if models is not None:
            proxy._GATEWAY_MODELS = proxy.GatewayModelList(upstream, **models)
        self.server = proxy.ProxyServer(("127.0.0.1", 0), proxy.ProxyHandler)
        self._servers: list[ThreadingHTTPServer] = []
        self.serve_also(self.gateway, self.server)

    @property
    def port(self) -> int:
        return self.server.server_port

    def serve_also(self, *servers: ThreadingHTTPServer) -> None:
        """이 스택과 함께 내릴 서버를 더 세운다 — 또 하나의 가짜 상대 따위."""
        for server in servers:
            self._servers.append(server)
            threading.Thread(target=server.serve_forever, daemon=True).start()

    def stop(self) -> None:
        for server in reversed(self._servers):
            server.shutdown()
            server.server_close()
        self.work.cleanup()


START = sse_event("message_start", message={"id": "synthetic"})
STOP = sse_event("message_stop")
CASES: dict[str, dict] = {}


class CaseGateway(QuietHandler):
    """사례표(`CASES`)가 시키는 대로 답하는 가짜 게이트웨이 — 요청의 쿼리가 사례 이름이다. 본문 · 머리 시간 · 조각 사이 시간 · 고정 길이를 사례가 정한다."""

    protocol_version = "HTTP/1.1"

    def handle(self):
        try:
            super().handle()
        except ConnectionError:
            pass

    def do_POST(self):
        request_body = self.rfile.read(int(self.headers.get("Content-Length", 0)))
        case = CASES[urlsplit(self.path).query]
        case["received"] = json.loads(request_body)
        case["calls"] = case.get("calls", 0) + 1
        # per_call — 호출마다 다른 본문(앞 호출이 빈 답이고 뒤 호출이 판정인 분류기 따위). 호출 수가 넘으면 마지막 본문을 되풀이한다
        if case.get("per_call"):
            case["chunks"] = [case["per_call"][min(case["calls"], len(case["per_call"])) - 1]]
        body = b"".join(case["chunks"])
        try:
            delays = case.get("header_delays")
            time.sleep(delays[min(case["calls"], len(delays)) - 1] if delays else case.get("header_delay", 0))
            self.send_response(case.get("status", 200))
            self.send_header("Content-Type", case.get("content_type", "text/event-stream"))
            if case.get("fixed"):
                self.send_header("Content-Length", str(len(body) + case.get("extra_length", 0)))
            else:
                self.send_header("Transfer-Encoding", "chunked")
            self.send_header("x-pgpt-request-id", "test-" + urlsplit(self.path).query)
            self.end_headers()
            time.sleep(case.get("delay", 0))
            for chunk in case["chunks"]:
                if case.get("fixed"):
                    self.wfile.write(chunk)
                else:
                    self.wfile.write(f"{len(chunk):X}\r\n".encode() + chunk + b"\r\n")
                self.wfile.flush()
                time.sleep(case.get("chunk_delay", 0))
            if not case.get("fixed"):
                self.wfile.write(b"0\r\n\r\n")
                self.wfile.flush()
            if case.get("extra_length"):
                self.close_connection = True
        except OSError:
            pass


class CaseBed:
    """`CaseGateway` 앞에 프록시를 세우고 사례 하나를 보내는 시험 바탕(unittest 의 `TestCase` 와 함께 상속) — 시험 클래스가 `proxy` 를 정한다."""

    proxy: ModuleType

    @classmethod
    def setUpClass(cls) -> None:
        cls.proxy.KEEPALIVE_SEC = 0.05
        cls.proxy.EXECUTION_LIMIT_SEC = 0.3
        cls.proxy.EXECUTION_LIMIT_MARGIN_SEC = 0.02
        cls.stack = Stack(cls.proxy, CaseGateway, prefix="pgpt-streams-")

    @classmethod
    def tearDownClass(cls) -> None:
        cls.stack.stop()

    def run_case(self, name, chunks, path="/v1/messages", payload=None, **options):
        """사례 `name` 을 표에 올리고 프록시로 보낸다 — (상태, 머리, 본문, 잘림 예외 이름 또는 None)."""
        CASES[name] = dict(chunks=chunks, **options)
        conn = http.client.HTTPConnection("127.0.0.1", self.stack.port, timeout=5)
        try:
            conn.request("POST", "/gpgpta01-gpt" + path + "?" + name, json.dumps(payload or {}).encode(),
                         {"Content-Type": "application/json"})
            response = conn.getresponse()
            error = None
            try:
                data = response.read()
            except http.client.IncompleteRead as exc:
                data, error = exc.partial, "IncompleteRead"
            # 몸의 끝이 클라이언트에 닿은 뒤에 끝 정리(계수 · 기록)가 돈다
            wait_idle(self.proxy)
            return response.status, dict(response.headers), data, error
        finally:
            conn.close()


class Verdict:
    """출력 꼴 시험의 판정 찍기 — 한 줄에 하나 · 어긋난 이름은 모아 센다."""

    def __init__(self) -> None:
        self.failed: list[str] = []

    def check(self, name: str, ok: bool, detail: object = "") -> bool:
        print(f"{'OK  ' if ok else 'FAIL'} {name}" + ("" if ok else f" — {detail}"))
        if not ok:
            self.failed.append(name)
        return bool(ok)

    @property
    def failures(self) -> int:
        return len(self.failed)
