"""P-GPT 게이트웨이 스텁 — 프록시의 `/v1/messages` 길(끝 assistant 떼기 · 느린 비스트리밍 답)을 사내망 밖에서 돌려 보는 최소 구현.

    python -X utf8 mock_gateway.py 18902

* `/v1/messages` 와 `GET {PREFIX}/_mock/last` 만 안다 — 모르는 경로는 404 다.
* `/v1/messages` 는 `Authorization: Bearer <key>`(17 자 이상 · `bad-` 로 시작하지 않는 키)를 요구한다.
"""

from __future__ import annotations

import json
import os
import sys
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlsplit

PREFIX = "/gpgpta01-gpt"
# ── 느린 비스트리밍 답 ────────────────────────────────────────────────────
# 프록시의 비스트리밍 갈래를 사내망 밖에서 재는 자리 — `MOCK_SLOW_SEC` 만큼 침묵한 뒤 `MOCK_ANSWER` 꼴로 답하고,
# 상류가 받은 몸을 `GET {PREFIX}/_mock/last` 로 돌려준다.
SLOW_SEC = float(os.environ.get("MOCK_SLOW_SEC", "0"))
ANSWER = os.environ.get("MOCK_ANSWER", "text")          # text · tool_use · error500
LAST: dict[str, object] = {}


class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self, _format: str, *_args: object) -> None:
        return

    def _send(self, status: int, payload: dict) -> None:
        data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def _body(self) -> tuple[bytes, dict]:
        """(몸 글자 그대로, 파싱한 몸) — 글자 그대로는 프록시가 넘긴 몸을 기록해 두려고 남긴다. 못 읽으면 빈 몸."""
        length = int(self.headers.get("Content-Length", "0") or "0")
        if not length:
            return b"", {}
        raw = self.rfile.read(length)
        try:
            return raw, json.loads(raw)
        except ValueError:
            return raw, {}

    def _authorized(self) -> bool:
        header = self.headers.get("Authorization", "")
        key = header[7:] if header.startswith("Bearer ") else ""
        # "bad-" 로 시작하는 키는 게이트웨이가 거부하는 키로 본다(키 교체 전 검증 시험용)
        if len(key) < 17 or key.startswith("bad-"):
            self._send(401, {"error": {"code": "P001", "message": "인증 실패"}})
            return False
        return True

    def do_GET(self) -> None:  # noqa: N802
        parsed = urlsplit(self.path)
        if parsed.path == f"{PREFIX}/_mock/last":
            # 시험 전용 창구 — 상류가 마지막으로 받은 /v1/messages 를 그대로 보여 준다.
            # 게이트웨이에는 없는 경로이고 키가 안 실리므로 인증 밖에 둔다.
            self._send(200, dict(LAST))
            return
        if not self._authorized():
            return
        self._send(404, {"error": {"message": f"unknown path {parsed.path}"}})

    def do_POST(self) -> None:  # noqa: N802
        parsed = urlsplit(self.path)
        # 인증 실패로 401 을 보내더라도 본문은 먼저 읽어 둔다. 안 읽으면 keep-alive
        # 연결에 본문이 남아 같은 연결의 다음 요청이 501 로 깨진다.
        raw, body = self._body()
        if not self._authorized():
            return
        path = parsed.path

        if path == f"{PREFIX}/v1/messages":
            # 상류가 무엇을 받았나 — stream 값과 몸 전체를 남긴다
            LAST.clear()
            LAST.update({
                "stream": body.get("stream"),
                "model": body.get("model"),
                "answer": ANSWER,
                "raw": raw.decode("utf-8", "replace"),
            })
            self._send(*self._messages_answer(body))
            return

        self._send(404, {"error": {"message": f"unknown path {path}"}})

    @staticmethod
    def _messages_answer(body: dict) -> tuple[int, dict]:
        """`/v1/messages` 에 줄 (상태, 답) — `MOCK_ANSWER` 가 text · tool_use · error500 꼴을 고르고, `MOCK_SLOW_SEC` 만큼 침묵한 뒤 낸다."""
        # 프록시가 prefill 을 떼지 못하면 400 을 낸다 — 떼기가 도는지 드러내는 표지다(실물 게이트웨이는 지금 prefill 을 받는다)
        messages = body.get("messages") or []
        if messages and messages[-1].get("role") != "user":
            return 400, {"type": "error", "error": {"message": "assistant prefill 은 허용되지 않습니다."}}
        if SLOW_SEC > 0:
            # 오래 생각하는 턴 흉내 — 비스트리밍이라 이 동안 클라이언트로 갈 바이트가 없다
            time.sleep(SLOW_SEC)
        if ANSWER == "error500":
            return 500, {"type": "error", "error": {"type": "api_error", "message": "mock upstream failure"}}
        if ANSWER == "tool_use":
            return 200, {
                "id": "msg_mock", "type": "message", "role": "assistant",
                "model": body.get("model"),
                "content": [{"type": "tool_use", "id": "toolu_mock", "name": "Read",
                             "input": {"file_path": "C:/일감/x.py", "limit": 10,
                                       "nested": {"a": [1, 2]}}}],
                "stop_reason": "tool_use", "stop_sequence": None,
                "usage": {"input_tokens": 9, "cache_read_input_tokens": 0,
                          "cache_creation_input_tokens": 0, "output_tokens": 21},
            }
        return 200, {
            "id": "msg_mock", "type": "message", "role": "assistant",
            "model": body.get("model"),
            "content": [{"type": "text", "text": "OK"}],
            "stop_reason": "end_turn", "stop_sequence": None,
            "usage": {"input_tokens": 11, "cache_read_input_tokens": 7,
                      "cache_creation_input_tokens": 0, "output_tokens": 3},
        }


def main() -> None:
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 18902
    server = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    server.daemon_threads = True
    print(f"mock gateway on 127.0.0.1:{port}", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
