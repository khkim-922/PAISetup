"""맡길 일의 종류마다 한 줄(`KINDS`) — 적는 칸 · 값의 차례 · 넘길 값 · 사람 칸 · 사람이 읽는 줄 · 무엇이 되나 · 창의 말 · 결과 이름표 · 넘기는 길. 맡길 일
읽기(`brief_tasks`)가 칸마다 그 줄을 골라 값을 한 번 이름 붙여 읽고(`Kind.read` → `Cells`) 셈해 두며, 쓰는 쪽은 셈한 값만 읽는다. 새 종류는 이 표의 줄
하나다. 종류의 원본은 이 표다 — 모델이 적는 꼴(`Kind.shape`)은 `window.py --help` 가 낸다. 파일 · 망에 닿지 않는다.
"""

from __future__ import annotations

import dataclasses
import pathlib
import re
from collections.abc import Callable, Sequence
from dataclasses import dataclass

from brief_inline import LABEL, UNID, plain
from brief_attach import files_in
from brief_const import (DEED_FORWARD, DEED_MAIL, DEED_REPLY, DEED_REPLY_ALL, DEED_ROOM, DEED_TEAMS, FOR_MEETING, FOR_REVIEW, FOR_TASKS)
from brief_people import Person, people_in
from brief_put import OPTIONAL, PUT_SHAPE, PUT_SPLIT, PUT_STAMP, SHORT_DATE, SPAN_SHAPES, VIS_WORDS, Put, span_words

# 맡길 일의 칸 — 카드의 낱낱 가운데 이 이름의 칸(`lane.md` 「보고 글의 꼴」). 「바로 할 일」은 첫 값이 종류의 이름이고, 다른 칸은 칸 이름이
# 종류를 정해 칸 전체가 그 종류의 값이다(`FIELD_KINDS`)
DO_FIELD, TALK_FIELD = "바로 할 일", "대화로 할 일"
NO_FILES = "없음"                                 # 전달의 붙임을 다 빼셨다 — 빈 칸은 원래 첨부를 다 싣는다는 뜻이라 갈라 적는다
REVIEW_FIELD, DIVE_FIELD = "검토 맡기기", "같이 파고들기"   # 올라온 보고의 카드에만 서는 칸 — 챙겨 둔 자료(`material.py`)를 든다
# 넘기는 길 — 뒤의 실행(같은 스킬 `unattended/handed.py`) · 제 누름(창 곁의 손이 일정 손으로) · VS Code 대화 · 맡길 수 없다(꼴이 틀린 칸)
VIA_RUN, VIA_PUT, VIA_TALK, VIA_NONE = "run", "put", "talk", ""
ATTEND_MARK, NOTE_MARK, MAIL_MARK, GIVES_MARK, MAT_MARK = "참석 ", "안내 ", "메일 ", "결과 ", "자료 "
HOW_MARK, CC_MARK, FILES_MARK, MAYBE_MARK = "방식 ", "참조 ", "붙임 ", "넣지 않은 분 "
REPLY_ONE, REPLY_ALL = "답장", "전체 답장"      # 답장의 방식 칸에 서는 두 값 — 웹메일의 두 단추 이름이다
# 맡긴 일의 값의 이름 — 뒤의 실행이 받는 카드 줄 끝에 「이름: 값」으로 선다(`brief_tasks.Task.run_lines`)
VALUE_WHEN, VALUE_ROOM, VALUE_TITLE, VALUE_ATTEND, VALUE_NOTE = "때", "방", "제목", "참석", "안내"
VALUE_TO, VALUE_MAIL, VALUE_SAY, VALUE_WHAT = "받는 분", "답할 메일", "할 말", "찾을 것"
VALUE_JOB, VALUE_GIVES, VALUE_MAT, VALUE_HOW = "할 일", "결과", "자료", "하는 법"
VALUE_MANNER, VALUE_CC, VALUE_FILES, VALUE_PASS = "방식", "참조", "붙임", "전달할 메일"
REVIEW_GUIDE = pathlib.Path(__file__).resolve().parent.parent / "unattended" / "review.md"   # 검토를 맡은 실행이 읽는 글
MEETING_GUIDE = REVIEW_GUIDE.with_name("meeting.md")   # 회의 한 장을 맡은 실행이 읽는 글 — 대화에서 말로 청하셨을 때도 같은 글이다
FACT_PLACE, FACT_SEEN, SEEN_WORDS = "곳", "보기", {False: "공개", True: "비공개"}   # 넣을 일정의 칸 이름 · 공개 범위의 짧은 말
COUNT_WORDS = ("", "한", "두", "세", "네", "다섯", "여섯", "일곱", "여덟", "아홉", "열")   # 「두 분」 — 열을 넘으면 숫자로
ROOM_TITLE = "[회의실 예약] {title}"            # 회의실을 잡으면 내 일정에 저절로 드는 제목(회의실 손이 짓는다)
# 회의실 — 사람처럼 링크 하나가 한 방이다: 「[방 이름(정원)](room:<회의실 손 free 의 id>)」. 글은 사람이 읽는 방, id 는 회의실 손이 잡을 때 받는 열쇠다
ROOM_CELL = re.compile(rf"^\[(?P<name>{LABEL}+)\]\(room:(?P<id>[A-Za-z0-9][A-Za-z0-9._:-]{{0,99}})\)$")
# 모델이 칸마다 적는 꼴 — `Cells` 의 이름마다(`Kind.shape` 가 종류의 차례대로 잇는다)
CELL_SHAPES = {"what": "<무엇을 — 언제부터>", "to": "<받는 분 — 사람 링크 · …>", "title": "<제목>", "say": "<할 말 한 줄>",
               "mail": "<그 메일의 32자리 번호>", "start": SPAN_SHAPES[0], "end": SPAN_SHAPES[1], "room": "[<방 이름(정원)>](room:<회의실 손 free 의 id>)",
               "attend": "<사람 링크> · <사람 링크> …", "note": "<한 줄>",
               "how": f"<{REPLY_ONE} · {REPLY_ALL} 가운데 하나>", "cc": "<사람 링크> · …", "files": "[<첨부 이름>](mail:<그 메일 번호>) · [<문서 이름>](doc:<문서함 열쇠>) …",
               "maybe": "<사람 링크>(<넣을까 망설인 까닭>) · …",
               "name": "<일의 이름 — 몇 낱말>", "mat": "<묶음 이름>", "gives": "<누르시면 무엇이 어디에 놓이거나 바뀌나 — 한 줄>"}


