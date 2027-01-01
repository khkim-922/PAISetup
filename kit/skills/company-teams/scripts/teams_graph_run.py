"""Microsoft Graph 에 한 번 붙어 받은 요청을 차례로 낸다 — ``teams_graph.Shell`` 이 띄우는 자식이고, 시한도 그쪽이 재고 이 프로세스를 끝낸다(윈도의 로그인은 답을 기다리는 동안 안 끊긴다).

부르는 꼴 — ``teams_graph_run.py check | login | run <권한,권한> [답을 기다릴 초] [이미 받았는지 알고 싶은 권한,권한]``
받는 것 — 환경 변수 ``TEAMS_GRAPH_ACCOUNT``(앞에 붙었던 계정의 기록, 없으면 빈 글자) · ``TEAMS_GRAPH_MODULE``(시험장이 대역 부품을 둔 폴더) · ``run`` 의 표준 입력에 요청마다 JSON 한 줄
  {method, path(v1.0 아래 — beta/ 로 시작하면 beta 의 것), body(보낼 글, 없으면 null), send(올릴 파일), save(받을 자리)}. 입력이 닫히면 끝난다
내는 것(표준 출력, 줄) — 부품을 실으면 loaded · 로그인에 들어가면 connecting(여기서 멎으면 창이 사람을 기다리는 것이다) · 붙으면 connected 와 {state: ok, account, tenant,
  granted(물은 권한 가운데 이미 받은 것 — 계정이 받은 것은 청하지 않아도 함께 온다), record(다음에 창 없이 붙을 계정의 기록 — 토큰은 없다)} · 요청마다 내기 직전에 sending 과 JSON 한 줄 {state, …}
  state — module(부품이 없다) · login(못 붙었다) · broken(보내기 전에 깨졌다) · http(답이 왔다 — status · body 는 서버의 글 그대로) ·
  offline(망이나 로그인 서버가 잠깐 안 된다 — 안 갔다) · lost(낸 뒤 답을 못 받았다)
종료 값은 늘 0 이다 — sending 뒤에 JSON 없이 끝났으면 부르는 쪽이 「갔는지 모른다」로 읽는다.

토큰은 이 프로세스의 메모리에만 있다 — 로그인은 윈도의 계정 관리자가 들고, 여기서는 그때그때 받아 쓴다.
"""

from __future__ import annotations

import base64
import contextlib
import ctypes
import json
import os
import sys
import time

if os.environ.get("TEAMS_GRAPH_MODULE"):
    sys.path.insert(0, os.environ["TEAMS_GRAPH_MODULE"])

SERVER = "https://graph.microsoft.com/"
AUTHORITY = "https://login.microsoftonline.com/organizations"
APP = "14d82eec-204b-4c2f-b7e8-296a70dab67e"      # Microsoft Graph Command Line Tools — 사람과 회사의 허락이 이 번호에 쌓여 있다
TITLE = "Teams — 회사 계정으로 로그인하고 허락해 주세요"
DISCOVER_S = 20           # 로그인 서버에 처음 묻는 말의 답
EARLY_S = 300             # 토큰이 끝나기 이만큼 전이면 새로 받는다
CHUNK = 1 << 20
# 윈도의 로그인이 「망이나 서버가 잠깐 안 된다」고 댄 상태. MSAL 이 상태 값을 답에서 빼고 글에만 남겨 이름으로 찾는다 — 답에 값을 실으면 그 칸으로 바꾼다
PASSING = ("Status_NoNetwork", "Status_NetworkTemporarilyUnavailable", "Status_ServerTemporarilyUnavailable")
NO_TUNNEL = "Tunnel connection failed"      # 프록시가 길을 안 내줬다 — 파이썬이 형도 번호도 없이 이 글로만 낸다(http.client)


class Stop(Exception):
    """붙기 전에 끝났다 — 부르는 쪽에 낼 상태와 까닭."""

    def __init__(self, state: str, why: str = ""):
        super().__init__(why)
        self.state, self.why = state, why


