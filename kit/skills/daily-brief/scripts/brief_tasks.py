"""카드에 적힌 맡길 일(답장 · 전달 · 회의실 · 일정 넣기 · 검토 · 대화로 할 일 따위)을 읽어 누르시면 무엇을 누구에게 하나와 넘길 값을 정하고, 카드에서 받는 분이나 붙임을 빼신 것을 거기에 맞춘다 — 꼴이 틀린 일은 못 맡기는 줄로 둔다. 종류마다의
말과 값의 차례는 `task_kinds` 가 든다. 칸의 꼴은 스킬 폴더의 `lane.md` 「맡길 일」이, 종류마다의 값의 차례와 셈은 `task_kinds` 가 든다."""

from __future__ import annotations

import dataclasses
import hashlib
from dataclasses import dataclass

from brief_cards import SLOT_FIELD, card_head, card_name, split_facts, take_fields
from brief_const import ASK_BACK, DEED_REPLY_ALL, FOR_REVIEW
from brief_inline import plain, with_numbers
from brief_letter import Letter, letter_of, same_question
from brief_put import PUT_SPLIT, Put, no_time_of, put_of
from brief_sections import report_items
from brief_sheet import Question, Sheet, read_sheet, said_lines, split_fields
from brief_text import Item, Report, parse
from day_plan import MEET, slot_of
from task_kinds import BAD, DO_FIELD, FIELD_KINDS, MEETING, NAMED, REPLY, VIA_NONE, VIA_PUT, VIA_TALK, Cells, Kind, changed, filled, words_of

# 맡길 일 — 카드의 낱낱 가운데 종류 표가 대는 칸(`task_kinds.DO_FIELD` · `FIELD_KINDS`). 무엇을 · 어느 갈래로 맡길지는 보고를 짓는 모델이
# 적고, 창은 적힌 것을 보이고 누름을 남길 뿐이다 — 종류를 짐작하거나 꼴이 틀린 줄을 고쳐 읽지 않는다
TASK_FIELDS = (DO_FIELD, *FIELD_KINDS)
TOP_MARK = "추천"                               # 받는 종류(`Kind.topped`)의 칸 끝에 붙여 부탁 칸에 미리 세운다 — 보고 하나에 하나까지
LETTER_HEAD = "써 둔 답장 글:"
TASK_ID_LEN = 12                               # 일의 번호 — 카드 머리 · 칸의 차례 · 칸의 글에서 낸 해시의 앞
# 창의 할 일 줄 하나의 꼴(`row_shape`) — 꼴이 틀린 칸 · 「대화로 할 일」 · 그 가운데 부탁 칸의 추천 · 열쇠를
# 못 받은 일정 넣기 · 누를 수 있는 일정 넣기 · 누를 수 있는 다른 일. 줄을 짓는 쪽과 세는 쪽은 이 이름으로만 가른다
ROW_BAD, ROW_TALK, ROW_TALK_TOP, ROW_UNKEYED, ROW_PUT, ROW_RUN = ("bad", "talk", "talk-top", "unkeyed", "put", "run")


