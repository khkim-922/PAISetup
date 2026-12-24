"""뒤에 사는 명령줄(claude · copilot)을 띄우는 바탕 — 띄울 것을 고르고 · 그 환경을 손질하고 · Copilot 의 입구 이름표를 짓고 · 그 프로세스가 아직 도나 본다.
어느 손의 밑에도 안 두고 여기 한 자리에 둔다(보고 띄우기 · 맡긴 일 · 시계 걸기 · 보고가 끝났나 보기가 다 빌려 쓴다). 곁의 파이썬 손을 띄우는
몸은 `proc_base` 가, 떼어 띄우는 인자는 `detach` 가 든다(둘 다 같은 스킬 `scripts/`).

    born = process_born(pid)                     # 그 프로세스가 뜬 때 — 번호와 함께 적어 번호를 남이 받은 것을 가린다
    alive = process_alive(pid, born)             # 그 프로세스가 아직 도나 — 모르면 None
    cli = pick_cli({"claude": a, "copilot": b}, saved, want)   # 준 것 · 쓰시는 앱 · 걸어 둔 것 · PATH 의 claude 다음 copilot — 못 찾으면 None
    gate_dir = write_gate(folder, policy_name)    # Copilot 의 입구 이름표 — `gate_env` 가 PATH 맨 앞에 둔다
    env = child_env(dict(os.environ), kind)      # 겹친 세션의 표지와 로그인을 가리는 값을 걷고, 루프백 프록시를 지나면 보고의 표 머리를 싣는다
"""

from __future__ import annotations

import contextlib
import os
import pathlib
import shlex
import shutil
import sys
from collections.abc import Iterator
from dataclasses import dataclass
from typing import Any
from urllib.parse import urlsplit

import unattended_const as C
from app_choice import Want
from cli_answer import answers

STILL_ACTIVE = 259                                               # 윈도 GetExitCodeProcess 가 도는 프로세스에 내는 값
NO_SUCH_PROCESS = 87                                             # ERROR_INVALID_PARAMETER — OpenProcess 가 그런 번호의 프로세스가 없을 때 내는 값
QUERY_LIMITED = 0x1000                                           # PROCESS_QUERY_LIMITED_INFORMATION — 같은 사용자의 프로세스를 묻는 권한
SYNCHRONIZE = 0x00100000                                         # 그 프로세스의 끝을 기다리는 권한


def process_born(pid: Any) -> int | None:
    """그 번호의 프로세스가 뜬 때(윈도 FILETIME 의 정수) — 번호와 함께 적어 두면 끝난 프로세스의 번호를 남이 받은 것을 가린다. 윈도 밖이거나
    못 물었으면 None."""
    if sys.platform != "win32" or not isinstance(pid, int) or pid <= 0:
        return None
    with opened(pid, QUERY_LIMITED) as (kernel, handle):
        return _born(kernel, handle) if handle else None


@contextlib.contextmanager
def opened(pid: int, access: int) -> Iterator[tuple[Any, Any]]:
    """윈도에서 그 번호의 프로세스를 `access` 권한으로 연 (kernel32, 손잡이 · 못 열었으면 0) — 나갈 때 연 손잡이를 닫는다. 못 연 까닭은
    곧바로 `ctypes.get_last_error()` 가 든다."""
    import ctypes
    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    handle = kernel.OpenProcess(access, False, pid)
    try:
        yield kernel, handle
    finally:
        if handle:
            kernel.CloseHandle(handle)


def _born(kernel: Any, handle: Any) -> int | None:
    """열린 프로세스가 뜬 때 — GetProcessTimes 의 첫 값. 못 물었으면 None."""
    import ctypes
    times = [ctypes.c_ulonglong() for _ in range(4)]
    return times[0].value if kernel.GetProcessTimes(handle, *(ctypes.byref(t) for t in times)) else None


def process_alive(pid: Any, born: Any = None) -> bool | None:
    """그 프로세스가 아직 도나 — 모르면 None(번호가 없다 · 그런 프로세스가 없다는 답이 아닌 까닭으로 못 물었다 — 끝났다고 읽으면 도는
    보고 곁에 하나를 더 띄운다). 뜬 때(`born` — `process_born` 이 낸 값)를 주면 그 번호의 지금 프로세스가 다른 때에 떴을 때 끝났다고 읽는다 —
    바쁜 PC 는 끝난 프로세스의 번호를 몇 초 안에 남에게 준다. 뜬 때를 안 주면 번호를 받은 남도 「돈다」로 읽고 부르는 쪽의 시한이 끝을 정한다."""
    if not isinstance(pid, int) or pid <= 0:
        return None
    if sys.platform == "win32":
        import ctypes
        with opened(pid, QUERY_LIMITED) as (kernel, handle):
            if not handle:
                return False if ctypes.get_last_error() == NO_SUCH_PROCESS else None
            if isinstance(born, int) and _born(kernel, handle) not in (None, born):
                return False
            code = ctypes.c_ulong()
            return bool(kernel.GetExitCodeProcess(handle, ctypes.byref(code))) and code.value == STILL_ACTIVE
    try:
        os.kill(pid, 0)                                          # POSIX 의 0 은 묻기만 한다
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    return True


