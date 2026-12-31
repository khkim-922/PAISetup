"""보고 예약의 명령마다 할 일을 한다 — 시각과 띄울 앱을 재어 작업 스케줄러와 시각표에 걸고(말한 시각만 남기고 앞의 시각표를 통째로 바꾼다), 바꾸고, 내리고, 이메일 보고 · 문서함 읽기 · 쓰는 AI 를 켜고 끄고, 창에서 처음 고르신 시각을 걸고, 상태를 보이고, 설치 뒤 시계를 이 홈으로 옮기며 그때마다
끝 줄을 말한다. 명령마다 `cmd_…(args, home)` 하나이고 종료 값은 0 됐다 · 1 멈췄다(끝 줄이 다음 걸음을 말한다)다.

⚠ `--chosen-at` 을 준 `away` · `ecm` · `copilot` 과 `window-times` 의 끝 줄 하나는 보고 창에 그대로 선다(`scripts/presses.py` 가 옮긴다). 누가 부르고
프로그램이 무엇을 읽나는 `references/DESIGN-unattended.md` 「사람 없는 실행의 문」 표가 든다."""

from __future__ import annotations

import json
import pathlib
from collections.abc import Callable
from datetime import datetime
from typing import Any, NamedTuple

import app_sides as AS
import day_book as DB
import menu_switches as M
import brief_schedule as S
import brief_slots as BS
import brief_status as BST
import brief_window as BWN
import brief_words as BW
import claude_launch as L
import clock as tm
import clock_task as T
import task_base as TB
from app_choice import wanted
from brief_files import kept_briefs, made_of
from brief_reports import lock_held
from brief_const import TIMES_ALL_OUT
from task_base import shown
import launch_base as LB
import scan_door as D
import session_login as SL
import unattended_const as C
from unattended_const import EXIT_OK, EXIT_STOPPED
import store_base as st
import window_link as W

BUILDING, MISSED, HUNG, DECLINED = "building", "missed", "hung", "declined"   # `status --json` 이 내는 열쇠 — 형제 스킬(company-work 의 now.py · first_day.py)이 읽는 계약
UNSAVED = "[보고 예약 — 걸지 않았다: {why}. 다음: {retry}]"
NOT_TAKEN_DOWN = "[보고 예약 — 내리지 못했다: 보고 시각표를 다른 손이 쥐고 있다({why}). 보고는 걸린 그대로다. 다음: 잠시 뒤 같은 명령을 다시 준다]"
SCHEDULE_UNREAD = "걸려 있던 보고 시각표를 그 순간 못 읽었다({why})"
TASK_REFUSED = "[예약 — 작업 스케줄러가 거절했다: {why}]"
NO_CLI = ("띄울 명령줄을 못 찾았다{where} — Claude Code(claude)도 GitHub Copilot CLI(copilot)도 없다. 정한 시각의 보고는 그 가운데 하나로 "
          "띄운다 — VS Code 확장만 깐 PC 면 확장 폴더의 resources/native-binary/claude.exe 를 --claude 로, Copilot CLI 는 그 자리를 --copilot 으로 준다")
APP_NONE = "⚠ 지금은 이 AI 로 보고가 서지 않는다 — {why}"
APP_ASK = "[쓰는 AI — 여쭤야 한다: {question} — 고르신 대로 clock.py copilot on(Copilot) · off(그 밖)를 부른 뒤 이 명령을 다시 준다]"
REQUESTS = "  Copilot 으로 띄운다 — 보고 한 번마다 쓰시는 Copilot 의 AI 크레딧이 든다(날마다 보고 시각마다 한 번). Copilot 은 보내기 · 일정 · 결재 같은 바꾸는 명령을 앱이 막아 주지 못해, 하지 말라는 말로만 지킨다"
CLOCK_MISSING = "  ⚠ 시계가 안 걸려 있어 이 보고는 안 뜬다. 다음: clock.py register"
ADOPT_SKIPPED = {"unchosen": "[시계 — 걸 것이 없다: 시계가 안 걸려 있고 보고 시각표도 없다]",
                 "present": "[시계 — 이미 걸려 있다]",
                 "foreign": "[시계 — 건드리지 않았다: 걸린 시계의 명령줄이 거는 꼴이 아니다(손으로 고친 작업이다)]"}
