"""MES 명령 가운데 원장과 메뉴 나무(tree · ledgers · fetch · now · query · status · catalog · export · import)의 몸 — 원장을 채우고, 서버의 지금 값과 기간을 한 번에 물은 합을 바로 내고, 화면
파일로 메뉴 글을 짓는다. 망에 닿는 것은 넘겨받은 둘뿐이다 — 세션 ``Mes`` 로는 읽기(``Mes.read``)만 보내고, ``do_tree`` 는 화면 파일 받기(``fetch``)로 화면 파일을 받는다.

부르는 꼴::

    do_tree(args, rows, fetch)    # 메뉴 나무(references/MES_MENU.md) — 화면 파일은 곁간에서, 없으면 받는다
    do_fetch(args, mes)           # 원장 하나 — snapshot 은 오늘의 모습, dated 는 기간의 안 받은 날
    do_now(args, mes)             # 지금 읽기 — 원장에 안 남기고 바로 낸다(--keep 이면 오늘의 모습으로 남긴다)
    READING[명령](args) · do_ledgers(args)   # query · status · catalog(ledger_cli.Book.hands) · ledgers — 서버에 안 간다
    do_export(args) · do_import(args)   # 원장 ↔ 프로젝트 저장소의 파일(``mes_carry``) — 서버에 안 간다
"""

from __future__ import annotations

import argparse
import pathlib
import time

import day_ledger
import ep_command
import ep_session
import form_cache
from day_ledger import Ledger
from ep_command import EXIT_ARGS, EXIT_TOOL, Stop
from ep_session import AppError
import ledger_cli
import mes_carry
import mes_ledger
import mes_tree
import request_limit
import xplatform

HERE = pathlib.Path(__file__).resolve().parent
LEDGERS_FILE = HERE / "mes_ledgers.toml"
MARKS_FILE = HERE / "mes_marks.toml"
CATALOG = HERE.parent / "references" / "MES_LEDGERS.md"
TREE = HERE.parent / "references" / "MES_MENU.md"
LEDGER_FILE, LEDGER_ENV = "mes.sqlite", "MES_LEDGER"
FORMS_DIR = "forms"          # 원장 폴더(day_ledger.home) 아래 MES 화면 파일 곁간 — 품질관리의 곁간(qm-forms)과 가른다
SHOWS = "원장 이름 · 화면 · 갈래"   # ledgers 가 내는 것 — 없는 원장 이름의 다음 말(spec_of · status)
SLOW_STOP = ("MES 가 시한 안에 답하지 않아 받기를 멈췄다. 다음: 다시 보내지 않는다(끊어도 서버는 그 조회를 끝까지 짓는다). 사람에게 알리고, 답 머리가 "
             "안 왔으면 그 원장 정의의 wait(답 머리를 기다리는 초)를 늘리거나 받는 범위를 줄이자고 묻는다")


def ledger_path() -> pathlib.Path:
    return day_ledger.ledger_path(LEDGER_FILE, LEDGER_ENV)


def specs() -> dict:
    return mes_ledger.load(LEDGERS_FILE)


def spec_of(name: str) -> dict:
    return ledger_cli.spec_of(specs(), name, SHOWS)


def _reader(mes, spec: dict, turn: request_limit.Turn):
    """읽기 하나 — ``Mes.read`` 가 세션이 죽었을 때만 다시 선다. MES 가 거절하면 ``ep_session.AppError``(종료 1 — 까닭을 사람에게 전한다).
    시한을 넘기면 다시 보내지 않고 받기를 멈춘다(``SLOW_STOP`` — 바쁜 서버에 같은 읽기를 더 얹지 않는다). 보낸 요청은 ``turn`` 이 센다 — 열쇠마다
    읽는 원장은 보내기 전에 본 읽기를 셀 수 없어, 한 판의 끝에 이르면 거기서 멈춘다."""
    def read(service: str, params: dict) -> dict:
        try:
            got = mes.read(service, params, wait=spec.get("wait"), turn=turn)
        except AppError as exc:
            if ep_session.slow(exc):
                raise Stop(EXIT_TOOL, "tool", f"{exc}. {SLOW_STOP}", stepped=True) from exc
            raise
        if not xplatform.ok(got):
            why = xplatform.refusal(got)
            raise AppError(f"MES 가 읽기를 거절했다({service}): {why}" + (" — 조금 뒤 다시 받는다" if xplatform.no_code(got) else ""))
        return got
    return read


