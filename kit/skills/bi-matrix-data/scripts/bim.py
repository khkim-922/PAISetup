"""BI-Matrix 보고서 데이터를 받아 이 PC 의 원장에 쌓고 골라 본다 — 서버에는 보고서가 든 SELECT 만 보내고, 고르기 · 합계는 원장에서 한다.

부르는 꼴 · 명령마다의 인자 · 종료 값은 ``--help`` 가 낸다. 이 머리말은 고치는 사람이 읽는 계약만 든다.

- 세션 — ``bim_session.Bim`` 이 ep-login 의 세션 파일로 스스로 선다(``ep_command.guarded_session`` — 인자를 먼저 가리고, 낡은 파일이면 받는
  손을 한 번 띄운다). 끊겼으면 종료 3 과 ep-login 의 다음 걸음
- 서버에 가는 명령 — ``reports``(보고서 찾기) · ``report``(보고서 하나의 데이터셋 · 조건) · ``fetch``(원장 채우기)
- 로컬만 보는 명령 — ``status``(받아 둔 달) · ``query``(원장에 SELECT) · ``catalog``(원장 목록 짓기). 서버에 안 닿아 세션이 없어도 돈다
- 원장 — ``%LOCALAPPDATA%\\bi-matrix\\ledger.sqlite``(``BIM_LEDGER`` 로 바꾼다)
- 내는 것 — 표준 출력에 JSON 하나 · ``OUT_BYTES`` 를 안 넘는다. 표 전부는 ``--out`` 의 CSV 로
"""

from __future__ import annotations

import argparse
import csv
import os
import pathlib
import re
import sys
import time

HERE = pathlib.Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))
import bim_session  # noqa: E402,F401 — 형제 스킬 ep-login 의 자리를 sys.path 에 넣는 한 곳이다
import ep_command  # noqa: E402
from ep_command import EXIT_ARGS, EXIT_OK, EXIT_SESSION, EXIT_TOOL, Stop  # noqa: E402
import bim_book  # noqa: E402
import bim_catalog  # noqa: E402
import bim_fetch  # noqa: E402
import bim_ledger  # noqa: E402
import bim_sql  # noqa: E402

EXITS = {EXIT_OK, EXIT_TOOL, EXIT_ARGS, EXIT_SESSION}
CATALOG_CONN = "MTXRPTY"                      # BI-Matrix 저장소(보고서 목록)의 연결 코드
LEDGER_ENV = "BIM_LEDGER"
MOST_ROWS = 60
MONTH = re.compile(r"^\d{4}-?\d{2}$")
CATALOG = HERE.parent / "references" / "LEDGERS.md"     # 원장 목록 — 받기 전에 모델이 읽는다


def ledger_path() -> pathlib.Path:
    if os.environ.get(LEDGER_ENV):
        return pathlib.Path(os.environ[LEDGER_ENV])
    return pathlib.Path(os.environ.get("LOCALAPPDATA") or pathlib.Path.home()) / "bi-matrix" / "ledger.sqlite"


def _month(text: str, what: str) -> str:
    if not MONTH.match(text or ""):
        raise Stop(EXIT_ARGS, "args", f"{what} 는 YYYY-MM 꼴이다(받은 값 {text!r})")
    month = text.replace("-", "")
    if not 1 <= int(month[4:]) <= 12:
        raise Stop(EXIT_ARGS, "args", f"{what} 의 달이 1~12 가 아니다(받은 값 {text!r})")
    return month


def _period(args) -> tuple[str, str]:
    """``--from`` · ``--to`` → (첫 달, 끝 달) — 꼴이 아니거나 거꾸로면 Stop(인자). fetch 의 세션 앞 거름이기도 하다."""
    first, last = _month(args.since, "--from"), _month(args.until, "--to")
    if first > last:
        raise Stop(EXIT_ARGS, "args", f"--from({args.since}) 이 --to({args.until}) 보다 뒤다")
    return first, last


