"""표준 도구를 부르는 바탕 — 찾은 것 한 줄의 꼴, 도구가 없다는 표시, 도구 띄우기, 훑을 파일만 옮겨 둔 임시 마당.

도구는 저장소 폴더가 아니라 임시 마당(훑기가 고른 파일만 같은 자리로 옮긴 사본)에서 돈다 — 그래야 훑기와 같은 파일만 읽고(남의 도구 ·
심은 표본 · 문서 폴더는 마당에 없다), 저장소의 도구 설정 · 무시 파일이 고른 규칙을 바꾸지 못하고, 저장소에 아무것도 안 쓴다. 임시 자리는
마당(``Field``)이 사라질 때 걷는다.

도구 부름 모듈(``tool_*``)이 내는 이름 — ``NAME``(도구 이름 · ``rules`` 표의 열쇠) · ``INSTALL``(이 PC 에 없을 때 깔 명령 — 훑기가 ``INSTALL``
줄로 대고, 깔지는 사람이 고른다) · ``CONTROLS``(심은 대조) · ``run(마당)``(도구를 띄워 찾은 것을 낸다 — 한 판에 한 번만 돌게 ``once`` 로 부른다) ·
``parse``(도구의 출력 → 찾은 것).
"""
from __future__ import annotations

import base64
import os
import shutil
import subprocess
import sys
import sysconfig
import tempfile
import weakref
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

from sweep_base import Field

MEMO_KEY = "tool_base"
TIMEOUT_S = 900          # 도구 한 번의 끝 — 큰 묶음의 PowerShell 분석기가 분 단위다
SKIPPED = "skipped"      # 도구가 읽지 못한 파일(문법 오류 따위)의 규칙 이름 — ``<도구>:skipped``. 그 파일은 어느 규칙으로도 안 재였다


@dataclass(frozen=True)
class Finding:
    """도구가 찾은 것 하나 — 참조 나무 안의 원래 자리 · 줄 · ``도구:규칙`` · 도구의 말 · 끝 줄 · 짝(같은 몸이면 다른 자리와 그 줄 범위)."""
    path: Path
    line: int
    rule: str
    text: str
    end: int = 0
    pair: tuple[Path, int, int] | None = None


class Absent(Exception):
    """도구가 이 PC 에 없다 — 그 칸은 못 잰다. 글은 「<도구> 없음」 꼴이다."""


class Mirror:
    """임시 마당 하나 — 뿌리와, 도구가 댄 자리 글을 참조 나무의 원래 파일로 되돌리는 표."""

    def __init__(self, root: Path, files: dict[str, Path]):
        self.root = root
        self._back = {os.path.normcase(k): v for k, v in files.items()}

    def back(self, said: str) -> Path | None:
        """도구가 댄 자리(마당 안의 절대 경로이거나 마당 뿌리에서 본 경로) → 원래 파일. 마당 밖이면 None."""
        full = os.path.abspath(os.path.join(self.root, said))
        top = str(self.root)
        if not os.path.normcase(full).startswith(os.path.normcase(top) + os.sep):
            return None
        return self._back.get(os.path.normcase(full[len(top) + 1:]))


def scratch(fld: Field) -> Path:
    """이 판의 임시 자리 — 마당 · 도구의 설정과 보고가 그 아래 선다. 마당(``Field``)이 사라질 때 걷는다."""
    store = fld.memo.setdefault(MEMO_KEY, {})
    if "scratch" not in store:
        top = Path(os.path.realpath(tempfile.mkdtemp(prefix="sweep-")))
        weakref.finalize(fld, shutil.rmtree, top, True)
        store["scratch"] = top
    return store["scratch"]


def mirror(fld: Field, kind: str) -> Mirror:
    """임시 마당 — ``targets`` 는 대상 코드 파일 전부, ``refs-py`` 는 참조 나무의 파이썬 전부(닿음을 보는 도구의 몫). 한 판에 한 번 짓는다."""
    store = fld.memo.setdefault(MEMO_KEY, {})
    if kind not in store:
        files = fld.targets if kind == "targets" else fld.tree_files((".py",))
        root = scratch(fld) / kind
        mapping = {}
        for f in files:
            rel = fld.rel(f)
            dest = root / rel
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(f, dest)
            mapping[str(Path(rel))] = f
        root.mkdir(parents=True, exist_ok=True)
        store[kind] = Mirror(root, mapping)
    return store[kind]


def find_exe(*names: str) -> str:
    """PATH 에서 처음 찾은 실행 파일 — PATH 에 없으면 깔기 손이 놓는 자리(``tool_homes``)에서 찾고, 거기도 없으면 ``Absent``."""
    homes = os.pathsep.join(tool_homes())
    for n in names:
        hit = shutil.which(n) or shutil.which(n, path=homes)
        if hit:
            return hit
    raise Absent(f"{names[0]} 없음")


