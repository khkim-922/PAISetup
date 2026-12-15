"""원장 목록 — 받아 둔 원장마다 한 줄이 무엇 하나인가(키) · 받은 날 · 열마다 꼴 · 빈 칸 몫 · 값 수와 다른 원장으로 잇는 열을 뽑아,
모델이 SQL 을 짜기 전에 읽는 글 한 장을 짓는다. 품질관리(``qm.py catalog``)와 MES(형제 스킬 refractory-mes-data 의 ``mes.py catalog``)가 같은 손으로 짓는다. 망에 닿지 않는다.

부르는 꼴::

    got = profiles(path, specs)                        # 원장 파일 · 원장 이름들 → 원장마다 잰 것(안 받았으면 None)
    text = render(got, specs, traces, title, maker)    # 잰 것 · 원장 정의 · 추적 갈래 · 글 제목 · 짓는 명령 → 마크다운 한 장
    lines = card(ro, specs, traces, "firing")          # 원장 하나의 조각(그 원장의 마디 + 그 원장이 든 잇는 열) — status <원장> 이 싣는다

키는 원장 정의가 대지 않는다 — 받은 줄에서 ``KEYS`` 의 후보 가운데 한 날 안에서 줄 하나로 서는 가장 짧은 것을 잰다. 못 찾으면 그렇게
적는다(그 원장은 어느 열로 붙어도 줄이 분다). 원장 정의의 ``note`` 는 SQL 을 짜는 이가 알아야 할 것(한 줄이 무엇인가 · 열의 뜻 · 재서 안
어긋남)이라 「SQL 전에」로 그대로 싣는다. 이름이 다른 잇는 열은 원장 정의의 ``join``({열 = "원장.열"})이 대고, 공정 추적 갈래(``traces`` —
원장 → {step, view, …})가 있으면 그 뷰의 마디(「공정 추적」)를 싣는다.
"""

from __future__ import annotations

import pathlib
import re
import sqlite3

import day_ledger
from day_ledger import quoted, read_only

# 키 후보 — 짧은 것부터 잰다. 받은 원장에서 줄 하나로 선 꼴들이다(품질관리: 원부재료는 로트 × 항목, 배합은 의뢰 × 원료, 선별은 팔레트 ×
# 줄 번호 · MES: 자재 · 팔레트 · 주문 · 설비 × 공정 따위)
KEYS = tuple(sorted((("RQST_NO",), ("LOT_NO",), ("MTRL_NO",), ("PLAN_NO",), ("RQST_NO", "INSPT_SEQ"), ("RQST_NO", "ITEM_CD"),
                     ("RQST_NO", "ROW_MTRL_CD"), ("LOT_NO", "INSPT_ITEM_CD"), ("MTRL_NO", "ROW_NUM"), ("RQST_NO", "INSPT_SEQ", "ITEM_CD"),
                     ("LOT_NO", "INSPT_SEQ", "INSPT_ITEM_CD"),
                     ("MTRL_CD",), ("ERP_MTRL_CD",), ("ORD_HD_NO",), ("PROD_GR_CD",), ("MTRL_CD", "PRTNR"), ("MTRL_CD", "MKG_OP_CD"),
                     ("EQP_CD", "PRDN_FAC_CD"), ("PRDN_FAC_CD", "MKG_OP_CD", "EQP_CD"), ("WK_INDT_NO", "SEQ_NO"),
                     ("WKLY_PLAN_NO", "WKLY_PLAN_LOT_NO"), ("EQP_CD", "EQP_NONOP_DT", "FROM_HOUR"), ("ERP_MTRL_CD", "STR_WRHS_CD"),
                     ("ERP_MTRL_CD", "STR_WRHS_CD", "CUSTDY_LOC"), ("SEQ",), ("SEQ_NO",), ("ROW_ID",), ("MTRL_NO", "LD_NO"),
                     ("MTRL_NO", "PRG_RT_CD"), ("WKLY_PLAN_LOT_NO", "ERP_MTRL_CD")), key=len))
JOINS = ("RQST_NO", "WKLY_PLAN_LOT_NO", "WKLY_PLAN_NO", "MTRL_CD", "ERP_MTRL_CD", "LOT_NO", "MTRL_NO", "PLT_NO", "MAX_RQST_NO",
         "ORD_HD_NO", "EQP_CD", "EQP_PTRN_CSF", "STR_WRHS_CD", "PRTNR", "DELVG_ADDR")   # 원장끼리 잇는 열 — 둘 넘는 원장에 든 열을 싣는다
