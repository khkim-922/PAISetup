"""내화물 MES 의 손 — 화면이 서버에 보내는 요청(``xplatform.mvc``)을 그대로 보내 읽고 쓴다. 브라우저도 실행기도 안 띄운다.

부르는 꼴 · 명령마다의 인자 · 종료 값은 ``--help`` 가 낸다. 이 머리말은 고치는 사람이 읽는 계약만 든다.

- 세션 — ``Mes`` 는 ep-login 의 앱 쿠키 통(``ep_session.AppSession``)을 물려받는다. EP 쿠키는 ep-login 의 세션 파일에서 받고(명령은
  ``ep_command.guarded_session`` — 인자를 먼저 가리고, 낡은 파일이면 받는 손을 한 번 띄운다), EP 에 따로 로그인하지 않는다. 그 쿠키로 SSO 토큰을 받아 MES 사용자
  확인(``cm000000000-service&sso=1``)을 지나면 선 MES 쿠키를 홈(``STATE_DIR``)에 남겨 다음 부름이 그대로 쓴다. 읽기가 거절되면 세션이
  죽었을 때만(``alive``) 한 번 다시 서고 같은 요청을 한 번 더 보낸다. 쓰기는 다시 보내지 않는다 — 두 번 들어갈 수 있다
- 읽기 · 쓰기 — 화면 파일의 호출(``calls_of``)로 가른다(쓰기의 가름은 ``_is_write`` 가 든다). 쓰기는 보낼 본문을 먼저 보이고 그 판의 열쇠(``ep_command.fingerprint``)를 받아야 보낸다. 보낸 열쇠는
  ``sent_path`` 에 남아 같은 열쇠의 다시 부름은 안 보내고 already · unsure 를 답한다(``sent_before``)
- 이력 — 쓰기가 서면 화면이 하듯 이력 저장(``HISTORY_SERVICE``)을 한 번 보낸다(``history``)
- 녹화 — ``flows`` 가 pktmon 녹화본(pcapng)에서 MES 요청을 뽑아 ``call --from`` 이 받는 꼴로 남긴다. 세션 값은 안 남긴다
- 내는 것 — 표준 출력에 JSON 하나 · ``OUT_BYTES`` 를 안 넘는다. 표 전부는 ``--out`` 폴더의 CSV 로

자동화 코드는 이 파일을 실어 ``Mes`` 를 바로 쓴다 — 쓰기의 열쇠 단계는 명령에만 있다.
"""

from __future__ import annotations

import argparse
import gzip
import html
import http.cookiejar
import json
import pathlib
import re
import struct
import sys
import time
import urllib.error
import urllib.parse
import zlib
from xml.sax.saxutils import escape, quoteattr

HERE = pathlib.Path(__file__).resolve().parent
EP_LOGIN_SCRIPTS = HERE.parents[1] / "ep-login" / "scripts"   # 형제 스킬 — 스킬 홈에 나란히 깔린다
if str(EP_LOGIN_SCRIPTS) not in sys.path:
    sys.path.insert(0, str(EP_LOGIN_SCRIPTS))
import ep_command  # noqa: E402
import ep_session  # noqa: E402
from data_root import data_home  # noqa: E402
from ep_command import EXIT_ARGS, EXIT_OK, EXIT_SESSION, EXIT_STALE, EXIT_TOOL, Stop  # noqa: E402
from ep_session import AppError, SessionExpired, SessionMissing  # noqa: E402,F401 — finish 와 자동화 코드가 mes 에서 찾는 이름

MES = "http://pn.poscochemical.com"
SSO_DOMAIN = urllib.parse.urlsplit(ep_session.SSO_PAGES).hostname   # 토큰을 낸 SSO 의 호스트 — MES 사용자 확인이 받는다
MODULE = "MEPN"                                    # 앱 이름이자 세션 쿠키 이름
APP_PATH = "/xplatform/IspApp/"                     # 앱 정의 · 화면 파일의 자리 — 로그인 없이 받는다
APP_FILE = "IspMEPN.xadl"                           # 실행기가 맨 먼저 받는 앱 정의 — 여기서 MES 쿠키가 선다
SERVICE_URL = MES + "/xplatform.mvc?ServiceName="
LOGIN_SERVICE = "cm000000000-service&sso=1"
MENU_SERVICE = "cm000000000-service&userMenu=1"
HISTORY_SERVICE = "m61history-service&saveConn=1"
SESSION_PARAMS = ("MEPN", "JSESSIONID", "__smVisitorID", "HttpOnly")   # 실행기가 본문 앞에 싣는 쿠키 칸 — 녹화본에서 안 남긴다
LAUNCHER_UA = "XPLATFORM/9.2 Runtmie (compatible; Mozilla/4.0; MSIE7.0; System=Win64)"   # 실행기의 것 그대로(철자도)
BROWSER_UA = "Mozilla/5.0 (Windows NT 10.0; Trident/7.0; rv:11.0) like Gecko"
TIMEOUT = 60
XML_TYPE = "text/xml; charset=UTF-8"   # 서비스 요청 본문의 꼴 — 실행기가 보내는 그대로
STATE_DIR = ".refractory-mes"                       # 홈 아래 — MES 쿠키 · 사용자 · 메뉴를 남긴다
MENU_FILE = "menu.json"
ROW_TYPES = ("insert", "update", "delete")          # 보내는 표의 줄 상태 — 실행기가 짓는 낱말 그대로
EXITS = {EXIT_OK, EXIT_TOOL, EXIT_ARGS, EXIT_SESSION, EXIT_STALE}


# ── 요청 · 응답의 꼴 ─────────────────────────────────────────────────────
def columns_of(table: dict) -> list:
    """보내는 표의 열 ``[{id, type, size}]`` — ``columns`` 를 주면 그 차례(이름만 준 열은 STRING · 256), 아니면 줄에 나온 차례(``_type`` ·
    ``_org`` 는 뺀다)."""
    given = table.get("columns") or []
    if not given:
        for row in table.get("rows", []):
            given += [k for k in row if not k.startswith("_") and k not in given]
    return [{"type": "STRING", "size": 256, **(c if isinstance(c, dict) else {"id": c})} for c in given]


