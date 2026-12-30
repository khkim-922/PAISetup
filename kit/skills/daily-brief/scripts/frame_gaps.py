"""보고를 지은 모델에게 고치라고 할 것을 줄마다 찾는다 — 꼴이 틀린 맡길 일 · 사람 칸 · 경위 줄, 글이 없는 답장, 카드에 안 달린 답할 메일, 근거가 안 보이는 수, 깨진 고르실 말, 메일로 온 기한인데 누가 기다리는지 안 적힌 카드, 메일이 여럿인데 어느 메일의 일인지 안 적힌 카드이고 경고의 말은 `window_words` 가 짓는다."""

from __future__ import annotations

from brief_cards import WAIT_ME, WAIT_THEM, card_name, item_key
from brief_inline import mails_in, plain, readable
from brief_letter import letter_of, unseen_numbers
from brief_people import people_in
from brief_sections import PASSED, names_section
from brief_sheet import TABLE, said_lines, split_fields
from brief_tasks import ROW_BAD, Task, row_shape, task_cells
from brief_text import Item
from frame_card import ASK_ROW, TODO, Card
from render_ink import Ink
from task_kinds import MEETING


def note(c: Card, ink: Ink) -> None:
    """꼴이 틀린 줄 · 맡길 일 · 사람 칸은 적힌 그대로, 메일의 글에서 메울 것은 말로. 눌러 맡기실 일의 수도 센다 — 코드가 세운 회의 한 장은 뺀다."""
    ink.bad_sheets += c.sheet.bad
    ink.bad_tasks += [f"{t.field}: {t.written}" for t in c.tasks if row_shape(t, None) == ROW_BAD]
    ink.bad_people += [f"{label}: {value}" for label, value in c.facts if label in (WAIT_ME, WAIT_THEM) and people_in(value) is None]
    ink.letter_gaps += letter_gaps(c.item, c.tasks)
    if c.tab == TODO and c.slot and c.slot.due and mails_in(c.words()) and not {WAIT_ME, WAIT_THEM} & c.names():
        ink.no_wait.append(f"「{c.name}」")
    if c.kind != ASK_ROW and not names_section(c.sub, PASSED) and item_key(c.item) is None and mails_in(c.words()):   # 물음은 여러 일에 걸치기도 하고, 훑고 넘긴 줄에는 이을 것이 없다
        ink.no_work.append(f"「{readable(c.name)}」")
    ink.tasks += sum(t.row is not MEETING for t in c.runs)


def letter_gaps(it: Item, tasks: list[Task]) -> list[str]:
    """줄 하나의 메일 글에서 모델이 메울 것 — 글 없는 답장 · 카드에 안 달린 답할 메일 · 카드에 근거가 안 보이는 수 · 붙을 자리가 아닌 글."""
    seen = plain(" ".join([it.text, *task_cells(it.subs)[1], *said_lines(it)]))      # 맡길 일의 줄은 근거가 아니다 — 할 말은 비서의 글이고 메일 번호의 숫자가 섞인다
    linked = set(mails_in(" ".join([it.text, *it.subs])))
    out = []
    for t in tasks:
        if not t.row.letter:
            continue
        name = f"「{t.card}」 {t.row.short}"
        if t.letter is None:
            out.append(f"{name}: 글이 없다")
            continue
        if t.mail and t.mail not in linked:
            out.append(f"{name}: 답할 메일의 링크가 카드에 없다")
        if t.asked:
            out.append(f"{name}: 「여쭘:」의 답이 글에 안 선다 — 답마다 글이 달라지면 「여쭘:」을 빼고 그 답들을 글 안의 정하실 말 한 자리로 둔다")
        unseen = unseen_numbers(t.letter, seen)
        if unseen:
            out.append(f"{name}: 카드에 근거가 없는 수 {' · '.join(unseen)}")
    broken = sum((made := letter_of(lines)) is not None and made.broken for lines in it.letters.values())
    if broken:
        out.append(f"「{card_name(it)}」: 정하실 말의 표시가 깨졌다 — 한 줄 안에서 {{?…}} 로 닫고 겹치지 않는다")
    tables = sum(sub in it.letters for label, _, sub in split_fields(it.subs)[0] if label == TABLE)
    if len(it.letters) > sum(t.letter is not None for t in tasks) + broken + tables:
        out.append(f"「{card_name(it)}」: 답장 · 새 메일 칸이 아닌 줄 아래의 글은 창에 안 선다 — 그 칸의 꼴이 맞나, 글의 줄마다 들여 쓴 「> 」 가 섰나를 본다")
    return out
