"""업무 모드의 대화에 이 자리를 알리는 글을 짓는다. 늘 싣는 것은 ``seat.md`` 의 「업무」 자리 하나고, 다른 분과 하는 일을 맡기는 꼴(``work-others.md``)은 자리만 대어 그런 일을 받은
대화가 그때 연다.

부르는 꼴::

    text = seat(deep)          # 채운 글 — ``deep`` 은 「깊게 봐 줘」를 맡길 모델. 여는 글도 에이전트의 자료 폴더에 채워 둔다
    path = seat_file(deep)     # 그 글을 에이전트의 자료 폴더에 적은 자리 — 명령줄이 파일로 받는다
    path = settings_file(text) # 명령줄에 줄 설정을 같은 폴더에 적은 자리
"""

from __future__ import annotations

import pathlib

import agent_settings as S
import agent_skills as K
import teams_graph as G
from agent_post import ANSWER_CHARS
from agent_seat import WORK, at, styled

HERE = pathlib.Path(__file__).resolve()
SEAT, OTHERS, SETTINGS = "work-seat.md", "work-others.md", "work-settings.json"      # 에이전트의 자료 폴더에 채워 두는 이름
WINDOWS = HERE.with_name("agent_windows.py")
NO_DEEP = "\0"


def seat(deep: str) -> str:
    """깊은 모델의 이름이 없으면 그 줄을 뺀다 — 이름 없이 시키면 아무 모델이나 댄다."""
    form = (HERE.parents[1] / OTHERS).read_text(encoding="utf-8").replace("{opens}", " · ".join(sorted(K.readable())) or "없음").replace("{most}", str(ANSWER_CHARS))
    text = at(WORK, windows=WINDOWS.as_posix(), others=_placed(OTHERS, form).as_posix(), deep=deep or NO_DEEP)
    return "".join(line for line in text.splitlines(keepends=True) if NO_DEEP not in line) + styled(S.config().get("mine", ""))


def seat_file(deep: str) -> pathlib.Path:
    return _placed(SEAT, seat(deep))


def settings_file(text: str) -> pathlib.Path:
    """명령줄에 줄 설정 — 글째 주면 npm 판(``claude.cmd``)에서 따옴표가 깨진다."""
    return _placed(SETTINGS, text)


def _placed(name: str, text: str) -> pathlib.Path:
    path = G.home() / name
    with S.HELD:
        if not path.is_file() or path.read_text(encoding="utf-8") != text:
            path.write_text(text, encoding="utf-8", newline="\n")
    return path
