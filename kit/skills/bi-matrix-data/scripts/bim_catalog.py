"""원장 목록 — 원장 파일에 받아 둔 원장마다 무엇으로 가르고(차원) 무엇을 더하나(값) · 한 달 크기를 뽑아 모델이 받기 전에 읽는 글 한 장을
짓는다. 망에 닿지 않는다.

부르는 꼴::

    text = render(path, ledgers())     # 원장 파일 · 원장 정의 → 마크다운 한 장(``references/LEDGERS.md`` 의 몸)

원장 정의(``ledgers.toml``)가 원장 이름 · 메뉴 이름 · 기간 꼴의 원본이고, 열 · 크기는 받아 둔 원장의 가장 나중 칸에서 잰다. 받는 시간은
``fetch`` 가 여러 달을 한 번에 받은 판의 달 수 · 초(``_paces``)를 ``PACE_MONTHS`` 달 몫으로 고쳐 싣고, 그 PC 에서 잰 판이 없는 ``fetch`` 가
그 줄을 거꾸로 읽어(``shipped_pace``) 받기를 어림한다. 이 글은 어느
원장을 받을지 고르는 데 쓴다 — 열마다 이름 · 값 수만 싣고, 값 보기는 갈래가 적은 분류 열(``FEW`` 까지)에만 단다. 고객 · 프로젝트 ·
코드처럼 낱낱의 이름을 드는 열(``NAME_COLUMN``)은 값이 적어도 보기를 안 단다 — 고르는 데 안 쓰는 회사 자료다. 그 칸에서 값이 하나뿐인 열
(년월 · 분기 따위)은 가르는 데 못 써 뺀다.
"""

from __future__ import annotations

import pathlib
import re
import sqlite3
from datetime import date

from bim_fetch import is_file, is_table, timeless
from bim_ledger import MONTHS, PACE_MONTHS, dashed, pace, quoted, read_only, shift, table_rows
from bim_table import OWNER, SAP_CLIENT, SAP_DATE
from ledger_core import ABOUT, UNIT_SECONDS, spoken_seconds  # noqa: F401 — 받기 어림의 말과 그 말을 읽는 꼴(PACE_LINE)이 한 틀을 쓴다

SAMPLES = 3            # 분류 열마다 싣는 값 보기 수
FEW = 15               # 값 보기를 다는 분류 열의 값 수 끝 — 넘으면 이름 열이라 값 수만 싣는다
NAME_COLUMN = re.compile(r"고객|거래처|업체|PROJ|내역|코드|성명|사원|HNAME|EMP|자재$|계정$|오더$|전기일|일자")


def profile(db: sqlite3.Connection, ledger: str) -> dict | None:
    """원장 하나 — 받은 달 · 자료가 시작하는 달(``since`` · 바로 앞 달이 0 줄인 것을 못 봤으면 None) · 가장 나중 달의 줄 수 · 받는 시간(``_paces`` 의 (달 수, 초) 이나 None) · 열마다 (이름, 형, 서로 다른 값 수,
    보기). 원장이 없으면 None."""
    got = list(db.execute(f"SELECT month, fetched_at, rows FROM {MONTHS} WHERE ledger = ? ORDER BY month", (ledger,)))
    if not got:
        return None
    months = [m for m, *_ in got]
    since = next((m for m, _, n in got if n), None)
    since = since if since and any(m == shift(since, -1) for m in months) else None   # 바로 앞 달이 0 줄인 것을 봤을 때만 처음이다
    paced = pace(db, ledger)
    last = months[-1]
    rows = db.execute(f"SELECT COUNT(*) FROM {quoted(ledger)} WHERE _month = ?", (last,)).fetchone()[0]
    cols = []
    for _, name, kind, *_ in list(db.execute(f"PRAGMA table_info({quoted(ledger)})"))[1:]:
        if kind == "REAL":
            cols.append((name, "값", None, []))
            continue
        n = db.execute(f"SELECT COUNT(DISTINCT {quoted(name)}) FROM {quoted(ledger)} WHERE _month = ?", (last,)).fetchone()[0]
        if n <= 1:
            continue
        seen = [] if n > FEW or NAME_COLUMN.search(name) else [str(v) for (v,) in db.execute(
            f"SELECT DISTINCT {quoted(name)} FROM {quoted(ledger)} WHERE _month = ? AND {quoted(name)} IS NOT NULL ORDER BY 1 LIMIT {SAMPLES}", (last,))]
        cols.append((name, "차원", n, seen))
    return {"months": months, "since": since, "fetched": max(at for _, at, _ in got), "rows": rows, "pace": paced, "columns": cols}


