"""날 원장 손 둘이 함께 쓰는 명령 몫 — 품질관리(``qm.py``)와 MES(``mes.py``)가 같은 원장 꼴(``day_ledger``)을
같은 명령으로 고르고 보며, 받기 명령의 같은 몫(기간 인자 · 끝 묻기 · 묶음 받기 · 한 판 조회의 답 · 표본 · 다음 말)과 「이름=값」 인자 풀기도 같은 손으로 한다. 망에 닿지 않는다.

부르는 꼴::

    book = Book(path, specs, "qm.py", "원장 이름과 메뉴", view=("lot_trace", rebuild_trace, stale, ledgers))   # 원장 파일 · 원장 정의 · 손 이름 · ledgers 가 내는 것 · (공정 추적 뷰 — 없으면 None)
    book.query(sql, out=None, start=0, most=50, today="20261210")   # SELECT 하나 + missing · filling
    book.status(ledger=None, traces=None)                            # 받아 둔 원장 · 날 · 줄 수(원장을 주면 열 · 원장 목록의 그 조각까지)
    book.catalog(out, catalog_file, title, here, traces)             # 원장 목록 한 장(traces — 원장 → 공정 추적 갈래)
    ep_command.table_file("x.md", columns, rows, title)              # 표 전부를 .json · .md 로(ep-login 이 내준다)
    first, last = period_args(args)                                  # --from · --to
    held, turn = ask(path, limit, what, ledger, reads, spans)            # 보내기 전에 끝을 묻는다 — held 면 그것이 답이고, 아니면 with turn 안에서 보낸다
    kept(path, args, work)                                           # 받기가 도중에 멈추면 받은 날과 이어 받는 길을 까닭에 단다 — 명령의 끝에서 한 번
    once_answer(args, head, columns, rows, more)                     # 원장에 안 남기는 조회(period · now)의 답
    sample(fetch, name, kind, today) · fetched_next(…)               # 표본 받기 · 받은 뒤의 다음 말
    pairs(args.param, "--param")                                     # 「이름=값」 인자 → dict

원장 하나는 표 하나이고 첫 열이 ``_day`` 다. 날 원장의 받기(어느 날을 받나)는 손마다 다르고(품질관리는 기간의 날 · MES 는 받은 날의 모습),
고르기 · 보기는 같다 — 그 같은 몫과 받기의 같은 몫이 여기 있다.
"""

from __future__ import annotations

import argparse
import datetime
import difflib
import pathlib
import re
import time

import day_ledger
import ledger_catalog
from ep_command import EXIT_ARGS, EXIT_TOOL, Stop
from ep_command import doc_target, write_doc   # 스킬의 글 한 장의 자리 · 쓰기 — catalog 가 부른다
import ep_command
import ep_session
import ledger_core
import request_limit

MOST_ROWS = 50                                              # 답에 싣는 줄 수 — --most 의 기본 · mes call 의 표마다 줄 수
NEAR = 3                                                    # 없는 원장 이름의 거절에 대는 가까운 원장 수


