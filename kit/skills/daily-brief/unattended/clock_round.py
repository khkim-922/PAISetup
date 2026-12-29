"""시계가 깰 때마다 할 일의 차례를 정한다 — 앞 보고를 메일로 보내고, 창에서 고르신 것을 받고, 사내 세션을 보아(없으면 스스로 로그인해) 메일함을 읽고 보고를 띄우고, 「일정에 넣기」 누름을 거두고, 로그인을 돌려주며, 못 띄웠으면 까닭과 언제까지 기다리나를
한 줄로 남긴다.

    day, line = round_lines(day, folder, hand, at, since)   # `day` 는 적힌 그날 장부(`day_book`), `since` 는 시계의 앞 판 때(없으면 None)

언제 띄우나 · 로그인을 언제 하고 언제 안 하나 · 띄우기 앞에 왜 메일함 스캔을 청하나는 `references/DESIGN-unattended.md` 「정한 시각의 보고」가 든다."""

from __future__ import annotations

import contextlib
import json
import pathlib
from datetime import datetime
from typing import Any

import clock as tm
import edge as E
import presses as PR
import scan_door as D
import state as V
from away_mail import late, mail_step
from brief_schedule import load
from brief_slots import current
from brief_kinds import BUSY, LOGIN_DAILY
from brief_state import login_due, looked_after, slot_state, spaced
from brief_words import SCAN_MISSED_WORDS, by_app, end_words
from claude_launch import launch
from day_book import slot_of, today, told_lines
from loan import give_back_step, wake_after
from session_login import ERROR, LIVE, look, LOST, sign_in
from unattended_link import TIMEOUT_SAID
from window_link import edge_listening, window_presses

MISS_WORDS = {LOST: "사내 세션이 없어", ERROR: "손이 사내 세션을 못 살펴봐"}   # 판 끝 한 줄 — 손 오류를 「세션 없음」으로 말하지 않는다


def round_lines(day: dict[str, Any], folder: pathlib.Path, hand: pathlib.Path, at: datetime, since: datetime | None) -> tuple[dict[str, Any], str]:
    """판 한 번. 차례가 뜻이다 — 적힌 장부(`day`)의 메일을 먼저 맺고(그 끝이 이 판에 띄우는 보고의 부탁 글에 실린다), 창의 고름을 받아 시각표에 얹은 뒤
    띄우고, 몇 분이 들 수 있는 「일정에 넣기」 누름을 그 뒤에 거두고(보고를 안 걸었어도), 남은 누름까지 그 세션에서 든 맨 끝에 로그인을 돌려준다.
    내는 것 — (이 판이 고친 장부 — 쓰기는 부르는 쪽 몫, 판 끝에 찍을 줄)."""
    said = []
    setting, _ = load(folder)
    if setting is not None:
        said.append(mail_step(day, setting, folder, hand, at))
        day = today(day, folder, at, setting)
        said.append(window_choices(folder, at))
        said.append(brief_step(day, folder, hand, at, since))
    said.append(window_presses(folder))
    said.append(give_back_step(day, folder, hand, at))
    return day, "\n".join(x for x in said if x)


# ── 보고 창의 고름 ────────────────────────────────────────────────────────────────

PICKED = "[{title} — 보고 창에서 고르신 것: {said}]"
AWAY_PUT_OFF = "[이메일 보고 — 보고 창에서 고르신 것은 이번 판에 시간이 모자라 다음 판에 받는다]"
CHOICES = ((PR.TIMES, "[보고 예약 — 보고 창에서 고르신 시각: {said}]"), (PR.AWAY, PICKED.format(title=PR.AWAY.name, said="{said}")),
           (PR.ECM, PICKED.format(title=PR.ECM.name, said="{said}")), (PR.APP, PICKED.format(title=PR.APP.name, said="{said}")))


