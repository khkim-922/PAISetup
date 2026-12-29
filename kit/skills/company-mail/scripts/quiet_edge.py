"""창 없는 Edge 를 빈 프로필로 잠깐 띄워 탭 하나를 빌려주고 끝나면 지운다 — 메일의 첫 그림과 Teams 봇 아이콘을 뽑을 때 쓰이며, Edge 를 어디서 찾나 · 어떤 꼴로 띄우나 · 안 끝나면 언제 끄나가 여기서 정해지고, 무엇을 찍고 모두 몇 초
기다리나는 부르는 쪽이 정한다. 사람의 Edge · 로그인 · 프로필에는 안 닿는다.

부르는 꼴::

    import quiet_edge
    with quiet_edge.tab(limit_s=30) as send:     # 탭을 빌린 동안을 통틀어 기다리는 시한(초)
        send("Page.captureScreenshot", {"format": "png"})      # → 그 명령의 답(사전)

빈 임시 프로필로 띄우고, 나올 때 끝내고 그 프로필을 지운다. 개발자 도구 규약(CDP)은 포트가 아니라 물려준 관 둘로 오간다 — 여는 포트가 없어
다른 프로그램이 못 붙고, 웹소켓 손이 없는 표준 라이브러리만으로 선다. Edge 가 없으면 ``NoEdge``, 답이 시한을 넘기거나 Edge 가 끊기면
``TimeoutError`` · ``ConnectionError``, 명령이 거절되면 ``RuntimeError`` 다.
"""

from __future__ import annotations

import contextlib
import itertools
import json
import msvcrt
import os
import pathlib
import queue
import shutil
import subprocess
import tempfile
import threading
import time

EDGE_FILE = pathlib.Path("Microsoft", "Edge", "Application", "msedge.exe")
EDGE_ARGS = ("--headless=new", "--remote-debugging-pipe", "--no-first-run", "--no-default-browser-check", "--disable-sync", "about:blank")
END_WAIT_S = 2       # 끝내라고 한 뒤 스스로 끝나기를 기다리는 시한(초) — 넘기면 끈다. 빈 임시 프로필이라 꺼도 잃을 것이 없다


class NoEdge(Exception):
    """이 PC 에서 Edge 를 못 찾았다."""


def edge_path() -> pathlib.Path:
    """깔린 Edge 의 실행 파일 — 없으면 ``NoEdge``. 보는 자리는 형제 스킬 ep-login 의 ``edge_process.js`` 와 같은 셋이다."""
    for root in (os.environ.get("ProgramFiles(x86)"), os.environ.get("ProgramFiles"), os.environ.get("LOCALAPPDATA")):
        if root and (path := pathlib.Path(root, EDGE_FILE)).is_file():
            return path
    raise NoEdge("Edge 가 깔린 자리를 못 찾았다")


@contextlib.contextmanager
def tab(limit_s: float):
    """창 없는 Edge 를 띄워 빈 탭 하나의 줄(``send(명령, 값) → 답``)을 내준다. 나올 때 Edge 를 끝내고 임시 프로필을 지운다."""
    profile = tempfile.mkdtemp(prefix="company-mail-edge-")
    try:
        proc, pipe = _start(edge_path(), profile, limit_s)
        try:
            opened = pipe.ask("Target.createTarget", {"url": "about:blank"})
            session = pipe.ask("Target.attachToTarget", {"targetId": opened["targetId"], "flatten": True})["sessionId"]
            pipe.ask("Page.enable", {}, session)      # 켜야 지면의 알림창을 닫을 수 있다
            yield lambda method, params: pipe.ask(method, params, session)
        finally:
            _end(proc, pipe)
    finally:
        _drop(profile)


