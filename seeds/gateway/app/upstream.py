"""상류의 말을 읽고 가르는 잎 층 — 앱 설정을 안 읽는 함수만 든다.

⚠ **진본은 여기다** — 회사 게이트웨이에서 겪은 처방(거절 · 시간 초과 가르기 · SSE 읽기 · 씀씀이 맞추기 · 이음매 벗기기)은
  이 파일 한 자리에서 자란다. 아뜰리에 `app/upstream.py` 는 이 파일을 그대로 빌린 사본이라(`borrowed_check` 가 낡음을 잰다)
  이름 · 인자 · 동작을 바꾸면 그쪽 배관이 함께 바뀐다. 앱마다 다른 값과 손(침묵 시한 · 갈래 이름표 · 찍는 손 · 예외를 짓는 손)은
  인자로 받는다 — 여기서 앱 모듈을 import 하면 한 벌이 두 앱에서 못 선다.
"""
import http.client
import json
import os
import re
import subprocess
import time
import urllib.error

_CUT_WHY_CAP = 200          # 사유가 봉투째 오면 그 한 줄이 도로 기록을 덮는다

_SEAM_FENCE_HEAD = re.compile(r"\A[ \t]*```[a-zA-Z]*[ \t]*\r?\n")
_SEAM_FENCE_TAIL = re.compile(r"\r?\n[ \t]*```[ \t]*\s*\Z")


def seam_unfence(more):
    """이어쓰기 조각에서 이음매 펜스를 벗긴다 — `(조각, 벗긴 것 | "")`."""
    head = _SEAM_FENCE_HEAD.match(more or "")
    if not head:
        return more, ""
    more = more[head.end():]
    tail = _SEAM_FENCE_TAIL.search(more)
    if tail:
        return more[:tail.start()], "머리+꼬리"
    return more, "머리"


def _why(exc):
    """예외 하나를 한 줄 사유로 — 이름과 뜻을 붙여 자른다."""
    return f"{type(exc).__name__}: {exc}".splitlines()[0][:_CUT_WHY_CAP]


def _is_timeout(exc):
    """소켓 시한이 운 예외인가 — `urlopen` 은 접속 중 시한을 `URLError` 로 싸고, 머리를 기다리던 시한은
    `TimeoutError` 그대로 올린다. 둘 다 머리 전이다."""
    return isinstance(exc, TimeoutError) or (
        isinstance(exc, urllib.error.URLError) and isinstance(exc.reason, TimeoutError))


def _rearm(resp, secs):
    """머리를 받은 응답의 소켓 자를 `secs` 로 되건다 — 소켓이 안 보이는 응답(검사의 가짜)이면 아무것도 안 한다.

    ⚠ **이 걸음이 빠지면 머리 한도가 몸통에도 남는다** — 열리고 침묵하는 판(생각 구간 · 벽 판)이 침묵 시계
      (`gateway.TIMEOUT_S`)가 아니라 머리 한도에 끊긴다.
    """
    sock = getattr(getattr(getattr(resp, "fp", None), "raw", None), "_sock", None)
    if sock is not None:
        sock.settimeout(secs)


def _one_line(text):
    """여러 줄·태그로 온 몸통을 한 줄 말로 접는다 — 낱말은 안 버린다.

    앞단이 HTML 로 거부를 보내면(504) 마크업이 통째로 오류 글에 실린다. 태그는 `<` 로
    시작하는 몸통에서만 걷는다 — 아무 데나 걸면 산문 속 부등호가 낱말째 사라진다.
    """
    t = (text or "").strip()
    if t.startswith("<"):
        t = re.sub(r"<[^>]{0,200}>", " ", t)
    return " ".join(t.split())


class Rejected(RuntimeError):
    """게이트웨이가 HTTP 로 거절했다 — **몸통을 자른 데 없이 지고 온다.**

    사람 말 한 줄은 예외 글자가 들고(그 글자가 화면과 기록에 같이 선다), **전문은 칸으로**
    따로 든다. 두 자리의 상한이 다르기 때문이다 — 화면 줄도 기록 줄도 한 줄 계약이라 자르는데,
    게이트웨이가 봉투째 실어 보낸 거절 본문은 그 길이를 예사로 넘는다. 자른 뒤에는 「그 404 가
    어디서 왔나」를 되물을 재료가 아무 데도 안 남는다. 형제 하나는 2,000자에서 잘라 문자열에
    섞는데 그쪽에 기록층이 없어서였지 판단이 아니다 — 구조로 지니는 것이 상위다.

    ⚠ **전문을 예외 글자에 안 싣는다** — 실으면 화면과 기록이 그 한 줄에 덮인다. 굳히는
      자는 앱의 흐름 층이고 앉는 자리는 그 판 곁이다.
    """

    def __init__(self, said, status, body):
        super().__init__(said)
        self.status = status    # HTTP 상태 줄
        self.body = body        # 응답 몸통 **전문** — 자른 데가 없다


