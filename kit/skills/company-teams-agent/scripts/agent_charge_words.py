"""맡은 일을 챙기며 켠 사람에게 하는 말과, 챙기는 AI 에게 자리와 이번 차례가 온 까닭을 대는 말. 파일도 망도 안 쓴다.

부르는 꼴::

    text = leave(sheet, who, room, first, files, skills, speaks, bots, minutes)      # 허락 한 장 — ``first`` · ``files`` 는 처음 보낼 글과 붙일 파일의 이름, ``skills`` 는 이 PC 에서 열리는 스킬, ``speaks`` 는 누구의 이름으로 올라가나, ``bots`` 는 에이전트끼리 할 일인가, ``minutes`` 는 그 에이전트를 기다리는 끝
    note = job(charge_sheet, who, name, room, lines, files)      # 켠 사람이 하라고 하신 일을 업무 대화에 넘길 때 그 앞에 붙이는 글 — ``name`` 은 결과를 돌려줄 때 적을 이름, ``files`` 는 상대가 붙인 파일이 든 글의 자리
    slots = clerk_seat(sheet, open_issues)      # ``seat.md`` 의 「맡은 일」 자리에서 전용 에이전트의 일이 채울 자리 — 비서의 것은 ``ERRAND`` 다
"""

from __future__ import annotations

import datetime

from agent_charge_sheet import NAMES, REPLIED, SKILLS, Sheet
from agent_issue import SHOWN
from agent_skills import SETUP
from agent_words import DAYS

ASKING = "맡기실 일을 한 장으로 적어 {home}에 올렸습니다. 거기서 「응」이라고 하시면 시작합니다."
CANNOT = "{who} 님께 할 일을 맡지 못했습니다. {why}"
LACKING = "한 장에 빠진 것이 있습니다: {why}. 그것을 알려 주시면 다시 적겠습니다."
BUSY_ROOM = "{room}에서 이미 챙기는 일이 있습니다. 그 일에 더하거나 고치실 것이면 {home}에 그대로 적어 주세요. 다른 일이면 그 일을 「그만」이라고 멈추신 뒤에 맡겨 주세요."
TOO_LONG = "처음 보낼 글이 너무 깁니다. {most}자 안으로 줄이거나 긴 것은 파일로 붙이면 됩니다."
NO_FILE = "붙일 파일을 보낼 수 없습니다: {why}"
ROOM_OFF = "{room}에는 에이전트가 꺼져 있습니다. 켜고 다시 맡겨 주세요."

LEAVE = """이 일을 맡아도 될까요?

- 할 일: {job}
- 상대: {who} 님 ({room})
- 언제까지: {until}. 넘으면 어디까지 됐는지 알려 드리고 멈춥니다{rows}{bots}{practice}

처음 보낼 글{files}
{first}

「응」이면 {starts}, 「아니」면 하지 않습니다. 고칠 것은 그대로 적어 주시면 고쳐서 다시 보여 드립니다."""
BOTS = "\n- 에이전트끼리: 그분도 에이전트를 켜 두셔서, 그분이 허락하시면 에이전트끼리 주고받습니다. {minutes}분 안에 안 이어지면 아래 글을 그분께 바로 보냅니다. 처음부터 그분께 바로 보내려면 그렇게 적어 주세요"
FILES_TOO = " (붙일 파일: {names})"
CLOSED = "이것은 에이전트가 열 수 없어 거기 있는 것을 물으시면 여쭙겠습니다: {names}"
PRACTICE = "\n- 연습: 방에는 아무것도 올리지 않습니다. 「지금이라면 이렇게 말했을 것」만 여기에 보여 드립니다"
STARTS, STARTS_LATER, STARTS_PRACTICE = "바로 이 글을 보내고", "그때 이 글을 보내고", "그 방의 말을 듣기 시작하고"
AS_OWNER = "본인 이름(글 앞에 {alias} 표). 에이전트의 이름으로 말하게 하시려면 PC 의 AI 에게 「에이전트 이름과 아이콘 붙여 줘」라고 하신 뒤 맡겨 주세요"      # 아직 등록하지 않은 에이전트의 글
JOINS = "{alias}. 이 방에 아직 없어, 먼저 들어간 뒤에 보냅니다. 방에는 에이전트가 추가됐다는 알림이 섭니다"
NOT_IN = "{who} 님 방에 제 이름으로 들어가지 못해 아직 말을 걸지 않았습니다(까닭: {why}). 새로 연 방이면 {who} 님께 한 줄 먼저 적어 주시면 됩니다. 아래 한 장에 「응」이라고 하시면 다시 해 봅니다."
NAMELESS = "저를 켜신 분"
NOTHING = "없음"

