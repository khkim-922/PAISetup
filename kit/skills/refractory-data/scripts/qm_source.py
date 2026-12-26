"""품질관리에서 원장 하나의 하루치를 받아 오는 자리 — 지금은 화면 서비스(``xplatform.do``)다. 망에 닿는 조각은 이것뿐이다.

부르는 꼴::

    src = ScreenSource()                               # 로그인 없이 선다
    table = src.fetch(spec, "20261201", "20261209", turn)   # {"columns", "types", "rows", "stray"} — rows 의 줄마다 _day 가 든다
    src.call("q110205120-service&init=1", {})          # 화면 서비스 하나 — parse_answer 꼴(콤보 코드 · 처음 보는 화면)
    src.screen("q110205120")                           # 화면 파일의 글 — 호출은 xplatform.calls_of 가 읽는다

원장 정의 하나(``spec`` — ``qm_ledgers.toml`` 의 한 벌)가 서비스 · 동작 · 날짜 조건 · 고정 조건 · 받을 표 · 그 표의 날 열을 든다(칸의 뜻은 그 파일의 머리). 받는 쪽은
기간 하나를 보내고 받은 줄을 날 열로 날마다 가른다 — 기간이 그 날들의 합과 같은 줄을 낸다는 것은 원장 정의마다 잰 사실이다.

DB 직접 연결로 바꿀 때는 같은 ``fetch`` 를 내는 다른 받는 쪽을 짓는다 — 원장 · 명령은 ``fetch`` 의 답 꼴만 본다.
"""

from __future__ import annotations

import http.cookiejar
import re
import urllib.request

import day_ledger
import request_limit
import xplatform
from day_ledger import NUMERIC, BadLedger, day_as, day_of, seat  # day_ledger 가 형제 스킬 ep-login 의 자리를 sys.path 에 넣는다
import ep_session

QM = "http://qm.poscochemtech.com"
SERVICE_URL = QM + "/xplatform.do?ServiceName="
APP_PATH = "/IspApp/"                               # 앱 정의 · 화면 파일의 자리 — 로그인 없이 받는다
TIMEOUT = 180                                       # 제품 검사실적은 9 일에 10 초 남짓 — 석 달이면 분 단위로 간다
LEDGER_FILE, LEDGER_ENV = "qm.sqlite", "QM_LEDGER"   # 원장 파일 · 그 자리를 바꾸는 환경값(검사가 임시 자리를 세운다)
MODULE = "MEQM"                                     # 앱 이름 — 메뉴 · 권한 조회가 받는다


PACE = ep_session.Pace("refractory-qm")   # 이 PC 의 모든 명령이 품질관리 한 줄 — 서비스 요청 · 화면 파일이 함께 지난다(MES 와는 다른 줄 · 한 번에 하나 — 간격은 ep-login 의 server_pace.toml)
# 요청 하나가 못 선 까닭의 말(``ep_session.app_answer`` 가 칸을 채운다) — 시한 넘김이면 그 표지(slow)로 명령의 끝이 「다음」을 바꾼다
REFUSALS = ep_session.Refusals(http="품질관리가 HTTP {code} 로 답했다({where})",
                           unreachable="품질관리에 못 닿았다({where}): {exc} — 시한 넘김이 아니면 사내망 PC 인가부터 본다")
SCREEN_REFUSALS = ep_session.Refusals(http="화면 파일이 없다({screen} · HTTP {code}) — 화면 번호는 메뉴의 MN_ID 다", unreachable=REFUSALS.unreachable)


def ledger_path():
    """품질관리 원장 파일의 자리 — ``day_ledger.ledger_path`` 에 이 손의 파일 이름 · 환경값을 준다."""
    return day_ledger.ledger_path(LEDGER_FILE, LEDGER_ENV)


class QmError(Exception):
    """품질관리가 거절했거나 못 닿았다 — 까닭이 메시지다."""