def dataset_xml(name: str, table: dict) -> str:
    """보내는 표 하나 → ``<Dataset>`` — 줄의 ``_type`` 이 줄 상태, 고친 줄의 ``_org`` 가 고치기 전 값(``<OrgRow>``)이다."""
    columns = columns_of(table)
    head = "".join(f'<Column id={quoteattr(c["id"])} type={quoteattr(c["type"])} size={quoteattr(str(c["size"]))}/>' for c in columns)
    cols = [c["id"] for c in columns]
    rows = []
    for row in table.get("rows", []):
        kind = row.get("_type", "")
        if kind and kind not in ROW_TYPES:
            raise Stop(EXIT_ARGS, "args", f"{name} 의 줄 상태 {kind!r} — {' · '.join(ROW_TYPES)} 가운데 하나다")
        cells = "".join(f"<Col id={quoteattr(c)}>{escape(str(row[c]))}</Col>" for c in cols if c in row and row[c] is not None)
        org = row.get("_org")
        if org:
            cells += "<OrgRow>" + "".join(f"<Col id={quoteattr(c)}>{escape(str(org[c]))}</Col>" for c in cols if c in org) + "</OrgRow>"
        rows.append(f"<Row{' type=' + quoteattr(kind) if kind else ''}>{cells}</Row>")
    return f"<Dataset id={quoteattr(name)}><ColumnInfo>{head}</ColumnInfo><Rows>{''.join(rows)}</Rows></Dataset>"


def request_xml(params: dict, tables: dict | None = None) -> str:
    """요청 본문 — 실행기처럼 세션 칸(비운 MEPN · JSESSIONID)을 앞에 두고 조건을 잇고, 보내는 표를 그 뒤에."""
    p = {"MEPN": "", "JSESSIONID": ""}
    p.update(params)
    body = "".join(f'<Parameter id={quoteattr(k)} type="STRING">{escape(str(v))}</Parameter>' for k, v in p.items())
    sets = "".join(dataset_xml(n, t) for n, t in (tables or {}).items())
    return f'<?xml version="1.0" encoding="utf-8"?>\n<Root><Parameters>{body}</Parameters>{sets}</Root>\n'


def decoded(raw: bytes) -> str:
    """응답 글 — UTF-8 로 풀고, 깨진 글자가 나오면 cp949 로 한 번 더."""
    text = raw.decode("utf-8", "replace")
    return raw.decode("cp949", "replace") if "�" in text else text


def ok(got: dict) -> bool:
    """서버가 받아들였나 — XPlatform 의 ``ErrorCode`` 는 0 이상이 받아들임 · 음수가 거절이다. 칸이 없거나 수가 아니면 거절로 본다."""
    try:
        return int(got["code"]) >= 0
    except (TypeError, ValueError):
        return False


def _cells(xml: str) -> dict:
    """``<Col id=…>값</Col>`` 들 → {열: 값} — 값의 엔티티는 푼다."""
    return {k: html.unescape(v) for k, v in re.findall(r'<Col id="([^"]+)">([^<]*)</Col>', xml)}


def parameters(text: str) -> dict:
    """본문의 ``<Parameter>`` 들 → {이름: 값} — 요청이든 응답이든."""
    return {k: html.unescape(v) for k, v in re.findall(r'<Parameter id="([^"]+)"[^>]*>([^<]*)</Parameter>', text)}


def request_tables(text: str) -> dict:
    """본문의 표 → ``call --from`` 이 받는 꼴 ``{이름: {"columns": [{id, type, size}], "rows"}}`` — 줄 상태는 ``_type``, 고치기 전 값은
    ``_org``. 요청이든 응답이든 이 하나로 푼다."""
    out = {}
    for name, inner in re.findall(r'<Dataset id="([^"]+)"[^>]*>(.*?)</Dataset>', text, re.S):
        cols = [dict(re.findall(r'(\w+)="([^"]*)"', c)) for c in re.findall(r"<Column\s+([^>]*)/?>", inner)]
        rows = []
        for attrs, r in re.findall(r"<Row(?=[\s>])([^>]*)>(.*?)</Row>", inner, re.S):
            org = re.search(r"<OrgRow>(.*?)</OrgRow>", r, re.S)
            row = _cells(re.sub(r"<OrgRow>.*?</OrgRow>", "", r, flags=re.S))
            kind = re.search(r'type="(\w+)"', attrs)
            if kind:
                row["_type"] = kind.group(1)
            if org:
                row["_org"] = _cells(org.group(1))
            rows.append(row)
        out[name] = {"columns": [{"id": c.get("id"), "type": c.get("type", "STRING"), "size": c.get("size", "256")} for c in cols], "rows": rows}
    return out


def parse_answer(raw: bytes) -> dict:
    """응답 XML → ``{"code", "message", "params", "datasets": {이름: {"columns": [열 이름], "rows"}}}`` — 줄은 값만 든다."""
    text = decoded(raw)
    params = parameters(text)
    sets = {name: {"columns": [c["id"] for c in t["columns"]],
                   "rows": [{k: v for k, v in r.items() if not k.startswith("_")} for r in t["rows"]]}
            for name, t in request_tables(text).items()}
    return {"code": params.pop("ErrorCode", None), "message": params.pop("ErrorMsg", None), "params": params, "datasets": sets}
