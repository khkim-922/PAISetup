"""보고 창을 그린다 — 읽은 보고 글(`brief_text.Report`)과 창이 보이는 지금 모습을 보고 창의 HTML(`build` · 틀 `assets/report.html` · 스크립트
`assets/report.js`)로. 줄 안의 한 걸음(`inline_walk`)은 `render_base.py` 가 들고 이 파일은 창의 겉(`WindowSkin`)만 끼운다. 메일 한 장은
곁의 `render_mail.py` 가 이 HTML 에서 끌어낸다 — 창의 짜임은 줄의 style 로 옮겨질 수 있게 가상 요소에 기대지 않는다.
파일을 쓰거나 사용자 폴더를 읽지 않고 망에 닿지 않는다 — 짓는 글만 낸다. 무엇을 지키고 왜 그런가는 `references/DESIGN.md` 가 든다.
"""

from __future__ import annotations

import base64
import datetime as dt
import hashlib
import html
import json
import pathlib
import string
import sys
from dataclasses import dataclass, field

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))   # 곁의 손가락들 — `-I` 로 돌아도 싣는다
import clock as T  # noqa: E402
import day_plan as BD  # noqa: E402
import prefs_file as P  # noqa: E402
import render_day as RD  # noqa: E402
from render_base import DATELINE, MAIL_HOLE, MAIL_HREF_ATTR, MAIL_URL, NO_TIME_SAID, TEMPLATE, inline_walk, mail_url  # noqa: E402
import records as R  # noqa: E402
from brief_const import APP_NAMES, CLI_CLAUDE, CLI_COPILOT, COPILOT_APP, COPILOT_KEY  # noqa: E402 — 부탁을 여는 앱의 이름
from brief_const import (APPR_OPEN_S, MAIL_OPEN_S, MAIL_PREFIX, CUT_SCREENS, APPR_PREFIX, ASK_KEY, ASK_NO_VSCODE, ASK_OPEN_CEILING_S, ASK_TAKE_S, AWAY_KEY, CAL_PREFIX, DONE_PREFIX, ECM_KEY,  # noqa: E402
                         HAND_KEY, HAND_STALE_S, HHMM, PICK_PREFIX, RUN_PREFIX, RUN_TAKE_S, SEOUL_OFFSET, STATE_KEY, TASK_BAD,
                         TASK_PREFIX, TIMES_KEY, UNQUIET_PREFIX, VIA_EDGE, WEEKDAYS, OPENED,
                         MARK_DONE, MARK_LATER, MARK_QUIET, MARK_OPEN, MARK_CLEAR, CARD_DOING, CARD_DONE, CARD_ASKED, CARD_FAILED, CARD_UNSURE,
                         PRESS_DONE, PRESS_SESSION, PRESS_STOPPED, PRESS_NOHAND, PRESS_NOANSWER, PRESS_REFUSED)
from brief_cards import WAIT_ME, WAIT_THEM, card_head, card_name, item_key, item_title  # noqa: E402
from brief_inline import OVER, UNID_HEX, approvals_in, mail_label, mails_in, plain  # noqa: E402
from brief_letter import PICK_MAX, Choice, letter_of, unseen_numbers  # noqa: E402
from brief_people import people_in  # noqa: E402
from brief_sections import DONE_SECTION, NOTICE_HEAD, RECORD_SECTIONS, is_asks, is_empty_done, is_meetings, names_section  # noqa: E402
from brief_tasks import (ROW_BAD, ROW_PUT, ROW_RUN, ROW_TALK, ROW_TALK_TOP, ROW_UNKEYED, TOP_MARK, Task, task_cells,  # noqa: E402
                         asks_time, card_shaped, dated_card, report_rows, row_shape, take_card)
from brief_text import BULLET, Block, Item, Report  # noqa: E402
from task_kinds import TEAMS, VIA_TALK  # noqa: E402

SCRIPT = TEMPLATE.with_name("report.js")      # 창의 하나뿐인 스크립트 — 누르신 표시 · 고르신 시각. CSP 는 지을 때마다 이 글의 해시만 연다


ASK_MAX = 1000                                 # 칸이 받는 글자 수 — 두 번 인코딩한 주소가 Windows 명령 줄 한도의 절반 남짓에 든다
ASK_OFF = "이 창은 메일 비서의 Edge 밖에서 열려 여기서는 부탁하실 수 없습니다 — 대화에서 말씀해 주세요."
# 부탁 칸의 설명 — 여는 앱마다(`asks.opener`). VS Code 의 Claude Code 와 Copilot 앱은 말을 채워 두기만 하고, Copilot CLI 는 채워 두는 길이 없어 받자마자 시작한다
ASK_HINTS = {CLI_CLAUDE: "누르시면 VS Code 에 새 대화가 열리고 이 말이 입력 칸에 채워집니다 — 아직 보내지 않은 상태라, 확인하시고 Enter 를 누르시면 비서가 시작합니다.",
             COPILOT_APP: "누르시면 Copilot 앱이 열립니다 — 앱이 새 세션을 열지 물으면 Allow 를 누르세요. 이 말이 입력 칸에 채워지고, 확인하신 뒤 보내시면 비서가 시작합니다.",
             CLI_COPILOT: "누르시면 Copilot 이 새 창에서 이 말을 받아 바로 시작합니다 — 이어 하실 말씀은 그 창에서 하시면 됩니다."}
PUT_NOKEY = "이 창에서는 넣지 않습니다 — 까닭은 위 카드에 적었습니다"

PICK_EMPTY, PICK_OWN = "고르실 말", "직접 쓰기…"
LETTER_GUESSED = "점선 밑줄은 비서의 짐작입니다 — 눌러 바꾸실 수 있습니다."
LETTER_ASKED = "「고르실 말」은 근거를 못 찾아 비워 두었습니다 — 고르셔야 맡기실 수 있습니다."
TOP_TAG = "· 「비서에게 부탁하기」에 추천으로 올린 일"
APPR_GO = "결재 창 열기"                       # 결재 문서 곁의 단추 — 창 곁의 손이 형제 스킬 company-approval 의 open 으로 그 창을 띄운다
PUT_CANCEL, TALK_GO = "넣기 취소", "대화로 열기"   # 기다리는 「일정 넣기」를 거두는 카드의 단추 · 대화로 여는 줄의 단추
UNQUIET_GO, TIME_DROP = "다시 넣기", "빼기"      # 「보고에서 빼는 것」 줄의 단추 · 보고 시각 칩의 단추
TICK_LABEL = "바로 맡길 일에 넣기"
BOARD_TITLE = "바로 맡길 일"
ASK_SUGGEST_HINTS = {CLI_CLAUDE: ("「{title}」 카드의 일입니다. 그대로 누르시면 이 말로, 치시면 치신 말로 VS Code 에 대화를 열어 입력 칸에 채워 둡니다 — "
                                 "확인하시고 Enter 를 누르시면 비서가 시작합니다."),
                     COPILOT_APP: ("「{title}」 카드의 일입니다. 그대로 누르시면 이 말로, 치시면 치신 말로 Copilot 앱을 엽니다 — 앱이 새 세션을 열지 물으면 "
                                   "Allow 를 누르시고, 채워진 말을 확인하신 뒤 보내시면 비서가 시작합니다."),
                     CLI_COPILOT: "「{title}」 카드의 일입니다. 그대로 누르시면 이 말로, 치시면 치신 말로 Copilot 을 새 창에 띄워 바로 시작합니다."}
TICK_NONE, TICK_TODO, TICK_DONE = "", "todo", "done"   # 줄의 단추 — 없음 · 할 일의 줄(셋 · 바탕은 안 눌림) · 「끝났다고 하신 것」의 줄(끝났음 하나 · 바탕은 눌림)
TICK_ASK = "ask"                                       # 여쭐 것의 물음 — 단추 대신 고르는 칸(처음엔 골라 둠)
ASK_LABEL, MENU_TITLE, KEPT_TITLE = "비서에게 부탁하기", "보고 맞추기", "빼고 미룬 것"   # 머리와 왼쪽 목록에 함께 서는 이름
DAY_KEY = "brief-day"                                  # 시간표에서 옮기신 자리 — 창만 읽고 쓰고, 거두는 손은 안 본다
DAY_MISSING = "보고 글에 시간표의 날이 없습니다"          # 칸은 있는데 제목 밑의 「시간표:」 줄을 못 읽었을 때 시간표에 서는 까닭
ANSWER_GO = "답하기"                                  # 여쭐 것의 절 끝 단추 — 고르신 물음을 채운 대화를 부탁 칸의 길로 연다
ANSWER_HINTS = {CLI_CLAUDE: "고르신 물음이 VS Code 새 대화의 입력 칸에 채워집니다 — 물음마다 답을 이어 쓰시고 Enter 를 누르시면 비서가 업무 파일에 적어 둡니다.",
                COPILOT_APP: "고르신 물음이 Copilot 앱에 채워집니다 — 앱이 새 세션을 열지 물으면 Allow 를 누르시고, 물음마다 답을 이어 써 보내시면 비서가 업무 파일에 적어 둡니다.",
                CLI_COPILOT: "고르신 물음을 Copilot 에 보냅니다 — Copilot 이 새 창에서 물음마다 답을 여쭙고 업무 파일에 적어 둡니다."}
