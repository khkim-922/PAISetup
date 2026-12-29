"""이 PC 의 아뜰리에 서버를 띄우고 답할 때까지 기다린다 — 저장소나 그 파이썬이 없거나 · 포트가 막혔거나 · 뜨다 멈췄거나 · 시한 안에 답이 없으면 까닭과 고칠 길을 들어 멈춘다.

저장소는 ``REPO_ENV`` · 없으면 ``DEFAULT_REPO`` 이고, 파이썬은 그 저장소의 ``.venv`` 다 — 다른 파이썬은 아뜰리에의 의존성이 없다.
서버는 제 로그를 그 저장소의 ``logs/server.<호스트>-<포트>.log`` 에 직접 남기므로 여기서는 출력을 받지 않는다. 못 띄우는 자리
(저장소 · 파이썬 없음 · 포트가 막힘)는 ``Stop`` 으로 올린다.
"""

from __future__ import annotations

import errno
import os
import pathlib
import platform
import socket
import subprocess
import sys
import time

from stop import EXIT_CONFIG, EXIT_FAIL, Stop

REPO_ENV = "ATELIER_REPO"
DEFAULT_REPO = pathlib.Path.home() / "repos" / "atelier"
PORT_ENV = "ATELIER_PORT"            # 서버가 열 포트 — atelier `app/config.py` 의 `PORT`
SERVER_MODULE = "app.server"
LOOPBACK = "127.0.0.1"
# 포트를 못 여는 까닭 — 윈도는 예약 범위(Hyper-V · winnat)면 「접근 거부」, 다른 프로그램이 쥐었으면 「이미 쓰는 주소」다
_RESERVED_ERRNOS = {errno.EACCES, 10013}
_BUSY_ERRNOS = {errno.EADDRINUSE, 10048}
SERVE_POLL_S = 1                     # 떴나를 다시 묻는 사이
SERVE_WAIT_S = 120                   # 프로세스는 살았는데 답이 없을 때 기다리는 끝 — 서버는 의존성을 싣고 몇 초 안에 답한다


def repo() -> pathlib.Path:
    """아뜰리에 저장소 — 환경값이 주면 그것, 아니면 기본 자리. 서버 모듈이 없으면 `Stop`(설정)."""
    root = pathlib.Path(os.environ.get(REPO_ENV, "").strip() or DEFAULT_REPO).expanduser()
    if not (root / "app" / "server.py").is_file():
        raise Stop(EXIT_CONFIG, f"아뜰리에 저장소가 없다: {root}",
                   f"아뜰리에 저장소가 다른 자리면 {REPO_ENV} 로 그 폴더를 준다")
    return root


def python_of(root: pathlib.Path) -> pathlib.Path:
    """그 저장소의 가상 환경 파이썬 — 없으면 `Stop`(설정)."""
    py = root / ".venv" / ("Scripts/python.exe" if sys.platform == "win32" else "bin/python")
    if not py.is_file():
        raise Stop(EXIT_CONFIG, f"아뜰리에 저장소에 가상 환경 파이썬이 없다: {py}",
                   "아뜰리에 저장소의 README 대로 .venv 를 만든 뒤 다시 부른다")
    return py


def need_port(port: int, url_env: str) -> None:
    """그 포트를 이 PC 에서 열 수 있나 — 열리면 그대로, 윈도 예약 범위(Hyper-V · winnat)면 `Stop`(설정), 다른 프로그램이 쥐었으면
    `Stop`(서버). ``url_env`` 는 다른 포트를 줄 환경값 이름이다."""
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        try:
            s.bind((LOOPBACK, port))
            return
        except OSError as exc:
            code = exc.winerror if getattr(exc, "winerror", None) else exc.errno
    if code in _RESERVED_ERRNOS:
        raise Stop(EXIT_CONFIG, f"포트 {port} 가 윈도의 예약 범위 안이라 서버가 그 포트를 못 연다",
                   f"사람에게 관리자 PowerShell 에서 「net stop winnat」 · 「netsh int ipv4 add excludedportrange protocol=tcp "
                   f"startport={port} numberofports=1」 · 「net start winnat」 을 차례로 돌려 달라고 하거나, 범위 밖 포트로 {url_env} 를 고친다")
    if code in _BUSY_ERRNOS:
        raise Stop(EXIT_FAIL, f"포트 {port} 를 다른 프로그램이 쥐었는데 아뜰리에로 답하지 않는다",
                   f"그 사실을 사람에게 알리고, 다른 포트를 쓰려면 {url_env} 를 고친다")
    raise Stop(EXIT_FAIL, f"포트 {port} 를 못 연다(오류 {code})", "그 말을 사람에게 그대로 전한다")


def start(root: pathlib.Path, port: int) -> subprocess.Popen:
    """서버를 이 손과 떼어 띄운다 — 손이 끝나도 서버는 남는다. 포트는 ``PORT_ENV`` 로 건넨다."""
    env = {**os.environ, PORT_ENV: str(port)}
    cmd = [str(python_of(root)), "-X", "utf8", "-u", "-m", SERVER_MODULE]
    if sys.platform == "win32":
        flags = subprocess.DETACHED_PROCESS | subprocess.CREATE_NEW_PROCESS_GROUP
        return subprocess.Popen(cmd, cwd=root, env=env, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                                stderr=subprocess.DEVNULL, creationflags=flags)
    return subprocess.Popen(cmd, cwd=root, env=env, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                            stderr=subprocess.DEVNULL, start_new_session=True)


def wait_up(proc: subprocess.Popen, up, root: pathlib.Path, port: int) -> None:
    """띄운 서버가 답할 때까지 기다린다 — ``up()`` 이 참이면 끝, 그 전에 프로세스가 멈추거나 ``SERVE_WAIT_S`` 를 넘기면 `Stop`(서버)."""
    waited = 0.0
    log = root / "logs" / f"server.{platform.node()}-{port}.log"   # 서버가 제 로그에 붙이는 이름 — atelier `app/config.py` 의 `LOG_FILE`
    while not up():
        if proc.poll() is not None:
            raise Stop(EXIT_FAIL, f"서버가 뜨다 멈췄다(종료 {proc.returncode})", f"{log} 의 끝을 읽어 까닭을 사람에게 전한다")
        if waited >= SERVE_WAIT_S:
            raise Stop(EXIT_FAIL, f"서버가 {SERVE_WAIT_S} 초 안에 답하지 않는다 — 프로세스는 떠 있다",
                       f"{log} 의 끝을 읽어 어디서 멈췄나 사람에게 전한다")
        time.sleep(SERVE_POLL_S)
        waited += SERVE_POLL_S