class Book:
    """원장 파일 하나와 그 원장 정의 — 고르기 · 보기 명령의 몸. ``hand`` 는 「다음」 말에 쓰는 손 이름(``qm.py`` · ``mes.py``), ``shows`` 는
    그 손의 ``ledgers`` 가 내는 것(없는 원장 이름의 다음 말 — ``spec_of``), ``view`` 는 (뷰 이름, 뷰를 다시 짓는 함수(db), 뷰가 낡았나(path),
    뷰가 잇는 원장 목록) 이다 — 없으면 뷰를 안 다룬다."""

    def __init__(self, path: pathlib.Path, specs: dict, hand: str, shows: str, view=None):
        self.path, self.specs, self.hand, self.shows, self.view = pathlib.Path(path), specs, hand, shows, view

    @staticmethod
    def hands(book, catalog_file: pathlib.Path, title: str, here: pathlib.Path, traces=dict) -> dict:
        """고르기 · 보기 명령 셋(query · status · catalog)의 손 — 명령 이름 → 손(args). ``book()`` 은 부를 때마다 원장 몸을 짓는다(환경값 ·
        원장 정의를 그때 읽는다). ``traces()`` 는 원장 목록에 싣는 공정 추적 갈래다. 서버에 안 간다."""
        return {"query": lambda args: book().query(args.sql, args.out, args.start, args.most, today(args)),
                "status": lambda args: book().status(args.ledger, traces()),
                "catalog": lambda args: book().catalog(args.out, catalog_file, title, here, traces())}

    def need(self) -> pathlib.Path:
        if not self.path.is_file():
            raise Stop(EXIT_ARGS, "args", f"원장이 아직 없다({self.path}). 다음: {self.hand} fetch <원장> … 로 먼저 받는다")
        return self.path

    def query(self, sql: str, out: str | None, start: int, most: int, today: str) -> dict:
        """원장에 SELECT 하나 — 읽기 전용 연결이라 원장을 못 바꾼다. 짚은 원장의 그 기간에 안 받은 날이 있으면 ``missing`` 에, 받았지만 줄이
        아직 붙는 날(원장 정의의 ``again`` 안)이 있으면 ``filling`` 에 싣는다 — 둘 다 그 날의 셈이 덜 찼다는 뜻이다(``gaps``).
        기간의 처음을 안 막은 SQL 이면 답이 센 날을 ``covers`` 에, 물은 날의 모습이 없는 snapshot 원장이 있으면 받아 둔 날을 ``held`` 에 싣는다."""
        path = self.need()
        traced = self.view and re.search(rf"\b{self.view[0]}\b", sql, re.IGNORECASE)   # SQLite 는 이름의 대소문자를 안 가린다
        if traced and self.view[2](path):
            with day_ledger.Ledger(path, self.view[0]) as db:   # 앞 판이 지은 뷰는 열이 모자란다 — 고르기 전에 받은 원장으로 다시 짓는다
                self.view[1](db)
        try:
            columns, rows = day_ledger.query(path, sql)
        except day_ledger.sqlite3.Error as exc:
            if getattr(exc, "sqlite_errorname", "") in ("SQLITE_BUSY", "SQLITE_LOCKED"):   # 남이 원장을 쓰는 중 — SQL 은 맞을 수 있다
                raise Stop(EXIT_TOOL, "tool", f"원장을 다른 손(받기 등)이 쓰는 중이라 못 읽었다 — {exc}. 다음: 그 일이 끝난 뒤 같은 SQL 을 "
                                              "그대로 다시 보낸다 — SQL 을 고치지 않는다") from exc
            with day_ledger.read_only(path) as ro:
                blank = day_ledger.unseen(ro, sql) if "no such column" in str(exc) else []
            why = f" — 원장 {' · '.join(blank)} 은 받은 날이 다 0 줄이라 열을 아직 모른다(그 날들의 답은 0 줄이다)" if blank else ""
            raise Stop(EXIT_ARGS, "args", f"원장이 SQL 을 거절했다 — {exc}{why}. status 로 원장 · 열 이름을 본다") from exc
        columns = ep_command.unique_columns(columns)
        answer = {"count": len(rows), "columns": columns}
        seen = (" ".join(self.view[3]) + " " if traced else "") + sql   # 뷰가 이은 원장도 짚은 것으로 센다 — SQL 앞에 둬 WHERE 의 짜임을 안 흐린다
        missing, filling = self.gaps(path, seen, today)
        if covers := self.covers(path, seen, today):
            answer["covers"] = covers
            add_next(answer, ledger_core.COVERS_NOTE)
        if missing:
            answer["missing"] = {k: spans(v) for k, v in missing.items()}
            add_next(answer, "missing 의 날은 원장에 안 받아 답에서 빠졌다 — 사용자에게 그 날이 빠진 답이라고 말하거나, 묻고 받은 뒤"
                             f"({' · '.join(f'fetch {k}' for k in missing)}) 다시 고른다")
        if filling:
            answer["filling"] = {k: spans(v) for k, v in filling.items()}
            add_next(answer, "filling 의 날은 받은 뒤에 붙은 줄을 아직 안 받아 줄이 늘 수 있다 — 그 날을 낀 합 · 비율 · 추세는 덜 찬 숫자라고 사람에게"
                             f" 함께 말하고, 끝난 기간과 견줄 때는 그 날을 빼거나 같은 길이로 맞춘다. 다시 받으면 채워진다({' · '.join(f'fetch {k}' for k in filling)})")
        if held := self.unheld(path, seen, today):
            answer["held"] = held
            add_next(answer, "held 의 원장은 물은 날의 모습을 안 받았다 — 그 날 자료가 없다는 뜻이 아니다. held 가 받아 둔 날이다. 지금 값은 "
                             f"{' · '.join(f'now {k}' for k in held)} 로 읽고, 지난 날의 모습은 받아 둔 날로만 답한다")
        elif not missing and len(rows) < 2 and not any(v for row in rows for v in row):   # 0 줄이거나, 빈 합 · 0 건 한 줄
            add_next(answer, "0 · 빈 답은 조건에 맞는 줄이 없어서일 수 있다 — 값이 조건의 글자와 다르게 적히면 안 걸린다. 없다고 답하기 전에 SELECT DISTINCT <그 열> 로 "
                             "실제 값을 보고 그 값으로 다시 고른다")
        if out:
            answer["file"] = ep_command.table_file(out, columns, rows, sql)
        return ep_command.fit_rows(answer, "rows", [dict(zip(columns, r)) for r in rows], start, most,
                                   lambda n: ledger_core.partial(len(rows), n, f"{'전부는 file 의 표에 있다' if out else '전부는 --out <파일.json|파일.md>'}"
                                                                               f" · 이어 보기는 --start {n}"), ep_command.OUT_BYTES)

    def covers(self, path: pathlib.Path, sql: str, today: str) -> dict[str, str]:
        """SQL 이 기간의 처음을 안 막았을 때 짚은 원장마다 답이 센 날의 처음 ~ 끝 — 막았으면 빈 것이다(안 막은 끝은 오늘까지 ``missing`` 이
        든다). 하루 모습 한 벌인 원장은 안 싣는다. 날은 쉬는 날이 있어 0 줄인 날 · 답에 없는 날은 빠진 것으로 안 댄다."""
        if ledger_core.asked_period(sql, day_ledger.DAY)[0] is not None:
            return {}
        held = ledger_core.coverage(path, sql, day_ledger.DAY, until=today)
        return {k: f"{kept[0]}~{kept[-1]}" for k, (_, kept) in held.items() if kept and self.specs.get(k, {}).get("kind") != "snapshot"}

    def gaps(self, path: pathlib.Path, sql: str, today: str) -> tuple[dict, dict]:
        """SQL 이 짚은 원장의 (안 받은 날, 덜 찬 날) — 원장 → 날 목록(``day_ledger.marks``). 그 날 하루의 모습 한 벌을 드는 원장(``kind =
        "snapshot"``)은 날이 비어도 빠진 날이 아니라 그 날 안 받았을 뿐이라 안 받은 날로 안 센다."""
        missing, filling = day_ledger.marks(path, sql, {k: s.get("again", 0) for k, s in self.specs.items()}, today)
        return {k: v for k, v in missing.items() if self.specs.get(k, {}).get("kind") != "snapshot"}, filling

    def unheld(self, path: pathlib.Path, sql: str, today: str) -> dict[str, list[str]]:
        """SQL 이 물은 날들 가운데 하루의 모습도 안 받은 snapshot 원장 → 받아 둔 날의 토막 — 그 답의 0 줄 · 빈 합은 자료가 없는 것이 아니다."""
        asked = ledger_core.coverage(path, sql, day_ledger.DAY, until=today)
        return {k: spans(ledger_core.coverage(path, k, day_ledger.DAY)[k][1]) for k, (gone, kept) in asked.items()
                if gone and not kept and self.specs.get(k, {}).get("kind") == "snapshot"}

    def status(self, ledger: str | None, traces: dict | None = None) -> dict:
        """받아 둔 원장 — 원장마다 받은 날의 토막 · 줄 수, 원장을 주면 그 열과 ``catalog``(원장 목록의 그 원장 조각 — 한 줄의 키 · 「SQL 전에」 ·
        열마다 꼴 · 잇는 열, ``ledger_catalog.card``)까지. 서버에 안 간다. 원장 정의에 없는 이름(뷰 이름 말고)은 Stop(인자) — 「아직 안
        받았다」와 같은 답으로 두면 이름을 틀린 것을 모른다."""
        if ledger and not (self.view and ledger == self.view[0]):
            spec_of(self.specs, ledger, self.shows)
        if not self.path.is_file():
            return {"file": str(self.path), "ledgers": {}, "next": f"아직 받은 원장이 없다 — {self.hand} fetch <원장> … 로 받는다"}
        with day_ledger.read_only(self.path) as ro:
            got: dict[str, dict] = {}
            for r in day_ledger.days(ro, ledger):
                g = got.setdefault(r["ledger"], {"days": [], "rows": 0})
                g["days"].append(r["day"])
                g["rows"] += r["rows"]
            answer = {"file": str(self.path), "ledgers": {k: {"days": spans(v["days"]), "rows": v["rows"]} for k, v in got.items()}}
            if ledger:
                answer["columns"] = day_ledger.columns(ro, ledger)
                if ledger in self.specs:
                    answer["catalog"] = ledger_catalog.card(ro, self.specs, traces or {}, ledger)
                elif traces:   # 공정 추적 뷰
                    answer["catalog"] = ledger_catalog.trace_lines(traces)
        return answer

    def catalog(self, out: str | None, catalog_file: pathlib.Path, title: str, here: pathlib.Path, traces: dict | None = None) -> dict:
        """원장 목록 한 장 — 받아 둔 원장에서 원장마다 한 줄의 키 · 열 · 빈 칸과 잇는 열을 지어 ``out`` (없으면 스킬의 원장 목록 — ``doc_target``)에 쓴다.
        스킬의 원장 목록은 한 PC 가 재어 다른 PC 에 뿌리는 글이라 그 글이 잰 원장을 이 PC 가 안 받았으면 그 마디를 잇는다(``kept``)."""
        path = self.need()
        target = doc_target(here, out, catalog_file, "원장 목록", "catalog")
        got = ledger_catalog.profiles(path, self.specs)
        before = ledger_catalog.measured(target.read_text(encoding="utf-8")) if not out and target.is_file() else {}
        kept = {n: b for n, b in before.items() if got.get(n, True) is None}
        text = ledger_catalog.render(got, self.specs, traces or {}, title, f"{self.hand} catalog", kept)
        write_doc(target, text)
        nxt = "고친 원장 목록을 커밋한다 — 다른 PC 의 모델이 SQL 을 짜기 전에 읽는다" if not out else "SQL 을 짜기 전에 그 파일의 「한 줄」 · 「잇는 열」을 읽는다"
        return {"file": str(target), "bytes": len(text.encode("utf-8")), "next": nxt,
                **({"kept": sorted(kept), "kept_next": f"이 PC 가 안 받아 앞 판의 마디를 이었다 — {self.hand} sample <원장> 로 받은 뒤 다시 지으면 새로 잰다"} if kept else {})}


