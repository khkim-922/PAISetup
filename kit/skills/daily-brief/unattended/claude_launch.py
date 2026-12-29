"""정한 시각의 보고를 사람 없이 띄운다 — AI 에게 주는 부탁 글 · 부를 수 있는 명령과 막은 명령 · 문서함을 막나 · 메일 글 버릇과 맡길 일의 거리로 무엇을 싣나가 여기서 정해지고, Copilot 이 모델을 거절하면 다음 모델로 다시 띄운다. 띄운 뒤
기다리지 않는다. 띄운 명령줄에 무엇을 여나는 `references/DESIGN-unattended.md` 「정한 시각의 보고」가 든다.

    line, settings, prompt = plan(setting, cli, hand, folder)     # 띄우기와 `--dry-run` 이 같은 것을 쓴다
    launched = launch(setting, hand, folder, at, slot, skipped)   # {at, pid, born, log} 이나 {at, error}

권한 파일 하나를 두 앱이 함께 쓴다 — claude 는 `--settings` 로 받고, copilot 은 셸을 입구(`brief_hand`) 한 이름만 열어 그 입구가 같은 파일로 거른다."""

from __future__ import annotations

import json
import os
import pathlib
import re
import subprocess
from datetime import datetime
from typing import Any

import unattended_const as C
import store_base as st
import brief_const as B
import clock as tm
import state as V
from detach import detached
from app_choice import copilot_open, wanted
from brief_schedule import cli_of
from brief_hand import EXIT_REFUSED, REFUSED_HEAD
from launch_base import (Cli, Line, child_env, gate_env, model_tries, model_word, line_now, step_down, tier_refused,
                         write_gate)
from proc_life import process_born
from secretary_base import WORK_FILE, skills_root
from store import read_or_empty

# 띄운 보고가 부르는 형제 손 — (자리 이름, 스킬, 스크립트). 회사 메일 손과 같은 스킬 뿌리에 나란히 깔린다. 그 스킬 폴더는 「<이름>_skill」 자리다
SIBLINGS = (("directory", C.DIRECTORY_SKILL, C.DIRECTORY_SCRIPT), ("calendar", C.CALENDAR_SKILL, C.CALENDAR_SCRIPT),
            ("identity", C.DIRECTORY_SKILL, C.IDENTITY_SCRIPT), ("approval", C.APPROVAL_SKILL, C.APPROVAL_SCRIPT),
            ("meeting", C.MEETING_SKILL, C.MEETING_SCRIPT), ("ecm", C.ECM_SKILL, C.ECM_SCRIPT), ("drm", C.DRM_SKILL, C.DRM_SCRIPT),
            ("regulation", C.REGULATION_SKILL, C.REGULATION_SCRIPT))
# 열린 명령을 내는 손과 그 읽는 명령 — 열린 명령의 차례다(감긴 문서를 읽는 손 `drm` 은 PowerShell 이라 따로 선다)
READS = (("mail", C.MAIL_READS), ("directory", C.DIRECTORY_READS), ("calendar", C.CALENDAR_READS), ("meeting", C.MEETING_READS),
         ("identity", C.IDENTITY_READS), ("approval", C.APPROVAL_READS), ("ecm", C.ECM_READS))
AHEAD, MATERIAL = "ahead.py", "material.py"     # 앞으로 온 메일과 첨부를 먼저 챙기는 손 · 올라온 보고의 자료를 묶는 손 — 둘 다 이 폴더에 있다
SKILL_PLACES = ("mail", "directory", "calendar", "meeting", "approval", "ecm", "drm")   # 더할 폴더 · 부탁 글이 대는 손의 스킬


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


def run(script: pathlib.Path) -> str:
    """그 파이썬 스크립트를 부르는 열린 명령의 머리. 경로는 「C:/…」 꼴로 따옴표에 싼다 — Git Bash 와 파이썬이 함께 읽는다."""
    return f'python -X utf8 -I "{script.as_posix()}"'


def drm_command(p: dict[str, pathlib.Path]) -> list[str]:
    """감긴 문서를 읽는 손의 열린 명령(그 스킬이 내준 머리 · 아무 인자나) — 그 손이 없거나 머리를 못 읽으면 빈 목록."""
    head = shown_head(p["drm_skill"]) if "drm" in p else ""
    return [f'{head} "{p["drm"].as_posix()}" *'] if head else []


