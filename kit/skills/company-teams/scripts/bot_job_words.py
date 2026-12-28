"""함께 하는 일의 말 — 방의 사람에게 하는 말과, 일하는 대화에 알릴 글. 파일도 망도 안 쓴다.

부르는 꼴::

    ask(job, call)            # 허락을 여쭌다 — 시작하는 분께, 부름을 받은 분께. ``call`` 은 답장 말고 부르는 말로도 답할 수 있는 방이면 그 말
    progress(job, held)       # 어디까지 됐나 — ``held`` 는 열려 있어 아직 못 바꾼 파일의 수
    explain(job)              # 되물으시거나 걱정하실 때 — 무엇이 보이고 무엇을 하시면 되나
    both(them)                # 함께 고쳐 둘 다 남긴 파일들
    joined(text)              # 이름 뒤의 조사를 끝소리에 맞춘다 — 방에 나가는 말은 다 거친다
    known(jobs)               # 정식 대화에 말마다 붙이는 글 — 지금 함께 하는 일들
    scope(job, who)           # 함께 하는 분의 부탁을 하는 대화에, 켠 사람이 어디까지 허락했나를 댄다
"""

from __future__ import annotations

import pathlib
import re

import bot_job_book as K
from bot_job_book import Job
from bot_link_files import SHARED
from bot_work_words import when

LINE = "@{who} 님, 「{name}」을 함께 하려고 이 PC 의 주소를 알려 드립니다. 무슨 일인지는 {who} 님의 봇이 보여 드리고 허락을 여쭙겠습니다."
LINE_LEAD = "@{who} 님, 「{name}」은 이제부터 제가 리더를 맡아 제 PC 로 모읍니다. 따로 하실 일은 없습니다."
SHEET = "- 할 일: {what}\n- 묻지 않고 서로 주는 것: {gives}\n- 함께 하는 분: {people}\n- 기한: {until}까지"
ASK_START = ("「{name}」을 이렇게 함께 시작할까요?\n\n{sheet}\n\n「응」이면 {who} 님께도 허락을 여쭙고, 모두 「{folder}」 폴더를 함께 씁니다. 거기 둔 파일은 함께 하는 분 모두에게 갑니다. "
             "이 일로 오는 부탁은 다시 여쭙지 않고 제가 이 PC 에서 찾아 드립니다.{how}")
ASK_JOIN = ("{lead} 님이 「{name}」을 함께 하자고 하십니다.\n\n{sheet}\n\n「응」이라고 하시면\n- 위에 적힌 것은 부탁이 올 때마다 여쭙지 않고 제가 이 PC 에서 찾아 바로 드립니다\n"
            "- 「{folder}」 폴더가 하나 생기고, 거기 둔 파일은 함께 하는 분 모두가 보고 고칩니다. 나중에 {lead} 님이 다른 분을 더 모시면 그분도 봅니다. 다른 폴더는 안 보입니다\n"
            "「아니」면 함께 하지 않습니다. 하시다가 그만두시려면 「{name} 그만할래」라고 적어 주세요.{how}")
