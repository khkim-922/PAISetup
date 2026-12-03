"""시계의 작업 스케줄러 손 — 작업 하나(`TASK_NAME`)가 몇 분마다 `clock.py tick` 을 창 없이(pythonw) 부르게 정의를 짓는다. 되풀이 작업의
틀과 schtasks · PowerShell 을 띄우고 그 출력을 푸는 몸은 곁의 `task_base` 가 든다(스킬 mailbox-scan 의 원본을 베낀 몸이다). 한 번만 도는
작업의 틀(`ONCE_DEFINITION`)과 정의를 받나 묻는 PowerShell(`VALIDATE_PS`)은 이 시계만 쓰니 여기 든다.
시작 때는 주기의 절반 뒤에 건다 — 몇 분마다 도는 스캔 작업을 켠 PC 에서도 둘이 같은 분에 깨지 않는다(같은 분에 깨면 시계가 청한 판이 앞
판을 기다리게 된다). 로그온 뒤 첫 판은 바탕(`LOGON_DELAY_MIN`)만 기다린다 — 보고 시각이 지나 PC 를 켜셨으면 그 판이 곧 로그인하고 보고를 띄운다.

    xml = task_xml(every=분, home=경로, hand=경로, enabled=참)   # 등록할 정의(UTF-16 으로 쓴다 — schtasks /XML 이 그 꼴을 받는다)
    arguments_parts(d["arguments"])                     # 걸린 정의의 인자를 거는 꼴의 칸(입구 · 사용자 폴더 · 손)으로 — 그 꼴이 아니면 None
    xml = give_back_xml(at=때, home=경로, hand=경로)    # 돌려줄 때에 시계 판 한 번을 부르는 한 번만의 작업(GIVE_BACK_TASK_NAME)
    ok = accepted(task_base.ask(validate_command(), env=validate_env(xml_path)))   # 작업 스케줄러가 정의를 받나(등록 안 함)
"""

from __future__ import annotations

import os
import pathlib
from datetime import datetime, timedelta
from xml.sax.saxutils import escape

from task_base import SCAN_LOGON_DELAY_MIN, Answer, definition, template_pattern, user_id, windowless_python
from unattended_const import CLOCK_ENTRY, CLOCK_TIME_LIMIT_MIN, HERE

TASK_LEAF = "daily-brief"                       # 작업의 이름 — 사람이 읽는 줄이 이 이름으로 댄다
TASK_NAME = r"\mail-secretary" + "\\" + TASK_LEAF   # 사용자 폴더와 같은 이름의 작업 폴더 — 옛 판의 스캔 작업(mailbox-scan)이 섰던 자리다
FIRST_DELAY_MIN = 1                             # 등록한 뒤 첫 판까지(여기에 주기의 절반을 더한다)
LOGON_DELAY_MIN = SCAN_LOGON_DELAY_MIN          # 로그온 뒤 첫 판까지 — 바탕 그대로(주기의 절반을 안 더한다: 그만큼 늦게 보고한다)
DESCRIPTION = ("일일 보고의 시계 — {every}분마다 정한 시각의 보고와 보고 창의 누름을 살핀다(보고 시각에 메일함 스캔에 한 판을 청해 "
               "보고를 띄운다)")   # 작업 스케줄러 화면에 보이는 설명

GIVE_BACK_TASK_NAME = TASK_NAME + "-give-back"   # 돌려줄 때에 한 번만 깨는 작업 — 시계의 주기를 기다리지 않고 그 때 시계 판 한 번을 부른다
GIVE_BACK_DESCRIPTION = "일일 보고의 시계 — 보고 앞에 스스로 한 사내 로그인을 돌려줄 때에 시계 판을 한 번 부른다(돌고 나면 지워진다)"

ONCE_EXPIRE_MIN = 60   # 한 번만 도는 작업의 끝 경계 — 깰 때 뒤 이만큼. 그 뒤 작업 스케줄러가 작업을 지운다(놓친 때를 이 안에 곧 돈다)
VALIDATE_ENV = "DAILY_BRIEF_TASK_XML"           # 정의를 받나 물을 때 정의 파일의 자리를 PowerShell 에 건네는 환경변수
# 작업 스케줄러가 정의를 받나만 묻는 PowerShell — 정의 파일의 자리를 환경변수(`VALIDATE_ENV`)로 받아 XML 을 넣어 볼 뿐 등록하지 않는다. 받으면
# `VALIDATE_OK` 를 낸다
VALIDATE_OK = "ok"
VALIDATE_PS = (f"$x = [IO.File]::ReadAllText($env:{VALIDATE_ENV}); $s = New-Object -ComObject Schedule.Service; $s.Connect(); "
               "$d = $s.NewTask(0); $d.XmlText = $x; '" + VALIDATE_OK + "'")

# 작업이 부르는 명령의 인자 — 사용자 폴더 · 손의 자리를 명령줄에 굳힌다(작업은 대화의 환경변수를 안 물려받는다). 거는 쪽(`tick_arguments`)과
# 되읽는 쪽(`arguments_parts`)이 이 틀 하나에서 나온다. 사용자 PC 의 작업 정의에 굳는 글이라 바꾸면 이미 건 PC 의 작업은 옛 꼴로 남는다
TICK_ARGUMENTS = '-X utf8 -I "{clock_py}" tick --dir "{home}" --hand "{hand}"'
TICK_ARGUMENTS_READ = template_pattern(TICK_ARGUMENTS, {"clock_py": r'[^"]*', "home": r'[^"]*', "hand": r'[^"]*'})


