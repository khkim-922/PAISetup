"""운영 서버로 보내는 읽기의 끝 — 읽기 한 판(``Turn``)이 보내기 전에 끝을 묻고, 보낸 요청을 세고, 끝나면 창 기록을 실제 수로 고친다. 품질관리와
MES(형제 스킬 refractory-mes-data)가 같은 몸을 쓰고, 끝의 값은 서버마다 한 벌(``QM`` · ``MES``)이다. 망에 닿지 않는다.

부르는 꼴::

    turn = Turn(path, QM, "품질관리 원장 소성", "firing", 3, [("20261201", "20261203")])   # 끝을 넘으면 Held — 아무것도 안 보냈다
    with turn:                                       # 나가면 창 기록을 실제로 보낸 요청 · 받은 날로 고친다
        source.fetch(spec, first, last, turn)        # 망에 닿는 조각이 요청마다 보내기 직전에 turn.count() 를 부른다
        turn.each(plan, one)                         # 여러 묶음이면 — 요청이 나간 묶음의 날만 창 기록에 남는다
    with direct(path, MES, service, params) as turn: …   # 원장 없는 읽기 하나 — 날은 조건에서 읽는다(asked)

사람이 화면에서 하듯 조건을 바꿔 가며 하나씩 묻는 조회는 그대로 지나고, 사람이 화면에서 못 하는 연속 조회만 막는다 — 운영 서버는 공장 사람들이
함께 쓴다. 넘는 길은 없다. 한 원장을 잇달아 나눠 받는 길은 창의 날 끝이, 서버에 몰아 보내는 길은 창의 요청 끝이 막는다. 쓰기는 안 센다.
창 기록(``_sends``)은 원장 파일이 든다 — 원장 파일 하나가 운영 서버 하나다.
"""

from __future__ import annotations

import json
import math
import pathlib
import re
import time
from datetime import date, timedelta
from typing import NamedTuple

from day_ledger import DAY_FORMAT, day_range   # day_ledger 가 형제 스킬 ep-login 의 자리를 sys.path 에 넣는다
import ep_session
import ledger_core
from ep_command import EXIT_TOOL, Stop


class Limit(NamedTuple):
    """운영 서버 하나의 끝 — 서버마다 다른 값만 든다."""
    server: str               # 사람에게 댈 서버 이름
    days: int                 # 한 판이 받는 날 수의 끝
    window: int               # 창 — 거슬러 세는 초
    window_days: int          # 창 안에 한 원장(원장 없는 읽기면 한 서비스)에서 받는 서로 다른 날의 끝


QM = Limit("품질관리", days=92, window=900, window_days=92)     # 석 달치 — 한 판으로 받든 달마다 나눠 받든 같다
MES = Limit("운영 MES", days=31, window=600, window_days=62)   # 한 판은 한 달, 창은 이번 달과 지난달을 견주는 두 달치
MAX_READS = 31            # 한 판이 서버로 보내는 요청 수의 끝
WINDOW_READS = 40         # 창 안에 한 서버로 보내는 요청 수의 끝(원장을 가리지 않는다) — 한 판(MAX_READS)에 기준 · 현황 조회 몇 개가 더 든다
OVERLAP_DAYS = 31         # 안 끝난 조회와 이번 날 수를 더한 끝 — 한 판의 끝과 따로다. 한 판의 끝을 따르면 석 달을 받는 서버에서 끊긴 한 달 조회에 같은 조회가 얹힌다
OVERLAP_WINDOW = 900      # 안 끝난 조회를 세는 초 — 창과 따로다. 셸 시한(10 분)보다 길어야 시한에 죽은 명령을 곧바로 다시 부르는 길이 막힌다
WHOLE = (date.max - date.min).days + 1   # 전체 기간으로 묻는 요청의 날 수(asked)

SENT = "_sends"
SENT_BEFORE = "_requests"   # 칸이 다른 앞 꼴의 창 기록 — 남겨 두면 그 꼴로 적는 판이 칸 수가 안 맞아 멈춘다

GUIDE = ("이 손은 운영 서버에 한 판의 끝을 넘겨 보내지 않고, 나눠 잇달아 받지도 않는다. 다음: 사용자에게 그것을 말하고 무엇을 보려는지 묻는다 — 끝 "
         "안의 기간으로 되면 --from · --to 를 좁혀 다시 부르고, 그보다 긴 기간이 꼭 필요하면 그 화면에서 직접 내려받거나 전산실에 자료를 요청하라고 안내한다")
