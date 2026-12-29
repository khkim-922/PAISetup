"""Teams 방에 글 하나를 보낸다 — 사람의 글 · 인용 답장 · Teams 에이전트의 답이 다 이 손을 지난다. 글은 ``teams_body`` 가 짓고, 요청은
``teams_graph.Line`` 이 내고, 파일은 ``teams_files`` 가 올린다.

부르는 꼴 — ``send(방 열쇠, 글, 원글 id, files=[(경로, 보일 이름)], links=[(제목, 주소)], people={이름: id})``. 방이 아직 없는 사람이면 방 열쇠 대신
``first=<그분의 회사 메일>`` 을 준다(1:1 방을 연다). ``opened(회사 메일)`` 은 글 없이 그 방만 열고, ``lifted(방 열쇠, files)`` 는 글 없이 파일만 올려 방 사람에게 연다. 내는 것은 ``Sent`` 고 ``state`` 는 ``teams_graph`` 의 낱말이다.

- 그림(PNG · JPEG · GIF)은 ``PICTURES_MOST`` 까지 글 안에, 나머지는 내 OneDrive 에 올려 글에 붙인다
- 보낸 글의 id 를 적어 둔다(``by_hand``) — Teams 에이전트가 제가 보낸 글을 사람의 말로 안 듣게
- 글은 파일이 다 오르고 열린 뒤에 딱 한 번 청한다 — 그 앞에서 멈추면 안 간 것이고, ``files`` 가 그때까지 올라간 것을 든다
"""

from __future__ import annotations

import base64
import contextlib
import pathlib
import urllib.parse
from typing import NamedTuple

import teams_body as B
import teams_files as F
import teams_graph as G
from teams_graph import ANSWER_S, Line, Outcome
from teams_rooms import SELF_CHAT, Refused

PICTURES_MOST = 4 * 1024 * 1024        # 글에 넣는 그림의 위 — 요청에 실리는 꼴(base64)로 다 더해서
PICTURE_HEADS = {b"\x89PNG\r\n\x1a\n": "image/png", b"\xff\xd8\xff": "image/jpeg", b"GIF8": "image/gif"}
SENT_BOOK, SENT_BYTES, SENT_KEPT = "sent.txt", 60_000, 2000      # 이 손이 보낸 글의 id 를 적는 파일 — 이만큼 커지면 가까운 것만 남긴다
UP_BYTES_S = 500_000                   # 느린 사내망에서 올라가는 빠르기 — 시한은 이만큼 넉넉히 잡는다


class Sent(NamedTuple):
    got: Outcome
    conv: str
    id: str = ""
    files: tuple[F.Up, ...] = ()       # OneDrive 에 올라간 것 — 글이 안 갔어도 남아 있다
    pictures: tuple[str, ...] = ()
    opens: str = ""                    # 붙인 파일을 누가 여나
    mentioned: tuple[str, ...] = ()    # 언급이 된 사람의 온 이름
    unnamed: tuple[str, ...] = ()      # 언급이 안 된 @이름

    @property
    def state(self) -> str:
        return self.got.state


class Cargo(NamedTuple):
    pictures: list[tuple[pathlib.Path, str, str]]     # 자리 · 이름 · 꼴
    files: list[tuple[pathlib.Path, str]]


def _kind(path: pathlib.Path) -> str:
    """그림이면 그 꼴 — 이름이 아니라 속으로 가른다. DRM 에 감긴 그림은 그림으로 안 선다."""
    with open(path, "rb") as f:
        head = f.read(8)
    return next((kind for start, kind in PICTURE_HEADS.items() if head.startswith(start)), "")


def cargo(given) -> Cargo:
    """보낼 파일을 글에 넣을 그림과 붙일 파일로 가른다 — 못 보낼 것은 아무것도 올리기 전에 ``Refused``."""
    pictures, files, room = [], [], PICTURES_MOST
    for path, name in dict.fromkeys((pathlib.Path(p).resolve(), name) for p, name in given):
        if not path.is_file():
            raise Refused(f"보낼 파일이 없다: {path}")
        try:
            size, kind = path.stat().st_size, _kind(path)
        except OSError as e:
            raise Refused(f"파일을 못 읽었다({type(e).__name__}): {path} — 다른 프로그램이 열고 있으면 닫고 다시 부른다") from None
        if not size:
            raise Refused(f"빈 파일이라 못 보낸다: {path}")
        if size > F.MOST_BYTES:
            raise Refused(f"파일이 너무 크다({size // 2**20} MB · {F.MOST_BYTES // 2**20} MB 까지): {path} — 사람이 Teams 에 직접 붙인다")
        encoded = (size + 2) // 3 * 4
        if kind and encoded <= room:
            room -= encoded
            pictures.append((path, name, kind))
        else:
            files.append((path, name))
    return Cargo(pictures, files)


def message_of(body: B.Body, links=(), pictures=(), ups=()) -> dict:
    """서버가 받는 글 하나(chatMessage) — 글 · 링크 · 그림 · 파일의 차례로 선다."""
    parts = [body.html] if body.html else []
    parts += [B.link_html(title, url) for title, url in links]
    parts += [f'<img src="../hostedContents/{n}/$value">' for n in range(1, len(pictures) + 1)]
    message = {"body": {"contentType": "html", "content": "<br>".join(parts) + "".join(f'<attachment id="{u.guid}"></attachment>' for u in ups)}}
    if body.mentions:
        message["mentions"] = body.mentions
    if pictures:
        message["hostedContents"] = [{"@microsoft.graph.temporaryId": str(n), "contentBytes": base64.b64encode(path.read_bytes()).decode(), "contentType": kind}
                                     for n, (path, _, kind) in enumerate(pictures, 1)]
    if ups:
        message["attachments"] = [{"id": u.guid, "contentType": "reference", "contentUrl": u.url, "name": u.name} for u in ups]
    return message


