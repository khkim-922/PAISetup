"""전자전표 명령(find · show · save)의 몸 — 찾는 기간과 건수를 가리고, 답에 어느 칸(결재 시각 · 적요 · 금액)을 실을지와 첨부를 어느 폴더에 남길지를 정하고, 서버에는 곁의 ``eacc.py`` 로 묻는다.

부르는 꼴 · 인자 · 종료 값은 ``--help`` 가 낸다. 짜임 — ``main`` 이 세션 전 거름(``GUARDS``)의 값을 세션 한 판(``ep_command.guarded_session``) 안에서 명령의 손(``HANDS``)에
넘긴다. ``find`` 는 거르는 칸을 한 해씩 끊은 물음들(``pieces_of``)로 목록을 모아(``gather``) 줄로 고르고(``row_of``), ``show`` 는 전표마다의
줄 · 결재 라인(``approvals``) · 전표내역(``entries``) · 첨부를 모으고, ``save`` 는 첨부를 받아 폴더에 쓴다(``save_files``). 앱에 아무것도 쓰지 않는다 — PC 에 남는 것은
``find --out`` 의 표와 ``save`` 가 받은 파일뿐이다.
"""

from __future__ import annotations

import argparse
import html
import json
import pathlib
import re
import sys
from datetime import date, timedelta
from decimal import Decimal, InvalidOperation

HERE = pathlib.Path(__file__).resolve().parent
MAIL_SCRIPTS = HERE.parents[1] / "company-mail" / "scripts"   # 형제 스킬 — 첨부를 파일로 남기는 손(``attachments``)이 산다
sys.path.insert(0, str(HERE.parents[1] / "ep-login" / "scripts"))   # 형제 스킬 — ``-I`` 로 돌면 어느 폴더도 sys.path 에 없다
import ep_command  # noqa: E402
import ledger_core  # noqa: E402
from ep_command import EXIT_ARGS, EXIT_OK, EXIT_SESSION, EXIT_TOOL, Stop  # noqa: E402

