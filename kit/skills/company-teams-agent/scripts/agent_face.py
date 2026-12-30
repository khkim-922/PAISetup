"""에이전트가 제 이름과 아이콘(그림은 ``agent_icon`` 이 뽑는다)을 갖게 회사 Teams 에 그 에이전트를 등록하고 방에 붙이고, 걷는다 — 걸음을 엮고 어디까지 됐나를 ``face.json`` 에 적는다.

부르는 꼴::

    got = make(bot, name, icons, convs)   # 등록해 켠 사람의 Teams 에 깔고 그 방들에 붙인다 — shown() 에 이번에 붙인 · 못 붙인 방을 더해 낸다. 된 데까지는 두고 이어서 한다.
                                          # 이미 다 된 등록이면 이름 · 아이콘 · 카드가 바뀌었거나 깔린 앱이 옛 판이거나 없을 때 새 판으로 간다. 선 것을 못 읽었으면 not_updated 에 까닭이 든다
                                          # 옛 판이 붙은 방은 old_rooms 로 내기만 한다. refit 이 떼고 못 붙인 방은 여기서도 이어서 붙인다
    got = refit(bot, icons, convs)        # 옛 판이 붙은 방(convs 를 주면 그 가운데)마다 떼고 곧바로 새 판을 붙인다 — 방 사람에게 나갔다 들어온 알림이 선다
    left = drop(bot, anyway)   # 붙인 방에서 떼고 깐 앱을 지운 뒤 등록한 앱 · 에이전트 · 키를 걷는다 — 못 걷은 것이 있으면 그것을 내고 등록은 둔다. anyway 면 두고 걷는다
    got = enter(bot, conv)   # 이미 등록한 에이전트를 방 하나에 붙인다 — ``Outcome`` 의 state 는 there(붙었다) · busy(웹 Teams 가 안 열려 아무것도 안 눌렀다) · shut(못 붙였다). 까닭은 why
    got = leave(bot, conv)   # 방 하나에서 뗀다. 등록은 그대로다 — state 는 gone(빠졌다) · busy(웹 Teams 가 안 열려 아무것도 안 눌렀다) · shut(못 빠졌거나 모른다). 까닭은 why
    left(bot, conv)          # 에이전트가 그 방에 없다고 서버가 말했다 — 붙인 방에서 뺀다
    got = shown(bot)         # 지금 등록된 것 — 없거나 덜 됐으면 {}

``bot`` 은 따로 등록한 에이전트의 id 이고, 나의 에이전트면 "" 이다. 장부 · 키 · 꾸러미가 에이전트마다 따로 선다.

못 했으면 Failed 가 까닭을 들고, 다른 자리에서 이미 하는 중이면 Refused 다. 비밀 키는 ``teams_bot_key`` 가 잠가 두고, 여기서 내는 값에는 안 든다.
앱을 등록하고 · 깔고 · 깔린 앱을 새 판으로 갈고 · 지우는 일은 서버에 바로 하고(``agent_face.mjs``), 방에 붙이고 떼는 일은 회사 계정이 받는 권한으로 되는 서버의 길이 없어 ``agent_face_web`` 이 웹 Teams 에서 한다.
붙었나 · 빠졌나는 에이전트의 자격으로 서버에 물어 본다(``teams_bot.inside``) — 화면은 판마다 달라 「됐다」를 못 가린다. 등록을
먼저 걷으면 방에 남은 에이전트를 물을 길도 뗄 길도 없어, 방이 다 비워진 뒤에 걷는다.
"""

from __future__ import annotations

import functools
import hashlib
import pathlib
import time
from collections.abc import Callable

import agent_face_run as N
import agent_face_web as WEB
import agent_icon as I
import agent_section as L
import agent_settings as S
import teams_bot as C
import teams_bot_key as Y
import teams_graph as G
import teams_rooms as R
from agent_run import DETAIL_CHARS, Failed
from teams_bot import BOOK
from teams_folder import of_bot

