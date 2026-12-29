"""로컬 프록시가 게이트웨이의 비정상 응답을 올바르게 넘기는지 본다.

게이트웨이를 흉내 내는 작은 서버를 띄우고, 복사한 프록시를 다른 포트에서 돌려 확인한다.

    python -X utf8 posco/pgpt-proxy/Test-ProxyFaults.py

* 도중에 끊긴 응답은 클라이언트도 잘린 응답으로 받는다(전에는 정상 종료처럼 보였다)
* 본문을 다 보내기 전에 온 응답(413)은 그대로 넘기고, 다시 보내지 않는다
* 풀에 죽은 연결이 여럿 있어도 새 연결로 한 번 더 시도해 성공한다
* 짝 없는 surrogate 가 든 요청에도 응답한다
* ``..`` 경로는 막는다
* 상류 SSE 가 침묵하면 주석을 흘리고, 게이트웨이의 ``error`` 프레임은 세어 요청 번호와 함께 기록한다
* 하이쿠 모델 이름은 게이트웨이에 있는 소넷으로 바꿔 보낸다
* 상류 스트림 요청에 응답 머리가 한도(제 손잡이 PGPT_PROXY_HEAD_WAIT_LIMIT_SEC) 안에 안 오면 프록시가 500 으로 대신 끊고 head_cuts 로 센다 —
  한도 안의 머리 · 압축의 비스트리밍 길 · 비스트리밍 요청은 그대로 기다린다. 층은 쓰는 사람의 계약이고,
  게이트웨이가 스트림 시한을 늘 지키게 되거나 프록시가 머리 기다림 한도를 걷으면 이 판정 다섯을 걷는다
* 게이트웨이의 월 비용 한도 429 에는 ``x-should-retry: false`` 하나만 붙여 넘긴다 — 빠지면 SDK 가 같은 429 를
  몇 분씩 다시 보내며 사용자를 묶는데 아무도 모른다. 층은 쓰는 사람의 계약이고, 게이트웨이가 그 429 에 스스로
  ``x-should-retry: false`` 를 달거나 Claude Code 가 그 머리를 안 읽게 되면 걷는다
"""

from __future__ import annotations

import http.client
import json
import os
import shutil
import socket
import subprocess
import sys
import threading
import time

import importlib.util
from pathlib import Path

import proxy_rig
from proxy_rig import free_port

# 회사 게이트웨이의 실물 바이트는 씨앗의 가짜 상류 한 벌이 든다 — 여기서 손으로 다시 적지 않는다.
_FG_PATH = Path(__file__).resolve().parents[2] / "seeds" / "gateway" / "_check" / "_fake_gateway.py"
_spec = importlib.util.spec_from_file_location("_fake_gateway", _FG_PATH)
fg = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(fg)

HEAD_SILENT = b"HEAD-SILENT"   # 이 글자가 든 /v1/messages 요청에는 가짜 게이트웨이가 머리를 늦게 보낸다
HEAD_SILENT_SEC = 2.0
COUNT: dict[str, int] = {}
verdict = proxy_rig.Verdict()
check = verdict.check


