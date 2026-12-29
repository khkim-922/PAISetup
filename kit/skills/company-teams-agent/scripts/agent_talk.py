"""Teams 에이전트가 답을 얻는 손 — 어느 AI 에 물을지 고르고, 방마다 켠 사람의 대화와 나머지 사람의 대화를 따로 이어 물음 하나의 답을 받아 온다.

부르는 꼴::

    who = ready()                                              # {"ai", "model", "via"} — 못 물으면 까닭을 든 Failed
    text = ask(base, note, room, alias, prompt, mine, rule, shared=…, everyone=…, who=…, pictures=…)   # 답 글. ``base`` 는 에이전트의 자료 폴더, ``note`` 는 기록 한 줄을 쓰는 손
    text = once(base, note, room, intro, prompt, only)         # 이어 가지 않는 물음 하나 — 소개 글을 부르는 쪽이 주고, 회사 자료는 ``only`` 의 스킬만 연다
    squeeze(base, note, room)                                  # 그 방의 쉬는 대화(``resting``)를 요약해 둔다 — 그 방의 줄에서 부른다
    sweep(base, off)                                           # 끈 방(``off``)과 수명이 지난 대화를 지운다 — 지켜보는 판마다
    close(base)                                                # 다 지운다 — 지켜보는 손이 뜰 때와 멈출 때, 그 손이 안 도는데 방을 끌 때

대화는 지켜보는 손만 지운다 — 다른 프로세스가 묻는 도중에 지우면 빌린 로그인이 원본에 못 돌아가고, 답이 온 뒤 반쯤 지워진 대화가 되살아난다.

어느 AI 인가는 일일 보고가 쓰는 앱과 같다 — Copilot 이면 Copilot, 그 밖이면 Codex. 쓸 수 없으면 다른 쪽으로 넘기지 않고 까닭을 낸다 — 누구의 한도로
묻는지 모르게 되지 않게.
기록 한 줄에는 어느 AI · 모델 · 이번 물음의 토큰 · 새 대화인가만 남긴다 — 물음과 답의 글은 안 적는다.
"""

from __future__ import annotations

import contextlib
import pathlib
import time
from collections.abc import Callable, Iterable
from types import ModuleType

import agent_codex
import agent_codex_server
import agent_copilot
import agent_copilot_server
import agent_room as R
import agent_words as W
from agent_model import deep, light
from agent_room import close, resting, sweep  # noqa: F401 — 부르는 쪽은 이 손 하나만 싣는다
from agent_run import Answer, Failed, Unclear
from app_choice import wanted  # 일일 보고의 자리는 agent_beside 가 sys.path 에 넣었다
from brief_const import CLI_COPILOT
from secretary_base import home

Note = Callable[[str], None]


def _ai() -> ModuleType:
    """물을 AI 의 손가락 — 부를 때마다 다시 가른다(사람이 앱을 옮기면 따라간다)."""
    want = wanted(home())
    if want.unread:
        raise Failed("어느 AI 를 쓰기로 했는지 적은 파일을 못 읽어 묻지 않았습니다")
    return agent_copilot if want.kind == CLI_COPILOT else agent_codex


def ready() -> dict[str, str]:
    """지금 물을 수 있는 AI — ``via`` 는 무엇으로 붙나(회사 계정 · 연결 이름)."""
    ai = _ai()
    return {"ai": ai.NAME, "model": light(), "via": ai.ready()}