MARK_DONE_SAID, MARK_LATER_SAID = "다음 보고부터 올리지 않습니다", "내일 첫 보고에 다시 올립니다"   # 누르신 뒤 창이 다는 말
# 할 일의 줄에 서는 단추 — (표시의 값, 단추 글, 단추에 올리면 보이는 말). 「끝났다고 하신 것」의 줄에는 첫 것만 선다
MARKS = ((MARK_DONE, "끝났음", f"끝난 일 — {MARK_DONE_SAID}"),
         (MARK_LATER, "내일 다시", f"오늘은 넘기고 {MARK_LATER_SAID}"),
         (MARK_QUIET, "이런 건 빼기", "이 메일과 같은 곳 · 같은 꼴의 메일은 다음 보고부터 빼고 「이 보고가 본 데」에 수만 적습니다(왼쪽 목록의 「빼고 미룬 것」에서 되돌립니다)"))
TICK_OFF = "이 창은 메일 비서의 Edge 밖에서 열려 누르신 것을 받지 않습니다 — 끝난 일 · 미룰 일은 대화에서 말씀해 주세요."
# 부탁 칸도 서는 창의 같은 줄 — 부탁 칸의 줄(ASK_OFF)과 거의 같은 말이라 창의 스크립트가 이 한 줄만 세운다
TICK_ASK_OFF = "이 창은 메일 비서의 Edge 밖에서 열려 누르신 것을 받지 않고, 여기서 부탁하실 수도 없습니다 — 끝난 일 · 미룰 일 · 부탁은 대화에서 말씀해 주세요."
PEOPLE_BAD = "적힌 꼴이 틀려 사람별에 세우지 않았습니다"
TIMES_OFF = "사람 없는 보고가 걸려 있지 않습니다 — 대화에서 「보고 시각 걸어 줘」 하시면 겁니다"   # 보고 시각이 안 걸린 때 — 창의 스크립트는 「지금은 」을 앞에 붙인다
# 보고 맞추기의 시각 곁 한 줄 — 보고 시각을 건 것이 곧 그 시각의 스스로 로그인이라 고를 거리가 아니라 사실과 그 값으로 말한다
TIMES_LOGIN = (" 첫 시각은 그 보고 앞에 한 번, 뒤 시각은 비서 쪽 사내 세션이 끊겨 있을 때만 비서가 스스로 로그인합니다 — 평소 Edge 에 "
               "EP 로그인이 살아 있으면 그 로그인을 빌려 아무것도 안 끊깁니다. 없거나 못 읽는 PC 면 비서의 창이 로그인해 "
               f"{CUT_SCREENS}이 끊겨 거기서는 앱을 새로 못 띄웁니다 — 그 보고가 끝나면 곧 비서가 로그인을 평소 Edge 로 "
               "돌려드립니다.")



# ── 줄 안 — 이스케이프와 메일 링크 ──────────────────────────────────────────

@dataclass
class Ink:
    """줄 안을 짓는 손 — 메일함 주소를 들고, 지은 링크 · 링크로 못 지은 메일 번호 · 번호 꼴이 아닌 mail: 표시 · 누름 단추 무리를 세고,
    사람을 댄 줄(`WAIT_ME` · `WAIT_THEM`)을 모은다 — (칸 이름, 주소, 이름, 줄의 닻, 일 이름, 기한 지남 표지)."""
    mailbox: str | None
    links: int = 0
    unlinked: int = 0
    bad_refs: int = 0
    bad_approvals: int = 0          # 결재 문서 id 의 꼴이 아닌 approval: 표시
    boxes: int = 0
    keyed: set = field(default_factory=set)         # 단추를 단 일 열쇠 — 창의 표시는 열쇠마다 하나라 한 열쇠에 단추는 한 벌이다
    letter_gaps: list = field(default_factory=list)   # 메일의 글에서 모델이 메울 것(`letter_gaps`)
    bad_tasks: list = field(default_factory=list)   # 꼴이 틀린 맡길 일의 칸 — 그 글 그대로(끝 줄 앞에서 경고한다)
    tasks: list = field(default_factory=list)       # 선 「바로 할 일」 — (Task, 카드의 닻)
    rows: dict = field(default_factory=dict)        # 줄마다 미리 가른 것 — {id(줄): (맡길 일, 앞의 점, 끝의 칸, 시각 없는 모임인가)}(`report_rows`)
    top_id: str | None = None                       # 부탁 칸에 미리 세울 「대화로 할 일」의 번호
    ready: str = ""                                 # 부탁을 여는 앱(`asks.opener` — claude · copilot) — 없으면 빈 글이고 「대화로 열기」를 안 세운다
    openers: dict = field(default_factory=dict)     # 창에서 앱을 고르는 PC 의 {고르신 갈래: 부탁을 여는 앱}(`asks.openers`) — 고를 것이 없으면 빈 것
    tops: int = 0                                   # 추천 표가 붙은 「대화로 할 일」의 수 — 둘 넘으면 아무것도 안 올리고 경고한다
    waits: list = field(default_factory=list)
    slots: dict = field(default_factory=dict)       # 시간표에 설 줄 — {id(줄): 그 줄의 「시간표:」 칸(`day_plan.Slot`)}. 시간표가 없는 보고면 빈 것
    entries: list = field(default_factory=list)     # 그 줄들을 창에 선 차례로 — `day_plan.Entry`(줄 · 칸 · 카드의 닻)
    talks: dict = field(default_factory=dict)       # 시간표에 선 카드의 같이 의논할 일 — {카드의 닻: Task}
    no_day: bool = False                            # 제목 밑에 「시간표:」 줄이 없다 — 끝 줄 앞에서 경고한다
    bad_slots: list = field(default_factory=list)   # 꼴이 틀린 「시간표:」 칸 · 줄 — 쓴 그대로(끝 줄 앞에서 경고한다)
    bad_people: list = field(default_factory=list)  # 꼴이 틀린 사람 칸 — 「이름: 값」 그대로(끝 줄 앞에서 경고한다)

    def mail(self, label_html: str, unid: str) -> str:
        """메일 링크 하나 — 메일함 주소가 있으면 웹메일에서 그 메일을 여는 링크(링크 수를 센다), 없으면 글 곁에 메일 번호(못 이은 수를 센다)."""
        unid = unid.upper()
        if self.mailbox is None:
            self.unlinked += 1
            return f'{label_html} <span class="unid">{unid}</span>'
        self.links += 1
        href = html.escape(mail_url(self.mailbox, unid), quote=True)
        return f'<a href="{href}" data-mail="{unid}" target="_blank" rel="noopener noreferrer">{label_html}</a>'

    def inline(self, text: str, links: bool = True) -> str:
        """줄 안 — 창의 겉(`WindowSkin`)으로. `links` 가 거짓이면 링크 · 표 없이 글만 짓는다(링크 글 속 · 왼쪽 목록 · 창의 이름)."""
        return inline_walk(text, WindowSkin(self, links))


class WindowSkin:
    """창의 겉 — 메일 링크는 웹메일에서 그 메일을 여는 링크(`Ink.mail` 이 센다), 사람 · 회의실은 이름이 서고 주소 · id 는 올리면 보이는 표,
    표지는 둥근 표, 굵게는 <strong>. `links` 가 거짓이면 링크 · 사람 · 회의실의 겉 없이 글만 — 같은 글을 링크 없이 한 번 더 짓는 자리라
    번호가 아닌 mail: 표시도 안 센다."""

    def __init__(self, ink: Ink, links: bool = True):
        self.ink, self.links = ink, links

    def inside(self) -> WindowSkin:
        """링크 글 속에 쓸 겉 — 같은 창의 겉에서 링크 · 사람 · 회의실의 겉을 뺀 것."""
        return WindowSkin(self.ink, False)

    def code(self, words: str) -> str:
        """고정 글자 — <code> 로."""
        return f"<code>{html.escape(words, quote=True)}</code>"

    def bad_ref(self) -> None:
        """꼴이 틀린 메일 표시 하나를 센다 — 링크를 짓는 판에서만."""
        self.ink.bad_refs += self.links

    def mail(self, inner: str, unid: str) -> str:
        """메일 표시 — 링크를 짓는 판이면 웹메일 링크(`Ink.mail`), 아니면 글만."""
        return self.ink.mail(inner, unid) if self.links else inner

    def person(self, inner: str, addr: str) -> str:
        """사람 — 이름에 주소를 올리면 보이는 표로, 링크 없는 판이면 이름만."""
        return f'<span class="person" title="{html.escape(addr, quote=True)}">{inner}</span>' if self.links else inner

    def room(self, inner: str, rid: str) -> str:
        """회의실 — 이름에 id 를 올리면 보이는 표로, 링크 없는 판이면 이름만."""
        return f'<span class="room" title="{html.escape(rid, quote=True)}">{inner}</span>' if self.links else inner

    def bad_approval(self) -> None:
        """꼴이 틀린 결재 문서 표시 하나를 센다 — 링크를 짓는 판에서만."""
        self.ink.bad_approvals += self.links

    def approval(self, inner: str, doc: str) -> str:
        """결재 문서 — 이름 곁에 숨은 「결재 창 열기」 단추(창의 스크립트가 누름을 남길 수 있는 창에서만 꺼낸다)와 그 끝의 말 자리. 누르시면 창 곁의
        손이 그 문서의 창을 평소 Edge 에 띄운다 — 결재 · 반려 · 상신은 사람이 그 창에서 누른다. 링크 없는 판이면 이름만."""
        if not self.links:
            return inner
        d = html.escape(doc, quote=True)
        return (f'<span class="appr" title="{d}">{inner}<button type="button" class="appr-go" data-appr="{d}" hidden>{APPR_GO}</button>'
                f'<span class="appr-said" data-appr="{d}" aria-live="polite"></span></span>')

    def pill(self, words: str, over: bool) -> str:
        """표지 — 둥근 표로(`over` 면 넘친 표)."""
        return f'<span class="{"pill over" if over else "pill"}">{html.escape(words, quote=True)}</span>'

    def bold(self, inner: str) -> str:
        """굵게 — <strong> 으로."""
        return f"<strong>{inner}</strong>"


