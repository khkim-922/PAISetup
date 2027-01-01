"""편집 화면을 다루는 손(`draft_send.js`)을 부른다 — 한 판을 몇 초 기다리나, 그 손이 멈춘 까닭을 어떤 종료 값과 다음 걸음으로 옮기나, 사람의 평소 Edge 에 같은 임시메일이 열려 있으면 막기. 그 손의 글에서 읽는 사실(출발 · 종료 값 · 표지)도 여기 한 자리다."""

from __future__ import annotations

import os
import pathlib
import re

import ep_command as EP_COMMAND
import ep_session as EP_SESSION
from ep_command import EXIT_SESSION, EXIT_STALE
from mail_stop import EXIT_CONFIG, EXIT_FAIL, Stop

HERE = pathlib.Path(__file__).resolve().parent
DRAFT_HAND = "draft_send.js"   # 임시메일을 웹메일 화면 그대로 보내는 손 — 이 파일 곁
DRAFT_HAND_SECONDS = 600       # 웹메일 편집 화면에서 저장 · 보내기 한 판을 기다리는 시한(초) — 손 안의 최악(화면이 서기를 기다리는 판 · 보내기 답 · 창 닫기)보다 길어야 손이 제 창을 닫는다
# 그 손의 글 — 그 손이 든 사실(편집 화면 출발 · 넣은 글 표지)은 이 글의 줄에서 읽는다. 옮겨 적으면 한쪽만 바뀐 날 어긋난다
DRAFT_HAND_SOURCE = (HERE / DRAFT_HAND).read_text(encoding="utf-8")
# 웹메일 편집 화면에서 짓는 출발 — 화면 손이 여는 출발(그 손의 STARTS 표의 열쇠)을 그 손의 글에서 읽는다. 출발 표(draft_tables)가 제 차례로 세운다. 화면 손에
# 없는 출발은 쓰기 화면의 요청(inbox.save_draft)으로 짓는데, 그 길에는 원래 메일이 없어 unid 를 받는 출발은 못 선다(draft_args)
STARTS_IN_HAND = re.compile(r"^const STARTS = \{\n(.*?)^\};", re.MULTILINE | re.DOTALL)
START_KEY_IN_HAND = re.compile(r"^  (\w+):", re.MULTILINE)
SCREEN_HAND_STARTS = frozenset(START_KEY_IN_HAND.findall(STARTS_IN_HAND.search(DRAFT_HAND_SOURCE).group(1)))
# 넣은 글을 감싼 div 의 id 머리 — 임시메일 고치기에서 화면 손(draft_send.js)이 이 자리만 갈아 끼운다. 그 손이 든 줄에서 읽는다 —
# 옮겨 적으면 한쪽만 바뀐 날 새 메일의 글을 못 고친다
TEXT_MARK_IN_HAND = re.compile(r"^const TEXT_MARK\s*=\s*'([^']+)'", re.MULTILINE)
TEXT_MARK = TEXT_MARK_IN_HAND.search(DRAFT_HAND_SOURCE).group(1)
# 보내는 손(draft_send.js)의 종료 값 — 그 손이 든 줄(``const EXIT``)에서 이름 → 값으로 읽는다(옮겨 적으면 한쪽만 바뀐 날 말없이 어긋난다)
EXIT_IN_HAND = re.compile(r"^const EXIT = \{([^}]*)\};", re.MULTILINE)
HAND_EXIT = {k: int(v) for k, v in re.findall(r"(\w+):\s*(\d+)", EXIT_IN_HAND.search(DRAFT_HAND_SOURCE).group(1))}
# 그 값 → 이 명령의 종료 값 — 못 찾음 · Edge 없음 · 판이 바뀜. 표에 없는 값(도구 · 다른 물음)은 오류(1)다
HAND_EXITS = {HAND_EXIT["MISSING"]: EXIT_CONFIG, HAND_EXIT["NO_EDGE"]: EXIT_SESSION, HAND_EXIT["STALE"]: EXIT_STALE}
# 보내는 손(웹메일 편집 화면)이 멈춘 뒤의 걸음 — 이 명령의 종료 값마다(``hand_next``). 화면에서 멈춘 일은 손을 다시 불러도 같은 자리에서
# 멈춘다. 끊긴 세션의 걸음은 여기 없다 — 바탕이 그 로그온의 평소 로그인 기록으로 그때 짓는다
HAND_NEXT = {
    EXIT_CONFIG: "다음: 그 메일이 지금 어디 있나를 search · list 로 다시 보고 그 줄 끝의 번호로 다시 부른다",
    EXIT_STALE: "다음: preview-send <unid> 로 지금 판을 다시 보이고 확인받는다",
    EXIT_FAIL: "다음: 이 말을 그대로 사람에게 알리고, 그 일은 사람이 웹메일 화면에서 한다(답장 · 전달이면 그 메일을 열어 [답장] · [전달]을 "
               "누른다). 섰는지는 list --drafts 로 본다 — 같은 명령을 되풀이하지 않는다",
}
# 보내는 손이 [보내기]를 누르기 전에만 내는 종료 값(draft_send.js 머리말의 표) — 못 찾음 · Edge 없음 · 판이 바뀜 · 화면이 덜 뜸 · 앞선 물음에
# 「아니오」. 이 값으로 멈춘 send 는 안 나갔다. 그 밖의 값(도구 · 화면 오류 · 시한 넘김)은 누른 뒤일 수 있다
HAND_UNPRESSED = frozenset(HAND_EXIT[k] for k in ("MISSING", "NO_EDGE", "STALE", "ASKED", "TWICE", "SLOW"))
# 그 메일이 편집 화면 여럿에 열려 있어 손이 아무것도 안 하고 멈춘 뒤의 걸음 — 종료 값은 오류(1)지만 걸음은 그것만의 것이다
TWICE_NEXT = ("다음: 사람에게 그 메일의 편집 창이 여럿 열려 있다고 알리고, 고친 것이 든 창 하나만 남기고 나머지를 닫아 달라고 한 뒤 같은 "
              "명령을 다시 부른다. 그 사이 임시보관함에 같은 제목의 사본이 섰으면 list --drafts 로 보이고 지울지는 사람이 정한다")