# 장부(BOOK)의 칸 — clientId · teamsAppId · bot · until(키가 끝나는 때) · link(다 된 등록에만 선다) · rooms(에이전트가 있거나 있을 수 있는 방)
# 켠 사람의 것: owner(등록할 때 로그인한 회사 계정의 id 와 이름) · chat(에이전트와의 1:1 방 열쇠 — 서버가 댔을 때만 선다)
# 등록한 앱의 것: name · card(앱 카드의 「만든 사람」 — ``MAKER_CARD``) · icon(그림 둘의 표지) · version(꾸러미의 판)
# 켠 사람의 Teams 에 깔린 앱의 것: uploaded(깔려 있거나 있을 수 있다) · installed(깔린 것을 본 판 — version 과 다르면 아직 옛 앱이다)
# · worn(Teams 화면에 선 옛 이름 — 이름을 바꿨는데 깔린 앱이 갈린 것을 아직 못 봤을 때만 선다)
# 방에 붙인 앱의 것: fitted({방: {version, name}} — 그 방에 붙인 꾸러미의 판과 이름) · off(``refit`` 이 떼고 아직 못 붙인 방 — rooms 에는 안 든다)
LOCK = "face.lock"
ZIP = "face.zip"              # 웹 Teams 에 올리는 앱 꾸러미 — 등록을 걷을 때 함께 지운다
BUSY = "등록이나 걷기를 이미 하는 중이다 — 브라우저에 뜬 로그인을 마치고 끝나기를 기다린다"
FIRST = "1.0.0"             # 처음 올리는 꾸러미의 판 — 카드를 고쳐 다시 올릴 때마다 끝 자리가 오른다
KEPT = {"login": ("owner",), "chat": ("chat",), "entra": ("clientId",), "app": ("teamsAppId",), "done": ("link",), "covered": ("name", "card", "icon"),
        "installed": ("installed", "uploaded"), "stale": ("uploaded",)}         # 걸음마다 적어 둘 칸
GONE = {"nobot": "bot", "noapp": "teamsAppId", "installed": "worn", "uninstalled": "uploaded", "dropping": "link"}      # 걸음마다 지울 칸 — 걷다 멈춘 것은 다 된 등록이 아니다
STILL = ". 등록을 마치기 전까지는 에이전트가 이 이름으로 일하지 않습니다"
AGAIN = STILL + ". 다시 하시면 된 데까지는 두고 이어서 합니다"
WHY = {                       # agent_face.mjs 의 failed.at 마다 사람에게 할 말
    "login": "회사 계정 로그인을 마치지 못했습니다" + AGAIN,
    "allow": "회사가 이 계정으로 앱을 등록하는 것을 허락하지 않습니다" + STILL,
    "policy": "회사 정책이 Teams 에 내 앱을 올리는 것을 막아 두었습니다" + STILL,
    "entra": "회사 계정에 에이전트를 등록하지 못했습니다(회사가 사원의 앱 등록을 막아 두었을 수 있습니다)" + AGAIN,
    "key": "에이전트의 비밀 키를 받지 못했습니다" + AGAIN,
    "app": "Teams 에 에이전트의 이름과 아이콘을 올리지 못했습니다" + AGAIN,
    "bot": "올린 앱을 에이전트로 켜지 못했습니다" + AGAIN,
    "rename": "에이전트의 이름을 바꾸지 못했습니다. 다시 하시면 이어서 합니다",
    "drop": "등록한 에이전트를 다 걷지 못했습니다. 다시 하시면 남은 것을 이어서 걷습니다",
    "zip": "에이전트의 앱 꾸러미를 짓지 못했습니다. 다시 하시면 이어서 합니다",
}
NO_ICON = "에이전트의 아이콘이 이 PC 에 없습니다"
REFIT_S = 240               # 이만큼 지나면 다음 방을 안 뗀다 — 부르는 쪽의 시한에 걸려 떼고 못 붙인 방을 남기지 않게
OUT = "방에서 뗐지만 다시 못 붙여 지금은 그 방에 없다 — face 를 다시 부르면 이어서 붙인다"
SEEN_TRIES, SEEN_S = 10, 3      # 붙이거나 뗀 것이 방의 참여자에 서기까지
CUT = "등록하다 끊겼습니다(로그인을 기다리다 시간이 지났을 수 있습니다)" + AGAIN
MAKER_NAME, MAKER_COMPANY = "김균한", "포스코퓨처엠"     # 이 스킬을 만든 사람 — 누가 켠 에이전트든 같다
MAKER_CHAT = "https://teams.microsoft.com/l/chat/0/0?users=kh.kim%40poscofuturem.com"      # 누르면 만든 사람과의 Teams 채팅이 열린다
# 에이전트 앱 카드의 「만든 사람」(manifest 의 developer) — manifest 는 세 주소 다 https 를 받고, 카드를 본 사람이 물을 곳은 만든 사람이다
MAKER_CARD = {"name": f"{MAKER_NAME} ({MAKER_COMPANY})", "websiteUrl": MAKER_CHAT, "privacyUrl": MAKER_CHAT, "termsOfUseUrl": MAKER_CHAT}