# ── 칸의 값을 이름으로 — 종류마다의 차례대로 한 번 읽는다 ─────────────────────

@dataclass(frozen=True)
class Cells:
    """맡길 일 한 칸의 값을 이름으로 — 그 종류의 차례(`Kind.cells`)대로 읽은 것. 머리말(「참석 」 · 「참조 」 따위)은 뗐고, 그 종류에 없는 칸은 빈 글이다."""
    what: str = ""                  # 찾을 것
    to: str = ""                    # 받는 분 — 사람 링크
    title: str = ""
    say: str = ""                   # 할 말
    mail: str = ""                  # 답할 · 전달할 메일의 번호(대문자)
    start: str = ""                 # 시작 — 서울 벽시계
    end: str = ""
    room: str = ""                  # 회의실 링크
    attend: str = ""                # 참석 — 사람 링크
    note: str = ""                  # 안내
    name: str = ""                  # 비서가 지은 일의 이름
    gives: str = ""                 # 누르시면 놓이거나 바뀌는 것
    how: str = ""                   # 답장의 방식 — `REPLY_ONE` · `REPLY_ALL`. 안 적힌 글이면 빈 글이다
    cc: str = ""                    # 참조 — 사람 링크
    files: str = ""                 # 붙일 것 — 첨부 · 문서 링크(`brief_attach`)
    maybe: str = ""                 # 넣을까 망설인 분 — 사람 링크(덧말이 그 까닭). 받는 사람 · 참석에 안 든다
    mat: str = ""                   # 챙겨 둔 자료의 묶음 이름


def read_cells(order: tuple[tuple[str, str], ...], extra: tuple[tuple[str, str], ...], p: tuple[str, ...]) -> Cells | None:
    """칸의 값(「 | 」로 가른 그대로) → 이름 붙은 값. `order` 의 칸이 그 차례로 다 있고 `extra` 의 칸은 있는 것만 그 뒤에 머리말로 선다. 칸이
    모자라거나 · 빈 값 · 모르는 머리말 · 같은 칸 둘이 있으면 None(고쳐 읽지 않는다)."""
    if len(p) < len(order):
        return None
    named: dict[str, str] = {}
    for i, value in enumerate(p):
        name, mark = order[i] if i < len(order) else next(((n, m) for n, m in extra if value.startswith(m)), ("", ""))
        cell = value.removeprefix(mark).strip() if value.startswith(mark) else ""
        if not name or name in named or not cell:
            return None
        named[name] = cell.upper() if name == "mail" else cell
    return Cells(**named)


