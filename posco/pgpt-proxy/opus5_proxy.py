"""사내 게이트웨이(P-GPT) 앞의 로컬 호환 프록시.

한 프로세스가 클라이언트 둘의 길을 받아, 본문을 게이트웨이가 받는 꼴로 고쳐 같은 경로로 넘기고 응답은 거의
그대로 중계한다::

    Claude Code           -> http://127.0.0.1:18901/gpgpta01-gpt          (끝에 /v1 없음)
    Codex · OpenAI 호환   -> http://127.0.0.1:18901/gpgpta01-gpt/v1

안티그래비티(agy)는 게이트웨이에 바로 붙는다. 이 문으로 온 Gemini(``/v1beta``) 요청은 고치지 않고 그대로 넘긴다.

부르는 꼴::

    python opus5_proxy.py              # 127.0.0.1:18901 에서 듣는다(PGPT_PROXY_PORT 로 바꾼다)
    python opus5_proxy.py --self-test  # 보정 함수를 스스로 검사하고 끝난다

내는 것 — 고친 요청의 응답 · GET /health 의 상태와 계수 · 제 파일 곁의 proxy.log(1 MB 를 넘으면
proxy.log.1 로 넘긴다)와 opus5_proxy.pid.

무엇을 왜 고치나와 손잡이(PGPT_PROXY_*)는 곁 README 의 「무엇을 쓰고 무엇이 노나」가 든다.
"""

from __future__ import annotations

import fnmatch
import hashlib
import http.client
import io
import json
import os
import queue
import re
import select
import socket
import sys
import threading
import time
import traceback
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Callable
from urllib.parse import quote, unquote_plus, urlsplit

LISTEN_HOST = "127.0.0.1"
# 시험(Test-ProxyFaults.py · pair_check.py 등)만 다른 포트를 쓴다. 설치기는 늘 18901 을 쓴다.
LISTEN_PORT = int(os.environ.get("PGPT_PROXY_PORT", "18901"))
# ⚠ 프로토콜은 http 다 — https 는 연결되지 않는다. 바꾸는 것은 개발 게이트웨이(taigpt) · 시험 스텁일 때뿐이다.
UPSTREAM = os.environ.get("PGPT_PROXY_UPSTREAM", "http://aigpt.posco.net").rstrip("/")
ALLOWED_PREFIX = "/gpgpta01-gpt/"
# 앞 칸은 마지막으로 받은 상류 판(결정 0163 — 33 에 선다), 뒤 칸은 그 위에 우리가 얹은 덩어리 수다.
# ⚠ 설치기는 두 이름을 각각 정수로 읽어 견준다 — 점 찍힌 `VERSION` 을 문자열로 견주면 `"9" > "10"` 이 된다.
VERSION_UPSTREAM = 33
VERSION_OURS = 43
VERSION = f"{VERSION_UPSTREAM}.{VERSION_OURS}"
PID_PATH = Path(__file__).with_name("opus5_proxy.pid")
LOG_PATH = Path(__file__).with_name("proxy.log")
LOG_MAX_BYTES = 1_000_000
MAX_SSE_EVENT_BYTES = 2 * 1024 * 1024
UPSTREAM_TIMEOUT = 600
# 요청 하나가 이만큼 넘게 걸리면 `slow` 줄을 남긴다 — 보통 턴의 길이보다 낮게 잡으면 거의 모든 턴에 붙어 오래 선 판을 못 가른다
SLOW_REQUEST_SEC = 30.0
# 상류 4xx · 5xx 본문은 그대로 중계하면서 이만큼만 곁에 떠 `complete` 줄에 오류 칸(code · type · message)을 남긴다 —
# Codex 는 HTTP 500 의 본문을 버리고 고정 문구(「high demand」)만 보여, 어느 층이 졌나는 이 기록에만 남는다.
ERROR_BODY_LOG_BYTES = 8192
ERROR_FIELD_LOG_CHARS = 200
# 게이트웨이의 월 비용 한도 429 를 다른 429(분당 한도 따위)와 가르는 오류 문구 조각 — 그 달 안에는 다시 보내도 안 풀린다
SPEND_LIMIT_MARKERS = ("비용 한도", "spend limit")
# 클라이언트 SDK 가 읽는 다시 보내기 머리 — `false` 면 429 도 다시 보내지 않는다
SHOULD_RETRY_HEADER = "x-should-retry"
# 자동 모드 분류기(판 없는 claude-sonnet-5) 답의 글을 끝에서 이만큼 `classifier answer` 줄에 남긴다 — 판정 꼴은 글 끝에 선다
CLASSIFIER_TAIL_CHARS = 300


def _env_float(name: str, default: float) -> float:
    try:
        return float(os.environ.get(name, "") or default)
    except ValueError:
        return default


# 게이트웨이는 생각 구간의 조각을 안 흘린다 — 침묵 동안 주석이 없으면 Claude Code 의 바이트 유휴 워치독이 끊는다.
KEEPALIVE_SEC = _env_float("PGPT_PROXY_KEEPALIVE_SEC", 15.0)
_KEEPALIVE_LINE = b": keepalive\n\n"
COMPACT_UNSTREAM = os.environ.get("PGPT_PROXY_COMPACT_UNSTREAM", "1").lower() not in {"0", "false", "off"}
MAX_UNSTREAM_BYTES = 32 * 1024 * 1024
# ── 웹서치 메움 — 왜 메우나는 README 「Claude 웹서치 메움」 칸 ─────────────────────────────────
WEB_SEARCH = os.environ.get("PGPT_PROXY_WEB_SEARCH", "1").lower() not in {"0", "false", "off"}
HOIST_TOOL_IMAGES = os.environ.get("PGPT_PROXY_HOIST_TOOL_IMAGES", "1").lower() not in {"0", "false", "off"}
DOCUMENT_NOTE = os.environ.get("PGPT_PROXY_DOCUMENT_NOTE", "1").lower() not in {"0", "false", "off"}
# 출력 상한에 잘린 도구 호출이 오류로 돌아올 때 그 오류에 상한의 사실을 덧붙인다 — README 「잘린 호출 알림」 칸
TRUNCATION_NOTE = os.environ.get("PGPT_PROXY_TRUNCATION_NOTE", "1").lower() not in {"0", "false", "off"}
# 게이트웨이에 없는 토큰 세기(`/v1/messages/count_tokens`)를 넘기지 않고 여기서 404 로 답한다 — README 「토큰 세기」 칸.
# 끄면 그대로 넘긴다 — 게이트웨이가 그 길을 열었는지 이 문 너머로 잴 때
COUNT_TOKENS_LOCAL = os.environ.get("PGPT_PROXY_COUNT_TOKENS_LOCAL", "1").lower() not in {"0", "false", "off"}
# 수명별 캐시 쓰기 묶음 채움 — 왜 채우나는 README 「캐시 수명 묶음 채움」 칸
FILL_CACHE_TTL =os.environ.get("PGPT_PROXY_FILL_CACHE_TTL", "1").lower() not in {"0", "false", "off"}
# 쉬는 대화의 캐시 데우기 — 게이트웨이의 캐시는 5분 동안 안 읽히면 사라지고, 그 안에 읽히면 수명이 새로 선다. 큰 대화의 마지막
# 실제 요청 뒤 간격마다 이 횟수만큼 그 요청을 max_tokens=1 로 다시 보내 캐시를 읽힌다. 0 이면 끈다.
CACHE_WARM_CYCLES = int(min(max(_env_float("PGPT_PROXY_CACHE_WARM_CYCLES", 3.0), 0.0), 60.0))
# 수명 300초에서 고르는 틱과 게이트웨이의 첫 바이트 기다림을 뺀 간격이다 — 늦게 닿은 요청은 캐시를 읽지 않고 대화를 다시 쓴다.
CACHE_WARM_INTERVAL_SEC = max(_env_float("PGPT_PROXY_CACHE_WARM_INTERVAL_SEC", 270.0), 30.0)
# 함께 드는 대화 수 — 레인 여럿이 도는 동안에도 가장 오래 쉰 메인이 밀려나지 않을 만큼 둔다. 대화마다 정해진 횟수에서 멈추므로
# 사람이 보내지 않은 요청의 끝은 이 수가 아니라 「쉬는 큰 대화 수 × 횟수」다.
CACHE_WARM_SESSIONS = 8
CACHE_WARM_SHAPES = 64       # 꼴 줄을 남긴 열쇠를 기억하는 수 — 넘으면 오래된 것부터 잊는다(다시 오면 줄을 한 번 더 남길 뿐이다)
CACHE_WARM_SHAPE_MARKS = 4   # 한 열쇠에서 기억하는 갈래 값의 수 — 값이 요청마다 흔들리는 칸이 섞여도 줄이 끝없이 늘지 않게
CACHE_WARM_MIN_BYTES = 100_000  # 이보다 작은 몸은 캐시를 놓쳐도 다시 쓰는 값이 작다
CACHE_WARM_TIMEOUT_SEC = 60.0
CACHE_WARM_TICK_SEC = 5.0
# 게이트웨이 캐시의 수명 — 마지막으로 읽힌 때에서 이만큼 지나면 사라진다. /health 의 cache_warm_alive_until 이 대화마다
# 「이미 확보한 수명」을 이 값으로 낸다 — 이어 묻기 값 훅이 그 칸을 읽어, 데우는 레인을 식었다고 막지 않는다.
GATEWAY_CACHE_TTL_SEC = 300.0
# 응답 id 를 /health 에 싣는 글자 — 이어 묻기 값 훅이 셸 패턴으로 그 칸을 가르므로 쉼표 · 따옴표 · 중괄호가 들면 안 된다
_WARM_MESSAGE_ID = re.compile(r"[A-Za-z0-9_-]{1,128}")
# 서브에이전트(레인)의 요청에만 서는 머리 — 값은 그 레인의 번호라 턴을 넘어 같고 레인마다 다르다. 메인의 요청에는 없다.
# 레인은 멈추면 데우지 않는다(`cache_warm_holds`). 클라이언트가 이 머리를 안 보내면 모든 대화가 메인으로 보여 다 데워진다
LANE_ID_HEADER = "x-claude-code-agent-id"
# 레인이 띄운 레인의 요청에만 서는 머리 — 값은 띄운 레인의 번호다. 메인이 띄운 레인의 요청에는 없다
LANE_PARENT_HEADER = "x-claude-code-parent-agent-id"
# 레인이 일을 마치며 부르는 보고 도구 — 이 호출만으로 멈춘 레인은 도구 결과를 기다리는 것이 아니라 끝난 것이다
LANE_REPORT_TOOL = "SubagentHandback"
# 맡기기 러너(claude-background)가 띄운 `claude -p` 의 요청에만 서는 머리 — 러너가 `ANTHROPIC_CUSTOM_HEADERS` 로 싣고, 클라이언트는
# 그 머리를 그 대화와 그 레인의 모든 요청에 싣는다. 그 대화는 레인처럼 도구 결과를 기다릴 때만 담는다(`cache_warm_holds`)
RUNNER_HEADER = "x-agent-runner"
# 러너가 도는 동안 「이 세션(의 이 레인)이 나를 기다린다」를 알려 오는 로컬 문 — 상류로 안 넘긴다. 몸은 {"session", "lane"}
RUNNER_WAIT_PATH = "/runner-wait"
_RUNNER_LANE = re.compile(r"[A-Za-z0-9_-]{0,128}")
WEB_SEARCH_MODEL = os.environ.get("PGPT_PROXY_WEB_SEARCH_MODEL", "gemini-3.8-flash").strip()
# 상류 기본 시한(600초)을 따르면 막힌 게이트웨이 앞에서 CLI 가 10분씩 묶인다.
WEB_SEARCH_TIMEOUT = _env_float("PGPT_PROXY_WEB_SEARCH_TIMEOUT", 90.0)
# CLI 2.1.293 의 문구다 — CLI 가 바꾸면 메움이 멎는다(/health 의 web_search_filled 가 안 오른다).
_WEB_SEARCH_PROMPT_HEAD = "Perform a web search for the query: "
# 경로 시한(180 · 300초) 안에 끝나는 크기 — 셈은 README 「출력 상한」 칸. 0 이면 클라이언트 값 그대로.
STREAM_MAX_TOKENS = int(_env_float("PGPT_PROXY_STREAM_MAX_TOKENS", 12500))
NONSTREAM_MAX_TOKENS = int(_env_float("PGPT_PROXY_NONSTREAM_MAX_TOKENS", 18000))
# 100만 입력 토큰을 읽는 초 — 켜면 큰 본문의 출력 상한을 그만큼 더 낮춘다. 기본 0(끔) · 값은 README 「입력 크기로
# 출력 상한 낮추기」 칸.
INPUT_READ_SEC_PER_MTOK = _env_float("PGPT_PROXY_INPUT_READ_SEC_PER_MTOK", 0.0)
_INPUT_BYTES_PER_TOKEN = 3.0
_OUTPUT_SEC_PER_TOKEN = 0.015  # 잰 최악값 — 출력 토큰당 15.0ms
_TURN_BASE_SEC = 1.2
STREAM_LIMIT_SEC = 180.0  # 게이트웨이의 스트리밍 실행 시한(오류 문구 「timeout configuration: 180000 millis」)
NONSTREAM_LIMIT_SEC = 300.0  # 앞단 HAProxy 의 504 시한(잰 값 300.0~300.3초)
# 상한 계산은 절단 판정 손잡이(EXECUTION_LIMIT_SEC)가 아니라 이 실측 시한을 쓴다 — 그 손잡이를 낮춰 절단을 흉내 내는
# 시험이 상한까지 바닥으로 끌어내리지 않게 한다
_CAP_MARGIN_SEC = 5.0
_COMPACT_TASK = (
    "Your task is to create a detailed summary of the conversation so far, "
    "paying close attention to the user's explicit requests and your previous actions."
)
_COMPACT_PREAMBLE = (
    "CRITICAL: Respond with TEXT ONLY. Do NOT call any tools.\n\n"
    "- Do NOT use Read, Bash, Grep, Glob, Edit, Write, or ANY other tool.\n"
    "- You already have all the context you need in the conversation above.\n"
    "- Tool calls will be REJECTED and will waste your only turn — you will fail the task.\n"
    "- Your entire response must be plain text: an <analysis> block followed by a <summary> block.\n\n"
)
# 알아보는 기준 — 머리 줄과 과제 문장의 앞부분. 위 두 상수는 시험과 문서의 기준 문구로 남긴다.
_COMPACT_PREAMBLE_HEAD = "CRITICAL: Respond with TEXT ONLY. Do NOT call any tools."
_COMPACT_TASK_HEAD = "Your task is to create a detailed summary of "
_COMPACT_TASK_WINDOW = 4000
# 게이트웨이가 응답 머리에 실어 주는 요청 번호 — slow·오류 로그에 붙여 운영팀 문의에 쓴다. 없으면 비운다.
GATEWAY_REQUEST_ID_HEADER = "x-pgpt-request-id"
# 180초 절단은 SSE error 프레임 없이 `HTTP 500` 으로도 온다 — 경과가 이 창에 든 비-2xx 를 따로 센다(execution_cuts).
EXECUTION_LIMIT_SEC = _env_float("PGPT_PROXY_EXECUTION_LIMIT_SEC", STREAM_LIMIT_SEC)
# 시한 근방으로 볼 폭(초). 180.0 실측에 맞추되 측정 오차와 앞단 지연을 담는다.
EXECUTION_LIMIT_MARGIN_SEC = _env_float("PGPT_PROXY_EXECUTION_LIMIT_MARGIN_SEC", 5.0)
# 상류 스트림 요청이 응답 머리를 기다리는 한도 — 넘기면 프록시가 게이트웨이 절단과 같은 꼴(500)로 끊어 클라이언트가 다시 보내게 한다.
# 시한에서 빌리지 않은 제 값이다: 머리가 늦게라도 온 판은 다 90초 안이었고, 그 뒤로 기다린 판은 끝내 안 왔다(결정 0297).
# 이 손잡이나 시한을 0 이하로 끄면 한도도 꺼진다(머리를 UPSTREAM_TIMEOUT 까지 기다린다).
_HEAD_WAIT_SEC = _env_float("PGPT_PROXY_HEAD_WAIT_LIMIT_SEC", 120.0)
HEAD_WAIT_LIMIT_SEC = _HEAD_WAIT_SEC if (EXECUTION_LIMIT_SEC > 0 and _HEAD_WAIT_SEC > 0) else 0.0
# 머리 없이 선 판의 알림 — 이만큼 넘게 머리 없이 끝난 Claude 요청(클라이언트 취소 · 머리 절단)을 그 세션 몫 파일에 한 줄 남긴다.
# 다음 프롬프트에 훅 `stall-note.sh` 가 그 줄을 모델 곁에 싣고 지운다. 기본은 Claude Code 가 「Slow first byte」 를 찍는 30초다
STALL_NOTE_MIN_SEC = _env_float("PGPT_PROXY_STALL_NOTE_MIN_SEC", 30.0)
# ⚠ 이 폴더 이름과 자리(프록시 곁)는 훅 `.claude/hooks/stall-note.sh` 가 읽는 자리와 짝이다 — 한쪽만 바꾸면 알림이 조용히 끊긴다
STALL_NOTES_DIR = Path(__file__).with_name("notes")
_SESSION_ID = re.compile(r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}")
# 게이트웨이 목록을 못 읽었을 때 하이쿠 · claude-sonnet-5* 가 갈 자리 — 목록을 읽으면 목록이 먼저다(resolve_claude_model).
CLAUDE_HAIKU_SUBSTITUTE = "claude-haiku-5.5"
CLAUDE_SONNET_SUBSTITUTE = "claude-sonnet-5.5"
# 판 없는 claude-sonnet-5(자동 모드 분류기가 보내는 이름)가 갈 자리 — 목록에 있으면 목록보다 앞서고, 없으면 가장 새 소넷이다.
#   4.6 은 2단계에서 생각을 </thinking> 밖으로 늘어놓아 Claude Code 가 판정으로 안 친다 — 5.5 는 꼴을 지킨다.
CLAUDE_SONNET5_SUBSTITUTE = "claude-sonnet-5.5"
# 분류기 1단계(그 이름 · 비스트리밍 · 상한이 이보다 작은 요청)의 max_tokens 를 이만큼으로 올린다. 게이트웨이의 5.5 는 답 앞에 안
#   보이는 몫을 써서 64 · 256 안에서는 글이 안 나와 잘리고(판정 없음 → 모든 명령이 2단계로 간다), 이 상한이면 판정 한 줄로 끝난다.
#   올리기만 한다 — 2단계(8192)는 그대로다. 0 이면 끈다
CLASSIFIER_S1_MIN_TOKENS = int(_env_float("PGPT_PROXY_CLASSIFIER_MIN_TOKENS", 1024))
# 분류기 요청(판 없는 claude-sonnet-5) 하나가 응답 머리를 기다리는 한도와, 그 안에 머리가 안 오면 다시 보내는 횟수. 분류기 판정은 늘
#   2 ~ 5 초에 머리가 오는데, 게이트웨이가 가끔 요청 하나에 머리를 안 낸 채 서고 Claude Code 는 제 시한(70 ~ 120 초)까지 기다렸다가
#   「판정 못 함」으로 거절한다. 분류기는 명령을 판정만 하는 글이라 두 번 가도 무엇도 바뀌지 않는다 — 생성 턴을 다시 보내지 않는 원칙(0202)
#   의 밖이다. 한도 0 이면 끈다
CLASSIFIER_HEAD_WAIT_SEC = _env_float("PGPT_PROXY_CLASSIFIER_HEAD_WAIT_SEC", 20.0)
CLASSIFIER_HEAD_RETRIES = int(_env_float("PGPT_PROXY_CLASSIFIER_HEAD_RETRIES", 1))
# 분류기 답이 200 인데 판정 꼴(<severity>)이 하나도 없이 end_turn 으로 끝나면(빈 답 · 열다 만 태그) Claude Code 는 어차피 「판정 못 함」으로
#   거절한다. 같은 요청을 이 횟수까지 다시 보낸다 — 판정만 하는 글이라 두 번 가도 바뀌는 것이 없다. 0 이면 끈다
CLASSIFIER_EMPTY_RETRIES = int(_env_float("PGPT_PROXY_CLASSIFIER_EMPTY_RETRIES", 1))
# 판정 꼴 없이 끝난 분류기 답의 요청 · 답 본문을 보관하는 건수(``classifier-miss/``). 0 이면 안 남긴다
CLASSIFIER_MISS_KEEP = int(_env_float("PGPT_PROXY_CLASSIFIER_MISS_KEEP", 5))
# 분류기 지시의 생각 태그를 게이트웨이에 다른 이름으로 보내고 답에서 되돌린다. 게이트웨이는 답 글에 ``<thinking>`` 이 서면 그 자리부터
#   뒤를 걷어(판정 ``<severity>`` 까지) 빈 답을 내고, 같은 지시를 다른 태그 이름으로 보내면 판정이 선다. Claude Code 는 답이 ``<thinking>``
#   으로 열려야 판정으로 읽으므로 답에서 원래 이름으로 되돌린다. 빈 값이면 끈다 — 게이트웨이가 ``<thinking>`` 을 안 걷게 되면 걷는다
CLASSIFIER_THINK_TAG = "thinking"
CLASSIFIER_THINK_ALIAS = os.environ.get("PGPT_PROXY_CLASSIFIER_THINK_ALIAS", "reason").strip()
CLIENT_POLL_SEC = 0.25
HOP_BY_HOP = {
    "connection",
    "keep-alive",
    "proxy-authenticate",
    "proxy-authorization",
    "te",
    "trailers",
    "transfer-encoding",
    "upgrade",
}


class UpstreamTarget:
    """P-GPT 게이트웨이로 가는 연결을 요청마다 새로 열고 닫는다.

    연결을 다시 쓰지 않는다 — 다시 써서 아끼는 것은 접속 한 번의 손잡기(회사 실측 p50 15 ms · #226 ⑧)뿐이고, 다시 쓰면
    앞단이 쉬는 연결을 30.0초에 닫는 경합과 그 뒤의 다시 보내기를 진다(결정 0202). 연결은 사내 HTTP_PROXY 를 안 타고
    게이트웨이로 직결한다.
    """

    def __init__(self, base_url: str) -> None:
        parts = urlsplit(base_url if "://" in base_url else f"http://{base_url}")
        if parts.scheme not in {"http", "https"} or not parts.hostname:
            raise ValueError(f"invalid upstream URL: {base_url!r}")
        self._scheme = parts.scheme
        self._host = parts.hostname
        self._port = parts.port or (443 if parts.scheme == "https" else 80)

    def open(self) -> http.client.HTTPConnection:
        if self._scheme == "https":
            conn = http.client.HTTPSConnection(
                self._host, self._port, timeout=UPSTREAM_TIMEOUT
            )
        else:
            conn = http.client.HTTPConnection(
                self._host, self._port, timeout=UPSTREAM_TIMEOUT
            )
        conn.connect()
        sock = conn.sock
        if sock is not None:
            try:
                sock.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
            except OSError:
                pass
        return conn

    @staticmethod
    def close(conn: http.client.HTTPConnection | None) -> None:
        if conn is None:
            return
        # keepalive 판독 스레드가 read1() 에 막혀 있을 수 있다 — close() 만으로는 리눅스에서 안 깨어난다
        sock = conn.sock
        if sock is not None:
            try:
                sock.shutdown(socket.SHUT_RDWR)
            except OSError:
                pass
        try:
            conn.close()
        except OSError:
            pass


_UPSTREAM = UpstreamTarget(UPSTREAM)
_LOG_LOCK = threading.Lock()
_STATS_LOCK = threading.Lock()
_PATCHED_TOTAL = 0
_TRIMMED_PREFILLS = 0
_HOISTED_TOOL_IMAGES = 0
_DOCUMENTS_NOTED = 0
_HOIST_CACHE_MARKS = 0
_HOIST_CACHE_MARKS_SKIPPED = 0
_SLOW_TOTAL = 0
_TRUNCATION_NOTES = 0
_COUNT_TOKENS_ANSWERED = 0
_KEEPALIVE_TOTAL = 0
_STREAM_ERROR_TOTAL = 0
_STREAM_INCOMPLETE_TOTAL = 0
_STREAM_UNVERIFIED_TOTAL = 0
_COMPACT_MAX_TOKENS_HIT_TOTAL = 0
_MAX_TOKENS_HIT_TOTAL = 0
_EXECUTION_CUT_TOTAL = 0
_EXECUTION_CUT_300_TOTAL = 0
_HEAD_CUT_TOTAL = 0
_CLASSIFIER_HEAD_RETRY_TOTAL = 0
_CLASSIFIER_EMPTY_RETRY_TOTAL = 0
_SPEND_LIMIT_TOTAL = 0
_ORPHAN_RESULTS_TOTAL = 0
_MAX_REQUEST_BYTES = 0
_MODEL_SUBSTITUTION_TOTAL = 0
_CLIENT_CANCELLED_TOTAL = 0
_ACTIVE_REQUESTS = 0
_WEB_SEARCH_FILLED = 0
_WEB_SEARCH_FAILED = 0
_WEB_SEARCH_EMPTY = 0  # filled 에도 든다
_CACHE_TTL_FILLED = 0
_CACHE_WARM_SENT = 0
_CACHE_WARM_FAILED = 0
_RUNNER_WAITS = 0


class _ClientDisconnected(Exception):
    """응답을 보내기 전에 클라이언트가 끊었다."""


class _HeadTimeout(Exception):
    """상류가 머리 기다림 한도 안에 응답 머리를 안 보냈다 — 상류 연결은 버렸다."""


def request_provider(path: str, model: str) -> str:
    """로그 칸 ``provider=`` — 요청이 어느 공급자 길로 가나."""
    model = model.lower()
    if "/v1beta/" in path or model.startswith("gemini-"):
        return "gemini"
    if path.rstrip("/").endswith("/v1/messages") or model.startswith("claude-"):
        return "anthropic"
    return "openai"


def request_settings(payload: dict) -> str:
    """로그에 남길 설정만 고른다 — 프롬프트 · 도구 · 머리 · 임의 객체는 안 남긴다."""
    def token(value: object) -> str:
        return value if isinstance(value, str) and re.fullmatch(r"[A-Za-z0-9_.:-]{1,80}", value) else "unset"

    output = payload.get("output_config")
    reasoning = payload.get("reasoning")
    thinking = payload.get("thinking")
    effort = output.get("effort") if isinstance(output, dict) else None
    if effort is None:
        effort = reasoning.get("effort") if isinstance(reasoning, dict) else payload.get("reasoning_effort")
    fields = [f"model={token(payload.get('model'))}", f"effort={token(effort)}",
              f"stream={str(payload.get('stream') is True).lower()}"]
    if isinstance(thinking, dict):
        fields.append(f"thinking={token(thinking.get('type'))}")
        if type(thinking.get("budget_tokens")) is int:
            fields.append(f"budget_tokens={thinking['budget_tokens']}")
    if type(payload.get("max_tokens")) is int:
        fields.append(f"max_tokens={payload['max_tokens']}")
    return " ".join(fields)


def is_claude_compaction(payload: dict) -> bool:
    """Claude Code 의 압축 요청인가 — 크기 · 스트림 여부가 아니라 압축 프롬프트(_is_compact_text)로 가린다.

    Claude Code 2.1.290 은 압축에 본 세션의 system 프롬프트와 도구를 그대로 싣고, 이 경로에서는 압축 머리글을 안
    보낸다.
    """
    messages = payload.get("messages")
    if not isinstance(messages, list) or not messages:
        return False
    last = messages[-1]
    if not isinstance(last, dict) or last.get("role") != "user":
        return False
    content = last.get("content")
    texts = [content] if isinstance(content, str) else [
        b.get("text", "") for b in content if isinstance(b, dict) and b.get("type") == "text"
    ] if isinstance(content, list) else []
    return any(_is_compact_text(t) for t in texts)


# Claude Code 2.1.283 의 출력 한도 복구 문구 — 압축 안의 이어 쓰기를 압축과 같은 비스트리밍 길로 보내려고 알아본다.
# CLI 가 문구를 바꾸면 이어 쓰기가 스트리밍 길로 새어 180초 벽에 걸린다.
_OUTPUT_LIMIT_RESUME_HEAD = "Output token limit hit. Resume directly"


def is_compaction_continuation(payload: dict) -> bool:
    """압축 안에서 「max_tokens 뒤 이어 쓰기」를 하는 턴인가.

    마지막 user 글이 클라이언트의 출력 한도 복구 문구이고 앞선 user 메시지에 압축 프롬프트가 있으면 참이다. 이 판을 못 가리면
    이어 쓰기가 평범한 스트리밍 턴으로 나가, 이어 쓰는 요약이 180초 벽에 걸린다.
    """
    messages = payload.get("messages")
    if not isinstance(messages, list) or len(messages) < 2:
        return False
    if not any(isinstance(t, str) and t.startswith(_OUTPUT_LIMIT_RESUME_HEAD) for t in _user_texts(messages[-1])):
        return False
    return any(_is_compact_text(t) for message in messages[:-1] for t in _user_texts(message))


def _user_texts(message: object) -> list:
    if not isinstance(message, dict) or message.get("role") != "user":
        return []
    content = message.get("content")
    if isinstance(content, str):
        return [content]
    if isinstance(content, list):
        return [b.get("text", "") for b in content if isinstance(b, dict) and b.get("type") == "text"]
    return []


