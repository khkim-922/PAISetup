"""내용 칸의 「만들어 둔 것」과 단추 줄을 그린다 — 써 둔 답장의 글 · 고르실 말 · 빼실 수 있는 받는 분과 붙임 · 표, 맡기는 단추와 「이대로 정하기」 · 「결재 창 열기」 · 「끝난 일」 · 「내일 다시」 · 「이런 건 빼기」 · 「넘어가기」 단추와 그
풍선말, 접어 둔 「원래 메일과 첨부」까지다. 단추 · 칸은 다 숨거나 잠긴 채 지어지고, 누름을 남길 수 있는 창에서만 창의 스크립트가 꺼낸다. 파일 · 망에 닿지 않는다."""

from __future__ import annotations

import pathlib
from collections.abc import Iterable
from html import escape as esc

from brief_attach import files_in
from brief_cards import card_head, item_key, item_title
from brief_const import MARK_DONE, MARK_LATER, MARK_QUIET, TASK_BAD
from brief_inline import plain
from brief_letter import FILL_OPEN, PICK_MAX, Letter
from brief_people import people_in
from brief_sheet import OPTION_MAX, Question, Table
from brief_tasks import ROW_BAD, ROW_PUT, ROW_TALK_TOP, Task, row_shape
from brief_text import Item
from frame_card import Card, links_in, unsourced
from known import STRANGE
from render_base import MENU_TITLE, NO_TIME_SAID, PUT_NOKEY, QUIET_TITLE
from render_ink import Ink, attr
from report_card import FIELDS as READ_OUT
from report_card import doubts_part, reads_part
from task_kinds import DIVE, MEETING, PASS, VALUE_ATTEND, VALUE_CC, VALUE_FILES, VALUE_SAY

NOTHING = '<td class="none">–</td>'                 # 견준 수가 없는 칸
OWN_WORDS, PICK_LABEL = "직접 쓰기", "고르실 말"
HANDING, TALK_HEAD, TALK_WHAT, TALK_TOP = "맡기실 일", "대화로 하기", "같이 정하실 것", " (추천)"
TICKS_HEAD = "함께 맡기실 것"
TO_HEAD, RE_HEAD, NO_LETTER = "받는 분", "용건", "글은 맡기시면 비서가 짓습니다"
LETTER_SAID = "글을 누르시면 바로 고치실 수 있습니다. 이름과 서명은 임시보관함에 둘 때 웹메일 설정대로 붙습니다."
LETTER_LABEL = "메일의 글 — 누르시면 고치실 수 있습니다"
WORDS_BACK = "처음 글로 되돌리기"
REWRITE_SAID = "고르시면 그 답에 맞춰 비서가 이 글을 다시 씁니다."
HOW_HEAD, LEFT_HEAD, WHOLE_PASS = "방식", "넣지 않은 분", "원래 붙어 온 것 그대로"
PICK_OUT, PICK_IN = "누르시면 빼고 갑니다", "누르시면 넣습니다"
SRC_HEAD, APPR_GO = "원래 메일과 첨부 {n}", "결재 창 열기"
ANSWER_GO, PICK_FIRST, UNDO, SKIP = "이대로 정하기", "먼저 골라 주세요", "되돌리기", "넘어가기"
SKIP_HINT = "이 창에서만 치웁니다 — 다음 보고에는 다시 설 수 있습니다"
NAMED_GO, GO_TAIL = "{name} 맡기기", "기"          # 비서가 이름을 지은 일의 단추 — 이름이 「…기」로 끝나면 그 이름 그대로다
TICK_OFF = "보시기만 하는 창입니다 — 넘기실 일은 대화에서 말씀해 주세요"
ASK_OFF = "이 PC 에는 답을 받을 대화 앱이 없습니다 — 쓰시는 대화에서 말씀해 주세요"
MARK_DONE_SAID, MARK_LATER_SAID = "다음 보고부터 올리지 않습니다", "내일 첫 보고에 다시 올립니다"
VOUCH_GO, UNDO_GO = "아는 분입니다", "일정에서 빼기"
REOPEN_GO, REOPEN_HINT = "다시 열기", "아직 안 끝난 일 — 다음 보고에 다시 세웁니다"
KEPT_AT = f"「{MENU_TITLE}」의 「{QUIET_TITLE}」"
# 일마다 서는 표시의 단추 — (표시의 값, 단추 글, 단추에 올리면 보이는 말). 끝난 일의 줄에는 「다시 열기」 하나만 선다
MARKS = ((MARK_DONE, "끝난 일", f"벌써 하신 일 — {MARK_DONE_SAID}"),
         (MARK_LATER, "내일 다시", f"오늘은 넘기고 {MARK_LATER_SAID}"),
         (MARK_QUIET, "이런 건 빼기", f"이 메일과 같은 곳 · 같은 꼴의 메일은 다음 보고부터 빼고 「이 보고가 본 데」에 수만 적습니다({KEPT_AT}에서 되돌립니다)"))


