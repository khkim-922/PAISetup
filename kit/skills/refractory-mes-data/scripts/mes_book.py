"""MES 원장 · 메뉴 나무의 명령 — ``mes.py`` 의 tree · ledgers · fetch · now · query · status · catalog 의 몸. 망에 닿는 것은 넘겨받은 둘뿐이다 —
세션 ``Mes`` 로는 읽기(``Mes.read``)만 보내고, ``do_tree`` 는 화면 파일 받기(``fetch``)로 화면 파일을 받는다.

부르는 꼴::

    do_tree(args, rows, fetch)    # 메뉴 나무(references/MES_MENU.md) — 화면 파일은 곁간에서, 없으면 받는다
    do_fetch(args, mes)           # 원장 하나 — snapshot 은 오늘의 모습, dated 는 기간의 안 받은 날
    do_now(args, mes)             # 지금 읽기 — 원장에 안 남기고 바로 낸다(--keep 이면 오늘의 모습으로 남긴다)
    READING[명령](args) · do_ledgers(args)   # query · status · catalog(ledger_cli.Book.hands) · ledgers — 서버에 안 간다
"""

from __future__ import annotations

import argparse
import pathlib
import time

import day_ledger
import ep_command
import ep_session
import ledger_core
from day_ledger import MAX_READS, Ledger
from ep_command import EXIT_ARGS, EXIT_TOOL, Stop
from ep_session import AppError
import ledger_cli
import mes_ledger
import mes_tree
import xplatform

HERE = pathlib.Path(__file__).resolve().parent
LEDGERS_FILE = HERE / "mes_ledgers.toml"
MARKS_FILE = HERE / "mes_marks.toml"
CATALOG = HERE.parent / "references" / "MES_LEDGERS.md"
TREE = HERE.parent / "references" / "MES_MENU.md"
LEDGER_FILE, LEDGER_ENV = "mes.sqlite", "MES_LEDGER"
FORMS_DIR = "forms"          # 데이터 뿌리 아래 이 스킬 폴더의 화면 파일 곁간
MAX_DAYS = 31                # 받기 한 판이 --long 없이 받는 날 수의 끝
SHOWS = "원장 이름 · 화면 · 갈래"   # ledgers 가 내는 것 — 없는 원장 이름의 다음 말(spec_of · status)
SLOW_STOP = ("MES 가 시한 안에 답하지 않아 받기를 멈췄다. 다음: 다시 보내지 않는다(끊어도 서버는 그 조회를 끝까지 짓는다). 사람에게 알리고, 답 머리가 "
             "안 왔으면 그 원장 정의의 wait(답 머리를 기다리는 초)를 늘리거나 받는 범위를 줄이자고 묻는다")
SLOW_RESUME = " — 앞서 받은 묶음은 원장에 남아 남은 날부터 잇는다"   # 날마다 쌓는 원장의 받기만 이어 받는다


def ledger_path() -> pathlib.Path:
    return day_ledger.ledger_path(LEDGER_FILE, LEDGER_ENV)


def specs() -> dict:
    return mes_ledger.load(LEDGERS_FILE)


def spec_of(name: str) -> dict:
    return ledger_cli.spec_of(specs(), name, SHOWS)


def _reader(mes, args, spec: dict):
    """읽기 하나 — ``Mes.read`` 가 세션이 죽었을 때만 다시 선다. MES 가 거절하면 ``ep_session.AppError``(종료 1 — 까닭을 사람에게 전한다).
    시한을 넘기면 다시 보내지 않고 받기를 멈춘다(``SLOW_STOP`` — 바쁜 서버에 같은 읽기를 더 얹지 않는다). 한 명령이 보낸 읽기가 ``--long``
    없이 ``MAX_READS`` 에 이르면 큰 받기의 문(``ledger_core.big_fetch``)에서 멈춘다 — 열쇠마다 읽는 원장은 보내기 전에 셀 수 없어 보내면서 센다."""
    sent = [0]
    resume = SLOW_RESUME if spec["kind"] == "dated" and getattr(args, "command", "") == "fetch" else ""

    def read(service: str, params: dict) -> dict:
        if sent[0] >= MAX_READS and not args.long:
            why = f"운영 MES 원장 {spec['menu']} — 읽기 {sent[0]} 번을 보내 한 판의 끝(읽기 {MAX_READS} 번)에 이르렀다"
            raise Stop(EXIT_TOOL, "tool", f"{why} — 멈췄다{resume}. 다음: {ledger_core.ASK_PURPOSE}. 남은 것을 다 받자고 하면 {ledger_core.BACKGROUND}",
                       stepped=True)
        sent[0] += 1
        try:
            got = mes.read(service, params, wait=spec.get("wait"))
        except AppError as exc:
            if ep_session.slow(exc):
                raise Stop(EXIT_TOOL, "tool", f"{exc}. {SLOW_STOP}{resume}", stepped=True) from exc
            raise
        if not xplatform.ok(got):
            why = xplatform.refusal(got)
            raise AppError(f"MES 가 읽기를 거절했다({service}): {why}" + (" — 조금 뒤 다시 받는다" if xplatform.no_code(got) else ""))
        return got
    return read


