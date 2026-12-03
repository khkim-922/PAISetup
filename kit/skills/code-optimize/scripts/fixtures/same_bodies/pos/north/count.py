"""표본 — 단위 north 의 셈."""

UNIT = "north"


def tally(items: list[dict]) -> dict:
    kinds = sorted({item.get("kind", "other") for item in items})
    out = {k: sum(i.get("count", 1) for i in items if i.get("kind", "other") == k) for k in kinds}
    return dict(sorted(out.items(), key=lambda kv: (-kv[1], kv[0])))
