"""등록한 에이전트의 자격으로 Microsoft 의 봇 서버(Bot Connector)에 묻고 올린다 — 에이전트가 든 방에 제 이름과 아이콘으로 글이 선다. 무엇을 올리나는 부르는 쪽(스킬 company-teams-agent 의 ``agent_activity``)이 짓는다.

부르는 꼴::

    attached(bot, conv)              # 에이전트가 제 이름으로 올리는 방인가 — 붙여 둔 방이거나 에이전트 자신의 1:1 방. 이 PC 의 기록(``face.json``)만 본다
    face_name(bot)                   # 회사 Teams 에 등록한 이름 — 등록이 다 서지 않았으면 ""
    own_chat(bot, conv)              # 켠 사람과 이 에이전트 둘만의 1:1 방인가
    got = post(bot, conv, activity)  # ``teams_graph.Outcome`` — ``sent`` 면 ``body["id"]`` 가 그 글의 번호다
    got = take_down(conv, id, sender)      # 내 에이전트가 올린 글 하나를 지운다 — 그 방의 어느 에이전트가 올렸나는 여기서 찾는다. ``sender`` 는 그 글의 보낸 이로 선 이름
    ids = here(conv)                 # 그 방에서 제 이름으로 올리는 내 에이전트들
    app_of(bot)                      # 등록한 앱 번호 — 다시 등록하면 달라진다. 등록 전이면 ""
    blocked(got)                     # 서버가 「켠 사람이 이 에이전트를 막았거나 앱을 지웠다」며 거절한 답인가 — 화면에는 안 막힌 것으로 보일 수 있다
    gone(got)                        # 서버가 「에이전트가 그 방에 없다」며 거절한 답인가
    got = open_own(bot, owner)       # 켠 사람(회사 계정 id)과 에이전트의 1:1 방 — 없으면 열어 달라고 한다. state 가 ``there`` 면 ``body["id"]`` 가 방 열쇠, 아니면 why 가 까닭이다
    who = registrant(bot)            # 등록할 때 로그인한 회사 계정 ``{"id", "name"}`` — 장부에 없으면 {}
    inside(bot, conv)                # 에이전트가 지금 그 방의 참여자인가 — 서버에 묻는다. 못 물었으면 None

``bot`` 은 따로 등록한 에이전트의 id 이고, 나의 에이전트면 "" 이다.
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

import teams_bot_key as Y
import teams_folder as D
import teams_graph as G
from teams_graph import WHY_CHARS, Outcome
from teams_rooms import ONE_TO_ONE

BOOK = "face.json"            # 등록한 에이전트의 장부 — 등록하는 쪽(스킬 company-teams-agent 의 ``agent_face``)이 적고 여기서는 읽는다: link · clientId · rooms · name · worn · fitted · owner · chat
SERVER = "https://smba.trafficmanager.net/apac/v3/conversations"
TOKEN = "https://login.microsoftonline.com/{tenant}/oauth2/v2.0/token"      # 이 회사 전용 앱이라 회사의 주소에서만 받는다
SCOPE = "https://api.botframework.com/.default"
ANSWER_S = 30      # 봇 서버의 답을 기다리는 끝
EARLY_S = 300                 # 토큰이 끝나기 이만큼 앞에서 새로 받는다
BUSY = {412, 429}             # 서버가 받지 않고 미룬 것 — 다시 하라고 문서가 말한다
BLOCKED = "MessageWritesBlocked"
AWAY = {"BotNotInConversationRoster", "ConversationNotFound"}
_HELD = threading.Lock()
_TOKENS: dict[str, tuple[str, float]] = {}      # 앱 → (토큰, 끝나는 때)


def attached(bot: str, conv: str) -> bool:
    """붙인 단체방이거나 에이전트 자신의 1:1 방이다 — 둘 다 에이전트가 그 방의 참여자라 제 이름으로 올린다."""
    book = D.load(D.of_bot(bot, BOOK), {})
    return bool(book.get("link")) and (conv in book.get("rooms", []) or _own_chat(book, conv))


def face_name(bot: str) -> str:
    book = D.load(D.of_bot(bot, BOOK), {})
    return book.get("name", "") if book.get("link") else ""


def own_chat(bot: str, conv: str) -> bool:
    """켠 사람과 이 에이전트 둘만의 1:1 방인가 — 에이전트를 눌러 연 대화다. 등록이 다 선 에이전트만 그 방을 갖는다."""
    if not ONE_TO_ONE.fullmatch(conv):        # 방마다 불리니 장부를 열기 전에 꼴로 거른다
        return False
    book = D.load(D.of_bot(bot, BOOK), {})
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
    """서버의 답 — 됐나는 상태 값이 말하므로, 못 읽는 글은 빈 답으로 둔다."""
    try:
        got = json.loads(raw)
    except ValueError:
        return {}
    return got if isinstance(got, dict) else {}


def _refused(status: int, body: dict) -> Outcome:
    problem = body.get("error")
    code, said = (problem.get("code"), problem.get("message")) if isinstance(problem, dict) else (problem, body.get("error_description"))
    if BLOCKED in json.dumps(body):          # 답의 꼴이 여럿이다 — 이 낱말이 글 속의 JSON 에 들어 오기도 한다
        code = BLOCKED
    why = " ".join(str(x) for x in (status, code, said) if x)[:WHY_CHARS]
    state = "busy" if status in BUSY else "refused" if 400 <= status < 500 and status != 408 else "unknown"
    return Outcome(state, why, status, {"code": code})


def _token(bot: str) -> tuple[str, Outcome]:
    """(토큰, 못 받은 까닭) — 받은 것은 끝날 때까지 이 프로세스가 들고 쓴다."""
    book = D.load(D.of_bot(bot, BOOK), {})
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
    return D.load(D.of_bot(bot, BOOK), {}).get("clientId", "") if face_name(bot) else ""


def blocked(got: Outcome) -> bool:
    return got.body.get("code") == BLOCKED


def gone(got: Outcome) -> bool:
    return got.body.get("code") in AWAY


def registrant(bot: str) -> dict:
    return D.load(D.of_bot(bot, BOOK), {}).get("owner", {})


def _own_keys(book: dict, owner: str) -> list[str]:
    """1:1 방의 열쇠일 수 있는 것 — 등록할 때 서버가 댄 것이 있으면 그것뿐이다. 없으면 두 id 를 이은 두 가지다: 어느 id 가 앞에 서는지는 정해진 문서가 없다."""
    chat, app = book.get("chat", ""), book.get("clientId", "").lower()
    return [chat] if _own_chat(book, chat) else [f"19:{a}_{b}@unq.gbl.spaces" for a, b in ((app, owner.lower()), (owner.lower(), app))]


def _own_there(bot: str, keys: list[str]) -> Outcome:
    for conv in keys:
        if (got := _members(bot, conv)).state == "sent":
            return Outcome("there", body={"id": conv})
    return got


def open_own(bot: str, owner: str) -> Outcome:
    """켠 사람이 에이전트를 아직 안 눌러 봤으면 방이 없어 에이전트가 연다. 연 방은 조금 뒤에 서기도 한다 — 기다렸다 다시 부르는 것은 부르는 쪽이 한다."""
    if not owner:
        return Outcome("broken", "켠 사람의 회사 계정을 아직 모른다")
    book = D.load(D.of_bot(bot, BOOK), {})
    app, keys = book.get("clientId", ""), _own_keys(book, owner)
    if (got := _own_there(bot, keys)).state == "there":
        return got
    token, why = _token(bot)
    if not token:
        return why
    tenant = urllib.parse.parse_qs(urllib.parse.urlsplit(book.get("link", "")).query).get("appTenantId", [""])[0]
    made = {"isGroup": False, "bot": {"id": f"28:{app}"}, "members": [{"id": owner}], "tenantId": tenant, "channelData": {"tenant": {"id": tenant}}}
    asked = _asked(urllib.request.Request(SERVER, json.dumps(made).encode(), method="POST", headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"}))
    return _own_there(bot, keys) if asked.state == "sent" else asked


def post(bot: str, conv: str, activity: dict) -> Outcome:
    return _ask(bot, "POST", conv, "activities", activity)


def here(conv: str) -> list[str]:
    return [bot for bot in ("", *(book.parent.name for book in G.home().glob(D.of_bot("*", BOOK)))) if attached(bot, conv)]


def take_down(conv: str, message: int, sender: str) -> Outcome:
    """서버는 올린 에이전트에게만 그 글을 지우게 한다 — 보낸 이의 이름을 쓰는 에이전트부터 묻고, 못 지웠으면(이름을 바꾸기 전의 글 · 키의 기한이 지난 에이전트) 그 방의 나머지에 묻는다."""
    first = None
    for bot in sorted(here(conv), key=lambda bot: not sender.startswith(_names(bot, conv))):
        got = _ask(bot, "DELETE", conv, f"activities/{message}")
        if got.state in ("sent", "unknown"):      # 지웠거나 지웠는지 모른다
            return got
        first = first or got
    return first or Outcome("broken", "그 방에 내 에이전트가 없다")


def _names(bot: str, conv: str) -> tuple[str, ...]:
    """그 방의 글에 보낸 이로 서는 이름 — 이름을 바꾼 뒤에도 방에 다시 붙이기 전까지는 옛 이름이다."""
    book = D.load(D.of_bot(bot, BOOK), {})
    return tuple(filter(None, (book.get("name"), book.get("worn"), book.get("fitted", {}).get(conv, {}).get("name"))))


def _members(bot: str, conv: str) -> Outcome:
    return _ask(bot, "GET", conv, "members")


def inside(bot: str, conv: str) -> bool | None:
    got = _members(bot, conv)
    return True if got.state == "sent" else False if got.body.get("code") in AWAY else None