def wait_end(pid: Any, born: Any, limit_s: float) -> None:
    """그 프로세스가 끝나기를 기다린다 — 끝나거나 `limit_s` 가 지나면 돌아온다. 그 번호의 지금 프로세스가 다른 때(`born`)에 떴으면 이미 끝난
    것이다. 윈도 밖이거나 그 프로세스를 못 열면 기다리지 않는다."""
    if sys.platform != "win32" or not isinstance(pid, int) or pid <= 0:
        return
    with opened(pid, SYNCHRONIZE | QUERY_LIMITED) as (kernel, handle):
        if handle and not (isinstance(born, int) and _born(kernel, handle) not in (None, born)):
            kernel.WaitForSingleObject(handle, int(limit_s * 1000))


@dataclass(frozen=True)
class Cli:
    """띄울 명령줄 — 갈래(`C.CLI_CLAUDE` · `C.CLI_COPILOT`)와 그 실행 파일."""
    kind: str
    path: pathlib.Path


def usable(kind: str, path: pathlib.Path) -> bool:
    """그 갈래의 실행 파일을 띄울 수 있나 — 파일이 있고, Copilot 이면 `--version` 에 대답까지 한다(VS Code 가 PATH 에 싣는 copilot 은 진짜를
    찾아 넘기는 발판이라 진짜가 없으면 사람 없는 자리에서 못 띄운다 — `cli_answer`)."""
    return path.is_file() and (kind != C.CLI_COPILOT or answers(path))


def find_program(kind: str, explicit: str | None) -> pathlib.Path | None:
    """그 갈래의 실행 파일 — 준 자리(`--claude` · `--copilot`)가 가리키는 파일, 없으면 PATH 에서 `CLI_NAMES` 차례. 띄울 수 있는 것(`usable`)만
    낸다 — 못 찾으면 None."""
    if explicit:
        path = pathlib.Path(explicit).expanduser()
        return path.resolve() if usable(kind, path) else None
    found = dict.fromkeys(pathlib.Path(w) for w in map(shutil.which, C.CLI_NAMES[kind]) if w)   # 이름 둘이 같은 파일에 닿으면 한 번만 잰다
    return next((p for p in found if usable(kind, p)), None)


def pick_cli(given: dict[str, str | None], saved: Cli | None, want: Want) -> Cli | None:
    """띄울 명령줄을 고르는 한 자리 — 준 것(`given` 의 갈래 → 자리 · claude 가 앞)이 있으면 그것, 없으면 먼저 쓸 앱(`want` — `app_choice.wanted`),
    그다음 걸어 둔 것(그 파일이 있으면 적힌 그대로 — 바로 가기를 풀어 판의 자리를 굳히지 않는다), 그것도 없으면 PATH 에서 걸어 둔 갈래, 그다음
    claude · copilot 차례 — 업데이트로 자리가 옮겨도 갈래를 지킨다. 사람이 고르신 앱(`want.picked`)을 못 찾으면 다른 앱으로 안 넘긴다. 못 찾으면
    None."""
    for kind in C.CLI_NAMES:
        if given.get(kind):
            found = find_program(kind, given[kind])
            return Cli(kind, found) if found else None
    if want.kind:
        if saved is not None and saved.kind == want.kind and usable(saved.kind, saved.path):
            return saved
        found = find_program(want.kind, None)
        if found or want.picked:
            return Cli(want.kind, found) if found else None
    if saved is not None and usable(saved.kind, saved.path):
        return saved
    for kind in sorted(C.CLI_NAMES, key=lambda k: saved is None or k != saved.kind):
        found = find_program(kind, None)
        if found:
            return Cli(kind, found)
    return None


def gate_python() -> str:
    """입구를 돌릴 파이썬 — 창 없는 판(pythonw)이면 곁의 python 이다. 입구는 셸에 출력을 돌려줘야 한다."""
    exe = pathlib.Path(sys.executable)
    console = exe.with_name("python.exe")
    return str(console) if exe.name.lower() == "pythonw.exe" and console.is_file() else str(exe)


