"""업무 모드와 맡은 일의 프로그램이 방에 하는 말 — 상태를 받아 글로 짓는다. 파일도 망도 안 쓴다. 밖에서 휴대폰으로 읽는 분께 하는 말이라, 일마다 그분이 적으신 말로 대고 지금 무엇이 서 있고
다음에 무엇을 적으면 되나를 말한다.

부르는 꼴::

    short(words)                                         # 그분이 적으신 말을 「…」 로 — 한 줄, 짧게
    ask(name, wish, tiered, examples, jobs, ended) · ask_job(name, wish, examples, jobs)      # 이대로 시작할지 · 들고 있는 일을 이것으로 할지 여쭌다 — ``name`` 은 「Claude 소넷」, ``wish`` 는 오늘 안 되던
                                                         # 것을 고르셨으면 그 이름, ``ended`` 는 이으실 수 있는 끝낸 대화의 때
    not_working(name, at, why)                           # 오늘 그것이 안 됐다
    not_started(alias, examples)                         # 시작하지 않았다 — 다시 부르는 법과 함께
    choices(offers, name, examples, asking) · cannot_pick(why, offers, name, examples, asking)      # 무엇을 고를 수 있나 · 고르신 것으로는 못 한다
    switched(name, moved, same, first, back)             # 다른 것으로 바꿨다 — ``moved`` 는 함께 전할 말이 있나, ``same`` 은 같은 앱인가, ``first`` 는 「원래대로」가 돌아갈 것, ``back`` 은 그 말씀으로 되돌린 것인가
    when(at) · begun(name, resumed, earlier, chatted, halted, how)      # 사람이 읽는 때 · 업무 모드에 들었다 — ``how`` 는 이 방에서 처음이면 쓰는 법(``how(tool, alone)``)
    handed(tool, name, resumed, chatted, halted, alone, alias)    # 채팅하다 업무 모드로 넘어왔다 — ``chatted`` 는 함께 전할 채팅이 있나 — ``resumed`` 는 이어 가는 대화의 마지막 때, ``name`` 은 따로 고르셨을 때만
    asking(said, alias)                                  # 여럿이 있는 방에서 묻는 답 — 대답하는 법을 단다
    copied(tool, where, size) · still_there(title, waits, call)      # 창의 대화를 복제해 잇는다 · 하는 중인 창이라 아직 안 이었다
    still(asked, seconds, doing, answered, waiting)      # 어디까지 됐나
    ended(end, tool, asked, doing, answered, thrown, call)   # 차례가 끝난 뒤 할 말 — 답이 간 차례면 "". ``thrown`` 은 하지 않은 말들
    left(why, busy, thrown) · back(cut, missed, unnamed, stays, alias, call)      # 방이 업무 모드를 나왔다 · 프로그램이 다시 떴다
"""

from __future__ import annotations

import re
import time

import agent_work_run as X
import teams_cache as T
from agent_work_pick import by