ADOPTED = "[시계 — 걸었다]"
REAIMED = "[시계 — 이 홈으로 다시 걸었다{off}]"     # 다른 홈의 입구 · 손을 부르던 시계 — 보고 시각표는 사용자 폴더에 그대로다
REFRESHED = "[시계 — 지금 판의 정의로 다시 걸었다(보고 시각마다와 로그온할 때만 깬다){off}]"   # 이 홈을 부르던 옛 판의 정의
UPGRADED = "[보고 예약 — 시각 하나의 옛 꼴 시각표를 지금 꼴로 옮겨 썼다(시각 · 이메일 보고는 그대로)]"
REAIMED_OFF = " · 꺼 둔 채로"                       # 사람이 작업 스케줄러에서 꺼 둔 시계 — 다시 걸어도 끈 채다


class Refusal(NamedTuple):
    """걸지 않은 까닭 하나 — 갈래(`brief_window.FIRST_REFUSED` 가 보고 창의 말로 옮긴다) · 대화의 말 · 창의 말에 채울 낱말."""
    kind: str
    said: str
    part: str = ""


# ── 보고 시각표 ──────────────────────────────────────────────────────────────────


def brief_wanted(home: pathlib.Path, at: list[str] | None, given: dict[str, str | None]) -> tuple[list[str] | None, LB.Cli | None, Refusal | None]:
    """거실 시각(`at` · 비면 기본 시각)과 주신 명령줄의 자리(`given`)를 재어 (보고 시각표, 적을 명령줄, 거절). `at` 이 None 이면 셋 다 None."""
    if at is None:
        return None, None, None
    times, bad = BS.times_given(at or [C.BRIEF_AT_DEFAULT])
    if bad:
        return None, None, Refusal(BWN.BAD, f"{bad}. {BW.in_force(S.load(home)[0])}")
    held, refused = held_setting(home)
    if refused:
        return None, None, Refusal(BWN.UNREAD, refused)
    tight = BW.room_words(BS.first_tight(times, set(times) - set(held["times"] if held else [])))
    if tight:
        return None, None, Refusal(BWN.TIGHT, f"{tight}. {BW.in_force(held)}", tight)
    cli, refusal = cli_to_save(home, held, given)
    return (None, None, refusal) if refusal else (times, cli, None)


def cli_to_save(home: pathlib.Path, held: dict[str, Any] | None, given: dict[str, str | None]) -> tuple[LB.Cli | None, Refusal | None]:
    """시각표(`held` — 지금 걸린 것)에 적을 명령줄 — (명령줄, 띄울 앱이 없다는 거절). 자리를 안 주셨으면 걸어 둔 것을 그대로 싣는다 — 쓰시는 앱으로
    덮으면 앱을 되돌리실 때 그 자리를 못 찾는다."""
    saved, want, where = S.cli_of(held), wanted(home), next(filter(None, given.values()), None)
    cli = LB.pick_cli(given, saved, want)
    if cli is None and want.picked and not where:
        app = C.APP_NAMES[want.kind]
        return None, Refusal(BWN.APP_GONE, f"고르신 {app} 의 명령줄이 이 PC 에 없거나 대답하지 않는다. {BW.switch_way(want.kind)}", app)
    if cli is None:
        return None, Refusal(BWN.NO_APP, NO_CLI.format(where=f"({where or 'PATH'})"))
    keep = saved is not None and saved.kind != cli.kind and not where
    return saved if keep else cli, None


