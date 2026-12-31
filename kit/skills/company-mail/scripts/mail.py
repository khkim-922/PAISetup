"""메일 명령의 입구다 — 어떤 명령이 있나를 줄 세워 인자를 풀고, 그 명령의 파일에 일을 넘기고, 답을 글이나 JSON 한 덩이로 내고, 멈춤을 종료 값으로 바꾼다. 메일 명령 하나의 인자 · 한도 · 찍는 말은 그 명령의 파일이, 여러 명령을 한
프로세스로 답하는 `serve` 는 여기가 든다.

무엇을 하나
    목록 · 폴더 · 읽기 · 첨부 받기는 메일함을 안 바꾼다(읽음 표시도 그대로다). 메일은 임시보관함에 저장(``draft`` — 출발 하나
    ``DRAFT_STARTS`` 에 바꿀 것 ``DRAFT_CHANGES`` 아무 조합 — ``draft_tables``)한 뒤 웹메일 화면의 [보내기]로만 나간다 — 본인에게 가는 한 통(``to-me``)만 사내 중계로 바로 간다. 메일이 나가거나 이미 있는 것을
    바꾸는 일은 그 한 통 말고는 다 **미리 보기와 실행이 다른 명령**이다 — 보내기(preview-send → send-draft)와 바꾸기 짝의 표(``mail_pairs.PAIRS`` —
    preview-<짝> → apply-<짝>). 확인 열쇠는 미리 보인 판의 지문이라, 실행 때 판이 달라졌으면 아무것도 안 바꾸고 종료 4 이고 한 번 실행한 열쇠는
    다시 안 선다. 사람에게 묻는 일은 부르는 쪽(SKILL.md)이 한다. 옮기기 · 휴지통 · 되살리기는 미리 보기의 메일 줄 끝에 unid 를, 읽음
    밖의 짝은 「됐다」 첫 줄 끝에 맞춘 확인 열쇠를 「 · 열쇠 <열쇠>」로 단다(규칙 넣기 · 고치기는 규칙 번호 뒤) — 부르는 쪽이 줄을 메일과
    미리 보기에 잇는다.

부르는 꼴
    python -X utf8 -I mail.py [--url 메일함] <명령> ... [--json]

    명령의 지도는 ``--help``, 명령마다의 인자는 ``<명령> --help`` 가 낸다(그 명령의 파일의 ``…_args``). 인자의 꼴이 틀리면 세션을 받기
    전에 종료 2 다(명령마다의 ``check``). 읽는 명령은 세션 파일부터, 바꾸는 명령(``MUTATING``)은 늘 세션 손부터 돈다(``file_first``).
    명령을 잇달아 부르는 앱은 ``mail.py serve`` 하나로 묻는다(``SERVE_HELP``).

무엇을 내나
    사람이 읽을 글줄을 표준 출력에 낸다. 다른 코드는 하위 명령마다 ``--json`` 을 붙여 JSON 한 덩이(UTF-8 · LF · 끝에 줄바꿈 하나)를
    받는다 — ``{"code": 종료 값, "why": 멈춘 까닭의 이름(``Stop.why`` · 없으면 빈 글자), "said": --json 없이 냈을 글 그대로, …명령의
    칸}``. 종료 값은 ``--json`` 없이 부른 것과 같고, 명령의 칸은 그 명령 손이 돌려준 사전이다(``_run`` 이 싣는다). 본문은 글자로 풀 때
    줄바꿈을 고르고 찌꺼기 문자를 걷는다(``visible.invisible``). 종료 값마다의 뜻은 사내 앱 명령의 한 표(``ep_command.exit_legend`` — 맨 위
    ``--help`` 가 낸다)가 들고, 0 이 아닌 끝은 늘 「다음: …」 을 든다(``Stop.said``). 안 하는 것은 ``mail_help.NOT_DONE`` 이 든다.
"""

from __future__ import annotations

import argparse
import contextlib
import io
import json
import logging
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
EP_LOGIN_SCRIPTS = HERE.parents[1] / "ep-login" / "scripts"   # 형제 스킬 — 스킬 홈에 나란히 깔린다
for _where in (EP_LOGIN_SCRIPTS, HERE):          # ``-I`` 로 돌면 어느 폴더도 ``sys.path`` 에 없다
    if str(_where) not in sys.path:
        sys.path.insert(0, str(_where))