def sentence(words: str) -> str:
    """마침표로 닫은 문장 — 벌써 닫혔으면 그대로."""
    return words if not words or words.rstrip().endswith((".", "?", "!", ")", "」")) else words + "."


def sources_of(texts: Iterable[str], ink: Ink, main: str = "") -> list[str]:
    """글들의 근거(HTML) — 링크로 선 메일과 결재 문서를 한 번씩, 가장 긴 이름으로. `main` 은 단추가 여는 결재 문서라 제 단추를 안 단다."""
    names: dict[tuple[str, str], str] = {}
    for kind, ref, label in (x for text in texts for x in links_in(text)):
        names[kind, ref] = max(names.get((kind, ref), ""), label, key=len)
    rows = []
    for (kind, ref), label in names.items():
        words = ink.inline(label, links=False) or ref
        rows.append(ink.mail(words, ref) if kind == "mail" else words + ("" if ref == main else appr_button(ref)))
    return rows


def appr_button(doc: str) -> str:
    """결재 문서 곁의 「결재 창 열기」와 그 끝의 말 자리."""
    return (f' <button type="button" class="appr-go"{attr(appr=doc)} hidden>{APPR_GO}</button><span class="appr-said"{attr(appr=doc)} aria-live="polite"></span>')


def sources_part(rows: list[str]) -> str:
    """「원래 메일과 첨부 N」 — 늘 접힌 채 선다. 근거가 없으면 빈 글."""
    if not rows:
        return ""
    return f'<details class="src"><summary>{SRC_HEAD.format(n=len(rows))}</summary><ul>{"".join(f"<li>{x}</li>" for x in rows)}</ul></details>'


def undo_part(key: str, new: bool = False) -> str:
    """일정에 든 약속 하나를 빼는 단추와 그 곁의 말 — 비서가 넣었든 직접 눌러 넣으셨든 같은 단추다. `new` 는 아직 안 넣으신 약속이라 넣으신 뒤에 선다. 열쇠가 없으면 빈 글."""
    return (f'<button type="button" class="undo-put"{attr(kept=key)}{" hidden" if new else ""}>{UNDO_GO}</button><span class="undo-note"{attr(kept=key)} aria-live="polite"></span>'
            if key else "")


# ── 만들어 둔 것 ────────────────────────────────────────────────────────────

def chooser(options: tuple[str, ...], label: str, room: int, data: str, chosen: str = "", ends: tuple[str, ...] = ()) -> str:
    """고르실 말의 단추들과 「직접 쓰기」 — 고를 말이 없으면 쓰실 칸만 선다. `ends` 는 고르시면 그 자리에서 끝나는 답이다."""
    buttons = "".join(f'<button type="button" class="opt"{attr(v=plain(o), end="1" if o in ends else None)} aria-pressed="{"true" if o == chosen else "false"}" disabled>'
                      f"{esc(plain(o))}</button>" for o in options)
    own = f'<button type="button" class="own-go" hidden>{OWN_WORDS}</button>' if options else ""
    return (f'<div class="ask"{data} role="group" aria-label="{esc(label)}">{buttons}{own}'
            f'<input type="text" class="own" maxlength="{room}" aria-label="{esc(label)} — {OWN_WORDS}"{" hidden" if options else " disabled"}></div>')