def _load(bot: str) -> dict:
    return S.load(of_bot(bot, BOOK), {})


def _save(bot: str, book: dict) -> None:
    S.save(of_bot(bot, BOOK), book)


def _run(bot: str, job: dict, book: dict, *ends: str) -> dict[str, dict]:
    """한 판을 돌리며 된 걸음을 바로 적고 걸음마다 온 줄을 낸다 — ``ends`` 가운데 하나까지 못 갔으면 Failed."""
    said = {}
    for row in N.steps(job):
        step = row["step"]
        said[step] = row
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
        if step in ends:
            return said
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


def _mark(icons: I.Icons) -> str:
    return hashlib.sha256(icons.color.read_bytes() + icons.line.read_bytes()).hexdigest()


def _face(book: dict, icons: I.Icons) -> dict:
    """꾸러미를 짓는 할 일의 공통 칸 — 이름 · 그림 · 카드 · 판."""
    return {"name": book["name"], "color": str(icons.color), "outline": str(icons.line), "developer": book.get("card"), "version": book.get("version", FIRST)}


def _packed(bot: str, book: dict, icons: I.Icons) -> pathlib.Path:
    """웹 Teams 에 올릴 앱 꾸러미 — 등록한 에이전트의 것으로 한 번 짓고 둔다. 판을 올리면 ``_updated`` 가 지운다."""
    out = G.home() / of_bot(bot, ZIP)
    if not out.exists():
        _run(bot, {"do": "zip", "clientId": book["clientId"], **_face(book, icons), "out": str(out)}, book, "zip")
    return out


def _bumped(version: str) -> str:
    head, _, last = version.rpartition(".")
    return f"{head}.{int(last) + 1}"


def _updated(bot: str, book: dict, name: str, icons: I.Icons) -> str:
    """다 된 등록을 지금의 이름 · 아이콘 · 카드로 맞추고 깔린 앱도 그 판으로 간다 — 다 맞으면 "", 깔린 앱이 갈린 것을 못 읽었으면 그 까닭.
    ⚠ 판을 먼저 적는다 — 덮기가 서버에서는 되고 답만 못 받았어도 다음 판이 같은 판을 다른 꾸러미로 올리지 않는다."""
    want = {"name": name, "card": MAKER_CARD, "icon": _mark(icons)}
    changed = any(book.get(k) != v for k, v in want.items())
    if not changed and book.get("installed") == book.get("version", FIRST):
        return ""
    if changed:
        book["fitted"] = {**{c: {"version": book.get("version", FIRST), "name": _worn(book)} for c in book.get("rooms", [])}, **book.get("fitted", {})}      # 방에는 옛 이름으로 서 있다
        book["version"] = _bumped(book.get("version", FIRST))
        if book.get("uploaded") and name != book["name"]:
            book.setdefault("worn", book["name"])
        _save(bot, book)
        (G.home() / of_bot(bot, ZIP)).unlink(missing_ok=True)
    said = _run(bot, {"do": "update", "clientId": book["clientId"], **_face({**book, **want}, icons), "icon": want["icon"],
                      "renamed": name != book["name"]}, book, "done")
    return said["stale"]["why"][:DETAIL_CHARS] if "stale" in said else ""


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


def _attach(bot: str, book: dict, icons: I.Icons, convs: list[str]) -> WEB.Done:
    """에이전트가 아직 없는 방에 붙이고 적는다 — 이미 있던 방도 붙은 방으로 낸다. 됐는지 모르는 방도 걷을 때 보게 rooms 에 든다."""
    convs = list(dict.fromkeys(convs))
    here = [c for c in convs if C.inside(bot, c)]
    want = [c for c in convs if c not in here]
    got = WEB.Done([], {}, {})
    if want:
        fresh = not book.get("uploaded")
        book["uploaded"] = True
        _save(bot, book)
        got = _settled(bot, WEB.attach(_packed(bot, book, icons), book["name"], want), True)
        if fresh and got.done:          # 처음 깐 앱은 올린 그 판이다. 이미 깔린 것이 갈렸나는 여기서 모른다
            book["installed"] = book.get("version", FIRST)
    with S.HELD:
        now = _load(bot)                # 붙이는 몇 분 사이에 빠진 방이 있을 수 있다
        off = now.get("off", [])        # 뗀 것을 서버에서 본 방 — 거기 서 있으면 새로 붙은 것이고, 됐는지 모르면 다음에 다시 본다
        book["rooms"] = list(dict.fromkeys([*now.get("rooms", []), *here, *got.done, *(c for c in got.unsure if c not in off)]))
        book["off"] = [c for c in off if c not in book["rooms"]]
        book["fitted"] = {**now.get("fitted", {}), **dict.fromkeys([*got.done, *(c for c in here if c in off)], {"version": book.get("version", FIRST), "name": book["name"]})}
        _save(bot, book)
    S.note(f"face attach {len(here)} there · {len(got.done)} ok · {len(got.failed)} failed · {len(got.unsure)} unsure")
    return got._replace(done=[*here, *got.done])


