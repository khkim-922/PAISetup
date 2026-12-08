"""가짜 상류 — 사내 P-GPT 게이트웨이가 **실제로 이렇게 굴더라**는 무늬와 그 실물 바이트의 한 벌.

⚠ **진본은 여기다** — 회사에서 새 꼴을 겪으면 이 파일에 무늬 하나를 더한다. 쓰는 쪽은 셋이다:
  - 아뜰리에 `_check/_fake_gateway.py` — 이 파일을 그대로 빌린 사본이다(`borrowed_check` 가 낡음을 잰다).
    아래 `handler` 와 무늬 이름은 그쪽 검사가 부르는 꼴 그대로라, 이름과 동작을 바꾸면 그쪽 검사가 깨진다.
  - 같은 폴더의 `gateway_probe.py` — 벽 문장(`WALL_SENTENCE`)을 여기서 받는다. 씨앗을 복사한 동료 저장소에서도
    두 파일이 나란히 앉으므로 같은 폴더에서 부른다.
  - 사내 프록시 시험 `posco/pgpt-proxy/Test-ProxyFaults.py` — 바이트를 경로로 불러 쓴다(`proxy_rig.py` 의 성한
    스트림은 실물이 아닌 합성 프레임이라 여기 안 기댄다).
각 쪽의 판정(무엇을 기대하나)은 여기 안 든다 — 배관마다 처방이 달라도 되고, 여기 모으는 것은 상류의 얼굴뿐이다.
잘림 · 쪼갠 봉투 · 느린 틈 같은 인위적 고장도 안 든다 — 그것은 각 시험의 연장이지 상류의 얼굴이 아니다.

좌표 — atelier#345(접기의 벽) · atelier#346(중계가 그 판을 「벽」으로 찍나) · atelier 결정 0309(머리 없는 판) ·
실측 무늬는 atelier `output/_patch.RCS234-R700064.log` 와 `_check/log/stall-vscode-gateway-20260827.log`.

`handler` 를 쓰는 검사는 아뜰리에의 `fold_wall_check` · `cut_resume_check` 다 — 그 벽 앞에서 얼마나
기다리나를 잰다. 상류 흉내를 검사 몸통 밖 한 벌로 두어, 그 상류를 새로 쓰는 검사도 같은 게이트웨이를 흉내 낸다.

흉내 내는 무늬 — 실물에서 실제로 본 것만 든다(목록의 진본은 `MODES`):

  `wall`      스트리밍 → `message_start` 만 보내고 `wall` 초 조용히 있다가 **닫는다**
              비스트리밍 → `plain_wall` 초 물고 있다가 504
              ← atelier#345 의 그 판. 실물 값 180 + 300 = 480초.
  `flow`      스트리밍이 흐른다 — 글자 조각과 종료 사유가 온다
              ← 양성 대조. 둘 다 벽이면 재는 자가 못 가르는 것이다.
  `err_timeout` 스트리밍 → `message_start` 뒤 `err_at` 초에 시간 초과 오류 이벤트를 내고 닫는다
              ← atelier#377 의 그 판. 실물은 `message_start` 뒤 122초에 온다.
  `err_reject`  같은 자리에서 진짜 거절 오류 이벤트를 낸다
              ← 음성 대조. 되부름이 좁은가를 재려면 「안 되부르는 것」이 있어야 한다.
  `wall_frame`  스트리밍 → `message_start` · 글자 조각 하나를 보내고 `wall` 초 뒤 **벽 오류 프레임**을
              내고 닫는다 ← claude-config `posco/ENV-posco.md` 「스트림 180초 컷」의 그 판(글이
              흐르던 중 180.1초에 그 프레임으로 끊겼다).
  `headless`  **응답 머리를 안 보낸다** — `wall` 초 물고 있다가 아무 답 없이 닫는다
              ← 머리 없이 212.75초 · 290초를 선 회사 판(atelier 결정 0309). 부르는 쪽 머리 한도가 `wall` 보다
              짧아야 그 한도가 운다 — 가짜가 먼저 닫으면 「한도에 끊었다」가 아니라 「저쪽이 닫았다」를 잰다.
  `headless_once` 첫 요청만 `headless`, 둘째부터 `flow` ← 같은 봉투를 바로 다시 보내니 선 판.
  `pre500_wall` 머리 **대신** 시한 문구를 실은 HTTP 500 을 곧바로 낸다(`PRE500_WALL`)
  `pre500_plain` 머리 대신 시한 문구 없는 HTTP 500 을 곧바로 낸다(`PRE500_PLAIN`) ← 음성 대조.
  `pre504`    머리 대신 앞단 기본 몸통의 504 를 곧바로 낸다(`FRONT_504`)
  `tool_then_headless` 첫 요청은 줄 교체 부름 한 건으로 흐르고(굳은 쌍 하나), 둘째부터 `headless`
              ← 쌍을 굳힌 뒤 머리 없이 진 바퀴가 그 쌍을 지키나.

무늬 없이 바이트로만 드는 것 — 부르는 쪽이 제 서버로 낸다: `WALL_SENTENCE` · `WALL_500` · `SPEND_429` ·
`FRONT_502` · `FRONT_503` · `C055_504`.

⚠ **닫는 것으로 끝을 말한다** — HTTP/1.0 으로 서서 길이를 안 싣는다. 스트림이 200 으로
  이미 열린 뒤라 게이트웨이도 상태 코드를 못 되돌리고 TCP 를 닫는 수밖에 없다. 같은 꼴이라야
  부르는 쪽에 같은 것이 떨어진다.
초를 안 박는다 — `wall`·`plain_wall` 은 부르는 쪽이 준다. 실물 자로 재면 한 판에 몇 분이 걸려
검사가 안 돌고, 줄인 자로도 무늬는 같다.
"""
import json
import time
from http.server import BaseHTTPRequestHandler