ASKED_CHARS, NAMED_MOST = 40, 10
ASKS = re.compile(r"\?|」(?:이?라고)? ?(?:적어|답장|답해|말씀해)")      # 적을 말을 대 준 것도 묻는 것이다
LONG_TOKENS = 100_000         # 이보다 긴 대화를 복제하면 처음 읽는 값을 말한다
ASK = "업무 모드를 {by} 시작할까요?{tiered} 「응」이면 시작하고 「아니」면 시작하지 않습니다.{others}{earlier}{jobs}"
ASK_STILL = "그래도 {by} 시작할까요? 「응」이면 그대로 해 보고 「아니」면 시작하지 않습니다.{others}{earlier}{jobs}"
NOT_WORKING = "{when}에 {by} 해 봤는데 안 됐습니다({why}).\n"
TIERED = " 모델은 Copilot 이 일마다 맞춰 고릅니다."
OTHERS = "\n다른 것으로 하시려면 {examples}처럼 적어 주세요."
EARLIER = "\n{when}에 끝내신 대화를 이으시려면 「이어서」라고 적어 주세요."
HOLDING = "\n적어 주신 일({jobs})은 들고 있다가 시작하면 바로 합니다."
ASK_JOB = "{undone}{by} 할까요? 「응」이면 하고 「아니」면 하지 않습니다.{others}"
ASK_JOB_STILL = "{undone}그래도 {by} 해 볼까요? 「응」이면 해 보고 「아니」면 지금처럼 {stay} 합니다."
UNDONE = "맡기신 일({jobs})은 아직 하지 않았습니다. "
HELD = "적어 주신 말씀도 들고 있습니다. 위의 물음에 답해 주시면 바로 합니다."
WHICH = "어느 것으로 하실지 알아듣지 못해 아직 하지 않았습니다. 「오푸스로」처럼 이름만 한 번 더 적어 주세요. 적어 주신 말씀은 들고 있습니다."
CHOICES = "지금은 {by} 합니다. 이 PC 에서 고르실 수 있는 것입니다.\n{lines}\n「{example}」처럼 적어 주세요."
CHOICES_ASKING = "이 PC 에서 고르실 수 있는 것입니다.\n{lines}\n「{example}」처럼 적어 주시거나, 「응」이라고 하시면 {by} 합니다."
CANNOT_PICK = "{why}.\n"
DOWN, ABSENT = " — {when}에는 안 됐습니다({why})", " — 지금은 쓸 수 없습니다({why})"
NOT_YET = "아직 시작하지 않았습니다."
NOT_STARTED = "업무 모드를 시작하지 않았습니다. 시작하시려면 「!{alias} 업무 모드」{others}라고 적어 주세요."
NOT_STARTED_OTHERS = ", 다른 것으로 하시려면 「!{alias} 업무 모드 {example}」"
NOT_DONE, FROM_NEXT = "알겠습니다. 하지 않겠습니다.", " 다음 말씀부터는 {by} 합니다."
ASKED, ASKED_STILL = "{by} 할까요?", "오늘 안 됐는데 그래도 {by} 할까요?"      # 여쭌 것을 읽는 쪽에 한 줄로 대는 말
ABOUT = "업무 모드는 이 방에 적으시는 말씀을 이 PC 의 {tool} 에게 그대로 넘겨 일을 시키고, 답을 이 방에 올리는 것입니다. 하던 일은 「멈춰」로 멈추고, 「끝」이라고 적으시면 채팅 모드로 돌아갑니다."
ONLY_OWNER = "이 방의 업무 모드는 저를 켠 분만 쓰실 수 있습니다. 궁금하신 것은 「!{alias} …」라고 적어 주시면 답해 드립니다."
UNCLEAR = ("{asked} — 모델을 바꾸라는 말씀인지, 하던 일을 고치라는 말씀인지 몰라 아직 아무것도 하지 않았습니다. 어느 쪽인가요? 모델이면 「오푸스로」처럼 이름을, 일이면 무엇을 어떻게 할지 적어 주세요.")
GOES = "{by} 하겠습니다."
SAME = "이미 {by} 하고 있습니다."
SAME_FIRST = "이 대화를 시작한 {by} 이미 하고 있습니다. 하던 일을 되돌리시려면 무엇을 되돌릴지 적어 주세요."
SWITCHED_TO = "이제부터 {by} 합니다.{moved}{undo}"
UNDO = " 「원래대로」라고 적으시면 이 대화를 시작한 {by} 돌아갑니다."
STAYS_TALK, MOVES_TALK = " 하던 대화는 그대로 이어집니다.", " 이 방에서 나눈 말도 함께 전하니 다시 적지 않으셔도 됩니다."
SWITCHED_BACK = "이 대화를 시작한 {by} 되돌렸습니다.{moved}"
QUEUED_PICK = "지금 하는 일을 마치면 그 뒤부터 바꾸겠습니다. 지금 멈추시려면 「{call}멈춰」라고 적어 주세요."
REFUSED = "이 PC 에서 쓸 수 없는 모델이라고 합니다"
CHOSEN_FAILED = "{by} 하지 못했습니다. {why}."
PUT_BACK = "\n다음 말씀부터는 앞에서 되던 {by} 합니다."
CANNOT_RESUME = "이 방에서 하던 대화는 지금 이을 수 없습니다. {why}."
NOT_ASKED_BACK = "{hours}시간 동안 답이 없어 업무 모드를 시작하지 않았습니다."
OR_CALL = "\n「!{alias} 업무 모드 {example}」라고 부르시면 그것으로 합니다."
BEGUN = "업무 모드를 시작합니다. 일은 {by} 합니다. {which}"
CHATTED = " 채팅하시던 내용도 함께 전합니다."
HOW = (" 이제 이 방에 적으시는 말이 그대로 이 PC 의 {tool} 에게 가고, 답이 이 방에 올라옵니다. 이 방의 제 글 앞에는 지금이 「업무 모드」인지 「채팅 모드」인지 "
         "붙습니다.\n- 「멈춰」 하던 일을 멈춥니다\n- 「끝」 채팅 모드로 돌아갑니다\n- 「더 좋은 걸로」 · 「더 싼 걸로」 · 「원래대로」처럼 적으시면 도중에도 바꿉니다")