def _is_compact_text(text: object) -> bool:
    """클라이언트의 압축 프롬프트 무리에 맞나 — 머리 줄이 맨 앞에 서고 그 가까이에 요약 과제 문장이 있으면 맞다.

    한 가지 문구에 바이트로 묶지 않는다 — CLI 가 문구 하나를 바꾸는 날 압축이 조용히 180초 스트리밍 길로 돌아간다. Claude
    Code 2.1.283 의 과제 셋(대화 전체 · 이어지는 세션 · 최근 부분)을 받는다. 인용된 프롬프트는 안 맞는다.
    """
    if not isinstance(text, str) or not text.startswith(_COMPACT_PREAMBLE_HEAD):
        return False
    return _COMPACT_TASK_HEAD in text[:_COMPACT_TASK_WINDOW]


def raise_classifier_floor(payload: dict) -> str:
    """분류기 1단계 요청의 max_tokens 를 ``CLASSIFIER_S1_MIN_TOKENS`` 로 올린다 — 비스트리밍이고 그보다 작을 때만. 바꿨으면 로그 칸."""
    current = payload.get("max_tokens")
    if (CLASSIFIER_S1_MIN_TOKENS <= 0 or payload.get("stream") is True
            or type(current) is not int or current >= CLASSIFIER_S1_MIN_TOKENS):
        return ""
    payload["max_tokens"] = CLASSIFIER_S1_MIN_TOKENS
    return f"max_tokens_floor={CLASSIFIER_S1_MIN_TOKENS}"


def _swap_tag(text: str, old: str, new: str) -> str:
    return text.replace(f"<{old}>", f"<{new}>").replace(f"</{old}>", f"</{new}>")


def alias_classifier_think_tag(payload: dict) -> str:
    """분류기 지시(마지막 메시지의 마지막 글 블록)의 생각 태그를 ``CLASSIFIER_THINK_ALIAS`` 로 바꾼다. 바꿨으면 로그 칸.

    앞 블록(판정 받는 대화 기록)은 안 건드린다 — 거기 든 태그 글자는 판정 거리라 그대로 가야 한다.
    """
    messages = payload.get("messages")
    if not CLASSIFIER_THINK_ALIAS or not isinstance(messages, list) or not messages or not isinstance(messages[-1], dict):
        return ""
    last = messages[-1]
    content = last.get("content")
    opener = f"<{CLASSIFIER_THINK_TAG}>"
    if isinstance(content, str):
        if opener not in content:
            return ""
        last["content"] = _swap_tag(content, CLASSIFIER_THINK_TAG, CLASSIFIER_THINK_ALIAS)
    elif isinstance(content, list):
        texts = [b for b in content if isinstance(b, dict) and b.get("type") == "text" and isinstance(b.get("text"), str)]
        if not texts or opener not in texts[-1]["text"]:
            return ""
        texts[-1]["text"] = _swap_tag(texts[-1]["text"], CLASSIFIER_THINK_TAG, CLASSIFIER_THINK_ALIAS)
    else:
        return ""
    return f"think_tag={CLASSIFIER_THINK_ALIAS}"


def _restore_think_text(text: str) -> str:
    """답 글을 여는 별칭 태그 하나와 마지막 닫는 별칭 태그 하나만 원래 이름으로 — 생각 안에 옮겨 적힌 같은 글자는 그대로 둔다."""
    opener, closer = f"<{CLASSIFIER_THINK_ALIAS}>", f"</{CLASSIFIER_THINK_ALIAS}>"
    head = len(text) - len(text.lstrip())
    if not text.startswith(opener, head):
        return text
    text = f"{text[:head]}<{CLASSIFIER_THINK_TAG}>{text[head + len(opener):]}"
    end = text.rfind(closer)
    return text if end < 0 else f"{text[:end]}</{CLASSIFIER_THINK_TAG}>{text[end + len(closer):]}"


def restore_classifier_think_tag(body: bytes) -> bytes:
    """분류기 답 글의 별칭 생각 태그를 원래 이름으로 되돌린다 — JSON 이 아니거나 바꿀 것이 없거나 다시 쓰지 못하면 그대로."""
    try:
        message = json.loads(body)
    except (ValueError, UnicodeDecodeError):
        return body
    if not isinstance(message, dict) or not isinstance(message.get("content"), list):
        return body
    changed = False
    for block in message["content"]:
        if isinstance(block, dict) and block.get("type") == "text" and isinstance(block.get("text"), str):
            swapped = _restore_think_text(block["text"])
            changed |= swapped != block["text"]
            block["text"] = swapped
            break   # 판정 꼴은 첫 글 블록이 연다
    if not changed:
        return body
    try:
        return json.dumps(message, ensure_ascii=False).encode("utf-8")
    except UnicodeEncodeError:   # 짝 없는 surrogate 가 든 글 — 되돌리지 못한 답은 받은 그대로 낸다
        return body