def _named(got: WEB.Done) -> dict:
    """붙인 · 못 붙인 · 됐는지 모르는 방 — 사람에게 보일 방 이름으로."""
    named = S.called_room
    return {"attached": [named(c) for c in got.done], "not_attached": {named(c): w for c, w in got.failed.items()},
            "unsure": {named(c): w for c, w in got.unsure.items()}}


@_alone
def make(bot: str, name: str, icons: I.Icons, convs: list[str]) -> dict:
    book, said = _load(bot), {}
    if not (book.get("link") and _key_stands(bot, book)):
        if not book.get("clientId"):
            book.update(name=name, card=MAKER_CARD, icon=_mark(icons))            # 이미 선 앱은 그때의 이름 · 카드로 잇는다
        said = _run(bot, {"do": "make", **_face(book, icons),
              "clientId": book.get("clientId", ""), "teamsAppId": book.get("teamsAppId", ""), "key": _key_stands(bot, book), "bot": book.get("bot", False)}, book, "done")
    stale = said["stale"]["why"][:DETAIL_CHARS] if "stale" in said else _updated(bot, book, name, icons)        # 막 깔다 못 깐 것을 곧바로 또 깔지 않는다
    convs = [*convs, *book.get("off", [])]
    attached = _attach(bot, book, icons, convs)
    return {**shown(bot), **(_named(attached) if convs else {}), **({"not_updated": stale} if stale else {})}


def _old(book: dict) -> list[str]:
    """옛 판이 붙은 방 — 어느 판이 붙었나는 서버에 물을 길이 없어 붙일 때 적은 것으로 가른다. 적은 것이 없으면 처음 판으로 본다."""
    fitted = book.get("fitted", {})
    return [c for c in book.get("rooms", []) if fitted.get(c, {}).get("version", FIRST) != book.get("version", FIRST)]


@_alone
def refit(bot: str, icons: I.Icons, convs: list[str]) -> dict:
    """⚠ 손으로 올린 앱은 판 올림을 못 받아, 방에 붙은 앱은 새 꾸러미를 올려도 옛 카드 · 그림 그대로다 — 떼고 다시 붙여야 갈린다.
    뗀 방은 붙이기 전에 off 로 옮겨 적는다 — rooms 에 남기면 에이전트가 거기 있는 줄 알고 말하다 누가 뺀 것으로 읽는다."""
    book, end = _load(bot), time.monotonic() + REFIT_S
    want = [c for c in dict.fromkeys([*book.get("off", []), *_old(book)]) if not convs or c in convs]
    done, failed = [], {}
    while want and time.monotonic() < end:
        conv = want.pop(0)
        why = _swapped(bot, icons, conv)
        if why:
            failed[conv] = why
        elif why is not None:
            done.append(conv)
    S.note(f"face refit {len(done)} ok · {len(failed)} failed · {len(want)} later")
    named = S.called_room
    return {"refitted": [named(c) for c in done], "not_refitted": {named(c): w for c, w in failed.items()}, "later": [named(c) for c in want]}


def _swapped(bot: str, icons: I.Icons, conv: str) -> str | None:
    """방 하나를 새 판으로 바꾼다 — 바꿨으면 "", 못 바꿨으면 까닭, 사람이 이미 뺀 방이라 다시 안 넣었으면 None."""
    book = _load(bot)
    if conv not in book.get("off", []):
        if C.inside(bot, conv) is False:
            return left(bot, conv)
        got = _parted(bot, book, [conv])
        if not got.done:
            return _why(got, conv)
        book = _load(bot)
        book["rooms"], book["off"] = [c for c in book["rooms"] if c != conv], [*book.get("off", []), conv]
        _save(bot, book)
    got = _attach(bot, book, icons, [conv])
    return "" if got.done else f"{OUT} — {_why(got, conv)}"


