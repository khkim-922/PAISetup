"""회의에서 오간 말을 한 줄에 세운다 — 통화마다의 전사와 그동안의 채팅을 때 차례로 놓는다. 회사에 닿지 않는다."""

from __future__ import annotations

from collections.abc import Sequence
from datetime import datetime, timedelta

from minutes_board import Line
from teams_body import called_name
from teams_vtt import Cue


def lined(tracks: Sequence[tuple[datetime, Sequence[Cue]]], chat: Sequence[tuple[datetime, str, str]] = ()) -> list[Line]:
    """`tracks` 는 (기록이 돌기 시작한 때, 전사)들, `chat` 은 (때, 쓴 분, 글)들. 줄의 0 초는 첫 기록이 돌기 시작한 때고, 그보다 먼저 쓴 채팅도 0 초에 선다."""
    zero = min(at for at, _ in tracks)
    said = [(at + timedelta(seconds=c.start), c.who, c.text, False) for at, cues in tracks for c in cues] + [(at, who, " ".join(text.split()), True) for at, who, text in chat]
    return [Line(max(0, int((at - zero).total_seconds())), called_name(who), text, typed) for at, who, text, typed in sorted(said, key=lambda x: x[0])]