class HeadTimeout(Rejected):
    """응답 머리가 안 왔다 — 우리 한도(`gateway.HEAD_WAIT_S`)에 끊었거나 머리 대신 게이트웨이의 시간 초과가 왔다.

    `stream_once` 가 이 이름 하나로 「같은 봉투를 한 번 더 보낸다」를 가른다. `Rejected` 를 물려받아 둘째도 진
    판이 부르는 쪽에 거절과 같은 꼴로 간다. 칸 — `status`·`body` 는 게이트웨이가 낸 판에만 서고(우리가 끊은
    판은 `None` · `""`), `why` 는 사유 한 줄이다(`CUT_NO_HEAD` · `CUT_GATEWAY_TIMEOUT`).
    """

    def __init__(self, said, status=None, body="", why=""):
        super().__init__(said, status, body)
        self.why = why or said.splitlines()[0][:_CUT_WHY_CAP]


class GatewayTimeout(RuntimeError):
    """스트림이 열린 뒤 글자 전에 게이트웨이가 시간 초과라고 말한 오류 이벤트 — 진짜 오류와 갈리는 이름이다.

    `RuntimeError` 를 물려받아 그 이름으로 잡는 자리는 그대로 돌고, `stream_once` 만 이 이름으로 되보냄을 가른다.
    """


def _oa_stop(final):
    """Responses 종료 → Anthropic 어휘.

    옛 문의 `finish_reason` 낱말이 여기서는 **응답 상태**다. 완성본이 아예 안 왔으면
    (컷) None — 그 빈 자리는 `on_cut` 이 사유로 말한다. 잘림은 `incomplete` +
    `incomplete_details.reason` 으로 온다. 모르는 까닭은 **그대로 올린다** — 거절에
    이어받기를 걸면 같은 거절을 바퀴 수만큼 다시 받는다.
    """
    if not final:
        return None
    status = final.get("status")
    if status == "completed":
        return "end_turn"
    if status == "incomplete":
        why = (final.get("incomplete_details") or {}).get("reason")
        return "max_tokens" if why == "max_output_tokens" else why
    return status


def _gemini_take(ev, stop):
    """한 덩이에서 (글자, stop_reason) 을 꺼낸다 — 스트림·통짜 공용.

    ⚠ **생각 part 는 본문이 아니다.** 생각을 요청하면(`gateway.GEMINI_THOUGHTS`) 같은
      `parts` 배열에 `thought: true` 를 달고 **섞여** 온다 — 따로 오지 않는다. 안 거르면
      모델의 속말이 산출물 한복판에 앉는다.
      켜고 끄는 것과 무관하게 늘 거른다: 꺼져 있으면 올 것이 없어 무해하다.
      **난간은 손잡이보다 먼저 서 있어야 한다.**
    """
    cand = (ev.get("candidates") or [{}])[0]
    text = "".join(p.get("text", "")
                   for p in ((cand.get("content") or {}).get("parts") or [])
                   if not p.get("thought"))
    return text, _map_gemini_finish(cand.get("finishReason")) or stop


def _map_gemini_finish(fin):
    """`finishReason` 을 Anthropic 어휘로 — 이어받기가 그대로 걸리게."""
    if fin == "MAX_TOKENS":
        return "max_tokens"
    if fin == "STOP":
        return "end_turn"
    return fin


class CliLoginRequired(RuntimeError):
    """이 PC 의 claude CLI 가 로그인 안 돼 있다 — 사람이 창에서 해야 풀린다.

    ⚠ **일반 실패와 가르는 까닭은 화면이 할 일이 다르기 때문이다.** 다른 오류는 읽고 마는
      자리지만 이것은 **문 하나로 풀린다** — 서버가 그 문을 세울 수 있게 종류를 남긴다
      (서버 문의 로그인 안내).
    ⚠ **알아보는 자리가 여기인 까닭** — 이 문구는 CLI 가 쥔 남의 계약이다. 화면에서 글자를
      맞추면 계약이 바뀔 때 고칠 자리를 화면에서 찾게 된다. CLI 를 감싸는 이 어댑터가 그
      계약을 아는 유일한 자리다.
    """


