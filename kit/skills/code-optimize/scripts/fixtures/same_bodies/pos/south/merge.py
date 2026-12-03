"""표본 — 단위 south 의 합치기(north 와 같은 이름 · 같은 긴 몸)."""


def merge(left: dict, right: dict) -> dict:
    out = dict(left)
    for key, value in right.items():
        if key in out and isinstance(out[key], dict) and isinstance(value, dict):
            out[key] = merge(out[key], value)
        elif key in out and isinstance(out[key], list) and isinstance(value, list):
            out[key] = out[key] + [v for v in value if v not in out[key]]
        else:
            out[key] = value
    return out