def _period(spec: dict, months: list, fetched: float | None = None, since: str | None = None) -> str:
    got = f"{dashed(months[0])} ~ {dashed(months[-1])}" if months else None
    if is_file(spec):
        return f"파일에서 넣는다(load) · 이 PC 에 넣은 달 {got or '안 넣음'}"
    if timeless(spec):
        # 기간 없는 원장도 서버에서 바뀐다(기준정보 · 묶음) — 줄 수 · 값이 어느 날의 것인지 대야 낡았나를 가린다
        return "기간 없음 — 한 칸" + (f" · 이 PC 에 받은 날 {date.fromtimestamp(fetched).isoformat()}" if fetched else "")
    span = f" · {spec['span']} 달씩 한 번에" if int(spec.get("span", 1)) > 1 else ""
    begins = f" · 자료는 {dashed(since)} 부터(그 앞 달은 0 줄)" if since else ""
    return f"달마다{span} · 이 PC 에 받은 달 {got or '안 받음'}{begins}"


# 메뉴 지도의 원장 줄과 그 안의 크기 · 받는 시간의 틀 — 쓰는 손(_map · _size · spoken_seconds)이 채우고, 읽는 꼴(PACE_LINE)이 같은 틀에서
# 뽑힌다(_reading). 말을 바꾸면 이 틀만 고친다 — 쓰기와 읽기가 따로 어긋나지 않는다
MAP_LINE = "  - `{name}` {menu} — {when} · 한 칸 {size}"
SIZE = "{rows} 줄 · {took}"
NO_PACE = "시간 안 잼"
PACE_ONCE, PACE_SPAN = "한 번", "{months} 달"   # 기간 없는 원장의 한 번 · 달마다인 원장의 PACE_MONTHS 달


def _size(p: dict, timeless: bool) -> str:
    """한 칸 줄 수와 받는 시간 — 「9,678 줄 · 6 달 약 21 초」 · 기간 없는 원장은 「한 번 약 6 초」. 잰 판이 없으면 그렇게 말한다."""
    if p["pace"] is None:
        took = NO_PACE
    else:
        n, s = p["pace"]
        s = s if timeless else s / n * PACE_MONTHS
        took = f"{PACE_ONCE if timeless else PACE_SPAN.format(months=PACE_MONTHS)} {spoken_seconds(s)}"
    return SIZE.format(rows=f"{p['rows']:,}", took=took)


def _reading(template: str, fields: dict) -> str:
    """틀 글 → 그 꼴을 읽는 정규식 — 글자는 그대로, ``{칸}`` 은 ``fields[칸]``."""
    parts = re.split(r"\{(\w+)\}", template)
    return "".join(re.escape(part) if i % 2 == 0 else fields[part] for i, part in enumerate(parts))


# 메뉴 지도의 원장 줄에서 받는 시간을 읽는 꼴 — 위 틀에서 뽑는다
PACE_LINE = re.compile("^" + _reading(MAP_LINE, {
    "name": "(?P<name>[^`]+)", "menu": ".*", "when": ".*",
    "size": _reading(SIZE, {"rows": r"[\d,]+", "took": "(?:" + _reading(PACE_SPAN, {"months": r"(?P<months>\d+)"}) + "|" + re.escape(PACE_ONCE) + ") "
                            + _reading(ABOUT, {"value": r"(?P<value>\d+)", "unit": "(?P<unit>" + "|".join(map(re.escape, UNIT_SECONDS)) + ")"})}),
}) + r"\s*$", re.M)


SPLIT_LINE = re.compile(r"^### `(?P<name>\w+)` — (?P<title>[^\n]*)\n(?:(?!### )[^\n]*\n)*?- 가르는 열: (?P<columns>[^\n]*)", re.MULTILINE)   # 원장 자세히(``_detail``)의 머리와 가르는 열
LIGHTER_MOST = 3       # 무거운 원장 대신 볼 원장으로 대는 수


def shipped_pace(text: str, ledger: str) -> tuple[int, float] | None:
    """원장 목록 글(``render`` 가 지은 것)의 메뉴 지도가 그 원장에 적은 받는 시간 — (달 수, 초). 기간 없는 원장은 (1, 초). 「시간 안 잼」이거나
    줄이 없으면 None. 이 PC 의 원장이 잰 판이 없을 때 받기 어림이 쓴다."""
    for m in PACE_LINE.finditer(text):
        if m.group("name") == ledger:
            return int(m.group("months") or 1), float(m.group("value")) * UNIT_SECONDS[m.group("unit")]
    return None


