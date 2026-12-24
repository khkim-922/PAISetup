"""시계 걸기 · 보고 시각표 · 보기 · 끄기 · 옮겨 받기 — `clock.py register · at · off · away · ecm · copilot · window-times · status · unregister · adopt` 의
손. 작업 스케줄러의 시계 작업 하나(`clock_task`)와 보고 시각표(`brief_schedule`)를 걸고 · 보이고 · 내린다. 시계 판의 코드는 안 부른다.

    cmd_register(args, home) · cmd_at(args, home) · cmd_off(args, home) · cmd_away(args, home) · cmd_window_times(args, home)
    cmd_status(args, home) · cmd_unregister(args, home) · cmd_adopt(args, home)     # 종료 값 — 0 됐다 · 1 멈췄다(끝 줄이 다음 걸음을 말한다)

`away … --chosen-at` · `window-times …` 의 끝 줄 하나와 종료 값은 창 곁의 손(`scripts/presses.py`)이 읽는다 — 꼴을 바꾸지 않는다. 명령마다
내는 글은 이 손이 든다(누가 부르고 프로그램이 무엇을 읽나는 `references/DESIGN.md` 「사람 없는 실행의 문」 표).
"""

from __future__ import annotations

import pathlib
from collections.abc import Callable
from datetime import datetime
from typing import Any

import app_switch as AP
import away_mail as A
import brief_schedule as S
import brief_slots as BS
import brief_status as BST
import brief_window as BWN
import brief_words as BW
import claude_launch as L
import clock as tm
import clock_book as B
import clock_task as T
import ecm_switch as ES
import task_base as TB
from app_choice import wanted
from task_base import shown
import launch_base as LB
import scan_door as D
import session_login as SL
import unattended_const as C
from unattended_const import EXIT_OK, EXIT_STOPPED
import unattended_store as st
import window_link as W

NO_CLI = ("띄울 명령줄을 못 찾았다{where} — Claude Code(claude)도 GitHub Copilot CLI(copilot)도 없다. 정한 시각의 보고는 그 가운데 하나로 "
          "띄운다 — VS Code 확장만 깐 PC 면 확장 폴더의 resources/native-binary/claude.exe 를 --claude 로, Copilot CLI 는 그 자리를 --copilot 으로 준다")
REQUESTS = "  Copilot 으로 띄운다 — 보고 한 판이 Copilot 의 프리미엄 요청을 쓴다(날마다 보고 시각마다 한 판)"
CLOCK_MISSING = "  ⚠ 시계가 안 걸려 있어 이 보고는 안 뜬다. 다음: clock.py register"
ADOPT_SKIPPED = {"unchosen": "[시계 — 걸 것이 없다: 시계가 안 걸려 있고 보고 시각표도 없다]",
                 "present": "[시계 — 이미 걸려 있다]",
                 "foreign": "[시계 — 건드리지 않았다: 걸린 시계의 명령줄이 거는 꼴이 아니다(손으로 고친 작업이다)]"}
ADOPTED = "[시계 — 걸었다]"
REAIMED = "[시계 — 이 홈으로 다시 걸었다{off}]"     # 다른 홈의 입구 · 손을 부르던 시계 — 보고 시각표는 사용자 폴더에 그대로다
REFRESHED = "[시계 — 지금 판의 정의로 다시 걸었다(보고 시각마다와 로그온할 때만 깬다){off}]"   # 이 홈을 부르던 옛 판의 정의
UPGRADED = "[보고 예약 — 시각 하나의 옛 꼴 시각표를 지금 꼴로 옮겨 썼다(시각 · 이메일 보고는 그대로)]"
REAIMED_OFF = " · 꺼 둔 채로"                       # 사람이 작업 스케줄러에서 꺼 둔 시계 — 다시 걸어도 끈 채다


# ── 보고 시각표 ──────────────────────────────────────────────────────────────────

