"""올라온 보고를 검토한 카드를 챙겨 둔 자료에 대어 본다 — 「안 맞음」은 자료의 글로 다시 셈해 정말 안 맞는 것만 남기고, 자료가 없는 검토 · 파고들기 단추는 떼며, 수를 맞대는 셈은 `doubts` 가 한다. 자료가 없는 단추는 뗀다 — 누르시면 빈손으로
열리는 대화를 두지 않는다."""

from __future__ import annotations

import pathlib

import card_rows as R
import doubts
import material as M
from brief_put import PUT_SPLIT
from report_card import DOUBT_FIELD
from task_kinds import DIVE_FIELD, MAT_MARK, REVIEW_FIELD


def check(rows: list[str], folder: pathlib.Path) -> list[str]:
    """카드마다 — 자료를 찾고 「안 맞음」을 맞대 본다. `rows` 를 고친다. 모델에게 할 말들을 낸다."""
    said = []
    for card in reversed(R.cards(rows)):
        cells = R.facts(rows, card)
        text = ""
        for i, label, value in cells:
            if label in (REVIEW_FIELD, DIVE_FIELD) and (mat := mat_of(value)) and M.sheet_of(folder, mat):
                text = text or M.texts_of(folder, mat)
        for i, label, value in reversed(cells):
            if label in (REVIEW_FIELD, DIVE_FIELD):
                said += missing(rows, i, label, value, folder)
            elif label == DOUBT_FIELD:
                said += weigh(rows, i, value, text)
    return said


def mat_of(value: str) -> str:
    """칸이 든 묶음 이름 — 없으면 빈 글."""
    return next((p.strip()[len(MAT_MARK):].strip() for p in value.strip().strip("`").split(PUT_SPLIT) if p.strip().startswith(MAT_MARK)), "")


def missing(rows: list[str], i: int, label: str, value: str, folder: pathlib.Path) -> list[str]:
    """그 이름의 자료가 없으면 그 줄을 뗀다 — 글에는 이름만 남고, 자리는 넘길 때 선다(`brief_files.with_materials`)."""
    mat = mat_of(value)
    if not mat or M.sheet_of(folder, mat) is None:
        R.drop_row(rows, i)
        return [f"경고: 「{label}」의 자료({mat or '적지 않음'})가 없어 그 줄을 뺐다 — 자료를 챙긴 명령이 낸 줄을 그대로 옮긴다"]
    return []


def weigh(rows: list[str], i: int, value: str, text: str) -> list[str]:
    """「안 맞음」 하나 — 자료로 다시 셈해 안 맞으면 확인한 말로 바꾸고, 맞거나 자료에 없는 말이면 뺀다. 반올림 탓일 수 있으면 두고 그렇다고 말한다. 댈 자료가 없는 카드(메일끼리 견준 것)면 표에 안 세우고 카드의 점으로 옮긴다."""
    if PUT_SPLIT not in value:                     # 앞서 확인해 바꿔 둔 줄이 다시 왔다
        return []
    if not text:
        rows[i] = rows[i][:rows[i].index(DOUBT_FIELD)] + doubts.plain(value)
        return []
    words, why = doubts.checked(value, text)
    if not words:
        R.drop_row(rows, i)
        return [f"경고: 「안 맞음」 하나를 뺐다({why}) — {value[:80]}"]
    rows[i] = rows[i][:rows[i].index(DOUBT_FIELD)] + f"{DOUBT_FIELD}: {words}"
    return [f"경고: 「안 맞음」 하나가 반올림 탓일 수 있다({why}) — {value[:80]}. 사람 · 건수처럼 딱 떨어지는 수면 그대로 두고, 반올림된 수면 그 줄을 뺀다"] if why else []
