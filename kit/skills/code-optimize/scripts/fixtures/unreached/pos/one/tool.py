"""표본 — 닿지 않는 정의를 든 손."""


class Box:
    def used(self) -> int:
        return 1

    def never(self) -> int:
        return 2


def orphan() -> int:
    return 3


def only_tested() -> int:
    return 4


def main() -> int:
    return Box().used()


if __name__ == "__main__":
    raise SystemExit(main())
