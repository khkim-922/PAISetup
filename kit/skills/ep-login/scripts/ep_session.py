"""회사 스킬이 사내 서버에 묻는 길을 댄다 — 있는 세션 파일로 먼저 묻고 거절되면 새로 받아 한 번 더 하기, 세션을 받는 시한, 한 서버에 한꺼번에 보내는 수와 쉬는 사이를 지키기(값은 `server_pace.toml`), 서버가 거절 · 끊김 · 시한 넘김
가운데 무엇인지 가르기, 답 하나의 크기가 여기 있고, 사람에게 하는 다음 걸음의 말은 `ep_command` 가 든다. 사내 앱 스킬의 얇은 명령과 앱 손이 이 폴더를 ``sys.path`` 에 넣고 싣는다. 손 돌리기(``attach`` ·
``session_first``) · 세션 파일 → 쿠키 통(``load_jar``) · 프록시 없이 리다이렉트를 안 따르는 ``opener`` · 앱 손의 예외 셋(``AppError`` · ``SessionMissing`` · ``SessionExpired``) ·
앱 요청 하나가 못 선 까닭(넘김 · 거절 · HTTP 오류 · 못 닿음)을 그 앱의 예외와 말로 옮기기(``app_answer`` · 말의 표 ``Refusals``) · SSO 넘김 화면의 숨은 칸(``sso_form`` · 받기와 끊긴 세션 가름까지
``sso_fields``) · 제 앱 쿠키를 홈에 받아 두는 앱 손의 바탕(``AppSession``) · 이름 견주기 꼴(``squash``) · node 손 돌리기 (``run_hand``) · 이 로그온에 평소 EP 로그인이
섰나(``ordinary_login`` — 창을 안 연다) · 사내 화면 하나를 쓰던 로그인으로 접은 창에 여는 동안 그 화면이 PC 프로그램과 하는 말 듣기(``LinkWindow``) · 평소 Edge 창의 앞 탭 주소에 글자 하나가 든 창 수(``ordinary_fronts`` — 수만 받는다) · 사람에게 주소 하나 띄우기(``open_for_person`` — 세션이 사는 포트
Edge, 없으면 평소 Edge) · 회사 자리 값(``places.json`` → ``DOMINO_SERVER`` · ``ECM_URL`` · ``ECM_MAIN_PAGE`` · ``SSO_PAGES`` · ``SSO_HANDOVER``) · 서버마다 요청의
줄(``Pace`` — 자리 수 · 기다림 · 간격은 곁의 ``server_pace.toml``) · 대화에 내는 답 하나의 크기(``OUT_BYTES``)를 든다. 얇은 명령의 뼈대는 곁의 ``ep_command.py`` 가 든다. 파일부터 도는 바퀴 · 리다이렉트를
안 따르는 까닭 · 쿠키 통이 무엇을 싣나는 ``references/DESIGN.md`` 가 든다.

어떻게 부르나::

    import ep_session

    got = ep_session.attach()                       # domino — 메일 · 일정
    got = ep_session.attach(("ecm",))                # ECM 만 — Domino 는 안 가린다
    got = ep_session.attach(("domino", "ecm"))       # 둘 다 꼭 서야 할 때
    got = ep_session.attach(env={"MAILBOX_URL": url})   # 손에 더 줄 환경변수
    if got.usable:                                   # 0 · 또는 2 인데 남은 파일이 있다 — 그 파일로 서버에 물어 본다
        session = got.file

    result = ep_session.session_first(work, expired=(SessionExpired,))   # 파일부터 · 거절되면 손을 띄워 한 번 더
    result = ep_session.session_first(work, expired=(SessionExpired,), file_first=False)   # 바꾸는 일 — 늘 손부터 · 한 번
    # 손이 못 서면 NoSession(got) — got.code 를 제 종료 값으로 옮긴다. 둘째 판의 expired 는 그대로 올라온다

    jar = ep_session.load_jar(session, missing=SessionMissing)   # 세션 파일 → 쿠키 통 · 없거나 못 읽거나 비었으면 그 앱의 예외로
    try:
        ep_session.opener(jar).open(url)                          # 쿠키 통을 싣고 · 프록시 없이 · 리다이렉트는 안 따라간다(jar 없이도 된다)
    except ep_session.Redirected as exc:                          # exc.location — 넘기려던 주소
        raise SessionExpired(...) from exc
    form = ep_session.sso_fields(lambda: app.get(SSO_PAGE), SessionExpired, AppError)   # 받기까지 — 끊긴 세션 · 못 닿음은 그 앱의 예외로
    class App(ep_session.AppSession): ...                         # 클래스 값과 enter(form) · alive() 만 짓고 — got = App(file).again(send, accepted)
    raw = app.request(UA, app.jar, url, body, timeout=60, where="그 앱 화면")   # 앱 쿠키 앱의 요청 하나 — HTTP 오류 · 못 닿음은 where 를 단 AppError
    raw = ep_session.app_answer(lambda: op.open(req).read(), REFUSALS, SessionExpired, AppError)   # 그 밖의 앱 — 못 선 까닭을 그 앱의 말(Refusals)로

    ep_session.squash("안전 · 환경(포항)")                         # → "안전환경포항" — 이름 · 낱말을 견줄 때 양쪽에 댄다
    try:
        ran = ep_session.run_hand(script, ["save", ...], env={...}, timeout=초)   # node 손 한 판 — ran.code · ran.answer · ran.said
    except ep_session.NoNode: ...                                 # node 가 없다
    except ep_session.TimedOut: ...                               # 시한을 넘겼다 — 어느 종료 값 · 말로 옮길지는 부르는 쪽이 든다

무엇을 내나 — ``Attached(code, file, said)``. ``code`` 는 손의 종료 값(``OK`` 0 · ``TOOL`` 1 · ``NO_EDGE`` 2 · ``NOT_LOGGED_IN`` 3 ·
``ECM_HANDOFF`` 4 — 그 뜻은 ``edge_session.js`` 머리말. 4 는 ``ecm`` 을 준 부름에서만 나고, 로그인은 섰으니 사람에게 다시 로그인을
청하지 말고 스킬 ep-login 을 가리킨다 — 그 입구가 탭을 잠깐 여는 갈래(``--ecm-tab``)까지 돈다), ``file`` 은 표준 출력 끝 줄의 절대 경로가 있는 파일일 때만, ``said`` 는 손의 말(표준 오류 ·
없으면 표준 출력)이다. 손 · node 가 없거나 시한을 넘기면 돌리지 않고 ``TOOL`` 과 그 까닭을 낸다 — 예외는 안 낸다.
0 인데 끝 줄이 있는 파일의 절대 경로가 아니면 ``file`` 이 None 이다 — 부르는 쪽이 도구 고장으로 읽는다.

손의 자리 — 이 파일 곁의 ``edge_session.js``. 검사가 대역을 세울 때만 환경변수 ``EP_SESSION_HAND`` 가 그 자리를 바꾼다.
"""

from __future__ import annotations

import contextlib
import dataclasses
import html
import http.cookiejar
import importlib.util
import io
import json
import os
import pathlib
import queue
import re
import shutil
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.parse
import urllib.request