# ── 받기 ─────────────────────────────────────────────────────────────────
def fill(db: Ledger, name: str, spec: dict, read, turn: request_limit.Turn, first: str, last: str) -> dict:
    """한 묶음을 받아 날마다 바꿔 끼운다 — 그 묶음의 날 · 줄 수 · 날 밖 줄 수 · 보낸 읽기 수 · 걸린 초."""
    start, before = time.time(), turn.sent
    got = mes_ledger.pull(read, spec, first, last)
    db.put_span(name, first, last, got["columns"], got["types"], got["rows"])
    return {"from": first, "to": last, "rows": len(got["rows"]), "stray": len(got["stray"]), "calls": turn.sent - before,
            "seconds": round(time.time() - start, 1)}


def do_fetch(args, mes) -> dict:
    """원장 하나를 채운다 — snapshot 은 오늘의 모습 한 벌(오늘을 바꿔 끼운다), dated 는 ``--from`` ~ ``--to`` 의 안 받은 날과 ``again`` 안의 날을
    ``chunk`` 날씩. 묶음마다 받아 바로 쌓아, 도중에 멈춰도 받은 묶음은 남는다 — 멈춘 말에 그 날을 다는 것은 명령의 끝이다(``ledger_cli.kept``)."""
    spec, today = spec_of(args.ledger), ledger_cli.today(args)
    first, last = ledger_cli.period_args(args)
    if spec["kind"] == "dated" and not first:
        raise Stop(EXIT_ARGS, "args", f"원장 {args.ledger} 은 날마다 쌓는다 — --from YYYYMMDD (--to YYYYMMDD) 를 준다")
    if spec["kind"] == "snapshot" and (first or args.end):
        raise Stop(EXIT_ARGS, "args", f"원장 {args.ledger} 은 받은 날의 모습을 쌓는다 — 지난 날은 못 받는다. --from 없이 부른다")
    path = ledger_path()
    with Ledger(path, args.ledger) as db:
        days = mes_ledger.to_fetch(spec, first or today, last or today, today, {r["day"] for r in day_ledger.days(db.db, args.ledger)})
        plan = day_ledger.runs(days, spec.get("chunk", 1))
        held, turn = _ask(args, spec, len(plan), plan)
        if held:
            return held
        with turn:
            read = _reader(mes, spec, turn)
            done = turn.each(plan, lambda a, b: fill(db, args.ledger, spec, read, turn, a, b))
    out = {"ledger": args.ledger, "menu": spec["menu"], "kind": spec["kind"], "file": str(path), "fetched": len(done),
           "rows": sum(r["rows"] for r in done), "seconds": round(sum(r["seconds"] for r in done), 1), "runs": done}
    out["next"] = (f"query \"SELECT … FROM {args.ledger} WHERE _day = '{today}'\" 로 오늘의 모습을 고른다" if spec["kind"] == "snapshot"
                   else ledger_cli.fetched_next(args.ledger, plan, done, first, last))   # snapshot 은 받은 날 하나라 날 밖 줄이 없다
    return out


def do_sample(args, mes) -> dict:
    """원장 하나의 표본 — ``ledger_cli.sample`` 이 넓힐 판을 정하고 받기는 ``do_fetch`` 다(같은 멈춤 · 같은 쌓기)."""
    spec = spec_of(args.ledger)
    def fetch(first, last):
        return do_fetch(argparse.Namespace(**{**vars(args), "start": first, "end": last}), mes)
    return ledger_cli.sample(fetch, args.ledger, spec["kind"], ledger_cli.today(args))


def _ask(args, spec: dict, times: int, spans: list) -> tuple[dict | None, request_limit.Turn | None]:
    """받기 앞에 끝을 묻는다 — ``ledger_cli.ask`` 에 사람에게 댈 이 원장의 이름과, ``times`` 묶음이 보낼 요청 수(``mes_ledger.reads``)를 준다."""
    what = f"운영 MES 원장 {args.ledger}" + ("(열쇠마다 본 읽기를 더 보내 요청은 이보다 많다)" if spec.get("keys") else "")
    return ledger_cli.ask(ledger_path(), request_limit.MES, what, args.ledger, mes_ledger.reads(spec, times), spans)