# 사내 게이트웨이가 벽 판에서 실제로 보내는 것 — 267바이트 자리(#346 의 그 숫자)다.
START = 'data: {"type":"message_start","message":{"usage":{}}}'
DELTA = 'data: {"type":"content_block_delta","delta":{"type":"text_delta","text":"조각"}}'
STOPPED = 'data: {"type":"message_delta","delta":{"stop_reason":"end_turn"},"usage":{}}'
# 스트림이 200 으로 열린 뒤에 오는 오류 이벤트 둘 — 같은 자리에서 오지만 뜻이 반대다.
# ⚠ **글자는 회사 로그에 찍힌 그 줄 그대로다** (#377 · #351 Sol 5.6 표) — `providers.GATEWAY_TIMEOUT_*`
#   은 거기서 나온 값이라, 검체를 그 상수로 지으면 재는 자와 재이는 것이 같아져 판정이 늘 초록이 된다.
ERR_TIMEOUT = "data: " + json.dumps(
    {"type": "error", "error": {"message": "upstream timeout",
                                "code": "C054", "type": "server_error"}})
# 되부르면 안 되는 쪽 — 자격·봉투가 틀린 판이다. 여섯 바퀴를 돌아도 같은 말로 끝난다.
ERR_REJECT = "data: " + json.dumps(
    {"type": "error", "error": {"message": "invalid api key",
                                "code": "C001", "type": "invalid_request_error"}})
# 앞단(HAProxy)이 내는 그 몸통 — 원문 92자는 `output/_gateway_reject.log` 가 든다.
FRONT_504 = (b"<html><body><h1>504 Gateway Time-out</h1>\n"
             b"The server didn't respond in time.\n</body></html>\n")

# 벽이 오류 프레임으로 온 판 — ⚠ **글자는 ENV-posco 에 적힌 실물 바이트 그대로다.**
#   `providers.GATEWAY_WALL_MARK` 로 짓지 않는다(위 `ERR_TIMEOUT` 과 같은 까닭).
# 벽이 남기는 문장 — 실물은 claude-config `posco/ENV-posco.md` 「스트림 180초 컷」 행(회사 직결 2026-09-17).
WALL_SENTENCE = ("내부 서버 오류: HTTP request execution did not complete before the "
                 "specified timeout configuration: 180000 millis")
WALL_FRAME = "event: error\ndata: " + json.dumps(
    {"type": "error", "error": {"type": "api_error", "message": WALL_SENTENCE}}, ensure_ascii=False)
