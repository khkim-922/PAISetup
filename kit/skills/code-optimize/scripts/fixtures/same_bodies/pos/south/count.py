"""표본 — 단위 south 의 셈(north 와 같은 이름 · 같은 몸 · jscpd 문턱 밑)."""

UNIT = "south"


def tally(items: list[dict]) -> dict:
    kinds = sorted({item.get("kind", "other") for item in items})
    out = {k: sum(i.get("count", 1) for i in items if i.get("kind", "other") == k) for k in kinds}
    return dict(sorted(out.items(), key=lambda kv: (-kv[1], kv[0])))