BILL = re.compile(r"\d{10}")                  # 전표번호의 꼴 — SAP 전표번호(BKPF.BELNR) 열 자리
DAY = re.compile(r"\d{8}")                    # 전기일의 꼴 — YYYYMMDD
YEAR = re.compile(r"\d{4}")                   # 회계년도의 꼴
MOST = 30                                     # find 의 답에 싣는 줄의 끝 — 우리가 정한 값이다(화면이 준 값이 아니다)
PAGE = 100                                    # find --out 이 한 번에 청하는 줄 수 — 서버가 덜 주면 덜 준 대로 잇고, 끝내 모자라면 답이 말한다
ASK_ROWS = 3000                               # 걸린 줄이 이만큼을 넘으면 다 받기 전에 사용자에게 묻는다
SPAN_DAYS = 366                               # 물음 하나가 덮는 날의 끝 — 한 해(윤년까지). 더 긴 기간은 이만큼씩 끊어 묻는다
MOST_ASKS = 5                                 # 기다리는 채로 차례로 묻는 물음의 끝 — 넓은 목록은 물음 하나가 서버에서 수십 초 돈다
WIDE_DAYS = 31                                # 좁히는 칸(NARROWS) 없이 묻는 기간의 끝 — 전사를 길게 훑는 물음은 서버가 무겁다. 우리가 정한 값이다
MOST_BILLS = 20                               # show · save 한 판의 전표 수
# find 의 거르는 칸 — (인자, 앱의 칸, 꼴, 도움말). 꼴: list 쉼표로 여럿 · pick 이름 표(eacc 의 표)에서 여럿 · text 말 하나 · flag 고르기 하나.
# 화면 상세 검색의 칸 전부다 — 날 기간 셋(전기일 · 증빙일 · 지급기산일)과 총액 기간은 DATES · --min · --max 가 든다
FILTERS = (
    ("--bill", "erpbill", "list", "전표번호(쉼표로 여럿)"),
    ("--kind", "doc_name", "pick:KINDS", "증빙유형"),
    ("--approval", "approval_status", "pick:APPROVALS", "결재상태"),
    ("--state", "billstatus", "pick:BILL_STATES", "전표상태"),
    ("--site", "bupla", "pick:SITES", "사업장"),
    ("--year", "erpbillyear", "list", "회계년도(쉼표로 여럿)"),
    ("--account", "glcode", "list", "G/L 계정 코드(쉼표로 여럿)"),
    ("--tax", "taxcode", "list", "세금코드(쉼표로 여럿)"),
    ("--pay", "zuonr", "list", "지급조건 코드(쉼표로 여럿 · B004 따위)"),
    ("--drafter", "appname", "list", "기안자 이름(쉼표로 여럿 · 이름 그대로)"),
    ("--dept", "deptname", "list", "부서명(쉼표로 여럿 · 이름 그대로)"),
    ("--text", "document_title", "text", "적요에 든 말"),
    ("--title", "document_subject", "text", "결재문서 제목에 든 말"),
    ("--checked", "check_status", "flag:1,0", "확인처리 — 1 확인 · 0 미확인"),
    ("--bank-changed", "bank_change_flag", "flag:Y,N", "계좌변경 여부 — Y · N"),
)
NARROWS = ("erpbill", "bupla", "glcode", "appname", "deptname", "document_title", "document_subject", "amount_start", "amount_end")   # 하나라도 있으면 전사를 훑는 물음이 아닌 칸
DATES = (("posted", "budat", "전기일"), ("evidence", "bldat", "증빙일"), ("pay-start", "zuonr", "지급기산일"))   # (인자 머리, 앱 칸 머리, 이름)
ROW = (   # 줄에 싣는 칸 — (답의 이름, 앱의 칸). 차례가 답의 차례다
    ("bill", "ERPBILL"), ("year", "ERPBILLYEAR"), ("kind", "DOC_NAME_TEXT"), ("posted", "BUDAT"), ("evidence_date", "BLDAT"),
    ("text", "ZUONR2"), ("title", "TITLE"), ("total", "WRBTR1"), ("supply", "FWBAS2"), ("tax", "WRBTR2"), ("account", "HKONT3"),
    ("account_name", "HKONT3_TEXT"), ("drafter", "APPNAME"), ("dept", "DEPTNAME"), ("approver", "TARGETLAST_B"),
    ("approval", "GWSTATUS_TEXT"), ("bill_state", "BILLSTATUS"), ("drafted", "APPDATE"), ("vendor", "LIFNR"), ("appno", "APPNO"),
    ("value_date", "NEWKO"), ("pay_term", "HKONT1"), ("extra_cost", "ADDEXP2"), ("tax_code", "MWSKZ_00"), ("site", "BUPLA_TEXT"),
    ("business_area", "DEPTFULLNAME"), ("doc_total", "TOTALAMOUNT"), ("doc_count", "TOTALGROUP"), ("checker", "CHECKER_NAME"),
    ("bank_changed", "BILFEE"),
)   # 화면의 계좌번호 · 예금주 · 은행 칸은 싣지 않는다 — 모델 대화에 올릴 까닭이 없다
APPROVAL_ROW = re.compile(r"<tr>\s*<td[^>]*>([^<]*결재라인[^<]*)</td>(.*?)</tr>", re.S)   # 상세 화면의 결재 라인 한 줄
CELL = re.compile(r"<td[^>]*>(.*?)</td>", re.S)
APPROVAL_KEYS = ("line", "state", "name", "dept", "role", "at", "empno")   # 결재 라인 한 줄의 칸 — 화면의 열 차례
ENTRY_TABLE = re.compile(r'<table[^>]*id="gwpostingHder"[^>]*>(.*?)</table>', re.S)   # 상세 화면의 전표내역 표
ENTRY_KEYS = {"증빙구분": "kind", "전표번호": "bill", "계정": "account_name", "코스트센터": "cost_center", "오더번호": "order",
              "WBS": "wbs", "자산": "asset", "총액(부가세)": "total", "요약": None, "상세": None, "파일": None}   # 열 제목 → 답의 이름(None 은 단추 칸). 없는 제목은 그대로 싣는다
AMOUNT = re.compile(r"^(.*?)\s*\((.*)\)$")       # 총액 칸 — 「총액 (부가세)」
NO_ENTRIES = "상세 화면에서 전표내역 줄을 못 읽었다 — 화면에서 본다"
NEXT_FIND = "다음: 결재 흐름 · 첨부는 show <전표번호 …>(여럿을 한 번에)"
REST = "전부와 합계는 같은 명령에 --out <파일.json|파일.md> 을 붙여 받는다"
NEXT_TABLE = "다음: 물음에 든 것은 이 표에서 센다 · 엑셀로 건넬 표면 이 파일로 스킬 report-plan 의 엑셀 안내를 따라 짓는다"
TOO_MANY = ("받지 않았다 — 걸린 전표가 {count} 줄이라 목록을 {asks} 번 더 물어야 한다. 다음: 사용자에게 그 수를 말하고 다 받을지, 기간 · 부서 따위로"
            " 줄일지 묻는다. 다 받자고 하면 같은 명령에 --long 을 붙여 배경으로 띄운다")
