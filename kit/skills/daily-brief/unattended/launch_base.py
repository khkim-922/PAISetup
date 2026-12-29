"""보고와 맡긴 일을 어느 앱(Claude · Copilot)의 어느 모델로 띄우나를 정한다 — 고르신 앱이 없으면 다른 앱으로 안 넘기고 못 띄운다고 하며, Copilot 이 그 모델을 안 열면 한 단계씩 내려가고, Copilot 이 부를 명령의 입구를 깐다. 보고
띄우기 · 맡긴 일 · 시계 걸기가 함께 쓴다.

    cli = pick_cli(given, saved, want) · cli, ok = line_now(folder, saved)
    got, tries = step_down(model_tries(run, cli), start, refused)
    env = gate_env(child_env(dict(os.environ), kind), write_gate(folder, policy_name))"""

from __future__ import annotations

import argparse
import os
import pathlib
import re
import shlex
import shutil
import subprocess
import sys
from collections.abc import Callable
from dataclasses import dataclass
from typing import NamedTuple, TypeVar
from urllib.parse import urlsplit

import brief_const as B
import proc_base as P
import unattended_const as C
from app_choice import Want, site, user_env, wanted
from cli_answer import answers
from secretary_base import skills_root

T = TypeVar("T")
MODEL_TABLE = skills_root(pathlib.Path(__file__).resolve()) / "agent-envelope" / "scripts" / "model_table.py"   # 맡기기 모델 표를 읽는 자
MODEL_TABLE_S = 20  # 모델 표를 읽는 시한(초)
FUSION_NAME, SESSION_REFUSED = "Copilot Fusion", "Failed to initialize session"   # 단계를 거느린 이름 · 대화를 못 세웠다는 Copilot 의 첫마디
TIER_OFF = r"auto preference .{0,60}is disabled"      # 있던 대화를 이을 때 막힌 단계를 대면 첫마디 대신 이 말이 온다(정규식 · 대소문자 안 가림)
MODEL_OFF = r'\bmodel "[^"\n]+"[^\n]{0,60} is not available'      # 이름으로 댄 모델을 이 계정에 안 열 때의 말
CLI_HELP = ("띄울 {kind} 의 자리 — 둘 다 없으면 쓰시는 앱, 걸어 둔 것, PATH 의 claude, copilot 차례로 찾는다. 어느 앱으로 할지는 "
            "clock.py copilot on|off 가 바꾼다")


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
    """띄울 명령줄을 고르는 한 자리 — 준 것(`given` · claude 가 앞), 쓰시는 앱(`want`), 걸어 둔 것(적힌 그대로 — 바로 가기를 풀면 판의 자리가 굳는다),
    PATH 에서 걸어 둔 갈래, claude · copilot 차례. 사람이 고르신 앱(`want.picked`)을 못 찾으면 다른 앱으로 안 넘긴다. 못 찾으면 None."""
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


def line_now(folder: pathlib.Path, saved: Cli) -> tuple[Cli, bool]:
    """걸린 보고를 지금 띄우면 쓸 명령줄과 그것을 띄울 수 있나. 걸어 둔 파일이 사라졌거나 고르신 앱을 못 찾으면 다른 것으로 바꾸지 않고 못 띄운다고 낸다."""
    want = wanted(folder)
    if want.picked or want.kind not in ("", saved.kind):
        cli = pick_cli({}, saved, want)
        if cli is not None and cli.kind == want.kind:
            return cli, True
        if want.picked:
            return Cli(want.kind, pathlib.Path(C.CLI_NAMES[want.kind][0])), False
    return saved, usable(saved.kind, saved.path)


def add_cli(p: argparse.ArgumentParser) -> None:
    """띄울 명령줄의 자리를 받는 인자 — `--claude` · `--copilot` 가운데 하나."""
    which = p.add_mutually_exclusive_group()
    for kind in C.CLI_NAMES:
        which.add_argument(f"--{kind}", help=CLI_HELP.format(kind=kind))


def cli_given(args: argparse.Namespace) -> dict[str, str | None]:
    """받은 자리(`add_cli`) — `pick_cli` 의 `given`."""
    return {kind: getattr(args, kind) for kind in C.CLI_NAMES}


class Line(NamedTuple):
    """모델 자리만 빈 명령줄 — 그 앞(실행 파일과 깃발)과 뒤."""
    before: list[str]
    after: list[str]

    def with_model(self, model: list[str]) -> list[str]:
        """모델을 대는 인자(`model_tries` 의 하나)를 끼운 명령줄."""
        return [*self.before, *model, *self.after]


def model_tries(run: str, cli: Cli) -> list[list[str]]:
    """그 실행(`C.WEIGHTS` 의 이름)의 모델을 대는 인자를 시도할 차례. Copilot 은 정한 단계부터 한 단계씩 내려가고 끝은 빈 목록(그분이 정해 두신 대로)이다.
    표가 단계가 아니라 모델 이름을 들면 그 이름 다음이 가장 낮은 단계다. 요금제나 조직이 막은 것은 띄워 봐야 안다(`tier_refused`). 단계 인자를 모르는 옛 판이면 단계를 뺀다."""
    want = _model(run, cli.kind)
    if not want:                            # 표를 못 읽는 PC(손으로 고치다 틀렸다) — 보고가 안 서는 것보다 그분이 정해 두신 모델이 낫다
        return [[]]
    if cli.kind != C.CLI_COPILOT:
        return [["--model", want]]
    named, first = ([], want) if want in C.FUSION_TIERS else ([["--model", want]], C.FUSION_TIERS[-1])
    tiers = C.FUSION_TIERS[C.FUSION_TIERS.index(first):] if knows_tiers(cli.path) else ()
    return [*named, *(["--model", "auto", "--fusion-tier", t] for t in tiers), []]


