"""공식 API(Microsoft Graph)에 붙어 요청을 내는 줄 하나 — 화면 · 키보드 · 마우스를 안 건드린다. 무엇을 보내나는 ``teams_send`` 가 든다.

부르는 꼴::

    with Line("send", "files") as line:           # 쓸 권한의 묶음(``ABILITIES``) — 한 번 붙어 요청 여럿을 낸다
        got = line.ask("POST", path, body)        # ``Outcome``. 못 붙었으면 부를 때마다 그 까닭이다
    check() · login("files")                      # 보내지 않고 붙어만 본다 · 사람 앞에 로그인 창을 띄운다
    left = login_all()                            # 아직 안 받은 허락을 창 하나로 다 받는다 — 못 받은 묶음마다의 ``Outcome``. 다 받았으면 {}
    unasked("files") · never_asked()              # 허락이 없으면 그 말 · 한 번도 안 물은 묶음들

``Outcome.state`` 는 닫힌 낱말이고 사람에게 할 말은 ``say`` 가 짓는다:

- ``sent`` 됐다(``body`` 는 서버의 답) · ``ok`` 붙었다
- 안 갔다 — ``busy``(서버가 잠깐 미뤘다) · ``offline``(망이 안 되거나 PC 가 바빠 못 붙었다 — 로그인은 그대로다) · ``refused``(서버가 거절했다) · ``login``(로그인이 없거나 끊겼다) ·
  ``consent``(그 묶음을 사람이 아직 허락하지 않았다) · ``module``(로그인 부품이 없다) · ``broken``(보내기 전에 깨졌다)
- ``unknown`` 갔는지 모른다 — 요청이 나간 뒤 답이 없거나 서버가 5xx 를 냈다. **다시 보내지 않는다** — 간 글은 못 거둔다

- 로그인은 윈도의 계정 관리자가 들고, 붙고 묻는 일은 자식 프로세스(``teams_graph_run.py``)가 한다 — 토큰은 그 밖으로 안 나온다. 어느 계정으로 붙었나만 적어 두고,
  적어 둔 것이 없으면 윈도에 든 회사 로그인으로 먼저 붙어 본다
- 못 붙으면 ``Line`` 이 스스로 잇는다 — 창 없이 다시 붙어 보고, 정말 끊겼거나 아직 안 받은 허락이면 로그인 창을 띄워 기다린 뒤 하던 일을 마저 한다. 부르는 쪽은 로그인을
  따로 묻지 않는다. 답이 없던 창은 한 시간 안에 저절로 또 안 띄운다(``login`` 을 부르면 띄운다)
- 글 보내기(``send``) 밖의 묶음은 허락받은 뒤에만 청한다 — 안 받은 권한을 청하는 것이 곧 창이다
- 받은 허락은 붙을 때마다 서버의 답에서 읽어 적는다(``_learned``) — 다른 길로 이미 받은 것을 두고 사람에게 창을 띄우지 않는다
"""

from __future__ import annotations

import contextlib
import json
import os
import pathlib
import queue
import subprocess
import sys
import threading
import time
import urllib.parse
from typing import NamedTuple

EP_LOGIN_SCRIPTS = pathlib.Path(__file__).resolve().parents[2] / "ep-login" / "scripts"   # 형제 스킬
if str(EP_LOGIN_SCRIPTS) not in sys.path:
    sys.path.append(str(EP_LOGIN_SCRIPTS))
from data_root import data_home  # noqa: E402

SCRIPT = pathlib.Path(__file__).resolve().parent / "teams_graph_run.py"
ABILITIES = {"send": ("ChatMessage.Send",), "files": ("Files.ReadWrite", "Chat.ReadBasic"), "new-chat": ("Chat.Create",),
             "sections": ("TeamworkSection.ReadWrite",), "room-apps": ("TeamsAppInstallation.ReadForChat",), "look-up": ("Sites.Read.All",)}