def attr(**kv: str | None) -> str:
    """`data-…` 속성 — 값이 None 이면 뺀다. 이름의 「_」는 「-」로."""
    return "".join(f' data-{k.replace("_", "-")}="{html.escape(v, quote=True)}"' for k, v in kv.items() if v is not None)


def todo_block(tasks: list[Task], ink: Ink, anchor: str, top_id: str | None, ready: str) -> str:
    """카드 끝의 할 일 칸 — 줄마다 꼴을 가르고(`brief_tasks.row_shape`) → 끝 줄 앞의 경고와 창 곁의 손이 받을 일에 세고(`note_row`) → 그 꼴의
    줄을 짓는다(`ROW_WORDS`). 칸이 없으면 빈 글."""
    out = []
    for t in tasks:
        shape = row_shape(t, top_id)
        note_row(ink, t, shape, anchor)
        out.append(ROW_WORDS[shape](t, shape, anchor, ready))
    return f'<div class="todo">{"".join(out)}</div>' if out else ""


def letter_gaps(it: Item, tasks: list[Task]) -> list[str]:
    """줄 하나의 메일 글에서 모델이 메울 것 — 글 없는 답장 · 카드에 안 달린 답할 메일 · 카드에 근거가 안 보이는 수 · 붙을 자리가 아닌 글."""
    seen = plain(" ".join([it.text, *task_cells(it.subs)[1]]))      # 맡길 일의 줄은 근거가 아니다 — 할 말은 비서의 글이고 메일 번호의 숫자가 섞인다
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
        unseen = unseen_numbers(t.letter, seen)
        if unseen:
            out.append(f"{name}: 카드에 근거가 없는 수 {' · '.join(unseen)}")
    broken = sum((made := letter_of(lines)) is not None and made.broken for lines in it.letters.values())
    if broken:
        out.append(f"「{card_name(it)}」: 정하실 말의 표시가 깨졌다 — 한 줄 안에서 {{?…}} 로 닫고 겹치지 않는다")
    if len(it.letters) > sum(t.letter is not None for t in tasks) + broken:
        out.append(f"「{card_name(it)}」: 답장 · 새 메일 칸이 아닌 줄 아래의 글은 창에 안 선다 — 그 칸의 꼴이 맞나, 글의 줄마다 들여 쓴 「> 」 가 섰나를 본다")
    return out


def pick_field(c: Choice, n: int) -> str:
    """정하실 말 한 자리 — 고르는 칸과, 「직접 쓰기」를 고르셨을 때만 서는 글 칸(창의 스크립트가 꺼낸다). 짐작이 없는 자리는 빈 채로 선다."""
    first = "" if c.guess else f'<option value="" selected>{PICK_EMPTY}</option>'
    options = "".join(f'<option value="{html.escape(x, quote=True)}">{html.escape(x)}</option>' for x in c.options)
    label = f"정하실 말 {n + 1}"
    return (f'<span class="pick{"" if c.guess else " open"}"><select aria-label="{label}">{first}{options}'
            f'<option value="" data-own="1">{PICK_OWN}</option></select>'
            f'<input type="text" maxlength="{PICK_MAX}" aria-label="{label} — 직접 쓰기" hidden></span>')


def letter_sheet(t: Task, ink: Ink) -> str:
    """메일의 글 한 장 — 받는 분 · 답할 메일 · 글(정하실 말은 그 자리의 고르는 칸) · 그 칸이 무엇인가 한 줄."""
    heads = "".join(f"<dt>{html.escape(k)}</dt><dd>{v}</dd>" for k, v in
                    [("받는 분", html.escape(t.people)), *([("제목", html.escape(t.title))] if t.title else []),
                     *([("답할 메일", html.escape(plain(mail_label(" ".join(t.lines), t.mail)) or "원래 메일"))] if t.mail else [])])
    paras = "".join("<p>" + "".join(pick_field(t.letter.choices[x], x) if isinstance(x, int) else html.escape(x).replace("\n", "<br>")
                                    for x in para) + "</p>" for para in t.letter.pieces())
    guessed, asked = sum(bool(c.guess) for c in t.letter.choices), sum(not c.guess for c in t.letter.choices)
    notes = [LETTER_GUESSED] * bool(guessed) + [LETTER_ASKED] * bool(asked)
    note = f'<p class="letter-note">{html.escape(" ".join(notes))}</p>' if notes else ""
    return f'<div class="letter"{attr(letter=t.id)}><dl class="letter-head">{heads}</dl><div class="letter-body">{paras}</div>{note}</div>'


def note_row(ink: Ink, t: Task, shape: str, anchor: str) -> None:
    """할 일 줄 하나를 그 꼴대로 센다 — 꼴이 틀린 칸은 그 글 그대로(끝 줄 앞에서 경고한다), 누를 수 있는 일은 창 곁의 손이 받을 일로(그 줄의
    닻과 함께)."""
    if shape == ROW_BAD:
        ink.bad_tasks.append(f"{t.field}: {t.written}")
    elif shape in (ROW_PUT, ROW_RUN):
        ink.tasks.append((t, anchor))


def inert_row(label: str, text: str, said: str) -> str:
    """누를 수 없는 줄 — 이름표 · 글 · 안 맡는다는 말. 창 스크립트 · CSS 가 읽는 class 의 꼴은 이 한 자리다."""
    return (f'<div class="todo-row bad"><span class="todo-what"><span class="kind">{html.escape(label)}</span>{html.escape(text)}'
            f'<span class="todo-cons no">{html.escape(said)}</span></span></div>')


def bad_row(t: Task, shape: str, anchor: str, ready: str) -> str:
    """꼴이 틀린 칸의 줄 — 칸 이름 · 적힌 글 그대로 · 맡길 수 없다는 말."""
    return inert_row(t.field, t.written, TASK_BAD)


def talk_row(t: Task, shape: str, anchor: str, ready: str) -> str:
    """「대화로 할 일」의 줄 — 줄 · 추천이면 그 표 · `ready`(부탁을 여는 앱)가 있으면 숨은 「대화로 열기」(창의 스크립트가 꺼낸다).
    누르면 무엇이 되나는 창 머리의 부탁 칸이 한 번 말한다 — 카드마다 되풀이하지 않는다. `ready` 가 빈 글이면 추천 표도 안 단다."""
    is_top = ready and shape == ROW_TALK_TOP
    tag = f'<span class="top-tag">{html.escape(TOP_TAG)}</span>' if is_top else ""
    go = f'<button type="button" class="put ghost talk-go" hidden>{TALK_GO}</button>' if ready else ""
    return (f'<div class="todo-row"{attr(talk=t.id, words=t.words(), line=t.line, top="1" if is_top else None)}>'
            f'<span class="todo-what"><span class="kind talk">{t.kind}</span>「{html.escape(t.line)}」{tag}</span>{go}</div>'
            '<p class="put-note" aria-live="polite"></p>')


def unkeyed_row(t: Task, shape: str, anchor: str, ready: str) -> str:
    """열쇠를 못 받은 일정 넣기의 줄 — 줄과 이 창에서는 안 넣는다는 말. 까닭은 마무리(`finish.py`)가 카드의 점으로 넣었다."""
    return inert_row(t.kind, t.line, PUT_NOKEY)