FRESH = "새 대화로 시작합니다."
FRESH_BUT = "새 대화로 시작합니다. {when}에 끝내신 대화를 이으시려면 「아까 하던 거 이어서」라고 적어 주세요."
RESUMED = "{when}에 이 방에서 하던 대화를 이어 갑니다."
SWITCHED = "{when}까지 하시던 대화로 바꿨습니다. 그때처럼 {by} 합니다. 하던 이야기를 그대로 이어 적으시면 됩니다."
HALTED_STILL = "\n그때 하던 일은 멈춰 있고, 이어서 하라고 하실 때까지 하지 않습니다."
WATCHED = "\n이 방 분들도 답을 봅니다."
ALREADY = "이미 업무 모드입니다. 하실 말씀을 그냥 적으시면 됩니다."
CANNOT = "업무 모드로 못 들어갔습니다. {why}."
KEPT = "이미 업무 모드입니다. {by} 하시던 일을 그대로 이어 가고, 이제 부르지 않고 적으시는 말씀도 듣습니다."
HANDED = "이 PC 의 {tool} 에게 일을 맡겼습니다. 끝나면 여기에 답을 올리겠습니다.{which}"
HANDED_RESUMED = " {when}에 하던 대화로 이어 갑니다."
HANDED_ALONE = "\n이어서 그냥 적으시면 됩니다. 「멈춰」면 하던 일을 멈추고, 「끝」이면 마칩니다."
HANDED_AMONG = "\n이어서 하실 말씀은 「!{alias} …」로 부르거나 이 글에 답장으로 적어 주세요. 「!{alias} 멈춰」면 멈추고, 「!{alias} 끝」이면 마칩니다. 방 분들과 나누시는 말씀은 일로 받지 않습니다."
ASK_BACK = "\n(대답은 이 글에 답장으로 적어 주세요. 「!{alias} …」도 됩니다)"
CALL_ME = "저에게 하신 말씀이면 앞에 「!{alias}」를 붙여 한 번 더 적어 주세요."
HANDED_CANNOT = "일감이라 이 PC 의 정식 대화에 넘기려 했는데 못 넘겼습니다. {why}."
SAY_AT_DESK = "PC 의 {tool} 에게 「Teams 에이전트에서 하던 일 이어서 하자」라고"      # 이 말을 들은 대화가 ``agent_desk`` 로 방의 대화를 연다
COPIED = ("{where} 창에서 하던 대화를 복제해 여기서 이어 갑니다. 그 창은 그대로 둡니다 — 여기서 하시는 말씀은 그 창에 안 보이고, 그 창에서 하는 일을 멈추거나 바꾸지 않습니다. "
          "같은 일을 두 번 하지 않게 자리에 오시면 그 창 대신 " + SAY_AT_DESK + " 해 주세요.")
COPIED_LONG = "\n긴 대화라 처음부터 다시 읽습니다. 첫 답이 늦고 사용 한도를 평소보다 많이 씁니다."
COPIED_BACK = "자리에서 여신 대화를 복제해 여기서 이어 갑니다. 자리의 창은 그대로 둡니다."
STILL_THERE = "{what} 아직 PC 의 창에서 하는 중이라 여기서 잇지 않았습니다. 지금 이으면 같은 일을 두 번 하게 될 수 있습니다."
WAITS_THERE = "{what} PC 의 창에서 {waits} 기다리며 멈춰 있습니다. 그 창은 여기서 대신 눌러 드릴 수 없습니다."
STILL_NEXT = ("\n그 창에서 하는 일은 여기서 멈추거나 바꿀 수 없고, 어디까지 됐는지는 언제든 물으시면 됩니다. 그래도 지금까지의 대화를 복제해 여기서 이으시려면 "
              "「{call}그래도 이어서 해 줘」라고 적어 주세요.")
