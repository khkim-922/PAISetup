"""에이전트가 제 이름과 아이콘(그림은 ``agent_icon`` 이 뽑는다)을 갖게 회사 Teams 에 그 에이전트를 등록하고 방에 붙이고, 걷는다 — 걸음을 엮고 어디까지 됐나를 ``face.json`` 에 적는다.

부르는 꼴::

    got = make(bot, name, icons, convs)   # 등록하고 그 방들에 붙인다 — shown() 에 이번에 붙인 · 못 붙인 방을 더해 낸다. 된 데까지는 두고 이어서 한다
    left = drop(bot, anyway)   # 붙인 방에서 떼고 깐 앱을 지운 뒤 등록한 앱 · 에이전트 · 키를 걷는다 — 못 걷은 것이 있으면 그것을 내고 등록은 둔다. anyway 면 두고 걷는다
    why = enter(bot, conv)   # 이미 등록한 에이전트를 방 하나에 붙인다 — 붙었으면 "", 아니면 까닭
    left(bot, conv)          # 에이전트가 그 방에 없다고 서버가 말했다 — 붙인 방에서 뺀다
    got = shown(bot)         # 지금 등록된 것 — 없거나 덜 됐으면 {}
    begun(bot)               # 걷을 것이 남았나 — 하다 멈춘 등록도 든다

``bot`` 은 전용 에이전트의 id(``agent_clerk_book``)이고, 비서(나의 에이전트)면 "" 이다. 장부 · 키 · 꾸러미가 에이전트마다 따로 선다.

못 했으면 Failed 가 까닭을 들고, 다른 자리에서 이미 하는 중이면 Refused 다. 비밀 키는 ``agent_face_key`` 가 잠가 두고, 여기서 내는 값에는 안 든다.
방에 붙이고 떼는 일은 ``agent_face_web`` 이 웹 Teams 에서 하고, 됐는지는 에이전트의 자격으로 서버에 물어 본다(``agent_connector.inside``) — 화면은 판마다 달라 「됐다」를 못 가린다. 등록을
먼저 걷으면 방에 남은 에이전트를 물을 길도 뗄 길도 없어, 방이 다 비워진 뒤에 걷는다.
"""

from __future__ import annotations

import functools
import pathlib
import time
from collections.abc import Callable

import agent_connector as C
import agent_face_key as Y
import agent_face_run as N
import agent_face_web as WEB
import agent_icon as I
import agent_settings as S
import teams_graph as G
import teams_rooms as R
from agent_connector import BOOK
from agent_run import DETAIL_CHARS, Failed

# 장부(BOOK)의 칸 — clientId · teamsAppId · bot · until(키가 끝나는 때) · link(다 된 등록에만 선다) · name · rooms(에이전트가 있거나 있을 수 있는 방) · uploaded(웹 Teams 에 앱을 올렸다)
LOCK = "face.lock"
ZIP = "face.zip"              # 웹 Teams 에 올리는 앱 꾸러미 — 등록을 걷을 때 함께 지운다
BUSY = "등록이나 걷기를 이미 하는 중이다 — 브라우저에 뜬 로그인을 마치고 끝나기를 기다린다"
KEPT = {"entra": ("clientId",), "app": ("teamsAppId",), "done": ("link",)}      # 걸음마다 적어 둘 칸
GONE = {"nobot": "bot", "noapp": "teamsAppId"}                                  # 걸음마다 지울 칸
STILL = ". 등록하기 전까지는 답이 켠 분 이름으로 나갑니다"
AGAIN = STILL + ". 다시 하시면 된 데까지는 두고 이어서 합니다"
WHY = {                       # agent_face.mjs 의 failed.at 마다 사람에게 할 말
    "login": "회사 계정 로그인을 마치지 못했습니다" + AGAIN,
    "allow": "회사가 이 계정으로 앱을 등록하는 것을 허락하지 않습니다" + STILL,
    "policy": "회사 정책이 Teams 에 내 앱을 올리는 것을 막아 두었습니다" + STILL,
    "entra": "회사 계정에 에이전트를 등록하지 못했습니다(회사가 사원의 앱 등록을 막아 두었을 수 있습니다)" + AGAIN,
    "key": "에이전트의 비밀 키를 받지 못했습니다" + AGAIN,
    "app": "Teams 에 에이전트의 이름과 아이콘을 올리지 못했습니다" + AGAIN,
    "bot": "올린 앱을 에이전트로 켜지 못했습니다" + AGAIN,
    "drop": "등록한 에이전트를 다 걷지 못했습니다. 다시 하시면 남은 것을 이어서 걷습니다",
    "zip": "에이전트의 앱 꾸러미를 짓지 못했습니다. 다시 하시면 이어서 합니다",
}
NO_ICON = "에이전트의 아이콘이 이 PC 에 없습니다"
SEEN_TRIES, SEEN_S = 10, 3      # 붙이거나 뗀 것이 방의 참여자에 서기까지
CUT = "등록하다 끊겼습니다(로그인을 기다리다 시간이 지났을 수 있습니다)" + AGAIN