def lighter(text: str, ledger: str, fits) -> list[tuple[str, str, list]]:
    """원장 목록 글에서 그 원장과 가르는 열을 절반 넘게 함께 드는 원장 — (이름, 제목, 함께 드는 열)을 많이 겹치는 차례로 ``LIGHTER_MOST`` 까지.
    ``fits(이름)`` 이 참인 것만이다. 열이 겹친다는 것이지 값이 같다는 것은 아니다."""
    held = {m["name"]: (m["title"], dict.fromkeys(re.findall(r"`([^`]+)`", m["columns"]))) for m in SPLIT_LINE.finditer(text)}
    mine = held.get(ledger, ("", {}))[1]
    near = [(name, title, [c for c in mine if c in cols]) for name, (title, cols) in held.items() if name != ledger]
    near = [n for n in near if mine and len(n[2]) * 2 > len(mine) and fits(n[0])]
    return sorted(near, key=lambda n: -len(n[2]))[:LIGHTER_MOST]


def _column(name: str, role: str, n, seen: list) -> str:
    if role == "값" or n is None:
        return f"`{name}`"
    if not seen:
        return f"`{name}` {n:,}"
    return f"`{name}` {n}({' · '.join(seen)}{' …' if n > len(seen) else ''})"


MENU = re.compile(r"^[《〈]([^》〉]+)[》〉]")
SHARED = 2             # 열 색인에 싣는 열 — 이만큼 넘는 원장에 같은 이름으로 서는 열(원장을 잇거나 같은 갈래로 견주는 열)


def _menu(spec: dict) -> tuple[str, str]:
    """원장 정의의 메뉴 이름 → (묶음, 묶음을 뗀 이름) — 「《원가》 당기제조원가 세부」 → (원가, 당기제조원가 세부)."""
    title = spec.get("title", "")
    m = MENU.match(title)
    return (m.group(1), title[m.end():].strip()) if m else ("기타", title)


def _map(specs: dict, profiles: dict) -> list:
    """메뉴 지도 — 묶음마다 원장 이름과 메뉴 이름 · 기간 꼴 · 한 칸 줄 수 · 시간 한 줄."""
    groups: dict[str, list] = {}
    for name, spec in specs.items():
        groups.setdefault(_menu(spec)[0], []).append(name)
    out = ["## 메뉴 지도", ""]
    for group, names in groups.items():
        out.append(f"- **{group}**")
        for name in names:
            p, spec = profiles[name], specs[name]
            size = _size(p, timeless(spec)) if p else "안 받음"
            when = "파일에서 넣음" if is_file(spec) else "기간 없음" if timeless(spec) else "달마다"
            out.append(MAP_LINE.format(name=name, menu=_menu(spec)[1], when=when, size=size))
    return out + [""]


UNFETCHED = "열은 받은 뒤에 안다"   # 안 받은 원장의 마디 끝말 — measured 가 이 말로 잰 마디와 가른다
CODE_HEAD = re.compile(r"^\(([^)\s]+)\)\s")         # 「(B100) 내화물」 · 「(KPJ10) 포스코-포항」 — 괄호 안이 코드
CODE_MARK = re.compile(r"^(?:▶\s*)?\[[^\]]+\]\s*")    # 「▶ [투입] 1002959」 · 「[KR] 주식회사 포스코」 — 앞의 표지를 걷는다
CODE_TAIL = re.compile(r"\s*[:(]|\s")                  # 「AA0001 : 임원-CEO」 · 「110101 (마그네시아소결)」 — 첫 빈칸 · 쌍점 · 괄호 앞까지가 코드
JOIN_MIN = 0.9         # 기준과 코드가 이만큼 맞으면 「잇는다」, 그 아래는 「일부만」 · 「다른 값」 — 뜻이 같은지는 몫으로 안 갈린다
JOIN_SOME = 0.5
JOIN_CODES = 3         # 기준 코드가 이만큼 안 되는 열(구분 · 잠금 · 차대구분 따위)은 잇는 열쇠가 아니라 뺀다


def code(value) -> str:
    """열 값 하나의 코드 — 원장마다 「AA0001 : 임원-CEO」 · 「AA0001」 처럼 꼴이 달라도 같은 코드가 나온다."""
    text = str(value).strip()
    m = CODE_HEAD.match(text)
    if m:
        return m.group(1)
    return CODE_TAIL.split(CODE_MARK.sub("", text), maxsplit=1)[0]


