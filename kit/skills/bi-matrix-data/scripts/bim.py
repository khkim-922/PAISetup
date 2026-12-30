"""BI-Matrix 명령(reports · fetch · query · lines · sql …)의 몸 — 보고서를 찾고, 답에 싣는 줄 수와 빠진 달 · 어디까지 받았나를 이르는 말, 전표 줄 합이 원장과 맞나의 판정을 정하고, 받기 · 쌓기는 곁의 조각에
맡긴다.

부르는 꼴 · 명령마다의 인자 · 종료 값은 ``--help`` 가 낸다. 이 머리말은 고치는 사람이 읽는 계약만 든다.

- 세션 — ``bim_session.Bim`` 이 ep-login 의 세션 파일로 스스로 선다(``ep_command.guarded_session`` — 인자를 먼저 가리고, 낡은 파일이면 받는
  손을 한 번 띄운다). 끊겼으면 종료 3 과 ep-login 의 다음 걸음
- 명령 — 서버에 가는 것은 ``SERVER`` 표 · 로컬만 보는 것은 ``LOCAL`` 표가 싣는다(로컬 명령은 세션이 없어도 돈다)
- 원장 — ``BIM_LEDGER``, 없으면 ``PAISETUP_DATA_ROOT`` 뿌리의 ``bi-matrix``, 그것도 없으면 ``%LOCALAPPDATA%\\bi-matrix`` 아래 ``ledger.sqlite``
- 내는 것 — 표준 출력에 JSON 하나 · ``OUT_BYTES`` 를 안 넘는다. 표 전부는 ``--out`` 의 ``.json`` · ``.md`` 로(``ep_command.table_file`` — ``.csv`` 는 DRM 이 감싸 거절한다)
"""

from __future__ import annotations

import argparse
import pathlib
import re
import sys
import time

HERE = pathlib.Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))
import bim_session  # noqa: E402 — 형제 스킬 ep-login 의 자리를 sys.path 에 넣는 한 곳이다
import ledger_core  # noqa: E402
import ep_command  # noqa: E402
from ep_command import EXIT_ARGS, EXIT_OK, EXIT_SESSION, EXIT_TOOL, Stop  # noqa: E402
import bim_book  # noqa: E402
import bim_carry  # noqa: E402
import bim_catalog  # noqa: E402
import bim_fetch  # noqa: E402
import bim_ledger  # noqa: E402
import bim_load  # noqa: E402
import bim_sap  # noqa: E402
import bim_sql  # noqa: E402
import bim_table  # noqa: E402
from bim_ledger import ledger_path  # noqa: E402

EXITS = {EXIT_OK, EXIT_TOOL, EXIT_ARGS, EXIT_SESSION}
CATALOG_CONN = "MTXRPTY"                      # BI-Matrix 저장소(보고서 목록)의 연결 코드
MOST_ROWS = 60                                # query · sql 의 답에 싣는 줄 수(--most) — 전표 줄은 lines 의 --most 가 따로 든다
SAP_ABSENT = "BSEG · BSIK · BSAK · BSET · ACDOCA"   # 분석계(「MES분석시스템」)에 옮겨 오지 않은 SAP 테이블 — references/SOURCES.md 에 잰 것
GL_LINES = "CSAP.FAGLFLEXA"                    # 총계정원장 줄 — 손익센터 · 사업영역 · 세그먼트가 서고 코스트센터는 비었다
VOUCHER_TABLES = " · ".join(f"CSAP.{t}" for t in bim_sap.TABLES)   # 전표 줄이 드는 테이블 — sql 의 help · 거절 말이 함께 싣는다
UNPACED_MONTHS = 12                           # 받는 시간을 잰 판이 없는 원장은 이만큼 달을 넘게 한 번에 안 받는다
SQL_CAP = 1000                                # sql 이 --out 없이 서버에서 받는 줄의 끝 — 넘으면 더 있다고만 알린다
TOOL_AGAIN = ("이 손의 종료 1 가운데 둘은 말의 「다음」을 따른다 — sql 의 거절은 SQL 을 고쳐 다시, 다른 받기 · 넣기가 쥔 원장은 그것이 끝난 뒤"
              " 같은 명령을 다시 부른다(되풀이가 아니라 기다린 뒤의 이어 받기다)")   # 종료 1 가운데 다시 부르는 갈래 — --help 범례
MONTH = re.compile(r"^\d{4}-?\d{2}$")
CATALOG = HERE.parent / "references" / "LEDGERS.md"     # 원장 목록 — 받기 전에 모델이 읽는다


def _month(text: str, what: str) -> str:
    if not MONTH.match(text or ""):
        raise Stop(EXIT_ARGS, "args", f"{what} 는 YYYY-MM 꼴이다(받은 값 {text!r})")
    month = text.replace("-", "")
    if not 1 <= int(month[4:]) <= 12:
        raise Stop(EXIT_ARGS, "args", f"{what} 의 달이 1~12 가 아니다(받은 값 {text!r})")
    return month


def _period(args) -> tuple[str, str]:
    """``--from`` · ``--to`` → (첫 달, 끝 달) — 꼴이 아니거나 거꾸로면 Stop(인자)."""
    first, last = _month(args.since, "--from"), _month(args.until, "--to")
    if first > last:
        raise Stop(EXIT_ARGS, "args", f"--from({args.since}) 이 --to({args.until}) 보다 뒤다")
    return first, last


def _specs() -> dict:
    """원장 정의 전부(스킬 + 이 PC 에서 더한 것) — 꼴이 틀렸거나 이름이 겹치면 Stop(인자)."""
    try:
        return bim_fetch.ledgers()
    except bim_fetch.BadPlan as exc:
        raise Stop(EXIT_ARGS, "args", str(exc)) from exc


def _fetch_args(args) -> tuple[str, str, bool]:
    """fetch 의 원장 이름 · 기간 → (첫 달, 끝 달, 기간 없는 원장인가) — 모르는 원장이거나 기간이 틀리면 Stop(인자). 세션 앞 거름이기도 하다."""
    specs = _specs()
    if args.ledger not in specs:
        raise Stop(EXIT_ARGS, "args", f"원장 {args.ledger!r} 이 원장 정의(스킬의 ledgers.toml · {bim_fetch.local_path()})에 없다"
                                      f" — 있는 것: {', '.join(specs) or '없음'}")
    if bim_fetch.is_file(specs[args.ledger]):
        raise Stop(EXIT_ARGS, "args", f"원장 {args.ledger} 은 파일 원장이라 BI-Matrix 에서 안 받는다. 다음: load {args.ledger} --file <표.csv> 로 넣는다")
    return (*_period(args), bim_fetch.timeless(specs[args.ledger]))


def _want(args) -> bim_sap.Want:
    """lines 의 인자 → 고를 것(``bim_sap.Want``) — 기간 · 계정 · 코스트센터가 틀리면 Stop(인자). 세션 앞 거름이기도 하다."""
    first, last = _period(args)
    want = bim_sap.Want(args.account or [], args.center or [], first, last, args.text or "")
    try:
        bim_sap.check(want)
    except bim_sap.BadWant as exc:
        raise Stop(EXIT_ARGS, "args", str(exc)) from exc
    return want


