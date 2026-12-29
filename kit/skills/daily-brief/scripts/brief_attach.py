"""답장 · 전달 · 새 메일에 무엇을 붙이나를 보고 글의 「붙임」 칸에서 읽는다 — 받은 메일의 첨부와 문서함 문서 두 가지만 붙일 수 있고, 링크 꼴이 아닌 글이 섞이면 칸 전체를 안 읽는다. 꼴의 원본은 `task_kinds.py` 다.

붙일 것 하나는 링크 하나다 — 메일함에 이미 있는 첨부는 「[첨부 이름](mail:<그 메일 번호>)」, 문서함의 문서는 「[문서 이름](doc:<문서함 열쇠>)」. 이름은 손이 낸 그대로다.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from brief_inline import LABEL, UNID_HEX, listed, plain

DOC_KEY = r"[0-9A-Fa-f]{16}"                    # 문서함의 문서 열쇠 — 형제 스킬 company-mail 의 `--attach-ecm` 이 받는 꼴
FILE_ENTRY = re.compile(rf"\[(?P<name>{LABEL}+)\]\((?:mail:(?P<mail>{UNID_HEX})|doc:(?P<doc>{DOC_KEY}))\)")


@dataclass(frozen=True)
class File:
    """붙일 것 하나 — 이름과, 그것이 붙어 온 메일의 번호(대문자) 또는 문서함의 열쇠(소문자)."""
    name: str
    mail: str = ""
    doc: str = ""

    @property
    def ref(self) -> str:
        """카드에서 뺄 때 이 하나를 가리키는 이름."""
        return self.doc or f"{self.mail}/{self.name}"

    def cell(self) -> str:
        """칸에 적는 꼴."""
        return f"[{self.name}](" + (f"doc:{self.doc}" if self.doc else f"mail:{self.mail}") + ")"


def files_in(value: str) -> list[File] | None:
    """붙일 것의 칸 → 적힌 차례의 `File` 들. 꼴이 아니면 None."""
    got = listed(value, FILE_ENTRY)
    return [File(" ".join(plain(m["name"]).split()), (m["mail"] or "").upper(), (m["doc"] or "").lower()) for m in got] if got else None