def spec_of(specs: dict, name: str, shows: str) -> dict:
    """원장 정의 하나 — 없는 이름이면 Stop(인자). ``shows`` 는 그 손의 ``ledgers`` 가 내는 것이다(다음 말). 낱말이 이름 · 메뉴 · 화면에 든
    원장(``matching``), 없으면 이름이 비슷한 원장을 ``NEAR`` 개까지 함께 댄다."""
    if name not in specs:
        close = (matching(specs, name) or difflib.get_close_matches(name, specs, NEAR))[:NEAR]
        raise Stop(EXIT_ARGS, "args", f"원장 {name} 이 없다 — ledgers 가 {shows}를 낸다" + (f". 가까운 원장: {' · '.join(close)}" if close else ""))
    return specs[name]


def matching(specs: dict, word: str) -> list[str]:
    """낱말이 이름 · 메뉴 · 화면 번호(MES 정의에만 있다)에 든 원장 — 빈칸 · 대소문자를 안 가린다(``ep_session.squash``)."""
    w = ep_session.squash(word)
    return [n for n, s in specs.items() if any(w in ep_session.squash(f) for f in (n, s.get("menu"), s.get("screen")))]


def day_arg(text: str | None, flag: str) -> str | None:
    """``--from`` · ``--to`` 의 날 → ``YYYYMMDD`` — 안 줬으면(None) None, 꼴이 아니면 Stop(인자)."""
    if text is None:
        return None
    try:
        return day_ledger.parse_day(text).strftime(day_ledger.DAY_FORMAT)
    except ValueError as exc:
        raise Stop(EXIT_ARGS, "args", f"{flag} 는 YYYYMMDD 나 YYYY-MM-DD 다: {text!r}") from exc