def task_row(t: Task, shape: str, anchor: str, ready: str) -> str:
    """누를 수 있는 일의 줄 — 숨은 표시 칸(막대 하나로 맡길 목록에 넣고 빼기) · 줄 · 무엇이 되나 · 숨은 「넣기 취소」(일정 넣기면 그 열쇠와 시작을
    단다 — 기다리는 그 누름을 거둔다) · 결과 자리. 표시 칸과 단추는 창의 스크립트가 누름을 남길 수 있는 창에서만 꺼낸다(스크립트가 막혀도 누를 수
    없는 단추는 안 선다)."""
    label = f"{TICK_LABEL} — " + (f"카드 {t.num} " if t.num else f"「{t.card}」 ") + t.label
    data = attr(t=t.id, kind=t.kind, k=t.name or t.row.short, c=t.num or "", title=t.card, anchor=anchor, line=t.line, head=t.row.head,
                tail=t.row.tail or None, start=t.start or None, late=t.row.late or None, ev="\n".join(t.evidence))
    key = attr(key=t.put.key, start=t.start) if shape == ROW_PUT else ""   # 시작은 줄과 같은 한 값(`Task.start`) — 창의 늦음 잠금이 둘을 읽는다
    return (f'<div class="todo-row"{data}><span class="todo-tick" hidden><input type="checkbox" checked{attr(t=t.id)} '
            f'aria-label="{html.escape(label, quote=True)}"></span><span class="todo-what"><span class="kind">{html.escape(t.label)}</span>'
            f'{html.escape(t.line)}<span class="todo-cons">{html.escape(t.cons)}</span></span>'
            f'<button type="button" class="put put-cancel"{key} hidden>{PUT_CANCEL}</button><span class="st" hidden></span></div>'
            '<p class="put-note" aria-live="polite"></p><div class="run" hidden></div>')


# 할 일 줄의 꼴마다 그 줄을 짓는 조각 — 꼴은 `brief_tasks.row_shape` 가 가른다
ROW_WORDS = {ROW_BAD: bad_row, ROW_TALK: talk_row, ROW_TALK_TOP: talk_row, ROW_UNKEYED: unkeyed_row,
             ROW_PUT: task_row, ROW_RUN: task_row}


# ── 짓기 — 덩이를 틀의 자리로 ──────────────────────────────────────────────


def tick_box(it: Item, ink: Ink, tick: str) -> str:
    """누름 단추 무리 — 줄의 일 열쇠(`item_key` — 「일:」 칸의 메일, 없으면 첫 메일 번호)가 열쇠다(업무 파일은 일을 그 일을 연 메일로 잇는다).
    메일 번호가 없거나 결재 문서 링크가 든 줄이면 빈 글. 앞의 줄이 이미 그 열쇠로 단추를 달았어도 빈 글이다 — 창은 표시를 열쇠마다 하나
    두어, 두 벌을 달면 한쪽을 누를 때 다른 쪽도 함께 눌린다(같은 일을 카드와 다른 절에 함께 올린 보고). 여쭐 것의 줄(`TICK_ASK`)은
    단추 대신 물음을 고르는 칸이다(`ask_pick`).
    할 일의 줄에는 「끝났음 · 내일 다시 · 이런 건 빼기」 셋이 서고, `tick` 이 `TICK_DONE` 이면 「끝났다고 하신 것」의 줄이라 「끝났음」 하나가
    눌린 채 선다(`data-done`) — 풀면 끝나지 않았다고 되돌리신 것이다. 처음엔 숨어 있다 — 창의 스크립트가 표시를 거둘 수 있는 창에서만 꺼낸다.
    스크립트가 막혀도 누를 수 없는 단추는 안 선다."""
    if tick == TICK_ASK:
        return ask_pick(it)
    unid = item_key(it)
    if unid is None or unid in ink.keyed or approvals_in(" ".join([it.text, *it.subs])):
        return ""                                   # 결재 줄에는 안 단다 — 결재하시면 결재함에서 저절로 빠진다
    ink.keyed.add(unid)
    ink.boxes += 1
    title = item_title(it)
    base = ' data-done="1"' if tick == TICK_DONE else ""
    marks = MARKS[:1] if tick == TICK_DONE else MARKS
    buttons = "".join(f'<button type="button" class="mark" data-mark="{k}" aria-pressed="{"true" if base else "false"}" '
                      f'title="{html.escape(hint, quote=True)}">{word}</button>' for k, word, hint in marks)
    return (f'<div class="marks" role="group" aria-label="이 일을" hidden data-unid="{unid}"{base} data-title="{html.escape(title, quote=True)}">'
            f'{buttons}<span class="mark-note" aria-live="polite"></span></div>')


def ask_pick(it: Item) -> str:
    """여쭐 것의 물음 하나를 고르는 칸 — 처음엔 골라 둔 채 숨고, 창의 스크립트가 부탁 칸이 선 창에서만 꺼낸다. 물음 글(꼴 표시를 걷은 그
    줄)을 들어 「답하기」가 대화에 채운다."""
    words = plain(it.text).strip()
    return (f'<label class="ask-pick" hidden><input type="checkbox" checked data-q="{html.escape(words, quote=True)}">'
            '<span>답할 것</span></label>')


def answer_bar(ink: Ink) -> str:
    """여쭐 것의 절 끝 — 「답하기」 하나와 한 줄 설명(여는 앱마다). 부탁 칸이 서는 창(부탁을 여는 앱이 있다)에서만, 처음엔 숨는다."""
    if not ink.ready:
        return ""
    return (f'<div class="answer-bar" hidden><button type="button" class="btn answer-go">{ANSWER_GO}</button>'
            f'<p class="answer-note" aria-live="polite"{hints_by_app("hint", ANSWER_HINTS, ink.openers)}>{html.escape(ANSWER_HINTS[ink.ready])}</p></div>')


def note_waits(it: Item, ink: Ink, facts: list[tuple[str, str]]) -> tuple[str, set[int]]:
    """사람을 댄 칸이 있으면 그 줄의 닻 이름을 주고 사람별 무리에 넣는다 — (닻 · 없으면 빈 글, 꼴이 틀린 칸의 자리). 꼴이 틀린 칸은 사람별에
    안 들고 끝 줄 앞에서 경고한다(`Ink.bad_people`)."""
    found, bad = [], set()
    for n, (label, value) in enumerate(facts):
        if label not in (WAIT_ME, WAIT_THEM):
            continue
        people = people_in(value)
        if people is None:
            bad.add(n)
            ink.bad_people.append(f"{label}: {value}")
            continue
        found += [(label, p) for p in people]
    if not found:
        return "", bad
    anchor = f"w{len({w[3] for w in ink.waits}) + 1}"
    over = next(iter(OVER.findall(" ".join([it.text, *it.subs]))), "").strip()
    ink.waits += [(label, p.address, p.name, anchor, item_title(it), over) for label, p in found]
    return anchor, bad


def fact_value(ink: Ink, value: str, bad: bool) -> str:
    """칸의 값 — 사람을 대는 칸의 꼴이 틀렸으면 쓴 글 그대로 뒤에 그렇다는 말을 단다(맡길 일의 틀린 줄과 같은 꼴)."""
    return ink.inline(value) + (f'<span class="todo-cons no">{html.escape(PEOPLE_BAD)}</span>' if bad else "")


def seat_entry(it: Item, tasks: list[Task], anchor: str, ink: Ink) -> str:
    """시간표에 설 줄을 `ink` 에 적고 그 카드의 닻을 준다 — 카드에 닻이 없으면 새로 짓는다."""
    anchor = anchor or f"d{len(ink.entries) + 1}"
    ink.entries.append(BD.Entry(it, ink.slots[id(it)], anchor))
    talk = RD.talk_of(tasks)
    if talk is not None and ink.slots[id(it)].kind == BD.WORK:
        ink.talks[anchor] = talk
    return anchor