LOOKUP = "look-up"          # 내가 열 수 있는 파일을 찾고 받기 — 읽기만 한다. 고치는 권한은 「files」 의 내 OneDrive 뿐이다
ALL = "all"                # 묶음 전부를 한 번에
CALLED = {"send": "글 보내기", "files": "파일 붙이기와 받기", "new-chat": "채팅이 없던 분께 처음 보내기", "sections": "채팅 목록에 고정하기", "room-apps": "방에 먼저 와 있는 에이전트 보기", "look-up": "OneDrive · 팀 사이트의 파일 찾기"}
OTHER_WAY = {              # 회사가 그 허락을 안 줄 때 — 묶음마다
    "files": "회사가 이 허락을 안 주면 — PC 의 파일은 draft <방> <글> --file 로 그 방 입력칸에 붙여 넣어 둔다(Teams 창이 앞으로 나오니 먼저 사람에게 "
             "묻는다 · Enter 는 사람이). 문서함 문서는 --ecm 으로 링크를 보낸다",
    "new-chat": "회사가 이 허락을 안 주면 — 사람이 Teams 에서 그분께 먼저 한마디 보내 방을 열고, 그 방에 다시 부른다",
    "sections": "회사가 이 허락을 안 주면 — 사람이 Teams 채팅 목록에서 그 채팅을 우클릭해 고정한다",
    "room-apps": "회사가 이 허락을 안 주면 — 방에 와 있는 에이전트는 사람이 Teams 에서 그 방의 참가자 목록 「에이전트 및 봇」 으로 본다",
    "look-up": "회사가 이 허락을 안 주면 — 사람이 Teams 나 OneDrive 에서 그 파일을 찾아 이 PC 에 받아 주거나 채팅방에 올린다",
}
CONNECT_S = 30             # 조용히 붙는 걸음 하나 — 몇 초면 된다. 로그인에 들어간 뒤 넘으면 로그인 창이 떠 있는 것이다
SLOW = "Teams 에 제때 못 붙었다 — 이 PC 가 바쁘거나 망이 느리다"
LOGIN_S = 280              # 사람이 로그인 창에서 고르고 치는 동안
WINDOW_REST_S = 3600       # 답이 없던 로그인 창을 저절로 다시 띄우기까지
WINDOW_LOOK_S = 1          # 다른 손의 로그인 창이 끝났나 보는 사이
ALL_S = 540                # 창을 여럿 띄우게 돼도 이 안에 끝낸다 — 부르는 도구의 시한이 10 분이다
ANSWER_S = 60              # 요청 하나의 답 — 큰 파일을 싣는 줄은 부르는 쪽이 늘린다
SLACK_S = 15               # 셸이 제 시한에 걸려 그 말을 낼 틈
SENDING = "sending"        # 자식이 요청을 내기 직전에 내는 표지 줄
CONNECTING = "connecting"  # 로그인에 들어가기 직전에 내는 표지 줄
PARTS = "msal pymsalruntime truststore"      # 자식이 드는 파이썬 패키지 — 설치기가 함께 깐다
RECORD = "login-record.json"                # 마지막에 붙은 계정이 누구인가 — 토큰은 없다
SAID = {
    "ok": "Teams 보내기에 붙었다",
    "sent": "보냈다",
    "busy": "서버가 잠깐 요청을 미뤘다. 조금 뒤 다시 부른다",
    "offline": "지금 Teams 서버에 못 붙었다. 로그인이 끊긴 것은 아니다 — 네트워크를 보고 조금 뒤 다시 부른다",
    "refused": "서버가 거절했다",
    "login": "회사 계정 로그인이 없거나 끊겼다 — 이 PC 에 뜨는 로그인 창에서 마쳐야 한다. 사람에게 알리고 company_teams.py login --for all 을 부른다(그 창이 뜬다)",
    "consent": "이 일에는 글 보내기와 따로 회사 계정의 허락이 한 번 든다. 사람에게 알리고 company_teams.py login --for all 을 부른다(창이 뜬다 — 다른 일에 드는 "
               "허락까지 한 번에 받는다)",
    "module": f"Teams 로그인에 드는 파이썬 패키지가 이 PC 에 없다. 사람에게 알리고 python -m pip install {PARTS} 로 깐 뒤 다시 부른다",
    "broken": "보내기 전에 멈췄다",
    "unknown": "갔는지 모른다 — 다시 보내지 말고 그 방을 먼저 본다(간 글은 1 분 안에 read 에 뜬다)",
}
SIGN_IN = "PC 에 뜬 회사 계정 로그인 창에서 로그인을 마쳐 주셔야 합니다. 창이 없으면 PC 의 AI 에게 「Teams 로그인 이어 줘」라고 하시면 다시 뜹니다"
WHY_CHARS = 300