def _load(bot: str) -> dict:
    return S.load(S.of_bot(bot, BOOK), {})


def _save(bot: str, book: dict) -> None:
    S.save(S.of_bot(bot, BOOK), book)


def _run(bot: str, job: dict, book: dict, last: str) -> None:
    """한 판을 돌리며 된 걸음을 바로 적는다 — ``last`` 까지 못 갔으면 Failed."""
    for row in N.steps(job):
        step = row["step"]
        S.note(f"face {step} {row.get('at', '')} {row.get('why', '')[:DETAIL_CHARS]}".rstrip())
        if step == "failed":
            raise Failed(WHY[row["at"]], row["why"][:DETAIL_CHARS])      # 서버의 오류 번호는 앞에 선다
        if step == "key":
            Y.lock(row["secret"], bot)
            book["until"] = row["until"]
        if step == "bot":
            book["bot"] = True
        book.update({k: row[k] for k in KEPT.get(step, ())})
        book.pop(GONE.get(step), None)
        _save(bot, book)
        if step == last:
            return
    raise Failed(CUT)


def _key_stands(bot: str, book: dict) -> bool:
    return book.get("until", "") > time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()) and bool(Y.unlock(bot))


def _alone(do: Callable) -> Callable:
    """두 자리에서 함께 하면 앱이 둘 선다 — 하나만 한다."""
    @functools.wraps(do)
    def one(*given):
        with S.only_one(LOCK) as free:
            if not free:
                raise R.Refused(BUSY)
            return do(*given)
    return one


def _packed(bot: str, book: dict, icons: I.Icons) -> pathlib.Path:
    """웹 Teams 에 올릴 앱 꾸러미 — 등록한 에이전트의 것으로 한 번 짓고 둔다."""
    out = G.home() / S.of_bot(bot, ZIP)
    if not out.exists():
        _run(bot, {"do": "zip", "clientId": book["clientId"], "name": book["name"], "color": str(icons.color), "outline": str(icons.line), "out": str(out)}, book, "zip")
    return out


def _settled(bot: str, got: WEB.Done, there: bool) -> WEB.Done:
    """웹 Teams 가 못 가린 방을 서버에 물어 가른다 — ``there`` 는 되었을 때 에이전트가 방에 있나."""
    done, unsure = list(got.done), dict(got.unsure)
    for n in range(SEEN_TRIES if unsure else 0):
        time.sleep(SEEN_S if n else 0)
        for conv in [c for c in unsure if C.inside(bot, c) is there]:
            done.append(conv)
            del unsure[conv]
        if not unsure:
            break
    return got._replace(done=done, unsure=unsure)


def _attach(bot: str, book: dict, icons: I.Icons, convs: list[str]) -> dict:
    """에이전트가 아직 없는 방에 붙이고 적는다 — 사람에게 보일 방 이름으로 붙인 · 못 붙인 · 됐는지 모르는 방을 낸다. 됐는지 모르는 방도 걷을 때 보게 rooms 에 든다."""
    convs = list(dict.fromkeys(convs))
    here = [c for c in convs if C.inside(bot, c)]
    want = [c for c in convs if c not in here]
    got = WEB.Done([], {}, {})
    if want:
        book["uploaded"] = True
        _save(bot, book)
        got = _settled(bot, WEB.attach(_packed(bot, book, icons), book["name"], want), True)
    with S.HELD:
        rooms = _load(bot).get("rooms", [])      # 붙이는 몇 분 사이에 빠진 방이 있을 수 있다
        book["rooms"] = list(dict.fromkeys([*rooms, *here, *got.done, *got.unsure]))
        _save(bot, book)
    S.note(f"face attach {len(here)} there · {len(got.done)} ok · {len(got.failed)} failed · {len(got.unsure)} unsure")
    named = S.called_room
    return {"attached": [named(c) for c in (*here, *got.done)], "not_attached": {named(c): w for c, w in got.failed.items()},
            "unsure": {named(c): w for c, w in got.unsure.items()}} if convs else {}


