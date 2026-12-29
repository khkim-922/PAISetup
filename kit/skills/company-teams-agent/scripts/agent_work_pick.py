"""업무 모드를 무엇으로 할지 고르는 말을 글자로 가른다 — 온 글이 통째로 「오푸스로」 · 「코덱스로 바꿔 줘」 · 「원래대로」 같은 짧은 꼴일 때만이다. 모델도 파일도 망도 안 쓴다.

부르는 꼴::

    pick = pick_of(said)                      # 고른 것(``Pick``) — 그런 말이 아니면 None
    agrees(said) · declines(said)             # 여쭌 말에 「응」인가 · 「아니」인가
    of_sending(said)                          # 「보내 드릴까요」에 그 말로 하신 답(「보내」 · 「보내지 마」)을 위의 둘이 아는 말로
    cued(said)                                # 고르는 말이 섞였을 수 있나 — 참이면 ``agent_work_sense`` 가 뜻으로 가른다
    answers(said) · vague(pick)               # 여쭌 말의 답인가 · 모델이 아니라 하던 일에 한 말일 수도 있는 것인가(「더 좋은 걸로」 · 「원래대로」)
    word = spoken(model)                      # 사람이 부르는 이름 — 「오푸스」 · 「솔(gpt-6.1-sol)」. 모르는 것이면 받은 그대로
    word = app_word(app)                      # 「코덱스」
    text = by(word)                           # 「…로」 · 「…으로」
    kin = family(model) · name = newest(names, kin)      # 그 모델의 가문 · 이름들 가운데 그 가문의 가장 새것 — 없으면 ""

``Pick`` 의 ``app`` 은 도구의 이름(안 댔으면 ""), ``model`` 은 모델의 가문 · 통째로 댄 이름 · ``BETTER`` · ``LIGHTER``(한 단계 아래) · ``LIGHTEST`` · ``BACK`` 이거나 ""(그 앱이 늘 쓰는 것)이다. 이 PC 에서
되나는 여기서 모른다(``agent_work_seats``).
"""

from __future__ import annotations

import re
from collections.abc import Iterable
from typing import NamedTuple

BETTER, LIGHTER, LIGHTEST, BACK = "better", "lighter", "lightest", "back"
TOP = "{app} 에서 「더 좋은 걸로」는 지금 것까지입니다. 다른 것은 이름으로 골라 주세요"
BOTTOM = "{app} 에서는 지금 것이 가장 가볍습니다. 다른 것은 이름으로 골라 주세요"
CLAUDE, CODEX, COPILOT = "Claude", "Codex", "Copilot"
API = "api|에이피아이"      # 자리에서 AI 를 「코파일럿 · API」로 나눠 부르신다 — 업무 모드에서 API 로 도는 앱은 Claude 다
CLAUDE_WORD = "클로드|claude"
APPS = {CLAUDE: f"{CLAUDE_WORD}|(?:{CLAUDE_WORD}|회사)?(?:{API})", CODEX: "코덱스|codex|(?:챗)?지피티|(?:chat)?gpt(?!-)", COPILOT: "코파일럿|코파일롯|copilot"}
# 모델의 가문 → 사람이 부르는 이름들. 앞의 것으로 부른다
FAMILIES = {"opus": "오푸스|오퍼스|opus", "sonnet": "소넷|쏘넷|sonnet", "haiku": "하이쿠|haiku", "fable": "페이블|fable", "sol": "솔|sol", "luna": "루나|luna", "terra": "테라|terra",
            "astra": "아스트라|astra", "gemini": "제미나이|제미니|gemini"}
TIERS = {"max": "가장 높은 단계", "high": "높은 단계", "standard": "기본 단계"}      # Copilot 의 단계 — 높은 것부터
HOME = {**dict.fromkeys(("fable", "opus", "sonnet", "haiku"), CLAUDE), **dict.fromkeys(("sol", "luna", "terra", "astra"), CODEX)}      # 그 가문을 지은 쪽의 앱 — Claude 의 것은 높은 것부터
WHOLE = r"(?:claude|gpt|gemini|grok|kimi|mai)-[a-z0-9.-]*\d[a-z0-9.-]*"      # 통째로 댄 모델 이름(「gpt-6-luna」) — 지은 곳의 머리가 없으면 문서 번호(「SR-1234」)일 수 있다
THING = "(?:것|거|걸|모델|놈|애)"
MODEL = {**FAMILIES, **{k: v.replace(" ", "") for k, v in TIERS.items()}, BETTER: f"(?:더|좀더)(?:좋은|똑똑한|센|나은|높은){THING}",
         LIGHTER: f"(?:더|좀더)(?:싼|저렴한|가벼운){THING}", LIGHTEST: f"(?:가장|제일|젤)(?:싼|저렴한|가벼운){THING}", BACK: f"원래(?:대로|{THING}|쓰던{THING})|처음{THING}|기본{THING}"}