# 편집 화면이 시한 안에 다 안 떠 손이 아무것도 안 바꾸고 멈춘 뒤의 걸음 — 메일은 있고 창만 늦었다
SLOW_NEXT = ("다음: 같은 명령을 한 번만 더 부른다 — 바뀐 것이 없어 두 번 서지 않는다. 또 안 뜨면 사람에게 알리고 웹메일에서 그 메일이 "
             "열리나 보아 달라고 한다")
STEP_OF_HAND = {HAND_EXIT["TWICE"]: TWICE_NEXT, HAND_EXIT["SLOW"]: SLOW_NEXT}   # 종료 값(1)의 걸음 말고 제 걸음을 가진 손의 멈춤
# 편집 화면 주소의 표(「/<unid>」 바로 뒤) — 보내는 손이 든 줄에서 읽는다(옮겨 적으면 한쪽만 바뀐 날 평소 Edge 의 창을 말없이 놓친다)
EDIT_MARK_IN_HAND = re.compile(r"^const EDIT_MARK = '([^']+)';", re.MULTILINE)
EDIT_MARK = EDIT_MARK_IN_HAND.search(DRAFT_HAND_SOURCE).group(1)
# 사람의 평소 Edge(포트 없음 — 보내는 손이 못 본다)에 같은 임시메일의 편집 화면이 열린 채 손이 포트 창에서 따로 열어 저장하면, 그 창의 다음
# 저장(1 분쯤마다의 자동저장까지)이 고치기 전 판의 사본으로 갈라진다. 그래서 있는 임시메일의 편집 화면을 여는 · 고치는 · 보내는 명령은 손을
# 부르기 전에 평소 Edge 창의 앞 탭 주소를 본다(refuse_ordinary_editor) — 뒤 탭은 제목만 읽혀 못 가린다
ORDINARY_OPEN = ("그 임시메일이 사람의 평소 Edge 에 편집 화면으로 열려 있다(창 {n} 곳의 앞 탭) — 여기서 따로 열어 저장하면 그 창의 다음 "
                 "저장이 고치기 전 판의 사본을 세운다. 아무것도 안 했다")
ORDINARY_OPEN_NEXT = ("다음: 사람에게 평소 Edge 의 그 창을 닫아 달라고 한 뒤(그 창에서 고친 것이 있으면 [임시저장]하고 닫는다) 같은 명령을 "
                      "다시 부른다")
SHOWN = "사람의 Edge 에 그 임시메일을 띄워 두었다({where}) — 사람이 거기서 확인하고 [보내기]를 누를 수 있다"
ORDINARY_CLOSED = "평소 Edge 가 안 떠 있다 — 거기 열린 그 임시메일의 편집 창은 없다"
ORDINARY_UNSEEN = "⚠ 평소 Edge 에 그 임시메일의 편집 창이 열렸나를 못 봤다({why}) — 막지 않고 잇는다"
ORDINARY_PART = "평소 Edge 창 {windows} 개 가운데 {left} 개는 앞 탭의 주소창을 못 읽었다"


def show_on_screen(args, unid: str) -> bool:
    """저장한 임시메일을 쓰는 사람의 Edge 에 편집 화면으로 띄워 둔다 — 사람이 거기서 바로 확인하고 [보내기]를 누른다. 뒤의
    ``draft draft`` · ``send-draft`` 도 열린 그 화면을 쓴다. 못 띄워도 저장은 이미 섰으니 멈추지 않고 그 말만 낸다. 내는 것 — 띄웠나."""
    try:
        got = draft_hand(args, "show", unid=unid)
    except Stop as exc:
        print(f"⚠ 임시메일 창을 못 띄웠다 — {exc}. 사람이 웹메일 임시보관함에서 연다")
        return False
    print(SHOWN.format(where=got.get("where") or "창"))
    return True


