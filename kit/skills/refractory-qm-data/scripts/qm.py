"""품질관리(QM · ``qm.poscochemtech.com``) 검사실적의 손 — 화면 서비스로 받아 이 PC 의 원장(SQLite 한 파일)에 날 단위로 쌓고, SQL 로 골라
JSON · MD 로 꺼낸다. 로그인이 없다 — 품질관리는 세션 없이 읽기를 받는다.

부르는 꼴 · 명령마다의 인자 · 종료 값은 ``--help`` 가 낸다. 이 머리말은 고치는 사람이 읽는 계약만 든다.

- 원장 정의 — ``qm_ledgers.toml`` 의 한 벌이 원장 하나다(칸의 뜻은 그 파일의 머리). 받는 쪽은 ``qm_source.ScreenSource``, 쌓는 쪽은
  ``day_ledger`` 다 — DB 직접 연결로 바꿀 때는 같은 ``fetch`` 답을 내는 받는 쪽만 갈아 끼운다
- 받기 — ``fetch`` 는 기간 안의 안 받은 날과 정의의 ``again`` 안의 날을 ``chunk`` 날씩 묶어 받고, 받은 줄을 날마다 바꿔 끼운다(줄 없는
  날도 「받았다」로 남는다). 오늘 뒤의 날은 안 받는다. 원장 하나를 받는 손은 한 번에 하나다(``day_ledger.Busy``)
- 읽기만 — ``call`` 은 처음 보는 화면을 재는 자리이고 읽기 동작(``READ_ACTION``)만 보낸다. 그 밖의 동작과 ERP 로 보내는 서비스는 거절한다.
  ``fetch`` 도 같은 문(``reads_only``)이라, 원장 정의가 그런 동작 · 서비스를 들면 원장 정의를 거절한다
- 공정 추적 — 추적 갈래(``qm_ledgers.toml`` 의 ``[trace.*]``)에 든 원장을 받으면 뷰 ``lot_trace`` 를 받아 둔 원장만으로 다시 짓는다 —
  로트 · 공정 · 날 · 의뢰번호 · 차수 · 자재 · 판정 · 팔레트 · 원장 · 원장 줄 번호 한 줄씩. 검사값은 ``ledger`` 원장에 ``row_id``(rowid)로 다시 붙어 읽는다
- 원장 목록 — ``catalog`` 는 받아 둔 원장에서 원장마다 한 줄의 키(잰 것) · 열 · 빈 칸 · 잇는 열을 ``references/LEDGERS.md`` 에 짓는다(``ledger_catalog``)
- 내는 것 — 표준 출력에 JSON 하나 · ``OUT_BYTES`` 를 안 넘는다. 표 전부는 ``--out`` 의 ``.json`` · ``.md`` 로 — ``.csv`` · ``.txt`` 는
  Fasoo DRM 이 감싸 다른 프로그램이 못 읽어 안 쓴다
"""

from __future__ import annotations

import argparse
import json
import pathlib
import re
import sys
import time

HERE = pathlib.Path(__file__).resolve().parent
EP_LOGIN_SCRIPTS = HERE.parents[1] / "ep-login" / "scripts"
for _where in (HERE, EP_LOGIN_SCRIPTS):   # -I 로 돌면 제 폴더도 sys.path 에 없다
    if str(_where) not in sys.path:
        sys.path.insert(0, str(_where))

import ep_command  # noqa: E402
from ep_command import EXIT_ARGS, EXIT_OK, EXIT_TOOL, Stop  # noqa: E402
import day_ledger  # noqa: E402
from day_ledger import MAX_READS, BadLedger, Busy, Ledger  # noqa: E402,F401 — BadLedger · Busy 는 finish 가 qm 에서 찾는 이름
import ledger_catalog  # noqa: E402,F401 — 검사가 qm 에서 찾는 이름
import form_cache  # noqa: E402
import ledger_cli  # noqa: E402
import qm_source  # noqa: E402
from qm_source import QmError, ScreenSource  # noqa: E402,F401
import xplatform  # noqa: E402

