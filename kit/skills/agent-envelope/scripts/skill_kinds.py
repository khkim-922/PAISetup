"""고른 일의 성격(「메일」 · 「코드」 …)에 드는 스킬의 이름을 모은다 — 성격은 스킬마다 제 SKILL.md 머리말에 적어 둔 것이다.

    chosen(["메일", "문서", "norm-design"])   # ({스킬 이름들}, [어느 성격도 스킬도 아닌 말])
    told(path)                                # 그 SKILL.md 머리말의 칸 {이름: 낱낱} — 「 · 」 로 가른 것
    loaded(["메일"])                          # chosen 에 `COMMON` 을 더한 것 — 레인이 싣는 스킬
    menu()                                    # 고를 성격마다 한 줄 — 그 성격의 스킬들
    around(["코드", "-inhouse-app"])          # 고른 것을 성격별로, 그 곁에서 더 고를 것과 함께
    python -X utf8 -I skill_kinds.py [성격 …]  # 성격 없이 부르면 고를 것을, 대면 around 를 찍는다. 모르는 말이 있으면 고를 것과 함께 2

성격은 추천이고 넣고 빼는 것은 띄우는 쪽이 정한다 — 성격이나 스킬의 이름을 대면 들고, 앞에 「-」 를 붙이면 빠진다. 빼는 말만 대면 나머지가 다
든다. 수에 한도는 없고 고른 성격 가운데 하나라도 든 스킬은 다 든다. 스킬이 어느 일에 드나는 그 스킬 머리말의 `metadata` 아래 `work-kinds` 가, 함께 있어야 하는 스킬은 기대는 쪽의 `needs-skills` 가
정한다 — 여기에는 스킬 이름을 적지 않고, 성격은 늘 함께 싣는 `COMMON` 하나만 안다.
"""

from __future__ import annotations

import re
import sys
from collections.abc import Iterable
from pathlib import Path
from typing import NamedTuple

SKILLS = Path(__file__).resolve().parents[2]
TOLD = re.compile(r"^[ \t]+([\w-]+):[ \t]*(.+?)[ \t]*$", re.M)
SEP = "·"
DROP = "-"
COMMON = "공통"      # 어느 일에나 쓸 만한 스킬이 제 머리말에 적는 성격 — 레인은 빼지 않으면 늘 싣는다
NO_KIND = "성격을 안 적은 스킬(이름으로 고른다)"
UNKNOWN = "이런 성격도 스킬도 없다: {words}. 아래에서 고른다:"
WIDE = 8             # 곁의 성격이 이보다 많은 스킬을 들면 이름 대신 수만 보인다 — 일과 먼 것까지 줄줄이 서지 않게
PICKED, DROPPED, MORE, NEEDED = "실린다", "뺐다", "더 고를 것", "함께 있어야 해서"
HOW = f"일의 성격부터 고른다 — 이름만 대면 그 일에 함께 드는 것이 빠진다. 「{COMMON}」 은 늘 실린다. 안 실은 스킬은 받는 쪽이 못 쓰니 갈리면 싣는다. 더하려면 성격이나 스킬 이름을, 빼려면 앞에 「{DROP}」 를 붙여 「 {SEP} 」 로 잇는다"


class Told(NamedTuple):
    kinds: tuple[str, ...]
    needs: tuple[str, ...]


def told(path: Path) -> dict[str, tuple[str, ...]]:
    head = path.read_text(encoding="utf-8-sig", errors="replace").partition("\n---")[0]
    return {name: words(value) for name, value in TOLD.findall(head)}


def table(root: Path = SKILLS) -> dict[str, Told]:
    """스킬 이름 → 제 머리말에 적은 것. 안 적은 칸은 빈 것이다."""
    out = {}
    for path in sorted(root.glob("*/SKILL.md")):
        cells = told(path)
        out[path.parent.name] = Told(cells.get("work-kinds", ()), cells.get("needs-skills", ()))
    return out


def picks(name: str, told: Told, picked: Iterable[str]) -> bool:
    """고른 말(스킬의 이름이나 일의 성격)이 이 스킬을 짚나."""
    return not {name, *told.kinds}.isdisjoint(picked)