# 같은 벽이 머리 전에 닿아 HTTP 500 몸통으로 온 꼴 — 사내 프록시 시험의 `exec-cut` 판이 이 바이트를 낸다.
WALL_500 = json.dumps(
    {"type": "error", "error": {"type": "api_error", "message": WALL_SENTENCE}},
    ensure_ascii=False, separators=(",", ":")).encode("utf-8")

# 응답 머리 **대신** 오는 HTTP 오류 몸통 둘 — 머리가 안 온 판(결정 0309)의 게이트웨이 얼굴이다.
# ⚠ **글자는 실물 바이트 그대로다** — `providers.GATEWAY_WALL_MARK` 로 짓지 않는다(위 `ERR_TIMEOUT` 과 같은 까닭).
#   시간 초과 쪽 원문은 `output/_gateway_reject.log` 의 HTTP 500 칸(머리 없이 290초를 선 계획 부름)이다.
PRE500_WALL = json.dumps(
    {"type": "error", "error": {
        "type": "api_error",
        "message": "내부 서버 오류: Client execution did not complete before the specified "
                   "timeout configuration: 290000 millis"}},
    ensure_ascii=False, separators=(",", ":")).encode("utf-8")
# 되보내면 안 되는 쪽 — 시한 문구가 없는 일반 500. 실물 원문 표본은 없다: 낱말은 사내 오류 카탈로그의
# P099(「서버 내부 오류」 · claude-config `posco/errors-Posco.setting.md`)이고, 봉투는 Messages 경로의 꼴이다.
PRE500_PLAIN = json.dumps(
    {"type": "error", "error": {"type": "api_error", "message": "내부 서버 오류"}},
    ensure_ascii=False, separators=(",", ":")).encode("utf-8")
# 월 비용 한도의 429 — 실물 문구다(사내 프록시 시험 `spend429` 판). 다시 보내라는 머리를 달고 온다.
SPEND_429 = json.dumps(
    {"type": "error", "error": {"type": "rate_limit_error", "message": "월별 비용 한도를 초과했습니다"}},
    ensure_ascii=False).encode("utf-8")
SPEND_429_HEADERS = {"x-should-retry": "true"}
# 앞단(HAProxy)이 머리 대신 내는 기본 몸통 둘 — 표본은 claude-config `posco/gateway-front-haproxy.md`
# 「오류 본문 대조표」. 「뒤쪽 응답이 깨졌다」(502)와 「붙을 자리가 없다」(503) — 둘 다 시간 초과가 아니다.
FRONT_502 = (b"<html><body><h1>502 Bad Gateway</h1>\n"
             b"The server returned an invalid or incomplete response.\n</body></html>\n")
FRONT_503 = (b"<html><body><h1>503 Service Unavailable</h1>\nNo server is available to handle this "
             b"request.\n</body></html>\n")
# 게이트웨이(P-GPT) 제 입으로 낸 504 — 코드 C055 를 싣고 앞단 머리가 없다(claude-config
# `posco/errors-Posco.setting.md` 카탈로그의 C055 행).
C055_504 = json.dumps({"code": "C055", "message": "AI 에이전트 응답 시간이 초과되었습니다"},
                      ensure_ascii=False).encode("utf-8")
# 도구 바퀴 하나 — 줄 교체 부름 한 건과 `tool_use` 종료. 받는 문서(`<p>x</p>` 한 줄)에 실제로 앉는 교체라
# 굳은 쌍이 하나 선다(양끝 증인도 그 줄 그대로다 · 결정 0316) — 뒤 바퀴가 머리 없이 진 판에서 그 쌍이 사나를 재는 검체다.
TOOL_START = "data: " + json.dumps(
    {"type": "content_block_start", "index": 0, "content_block": {
        "type": "tool_use", "id": "toolu_fake_1", "name": "replace_lines", "input": {}}})
TOOL_ARGS = "data: " + json.dumps(
    {"type": "content_block_delta", "index": 0, "delta": {
        "type": "input_json_delta",
        "partial_json": json.dumps({"start": 1, "end": 1, "first_line": "<p>x</p>",
                                    "last_line": "<p>x</p>", "replace": "<p>y</p>"})}})
TOOL_STOP = 'data: {"type":"content_block_stop","index":0}'
TOOL_END = 'data: {"type":"message_delta","delta":{"stop_reason":"tool_use"},"usage":{}}'