def do_now(args, mes) -> dict:
    """지금 읽기 — snapshot 원장 하나의 지금 모습을 원장에 안 남기고 낸다(``--keep`` 이면 오늘의 날로 원장에도 바꿔 끼운다). ``--where 열=값``
    은 받은 줄을 이 PC 에서 거른다(서버 조건이 아니다 — 받는 양은 같다)."""
    spec, today = spec_of(args.ledger), ledger_cli.today(args)
    if spec["kind"] != "snapshot":
        raise Stop(EXIT_ARGS, "args", f"원장 {args.ledger} 은 날마다 쌓는 원장이라 지금 읽기가 없다 — 기간 합계 · 평균이면 period {args.ledger} --from … --to …,"
                                      f" 날마다 흐름이면 fetch {args.ledger} --from … 로 받는다")
    pick = f"query \"SELECT … FROM {args.ledger} WHERE _day = '{today}'\" 로 고른다"
    more = ("남은 줄은 file 에 다 있다" if args.out else f"남은 줄은 원장에 남겼다 — {pick}" if args.keep
            else f"남은 줄 — now 를 다시 부르면 서버를 처음부터 다시 읽는다. 전부는 --out <파일.json|파일.md> 를 더해 한 번 부르고, 골라 볼 일이면 --keep 을 더해 남긴 뒤 {pick}")
    return _once(args, mes, spec, today, today, more, args.keep)


def do_period(args, mes) -> dict:
    """한 판 조회 — 사람이 같은 화면에서 조건을 바꿔 조회 단추를 누르는 차례를 dated 원장 하나의 ``--from`` ~ ``--to`` 기간에 대해 돌리고,
    원장에 안 남기고 낸다. 서버가 기간을 묶어 내는 원장(설비마다 기간의 합 · 다시 셈한 가동률)은 날마다 줄이 아니라 기간의 한 줄이 온다.
    조건 묶음 하나가 화면 조회 한 번이라, 한 판은 묶음 수만큼 요청을 보낸다. 한 판 · 10 분의 끝은 fetch 와 같다(날 수는 그 원장의 날로 센다)."""
    spec = spec_of(args.ledger)
    if spec["kind"] != "dated":
        raise Stop(EXIT_ARGS, "args", f"원장 {args.ledger} 은 날이 없는 원장이라 기간이 없다 — now {args.ledger} 로 지금 모습을 읽는다")
    first, last = ledger_cli.period_args(args)
    return _once(args, mes, spec, first, last, ledger_cli.period_more(args.out), False)


def _once(args, mes, spec: dict, first: str, last: str, more: str, keep: bool) -> dict:
    """한 번 읽기의 몸(now · period) — 끝을 묻고(``_ask``) ``first`` ~ ``last`` 를 한 판으로 읽어 줄을 낸다(``ledger_cli.once_answer``). 기간
    밖 · 날로 안 읽힌 줄도 싣는다 — 서버가 기간을 묶어 낸 줄에는 날이 없다. ``keep`` 이면 ``first`` 의 날로 원장에 바꿔 끼운다(now --keep)."""
    if args.out:
        ep_command.refuse_table_kind(args.out)   # 읽기를 다 보낸 뒤에 거절하지 않게 — 보내기 전에 가린다
    wanted = ledger_cli.pairs(args.where)   # 꼴 틀린 --where 는 읽기를 보내기 전에
    held, turn = _ask(args, spec, 1, [(first, last)])
    if held:
        return held
    start = time.time()
    with turn:
        got = mes_ledger.pull(_reader(mes, spec, turn), spec, first, last)
    if keep:
        with Ledger(ledger_path(), args.ledger) as db:
            db.put(args.ledger, first, got["columns"], got["types"], got["rows"])
    every = got["rows"] + got["stray"]
    rows = _where({**got, "rows": every}, wanted, args.ledger)
    head = {"ledger": args.ledger, "menu": spec["menu"], **({"from": first, "to": last} if first != last else {}),
            "at": time.strftime("%Y-%m-%d %H:%M"), "seconds": round(time.time() - start, 1), "calls": turn.sent,
            **({"kept": str(ledger_path())} if keep else {})}
    if every and not rows:   # 서버를 다시 읽지 않고 고르게, 받은 줄과 물은 열의 값을 낸다
        rows = every
        head["matched"] = 0
        head["values"] = {k: sorted({str(r.get(k)) for r in every})[:args.most] for k in wanted}
        head["next"] = (f"--where 와 글자가 그대로 같은 줄이 없어 받은 {len(every)} 줄을 거르지 않고 낸다 — 자료가 없다는 뜻이 아니고, 이 줄들이 물은 "
                        f"것도 아니다. values(그 열에 든 값 — 많으면 앞 {args.most} 개)에서 사람이 말한 것을 찾아 그 줄만 답에 쓴다"
                        + (" · --out 파일도 거르지 않은 줄이다" if args.out else ""))
    return ledger_cli.once_answer(args, head, got["columns"], rows, more)


