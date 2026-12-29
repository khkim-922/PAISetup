"""업무 모드의 말 하나를 정식 대화에 넘길 글로 짓는다 — 친 말은 그대로 두고, 그 말만으로는 안 보이는 사실(답장을 건 글 · 함께 온 그림과 파일 · 앞의 답을 보기 전에
적었나 · 부르지 않고 적었나 · 채팅 모드에서 오간 말 · 멈춰 있는 일 · 창에서 복제한 대화인가)만 앞뒤에 붙인다. 보기만 하는 차례의 답과 대화가 적어 온 표지도 여기서 읽는다.

부르는 꼴::

    line = attached(m)                         # 그 글에 붙은 파일의 이름과 자리
    text = told(m, late, shown)                # ``shown`` 은 이 차례에 건넬 그림(``agent_pictures.Shown``) · ``late`` 는 앞의 답이 올라가기 전에 적은 말인가
    text = looking(text, halted, missed)          # 멈춘 일이 있어 보기만 하는 차례의 글 — ``halted`` 는 어떻게 멈췄나(``WHY`` 의 열쇠), ``missed`` 는 하지 않은 말들
    text = bare(text, alone) · copied(text, words) · beside(text, earlier) · refused(text, state)      # 켜지 않고 맡긴 방에 부르지 않고 적은 말 · 창의 대화를 복제해 잇는 첫 말 · 이 방의 앞 대화가
                                               # 따로 있을 때 · 하는 중인 창이라 프로그램이 안 이었을 때
    text = squeezed(text, said)                # 요약해 둔 대화에 처음 넘기는 말 — 방에 올린 마지막 답(``said``)을 그대로 함께 싣는다
    text = moved(text, was, lines, record)     # 사용자가 다른 앱으로 바꾼 뒤의 첫 말 — 그동안 방에서 오간 말과 앞 대화의 기록 자리를 함께 싣는다
    text = chatted(text, lines)                # 채팅하다 넘어온 말 — 그동안 에이전트와 오간 말을 함께 싣는다
    text = noted(text, notes)                  # 이 말에 붙은 사실들 — ``ALONE`` 혼자 보는 방에서 연 대화의 첫 말 · ``REJOINED`` 앞서 하던 대화로 돌아온 뒤의 첫 말 · ``GOING_ON`` 보기만 하던 말을 도구와 함께 다시 줄 때 · ``WHILE_OFF`` 꺼져 있던 동안 적은 말 · ``PICKED`` 일을 시키며 앱이나 모델도 고르신 말 · ``UNCLEAR`` 뜻을 여쭌 앞의 말에 하신 답 · ``NOT_CHOICE`` 고르는 말이라고 돌려줬는데 다시 읽어도 아닌 말 · ``NOT_SETTING`` 방의 설정이라고 돌려줬는데 아닌 말
    text = unposted(text, wrong)               # 앞의 답 가운데 방에 제대로 못 선 것(``agent_voice`` 의 갈래)과 프로그램이 이어 적은 말
    text = room(text, posts, who, asked)       # 방의 글을 함께 싣는다 — 사용자가 남이 적은 글을 짚은 차례(``asked``)거나, 지난번에 넘긴 말 뒤로 선 글이 있는 차례
    said, wants_over = over(said)              # 답에서 업무 모드를 끝내는 표지를 걷는다
    key = carries(said)                        # 다른 대화를 이으라는 표지의 열쇠 — 없으면 ""
    n = in_room(key)                           # 그 열쇠가 이 방의 앞 대화면 그 번호, PC 의 창이면 0
    marks(said)                                # 방에 놓을 답이 아니라 프로그램에 돌려준 표지(``BACK_TO_US``)인가
"""

from __future__ import annotations

import re
from collections.abc import Callable
from dataclasses import replace

import agent_marks as M
import agent_posts as P
import agent_voice as V
import agent_work_run as X
import teams_cache as T
import teams_rooms as R
from agent_home import rooms_of, stands_in
from agent_pictures import Shown
from teams_shelf import shelf

