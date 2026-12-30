"""보낸 Teams 회의 한 건을 웹 Teams 에서 읽고, 고치거나 취소할 판을 짓는다 — 사람에게 보일 판과 확인 열쇠, 안 하는 회의(남이 연 것 · 반복 · 회의실 예약 · 주말)와 그 말, 누른 뒤 됐나의 말이 여기서 정해지고, 회의를 가리키고 화면에서 찾고 누르는 것은 company-teams 의 `teams_link` 가 한다.

부르는 꼴 — ``read((제목, 시작, 끝))`` 은 Teams 가 든 칸이다: ``attendees`` · ``meeting_url`` 참가 링크 · ``room`` 방 열쇠. 못 읽은 것은 null 이고 까닭이 ``link_why``, 못 찾았으면 그날의 회의가 ``near`` 에 선다.
``answer(want, confirm, cells)`` 의 ``want`` 는 ``Want``, ``cells`` 는 (시작, 끝)에서 답의 때 칸을 짓는 손이다. ``confirm`` 이 없으면 화면을 읽기만 해 판과 ``key`` 를 낸다. 있으면 화면이 그 판
그대로일 때만 한 번 누른다. 내는 것 — ``state`` 와 ``state_word``: ready · cancelled · cancel_unseen · changed · change_unseen · already · moved(본 판과 다르다) · unsure ·
refused(``reason``). 누르지 않고 멈춘 것은 Stop(도구)이다.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import datetime

import teams_link as L                 # 형제 스킬 company-teams 의 손 — 자리는 부르는 쪽(company_calendar.teams_hand)이 넣는다
from ep_command import EXIT_TOOL, STALE, Stop, fingerprint, word_answer

REPEATS = re.compile("매일|매주|매월|매년|격주|마다|평일|주중")      # 양식의 되풀이 칸이 반복을 말하는 낱말
SERIES = re.compile("반복|되풀이|시리즈")                          # 카드 이름의 꼬리가 반복을 말하는 낱말
NEVER_AGAIN = "같은 --confirm 으로 다시 부르지 않는다(알림이 또 갈 수 있다)"
REPEAT_ASK = "repeat 는 Teams 가 되풀이 칸에 적은 글이다 — 반복이라는 뜻이면 하지 말고 사람이 Teams 에서 하시게 하고, 비었으면 반복 회의인지 여쭙는다. "
WORDS = {
    "ready_cancel": "아직 안 취소했다. 사람에게 meeting 을 보인다 — 날과 요일 · 시각 · 제목 · 참석자(comment 가 있으면 그 말도). 함께 말한다: 「취소하면 "
                    "참석자께 취소 알림이 가고 되돌릴 수 없습니다」. " + REPEAT_ASK + "「네」 뒤에 같은 값과 --confirm <key> 로 다시 부른다",
    "ready_change": "아직 안 고쳤다. 사람에게 was → becomes 를 보인다 — 바뀌는 칸과, 날과 요일 · 시각. 함께 말한다: 「고치면 참석자께 변경 알림이 갑니다」. "
                    "시각을 옮기면 보이기 전에 show <새 날> --people-file … --free 로 나와 참석자의 겹침을 보고 함께 보인다(이 답은 겹침을 안 봤다). "
                    + REPEAT_ASK + "「네」 뒤에 같은 값과 --confirm <key> 로 다시 부른다",
    "cancelled": "취소했고, 웹 Teams 일정에서 사라진 것을 봤다. 참석자께 취소 알림이 간다",
    "cancel_unseen": "취소를 눌렀고 창이 닫혔다. 그런데 일정에서 사라진 것은 못 봤다(답의 why). 다음: 사람에게 그대로 말하고 잠시 뒤 show <날> 로 본다 — "
                     + NEVER_AGAIN,
    "changed": "고쳤고, 웹 Teams 일정에서 새 제목 · 시각의 회의를 봤다. 사람에게 meeting 을 보인다. 다음에 이 회의를 가리킬 때는 새 제목 · 시각을 준다",
    "change_unseen": "「업데이트 보내기」를 눌렀고 끝났다. 그런데 새 값이 선 것은 못 봤다(답의 why). 다음: 사람에게 그대로 말하고 잠시 뒤 show <새 날> 로 본다 — "
                     + NEVER_AGAIN,
    "already": "바라신 값이 지금 값과 같아 아무것도 안 했다(답의 was)",
    STALE: "보여 드린 뒤 회의나 바꿀 값이 달라져 아무것도 안 바꿨다. 다음: 답의 판(지금 것)을 사람에게 다시 보이고 「네」 뒤에 답의 key 로 부른다",
    "unsure": "단추를 눌렀는데 됐는지 못 가렸다(답의 why). 다음: 사람에게 Teams 일정에서 그 회의를 보시라고 한다 — " + NEVER_AGAIN,
}
REFUSED = {
    "none": "내 Teams 일정에 그 제목 · 그 시작 · 그 끝의 회의가 없다 — 이미 취소됐거나 옮겨졌을 수도 있다. 다음: 답의 near(그날 Teams 일정에 선 회의)나 show <날> 에서 "
            "맞는 줄을 찾아 그 제목 · 시각 그대로 다시 준다",
    "many": "제목 · 시각이 같은 회의가 둘 이상이라 어느 것인지 못 고른다. 다음: 사람이 Teams 에서 직접 고치거나 취소하시게 한다",
    "not_mine": "남이 연 회의로 보인다(편집이나 「모임 취소」가 안 선다) — 연 분만 할 수 있다. 다음: 사람에게 연 분께 부탁하시거나, 못 가시면 Teams 에서 참석 답을 하시라고 한다",
    "repeat": "반복 회의라 여기서는 안 한다(답의 repeat). 다음: 사람이 Teams 일정에서 그 회차만인지 전체인지 골라 하시게 한다",
    "room": "회의실 예약이 만든 회의다. 다음: 스킬 company-meeting-room 으로 그 예약을 고치거나 취소한다",
    "off_week": "주말이거나 자정을 넘는 회의는 손이 여는 화면(월 ~ 금)에서 못 찾고, 그런 때로 옮기는 일도 못 한다. 다음: 사람이 Teams 일정에서 직접 하시게 한다",
}


@dataclass(frozen=True)
class Want:
    """가리키는 회의(``title`` · ``start`` · ``end``)와 그것에 할 일. 빈 칸(None)은 안 바꾼다."""
    title: str
    start: datetime
    end: datetime
    cancel: bool = False
    comment: str = ""                 # 취소 알림에 싣는 말
    new_title: str | None = None
    new_times: tuple | None = None    # (시작, 끝)

    @property
    def after(self) -> tuple:
        """고친 뒤의 (제목, 시작, 끝)."""
        return (self.new_title or self.title, *(self.new_times or (self.start, self.end)))


def answer(want: Want, confirm: str | None, cells) -> dict:
    """미리 보기 하나나 바꾸기 한 번의 답."""
    was = (want.title, want.start, want.end)
    if not want.cancel and want.after == was:
        return word_answer(WORDS, "already", was=shown(cells, *was))
    ask, sep = fingerprint([want.cancel, want.comment, *map(str, was + want.after)]), "."
    mark = confirm.removeprefix(ask + sep) if confirm and confirm.startswith(ask + sep) else ""     # 바꿀 값이 본 판과 같을 때만 화면의 표가 산다
    got = L.fix(was, ("cancel" if want.cancel else "change") if mark else "look", mark=mark, note=want.comment, to=want.after)
    state = got["state"]
    if state in REFUSED:
        return refused(state, **({"near": got["near"]} if "near" in got else {}))
    if state == "stopped":
        raise Stop(EXIT_TOOL, "tool", f"아무것도 안 바꿨다 — {got['why']}. 다음: 조금 뒤 같은 값으로 한 번 다시 부르고, 그래도 안 되면 사람이 Teams 일정에서 직접 하시게 한다")
    if state in ("seen", "moved"):
        return plan(got, want, f"{ask}{sep}{got['mark']}", cells, confirm is not None)
    done, unseen = ("cancelled", "cancel_unseen") if want.cancel else ("changed", "change_unseen")
    name = "unsure" if state != "done" else done if got["landed"] else unseen
    return word_answer(WORDS, name, meeting=shown(cells, *(was if want.cancel else want.after)), **({"why": got["why"]} if got["why"] else {}))


def refused(reason: str, **more) -> dict:
    return {"state": "refused", "reason": reason, "state_word": REFUSED[reason], **more}


def read(was: tuple) -> dict:
    """보낸 뒤에도 부른다 — 여기서 멈추면 안 보낸 것으로 읽혀 초대가 또 가니, 무엇이 져도 까닭으로 낸다."""
    try:
        got = L.fix(was, "look")
    except Exception as e:  # noqa: BLE001
        got = {"state": "stopped", "why": type(e).__name__}
    if got["state"] == "seen":
        return teams_cells(got["meeting"])
    return {"meeting_url": None, "room": None, "link_why": L.why(got), **({"near": got["near"]} if got.get("near") else {})}


def teams_cells(m: dict) -> dict:
    return {"attendees": m["people"], "meeting_url": m["meeting_url"], "room": m["room"], **({"link_why": m["link_why"]} if m["link_why"] else {})}


def shown(cells, title: str, start: datetime, end: datetime) -> dict:
    return {**cells(start, end), "title": title}


def plan(got: dict, want: Want, key: str, cells, stale: bool) -> dict:
    """읽은 회의로 짓는 사람에게 보일 판 — 반복이면 거절이다."""
    m = got["meeting"]
    if REPEATS.search(m["repeat"]) or SERIES.search(m["tail"]):
        return refused("repeat", repeat=m["repeat"])
    now = {**shown(cells, want.title, want.start, want.end), **teams_cells(m)}
    view = {"meeting": now, **({"comment": want.comment} if want.comment else {})} if want.cancel else {"was": now, "becomes": shown(cells, *want.after)}
    word = STALE if stale else "ready_cancel" if want.cancel else "ready_change"
    return {**word_answer(WORDS, word), "state": STALE if stale else "ready", **view, "repeat": m["repeat"], "key": key}
