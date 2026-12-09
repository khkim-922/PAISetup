"""작업 스케줄러 바탕 — 비서의 작업 하나를 schtasks · PowerShell 로 걸고 · 묻고 · 지우고, 그 답을 푼다. 바깥은 작업 스케줄러 하나다. 작업 정의의 틀(`DEFINITION` — 한 번에 하나 · 로그온한 사람의 세션 · 창 없는 파이썬)도 여기 하나다. 작업마다 다른 것(이름 ·
설명 · 부르는 인자 · 시작 때 · 시한)은 부르는 쪽의 작업 손이 든다.

이 파일의 원본은 스킬 mailbox-scan 의 `scripts/task_base.py` 다 — 같은 몸이 필요한 위 스킬은 이 파일을 바이트째 베껴 들고(스킬끼리 코드를
싣지 않는다), 원본 스킬은 누가 베끼는지 모른다. 원본만 고치고 베낀다.

    done = ask(register_command(task_name, xml_path))           # Answer(code, out, err) — 출력은 물을 때 푼다
    ask(query_command(task_name)) · ask(delete_command(task_name))
    d = read_definition(done.out)                               # 걸린 정의의 설명 · 간격 · 켜짐 · 한 번에 하나 · 부르는 것
    on = is_enabled(d)                                          # 걸린 작업이 켜져 있나 — 사람이 작업 스케줄러에서 끈 작업은 거짓
    parts = template_pattern(틀, 칸마다의_꼴).fullmatch(인자)   # 틀로 지은 인자를 칸으로 되읽는다
    shown(register_command(task_name, xml_path))                # 사람에게 보일 명령줄
    xml = definition(description=설명, every=분, start=때, logon_delay=분, limit=분, arguments=인자, workdir=경로, enabled=참)   # 등록할 정의
"""

from __future__ import annotations

import getpass
import locale
import os
import pathlib
import re
import string
import subprocess
import sys
from dataclasses import dataclass
from datetime import datetime
from xml.sax.saxutils import escape

from proc_base import quiet   # 창 없이 띄우는 인자 — 프로세스 바탕(이 파일을 베껴 든 스킬도 함께 베껴 싣는 자리에 둔다)

SCHTASKS = "schtasks.exe"
# 로그온한 뒤 첫 판까지(분)의 바탕 — 로그온 직후 세션 손이 서기를 조금 기다린다. 일일 보고의 시계 작업도 이 값 그대로 깬다
SCAN_LOGON_DELAY_MIN = 2
# 스캔 한 판이 손을 부르는 시간의 상한(초) — 넘으면 다 본 상자까지 적고 다음 판이 잇는다. 일일 보고의 시계가 청한 판이 앞 판의 잠금을 이만큼
# 기다린다 — 앞 판은 이 안에서 손을 놓는다
SCAN_RUN_BUDGET_S = 15 * 60
ASK_TIMEOUT_S = 60     # 작업 스케줄러 · PowerShell 한 번의 끝 — 멈춘 schtasks 가 부른 쪽(잠금을 쥔 시계 판)을 영영 붙들지 않게
# 가짜 회사 시험장이 세운 환경의 표지 — 이것이 선 프로세스는 시험 중이다. 시험장의 실행기(run.py)가 이 모듈의 `ask` 를 PC 대역으로
#   갈아 끼워 부르니, 갈아 끼우지 않은 이 몸에 schtasks 가 닿았다면 손을 직접 부른 것이다 — 그대로 띄우면 이 PC 의 진짜 작업
#   스케줄러에 시험의 작업이 걸려, 시험이 끝난 뒤에도 사람의 로그온 · 정한 시각마다 돈다
FAKE_WORLD_ENV = "FAKE_COMPANY_CTL"
FAKE_WORLD_REFUSAL = ("가짜 회사 시험장 안이라 이 PC 의 작업 스케줄러를 부르지 않았다 — 작업을 걸고 · 묻고 · 지우는 손은 "
                      "시험장의 실행기(run.py)로 부르면 PC 대역이 받는다")