# ── 칸 하나의 셈 — 표의 줄들이 함께 쓴다 ──────────────────────────────────────

def count_words(n: int) -> str:
    """사람 수의 말 — 「한」 · 「두」 … 「열」, 열을 넘으면 숫자."""
    return COUNT_WORDS[n] if 0 < n < len(COUNT_WORDS) else str(n)


def ro(word: str) -> str:
    """조사 「(으)로」 — 끝 글자에 받침이 있으면(ㄹ 받침은 빼고) 「으로」. 한글이 아니면 「(으)로」."""
    last = word.rstrip("」』)] ")[-1:] or "x"
    if not "가" <= last <= "힣":
        return "(으)로"
    jong = (ord(last) - ord("가")) % 28
    return "로" if jong in (0, 8) else "으로"


def span_fits(a: str, b: str) -> bool:
    """두 시각이 일정 손의 꼴(`PUT_STAMP`)이고 시작이 끝보다 앞인가."""
    return bool(PUT_STAMP.match(a) and PUT_STAMP.match(b) and a < b)


def people_fit(cell: str) -> bool:
    """사람을 대는 칸(받는 분 · 참석)이 사람 링크로 선 사람들인가."""
    return bool(people_in(cell))


def said_all(people: Sequence[Person]) -> str:
    """사람들 → 사람이 읽는 「이름 직함(덧말) · …」."""
    return " · ".join(x.said() for x in people)


def room_name(cell: str) -> str:
    """방 칸 → 사람이 읽는 방 이름. 회의실 링크 꼴이 아니면 칸 그대로."""
    m = ROOM_CELL.match(cell)
    return " ".join(plain(m.group("name")).split()) if m else cell


# 적힌 칸마다의 꼴 — 안 적은 칸은 맞은 것이다(꼭 있어야 하는 칸은 `read_cells` 가 이미 갈랐다)
CELL_FITS: dict[str, Callable[[str], bool]] = {
    "to": people_fit, "attend": people_fit, "cc": people_fit, "maybe": people_fit, "files": lambda x: files_in(x) is not None,
    "mail": lambda x: bool(UNID.match(x)), "room": lambda x: bool(ROOM_CELL.match(x)), "how": lambda x: x in (REPLY_ONE, REPLY_ALL)}


def words_of(c: Cells, people: tuple[Person, ...], put: Put | None, written: str) -> dict[str, str]:
    """종류의 줄이 채워 쓰는 말 — 적힌 값(`Cells` 의 이름 그대로)과 그것을 사람이 읽는 꼴로 옮긴 것. 표의 `line` · `cons` · `values` · `facts` 가 이 이름으로
    칸을 연다. 시작이 없는 종류는 때가 빈 글이다 — 시작이 있으면 꼴은 이미 맞았다."""
    tail = [mark + said for mark, said in (
        (NOTE_MARK, f"「{c.note}」" if c.note else ""), (CC_MARK, said_all(people_in(c.cc) or ())),
        (FILES_MARK, " · ".join(f.name for f in files_in(c.files) or ())), (MAYBE_MARK, said_all(people_in(c.maybe) or ()))) if said]
    words = {**vars(c), "written": written, "people": said_all(people), "tail": "".join(f" · {x}" for x in tail), "room_name": room_name(c.room),
             "when": span_words(c.start, c.end) if c.start else "", "span": span_words(c.start, c.end, SHORT_DATE) if c.start else "",
             "how_said": f"{c.how} · " if c.how else "", "who": count_words(len(people)) + " 분", "ro": ro(ROOM_TITLE.format(title=c.title))}
    return words | ({"put": put.words(), "vis": VIS_WORDS[put.private], "place": put.place, "seen": SEEN_WORDS[put.private]} if put else {})


def filled(pairs: tuple[tuple[str, str], ...], words: dict[str, str]) -> tuple[tuple[str, str], ...]:
    """(이름, 꼴) → (이름, 채운 말) — 안 적어 빈 것은 뺀다."""
    return tuple((name, said) for name, shape in pairs if (said := shape.format_map(words)))


# ── 모델 없이 끝내는 일의 값 — 칸이 다 찬 종류만(`Kind.deed`) ──────────────────

def people_given(people: tuple[Person, ...]) -> list[dict]:
    """사람들 → 회사 손에 줄 주소와 끝난 카드에 댈 이름."""
    return [{"name": x.name, "address": x.address} for x in people]