STARTED = "{who} 님께 보냈습니다. 답이 오면 제가 챙기고, 정하실 것이 생기면 여기로 여쭙겠습니다. 그만두시려면 이 글에 「그만」이라고 답장해 주세요."
STARTED_BOTS = "{who} 님의 에이전트에게 말을 걸었습니다. 그분이 허락하시면 에이전트끼리 이어 가고, 정하실 것이 생기면 여기로 여쭙겠습니다. 그만두시려면 「그만」이라고 적어 주세요."
TO_BOT = "{who} 님의 에이전트가 되물어 이렇게 답했습니다.\n\n{text}"
REWORDED = "{who} 님이 아직 허락하시기 전이라, 말씀하신 것을 더해 다시 부탁드렸습니다.\n\n{text}"
FROM_BOT = "{who} 님의 에이전트가 파일을 보냈습니다.\n{files}"
STARTED_PRACTICE = "연습을 시작했습니다. {room}의 말을 들으며, 제 차례가 오면 하려던 말을 여기에 보여 드리겠습니다. 이 글에 「실제로 해」라고 답장하시면 처음 글부터 보내고, 「그만」이면 멈춥니다."
NOT_SENT = "{who} 님께 글을 보내지 못했습니다. 그 글은 이것입니다.\n\n{text}\n\n일은 멈췄습니다. 다시 하시려면 새로 맡겨 주세요."
NOT_SURE = "{who} 님께 보낸 글이 갔는지 확인하지 못했습니다. {room}을 한 번 봐 주세요. 안 보이면 이 글에 답장으로 알려 주시면 다시 보내겠습니다."
WOULD_SAY = "(연습) {room}에 지금이라면 이렇게 말했을 것입니다.\n\n{text}"
ASK = "{who} 님과 하는 일로 여쭙니다.\n\n{text}"
TELL = "{who} 님과 하는 일을 알려 드립니다.\n\n{text}"
MAY_DO = "이 일을 제가 해도 될까요? 내보내기 전에 한 번 더 보여 드립니다.\n\n{job}"
WOULD_DO = "(연습) 지금이라면 이 일을 했을 것입니다.\n\n{job}"
NOT_HANDED = "{who} 님과 하는 일로 하라고 하신 것을 PC 의 AI 에게 넘기지 못했습니다. 에이전트를 켜 두셨는지 확인해 주시고, 이 글에 「다시 해 줘」라고 답장해 주세요."
NOT_ATTACHED = "{who} 님께 드릴 파일을 붙이지 못했습니다. {why}. 글만 보내니 파일은 직접 붙여 주세요."
NO_CHARGE = "{who} 님과 하는 일을 찾지 못해 그분께 알리지 않았습니다. 이미 끝났으면 알리실 말을 새로 맡겨 주세요."
REPORTED = "{who} 님께 알립니다: {text}"
WITH = " (붙이는 파일: {names})"
IN_LINE = "{who} 님과 하는 일로 하라고 하신 것은 받아 두었습니다. PC 의 AI 가 앞의 일을 마치거나 여쭌 것에 답하시면 바로 이어서 합니다."
LOST = "{who} 님과 하는 일로 PC 의 AI 에게 넘긴 것이 끝났다는 말 없이 멈췄습니다. 이어서 하시려면 이 글에 「다시 해 줘」라고 답장해 주세요."
HERE = "말씀하신 파일입니다."
DONE = "{who} 님과 하던 일을 마쳤습니다.\n\n{text}"
EXPIRED = "{who} 님과 하던 일의 기한이 지나 멈췄습니다. 이어서 챙기려면 새로 맡겨 주세요.\n\n{text}"
STOPPED = "{who} 님과 하던 일을 멈췄습니다. 이제 {room}에서 말하지 않습니다."
STOPPED_CASE = "{who} 님과 하던 일만 멈췄습니다. 새로 말을 거시면 다시 답합니다. 에이전트를 쉬게 하시려면 「!{alias} 그만」이라고 적어 주세요."
STOPPED_OFF = "{room}의 에이전트가 꺼져 {who} 님과 하던 일을 멈췄습니다."
NAME, NAME_CLERK = "{who} 님께 부탁 — {job}", "「{alias}」 에이전트 — {job}"
WAITS_SEND = "허락을 받았고 {at} 보낸다(아직 아무것도 안 보냈다)"
WAITS_LEAVE, IS_TALKING, WAITS_WORD = "허락을 기다린다(아직 아무것도 안 보냈다)", "답을 기다리거나 주고받는 중이다", "켠 사람에게 여쭌 것의 답을 기다린다"
WENT, SPOKE, NOT_SPOKE = "{at}에 말을 걸었고 {last}. ", "마지막 답장은 {at}에 왔다", "아직 답장이 없다"
AT_WORK = "켠 사람이 하라고 한 것을 1:1 방의 대화가 하고 있다. 그 대화가 묻거나 보인 것에 하는 말은 이 일의 것이 아니다"
DESK_WORKS = "하라고 하신 일은 PC 의 AI 에게 넘겨 두었고, 끝났다는 말은 아직 없습니다."
IS_CLOSING, IS_DONE, IN_PRACTICE, AT_DESK, AT_REST = "다 되어 인사까지 했고, 상대가 더 묻는지 하루 동안 듣는다", "끝났다", "연습", "방에서 답하고 있다", "쉬고 있다"
IS_DONE_SO = "할 일은 다 되었고, 더 물으시는 것이 있나 듣고 있습니다."
NOT_SENT_YET = "{who} 님께는 아직 아무것도 보내지 않았습니다. 위의 한 장에 「응」이라고 하시면 처음 글을 보냅니다."
AMENDED = "{who} 님과 하는 일을 말씀대로 고쳤습니다.\n{rows}"
GOES_AT = "{who} 님께는 {at}에 보냅니다. 그 전에 그만두시려면 「그만」이라고 적어 주세요."
GOES_SOON = "허락하신 대로 {who} 님께 곧 보냅니다."
SENT_AT, BY_BOT = "{who} 님께 {at}에 말을 걸었습니다{how}.", "(그분의 에이전트와 주고받는 중입니다)"
IN_PRACTICE_SO, NO_WORD = "연습 중이라 방에는 아무것도 보내지 않았습니다.", "아직 답이 없으십니다."
LAST_WORD, I_WAIT = "마지막 말씀은 {at}의 {words}입니다.", "제가 여쭌 것에 답을 주시면 이어 가겠습니다."
CLERK_HOW = "「{alias}」에는 「!{alias} 그만」이나 「!{alias} 실제로 해」라고 적어 주세요. 하는 일을 바꾸시거나 어디까지 했는지 보시려면 PC 의 AI 에게 말씀하시면 됩니다."
BY_REPLY = "\n\n답은 이 글에 답장으로 적어 주세요."
NOT_BEGUN = "허락을 받지 못한 채 기한이 지나 {who} 님께 할 일을 시작하지 않았습니다. 하시려면 새로 맡겨 주세요."
REFUSED = "하지 않겠습니다. {who} 님께는 아무것도 보내지 않았습니다."
IS_OVER = "이미 끝난 일입니다. 더 하실 것이 있으면 새로 맡겨 주세요."
MANY = "{who} 님과 이 일로 글이 {n}번 오갔는데 아직 끝나지 않았습니다. 계속할까요? 어떻게 하면 좋을지 적어 주셔도 됩니다."
AI_FAILED = "{who} 님과 하는 일에 답을 짓지 못했습니다. {why}. 잠시 뒤에 다시 해 보겠습니다. 급하시면 {room}에 직접 답해 주세요."
NOT_REVISED = "말씀대로 고치지 못했습니다. {why}. 한 번 더 적어 주세요."