def say(line: str | dict) -> None:
    sys.stdout.write((line if isinstance(line, str) else json.dumps(line)) + "\n")
    sys.stdout.flush()


# ── 로그인 ────────────────────────────────────────────────────────────────

def opened_app():
    """로그인 부품 — 만드는 동안 로그인 서버에 한 번 물으므로, 만들어졌으면 망은 서 있다."""
    try:
        import truststore
        truststore.inject_into_ssl()      # 회사 인증서는 윈도의 저장소에 있다 — requests 를 싣기 전이어야 먹는다
        import msal
        import requests
        app = msal.PublicClientApplication(APP, authority=AUTHORITY, enable_broker_on_windows=True, timeout=DISCOVER_S)
    except ImportError as e:
        raise Stop("module", str(e)) from e
    except requests.RequestException as e:
        raise Stop("offline", str(e)) from e
    except ValueError as e:      # 로그인 서버의 답이 아닌 것이 왔다
        raise Stop("broken", str(e)) from e
    if not app.is_pop_supported():      # 윈도의 계정 관리자가 안 열리면 MSAL 은 말없이 브라우저 창으로 물러난다
        raise Stop("broken", "윈도의 계정 관리자를 열지 못했다")
    return app


class SignedIn:
    """붙은 계정 하나 — ``token`` 은 늘 쓸 수 있는 토큰을 낸다."""

    def __init__(self, app, scopes: list[str], record: dict, window: bool):
        self.app, self.scopes, self.record = app, [SERVER + s for s in scopes], record
        self._take(self._by_window if window else self._quietly)
        self.granted = _inside(self.key).get("scp", "").split()
        if missing := [s for s in scopes if s not in self.granted]:
            raise Stop("login", f"{' · '.join(missing)} 동의가 없다")

    def token(self) -> str:
        if time.time() > self.until:
            self._take(self._quietly)
        return self.key

    def _quietly(self) -> dict | None:
        """창 없이 — 앞에 붙었던 계정으로, 그 계정이 윈도에 안 보이거나 붙은 적이 없으면 윈도에 로그인된 회사 계정으로."""
        got = self.app.acquire_token_silent_with_error(self.scopes, _account(self.record)) if self.record else None
        if got:
            return got
        got = self._asked(prompt="none")
        if self.record and "access_token" in got and self._now()["home_account_id"] != self.record["homeAccountId"]:
            return None      # 다른 계정으로 글이 나가면 안 된다 — 어느 계정인지는 사람이 창에서 고른다
        return got

    def _by_window(self) -> dict:
        ctypes.windll.kernel32.SetConsoleTitleW(TITLE)
        return self._asked(login_hint=self.record["username"]) if self.record else self._asked(prompt="select_account")

    def _asked(self, **how) -> dict:
        return self.app.acquire_token_interactive(self.scopes, parent_window_handle=self.app.CONSOLE_WINDOW_HANDLE, **how)

    def _now(self) -> dict:
        return self.app.get_accounts()[-1]

    def _take(self, way) -> None:
        import requests
        try:
            got = way()
        except requests.RequestException as e:      # 윈도가 못 준 토큰은 MSAL 이 로그인 서버에 직접 묻는다
            raise Stop("offline", str(e)) from e
        if not got or "access_token" not in got:
            why = (got or {}).get("error_description") or (got or {}).get("error") or "이 윈도에 그 회사 계정의 로그인이 없다"
            raise Stop("offline" if any(name in why for name in PASSING) else "login", why)
        self.key, self.until = got["access_token"], time.time() + int(got["expires_in"]) - EARLY_S
        if accounts := self.app.get_accounts():
            now = accounts[-1]
            self.record = {"username": now["username"], "authority": now["environment"], "homeAccountId": now["home_account_id"], "tenantId": _inside(self.key)["tid"]}