@_alone
def make(bot: str, name: str, icons: I.Icons, convs: list[str]) -> dict:
    book = _load(bot)
    if not (book.get("link") and _key_stands(bot, book)):
        if not book.get("clientId"):
            book["name"] = name            # 이미 선 앱은 그때의 이름으로 잇는다
        _run(bot, {"do": "make", "name": book["name"], "color": str(icons.color), "outline": str(icons.line),
              "clientId": book.get("clientId", ""), "teamsAppId": book.get("teamsAppId", ""), "key": _key_stands(bot, book), "bot": book.get("bot", False)}, book, "done")
    attached = _attach(bot, book, icons, convs)
    return {**shown(bot), **attached}


@_alone
def enter(bot: str, conv: str) -> str:
    icons = I.drawn(bot)
    if not icons and not (G.home() / S.of_bot(bot, ZIP)).exists():
        return NO_ICON
    got = _attach(bot, _load(bot), icons, [conv])
    if got["unsure"]:      # 섰다고 적어 두면 다시 들어가 보지 않는다
        left(bot, conv)
    return "" if got["attached"] else next(iter({**got["not_attached"], **got["unsure"]}.values()))


def left(bot: str, conv: str) -> None:
    with S.HELD:
        book = _load(bot)
        _save(bot, {**book, "rooms": [c for c in book.get("rooms", []) if c != conv]})


def _detached(bot: str, book: dict) -> dict[str, str]:
    """붙인 방에서 뗀다 — 못 뗀 방과 까닭을 낸다. 사람이 이미 뺀 방은 웹 Teams 를 안 띄운다."""
    stay = [c for c in book.get("rooms", []) if C.inside(bot, c) is not False]
    got = _settled(bot, WEB.detach(book["name"], stay), False) if stay else WEB.Done([], {}, {})
    book["rooms"] = [c for c in stay if c not in got.done]
    _save(bot, book)
    return {S.called_room(c): w for c, w in {**got.failed, **got.unsure}.items()}


def _uninstalled(bot: str, book: dict) -> dict[str, str]:
    """웹 Teams 에 깐 앱을 지운다 — 못 지웠으면 그 까닭을 낸다."""
    if not book.get("uploaded"):
        return {}
    got = WEB.uninstall(book["name"])
    if got.done:
        book.pop("uploaded")
        _save(bot, book)
    return {f"깐 앱 「{a}」": w for a, w in {**got.failed, **got.unsure}.items()}


@_alone
def drop(bot: str, anyway: bool = False) -> dict[str, str]:
    book = _load(bot)
    left = {**_detached(bot, book), **_uninstalled(bot, book)}
    if left and not anyway:
        return left
    book.pop("link", None)        # 걷다 멈춘 것은 다 된 등록이 아니다
    _save(bot, book)
    if book.get("clientId"):
        _run(bot, {"do": "drop", "clientId": book["clientId"], "teamsAppId": book.get("teamsAppId", "")}, book, "dropped")
    Y.drop(bot)
    (G.home() / S.of_bot(bot, ZIP)).unlink(missing_ok=True)
    _save(bot, {})
    return left


def begun(bot: str) -> bool:
    book = _load(bot)
    return bool(book.get("clientId") or book.get("rooms") or book.get("uploaded"))


def shown(bot: str) -> dict[str, str]:
    book = _load(bot)
    return {"name": book["name"], "link": book["link"], "key_until": book["until"][:10], "rooms": [S.called_room(c) for c in book.get("rooms", [])]} if book.get("link") else {}