def held_setting(home: pathlib.Path) -> tuple[dict[str, Any] | None, str]:
    """지금 걸린 보고 시각표 — 글이 깨진 파일은 없는 것으로 본다(새로 걸면 고쳐진다). 그 순간 못 읽었으면 거절의 말을 낸다 — 빈 것으로 읽으면
    명령줄 · 이메일 보고를 기본값으로 덮어 쓴다. 내는 것 — (설정, 거절의 말)."""
    try:
        raw = S.read_brief(home)
    except st.Unreadable as exc:
        if not exc.broken:
            return None, SCHEDULE_UNREAD.format(why=exc) + ". 다음: 같은 명령을 다시 준다"
        raw = None
    held, _ = S.setting_of(raw)
    return held, ""


def tell_set(home: pathlib.Path, times: list[str], cli: LB.Cli, hand: pathlib.Path | None, followed: str = "") -> None:
    """보고 시각표를 건 뒤 대화에 낼 줄. `followed` 는 시계를 고친 끝이고, 준 자리(`cli`)와 쓰시는 앱이 다르면 지금 띄울 것을 댄다."""
    cli, _ = LB.line_now(home, cli)
    print(f"{set_line(times, cli)}{followed}{W.tell_window(home)}")
    if cli.kind == C.CLI_COPILOT:
        print(REQUESTS)
    if SL.login_command(hand) is None:
        print(f"  {BW.LOGIN_MISSING}")


def set_line(times: list[str], cli: LB.Cli) -> str:
    """보고 시각표를 건 뒤의 한 줄 — 언제 띄우나 · 보고 시각의 로그인과 그 값 · 띄울 명령줄."""
    return f"[보고 예약 — {BW.window_words(BS.windows(times, tm.utc_now()))} 일일 보고를 띄운다 · {BW.LOGIN_WORDS} · {cli.kind} {cli.path}]"


def show_brief_plan(home: pathlib.Path, times: list[str], cli: LB.Cli, hand: pathlib.Path | None) -> None:
    """걸면 띄울 것 — 명령 · 보고 시각의 로그인 명령 · 막은 명령(`--dry-run`)."""
    cli, _ = LB.line_now(home, cli)
    line, settings, _ = L.plan({"times": times}, cli, home)
    cmd = line.with_model(LB.model_tries(C.FOR_REPORT, cli)[0])
    print(f"[보고 예약 — {BW.window_words(BS.windows(times, tm.utc_now()))} 띄운다({BW.LOGIN_WORDS}): {shown(cmd)} < {home / C.LAUNCH_PROMPT_FILE}]")
    print("  보고 시각의 로그인: " + (shown(login) if (login := SL.login_command(hand)) else BW.LOGIN_MISSING))
    if cli.kind == C.CLI_COPILOT:
        print(REQUESTS)
    else:
        print("  막은 명령: " + " | ".join(settings["permissions"]["deny"]))


def app_for(home: pathlib.Path, args) -> tuple[dict[str, str | None], bool]:
    """보고를 걸기 전에 어느 AI 로 할지 정해 대화에 말한다 — 둘 다 되고 고르신 적이 없으면 여쭐 말을 낸다. 되는 것이 하나면 그것으로 정해 적는다(`--dry-run`
    이면 안 적는다). 자리를 주셨으면(`--claude` · `--copilot`) 그것이 답이다. 내는 것 — (띄울 명령줄의 자리, 여쭤야 하나)."""
    given = LB.cli_given(args)
    if args.at is None or any(given.values()):
        return given, False
    here = AS.sides(home)
    got = AS.settle(home, here)
    if got.how == AS.ASK:
        print(APP_ASK.format(question=AS.question(here)))
        return given, not args.dry_run
    if got.how == AS.NONE:
        print(APP_NONE.format(why=" / ".join(side.why for side in here.values())))
        return given, False
    print(f"[쓰는 AI — {AS.said(got, here)}]")
    if not here[got.kind].works:
        print(APP_NONE.format(why=here[got.kind].why + (f". {BW.switch_way(got.kind)}" if here[AS.OTHER[got.kind]].works else "")))
    if got.how != AS.ONLY:
        return given, False
    if not args.dry_run:
        AS.note(home, got)
    return {**given, got.kind: str(AS.program(home, got.kind) or "") or None}, False