NO_WINDOW = "이으려던 PC 의 대화를 찾지 못했습니다. 어떤 일이었는지 다시 말씀해 주세요."
UNCOPIED = "자리에서 여신 대화를 복제하지 못해 하지 않았습니다. {why}. 새 대화로 맡기시려면 「{call}끝」이라고 적으신 뒤 다시 시켜 주세요."
CANNOT_COPY = "PC 의 대화를 복제하지 못해 잇지 않았습니다. {why}."
DESK_NOW = "자리에서 이 대화를 여셔서, 이 방은 채팅 모드로 돌아왔습니다."
HANDED_NOTHING = "지금 하고 있는 일은 없습니다."
HANDED_ENDING = "맡기신 일까지 하고 마치겠습니다. 지금 그만두시려면 「{call}멈춰」라고 적어 주세요."
HANDED_UNSURE = "\n지금 하는 일을 멈추라는 말씀이었으면 「{call}멈춰」라고 적어 주세요."
TAKEN = "받았습니다. {asked} — 하는 중입니다."
LOOKING = "받았습니다. {asked} — 확인하는 중입니다."
QUEUED = "받았습니다. {asked} — 지금 하는 일을 마치면 이어서 하겠습니다(기다리는 말 {n}개)."
UNSURE = "\n지금 하는 일을 멈추라는 말씀이었으면 「멈춰」, 업무 모드를 끝내자는 말씀이었으면 「끝」이라고 적어 주세요."
STILL = "{asked} — {for_long} 하고 있습니다."
DOING, WAITING = "\n지금은 {doing}입니다.", "\n기다리는 말 {n}개"
ANSWERED = "{asked} — 답은 위에 올렸고, 뒤에서 돌린 일이 끝나기를 기다리고 있습니다."
NOTHING = "지금 하고 있는 일은 없습니다. 업무 모드는 켜져 있습니다."
UNTIL = "\n「{call}이어서 해」라고 하실 때까지 더 하지 않습니다. 어디까지 됐는지 물으시면 확인만 해 드립니다."
STOPPED = "멈췄습니다. 하던 일은 {asked} 입니다.{doing} 이미 한 것은 되돌리지 않았습니다."
STAGE = " 멈출 때는 {doing}이었습니다."
DROPPED = "\n하지 않은 말씀입니다. 필요하시면 다시 적어 주세요.\n{lines}"
MORE = "- 그 밖에 {n}개"
FAILED = "{asked} — 마치지 못했습니다. {why}.\n어디까지 됐는지 모르니 저절로 다시 하지는 않았습니다."
NO_ANSWER = "{asked} — 답 없이 끝났습니다. 어디까지 됐는지 물어보시면 확인하겠습니다."
TOO_LONG = "{asked} — {minutes}분이 넘어 멈췄습니다. 이미 한 것은 그대로입니다."
LOST = "{asked} — 앞의 대화를 찾지 못해 하지 않았습니다. 다시 적어 주시면 새 대화로 합니다."
ENDING = "맡기신 일을 다 마치면 채팅 모드로 돌아가겠습니다. 지금 그만두시려면 「멈춰」라고 적어 주세요."
PASSED = "알겠습니다."
OVER_NOW = "채팅 모드로 돌아왔습니다."
AT_DESK = "\n자리에 오셔서 이으시려면 " + SAY_AT_DESK + " 말씀하시면 됩니다."
AT_DESK_OF = "{room}에서 하시던 일을 자리에서 이으시려면 " + SAY_AT_DESK + " 말씀하시면 됩니다."
AGAIN = " 이어서 하시려면 「!{alias} 업무 모드」라고 불러 주세요."
AGAIN_REPLY = " 이어서 하시려면 앞의 업무 모드 글에 답장으로 적어 주세요."
IDLE = "{hours}시간 동안 말씀이 없어 채팅 모드로 돌아왔습니다." + AGAIN
HANDED_IDLE = "{hours}시간 동안 말씀이 없어 맡기신 일을 마쳤습니다." + AGAIN_REPLY
BOT_OFF = "Teams 에이전트가 꺼져 업무 모드를 끝냈습니다."
HANDED_OFF = "Teams 에이전트가 꺼졌습니다."
BOT_OFF_BUSY = " 하던 일은 도중에 멈췄고 이미 한 것은 그대로입니다."
BACK = "PC 의 Teams 에이전트가 멈췄다 다시 켜졌습니다."
STAYS, OVER_BY_THEN = " 업무 모드는 그대로 켜져 있습니다.", " 그 사이 오래 지나 채팅 모드로 돌아왔습니다." + AGAIN
CUT = "- {asked} — 하던 도중에 끊겨 어디까지 됐는지 모릅니다"
MISSED = "- {asked} — 하지 않았습니다"
HANDED_BY_THEN = " 그 사이 오래 지나 맡기신 일을 마쳤습니다." + AGAIN_REPLY
NOTHING_MISSED = "\n그 사이 적으신 말씀은 없습니다."
BACK_NEXT = "\n아무것도 저절로 다시 하지 않습니다. 「{call}이어서 해 줘」라고 하시거나, 하실 것만 다시 적어 주세요."
LATER = "Teams 에이전트가 꺼져 있던 동안 적으신 말씀이 이제 도착했습니다.\n{lines}"
UNNAMED = "- 적으신 말 {n}개를 하지 않았습니다(PC 의 Teams 에서 글을 찾지 못했습니다)"
ENDING_SOON = "{asked} — 업무 모드를 끝내는 중이라 하지 않습니다." + AGAIN
EDITED = "이 일은 고치시기 전의 말씀으로 이미 하고 있습니다. 멈추려면 「{call}멈춰」라고 적어 주시고, 더하실 것은 새로 적어 주세요."
DELETED = "이 말씀으로 이미 일하고 있습니다. 그만두시려면 「{call}멈춰」라고 적어 주세요."
WHICH_SETTING = "이 방에서 무엇을 바꾸실지 알아듣지 못했습니다. 「이제 똑똑이라고 부를게」 · 「갑자기 농담하지 마」 · 「앞으로 짧게 답해」 · 「이 방에서 꺼 줘」처럼 적어 주세요."
UNREADABLE = "글자가 없는 글이라(스티커 · 움직이는 그림) 읽지 못했습니다. 하실 말씀을 글로 적어 주세요."