SHORT = "목록이 {count} 줄이라고 했는데 {got} 줄만 왔다 — 빠진 줄이 있어 합계를 안 낸다. 다음: 기간을 줄여 다시 받는다"
TOO_LONG = ("찾는 기간이 길어 한 해씩 {asks} 번을 차례로 물어야 한다. 다음: 사용자에게 그 기간이 다 드는지 묻고 줄인다. 다 든다고 하면 같은 명령에 --long 을"
            " 붙여 배경으로 띄운다")
TOO_WIDE = ("서버에 묻지 않았다 — 좁히는 칸 없이 전사 전표를 {days} 일치 훑는 물음이라 서버가 무겁다. 다음: 물음에 든 것으로 --dept · --drafter · --site · --account ·"
            " --text · --title · --min 가운데 하나를 더하거나, 기간을 {most} 일 안으로 준다(여러 달로 쪼개 되풀이하지 않는다). 사용자의 물음이 본디 전사의"
            " 긴 기간이면 같은 명령에 --company-wide 를 붙인다")
EMPTY = "이 조건으로는 걸린 전표가 없다. 다음: 좁히는 칸은 둔 채 한 번에 하나만 바꿔 다시 찾는다 — {steps}. 그래도 없으면 찾은 조건과 함께 없다고 전한다"
EMPTY_BILL = "전자전표 모니터링에 이 전표번호가 없다 — 전자전표로 올라온 전표만 든다. 다음: 받은 번호와 글자를 맞춰 보고, 맞으면 SAP 에서 바로 친 전표일 수 있다고 전한다"
EMPTY_STEPS = (   # 0 건일 때 가볍게 이어 찾는 길 — (이 칸을 걸었으면, 그 길). 차례가 해 볼 차례다
    (("deptname",), "부서명은 전자전표에 적힌 글자 그대로만 걸린다: find --drafter <그 부서 사람 이름> 의 줄에 선 dept 를 그대로 --dept 에 준다(내 부서면 내 이름)"),
    (("appname",), "기안자는 이름 전부를 그대로 준다"),
    (("document_title", "document_subject"), "적요 · 제목의 말을 더 짧은 한 낱말로 줄인다"),
    (("doc_name", "approval_status", "billstatus", "erpbillyear", "taxcode", "zuonr", "check_status", "bank_change_flag"), "증빙유형 · 상태처럼 곁에 건 칸을 뺀다"),
    (("budat_start", "bldat_start", "zuonr_start"), "물음에 기간이 없었으면 그 앞 한 해로 옮긴다"),
)
REPEATED = "같은 전표가 여러 줄로 와 합계를 안 낸다 — 총액은 전표마다의 값이라 줄마다 더하면 부푼다. 다음: 전표번호로 묶어 센다"
NEXT_SHOW = "다음: 첨부를 읽으려면 save <전표번호> --out <폴더> 로 받아 그 파일을 연다"


def bill_of(text: str) -> str:
    """전표번호 인자 — 열 자리가 아니면 Stop(인자)."""
    word = (text or "").strip()
    if not BILL.fullmatch(word):
        raise Stop(EXIT_ARGS, "args", f"전표번호는 열 자리 숫자다: {word!r}. 다음: BI · 메일에서 받은 번호를 그대로 준다")
    return word


def bills_of(words: list) -> list:
    """전표번호 인자들(빈칸 · 쉼표로 여럿) → 겹치지 않는 번호 목록 — 꼴이 아니거나 ``MOST_BILLS`` 를 넘으면 Stop(인자)."""
    bills = list(dict.fromkeys(bill_of(w) for word in words for w in word.split(",") if w.strip()))
    if not bills:
        raise Stop(EXIT_ARGS, "args", "전표번호를 하나는 준다")
    if len(bills) > MOST_BILLS:
        raise Stop(EXIT_ARGS, "args", f"한 번에 {MOST_BILLS} 건까지다: {len(bills)} 건. 다음: 물음에 드는 것만 고르거나 나눠 부른다")
    return bills