def cmd_at(args, home: pathlib.Path) -> int:
    """보고 시각표를 걸고 바꾼다(`at`) — 재고(`brief_wanted`), 보이기만 하거나 건다. 걸었는데 시계가 작업 스케줄러에 안 걸려 있으면 그렇다고 알린다."""
    hand, _ = D.mail_hand(None)
    given, asks = app_for(home, args)
    if asks:
        return EXIT_STOPPED
    times, cli, refused = brief_wanted(home, args.at, given)
    if refused:
        print(f"[보고 예약 — 걸지 않았다: {refused.said}]")
        return EXIT_STOPPED
    if args.dry_run:
        show_brief_plan(home, times, cli, hand)
        return EXIT_OK
    try:
        followed = S.hang(home, times, cli)
    except st.Unreadable as exc:
        print(UNSAVED.format(why=SCHEDULE_UNREAD.format(why=exc), retry="같은 명령을 다시 준다"))
        return EXIT_STOPPED
    tell_set(home, times, cli, hand, followed or "")
    if followed is None:
        print(CLOCK_MISSING)
    return EXIT_OK


def cmd_off(args, home: pathlib.Path) -> int:
    """보고 예약을 내린다(`off`) — 내렸으면 열린 보고 창에 알린다."""
    if args.dry_run:
        print("[보고 예약 — 내리지 않고 보이기만 한다]")
        return EXIT_OK
    try:
        followed = S.take_down(home)
    except st.Unreadable as exc:
        print(NOT_TAKEN_DOWN.format(why=exc))
        return EXIT_STOPPED
    print("[보고 예약 — 걸려 있지 않았다]" if followed is None else f"[보고 예약 — 내렸다]{followed}{W.tell_window(home)}")
    return EXIT_OK


def switch_command(args, home: pathlib.Path, title: str, dry: str, apply: Callable[[datetime], tuple[str, bool]],
                   tail: Callable[[bool], str] = lambda _: "") -> int:
    """메뉴의 스위치 하나를 켜고 끄는 명령 — 대화의 말과 창의 누름(`--chosen-at`)이 같은 길(`apply`)로 간다. 끝 줄 — 대화면 「[제목 — 말]」 + `tail(안
    따랐나)` + 창 알림, `--chosen-at` 이면 그 창에 적을 말 한 줄만."""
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
        return M.apply_away(home, on, chosen, D.mail_hand(None)[0])

    def tail(refused: bool) -> str:
        address = (S.away_of(S.load(home)[0]).get("address") or "") if on and not refused else ""
        return f" · 받는 분 · 보내는 분 본인({address})" if address else ""

    return switch_command(args, home, "이메일 보고", "켜면 주소록의 「나」에서 본인 주소를 받아, 켠 뒤 사람 없이 띄운 보고를 칸마다 한 통 그 주소로만 "
                          "보낸다(받는 분 · 보내는 분이 다 본인)" if on else "끄면 사람 없는 보고를 메일로 안 보낸다", apply, tail)


def cmd_ecm(args, home: pathlib.Path) -> int:
    """문서함 읽기를 켜고 끈다(`switch_command` · `menu_switches.apply_ecm`)."""
    on = args.switch == "on"
    return switch_command(args, home, "문서함 읽기", "켜면 정한 시각의 보고가 중요한 일의 문서함 첨부를 열어 요지를 단다" if on else
                          "끄면 아침 보고에서 문서함 손을 통째로 막는다 — 문서함에 있는 첨부는 안 열고 카드에 못 열었다고 적는다. 대화로 부른 보고는 그대로 연다",
                          lambda chosen: M.apply_ecm(home, on, chosen))


