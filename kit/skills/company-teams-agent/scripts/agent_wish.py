"""켠 사람이 방에서 말로 바꾸는 것 — 에이전트를 부르는 이름 · 누가 부를 수 있나 · 돌발 한마디 · 말투와 성격 · 그 방에서 늘 지킬 것 · 끄기 · 에이전트가 쓰는 AI. 모델은 답에 표지
(``[설정 이름 개똥이]`` · ``[설정 질문 모두]`` …)만 적고, 바꾸고 됐다고 말하는 것은 답하는 손(``agent_light``)이다. 파일도 망도 안 연다.

부르는 꼴::

    text, wishes = taken(answer)      # 표지를 걷은 글, 바꿀 칸(``alias`` · ``everyone`` · ``calm`` · ``free`` · ``mine`` · ``rule`` · ``off`` · ``ai``) — 표지가 없으면 빈 것
    how(everyone) · HOW_OTHERS        # 모델에게 줄 안내 — 켠 사람의 물음에 · 다른 이의 물음에
    fits(name)                        # 부를 수 있는 이름인가
    done(wishes, name)                # 방에 할 말 — ``name`` 은 지금 이름
    past(room, name)                  # 그 방이 앞서 쓴 이름들 — 옛 이름으로 한 에이전트의 답을 사람의 말로 안 읽게 남긴다
"""

from __future__ import annotations

import re

FEATURE = "Teams 에이전트"      # 이 기능의 이름 — 에이전트를 부르는 이름은 켠 사람이 짓는다
BACK = "원래대로"         # 켤 때 지은 이름으로 되돌리라는 표지의 값
RULE_CHARS = 200          # 늘 지킬 것의 끝 — 물음마다 앞에 붙는다
MINE_CHARS = 500          # 방에서 말로 정하는 말투 · 성격의 끝 — 대화를 열 때 한 번 실린다


def _mark(inside: str) -> re.Pattern[str]:
    return re.compile(rf"[ \t]*\[설정 {inside}\][ \t]*\n?")


MARKS = (                 # 표지의 꼴 · 바꿀 칸 · 표지 속 말을 그 칸의 값으로
    (_mark(r"이름 ([^\]\n]+)"), "alias", lambda s: s.lstrip("!@")),
    (_mark("질문 (모두|나만)"), "everyone", lambda s: s == "모두"),
    (_mark("한마디 (끄기|켜기)"), "calm", lambda s: s == "끄기"),
    (_mark("자유대화 (켜기|끄기)"), "free", lambda s: s == "켜기"),
    (_mark(r"성격 ([^\]\n]+)"), "mine", lambda s: "" if s == "없음" else s[:MINE_CHARS]),
    (_mark(r"지킬것 ([^\]\n]+)"), "rule", lambda s: "" if s == "없음" else s[:RULE_CHARS]),
    (_mark("에이전트 (끄기)"), "off", bool),
    (_mark("AI (copilot|api)"), "ai", str),
)
ONE_WORD = re.compile(r"[^\s\[\]!@,:]{1,20}")      # 「!이름 질문」에서 이름이 끝나는 자리와 답 앞의 「[이름]」이 안 깨지는 글자만
HOW = """- 너를 바꿔 달라는 말이면 그 줄만 적는다. 바꾸고 답하는 것은 프로그램이 한다
  - 이름: [설정 이름 <새 이름>] · 처음 이름으로 [설정 이름 {back}]
  - 누구 물음에 답하나(지금은 {now}): [설정 질문 모두] · [설정 질문 나만]
  - 부르지 않아도 갑자기 하는 농담 한마디: [설정 한마디 끄기] · [설정 한마디 켜기]
  - 부르지 않은 이야기도 듣다가 스스로 끼어들기: [설정 자유대화 켜기] · [설정 자유대화 끄기]
  - 말투 · 성격 · 켠 사람을 부를 말(모든 방에 선다): [설정 성격 <지금 것과 합친 글>] · [설정 성격 없음]
  - 이 방에서만 늘 지킬 것: [설정 지킬것 <지금 것과 합친 글>] · [설정 지킬것 없음]
  - 이 방에서 끄기: [설정 에이전트 끄기]
  - 쓰는 AI: [설정 AI copilot] · 클로드나 API 로 [설정 AI api]
"""
HOW_OTHERS = "- 너를 바꾸거나 끄는 것은 켠 사람만 할 수 있다\n"
NOT_ONE_WORD = "이름은 띄어쓰기와 기호 없는 스무 글자 안의 한 낱말이어야 합니다."
NAMESAKE = "「{name}」은 못 씁니다. {who}의 에이전트가 이미 그 이름으로 답하고 있어, 부르시면 둘이 함께 답합니다. 다른 이름을 하나 알려 주세요: !{now} 이제 ○○이라고 부를게"
ONLY_OWNER = "그것은 저를 켠 분만 바꾸실 수 있습니다."
NAMED = "이름을 바꿨습니다. 이 방에서는 이제 이렇게 불러 주세요: !{name} 질문"
OPENED = ("이제 이 방 분들 누구나 부르실 수 있습니다: !{name} 질문\n"
          "답은 저를 켠 분의 이름과 AI 사용량으로 나가고, 켠 분의 메일 · 일정 · 결재 · 문서는 다른 분의 물음에는 열지 않습니다.")
