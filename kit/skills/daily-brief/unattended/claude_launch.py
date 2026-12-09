"""보고 띄우기 — 사람 없는 보고에 띄울 claude 의 명령 · 열린 명령(권한) · 부탁 글을 짓고, 환경을 손질해 떼어 띄운 뒤 기다리지 않는다.
claude 찾기 · 환경 손질 · 떼어 띄우는 인자는 claude 띄우기 바탕(`launch_base`)이 든다.

    cmd, settings, prompt = plan(setting, hand, folder)      # 띄울 명령 · 권한 · 부탁 글(띄우기와 `--dry-run` 이 같은 것을 쓴다)
    launched = launch(setting, hand, folder, at, slot, skipped)   # {at, pid, born, log} 이나 {at, error}

띄운 claude 에 무엇을 여나는 `references/DESIGN.md` 「정한 시각의 보고」가 든다.
"""

from __future__ import annotations

import json
import os
import pathlib
import subprocess
from datetime import datetime
from typing import Any

import unattended_const as C
import unattended_store as st
import clock as tm
import state as V
from detach import detached
from launch_base import child_env, process_born
from secretary_base import WORK_FILE, skills_root

# 띄운 보고가 부르는 형제 손 — (자리 이름, 스킬, 스크립트). 회사 메일 손과 같은 스킬 뿌리에 나란히 깔린다. 그 스킬 폴더는 「<이름>_skill」 자리다
SIBLINGS = (("directory", C.DIRECTORY_SKILL, C.DIRECTORY_SCRIPT), ("calendar", C.CALENDAR_SKILL, C.CALENDAR_SCRIPT),
            ("identity", C.DIRECTORY_SKILL, C.IDENTITY_SCRIPT), ("approval", C.APPROVAL_SKILL, C.APPROVAL_SCRIPT),
            ("meeting", C.MEETING_SKILL, C.MEETING_SCRIPT), ("ecm", C.ECM_SKILL, C.ECM_SCRIPT), ("drm", C.DRM_SKILL, C.DRM_SCRIPT),
            ("regulation", C.REGULATION_SKILL, C.REGULATION_SCRIPT))
# 열린 명령을 내는 손과 그 읽는 명령 — 열린 명령의 차례다(감긴 문서를 읽는 손 `drm` 은 PowerShell 이라 따로 선다)
READS = (("mail", C.MAIL_READS), ("directory", C.DIRECTORY_READS), ("calendar", C.CALENDAR_READS), ("meeting", C.MEETING_READS),
         ("identity", C.IDENTITY_READS), ("approval", C.APPROVAL_READS), ("ecm", C.ECM_READS), ("regulation", C.REGULATION_READS))
SKILL_PLACES = ("mail", "directory", "calendar", "meeting", "approval", "ecm", "drm", "regulation")   # 더할 폴더 · 부탁 글이 대는 손의 스킬


def places(hand: pathlib.Path | None, folder: pathlib.Path) -> dict[str, pathlib.Path]:
    """띄운 보고가 쓰는 자리 — 손 · 형제 손(`SIBLINGS`) · 형제 스킬 mailbox-scan 의 읽는 명령 · 보고 창 · 업무 파일의 쓰는 손 · 스킬 폴더 ·
    사용자 폴더(`folder`). 없는 형제 손은 뺀다."""
    scan_skill = C.SKILLS_ROOT / C.SCAN_SKILL
    got = {"home": folder, "reader": scan_skill / pathlib.Path(*C.SCAN_READER), "scan_skill": scan_skill,
           "brief_skill": C.SKILL_DIR, "work_skill": C.SKILLS_ROOT / C.WORK_SKILL,
           "window": C.WINDOW_SCRIPT, "ticks": C.TICKS_SCRIPT,
           "work_writer": C.SKILLS_ROOT / C.WORK_SKILL / pathlib.Path(*C.WORK_WRITER)}
    if hand is not None:
        got["mail"], got["mail_skill"] = hand, hand.parents[1]
        for name, skill, script in SIBLINGS:
            found = skills_root(hand) / skill / pathlib.Path(*script)
            if found.is_file():
                got[name], got[f"{name}_skill"] = found, found.parents[1]
    return got


def shown_head(skill: pathlib.Path) -> str:
    """감긴 문서를 읽는 스킬이 내준 부르는 머리(`DRM_VALUES` 의 `call`) — 모델이 그 스킬 글대로 칠 꼴이라 열린 명령도 그 꼴이다. 못 읽으면 빈 글자(그 명령을 안 연다)."""
    try:
        head = json.loads((skill / pathlib.Path(*C.DRM_VALUES)).read_text(encoding="utf-8-sig")).get("call")
    except (OSError, ValueError, AttributeError):
        return ""
    return " ".join(head) if isinstance(head, list) and all(isinstance(w, str) for w in head) else ""