def cmd_copilot(args, home: pathlib.Path) -> int:
    """일일 보고와 Teams 에이전트가 쓸 앱을 고른다 — 켜면 Copilot, 끄면 Claude(`switch_command` · `menu_switches.apply_app`)."""
    on = args.switch == "on"
    return switch_command(args, home, "쓰는 앱", f"아침 보고 · 바로 맡길 일 · 부탁하기 · Teams 에이전트를 {C.APP_BY[M.app_of(on)]} 한다",
                          lambda chosen: M.apply_app(home, on, chosen))


def cmd_window_times(args, home: pathlib.Path) -> int:
    """보고 창에서 고르신 보고 시각을 건다 — 창 곁의 손과 시계 판이 부른다. 다 빼셨으면 시각 자리에 `brief_const.TIMES_ALL_OUT` 하나가 온다. 창도 이 PC 도
    안 걸린 때면 처음 건다(`first_times`)."""
    if not args.chosen_at:
        print("고르신 때가 없어 걸지 않았습니다 — 대화에서 말씀해 주세요")
        return EXIT_STOPPED
    setting, unread = S.load(home)
    picked = [] if args.times == [TIMES_ALL_OUT] else args.times
    if setting is not None:
        seen = setting["times"] if args.window_base is None else args.window_base
        said, refused = BWN.take_window_times(home, setting, picked, seen, args.chosen_at)
    elif args.window_base and unread:             # 없는 것이 아니다 — 보고는 걸린 그대로다
        said, refused = BWN.HELD_UNREAD, True
    elif args.window_base:
        said, refused = (BWN.LOWERED, True) if picked else (BWN.ALREADY_DOWN, False)
    else:
        said, refused = first_times(home, picked, args.chosen_at)
    print(said)
    return EXIT_STOPPED if refused else EXIT_OK


def first_times(home: pathlib.Path, picked: list[str], at_text: str) -> tuple[str, bool]:
    """보고가 안 걸린 PC 에서 창의 「이 시각에 받기」로 처음 건다 — 대화의 `register --at` 과 같은 걸음(`clock_plan` · `lay`)이라 끝난 꼴이 같다. 받은
    고름의 표지를 남긴다. 창은 되물을 수 없어, AI 가 안 정해졌으면 지금 띄울 것으로 하고 그 이름과 바꾸는 자리를 말한다. 내는 것 — (그 창에 적을 말, 걸지 않았나)."""
    here = AS.sides(home)
    AS.note(home, AS.settle(home, here))
    plan, refused = clock_plan(home, None, picked, {})
    refused = refused or lay(home, plan, tm.parse_chosen(at_text)).refused
    if refused:
        return BWN.FIRST_REFUSED[refused.kind].format(part=refused.part), True
    side = here[LB.line_now(home, plan.cli)[0].kind]
    said = BWN.first_reply(plan.times, tm.utc_now(), side.name, side.pays, all(s.works or s.blocked for s in here.values()), SL.login_command(plan.hand) is not None)
    if not side.works:
        said += BWN.FIRST_BLOCKED.format(name=side.name, why=side.why)
    BWN.mark_taken(home, at_text, said, False)
    return said, False


# ── 시계 작업 ────────────────────────────────────────────────────────────────────

class Plan(NamedTuple):
    """시계와 보고 시각표를 걸 채비 — 회사 메일 손 · 깨우는 시각 · 작업 정의(XML) · 걸 시각표와 명령줄(시각표를 안 청했으면 둘 다 None)."""
    hand: pathlib.Path
    wake: list[str]
    xml: str
    times: list[str] | None
    cli: LB.Cli | None


class Laid(NamedTuple):
    """채비를 건 끝 — 시계가 걸렸나 · 끝까지 못 건 까닭(다 걸었으면 None)."""
    clock: bool
    refused: Refusal | None