def question_part(q: Question) -> str:
    """고르실 물음의 답들 — 물음의 글은 비서의 한 문장 뒤에 선다."""
    return chooser(q.options, plain(q.text), OPTION_MAX, attr(ask="q", q=plain(q.text)), ends=q.ends)


def facts_part(facts: list[tuple[str, str]]) -> str:
    """이름과 값의 칸들 — 값은 HTML 이다. 없으면 빈 글."""
    return '<dl class="facts">' + "".join(f"<div><dt>{esc(k)}</dt><dd>{v}</dd></div>" for k, v in facts) + "</dl>" if facts else ""


def table_part(t: Table, ink: Ink, hole: str = '<td class="hole">비어 있음</td>') -> str:
    """만들어 둔 표 하나와 그 설명 — 비어 있는 칸은 비었다고 선다. 올라온 보고의 수를 견준 표면 빈 칸은 채우실 자리가 아니라 줄 하나(`NOTHING`)다."""
    head = "".join(f"<th>{ink.inline(c)}</th>" for c in t.head)
    rows = "".join("<tr>" + "".join(f"<td>{ink.inline(unsourced(c))}</td>" if c else hole for c in r) + "</tr>" for r in t.rows)
    note = f'<p class="note">{ink.inline(unsourced(t.caption))}</p>' if t.caption else ""
    return f'<div class="scroll"><table><tr>{head}</tr>{rows}</table></div>{note}'


def picks_part(t: Task, letter: Letter) -> str:
    """메일의 글에서 고르실 말 — 자리마다 한 줄. 비서의 짐작이 있으면 그것을 고른 채 선다."""
    many = len(letter.choices) > 1
    return "".join((f'<p class="pick-name">{PICK_LABEL} {n + 1}</p>' if many else "")
                   + chooser(c.options, f"{PICK_LABEL} {n + 1}", PICK_MAX, attr(ask="pick", **{"for": t.id}, n=str(n)), c.guess)
                   for n, c in enumerate(letter.choices))


def called(name: str) -> list[str]:
    """그분을 글에서 부르는 말들 — 이름 직함 · 이름 · 성과 직함, 영어 이름은 낱낱도. 긴 것부터다 — 빼신 분의 이름이 글에 남았나를 창이 이것으로 찾는다."""
    first, _, title = name.partition(" ")
    if first.isascii():
        words = [name, *(w for w in name.split() if len(w.strip(".")) >= 3)]
    else:
        words = [name, first, *([f"{first[0]} {title}", f"{first[0]}{title}"] if title and len(first) in (2, 3, 4) else [])]
    return sorted(dict.fromkeys(w for w in words if len(w) >= 2), key=len, reverse=True)


def seat_picks(t: Task, name: str, value: str) -> str:
    """사람이나 붙임의 칸 하나 — 하나마다 누르면 빼고 다시 누르면 넣는 이름. 「넣지 않은 분」은 빠진 채 서고 그 까닭이 곁에 선다. 하나뿐인 받는 분 · 참석은 못 뺀다."""
    if name == "files":
        rows = [(f.ref, f.name, "", [f.name, pathlib.PurePath(f.name).stem]) for f in files_in(value) or ()]
    else:
        rows = [(p.address, p.name, p.note, called(p.name)) for p in people_in(value) or ()]
    held, only = name == "maybe", len(rows) == 1 and name == t.row.people
    pick = lambda ref, said, names: (f'<button type="button" class="who-pick"{attr(**{"for": t.id}, ref=ref, side="in" if held else "out", main="1" if name == t.row.people else None, file="1" if name == "files" else None, names="|".join(names))} aria-pressed="{"false" if held else "true"}" '  # noqa: E731
                              f'title="{esc(PICK_IN if held else PICK_OUT)}" disabled>{esc(said)}</button>')
    return "".join(f'<span>{esc(said) if only else pick(ref, said, names)}{f" <small>{esc(note)}</small>" if note else ""}</span>' for ref, said, note, names in rows)


