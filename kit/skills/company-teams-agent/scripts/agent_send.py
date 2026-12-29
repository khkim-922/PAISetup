"""에이전트의 글을 에이전트의 이름과 아이콘으로 올린다 — 아직 그 방에 없으면 먼저 들어가고(``agent_stand``), 그 방에서 처음 말하면 누구의 에이전트인지 밝힌다(``agent_intro``).

부르는 꼴::

    got = send(conv, text, reply_to, files=…, links=…, people=…, bot=…, wanted=…)      # ``teams_send.Sent``. ``bot`` 은 전용 에이전트의 id, 비서면 "". ``wanted()`` 가 거짓이면 들어간 뒤라도 안 올린다. ``tell=False`` 면 못 올린 것을 부르는 쪽이 켠 사람에게 말한다
    needs_login(conv, bot)      # 켠 사람의 로그인을 이어야 이 방에 글이 가나 — 등록한 에이전트는 제 자격으로 올린다

등록한 에이전트는 켠 사람의 이름으로 돌아가지 않는다 — 못 올린 글은 까닭과 함께 켠 사람에게만 알린다. 켠 사람의 이름을 쓰는 자리는 둘이다: 아직 등록하지 않았거나, 에이전트와의 1:1 방이 아직 없어 「나에게 채팅」에
적을 때다(켠 사람만 본다). 에이전트의 이름으로 올리는 글은 앞의 표에서 이름을 뗀다 — 보낸 이가 이미 그 이름이다. 에이전트는 단체방에 파일을 못 올린다 — 작은 그림은 글에 넣고, 나머지는 켠 사람의 OneDrive 에
올려 방 사람에게 연 뒤 링크로 건넨다. 한 번 올라간 파일은 다시 안 올린다.
"""

from __future__ import annotations

import contextlib
import threading
from collections.abc import Callable

import agent_activity as A
import agent_home as H
import agent_intro as N
import agent_marks as M
import agent_settings as S
import agent_stand as J
import teams_body as B
import teams_bot as C
import teams_cache as T
import teams_files as F
import teams_graph as G
import teams_rooms as R
import teams_send as D
from agent_settings import note
from teams_shelf import shelf

WENT = {"sent", "unknown"}   # 간 것으로 치는 상태 — 갔는지 모르는 글도 다시 안 보낸다
LATER = {"busy", "offline", "login", "consent"}      # 저절로, 또는 켠 사람이 로그인이나 허락을 이으면 풀린다 — 부르는 쪽이 다시 하거나 말한다
SHUT, DROPPED = "shut", "dropped"      # 못 올렸고 다시 해도 안 된다(켠 사람에게 알렸다) · 들어가는 사이 그만두라고 하셨다
LOGIN = G.Outcome("login")
PICTURE_BYTES = 1024 * 1024      # 에이전트가 글에 넣을 수 있는 그림 하나의 위 — 넘으면 파일로 건넨다
NOT_POSTED = "「{room}」에 제 이름으로 글을 올리지 못해, 올리지 않았습니다(까닭: {why}). 올리려던 글입니다.\n{text}"
BLOCKED = "Teams 가 에이전트와의 1:1 채팅을 막아 두었습니다. 화면에 안 막힌 것으로 보여도, 에이전트를 눌러 「차단」했다가 「차단 해제」하시면 풀립니다"
REMOVED = "누군가 그 방에서 에이전트를 뺐습니다"
_FIRST = threading.Lock()      # 한 방에서 두 줄이 함께 처음 말하면 둘 다 소개한다
_LIFTED: dict[tuple, F.Up] = {}      # (방, 파일, 고친 때, 크기) → 이미 올린 것


def needs_login(conv: str, bot: str = "") -> bool:
    return G.login_needed() and (not C.face_name(bot) or _there(bot, conv) == R.SELF_CHAT)


def _there(bot: str, conv: str) -> str:
    return H.home() if conv == R.SELF_CHAT and not bot else conv


def _original(conv: str, message: int) -> T.Message | None:
    """답장을 걸 글 — 다른 방의 글이거나 캐시에 없으면 답장 없이 올린다."""
    try:
        return next((m for m in shelf.read().messages if m.conv == conv and m.id == message), None) if message else None
    except T.CacheError:
        return None


def _as_bot(bot: str, conv: str, text: str, reply_to: int, links, people: dict[str, str] | None, pictures=()) -> D.Sent:
    body = B.body_of(M.unnamed(text), people)
    ids = C.member_ids(bot, conv) if body.mentions else {}
    got = C.post(bot, conv, A.activity_of(body, links, _original(conv, reply_to), ids, pictures))
    message = str(got.body.get("id") or "") if got.state == "sent" else ""
    if message:
        D.remember(message)
    return D.Sent(got, conv, message)


