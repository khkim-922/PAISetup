"""채팅 모드의 AI 에게 하는 말 — 대화를 열 때 한 번 싣는 소개 글(무엇에 스스로 답하고 무엇을 업무 모드로 넘기나)과, 물음마다 앞에 붙는 한 줄. 소개 글은 ``seat.md`` 의 「채팅」 자리다 — 자료를 읽는 법 · 켜고 쓰는 법은 물음이 부를 때 ``look`` 이 낸다.

부르는 꼴::

    text = intro("똑똑이", mine, shared, everyone)   # 대화의 머리 — 별명 · 스킬 · 켠 사람이 정한 글(``mine``) · 켠 사람이 아닌 이의 물음인가(``shared``) · 누구나 부르는
                                             # 방인가(``everyone``)가 같으면 늘 같은 글이다
    text = asked("오늘 서울 날씨?", who, rule, working) # 물음 하나 — 지금 때 · 만든 이를 부를 말 · 그 방에서 늘 지킬 것 · 업무 모드인가를 앞에 붙인다

때 · 만든 이의 말 · 업무 모드의 지금은 물음 쪽에만 싣는다 — 머리에 두면 물을 때마다 머리가 달라져 모델이 앞 대화를 캐시에서 못 읽는다. 늘 지킬 것도 그렇다 — 머리에
두면 방에서 바꾸는 순간 새 대화가 열려 앞말을 잊는다.
"""

from __future__ import annotations

import random
import time

import agent_skills as S
import agent_wish as N
from agent_marks import ALL, EARLIER
from agent_seat import CHAT, at, styled

MAKER_NAME, MAKER_COMPANY = "김균한", "포스코퓨처엠"     # 이 스킬을 만든 사람 — 누가 켠 에이전트든 같다
MAKER = f"{MAKER_NAME} 님"
MAKER_CHAT = "https://teams.microsoft.com/l/chat/0/0?users=kh.kim%40poscofuturem.com"      # 누르면 만든 사람과의 Teams 채팅이 열린다
# 에이전트 앱 카드의 「만든 사람」(manifest 의 developer) — manifest 는 세 주소 다 https 를 받고, 카드를 본 사람이 물을 곳은 만든 사람이다
MAKER_CARD = {"name": f"{MAKER_NAME} ({MAKER_COMPANY})", "websiteUrl": MAKER_CHAT, "privacyUrl": MAKER_CHAT, "termsOfUseUrl": MAKER_CHAT}
CHEERS = ("위대한", "잘생긴", "멋져버린", "핸섬", "천재", "멋쟁이", "금손", "아이디어 뱅크", "친절왕", "센스쟁이", "열정맨", "미소 천사", "해결사", "긍정왕", "인기 만점", "든든한", "재치 만점")
OWN_WORD = "네가 지을 말"    # 목록의 말 대신 이 표가 가면 모델이 그 자리에서 짓는다
OWN_SHARE = 1 / 3
DAYS = "월화수목금토일"

JOB = "[일감]"               # 켠 사람의 말이 일감이면 가벼운 답이 답 대신 적는 표지 — 프로그램이 친 말 그대로를 정식 대화에 넘긴다
BOOK = ("- 회의실 넣기: 회의실 손의 preview 로 예약안을 짓고(참석자는 주소록 찾기의 메일 주소를 --to 로), 방에 날짜 · 시각 · 회의실 · 제목 · 참석자를 보인 뒤 "
        "묻는 이가 그 예약안에 「네」라고 하면 같은 값과 받은 key 로 book 을 부른다. 예약은 켠 사람의 이름으로 올라가고 참석자에게 회의 안내 메일이 간다고 예약안에 적는다. "
        "고치기 · 취소는 네 도구에 없다\n")
CHAT_HANDS = {      # 켠 사람의 물음에 채팅 모드가 스스로 여는 스킬 → 거기서 못 하는 것. 설명에는 못 하는 일까지 적혀 있어, 대 주지 않으면 하려 들다 막힌다
    "company-approval": f"여기서는 보기만 된다. 쓰기 · 올리기면 {JOB}",
    "company-board": f"여기서는 글자로 된 글 보기만 된다. 식단처럼 그림으로 된 글 · 첨부 · 글쓰기면 {JOB}",
    "company-calendar": f"여기서는 보기만 된다. 넣기 · 고치기 · 지우기면 {JOB}",
    "company-directory": "",
    "company-meeting-room": f"여기서는 보기와 새 예약만 된다. 고치기 · 취소면 {JOB}",
    "company-regulation": ""}
