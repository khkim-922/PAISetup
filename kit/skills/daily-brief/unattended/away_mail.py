"""이메일 보고를 언제 보내나를 정한다 — 켠 뒤에 사람 없이 지은 보고를 시각마다 한 통 본인 메일로 보내고, 넘기기 전에 진 것만 그 시각의 끝까지 다시 보내며, 보냈는지 모르는 것과 지난날에 끝난 보고는 다시 안 보낸다. 켜고 끄기는 `menu_switches`
가 든다.

    line = mail_step(day, setting, folder, hand, at)     # 판 끝의 맨 앞 — 앞 판이 남긴 「보내는 중」을 맺고, 끝난 보고마다 한 통
    if late(at): …                                         # 이 판이 메일 한 통 · 주소록 한 번을 새로 시작하기에 늦었나

언제 어떻게 한 통씩 보내나 · 두 통을 안 보내는 까닭은 `references/DESIGN-unattended.md` 「이메일 보고」가 든다.
"""

from __future__ import annotations

import pathlib
import subprocess
from collections.abc import Iterator
from datetime import datetime
from typing import Any

import proc_base as P
import store_base as st
import unattended_const as C
import clock as tm
from brief_reports import launch_outcome, launched_end, launches
from brief_schedule import away_of
from brief_slots import noon_of, on_day, seoul_date, windows
from brief_kinds import AWAY_CLEAR, AWAY_LATE, AWAY_LEFT, AWAY_MARK_FAILED, AWAY_MARK_UNREAD, AWAY_TRIED, MAIL_NONE, MAIL_RETRYING
from brief_state import mail_status
from brief_words import away_line
from cli import end_line
from window_link import sheet_of

LEFT_SENDING = "보내던 판이 끝을 적기 전에 멈췄습니다"          # 앞 판이 남긴 「보내는 중」의 까닭


def send_sheet(folder: pathlib.Path, hand: pathlib.Path, sheet: bytes) -> tuple[str, str]:
    """보내는 손 한 번 — (끝, 까닭). 넘기기 전에 진 것만 `AWAY_RETRY` 이고, 시한을 넘겼거나 모르는 끝은 다 `AWAY_UNSURE` 다."""
    try:
        done = P.run_python(C.HERE / C.AWAY_SENDER, ["--dir", str(folder), "--hand", str(hand)], C.AWAY_SEND_TIMEOUT_S, sheet)
    except subprocess.TimeoutExpired:
        return C.AWAY_UNSURE, f"보내는 손이 {C.AWAY_SEND_TIMEOUT_S}초 안에 안 끝났습니다(중계가 받았는지 모른다)"
    except OSError as exc:
        return C.AWAY_RETRY, f"보내는 손을 못 띄웠습니다({type(exc).__name__})"
    line = end_line(done.stdout.decode("utf-8", "replace"))
    said = line.split(" — ", 1)[-1] if line else f"보내는 손이 종료 {done.returncode} 로 끝났습니다"
    if done.returncode == C.SEND_EXIT_SENT:
        return C.AWAY_SENT, ""
    if done.returncode in (C.SEND_EXIT_BEFORE, C.SEND_EXIT_ARGS):
        return C.AWAY_RETRY, said
    return C.AWAY_UNSURE, said


def left_sending(day: dict[str, Any], folder: pathlib.Path, at: datetime) -> tuple[str, Any]:
    """앞 판이 남긴 「보내는 중」 표지를 맺는다 — 그 칸의 기록에 표지보다 늦은 끝이 있으면 표지만 걷고, 없으면 중계를 부른 뒤 죽은 것이라 「보냈는지
    모른다」로 맺는다(다시 보내면 두 통일 수 있다). 내는 것 — (AWAY_CLEAR, None) · (AWAY_LEFT, 시각) 이 판이 보내도 된다 · (AWAY_MARK_UNREAD, 까닭) 이
    판은 안 보낸다: 어느 칸의 표지인지 모른 채 걷으면 그 칸을 두 번 보낸다."""
    path = folder / C.AWAY_SENDING_FILE
    try:
        mark = st.read_json(path)
    except st.Unreadable as exc:
        if not exc.broken:
            return AWAY_MARK_UNREAD, str(exc)
        mark = {}                                # 글이 깨진 표지 — 어느 칸인지 끝내 모른다. 걷는다
    if mark is None:
        return AWAY_CLEAR, None
    settled = None
    slot = (day.get("slots") or {}).get(mark.get("slot")) if isinstance(mark, dict) and day.get("date") == mark.get("date") else None
    if isinstance(slot, dict):
        mail = slot.get("mail") or {}
        if str(mail.get("at") or "") < str(mark.get("at") or ""):
            slot["mail"] = {**mail, "state": C.AWAY_UNSURE, "why": LEFT_SENDING, "at": tm.utc_stamp(at), "tries": int(mail.get("tries") or 0) + 1}
            settled = mark.get("slot")
    path.unlink(missing_ok=True)
    return (AWAY_LEFT, settled) if settled is not None else (AWAY_CLEAR, None)


def late(at: datetime) -> bool:
    """이 판이 메일 한 통 · 주소록 한 번을 새로 시작하기에 늦었나 — 시작한 일이 시계 작업의 시한 안에 끝나야 한다(`AWAY_LATEST_S`)."""
    return (tm.utc_now() - at).total_seconds() > C.AWAY_LATEST_S


