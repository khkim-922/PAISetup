"""바꾸기는 다 미리 보기 → 확인 열쇠 → 실행 한 꼴로 돈다 — 짝의 표(`PAIRS`)와, 지금 판이 미리 본 판과 다르면 아무것도 안 바꾸고 멈추는 자리. 짝마다의 말과 걸음은 `pair_*` 가 든다."""

from __future__ import annotations

import functools
from typing import NamedTuple

from ep_command import EXIT_STALE
from mail_args import open_mailbox
from mail_facts import APPLY_COMMAND, PREVIEW_COMMAND
from mail_receipts import receipt_parts, receipt_settled, receipt_shown, receipt_state
from mail_stop import Stop
from mail_token import token
from pair_folder import folder_change, folder_done, folder_fields, folder_kind, folder_parts, folder_plan, folder_shown
from pair_mark import mark_change, mark_done, mark_parts, mark_plan, mark_settled, mark_shown, mark_state
from pair_move import (mails_fields, move_change, move_done, move_fields, move_parts, move_plan, move_shown, restore_change, restore_done,
                       restore_got, restore_parts, restore_plan, restore_shown, trash_change, trash_done, trash_parts, trash_plan,
                       trash_shown)
from pair_recall import recall_change, recall_done, recall_plan
from pair_resend import resend_change, resend_done, resend_parts, resend_plan, resend_shown
from pair_rule import rule_change, rule_done, rule_fields, rule_got, rule_kind, rule_parts, rule_plan, rule_shown

KEY_LINE = "확인 열쇠: {key}"   # 미리 보기가 사람에게 보이는 열쇠 줄 — 실행은 같은 인자에 --confirm 으로 그 열쇠를 받는다
ASK_LINE = "사람이 {asks} 같은 인자에 apply-{verb} · --confirm <열쇠> 로 {does}."   # 미리 보기의 맺음 줄
STALE_LINE = "확인 열쇠가 지금 {stale}. preview-{verb} 로 다시 보이고 확인받는다"   # 열쇠가 지금 판과 다른 실행의 멈춤 말
SETTLED_PREVIEW = "{state} — 바꿀 것이 없다."   # 이미 바라는 판이라 미리 보기가 열쇠를 안 내는 말
SETTLED_APPLY = "{state} — 바꾸지 않았다."      # 같은 판의 실행 말


def unsettled(plan) -> bool:
    """바꿀 것이 늘 있는 짝의 「이미 그 판인가」 — 늘 거짓이다."""
    return False


def no_fields(*_) -> dict:
    """--json 에 짝만의 칸을 더하지 않는 짝의 자리."""
    return {}


class Pair(NamedTuple):
    """바꾸기 짝 하나가 한 꼴(``preview_pair`` · ``apply_pair``)에 대는 것 — 짝마다 다른 조각과 말 몫이다.

    ``plan(args, box, inbox)`` → 그 짝의 계획 · ``parts(계획)`` → 확인 열쇠의 재료(``token`` 의 인자) · ``shown(계획, 이미)`` → 미리 보기의
    줄들(열쇠 줄 앞) · ``change(box, inbox, args, 계획)`` → 바꾸고 다시 본 결과 · ``done(계획, 결과, 열쇠)`` → 「됐다」 줄들.
    ``settled(계획)`` 은 이미 바라는 판이라 바꿀 것이 없나(셈), ``state(계획)`` 은 그 판의 말이다. ``asks`` · ``does`` 는 맺음 줄(``ASK_LINE``)의,
    ``stale`` 은 열쇠가 어긋난 멈춤(``STALE_LINE``)의 몫이다. --json 의 칸 — ``kind(계획)`` 은 바꿈의 갈래 낱말(없으면 짝 이름),
    ``preview_fields(계획)`` · ``apply_fields(계획, 결과)`` 는 미리 보기 · 실행이 더하는 짝만의 칸이다."""
    plan: object
    parts: object
    shown: object
    change: object
    done: object
    asks: str
    does: str
    stale: str
    settled: object = unsettled
    state: object = None
    kind: object = None
    preview_fields: object = no_fields
    apply_fields: object = no_fields


def kind_of(verb: str, pair: Pair, plan) -> str:
    """--json 의 바꿈의 갈래 — 짝이 계획으로 가르면(``kind``) 그 낱말, 아니면 짝 이름."""
    return pair.kind(plan) if pair.kind else verb


def preview_pair(verb: str, args, inbox) -> dict:
    """미리 보기 — 메일함을 열어 짝(``PAIRS[verb]``)의 계획을 세우고 바뀔 판을 보인다. 이미 그 판이면 그렇다고만, 아니면 확인 열쇠와
    맺음 줄을 낸다. 아무것도 안 바꾼다."""
    pair = PAIRS[verb]
    plan = pair.plan(args, open_mailbox(args, inbox), inbox)
    settled = pair.settled(plan)
    key = None if settled else token(*pair.parts(plan))
    shown = pair.shown(plan, settled)
    show_lines(shown)
    show_lines(word_preview_end(verb, pair, plan, settled, key))
    return {"kind": kind_of(verb, pair, plan), "key": key, "settled": settled, "lines": shown, **pair.preview_fields(plan)}