@dataclass(frozen=True)
class Task:
    """카드에 적힌 맡길 일 하나 — 칸의 값과 그 종류의 줄, 거기서 셈한 것, 그것이 든 카드. 꼴이 틀린 칸은 종류가 `BAD` 다 — 적힌 글 그대로 서고 맡길 수 없다."""
    field: str                      # 칸 이름 — `TASK_FIELDS`
    row: Kind                       # 종류의 줄 — 넘기는 길 · 창의 말 · 결과 이름표는 여기서 읽는다
    written: str                    # 칸의 값 그대로
    cells: Cells                    # 이름 붙은 값 — 카드에서 고치신 것을 여기에 댄다(`edited`)
    line: str                       # 사람이 읽는 「무엇을 하나」 — 누르시면 이 줄의 값 그대로 끝까지 한다
    cons: str                       # 누르시면 무엇이 되나
    values: tuple[tuple[str, str], ...]   # 뒤의 실행에 넘길 값 — 칸마다 (이름, 적힌 그대로의 값)
    facts: tuple[tuple[str, str], ...]    # 정해 둔 것 — (이름, 사람이 읽는 값)
    people: str                     # 사람 칸의 분들 — 사람이 읽는 이름
    deed: dict | None               # 모델 없이 끝낼 값(`Kind.deed`)
    put: Put | None = None          # 「일정 넣기」의 값 — 일정 손 미리 보기 답 그대로
    top: bool = False               # 칸 끝에 붙은 추천 표
    letter: Letter | None = None    # 메일의 글 — 글을 드는 종류(`Kind.letter`)의 칸 아래 선 것
    body: str = ""                  # 고르신 말까지 채운 글 — 창 곁의 손이 넘기기 직전에 채운다(`Letter.filled`)
    own: bool = False               # 그 글을 창에서 직접 고치셨나 — 보신 그대로 나간다
    asked: str = ""                 # 카드의 「여쭘:」 물음 — 있으면 고르신 답이 있어야 넘긴다
    id: str = ""                    # 일의 번호(`task_id`)
    card: str = ""                  # 카드 제목(맨글자)
    num: str | None = None          # 카드에 쓴 번호
    evidence: tuple[str, ...] = ()  # 카드의 근거 — 머리 · 점 · 칸의 맨글자(메일 링크는 「글 (메일 번호 …)」 · 사람 링크는 「이름 <주소>」)
    lines: tuple[str, ...] = ()     # 카드의 머리와 맡길 일 밖의 낱낱 — 보고 글에 적힌 그대로(메일 · 사람 링크가 든다)

    @property
    def start(self) -> str:
        """시작 시각(서울 벽시계) — 때가 없는 일이면 빈 글."""
        return self.cells.start

    @property
    def end(self) -> str:
        """끝 시각 — 때가 없는 일이면 빈 글."""
        return self.cells.end

    @property
    def title(self) -> str:
        """적은 제목 — 없는 종류면 빈 글."""
        return self.cells.title

    @property
    def mail(self) -> str:
        """답할 · 전달할 메일의 번호(대문자)."""
        return self.cells.mail

    @property
    def name(self) -> str:
        """비서가 지은 일의 이름(`Kind.named`)."""
        return plain(self.cells.name)

    @property
    def kind(self) -> str:
        """종류 이름 — 꼴이 틀린 칸이면 빈 글. 기록 · 뒤의 실행 · 창이 이 이름으로 적는다."""
        return self.row.name

    @property
    def label(self) -> str:
        """사람이 읽는 일의 이름 — 비서가 지은 이름, 없으면 종류 이름."""
        return self.name or self.kind

    def run_lines(self) -> list[str]:
        """뒤에서 하는 실행에 줄 카드의 줄 — 적힌 그대로의 머리 · 낱낱 뒤에 그 일의 값을 「이름: 값」 한 줄씩. 실행이 방과 사람을 다시 찾지 않고, 답할
        메일을 카드의 근거 메일 가운데서 짐작하지 않는다."""
        return [*self.lines, *(f"{name}: {value}" for name, value in self.values)]

    def words(self) -> str:
        """「대화로 열기」가 보낼 말 — 사람이 하는 말 한 줄, 가르는 줄(`ASK_BACK`) 밑에 넘길 값과 카드의 근거. 밑의 것은 창 곁의 손이 파일로
        옮긴다(`asks.apart`)."""
        return "\n".join((self.line, "", ASK_BACK, *(f"{name}: {value}" for name, value in self.values), *self.evidence))


def cell_text(value: str) -> str:
    """맡길 일 칸의 값에서 읽을 글 — 앞뒤 빈칸과 값을 감싼 「`」를 걷은 그대로."""
    return value.strip().strip("`").strip()


def named_kind(written: str) -> tuple[Kind | None, str | None]:
    """「바로 할 일」 칸의 글(`cell_text`) → (첫 값이 이름인 종류 · 모르는 이름이면 None, 이름 뒤의 글 · 「 | 」가 없으면 None)."""
    name, sep, rest = written.partition(PUT_SPLIT)
    return NAMED.get(name.strip()), (rest if sep else None)


