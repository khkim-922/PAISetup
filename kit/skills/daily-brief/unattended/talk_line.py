"""맡긴 일과 Teams 에이전트의 파견을 사람이 여는 대화와 같은 허락으로 창 없이 띄우고 이어 가게 한다 — 한 판을 얼마나 돌면 끊나, 끊을 때 딸린 프로그램까지 함께 끝내나, VS Code 의 세션 목록에 서게 하나가 여기서 정해진다. 허락은 사람이 그
도구에 정해 둔 것이고, 하나하나 물으시게 정해 둔 Copilot 만 이미 「네」를 하신 일에 그 일의 허락을 준다. 일의 글도 답도 여기는 모른다.

    cli, want = choose(home, given)                       # 띄울 명령줄(못 찾으면 None)과 쓰시는 앱
    args = base_args(kind) · resumed_args(kind, session)  # 대화와 같은 허락으로 띄우는 깃발 · 그 세션을 잇는 인자
    args = unasked(kind)                                  # 이미 「네」를 하신 일의 허락
    tries = tries_of(run, cli)                            # 모델을 대는 인자의 차례(`launch_base.step_down` 이 앞에서부터 쓴다)
    env = talk_env(dict(os.environ), kind, "daily-brief")   # 자식의 환경 — 끝은 띄운 쪽의 이름
    job = Job() · job.hold_self() · proc = job.open(cmd, cwd, env) · job.kill() · job.free()

Claude 는 설정이 그대로 실리고, Copilot 은 `-p` 꼴의 실행에 그 설정을 안
먹여 같은 뜻의 깃발로 옮긴다.
"""

from __future__ import annotations

import functools
import pathlib
import subprocess
import sys
from typing import Any

import launch_base as LB
import unattended_const as C
from app_choice import Want, copilot_open, wanted
from asks import CARRIED_MARKS
from brief_schedule import cli_of, load
from proc_base import quiet

# 한 판이 이보다 오래 돌면 멈춘 것으로 보고 끊는다 — 자료를 모아 문서를 짓는 일은 하나에 십여 분도 가고 한 판에 여럿이 든다
CEILING_S = 90 * 60  # 한 판을 멈춘 것으로 보고 끊는 시간(초)
# 띄울 claude 가 세션에 적는 띄운 쪽의 이름 — 그 세션은 사람이 VS Code 에서 이어 갈 대화다. 이 값을 안 주면 `claude -p` 는 세션을 프로그램의
# 것(`sdk-cli`)으로 적고, VS Code 확장은 그런 세션(`sdk-*`)을 창의 세션 목록에서 빼 `session=` 주소가 그 대화를 못 찾고 새 대화를 연다.
# `sdk-*` 가 아닌 값이면 목록에 든다 — 띄운 이를 그대로 댄다. 우회다: 이 환경값은 Claude Code 문서에 없고 CLI · 확장 2.1.330 에서 잰 꼴이다.
# 확장이 `-p` 세션을 목록에 넣거나 문서가 사람이 이을 세션을 적는 길을 내면 걷는다
ENTRYPOINT_ENV = "CLAUDE_CODE_ENTRYPOINT"
# Claude Code 는 도구만 이어 부르면 「무엇을 하는지 몇 마디 하고 이어 가라」는 알림을 대화에 끼운다. 지켜보는 사람이 없는 판에서 모델이 그 몇 마디로
# 판을 맺으면 답 대신 그것이 나간다 — 안 닿을 값으로 둔다. 우회다: 문서에 없는 환경값이고 CLI 2.1.358 에서 잰 꼴이다. 문서가 끄는 길을 내면 걷는다
NO_REMINDER = {"CLAUDE_CODE_SILENT_TURN_REMINDER_TURNS": "1000000", "CLAUDE_CODE_SILENT_TURN_REMINDER_SECONDS": "1000000"}
BASE = {C.CLI_CLAUDE: ("-p", "--output-format", "stream-json", "--verbose"), C.CLI_COPILOT: ("--no-ask-user", "--output-format", "json")}
COPILOT_OPEN = "--allow-all"                 # 사람이 Copilot 의 대화에 정해 둔 「묻지 않고 다 한다」의 깃발
COPILOT_AGREED = ("--allow-tool", "shell", "write", "--allow-all-paths", "--allow-all-urls")   # 하나하나 물으시게 정해 둔 PC 에서 「네」를 이미 받은 일의 깃발 — 답할 사람이 없는 실행은 묻는 자리에서 다 거절된다
EXTENDED_LIMIT, KILL_ON_CLOSE = 9, 0x2000    # JobObjectExtendedLimitInformation · JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE — 마지막 손잡이가 닫히면 묶음 안을 다 끝낸다
SUSPENDED = 0x4                              # CREATE_SUSPENDED — 묶음에 들기 전에 자식을 낳지 않게 멈춘 채 띄운다