LEDGERS_FILE = HERE / "qm_ledgers.toml"
LEDGER_FILE, LEDGER_ENV = "qm.sqlite", "QM_LEDGER"   # 원장 파일 · 그 자리를 바꾸는 환경값(검사가 임시 자리를 세운다)
CATALOG = HERE.parent / "references" / "LEDGERS.md"         # 원장 목록 — SQL 을 짜기 전에 모델이 읽는다
FORMS_DIR = "qm-forms"                                    # 원장 폴더(day_ledger.home) 아래 품질관리 화면 파일 곁간 — MES 의 곁간(forms)과 가른다
EXITS = {EXIT_OK, EXIT_TOOL, EXIT_ARGS}
READ_ACTION = re.compile(r"^(init|find|search)\w*$", re.I)   # call 이 보내는 조회 동작 낱말 — 저장 · 삭제 · 전송은 이 꼴이 아니다. 이 꼴이 아닌 읽기는 화면 파일의 가름(xplatform.calls_of)으로만 선다
READ_WORDS = "init · find · search…"                        # READ_ACTION 의 낱말 — 거절 말이 사람에게 댄다
REFUSED_SERVICES = ("pkrqm050", "pkrqm055")                 # ERP 로 검사 결과를 보내는 서비스 — 이름이 읽기 꼴이어도 안 보낸다
REQUIRED = ("menu", "service", "actions", "dataset", "dates")   # 원장 정의에 꼭 드는 칸 — actions 는 목록, dates 는 from · to 를 든 표
MAX_CHUNK = 92                                              # 한 요청의 날 수 끝 — 운영 서버라 석 달을 넘겨 보내지 않는다
MAX_DAYS = 31                                               # 받기 한 판(fetch · call)이 받는 날 수의 끝 — 한 달. 넘는 길은 없다
SHOWS = "원장 이름과 메뉴"                                   # ledgers 가 내는 것 — 없는 원장 이름의 다음 말(spec_of · status)
TRACE_VIEW = "lot_trace"                                    # 공정 추적 뷰 — 주간계획 로트 하나의 공정별 검사 줄
TRACE_ROW = ("한 줄 = 주간계획 로트(`lot`) 하나의 공정 검사 줄 하나(날 · 의뢰번호 · 차수 · 자재 · 판정 · 팔레트). 검사값은 그 줄의 `ledger` 원장에"
             " `rowid = row_id` 로 다시 붙어 읽는다 — 의뢰번호로 붙으면 차수 · 항목만큼 줄이 분다")   # 추적 뷰의 한 줄 — trace_select 의 꼴. 원장 목록이 싣는다
TRACE_COLUMNS = ("lot", "step", "step_order", "_day", "rqst_no", "inspt_seq", "material", "verdict", "pallet", "ledger", "row_id")
TRACE_DEFAULT = {"rqst": "RQST_NO", "seq": "INSPT_SEQ", "material": "MTRL_CD", "verdict": "VLTN_CD", "pallet": ""}


def ledger_path():
    """품질관리 원장 파일의 자리 — ``day_ledger.ledger_path`` 에 이 손의 파일 이름 · 환경값을 준다."""
    return day_ledger.ledger_path(LEDGER_FILE, LEDGER_ENV)


# ── 원장 정의 ────────────────────────────────────────────────────────────
def specs() -> dict:
    """``qm_ledgers.toml`` 의 원장 정의 — 이름 → 정의. 꼴이 틀리면 ``BadLedger``."""
    got = day_ledger.read_definitions(LEDGERS_FILE, "ledger")
    for name, spec in got.items():
        day_ledger.named(name)
        dates = spec.get("dates")
        if not all(spec.get(f) for f in REQUIRED) or not isinstance(spec["actions"], list) or not isinstance(dates, dict) \
                or not (dates.get("from") and dates.get("to")):
            raise BadLedger(f"원장 {name} 에 {' · '.join(REQUIRED)} 가 다 있어야 한다 — actions 는 동작 목록, dates 는 from · to 를 든 표다")
        if len(spec.get("actions", ())) > 1 and not spec.get("key"):
            raise BadLedger(f"원장 {name} 은 동작이 여럿인데 key 가 없다 — 줄을 맞출 열을 적는다")
        day_ledger.check_chunk(name, spec, MAX_CHUNK)
        joins = spec.get("join", {})
        if not isinstance(joins, dict) or not all(isinstance(to, str) and to.partition(".")[0] in got and to.partition(".")[2] for to in joins.values()):
            raise BadLedger(f"원장 {name} 의 join 은 {{열 = \"원장.열\"}} 표다 — 원장은 이 파일의 원장 이름이다")
        if not reads_only(spec.get("service", ""), spec.get("actions", ())):
            raise BadLedger(f"원장 {name} 의 동작이 읽기({READ_WORDS})가 아니거나 ERP 로 보내는 서비스다 — fetch 는 읽기만 보낸다")
    return got