def render_item(it: Item, ink: Ink, tick: str = TICK_NONE) -> tuple[str, str]:
    """줄 하나 — (무리, HTML). 무리는 card(점이 딸린 줄 · 맡길 일이 든 줄) · row. `tick` 이 있으면 메일 번호가 든 줄에 「끝났음」 상자를 단다.
    줄의 가름은 미리 가른 것(`Ink.rows`)을 쓴다 — 맡길 일의 번호가 창 곁의 손이 같은 글에서 내는 번호와 같다."""
    tasks, points, facts, no_time = ink.rows.get(id(it)) or ([], *take_card(it)[1:])
    box = tick_box(it, ink, tick) if tick else ""
    anchor, bad = note_waits(it, ink, facts) if tick == TICK_TODO else ("", set())
    if tasks and not anchor:
        anchor = f"c-{tasks[0].id}"
    if id(it) in ink.slots:
        anchor = seat_entry(it, tasks, anchor, ink)
    at = f' id="{anchor}"' if anchor else ""
    if card_shaped(points, tasks, no_time):
        head, rest = card_head(it.text)
        parts = [f'<div class="task-top"><h3>{ink.inline(head)}</h3>{box}</div>' if box else f"<h3>{ink.inline(head)}</h3>"]
        if rest:
            parts.append(f'<p class="when">{ink.inline(rest)}</p>')
        ink.letter_gaps += letter_gaps(it, tasks)
        parts += [letter_sheet(t, ink) for t in tasks if t.letter is not None]
        if points:
            parts.append('<ul class="points">' + "".join(f"<li>{ink.inline(p)}</li>" for p in points) + "</ul>")
        if facts:
            parts.append('<dl class="facts">' + "".join(f"<dt>{ink.inline(k)}</dt><dd>{fact_value(ink, v, n in bad)}</dd>"
                                                        for n, (k, v) in enumerate(facts)) + "</dl>")
        if tasks:
            parts.append(todo_block(tasks, ink, anchor, ink.top_id, ink.ready))
        if asks_time(tasks, no_time):
            parts.append(f'<p class="no-time">{html.escape(NO_TIME_SAID)}</p>')
        body = "".join(parts)
        appt = " appt" if tick == TICK_TODO and dated_card(tasks, no_time) else ""
        if it.num is None:
            return "card", f'<li class="task plain{appt}"{at}><div>{body}</div></li>'
        return "card", f'<li class="task{appt}"{at}><span class="task-num">{html.escape(it.num)}</span><div>{body}</div></li>'
    tail = "".join(f' <span class="src-inline">({ink.inline(k)}: {fact_value(ink, v, n in bad)})</span>' for n, (k, v) in enumerate(facts))
    body = ink.inline(it.text) + tail
    if box:
        body = f'<div class="row-top"><div>{body}</div>{box}</div>'
    if it.num is None:
        return "row", f"<li{at}>{body}</li>"
    return "row", f'<li{at}><span class="num">{html.escape(it.num)}</span><div>{body}</div></li>'


def render_list(items: list[Item], ink: Ink, tick: str = TICK_NONE) -> str:
    """잇단 줄 — 같은 무리(카드 · 줄)와 같은 표(번호 · 「-」)끼리 한 목록으로 묶는다."""
    out: list[str] = []
    group: tuple[str, bool] | None = None
    for it in items:
        kind, piece = render_item(it, ink, tick)
        key = (kind, it.num is not None)
        if key != group:
            if group is not None:
                out.append("</ol>" if group[1] else "</ul>")
            tag = "ol" if key[1] else "ul"
            cls = "tasks" if kind == "card" else ("rows numbered" if key[1] else "rows")
            out.append(f'<{tag} class="{cls}">')
            group = key
        out.append(piece)
    if group is not None:
        out.append("</ol>" if group[1] else "</ul>")
    return "".join(out)


def render_quote(lines: list[str], ink: Ink) -> str:
    """주의 상자 — 「- 」 줄은 목록, 그 밖은 문단(빈 「>」 줄이 문단을 가른다)."""
    out: list[str] = []
    para: list[str] = []
    bullets: list[str] = []

    def flush() -> None:
        if para:
            out.append(f"<p>{ink.inline(' '.join(para))}</p>")
            para.clear()
        if bullets:
            out.append("<ul>" + "".join(f"<li>{ink.inline(b)}</li>" for b in bullets) + "</ul>")
            bullets.clear()

    for line in lines:
        bullet = BULLET.match(line.strip())
        if bullet:
            if para:
                flush()
            bullets.append(bullet.group(1).strip())
        elif not line.strip():
            flush()
        else:
            if bullets:
                flush()
            para.append(line.strip())
    flush()
    return '<div class="caution" role="note">' + "".join(out) + "</div>"


def render_blocks(blocks: list[Block], ink: Ink, tick: str = TICK_TODO) -> str:
    """덩이를 차례대로 — 절 머리 바로 뒤 문단은 머리말로 세운다. `tick` 이 있으면 줄에 「끝났음」 상자를 단다."""
    out: list[str] = []
    prev = "head"                                  # 바로 앞 덩이 — head(절 머리) · sub(작은 절 머리) · 그 밖
    for b in blocks:
        if tick == TICK_ASK and b.kind in ("para", "sub") and names_section(" ".join(b.lines), NOTICE_HEAD):
            tick = TICK_NONE                       # 여쭐 것 안의 「알려 드립니다」 뒤는 물음이 아니라 알림이다
        if b.kind == "para" and prev == "sub":     # 작은 절의 머리말은 그 머리 안에 선다
            out[-1] = out[-1][:-len("</div>")] + f'<p>{ink.inline(" ".join(b.lines))}</p></div>'
        elif b.kind == "para":
            out.append(f'<p class="{"intro" if prev == "head" else "para"}">{ink.inline(" ".join(b.lines))}</p>')
        elif b.kind == "sub":
            out.append(f'<div class="sub-head"><h3>{ink.inline(b.lines[0])}</h3></div>')
        elif b.kind == "list":
            out.append(render_list(b.lines, ink, tick))
        elif b.kind == "quote":
            out.append(render_quote(b.lines, ink))
        prev = b.kind
    return "".join(out)


def section_tick(title: str | None) -> str:
    """절의 줄에 다는 상자 — 「끝났다고 하신 것」은 눌린 것이 바탕인 상자, 다른 기록의 절은 없음, 나머지는 할 일의 상자."""
    if names_section(title, DONE_SECTION):
        return TICK_DONE
    if is_asks(title):
        return TICK_ASK
    return TICK_NONE if names_section(title, RECORD_SECTIONS) or is_meetings(title) else TICK_TODO


def page_values() -> dict[str, object]:
    """창의 스크립트가 파이썬과 함께 쓰는 값 — `assets/report.js` 의 `$이름` 자리마다 하나(`page_script` 가 채운다). 저장 열쇠 · 시한 · 창이 적고
    파이썬이 읽는(또는 그 반대) 낱말 · 파이썬이 먼저 그린 단추와 말을 창이 다시 그릴 때의 글. 창에 손으로 옮긴 값은 없다.
    ⚠ 값은 창의 「"…"」 · 「/…/」 · 객체의 열쇠 자리에 걸러지지 않고 그대로 든다 — 큰따옴표 · 역슬래시 · 빗금이 들거나 열쇠로 쓰는 낱말이
    이름 꼴(영문 · 밑줄)이 아니면 스크립트가 통째로 안 돈다."""
    away_head, _, away_tail = AWAY_TO.partition("{address}")
    return dict(done_prefix=DONE_PREFIX, unid_hex=UNID_HEX, seoul_offset=SEOUL_OFFSET, via_edge=VIA_EDGE, times_key=TIMES_KEY,
                unquiet_prefix=UNQUIET_PREFIX, state_key=STATE_KEY, cal_prefix=CAL_PREFIX, hand_key=HAND_KEY, away_key=AWAY_KEY,
                ask_key=ASK_KEY, ecm_key=ECM_KEY, app_key=COPILOT_KEY, app_on=APP_ON, app_off=APP_OFF, app_copilot=APP_NAMES[CLI_COPILOT],
                app_claude=APP_NAMES[CLI_CLAUDE], app_cli=CLI_COPILOT, app_cli_claude=CLI_CLAUDE, run_prefix=RUN_PREFIX, pick_prefix=PICK_PREFIX, task_prefix=TASK_PREFIX, appr_prefix=APPR_PREFIX, mail_prefix=MAIL_PREFIX,
                mail_open_ms=(MAIL_OPEN_S + ASK_TAKE_S) * 1000,
                hand_stale_ms=HAND_STALE_S * 1000, ask_take_ms=ASK_TAKE_S * 1000, run_take_ms=RUN_TAKE_S * 1000,
                ask_open_ms=(ASK_OPEN_CEILING_S + ASK_TAKE_S) * 1000, appr_open_ms=(APPR_OPEN_S + ASK_TAKE_S) * 1000,
                mark_done=MARK_DONE, mark_later=MARK_LATER, mark_quiet=MARK_QUIET, mark_open=MARK_OPEN, mark_clear=MARK_CLEAR,
                put_added=R.ADDED, put_already=R.ALREADY, put_moved=R.MOVED, put_past=R.PAST, put_unsure=R.UNSURE, put_session=R.SESSION,
                card_doing=CARD_DOING, card_done=CARD_DONE, card_asked=CARD_ASKED, card_failed=CARD_FAILED, card_unsure=CARD_UNSURE,
                press_done=PRESS_DONE, press_session=PRESS_SESSION, press_stopped=PRESS_STOPPED, press_nohand=PRESS_NOHAND,
                press_noanswer=PRESS_NOANSWER, press_refused=PRESS_REFUSED, opened=OPENED, kind_teams=TEAMS.name, hhmm=HHMM.pattern,
                mark_done_said=MARK_DONE_SAID, mark_later_said=MARK_LATER_SAID, talk_go=TALK_GO, unquiet_go=UNQUIET_GO,
                time_drop=TIME_DROP, times_off=TIMES_OFF, away_off=AWAY_OFF, away_to_head=away_head, away_to_tail=away_tail, ecm_on=ECM_ON, ecm_off=ECM_OFF,
                switch_on=SWITCH_ON, switch_off=SWITCH_OFF, times_none_val=TIMES_NONE_VAL, asof_tail=ASOF_TAIL, unread_tail=UNREAD_TAIL,
                mail_hole=MAIL_HOLE, day_key=DAY_KEY, day_empty=RD.EMPTY, day_over=RD.OVER_TAIL, day_now=RD.NOW_WORD, day_later=RD.LATER_WORD)