def _kill_tree(proc):
    """자식을 **가지째** 죽인다 — Windows 의 `claude` 는 `.CMD` 겉옷이라 우리가 쥔 것은
    cmd.exe 고 진짜 일꾼(node)은 그 아래다. cmd.exe 만 죽이면 일꾼이 산 채로 stdout 쓰기
    손잡이를 쥐고 있어 읽기 반복문이 영영 안 풀린다 — 시계가 죽였는데 화면에는 「도는 중」
    그대로다(아뜰리에 `cli_pipe_check` ③④가 Windows 에서 잡았다). POSIX 는 겉옷이 없어
    kill 하나면 된다.
    """
    if os.name == "nt":
        subprocess.run(["taskkill", "/T", "/F", "/PID", str(proc.pid)],
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                       check=False)
    else:
        proc.kill()


# ---------- 끊김 · 거절 · 빈손의 낱말 ----------

# 스트림이 도중에 끊기면 셋 중 하나로 온다 — FIN(`IncompleteRead`) · RST(`ConnectionError`) · 소켓 시한(`TimeoutError`).
_CUT = (http.client.HTTPException, ConnectionError, TimeoutError)
# 우리 예산으로 내려놓은 자리 — 저쪽이 끊은 것이 아니다. 받는 쪽이 이 낱말로 안다.
CUT_BUDGET = "예산이 다했다"
# 못 읽고 버린 조각 — 잃었다는 사실이라 예외 사유와 갈리는 낱말로 온다. 조각은 본문일 수 있어 몸통은 안 싣는다.
CUT_LOST = "안 여민 봉투 조각 {n}자를 버렸다"
# 받아 둔 것이 있은 뒤 저쪽이 오류 프레임으로 끊은 컷 — 예외가 아니라 사유다.
CUT_FRAME = "게이트웨이 스트림 오류 — {why}"
# 게이트웨이가 제 입으로 시간 초과를 말한 판 — 우리가 끊은 판(머리 기다림)과 갈라 둔다. 뭉치면 물을 말이 다른 두 사건이 한 줄이 된다.
CUT_GATEWAY_TIMEOUT = "게이트웨이가 시간 초과를 냈다 — {say}"
_WALL_FLOOR_S = 1.0         # 예산이 바닥나도 한 번은 다녀올 기회를 준다

# 게이트웨이가 시간 초과로 낸 오류 이벤트의 두 칸 — 실물 표본(openai 갈래 · 122초):
#     {"type":"error","error":{"message":"upstream timeout","code":"C054","type":"server_error"}}
# ⚠ 일부러 좁다 — 두 칸이 그대로 맞는 봉투만 시간 초과다. 넓히면 진짜 거절을 되보내 같은 실패에 값을 두 번 치른다.
GATEWAY_TIMEOUT_CODE = "C054"
GATEWAY_TIMEOUT_TYPE = "server_error"
# 게이트웨이 시한 문구 — 머리 전에 닿으면 HTTP 500 몸통으로, 흐르던 스트림에는 오류 프레임으로 온다.
# 초 숫자는 안 본다 — 같은 문구가 시도 시한과 호출 전체 시한을 다 문다.
GATEWAY_WALL_MARK = "did not complete before the specified timeout configuration"
# 앞단 HAProxy 가 시한에 내는 504 의 기본 몸통 머리 — 게이트웨이(P-GPT)가 낸 504 는 코드(`C055`)를 싣고 이 머리가 없다.
FRONT_TIMEOUT_MARK = "504 Gateway Time-out"
# 거절 한 줄에 실을 몸통의 상한 — 전문은 `Rejected.body` 가 든다.
_REJECT_SAY_CAP = 2000
# 직결 갈래 거절에 접어 붙이는 원문 꼬리의 자 — 수천 자 할당 덤프가 오류 칸을 안 덮게.
_REJECT_TAIL_CAP = 160

