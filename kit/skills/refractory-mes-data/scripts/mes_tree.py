"""MES 메뉴 나무 — 이 계정이 닿는 메뉴 전부(최상위 › 가운데 › 화면)를 화면마다 화면 번호 · 화면 파일 · 서버 호출의 읽기 · 쓰기와 함께
글 한 장(``references/MES_MENU.md``)으로 짓는다. 화면을 원장 · 지금 읽기로 키울지의 가름은 사람이 적는 ``mes_marks.toml`` 이 들고, 이 글은
그 가름을 화면 줄에 붙여 싣는다.

부르는 꼴::

    calls = {screen: calls_by_kind(text), …}             # 화면 파일의 글(곁간 — 형제 스킬 refractory-qm-data 의 form_cache)마다 읽기 · 쓰기 호출
    marks = load_marks(path, set(calls))                 # 사람이 적은 가름 — 꼴이 틀리면 BadMarks
    doc = render(menu_rows, calls, marks, fingers)       # 마크다운 한 장

망에 닿지 않고, 읽는 파일은 가름(``mes_marks.toml``) 하나다 — 화면 파일은 부르는 쪽(``mes_book.do_tree``)이 곁간에서 읽어 글로 넘긴다.
``xplatform`` 은 형제 스킬 refractory-qm-data 의 조각이라 ``mes.py`` 가 세운 ``sys.path``(``mes.QM_SCRIPTS``)로 실린다.
"""

from __future__ import annotations

import pathlib
import tomllib
from collections import Counter

import xplatform

MARK_WORDS = {         # 화면의 가름 — 낱말 하나가 뜻 하나다
    "mes-only": "MES 에만 있다",
    "live": "지금 상태를 읽는다",
    "in-sap": "SAP 에 이미 있다",
    "write-only": "쓰기 화면이다",
    "not-relevant": "MES 추출과 상관없다",
    "unverified": "SAP 에 있는지 안 쟀다",
}
BUILT = ("mes-only", "live")   # 손가락으로 지은 가름 — 나머지는 나무에 싣고 짓지 않는다


class BadMarks(Exception):
    """``mes_marks.toml`` 의 꼴이 틀렸다 — 모르는 가름 · 메뉴에 없는 화면 · 까닭 없는 줄."""


def calls_by_kind(text: str) -> dict:
    """화면 파일의 서버 호출을 읽기 · 쓰기로 — {"read": ["<서비스>&<동작>", …], "write": […]}. 동작을 못 읽은 호출은 「?」 다."""
    out: dict[str, set] = {"read": set(), "write": set()}
    for c in xplatform.calls_of(text):
        for action in c["actions"] or ["?"]:
            out[c["kind"]].add(f"{c['service'] or '?'}&{action}")
    return {k: sorted(v) for k, v in out.items()}


def load_marks(path: pathlib.Path, screens: set) -> dict:
    """사람이 적은 가름 — 화면 번호 → {mark, why, sap}. 모르는 가름 · 메뉴에 없는 화면 · 까닭 없는 줄은 ``BadMarks``."""
    try:
        with path.open("rb") as f:
            got = tomllib.load(f).get("screen", {})
    except (OSError, tomllib.TOMLDecodeError) as exc:
        raise BadMarks(f"화면 가름 {path.name} 를 못 읽었다: {exc}") from exc
    for screen, m in got.items():
        if m.get("mark") not in MARK_WORDS:
            raise BadMarks(f"화면 {screen} 의 가름 {m.get('mark')!r} 는 {' · '.join(MARK_WORDS)} 가운데 하나다")
        if not m.get("why"):
            raise BadMarks(f"화면 {screen} 의 가름에 까닭(why)이 없다")
        if screen not in screens:
            raise BadMarks(f"화면 {screen} 이 메뉴에 없다 — 이름이 바뀌었거나 이 계정이 못 닿는다")
    return got


def _cell(text: str) -> str:
    return text.replace("|", "\\|").replace("\n", " ")


def _short(screen: str, calls: list) -> str:
    """호출 목록을 짧게 — 그 화면 서비스의 동작은 동작 이름만, 남의 서비스는 「서비스&동작」 그대로."""
    return " ".join(c.split("&", 1)[1] if c.startswith(f"{screen}&") else c for c in calls)