# ── 세션 ────────────────────────────────────────────────────────────────
class Mes(ep_session.AppSession):
    """MES 세션 하나 — ``read`` · ``write`` 가 요청을 보내고 ``parse_answer`` 꼴로 낸다. 쿠키 통과 다시 서기는 물려받은 ``AppSession`` 이
    들고, 이 손은 MES 에 들어가기(``enter``)와 사는지 묻기(``alive``)를 짓는다. 자동화 코드는 이것 하나를 오래 들고 쓴다."""
    FOLDER, COOKIE, ADDRESS, BROWSER, NO_USER = STATE_DIR, MODULE, MES, BROWSER_UA, {}

    def enter(self, form: dict) -> dict:
        """SSO 넘김 칸 → 실행 페이지의 토큰(``_token``) → 앱 정의가 세우는 MES 쿠키(``_app_cookie``) → MES 사용자 확인(``_user``). 선 사용자
        한 줄을 낸다."""
        token = self._token(form)
        self._app_cookie()
        return self._user(token)

    @classmethod
    def _token(cls, form: dict) -> str:
        """SSO 넘김 칸을 실행 페이지에 내고 그 페이지가 박은 SSO 토큰을 낸다 — 빈 통으로 보내고 받은 쿠키는 버린다(세션 파일의 EP 쿠키는 회사
        도메인 것이라 이 주소에 안 실리고, 실행 페이지의 쿠키는 MES 쿠키가 아니다). 토큰이 없으면 ``SessionExpired``."""
        page = decoded(cls.request(BROWSER_UA, http.cookiejar.CookieJar(), MES, urllib.parse.urlencode(form).encode(), timeout=TIMEOUT,
                                   where="MES 실행 페이지"))
        token = re.search(r'G_SWP_SSO:g=([^,"]*)', page)
        if not token or not token.group(1):
            raise SessionExpired("MES 실행 페이지에 SSO 토큰이 없다 — 사내 세션이 끊겼다")
        return token.group(1)

    def _app_cookie(self) -> None:
        """실행기가 맨 먼저 받는 앱 정의를 받는다 — 거기서 MES 쿠키가 이 통에 선다."""
        self.request(LAUNCHER_UA, self.jar, MES + APP_PATH + APP_FILE, timeout=TIMEOUT, where="MES 앱 정의")

    def _user(self, token: str) -> dict:
        """MES 사용자 확인 — 선 사용자 한 줄을 낸다. 거절되면 ``SessionExpired``."""
        # 토큰은 실행 페이지가 박아 둔 URL 인코딩 꼴 그대로 넣는다 — 풀면 「SSO Token is not valid」
        got = self._post(LOGIN_SERVICE, {"v_strSsoToken": token, "v_strDomainName": SSO_DOMAIN, "v_strModule": MODULE})
        rows = got["datasets"].get("GDS_USERINFO", {}).get("rows") or []
        if not ok(got) or not rows:
            raise SessionExpired(f"MES 사용자 확인이 거절됐다({got['message'] or got['code']}) — EP 쿠키가 끊겼다")
        return rows[0]

    def _post(self, service: str, params: dict, tables: dict | None = None) -> dict:
        """요청 하나를 보내고 푼 답을 낸다 — 거절이어도 답으로 낸다. 서버가 HTTP 오류로 답했거나 못 닿았으면 ``AppError``(``request``)."""
        return parse_answer(self.request(LAUNCHER_UA, self.jar, SERVICE_URL + service, request_xml(params, tables).encode("utf-8"),
                                         timeout=TIMEOUT, where=f"MES({service})", kind=XML_TYPE))

    def _menu(self) -> dict:
        """메뉴 표 읽기 한 번 — 조건(이 사용자 · 이 앱)은 부르는 그때의 사용자로 짓는다."""
        return self._post(MENU_SERVICE, {"v_strUserId": self.user.get("USER_ID", ""), "v_strModule": MODULE})

    def alive(self) -> bool:
        """세션이 사나 — 메뉴 표 읽기 한 번으로 서버에 묻는다."""
        return ok(self._menu())

    def menu(self) -> dict:
        """메뉴 표 읽기 — 조건에 사용자 번호가 들어 들어간 뒤에 짓고, 거절되면 세션이 죽었을 때만 다시 선다(``again``)."""
        return self.again(self._menu, ok)

    def read(self, service: str, params: dict | None = None) -> dict:
        """읽기 — 거절되면 세션이 죽었을 때만 다시 서서 한 번 더 보낸다(``again``)."""
        return self.again(lambda: self._post(service, params or {}), ok)

    def write(self, service: str, params: dict | None = None, tables: dict | None = None) -> dict:
        """쓰기 — 한 번만 보낸다(다시 보내면 두 번 들어갈 수 있다). 보내기 전에 세션부터 세운다(``ensure``). 보내는 일은 ``post_write``."""
        self.ensure()
        return self.post_write(service, params, tables)

    def post_write(self, service: str, params: dict | None = None, tables: dict | None = None) -> dict:
        """선 세션으로 쓰기 하나를 보낸다 — 세션은 부르는 쪽이 앞서 세웠다(``ensure``). 보낸 뒤 답이 안 오면 들어갔는지 모르니 그 까닭을 붙여
        올린다. 이 앞에서 난 예외는 안 보낸 것이고, 이 안에서 난 ``AppError`` 는 들어갔을 수 있는 것이다."""
        try:
            return self._post(service, params or {}, tables)
        except AppError as exc:
            raise AppError(f"{exc} — 들어갔을 수 있다. 다시 보내기 전에 조회로 들어갔는지부터 본다") from exc

    def ensure(self) -> None:
        """세션이 사나를 묻고, 죽었으면 다시 선다 — 쓰기가 세션 거절로 빠지면 들어갔는지 모르는 채 남는다."""
        if self.standing and self.alive():
            return
        self.login()
        if not self.alive():
            raise SessionExpired("MES 세션이 안 선다 — 다시 서고도 메뉴 표 읽기가 거절됐다")

    def history(self, screen: str, title: str, menu: str, call_id: str, kind: str = "SAVE") -> dict:
        """화면이 조회 · 저장마다 보내는 이력 한 줄 — 「모듈 / 메뉴 / 화면 이름(화면 파일) / 호출 이름」."""
        row = {"EMP_CD": self.user.get("USER_ID", ""), "CONN_TP": kind,
               "RMRK": f"{MODULE} / {menu} / {title}({screen}) / {call_id}", "SERVER_IP": self.user.get("SERVER_IP", "")}
        return self._post(HISTORY_SERVICE, {}, {"GDS_MENU_HISTORY": {"columns": ["EMP_CD", "CONN_TP", "RMRK", "USER_IP", "SERVER_IP"], "rows": [row]}})
# ── 화면 파일 ────────────────────────────────────────────────────────────
CALL_START = re.compile(r"gfn_Transaction\s*\(")
FUNCTION = re.compile(r"function\s+(\w+)\s*\(")
SERVICE_IN = re.compile(r"ServiceName=([\w-]+?)-service(?:&(\w+)=1)?")
ASSIGNED_ACTION = re.compile(r"&(\w+)=1")
ASKS = re.compile(r"gfn_Confirm\w*\s*\(|\bconfirm\s*\(")
READ_ID = re.compile(r"Isp\w*(Init|Search|Find|Lov|Rel|Now|Qty|Chk)\w*$", re.I)   # 조회 꼴의 호출 이름
WRITE_ACTION = re.compile(r"save|ins|upd|del|cncl|cancel|cncle|proc|send|cnfm|reg|appl|clos|make|add|repeat", re.I)   # 쓰기 낱말


def screen_path(screen: str, folders: dict | None = None) -> str:
    """화면 번호(``m310100120``) · 「WK::m310100120.xfdl」 · 「WK/m310100120」 → 앱 자리 아래 경로. 폴더를 모르면 메뉴 표에서 찾는다."""
    s = screen.replace("::", "/").removesuffix(".xfdl")
    if "/" in s:
        return s + ".xfdl"
    folder = (folders or {}).get(s)
    if not folder:
        raise Stop(EXIT_ARGS, "args", f"{s} 의 폴더를 모른다 — menu 로 메뉴 표를 받거나 WK/{s} 꼴로 준다", stepped=True)
    return f"{folder}/{s}.xfdl"


def fetch_screen(path: str) -> str:
    """화면 파일 한 장 — 로그인 없이 받는다."""
    try:
        return decoded(Mes.agent_opener(LAUNCHER_UA, http.cookiejar.CookieJar()).open(MES + APP_PATH + path, timeout=TIMEOUT).read())
    except urllib.error.HTTPError as exc:
        raise Stop(EXIT_ARGS, "args", f"화면 파일이 없다({path} · {exc.code}) — menu 의 file 칸을 본다", stepped=True) from exc
    except (urllib.error.URLError, OSError) as exc:
        raise AppError(f"MES 에 못 닿았다: {exc}") from exc