HAND = pathlib.Path(__file__).resolve().with_name("edge_session.js")
HAND_ENV = "EP_SESSION_HAND"
# 받는 손이 평소 Edge 쿠키로 못 선 까닭 줄의 머리 — 그 손의 줄(``const ORDINARY_FELL``)에서 읽는다(옮겨 적으면 한쪽만 바뀐 날 까닭 줄을 말없이 놓친다).
# 싣는 때가 아니라 쓸 때 읽는다(``ordinary_fell``) — 손이 없거나 그 줄이 바뀐 판에 이 모듈을 싣는 회사 손이 다 죽지 않게
FELL_IN_HAND = re.compile(r"^const ORDINARY_FELL = '([^']+)';", re.MULTILINE)
UNREAD = "못 읽었다("   # 그 까닭 줄이 「평소 Edge 의 쿠키를 못 읽었다」임을 대는 글 — 원본 ep_exit.js 의 SAID.UNREAD 의 거울(함께 고친다)
UNANSWERED = "사내 서버가 답하지 않았다"   # 로그인이 끊겼는지 모르는 끝의 말 — 원본 ep_exit.js 의 SAID.UNANSWERED 의 거울(함께 고친다)
STEP_MARK = "다음: "   # 손의 말이 제 다음 걸음을 든다는 표 — 그 뒤에 다른 걸음을 덧붙이지 않는다
# 회사 자리 값 — 받는 손(edge_session.js)과 같은 파일을 읽는다. 형제 스킬의 파이썬 손은 아래 이름으로 받는다
PLACES_FILE = "places.json"
PLACES = json.loads(pathlib.Path(__file__).resolve().with_name(PLACES_FILE).read_text(encoding="utf-8"))
DOMINO_SERVER = PLACES["domino_server"]            # 메일(Domino) 서버 — 묻는 한 곳. 사람마다의 메일 파일 서버는 그 첫 화면이 댄다
ECM_URL = PLACES["ecm"]                            # ECM 주소 — 맥락(``…/ECM``)까지
ECM_MAIN_PAGE = PLACES["ecm_main_page"]            # ECM 메인 화면 — ``ECM_URL`` 뒤에 붙는 자리
SSO_PAGES = PLACES["sso_pages"]                    # 회사 SSO 의 화면 자리 — 넘김 화면 · 로그인 화면이 그 아래 선다
SSO_HANDOVER = f"{SSO_PAGES}/redirectSMSP.jsp"     # 앱 손이 토큰 칸을 받는 SSO 넘김 화면 — ``?redir_url=<앱 주소>`` 를 붙여 연다
HANDOVER_TIMEOUT_SECONDS = 60                      # ``AppSession`` 이 SSO 넘김 화면 하나를 기다리는 시한
APP_SESSION_FILE = "session.json"                  # ``AppSession`` 이 홈 아래 앱 폴더에 받아 두는 {cookies, user, at}
PROXIES = {}                                       # opener 들이 쓰는 프록시 — 없다. 사내 앱은 PC 의 프록시 설정을 안 거친다
OK, TOOL, NO_EDGE, NOT_LOGGED_IN, ECM_HANDOFF = 0, 1, 2, 3, 4   # 받는 손의 종료 값 — 원본 ep_exit.js 의 EXIT 를 손으로 든 거울(node 를 못 싣는다 · 함께 고친다)
TIMEOUT_SECONDS = 180                              # 세션 받기 한 판을 기다리는 시한(초)
# 사내 앱 스킬의 얇은 명령이 대화에 내는 답 하나의 크기(바이트) — 대화 도구가 긴 출력을 잘라 싣는 한도 아래에 둔다. 넘친 답은
# 종료 0 이라 아무도 모른다(한도와 까닭은 references/DESIGN.md 「답 하나의 크기」)
OUT_BYTES = 24000  # 명령의 답 하나가 넘지 않는 크기(바이트)
SQUASHED = re.compile(r"[\s·ㆍ()\[\]]+")            # 이름을 견줄 때 안 보는 글자 — 빈칸 · 가운뎃점(두 꼴) · 둥근 괄호 · 대괄호
INPUT_TAG = re.compile(r"<input[^>]*>", re.IGNORECASE)
INPUT_NAME = re.compile(r'name\s*=\s*["\']([^"\']+)', re.IGNORECASE)
INPUT_VALUE = re.compile(r'value\s*=\s*["\']([^"\']*)', re.IGNORECASE)
SSO_FIELDS = ("ssoToken", "websealType", "domainName", "serverName", "LANG", "TIMEZONE")   # 넘김 화면이 내는 칸 — 앱의 SSO 필터가 읽는다
PLAIN_UA = "Mozilla/5.0"                          # 앱 손이 사내 앱(결재 · 게시판 · 사규 · 사람찾기)에 내는 가장 짧은 브라우저 UA
URI_COMPONENT_SAFE = "!*'()"                       # 화면의 encodeURIComponent 가 안 싸는 글자(quote 가 늘 두는 「-_.~」 밖) — quote(값, safe=이것)
SAID_TAIL = 300                                    # 손이 답 없이 졌을 때 표준 오류에서 읽는 끝 글자 수 — 사람에게 전할 한두 줄


@dataclasses.dataclass(frozen=True)
class Attached:
    """받는 손을 한 번 돌린 결과 — 손의 종료 값(code) · 손이 쓴 세션 파일(file · 없으면 None) · 손의 말(said)."""
    code: int
    file: pathlib.Path | None
    said: str

    @property
    def fell(self) -> str:
        """손이 평소 Edge 쿠키로 못 선 까닭 한 줄(「평소 Edge 쿠키로 못 섰다 — …」) — 손이 그 줄을 안 냈거나 그 머리를 못 읽었으면 빈 글자."""
        head = ordinary_fell() if self.said else ""
        return next((line for line in map(str.strip, reversed(self.said.splitlines())) if line.startswith(head)), "") if head else ""

    @property
    def lost(self) -> bool:
        """쓰던 로그인이 끊겼다고 말할 수 있나. 평소 Edge 의 쿠키를 못 읽었거나(``UNREAD``) 서버가 답이 없던(``UNANSWERED``) 판은 종료 값이 같아도
        모르는 것이다 — 끊겼다고 하면 다음 걸음의 새 로그인이 산 로그인을 끊는다."""
        return self.code in (NO_EDGE, NOT_LOGGED_IN) and UNREAD not in self.fell and UNANSWERED not in self.said

    @property
    def usable(self) -> bool:
        """손이 쓴 파일(0)이거나, Edge 에 못 붙었지만 남은 파일이 있다(2) — 서버가 받나는 부르는 쪽이 그 파일로 가린다."""
        return self.file is not None and self.code in (OK, NO_EDGE)


def ordinary_fell() -> str:
    """받는 손(``HAND``)의 「평소 Edge 쿠키로 못 섰다」 줄의 머리 — 손이 없거나 그 줄을 못 찾으면 빈 글자."""
    try:
        found = FELL_IN_HAND.search(HAND.read_text(encoding="utf-8"))
    except OSError:
        return ""
    return found.group(1) if found else ""


def hand_path() -> pathlib.Path:
    """받는 손(``edge_session.js``)의 자리 — ``EP_SESSION_HAND`` 이 있으면 그 값, 없으면 이 파일 곁."""
    return pathlib.Path(os.environ.get(HAND_ENV, "").strip() or HAND)


def session_path() -> pathlib.Path | None:
    """받는 손이 쓰는 세션 파일의 자리 — 원본 ``session_file.js`` 의 ``sessionPath`` 와 같은 차례(``MAILBOX_COOKIES`` → 손 곁 ``places.json`` 의
    기본 자리)를 손으로 든 거울이다(node 를 못 싣는다 · 함께 고친다). 파일이 있는지는
    안 본다. 손 곁에 그 값이 없으면(검사의 대역 손) None."""
    raw = os.environ.get("MAILBOX_COOKIES", "").strip()
    if not raw:
        try:
            raw = json.loads(hand_path().with_name(PLACES_FILE).read_text(encoding="utf-8")).get("session_file") or ""
        except (OSError, ValueError, AttributeError):
            raw = ""
        if not raw:
            return None
    return pathlib.Path(os.path.expanduser(raw))


def known_file() -> pathlib.Path | None:
    """받는 손을 안 띄우고 세션 파일을 낸다 — ``session_path`` 의 자리에 파일이 있을 때만, 없으면 None."""
    path = session_path()
    return path if path is not None and path.is_file() else None


class AppError(Exception):
    """앱 손이 낸 실패 — 앱이 거절했거나 답이 꼴이 아니거나 앱에 못 닿았다. ``ep_command.finish`` 는 앱 손 모듈의 이 이름과 아래 두
    이름으로 종료 값을 가린다(이것 1 · 아래 둘 3) — 손은 이 셋을 실어 쓰거나, 칸을 더 든 제 예외를 같은 이름으로 둔다."""


class SessionMissing(AppError):
    """세션 파일이 없거나 · 못 읽거나 · 쿠키가 없다 — 받는 손(스킬 ep-login)을 부를 자리다. ``load_jar`` 의 기본 예외다."""


class SessionExpired(AppError):
    """사내 세션이 끊겼거나 앱이 안 들였다 — 받는 손을 다시 부를 자리다."""


def _lasting_until(raw) -> float | None:
    """만료 칸을 시각으로 — 수가 아니거나(``None`` · 글자 · 참거짓) 음수면 None(세션 쿠키), 그 밖은 그 시각."""
    if isinstance(raw, bool) or not isinstance(raw, (int, float)) or raw < 0:
        return None
    return float(raw)