def choose(home: pathlib.Path, given: dict[str, str | None] | None = None) -> tuple[LB.Cli | None, Want]:
    """띄울 명령줄(`launch_base.pick_cli` 의 차례)과 쓰시는 앱 — 못 찾으면 명령줄이 None."""
    want = wanted(home)
    return LB.pick_cli(given or {}, cli_of(load(home)[0]), want), want


def base_args(kind: str) -> list[str]:
    """그 명령줄을 대화와 같은 허락으로 창 없이 띄우는 깃발."""
    return [*BASE[kind], *([COPILOT_OPEN] if kind == C.CLI_COPILOT and copilot_open() else [])]


def unasked(kind: str) -> list[str]:
    """이미 「네」를 하신 일(걸어 두신 보고 · 눌러 맡기신 일)을 물을 사람 없이 띄울 때 Copilot 에 주는 허락 — claude 는 설정으로 받아 빈 목록이다."""
    return [] if kind != C.CLI_COPILOT else [COPILOT_OPEN] if copilot_open() else [*COPILOT_AGREED]


def resumed_args(kind: str, session: str) -> list[str]:
    """같은 세션을 잇는 인자 — 명령줄마다 꼴이 다르다."""
    return [f"--resume={session}"] if kind == C.CLI_COPILOT else ["--resume", session]


def tries_of(run: str, cli: LB.Cli) -> list[list[str]]:
    """모델을 대는 인자의 차례 — 오래 사는 프로세스가 부를 때마다 명령줄에 다시 묻지 않게 기억한다. 그 실행 파일이 새 판으로 바뀌면 다시 묻는다."""
    return _tries(run, cli, cli.path.stat().st_mtime_ns)


@functools.lru_cache(maxsize=8)
def _tries(run: str, cli: LB.Cli, _changed: int) -> list[list[str]]:
    return LB.model_tries(run, cli)


def talk_env(env: dict[str, str], kind: str, caller: str) -> dict[str, str]:
    """띄울 명령줄(`kind`)의 환경 — 보고의 실행과 같은 손질에 물려받았을 표지(`asks.CARRIED_MARKS`)를 더 걷고, 띄운 쪽(`caller`)의 이름을 남기고, 앱의 중간 알림을 끈다."""
    return {**{k: v for k, v in LB.child_env(env, kind, caller).items() if k.upper() not in CARRIED_MARKS}, ENTRYPOINT_ENV: f"{caller}-handed", **NO_REMINDER}