def _codes(db: sqlite3.Connection, ledger: str, column: str, month: str) -> set:
    rows = db.execute(f"SELECT DISTINCT {quoted(column)} FROM {quoted(ledger)} WHERE _month = ? AND {quoted(column)} IS NOT NULL", (month,))
    return {c for (v,) in rows if (c := code(v))}


def _against(codes: dict, base: str) -> list:
    """원장마다 (원장, 코드 수, 맞는 몫) — 맞는 몫은 두 쪽 가운데 코드가 적은 쪽의 코드가 다른 쪽에도 있는 몫이다. 한 방향만 재면 기준정보처럼
    코드가 더 많은 원장이 같은 코드 체계인데도 「다른 값」으로 떨어진다."""
    return [(n, len(codes[n]), len(codes[n] & codes[base]) / min(len(codes[n]), len(codes[base]))) for n in codes if n != base]


def _covered(codes: dict, base: str) -> int:
    """``base`` 가 코드를 거의 다 품는 원장 수 — 기준 고르기는 이 한 방향으로 잰다. 두 쪽 몫(``_against``)으로 고르면 코드 몇 개뿐인 원장이
    큰 원장의 부분집합이라는 것만으로 기준이 되어, 이름만 같은 열이 그 원장을 거쳐 잇는 것으로 찍힌다."""
    return sum(len(codes[n] & codes[base]) / len(codes[n]) >= JOIN_MIN for n in codes if n != base)


def joins(db: sqlite3.Connection, profiles: dict) -> list:
    """여러 원장에 같은 이름으로 서는 가르는 열마다 (열, 기준 원장, 기준 코드 수, [(원장, 코드 수, 맞는 몫)]) — 맞는 몫은 ``_against`` 가 잰다(코드가 적은 쪽에서).
    기준은 가장 많은 원장의 코드를 거의 다 품는 원장이고(``_covered`` · 같으면 코드가 많은 쪽), 그렇게도
    잇는 원장이 없는 열은 뺀다(``구분`` 따위) — 글의 머리가 그렇다고 이른다."""
    where: dict[str, list] = {}
    for name, p in profiles.items():
        for col, role, *_ in (p or {}).get("columns", []):
            if role == "차원":
                where.setdefault(col, []).append(name)
    out = []
    for col, names in where.items():
        if len(names) <= SHARED:
            continue
        codes = {n: _codes(db, n, col, profiles[n]["months"][-1]) for n in names if profiles[n]}
        codes = {n: c for n, c in codes.items() if c}
        base = max(codes, key=lambda b, c=codes: (_covered(c, b), len(c[b])))
        rest = _against(codes, base)
        if len(codes[base]) >= JOIN_CODES and any(s >= JOIN_MIN for *_, s in rest):
            out.append((col, base, len(codes[base]), rest))
    return sorted(out, key=lambda x: (-len(x[3]), x[0]))


def _index(joined: list) -> list:
    """열 → 원장 — 열마다 기준 원장과, 코드로 잇는 원장 · 일부만 맞는 원장 · 안 맞는 원장."""
    out = ["## 열 → 원장", "",
           "여러 원장에 같은 이름으로 서는 가르는 열이다. 값은 원장마다 「AA0001 : 임원-CEO」 · 「AA0001」 · 「(B100) 내화물」 처럼 꼴이",
           "달라, 잇거나 견줄 때는 앞의 코드(괄호 안 · 첫 빈칸이나 쌍점 앞)로 맞춘다. 맞는 몫은 그 원장과 기준 원장 가운데 코드가 적은 쪽의 코드가 다른 쪽에도 있는 몫이다 —",
           f"「잇는다」는 {JOIN_MIN:.0%} 이상, 「일부만」은 {JOIN_SOME:.0%} 이상, 「다른 값」은 그 아래다. 「다른 값」은 가장 나중 달의 코드가 절반도 안 겹친다는",
           "것뿐이다 — 뜻이 다른 열도, 다루는 범위나 코드를 적는 꼴만 다른 같은 열도 그렇게 선다. 이을 일이면 두 원장의 「범위」와 값 몇 개를 견줘 본",
           f"뒤 정한다 — 안 맞는 줄은 이어도 조용히 빠진다. 코드가 {JOIN_CODES} 개가 안 되는 열과 {JOIN_MIN:.0%} 이상 맞는 원장이 없는 열은 여기 안 싣는다.", ""]
    for col, base, n, rest in joined:
        good = [f"`{r}`" for r, _, s in rest if s >= JOIN_MIN]
        some = [f"`{r}` {s:.0%}" for r, _, s in rest if JOIN_SOME <= s < JOIN_MIN]
        none = [f"`{r}` {s:.0%}" for r, _, s in rest if s < JOIN_SOME]
        out.append(f"- **`{col}`** — 기준 `{base}`({n:,} 코드)")
        if good:
            out.append("  - 잇는다: " + " · ".join(good))
        if some:
            out.append("  - 일부만: " + " · ".join(some))
        if none:
            out.append("  - 다른 값: " + " · ".join(none))
    return out + [""]