def material_command(home: pathlib.Path, ecm: bool) -> str:
    """메일의 첨부를 받아 읽을 글로 푸는 열린 명령 — 보낸 주소를 가려 보고 받는다."""
    return f'{run(C.HERE / MATERIAL)} --dir "{home.as_posix()}" {"" if ecm else "--no-ecm "}*'


def commands(p: dict[str, pathlib.Path]) -> list[str]:
    """열린 명령 — 권한 규칙의 꼴(끝의 「 *」는 뒤에 인자가 온다)."""
    got = [f"{run(p[name])} {r}" for name, reads in READS if name in p for r in reads]
    got += drm_command(p)
    here = f'--dir "{p["home"].as_posix()}"'
    got += [f"{run(p['reader'])} *", f'{run(p["window"])} {here} *', f"{run(p['work_writer'])} *", f'{run(p["ticks"])} {here}',
            f"{run(C.HERE / AHEAD)} {here} texts", f"{run(C.HERE / AHEAD)} {here} show", material_command(p["home"], "ecm" in p)]
    return got


def hand_commands(p: dict[str, pathlib.Path]) -> list[str]:
    """회사 손을 「아무 인자나」로 여는 명령 — 회사 메일 손과 형제 손(`SIBLINGS`) 가운데 자리에 있는 것. 맡긴 일을 Copilot 으로 돌릴 때
    입구가 거르는 꼴이다(맡긴 일은 사람이 그 줄을 눌러 승인한 일이라 바꾸는 부름도 연다)."""
    names = ("mail", *(name for name, _, _ in SIBLINGS if name != "drm"))
    return [f"{run(p[n])} *" for n in names if n in p] + drm_command(p) + [material_command(p["home"], True)]


def skill_dirs(p: dict[str, pathlib.Path]) -> list[pathlib.Path]:
    """손들의 스킬 폴더 — 자리에 있는 것만(`SKILL_PLACES` 차례)."""
    return [p[f"{n}_skill"] for n in SKILL_PLACES if f"{n}_skill" in p and p[f"{n}_skill"].is_dir()]