def put_in(field_name: str, value: str) -> Put | None:
    """칸 하나가 든 넣을 일정 — 「일정 넣기」 칸이 아니거나 꼴이 틀렸으면 None."""
    if field_name != DO_FIELD:
        return None
    row, rest = named_kind(cell_text(value))
    return put_of(rest) if row is not None and row.via == VIA_PUT and rest is not None else None


def cell_row(field_name: str, written: str, put: Put | None) -> tuple[Kind, Cells, bool]:
    """칸 하나 → (종류의 줄, 이름 붙은 값, 추천 표). 칸 이름이 종류를 정하면(`FIELD_KINDS`) 칸 전체가 그 종류의 값이고 — 끝에서부터 갈라 앞 값에
    「 | 」가 들어도 읽는다 — 「바로 할 일」이면 첫 값이 종류의 이름이다. 모르는 이름이거나 값의 차례 · 꼴이 안 맞으면 `BAD`(값은 빈 것)."""
    row, top = FIELD_KINDS.get(field_name), False
    if row is not None:
        values = [x.strip() for x in written.split(PUT_SPLIT)]
        top = row.topped and len(values) > 1 and values[-1] == TOP_MARK
        values = values[:-1] if top else values
        first = max(1, len(values) - len(row.cells) + 1)
        parts = (PUT_SPLIT.join(values[:first]).strip(), *values[first:])
    else:
        row, rest = named_kind(written)
        parts = () if rest is None else tuple(x.strip() for x in rest.split(PUT_SPLIT))
    cells = row.read(parts, put) if row is not None else None
    return (BAD, Cells(), top) if cells is None else (row, cells, top)


def task_of(field_name: str, value: str, letter: list[str] | None = None, asked: str = "") -> Task:
    """칸 하나 → Task — `letter` 는 그 칸 아래 선 메일의 글, `asked` 는 카드의 물음이다. 어느 카드의 일인가(번호 · 근거)는 `read_card` 가 단다."""
    written, put = cell_text(value), put_in(field_name, value)
    row, cells, top = cell_row(field_name, written, put)
    made = letter_of(letter) if letter and row.letter else None
    if made is not None and made.broken:            # 고르실 자리가 글자로 남은 글 — 맡기면 그대로 메일에 선다
        row, cells, top, made = BAD, Cells(), False, None
    if asked and put is not None:                  # 답을 고르셔야 때가 서는 약속 — 적힌 때로 넣으면 고르신 답이 버려진다
        row, cells, top = BAD, Cells(), False
    return Task(field=field_name, row=row, written=written, put=put, top=top, letter=made, asked="" if row.beside else asked, **reckoned(row, cells, put, written))


def reckoned(row: Kind, cells: Cells, put: Put | None, written: str) -> dict:
    """이름 붙은 값에서 셈하는 `Task` 의 칸들."""
    people = row.persons(cells)
    words = words_of(cells, people, put, written)
    return {"cells": cells, "line": row.line.format_map(words), "cons": row.cons.format_map(words), "values": filled(row.values, words),
            "facts": filled(row.facts, words), "people": words["people"], "deed": row.deed(cells, people)}


def edited(t: Task, edit: dict) -> Task | None:
    """카드에서 고치신 것(`task_kinds.changed`)을 댄 일 — 줄과 넘길 값이 다 따라 바뀐다. 카드에 없는 것을 가리키면 None."""
    cells = changed(t.row, t.cells, edit)
    if cells is None:
        return None
    new = dataclasses.replace(t, **reckoned(t.row, cells, t.put, t.written))
    return dataclasses.replace(new, deed={**new.deed, "exact": True}) if new.deed and new.deed["hand"] == DEED_REPLY_ALL else new   # 답장 화면이 채우는 명단에는 빼신 분이 든다


# ── 카드 하나 → 맡길 일 ───────────────────────────────────────────────────

def task_cells(subs: list[str]) -> tuple[list[tuple[str, str, str]], list[str]]:
    """낱낱 → (맡길 일의 칸 (이름, 값, 낱낱 그대로), 나머지 낱낱)."""
    return take_fields(subs, TASK_FIELDS)


