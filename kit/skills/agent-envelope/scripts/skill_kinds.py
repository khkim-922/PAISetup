"""고른 일의 성격(「메일」 · 「코드」 …)에 드는 스킬의 이름을 모은다 — 성격은 스킬마다 제 SKILL.md 머리말에 적어 둔 것이다.

    chosen(["메일", "문서", "norm-design"])   # ({스킬 이름들}, [어느 성격도 스킬도 아닌 말])
    told(path)                                # 그 SKILL.md 머리말의 칸 {이름: 낱낱} — 「 · 」 로 가른 것
    menu()                                    # 고를 성격마다 한 줄 — 그 성격의 스킬들
    python -X utf8 -I skill_kinds.py [성격 …]  # 성격 없이 부르면 고를 것을, 대면 실릴 스킬을 찍는다. 모르는 말이 있으면 고를 것과 함께 2

무슨 일인지는 띄우는 쪽이 고르고 어느 스킬인지는 여기서 정해진다. 수에 한도는 없고 고른 성격 가운데 하나라도 든 스킬은 다 든다. 스킬의 이름도
성격처럼 댈 수 있다. 스킬이 어느 일에 드나는 그 스킬 머리말의 `metadata` 아래 `work-kinds` 가, 함께 있어야 하는 스킬은 기대는 쪽의 `needs-skills` 가
정한다 — 여기에는 스킬 이름도 성격도 적지 않는다.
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
NO_KIND = "성격을 안 적은 스킬(이름으로 고른다)"
UNKNOWN = "이런 성격도 스킬도 없다: {words}. 아래에서 고른다:"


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
    skills, picked = table(root), list(picked)
    known = {*skills, *(kind for told in skills.values() for kind in told.kinds)}
    names: set[str] = set()
    more = {name for name, told in skills.items() if picks(name, told, picked)}
    while more:
        names |= more
        more = {need for name in more for need in skills[name].needs if need in skills} - names
    return names, [word for word in picked if word not in known]


def menu(root: Path = SKILLS) -> str:
    skills = table(root)
    kinds = sorted({kind for told in skills.values() for kind in told.kinds})
    rows = [f"{kind}: {', '.join(name for name, told in skills.items() if kind in told.kinds)}" for kind in kinds]
    bare = [name for name, told in skills.items() if not told.kinds]
    return "\n".join([*rows, *([f"{NO_KIND}: {', '.join(bare)}"] if bare else [])])


def main(argv: list[str]) -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    names, unknown = chosen(w for arg in argv for w in words(arg))
    if unknown:
        print(UNKNOWN.format(words=", ".join(unknown)))
    print("\n".join(sorted(names)) if argv and not unknown else menu())
    return 2 if unknown else 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