def room_deed(c, people) -> dict:
    """회의실 잡기 — 방의 id · 두 시각 · 제목 · 참석자."""
    return {"hand": DEED_ROOM, "room": ROOM_CELL.match(c.room)["id"], "start": c.start, "end": c.end, "title": c.title, "people": people_given(people)}


def teams_deed(c, people) -> dict:
    """Teams 회의 띄우기 — 두 시각 · 제목 · 참석자 · 안내."""
    return {"hand": DEED_TEAMS, "start": c.start, "end": c.end, "title": c.title, "note": c.note, "people": people_given(people)}


def reply_deed(c, people) -> dict | None:
    """답장 — 답할 메일의 번호와 나갈 꼴. 글은 따로 간다(고르신 말까지 채운 글). 방식이 안 적혔으면 누구에게 갈지가 안 정해진 것이라 모델이 한다."""
    return {"hand": DEED_REPLY_ALL if c.how == REPLY_ALL else DEED_REPLY, "mail": c.mail, **mail_shape(c, people)} if c.how else None


def pass_deed(c, people) -> dict:
    """전달 — 전달할 메일의 번호와 나갈 꼴. 붙임을 적었으면 그 메일의 첨부 가운데 그것만, 다 빼셨으면(`bare`) 하나도 안 싣는다."""
    return {"hand": DEED_FORWARD, "mail": c.mail, "bare": c.files == NO_FILES, **mail_shape(c, people)}


def mail_deed(c, people) -> dict:
    """새 메일 — 제목과 나갈 꼴. 글은 따로 간다."""
    return {"hand": DEED_MAIL, "title": c.title, **mail_shape(c, people)}


def mail_shape(c, people) -> dict:
    """메일이 나갈 꼴 — 받는 분 · 참조 · 붙일 것(이름과 그것이 있는 메일 번호 · 문서함 열쇠)."""
    return {"people": people_given(people), "cc": people_given(tuple(people_in(c.cc) or ())),
            "files": [{"name": f.name, "mail": f.mail, "doc": f.doc} for f in files_in(c.files) or ()]}


def changed(row: "Kind", c: Cells, edit: dict) -> Cells | None:
    """카드에서 고치신 것을 값에 댄다 — `out` 빼신 분의 주소와 붙임(`File.ref`) · `in` 「넣지 않은 분」 가운데 넣으신 분의 주소(회의면 참석 · 메일이면
    참조로). 카드에 없는 것을 가리키거나 받는 분 · 참석이 다 빠지면 None."""
    out, put_in = ({x.casefold() if isinstance(x, str) and "/" not in x else x for x in edit.get(k) or ()} for k in ("out", "in"))
    maybe = people_in(c.maybe) or [] if c.maybe else []
    lists = {name: people_in(getattr(c, name)) or [] for name in {row.people, "cc"} if name and getattr(c, name)}
    files = files_in(c.files) or [] if c.files else []
    known = {p.address.casefold() for ps in lists.values() for p in ps} | {f.ref if f.mail else f.ref.casefold() for f in files}
    if not out <= known or not put_in <= {p.address.casefold() for p in maybe}:
        return None
    left = {name: [p for p in ps if p.address.casefold() not in out] for name, ps in lists.items()}
    left.setdefault("cc" if row.people == "to" else row.people, []).extend(p for p in maybe if p.address.casefold() in put_in)
    if not left.get(row.people):
        return None
    kept = " · ".join(f.cell() for f in files if f.ref not in out)
    return dataclasses.replace(c, files=kept or (NO_FILES if files and row.carries else ""),
                               maybe=" · ".join(p.cell() for p in maybe if p.address.casefold() not in put_in),
                               **{name: " · ".join(p.cell() for p in ps) for name, ps in left.items()})


# ── 표 ───────────────────────────────────────────────────────────────────