def _lifted(conv: str, files: list[tuple]) -> tuple[tuple[F.Up, ...], G.Outcome | None]:
    """(OneDrive 에 올려 방 사람에게 연 파일, 못 올렸으면 그 까닭) — 앞에서 올린 것은 그것을 쓴다."""
    def key(path) -> tuple:
        at = path.stat()
        return conv, str(path), at.st_mtime_ns, at.st_size
    fresh = [x for x in files if key(x[0]) not in _LIFTED]
    if fresh:
        if stop := G.unasked("files") or (LOGIN if G.login_needed() else None):
            return (), stop
        got, ups = D.lifted(conv, fresh)
        if got.state != "sent":
            return ups, got
        _LIFTED.update(zip((key(path) for path, _ in fresh), ups))
    return tuple(_LIFTED[key(path)] for path, _ in files), None


def _post(bot: str, conv: str, text: str, reply_to: int, files, links, people) -> D.Sent:
    pictures, attached = D.cargo(files) if files else ([], [])
    inside = [x for x in pictures if x[0].stat().st_size <= PICTURE_BYTES]
    for shown in (inside, []) if inside else ([],):      # 그림이 든 글을 서버가 안 받으면 링크로 건넨다
        apart = [*attached, *((path, name) for path, name, kind in pictures if (path, name, kind) not in shown)]
        ups, stop = _lifted(conv, apart) if apart else ((), None)
        if stop:
            return D.Sent(stop, conv, files=ups)
        got = _as_bot(bot, conv, text, reply_to, [*links, *((up.name, up.link) for up in ups)], people, shown)._replace(files=ups)
        if got.state != "refused" or C.gone(got.got):
            break
    return got


def _tell_owner(bot: str, conv: str, text: str, why: str) -> None:
    """못 올린 글을 켠 사람에게 건넨다 — 켠 사람과의 1:1 방마저 막혔으면 「나에게 채팅」에 켠 사람의 이름으로 적는다. 켠 사람만 보는 방이고, 안 적으면 아무도 모른다."""
    home = H.home()
    said = f"{M.CHATTING.format(alias=S.alias_of(R.SELF_CHAT))} {NOT_POSTED.format(room=S.called_room(conv) if conv != home else H.called(), why=why.rstrip('.'), text=M.bare(text, [S.alias_of(conv)]))}"
    with contextlib.suppress(OSError, R.Refused):      # 알림이 안 가도 부르는 쪽은 결과를 받는다
        if (home in (conv, R.SELF_CHAT) or _as_bot("", home, said, 0, (), None).state not in WENT) and not G.login_needed():
            D.send(R.SELF_CHAT, said)


def send(conv: str, text: str, reply_to: int = 0, *, files=(), links=(), people: dict[str, str] | None = None, bot: str = "", wanted: Callable[[], bool] = lambda: True,
         tell: bool = True) -> D.Sent:
    conv = _there(bot, conv)
    if not C.face_name(bot) or conv == R.SELF_CHAT:
        if G.login_needed():      # 붙어 보면 로그인 창이 뜬다
            return D.Sent(LOGIN, conv)
        return _introducing(bot, conv, text, lambda said: D.send(conv, said, reply_to, files=files, links=links, people=people))
    got = _standing(bot, conv, text, wanted, lambda said: _post(bot, conv, said, reply_to, files, links, people))
    if got.state in WENT | LATER | {DROPPED}:
        return got
    note(f"face post {got.state} {got.got.why}")
    if files or reply_to and got.state != SHUT:      # 부르는 쪽이 파일이나 답장을 빼고 다시 올린다
        return got
    if tell:
        _tell_owner(bot, conv, text, BLOCKED if C.blocked(got.got) else got.got.why or got.state)
    return got._replace(got=got.got._replace(state=SHUT))


def _standing(bot: str, conv: str, text: str, wanted: Callable[[], bool], post: Callable[[str], D.Sent]) -> D.Sent:
    """그 방에 서서 올린다. 선 줄 알았는데 서버가 없다고 하면, 말한 적이 없는 방은 한 번 더 들어가 보고, 말한 적이 있으면 누가 뺀 것이라 다시 안 들어간다."""
    known = N.spoke(bot, conv)
    for last in ((True,) if known else (False, True)):
        stood = J.stand(bot, conv)
        if stood.state != "there":
            return D.Sent(stood, conv)
        if not wanted():
            return D.Sent(G.Outcome(DROPPED), conv)
        got = _introducing(bot, conv, text, post)
        if not C.gone(got.got):
            return got
        if not last:
            J.again(bot, conv)
    return D.Sent(G.Outcome(SHUT, REMOVED), conv)


def _introducing(bot: str, conv: str, text: str, post: Callable[[str], D.Sent]) -> D.Sent:
    if conv in (R.SELF_CHAT, H.home()) or N.spoke(bot, conv):
        return post(text)
    with _FIRST:
        said = N.introduced(bot, conv, text)
        got = post(said)
        if said != text and got.state in WENT:      # 켠 사람의 이름을 몰라 소개를 못 붙인 글은 소개로 안 친다
            N.met(bot, conv)
        return got