def reads_only(service: str, actions=()) -> bool:
    """보내도 되는 읽기인가 — 서비스 글에 붙은 동작(``…-service&<동작>=1``)과 ``actions`` 가 다 조회 낱말(``READ_ACTION``)이고 ERP 로 보내는
    서비스(``REFUSED_SERVICES``)가 아니다. call · fetch 의 한 문."""
    name, *tail = service.split("&")
    every = [*actions, *(t.split("=")[0] for t in tail)]
    return all(READ_ACTION.match(a) for a in every) and not any(name.startswith(s) for s in REFUSED_SERVICES)


def traces() -> dict:
    """``qm_ledgers.toml`` 의 공정 추적 갈래 — 원장 → {step, order, rqst, seq, material, verdict, pallet, view, row}(view 는 갈래가 드는 뷰 이름,
    row 는 그 뷰의 한 줄 — 원장 목록이 싣는다)."""
    got = day_ledger.read_definitions(LEDGERS_FILE, "trace")
    for name, t in got.items():
        if not isinstance(t.get("order"), int) or not t.get("step"):
            raise BadLedger(f"공정 추적 갈래 {name} 에 step · order(정수)가 없다")
    return {name: {**TRACE_DEFAULT, **t, "view": TRACE_VIEW, "row": TRACE_ROW} for name, t in sorted(got.items(), key=lambda kv: kv[1]["order"])}


def trace_select(ledger: str, t: dict, have: list) -> str:
    """원장 하나를 추적 뷰의 열(``TRACE_COLUMNS``)로 읽는 SELECT — 원장에 없는 열(빈 글자이거나 받아 둔 열 ``have`` 밖)은 NULL 이고(SQLite 는
    없는 열 이름을 겹따옴표 글로 읽어 그 이름을 값으로 낸다), ``row_id`` 는 그 원장 줄의 rowid 다. 검사값은 ``row_id`` 로 그 원장에 다시
    붙는다 — 의뢰번호는 원장마다 한 줄이 아니라(차수 · 검사항목) 그것으로 붙으면 줄이 곱으로 분다."""
    col = lambda name: day_ledger.quoted(name) if name in have else "NULL"   # noqa: E731
    picks = [col("WKLY_PLAN_LOT_NO"), f"'{t['step']}'", str(t["order"]), "_day",
             col(t["rqst"]), col(t["seq"]), col(t["material"]), col(t["verdict"]), col(t["pallet"]), f"'{ledger}'", "rowid"]
    return (f"SELECT {', '.join(f'{p} AS {c}' for p, c in zip(picks, TRACE_COLUMNS))} FROM {day_ledger.quoted(ledger)}"
            f" WHERE {picks[0]} IS NOT NULL")


def trace_selects(conn) -> dict[str, str]:
    """추적 갈래의 원장마다 지금 받아 둔 열로 읽는 SELECT — 뷰를 지을 때와 파일의 뷰가 낡았나 볼 때 같은 글이다."""
    return {k: trace_select(k, t, day_ledger.columns(conn, k)) for k, t in traces().items()}


def rebuild_trace(db: Ledger) -> None:
    """공정 추적 뷰(``TRACE_VIEW``)를 받아 둔 원장으로 다시 짓는다 — 추적 갈래에 든 원장을 받은 뒤와, 앞 판이 지은 낡은 뷰를 고르기 전에."""
    db.view(TRACE_VIEW, trace_selects(db.db))


def spec_of(name: str) -> dict:
    return ledger_cli.spec_of(specs(), name, SHOWS)


# ── 받기 ─────────────────────────────────────────────────────────────────
def fill(db: Ledger, name: str, spec: dict, source, first: str, last: str) -> dict:
    """한 묶음을 받아 날마다 바꿔 끼운다 — 그 묶음의 날 · 줄 수 · 날 밖 줄 수."""
    got = source.fetch(spec, first, last)
    db.put_span(name, first, last, got["columns"], got["types"], got["rows"])
    return {"from": first, "to": last, "rows": len(got["rows"]), "stray": len(got["stray"])}