def _args_of(text: str, start: int) -> tuple[list, int]:
    """``gfn_Transaction(`` 뒤의 인자 — 괄호 · 따옴표를 따라 가장 바깥 쉼표로 가른다. (인자 글 목록, 닫는 괄호 자리)."""
    depth, quote, cur, out, i = 0, "", [], [], start
    while i < len(text):
        ch = text[i]
        if quote:
            cur.append(ch)
            if ch == "\\":
                cur.append(text[i + 1]); i += 1
            elif ch == quote:
                quote = ""
        elif ch in "\"'":
            quote = ch; cur.append(ch)
        elif ch in "([{":
            depth += 1; cur.append(ch)
        elif ch in ")]}":
            if depth == 0:
                out.append("".join(cur).strip()); return out, i
            depth -= 1; cur.append(ch)
        elif ch == "," and depth == 0:
            out.append("".join(cur).strip()); cur = []
        else:
            cur.append(ch)
        i += 1
    return out, i


def _strings(expr: str) -> str:
    """인자 식의 글자 조각만 이어 붙인다 — 변수는 「{이름}」 으로 남긴다."""
    parts = re.findall(r'"((?:[^"\\]|\\.)*)"|\'((?:[^\'\\]|\\.)*)\'|([A-Za-z_][\w.]*(?:\([^()]*\))?)', expr)
    return "".join(a or b or ("{" + c + "}" if c and c != "gfn_Trim" else "") for a, b, c in parts)


def _pairs(expr: str, sep: str = "=") -> list:
    """「a=b:U c=d」 꼴 → [(a, b, 꼬리)] — 표 이름 짝."""
    out = []
    for item in _strings(expr).split():
        if sep in item:
            left, right = item.split(sep, 1)
            name, _, tail = right.partition(":")
            out.append((left, name, tail))
    return out


def _conditions(expr: str) -> list:
    """조건 식 → [{"name", "value"}] — 값은 글자면 그대로, 변수면 「{식}」."""
    flat = re.sub(r"\s+", " ", expr)
    out = []
    for m in re.finditer(r'"\s*([A-Za-z_]\w*)\s*=\s*"\s*\+\s*([^+]+?)(?=\s*\+\s*"|\s*$)|"\s*([A-Za-z_]\w*)=([^" ]*)"?', flat):
        if m.group(1):
            out.append({"name": m.group(1), "value": "{" + m.group(2).strip() + "}"})
        elif m.group(3):
            out.append({"name": m.group(3), "value": m.group(4)})
    return out


def _is_write(call_id: str, actions: list, sent: list, sent_arg: str, asks: bool) -> bool:
    """쓰기냐 — 읽기로 보이는 것만 읽기다. 표를 싣거나(변수로 지은 것도) · 확인을 묻거나 · 호출 이름이 조회 꼴이 아니거나 · 동작
    이름에 쓰기 낱말이 들면 쓰기다. 쓰기를 읽기로 가르면 미리 보기 없이 운영 MES 에 들어가니, 모르면 쓰기 쪽으로 기운다."""
    if sent or asks or sent_arg.strip() not in ("", '""', "''"):
        return True
    return not READ_ID.match(call_id) or any(WRITE_ACTION.search(a) for a in actions)


def calls_of(text: str) -> list:
    """화면 파일의 서버 호출 전부 — 함수 · 호출 이름 · 서비스 · 동작 · 보내는 표 · 받는 표 · 조건 · 읽기냐 쓰기냐(``_is_write``).
    주석 줄은 뺀다. 서비스 주소를 변수로 지은 호출은 그 함수 안의 「&동작=1」 들을 다 댄다."""
    calls = []
    for m in CALL_START.finditer(text):
        line = text[text.rfind("\n", 0, m.start()) + 1:m.start()]
        if line.strip().startswith("//"):
            continue
        args, _ = _args_of(text, m.end())
        if len(args) < 5:
            continue
        heads = list(FUNCTION.finditer(text, 0, m.start()))
        fn = heads[-1] if heads else None
        body = text[fn.start():m.start()] if fn else ""
        url = _strings(args[1])
        found = SERVICE_IN.search(url) or SERVICE_IN.search(body)
        service = found.group(1) if found else ""
        actions = [found.group(2)] if found and found.group(2) else sorted(set(ASSIGNED_ACTION.findall(body)))
        sent = _pairs(args[2])
        call_id = _strings(args[0])
        calls.append({
            "function": fn.group(1) if fn else "", "id": call_id, "service": service, "actions": actions,
            "sends": [{"server": a, "screen": b, "rows": t or "all"} for a, b, t in sent],
            "gets": [{"screen": a, "server": b} for a, b, _ in _pairs(args[3])],
            "params": _conditions(args[4]),
            "kind": "write" if _is_write(call_id, actions, sent, args[2], bool(ASKS.search(body))) else "read",
        })
    return calls


def find_call(text: str, service: str) -> dict | None:
    """「서비스&동작」 에 맞는 화면 호출 — 없으면 None."""
    svc, _, act = service.partition("&")
    svc, act = svc.removesuffix("-service"), act.removesuffix("=1")
    for c in calls_of(text):
        if c["service"] == svc and (not act or act in c["actions"]):
            return c
    return None
# ── 메뉴 ────────────────────────────────────────────────────────────────
MENU_DAYS = 7          # 받아 둔 메뉴 표를 다시 안 받고 쓰는 날 — 메뉴는 드물게 바뀐다
MENU_FORMAT = 1


def menu_rows(mes: Mes, refresh: bool = False) -> list:
    """메뉴 표 — 이름 · 경로 · 화면 번호 · 화면 파일 · 메뉴 코드. 홈에 받아 둔 것부터 쓴다."""
    kept = None if refresh else ep_command.kept(mes.folder() / MENU_FILE, MENU_FORMAT, MENU_DAYS)
    if kept:
        return kept[0]["rows"]
    got = mes.menu()
    if not ok(got):
        raise AppError(f"메뉴 표를 못 받았다({got['message'] or got['code']})")
    rows = []
    for r in got["datasets"].get("GDS_MENU", {}).get("rows", []):
        addr = r.get("EXEC_ADDR", "")
        rows.append({"name": r.get("MENU_NM", ""), "path": r.get("MENU_NM_PATH", ""), "screen": r.get("MN_ID", ""),
                     "file": addr.replace("::", "/") if addr else "", "menu": r.get("MENU_COD", "")})
    ep_command.keep(mes.folder() / MENU_FILE, {"format": MENU_FORMAT, "stamp": time.time(), "rows": rows})
    return rows