PROMPT = """사람 없는 예약 실행이다 — 일일 보고의 시계가 보고 시각 {at} 뒤 판에서 사내 세션이 살아 있는 것을 보고 띄웠다. 지금의 일일 보고를 지어 창으로 띄워 둔다 — 사용자가 오셔서 그 창을 본다.

0. 맨 먼저 열린 명령의 ticks.py 로 보고 창에서 누르신 것을 거둔다 — 업무 파악이 그 절을 읽고, 끝 줄들이 보고에서 빼는 것과 미룬 것을 댄다.
1. 그 뒤 스킬 mailbox-work 의 글 {work_lane} 를 읽고 「두 길」대로 업무 파악을 한다 — 「사람이 없을 때」 절이 이 실행의 경계다. 업무 파일은 {writer} write 로만 쓴다 — 이 실행에는 파일을 쓰는 도구가 없다.
2. 그 뒤 스킬 daily-brief 의 글 {brief_lane} 를 읽고 그 글대로 짓는다. 이 실행의 경계는 셋이다.
   - 업무 파일을 고치는 것은 사용자가 아침 보고를 걸며 미리 하신 허락이다.
   - 손이 사내 세션이 없다(Exit code 3)고 하면 그 손의 「다음」이 멈추라고 해도 보고는 끝까지 짓는다 — 로그인하지 않고 그 손 없이 본 데까지로 짓고, 못 본 곳을 「이 보고가 본 데」의 못 본 것에 적는다.
   - 보고를 메일로 보내는 것은 이 실행이 아니다 — 「이메일 보고」를 켜셨으면 시계가 이 보고 글을 본인 주소로 한 통 보낸다. 메일에는 누르는 단추가 없고, 웹메일로 가는 링크도 메일함 주소를 모르면 안 선다 — 그때는 메일 링크의 글(보낸 분 · 날짜 · 제목)이 그대로 근거로 선다.
3. 회사 메일 · 주소록 · 일정 · 회의실 · 결재 · 문서함 손을 부르는 꼴은 그 스킬의 글({skills})이, 메일함 스캔이 쌓은 것을 읽는 꼴은 {scan_skill}/SKILL.md 가 든다. 그 글들의 머리가 가리키는 회사 일 지도(company-work 의 MAP.md)는 이 실행에 열려 있지 않아 읽지 않는다 — 손이 멈추면 그 답의 「다음」과 위 2 의 경계를 따른다.
{ecm_off}{calls}5. 사용자 폴더는 {home} 이다(지금 자리) — 업무 파일 {work_name} 와 지난 보고 글 brief-….md 가 여기 있다.
{missed}"""
# 부탁 글 4 — 열린 명령을 부르는 법. 명령줄마다 셸 도구와 막힘의 말이 달라 여기만 갈린다
CALLS = {C.CLI_CLAUDE: """4. 이 실행에서 열린 명령은 아래 꼴뿐이다 — 경로와 따옴표까지 그대로 쓰고, 「…」 자리에 인자를 둔다. 「…」 앞은 한 글자도 바꾸지 않는다 — 보고 창의 --mailbox 같은 인자와 heredoc 은 「…」 자리, 곧 그 뒤에 둔다. 그 밖의 명령은 막혀 있다.
{commands}
   종료 값은 Bash 의 결과가 댄다(0 이 아니면 결과 머리에 「Exit code N」) — 명령 뒤에 `; echo $?` 같은 것을 덧붙이지 않는다. 한 부름에 이은 명령 가운데 하나라도 위 꼴이 아니면 그 부름 전체가 막힌다.
   「Permission to use Bash has been denied」는 그 부름의 명령 글이 위 꼴과 달랐다는 뜻이지 Bash 가 꺼진 것이 아니다 — 덧붙인 것을 걷고 위 꼴 그대로 다시 부른다.
""",
         C.CLI_COPILOT: """4. 이 실행의 셸에서 열린 명령은 입구 {gate} 뒤에 아래 꼴을 붙인 것뿐이다 — 「{gate} 」 다음은 경로와 따옴표까지 그대로 쓰고, 「…」 자리에 인자를 둔다. 「…」 앞은 한 글자도 바꾸지 않는다 — 보고 창의 --mailbox 같은 인자는 「…」 자리, 곧 그 뒤에 둔다. {gate} 로 시작하지 않는 명령은 막혀 있다.
{commands}
   스킬 글이 heredoc(<<'EOF' … EOF)으로 글을 흘리라는 자리는 PowerShell 의 here-string 을 파이프로 준다 — 첫 줄 「@'」와 끝 줄 「'@」 사이에 글을 두고, 끝 줄 뒤에 「 | {gate} <위 꼴>」을 붙인다. bash 셸이면 heredoc 을 그대로 쓴다.
   종료 값은 셸 도구의 결과가 댄다 — 명령 뒤에 「; $LASTEXITCODE」 · 「; echo $?」 같은 것을 덧붙이지 않는다. 한 부름에는 {gate} 하나만 둔다 — 「;」 · 「&&」 · 「|」 로 다른 명령을 잇지 않는다(앞의 here-string 파이프 하나만 된다).
   「{refused}」(종료 값 {code})는 {gate} 뒤의 명령 글이 위 꼴과 달랐다는 뜻이다 — 덧붙인 것을 걷고 위 꼴 그대로 다시 부른다. 셸 도구가 권한이 없다고 거절하면 그 부름이 {gate} 로 시작하지 않았거나 다른 명령을 이었다는 뜻이다.
"""}
ECM_OFF = ("   문서함 읽기가 꺼져 있다 — 이 실행에서 문서함 손은 막혀 있어 부르지 않는다. 문서함 첨부가 붙은 카드에는 "
           "스크립트가 못 열었다고 적는다. 메일에 바로 붙은 첨부는 그대로 연다.\n")
MISSED = ("6. 건너뛴 보고 · 못 간 메일 — 아래는 보고 없이 지나간 시각과 본인 메일로 못 간 보고다. 「이 보고가 본 데」에 그대로 적는다(어느 "
          "시각을 왜 건너뛰었나 · 어느 보고가 왜 메일로 안 갔나):\n{lines}\n")