def sent_part(t: Task, first: str) -> list[tuple[str, str]]:
    """사람과 붙임의 칸들 — (이름, HTML). `first` 는 사람 칸의 이름이다(받는 분 · 참석). 적힌 것만 선다."""
    c = t.cells
    return [(label, seat_picks(t, name, value)) for label, name, value in
            ((first, t.row.people, getattr(c, t.row.people)), (VALUE_CC, "cc", c.cc), (VALUE_FILES, "files", c.files), (LEFT_HEAD, "maybe", c.maybe)) if value]


def fact_rows(t: Task) -> list[tuple[str, str]]:
    """정해 둔 것의 칸들 — 참석은 한 분씩 빼실 수 있게, 넣지 않은 분은 그 뒤에."""
    plain_rows = [(k, esc(v)) for k, v in t.facts if k != VALUE_ATTEND]
    return plain_rows + (sent_part(t, VALUE_ATTEND) if t.row.people else [])


def letter_part(t: Task) -> str:
    """메일의 글 한 장 — 방식(답장인가 전체 답장인가) · 받는 분 · 참조 · 붙임 · 넣지 않은 분 · 용건 · 글. 고르신 말은 글 안에 밑줄로 선다. 글을 안 지었으면 그렇다고 말한다."""
    say = dict(t.values).get(VALUE_SAY, "")
    how = [(HOW_HEAD, esc(t.cells.how or t.row.short))]
    if t.row is PASS and not t.cells.files:
        how.append((VALUE_FILES, WHOLE_PASS))
    head = "<dl>" + "".join(f"<div><dt>{k}</dt><dd>{v}</dd></div>" for k, v in [*how, *sent_part(t, TO_HEAD), (RE_HEAD, esc(t.title or plain(say)))]) + "</dl>"
    if t.letter is None:
        return f'<div class="letter">{head}<p>{esc(NO_LETTER)}</p></div>'

    def piece(x: str | int) -> str:
        if isinstance(x, str):
            return esc(x).replace("\n", "<br>")
        guess = t.letter.choices[x].guess
        return f'<u class="fill{"" if guess else " open"}" data-n="{x}">{esc(guess or FILL_OPEN)}</u>'

    paras = "".join("<p>" + "".join(map(piece, para)) + "</p>" for para in t.letter.pieces())
    return (f'{picks_part(t, t.letter)}<div class="letter"{attr(letter=t.id)}>{head}<div class="words"{attr(words=t.id)} aria-label="{LETTER_LABEL}" role="textbox" aria-multiline="true" spellcheck="false">{paras}</div></div>'
            f'<p class="words-gap" aria-live="polite" hidden></p><p class="note words-note"{attr(said=LETTER_SAID)}>{LETTER_SAID}</p><button type="button" class="quiet words-back" hidden>{WORDS_BACK}</button>')


def handing_part(tasks: list[Task]) -> str:
    """글로만 서는 맡기실 일 — 무엇을 하고 무엇이 되나. 없으면 빈 글."""
    rows = "".join(f'<p>{esc(t.line)}</p><p class="note">{esc(t.cons)}</p>' for t in tasks)
    return f"<h4>{HANDING}</h4>{rows}" if rows else ""