BEYOND = "받지 않았다 — {what}: 요청 {reads} 번 · {days}로 한 판의 끝(요청 {most_reads} 번 · {most_days} 날)을 넘는다. " + GUIDE
WHOLE_WORDS = "전체 기간(시작일 · 종료일이 비었거나 「처음부터」 · 「끝까지」인 값이다 — 두 칸에 한 판의 끝 안의 날을 넣는다)"
REACHED = "{what} — 요청 {sent} 번을 보내 한 판의 끝(요청 {most} 번)에 이르러 멈췄다{resume}. " + GUIDE
WINDOW_FULL = ("받지 않았다 — 지난 {window} 분에 이 서버로 요청 {spent} 번 · 이 원장에서 {spent_days} 날을 받아, 이번 {reads} 번 · {days} 날을 더하면 "
               "{window} 분의 끝(서버에 요청 {most} 번 · 원장마다 {most_days} 날)을 넘는다. 다음: 사용자에게 그것을 말한다 — 약 {wait} 분 뒤에야 보낼 수 있다. "
               "기다렸다가 스스로 이어 받지 않는다(사용자가 그때 다시 시키면 받는다)")
STILL = ("받지 않았다 — {what}: 앞서 보낸 이 원장의 조회 {running} 날이 답을 못 받고 끊겼거나 아직 돌고 있다. 끊겨도 서버는 그 조회를 끝까지 셈해, 이번 {days} 날을 "
         "얹으면 짐이 겹친다. 다음: 사용자에게 그것을 말한다 — 도는 받기가 있으면 그 답을 기다리고, 없으면 약 {wait} 분 뒤에 보낼 수 있다. 기다렸다가 스스로 이어 받지 않는다")


class Held(Stop):
    """읽기가 끝에 걸려 서버에 안 보냈다 — 메시지가 그 까닭과 다음 걸음이다. ``beyond`` 면 창의 끝이 아니라 한 판의 끝이라 기다려도 안 간다."""

    def __init__(self, why: str, *, beyond: bool = False):
        super().__init__(EXIT_TOOL, "tool", why, stepped=True)
        self.beyond = beyond


class _Sends(ledger_core.Writer):
    """원장 파일의 창 기록 표 — 한 줄이 한 판이다: 물은 때 · 원장(서비스) · 요청 수 · 날 수 · 기간. 기간이 NULL 이면 안 끝난 것이다: 도는
    판이거나, 답을 못 받고 끊긴 조회(물은 때가 끊긴 때이고 요청 수는 제 판의 줄이 든다)다."""
    DDL = (f"CREATE TABLE IF NOT EXISTS {SENT} (at REAL, key TEXT, reads INTEGER, days INTEGER, spans TEXT)",
           f"DROP TABLE IF EXISTS {SENT_BEFORE}")