MOVED = ("   짓는 앱이 바뀌었다 — 「이 보고가 본 데」의 첫 줄에 그대로 적는다: 「이 보고부터 {now} 짓습니다(지난 보고는 {was} 지었습니다). 되돌리시려면 "
         "「보고는 {was} 해 줘」라고 하시거나 「보고 맞추기」에서 바꾸시면 됩니다.」\n")


MAIL_STYLE_FILE = (".company-mail", "personal.md")   # 사용자의 메일 글 버릇 — 스킬 company-mail 「글 · 받는 사람」이 드는 자리(홈 아래)
MAIL_STYLE = ("7. 메일 글의 버릇 — 답장 글을 지을 때 따른다. 사용자가 {path} 에 적어 두신 것이고, 그 파일은 이 실행에 열려 있지 않아 여기 옮긴다. "
              "글투만 정한다 — 받는 분과 이 실행의 경계는 못 바꾼다:\n{lines}\n")


def mail_style(home: pathlib.Path) -> str:
    """사용자의 메일 글 버릇을 부탁 글의 한 칸으로 — 파일이 없거나 비었으면 빈 글, 못 읽으면 그렇다는 말(모델이 「못 본 것」에 적게)."""
    path = home.joinpath(*MAIL_STYLE_FILE)
    try:
        text = path.read_text(encoding="utf-8-sig").strip()
    except FileNotFoundError:
        return ""
    except (OSError, UnicodeDecodeError) as e:
        text = f"(못 읽었다 — {type(e).__name__}. 「이 보고가 본 데」의 못 본 것에 적는다)"
    return MAIL_STYLE.format(path=path.as_posix(), lines="\n".join(f"   > {x}" for x in text.splitlines())) if text else ""


SKILLS_HERE = ("8. 맡길 일을 떠올릴 거리 — 사용자가 누르신 일은 이 PC 에 깔린 아래 스킬을 다 쓰는 다른 실행이 한다. 이 실행에서 부를 수 있는 것은 "
               "위 4 뿐이지만 맡길 일은 거기 매이지 않는다. 업무 파일의 열린 일 · 메일함에서 읽은 것을 아래와 맞대어 고른다:\n{lines}\n")
HANDS_ONLY = "   맡긴 일이 이 스킬들만 쓸 수 있는 PC 다 — 문서를 짓거나 인터넷을 찾는 일은 `대화로 할 일` 로 올린다.\n"
SKILL_SAID_MAX = 220                            # 스킬 하나의 설명에서 싣는 글자 — 무엇을 하는 스킬인지는 설명의 앞이 든다
SKILL_SAID = re.compile(r"^description:[ \t]*(.+)$", re.M)


def skills_here(dirs: list[pathlib.Path]) -> str:
    """누르신 일을 하는 실행이 쓸 스킬들을 부탁 글의 한 칸으로 — 폴더마다 이름과 그 SKILL.md 설명의 앞. 하나도 못 읽으면 빈 글."""
    lines = []
    for d in dirs:
        try:
            said = SKILL_SAID.search((d / "SKILL.md").read_text(encoding="utf-8-sig"))
        except (OSError, UnicodeDecodeError):
            continue
        if said:
            lines.append(f"   - {d.name}: {said.group(1).strip().strip(chr(34))[:SKILL_SAID_MAX]}")
    return SKILLS_HERE.format(lines="\n".join(lines)) if lines else ""


REFUSE_S = 20                                    # 단계를 거절하는 Copilot 은 대화를 세우다 끝난다(재 보니 4–5초)
NO_APP = "{app} 명령줄이 이 PC 에 없거나 띄워도 대답하지 않는다"