def _rows_out(out: dict, columns: list, rows: list, start: int, most: int) -> dict:
    """줄을 답 크기에 맞춰 싣는다 — 줄은 열 이름 → 값(겹친 이름은 뒤에 번호). 덜 실었으면 몇 줄 가운데 몇 줄인지와, 실린 줄만으로 그래프 · 합계를 내지 말라는
    말을 단다."""
    out["columns"] = columns = ep_command.unique_columns(columns)
    where = "전부는 file 의 표에 있다" if "file" in out else "전부는 --out <파일.json|파일.md>"
    return ep_command.fit_rows(out, "rows", [dict(zip(columns, r)) for r in rows], start, most,
                               lambda n: ledger_core.partial(len(rows), n, f"{where} · 이어 보기는 --start {n}"), ep_command.OUT_BYTES)


def _table_file(out: dict, path: str, columns: list, rows: list) -> None:
    """``--out`` 의 표 파일(``.json`` · ``.md``)을 쓰고 답에 그 자리와 넘기는 다음 걸음을 싣는다."""
    out["file"] = ep_command.table_file(path, columns, rows)
    _add_next(out, "메일 · 엑셀로 건넬 표면 이 파일로 스킬 report-plan 의 엑셀 안내를 따라 엑셀 파일을 짓는다 — 표를 옮겨 적지 않는다")


def _write_sqls(folder: str, datasets: list) -> list:
    """데이터셋마다 SQL 원문 한 장(``<이름>.sql``) — 경로들을 낸다."""
    root = pathlib.Path(folder)
    root.mkdir(parents=True, exist_ok=True)
    paths = []
    for d in datasets:
        path = root / f"{d['name']}.sql"
        path.write_text(d["sql"], encoding="utf-8", newline="")
        paths.append(str(path))
    return paths


# ── 서버에 가는 명령 ─────────────────────────────────────────────────────
def do_reports(args, bim) -> dict:
    """보고서 이름에 낱말이 든 것 — 코드 · 이름 · 폴더 · 고친 때."""
    table = bim.select(CATALOG_CONN, "SELECT REPORT_CODE, REPORT_NAME, FOLDER_CODE, MODIFY_DATE FROM MTX_REPORT"
                                     f" WHERE REPORT_NAME LIKE {bim_sql.literal('%' + args.find + '%')} ORDER BY REPORT_NAME")
    out = {"count": len(table["rows"])}
    if not table["rows"]:
        out["next"] = (f"보고서 이름에 「{args.find}」 글자가 띄어쓰기까지 그대로 든 것이 없다 — 보고서가 없다는 뜻이 아니다. 더 짧은 낱말 하나로 "
                       "다시 찾거나, reports \"\" 로 전부 받아 이름을 읽고 고른다")
    return _rows_out(out, ["code", "name", "folder", "modified"], table["rows"], args.start, args.most)


def do_report(args, bim) -> dict:
    """보고서 하나 — 데이터셋마다 연결 · 조건과, 조건마다 보고서에 저장된 값 · 콤보의 선택지."""
    raw = bim.download(args.code)
    book = bim_book.read_book(raw)
    cells = bim_book.read_cells(raw)
    sets = []
    for d in book["datasets"]:
        names = bim_sql.conditions(d["sql"])
        saved = bim_book.saved_values(cells, book["names"], names)
        sets.append({"name": d["name"], "connection": d["connection"], "connection_name": d["connection_name"], "columns": d["columns"],
                     "sql_chars": len(d["sql"]), "conditions": {n: saved.get(n) for n in names}})
    out = {"code": book["code"], "name": book["name"], "datasets": sets, "choices": bim_book.choices(cells, book["names"]),
           "next": f"원장으로 받으려면 {bim_fetch.local_path()} 에 [ledger.<이름>] 한 벌을 더한다 — 걸음과 조건 값을 고르는 법은 스킬의 references/add-ledger.md 가 든다"}
    if args.sql:
        out["files"] = _write_sqls(args.sql, book["datasets"])
    return out


def do_fetch(args, bim, span: tuple[str, str, bool]) -> dict:
    """원장 하나를 그 기간(``span`` — 세션 앞 거름 ``_fetch_args`` 가 가린 (첫 달, 끝 달, 기간 없는 원장인가))만큼 채운다 — 달마다 받았나(got) · 그대로였나(same) ·
    확정이라 안 물었나(kept)와 걸린 초(``_keep_pace`` 가 원장에 적는다) · 「다음」(``_fetch_next``). 마감 전 달도 받는다. 도중에 멎어도
    앞서 받은 달은 원장에 남는다 — 같은 명령을 다시 부르면 남은 달부터 잇는다."""
    first, last, timeless = span
    try:
        db = bim_ledger.Ledger(ledger_path(), ledger=args.ledger)
    except bim_ledger.BadLedger as exc:
        raise Stop(EXIT_ARGS, "args", str(exc)) from exc
    except bim_ledger.Busy as exc:
        raise Stop(EXIT_TOOL, "tool", f"{exc}. 다음: 그 받기가 끝난 뒤 같은 명령을 다시 부른다 — 받은 달은 원장에 남아 남은 달부터 잇는다") from exc
    steps, began = [], time.time()
    try:
        try:
            plan = (bim_table.Plan.of(args.ledger, bim, db) if bim_fetch.is_table(_specs()[args.ledger])
                    else bim_fetch.Plan.of(args.ledger, bim, first))
        except bim_fetch.BadPlan as exc:
            raise Stop(EXIT_ARGS, "args", str(exc)) from exc
        except bim_sql.Unbound as exc:
            raise Stop(EXIT_ARGS, "args", f"{exc}. {bim_fetch.fix_at(args.ledger, 'fixed 나 month 에 그 값을 더한다')}") from exc
        for step in bim_fetch.fetch(plan, bim, db, bim_ledger.month_range(first, last), args.check):
            steps.append(step)
        did = _tally(steps)
        _keep_pace(db, plan, sum(1 for s in steps if s["rows"] and (s["did"] in ("got", "changed") or s.get("pulled"))), time.time() - began)
    except bim_session.AppError as exc:                      # 갈래(끊긴 세션 · 줄 밀림 · 거절)는 그대로 두고 받은 데까지를 말에 잇는다
        exc.args = (f"{exc}{_so_far(steps, first, last, timeless, bim_session.ep_session.slow(exc))}", *exc.args[1:])
        raise
    except bim_ledger.BadLedger as exc:
        raise Stop(EXIT_ARGS, "args", f"{exc}. 다음: {bim_fetch.local_path()} 에 그 원장을 새 이름으로 더해 처음부터 받는다 — 옛 원장은 그대로 남는다") from exc
    finally:
        db.close()
    return {"ledger": args.ledger, "title": plan.title, "file": str(ledger_path()), "seconds": round(time.time() - began, 1),
            "done": did, "months": steps, "next": _fetch_next(args.ledger, steps, timeless)}


def _so_far(steps: list, first: str, last: str, timeless: bool, slow: bool) -> str:
    """도중에 멎은 받기가 어디까지 받았나 — 하나도 못 받았거나 기간 없는 원장이면 빈 글. 서버가 느려 멎었으면(``slow``) 다시 보내라는 말을
    안 단다 — 서버가 아직 그 조회를 돌리고 있을 수 있다."""
    if timeless or not steps:
        return ""
    got = [s["month"] for s in steps]
    left = [m for m in bim_ledger.month_range(first, last) if m not in got]
    return (f" {bim_ledger.runs(got)} 까지 받았고 {bim_ledger.runs(left)} 은 못 받았다 — 받은 달만으로 그래프 · 합계를 내지 않고 사용자에게"
            f" 그렇게 말한다.{'' if slow else ' 같은 fetch 가 남은 달부터 잇는다.'}") if left else ""