class Turn:
    """읽기 한 판 — 지을 때 끝을 묻고(넘으면 ``Held``) 보낼 요청 ``reads`` 번 · 받을 날을 창 기록에 먼저 남긴다. ``with`` 를 나가면 그 줄을 실제로
    보낸 수로 고친다 — 도중에 멈춘 판이 안 보낸 몫으로 창을 막지 않게, 미리 못 센 요청(열쇠마다 · 다시 보낸 것)까지 들게. 시한을 넘기거나
    사람이 끊어 답을 못 받고 나가면 그 묶음의 날만 안 끝난 줄로 따로 남는다 — 서버는 그 조회를 끝까지 셈한다.
    ``limit`` 은 그 서버의 끝, ``what`` 은 사람에게 댈 이름, ``key`` 는 날을 함께 셀 원장(서비스)이다. ``spans`` 는 받을 기간들이고, 기간을 모르는 읽기만 ``days`` 로 날 수를
    준다. ``resume`` 은 보내다가 한 판의 끝에 이른 말에 덧붙이는 글이다."""

    def __init__(self, path: pathlib.Path, limit: Limit, what: str, key: str, reads: int, spans: list[tuple[str, str]], days: int | None = None,
                 resume: str = ""):
        self.path, self.limit, self.what, self.resume = path, limit, what, resume
        self.spans, self.days = spans, covered(spans) if days is None else days
        self.sent, self.key = 0, key
        self.last = None           # 여러 묶음이면(each) 마지막에 보낸 묶음 — None 이면 판 전체가 한 묶음이다
        self.row = self._claim(key, reads)

    def count(self) -> None:
        """요청 하나를 보내기 직전에 센다 — 한 판의 요청 끝에 이르렀으면 ``Held`` 이고 그 요청은 안 보낸다."""
        if self.sent >= MAX_READS:
            raise Held(REACHED.format(what=self.what, sent=self.sent, most=MAX_READS, resume=self.resume), beyond=True)
        self.sent += 1

    def each(self, plan: list[tuple[str, str]], one) -> list:
        """묶음(``plan``)마다 ``one(처음, 끝)`` 으로 받은 답의 목록 — 창 기록에는 요청이 나간 묶음의 날만 남긴다."""
        done, went = [], []
        for first, last in plan:
            before = self.sent
            try:
                done.append(one(first, last))
            finally:
                self.last = [(first, last)] if self.sent > before else []
                went += self.last
                self.spans, self.days = went, covered(went)
        return done

    def __enter__(self) -> Turn:
        return self

    def __exit__(self, kind, exc, trace) -> None:
        if self.row is None:       # 보낼 것이 없던 판
            return
        days, spans = (self.days, self.spans) if self.sent else (0, [])   # 하나도 안 보냈으면 받은 날도 없다
        cut = 0                    # 답을 못 받은 날 수
        if self.sent and exc and _unanswered(exc):
            cut, spans = (days, []) if self.last is None else (covered(self.last), spans[:len(spans) - len(self.last)])
        with _Sends(self.path) as file, file.db:
            file.db.execute(f"UPDATE {SENT} SET reads = ?, days = ?, spans = ? WHERE rowid = ?", (self.sent, days - cut, json.dumps(spans), self.row))
            if cut:                # 창은 끊긴 때부터 센다 — 답을 창보다 오래 기다린 조회도 있다
                file.db.execute(f"INSERT INTO {SENT} VALUES (?, ?, 0, ?, NULL)", (time.time(), self.key, cut))

    def _claim(self, key: str, reads: int) -> int | None:
        """끝을 묻고 창 기록에 남긴 줄 번호 — 보낼 것이 없으면 None. 둘이 함께 물어도 한쪽만 끝을 지나게 판정과 기록이 한 거래다."""
        if reads > MAX_READS or self.days > self.limit.days:
            words = f"{self.days} 날" if self.days < WHOLE else WHOLE_WORDS
            raise Held(BEYOND.format(what=self.what, reads=reads, days=words, most_reads=MAX_READS, most_days=self.limit.days), beyond=True)
        if reads <= 0:
            return None
        with _Sends(self.path) as file, file.db:   # 예외면 되돌린다
            file.db.execute("BEGIN IMMEDIATE")
            now = time.time()
            rows = file.db.execute(f"SELECT at, reads, CASE WHEN key = ? THEN days ELSE 0 END, CASE WHEN key = ? THEN spans END "
                                   f"FROM {SENT} WHERE at > ? ORDER BY at", (key, key, now - max(self.limit.window, OVERLAP_WINDOW))).fetchall()
            if why := self._full(rows, reads, now):
                raise Held(why)
            return file.db.execute(f"INSERT INTO {SENT} VALUES (?, ?, ?, ?, NULL)", (now, key, reads, self.days)).lastrowid

    def _full(self, rows: list, reads: int, now: float) -> str:
        """창 기록(``rows``)에 이번 판을 얹으면 안 되는 까닭 — 얹어도 되면 빈 글. 이 원장의 안 끝난 판과 이번 날 수가 ``OVERLAP_DAYS`` 를 넘거나, 창의
        요청 끝 · 날 끝을 넘으면 안 된다."""
        still = [r for r in rows if r[2] and r[3] is None and r[0] > now - OVERLAP_WINDOW]
        running = sum(r[2] for r in still)
        if still and running + self.days > OVERLAP_DAYS:
            return STILL.format(what=self.what, running=running, days=self.days, wait=_minutes(still[-1][0] + OVERLAP_WINDOW - now))
        recent = [r for r in rows if r[0] > now - self.limit.window]

        def fits(rows: list) -> bool:
            return sum(r[1] for r in rows) + reads <= WINDOW_READS and _window_days(rows, self.spans, self.days) <= self.limit.window_days
        if fits(recent):
            return ""
        before = _window_days(recent)
        clear = next((at for i, (at, *_) in enumerate(recent) if fits(recent[i + 1:])), now)   # 이 줄까지 창 밖으로 나가면 간다
        return WINDOW_FULL.format(window=self.limit.window // 60, spent=sum(r[1] for r in recent), spent_days=before, reads=reads, most=WINDOW_READS,
                                  most_days=self.limit.window_days, days=_window_days(recent, self.spans, self.days) - before,
                                  wait=_minutes(clear + self.limit.window - now))


def direct(path: pathlib.Path, limit: Limit, service: str, params: dict) -> Turn:
    """원장 없는 읽기 하나의 판 — 받을 날은 요청 조건에서 읽고(``asked``) 날은 서비스마다 함께 센다."""
    days, spans = asked(params)
    return Turn(path, limit, f"{limit.server} 요청 {service}", service, 1, spans, days)


def covered(spans: list[tuple[str, str]]) -> int:
    """기간들이 덮는 서로 다른 날 수."""
    return len({day for first, last in spans for day in day_range(first, last)})