def words(text: str) -> tuple[str, ...]:
    return tuple(w for w in (one.strip() for one in text.split(SEP)) if w)


def chosen(picked: Iterable[str], root: Path = SKILLS) -> tuple[set[str], list[str]]:
    skills = table(root)
    add, drop = split(picked)
    known = {*skills, *(kind for told in skills.values() for kind in told.kinds)}
    out = {name for name, told in skills.items() if picks(name, told, drop)} - set(add)     # 이름으로 댄 스킬은 제 성격을 빼도 남는다
    names: set[str] = set()
    more = {name for name, told in skills.items() if picks(name, told, add) or drop and not add} - out
    while more:
        names |= more
        more = {need for name in more for need in skills[name].needs if need in skills} - names - set(drop)      # 성격째 뺀 것도 고른 스킬이 기대면 든다
    return names, [word for word in (*add, *drop) if word not in known]


def loaded(picked: Iterable[str], root: Path = SKILLS) -> tuple[set[str], list[str]]:
    """`chosen` 과 같되 고른 것이 있으면 `COMMON` 도 싣는다. 뺀 것은 안 싣는다."""
    picked = list(picked)
    names, unknown = chosen(picked, root)
    return (chosen([*picked, COMMON], root)[0] if split(picked)[0] else names), unknown


def split(picked: Iterable[str]) -> tuple[list[str], list[str]]:
    """고른 말 → (넣는 말, 빼는 말)."""
    picked = list(picked)
    return [w for w in picked if not w.startswith(DROP)], [w.removeprefix(DROP).strip() for w in picked if w.startswith(DROP)]


def around(picked: Iterable[str], root: Path = SKILLS) -> str:
    """고른 것을 성격별로, 그 곁에서 더 고를 것 — 실린 스킬이 함께 드는 다른 성격 — 과 함께."""
    picked = list(picked)
    skills, (add, drop), (names, _) = table(root), split(picked), loaded(picked, root)
    kinds = sorted({kind for told in skills.values() for kind in told.kinds}, key=lambda kind: (kind != COMMON, kind))

    def rows(wanted: Iterable[str], among: set[str]) -> list[str]:
        return [f"  {kind}: {', '.join(got)}" for kind in wanted if (got := [n for n, told in skills.items() if n in among and kind in told.kinds])]

    here = [kind for kind in kinds if kind in add or not add or kind == COMMON]
    shown = {n for n in names if set(here) & set(skills[n].kinds)}
    named, needed = sorted(names & set(add) - shown), sorted(names - shown - set(add))
    near = [kind for kind in kinds if kind not in here and any(kind in skills[n].kinds for n in names)]
    cut = sorted(n for n, told in skills.items() if n not in names and picks(n, told, drop))
    left = set(skills) - names - set(cut)
    count = {kind: sum(n in left and kind in told.kinds for n, told in skills.items()) for kind in near}
    more = [*rows([k for k in near if count[k] <= WIDE], left), *(f"  {k}: {count[k]}개 — 「{k}」 를 대면 보인다" for k in near if count[k] > WIDE)]
    return "\n".join([f"{PICKED}:", *rows(here, names), *([f"  {', '.join(named)}"] if named else []), *([f"  {NEEDED}: {', '.join(needed)}"] if needed else []),
                      *([f"{DROPPED}: {', '.join(cut)}"] if cut else []), *([f"{MORE}:", *more] if more else []), HOW])


def menu(root: Path = SKILLS) -> str:
    skills = table(root)
    kinds = sorted({kind for told in skills.values() for kind in told.kinds})
    rows = [f"{kind}: {', '.join(name for name, told in skills.items() if kind in told.kinds)}" for kind in kinds]
    bare = [name for name, told in skills.items() if not told.kinds]
    return "\n".join([*rows, *([f"{NO_KIND}: {', '.join(bare)}"] if bare else [])])


def main(argv: list[str]) -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    picked = [w for arg in argv for w in words(arg)]
    unknown = chosen(picked)[1]
    if unknown:
        print(UNKNOWN.format(words=", ".join(unknown)))
    print(around(picked) if picked and not unknown else f"{menu()}\n{HOW}")
    return 2 if unknown else 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
