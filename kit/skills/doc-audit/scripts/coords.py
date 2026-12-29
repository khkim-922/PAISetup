"""문서가 가리키는 좌표(링크 · 코드 스팬 경로 · 박힌 수치 · 번호 참조)를 훑는다 — 읽기만 한다.

    python -X utf8 -I coords.py links [<뿌리>]      # 기본 뿌리는 .
    python -X utf8 -I coords.py spans <문서…>
    python -X utf8 -I coords.py numbers <문서…>
    python -X utf8 -I coords.py refs <문서>

내는 것(표준 출력):
  links   — 뿌리 아래 ``*.md`` 의 상대 링크 가운데 없는 것을 ``MISS <파일>:<줄> -> <대상>`` 으로. 바깥 URL · mailto · 빈 대상은
            건너뛰고 ``#조각`` 은 떼며, 코드 울타리 · 줄 안 코드 스팬 안의 ``](`` 는 링크가 아니라 건너뛴다. 뿌리 아래에서
            ``.git`` 이 든 폴더(곁 체크아웃 — 남의 나무의 문서)와 ``node_modules`` 는 들어가지 않는다. 끝 줄에 MISS 수와
            건너뛴 바깥 URL 수 · 안 잰 것(목차 앵커 · 마크다운 구조)을 낸다
  spans   — 경로 모양 코드 스팬(``/`` 가 들거나 ``/`` 로 끝나거나 2~4 글자 확장자로 끝난다) 가운데 현재 폴더 기준으로 없는 것을
            ``MISS <파일>:<줄> -> <경로>`` 로. 끝 줄에 경로 모양이 아닌 식별자 모양 스팬의 건수(서로 다른 것)와 견본을 내
            안 잰 것을 드러낸다(없으면 ``식별자 모양은 없다``)
  numbers — 박힌 수치(``12개``)와 날짜(``2026-12``)가 든 줄을 ``<파일>:<줄>: <줄 글>`` 로
  refs    — 번호 참조(``3번`` · ``§2`` · ``항목 4`` 따위)가 든 줄을 ``<파일>:<줄>: <줄 글>`` 로
            numbers · refs 는 끝 줄에 걸린 줄의 수와 본 꼴 · 안 본 꼴을 낸다
  links · spans 는 MISS 가 하나라도 있으면 마지막 줄 ``다음: …`` 이 MISS 를 가르는 법을 댄다
종료 — 0 훑었다(찾은 것은 오류가 아니다) · 2 부분 명령이나 인자가 틀렸다 · 없는 뿌리나 못 읽는 문서가 있다
(표준 오류에 ``<준 인자>: …`` 한 줄, 표준 출력은 비운다).
"""
from __future__ import annotations

import argparse
import os
import re
import sys
import urllib.parse

EXIT_OK, EXIT_ARGS = 0, 2
SKIP_DIRS = (".git", "node_modules")
LINK = re.compile(r"\]\(([^)]+)\)")
LINK_DEST = re.compile(r"""^\s*(?:<([^>]*)>|(.*?))(?:\s+(?:"[^"]*"|'[^']*'))?\s*$""")   # 꺾쇠로 싼 대상 · 뒤에 붙인 제목
FENCE = re.compile(r"^\s*(```|~~~)")
SPAN = re.compile(r"`([^`\n]+)`")
PATH_CHARS = re.compile(r"^[\w./-]+$")   # 한글 경로도 든다
EXT_END = re.compile(r"\.[a-z][a-z0-9]{1,3}$")   # .ps1 처럼 숫자가 든 것까지
IDENT_SHAPES = (
    re.compile(r"_"),
    re.compile(r"\w\.\w"),
    re.compile(r"\(\)"),
    re.compile(r"^[#.]"),
    re.compile(r"[a-z][A-Z]"),
)
NUMBER_PATTERNS = (
    re.compile(r"[0-9]+(장|개|건|종|줄)"),
    re.compile(r"20[0-9]{2}-[0-9]{2}(-[0-9]{2})?( 기준| 현재)?"),
)
LOOKED_NUMBERS = "본 꼴은 숫자 + 장 · 개 · 건 · 종 · 줄과 2026-12 꼴의 날짜뿐이다. 명 · % · 곳 · 초 같은 다른 단위와 한글로 적은 수는 안 봤다 — 문서를 읽으며 따로 가른다"
LOOKED_REFS = "본 꼴은 「3번 · 3부터 · 3단계 · §3 · 항목 3」뿐이다. 「표 3 · 3장 · 결정 0012」 같은 다른 꼴은 안 봤다 — 문서를 읽으며 따로 가른다"
REF_PATTERN = re.compile(r"[0-9]번|[0-9]부터|[0-9]단계|§[0-9]|항목 [0-9]")
SAMPLE_COUNT = 3
LONG_PATH_PREFIX = "\\\\?\\"
SKIPPED_LINK_PREFIXES = ("http", "mailto:")
NO_IDENTS = "식별자 모양은 없다"
MISS_NEXT = (
    "다음: MISS 마다 가른다 — 옮겼다 → 새 경로로 고친다 · 지웠다 → 가리키던 문장을 걷는다 · "
    "애초에 없었다 → 좌표가 아니라 미결로 표시한다"
)


class UnreadableArgument(Exception):
    """인자로 받은 뿌리나 문서를 못 연다 — ``<준 인자>: <까닭>`` 으로 알리고 종료 2 로 끝낸다."""

    def __init__(self, argument: str, reason: str) -> None:
        super().__init__(f"{argument}: {reason}")


