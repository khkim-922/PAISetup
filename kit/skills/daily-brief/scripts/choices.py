"""비서가 어디까지 하나 — 사람이 고르신 기능들(`FEATURES`)과 이메일 보고의 차례(`WAYS`)를 사용자 폴더의 파일 하나에서 읽고 쓰는 한 자리. 켜는 대화 ·
대화의 `prefs.py choose` · 보고 창의 「보고 맞추기」가 이 값 하나를 바꾸고, 다음 보고부터 따른다. 나중의 말씀이 이긴다(`follow`).

다 켜진 것이 기본이다. 「알아서 해 두기」만 문이 하나 더 있다 — 저절로 넣는다는 소개를 받으신 뒤에만 넣는다(`enters`). 「뉴스 브리핑 받기」는 사내 서버에 알려야 서고, 알리는 것은 `unattended/news.py` 다. 보고 시각표와 따로 산다 —
아침 보고를 안 걸었어도, 내렸다 다시 걸어도 남는다.
"""

from __future__ import annotations

import contextlib
import pathlib
from collections.abc import Callable
from datetime import datetime
from typing import Any, NamedTuple

import store as S
import clock as T
from follow import follow_switch

CHOICES_FILE = "daily-brief-choices.json"      # 사용자 폴더 안
CHORES, REPLIES, DIGGING, NEWS = "chores", "replies", "digging", "news"
NEWS_FILE = "daily-brief-news.json"            # 사용자 폴더 안 — 뉴스 서버에 마지막으로 알린 것 {"mail", "name", "dept", "on", "first": 처음 알린 날} · 받았다는 답을 못 들었으면 `on` 이 없다
NEWS_PENDING = ". 아직 뉴스 서버에 못 알려 다음 보고 때 다시 알립니다."
MAIL_WAY = "mail_way"                            # 고름 파일에서 이메일 보고의 차례의 칸 — {"on": WAYS 의 열쇠, "chosen": 고르신 때}
DAY, AREA, PERSON = "day", "area", "person"
WAYS = {DAY: "날짜별", AREA: "업무별", PERSON: "사람별"}   # 이메일 보고에서 펴져 서는 표 — 첫째가 기본이다
TOLD = "told"                                    # 고름 파일에서 소개의 칸 — {"at": 소개를 받으신 때}


class Feature(NamedTuple):
    """기능 하나 — 이름(`key`), 사람이 읽는 이름, 기본값, 켰을 때 · 껐을 때 무엇이 되나의 한 줄(창과 대화가 같은 말로 댄다), 바꾸신 것이 언제부터 서나."""
    key: str
    name: str
    default: bool
    on_words: str
    off_words: str
    since: str = "다음 보고부터 그렇게 합니다"


FEATURES = {f.key: f for f in (
    Feature(CHORES, "잔일 알아서 해 두기", True,
            "날짜와 시각이 정해진 내 약속과 기한은 여쭙지 않고 내 일정에 넣어 둡니다. 무엇을 왜 넣었는지 보고 첫머리에 적고, 거기서 한 번 눌러 뺄 수 있습니다",
            "넣지 않고 알려만 드립니다. 내 일정에 넣는 것도 하나씩 여쭙니다"),
    Feature(REPLIES, "답장 미리 써 두기", True,
            "답하실 메일에 보낼 글까지 써 둡니다. 보내기는 늘 직접 누르십니다",
            "답장은 써 두지 않고, 답하실 메일이라고만 알려 드립니다"),
    Feature(DIGGING, "첨부와 약속 더 찾아보기", True,
            "올라온 보고서는 먼저 읽고 결론과 안 맞는 숫자를 짚어 드리고, 지난 메일에서 놓친 약속도 찾습니다",
            "메일에 적힌 것만 보고, 첨부 보고서와 지난 약속은 따로 살피지 않습니다"),
    Feature(NEWS, "뉴스 브리핑 받기", True,
            "세계 뉴스 브리핑이 나올 때마다 본인 메일로 보내 드립니다",
            "세계 뉴스 브리핑을 메일로 보내지 않습니다", "다음 호부터 그렇게 합니다"),
)}