def brief_wanted(args, home: pathlib.Path) -> tuple[list[str] | None, LB.Cli | None, str]:
    """`--at` · `--claude` · `--copilot` 을 재어 (보고 시각표, 띄울 명령줄, 거절의 말). 보고를 안 청했으면 (None, None, ""). 시각을 안 주면
    기본 시각 하나다. 명령줄은 `launch_base.pick_cli` 가 고르되, 자리를 안 주셨으면 걸어 둔 것을 그대로 싣는다 — 쓰시는 앱은 띄울 때
    얹히고, 덮어 쓰면 앱을 되돌리실 때 그 자리를 못 찾는다."""
    if args.at is None:
        return None, None, ""
    times, bad = BS.times_given(args.at or [C.BRIEF_AT_DEFAULT])
    if bad:
        return None, None, f"{bad}. {BW.in_force(S.load(home)[0])}"
    held, refused = held_setting(home)
    if refused:
        return None, None, refused
    tight = BW.room_words(BS.first_tight(times, set(times) - set(held["times"] if held else [])))
    if tight:
        return None, None, f"{tight}. {BW.in_force(held)}"
    given = {C.CLI_CLAUDE: args.claude, C.CLI_COPILOT: args.copilot}
    saved, want = S.cli_of(held) if held else None, wanted(home)
    cli = LB.pick_cli(given, saved, want)
    if cli is None and want.picked and not any(given.values()):
        return None, None, f"고르신 {C.APP_NAMES[want.kind]} 의 명령줄이 이 PC 에 없거나 대답하지 않는다. {BW.switch_way(want.kind)}"
    if cli is None:
        return None, None, NO_CLI.format(where=f"({args.claude or args.copilot})" if args.claude or args.copilot else "(PATH)")
    keep = saved is not None and saved.kind != cli.kind and not any(given.values())
    return times, saved if keep else cli, ""


def now_cli(home: pathlib.Path, cli: LB.Cli) -> LB.Cli:
    """시각표에 싣는 명령줄(`cli`)로 걸면 지금 띄울 것 — 쓰시는 앱이 먼저다(`brief_schedule.running`)."""
    return S.cli_of(S.running(home, {"cli": cli.kind, "program": str(cli.path)})[0])


def held_setting(home: pathlib.Path) -> tuple[dict[str, Any] | None, str]:
    """지금 걸린 보고 시각표 — 글이 깨진 파일은 없는 것으로 본다(새로 걸면 고쳐진다). 그 순간 못 읽었으면 거절의 말을 낸다 — 빈 것으로 읽으면
    명령줄 · 이메일 보고를 기본값으로 덮어 쓴다. 내는 것 — (설정, 거절의 말)."""
    try:
        raw = S.read_brief(home)
    except st.Unreadable as exc:
        if not exc.broken:
            return None, f"걸려 있던 보고 시각표를 그 순간 못 읽었다({exc}). 다음: 같은 명령을 다시 준다"
        raw = None
    held, _ = S.setting_of(raw)
    return held, ""


def save_and_tell(home: pathlib.Path, times: list[str], cli: LB.Cli, hand: pathlib.Path | None, retry: str) -> bool:
    """보고 시각표를 걸고 그 한 줄을 낸다 — 보고 시각의 로그인과 그 값을 늘 말하고, 이 PC 에서 로그인 입구를 못 찾으면 그것도 말한다. 열린
    보고 창에 알렸으면 그 구절을 붙인다. Copilot 이면 보고 한 판이 요청을 쓴다고 말한다. 준 자리(`cli`)와 쓰시는
    앱이 다르면 지금 띄울 것을 댄다. 걸려 있던 파일을 그 순간 못 읽으면 안 걸고 그렇다고
    말한다(`retry` 가 다음 걸음). 걸었으면 True."""
    try:
        S.save(home, times, cli)
    except st.Unreadable as exc:
        print(f"[보고 예약 — 걸지 않았다: 걸려 있던 보고 시각표를 그 순간 못 읽었다({exc}). 다음: {retry}]")
        return False
    cli = now_cli(home, cli)
    print(f"{set_line(times, cli)}{T.follow(home, times)}{W.tell_window(home)}")
    if cli.kind == C.CLI_COPILOT:
        print(REQUESTS)
    if SL.login_command(hand) is None:
        print(f"  {BW.LOGIN_MISSING}")
    return True


def set_line(times: list[str], cli: LB.Cli) -> str:
    """보고 시각표를 건 뒤의 한 줄 — 언제 띄우나 · 보고 시각의 로그인과 그 값 · 띄울 명령줄."""
    return f"[보고 예약 — {BW.window_words(BS.windows(times, tm.utc_now()))} 일일 보고를 띄운다 · {BW.LOGIN_WORDS} · {cli.kind} {cli.path}]"