ONCE_DEFINITION = """<?xml version="1.0" encoding="UTF-16"?>
<Task version="1.2" xmlns="http://schemas.microsoft.com/windows/2004/02/mit/task">
  <RegistrationInfo>
    <Description>{description}</Description>
  </RegistrationInfo>
  <Triggers>
    <TimeTrigger>
      <StartBoundary>{start}</StartBoundary>
      <EndBoundary>{end}</EndBoundary>
      <Enabled>true</Enabled>
    </TimeTrigger>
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
    <Enabled>true</Enabled>
    <Hidden>false</Hidden>
    <RunOnlyIfIdle>false</RunOnlyIfIdle>
    <WakeToRun>false</WakeToRun>
    <DeleteExpiredTaskAfter>PT0S</DeleteExpiredTaskAfter>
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


def tick_arguments(home: pathlib.Path, hand: pathlib.Path) -> str:
    """작업이 부르는 명령의 인자 — 틀(`TICK_ARGUMENTS`)에 입구 · 사용자 폴더 · 손을 채운다."""
    return TICK_ARGUMENTS.format(clock_py=HERE / CLOCK_ENTRY, home=home, hand=hand)


def arguments_parts(arguments: str) -> dict[str, str] | None:
    """걸린 시계의 인자를 틀의 칸(입구 `clock_py` · 사용자 폴더 `home` · 손 `hand`)으로 되읽는다 — 그 틀로 지은 글이 아니면 None."""
    got = TICK_ARGUMENTS_READ.fullmatch(arguments.strip())
    return got.groupdict() if got else None


def task_xml(*, every: int, home: pathlib.Path, hand: pathlib.Path, start: datetime | None = None, enabled: bool = True) -> str:
    """등록할 작업 정의(XML) — 바탕의 틀(`task_base.definition`)에 주기 · 사용자 폴더 · 손 · 켜짐을 채운다. 시작 때는 주기의 절반 늦게,
    로그온 뒤 첫 판은 `LOGON_DELAY_MIN` 뒤에 둔다."""
    half = every // 2
    return definition(description=DESCRIPTION.format(every=every), every=every,
                      start=start or datetime.now() + timedelta(minutes=FIRST_DELAY_MIN + half), logon_delay=LOGON_DELAY_MIN,
                      limit=CLOCK_TIME_LIMIT_MIN, arguments=tick_arguments(home, hand), workdir=HERE, enabled=enabled)


def give_back_xml(*, at: datetime, home: pathlib.Path, hand: pathlib.Path) -> str:
    """돌려줄 때(`at` · 이 PC 의 시각)에 시계 판 한 번을 부르는 한 번만의 작업 정의 — 부르는 명령은 시계 작업과 같다(`tick_arguments`)."""
    return once_definition(description=GIVE_BACK_DESCRIPTION, at=at, limit=CLOCK_TIME_LIMIT_MIN, arguments=tick_arguments(home, hand), workdir=HERE)


def once_definition(*, description: str, at: datetime, limit: int, arguments: str, workdir: pathlib.Path) -> str:
    """한 번만 도는 작업의 정의(XML) — 그 때(`at` · 이 PC 의 시각)에 한 번 깨고, 그 때를 놓쳤으면 깰 수 있을 때 곧 돈다. 돌고 나면 작업 스케줄러가
    지운다(`DeleteExpiredTaskAfter` — 끝 경계가 지난 뒤). 돌릴 사람 · 파이썬 · 한 번에 하나는 되풀이 작업의 틀과 같다."""
    ends = at + timedelta(minutes=ONCE_EXPIRE_MIN)
    return ONCE_DEFINITION.format(description=escape(description), start=at.strftime("%Y-%m-%dT%H:%M:%S"), end=ends.strftime("%Y-%m-%dT%H:%M:%S"),
                                  user=escape(user_id()), limit=limit, pythonw=escape(str(windowless_python())), arguments=escape(arguments),
                                  workdir=escape(str(workdir)))


def validate_command() -> list[str]:
    """작업 스케줄러가 정의를 받나만 묻는 PowerShell 명령줄(등록 안 함) — 정의 파일의 자리는 환경변수 `VALIDATE_ENV` 로 받는다."""
    return ["powershell.exe", "-NoProfile", "-NonInteractive", "-Command", VALIDATE_PS]


def validate_env(xml_path: pathlib.Path) -> dict[str, str]:
    """정의를 받나 묻는 PowerShell 의 환경 — 지금 환경에 정의 파일의 자리를 `VALIDATE_ENV` 라는 이름으로 얹는다."""
    return {**os.environ, VALIDATE_ENV: str(xml_path)}


def accepted(done: Answer) -> bool:
    """정의를 받나 물은 답(`validate_command`)이 「받는다」인가 — 종료 0 이고 끝 글이 `VALIDATE_OK` 다."""
    return done.code == 0 and done.out.strip().endswith(VALIDATE_OK)
