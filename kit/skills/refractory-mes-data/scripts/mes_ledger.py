"""MES 원장의 손 — ``mes_ledgers.toml`` 의 정의대로 MES 화면의 읽기를 보내 이 PC 의 원장(``mes.sqlite`` — 품질관리 원장과 같은 날 원장 꼴)에
쌓는다. 망에 닿는 것은 부르는 쪽이 넘긴 ``read(서비스, 조건)`` 하나뿐이다 — 세션은 ``mes.Mes`` 가 든다.

부르는 꼴::

    specs = load(path)                                   # 원장 정의 — 꼴이 틀리면 BadLedger
    table = pull(read, spec, first, last)                # 읽기를 보내 {"columns", "types", "rows", "stray", "calls"} — rows 의 줄마다 _day
    plan = to_fetch(spec, first, last, today, have)       # dated — 받을 날 · snapshot — 오늘 하루

원장의 날(``_day``) — snapshot 원장은 받은 날이다(그 날의 모습 한 벌 · 같은 날 다시 받으면 바꿔 끼운다), dated 원장은 줄의 날 열(없으면
요청한 날)이다. 읽기는 원장 정의의 동작 하나만 보낸다 — 쓰기 동작은 정의에 들 수 없다(``load`` 가 거절한다).
"""

from __future__ import annotations

import datetime
import itertools
import pathlib
import tomllib

import day_ledger
from day_ledger import BadLedger, day_of

KINDS = ("snapshot", "dated")
DAY_FORMATS = {"yyyymmdd": "%Y%m%d", "yyyy-mm-dd": "%Y-%m-%d"}   # 화면이 날짜 칸에 넣는 꼴 — 원장 정의의 dates.format
MAX_CHUNK = 31                                                   # 한 요청의 날 수 끝 — 운영 서버라 한 달을 넘겨 보내지 않는다
EMPTY_KEYS = ("", "None")                                        # 열쇠 읽기가 「없다」 대신 내는 값
KEY_FIELDS = ("service", "action", "dataset", "column", "param")  # [keys] 에 꼭 드는 칸
# 원장이 보내도 되는 「서비스&동작」 — 화면 파일에서 그 화면의 조회로 쓰인 것을 재어 하나씩 더한다. 동작 이름만으로는 못 가린다 — 같은 find ·
# init2 · wklyPlan 이 다른 화면에서는 표를 싣는 쓰기다(m310100010 의 find · p110100121 의 wklyPlan). 쓰기 낱말을 막는 목록은 쓰기 이름을 다
# 알 수 없어 열린 쪽이라, 읽기로 잰 짝만 받는 닫힌 쪽으로 가린다. 서비스 칸에 「&동작」을 덧붙인 꼴도 짝에 안 맞아 거절된다.
# 화면 파일 가름(xplatform.calls_of)이 쓰기로 보는 둘은 재어 읽기다 — 호출 이름이 조회 꼴이 아니어서 쓰기 쪽으로 기운 것이다:
#   p110100110 wkindtno  근무조 콤보를 바꾸면 부르는 번호 목록 읽기(IspCmbSftTeam) — 표를 안 싣고 확인을 안 묻는다 · 12-01 ~ 09 실물에서 번호만 냈다
#   m310100300 find      「Pallet별」 조회(IspSearchFind — 호출 이름을 변수로 지어 가름이 못 읽는다) — 표를 안 싣는다
READ_CALLS = frozenset({
    "b110100030-service&find", "b110100090-service&find", "b110200010-service&find", "b110200020-service&find",
    "b110200030-service&find", "b110200030pop-service&find", "b110200090-service&find", "b110200210-service&find",
    "c110100090-service&find", "c110300050-service&find", "m110100140-service&find1qty", "m310100120-service&find",
    "m310100130-service&find", "m310100300-service&find", "m310100580-service&find", "m310300010-service&find",
    "m310300020-service&find", "p110100010-service&find1", "p110100050-service&find", "p110100060-service&find",
    "p110100091-service&init2", "p110100091-service&wklyPlan", "p110100110-service&find", "p110100110-service&wkindtno",
})
REQUIRED = ("menu", "screen", "service", "action", "dataset")    # 원장 정의에 꼭 드는 칸