def write_gate(folder: pathlib.Path, policy_name: str) -> pathlib.Path:
    """입구의 이름표를 `folder/HAND_GATE_DIR` 에 짓고 그 폴더를 낸다 — 이름표는 입구를 `--policy <folder/policy_name>` 을 앞에 붙여 부르고,
    받은 표준 입력(파이프로 준 here-string)을 그대로 넘긴다. 권한 파일의 자리는 이름표가 제 자리에서 짓는다(모델이 바꿀 환경값을 거치지 않는다).
    부작용 — 그 폴더를 새로 쓴다.
    ⚠ Windows 의 이름표는 .ps1 이다 — .cmd 는 cmd.exe 가 인자를 한 번 더 읽어, 빈칸 없는 인자에 든 `&` · `|` 가 입구를 거치지 않은 명령이
    된다. .ps1 은 PowerShell 이 파이썬을 바로 부른다. 그 안에서 파이프와 콘솔의 글자 꼴을 UTF-8 로 세운다 — PowerShell 5.1 은 파이프로
    넘기는 글을 ASCII 로 바꿔 한글이 깨진다."""
    here = folder / C.HAND_GATE_DIR
    here.mkdir(parents=True, exist_ok=True)
    gate = pathlib.Path(__file__).resolve().with_name(C.HAND_GATE_SCRIPT)
    if sys.platform == "win32":
        def ps(text: str) -> str:
            return "'" + text.replace("'", "''") + "'"
        body = ("$OutputEncoding = [System.Text.UTF8Encoding]::new($false)\r\n"
                "try { [Console]::OutputEncoding = $OutputEncoding } catch {}\r\n"
                f"$input | & {ps(gate_python())} -X utf8 -I {ps(str(gate))} --policy (Join-Path $PSScriptRoot {ps('..\\' + policy_name)}) @args\r\n"
                "exit $LASTEXITCODE\r\n")
        (here / f"{C.HAND_GATE}.ps1").write_bytes(b"\xef\xbb\xbf" + body.encode("utf-8"))
    else:
        body = (f'#!/bin/sh\nexec {shlex.quote(gate_python())} -X utf8 -I {shlex.quote(str(gate))} '
                f'--policy "$(dirname "$0")/../{policy_name}" "$@"\n')
        shim = here / C.HAND_GATE
        shim.write_text(body, encoding="utf-8")
        shim.chmod(0o755)
    return here


def gate_env(env: dict[str, str], gate_dir: pathlib.Path) -> dict[str, str]:
    """입구의 이름표 폴더를 PATH 맨 앞에 둔 환경 — 셸이 「brief-hand」를 그 이름표로 찾는다."""
    key = next((k for k in env if k.upper() == "PATH"), "PATH")
    return {**env, key: os.pathsep.join([str(gate_dir), *([env[key]] if env.get(key) else [])])}


def _loopback_proxy(env: dict[str, str]) -> bool:
    """claude 의 요청이 루프백 프록시를 지나나 — `ANTHROPIC_BASE_URL` 이 `http://<루프백>:<포트>/…` 일 때만."""
    try:
        parts = urlsplit(env.get(C.BASE_URL_ENV) or "")
        port = parts.port
    except ValueError:
        return False
    return parts.scheme == "http" and parts.hostname in C.LOOPBACK_HOSTS and bool(port)


def child_env(env: dict[str, str], kind: str) -> dict[str, str]:
    """띄울 명령줄(`kind`)의 환경 — 겹친 세션의 표지를 걷고, Copilot 이면 저장된 로그인을 가리는 값도 걷는다(`C.COPILOT_DROP_ENV`). 루프백
    프록시를 지나면 보고의 표 머리를 싣는다(`C.RUNNER_HEADER`). 이미 든 다른 머리 줄은 그대로 둔다. 프록시가 없는 자리(사외 · 게이트웨이 직결)는
    머리를 안 싣는다."""
    drop = (*C.NESTED_ENV, *(C.COPILOT_DROP_ENV if kind == C.CLI_COPILOT else ()))
    out = {k: v for k, v in env.items() if k not in drop}
    if _loopback_proxy(out):
        lines = [line for line in (out.get(C.CUSTOM_HEADERS_ENV) or "").splitlines()
                 if line.strip() and line.split(":", 1)[0].strip().lower() != C.RUNNER_HEADER]
        out[C.CUSTOM_HEADERS_ENV] = "\n".join(lines + [f"{C.RUNNER_HEADER}: {C.RUNNER_HEADER_VALUE}"])
    return out