def load_jar(path, *, missing: type[Exception] = SessionMissing) -> http.cookiejar.CookieJar:
    """세션 파일(``{"cookies": [...]}``)을 쿠키 통으로 낸다. 파일이 없거나 · JSON 으로 못 읽거나 · 실을
    쿠키가 하나도 없으면 ``missing``(부르는 앱 손의 「세션 없음」 예외)을 그 까닭과 함께 낸다 — 까닭만 든다. 다음 걸음(ep-login)은 그
    예외를 종료 3 으로 옮기는 자리가 한 번 붙인다. 파일을 바꾸지 않는다. 줄마다 싣는 법은 ``_put_cookies`` 가 든다."""
    path = pathlib.Path(path).expanduser()
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError as exc:
        raise missing(f"세션 파일이 없다: {path}") from exc
    except (OSError, ValueError) as exc:
        raise missing(f"세션 파일을 못 읽었다({type(exc).__name__}): {path}") from exc
    cookies = data.get("cookies") if isinstance(data, dict) else None
    if not isinstance(cookies, list) or not cookies:
        raise missing(f"세션 파일에 쿠키가 없다: {path}")
    return _put_cookies(http.cookiejar.CookieJar(), cookies)


def _put_cookies(jar: http.cookiejar.CookieJar, items) -> http.cookiejar.CookieJar:
    """쿠키 줄(``name`` · ``value`` · ``domain`` · ``path`` · ``secure`` · ``expires``)을 ``jar`` 에 싣고 그 통을 낸다. 만료 칸이 수가 아니거나
    음수면 세션 쿠키로 싣고, 지난 시각이면 버리고, 이름 · 도메인이 없는 줄은 건너뛴다."""
    now = time.time()
    for item in items:
        if not isinstance(item, dict) or not item.get("domain") or not item.get("name"):
            continue
        until = _lasting_until(item.get("expires"))
        if until is not None and until < now:
            continue
        domain = str(item["domain"])
        jar.set_cookie(http.cookiejar.Cookie(
            version=0, name=str(item["name"]), value=str(item.get("value", "")), port=None, port_specified=False,
            domain=domain, domain_specified=True, domain_initial_dot=domain.startswith("."),
            path=str(item.get("path") or "/"), path_specified=True, secure=bool(item.get("secure")),
            expires=None if until is None else int(until), discard=until is None,
            comment=None, comment_url=None, rest={}))
    return jar


def keep(path: pathlib.Path, data: dict) -> str:
    """``data`` 를 JSON 으로 ``path`` 에 남긴다 — 곁의 임시 파일에 다 쓴 뒤 바꿔 끼워, 도중에 죽어도 반쯤 쓴 파일이 안 남는다.
    내는 것은 못 남긴 까닭이다(남겼으면 빈 글자). 못 남겨도(권한 · 디스크 · 다른 프로세스가 그 파일을 쥠 · UTF-8 로 못 쓰는 글자) 예외를 안 올린다 —
    받아 둔 것은 다음 판을 빠르게 할 뿐이라, 못 남겼다고 방금 받은 답을 잃으면 안 된다."""
    temp = path.with_suffix(f".{os.getpid()}.tmp")
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        temp.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
        temp.replace(path)
    except (OSError, ValueError) as exc:
        try:
            temp.unlink(missing_ok=True)           # 못 바꿔 끼운 임시 파일을 남기지 않는다
        except OSError:
            pass
        return f"{type(exc).__name__}: {exc}"
    return ""


class Redirected(Exception):
    """``opener`` 가 리다이렉트를 따라가지 않고 멈췄다 — ``location`` 은 넘기려던 주소."""

    def __init__(self, location: str):
        super().__init__(location)
        self.location = location