# ── 받기 ─────────────────────────────────────────────────────────────────
def fill(db: Ledger, name: str, spec: dict, read, first: str, last: str) -> dict:
    """한 묶음을 받아 날마다 바꿔 끼운다 — 그 묶음의 날 · 줄 수 · 날 밖 줄 수 · 보낸 읽기 수 · 걸린 초."""
    start = time.time()
    got = mes_ledger.pull(read, spec, first, last)
    db.put_span(name, first, last, got["columns"], got["types"], got["rows"])
    return {"from": first, "to": last, "rows": len(got["rows"]), "stray": len(got["stray"]), "calls": got["calls"],
            "seconds": round(time.time() - start, 1)}


def do_fetch(args, mes) -> dict:
    """원장 하나를 채운다 — snapshot 은 오늘의 모습 한 벌(오늘을 바꿔 끼운다), dated 는 ``--from`` ~ ``--to`` 의 안 받은 날과 ``again`` 안의 날을
    ``chunk`` 날씩. 묶음마다 받아 바로 쌓아, 도중에 멈춰도 받은 묶음은 남는다."""
    spec, today = spec_of(args.ledger), ledger_cli.today(args)
    first, last = ledger_cli.day_arg(args.start or None, "--from"), ledger_cli.day_arg(args.end or args.start or None, "--to")
    if spec["kind"] == "dated" and not first:
        raise Stop(EXIT_ARGS, "args", f"원장 {args.ledger} 은 날마다 쌓는다 — --from YYYYMMDD (--to YYYYMMDD) 를 준다")
    if spec["kind"] == "snapshot" and (first or args.end):
        raise Stop(EXIT_ARGS, "args", f"원장 {args.ledger} 은 받은 날의 모습을 쌓는다 — 지난 날은 못 받는다. --from 없이 부른다")
    if first and first > last:
        raise Stop(EXIT_ARGS, "args", f"--from {first} 가 --to {last} 뒤다")
    path, read = ledger_path(), _reader(mes, args, spec)

    def planned(db) -> tuple[list, list]:
        days = mes_ledger.to_fetch(spec, first or today, last or today, today, {r["day"] for r in day_ledger.days(db.db, args.ledger)})
        return days, day_ledger.runs(days, spec.get("chunk", 1))

    with Ledger(path, args.ledger) as db:
        days, plan = planned(db)
        held = _held_back(args, spec, len(plan), len(days))
        if held:
            return held
        done = [fill(db, args.ledger, spec, read, a, b) for a, b in plan]
    out = {"ledger": args.ledger, "menu": spec["menu"], "kind": spec["kind"], "file": str(path), "fetched": len(done),
           "rows": sum(r["rows"] for r in done), "seconds": round(sum(r["seconds"] for r in done), 1), "runs": done}
    out["next"] = (f"query \"SELECT … FROM {args.ledger} WHERE _day = '{today}'\" 로 오늘의 모습을 고른다" if spec["kind"] == "snapshot"
                   else ledger_cli.fetched_next(args.ledger, plan, done, first, last))   # snapshot 은 받은 날 하나라 날 밖 줄이 없다
    return out


