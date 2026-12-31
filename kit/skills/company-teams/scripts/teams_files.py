"""내 OneDrive 에 파일을 올려 그 방 사람에게 열어 주고(누가 열 수 있고 못 여는지의 말 ``opens`` 도 여기서 짓는다), 방에 올라온 파일을 받는다 — 붙은 줄(``teams_graph.Line``) 위에서 돈다.

부르는 꼴::

    got, up = put(line, path, name)              # 그 이름 그대로 올린다 — 같은 이름이 있으면 새 폴더에 앉힌다(덮지 않는다)
    got, up, opens = share(line, up, members)    # 방 사람만 읽게, 안 되면 회사 로그인한 사람만 읽는 링크로. ``opens`` 는 누가 여나를 말하는 한 줄
    got = fetch(line, link, to)                  # 방에 올라온 파일의 링크 → 내 PC 의 파일
    got = saved(line, "drives/…/content", to)    # 서버 주소의 내용 → 내 PC 의 파일
    path = seat_for(folder, name)                # 받을 자리 — 있는 것을 안 덮는 이름
    size = size_of(path)                         # 올릴 수 있는 파일인가 — 못 올릴 것이면 ``Refused``

``got`` 은 ``Outcome`` 이고 ``sent`` 가 됐다는 뜻이다. 회사 밖에서 열리는 링크는 어느 갈래도 안 짓는다.
"""

from __future__ import annotations

import base64
import os
import pathlib
import re
import tempfile
import time
import urllib.parse
from typing import NamedTuple

from teams_graph import Line, Outcome, my_id, room_path
from teams_rooms import Refused

FOLDER = "Microsoft Teams Chat Files"      # Teams 앱이 채팅에 붙인 파일을 두는 그 폴더
MOST_BYTES = 250 * 1024 * 1024             # 한 번에 올리는 길(PUT content)의 위
SAVE_ROOT = pathlib.Path(tempfile.gettempdir()) / "paisetup-teams-files"     # 받는 자리
NOT_A_NAME = re.compile(r'[<>:"/\\|?*\x00-\x1f]')
FETCH_S = 600                              # 큰 파일 하나가 오가는 동안
FETCHED = "path 의 파일을 그대로 읽는다 — 안 열리는 오피스 문서는 DRM 에 감긴 것이라 스킬 drm-office-read 로 연다"
NOT_GOT = {"broken": "받기 전에 멈췄다", "unknown": "받다가 끊겼다 — 다시 불러도 된다"}
FIELDS = "?$select=id,name,eTag,webUrl,webDavUrl,createdBy"
GUID = re.compile(r"[0-9a-fA-F]{8}(?:-[0-9a-fA-F]{4}){3}-[0-9a-fA-F]{12}")
GRAPH = "https://graph.microsoft.com/v1.0/"
OPENS_ANYONE = "회사 로그인을 한 사람이면 이 링크로 누구나 읽을 수 있다(방 사람만으로 좁히기는 서버가 거절했다)"


class Up(NamedTuple):
    """올린 파일 하나 — ``guid`` 와 ``url`` 이 글에 붙일 때의 이름표고, ``link`` 는 사람이 여는 주소다."""
    name: str
    item: str
    guid: str
    url: str
    link: str
    mine: str = ""           # 올린 사람(나)의 id — 방 사람의 메일은 로그인 이름과 다를 수 있어 나를 이것으로도 가른다


class Members(NamedTuple):
    ids: list[str]           # 나를 뺀 회사 사람
    names: list[str]
    outside: int             # 회사 밖 사람의 수 — 이 손은 그분들께 안 연다
    mails: tuple[str, ...] = ()      # ``ids`` 의 차례대로 메일 주소 — 서버가 안 적었으면 ""


def _quoted(name: str) -> str:
    return urllib.parse.quote(name, safe="")


def _uploaded(line: Line, path: pathlib.Path, called: str) -> Outcome:
    """그 이름 그대로 올린다 — 앞서 보낸 같은 이름의 파일이 있으면 때를 단 새 폴더에 앉힌다. 이름에 번호를 붙이면 받는 분이 처음 받는 파일을 「… 3」으로 본다."""
    keep = ":/content?@microsoft.graph.conflictBehavior=fail"
    at = f"me/drive/root:/{_quoted(FOLDER)}/{_quoted(called)}{keep}"
    got = line.ask("PUT", at, send=str(path))
    if got.status == 404:                       # 그 폴더가 아직 없다 — 이미 있다는 답(409)도 된 것이다
        line.ask("POST", "me/drive/root/children", {"name": FOLDER, "folder": {}, "@microsoft.graph.conflictBehavior": "fail"})
        got = line.ask("PUT", at, send=str(path))
    if got.status != 409:
        return got
    got = line.ask("POST", f"me/drive/root:/{_quoted(FOLDER)}:/children",
                   {"name": time.strftime("%Y-%m-%d %H%M%S"), "folder": {}, "@microsoft.graph.conflictBehavior": "rename"})
    if got.state != "sent":
        return got
    return line.ask("PUT", f"me/drive/items/{_quoted(got.body.get('id', ''))}:/{_quoted(called)}{keep}", send=str(path))