LATE = "(앞의 답이 올라가기 전에 적은 말)"
QUOTED = "[이 글에 답장으로 적은 말이다 — {who} · {when} · 글 {id}]\n{original}\n[답장을 건 글 끝]"
UNSEEN = "이 PC 의 Teams 캐시에 없는 글: {preview}"
DELETED = "(지운 글이다)"
ATTACHED = "[붙은 파일: {names} — Teams 방 {conv} 의 글 {id}]"
NOT_DONE = "missed"          # 끊긴 일은 없고 하지 않은 말만 있다 — ``WHY`` 의 열쇠
GO, OVER, ASIDE = "[일 재개]", "[업무 모드 끝]", "[내게 한 말 아님]"      # 대화가 줄 하나로 적는 표지(``agent_marks.alone`` 으로 듣는다)
BACK_TO_US = CHOOSES, POINTS, SETS = "[모델 고르기]", "[방의 글]", "[방 설정]"      # 방에 놓을 답이 아니라 프로그램에 돌려준 것 — 누가 할지를 두고 한 말이다 · 방의 다른 글을 봐야 한다 · 방의 설정을 두고 한 말이다
POST_CHARS, POSTS_MOST = 1500, 12_000      # 방의 글 하나에서 싣는 끝 · 다 합친 끝
GOING = "going"              # 앞의 답이 건넨 파일이 아직 올라가는 중이다 — ``UNPOSTED`` 의 열쇠
CARRY = re.compile(r"\[이어 하기 ([^\]\n]+)\]")
ROOM = "이 방"
IN_ROOM = re.compile(rf"{ROOM} *(\d?)")
OVER_LINE, MARK_LINE = (re.compile(rf"^[ \t>*`]*(?:{'|'.join(map(re.escape, marks))})[ \t*`]*$\n?", re.M) for marks in ((OVER,), BACK_TO_US))
LOOKING = f"""({{why}}{{missed}}
이번 차례는 읽고 찾는 도구만 있다. 아래의 말이 멈춘 일을 이으라거나, 새 일을 시키거나, PC 의 창에 시켜 둔 일을 두고 한 말이면 「{GO}」만 적는다. 같은 말이 도구를 다 갖춰 다시 온다. 어디까지 됐는지 묻는 말이면 기록과 파일을 보고 답한다.)"""
# 멈춘 까닭을 대화에 대는 말
WHY = {X.STOPPED: "하던 일을 사용자가 멈췄다.", X.TOO_LONG: "하던 일이 너무 오래 걸려 프로그램이 끊었다.", X.FAILED: "하던 일이 오류로 도중에 끝났다.",
       X.OFF: "하던 일이 프로그램이 꺼지며 도중에 끊겼다.", NOT_DONE: ""}
MISSED = "\n프로그램이 꺼져 있던 동안 온 말은 하지 않았다. 사용자도 이 목록을 보았다:\n{lines}"
GOING_ON = "(도구가 다 열렸다. 멈춰 있던 일은 아래의 말이 하라고 할 때만, 이미 된 것을 확인하고 잇는다.)"

BARE_ALONE, BARE_AMONG = "(혼자 보는 방에 그냥 적은 말이라 메모일 수 있다)", "(부르지 않고 적은 말이라 방 사람에게 한 말일 수 있다)"
CHATTED = ("(사용자가 채팅 모드에서 이 대화로 넘어왔다. 그동안 나눈 말이고, 「답」은 네가 급히 찾아 한 말이다.)"
           "\n\n[채팅 모드에서 오간 말]\n{lines}\n[오간 말 끝]")
COPIED = ("(PC 의 창에서 하던 대화를 복제해, 여기부터 Teams 방에서 잇는다. 어느 대화를 이을지 고르는 말은 이미 따랐다. 창에서 그 뒤에 더 한 일은 여기 없으니 이미 된 것을 먼저 확인하고, 아래의 말이 시킨 것을 한다.){words}")
COPIED_WORDS = "\n\n[사용자가 이 방에서 앞서 적은 말]\n{lines}\n[앞서 적은 말 끝]"
BESIDE = (f"(이 방에서 앞서 하던 대화들이다. 거기서 하던 일을 묻거나 잇는 말이면 「[이어 하기 {ROOM} <번호>]」만 적는다. 그 대화가 이어받는다.\n{{lines}})")
NO_WINDOW, CANNOT_COPY = "그런 대화를 찾지 못했다", "복제하지 못했다"      # ``REFUSED`` 에 대는 까닭
REFUSED = "(그 창은 잇지 않았다 — {state}. 사용자에게 알렸다. 그래도 이으라는 말이면 같은 표지를 다시 적는다.)"

