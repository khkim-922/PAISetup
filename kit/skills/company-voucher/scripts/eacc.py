"""사내 전자전표 시스템(eacc)에 묻는 손 — EP 세션으로 로그인하고, 모니터링 목록 · 결재 상세 · 첨부 목록 · 첨부 파일을 받아 앱의 답 그대로 낸다. 읽기만 한다.

부르는 꼴::

    import eacc
    app = eacc.App(<세션 파일>)                   # 스킬 ep-login 의 받는 손이 남긴 사내 세션(쿠키) 파일
    app.monitoring({칸: 값, …}, page, rows)        # 모니터링 목록 한 쪽(화면 상세 검색의 칸) — {page, total, records, rows}
    app.detail(appno)                             # 결재 상세 화면의 HTML 글자
    app.file_names(erpbill)                       # 첨부 — [[Fileload, 파일 이름, …], …]
    app.file(fileload, name)                      # 첨부 파일 하나의 바이트

내는 것 — 앱의 답 그대로(dict · list · 글자 · 바이트). 예외 — ``SessionExpired``(사내 세션이 끊겼다 · 앱이 안 들였다) · ``SessionMissing``
(세션 파일이 없다 · 못 읽는다) · ``AppError``(앱이 거절했다 · 답이 꼴이 아니다 · 못 닿았다).

들어가는 길은 SSO 넘김 화면의 토큰 칸 → 앱 입구(``ENTRY``)에 POST 두 걸음이다. 입구가 앱 첫 화면(제목 ``LANDED``)을 내면 들어간 것이다.
부르는 주소는 이 파일의 상수뿐이다(검사가 가짜를 세울 때만 환경변수 ``EACC_ROOT`` · ``EACC_SSO_PAGE`` 가 바꾼다). 앱 쿠키는 이 판의 쿠키 통에만 산다 — 들어가기가 요청 둘이라 부를 때마다 다시 들어간다. 앱의 화면은 결재 · 반려 · 확인 표시를 쓰는
주소도 부르지만 이 손은 읽는 주소(``LIST`` · ``DETAIL`` · ``FILES`` · ``DOWNLOAD``)만 부른다.
"""

from __future__ import annotations

import json
import os
import pathlib
import re
import sys
import urllib.parse
import urllib.request

EP_LOGIN_SCRIPTS = pathlib.Path(__file__).resolve().parents[2] / "ep-login" / "scripts"   # 형제 스킬 — 세션 파일을 읽는 자리
if str(EP_LOGIN_SCRIPTS) not in sys.path:
    sys.path.append(str(EP_LOGIN_SCRIPTS))
import ep_session  # noqa: E402 — 형제 스킬의 자리를 넣은 뒤에 싣는다
from ep_session import AppError, SessionExpired, SessionMissing  # noqa: E402,F401 — finish 가 이 모듈에서 찾는 이름

APP_ROOT = os.environ.get("EACC_ROOT", "http://eacc.poscofuturem.com:8063").rstrip("/")
ENTRY = APP_ROOT + "/ssoLogin_SWP.action"     # SSO 토큰을 받는 입구 — GET 은 「존재하지 않는 페이지」 로 답하고 POST 만 받는다
SSO_PAGE = os.environ.get("EACC_SSO_PAGE", f"{ep_session.SSO_HANDOVER}?redir_url=" + urllib.parse.quote(ENTRY, safe=""))   # 토큰 칸을 내는 SSO 넘김 화면
LIST = "/gw/getMonitoringList.action"         # 모니터링 목록(jqGrid JSON)
DETAIL = "/gw/monitoring_detail.action"       # 결재 상세(HTML 조각) — ?appno=
FILES = "/gw/getAttatchFilePaths.action"      # 첨부 목록 — ?erpbill=
DOWNLOAD = "/gw/Fdownload.action"             # 첨부 받기 — ?Fileload=&filename=
LANDED = "전자전표 시스템"                     # 들어가기가 서면 입구가 내는 첫 화면의 제목에 든 말
LOST = "로그인 정보가 유실"                    # 앱 세션 없이 화면을 부르면 앱이 띄우는 말
KINDS = {"법인카드": "0", "세금계산서": "1", "일반비용": "2", "지로/종이": "3", "역발행": "4", "ERP전표": "5", "지불전표": "6",
         "후정발행": "7", "관세": "8"}                 # 증빙유형(doc_name) — 화면 상세 검색의 이름 → 값. 화면의 간단 검색은 법인카드를 빼고 묻는다
APPROVALS = {"진행중": "R,AR", "완료": "S", "반려": "Z"}   # 결재상태(approval_status) — 진행중은 값 둘이다
BILL_STATES = {"임시전표": "V", "결재진행": "T", "실전기": "S", "삭제": "Z", "역분개": "ZS"}   # 전표상태(billstatus)
SITES = {"광양지점": "4161", "광양화학": "4163", "본사": "5061", "포항화학": "5062", "신내화": "5063", "음극재(세종)": "6010",
         "음극재2공장(세종)": "6011", "구미양극재": "6020", "광양양극재1·2공장": "6030", "광양양극재3공장": "6031",
         "포항인조흑연음극재": "6040", "포항실리콘계음극재": "6050", "포항양극재": "6060", "세종캠퍼스": "6070"}   # 사업장(bupla) — 이름에 쉼표를 안 쓴다(인자를 쉼표로 가른다)