RAW_RULE = ("보고서가 센 숫자(손익 · 원가 배부 · 매출 묶음)를 이 원장으로 다시 세지 않는다 — 배부 · 묶음은 보고서에만 있다."
            " 원가 센터 실적은 《원가》 원장(`cost_mfg` · `cost_proc` · `prod_cost_center`)이 든다")
KNOWN_LATER = "구조는 처음 받을 때 서버에서 읽는다(`bim.py table <테이블>`)"


def _about(columns: list, names: list) -> str:
    """칸 이름들의 「`이름` 설명」 — 설명이 없으면 이름만."""
    said = {c[0]: c[4] for c in columns}
    return " · ".join(f"`{n}` {said[n]}".rstrip() for n in names if n in said)


def table_lines(spec: dict, columns: list) -> list:
    """원본 테이블 원장의 줄 — 원본 · 거른 조건 · 기간 칸, 받은 구조(``columns`` — 칸마다 (이름, 형, 열쇠, SAP 형, 설명))가 있으면
    클라이언트 칸 · 열쇠 · 날짜 칸과 그 설명, 그리고 보고서 숫자를 다시 세지 않는다는 선."""
    head = f"- 원본: `{OWNER}.{spec['table'].upper()}`" + (f" · 거른 조건 `{spec['where']}`" if spec.get("where") else "") + \
        (f" · 기간 칸 `{spec['period'].upper()}`" if spec.get("period") else " · 기간 없음")
    if not columns:
        return [head, f"- {KNOWN_LATER}", f"- 선: {RAW_RULE}"]
    client = next((c[0] for c in columns if c[3] == SAP_CLIENT), "")
    keys = [c[0] for c in columns if c[2]]
    dates = [c[0] for c in columns if c[3] == SAP_DATE]
    return [head, f"- 클라이언트 칸 `{client or '없음'}` · 열쇠 {_about(columns, keys) or '없음'}",
            f"- 날짜 칸: {_about(columns, dates) or '없음'} · 칸 {len(columns)} 개 전부는 `bim.py table {spec['table'].upper()}`", f"- 선: {RAW_RULE}"]


def _detail(specs: dict, profiles: dict, structures: dict) -> list:
    """원장 자세히 — 원장마다 절 하나: 기간 · 받은 달 · 한 칸 줄 수 · 시간 · 더하는 값 · 가르는 열(값 수 · 분류 열은 보기) · 갈라 더할 값 열.
    원본 테이블 원장은 원본 테이블의 줄(``table_lines`` — ``structures`` 는 원장 → 받아 둔 구조)을 더한다."""
    out = ["## 원장 자세히", ""]
    for name, spec in specs.items():
        p = profiles[name]
        out += [f"### `{name}` — {spec.get('title', '')}", ""]
        raw = table_lines(spec, structures.get(name, [])) if is_table(spec) else []
        if p is None:
            out += [f"- {_period(spec, [])} · {UNFETCHED}", *raw, ""]
            continue
        out.append(f"- {_period(spec, p['months'], p['fetched'], p['since'])} · 한 칸 {_size(p, timeless(spec))}")
        out += raw
        if spec.get("scope"):
            out.append(f"- 범위: {spec['scope']}")
        out.append("- 더하는 값: " + (" · ".join(_column(*c) for c in p["columns"] if c[1] == "값") or "없음"))
        out.append("- 가르는 열: " + " · ".join(_column(*c) for c in p["columns"] if c[1] == "차원"))
        out += split_lines(spec)
        out.append("")
    return out


