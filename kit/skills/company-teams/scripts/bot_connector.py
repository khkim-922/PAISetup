"""등록한 봇의 자격으로 Microsoft 의 봇 서버(Bot Connector)에 묻고 올린다 — 봇이 든 방에 제 이름과 아이콘으로 글이 선다. 무엇을 올리나는 ``bot_activity`` 가 짓는다.

부르는 꼴::

    attached(bot, conv)              # 이 방에 봇을 붙여 두었나 — 이 PC 의 기록(``face.json``)만 본다
    got = post(bot, conv, activity)  # ``teams_graph.Outcome`` — ``sent`` 면 ``body["id"]`` 가 그 글의 번호다
    got = remove(bot, conv, id)      # 봇이 올린 글 하나를 지운다
    inside(bot, conv)                # 봇이 지금 그 방의 참여자인가 — 서버에 묻는다. 못 물었으면 None
    member_ids(bot, conv)            # 그 방 사람의 회사 계정 id → 봇 서버가 쓰는 id. 못 물었으면 {}

``bot`` 은 전용 봇의 id(``bot_clerk_book``)이고, 비서(척척박사)면 "" 이다.
``state`` 는 ``teams_graph`` 의 낱말 그대로다 — ``unknown`` 이면 갔는지 모르니 다시 보내지 않는다. 비밀 키와 받은 토큰은 찍지도 적지도 않는다.
"""

from __future__ import annotations

import http.client
import json
import threading
import time
import urllib.error
import urllib.parse
import urllib.request

import bot_face_key as Y
import bot_settings as S
from teams_graph import WHY_CHARS, Outcome

BOOK = "face.json"            # 등록한 봇의 장부 — 칸은 ``bot_face`` 가 든다
SERVER = "https://smba.trafficmanager.net/apac/v3/conversations"
TOKEN = "https://login.microsoftonline.com/{tenant}/oauth2/v2.0/token"      # 이 회사 전용 앱이라 회사의 주소에서만 받는다
SCOPE = "https://api.botframework.com/.default"
ANSWER_S = 30
EARLY_S = 300                 # 토큰이 끝나기 이만큼 앞에서 새로 받는다
BUSY = {412, 429}             # 서버가 받지 않고 미룬 것 — 다시 하라고 문서가 말한다
AWAY = {"BotNotInConversationRoster", "ConversationNotFound"}
_HELD = threading.Lock()
_TOKENS: dict[str, tuple[str, float]] = {}      # 앱 → (토큰, 끝나는 때)


def attached(bot: str, conv: str) -> bool:
    book = S.load(S.of_bot(bot, BOOK), {})
    return bool(book.get("link")) and conv in book.get("rooms", [])


def _asked(request: urllib.request.Request) -> Outcome:
    """요청 하나 — 나가지 못한 것(``offline``)과 나간 뒤 답을 못 본 것(``unknown``)을 가른다."""
    try:
        with urllib.request.urlopen(request, timeout=ANSWER_S) as got:
            return Outcome("sent", status=got.status, body=_read(got.read()))
    except urllib.error.HTTPError as e:
        return _refused(e.code, _read(_rest(e)))
    except urllib.error.URLError as e:             # 붙거나 보내는 사이에 멈췄다
        return Outcome("offline", str(e.reason)[:WHY_CHARS])
    except (OSError, http.client.HTTPException) as e:
        return Outcome("unknown", type(e).__name__)


def _rest(e: urllib.error.HTTPError) -> bytes:
    try:
        return e.read()
    except (OSError, http.client.HTTPException):
        return b""


def _read(raw: bytes) -> dict:
    """서버의 답 — 됐나는 상태 값이 말하므로, 못 읽는 글은 빈 답으로 둔다. 줄지어 온 답은 ``rows`` 에 든다."""
    try:
        got = json.loads(raw)
    except ValueError:
        return {}
    return got if isinstance(got, dict) else {"rows": got}


def _refused(status: int, body: dict) -> Outcome:
    problem = body.get("error")
    code, said = (problem.get("code"), problem.get("message")) if isinstance(problem, dict) else (problem, body.get("error_description"))
    why = " ".join(str(x) for x in (status, code, said) if x)[:WHY_CHARS]
    state = "busy" if status in BUSY else "refused" if 400 <= status < 500 and status != 408 else "unknown"
    return Outcome(state, why, status, {"code": code})


def _token(bot: str) -> tuple[str, Outcome]:
    """(토큰, 못 받은 까닭) — 받은 것은 끝날 때까지 이 프로세스가 들고 쓴다."""
    book = S.load(S.of_bot(bot, BOOK), {})
    app = book.get("clientId", "")
    with _HELD:
        token, until = _TOKENS.get(app, ("", 0.0))
        if time.time() < until:
            return token, Outcome("ok")
        tenant = urllib.parse.parse_qs(urllib.parse.urlsplit(book.get("link", "")).query).get("appTenantId", [""])[0]
        secret = Y.unlock(bot)
        if not (app and tenant and secret):
            return "", Outcome("broken", "봇의 앱 번호나 비밀 키가 이 PC 에 없다")
        form = urllib.parse.urlencode({"grant_type": "client_credentials", "client_id": app, "client_secret": secret, "scope": SCOPE}).encode()
        got = _asked(urllib.request.Request(TOKEN.format(tenant=urllib.parse.quote(tenant, safe="")), form))
        token = got.body.get("access_token", "") if got.state == "sent" else ""
        if not token:
            return "", got._replace(state="broken")
        _TOKENS[app] = token, time.time() + int(got.body.get("expires_in", 0)) - EARLY_S
        return token, got


def _ask(bot: str, method: str, conv: str, path: str, body: dict | None = None) -> Outcome:
    token, why = _token(bot)
    if not token:
        return why
    data = json.dumps(body).encode() if body is not None else None
    return _asked(urllib.request.Request(f"{SERVER}/{urllib.parse.quote(conv, safe='')}/{path}", data, method=method,
                                         headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"}))


def post(bot: str, conv: str, activity: dict) -> Outcome:
    return _ask(bot, "POST", conv, "activities", activity)


def remove(bot: str, conv: str, message: int) -> Outcome:
    return _ask(bot, "DELETE", conv, f"activities/{message}")


def inside(bot: str, conv: str) -> bool | None:
    got = _ask(bot, "GET", conv, "members")
    return True if got.state == "sent" else False if got.body.get("code") in AWAY else None


def member_ids(bot: str, conv: str) -> dict[str, str]:
    rows = _ask(bot, "GET", conv, "members").body.get("rows", [])
    return {who.lower(): row["id"] for row in rows if (who := row.get("objectId") or row.get("aadObjectId")) and row.get("id")}