def evidence_of(it: Item, card: str, points: list[str], facts: list[tuple[str, str]]) -> tuple[str, ...]:
    """카드의 근거 — 카드 이름(`card`)과 때 · 점 · 칸의 맨글자(메일 · 사람 · 방 링크는 번호 · 주소 · id 를 남긴다 — `with_numbers`)."""
    when = card_head(it.text)[1]
    return ((f"— 카드 「{card}」" + (f" — {with_numbers(when)}" if when.strip() else "")),
            *(f"· {with_numbers(x)}" for x in points), *(f"· {k}: {with_numbers(v)}" for k, v in facts))


def task_id(it: Item, pos: int, label: str, value: str, seen: dict[str, int]) -> str:
    """일의 번호 — 카드 머리 · 칸의 차례 · 칸의 글(그 아래 메일의 글까지)에서 낸 해시의 앞. 같은 보고 글이면 창과 창 곁의 손이 같은 번호를 낸다. 한 보고
    안에서 겹친 번호(같은 카드를 두 번 쓴 글)에는 「-n」을 붙이고 `seen` 에 센다."""
    tid = hashlib.sha256(f"{plain(it.text)}\x1f{pos}\x1f{label}\x1f{value}".encode("utf-8")).hexdigest()[:TASK_ID_LEN]
    seen[tid] = seen.get(tid, 0) + 1
    return tid if seen[tid] == 1 else f"{tid}-{seen[tid]}"


def in_letter(q: Question | None, tasks: list[Task]) -> bool:
    """카드의 물음이 글 안의 고르실 말과 같은 물음인가 — 글을 드는 일 하나뿐인 카드에서만. 그러면 글에서 고르신 것이 곧 답이라 물음을 따로 안 세우고 안 기다린다."""
    runs = [t for t in tasks if not t.row.beside and row_shape(t, None) in (ROW_PUT, ROW_RUN)]
    made = runs[0].letter if len(runs) == 1 else None
    return q is not None and not q.ends and made is not None and len(made.choices) == 1 and same_question(q.options, made.choices[0])


@dataclass(frozen=True)
class Card:
    """보고 글의 줄 하나를 한 번 읽은 것."""
    item: Item
    tasks: list[Task]
    points: list[str]               # 앞의 점
    facts: list[tuple[str, str]]    # 끝의 칸 — (이름, 값)
    no_time: bool                   # 시각 없는 모임인가
    sheet: Sheet                    # 제자리에 놓일 줄

    def dated(self) -> bool:
        """약속의 카드인가 — 맡길 일 가운데 때가 든 종류(`Kind.dated`)로 읽힌 것이 있거나, 시각 없는 모임이다."""
        return self.no_time or any(t.row.dated for t in self.tasks)

    def asks_time(self) -> bool:
        """카드에 시각을 여쭙는 말(`render_base.NO_TIME_SAID`)이 서나 — 시각 없는 모임이고 맡길 일이 없다(있으면 그 일의 줄이 선다)."""
        return self.no_time and not self.tasks


def read_card(it: Item, seen: dict[str, int]) -> Card:
    """줄 하나 → `Card`. `seen` 은 한 보고 안에서 일의 번호를 세는 자리다(`task_id`)."""
    cells, rest = task_cells(take_fields(it.subs, (SLOT_FIELD,))[1])      # 「시간표:」는 창의 시간표가 읽는 칸이라 카드의 글 · 근거에 안 선다
    placed, rest = split_fields(rest)
    points, facts = split_facts(rest)
    no_time, facts = no_time_of(facts)
    sheet = read_sheet(placed, it.letters)
    slot, _ = slot_of(it)
    meets = slot is not None and slot.kind == MEET
    if not (cells or meets):
        return Card(it, [], points, facts, no_time, sheet)
    card, asked = card_name(it), sheet.ask.text if sheet.ask else ""
    said = said_lines(it)
    evidence = (*evidence_of(it, card, points, facts), *(f"· {with_numbers(x)}" for x in said))
    tasks = [dataclasses.replace(task_of(label, value, it.letters.get(sub), asked), id=task_id(it, pos, label, "\n".join([value, *it.letters.get(sub, [])]), seen),
                                 card=card, num=it.num, evidence=evidence, lines=(it.text, *rest, *said))
             for pos, (label, value, sub) in enumerate(cells, 1)]
    if meets:
        made = Cells(title=card, start=f"{slot.start:%Y-%m-%d %H:%M}", end=f"{slot.end:%Y-%m-%d %H:%M}")
        tasks.append(meeting_task(made, task_id(it, len(cells) + 1, MEETING.name, made.start, seen), card=card, num=it.num, evidence=evidence, lines=(it.text, *rest, *said)))
    if asked and in_letter(sheet.ask, tasks):
        tasks = [dataclasses.replace(t, asked="") for t in tasks]
    return Card(it, with_reply(tasks), points, facts, no_time, sheet)