class ScreenSource:
    """화면 서비스로 받는 쪽 — 세션이 없다(서버가 쿠키를 안 본다)."""

    def screen(self, screen: str) -> str:
        """화면 파일(``.xfdl``)의 글 — 화면 번호(``q110205120``)를 앱 폴더에서 받는다(``answer``). 없으면 ``QmError``."""
        url = f"{QM}{APP_PATH}{MODULE}/{screen}.xfdl"
        return xplatform.decoded(answer(url, None, SCREEN_REFUSALS, where=url, screen=screen))

    def call(self, service: str, params: dict, turn: request_limit.Turn | None = None) -> dict:
        """화면 서비스 하나 → ``xplatform.parse_answer`` 꼴 — 거절 · HTTP 오류 · 못 닿음이면 ``QmError``. ``turn`` 은 부르는 명령이 끝을 물은 판이고,
        없으면 이 읽기 하나의 끝을 여기서 묻는다(걸리면 안 보내고 ``request_limit.Held``)."""
        if turn is None:
            with request_limit.direct(ledger_path(), request_limit.QM, service, params) as own:
                return self.call(service, params, own)
        got = xplatform.parse_answer(answer(SERVICE_URL + service, xplatform.request_xml(params, None).encode("utf-8"), REFUSALS, turn, where=service))
        if not xplatform.ok(got):
            raise QmError(f"품질관리가 거절했다({service}): {xplatform.refusal(got)}")
        return got

    def fetch(self, spec: dict, first: str, last: str, turn: request_limit.Turn, period: bool = False) -> dict:
        """원장 하나의 ``first`` ~ ``last``(``YYYYMMDD``) — 받을 표의 ``{"columns", "types", "rows", "stray"}`` 이고 rows 의 줄마다 ``_day`` 가
        든다. 동작이 여럿이면 동작마다 받아 ``key`` 로 합친다(``merged``). ``melt`` 가 있으면 항목 열을 줄로 펼친다(``melted``). ``keep`` 에 안 맞는 줄은 버린다. 날은 ``dates.column`` 의 값이고,
        그 칸이 없는 원장은 요청한 날 하나다(``first == last`` 여야 한다 — ``period`` 이면 기간 한 판을 받아 줄을 다 ``first`` 에 앉힌다. 부르는
        쪽이 날을 버린다). 기간 밖 · 날로 안 읽히는 줄은 ``stray`` 다(``day_ledger.seat``)."""
        column = spec["dates"].get("column")
        if not column and first != last and not period:
            raise QmError(f"날 열이 없는 원장은 하루씩 받는다({spec['service']} · {first}~{last})")
        table = None
        for action in spec["actions"]:
            got = self._table(spec, action, first, last, turn)
            table = got if table is None else merged(table, got, spec["key"], action)
        if spec.get("melt"):
            table = melted(table, spec["melt"])
        keep = spec.get("keep", {})
        kept = (row for row in table["rows"] if all(row.get(c) == v for c, v in keep.items()))
        rows, stray = seat(kept, lambda row: day_of(row.get(column, "")) if column else first, first, last)
        return {"columns": table["columns"], "types": table["types"], "rows": rows, "stray": stray}

    def _table(self, spec: dict, action: str, first: str, last: str, turn: request_limit.Turn) -> dict:
        """동작 하나로 받은 표 ``{"columns", "types", "rows"}`` — 답에 그 표가 없으면 ``BadLedger``(원장 정의의 표 이름이 틀렸거나 화면 서비스가 바뀌었다 — MES 와 같은 인자 쪽)."""
        params = {**spec.get("fixed", {}), spec["dates"]["from"]: day_as(first, spec), spec["dates"]["to"]: day_as(last, spec)}
        service = f"{spec['service']}&{action}=1"
        got = self.call(service, params, turn)
        table = got["datasets"].get(spec["dataset"])
        if table is None:
            raise BadLedger(f"답에 표 {spec['dataset']} 가 없다({service}) — 온 표: {', '.join(got['datasets']) or '없음'}")
        return {"columns": table["columns"], "types": table["types"], "rows": table["rows"],
                "names": got["datasets"].get(spec.get("melt", {}).get("names", ""), {}).get("rows", [])}


def answer(url: str, body: bytes | None, said: ep_session.Refusals, turn: request_limit.Turn | None = None, **more) -> bytes:
    """요청 하나의 답 바이트 — 형제 앱 손과 같은 길(ep-login 의 ``AppSession.agent_opener`` — 프록시 없이 · 실행기 UA · 넘김은 따른다)로, 앞
    요청의 답 뒤 줄의 간격이 지나야 보낸다(``PACE``) — 그때 ``turn`` 이 센다(화면 파일은 안 센다). 쿠키는 안 남긴다(서버가 안 본다). HTTP 오류 · 못 닿음은 ``said`` 의 말을 단
    ``QmError`` 이고, 시한 넘김이면 ``slow`` 표지가 붙는다(``ep_session.app_answer``)."""
    req = urllib.request.Request(url, body, {"Content-Type": xplatform.XML_TYPE} if body is not None else {})
    with PACE:
        if turn:
            turn.count()
        return ep_session.app_answer(lambda: ep_session.AppSession.agent_opener(xplatform.LAUNCHER_UA, http.cookiejar.CookieJar())
                                     .open(req, timeout=TIMEOUT).read(), said, QmError, QmError, **more)


