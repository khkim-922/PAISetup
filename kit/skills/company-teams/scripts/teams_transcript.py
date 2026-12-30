"""통화 하나의 전사를 받아 이 PC 의 Teams 자료 폴더에 두고 말 조각으로 낸다 — 못 받았으면 왜 못 받았나와 사람이 할 일을 가른다.

부르는 꼴::

    call = teams_calls.calls_in(conv, messages)[-1]
    got = fetch(call)       # Got(state, why, path, cues) — state 가 ready 일 때만 path(받은 .vtt)와 cues(teams_vtt.Cue 들)가 선다

``state`` — ready 받았다 · off 전사를 켰다는 글이 이 PC 의 캐시에 없다 · running 아직 회의 중 · pending 끝났는데 아직 안 섰다 · not_organizer 주최자가 아니라 막혔다 · login 웹 Teams 로그인이
끊겼다 · stopped 그 밖의 까닭으로 멈췄다. ``why`` 는 사람에게 그대로 할 말이다.

- 전사가 섰다는 글이 캐시에 있을 때만 웹 Teams 를 띄운다 — 아니면 통화 글만 보고 답한다
- 한 번 받은 전사는 다시 받지 않는다 — 통화마다 파일 하나다. 내가 못 받는 전사(남이 연 회의)는 주최자께 받은 .vtt 를 ``keep(call, 파일)`` 이 그 자리에 둔다. ``missing(call)`` 은 전사를 켰는데 그 파일이 없나다
"""

from __future__ import annotations

import pathlib
from typing import NamedTuple

import teams_calls as K
import teams_graph as G
import teams_vtt as V
import teams_web as W

FOLDER = "transcripts"            # 자료 폴더에서 받은 전사가 서는 자리
REFUSED = (401, 403)              # 그 자리가 이 계정에 안 내준다는 답
WHY = {
    "running": "아직 끝나지 않은 회의입니다 — 회의가 끝나고 전사가 서면 받을 수 있습니다",
    "off": "이 PC 의 Teams 에는 이 회의에서 전사를 켰다는 기록이 없습니다. 켜셨던 회의면 Teams 에서 그 회의 채팅방을 한 번 연 뒤 다시 시켜 주세요. 안 켜셨으면 남은 전사가 없습니다 — 다음 회의부터는 미리 자동 기록을 켜 두거나 회의 때 「대화 내용 기록 시작」을 눌러 주세요",
    "pending": "회의는 끝났는데 전사가 아직 안 섰습니다 — 끝나고 1 분 안팎이 듭니다. 잠시 뒤 다시 시켜 주세요",
    "late": "회의가 끝난 지 한참인데 전사가 섰다는 글이 이 PC 에 없습니다 — Teams 에서 그 회의 채팅의 「요약」 탭을 열어 대화 기록이 있는지 봐 주세요",
    "not_organizer": "이 회의의 주최자가 아니라 전사를 받을 수 없습니다 — 주최자{organizer}께 전사를 부탁해 주세요",
    "blocked": "전사를 못 받았습니다({why}) — 다른 분이 연 회의면 주최자께 전사를 부탁하고, 내가 연 회의면 잠시 뒤 다시 시켜 주세요",
    "login": "웹 Teams 의 회사 로그인이 끊겨 전사를 못 받았습니다({why}) — Edge 에서 https://teams.microsoft.com 을 열어 회사 계정으로 로그인한 뒤 다시 시켜 주세요",
    "stopped": "전사를 못 받았습니다({why})",
}


class Got(NamedTuple):
    state: str
    why: str = ""
    path: pathlib.Path | None = None
    cues: tuple[V.Cue, ...] = ()


def _place(call: K.Call) -> pathlib.Path:
    return G.home() / FOLDER / f"{call.id}.vtt"


def _not_ready(call: K.Call) -> Got:
    return Got(call.state, WHY["late" if call.state == "pending" and call.late else call.state])


def _refused(call: K.Call, said: dict) -> Got:
    """못 받은 답을 까닭으로 — 거절이 주최자가 아니라서인지 로그인이 풀려서인지는 그 회의를 누가 열었나가 가른다."""
    blocked = said.get("status") in REFUSED
    if blocked and call.mine is False:
        return Got("not_organizer", WHY["not_organizer"].format(organizer=f"({call.organizer})" if call.organizer else ""))
    if blocked and call.mine is None:
        return Got("stopped", WHY["blocked"].format(why=said["why"]))
    if said.get("login") or said.get("status") == REFUSED[0]:
        return Got("login", WHY["login"].format(why=said["why"]))
    return Got("stopped", WHY["stopped"].format(why=said["why"]))


def fetch(call: K.Call) -> Got:
    path = _place(call)
    if path.exists():
        return Got("ready", "", path, tuple(V.parse(path.read_text(encoding="utf-8"))))
    if call.state != "ready":
        return _not_ready(call)
    said = W.transcript(call.source)
    if "vtt" not in said:
        return _refused(call, said)
    try:
        cues = tuple(V.parse(said["vtt"]))
    except ValueError as e:
        return Got("stopped", WHY["stopped"].format(why=f"받은 글이 {e}"))
    _put(path, said["vtt"])
    return Got("ready", "", path, cues)


def missing(call: K.Call) -> bool:
    return call.transcribed and not _place(call).exists()


def keep(call: K.Call, given: pathlib.Path) -> None:
    text = given.read_text(encoding="utf-8")
    if not V.parse(text):
        raise ValueError("전사에 말이 하나도 없다")
    _put(_place(call), text)


def _put(path: pathlib.Path, text: str) -> None:
    path.parent.mkdir(exist_ok=True)
    half = path.with_suffix(".part")
    half.write_text(text, encoding="utf-8", newline="")
    half.replace(path)
