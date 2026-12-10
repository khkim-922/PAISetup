"""시계의 작업 스케줄러 손 — 작업 하나(`TASK_NAME`)가 보고 시각마다 하루 한 번과 로그온할 때 `clock.py tick` 을 창 없이(pythonw) 부르게
정의를 짓고, 보고 시각표가 바뀌면 걸린 시계의 시각을 따라 고친다. 작업의 틀과 schtasks · PowerShell 을 띄우고 그 출력을 푸는 몸은 곁의
`task_base` 가 든다(스킬 mailbox-scan 의 원본을 베낀 몸이다). 깨우는 때(`<Triggers>`)와 한 번만 도는 작업의 틀(`ONCE_DEFINITION`) · 정의를
받나 묻는 PowerShell(`VALIDATE_PS`)은 이 시계만 쓰니 여기 든다.
되풀이하지 않는다 — 깬 판 하나가 로그인 · 메일함 읽기 · 띄우기를 하고, 띄운 보고의 끝은 지킴이가 판 한 번으로 받는다(`loan.wake_after`). 로그온
뒤 첫 판은 바탕(`LOGON_DELAY_MIN`)만 기다린다 — 보고 시각이 지나 PC 를 켜셨으면 그 판이 곧 로그인하고 보고를 띄운다.

    xml = task_xml(times=["07:30"], home=경로, hand=경로, enabled=참)   # 등록할 정의(UTF-16 으로 쓴다 — schtasks /XML 이 그 꼴을 받는다)
    arguments_parts(d["arguments"])                     # 걸린 정의의 인자를 거는 꼴의 칸(입구 · 사용자 폴더 · 손)으로 — 그 꼴이 아니면 None
    times_of(xml)                                       # 걸린 정의가 깨우는 보고 시각들(「HH:MM」 정렬)
    line = follow(home, times)                          # 보고 시각표가 바뀐 뒤 — 이 홈을 부르는 걸린 시계를 그 시각으로 다시 건다
    xml = give_back_xml(at=때, home=경로, hand=경로)    # 돌려줄 때에 시계 판 한 번을 부르는 한 번만의 작업(GIVE_BACK_TASK_NAME)
    ok = accepted(task_base.ask(validate_command(), env=validate_env(xml_path)))   # 작업 스케줄러가 정의를 받나(등록 안 함)
"""

from __future__ import annotations

import os
import pathlib
import re
from datetime import datetime, timedelta
import xml.etree.ElementTree as ET
from xml.sax.saxutils import escape

import task_base as TB
from task_base import DEFINITION, SCAN_LOGON_DELAY_MIN, Answer, template_pattern, user_id, windowless_python
from unattended_const import CLOCK_ENTRY, CLOCK_TIME_LIMIT_MIN, CLOCK_XML_FILE, HERE

TASK_LEAF = "daily-brief"                       # 작업의 이름 — 사람이 읽는 줄이 이 이름으로 댄다
TASK_NAME = r"\mail-secretary" + "\\" + TASK_LEAF   # 사용자 폴더와 같은 이름의 작업 폴더 — 옛 판의 스캔 작업(mailbox-scan)이 섰던 자리다
LOGON_DELAY_MIN = SCAN_LOGON_DELAY_MIN          # 로그온 뒤 첫 판까지 — 바탕 그대로(보고 시각이 지나 켠 PC 가 곧 보고한다)
DESCRIPTION = ("일일 보고의 시계 — 보고 시각마다와 로그온할 때 깨어, 그 칸의 보고가 아직이면 메일함 스캔에 한 판을 청해 보고를 "
               "띄운다")   # 작업 스케줄러 화면에 보이는 설명
TASK_NS = {"t": "http://schemas.microsoft.com/windows/2004/02/mit/task"}

GIVE_BACK_TASK_NAME = TASK_NAME + "-give-back"   # 돌려줄 때에 한 번만 깨는 작업 — 그 때 시계 판 한 번을 부른다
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