def handle(conn: socket.socket) -> None:
    try:
        reader = conn.makefile("rb")
        while True:
            line = reader.readline()
            if not line:
                return
            _method, path, _ = line.decode().split(" ", 2)
            headers: dict[str, str] = {}
            while True:
                raw = reader.readline()
                if raw in (b"\r\n", b"\n", b""):
                    break
                key, value = raw.decode().split(":", 1)
                headers[key.strip().lower()] = value.strip()
            length = int(headers.get("content-length", "0"))
            key = path.split("?")[0].rsplit("/", 1)[-1]
            COUNT[key] = COUNT.get(key, 0) + 1
            if key == "big413":
                conn.sendall(b"HTTP/1.1 413 Payload Too Large\r\nContent-Length: 2\r\nConnection: close\r\n\r\n{}")
                # 실제 서버(nginx 의 lingering close 등)처럼 남은 본문을 읽어 버린 뒤 닫는다. 읽지 않은 채 닫으면
                # Windows 는 RST 를 보내 먼저 보낸 413 까지 클라이언트 쪽에서 버려진다.
                conn.shutdown(socket.SHUT_WR)
                conn.settimeout(5)
                try:
                    while conn.recv(1 << 20):
                        pass
                except OSError:
                    pass
                conn.close()
                return
            body = reader.read(length) if length else b""
            if key == "messages" and HEAD_SILENT in body:
                # 요청을 받고 머리를 안 보내는 게이트웨이 — 프록시의 머리 기다림 한도(시험값 0.7초)보다 길게 침묵한다
                time.sleep(HEAD_SILENT_SEC)
            if key == "trunc":
                conn.sendall(b"HTTP/1.1 200 OK\r\nContent-Length: 1000\r\n\r\n" + b"x" * 446)
                conn.close()
                return
            if key == "sse-trunc":
                conn.sendall(b"HTTP/1.1 200 OK\r\nContent-Type: text/event-stream\r\nTransfer-Encoding: chunked\r\n\r\n")
                for i in range(6):
                    event = b'data: {"i":%d}\n\n' % i
                    conn.sendall(b"%X\r\n" % len(event) + event + b"\r\n")
                conn.close()
                return
            if key.endswith(":streamGenerateContent"):
                # 길이를 선언하고 모자라게 끊는 Gemini 스트림 — read1() 은 예외 없이 빈 바이트로 끝난다
                event = b'data: {"candidates":[]}\r\n\r\n'
                conn.sendall(b"HTTP/1.1 200 OK\r\nContent-Type: text/event-stream\r\nContent-Length: 500\r\n\r\n" + event)
                conn.close()
                return
            if key == "both":
                # 규칙 위반이지만 실제로 보이는 응답: chunked 와 틀린 Content-Length 를 함께 보낸다
                conn.sendall(b"HTTP/1.1 200 OK\r\nContent-Length: 999\r\nTransfer-Encoding: chunked\r\n\r\n"
                             b"A\r\n0123456789\r\n0\r\n\r\n")
                continue
            if key == "sse-ok":
                conn.sendall(b"HTTP/1.1 200 OK\r\nContent-Type: text/event-stream\r\nTransfer-Encoding: chunked\r\n\r\n")
                for i in range(3):
                    event = b'data: {"i":%d}\n\n' % i
                    conn.sendall(b"%X\r\n" % len(event) + event + b"\r\n")
                conn.sendall(b"0\r\n\r\n")
                continue
            if key == "sse-slow":
                # 생각 구간처럼 조각 사이가 긴 스트림 — 프록시는 keepalive 주석으로 메운다(시험은 0.3초 간격으로 띄운다)
                conn.sendall(b"HTTP/1.1 200 OK\r\nContent-Type: text/event-stream\r\nTransfer-Encoding: chunked\r\n\r\n")
                for i in range(2):
                    time.sleep(0.8)
                    event = b'data: {"i":%d}\n\n' % i
                    conn.sendall(b"%X\r\n" % len(event) + event + b"\r\n")
                conn.sendall(b"0\r\n\r\n")
                continue
            if key == "sse-error":
                # 게이트웨이가 180초 시한에 끊을 때의 마지막 프레임(실물 바이트 `fg.WALL_FRAME`) + 요청 번호 머리
                frame = (fg.WALL_FRAME + "\n\n").encode("utf-8")
                conn.sendall(b"HTTP/1.1 200 OK\r\nContent-Type: text/event-stream\r\nTransfer-Encoding: chunked\r\n"
                             b"x-pgpt-request-id: req-test-1\r\n\r\n")
                conn.sendall(b"%X\r\n" % len(frame) + frame + b"\r\n0\r\n\r\n")
                continue
            if key == "exec-cut":
                # 게이트웨이 절단의 다른 얼굴 — SSE 프레임이 아니라 HTTP 500 으로 온 절단.
                # 실제로는 180초 뒤에 오지만, 시험은 PGPT_PROXY_EXECUTION_LIMIT_SEC 를 낮춰 그 자리를 만든다.
                time.sleep(0.6)
                data = fg.WALL_500
                conn.sendall(b"HTTP/1.1 500 Internal Server Error\r\nContent-Type: application/json\r\n"
                             b"x-pgpt-request-id: req-cut-1\r\nContent-Length: %d\r\n\r\n" % len(data) + data)
                continue
            if key == "slow500":
                # 같은 500 이지만 시한과 무관하게 빠르게 진 판 — 절단으로 세지 않아야 한다
                data = b'{"type":"error","error":{"message":"bad request"}}'
                conn.sendall(b"HTTP/1.1 500 Internal Server Error\r\nContent-Type: application/json\r\n"
                             b"Content-Length: %d\r\n\r\n" % len(data) + data)
                continue
            if key == "spend429":
                # 게이트웨이의 월 비용 한도 429(실물 문구) — 다시 보내라는 머리를 달고 와, 프록시가 그것을 갈아 끼우나 본다
                data = fg.SPEND_429
                extra = "".join(f"{k}: {v}\r\n" for k, v in fg.SPEND_429_HEADERS.items()).encode()
                conn.sendall(b"HTTP/1.1 429 Too Many Requests\r\nContent-Type: application/json\r\n" + extra
                             + b"Content-Length: %d\r\n\r\n" % len(data) + data)
                continue
            if key == "short":
                data = b'{"ok":1}'
                conn.sendall(b"HTTP/1.1 200 OK\r\nContent-Length: %d\r\n\r\n" % len(data) + data)
                time.sleep(0.5)   # 짧은 keep-alive 뒤 닫는 게이트웨이
                conn.close()
                return
            # 그 밖의 경로는 본문을 되울린다
            data = json.dumps({"ok": True, "body": body.decode("utf-8", "replace")}).encode()
            conn.sendall(b"HTTP/1.1 200 OK\r\nContent-Type: application/json\r\nContent-Length: %d\r\n\r\n" % len(data) + data)
    except OSError:
        pass
    finally:
        try:
            conn.close()
        except OSError:
            pass


