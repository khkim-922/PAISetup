"""진 검사의 출력에서 원인 줄만 뽑는다 — 커밋 · 푸시 · 건넴 전 · 밤 판의 꼬리가 함께 부르는 손.

부르는 꼴: `gate_causes.py <검사 이름> <받아 둔 출력 파일>` — 「✖ 막은 검사: <이름>」 한 줄 뒤에 원인 줄을 낸다. 늘 0 으로 끝난다
(꼬리를 짓는 손이 문의 판정을 바꾸지 않는다).

원인 줄 — 표시 줄(`✗` · `✖` · `?` · `!` 로 여는 줄, `ERROR=` 가 든 줄)과 그 바로 아래 더 들여쓴 줄(걸린 파일 · 자리를 표시 줄
밑에 펼치는 검사가 있다), 그리고 출력 끝 두 줄(받아 둔 출력은 표준 출력과 오류 출력을 함께 담아 끝이 오류의 꼬리이기도 하다).
"""
import sys

MARKS = ("✗", "✖", "?", "!")


def _indent(line):
    return len(line) - len(line.lstrip())


def causes(lines):
    picked = []
    for i, line in enumerate(lines):
        if not (line.lstrip().startswith(MARKS) or "ERROR=" in line):
            continue
        picked.append(line)
        base = _indent(line)
        for nxt in lines[i + 1:]:
            if not nxt.strip() or _indent(nxt) <= base:
                break
            picked.append(nxt)
    selected = list(dict.fromkeys(picked + [line for line in lines[-2:] if line.strip()]))
    if selected:
        return selected
    # 표시 없이 글로 지는 검사 — 끝을 원인 삼아 낸다(출력을 통째로 다시 내지 않는다).
    return [line for line in lines[-4:] if line.strip()]


def main():
    if len(sys.argv) != 3:
        print("usage: gate_causes.py <check-name> <captured-output>", file=sys.stderr)
        return 2
    name, path = sys.argv[1:]
    try:
        with open(path, encoding="utf-8", errors="replace") as source:
            lines = source.read().splitlines()
    except OSError as exc:
        print(f"? 원인 출력을 읽지 못했다 — {exc}")
        return 0
    print(f"✖ 막은 검사: {name}")
    selected = causes(lines)
    if selected:
        for line in selected:
            print(line)
    else:
        print("? 검사가 원인 줄을 출력하지 않았다")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