ITEM_COLUMN = re.compile(r"^([A-Z0-9]{8})_(\w+)$")   # 넓은 꼴 화면의 항목 열 「<항목 코드 8 자>_<값 종류>」 — G6P4N080_CERT_VAL
ITEM_CD, ITEM_NM = "ITEM_CD", "ITEM_NM"              # 펼친 표에 더하는 열 — 항목 코드 · 항목 이름


def melted(table: dict, melt: dict) -> dict:
    """항목마다 값 종류 열을 늘어놓은 넓은 표 → 「줄 × 항목」 한 줄씩의 긴 표. 열은 항목 열이 아닌 열 · ``ITEM_CD`` · ``ITEM_NM`` · ``melt.fields``
    차례다(서버가 낸 항목이 늘어도 열은 같다). 값이 하나도 없는 항목은 줄을 안 낸다. 이름은 같은 답의 ``melt.names`` 표(항목 코드 →
    이름)에서 붙이고, 없으면 빈 칸이다. ``melt.fields`` 밖의 값 종류가 값을 들고 오면 ``QmError`` — 버리면 그 값이 조용히 사라진다."""
    fields = melt["fields"]
    plain = [c for c in table["columns"] if not ITEM_COLUMN.match(c)]
    kinds = dict(zip(table["columns"], table["types"]))
    names = {r.get(melt.get("code", "INSPT_ITEM_CD")): r.get(melt.get("name", "INSPT_ITEM_NM")) for r in table.get("names", [])}
    rows = []
    for row in table["rows"]:
        items: dict[str, dict] = {}
        for col, value in row.items():
            m = ITEM_COLUMN.match(col)
            if not m or not (value or "").strip():
                continue
            if m.group(2) not in fields:
                raise QmError(f"항목 열 {col} 가 값({value!r})을 들었는데 원장 정의의 melt.fields 에 {m.group(2)} 가 없다 — 정의에 더한다")
            items.setdefault(m.group(1), {})[m.group(2)] = value
        base = {c: row.get(c) for c in plain}
        rows += [{**base, ITEM_CD: code, ITEM_NM: names.get(code), **vals} for code, vals in sorted(items.items())]
    numeric = {m.group(2) for c, t in kinds.items() if (m := ITEM_COLUMN.match(c)) and t.lower() in NUMERIC}
    field_types = ["float" if f in numeric else "string" for f in fields]   # 한 항목이라도 수 꼴이면 그 값 종류 열은 수다
    return {"columns": [*plain, ITEM_CD, ITEM_NM, *fields], "types": [kinds[c] for c in plain] + ["string", "string", *field_types], "rows": rows}


def merged(table: dict, more: dict, key: list, action: str) -> dict:
    """같은 줄을 다른 열로 채운 두 표를 하나로 — 열은 ``table`` 의 차례 뒤에 ``more`` 에만 있는 열을 잇고, 줄은 ``key`` 로 맞춰 빈 칸만
    채운다. 한 표 안에 key 가 같은 줄이 있거나, 두 표의 줄 묶음이 다르거나, 같은 칸의 값이 어긋나면 ``QmError`` — 동작끼리 같은 줄을 낸다는 잰 사실이 무너졌다."""
    cols = table["columns"] + [c for c in more["columns"] if c not in table["columns"]]
    types = table["types"] + [t for c, t in zip(more["columns"], more["types"]) if c not in table["columns"]]
    by_key = {tuple(r.get(k) for k in key): dict(r) for r in table["rows"]}
    theirs = {tuple(r.get(k) for k in key): r for r in more["rows"]}
    if len(by_key) != len(table["rows"]) or len(theirs) != len(more["rows"]):
        raise QmError(f"동작 {action} 을 합치는데 key {key} 가 같은 줄이 둘 넘게 있다 — 합치면 줄이 사라진다. 원장 정의의 key 를 다시 잰다")
    if by_key.keys() != theirs.keys():
        raise QmError(f"동작 {action} 의 줄이 앞 동작의 줄과 다르다({len(theirs)} 줄 · {len(by_key)} 줄) — 원장 정의의 actions 를 다시 잰다")
    for k, row in theirs.items():
        mine = by_key[k]
        for c, v in row.items():
            if not (v or "").strip():
                continue
            if (mine.get(c) or "").strip() and mine[c] != v:
                raise QmError(f"동작 {action} 이 {k} 의 {c} 를 앞 동작과 다르게 낸다({mine[c]!r} · {v!r}) — 원장 정의의 actions 를 다시 잰다")
            mine[c] = v
    return {"columns": cols, "types": types, "rows": list(by_key.values())}