def page_script() -> tuple[str, str]:
    """창에 싣는 스크립트와 그것만 여는 CSP 칸(`'sha256-…'`). 해시는 실을 글 그대로에서 낸다 — 손으로 옮긴 해시는 없다."""
    code = string.Template(SCRIPT.read_text(encoding="utf-8")).substitute(page_values())
    digest = base64.b64encode(hashlib.sha256(code.encode("utf-8")).digest()).decode("ascii")
    return code, f"'sha256-{digest}'"


def people_panel(ink: Ink) -> str:
    """사람별 — 같은 줄들을 사람으로 한 번 더 세운다: 나를 기다리는 분(`WAIT_ME`) · 내가 답을 기다리는 분(`WAIT_THEM`). 사람마다 그 일들로
    가는 닻 링크다. 사람이 선 쪽만 세운다(한쪽뿐이면 한 칸이 폭을 다 쓴다). 사람을 댄 줄이 없으면 빈 글 — 새로 읽는 것도 더하는 글도 없다."""
    if not ink.waits:
        return ""
    cols = []
    for label, head in ((WAIT_ME, "나를 기다리는 분"), (WAIT_THEM, "내가 기다리는 분")):
        people: dict[str, list[tuple[str, str, str]]] = {}     # 주소 → 그분의 일들 — 한 분은 한 줄이다
        names: dict[str, str] = {}                            # 주소 → 처음 적힌 이름
        for kind, address, name, anchor, title, over in ink.waits:
            if kind == label and (anchor, title, over) not in people.setdefault(address, []):
                names.setdefault(address, name)
                people[address].append((anchor, title, over))
        rows = "".join(f'<li><span class="who" title="{html.escape(address, quote=True)}">{html.escape(names[address])}</span>'
                       f'<span class="cnt">{len(items)}</span><span class="what">'
                       + " · ".join(f'<span class="item" data-anchor="{a}"><a href="#{a}">{html.escape(t)}</a>'
                                    + (f' <span class="pill over">{html.escape(o)}</span>' if o else "") + "</span>" for a, t, o in items)
                       + "</span></li>" for address, items in people.items())
        if rows:
            cols.append(f'<div class="pcol"><h3>{head}</h3><ul>{rows}</ul></div>')
    one = " one" if len(cols) == 1 else ""
    return f'<div class="people{one}" id="people" role="region" aria-label="사람별">' + "".join(cols) + "</div>"


UNREAD_TAIL = "을(를) 지금 읽지 못했습니다 — 아래가 비어 보여도 비어 있는 것이 아닙니다. 잠시 뒤 창을 다시 여시면 보입니다."   # 창의 스크립트도 이 글을 받는다


def unread_note(names: list[str]) -> str:
    """못 읽은 파일이 있을 때 「보고 맞추기」 메뉴 끝에 서는 한 줄 — 비어 보이는 칸이 비어 있는 것이 아니라고 말한다. 없으면 빈 글."""
    return " · ".join(names) + UNREAD_TAIL if names else ""


def now_words(iso: str) -> str:
    """「M/D HH:MM」 — 창이 보이는 모습이 언제 것인가."""
    at = T.parse(iso)
    return T.moment_words(at) if at else "이 보고를 지을 때"


AWAY_TO = "받는 분 — 본인({address}) · 바꿀 수 없습니다"   # 켰을 때 — 켤 때 주소록에서 받은 본인 주소
AWAY_OFF = "지금 꺼져 있습니다 — 받는 분은 본인뿐입니다(켜시면 주소록에서 본인 주소를 받습니다)"
AWAY_NOTE = ("켜 두시면 사람 없이 지은 보고를 본인 메일로도 한 통씩 보내 드립니다 — 휴대폰 메일로 보실 수 있습니다. 대화에서 청하신 보고는 안 "
             "보냅니다. 메일에서는 누를 수 없어, 맡길 일 · 끝났음은 이 창에서 하십니다.")
ECM_ON = "켜져 있습니다 — 아침 보고가 중요한 일의 문서함 첨부를 열어 그 카드에 요지를 답니다"
ECM_OFF = "꺼져 있습니다 — 아침 보고는 문서함 첨부를 열지 않고 카드에 「대화에서 여실 것」으로 답니다"
ECM_NOTE = ("켜 두시면 아침에 저절로 띄우는 보고가 「하실 것」 같은 일의 문서함 첨부까지 열어 그 카드에 요지를 "
            "담아, 첨부를 열어 보지 않아도 무엇을 정하고 답할지 보고에서 바로 보입니다. 여는 동안 문서 창이 잠깐 떴다 닫히고, 기밀 · 핵심기술 "
            "문서는 열지 않습니다. 대화로 부르신 보고는 이 스위치와 상관없이 엽니다.")
APP_ON = "지금 Copilot 으로 합니다 — 켜고 끄시면 다음 보고 · 다음 누름부터 바뀝니다"
APP_OFF = "지금 Claude 로 합니다 — 켜고 끄시면 다음 보고 · 다음 누름부터 바뀝니다"
APP_NOTE = ("아침 보고 · 바로 맡길 일 · 비서에게 부탁하기를 어느 앱으로 할지 고릅니다. 켜시면 Copilot 의 한도를, 끄시면 Claude 의 한도를 씁니다. "
            "한쪽 한도가 차거나 로그인이 풀려 보고가 안 설 때 바꾸세요 — 비서가 스스로 바꾸지는 않습니다.")
SWITCH_ON, SWITCH_OFF = "켜짐", "꺼짐"          # 메뉴 머리의 지금 값 — 창의 스크립트도 이 낱말로 고쳐 쓴다
TIMES_NONE_VAL = "안 걸림"
ASOF_TAIL = " 기준입니다 — 그 뒤 대화에서 바꾸신 것은 메일 비서의 Edge 로 연 창에 바로 보입니다"   # 메뉴 끝 한 줄의 꼬리 — 창의 스크립트도 이 글을 받는다
TIMES_NONE = "사람 없는 보고가 걸려 있을 때 고르십니다 — 대화에서 「보고 시각 걸어 줘」 하시면 겁니다"


def away_to(away: dict) -> str:
    """받는 분의 한 줄 — 켰으면 켤 때 주소록에서 받은 본인 주소. 창에는 고칠 칸이 없다."""
    if away.get("on") and away.get("address"):
        return AWAY_TO.format(address=away["address"])
    return AWAY_OFF


def switch_part(name: str, key: str, on: bool, label: str, now_line: str, note: str, ready: bool) -> str:
    """메뉴의 스위치 칸 하나 — 메뉴 줄에 이름 · 지금 값 · 켜고 끄는 스위치가 서서 펴지 않고 바로 고른다. 펴면 켜 두면 무엇을 하나(설명)와 지금
    모습 한 줄. 스위치는 처음엔 숨고 창의 스크립트가 거둘 수 있는 창에서만 꺼낸다 — 아닌 창은 지금 켜졌나만 보인다. 보고가 안 걸렸으면(`ready`
    가 거짓) 스위치 대신 그렇다는 한 줄이 판에 선다 — 두 값은 시각표 파일의 칸이다."""
    aria = "true" if on else "false"
    switch = (f'<button type="button" class="switch mini" id="{key}-switch" role="switch" aria-checked="{aria}" aria-label="{html.escape(label, quote=True)}" '
              'hidden><span class="knob"></span></button>' if ready else "")
    now = f'<p class="note now" id="{key}-to">{html.escape(now_line)}</p>' if ready else f'<p class="note now">{html.escape(TIMES_NONE)}</p>'
    return menu_item(key, name, SWITCH_ON if on else SWITCH_OFF,
                     f'<p class="note what">{html.escape(note)}</p>{now}<p class="note said" id="{key}-said" aria-live="polite"></p>', switch)


def menu_item(key: str, name: str, value: str, panel: str, control: str = "") -> str:
    """메뉴의 칸 하나 — 펴는 머리(이름 · 지금 값 · 바로 고르는 칸 `control`)와 그 아래 판. 지금 값은 창의 스크립트가 고르신 대로 고쳐
    쓴다(`menu-val`)."""
    return (f'<details class="menu-item" id="menu-{key}"><summary><span class="menu-name">{name}</span>'
            f'<span class="menu-val" id="{key}-val">{html.escape(value)}</span>{control}</summary><div class="menu-panel">{panel}</div></details>')