def do_fetch(args, source=None) -> dict:
    """원장 하나를 기간만큼 채운다 — 묶음마다 받아 바로 쌓아, 도중에 멈춰도 받은 묶음은 남는다."""
    spec = spec_of(args.ledger)
    first, last = ledger_cli.day_arg(args.start, "--from"), ledger_cli.day_arg(args.end or args.start, "--to")
    if first > last:
        raise Stop(EXIT_ARGS, "args", f"--from {first} 가 --to {last} 뒤다")
    today = ledger_cli.today(args)
    source = source or ScreenSource()
    path = ledger_path()
    def planned(db) -> tuple[list, list]:
        days = day_ledger.to_fetch(first, last, today, {r["day"] for r in day_ledger.days(db.db, args.ledger)}, spec.get("again", 0))
        return days, day_ledger.runs(days, spec.get("chunk", 1))

    with Ledger(path, args.ledger) as db:
        days, plan = planned(db)
        each = len(spec["actions"])                # 묶음마다 동작마다 요청 하나(qm_source.ScreenSource.fetch)
        why, row = db.claim(f"품질관리 원장 {spec['menu']}", args.ledger, len(plan) * each, len(days), MAX_DAYS)   # 한 판 · 15 분의 끝 — 넘는 길은 없다
        if why is not None:
            return {"ledger": args.ledger, "reads": len(plan) * each, "days": len(days), "held": True, "next": why}
        done, tried = [], 0
        try:
            for a, b in plan:
                tried += 1
                done.append(fill(db, args.ledger, spec, source, a, b))
        finally:   # 창 기록을 손댄 묶음만큼으로 — 멈춘 판의 안 보낸 몫으로 창을 막지 않는다
            db.settle(row, tried * each, sum(len(day_ledger.day_range(a, b)) for a, b in plan[:tried]))
        if args.ledger in traces():
            rebuild_trace(db)
    out = {"ledger": args.ledger, "menu": spec["menu"], "file": str(path), "asked": [first, last],
           "fetched": len(done), "rows": sum(r["rows"] for r in done), "runs": done}
    out["next"] = ledger_cli.fetched_next(args.ledger, plan, done, first, last, f" · 열은 status {args.ledger}")
    return out


def do_period(args, source=None) -> dict:
    """한 판 조회 — 원장 하나의 ``--from`` ~ ``--to`` 를 화면에서 기간을 넣고 한 번 누른 것처럼 한 번에(동작마다 하나) 보내고, 원장에 안 남기고
    낸다. 날 열(``_day``)은 빼고 기간 밖 · 날로 안 읽힌 줄도 싣는다 — 기간 합계 · 평균을 묻는 물음의 길이다. 한 판 · 15 분의 끝은 fetch 와 같다."""
    spec = spec_of(args.ledger)
    first, last = ledger_cli.day_arg(args.start, "--from"), ledger_cli.day_arg(args.end or args.start, "--to")
    if first > last:
        raise Stop(EXIT_ARGS, "args", f"--from {first} 가 --to {last} 뒤다")
    if args.out:
        ep_command.refuse_table_kind(args.out)   # 읽기를 보낸 뒤에 거절하지 않게
    reads, days = len(spec["actions"]), len(day_ledger.day_range(first, last))
    with Ledger(ledger_path()) as db:          # 원장 잠금 없이 — 창 기록만 쓴다. 보낼 요청은 동작 수 그대로라 고칠 것이 없다
        why, _ = db.claim(f"품질관리 원장 {spec['menu']}", args.ledger, reads, days, MAX_DAYS)
    if why is not None:
        return {"ledger": args.ledger, "reads": reads, "days": days, "held": True, "next": why}
    start = time.time()
    got = (source or ScreenSource()).fetch(spec, first, last, period=True)
    rows = [{k: v for k, v in r.items() if k != "_day"} for r in got["rows"] + got["stray"]]
    out = {"ledger": args.ledger, "menu": spec["menu"], "from": first, "to": last, "seconds": round(time.time() - start, 1), "calls": reads,
           "count": len(rows), "columns": got["columns"]}
    if args.out:
        out["file"] = ep_command.table_file(args.out, got["columns"], [[r.get(c) for c in got["columns"]] for r in rows], f"period {args.ledger}")
    more = "남은 줄은 file 에 다 있다" if args.out else "남은 줄 — 다시 부르면 서버를 다시 읽는다. 전부는 같은 부름에 --out <파일.json|파일.md> 를 더한다"
    return ep_command.fit_rows(out, "rows", rows, 0, args.most, lambda n: more, ep_command.OUT_BYTES)