def _tally(steps: list) -> dict:
    """달마다 한 일(``steps`` 의 did) → 낱말(got · same · changed · kept)마다 달 수."""
    return {k: sum(1 for s in steps if s["did"] == k) for k in ("got", "same", "changed", "kept")}


def _keep_pace(db, plan, got: int, seconds: float) -> None:
    """줄이 있게 새로 받은 달 수(0 줄인 달은 금방 와 어림을 줄인다)와 걸린 초를 원장에 적는다 — ``PACE_MONTHS`` 달 이상(기간 없는 원장은 한 칸을) 받은 판만. 원장 목록이 받는 시간의
    어림으로 싣는다."""
    if got >= bim_ledger.PACE_MONTHS or (got and not plan.month_rule):
        db.paced(plan.name, got, seconds)


def _fetch_next(ledger: str, steps: list, timeless: bool) -> str:
    """받기 뒤의 「다음」 — 원장에서 고르라는 말(기간 없는 원장이면 달 조건 없이 — 그 원장의 달은 ``TIMELESS`` 한 칸이다). 마감 전
    달이 있으면 그 앞에 그 달의 숫자가 아직 들어오는 중이라고 사용자에게 말하라는 말(``_unclosed_note``)을, 그 가운데 줄이 없는 달은
    아직 안 들어왔다고 말하라는 말을 단다. 마감한 달이 0 줄이면 그 원장에 그 기간 자료가 없다는 말을 단다."""
    month = "" if timeless else " WHERE _month BETWEEN '…' AND '…'"
    nxt = f"query \"SELECT … FROM {ledger}{month}\" 로 골라 본다"
    none = [] if timeless else [s["month"] for s in steps if "closes" not in s and not s["rows"]]
    if none:
        nxt = f"{bim_ledger.runs(none)} 은 서버가 0 줄을 냈다 — 이 원장에 그 기간 자료가 없다고 사용자에게 말한다. {nxt}"
    unclosed = [s for s in steps if "closes" in s]
    if not unclosed:
        return nxt
    nxt = f"{_unclosed_note([s['month'] for s in unclosed])} {nxt}"
    empty = [bim_ledger.dashed(s["month"]) for s in unclosed if not s["rows"]]
    return f"{', '.join(empty)} 은 서버에 아직 데이터가 안 들어왔다 — 사용자에게 그렇게 말한다. {nxt}" if empty else nxt


def _before_session(args, *held) -> dict | None:
    """세션 전에 묻는다(``guarded_session`` 의 ``local``) — fetch 는 받기 어림(``_too_long``)이 길면 받지 않고 답한다. 아니면 None 이라 명령이 돈다."""
    return _too_long(args, *held) if args.command == "fetch" else None


def _too_long(args, span: tuple[str, str, bool]) -> dict | None:
    """받기 전의 어림(``_fetch_size``)이 길 판이면 받지 않고 어림(estimate · 초)과 다음 걸음을 답한다(``--long`` 이 어디까지 넘나와 그
    말은 원장 바탕 ``ledger_core.too_long``). 한 번에 보내는 끝은 한 번도 안 받은 달로만 잰다 — 받아 둔 달을 다시 묻는 것은 바뀐 달만 받는다. 잰
    판이 없으면 ``UNPACED_MONTHS`` 달을 넘게 받을 때만 멈춘다. 끝을 넘어 안 보내면 가벼운 원장을 ``lighter`` 에 댄다. 아니면 None."""
    new, fresh, paced = _fetch_size(args, span)
    timeless = span[2]
    seconds = bim_fetch.estimate(paced, new, timeless)
    whole = timeless or len(fresh) <= bim_ledger.PACE_MONTHS or (bim_fetch.estimate(paced, len(fresh), False) or 0) <= ledger_core.MOST_SECONDS
    first = ""
    if len(fresh) > UNPACED_MONTHS:
        some = [m for m in fresh if bim_fetch.is_closed(m)][-bim_ledger.PACE_MONTHS:]
        first = f"fetch {args.ledger} --from {bim_ledger.dashed(some[0])} --to {bim_ledger.dashed(some[-1])} --long"
    near = [] if whole or seconds is None else _lighter(args.ledger, len(fresh))
    say = "lighter 의 원장이 물음의 열 · 값을 다 드는지 제목과 원장 목록으로 보고, 들면 그것으로 받는다. " if near else ledger_core.LIGHTER
    nxt = ledger_core.too_long(f"{new} 칸", seconds, first, args.long, whole=whole, lighter=say)
    if nxt is None:
        return None
    out = {"ledger": args.ledger, "to_fetch": new, "estimate": None if seconds is None else round(seconds), "next": nxt}
    return {**out, "lighter": near} if near else out


def _lighter(ledger: str, months: int) -> list[dict]:
    """그 달 수를 한 번에 받을 수 있는, 열이 많이 겹치는 원장들(``bim_catalog.lighter``) — 어림은 스킬의 원장 목록에 적힌 것이다."""
    text = CATALOG.read_text(encoding="utf-8") if CATALOG.is_file() else ""

    def took(name: str) -> float | None:
        return bim_fetch.estimate(bim_catalog.shipped_pace(text, name), months, False)
    near = bim_catalog.lighter(text, ledger, lambda name: (took(name) or ledger_core.MOST_SECONDS + 1) <= ledger_core.MOST_SECONDS)
    return [{"ledger": name, "title": title, "estimate": round(took(name)), "same_columns": same} for name, title, same in near]


def _fetch_size(args, span: tuple[str, str, bool]) -> tuple[int, list[str], tuple[int, float] | None]:
    """fetch 가 받을 수 있는 칸 수 · 그 가운데 한 번도 안 받은 칸 · 받는 시간을 잰 판(달 수, 초 · 없으면 None) — 칸마다 할 일은 받기 손의 가름(``bim_fetch.decide``)대로 세어
    확정이라 안 묻는 칸만 뺀다(묻는 칸은 바뀌었으면 받는다). 받아 둔 칸은 이 PC 의 원장에서, 받는 시간은 이 PC 의 원장이 잰 판, 없으면 스킬의
    원장 목록(``CATALOG``)에 적힌 것이다. 원장 파일을 못 읽으면(표가 아직 없는 파일) 받아 둔 칸 · 잰 판이 없는 것으로 센다."""
    first, last, timeless = span
    months = [bim_ledger.TIMELESS] if timeless else bim_ledger.month_range(first, last)
    have, paced = {}, None
    if ledger_path().is_file():
        try:
            with bim_ledger.read_only(ledger_path()) as ro:
                have, paced = {m["month"]: m for m in bim_ledger.months(ro, args.ledger)}, bim_ledger.pace(ro, args.ledger)
        except bim_ledger.sqlite3.Error:
            have, paced = {}, None
    new = sum(1 for m in months if bim_fetch.decide(m, have.get(m), args.check) != bim_fetch.KEPT)
    if paced is None and CATALOG.is_file():
        paced = bim_catalog.shipped_pace(CATALOG.read_text(encoding="utf-8"), args.ledger)
    return new, [m for m in months if m not in have], paced