CLOSED = "이제 저를 켠 분의 질문에만 답합니다."
CALM = "이제 부르실 때만 말하겠습니다."
LIVELY = "이제 가끔은 부르지 않으셔도 한마디씩 하겠습니다."
FREED = "이제 이 방의 이야기를 듣다가 할 말이 있으면 부르지 않으셔도 끼어들겠습니다. 그만두게 하시려면: !{name} 부를 때만 말해"
UNFREED = "이제 스스로 끼어들지 않겠습니다."
FREED_AFTER_WORK = "지금은 이 방이 업무 모드라 끝난 뒤부터 끼어듭니다. 바로 듣게 하시려면: !{name} 끝"
ALL_HEARD = "여기는 둘이 말하는 방이라 이미 하시는 말씀을 다 듣고 답합니다. 끼어들었으면 하시는 방에서 말씀해 주세요."
RULED = "앞으로 이 방에서는 이렇게 하겠습니다: {rule}"
STYLED = "앞으로 어느 방에서나 이렇게 말하겠습니다: {mine}"
PLAIN = "말투와 성격을 처음대로 되돌렸습니다."
UNRULED = "이 방에서 따로 지키던 것을 지우고 처음대로 답하겠습니다."
SIDES = {"copilot": "Copilot 으로", "api": "API 로"}
SWITCHED = "이제부터 {ai} 합니다. 모든 방의 채팅 모드와 새로 시키시는 일, 일일 보고가 함께 바뀌고, 하던 일은 쓰던 AI 로 마저 합니다. 같은 식으로 말씀하시면 언제든 되돌립니다."
OFF = "이 방에서는 이만 물러가겠습니다. 다시 부르시려면 저를 켠 분이 AI 대화창에서 이 방을 짚어 「○○ 방에 Teams 에이전트 켜 줘」라고 하시면 됩니다."


def how(everyone: bool) -> str:
    """소개 글에 드는 안내 — 지금 누구의 질문에 답하는지도 댄다."""
    return HOW.format(back=BACK, now="방 사람 누구에게나 답한다" if everyone else "너를 켠 사람에게만 답한다")


def fits(name: str) -> bool:
    return bool(ONE_WORD.fullmatch(name))


def taken(answer: str) -> tuple[str, dict[str, str | bool]]:
    wishes: dict[str, str | bool] = {}
    for mark, key, value in MARKS:
        if got := mark.findall(answer):
            wishes[key] = value(got[-1].strip())
            answer = mark.sub("", answer)
    return answer.strip(), wishes


def done(wishes: dict[str, str | bool], name: str) -> str:
    if "off" in wishes:
        return OFF
    said = [NAMED.format(name=name)] if "alias" in wishes else []
    if "everyone" in wishes:
        said.append(OPENED.format(name=name) if wishes["everyone"] else CLOSED)
    if "calm" in wishes:
        said.append(CALM if wishes["calm"] else LIVELY)
    if "free" in wishes and not wishes.get("calm"):
        said.append(FREED.format(name=name) if wishes["free"] else UNFREED)
    if "ai" in wishes:
        said.append(SWITCHED.format(ai=SIDES[str(wishes["ai"])]))
    if "mine" in wishes:
        said.append(STYLED.format(mine=wishes["mine"]) if wishes["mine"] else PLAIN)
    if "rule" in wishes:
        said.append(RULED.format(rule=wishes["rule"]) if wishes["rule"] else UNRULED)
    return "\n".join(said)


def past(room: dict, name: str) -> list[str]:
    return [n for n in dict.fromkeys([*room.get("was", []), room.get("alias")]) if n and n != name]