FEW = 12               # 값 보기를 다는 열의 값 수 끝 — 넘으면 값 수만 싣는다
GAP = 0.05             # 빈 칸 몫을 적는 문턱 — 그 아래는 안 적는다(글 머리가 같은 값을 댄다)
NOTE_LABEL = "SQL 전에"   # 원장 정의의 note 를 싣는 이름 — 정의 머리가 note 를 「SQL 을 짜는 이가 알 것」으로 댄다
SAMPLES = 3
PRIVATE = re.compile(r"PRSN|PRTNR|ADDR|RMRK|USER|EMP|CUST|CAR_NO|TEL")   # 사람 · 거래처 · 주소 · 자유 글을 드는 열 — 이 글은 배포본에 실려 값 보기를 안 단다

def grain(db: sqlite3.Connection, ledger: str, cols: list[str]) -> tuple[str, ...] | None:
    """한 날 안에서 줄 하나로 서는 가장 짧은 키 후보 — 없거나 줄이 없어 못 재면 None."""
    if db.execute(f"SELECT 1 FROM {quoted(ledger)} LIMIT 1").fetchone() is None:
        return None
    for key in KEYS:
        if all(k in cols for k in key):
            names = ", ".join(quoted(k) for k in ("_day", *key))
            if db.execute(f"SELECT 1 FROM {quoted(ledger)} GROUP BY {names} HAVING COUNT(*) > 1 LIMIT 1").fetchone() is None:
                return key
    return None


def profile(db: sqlite3.Connection, ledger: str) -> dict | None:
    """원장 하나 — 받은 날 · 줄 수 · 키 · 열마다 (이름, 꼴, 빈 칸 몫, 값 수, 보기). 받은 날이 없으면 None. 받은 날이 다 0 줄이면 표가 아직
    없어 줄 · 열 없이 받은 날만 든다."""
    days = [r["day"] for r in day_ledger.days(db, ledger)]
    info = list(db.execute(f"PRAGMA table_info({quoted(ledger)})"))[1:]
    if not days:
        return None
    if not info:
        return {"days": days, "rows": 0, "key": None, "columns": []}
    rows = db.execute(f"SELECT COUNT(*) FROM {quoted(ledger)}").fetchone()[0]
    cols = []
    for _, name, kind, *_ in info:
        q = quoted(name)
        filled, n = db.execute(f"SELECT COUNT(NULLIF({q}, '')), COUNT(DISTINCT NULLIF({q}, '')) FROM {quoted(ledger)}").fetchone()
        seen = [] if kind == "REAL" or n > FEW or PRIVATE.search(name) else [str(v) for (v,) in db.execute(
            f"SELECT DISTINCT {q} FROM {quoted(ledger)} WHERE NULLIF({q}, '') IS NOT NULL ORDER BY 1 LIMIT {SAMPLES}")]
        cols.append((name, "값" if kind == "REAL" else "글", 1 - filled / rows if rows else 0, n, seen))
    return {"days": days, "rows": rows, "key": grain(db, ledger, [c[0] for c in cols]), "columns": cols}


def _column(name, kind, empty, n, seen) -> str:
    gap = f" · 빈 칸 {empty:.0%}" if empty >= GAP else ""
    look = f"({' · '.join(seen)}{' …' if n > len(seen) else ''})" if seen else ""
    return f"`{name}` {kind} {n:,}{look}{gap}"


HEAD = """# {title}

SQL 을 짜기 전에 읽는다 — 고를 원장의 「한 줄」과 키부터 보고, 다른 원장과 이을 때는 「잇는 열」에서 그 열이 든 원장을 찾는다. 키는 받은
줄에서 잰 것이라, 키보다 적은 열로 이으면 줄이 곱으로 분다. 빈 칸 몫은 {gap:.0%} 이상인 열만 적는다. 받은 날 · 줄 수 · 값 보기는 이 글을
지은 PC 가 받은 표본의 것이다(그 PC 가 못 받은 원장은 앞 판의 마디를 이어 받은 날이 앞선다) — 그 PC 의 원장이 아니면 `status <원장>` 이 이 PC 의 것을 낸다. 이 글은 `{maker}` 가 받아 둔 원장에서
짓는다 — 손으로 고치지 않는다.
"""

SECTION = re.compile(r"^### `(\w+)`[^\n]*\n(.*?)(?=^### |^## |\Z)", re.S | re.M)   # 원장 하나의 마디