def meeting_task(cells: Cells, tid: str, **of) -> Task:
    """회의의 카드에 서는 「회의 한 장」 — 이름과 때만 넘긴다. 어느 회의인지는 맡은 실행이 일정에서 다시 찾는다."""
    return Task(field=MEETING.field, row=MEETING, written="", id=tid, **reckoned(MEETING, cells, None, ""), **of)


def with_reply(tasks: list[Task]) -> list[Task]:
    """같은 카드에 써 둔 답장이 있으면 검토의 줄에 그 글을 싣는다 — 검토는 그 답장의 물음을 고쳐 돌려준다(unattended/review.md)."""
    reply = next((t for t in tasks if t.row is REPLY and t.letter), None)
    if reply is None:
        return tasks
    quoted = (LETTER_HEAD, *(f"> {x}" for x in reply.letter.text.splitlines()))
    return [dataclasses.replace(t, lines=(*t.lines, *quoted)) if t.row.run == FOR_REVIEW else t for t in tasks]


# ── 보고 글 → 맡길 일 ─────────────────────────────────────────────────────

def read_cards(rep: Report) -> list[Card]:
    """보고 글의 줄마다 `Card` — 창이 세우는 차례로. 창이 그리는 일과 창 곁의 손이 누름에 대는 일이 이 한 고리에서 나와 번호가 같다."""
    seen: dict[str, int] = {}
    return [read_card(it, seen) for it in report_items(rep)]


def tasks_of(text: str) -> dict[str, Task]:
    """보고 글의 맡길 일 — {일의 번호: Task}. 꼴이 틀린 칸도 든다(종류가 빈 글 — 맡기지 않는다)."""
    return {t.id: t for c in read_cards(parse(text)) for t in c.tasks}


def cards_of(text: str) -> dict[str, tuple[Put, str]]:
    """보고 글에서 누를 수 있는 「일정 넣기」를 든 카드 — {열쇠: (Put, 카드의 맨글자)}. 열쇠가 겹치면 처음 선 것이다."""
    out: dict[str, tuple[Put, str]] = {}
    for c in read_cards(parse(text)):
        for put in filter(None, map(pressable_put, c.tasks)):
            out.setdefault(put.key, (put, plain(" ".join([c.item.text, *c.item.subs]))))
    return out


# ── 맡길 일 하나 → 누를 수 있나 · 창의 줄 꼴 ─────────────────────────────────────

def pressable_put(t: Task) -> Put | None:
    """맡길 일이 든 넣을 일정 — 창을 짓기 전에 미리 보기의 열쇠를 받은 것만 누를 수 있다. 아니면 None."""
    return t.put if t.put is not None and t.put.key else None


def row_shape(t: Task, top_id: str | None) -> str:
    """창의 할 일 줄 하나의 꼴(`ROW_…`). `top_id` 는 부탁 칸에 세울 추천의 번호다."""
    if t.row.via == VIA_NONE:
        return ROW_BAD
    if t.row.via == VIA_TALK:
        return ROW_TALK_TOP if t.id == top_id else ROW_TALK
    if t.put is not None:
        return ROW_PUT if pressable_put(t) is not None else ROW_UNKEYED
    return ROW_RUN