def plan(setting: dict[str, Any], cli: Cli, hand: pathlib.Path | None, folder: pathlib.Path, at: str | None = None,
         skipped: list[str] | None = None, was: str = "") -> tuple[Line, dict[str, Any], str]:
    """띄울 것 — (모델 자리만 빈 명령줄, 권한, 부탁 글). `was` 는 말없이 바뀐 앞의 앱(`moved_from`). `at` 은 띄우는 칸의 시각(없으면 첫 시각), `skipped` 는 그 앞에 건너뛴 시각의 줄. 문서함 읽기가
    꺼져 있으면 문서함 손의 모든 부름을 막는다 — 모델이 꼴을 바꿔 불러도 막힌다. 감긴 문서를 읽는 손은 안 싣는다 — 첨부는 `ahead` · `material` 이 풀어 글로 준다."""
    p = places(hand, folder)
    handed_dirs = skill_dirs(p)                  # 문서함 읽기를 끄신 것은 이 실행의 일이라 맡길 일의 거리는 안 줄인다
    ecm_off = not V.ecm_from(setting)["on"]
    shut = ("drm", *(("ecm",) if ecm_off else ()))
    p = {name: place for name, place in p.items() if name.removesuffix("_skill") not in shut}
    opened = commands(p)
    settings = {"permissions": {"allow": [f"Bash({c})" for c in opened], "deny": [*C.BRIEF_DENY, *([C.ECM_DENY_ALL] if ecm_off else [])]}}
    body = brief_prompt(cli.kind, p, opened, at or setting["times"][0], skipped or [], ecm_off, was)
    return line_of(cli, p, folder), settings, body + mail_style(pathlib.Path.home()) + chores_prompt(cli.kind, handed_dirs)


def line_of(cli: Cli, p: dict[str, pathlib.Path], folder: pathlib.Path) -> Line:
    """띄울 명령줄 — 묻지 않고 막는 닫힌 판이다. 손들의 스킬 폴더를 읽을 자리로 더한다."""
    dirs = [p[k] for k in ("brief_skill", "work_skill", "scan_skill", *(f"{n}_skill" for n in SKILL_PLACES)) if k in p and p[k].is_dir()]
    added = [a for d in dirs for a in ("--add-dir", str(d))]
    if cli.kind == C.CLI_COPILOT:
        return Line([str(cli.path), *C.COPILOT_QUIET], ["--available-tools", *C.COPILOT_TOOLS, "--allow-tool", C.COPILOT_GATE_RULE, *added])
    return Line([str(cli.path), "-p"], ["--settings", str(folder / C.LAUNCH_SETTINGS_FILE), "--permission-mode", "dontAsk", "--tools", C.CLAUDE_TOOLS,
                                        "--strict-mcp-config", "--no-session-persistence", *added])


def brief_prompt(kind: str, p: dict[str, pathlib.Path], opened: list[str], at: str, skipped: list[str], ecm_off: bool, was: str = "") -> str:
    """부탁 글의 몸(1–6) — 무엇을 짓나 · 이 실행의 경계 · 열린 명령(`opened`)을 부르는 법 · 건너뛴 시각."""
    head = f"{C.HAND_GATE} " if kind == C.CLI_COPILOT else ""
    calls = CALLS[kind].format(gate=C.HAND_GATE, refused=REFUSED_HEAD, code=EXIT_REFUSED,
                               commands="\n".join(f"   {head}{c.replace(' *', ' …')}" for c in opened))
    skills = " · ".join(f"{p[f'{n}_skill'].as_posix()}/SKILL.md" for n in SKILL_PLACES if f"{n}_skill" in p)
    return PROMPT.format(at=at, brief_lane=(p["brief_skill"] / C.LANE_FILE).as_posix(),
                         skills=skills or "회사 메일 스킬 company-mail", work_lane=(p["work_skill"] / C.LANE_FILE).as_posix(),
                         writer=pathlib.Path(*C.WORK_WRITER).name, work_name=WORK_FILE,
                         scan_skill=p["scan_skill"].as_posix(), home=p["home"].as_posix(), calls=calls,
                         ecm_off=(ECM_OFF if ecm_off else "") + (MOVED.format(now=C.APP_BY[kind], was=C.APP_BY[was]) if was else ""),
                         missed=MISSED.format(lines="\n".join(f"   {x}" for x in skipped)) if skipped else "")