def day_of(text: str | None, lead: str) -> str:
    """날 인자(YYYY-MM-DD 나 YYYYMMDD) → YYYYMMDD — 비면 빈 글자, 있는 날이 아니면 Stop(인자)(``ep_command.date_of``)."""
    if not text:
        return ""
    word = text.strip()
    if DAY.fullmatch(word):
        word = f"{word[:4]}-{word[4:6]}-{word[6:]}"
    return ep_command.date_of(word, lead).strftime("%Y%m%d")


def row_of(raw: dict) -> dict:
    """목록 한 줄 → 답의 줄(``ROW`` 의 칸만 · 빈 칸은 뺀다)."""
    out = {}
    for name, key in ROW:
        value = raw.get(key)
        if value not in (None, "", " "):
            out[name] = " ".join(value.split()) if isinstance(value, str) else value
    return out


def plain(cell: str) -> str:
    """표 칸 HTML → 글자 한 줄."""
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", cell))).strip()


def approvals(page: str) -> list:
    """상세 화면 HTML → 결재 라인 줄들 [{line, state, name, dept, role, at, empno}]."""
    out = []
    for line, rest in APPROVAL_ROW.findall(page):
        cells = [plain(line)] + [plain(c) for c in CELL.findall(rest)]
        out.append({k: v for k, v in zip(APPROVAL_KEYS, cells) if v})
    return out


def entries(page: str) -> list:
    """상세 화면 HTML → 전표내역 줄들. 칸은 열 제목(``ENTRY_KEYS``)으로 읽고 총액 칸은 ``total`` · ``vat`` 로 가른다."""
    table = ENTRY_TABLE.search(re.sub(r"<!--.*?-->", "", page, flags=re.S))
    if not table:
        return []
    heads = [plain(h) for h in re.findall(r"<th[^>]*>(.*?)</th>", table[1], re.S)]
    out = []
    for row in re.findall(r"<tr[^>]*>(.*?)</tr>", table[1], re.S):
        cells = CELL.findall(row)
        if len(cells) != len(heads):
            continue
        entry = {ENTRY_KEYS.get(head, head): plain(cell) for head, cell in zip(heads, cells)}
        entry.pop(None, None)
        amount = AMOUNT.match(entry.get("total", ""))
        if amount:
            entry["total"], entry["vat"] = amount[1], amount[2]
        out.append({k: v for k, v in entry.items() if v})
    return out


def lines_of(app, bills: list) -> dict:
    """전표번호들의 목록 줄 {번호: 줄} — 없는 번호는 빠지고, 하나도 없으면 Stop(인자)."""
    found: dict = {}
    for r in gather(app, [{"erpbill": ",".join(bills)}], PAGE, True, True)[1]:
        found.setdefault(r.get("ERPBILL"), r)
    out = {bill: found[bill] for bill in bills if bill in found}
    if not out:
        raise Stop(EXIT_ARGS, "args", f"전자전표 모니터링에 전표 {' · '.join(bills)} 이 없다 — 전자전표로 올라온 전표만 든다. 다음: SAP 에서 바로 친 전표라 SAP 화면에서 본다")
    return out


def files_of(app, bill: str) -> list:
    """첨부 → [{key, name}] — 앱의 [열쇠, 이름, …] 묶음을 푼다."""
    out = []
    for group in app.file_names(bill):
        out += [{"key": group[0], "name": n} for n in group[1:]]
    return out


def picked(kind: str, value: str, flag: str, eacc) -> str:
    """인자 하나의 값 → 앱의 값. 표에 없는 이름 · 고르기 밖의 값은 Stop(인자)."""
    words = [w.strip() for w in value.split(",") if w.strip()]
    if kind.startswith("pick:"):
        table = getattr(eacc, kind[5:])
        wrong = [w for w in words if w not in table]
        if wrong:
            raise Stop(EXIT_ARGS, "args", f"{flag} 에 없는 이름: {', '.join(wrong)}. 다음: 이 가운데서 고른다 — {' · '.join(table)}")
        return ",".join(table[w] for w in words)
    if kind.startswith("flag:") and value not in kind[5:].split(","):
        raise Stop(EXIT_ARGS, "args", f"{flag} 는 {kind[5:].replace(',', ' · ')} 가운데 하나다: {value!r}")
    if flag == "--bill":
        return ",".join(bill_of(w) for w in words)
    return value.strip() if kind == "text" else ",".join(words)