RESTING = "「{alias}」은 쉬고 있어 방에서 듣지도 말하지도 않습니다. 다시 시키시려면 PC 의 AI 에게 「{alias} 다시 켜 줘」라고 하시면 됩니다."
RESTS = "「{alias}」을 쉬게 했습니다. 이제 방에서 듣지도 말하지도 않습니다. 다시 시키시려면 PC 의 AI 에게 「{alias} 다시 켜 줘」라고 하시면 됩니다."
FOR_REAL = "「{alias}」의 연습을 마쳤습니다. 지금부터 오는 말에는 방에서 바로 답합니다."
FILED = "「{alias}」이 {who} 님의 말로 {repo} 에 {how}.\n\n{text}"
WOULD_FILE = "(연습) {repo} 에 지금이라면 이슈를 이렇게 {how}.\n\n{text}"
OPENED, ADDED = "이슈를 올렸습니다(#{n})", "이슈 #{n} 에 덧붙였습니다"
WOULD_OPEN, WOULD_ADD = "올렸을 것입니다", "#{n} 에 덧붙였을 것입니다"
NOT_FILED = "「{alias}」이 {who} 님의 말을 {repo} 에 이슈로 올리지 못했습니다. {why}. 잠시 뒤에 다시 해 보겠습니다."
MAYBE_FILED = "「{alias}」이 {who} 님의 말을 {repo} 에 이슈로 올리다 끊겼습니다. 올라갔는지 저장소에서 한 번 봐 주세요. 없으면 이 글에 답장으로 알려 주시면 다시 올리겠습니다."