def put(line: Line, path: pathlib.Path, called: str) -> tuple[Outcome, Up | None]:
    got = _uploaded(line, path, called)
    if got.state != "sent":
        return got, None
    item = got.body.get("id", "")
    got = line.ask("GET", f"me/drive/items/{_quoted(item)}{FIELDS}")      # webDavUrl 은 골라 달라고 해야 온다
    name, link, guid = got.body.get("name") or called, got.body.get("webUrl", ""), GUID.search(got.body.get("eTag", ""))
    up = Up(name, item, guid.group().lower() if guid else "", got.body.get("webDavUrl", ""), link,
            ((got.body.get("createdBy") or {}).get("user") or {}).get("id", ""))
    if got.state == "sent" and not (up.guid and up.url):
        got = Outcome("broken", "올린 파일의 이름표(eTag · webDavUrl)가 답에 없다")
    return got, up


def members(line: Line, conv: str) -> tuple[Outcome, Members]:
    """그 방의 사람 — 회사 밖 사람은 수만 센다."""
    me, home = line.start.body.get("account", "").lower(), line.start.body.get("tenant", "").lower()
    mine = my_id()                               # 로그인 이름이 메일과 다른 회사가 있다
    ids, names, mails, outside = [], [], [], 0
    path = f"{room_path(conv)}/members"
    while path:
        got = line.ask("GET", path)
        if got.state != "sent":
            return got, Members([], [], 0)
        for m in got.body.get("value", []):
            if (m.get("email") or "").lower() == me or mine and (m.get("userId") or "").lower() == mine:
                continue
            if not m.get("userId") or (m.get("tenantId") or home).lower() != home:
                outside += 1
                continue
            ids.append(m["userId"])
            names.append(m.get("displayName") or m.get("email") or "")
            mails.append(m.get("email") or "")
        path = got.body.get("@odata.nextLink", "").removeprefix(GRAPH)
    return got, Members(ids, names, outside, tuple(mails))


def share(line: Line, up: Up, who: Members) -> tuple[Outcome, Up, str]:
    """올린 파일을 방 사람이 읽게 한다 — 알림 메일은 안 보낸다. 사람마다의 권한을 서버가 거절하면 회사 안 링크로 물러난다."""
    pairs = [(i, n) for i, n in zip(who.ids, who.names) if i.lower() != up.mine.lower()]
    who = who._replace(ids=[i for i, _ in pairs], names=[n for _, n in pairs])
    outside = f". 회사 밖 {who.outside} 명은 못 연다" if who.outside else ""
    if not who.ids:
        return Outcome("sent"), up, "나만 열 수 있다" + outside
    item = f"me/drive/items/{_quoted(up.item)}"
    got = line.ask("POST", f"{item}/invite", {"requireSignIn": True, "sendInvitation": False, "roles": ["read"],
                                              "recipients": [{"objectId": i} for i in who.ids]})
    if got.state == "sent":
        missed = sum("error" in v for v in got.body.get("value", []))
        said = f"{who.names[0]} 님만 읽을 수 있다" if len(who.ids) == 1 else f"이 방의 {len(who.ids) - missed} 명만 읽을 수 있다"
        if missed < len(who.ids):
            return got, up, said + (f"({missed} 명에게는 권한을 못 줬다)" if missed else "") + outside
    elif got.state != "refused":
        return got, up, ""
    got = line.ask("POST", f"{item}/createLink", {"type": "view", "scope": "organization"})
    url = (got.body.get("link") or {}).get("webUrl", "")
    if got.state == "sent" and not url:
        got = Outcome("broken", "회사 안 링크가 답에 없다")
    return got, up._replace(url=url, link=url), OPENS_ANYONE + outside


def fetch(line: Line, link: str, to: pathlib.Path) -> Outcome:
    share_id = "u!" + base64.urlsafe_b64encode(link.encode()).decode().rstrip("=")
    return saved(line, f"shares/{share_id}/driveItem/content", to)


def saved(line: Line, source: str, to: pathlib.Path) -> Outcome:
    """다 받은 것만 그 이름으로 선다."""
    part = to.with_name(to.name + ".part")
    try:
        got = line.ask("GET", source, save=str(part))
        if got.state == "sent":
            os.replace(part, to)
        return got
    finally:
        part.unlink(missing_ok=True)


def seat_for(folder: pathlib.Path, name: str) -> pathlib.Path:
    """아직 없는 이름 — 앞서 받은 것을 사람이 고쳤을 수 있어 덮지 않는다."""
    folder.mkdir(parents=True, exist_ok=True)
    path = free = folder / NOT_A_NAME.sub("_", name)
    n = 1
    while free.exists():
        n += 1
        free = path.with_name(f"{path.stem} ({n}){path.suffix}")
    return free


def size_of(path: pathlib.Path) -> int:
    if not path.is_file():
        raise Refused(f"올릴 파일이 없다: {path}")
    try:
        with open(path, "rb"):
            size = path.stat().st_size
    except OSError as e:
        raise Refused(f"파일을 못 읽었다({type(e).__name__}): {path} — 다른 프로그램이 열고 있으면 닫고 다시 부른다") from None
    if not size:
        raise Refused(f"빈 파일이라 못 올린다: {path}")
    if size > MOST_BYTES:
        raise Refused(f"파일이 너무 크다({size // 2**20} MB · {MOST_BYTES // 2**20} MB 까지): {path} — 사람이 직접 올린다")
    return size