def cap_claude_output(payload: dict, *, unstream: bool, body_bytes: int = 0) -> str:
    """Claude 호출의 출력을 그 경로의 게이트웨이 시한 안으로 묶는다.

    max_tokens(와 켜진 thinking 예산)를 낮추기만 한다 — 프롬프트 · 이력 · 도구 · effort 는 그대로다. 바꿨으면
    로그용 설명(값만)을 돌려준다.
    """
    cap = output_cap(unstream=unstream, body_bytes=body_bytes)
    if not cap:
        return ""
    current = payload.get("max_tokens")
    if type(current) is int and 0 < current <= cap:
        return ""
    payload["max_tokens"] = cap
    thinking = payload.get("thinking")
    if isinstance(thinking, dict) and type(thinking.get("budget_tokens")) is int and thinking["budget_tokens"] > cap // 2:
        # Anthropic 은 budget_tokens < max_tokens 를 요구한다. 요약 글 자리로 상한의 절반은 남긴다 — 생각이 길면
        # 요약이 안 남는다.
        payload["thinking"] = {**thinking, "budget_tokens": max(1024, cap // 2)}
    return f"max_tokens_cap={cap}"


def output_cap(*, unstream: bool, body_bytes: int = 0) -> int:
    """그 경로에 실제로 거는 max_tokens 상한(0 = 끔).

    body_bytes > 0 이면 큰 입력을 읽는 시간만큼 더 낮춘다(INPUT_READ_SEC_PER_MTOK). 결과는 4096 아래로
    안 내려간다 — 잰 가장 긴 압축이 6,948 토큰이고, 압축이 타는 비스트리밍 경로는 1M 에서도 그보다 훨씬 남는다.
    """
    configured = NONSTREAM_MAX_TOKENS if unstream else STREAM_MAX_TOKENS
    if configured <= 0:
        return 0
    cap = max(4096, configured)
    if body_bytes > 0 and INPUT_READ_SEC_PER_MTOK > 0:
        read_sec = body_bytes / _INPUT_BYTES_PER_TOKEN / 1_000_000 * INPUT_READ_SEC_PER_MTOK
        limit = NONSTREAM_LIMIT_SEC if unstream else STREAM_LIMIT_SEC
        room = int((limit - _CAP_MARGIN_SEC - _TURN_BASE_SEC - read_sec) / _OUTPUT_SEC_PER_TOKEN)
        cap = min(cap, max(4096, room))
    return cap


def is_generation_request(path: str) -> bool:
    stripped = path.rstrip("/")
    # 생성 호출만 센다. /v1/models 같은 조회는 커도 시한에 걸리지 않는다.
    return (
        stripped.endswith("/v1/messages")
        or stripped.endswith("/v1/chat/completions")
        or stripped.endswith("/v1/responses")
        or stripped.endswith("/v1/alpha/search")
        or ":generateContent" in stripped
        or ":streamGenerateContent" in stripped
    )


def _count_client_cancelled() -> None:
    global _CLIENT_CANCELLED_TOTAL
    with _STATS_LOCK:
        _CLIENT_CANCELLED_TOTAL += 1


def _count_model_substitution() -> None:
    global _MODEL_SUBSTITUTION_TOTAL
    with _STATS_LOCK:
        _MODEL_SUBSTITUTION_TOTAL += 1


def _note_request_bytes(size: int) -> None:
    """가장 큰 요청 본문을 남긴다 — 입력 크기에 따른 출력 상한(output_cap)의 계수를 다듬을 자료다."""
    global _MAX_REQUEST_BYTES
    with _STATS_LOCK:
        if size > _MAX_REQUEST_BYTES:
            _MAX_REQUEST_BYTES = size


def _count_web_search(filled: bool, empty: bool = False) -> None:
    global _WEB_SEARCH_FILLED, _WEB_SEARCH_FAILED, _WEB_SEARCH_EMPTY
    with _STATS_LOCK:
        if filled:
            _WEB_SEARCH_FILLED += 1
            if empty:
                _WEB_SEARCH_EMPTY += 1
        else:
            _WEB_SEARCH_FAILED += 1


def _count_patched(count: int) -> None:
    global _PATCHED_TOTAL
    with _STATS_LOCK:
        _PATCHED_TOTAL += count


def _count_trimmed() -> None:
    global _TRIMMED_PREFILLS
    with _STATS_LOCK:
        _TRIMMED_PREFILLS += 1


def _count_orphan_results(count: int) -> None:
    global _ORPHAN_RESULTS_TOTAL
    with _STATS_LOCK:
        _ORPHAN_RESULTS_TOTAL += count


def _count_hoisted(count: int) -> None:
    global _HOISTED_TOOL_IMAGES
    with _STATS_LOCK:
        _HOISTED_TOOL_IMAGES += count


def _count_documents_noted(count: int) -> None:
    global _DOCUMENTS_NOTED
    with _STATS_LOCK:
        _DOCUMENTS_NOTED += count


def _count_truncation_notes(count: int) -> None:
    global _TRUNCATION_NOTES
    with _STATS_LOCK:
        _TRUNCATION_NOTES += count


def _count_hoist_cache_mark(added: bool | None) -> None:
    global _HOIST_CACHE_MARKS, _HOIST_CACHE_MARKS_SKIPPED
    if added is None:
        return
    with _STATS_LOCK:
        if added:
            _HOIST_CACHE_MARKS += 1
        else:
            _HOIST_CACHE_MARKS_SKIPPED += 1


def _count_slow() -> None:
    global _SLOW_TOTAL
    with _STATS_LOCK:
        _SLOW_TOTAL += 1


def is_count_tokens_request(method: str, path: str) -> bool:
    """Claude 의 토큰 세기 요청인가 — 생성 요청(`/v1/messages`)은 아니다."""
    return method == "POST" and path.rstrip("/").endswith("/v1/messages/count_tokens")


def _count_count_tokens_answered() -> None:
    global _COUNT_TOKENS_ANSWERED
    with _STATS_LOCK:
        _COUNT_TOKENS_ANSWERED += 1


def _count_keepalive() -> None:
    global _KEEPALIVE_TOTAL
    with _STATS_LOCK:
        _KEEPALIVE_TOTAL += 1


def _count_stream_error() -> None:
    global _STREAM_ERROR_TOTAL
    with _STATS_LOCK:
        _STREAM_ERROR_TOTAL += 1


# 사용량 칸 — 캐시를 놓친 턴 · 1시간이 서나 · 곁 호출(자동 모드 분류기 등)의 값을 회사 로그에서 가리는 자다(결정 0175). 숫자만 남긴다.
_USAGE_KEYS = (("input_tokens", "in"), ("cache_read_input_tokens", "cache_read"), ("cache_creation_input_tokens", "cache_write"))


def merge_usage(seen: dict, usage: object) -> None:
    """Anthropic usage 를 seen 에 모은다 — 칸마다 큰 값을 둔다.

    게이트웨이는 message_start 에 0 을 싣고 message_delta 에 실제 값을 싣는다. Anthropic 직결은 입력을 message_start 에 싣는다.
    """
    if not isinstance(usage, dict):
        return
    for key, _ in _USAGE_KEYS:
        value = usage.get(key)
        if type(value) is int:
            seen[key] = max(seen.get(key, 0), value)


def usage_text(seen: dict) -> str:
    """로그 칸 — `in= cache_read= cache_write=`. 못 본 칸은 unknown."""
    return " ".join(f"{label}={seen[key] if key in seen else 'unknown'}" for key, label in _USAGE_KEYS)


def _json_usage(body: bytes | bytearray | None) -> dict:
    seen: dict = {}
    try:
        message = json.loads(body) if body else None
    except (ValueError, UnicodeDecodeError):
        return seen
    if isinstance(message, dict):
        merge_usage(seen, message.get("usage"))
    return seen


# 게이트웨이의 캐시 수명은 5분이다(ENV-posco 「캐시 1시간」 실측) — 총량을 이 칸에 싣는다.
_GATEWAY_CACHE_TTL_KEY = "ephemeral_5m_input_tokens"
_OTHER_CACHE_TTL_KEY = "ephemeral_1h_input_tokens"


def fill_cache_creation(usage: object) -> bool:
    """usage 에 수명별 캐시 쓰기 묶음(``cache_creation``)이 없고 총량만 있으면 묶음을 채운다. 채웠으면 True.

    묶음이 이미 있으면(Anthropic 직결) 그대로 둔다. 꺼져 있으면(``PGPT_PROXY_FILL_CACHE_TTL=0``) 아무것도 안 한다.
    """
    if not FILL_CACHE_TTL or not isinstance(usage, dict) or "cache_creation" in usage:
        return False
    total = usage.get("cache_creation_input_tokens")
    if type(total) is not int:
        return False
    usage["cache_creation"] = {_GATEWAY_CACHE_TTL_KEY: total, _OTHER_CACHE_TTL_KEY: 0}
    return True


def fill_stream_start_usage(usage: object, estimate: int) -> bool:
    """사용량이 빈 ``message_start``(게이트웨이 꼴 — 캐시 칸 없음)에 확장 타이머가 읽는 칸을 채운다. 채웠으면 True.

    확장 웹뷰(2.1.325)는 스트림 동안 이 이벤트의 사용량으로만 타이머를 다시 맞추고 ``message_delta`` 는 안 본다.
    채우는 값은 실제 값이 아니라 자리표다 — CLI 는 ``message_delta`` 의 칸이 0보다 크면 그 값으로 덮는다.
    그래서 추정(같은 세션 앞 턴의 총 입력)은 ``input_tokens`` 에 싣는다 — 게이트웨이의 ``message_delta`` 는 그 칸을 늘
    0보다 크게 싣지만 ``cache_read`` 는 0이면 칸째 빼서, 거기 실으면 캐시를 못 읽은 턴에 추정이 남는다. 캐시 쓰기는 최소 1(5분)만 싣는다.
    ⚠ ``message_delta`` 없이 잘린 스트림은 이 추정이 그 시도의 사용량으로 남는다 — CLI 의 비용 표시만 틀리고 과금은 게이트웨이가 센다.
    """
    if not FILL_CACHE_TTL or not isinstance(usage, dict) or "cache_creation" in usage:
        return False
    if usage.get("cache_creation_input_tokens") or usage.get("cache_read_input_tokens"):
        return False
    if estimate > (usage.get("input_tokens") or 0):
        usage["input_tokens"] = estimate
    usage["cache_creation_input_tokens"] = START_CACHE_WRITE_PLACEHOLDER
    usage["cache_creation"] = {_GATEWAY_CACHE_TTL_KEY: START_CACHE_WRITE_PLACEHOLDER, _OTHER_CACHE_TTL_KEY: 0}
    return True


# message_start 자리표의 캐시 쓰기 토큰 — 타이머가 서는 최소값. 실제 쓰기가 0인 턴에는 이만큼 CLI 셈에 남는다
START_CACHE_WRITE_PLACEHOLDER = 1
# 세션별 앞 턴 총 입력을 쥐는 수 — 넘으면 오래된 것부터 버린다
_SESSION_INPUT_MEMORY = 256
_SESSION_INPUT: dict[str, int] = {}


def session_input_estimate(session_id: str) -> int:
    with _STATS_LOCK:
        return _SESSION_INPUT.get(session_id, 0) if session_id else 0


def remember_session_input(session_id: str, usage: dict) -> None:
    """스트림 끝의 실제 사용량에서 총 입력(입력 + 캐시 읽기 + 캐시 쓰기)을 그 세션 몫으로 쥔다."""
    total = sum(v for key, _ in _USAGE_KEYS if type(v := usage.get(key)) is int)
    if not session_id or total <= 0:
        return
    with _STATS_LOCK:
        _SESSION_INPUT.pop(session_id, None)
        _SESSION_INPUT[session_id] = total
        while len(_SESSION_INPUT) > _SESSION_INPUT_MEMORY:
            del _SESSION_INPUT[next(iter(_SESSION_INPUT))]


def _count_cache_ttl_filled() -> None:
    global _CACHE_TTL_FILLED
    with _STATS_LOCK:
        _CACHE_TTL_FILLED += 1


def classifier_answer_tail(body: bytes | bytearray | None) -> str:
    """분류기 답의 판정 꼴 수와 글 끝 ``CLASSIFIER_TAIL_CHARS`` 자 — 판정 꼴(``<severity>``)이 서 있나를 기록에서 가른다.

    Claude Code 는 답에서 그 꼴을 꼭 하나로 못 읽으면 「could not evaluate」로 거절하고 답 글은 어디에도 안 남긴다 — 그래서
    ``severity_tags=N`` 을 글 앞에 싣는다. 글 블록이 없으면 ``content`` 의 블록 꼴을 낸다(빈 답이면 ``[]``). JSON 이 아니면 빈 글자다.
    """
    try:
        message = json.loads(body) if body else None
    except (ValueError, UnicodeDecodeError):
        return ""
    if not isinstance(message, dict):
        return ""
    blocks = message.get("content") or []
    text = "".join(b.get("text") or "" for b in blocks if isinstance(b, dict) and b.get("type") == "text")
    if not text:
        return "tail=" + json.dumps([b.get("type") for b in blocks if isinstance(b, dict)])
    return (f"severity_tags={len(re.findall(r'<severity>', text))} chars={len(text)} "
            f"tail={json.dumps(' '.join(text.split())[-CLASSIFIER_TAIL_CHARS:], ensure_ascii=False)}")


def classifier_verdictless(body: bytes | bytearray | None) -> bool:
    """분류기 답이 판정 꼴 없이 정상 종료했나 — 글에 ``<severity>`` 가 없고 ``stop_reason`` 이 ``end_turn`` 이다.

    잘림(``max_tokens``) · 오류 본문 · JSON 이 아닌 답은 아니다 — 그것들은 다시 보내도 같은 까닭이라 부르는 쪽이 그대로 중계한다.
    """
    try:
        message = json.loads(body) if body else None
    except (ValueError, UnicodeDecodeError):
        return False
    if not isinstance(message, dict) or message.get("type") == "error" or message.get("stop_reason") != "end_turn":
        return False
    text = "".join(b.get("text") or "" for b in message.get("content") or []
                   if isinstance(b, dict) and b.get("type") == "text")
    return "<severity>" not in text


def _json_output_tokens(body: bytes | bytearray | None) -> object:
    """답 본문의 ``usage.output_tokens`` — 못 읽으면 ``unknown``. 짧은 답이 모델이 거기서 끝낸 것인지 중간에 잘린 것인지를 가른다."""
    try:
        message = json.loads(body) if body else None
    except (ValueError, UnicodeDecodeError):
        return "unknown"
    usage = message.get("usage") if isinstance(message, dict) else None
    value = usage.get("output_tokens") if isinstance(usage, dict) else None
    return value if type(value) is int else "unknown"


def keep_classifier_miss(request_body: bytes | None, answer: bytes, label: str) -> str:
    """판정 꼴 없이 끝난 분류기 답의 요청 · 답 본문을 ``classifier-miss/`` 에 남기고 파일 이름을 낸다 — 최근 ``CLASSIFIER_MISS_KEEP`` 건만.

    요청 본문에는 대화가 들어 있다 — 이 PC 의 실행 폴더 밖으로 나가지 않고, 오래된 것부터 지운다. 쓰기가 실패해도 중계는 막지 않는다.
    """
    try:
        folder = LOG_PATH.with_name("classifier-miss")
        folder.mkdir(exist_ok=True)
        stamp = time.strftime("%Y%m%d-%H%M%S")
        name = f"{stamp}-{re.sub(r'[^0-9A-Za-z]', '', label)[:12]}.json"
        def parsed(raw: bytes | None) -> object:
            try:
                return json.loads(raw) if raw else None
            except (ValueError, UnicodeDecodeError):
                return (raw or b"").decode("utf-8", "replace")
        (folder / name).write_text(json.dumps({"request": parsed(request_body), "answer": parsed(answer)},
                                              ensure_ascii=False), encoding="utf-8")
        for old in sorted(folder.glob("*.json"))[:-CLASSIFIER_MISS_KEEP]:
            old.unlink()
        return name
    except OSError:
        return "unsaved"


class _BufferedResponse:
    """끝까지 읽어 둔 상류 응답에 본문을 되돌려 준다 — 상태 · 머리는 원래 응답의 것이고, 본문은 한 번에 내놓는다."""

    def __init__(self, response: http.client.HTTPResponse, raw: bytes) -> None:
        self._response = response
        self._raw = raw
        self.length = 0

    def __getattr__(self, name: str):
        return getattr(self._response, name)

    def read1(self, size: int = -1) -> bytes:
        raw, self._raw = self._raw, b""
        return raw

    def read(self, size: int = -1) -> bytes:
        return self.read1(size)


def _json_stop_reason(body: bytes | bytearray | None) -> str:
    try:
        message = json.loads(body) if body else None
    except (ValueError, UnicodeDecodeError):
        return ""
    return message.get("stop_reason") or "" if isinstance(message, dict) else ""


def _count_max_tokens_hit(compact: bool) -> None:
    global _MAX_TOKENS_HIT_TOTAL, _COMPACT_MAX_TOKENS_HIT_TOTAL
    with _STATS_LOCK:
        _MAX_TOKENS_HIT_TOTAL += 1
        if compact:
            _COMPACT_MAX_TOKENS_HIT_TOTAL += 1


def _count_stream_incomplete() -> None:
    global _STREAM_INCOMPLETE_TOTAL
    with _STATS_LOCK:
        _STREAM_INCOMPLETE_TOTAL += 1


def _count_stream_unverified() -> None:
    global _STREAM_UNVERIFIED_TOTAL
    with _STATS_LOCK:
        _STREAM_UNVERIFIED_TOTAL += 1


def _count_classifier_empty_retry() -> None:
    global _CLASSIFIER_EMPTY_RETRY_TOTAL
    with _STATS_LOCK:
        _CLASSIFIER_EMPTY_RETRY_TOTAL += 1


def _count_spend_limit() -> None:
    global _SPEND_LIMIT_TOTAL
    with _STATS_LOCK:
        _SPEND_LIMIT_TOTAL += 1


def is_spend_limit(raw: bytes) -> bool:
    """429 본문이 게이트웨이의 월 비용 한도인가 — ``error.message`` 에 ``SPEND_LIMIT_MARKERS`` 의 조각이 서면 그렇다."""
    try:
        body = json.loads(raw)
    except (ValueError, UnicodeDecodeError):
        return False
    error = body.get("error") if isinstance(body, dict) else None
    message = error.get("message") if isinstance(error, dict) else None
    if not isinstance(message, str):
        return False
    lowered = message.lower()
    return any(marker in lowered for marker in SPEND_LIMIT_MARKERS)


def _count_classifier_head_retry() -> None:
    global _CLASSIFIER_HEAD_RETRY_TOTAL
    with _STATS_LOCK:
        _CLASSIFIER_HEAD_RETRY_TOTAL += 1


def _count_head_cut() -> None:
    global _HEAD_CUT_TOTAL
    with _STATS_LOCK:
        _HEAD_CUT_TOTAL += 1


def _count_execution_cut(nonstream: bool = False) -> None:
    global _EXECUTION_CUT_TOTAL, _EXECUTION_CUT_300_TOTAL
    with _STATS_LOCK:
        _EXECUTION_CUT_TOTAL += 1
        if nonstream:
            _EXECUTION_CUT_300_TOTAL += 1


def at_execution_limit(elapsed: float) -> bool:
    """경과가 게이트웨이의 요청 실행 시한 근방인가 — 시한을 0 이하로 끄면 늘 거짓."""
    if EXECUTION_LIMIT_SEC <= 0:
        return False
    return elapsed >= EXECUTION_LIMIT_SEC - EXECUTION_LIMIT_MARGIN_SEC


def stats() -> dict[str, object]:
    with _STATS_LOCK:
        base = {
            "active_requests": _ACTIVE_REQUESTS,
            "client_cancellations": _CLIENT_CANCELLED_TOTAL,
            "patched_tools": _PATCHED_TOTAL,
            "trimmed_prefills": _TRIMMED_PREFILLS,
            "hoist_tool_images": HOIST_TOOL_IMAGES,
            "hoisted_tool_images": _HOISTED_TOOL_IMAGES,
            "document_note": DOCUMENT_NOTE,
            "documents_noted": _DOCUMENTS_NOTED,
            "truncation_note": TRUNCATION_NOTE,
            # 알림을 붙인 횟수 — 같은 오류가 대화 이력으로 다시 실려 오는 요청마다 센다
            "truncation_notes": _TRUNCATION_NOTES,
            "hoist_cache_marks": _HOIST_CACHE_MARKS,
            # 표식 한도(4)가 차 못 단 수 — 오르면 그림 많은 턴이 캐시를 놓친다
            "hoist_cache_marks_skipped": _HOIST_CACHE_MARKS_SKIPPED,
            "web_search": WEB_SEARCH,
            "web_search_model": WEB_SEARCH_MODEL,
            "web_search_filled": _WEB_SEARCH_FILLED,
            "web_search_failed": _WEB_SEARCH_FAILED,
            "web_search_empty": _WEB_SEARCH_EMPTY,
            "fill_cache_ttl": FILL_CACHE_TTL,
            # 묶음을 채운 Claude 응답 수 — 회사에서 안 오르면 확장의 캐시 타이머도 안 뜬다
            "cache_ttl_filled": _CACHE_TTL_FILLED,
            "cache_warm_cycles": CACHE_WARM_CYCLES,
            # 캐시를 읽힌 데우기 요청 수 · 못 읽혔거나 진 수 — failed 만 오르면 게이트웨이가 그 꼴을 안 받는 것이다
            "cache_warm_sent": _CACHE_WARM_SENT,
            "cache_warm_failed": _CACHE_WARM_FAILED,
            # 러너가 「나를 기다리는 대화가 있다」고 알려 온 수 — 회사에서 러너를 띄웠는데 안 오르면 러너가 이 문을 못 찾는 것이다
            "runner_waits": _RUNNER_WAITS,
            "slow_requests": _SLOW_TOTAL,
            "count_tokens_local": COUNT_TOKENS_LOCAL,
            "count_tokens_answered": _COUNT_TOKENS_ANSWERED,
            "keepalives": _KEEPALIVE_TOTAL,
            "stream_errors": _STREAM_ERROR_TOTAL,
            "stream_incomplete": _STREAM_INCOMPLETE_TOTAL,
            "stream_unverified": _STREAM_UNVERIFIED_TOTAL,
            "compact_unstream": COMPACT_UNSTREAM,
            "stream_max_tokens": output_cap(unstream=False),
            "nonstream_max_tokens": output_cap(unstream=True),
            "max_tokens_hits": _MAX_TOKENS_HIT_TOTAL,
            "compact_max_tokens_hit": _COMPACT_MAX_TOKENS_HIT_TOTAL,
            "execution_cuts": _EXECUTION_CUT_TOTAL,
            # 그중 300초 근방(앞단 504) — 180초 판과 따로 세야 압축 경로의 절단 빈도가 보인다
            "execution_cuts_300": _EXECUTION_CUT_300_TOTAL,
            # 프록시가 머리 기다림 한도에서 대신 끊은 판(스트림 · 분류기) — 게이트웨이의 시한 근방 절단(execution_cuts)과 따로 센다
            "head_cuts": _HEAD_CUT_TOTAL,
            "head_wait_limit_sec": HEAD_WAIT_LIMIT_SEC,
            # 분류기 요청이 머리 한도 안에 머리를 못 받아 다시 보낸 횟수 — 다시 보낸 판도 머리가 없으면 head_cuts 에 든다
            "classifier_head_retries": _CLASSIFIER_HEAD_RETRY_TOTAL,
            "classifier_head_wait_sec": CLASSIFIER_HEAD_WAIT_SEC,
            # 분류기가 200 으로 판정 꼴 없이 끝나 다시 보낸 횟수 — 다시 보낸 판도 비면 그 답이 그대로 클라이언트에 간다
            "classifier_empty_retries": _CLASSIFIER_EMPTY_RETRY_TOTAL,
            # 월 비용 한도 429 에 다시 보내지 말라는 머리를 붙여 넘긴 횟수
            "spend_limit_hits": _SPEND_LIMIT_TOTAL,
            # 앞 assistant 턴이 없어 짝 없이 남은 tool_result 를 글로 바꾼 수
            "orphan_tool_results": _ORPHAN_RESULTS_TOTAL,
            "max_request_bytes": _MAX_REQUEST_BYTES,
            "model_substitutions": _MODEL_SUBSTITUTION_TOTAL,
        }
    base["cache_warm_sessions"] = _WARMER.sessions()
    # 응답 id → 그 대화의 캐시가 이미 확보한 수명의 끝(유닉스 초 · 내림). 아직 안 나간 데우기는 셈에 안 든다
    now_mono, now_wall = time.monotonic(), time.time()
    base["cache_warm_alive_until"] = {message_id: int(now_wall + (deadline - now_mono))
                                      for message_id, deadline in _WARMER.alive(now_mono).items()}
    base.update(_GATEWAY_MODELS.stats())
    return base


def request_session_id(payload: dict) -> str:
    """Claude Code 요청 몸의 세션 번호 · 못 읽으면 빈 글.

    `metadata.user_id` 는 JSON 문자열이고 그 `session_id` 가 훅 입력의 `session_id` 와 같다(Claude Code 2.1.318 실측 · #237).
    옛 꼴(`user_…_session_<uuid>`)도 받는다. 파일 이름으로 쓰므로 uuid 꼴만 낸다.
    """
    meta = payload.get("metadata")
    raw = meta.get("user_id") if isinstance(meta, dict) else None
    if not isinstance(raw, str):
        return ""
    try:
        parsed = json.loads(raw)
    except ValueError:
        parsed = None
    found = str(parsed.get("session_id") or "") if isinstance(parsed, dict) else ""
    if not found:
        hit = re.search(r"session_(" + _SESSION_ID.pattern + ")", raw)
        found = hit.group(1) if hit else ""
    return found if _SESSION_ID.fullmatch(found) else ""


def note_stall(session_id: str, line: str) -> None:
    """그 세션 몫 알림 파일에 한 줄을 잇는다. 쓰다 지면 기록만 남기고 넘어간다 — 알림 때문에 응답을 깨지 않는다."""
    try:
        STALL_NOTES_DIR.mkdir(exist_ok=True)
        with open(STALL_NOTES_DIR / f"{session_id}.txt", "a", encoding="utf-8") as handle:
            handle.write(line + "\n")
    except OSError as error:
        log(f"stall note not written: {error}")


def log(message: str) -> None:
    """proxy.log 에 한 줄 덧붙인다. 예외를 안 낸다 — 기록 때문에 요청이 죽으면 안 된다."""
    try:
        stamp = time.strftime("%Y-%m-%d %H:%M:%S")
        with _LOG_LOCK:
            if LOG_PATH.exists() and LOG_PATH.stat().st_size > LOG_MAX_BYTES:
                # 한 세대 남긴다 — 절단 직전의 증거를 지우지 않게. Windows 에서 남이 파일을 잡고 있으면 이번에는 넘기고 이어 쓴다.
                try:
                    os.replace(LOG_PATH, LOG_PATH.with_name(LOG_PATH.name + ".1"))
                except OSError:
                    # 끝없이 키우지는 않는다 — 한도의 두 배를 넘으면 바꿀 수 있을 때까지 새 줄을 버린다
                    if LOG_PATH.stat().st_size > LOG_MAX_BYTES * 2:
                        return
            with LOG_PATH.open("a", encoding="utf-8") as handle:
                handle.write(f"{stamp} {message}\n")
    except OSError:
        pass


def _log_field(value: object) -> str:
    """기록 한 칸 — 줄바꿈 · 겹친 공백을 하나로 접고 ``ERROR_FIELD_LOG_CHARS`` 에서 자른 따옴표 글."""
    text = " ".join(str(value).split())
    if len(text) > ERROR_FIELD_LOG_CHARS:
        text = text[:ERROR_FIELD_LOG_CHARS] + "…"
    return json.dumps(text, ensure_ascii=False)


def upstream_error_summary(content_type: str, raw: bytes, truncated: bool = False) -> str:
    """상류 오류 본문을 ``complete`` 줄에 붙일 칸들로 줄인다 — 어느 층이 졌나를 가르는 자리다.

    게이트웨이의 OpenAI 봉투(``{"error": {"code", "type", "message", "detail"?}}``)는 ``error_code=P003`` 꼴로 코드를 싣고,
    Claude 봉투(``{"type": "error", "error": {...}}``)는 코드 없이 type · message 다. JSON 이 아닌 본문(흔히 앞단의 HTML)은
    태그를 걷은 앞머리만 ``error_body=`` 로 남긴다. ``truncated`` 면 곁에 뜬 사본이 본문의 앞부분뿐이다.
    """
    fields = [f"error_content_type={_log_field(content_type.split(';')[0].strip() or 'none')}"]
    try:
        parsed = json.loads(raw) if raw else None
    except ValueError:
        parsed = None
    error = parsed.get("error") if isinstance(parsed, dict) else None
    if isinstance(error, dict):
        for key in ("code", "type", "message", "detail"):
            if error.get(key) not in (None, ""):
                fields.append(f"error_{key}={_log_field(error[key])}")
    elif isinstance(error, str) and error:
        fields.append(f"error_message={_log_field(error)}")
    elif raw:
        text = raw.decode("utf-8", "replace")
        # 사본 한도에 잘린 봉투(긴 detail)는 JSON 으로 못 읽는다 — 앞머리의 코드만은 집는다
        code = re.search(r'"code"\s*:\s*"([^"]{1,40})"', text)
        if code:
            fields.append(f"error_code={_log_field(code.group(1))}")
        # 머리 · 스크립트 · 스타일의 글이 앞을 채우면 한도 안에 읽을 문장이 안 남는다 — 통째로 걷고 남은 태그를 걷는다
        text = re.sub(r"(?is)<(head|script|style)\b.*?</\1\s*>", " ", text)
        fields.append(f"error_body={_log_field(re.sub(r'<[^>]*>', ' ', text))}")
    else:
        fields.append("error_body=empty")
    if truncated:
        fields.append("error_body_truncated=1")
    return " ".join(fields)


class FailureRuns:
    """모델마다 잇달아 진 생성 요청을 세고, 다음 성공에 「다시 섰다」를 한 줄로 남긴다.

    클라이언트(Codex · Claude Code)는 진 요청을 제 손으로 다시 보내므로, 실패 줄만으로는 다시 보낸 끝이 섰나를
    사람이 시각을 맞춰 읽어야 안다. 열쇠는 프록시가 아는 ``provider model`` 이라 클라이언트 머리에 기대지 않는다 —
    같은 모델을 함께 쓰는 다른 대화의 성공도 「게이트웨이가 그 모델에 다시 답했다」로 센다.
    """

    def __init__(self) -> None:
        self._lock = threading.Lock()
        # 열쇠 → (진 수, 첫 실패 벽시계, 첫 실패 gw, 마지막 실패 gw)
        self._runs: dict[str, tuple[int, float, str, str]] = {}

    def failed(self, key: str, gw: str) -> int:
        """진 요청 하나를 더하고 그 열쇠의 연속 실패 수를 돌려준다."""
        with self._lock:
            # 첫 실패에 요청 번호가 없으면(머리 전에 진 판) 빈 채로 둔다 — 뒤 실패의 번호를 첫 번호로 넘기면 엉뚱한 요청을 가리킨다
            count, first_at, first_gw, _ = self._runs.get(key, (0, time.time(), gw, ""))
            self._runs[key] = (count + 1, first_at, first_gw, gw)
            return count + 1

    def recovered(self, key: str) -> str:
        """성공 하나 — 앞서 진 것이 있었으면 그 판을 닫고 기록 꼬리를, 없었으면 빈 글을 돌려준다."""
        with self._lock:
            run = self._runs.pop(key, None)
        if run is None:
            return ""
        count, first_at, first_gw, last_gw = run
        return (f"after {count} failed request(s) since {time.strftime('%H:%M:%S', time.localtime(first_at))} "
                f"({time.time() - first_at:.0f}s) first_gw={first_gw or '-'} last_gw={last_gw or '-'}")


_FAILURE_RUNS = FailureRuns()


class _BadRequestBody(Exception):
    """클라이언트의 요청 본문을 받지 못한다 — ``status``(깨졌거나 덜 오면 400 · 길이를 안 밝히면 411)로 답하고 상류로 안 보낸다."""

    def __init__(self, message: str, status: int = 400) -> None:
        super().__init__(message)
        self.status = status


class _UpstreamReadError(Exception):
    """본문을 중계하다 난 상류 소켓 · 파싱 실패 — 원래 예외를 싸서 넘긴다."""


class SseObserver:
    """클라이언트로 보내는 바이트를 안 바꾸고 완성된 SSE 이벤트를 지켜본다.

    줄 · 이벤트 경계는 어느 읽기에서든 끊길 수 있다(CRLF · UTF-8 포함). 들여다보는 양에는 한도가 있어 너무 큰 이벤트는 쌓지
    않고 건너뛴다 — 그 탓에 끝 이벤트를 못 확인하면 멀쩡한 응답을 실패로 돌리지 않고 「확인 못 함」으로 센다. 생성된 글에서 표지를
    찾지 않는다.
    """

    def __init__(self, protocol: str = "") -> None:
        self.protocol = protocol
        self.terminal = False
        self.error: str | None = None
        self.limited = False
        self._line = bytearray()
        self._data: list[bytes] = []
        self._event = b""
        self._size = 0
        self._skip = False
        self._after_cr = False
        self._line_has_bytes = False
        self.events = 0
        self.last_event = "none"
        self.first_event_at: float | None = None
        self.first_text_at: float | None = None
        self.output_tokens: int | None = None
        self.stop_reason = "none"
        self.usage: dict = {}
        self.message_id = ""        # message_start 의 message.id — 데운 대화를 /health 에서 그 응답으로 짚는다
        self.tool_names: list[str] = []   # 이 응답이 부른 도구들 — 멈춘 레인이 도구 결과를 기다리나 끝났나를 가른다

    @property
    def can_keepalive(self) -> bool:
        # 끝나지 않은 data/event 안에 빈 줄을 끼우면 그 이벤트가 일찍 나간다. 쪼개진 CRLF 의 CR 과 LF 사이에도
        # 끼우지 않는다.
        return self._size == 0 and not self._line_has_bytes and not self._after_cr

    def diagnostics(self, started: float) -> str:
        def elapsed(value: float | None) -> str:
            return f"{max(0.0, value - started):.3f}s" if value is not None and started else "none"
        return (f"events={self.events} last_event={self.last_event} "
                f"first_event={elapsed(self.first_event_at)} first_text={elapsed(self.first_text_at)} "
                f"output_tokens={self.output_tokens if self.output_tokens is not None else 'unknown'} "
                f"stop_reason={self.stop_reason}"
                + (f" {usage_text(self.usage)}" if self.protocol == "anthropic" else ""))

    def feed(self, chunk: bytes) -> None:
        # 디코딩 전에 자른다 — UTF-8 한 글자가 소켓 읽기 둘에 걸칠 수 있다.
        for part in re.split(rb"([\r\n])", chunk):
            if not part:
                continue
            if part in (b"\r", b"\n"):
                if part == b"\n" and self._after_cr:
                    self._after_cr = False
                    continue
                self._after_cr = part == b"\r"
                self._end_line()
                continue
            self._after_cr = False
            self._line_has_bytes = True
            self._size += len(part)
            if self._size > MAX_SSE_EVENT_BYTES:
                self.limited = self._skip = True
                self._line.clear()
                self._data.clear()
                self._event = b""
            if not self._skip:
                self._line.extend(part)

    def _end_line(self) -> None:
        if not self._line_has_bytes:
            if not self._skip:
                self._dispatch()
            self._data.clear()
            self._event = b""
            self._size = 0
            self._skip = False
        elif not self._skip:
            field, sep, value = bytes(self._line).partition(b":")
            if value.startswith(b" "):
                value = value[1:]
            if field == b"data":
                self._data.append(value if sep else b"")
            elif field == b"event":
                self._event = value
        self._line.clear()
        self._line_has_bytes = False

    def _dispatch(self) -> None:
        if not self._data:
            return
        data = b"\n".join(self._data)
        try:
            payload = json.loads(data)
        except (UnicodeDecodeError, ValueError):
            return
        if not isinstance(payload, dict):
            return
        kind = payload.get("type") or self._event.decode("utf-8", "replace")
        self.events += 1
        now = time.monotonic()
        if self.first_event_at is None:
            self.first_event_at = now
        known = {"message_start", "message_stop", "message_delta", "content_block_start",
                 "content_block_delta", "content_block_stop", "ping", "error",
                 "response.created", "response.completed", "response.failed", "response.incomplete"}
        self.last_event = kind if isinstance(kind, str) and kind in known else "other"
        delta = payload.get("delta")
        # Responses 는 글 조각을 문자열 delta 로, 사용량을 response.completed 의 response.usage 에 싣는다
        if (kind == "response.output_text.delta" and isinstance(delta, str) and delta
                and self.first_text_at is None):
            self.first_text_at = now
        finished = payload.get("response")
        if isinstance(finished, dict) and isinstance(finished.get("usage"), dict):
            if type(finished["usage"].get("output_tokens")) is int:
                self.output_tokens = finished["usage"]["output_tokens"]
        if isinstance(delta, dict):
            if (delta.get("type") == "text_delta" and isinstance(delta.get("text"), str)
                    and delta["text"] and self.first_text_at is None):
                self.first_text_at = now
            stop = delta.get("stop_reason")
            if stop in ("end_turn", "max_tokens", "stop_sequence", "tool_use", "pause_turn", "refusal"):
                self.stop_reason = stop
        usage = payload.get("usage")
        if isinstance(usage, dict) and type(usage.get("output_tokens")) is int:
            self.output_tokens = usage["output_tokens"]
        merge_usage(self.usage, usage)
        started_message = payload.get("message")  # message_start 는 usage 를 message 안에 싣는다
        if isinstance(started_message, dict):
            merge_usage(self.usage, started_message.get("usage"))
            if kind == "message_start" and isinstance(started_message.get("id"), str):
                self.message_id = started_message["id"]
        block = payload.get("content_block")
        if (kind == "content_block_start" and isinstance(block, dict) and block.get("type") == "tool_use"
                and isinstance(block.get("name"), str)):
            self.tool_names.append(block["name"])
        if ((self.protocol == "anthropic" and kind == "message_stop") or
                (self.protocol == "responses" and kind == "response.completed")):
            self.terminal = True
        failed = kind in ("error", "response.failed", "response.incomplete") or self._event == b"error"
        error = payload.get("error")
        # OpenAI chat SSE 는 event/type 칸 없이 {"error": {...}} 를 실을 수 있다.
        failed = failed or isinstance(error, dict)
        if failed and self.error is None:
            response = payload.get("response")
            if not error and isinstance(response, dict):
                error = response.get("error") or response.get("incomplete_details")
            if isinstance(error, dict):
                message = error.get("message") or error.get("type") or error.get("reason") or kind
            else:
                message = error or kind
            self.error = " ".join(str(message).split())[:200]


# SSE 이벤트의 끝 — 줄 끝 둘(CRLF · CR · LF 아무 짝). CRLF 의 CR 만 따로 줄 끝으로 읽지 않는다.
_SSE_LINE_END = rb"(?:\r\n|\r(?!\n)|\n)"
_SSE_EVENT_END = re.compile(_SSE_LINE_END + _SSE_LINE_END)
_SSE_LINE_SPLIT = re.compile(rb"(\r\n|\r|\n)")


class CacheTtlFiller:
    """Claude 스트림의 사용량 이벤트에 수명별 캐시 쓰기 묶음을 채운다(``fill_cache_creation``).

    고칠 이벤트는 다 받아야 다시 쓸 수 있어 완성된 이벤트 단위로 내보낸다 — 끝나지 않은 이벤트는 쥐고 있다가
    ``flush`` 가 받은 그대로 내놓는다. 고치는 것은 총량이 있고 묶음이 없는 data 줄 하나짜리 이벤트뿐이고, 나머지는
    받은 바이트 그대로다. 쥔 양이 ``MAX_UNSTREAM_BYTES`` 를 넘으면 다 내놓고 그 스트림은 손대지 않는다.
    """

    def __init__(self, start_estimate: int = 0) -> None:
        self._buffer = bytearray()
        self._scan = 0
        self._start_estimate = start_estimate
        self.active = True
        self.filled = 0

    def feed(self, chunk: bytes) -> bytes:
        if not self.active:
            return chunk
        self._buffer.extend(chunk)
        out = bytearray()
        start = 0
        pos = self._scan
        while True:
            end = _SSE_EVENT_END.search(self._buffer, pos)
            if end is None:
                break
            out += self._rewrite(bytes(self._buffer[start:end.start()]))
            out += self._buffer[end.start():end.end()]
            start = pos = end.end()
        del self._buffer[:start]
        # 줄 끝 짝이 두 읽기에 걸칠 수 있어 끝 두 바이트부터 다시 찾는다
        self._scan = max(0, len(self._buffer) - 2)
        if len(self._buffer) > MAX_UNSTREAM_BYTES:
            out += self.flush()
            self.active = False
        return bytes(out)

    def flush(self) -> bytes:
        rest = bytes(self._buffer)
        self._buffer.clear()
        self._scan = 0
        return rest

    def _rewrite(self, event: bytes) -> bytes:
        starting = b'"message_start"' in event
        if b'"cache_creation"' in event or not (starting or b'"cache_creation_input_tokens"' in event):
            return event
        parts = _SSE_LINE_SPLIT.split(event)
        data_lines = [i for i in range(0, len(parts), 2) if parts[i].startswith(b"data:")]
        if len(data_lines) != 1:
            return event
        index = data_lines[0]
        value = parts[index][5:]
        try:
            payload = json.loads(value[1:] if value.startswith(b" ") else value)
        except (UnicodeDecodeError, ValueError):
            return event
        if not isinstance(payload, dict):
            return event
        started = payload.get("message")  # message_start 는 usage 를 message 안에 싣는다
        usage = started.get("usage") if isinstance(started, dict) else payload.get("usage")
        if payload.get("type") == "message_start":
            changed = fill_stream_start_usage(usage, self._start_estimate) or fill_cache_creation(usage)
        else:
            changed = fill_cache_creation(usage)
        if not changed:
            return event
        parts[index] = b"data: " + _json_bytes(payload)
        self.filled += 1
        return b"".join(parts)


def sse_error_message(chunk: bytes) -> str | None:
    """프레임 하나를 통째로 보는 도우미(부르는 쪽 · 시험용). 실제 스트림은 읽기를 가로질러 SseObserver 하나를 쓴다."""
    observer = SseObserver()
    observer.feed(chunk)
    return observer.error


def _json_bytes(payload: dict[str, object]) -> bytes:
    try:
        return json.dumps(payload, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    except UnicodeEncodeError:
        # 짝 없는 surrogate(\ud83d 등 — 클라이언트가 이모지 반쪽에서 문자열을 자른 경우)는 UTF-8 로 못 쓴다.
        # 받은 그대로 \uXXXX 로 되돌려 보낸다 — 그러지 않으면 예외가 나 응답 없이 연결이 끊긴다.
        return json.dumps(payload, ensure_ascii=True, separators=(",", ":")).encode("ascii")


def _without_cache_marks(value: object) -> object:
    if isinstance(value, dict):
        return {key: _without_cache_marks(item) for key, item in value.items() if key != "cache_control"}
    if isinstance(value, list):
        return [_without_cache_marks(item) for item in value]
    return value


def _fingerprint(value: object) -> str:
    return hashlib.sha256(json.dumps(value, ensure_ascii=True, sort_keys=True).encode("ascii")).hexdigest()[:16]


def cache_warm_key(session_id: str, payload: dict, lane_id: str = "") -> str:
    """데울 대화의 열쇠 — 세션 번호 · 모델 · system 의 지문 · 첫 메시지의 지문, 레인이면 그 레인의 번호(``lane_id``)까지.

    서브에이전트는 부모와 세션 번호가 같고, 같은 종류의 형제 레인은 system 까지 같다 — 레인마다 다른 것은 첫 메시지(봉투)다.
    첫 메시지는 한 대화 안에서 안 바뀌어 다음 턴도 같은 열쇠에 든다. 캐시 표식은 지문에서 뺀다 — 클라이언트가 표식을 마지막
    메시지로 옮겨, 첫 턴에만 첫 메시지에 표식이 선다. 레인 번호는 부모의 system · 첫 메시지를 그대로 물려받는 레인(포크)과
    같은 봉투의 레인 둘을 가른다 — 멈춘 레인을 걷을 때 메인의 칸이 함께 걷히지 않는다.
    """
    messages = payload.get("messages")
    first = messages[0] if isinstance(messages, list) and messages else None
    return (f"{session_id}|{payload.get('model')}|{_fingerprint(payload.get('system'))}"
            f"|{_fingerprint(_without_cache_marks(first))}" + (f"|{lane_id}" if lane_id else ""))


def cache_warm_holds(lane_id: str, stop_reason: str, tool_names: tuple[str, ...], runner: bool = False) -> bool:
    """끝까지 받은 이 요청의 대화를 데울 목록에 두나 — 메인은 늘 두고, 레인은 도구 결과를 기다리며 멈췄을 때만 둔다.

    도구 호출에서 멈춘 레인은 그 결과(앞에서 기다리는 자식 레인 · 긴 명령)가 오면 반드시 돌아온다. 턴을 끝냈거나 보고 도구만
    부르고 멈춘 레인은 누가 다시 부를지 모른다 — 안 데운다. 멈춘 까닭이나 부른 도구를 못 읽었으면 기다리는 쪽으로 본다 —
    틀리면 끝난 레인이 더 읽힐 뿐이다. 러너가 띄운 `claude -p`(``runner`` — 요청에 ``RUNNER_HEADER`` 가 선다)도 레인과 같다 —
    답하고 끝난 그 대화는 이어 물을 수는 있어도 대개 다시 안 온다.
    """
    if not (lane_id or runner) or stop_reason in ("", "none"):
        return True
    return stop_reason == "tool_use" and (not tool_names or any(name != LANE_REPORT_TOOL for name in tool_names))


SHAPE_VALUE_NAMES = re.compile(r"agent|claude|depth|parent|side|spawn|app", re.I)   # 값까지 남길 이름 — 레인의 갈래를 가를 만한 칸
SHAPE_SECRET_NAMES = re.compile(r"auth|key|token|cookie|secret", re.I)               # 값을 절대 안 남길 이름
SHAPE_VALUE_CHARS = 60      # 남기는 값 하나의 길이
SHAPE_HEAD_CHARS = 160      # system 덩이 하나에서 남기는 머리의 길이 — 첫 덩이(청구 머리줄)의 칸들이 다 들게
SHAPE_NAMES_MOST = 40       # 남기는 이름 묶음 하나의 수 — 넘는 수는 수로만 적는다


def _shape_text(value: object, most: int = SHAPE_VALUE_CHARS) -> str:
    text = value if isinstance(value, str) else json.dumps(value, ensure_ascii=False)
    return "".join(ch if ch.isprintable() else " " for ch in text)[:most]


def _shape_names(names: list[str]) -> str:
    listed = ",".join(names[:SHAPE_NAMES_MOST])
    return listed + (f",+{len(names) - SHAPE_NAMES_MOST}" if len(names) > SHAPE_NAMES_MOST else "")


def _shape_values(pairs: list[tuple[str, object]]) -> str:
    return ";".join(f"{name}={_shape_text(value)}" for name, value in pairs
                    if SHAPE_VALUE_NAMES.search(name) and not SHAPE_SECRET_NAMES.search(name))


def _shape_marks(headers: object, payload: dict) -> list[str]:
    """요청의 갈래를 가를 만한 값들 — 설정(effort · 생각 꼴) · 값을 남기는 머리와 ``user_id`` 칸 · 도구 묶음. 꼴 줄의 앞머리이고,
    한 열쇠 안에서 이 값이 달라지면 다른 대화다(``CacheWarmer.first_seen``)."""
    pairs = sorted((str(name).lower(), value) for name, value in getattr(headers, "items", lambda: [])())
    output, thinking = payload.get("output_config"), payload.get("thinking")
    meta = payload.get("metadata")
    try:
        user = json.loads(meta.get("user_id") or "null") if isinstance(meta, dict) else None
    except (TypeError, ValueError):
        user = None
    user = user if isinstance(user, dict) else {}
    tools = payload.get("tools")
    names = [str(tool.get("name")) for tool in tools if isinstance(tool, dict)] if isinstance(tools, list) else []
    built_in = sorted(name for name in names if not name.startswith("mcp__"))
    return [f"effort={_shape_text(output.get('effort')) if isinstance(output, dict) else '-'}",
            f"thinking={_shape_text(thinking.get('type')) if isinstance(thinking, dict) else '-'}",
            f"header_values=[{_shape_values(pairs)}]",
            f"user_values=[{_shape_values(sorted((str(key), value) for key, value in user.items()))}]",
            f"tools={len(names)}", f"built_in={_shape_names(built_in)}", f"mcp={len(names) - len(built_in)}"]


def conversation_shape(headers: object, payload: dict) -> str:
    """요청의 꼴 한 줄 — 메인 · 레인 · 그 자식 레인 · 포크를 요청의 무엇이 가르나를 기록에서 견주는 재료다.

    칸의 이름을 남긴다. 값은 대화의 열쇠에 드는 모델, 갈래를 가를 만한 값(``_shape_marks``), 출력 상한만 짧게 남기고, 인증 값과
    메시지의 글은 안 남긴다. ``system`` 은 지문 · 길이와 앞 덩이 둘의 머리만, 첫 메시지는 지문 · 길이만이다.
    """
    names = sorted(str(name).lower() for name, _ in getattr(headers, "items", lambda: [])())
    meta = payload.get("metadata")
    meta = meta if isinstance(meta, dict) else {}
    try:
        user = json.loads(meta.get("user_id") or "null")
    except (TypeError, ValueError):
        user = None
    user = user if isinstance(user, dict) else {}
    system = payload.get("system")
    blocks = system if isinstance(system, list) else [system] if system else []
    heads = [_shape_text(block.get("text", "") if isinstance(block, dict) else block, SHAPE_HEAD_CHARS) for block in blocks[:2]]
    messages = payload.get("messages")
    messages = messages if isinstance(messages, list) else []
    first = _without_cache_marks(messages[0]) if messages else None
    return " ".join([
        f"model={_shape_text(payload.get('model'))}", *_shape_marks(headers, payload),
        f"max_tokens={_shape_text(payload.get('max_tokens'))}", f"headers={_shape_names(names)}",
        f"top={_shape_names(sorted(str(key) for key in payload))}", f"meta={_shape_names(sorted(str(key) for key in meta))}",
        f"user_id={_shape_names(sorted(str(key) for key in user))}",
        f"system={_fingerprint(system)[:8]}/{len(json.dumps(system, ensure_ascii=False))}",
        f"system_heads={json.dumps(heads, ensure_ascii=False)}",
        f"first={_fingerprint(first)[:8]}/{len(json.dumps(first, ensure_ascii=False))}", f"messages={len(messages)}"])


def warm_label(session_id: str, key: str) -> str:
    """기록 줄에서 대화를 부르는 이름 — 세션 앞 8자와 열쇠 지문 앞 8자. 한 세션의 레인들이 기록에서 갈린다."""
    return f"{session_id[:8]} conv={_fingerprint(key)[:8]}"


def _has_cache_mark(value: object) -> bool:
    if isinstance(value, dict):
        return "cache_control" in value or any(_has_cache_mark(item) for item in value.values())
    if isinstance(value, list):
        return any(_has_cache_mark(item) for item in value)
    return False


def cache_warm_candidate(session_id: str, payload: dict, body_bytes: int) -> bool:
    """이 요청의 대화를 데울 만한가 — 세션을 알고, 몸이 크고, 캐시 표식이 있고, 생각이 예산 꼴이 아니다."""
    if not session_id or body_bytes < CACHE_WARM_MIN_BYTES:
        return False
    thinking = payload.get("thinking")
    if isinstance(thinking, dict) and thinking.get("type") == "enabled":
        return False  # 예산(budget_tokens)이 max_tokens 1 보다 커서 400 이다
    return any(_has_cache_mark(payload.get(key)) for key in ("system", "tools", "messages"))


def cache_warm_body(body: bytes) -> bytes | None:
    """데우기 요청의 몸 — 실제 요청의 몸에서 max_tokens 를 1 로, stream 을 끈 것. 못 읽는 몸이면 None.

    그 밖은 그대로 둔다 — 캐시가 접두사(tools · system · messages)와 생각 · effort 설정으로 갈려, 하나라도 바꾸면 실제 대화의
    캐시가 아니라 새 캐시를 쓴다.
    """
    try:
        payload = json.loads(body)
    except (ValueError, UnicodeDecodeError):
        return None
    if not isinstance(payload, dict):
        return None
    payload["max_tokens"] = 1
    payload["stream"] = False
    return _json_bytes(payload)


if os.name == "nt":
    import ctypes
    import ctypes.wintypes as _wt

    class _TcpRowOwnerPid(ctypes.Structure):
        _fields_ = [("state", _wt.DWORD), ("local_addr", _wt.DWORD), ("local_port", _wt.DWORD),
                    ("remote_addr", _wt.DWORD), ("remote_port", _wt.DWORD), ("pid", _wt.DWORD)]

    _AF_INET = 2
    _TCP_TABLE_OWNER_PID_ALL = 5
    _PROCESS_QUERY_LIMITED_INFORMATION = 0x1000
    _SYNCHRONIZE = 0x00100000
    _WAIT_OBJECT_0 = 0
    _MIB_TCP_STATE_ESTAB = 5
    _ERROR_INSUFFICIENT_BUFFER = 122  # 표를 잰 뒤 읽기 전에 접속이 늘었다 — 알려 준 크기로 다시 읽는다
    _ERROR_INVALID_PARAMETER = 87     # OpenProcess 가 없는 PID 에 내는 값
    _TCP_TABLE_READS = 4
    _IPHLPAPI = ctypes.WinDLL("iphlpapi")
    _IPHLPAPI.GetExtendedTcpTable.argtypes = [ctypes.c_void_p, ctypes.POINTER(_wt.DWORD), _wt.BOOL, _wt.ULONG,
                                              ctypes.c_int, _wt.ULONG]
    _IPHLPAPI.GetExtendedTcpTable.restype = _wt.DWORD
    _KERNEL32 = ctypes.WinDLL("kernel32", use_last_error=True)
    # 핸들은 64비트다 — 형을 안 주면 ctypes 가 int 로 잘라 넘긴다
    _KERNEL32.OpenProcess.argtypes = [_wt.DWORD, _wt.BOOL, _wt.DWORD]
    _KERNEL32.OpenProcess.restype = _wt.HANDLE
    _KERNEL32.WaitForSingleObject.argtypes = [_wt.HANDLE, _wt.DWORD]
    _KERNEL32.WaitForSingleObject.restype = _wt.DWORD
    _KERNEL32.CloseHandle.argtypes = [_wt.HANDLE]
    _KERNEL32.CloseHandle.restype = _wt.BOOL


def client_pid(server_port: int, peer_port: int) -> int:
    """loopback 접속의 상대 포트로 그 접속을 쥔 클라이언트 프로세스를 찾는다 — 찾으면 PID, 못 찾거나 Windows 가 아니면 0."""
    if os.name != "nt":
        return 0
    try:
        size = _wt.DWORD(0)
        buffer = None
        for _ in range(_TCP_TABLE_READS):
            buffer = ctypes.create_string_buffer(max(size.value, ctypes.sizeof(_wt.DWORD)))
            status = _IPHLPAPI.GetExtendedTcpTable(buffer, ctypes.byref(size), False, _AF_INET,
                                                   _TCP_TABLE_OWNER_PID_ALL, 0)
            if status != _ERROR_INSUFFICIENT_BUFFER:
                break
        if status:
            return 0
        count = _wt.DWORD.from_buffer(buffer).value
        rows = (_TcpRowOwnerPid * count).from_buffer(buffer, ctypes.sizeof(_wt.DWORD))
        for row in rows:
            # 클라이언트 끝은 제 자리가 상대 포트, 맞은편이 서버 포트다 — 포트 칸은 망 차례 16비트다. 같은 포트의
            # 닫히는 줄(TIME_WAIT · PID 0)이 앞에 설 수 있어 맺힌 줄만 본다
            if (row.state == _MIB_TCP_STATE_ESTAB and row.pid
                    and socket.ntohs(row.local_port & 0xFFFF) == peer_port
                    and socket.ntohs(row.remote_port & 0xFFFF) == server_port):
                return int(row.pid)
    except (OSError, ValueError, ctypes.ArgumentError):
        pass
    return 0


def process_gone(pid: int) -> bool:
    """그 프로세스가 끝났다고 확실히 아나 — 모르는 PID(0) · 열 권한이 없는 것 · Windows 가 아닌 곳은 거짓(끝났다고 안 본다)."""
    if not pid or os.name != "nt":
        return False
    try:
        handle = _KERNEL32.OpenProcess(_PROCESS_QUERY_LIMITED_INFORMATION | _SYNCHRONIZE, False, pid)
        if not handle:
            return ctypes.get_last_error() == _ERROR_INVALID_PARAMETER
        try:
            # 기다림이 진 것(WAIT_FAILED)은 끝났다는 뜻이 아니다 — 신호가 선 것만 끝났다고 본다
            return _KERNEL32.WaitForSingleObject(handle, 0) == _WAIT_OBJECT_0
        finally:
            _KERNEL32.CloseHandle(handle)
    except (OSError, ctypes.ArgumentError):
        return False   # 데우는 고리가 이 판정에 죽지 않게 — 모르면 끝났다고 안 본다


class _WarmEntry:
    """데울 대화 하나 — 끝까지 받은 마지막 실제 요청(상류로 나간 길 · 머리 · 몸)과 그 시각들."""

    __slots__ = ("key", "label", "session", "lane", "message_id", "path", "headers", "body", "started", "last_touch",
                 "pings", "busy", "pid")

    def __init__(self, key: str, label: str, path: str, headers: dict, body: bytes, last_touch: float,
                 message_id: str = "", session: str = "", lane: str = "") -> None:
        self.key = key
        self.session = session      # 세션 번호 — 한 세션의 메인과 레인을 잇는다
        self.lane = lane            # 레인 번호 — 메인이면 빈 글
        self.label = label          # 기록 줄에 싣는 이름 — 세션 번호 앞 8자 · 열쇠 지문 앞 8자
        self.message_id = message_id  # 그 실제 요청이 받은 응답의 id — 대화 기록의 마지막 assistant 줄이 같은 id 를 든다
        self.path = path
        self.headers = headers
        self.body = body
        self.started = last_touch     # 담긴 실제 요청이 시작한 때 — 한 세션에 남은 몸들 가운데 지금의 대화를 고른다
        self.last_touch = last_touch  # 캐시가 마지막으로 읽힌 때(실제 요청은 시작한 때) — 간격을 여기서 잰다
        self.pings = 0                # 마지막 실제 요청 뒤에 캐시를 읽힌 데우기 수
        self.busy = False             # 데우기 요청이 나가 있다
        self.pid = 0                  # 그 요청을 보낸 클라이언트 프로세스 — 0 이면 모른다


class CacheWarmer:
    """쉬는 대화의 캐시를 데울 차례를 고른다 — 대화마다 마지막 실제 요청 하나를 메모리에만 기억한다.

    시각은 부르는 쪽이 준다(``time.monotonic`` 초). 대화 ``CACHE_WARM_SESSIONS`` 개까지 들고, 한 대화는 마지막 실제 요청
    뒤 ``cycles`` 번까지만 데운다 — 창을 열어 둔 채 쉬는 대화에 끝없이 나가지 않는다. 레인을 기다리는 대화는 그 레인이
    요청을 보내는 동안 그 횟수를 처음부터 다시 센다(``lane_active``) — 자식이 도는 동안은 반드시 돌아올 대화다.

    자리가 넘치면 몸이 가장 작은 대화가 빠진다 — 놓쳤을 때 다시 쓰는 양이 가장 작은 대화다. 가장 오래 쉬는 대화(레인을 기다리는
    메인 · 자식을 기다리는 부모)는 봉투 위에 대화를 쌓아 끝난 자식 레인보다 대개 커서, 최근에 끝난 레인들에 밀려나지 않는다.

    곁에 응답 id 마다 그 캐시가 이미 확보한 수명의 끝(``alive``)을 든다 — 캐시가 읽혔다고 아는 때(실제 요청의 시작 · 캐시를 읽힌
    데우기의 시작)에 ``ttl_sec`` 를 더한 값이다. 데울 목록에서 빠진 뒤(횟수를 다 썼다 · 밀려났다)에도 그 끝까지 남는다. 캐시를 못
    읽힌 데우기와 진 실제 요청은 그 id 를 바로 지운다 — 살았는지 모르는 캐시를 살았다고 내지 않는다.
    """

    def __init__(self, cycles: int, interval_sec: float, ttl_sec: float = GATEWAY_CACHE_TTL_SEC) -> None:
        self.cycles = cycles
        self.interval_sec = interval_sec
        self.ttl_sec = ttl_sec
        self._entries: list[_WarmEntry] = []
        self._alive: dict[str, float] = {}
        self._shapes: dict[str, list[str]] = {}
        self._lock = threading.Lock()

    def sessions(self) -> int:
        with self._lock:
            return len(self._entries)

    def alive(self, now: float) -> dict[str, float]:
        """응답 id → 확보한 수명의 끝(``now`` 와 같은 시계). 끝이 지난 것은 이때 걷는다."""
        with self._lock:
            self._alive = {message_id: end for message_id, end in self._alive.items() if end > now}
            return dict(self._alive)

    def _secure(self, message_id: str, since: float) -> None:
        # 잠금 안에서만 부른다. 쓸 때도 끝난 것을 걷는다 — /health 를 아무도 안 읽어도 쌓이지 않게
        self._alive = {known: end for known, end in self._alive.items() if end > since}
        if _WARM_MESSAGE_ID.fullmatch(message_id):
            self._alive[message_id] = since + self.ttl_sec

    def first_seen(self, key: str, marks: str) -> bool:
        """그 열쇠에서 이 갈래 값을 처음 보나 — 처음이면 기억한다. 새 대화의 첫 요청이거나, 한 열쇠를 나눠 쓰는 다른 대화(포크)다."""
        with self._lock:
            seen = self._shapes.pop(key, [])
            fresh = marks not in seen
            if fresh and len(seen) < CACHE_WARM_SHAPE_MARKS:
                seen.append(marks)
            else:
                fresh = fresh and not seen
            self._shapes[key] = seen                  # 방금 본 열쇠가 맨 뒤다 — 넘치면 앞에서 잊는다
            for old in list(self._shapes)[:-CACHE_WARM_SHAPES]:
                del self._shapes[old]
            return fresh

    def touch(self, key: str, now: float) -> None:
        """실제 요청이 시작됐다 — 곧 그 요청이 캐시를 읽으니 그 대화의 데우기를 미룬다."""
        with self._lock:
            for entry in self._entries:
                if entry.key == key:
                    entry.last_touch = now

    def remember(self, key: str, session_id: str, path: str, headers: dict, body: bytes, started: float,
                 message_id: str = "", hold: bool = True, lane_id: str = "", pid: int = 0) -> None:
        """끝까지 받은 실제 요청을 담는다 — 같은 대화면 바꿔 끼워 횟수를 처음부터 센다. ``started`` 는 그 요청이 시작한 때고,
        ``message_id`` 는 그 요청이 받은 응답의 id 다(``alive`` 에 ``started`` 부터의 수명으로 든다). 자리가 넘치면 몸이 가장
        작은 대화가 빠진다 — 새로 온 것일 수도 있다. 크기가 같으면 최근에 담긴 것이 남는다.

        ``hold`` 가 거짓이면 데울 목록에 안 담고 그 대화의 옛 몸도 걷는다(멈춘 레인). 확보한 수명은 똑같이 든다 — 방금 읽힌
        캐시라, 그 끝 안에 누가 이어 물으면 캐시로 읽힌다. ``pid`` 는 그 요청을 보낸 클라이언트 프로세스다(``due`` 가 본다)."""
        entry = _WarmEntry(key, warm_label(session_id, key), path, headers, body, started, message_id,
                           session_id, lane_id)
        entry.pid = pid
        with self._lock:
            if not hold:
                self._entries = [old for old in self._entries if old.key != key]
                self._secure(message_id, started)
                return
            held = [entry] + [old for old in self._entries if old.key != key]
            if len(held) > CACHE_WARM_SESSIONS:
                # 정렬은 안정이라 크기가 같으면 목록 차례(새로 담긴 것이 앞)가 남는다
                held = sorted(held, key=lambda kept: len(kept.body), reverse=True)[:CACHE_WARM_SESSIONS]
            self._entries = held
            self._secure(message_id, started)

    def lane_active(self, session_id: str, parent_lane_id: str = "") -> int:
        """레인의 실제 요청이 왔다 — 그 레인을 기다리는 대화(같은 세션의 메인 · ``parent_lane_id`` 가 댄 부모 레인)의 데우기
        횟수를 처음부터 센다. 기다리는 쪽은 자식이 요청을 보내는 동안 횟수를 다 쓰지 않고, 자식이 조용해지면 그 뒤 정해진
        횟수에서 멈춘다. 간격은 안 건드린다 — 자식의 요청은 기다리는 쪽의 캐시를 읽지 않는다. 러너의 알림(``RUNNER_WAIT_PATH``)도
        같은 손이다 — 러너는 부른 대화의 자식이고, ``parent_lane_id`` 는 러너를 부른 레인이다.

        메인 · 부모마다 가장 나중에 담긴 몸 하나만 다시 센다 — 압축했거나 모델을 바꾼 대화의 옛 몸은 열쇠가 달라 목록에
        남는데, 다시 안 이어질 몸이라 제 횟수에서 멈추게 둔다. 다시 센 대화 수를 낸다."""
        restarted = 0
        with self._lock:
            for lane in {"", parent_lane_id}:
                waiting = [entry for entry in self._entries if entry.session == session_id and entry.lane == lane]
                if waiting:
                    max(waiting, key=lambda entry: entry.started).pings = 0
                    restarted += 1
        return restarted

    def forget(self, key: str) -> None:
        """그 대화를 더 데우지 않는다 — 실제 요청이 졌거나 데울 꼴이 아니게 됐다. 그 대화의 확보한 수명도 지운다."""
        with self._lock:
            for entry in self._entries:
                if entry.key == key:
                    self._alive.pop(entry.message_id, None)
            self._entries = [entry for entry in self._entries if entry.key != key]

    def due(self, now: float, gone: Callable[[int], bool] = process_gone) -> list[_WarmEntry]:
        """지금 데울 대화들 — 고른 것은 ``finish`` 가 풀 때까지 다시 안 고른다. 차례가 된 대화의 클라이언트 프로세스가
        끝났으면(``gone``) 데우지 않고 버린다 — 창을 닫은 대화는 돌아올 길이 없다. 확보한 수명은 그 끝까지 둔다."""
        with self._lock:
            ready = [entry for entry in self._entries
                     if not entry.busy and now - entry.last_touch >= self.interval_sec]
            closed = [entry for entry in ready if gone(entry.pid)]
            if closed:
                self._entries = [entry for entry in self._entries if entry not in closed]
            picked = [entry for entry in ready if entry not in closed]
            for entry in picked:
                entry.busy = True
        for entry in closed:
            log(f"cache warm drop session={entry.label} client ended pid={entry.pid}")
        return picked

    def finish(self, entry: _WarmEntry, kept: bool, touched: float) -> None:
        """데우기 요청이 끝났다 — 캐시를 읽혔고 횟수가 남았으면 다음 간격을 ``touched`` 부터 재고, 아니면 그 대화를 버린다.

        그 사이 실제 요청이 같은 대화를 새로 담았으면 ``entry`` 는 이미 목록에 없어, 끝난 데우기가 새 것을 건드리지 않는다.
        """
        with self._lock:
            entry.busy = False
            entry.last_touch = touched
            entry.pings += 1
            if kept:
                self._secure(entry.message_id, touched)
            else:
                self._alive.pop(entry.message_id, None)
            if not kept or entry.pings >= self.cycles:
                self._entries = [old for old in self._entries if old is not entry]


_WARMER = CacheWarmer(CACHE_WARM_CYCLES, CACHE_WARM_INTERVAL_SEC)


def runner_waiting(body: bytes | None) -> tuple[int, dict[str, object]]:
    """러너의 알림 하나를 받는다 — (HTTP 상태, 답). 몸 {"session": <세션 번호>, "lane": <러너를 부른 레인 번호 · 메인이면 빈 글>}
    이 꼴에 맞으면 그 세션의 메인과 그 레인의 데우기 횟수를 처음부터 센다(``CacheWarmer.lane_active``). 꼴이 틀리면 400 이고
    아무것도 안 건드린다. 다른 세션 · 그 세션의 다른 레인은 안 건드린다."""
    global _RUNNER_WAITS
    try:
        notice = json.loads(body) if body else None
    except (ValueError, UnicodeDecodeError):
        notice = None
    session = notice.get("session") if isinstance(notice, dict) else None
    lane = notice.get("lane", "") if isinstance(notice, dict) else None
    if not (isinstance(session, str) and _SESSION_ID.fullmatch(session)
            and isinstance(lane, str) and _RUNNER_LANE.fullmatch(lane)):
        return 400, {"type": "error", "error": {"type": "invalid_request_error",
                                                "message": 'expected {"session": "<uuid>", "lane": "<lane id or empty>"}'}}
    restarted = _WARMER.lane_active(session, lane)
    with _STATS_LOCK:
        _RUNNER_WAITS += 1
    log(f"runner wait session={session[:8]} lane={lane or '-'} restarted={restarted}")
    return 200, {"status": "ok", "restarted": restarted}


def _count_cache_warm(kept: bool) -> None:
    global _CACHE_WARM_SENT, _CACHE_WARM_FAILED
    with _STATS_LOCK:
        if kept:
            _CACHE_WARM_SENT += 1
        else:
            _CACHE_WARM_FAILED += 1


def _send_cache_warm(entry: _WarmEntry) -> tuple[int, dict]:
    """데우기 요청 하나를 게이트웨이로 보낸다 — (HTTP 상태, 사용량). 접속 · 읽기가 지면 예외. 다시 보내지 않는다."""
    body = cache_warm_body(entry.body)
    if body is None:
        raise ValueError("stored request body is not a JSON object")
    conn = _UPSTREAM.open()
    try:
        if conn.sock is not None:
            conn.sock.settimeout(CACHE_WARM_TIMEOUT_SEC)
        conn.request("POST", entry.path, body=body,
                     headers={**entry.headers, "Content-Length": str(len(body)), "Connection": "close"})
        response = conn.getresponse()
        return response.status, _json_usage(response.read())
    finally:
        _UPSTREAM.close(conn)


def cache_warm_ping(warmer: CacheWarmer, entry: _WarmEntry) -> None:
    """고른 대화 하나를 데우고 결말을 적는다 — 200 이고 캐시를 읽혔을 때만 그 대화를 계속 데운다.

    200 인데 캐시를 못 읽혔으면 이미 사라진 캐시다 — 계속 보내면 간격마다 대화를 다시 쓰기만 해서 버린다.
    기록 줄에는 세션 번호 앞 8자 · 열쇠 지문 앞 8자와 숫자만 싣는다.
    """
    started = time.monotonic()
    kept = False
    try:
        status, usage = _send_cache_warm(entry)
        read = usage.get("cache_read_input_tokens")
        kept = status == 200 and type(read) is int and read > 0
        detail = f"HTTP {status} cache_read={'unknown' if read is None else read}"
    except (OSError, http.client.HTTPException, ValueError) as error:
        detail = f"failed: {error!r}"
    _count_cache_warm(kept)
    log(f"cache warm session={entry.label} {detail} bytes={len(entry.body)} "
        f"total={time.monotonic() - started:.3f}s{'' if kept else ' (dropped)'}")
    warmer.finish(entry, kept, started)


def _cache_warm_loop(warmer: CacheWarmer) -> None:
    """데울 차례가 된 대화를 틱마다 골라 대화마다 따로 보낸다 — 한 대화의 느린 답이 다른 대화의 간격을 밀지 않게."""
    while True:
        time.sleep(CACHE_WARM_TICK_SEC)
        for entry in warmer.due(time.monotonic()):
            threading.Thread(target=cache_warm_ping, args=(warmer, entry), daemon=True, name="pgpt-cache-ping").start()


GEMINI_PREFIX = "/gpgpta01-gpt/v1beta"


def patch_tool_descriptions(payload: dict) -> int:
    """Claude Messages 본문의 최상위 ``tools`` 에서 빈/누락 description 을 채우고 채운 수를 돌려준다.

    게이트웨이는 Messages 를 Bedrock Converse 로 옮기고, Converse 의 ``ToolSpecification.description`` 은 길이가 1 이상이다.
    Messages 의 도구는 다 ``name`` 을 단다. 부르는 쪽은 Claude Messages 갈래뿐이다 — Responses 는 빈 설명을 namespace 안쪽까지 그대로 받고(회사 실측
    #226 ⑮ ⑰), 웹서치 · Codex 검색 메움이 지은 본문은 이 갈래를 안 탄다.
    ⚠ 본문 전체를 훑지 않는다 — 대화 이력(tool_use input 등)에 우연히 든 "tools" 까지 바뀐다.
    """
    tools = payload.get("tools")
    if not isinstance(tools, list):
        return 0
    patched = 0
    for index, tool in enumerate(tools):
        if not isinstance(tool, dict):
            continue
        description = tool.get("description")
        if description is None or (isinstance(description, str) and not description.strip()):
            label = tool.get("name") or tool.get("type") or f"tool_{index}"
            tool["description"] = f"{label} tool"
            patched += 1
    return patched


# Claude Code 는 대시 표기(claude-opus-5-5)로 보내는데 게이트웨이의 철자는 모델마다 다르다 — 대개 점 표기(claude-opus-5.5)고
# 페이블은 대시 그대로(claude-fable-5-1)다. 그래서 대시 이름은 목록에 선 철자를 따르고, 목록을 못 읽으면 점 표기로 보낸다.
# 계열 이름은 고정하지 않는다 — 새 계열이 나와도 프록시를 안 고치게.
_CLAUDE_DASH_VERSION = re.compile(
    r"^(claude-[a-z]+-\d+)-(\d+)(.*)$",
    re.IGNORECASE,
)

# 대체할 이름이 목록에 없을 때 고를 계열. 대체는 Claude Code 가 곁 호출에 제 손으로 보내는 이름(하이쿠 ·
# claude-sonnet-5*)에만 건다 — 사람이 고르는 이름(claude-fable-* · 판을 안 박은 -latest 등)을 구해 주면 400 이
# 보여야 할 자리에 다른 모델이 200 으로 답한다(결정 0164).
_CLAUDE_FALLBACK_FAMILIES = {"haiku": ("haiku", "sonnet")}


def parse_model_map(text: str) -> list[tuple[str, str]]:
    """``PGPT_PROXY_MODEL_MAP`` — ``요청이름=보낼이름`` 을 ``;`` · ``,`` · 줄바꿈으로 잇는다. 왼쪽은 글롭(*)."""
    rules: list[tuple[str, str]] = []
    for item in re.split(r"[;,\n]", text or ""):
        if "=" not in item:
            continue
        pattern, target = (part.strip() for part in item.split("=", 1))
        if pattern and target:
            rules.append((pattern.lower(), target))
    return rules


# 사용자가 정한 대체 규칙 — 목록보다 앞선다. 예: claude-haiku*=claude-sonnet-4.6;claude-sonnet-5*=claude-sonnet-5
MODEL_MAP = parse_model_map(os.environ.get("PGPT_PROXY_MODEL_MAP", ""))


def claude_family_version(model: str) -> tuple[str, tuple[int, ...]] | None:
    """``claude-sonnet-4.6`` → ("sonnet", (4, 6)), ``claude-3-5-haiku-20241022`` → ("haiku", (3, 5)). 날짜 꼬리는 뺀다."""
    lower = re.sub(r"-\d{8}$", "", model.strip().lower())
    tokens = re.split(r"[-.]", lower)
    if len(tokens) < 2 or tokens[0] != "claude":
        return None
    family = next((token for token in tokens[1:] if token.isalpha()), None)
    if not family:
        return None
    version = tuple(int(token) for token in tokens[1:] if token.isdigit() and len(token) <= 2)
    return family, version[:2]


def _dotted_claude_name(name: str) -> str:
    if "." in name:
        return name
    match = _CLAUDE_DASH_VERSION.match(name)
    if not match:
        return name
    return f"{match.group(1)}.{match.group(2)}{match.group(3)}"


def is_substitution_target(model: str) -> bool:
    """Claude Code 가 곁 호출에 제 손으로 보내는 이름(하이쿠 · claude-sonnet-5*)인가 — 이 이름만 다른 판으로 갈아 보낸다."""
    lower = model.strip().lower()
    return "haiku" in lower or lower.startswith("claude-sonnet-5")


def is_bare_sonnet5(model: str) -> bool:
    """판을 안 박은 claude-sonnet-5(날짜 꼬리는 뗀다)인가 — /model 의 claude-sonnet-5-5 같은 판 박힌 이름은 아니다."""
    return re.sub(r"-\d{8}$", "", model.strip().lower()) == "claude-sonnet-5"


def needs_model_list(model: object) -> bool:
    """목록을 읽어야 이름이 서나 — 대체 대상이거나 철자를 고를 대시 이름일 때만 읽는다. 점 표기 · 판 없는 이름은 안 읽는다."""
    if not isinstance(model, str):
        return False
    bare = re.sub(r"-\d{8}$", "", model.strip())
    return is_substitution_target(bare) or _dotted_claude_name(bare) != bare


def newest_listed_claude(family: str, listed: frozenset[str]) -> str | None:
    """목록에서 그 계열의 가장 높은 판. 날짜 붙은 이름은 고르지 않는다."""
    best: tuple[tuple[int, ...], str] | None = None
    for model_id in listed:
        if re.search(r"-\d{8}$", model_id):
            continue
        parsed = claude_family_version(model_id)
        if not parsed or parsed[0] != family:
            continue
        if best is None or parsed[1] > best[0]:
            best = (parsed[1], model_id)
    return best[1] if best else None


def resolve_claude_model(model: str, listed: frozenset[str] | None = None) -> tuple[str, str]:
    """(보낼 이름, 근거). 근거: config(사용자 규칙) · list(게이트웨이 목록) · fixed(기본 규칙) · spelling(표기만)."""
    name = model.strip()
    lower = name.lower()
    for pattern, target in MODEL_MAP:
        if fnmatch.fnmatchcase(lower, pattern):
            return target, "config"
    if listed is not None and needs_model_list(name):
        listed_lower = {item.lower(): item for item in listed}
        bare = re.sub(r"-\d{8}$", "", name)
        # 받은 철자가 먼저다 — 점으로 고친 철자를 먼저 보면 대시가 제 철자인 claude-fable-5-1 이 400 으로 간다
        for spelled in (bare.lower(), _dotted_claude_name(bare).lower()):
            if spelled in listed_lower:
                return listed_lower[spelled], "list"  # 게이트웨이가 들였다 — 대체하지 않는다
        parsed = claude_family_version(name)
        if is_bare_sonnet5(name) and CLAUDE_SONNET5_SUBSTITUTE.lower() in listed_lower:
            return listed_lower[CLAUDE_SONNET5_SUBSTITUTE.lower()], "list"
        if parsed and is_substitution_target(name):
            for family in _CLAUDE_FALLBACK_FAMILIES.get(parsed[0], (parsed[0],)):
                pick = newest_listed_claude(family, listed)
                if pick:
                    return pick, "list"
    # 목록을 못 읽었을 때 — 하이쿠는 대시→점 변환보다 먼저 본다(CLI 가 박은 판 · 날짜가 게이트웨이의 판과 어긋난다)
    if "haiku" in lower:
        return CLAUDE_HAIKU_SUBSTITUTE, "fixed"
    # claude-sonnet-5 와 날짜 박힌 claude-sonnet-5-20260219 — 판 박힌 claude-sonnet-5-5 는 5.5 로
    if is_bare_sonnet5(name):
        return CLAUDE_SONNET5_SUBSTITUTE, "fixed"
    if lower.startswith("claude-sonnet-5"):
        return CLAUDE_SONNET_SUBSTITUTE, "fixed"
    return _dotted_claude_name(name), "spelling"


def normalize_pgpt_claude_model(model: str, listed: frozenset[str] | None = None) -> str:
    """Claude ID 의 점 표기를 되살리고, 게이트웨이 목록에 없는 별칭을 바꾼다."""
    if not isinstance(model, str):
        return model
    if not model.strip():
        return model
    return resolve_claude_model(model, listed)[0]


class GatewayModelList:
    """게이트웨이 ``/v1/models`` 를 키별로 읽어 둔다 — 대체할 이름이 들어왔을 때만 읽는다.

    못 읽으면 None 을 돌려 기본 규칙으로 간다(요청은 막지 않는다). 실패 뒤에는 ``retry`` 초 동안 다시 묻지 않고,
    전에 읽은 목록이 있으면 그것을 계속 쓴다. 키 원문은 남기지 않는다(해시만).
    """

    def __init__(self, base_url: str, *, ttl: float, retry: float, timeout: float) -> None:
        parts = urlsplit(base_url if "://" in base_url else f"http://{base_url}")
        self._scheme = parts.scheme
        self._host = parts.hostname or ""
        self._port = parts.port or (443 if parts.scheme == "https" else 80)
        self._ttl = ttl
        self._retry = retry
        self._timeout = timeout
        self._lock = threading.Lock()
        self._key_locks: dict[str, threading.Lock] = {}
        self._cache: dict[str, tuple[frozenset[str] | None, float, float]] = {}  # ids, 읽은 때, 다음에 물을 때
        self._fetches = 0
        self._failures = 0

    def stats(self) -> dict[str, object]:
        with self._lock:
            latest = max(self._cache.values(), key=lambda entry: entry[1], default=None)
            return {
                "model_list": self._ttl > 0,
                "model_list_fetches": self._fetches,
                "model_list_failures": self._failures,
                "model_list_size": len(latest[0]) if latest and latest[0] is not None else 0,
                "model_list_age_sec": round(time.monotonic() - latest[1]) if latest and latest[0] is not None else None,
                "model_map_rules": len(MODEL_MAP),
            }

    def _fetch(self, token: str) -> frozenset[str]:
        cls = http.client.HTTPSConnection if self._scheme == "https" else http.client.HTTPConnection
        conn = cls(self._host, self._port, timeout=self._timeout)
        try:
            conn.request("GET", f"{ALLOWED_PREFIX}v1/models", headers={"Authorization": f"Bearer {token}"})
            response = conn.getresponse()
            body = response.read()
        finally:
            conn.close()
        if response.status != 200:
            raise OSError(f"HTTP {response.status}")
        data = json.loads(body).get("data")
        if not isinstance(data, list):
            raise ValueError("no data list")
        return frozenset(str(item["id"]) for item in data if isinstance(item, dict) and item.get("id"))

    def get(self, token: str | None) -> frozenset[str] | None:
        if self._ttl <= 0 or not token or not self._host:
            return None
        key = hashlib.sha256(token.encode("utf-8")).hexdigest()[:16]
        with self._lock:
            entry = self._cache.get(key)
            if entry and time.monotonic() < entry[2]:
                return entry[0]
            key_lock = self._key_locks.setdefault(key, threading.Lock())
        with key_lock:  # 같은 키로 동시에 들어온 요청은 한 번만 읽는다
            with self._lock:
                entry = self._cache.get(key)
                if entry and time.monotonic() < entry[2]:
                    return entry[0]
                self._fetches += 1
            try:
                ids = self._fetch(token)
            except (OSError, ValueError, KeyError, TypeError, http.client.HTTPException) as error:
                with self._lock:
                    self._failures += 1
                    previous = entry[0] if entry else None
                    self._cache[key] = (previous, entry[1] if entry else 0.0, time.monotonic() + self._retry)
                log(f"model list unavailable ({type(error).__name__}: {error}) — "
                    f"{'keeping previous list' if previous is not None else 'using fixed substitutions'}")
                return previous
            now = time.monotonic()
            with self._lock:
                self._cache[key] = (ids, now, now + self._ttl)
            log(f"model list loaded: {len(ids)} models")
            return ids


# TTL 0 이면 목록을 안 읽고 고정 규칙만 쓴다.
_GATEWAY_MODELS = GatewayModelList(
    UPSTREAM,
    ttl=_env_float("PGPT_PROXY_MODEL_LIST_TTL_SEC", 600.0),
    retry=_env_float("PGPT_PROXY_MODEL_LIST_RETRY_SEC", 60.0),
    timeout=_env_float("PGPT_PROXY_MODEL_LIST_TIMEOUT_SEC", 5.0),
)


def bearer_token(headers: object) -> str | None:
    """요청 머리의 P-GPT 키 — ``Authorization: Bearer`` 가 먼저, 없으면 ``x-api-key``."""
    auth = headers.get("Authorization") if hasattr(headers, "get") else None
    if isinstance(auth, str) and auth.lower().startswith("bearer ") and auth[7:].strip():
        return auth[7:].strip()
    key = headers.get("x-api-key") if hasattr(headers, "get") else None
    return key.strip() if isinstance(key, str) and key.strip() else None


def is_model_substitution(before: object, after: object) -> bool:
    """같은 모델의 점 표기만 고친 것이 아니라 다른 모델로 보냈으면 참."""
    if not isinstance(before, str) or not isinstance(after, str):
        return False
    spelled = re.sub(r"-\d{8}$", "", before.strip().lower()).replace("-", ".")
    return spelled != after.strip().lower().replace("-", ".")


def _hyphen_claude_name(name: str) -> str:
    """``claude-opus-5.5`` → ``claude-opus-5-5`` — 게이트웨이 철자를 Claude Code 가 읽는 하이픈 꼴로. 점이 없으면 그대로."""
    return re.sub(r"(?<=\d)\.(?=\d)", "-", name) if name.lower().startswith("claude-") else name


def echo_requested_model(data: bytes, sent: str, requested: str) -> tuple[bytes, bool]:
    """응답 바이트의 첫 ``"model":"<보낸 이름>"`` 을 클라이언트가 읽는 이름으로 바꾼다. (바꾼 바이트, 바꿨나).

    스트림은 ``message_start`` 의 ``message.model`` 이, 비스트리밍은 본문의 ``model`` 이 첫 것이다. 보낸 이름과 다른 이름이
    오면(게이트웨이가 다른 모델로 답했다) 손대지 않는다. ⚠ 조각 경계에 걸쳐 갈린 이름은 못 바꾼다 — 그 판은 그대로 넘긴다.
    """
    pattern = re.compile(rb'"model"\s*:\s*' + re.escape(json.dumps(sent).encode("ascii")))
    replaced, count = pattern.subn(b'"model":' + json.dumps(requested).encode("ascii"), data, count=1)
    return replaced, bool(count)


def normalize_claude_model_id(payload: dict[str, object], path: str = "",
                              listed: frozenset[str] | None = None) -> bool:
    """Messages 요청의 Claude 소수 판 ID 를 P-GPT 의 점 표기로 되살린다."""
    if not path.rstrip("/").endswith("/v1/messages"):
        return False
    model = payload.get("model")
    if not isinstance(model, str):
        return False
    fixed = normalize_pgpt_claude_model(model, listed)
    if fixed == model:
        return False
    payload["model"] = fixed
    return True


def _content_blocks(content: object) -> list[dict[str, object]]:
    if isinstance(content, str):
        return [{"type": "text", "text": content}] if content.strip() else []
    if not isinstance(content, list):
        return []

    blocks: list[dict[str, object]] = []
    for block in content:
        if not isinstance(block, dict):
            continue
        if block.get("type") == "text" and not str(block.get("text", "")).strip():
            continue
        blocks.append(block)
    return blocks


# 짝 없는 tool_result 를 바꾼 글 블록의 머리 — 모델이 읽는 글이라 영어로 둔다
_ORPHAN_RESULT_HEAD = "[earlier tool result {id}]"


def _unpair_orphan_results(content: list) -> int:
    """앞 assistant 턴이 없는 user 턴의 tool_result 를 글 블록으로 바꾸고 바꾼 수를 돌려준다.

    Bedrock 은 앞 턴의 tool_use 와 짝이 없는 tool_result 를 400(Expected toolResult blocks)으로 거절하고, 그 대화는 같은
    요청을 되풀이하다 못 선다. 안의 글은 머리 뒤에 잇고 글이 아닌 블록(그림 따위)은 그 뒤에 그대로 둔다. tool_result 의
    cache_control 은 바꾼 글 블록으로 옮긴다 — 캐시 표식의 자리 수가 그대로다.
    """
    converted = 0
    out: list = []
    for block in content:
        if not isinstance(block, dict) or block.get("type") != "tool_result":
            out.append(block)
            continue
        converted += 1
        inner = block.get("content")
        texts: list[str] = [inner] if isinstance(inner, str) else []
        extra: list = []
        for item in inner if isinstance(inner, list) else []:
            if isinstance(item, dict) and item.get("type") == "text":
                texts.append(str(item.get("text", "")))
            elif isinstance(item, dict):
                extra.append(item)
        head = _ORPHAN_RESULT_HEAD.format(id=block.get("tool_use_id", ""))
        body = "\n".join(text for text in texts if text.strip())
        note: dict[str, object] = {"type": "text", "text": f"{head}\n{body}" if body else head}
        if "cache_control" in block:
            note["cache_control"] = block["cache_control"]
        out.append(note)
        out.extend(extra)
    if converted:
        content[:] = out
    return converted


def _hoist_tool_images(content: list) -> int:
    """tool_result 안의 그림(_HOISTED_BLOCKS)을 같은 user 메시지의 마지막 tool_result 뒤로 옮기고, 옮긴 수를 돌려준다.

    빈 자리에는 옮겼다는 표지를 둔다 — tool_result 가 비면 모델이 「(empty)」로 읽는다. ⚠ 그림을 tool_result
    앞에 끼우지 않는다 — 짝 검사가 400 을 낸다. 왜 옮기나는 README 「그림 끌어내기」 칸.
    """
    moved: list[dict] = []
    last_result = -1
    for index, block in enumerate(content):
        if not isinstance(block, dict) or block.get("type") != "tool_result":
            continue
        last_result = index
        inner = block.get("content")
        if not isinstance(inner, list):
            continue
        before = len(moved)
        kept: list = []
        for item in inner:
            if isinstance(item, dict) and item.get("type") in _HOISTED_BLOCKS:
                moved.append({"type": "text", "text": f"[{item['type']} from tool result {block.get('tool_use_id', '')}]"})
                # cache_control 은 떼고 옮긴다 — 그대로 두면 캐시 경계가 하나 늘어 「cache_control 블록은 4개까지」 400 이 날 수 있다
                moved.append({k: v for k, v in item.items() if k != "cache_control"})
                kept.append({"type": "text", "text": f"[{item['type']} attached after this tool result]"})
            else:
                kept.append(item)
        if len(moved) > before:
            content[index] = {**block, "content": kept}
    if moved:
        content[last_result + 1:last_result + 1] = moved
    return len(moved) // 2


# 그림만 옮긴다 — PDF(document)는 게이트웨이가 자리와 상관없이 삼킨다(회사 실측 #193 ③㉡ · 결정 0165). 옮기는 대신
# _note_documents 가 안내 글로 바꾼다. ⚠ PDF 를 옮기면 tool_result 에는 「붙였다」는 표지만 남아 모델이 PDF 가 왔다고 믿는다.
_HOISTED_BLOCKS = {"image"}
# 모델이 읽는 글이라 영어로 둔다. Read 의 pages 는 페이지를 그림으로 그려 보내고, 그 그림은 게이트웨이를 지난다(#193 ③㉡ 뒤집기)
_DOCUMENT_NOTE_TEXT = (
    "[PDF/document attachment not delivered: the P-GPT gateway drops document blocks, so the model cannot see "
    "this file. Do not guess its contents. Read the PDF again with the Read tool's pages parameter (for example "
    "pages \"1-5\"); that renders the pages as images, which do get through. If the file is DRM-protected (its "
    "first bytes are not %PDF), use the drm-office-read skill instead.]"
)
# Anthropic 이 한 요청에 받는 cache_control 수 — 넘기면 400 이다
_CACHE_MARK_LIMIT = 4


def _document_note(block: dict) -> dict:
    """document 블록 하나를 모델이 읽을 글로 바꾼다 — 글 원본(source.type text)이면 그 글을, 아니면 안내를 싣는다.

    cache_control 은 그 자리에 남긴다 — 캐시 경계가 옮겨지면 앞 요청이 데운 접두사를 못 찾는다.
    """
    source = block.get("source")
    title = block.get("title") if isinstance(block.get("title"), str) else ""
    if isinstance(source, dict) and source.get("type") == "text" and isinstance(source.get("data"), str):
        text = (f"[document: {title}]\n" if title else "[document]\n") + source["data"]
    else:
        text = _DOCUMENT_NOTE_TEXT if not title else f"{_DOCUMENT_NOTE_TEXT[:-1]} Title: {title}]"
    note: dict = {"type": "text", "text": text}
    if "cache_control" in block:
        note["cache_control"] = block["cache_control"]
    return note


def _note_documents(content: list) -> int:
    """user 턴과 그 안의 tool_result 에 든 document 블록을 글로 바꾸고 바꾼 수를 돌려준다(상류 v34 `3b1b3ad`)."""
    noted = 0
    for index, block in enumerate(content):
        if not isinstance(block, dict):
            continue
        if block.get("type") == "document":
            content[index] = _document_note(block)
            noted += 1
            continue
        inner = block.get("content") if block.get("type") == "tool_result" else None
        if isinstance(inner, list) and any(isinstance(item, dict) and item.get("type") == "document" for item in inner):
            content[index] = {**block, "content": [
                _document_note(item) if isinstance(item, dict) and item.get("type") == "document" else item
                for item in inner]}
            noted += sum(1 for item in inner if isinstance(item, dict) and item.get("type") == "document")
    return noted


# Claude Code 가 도구 인자를 못 받아들였을 때 그 도구의 결과로 돌려보내는 글의 머리와, 잘린 인자가 내는 두 꼴의 표지 —
# JSON 이 안 읽혔다 · 읽히되 필수 칸이 빠졌다
_TOOL_INPUT_ERROR_HEAD = "<tool_use_error>InputValidationError:"
_TOOL_INPUT_ERROR_MARKS = ("could not be parsed as JSON", "The required parameter")
# 모델이 읽는 글이라 영어로 둔다. 잘렸다고 단정하지 않는다 — 같은 오류는 상한과 무관하게 깨진 인자에도 온다
_TRUNCATION_NOTE_TEXT = (
    "[Note from the local proxy: this gateway ends one streamed response at {cap} output tokens, thinking included. "
    "If this tool call was cut off at that limit, the same call will be cut off again - send its content in several "
    "smaller calls.]"
)


def _is_tool_input_error(text: object) -> bool:
    return (isinstance(text, str) and text.lstrip().startswith(_TOOL_INPUT_ERROR_HEAD)
            and any(mark in text for mark in _TOOL_INPUT_ERROR_MARKS))


def _note_truncated_calls(content: list, cap: int) -> int:
    """user 턴의 tool_result 가운데 인자 오류에 출력 상한의 사실을 덧붙이고 붙인 수를 돌려준다.

    붙이는 글은 오류 글과 상한 값만으로 정해진다 — 같은 메시지가 뒤 요청의 이력으로 다시 와도 같은 바이트가 되어 캐시
    접두사가 안 흔들린다. 블록의 다른 칸(cache_control 등)은 그대로 둔다.
    """
    note = _TRUNCATION_NOTE_TEXT.format(cap=cap)
    noted = 0
    for index, block in enumerate(content):
        if not isinstance(block, dict) or block.get("type") != "tool_result" or block.get("is_error") is not True:
            continue
        inner = block.get("content")
        if _is_tool_input_error(inner):
            content[index] = {**block, "content": f"{inner}\n{note}"}
        elif isinstance(inner, list) and any(
                isinstance(item, dict) and item.get("type") == "text" and _is_tool_input_error(item.get("text")) for item in inner):
            content[index] = {**block, "content": [*inner, {"type": "text", "text": note}]}
        else:
            continue
        noted += 1
    return noted


def _cache_mark_count(payload: dict, messages: list) -> int:
    """요청이 쓰는 캐시 표식 수 — 최상위 자동 캐시 · tools · system · 메시지 블록 · tool_result 안 블록."""
    count = 1 if "cache_control" in payload else 0
    for group in (payload.get("tools"), payload.get("system")):
        if isinstance(group, list):
            count += sum(1 for block in group if isinstance(block, dict) and "cache_control" in block)
    for message in messages:
        for block in message["content"] if isinstance(message["content"], list) else []:
            if not isinstance(block, dict):
                continue
            count += "cache_control" in block
            inner = block.get("content") if block.get("type") == "tool_result" else None
            if isinstance(inner, list):
                count += sum(1 for item in inner if isinstance(item, dict) and "cache_control" in item)
    return count


def _mark_hoisted_run(payload: dict, messages: list, moved: int) -> bool | None:
    """마지막 user 메시지에서 옮긴 그림 묶음의 양쪽에 캐시 표식이 서게, 빠진 쪽에 그 메시지의 표식을 본떠 단다.

    캐시는 표식에서 뒤로 20 칸까지만 앞 요청의 저장 지점을 찾는데, 옮기기는 tool_result 안의 한 칸을 그림마다 두 칸으로
    늘려 그 창을 넘긴다(README 「그림 끌어내기」). 묶음 앞(마지막 tool_result)의 표식은 이번 요청이 앞 저장 지점을 읽게 하고,
    묶음 끝의 표식은 다음 요청이 읽을 자리를 남긴다. 그 메시지에 표식이 없으면 클라이언트가 캐시를 안 쓰는 자리라 안 단다.
    ⚠ 묶음 끝 표식은 마지막 그림이 아니라 그 앞 이름표 글에 단다 — 게이트웨이는 표식을 Converse 의 `cachePoint` 블록으로 옮기는데
    그림 바로 뒤의 `cachePoint` 는 문서에도 실측에도 없다. 글 뒤는 표준 자리다(결정 0175).
    돌려주는 것: 달았으면 True · 한도가 차 못 달았으면 False · 달 까닭이 없으면 None.
    """
    content = messages[-1]["content"]
    last_result = max(i for i, block in enumerate(content) if isinstance(block, dict) and block.get("type") == "tool_result")
    run_end = last_result + 2 * moved
    marks = [i for i, block in enumerate(content) if isinstance(block, dict) and "cache_control" in block]
    if not marks:
        return None
    # 표식은 묶음 안에 없다(옮길 때 뗐다) — 그래서 한쪽은 이미 서 있고 빠진 쪽은 많아야 하나다
    if any(i <= last_result for i in marks) and any(i >= run_end for i in marks):
        return None
    if _cache_mark_count(payload, messages) >= _CACHE_MARK_LIMIT:
        return False
    # 같은 메시지의 표식을 본뜬다 — TTL 이 그 표식과 같아야 「긴 TTL 이 앞」 차례가 안 깨진다
    target = run_end - 1 if marks[-1] <= last_result else last_result
    content[target] = {**content[target], "cache_control": dict(content[marks[-1]]["cache_control"])}
    return True


def sanitize_payload(payload: dict[str, object]) -> dict[str, object]:
    """Anthropic /v1/messages 본문을 Bedrock 라우트가 받는 형태로 정리한다."""
    payload.pop("temperature", None)
    payload.pop("top_p", None)

    raw_messages = payload.get("messages")
    if isinstance(raw_messages, list):
        cleaned: list[dict[str, object]] = []
        for raw_message in raw_messages:
            if not isinstance(raw_message, dict):
                continue
            role = raw_message.get("role")
            if role == "system":
                role = "user"
            if role not in {"user", "assistant"}:
                continue
            blocks = _content_blocks(raw_message.get("content"))
            if not blocks:
                continue
            if cleaned and cleaned[-1]["role"] == role:
                previous = cleaned[-1]["content"]
                if isinstance(previous, list):
                    previous.extend(blocks)
            else:
                cleaned.append({"role": role, "content": blocks})

        while cleaned and cleaned[0]["role"] != "user":
            cleaned.pop(0)
        trimmed_prefill = False
        while cleaned and cleaned[-1]["role"] != "user":
            cleaned.pop()
            trimmed_prefill = True
        if trimmed_prefill:
            _count_trimmed()
        if DOCUMENT_NOTE:
            noted = sum(_note_documents(m["content"]) for m in cleaned
                        if m["role"] == "user" and isinstance(m["content"], list))
            if noted:
                _count_documents_noted(noted)
        stream_cap = output_cap(unstream=False)
        if TRUNCATION_NOTE and stream_cap:
            warned = sum(_note_truncated_calls(m["content"], stream_cap) for m in cleaned
                         if m["role"] == "user" and isinstance(m["content"], list))
            if warned:
                _count_truncation_notes(warned)
        # 첫 user 턴 앞에는 assistant 턴이 없다(위에서 뗐다) — 그 턴의 tool_result 는 다 짝이 없다
        if cleaned and isinstance(cleaned[0]["content"], list):
            orphaned = _unpair_orphan_results(cleaned[0]["content"])
            if orphaned:
                _count_orphan_results(orphaned)
        if HOIST_TOOL_IMAGES:
            moved = [_hoist_tool_images(m["content"]) if m["role"] == "user" and isinstance(m["content"], list) else 0
                     for m in cleaned]
            if any(moved):
                _count_hoisted(sum(moved))
            if moved and moved[-1]:
                _count_hoist_cache_mark(_mark_hoisted_run(payload, cleaned, moved[-1]))
        payload["messages"] = cleaned

    return payload


def normalize_anthropic_auth(headers: dict[str, str]) -> dict[str, str]:
    """``x-api-key`` 만 온 Anthropic 호환 요청에 같은 키를 ``Authorization: Bearer`` 로 덧붙인다 —
    게이트웨이는 Bearer 만 본다.

    ⚠ Authorization 이 이미 있으면 x-api-key 는 뗀다 — Claude Code 는 사용자 환경의 개인
    ANTHROPIC_API_KEY 를 함께 실어, 두면 개인 키가 평문 HTTP 로 사내 게이트웨이에 간다.
    """
    if any(name.lower() == "authorization" for name in headers):
        if any(name.lower() == "x-api-key" for name in headers):
            return {name: value for name, value in headers.items() if name.lower() != "x-api-key"}
        return headers

    key = None
    for name, value in headers.items():
        if name.lower() == "x-api-key" and value.strip():
            key = value.strip()
            break
    if not key:
        return headers

    headers = dict(headers)
    headers["Authorization"] = f"Bearer {key}"
    return headers


def anthropic_message_events(message: object, *, allow_tools: bool = True) -> list[bytes]:
    """완결된 message 를 SSE 이벤트로 바꾼다 — 이벤트를 내보내기 전에 블록을 전부 검증한다.

    입력 JSON(큰 유니코드 문자열 포함)은 input_json_delta 로 싣는다 — SDK 가 버리는 빈 tool_use 시작 칸에는
    안 싣는다. 모르는 블록 종류는 모델 출력을 조용히 잃지 않고 드러내 실패한다. ``allow_tools=False``(압축)면 도구
    호출 블록이 오는 대로 실패한다.
    """
    if not isinstance(message, dict) or message.get("type") != "message":
        raise ValueError("Expected an Anthropic message")
    if (not isinstance(message.get("content"), list) or not message.get("id")
            or not message.get("model") or message.get("role") != "assistant"
            or not message.get("stop_reason") or not isinstance(message.get("usage"), dict)):
        raise ValueError("Incomplete Anthropic message metadata")
    events: list[bytes] = []

    def emit(kind: str, **fields: object) -> None:
        events.append(b"event: " + kind.encode("ascii") + b"\ndata: "
                      + _json_bytes({"type": kind, **fields}) + b"\n\n")

    start = dict(message, content=[], stop_reason=None, stop_sequence=None)
    start["usage"] = dict(message["usage"], output_tokens=0)
    emit("message_start", message=start)
    for index, block in enumerate(message["content"]):
        if not isinstance(block, dict):
            raise ValueError("Invalid content block")
        kind = block.get("type")
        initial = dict(block)
        deltas: list[tuple[str, str, str]] = []
        if kind == "text":
            if not isinstance(block.get("text"), str):
                raise ValueError("Invalid text block")
            initial["text"] = ""
            deltas.append(("text_delta", "text", block["text"]))
        elif kind in {"tool_use", "server_tool_use"}:
            if not allow_tools:
                raise ValueError("Compaction must not execute tools")
            if not block.get("id") or not block.get("name") or not isinstance(block.get("input"), dict):
                raise ValueError("Invalid tool input")
            initial["input"] = {}
            deltas.append(("input_json_delta", "partial_json", json.dumps(block["input"], ensure_ascii=False)))
        elif kind == "thinking":
            if not isinstance(block.get("thinking"), str) or not isinstance(block.get("signature"), str):
                raise ValueError("Invalid thinking block")
            initial.update(thinking="", signature="")
            deltas.extend([("thinking_delta", "thinking", block["thinking"]),
                           ("signature_delta", "signature", block["signature"])])
        elif kind == "redacted_thinking":
            if not isinstance(block.get("data"), str):
                raise ValueError("Invalid redacted thinking block")
        elif kind == "web_search_tool_result":
            # 서버 검색 결과 — 실제 API 처럼 시작 칸에 통째로 싣는다(조각 없음).
            #   목록이면 결과, 객체면 검색 오류다(CLI 가 둘을 가른다).
            if not block.get("tool_use_id") or not isinstance(block.get("content"), (list, dict)):
                raise ValueError("Invalid web search result block")
        else:
            raise ValueError("Unsupported Anthropic content block")
        emit("content_block_start", index=index, content_block=initial)
        for delta_kind, field, value in deltas:
            for offset in range(0, len(value), 4096):
                emit("content_block_delta", index=index,
                     delta={"type": delta_kind, field: value[offset:offset + 4096]})
        emit("content_block_stop", index=index)
    emit("message_delta", delta={"stop_reason": message["stop_reason"],
                                 "stop_sequence": message.get("stop_sequence")}, usage=message["usage"])
    emit("message_stop")
    return events


# ── 웹서치 메움 — 알아보기 · 바꾸기 · 짓기. 프록시 칸은 `_forward_request` 의 `web_search` 갈래 ──
def web_search_tool(payload: dict) -> dict | None:
    """서버 웹서치 도구 선언(`web_search_*`)을 든 요청이면 그 선언을, 아니면 None."""
    tools = payload.get("tools")
    if not isinstance(tools, list):
        return None
    return next((tool for tool in tools if isinstance(tool, dict)
                 and str(tool.get("type", "")).startswith("web_search_")), None)


def web_search_query(payload: dict) -> str | None:
    """CLI 웹서치 하위 요청의 질의 — **마지막 user 메시지**에서 CLI 머리로 시작하는 글 조각의 나머지. 없으면 None.

    머리가 있는 조각만 메운다 — 웹서치 도구를 선언만 한 여러 턴 대화(SDK · 다른 도구)를 질의로 읽으면 답 대신 검색 결과만
    돌아가고, 머리 앞의 다른 조각(system-reminder 등)이 질의에 섞인다. None 이면 원래 길로 보낸다.
    """
    messages = payload.get("messages") or []
    if not isinstance(messages, list) or not messages:
        return None
    for text in _user_texts(messages[-1]):
        if isinstance(text, str) and text.lstrip().startswith(_WEB_SEARCH_PROMPT_HEAD):
            query = text.lstrip()[len(_WEB_SEARCH_PROMPT_HEAD):].strip()
            return query or None
    return None


def _bare_domain(value: str) -> str:
    """`https://www.python.org/blog` · `Python.org:443` 같은 꼴을 `python.org` 로 — 견주기 전에 맞춘다."""
    site = value.strip().lower()
    if "://" in site:
        site = site.split("://", 1)[1]
    site = site.split("/", 1)[0].split("?", 1)[0].split("#", 1)[0]
    site = site.rsplit("@", 1)[-1].split(":", 1)[0].strip(".")
    return site[4:] if site.startswith("www.") else site


def _domain_list(tool: dict, key: str) -> list[str]:
    values = tool.get(key)
    if not isinstance(values, list):
        return []
    return [d for d in (_bare_domain(v) for v in values if isinstance(v, str)) if d]


def web_search_gemini_payload(query: str, tool: dict) -> dict:
    """제미나이 grounding 요청. 도메인 제한은 검색 도구에 칸이 없어 말로 싣고, 돌아온 출처를 다시 거른다."""
    lines = [f"Search the web for: {query}",
             "Report what the search results say — key facts, names, dates, versions and numbers — "
             "in the language of the query. Do not answer from memory."]
    allowed, blocked = _domain_list(tool, "allowed_domains"), _domain_list(tool, "blocked_domains")
    if allowed:
        lines.append("Use only sources from these sites: " + ", ".join(allowed))
    if blocked:
        lines.append("Do not use sources from these sites: " + ", ".join(blocked))
    return {"contents": [{"role": "user", "parts": [{"text": "\n".join(lines)}]}],
            "tools": [{"googleSearch": {}}]}


def web_search_headers(headers: dict[str, str]) -> dict[str, str]:
    """Anthropic 요청 머리를 제미나이 경로 꼴로 — 회사 키 하나가 두 경로에 다 선다.

    `Authorization: Bearer` 는 그대로 두고 같은 키를 `x-goog-api-key` 로도 싣는다 — 게이트웨이의 Gemini 길이 받는
    인증 머리 둘이다(`../Gemini-Posco.setting.md` 인증 절). Anthropic 전용 머리와 본문 길이는 뺀다 — 본문이 바뀐다.
    """
    out = {name: value for name, value in headers.items()
           if not name.lower().startswith("anthropic-") and name.lower() not in {"content-type", "x-api-key"}}
    out["Content-Type"] = "application/json; charset=utf-8"
    bearer = next((value for name, value in headers.items() if name.lower() == "authorization"), "")
    if bearer.lower().startswith("bearer ") and bearer[7:].strip():
        out["x-goog-api-key"] = bearer[7:].strip()
    return out


def _source_ok(site: str, allowed: list[str], blocked: list[str]) -> bool:
    """grounding 출처 거르기. `site` 는 제미나이가 준 출처 도메인이나 제목(대개 등록 도메인 `python.org`)이다 — 출처
    주소는 구글 경유 주소라 호스트로는 못 가린다. 도메인을 모르면(빈 값) 허용 목록이 있을 때 걷고, 차단 목록만 있으면 둔다.

    허용 `docs.python.org` 에 제목 `python.org` 도 들인다 — 제미나이가 하위 도메인을 떼고 주므로 가릴 수 없고, 다
    걷으면 결과가 늘 빈다. 차단은 그렇게 넓히지 않는다(그 도메인과 그 아래만).
    """
    site = _bare_domain(site) if site else ""
    if not site:
        return not allowed

    def under(domain: str) -> bool:
        return site == domain or site.endswith("." + domain)

    if allowed and not any(under(d) or d.endswith("." + site) for d in allowed):
        return False
    return not any(under(d) for d in blocked)


def _web_search_message(query: str, model: str, result: list | dict, text: str, usage: dict) -> dict:
    tool_id = f"srvtoolu_pgpt_{time.monotonic_ns():x}"
    content: list[dict] = [
        {"type": "server_tool_use", "id": tool_id, "name": "web_search", "input": {"query": query}},
        {"type": "web_search_tool_result", "tool_use_id": tool_id, "content": result},
    ]
    if text.strip():
        content.append({"type": "text", "text": text})
    return {"id": f"msg_pgpt_{time.monotonic_ns():x}", "type": "message", "role": "assistant", "model": model,
            "content": content, "stop_reason": "end_turn", "stop_sequence": None, "usage": usage}


def gemini_grounding_to_anthropic(raw: bytes, query: str, model: str, tool: dict) -> dict:
    """제미나이 grounding 답을 CLI 가 읽는 세 칸으로 — 출처는 `groundingChunks`, 본문은 생각 아닌 글 조각.

    출처 주소는 제미나이가 준 구글 경유 주소 그대로 싣고, 도메인 거르기는 제미나이가 준 도메인 · 제목으로 한다.
    """
    data = json.loads(raw)
    if not isinstance(data, dict):
        raise ValueError("Expected a Gemini response object")
    candidates = data.get("candidates") or [{}]
    candidate = candidates[0] if isinstance(candidates[0], dict) else {}
    parts = (candidate.get("content") or {}).get("parts") or []
    text = "".join(part.get("text", "") for part in parts
                   if isinstance(part, dict) and not part.get("thought") and isinstance(part.get("text"), str))
    meta = candidate.get("groundingMetadata") or {}
    allowed, blocked = _domain_list(tool, "allowed_domains"), _domain_list(tool, "blocked_domains")
    sources: list[tuple[str, str, str]] = []  # (주소, 제목, 제미나이가 준 도메인)
    for chunk in meta.get("groundingChunks") or []:
        web = chunk.get("web") if isinstance(chunk, dict) else None
        url = web.get("uri") if isinstance(web, dict) else None
        if not isinstance(url, str) or not url:
            continue
        title = web.get("title") if isinstance(web.get("title"), str) else ""
        domain = web.get("domain") if isinstance(web.get("domain"), str) else ""
        sources.append((url, title.strip(), domain.strip()))
    results: list[dict] = []
    seen: set[str] = set()
    for url, title, domain in sources:
        if url in seen:
            continue
        site = domain or title  # 제미나이가 준 도메인 → 제목(대개 도메인) 차례로 본다
        if not _source_ok(site, allowed, blocked):
            continue
        seen.add(url)
        results.append({"type": "web_search_result", "title": title or _bare_domain(site) or url, "url": url,
                        "encrypted_content": "", "page_age": None})
    usage_meta = data.get("usageMetadata") or {}
    searches = meta.get("webSearchQueries") if isinstance(meta.get("webSearchQueries"), list) else []
    usage = {"input_tokens": int(usage_meta.get("promptTokenCount") or 0),
             "output_tokens": int(usage_meta.get("candidatesTokenCount") or 0),
             "server_tool_use": {"web_search_requests": max(1, len(searches))}}
    return _web_search_message(query, model, results, text, usage)


def codex_web_search(payload: dict, path: str) -> dict[str, object] | None:
    """Codex 의 독립 ``alpha/search`` 명령을 Responses 웹 검색 요청으로 옮긴다 — 그 경로가 아니면 None.

    Codex 0.162 는 search · open · find 를 공급자 기준 이 엔드포인트로 보낸다. P-GPT 에는 이 엔드포인트가
    없지만, 같은 게이트웨이가 ``/v1/responses`` 에 ``web_search`` 를 선언하면 search 와
    ``open_page`` 를 수행한다.
    """
    if not path.rstrip("/").endswith("/v1/alpha/search"):
        return None
    commands = payload.get("commands")
    if not isinstance(commands, dict):
        commands = {}
    lines = ["Carry out these web operations. Use current web results and include source URLs."]
    labels = {
        "search_query": "Search",
        "image_query": "Image search",
        "open": "Open",
        "click": "Click",
        "find": "Find",
        "screenshot": "Screenshot",
        "finance": "Finance",
        "weather": "Weather",
        "sports": "Sports",
        "time": "Time",
    }
    for key, label in labels.items():
        values = commands.get(key)
        if isinstance(values, list) and values:
            lines.append(f"{label}: " + json.dumps(values, ensure_ascii=False, separators=(",", ":")))
    if len(lines) == 1:
        # 드문 꼴 · 빈 명령에는 최근 대화를 맥락으로 싣는다.
        lines.append("Context: " + json.dumps(payload.get("input") or "", ensure_ascii=False)[:12000])
    return {
        "query": "\n".join(lines),
        "model": str(payload.get("model") or "codex"),
        "stream": False,
        "response": "codex",
        "upstream": "responses",
    }


def codex_responses_web_search_payload(search: dict[str, object]) -> dict:
    """Codex 웹 작업에 쓰는 게이트웨이 Responses 요청을 짓는다."""
    return {
        "model": str(search["model"]),
        "input": str(search["query"]),
        "tools": [{"type": "web_search"}],
    }


def codex_web_search_error(code: str = "unavailable") -> dict:
    """검색이 졌다는 것을 드러내며 Codex 턴은 살린다 — 결과가 빈 SearchResponse."""
    return {"encrypted_output": None, "output": f"Web search error: {code}", "results": []}


def responses_web_search_to_codex(raw: bytes) -> dict:
    """게이트웨이 Responses 답(open_page 인용 포함)을 Codex 의 SearchResponse 로 바꾼다."""
    response = json.loads(raw)
    output = response.get("output")
    if not isinstance(output, list):
        raise ValueError("Responses answer has no output list")
    texts: list[str] = []
    sources: list[dict[str, str]] = []
    seen: set[str] = set()
    for item in output:
        if not isinstance(item, dict) or item.get("type") != "message":
            continue
        content = item.get("content")
        if not isinstance(content, list):
            continue
        for part in content:
            if not isinstance(part, dict) or part.get("type") != "output_text":
                continue
            text = part.get("text")
            if isinstance(text, str) and text.strip():
                texts.append(text.strip())
            annotations = part.get("annotations")
            if not isinstance(annotations, list):
                continue
            for annotation in annotations:
                if not isinstance(annotation, dict):
                    continue
                url = annotation.get("url")
                if not isinstance(url, str) or not url or url in seen:
                    continue
                seen.add(url)
                title = annotation.get("title")
                sources.append({"url": url, "title": title if isinstance(title, str) and title else url})
    results = [
        {"type": "text_result", "ref_id": f"turn0search{index}", **source}
        for index, source in enumerate(sources)
    ]
    text = "\n\n".join(texts).strip()
    if results:
        links = "\n".join(f"[{item['ref_id']}] {item['title']} — {item['url']}" for item in results)
        text = (text + "\n\nSources:\n" + links).strip()
    return {"encrypted_output": None, "output": text or "No web results found.", "results": results}


def web_search_error_code(status: int) -> str:
    """상류 상태 코드 → 서버 도구 검색 오류 코드(CLI 가 「Web search error: <code>」로 읽는다)."""
    if status == 429:
        return "too_many_requests"
    if status in {400, 413, 422}:
        return "invalid_input"
    return "unavailable"


def web_search_error_message(query: str, model: str, code: str = "unavailable") -> dict:
    """메우기가 졌을 때 — 서버 도구의 검색 오류 칸으로 돌려준다. CLI 는 「Web search error: <code>」로 읽는다."""
    return _web_search_message(query, model, {"type": "web_search_tool_result_error", "error_code": code}, "",
                               {"input_tokens": 0, "output_tokens": 0})


class ProxyHandler(BaseHTTPRequestHandler):
    _model_substituted = ""
    # (보낸 이름, 돌려줄 하이픈 이름) — 응답의 model 칸을 Claude Code 가 읽는 꼴로 바꿀 때 쓴다(echo_requested_model)
    _model_echo: tuple[str, str] | None = None

    def end_headers(self) -> None:  # noqa: D102
        # 바꿔 보낸 요청의 200 을 「요청한 모델이 된다」로 읽지 않게 머리글로 밝힌다
        if self._model_substituted:
            self.send_header("x-pgpt-model-substituted", self._model_substituted)
        super().end_headers()

    protocol_version = "HTTP/1.1"
    _chunked_out = False
    _gw_request_id = ""
    _started = 0.0
    _upstream_started = 0.0
    _request_context = ""
    _keepalives_sent = 0
    _stream_outcome = "complete"
    _session_id = ""
    _message_id = ""
    _stop_reason = ""
    _tool_names: tuple[str, ...] = ()
    _error_copy: bytearray | None = None
    _error_copy_truncated = False

    def _client_disconnected(self) -> bool:
        """요청 · 이어 온 바이트를 소비하지 않고, 소켓 시한도 안 바꾸고 들여다본다."""
        try:
            readable, _, _ = select.select([self.connection], [], [], 0)
            return bool(readable) and self.connection.recv(1, socket.MSG_PEEK) == b""
        except (OSError, ValueError):
            return True

    def _gw(self) -> str:
        """로그 꼬리: 게이트웨이 요청 번호가 있으면 ` gw=<id>`."""
        return f" gw={self._gw_request_id}" if self._gw_request_id else ""

    def log_message(self, _format: str, *_args: object) -> None:
        return

    def _send_json(self, status: int, payload: dict[str, object], *, keep_alive: bool = True,
                   retry_after: int | None = None) -> None:
        data = _json_bytes(payload)
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Connection", "keep-alive" if keep_alive else "close")
        if retry_after is not None:
            self.send_header("Retry-After", str(retry_after))
        self.end_headers()
        self.wfile.write(data)
        self.close_connection = not keep_alive

    def _read_body(self) -> bytes | None:
        """요청 본문을 ``Content-Length`` 만큼 읽는다.

        이 문을 지나는 클라이언트 둘은 큰 본문도 ``Content-Length`` 로 올린다(회사 실측 #226 ⑨ — Codex, 사외 실측 — Claude Code
        2.1.314). ``Transfer-Encoding`` 이 붙은 요청은 본문을 읽지 않고 411 로 돌린다(RFC 9110 §15.5.12) — 그대로 두면
        본문이 길이 0 으로 읽혀 빈 요청이 상류로 간다.
        """
        if self.headers.get("Transfer-Encoding") is not None:
            raise _BadRequestBody("Transfer-Encoding 본문은 받지 않습니다 — Content-Length 로 보내 주세요", status=411)
        # 길이가 숫자가 아니거나 덜 받은 본문은 상류로 보내지 않고 400 으로 돌려준다
        try:
            length = int(self.headers.get("Content-Length", "0") or "0")
        except ValueError:
            raise _BadRequestBody("Content-Length 가 숫자가 아닙니다") from None
        if length < 0:
            raise _BadRequestBody("Content-Length 가 음수입니다")
        if not length:
            return None
        data = self.rfile.read(length)
        if len(data) < length:
            raise _BadRequestBody(f"본문이 덜 왔습니다({len(data)}/{length} 바이트)")
        return data

    def _exchange_upstream(self, conn: http.client.HTTPConnection, method: str, path: str,
                           body: bytes | None, headers: dict[str, str],
                           head_deadline: float | None = None) -> http.client.HTTPResponse:
        """응답 머리를 기다리며 클라이언트 취소와 머리 기다림 한도를 알아챈다 — 긴 생각 턴도 같다.

        이 도우미가 request/getresponse 를 쥐고, 연결 정리는 부르는 쪽 몫이다. 취소되거나 ``head_deadline``(monotonic 시각)을
        넘기면 늦게 온 응답은 닫는다 — 소켓을 살려 두거나 풀에 들지 않게. 넘기면 ``_HeadTimeout`` 을 올린다.
        HTTP 상태 · 머리는 안 건드리고, 미리 SSE 200 을 보내지 않는다.
        """
        done = threading.Event()
        lock = threading.Lock()
        abandoned = False
        results: list[http.client.HTTPResponse | Exception] = []

        def exchange() -> None:
            result: http.client.HTTPResponse | Exception
            try:
                try:
                    conn.request(method, path, body=body, headers=headers)
                except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError) as upload_error:
                    # 올리는 도중에 받은 413 같은 이른 거절은 그대로 지킨다.
                    try:
                        result = conn.getresponse()
                    except (http.client.HTTPException, OSError):
                        raise upload_error from None
                else:
                    result = conn.getresponse()
            except Exception as error:
                result = error
            with lock:
                if abandoned:
                    if isinstance(result, http.client.HTTPResponse):
                        result.close()
                else:
                    results.append(result)
            done.set()

        def abandon() -> None:
            nonlocal abandoned
            with lock:
                abandoned = True
                for result in results:
                    if isinstance(result, http.client.HTTPResponse):
                        result.close()

        threading.Thread(target=exchange, daemon=True).start()
        while not done.wait(CLIENT_POLL_SEC):
            if self._client_disconnected():
                abandon()
                raise _ClientDisconnected()
            if head_deadline is not None and time.monotonic() >= head_deadline:
                abandon()
                raise _HeadTimeout()
        result = results[0]
        if isinstance(result, Exception):
            raise result
        return result

    def _send_web_search(self, web_search: dict, message: dict) -> None:
        """메운 웹서치 답(또는 검색 오류 칸)을 CLI 가 보낸 꼴(SSE · JSON) 그대로 200 으로 보낸다."""
        if web_search["stream"]:
            data = b"".join(anthropic_message_events(message))
            content_type = "text/event-stream; charset=utf-8"
        else:
            data = _json_bytes(message)
            content_type = "application/json; charset=utf-8"
        self.send_response(200)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Connection", "close")
        self.end_headers()
        self.wfile.write(data)

    def _write_upstream(
        self,
        method: str,
        path: str,
        body: bytes | None,
        headers: dict[str, str],
        timeout: float | None = None,
        head_wait: float | None = None,
    ) -> tuple[http.client.HTTPResponse, http.client.HTTPConnection]:
        """새 연결로 게이트웨이에 POST · GET 한다. ``timeout`` 은 이 요청의 응답 시한(초) · ``head_wait`` 는 응답 머리를
        기다리는 한도(초)다 — 준 연결은 부른 쪽이 다 읽은 뒤 닫는다(``_UPSTREAM.close``). 실패하면 닫고 다시 보내지
        않는다 — 게이트웨이가 이미 요청을 처리 중일 수 있어 다시 보내면 생성이 두 번 돈다(비용 두 배).
        """
        upstream_headers = {
            key: value
            for key, value in headers.items()
            if key.lower() not in HOP_BY_HOP and key.lower() not in {"host", "content-length"}
        }
        if body is not None:
            upstream_headers["Content-Length"] = str(len(body))
        elif method.upper() in {"POST", "PUT", "PATCH"}:
            upstream_headers["Content-Length"] = "0"

        if self._client_disconnected():
            raise _ClientDisconnected()
        conn = _UPSTREAM.open()
        if timeout is not None and conn.sock is not None:
            conn.sock.settimeout(timeout)
        head_deadline = time.monotonic() + head_wait if head_wait else None
        try:
            return self._exchange_upstream(conn, method, path, body, upstream_headers, head_deadline), conn
        except (_ClientDisconnected, _HeadTimeout, http.client.HTTPException, OSError, TimeoutError):
            _UPSTREAM.close(conn)
            raise

    def _write_classifier_upstream(self, path: str, body: bytes | None,
                                   headers: dict[str, str]) -> tuple[http.client.HTTPResponse, http.client.HTTPConnection]:
        """분류기 요청을 ``CLASSIFIER_HEAD_WAIT_SEC`` 의 머리 한도로 보내고, 머리가 안 오면 ``CLASSIFIER_HEAD_RETRIES`` 번까지 새 연결로
        다시 보낸다. 다 머리 없이 끝나면 ``_HeadTimeout`` — 부르는 쪽이 머리 절단의 500 으로 답한다. 그 밖의 실패는 그대로 올린다."""
        for attempt in range(CLASSIFIER_HEAD_RETRIES + 1):
            try:
                return self._write_upstream(self.command, path, body, headers, head_wait=CLASSIFIER_HEAD_WAIT_SEC)
            except _HeadTimeout:
                waited = time.monotonic() - self._upstream_started
                log(f"classifier head wait {self.command} {path} attempt={attempt + 1}/{CLASSIFIER_HEAD_RETRIES + 1} "
                    f"no response header in {CLASSIFIER_HEAD_WAIT_SEC:g}s (since start {waited:.1f}s) {self._request_context}")
                if attempt == CLASSIFIER_HEAD_RETRIES:
                    raise
                _count_classifier_head_retry()
        raise _HeadTimeout()  # 닿지 않는다 — 횟수가 음수일 때만

    def _write_classifier_checked(self, path: str, body: bytes | None,
                                  headers: dict[str, str]) -> tuple[http.client.HTTPResponse | _BufferedResponse, http.client.HTTPConnection]:
        """분류기 요청을 보내고, 200 답에 판정 꼴이 없으면 ``CLASSIFIER_EMPTY_RETRIES`` 번까지 새 연결로 다시 보낸다.

        200 이 아니거나 판정 꼴이 있거나 다시 보낼 몫이 없으면 읽어 둔 본문을 그대로 돌려 준다 — 판정 못 한 답도 고쳐 쓰지 않는다.
        머리 무응답은 ``_write_classifier_upstream`` 이 맡고 이 걸음은 그 위에서 돈다.
        """
        retries = max(CLASSIFIER_EMPTY_RETRIES, 0)
        for attempt in range(retries + 1):
            response, conn = self._write_classifier_upstream(path, body, headers)
            if response.status != 200 or (retries == 0 and not self._think_aliased):
                return response, conn
            try:
                raw = response.read(MAX_UNSTREAM_BYTES + 1)
            except (OSError, http.client.HTTPException):
                _UPSTREAM.close(conn)
                if attempt == retries:
                    raise
                continue
            if self._think_aliased and len(raw) <= MAX_UNSTREAM_BYTES:
                raw = restore_classifier_think_tag(raw)
            if len(raw) > MAX_UNSTREAM_BYTES or not classifier_verdictless(raw) or attempt == retries:
                return _BufferedResponse(response, raw), conn
            kept = (keep_classifier_miss(body, raw, response.getheader(GATEWAY_REQUEST_ID_HEADER) or "x")
                    if CLASSIFIER_MISS_KEEP > 0 else "off")
            log(f"classifier answer without verdict {self._request_context} {classifier_answer_tail(raw)} "
                f"output_tokens={_json_output_tokens(raw)} kept={kept} "
                f"attempt={attempt + 1}/{CLASSIFIER_EMPTY_RETRIES + 1} gw={response.getheader(GATEWAY_REQUEST_ID_HEADER) or '-'}")
            _count_classifier_empty_retry()
            _UPSTREAM.close(conn)
        raise _HeadTimeout()  # 닿지 않는다 — 횟수가 음수일 때만

    def _emit(self, data: bytes) -> None:
        if not data:
            return
        if self._chunked_out:
            self.wfile.write(f"{len(data):X}\r\n".encode("ascii") + data + b"\r\n")
        else:
            self.wfile.write(data)
        self.wfile.flush()

    def _read_chunks(self, response: object, interval: float, can_keepalive: Callable[[], bool] | None = None):
        """상류 본문을 조각으로 내놓는다. 상류 실패는 ``_UpstreamReadError`` 로 올라온다.

        ``interval > 0`` 이면 도우미 스레드가 소켓을 읽고, ``interval`` 초 동안 아무것도 안 오면 클라이언트에 SSE
        주석을 보낸다 — 게이트웨이는 생각 조각을 안 흘려, 그대로 두면 클라이언트의 바이트 유휴 워치독이 끊는다.
        """
        if interval <= 0:
            while True:
                try:
                    chunk = response.read1(65536)  # type: ignore[attr-defined]
                except (OSError, http.client.HTTPException) as error:
                    # IncompleteRead 는 OSError 가 아니다 — 함께 잡아 잘린 응답을 기록한다
                    raise _UpstreamReadError(error) from error
                if not chunk:
                    return
                yield chunk

        items: queue.Queue = queue.Queue()

        def reader() -> None:
            try:
                while True:
                    chunk = response.read1(65536)  # type: ignore[attr-defined]
                    if not chunk:
                        break
                    items.put(chunk)
                items.put(None)
            except BaseException as error:  # noqa: BLE001 — 사유째 넘긴다
                items.put(error)

        threading.Thread(target=reader, daemon=True).start()
        while True:
            try:
                item = items.get(timeout=interval)
            except queue.Empty:
                if can_keepalive is not None and not can_keepalive():
                    if self._client_disconnected():
                        raise ConnectionAbortedError("client disconnected during partial SSE event") from None
                    continue
                self._emit(_KEEPALIVE_LINE)
                _count_keepalive()
                self._keepalives_sent += 1
                continue
            if item is None:
                return
            if isinstance(item, BaseException):
                raise _UpstreamReadError(item) from item
            yield item

    def _relay_stream(
        self,
        response: http.client.HTTPResponse,
        *,
        sse: bool = False,
        keepalive_interval: float = 0.0,
        protocol: str = "",
    ) -> bool:
        """상류 본문을 클라이언트로 옮긴다. 끝까지 받았으면 True.

        끝까지 받았을 때만 chunked 끝 표시를 쓴다. 업스트림이 도중에 끊기면 끝 표시 없이 연결을 닫아 클라이언트가 잘린 응답임을 알게
        한다 — Connection: close 로만 끝내면 정상 종료와 안 갈린다. ``sse``(Anthropic · OpenAI 스트림)면
        게이트웨이의 ``error`` 프레임을 세고 기록한다 — 180초 시한의 자국이다. Claude 스트림(``protocol="anthropic"``)은
        사용량 이벤트에 수명별 캐시 쓰기 묶음을 채운다(``CacheTtlFiller``) — 그 밖의 바이트는 그대로다.
        """
        observer = SseObserver(protocol) if sse else None
        # 그대로 중계하는 Claude 비스트리밍 응답(클라이언트가 청한 판 — 「Retrying without streaming」)은 드물고 작다 —
        # stop_reason 을 읽으려고 한도 있는 사본을 둔다.
        claude_messages = getattr(self, "_claude_messages", False)
        compact_copy = bytearray() if (claude_messages and not sse) else None
        # 오류 응답은 바이트를 그대로 넘기며 앞부분만 곁에 뜬다 — 부르는 쪽이 ``_error_copy`` 로 오류 칸을 짓는다
        error_copy = bytearray() if getattr(response, "status", 200) >= 400 else None
        self._error_copy = error_copy
        self._error_copy_truncated = False
        keepalives_before = self._keepalives_sent
        self._stream_outcome = "complete"
        echo = self._model_echo
        filler = (CacheTtlFiller(session_input_estimate(self._session_id))
                  if (FILL_CACHE_TTL and protocol == "anthropic") else None)

        def send(data: bytes) -> None:
            nonlocal echo
            if echo is not None:
                data, echoed = echo_requested_model(data, *echo)
                if echoed:
                    echo = None
            self._emit(data)

        def release_held() -> None:
            # 쥐고 있던 끝나지 않은 이벤트를 받은 그대로 내놓는다 — 잘린 응답도 받은 데까지는 클라이언트에 간다
            if filler is not None:
                send(filler.flush())
                if filler.filled:
                    _count_cache_ttl_filled()

        def incomplete(reason: str) -> bool:
            self._stream_outcome = "stream_incomplete" if sse else "incomplete"
            if sse:
                _count_stream_incomplete()
            log(f"upstream incomplete: {reason} {self._request_context}{self._gw()}")
            return False

        try:
            for chunk in self._read_chunks(response, keepalive_interval,
                                           (lambda: observer.can_keepalive) if observer is not None else None):
                if observer is not None:
                    observer.feed(chunk)
                    if observer.error is not None and self._stream_outcome != "stream_error":
                        self._stream_outcome = "stream_error"
                        _count_stream_error()
                        elapsed = time.monotonic() - self._upstream_started if self._upstream_started else 0.0
                        log(f"stream error after {elapsed:.1f}s: {observer.error} {self._request_context}{self._gw()}")
                if error_copy is not None:
                    room = ERROR_BODY_LOG_BYTES - len(error_copy)
                    error_copy.extend(chunk[:max(room, 0)])
                    self._error_copy_truncated = self._error_copy_truncated or len(chunk) > room
                if compact_copy is not None:
                    if len(compact_copy) + len(chunk) <= MAX_UNSTREAM_BYTES:
                        compact_copy.extend(chunk)
                    else:
                        compact_copy = None
                send(filler.feed(chunk) if filler is not None else chunk)
            release_held()
            if observer is not None and protocol == "anthropic":
                remember_session_input(self._session_id, observer.usage)
                self._message_id = observer.message_id
                self._stop_reason = observer.stop_reason
                self._tool_names = tuple(observer.tool_names)
            # 길이를 선언한 응답이 모자라게 끝나면 read1() 은 예외 없이 빈 바이트를 돌려준다 — 남은 길이로 가린다
            remaining = getattr(response, "length", None)
            if remaining:
                return incomplete(f"ended {remaining} bytes early")
            if observer is not None and protocol and not observer.terminal and observer.error is None:
                if observer.limited:
                    self._stream_outcome = "stream_unverified"
                    _count_stream_unverified()
                    log(f"stream terminal unverified: event exceeded inspection limit {self._request_context}{self._gw()}")
                else:
                    # 성공한 chunked 끝 표시를 내지 않고, 모델 이벤트도 지어내지 않는다.
                    return incomplete(f"missing {protocol} terminal event")
            if self._chunked_out:
                self.wfile.write(b"0\r\n\r\n")
                self.wfile.flush()
            if claude_messages:
                stop_reason = observer.stop_reason if observer is not None else _json_stop_reason(compact_copy)
                if stop_reason == "max_tokens":
                    _count_max_tokens_hit(getattr(self, "_compact_request", False))
                    log(f"reached max_tokens {self._request_context}{self._gw()}")
                if observer is None:
                    # 그대로 중계한 비스트리밍 응답(자동 모드 분류기 등)은 stream 줄이 없다 — 사용량은 그 요청의 complete 줄에 실린다
                    self._request_context += f" stop_reason={stop_reason or 'unknown'} {usage_text(_json_usage(compact_copy))}"
                    if getattr(self, "_classifier", False):
                        log(f"classifier answer {self._request_context} {classifier_answer_tail(compact_copy)} "
                            f"output_tokens={_json_output_tokens(compact_copy)}{self._gw()}")
            sent = self._keepalives_sent - keepalives_before
            if sent:
                log(f"keepalive x{sent} (upstream silent > {keepalive_interval:g}s){self._gw()}")
            return True
        except _UpstreamReadError as error:
            try:
                release_held()
            except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError):
                pass
            return incomplete(f"read aborted: {error.__cause__!r}")
        except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError):
            # 클라이언트가 갔다(취소 · 시간 초과)
            self._stream_outcome = "client_cancelled"
            _count_client_cancelled()
            return False
        finally:
            if observer is not None and protocol:
                log(f"stream {observer.diagnostics(self._upstream_started)} "
                    f"keepalives={self._keepalives_sent - keepalives_before} "
                    f"{self._request_context}{self._gw()}")

    def _forward(self) -> None:
        global _ACTIVE_REQUESTS
        tracked = urlsplit(self.path).path not in ("/health", RUNNER_WAIT_PATH)
        if tracked:
            with _STATS_LOCK:
                _ACTIVE_REQUESTS += 1
        try:
            self._forward_request()
        finally:
            if tracked:
                with _STATS_LOCK:
                    _ACTIVE_REQUESTS -= 1

    def _forward_request(self) -> None:
        started = time.monotonic()
        self._started = started
        self._upstream_started = 0.0
        self._request_context = f"id={time.monotonic_ns():x}"
        self._model_substituted = ""
        self._model_echo = None
        self._compact_request = False
        self._claude_messages = False
        self._classifier = False
        self._think_aliased = False
        self._session_id = ""
        self._message_id = ""
        self._stop_reason = ""
        self._tool_names = ()
        self._keepalives_sent = 0
        self._stream_outcome = "complete"
        self._gw_request_id = ""
        self._error_copy = None
        self._error_copy_truncated = False
        parsed = urlsplit(self.path)
        if parsed.path == "/health":
            payload: dict[str, object] = {
                "status": "ok",
                "service": "pgpt-proxy",
                "version": VERSION,
                # 설치기가 방금 띄운 자기 프로세스인지 확인한다(한 PC 를 여럿이 쓰면 남의 프록시가 포트를 쥘 수 있다)
                "pid": os.getpid(),
            }
            payload.update(stats())
            self._send_json(200, payload)
            return
        if parsed.path == RUNNER_WAIT_PATH and self.command == "POST":
            try:
                status, answer = runner_waiting(self._read_body())
            except _BadRequestBody as error:
                status, answer = error.status, {"type": "error", "error": {"type": "invalid_request_error", "message": str(error)}}
            self._send_json(status, answer, keep_alive=status == 200)
            return
        # 접두어만 보면 /gpgpta01-gpt/../other 같은 경로가 게이트웨이의 다른 서비스로 간다 — 점 세그먼트도 막는다
        segments = unquote_plus(parsed.path).split("/")
        if not parsed.path.startswith(ALLOWED_PREFIX) or ".." in segments or "." in segments:
            # 본문을 읽지 않았으므로 연결을 닫는다 — 남은 본문이 같은 연결의 다음 요청 줄로 읽혔다
            self._send_json(
                403,
                {"type": "error", "error": {"message": "허용되지 않은 경로입니다."}},
                keep_alive=False,
            )
            return

        try:
            body = self._read_body()
        except _BadRequestBody as error:
            log(f"bad request body {self.command} {parsed.path}: {error}")
            self._send_json(error.status,
                            {"type": "error", "error": {"type": "invalid_request_error", "message": str(error)}},
                            keep_alive=False)
            return
        if COUNT_TOKENS_LOCAL and is_count_tokens_request(self.command, parsed.path):
            # 본문을 다 읽은 뒤라 연결은 그대로 쓴다. 클라이언트는 이 호출이 지면 제 어림셈으로 넘어간다.
            # 기록 줄은 안 남긴다 — 턴마다 오는 호출이라 남기면 기록이 그만큼 빨리 넘어간다. /health 가 센다
            _count_count_tokens_answered()
            self._send_json(404, {"type": "error", "error": {"type": "not_found_error", "message": (
                "Proxy: the gateway does not offer count_tokens; the client estimates tokens locally.")}})
            return
        if body:
            _note_request_bytes(len(body))
        model_name = ""
        warm_key = ""
        lane_id = ""
        warm_pid = 0
        warm_candidate = False
        claude_unstream = False
        upstream_stream = False
        compact_request = False
        web_search: dict[str, object] | None = None
        if body:
            stripped_path = parsed.path.rstrip("/")
            is_messages = stripped_path.endswith("/v1/messages")
            is_codex_search = stripped_path.endswith("/v1/alpha/search")
            is_openai_generation = (
                stripped_path.endswith("/v1/chat/completions")
                or stripped_path.endswith("/v1/responses")
            )
            # tools 가 아예 없는 본문은 파싱 자체를 건너뛴다 (요청당 비용 절감).
            # 단 생성 경로는 짧은 호출도 읽는다 — request 줄의 모델 · effort 를 남긴다.
            if is_messages or is_openai_generation or is_codex_search or b'"tools"' in body:
                try:
                    payload_obj = json.loads(body)
                except (UnicodeDecodeError, ValueError, TypeError):
                    payload_obj = None

                if isinstance(payload_obj, dict):
                    changed = False
                    model_name = str(payload_obj.get("model") or "")
                    self._request_context += " " + request_settings(payload_obj)
                    # 웹서치 하위 요청은 Claude 갈래를 안 탄다 — 제미나이 grounding 요청으로 바꾼다.
                    codex_search = codex_web_search(payload_obj, parsed.path) if (is_codex_search and WEB_SEARCH) else None
                    web_tool = web_search_tool(payload_obj) if (is_messages and WEB_SEARCH) else None
                    web_query = web_search_query(payload_obj) if web_tool else None
                    if codex_search:
                        web_search = codex_search
                        payload_obj = codex_responses_web_search_payload(web_search)
                        changed = True
                        self._request_context += " kind=codex_web_search upstream=responses"
                    elif web_tool and web_query:
                        web_search = {"query": web_query, "model": model_name or "claude", "tool": web_tool,
                                      "stream": payload_obj.get("stream") is True}
                        payload_obj = web_search_gemini_payload(web_query, web_tool)
                        changed = True
                        self._request_context += f" kind=web_search search_model={WEB_SEARCH_MODEL}"
                    elif is_messages:
                        # 목록이 이름을 정하는 요청(대체 대상 · 대시 이름)만 게이트웨이 목록을 본다(키별 캐시) — 새 모델이 오르면 따라간다
                        listed = _GATEWAY_MODELS.get(bearer_token(self.headers)) if needs_model_list(model_name) else None
                        if normalize_claude_model_id(payload_obj, parsed.path, listed):
                            restored = payload_obj.get("model")
                            # 응답 이름은 답한 모델의 하이픈 꼴로 돌려준다 — Claude Code(VS Code 확장)는 하이픈 꼴만 읽어
                            # claude-opus-5.5 를 「The previous model」로 띄운다(#230). 대체한 응답도 답한 모델의 이름이라 숨기지 않는다
                            self._model_echo = (str(restored), _hyphen_claude_name(str(restored)))
                            if is_model_substitution(model_name, restored):
                                # 응답의 200 은 바뀐 모델의 것이다 — 표기만 고친 것(4-7 → 4.7)과 갈라 따로 센다
                                _count_model_substitution()
                                self._model_substituted = f"{model_name} -> {restored}"
                                log(f"{parsed.path} Claude model SUBSTITUTED (gateway has no {model_name}): "
                                    f"{model_name} -> {restored} "
                                    f"by={resolve_claude_model(model_name, listed)[1]}")
                            else:
                                log(f"{parsed.path} Claude model restored: {model_name} -> {restored}")
                        payload_obj = sanitize_payload(payload_obj)
                        compact_request = is_claude_compaction(payload_obj)
                        if not compact_request and is_compaction_continuation(payload_obj):
                            compact_request = True
                            self._request_context += " kind=compact_continue"
                        elif compact_request:
                            self._request_context += " kind=compact"
                        self._compact_request = compact_request
                        self._claude_messages = True
                        self._classifier = is_bare_sonnet5(model_name)
                        if self._classifier:
                            raised = raise_classifier_floor(payload_obj)
                            if raised:
                                self._request_context += " " + raised
                            # 답을 되돌리는 자리가 끝까지 읽어 두는 길(``_write_classifier_checked``)뿐이라 그 길을 탈 요청만 바꾼다
                            if payload_obj.get("stream") is not True and CLASSIFIER_HEAD_WAIT_SEC > 0:
                                aliased = alias_classifier_think_tag(payload_obj)
                                self._think_aliased = bool(aliased)
                                if aliased:
                                    self._request_context += " " + aliased
                        self._session_id = request_session_id(payload_obj)
                        changed = True
                        if COMPACT_UNSTREAM and compact_request and payload_obj.get("stream") is True:
                            payload_obj["stream"] = False
                            claude_unstream = True
                            self._request_context += " transport=unstream"
                        upstream_stream = payload_obj.get("stream") is True
                        ceiling = cap_claude_output(payload_obj, unstream=not upstream_stream,
                                                    body_bytes=len(body))
                        if ceiling:
                            self._request_context += " " + ceiling
                        filled = patch_tool_descriptions(payload_obj)
                        if filled:
                            _count_patched(filled)
                            log(
                                f"{parsed.path} model={payload_obj.get('model')} "
                                f"tool_descriptions_filled={filled}"
                            )
                        if CACHE_WARM_CYCLES > 0 and self._session_id:
                            lane_id = (self.headers.get(LANE_ID_HEADER) or "").strip()
                            warm_key = cache_warm_key(self._session_id, payload_obj, lane_id)
                            # 접속이 확실히 맺혀 있는 지금 찾는다 — 응답을 다 보낸 뒤면 클라이언트가 이미 닫았을 수 있다
                            warm_pid = client_pid(self.server.server_port, self.client_address[1])
                            if lane_id:
                                _WARMER.lane_active(self._session_id, (self.headers.get(LANE_PARENT_HEADER) or "").strip())
                            # 스트림으로 가는 턴만 담는다 — 비스트리밍 곁 호출(자동 모드 분류기)과 압축은 이어질 대화가 아니다
                            warm_candidate = (upstream_stream and not compact_request
                                              and cache_warm_candidate(self._session_id, payload_obj, len(body)))
                            if warm_candidate and _WARMER.first_seen(warm_key, " ".join(_shape_marks(self.headers, payload_obj))):
                                # 이 열쇠에서 처음 보는 갈래다 — 그 요청의 꼴을 한 줄 남긴다(요청이 져도 남는다)
                                log(f"cache warm shape session={warm_label(self._session_id, warm_key)} bytes={len(body)} "
                                    f"{conversation_shape(self.headers, payload_obj)}")
                    if changed:
                        body = _json_bytes(payload_obj)

        headers = {
            key: value
            for key, value in self.headers.items()
            if key.lower() not in HOP_BY_HOP
            # 러너의 표 머리는 이 프록시만 읽는다 — 상류가 모르는 머리를 어떻게 받나에 러너의 요청을 걸지 않는다
            and key.lower() not in {"host", "content-length", "accept-encoding", "expect", RUNNER_HEADER}
        }
        query = parsed.query
        headers = normalize_anthropic_auth(headers)
        codex_fill = bool(web_search) and web_search.get("response") == "codex"
        if web_search and not codex_fill:
            headers = web_search_headers(headers)
        if codex_fill:
            upstream_path = parsed.path.rstrip("/")[:-len("/alpha/search")] + "/responses"
            query = ""
        elif web_search:
            upstream_path = f"{GEMINI_PREFIX}/models/{quote(WEB_SEARCH_MODEL, safe='')}:generateContent"
            # ⚠ Claude Code 의 `?beta=true` 를 제미나이 경로에 실으면 400(`Unknown name "beta"`)이다 — `?key=` 만 남긴다.
            query = "&".join(part for part in query.split("&") if part.startswith("key="))
        else:
            upstream_path = parsed.path
        if query:
            upstream_path += f"?{query}"

        conn: http.client.HTTPConnection | None = None
        response: http.client.HTTPResponse | None = None
        upstream_status = 0
        client_status = 0
        outcome = "complete"
        headers_sec = 0.0
        provider = ("openai" if codex_fill else "gemini" if web_search
                    else request_provider(parsed.path, model_name))
        self._request_context += f" provider={provider} bytes={len(body or b'')}"
        generation = is_generation_request(parsed.path)
        if generation:
            log(f"request {self.command} {parsed.path} {self._request_context}")
        if warm_candidate:
            _WARMER.touch(warm_key, started)
        elif warm_key:
            # 같은 대화가 데울 꼴이 아니게 됐다(압축 · 작은 몸 · 생각 예산 · 비스트리밍) — 옛 몸을 계속 보낼 까닭이 없다
            _WARMER.forget(warm_key)
        try:
            self._upstream_started = time.monotonic()
            try:
                response, conn = self._write_classifier_checked(upstream_path, body, headers) if (
                    self._classifier and not upstream_stream and CLASSIFIER_HEAD_WAIT_SEC > 0) else self._write_upstream(
                    self.command, upstream_path, body, headers,
                    timeout=WEB_SEARCH_TIMEOUT if web_search else None,
                    # 게이트웨이의 실행 시한은 스트림 경로에만 문다 — 압축의 비스트리밍 길(300초까지)은 머리를 그대로 기다린다
                    head_wait=HEAD_WAIT_LIMIT_SEC if (upstream_stream and HEAD_WAIT_LIMIT_SEC > 0) else None,
                )
            except _ClientDisconnected:
                raise
            except _HeadTimeout:
                # 머리 기다림 한도를 넘긴 요청이다(결정 0297) — 게이트웨이 절단과 같은 꼴(500 · api_error)로 내어 클라이언트가 다시 보내게 한다.
                # 프록시는 다시 보내지 않는다(결정 0202). 게이트웨이의 시한 근방 절단과 섞이지 않게 head_cuts 로 센다
                outcome = "head_cut"
                client_status = 500
                _count_head_cut()
                waited = time.monotonic() - self._upstream_started
                if self._classifier and not upstream_stream:
                    limit = (f"classifier head limit {CLASSIFIER_HEAD_WAIT_SEC:g}s x {CLASSIFIER_HEAD_RETRIES + 1} tries")
                    said = (f"Proxy: the gateway sent no response header to the auto mode classifier within "
                            f"{CLASSIFIER_HEAD_WAIT_SEC:g}s on {CLASSIFIER_HEAD_RETRIES + 1} tries; the request was abandoned.")
                else:
                    limit = f"head wait limit {HEAD_WAIT_LIMIT_SEC:g}s"
                    said = (f"Proxy: the gateway sent no response header within {HEAD_WAIT_LIMIT_SEC:g}s "
                            f"(the proxy's head wait limit); the request was abandoned.")
                log(f"execution cut {self.command} {parsed.path} upstream={waited:.1f}s "
                    f"no response header ({limit} · proxy answered 500) {self._request_context}")
                self._send_json(500, {"type": "error", "error": {"type": "api_error", "message": said}}, keep_alive=False)
                return
            except Exception as error:
                outcome = "upstream_error"
                log(f"{self.command} {parsed.path} -> upstream unreachable: {error} {self._request_context}")
                if web_search:
                    # 웹서치는 502 대신 검색 오류 칸으로 답한다 — 502 면 CLI 가 다시 보내며 시한만큼 또 묶인다
                    outcome = "web_search_failed"
                    client_status = 200
                    _count_web_search(False)
                    self._send_web_search(web_search, codex_web_search_error() if codex_fill else
                                          web_search_error_message(str(web_search["query"]),
                                                                   str(web_search["model"])))
                    return
                client_status = 502
                # 이 요청 뒤에 연결을 닫으므로(close_connection) keep-alive 를 약속하지 않는다
                self._send_json(
                    502, {"type": "error", "error": {"message": str(error)}}, keep_alive=False
                )
                return

            headers_sec = time.monotonic() - self._upstream_started
            self._gw_request_id = response.getheader(GATEWAY_REQUEST_ID_HEADER) or ""
            # 시한 판정은 경과를 아는 finally 에서 한다 — 여기서는 상태만 넘겨 둔다
            upstream_status = response.status
            client_status = upstream_status
            if response.status >= 400:
                log(f"{self.command} {parsed.path} -> HTTP {response.status} {self._request_context}{self._gw()}")
            spend_limit = False
            if (response.status == 429 and not web_search and response.length is not None
                    and response.length <= ERROR_BODY_LOG_BYTES):
                # 짧은 429 본문만 미리 읽어 문구를 본다 — 길이를 모르거나 긴 본문은 손대지 않고 그대로 중계한다
                try:
                    raw = response.read()
                except (OSError, http.client.HTTPException) as error:
                    outcome = "upstream_error"
                    client_status = 502
                    log(f"{self.command} {parsed.path} -> 429 body unreadable: {error!r} {self._request_context}{self._gw()}")
                    self._send_json(502, {"type": "error", "error": {
                        "type": "api_error", "message": "Proxy could not read the gateway's 429 response; please retry."}},
                        keep_alive=False)
                    return
                spend_limit = is_spend_limit(raw)
                if spend_limit:
                    _count_spend_limit()
                    self._request_context += " spend_limit"
                response = _BufferedResponse(response, raw)

            if web_search:
                # 상류가 지거나 꼴이 어긋나도 4xx · 5xx 로 넘기지 않고 검색 오류 칸으로 답한다 — 그래야 대화가 안 깨진다.
                message: dict | None = None
                error_code = "unavailable"
                try:
                    raw = response.read()
                    if response.status < 400 and codex_fill:
                        message = responses_web_search_to_codex(raw)
                    elif response.status < 400:
                        message = gemini_grounding_to_anthropic(
                            raw, str(web_search["query"]), str(web_search["model"]), dict(web_search["tool"]))
                    else:
                        error_code = web_search_error_code(response.status)
                        log(f"web search fill: upstream HTTP {response.status} "
                            f"body={raw[:400]!r} {self._request_context}{self._gw()}")
                except (OSError, http.client.HTTPException, ValueError, TypeError, AttributeError,
                        KeyError, IndexError) as error:
                    log(f"web search fill: Gemini answer unreadable: {error!r} {self._request_context}{self._gw()}")
                if message is None:
                    _count_web_search(False)
                    outcome = "web_search_failed"
                    message = (codex_web_search_error(error_code) if codex_fill else
                               web_search_error_message(str(web_search["query"]), str(web_search["model"]), error_code))
                else:
                    sources = (len(message.get("results") or []) if codex_fill
                               else len(message["content"][1]["content"]))
                    _count_web_search(True, empty=sources == 0)
                    self._request_context += f" sources={sources}"
                client_status = 200
                self._send_web_search(web_search, message)
                return

            # ⚠ 3xx 는 따라가지 않고 그대로 중계한다 — 따라가면 Authorization 을 Location 의 호스트로 다시 보낸다.

            content_type = (response.getheader("Content-Type") or "").lower()
            if claude_unstream and 200 <= response.status < 300 and not content_type.startswith("text/event-stream"):
                # 머리가 오기 전에는 SSE 200 을 미리 안 보낸다 — 진짜 HTTP 오류를 지키려고. 그동안은 설치기가 심는 클라이언트
                # 유휴 시한(10분)이 든다. 실패는 SSE 오류로 내고, 성공한 도구 호출이나 message_stop 을 지어내지 않는다.
                self.send_response(200)
                self.send_header("Content-Type", "text/event-stream; charset=utf-8")
                self.send_header("Transfer-Encoding", "chunked")
                self.send_header("Connection", "close")
                self.end_headers()
                self._chunked_out = True
                try:
                    raw = bytearray()
                    for chunk in self._read_chunks(response, KEEPALIVE_SEC):
                        raw.extend(chunk)
                        if len(raw) > MAX_UNSTREAM_BYTES:
                            raise ValueError("Nonstream response exceeds buffer limit")
                    if response.length not in (None, 0):
                        raise ValueError("Truncated nonstream response")
                    message = json.loads(raw)
                    if self._model_echo is not None and message.get("model") == self._model_echo[0]:
                        message["model"] = self._model_echo[1]
                    if fill_cache_creation(message.get("usage")):
                        _count_cache_ttl_filled()
                    events = anthropic_message_events(message, allow_tools=False)
                    for event in events:
                        self._emit(event)
                    seen: dict = {}
                    merge_usage(seen, message.get("usage"))
                    self._request_context += (f" output_tokens={message['usage'].get('output_tokens', 'unknown')}"
                                              f" stop_reason={message['stop_reason']} {usage_text(seen)}")
                    if message["stop_reason"] == "max_tokens":
                        _count_max_tokens_hit(compact_request)
                        log(f"reached max_tokens {self._request_context}{self._gw()}")
                except (_UpstreamReadError, ValueError, TypeError):
                    outcome = "stream_error"
                    _count_stream_error()
                    self._emit(b"event: error\ndata: " + _json_bytes({"type": "error", "error": {
                        "type": "api_error", "message": "Proxy could not convert a complete Anthropic response; no tool calls were emitted."
                    }}) + b"\n\n")
                self.wfile.write(b"0\r\n\r\n")
                self.wfile.flush()
                return
            # Gemini(`/v1beta`) 스트림은 바이트 그대로 옮긴다 — keepalive 주석 · 끝 이벤트 확인은 Anthropic · OpenAI 스트림의 것이고,
            # Gemini 파서가 주석 줄을 받는지는 안 쟀다.
            is_sse = content_type.startswith("text/event-stream") and not upstream_path.startswith(GEMINI_PREFIX)
            protocol = ""
            if is_sse and response.status < 400:
                route = parsed.path.rstrip("/")
                if route.endswith("/v1/messages"):
                    protocol = "anthropic"
                elif route.endswith("/v1/responses"):
                    protocol = "responses"

            self.send_response(response.status)
            for key, value in response.headers.items():
                # date/server 는 send_response 가 이미 보냈다 — 중복 방지
                if key.lower() in HOP_BY_HOP or key.lower() in {
                    "content-length",
                    "date",
                    "server",
                } or (spend_limit and key.lower() == SHOULD_RETRY_HEADER):
                    continue
                self.send_header(key, value)
            if spend_limit:
                # 월 비용 한도는 그 달 안에 안 풀린다 — SDK 가 429 를 다시 보내며 사용자를 몇 분씩 묶지 않게 한다
                self.send_header(SHOULD_RETRY_HEADER, "false")
            # 본문 길이를 클라이언트가 알 수 있게 한다: 업스트림 길이를 그대로 쓰거나(본문을 바꾸지 않을 때),
            # chunked 로 다시 싼다. 그래야 업스트림이 도중에 끊긴 응답을 클라이언트가 잘린 것으로 안다.
            no_body = (
                self.command == "HEAD"
                or response.status in (204, 304)
                or 100 <= response.status < 200
            )
            upstream_length = response.getheader("Content-Length")
            self._chunked_out = False
            if no_body:
                pass
            elif (upstream_length is not None and not is_sse and not getattr(response, "chunked", False)
                  and self._model_echo is None and not isinstance(response, _BufferedResponse)):
                # 읽어 둔 본문은 되돌린 태그로 길이가 바뀌었을 수 있다 — 그 판은 아래 chunked 로 싼다
                # 응답 이름을 되돌리면 길이가 바뀔 수 있다(날짜 꼬리를 뗀 이름) — 그 판은 아래 chunked 로 싼다
                # chunked 와 Content-Length 를 함께 보낸 업스트림은 http.client 가 chunked 로 읽는다 — 그 길이는 틀린 값이다
                self.send_header("Content-Length", upstream_length)
            else:
                self.send_header("Transfer-Encoding", "chunked")
                self._chunked_out = True
            self.send_header("Connection", "close")
            self.end_headers()

            if no_body:
                fully_read = True
                try:
                    response.read()
                except (OSError, http.client.HTTPException):
                    fully_read = False
            else:
                # Anthropic · OpenAI 스트림에만 주석을 흘린다(위 `is_sse`).
                keepalive_interval = KEEPALIVE_SEC if (is_sse and response.status < 400 and KEEPALIVE_SEC > 0) else 0.0
                fully_read = self._relay_stream(
                    response,
                    sse=is_sse,
                    keepalive_interval=keepalive_interval,
                    protocol=protocol,
                )
            if self._stream_outcome != "complete":
                outcome = self._stream_outcome
            elif not fully_read:
                outcome = "incomplete"
            elif upstream_status >= 400:
                # 오류 본문을 끝까지 옮긴 것은 전송이 끝난 것일 뿐 모델이 답한 것이 아니다 — `complete` 로 세면 실패가 성공에 섞인다
                outcome = "http_error"
        except (_ClientDisconnected, BrokenPipeError, ConnectionResetError, ConnectionAbortedError):
            # 클라이언트가 응답을 받기 전에 끊었다(취소 · 시간 초과) — 조용히 끝낸다.
            outcome = "client_cancelled"
            _count_client_cancelled()
        finally:
            _UPSTREAM.close(conn)
            self.close_connection = True
            if warm_candidate:
                if outcome == "complete" and upstream_status == 200:
                    runner = bool((self.headers.get(RUNNER_HEADER) or "").strip())
                    hold = cache_warm_holds(lane_id, self._stop_reason, self._tool_names, runner)
                    _WARMER.remember(warm_key, self._session_id, upstream_path, headers, body, started,
                                     self._message_id, hold, lane_id, warm_pid)
                    if not hold:
                        log(f"cache warm skip session={warm_label(self._session_id, warm_key)} "
                            f"{'lane' if lane_id else 'runner'} stopped "
                            f"stop_reason={self._stop_reason or 'none'} id={self._message_id or '-'}")
                elif outcome != "client_cancelled":
                    # 진 요청의 몸은 게이트웨이가 못 받는 꼴일 수 있다 — 다음 성공이 다시 담는다. 사람이 끊은 판은 앞 몸을 둔다
                    _WARMER.forget(warm_key)
            elapsed = time.monotonic() - started
            upstream_sec = time.monotonic() - self._upstream_started if self._upstream_started else 0.0
            # 로컬 대기는 빼고, 시한을 넘긴 5xx 만 게이트웨이 시간 초과 후보로 센다.
            # SSE error 프레임 판은 _relay_stream 이 이미 stream_errors 로 세므로 여기서 겹치지 않는다.
            if (upstream_status >= 500 or outcome in ("stream_error", "stream_incomplete")) and at_execution_limit(upstream_sec):
                cut_300 = upstream_sec >= NONSTREAM_LIMIT_SEC - EXECUTION_LIMIT_MARGIN_SEC
                _count_execution_cut(nonstream=cut_300)
                log(
                    f"execution cut {self.command} {parsed.path} upstream={upstream_sec:.1f}s "
                    f"HTTP {upstream_status} (possible gateway timeout; limit "
                    f"~{NONSTREAM_LIMIT_SEC if cut_300 else EXECUTION_LIMIT_SEC:g}s) {self._request_context}{self._gw()}"
                )
            error_fields = ""
            if self._error_copy is not None:
                error_fields = " " + upstream_error_summary(
                    (response.getheader("Content-Type") or "") if response is not None else "",
                    bytes(self._error_copy), self._error_copy_truncated)
            # 같은 모델의 생성 요청이 잇달아 지면 몇 번째인가를 싣고, 다음 성공에 그 판을 닫는다. 사람이 끊은 판 · 요청 탓의 4xx 는
            # 게이트웨이가 섰나와 무관해 판을 안 건드린다 — 408 · 429 는 요청 탓이 아니라 시한 · 수용량이라 실패로 센다
            run_key = f"{provider} {model_name or '?'}"
            run_field = recovered = ""
            request_side = 400 <= upstream_status < 500 and upstream_status not in (408, 429)
            if generation and not web_search and outcome != "client_cancelled" and not request_side:
                if (upstream_status >= 500 or upstream_status in (408, 429)
                        or outcome in ("head_cut", "upstream_error", "stream_error", "stream_incomplete", "incomplete")):
                    run_field = f" failures_in_row={_FAILURE_RUNS.failed(run_key, self._gw_request_id)}"
                elif outcome in ("complete", "stream_unverified") and 200 <= upstream_status < 300:
                    # 끝 이벤트가 검사 한도를 넘어 확인만 못 한 2xx 도 게이트웨이가 답한 판이다
                    recovered = _FAILURE_RUNS.recovered(run_key)
            if generation or outcome != "complete":
                log(f"complete {self.command} {parsed.path} HTTP {client_status} result={outcome} "
                    f"headers={headers_sec:.3f}s upstream={upstream_sec:.3f}s "
                    f"total={elapsed:.3f}s{run_field}{error_fields} {self._request_context}{self._gw()}")
            if recovered:
                log(f"recovered {self.command} {parsed.path} model={model_name or '?'} provider={provider} "
                    f"{recovered}{self._gw()}")
            if (self._session_id and response is None and outcome in ("client_cancelled", "head_cut")
                    and upstream_sec >= STALL_NOTE_MIN_SEC):
                how = (f"프록시가 머리 기다림 한도({HEAD_WAIT_LIMIT_SEC:g}초)에서 500 으로 끊었고, Claude Code 는 그 요청을 다시 보낸다"
                       if outcome == "head_cut" else "클라이언트 쪽에서 끊겼다(사람의 ESC 또는 CLI 의 시한) — 그 판의 답은 안 왔다")
                note_stall(self._session_id, (
                    f"프록시 기록 {time.strftime('%H:%M:%S')} — 이 세션의 요청 하나(모델 {model_name or '?'})가 게이트웨이에서 "
                    f"{upstream_sec:.0f}초 동안 응답 머리(첫 바이트) 없이 섰다가 {how}."))
            if elapsed >= SLOW_REQUEST_SEC and parsed.path != "/health":
                _count_slow()
                log(f"slow {self.command} {parsed.path} {elapsed:.1f}s{self._gw()}")

    do_HEAD = _forward
    do_GET = _forward
    do_POST = _forward