def folders_of(rows: list) -> dict:
    """화면 번호 → 폴더 — 메뉴 표의 화면 파일에서."""
    return {r["screen"]: r["file"].split("/", 1)[0] for r in rows if r["screen"] and "/" in r["file"]}


# ── 녹화본 ──────────────────────────────────────────────────────────────
def _packets(path: pathlib.Path):
    """pcapng 의 패킷 — (시각, 프레임). pktmon 이 쓰는 EPB 블록만 본다."""
    buf, i = path.read_bytes(), 0
    while i + 12 <= len(buf):
        kind, ln = struct.unpack_from("<II", buf, i)
        if ln < 12:
            break
        if kind == 6:
            _, hi, lo, cap, _ = struct.unpack_from("<IIIII", buf, i + 8)
            yield hi << 32 | lo, buf[i + 28:i + 28 + cap]
        i += ln


def _segment(frame: bytes):
    """이더넷 · IPv4 · TCP 프레임 → ((보낸 곳, 포트, 받는 곳, 포트), seq, 실은 것). 아니면 None."""
    if len(frame) < 34:
        return None
    off = 14
    kind = struct.unpack_from("!H", frame, 12)[0]
    if kind == 0x8100:
        kind, off = struct.unpack_from("!H", frame, 16)[0], 18
    ip = frame[off:]
    if kind != 0x0800 or ip[9] != 6:
        return None
    ihl, total = (ip[0] & 15) * 4, struct.unpack_from("!H", ip, 2)[0]
    tcp = ip[ihl:total if total >= ihl + 20 else len(ip)]   # 보내는 쪽에서 잡은 큰 패킷(LSO)은 전체 길이 칸이 0 이다
    if len(tcp) < 20:
        return None
    sp, dp, seq = struct.unpack_from("!HHI", tcp, 0)
    return (".".join(map(str, ip[12:16])), sp, ".".join(map(str, ip[16:20])), dp), seq, tcp[(tcp[12] >> 4) * 4:]


def _streams(path: pathlib.Path) -> dict:
    """흐름마다 seq 로 다시 이은 바이트 — pktmon 은 같은 패킷을 여러 번 적어 (흐름, seq) 로 겹침을 거른다."""
    flows = {}
    for at, frame in _packets(path):
        got = _segment(frame)
        if got and got[2]:
            key, seq, data = got
            flows.setdefault(key, {"at": at, "segs": {}})["segs"].setdefault(seq, data)
    out = {}
    for key, f in flows.items():
        data, nxt = bytearray(), None
        for seq, d in sorted(f["segs"].items()):
            nxt = seq if nxt is None else nxt
            if seq + len(d) > nxt:
                data += d[max(0, nxt - seq):]
                nxt = seq + len(d)
        out[key] = (f["at"], bytes(data))
    return out


def _message(data: bytes, at: int = 0) -> tuple[str, bytes, int]:
    """``at`` 에서 시작하는 HTTP 메시지 하나 — (머리, 푼 본문, 다음 메시지 자리). 길이 · 조각 전송 · gzip · deflate 를 푼다.
    없으면 머리가 빈 글자다. 길이를 모르는 본문은 흐름 끝까지다."""
    cut = data.find(b"\r\n\r\n", at)
    if cut < 0:
        return "", b"", len(data)
    head, body, nxt = data[at:cut].decode("latin1"), data[cut + 4:], len(data)
    size = re.search(r"(?im)^content-length:\s*(\d+)", head)
    if size:
        body, nxt = body[:int(size.group(1))], cut + 4 + int(size.group(1))
    elif re.search(r"(?im)^transfer-encoding:\s*chunked", head):
        out, i = bytearray(), 0
        while True:
            end = body.find(b"\r\n", i)
            n = int(body[i:end].split(b";")[0] or b"0", 16) if end > i else 0
            if n == 0:
                break
            out += body[end + 2:end + 2 + n]
            i = end + 4 + n
        tail = body.find(b"\r\n\r\n", i)
        nxt = cut + 4 + (tail + 4 if tail >= 0 else len(body))
        body = bytes(out)
    coding = re.search(r"(?im)^content-encoding:\s*(\w+)", head)
    if coding and coding.group(1).lower() in ("gzip", "deflate"):
        try:
            body = gzip.decompress(body) if coding.group(1).lower() == "gzip" else zlib.decompress(body)
        except (OSError, zlib.error):
            pass
    return head, body, nxt


def _messages(data: bytes) -> list:
    """흐름의 HTTP 메시지 전부 — [(머리, 푼 본문)]. 한 연결에 요청 여럿이 이어 오므로(keep-alive) 길이대로 끊어 다음으로 간다."""
    out, at = [], 0
    while at < len(data):
        head, body, at = _message(data, at)
        if not head:
            break
        out.append((head, body))
    return out


def recorded_calls(path: pathlib.Path) -> list:
    """녹화본의 MES 요청 · 응답 짝 — 시각 차례로. 한 연결의 N 째 요청은 맞은편 흐름의 N 째 응답과 짝이다."""
    streams = _streams(path)
    calls = []
    for (src, sp, dst, dp), (at, data) in sorted(streams.items(), key=lambda kv: kv[1][0]):
        answers = _messages(streams.get((dst, dp, src, sp), (0, b""))[1])
        for n, (head, body) in enumerate(_messages(data)):
            m = re.match(r"POST /xplatform\.mvc\?ServiceName=(\S+) HTTP", head.split("\r\n", 1)[0])
            if m:
                calls.append(_recorded(m.group(1), body, answers[n][1] if n < len(answers) else b""))
    return calls


def _recorded(service: str, body: bytes, answer: bytes) -> dict:
    """녹화한 요청 하나 → ``call --from`` 꼴과 답의 요약. 세션 값은 버린다."""
    text = decoded(body)
    params = {k: v for k, v in parameters(text).items() if k not in SESSION_PARAMS}
    got = parse_answer(answer) if answer else {"code": None, "message": None, "datasets": {}}
    return {"service": service, "params": params, "tables": request_tables(text),
            "answer": {"code": got["code"], "message": got["message"], "datasets": {n: len(d["rows"]) for n, d in got["datasets"].items()}}}