def _why(got: WEB.Done, conv: str) -> str:
    return {**got.failed, **got.unsure}[conv]


@_alone
def enter(bot: str, conv: str) -> G.Outcome:
    icons = I.drawn(bot)
    if not icons and not (G.home() / of_bot(bot, ZIP)).exists():
        return G.Outcome("shut", NO_ICON)
    got = _attach(bot, _load(bot), icons, [conv])
    if got.unsure:      # 섰다고 적어 두면 다시 들어가 보지 않는다
        left(bot, conv)
    return G.Outcome("there") if got.done else G.Outcome("busy" if got.unopened else "shut", _why(got, conv))


@_alone
def leave(bot: str, conv: str) -> G.Outcome:
    if C.inside(bot, conv) is not False:      # 사람이 이미 뺀 방은 웹 Teams 를 안 띄운다
        got = _parted(bot, _load(bot), [conv])
        if got.unsure:      # 나갔는데 거기 있다고 적어 두면 다시 불러도 안 들어간다
            left(bot, conv)
        if not got.done:
            return G.Outcome("busy" if got.unopened else "shut", _why(got, conv))
    left(bot, conv)
    return G.Outcome("gone")


def left(bot: str, conv: str) -> None:
    with S.HELD:
        book = _load(bot)
        _save(bot, {**book, "rooms": [c for c in book.get("rooms", []) if c != conv]})


def _worn(book: dict) -> str:
    """Teams 화면에서 에이전트를 찾을 이름."""
    return book.get("worn", book["name"])


def _parted(bot: str, book: dict, convs: list[str]) -> WEB.Done:
    """방에서 뗀다 — 방마다 그 방에 선 이름으로 찾는다."""
    name = {c: book.get("fitted", {}).get(c, {}).get("name", _worn(book)) for c in convs}
    done, failed, unsure, unopened = [], {}, {}, False
    for worn in dict.fromkeys(name.values()):
        got = _settled(bot, WEB.detach(worn, [c for c in convs if name[c] == worn]), False)
        done += got.done
        failed |= got.failed
        unsure |= got.unsure
        unopened |= got.unopened
    return WEB.Done(done, failed, unsure, unopened)


def _detached(bot: str, book: dict) -> dict[str, str]:
    """붙인 방에서 뗀다 — 못 뗀 방과 까닭을 낸다. 사람이 이미 뺀 방은 웹 Teams 를 안 띄운다."""
    stay = [c for c in book.get("rooms", []) if C.inside(bot, c) is not False]
    got = _parted(bot, book, stay)
    book["rooms"] = [c for c in stay if c not in got.done]
    _save(bot, book)
    return {S.called_room(c): w for c, w in {**got.failed, **got.unsure}.items()}


def _uninstalled(bot: str, book: dict) -> dict[str, str]:
    """깐 앱을 웹 Teams 의 화면에서 지운다 — 서버의 길로 못 지웠을 때다. 못 지웠으면 그 까닭을 낸다."""
    if not book.get("uploaded"):
        return {}
    got = WEB.uninstall(_worn(book))
    if got.done:
        book.pop("uploaded")
        _save(bot, book)
    return {f"깐 앱 「{a}」": w for a, w in {**got.failed, **got.unsure}.items()}


@_alone
def drop(bot: str, anyway: bool = False) -> dict[str, str]:
    book = _load(bot)
    left = _detached(bot, book)
    if left and not anyway:
        return left
    job = {"do": "drop", "clientId": book.get("clientId", ""), "teamsAppId": book.get("teamsAppId", "")}
    if job["clientId"] and "kept" in _run(bot, {**job, "uploaded": bool(book.get("uploaded"))}, book, "dropped", "kept"):
        left |= _uninstalled(bot, book)
        if left and not anyway:
            return left
        _run(bot, job, book, "dropped")
    L.out(book.get("clientId", ""))
    Y.drop(bot)
    (G.home() / of_bot(bot, ZIP)).unlink(missing_ok=True)
    _save(bot, {})
    return left


def shown(bot: str) -> dict[str, str]:
    book = _load(bot)
    return {"name": book["name"], "link": book["link"], "key_until": book["until"][:10], "rooms": [S.called_room(c) for c in book.get("rooms", [])],
            "old_rooms": [S.called_room(c) for c in _old(book)]} if book.get("link") else {}