def fs_path(path: str) -> str:
    """윈도에서 260 자를 넘는 경로도 열리게 긴 경로 접두를 붙인다 — 없으면 긴 문서 이름이 열리지 않아 훑기가 죽는다."""
    return LONG_PATH_PREFIX + os.path.abspath(path) if os.name == "nt" else path


def path_exists(path: str) -> bool:
    return os.path.exists(fs_path(path))


def read_lines(path: str) -> list[str]:
    # 줄 번호는 \n 으로만 센다 — splitlines 와 보편 개행(홀로 선 \r)은 번호를 어긋내 grep -n 과 달라진다
    with open(fs_path(path), encoding="utf-8", errors="replace", newline="") as handle:
        return [line.removesuffix("\r") for line in handle.read().split("\n")]


def read_docs(paths: list[str]) -> list[tuple[str, list[str]]]:
    """문서를 모두 먼저 읽는다 — 하나라도 못 열면 아무것도 찍기 전에 끝낸다."""
    docs = []
    for path in paths:
        try:
            docs.append((path, read_lines(path)))
        except OSError:
            raise UnreadableArgument(path, "못 읽었다") from None
    return docs


def is_path_shaped(span: str) -> bool:
    if not PATH_CHARS.match(span):
        return False
    return "/" in span or bool(EXT_END.search(span))


def is_ident_shaped(span: str) -> bool:
    return any(shape.search(span) for shape in IDENT_SHAPES)


def markdown_files(root: str) -> list[str]:
    found = []
    for folder, dirs, files in os.walk(root):
        dirs[:] = sorted(
            d for d in dirs
            if d not in SKIP_DIRS and not os.path.lexists(os.path.join(folder, d, ".git"))
        )
        found.extend(os.path.join(folder, f) for f in sorted(files) if f.endswith(".md"))
    return found


def link_targets(path: str) -> list[tuple[int, str]]:
    """울타리 밖 줄에서 줄 안 코드 스팬 밖에 선 링크의 대상을 (줄 번호, 조각 뗀 대상)으로 낸다 — 바깥 URL 도 들고, 빈 대상은 뺀다."""
    targets, in_fence = [], False
    for number, line in enumerate(read_lines(path), 1):
        if FENCE.match(line):
            in_fence = not in_fence
            continue
        if in_fence:
            continue
        spans = [match.span() for match in SPAN.finditer(line)]
        for match in LINK.finditer(line):
            if any(start <= match.start() < end for start, end in spans):
                continue
            dest = LINK_DEST.match(match.group(1))
            target = (dest[1] or dest[2] or "").split("#", 1)[0]
            if target:
                targets.append((number, target))
    return targets


def cmd_links(args: argparse.Namespace) -> None:
    if not os.path.isdir(fs_path(args.root)):
        raise UnreadableArgument(args.root, "그런 폴더가 없다")
    missing = external = 0
    for path in markdown_files(args.root):
        folder = os.path.dirname(path)
        for number, target in link_targets(path):
            if target.startswith(SKIPPED_LINK_PREFIXES):
                external += 1
            elif not any(path_exists(os.path.join(folder, t)) for t in (target, urllib.parse.unquote(target))):
                missing += 1
                print(f"MISS {path}:{number} -> {target}")
    print(
        f"상대 링크 MISS {missing} 건 · 바깥 URL {external} 건 · 목차 앵커 · 마크다운 구조는 "
        "안 쟀다 — 판정 옆에 「안 쟀다」로 적는다"
    )
    if missing:
        print(MISS_NEXT)


def cmd_spans(args: argparse.Namespace) -> None:
    idents: list[str] = []
    missing = 0
    for path, lines in read_docs(args.docs):
        for number, line in enumerate(lines, 1):
            for span in SPAN.findall(line):
                if is_path_shaped(span):
                    if not path_exists(span):
                        missing += 1
                        print(f"MISS {path}:{number} -> {span}")
                elif is_ident_shaped(span) and span not in idents:
                    idents.append(span)
    if idents:
        print(f"식별자 모양 {len(idents)} 건은 안 쟀다 — 견본: {', '.join(idents[:SAMPLE_COUNT])}")
    else:
        print(NO_IDENTS)
    if missing:
        print(MISS_NEXT)


def print_matching_lines(docs: list[str], patterns: tuple[re.Pattern, ...], looked: str) -> None:
    found = 0
    for path, lines in read_docs(docs):
        for number, line in enumerate(lines, 1):
            if any(pattern.search(line) for pattern in patterns):
                found += 1
                print(f"{path}:{number}: {line}")
    print(f"걸린 줄 {found} — {looked}")


def cmd_numbers(args: argparse.Namespace) -> None:
    print_matching_lines(args.docs, NUMBER_PATTERNS, LOOKED_NUMBERS)


def cmd_refs(args: argparse.Namespace) -> None:
    print_matching_lines([args.doc], (REF_PATTERN,), LOOKED_REFS)


def parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="coords.py", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    sub = parser.add_subparsers(dest="command", required=True)
    links = sub.add_parser("links")
    links.add_argument("root", nargs="?", default=".")
    links.set_defaults(run=cmd_links)
    for name, run in (("spans", cmd_spans), ("numbers", cmd_numbers)):
        one = sub.add_parser(name)
        one.add_argument("docs", nargs="+")
        one.set_defaults(run=run)
    refs = sub.add_parser("refs")
    refs.add_argument("doc")
    refs.set_defaults(run=cmd_refs)
    return parser


def main() -> int:
    args = parser().parse_args()
    try:
        args.run(args)
    except UnreadableArgument as error:
        print(error, file=sys.stderr)
        return EXIT_ARGS
    return EXIT_OK


if __name__ == "__main__":
    sys.exit(main())