ASK_AGAIN = "「{words}」라고 하신 것을 지키겠습니다. 함께 하셔도 오가는 것은 위에 적힌 「서로 주는 것」과 「{folder}」 폴더뿐이고, 메일이나 다른 파일은 안 보입니다. 그렇게 「{name}」을 함께 할까요? 「응」이나 「아니」로 답해 주세요.{how}"
ASK_LEAD = "{lead} 님이 「{name}」의 리더를 맡아 달라고 하십니다. 맡으시면 파일과 부탁이 이 PC 를 거쳐 가니 이 PC 가 켜져 있어야 합니다. 맡으시겠어요? 「응」이나 「아니」로 답해 주세요.{how}"
ASK_OUT = "「{name}」에서 빠지실까요? 「응」이면 파일과 부탁이 더는 오가지 않고, 폴더와 파일은 그대로 남습니다.{how}"
ASK_END = "「{name}」을 끝낼까요? 「응」이면 함께 하시는 분 모두에게서 끝나고, 폴더와 파일은 그대로 남습니다.{how}"
HOW_REPLY, HOW_CALL = "\n(이 글에 답장으로 적어 주세요)", "\n(이 글에 답장으로 적어 주시거나 「{call} 응」처럼 적어 주세요)"
STARTED = "「{name}」을 시작했습니다. {who} 님께 허락을 여쭙고 있습니다."
JOINED = "「{name}」을 함께 합니다. 「{folder}」 폴더에 파일을 두시면 모두에게 갑니다."
CAME_IN = "{who} 님이 「{name}」을 함께 하십니다."
WENT_OUT, SAID_NO = "{who} 님이 「{name}」에서 빠지셨습니다.", "{who} 님은 「{name}」을 함께 하지 않겠다고 하셨습니다."
NO_WORD = "{who} 님께서 답이 없으셔서 「{name}」에 모시지 못했습니다. 다시 모시려면 말씀해 주세요."
NO_FOLDER = "「{name}」의 폴더를 이 PC 에 만들지 못해 시작하지 못했습니다. 디스크에 자리가 있는지 보시고 다시 「응」이라고 적어 주세요."
NOT_STARTED, NOT_JOINED = "「{name}」을 시작하지 않겠습니다.", "함께 하지 않겠습니다. {lead} 님께 그렇게 알렸습니다. 마음이 바뀌시면 {lead} 님께 다시 불러 달라고 하시면 됩니다."
ENDED, LEFT = "「{name}」을 끝냈습니다. 지금까지 폴더에 두신 파일을 마저 건네고 함께 하신 분들께도 알립니다. 폴더는 그대로 있습니다.", "「{name}」에서 빠졌습니다. 지금까지 폴더에 두신 파일을 마저 건네고 {lead} 님께도 알립니다. 폴더는 그대로 있습니다. 이제 이 일로 오는 부탁도 먼저 여쭙습니다."
ENDED_BY = "{lead} 님이 「{name}」을 끝내셨습니다. 폴더는 그대로 있고, 이제 이 일로 오는 부탁도 먼저 여쭙습니다."
PASSED = "「{name}」의 기한이 지나 끝냈습니다. 폴더는 그대로 있고, 이제 이 일로 오는 부탁도 먼저 여쭙습니다."
LEADS_NOW, NOT_LEADING = "「{name}」의 리더를 맡았습니다. 다른 분들께 알리고 있습니다.", "리더를 맡지 않겠습니다. {lead} 님께 그렇게 알렸습니다."
NO_LEAD = "{who} 님이 「{name}」의 리더는 맡지 않겠다고 하셨습니다. 지금처럼 제가 모읍니다."
NO_ROOM = "{names} 님과 함께 있는 채팅방이 이 PC 에서 안 보여 「{name}」의 리더를 맡지 못했습니다. 그분과 1:1 채팅을 먼저 여시면 됩니다. {lead} 님께 그렇게 알렸습니다."
CANNOT_LEAD = "{who} 님은 {names} 님과 함께 있는 채팅방이 없어 「{name}」의 리더를 맡지 못하셨습니다. 지금처럼 제가 모읍니다."
KEEPS_ON = "「{name}」을 그대로 이어 갑니다."
FAVOR_OVER = "「{name}」이 끝났거나 두 분 가운데 한 분이 빠지셔서, {who} 님이 부탁하신 것도 멈췄습니다."
FAVOR_GONE = "그분과 함께 하던 「{name}」이 끝났거나 그분이 빠지셨다. 그래도 필요하면 일의 이름 없이 부탁한다 — 그때는 그분께 먼저 여쭙는다."

EXPLAIN = "「{name}」은 여럿이 함께 하는 일입니다. 할 일: {what}\n- 다른 분께 보이는 것은 「{folder}」 폴더 하나입니다. 다른 폴더와 메일은 안 보입니다\n- 이 일에 드는 자료({gives})는 부탁이 오면 제가 이 PC 에서 찾아 드리고, 무엇을 보냈는지 알려 드립니다\n- {todo}"
TODO_ASKED = "아직 시작하지 않았고 아무것도 안 갔습니다. 함께 하시려면 「응」, 아니면 「아니」라고 적어 주세요. 하시다가 언제든 그만두실 수 있습니다"
TODO_ON = "꼭 하실 일은 없습니다. 나누실 파일이 있으면 이 PC 의 {path} 에 넣으시면 모두에게 갑니다"
BOTH = "두 분이 같은 파일을 함께 고치셔서 둘 다 두었습니다. 열어 보시고 맞는 쪽으로 합쳐 주세요.\n{lines}"
BOTH_ONE = "- 「{rel}」 — {who} 님이 고치신 것은 「{beside}」에 있습니다"
JOSA = re.compile(r"(?<=[가-힣]」)(을|은|이)(?=[ ,])")      # 틀에는 받침이 있을 때의 꼴로 적는다
NO_END = {"을": "를", "은": "는", "이": "가"}