class ProxyServer(ThreadingHTTPServer):
    daemon_threads = True
    # ⚠ Windows 의 SO_REUSEADDR 은 남이 우리 포트 위에 바인드하게 둔다 — 우리 쪽에서 끄는 것만으로는 못 막아
    #   SO_EXCLUSIVEADDRUSE 로 배타 점유한다.
    allow_reuse_address = False

    def server_bind(self) -> None:
        if hasattr(socket, "SO_EXCLUSIVEADDRUSE"):
            self.socket.setsockopt(
                socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1
            )
        super().server_bind()

    def handle_error(self, request, client_address) -> None:  # noqa: D102
        # pythonw 에는 stderr 가 없다 — 기본 구현대로 두면 처리 안 된 예외가 어디에도 안 남는다
        error = sys.exc_info()[1]
        if isinstance(error, (BrokenPipeError, ConnectionResetError, ConnectionAbortedError)):
            # 클라이언트가 요청을 끊은 것 — 흔하고 정상이다. 긴 traceback 으로 로그를 채워 절단 증거를 밀어내지 않는다
            log(f"client disconnected from {client_address}: {type(error).__name__}")
            return
        log("unhandled error from " + str(client_address) + ": " + traceback.format_exc().strip().replace("\n", " | "))

    def get_request(self):  # noqa: D102
        sock, addr = super().get_request()
        try:
            sock.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
        except OSError:
            pass
        return sock, addr