@dataclass(frozen=True)
class Kind:
    """맡길 일 종류 하나. `line` · `cons` · `values` · `facts` 는 이름 붙은 말(`words_of`)로 채우는 꼴이다."""
    name: str                                   # 카드에 적는 종류 이름 — 모델이 쓰고 뒤의 실행이 `kind` 로 받는다(계약)
    via: str                                    # 넘기는 길 — VIA_RUN · VIA_PUT · VIA_TALK · VIA_NONE
    line: str                                   # 사람이 읽는 「무엇을 하나」 — 누르시면 이 줄의 값 그대로 끝까지 한다
    cells: tuple[tuple[str, str], ...] | None = ()   # 값의 차례 — 칸마다 (`Cells` 의 이름, 머리말). None 이면 값은 넣을 일정이 든다(`brief_put`)
    extra: tuple[tuple[str, str], ...] = ()     # 적었으면 차례 뒤에 서는 칸
    values: tuple[tuple[str, str], ...] = ()    # 뒤의 실행에 넘길 값 — (이름, 꼴). 방 · 사람 · 답할 메일은 열쇠가 든 링크다
    facts: tuple[tuple[str, str], ...] = ()     # 정해 둔 것을 창의 칸으로 — (이름, 꼴)
    field: str = DO_FIELD                       # 적는 칸 — 「바로 할 일」이면 첫 값이 이 이름, 다른 칸이면 칸 전체가 이 종류의 값이다. 빈 글이면 모델이 안 적고 코드가 세운다
    topped: bool = False                        # 칸 끝의 「| 추천」을 떼어 창 머리에 미리 세울 표로 받나
    beside: bool = False                        # 그 일을 끝내는 것이 아니라 곁에서 더 해 드리는 것인가 — 제 단추로 따로 누르고, 맡기셔도 그 일은 목록에 남는다
    people: str = ""                            # 사람 칸 — 참석자 · 받는 분이 선 `Cells` 의 이름
    cons: str = ""                              # 누르시면 무엇이 되나
    short: str = ""                             # 이름 없는 일의 짧은 이름
    head: str = ""                              # 끝났을 때 카드의 머리
    tail: str = ""                              # 그 뒤의 덧말
    late: str = ""                              # 시작이 지난 줄에 창이 다는 말(빈 글이면 안 단다)
    labels: tuple[str, ...] = ()                # 끝난 일의 카드에 머리 아래 설 값의 이름표 — 뒤의 실행이 이 차례로 값을 적고 창은 받은 그대로 세운다
    read_only: bool = False                     # 아무것도 안 바꾸나 — 도중에 멈췄어도 됐는지 모를 것이 없어 「못 함」이고 다시 맡겨도 된다
    dated: bool = False                         # 때가 든 일인가 — 카드를 약속의 꼴로 세운다
    letter: bool = False                        # 메일의 글을 드는 종류인가 — 칸 아래 「> 」로 선 글(`brief_letter`)이 메일에 그대로 선다
    carries: bool = False                       # 그 메일의 첨부를 싣고 가나 — 붙임을 안 적으면 다 가고, 적으면 그 가운데 그것만 간다
    named: bool = False                         # 일의 이름을 비서가 짓나 — 창과 기록은 종류 이름 대신 그 이름(`Cells.name`)을 댄다
    deed: Callable[[Cells, tuple], dict | None] = lambda c, people: None   # 모델 없이 끝낼 값 — 뒤의 손(`unattended/coded.py`)이 회사 손을 바로 부른다. 못 끝내면 None
    run: str = FOR_TASKS                        # 모델이 드는 일이면 어느 실행인가 — 실행마다의 무게는 `unattended_const.WEIGHTS` 가 든다
    back: str = ""                              # 다 되면 사람에게 돌아오는 일의 이름
    rest: str = ""                              # 다 되어도 사람이 마무리해야 끝나는 일이면 그 형편 — 창의 목록이 끝난 일과 갈라 세운다
    ready: str = "맡기실 수 있습니다"           # 메일 한 장의 요약에 서는 한 줄 — 무엇이 준비됐나
    kept: str = ""                              # 창의 목록에 서는 짧은 말 — 무엇을 해 두었나
    tells: bool = False                         # 누르시면 남에게 알림이 가나 — 창이 단추만이 아니라 글로도 그렇다고 세운다
    go: str = ""                                # 창의 채운 단추 — 일의 이름을 비서가 짓는 종류는 그 이름에서 짓는다

    def read(self, p: tuple[str, ...], put: Put | None) -> Cells | None:
        """칸의 값 → 이 종류의 차례로 이름 붙인 값. 차례나 꼴이 안 맞으면 None — 시각 · 번호 · 링크를 고쳐 읽지 않는다."""
        if self.cells is None:
            return Cells(title=put.title, start=put.start, end=put.end) if put else None
        c = read_cells(self.cells, self.extra, p)
        fits = c is not None and all(rule(value) for name, rule in CELL_FITS.items() if (value := getattr(c, name)))
        fits = fits and (not c.start or span_fits(c.start, c.end)) and (not self.carries or all(f.mail == c.mail for f in files_in(c.files) or ()))
        return c if fits else None

    def persons(self, c: Cells) -> tuple[Person, ...]:
        """사람 칸(`people`)의 사람들 — 칸이 없거나 사람 링크의 꼴이 아니면 빈 것."""
        return tuple(people_in(getattr(c, self.people)) or ()) if self.people else ()

    def shape(self) -> str:
        """모델이 칸에 적는 꼴 한 줄 — 종류 이름 뒤에 값의 차례(`CELL_SHAPES` · 넣을 일정이 드는 종류는 `PUT_SHAPE`) · 적었을 때만 서는 칸(`OPTIONAL`)."""
        cells = [PUT_SHAPE] if self.cells is None else [mark + CELL_SHAPES[name] for name, mark in self.cells]
        return PUT_SPLIT.join([self.name, *cells]) + "".join(OPTIONAL.format(mark + CELL_SHAPES[name]) for name, mark in self.extra) + (
            LETTER_SHAPE if self.letter else "")