def _rows_out(out: dict, columns: list, rows: list, start: int, most: int) -> dict:
    """줄을 답 크기에 맞춰 싣는다 — 줄은 열 이름 → 값."""
    out["columns"] = columns
    return ep_command.fit_rows(out, "rows", [dict(zip(columns, r)) for r in rows], start, most,
                               lambda n: f"--start {n} 로 이어 본다 · 전부는 --out <파일.csv>", ep_command.OUT_BYTES)


def _write_csv(path: str, columns: list, rows: list) -> str:
    """CSV 한 장(UTF-8 BOM — 엑셀이 한글을 그대로 연다)."""
    p = pathlib.Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    with p.open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(columns)
        w.writerows(rows)
    return str(p)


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
    word = args.find.replace("'", "''")
    table = bim.select(CATALOG_CONN, "SELECT REPORT_CODE, REPORT_NAME, FOLDER_CODE, MODIFY_DATE FROM MTX_REPORT"
                                     f" WHERE REPORT_NAME LIKE '%{word}%' ORDER BY REPORT_NAME")
    return _rows_out({"count": len(table["rows"])}, ["code", "name", "folder", "modified"], table["rows"], args.start, args.most)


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
           "next": "원장으로 받으려면 ledgers.toml 에 [ledger.<이름>] 한 벌을 더한다 — 칸은 그 파일 머리가 든다"}
    if args.sql:
        out["files"] = _write_sqls(args.sql, book["datasets"])
    return out


def do_fetch(args, bim) -> dict:
    """원장 하나를 그 기간만큼 채운다 — 달마다 받았나(got) · 그대로였나(same) · 확정이라 안 물었나(kept) · 마감 전이라 안 건드렸나(open).
    마감 전 달이 있으면 「다음」이 사용자에게 물을 것을 댄다. ``PACE_MONTHS`` 달 이상(기간 없는 원장은 한 칸을) 새로 받은 판은 걸린 초를
    원장에 적는다 — 원장 목록이 받는 시간의 어림으로 싣는다. 도중에 멎어도 앞서 받은 달은
    원장에 남는다 — 같은 명령을 다시 부르면 남은 달부터 잇는다."""
    first, last = _period(args)
    try:
        db = bim_ledger.Ledger(ledger_path(), ledger=args.ledger)
    except bim_ledger.BadLedger as exc:
        raise Stop(EXIT_ARGS, "args", str(exc)) from exc
    except bim_ledger.Busy as exc:
        raise Stop(EXIT_TOOL, "tool", f"{exc}. 다음: 그 받기가 끝난 뒤 같은 명령을 다시 부른다 — 받은 달은 원장에 남아 남은 달부터 잇는다") from exc
    steps, began = [], time.time()
    try:
        try:
            plan = bim_fetch.Plan.of(args.ledger, bim, first)
        except bim_fetch.BadPlan as exc:
            raise Stop(EXIT_ARGS, "args", str(exc)) from exc
        except bim_sql.Unbound as exc:
            raise Stop(EXIT_ARGS, "args", f"{exc} — ledgers.toml 의 [ledger.{args.ledger}.fixed] 나 month 에 그 값을 더한다") from exc
        for step in bim_fetch.fetch(plan, bim, db, bim_ledger.month_range(first, last), args.check, args.closed):
            steps.append(step)
        did = {k: sum(1 for s in steps if s["did"] == k) for k in ("got", "same", "kept", "open")}
        if did["got"] >= bim_ledger.PACE_MONTHS or (did["got"] and not plan.month_rule):
            db.paced(args.ledger, did["got"], time.time() - began)
    except bim_ledger.BadLedger as exc:
        raise Stop(EXIT_ARGS, "args", f"{exc}. 다음: ledgers.toml 에서 그 원장을 새 이름으로 더해 처음부터 받는다 — 옛 원장은 그대로 남는다") from exc
    finally:
        db.close()
    nxt = f"query \"SELECT … FROM {args.ledger} WHERE _month BETWEEN '…' AND '…'\" 로 골라 본다"
    opened = [s for s in steps if s["did"] == "open"]
    if opened:
        names = ", ".join(f"{s['month'][:4]}-{s['month'][4:]}(마감 {s['closes']})" for s in opened)
        nxt = (f"{names} 은 마감({bim_fetch.CLOSE_RULE}) 전이라 안 받았다. 사용자에게 그 달이 마감됐나 묻고, 됐다고 하면 그 달만 --closed 로"
               f" 다시 부른다 — 아니면 마감 뒤에 부른다. 받은 달은 {nxt}")
    return {"ledger": args.ledger, "title": plan.title, "file": str(ledger_path()), "seconds": round(time.time() - began, 1),
            "done": did, "months": steps, "next": nxt}


