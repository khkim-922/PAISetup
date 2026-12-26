"""켠 사람이 방에서 말로 바꾸는 것 — 봇을 부르는 이름 · 누가 부를 수 있나 · 돌발 한마디 · 그 방에서 늘 지킬 것 · 끄기. 모델은 답에 표지
(``[설정 이름 개똥이]`` · ``[설정 질문 모두]`` …)만 적고, 바꾸고 됐다고 말하는 것은 답하는 손(``bot_light``)이다. 파일도 망도 안 연다.

부르는 꼴::

    text, wishes = taken(answer)      # 표지를 걷은 글, 바꿀 칸(``alias`` · ``everyone`` · ``calm`` · ``rule`` · ``off``) — 표지가 없으면 빈 것
    how(everyone) · HOW_OTHERS        # 모델에게 줄 안내 — 켠 사람의 물음에 · 다른 이의 물음에
    fits(name)                        # 부를 수 있는 이름인가
    done(wishes, name)                # 방에 할 말 — ``name`` 은 지금 이름
    past(room, name)                  # 그 방이 앞서 쓴 이름들 — 옛 이름으로 한 봇의 답을 사람의 말로 안 읽게 남긴다
"""

from __future__ import annotations

import re

FEATURE = "척척박사"      # 이 기능의 이름 — 봇을 부르는 이름은 켠 사람이 짓는다
BACK = "원래대로"         # 켤 때 지은 이름으로 되돌리라는 표지의 값
RULE_CHARS = 200          # 늘 지킬 것의 끝 — 물음마다 앞에 붙는다


def _mark(inside: str) -> re.Pattern[str]:
    return re.compile(rf"[ \t]*\[설정 {inside}\][ \t]*\n?")


MARKS = (                 # 표지의 꼴 · 바꿀 칸 · 표지 속 말을 그 칸의 값으로
    (_mark(r"이름 ([^\]\n]+)"), "alias", lambda s: s.lstrip("!@")),
    (_mark("질문 (모두|나만)"), "everyone", lambda s: s == "모두"),
    (_mark("한마디 (끄기|켜기)"), "calm", lambda s: s == "끄기"),
    (_mark(r"지킬것 ([^\]\n]+)"), "rule", lambda s: "" if s == "없음" else s[:RULE_CHARS]),
    (_mark("봇 (끄기)"), "off", bool),
)
ONE_WORD = re.compile(r"[^\s\[\]!@,:]{1,20}")      # 「!이름 질문」에서 이름이 끝나는 자리와 답 앞의 「[이름]」이 안 깨지는 글자만
HOW = """- 너에 관한 다음 다섯은 이 방에서 바꿀 수 있다. 바꿔 달라는 부탁이면 못 한다고 하지 말고, 맞는 「[설정 …]」 줄을 아래 적힌 글자 그대로 한 줄에 하나씩 적는다(여럿을 부탁하면 여러 줄). 그 줄을 보고 프로그램이 바꾸고 됐다는 말도 대신 하니, 바꿔 달라고만 했으면 그 줄 말고는 아무 말도 적지 않는다. 농담에는 적지 않고, 무엇을 바꿀 수 있는지 · 어떻게 바꾸는지 물으면 이 줄은 보이지 말고 할 말만 알려 준다.
  - 너를 부르는 이름(「이제 개똥이라고 부를게」): [설정 이름 개똥이] · 켤 때 지은 이름으로: [설정 이름 {back}] · 새 이름을 안 말했으면 무엇으로 부를지 되묻는다.
  - 누구의 질문에 답하나 — 지금은 {now}. 누구나(「다른 사람 질문도 받아 줘」): [설정 질문 모두] · 켠 사람만(「나한테만 답해」 · 「남의 질문은 받지 마」): [설정 질문 나만]
  - 부르지 않았는데 네가 가끔 불쑥 하는 한마디(농담 · 평 · 투정 · 말 걸기). 그만(「갑자기 농담하지 마」 · 「부를 때만 말해」 · 네가 한 그런 말을 두고 「이런 거 하지 마」): [설정 한마디 끄기] · 다시(「가끔 농담해도 돼」): [설정 한마디 켜기]
  - 앞으로 이 방에서 늘 지킬 말투 · 길이 · 기준(「앞으로 짧게 답해」): [설정 지킬것 짧게 답한다] · 물음 앞에 「늘 지킬 것」이 적혀 왔으면 그것과 새 부탁을 합친 글을 통째로 적는다 · 처음대로: [설정 지킬것 없음] · 「앞으로」나 「이제부터」 없이 이번 답만 두고 한 부탁이면 적지 않고 그대로 답한다.
  - 이 방에서 너를 끄기(「너 꺼 줘」 · 「이제 꺼져도 돼」): [설정 봇 끄기]
- 답은 늘 방 사람 모두에게 보인다. 답을 「나만 보이게」 해 달라는 것만 못 한다고 말한다.
"""
HOW_OTHERS = ("- 너의 이름 · 누구의 질문에 답하나 · 부르지 않아도 하는 한마디 · 이 방에서 늘 지킬 것 · 끄기는 너를 켠 사람만 이 방에서 말로 바꿀 수 있다. 바꿔 달라고 하면 그렇게 말한다.\n"
              "- 답은 늘 방 사람 모두에게 보인다. 「나만 보이게」는 못 한다고 말한다.\n")
NOT_ONE_WORD = "이름은 띄어쓰기와 기호 없는 스무 글자 안의 한 낱말이어야 합니다."
NAMESAKE = "「{name}」은 못 씁니다. {who}의 봇이 이미 그 이름으로 답하고 있어, 부르시면 둘이 함께 답합니다. 다른 이름을 하나 알려 주세요: !{now} 이제 ○○이라고 부를게"
ONLY_OWNER = "그것은 저를 켠 분만 바꾸실 수 있습니다."
NAMED = "이름을 바꿨습니다. 이 방에서는 이제 이렇게 불러 주세요: !{name} 질문"
OPENED = ("이제 이 방 분들 누구나 부르실 수 있습니다: !{name} 질문\n"
          "답은 저를 켠 분의 이름과 AI 사용량으로 나가고, 켠 분의 메일 · 일정 · 결재 · 문서는 다른 분의 물음에는 열지 않습니다.")
CLOSED = "이제 저를 켠 분의 질문에만 답합니다."
CALM = "이제 부르실 때만 말하겠습니다."
LIVELY = "이제 가끔은 부르지 않으셔도 한마디씩 하겠습니다."
RULED = "앞으로 이 방에서는 이렇게 하겠습니다: {rule}"
UNRULED = "이 방에서 따로 지키던 것을 지우고 처음대로 답하겠습니다."
OFF = "이 방에서는 이만 물러가겠습니다. 다시 부르시려면 저를 켠 분이 AI 대화창에서 이 방을 짚어 「○○ 방에 척척박사 켜 줘」라고 하시면 됩니다."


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
    if "rule" in wishes:
        said.append(RULED.format(rule=wishes["rule"]) if wishes["rule"] else UNRULED)
    return "\n".join(said)


def past(room: dict, name: str) -> list[str]:
    return [n for n in dict.fromkeys([*room.get("was", []), room.get("alias")]) if n and n != name]