import ep_command as EP_COMMAND
import ep_session as EP_SESSION
import inbox as INBOX
import mail_open
from draft_args import draft_args
from ep_command import EXIT_OK, MapHelp
from inbox import is_unid
from mail_args import SCAN_HELP, check_unid_args
from mail_boxes import cmd_folders, cmd_heads, cmd_session
from mail_draft import cmd_draft
from mail_facts import CONFIRM_FLAG, JSON_FLAG, PAIR_FOLDER, PAIR_MOVE, PAIR_RESTORE, PAIR_RULE, PAIR_TRASH, PREVIEW_COMMAND
from mail_files import attachment_args, cmd_attachment
from mail_find import DEFAULT_SCAN
from mail_help import COMMAND_HELP, JSON_HELP, SERVE_HELP, top_map
from mail_list import cmd_list, list_args
from mail_pairs import PAIRS, apply_pair, pair_commands
from mail_peek import cmd_read_many, read_many_args
from mail_receipts import cmd_receipts, pick_args, receipts_args
from mail_rules import cmd_rules
from mail_search import cmd_search, search_args
from mail_send import cmd_preview_send, cmd_send_draft, draft_unid_arg, send_draft_args
from mail_show import cmd_open, open_args
from mail_stop import EXIT_CONFIG, EXIT_FAIL, Stop, log
from mail_summary import cmd_summary, summary_args
from pair_folder import folder_args
from pair_mark import mark_args
from pair_move import move_args, restore_args, trash_args
from pair_resend import resend_args
from pair_rule import rule_args
from read_mail import cmd_read, read_args
from to_me import cmd_to_me, to_me_args


def serve(p: argparse.ArgumentParser) -> int:
    """``SERVE_HELP`` 의 꼴로 요청을 받는 대로 답한다 — 표준 입력이 닫히면 0. 표준 오류(경고 · 인자 오류의 말)는 그대로 흐른다.
    인자 정의 ``p`` 는 한 번 지은 것을 요청마다 쓴다."""
    frames = sys.stdout.buffer
    for raw in iter(sys.stdin.buffer.readline, b""):
        if not raw.strip():
            continue
        ident, code, body = serve_one(p, raw)
        frames.write(json.dumps({"id": ident, "code": code, "bytes": len(body)}).encode("ascii") + b"\n" + body)
        frames.flush()
    return EXIT_OK


def serve_one(p: argparse.ArgumentParser, raw: bytes) -> tuple[object, int, bytes]:
    """요청 한 줄 → (id, 종료 값, 표준 출력의 바이트). 명령은 ``dispatch`` 를 그대로 지난다 — 따로 불렀을 때 프로세스가 졌을 판(잡히지
    않은 예외)은 그 요청만 종료 1 로 진다."""
    try:
        request = json.loads(raw)
        ident, argv = request["id"], request["argv"]
        if not isinstance(argv, list) or not all(isinstance(a, str) for a in argv):
            raise TypeError
    except (ValueError, KeyError, TypeError):
        return None, EXIT_CONFIG, '요청 줄이 {"id": …, "argv": [<글자>, …]} 꼴의 JSON 이 아니다\n'.encode("utf-8")
    if argv[:1] == ["serve"]:
        return ident, EXIT_CONFIG, "serve 안에서 serve 를 또 부르지 않는다\n".encode("utf-8")
    held = io.StringIO()
    with contextlib.redirect_stdout(held):
        try:
            code = dispatch(p, argv)
        except SystemExit as exc:                   # argparse — --help 는 0, 틀린 인자는 2(말은 표준 오류로 갔다)
            code = exc.code if isinstance(exc.code, int) else EXIT_FAIL if exc.code else EXIT_OK
        except Exception:                           # noqa: BLE001 — 따로 불렀으면 프로세스가 1 로 졌을 판이다
            log.exception("%s 가 졌다", " ".join(argv[:1]))
            code = EXIT_FAIL
    return ident, code, held.getvalue().encode("utf-8")