def do_sample(args, mes) -> dict:
    """원장 하나의 표본 — ``ledger_cli.sample`` 이 넓힐 판을 정하고 받기는 ``do_fetch`` 다(같은 멈춤 · 같은 쌓기)."""
    spec = spec_of(args.ledger)
    def fetch(first, last):
        return do_fetch(argparse.Namespace(**{**vars(args), "start": first, "end": last, "long": False}), mes)
    return ledger_cli.sample(fetch, args.ledger, spec["kind"], ledger_cli.today(args))


def _held_back(args, spec: dict, runs: int, days: int) -> dict | None:
    """받기 앞 멈춤 — 보낼 읽기(``mes_ledger.reads``)가 ``MAX_READS`` 를 넘거나 받을 날이 ``MAX_DAYS`` 를 넘으면 보내지 않고 그 수와 다음 걸음을
    답한다(``--long`` 이면 보낸다 — 원장 바탕 ``ledger_core.big_fetch``). 보낼 일이면 None."""
    n = mes_ledger.reads(spec, runs)
    if n <= MAX_READS and days <= MAX_DAYS:
        return None
    amount = f"읽기 {n} 번" + (f" · {days} 날" if spec["kind"] == "dated" else "") + (" 넘게(열쇠마다 더 읽는다)" if spec.get("keys") else "")
    nxt = ledger_core.big_fetch(f"운영 MES 원장 {args.ledger} — {amount}로 한 판의 끝(읽기 {MAX_READS} 번 · {MAX_DAYS} 날)을 넘는다", args.long,
                                narrow=spec["kind"] == "dated" and args.command == "fetch")
    if nxt is None:
        return None
    return {"ledger": args.ledger, "reads": n, "days": days, "held": True, "next": nxt}


def do_now(args, mes) -> dict:
    """지금 읽기 — snapshot 원장 하나의 지금 모습을 원장에 안 남기고 낸다(``--keep`` 이면 오늘의 날로 원장에도 바꿔 끼운다). ``--where 열=값``
    은 받은 줄을 이 PC 에서 거른다(서버 조건이 아니다 — 받는 양은 같다)."""
    spec, today = spec_of(args.ledger), ledger_cli.today(args)
    if spec["kind"] != "snapshot":
        raise Stop(EXIT_ARGS, "args", f"원장 {args.ledger} 은 날마다 쌓는 원장이라 지금 읽기가 없다 — fetch {args.ledger} --from … 로 받는다")
    if args.out:
        ep_command.refuse_table_kind(args.out)   # 읽기를 다 보낸 뒤에 거절하지 않게 — 보내기 전에 가린다
    held = _held_back(args, spec, 1, 1)
    if held:
        return held
    wanted = ledger_cli.pairs(args.where)   # 꼴 틀린 --where 는 읽기를 보내기 전에
    start = time.time()
    got = mes_ledger.pull(_reader(mes, args, spec), spec, today, today)
    if args.keep:
        with Ledger(ledger_path(), args.ledger) as db:
            db.put(args.ledger, today, got["columns"], got["types"], got["rows"])
    rows = _where(got, wanted, args.ledger)
    out = {"ledger": args.ledger, "menu": spec["menu"], "at": time.strftime("%Y-%m-%d %H:%M"), "seconds": round(time.time() - start, 1),
           "count": len(rows), "columns": got["columns"], **({"kept": str(ledger_path())} if args.keep else {})}
    if args.out:
        out["file"] = ep_command.table_file(args.out, got["columns"], [[r.get(c) for c in got["columns"]] for r in rows], f"now {args.ledger}")
    pick = f"query \"SELECT … FROM {args.ledger} WHERE _day = '{today}'\" 로 고른다"
    more = ("남은 줄은 file 에 다 있다" if args.out else f"남은 줄은 원장에 남겼다 — {pick}" if args.keep
            else f"남은 줄 — now 를 다시 부르면 서버를 처음부터 다시 읽는다. 전부는 --out <파일.json|파일.md> 를 더해 한 번 부르고, 골라 볼 일이면 --keep 을 더해 남긴 뒤 {pick}")
    return ep_command.fit_rows(out, "rows", rows, 0, args.most, lambda n: more, ep_command.OUT_BYTES)