class Outcome(NamedTuple):
    state: str
    why: str = ""
    status: int = 0        # 서버가 낸 HTTP 상태 — 답을 못 받았으면 0
    body: dict = {}        # 서버의 답 — 붙은 답이면 account · tenant
    ability: str = ""      # consent 일 때 허락이 없는 묶음

    def say(self, other: dict[str, str] | None = None) -> str:
        """``other`` 는 보내기가 아닌 일에서 달리 말할 상태."""
        return (SAID | (other or {}))[self.state].format(self.ability) + (f" ({self.why})" if self.why else "")


def sign_in(state: str) -> str:
    """로그인이나 허락이 없어 못 한 일이면 채팅방의 사람에게 할 말."""
    return SIGN_IN if state in ("login", "consent") else ""


# ── 로그인 창 · 허락의 기록 ───────────────────────────────────────────────

def home() -> pathlib.Path:
    """허락의 기록이 사는 폴더 — Teams 에이전트의 자료도 여기 있다."""
    local = pathlib.Path(os.environ.get("LOCALAPPDATA") or pathlib.Path.home())
    d = data_home("company-teams-ai", local / "company-teams-ai")
    d.mkdir(parents=True, exist_ok=True)
    return d


def room_path(conv: str) -> str:
    """그 방의 서버 주소."""
    return f"chats/{urllib.parse.quote(conv, safe=':@')}"


def window_rests(name: str) -> bool:
    """그 로그인 창이 얼마 전에 떴고 아직 답을 못 받았나 — 저절로 띄우는 손은 그동안 또 띄우지 않는다."""
    try:
        return time.time() - (home() / f"{name}-window").stat().st_mtime < WINDOW_REST_S
    except FileNotFoundError:
        return False


def window_said(name: str, answered: bool, holder: str = "") -> None:
    """그 로그인 창에서 로그인이 섰다(``answered`` 참) · 아직이다(거짓)고 적는다. ``holder`` 는 창이 떠 있는 동안 그 창을 쥔 손이고, 닫혔으면 빈 글자다."""
    at = home() / f"{name}-window"
    if answered:
        at.unlink(missing_ok=True)
    else:
        at.write_text(holder, encoding="ascii")


def _me() -> str:
    return f"{os.getpid()}-{threading.get_ident()}"


def _window_elsewhere() -> bool:
    """다른 손이 띄운 로그인 창이 지금 떠 있나 — 그동안 붙어 보면 그 창에서 하는 로그인을 옛 기록으로 덮는다."""
    at = home() / "login-window"
    try:
        return at.read_text(encoding="ascii") not in ("", _me()) and time.time() - at.stat().st_mtime < LOGIN_S + CONNECT_S
    except FileNotFoundError:
        return False