# ── 로컬만 보는 명령 ─────────────────────────────────────────────────────
def do_status(args) -> dict:
    """받아 둔 원장 · 달 — 원장마다 한 줄(처음 · 끝 달 · 달 수 · 줄 수 · 확정 안 된 달), 원장 하나를 짚으면 달마다 줄 수 · 받은 때 · 확정인가.
    원장마다 달을 다 펴면 받은 해만큼 답이 길어진다."""
    defined = {k: v.get("title", "") for k, v in bim_fetch.ledgers().items()}
    if not ledger_path().is_file():
        return {"file": str(ledger_path()), "defined": defined, "ledgers": {},
                "next": f"어느 원장을 받을지는 {CATALOG} 을 앞에서부터 읽고 고른다 — 그 뒤 fetch <원장> --from YYYY-MM --to YYYY-MM"}
    db = bim_ledger.Ledger(ledger_path())
    try:
        out = {}
        for m in db.months(args.ledger):
            out.setdefault(m["ledger"], {"columns": db.columns(m["ledger"]), "months": []})["months"].append(
                {"month": m["month"], "rows": m["rows"], "fetched": time.strftime("%Y-%m-%d %H:%M", time.localtime(m["fetched_at"])),
                 "settled": bim_fetch.settled(m["month"], m["fetched_at"])})
    finally:
        db.close()
    if args.ledger:
        return {"file": str(ledger_path()), "ledgers": out}
    brief = {name: {"from": v["months"][0]["month"], "to": v["months"][-1]["month"], "months": len(v["months"]),
                    "rows": sum(m["rows"] for m in v["months"]), "open": [m["month"] for m in v["months"] if not m["settled"]]}
             for name, v in out.items()}
    return {"file": str(ledger_path()), "defined": defined, "ledgers": brief,
            "next": "status <원장> 이 그 원장의 열과 달마다 줄 수 · 받은 때를 낸다"}


def do_catalog(args) -> dict:
    """원장 목록 한 장 — 받아 둔 원장에서 메뉴 지도 · 열 → 원장 · 원장 자세히를 지어 ``--out`` 에 쓴다(없으면 스킬의 원장 목록)."""
    if not ledger_path().is_file():
        raise Stop(EXIT_ARGS, "args", "원장이 아직 없다 — 원장 목록은 받아 둔 원장에서 짓는다. 다음: fetch 로 원장을 먼저 받는다")
    out = pathlib.Path(args.out or CATALOG)
    text = bim_catalog.render(ledger_path(), bim_fetch.ledgers())
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(text, encoding="utf-8", newline="\n")
    return {"file": str(out), "bytes": len(text.encode("utf-8")), "next": "고친 원장 목록을 커밋한다 — 동료 PC 의 모델이 받기 전에 읽는다"}


def do_query(args) -> dict:
    """원장에 SELECT 하나 — 읽기 전용 연결이라 원장을 못 바꾼다. 짚은 원장의 그 기간에 안 받은 달이 있으면 ``missing`` 과 「다음」에 싣는다."""
    if not ledger_path().is_file():
        raise Stop(EXIT_ARGS, "args", "원장이 아직 없다. 다음: fetch <원장> --from YYYY-MM --to YYYY-MM 로 먼저 받는다")
    try:
        columns, rows = bim_ledger.query(ledger_path(), args.sql)
    except bim_ledger.sqlite3.Error as exc:
        raise Stop(EXIT_ARGS, "args", f"원장이 SQL 을 거절했다 — {exc}. status 로 원장 · 열 이름을 본다") from exc
    out = {"count": len(rows)}
    missing = bim_ledger.holes(ledger_path(), args.sql)
    if missing:
        out["missing"] = missing
        out["next"] = ("missing 의 달은 원장에 안 받아 합 · 줄에서 빠졌다 — 사용자에게 그 달이 빠진 답이라고 말하거나, 사용자에게 묻고"
                       " fetch <원장> 으로 그 달을 받은 뒤 다시 고른다")
    if args.out:
        out["file"] = _write_csv(args.out, columns, rows)
    return _rows_out(out, columns, rows, args.start, args.most)