def load(path: pathlib.Path) -> dict:
    """원장 정의 — 이름 → 정의. 이름 · 갈래 · 칸 · 날짜 칸 · chunk 의 꼴이 틀리면 ``BadLedger``. 「서비스&동작」이 읽기로 잰 짝(``READ_CALLS``)이
    아니면 거절한다 — 이 손은 읽기만 보낸다."""
    try:
        with pathlib.Path(path).open("rb") as f:
            got = tomllib.load(f).get("ledger", {})
    except (OSError, tomllib.TOMLDecodeError) as exc:
        raise BadLedger(f"원장 정의 {pathlib.Path(path).name} 를 못 읽었다: {exc}") from exc
    for name, spec in got.items():
        day_ledger.named(name)
        if spec.get("kind") not in KINDS:
            raise BadLedger(f"원장 {name} 의 kind 는 {' · '.join(KINDS)} 가운데 하나다")
        if not all(spec.get(f) for f in REQUIRED):
            raise BadLedger(f"원장 {name} 에 {' · '.join(REQUIRED)} 가 다 있어야 한다")
        keys = spec.get("keys")
        if keys is not None and not all(keys.get(f) for f in KEY_FIELDS):
            raise BadLedger(f"원장 {name} 의 keys 에 {' · '.join(KEY_FIELDS)} 가 다 있어야 한다")
        for part in (spec, *([keys] if keys else [])):
            call = f"{part['service']}&{part['action']}"
            if call not in READ_CALLS:
                raise BadLedger(f"원장 {name} 의 {call} 은 읽기로 잰 호출이 아니다 — 원장은 읽기만 보낸다. 그 화면 파일에서 조회로 쓰인 것을 "
                                f"재고 mes_ledger.READ_CALLS 에 더한다")
        for each in (spec.get("each", {}), (keys or {}).get("each", {})):
            if any(not isinstance(v, list) for v in each.values()):
                raise BadLedger(f"원장 {name} 의 each 값은 값 목록([…])이다")
        if spec["kind"] == "dated":
            dates = spec.get("dates", {})
            if not dates.get("from") or not dates.get("to"):
                raise BadLedger(f"원장 {name} 은 dated 인데 dates.from · to 가 없다")
            if not dates.get("column") and spec.get("chunk", 1) != 1:
                raise BadLedger(f"원장 {name} 은 날 열이 없어 chunk = 1 이어야 한다")
            if not 1 <= spec.get("chunk", 1) <= MAX_CHUNK:
                raise BadLedger(f"원장 {name} 의 chunk 는 1 ~ {MAX_CHUNK} 날이다")
            if keys and keys.get("day") and spec.get("chunk", 1) != 1:
                raise BadLedger(f"원장 {name} 은 열쇠를 날마다 읽어(keys.day) chunk = 1 이어야 한다")
    return got


def to_fetch(spec: dict, first: str, last: str, today: str, have: set) -> list[str]:
    """받을 날 — snapshot 은 오늘 하루(그 날의 모습), dated 는 기간 안의 안 받은 날과 오늘부터 거슬러 ``again`` 날 안의 날. 오늘 뒤의 날은 뺀다."""
    if spec["kind"] == "snapshot":
        return [today]
    return day_ledger.to_fetch(first, last, today, have, spec.get("again", 0))


def combos(each: dict) -> list[dict]:
    """``[each]`` 의 값 목록들의 곱 — 조건 묶음 목록. 없으면 빈 묶음 하나."""
    names = list(each)
    return [dict(zip(names, vals)) for vals in itertools.product(*(each[n] for n in names))] or [{}]