MOVED = ("(사용자가 이 방의 일을 {was} 의 대화에서 이 대화로 옮겼다. 앞에서 한 일은 이미 된 것이다.{record})"
         "\n\n[그동안 이 방에서 오간 말]\n{lines}\n[오간 말 끝]")
RECORD = " 거기서 한 일의 기록은 {path} 에 있다."

ALONE = "(사용자 혼자 보는 방이다.)"
SQUEEZED = "(쉬는 동안 프로그램이 앞의 대화를 요약해 두었다."
LAST = " 요약에서 빠졌을 수 있어, 네가 방에 마지막으로 올린 답을 그대로 싣는다. 아래의 말은 이 답을 보고 한 말이다.)\n\n[마지막 답]\n{said}\n[마지막 답 끝]"
REJOINED = "(이 방에서 앞서 하던 이 대화를 사용자가 다시 이었다. 「하던 것」은 여기서 하던 일이다.)"
UNCLEAR = "(앞서 「{words}」라고 적으셔서 무엇을 두고 한 말인지 여쭈었다. 아래의 말이 그 답이다.)"
PICKED = "(아래 말에 든 앱 · 모델 이야기는 프로그램이 이미 따랐다.)"
WHILE_OFF = f"(프로그램이 꺼져 있던 동안 적은 말이다. 맡겨 둔 일을 두고 한 말이면 따르고, 다른 것을 시키거나 묻는 말이면 하기 전에 지금도 할지 한 줄로 묻는다. 메모면 「{ASIDE}」만 적는다.)"
NOT_CHOICE = "(앱 · 모델을 고르는 말은 아니라고 가렸다. 아래의 말에 답한다.)"
NOT_SETTING = "(방의 설정을 바꾸는 말은 아니라고 가렸다. 아래의 말에 답한다.)"
UNPOSTED = {V.FILES: "앞 답이 건넨 파일은 방에 붙지 못했다. 프로그램이 글만 올리고 파일의 자리를 방에 적었다.",
            V.POST: "앞 답은 방에 다 서지 못했다. 사용자가 못 본 데가 있다.",
            V.MAYBE: "앞 답이 방에 섰는지 프로그램도 모른다.",
            GOING: "앞 답이 건넨 파일은 아직 방에 올라가는 중이었다."}
SAID_AFTER = "앞 답에 이어 프로그램이 방에 이렇게 적었다: 「{text}」"
NO_BOT = ("({names} 님의 에이전트는 이 PC 에서 안 보여 부탁을 못 전했고, 앞의 답은 방에 안 올렸다. 이름 뒤 괄호는 그 이름으로 끝나는 온 이름들이다. 괄호가 있으면 한 분뿐이어도 그분으로 치지 말고 온 이름을 대어 그분이 맞는지 사용자에게 여쭌다. 괄호가 없으면 「[맡기기 …]」로 바꾼다. 그 한 장이면 그분께 바로 말한다. 어느 쪽이든 답을 통째로 다시 적는다.)")
ROOM_WORDS = "(이 방에 최근 선 글이다. 아래의 말이 가리키는 글을 여기서 찾는다.)\n\n[방의 글]\n{lines}\n[방의 글 끝]"


def told(m: T.Message, late: bool, shown: Shown) -> str:
    quoted = _quoted(m, shown) if m.quoted else ""
    return "\n\n".join(filter(None, (LATE if late else "", quoted, m.words, *P.beside(replace(m, conv=stands_in(m)), ATTACHED, pictures=shown.marks(m)))))