def draft_hand(args, verb: str, *extra, unid: str = "") -> dict:
    """보내는 손(``draft_send.js``)을 부른다 — 쓰는 사람의 Edge 에서 웹메일 편집 화면을 다룬다. 답(JSON)을 낸다. ``unid`` 를 안 주면
    ``args.unid`` 다(임시메일 · 답장의 원래 메일).

    손의 종료 값은 ``HAND_EXITS`` 로 이 명령의 종료 값이 된다.
    """
    hand = os.environ.get("DRAFT_SEND_HAND", "").strip() or str(HERE / DRAFT_HAND)   # 대역은 검사만 세운다
    try:
        ran = EP_SESSION.run_hand(hand, [verb, unid or args.unid, *extra], timeout=DRAFT_HAND_SECONDS,
                                  env={"MAIL_SERVER": args.mailbox.server, "MAILBOX_DB": args.mailbox.db_path.lstrip("/")})
    except EP_SESSION.NoNode as exc:
        said = "node 가 없다 — 보내는 손은 node 로 돈다"
        raise HandStopped(EXIT_FAIL, said, hand_said=said, unpressed=True) from exc
    except EP_SESSION.TimedOut as exc:
        said = f"보내는 손이 {DRAFT_HAND_SECONDS} 초 안에 안 끝났다 — 보낸편지함 · 임시보관함을 보고 확인한다"
        raise HandStopped(EXIT_FAIL, said, hand_said=said, unpressed=False) from exc
    if ran.code == 0:
        return ran.answer
    word = ran.said or "보내는 손이 까닭 없이 멈췄다"
    asked = ran.answer.get("asked") or []
    if asked:
        word += " · 웹메일이 띄운 글: " + " / ".join(a.replace("\n", " ") for a in asked)
    code, unpressed = HAND_EXITS.get(ran.code, EXIT_FAIL), ran.code in HAND_UNPRESSED
    if verb == "show":                               # 창 띄우기는 부르는 쪽이 제 말로 잇는다 — 손의 말 그대로
        raise HandStopped(code, word, hand_said=word, unpressed=unpressed, stepped=False)
    step = STEP_OF_HAND.get(ran.code) or hand_next(code)
    raise HandStopped(code, f"{word}. {step}", hand_said=word, unpressed=unpressed, stepped=True)


def refuse_ordinary_editor(unid: str) -> None:
    """있는 임시메일(``unid``)의 편집 화면을 손이 포트 창에서 다루기 전에 — 사람의 평소 Edge 창의 앞 탭 주소에 그 메일의 편집 화면이
    서 있으면 Stop(1 · 첫 줄이 까닭 · 다음 걸음은 그 창을 닫고 다시 부르기). 아무것도 안 바꾼 채 멈춘다. 평소 Edge 가 안 떠 있거나 다
    못 읽었으면 막지 않고 그 사실 한 줄만 낸다. 평소 Edge 는 읽기만 한다(형제 스킬 ep-login 의 ``ordinary_fronts`` — 수만 받는다)."""
    try:
        seen = EP_SESSION.ordinary_fronts(f"/{unid.strip().upper()}{EDIT_MARK}")
    except EP_SESSION.NotSeen as exc:
        print(ORDINARY_UNSEEN.format(why=exc))
        return
    if seen.holding:
        raise Stop(EXIT_FAIL, f"{ORDINARY_OPEN.format(n=seen.holding)}\n{ORDINARY_OPEN_NEXT}", stepped=True)
    if not seen.browsers:
        print(ORDINARY_CLOSED)
    elif seen.addressed < seen.windows:
        print(ORDINARY_UNSEEN.format(why=ORDINARY_PART.format(windows=seen.windows, left=seen.windows - seen.addressed)))


def hand_next(code: int) -> str:
    """보내는 손이 멈춘 뒤 이 명령의 종료 값(``code``)의 걸음 — 끊긴 세션은 바탕의 ``next_ep_login``, 그 밖은 ``HAND_NEXT``."""
    return EP_COMMAND.next_ep_login() if code == EXIT_SESSION else HAND_NEXT[code]


class HandStopped(Stop):
    """보내는 손(``draft_send.js``)이 멈췄다 — ``Stop`` 의 글 · 걸음에 더해 손의 말만(``hand_said`` — 걸음 없이)과 그 멈춤이 [보내기]를
    누르기 전이었나(``unpressed`` — 손의 종료 값이 ``HAND_UNPRESSED`` 에 들었나)를 든다. 보내기는 그 둘로 나갔을 수 있는 멈춤을 가린다."""

    def __init__(self, code: int, message: str, *, hand_said: str, unpressed: bool, stepped: bool = False):
        super().__init__(code, message, stepped=stepped)
        self.hand_said, self.unpressed = hand_said, unpressed