def _start(exe: pathlib.Path, profile: str, limit_s: float) -> tuple:
    """Edge 를 관 둘과 함께 띄운다 → (프로세스, ``_Pipe``)."""
    edge_in, ours_out = os.pipe()
    ours_in, edge_out = os.pipe()
    given = [msvcrt.get_osfhandle(edge_in), msvcrt.get_osfhandle(edge_out)]
    for handle in given:
        os.set_handle_inheritable(handle, True)
    try:
        proc = subprocess.Popen([str(exe), f"--user-data-dir={profile}", f"--remote-debugging-io-pipes={given[0]},{given[1]}", *EDGE_ARGS],
                                stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                                startupinfo=subprocess.STARTUPINFO(lpAttributeList={"handle_list": given}))
    except OSError:
        os.close(ours_out)
        os.close(ours_in)
        raise
    finally:
        os.close(edge_in)       # 우리 쪽 사본을 닫아야 Edge 가 끝날 때 읽는 관도 끝난다
        os.close(edge_out)
    return proc, _Pipe(ours_in, ours_out, limit_s)


def _end(proc: subprocess.Popen, pipe: "_Pipe") -> None:
    """Edge 를 끝낸다 — 끝내라고 하고, 시한 안에 안 끝나면 끈다."""
    with contextlib.suppress(OSError, RuntimeError):
        pipe.ask("Browser.close", {})
    pipe.close()
    try:
        proc.wait(END_WAIT_S)
    except subprocess.TimeoutExpired:
        proc.kill()
        proc.wait()


def _drop(profile: str) -> None:
    """임시 프로필을 지운다 — 갓 끝난 Edge 의 딸린 프로세스가 파일을 잠깐 쥐고 있어 몇 번 되풀이한다."""
    for _ in range(20):
        shutil.rmtree(profile, ignore_errors=True)
        if not os.path.exists(profile):
            return
        time.sleep(0.25)


class _Pipe:
    """개발자 도구 규약의 관 둘 — 글 하나가 JSON 한 덩이이고 끝은 NUL 이다."""

    def __init__(self, reads: int, writes: int, limit_s: float):
        self._writes, self._until = writes, time.monotonic() + limit_s
        self._ids, self._came = itertools.count(1), queue.SimpleQueue()
        threading.Thread(target=self._listen, args=(reads,), daemon=True).start()

    def _listen(self, reads: int) -> None:
        """읽는 관을 끝까지 읽어 글마다 줄에 세운다 — 관이 끝나면 None 을 세운다."""
        held = b""
        with open(reads, "rb", buffering=0) as stream:
            while chunk := stream.read(1 << 16):
                *whole, held = (held + chunk).split(b"\0")
                for text in whole:
                    self._came.put(json.loads(text))
        self._came.put(None)

    def ask(self, method: str, params: dict, session: str = "") -> dict:
        """명령 하나를 보내 그 답을 낸다 — 기다리는 사이 지면이 띄운 알림창은 닫는다(안 닫으면 지면이 선다)."""
        mine = self._put(method, params, session)
        while True:
            try:
                got = self._came.get(timeout=max(0.0, self._until - time.monotonic()))
            except queue.Empty:
                raise TimeoutError(f"Edge 가 시한 안에 답하지 않았다({method})") from None
            if got is None:
                raise ConnectionError(f"Edge 가 끊겼다({method})")
            if got.get("method") == "Page.javascriptDialogOpening":
                self._put("Page.handleJavaScriptDialog", {"accept": False}, got["sessionId"])
            if got.get("id") == mine:
                if "error" in got:
                    raise RuntimeError(f"Edge 가 명령을 거절했다({method})")
                return got["result"]

    def _put(self, method: str, params: dict, session: str) -> int:
        """명령 하나를 쓰는 관에 싣고 그 번호를 낸다."""
        number = next(self._ids)
        body = {"id": number, "method": method, "params": params} | ({"sessionId": session} if session else {})
        data = memoryview(json.dumps(body).encode("utf-8") + b"\0")
        while data:
            data = data[os.write(self._writes, data):]
        return number

    def close(self) -> None:
        """쓰는 관을 닫는다."""
        with contextlib.suppress(OSError):
            os.close(self._writes)