HEAD = """# MES 메뉴 나무

이 계정(내화물 MES · `pn.poscochemical.com`)이 닿는 메뉴 전부다 — 화면마다 화면 번호 · 화면 파일과, 화면 파일이 부르는 서버 호출을 읽기 ·
쓰기로 가른 것(`calls_of` — 표를 싣거나 · 확인을 묻거나 · 이름이 조회 꼴이 아니면 쓰기)이 든다. 동작 이름을 변수로 지은 조회는 쓰기로
기운다(모르면 쓰기 쪽이다) — 그런 화면의 조회를 원장으로 받으려면 화면 파일에서 조회로 쓰인 것을 재어 그 「서비스&동작」을
`scripts/mes_ledger.py` 의 `READ_CALLS` 에 더하고 `mes_ledgers.toml` 에 정의를 적는다(그 짝이 없으면 정의를 거절한다). 가름과 그 까닭은 사람이
`scripts/mes_marks.toml` 에 적고, 이 글은 `mes.py tree` 가 메뉴 표 · 화면 파일 · 그 가름 · 원장 정의에서 짓는다 — 손으로 고치지 않는다.
"""


def render(rows: list, calls: dict, marks: dict, fingers: dict) -> str:
    """메뉴 나무 한 장 — 머리(최상위 메뉴마다 화면 수 · 읽기만인 화면 · 쓰기가 있는 화면 · 가름별 수) · 화면 줄(경로 · 번호 · 파일 · 읽기 ·
    쓰기 · 가름 · 까닭 · 손가락). ``rows`` 는 메뉴 표(``menu_rows``), ``calls`` 는 화면 번호 → ``calls_by_kind``, ``fingers`` 는 화면 번호 → 그
    화면을 읽는 원장 · 지금 읽기 이름 목록이다."""
    screens = [r for r in rows if r["file"]]
    tops: dict[str, Counter] = {}
    for r in screens:
        c = tops.setdefault(r["path"].split(" > ")[0], Counter())
        kinds = calls[r["screen"]]
        c["screens"] += 1
        c["write"] += bool(kinds["write"])
        c["read-only"] += bool(kinds["read"]) and not kinds["write"]
        c[marks.get(r["screen"], {}).get("mark", "unmarked")] += 1
    names = [*MARK_WORDS, "unmarked"]
    out = [HEAD, "## 메뉴마다", "", "| 최상위 메뉴 | 화면 | 읽기만 | 쓰기 있음 | " + " | ".join(names) + " |",
           "|---|---:|---:|---:|" + "---:|" * len(names)]
    total: Counter = Counter()
    for top, c in tops.items():
        total.update(c)
        out.append(f"| {top} | {c['screens']} | {c['read-only']} | {c['write']} | " + " | ".join(str(c[k]) for k in names) + " |")
    out.append(f"| 합 | {total['screens']} | {total['read-only']} | {total['write']} | " + " | ".join(str(total[k]) for k in names) + " |")
    out += ["", "가름 — " + " · ".join(f"`{k}` {v}" for k, v in MARK_WORDS.items()) + " · `unmarked` 아직 안 가름. "
            f"{' · '.join(f'`{k}`' for k in BUILT)} 만 손가락(원장 · 지금 읽기)으로 짓는다.", "", "## 화면", ""]
    for top in tops:
        out += [f"### {top}", "", "| 경로 | 화면 · 파일 | 읽기 | 쓰기 | 가름 | 까닭 | 손가락 |", "|---|---|---|---|---|---|---|"]
        for r in screens:
            if r["path"].split(" > ")[0] != top:
                continue
            c, m = calls[r["screen"]], marks.get(r["screen"], {})
            why = m.get("why", "") + (f" (SAP: {m['sap']})" if m.get("sap") else "")
            out.append(f"| {_cell(' › '.join(r['path'].split(' > ')[1:]))} | `{r['screen']}` `{r['file']}` | {_short(r['screen'], c['read'])} | "
                       f"{_short(r['screen'], c['write'])} | {m.get('mark', '')} | {_cell(why)} | "
                       f"{' · '.join(f'`{x}`' for x in fingers.get(r['screen'], []))} |")
        out.append("")
    return "\n".join(out).rstrip() + "\n"