def do_lines(args, bim, want: bim_sap.Want) -> dict:
    """원장 숫자 → 그 숫자를 이룬 SAP 전표 줄(``want`` — 세션 앞 거름 ``_want`` 가 지은 고를 것) — 금액 큰 차례 ``--most`` 줄(답 크기에 맞춰
    덜어)과 다 더한 합. 원장의 합과 견줄 값(``--expect``)을 주면 맞나를 단다."""
    out = bim_sap.lines(bim, want, args.most)
    if args.expect is not None:
        gap = round(out["total"] - args.expect)
        out["expect"], out["gap"] = args.expect, gap
        out["note"] = ("원장의 합과 맞다 — 이 줄들이 그 숫자다" if abs(gap) < 1 else
                       "원장의 합과 다르다 — 원장 보고서가 다르게 센 것(배부 · 조정 · 다른 계정 묶음)이 있다. 그렇다고 사용자에게 말하고 줄을 근거로 쓰지 않는다")
    out["next"] = (f"적요(text)에 「{want.text}」 글자가 그대로 든 줄이 없다 — 전표가 없다는 뜻이 아니다. 다르게 적혔거나 전표 머리 적요에만 있을 수 "
                   "있다. 다음: --text 를 빼고 같은 조건의 줄을 받아 text · header_text 를 읽고 고른다" if want.text and not out["count"] else
                   "그 조건의 전표 줄이 없다 — 흔히 배부만으로 선 숫자다(보고서가 스스로 센 몫)" if not out["count"] else
                   "전자전표로 올라온 전표(eacc)는 스킬 company-voucher 의 show <전표번호> 가 결재 흐름 · 첨부를 낸다" if any(r.get("eacc") for r in out["rows"]) else
                   "이 줄들은 전자전표를 거치지 않은 전표다 — 적요(text) · 배정(assignment)이 근거다")
    more = "{0} 줄 가운데 금액 큰 차례 {1} 줄만 실었다(total 은 전부의 합) — 나머지는 --most 를 올리거나 --center · --text 로 좁히거나 달을 나눠 부른다".format
    ep_command.fit_rows(out, "rows", out["rows"], 0, len(out["rows"]), lambda n: more(out["count"], n), ep_command.OUT_BYTES)
    if out["count"] > len(out["rows"]):   # 서버가 --most 에서 끊은 줄은 받은 줄만 보는 fit_rows 가 모른다
        out["more"] = more(out["count"], len(out["rows"]))
    return out


def _sql_args(args) -> None:
    """sql 의 세션 앞 거름 — 기간 없이 짚은 큰 전표 테이블은 Stop(인자), 표 파일 꼴이 틀리면 Stop. 다 지나면 None — 세션 · 로그인 전에 돌아 거절할 조회로 사람의 로그인을 흔들지 않는다."""
    unbounded = bim_sap.unbounded(args.sql, capped=not args.out)
    if unbounded:
        raise Stop(EXIT_ARGS, "args", f"{' · '.join(unbounded)} 는 해마다 수백만 줄이 쌓이는 전표 테이블인데 이 SQL 은 그 테이블을 통째로 훑는다 —"
                                      " 분석계도 여럿이 함께 쓴다. 다음: 기간 열(BUDAT · GJAHR · RYEAR · 재고 이동은 BUDAT_MKPF 따위)이나"
                                      f" 번호({' · '.join(bim_sap.NUMBER_COLUMNS)} 를 값으로 = · IN)로 WHERE 를 좁혀"
                                      " 다시 부른다. 무엇을 보려는지 물음에 범위가 없으면 사용자에게 묻는다")
    if args.out:
        ep_command.refuse_table_kind(args.out)        # 서버에 묻기 전에 — 전부 받은 뒤 쓰는 자리에서 거절하면 그 조회가 헛걸음이다


def do_sql(args, bim, _checked=None) -> dict:
    """SELECT 하나를 연결 하나(기본은 SAP 테이블이 읽히는 「MES분석시스템」)로 서버에 보낸다 — 보고서 · 원장에 없는 테이블의 건수 · 합계를
    묻는 자리다. ``--out`` 이 없으면 ``SQL_CAP`` 줄까지만 받아 답 크기에 맞춰 싣고, 있으면 전부 받아 표 파일로 쓴다. 늘 ``SELECT * FROM (…)`` 로 감싸
    보내 SELECT 가 아닌 글은 서버가 문법으로 거절한다. 서버가 거절하면 그 말이 도구 오류로 온다. 끊긴 세션 · 줄 밀림 · 시한 넘김은 거절이 아니라
    그대로 올린다."""
    sql = args.sql.strip().rstrip(";")
    capped = not args.out
    try:
        table = bim.select(args.conn, f"SELECT * FROM ({sql})" + (f" WHERE ROWNUM <= {SQL_CAP + 1}" if capped else ""))
    except (bim_session.SessionExpired, bim_session.SessionMissing, bim_session.ep_session.ServerBusy):
        raise                                                # SQL 의 탓이 아니다 — 끊긴 세션은 세션 바퀴가 다시 받아 한 번 더 돌고, 줄 밀림은 제 말을 든다
    except bim_session.AppError as exc:
        if bim_session.ep_session.slow(exc):                 # 시한을 넘긴 조회 — 고쳐 다시 보내라고 하면 짐이 곱이 된다
            raise
        raise Stop(EXIT_TOOL, "tool", f"{exc} {_refused(bim, args.conn, sql)}") from exc
    columns, rows = table["columns"], table["rows"]
    out = {"connection": args.conn}
    if capped and len(rows) > SQL_CAP:
        rows = rows[:SQL_CAP]
        out["truncated"] = f"서버에서 {SQL_CAP} 줄까지만 받았다 — 더 있다. 건수 · 합계는 SQL 의 COUNT · SUM · GROUP BY 로 서버에서 세고, 줄 전부는 --out <파일.json>"
    out["count"] = len(rows)
    if args.out:
        _table_file(out, args.out, columns, rows)
    return _rows_out(out, columns, rows, args.start, args.most)


def _refused(bim, conn: str, sql: str) -> str:
    """거절된 SELECT 의 「다음」 — 서버는 문법 오류도 · 없는 테이블도 · 없는 칸도 같은 말로 거절해, 분석계 연결이면 읽는 CSAP 테이블의 구조와
    견줘(``bim_table.diagnose``) 무엇이 틀렸나를 댄다. 견줄 것이 없거나 견주기도 못 하면 가르는 법을 댄다."""
    found, whole = [], False
    if conn == bim_sap.SAP_CONN:
        try:
            found, whole = bim_table.diagnose(bim, sql)
        except bim_session.AppError:
            found, whole = [], False
    if found:
        return f"구조와 견줬다: {' · '.join(found)}. 다음: 그 이름을 구조(bim.py table <테이블>)에 맞춰 고쳐 다시 부른다"
    if whole:
        return "구조와 견줬다 — 읽는 CSAP 테이블 · 칸은 구조에 있다. 다음: 문법을 고쳐 다시 부른다"
    return (f"다음: 서버는 문법 오류도 · 없는 테이블도 · 없는 칸도 같은 말로 거절하는데 이 SQL 은 구조와 다 견주지 못했다 — 칸은 table <테이블> 로,"
            f" 있는 테이블은 ALL_TABLES 로 본다. {SAP_ABSENT} 는 분석계에 없고 전표 줄은 {VOUCHER_TABLES} · {GL_LINES} 가 든다."
            " 문법이면 고쳐 다시 부른다")


