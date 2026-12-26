"""답이 건네는 엑셀에서 셈식의 값이 비어 있나를 본다 — 프로그램으로 지은 엑셀은 값이 안 저장돼, 엑셀로 열면 보여도 휴대폰의 미리 보기에서는 숫자 자리가 빈다. 고치지 않는다.

부르는 꼴::

    paths = blank_in(files)          # ``files`` 는 (자리, 보일 이름) — 셈식에 값이 없는 엑셀의 자리. 못 여는 것(회사 암호 문서 따위)은 안 든다
    FIX.format(files=…)              # 그 파일을 대화에 돌려줄 때의 말
    text = warned(said, paths)       # 한 번 돌려준 뒤에도 비어 있을 때 답에 붙이는 말
"""

from __future__ import annotations

import re
import zipfile
import zlib

BOOKS = (".xlsx", ".xlsm")
SHEET = re.compile(r"xl/worksheets/[^/]+\.xml")
CELL = re.compile(rb"<c\b([^>]*?)(?<!/)>(.*?)</c>", re.S)
VALUE = re.compile(rb"<v\b[^>]*>[^<]")
WORDS = re.compile(rb"""\bt=["']str["']""")          # 셈의 답이 글인 칸 — 빈 글도 답이다
FIX = ("(프로그램이 붙인 줄이다. 방금 적은 답은 아직 방에 안 올렸다. 아래 엑셀은 셈식만 있고 값이 저장되지 않아, 휴대폰에서 열면 숫자 자리가 비어 보인다.\n{files}\n"
       "이 PC 의 엑셀로 열어 다시 계산해 저장하는 따위로 값이 든 파일로 바꾸고, 값이 맞는지 본 뒤, 방에 올릴 답을 파일 줄까지 통째로 다시 적는다. "
       "이 일은 답에서 말하지 않는다.)")
WARNED = "\n\n이 엑셀은 휴대폰의 미리 보기에서 숫자가 비어 보일 수 있습니다. PC 의 엑셀에서 여시면 보입니다."


def blank_in(files: list[tuple[str, str]]) -> list[str]:
    return [path for path, _ in files if path.lower().endswith(BOOKS) and _blank(path)]


def _blank(path: str) -> bool:
    try:
        with zipfile.ZipFile(path) as book:
            return any(b"<f" in body and not VALUE.search(body) and not WORDS.search(head)
                       for name in book.namelist() if SHEET.fullmatch(name) for head, body in CELL.findall(book.read(name)))
    except (OSError, zipfile.BadZipFile, zlib.error, NotImplementedError, RuntimeError, KeyError):
        return False


def warned(said: str, blank: list[str]) -> str:
    return said + WARNED if blank else said