def _day(word: str) -> date:
    """YYYYMMDD → 날."""
    return date(int(word[:4]), int(word[4:6]), int(word[6:]))


def pieces_of(args, eacc) -> list:
    """find 의 인자 → 앱에 물을 칸 묶음들, 새 기간부터 — 물음 하나는 ``SPAN_DAYS`` 를 안 넘는다. 전표번호를 짚었으면 그대로 하나다. ``MOST_ASKS`` 를 넘으면 ``--long`` 없이는, 좁히는
    칸(``NARROWS``) 없이 ``WIDE_DAYS`` 를 넘으면 ``--company-wide`` 없이는 Stop(인자). 기간을 안 줬으면
    회계년도의 그 해들, 그것도 없으면 전기일로 지난 한 해와 앞으로 한 해를 건다 — 월말로 잡아 둔 전표는 전기일이 앞날이다. ``--out`` 의 확장자가 틀렸거나 기간이 거꾸로면 Stop(인자)."""
    if args.out:
        ep_command.refuse_table_kind(args.out)
    asked = conditions_of(args, eacc)
    if "erpbill" in asked:
        return [asked]
    key = next((k for _, k, _ in DATES if f"{k}_start" in asked), None)
    if key is None:
        key, today = DATES[0][1], date.today()
        years = asked.get("erpbillyear", "").split(",") if "erpbillyear" in asked else []
        if any(not YEAR.fullmatch(y) for y in years):
            raise Stop(EXIT_ARGS, "args", f"--year 는 네 자리 해다: {asked['erpbillyear']!r}")
        spans = [(date(int(y), 1, 1), date(int(y), 12, 31)) for y in sorted(set(years), reverse=True)] or [
            (today + timedelta(days=1), today + timedelta(days=SPAN_DAYS)), (today - timedelta(days=SPAN_DAYS - 1), today)]
    else:
        spans = [(_day(asked[f"{key}_start"]), _day(asked[f"{key}_end"]))]
        if spans[0][0] > spans[0][1]:
            raise Stop(EXIT_ARGS, "args", f"기간이 거꾸로다: {spans[0][0]} ~ {spans[0][1]}. 다음: 앞 날을 -from 에 준다")
    days = sum((end - first).days + 1 for first, end in spans)
    if days > WIDE_DAYS and not args.company_wide and not any(k in asked for k in NARROWS):
        raise Stop(EXIT_ARGS, "args", TOO_WIDE.format(days=days, most=WIDE_DAYS), stepped=True)
    out = []
    for first, end in spans:
        while end >= first:
            start = max(first, end - timedelta(days=SPAN_DAYS - 1))
            out.append({**asked, f"{key}_start": start.strftime("%Y%m%d"), f"{key}_end": end.strftime("%Y%m%d")})
            end = start - timedelta(days=1)
    if len(out) > MOST_ASKS and not args.long:
        raise Stop(EXIT_ARGS, "args", TOO_LONG.format(asks=len(out)))
    return out


def conditions_of(args, eacc) -> dict:
    """find 의 인자 → 앱의 상세 검색 칸. 거르는 것이 하나도 없거나(무엇을 찾는지 모르고 묻지 않는다) 날 기간에 -to 만 있으면 Stop(인자)."""
    out = {}
    for flag, key, kind, _ in FILTERS:
        value = getattr(args, ep_command.flag_dest(flag))
        if value:
            out[key] = picked(kind, value, flag, eacc)
    for head, key, name in DATES:
        start = day_of(getattr(args, ep_command.flag_dest(f"--{head}-from")), f"--{head}-from 은")
        end = day_of(getattr(args, ep_command.flag_dest(f"--{head}-to")), f"--{head}-to 는")
        if end and not start:
            raise Stop(EXIT_ARGS, "args", f"--{head}-to 만으로는 기간이 안 선다: {end}. 다음: --{head}-from 도 준다(-from 만 주면 그 하루)")
        if start:
            out[f"{key}_start"], out[f"{key}_end"] = start, end or start
    for flag, key in (("min", "amount_start"), ("max", "amount_end")):
        if getattr(args, flag) is not None:
            out[key] = str(getattr(args, flag))
    if not out:
        raise Stop(EXIT_ARGS, "args", "거를 것을 하나는 준다 — 무엇을 찾는지가 없다. 다음: --text <적요 말> 이나 --posted-from <날>")
    return out


