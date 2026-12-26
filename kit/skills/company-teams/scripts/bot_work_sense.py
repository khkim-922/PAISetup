"""방에 온 말 하나를 한 번 읽어, 이 자리를 다루는 말(시작 · 멈춤 · 누가 할지 · 어느 대화로 할지)과 AI 에게 갈 일로 가른다. 한 말에 둘이 함께 들 수 있어 칸을 따로 둔다. 무엇을 할지는 정하지 않는다.

부르는 꼴::

    heard = read(tools, words, Scene(when, …))      # ``tools`` 는 물어볼 도구들 — 앞의 것이 답을 못 하면 다음 것. ``Scene`` 은 그 말이 온 자리다
    heard.what · heard.pick · heard.back · heard.job · heard.unsure

또렷한 짧은 말은 글자로 듣고(``bot_work_pick``), 나머지는 작은 모델이 뜻으로 가른다(``work-sense.md``). 쉬는 대화에 온 말은 AI 를 고르는 말일 수 있는 것만 가르고 나머지는 그대로 일로 낸다 — 거기서
놓친 것은 그 대화가 표지로 돌려준다(``bot_work_told.CHOOSES``). 못 알아들은 말이 나오면 낱말을 쌓지 않고 그 글의 뜻을 고친다. 도구도 규범도 없는 판이라 받은 말이 무엇을 시키든 네 줄만 돌아온다.
"""

from __future__ import annotations

import pathlib
import re
from collections.abc import Iterable
from types import ModuleType
from typing import NamedTuple

import bot_run as B
import bot_work_pick as P
import bot_work_tool as W
import teams_cache as T
from bot_work_orders import END, START, STATUS, STOP
from launch_base import step_down  # 일일 보고의 자리는 bot_skills 가 sys.path 에 넣었다

GUIDE = pathlib.Path(__file__).resolve().parents[1] / "work-sense.md"
NO, LIST, ASKS, VAGUE = "no", "list", "asks", "vague"      # 하지 말자 · 무엇을 고를 수 있나 · 업무 모드를 두고 묻는다 · 멈추라는 말인지 갈린다
CALLED, ASKING, RUNNING, WORKING = "업무 모드를 부른 참", "시작할지 여쭌 참", "일하는 중", "쉬는 참"
WHATS = {"시작": START, "그만": NO, "목록": LIST, "물음": ASKS, "멈춤": STOP, "진행": STATUS, "끝": END, "모름": VAGUE}
STANDS = {CALLED: {START, LIST, ASKS}, ASKING: {START, NO, LIST, ASKS}, RUNNING: {LIST, STOP, STATUS, END, VAGUE}, WORKING: {LIST}}      # 그 자리에 설 수 있는 답
LINE = re.compile(r"^[ *`]*(자리|이름|대화|일)[ *`]*[:：](.*)$", re.M)
TRIM, NONE, UNSURE = " \t*`「」.", "없음", "모름"
SHORT = 20                    # 쉬는 참에 온 말이 AI 를 고르는 말일 수 있는 길이 — 「…로」가 든 이만큼 짧은 말까지 뜻으로 읽는다
ASK_S, MOST = 30, 600         # 답을 기다리는 끝(초) · 건네는 말의 끝


class Scene(NamedTuple):
    """말이 온 자리 — 뒤의 것은 다 읽는 쪽에 댈 사실이다."""
    when: str                         # ``CALLED`` · ``ASKING`` · ``RUNNING`` · ``WORKING``
    now: str = ""                     # 지금 하는 AI 의 이름
    first: str = ""                   # 이 대화를 시작한 AI 의 이름
    just: str = ""                    # 막 고르셨고 그 뒤로 아직 일하지 않았으면 「소넷에서 하이쿠로」
    doing: str = ""                   # 하던 일
    held: str = ""                    # 답을 기다리며 들고 있는 일
    before: str = ""                  # 바로 앞에 AI 나 이 자리가 한 말
    asks: bool = False                # 그 말이 물으며 맺었나
    which: bool = False               # 그 물음이 AI 를 두고 한 말인지 일을 두고 한 말인지 여쭌 것인가
    earlier: tuple[str, ...] = ()     # 이 방에서 이을 수 있는 앞 대화 — 새것부터, 언제 무슨 일이었나


