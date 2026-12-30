"""Teams 전사 파일(.vtt)의 글을 말 조각의 목록으로 읽는다 — 언제부터 언제까지 · 누가 · 무슨 말. 파일도 망도 안 연다.

부르는 꼴::

    cues = parse(text)      # list[Cue(start, end, who, text)] — 때는 전사가 돌기 시작한 뒤의 초. 전사 꼴이 아니면 ValueError, 말이 없는 전사는 빈 목록

- 말한 사람은 ``<v 표시 이름>`` 에서 온다 — 없는 큐는 ``who`` 가 빈 글자다
- 이름과 말의 겹친 빈칸은 하나로 줄인다 — 앱이 같은 이름을 자리마다 빈칸 수를 달리 적는다. 잇달아 말한 조각은 묶지 않는다
"""

from __future__ import annotations

import html
import re
from typing import NamedTuple

HEAD = "WEBVTT"
CLOCK = r"(\d+):(\d{2}):(\d{2}\.\d{3})"
TIMES = re.compile(rf"\s*{CLOCK}\s+-->\s+{CLOCK}")
SPEAKER = re.compile(r"<v\s+([^>]*)>")
TAG = re.compile(r"</?[a-z][^>]*>|<[\d:.]+>", re.I)


class Cue(NamedTuple):
    start: float
    end: float
    who: str
    text: str


def _seconds(hours: str, minutes: str, seconds: str) -> float:
    return int(hours) * 3600 + int(minutes) * 60 + float(seconds)


def _tidy(text: str) -> str:
    return " ".join(html.unescape(TAG.sub("", text)).split())


def parse(text: str) -> list[Cue]:
    lines = text.removeprefix("\ufeff").splitlines()
    cues: list[Cue] = []
    timed = False
    for i, line in enumerate(lines):
        times = TIMES.match(line)
        if not times:
            continue
        timed = True
        end = next((n for n in range(i + 1, len(lines)) if not lines[n].strip()), len(lines))
        body = "\n".join(lines[i + 1:end])
        who = SPEAKER.search(body)
        if words := _tidy(body):
            cues.append(Cue(_seconds(*times.groups()[:3]), _seconds(*times.groups()[3:]), _tidy(who[1]) if who else "", words))
    if not timed and not text.removeprefix("\ufeff").startswith(HEAD):
        raise ValueError("전사(.vtt)의 꼴이 아니다")
    return cues