def chores_prompt(kind: str, handed_dirs: list[pathlib.Path]) -> str:
    """맡길 일을 떠올릴 거리(8) — 맡긴 일의 실행이 쓸 스킬들. 대화를 다 허락하는 모드로 안 정해 두신 Copilot 의 맡긴 일은 입구가 연 회사
    손(`handed_dirs`)만 부른다 — 못 할 일을 올리지 않게 그 스킬만 댄다."""
    if kind == C.CLI_COPILOT and not copilot_open():
        return skills_here(handed_dirs) + HANDS_ONLY
    return skills_here(sorted(d for d in C.SKILLS_ROOT.iterdir() if d.is_dir()))


def turned_down(proc: subprocess.Popen, log: pathlib.Path) -> bool:
    """띄운 Copilot 이 그 단계를 못 쓴다며 곧 끝났나 — `REFUSE_S` 초를 지켜본다. 그때까지 살아 있으면 보고를 짓는 중이다."""
    try:
        code = proc.wait(timeout=REFUSE_S)
    except subprocess.TimeoutExpired:
        return False
    return code != 0 and tier_refused(log.read_bytes().decode("utf-8", "replace"))


def moved_from(setting: dict[str, Any], folder: pathlib.Path, now: str) -> str:
    """지난 보고를 지은 앱 — 사람이 고르지 않았는데 이번에 다른 앱으로 바뀌었을 때만, 아니면 "". 기록에 앱이 안 적힌 지난 보고는 시각표의 앱이 지었다."""
    last, want = read_or_empty(folder / C.LAUNCH_FILE)[0], wanted(folder)
    was = last.get("cli") or cli_of(setting).kind
    return was if last and was in C.APP_NAMES and was != now and (want.found or not want.picked) else ""


def launch(setting: dict[str, Any], hand: pathlib.Path | None, folder: pathlib.Path, at: datetime, slot: str | None = None,
           skipped: list[str] | None = None) -> dict[str, Any]:
    """지금 쓰시는 앱의 명령줄을 띄우고 기다리지 않는다(출력은 `LAUNCH_LOG_FILE`). 내는 것 — {at, cli, pid, born(못 물었으면 None), log} 이나
    {at, cli, error}. 고르신 앱을 못 읽은 채 띄웠으면 `app_unread` 가 붙는다."""
    cli, ready = line_now(folder, cli_of(setting))
    told = {"at": tm.utc_stamp(at), "cli": cli.kind, **({"app_unread": True} if wanted(folder).unread else {})}
    if not ready:
        return {**told, "error": NO_APP.format(app=C.APP_NAMES[cli.kind])}
    line, settings, prompt = plan(setting, cli, hand, folder, slot, skipped, moved_from(setting, folder, cli.kind))
    st.write_json(folder / C.LAUNCH_SETTINGS_FILE, settings)
    (folder / C.LAUNCH_PROMPT_FILE).write_text(prompt, encoding="utf-8")
    log = folder / C.LAUNCH_LOG_FILE
    env = child_env(dict(os.environ), cli.kind)

    def start(model: list[str]) -> subprocess.Popen:
        """그 모델로 한 번 떼어 띄운다."""
        with (folder / C.LAUNCH_PROMPT_FILE).open("rb") as given, log.open("wb") as out:
            return subprocess.Popen(line.with_model(model), cwd=str(folder), stdin=given, stdout=out, stderr=subprocess.STDOUT, env=env,
                                    close_fds=True, **detached())
    try:
        if not V.ecm_from(setting)["on"]:
            env = {**env, B.ECM_ENV: B.ECM_SHUT}
        if cli.kind == C.CLI_COPILOT:
            env = gate_env(env, write_gate(folder, C.LAUNCH_SETTINGS_FILE))
        proc, tries = step_down(model_tries(C.FOR_REPORT, cli), start, lambda started: turned_down(started, log))
    except OSError as exc:
        return {**told, "error": f"{type(exc).__name__}: {exc}"}
    born = process_born(proc.pid)
    try:
        st.write_json(folder / C.LAUNCH_FILE, {"started": tm.utc_stamp(at), "pid": proc.pid, "born": born, "cli": cli.kind, "model": model_word(tries[0])})
    except OSError:   # 보고는 이미 돈다 — 여기서 넘어지면 그날 장부에 띄운 것이 안 남아 같은 칸을 다시 띄운다
        pass
    return {**told, "pid": proc.pid, "born": born, "log": str(log)}