LETTER_SHAPE = "\n      > <메일의 글 — 문단 사이는 빈 「>」 줄 · 정하실 말은 {?짐작|다른 말} · 근거가 없으면 {?|말|말}>"
DRAFTED = "임시보관함에 두고 그 화면을 Edge 에 띄웁니다 — 보내기는 직접 누르십니다"
NOT_SENT, UNSENT = " — 아직 안 나갔습니다", "써 둠 — 보내기 전"
# 회의실을 잡았다고 쓴 글이 그 방 없이 나갈 때 카드에 세우는 말 — 방이 지금 어떤가와 하실 일
ROOM_WAITS = "승인 대기"                        # 승인이 있어야 서는 방의 끝 — 잡기는 됐지만 방은 아직 아니다
ROOM_NONE, ROOM_WAITING, ROOM_UNSURE = "회의실은 잡지 않았습니다", f"회의실은 아직 「{ROOM_WAITS}」입니다", "회의실이 잡혔는지 아직 모릅니다"
UNBOOKED = "{room} — 글에 잡았다고 되어 있으면 고치신 뒤 보내 주세요"
MAIL_LABELS = ("받는 분", "참조", "붙임", "제목", "글")
MAIL_EXTRA = (("cc", CC_MARK), ("files", FILES_MARK), ("maybe", MAYBE_MARK))   # 메일이 나가는 꼴 — 적었을 때만 서는 칸
SPAN = (("start", ""), ("end", ""))             # 때가 든 일의 앞 두 칸 — 시작 · 끝

SENT = ((VALUE_TO, "{to}"), (VALUE_CC, "{cc}"), (VALUE_FILES, "{files}"))   # 메일을 넘길 때의 사람과 붙임
WHEN = (VALUE_WHEN, "{start} – {end} (서울)")   # 넘길 때 — 해까지 든 서울 시각 둘(사람이 읽는 줄은 해가 빠진다)
SENT_LINE = f"{VALUE_TO} {{people}}{{tail}}"   # 메일이 누구에게 어떤 꼴로 나가나

FIND = Kind("찾아 정리", VIA_RUN, "{what}", cells=(("what", ""),), values=((VALUE_WHAT, "{what}"),), cons="메일을 읽기만 합니다",
            short="찾아 정리", ready="찾아 정리해 올 수 있습니다", go="찾아 정리해 오기", head="찾아 정리했습니다", read_only=True, back="정리 읽기", rest="찾아 둠 — 보시기 전")   # 결과 이름표가 없다 — 메일 한 통에 한 줄이다
REPLY = Kind("답장 써 두기", VIA_RUN, f"{{how_said}}{SENT_LINE} — {{say}}", cells=(("to", ""), ("say", ""), ("mail", MAIL_MARK)),
             extra=(("how", HOW_MARK), *MAIL_EXTRA), values=((VALUE_MANNER, "{how}"), *SENT, (VALUE_MAIL, f"[{VALUE_MAIL}](mail:{{mail}})"), (VALUE_SAY, "{say}")),
             people="to", cons=DRAFTED, short="답장", ready="답장이 준비됐습니다", kept="답장 준비됨", go="답장 써 두기", head="답장을 써 두었습니다", tail=NOT_SENT, labels=MAIL_LABELS,
             letter=True, deed=reply_deed, back="써 둔 답장 보내기", rest=UNSENT)
MAIL = Kind("새 메일 써 두기", VIA_RUN, f"{SENT_LINE} · 「{{title}}」 — {{say}}", cells=(("to", ""), ("title", ""), ("say", "")),
            extra=MAIL_EXTRA, values=(*SENT, (VALUE_TITLE, "{title}"), (VALUE_SAY, "{say}")), people="to", cons=DRAFTED, short="새 메일", ready="메일이 준비됐습니다",
            kept="메일 준비됨", go="메일 써 두기", head="새 메일을 써 두었습니다", tail=NOT_SENT, labels=MAIL_LABELS,
            letter=True, deed=mail_deed, back="써 둔 메일 보내기", rest=UNSENT)