# ── 명령 ────────────────────────────────────────────────────────────────
MOST_ROWS = 50         # 답에 싣는 표마다의 줄 수 — 넘거나 답이 OUT_BYTES 를 넘으면 줄이고, 전부는 --out 의 CSV 로
PREVIEW = "preview"    # 쓰기를 미리 보인 답의 state
SENT = "sent"
SENDING = "sending"    # 보내기 직전에 남기는 열쇠의 끝 — 답을 받으면 SENT 로 바꾼다. 이대로 남은 열쇠는 들어갔는지 모르는 쓰기다
ALREADY, UNSURE = "already", "unsure"   # 남긴 열쇠의 다시 부름 — 보낸 쓰기 · 보냈는데 답을 못 받은 쓰기. 둘 다 다시 안 보낸다
STATE_WORDS = {   # 남긴 열쇠의 다시 부름에 하는 말 — 낱말 하나가 뜻 하나다
    ALREADY: "이 열쇠의 쓰기는 이미 보냈다 — 다시 보내지 않았다(같은 쓰기가 두 번 들어가지 않게). 사람에게 이미 들어갔다고 전한다. 같은 쓰기를"
             " 일부러 한 번 더 넣을 일이면 사람에게 묻고 미리 보기(--key 없이)부터 다시 한다 — 새 열쇠가 나온다",
    UNSURE: "이 열쇠의 쓰기는 보냈는데 답을 못 받아 들어갔는지 모른다 — 다시 보내지 않았다. 다음: 조회로 들어갔는지 보고 사람에게 알린다."
            " 안 들어갔고 사람이 다시 보내라 하면 미리 보기(--key 없이)부터 다시 한다 — 새 열쇠가 나온다",
}
DATA_DIR = "refractory-mes"   # 데이터 뿌리 아래 이 스킬의 폴더 — 뿌리가 없으면 홈의 STATE_DIR
SENT_FILE = "sent.json"       # 보낸 쓰기의 열쇠 — {format, marks: [{key, base, round, state, at, service}]}
SENT_FORMAT = 1
SENT_KEEP = 200               # 남기는 열쇠 수 — 나중 것부터. 사람이 보고 보내는 쓰기라 다시 부름은 몇 분 안에 온다
MORE_OUT, MORE_FILES = "표 전부는 같은 부름에 --out <폴더> 를 더해 CSV 로 받는다", "표 전부는 files 의 CSV 에 있다"   # 표가 잘린 읽기 답의 more


def _pairs_arg(items, what: str) -> dict:
    """「이름=값」 인자들 → dict."""
    out = {}
    for item in items or []:
        name, eq, value = item.partition("=")
        if not eq or not name:
            raise Stop(EXIT_ARGS, "args", f"{what} 는 이름=값 꼴이다: {item!r}")
        out[name] = value
    return out