def bad_part(tasks: list[Task]) -> str:
    """맡기실 수 없는 줄들 — 적힌 글과 그 까닭."""
    return "".join(f'<p class="bad"><b>{esc(t.field if t.row.via == "" else t.kind)}</b> {esc(t.line)}<br><span class="no">'
                   f'{esc(TASK_BAD if row_shape(t, None) == ROW_BAD else PUT_NOKEY)}</span></p>' for t in tasks)


def offer_part(t: Task) -> str:
    """곁에서 더 해 드리는 일 하나 — 제 단추와 무엇이 오나. 누르셔도 그 일은 목록에 남는다."""
    return (f'<button type="button" class="talk offer"{attr(offer=t.id)} disabled><b>{esc(go_words(t))}</b><span>{esc(t.cons)}</span></button>'
            '<p class="put-note offer-said" aria-live="polite" hidden></p>')


def own_runs(c: Card) -> list[Task]:
    """채운 단추가 맡기는 일들 — 곁의 일만 있고 의논도 없으면 그 일이 채운 단추다. 회의 한 장은 늘 제 단추다: 받으셔도 회의는 목록에 남는다."""
    return [t for t in c.runs if not t.row.beside] or ([] if c.talks else [t for t in c.runs if t.row is not MEETING])


def more_part(c: Card, beside: list[Task], ink: Ink) -> str:
    """더 깊이 보시는 길 — 검토서 · 회의 한 장(`beside`)과, 다 읽어 둔 대화. 올라온 보고와 회의의 카드에만 선다."""
    dives = [talk_part(t, ink, not own_runs(c) and n == 0) for n, t in enumerate(c.talks) if t.row is DIVE]
    return f'<div class="deeper">{"".join([*dives, *map(offer_part, beside)])}</div>' if beside or dives else ""


def talk_part(t: Task, ink: Ink, filled: bool) -> str:
    """대화로 할 일 하나 — 곁의 일이면 누르시는 줄, 채운 단추가 그 대화면(`filled`) 무엇을 의논하나의 글이다."""
    top = row_shape(t, ink.top_id) == ROW_TALK_TOP
    words = f"<b>{(DIVE.name if t.row is DIVE else TALK_WHAT if filled else TALK_HEAD)}{TALK_TOP if top else ''}</b><span>{esc(t.line)}</span>"
    data = attr(talk=t.id, words=t.words(), line=t.line, card=t.card, top="1" if top else None)
    if filled or not ink.ready:
        return f'<p class="talk"{data}>{words}</p>'
    return f'<button type="button" class="talk"{data} disabled>{words}</button><p class="put-note talk-said" aria-live="polite" hidden></p>'


def points_part(points: list[str], ink: Ink) -> str:
    """남은 점들 — 굵은 머리를 단 점은 작은 제목과 글로, 나머지는 한 목록으로."""
    titled = [(h, r) for h, r in map(card_head, points) if r]
    rows = [unsourced(p) for p in points if not card_head(p)[1]]
    return ("".join(f"<h4>{ink.inline(h)}</h4><p>{ink.inline(unsourced(r))}</p>" for h, r in titled)
            + ('<ul class="points">' + "".join(f"<li>{ink.inline(p)}{vouch_part(p)}</li>" for p in rows) + "</ul>" if rows else ""))


def vouch_part(point: str) -> str:
    """모르는 주소라는 사실의 줄이면 「아는 분입니다」 — 누르시면 그 주소 하나의 첨부를 다음 보고부터 연다. 다른 줄이면 빈 글."""
    address, _, fact = point.partition(" — ")
    if fact.strip() != STRANGE:
        return ""
    return f' <button type="button" class="quiet vouch"{attr(**{"from": address.strip()})} hidden>{VOUCH_GO}</button><span class="vouch-said"{attr(**{"from": address.strip()})} aria-live="polite"></span>'


def go_words(t: Task) -> str:
    """맡길 일 하나의 단추 — 종류의 말, 비서가 이름을 지은 일은 그 이름."""
    return t.row.go or (t.name if t.name.endswith(GO_TAIL) else NAMED_GO.format(name=t.name))


