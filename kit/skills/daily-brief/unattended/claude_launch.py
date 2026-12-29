"""정한 시각의 보고를 사람 없이 띄운다 — AI 에게 주는 부탁 글과 막는 명령 · 문서함을 막나가 여기서 정해지고, Copilot 이 모델을 거절하면 다음 모델로 다시 띄운다. 띄운 뒤 기다리지 않는다. 허락과 도구는 대화와 같고, 막는
것은 밖으로 보내거나 회사 자료를 바꾸는 명령뿐이다 — 까닭은 `references/DESIGN-unattended.md` 「무엇을 여나」가 든다.

    line, settings, prompt = plan(setting, cli, hand, folder)     # 띄우기와 `--dry-run` 이 같은 것을 쓴다
    launched = launch(setting, hand, folder, at, slot, skipped)   # {at, pid, born, log} 이나 {at, error}"""

from __future__ import annotations

import os
import pathlib
import subprocess
import sys
from datetime import datetime
from typing import Any

import outside
import unattended_const as C
import store_base as st
import brief_const as B
import clock as tm
import state as V
from detach import detached
from app_choice import wanted
from brief_hand import commands, run, shown_head  # noqa: F401 — 앞뒤 둘은 Teams 에이전트가 이 이름으로 싣는다(`scripts/handout.py`)
from brief_schedule import cli_of
from launch_base import Cli, Line, child_env, model_tries, model_word, line_now, step_down, tier_refused
from proc_life import process_born
from secretary_base import skills_root
from store import read_or_empty
from talk_line import unasked

# 회사 메일 손 곁의 형제 손 — (자리 이름, 스킬, 스크립트). 그 스킬 폴더는 「<이름>_skill」 자리다
SIBLINGS = (("directory", C.DIRECTORY_SKILL, C.DIRECTORY_SCRIPT), ("calendar", C.CALENDAR_SKILL, C.CALENDAR_SCRIPT),
            ("identity", C.DIRECTORY_SKILL, C.IDENTITY_SCRIPT), ("approval", C.APPROVAL_SKILL, C.APPROVAL_SCRIPT),
            ("meeting", C.MEETING_SKILL, C.MEETING_SCRIPT), ("ecm", C.ECM_SKILL, C.ECM_SCRIPT), ("drm", C.DRM_SKILL, C.DRM_SCRIPT),
            ("regulation", C.REGULATION_SKILL, C.REGULATION_SCRIPT))
MATERIAL = "material.py"                       # 올라온 보고의 자료를 묶는 손 — 이 폴더에 있다


def places(hand: pathlib.Path | None, folder: pathlib.Path) -> dict[str, pathlib.Path]:
    """사람 없는 실행이 쓰는 자리 — 손 · 형제 손(`SIBLINGS`) · 형제 스킬 mailbox-scan 의 읽는 명령 · 보고 창 · 업무 파일의 쓰는 손 · 스킬 폴더 ·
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


def material_command(home: pathlib.Path) -> str:
    """메일의 첨부를 받아 읽을 글로 푸는 명령의 머리 — 보낸 주소를 가려 보고 받는다."""
    return f'{run(C.HERE / MATERIAL)} --dir "{home.as_posix()}"'


PROMPT = """보고 시각 {at} 이 되어 시계가 띄운 실행이다 — 지켜보며 답할 사람이 없다. 지금의 일일 보고를 지어 창으로 띄워 둔다. 사용자는 오셔서 그 창을 보신다.

아래 차례로, 묻지 않고 끝까지 간다. 사용자 폴더는 {home}(지금 자리)이다.

1. `{ticks}` — 보고 창에서 누르신 것을 거두고, 읽어 둔 것과 켜 두신 일을 댄다
2. {work_lane} 를 읽고 업무 파악을 한다 — 업무 파일을 고치는 것은 아침 보고를 거시며 하신 허락이다
3. {brief_lane} 를 읽고 보고를 짓는다