def mail_step(day: dict[str, Any], setting: dict[str, Any], folder: pathlib.Path, hand: pathlib.Path | None, at: datetime) -> str:
    """이메일 보고 — 켠 뒤에 사람 없이 띄운 보고가 남긴 글을 칸마다 한 통 본인 주소로 보낸다. `day` 는 적힌 장부 — 지난날 것이면 그날의 칸을 맺는다.
    두 통을 보내기보다 못 보낸 채 알린다: 넘기기 전에 진 것만 그 칸이 끝날 때까지 다시 보내고, 넘기는 도중이나 뒤에 진 것과 앞 판이 남긴 「보내는
    중」은 다시 안 보낸다. 한 판에 한 통까지, 판이 늦었으면 다음 판에 둔다. 내는 것 — 판 끝에 찍을 줄 · 칸의 기록을 고치면 늘 한 줄을 낸다."""
    left, detail = left_sending(day, folder, at)
    if left == AWAY_MARK_UNREAD:
        return away_line((AWAY_MARK_UNREAD, detail))
    done = [(AWAY_LEFT, detail, LEFT_SENDING)] if left == AWAY_LEFT else []
    noon, tried = noon_of(day.get("date")), False
    for t, slot, end, brief in due_mails(folder, day, setting["times"], noon, setting, at) if noon else ():
        if tried or late(at):
            done.append((AWAY_LATE, t))
            continue
        tried = True
        done.append(send_one(day, t, slot, end, brief, folder, hand))
    return "\n".join(away_line(item) for item in done)


def due_mails(folder: pathlib.Path, day: dict[str, Any], times: list[str], ref: datetime, setting: dict[str, Any], at: datetime
              ) -> Iterator[tuple[str, dict[str, Any], datetime, pathlib.Path]]:
    """그날(`ref` 의 날) 칸 가운데 지금 보낼 것 — 띄운 차례로 (시각, 칸, 칸의 끝, 보고 글). 시각표에서 빠진 칸도 띄운 기록이 있으면 끝난 칸으로 본다.
    지난날의 칸은 그 보고가 오늘(`at` 의 날) 끝났을 때만 보낸다 — 자정을 넘겨 끝난 보고는 가고, 지난날에 끝난 보고는 다음 보고의 날이 왔으니 안 간다."""
    slots = day.get("slots") or {}
    away = away_of(setting)
    since = tm.parse(away.get("chosen"))
    if not away.get("on") or not away.get("address") or since is None:
        return
    ends = {t: end for t, _, _, end in windows(times, ref)}
    today_from = on_day("00:00", at) if seoul_date(ref) != seoul_date(at) else None   # 지난날의 칸 — 오늘 끝난 보고만
    for launched_at, t in launches(day):
        slot, end = slots[t], ends.get(t, at)            # 시각표에서 빠진 칸은 끝난 칸이다 — 처음 보내 보는 것만 한다
        mail = slot.get("mail") or {}
        if launched_at < since:
            continue                                     # 켜기 전에 띄운 보고
        if mail_status(mail, end, at) not in (MAIL_NONE, MAIL_RETRYING):
            continue                                     # 맺었다 · 칸이 끝났다
        if today_from is not None and (launched_end(day, t, at) or at) < today_from:
            continue                                     # 지난날에 끝난 보고 — 날이 지났다
        _, brief = launch_outcome(folder, day, t, at)
        if brief is not None:
            yield t, slot, end, brief


def send_one(day: dict[str, Any], t: str, slot: dict[str, Any], end: datetime, brief: pathlib.Path, folder: pathlib.Path,
             hand: pathlib.Path | None) -> tuple[Any, ...]:
    """칸 하나의 보고를 한 통 보낸다. 표지를 못 굳혔으면 보내지 않고 칸도 안 고친다. 내는 것 — (AWAY_TRIED, 시각, 메일 상태, 메일 기록, 칸의 끝, 때) ·
    (AWAY_MARK_FAILED, 시각, 까닭)."""
    tries = int((slot.get("mail") or {}).get("tries") or 0) + 1
    if hand is None:
        got, why = C.AWAY_RETRY, "회사 메일 손을 못 찾았습니다"
    else:
        sheet, why = sheet_of(folder, brief, str(day.get("date") or ""), t)
        if not sheet:
            got = C.AWAY_RETRY
        else:
            failed = mark_sending(folder, day, t)
            if failed:
                return AWAY_MARK_FAILED, t, failed
            got, why = send_sheet(folder, hand, sheet)
    slot["mail"] = {"state": got, "at": tm.utc_stamp(tm.utc_now()), "brief": brief.name, "tries": tries, **({"why": why} if why else {})}
    now = tm.utc_now()
    return AWAY_TRIED, t, mail_status(slot["mail"], end, now), slot["mail"], end, now


def mark_sending(folder: pathlib.Path, day: dict[str, Any], t: str) -> str:
    """중계를 부르기 전에 「보내는 중」 표지(그날 · 칸의 시각 · 때)를 굳힌다 — 그 뒤 판이 끝을 적기 전에 죽으면 다음 판이 이 표지를 본다.
    내는 것 — 굳혔으면 "", 못 굳혔으면 그 까닭(오류의 이름)."""
    try:
        st.write_json(folder / C.AWAY_SENDING_FILE, {"date": day.get("date"), "slot": t, "at": tm.utc_stamp(tm.utc_now())})
    except OSError as exc:
        return type(exc).__name__
    return ""