def window_choices(folder: pathlib.Path, at: datetime) -> str:
    """보고 창에서 고르신 보고 시각과 세 스위치를 창 곁의 손이 거두는 그 줄로 받아 건다 — 그 손이 없는 날의 뒷받침이다. 두 손이 같은 고름을 함께 봐도
    한 번 걸린다(시계의 명령이 고른 때로 가른다). 켤 때 주소록을 묻는 이메일 보고는 판이 늦었으면(`late`) 남겨 둔다. 내는 것 — 판 끝에 찍을 줄."""
    if not edge_listening():
        return ""
    lines = []
    with contextlib.suppress(E.EdgeGone, E.NoWindow), E.window(None) as tab:
        tab.write([V.row(folder)])
        for kind, line in CHOICES:
            raw, row = E.cells(tab.read([kind.key]), kind.key).get("", ("", None))
            got = kind.due(row, True)
            if got is None:
                continue
            if kind is PR.AWAY and late(at):
                lines.append(AWAY_PUT_OFF)
                continue
            refused, said = kind.job(folder, *got)
            if refused is None:                      # 명령을 못 불렀다 — 고름이 그 창에 남아 다음에 거두는 손이 받는다
                lines.append(line.format(said=f"못 걸었다({said}) — 다음 판이 받는다"))
                if said == TIMEOUT_SAID:
                    break                            # 멎은 명령 하나가 판의 여유를 다 썼다 — 더 부르면 작업 스케줄러가 장부를 쓰기 전에 끊는다
                continue
            tab.swap(kind.key, raw, json.dumps(kind.back(row, said, refused), ensure_ascii=False))
            tab.write([V.row(folder)])
            lines.append(line.format(said=said))
    return "\n".join(lines)


# ── 띄우기 ──────────────────────────────────────────────────────────────────────

def brief_step(day: dict[str, Any], folder: pathlib.Path, hand: pathlib.Path, at: datetime, since: datetime | None) -> str:
    """판의 띄우기 — 오늘 장부(`day`)의 지금 칸을 고친다. 청한 스캔 판이 안 돌았으면 살펴보기를 안 적는다 — 그 칸 안의 다음 깸이 다시 청한다. 내는 것 —
    판 끝에 찍을 줄."""
    setting, _ = load(folder)
    if setting is None:
        return ""
    now = current(setting["times"], at)
    if now is None:
        return ""
    order, t, _, start, end = now
    slot = slot_of(day, t)
    if slot_state(day, setting["times"], order, at, at, setting, folder).state in BUSY:
        return ""
    evidence = session_now(slot, start, since, hand, at)
    if evidence is None:
        return ""
    evidence, was, signed = self_login(day, slot, order, evidence, hand, at)
    if evidence == LIVE:
        answer, missed = D.ask_round(hand, tm.utc_now())
        if missed:
            note_missed(slot, missed)
            return missed_line(t, end, at, missed)
        evidence = answer if answer in (LIVE, LOST) else ERROR
    slot["tries"].append({"at": tm.utc_stamp(tm.utc_now()), "session": evidence})
    if evidence != LIVE:
        return waiting_line(t, end, at, evidence, signed)
    slot["launched"] = launch(setting, hand, folder, at, t, told_lines(folder, day, setting["times"], at, setting))
    wake_after(folder, hand, day, setting["times"], slot["launched"], at)
    return launched_line(t, slot["launched"], was, signed)


def note_missed(slot: dict[str, Any], why: str) -> None:
    """청한 스캔 판을 못 받은 판을 그 칸에 적는다(`missed` — 때 · 까닭). 살펴보기는 안 적는다 — 그 칸 안의 다음 깸(로그온)이 다시 청한다. 칸이 끝날 때까지 한 번도
    못 받았으면 건너뛴 까닭(`brief_state.skip_cause`)이 된다."""
    slot["missed"] = {"at": tm.utc_stamp(tm.utc_now()), "why": why}


def session_now(slot: dict[str, Any], start: datetime, since: datetime | None, hand: pathlib.Path, at: datetime) -> str | None:
    """이 칸에서 쓸 사내 세션의 답 — 그 칸에서 처음 보는 스캔 판의 답이 있으면 그것, 없으면 틈(`spaced`)을 지켜 손에 한 번 묻는다. 틈이 안 지났으면
    None — 이 판은 안 살펴본다."""
    seen = D.answer_since(looked_after(slot, start, since))
    if seen in (LIVE, LOST):
        return seen
    return look(hand) if spaced(slot, at) else None