class Held(NamedTuple):
    """지금 걸린 고름 하나 — 켜졌나, 사람이 고르신 것인가(아니면 기본값), 고르신 때(안 고르셨으면 빈 글)."""
    on: bool
    picked: bool
    chosen: str


def _cells(folder: pathlib.Path | None) -> tuple[dict[str, Any], bool]:
    """(고름 파일의 글, 있는데 못 읽었나)."""
    return S.read_or_empty(folder and folder / CHOICES_FILE)


def held_of(cell: Any, feature: Feature) -> Held:
    """고름 파일의 칸 하나 → `Held` — 켬이 참 · 거짓으로 적힌 칸만 고르신 것이고, 그 밖은 기본값이다."""
    if isinstance(cell, dict) and isinstance(cell.get("on"), bool):
        return Held(cell["on"], True, str(cell.get("chosen") or ""))
    return Held(feature.default, False, "")


def read(folder: pathlib.Path | None) -> dict[str, Held]:
    """기능마다 지금 걸린 고름."""
    cells, _ = _cells(folder)
    return {k: held_of(cells.get(k), f) for k, f in FEATURES.items()}


def news_told(folder: pathlib.Path | None) -> dict[str, Any]:
    """뉴스 서버에 마지막으로 알린 것 — 알린 적이 없거나 못 읽으면 `on` 이 없다."""
    return S.read_or_empty(folder and folder / NEWS_FILE)[0]


def unread(folder: pathlib.Path | None) -> bool:
    """고름 파일이 있는데 못 읽었나 — 이때 `read` 가 내는 기본값은 고르신 것이 아니다."""
    return _cells(folder)[1]


def on(folder: pathlib.Path | None, key: str) -> bool:
    """그 기능이 지금 켜졌나."""
    return read(folder)[key].on


def _told(cells: dict[str, Any]) -> bool:
    """저절로 하는 일의 소개를 이미 받으셨나 — 켜는 대화에서 고르셨거나, 소개가 선 보고 창을 보셨다."""
    cell = cells.get(TOLD)
    return isinstance(cell, dict) and bool(cell.get("at"))


def enters(folder: pathlib.Path | None) -> bool:
    """여쭙지 않고 내 일정에 넣어도 되나 — 고름 파일을 읽었고 · 켜졌고 · 소개를 받으셨다."""
    cells, bad = _cells(folder)
    return not bad and held_of(cells.get(CHORES), FEATURES[CHORES]).on and _told(cells)


def introduces(folder: pathlib.Path | None) -> bool:
    """이번 보고에 그 소개를 세우나 — 켜졌는데 아직 못 받으셨다. 고름 파일을 못 읽었으면 끄셨는지 모르니 안 세운다."""
    cells, bad = _cells(folder)
    return not bad and held_of(cells.get(CHORES), FEATURES[CHORES]).on and not _told(cells)


def tell(folder: pathlib.Path) -> None:
    """소개를 받으셨다고 적는다 — 못 읽거나 못 쓰면 안 적는다(소개는 다음 보고에 또 선다)."""
    cells, bad = _cells(folder)
    if bad or _told(cells):
        return
    with contextlib.suppress(OSError):
        S.write_json(folder / CHOICES_FILE, {**cells, TOLD: {"at": T.utc_stamp(T.utc_now())}})


def intro_rows() -> list[str]:
    """켜는 대화를 안 거치신 분께 보고가 대신 하는 소개 — 저절로 하는 일 · 끄는 법 · 여전히 여쭙는 것. 이 소개가 선 보고에서는 아무것도 저절로 넣지 않는다."""
    return [f"- {FEATURES[CHORES].on_words}. 다음 보고부터입니다",
            "- 다른 분께 알림이 가는 일은 저절로 하지 않습니다 — 회의실 예약과 메일은 누르셔야 나갑니다",
            "- 메일을 보내신 적이 없는 바깥 주소의 첨부와 메일 속 링크는 열지 않습니다. 수상한 메일은 따로 짚어 드리지만 제가 놓칠 수도 있으니, 모르는 주소는 직접 살펴 주세요",
            "- 원치 않으시면 「보고 맞추기」에서 끄시거나, 대화에서 「일정은 넣지 말고 알려만 줘」 하시면 됩니다"]