# 챙기는 AI 에게 — 이번 차례가 온 까닭
CAME = "[새 글]이 섰다. 네게 한 말이거나 맡은 일이 거기서 풀리거나 막히면 답하고, 아니면 가만히 있는다."
CALLED = "상대가 너를 불렀다. [새 글]에 답한다."
OWNER_SAID = "켠 사람이 [새 말]을 했다. 상대에게 전하라는 말이나 여쭌 것의 답이면 방에 전하고 일을 잇는다. 네게 한 말이면 「[알리기]」로 답한다."
MAY_AMEND = (" 이 일의 기한 · 자료 · 알아서 할 것이 달라지는 말이면 「[한 장 고치기]」만 적은 줄 아래에 달라진 칸만 「기한: 2027-01-05」 꼴로 적는다. 고칠 수 있는 칸: {names}. 자료에 적을 수 있는 이름: {skills}")
AMENDED_SO = "켠 사람이 [새 말]을 했고, 한 장은 그 말대로 이미 고쳤다. 고친 한 장으로 일을 잇는다. 방에 할 말이 없으면 가만히 있는다."
BOT_SAID = "상대의 에이전트가 「켠 사람과 오간 말」의 끝에 [새 말]을 보냈다. 되물은 것이면 방에 할 말의 자리에 적은 답이 그 에이전트에게 간다. 네가 정할 수 없는 것이면 켠 사람에게 여쭙는다. 「끝」에 적힌 것이 됐으면 맺는다: 이때 방에 할 말은 {who} 님이 직접 읽으신다. 거절했거나 못 끝냈으면 방에 할 말은 비우고, {who} 님께 직접 부탁드려 볼지 켠 사람에게 여쭙는다."
DESK_SAID = "업무 대화에 시킨 일의 결과가 「켠 사람과 오간 말」의 끝에 [새 말]로 왔다. 켠 사람도 보았다. 상대가 기다리는 것이면 방에 알린다. 결과의 「[파일 …]」 줄을 방에 할 말에 그대로 적으면 파일이 붙는다. 상대가 할 것이 남았으면 맺지 않고 기다린다."
SILENT = "마지막 글 뒤로 며칠째 말이 없다. 상대의 답을 기다리는 참이면 한 번 챙겨 묻고, 아니면 가만히 있는다."
LATE = "맡은 기한이 지났다. 어디까지 됐고 무엇이 남았는지 「[알리기]」로 켠 사람에게만 알린다."
FIXED = "네가 올린 이슈 #{n} 이 닫혔다. 상대에게 처음 하신 말씀이 어떻게 됐는지 알린다.\n\n[닫은 글]\n{text}\n[닫은 글 끝]"
NO_CLOSING = "(적은 글이 없다)"
CLOSING = " 너는 이미 다 됐다고 보고 인사까지 했다. 새 물음이나 아직 안 됐다는 말에만 답하고, 그 밖에는 방에 할 말을 비운다. 답했든 안 했든 여전히 다 된 것이면 「[끝]」을 다시 적는다."