class NoRedirect(urllib.request.HTTPRedirectHandler):
    """리다이렉트를 따라가지 않고 ``Redirected`` 를 낸다 — 따라가면 세션 쿠키가 SSO 에 실린다."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        """넘김을 따라가지 않는다 — 넘기려던 주소를 들고 ``Redirected`` 를 낸다."""
        raise Redirected(newurl)


def opener(jar: http.cookiejar.CookieJar | None = None) -> urllib.request.OpenerDirector:
    """``jar`` 를 싣고(주면) 프록시 없이 묻고 리다이렉트는 안 따라가는 opener — 3xx 를 만나면 ``Redirected``. 3xx 의 ``Location``
    을 성공 신호로 읽는 앱은 이 opener 대신 제 처리기를 둔다."""
    handlers = [urllib.request.HTTPCookieProcessor(jar)] if jar is not None else []
    return urllib.request.build_opener(urllib.request.ProxyHandler(PROXIES), *handlers, NoRedirect())


@dataclasses.dataclass(frozen=True)
class Refusals:
    """앱이 요청 하나를 못 받은 꼴마다 그 앱이 사람에게 할 말 — ``app_answer`` 가 칸을 채운다. 넘김(``moved`` — ``{location}``)과 401 ·
    403(``denied`` — ``{code}``)은 끊긴 세션이고, 비우면 넘김은 그대로 올라가고 401 · 403 은 다른 HTTP 오류와 같다. 그 밖의 HTTP 오류
    (``http`` — ``{code}`` · ``{reason}`` · ``{url}``)는 서버가 답한 것이고 못 닿음(``unreachable`` — ``{exc}`` · ``{kind}``)은 답이 없는
    것이라 둘은 앱 오류의 다른 말이다. 부르는 쪽이 준 칸(``where`` 따위)도 함께 채운다."""
    http: str
    unreachable: str
    moved: str = ""
    denied: str = ""


def app_answer(send, said: Refusals, expired: type[Exception], failed: type[Exception], **more):
    """``send()`` 의 답 — 앱 요청 하나가 못 선 까닭을 그 앱의 예외와 말(``said`` · ``more`` 의 칸)로 옮긴다: 넘김 · 401 · 403 은
    ``expired``, 그 밖의 HTTP 오류와 못 닿음은 ``failed``. 시한 넘김의 ``failed`` 에는 표지(``slow``)를 단다. 앱의 거절 글(200 답)은 그대로 낸다 — 읽는 것은 부르는 쪽이다."""
    try:
        return send()
    except Redirected as exc:
        if not said.moved:
            raise
        raise expired(said.moved.format(location=exc.location, **more)) from exc
    except urllib.error.HTTPError as exc:
        if said.denied and exc.code in (401, 403):
            raise expired(said.denied.format(code=exc.code, **more)) from exc
        raise failed(said.http.format(code=exc.code, reason=exc.reason, url=exc.url, **more)) from exc
    except (urllib.error.URLError, OSError) as exc:
        err = failed(said.unreachable.format(exc=exc, kind=type(exc).__name__, **more))
        err.slow = timed_out(exc)
        raise err from exc


def timed_out(exc: BaseException) -> bool:
    """못 닿음이 시한 넘김인가 — ``urlopen`` 은 시한 넘김을 그대로도, ``URLError`` 의 까닭으로도 올린다. 제 opener 로 앱에 묻는 손(화면 파일
    받기 따위)도 이것으로 ``slow`` 표지를 단다."""
    return isinstance(exc, TimeoutError) or isinstance(getattr(exc, "reason", None), TimeoutError)


def slow(exc: BaseException) -> bool:
    """앱이 시한 안에 답하지 않아 난 실패인가(``app_answer`` 가 단 표지) — 세션은 살았을 수 있고 서버가 느린 것이라, 다시 로그인할 일이
    아니다. 읽기는 다시 보내도 되고 쓰기는 들어갔을 수 있다."""
    return bool(getattr(exc, "slow", False))


def _data_home():
    """곁의 ``data_root.data_home`` — 이 파일을 경로로 실은 쪽(검사)은 이 폴더가 ``sys.path`` 에 없어 곁에서 바로 싣는다."""
    spec = importlib.util.spec_from_file_location("data_root", pathlib.Path(__file__).resolve().with_name("data_root.py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.data_home


PACE_FILE = "server_pace.toml"   # 서버마다의 줄 — 자리 수 · 기다림 · 간격. 이 파일 곁에 산다. 이름이 없으면 그 파일의 ``[default]``
PACE_KEYS = {"slots": int, "wait_s": (int, float), "gap_s": (int, float)}   # 그 파일의 열쇠와 꼴
PACE_POLL_SECONDS = 0.2     # 줄이 비었나 다시 보는 사이
PACE_REST = 0.5             # 앞 답에 걸린 초의 이 배만큼 쉰다 — 서버가 느려질수록 물러선다
PACE_REST_MOST = 30.0       # 그 쉼의 끝 — 시한에 걸린 요청 하나가 그 PC 의 줄 전부를 멈추지 않게


def pace_of(name: str) -> dict:
    """서버 이름 하나의 줄(``slots`` · ``wait_s`` · ``gap_s``) — ``PACE_FILE`` 의 ``[default]`` 위에 그 이름의 칸을 얹는다. 모르는 열쇠 · 꼴이
    틀린 값 · 1 보다 작은 자리 수는 ``ValueError`` — 줄을 짐작으로 넓히지 않는다."""
    import tomllib
    table = tomllib.loads(pathlib.Path(__file__).resolve().with_name(PACE_FILE).read_text(encoding="utf-8"))
    got = {}
    for part in (table.get("default", {}), table.get(name, {})):
        if not isinstance(part, dict):
            raise ValueError(f"{PACE_FILE} 의 {name!r} 줄이 표가 아니다: {part!r} — [이름] 아래에 열쇠를 적는다")
        for key, value in part.items():
            if key not in PACE_KEYS or isinstance(value, bool) or not isinstance(value, PACE_KEYS[key]):
                raise ValueError(f"{PACE_FILE} 의 {name!r} 줄에 모르는 열쇠나 꼴이 틀린 값이 있다: {key} = {value!r}")
            got[key] = value
    missing = set(PACE_KEYS) - set(got)
    if missing or got["slots"] < 1 or got["wait_s"] <= 0 or got["gap_s"] < 0:
        raise ValueError(f"{PACE_FILE} 의 {name!r} 줄이 안 선다 — 빠진 열쇠 {sorted(missing)} · 자리 수는 1 이상 · 기다림은 0 초 넘게 · 간격은 0 이상: {got}")
    return got


class ServerBusy(AppError):
    """같은 PC 의 다른 명령(다른 에이전트 · 배경 받기)이 그 서버에 요청을 오래 보내는 중이다 — 서버에 아무것도 안 보냈다. 말에 다음 걸음이
    든다(``ep_command`` 가 도구 고장의 걸음을 덧붙이지 않는다)."""


class Pace:
    """한 서버에 보내는 요청의 줄 — 이 PC 의 모든 명령 · 에이전트가 서버 이름(``name``)마다 한 줄을 지난다(``with pace:`` 로 요청을 감싼다).
    여럿이 함께 쓰는 운영 서버에 에이전트 여럿이 동시에 요청을 쏟아 서버를 멈출 뻔한 일이 났다 — 프로세스 안의 간격은 띄운 명령 수만큼 겹친다.
    줄의 값(자리 수 · 기다림 · 간격)은 서버마다 ``PACE_FILE`` 이 든다(``pace_of``) — 운영 MES · 품질관리는 한 번에 하나, 분석계는 자리가 더 있다.

    - 자리 수만큼 — 자리마다 OS 파일 잠금 하나라, 요청이 답을 받기까지 그 자리에 다른 요청이 안 든다. 자리가 다 찼으면 같은 서버에 더 안
      나간다. 명령이 죽으면 OS 가 푼다. 자리가 하나면 잠금 파일도 하나(``<이름>.lock``)다 — 둘째 자리부터 ``<이름>.<번호>.lock``
    - 쉬는 사이 — 자리마다 앞 요청의 답이 온 뒤 ``gap`` 초와 앞 답에 걸린 초의 ``rest`` 배(``PACE_REST_MOST`` 까지) 가운데 긴 쪽이 지나야 다음을
      보낸다. 자리가 여럿이면 이 명령의 앞 답에서도 같은 사이를 지킨다 — 자리 기록만 보면 한 명령의 잇단 요청이 자리를 번갈아 쥐어 쉼을
      건너뛴다. 서버가 느려질수록 스스로 물러선다. 간격은 답에서 잰다 — 보낸 때에서 재면 답이 늦을수록 간격이 사라진다. 쉼은 자리를 놓은 채
      쉰다 — 쥔 채 쉬면 쉰 명령이 곧장 다시 쥐어, 기다리던 다른 명령이 끝날 때까지 못 들어간다
    - 기다림의 끝 — 다른 명령들이 자리를 다 쥔 채 ``wait`` 초가 넘으면 보내지 않고 ``ServerBusy`` — 자리가 한 번이라도 비면 다시 잰다

    줄의 기록(앞 답이 온 때 · 걸린 초)은 자리의 잠금 파일이 든다 — 자리는 데이터 뿌리 아래 ``server-pace``(``folder`` 로 바꾼다 — 검사의
    자리). ``slots`` · ``wait`` · ``gap`` 을 주면 정의 대신 그 값이다(검사의 자리 — 앱 손은 이름만 준다)."""

    def __init__(self, name: str, folder: pathlib.Path | None = None, *, slots: int | None = None, wait: float | None = None,
                 gap: float | None = None, rest: float = PACE_REST):
        line = pace_of(name)
        self.name, self.folder, self.rest = name, folder, rest
        self.slots = line["slots"] if slots is None else slots
        self.wait = float(line["wait_s"] if wait is None else wait)
        self.gap = float(line["gap_s"] if gap is None else gap)
        self.file, self.began = None, 0.0
        self.mine = (0.0, 0.0)                           # 이 명령의 앞 요청의 (답이 온 때 · 걸린 초) — 자리가 여럿일 때만 본다

    def _due(self, ended: float, took: float) -> float:
        """앞 답(답이 온 때 · 걸린 초) 뒤 다음 요청을 보내도 되는 때 — 벽시계라 프로세스끼리 견준다."""
        return ended + max(self.gap, min(took * self.rest, PACE_REST_MOST))

    def path(self, slot: int = 0) -> pathlib.Path:
        """이 서버 줄의 자리 하나의 잠금 파일 — 첫 자리는 ``<이름>.lock``."""
        folder = self.folder or _data_home()("server-pace", pathlib.Path.home() / ".server-pace")
        folder.mkdir(parents=True, exist_ok=True)
        return folder / (f"{self.name}.lock" if slot == 0 else f"{self.name}.{slot}.lock")

    def _take(self, slot: int):
        """자리 하나의 잠금 파일의 첫 바이트를 쥔다 — 쥐면 그 파일, 다른 명령이 쥐었으면 None."""
        f = open(self.path(slot), "a+b")
        try:
            f.seek(0)
            if os.name == "nt":
                import msvcrt
                msvcrt.locking(f.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl
                fcntl.flock(f.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            f.close()
            return None
        return f

    @staticmethod
    def _write(f, ended: float, took: float) -> None:
        """쥔 자리에 앞 요청의 (답이 온 때 · 걸린 초)를 적는다 — 첫 바이트(잠금 자리) 뒤에."""
        f.seek(1)
        f.truncate()
        f.write(f"{ended:.3f} {took:.3f}".encode("ascii"))
        f.flush()

    def _record(self, f) -> tuple[float, float]:
        """그 자리의 앞 요청의 (답이 온 때 · 걸린 초) — 첫 바이트(잠금 자리) 뒤에 든다. 없거나 못 읽으면 (0, 0). 적힌 때가 앞날이면(PC 의 시계가
        뒤로 갔다) 지금으로 고쳐 적고 낸다 — 그때까지 쉬면 그 서버의 명령이 다 멈추고, 안 고쳐 적으면 볼 때마다 다시 「방금」이 된다."""
        f.seek(1)
        try:
            ended, took = map(float, f.read().decode("ascii").split())
        except (ValueError, UnicodeDecodeError):
            return 0.0, 0.0
        now = time.time()
        if ended > now + 1:
            ended, took = now, max(took, 0.0)
            self._write(f, ended, took)
        return ended, took

    def __enter__(self):
        held_since = None                                # 남이 자리를 다 쥔 채 이어진 때 — 자리가 한 번이라도 비면 다시 잰다
        if self.slots > 1:                               # 이 명령의 앞 답 뒤 쉼 — 자리를 안 쥔 채 쉰다(한 자리 줄은 자리 기록이 곧 이것이다)
            time.sleep(max(0.0, min(self._due(*self.mine) - time.time(), self._due(0.0, self.mine[1]))))   # 시계가 뒤로 가도 쉼 하나까지만
        while True:
            soonest, free = None, False
            for slot in range(self.slots):
                f = self._take(slot)
                if f is None:
                    continue
                free = True
                ended, took = self._record(f)
                due = self._due(ended, took)
                if time.time() >= due:
                    self.file = f
                    break
                f.close()                                # 자리를 놓고 쉰다 — 쉬는 동안 다른 명령도 제 차례를 노린다
                soonest = due if soonest is None else min(soonest, due)
            if self.file is not None:
                break
            if free:
                held_since = None
                time.sleep(max(0.0, min(soonest - time.time(), PACE_POLL_SECONDS)))
                continue
            held_since = held_since or time.monotonic()
            if time.monotonic() - held_since > self.wait:
                many = "요청 하나를" if self.slots == 1 else f"요청 {self.slots} 개를 한꺼번에"
                raise ServerBusy(f"이 PC 의 다른 명령이 {self.name} 서버에 {many} {self.wait:.0f} 초 넘게 보내는 중이라 보내지 않았다. 다음:"
                                 " 그 받기가 끝난 뒤 같은 명령을 한 번 다시 부른다 — 에이전트 여럿이 같은 서버를 함께 받지 않는다")
            time.sleep(PACE_POLL_SECONDS)
        self.began = time.time()
        return self

    def __exit__(self, *exc) -> None:
        now = time.time()
        try:
            self.mine = (now, now - self.began)
            self._write(self.file, *self.mine)
        finally:
            self.file.close()                            # 닫으면 잠금이 풀린다
            self.file = None


FORM_TYPE = "application/x-www-form-urlencoded"   # ``AppSession.request`` 가 본문에 다는 기본 꼴 — 화면의 폼 보내기
# ``AppSession.request`` 의 말 — 넘김은 따라가고(``agent_opener``) 앱 쿠키 앱은 401 · 403 을 따로 안 낸다. 끊긴 세션은 앱 손의 ``alive`` 가 가린다
APP_REFUSALS = Refusals(http="{where}에서 HTTP {code} {reason} 오류가 왔다", unreachable="{where}에 못 닿았다: {exc}")


def sso_form(page: str) -> dict:
    """SSO 넘김 화면의 ``<input>`` 칸 → ``{name: value}`` — name · value 의 차례와 따옴표 꼴(겹 · 홑)을 안 가리고, 값의 HTML
    엔티티는 푼다(브라우저가 폼을 낼 때와 같은 글자). value 없는 칸은 빈 글자, name 없는 칸은 버린다. 세션이 끊겨도 토큰
    칸이 올 수 있다 — 섰는지는 부르는 앱 손이 앱이 받나로 가린다(토큰이 없으면 끊긴 것이지만, 있다고 산 것은 아니다)."""
    out = {}
    for tag in INPUT_TAG.findall(page):
        name, value = INPUT_NAME.search(tag), INPUT_VALUE.search(tag)
        if name:
            out[name.group(1)] = html.unescape(value.group(1)) if value else ""
    return out


def sso_fields(fetch, expired: type[Exception], failed: type[Exception]) -> dict:
    """SSO 넘김 화면을 받아(``fetch()`` 가 그 글을 낸다) 숨은 칸(``sso_form``)을 낸다. 화면이 다른 곳으로 넘겼거나(``Redirected``) HTTP 오류로
    답했거나 토큰 칸이 없으면 사내 세션이 끊긴 것이라 ``expired``, 못 닿았으면 ``failed`` — 둘 다 부르는 앱 손의 예외다. ``fetch`` 가 제
    예외로 옮겨 올린 것은 그대로 올라간다."""
    try:
        page = fetch()
    except Redirected as exc:
        raise expired(f"SSO 넘김 화면이 다른 곳으로 보냈다({exc.location}) — 사내 세션이 끊겼다") from exc
    except urllib.error.HTTPError as exc:
        raise expired(f"SSO 넘김 화면이 {exc.code} 로 답했다 — 사내 세션이 끊겼다") from exc
    except (urllib.error.URLError, OSError) as exc:
        raise failed(f"SSO 서버에 못 닿았다: {exc}") from exc
    form = sso_form(page)
    if not form.get("ssoToken"):
        raise expired("SSO 넘김 화면에 토큰이 없다 — 사내 세션이 끊겼다")
    return form


CHARSET = re.compile(r"charset=([\w-]+)", re.IGNORECASE)   # 답 머리 Content-Type 의 문자셋


def charset_of(content_type: str | None) -> str:
    """답의 ``Content-Type`` 이 든 문자셋 — 없으면 utf-8."""
    m = CHARSET.search(content_type or "")
    return m.group(1) if m else "utf-8"


def body_text(data: bytes, content_type: str | None) -> str:
    """답의 바이트를 글로 — 답이 댄 문자셋(``charset_of``)으로, 모르는 문자셋이면 UTF-8. 못 읽는 바이트는 바꿔 읽는다."""
    try:
        return data.decode(charset_of(content_type), errors="replace")
    except LookupError:
        return data.decode("utf-8", errors="replace")


def squash(text: str | None) -> str:
    """견주기 꼴 — 빈칸 · 가운뎃점 · 괄호를 빼고 대소문자를 접는다(「안전 · 환경」 = 「안전환경」 · 「(포항)화성」 = 「포항화성」 ·
    「[공지] 식단」 = 「공지식단」). None 은 빈 글자다. 견주는 양쪽에 같이 댄다."""
    return SQUASHED.sub("", text or "").casefold()


class AppSession:
    """앱 쿠키 통 — 홈 아래 앱 폴더의 ``session.json`` 을 싣고 남기며(``_load`` · ``_keep``), 그 앱의 UA 로 넘김을 따르는 opener 를
    내고(``agent_opener``), 세션 파일의 EP 쿠키로 그 앱 주소의 SSO 넘김 칸을 받아 들어가고(``login``), 거절된 요청은 앱이 세션이 죽었다고
    할 때만 한 번 다시 들어가 한 번 더 보낸다(``again``). EP 쿠키보다 오래 사는 제 앱 쿠키를 받아 두는 앱 손이 물려받아 클래스 값과
    들어가기(``enter``) · 사는지 묻기(``alive``)만 짓는다 — 앱 쿠키가 살아 있으면 EP 쿠키가 끊겨도 SSO 를 다시 안 돈다."""
    FOLDER = ""            # 홈 아래 이 앱의 폴더
    COOKIE = ""            # 들어가면 통에 서는 앱 쿠키의 이름
    ADDRESS = ""           # SSO 넘김이 칸을 낼 이 앱의 주소(``redir_url``)
    BROWSER = ""           # SSO 넘김 화면을 받는 UA
    NO_USER = ""           # 들어가기 전의 사용자 — ``enter`` 가 내는 것과 같은 꼴의 빈 값(바꾸지 않고 갈아 끼운다)

    def __init__(self, ep_file=None):
        self.ep_file = ep_file                       # 세션 파일 — 없으면 ``known_file``
        self.jar = http.cookiejar.CookieJar()
        self.user = self.NO_USER
        self._load()

    def folder(self) -> pathlib.Path:
        """홈 아래 이 앱의 폴더 — 받아 둔 쿠키와 앱 손이 받아 두는 다른 파일이 산다."""
        return pathlib.Path.home() / self.FOLDER

    def _load(self) -> None:
        """받아 둔 앱 쿠키 · 사용자를 싣는다 — 없거나 못 읽으면 빈 채로 둔다."""
        try:
            data = json.loads((self.folder() / APP_SESSION_FILE).read_text(encoding="utf-8"))
            self.user, cookies = data.get("user") or self.NO_USER, data.get("cookies") or []
        except (OSError, ValueError, AttributeError):
            return
        _put_cookies(self.jar, cookies)

    def _keep(self) -> None:
        """선 앱 쿠키 · 사용자를 남긴다 — 못 남겨도 올리지 않는다(``keep``)."""
        cookies = [{"name": c.name, "value": c.value, "domain": c.domain, "path": c.path} for c in self.jar]
        keep(self.folder() / APP_SESSION_FILE, {"cookies": cookies, "user": self.user, "at": int(time.time())})

    @staticmethod
    def agent_opener(agent: str, jar: http.cookiejar.CookieJar) -> urllib.request.OpenerDirector:
        """``jar`` 를 싣고 프록시 없이 ``agent`` 로 묻고 넘김을 따르는 opener — 앱 입구는 넘김으로 쿠키를 세운다(``opener`` 와 다른 길)."""
        op = urllib.request.build_opener(urllib.request.ProxyHandler(PROXIES), urllib.request.HTTPCookieProcessor(jar))
        op.addheaders = [("User-Agent", agent)]
        return op

    @classmethod
    def request(cls, agent: str, jar: http.cookiejar.CookieJar, url: str, body: bytes | None = None, *, timeout: float, where: str,
                kind: str = FORM_TYPE, wait: float | None = None) -> bytes:
        """``jar`` 의 쿠키로 요청 하나를 ``agent`` 로 보내고(본문이 있으면 ``kind`` 꼴로) 답 바이트를 낸다 — 앱의 거절 글도 답이다. 서버가
        HTTP 오류로 답했으면 그 코드를, 못 닿았으면 그렇다고 ``where`` 를 단 ``AppError`` 로 올린다(``app_answer``).

        시한은 둘이다 — ``wait`` (없으면 ``timeout``)는 답 머리가 오기까지, ``timeout`` 은 머리 뒤 바이트 사이의 멈춤이다. 서버가 조회를 다
        짓고서야 머리를 내는 앱은 무거운 조회에 ``wait`` 를 길게 준다 — 끊어도 서버는 끝까지 지으니, 일찍 끊고 다시 보내면 짐이 곱이 된다.
        받는 중에는 바이트가 오는 한 끊지 않는다."""
        req = urllib.request.Request(url, body)
        if body is not None:
            req.add_header("Content-Type", kind)
        stage = ["head"]

        def send():
            got = cls.agent_opener(agent, jar).open(req, timeout=wait or timeout)
            stage[0] = "body"
            sock = getattr(getattr(getattr(got, "fp", None), "raw", None), "_sock", None)
            if sock is not None:
                sock.settimeout(timeout)
            return got.read()
        try:
            return app_answer(send, APP_REFUSALS, SessionExpired, AppError, where=where)
        except AppError as exc:
            if slow(exc):
                exc.args = (f"{exc} — " + (f"답 머리가 {wait or timeout:.0f} 초 안에 안 왔다(서버가 아직 짓는 중)" if stage[0] == "head"
                                          else f"받는 중에 {timeout:.0f} 초 동안 바이트가 안 왔다(오는 길에서 멈췄다)"),)
                exc.stage = stage[0]
            raise

    @property
    def standing(self) -> bool:
        """들어간 적이 있나 — 사용자와 앱 쿠키가 통에 있다. 살아 있는지는 ``alive`` 가 앱에 묻는다."""
        return bool(self.user) and any(c.name == self.COOKIE for c in self.jar)

    def login(self):
        """세션 파일의 EP 쿠키로 이 앱 주소의 SSO 넘김 칸을 받아(``sso_fields`` · ``_handover_page``) 통을 비우고 들어가(``enter``) 선 쿠키 ·
        사용자를 남기고 사용자를 낸다. 세션 파일이 없거나 못 읽으면 ``SessionMissing``, EP 쿠키가 끊겼으면 ``SessionExpired``, SSO 에 못 닿으면
        ``AppError``."""
        form = sso_fields(self._handover_page, SessionExpired, AppError)
        self.jar.clear()
        self.user = self.enter(form)
        self._keep()
        return self.user

    def _handover_page(self) -> str:
        """세션 파일(없으면 받는 손의 자리)의 EP 쿠키로 이 앱 주소의 SSO 넘김 화면을 받아 그 글을 낸다 — 파일이 없거나 못 읽으면
        ``load_jar`` 의 ``SessionMissing``."""
        ep = self.agent_opener(self.BROWSER, load_jar(self.ep_file or session_path()))
        return ep.open(self.handover_url(), timeout=HANDOVER_TIMEOUT_SECONDS).read().decode("utf-8", "replace")

    def handover_url(self) -> str:
        """이 앱 주소를 넘기는 SSO 화면의 URL."""
        return f"{SSO_HANDOVER}?redir_url={urllib.parse.quote(self.ADDRESS, safe='')}"

    def again(self, send, accepted):
        """``send()`` 의 답 — 들어간 적이 없으면 먼저 들어가고, 앱이 안 받았는데(``accepted(답)`` 이 거짓) ``alive`` 가 죽었다고 하면 한 번 다시
        들어가 한 번 더 보낸다. 세션이 살았으면 거절을 그대로 낸다 — 앱이 요청 자체를 거절한 것을 끊긴 세션으로 읽어 SSO 를 돌고 같은 요청을
        두 번 보내지 않는다. 두 번 보내도 되는 요청(읽기)만 이 길로 보낸다."""
        if not self.standing:
            self.login()
        got = send()
        if not accepted(got) and not self.alive():
            self.login()
            got = send()
        return got

    def enter(self, form: dict):
        """SSO 넘김 칸으로 앱에 들어가 앱 쿠키를 이 통에 세우고 사용자를 낸다 — 앱 손이 짓는다. 앱이 안 들이면 ``SessionExpired``."""
        raise NotImplementedError

    def alive(self) -> bool:
        """이 통의 앱 세션이 사나 — 앱 손이 짓는다. 거절의 글이 아니라 앱에 물어 가린다."""
        raise NotImplementedError


class NoSession(Exception):
    """손을 띄웠는데 못 섰다 — ``got`` 이 손의 종료 값 · 말을 든다. 부르는 쪽이 제 종료 값으로 옮긴다."""

    def __init__(self, got: "Attached"):
        super().__init__(got.said)
        self.got = got


def _held(use, file, expired):
    """``use(file)`` 을 돌리되 표준 출력을 담는다 — 선 뒤에 내보내고, ``expired`` 면 버리고(둘째 판이 다시 찍는다), 그 밖의
    예외로 멈추면 멈춘 자리까지의 글을 먼저 내보내고 올린다."""
    held = io.StringIO()
    try:
        with contextlib.redirect_stdout(held):
            result = use(file)
    except expired:
        raise
    except BaseException:
        sys.stdout.write(held.getvalue())
        raise
    sys.stdout.write(held.getvalue())
    return result


def session_first(use, apps: tuple[str, ...] = (), *, expired=(), env: dict | None = None,
                  timeout: float = TIMEOUT_SECONDS, file_first: bool = True):
    """흔한 길에서 손을 안 띄운다 — 있는 세션 파일로 ``use(file)`` 을 먼저 돌리고, 그것이 ``expired`` 를 내거나 파일이 없을
    때만 손을 띄워 새 파일로 한 번 더 돈다(``file_first=False`` 면 늘 손부터 받아 한 번만). 손이 못 서면 ``NoSession``. 손이
    같은 낡은 파일만 가리키면(Edge 에 못 붙어 안 고쳤다) 둘째 판 없이 첫 판의 ``expired`` 를 올린다 — 손이 평소 Edge 에서 떨어진
    까닭은 그 예외에 안 실리고 ``last_fell`` 이 든다. 둘째 판의 ``expired`` 도
    그대로 올라간다. 표준 출력은 ``_held`` 가 든다."""
    file = known_file() if file_first else None
    stale = None
    if file is not None:
        try:
            return _held(use, file, expired)
        except expired as exc:
            stale = exc                              # 파일이 낡았다 — 손을 띄워 새로 받아 한 번 더
    got = attach(apps, env=env, timeout=timeout)
    if not got.usable:
        raise NoSession(got)
    if stale is not None and got.code == NO_EDGE and got.file == file:
        raise stale                                  # 손이 못 붙어 같은 파일만 가리킨다 — 또 거절될 판을 안 돈다
    return _held(use, got.file, expired)


class NoNode(Exception):
    """node 가 PATH 에 없어 손을 못 돌렸다."""


class TimedOut(Exception):
    """손이 시한 안에 안 끝났다 — 손은 거뒀다. 그 사이 손이 한 일이 섰는지는 모른다."""


@dataclasses.dataclass(frozen=True)
class Ran:
    """node 손 한 판의 끝 — ``code`` 손의 종료 값 · ``answer`` 끝 줄의 답 · ``said`` 손이 댄 까닭(없으면 빈 글자)."""
    code: int
    answer: dict
    said: str


def _node(script, args, env: dict | None, timeout: float) -> subprocess.CompletedProcess:
    """node 로 ``script`` 를 돌려 끝난 판을 낸다 — 출력은 UTF-8 로 읽고 못 읽는 바이트는 바꿔 읽는다(손의 글 한 조각 때문에 판
    전체를 잃지 않게). ``env`` 는 이 프로세스의 환경에 더할 변수다. node 가 없으면 ``NoNode``, 시한을 넘기면 ``TimedOut``, 그 밖에
    못 띄운 까닭은 ``OSError`` 그대로 올린다."""
    node = shutil.which("node")
    if not node:
        raise NoNode()
    try:
        return subprocess.run([node, str(script), *args], capture_output=True, text=True, encoding="utf-8",
                              errors="replace", env={**os.environ, **(env or {})}, timeout=timeout)
    except subprocess.TimeoutExpired as exc:
        raise TimedOut(f"{timeout:.0f} 초") from exc


def _out_lines(done: subprocess.CompletedProcess) -> list[str]:
    """node 손 표준 출력의 줄 — 빈 줄을 빼고 앞뒤 빈칸을 뗐다. 손은 끝 줄에 답을 내고, 그 줄을 무슨 꼴로 읽나는 부르는 쪽마다 다르다."""
    return [line.strip() for line in (done.stdout or "").splitlines() if line.strip()]


def run_hand(script, args=(), *, env: dict | None = None, timeout: float) -> Ran:
    """화면을 다루는 node 손(임시저장 · 보내기 · 창 띄우기) 한 판 — 손은 표준 출력의 끝 줄(빈 줄 아닌)에 답을 JSON 객체 하나로
    낸다. ``answer`` 는 그 답이다 — 줄이 없으면 ``{}``, 끝 줄이 JSON 객체가 아니면 ``{"error": 그 줄}``. ``said`` 는 손이 댄 까닭 —
    답의 ``error``, 없으면 표준 오류의 끝 SAID_TAIL 자다. 손의 자리 · 시한 · 종료 값을 무엇으로 옮기나 · 까닭 없이 진 판에 할 말은
    부르는 쪽이 든다(손마다 다르다). ``NoNode`` · ``TimedOut`` 은 ``_node`` 그대로 올라간다."""
    done = _node(script, args, env, timeout)
    lines = _out_lines(done)
    try:
        answer = json.loads(lines[-1]) if lines else {}
    except ValueError:
        answer = None
    if not isinstance(answer, dict):
        answer = {"error": lines[-1]}
    return Ran(done.returncode, answer, str(answer.get("error") or (done.stderr or "").strip()[-SAID_TAIL:]))


_fell = ""   # 이 프로세스에서 받는 손이 마지막으로 0 아닌 값으로 끝난 판의 「평소 Edge 쿠키로 못 섰다」 줄(``last_fell``)


def last_fell() -> str:
    """이 프로세스에서 마지막으로 돈 받는 손이 서지 못하고 끝났을 때 낸 「평소 Edge 쿠키로 못 섰다 — <까닭>」 한 줄 — 손을 안 돌렸거나, 0 으로
    섰거나, 그 줄이 없었으면 빈 글자. 끊긴 세션의 멈춘 말(``ep_command.next_ep_login``)이 싣는다 — 받는 손의 말은 ``session_first`` 가
    낡은 파일의 거절을 그대로 올릴 때 그 예외에 안 실려, 멈춘 말을 짓는 자리가 여기서 읽는다."""
    return _fell


def attach(apps: tuple[str, ...] = (), *, env: dict | None = None, timeout: float = TIMEOUT_SECONDS) -> Attached:
    """받는 손을 말없이 돌린다 — ``apps`` 는 꼭 서야 하는 앱(``"ecm"``), 안 주면 손의 기본(domino)이다. 손이 0 아닌 값으로 끝나면 그 판의
    「평소 Edge 쿠키로 못 섰다」 줄을 ``last_fell`` 에 남긴다(0 이면 비운다)."""
    global _fell
    got = _run_hand(apps, env, timeout)
    _fell = got.fell if got.code != OK else ""
    return got


def _run_hand(apps: tuple[str, ...], env: dict | None, timeout: float) -> Attached:
    """받는 손 한 판 — 손 · node 가 없거나 시한을 넘기면 돌리지 않은 ``TOOL`` 과 그 까닭, 아니면 손의 종료 값 · 끝 줄의 파일 · 말."""
    hand = hand_path()
    if not hand.is_file():
        return Attached(TOOL, None, f"받는 손이 없다: {hand} — 스킬 ep-login 이 이 스킬 곁에 깔려야 한다(설치를 다시 돌린다)")
    try:
        done = _node(hand, apps, env, timeout)
    except NoNode:
        return Attached(TOOL, None, "node 가 없다 — 설치를 다시 돌린다")
    except TimedOut:
        return Attached(TOOL, None, f"받는 손이 {timeout:.0f} 초 안에 안 끝났다")
    except OSError as exc:
        return Attached(TOOL, None, f"받는 손을 못 띄웠다: {exc}")
    lines = _out_lines(done)
    last = pathlib.Path(lines[-1]) if lines else None
    file = last if last is not None and last.is_absolute() and last.is_file() else None
    said = (done.stderr or "").strip() or "\n".join(lines)
    return Attached(done.returncode, file, said)


# ── 평소 EP 로그인 — 빌려 주는 답 ────────────────────────────────────────────
STATUS = pathlib.Path(__file__).resolve().with_name("ordinary_status.js")
STATUS_ENV = "EP_ORDINARY_STATUS"                  # 그 답의 문을 바꾼다 — 검사가 대역을 둔다
ORDINARY_STOOD, ORDINARY_TRIED, ORDINARY_MISSING = "stood", "tried", "missing"   # ordinary_status.js 가 내는 낱말 — 원본 ordinary_logon.js 의 ORDINARY 의 거울(함께 고친다)
ORDINARY_UNSURE = "unsure"                         # 가릴 수 없다(평소 Edge 를 못 읽고 로그온 열쇠도 없다 · 기록만 물었는데 기록이 없다). 부르는 쪽은 「해 봤다」처럼 잇는다
ORDINARY_UNKNOWN = "unknown"                       # 그 문이 답을 못 냈다(node 없음 · 시한 · 낯선 낱말) — 부르는 쪽은 「해 봤다」처럼 잇는다
EYE_START_S, EYE_LOOK_S = PLACES["eye_start_s"], PLACES["eye_look_s"]   # 평소 Edge 를 보는 눈의 두 시한(ordinary_logon.js 가 같은 값을 쓴다) — 뜨기 · 보기 하나
# 그 문의 시한 — 뜨기 셋(node · 로그온 열쇠를 묻는 PowerShell · 눈)을 다 덮어 느리게 뜬 멀쩡한 눈을 먼저 끊지 않고, 뜬 뒤의 물음들(열쇠의
# 물음 하나 · 한 번 읽기의 보기 몇 번)에는 보기 시한 다섯 몫을 준다. 뜬 뒤가 그보다 길면 눈이 보다 멈춘 것이라 「못 가렸다」가 맞다
STATUS_TIMEOUT_SECONDS = 3 * EYE_START_S + 5 * EYE_LOOK_S
RECORD_FLAG = "--record"                           # 그 문에 주면 기록만 읽고 눈을 안 띄운다
# 기록만 묻는 판의 시한 — node 와 로그온 열쇠를 묻는 PowerShell 한 번(그 손의 시한은 뜨기와 물음 하나)을 덮는다
RECORD_TIMEOUT_SECONDS = 2 * EYE_START_S + 2 * EYE_LOOK_S


# ── 사람에게 주소 하나 띄우기 — 빌려 주는 손 ────────────────────────────────────
OPENER = pathlib.Path(__file__).resolve().with_name("person_open.js")
OPEN_TIMEOUT_SECONDS = 20                          # 사람에게 주소를 띄우는 한 판의 시한(초) — 띄운 뒤는 기다리지 않는다
OPENED_IN_SESSION, OPENED_IN_ORDINARY = "session", "ordinary"   # 어디에 열었나 — person_open.js 의 「opened …」 끝 낱말. 닫힌 둘


class NotOpened(Exception):
    """주소를 못 띄웠다 — 메시지가 까닭이다(node 가 없다 · Edge 가 없다 · 포트 Edge 가 창을 거절했다 · 띄우기가 졌다)."""


SCREEN_ECM, SCREEN_PORTAL = "ecm", "portal"        # ``open_for_person`` 에 주소 대신 주는 화면의 이름 — person_open.js 의 SCREENS 의 거울


def open_for_person(url: str, *, ordinary: bool = False, env: dict | None = None, timeout: float = OPEN_TIMEOUT_SECONDS) -> str:
    """사람에게 주소 하나를 띄우고 어디에 열었나(``OPENED_IN_SESSION`` · ``OPENED_IN_ORDINARY``)를 낸다 — 사내 세션이 사는 포트 Edge 가 떠
    있으면 그 Edge 의 새 창, 없으면 평소 Edge(입구가 EP 포털을 여는 길 그대로). 포트 Edge 가 떠 있나는 Edge 줄(``edge_cdp.js`` 의
    ``devtools``)이 가리고, 포트 Edge 가 먼저인 까닭과 없을 때의 몫은 그 함수의 머리말이 든다. ``ordinary`` 면 포트 Edge 를 안 보고 평소
    Edge 에 연다 — 사내 세션이 평소 Edge 에 산다는 것을 부르는 쪽이 알 때다(로그인을 돌려준 뒤). 주소 대신 화면의 이름(``SCREEN_ECM`` · ``SCREEN_PORTAL``)을
    주면 쓰던 로그인이 사는 Edge 에만 열고, 그 Edge 가 없으면 ``NotOpened`` 다 — 먼저 ``attach`` 로 그 로그인이 사는지 본 뒤 부른다. 아무것도 누르지 않는다. 못 열면
    ``NotOpened``(까닭). 문서 창을 사람에게 띄우는 손(결재)과 보고 창의 메일 링크가 부른다."""
    try:
        done = _node(OPENER, ("--ordinary", url) if ordinary else (url,), env, timeout)
    except NoNode as exc:
        raise NotOpened("node 가 PATH 에 없다 — 설치를 다시 돌린다") from exc
    except TimedOut as exc:
        raise NotOpened(f"Edge 를 띄우는 손이 {timeout:.0f} 초 안에 안 끝났다") from exc
    except OSError as exc:
        raise NotOpened(f"Edge 를 띄우는 손을 못 돌렸다: {exc}") from exc
    last = _out_lines(done)[-1:]
    where = last[0].split()[-1] if last and last[0].startswith("opened ") else ""
    if done.returncode != 0 or where not in (OPENED_IN_SESSION, OPENED_IN_ORDINARY):
        raise NotOpened((done.stderr or "").strip()[-SAID_TAIL:] or f"Edge 를 띄우는 손이 종료 {done.returncode} 로 졌다")
    return where


LINK_WINDOW = pathlib.Path(__file__).resolve().with_name("link_window.js")
LINK_OPEN_SECONDS = 150                            # 포트 창을 띄우고 로그인을 넣고 화면이 뜨기까지(초)
LINK_CLOSE_SECONDS = 20


class LinkWindow:
    """사내 화면 하나를 쓰던 로그인으로 접어 둔 창에 연 동안(``with``) 그 화면과 거기서 뜬 창이 이 PC 의 프로그램과 하는 말을 듣는다(``link_window.js``).
    부르기 전에 ``attach`` 로 그 화면의 앱까지 세운다. 못 열면 ``NotOpened``(까닭). 나가면 연 창만 닫는다. ``press`` (선택자, 글들)를 주면
    화면이 뜬 뒤 그 글이 든 하나를 두 번 누른다 — 글은 앞의 것부터 대 보고, 못 찾거나 여럿이면 누르지 않고 ``NotOpened`` 다.

    ``heard(초)`` 는 들은 것 하나 — ``{"sent": …, "on": 줄}`` · ``{"heard": …, "on": 줄}`` · ``{"said": 알림 글}``. 그 안에 없으면 None. ⚠ ``sent`` 에는 로그인 값이 들 수 있어
    찍거나 남기지 않는다."""

    def __init__(self, url: str, press: tuple[str, list[str]] | None = None) -> None:
        self._asked = [url] + ([json.dumps({"selector": press[0], "texts": press[1]})] if press else [])
        self._rows = queue.Queue()

    def __enter__(self) -> LinkWindow:
        node = shutil.which("node")
        if not node:
            raise NotOpened("node 가 PATH 에 없다 — 설치를 다시 돌린다")
        try:
            self._ran = subprocess.Popen([node, str(LINK_WINDOW), *self._asked], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                                         text=True, encoding="utf-8", errors="replace")
        except OSError as exc:
            raise NotOpened(f"창을 여는 손을 못 돌렸다: {exc}") from exc
        threading.Thread(target=self._read, daemon=True).start()
        try:
            opened = self._rows.get(timeout=LINK_OPEN_SECONDS)
        except queue.Empty:
            self._close()
            raise NotOpened(f"창이 {LINK_OPEN_SECONDS} 초 안에 안 열렸다") from None
        if opened is None:
            raise NotOpened(self._close() or "창을 여는 손이 까닭 없이 졌다")
        return self

    def _read(self) -> None:
        for row in self._ran.stdout:
            self._rows.put(json.loads(row))
        self._rows.put(None)

    def heard(self, seconds: float) -> dict | None:
        try:
            return self._rows.get(timeout=max(0.0, seconds))
        except queue.Empty:
            return None

    def __exit__(self, *_: object) -> None:
        self._close()

    def _close(self) -> str:
        """표준 입력을 닫으면 그 손이 창을 닫고 끝난다 — 끝난 뒤의 까닭(없으면 빈 글자)."""
        try:
            self._ran.stdin.close()
            self._ran.wait(LINK_CLOSE_SECONDS)
        except (OSError, subprocess.TimeoutExpired):
            self._ran.kill()
        return self._ran.stderr.read().strip()[-SAID_TAIL:]


def ordinary_login(*, record_only: bool = False, env: dict | None = None, timeout: float | None = None) -> str:
    """이 윈도 로그온에 평소 EP 로그인이 한 번 섰나 — 창을 안 연다(입구의 「섰다」 기록을 먼저 읽고, 기록이 없으면 눈으로
    평소 Edge 를 본다). 기록과 열린 탭은 로그인이 남긴 흔적일 뿐이라, 거기 없다고 「없다」고 하지 않는다 — 그때는 받는 손(``attach``)으로 쓰던 로그인이 정말 사는지
    본다. 살았으면 「섰다」, 못 봤으면 「가릴 수 없다」다. 흔적만 보고 「없다」고 하면 산 로그인을 두고 새로 로그인하러 보낸다. 내는 것: ``ORDINARY_STOOD`` · ``ORDINARY_TRIED``(해 봤는데 섰는지 모른다) · ``ORDINARY_MISSING``(없다 — 입구를 ecm
    으로 부른다) · ``ORDINARY_UNSURE``(못 읽고 로그온 열쇠도 없다) · ``ORDINARY_UNKNOWN``(못 가렸다). 문서함 손이 PC 의 문서함 에이전트를 부르기 전에 묻는다 — 입구를 대신 부르지 않는다.
    ``record_only`` 면 기록만 읽고 눈을 안 띄운다(몇 초) — 기록이 없으면 ``ORDINARY_UNSURE``. 끊긴 세션의 멈춘 말이 이 꼴로 묻는다 — 눈의
    시한(뜨기만 수십 초)을 멈춘 말마다 치르지 않게. ``timeout`` 을 안 주면 꼴마다의 시한이다."""
    script = pathlib.Path(os.environ.get(STATUS_ENV, "").strip() or STATUS)
    try:
        done = _node(script, (RECORD_FLAG,) if record_only else (), env,
                     timeout if timeout is not None else RECORD_TIMEOUT_SECONDS if record_only else STATUS_TIMEOUT_SECONDS)
    except (NoNode, TimedOut, OSError):
        return ORDINARY_UNKNOWN
    word = (_out_lines(done)[-1:] or [""])[0]
    if done.returncode != 0 or word not in (ORDINARY_STOOD, ORDINARY_TRIED, ORDINARY_MISSING, ORDINARY_UNSURE):
        return ORDINARY_UNKNOWN
    if word != ORDINARY_MISSING:
        return word
    got = attach(env=env)
    return ORDINARY_STOOD if got.code == OK else ORDINARY_MISSING if got.lost else ORDINARY_UNSURE


# ── 평소 Edge 의 앞 탭 주소 — 빌려 주는 답 ─────────────────────────────────────
FRONT = pathlib.Path(__file__).resolve().with_name("ordinary_front.js")
FRONT_ENV = "EP_ORDINARY_FRONT"                    # 그 답의 문을 바꾼다 — 검사가 대역을 둔다
FRONT_TIMEOUT_SECONDS = 2 * EYE_START_S + EYE_LOOK_S   # 뜨기 둘(node · 눈)과 보기 하나 — 넘으면 눈이 보다 멈춘 것이다


@dataclasses.dataclass(frozen=True)
class Fronts:
    """평소 Edge 창의 앞 탭 — 브라우저 프로세스 수 · 창 수 · 앞 탭의 주소창을 읽은 창 수 · 그 가운데 주소에 견준 글자가 든 창 수."""
    browsers: int
    windows: int
    addressed: int
    holding: int


class NotSeen(Exception):
    """평소 Edge 를 못 봤다 — 메시지가 까닭이다(node 가 없다 · 눈이 안 선다 · 시한 · 낯선 답). 「없다」가 아니다."""


def ordinary_fronts(text: str, *, env: dict | None = None, timeout: float = FRONT_TIMEOUT_SECONDS) -> Fronts:
    """사람의 평소 Edge(포트 없음)에서 앞 탭의 주소에 ``text`` 가 든 창을 센다(대소문자 무관) — 아무것도 안 열고 안 누른다. 사람의 탭
    주소 · 제목은 눈 밖으로 안 나와 수만 받는다. 뒤 탭은 주소가 안 읽혀 안 센다. 못 보면 ``NotSeen``(까닭)."""
    script = pathlib.Path(os.environ.get(FRONT_ENV, "").strip() or FRONT)
    try:
        done = _node(script, (text,), env, timeout)
    except NoNode as exc:
        raise NotSeen("node 가 없다") from exc
    except TimedOut as exc:
        raise NotSeen(f"평소 Edge 를 보는 문이 {exc} 안에 안 끝났다") from exc
    except OSError as exc:
        raise NotSeen(f"평소 Edge 를 보는 문을 못 띄웠다: {exc}") from exc
    last = (_out_lines(done) or [""])[-1]
    if done.returncode != 0:
        raise NotSeen((done.stderr or "").strip()[-SAID_TAIL:] or f"평소 Edge 를 보는 문이 종료 {done.returncode} 로 졌다")
    try:
        got = json.loads(last)
        return Fronts(*(int(got[f.name]) for f in dataclasses.fields(Fronts)))
    except (ValueError, KeyError, TypeError) as exc:
        raise NotSeen(f"평소 Edge 를 보는 문의 답이 꼴이 아니다: {last[:SAID_TAIL]}") from exc