def attached(m: T.Message) -> str:
    return ATTACHED.format(names=" · ".join(name for name, _ in m.files), conv=stands_in(m), id=m.id)


def _quoted(m: T.Message, shown: Shown) -> str:
    try:
        there = rooms_of(m.conv)
        original = next((x for x in shelf.read().messages if x.conv in there and x.id == m.quoted), None)
    except T.CacheError:
        original = None
    if original is None:
        return QUOTED.format(who="보낸 사람 모름", when="때 모름", id=m.quoted, original=UNSEEN.format(preview=m.preview or "(글자 없음)"))
    if original.deleted or not R.posted([original]):
        return QUOTED.format(who=original.sender, when=R.stamp(original.at), id=original.id, original=DELETED)
    return QUOTED.format(who=original.sender, when=R.stamp(original.at), id=original.id, original=P.whole(original, ATTACHED, shown.marks(original)) or "(글자 없음)")


def looking(text: str, halted: str, missed: list[str]) -> str:
    return f"{LOOKING.format(why=WHY[halted], missed=MISSED.format(lines=chr(10).join(f'- {x}' for x in missed)) if missed else '')}\n\n{text}"


def bare(text: str, alone: bool) -> str:
    return f"{BARE_ALONE if alone else BARE_AMONG}\n\n{text}"


def chatted(text: str, lines: list[str]) -> str:
    return f"{CHATTED.format(lines=chr(10).join(lines))}\n\n{text}"


def squeezed(text: str, said: str) -> str:
    """``said`` 는 방에 올린 마지막 답 — 모르면 ""."""
    return f"{SQUEEZED + LAST.format(said=said) if said else SQUEEZED + ')'}\n\n{text}"


def copied(text: str, words: list[str]) -> str:
    lines = COPIED_WORDS.format(lines="\n".join(f"- {x}" for x in words)) if words else ""
    return f"{COPIED.format(words=lines)}\n\n{text}"


def beside(text: str, earlier: tuple[str, ...]) -> str:
    return f"{BESIDE.format(lines=chr(10).join(f'{n}. {x}' for n, x in enumerate(earlier, 1)))}\n\n{text}"


def no_bot(names: list[str]) -> str:
    return NO_BOT.format(names=" · ".join(names))


def refused(text: str, state: str) -> str:
    return f"{REFUSED.format(state=state)}\n\n{text}"


def moved(text: str, was: str, lines: list[str], record: str) -> str:
    return f"{MOVED.format(was=was, lines=chr(10).join(lines), record=RECORD.format(path=record) if record else '')}\n\n{text}"


def noted(text: str, notes: tuple[str, ...]) -> str:
    return "\n\n".join((*notes, text))


def unposted(text: str, wrong: list[str]) -> str:
    return f"({' '.join(UNPOSTED.get(x, x) for x in dict.fromkeys(wrong))})\n\n{text}"


def room(text: str, posts: list[T.Message], who: Callable[[T.Message], str], asked: bool = True) -> str:
    """``asked`` 는 사용자가 방의 글을 짚어 싣는가 — 아니면 그 사이 선 글을 늘 싣는 것이다."""
    lines = P.rows(posts, POST_CHARS, POSTS_MOST, who, ATTACHED)[0]
    return f"{(ROOM_WORDS if asked else P.EARLIER).format(lines=lines or '(글이 없다)')}\n\n{text}"


def marks(said: str) -> bool:
    return any(M.alone(said, x) for x in BACK_TO_US)


def unmarked(said: str) -> str:
    return MARK_LINE.sub("", said).strip()


def carries(said: str) -> str:
    """줄 하나로 선 표지만 듣는다 — 표지를 설명하는 글에 든 것은 아니다."""
    return next((m[1].strip() for line in said.splitlines() if (m := CARRY.fullmatch(line.strip(M.TRIM)))), "")


def in_room(key: str) -> int:
    found = IN_ROOM.fullmatch(key)
    return int(found[1] or 1) if found else 0


def over(said: str) -> tuple[str, bool]:
    left, n = OVER_LINE.subn("", said)
    return left.strip(), bool(n)