ALL_KINDS = ",".join(KINDS.values())         # 증빙유형을 안 고른 판에 주는 값 — 비우면 앱이 법인카드를 뺀다
SORT = ("gw_ndx", "desc")                     # 화면 목록의 차례 — 결재문서가 새로 선 차례
FILELOAD = re.compile(r"\d+-\d-\d{10}")       # 첨부 열쇠의 잰 꼴 — <BILL_NDX>-<DOC_NAME>-<전표번호>
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36 Edg/131.0.0.0"
TIMEOUT = 120                                 # 묻기 하나의 시한 — 넓은 목록은 서버에서 수십 초 돈다
# 전자전표가 요청을 못 받은 꼴마다의 말 — 거절 · 못 닿음은 앱 오류다(``ep_session.app_answer``). 넘김은 들어가기(``login``)가 가린다
REFUSALS = ep_session.Refusals(http="전자전표가 {code} 로 거절했다: {path}", unreachable="전자전표에 못 닿았다: {exc}")


class Refused(AppError):
    """잰 꼴 밖의 첨부 열쇠라 묻지 않았다."""


class App:
    """전자전표 한 판 — 사내 세션의 쿠키로 들어가 읽는 주소를 부른다."""

    def __init__(self, session_file: pathlib.Path | str, *, timeout: float = TIMEOUT):
        self._jar = ep_session.load_jar(session_file, missing=SessionMissing)   # 앱 쿠키도 이 통에 받아 이 판 동안만 산다
        self._open = ep_session.AppSession.agent_opener(UA, self._jar).open    # 입구는 넘김으로 쿠키를 세워 넘김을 따른다
        self._timeout = timeout
        self._in = False

    def _fetch(self, path: str, query: dict | None = None, form: dict | None = None) -> bytes:
        """앱의 주소 하나를 (``form`` 을 주면 폼 POST 로) 열어 받은 바이트 — urllib 의 예외는 그대로 올린다."""
        url = (path if path.startswith("http") else APP_ROOT + path) + ("?" + urllib.parse.urlencode(query) if query else "")
        body = urllib.parse.urlencode(form).encode() if form is not None else None
        with self._open(urllib.request.Request(url, body), timeout=self._timeout) as r:
            return r.read()

    def _answer(self, path: str, query: dict | None = None, form: dict | None = None) -> bytes:
        """주소 하나(``form`` 을 주면 폼 POST · 아니면 GET)의 답 바이트 — HTTP 거절 · 못 닿음은 AppError."""
        return ep_session.app_answer(lambda: self._fetch(path, query, form), REFUSALS, SessionExpired, AppError, path=path)

    def login(self) -> None:
        """앱에 들어간다 — SSO 넘김 화면(``_fetch`` — 그 거절은 ``sso_fields`` 가 끊긴 세션으로 가른다)의 토큰 칸을 입구에 POST 해 첫 화면이 오면 선다. 못 들어가면 SessionExpired."""
        form = ep_session.sso_fields(lambda: self._fetch(SSO_PAGE).decode("utf-8", "replace"), SessionExpired, AppError)
        if LANDED not in self._answer(ENTRY, form=form).decode("utf-8", "replace"):
            raise SessionExpired("전자전표 입구가 들이지 않았다 — 사내 세션이 끊겼다")
        self._in = True

    def _read(self, path: str, query: dict) -> bytes:
        """들어간 세션으로 읽는 주소 하나 — 앱이 세션을 잃었다고 하면 SessionExpired."""
        if not self._in:
            self.login()
        raw = self._answer(path, query)
        if LOST.encode() in raw[:400]:
            raise SessionExpired("전자전표가 로그인 정보를 잃었다고 했다")
        return raw

    def monitoring(self, conditions: dict, page: int, rows: int) -> dict:
        """모니터링 목록 한 쪽 — ``conditions`` 는 화면 상세 검색의 칸(``getSearchOption`` 의 이름 · 값은 쉼표로 이은 글자 · 날은 YYYYMMDD)이고
        안 준 칸은 빈 값으로 묻는다. 증빙유형을 안 주면 ``ALL_KINDS``. 답이 JSON 이 아니면 AppError."""
        query = {"currentPage": page, "showCount": rows, "sortField": SORT[0], "order": SORT[1], "searchField": "", "searchValue": "",
                 "doc_name": ALL_KINDS, **conditions}
        raw = self._read(LIST, query)
        try:
            return json.loads(raw)
        except ValueError as exc:
            raise AppError("전자전표 목록의 답이 JSON 이 아니다") from exc

    def detail(self, appno: int) -> str:
        """결재 상세 화면(결재 라인 · 전표내역)의 HTML 글자."""
        return self._read(DETAIL, {"appno": int(appno)}).decode("utf-8", "replace")

    def file_names(self, erpbill: str) -> list:
        """첨부 — 전표마다 [Fileload 열쇠, 파일 이름, …]. 첨부가 없으면 빈 목록."""
        raw = self._read(FILES, {"erpbill": erpbill})
        try:
            return json.loads(raw)
        except ValueError as exc:
            raise AppError("전자전표 첨부 목록의 답이 JSON 이 아니다") from exc

    def file(self, fileload: str, name: str) -> bytes:
        """첨부 파일 하나 — 열쇠가 잰 꼴(``FILELOAD``)이 아니면 묻지 않고 Refused."""
        key = fileload.replace(" ", "")
        if not FILELOAD.fullmatch(key):
            raise Refused(f"첨부 열쇠의 꼴이 아니라 묻지 않는다({key[:30]})")
        return self._read(DOWNLOAD, {"Fileload": key, "filename": name})