LEAD = r"(?:그럼|그러면|이제|아니|음|그냥|일단|이번엔|이번에는|앞으로|지금부터|여기서는|모델을?|모델은)*"
END = r"(?:줘요?|주세요|줄래요?|요|자|죠|봐|봐줘|해|해요|해줘요?|해주세요|하자|할게요?|합시다|드려요?|ㄱ+)?"
DO = rf"(?:다시)?(?:(?:바꿔|바꾸|바꿀게|변경|전환|교체|시작|해|하|할게|가|갈게|부탁|써|진행|돌려|되돌려|돌아가){END})?"


def _either(table: dict[str, str]) -> str:
    return "|".join(f"(?P<{k}>{v})" for k, v in table.items())


PICK = re.compile(rf"{LEAD}(?:{_either(APPS)})?(?:의|에서)?(?:(?:{_either(MODEL)})|(?P<whole>{WHOLE}))?(?:모델)?(?:으로|로|을|를)?{DO}")
CUE = re.compile("|".join([CLAUDE_WORD, rf"(?:{API})로", *(v for k, v in APPS.items() if k != CLAUDE), *(v for k, v in FAMILIES.items() if k != "sol"), r"솔(?:로|$)|\bsol\b", *(MODEL[k] for k in (*TIERS, BETTER, LIGHTER, LIGHTEST, BACK)), WHOLE, "모델"]))
YES = re.compile(rf"(?:(?:응|웅|어|네|넵|넹|넷|예|그래|그럼|좋아|좋지|좋습니다|맞아|ㅇㅇ|ㅇㅋ|ㅇ|오케이|오키|ok|okay|yes|고고|ㄱ+|이대로|그대로|그래도|그렇게|그걸로|이걸로|바로|얼른|시작|진행|부탁|해|가|하){END})+")
NO = re.compile(r"(?:음|그냥)*(?:(?:아니야?|아냐|아니요|아니오|아뇨|ㄴㄴ|노|no|취소|됐어|됐다|관둘래|관두자|안할래|안해|하지마|하지말자|냅둬|놔둬|나중에|다음에)(?:해|해줘|해주세요|요|할게요?|하자)?)+")


KEEP = re.compile(r"보내지\s*(?:마|말)\S*(?:\s*(?:줘|주세요))?|안\s*(?:돼|됩니다|보내)\S*")
SEND = re.compile(r"(?:찾아\s*)?보내\s*(?:줘|주세요|주시면\s*됩니다|드려|드리세요|도\s*(?:돼|됩니다|좋습니다|좋아))요?|(?:찾아\s*)?보내(?:요|라)?(?=[\s.!~]|$)")


class Pick(NamedTuple):
    app: str = ""
    model: str = ""


def _bare(said: str) -> str:
    """빈칸 · 끝의 문장 부호를 뺀 소문자 글."""
    return re.sub(r"[\s,!~]+", "", said).lower().rstrip(".")


def pick_of(said: str) -> Pick | None:
    found = PICK.fullmatch(_bare(said))
    if not found:
        return None
    app, model = (next((k for k in table if found[k]), "") for table in (APPS, MODEL))
    return Pick(app, model or found["whole"] or "") if app or model or found["whole"] else None


def agrees(said: str) -> bool:
    return bool(YES.fullmatch(_bare(said)))


def declines(said: str) -> bool:
    return bool(NO.fullmatch(_bare(said)))


def of_sending(said: str) -> str:
    return SEND.sub("해 줘", KEEP.sub("하지 마", said))


def answers(said: str) -> bool:
    return agrees(said) or declines(said) or pick_of(said) is not None


def vague(pick: Pick) -> bool:
    return not pick.app and pick.model in (BETTER, LIGHTER, LIGHTEST, BACK)


def cued(said: str) -> bool:
    return bool(CUE.search(_bare(said)))


def family(model: str) -> str:
    return next((part for part in model.split("-") if part in FAMILIES), "")


def app_word(app: str) -> str:
    return APPS[app].split("|")[0]


def spoken(model: str) -> str:
    if model in TIERS:
        return TIERS[model]
    kin = family(model)
    called = FAMILIES[kin].split("|")[0] if kin else model
    return called if model in (kin, called) else f"{called}({model})"


def by(word: str) -> str:
    """끝소리에 맞춰 「로」 · 「으로」를 붙인다 — 괄호에 든 이름은 읽지 않는다."""
    last = word.partition("(")[0][-1:]
    ends = (ord(last) - ord("가")) % 28 if "가" <= last <= "힣" else int(last in "tm")      # 8 은 ㄹ 받침이다
    return word + ("으로" if ends not in (0, 8) else "로")


def newest(names: Iterable[str], kin: str) -> str:
    found = [name for name in names if family(name) == kin]
    return max(found, key=lambda name: [int(n) for n in re.findall(r"\d+", name)], default="")