def measured(text: str) -> dict:
    """원장 목록 글이 잰 원장 → 그 마디의 몸 줄 — 받은 날 줄로 시작하는 마디만(옛 꼴은 안 받은 원장도 마디로 썼다). 이 PC 가 안 받은 원장은
    다시 지을 때 이 마디를 잇는다(``render`` 의 ``kept``)."""
    return {n: [line for line in body.strip("\n").splitlines() if line] for n, body in SECTION.findall(text)
            if body.lstrip("\n").startswith("- 받은 날 ")}


OLD_NOTE = re.compile(r"^- (?:SQL 전에|알려진 문제): ")   # 이은 마디의 note 줄 — 옛 이름표까지. 지금 정의의 note 로 갈아 끼운다
KEPT_COLUMNS = re.compile(r"`(\w+)`")


def kept_section(name: str, spec: dict, body: list[str], traces: dict) -> list[str]:
    """옛 원장 목록에서 이은 마디 — 받은 날 · 한 줄 · 열은 그 글을 지은 PC 의 표본 그대로, 이름 줄과 「SQL 전에」는 지금 정의에서 다시 짓는다."""
    rest = [line for line in body if not OLD_NOTE.match(line)]
    note = [f"- {NOTE_LABEL}: {spec['note']}"] if spec.get("note") else []
    return [f"### {title_of(name, spec, traces)}", ""] + rest[:2] + note + rest[2:]


def kept_columns(body: list[str]) -> list[str]:
    """이은 마디의 열 이름 — 「- 열:」 줄의 `열` 들. 잇는 열(``joins``)이 그 원장도 센다."""
    return next((KEPT_COLUMNS.findall(line) for line in body if line.startswith("- 열: ")), [])


def profiles(path: pathlib.Path, names) -> dict:
    """원장 파일에서 원장마다 잰 것(``profile`` — 안 받았으면 None) — 이름 → 잰 것."""
    with read_only(path) as db:
        return {name: profile(db, name) for name in names}


def title_of(name: str, spec: dict, traces: dict) -> str:
    """원장 하나의 이름 줄 — 이름 · 메뉴와 공정 추적 갈래."""
    return f"`{name}` — {spec['menu']}" + (f" · 공정 추적 「{traces[name]['step']}」" if name in traces else "")


def section(name: str, spec: dict, p: dict | None, traces: dict) -> list[str]:
    """원장 하나의 마디 — 받았으면(``p`` 가 ``profile`` 의 잰 것) 머리 · 받은 날 · 한 줄 · 「SQL 전에」 · 열, 안 받았으면(None) 이름 줄 하나
    (「SQL 전에」를 붙여). 원장 목록과 ``status <원장>`` 이 같은 줄을 낸다."""
    if p is None:
        return [f"- {title_of(name, spec, traces)}" + (f" · {NOTE_LABEL}: {spec['note']}" if spec.get("note") else "")]
    key = (" + ".join(f"`{k}`" for k in p["key"]) if p["key"] else "못 잼 — 받은 줄이 없다" if not p["rows"]
           else "못 찾음 — 어느 후보 열로도 한 날 안의 줄이 하나로 안 선다. 이 원장의 줄로 잇거나 더하기 전에 겹친 줄을 먼저 본다")
    again = f" · 받은 날 가운데 오늘부터 {spec['again']} 날 안은 검사가 아직 붙는다" if spec.get("again") else ""
    kind = " · 날 = 받은 날(그날의 모습 한 벌)" if spec.get("kind") == "snapshot" else ""
    out = [f"### {title_of(name, spec, traces)}", "",
           f"- 받은 날 {p['days'][0]} ~ {p['days'][-1]}({len(p['days'])} 날 · {p['rows']:,} 줄){kind}{again}", f"- 한 줄 = 날 + {key}" + (" — 이보다 적은 열로 이으면 줄이 곱으로 분다" if p["key"] else "")]
    if spec.get("note"):
        out.append(f"- {NOTE_LABEL}: {spec['note']}")
    return out + ["- 열: " + (" · ".join(_column(*c) for c in p["columns"]) or "받은 줄이 없어 아직 모른다")]