def short(words: str) -> str:
    line = " ".join(words.split())
    return f"「{line if len(line) <= ASKED_CHARS else line[:ASKED_CHARS].rstrip() + '…'}」" if line else "「(글자 없이 온 글)」"


def when(at: float) -> str:
    """사람이 읽는 때 — 「오늘 15:20」."""
    then, today = time.localtime(at), time.localtime()
    days = (time.mktime((*today[:3], 0, 0, 0, 0, 0, -1)) - time.mktime((*then[:3], 0, 0, 0, 0, 0, -1))) // 86400
    day = {0: "오늘", 1: "어제"}.get(int(days), f"{then.tm_mon}월 {then.tm_mday}일")
    return f"{day} {then.tm_hour:02d}:{then.tm_min:02d}"


def earlier(rows: list[dict], posted: dict[int, T.Message]) -> tuple[str, ...]:
    """이 방의 앞 대화마다 언제까지 무슨 일이었나 — 글을 앱의 캐시에서 못 찾으면 때만 댄다."""
    return tuple(f"{when(row['last'])}까지" + (f", 마지막에 맡긴 말 {short(posted[row['job']].words)}" if row["job"] in posted else "") for row in rows)


def _quoted(examples: list[str]) -> str:
    return OTHERS.format(examples=" · ".join(f"「{x}」" for x in examples)) if examples else ""


def _jobs(jobs: list[str]) -> str:
    return short(jobs[0]) + (f" 외 {len(jobs) - 1}개" if len(jobs) > 1 else "")


def ask(name: str, wish: str, tiered: bool, examples: list[str], jobs: list[str], ended: float) -> str:
    return (ASK_STILL if wish else ASK).format(by=by(wish or name), tiered=TIERED if tiered else "", others=_quoted(examples), earlier=EARLIER.format(when=when(ended)) if ended else "",
                                               jobs=HOLDING.format(jobs=_jobs(jobs)) if jobs else "")


def not_started(alias: str, examples: list[str]) -> str:
    return NOT_STARTED.format(alias=alias, others=NOT_STARTED_OTHERS.format(alias=alias, example=examples[0]) if examples else "")


