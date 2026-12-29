"""등록한 에이전트의 자격으로 Microsoft 의 봇 서버(Bot Connector)에 묻고 올린다 — 에이전트가 든 방에 제 이름과 아이콘으로 글이 선다. 무엇을 올리나는 ``agent_activity`` 가 짓는다.

부르는 꼴::

    attached(bot, conv)              # 에이전트가 제 이름으로 올리는 방인가 — 붙여 둔 방이거나 에이전트 자신의 1:1 방. 이 PC 의 기록(``face.json``)만 본다
    face_name(bot)                   # 회사 Teams 에 등록한 이름 — 등록이 다 서지 않았으면 ""
    own_chat(bot, conv)              # 켠 사람과 이 에이전트 둘만의 1:1 방인가
    got = post(bot, conv, activity)  # ``teams_graph.Outcome`` — ``sent`` 면 ``body["id"]`` 가 그 글의 번호다
    got = remove(bot, conv, id)      # 에이전트가 올린 글 하나를 지운다
    app_of(bot)                      # 등록한 앱 번호 — 다시 등록하면 달라진다. 등록 전이면 ""
    gone(got)                        # 서버가 「에이전트가 그 방에 없다」며 거절한 답인가
    conv = open_own(bot, owner)      # 켠 사람(회사 계정 id)과 에이전트의 1:1 방 — 없으면 연다. 못 열었으면 ""
    inside(bot, conv)                # 에이전트가 지금 그 방의 참여자인가 — 서버에 묻는다. 못 물었으면 None
    member_ids(bot, conv)            # 그 방 사람의 회사 계정 id → 봇 서버가 쓰는 id. 못 물었으면 {}

``bot`` 은 전용 에이전트의 id(``agent_clerk_book``)이고, 비서(나의 에이전트)면 "" 이다.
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

import agent_face_key as Y
import agent_settings as S
from teams_graph import WHY_CHARS, Outcome
from teams_rooms import ONE_TO_ONE

BOOK = "face.json"            # 등록한 에이전트의 장부 — 칸은 ``agent_face`` 가 든다
SERVER = "https://smba.trafficmanager.net/apac/v3/conversations"
TOKEN = "https://login.microsoftonline.com/{tenant}/oauth2/v2.0/token"      # 이 회사 전용 앱이라 회사의 주소에서만 받는다
SCOPE = "https://api.botframework.com/.default"
ANSWER_S = 30      # 봇 서버의 답을 기다리는 끝
EARLY_S = 300                 # 토큰이 끝나기 이만큼 앞에서 새로 받는다
BUSY = {412, 429}             # 서버가 받지 않고 미룬 것 — 다시 하라고 문서가 말한다
AWAY = {"BotNotInConversationRoster", "ConversationNotFound"}
_HELD = threading.Lock()
_TOKENS: dict[str, tuple[str, float]] = {}      # 앱 → (토큰, 끝나는 때)


def attached(bot: str, conv: str) -> bool:
    """붙인 단체방이거나 에이전트 자신의 1:1 방이다 — 둘 다 에이전트가 그 방의 참여자라 제 이름으로 올린다."""
    book = S.load(S.of_bot(bot, BOOK), {})
    return bool(book.get("link")) and (conv in book.get("rooms", []) or _own_chat(book, conv))


def face_name(bot: str) -> str:
    book = S.load(S.of_bot(bot, BOOK), {})
    return book.get("name", "") if book.get("link") else ""


def own_chat(bot: str, conv: str) -> bool:
    """켠 사람과 이 에이전트 둘만의 1:1 방인가 — 에이전트를 눌러 연 대화다. 등록이 다 선 에이전트만 그 방을 갖는다."""
    if not ONE_TO_ONE.fullmatch(conv):        # 방마다 불리니 장부를 열기 전에 꼴로 거른다
        return False
    book = S.load(S.of_bot(bot, BOOK), {})
    return bool(book.get("link")) and _own_chat(book, conv)


def _own_chat(book: dict, conv: str) -> bool:
    """1:1 방 열쇠는 두 참여자의 id 이고, 에이전트 쪽 id 는 앱 번호다."""
    one = ONE_TO_ONE.fullmatch(conv)
    return bool(one and book.get("clientId") in one.groups())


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
            return "", Outcome("broken", "에이전트의 앱 번호나 비밀 키가 이 PC 에 없다")
        form = urllib.parse.urlencode({"grant_type": "client_credentials", "client_id": app, "client_secret": secret, "scope": SCOPE}).encode()
        got = _asked(urllib.request.Request(TOKEN.format(tenant=urllib.parse.quote(tenant, safe="")), form))
        token = got.body.get("access_token", "") if got.state == "sent" else ""
        if not token:
            return "", got._replace(state={"unknown": "offline", "offline": "offline", "busy": "busy"}.get(got.state, "broken"))      # 글은 아직 안 나갔다
        _TOKENS[app] = token, time.time() + int(got.body.get("expires_in", 0)) - EARLY_S
        return token, got


def _ask(bot: str, method: str, conv: str, path: str, body: dict | None = None) -> Outcome:
    token, why = _token(bot)
    if not token:
        return why
    data = json.dumps(body).encode() if body is not None else None
    return _asked(urllib.request.Request(f"{SERVER}/{urllib.parse.quote(conv, safe='')}/{path}", data, method=method,
                                         headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"}))


def app_of(bot: str) -> str:
    return S.load(S.of_bot(bot, BOOK), {}).get("clientId", "") if face_name(bot) else ""


def gone(got: Outcome) -> bool:
    return got.body.get("code") in AWAY


def open_own(bot: str, owner: str) -> str:
    """1:1 방의 열쇠는 두 id 를 차례로 이은 것이다. 켠 사람이 에이전트를 아직 안 눌러 봤으면 방이 없어 에이전트가 연다."""
    book = S.load(S.of_bot(bot, BOOK), {})
    app = book.get("clientId", "")
    conv = f"19:{'_'.join(sorted((owner.lower(), app.lower())))}@unq.gbl.spaces"
    if inside(bot, conv):
        return conv
    token, _ = _token(bot)
    if not token:
        return ""
    tenant = urllib.parse.parse_qs(urllib.parse.urlsplit(book.get("link", "")).query).get("appTenantId", [""])[0]
    made = {"isGroup": False, "bot": {"id": f"28:{app}"}, "members": [{"id": owner}], "tenantId": tenant, "channelData": {"tenant": {"id": tenant}}}
    _asked(urllib.request.Request(SERVER, json.dumps(made).encode(), method="POST", headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"}))
    return conv if inside(bot, conv) else ""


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