def tool_homes() -> list[str]:
    """PATH 밖에 설 수 있는 깔기 손의 자리 — 세션 훅이 릴리스 바이너리를 놓는 ``~/bin``(Git Bash 만 PATH 에 넣는다) ·
    winget 의 링크 폴더(사용자 PATH 에 더해도 깔기 뒤에 뜬 프로세스에만 보인다) · ``pip install --user`` 의 실행 자리(PATH 에
    안 들 수 있다). 여기를 안 보면 깔린 도구를 「없음」으로 대어 사람에게 또 깔자고 묻는다."""
    homes = [os.path.join(os.path.expanduser("~"), "bin"), sysconfig.get_path("scripts", f"{os.name}_user")]
    if os.environ.get("LOCALAPPDATA"):
        homes.append(os.path.join(os.environ["LOCALAPPDATA"], "Microsoft", "WinGet", "Links"))
    return homes


def install_cmd(pkg: str) -> str:
    """이 PC 에 없는 파이썬 도구를 깔 명령 — 훑기를 돌리는 해석기와 같은 판의 사용자 site 로 깔린다(``tool_homes`` 가 그 판의 실행 자리를 본다).

    ⚠ 윈도우에서 ``python`` 꼴과 판표 없는 ``py`` 는 가상 환경이 켜진 자리의 파이썬을 탈 수 있다(``py`` 는 ``VIRTUAL_ENV`` 를 따라간다) —
    그 자리에서는 ``--user`` 가 거절된다: 사용자 site 는 그 환경 안에 안 보인다. 판표(``py -3.14``)를 달면 설치된 그 판이 켜져 거절이 없다.
    윈도우 밖에는 ``py`` 실행기가 없어 ``python3`` 이다."""
    if os.name != "nt":
        return f"python3 -m pip install --user {pkg}"
    return f"py -{sys.version_info.major}.{sys.version_info.minor} -m pip install --user {pkg}"


def call(argv: list[str], cwd: Path, ok: tuple[int, ...] = (0,)) -> subprocess.CompletedProcess:
    """도구 한 번 — 표준 출력 · 오류를 UTF-8 로 받는다. 종료 값이 ``ok`` 밖이거나 시한을 넘으면 ``RuntimeError``(못 잰 것이 아니라 도구가 넘어졌다)."""
    env = {**os.environ, "PYTHONIOENCODING": "utf-8", "PYTHONUTF8": "1", "NO_COLOR": "1"}
    try:
        r = subprocess.run(argv, cwd=cwd, capture_output=True, text=True, encoding="utf-8", errors="replace",
                           timeout=TIMEOUT_S, env=env, stdin=subprocess.DEVNULL)
    except subprocess.TimeoutExpired as exc:
        raise RuntimeError(f"{Path(argv[0]).name} 가 {TIMEOUT_S} 초 안에 안 끝났다") from exc
    if r.returncode not in ok:
        tail = " / ".join((r.stderr or r.stdout).strip().splitlines()[-3:])
        raise RuntimeError(f"{Path(argv[0]).name} 가 {r.returncode} 로 졌다 — {tail}")
    return r


def powershell(script: str, cwd: Path, ok: tuple[int, ...] = (0,)) -> subprocess.CompletedProcess:
    """PowerShell 스크립트 한 판 — Windows PowerShell 을 먼저, 없으면 pwsh(둘 다 없으면 ``Absent``). ``-EncodedCommand`` 꼴(UTF-16LE 의
    base64)로 넘겨 따옴표 · 줄바꿈이 명령 줄에서 안 깨지고 실행 정책에 안 걸린다."""
    exe = find_exe("powershell", "pwsh")
    return call([exe, "-NoProfile", "-NonInteractive", "-EncodedCommand", base64.b64encode(script.encode("utf-16-le")).decode("ascii")], cwd, ok)


def once(fld: Field, tool: str, run: Callable[[Field], list[Finding]]) -> list[Finding]:
    """도구 하나를 한 판에 한 번만 돌린 찾은 것 — 여러 축이 같은 판을 나눠 읽는다. 없음 · 넘어짐도 그 판의 답으로 두고 다시 낸다."""
    store = fld.memo.setdefault(MEMO_KEY, {}).setdefault("found", {})
    if tool not in store:
        try:
            store[tool] = run(fld)
        except (Absent, RuntimeError) as exc:
            store[tool] = exc
    got = store[tool]
    if isinstance(got, Exception):
        raise got
    return got
