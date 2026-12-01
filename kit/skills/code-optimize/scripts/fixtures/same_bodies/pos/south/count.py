"""표본 — 단위 south 의 셈(이름만 다른 같은 몸)."""


def total(items: list[dict]) -> dict:
    out = {}
    for item in items:
        key = item.get("kind", "other")
        out[key] = out.get(key, 0) + item.get("count", 1)
    return dict(sorted(out.items(), key=lambda kv: (-kv[1], kv[0])))