def times_part(times: list[str] | None) -> str:
    """메뉴의 「보고 시각」 칸 — 걸린 시각 칩(빼기) · 더할 시각 · 「이대로 바꾸기」와 한 줄 설명. 고르는 칸은 처음엔 숨는다. 안 걸렸으면 그렇다는 한 줄."""
    if times is None:
        return menu_item("times", "보고 시각", TIMES_NONE_VAL, f'<p class="pref-none" id="times-none">{TIMES_OFF}.</p>')
    chips = "".join(f'<span class="chip">{t}<button type="button" class="chip-x" hidden '
                    f'aria-label="{t} {TIME_DROP}">{TIME_DROP}</button></span>' for t in times)
    return menu_item("times", "보고 시각", " · ".join(times),
                     f'<div class="chips" id="times" data-times="{" ".join(times)}">{chips}'
                     '<span class="add-time" hidden><input type="time" id="time-new" aria-label="더할 시각"><button type="button" class="btn ghost" '
                     'id="time-add">더하기</button></span><button type="button" class="btn" id="times-save" hidden>이대로 바꾸기</button></div>'
                     f'<p class="note">시각마다 다음 시각까지 사내 로그인을 기다려 한 번 띄웁니다.{TIMES_LOGIN}</p>'
                     '<p class="note said" id="times-said" aria-live="polite"></p>')


def menu_panel(state: dict, ink: Ink) -> str:
    """왼쪽 목록의 「보고 맞추기」 메뉴 — 보고 시각 · 이메일 보고 · 문서함 읽기, 두 앱을 다 쓸 수 있는 PC(`app_pick`)면 Copilot 으로 하기(보고가 안
    걸렸어도 고른다). 지금 모습(`data-state`)과 메일 링크의 틀을 함께 든다(창의
    스크립트가 읽는다). 거둘 수 없는 창에는 고를 수 없다는 한 줄이 선다 — 창의 스크립트가 거둘 수 있는 창에서 숨긴다."""
    times = state["times"] or None
    ready = times is not None
    href = html.escape(MAIL_URL.format(mailbox=ink.mailbox, unid=MAIL_HOLE), quote=True) if ink.mailbox else ""
    asof = f"{now_words(state['at'])}{ASOF_TAIL}"
    ecm, app = state["ecm"], state["app"]
    return (f'<nav class="menu" id="prefs" aria-label="보고 맞추기" data-state="{html.escape(json.dumps(state, ensure_ascii=False), quote=True)}" '
            f'{MAIL_HREF_ATTR}="{href}"><p class="menu-title">{MENU_TITLE}</p>'
            + times_part(times)
            + switch_part("이메일 보고", "away", bool(state["away"]["on"]), "메일로도 받기", away_to(state["away"]), AWAY_NOTE, ready)
            + switch_part("문서함 읽기", "ecm", bool(ecm["on"]), "문서함 첨부 읽기", ECM_ON if ecm["on"] else ECM_OFF, ECM_NOTE, ready)
            + (switch_part("Copilot 으로 하기", "copilot", bool(app["on"]), "Copilot 으로 하기", APP_ON if app["on"] else APP_OFF, APP_NOTE, True)
               if state.get("app_pick") else "")
            + f'<p class="menu-note" id="prefs-asof">{html.escape(asof)}</p>'
            + f'<p class="menu-note no" id="prefs-unread"{"" if state["unread"] else " hidden"}>{html.escape(unread_note(state["unread"]))}</p>'
            + '<p class="menu-note tick-off" id="prefs-off">이 창에서는 고르실 수 없습니다 — 대화에서 말씀해 주세요.</p></nav>')


def hints_by_app(name: str, words: dict[str, str], openers: dict[str, str], **blanks: str) -> str:
    """창에서 앱을 고르는 PC 의 설명 속성 — 고르신 갈래마다 `data-<이름>-<갈래>`. 창의 스크립트가 지금 고르심의 것을 보인다. 고를 것이 없으면 ""."""
    return attr(**{f"{name}_{kind}": words[app].format(**blanks) for kind, app in openers.items() if app})


def ask_panel(ready: str, openers: dict[str, str], top: Task | None = None) -> str:
    """창 머리의 「비서에게 부탁하기」 — 칸 · 단추 · 한 줄 설명(여는 앱 `ready` 마다). 칸은 처음엔 숨고 그렇다는 한 줄이 선다 — 창의 스크립트가
    거둘 수 있는 창에서만 칸을 꺼내고 그 줄을 숨긴다. 부탁을 여는 앱이 없으면(`ready` 가 빈 글) 칸 대신 그렇다는 한 줄만 선다.
    `top`(추천이 붙은 「대화로 할 일」)이 있으면 그 줄이 칸에 흐린 글로 서고 「추천」 표가 붙는다 — 치시면 사라지고, 그대로 누르시면 그 일의
    말(카드의 근거까지)로 연다. 치신 말은 지금처럼 그 말 그대로 연다."""
    if not ready:
        return f'<p class="ask-off">{html.escape(ASK_NO_VSCODE)}</p>'
    plain_ph, ask_hint = "예) 이번 주 일정 정리해 줘", ASK_HINTS[ready]
    if top is None:
        ph, cls, tag, hint, data = plain_ph, "", "", ask_hint, hints_by_app("hint", ASK_HINTS, openers)
    else:
        ph, cls, hint = top.line, ' class="suggest"', ASK_SUGGEST_HINTS[ready].format(title=top.card)
        tag = f'<span class="ask-tag" id="ask-tag">{TOP_MARK}</span>'
        data = attr(top=top.id, top_words=top.words(), top_line=top.line, plain=plain_ph, top_hint=hint, hint=ask_hint)
        data += hints_by_app("hint", ASK_HINTS, openers) + hints_by_app("top_hint", ASK_SUGGEST_HINTS, openers, title=top.card)
    return ('<div class="ask" id="ask" role="region" aria-labelledby="ask-label" hidden>'
            f'<label class="ask-label" id="ask-label" for="ask-in">{ASK_LABEL}{tag}</label>'
            f'<div class="ask-row"><textarea id="ask-in" rows="1" maxlength="{ASK_MAX}"{cls} placeholder="{html.escape(ph, quote=True)}"{data}></textarea>'
            f'<button type="button" class="btn" id="ask-go">{TALK_GO}</button></div>'
            f'<p class="ask-hint" id="ask-hint">{html.escape(hint)}</p>'
            '<p class="ask-said" id="ask-said" aria-live="polite"></p></div>'
            f'<p class="tick-off" id="ask-off">{html.escape(ASK_OFF)}</p>')


def day_board(ink: Ink) -> str:
    """시간표의 비서 칸에 서는 「바로 맡길 일」 — 일마다 한 줄(무엇을 · 무엇이 되나 · 카드로 가는 닻)은 늘 서고, 고르는 칸과 누름 하나는 창의
    스크립트가 누름을 남길 수 있는 창에서만 꺼낸다."""
    if not ink.tasks:
        return ""
    rows = "".join(f'<li class="brow job"{attr(t=t.id)}><span class="b-tick"></span><div class="bline"><a class="t" href="#{anchor}">{html.escape(t.card)} — {html.escape(t.label)}</a>'
                   f'<span class="s">{html.escape(t.line)}</span></div><span class="b-st"></span></li>' for t, anchor in ink.tasks)
    return (f'<div class="board" id="board" role="region" aria-label="{BOARD_TITLE}"><ul class="brows">{rows}</ul>'
            '<div class="bar" hidden><span class="st bar-st" hidden></span>'
            '<button type="button" class="btn board-go"></button></div><p class="board-said" aria-live="polite" hidden></p></div>')


def kept_panel(prefs: P.Prefs, ink: Ink) -> str:
    """옆 판의 「빼고 미룬 것」 — 보고에서 빼는 것(「다시 넣기」) · 내일 다시 볼 것. 고르는 단추는 처음엔 숨고 창의 스크립트가 표시를 거둘 수 있는
    창에서만 꺼낸다. 보고 시각 · 스위치는 왼쪽 목록의 메뉴가 든다(`menu_panel`)."""
    quiet = "".join(f'<li data-key="{P.key(line)}"><span>{ink.inline(line[2:])}</span><button type="button" class="undo" '
                    f'data-key="{P.key(line)}" hidden>{UNQUIET_GO}</button><span class="undo-note" aria-live="polite"></span></li>'
                    for line in prefs.quiet)
    later = "".join(f'<li data-key="{P.key(line)}"><span>{ink.inline(line[2:])}</span></li>' for line in prefs.later)
    return ('<aside class="prefs" id="kept" aria-labelledby="h-kept"><h2 id="h-kept">' + KEPT_TITLE + '</h2>'
            f'<details class="fold"><summary><h3>보고에서 빼는 것</h3></summary><ul class="pref-list" id="quiet-list">{quiet}</ul>'
            + f'<p class="pref-none" id="quiet-none"{" hidden" if quiet else ""}>없습니다</p></details>'
            + f'<h3 id="later-head"{"" if later else " hidden"}>내일 다시 볼 것</h3><ul class="pref-list" id="later-list">{later}</ul></aside>')