def show_brief_plan(home: pathlib.Path, times: list[str], cli: LB.Cli, hand: pathlib.Path | None) -> None:
    """걸면 띄울 것 — 명령 · 보고 시각의 로그인 명령 · 열린 명령 · 막은 명령(`--dry-run`). Copilot 이면 열린 명령은 입구가 거르는 꼴이다."""
    cli = now_cli(home, cli)
    cmd, settings, _ = L.plan({"times": times, "cli": cli.kind, "program": str(cli.path)}, hand, home)
    print(f"[보고 예약 — {BW.window_words(BS.windows(times, tm.utc_now()))} 띄운다({BW.LOGIN_WORDS}): {shown(cmd)} < {home / C.LAUNCH_PROMPT_FILE}]")
    print("  보고 시각의 로그인: " + (shown(login) if (login := SL.login_command(hand)) else BW.LOGIN_MISSING))
    print("  열린 명령: " + " | ".join(settings["permissions"]["allow"]))
    print("  막은 명령: " + " | ".join(settings["permissions"]["deny"]))
    if cli.kind == C.CLI_COPILOT:
        print(REQUESTS)


def put_times(args, home: pathlib.Path, hand: pathlib.Path | None, retry: str) -> int:
    """보고 시각표를 걸고 바꾼다 — 재고(`brief_wanted`), 보이기만 하거나 건다. 종료 값 — 0 됐다 · 1 안 걸었다."""
    times, cli, refused = brief_wanted(args, home)
    if refused:
        print(f"[보고 예약 — 걸지 않았다: {refused}]")
        return EXIT_STOPPED
    if args.dry_run:
        show_brief_plan(home, times, cli, hand)
        return EXIT_OK
    return EXIT_OK if save_and_tell(home, times, cli, hand, retry) else EXIT_STOPPED


def cmd_at(args, home: pathlib.Path) -> int:
    """보고 시각표를 걸고 바꾼다(`at`) — 걸었는데 시계가 작업 스케줄러에 안 걸려 있으면 그렇다고 알린다."""
    done = put_times(args, home, D.mail_hand(None)[0], "같은 명령을 다시 준다")
    if done == EXIT_OK and not args.dry_run and TB.ask(TB.query_command(T.TASK_NAME)).code != 0:
        print(CLOCK_MISSING)
    return done


def cmd_off(args, home: pathlib.Path) -> int:
    """보고 예약을 내린다(`off`) — 내렸으면 열린 보고 창에 알린다."""
    if args.dry_run:
        print("[보고 예약 — 내리지 않고 보이기만 한다]")
        return EXIT_OK
    print(f"[보고 예약 — 내렸다]{T.follow(home, [])}{W.tell_window(home)}" if S.clear(home) else "[보고 예약 — 걸려 있지 않았다]")
    return EXIT_OK


def switch_command(args, home: pathlib.Path, title: str, dry: str, apply: Callable[[datetime], tuple[str, bool]],
                   tail: Callable[[bool], str] = lambda _: "") -> int:
    """메뉴의 스위치 하나를 켜고 끄는 명령 — 대화의 말(고른 때는 지금)과 창 곁의 손이 준 누름(`--chosen-at`)이 같은 길(`apply`)로 간다. 끝 줄 —
    대화면 「[제목 — 말]」 + `tail(안 따랐나)` + 창 알림, `--chosen-at` 이면 그 창에 적을 말 한 줄만. 종료 값 0 따랐다 · 1 안 따랐다."""
    if args.dry_run:
        print(f"[{title} — 바꾸지 않고 보이기만 한다. {dry}]")
        return EXIT_OK
    chosen = tm.parse_chosen(args.chosen_at) if args.chosen_at else tm.utc_now()
    if chosen is None:
        print(BW.CHOSEN_UNREAD)
        return EXIT_STOPPED
    said, refused = apply(chosen)
    print(said if args.chosen_at else f"[{title} — {said}]" + tail(refused) + W.tell_window(home))
    return EXIT_STOPPED if refused else EXIT_OK