def _model(run: str, kind: str) -> str:
    """그 실행에 쓸 모델(Copilot 이면 단계) — 맡기기 모델 표를 읽는 자를 프로세스로 부른다. 못 읽으면 빈 글."""
    if run == C.FOR_REPORT and kind == C.CLI_COPILOT:
        return C.REPORT_TIER
    try:
        done = subprocess.run(P.python_argv(MODEL_TABLE, kind, C.WEIGHTS[run], site()), stdin=subprocess.DEVNULL,
                              capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=MODEL_TABLE_S, **P.quiet())
    except (OSError, subprocess.TimeoutExpired):
        return ""
    return done.stdout.strip() if done.returncode == 0 else ""


def knows_tiers(copilot: pathlib.Path) -> bool:
    """그 Copilot CLI 가 단계 인자를 아나 — 모르는 인자가 붙으면 `--version` 도 실패한다. 모델은 안 부른다."""
    try:
        return subprocess.run([str(copilot), "--fusion-tier", C.FUSION_TIERS[-1], "--version"], stdin=subprocess.DEVNULL, capture_output=True,
                              timeout=B.COPILOT_ANSWER_TIMEOUT_S, **P.quiet()).returncode == 0
    except (OSError, subprocess.TimeoutExpired):
        return False


def tier_refused(said: str) -> bool:
    """Copilot 이 그 모델이나 단계를 이 계정에 안 연다고 했나 — 대화를 세우기 전의 거절이라 아무것도 안 했고, 다른 단계로 다시 띄워도 두 번 하는 일이 없다."""
    return SESSION_REFUSED in said or bool(re.search(f"{TIER_OFF}|{MODEL_OFF}", said, re.I | re.S))


def step_down(tries: list[list[str]], start: Callable[[list[str]], T], refused: Callable[[T], bool]) -> tuple[T, list[list[str]]]:
    """모델의 단계(`model_tries`)를 앞에서부터 띄운다(`start`) — 이 계정에 안 연다는 거절(`refused`)이면 다음 단계로. 끝 단계는 거절됐나 안 본다.
    내는 것 — (`start` 가 낸 것, 그 단계부터의 남은 차례)."""
    while True:
        got = start(tries[0])
        if len(tries) == 1 or not refused(got):
            return got, tries
        tries = tries[1:]


def model_word(args: list[str]) -> str:
    """띄운 모델의 이름 — claude 는 모델, Copilot 은 「Copilot Fusion 단계」, 안 댔으면 빈 글."""
    return f"{FUSION_NAME} {args[-1]}" if "--fusion-tier" in args else args[-1] if args else ""


def gate_python() -> str:
    """입구를 돌릴 파이썬 — 창 없는 판(pythonw)이면 곁의 python 이다. 입구는 셸에 출력을 돌려줘야 한다."""
    exe = pathlib.Path(sys.executable)
    console = exe.with_name("python.exe")
    return str(console) if exe.name.lower() == "pythonw.exe" and console.is_file() else str(exe)


def write_gate(folder: pathlib.Path, policy_name: str) -> pathlib.Path:
    """입구의 이름표를 `folder/HAND_GATE_DIR` 에 새로 쓰고 그 폴더를 낸다. 권한 파일의 자리는 이름표가 제 자리에서 짓는다 — 모델이 바꿀 환경값을 안 거친다.
    ⚠ Windows 의 이름표는 .ps1 이다 — .cmd 는 cmd.exe 가 인자를 한 번 더 읽어, 빈칸 없는 인자에 든 `&` · `|` 가 입구를 거치지 않은 명령이 된다.
    ⚠ 그 안에서 파이프와 콘솔을 UTF-8 로 세운다 — PowerShell 5.1 은 파이프로 넘기는 글을 ASCII 로 바꿔 한글이 깨진다."""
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


def child_env(env: dict[str, str], kind: str, runner: str = C.RUNNER_HEADER_VALUE) -> dict[str, str]:
    """띄울 명령줄(`kind`)의 환경 — 겹친 세션의 표지와, Copilot 이면 저장된 로그인을 가리는 값을 걷는다. 회사 연결(`GATEWAY_ENV`)은 사용자 환경값이
    진본이라 거기서 다시 읽고, 없으면 `env` 의 값을 둔다. 루프백 프록시를 지날 때만 띄운 쪽(`runner`)의 표 머리를 이미 든 머리 줄 곁에 더한다."""
    drop = (*C.NESTED_ENV, *(C.COPILOT_DROP_ENV if kind == C.CLI_COPILOT else ()))
    out = {k: v for k, v in env.items() if k not in drop}
    for name in C.GATEWAY_ENV:
        if value := user_env(name, out.get(name, "")):
            out[name] = value
    if _loopback_proxy(out):
        lines = [line for line in (out.get(C.CUSTOM_HEADERS_ENV) or "").splitlines()
                 if line.strip() and line.split(":", 1)[0].strip().lower() != C.RUNNER_HEADER]
        out[C.CUSTOM_HEADERS_ENV] = "\n".join(lines + [f"{C.RUNNER_HEADER}: {runner}"])
    return out