def _where(got: dict, wanted: dict, ledger: str) -> list:
    """받은 줄(``mes_ledger.pull`` 의 답) 가운데 ``--where`` 의 열=값에 다 맞는 줄. 원장에 없는 열이면 Stop(인자)."""
    unknown = [k for k in wanted if k not in got["columns"]]
    if unknown:
        raise Stop(EXIT_ARGS, "args", f"--where 의 열 {', '.join(unknown)} 이 원장 {ledger} 에 없다 — 열: {', '.join(got['columns'])}")
    return [r for r in got["rows"] if all(str(r.get(k)) == v for k, v in wanted.items())]


# ── 고르기 · 보기 — 서버에 안 간다 ──────────────────────────────────────
def book() -> ledger_cli.Book:
    return ledger_cli.Book(ledger_path(), specs(), "mes.py", SHOWS)


READING = ledger_cli.Book.hands(book, CATALOG, "MES 원장 목록", HERE)


def do_export(args) -> dict:
    """원장 하나를 폴더에 내보낸다(``mes_carry.export``) — 프로젝트 저장소에 커밋할 영속 사본. 서버에 안 간다."""
    spec_of(args.ledger)
    folder = pathlib.Path(args.folder)
    done = mes_carry.export(ledger_path(), args.ledger, folder)
    out = {"ledger": args.ledger, "folder": str(folder), "days": len(done), "rows": sum(done.values())}
    if not done:
        out["next"] = f"이 PC 원장에 원장 {args.ledger} 의 받은 날이 없어 아무것도 안 썼다 — fetch {args.ledger} 로 받은 뒤 다시 낸다"
        return out
    out["next"] = (f"이 폴더를 프로젝트 저장소에 커밋한다(회사 데이터 — 사내 저장소만) — 원장이 없는 PC 는 import {args.ledger} --from {folder} 로 되돌린다")
    return out


def do_import(args) -> dict:
    """내보낸 폴더의 원장 하나를 원장에 되돌린다(``mes_carry.restore``). 서버에 안 간다."""
    spec_of(args.ledger)
    done, newer = mes_carry.restore(ledger_path(), args.ledger, pathlib.Path(args.src))
    out = {"ledger": args.ledger, "file": str(ledger_path()), "days": len(done), "rows": sum(done.values()), "kept_newer": newer,
           "next": f"status {args.ledger} 로 받은 날을 본다"}
    if newer:
        out["next"] += " — kept_newer 의 날은 원장 쪽이 더 새것이라 그대로 뒀다"
    return out


def do_ledgers(args) -> dict:
    """원장 정의 — 이름 · 화면 · 갈래 · 동작 · ``period`` 가 조건 묶음마다 보낼 읽기 수. 낱말(``find``)을 주면 그 낱말이 이름 · 메뉴 · 화면
    번호에 든 원장만(``ledger_cli.matching``), 하나도 안 걸리면 전부. 서버에 안 간다."""
    got = specs()
    found = ledger_cli.matching(got, args.find) if getattr(args, "find", None) else list(got)
    names = found or list(got)
    out = {"ledgers": {k: {"menu": got[k]["menu"], "screen": got[k]["screen"], "kind": got[k]["kind"],
                           "service": f"{got[k]['service']}&{got[k]['action']}",
                           **({"period_reads": mes_ledger.reads(got[k], 1)} if got[k]["kind"] == "dated" else {})} for k in names},
           "next": "snapshot 원장은 now <원장>(지금 읽기) · fetch <원장>(오늘의 모습을 쌓기), dated 원장은 period <원장> --from "
                   "YYYYMMDD --to YYYYMMDD(기간 한 판) 또는 fetch(날마다 쌓기) — period_reads 는 한 판이 보낼 서버 요청 수"}
    if not found:
        out["next"] = (f"「{args.find}」 글자가 든 원장이 없어 전부를 낸다 — menu(메뉴 이름)를 읽고 뜻이 맞는 원장을 고른다. 맞는 것이 없으면 "
                       "원장 없는 화면을 menu <더 짧은 낱말> 로 찾는다. " + out["next"])
    return out


def forms(refresh: bool) -> form_cache.FormCache:
    """화면 파일 곁간 — ``tree`` 와 ``screen`` 이 같은 자리에서 읽는다(``--refresh`` 면 다시 받는다)."""
    return form_cache.FormCache(day_ledger.home() / FORMS_DIR, refresh)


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