def gather(app, pieces: list, size: int, whole: bool, long: bool) -> tuple[int, list | None]:
    """물음마다 목록을 ``size`` 줄씩 받아 (걸린 줄 수, 받은 날 줄들)로 낸다. ``whole`` 이 아니면 물음마다 첫 쪽만 받는다. 다 받을 줄이 ``ASK_ROWS`` 를
    넘는데 ``long`` 이 아니면 첫 쪽에서 멈추고 줄 자리에 None 을 낸다. 받는 사이 새 전표가 끼면 쪽이 밀려 같은 줄이 두 번 와, 똑같은 줄은 한 번만 싣는다. 물음이 여럿이면
    앱의 차례(새 결재부터)가 물음 안에서만 서서, 기안일로 다시 세운다."""
    firsts = [app.monitoring(piece, 1, size) for piece in pieces]
    counts = [int(got.get("records") or 0) for got in firsts]
    if whole and sum(counts) > ASK_ROWS and not long:
        return sum(counts), None
    seen: dict = {}
    for piece, got, count in zip(pieces, firsts, counts):
        rows, page, here = got.get("rows") or [], 1, 0
        while rows:
            here += len(rows)
            seen.update((json.dumps(r, ensure_ascii=False, sort_keys=True), r) for r in rows)
            if not whole or here >= count:
                break
            page += 1
            rows = app.monitoring(piece, page, size).get("rows") or []
    rows = list(seen.values())
    return sum(counts), rows if len(pieces) == 1 else sorted(rows, key=lambda r: str(r.get("APPDATE") or ""), reverse=True)


def sums_of(rows: list) -> list:
    """전표상태마다 줄 수와 총액의 합 [{bill_state, count, total}] — 삭제 · 역분개한 전표가 산 전표와 한 합에 안 섞인다. 수로 안 읽히는 총액이 있으면 그 상태의
    합 대신 ``unread`` 에 그 줄 수를 낸다."""
    out: dict = {}
    for row in rows:
        cell = out.setdefault(str(row.get("bill_state", "")), {"count": 0, "total": Decimal(0), "unread": 0})
        cell["count"] += 1
        try:
            cell["total"] += Decimal(str(row.get("total", "")).replace(",", ""))
        except InvalidOperation:
            cell["unread"] += 1
    return [{"bill_state": state, "count": c["count"], **({"unread": c["unread"]} if c["unread"] else {"total": format(c["total"], "f")})}
            for state, c in out.items()]


def empty_next(asked: dict) -> str:
    """0 건일 때의 다음 걸음 — 건 칸(``asked``)에 맞는 가벼운 길만 든다."""
    if "erpbill" in asked:
        return EMPTY_BILL
    return EMPTY.format(steps=" · ".join(step for keys, step in EMPTY_STEPS if any(k in asked for k in keys)))