def self_login(day: dict[str, Any], slot: dict[str, Any], order: int, evidence: str, hand: pathlib.Path | None,
               at: datetime) -> tuple[str, str, dict[str, Any] | None]:
    """띄우기 앞의 스스로 로그인 — 부를 판이면(`login_due`) 입구를 한 번 부르고 그 끝을 적는다(끊긴 세션 앞의 부름이면 `lost`). 내는 것 — (그 뒤의 세션
    답, 부르기 전의 답, 입구의 끝 — 안 불렀으면 None)."""
    due = login_due(day, slot, order, evidence)
    if not due:
        return evidence, evidence, None
    signed = sign_in(hand, at)
    if evidence == LOST:
        signed["lost"] = True
    (day if due == LOGIN_DAILY else slot)["login"] = signed   # 적힌 자리는 다시 안 부른다 — 그날 장부나 그 칸
    return session_after(signed, evidence, hand), evidence, signed


def session_after(signed: dict[str, Any], was: str, hand: pathlib.Path | None) -> str:
    """입구를 부른 뒤의 세션 답 — 섰으면 살았다. 못 세웠는데 부르기 전에 살아 있었으면 손에 다시 묻는다 — 평소 Edge 로그인이 포트 창의 메일을
    끊고 입구가 다시 못 세웠을 수 있다."""
    if signed["ok"]:
        return LIVE
    return look(hand) if was == LIVE else was


def missed_line(t: str, end: datetime, at: datetime, missed: str) -> str:
    """청한 스캔 판이 안 돈 판 끝의 한 줄 — 왜(`SCAN_MISSED_WORDS`) · 언제까지 다시 청하나(그 칸 안의 로그온 · 대화의 「보고해 줘」)."""
    return (f"[보고 예약 — {t} 보고: 메일함 스캔 한 판을 못 받아 못 띄웠다({SCAN_MISSED_WORDS[missed]}) · {end_words(end, at)} 안에 로그온하면 "
            "다시 청한다 · 지금 보시려면 대화에서 「보고해 줘」]")


def launched_line(t: str, got: dict[str, Any], was: str, signed: dict[str, Any] | None) -> str:
    """띄운 판 끝의 한 줄 — 띄웠나와 왜 그 판이었나(세션이 있었다 · 스스로 로그인했다 · 입구를 먼저 불렀다) · 출력 자리."""
    if got.get("error"):
        return f"[보고 예약 — {t} 보고를 띄우지 못했다: {got['error']}]"
    why = ("사내 세션이 없어 스스로 로그인한 뒤 메일함을 다시 읽고" if was == LOST else "로그인 입구를 먼저 불렀고") if signed and signed["ok"] else "사내 세션이 있어"
    return f"[보고 예약 — {t} 보고: {why} {by_app(got)}일일 보고를 띄웠다 · 출력 {got['log']}]"


def waiting_line(t: str, end: datetime, at: datetime, evidence: str, signed: dict[str, Any] | None) -> str:
    """못 띄운 판 끝의 한 줄 — 왜(세션 없음 · 손 오류 · 이 판의 스스로 로그인이 안 섰다 · 섰는데 그 뒤 메일함 읽기가 졌다) · 언제까지 기다리나."""
    tried = ("" if signed is None else f" · 스스로 로그인이 안 섰다({signed['said']})" if not signed["ok"] else
             " · 스스로 로그인은 섰는데 그 뒤 메일함 읽기가 졌다 — 이 시각에는 다시 로그인하지 않는다")
    return (f"[보고 예약 — {t} 보고: {MISS_WORDS[evidence]} 못 띄웠다{tried} · {end_words(end, at)} 안에 로그온하면 그 판이 "
            "다시 본다 · 지금 보시려면 대화에서 「보고해 줘」]")