- 밖으로 보내거나 회사 자료를 바꾸지 않는다(메일 · 채팅 보내기와 써 두기 · 일정 · 회의실 · 결재 · 문서함). 누르신 적이 없다 — 창에 올려 두면 누르신다. 본인 메일로 가는 이메일 보고는 시계가 보낸다
- 사내 세션이 없다(종료 3)고 하면 로그인하지 않고 본 데까지로 끝까지 짓고, 못 본 곳을 「이 보고가 본 데」에 적는다
{more}"""
ECM_OFF = "- 문서함 읽기는 꺼 두셨다 — 문서함 손을 부르지 않는다. 메일에 바로 붙은 첨부는 그대로 읽힌다\n"
MISSED = ("- 보고 없이 지나간 시각과 본인 메일로 못 간 보고다. 「이 보고가 본 데」에 그대로 적는다(어느 시각을 왜 건너뛰었나 · 어느 보고가 왜 메일로 안 갔나):\n{lines}\n")
MOVED = ("- 짓는 앱이 바뀌었다 — 「이 보고가 본 데」의 첫 줄에 그대로 적는다: 「이 보고부터 {now} 짓습니다(지난 보고는 {was} 지었습니다). 되돌리시려면 "
         "「보고는 {was} 해 줘」라고 하시거나 「보고 맞추기」에서 바꾸시면 됩니다.」\n")


REFUSE_S = 20                                    # 단계를 거절하는 Copilot 은 대화를 세우다 끝난다(재 보니 4–5초)
NO_APP = "{app} 명령줄이 이 PC 에 없거나 띄워도 대답하지 않는다"


def plan(setting: dict[str, Any], cli: Cli, folder: pathlib.Path, at: str | None = None,
         skipped: list[str] | None = None, was: str = "") -> tuple[Line, dict[str, Any], str]:
    """띄울 것 — (모델 자리만 빈 명령줄, 권한, 부탁 글). `was` 는 말없이 바뀐 앞의 앱(`moved_from`). `at` 은 띄우는 칸의 시각(없으면 첫 시각), `skipped` 는 그 앞에 건너뛴 시각의 줄. 문서함 읽기가
    꺼져 있으면 문서함 손의 모든 부름을 막는다 — 모델이 꼴을 바꿔 불러도 막힌다."""
    ecm_off = not V.ecm_from(setting)["on"]
    more = [ECM_OFF if ecm_off else "", MOVED.format(now=C.APP_BY[cli.kind], was=C.APP_BY[was]) if was else "",
            MISSED.format(lines="\n".join(f"  {x}" for x in skipped)) if skipped else ""]
    return line_of(cli, folder), settings_of(ecm_off), brief_prompt(folder, at or setting["times"][0], "".join(more))


def line_of(cli: Cli, folder: pathlib.Path) -> Line:
    """띄울 명령줄 — 대화와 같은 허락과 도구다. Copilot 은 막는 줄을 인자로 못 받아 부탁 글의 말만 남는다."""
    if cli.kind == C.CLI_COPILOT:
        return Line([str(cli.path), "--no-ask-user"], unasked(cli.kind))
    return Line([str(cli.path), "-p"], ["--settings", str(folder / C.LAUNCH_SETTINGS_FILE), "--no-session-persistence"])


def settings_of(ecm_off: bool) -> dict[str, Any]:
    """Claude 에 주는 설정 — 답할 사람이 없으니 물을 도구는 미리 열고, 밖을 바꾸는 명령은 두 셸에서 다 막는다. 막는 줄은 앱이 적힌 글자에, 훅(`outside.py`)이
    변수 · 따옴표를 편 글에 댄다. 이어 둔 외부 연결(MCP)은 메일 · 채팅을 보낼 수 있어 막는다."""
    deny = [f"{shell}{d.removeprefix('Bash')}" for shell in C.SHELLS for d in outside.rows(ecm_off)]
    hook = {"type": "command", "command": f'"{pathlib.Path(sys.executable).as_posix()}" -X utf8 -I "{pathlib.Path(outside.__file__).as_posix()}"'}
    return {"permissions": {"allow": list(C.REPORT_TOOLS), "deny": [*deny, "mcp__*"], **mode_of()},
            "hooks": {"PreToolUse": [{"matcher": "|".join(C.SHELLS), "hooks": [hook]}]}}


def mode_of() -> dict[str, str]:
    """사람이 대화를 계획만 세우는 모드로 열게 정해 두셨으면 보고는 보통 모드로 — 계획만 세우면 보고가 안 선다. 다른 모드는 그대로 따른다."""
    said = read_or_empty(pathlib.Path.home() / ".claude" / "settings.json")[0].get("permissions")
    return {"defaultMode": "default"} if isinstance(said, dict) and said.get("defaultMode") == "plan" else {}


def brief_prompt(folder: pathlib.Path, at: str, more: str) -> str:
    """부탁 글 — 무엇을 어떤 차례로 짓나와, 답할 사람이 없는 실행에만 서는 것."""
    return PROMPT.format(at=at, home=folder.as_posix(), ticks=f'{run(C.TICKS_SCRIPT)} --dir "{folder.as_posix()}"', more=more,
                         work_lane=(C.SKILLS_ROOT / C.WORK_SKILL / C.LANE_FILE).as_posix(), brief_lane=(C.SKILL_DIR / C.LANE_FILE).as_posix())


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


def start(cmd: list[str], folder: pathlib.Path, env: dict[str, str]) -> subprocess.Popen:
    """적어 둔 부탁 글을 주어 한 번 떼어 띄운다."""
    with (folder / C.LAUNCH_PROMPT_FILE).open("rb") as given, (folder / C.LAUNCH_LOG_FILE).open("wb") as out:
        return subprocess.Popen(cmd, cwd=str(folder), stdin=given, stdout=out, stderr=subprocess.STDOUT, env=env, close_fds=True, **detached())


def launch(setting: dict[str, Any], folder: pathlib.Path, at: datetime, slot: str | None = None,
           skipped: list[str] | None = None) -> dict[str, Any]:
    """지금 쓰시는 앱의 명령줄을 띄우고 기다리지 않는다(출력은 `LAUNCH_LOG_FILE`). 내는 것 — {at, cli, pid, born(못 물었으면 None), log} 이나
    {at, cli, error}. 고르신 앱을 못 읽은 채 띄웠으면 `app_unread` 가 붙는다."""
    cli, ready = line_now(folder, cli_of(setting))
    told = {"at": tm.utc_stamp(at), "cli": cli.kind, **({"app_unread": True} if wanted(folder).unread else {})}
    if not ready:
        return {**told, "error": NO_APP.format(app=C.APP_NAMES[cli.kind])}
    line, settings, prompt = plan(setting, cli, folder, slot, skipped, moved_from(setting, folder, cli.kind))
    st.write_json(folder / C.LAUNCH_SETTINGS_FILE, settings)
    (folder / C.LAUNCH_PROMPT_FILE).write_text(prompt, encoding="utf-8")
    log = folder / C.LAUNCH_LOG_FILE
    env = child_env(dict(os.environ), cli.kind) | ({} if V.ecm_from(setting)["on"] else {B.ECM_ENV: B.ECM_SHUT})
    try:
        proc, tries = step_down(model_tries(C.FOR_REPORT, cli), lambda model: start(line.with_model(model), folder, env), lambda started: turned_down(started, log))
    except OSError as exc:
        return {**told, "error": f"{type(exc).__name__}: {exc}"}
    born = process_born(proc.pid)
    try:
        st.write_json(folder / C.LAUNCH_FILE, {"started": tm.utc_stamp(at), "pid": proc.pid, "born": born, "cli": cli.kind, "model": model_word(tries[0])})
    except OSError:   # 보고는 이미 돈다 — 여기서 넘어지면 그날 장부에 띄운 것이 안 남아 같은 칸을 다시 띄운다
        pass
    return {**told, "pid": proc.pid, "born": born, "log": str(log)}