# 여문 빈손 — 저쪽이 「다 말했다」고 신호를 세워 놓고 글자를 한 자도 안 준 판. 신호 없이 끊긴 판과 이름이 갈려야 둘 다 걸린다.
EMPTY_HANDS = "여문 빈손 — 종료 신호가 섰는데 글자가 0 이다"
# 키 없이 안 보낸 판의 종료 사유 — 계약 어휘가 아니라 우리 낱말이다. 안 보낸 판은 빈손이 아니다.
STOP_DRY_RUN = "dry_run"
# 안 온 씀씀이 칸의 표 — 「0 을 실었다」와 「아예 안 실었다」는 빈손을 캘 때 갈리는 두 사실이라 0 과 글자가 다르다.
_NO_CELL = "칸 없음"
# 빈손 사유에 싣는 씀씀이 — 「생각으로 예산을 다 썼나」를 그 자리에서 묻는 칸들. 생각 칸은 든 계약에만 있다.
_EMPTY_CELLS = ("output_tokens", "output_reported", "thinking_tokens", "total_input")


# ---------- 시한 · 이음매 ----------

def _sock_timeout(deadline, silence_s):
    """소켓에 걸 초 — 침묵 시한 `silence_s` 와 남은 예산(`deadline` · monotonic 끝 · 없으면 None) 가운데 먼저 오는 쪽, 바닥은 `_WALL_FLOOR_S`.

    침묵 시한은 총 시간이 아니라 침묵을 잰다 — 조각이 흐르는 동안 영영 안 운다. 그래서 예산을 받으면 그보다 길게 눕지 않게 깎는다.
    ⚠ 보내는 쪽에도 걸린다 — `urlopen(timeout=…)` 은 몸통을 올리는 동안에도 서므로, 예산을 크게 줄이면 큰 봉투가 올리다 끊긴다.
    """
    if deadline is None:
        return silence_s
    return max(_WALL_FLOOR_S, min(silence_s, deadline - time.monotonic()))


def _join_seams(out, seams, on_seam=None):
    """CLI 자식이 낸 메시지 여러 개를 한 글로 — 둘째부터는 이음매 펜스를 벗긴다.

    `seams` 는 둘째 메시지부터가 `out` 의 어디서 시작하나다. 비면 `out` 을 그대로 잇는다. 벗긴 이음매마다
    `on_seam(메시지 번호, 까닭)` 을 부른다 — 이 층은 아무것도 안 찍고, 찍을지는 부르는 앱이 정한다.
    """
    if not seams:
        return "".join(out)
    text, prev = "", 0
    for n, at in enumerate(seams + [len(out)], start=1):
        seg = "".join(out[prev:at])
        if prev:
            seg, why = seam_unfence(seg)
            if why and on_seam:
                on_seam(n, why)
        text += seg
        prev = at
    return text


# ---------- 오류 봉투 · 거절 ----------

def _frame_seat(ev):
    """오류 봉투 → 말과 코드가 앉은 안쪽 dict — 감싼 꼴(`{"error":{…}}` · Responses 의 `{"response":{"error":{…}}}`)이면 그 안, 평평한 꼴이면 그 자체.

    벗기는 자리는 여기 하나다 — 사람 말을 세우는 쪽과 「시간 초과인가」를 가르는 쪽이 같은 것을 봐야 같은 오류가 두 얼굴로 안 선다.
    """
    nested = ev.get("error")
    if not isinstance(nested, dict):
        response = ev.get("response")
        nested = response.get("error") if isinstance(response, dict) else None
    return nested if isinstance(nested, dict) else ev


def _frame_say(ev):
    """오류 봉투 → 사람 말 한 줄 「메시지 (코드 · 종류)」. 코드는 카탈로그를 찾는 열쇠라 실려 오면 붙인다."""
    seat = _frame_seat(ev)
    message = seat.get("message") or ev.get("message") or "게이트웨이 오류"
    marks = []
    for mark in (seat.get("code") or ev.get("code"), seat.get("type") or ev.get("error_type")):
        if mark and str(mark) not in marks:
            marks.append(str(mark))
    return message + (f" ({' · '.join(marks)})" if marks else "")


def _is_gateway_timeout(ev):
    """오류 봉투가 게이트웨이의 시간 초과인가 — 두 칸(`GATEWAY_TIMEOUT_*`)이 그대로 맞거나 시한 문구(`GATEWAY_WALL_MARK`)가 든 판."""
    seat = _frame_seat(ev)
    return ((str(seat.get("code") or "") == GATEWAY_TIMEOUT_CODE and str(seat.get("type") or "") == GATEWAY_TIMEOUT_TYPE)
            or GATEWAY_WALL_MARK in str(seat.get("message") or ""))