def commands(p: dict[str, pathlib.Path]) -> list[str]:
    """열린 명령 — 권한 규칙의 꼴(끝의 「 *」는 뒤에 인자가 온다). 경로는 「C:/…」 꼴로 따옴표에 싼다 — Git Bash 와 파이썬이 함께 읽는다."""
    def run(script: pathlib.Path) -> str:
        """그 스크립트를 부르는 열린 명령의 머리."""
        return f'python -X utf8 -I "{script.as_posix()}"'
    got = [f"{run(p[name])} {r}" for name, reads in READS if name in p for r in reads]
    head = shown_head(p["drm_skill"]) if "drm" in p else ""
    got += [f'{head} "{p["drm"].as_posix()}" *'] if head else []
    got += [f"{run(p['reader'])} *", f'{run(p["window"])} --dir "{p["home"].as_posix()}" *', f"{run(p['work_writer'])} *",
            f'{run(p["ticks"])} --dir "{p["home"].as_posix()}"']
    return got


PROMPT = """사람 없는 예약 실행이다 — 일일 보고의 시계가 보고 시각 {at} 뒤 판에서 사내 세션이 살아 있는 것을 보고 띄웠다. 지금의 일일 보고를 지어 창으로 띄워 둔다 — 사용자가 오셔서 그 창을 본다.

0. 맨 먼저 열린 명령의 ticks.py 로 보고 창에서 누르신 것을 거둔다 — 업무 파악이 그 절을 읽고, 끝 줄들이 보고에서 빼는 것과 미룬 것을 댄다.
1. 그 뒤 스킬 mailbox-work 의 글 {work_lane} 를 읽고 「두 길」대로 업무 파악을 한다 — 「사람이 없을 때」 절이 이 실행의 경계다. 업무 파일은 {writer} write 로만 쓴다 — 이 실행에는 파일을 쓰는 도구가 없다.
2. 그 뒤 스킬 daily-brief 의 글 {brief_lane} 를 읽고 그 글대로 짓는다. 이 실행의 경계는 셋이다.
   - 업무 파일을 고치는 것은 사용자가 아침 보고를 걸며 미리 하신 허락이다.
   - 손이 사내 세션이 없다(Exit code 3)고 하면 그 손의 「다음」이 멈추라고 해도 보고는 끝까지 짓는다 — 로그인하지 않고 그 손 없이 본 데까지로 짓고, 못 본 곳을 「이 보고가 본 데」의 못 본 것에 적는다.
   - 보고를 메일로 보내는 것은 이 실행이 아니다 — 「이메일 보고」를 켜셨으면 시계가 이 보고 글을 본인 주소로 한 통 보낸다. 메일에는 링크와 단추가 없어 메일 링크의 글(보낸 분 · 날짜 · 제목)이 그대로 근거로 선다.
3. 회사 메일 · 주소록 · 일정 · 회의실 · 결재 · 문서함 · 사규 손과 감긴 문서를 읽는 손을 부르는 꼴은 그 스킬의 글({skills})이, 메일함 스캔이 쌓은 것을 읽는 꼴은 {scan_skill}/SKILL.md 가 든다. 그 글들의 머리가 가리키는 회사 일 지도(company-work 의 MAP.md)는 이 실행에 열려 있지 않아 읽지 않는다 — 손이 멈추면 그 답의 「다음」과 위 2 의 경계를 따른다.
{ecm_off}4. 이 실행에서 열린 명령은 아래 꼴뿐이다 — 경로와 따옴표까지 그대로 쓰고, 「…」 자리에 인자를 둔다. 「…」 앞은 한 글자도 바꾸지 않는다 — 보고 창의 --mailbox 같은 인자와 heredoc 은 「…」 자리, 곧 그 뒤에 둔다. 그 밖의 명령은 막혀 있다.
{commands}
   종료 값은 Bash 의 결과가 댄다(0 이 아니면 결과 머리에 「Exit code N」) — 명령 뒤에 `; echo $?` 같은 것을 덧붙이지 않는다. 한 부름에 이은 명령 가운데 하나라도 위 꼴이 아니면 그 부름 전체가 막힌다.
   「Permission to use Bash has been denied」는 그 부름의 명령 글이 위 꼴과 달랐다는 뜻이지 Bash 가 꺼진 것이 아니다 — 덧붙인 것을 걷고 위 꼴 그대로 다시 부른다.
5. 사용자 폴더는 {home} 이다(지금 자리) — 업무 파일 {work_name} 와 지난 보고 글 brief-….md 가 여기 있다.
{missed}"""
ECM_OFF = ("   문서함 읽기가 꺼져 있다 — 이 실행에서 문서함 손은 막혀 있어 부르지 않는다. 문서함 첨부는 그 카드에 「첨부는 대화에서 여실 것 — "
           "문서함 읽기가 꺼져 있습니다」로 달고 「이 보고가 본 데」의 못 본 것에 센다. 메일에 바로 붙은 첨부는 그대로 연다.\n")