LACKING = "「{name}」을 함께 시작하지 못했습니다. 한 장에 {why} 칸이 비었거나 틀렸습니다."
NO_NAMES = "「{name}」을 함께 시작하지 못했습니다. 함께 하실 분을 모릅니다.{why}"
CANNOT_CALL = "{who} 님은 모시지 못합니다. {why}"
WILL_CALL, WILL_LEAD = "{who} 님께도 「{name}」을 함께 하실지 여쭙겠습니다.", "{who} 님께 「{name}」의 리더를 맡아 주실지 여쭙겠습니다. 받아들이시면 바뀝니다."
ONLY_LEADER = "「{name}」의 리더는 {lead} 님입니다. 사람을 더 모시거나 리더를 바꾸는 것은 {lead} 님이 하실 수 있습니다."
AS_AGREED = "「{name}」은 이미 함께 하고 있습니다. 할 일과 기한은 모두 허락하신 그대로라 바꾸지 않았습니다."
NO_JOB = "「{name}」이라는 이름으로 함께 하는 일이 없습니다."

NAME = "「{name}」 — {people} 님과 폴더를 같이 쓰는 공동 업무"      # 「함께 하는 일」은 뜻을 가르는 글(``owner-sense.md``)에서 그 방의 대화를 이른다
STATE_ASKED = {K.JOIN: "함께 할지 허락을 기다린다", K.LEAD: "리더를 맡을지 허락을 기다린다", K.END: "이 일을 그만할지 답을 기다린다"}
STATE_ON = "함께 하는 중이다. 이 일의 이름을 대거나 이 일의 글에 답장으로 그만하자고 했을 때만 멈춤이다. 파일이나 부탁 하나를 두고 한 말은 이 일의 것이 아니다"
WAITS = "「{name}」은 함께 하실지 답을 기다리는 중입니다. 아직 아무것도 오가지 않았습니다."
SO_FAR = "「{name}」은 {until}까지 함께 합니다.\n{people}\n{moved}{held}\n{files}"
IN_FOLDER, MORE_FILES, FILES_SAID = "「{folder}」 폴더에 있는 것: {names}{more}", " 외 {n}개", 7
IS_IN, IS_ASKED, IS_LEADER = "함께 하는 중", "답을 기다리는 중", "리더"
MOVED, NOT_MOVED = "파일은 {at}에 마지막으로 오갔습니다.", "아직 오간 파일이 없습니다."
HELD = " 이 PC 에 아직 새것으로 못 놓은 파일이 {n}개 있습니다. 열어 두신 것이면 닫으실 때 바뀝니다. 아니면 이름이 너무 길거나 디스크에 자리가 없는 것입니다."

KNOWN = """(프로그램이 붙인 줄이다. 사용자가 다른 분들과 함께 하는 일이 있다. 아래의 말이 그 일을 두고 한 말일 때만 쓴다.
{lines}
- 폴더에 둔 파일은 함께 하는 분 모두에게 저절로 가고 그분들이 고친 것도 저절로 온다. 따로 보내지 않는다. 그 일의 결과물은 거기 둔다. 「이름 (○○ 님 판)」은 둘이 함께 고쳐 따로 남은 것이다.
- 들어온 분께 그 일에 드는 것을 부탁할 때는 「[부탁 <이름> · <일 이름>]」으로 적는다. 다시 허락을 안 여쭙고 바로 간다. 「서로 주는 것」 밖의 것은 일 이름 없이 「[부탁 <이름>]」으로 적는다.
- 사람을 더 모시거나 리더를 바꾸자고 하면 「[함께 <일 이름>]」 줄 아래에 「누구와: <새로 모실 분>」이나 「리더: <이름>」만 적는다. 끝내거나 빠지자고 하면 「[함께 끝내기 <일 이름>]」만 적은 줄을 둔다.)"""
KNOWN_ONE = "「{name}」 — 할 일: {what} / 서로 주는 것: {gives} / 기한: {until} / 리더: {lead} / 함께 하는 분: {people} / 폴더: {folder}"
SCOPE = ("사용자는 {who} 님과 「{name}」을 함께 하기로 하면서 아래의 것은 묻지 않고 주라고 미리 허락했고, 이 부탁은 아직 못 봤다. "
         "허락한 범위 — 할 일: {what} / 서로 주는 것: {gives}{extra}. 부탁이 이 범위를 조금이라도 넘거나 드는지 갈리면 하지 말고, 무엇을 부탁받았는지 적어 「[여쭙기]」로 사용자에게 먼저 여쭙는다. "
         "함께 쓰는 폴더는 {folder} 다. 모두에게 줄 결과물은 거기 둔다.")