def do_table(args, bim) -> dict:
    """SAP 테이블 하나의 구조 — 클라이언트 칸 · 열쇠 · 날짜 칸과 칸마다 형 · 설명(``ALL_TAB_COLUMNS`` ⋈ SAP 사전 ``DD03L``). 이 서버에 없으면
    그렇게 말한다."""
    table = bim_table.structures(bim, [args.table])[args.table.upper()]
    if not table.columns:
        raise Stop(EXIT_TOOL, "tool", f"{bim_table.OWNER}.{table.name} 이 이 서버에 없다 — ALL_TAB_COLUMNS 에 줄이 없다(읽기가 막힌 것이 아니다)."
                                      " 다음: 있는 테이블은 ALL_TABLES 로 본다")
    out = {"table": f"{bim_table.OWNER}.{table.name}", "client": table.client or None, "keys": table.keys, "dates": table.dates,
           "next": f"원장으로 받으려면 원장 정의에 source = \"table\" · table = \"{table.name}\" 한 벌 — 칸은 스킬의 ledgers.toml 머리가 든다"}
    cols = ["name", "kind", "key", "sap", "about"]
    return _rows_out(out, cols, [[c.name, c.kind, c.key, c.sap, c.about] for c in table.columns], args.start, args.most)


# ── 로컬만 보는 명령 ─────────────────────────────────────────────────────
def _local(mine: dict) -> dict:
    """status 의 ``local`` 칸 — 이 PC 에서 더한 원장(이름 → 이름표)이 없으면 빈 것이라 답에 안 선다."""
    return {"local": {"file": str(bim_fetch.local_path()), "ledgers": mine,
                      "note": "이 PC 에서 더한 원장이다 — 모두가 쓸 만하면 사용자에게 스킬 원본의 ledgers.toml 로 옮길지 묻는다"}} if mine else {}


def do_status(args) -> dict:
    """받아 둔 원장 · 달 — 원장마다 한 줄(처음 · 끝 달 · 달 수 · 줄 수 · 확정 안 된 달), 원장 하나를 짚으면 달마다 줄 수 · 받은 때 · 확정인가.
    원장마다 달을 다 펴면 받은 해만큼 답이 길어진다."""
    specs = _specs()
    defined = {k: v.get("title", "") for k, v in specs.items() if not v.get("local")}
    mine = {k: v.get("title", "") for k, v in specs.items() if v.get("local")}
    if not ledger_path().is_file():
        return {"file": str(ledger_path()), "defined": defined, "ledgers": {}, **_local(mine),
                "next": f"어느 원장을 받을지는 {CATALOG} 을 「원장 자세히」 절 앞까지 읽고 고르고, 그 절에서는 고른 원장의 ### 절만 연다"
                        " — 그 뒤 fetch <원장> --from YYYY-MM --to YYYY-MM"}
    out = {}
    with bim_ledger.read_only(ledger_path()) as ro:
        for m in bim_ledger.months(ro, args.ledger):
            out.setdefault(m["ledger"], {"columns": bim_ledger.columns(ro, m["ledger"]), "months": []})["months"].append(
                {"month": m["month"], "rows": m["rows"], "fetched": time.strftime("%Y-%m-%d %H:%M", time.localtime(m["fetched_at"])),
                 "settled": bim_fetch.is_file(specs.get(m["ledger"], {})) or bim_fetch.settled(m["month"], m["fetched_at"])})
    if args.ledger:
        return {"file": str(ledger_path()), "ledgers": out}
    brief = {name: {"from": v["months"][0]["month"], "to": v["months"][-1]["month"], "months": len(v["months"]),
                    "rows": sum(m["rows"] for m in v["months"]), "open": [m["month"] for m in v["months"] if not m["settled"]]}
             for name, v in out.items()}
    return {"file": str(ledger_path()), "defined": defined, "ledgers": brief, **_local(mine),
            "next": "status <원장> 이 그 원장의 열과 달마다 줄 수 · 받은 때를 낸다"}


def do_catalog(args) -> dict:
    """원장 목록 한 장 — 받아 둔 원장에서 메뉴 지도 · 열 → 원장 · 원장 자세히를 지어 ``--out`` 에 쓴다(없으면 스킬의 원장 목록 — 설치된 사본이면
    Stop(인자) · ``ep_command.doc_target``. 이 PC 에서 더한 원장은 ``--out`` 의 목록에만 싣는다)."""
    if not ledger_path().is_file():
        raise Stop(EXIT_ARGS, "args", "원장이 아직 없다 — 원장 목록은 받아 둔 원장에서 짓는다. 다음: fetch 로 원장을 먼저 받는다")
    out = ep_command.doc_target(HERE, args.out, CATALOG, "원장 목록", "catalog")
    shared = [k for k, v in _specs().items() if not v.get("local")]   # 스킬의 목록은 한 PC 가 재어 동료 PC 에 뿌리는 글이다
    ep_command.refuse_shrinking(out, args.out, bim_catalog.measured(out.read_text(encoding="utf-8")) if out.is_file() else [],
                                bim_catalog.unfetched(ledger_path(), shared), "bim.py catalog", "bim.py fetch <원장> --from <한 달> --to <같은 달>")
    # 스킬의 목록은 동료가 읽어 이 PC 에서 더한 원장을 안 싣고, --out 의 목록은 이 PC 의 것이라 싣는다 — 계획 원장이 실적 원장과 잇나를 본다
    text = bim_catalog.render(ledger_path(), {k: v for k, v in _specs().items() if args.out or not v.get("local")})
    ep_command.write_doc(out, text)
    if args.out:
        return {"file": str(out), "bytes": len(text.encode("utf-8")), "next": "「열 → 원장」에서 이을 열이 원장끼리 얼마나 맞나를 본다"}
    return {"file": str(out), "bytes": len(text.encode("utf-8")), "next": "고친 원장 목록을 커밋한다 — 동료 PC 의 모델이 받기 전에 읽는다"}