# 작업 정의의 틀 — 비서의 작업이 다 이 꼴로 선다. 각 칸이 왜 그 값인가는 스킬 mailbox-scan 의 `references/DESIGN.md` 「스캔 예약」이 든다
DEFINITION = """<?xml version="1.0" encoding="UTF-16"?>
<Task version="1.2" xmlns="http://schemas.microsoft.com/windows/2004/02/mit/task">
  <RegistrationInfo>
    <Description>{description}</Description>
  </RegistrationInfo>
  <Triggers>
    <TimeTrigger>
      <Repetition>
        <Interval>PT{every}M</Interval>
        <StopAtDurationEnd>false</StopAtDurationEnd>
      </Repetition>
      <StartBoundary>{start}</StartBoundary>
      <Enabled>true</Enabled>
    </TimeTrigger>
    <LogonTrigger>
      <Enabled>true</Enabled>
      <UserId>{user}</UserId>
      <Delay>PT{logon_delay}M</Delay>
    </LogonTrigger>
  </Triggers>
  <Principals>
    <Principal id="Author">
      <UserId>{user}</UserId>
      <LogonType>InteractiveToken</LogonType>
      <RunLevel>LeastPrivilege</RunLevel>
    </Principal>
  </Principals>
  <Settings>
    <MultipleInstancesPolicy>IgnoreNew</MultipleInstancesPolicy>
    <DisallowStartIfOnBatteries>false</DisallowStartIfOnBatteries>
    <StopIfGoingOnBatteries>false</StopIfGoingOnBatteries>
    <AllowHardTerminate>true</AllowHardTerminate>
    <StartWhenAvailable>true</StartWhenAvailable>
    <RunOnlyIfNetworkAvailable>false</RunOnlyIfNetworkAvailable>
    <IdleSettings>
      <StopOnIdleEnd>false</StopOnIdleEnd>
      <RestartOnIdle>false</RestartOnIdle>
    </IdleSettings>
    <AllowStartOnDemand>true</AllowStartOnDemand>
    <Enabled>{enabled}</Enabled>
    <Hidden>false</Hidden>
    <RunOnlyIfIdle>false</RunOnlyIfIdle>
    <WakeToRun>false</WakeToRun>
    <ExecutionTimeLimit>PT{limit}M</ExecutionTimeLimit>
    <Priority>7</Priority>
  </Settings>
  <Actions Context="Author">
    <Exec>
      <Command>{pythonw}</Command>
      <Arguments>{arguments}</Arguments>
      <WorkingDirectory>{workdir}</WorkingDirectory>
    </Exec>
  </Actions>
</Task>
"""


def windowless_python() -> pathlib.Path:
    """창 없는 파이썬(pythonw.exe) — 지금 도는 파이썬 곁. 없으면 지금 파이썬(창이 뜬다 — 부르는 쪽이 알린다)."""
    here = pathlib.Path(sys.executable)
    w = here.with_name("pythonw.exe")
    return w if w.is_file() else here


def user_id() -> str:
    """작업을 돌릴 사용자 — 「도메인\\이름」(도메인이 없으면 이름)."""
    domain = os.environ.get("USERDOMAIN", "").strip()
    return f"{domain}\\{getpass.getuser()}" if domain else getpass.getuser()


def definition(*, description: str, every: int, start: datetime, logon_delay: int, limit: int, arguments: str, workdir: pathlib.Path,
               enabled: bool = True) -> str:
    """등록할 작업 정의(XML) — 틀(`DEFINITION`)에 설명 · 주기(분) · 첫 판의 때 · 로그온 뒤 첫 판(분) · 한 판의 시한(분) · 창 없는 파이썬이 받을
    인자 · 작업 폴더 · 켜짐을 채운다. 돌릴 사람과 파이썬은 이 PC 에서 읽는다(`user_id` · `windowless_python`)."""
    return DEFINITION.format(description=escape(description), every=every, start=start.strftime("%Y-%m-%dT%H:%M:%S"), user=escape(user_id()),
                             logon_delay=logon_delay, limit=limit, pythonw=escape(str(windowless_python())), arguments=escape(arguments),
                             workdir=escape(str(workdir)), enabled="true" if enabled else "false")


def template_pattern(template: str, forms: dict[str, str]) -> re.Pattern[str]:
    """`str.format` 틀을 그 틀로 지은 글을 되읽는 정규식으로 — 글자는 그대로, 칸마다 `forms` 의 꼴을 이름 붙은 묶음으로 잡는다."""
    parts = []
    for literal, name, _, _ in string.Formatter().parse(template):
        parts.append(re.escape(literal))
        if name:
            parts.append(f"(?P<{name}>{forms[name]})")
    return re.compile("".join(parts))