def request_of(conv: str, message: dict, reply_to: int = 0) -> tuple[str, dict]:
    path = f"{G.room_path(conv)}/messages"
    return (path + "/replyWithQuote", {"messageIds": [str(reply_to)], "replyMessage": message}) if reply_to else (path, message)


def open_chat(line: Line, email: str) -> tuple[Outcome, str]:
    """그 사람과의 1:1 방 — 이미 있으면 서버가 그 방을 낸다."""
    def one(who: str) -> dict:
        return {"@odata.type": "#microsoft.graph.aadUserConversationMember", "roles": ["owner"],
                "user@odata.bind": f"{F.GRAPH}users('{urllib.parse.quote(who, safe='@')}')"}
    got = line.ask("POST", "chats", {"chatType": "oneOnOne", "members": [one(line.start.body.get("account", "")), one(email)]})
    return got, got.body.get("id", "")


def opened(email: str) -> tuple[Outcome, str]:
    """글 없이 1:1 방만 연다 — 이미 있으면 서버가 그 방을 낸다."""
    with Line("send", "new-chat") as line:
        got, conv = open_chat(line, email)
    return (Outcome("broken", "연 방의 열쇠가 답에 없다") if got.state == "sent" and not conv else got), conv


def _raised(line: Line, conv: str, files: list[tuple[pathlib.Path, str]]) -> tuple[Outcome, list[F.Up], str]:
    """파일을 다 올려 방 사람에게 연다 — (마지막 결과, 올라간 것, 누가 여나)."""
    ups: list[F.Up] = []
    if conv == SELF_CHAT:
        got, who = Outcome("sent"), F.Members([], [], 0)
    else:
        got, who = F.members(line, conv)
    opens = []
    for path, name in files if got.state == "sent" else ():
        got, up = F.put(line, path, name)
        if up:
            ups.append(up)
        if got.state == "sent":
            got, ups[-1], said = F.share(line, up, who)
            opens.append(said)
        if got.state != "sent":
            break
    return got, ups, " · ".join(dict.fromkeys(opens))


def lifted(conv: str, files: list[tuple[pathlib.Path, str]]) -> tuple[Outcome, tuple[F.Up, ...]]:
    """글 없이 파일만 올려 방 사람에게 연다 — 글은 부르는 쪽이 링크로 건넨다."""
    with Line("send", "files", answer_s=ANSWER_S + sum(path.stat().st_size for path, _ in files) // UP_BYTES_S) as line:
        got, ups, _ = _raised(line, conv, files)
    return _not_yet(got), tuple(ups)


def _not_yet(got: Outcome) -> Outcome:
    """글을 청하기 전의 답 — 앞 걸음이 됐는지 몰라도 글은 확실히 안 갔다."""
    return got._replace(state="broken") if got.state == "unknown" else got


def remember(message: str) -> None:
    """보낸 글의 id 를 적는다 — 캐시에는 사람이 친 글과 똑같이 「내가 보낸 글」로, 에이전트의 이름으로 올린 것은 남의 글로 선다. 글은 안 적는다."""
    book = G.home() / SENT_BOOK
    with contextlib.suppress(OSError):
        if book.is_file() and book.stat().st_size > SENT_BYTES:
            book.write_text("\n".join(book.read_text(encoding="ascii").split()[-SENT_KEPT:]) + "\n", encoding="ascii")
        with open(book, "a", encoding="ascii") as f:
            f.write(f"{message}\n")


def by_hand(message: int) -> bool:
    """사람이 친 것이 아니라 이 손(채팅 명령 · 에이전트)이 보낸 글인가."""
    try:
        return str(message) in (G.home() / SENT_BOOK).read_text(encoding="ascii").split()
    except OSError:
        return False


def send(conv: str, text: str, reply_to: int = 0, *, files=(), links=(), people: dict[str, str] | None = None, first: str = "") -> Sent:
    pictures, attached = cargo(files)
    body = B.body_of(text, people)
    seconds = ANSWER_S + sum(path.stat().st_size for path, *_ in (*pictures, *attached)) // UP_BYTES_S
    with Line("send", *(["files"] if attached else []), *(["new-chat"] if first else []), answer_s=seconds) as line:
        if first:
            got, conv = open_chat(line, first)
            if got.state == "sent" and not conv:
                got = Outcome("broken", "연 방의 열쇠가 답에 없다")
            if got.state != "sent":
                return Sent(_not_yet(got), conv)
        ups, opens = [], ""
        if attached:
            got, ups, opens = _raised(line, conv, attached)
            if got.state != "sent":
                return Sent(_not_yet(got), conv, files=tuple(ups))
        got = line.ask("POST", *request_of(conv, message_of(body, links, pictures, ups), reply_to))
        if got.body.get("id"):
            remember(str(got.body["id"]))
    return Sent(got, conv, str(got.body.get("id") or ""), tuple(ups), tuple(name for _, name, _ in pictures), opens,
                tuple(m["mentioned"]["user"]["displayName"] for m in body.mentions), tuple(body.unnamed))
