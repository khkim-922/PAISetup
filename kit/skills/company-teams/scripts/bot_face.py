"""봇이 제 이름과 아이콘을 갖게 회사 Teams 에 이 사람의 봇 하나를 등록하고, 걷는다 — 걸음을 엮고 어디까지 됐나를 ``face.json`` 에 적는다.

부르는 꼴::

    got = make(name, icons)   # 등록하고 방에 붙이는 화면을 연다 — {"name", "link", "key_until"}. 된 데까지는 두고 이어서 하며, 다 됐으면 화면만 다시 연다
    drop()                # 등록한 앱 · 봇 · 키를 걷는다
    got = shown()         # 지금 등록된 것 — 없거나 덜 됐으면 {}

못 했으면 Failed 가 까닭을 들고, 다른 자리에서 이미 하는 중이면 Refused 다. 비밀 키는 ``bot_face_key`` 가 잠가 두고, 여기서 내는 값에는 안 든다.
"""

from __future__ import annotations

import functools
import os
import time
from collections.abc import Callable

import bot_face_key as Y
import bot_face_run as N
import bot_icon as I
import bot_settings as S
import teams_rooms as R
from bot_run import DETAIL_CHARS, Failed

BOOK = "face.json"            # clientId · teamsAppId · bot · until(키가 끝나는 때) · link · name
LOCK = "face.lock"
BUSY = "등록이나 걷기를 이미 하는 중이다 — 브라우저에 뜬 로그인을 마치고 끝나기를 기다린다"
KEPT = {"entra": ("clientId",), "app": ("teamsAppId",), "done": ("link",)}      # 걸음마다 적어 둘 칸
GONE = {"nobot": "bot", "noapp": "teamsAppId"}                                  # 걸음마다 지울 칸
STILL = ". 답은 지금처럼 켠 분 이름으로 나갑니다"
AGAIN = STILL + ". 다시 하시면 된 데까지는 두고 이어서 합니다"
WHY = {                       # bot_face.mjs 의 failed.at 마다 사람에게 할 말
    "login": "회사 계정 로그인을 마치지 못했습니다" + AGAIN,
    "allow": "회사가 이 계정으로 앱을 등록하는 것을 허락하지 않습니다" + STILL,
    "policy": "회사 정책이 Teams 에 내 앱을 올리는 것을 막아 두었습니다" + STILL,
    "entra": "회사 계정에 봇을 등록하지 못했습니다(회사가 사원의 앱 등록을 막아 두었을 수 있습니다)" + AGAIN,
    "key": "봇의 비밀 키를 받지 못했습니다" + AGAIN,
    "app": "Teams 에 봇의 이름과 아이콘을 올리지 못했습니다" + AGAIN,
    "bot": "올린 앱을 봇으로 켜지 못했습니다" + AGAIN,
    "drop": "등록한 봇을 다 걷지 못했습니다. 다시 하시면 남은 것을 이어서 걷습니다",
}
CUT = "등록하다 끊겼습니다(로그인을 기다리다 시간이 지났을 수 있습니다)" + AGAIN


def _run(job: dict, book: dict, last: str) -> None:
    """한 판을 돌리며 된 걸음을 바로 적는다 — ``last`` 까지 못 갔으면 Failed."""
    for row in N.steps(job):
        step = row["step"]
        S.note(f"face {step} {row.get('at', '')} {row.get('why', '')[:DETAIL_CHARS]}".rstrip())
        if step == "failed":
            raise Failed(WHY[row["at"]], row["why"][:DETAIL_CHARS])      # 서버의 오류 번호는 앞에 선다
        if step == "key":
            Y.lock(row["secret"])
            book["until"] = row["until"]
        if step == "bot":
            book["bot"] = True
        book.update({k: row[k] for k in KEPT.get(step, ())})
        book.pop(GONE.get(step), None)
        S.save(BOOK, book)
        if step == last:
            return
    raise Failed(CUT)


def _key_stands(book: dict) -> bool:
    return book.get("until", "") > time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()) and bool(Y.unlock())


def _alone(do: Callable) -> Callable:
    """두 자리에서 함께 하면 앱이 둘 선다 — 하나만 한다."""
    @functools.wraps(do)
    def one(*given):
        with S.only_one(LOCK) as free:
            if not free:
                raise R.Refused(BUSY)
            return do(*given)
    return one


@_alone
def make(name: str, icons: I.Icons) -> dict[str, str]:
    book = S.load(BOOK, {})
    if not (book.get("link") and _key_stands(book)):
        if not book.get("clientId"):
            book["name"] = name            # 이미 선 앱은 그때의 이름으로 잇는다
        _run({"do": "make", "name": book["name"], "color": str(icons.color), "outline": str(icons.line),
              "clientId": book.get("clientId", ""), "teamsAppId": book.get("teamsAppId", ""), "key": _key_stands(book), "bot": book.get("bot", False)}, book, "done")
    os.startfile(book["link"])
    return shown()


@_alone
def drop() -> None:
    book = S.load(BOOK, {})
    book.pop("link", None)        # 걷다 멈춘 것은 다 된 등록이 아니다
    S.save(BOOK, book)
    if book.get("clientId"):
        _run({"do": "drop", "clientId": book["clientId"], "teamsAppId": book.get("teamsAppId", "")}, book, "dropped")
    Y.drop()
    S.save(BOOK, {})


def shown() -> dict[str, str]:
    book = S.load(BOOK, {})
    return {"name": book["name"], "link": book["link"], "key_until": book["until"][:10]} if book.get("link") else {}