def _day_as(day: str, spec: dict) -> str:
    """``YYYYMMDD`` → 화면이 날짜 칸에 넣는 꼴."""
    return datetime.datetime.strptime(day, "%Y%m%d").strftime(DAY_FORMATS[spec.get("dates", {}).get("format", "yyyymmdd")])


def _table(read, service: str, action: str, params: dict, dataset: str) -> dict:
    """읽기 하나의 표 — 답에 그 표가 없으면 ``BadLedger``(화면 서비스가 바뀌었다)."""
    got = read(f"{service}&{action}=1", params)
    table = got["datasets"].get(dataset)
    if table is None:
        raise BadLedger(f"답에 표 {dataset} 가 없다({service}&{action}) — 온 표: {', '.join(got['datasets']) or '없음'}")
    return table


def keys_of(read, spec: dict, day: str | None) -> list[str]:
    """열쇠 읽기(``[keys]``)가 낸 열쇠 — ``keys.each`` 의 묶음마다 보내 모은다(차례대로 · 겹침 없이). 그 날을 넣는 칸(``keys.day``)이 있으면 ``day``."""
    k = spec["keys"]
    out: dict[str, None] = {}
    for combo in combos(k.get("each", {})):
        params = {**k.get("params", {}), **combo, **({k["day"]: _day_as(day, spec)} if k.get("day") and day else {})}
        for row in _table(read, k["service"], k["action"], params, k["dataset"])["rows"]:
            key = str(row.get(k["column"]) or "").strip()
            if key not in EMPTY_KEYS:
                out[key] = None
    return list(out)


def pull(read, spec: dict, first: str, last: str) -> dict:
    """원장 하나의 ``first`` ~ ``last`` — ``{"columns", "types", "rows", "stray", "calls"}`` 이고 rows 의 줄마다 ``_day`` 가 든다. ``read(서비스,
    조건)`` 은 ``parse_answer`` 꼴을 내는 읽기다. 조건은 정의의 ``params`` 위에 ``each`` 의 묶음 · 열쇠 · 날짜 칸이 선다. ``each`` 의 조건이 줄에
    없는 열이면 그 값을 열로 더해 든다. 날은 snapshot 이 ``first``(받은 날), dated 는 날 열의 값 — 기간 밖 · 날로 안 읽히는 줄은 ``stray`` 다.
    묶음끼리 열이 다르면 ``BadLedger``."""
    dated = spec["kind"] == "dated"
    column = spec.get("dates", {}).get("column")
    if dated and not column and first != last:
        raise BadLedger(f"날 열이 없는 원장은 하루씩 받는다({spec['service']} · {first}~{last})")
    window = {spec["dates"]["from"]: _day_as(first, spec), spec["dates"]["to"]: _day_as(last, spec)} if dated else {}
    keys = keys_of(read, spec, first if dated else None) if spec.get("keys") else [None]
    cols, types, rows, stray, calls = None, None, [], [], 0
    for key, combo in itertools.product(keys, combos(spec.get("each", {}))):
        params = {**spec.get("params", {}), **combo, **window, **({spec["keys"]["param"]: key} if key is not None else {})}
        table = _table(read, spec["service"], spec["action"], params, spec["dataset"])
        calls += 1
        extra = [c for c in combo if c not in table["columns"]]
        if cols is None:
            cols, types = table["columns"] + extra, table["types"] + ["string"] * len(extra)
        elif table["columns"] + extra != cols:
            raise BadLedger(f"원장 {spec['service']} 의 묶음 {combo} 이 다른 열을 냈다 — 원장 정의의 each 를 다시 잰다")
        for row in table["rows"]:
            row = {**row, **{c: combo[c] for c in extra}}
            day = (day_of(row.get(column, "")) if column else first) if dated else first
            if day and first <= day <= last:
                rows.append({**row, "_day": day})
            else:
                stray.append(row)
    return {"columns": cols or [], "types": types or [], "rows": rows, "stray": stray, "calls": calls}
