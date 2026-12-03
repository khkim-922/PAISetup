"""표본 — 갈래가 많은 함수 하나."""


def sort_out(kind: str, size: int) -> str:
    if kind == "a":
        out = "alpha"
    elif kind == "b":
        out = "beta"
    elif kind == "c":
        out = "gamma"
    elif kind == "d":
        out = "delta"
    elif kind == "e":
        out = "epsilon"
    elif kind == "f":
        out = "zeta"
    elif kind == "g":
        out = "eta"
    elif kind == "h":
        out = "theta"
    elif kind == "i":
        out = "iota"
    elif kind == "j":
        out = "kappa"
    elif kind == "k":
        out = "lambda"
    elif kind == "l":
        out = "mu"
    elif kind == "m":
        out = "nu"
    else:
        out = "other"
    if size > 10:
        out += "+"
    return out