def _account(record: dict) -> dict:
    """적어 둔 계정을 MSAL 이 받는 꼴로 — 윈도는 계정을 ``homeAccountId`` 의 앞 토막으로 찾는다."""
    return {"home_account_id": record["homeAccountId"], "environment": record["authority"], "username": record["username"],
            "local_account_id": record["homeAccountId"].partition(".")[0], "account_source": "broker"}


def _inside(token: str) -> dict:
    """토큰이 든 말 — ``scp`` 는 받은 권한(청하지 않았어도 이 계정이 받아 둔 것이 함께 온다), ``tid`` 는 회사다."""
    middle = token.split(".")[1]
    return json.loads(base64.urlsafe_b64decode(middle + "=" * (-len(middle) % 4)))


# ── 요청 ──────────────────────────────────────────────────────────────────

def answered(http, key: str, job: dict, answer_s: int) -> dict:
    """요청 하나 — 답의 표를 낸다."""
    import requests
    path = job["path"]
    url = SERVER + (path if path.startswith("beta/") else f"v1.0/{path}")
    with contextlib.ExitStack() as open_files:
        ask: dict = {"headers": {"Authorization": f"Bearer {key}"}, "timeout": answer_s, "stream": bool(job["save"])}
        if job["body"] is not None:
            ask["json"] = job["body"]
        if job["send"]:
            size = os.path.getsize(job["send"])
            ask["data"] = open_files.enter_context(open(job["send"], "rb")) if size else b""      # 빈 파일을 흘리면 requests 가 길이를 안 대는 꼴로 보낸다
            ask["headers"]["Content-Type"] = "application/octet-stream"
        try:
            got = http.request(job["method"], url, **ask)
            if job["save"] and got.status_code == 200:
                with open(job["save"], "wb") as to:
                    to.writelines(got.iter_content(CHUNK))
                return {"state": "http", "status": 200, "body": ""}
            return {"state": "http", "status": got.status_code, "body": got.content.decode("utf-8", "replace")}
        except requests.RequestException as e:
            return {"state": "offline" if not_reached(e) else "lost", "why": str(e)}


def not_reached(problem: BaseException) -> bool:
    """서버에 붙기도 전에 졌나 — 이것만 「안 갔다」고 말할 수 있다. 못 가르면 거짓이다.

    프록시 오류(``ProxyError``)라는 이름으로는 못 가른다 — urllib3 는 프록시를 지나 글이 다 간 뒤 끊긴 것도 그 이름으로 싼다."""
    import ssl

    import urllib3.exceptions as U
    if isinstance(problem, (U.NewConnectionError, U.ConnectTimeoutError, ssl.SSLCertVerificationError)) or str(problem).startswith(NO_TUNNEL):
        return True
    inside = (problem.__cause__, problem.__context__, getattr(problem, "original_error", None), *problem.args)
    return any(not_reached(e) for e in inside if isinstance(e, BaseException))


def serve(me: SignedIn, answer_s: int) -> None:
    import requests
    http = requests.Session()      # 스스로 다시 보내지 않는다 — 이미 간 글이 두 번 갈 수 있다
    for line in sys.stdin:
        job = json.loads(line)
        try:
            key = me.token()
        except Stop as stop:
            say({"state": stop.state, "why": stop.why})
            continue
        say("sending")
        say(answered(http, key, job, answer_s))


def main(mode: str, wanted: str, answer_s: str = "60", known: str = "") -> int:
    record = json.loads(os.environ.get("TEAMS_GRAPH_ACCOUNT") or "{}")
    try:
        app = opened_app()
        say("loaded")
        say("connecting")
        me = SignedIn(app, wanted.split(","), record, window=mode == "login")
    except Stop as stop:
        say({"state": stop.state, "why": stop.why})
        return 0
    say("connected")
    say({"state": "ok", "account": me.record["username"], "tenant": me.record["tenantId"],
         "granted": [s for s in known.split(",") if s in me.granted], "record": me.record})
    if mode == "run":
        serve(me, int(answer_s))
    return 0


if __name__ == "__main__":
    sys.exit(main(*sys.argv[1:]))