def cmd_away(args, home: pathlib.Path) -> int:
    """이메일 보고를 켜고 끈다(`switch_command`) — 켤 때 본인 주소를 주소록 손의 「나」에서 받고, 대화의 끝 줄에 그 주소를 댄다."""
    on = args.switch == "on"

    def apply(chosen: datetime) -> tuple[str, bool]:
        home.mkdir(parents=True, exist_ok=True)
        return A.apply_away(home, on, chosen, D.mail_hand(None)[0])

    def tail(refused: bool) -> str:
        address = (S.away_of(S.load(home)[0]).get("address") or "") if on and not refused else ""
        return f" · 받는 분 · 보내는 분 본인({address})" if address else ""

    return switch_command(args, home, "이메일 보고", "켜면 주소록의 「나」에서 본인 주소를 받아, 켠 뒤 사람 없이 띄운 보고를 칸마다 한 통 그 주소로만 "
                          "보낸다(받는 분 · 보내는 분이 다 본인)" if on else "끄면 사람 없는 보고를 메일로 안 보낸다", apply, tail)


def cmd_ecm(args, home: pathlib.Path) -> int:
    """문서함 읽기를 켜고 끈다(`switch_command` · `ecm_switch.apply_ecm`)."""
    on = args.switch == "on"
    return switch_command(args, home, "문서함 읽기", "켜면 아침 보고가 중요한 일의 문서함 첨부를 열어 요지를 단다" if on else
                          "끄면 아침 보고에는 문서함 손의 read 를 아예 안 연다 — 대화로 부른 보고는 그대로 연다",
                          lambda chosen: ES.apply_ecm(home, on, chosen))


def cmd_copilot(args, home: pathlib.Path) -> int:
    """일일 보고가 쓸 앱을 고른다 — 켜면 Copilot, 끄면 Claude(`switch_command` · `app_switch.apply_app`)."""
    on = args.switch == "on"
    return switch_command(args, home, "쓰는 앱", f"아침 보고 · 바로 맡길 일 · 부탁하기를 {C.APP_NAMES[AP.kind_of(on)]} 로 한다",
                          lambda chosen: AP.apply_app(home, on, chosen))


def cmd_window_times(args, home: pathlib.Path) -> int:
    """보고 창에서 고르신 보고 시각을 건다 — 창 곁의 손이 준 고름(시각들 · `--window-base` · `--chosen-at`)을 시계 판이 창에서 받을 때와 같은
    자(`brief_window.take_window_times`)로 잰다. 끝 줄 — 그 창에 적을 말 한 줄(창 곁의 손이 그대로 옮긴다). 종료 값 0 따랐다 · 1 안 따랐다."""
    if not args.chosen_at:
        print("고르신 때가 없어 걸지 않았습니다 — 대화에서 말씀해 주세요")
        return EXIT_STOPPED
    setting, bad = S.load(home)
    if setting is None:
        print(f"걸지 않았습니다 — {bad or '사람 없는 보고가 걸려 있지 않습니다'}. {BW.in_force(None)}")
        return EXIT_STOPPED
    said, refused = BWN.take_window_times(home, setting, args.times, args.window_base or [], args.chosen_at)
    print(said)
    return EXIT_STOPPED if refused else EXIT_OK


# ── 시계 작업 ────────────────────────────────────────────────────────────────────

def cmd_register(args, home: pathlib.Path) -> int:
    """시계를 작업 스케줄러에 건다 — 손을 정하고, 보고 시각표 요청을 재고, 정의를 지어(보이기만 · 받나만 묻기도) 건 뒤 `--at` 이 있으면 시각표를
    건다. 깨우는 시각은 건 시각표(`--at` 이 없으면 걸려 있던 시각표)의 시각이다."""
    hand, missing = D.mail_hand(args.hand)
    if hand is None:
        print(f"[예약 — 걸지 않았다: {missing}]")
        return EXIT_STOPPED
    times, cli, refused = brief_wanted(args, home)
    if refused:
        print(f"[예약 — 걸지 않았다: {refused}]")
        return EXIT_STOPPED
    wake = times or (S.load(home)[0] or {}).get("times") or []
    xml = T.task_xml(times=wake, home=home, hand=hand)
    path = home / C.CLOCK_XML_FILE
    if TB.windowless_python().name.lower() != "pythonw.exe":
        print("[예약 — ⚠ 창 없는 파이썬(pythonw.exe)을 못 찾아 판마다 창이 뜬다]")
    if args.dry_run:
        print(f"[예약 — 걸지 않고 보이기만 한다. 걸면 시계 판이 {wake_words(wake)} 돈다: {shown(TB.register_command(T.TASK_NAME, path))}]")
        if times:
            show_brief_plan(home, times, cli, hand)
        print(xml)
        return EXIT_OK
    TB.write_xml(path, xml)
    if args.validate:
        return validate_task(path)
    if not put_task(path):
        return EXIT_STOPPED
    print(f"[예약 — {T.TASK_LEAF} 시계를 걸었다: {wake_words(wake)} 돈다]")
    if times:
        return EXIT_OK if save_and_tell(home, times, cli, hand, "clock.py at 으로 다시 건다") else EXIT_STOPPED
    return EXIT_OK