# 시계가 깨는 때 — 보고 시각마다 날마다 한 번(`DAILY_TRIGGER` 를 시각 수만큼)과 로그온할 때. 되풀이(`Repetition`)는 없다. 놓친 시각(꺼져
# 있던 PC)은 바탕의 `StartWhenAvailable` 로 켤 때 곧 돈다. 서울 벽시계로 단다 — 시각표가 서울 시각이다
DAILY_TRIGGER = """    <CalendarTrigger>
      <StartBoundary>2026-01-01T{at}:00+09:00</StartBoundary>
      <Enabled>true</Enabled>
      <ScheduleByDay>
        <DaysInterval>1</DaysInterval>
      </ScheduleByDay>
    </CalendarTrigger>
"""
LOGON_TRIGGER = re.search(r" *<LogonTrigger>.*?</LogonTrigger>\n", DEFINITION, re.S).group(0)   # 로그온 깨우기는 바탕의 꼴 그대로
CLOCK_DEFINITION = re.sub(r"<Triggers>.*?</Triggers>", lambda _: "<Triggers>\n{triggers}  </Triggers>", DEFINITION, flags=re.S)


# 한 번만 도는 작업의 틀 — 바탕의 되풀이 틀(`task_base.DEFINITION`)에서 짓는다: 깨는 때만 한 번의 때(끝 경계가 있는)로 갈고, 늘 켜 두고,
# 끝 경계가 지나면 작업 스케줄러가 지운다(`DeleteExpiredTaskAfter`). 돌릴 사람 · 파이썬 · 한 번에 하나는 바탕 그대로다
ONCE_TRIGGERS = """<Triggers>
    <TimeTrigger>
      <StartBoundary>{start}</StartBoundary>
      <EndBoundary>{end}</EndBoundary>
      <Enabled>true</Enabled>
    </TimeTrigger>
  </Triggers>"""
ONCE_DEFINITION = (re.sub(r"<Triggers>.*?</Triggers>", lambda _: ONCE_TRIGGERS, DEFINITION, flags=re.S).replace("{enabled}", "true")
                   .replace("    <ExecutionTimeLimit>", "    <DeleteExpiredTaskAfter>PT0S</DeleteExpiredTaskAfter>\n    <ExecutionTimeLimit>"))
# ↑ 바탕(스킬 mailbox-scan 의 원본)의 꼴이 바뀌어 갈 자리가 사라지면 지우는 줄 없이 조용히 선다 — 그때는 싣는 순간 멈춘다
assert ONCE_DEFINITION.count("<EndBoundary>") == ONCE_DEFINITION.count("<DeleteExpiredTaskAfter>") == 1 and "{enabled}" not in ONCE_DEFINITION


def tick_arguments(home: pathlib.Path, hand: pathlib.Path) -> str:
    """작업이 부르는 명령의 인자 — 틀(`TICK_ARGUMENTS`)에 입구 · 사용자 폴더 · 손을 채운다."""
    return TICK_ARGUMENTS.format(clock_py=HERE / CLOCK_ENTRY, home=home, hand=hand)


def arguments_parts(arguments: str) -> dict[str, str] | None:
    """걸린 시계의 인자를 틀의 칸(입구 `clock_py` · 사용자 폴더 `home` · 손 `hand`)으로 되읽는다 — 그 틀로 지은 글이 아니면 None."""
    got = TICK_ARGUMENTS_READ.fullmatch(arguments.strip())
    return got.groupdict() if got else None


def same_path(a: str | pathlib.Path, b: str | pathlib.Path) -> bool:
    """두 경로가 같은 자리인가 — 디스크의 철자로 편 뒤(짧은 이름 `RUNNER~1` 따위 · `..`) 윈도의 대소문자 · 사이 글자(`/` · `\\`)를
    고르고 견준다. 한쪽만 편 철자로 오면(`resolve()`) 같은 자리를 다른 홈으로 읽는다 — 걸린 시계가 이 홈을 부르나를 이 하나로 가린다."""
    return os.path.normcase(os.path.realpath(str(a))) == os.path.normcase(os.path.realpath(str(b)))