class Job:
    """윈도의 작업 묶음 하나 — 묶음에 든 프로세스와 그 자식을 한꺼번에 끝낸다. 손잡이는 이 프로세스만 쥐어, 이 프로세스가 어떻게 죽든 OS 가 묶음 안을 끝낸다.
    윈도가 아니거나 묶음을 못 지으면 `armed` 가 거짓이다."""

    def __init__(self) -> None:
        self._handle: Any = None
        if sys.platform != "win32":
            return
        import ctypes
        import ctypes.wintypes as wt
        k = ctypes.WinDLL("kernel32", use_last_error=True)
        k.CreateJobObjectW.restype = k.GetCurrentProcess.restype = wt.HANDLE
        k.CreateJobObjectW.argtypes = (ctypes.c_void_p, wt.LPCWSTR)
        k.AssignProcessToJobObject.argtypes = (wt.HANDLE, wt.HANDLE)
        k.SetInformationJobObject.argtypes = (wt.HANDLE, ctypes.c_int, ctypes.c_void_p, wt.DWORD)
        k.TerminateJobObject.argtypes = (wt.HANDLE, wt.UINT)
        k.CloseHandle.argtypes = (wt.HANDLE,)
        self._k, self._ct = k, ctypes
        self._handle = k.CreateJobObjectW(None, None)
        if self._handle and not self._limit(KILL_ON_CLOSE):
            self._close()

    @property
    def armed(self) -> bool:
        return bool(self._handle)

    def _limit(self, flags: int) -> bool:
        """묶음의 한도 깃발을 `flags` 로 바꿔 건다 — 걸었으면 True."""
        ct = self._ct

        class Basic(ct.Structure):
            _fields_ = [("PerProcessUserTimeLimit", ct.c_int64), ("PerJobUserTimeLimit", ct.c_int64), ("LimitFlags", ct.c_uint32),
                        ("MinimumWorkingSetSize", ct.c_size_t), ("MaximumWorkingSetSize", ct.c_size_t), ("ActiveProcessLimit", ct.c_uint32),
                        ("Affinity", ct.c_size_t), ("PriorityClass", ct.c_uint32), ("SchedulingClass", ct.c_uint32)]

        class Extended(ct.Structure):
            _fields_ = [("BasicLimitInformation", Basic), ("IoInfo", ct.c_uint64 * 6), ("ProcessMemoryLimit", ct.c_size_t),
                        ("JobMemoryLimit", ct.c_size_t), ("PeakProcessMemoryUsed", ct.c_size_t), ("PeakJobMemoryUsed", ct.c_size_t)]
        info = Extended()
        info.BasicLimitInformation.LimitFlags = flags
        return bool(self._k.SetInformationJobObject(self._handle, EXTENDED_LIMIT, ct.byref(info), ct.sizeof(info)))

    def _close(self) -> None:
        if self._handle:
            self._k.CloseHandle(self._handle)
            self._handle = None

    def _hold(self, process: Any) -> bool:
        return self.armed and bool(self._k.AssignProcessToJobObject(self._handle, process))

    def hold_self(self) -> bool:
        """이 프로세스를 묶음에 넣는다 — 이 뒤로 띄우는 것이 다 함께 든다. 못 넣었으면 묶음을 버리고 False."""
        held = self.armed and self._hold(self._k.GetCurrentProcess())
        if not held:
            self._close()
        return held

    def open(self, cmd: list[str], cwd: pathlib.Path | str, env: dict[str, str]) -> subprocess.Popen[bytes]:
        """프로그램 하나를 묶음에 넣어 띄운다 — 표준 입력과 출력은 바이트고 오류도 출력에 섞인다. 묶음에 못 넣으면 띄우지 않고 OSError 다."""
        if not self.armed:
            raise OSError("프로그램을 묶어 띄울 수 없는 PC 다")
        proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, cwd=cwd, env=env,
                                creationflags=quiet()["creationflags"] | SUSPENDED)
        held = int(proc._handle)  # noqa: SLF001 — 프로세스의 손잡이를 내는 공개된 이름이 없다
        if not self._hold(held):
            wrong = self._ct.WinError(self._ct.get_last_error())
            proc.kill()
            raise wrong
        nt = self._ct.WinDLL("ntdll")
        nt.NtResumeProcess.argtypes = (self._ct.c_void_p,)
        nt.NtResumeProcess(held)
        return proc

    def kill(self) -> None:
        """묶음 안을 자식까지 다 끝낸다."""
        if self.armed:
            self._k.TerminateJobObject(self._handle, 1)

    def free(self) -> None:
        """묶음에서 손을 뗀다 — 안에 남은 것(일이 띄운 창 · 처음 뜬 브라우저)은 살려 둔다."""
        if self.armed:
            self._limit(0)
            self._close()