def parser() -> argparse.ArgumentParser:
    """명령마다의 인자 — --help 가 이것에서 선다."""
    ap = argparse.ArgumentParser(prog="bim.py", formatter_class=argparse.RawDescriptionHelpFormatter,
                                 description="BI-Matrix 보고서 데이터를 받아 이 PC 의 원장에 쌓고 골라 본다",
                                 epilog=ep_command.exit_legend(EXITS))
    sub = ap.add_subparsers(dest="command", required=True)
    p = sub.add_parser("reports", help="보고서 이름의 낱말 → 보고서 코드")
    p.add_argument("find", help="보고서 이름의 낱말(「손익센터별」)")
    p = sub.add_parser("report", help="보고서 하나의 데이터셋 · 연결 · 조건 · 콤보 선택지")
    p.add_argument("code", help="보고서 코드(reports 의 code)")
    p.add_argument("--sql", metavar="폴더", help="데이터셋마다의 SQL 원문을 그 폴더에 남긴다")
    p = sub.add_parser("fetch", help="원장 하나를 기간만큼 채운다 — 없는 달은 받고, 바뀌었을 수 있는 달은 묻고 바뀐 것만 받는다")
    p.add_argument("ledger", help="원장 이름(ledgers.toml 의 [ledger.<이름>] · status 의 defined)")
    p.add_argument("--from", dest="since", required=True, metavar="YYYY-MM")
    p.add_argument("--to", dest="until", required=True, metavar="YYYY-MM")
    p.add_argument("--check", action="store_true", help="확정된 달도 바뀌었나 묻는다(감사로 뒤집힌 달을 찾을 때)")
    p.add_argument("--closed", action="store_true", help=f"마감({bim_fetch.CLOSE_RULE}) 전 달도 받는다 — 사용자가 그 달이 마감됐다고 했을 때만")
    p = sub.add_parser("status", help="받아 둔 원장 · 달 — 서버에 안 간다")
    p.add_argument("ledger", nargs="?", help="원장 이름 — 없으면 전부")
    p = sub.add_parser("catalog", help="받아 둔 원장에서 원장 목록(references/LEDGERS.md)을 짓는다 — 서버에 안 간다")
    p.add_argument("--out", metavar="파일.md", help="쓸 자리(없으면 스킬의 references/LEDGERS.md)")
    p = sub.add_parser("query", help="원장에 SELECT 하나 — 서버에 안 간다")
    p.add_argument("sql", help="SQLite SELECT — 표 이름은 원장 이름, 달은 _month(YYYYMM)")
    p.add_argument("--out", metavar="파일.csv", help="결과 전부를 CSV 로")
    for name in ("reports", "query"):
        sub.choices[name].add_argument("--start", type=int, default=0, help="몇째 줄부터")
        sub.choices[name].add_argument("--most", type=int, default=MOST_ROWS, help="몇 줄까지")
    return ap


SERVER = {"reports": do_reports, "report": do_report, "fetch": do_fetch}
GUARDS = {"fetch": _period}                   # 세션을 받기 전에 가리는 인자 — 세션이 없어도 인자 오류가 먼저 나온다
LOCAL = {"status": do_status, "query": do_query, "catalog": do_catalog}


def main(argv=None) -> int:
    """명령 하나 — JSON 답 하나와 종료 값."""
    ep_command.utf8_out()
    args = parser().parse_args(argv)
    if args.command in LOCAL:
        return ep_command.finish(lambda app: LOCAL[args.command](args), "bim_session", HERE)
    return ep_command.finish(lambda app: ep_command.guarded_session(args, GUARDS, lambda a, f: SERVER[a.command](a, app.Bim(f)),
                                                                    (app.SessionExpired, app.SessionMissing), ()), "bim_session", HERE)


if __name__ == "__main__":
    sys.exit(main())
