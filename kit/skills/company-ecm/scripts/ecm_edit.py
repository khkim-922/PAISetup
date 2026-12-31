"""문서를 서버에서 잠가 편집으로 열고, 바꿀 것을 넣고, 올리기 미리 보기까지 이어 준다 — 못 할 까닭은 잠그기 전에 가린다.

부르는 명령 — ``edit`` · ``change``. 잠근 뒤 받기나 고치기가 진 판은 문서가 잠긴 채라는 말과 푸는 길을 함께 댄다."""

from __future__ import annotations

import pathlib

import default_app
from ecm_base import (AgentDown, AgentError, AlreadyIn, ArgsError, CANCEL_NEXT, EXIT_OK, EcmError, GATE_EDIT, OFFICE_BY_EXT, Opened, RebuildStopped,
    Refused, SessionExpired, SessionMissing, Ticket, _object_id)
from ecm_server import Ecm
from ecm_agent import Agent, checkout_file
from ecm_versions import refuse_older_edit
from ecm_gate import check_readable
from ecm_windows import _describe_open, launched_app
from ecm_change import Changed, Changes, change_document, check_changes
from ecm_change_args import change_flags_word, changes_of
from ecm_checkin import _print_checkin_plan, prepare_checkin
from ecm_args import prechecked


def edit_document(ecm: Ecm, agent: Agent, object_id: str, *, ai_ok: bool = False, changes: Changes | None = None) -> Opened:
    """편집으로 연다 — 서버가 그 문서를 이 사람 이름으로 잠그고, 에이전트가 읽기 쓰기로 띄운다. ``Opened`` 를 낸다.

    잠그기 전에 멈추는 것 — 등급(``check_readable``) · 지난 판의 열쇠(``refuse_older_edit``) · ``OFFICE_BY_EXT`` 밖의 꼴(``EcmError``) · 그 꼴에 못 할 바꿀 것
    (``check_changes``) · 기본 앱 없음(``DefaultAppNeeded``) · 에이전트 포트가 빔(``AgentDown`` — 종료 3). 끝까지 못 가는 판에 잠그면 사람이 모르는 잠금이 남는다. 서버가 잠그기를
    거절하면 그 거절에, 내가 이미 편집으로 연 문서일 때만 다음 걸음을 붙여 올린다(``refused_checkout``). 잠근 뒤 받기가 안 서면
    「편집취소」를 이르는 ``AgentError``. 바꿀 것은 가리기만 한다 — 고치는 일은 ``change_document`` 가 한다."""
    check_readable(ecm, object_id, ai_ok=ai_ok)
    refuse_older_edit(ecm, object_id)
    ticket = ecm.view(object_id)                    # 확장자 · 이름을 먼저 본다 — 읽기라 잠그지 않는다
    refuse_uneditable(ticket)
    if changes is not None and not changes.empty():
        check_changes(changes, OFFICE_BY_EXT[ticket.ext])
    ensured = default_app.ensure(ticket.ext)
    agent.ensure_listening()
    try:
        locked = ecm.checkout(object_id)
    except (SessionMissing, SessionExpired, Refused):
        raise
    except EcmError as exc:
        raise refused_checkout(ecm, object_id, exc) from exc
    try:
        path = agent.download_edit(locked)
    except AgentDown as exc:   # 포트는 섰는데 EP 로그인이 없다 — 잠근 뒤에야 안다. 푸는 것도 에이전트라 로그인 뒤의 차례로 이른다
        raise AgentDown(locked_without_login_word(exc, object_id), stepped=True) from exc
    except AgentError as exc:
        raise type(exc)(locked_but_not_received_word(exc, object_id), stepped=True) from exc
    return Opened(path, launched_app(ticket.ext, ensured.progid), ensured.written)


def refuse_uneditable(ticket: Ticket) -> None:
    """보기 첫 걸음의 표가 편집으로 열어 올릴 수 있는 꼴(오피스 셋)인가 — 아니면 잠그기 전에 ``EcmError``."""
    if ticket.ext not in OFFICE_BY_EXT:
        raise EcmError(f"이 꼴({ticket.ext or '확장자 없음'})은 편집으로 열어 올리지 못한다 — checkin 은 워드 · 엑셀 · 파워포인트만 "
                       "올린다. 잠그지 않았다 — 고치려면 사람이 ECM 화면에서 편집한다", stepped=True)


def refused_checkout(ecm: Ecm, object_id: str, exc: EcmError) -> EcmError:
    """편집 열기를 서버가 거절했을 때 올릴 예외 — 잠근 이가 나면(이미 편집으로 연 문서) 그 거절에 다음 걸음을 붙이고, 남이 잠갔거나
    잠금을 못 물었으면 거절 그대로다. 서버가 거절한 글자가 아니라 잠금 상태로 가른다 — 글자는 서버가 바꾼다."""
    try:
        mine = ecm.checked_out_by_me(object_id)
    except EcmError:
        return exc
    return EcmError(already_editing_word(exc, object_id), stepped=True) if mine else exc


