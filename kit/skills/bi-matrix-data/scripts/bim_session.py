"""BI-Matrix 세션 — ep-login 의 세션 파일로 SSO 를 지나 BI-Matrix 쿠키 · 사용자 번호를 받고, 보고서 파일 · SELECT 를 보낸다.

부르는 꼴::

    bim = Bim(ep_file)                   # 받아 둔 쿠키부터 쓴다 — 없거나 죽었으면 스스로 선다(login)
    raw = bim.download(report_code)      # 보고서 파일(.mtzb) 바이트
    table = bim.select(conn, sql)        # bim_wire.parse_table 꼴

세션 — ``Bim`` 은 ep-login 의 앱 쿠키 통(``ep_session.AppSession``)을 물려받는다. EP 쿠키로 SSO 넘김 화면의 토큰을 받아 ``epSimpleSSO.jsp``
에 내면 BI-Matrix 쿠키(``JSESSIONID`` · ``bimatrix_logno``)가 서고, 뷰어 화면(``iwidget.jsp``)이 사용자 번호를 박아 낸다. 선 쿠키 · 사용자
번호는 홈(``STATE_DIR``)에 남겨 다음 부름이 다시 안 선다.
주소는 기본값을 쓰고, 가짜 회사 시험장만 ``BIM_BASE`` · ``BIM_SSO_PAGE`` 로 바꾼다.
"""

from __future__ import annotations

import os
import pathlib
import re
import sys
import urllib.error
import urllib.parse
import urllib.request

HERE = pathlib.Path(__file__).resolve().parent
EP_LOGIN_SCRIPTS = HERE.parents[1] / "ep-login" / "scripts"   # 형제 스킬 — 스킬 홈에 나란히 깔린다
if str(EP_LOGIN_SCRIPTS) not in sys.path:
    sys.path.insert(0, str(EP_LOGIN_SCRIPTS))
import ep_session  # noqa: E402
from ep_session import AppError, SessionExpired, SessionMissing  # noqa: E402,F401 — finish 가 이 모듈에서 찾는 이름
import bim_wire  # noqa: E402

BASE = os.environ.get("BIM_BASE", "https://psnop.poscofuturem.com:8090").rstrip("/")
SSO_ENTRY = BASE + "/extention/epSimpleSSO.jsp"
SSO_PAGE = os.environ.get("BIM_SSO_PAGE", f"{ep_session.SSO_HANDOVER}?redir_url=" + urllib.parse.quote(SSO_ENTRY, safe=""))
VIEWER = BASE + "/viewapp/iwidget.jsp?introProgressBar=Y"
QUERY_URL = BASE + "/servlet/LocalAgent.maf?agentcd=WM"
DOWNLOAD_URL = BASE + "/servlet/Download.maf?resourceno="
USER_CODE = re.compile(r'var userCode = "(\d+)"')
SSO_REFUSED = "Error SWP SSO"                         # EP 쿠키가 끊겼을 때 SSO 입구가 내는 말
BROWSER_UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36 Edg/131.0.0.0"
CLIENT_UA = "MatrixCore3.0 WinHTTP"                   # 클라이언트(DataSourceBase)가 쓰는 것 그대로
TIMEOUT = 60
QUERY_TIMEOUT = 900                                   # 보고서 SELECT 는 서버에서 분 단위로 돌 수 있다
STATE_DIR = ".bi-matrix"                              # 홈 아래 — 쿠키 · 사용자 번호


def answered(raw: bytes) -> bool:
    """서버가 받았나 — 거절(``bim_wire.refusal``)이 아니다. ``AppSession.again`` 이 다시 설지를 이것으로 가린다."""
    return bim_wire.refusal(raw) is None