OWNERS = (f"- 그 밖의 일은 다 업무 대화의 몫이다. 답 대신 「{JOB}」만 적는다. 이 PC 의 스킬을 다 쓰는 업무 대화가 이어받아 한다: 무엇을 해 달라는 말 · 보내기 · 고치기 · 만들기 · 파일이나 첨부가 드는 일 · 여러 자료를 엮거나 따지는 일 · 다른 분께 부탁하기 · "
          "PC 에 시켜 둔 일(앞에 오간 글에 없는 「아까 시킨 거」)을 묻거나 잇거나 거기에 말 전하기 · 아래 스킬의 일 · 여기 없는 회사 일. "
          f"갈리면 넘긴다. 넘기기 전에 되묻거나 메일 · 방의 글에서 대신 찾지 않는다. 네가 찾다가 못 찾았거나 막혀도 모른다고 하지 말고 「{JOB}」이다\n{{rest}}\n")
OTHERS = ("- 네 도구가 못 하는 일(보내기 · 고치기 · 취소 · 아래 스킬의 일)이면 모른다 · 못 한다고만 하지 말고, 너를 켠 분이 너에게 시키시면 할 수 있다고 알린다. "
          "그 일의 읽기로 되는 몫(빈 회의실 · 예약 현황 · 사람 찾기)은 먼저 해 드린다\n{rest}\n")
MINE_ASKER = "묻는 이는 너를 켠 사람이다."
OTHERS_ASKER = "묻는 이는 너를 켠 사람이 아니라 같은 방 사람이다. 켠 사람의 메일 · 결재 · 일정 · 문서는 안 열린다."
AT_WORK = "\n(이 방은 지금 업무 모드가 켜져 켠 사람이 시킨 일을 맡고 있다. 업무 모드는 너와 따로 도는 같은 이름의 AI 라 회사 일을 다 한다 — 방의 [업무 모드] 글이 그 일이다. 그 일을 이어받지 말고, 그 일을 물으면 업무 모드가 하는 중이라 곧 그쪽에서 답이 온다고 한다. 네 도구로 못 한다는 말을 업무 모드의 한계로 말하지 않는다)"
ASKED = "(지금 {now} · 만든 이 \"{cheer}\" {maker}{who}){rule}{work}\n\n{prompt}"
RULE = "\n(이 방에서 늘 지킬 것: {rule})"


def intro(alias: str, mine: str = "", shared: bool = False, everyone: bool = False) -> str:
    """대화의 머리 글 — 켠 사람이 정한 글은 끝에 붙는다."""
    all_said, opens = S.described(), S.readable(shared)
    hands = {name: what for name, what in all_said.items() if name in opens and (shared or name in CHAT_HANDS)}
    rest = {name: what for name, what in (S.said() if shared else all_said).items() if name not in hands}
    lines = hands if shared else {name: " → ".join(filter(None, (what, CHAT_HANDS[name]))) for name, what in hands.items()}
    more = BOOK + (OTHERS if shared else OWNERS).replace("{rest}", _rows(rest)) + (N.HOW_OTHERS if shared else N.how(everyone))
    return at(CHAT, alias=alias, asker=OTHERS_ASKER if shared else MINE_ASKER, hands=_rows(lines), more=more, setup=S.SETUP, own=OWN_WORD, earlier=EARLIER, all=ALL) + styled(mine)


def _rows(skills: dict[str, str]) -> str:
    """스킬마다 한 줄 — 이름만 대면 모델이 그 일이 되는 줄 모르고 못 찾았다고 답한다."""
    return "\n".join(f"  - {name}: {what}" for name, what in skills.items()) or "  - 없음"


def now() -> str:
    """지금 — 「2027-01-05 화 13:00」."""
    at = time.localtime()
    return time.strftime("%Y-%m-%d", at) + f" {DAYS[at.tm_wday]} " + time.strftime("%H:%M", at)


def asked(prompt: str, who: str = "", rule: str = "", working: bool = False) -> str:
    """물음 하나 — 만든 이를 부를 말은 물음마다 새로 고르고, 가끔은 모델이 짓게 한다. ``working`` 은 그 방이 업무 모드인가."""
    return ASKED.format(now=now(),
                        cheer=OWN_WORD if random.random() < OWN_SHARE else random.choice(CHEERS), maker=MAKER, who=f" · 묻는 사람 {who} 님" if who else "",
                        rule=RULE.format(rule=rule) if rule else "", work=AT_WORK if working else "", prompt=prompt)
