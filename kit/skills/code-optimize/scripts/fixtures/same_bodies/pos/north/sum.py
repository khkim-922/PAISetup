"""표본 — 단위 north 의 합."""


def total(rows: list[dict]) -> dict:
    names = sorted({row.get("name", "none") for row in rows})
    out = {n: sum(r.get("size", 0) for r in rows if r.get("name", "none") == n) for n in names}
    return dict(sorted(out.items(), key=lambda kv: (kv[1], kv[0])))