def build(rep: Report, ink: Ink, now: dt.datetime, state: dict, prefs: P.Prefs, ready: str) -> tuple[str, int, int]:
    """틀에 채운 HTML · 절 수 · 줄 수 — 머리 · 시간표 · 시간표에 안 드는 머리 덩이 · 부탁 칸 · 사람별 · 절 · 빼고 미룬 것. 절은 다 HTML 에 서고, 창의
    스크립트가 접어 왼쪽 목록이나 시간표의 이름을 누를 때 옆 판으로 연다 — 스크립트가 없는 자리(메일 한 장)에서는 시간표 아래로 이어 읽는다.
    `state` 는 창이 보이는 지금 모습(`state.state_of` — 메뉴가 보인다), `prefs` 는 보고 맞춤, `ready` 는 부탁을 여는 앱(`asks.opener` — 없으면 빈 글)
    — 그리기는 사용자 폴더 · 이 PC 를 읽지 않는다."""
    ink.ready, ink.openers = ready, state.get("app_pick") or {}
    ink.rows = {id(it): rest for it, *rest in report_rows(rep)}   # 창 곁의 손이 같은 글에서 내는 일 번호와 같게 — 한 고리
    top = pick_top(ink)
    day = day_wanted(rep, ink, now)
    hero, more, head_lines = day_head(rep, ink, now)
    sections, body_lines = section_parts(rep, ink)
    people = people_panel(ink)
    plan = BD.plan(day, ink.entries, now)
    timetable = RD.day_part(plan, now.date() == day.date, ink.talks, ink.tasks, day_board(ink), lambda text: ink.inline(text, links=False))
    panels = [p for p in (more, ask_panel(ink.ready, ink.openers, top), people) if p]
    body = [timetable, *panels, *sections, kept_panel(prefs, ink)]
    return (filled(rep.title or "", ink, day_list(rep, ink, people, plan.stood()), menu_panel(state, ink), hero + tick_off(ink), body), len(sections),
            head_lines + body_lines)


def day_wanted(rep: Report, ink: Ink, now: dt.datetime) -> BD.Day:
    """시간표의 날 — 제목 밑의 「시간표:」 줄을 떼어 읽고(`rep` 를 고친다) 줄마다의 칸을 `ink.slots` 에 모은다. 날을 못 읽었으면 비는 시간을 지어내지
    않게 일정을 못 읽은 날로 세운다."""
    day, bad = BD.take_day(rep)
    ink.no_day = day is None and not bad
    ink.bad_slots += [bad] if bad else []
    for it, *_ in report_rows(rep):
        slot, wrong = BD.slot_of(it)
        ink.bad_slots += [wrong] if wrong else []
        if slot is not None:
            ink.slots[id(it)] = slot
    return day or BD.Day(now.date(), unread=DAY_MISSING)


def day_head(rep: Report, ink: Ink, now: dt.datetime) -> tuple[list[str], str, int]:
    """시간표 곁의 머리 — (보고 이름 · 큰 한마디 · 덧말 · 지은 때 · 알림, 시간표 아래에 설 나머지 덩이, 그 줄 수). 큰 한마디는 첫 문단 맨 앞의
    `**…**` 이고 없으면 보고 이름이 그 자리에 선다. 뒤의 문단은 알림이다."""
    blocks = list(rep.sections[0].blocks)
    first = " ".join(blocks.pop(0).lines) if blocks and blocks[0].kind == "para" else ""
    big, lede = card_head(first)
    if not lede and big == first:                   # 굵은 첫머리가 없다 — `card_head` 는 줄 전체를 머리로 준다
        big, lede = rep.title or "", first
    hero = [f'<p class="day-title">{ink.inline(rep.title or "")}</p>'] if big != rep.title else []
    hero.append(f"<h1>{ink.inline(big)}</h1>")
    hero += [f'<p class="lede">{ink.inline(lede)}</p>'] if lede else []
    hero += [f'<p class="day-note">{ink.inline(" ".join(b.lines))}</p>' for b in blocks if b.kind == "para"]
    hero.append(dateline(now))
    rest = [b for b in blocks if b.kind != "para"]
    more = render_blocks(rest, ink)
    return hero, f'<div class="day-more">{more}</div>' if more else "", sum(len(b.lines) for b in rest if b.kind == "list")


def day_list(rep: Report, ink: Ink, people: str, stood: set[int]) -> list[str]:
    """시간표 창의 왼쪽 목록 — 절마다 시간표에 안 선 줄(`stood` 에 없는 것)의 수. 줄이 다 시간표에 선 절은 뺀다(그 카드는 시간표에서 연다)
    — 줄 밖의 글(문단 · 주의 상자)이 있으면 그 글을 여는 길로 수 없이 남는다. 기록의 절은 세지 않는다."""
    out = []
    for n, sec in enumerate(rep.sections[1:], 1):
        if is_empty_done(sec):
            continue
        items = [it for b in sec.blocks if b.kind == "list" for it in b.lines]
        left = sum(id(it) not in stood for it in items)
        if items and not left and not any(b.kind in ("para", "quote") for b in sec.blocks):
            continue
        count = f"<strong>{left}</strong>" if left and not names_section(sec.title, RECORD_SECTIONS) else ""
        out.append(f'<li><a href="#s{n}">{ink.inline(sec.title or "", links=False)}{count}</a></li>')
    names = ([("people", "사람별")] if people else []) + ([("ask", ASK_LABEL)] if ink.ready else []) + [("prefs", MENU_TITLE), ("kept", KEPT_TITLE)]
    return out + [f'<li><a href="#{key}">{name}</a></li>' for key, name in names]


def pick_top(ink: Ink) -> Task | None:
    """미리 가른 줄(`Ink.rows`)에서 창 머리에 올릴 추천을 고른다 — `ink` 에 적고 그 추천을 낸다. 추천은 보고 하나에 하나 — 둘 넘게 적혔으면
    아무것도 안 올리고(끝 줄 앞에서 경고한다) None."""
    tops = [t for tasks, *_ in ink.rows.values() for t in tasks if t.row.via == VIA_TALK and t.top]
    top = tops[0] if len(tops) == 1 else None
    ink.top_id, ink.tops = (top.id if top else None), len(tops)
    return top


def dateline(now: dt.datetime) -> str:
    """지은 때 한 줄 — `data-made` 는 창의 스크립트가 이보다 먼저 거둔 표시를 이 창에서 안 쓰는 기준이다."""
    return f'<p class="dateline" data-made="{T.stamp(now.astimezone())}">{DATELINE.format(now, WEEKDAYS[now.weekday()], now)}</p>'


def section_parts(rep: Report, ink: Ink) -> tuple[list[str], int]:
    """절마다의 HTML(빈 「끝났다고 하신 것」은 안 세운다) · 줄 수."""
    sections, lines = [], 0
    for n, sec in enumerate(rep.sections[1:], 1):
        if is_empty_done(sec):
            continue
        sid = f"s{n}"
        body = render_blocks(sec.blocks, ink, section_tick(sec.title))
        if is_asks(sec.title) and 'class="ask-pick"' in body:
            body += answer_bar(ink)
        lines += sum(len(b.lines) for b in sec.blocks if b.kind == "list")
        head = f'<h2 id="h-{sid}">{ink.inline(sec.title or "")}</h2>'
        if names_section(sec.title, DONE_SECTION):   # 보고마다 이어 붙어 쌓이는 기록이라 접어 둔다 — 펴면 줄과 단추가 그대로 선다
            head, body = f'<details class="fold"><summary>{head}</summary>', f"{body}</details>"
        sections.append(f'<section id="{sid}" aria-labelledby="h-{sid}">{head}{body}</section>')
    return sections, lines


def tick_off(ink: Ink) -> list[str]:
    """거둘 수 없는 창의 한 줄 — 단추나 맡길 일이 서는 창에만."""
    return [f'<p class="tick-off" id="tick-off" hidden>{html.escape(TICK_ASK_OFF if ink.ready else TICK_OFF)}</p>'] if ink.boxes or ink.tasks else []


def filled(title: str, ink: Ink, toc: list[str], menu: str, hero: list[str], sections: list[str]) -> str:
    """틀(`assets/report.html`)에 창의 이름 · 왼쪽 목록 · 그 아래 메뉴 · 머리 · 절 · 스크립트와 그 CSP 해시를 채운 HTML."""
    template = string.Template(TEMPLATE.read_text(encoding="utf-8"))
    code, script_hash = page_script()
    return template.substitute(
        page_title=html.escape(plain(title), quote=True),
        toc="\n".join(toc),
        menu=menu,
        hero="\n".join(hero),
        sections="\n".join(sections),
        script=code,
        script_hash=script_hash,
    )