def _frame_why(ev):
    """받아 둔 것이 있은 뒤 온 오류 프레임 → 컷 사유 한 줄. 시간 초과면 `CUT_GATEWAY_TIMEOUT`, 아니면 `CUT_FRAME` 낱말이다."""
    say = _frame_say(ev)
    why = CUT_GATEWAY_TIMEOUT.format(say=say) if _is_gateway_timeout(ev) else CUT_FRAME.format(why=say)
    return why[:_CUT_WHY_CAP]


def _frame_exc(ev, say):
    """받아 둔 것 없이 온 오류 이벤트 → 올릴 예외(사람 말 `say`). 시간 초과만 `GatewayTimeout` 이다 — 부르는 쪽이 그 이름으로 같은 봉투를 다시 보낸다."""
    return GatewayTimeout(say) if _is_gateway_timeout(ev) else RuntimeError(say)


def _head_timeout_of(status, body, inside):
    """머리 대신 온 HTTP 응답(`status` · 몸통 전문 `body`)이 게이트웨이의 시간 초과면 그 사람 말 한 줄, 아니면 `None`.

    `inside` 는 이 갈래가 회사 게이트웨이를 지나나다 — 바깥 갈래는 늘 거절 그대로다. 시간 초과로 보는 것은 둘뿐이다 —
    시한 문구를 적은 500, 앞단 기본 몸통의 504. 문구 없는 500 · 502 · 503 · 4xx 는 거절 그대로다.
    ⚠ 일부러 좁다 — 넓히면 진짜 거절을 되보내 같은 실패에 값을 두 번 치른다. 초 숫자는 안 본다.
    ⚠ 몸통은 전문으로 본다 — 사람 말로 접은 뒤(`_REJECT_SAY_CAP`)에 보면 문구가 잘려 나갈 수 있다.
    """
    if not inside:
        return None
    if status == 504 and FRONT_TIMEOUT_MARK in (body or ""):
        return f"HTTP 504 — {FRONT_TIMEOUT_MARK} (앞단)"
    if status == 500:
        try:
            data = json.loads(body)
        except ValueError:
            return None
        message = str(_frame_seat(data).get("message") or "") if isinstance(data, dict) else ""
        if GATEWAY_WALL_MARK in message:
            return f"HTTP 500 — {_one_line(message)}"
    return None


def _reject_text(status, body, who=None, lead_of=None):
    """HTTP 거부(`status` · 몸통 전문 `body`) → 사람이 읽는 한 줄.

    회사 게이트웨이 갈래(`who` 없음)는 「게이트웨이 HTTP 401 — 메시지 (P001)」다. 봉투 계약은 사내 문서 「에러 코드」 절이 든다 —
    「포맷 wrap, 코드 패스스루」. 겹은 둘이다: `{"error":{…}}`(Messages · Native)와 평평한 `{"code","message"}`(Legacy).
    메시지는 게이트웨이의 한국어 그대로 싣고 코드는 실려 오면 붙인다. 못 읽는 몸통은 원문 머리를 접어 싣는다 — 지어내지 않는다.
    직결 갈래(`who` — 그 갈래의 이름표)는 「<이름표> HTTP 503 — <할 일> (원문: …)」이다 — 공급자의 영어 원문은 카탈로그 낱말이
    아니고, 「게이트웨이」 낱말은 남의 거절을 회사 탓으로 읽게 한다. 할 일 한 줄은 `lead_of(status, 안쪽 dict)` 가 짓고, 없거나
    빈 글이면 원문만 접어 선다.
    """
    try:
        data = json.loads(body)
    except ValueError:
        data = None
    seat = data if isinstance(data, dict) else {}
    if isinstance(seat.get("error"), dict):
        seat = seat["error"]
    msg, code = seat.get("message"), seat.get("code")
    if who is not None:
        said = _one_line((msg if isinstance(msg, str) and msg.strip() else body)[:_REJECT_SAY_CAP])
        if len(said) > _REJECT_TAIL_CAP:
            said = said[:_REJECT_TAIL_CAP].rstrip() + "…"
        lead = lead_of(status, seat) if lead_of else ""
        return f"{who} HTTP {status} — " + (f"{lead} (원문: {said})" if lead else said)
    if not isinstance(msg, str) or not msg.strip():
        return f"게이트웨이 HTTP {status}: {_one_line(body[:_REJECT_SAY_CAP])}"
    return f"게이트웨이 HTTP {status} — {_one_line(msg[:_REJECT_SAY_CAP])}" + (f" ({code})" if code else "")