def do_sample(args, source=None) -> dict:
    """원장 하나의 표본 — ``ledger_cli.sample`` 이 넓힐 판을 정하고 받기는 ``do_fetch`` 다(같은 멈춤 · 같은 쌓기)."""
    def fetch(first, last):
        return do_fetch(argparse.Namespace(**{**vars(args), "start": first, "end": last}), source)
    return ledger_cli.sample(fetch, args.ledger, "dated", ledger_cli.today(args))


# ── 고르기 · 보기 ────────────────────────────────────────────────────────
def book() -> ledger_cli.Book:
    """품질관리 원장의 고르기 · 보기 몸 — 원장 파일 · 원장 정의와 공정 추적 뷰(``lot_trace``)."""
    return ledger_cli.Book(ledger_path(), specs(), "qm.py", SHOWS, (TRACE_VIEW, rebuild_trace, _stale_view, list(traces())))


def _stale_view(path: pathlib.Path) -> bool:
    """원장 파일의 추적 뷰가 지금 받아 둔 원장으로 지을 뷰와 다른가 — 열이 다른 앞 판의 뷰도, 없는 열의 이름을 값으로 쓰던 앞 판의
    뷰도 낡았다. 뷰가 없으면 다르지 않다(고를 것이 없다)."""
    with day_ledger.read_only(path) as ro:
        built = ro.execute("SELECT sql FROM sqlite_master WHERE type = 'view' AND name = ?", (TRACE_VIEW,)).fetchone()
        return bool(built) and built[0] != day_ledger.view_sql(ro, TRACE_VIEW, trace_selects(ro))


def do_ledgers(args) -> dict:
    """원장 정의 — 이름 · 메뉴 · 화면 서비스 · 다시 받는 날 수와 원장에 안 든 메뉴(``[not_ledger]`` — 화면 번호 → 메뉴 · 까닭). 서버에 안 간다."""
    return {"ledgers": {k: {"menu": s["menu"], "service": s["service"], "actions": s["actions"], "again": s.get("again", 0)}
                        for k, s in specs().items()},
            "not_ledgers": day_ledger.read_definitions(LEDGERS_FILE, "not_ledger"),
            "next": "fetch <원장> --from YYYYMMDD --to YYYYMMDD 로 받는다"}


# ── 처음 보는 화면 ───────────────────────────────────────────────────────
def do_screen(args) -> dict:
    """화면 파일의 서버 호출 — 서비스 · 동작 · 조건 · 읽기냐 쓰기냐. 원장 정의를 새로 쓸 때 본다. 화면 파일은 곁간(``FORMS_DIR``)에서
    읽고(없거나 ``--refresh`` 면 받아 남긴다) 그 자리를 ``local`` 에 — 조회 함수를 그 파일에서 읽는다. 호출마다 ``request`` 는 ``call`` 이
    받는 「서비스&동작=1」 글이다(동작마다 하나)."""
    forms = form_cache.FormCache(day_ledger.home() / FORMS_DIR, args.refresh)
    path = f"{args.screen}.xfdl"
    calls = xplatform.calls_of(forms.get(path, lambda _: qm_source.ScreenSource().screen(args.screen))[0])
    for c in calls:
        c["request"] = [f"{c['service']}-service&{a}=1" for a in c["actions"]] if c["service"] else []
    return {"screen": args.screen, "local": str(forms.root / path), "count": len(calls), "calls": calls,
            "next": "call <request> --param 이름=값 … 로 읽어 보고, 쓸 만하면 qm_ledgers.toml 에 원장 한 벌을 더한다 — 조건의 {식} 자리는 화면에서 사람이 넣는 값이다. 화면 파일이 바뀌었으면 --refresh"}