def _last_record() -> dict:
    """앞에 붙었던 계정의 기록 — 붙은 적이 없으면 빈 표."""
    try:
        return json.loads((home() / RECORD).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def _keep_record(record: dict) -> None:
    """다른 줄이 반만 쓴 것을 읽지 않게 갈아 끼운다 — 그 순간 남이 쥐어 못 적어도 붙은 일은 그대로 간다(다음에 붙는 판이 다시 적는다)."""
    half = home() / f"{RECORD}.{_me()}"
    with contextlib.suppress(OSError):
        if record != _last_record():
            half.write_text(json.dumps(record), encoding="utf-8")
            half.replace(home() / RECORD)
    half.unlink(missing_ok=True)


def my_id() -> str:
    """붙은 계정의 회사 계정 번호 — 붙은 적이 없으면 빈 글자."""
    return _last_record().get("homeAccountId", "").partition(".")[0].lower()


def _consents() -> dict[str, str]:
    """묶음 → 빈 글자(허락받았다) · 마지막에 막힌 까닭. 없는 묶음은 물은 적이 없다."""
    try:
        return json.loads((home() / "consents.json").read_text(encoding="utf-8"))
    except FileNotFoundError:
        return {}


def _noted(ability: str, why: str) -> None:
    (home() / "consents.json").write_text(json.dumps({**_consents(), ability: why[:WHY_CHARS]}, ensure_ascii=False), encoding="utf-8")


def _forgotten(ability: str) -> None:
    (home() / "consents.json").write_text(json.dumps({a: why for a, why in _consents().items() if a != ability}, ensure_ascii=False), encoding="utf-8")


def _learned(granted: list[str]) -> None:
    """붙은 답에 권한이 다 든 묶음을 허락받은 것으로 적는다. 안 든 것은 안 받았다고 적지 않는다."""
    known = _consents()
    for ability, scopes in ABILITIES.items():
        if ability != "send" and known.get(ability) != "" and set(scopes) <= set(granted):
            _noted(ability, "")


def never_asked() -> list[str]:
    known = _consents()
    return [a for a in ABILITIES if a != "send" and a not in known]


_LOOKED = threading.Event()      # 이 프로세스가 받은 허락을 서버에서 읽었고, 그 뒤로 막힌 것이 없다
_ONE = threading.Lock()


def unasked(*abilities: str) -> Outcome | None:
    """사람이 아직 허락하지 않은 묶음이 있으면 그 말. 적어 둔 것이 없으면 창 없이 한 번 붙어 이미 받았는지 본다 — 그 뒤로는 허락이 새로 막힌 때만 다시 본다."""
    stop = _not_noted(*abilities)
    if not stop:
        return None
    with _ONE:
        if not _LOOKED.is_set():
            got = check()
            if got.state != "ok":      # 못 붙은 것이지 허락이 없는 것이 아니다
                return got
            _LOOKED.set()
    return _not_noted(*abilities)


def _not_noted(*abilities: str) -> Outcome | None:
    known = _consents()
    for a in abilities:
        if a != "send" and known.get(a) != "":
            return Outcome("consent", f"지난번에는 막혔다: {known[a]}" if a in known else "", ability=a)
    return None


# ── 자식 한 판 ────────────────────────────────────────────────────────

class Shell:
    """띄운 자식(``teams_graph_run.py``) 하나 — 줄을 넣고 받는다. ⚠ 이 프로세스만 끝낸다 — 로그인 창으로 뜬 브라우저는 사람의 것일 수 있다."""

    def __init__(self, mode: str, scopes: str, answer_s: int, flags: int, record: dict):
        env = os.environ | {"TEAMS_GRAPH_ACCOUNT": json.dumps(record) if record else ""}
        known = ",".join(dict.fromkeys(s for group in ABILITIES.values() for s in group))
        python = pathlib.Path(sys.executable).with_name("python.exe")      # 창 없는 파이썬에는 로그인 창이 기댈 콘솔이 없다
        self.proc = subprocess.Popen([str(python), "-X", "utf8", str(SCRIPT), mode, scopes, str(answer_s), known],
                                     stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, env=env, creationflags=flags)
        self.lines: queue.Queue[str | None] = queue.Queue()
        threading.Thread(target=self._read, daemon=True).start()

    def _read(self) -> None:
        for raw in self.proc.stdout:
            self.lines.put(raw.decode("utf-8", "replace").strip())
        self.lines.put(None)

    def write(self, line: str) -> None:
        try:
            self.proc.stdin.write(f"{line}\n".encode("ascii"))
            self.proc.stdin.flush()
        except OSError:
            pass                      # 읽기 전에 끝난 판 — 낸 줄이 까닭을 든다

    def next(self, seconds: float) -> str | None:
        """다음 줄 — 끝났으면 None, 시한을 넘기면 ``queue.Empty``."""
        return self.lines.get(timeout=seconds)

    def kill(self) -> None:
        self.proc.kill()
        self.proc.wait()

    def close(self) -> None:
        try:
            self.proc.stdin.close()
            self.proc.wait(SLACK_S)
        except (OSError, subprocess.TimeoutExpired):
            self.kill()


class Line:
    """붙은 줄 하나 — ``with`` 로 열고, 나올 때 셸을 끝낸다. ``start`` 는 붙은 결과다. ``run`` 은 로그인이나 허락이 없으면 창으로 이어 한 번 더 붙는다."""

    def __init__(self, *abilities: str, answer_s: int = ANSWER_S, mode: str = "run", connect_s: float = CONNECT_S, flags: int | None = None,
                 record: dict | None = None):
        self.abilities, self.answer_s, self.connect_s, self.mode, self.shell = abilities, answer_s, connect_s, mode, None
        self.late = False                      # 시한까지 안 붙었다 — 창을 띄운 줄이면 사람이 아직 안 누른 것이다
        self.flags = subprocess.CREATE_NO_WINDOW if flags is None else flags
        self.record = _last_record() if record is None else record
        while mode == "run" and _window_elsewhere():
            time.sleep(WINDOW_LOOK_S)
        self.start = self._joined()
        lost = self.start.state == "login" or self.start.state == "consent" and not self.start.why      # 까닭이 적힌 허락은 앞서 막힌 것이라 저절로 다시 안 청한다
        if mode == "run" and lost and login(*abilities, asked=False).state == "ok":
            self.start = self._joined()

    def __enter__(self) -> Line:
        return self

    def __exit__(self, *exc) -> None:
        if self.shell:
            self.shell.close()

    def _joined(self) -> Outcome:
        return (unasked(*self.abilities) if self.mode == "run" else None) or self._open()

    def _open(self) -> Outcome:
        self.shell = Shell(self.mode, ",".join(s for a in self.abilities for s in ABILITIES[a]), self.answer_s, self.flags, self.record)
        said, mark, over = self._heard(self.connect_s)
        self.late = over
        if over:
            got = Outcome("login", "시간 안에 안 붙었다") if mark == CONNECTING and self.mode == "login" else Outcome("offline", SLOW)
        else:
            got = _outcome(said, False, over)
        if got.state == "ok":
            _keep_record(got.body["record"])
            _learned([*got.body.get("granted", []), *(s for a in self.abilities for s in ABILITIES[a])])
        elif over:
            self.shell.kill()
        return self._told(got)

    def _told(self, got: Outcome) -> Outcome:
        """못 붙은 것이 로그인 탓인가 허락 탓인가를 가른다 — 글 보내기로는 붙는데 이 줄이 못 붙었으면 허락 탓이다. 창에서도 막혔거나 서버가
        거절한 허락은 까닭을 적어 두고, 받아 둔 허락으로 못 붙은 것은 그 사이 풀린 것이라 다시 청하게 기록을 지운다."""
        extra = [a for a in self.abilities if a != "send"]
        if got.state != "login" or not extra or self.late and self.mode == "login":
            return got
        if (now := check()).state != "ok":
            return now
        blocked = self.mode == "login" or bool(got.status)
        for a in extra:
            if blocked:
                _noted(a, got.why or "까닭을 안 댔다")
            else:
                _forgotten(a)
        return got if self.mode == "login" else Outcome("consent", got.why if blocked else "", got.status, ability=extra[0])

    def _heard(self, seconds: float) -> tuple[str, str, bool]:
        """(JSON 줄, 그 앞에 마지막으로 온 표지 줄, 시한을 넘겼나) — 줄 없이 끝났으면 빈 글자. 시한은 줄마다 새로 잰다."""
        mark = ""
        try:
            while (line := self.shell.next(seconds)) is not None:
                if line.startswith("{"):
                    return line, mark, False
                mark = line
        except queue.Empty:
            return "", mark, True
        return "", mark, False

    def ask(self, method: str, path: str, body: dict | None = None, *, send: str = "", save: str = "") -> Outcome:
        """요청 하나 — ``send`` 는 본문으로 올릴 파일, ``save`` 는 답을 받아 둘 자리다. 앞 요청이 답 없이 끝난 줄은 더 묻지 않는다."""
        if self.start.state != "ok":
            return self.start
        self.shell.write(json.dumps({"method": method, "path": path, "body": body, "send": send, "save": save}))
        said, mark, over = self._heard(self.answer_s + SLACK_S)
        if not said:
            self.start = Outcome("broken", "앞 요청이 답 없이 끝났다")
            self.shell.kill()
        return self._told(_outcome(said, mark == SENDING, over))


def _outcome(said: str, sending: bool, over: bool) -> Outcome:
    """셸이 낸 줄을 상태 낱말 하나로 읽는다."""
    if not said:
        if sending:
            return Outcome("unknown", "답을 기다리다 끝났다" if over else "답 없이 끝났다")
        return Outcome("broken", "붙는 도구가 답 없이 끝났다")
    got = json.loads(said)
    state, why = got["state"], (got.get("why") or "")[:WHY_CHARS]
    if state == "ok":
        return Outcome("ok", body=got)
    if state != "http":
        return Outcome("unknown" if state == "lost" else state, why)
    status, body = got["status"], _body(got.get("body") or "")
    if 200 <= status < 300:
        return Outcome("sent", status=status, body=body)
    problem = body.get("error") if isinstance(body.get("error"), dict) else {}
    why = " ".join(str(x) for x in (status, problem.get("code"), problem.get("message")) if x)[:WHY_CHARS]
    if status == 401:
        return Outcome("login", why, status)
    if status == 429:
        return Outcome("busy", why, status)
    return Outcome("refused" if 400 <= status < 500 and status != 408 else "unknown", why, status)


def _body(text: str) -> dict:
    """서버의 답 — 됐나는 상태 값이 말하므로, 못 읽는 글은 빈 답으로 둔다."""
    try:
        got = json.loads(text)
    except ValueError:
        return {}
    return got if isinstance(got, dict) else {}


def check() -> Outcome:
    if _window_elsewhere():
        return Outcome("login", "로그인 창이 떠 있다")
    with Line("send", mode="check") as line:
        return line.start


def login(*abilities: str, asked: bool = True) -> Outcome:
    """사람 앞의 창에서 붙는다. 창 없이 먼저 붙어 보고, 로그인이 정말 없거나 허락을 안 받았을 때만 띄운다. ``asked`` 가 거짓이면 사람이 시킨 것이 아니라 하던 일이 막혀
    저절로 잇는 것이다 — 답이 없던 창은 얼마 동안 또 안 띄우고, 앞서 막힌 허락은 다시 안 청한다."""
    got, known = check(), _consents()
    wanted = [a for a in abilities if asked or not known.get(a)]
    stop = _not_noted(*wanted)
    if got.state not in ("ok", "login") or got.state == "ok" and not stop:
        return got
    if not asked and window_rests("login"):
        return stop if got.state == "ok" else got
    return _window(*wanted, same=got.state == "ok")[0]


def login_all() -> dict[str, Outcome]:
    """창 하나로 다 청한다. 회사가 하나라도 안 주면 창이 통째로 막히므로, 그때는 하나씩 다시 청한다. 창에 답이 없으면 더 띄우지 않는다."""
    got = check()
    if got.state not in ("ok", "login"):
        return {"send": got}
    wanted = [a for a in ABILITIES if (got.state == "login" if a == "send" else _not_noted(a))]
    if not wanted:
        return {}
    end = time.monotonic() + ALL_S
    same = got.state == "ok"
    got, late = _window(*wanted, same=same)
    if got.state == "ok":
        return {}
    left = dict.fromkeys(wanted, got)
    for ability in wanted if len(wanted) > 1 else ():
        if late or got.state not in ("ok", "login") or time.monotonic() > end - CONNECT_S:
            break
        got, late = _window(ability, seconds=end - time.monotonic(), same=same or "send" not in left)
        left[ability] = got
        if got.state == "ok":
            del left[ability]
        elif ability == "send":              # 로그인이 안 섰으면 나머지도 안 된다
            break
    return left


def _window(*abilities: str, same: bool, seconds: float = LOGIN_S) -> tuple[Outcome, bool]:
    """창 하나 — (붙은 결과, 답 없이 시한을 넘겼나). ``same`` 은 로그인이 살아 있어 그 계정의 허락만 더 받는 창이고, 아니면 어느 계정인지부터 사람이 고른다."""
    window_said("login", False, _me())
    with Line(*dict.fromkeys(("send", *abilities)), mode="login", connect_s=min(seconds, LOGIN_S), flags=subprocess.CREATE_NEW_CONSOLE,
              record=None if same else {}) as line:
        window_said("login", line.start.state == "ok")
        return line.start, line.late