def _empty_why(text, stop, usage):
    """여문 빈손인가 — 맞으면 사유 한 줄, 아니면 빈 글자.

    판정은 이 부름이 돌려준 셋(글자 · 종료 신호 · 씀씀이) 위에 선다. 「어느 계약이냐」를 안 묻는다 — 0자는 계약을 안 가리는
    상태라, 계약마다 따로 가르면 새 계약을 다는 쪽이 하나를 빠뜨린다. 안 보낸 판(`STOP_DRY_RUN`)은 빈손이 아니고,
    안 온 씀씀이 칸은 0 으로 안 접는다(`_NO_CELL`).
    """
    if (text or "").strip() or stop is None or stop == STOP_DRY_RUN:
        return ""
    seat = usage or {}
    said = " · ".join(f"{k}={seat[k] if k in seat else _NO_CELL}" for k in _EMPTY_CELLS)
    return f"{EMPTY_HANDS} · stop={stop} · {said}"


# ---------- 씀씀이 ----------

def _report_usage(on_usage, usage, on_say=None, prompt_key="input_tokens",
                  read_key="cache_read_input_tokens", write_key="cache_creation_input_tokens",
                  out_key="output_tokens", cache_is_extra=True, think_key=None):
    """씀씀이 하나(`usage`)를 Anthropic 어휘로 맞춰 `on_usage` 로 넘기고, `on_say` 가 있으면 사람이 읽는 한 줄(머리표 없이)도 넘긴다.

    받는 것 — 계약마다 다른 칸 이름(`prompt_key` · `read_key` · `write_key` · `out_key` · `think_key`)과 총 입력을 세는 법
    (`cache_is_extra`). `on_usage` 로 가는 줄은 `{input_tokens, cache_read, cache_write, total_input, output_tokens,
    output_reported, thinking_tokens?}` 다 — 부르는 쪽은 계약을 몰라도 된다.
    ⚠ 총 입력은 계약마다 다르게 센다 — Anthropic 은 `input_tokens` 에서 캐시분을 빼고 보고해 셋을 더해야 봉투 크기가 되고,
      OpenAI · Gemini 는 총량 하나에 캐시 칸이 부분집합이라 더하면 두 번 센다.
    ⚠ 0 판정은 `input_tokens` 가 아니라 합으로 한다 — 캐시가 통째로 걸리면 `input_tokens` 가 0 이라, 그것으로 거르면 가장 잘
      걸린 판이 기록에서 빠진다. 거르려는 것은 게이트웨이가 안 세고 보낸 빈 보고이고, 그것은 캐시 칸도 0 이다.
    한 줄(`on_say`)은 0 이어도 넘긴다. 넘기는 값과 찍는 줄은 다른 축이다 — 조각마다 씀씀이를 싣는 계약이 있어, 찍을지는 부르는 쪽이 고른다.
    기록의 머리표(`[usage]` 따위)는 앱의 기록 어휘라 찍는 쪽이 붙인다.
    """
    if not usage:
        return
    n = int(usage.get(prompt_key) or 0)
    read, write = int(usage.get(read_key) or 0), int(usage.get(write_key) or 0)
    out = int(usage.get(out_key) or 0)
    total = n + read + write if cache_is_extra else n
    think = usage.get(think_key) if think_key else None      # 든 계약만 싣는다 — 없는 계약은 칸이 아예 안 선다
    if on_say:
        on_say(f"in={n} cache_write={write} cache_read={read} total={total} out={out}"
               + (f" think={think}" if isinstance(think, int) else ""))
    if not total or not on_usage:
        return
    row = {"input_tokens": n, "cache_read": read, "cache_write": write,
           "total_input": total,               # 봉투가 실제로 몇 토큰이었나 — 읽는 쪽은 이것만 보면 된다
           "output_tokens": out,               # 이 바퀴가 뱉은 몫 — 이어받기가 걸리면 다음 바퀴에 되실린다
           # 「0 이었다」와 「칸이 안 왔다」를 가른다 — 위 `or 0` 이 둘을 같은 숫자로 접는다.
           # ⚠ 늘 서는 참거짓이다 — 씀씀이는 조각마다 덮어써 합쳐지므로, 없을 때만 세우면 앞 조각의 「안 왔다」가 남는다.
           "output_reported": out_key in usage}
    if isinstance(think, int):
        row["thinking_tokens"] = think        # 기록에 남는 자리는 여기 하나다 — 생각 진행 신호는 흘러가 사라진다
    on_usage(row)