def ask_job(name: str, wish: str, examples: list[str], jobs: list[str]) -> str:
    undone = UNDONE.format(jobs=_jobs(jobs)) if jobs else ""
    return ASK_JOB_STILL.format(undone=undone, by=by(wish), stay=by(name)) if wish else ASK_JOB.format(undone=undone, by=by(name), others=_quoted(examples))


def not_working(name: str, at: float, why: str) -> str:
    return NOT_WORKING.format(by=by(name), when=when(at), why=why.rstrip(" ."))


def _down(at: float, why: str) -> str:
    """``at`` 이 0 이면 이 PC 에서 아예 못 띄우는 앱이다."""
    return (DOWN.format(when=when(at), why=why.rstrip(".")) if at else ABSENT.format(why=why.rstrip(".")))


def choices(offers: list[tuple[str, list[str], tuple[float, str] | None]], name: str, examples: list[str], asking: bool) -> str:
    lines = "\n".join(f"- {app}{f': {' · '.join(models)}' if models else ''}{_down(*down) if down else ''}" for app, models, down in offers)
    return (CHOICES_ASKING if asking else CHOICES).format(name=name, by=by(name), lines=lines, example=(examples or [by(name)])[0])


def cannot_pick(why: str, offers: list[tuple[str, list[str], tuple[float, str] | None]], name: str, examples: list[str], asking: bool) -> str:
    return CANNOT_PICK.format(why=why.rstrip(" .")) + choices(offers, name, examples, asking)


def switched(name: str, moved: bool, same: bool, first: str, back: bool) -> str:
    return (SWITCHED_BACK if back else SWITCHED_TO).format(by=by(name), moved=MOVES_TALK if moved else STAYS_TALK if same else "", undo="" if name == first else UNDO.format(by=by(first)))


def how(tool: str, alone: bool) -> str:
    return HOW.format(tool=tool) + ("" if alone else WATCHED)


def begun(name: str, resumed: float, earlier: float, chatted: bool, halted: bool, how: str) -> str:
    """``resumed`` 는 이어 가는 대화의, ``earlier`` 는 이으실 수 있는 끝낸 대화의 마지막 때(초) — 없으면 0."""
    which = RESUMED.format(when=when(resumed)) if resumed else FRESH_BUT.format(when=when(earlier)) if earlier else FRESH
    return BEGUN.format(by=by(name), which=which) + (CHATTED if chatted else "") + how + (HALTED_STILL if halted else "")


def handed(tool: str, name: str, resumed: float, chatted: bool, halted: bool, alone: bool, alias: str) -> str:
    which = HANDED_RESUMED.format(when=when(resumed)) if resumed else ""
    which += (f" {GOES.format(by=by(name))}" if name else "") + (CHATTED if chatted else "")
    return HANDED.format(tool=tool, which=which) + (HANDED_ALONE if alone else HANDED_AMONG.format(alias=alias)) + (HALTED_STILL if halted else "")


def asks(said: str) -> bool:
    """끝 문단에서 물으며 맺었나 — 「이대로면 「보내」라고 적어 주세요」도 묻는 것이다."""
    return bool(ASKS.search(said.rstrip().rpartition("\n\n")[2]))


def asking(said: str, alias: str) -> str:
    """끝 문단에서 물으면 여럿이 있는 방에서 대답하는 법을 단다 — 그냥 적은 「응」은 방 사람에게 한 말로 두어 안 듣는다."""
    return said + ASK_BACK.format(alias=alias) if asks(said) else said


def copied(tool: str, where: str, size: int) -> str:
    """``where`` 가 비면 이 방에서 하다가 자리에서 연 대화다."""
    return (COPIED.format(where=where, tool=tool) if where else COPIED_BACK) + (COPIED_LONG if size > LONG_TOKENS else "")


def still_there(title: str, waits: str, call: str) -> str:
    """``title`` 은 혼자 보는 방에서만 준다 — 방 사람에게는 PC 의 대화 이름을 안 보인다. ``waits`` 는 그 창이 기다리는 것."""
    what = f"{short(title)} —" if title else "그 일은"
    said = WAITS_THERE.format(what=what, waits=f"{waits}{'을' if waits.endswith(('락', '답')) else '를'}") if waits else STILL_THERE.format(what=what)
    return said + STILL_NEXT.format(call=call)