def self_test() -> None:
    # 분류기 생각 태그: 지시 블록만 바꾸고 대화 기록 블록은 그대로, 답은 원래 이름으로 되돌린다
    order = "Use <thinking> first, then respond with <severity>N</severity>."
    talk = "user said <thinking>x</thinking>"
    asked = {"messages": [{"role": "user", "content": [{"type": "text", "text": talk}, {"type": "text", "text": order}]}]}
    assert alias_classifier_think_tag(asked) == f"think_tag={CLASSIFIER_THINK_ALIAS}"
    assert asked["messages"][0]["content"][0]["text"] == talk
    assert asked["messages"][0]["content"][1]["text"] == order.replace("thinking", CLASSIFIER_THINK_ALIAS)
    plain = {"messages": [{"role": "user", "content": "hello"}]}
    assert alias_classifier_think_tag(plain) == "" and plain["messages"][0]["content"] == "hello"
    answer = json.dumps({"content": [{"type": "text", "text": f"<{CLASSIFIER_THINK_ALIAS}>ok</{CLASSIFIER_THINK_ALIAS}>\n"
                                                              "<severity>8</severity>"}], "stop_reason": "end_turn"}).encode()
    restored = json.loads(restore_classifier_think_tag(answer))["content"][0]["text"]
    assert restored == "<thinking>ok</thinking>\n<severity>8</severity>"
    assert restore_classifier_think_tag(b"not json") == b"not json"
    a, c = f"<{CLASSIFIER_THINK_ALIAS}>", f"</{CLASSIFIER_THINK_ALIAS}>"
    quoted = json.dumps({"content": [{"type": "text", "text": f"{a}saw {a}x{c} in log{c}<severity>3</severity>"}]}).encode()
    assert json.loads(restore_classifier_think_tag(quoted))["content"][0]["text"] == \
        f"<thinking>saw {a}x{c} in log</thinking><severity>3</severity>"
    broken = ('{"content":[{"type":"text","text":"' + a + '\\ud83d' + c + '<severity>1</severity>"}]}').encode()
    assert restore_classifier_think_tag(broken) == broken
    # 분류기 1단계 바닥: 작은 비스트리밍 상한만 올리고, 2단계 · 스트림 · 이미 큰 값은 그대로
    s1 = {"max_tokens": 64}
    assert raise_classifier_floor(s1) == f"max_tokens_floor={CLASSIFIER_S1_MIN_TOKENS}" and s1["max_tokens"] == CLASSIFIER_S1_MIN_TOKENS
    for untouched in ({"max_tokens": 8192}, {"max_tokens": 64, "stream": True}, {}):
        before = dict(untouched)
        assert raise_classifier_floor(untouched) == "" and untouched == before
    # 분류기 답의 끝: 글은 끝에서 자르고, 빈 답은 블록 꼴로, JSON 이 아니면 빈 글자로
    long_answer = json.dumps({"content": [{"type": "text", "text": "x" * 500 + "<severity>2</severity>"}]}).encode()
    got = classifier_answer_tail(long_answer)
    assert got.startswith("severity_tags=1 chars=522 tail=")
    assert json.loads(got.split("tail=", 1)[1]).endswith("<severity>2</severity>")
    assert len(json.loads(got.split("tail=", 1)[1])) == CLASSIFIER_TAIL_CHARS
    assert classifier_answer_tail(b'{"content": []}') == "tail=[]"
    assert classifier_answer_tail(b'{"content": [{"type": "thinking", "thinking": "..."}]}') == 'tail=["thinking"]'
    assert classifier_answer_tail(b"not json") == ""
    # sanitize: 파라미터 제거·병합·prefill 제거. 도구 description 은 건드리지 않는다.
    payload = {
        "temperature": 0.2,
        "top_p": 0.9,
        "messages": [
            {"role": "assistant", "content": "old"},
            {"role": "user", "content": "question"},
            {"role": "user", "content": "more"},
            {"role": "assistant", "content": "prefill"},
        ],
        "tools": [{"name": "Read", "description": ""}],
    }
    result = sanitize_payload(payload)
    assert "temperature" not in result and "top_p" not in result
    assert len(result["messages"]) == 1
    assert result["messages"][0]["role"] == "user"
    assert len(result["messages"][0]["content"]) == 2
    assert result["tools"][0]["description"] == ""  # sanitize 는 도구를 안 만진다

    # 짝 없는 tool_result: 앞 assistant 턴(그 짝의 tool_use)을 떼면 첫 user 턴에 tool_result 가 남지 않는다 — 남으면
    # Bedrock 이 400(Expected toolResult blocks at messages.0)으로 거절하고 그 대화는 못 선다.
    # 층은 쓰는 사람의 계약이고, 프록시가 앞 assistant 턴을 떼지 않게 되거나 게이트웨이가 짝 없는 결과를 받으면 걷는다
    payload = {"messages": [
        {"role": "assistant", "content": [{"type": "tool_use", "id": "toolu_a", "name": "Read", "input": {}}]},
        {"role": "user", "content": [{"type": "tool_result", "tool_use_id": "toolu_a", "content": "body"},
                                     {"type": "text", "text": "next"}]},
    ]}
    first = sanitize_payload(payload)["messages"][0]["content"]
    assert not any(block.get("type") == "tool_result" for block in first), first

    # 그림 끌어내기: 그림만 이름표와 함께 나가고 PDF 는 tool_result 안에 바이트 그대로 남는다(결정 0165)
    doc = {"type": "document", "source": {"type": "base64", "media_type": "application/pdf", "data": "JVBERi0xLjQ="}}
    img = {"type": "image", "source": {"type": "base64", "media_type": "image/png", "data": "iVBORw0KGgo="}}
    doc_sent = json.dumps(doc)
    turn = [{"type": "tool_result", "tool_use_id": "toolu_h", "content": [doc, img]}]
    assert _hoist_tool_images(turn) == 1
    kept = turn[0]["content"]
    assert len(kept) == 2 and json.dumps(kept[0]) == doc_sent
    assert kept[1]["type"] == "text" and kept[1]["text"].startswith("[image ")
    assert not any("document" in str(item.get("text", "")) for item in kept)
    assert [b["type"] for b in turn] == ["tool_result", "text", "image"] and turn[2] == img
    assert "toolu_h" in turn[1]["text"]

    # PDF 안내 글: tool_result 안 · user 턴 바로 · 글 원본 셋을 글로 바꾸고 cache_control 은 제자리에 둔다. 그 뒤 그림만 옮긴다
    turn = [{"type": "tool_result", "tool_use_id": "toolu_h", "content": [doc, img]},
            {**doc, "cache_control": {"type": "ephemeral"}},
            {"type": "document", "title": "memo", "source": {"type": "text", "media_type": "text/plain", "data": "본문"}}]
    assert _note_documents(turn) == 3
    assert turn[0]["content"][0] == {"type": "text", "text": _DOCUMENT_NOTE_TEXT}
    assert "pages" in _DOCUMENT_NOTE_TEXT and "drm-office-read" in _DOCUMENT_NOTE_TEXT
    assert turn[1] == {"type": "text", "text": _DOCUMENT_NOTE_TEXT, "cache_control": {"type": "ephemeral"}}
    assert turn[2] == {"type": "text", "text": "[document: memo]\n본문"}
    assert _hoist_tool_images(turn) == 1
    assert [b["type"] for b in turn] == ["tool_result", "text", "image", "text", "text"] and turn[2] == img
    assert _note_documents(turn) == 0
    noted = sanitize_payload({"model": "claude-opus-5", "messages": [{"role": "user", "content": [doc]}]})
    assert noted["messages"][0]["content"] == [{"type": "text", "text": _DOCUMENT_NOTE_TEXT}]

    # 잘린 호출 알림: 인자 오류 두 꼴(글 · 칸 목록)에만 붙고, 다른 오류 · 오류가 아닌 결과 · 도구 결과가 아닌 글은 그대로다.
    # 같은 입력에는 같은 글이 붙는다
    bad_json = f"{_TOOL_INPUT_ERROR_HEAD} Edit was called with input that could not be parsed as JSON.</tool_use_error>"
    no_field = f"{_TOOL_INPUT_ERROR_HEAD} Bash failed due to the following issue:\nThe required parameter `command` is missing</tool_use_error>"

    def cut_turn() -> list:
        return [{"type": "tool_result", "tool_use_id": "t1", "is_error": True, "content": bad_json, "cache_control": {"type": "ephemeral"}},
                {"type": "tool_result", "tool_use_id": "t2", "is_error": True, "content": [{"type": "text", "text": no_field}]},
                {"type": "tool_result", "tool_use_id": "t3", "is_error": True, "content": "Exit code 2\ncould not be parsed as JSON"},
                {"type": "tool_result", "tool_use_id": "t4", "content": bad_json},
                {"type": "text", "text": bad_json}]

    turn, again = cut_turn(), cut_turn()
    cap_note = _TRUNCATION_NOTE_TEXT.format(cap=12500)
    assert _note_truncated_calls(turn, 12500) == 2 and _note_truncated_calls(again, 12500) == 2 and turn == again
    assert turn[0]["content"] == f"{bad_json}\n{cap_note}" and turn[0]["cache_control"] == {"type": "ephemeral"}
    assert turn[1]["content"] == [{"type": "text", "text": no_field}, {"type": "text", "text": cap_note}]
    assert turn[2:] == cut_turn()[2:] and "12500" in cap_note

    # 옮긴 묶음의 캐시 표식: 끝에 표식이 있으면 묶음 앞 tool_result 에 같은 표식을 단다 · 표식이 앞에 있으면 마지막 이름표에 ·
    # 한도(4)가 찼거나 메시지에 표식이 없으면 안 단다 · 마지막이 아닌 user 메시지는 안 본다
    mark = {"type": "ephemeral", "ttl": "1h"}
    system = [{"type": "text", "text": "a"}, {"type": "text", "text": "b", "cache_control": mark},
              {"type": "text", "text": "c", "cache_control": mark}]

    def image_turn(tail_mark: bool, on_result: bool = False) -> dict:
        result = {"type": "tool_result", "tool_use_id": "toolu_m", "content": [dict(img), dict(img)]}
        if on_result:
            result["cache_control"] = {"type": "ephemeral"}
        tail = [{"type": "text", "text": "<system-reminder>", **({"cache_control": {"type": "ephemeral"}} if tail_mark else {})}]
        return {"system": [dict(b) for b in system], "messages": [
            {"role": "user", "content": [{"type": "text", "text": "go"}]},
            {"role": "assistant", "content": [{"type": "tool_use", "id": "toolu_m", "name": "Read", "input": {}}]},
            {"role": "user", "content": [result, *([] if on_result else tail)]}]}

    marked = sanitize_payload(image_turn(tail_mark=True))["messages"][-1]["content"]
    assert [b["type"] for b in marked] == ["tool_result", "text", "image", "text", "image", "text"]
    assert marked[0]["cache_control"] == {"type": "ephemeral"} and marked[0]["cache_control"] is not marked[-1]["cache_control"]
    assert sum("cache_control" in b for b in marked) == 2
    marked = sanitize_payload(image_turn(tail_mark=False, on_result=True))["messages"][-1]["content"]
    assert [i for i, b in enumerate(marked) if "cache_control" in b] == [0, 3] and marked[3]["type"] == "text"
    assert "cache_control" not in sanitize_payload(image_turn(tail_mark=False))["messages"][-1]["content"][0]
    full = image_turn(tail_mark=True)
    full["tools"] = [{"name": "Read", "cache_control": mark}]
    assert "cache_control" not in sanitize_payload(full)["messages"][-1]["content"][0]
    older = image_turn(tail_mark=True)
    older["messages"] += [{"role": "assistant", "content": [{"type": "text", "text": "ok"}]},
                          {"role": "user", "content": [{"type": "text", "text": "next", "cache_control": mark}]}]
    assert "cache_control" not in sanitize_payload(older)["messages"][2]["content"][0]

    # 사용량 칸: 게이트웨이 꼴(message_start 0 · message_delta 실제 값)과 직결 꼴(message_start 실제 값)을 다 잡는다.
    # 생성 글은 안 남긴다
    gateway_like = SseObserver("anthropic")
    gateway_like.feed(b'event: message_start\ndata: {"type":"message_start","message":{"usage":{"input_tokens":0,'
                      b'"cache_read_input_tokens":0,"cache_creation_input_tokens":0,"output_tokens":0}}}\n\n'
                      b'event: message_delta\ndata: {"type":"message_delta","delta":{"stop_reason":"end_turn"},"usage":'
                      b'{"input_tokens":12,"cache_read_input_tokens":3400,"cache_creation_input_tokens":56,"output_tokens":7}}\n\n')
    assert gateway_like.diagnostics(0.0).endswith("in=12 cache_read=3400 cache_write=56")
    direct = SseObserver("anthropic")
    direct.feed(b'data: {"type":"message_start","message":{"usage":{"input_tokens":9,"cache_read_input_tokens":800,'
                b'"cache_creation_input_tokens":100,"output_tokens":1}}}\n\n')
    assert direct.diagnostics(0.0).endswith("in=9 cache_read=800 cache_write=100")
    assert usage_text(_json_usage(b'{"usage":{"input_tokens":5}}')) == "in=5 cache_read=unknown cache_write=unknown"
    assert "in=" not in SseObserver("responses").diagnostics(0.0)
    # Responses 진단: 글 첫 조각(문자열 delta)과 response.completed 의 출력 토큰을 집는다. 글은 안 남긴다
    responses = SseObserver("responses")
    responses.feed(b'event: response.created\ndata: {"type":"response.created","response":{"usage":null}}\n\n'
                   b'event: response.output_text.delta\ndata: {"type":"response.output_text.delta","delta":"QZXV"}\n\n'
                   b'event: response.completed\ndata: {"type":"response.completed","response":{"usage":'
                   b'{"input_tokens":20,"output_tokens":5}}}\n\n')
    seen = responses.diagnostics(time.monotonic() - 1.0)
    assert "first_text=none" not in seen and "output_tokens=5" in seen and "QZXV" not in seen, seen

    # patch: Claude Messages 의 최상위 tools 보정 (sanitize 이후 단일 소유자)
    assert patch_tool_descriptions(result) == 1
    assert result["tools"][0]["description"] == "Read tool"

    # 대화 데이터는 절대 변조하지 않는다 — tool_use input 안의 "tools" 리스트
    conversation = {
        "model": "claude-opus-5",
        "messages": [{"role": "assistant", "content": [{
            "type": "tool_use", "name": "write_config",
            "input": {"tools": [{"name": "x"}]},
        }]}],
        "tools": [],
    }
    assert patch_tool_descriptions(conversation) == 0
    assert "description" not in conversation["messages"][0]["content"][0]["input"]["tools"][0]

    # 대시로 온 Claude 소수 판 ID 를 점 표기로 되살린다.
    claude_alias = {"model": "claude-opus-4-6"}
    assert normalize_claude_model_id(claude_alias, "/gpgpta01-gpt/v1/messages")
    assert claude_alias["model"] == "claude-opus-4.6"
    assert normalize_pgpt_claude_model("claude-sonnet-4-5") == "claude-sonnet-4.5"
    assert normalize_pgpt_claude_model("claude-opus-4.6") == "claude-opus-4.6"
    assert normalize_pgpt_claude_model("claude-opus-5") == "claude-opus-5"
    assert normalize_pgpt_claude_model("claude-fable-5-1") == "claude-fable-5.1"
    assert normalize_pgpt_claude_model("claude-fable-5.1") == "claude-fable-5.1"
    assert normalize_pgpt_claude_model("claude-newfamily-7-2") == "claude-newfamily-7.2"
    assert normalize_pgpt_claude_model("claude-3-5-sonnet-20241022") == "claude-3-5-sonnet-20241022"
    assert normalize_pgpt_claude_model("gpt-5.6-sol") == "gpt-5.6-sol"
    assert normalize_pgpt_claude_model("claude-sonnet-5") == CLAUDE_SONNET5_SUBSTITUTE
    assert normalize_pgpt_claude_model("claude-sonnet-5-20260219") == CLAUDE_SONNET5_SUBSTITUTE
    assert normalize_pgpt_claude_model("claude-sonnet-5-5") == CLAUDE_SONNET_SUBSTITUTE  # 판 박힌 /model 줄은 분류기 대체가 아니다
    assert normalize_claude_model_id({"model": "claude-opus-5"}, "/gpgpta01-gpt/v1/messages") is False

    # Hermes anthropic_messages: x-api-key → Bearer 보강 (원래 헤더 유지)
    headers = normalize_anthropic_auth({"x-api-key": "pgpt-tok", "Content-Type": "application/json"})
    assert headers["Authorization"] == "Bearer pgpt-tok"
    assert headers["x-api-key"] == "pgpt-tok"
    headers = normalize_anthropic_auth({"Authorization": "Bearer REAL", "x-api-key": "sk-ant-personal"})
    assert headers["Authorization"] == "Bearer REAL"
    assert "x-api-key" not in headers  # 개인 키가 게이트웨이로 새지 않는다
    assert normalize_anthropic_auth({"Content-Type": "application/json"}) == {
        "Content-Type": "application/json"
    }

    # 짝 없는 surrogate 는 UTF-8 로 못 쓴다 — \uXXXX 로 되돌려 보낸다(예외로 연결이 끊기지 않게)
    lone = json.loads('{"t":"a\\ud83d b"}')
    assert _json_bytes(lone) == b'{"t":"a\\ud83d b"}'
    assert _json_bytes({"t": "한글"}) == '{"t":"한글"}'.encode("utf-8")

    # 하이쿠 대체 — 게이트웨이에 없는 이름은 규칙으로 잡고, 나머지 대시→점 변환은 그대로다
    for haiku in ("claude-haiku-4-5", "claude-haiku-4-5-20251001", "claude-3-5-haiku-latest", "Claude-Haiku-4.5"):
        assert normalize_pgpt_claude_model(haiku) == CLAUDE_HAIKU_SUBSTITUTE, haiku
    assert normalize_pgpt_claude_model("claude-opus-4-7") == "claude-opus-4.7"
    assert normalize_pgpt_claude_model("claude-sonnet-4.6") == "claude-sonnet-4.6"
    haiku_payload = {"model": "claude-haiku-4-5-20251001", "messages": []}
    assert normalize_claude_model_id(haiku_payload, "/gpgpta01-gpt/v1/messages") is True
    assert haiku_payload["model"] == CLAUDE_HAIKU_SUBSTITUTE

    # SSE 오류 프레임 — 게이트웨이가 180초 시한에 끊을 때 남기는 마지막 조각을 읽는다
    frame = (b'event: error\r\ndata: {"type":"error","error":{"type":"api_error","message":'
             b'"HTTP request execution did not complete before the specified timeout configuration: 180000 millis"}}\r\n\r\n')
    assert (sse_error_message(frame) or "").endswith("180000 millis")
    assert sse_error_message(b'data: {"type":"content_block_delta","delta":{"text":"error"}}\n\n') is None

    # 표기 고침과 다른 모델로 바꾼 것을 가른다
    assert is_model_substitution("claude-opus-4-7", "claude-opus-4.7") is False
    assert is_model_substitution("claude-sonnet-4-6-20250929", "claude-sonnet-4.6") is False
    assert is_model_substitution("claude-sonnet-5.5", "claude-sonnet-4.6") is True
    assert is_model_substitution("claude-haiku-4-5-20251001", "claude-sonnet-4.6") is True
    # 입력 크기에 따른 상한은 기본 꺼짐 — 큰 본문에도 상한이 그대로다
    assert output_cap(unstream=False, body_bytes=4_000_000) == output_cap(unstream=False)
    # 실행 절단 판정 — 시한 근방(180초 · 300초)만 든다
    assert at_execution_limit(180.0) is True
    assert at_execution_limit(179.0) is True   # 측정 오차·앞단 지연을 담는 폭 안
    assert at_execution_limit(300.0) is True   # 넘겨 도착한 판도 든다
    assert at_execution_limit(170.0) is False  # 폭 밖의 느린 오류는 절단이 아니다
    assert at_execution_limit(12.5) is False
    assert "execution_cuts" in stats()

    # keepalive — 상류가 interval 보다 오래 침묵하면 주석이 나가고, 조각은 순서대로 그대로 온다
    class _Silent:
        def __init__(self) -> None:
            self.calls = 0

        def read1(self, _size: int) -> bytes:
            self.calls += 1
            if self.calls == 1:
                time.sleep(0.35)
                return b"data: one\n\n"
            if self.calls == 2:
                return b"data: two\n\n"
            return b""

    handler = ProxyHandler.__new__(ProxyHandler)
    handler.wfile = io.BytesIO()  # type: ignore[assignment]
    handler._chunked_out = False
    assert list(handler._read_chunks(_Silent(), 0.1)) == [b"data: one\n\n", b"data: two\n\n"]
    assert handler.wfile.getvalue().count(_KEEPALIVE_LINE) >= 2
    handler.wfile = io.BytesIO()  # type: ignore[assignment]
    assert list(handler._read_chunks(_Silent(), 0.0)) == [b"data: one\n\n", b"data: two\n\n"]
    assert handler.wfile.getvalue() == b""
    assert stats()["keepalives"] >= 2

    # 웹서치 메움 — 알아보기 · 바꾸기 · 짓기. HTTP 갈래는 Test-ProxyWebSearch.py 가 잰다.
    ws_tool = {"type": "web_search_20250305", "name": "web_search", "max_uses": 8, "allowed_domains": ["python.org"]}
    ws_payload = {"model": "claude-opus-5", "tools": [ws_tool],
                  "messages": [{"role": "user", "content": _WEB_SEARCH_PROMPT_HEAD + "python 3.13 release notes"}]}
    assert web_search_tool(ws_payload) is ws_tool
    assert web_search_tool({"tools": [{"name": "WebSearch", "input_schema": {}}]}) is None  # 클라이언트 도구는 안 건다
    assert web_search_query(ws_payload) == "python 3.13 release notes"
    gem = web_search_gemini_payload("python 3.13 release notes", ws_tool)
    assert gem["tools"] == [{"googleSearch": {}}] and "python.org" in gem["contents"][0]["parts"][0]["text"]
    assert web_search_headers({"Authorization": "Bearer k1", "anthropic-version": "2023-06-01"}) == {
        "Authorization": "Bearer k1", "Content-Type": "application/json; charset=utf-8", "x-goog-api-key": "k1"}
    grounded = json.dumps({"candidates": [{"content": {"parts": [{"text": "plan", "thought": True}, {"text": "3.14.8"}]},
                                           "groundingMetadata": {"webSearchQueries": ["a", "b"], "groundingChunks": [
                                               {"web": {"uri": "https://r/1", "title": "python.org"}},
                                               {"web": {"uri": "https://r/1", "title": "python.org"}},
                                               {"web": {"uri": "https://r/2", "title": "docs.python.org"}},
                                               {"web": {"uri": "https://r/3", "title": "herodevs.com"}}]}}]}).encode()
    ws_msg = gemini_grounding_to_anthropic(grounded, "q", "claude-opus-5", ws_tool)
    assert [b["type"] for b in ws_msg["content"]] == ["server_tool_use", "web_search_tool_result", "text"]
    assert [r["url"] for r in ws_msg["content"][1]["content"]] == ["https://r/1", "https://r/2"]  # 겹침 · 남의 도메인 걷음
    assert ws_msg["content"][2]["text"] == "3.14.8"  # 생각 조각은 안 싣는다
    assert ws_msg["content"][1]["tool_use_id"] == ws_msg["content"][0]["id"]
    ws_events = b"".join(anthropic_message_events(ws_msg))
    assert b'"web_search_tool_result"' in ws_events and b'"https://r/2"' in ws_events
    # 질의는 마지막 user 메시지의 CLI 머리 조각만 — 여러 턴 대화 · 머리 없는 요청은 안 메운다
    assert web_search_query({"messages": [{"role": "user", "content": [
        {"type": "text", "text": "<system-reminder>x</system-reminder>"},
        {"type": "text", "text": _WEB_SEARCH_PROMPT_HEAD + "foo"}]}]}) == "foo"
    assert web_search_query({"messages": [{"role": "user", "content": "Hello, what is new in python?"},
                                          {"role": "assistant", "content": "..."},
                                          {"role": "user", "content": "thanks, also search rust"}]}) is None
    # 도메인 견주기는 scheme · 경로 · www 를 떼고, 출처는 구글 경유 주소 그대로 싣고 제미나이가 준 제목으로 거른다
    norm_tool = {"allowed_domains": ["https://www.python.org/blog"], "blocked_domains": ["Bad.example"]}
    assert _domain_list(norm_tool, "allowed_domains") == ["python.org"]
    redirect = "https://vertexaisearch.cloud.google.com/grounding-api-redirect/"
    redirected = json.dumps({"candidates": [{"content": {"parts": [{"text": "t"}]}, "groundingMetadata": {"groundingChunks": [
        {"web": {"uri": redirect + "A", "title": "python.org"}},
        {"web": {"uri": redirect + "B", "title": "sub.bad.example"}},
        {"web": {"uri": redirect + "C"}}]}}]}).encode()
    msg = gemini_grounding_to_anthropic(redirected, "q", "m", {"allowed_domains": ["www.python.org"]})
    assert [r["url"] for r in msg["content"][1]["content"]] == [redirect + "A"]  # 도메인 모르는 C 도 걷는다
    msg = gemini_grounding_to_anthropic(redirected, "q", "m", {"blocked_domains": ["bad.example"]})
    assert [r["url"] for r in msg["content"][1]["content"]] == [redirect + "A", redirect + "C"]  # 그 아래 도메인까지 막는다
    assert web_search_error_code(429) == "too_many_requests" and web_search_error_code(400) == "invalid_input"
    assert web_search_error_code(503) == "unavailable"
    ws_err = web_search_error_message("q", "claude-opus-5")
    assert ws_err["content"][1]["content"] == {"type": "web_search_tool_result_error", "error_code": "unavailable"}
    assert anthropic_message_events(ws_err)
    assert "web_search_filled" in stats()

    # 대체는 게이트웨이 목록을 따른다 — 목록이 없으면 고정 규칙 그대로
    today = frozenset({"claude-opus-5", "claude-opus-4.7", "claude-sonnet-4.6", "gpt-5.5"})
    assert normalize_pgpt_claude_model("claude-haiku-4-5-20251001", today) == "claude-sonnet-4.6"
    assert normalize_pgpt_claude_model("claude-sonnet-5", today) == "claude-sonnet-4.6"
    assert normalize_pgpt_claude_model("claude-fable-5-1", today) == "claude-fable-5.1"  # 사람이 고르는 이름은 구하지 않는다(0164)
    assert not needs_model_list("claude-fable-5.1") and needs_model_list("claude-haiku-4-5")
    assert normalize_pgpt_claude_model("claude-fable-5-1") == "claude-fable-5.1"
    assert normalize_pgpt_claude_model("claude-opus-latest", today) == "claude-opus-latest"  # 대상이 아니다 — 400 이 보인다
    assert not needs_model_list("claude-opus-latest")
    assert normalize_pgpt_claude_model("claude-opus-6", today) == "claude-opus-6"  # 대상 아닌 이름은 그대로
    later = today | {"claude-sonnet-5", "claude-sonnet-5.5", "claude-haiku-4.5", "claude-fable-5.1"}
    assert normalize_pgpt_claude_model("claude-sonnet-5", later) == "claude-sonnet-5"
    assert normalize_pgpt_claude_model("claude-sonnet-5-5", later) == "claude-sonnet-5.5"
    assert normalize_pgpt_claude_model("claude-sonnet-5-7", later) == "claude-sonnet-5.5"
    assert normalize_pgpt_claude_model("claude-haiku-4-5-20251001", later) == "claude-haiku-4.5"
    assert normalize_pgpt_claude_model("claude-haiku-5", later) == "claude-haiku-4.5"
    # 철자는 모델마다 다르다 — 목록에 선 철자를 따르고, 대상 아닌 이름은 목록에 없어도 갈아 보내지 않는다(0164)
    measured = frozenset({"claude-fable-5-1", "claude-haiku-5.5", "claude-opus-4.8", "claude-opus-5", "claude-opus-5.5",
                          "claude-sonnet-4.6", "claude-sonnet-5.5"})  # 회사 실측 2026-11-02 의 일부(#228)
    assert needs_model_list("claude-fable-5-1") and needs_model_list("claude-opus-5-5")
    assert not needs_model_list("claude-opus-5") and not needs_model_list("claude-opus-5.5")
    assert normalize_pgpt_claude_model("claude-fable-5-1", measured) == "claude-fable-5-1"
    assert normalize_pgpt_claude_model("claude-opus-5-5", measured) == "claude-opus-5.5"
    assert normalize_pgpt_claude_model("claude-haiku-5-5", measured) == "claude-haiku-5.5"
    assert normalize_pgpt_claude_model("claude-haiku-4-5-20251001", measured) == "claude-haiku-5.5"
    assert normalize_pgpt_claude_model("claude-sonnet-5", measured) == "claude-sonnet-5.5"  # 분류기 이름은 5.5 로
    assert normalize_pgpt_claude_model("claude-sonnet-5-20260219", measured) == "claude-sonnet-5.5"
    assert normalize_pgpt_claude_model("claude-sonnet-5-5", measured) == "claude-sonnet-5.5"
    assert normalize_pgpt_claude_model("claude-sonnet-5", measured - {"claude-sonnet-5.5"}) == "claude-sonnet-4.6"  # 5.5 가 빠지면 가장 새 소넷
    assert normalize_pgpt_claude_model("claude-opus-9-9", measured) == "claude-opus-9.9"
    assert not is_model_substitution("claude-fable-5-1", "claude-fable-5-1")
    # 응답 이름은 답한 모델의 하이픈 꼴로 돌려준다(#230) — 스트림 첫 이벤트 · 비스트리밍 본문 · 다른 이름이면 손 안 댐
    assert _hyphen_claude_name("claude-opus-5.5") == "claude-opus-5-5"
    assert _hyphen_claude_name("claude-opus-5") == "claude-opus-5" and _hyphen_claude_name("gpt-5.6-sol") == "gpt-5.6-sol"
    sse = b'event: message_start\ndata: {"type":"message_start","message":{"id":"m","model":"claude-opus-5.5","usage":{}}}\n\n'
    echoed, hit = echo_requested_model(sse, "claude-opus-5.5", "claude-opus-5-5")
    assert hit and b'"model":"claude-opus-5-5"' in echoed and b"5.5" not in echoed
    assert echo_requested_model(b'{"id":"m", "model": "claude-sonnet-5.5"}', "claude-sonnet-5.5", "claude-sonnet-5-5") \
        == (b'{"id":"m", "model":"claude-sonnet-5-5"}', True)
    assert echo_requested_model(b'{"model":"claude-opus-5"}', "claude-opus-5.5", "claude-opus-5-5") == (b'{"model":"claude-opus-5"}', False)
    assert normalize_pgpt_claude_model("claude-fable-5-1", later) == "claude-fable-5.1"
    assert claude_family_version("claude-3-5-haiku-20241022") == ("haiku", (3, 5))
    assert parse_model_map(" claude-haiku*=claude-opus-5 ; bad ;x=") == [("claude-haiku*", "claude-opus-5")]
    assert bearer_token({"Authorization": "Bearer k1", "x-api-key": "k2"}) == "k1"
    assert bearer_token({"x-api-key": "k2"}) == "k2" and bearer_token({}) is None
    assert GatewayModelList(UPSTREAM, ttl=0, retry=1, timeout=1).get("k") is None  # 끄면 묻지 않는다
    assert "model_list_fetches" in stats()

    print("Self-test: OK")


