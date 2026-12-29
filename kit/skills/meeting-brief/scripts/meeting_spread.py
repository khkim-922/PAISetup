"""묶음에서 번호로 짚은 자료 하나를 편다 — 제목만 본 메일은 글과 첨부까지, 미뤄 둔 첨부와 문서는 그 문서를 연다. 못 편 까닭은 그 자료에 남는다."""

from __future__ import annotations

import pathlib

import meeting_sources as MS
from mail_lines import Row
from meeting_bundle import Bundle
from senders import name_of


def fetch(folder: pathlib.Path, place: pathlib.Path, b: Bundle, s: MS.Source) -> None:
    """아직 안 받은 첨부 하나 — 그것이 붙어 온 메일의 첨부를 다 받아 제 번호에 채운다. 메일을 못 읽었으면 까닭이 남고, 다시 부르면 다시 받는다."""
    got = MS.letters([b.of(s.of).key])[0]
    if isinstance(got, str):
        s.lost = got
    else:
        b.attach(s.of, MS.attachments(folder, place, [(b.of(s.of), got)]))


def spread(folder: pathlib.Path, place: pathlib.Path, b: Bundle, s: MS.Source) -> list[MS.Source]:
    """자료 하나를 편다 — 제목만 본 메일이면 글과 거기 붙은 첨부까지 함께 낸다."""
    if s.kind == MS.MAIL and not s.text:
        return read_mail(folder, place, b, s)
    if s.kind == MS.FILE and not (s.text or s.key or s.path):     # 이름만 대어 뒀거나 받다 못 받은 첨부
        fetch(folder, place, b, s)
    if s.shut():
        MS.open_slow(place, s)
    return [s]


def read_mail(folder: pathlib.Path, place: pathlib.Path, b: Bundle, s: MS.Source) -> list[MS.Source]:
    """제목만 본 메일의 글을 제 번호에 채우고 첨부를 받는다 — (그 메일, 첨부들). 못 읽었으면 까닭이 남는다."""
    got = MS.letters([s.key])[0]
    if isinstance(got, str):
        s.lost = got
        return [s]
    row = Row(s.key, got.at[:10], s.who or name_of(got.sender), got.title, not got.sender, False, bool(got.files))
    vars(s).update({**vars(MS.mail_source(s.id, got, row, MS.aim_of(b.meeting, b.me.get("name", "")))), "early": s.early})
    return [s, *b.attach(s.id, MS.attachments(folder, place, [(s, got)]))]