def period_args(args) -> tuple[str | None, str | None]:
    """``--from`` · ``--to`` → (처음, 끝) — ``--to`` 가 없으면 ``--from`` 하루, 둘 다 없으면 (None, None). 처음이 끝 뒤면 Stop(인자)."""
    first, last = day_arg(args.start, "--from"), day_arg(args.end or args.start, "--to")
    if first and first > last:
        raise Stop(EXIT_ARGS, "args", f"--from {first} 가 --to {last} 뒤다")
    return first, last


def ask(path: pathlib.Path, limit: request_limit.Limit, what: str, ledger: str, reads: int, spans: list[tuple[str, str]]) -> tuple[dict | None, request_limit.Turn | None]:
    """받기 앞에 끝을 묻는다(``request_limit.Turn``) — 넘으면 (보내지 않고 낼 답, None), 보낼 일이면 (None, 그 판)."""
    try:
        return None, request_limit.Turn(path, limit, what, ledger, reads, spans)
    except request_limit.Held as held:
        return {"ledger": ledger, "reads": reads, "days": request_limit.covered(spans), "held": True, "next": str(held)}, None


def kept(path: pathlib.Path, args, work):
    """``work()`` 의 답 — 도중에 멈추면 그 까닭(어느 예외든 그대로 올린다)에 이 부름이 ``args.ledger`` 에 받아 둔 날과 이어 받는 부름을 덧붙인다. 받은
    날은 원장이 적은 받은 때로 센다 — 세션이 끊겨 두 번 돈 받기는 앞 판이 받은 날까지 든다. 하나도 못 받았으면 까닭만 올린다.
    이어 받는 부름은 ``--from`` 을 받은 날 다음으로 댄다 — 같은 부름은 다시 받을 날(원장 정의의 ``again``)을 처음부터 다시 보낸다."""
    since = time.time()
    try:
        return work()
    except Exception as exc:
        stopped = ep_command.no_session(exc.got) if isinstance(exc, ep_session.NoSession) else exc   # 못 선 세션의 말은 그 손이 짓는다 — 지은 말에 덧붙인다
        if got := _received(path, getattr(args, "ledger", None), since):
            onward = day_ledger._shift(got[-1], 1)
            left = getattr(args, "start", None) and onward <= min(period_args(args)[1], today(args))
            stopped.args = (f"{str(stopped).rstrip('. ')} — 이번에 받은 날({' · '.join(spans(got))})은 원장에 남았다"
                            + (f". 남은 날을 이어 받는 부름은 --from {onward} --to {period_args(args)[1]} 이다" if left else ""),)
        if stopped is exc:
            raise
        raise stopped from exc


