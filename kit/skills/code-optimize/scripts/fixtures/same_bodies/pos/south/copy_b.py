"""표본 — 줄 나누기(주석만 다른 사본)."""
# 곁말 하나


def rows_of(text: str, width: int) -> list[str]:
    words, line, out = text.split(), [], []
    for word in words:
        if sum(len(w) + 1 for w in line) + len(word) > width:
            out.append(" ".join(line))
            line = []
        line.append(word)
    if line:
        out.append(" ".join(line))
    return out