def main() -> None:
    # 재설치 · 키 교체 직후에는 옛 프록시의 연결이 닫히는 중이라 bind 가 잠깐 진다 — 바로 죽으면 다음 로그인까지
    # 프록시가 없으니 15초 동안 다시 시도한다.
    deadline = time.monotonic() + 15
    while True:
        try:
            server = ProxyServer((LISTEN_HOST, LISTEN_PORT), ProxyHandler)
            break
        except OSError as error:
            if time.monotonic() < deadline:
                time.sleep(0.5)
                continue
            log(f"bind {LISTEN_HOST}:{LISTEN_PORT} failed: {error}")
            print(f"포트 {LISTEN_PORT} 점유: {error}", file=sys.stderr)
            raise SystemExit(2) from error

    log(f"started pid={os.getpid()} version={VERSION} python={sys.version.split()[0]}")
    if CACHE_WARM_CYCLES > 0:
        threading.Thread(target=_cache_warm_loop, args=(_WARMER,), daemon=True, name="pgpt-cache-warm").start()
    PID_PATH.write_text(str(os.getpid()), encoding="ascii")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
        PID_PATH.unlink(missing_ok=True)
        log("stopped")


if __name__ == "__main__":
    if "--self-test" in sys.argv:
        self_test()
    else:
        main()