def _json_file(path: str):
    """JSON 파일 하나 — 못 읽으면 Stop(인자)."""
    try:
        return json.loads(pathlib.Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise Stop(EXIT_ARGS, "args", f"{path} 를 JSON 으로 못 읽었다: {exc}") from exc


def _fit(out: dict, sets: dict, more: str = "") -> dict:
    """답에 표를 싣되 표마다 ``MOST_ROWS`` 줄까지, 답이 ``OUT_BYTES`` 를 넘으면 줄을 덜어 다시 잰다. 덜린 표는 ``shown`` 이 실은 줄 수고,
    덜린 표가 있으면 답의 ``more`` 칸에 나머지를 받는 길(인자 ``more``)을 싣는다."""
    most = MOST_ROWS
    while True:
        out["datasets"] = {n: {"columns": d["columns"], "count": len(d["rows"]), "rows": d["rows"][:most],
                               **({"shown": min(most, len(d["rows"]))} if len(d["rows"]) > most else {})} for n, d in sets.items()}
        out.pop("more", None)
        if more and any("shown" in d for d in out["datasets"].values()):
            out["more"] = more
        if ep_command.size(out) <= ep_command.OUT_BYTES or most <= 1:
            return out
        most = max(1, most * 7 // 8 - 1)


def _write_csv(folder: str, sets: dict) -> list:
    """표마다 엑셀이 여는 CSV 한 장(``ep_command.excel_csv``)을 남기고 경로를 낸다 — 열은 표의 열, 없으면 줄에 나온 이름의 차례다."""
    pathlib.Path(folder).mkdir(parents=True, exist_ok=True)
    paths = []
    for name, d in sets.items():
        columns = d["columns"] or sorted({k for r in d["rows"] for k in r})
        paths.append(ep_command.excel_csv(pathlib.Path(folder) / f"{name}.csv", columns, [[r.get(c, "") for c in columns] for r in d["rows"]]))
    return paths


def do_login(args, mes: Mes) -> dict:
    """MES 세션을 새로 세운다 — 사용자 이름 · 번호 · 부서만 낸다."""
    user = mes.login()
    return {"state": "ok", "user": {k: user.get(k, "") for k in ("USER_ID", "USER_NM", "DEPTNM", "DEPTCD")}}


def do_menu(args, mes: Mes) -> dict:
    """메뉴 표에서 이름 · 경로 · 화면 번호에 낱말이 든 줄 — 낱말이 없으면 화면이 있는 줄 전부."""
    rows = [r for r in menu_rows(mes, args.refresh) if r["file"]]
    if args.find:
        word = ep_session.squash(args.find)
        rows = [r for r in rows if word in ep_session.squash(r["name"] + r["path"]) or word in r["screen"]]
    return ep_command.fit_rows({"count": len(rows)}, "rows", rows, args.start, args.most, lambda n: f"--start {n} 로 이어 본다", ep_command.OUT_BYTES)


def do_screen(args, mes: Mes) -> dict:
    """화면 파일의 서버 호출 — 기본은 조회 · 저장 쪽, ``--all`` 이면 콤보 채우기까지 전부."""
    folders = {} if "/" in args.screen or "::" in args.screen else folders_of(menu_rows(mes))
    path = screen_path(args.screen, folders)
    calls = calls_of(fetch_screen(path))
    if not args.all:
        calls = [c for c in calls if c["kind"] == "write" or not re.match(r"Isp(Init|SearchRel)", c["id"])]
    return {"file": path, "count": len(calls), "calls": calls,
            "next": "call <service>-service&<action>=1 --param 이름=값 … 로 보낸다 — 조건의 {식} 자리는 화면에서 사람이 넣는 값이다"}


def _classify(mes: Mes, service: str) -> tuple:
    """요청의 갈래 — (read · write, 화면 호출, 메뉴 줄). 화면 파일에서 그 호출을 못 찾으면 쓰기로 다룬다."""
    screen = service.split("-service", 1)[0]
    menu = next((r for r in menu_rows(mes) if r["screen"] == screen), None)
    if menu is None or not menu["file"]:
        return "write", None, menu
    call = find_call(fetch_screen(menu["file"]), service)
    return (call["kind"] if call else "write"), call, menu


def _request(args) -> tuple:
    """인자 → (서비스, 조건, 보내는 표) — ``--from`` 의 틀 위에 ``--param`` · ``--dataset`` 이 선다."""
    service, params, tables = args.service, {}, {}
    if args.from_file:
        got = _json_file(args.from_file)
        service = got["service"] if service == "-" else service
        params.update(got.get("params") or {})
        tables.update(got.get("tables") or {})
    params.update(_pairs_arg(args.param, "--param"))
    for name, path in _pairs_arg(args.dataset, "--dataset").items():
        tables[name] = _json_file(path)
    return (service if service.endswith("=1") else service + "=1"), params, tables


def _read(args, mes: Mes, service: str, params: dict) -> dict:
    """읽기 하나를 보내고 표를 답에 싣는다 — ``--out`` 이면 표 전부를 CSV 로도."""
    got = mes.read(service, params)
    if not ok(got):
        raise AppError(f"MES 가 거절했다({got['message'] or got['code']})")
    out = {"state": "ok", "service": service}
    if args.out:
        out["files"] = _write_csv(args.out, got["datasets"])
    return _fit(out, got["datasets"], MORE_FILES if args.out else MORE_OUT)


def sent_path() -> pathlib.Path:
    """보낸 쓰기의 열쇠를 남기는 파일 — 데이터 뿌리가 있으면 그 아래 ``DATA_DIR``, 없으면 홈의 ``STATE_DIR``."""
    return data_home(DATA_DIR, pathlib.Path.home() / STATE_DIR) / SENT_FILE


class SentKeys:
    """보낸 쓰기의 열쇠 파일(``sent_path``) 한 벌 — 읽어 들고, 열쇠 하나의 끝을 남기거나 걷는다. 못 읽으면 빈 벌이다."""

    def __init__(self):
        try:
            raw = json.loads(sent_path().read_text(encoding="utf-8"))
            self.marks = list(raw["marks"]) if raw.get("format") == SENT_FORMAT else []
        except (OSError, ValueError, KeyError, TypeError, AttributeError):
            self.marks = []

    def find(self, key: str) -> dict | None:
        """그 열쇠의 줄 — 없으면 None."""
        return next((m for m in self.marks if m.get("key") == key), None)

    def ticket(self, base: str) -> dict:
        """이 판의 열쇠 — {key, base, round}. 요청의 해시(``base``)를 처음 보이면 그대로, 앞서 보낸(보내다 끊긴) 판이 남았으면 그 가운데 가장 큰
        차례 다음 차례를 더한 새 열쇠다. 쓴 열쇠는 다시 안 서 같은 쓰기를 일부러 한 번 더 넣으려면 미리 보기부터 다시 한다. 차례를 수가 아닌
        가장 큰 값에서 셈 — 오래된 줄이 걷혀도 남은 열쇠를 다시 내지 않는다."""
        rounds = [int(m.get("round") or 0) for m in self.marks if m.get("base") == base]
        n = max(rounds) + 1 if rounds else 0
        return {"key": ep_command.fingerprint({"base": base, "round": n}) if n else base, "base": base, "round": n}

    def mark(self, ticket: dict, state: str, service: str) -> str:
        """그 열쇠의 끝(``state``)을 남긴다 — 같은 열쇠의 줄은 갈아 끼우고 나중 ``SENT_KEEP`` 줄만 둔다. 못 남긴 까닭을 낸다(남겼으면 빈 글자)."""
        self.marks = ([m for m in self.marks if m.get("key") != ticket["key"]]
                      + [{**ticket, "state": state, "at": time.time(), "service": service}])[-SENT_KEEP:]
        return ep_command.keep(sent_path(), {"format": SENT_FORMAT, "marks": self.marks})

    def unmark(self, key: str) -> None:
        """그 열쇠의 줄을 걷는다 — 못 걷으면 「보내는 중」이 남아 다시 부름이 unsure 로 멈춘다(두 번 안 보낸다)."""
        self.marks = [m for m in self.marks if m.get("key") != key]
        ep_command.keep(sent_path(), {"format": SENT_FORMAT, "marks": self.marks})


def sent_before(args, *held) -> dict | None:
    """세션 전에 묻는다(``guarded_session`` 의 ``local``) — ``call --key`` 의 열쇠가 남긴 열쇠면 다시 안 보내고 already(보냈다) · unsure(보냈는데
    답을 못 받았다)를 답한다. 아니면 None 이라 명령이 돈다."""
    if args.command != "call" or not args.key:
        return None
    mark = SentKeys().find(args.key)
    if mark is None:
        return None
    return ep_command.word_answer(STATE_WORDS, ALREADY if mark.get("state") == SENT else UNSURE, key=args.key, service=mark.get("service"),
                                  sent_at=time.strftime("%Y-%m-%d %H:%M", time.localtime(mark.get("at") or 0)))


def _preview(key: str, given: str | None, service: str, params: dict, tables: dict, call, menu) -> dict:
    """쓰기를 안 보내고 보일 판 — 열쇠가 없으면 미리 보기, 다른 열쇠면 낡았다는 답."""
    if given:
        return {"state": ep_command.STALE, "key": key, "message": "미리 본 판과 다르다 — 아무것도 안 보냈다. 이 판을 다시 사람에게 보인다"}
    return {"state": PREVIEW, "key": key, "service": service, "params": params,
            "tables": {n: {"count": len(t.get("rows", [])), "rows": t.get("rows", [])[:MOST_ROWS]} for n, t in tables.items()},
            "screen_call": call, "menu": menu and {"name": menu["name"], "path": menu["path"]},
            "next": f"운영 MES 에 바로 들어간다. 사람이 이 판을 보고 「보내」 하면 같은 인자에 --key {key} 를 더해 다시 부른다"}


def do_call(args, mes: Mes, request: tuple) -> dict:
    """요청 하나(``request`` — 세션 앞 거름 ``_request`` 가 지은 (서비스, 조건, 표)) — 읽기는 바로 보내고, 쓰기는 미리 보인 판의 열쇠(--key)를
    받아야 보낸다(``_send``)."""
    service, params, tables = request
    kind, call, menu = _classify(mes, service)
    if kind == "read" and not tables:
        return _read(args, mes, service, params)
    base = ep_command.fingerprint({"service": service, "params": params, "tables": tables, "user": mes.user.get("USER_ID", "")})
    keys = SentKeys()
    ticket = keys.ticket(base)
    key = ticket["key"]
    if args.key != key:
        return _preview(key, args.key, service, params, tables, call, menu)
    return _send(mes, request, call, menu, keys, ticket)


def _send(mes: Mes, request: tuple, call, menu, keys: "SentKeys", ticket: dict) -> dict:
    """사람이 본 판의 쓰기를 한 번 보내고, 섰으면 이력 한 줄을 남긴다. 보내기 전에 열쇠를 「보내는 중」으로 남기고 답을 받으면 「보냈다」로
    바꾼다 — 같은 열쇠의 다시 부름은 보내지 않는다(``sent_before``). MES 가 거절했으면 안 들어간 것이라 열쇠를 걷는다. 열쇠를 못 남기면
    안 보낸다 — 남지 않은 쓰기는 다시 부름이 또 보낸다."""
    service, params, tables = request
    mes.ensure()                     # 안 보낸 채 나는 끊김 · 못 닿음은 열쇠를 남기기 전에 — 남긴 뒤의 예외는 들어갔을 수 있는 것뿐이다
    why = keys.mark(ticket, SENDING, service)
    if why:
        raise Stop(EXIT_TOOL, "tool", f"보낸 쓰기의 열쇠를 {sent_path()} 에 못 남겨 안 보냈다({why}) — 남기지 못한 쓰기는 다시 부름이 또 보낸다."
                                      " 다음: 그 자리에 쓸 수 있게 된 뒤 같은 명령을 다시 부른다", stepped=True)
    got = mes.post_write(service, params, tables)
    if not ok(got):
        keys.unmark(ticket["key"])
        raise AppError(f"MES 가 거절했다({got['message'] or got['code']}) — 다시 보내기 전에 조회로 들어갔는지부터 본다")
    out = {"state": SENT, "service": service, "message": got["message"]}
    why = keys.mark(ticket, SENT, service)
    if why:   # 쓰기는 들어갔다 — 「보내는 중」이 남아 다시 부름은 unsure 로 멈춘다
        out["key_error"] = why
    if menu:
        # 쓰기는 이미 들어갔다 — 이력이 못 서도 「보냈다」를 잃으면 부르는 쪽이 다시 보내 두 번 들어간다
        try:
            mes.history(menu["file"].replace("/", "::"), menu["name"], menu["menu"], (call or {}).get("id") or "IspSave")
        except AppError as exc:
            out["history_error"] = str(exc)
    return _fit(out, got["datasets"])


def do_flows(args) -> dict:
    """녹화본의 MES 요청 — 서비스 이름에 낱말이 든 것만. --out 이면 하나씩 call --from 꼴의 JSON 으로 남긴다."""
    calls = [c for c in recorded_calls(pathlib.Path(args.pcap))
             if HISTORY_SERVICE not in c["service"] and "getNoticeInfo" not in c["service"] and (not args.find or args.find in c["service"])]
    if args.out:
        root = pathlib.Path(args.out)
        root.mkdir(parents=True, exist_ok=True)
        for i, c in enumerate(calls):
            path = root / f"{i:03d}_{re.sub(r'[^A-Za-z0-9_-]+', '_', c['service'])}.json"
            ep_command.keep(path, {"service": c["service"], "params": c["params"], "tables": c["tables"]})
            c["file"] = str(path)
    return ep_command.fit_rows({"count": len(calls)}, "calls", calls, args.start, args.most, lambda n: f"--start {n} 로 이어 본다", ep_command.OUT_BYTES)


def parser() -> argparse.ArgumentParser:
    """명령마다의 인자 — --help 가 이것에서 선다."""
    ap = argparse.ArgumentParser(prog="mes.py", formatter_class=argparse.RawDescriptionHelpFormatter,
                                 description="내화물 MES 를 화면이 보내는 요청 그대로 읽고 쓴다",
                                 epilog=ep_command.exit_legend(EXITS, {EXIT_STALE: "쓰기의 --key 가 지금 판과 다르다"}))
    sub = ap.add_subparsers(dest="command", required=True)
    sub.add_parser("login", help="MES 세션을 새로 세운다(다른 명령은 필요할 때 스스로 선다)")
    p = sub.add_parser("menu", help="메뉴 이름 → 화면 번호 · 화면 파일")
    p.add_argument("find", nargs="?", help="메뉴 이름 · 경로 · 화면 번호의 낱말")
    p.add_argument("--refresh", action="store_true", help=f"받아 둔 메뉴 표({MENU_DAYS} 날)를 버리고 새로 받는다")
    p = sub.add_parser("screen", help="화면 파일의 서버 호출 — 서비스 · 동작 · 조건 · 보내는 표 · 읽기냐 쓰기냐")
    p.add_argument("screen", help="화면 번호(m310100120) · WK/m310100120 · 메뉴의 file 칸")
    p.add_argument("--all", action="store_true", help="콤보 채우기(Init · SearchRel) 호출까지")
    p = sub.add_parser("call", help="요청 하나 — 읽기는 바로, 쓰기는 미리 보기 → --key")
    p.add_argument("service", help="<화면번호>-service&<동작>=1 (screen 의 service · actions). --from 이면 - 로 그 파일의 것")
    p.add_argument("--param", action="append", metavar="이름=값", help="조건 — 여러 번")
    p.add_argument("--dataset", action="append", metavar="이름=파일", help="보내는 표 — {columns, rows} JSON. 줄의 _type 이 insert · update · delete, 고친 줄의 _org 가 고치기 전 값")
    p.add_argument("--from", dest="from_file", metavar="파일", help="flows --out 이 남긴 요청 하나를 틀로 — --param · --dataset 이 그 위에 선다")
    p.add_argument("--key", help="쓰기 — 미리 본 판의 열쇠. 이미 보낸 열쇠면 다시 안 보내고 already(답을 못 받은 쓰기는 unsure)")
    p.add_argument("--out", metavar="폴더", help="읽기의 표 전부를 표마다 CSV 로")
    p = sub.add_parser("flows", help="pktmon 녹화본(pcapng)의 MES 요청 — 저장 한 번을 녹화해 call --from 의 틀로")
    p.add_argument("pcap")
    p.add_argument("--find", help="서비스 이름의 낱말")
    p.add_argument("--out", metavar="폴더", help="요청마다 call --from 꼴의 JSON 을 남긴다")
    for name in ("menu", "flows"):
        sub.choices[name].add_argument("--start", type=int, default=0, help="몇째 줄부터")
        sub.choices[name].add_argument("--most", type=int, default=60, help="몇 줄까지")
    return ap


HANDS = {"login": do_login, "menu": do_menu, "screen": do_screen, "call": do_call}
GUARDS = {"call": _request}   # 세션을 받기 전에 가리는 인자 — 세션이 없어도 인자 오류가 먼저 나온다
# 쓰기도 남은 세션 파일부터 돈다 — 쓰기의 끊김은 보내기 전(``ensure``)에만 올라 다시 돌아도 두 번 안 보낸다. 읽기냐 쓰기냐는 세션을 쥔 뒤에야 안다


def main(argv=None) -> int:
    """명령 하나 — JSON 답 하나와 종료 값."""
    ep_command.utf8_out()
    args = parser().parse_args(argv)
    if args.command == "flows":
        return ep_command.finish(lambda app: do_flows(args), "mes", HERE)
    return ep_command.finish(lambda app: ep_command.guarded_session(args, GUARDS, lambda a, f, *held: HANDS[a.command](a, app.Mes(f), *held),
                                                                    (app.SessionExpired, app.SessionMissing), (), local=app.sent_before),
                             "mes", HERE, stale=ep_command.STALE)


if __name__ == "__main__":
    sys.exit(main())