def split_lines(spec: dict) -> list:
    """원장 정의의 ``split`` 한 줄씩 — 값 열마다 가를 열과 까닭. 없으면 빈 목록."""
    return [f"- 갈라 더한다: `{value}` — {' · '.join(f'`{c}`' for c in by)} 가운데 하나로 거르거나 묶은 뒤 더한다(단위 · 통화가 다른 값이 한 열에 섞였다)"
            for value, by in spec.get("split", {}).items()]


HEAD = f"""# 원장 목록

어느 원장을 받을지 · 받은 원장을 무엇으로 잇고 가를지 고를 때 앞에서부터 읽는다 — 메뉴 지도에서 후보 원장을 좁히고, 가르거나 이을
열이 정해졌으면 「열 → 원장」에서 그 열이 실제로 이어지는 원장을 찾고, 고른 원장만 「원장 자세히」에서 값 · 열을 본다. 받는 시간은
이 원장을 받은 PC 에서 {PACE_MONTHS} 달을 한 번에 받은 판의 시간이고(기간 없는 원장은 한 번 받는 시간), 줄 수는 원장 파일 크기의 어림이다. 받은 달 ·
줄 수 · 값 보기는 이 글을 지은 PC 가 받은 것이다 — 이 PC 의 것은 `status` 가 낸다. 「가르는 열」에는 가장 나중 달에 값이 하나뿐인 열이
빠져 있다 — 찾는 열이 안 보이면 받아 둔 원장의 열을 다 내는 `status <원장>` 으로 본다. 이 글은 `bim.py catalog` 가 받아 둔 원장에서 짓는다 — 손으로 고치지 않는다.

**보고서 원장부터 고른다.** 《원본》 원장은 SAP 테이블 하나를 줄 그대로 받는 원장이라 보고서에 없는 칸(재고 유형 · 발주 잔량 · 약속 납기 ·
검사 결정)의 자리다. 같은 물음을 보고서 원장이 들면 그쪽을 쓴다.
{RAW_RULE}. 원본 테이블을 새로 받을 때는 `sql` 로 SELECT 를 짓지 않고
원장 정의에 `source = "table"` 한 벌을 더해 `fetch` 로 받는다.

**여러 해를 볼 때는 가벼운 원장부터 고른다.** 원장은 자재 하나를 골라 받지 못하고 그 달의 전부를 받는다 — 같은 물음을 드는 원장이 여럿이면 메뉴
지도의 「6 달」 시간이 짧은 쪽이 먼저고, 물음에 드는 가르는 열 · 더하는 값이 거기 다 있을 때만 그것으로 간다. 어림이 너무 길어 `fetch` 가 안
보내면 열이 많이 겹치는 가벼운 원장을 `lighter` 로 댄다. 열이 겹쳐도 세는 법은 다를 수 있다 — 한 달을 둘 다 받아 같은 조건으로 견준 뒤 쓰고,
다르면 사용자에게 그렇게 말한다.

**받은 달은 자료가 있는 처음이 아니다.** 몇 년도부터 있는지는 원장 자세히의 「자료는 … 부터」가 있을 때만 안다. 여러 해를 받기 전에 가장 앞
달 하나만 먼저 `fetch` 해 줄이 있나 본다.
"""


def measured(text: str) -> list:
    """원장 목록 글이 잰 원장 — 「원장 자세히」의 마디 가운데 열을 든 것(안 받은 원장은 「열은 받은 뒤에 안다」 한 줄이다)."""
    return [n for n, body in re.findall(r"^### `(\w+)`[^\n]*\n(.*?)(?=^### |\Z)", text, re.S | re.M) if UNFETCHED not in body]


def unfetched(path: pathlib.Path, names: list) -> list:
    """원장 파일에 한 달도 안 받은 원장 — 그 이름들 가운데."""
    with read_only(path) as db:
        got = {m for (m,) in db.execute(f"SELECT DISTINCT ledger FROM {MONTHS}")}
    return [n for n in names if n not in got]


def render(path: pathlib.Path, specs: dict) -> str:
    """원장 목록 한 장 — 메뉴 지도(고를 원장 좁히기) · 열 → 원장(이 갈래 · 이 값은 어디에 · 무엇으로 잇나) · 원장 자세히(고른 원장만)."""
    with read_only(path) as db:
        profiles = {name: profile(db, name) for name in specs}
        joined = joins(db, profiles)
        structures = {name: table_rows(db, spec["table"].upper()) for name, spec in specs.items() if is_table(spec)}
    return HEAD + "\n" + "\n".join(_map(specs, profiles) + _index(joined) + _detail(specs, profiles, structures)).rstrip() + "\n"