def serve(listener: socket.socket) -> None:
    while True:
        try:
            conn, _ = listener.accept()
        except OSError:
            return
        threading.Thread(target=handle, args=(conn,), daemon=True).start()


def request(port: int, method: str, path: str, body: bytes | None = None) -> tuple[int, bytes, str]:
    """(status, body, error) — 잘린 응답이면 error 에 예외 이름이 들어간다."""
    conn = http.client.HTTPConnection("127.0.0.1", port, timeout=15)
    try:
        conn.request(method, path, body=body, headers={"Content-Type": "application/json"})
        response = conn.getresponse()
        try:
            return response.status, response.read(), ""
        except http.client.IncompleteRead as error:
            return response.status, error.partial, type(error).__name__
    finally:
        conn.close()


def main() -> int:
    up_port, proxy_port = free_port(), free_port()
    listener = socket.socket()
    listener.bind(("127.0.0.1", up_port))
    listener.listen(64)
    threading.Thread(target=serve, args=(listener,), daemon=True).start()

    work = proxy_rig.proxy_copy("pgpt-proxy-faults-")
    env = dict(os.environ, PGPT_PROXY_UPSTREAM=f"http://127.0.0.1:{up_port}", PGPT_PROXY_PORT=str(proxy_port),
               PGPT_PROXY_KEEPALIVE_SEC="0.3",
               # 180초를 기다릴 수 없어 시한을 0.5초로 줄여 절단 자리를 만든다. 폭은 0.2초.
               PGPT_PROXY_EXECUTION_LIMIT_SEC="0.5", PGPT_PROXY_EXECUTION_LIMIT_MARGIN_SEC="0.2",
               # 머리 기다림 한도는 제 손잡이다 — 가짜 게이트웨이가 머리를 늦추는 2초보다 짧게 둔다.
               PGPT_PROXY_HEAD_WAIT_LIMIT_SEC="0.7")
    proc = subprocess.Popen([proxy_rig.PYTHON, str(work / "opus5_proxy.py")], env=env)
    try:
        for _ in range(50):
            try:
                health = json.loads(request(proxy_port, "GET", "/health")[1])
                break
            except OSError:
                time.sleep(0.1)
        else:
            check("프록시가 뜨지 않았습니다",
                  False)
            return 1
        check("/health 가 자기 pid 를 알린다",
              health.get("pid") == proc.pid)

        base = "/gpgpta01-gpt"
        status, _, error = request(proxy_port, "GET", f"{base}/trunc")
        check(f"길이보다 짧게 끊긴 응답은 잘린 것으로 받는다 ({status} {error or '정상 종료'})",
              error == "IncompleteRead")
        status, _, error = request(proxy_port, "GET", f"{base}/sse-trunc")
        check(f"도중에 끊긴 스트림은 잘린 것으로 받는다 ({status} {error or '정상 종료'})",
              error == "IncompleteRead")
        status, _, error = request(proxy_port, "POST", f"{base}/v1beta/models/gemini-3.5-flash:streamGenerateContent?alt=sse", b"{}")
        check(f"길이를 선언한 Gemini 스트림이 모자라게 끝나도 잘린 것으로 받는다 ({status} {error or '정상 종료'})",
              error == "IncompleteRead")
        status, data, error = request(proxy_port, "GET", f"{base}/both")
        check(f"chunked 와 틀린 길이를 함께 보낸 응답도 온전히 넘긴다 ({status} {data!r} {error})",
              status == 200 and not error and data == b"0123456789")
        status, data, error = request(proxy_port, "GET", f"{base}/sse-ok")
        check("끝까지 온 스트림은 그대로",
              status == 200 and not error and data.count(b"data:") == 3)

        status, data, error = request(proxy_port, "GET", f"{base}/sse-slow")
        keepalives = data.count(b": keepalive")
        check(f"상류가 침묵하면 주석을 흘리고 조각은 그대로 넘긴다 ({keepalives} keepalive, {status} {error or '정상 종료'})",
              status == 200 and not error and data.count(b"data:") == 2 and keepalives >= 2)
        status, data, error = request(proxy_port, "GET", f"{base}/sse-error")
        health = json.loads(request(proxy_port, "GET", "/health")[1])
        check(f"게이트웨이 error 프레임은 그대로 넘기고 센다 (stream_errors={health.get('stream_errors')}, keepalives={health.get('keepalives')})",
              status == 200 and not error and b"180000 millis" in data
              and health.get("stream_errors") == 1 and health.get("keepalives", 0) >= 2)
        log_text = (work / "proxy.log").read_text(encoding="utf-8", errors="replace")
        check("스트림 오류 로그에 경과 시간과 게이트웨이 요청 번호가 붙는다",
              "stream error after" in log_text and "gw=req-test-1" in log_text)

        # 월 비용 한도 429 — 다시 보내지 말라는 머리가 붙고 본문은 그대로 간다
        conn = http.client.HTTPConnection("127.0.0.1", proxy_port, timeout=15)
        try:
            conn.request("POST", f"{base}/spend429", body=b"{}", headers={"Content-Type": "application/json"})
            response = conn.getresponse()
            retry_headers, data = response.headers.get_all("x-should-retry"), response.read()
        finally:
            conn.close()
        check(f"월 비용 한도 429 에는 x-should-retry: false 하나만 붙고 본문은 그대로 간다 ({response.status} {retry_headers})",
              response.status == 429 and retry_headers == ["false"] and "비용 한도".encode() in data)

        # SSE 프레임이 아니라 HTTP 500 으로 오는 절단 — stream_errors 는 이것을 못 센다
        before = json.loads(request(proxy_port, "GET", "/health")[1])
        status, data, _ = request(proxy_port, "POST", f"{base}/exec-cut", b"{}")
        after = json.loads(request(proxy_port, "GET", "/health")[1])
        check(f"시한 근방의 HTTP 500 은 실행 절단으로 센다 ({status}, execution_cuts={after.get('execution_cuts')})",
              status == 500 and after.get("execution_cuts") == before.get("execution_cuts", 0) + 1)
        check(f"그 판은 stream_errors 로는 세지 않는다 (겹쳐 세면 빈도가 틀린다) ({after.get('stream_errors')})",
              after.get("stream_errors") == before.get("stream_errors"))
        log_text = (work / "proxy.log").read_text(encoding="utf-8", errors="replace")
        check("절단 로그에 경과 시간과 게이트웨이 요청 번호가 붙는다 (운영팀 문의 근거)",
              "execution cut" in log_text and "gw=req-cut-1" in log_text)

        # 시한과 무관한 500 은 절단이 아니다 — 이것까지 세면 근거가 부풀려진다
        before = json.loads(request(proxy_port, "GET", "/health")[1])
        status, _, _ = request(proxy_port, "POST", f"{base}/slow500", b"{}")
        after = json.loads(request(proxy_port, "GET", "/health")[1])
        check(f"시한 밖의 HTTP 500 은 절단으로 세지 않는다 ({status}, execution_cuts={after.get('execution_cuts')})",
              status == 500 and after.get("execution_cuts") == before.get("execution_cuts"))
        haiku = b'{"model":"claude-haiku-4-5-20251001","messages":[{"role":"user","content":"hi"}]}'
        status, data, _ = request(proxy_port, "POST", f"{base}/v1/messages", haiku)
        check(f"목록을 못 읽으면 하이쿠는 게이트웨이에 선 판(5.5)으로 바꿔 보낸다 ({status})",
              status == 200 and b"claude-haiku-5.5" in data and b"claude-haiku-4-5" not in data)

        status, data, _ = request(proxy_port, "POST", f"{base}/big413", b"x" * (8 * 1024 * 1024))
        check(f"본문을 다 받기 전의 413 은 그대로, 다시 보내지 않는다 ({status}, {COUNT.get('big413')}번)",
              status == 413 and COUNT.get("big413") == 1)

        threads = [threading.Thread(target=request, args=(proxy_port, "POST", f"{base}/short", b"{}")) for _ in range(3)]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join()
        time.sleep(1.0)
        status, _, _ = request(proxy_port, "POST", f"{base}/short", b"{}")
        check(f"풀의 연결이 여럿 죽어 있어도 새 연결로 성공한다 ({status})",
              status == 200)

        lone = b'{"model":"claude-opus-5","messages":[{"role":"user","content":"a\\ud83d b"}]}'
        status, data, _ = request(proxy_port, "POST", f"{base}/v1/messages", lone)
        check(f"짝 없는 surrogate 가 든 요청도 중계한다 ({status})",
              status == 200 and b"ud83d" in data)

        for bad in (f"{base}/../other", f"{base}/%2e%2e/other"):
            status, _, _ = request(proxy_port, "GET", bad)
            check(f"점 세그먼트 경로는 막는다: {bad} ({status})",
                  status == 403)

        # 길이가 숫자가 아니거나 덜 온 본문은 상류로 보내지 않고 400 으로 답한다
        def raw(head: bytes, body: bytes, close_early: bool) -> bytes:
            with socket.create_connection(("127.0.0.1", proxy_port), timeout=5) as sock:
                sock.sendall(head + body)
                if close_early:
                    sock.shutdown(socket.SHUT_WR)
                data = b""
                while True:
                    try:
                        chunk = sock.recv(65536)
                    except OSError:
                        break
                    if not chunk:
                        break
                    data += chunk
                return data
        bad_len = raw(f"POST {base}/v1/messages HTTP/1.1\r\nHost: x\r\nContent-Length: abc\r\n\r\n".encode(), b"{}", False)
        check(f"숫자가 아닌 Content-Length 는 400 ({bad_len[:20]!r})",
              bad_len.startswith(b"HTTP/1.0 400") or bad_len.startswith(b"HTTP/1.1 400"))
        short = raw(f"POST {base}/v1/messages HTTP/1.1\r\nHost: x\r\nContent-Length: 100\r\n\r\n".encode(), b'{"model":', True)
        check(f"덜 온 본문은 상류로 보내지 않고 400 ({short[:20]!r})",
              short.startswith(b"HTTP/1.0 400") or short.startswith(b"HTTP/1.1 400"))
        # 다른 모델로 바꿔 보낸 응답에는 머리글이 붙고 /health 에 따로 센다 — 대체한 200 을 요청한 모델의 답으로 읽지 않게 한다.
        # 앞 시험에 기대지 않게 이 자리에서 직접 보내고 앞뒤 값을 견준다
        before = json.loads(request(proxy_port, "GET", "/health")[1])
        conn = http.client.HTTPConnection("127.0.0.1", proxy_port, timeout=10)
        conn.request("POST", f"{base}/v1/messages", haiku, {"Content-Type": "application/json"})
        sub_response = conn.getresponse()
        sub_header = sub_response.getheader("x-pgpt-model-substituted") or ""
        sub_response.read()
        conn.close()
        after = json.loads(request(proxy_port, "GET", "/health")[1])
        check(f"바꿔 보낸 응답에 x-pgpt-model-substituted 가 붙는다 ({sub_header!r})",
              sub_header == "claude-haiku-4-5-20251001 -> claude-haiku-5.5")
        check("바꿔 보낸 요청을 model_substitutions 로 하나 센다",
              after.get("model_substitutions", 0) - before.get("model_substitutions", 0) == 1)
        check("/health 에 max_request_bytes · execution_cuts_300 칸이 있다",
              "max_request_bytes" in after and "execution_cuts_300" in after)
        plain = http.client.HTTPConnection("127.0.0.1", proxy_port, timeout=10)
        plain.request("POST", f"{base}/v1/messages", b'{"model":"claude-opus-4-7","messages":[{"role":"user","content":"hi"}]}',
                      {"Content-Type": "application/json"})
        plain_response = plain.getresponse()
        check("표기만 고친 요청(4-7 → 4.7)에는 머리글이 붙지 않는다",
              plain_response.getheader("x-pgpt-model-substituted") is None)
        plain_response.read()
        plain.close()

        # 머리를 안 보내는 게이트웨이 — 스트림 요청만 프록시가 한도에서 대신 끊는다
        def head_cuts() -> int:
            # 절단 셈(execution_cuts)은 시한 근방에 진 판도 센다 — 되울림 답은 Anthropic 꼴이 아니라 압축 길이 지고 그 셈에 든다.
            # 그래서 「프록시가 대신 끊었나」는 그 판만 남기는 기록 줄로 잰다
            return (work / "proxy.log").read_text(encoding="utf-8", errors="replace").count("result=head_cut")

        def completes() -> int:
            return (work / "proxy.log").read_text(encoding="utf-8", errors="replace").count(" complete POST ")

        def timed(payload: dict) -> tuple[int, bytes, float, int]:
            before = head_cuts()
            done = completes()
            began = time.monotonic()
            status, data, _ = request(proxy_port, "POST", f"{base}/v1/messages", json.dumps(payload).encode())
            took = time.monotonic() - began
            # complete 줄은 응답을 다 보낸 뒤 finally 에서 적힌다 — 그 줄이 설 때까지 기다린다
            deadline = time.monotonic() + 10
            while completes() == done and time.monotonic() < deadline:
                time.sleep(0.02)
            return status, data, took, head_cuts() - before

        silent = HEAD_SILENT.decode()
        health_before = json.loads(request(proxy_port, "GET", "/health")[1])
        status, data, took, cuts = timed({"model": "claude-opus-5", "stream": True,
                                          "messages": [{"role": "user", "content": silent}]})
        after = json.loads(request(proxy_port, "GET", "/health")[1])
        counted = after.get("head_cuts", 0) - health_before.get("head_cuts", 0)
        mixed = after.get("execution_cuts", 0) - health_before.get("execution_cuts", 0)
        check(f"머리 없는 스트림 요청은 한도에서 500(api_error)으로 끊고 result=head_cut 으로 남긴다 ({status} · {took:.1f}초 · +{cuts})",
              status == 500 and b'"api_error"' in data and took < HEAD_SILENT_SEC - 0.3 and cuts == 1)
        check(f"그 판은 /health 의 head_cuts 로만 센다 — 게이트웨이 절단 셈(execution_cuts)에 안 섞는다 (+{counted} · +{mixed})",
              counted == 1 and mixed == 0)
        status, _, took, cuts = timed({"model": "claude-opus-5", "stream": True,
                                       "messages": [{"role": "user", "content": "hi"}]})
        check(f"한도 안에 머리가 온 스트림 요청은 그대로 흐른다 ({status} · head_cut +{cuts})",
              status == 200 and cuts == 0)
        compact = proxy_rig.COMPACT_PREAMBLE + proxy_rig.COMPACT_TASK + " " + silent
        status, _, took, cuts = timed({"model": "claude-opus-5", "stream": True,
                                       "messages": [{"role": "user", "content": compact}]})
        check(f"압축(상류는 비스트리밍)은 한도를 넘겨도 머리를 기다린다 ({status} · {took:.1f}초 · head_cut +{cuts})",
              status == 200 and took >= HEAD_SILENT_SEC and cuts == 0)
        status, _, took, cuts = timed({"model": "claude-opus-5", "max_tokens": 64,
                                       "messages": [{"role": "user", "content": silent}]})
        check(f"비스트리밍 요청은 한도를 넘겨도 머리를 기다린다 ({status} · {took:.1f}초 · head_cut +{cuts})",
              status == 200 and took >= HEAD_SILENT_SEC and cuts == 0)
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=5)
        except subprocess.TimeoutExpired:
            proc.kill()
        listener.close()
        shutil.rmtree(work, ignore_errors=True)

    print()
    print("전체 통과" if verdict.failures == 0 else f"{verdict.failures} 건 실패")
    return 0 if verdict.failures == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
