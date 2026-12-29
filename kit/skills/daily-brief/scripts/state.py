"""보고 시각 · 이메일 보고 · 문서함 읽기 · 쓰는 앱 · 비서의 몫 · 빼고 미룬 것의 지금 값을 모아 열린 보고 창에 적어, 「보고 맞추기」와 「빼고 미룬 것」이 그 값으로 다시 그려지게 한다. 창은 그 칸으로 「보고 맞추기」 메뉴와 「빼고 미룬 것」을 다시
그리고, 그보다 앞서 고른 것을 낡았다고 안다."""

from __future__ import annotations

import os
import pathlib
import re

import clock as T
import app_choice as AC
import choices as CH
import edge as E
import known as K
import prefs_file as P
import store as S
from brief_const import CLI_COPILOT, CLOCK_AT, DAY_FILE, ECM_ENV, ECM_SHUT, HHMM, SCHEDULE_FILE, STATE_KEY
from brief_inline import plain

SYNCED = "열린 보고 창에 지금 모습을 알렸다"   # 대화의 시계 명령이 이 말을 줄 끝에 붙인다(사람 없는 실행 `window_link.py` 의 tell_window)
LINK = re.compile(r"\s*\[[^\]\n]*\]\(mail:[^)\s]*\)")


def state_of(folder: pathlib.Path | None) -> dict:
    """창이 보이는 지금 모습 — 시각표 · 이메일 보고(`away`) · 문서함 읽기(`ecm`) · 쓰는 앱(`app` — Copilot 인가) · 비서가 어디까지 하나(`choices`) · 이메일
    보고의 차례(`mail_way`) · 업무 파일이 적은 호칭과 윗분과 업무의 갈래(`known`) · 시계를 마지막으로 본 때(`seen`) · 빼고 미룬 것(`quiet` · `later`).
    있는데 못 읽은 파일은 `unread` 가 사람의 말로 댄다 — 보이는 쪽이 「없습니다」 대신 그렇다고 말한다."""
    data, no_schedule = S.read_or_empty(folder and folder / SCHEDULE_FILE)
    day, no_day = S.read_or_empty(folder and folder / DAY_FILE)
    prefs = P.read(folder) if folder else P.Prefs()
    want, known = AC.wanted(folder), K.read(folder)
    choices, mail_way, no_choices = CH.state(folder)
    away = data.get("away") if isinstance(data.get("away"), dict) else {}
    missed = [(no_day, "그날 장부"), (no_schedule, "보고 시각표"), (prefs.unread, "보고 맞춤 파일"), (want.unread, "고르신 앱"),
              (no_choices, "비서가 어디까지 하나 고르신 것"), (known["unread"], "업무 파일")]
    return {"times": times_of(data), "set": str(data.get("set") or ""), "chosen": str(data.get("chosen") or data.get("set") or ""),
            "away": {"on": away.get("on") is True, "address": str(away.get("address") or "") if away.get("on") is True else "",
                     "chosen": str(away.get("chosen") or "")},
            "ecm": ecm_from(data),
            "app": {"on": want.kind == CLI_COPILOT, "chosen": want.chosen},
            "choices": choices, "mail_way": mail_way, "known": known,
            "seen": str(day.get(CLOCK_AT) or ""),
            "quiet": [pref_row(x) for x in prefs.quiet], "later": [pref_row(x) for x in prefs.later],
            "unread": [words for is_missed, words in missed if is_missed],
            "at": T.local_stamp()}


def times_of(data: dict) -> list[str]:
    """시각표 파일의 보고 시각들 — 시각 하나를 쓰던 꼴(`at`)도 읽는다."""
    raw = data.get("times") or [data.get("at")]
    return sorted({t for t in raw if isinstance(t, str) and HHMM.fullmatch(t)})


def ecm_from(data: dict) -> dict:
    """시각표 파일의 문서함 읽기 — {on, chosen}. `on` 이 참으로 적힌 때만 켠 것이다 — 사람 없는 동안 문서 창이 뜨는 동작이라 사람이 골라 켠다. 대화로
    부른 보고는 이 값을 안 본다."""
    got = data.get("ecm") if isinstance(data.get("ecm"), dict) else {}
    return {"on": got.get("on") is True, "chosen": str(got.get("chosen") or "")}


def ecm_shut() -> bool:
    """이 판이 문서함 읽기를 꺼 두신 사람 없는 보고인가 — 띄우는 쪽이 환경에 실은 표지로 안다."""
    return os.environ.get(ECM_ENV) == ECM_SHUT


def pref_row(line: str) -> dict:
    """맞춤 파일의 줄 하나 → 창이 세울 칸 — 글은 링크를 걷은 맨글자다. 창의 스크립트는 글자로만 세우고 링크는 메일 번호에서만 짓는다."""
    due = P.due_of(line)
    return {"key": P.key(line), "unid": P.unid_of(line) or "", "words": plain(LINK.sub("", line[2:])).strip(), "due": due.isoformat() if due else ""}


def row(folder: pathlib.Path) -> list[str]:
    """열린 창에 적을 지금 모습의 칸 하나."""
    return [STATE_KEY, E.packed(state_of(folder))]


def sync(folder: pathlib.Path) -> str:
    """열린 보고 창에 지금 모습을 적는다 — 창이 없거나 Edge 에 못 닿으면 아무것도 안 한다(탭을 안 연다). 내는 것 — 한 줄(못 했으면 "")."""
    return SYNCED if E.tell_open(lambda: [row(folder)]) else ""
