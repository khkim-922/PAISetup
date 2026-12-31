"""회사 메일 손의 답 받기 — 그 손의 미리 보기와 실행이 `--json` 으로 낸 답을 잡아 둘 바꿈 · 맺을 결과로 옮긴다. 답이 아니거나 칸이 다르면
`Refused` · `Mismatch` 를 까닭의 이름과 값으로 올린다(문장은 `journal_words.py` 가 고른다).

    answer, said = answer_of(text)                 # 받은 글 → (손의 답 · 답이 아니면 None, 사람에게 다시 보일 글)
    hold = read_preview(kind, answer) · piece, body = read_shown(kind, answer, to) · outcome, more = read_applied(hold, answer)

칸의 원본은 회사 메일 스킬 `scripts/mail.py` 의 `--json` 답(머리말 「무엇을 내나」 · 짝마다의 `preview_fields` · `apply_fields` 는 곁 `mail_pairs.py`)이다.
"""

from __future__ import annotations

import json
from typing import Any

import journal_const as c
from journal_const import DONE, FOLDER_KINDS, HAND_EXIT_OK, HAND_EXIT_STALE, MAIL_KINDS, MOVE, RESTORE, RULE_ADD, RULE_EDIT, TRASH, UNKNOWN, Mismatch, Refused


def answer_of(text: str) -> tuple[dict[str, Any] | None, str]:
    """받은 글 → (손의 답, 사람에게 다시 보일 글). 답은 JSON 한 줄이라 끝 줄에 선다 — 앞의 줄(표준 오류를 함께 흘린 경고)은 건너뛴다. 답이
    아니면 (None, 받은 글 그대로)."""
    lines = [x for x in text.splitlines() if x.strip()]
    try:
        got = json.loads(lines[-1]) if lines else None
    except ValueError:
        got = None
    if isinstance(got, dict) and isinstance(got.get("said"), str):
        return got, got["said"]
    return None, text


def mail_fields(kind: str, answer: dict[str, Any]) -> dict[str, Any]:
    """메일을 건드리는 미리 보기의 칸 — 옮기기면 받을 자리(`to` · 받은편지함은 빈 것), 그리고 메일마다의 번호 · 지금 자리(`mails`). 되살리기는
    번호만 적는다 — 메일이 지금 휴지통에 있다."""
    mails = [{"unid": m["unid"]} if kind == RESTORE else {"unid": m["unid"], "place": m["place"], "folder": m["folder"]} for m in answer["mails"]]
    return {"to": answer["to"], "mails": mails} if kind == MOVE else {"mails": mails}


def read_preview(kind: str, answer: dict[str, Any] | None) -> dict[str, Any]:
    """미리 보기의 답 → 잡아 둘 바꿈 — 종류 · 확인 열쇠 · 종류마다의 칸(메일 · 폴더 경로 · 규칙의 판). 답이 아니거나 칸이 빠졌으면 · 다른 종류의
    답이면 · 열쇠가 없으면(이미 바라는 판이라 바꿀 것이 없다) `Refused`."""
    if answer is None:
        raise Refused(c.WHY_IS_ANSWER)
    if answer.get("kind") != kind:
        raise Refused(c.WHY_IS_KIND, kind=kind)
    if not answer.get("key"):
        raise Refused(c.WHY_IS_KEY)
    hold: dict[str, Any] = {"kind": kind, "key": answer["key"]}
    try:
        if kind in MAIL_KINDS:
            hold.update(mail_fields(kind, answer))
        elif kind in FOLDER_KINDS:
            hold["path"] = answer["path"]
        else:
            hold["rule"] = {k: v for k, v in answer["rule"].items() if v is not None}
    except (KeyError, TypeError, AttributeError) as exc:
        raise Refused(c.WHY_IS_ANSWER) from exc
    return hold


def preview_body(answer: dict[str, Any]) -> list[str]:
    """미리 보기에서 사람에게 보일 몸 — 답이 보인 줄(`lines`)의 머리 다음 줄들. 꼴은 `read_preview` 가 먼저 댔다고 본다."""
    return [x for line in answer["lines"] for x in line.splitlines() if x.strip()][1:]


def read_shown(kind: str, answer: dict[str, Any] | None, to: str | None) -> tuple[dict[str, Any], list[str]]:
    """`show` 가 받는 미리 보기의 답 → (적을 조각, 보일 몸). 옮기기 조각은 휴지통 미리 보기도 받는다(받을 자리는 `to` — 안 줬으면 `Refused`)."""
    if kind == MOVE and answer is not None and answer.get("kind") == TRASH:
        if to is None:
            raise Refused(c.WHY_IS_TARGET_MISSING)
        return {**read_preview(TRASH, answer), "kind": MOVE, "to": to}, preview_body(answer)
    return read_preview(kind, answer), preview_body(answer)


def read_applied(hold: dict[str, Any], answer: dict[str, Any] | None) -> tuple[str | None, dict[str, Any]]:
    """실행의 답 → (결과 · 안 바뀌었으면 None, 더 적을 것). 판이 바뀌어 안 바꿨다(종료 4)면 None, 됐다(종료 0 · 바꿀 것이 있던 판)면 열쇠가
    잡아 둔 미리 보기의 것과 같을 때만 됐다(다르면 `Mismatch`), 그 밖(멈춤 · 이미 바라는 판 · 답이 아니다)은 결과 모름."""
    if answer is not None and answer.get("code") == HAND_EXIT_STALE:
        return None, {}
    if answer is None or answer.get("code") != HAND_EXIT_OK or answer.get("settled"):
        return UNKNOWN, {}
    if answer.get("key") != hold.get("key"):
        raise Mismatch(c.WHY_IS_APPLIED_KEY, got=answer.get("key"), want=hold.get("key"))
    more: dict[str, Any] = {}
    if hold["kind"] in (RULE_ADD, RULE_EDIT) and answer.get("rule_unid"):
        more["rule_unid"] = answer["rule_unid"]
    if hold["kind"] == RESTORE and answer.get("elsewhere"):
        more["elsewhere"] = len(answer["elsewhere"])
    return DONE, more