def out_box(t: Task, beside: bool) -> str:
    """맡길 일 하나의 결과가 설 자리 — 누르시기 전에는 숨어 있다. `beside` 면 제 단추를 가진 일이다. 창의 스크립트가 읽을 그 일의 값(`data-…`)을 함께 든다."""
    data = attr(t=t.id, own="1" if beside else None, kind=t.kind, title=t.card, line=t.line, head=t.row.head, tail=t.row.tail or None, go=go_words(t), cons=t.cons,
                back=t.row.back or None, rest=t.row.rest or None, unsent="1" if t.row.letter else None, start=t.start or None, late=t.row.late or None, ev="\n".join(t.evidence),
                key=t.put.key if row_shape(t, None) == ROW_PUT and t.put else None)
    return (f'<div class="out"{data} hidden><p class="out-head"><b>{esc(t.label)}</b><span class="st"></span><span class="put-note" aria-live="polite"></span></p>'
            '<div class="run" hidden></div></div>')


def ticks_part(runs: list[Task]) -> str:
    """맡길 일이 여럿일 때 함께 맡길 것을 고르시는 한 줄 — 하나면 빈 글."""
    if len(runs) < 2:
        return ""
    boxes = "".join(f'<label><input type="checkbox" checked{attr(t=t.id)}> {esc(t.label)}</label>' for t in runs)
    return f'<p class="ticks" hidden><b>{TICKS_HEAD}</b>{boxes}</p>'


def say_part(c: Card, ink: Ink) -> str:
    """비서의 한 문장과 물음의 글."""
    said = " ".join(sentence(ink.inline(unsourced(x))) for x in (c.say, c.sheet.ask.text if c.sheet.ask else "") if x)
    return f'<p class="say">{said}</p>' if said else ""


def made_part(c: Card, ink: Ink) -> str:
    """만들어 둔 것 — 없는 것은 자리를 안 차지한다. 올라온 보고의 카드면 한 문장 밑에 더 깊이 보시는 길이, 글 뒤에 안 맞는 자리 · 표 · 물으실 것이 선다 — 한 문장이 결론을 말하니, 여신 자리에서
    보실 것은 써 둔 글이다."""
    own = own_runs(c)
    beside, ask = [t for t in c.runs if t not in own], c.asked()
    read = [(k, unsourced(v)) for k, v in c.facts if k in READ_OUT]
    report = bool(read) or any(t.row is not MEETING for t in beside)
    tables = "".join(table_part(t, ink, *([NOTHING] if report else [])) for t in c.sheet.tables)
    rewrite = f'<p class="note rewrite">{REWRITE_SAID}</p>' if any(t.asked and t.letter for t in own) else ""
    return "".join([
        *(out_box(t, t in beside) for t in c.runs),
        say_part(c, ink),
        more_part(c, beside, ink) if report or beside else "",
        question_part(ask) + rewrite if ask else "",
        *(facts_part(fact_rows(t)) for t in own if t.facts),
        *(f'<p class="note told">{esc(t.cons)}</p>' for t in own if t.row.tells),
        *(letter_part(t) for t in own if t.row.letter),
        doubts_part(read) + tables + reads_part(read, ink) if report else tables,
        facts_part([(k, ink.inline(unsourced(v))) for k, v in c.loose() if k not in READ_OUT]),
        handing_part([t for t in own if not t.row.letter and not t.facts]),
        points_part(c.points, ink),
        bad_part(c.broken),
        f'<p class="note no-time">{esc(NO_TIME_SAID)}</p>' if c.no_time else "",
        *(talk_part(t, ink, not own and n == 0) for n, t in enumerate(c.talks) if not (report and t.row is DIVE)),
        ticks_part(own)])


# ── 단추 줄 ───────────────────────────────────────────────────────────────

