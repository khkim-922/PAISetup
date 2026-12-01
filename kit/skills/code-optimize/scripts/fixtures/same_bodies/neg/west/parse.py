"""표본 — 줄을 가르는 셈."""


def parse_line(line: str) -> tuple[str, int] | None:
    if not line.strip() or line.startswith("#"):
        return None
    name, _, value = line.partition("=")
    try:
        return name.strip(), int(value.strip())
    except ValueError:
        return name.strip(), -1