def do_find(args, app, pieces: list) -> dict:
    """목록 — 화면 상세 검색의 칸을 아무 조합으로(``pieces`` — 거름 ``pieces_of`` 가 한 해씩 끊었다). 답에는 새 줄부터 ``MOST`` 줄까지 싣고, ``--out`` 이면
    전부 받아 표 파일로 쓴다. 0 건이면 파일 없이 이어 찾을 길(``empty_next``)을 낸다. 상태마다의 합(``sums``)은 걸린 줄을 다 받고 전표마다 한 줄인 판에만 낸다."""
    count, raws = gather(app, pieces, PAGE if args.out else MOST, bool(args.out), args.long)
    key = next((k for _, k, _ in DATES if f"{k}_start" in pieces[0]), None)
    out = {"count": count}
    if key:
        name = next(n for _, k, n in DATES if k == key)
        out["period"] = f"{name} {_day(pieces[-1][f'{key}_start'])} ~ {_day(pieces[0][f'{key}_end'])}"
    if not count:
        return {**out, "rows": [], "next": empty_next(pieces[0])}
    if raws is None:
        return {**out, "next": TOO_MANY.format(count=count, asks=-(-count // PAGE))}
    rows = [row_of(r) for r in raws]
    numbered = [(r["bill"], r.get("year")) for r in rows if "bill" in r]
    short = bool(args.out) and len(rows) < count
    if short:
        out["short"] = SHORT.format(count=count, got=len(rows))
    elif len(rows) >= count and len(set(numbered)) < len(numbered):
        out["no_sums"] = REPEATED
    elif len(rows) >= count:
        out["sums"] = sums_of(rows)
    if args.out:
        names = [name for name, _ in ROW]
        out["file"] = ep_command.table_file(args.out, names, [[row.get(n) for n in names] for row in rows])
    out["next"] = "다음: 이 표로 세지 않는다 — short 대로 다시 받는다" if short else NEXT_TABLE if args.out else NEXT_FIND
    ep_command.fit_rows(out, "rows", rows, 0, MOST, lambda n: "", ep_command.OUT_BYTES)
    out.pop("more", None)
    if len(out["rows"]) < count:
        out["more"] = ledger_core.partial(count, len(out["rows"]), "file 의 표에도 빠진 줄이 있다" if short else "전부는 file 의 표에 있다" if args.out else REST)
    return out


def do_show(args, app, bills: list) -> dict:
    """전표들(``bills`` — 거름 ``bills_of`` 가 가린 번호) — 하나면 그 전표의 답 그대로, 여럿이면 ``bills`` 에 전표마다 하나씩과 없는 번호(``missing``)."""
    found = lines_of(app, bills)
    if len(bills) == 1:
        return {**card(app, bills[0], found[bills[0]]), "next": NEXT_SHOW}
    out = {"missing": [b for b in bills if b not in found], "next": NEXT_SHOW}
    return ep_command.fit_rows(out, "bills", [each(card, app, bill, raw) for bill, raw in found.items()], 0, MOST_BILLS,
                               lambda n: f"{len(found)} 건 가운데 {n} 건까지 실었다 — 나머지는 그 번호만 다시 부른다", ep_command.OUT_BYTES)


def each(work, app, bill: str, more) -> dict:
    """여러 전표 가운데 하나의 일(``work(app, bill, more)``) — 앱이 그 전표만 거절하면 까닭(``error``)을 그 전표의 답으로 내 나머지를 잃지 않는다. 끊긴 세션은 그대로 올린다."""
    try:
        return work(app, bill, more)
    except (ep_command.ep_session.SessionExpired, ep_command.ep_session.SessionMissing):
        raise
    except ep_command.ep_session.AppError as exc:
        return {"bill": bill, "error": str(exc)}


def card(app, bill: str, raw: dict) -> dict:
    """전표 한 건 — 목록 줄(``raw``) · 결재 라인 · 결재문서의 전표내역 줄 · 첨부 이름."""
    # 결재에 안 올린 전표(임시전표 · 삭제 따위)는 결재문서 번호가 없어 상세 화면도 없다
    appno = raw.get("APPNO")
    page = app.detail(appno) if appno else ""
    out = {"bill": row_of(raw), "approvals": approvals(page), "entries": entries(page), "files": [f["name"] for f in files_of(app, bill)]}
    if not appno:
        out["note"] = "결재문서가 없는 전표라 결재 라인 · 전표내역이 없다"
    elif not out["entries"]:
        out["note"] = NO_ENTRIES
    return out


def save_files(app, files: list, folder: pathlib.Path) -> list:
    """첨부를 받아 폴더에 쓴다 — 한 건마다 ``{"path": 절대 경로}``, DRM 으로 감긴 파일이면 ``note`` 가 읽는 길을 이른다(company-mail 의
    ``attachments.keep``). 저장 이름은 같은 곳의 ``attachments.file_names`` 가 가른다: 같은 이름이 둘이면 번호를 앞에 붙인다. 그 폴더에 있던
    파일은 ``keep`` 이 안 덮는다 — 같은 파일이면 그대로 쓰고 다르면 「이름 (2)」 로 남긴다."""
    attachments = ep_command.load("attachments", MAIL_SCRIPTS)
    folder.mkdir(parents=True, exist_ok=True)
    names = attachments.file_names({no: f["name"] for no, f in enumerate(files, 1)})
    rows = []
    for no, f in enumerate(files, 1):
        path, note = attachments.keep(folder, names[no], f["name"], app.file(f["key"], f["name"]))
        rows.append({"path": str(path.resolve()), **({"note": note} if note else {})})
    return rows


def do_save(args, app, bills: list) -> dict:
    """전표들(``bills`` — 거름 ``bills_of`` 가 가린 번호)의 첨부를 다 받는다 — 여럿이면 전표번호 폴더에 갈라 쓴다. 하나도 없으면 ``lines_of`` 가 멈춘다."""
    found, root = lines_of(app, bills), pathlib.Path(args.out).expanduser()
    if len(bills) == 1:
        return saved_of(app, bills[0], root)
    return {"bills": [each(saved_of, app, bill, root / bill) for bill in found], "missing": [b for b in bills if b not in found]}


def saved_of(app, bill: str, folder: pathlib.Path) -> dict:
    """전표 한 건의 첨부를 폴더에 받은 답 — 첨부가 없으면 폴더를 안 만든다."""
    files = files_of(app, bill)
    if not files:
        return {"bill": bill, "saved": [], "note": "이 전표에는 첨부가 없다"}
    return {"bill": bill, "saved": save_files(app, files, folder)}


HANDS = {"find": do_find, "show": do_show, "save": do_save}
# 세션 전 거름 — 손이 받을 값(찾을 칸 · 전표번호)을 인자에서 짓는다. 틀린 인자가 「로그인하라」 로 답하지 않게 세션보다 먼저다
GUARDS = {"find": pieces_of, "show": lambda args, eacc: bills_of(args.bill), "save": lambda args, eacc: bills_of(args.bill)}


def parser() -> argparse.ArgumentParser:
    """명령줄의 꼴 — 명령 셋과 인자."""
    p = argparse.ArgumentParser(prog="voucher.py", description="사내 전자전표(eacc) 모니터링 — 전표를 찾고, 결재 흐름 · 첨부를 보고, 첨부를 받는다(읽기만)",
                                epilog=ep_command.exit_legend((EXIT_OK, EXIT_TOOL, EXIT_ARGS, EXIT_SESSION)),
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="command", required=True, metavar="<명령>", parser_class=ep_command.WholeFlags)
    f = sub.add_parser("find", help="모니터링 목록에서 찾는다 — 화면 상세 검색의 칸을 아무 조합으로 · 새 결재부터 · 기간을 안 주면 전기일로 지난 한 해와 앞날")
    for flag, _, _, line in FILTERS:
        f.add_argument(flag, metavar="값", help=line)
    for head, _, name in DATES:
        f.add_argument(f"--{head}-from", metavar="날", help=f"{name} 부터(YYYY-MM-DD)")
        f.add_argument(f"--{head}-to", metavar="날", help=f"{name} 까지(-from 과 함께 · 안 주면 부터와 같은 날)")
    f.add_argument("--min", type=int, metavar="원", help="총액 이상")
    f.add_argument("--max", type=int, metavar="원", help="총액 이하")
    f.add_argument("--out", metavar="파일.json|파일.md", help=f"걸린 전표 전부를 표 파일로(없으면 새 줄부터 {MOST} 줄까지만) — .csv 는 DRM 이 감싸 안 받는다")
    f.add_argument("--long", action="store_true", help=f"걸린 줄이 {ASK_ROWS} 을 넘어도 --out 으로 다 받고, {MOST_ASKS} 해를 넘는 기간도 찾는다 — 사용자가 그러자고 한 뒤에만")
    f.add_argument("--company-wide", action="store_true", help=f"부서 · 기안자 · 사업장 같은 좁히는 칸 없이 {WIDE_DAYS} 일 넘게 찾는다 — 사용자의 물음이 본디 전사일 때만(서버가 무겁다)")
    s = sub.add_parser("show", help=f"전표마다 목록 줄 · 결재 라인 · 전표내역 · 첨부 이름 — {MOST_BILLS} 건까지 한 번에")
    s.add_argument("bill", nargs="+", metavar="전표번호")
    v = sub.add_parser("save", help=f"전표의 첨부를 다 받아 폴더에 쓴다 — {MOST_BILLS} 건까지 한 번에")
    v.add_argument("bill", nargs="+", metavar="전표번호")
    v.add_argument("--out", required=True, metavar="폴더", help="받을 폴더 — 없으면 만든다. 전표가 여럿이면 그 안의 전표번호 폴더에 갈라 쓴다")
    return p


def main() -> int:
    """명령 입구 — 인자를 읽고 세션 바퀴 안에서 명령의 손을 돌려 답 하나와 종료 값을 낸다. 인자는 세션 전에 거른다 — 틀린 인자가 「로그인하라」 로 답하지 않게."""
    ep_command.utf8_out()
    args = parser().parse_args()

    return ep_command.finish(lambda eacc: ep_command.guarded_session(
        args, GUARDS, lambda a, f, held: HANDS[a.command](a, eacc.App(f), held), (eacc.SessionExpired, eacc.SessionMissing), (), eacc), "eacc", HERE)


if __name__ == "__main__":
    sys.exit(main())