def _where(got: dict, wanted: dict, ledger: str) -> list:
    """받은 줄(``mes_ledger.pull`` 의 답) 가운데 ``--where`` 의 열=값에 다 맞는 줄 — 날 열(``_day``)은 뺀다. 원장에 없는 열이면 Stop(인자)."""
    unknown = [k for k in wanted if k not in got["columns"]]
    if unknown:
        raise Stop(EXIT_ARGS, "args", f"--where 의 열 {', '.join(unknown)} 이 원장 {ledger} 에 없다 — 열: {', '.join(got['columns'])}")
    return [{k: v for k, v in r.items() if k != "_day"} for r in got["rows"] if all(str(r.get(k)) == v for k, v in wanted.items())]


# ── 고르기 · 보기 — 서버에 안 간다 ──────────────────────────────────────
def book() -> ledger_cli.Book:
    return ledger_cli.Book(ledger_path(), specs(), "mes.py", SHOWS)


READING = ledger_cli.Book.hands(book, CATALOG, "MES 원장 목록", HERE)


def do_ledgers(args) -> dict:
    """원장 정의 — 이름 · 화면 · 갈래 · 동작. 낱말(``find``)을 주면 그 낱말이 이름 · 메뉴 · 화면 번호에 든 원장만(``ledger_cli.matching``). 서버에 안 간다."""
    got = specs()
    names = ledger_cli.matching(got, args.find) if getattr(args, "find", None) else list(got)
    out = {"ledgers": {k: {"menu": got[k]["menu"], "screen": got[k]["screen"], "kind": got[k]["kind"],
                           "service": f"{got[k]['service']}&{got[k]['action']}"} for k in names},
           "next": "snapshot 원장은 now <원장>(지금 읽기) · fetch <원장>(오늘의 모습을 쌓기), dated 원장은 fetch <원장> --from YYYYMMDD --to YYYYMMDD"}
    if not names:
        out["next"] = f"{args.find} 이 든 원장이 없다 — 낱말 없이 ledgers 로 전부 보거나, 원장 없는 화면은 menu {args.find} 로 찾는다"
    return out


def forms(refresh: bool) -> mes_tree.FormCache:
    """화면 파일 곁간 — ``tree`` 와 ``screen`` 이 같은 자리에서 읽는다(``--refresh`` 면 다시 받는다)."""
    return mes_tree.FormCache(day_ledger.home() / FORMS_DIR, refresh)


# ── 메뉴 나무 ────────────────────────────────────────────────────────────
def do_tree(args, rows: list, fetch) -> dict:
    """메뉴 나무 한 장 — 메뉴 표(``rows``)의 화면마다 화면 파일(곁간에서, 없거나 ``--refresh`` 면 ``fetch(경로)`` 로 받는다)의 읽기 · 쓰기와
    ``mes_marks.toml`` 의 가름 · 원장 정의의 손가락을 붙여 ``--out``(없으면 ``references/MES_MENU.md``)에 쓴다. 받은 화면 수 · 든 초를 낸다."""
    target = ep_command.doc_target(HERE, args.out, TREE, "메뉴 나무", "tree")
    cache = forms(args.refresh)
    start, fetched, calls = time.time(), 0, {}
    for r in rows:
        if r["file"]:
            text, took = cache.get(r["file"], fetch)
            fetched += took > 0
            calls[r["screen"]] = mes_tree.calls_by_kind(text)
    marks = mes_tree.load_marks(MARKS_FILE, set(calls))
    fingers: dict[str, list] = {}
    for name, s in specs().items():
        fingers.setdefault(s["screen"], []).append(name)
    doc = mes_tree.render(rows, calls, marks, fingers)
    ep_command.write_doc(target, doc)
    unmarked = sorted(set(calls) - set(marks))
    out = {"file": str(target), "screens": len(calls), "fetched": fetched, "seconds": round(time.time() - start, 1),
           "forms": str(cache.root), "unmarked": unmarked}
    out["next"] = ("가름이 없는 화면이 있다 — mes_marks.toml 에 가름 · 까닭을 적고 tree 를 다시 돈다" if unmarked
                   else "고친 메뉴 나무를 커밋한다" if not args.out else "그 파일의 가름 · 손가락을 본다")
    return out

