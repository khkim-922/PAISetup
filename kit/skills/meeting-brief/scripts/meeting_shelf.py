"""회의 하나의 묶음을 사용자 폴더의 `meetings/<묶음 이름>/` 에 남기고 되읽는다 — 묶음의 이름, 거기 서는 파일의 이름, 함께 도는 손들이 묶음을 고치는 차례가 여기서 정해진다. 회사에 닿지 않는다."""

from __future__ import annotations

import contextlib
import hashlib
import pathlib
import re
from collections.abc import Iterator
from dataclasses import asdict, fields

import cli
import store as S
from meeting_bundle import Bundle
from meeting_find import Meeting, series
from meeting_sheet import BODY_MOST, FILE_MOST, sheet, whole_at
from meeting_sources import BEFORE, MAIL, MET, Source
from waited import held

SHELF, RECORD, SHEET, DRAFT = "meetings", "meeting.json", "자료.md", "회의 한 장.md"
AGAINST, TO_LAY = "맞댈 글.md", "앉힐 글.md"
MINUTES, MINUTES_TEXT, MINUTES_PAGE = "회의록", "회의록.md", "minutes.html"      # 스킬 meeting-minutes 가 그 회의의 회의록을 두는 폴더 · 점검을 지난 회의록의 글 · 그 메일 본문
ID = re.compile(r"^\d{8}-\d{4}-[0-9a-f]{6}$")


def id_of(m: Meeting) -> str:
    """묶음 이름 — 회의의 날과 시각, 제목의 짧은 해시."""
    return f"{re.sub(r'[^0-9]', '', m.start[:10])}-{m.start[11:].replace(':', '')}-{hashlib.sha256(series(m.title).encode('utf-8')).hexdigest()[:6]}"


def place_of(folder: pathlib.Path, key: str) -> pathlib.Path:
    """묶음의 자리."""
    return folder / SHELF / key


def load(folder: pathlib.Path, key: str) -> Bundle | None:
    """남겨 둔 묶음 — 없거나 꼴이 아니면 None."""
    try:
        got = S.read_json(place_of(folder, key) / RECORD) if ID.match(key) else None
        return None if got is None else Bundle(**{**known(Bundle, got), "meeting": Meeting(**got["meeting"]), "sources": [Source(**known(Source, s)) for s in got["sources"]]})
    except (S.Unreadable, TypeError, KeyError):
        return None


def known(kind: type, cells: dict) -> dict:
    """그 갈래가 아는 칸만 — 앞선 판이 남긴 묶음도 읽혀, 지어 둔 글이 댄 번호가 이어진다."""
    return {k: v for k, v in cells.items() if k in {f.name for f in fields(kind)}}


def save(folder: pathlib.Path, b: Bundle) -> pathlib.Path:
    """묶음의 기록 · 긴 글 · 자료 한 장을 적는다 — 한 장의 자리를 낸다."""
    place = place_of(folder, b.id)
    place.mkdir(parents=True, exist_ok=True)
    S.write_json(place / RECORD, asdict(b))
    write_whole(b, place)
    S.replace(place / SHEET, sheet(b, place).encode("utf-8"))
    return place / SHEET


def before(folder: pathlib.Path, past: list[Meeting]) -> Source | None:
    """정말 열린 지난 회의(`past`) 가운데 가장 가까운 것의 전에 지어 드린 한 장 — 때를 옮겨 안 열린 회의의 것은 지난번이 아니다."""
    last = next((p for x in past if (p := place_of(folder, id_of(x)) / DRAFT).is_file()), None)
    if last is None:
        return None
    return Source(f"{BEFORE}1", "지난번 한 장", last.read_text(encoding="utf-8-sig"), head="지난번 이 회의 전에 비서가 지어 드린 한 장 — 회의에서 정해진 것이 아니다")


def minuted(folder: pathlib.Path, past: list[Meeting]) -> list[Source]:
    """지난 회의들(`past`)의 회의록 — 참석자께 보낼 본문까지 선 것만 글로 있다."""
    held = [(x, place_of(folder, id_of(x)) / MINUTES) for x in past]
    return [Source(f"{MET}{n}", f"회의록 {int(x.start[5:7])}/{int(x.start[8:10])}", (at / MINUTES_TEXT).read_text(encoding="utf-8"), key=id_of(x), path=str(at / MINUTES_PAGE),
                   head=f"{x.start[:10]} 회의의 회의록 — AI 가 회의 전사로 지어 줄마다 근거가 된 말의 때와 사람을 달았다")
            for n, (x, at) in enumerate((r for r in held if (r[1] / MINUTES_TEXT).is_file()), 1)]


def write_whole(b: Bundle, place: pathlib.Path) -> None:
    """한 장에 다 못 싣는 긴 글을 따로 적는다."""
    for s in b.sources:
        if len(s.text) > (BODY_MOST if s.kind == MAIL else FILE_MOST):
            path = whole_at(place, s.id)
            path.parent.mkdir(parents=True, exist_ok=True)
            S.replace(path, s.text.encode("utf-8"))


def loaded(folder: pathlib.Path, key: str) -> Bundle:
    """그 이름의 묶음 — 없으면 멈춘다."""
    if (b := load(folder, key)) is None:
        raise cli.Stop(f"그런 묶음이 없다 — {key}", 2)
    return b


def turn_of(folder: pathlib.Path) -> pathlib.Path:
    """묶음을 고치는 차례의 잠금 — 함께 도는 손이 서로의 것을 덮지 않는다."""
    return folder / SHELF / "keep.lock"


@contextlib.contextmanager
def changing(folder: pathlib.Path, key: str) -> Iterator[Bundle]:
    """차례를 쥐고 읽은 지금의 묶음 — 고친 것을 쥔 채 남긴다."""
    with held(turn_of(folder)):
        b = loaded(folder, key)
        yield b
        save(folder, b)