def do_query(args) -> dict:
    """원장에 SELECT 하나 — 읽기 전용 연결이라 원장을 못 바꾼다. 원장 정의의 ``split`` 이 든 값 열을 가를 열 없이 더했으면 ``mixed`` 에,
    짚은 원장의 그 기간에 안 받은 달이 있으면 ``missing`` 에, 마감 전 달이 있으면 ``unclosed`` 에 싣고 「다음」이 할 말을 댄다. SQL 이 기간을
    안 막았으면 답이 센 달을 ``covers`` 에, 서버가 0 줄을 낸 달은 ``empty`` 에, 조건에 맞는 줄이 없는 기간은 ``absent`` 에 싣는다."""
    if not ledger_path().is_file():
        raise Stop(EXIT_ARGS, "args", "원장이 아직 없다. 다음: fetch <원장> --from YYYY-MM --to YYYY-MM 로 먼저 받는다")
    try:
        columns, rows = bim_ledger.query(ledger_path(), args.sql)
    except bim_ledger.sqlite3.Error as exc:
        if getattr(exc, "sqlite_errorname", "") in ("SQLITE_BUSY", "SQLITE_LOCKED"):   # 남이 원장을 쓰는 중 — SQL 은 맞을 수 있다
            raise Stop(EXIT_TOOL, "tool", f"원장을 다른 손(받기 · 넣기)이 쓰는 중이라 못 읽었다 — {exc}. 다음: 그 일이 끝난 뒤 같은 SQL 을 "
                                          "그대로 다시 보낸다 — SQL 을 고치지 않는다") from exc
        raise Stop(EXIT_ARGS, "args", f"원장이 SQL 을 거절했다 — {exc}. status 로 원장 · 열 이름을 본다") from exc
    out = {"count": len(rows)}
    try:      # 정의의 꼴이 틀려도 원장은 읽는다 — 그 원장을 안 짚는 SELECT 까지 막지 않는다
        specs = bim_fetch.ledgers()
    except bim_fetch.BadPlan as exc:
        specs = None
        _add_next(out, f"원장 정의를 못 읽어 섞인 합 · 마감 전 달은 짚지 못했다 — {exc}. 그 정의를 고친 뒤 다시 고른다")
    mixed = specs and bim_ledger.unsplit(args.sql, {name: spec["split"] for name, spec in specs.items() if spec.get("split")})
    if mixed:
        out["mixed"] = mixed
        _add_next(out, "mixed 의 값 열은 단위 · 통화가 다른 값이 한 열에 섞였는데 SQL 이 가를 열 없이 더했다 — 그 합은 섞인 숫자라 답에 쓰지 않는다."
                       " 가를 열 가운데 하나를 WHERE 로 거르거나 GROUP BY 로 묶어 다시 고른다")
    covered = bim_ledger.coverage(ledger_path(), args.sql)
    missing = {ledger: ms for ledger, (ms, _) in covered.items() if ms}
    if missing:
        out["missing"] = missing
        ways = " · ".join(f"load {name} --file <표.csv>" if bim_fetch.is_file((specs or {}).get(name, {})) else f"fetch {name}"
                          for name in missing)
        _add_next(out, "missing 의 달은 원장에 안 받아 합 · 줄에서 빠졌다 — 사용자에게 그 달이 빠진 답이라고 말하거나, 사용자에게 묻고"
                       f" 그 달을 넣은 뒤({ways}) 다시 고른다")
    _add_gaps(out, bim_ledger.gaps(ledger_path(), args.sql, rows))
    unclosed = specs is not None and {ledger: ms for ledger, (_, kept) in covered.items()
                if not bim_fetch.is_file(specs.get(ledger, {})) and (ms := [m for m in kept if not bim_fetch.is_closed(m)])}
    if unclosed:
        out["unclosed"] = unclosed
        _add_next(out, _unclosed_note(sorted({m for ms in unclosed.values() for m in ms})))
    if not missing and "empty" not in out and len(rows) < 2 and not any(v for row in rows for v in row):   # 0 줄이거나, 빈 합 · 0 건 한 줄
        _add_next(out, "0 · 빈 답은 조건에 맞는 줄이 없어서일 수 있다 — 값이 조건의 글자와 다르게 적히면 안 걸린다(「AA0001 : 임원-CEO」 처럼 코드와 이름이 붙은 열이 있다)."
                       " 없다고 답하기 전에 SELECT DISTINCT <그 열> 로 실제 값을 보고 그 값으로 다시 고른다")
    if args.out:
        _table_file(out, args.out, columns, rows)
    return _rows_out(out, columns, rows, args.start, args.most)


def _add_gaps(out: dict, found: dict) -> None:
    """답이 조용히 비는 자리(``bim_ledger.gaps``)를 ``covers`` · ``empty`` · ``absent`` 에 싣고 「다음」에 할 말을 잇는다 — 없는 자리는 안 싣는다."""
    covers = {name: bim_ledger.runs(g.held) for name, g in found.items() if g.open and g.held}
    if covers:
        out["covers"] = covers
        _add_next(out, ledger_core.COVERS_NOTE)
    none = {name: [m for m in g.empty if bim_fetch.is_closed(m)] for name, g in found.items()}   # 마감 전 달의 0 줄은 아직 안 들어온 것이다(unclosed)
    empty = {name: bim_ledger.runs(ms) for name, ms in none.items() if ms}
    if empty:
        out["empty"] = empty
        _add_next(out, "empty 의 달은 받았는데 서버가 0 줄을 냈다 — 이 원장에 그 기간 자료가 없다고 사용자에게 말한다. 값이 0 인 것이 아니다")
    absent = {name: bim_ledger.runs(g.absent) if len(g.absent[0]) == 6 else " · ".join(g.absent) for name, g in found.items() if g.absent}
    if absent:
        out["absent"] = absent
        _add_next(out, "absent 의 기간은 원장에 자료가 있는데 SQL 의 조건에 맞는 줄이 없다 — 값이 0 인 것이 아니다. 코드로 골랐으면 그 기간에 다른"
                       " 코드였을 수 있으니 이름으로 찾아보고, 없으면 그 기간이 빠진 답이라고 사용자에게 말한다")


def do_load(args) -> dict:
    """파일 원장 하나에 CSV 한 장을 넣는다 — 표에 든 달마다 그 달을 통째로 바꿔 끼우고(표에 없는 달은 그대로), 달마다 넣은 줄 수를 낸다.
    계획이 고쳐지면 고친 표를 다시 넣는 것으로 끝난다."""
    specs = _specs()
    if args.ledger not in specs or not bim_fetch.is_file(specs[args.ledger]):
        known = ", ".join(k for k, v in specs.items() if bim_fetch.is_file(v)) or "없음"
        raise Stop(EXIT_ARGS, "args", f"원장 {args.ledger!r} 이 파일 원장(source = \"file\")으로 정의되지 않았다 — 있는 것: {known}."
                                      f" 다음: {bim_fetch.local_path()} 에 [ledger.{args.ledger}] 와 source = \"file\" · title 을 더한다")
    texts = set()
    if ledger_path().is_file():
        with bim_ledger.read_only(ledger_path()) as ro:
            texts = bim_ledger.text_columns(ro)
    try:
        table = bim_load.read_table(pathlib.Path(args.file), _month(args.month, "--month") if args.month else None, texts)
    except (bim_load.BadTable, OSError, UnicodeDecodeError) as exc:
        raise Stop(EXIT_ARGS, "args", f"표를 못 읽었다 — {exc}") from exc
    try:
        db = bim_ledger.Ledger(ledger_path(), ledger=args.ledger)
    except bim_ledger.Busy as exc:
        raise Stop(EXIT_TOOL, "tool", f"{exc}. 다음: 그 넣기가 끝난 뒤 다시 부른다") from exc
    try:
        for month, rows in sorted(table.months.items()):
            db.put(args.ledger, month, table.columns, table.types, rows, (len(rows), "file"))
    except bim_ledger.BadLedger as exc:
        raise Stop(EXIT_ARGS, "args", f"{exc} — 표의 열이 넣어 둔 원장과 다르다. 다음: 같은 열로 표를 고치거나, {bim_fetch.local_path()} 에"
                                      " 새 이름으로 한 벌 더해 그 이름으로 넣는다 — 옛 원장은 그대로 남는다") from exc
    finally:
        db.close()
    return {"ledger": args.ledger, "file": str(ledger_path()), "columns": dict(zip(table.columns, table.types)),
            "months": {m: len(r) for m, r in sorted(table.months.items())},
            "next": ("query 로 실적 원장과 견준다. 이을 열이 맞나는 catalog --out <파일.md> 의 「열 → 원장」이 낸다 — 몫이 낮으면 표의 코드를"
                     " 실적 원장의 값 꼴대로 고쳐 다시 넣는다")}