EXTRA = " / 사용자가 붙인 조건: {words}"
ME = "나(사용자)"


def _people(job: Job) -> str:
    return " · ".join([*([] if job.leads else [f"{job.lead[1]}(리더)"]), *(who for account, who, _ in _others(job))])


def _others(job: Job) -> list[list]:
    """나와 리더를 뺀 분들 — 아직 줄을 안 세운 분까지."""
    return [x for x in [*job.people, *job.wants] if x[0] != job.lead[0]]


def _day(until: str) -> str:
    _, month, day = until.split("-")
    return f"{int(month)}월 {int(day)}일"


def folder(job: Job) -> str:
    """사람에게 말하는 폴더 — 작업 폴더 아래의 자리다."""
    return f"{SHARED}\\{pathlib.PurePath(job.folder).name or job.name}"


def ask(job: Job, call: str) -> str:
    how = HOW_CALL.format(call=call) if call else HOW_REPLY
    if job.question == K.JOIN and job.extra:
        return ASK_AGAIN.format(words=" ".join(job.extra), name=job.name, folder=folder(job), how=how)
    sheet = SHEET.format(what=job.sheet["what"], gives=job.sheet["gives"], people=_people(job), until=_day(job.sheet["until"]))
    text = {K.LEAD: ASK_LEAD, K.END: ASK_END if job.leads else ASK_OUT}.get(job.question) or (ASK_START if job.leads else ASK_JOIN)
    return text.format(name=job.name, lead=job.lead[1], sheet=sheet, who=names(job.wants), folder=folder(job), how=how)


def names(people: list[list]) -> str:
    return " · ".join(who for _, who, *_ in people)


def progress(job: Job, held: int) -> str:
    if not job.live:
        return WAITS.format(name=job.name)
    rows = [*([] if job.leads else [f"- {job.lead[1]} 님: {IS_LEADER}"]), *(f"- {who} 님: {IS_IN if joined else IS_ASKED}" for _, who, joined in _others(job))]
    return SO_FAR.format(name=job.name, until=_day(job.sheet["until"]), people="\n".join(rows), moved=MOVED.format(at=when(job.moved)) if job.moved else NOT_MOVED, held=HELD.format(n=held) if held else "", files=_there(job)).rstrip()


def _there(job: Job) -> str:
    """폴더에 있는 파일 — 나중에 고친 것부터."""
    names = [rel for rel, *_ in sorted(job.have.values(), key=lambda x: -x[2])]
    return IN_FOLDER.format(folder=folder(job), names=" · ".join(names[:FILES_SAID]), more=MORE_FILES.format(n=len(names) - FILES_SAID) if len(names) > FILES_SAID else "") if names else ""


def explain(job: Job) -> str:
    return EXPLAIN.format(name=job.name, what=_flat(job.sheet["what"]), gives=_flat(job.sheet["gives"]), folder=folder(job), todo=TODO_ON.format(path=job.folder) if job.live else TODO_ASKED)


def both(them: list[tuple[str, str, str]]) -> str:
    return BOTH.format(lines="\n".join(BOTH_ONE.format(rel=rel, who=who, beside=beside) for rel, who, beside in them))


def joined(text: str) -> str:
    return JOSA.sub(lambda m: m[1] if (ord(text[m.start() - 2]) - ord("가")) % 28 else NO_END[m[1]], text)


def known(jobs: list[Job]) -> str:
    return KNOWN.format(lines="\n".join("- " + KNOWN_ONE.format(name=x.name, what=_flat(x.sheet["what"]), gives=_flat(x.sheet["gives"]), until=x.sheet["until"], lead=ME if x.leads else x.lead[1], folder=x.folder,
                                                               people=" · ".join(f"{who}({IS_IN if joined else IS_ASKED})" for _, who, joined in _others(x)) or "없음") for x in jobs)) if jobs else ""


def scope(job: Job, who: str) -> str:
    return SCOPE.format(who=who, name=job.name, what=_flat(job.sheet["what"]), gives=_flat(job.sheet["gives"]), folder=job.folder, extra=EXTRA.format(words=_flat(" ".join(job.extra))) if job.extra else "")


def _flat(words: str) -> str:
    return " ".join(words.split())