def _oa_usage(on_usage, usage, on_say=None):
    """Responses 씀씀이 → 칸 이름만 갈아 끼워 `_report_usage` 로.

    걸린 캐시는 한 겹 안(`input_tokens_details.cached_tokens`)에 와서 읽을 때 한 번 편다 — 안 펴면 「캐시가 걸렸나」를 못 본다.
    쓰기 칸은 표준에 없는데 이 게이트웨이가 곁에 얹어 준다(비표준) — 안 오는 판은 0 이다. `input_tokens` 가 이미 총량이다.
    """
    if not usage:
        return
    flat = dict(usage)
    inner = flat.get("input_tokens_details") or {}
    flat["cached_tokens"] = inner.get("cached_tokens") or 0
    flat["cache_write_tokens"] = inner.get("cache_write_tokens") or 0
    _report_usage(on_usage, flat, on_say, prompt_key="input_tokens", read_key="cached_tokens",
                  write_key="cache_write_tokens", out_key="output_tokens", cache_is_extra=False)


def _gm_usage(on_usage, meta, on_think=None, on_say=None):
    """Gemini 씀씀이(`meta`) → 칸 이름만 갈아 끼워 `_report_usage` 로, 생각 몫은 `on_think`(누적 추정 토큰)로도.

    `promptTokenCount` 가 이미 총량이고 캐시분(`cachedContentTokenCount`)은 그 부분집합이라 더하지 않는다. 쓰기 칸은 이 계약에 없다.
    ⚠ 사내 문서의 `usageMetadata` 목록에 생각 칸이 없어도 온다 — 있으면 쓰고 없으면 조용하다. 지어내지 않는다.
    """
    _report_usage(on_usage, meta, on_say, prompt_key="promptTokenCount", read_key="cachedContentTokenCount",
                  write_key="_none", out_key="candidatesTokenCount", cache_is_extra=False,
                  think_key="thoughtsTokenCount")
    n = (meta or {}).get("thoughtsTokenCount")
    if on_think and isinstance(n, int):
        on_think(n)


# ---------- SSE 읽기 ----------

def _has_content(ev):
    """이벤트가 받아 둘 것(글자 · 도구 부름 조각)을 싣나 — 계약 셋의 모양이 안 겹쳐 한 손으로 가른다. 생각 조각 · 시작 · 씀씀이는 아니다."""
    kind = ev.get("type")
    if kind == "content_block_delta":                                          # anthropic — 글자 · 부름 인자
        delta = ev.get("delta") or {}
        return bool(delta.get("text") or delta.get("partial_json"))
    if kind == "content_block_start":                                          # anthropic — 부름의 머리
        return (ev.get("content_block") or {}).get("type") == "tool_use"
    if kind in ("response.output_text.delta", "response.function_call_arguments.delta"):    # openai
        return bool(ev.get("delta"))
    if kind == "response.output_item.added":
        return (ev.get("item") or {}).get("type") == "function_call"
    if kind:
        return False
    parts = ((ev.get("candidates") or [{}])[0].get("content") or {}).get("parts") or []     # gemini
    return any((p.get("text") and not p.get("thought")) or p.get("functionCall") for p in parts)


def _is_error_frame(evname, ev):
    """오류 프레임인가 — 사내 `event:error` 줄 · `data:` 에만 실린 `{"type":"error"}` · 종류 칸 없이 `error` 만 실린 Gemini 꼴."""
    return evname == "error" or ev.get("type") == "error" or ("type" not in ev and isinstance(ev.get("error"), dict))


def _stream_exc(ev):
    """받아 둔 것 없이 온 오류 프레임의 기본 예외 — 「게이트웨이 스트림 오류 — 메시지 (코드 · 종류)」."""
    return _frame_exc(ev, CUT_FRAME.format(why=_frame_say(ev)))