class Bim(ep_session.AppSession):
    """BI-Matrix 세션 하나 — ``download`` · ``select`` 가 보낸다. 쿠키 통과 다시 서기는 물려받은 ``AppSession`` 이 들고, 이 손은 BI-Matrix 에
    들어가기(``enter``)와 사는지 묻기(``alive``)를 짓는다. 자동화 코드는 이것 하나를 오래 들고 쓴다."""
    FOLDER, COOKIE, ADDRESS, BROWSER = STATE_DIR, "JSESSIONID", SSO_ENTRY, BROWSER_UA

    def enter(self, form: dict) -> str:
        """토큰을 SSO 입구에 내 쿠키를 이 통에 세우고(``_hand_in``) 뷰어 화면의 사용자 번호를 낸다 — 번호가 없으면 ``SessionExpired``."""
        self._hand_in(form)
        user = self._viewer_user()
        if not user:
            raise SessionExpired("BI-Matrix 뷰어 화면에 사용자 번호가 없다 — SSO 가 안 섰다")
        return user

    def handover_url(self) -> str:
        """환경이 가리키는 SSO 넘김 화면의 URL."""
        return SSO_PAGE

    def _hand_in(self, form: dict) -> None:
        """SSO 넘김 칸을 BI-Matrix SSO 입구에 낸다 — 쿠키가 이 통에 선다. 입구가 토큰을 거절하면 ``SessionExpired``."""
        landed = self._open(BROWSER_UA, SSO_ENTRY, urllib.parse.urlencode(form).encode(), TIMEOUT, "BI-Matrix SSO 입구")
        if SSO_REFUSED.encode() in landed:
            raise SessionExpired("BI-Matrix SSO 입구가 EP 토큰을 거절했다 — 사내 세션이 끊겼다")

    def alive(self) -> bool:
        """세션이 사나 — 뷰어 화면이 사용자 번호를 박아 내면 산 것이다."""
        return bool(self._viewer_user())

    def _viewer_user(self) -> str:
        """이 통의 쿠키로 뷰어 화면을 받아 박힌 사용자 번호를 낸다 — 세션이 안 섰으면 빈 글자, 못 받으면 ``AppError``."""
        page = self._open(BROWSER_UA, VIEWER, None, TIMEOUT, "BI-Matrix 뷰어 화면").decode("utf-8", "replace")
        user = USER_CODE.search(page)
        return user.group(1) if user else ""

    def _open(self, agent: str, url: str, body: bytes | None, timeout: float, where: str) -> bytes:
        """이 통의 쿠키로 요청 하나를 ``agent`` 로 보내고(본문이 있으면 폼으로) 답 바이트를 낸다 — 앱의 거절 글도 답으로 낸다. 서버가 HTTP
        오류로 답했거나 못 닿았으면 ``where`` 를 단 ``AppError``."""
        req = urllib.request.Request(url, body)
        if body is not None:
            req.add_header("Content-Type", "application/x-www-form-urlencoded")
        try:
            return self.agent_opener(agent, self.jar).open(req, timeout=timeout).read()
        except urllib.error.HTTPError as exc:
            raise AppError(f"{where}에서 HTTP {exc.code} {exc.reason} 오류가 왔다") from exc
        except (urllib.error.URLError, OSError) as exc:
            raise AppError(f"{where}에 못 닿았다: {exc}") from exc

    def download(self, report_code: str) -> bytes:
        """보고서 파일 — 서버가 거절하면 ``AppError``."""
        raw = self.again(lambda: self._open(CLIENT_UA, DOWNLOAD_URL + urllib.parse.quote(report_code), None, TIMEOUT, "BI-Matrix"), answered)
        why = bim_wire.refusal(raw)
        if why is not None:
            raise AppError(f"보고서 {report_code} 를 못 받았다 — {why[:200]}")
        return raw

    def select(self, conn: str, sql: str) -> dict:
        """SELECT 하나 — ``bim_wire.parse_table`` 꼴. 서버가 SQL 을 거절하면 ``AppError``(그 말을 붙여)."""
        raw = self.again(lambda: self._open(CLIENT_UA, QUERY_URL, bim_wire.query_body(conn, sql, self.user), QUERY_TIMEOUT, "BI-Matrix"), answered)
        try:
            return bim_wire.parse_table(raw)
        except bim_wire.Refused as exc:
            raise AppError(f"BI-Matrix 가 SQL 을 거절했다 — {exc}") from exc