def apply_pair(verb: str, args, inbox) -> dict:
    """실행 — 메일함을 열어 짝(``PAIRS[verb]``)의 계획을 다시 세우고, 이미 그 판이면 그렇다고만 낸다. 아니면 지금 판의 열쇠가 미리 본
    열쇠(``--confirm``)와 같을 때만(``refuse_stale``) 바꾸고 다시 본 결과를 낸다."""
    pair = PAIRS[verb]
    box = open_mailbox(args, inbox)
    plan = pair.plan(args, box, inbox)
    if pair.settled(plan):
        show_lines([SETTLED_APPLY.format(state=pair.state(plan))])
        return {"kind": kind_of(verb, pair, plan), "key": None, "settled": True}
    key = refuse_stale(verb, pair, plan, args.confirm)
    got = pair.change(box, inbox, args, plan)
    show_lines(pair.done(plan, got, key))
    return {"kind": kind_of(verb, pair, plan), "key": key, "settled": False, **pair.apply_fields(plan, got)}


def refuse_stale(verb: str, pair: Pair, plan, confirm: str) -> str:
    """지금 판의 확인 열쇠 — 미리 본 열쇠(``confirm``)와 다르면 Stop(4 · 아무것도 안 바꿨다). 짝의 실행이 다 이 한 자리로 가른다."""
    key = token(*pair.parts(plan))
    if key != confirm:
        raise Stop(EXIT_STALE, STALE_LINE.format(stale=pair.stale, verb=verb))
    return key


def word_preview_end(verb: str, pair: Pair, plan, settled: bool, key: str | None) -> list[str]:
    """미리 보기의 끝 줄 — 이미 그 판이면(``settled``) 그 말 하나, 아니면 열쇠(``key``) 줄과 맺음 줄."""
    if settled:
        return [SETTLED_PREVIEW.format(state=pair.state(plan))]
    return [KEY_LINE.format(key=key), ASK_LINE.format(asks=pair.asks, verb=verb, does=pair.does)]


def show_lines(lines) -> None:
    """줄들을 차례로 낸다."""
    for line in lines:
        print(line)


# 바꾸기 짝의 표 — 짝마다 한 줄(``Pair``). 미리 보기 · 실행 명령(preview-<짝> · apply-<짝>)이 이 표로 선다
PAIRS = {
    "mark": Pair(mark_plan, mark_parts, mark_shown, mark_change, mark_done, "이 한 통을 바꾸자고 하면", "바꾼다",
                 "메일 상태와 다르다 — 바꾸지 않았다", settled=mark_settled, state=mark_state),
    "folder": Pair(folder_plan, folder_parts, folder_shown, folder_change, folder_done, "이대로 하자고 하면", "바꾼다",
                   "폴더와 다르다 — 바꾸지 않았다", kind=folder_kind, preview_fields=folder_fields, apply_fields=folder_fields),
    "move": Pair(move_plan, move_parts, move_shown, move_change, move_done, "이 목록 그대로 옮기자고 하면", "옮긴다",
                 "메일 자리와 다르다 — 옮기지 않았다", preview_fields=move_fields),
    "trash": Pair(trash_plan, trash_parts, trash_shown, trash_change, trash_done, "이 목록 그대로 지우자고 하면", "휴지통에 보낸다",
                  "메일 자리와 다르다 — 지우지 않았다", preview_fields=mails_fields),
    "restore": Pair(restore_plan, restore_parts, restore_shown, restore_change, restore_done, "이 목록 그대로 되살리자고 하면", "되살린다",
                    "고른 메일과 다르다 — 되살리지 않았다", preview_fields=mails_fields, apply_fields=restore_got),
    "rule": Pair(rule_plan, rule_parts, rule_shown, rule_change, rule_done, "이대로 하자고 하면", "바꾼다",
                 "규칙과 다르다 — 바꾸지 않았다", kind=rule_kind, preview_fields=rule_fields, apply_fields=rule_got),
    "recall": Pair(recall_plan, functools.partial(receipt_parts, "recall"), functools.partial(receipt_shown, "회수"), recall_change,
                   recall_done, "이 분들께 간 메일을 거두자고 하면", "회수한다",
                   "수신상태와 다르다(그 사이 읽으셨거나 회수됐다) — 회수하지 않았다", settled=receipt_settled, state=receipt_state),
    "resend": Pair(resend_plan, resend_parts, resend_shown, resend_change, resend_done,
                   "이 분들께 다시 보내자고 하면", "다시 보낸다",
                   "수신상태 · 이 PC 의 재발송 기록과 다르다(그 사이 읽으셨거나 이미 다시 보냈다) — 다시 보내지 않았다",
                   settled=receipt_settled, state=receipt_state),
}


def pair_commands(pair: str) -> tuple[tuple[str, functools.partial], tuple[str, functools.partial]]:
    """짝 하나의 미리 보기 · 실행 명령 — (이름, 손) 둘. 이름은 `mail_facts` 의 틀에서 짓는다."""
    return ((PREVIEW_COMMAND.format(pair=pair), functools.partial(preview_pair, pair)),
            (APPLY_COMMAND.format(pair=pair), functools.partial(apply_pair, pair)))