MISSED = ("6. 건너뛴 보고 · 못 간 메일 — 아래는 보고 없이 지나간 시각과 본인 메일로 못 간 보고다. 「이 보고가 본 데」에 그대로 적는다(어느 "
          "시각을 왜 건너뛰었나 · 어느 보고가 왜 메일로 안 갔나):\n{lines}\n")


def plan(setting: dict[str, Any], hand: pathlib.Path | None, folder: pathlib.Path, at: str | None = None,
         skipped: list[str] | None = None) -> tuple[list[str], dict[str, Any], str]:
    """(띄울 명령, `--settings` 로 줄 권한, 표준 입력으로 줄 부탁 글). `at` 은 띄우는 칸의 시각(없으면 첫 시각), `skipped` 는 그 앞에 건너뛴 시각.
    문서함 읽기가 꺼져 있으면(`state.ecm_from` — 기본은 끔) 문서함 손을 자리에서 빼고 그 손의 모든 부름을 막는다 — 열린 명령 · 더한 폴더 · 부탁
    글의 스킬 목록에 안 서고, 모델이 꼴을 바꿔 불러도 막히며, 부탁 글이 꺼져 있다고 알린다. 스위치는 이 실행(아침에 저절로 띄우는 보고)에만
    걸린다 — 대화로 부른 보고는 사람이 앞에 있어 늘 연다."""
    p = places(hand, folder)
    ecm_off = not V.ecm_from(setting)["on"]
    if ecm_off:
        p.pop("ecm", None), p.pop("ecm_skill", None)
    opened = commands(p)
    settings = {"permissions": {"allow": [f"Bash({c})" for c in opened], "deny": [*C.BRIEF_DENY, *([C.ECM_DENY_ALL] if ecm_off else [])]}}
    dirs = [p[k] for k in ("brief_skill", "work_skill", "scan_skill", *(f"{n}_skill" for n in SKILL_PLACES)) if k in p and p[k].is_dir()]
    cmd = [str(setting["claude"]), "-p", "--settings", str(folder / C.LAUNCH_SETTINGS_FILE), "--permission-mode", "dontAsk",
           "--tools", C.CLAUDE_TOOLS, "--strict-mcp-config", "--no-session-persistence",
           *[a for d in dirs for a in ("--add-dir", str(d))]]
    skills = " · ".join(f"{p[f'{n}_skill'].as_posix()}/SKILL.md" for n in SKILL_PLACES if f"{n}_skill" in p)
    prompt = PROMPT.format(at=at or setting["times"][0], brief_lane=(p["brief_skill"] / C.LANE_FILE).as_posix(),
                           skills=skills or "회사 메일 스킬 company-mail", work_lane=(p["work_skill"] / C.LANE_FILE).as_posix(),
                           writer=pathlib.Path(*C.WORK_WRITER).name, work_name=WORK_FILE,
                           scan_skill=p["scan_skill"].as_posix(), home=p["home"].as_posix(),
                           commands="\n".join(f"   {c.replace(' *', ' …')}" for c in opened),
                           ecm_off=ECM_OFF if ecm_off else "",
                           missed=MISSED.format(lines="\n".join(f"   {x}" for x in skipped)) if skipped else "")
    return cmd, settings, prompt


def launch(setting: dict[str, Any], hand: pathlib.Path | None, folder: pathlib.Path, at: datetime, slot: str | None = None,
           skipped: list[str] | None = None) -> dict[str, Any]:
    """권한 · 부탁 글을 사용자 폴더에 지어 claude 를 띄우고 기다리지 않는다(출력은 `LAUNCH_LOG_FILE`). 내는 것 — {at, pid, born(뜬 때 · 못 물었으면 None), log} 이나 {at, error}."""
    cmd, settings, prompt = plan(setting, hand, folder, slot, skipped)
    st.write_json(folder / C.LAUNCH_SETTINGS_FILE, settings)
    (folder / C.LAUNCH_PROMPT_FILE).write_text(prompt, encoding="utf-8")
    log = folder / C.LAUNCH_LOG_FILE
    env = child_env(dict(os.environ))
    try:
        with (folder / C.LAUNCH_PROMPT_FILE).open("rb") as given, log.open("wb") as out:
            proc = subprocess.Popen(cmd, cwd=str(folder), stdin=given, stdout=out, stderr=subprocess.STDOUT, env=env, close_fds=True,
                                    **detached())
    except OSError as exc:
        return {"at": tm.utc_stamp(at), "error": f"{type(exc).__name__}: {exc}"}
    born = process_born(proc.pid)
    st.write_json(folder / C.LAUNCH_FILE, {"started": tm.utc_stamp(at), "pid": proc.pid, "born": born})
    return {"at": tm.utc_stamp(at), "pid": proc.pid, "born": born, "log": str(log)}