# 메일함 밖으로 나가거나 메일함을 바꾸는 명령(--preview 는 빼고) — 세션 손부터 받아 한 번만 돈다. 짝의 실행 명령은 표(``PAIRS``)가 낳아,
# 짝을 더하면 그 실행 명령도 여기 든다
MUTATING = ("draft", "send-draft", "to-me", *(f"apply-{pair}" for pair in PAIRS))
SESSIONLESS = ("open",)   # 세션 차례를 안 지나는 명령 — 끊긴 세션이 그 명령의 한 갈래라, 받는 손을 띄워 세션을 다시 받으면 안 된다
SINGLE_UNID = {   # unid 한 통만 받는 명령 → 여럿을 주었을 때 이를 다음 걸음
    "read": "여러 통의 앞부분은 read-many <unid> <unid> … 한 번이다",
    "attachment": "첨부는 한 통씩 attachment <unid> 로 받는다",
    "preview-mark": "여러 통의 읽음은 바꿀 메일을 다 보이고 확인받은 뒤 한 통씩 preview-mark → apply-mark 를 부른다. 여러 통을 한 번에 "
                    "바꾸는 짝은 옮기기 · 휴지통 · 되살리기(preview-move · preview-trash · preview-restore)다",
    "preview-send": "임시메일은 한 통씩 preview-send <unid> 로 판을 보이고 보낸다",
}
SINGLE_UNID |= {"apply-mark": SINGLE_UNID["preview-mark"], "send-draft": SINGLE_UNID["preview-send"]}


def parser() -> argparse.ArgumentParser:
    """명령마다의 인자 정의를 지은 명령줄 해석기 — 도움말 끝에 명령 지도를 단다."""
    p = argparse.ArgumentParser(prog="mail.py", formatter_class=argparse.RawDescriptionHelpFormatter, epilog=top_map(),
                                description="사내 메일함(Lotus Notes · Domino 웹메일)을 찾고 읽고, 임시메일을 지어 웹메일 화면으로 보내고, "
                                            "메일함을 바꾸거나 보낸 메일을 회수 · 재발송하는 일은 미리 본 판의 열쇠로만 한다")
    p.add_argument("--url", default="", help="메일함 주소 …/<번호>.nsf — 없으면 MAILBOX_URL, 그것도 없으면 세션이 댄다")
    sub = p.add_subparsers(dest="command", required=True, metavar="<명령>", help="아래 지도의 명령 하나")

    def one(name, fn, *, mail=True):
        q = sub.add_parser(name, description=COMMAND_HELP[name])
        q.set_defaults(fn=fn)
        q.add_argument(JSON_FLAG, action="store_true", help=JSON_HELP)
        if mail:
            q.add_argument("unid")
            q.add_argument("--folder", default=None, help="그 메일이 든 폴더 경로 · (Drafts) · (Sent) · 화면 이름(보낸편지함 따위) — 없으면 받은편지함 · 폴더 · 임시보관함 · 보낸편지함을 차례로 찾는다")
            q.add_argument("--scan", type=int, default=DEFAULT_SCAN, help=SCAN_HELP)
            q.set_defaults(check=check_unid_args)
        return q

    def paired(pair: str, add_args, *, mail: bool = False) -> None:
        """짝 하나의 미리 보기 · 실행 명령 — 둘이 같은 인자(``add_args``)를 받고 실행만 미리 보기가 낸 확인 열쇠를 더 받는다."""
        for name, fn in pair_commands(pair):
            q = one(name, fn, mail=mail)
            add_args(q)
            if fn.func is apply_pair:
                q.add_argument(CONFIRM_FLAG, required=True, help=f"{PREVIEW_COMMAND.format(pair=pair)} 가 낸 확인 열쇠")

    one("session", cmd_session, mail=False)
    open_args(one("open", cmd_open, mail=False))
    one("folders", cmd_folders, mail=False)
    sub.add_parser("serve", description=SERVE_HELP)   # 앱이 부르는 꼴 — 대화의 지도(COMMAND_MAP)에는 안 싣는다
    list_args(one("list", cmd_list, mail=False))
    summary_args(one("summary", cmd_summary, mail=False))
    search_args(one("search", cmd_search, mail=False))
    read_args(one("read", cmd_read))
    read_many_args(one("read-many", cmd_read_many, mail=False))
    attachment_args(one("attachment", cmd_attachment))
    q = sub.add_parser("draft", formatter_class=MapHelp, usage="mail.py draft <출발> [<unid>] [바꿀 것 …]",
                       description="임시메일을 짓는다 — 출발 하나에 바꿀 것 아무 조합을 한 번에 얹어 임시보관함에 저장한다(안 나간다)")
    q.set_defaults(fn=cmd_draft)
    draft_args(q)
    to_me_args(one("to-me", cmd_to_me, mail=False))
    draft_unid_arg(one("preview-send", cmd_preview_send, mail=False))
    send_draft_args(one("send-draft", cmd_send_draft, mail=False))
    paired("mark", mark_args, mail=True)
    one("rules", cmd_rules, mail=False)
    one("heads", cmd_heads, mail=False)
    paired(PAIR_FOLDER, folder_args)
    paired(PAIR_MOVE, move_args)
    paired(PAIR_TRASH, trash_args)
    paired(PAIR_RESTORE, restore_args)
    paired(PAIR_RULE, rule_args)
    receipts_args(one("receipts", cmd_receipts, mail=False))
    paired("recall", pick_args)
    paired("resend", resend_args)
    return p