def _received(path: pathlib.Path, ledger: str | None, since: float) -> list[str]:
    """``since`` 뒤에 그 원장에 받아 둔 날 — 원장이 없거나 못 읽으면 빈 목록이다(멈춘 까닭을 다른 오류로 덮지 않는다)."""
    if not ledger or not path.is_file():
        return []
    try:
        with day_ledger.read_only(path) as ro:
            return [r["day"] for r in day_ledger.days(ro, ledger) if r["fetched_at"] >= since]
    except (day_ledger.sqlite3.Error, day_ledger.BadLedger):
        return []


def once_answer(args, head: dict, columns: list, rows: list, more: str) -> dict:
    """원장에 안 남기는 조회의 답 — ``head`` 에 줄 수 · 열 · 줄(``--most`` 까지)을 싣고 ``--out`` 이면 줄 전부를 파일로. 날 열(``_day``)은 뺀다."""
    out = {**head, "count": len(rows), "columns": columns}
    if args.out:
        out["file"] = ep_command.table_file(args.out, columns, [[r.get(c) for c in columns] for r in rows], f"{args.command} {args.ledger}")
    return ep_command.fit_rows(out, "rows", [{k: v for k, v in r.items() if k != "_day"} for r in rows], 0, args.most, lambda n: more, ep_command.OUT_BYTES)