def gone_back(last: float, name: str, halted: bool) -> str:
    return SWITCHED.format(when=when(last), by=by(name)) + (HALTED_STILL if halted else "")


def cannot(why: str, handed: bool, alias: str, other: str, thrown: list[str]) -> str:
    """``other`` 는 이 PC 에서 되는 다른 앱을 고르는 말 — 없으면 ""."""
    return (HANDED_CANNOT if handed else CANNOT).format(why=why.rstrip(".")) + (OR_CALL.format(alias=alias, example=other) if other and not handed else "") + dropped(thrown)


def kept(name: str, how: str) -> str:
    """맡은 일이 있던 방에서 업무 모드를 켰다."""
    return KEPT.format(by=by(name)) + how


def for_long(seconds: float) -> str:
    return f"{int(seconds // 60)}분째" if seconds >= 60 else f"{int(seconds)}초째"


def still(asked: str, seconds: float, doing: str, answered: bool, waiting: int) -> str:
    said = ANSWERED.format(asked=short(asked)) if answered and not doing else STILL.format(asked=short(asked), for_long=for_long(seconds))
    return said + (DOING.format(doing=doing) if doing else "") + (WAITING.format(n=waiting) if waiting else "")


def queued(asked: str, n: int, sure: bool, call: str | None = None) -> str:
    """``call`` 은 맡은 일에 말하려면 앞에 붙일 부르는 말 — 업무 모드면 None."""
    return QUEUED.format(asked=short(asked), n=n) + ("" if sure else UNSURE if call is None else HANDED_UNSURE.format(call=call))


def dropped(thrown: list[str]) -> str:
    """하지 않은 말들을 이름으로 댄다."""
    return DROPPED.format(lines="\n".join(_listed(thrown, "- {asked}"))) if thrown else ""


def _listed(words: list[str], line: str) -> list[str]:
    more = [MORE.format(n=len(words) - NAMED_MOST)] if len(words) > NAMED_MOST else []
    return [line.format(asked=short(x)) for x in words[:NAMED_MOST]] + more


def ended(end: X.End, tool: str, asked: str, doing: str, answered: bool, thrown: list[str], call: str) -> str:
    asked, until = short(asked), UNTIL.format(call=call)
    said = {X.DONE: "" if answered else NO_ANSWER.format(asked=asked), X.OFF: "",       # 끄는 쪽이 말한다
            X.NO_SESSION: LOST.format(asked=asked), X.STOPPED: STOPPED.format(asked=asked, doing=STAGE.format(doing=doing) if doing else "") + until,
            X.TOO_LONG: TOO_LONG.format(asked=asked, minutes=X.CEILING_S // 60) + until,
            X.FAILED: FAILED.format(asked=asked, why=end.why.rstrip(" .\n") or f"{tool} 가 까닭 없이 멈췄습니다") + (until if end.opened else "")}[end.how]
    return said + dropped(thrown)


def uncopied(why: str, call: str, thrown: list[str]) -> str:
    return UNCOPIED.format(why=why.rstrip(" .\n"), call=call) + dropped(thrown)


def left(why: str, busy: bool, thrown: list[str]) -> str:
    return why + (BOT_OFF_BUSY if busy else "") + dropped(thrown)


def back(cut: str | None, missed: list[str], unnamed: int, stays: bool, alias: str, call: str | None = None) -> str:
    """``call`` 은 맡은 일에 말하려면 앞에 붙일 부르는 말 — 업무 모드였으면 None. ``cut`` 은 도중에 끊긴 말(없으면 None), ``missed`` 는 하지 않은 말들, ``unnamed`` 는 글을 못 찾은 그런 말의 수."""
    lines = [*([CUT.format(asked=short(cut))] if cut is not None else []), *_listed(missed, MISSED), *([UNNAMED.format(n=unnamed)] if unnamed else [])]
    now = STAYS if stays else OVER_BY_THEN.format(alias=alias) if call is None else HANDED_BY_THEN
    return (BACK + now + ("\n" + "\n".join(lines) if lines else NOTHING_MISSED)
            + (BACK_NEXT.format(call=call or "") if lines and stays else ""))


def later(missed: list[str], call: str) -> str:
    return LATER.format(lines="\n".join(_listed(missed, MISSED))) + BACK_NEXT.format(call=call)