def already_editing_word(exc: Exception, object_id: str) -> str:
    """내가 이미 편집으로 연 문서를 또 열려 했을 때의 말 — 잠금과 창은 앞 부름의 것 그대로라, 이어 고치는 길과 그만두는 길을 댄다."""
    return (f"{exc} — 이 문서는 내가 이미 편집으로 열어 서버에서 잠겨 있다(다시 잠그지 않았고 창도 더 띄우지 않았다). 더 고치려면 "
            f"change {object_id} <받은 파일> … 로 부른다. {CANCEL_NEXT.format(object_id=object_id)}")


def locked_but_not_received_word(exc: Exception, object_id: str) -> str:
    """잠근 뒤 받기가 안 섰을 때의 말 — 서버에서 잠겼으니 편집취소를 이른다."""
    return f"{exc} — 문서는 서버에서 잠겼다. {CANCEL_NEXT.format(object_id=object_id)}"


def locked_without_login_word(exc: Exception, object_id: str) -> str:
    """잠근 뒤 에이전트에 EP 로그인이 없다고 드러났을 때의 말 — 이 부름이 방금 건 잠금이라 버릴 고침이 없고, 안 풀면 같은 편집 열기가
    「이미 편집으로 열었다」로 막힌다."""
    return (f"{exc} — 문서는 이 부름이 방금 서버에서 잠갔고 고친 것은 없다. 아래 로그인이 선 뒤 cancel-edit {object_id} 로 이 잠금부터 풀고"
            "(버릴 고침이 없어 묻지 않는다) 같은 명령을 부른다")


def cmd_edit(args, ecm: Ecm) -> int:
    """문서를 잠가 편집으로 열고, 바꿀 것이 있으면 고친 뒤 ``--desc`` 가 있으면 올리기 미리 보기까지 낸다."""
    changes = prechecked(args, changes_of)
    opened = edit_document(ecm, Agent.from_env(), args.object_id, ai_ok=args.ai_ok, changes=changes)
    edit_opened_words(opened)
    return _change_and_maybe_plan(ecm, args, opened.path, changes, opened_now=True)


def edit_opened_words(opened: Opened) -> None:
    """편집으로 연 문서의 말 — 받은 파일 줄(등급 문을 지났다) · 기본 앱 · 잠갔다."""
    print("\n".join([*_describe_open(opened, gated=True), "편집으로 열었다 — 서버가 잠갔다"]))


def _pre_change(args) -> tuple[Changes, pathlib.Path]:
    """change 의 값 — (바꿀 것, 그 문서를 편집으로 받은 파일). cmd_change 도 이것으로 받는다."""
    changes = changes_of(args)
    if changes.empty() and not args.desc:
        raise ArgsError(f"바꿀 것({change_flags_word()})을 하나는 준다 — 올리기만 보려면 preview-checkin")
    return changes, checkout_file(args.path, _object_id(args.object_id))


def cmd_change(args, ecm: Ecm) -> int:
    """이미 편집으로 받은 파일을 등급 문에 대어 본 뒤 고치고, ``--desc`` 가 있으면 올리기 미리 보기까지 낸다."""
    changes, path = prechecked(args, _pre_change)
    check_readable(ecm, args.object_id, ai_ok=args.ai_ok, stopped=GATE_EDIT)   # 사람이 화면에서 편집으로 연 파일은 edit 의 문을 안 지났다
    return _change_and_maybe_plan(ecm, args, path, changes, opened_now=False)


def _change_and_maybe_plan(ecm: Ecm, args, path: pathlib.Path, changes: Changes, *, opened_now: bool) -> int:
    """열린 그 문서를 고치고(바꿀 것이 있으면), ``--desc`` 가 있으면 올리기 미리 보기와 열쇠까지 낸다. 바꿀 것이 앞 부름으로 창에 다
    들어 있으면(``AlreadyIn`` 이 다 덮는다) ``--desc`` 가 있을 때 그 말을 이르고 미리 보기로 이어 가고, 없거나 반만 들었으면 다음 걸음을
    대며 멈춘다."""
    if not changes.empty():
        try:
            _print_changed(change_document(path, OFFICE_BY_EXT[path.suffix.lower()], changes))
        except RebuildStopped as exc:
            raise RebuildStopped(rebuild_failed_word(exc, args.object_id, changes.swap_flag()), stepped=True) from exc
        except AlreadyIn as exc:
            if not (args.desc and changes.all_in(exc.already)):
                raise EcmError(already_in_word(exc, args.object_id, path)) from exc
            print(f"{exc} — 앞 부름의 고침이 편집 창에 다 들어 있어 이어서 올리기를 미리 본다")
        except EcmError as exc:
            if opened_now:   # 방금 잠근 문서 — 잠금과 다시 부르는 길을 그 바꿀 것의 말로 붙인다
                if changes.swap_flag():
                    raise EcmError(rebuild_failed_word(exc, args.object_id, changes.swap_flag()), stepped=True) from exc
                raise EcmError(change_failed_word(exc, args.object_id, changes), stepped=True) from exc
            raise
    if args.desc:
        _print_checkin_plan(prepare_checkin(ecm, path, args.object_id, args.desc, ai_ok=args.ai_ok))
    else:
        next_change_words(args.object_id)
    return EXIT_OK