def _sse_events(resp, deadline=None, on_cut=None, shape=None, exc_of=None):
    """SSE 응답(`resp`) → JSON 이벤트를 하나씩 내는 생성기 — HTTP 계약 셋이 같이 쓰는 유일한 읽개.

    받는 것 — `deadline`(monotonic 끝 · 넘으면 `CUT_BUDGET` 으로 내려놓는다) · `on_cut`(삼킨 끊김의 사유 한 줄 · 스트림 하나에
    한 번) · `shape`(줄마다 `got(바이트)`, 낸 이벤트마다 `saw(종류)` · 없어도 돈다) · `exc_of`(오류 프레임 → 올릴 예외 · 없으면 `_stream_exc`).

    끊김을 여기서 삼킨다 — 스트림이 열린 뒤의 시간 초과는 머리가 이미 200 으로 나가 깨끗한 HTTP 오류로 올 수 없어, 저쪽은
    TCP 를 닫는다(`_CUT`). 받은 조각은 부르는 쪽 손에 남고 stop 이 빈 채로 돌아가며, 사유는 `on_cut` 으로 오른다. 한 이벤트도
    못 받고 끊겼으면 안 삼킨다 — 이어붙일 것이 없는 진짜 오류라 예외로 올라야 화면에 보인다.
    오류 프레임은 받아 둔 것(`_has_content` — 글자 · 도구 부름 조각)으로 가른다. 받아 둔 것이 있으면 어떤 프레임이든 컷이라 사유를
    올리고 끝난다 — 예외로 올리면 받은 것이 통째로 없어진다. 없으면 `exc_of` 의 예외로 오르고, 시간 초과(벽 문구 포함)는
    `GatewayTimeout` 이라 부르는 쪽이 같은 봉투를 다시 보낸다. 시작 이벤트만 받은 판은 받아 둔 것이 없다.
    쪼개진 봉투를 여민다 — 긴 몸통이 여러 `data:` 줄로 갈려 오면 줄마다 파싱해서는 조각이 조용히 버려진다. 못 여민 조각은 들고
    있다가 다음 조각에 이어 붙이고, 홀로 서는 새 봉투가 오면 깨진 꼬리를 버리고 그것부터 잇는다. 버린 몫은 세어 사유에 싣는다(`CUT_LOST`).
    ⚠ 나가는 문은 다 `bye` 를 지난다 — 안 지나면 버린 조각이 조용히 사라진다.
    """
    got = False               # 이벤트를 하나라도 받았다 — 끊김을 삼킬 자리의 자
    took = False              # 받아 둘 것을 받았다 — 오류 프레임을 컷으로 삼킬 자리의 자
    pend = ""                 # 쪼개진 봉투의 앞 조각 — 여며질 때까지 든다
    lost = 0                  # 못 읽고 버린 글자 수
    evname = ""               # 직전 `event:` 줄 — 사내 `event:error` 프레임용

    def bye(why=""):
        """나가면서 잃은 것을 사유에 실어 한 번 올린다 — 받는 쪽은 첫 사유만 앉히므로 버린 꼬리는 끝난 사유 뒤에 붙인다."""
        n = lost + len(pend)
        if n:
            why = (why + " · " if why else "") + CUT_LOST.format(n=n)
        if why and on_cut:
            on_cut(why)

    try:
        for raw in resp:
            if shape is not None:
                shape.got(len(raw))           # 손에 든 그 자리에서 센다 — 어느 갈래로 빠지든 온 것은 온 것이다
            if deadline is not None and time.monotonic() >= deadline:
                bye(CUT_BUDGET)
                return
            line = raw.decode("utf-8", "replace").rstrip("\r\n")
            if line.lstrip().startswith("event:"):
                evname = line.lstrip()[6:].strip()
                continue
            if not line.lstrip().startswith("data:"):
                continue
            payload = line.lstrip()[5:]
            if payload.startswith(" "):
                payload = payload[1:]
            if payload.strip() == "[DONE]":
                bye()                         # 저쪽이 끝을 말했어도 꼬리가 남으면 잃은 것이다
                return
            try:
                ev = json.loads(pend + payload)
            except ValueError:
                if not (pend and payload.lstrip().startswith("{")):
                    pend += payload
                    continue
                try:
                    ev = json.loads(payload)
                except ValueError:
                    pend += payload
                    continue
                lost += len(pend)
            pend = ""
            if _is_error_frame(evname, ev):
                if took:
                    bye(_frame_why(ev))
                    return
                raise (exc_of or _stream_exc)(ev)
            evname = ""
            got, took = True, took or _has_content(ev)
            if shape is not None:
                shape.saw(ev.get("type"))
            yield ev
        bye()
    except _CUT as exc:
        if not got:
            raise
        bye(_why(exc))
