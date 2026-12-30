"""답할 글에 붙은 그림을 꺼내 파견의 폴더에 놓는다.

부르는 꼴::

    shown = Shown(folder)
    lines = shown.marks(m)               # 그 글의 그림을 꺼내고 그 자리에 적을 줄들을 낸다 — 꺼낸 것은 파일의 자리, 못 꺼낸 것은 까닭
    shown.paths                          # 꺼낸 그림의 파일들 — 줄의 번호 차례다

막 올린 그림은 Teams 앱이 아직 안 받았을 수 있어 ``WAIT_S`` 까지 기다린다. 그래도 없으면 없는 채로 묻되 그렇다고 적는다 — 그림이 왔다는 것만 알고 까닭을 모르는 모델은
내용을 지어낸다.
"""

from __future__ import annotations

import pathlib
import time

import teams_cache as T
import teams_posts as P
import agent_picture_cache as S
from teams_shelf import shelf

MOST = 4                      # 물음 하나에 건네는 그림의 위 — 한 장이 글 수백 자에서 천 자 값이다
WAIT_S, EVERY_S = 8.0, 2.0    # 아직 없는 그림을 기다리는 끝(물음 하나에 한 번) · 다시 보는 사이
PLACED = "[그림 {n} — {path}]"
MISSED = "[그림 — 못 봤다. {why} 그림의 내용은 짐작해 적지 말고, 못 본 까닭을 답에 적는다]"
MORE = "[그림 {n}장 더 — 한 번에 {most}장까지라 못 봤다. 답에 그렇다고 적는다]"
WHY = {S.NOT_YET: "이 PC 의 Teams 앱에 그 그림이 아직 없습니다. PC 의 Teams 에서 그 글이 보이게 방을 연 뒤 다시 불러 주세요.",
       S.UNREADABLE: "이 PC 의 Teams 앱이 받아 둔 그림을 열지 못했습니다. 그림의 내용을 글로 적어 주시면 그것으로 답하겠습니다."}


class Shown:
    def __init__(self, folder: pathlib.Path) -> None:
        self.paths: list[pathlib.Path] = []
        self._folder, self._until = folder, 0.0

    def marks(self, m: T.Message) -> list[str]:
        return self._read(m) if m.pictures else [P.PICTURED] if m.pictured else []

    def _read(self, m: T.Message) -> list[str]:
        room = MOST - len(self.paths)
        over = len(m.pictures) - room
        return [*(self._line(x) for x in self._fetched(m, room)), *([MORE.format(n=over, most=MOST)] if over > 0 else [])]

    def _fetched(self, m: T.Message, room: int) -> list[S.Picture]:
        ids = m.pictures[:room]
        got = [S.Picture(S.NOT_YET)] * len(ids)
        while True:
            if "" in ids:                      # 보내는 중이던 그림 — 다 보내면 앱이 그 글을 주소가 든 판으로 고친다
                ids = _latest(m).pictures[:len(ids)]
                got = got[:len(ids)]
            got = [S.picture(i) if i and x.state == S.NOT_YET else x for i, x in zip(ids, got)]
            self._until = self._until or time.monotonic() + WAIT_S
            if all(x.state != S.NOT_YET for x in got) or time.monotonic() >= self._until:
                return got
            time.sleep(EVERY_S)

    def _line(self, got: S.Picture) -> str:
        n, state = len(self.paths) + 1, got.state
        path = self._folder / f"{n}{got.suffix}"
        if state == S.GOT:
            try:
                self._folder.mkdir(parents=True, exist_ok=True)
                path.write_bytes(got.data)
            except OSError:                    # 디스크가 찼거나 백신이 막았다
                state = S.UNREADABLE
        if state != S.GOT:
            return MISSED.format(why=WHY[state])
        self.paths.append(path)
        return PLACED.format(n=n, path=path)


def _latest(m: T.Message) -> T.Message:
    try:
        return max((x for x in shelf.read().messages if x.cmid == m.cmid and x.version >= m.version), key=lambda x: x.version, default=m)
    except T.CacheError:
        return m