PASS = Kind("전달 써 두기", VIA_RUN, f"전달 · {SENT_LINE} — {{say}}", cells=(("to", ""), ("say", ""), ("mail", MAIL_MARK)),
            extra=MAIL_EXTRA, values=(*SENT, (VALUE_PASS, f"[{VALUE_PASS}](mail:{{mail}})"), (VALUE_SAY, "{say}")), people="to", cons=DRAFTED, short="전달",
            ready="넘기실 메일이 준비됐습니다", kept="전달 준비됨", go="전달 써 두기", head="전달할 메일을 써 두었습니다", tail=NOT_SENT,
            labels=MAIL_LABELS, letter=True, carries=True, deed=pass_deed, back="써 둔 전달 보내기", rest=UNSENT)
ROOM = Kind("회의실 잡기", VIA_RUN, f"{{when}} · {{room_name}} · 「{{title}}」 · {ATTEND_MARK}{{people}}{{tail}}",
            cells=(*SPAN, ("room", ""), ("title", ""), ("attend", ATTEND_MARK)), extra=(("maybe", MAYBE_MARK),), people="attend",
            values=(WHEN, (VALUE_ROOM, "{room}"), (VALUE_TITLE, "{title}"), (VALUE_ATTEND, "{attend}")),
            facts=((VALUE_WHEN, "{span}"), (VALUE_ROOM, "{room_name}"), (VALUE_TITLE, "{title}"), (VALUE_ATTEND, "{people}")),
            cons="{who}께 회의 안내 메일이 회사 메일로 가고, 내 일정에는 「" + ROOM_TITLE + "」{ro} 저절로 듭니다", short="회의실", ready="회의실을 골라 뒀습니다", kept="회의실 고름", go="회의실 잡기", tells=True,
            head="회의실을 잡았습니다", late="지난 회의라 잡지 않습니다", labels=("회의실", "때", "참석", "Teams", "내 일정"), dated=True, deed=room_deed)
TEAMS = Kind("Teams 회의 띄우기", VIA_RUN, f"{{when}} · 「{{title}}」 · {ATTEND_MARK}{{people}}{{tail}}",
             cells=(*SPAN, ("title", ""), ("attend", ATTEND_MARK)), extra=(("note", NOTE_MARK), ("maybe", MAYBE_MARK)), people="attend",
             values=(WHEN, (VALUE_TITLE, "{title}"), (VALUE_ATTEND, "{attend}"), (VALUE_NOTE, "{note}")),
             facts=((VALUE_WHEN, "{span}"), (VALUE_TITLE, "{title}"), (VALUE_ATTEND, "{people}"), (VALUE_NOTE, "{note}")),
             cons="제목 · 때 · 참석자를 채운 Teams 회의 예약 창을 띄웁니다 — [보내기]는 Teams 에서 직접 누르시고, 보내셔야 회의가 잡혀 초대가 가고 "
                  "내 일정에 보입니다", short="Teams 회의", ready="Teams 회의를 채워 뒀습니다", kept="Teams 회의 채워 둠", go="Teams 예약 창 띄우기",
             head="Teams 회의 예약 창을 띄웠습니다", tail=" — 보내셔야 잡힙니다",
             late="지난 회의라 띄우지 않습니다", labels=("제목", "때", "참석", "안내 글"), dated=True, deed=teams_deed, back="Teams 에서 보내기", rest="예약 창 띄움 — 보내기 전")
# 정해진 꼴이 없는 일 — 무엇을 · 어느 스킬로 할지는 비서가 짓고 뒤의 실행이 엮는다. 스킬이 늘면 이 표를 안 고쳐도 맡길 일이 는다
FREE = Kind("맡기기", VIA_RUN, "{say}", cells=(("name", ""), ("say", ""), ("gives", GIVES_MARK)), values=((VALUE_JOB, "{say}"), (VALUE_GIVES, "{gives}")),
            cons="{gives}", short="맡기기", head="맡기신 일을 마쳤습니다", named=True, back="맡기신 일 보기", rest="해 둠 — 보시기 전")