def main(argv=None) -> int:
    """명령줄 한 번 — 출력을 UTF-8 로, 경고 로그를 세우고 ``dispatch`` 로 넘긴다 → 종료 값."""
    EP_COMMAND.utf8_out()
    logging.basicConfig(level=logging.WARNING, format="경고: %(message)s")
    return dispatch(parser(), argv)


def dispatch(p: argparse.ArgumentParser, argv) -> int:
    """인자를 풀어 명령 하나를 돌린다 — 명령줄 한 번(``main``)과 serve 의 요청 하나가 같이 지난다. 메일 한 통만 받는 명령(``SINGLE_UNID``)에
    더 준 번호는 ``_run`` 이 멈춤으로 낸다 — 그 밖의 모르는 인자는 argparse 의 말 그대로(종료 2)."""
    args, extra = p.parse_known_args(argv)
    if extra and not (args.command in SINGLE_UNID and all(is_unid(x.strip()) for x in extra)):
        p.parse_args(argv)
    if args.command == "serve":
        return serve(p)                              # 요청마다 dispatch 를 다시 지난다 — 세션은 요청마다 _run 이 세운다
    return _run(args, len(extra))


def _run(args, more: int = 0) -> int:
    """명령 한 판(``run_command``) → 종료 값. ``--json`` 이면 그 판이 찍은 글을 ``said`` 로 담아 명령의 칸과 함께 JSON 한 덩이로 낸다
    (머리말 「무엇을 내나」) — 답의 꼴을 짓는 자리는 여기 하나다."""
    if not getattr(args, "json", False):
        return run_command(args, more)[0]
    held = io.StringIO()
    try:
        with contextlib.redirect_stdout(held):
            code, why, fields = run_command(args, more)
    except BaseException:
        sys.stdout.write(held.getvalue())            # 멈춤 밖의 고장 — 깃발 없이 부른 것처럼 찍은 데까지 내고 그대로 올린다
        raise
    EP_COMMAND.print_answer({"code": code, "why": why, "said": held.getvalue(), **fields})
    return code


def run_command(args, more: int) -> tuple[int, str, dict]:
    """명령 한 판 — 인자의 꼴을 세션 앞에서 거르고(메일 한 통만 받는 명령에 더 준 번호 ``more`` · 명령마다 단 ``check`` · 종료 2) 세션
    차례로 명령 손을 돌린다(``run_in_session``). (종료 값, 멈춘 까닭의 이름, 명령 손이 돌려준 칸) — 멈추면 그 말을 내고 칸은 빈다."""
    try:
        if more:
            raise Stop(EXIT_CONFIG, f"{args.command} 는 메일 한 통(unid 하나)만 받는다 — 준 번호 {more + 1}개. 다음: "
                                    f"{SINGLE_UNID[args.command]}", stepped=True)
        if check := getattr(args, "check", None):
            check(args)
        fields = (args.fn(args, INBOX) if args.command in SESSIONLESS else run_in_session(args)) or {}
    except Stop as stop:
        print(stop.said())
        return stop.code, stop.why, {}
    return EXIT_OK, "", fields


def run_in_session(args):
    """명령 손 하나(``args.fn``)를 세션 차례(형제 스킬 ep-login 의 ``session_first``)로 돌려 그 손이 돌려준 칸(없으면 None)을 낸다 — 세션
    손 · 메일함 손의 실패는 이 명령의 멈춤으로 옮긴다(``mail_open.stops_from_mail``)."""
    url = mail_open.given_url(args.url)

    def once(file):
        args.session_file = file
        return args.fn(args, INBOX)

    with mail_open.stops_from_mail(INBOX):
        return EP_SESSION.session_first(once, expired=(INBOX.SessionExpired,), env={"MAILBOX_URL": url} if url else None,
                                        file_first=file_first(args))


def file_first(args) -> bool:
    """세션 파일부터 돌리나 — 읽는 명령과 ``--preview`` 는 파일부터 · 거절되면 손을 띄워 한 번 더, 바꾸는 명령(``MUTATING``)은 늘 손부터
    받아 한 번만 돈다(두 번 돌면 메일이 두 번 나가거나 두 번 바뀐다)."""
    return args.command not in MUTATING or getattr(args, "preview", False)


if __name__ == "__main__":
    sys.exit(main())