def wake_words(times: list[str]) -> str:
    """시계가 깨는 때의 말 — 보고 시각마다 · 로그온할 때."""
    return f"날마다 {' · '.join(times)} 과 로그온할 때" if times else "로그온할 때만(보고 시각이 걸리면 그 시각에도)"


def put_task(path: pathlib.Path) -> bool:
    """정의 파일로 작업을 건다 — 작업 스케줄러가 거절하면 그 말을 내고 False."""
    done = TB.ask(TB.register_command(T.TASK_NAME, path))
    if done.code != 0:
        print(f"[예약 — 작업 스케줄러가 거절했다: {(done.out + done.err).strip()[-400:]}]")
        return False
    return True


def validate_task(path: pathlib.Path) -> int:
    """작업 스케줄러가 지은 정의를 받나만 묻는다(등록 안 함) — 받으면 0, 거절하면 그 말과 1."""
    done = TB.ask(T.validate_command(), env=T.validate_env(path))
    ok = T.accepted(done)
    print(f"[예약 — 작업 스케줄러가 정의를 {'받는다' if ok else '거절했다'}(등록 안 함): {path}]")
    if not ok:
        print(done.err.strip()[-600:])
    return EXIT_OK if ok else EXIT_STOPPED


def cmd_status(args, home: pathlib.Path) -> int:
    """시계 작업 · 보고 예약을 보인다 — 작업 스케줄러에 묻고(`--dry-run` 이면 안 묻는다) 시계 작업 줄, 그 뒤 보고 예약 줄(`brief_status.describe`)을
    찍는다."""
    done = None if args.dry_run else TB.ask(TB.query_command(T.TASK_NAME))
    task = None if done is None else done.code == 0
    for line in task_lines(done, TB.read_definition(done.out.strip()) if task else None):
        print(line)
    for line in BST.describe(B.load_or_none(home), home, tm.utc_now(), task):
        print(line)
    return EXIT_OK


def task_lines(done: TB.Answer | None, d: dict[str, str] | None) -> list[str]:
    """시계 작업의 줄 — 안 물었으면(`done` 이 None) 물을 명령, 없거나 못 읽었으면 그 답, 걸렸으면 정의(`d`)의 깨는 때 · 켜짐 · 부르는 것."""
    if done is None:
        return [f"[예약 — 묻지 않고 보이기만 한다. 물으면: {shown(TB.query_command(T.TASK_NAME))}]"]
    if d is None:
        return [f"[예약 — 걸린 작업이 없다(또는 못 읽었다): {(done.out + done.err).strip()[-300:]}]"]
    return [f"[예약 — {T.TASK_LEAF} · 깨는 때 {wake_words(T.times_of(done.out.strip()))} · 켜짐 {d['enabled']} · 한 번에 하나 {d['instances']}]",
            f"  부르는 것: {d['command']} {d['arguments']}"]


def cmd_unregister(args, home: pathlib.Path) -> int:
    """시계 작업을 지우고 보고 예약을 내린다 — 쌓인 파일은 안 건드린다. 끄기를 청하셨으니 작업이 없어도 보고는 내린다."""
    if args.dry_run:
        print(f"[예약 — 끄지 않고 보이기만 한다. 끄면: {shown(TB.delete_command(T.TASK_NAME))} · 보고 예약도 내린다]")
        return EXIT_OK
    brief = " · 보고 예약도 내렸다" if S.clear(home) else ""
    TB.ask(TB.delete_command(T.GIVE_BACK_TASK_NAME))   # 돌려줄 때에 깨는 한 번만의 작업 — 없으면 그뿐이다(돌고 나면 저절로 지워진다)
    done = TB.ask(TB.delete_command(T.TASK_NAME))
    if done.code != 0:
        print(f"[예약 — 못 껐다(걸린 작업이 없을 수 있다){brief}: {(done.out + done.err).strip()[-300:]}]")
        return EXIT_STOPPED
    print(f"[예약 — {T.TASK_LEAF} 시계를 껐다{brief}]")
    return EXIT_OK