def clock_plan(home: pathlib.Path, hand_given: str | None, at: list[str] | None, given: dict[str, str | None]) -> tuple[Plan | None, Refusal | None]:
    """시계를 걸 채비 — 손을 정하고, 보고 시각표 요청을 재고(`brief_wanted`), 정의를 짓는다. 아무것도 안 건다. 깨우는 시각은 걸 시각표(안 청했으면 걸려
    있던 시각표)의 시각이다. 내는 것 — (채비, 거절)."""
    hand, missing = D.mail_hand(hand_given)
    if hand is None:
        return None, Refusal(BWN.NO_HAND, missing)
    times, cli, refused = brief_wanted(home, at, given)
    if refused:
        return None, refused
    wake = times or (S.load(home)[0] or {}).get("times") or []
    return Plan(hand, wake, T.task_xml(times=wake, home=home, hand=hand), times, cli), None


def lay(home: pathlib.Path, plan: Plan, chosen: datetime | None = None) -> Laid:
    """채비대로 건다 — 작업 스케줄러에 시계를, 그 뒤 보고 시각표를. 대화(`register`)와 보고 창(`first_times`)이 함께 쓰는 한 자리다. 시계가 거절되면
    시각표를 안 쓴다 — 창이 걸렸다고 보이는데 아무도 안 깨는 PC 가 안 생기게."""
    TB.write_xml(home / C.CLOCK_XML_FILE, plan.xml)
    why = put_task(home / C.CLOCK_XML_FILE)
    if why:
        return Laid(False, Refusal(BWN.TASK_REFUSED, why))
    if plan.times:
        try:
            S.save(home, plan.times, plan.cli, chosen)
        except st.Unreadable as exc:
            return Laid(True, Refusal(BWN.UNREAD, SCHEDULE_UNREAD.format(why=exc)))
    return Laid(True, None)


def cmd_register(args, home: pathlib.Path) -> int:
    """시계를 작업 스케줄러에 건다 — 채비를 재고(`clock_plan` · 보이기만 · 받나만 묻기도), 건 뒤(`lay`) `--at` 이 있으면 그 시각표도 말한다."""
    given, asks = app_for(home, args)
    if asks:
        return EXIT_STOPPED
    plan, refused = clock_plan(home, args.hand, args.at, given)
    if refused:
        print(f"[예약 — 걸지 않았다: {refused.said}]")
        return EXIT_STOPPED
    path = home / C.CLOCK_XML_FILE
    if TB.windowless_python().name.lower() != "pythonw.exe":
        print("[예약 — ⚠ 창 없는 파이썬(pythonw.exe)을 못 찾아 판마다 창이 뜬다]")
    if args.dry_run:
        print(f"[예약 — 걸지 않고 보이기만 한다. 걸면 시계 판이 {wake_words(plan.wake)} 돈다: {shown(TB.register_command(T.TASK_NAME, path))}]")
        if plan.times:
            show_brief_plan(home, plan.times, plan.cli, plan.hand)
        print(plan.xml)
        return EXIT_OK
    if args.validate:
        TB.write_xml(path, plan.xml)
        return validate_task(path)
    laid = lay(home, plan)
    if not laid.clock:
        print(TASK_REFUSED.format(why=laid.refused.said))
        return EXIT_STOPPED
    print(f"[예약 — {T.TASK_LEAF} 시계를 걸었다: {wake_words(plan.wake)} 돈다]")
    if laid.refused:
        print(UNSAVED.format(why=laid.refused.said, retry="clock.py at 으로 다시 건다"))
        return EXIT_STOPPED
    if plan.times:
        tell_set(home, plan.times, plan.cli, plan.hand)
    return EXIT_OK


def wake_words(times: list[str]) -> str:
    """시계가 깨는 때의 말 — 보고 시각마다 · 로그온할 때."""
    return f"날마다 {' · '.join(times)} 과 로그온할 때" if times else "로그온할 때만(보고 시각이 걸리면 그 시각에도)"