def day(until: str) -> str:
    when = datetime.date.fromisoformat(until)
    return f"{when.month}월 {when.day}일({DAYS[when.weekday()]})"


ERRAND = {"setup": f"look 의 {SETUP} ", "role": "너를 켠 사람이 아래의 일을 맡겼고, 너는 그 일을 끝까지 챙긴다.", "can": "읽고 말하는 것만", "more": "",
          "over": "- [끝] 「끝」에 적힌 것이 됐거나 더 할 것이 없다. 방에는 감사 인사, 이 줄 아래에는 켠 사람에게 할 보고."}
CLERK = {"role": "너를 켠 사람이 아래의 일을 하라고 너를 이 방에 세웠다. 지금은 방 사람 가운데 상대 한 분의 말만 챙긴다. 다른 분의 말에는 따로 답한다.",
         "can": "읽고 말하는 것만", "over": "- [끝] 상대의 용건이 다 풀렸다. 방에는 「다 되면」대로, 이 줄 아래에는 무엇을 어떻게 했는지 한 줄."}
CLERK_SETUP = "켠 사람이 「하는 일」을 시키려고 만든 에이전트고, 켠 사람의 PC 가 꺼져 있으면 켜진 뒤에 답한다."
CAN_FILE = "읽고 말하는 것과 {repo} 저장소에 이슈를 올리는 것만"
FILES = """- [이슈 올리기] 이슈로 남길 말. 첫 줄에 제목, 그다음부터 본문. 한 문제에 이슈 하나다
- [이슈 덧붙이기 번호] 아래에 같은 문제가 이미 있을 때 새로 알게 된 것
- 이슈에는 사람 이름 · 연락처 · 비밀 키를 옮기지 않는다. 번호는 올린 뒤에 생겨 방에 할 말에는 못 적는다

[{repo} 에 열려 있는 이슈]
{rows}
[이슈 끝]
"""
MORE_ISSUES = f"- 이슈는 나중에 올라온 {SHOWN} 개까지만 보인다. 같은 문제가 그 앞에 있을 수 있으니 「이미 있나」를 물으면 여기 보이는 데까지만 답한다\n"