def ask(base: pathlib.Path, note: Note, room: str, alias: str, prompt: str, mine: str = "", rule: str = "", *,
        fresh: str = "", shared: bool = False, everyone: bool = False, who: str = "", working: bool = False,
        pictures: Iterable[pathlib.Path] = ()) -> str:
    """물음 하나의 답 — ``prompt`` 는 물음과 곁에 둘 방의 글을 다 담은 글, ``fresh`` 는 대화를 새로 열게 되면 그 대신 물을 글(없으면 ``prompt``), ``mine`` 은
    켠 사람이 정한 글, ``rule`` 은 그 방에서 늘 지킬 것이다. ``shared`` 면 켠 사람의 것을 안 열고, 켠 사람과 이어 온 대화와 다른 대화에서 묻는다.
    ``everyone`` 은 누구나 부르는 방인가, ``who`` 는 묻는 사람이다(켠 사람이면 빈 글). ``working`` 은 그 방이 업무 모드인가, ``pictures`` 는 이 물음에 붙일
    그림들이다. 못 물으면 ``Failed``."""
    ai, only = _ai(), None if shared else tuple(W.CHAT_HANDS)
    ai.ready()
    text = W.asked(prompt, who, rule, working)
    try:
        intro = W.intro(alias, mine, shared, everyone)
        talk = R.live(base, room, shared, ai.NAME, intro)
        if talk:
            with contextlib.suppress(Unclear):       # 이은 대화의 까닭 모를 실패는 새 대화로 한 번 더 묻는다
                return _turn(ai, talk, intro, shared, text, note, "이은 대화", only, room=room, pictures=pictures)
        return _turn(ai, R.fresh(base, room, shared, ai.NAME, intro), intro, shared, W.asked(fresh or prompt, who, rule, working), note, "새 대화", only, room=room, pictures=pictures)
    except OSError as e:
        raise Failed("에이전트의 자료 폴더나 로그인 파일을 못 다뤘습니다", f"{type(e).__name__} {e}") from None


def once(base: pathlib.Path, note: Note, room: str, intro: str, prompt: str, only: Iterable[str]) -> str:
    """더 헤아려 짓는 모델에 묻고, 이 계정이 그 모델을 못 쓰면 가벼운 모델로 묻는다. 대화는 답을 받고 지운다."""
    ai, only = _ai(), tuple(only)
    ai.ready()
    failed = None
    for model in filter(None, (deep(), light())):
        try:
            talk = R.fresh(base, room, False, ai.NAME, intro)
            try:
                return _turn(ai, talk, intro, False, prompt, note, "맡은 일", only, model)
            finally:
                R.drop(talk.folder)
        except Failed as e:
            failed = e
        except OSError as e:
            raise Failed("에이전트의 자료 폴더나 로그인 파일을 못 다뤘습니다", f"{type(e).__name__} {e}") from None
    raise failed


def squeeze(base: pathlib.Path, note: Note, room: str) -> None:
    """못 하면 기록만 남긴다 — 그 대화는 요약 없이 제 수명까지 간다."""
    for talk in R.rested(base, room):
        began, done, used, told = time.monotonic(), False, None, ""
        try:
            ai = _ai()
            if ai.NAME == talk.ai:                      # 앱을 바꾸셨으면 다시 안 이을 대화다
                ai.ready()
                with ai.lent(talk.folder) as env:
                    used = agent_codex_server.squeeze(talk.session, talk.folder / ai.WORK, env) if ai is agent_codex else agent_copilot_server.squeeze(talk.session, env, agent_copilot.light())
                done = True
        except (Failed, OSError) as e:
            told = f" {e} {getattr(e, 'detail', '')}".rstrip()
        finally:
            R.squeezed(talk, done, used)
        note(f"{talk.ai} 쉬는 대화 요약 {'했다' if done else '못 했다'} {time.monotonic() - began:.0f}초{told}")


def _turn(ai: ModuleType, talk: R.Talk, intro: str, shared: bool, text: str, note: Note, how: str, only: Iterable[str] | None = None, model: str = "", room: str = "",
          pictures: Iterable[pathlib.Path] = ()) -> str:
    """그 대화에 물음 하나를 부르고 한 줄로 기록한다 — 못 물으면 그 대화를 지운다. ``room`` 을 주면 그 방의 글을 읽는 도구가 붙는다."""
    began = time.monotonic()
    try:
        if not talk.session:
            ai.prepare(talk.folder, intro, shared, only, model, room)
        got: Answer = ai.call(talk.folder, talk.session, text, talk.used, model, pictures)
    except (Failed, OSError) as e:
        R.drop(talk.folder)
        note(f"{ai.NAME} {how} 답을 못 냈다 — {e} {getattr(e, 'detail', '')}".rstrip())
        raise
    spent = got.used - talk.used if got.used else None
    note(f"{ai.NAME} {got.model} {how} {time.monotonic() - began:.0f}초 "
         + (f"입력 {spent.input} (캐시 {spent.cached}) 출력 {spent.output}" if spent else "토큰 모름"))
    talk.session, talk.used, talk.size = got.session, got.used or talk.used, got.size
    R.keep(talk)
    return got.text