def put_task(path: pathlib.Path) -> str:
    """정의 파일로 작업을 건다 — 걸었으면 "", 작업 스케줄러가 거절했으면 그 말(말이 없었으면 종료 값)."""
    done = TB.ask(TB.register_command(T.TASK_NAME, path))
    return "" if done.code == 0 else (done.out + done.err).strip()[-400:] or f"종료 {done.code}"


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
    찍는다. `--json` 이면 지금 지어지는 보고 · 말없이 못 지은 보고 · 보고를 걸었나 · 마다하셨나만 한 줄로 낸다."""
    if args.json:
        at = tm.utc_now()
        print(json.dumps({BUILDING: building(home, at), MISSED: missed(home, at), HUNG: hung(home), DECLINED: BST.declined(home)}, ensure_ascii=False))
        return EXIT_OK
    if args.dry_run:
        task = None
        print(f"[예약 — 묻지 않고 보이기만 한다. 물으면: {shown(TB.query_command(T.TASK_NAME))}]")
    else:
        held, said = T.hung()
        task = held is not None
        for line in task_lines(held) if held else [f"[예약 — 걸린 작업이 없다(또는 못 읽었다): {said[-300:]}]"]:
            print(line)
    for line in BST.describe(DB.load_or_none(home), home, tm.utc_now(), task):
        print(line)
    return EXIT_OK


def hung(home: pathlib.Path) -> bool:
    """보고를 걸어 두셨나 — 시각표를 못 읽어도 걸어 둔 것이다(파일은 있다)."""
    setting, problem = S.load(home)
    return bool(setting or problem)


def missed(home: pathlib.Path, at: datetime) -> list[str]:
    """마지막 보고 뒤로 건너뛰었거나 못 지은 보고의 줄 — 다음 보고가 말할 그 줄(`day_book.told_lines`)이다. 시각표를 안 걸었거나 못 읽으면 빈 것."""
    setting, _ = S.load(home)
    return DB.told_lines(home, DB.today(DB.load_or_none(home) or {}, home, at, setting), setting["times"], at, setting) if setting else []


def building(home: pathlib.Path, at: datetime) -> str:
    """시계가 띄운 보고가 지금 지어지는 중이면 띄운 때(이 PC 의 시각) — 안 돌거나 그 보고 글이 벌써 섰으면 빈 글."""
    held = lock_held(home, at)
    since = tm.parse(held.get("started")) if held else None
    if since is None:
        return ""
    here = since.astimezone().replace(tzinfo=None)
    return "" if any(made_of(f.name) >= here.replace(second=0, microsecond=0) for f in kept_briefs(home)) else f"{here:%Y-%m-%dT%H:%M}"


def task_lines(held: T.Hung) -> list[str]:
    """걸린 시계 작업의 줄 — 깨는 때 · 켜짐 · 부르는 것."""
    d = held.definition
    return [f"[예약 — {T.TASK_LEAF} · 깨는 때 {wake_words(held.times)} · 켜짐 {d['enabled']} · 한 번에 하나 {d['instances']}]",
            f"  부르는 것: {d['command']} {d['arguments']}"]


def cmd_unregister(args, home: pathlib.Path) -> int:
    """시계 작업을 지우고 보고 예약을 내린다 — 쌓인 파일은 안 건드린다. 끄기를 청하셨으니 작업이 없어도 보고는 내린다."""
    if args.dry_run:
        print(f"[예약 — 끄지 않고 보이기만 한다. 끄면: {shown(TB.delete_command(T.TASK_NAME))} · 보고 예약도 내린다]")
        return EXIT_OK
    try:
        brief = " · 보고 예약도 내렸다" if S.clear(home) else ""
    except st.Unreadable as exc:
        print(NOT_TAKEN_DOWN.format(why=exc))
        return EXIT_STOPPED
    TB.ask(TB.delete_command(T.GIVE_BACK_TASK_NAME))   # 돌려줄 때에 깨는 한 번만의 작업 — 없으면 그뿐이다(돌고 나면 저절로 지워진다)
    done = TB.ask(TB.delete_command(T.TASK_NAME))
    if done.code != 0:
        print(f"[예약 — 못 껐다(걸린 작업이 없을 수 있다){brief}: {(done.out + done.err).strip()[-300:]}]")
        return EXIT_STOPPED
    print(f"[예약 — {T.TASK_LEAF} 시계를 껐다{brief}]")
    return EXIT_OK


def cmd_adopt(args, home: pathlib.Path) -> int:
    """시계를 이 홈으로 옮겨 받는다(설치가 업데이트 때 부른다 · 여러 번 불러도 같다) — 옛 꼴의 시각표를 옮겨 쓰고, 걸린 시계가 이 홈 · 이 손 · 지금 판의
    깨우는 때면 그대로, 손으로 고친 꼴이면 안 건드리고, 그 밖이면 켜짐을 지켜 다시 건다. 시계가 없으면 보고 시각표가 있을 때만 새로 건다. 종료 값 —
    건너뛴 갈래도 0 · 손이 없거나 작업 스케줄러가 거절했으면 1."""
    if S.upgrade(home):
        print(UPGRADED)
    times = (S.load(home)[0] or {}).get("times") or []
    held, _ = T.hung()
    kept = clock_skip(held, times) or ("unchosen" if held is None and not (home / C.SCHEDULE_FILE).exists() else "")
    if kept:
        print(ADOPT_SKIPPED[kept])
        return EXIT_OK
    hand, missing = D.mail_hand(None)
    if hand is None:
        print(f"[시계 — 못 걸었다: {missing}]")
        return EXIT_STOPPED
    path = home / C.CLOCK_XML_FILE
    enabled = held is None or TB.is_enabled(held.definition)
    TB.write_xml(path, T.task_xml(times=times, home=home, hand=hand, enabled=enabled))
    if why := put_task(path):
        print(TASK_REFUSED.format(why=why))
        return EXIT_STOPPED
    print(adopted_line(held, enabled))
    return EXIT_OK


def clock_skip(held: T.Hung | None, times: list[str]) -> str:
    """걸린 시계를 건드리지 않을 까닭 — "foreign" 손으로 고친 꼴이다 · "present" 이미 이 홈의 입구와 손을 부르고 깨우는 때도 지금 판의
    것이다 · "" 건다(없거나 · 다른 홈이거나 · 깨우는 때가 옛 판의 것이거나 시각표와 다르다)."""
    if held is None:
        return ""
    if held.parts is None:
        return "foreign"
    return "present" if points_here(held.parts) and wakes_now(held, times) else ""


def points_here(parts: dict[str, str]) -> bool:
    """걸린 시계의 인자(거는 꼴의 칸)가 이 홈의 입구와 회사 메일 손을 부르나."""
    return T.same_path(parts["clock_py"], C.HERE / C.CLOCK_ENTRY) and T.same_path(parts["hand"], D.HAND.resolve())


def wakes_now(held: T.Hung, times: list[str]) -> bool:
    """걸린 시계가 깨우는 때가 지금 판의 것인가 — 되풀이 없이 `times` 마다 · 로그온 뒤 바탕."""
    d = held.definition
    return not d["interval"] and d["logon_delay"] == f"PT{T.LOGON_DELAY_MIN}M" and held.times == sorted(times)


def adopted_line(held: T.Hung | None, enabled: bool) -> str:
    """건 뒤의 끝 줄 — 다른 홈의 시계를 다시 걸었으면 그 말(끈 채면 그것도), 새로 걸었으면 그 말."""
    if held is not None:
        return (REFRESHED if points_here(held.parts) else REAIMED).format(off="" if enabled else REAIMED_OFF)
    return ADOPTED
