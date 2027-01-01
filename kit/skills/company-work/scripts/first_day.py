"""처음 셋팅에서 무엇이 섰고 무엇이 남았나를 내고, 그 대화를 사람이 쓰는 앱(VS Code · Copilot 앱)에 열어 첫 말을 채운다. 사용자 폴더 · 메일함은 바꾸지 않는다.

    python -X utf8 -I first_day.py [--json]
    python -X utf8 -I first_day.py --open claude|codex|copilot --say <첫 말>

차례는 스킬 뿌리의 `first-day.md` 가 든다. 상태는 형제 스킬의 명령에 묻는다 — daily-brief 의 `clock.py status --json`(`hung` · `declined`)과
`window.py --latest`, company-teams-agent 의 `teams_ai.py status`(`name` · `left`), mailbox-work 의 `work.py where --json`.

내는 것 — `--json` 이면 한 줄 {"brief": …, "made": …, "agent": …, "report": …, "reported": …, "fresh": …}. `fresh` 는 둘 다 써 보신 적도 마다하신 적도 없나이고, 설치기(PAISetup
`install/lib/first-setup.ps1`)가 이것 하나로 끝난 화면에 단추를 세운다. 하나라도 못 물었으면 거짓이다 — 쓰시는 분께 처음이냐고 여쭙지 않게.
종료 값은 언제나 0 이다 — 못 물은 칸은 그 칸이 말한다.

`--open` 은 설치기(`install/ask-ai/ask-ai.ps1`)가 부른다. 첫 말은 채우기만 하고 보내지 않는다. 여는 몸은 일일 보고의 부탁 단추(daily-brief `asks.py`)와 같다.
내는 것 — 사람에게 할 말 한 줄 · 종료 값 0 열었다 · 1 못 열었다(그 줄이 까닭이다).
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))   # ``-I`` 로 돌면 제 폴더가 찾는 자리에 없다
import now  # noqa: E402 — 형제에게 묻는 손과 보고 · 폴더의 상태

AGENT_HAND = now.SKILLS / "company-teams-agent" / "scripts" / "teams_ai.py"
HUNG_KEY, DECLINED_KEY = "hung", "declined"         # clock.py status --json
BRIEF_SCRIPTS = now.BRIEF_HAND.parent
CODEX = "codex"                                     # Codex 의 VS Code 확장은 주소에 실은 말을 안 읽고 제 창만 연다 — 첫 말은 사람이 적는다
CODEX_EXTENSION = "openai.chatgpt"
CODEX_LINK = f"vscode://{CODEX_EXTENSION}/"
NAME_KEY, LEFT_KEY = "name", "left"                 # teams_ai.py status — left 는 등록이 덜 됐을 때만 선다
EXIT_NOT_OPENED = 1
REPORT_FILE = "automation-list.md"                  # 사용자 폴더의 리포트 원문 — 짓고 보낸 때는 그 글의 끝 줄이 든다(`automation-list.md` 안내의 「보낸다」)

ON, OFF, HALF, DECLINED, UNASKED = "on", "off", "half", "declined", "unasked"
BRIEF_LINES = {ON: "켜 두셨다", OFF: "안 켰다", DECLINED: "마다하셨다 — 다시 말씀하실 때만 여쭙는다", UNASKED: "못 물었다"}
AGENT_LINES = {ON: "켜신 적이 있다(지금 도는가는 `teams_ai.py status`)", OFF: "안 켰다", HALF: "이름은 정하셨는데 등록이 덜 됐다", UNASKED: "못 물었다"}


def brief_state(folder: pathlib.Path | None) -> str:
    """일일 보고를 걸어 두셨나."""
    if folder is None:
        return UNASKED
    code, out, _ = now.ask(now.CLOCK_HAND, "status", now.JSON_FLAG, "--dir", str(folder))
    got = now.last_json(out)
    if code != now.EXIT_OK or not isinstance(got, dict) or HUNG_KEY not in got:
        return UNASKED
    return ON if got[HUNG_KEY] else DECLINED if got.get(DECLINED_KEY) else OFF


def agent_state() -> str:
    """나의 Teams 에이전트를 켜셨나."""
    code, out, _ = now.ask(AGENT_HAND, "status")
    got = now.last_json(out)
    if code != now.EXIT_OK or not isinstance(got, dict) or NAME_KEY not in got:
        return UNASKED
    return OFF if not got[NAME_KEY] else HALF if got.get(LEFT_KEY) else ON


def state() -> dict:
    """처음 셋팅의 지금 — `made` 는 가장 늦은 보고의 자리(없으면 빈 글, 못 물었으면 None), `report` 는 리포트 원문의 자리와 그 글이 이미 있나."""
    home = now.folder_state()
    brief = now.latest_brief(home.path, dt.datetime.now())
    made = "" if brief.state == now.BRIEF_IS_NONE else str(brief.path) if brief.path else None
    report = home.path / REPORT_FILE if home.path else None
    got = {"brief": brief_state(home.path), "made": made, "agent": agent_state(), "report": str(report or ""), "reported": bool(report and report.is_file())}
    return {**got, "fresh": got["brief"] == OFF and got["agent"] == OFF and made == ""}


def lines(got: dict) -> list[str]:
    """사람과 나누는 대화의 모델이 읽을 줄."""
    made = "못 물었다" if got["made"] is None else got["made"] or "아직 없다"
    report = f"원문이 있다 — {got['report']} · 끝 줄이 보낸 때를 안 대면 짓고 보내기가 남았다" if got["reported"] else f"아직 없다 — 원문이 설 자리: {got['report'] or '사용자 폴더를 못 읽어 모른다'}"
    return ["# 처음 셋팅 — 무엇이 남았나", f"- 일일 보고: {BRIEF_LINES[got['brief']]}", f"- 첫 보고: {made}", f"- 나의 Teams 에이전트: {AGENT_LINES[got['agent']]}", f"- 맡길 만한 업무 리포트: {report}"]


def opened(kind: str, words: str) -> tuple[bool, str]:
    """그 AI 의 대화를 작업 폴더에서 열고 첫 말을 채운다 — (열었나, 사람에게 할 말이나 못 연 까닭)."""
    asks, const = (now.ep_command.load(name, BRIEF_SCRIPTS) for name in ("asks", "brief_const"))
    by_app = kind == const.CLI_COPILOT
    app, exe = (const.COPILOT_APP, asks.copilot_app()) if by_app else (kind, asks.vscode_exe())
    if exe is None:
        return False, "Copilot 앱을 찾지 못했습니다" if by_app else "VS Code 를 찾지 못했습니다"
    if not by_app and not (asks.has_extension(CODEX_EXTENSION) if kind == CODEX else asks.claude_ready()):
        return False, f"VS Code 에 {const.APP_NAMES.get(kind, 'Codex')} 확장이 없습니다"
    work, raw = asks.work_folder()
    if work is None:
        return False, f"작업 폴더가 없습니다 {raw}".rstrip()
    front, _, why = asks.open_url(app, exe, work, CODEX_LINK if kind == CODEX else asks.link(words, app=app))
    if front is None:
        return False, why
    place = "Copilot 앱" if by_app else "VS Code"
    todo = f"Codex 창에 「{words}」라고 적으시면 시작합니다" if kind == CODEX else "입력 칸에 채워 둔 말을 확인하시고 Enter 를 누르시면 시작합니다"
    return True, f"{place}에 대화를 열었습니다. {'' if front else f'작업 표시줄에서 {place} 를 누르시고, '}{todo}"


def main() -> int:
    now.ep_command.utf8_out()
    ap = argparse.ArgumentParser(description="처음 셋팅에서 무엇이 섰고 무엇이 남았나 · 그 대화를 여는 일")
    ap.add_argument(now.JSON_FLAG, action="store_true", help="코드가 읽을 한 줄")
    ap.add_argument("--open", choices=("claude", CODEX, "copilot"), help="그 AI 의 대화를 VS Code 나 Copilot 앱에 연다")
    ap.add_argument("--say", help="--open 이 입력 칸에 채울 첫 말")
    args = ap.parse_args()
    if bool(args.open) != bool(args.say):
        ap.error("--open 과 --say 는 함께 준다")
    if args.open:
        done, said = opened(args.open, args.say)
        print(said)
        return now.EXIT_OK if done else EXIT_NOT_OPENED
    got = state()
    print(json.dumps(got, ensure_ascii=False) if args.json else "\n".join(lines(got)))
    return now.EXIT_OK


if __name__ == "__main__":
    sys.exit(main())