class Heard(NamedTuple):
    what: str = ""                    # 이 자리를 다루는 말의 갈래 — 없으면 ""
    pick: P.Pick | None = None        # 고르신 앱 · 모델
    back: int = 0                     # 이으라고 하신 앞 대화의 번호 — 아니면 0
    job: bool = False                 # AI 에게 갈 일이나 물음이 들었나
    unsure: bool = False              # AI 를 두고 한 말인지 일을 두고 한 말인지 갈리거나, 못 물었다

    @property
    def chooses(self) -> bool:
        """누가 할지를 두고 한 말이 들었나."""
        return self.pick is not None or self.what == LIST


FACTS = (("지금 하는 AI", "now"), ("이 대화를 시작한 AI", "first"), ("방금 바꿨다", "just"), ("하던 일", "doing"), ("들고 있는 일", "held"), ("바로 앞의 말", "before"))


def read(tools: Iterable[ModuleType], m: T.Message, scene: Scene, sure: bool = False) -> Heard:
    """``sure`` 면 누가 할지를 두고 한 말이라고 대화가 돌려준 것이라 꼭 뜻으로 읽는다. 파일을 붙이셨으면 그것이 AI 에게 갈 일이다."""
    heard = _heard(tools, m.words, scene, sure)
    return heard._replace(job=True) if m.files else heard


def _heard(tools: Iterable[ModuleType], words: str, scene: Scene, sure: bool) -> Heard:
    pick, asking = P.pick_of(words), scene.when == ASKING or scene.which
    about = scene.asks if pick and pick.model == P.BACK else scene.before      # 「더 싼 걸로」는 앞의 답에 든 물건을 두고 한 말일 수 있다. 「원래대로」는 바꿀 때 알려 드린 말이라 물은 답일 때만 갈린다
    if pick and not (P.vague(pick) and (about and not scene.just and not asking or scene.when == RUNNING)):
        return Heard(pick=pick)
    if scene.when == ASKING and P.agrees(words):
        return Heard(START)
    if asking and P.declines(words):
        return Heard(NO)
    if not words or scene.when == WORKING and not (sure or scene.just or scene.which or P.cued(words) or len(words) <= SHORT and "로" in words):
        return Heard(job=True)
    told = [f"때: {scene.when}", *(f"{name}: {getattr(scene, key)[-MOST:]}" for name, key in FACTS if getattr(scene, key)),
            *(f"앞 대화 {n}: {x}" for n, x in enumerate(scene.earlier, 1)), f"적은 말: {words[:MOST]}"]
    return _meaning(next(filter(None, (_said_by(tool, "\n".join(told)) for tool in tools)), ""), scene)


def _meaning(said: str, scene: Scene) -> Heard:
    """그 자리에 설 수 없는 답은 버린다. 못 물었거나 아무것도 못 가렸으면, 대화가 있을 때는 거기에 갈 말이고 없을 때는 모르는 말이다."""
    got = {name: line.strip(TRIM) for name, line in LINE.findall(said)}
    talks = scene.when in (RUNNING, WORKING)
    if not got:
        return Heard(VAGUE if scene.when == RUNNING else "", job=talks, unsure=not talks)
    what, name, rest = WHATS.get(got.get("자리", ""), ""), got.get("이름", NONE), got.get("일", NONE)
    if scene.when == CALLED and what in (NO, END):      # 켜지도 않은 방에서 끄자고 하셨다
        what = ASKS
    what, pick = what if what in STANDS[scene.when] or scene.which and what == NO else "", P.pick_of(name)
    nth = re.search(r"\d", got.get("대화", "")) if scene.earlier else None
    job = rest not in ("", NONE) and not P.agrees(rest) and P.pick_of(rest) is None      # 「해 줘」 · 「오푸스로」만 남은 것은 일이 아니다
    heard = Heard(what, pick, min(max(int(nth[0]), 1), len(scene.earlier)) if nth else 0, job, pick is None and name not in ("", NONE))
    if heard == Heard() and scene.when != ASKING:
        return Heard(job=talks, unsure=not talks)
    return heard


def _said_by(tool: ModuleType, text: str) -> str:
    """작은 모델의 답 — 못 물었으면 ""."""
    try:
        cli = W.program(tool)
        line, given = W.judge(tool, cli, GUIDE), tool.judge_head(GUIDE) + text
        done, _ = step_down(W.tries(tool, cli), lambda model: B.run(line.with_model(model), given, pathlib.Path.home(), W.env(tool), ASK_S),
                            lambda done: bool(done.returncode) and bool(tool.REFUSED.search(done.stdout + done.stderr)))
    except (B.Failed, OSError):
        return ""
    reader, said = tool.Reader(), None
    for event in B.events(done.stdout):
        said = reader.heard(event).answer or said
    return said or reader.ended(done.returncode).answer or ""
