"""회의에 모이는 분과 메일을 보낸 분의 직책 · 부서를 주소록에서 찾아 묶음에 적는다 — 짓는 쪽이 누구인지를 짐작하지 않게 한다. 못 찾은 분은 이름만으로 선다."""

from __future__ import annotations

import contextlib

import cli
from company import identities, title_of
from meeting_bundle import Bundle
from meeting_find import Meeting
from meeting_sources import Source


def met_people(meetings: list[Meeting], own: dict) -> dict[str, str]:
    """모이는 분들과 사용자의 주소 → 이름."""
    return {p["email"].casefold(): p["name"] for m in meetings for p in m.people if p.get("email")} | ({own["email"].casefold(): own["name"]} if own.get("email") else {})


def senders(sources: list[Source]) -> dict[str, str]:
    """글까지 읽은 메일을 보낸 분들의 주소 → 이름 — 부르신 분은 예약에 주소가 안 와 여기서 선다."""
    return {s.address: s.who for s in sources if s.address and s.who}


def seated(b: Bundle, people: dict[str, str]) -> None:
    """그분들(주소 → 이름)의 직책과 부서를 주소록에서 한 번에 찾아 묶음에 더한다 — 짓는 쪽이 누구인지를 짐작하지 않게. 못 찾은 분은 이름만으로 선다."""
    asked = {a: name for a, name in people.items() if name not in b.called}
    with contextlib.suppress(cli.Stop):
        got = identities(list(asked)) if asked else {}
        for a, name in asked.items():                # 모이는 분이 앞선다 — 이름이 같은 다른 분의 직책이 덮지 않는다
            if (one := got.get(a)) and name not in b.called:
                b.called[name], b.depts[name] = f"{name} {title_of(one)}".strip(), str(one.get("dept") or "")