def words_of(key: str, is_on: bool) -> str:
    """기능 하나의 지금 모습 한 줄 — 「이름 — 켬: 무엇이 되나」."""
    f = FEATURES[key]
    return f"{f.name} — {'켬' if is_on else '끔'}: {f.on_words if is_on else f.off_words}"


def mail_way(folder: pathlib.Path | None) -> str:
    """이메일 보고의 하실 일이 서는 차례(`WAYS` 의 열쇠) — 안 고르셨거나 못 읽으면 날짜별."""
    return way_of(_cells(folder)[0].get(MAIL_WAY))


def way_of(cell: Any) -> str:
    """고름 파일의 칸 → 차례의 열쇠."""
    said = cell.get("on") if isinstance(cell, dict) else None
    return said if isinstance(said, str) and said in WAYS else DAY


def way_words(way: str) -> str:
    """이메일 보고의 차례의 지금 모습 한 줄."""
    return f"이메일 보고의 차례 — {WAYS[way]}"


def _follow(folder: pathlib.Path, key: str, want: bool | str, chosen: datetime, held: Callable[[Any], bool | str], now: Callable[[bool | str], str], done: Callable[[bool | str], str]) -> tuple[str, bool]:
    """고름 하나를 따른다(`follow_switch` — 나중의 말씀이 이긴다) — (사람에게 할 말, 따르지 않았나). 파일을 못 읽거나 못 쓰면 아무것도 안
    바꾸고 그렇다고 한다 — 못 읽은 파일 위에 쓰면 다른 고름이 사라진다."""
    cells, bad = _cells(folder)
    if bad:
        return f"바꾸지 않았습니다 — 고르신 것을 적은 파일({CHOICES_FILE})을 읽지 못했습니다", True

    def write(cell: dict[str, Any]) -> str:
        try:
            folder.mkdir(parents=True, exist_ok=True)
            S.write_json(folder / CHOICES_FILE, {**cells, key: cell})
        except OSError as exc:
            return f"바꾸지 못했습니다 — 고르신 것을 적지 못했습니다({type(exc).__name__})"
        return ""

    is_now = held(cells.get(key))
    return follow_switch(cells[key] if isinstance(cells.get(key), dict) else {}, want, chosen, held_on=is_now, now=f"지금은 {now(is_now)}", done=done, write=write)


def follow(folder: pathlib.Path, key: str, is_on: bool, chosen: datetime) -> tuple[str, bool]:
    """기능 하나의 켬 · 끔을 따른다."""
    return _follow(folder, key, is_on, chosen, lambda cell: held_of(cell, FEATURES[key]).on, lambda x: words_of(key, x), lambda x: f"{words_of(key, x)}. {FEATURES[key].since}")


def follow_way(folder: pathlib.Path, way: str, chosen: datetime) -> tuple[str, bool]:
    """이메일 보고의 차례를 따른다."""
    return _follow(folder, MAIL_WAY, way, chosen, way_of, way_words, lambda x: f"{way_words(x)}. 다음 이메일 보고부터 그 차례로 보냅니다")


def state(folder: pathlib.Path | None) -> tuple[dict[str, Any], dict[str, str], bool]:
    """창이 그릴 고름 — (기능마다 이름 · 켬 · 고르신 때 · 켜고 껐을 때의 말, 이메일 보고의 차례 {지금 것 · 고르신 때}, 고름 파일을 못 읽었나)."""
    cells, bad = _cells(folder)
    way, held = cells.get(MAIL_WAY), {k: held_of(cells.get(k), f) for k, f in FEATURES.items()}
    late = {NEWS: "" if news_told(folder).get("on") is held[NEWS].on else NEWS_PENDING}
    return ({k: {"name": FEATURES[k].name, "on": h.on, "picked": h.picked, "chosen": h.chosen, "on_words": FEATURES[k].on_words + late.get(k, ""),
                 "off_words": FEATURES[k].off_words + late.get(k, "")} for k, h in held.items()},
            {"on": way_of(way), "chosen": str(way.get("chosen") or "") if isinstance(way, dict) else ""}, bad)
