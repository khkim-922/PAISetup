"""켠 사람이 방에 적은 말이 업무 모드에 하는 말(시작 · 끝 · 멈춤 · 어디까지 됐나 · 앞의 대화 잇기)인지 맡기는 말인지 글자로 가른다. 모델도 파일도 망도 안 쓴다.

부르는 꼴::

    order, first, how = order_of(said)      # ``START`` 면 ``first`` 는 함께 적은 첫 일, ``how`` 는 RESUME(앞의 대화로) · NEW(새 대화로) · ""

    named_in(said)                          # 부르는 말이 글의 어디에든 섰나

여기서 듣는 것은 온 글이 통째로 아래 꼴인 또렷한 짧은 말뿐이다 — 곧바로 들어야 하는 말이라 모델을 안 기다린다. 나머지는 맡기는 말로 내고, 일이 도는 동안이면
``agent_work_sense`` 가 뜻으로 가른다. 낱말을 여기 더 쌓지 않는다.
"""

from __future__ import annotations

import re
from typing import NamedTuple

START, END, STOP, STATUS, RESUME, NEW, GOES_ON = "start", "end", "stop", "status", "resume", "new", "goes on"      # 끝의 것은 청하지 않으셔도 말없이 앞의 대화로 잇는다
TAIL = r"[\s.!~?]*"
POLITE = r"\s?(?:줘|주세요|해|해 ?(?:줘|주세요)|하자|자|요)?"
AGAIN = {"이어서": RESUME, "이어": RESUME, "계속": RESUME, "새로": NEW, "다시": "", "또": ""}      # 부르는 말에 붙는 것 — 「다시」는 일이 아니라 다시 부른다는 말이다
MODE = re.compile(r"업무 ?모드(?:로(?=[\s:,.!~]|$)|(?=[\s:,.!~]|$))[\s:,.!~]*(.*)", re.S)
NAMED = re.compile(r"업무 ?모드(?:으?로|를|좀)?(?=[\s:,.!~]|$)")
ON = re.compile(rf"(?:(?P<how>{'|'.join(AGAIN)})[\s,]*)?(?:|켜|시작|들어가|전환|바꿔|하자|해){POLITE}{TAIL}")
OVER = rf"(?:끝|종료|해제|꺼|끝내|그만){POLITE}"
OFF, DONE = re.compile(OVER + TAIL), re.compile(rf"(?:업무 ?)?끝{TAIL}")
HALT_WORD = "멈춰"
HALT = re.compile(rf"(?:(?:잠깐만?|잠시만?|일단|지금|이제|좀)\s?)*(?:{HALT_WORD}\s?(?:줘|주세요|봐|요)?|(?:스톱|stop|그만|중지){POLITE}){TAIL}", re.I)
HOW = re.compile(rf"(?:지금 ?)?(?:(?:상태|아직|진행 ?상황)|(?:어떻게 ?(?:돼|되|됐)|어디까지 ?(?:했|됐|왔|하|되)|얼마나 ?(?:남|걸)|(?:잘 ?)?되고 ?있|하고 ?있|"
                 rf"다 ?(?:됐|했|돼)|아직 ?(?:이|멀|도|안))[가-힣 ]{{0,6}}?[어가야지니나까요죠냐려]){TAIL}")
BACK = re.compile(rf"(?:이어서|이어|계속)\s?(?:줘|주세요|해|해 ?(?:줘|주세요)|하자|가|가자|갈게|할게|요)?{TAIL}")      # 막 연 새 대화에서는 앞 대화로 가자는 말이고, 일하던 대화에서는 하던 일을 이으라는 말이다


class Order(NamedTuple):
    kind: str
    first: str = ""
    how: str = ""


def named_in(said: str) -> bool:
    return bool(NAMED.search(said))


def order_of(said: str) -> Order:
    said = said.strip()
    if mode := MODE.fullmatch(said):
        if on := ON.fullmatch(mode[1]):
            return Order(START, "", AGAIN.get(on["how"] or "", ""))
        return Order(END) if OFF.fullmatch(mode[1]) else Order(START, mode[1])
    for shape, order in ((DONE, END), (HALT, STOP), (HOW, STATUS)):
        if shape.fullmatch(said):
            return Order(order)
    return Order("", said)