def _print_changed(done: Changed) -> None:
    """고친 뒤의 말 — 고친 것 · 넣은 것 · 갈아 끼운 것마다 한 줄과 저장했나."""
    for a in done.applied:
        if a.get("op") == "replace":
            print(f"고침 · {a.get('where')}: 「{a.get('old')}」 → 「{a.get('new')}」")
        elif a.get("op") in ("rebuild", "sheets"):
            print(f"갈아 끼움 · {a.get('where')}: {pathlib.Path(str(a.get('file', ''))).name}")
        elif a.get("op") == "insert":
            print(f"넣음 · {a.get('where')}: {pathlib.Path(str(a.get('file', ''))).name}")
        else:   # --ops 의 바꿀 것 — where 가 무엇을 어디에 했나를 든다(장 짜임은 do 가 본뜨기 · 옮기기 · 지우기를 가른다)
            print(f"{a.get('op')}{' ' + a['do'] if a.get('do') else ''} · {a.get('where')}")
    print("저장했다 — 창은 그대로 떠 있다" if done.saved else "저장할 고침이 없었다 — 창의 판이 디스크의 판이다")


def already_in_word(exc: Exception, object_id: str, path: pathlib.Path) -> str:
    """같은 바꿀 것을 다시 불렀는데 앞 부름이 이미 고친 창일 때의 말 — 고침은 창에 들었고(저장 안 됐을 수 있다) 문서는 잠긴 채라,
    올리기 미리 보기가 그 판을 저장해 보이는 길을 댄다. 아직 안 든 것이 있으면 손의 말이 그것만 다시 부르라고 앞에 선다."""
    return (f"{exc} — 앞 부름의 고침은 편집 창에 들어 있고 문서는 잠긴 채다. 다 들었으면 다음: preview-checkin {object_id} {path} "
            f"--desc <수정 내용> 이 창의 판을 저장해 올리기를 미리 본다. {CANCEL_NEXT.format(object_id=object_id)}")


def change_failed_word(exc: Exception, object_id: str, changes: Changes) -> str:
    """방금 편집으로 연 문서를 못 고쳤을 때의 말 — 잠겼으니 다시 고치거나 편집취소하는 길. --ops 의 바꿀 것은 반쯤 든 것을 다시 부름이 못
    알아볼 수 있어, 창이 고치다 만 판이면 다시 부르기 전에 사람이 되돌리게 한다(앞의 말이 창의 상태를 든다). 다 고치고 저장만 진 판
    (``unsaved``)은 앞의 말이 다음 걸음을 들어 잠금만 붙인다."""
    if getattr(exc, "unsaved", False):
        return f"{exc}. 문서는 편집으로 열려 있고 서버에서 잠겼다"
    if changes.json_ops:
        return (f"{exc} — 문서는 편집으로 열려 있고 서버에서 잠겼다. 창을 손대지 않았거나 되돌린 판이면 까닭을 고쳐 change {object_id} "
                f"<받은 파일> --ops <파일> 로 다시 부르고, 고치다 만 판이면 다시 부르지 않는다 — 사람이 창에서 되돌린 뒤 부르거나, 그만두면 "
                f"{CANCEL_NEXT.format(object_id=object_id)}")
    return (f"{exc} — 문서는 편집으로 열려 있고 서버에서 잠겼다. 조각을 고쳐 change {object_id} <받은 파일> 로 "
            f"다시 부르거나, 그만두면 {CANCEL_NEXT.format(object_id=object_id)}")


def rebuild_failed_word(exc: Exception, object_id: str, flag: str) -> str:
    """갈아 끼우다 멈췄을 때의 말 — 편집 열기에서든 change 에서든 문서는 잠긴 채다. 다시 부르면(``flag`` — ``--rebuild-from`` ·
    ``--sheets-from``) 창에 선 것을 다시 갈아 끼우고, 그만두면 잠금을 푼다(서버의 판은 그대로다)."""
    return (f"{exc} — 문서는 편집으로 열려 있고 서버에서 잠겼다. 까닭을 고쳐 change {object_id} <받은 파일> {flag} <파일> 로 "
            f"다시 부르면 창에 선 것을 다시 갈아 끼운다. {CANCEL_NEXT.format(object_id=object_id)}")


def next_change_words(object_id: str) -> None:
    """고친 뒤 올리기를 아직 안 볼 때의 다음 걸음."""
    print(f"다음: 더 고치려면 change {object_id} <받은 파일> … (사람이 창에서 고쳐도 된다), 다 고쳤으면 preview-checkin "
          f"{object_id} <받은 파일> --desc <수정 내용> 으로 올리기를 미리 본다(그 자리에서 change 에 --desc 를 줘도 된다)")