def do_call(args) -> dict:
    """읽기 요청 하나 — 답의 표마다 열 · 줄 수와 앞 줄 몇 개. 쓰기 동작과 ERP 전송 서비스는 거절한다."""
    if args.service.count("&") != 1 or not reads_only(args.service):
        raise Stop(EXIT_ARGS, "args", f"{args.service} 는 읽기 동작({READ_WORDS}) 하나가 아니거나 ERP 로 보내는 서비스다 — 이 손은 읽기 하나만 보낸다")
    params = ledger_cli.pairs(args.param, "--param")
    with Ledger(ledger_path()) as db:          # 원장 잠금 없이 — 창 기록만 쓴다. 조건의 날 범위가 한 판의 날이다
        why, _ = db.claim(f"품질관리 요청 {args.service}", args.service, 1, day_ledger.span(params), MAX_DAYS)
    if why is not None:
        return {"service": args.service, "held": True, "next": why}
    got = qm_source.ScreenSource().call(args.service, params)
    out = {"service": args.service, "tables": {k: {"columns": t["columns"], "rows": len(t["rows"])} for k, t in got["datasets"].items()}}
    if args.out:
        out["file"] = write_json(args.out, got)
    first = next(iter(got["datasets"].values()), {"rows": []})["rows"]
    more = "표 전부는 file 에 있다" if args.out else "표 전부는 같은 부름에 --out <파일.json> 을 더해 받는다(서버를 다시 읽는다)"
    return ep_command.fit_rows(out, "rows", first, 0, args.most, lambda n: more, ep_command.OUT_BYTES)


def write_json(target: str, got: dict) -> str:
    path = pathlib.Path(target)
    if path.suffix.lower() != ".json":
        raise Stop(EXIT_ARGS, "args", "call 의 --out 은 .json 이다")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(got, ensure_ascii=False, indent=1), encoding="utf-8", newline="\n")
    return str(path)


# ── 명령 ─────────────────────────────────────────────────────────────────
def parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(prog="qm.py", formatter_class=argparse.RawDescriptionHelpFormatter,
                                 description="품질관리 검사실적 — 원장에 받아 SQL 로 고른다. 로그인이 없다",
                                 epilog=ep_command.exit_legend(EXITS))
    sub = ap.add_subparsers(dest="command", required=True)
    sub.add_parser("ledgers", help="원장 정의 — 원장 이름 · 메뉴 · 화면 서비스")
    p = sub.add_parser("fetch", help="원장 하나를 기간만큼 채운다 — 안 받은 날과 다시 받을 지난 날만 받는다")
    p.add_argument("ledger")
    p.add_argument("--from", dest="start", required=True, metavar="YYYYMMDD")
    p.add_argument("--to", dest="end", metavar="YYYYMMDD", help=f"없으면 --from 하루. 한 판은 요청 {MAX_READS} 번 · {MAX_DAYS} 날까지 — 넘으면 안 보낸다")
    p = sub.add_parser("period", help="한 판 조회 — 원장 하나의 기간을 화면에서 한 번 누른 것처럼 한 번에 읽고 원장에 안 남긴다."
                                       " 기간 합계 · 평균을 묻는 물음에 쓴다")
    p.add_argument("ledger")
    p.add_argument("--from", dest="start", required=True, metavar="YYYYMMDD")
    p.add_argument("--to", dest="end", metavar="YYYYMMDD", help=f"없으면 --from 하루. {MAX_DAYS} 날까지 — 넘으면 안 보낸다")
    p.add_argument("--out", metavar="파일.json|파일.md", help="줄 전부를 파일로")
    p.add_argument("--most", type=int, default=ledger_cli.MOST_ROWS, help="답에 싣는 줄 수")
    ledger_cli.add_reading(sub, "qm.py")
    p = sub.add_parser("screen", help="화면 파일의 서버 호출 — 새 원장 정의를 쓰기 전에 본다")
    p.add_argument("screen", help="화면 번호(q110205120)")
    p.add_argument("--refresh", action="store_true", help="곁간의 화면 파일을 다시 받는다")
    p = sub.add_parser("call", help="읽기 요청 하나 — 처음 보는 화면을 잰다")
    p.add_argument("service", help="<화면>-service&<동작>=1")
    p.add_argument("--param", action="append", default=[], metavar="이름=값")
    p.add_argument("--out", metavar="파일.json", help="답 전부를 파일로")
    p.add_argument("--most", type=int, default=5, help="첫 표에서 답에 싣는 줄 수")
    return ap


HANDS = {"ledgers": do_ledgers, "fetch": do_fetch, "period": do_period, "sample": do_sample, "screen": do_screen, "call": do_call, **ledger_cli.Book.hands(book, CATALOG, "품질관리 원장 목록", HERE, traces)}


def main(argv=None) -> int:
    """명령 하나 — JSON 답 하나와 종료 값."""
    ep_command.utf8_out()
    args = parser().parse_args(argv)
    return ep_command.finish(lambda app: HANDS[args.command](args), "qm", HERE,
                             app_error="QmError", args_errors=("BadLedger", "Busy"))


if __name__ == "__main__":
    sys.exit(main())