def write_xml(path: pathlib.Path, xml: str) -> None:
    """schtasks /XML 이 받는 꼴로 쓴다 — UTF-16(BOM)."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(xml, encoding="utf-16")


def register_command(task_name: str, xml_path: pathlib.Path) -> list[str]:
    """정의 파일로 작업을 거는 schtasks 명령줄."""
    return [SCHTASKS, "/Create", "/TN", task_name, "/XML", str(xml_path), "/F"]


def query_command(task_name: str) -> list[str]:
    """걸린 작업의 정의를 묻는 schtasks 명령줄."""
    return [SCHTASKS, "/Query", "/TN", task_name, "/XML"]


def delete_command(task_name: str) -> list[str]:
    """작업을 지우는 schtasks 명령줄."""
    return [SCHTASKS, "/Delete", "/TN", task_name, "/F"]


def shown(cmd: list[str]) -> str:
    """사람에게 보일 명령줄 — 빈칸이 든 인자는 따옴표에 싼다."""
    return " ".join(f'"{c}"' if " " in c else c for c in cmd)


@dataclass
class Answer:
    """작업 스케줄러 · PowerShell 한 번의 답 — 종료 값과 받은 그대로의 표준 출력 · 표준 오류. 글자(`out` · `err`)는 읽는 쪽이 물을 때만
    푼다 — 종료 값만 보는 쪽이 못 푸는 출력에 넘어지지 않게."""
    code: int
    raw_out: bytes
    raw_err: bytes

    @property
    def out(self) -> str:
        """표준 출력을 푼 글자."""
        return decode(self.raw_out)

    @property
    def err(self) -> str:
        """표준 오류를 푼 글자."""
        return decode(self.raw_err)


def ask(command: list[str], env: dict[str, str] | None = None) -> Answer:
    """작업 스케줄러(schtasks) · PowerShell 을 한 번 띄워 답을 받는다 — 출력은 물을 때 `decode` 로 푼다. 창 없이 띄운다 — 창 없는 파이썬(작업
    스케줄러의 판)에서 부르면 콘솔 아이가 사람 앞에 창을 띄운다. `ASK_TIMEOUT_S` 를 넘기거나 못 띄우면 종료 값 -1 과 그 까닭.
    가짜 회사 시험장 안(`FAKE_WORLD_ENV`)의 schtasks 는 띄우지 않고 종료 값 -1 과 `FAKE_WORLD_REFUSAL` 이다."""
    if os.environ.get(FAKE_WORLD_ENV) and command and pathlib.Path(command[0]).name.lower() == SCHTASKS.lower():
        return Answer(-1, b"", FAKE_WORLD_REFUSAL.encode("utf-8"))
    try:
        done = subprocess.run(command, capture_output=True, env=env, timeout=ASK_TIMEOUT_S, **quiet())
    except (OSError, subprocess.TimeoutExpired) as exc:
        return Answer(-1, b"", f"{type(exc).__name__}: {exc}".encode("utf-8"))
    return Answer(done.returncode, done.stdout, done.stderr)


def decode(raw: bytes) -> str:
    """작업 스케줄러 · PowerShell 의 출력 — UTF-16(BOM · 0 바이트)이나 UTF-8, 아니면 콘솔의 OEM 코드 페이지(한글 윈도는 949)다.
    `-X utf8` 로 돌면 로캘이 UTF-8 로 보여 그 코드 페이지를 따로 묻는다."""
    if raw.startswith((b"\xff\xfe", b"\xfe\xff")) or b"\x00" in raw[:200]:
        return raw.decode("utf-16", errors="replace")
    try:
        return raw.decode("utf-8")
    except UnicodeDecodeError:
        pass
    if sys.platform == "win32":
        import ctypes
        return raw.decode(f"cp{ctypes.windll.kernel32.GetOEMCP()}", errors="replace")
    return raw.decode(locale.getencoding(), errors="replace")


def read_definition(xml: str) -> dict[str, str]:
    """작업 스케줄러가 돌려준 정의(XML)에서 사람에게 말할 것 — 설명 · 간격 · 로그온 뒤 첫 판까지 · 켜짐 · 한 번에 하나 · 부르는 인자."""
    import xml.etree.ElementTree as ET
    ns = {"t": "http://schemas.microsoft.com/windows/2004/02/mit/task"}
    root = ET.fromstring(xml)

    def text(path: str) -> str:
        """정의에서 그 자리의 글 — 없으면 빈 글."""
        node = root.find(path, ns)
        return (node.text or "").strip() if node is not None else ""
    return {"description": text("./t:RegistrationInfo/t:Description"), "interval": text(".//t:TimeTrigger/t:Repetition/t:Interval"),
            "logon_delay": text(".//t:LogonTrigger/t:Delay"), "enabled": text("./t:Settings/t:Enabled"),
            "instances": text("./t:Settings/t:MultipleInstancesPolicy"), "command": text(".//t:Exec/t:Command"),
            "arguments": text(".//t:Exec/t:Arguments")}


def is_enabled(d: dict[str, str]) -> bool:
    """걸린 정의(`read_definition`)가 켜진 작업인가 — 작업 스케줄러가 「꺼짐」으로 적은 것만 거짓(칸이 없으면 켜짐이 기본이다)."""
    return d.get("enabled", "").strip().lower() != "false"