def cmd_adopt(args, home: pathlib.Path) -> int:
    """시계를 이 홈으로 옮겨 받는다(설치가 업데이트 때 한 홈에서 · 대화가 부른다) — 먼저 옛 꼴의 시각표를 지금 꼴로 옮겨 쓰고(`S.upgrade`),
    걸린 시계를 본다: 이 홈의 입구 · 회사 메일 손을 부르고 지금 판의 깨우는 때(시각표의 시각마다 · 로그온 뒤 바탕 · 되풀이 없음)면 그대로,
    손으로 고친 꼴이면 안 건드리고, 그 밖(다른 홈 · 다른 손 · 옛 판의 되풀이 · 다른 시각)이면 켜짐을 지켜 지금 판의 정의로 다시 건다. 시계가
    없으면 보고 시각표가 있을 때만 새로 건다 — 사람이 보고를 고른 PC 다. 손은 이 홈의 형제 스킬 것, 시각 · 명령줄은 사용자 폴더의 시각표.
    메일함 스캔의 작업에는 기대지 않는다. 여러 번 불러도 같다. 끝 줄 하나(옮겨 썼으면 그 줄이 앞에 선다). 종료 값 — 0(건너뛴 갈래 전부 ·
    걸었다) · 1 손이 없다 · 작업 스케줄러가 거절했다."""
    if S.upgrade(home):
        print(UPGRADED)
    times = (S.load(home)[0] or {}).get("times") or []
    held = held_clock(times)
    kept = clock_skip(held) or ("unchosen" if held is None and not (home / C.SCHEDULE_FILE).exists() else "")
    if kept:
        print(ADOPT_SKIPPED[kept])
        return EXIT_OK
    hand, missing = D.mail_hand(None)
    if hand is None:
        print(f"[시계 — 못 걸었다: {missing}]")
        return EXIT_STOPPED
    path = home / C.CLOCK_XML_FILE
    enabled = held is None or held["enabled"]
    TB.write_xml(path, T.task_xml(times=times, home=home, hand=hand, enabled=enabled))
    if not put_task(path):
        return EXIT_STOPPED
    print(adopted_line(held, enabled))
    return EXIT_OK


def held_clock(times: list[str]) -> dict[str, Any] | None:
    """걸린 시계 — 안 걸렸으면 None, 걸렸으면 켜짐 · 인자를 거는 꼴의 칸(`parts` — 손으로 고친 꼴이면 None) · 깨우는 때가 지금 판의 것인가
    (`current` — 되풀이 없이 `times` 마다 · 로그온 뒤 바탕)로."""
    done = TB.ask(TB.query_command(T.TASK_NAME))
    if done.code != 0:
        return None
    xml = done.out.strip()
    d = TB.read_definition(xml)
    current = not d["interval"] and d["logon_delay"] == f"PT{T.LOGON_DELAY_MIN}M" and T.times_of(xml) == sorted(times)
    return {"enabled": TB.is_enabled(d), "parts": T.arguments_parts(d["arguments"]), "current": current}


def clock_skip(held: dict[str, Any] | None) -> str:
    """걸린 시계를 건드리지 않을 까닭 — "foreign" 손으로 고친 꼴이다 · "present" 이미 이 홈의 입구와 손을 부르고 깨우는 때도 지금 판의
    것이다 · "" 건다(없거나 · 다른 홈이거나 · 깨우는 때가 옛 판의 것이거나 시각표와 다르다)."""
    if held is None:
        return ""
    if held["parts"] is None:
        return "foreign"
    return "present" if points_here(held) and held.get("current") else ""


def points_here(held: dict[str, Any]) -> bool:
    """걸린 시계(거는 꼴)가 이 홈의 입구와 회사 메일 손을 부르나."""
    parts = held["parts"]
    return T.same_path(parts["clock_py"], C.HERE / C.CLOCK_ENTRY) and T.same_path(parts["hand"], D.HAND.resolve())


def adopted_line(held: dict[str, Any] | None, enabled: bool) -> str:
    """건 뒤의 끝 줄 — 다른 홈의 시계를 다시 걸었으면 그 말(끈 채면 그것도), 새로 걸었으면 그 말."""
    if held is not None:
        return (REFRESHED if points_here(held) else REAIMED).format(off="" if enabled else REAIMED_OFF)
    return ADOPTED