def do_export(args) -> dict:
    """원장 하나를 폴더에 내보낸다(``bim_carry.export``) — 비영속 PC 는 이 폴더를 프로젝트 저장소에 커밋해 원장의 사본으로 둔다."""
    if args.ledger not in _specs():
        raise Stop(EXIT_ARGS, "args", f"원장 {args.ledger!r} 이 원장 정의에 없다 — 있는 것: {', '.join(_specs())}")
    if not ledger_path().is_file():
        raise Stop(EXIT_ARGS, "args", "원장이 아직 없다. 다음: fetch 로 먼저 받는다")
    try:
        months = bim_carry.export(ledger_path(), args.ledger, pathlib.Path(args.folder))
    except bim_carry.BadCarry as exc:
        raise Stop(EXIT_ARGS, "args", f"{exc}. 다음: 그 원장만의 폴더를 --to 로 준다") from exc
    if not months:
        raise Stop(EXIT_ARGS, "args", f"원장 {args.ledger} 에 받은 달이 없다. 다음: fetch {args.ledger} 로 먼저 받는다")
    return {"ledger": args.ledger, "folder": args.folder, "months": months,
            "next": f"이 폴더를 프로젝트 저장소에 커밋한다 — 원장이 없는 PC 는 import {args.ledger} --from {args.folder} 로 되돌린다"}


def do_import(args) -> dict:
    """``export`` 가 낸 파일(이나 같은 꼴의 파일)을 원장에 되돌린다(``bim_carry.restore``) — 든 달마다 바꿔 끼운다."""
    specs = _specs()
    if args.ledger not in specs or bim_fetch.is_file(specs[args.ledger]):
        raise Stop(EXIT_ARGS, "args", f"원장 {args.ledger!r} 이 보고서 · 원본 테이블 원장으로 정의되지 않았다 — 파일 원장은 load 로 넣는다")
    at = None
    if args.fetched:
        try:
            at = time.mktime(time.strptime(args.fetched, "%Y-%m-%d"))
        except ValueError as exc:
            raise Stop(EXIT_ARGS, "args", f"--fetched 는 YYYY-MM-DD 꼴이다(받은 값 {args.fetched!r})") from exc
    try:
        months = bim_carry.restore(ledger_path(), args.ledger, specs[args.ledger], pathlib.Path(args.source), at)
    except (bim_carry.BadCarry, OSError, ValueError) as exc:
        raise Stop(EXIT_ARGS, "args", f"파일을 못 되돌렸다 — {exc}") from exc
    except bim_ledger.Busy as exc:
        raise Stop(EXIT_TOOL, "tool", f"{exc}. 다음: 그 받기가 끝난 뒤 다시 부른다") from exc
    except bim_ledger.BadLedger as exc:
        raise Stop(EXIT_ARGS, "args", f"{exc} — 파일의 칸이 원장과 다르다. 다음: 원장 정의의 columns 를 파일의 칸 차례와 맞추거나 새 이름의 원장으로 되돌린다") from exc
    out = {"ledger": args.ledger, "file": str(ledger_path()), "months": months,
           "next": f"query 로 골라 본다 — fetch {args.ledger} 는 확정 전 달만 서버에 다시 묻는다"}
    src = pathlib.Path(args.source)
    if at is None and not ((src if src.is_dir() else src.parent) / bim_carry.META.format(ledger=args.ledger)).is_file():
        _add_next(out, "곁 파일(받은 때)이 없고 --fetched 도 안 줘서 다음 fetch 가 이 달들을 다 서버에 다시 묻는다 — 파일을 받은 날을 알면"
                       " --fetched YYYY-MM-DD 로 다시 되돌린다")
    return out


def _add_next(out: dict, note: str) -> None:
    """「다음」에 할 말 하나를 잇는다 — 앞선 말 뒤에 붙인다."""
    out["next"] = f"{out['next']} {note}" if "next" in out else note


def _unclosed_note(months: list[str]) -> str:
    """마감 전 달을 사용자에게 말하라는 「다음」 — 그 달의 숫자는 아직 들어오는 중이라 마감된 달처럼 읽히면 분석이 조용히 작다."""
    names = ", ".join(f"{bim_ledger.dashed(m)}(마감 {bim_fetch.closes_on(m).isoformat()})" for m in months)
    return (f"{names} 은 마감({bim_fetch.CLOSE_RULE}) 전이라 숫자가 아직 들어오는 중이다 — 그 달을 쓰기 전에 fetch 를 다시 불러 바뀐 것을"
            f" 받고(바뀐 달만 다시 받는다), 직전 달과 줄 수(fetch 의 prev_rows) · 합계를 견준다. 눈에 띄게 적으면 아직 덜 들어온 값이라고, 아니어도"
            f" 마감 전 값이라고 답에 말한다.")