def joins(have: dict, only: str | None = None) -> list[str]:
    """잇는 열 — ``JOINS`` 가운데 받은 원장 둘 넘게 든 열마다 「- `열` — `원장` · …」. ``have`` 는 받은 원장 → 열 이름(원장 정의 차례),
    ``only`` 를 주면 그 원장이 든 줄만."""
    out = []
    for col in JOINS:
        names = [n for n, cols in have.items() if col in cols]
        if len(names) > 1 and (only is None or only in names):
            out.append(f"- `{col}` — " + " · ".join(f"`{n}`" for n in names))
    return out


def renamed_joins(specs: dict, only: str | None = None) -> list[str]:
    """이름이 다른 잇는 열 — 원장 정의의 ``join``({열 = "원장.열"})마다 「- `원장`.`열` = `원장`.`열`」. ``only`` 를 주면 그 원장이 낀 줄만."""
    out = []
    for name, spec in specs.items():
        for col, to in spec.get("join", {}).items():
            other, _, col2 = to.partition(".")
            if only in (None, name, other):
                out.append(f"- `{name}`.`{col}` = `{other}`.`{col2}` — 이름이 다르다")
    return out


def trace_lines(traces: dict) -> list[str]:
    """공정 추적 뷰의 마디 — 머리(뷰 이름)와 갈래(공정 차례) · 한 줄(갈래가 드는 ``row``). 갈래가 없으면 빈 목록."""
    if not traces:
        return []
    steps = " · ".join(f"{t['step']} `{n}`" for n, t in traces.items())
    first = next(iter(traces.values()))
    return [f"## 공정 추적 — 뷰 `{first['view']}`", f"- 갈래(공정 차례): {steps} — 받아 둔 원장만 뷰에 든다", f"- {first['row']}"]


def card(db: sqlite3.Connection, specs: dict, traces: dict, name: str) -> list[str]:
    """원장 하나의 조각 — ``status <원장>`` 이 싣는다. 원장 목록(``render``)의 그 원장 마디(``section``)와 그 원장이 낀 잇는 열이라, 모델이
    원장 하나로 SQL 을 짤 때 목록 한 장을 다 안 읽는다. 공정 추적 갈래의 원장이면 그 뷰를 가리킨다."""
    have = {n: day_ledger.columns(db, n) for n in specs if day_ledger.days(db, n)}
    view = [f"- 공정 추적: 뷰 `{traces[name]['view']}` 의 「{traces[name]['step']}」 — status {traces[name]['view']} 가 갈래 · 한 줄을 낸다"] if name in traces else []
    return ([line for line in section(name, specs[name], profile(db, name), traces) if line] + view
            + [f"- 잇는 열 {line[2:]}" for line in joins(have, name) + renamed_joins(specs, name)])


def render(profiles: dict, specs: dict, traces: dict, title: str, maker: str, kept: dict | None = None) -> str:
    """원장 목록 한 장 — 받은 원장마다(메뉴 · 공정 추적 갈래 · 받은 날 · 한 줄 · 재서 안 문제 · 열), 공정 추적 뷰, 잇는 열 → 원장(이름이 다른
    짝까지), 끝에 안 받은 원장을 한 줄씩(메뉴 · 재서 안 문제). ``profiles`` 는 ``profiles()`` 가 잰 것이다 — 이 조각은 파일을 안 연다.
    ``kept`` (원장 → 옛 글의 마디 몸 — ``measured``)는 이 PC 가 안 받았지만 옛 글이 잰 원장이라, 그 마디를 잇는다(``kept_section``)."""
    kept = {n: b for n, b in (kept or {}).items() if n in specs and profiles[n] is None}
    out = [HEAD.format(title=title, maker=maker, gap=GAP), "## 원장", ""]
    for name, spec in specs.items():
        if profiles[name] is not None:
            out += section(name, spec, profiles[name], traces) + [""]
        elif name in kept:
            out += kept_section(name, spec, kept[name], traces) + [""]
    trace = trace_lines(traces)
    out += (trace[:1] + [""] + trace[1:] + [""] if trace else []) + ["## 잇는 열", ""]
    have = {n: [c[0] for c in p["columns"]] for n, p in profiles.items() if p}
    have.update({n: kept_columns(b) for n, b in kept.items()})
    out += joins({n: have[n] for n in specs if n in have}) + renamed_joins(specs)
    unfetched = [name for name in specs if profiles[name] is None and name not in kept]
    if unfetched:
        out += ([""] if out[-1] else []) + ["## 이 PC 에 안 받은 원장", "", "열 · 키는 받은 뒤에 안다.", ""]
        out += [line for name in unfetched for line in section(name, specs[name], None, traces)]
    return "\n".join(out).rstrip() + "\n"