def period_more(out: str | None) -> str:
    """기간 한 판 조회에서 답에 못 실은 줄을 받는 길."""
    return "남은 줄은 file 에 다 있다" if out else "남은 줄 — 다시 부르면 서버를 다시 읽는다. 전부는 같은 부름에 --out <파일.json|파일.md> 를 더한다"


def today(args) -> str:
    """오늘 ``YYYYMMDD`` — 인자의 ``today``(검사가 Namespace 로 세운다)가 이긴다."""
    return getattr(args, "today", None) or datetime.date.today().strftime(day_ledger.DAY_FORMAT)


SAMPLE_REACH = (1, 7, 31)   # 표본 받기가 어제부터 거슬러 넓히는 날 수 — 줄이 나오는 첫 판에서 멈춘다


def sample(fetch, name: str, kind: str, today: str) -> dict:
    """원장 하나의 표본 — 원장 목록(``catalog``)이 열 · 키를 잴 만큼만 받는다. snapshot 은 오늘의 모습 한 벌, dated 는 어제부터 거슬러
    ``SAMPLE_REACH`` 날씩 넓혀 줄이 나오는 첫 판에서 멈춘다. ``fetch(first, last)`` 는 그 손의 받기(``None`` 이면 오늘의 모습)이고 받은
    답(``rows`` 를 든다)을 낸다 — 다 0 줄이면 그 판을 그대로 내고 다음 말이 그렇게 말한다."""
    if kind == "snapshot":
        return {**fetch(None, None), "sample": "오늘의 모습"}
    last = day_ledger._shift(today, -1)
    for reach in SAMPLE_REACH:
        got = fetch(day_ledger._shift(last, 1 - reach), last)
        if got.get("held") or got.get("rows"):
            return {**got, "sample": f"{reach} 날"}
    return {**got, "sample": f"{SAMPLE_REACH[-1]} 날", "next": f"원장 {name} 은 어제까지 {SAMPLE_REACH[-1]} 날에 줄이 없다 — 원장 정의의 조건을"
                                                             f" 화면 파일과 견주거나, 줄이 있던 날을 fetch --from 으로 준다"}