JOB = """(사용자가 {who} 님과 할 일을 에이전트에게 맡겨 두었고, 그 에이전트가 여쭌 일을 방금 하라고 했다. 할 일은 맨 끝에 있다. 그 방의 말은 에이전트가 챙긴다.
- 사용자는 네가 지은 글이나 값을 아직 못 봤다. 밖으로 나가거나 남는 일은 먼저 보이고 확인받는다.
- 다 됐거나 하지 않기로 했으면 그때의 답 끝에 「[전하기 {name}]」만 적은 줄을 두고, 그 아래에 무엇을 어떻게 했는지 적는다. 에이전트가 그것을 보고 {who} 님께 알린다. {who} 님께 줄 파일도 그 아래에 파일 줄로 둔다.)

[맡은 일 — {room}]
{sheet}
[맡은 일 끝]

[방의 글]
{lines}
[방의 글 끝]{files}"""


def job(sheet: str, who: str, name: str, room: str, lines: str, files: list[str]) -> str:
    return JOB.format(who=who, name=name, room=room, sheet=sheet, lines=lines or "(없다)", files="".join(f"\n{x}" for x in files))


def clerk_seat(sheet: Sheet, open_issues: list[tuple[int, str]]) -> dict[str, str]:
    files = {"can": CAN_FILE.format(repo=sheet.repo), "more": FILES.format(repo=sheet.repo, rows="\n".join(f"#{n} {title}" for n, title in open_issues) or "(없다)") + (MORE_ISSUES if len(open_issues) >= SHOWN else "")} if sheet.repo else {"more": ""}
    return {**CLERK, "setup": CLERK_SETUP, **files}


def at(send: str) -> str:
    """「2027-01-05 13:00」 → 「1월 5일(화) 13:00」."""
    return f"{day(send[:10])} {send[11:]}"


def labels(skills: list[str]) -> str:
    return " · ".join(SKILLS.get(name, name) for name in skills)


def amended(who: str, old: Sheet, new: Sheet, opens: set[str]) -> str:
    """고친 칸을 알리는 말 — 달라진 것이 없으면 ""."""
    rows = [f"- {NAMES[key]}: {day(value) if key == 'until' else _to_open(value, opens) if key == 'skills' else value or NOTHING}"
            for key, value in new._asdict().items() if value != getattr(old, key)]
    return AMENDED.format(who=who, rows="\n".join(rows)) if rows else ""


def _to_open(skills: tuple[str, ...], opens: set[str]) -> str:
    """열어 볼 자료 — 적었지만 이 PC 의 에이전트에 안 열리는 것도 그렇다고 댄다."""
    shut = [name for name in skills if name not in opens]
    return ". ".join(filter(None, (labels([name for name in skills if name in opens]) or NOTHING, CLOSED.format(names=labels(shut)) if shut else "")))


def leave(sheet: Sheet, who: str, room: str, first: str, files: list[str], opens: set[str], speaks: str, bots: bool, minutes: int) -> str:
    """늘 같은 것은 안 적는다 — 이 일에서만 다른 칸이 눈에 띄게."""
    rows = (("끝", sheet.goal if sheet.goal != REPLIED else ""), ("알아서 할 것", sheet.free), ("먼저 여쭐 것", sheet.ask), ("아는 것", sheet.facts),
            ("새 채팅을 열 주소", sheet.mail), ("열어 볼 자료", _to_open(sheet.skills, opens) if sheet.skills else ""), ("올라가는 이름", speaks), ("보낼 때", at(sheet.send) if sheet.send else ""))
    return LEAVE.format(job=sheet.job, who=who, room=room, until=day(sheet.until), rows="".join(f"\n- {name}: {value}" for name, value in rows if value),
                        first=first, files=FILES_TOO.format(names=" · ".join(files)) if files else "", bots=BOTS.format(minutes=minutes) if bots else "",
                        practice=PRACTICE if sheet.practice else "", starts=STARTS_PRACTICE if sheet.practice else STARTS_LATER if sheet.send else STARTS)