CAL = Kind("일정 넣기", VIA_PUT, "{put} · {vis}", cells=None, facts=((VALUE_WHEN, "{span}"), (VALUE_TITLE, "{title}"), (FACT_PLACE, "{place}"), (FACT_SEEN, "{seen}")),
           cons="내 일정함에만 넣습니다 — 아무에게도 알림이 안 갑니다", short="일정", ready="일정을 채워 뒀습니다", kept="일정에 없는 약속, 채워 둠",
           go="내 일정에 넣기", late="지난 약속이라 넣지 않았습니다", dated=True)   # 끝의 말은 넣은 손이 끝마다 짓는다(`put_press.WORDS`) — 머리가 없다
TALK = Kind("같이 의논", VIA_TALK, "{say}", cells=(("say", ""),), field=TALK_FIELD, topped=True, ready="같이 의논하실 일입니다", go="대화로 하기",
            cons="누르시면 이 카드의 근거를 담아 VS Code 에 대화를 열고 입력 칸에 채워 둡니다 — 확인하시고 Enter 를 누르시면 비서가 시작합니다")
BAD = Kind("", VIA_NONE, "{written}")            # 꼴이 틀린 칸 — 적힌 글 그대로 서고 맡길 수 없다

# 올라온 보고의 카드에만 — 자료를 다 챙겨 둔 보고라 어느 쪽이든 다시 안 찾는다.
REVIEW = Kind("검토 맡기기", VIA_RUN, "「{title}」 — 반대로도 편들어도 따져 검토서 한 장으로", cells=(("title", ""), ("mat", MAT_MARK)), field=REVIEW_FIELD,
              values=((VALUE_JOB, "「{title}」 — 양쪽에서 따져 검토서를 짓는다"), (VALUE_MAT, "{mat}"), (VALUE_HOW, REVIEW_GUIDE.as_posix())),
              cons="반대하는 눈과 편드는 눈으로 따진 검토서 한 장 — 보통 5~10분, 아무에게도 안 나갑니다",
              short="검토서", ready="검토를 맡기실 수 있습니다", go="검토 맡기기", head="검토서를 지었습니다", beside=True, read_only=True, run=FOR_REVIEW, labels=("결론", "검토서"), back="검토서 읽기")
DIVE = Kind("같이 파고들기", VIA_TALK, "{say}", cells=(("say", ""), ("mat", MAT_MARK)), field=DIVE_FIELD, topped=True, values=((VALUE_MAT, "{mat}"),),
            ready="같이 파고드실 보고입니다", go="대화로 열기",
            cons="지난번 보고와 관련 메일까지 읽어 둔 대화가 바로 본론부터 시작합니다 — 입력 칸을 보시고 Enter 를 누르시면 됩니다")
# 회의의 카드마다 코드가 세운다(`brief_tasks.meeting_task`) — 보고를 짓는 모델은 안 적으니 칸 이름이 없고, 자료는 누르신 뒤에 모은다
MEETING = Kind("회의 한 장", VIA_RUN, "「{title}」 — 들어가시기 전에 읽으실 한 장으로", cells=(*SPAN, ("title", "")), field="",
               values=((VALUE_JOB, "「{title}」 회의에 들어가시기 전에 읽으실 한 장을 짓는다"), WHEN, (VALUE_HOW, MEETING_GUIDE.as_posix())),
               cons="여기까지 온 길 · 아직 문제인 것 · 놓치기 쉬운 것을 한 장으로 — 보통 5분, 아무에게도 안 나갑니다",
               short="회의 한 장", ready="회의 한 장을 맡기실 수 있습니다", go="회의 한 장 만들기", head="회의 한 장을 지었습니다", beside=True, read_only=True, run=FOR_MEETING,
               labels=("한마디", "회의 한 장"), back="회의 한 장 읽기")

KINDS = (FIND, REPLY, PASS, MAIL, ROOM, TEAMS, CAL, FREE, TALK, REVIEW, DIVE, MEETING)
ROWS = {k.name: k for k in KINDS}
NAMED = {k.name: k for k in KINDS if k.field == DO_FIELD}   # 「바로 할 일」의 첫 값으로 적는 종류
FIELD_KINDS = {k.field: k for k in KINDS if k.field not in (DO_FIELD, "")}   # 칸 이름이 정한 종류 — 칸 전체가 그 종류의 값


def read_only(name: object) -> bool:
    """기록에 남은 종류 이름이 아무것도 안 바꾸는 종류인가 — 모르는 이름 · 글이 아닌 값(손으로 고친 기록)이면 거짓(됐는지 모를 수 있다)."""
    return isinstance(name, str) and ROWS.get(name, BAD).read_only