def fetched_next(ledger: str, plan: list, done: list, first: str, last: str, more: str = "") -> str:
    """받기 한 판 뒤의 다음 말 — 받을 날이 없었으면 다 받아 두었다, 있었으면 그 기간을 고르는 query(``more`` 를 잇는다). 받은 묶음에 날 밖
    줄(stray)이 있으면 그 뜻을 덧붙인다."""
    nxt = (f"query \"SELECT … FROM {ledger} WHERE _day BETWEEN '{first}' AND '{last}'\" 로 고른다{more}" if plan
           else "그 기간은 다 받아 두었다 — query 로 고른다")
    return nxt + (" · stray 는 날 열이 기간 밖이거나 비어 원장에 안 넣은 줄이다" if any(r["stray"] for r in done) else "")


def pairs(items, what: str = "--where") -> dict:
    """「이름=값」 인자들 → dict — 꼴이 아니면 Stop(인자)."""
    out = {}
    for item in items or []:
        name, eq, value = item.partition("=")
        if not eq or not name:
            raise Stop(EXIT_ARGS, "args", f"{what} 는 이름=값 꼴이다: {item!r}")
        out[name] = value
    return out


def add_next(out: dict, line: str) -> None:
    out["next"] = f"{out['next']} · {line}" if out.get("next") else line


def spans(days: list[str]) -> list[str]:
    """날 목록 → 「처음~끝」 이어진 토막들 — 답을 짧게."""
    return [a if a == b else f"{a}~{b}" for a, b in day_ledger.runs(days, 10 ** 6)]


def add_period(sub, limit: request_limit.Limit, more: str = "") -> argparse.ArgumentParser:
    """한 판 조회(period)를 해석기에 단다 — 두 손이 같은 인자를 쓴다(손만의 인자는 부르는 쪽이 낸 해석기에 더한다)."""
    p = sub.add_parser("period", help="한 판 조회 — 원장 하나의 기간을 조건 묶음마다 읽고 원장에 안 남긴다."
                                      f" 기간 합계 · 평균을 묻는 물음에 쓴다{more}")
    p.add_argument("ledger")
    p.add_argument("--from", dest="start", required=True, metavar="YYYYMMDD")
    p.add_argument("--to", dest="end", metavar="YYYYMMDD", help=f"없으면 --from 하루. {limit.days} 날까지 — 넘으면 안 보낸다")
    p.add_argument("--out", metavar="파일.json|파일.md", help="줄 전부를 파일로")
    p.add_argument("--most", type=int, default=MOST_ROWS, help="답에 싣는 줄 수")
    return p


def add_reading(sub, hand: str) -> None:
    """고르기 · 보기 명령 셋(query · status · catalog)과 표본 받기(sample)를 해석기에 단다 — 두 손이 같은 인자를 쓴다. sample 의 몸은 손마다 다르다."""
    p = sub.add_parser("query", help="원장에 SELECT 하나 — 서버에 안 간다. 표는 원장 이름이고 _day(YYYYMMDD) 열이 날이다")
    p.add_argument("sql")
    p.add_argument("--out", metavar="파일.json|파일.md", help="결과 전부를 파일로")
    p.add_argument("--start", type=int, default=0, help=argparse.SUPPRESS)
    p.add_argument("--most", type=int, default=MOST_ROWS, help="답에 싣는 줄 수")
    p = sub.add_parser("sample", help="원장 하나의 표본 — catalog 가 열 · 키를 잴 만큼만 받는다(snapshot 은 오늘, dated 는 어제부터 줄이 나올 때까지 1 · 7 · 31 날)")
    p.add_argument("ledger")
    p = sub.add_parser("status", help="받아 둔 원장 · 날 — 원장을 주면 그 열까지. 서버에 안 간다")
    p.add_argument("ledger", nargs="?")
    p = sub.add_parser("catalog", help=f"받아 둔 원장에서 원장 목록(한 줄의 키 · 열 · 잇는 열)을 짓는다 — 서버에 안 간다({hand})")
    p.add_argument("--out", metavar="파일.md", help="스킬의 원장 목록 대신 이 파일에")