def task_xml(*, times: list[str], home: pathlib.Path, hand: pathlib.Path, enabled: bool = True) -> str:
    """등록할 작업 정의(XML) — 깨우는 때(보고 시각 `times` 마다 · 로그온 뒤 `LOGON_DELAY_MIN`)와 사용자 폴더 · 손 · 켜짐을 채운다. 시각이 없으면
    로그온 깨우기만 선다(보고가 안 걸린 판은 아무것도 안 한다)."""
    user = escape(user_id())
    triggers = "".join(DAILY_TRIGGER.format(at=t) for t in sorted(times)) + LOGON_TRIGGER.format(user=user, logon_delay=LOGON_DELAY_MIN)
    return CLOCK_DEFINITION.format(description=escape(DESCRIPTION), triggers=triggers, user=user, limit=CLOCK_TIME_LIMIT_MIN, pythonw=escape(str(windowless_python())),
                                   arguments=escape(tick_arguments(home, hand)), workdir=escape(str(HERE)),
                                   enabled="true" if enabled else "false")


def times_of(xml: str) -> list[str]:
    """걸린 정의가 날마다 깨우는 시각들 — 「HH:MM」 정렬. 되풀이로 깨우는 옛 정의는 시각이 없다."""
    root = ET.fromstring(xml)
    starts = [n.text or "" for n in root.findall(".//t:CalendarTrigger/t:StartBoundary", TASK_NS)]
    return sorted(s[11:16] for s in starts if len(s) >= 16)


def follow(home: pathlib.Path, times: list[str]) -> str:
    """보고 시각표가 바뀐 뒤 — 걸린 시계가 이 사용자 폴더를 거는 꼴로 부르고 깨우는 시각이 `times` 와 다르면, 그 손 · 켜짐 그대로 그 시각으로
    다시 건다. 시계가 없거나 · 손으로 고친 꼴이거나 · 다른 사용자 폴더를 부르면 안 건드린다. 내는 것 — 다시 걸었으면 끝 줄의 구절, 아니면 ""."""
    done = TB.ask(TB.query_command(TASK_NAME))
    if done.code != 0:
        return ""
    xml = done.out.strip()
    d = TB.read_definition(xml)
    parts = arguments_parts(d["arguments"])
    if parts is None or not same_path(parts["home"], home):
        return ""
    if times_of(xml) == sorted(times):
        return ""
    path = home / CLOCK_XML_FILE
    TB.write_xml(path, task_xml(times=times, home=home, hand=pathlib.Path(parts["hand"]), enabled=TB.is_enabled(d)))
    return FOLLOWED if TB.ask(TB.register_command(TASK_NAME, path)).code == 0 else FOLLOW_REFUSED


FOLLOWED = " · 시계도 그 시각에 깨게 고쳤다"
FOLLOW_REFUSED = " · ⚠ 시계를 그 시각으로 못 고쳤다(작업 스케줄러가 거절했다) — 다음: clock.py adopt"


def give_back_xml(*, at: datetime, home: pathlib.Path, hand: pathlib.Path) -> str:
    """돌려줄 때(`at` · 이 PC 의 시각)에 시계 판 한 번을 부르는 한 번만의 작업 정의 — 부르는 명령은 시계 작업과 같다(`tick_arguments`)."""
    return once_definition(description=GIVE_BACK_DESCRIPTION, at=at, limit=CLOCK_TIME_LIMIT_MIN, arguments=tick_arguments(home, hand), workdir=HERE)


def once_definition(*, description: str, at: datetime, limit: int, arguments: str, workdir: pathlib.Path) -> str:
    """한 번만 도는 작업의 정의(XML) — 그 때(`at` · 이 PC 의 시각)에 한 번 깨고, 그 때를 놓쳤으면 깰 수 있을 때 곧 돈다(틀은 `ONCE_DEFINITION`)."""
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