MODES = ("wall", "flow", "err_timeout", "err_reject", "wall_frame",
         "headless", "headless_once", "pre500_wall", "pre500_plain", "pre504",
         "tool_then_headless")
# 오류 이벤트를 내는 무늬가 쓰는 봉투 — 무늬 이름 하나로 갈린다.
ERR_BODY = {"err_timeout": ERR_TIMEOUT, "err_reject": ERR_REJECT}
# 머리 대신 곧바로 내는 HTTP 오류 — (상태, 내용 종류, 몸통).
PRE_HEAD = {"pre500_wall": (500, "application/json", PRE500_WALL),
            "pre500_plain": (500, "application/json", PRE500_PLAIN),
            "pre504": (504, "text/html", FRONT_504)}


def handler(mode, seen, wall, plain_wall, err_at=0.0):
    """`_serve.stand()` 에 넘길 요청 손 클래스 — 지나간 요청은 `seen` 에 쌓인다. 모르는 무늬면 ValueError.

    `seen` 의 칸: `stream`(스트리밍으로 물었나) · `accept` · `at`(monotonic 시각).
    접기가 났나를 이 목록이 말한다 — 두 건이면 접은 것이고 한 건이면 안 접은 것이다.

    `err_at` 은 오류 이벤트를 내는 자리(초)이고 부르는 쪽이 준다 — 실물은 122초고 벽은
    180초라, 그 판의 요점이 「벽보다 이른 자리에서 온다」이기 때문이다.
    """
    if mode not in MODES:
        raise ValueError(f"모르는 무늬 {mode} — 아는 것은 {' · '.join(MODES)}")

    class Fake(BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.0"          # 길이를 안 싣고 닫는 것으로 끝을 말한다

        def log_message(self, *a):
            pass

        def do_POST(self):
            n = int(self.headers.get("content-length") or 0)
            body = json.loads(self.rfile.read(n) or b"{}")
            streaming = bool(body.get("stream"))
            seen.append({"stream": streaming,
                         "accept": self.headers.get("accept") or "",
                         "at": time.monotonic()})
            first = len(seen) == 1
            try:
                if (mode == "headless" or (mode == "headless_once" and first)
                        or (mode == "tool_then_headless" and not first)):
                    time.sleep(wall)           # 머리 없이 물고 있다가 아무 답 없이 닫는다
                elif mode in PRE_HEAD:
                    self._pre_head(*PRE_HEAD[mode])
                elif mode == "tool_then_headless":
                    self._tool()
                else:
                    self._stream() if streaming else self._plain()
            except OSError:
                pass          # 이쪽이 먼저 끊은 판 — 가짜가 넘어질 자리가 아니다

        def _say(self, line):
            self.wfile.write((line + "\n\n").encode("utf-8"))
            self.wfile.flush()

        def _pre_head(self, status, ctype, payload):
            self.send_response(status)
            self.send_header("content-type", ctype)
            self.send_header("content-length", str(len(payload)))
            self.end_headers()
            self.wfile.write(payload)

        def _tool(self):
            self.send_response(200)
            self.send_header("content-type", "text/event-stream")
            self.end_headers()
            for line in (START, TOOL_START, TOOL_ARGS, TOOL_STOP, TOOL_END):
                self._say(line)

        def _stream(self):
            self.send_response(200)
            self.send_header("content-type", "text/event-stream")
            self.end_headers()
            self._say(START)                   # 여기까지는 벽 판에서도 늘 온다
            if mode in ("flow", "headless_once"):
                self._say(DELTA)
                self._say(STOPPED)
                return
            if mode == "wall_frame":
                self._say(DELTA)               # 글이 흐르던 중이다 — 받아 둔 조각이 있다
                time.sleep(wall)
                self._say(WALL_FRAME)
                return
            if mode in ERR_BODY:
                # 벽보다 이른 자리에서 오류로 죽는다 — 그 자리가 이 무늬의 전부다.
                time.sleep(err_at)
                self._say(ERR_BODY[mode])
                return
            time.sleep(wall)                   # …그리고 조용하다

        def _plain(self):
            time.sleep(plain_wall)             # 앞단이 물고 있는 구간
            self.send_response(504)
            self.send_header("content-type", "text/html")
            self.send_header("content-length", str(len(FRONT_504)))
            self.end_headers()
            self.wfile.write(FRONT_504)

    return Fake