def parser() -> argparse.ArgumentParser:
    """명령마다의 인자 — --help 가 이것에서 선다."""
    ap = argparse.ArgumentParser(prog="bim.py", formatter_class=argparse.RawDescriptionHelpFormatter,
                                 description="BI-Matrix 보고서 데이터를 받아 이 PC 의 원장에 쌓고 골라 본다",
                                 epilog=ep_command.exit_legend(EXITS, {EXIT_TOOL: TOOL_AGAIN}))
    sub = ap.add_subparsers(dest="command", required=True, parser_class=ep_command.WholeFlags)
    p = sub.add_parser("reports", help="보고서 이름의 낱말 → 보고서 코드")
    p.add_argument("find", help="보고서 이름의 낱말(「손익센터별」)")
    p = sub.add_parser("report", help="보고서 하나의 데이터셋 · 연결 · 조건 · 콤보 선택지")
    p.add_argument("code", help="보고서 코드(reports 의 code)")
    p.add_argument("--sql", metavar="폴더", help="데이터셋마다의 SQL 원문을 그 폴더에 남긴다")
    p = sub.add_parser("fetch", help="원장 하나를 기간만큼 채운다 — 없는 달은 받고, 바뀌었을 수 있는 달은 묻고 바뀐 것만 받는다")
    p.add_argument("ledger", help="원장 이름(status 의 defined · local)")
    p.add_argument("--from", dest="since", required=True, metavar="YYYY-MM")
    p.add_argument("--to", dest="until", required=True, metavar="YYYY-MM")
    p.add_argument("--check", action="store_true", help="확정된 달도 서버와 견준다 — 달마다 same(그대로) · changed(바뀌어 다시 받음 · rows_before) · got(새로 받음). 원장 숫자가 이상할 때 그 원장 · 그 달만 부른다")
    p.add_argument("--long", action="store_true", help=f"받는 어림이 {ledger_core.LONG_SECONDS} 초를 넘어도 받는다({ledger_core.spoken_seconds(ledger_core.MOST_SECONDS)}까지) — 배경으로 띄웠거나 셸 시한을 그만큼 길게 줬을 때. 어림이 {ledger_core.spoken_seconds(ledger_core.ASK_SECONDS)}을 넘으면 사용자가 그 시간을 듣고 받자고 한 뒤에만 붙인다")
    p = sub.add_parser("lines", help="원장 숫자에서 SAP 전표 줄로 내려간다 — 계정 · 코스트센터 · 달로 고른 줄(금액 큰 차례)과 다 더한 합")
    p.add_argument("--account", action="append", metavar="계정", help="계정 코드 — 원장 열의 값(「52216105 : …」)을 그대로 줘도 된다 · 여러 번")
    p.add_argument("--center", action="append", metavar="코스트센터", help="코스트센터 코드(「AA0200 : …」도) · 여러 번")
    p.add_argument("--text", metavar="말", help="전표 줄 적요에 든 말")
    p.add_argument("--from", dest="since", required=True, metavar="YYYY-MM")
    p.add_argument("--to", dest="until", required=True, metavar="YYYY-MM", help="같은 해 안 — 해가 다르면 해마다 부른다")
    p.add_argument("--most", type=int, default=30, metavar="N", help="싣는 줄 수(기본 30) — 합 · 줄 수는 다 센 것이다")
    p.add_argument("--expect", type=float, metavar="원", help="원장에서 낸 같은 조건의 합 — 주면 맞나(gap)를 단다")
    p = sub.add_parser("sql", help="SELECT 하나를 서버에 바로 보낸다 — 보고서 · 원장에 없는 SAP 테이블(CSAP.…)의 건수 · 합계")
    p.add_argument("sql", help=f"오라클 SELECT — SAP 테이블은 CSAP.<테이블>. 클라이언트 칸('{bim_sap.CLIENT}')은 테이블마다 이름이 다르다(MANDT ·"
                               f" 품질 테이블은 MANDANT) — 짓기 전에 table <테이블> 로 클라이언트 칸 · 열쇠 · 날짜 칸을 본다. 포스코퓨처엠은 BUKRS='{bim_sap.COMPANY}'."
                               f" 원화 금액은 ×{bim_sap.WON_SHIFT} 이 원이다. 전표 머리는 CSAP.BKPF · 전표 줄은 {VOUCHER_TABLES} 가 읽히고,"
                               f" 손익센터 · 사업영역별 총계정원장 줄은 {GL_LINES}. {SAP_ABSENT} 는 분석계에 없다 — 읽히는 테이블은"
                               f" ALL_TABLES(OWNER='CSAP' 말고도 CMEIS 따위)로 본다")
    p.add_argument("--conn", default=bim_sap.SAP_CONN, metavar="연결",
                   help="연결 코드 — 기본은 SAP 테이블이 읽히는 「MES분석시스템」 · 다른 연결은 report 의 datasets[].connection")
    p.add_argument("--out", metavar="파일.json|파일.md", help=f"결과 전부를 파일로(없으면 서버에서 {SQL_CAP} 줄까지) — .csv 는 DRM 이 감싸 안 받는다")
    p = sub.add_parser("table", help="SAP 테이블 하나의 구조 — 클라이언트 칸 · 열쇠 · 날짜 칸 · 칸마다 형과 설명")
    p.add_argument("table", help="테이블 이름(CSAP 아래 — 「QALS」)")
    p = sub.add_parser("status", help="받아 둔 원장 · 달 — 서버에 안 간다")
    p.add_argument("ledger", nargs="?", help="원장 이름 — 없으면 전부")
    p = sub.add_parser("catalog", help="받아 둔 원장에서 원장 목록(references/LEDGERS.md)을 짓는다 — 서버에 안 간다")
    p.add_argument("--out", metavar="파일.md", help="쓸 자리(없으면 스킬의 references/LEDGERS.md)")
    p = sub.add_parser("load", help="파일 원장에 CSV 한 장을 넣는다 — 계획 · 목표처럼 BI-Matrix 밖의 숫자 · 서버에 안 간다")
    p.add_argument("ledger", help="파일 원장 이름(원장 정의에 source = \"file\")")
    p.add_argument("--file", required=True, metavar="표.csv", help="UTF-8 CSV — 첫 줄이 열 이름, 달은 _month 열(202705 · 2027-05 · 2027년 5월)이나 --month")
    p.add_argument("--month", metavar="YYYY-MM", help="CSV 에 _month 열이 없을 때 줄 전부의 달")
    p = sub.add_parser("export", help="원장 하나를 폴더에 내보낸다 — 달마다 <YYYYMM>.json.gz(기간 없는 원장은 <원장>.json.gz) · 서버에 안 간다")
    p.add_argument("ledger", help="원장 이름")
    p.add_argument("--to", dest="folder", required=True, metavar="폴더", help="낼 폴더 — 비영속 PC 는 프로젝트 저장소 안")
    p = sub.add_parser("import", help="export 가 낸 파일을 원장에 되돌린다 — 든 달마다 바꿔 끼운다 · 서버에 안 간다")
    p.add_argument("ledger", help="원장 이름")
    p.add_argument("--from", dest="source", required=True, metavar="폴더|파일",
                   help="export 의 폴더, 또는 줄 객체 배열 .json.gz 한 장(기간 칸이 있는 원본 테이블 원장은 그 칸으로 달을 가른다)")
    p.add_argument("--fetched", metavar="YYYY-MM-DD", help="곁 파일(<원장>.months.json)이 없을 때 그 파일을 서버에서 받은 날 — 확정 달을 다시 안 묻는다")
    p = sub.add_parser("query", help="원장에 SELECT 하나 — 서버에 안 간다")
    p.add_argument("sql", help="SQLite SELECT — 표 이름은 원장 이름, 달은 _month(YYYYMM)")
    p.add_argument("--out", metavar="파일.json|파일.md", help="결과 전부를 파일로 — .csv 는 DRM 이 감싸 안 받는다")
    for name in ("reports", "query", "sql", "table"):
        sub.choices[name].add_argument("--start", type=int, default=0, help="몇째 줄부터")
        sub.choices[name].add_argument("--most", type=int, default=MOST_ROWS, help="몇 줄까지")
    return ap


SERVER = {"reports": do_reports, "report": do_report, "fetch": do_fetch, "lines": do_lines, "sql": do_sql, "table": do_table}
GUARDS = {"fetch": _fetch_args, "lines": _want, "sql": _sql_args}                   # 세션을 받기 전에 가리는 인자 — 세션이 없어도 인자 오류가 먼저 나온다 · 그 답을 손이 받는다
LOCAL = {"status": do_status, "query": do_query, "catalog": do_catalog, "load": do_load, "export": do_export, "import": do_import}


def main(argv=None) -> int:
    """명령 하나 — JSON 답 하나와 종료 값."""
    ep_command.utf8_out()
    args = parser().parse_args(argv)
    if args.command in LOCAL:
        return ep_command.finish(lambda app: LOCAL[args.command](args), "bim_session", HERE)
    return ep_command.finish(lambda app: ep_command.guarded_session(args, GUARDS, lambda a, f, *held: SERVER[a.command](a, app.Bim(f), *held),
                                                                    (app.SessionExpired, app.SessionMissing), (), local=_before_session),
                             "bim_session", HERE)


if __name__ == "__main__":
    sys.exit(main())