def mark_buttons(it: Item, unid: str, done: bool = False) -> str:
    """표시의 단추 무리 — 열쇠는 그 일을 연 메일이다. `done` 이면 끝난 일의 줄이라 다시 여는 단추 하나가 선다(그 표시를 푸는 것과 같은 누름이다)."""
    marks = ((MARK_DONE, REOPEN_GO, REOPEN_HINT),) if done else MARKS
    buttons = "".join(f'<button type="button" class="quiet mark" data-mark="{k}"{"" if done else ' aria-pressed="false"'} title="{esc(hint)}">{word}</button>'
                      for k, word, hint in marks)
    return (f'<span class="marks" role="group" aria-label="이 일을" hidden{attr(unid=unid, done="1" if done else None, title=item_title(it))}>'
            f'{buttons}<span class="mark-note" aria-live="polite"></span></span>')


def own_key(it: Item, ink: Ink) -> str | None:
    """이 줄이 표시를 달 메일 번호 — 앞의 줄이 벌써 단 번호면 None. 창의 표시는 번호마다 하나라 두 벌을 달면 한쪽을 누를 때 다른 쪽도 눌린다."""
    unid = item_key(it)
    if unid is None or unid in ink.keyed:
        return None
    ink.keyed.add(unid)
    return unid


def reopen_part(it: Item, unid: str | None, src: list[str]) -> str:
    """지난 보고 뒤 끝난 일의 단추 줄 — 다시 여는 단추와 근거."""
    marks = mark_buttons(it, unid, done=True) + f'<small class="tick-off">{esc(TICK_OFF)}</small>' if unid else ""
    return marks + sources_part(src)


def aside_part(marks: str = "", off: str = TICK_OFF) -> str:
    """일을 치우는 단추와 치우신 뒤의 말 · 되돌리기 — `marks`(표시의 단추)가 없는 일이면 이 창에서만 치우는 「넘어가기」다. `off` 는 누름을 못 남기는 창에 서는 말이다."""
    skip = f'<button type="button" class="quiet skip" title="{esc(SKIP_HINT)}" hidden>{SKIP}</button>'
    return (f'<b class="was" hidden></b><button type="button" class="quiet back" hidden>{UNDO}</button>{marks or skip}'
            f'<small class="acts-said" aria-live="polite" hidden></small><small class="tick-off">{esc(off)}</small>')


def go_button(c: Card, main: str, ink: Ink) -> str:
    """채운 단추 — 맡길 일이 있으면 그것, 없으면 의논 · 답 · 결재 창의 차례로 하나. 누를 것이 없으면 빈 글."""
    own, ask = own_runs(c), c.asked()
    if own:
        return f'<button type="button" class="go run-go" title="{esc(own[0].cons)}" hidden>{esc(go_words(own[0]))}</button>'
    if c.talks and ink.ready:
        t = c.talks[0]
        return f'<button type="button" class="go talk-go"{attr(**{"for": t.id})} title="{esc(t.cons)}" hidden>{esc(t.row.go)}</button>'
    if ask and (ink.ready or ask.ends):
        return f'<button type="button" class="go answer-one" hidden>{ANSWER_GO}</button>'
    return f'<button type="button" class="go appr-one"{attr(appr=main)} hidden>{APPR_GO}</button>' if main else ""


def acts_part(c: Card, unid: str | None, main: str, src: list[str], ink: Ink) -> str:
    """단추 줄 — 채운 단추 · 표시(표시를 달 메일 번호 `unid` 가 없는 일은 이 창에서만 치우는 「넘어가기」) · 누르신 뒤의 말과 되돌리기 · 접은 근거."""
    go = go_button(c, main, ink)
    aside = aside_part(mark_buttons(c.item, unid) if unid else "", ASK_OFF if c.asked() and not go else TICK_OFF)
    puts = "".join(undo_part(t.put.key, new=True) for t in c.runs if t.put is not None and t.put.key)
    return f'{go}<small class="hint" hidden>{PICK_FIRST}</small>{aside}{puts}{sources_part(src)}'