def _window_days(recent: list, spans: list = (), days: int = 0) -> int:
    """창 기록과 이번 판이 덮는 같은 원장의 날 수 — 아는 기간은 합집합이라 조건만 바꾼 같은 기간은 안 늘고, 기간을 모르는 판은 날 수를 더한다."""
    kept = [(row[2], json.loads(row[3] or "[]")) for row in recent] + [(days, spans)]
    return covered([part for _, parts in kept for part in parts]) + sum(n for n, parts in kept if not parts)


def _unanswered(exc: BaseException) -> bool:
    """답을 못 받고 끝났나 — 시한 넘김(다른 예외로 옮겨 실었어도)이거나 사람이 끊었다. 서버가 거절했거나 아예 못 닿은 것은 아니다."""
    return not isinstance(exc, Exception) or ep_session.slow(exc) or ep_session.slow(exc.__cause__)


def _minutes(seconds: float) -> int:
    """기다릴 초 → 사람에게 댈 분(올림 · 적어도 1)."""
    return max(1, math.ceil(seconds / 60))


# ── 요청 조건이 덮는 날 ─────────────────────────────────────────────────
SPAN_DAY = re.compile(r"((?:19|20)\d{2})[-./]?(\d{2})[-./]?(\d{2})(?:[ T]?\d{2}:?\d{2}(?::?\d{2})?(?:\.?\d{3})?)?")   # 조건 값 가운데 날 — 「20261201」 · 「2026/12/01」 · 뒤에 시각이 붙은 꼴
SPAN_MONTH = re.compile(r"((?:19|20)\d{2})[-./]?(0[1-9]|1[0-2])")   # 조건 값 가운데 달 — 「202612」 · 「2026-12」
MONTH_NAME = re.compile(r"ym|month|date|dt(?:_|$)|from|_d?to(?:_|$)", re.I)   # 달을 싣는 조건의 이름(P_YYYYMM · v_dFrom · v_dTo) — 여섯 자리 값은 자재 · 사람 번호일 수도 있어 이름으로 가린다
SPAN_OPEN = re.compile(r"0{8}|9{8}|(?:0001|[89]999)[-./]?\d{2}[-./]?\d{2}")   # 화면이 「처음부터」 · 「끝까지」로 넣는 값 — 「00000000」 · 「00010101」 · 「89991231」 · 「99991231」
RANGE_END = re.compile(r"_(?:from|fr|fm|to|star|end)\w*(?:day|date|ymd|ym|dt|abgi)|(?:day|date|ymd|ym|dt)_(?:from|to|s|e)$|_d?(?:from|to)$", re.I)   # 시작일 · 종료일 조건의 이름(P_FROM_DT · P_WK_DT_S · P_FRNABGI · v_dTo) — 규격 범위(P_SELUNITWGTFROM)는 아니다


def asked(params: dict) -> tuple[int, list[tuple[str, str]]]:
    """요청 조건이 덮는 (날 수, 기간들) — 날(``SPAN_DAY``)은 처음 ~ 끝, 달(``SPAN_MONTH`` — 이름이 ``MONTH_NAME`` 인 조건만)은 첫 달의 1 일 ~ 끝 달의
    말일이고 날 수는 그 합집합이다. 열린 끝(``SPAN_OPEN``)이 다른 날 · 열린 끝과 함께 들거나 시작일 · 종료일(``RANGE_END``)이 비었으면 전체
    기간(``WHOLE``), 날도 달도 없으면 하루다(그 요청이 지금 모습 하나를 낸다) — 둘 다 기간은 모른다(빈 목록). 아예 안 실은 날 조건은 못
    센다 — 그 화면이 받는 조건을 여기서는 모른다."""
    values = {str(v).strip() for v in params.values()}
    days = {d for v in values if (m := SPAN_DAY.fullmatch(v)) and (d := _date(*m.groups()))}
    months = {(int(m[1]), int(m[2])) for k, v in params.items() if MONTH_NAME.search(k) and (m := SPAN_MONTH.fullmatch(str(v).strip()))}
    opened = {v for v in values if SPAN_OPEN.fullmatch(v)}
    blank = any(RANGE_END.search(k) and not str(v).strip(" %") for k, v in params.items())
    if blank or (opened and len(opened) + len(days) > 1):
        return WHOLE, []
    spans = [(min(days), max(days))] if days else []
    if months:
        (year, month), (last_year, last_month) = min(months), max(months)
        spans.append((date(year, month, 1), date(last_year + last_month // 12, last_month % 12 + 1, 1) - timedelta(days=1)))
    spans = [(first.strftime(DAY_FORMAT), last.strftime(DAY_FORMAT)) for first, last in spans]
    return (covered(spans) if spans else 1), spans


def _date(year: str, month: str, day: str) -> date | None:
    """해 · 달 · 날 글자 → date — 없는 날이면 None."""
    try:
        return date(int(year), int(month), int(day))
    except ValueError:
        return None
