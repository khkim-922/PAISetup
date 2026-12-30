"""대화에서 하신 「그건 끝났어 · 아직이야 · 이런 건 빼 · 내일 다시」와 비서가 어디까지 하나의 고름, 아침 보고 마다하기를 받아 적고, 지금 맞춤을 보이거나 한 줄씩 걷고, 열린 보고 창에 바로 알린다. 끝났다 · 안 끝났다는 창의 표시를 옮기는
코드(`ticks.told`)가 보고 글에 적는다. 동사와 인자는 `--help` 가 든다. 파일의 꼴 · 읽기 · 쓰기는 곁의 `prefs_file.py` · `choices.py` 가 든다.

- 줄은 자리가 아니라 열쇠로 짚는다(`forget`) — 다시 불러도 다른 줄을 안 걷는다
- `decline` 은 처음 보고 때 여쭌 아침 보고를 마다하신 것이다 — `show` 가 「걸지 않기로 하신 것」으로 대면 다시 여쭙지 않는다

표준 출력의 끝 줄이 한 일을 말한다. 종료 값 — 0 됐다(걷을 열쇠의 줄이 이미 없는 것도) · 1 못 했다 · 2 인자가 틀렸다. 무엇을 지키고 왜 그런가는
`references/DESIGN-report.md` 「보고 맞춤」이 든다.
"""

from __future__ import annotations

import argparse
import datetime as dt
import functools
import pathlib
import re
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))   # 곁의 prefs_file.py · state.py(창에 알리기) — `-I` 로 돌아도 싣는다
import choices as CH
import cli
import clock as T
import state as V
import ticks
from call_hand import tell_news
from brief_const import EXIT_FAIL, EXIT_OK, MARK_DONE, MARK_OPEN
from brief_inline import UNID_HEX
from secretary_base import utf8_out
from prefs_file import (BACK, BACK_AT, DECLINED, DECLINED_LINE, LATER, QUIET, QUIET_FROM_TALK, Prefs, Unreadable, clean, forget, key,
                        path_of, put_off, put_quiet, read, write)

NO_FOLDER = "맞춤 파일을 못 다뤘다 — 폴더가 없다: {folder}. 다음: 업무 파일이 있는 사용자 폴더를 --dir 로 준다"
UNREAD = ("맞춤 파일을 못 읽어 아무것도 안 바꿨다({path}: {exc}) — 빈 것으로 읽고 쓰면 감추고 미룬 일이 사라진다. 다음: 그 파일을 "
          "확인하고 다시 부른다")
UNWRITTEN = "맞춤 파일을 못 썼다({path}: {exc}). 다음: 그 폴더에 쓸 수 있는지 보고 다시 부른다"
EMPTY_WORDS = "더하지 않았다 — 말이 비었다. 다음: 올리지 않을 일을 사용자의 말로 준다"
BAD_MAIL = "더하지 않았다 — 메일 번호가 32자리가 아니다: {mail!r}"
NO_ROW = "걷을 줄이 없다 — 「{name}」에 열쇠 {key} 의 줄이 없다(이미 걷혔다 · 지금 {rows}줄). 지금 줄은 show 로 본다"
# 줄의 열쇠(`prefs_file.key`)의 꼴 — 메일 번호(32자리)나 글의 지문(「w」 + 10자리). 줄의 자리(번호)는 받지 않는다
KEY_FORM = re.compile(rf"{UNID_HEX}|w[0-9a-f]{{10}}", re.IGNORECASE)
SCOPE = "비서가 어디까지 하나"
NO_TITLE = "이름 없는 일"
WHERE_TALK = "대화에서"
UNID32 = re.compile(UNID_HEX)
MARK_OF = {"done": MARK_DONE, "reopen": MARK_OPEN}      # 동사 → 창의 표시
MAIL_HELP = "그 일의 메일 번호(32자리) — 보고 줄의 「일:」 칸, 없으면 그 줄에 하나뿐인 메일 링크"


# ── 동사 — 동사마다 맞춤을 고치고 한 일의 말을 낸다(못 하면 `cli.Stop`) ─────────────────────

def show_lines(prefs: Prefs, path: pathlib.Path) -> list[str]:
    """`show` — 두 절을 줄마다의 열쇠(`forget` 이 받는 것)와 함께, 다시 올린 것 · 걸지 않기로 하신 것은 있을 때만, 그리고 끝 줄."""
    keyed = lambda rows: "\n".join(f"{i}. {x[2:]} · 열쇠 {key(x)}" for i, x in enumerate(rows, 1)) or "없음"   # noqa: E731
    out = [f"## {QUIET}", keyed(prefs.quiet), f"## {LATER}", keyed(prefs.later)]
    if prefs.back:                         # 돌아와 보고에 댄 일 — 다음 보고가 지어지면 걷힌다(열쇠로 걷는 줄이 아니다)
        out += [f"## {BACK}", "\n".join(f"- {BACK_AT.sub('', x)[2:]}" for x in prefs.back)]
    declined = [x[2:] for x in prefs.declined]
    if declined:
        out += [f"## {DECLINED}", "\n".join(f"- {x}" for x in declined)]
    out += [f"## {SCOPE}", *choice_lines(path.parent)]
    out.append(f"맞춤 파일: {path} — 보고에서 빼는 것 {len(prefs.quiet)}줄 · 내일 다시 볼 것 {len(prefs.later)}줄"
               + (f" · 다시 올린 것 {len(prefs.back)}줄" if prefs.back else "") + (" · 걸지 않기로 하신 것 있음" if declined else ""))
    return out


def add_quiet(prefs: Prefs, raw: str, now: dt.datetime) -> str:
    """`quiet` — 사용자의 말을 「보고에서 빼는 것」에 더한다. 말이 비면 `cli.Stop`."""
    words = clean(raw)
    if not words:
        raise cli.Stop(EMPTY_WORDS)
    put_quiet(prefs, QUIET_FROM_TALK.format(words=words, when=T.day_words(now)))
    return f"「{QUIET}」에 더했다: {words}"


def add_later(prefs: Prefs, title: str, mail: str, now: dt.datetime) -> str:
    """`later` — 그 일을 「내일 다시 볼 것」에 더한다(돌아오는 날은 내일). 메일 번호가 32자리가 아니면 `cli.Stop`."""
    due = put_off(prefs, clean(title) or NO_TITLE, now, WHERE_TALK, mail_id(mail))
    return f"「{LATER}」에 더했다 — {due} 첫 보고에 다시 올린다"


def mail_id(mail: str) -> str:
    """받은 메일 번호 — 32자리가 아니면 `cli.Stop`."""
    if not UNID32.fullmatch(mail):
        raise cli.Stop(BAD_MAIL.format(mail=mail))
    return mail.upper()


def note_declined(prefs: Prefs, now: dt.datetime) -> str:
    """`decline` — 처음 보고 때 여쭌 아침 보고를 마다하신 것을 적는다."""
    prefs.declined = [DECLINED_LINE.format(day=now.date().isoformat(), where=WHERE_TALK)]
    return f"「{DECLINED}」에 적었다 — 아침 보고를 다시 여쭙지 않는다(이 줄을 지우시면 다음 보고 때 다시 여쭙는다)"


def forget_row(prefs: Prefs, k: str, later: bool) -> str | None:
    """`forget` — 「보고에서 빼는 것」(`later` 면 「내일 다시 볼 것」)의 열쇠 `k` 줄을 걷고 한 일의 말을 낸다. 그 열쇠의 줄이 없으면 None —
    걷을 것이 없어 파일은 그대로다(다시 부른 판이 다른 줄을 걷지 않는다)."""
    gone = forget(prefs, k, later)
    if gone is None:
        return None
    name = LATER if later else QUIET
    return f"「{name}」에서 걷었다: {gone[2:]} — " + ("다음 보고부터 그 일을 다시 올린다" if later else "다음 보고부터 그런 일도 다시 올린다")


def changed(args: argparse.Namespace, prefs: Prefs, now: dt.datetime) -> str | None:
    """바꾸는 동사 하나를 부른다 — 한 일의 말, 바꿀 것이 없었으면(걷을 줄이 이미 없다) None."""
    if args.verb == "quiet":
        return add_quiet(prefs, args.words, now)
    if args.verb == "later":
        return add_later(prefs, args.title, args.mail, now)
    if args.verb == "decline":
        return note_declined(prefs, now)
    return forget_row(prefs, args.key, args.later)


def choice_lines(folder: pathlib.Path) -> list[str]:
    """기능마다 지금 모습 한 줄 — 안 고르신 것은 기본값이라고 댄다. 고름 파일을 못 읽었으면 그렇다고 먼저 말한다."""
    told = ["고르신 것을 적은 파일을 못 읽어 기본값으로 본다"] if CH.unread(folder) else []
    told += [f"- {CH.words_of(k, h.on)}" + ("" if h.picked else " (아직 안 고르심 — 기본값)") for k, h in CH.read(folder).items()]
    return [*told, f"- {CH.way_words(CH.mail_way(folder))}"]


def choose(folder: pathlib.Path, args: argparse.Namespace) -> list[str]:
    """`choose` — 준 기능만 켜고 끈다(고르신 때는 지금 — 나중의 말씀이 이긴다). 내는 것 — 바꾼 기능마다 한 줄, 하나도 안 주었으면 지금 모습.
    하나라도 못 바꾸면 `cli.Stop`."""
    picked = [k for k in CH.FEATURES if getattr(args, k) is not None]
    steps = [functools.partial(CH.follow, folder, k, getattr(args, k) == "on") for k in picked]
    steps += [functools.partial(CH.follow_way, folder, args.mail_way)] if args.mail_way else []
    out = []
    for follow in steps:
        said, refused = follow(T.utc_now())
        if refused:
            raise cli.Stop("\n".join([*out, said]))
        out.append(said)
    if CH.NEWS in picked:
        out.append(tell_news(folder))
    if picked:                             # 대화에서 고르셨다 — 저절로 하는 일의 소개를 받으신 것이다
        CH.tell(folder)
    return out or choice_lines(folder)


# ── 대화의 명령 ───────────────────────────────────────────────────────────────

def opened(folder: pathlib.Path) -> Prefs:
    """쓰기 전에 맞춤 파일을 읽는다 — 폴더가 없거나 못 읽으면 `cli.Stop`(빈 것으로 읽고 쓰면 감추고 미룬 일이 사라진다)."""
    if not folder.is_dir():
        raise cli.Stop(NO_FOLDER.format(folder=folder))
    try:
        return read(folder, strict=True)
    except Unreadable as exc:
        raise cli.Stop(UNREAD.format(path=path_of(folder), exc=exc)) from exc


def saved(folder: pathlib.Path, prefs: Prefs) -> None:
    """맞춤 파일을 쓴다 — 못 쓰면 `cli.Stop`."""
    try:
        write(folder, prefs)
    except OSError as exc:
        raise cli.Stop(UNWRITTEN.format(path=path_of(folder), exc=exc)) from exc


def parser() -> argparse.ArgumentParser:
    """인자 — 동사마다 하나."""
    ap = argparse.ArgumentParser(description="대화에서 하신 말씀을 보고에 적는다 — 끝났다 · 아직이다 · 내일 다시 · 이런 건 빼기, 그리고 비서가 어디까지 하나.")
    ap.add_argument("--dir", required=True, help="업무 파일(work.md)과 보고 글이 사는 사용자 폴더")
    sub = ap.add_subparsers(dest="verb", required=True)
    sub.add_parser("show", help="두 절을 열쇠와 함께 보인다")
    q = sub.add_parser("quiet", help="「보고에서 빼는 것」에 사용자의 말을 더한다")
    q.add_argument("words")
    later = sub.add_parser("later", help="「내일 다시 볼 것」에 더한다(돌아오는 날은 내일)")
    later.add_argument("title")
    later.add_argument("--mail", required=True, help=MAIL_HELP)
    for verb, words in (("done", "끝났다고 하신 일을 가장 늦은 보고 글에 적는다 — 창의 「끝난 일」과 같다"), ("reopen", "아직 안 끝났다고 하신 일을 적는다 — 창에서 「끝난 일」을 푸신 것과 같다")):
        told = sub.add_parser(verb, help=words)
        told.add_argument("title")
        told.add_argument("--mail", required=True, help=MAIL_HELP)
    f = sub.add_parser("forget", help="「보고에서 빼는 것」(--later 면 「내일 다시 볼 것」)의 그 열쇠 줄을 걷는다(show 의 열쇠)")
    f.add_argument("key", type=key_arg, help="show 가 줄 끝에 대는 열쇠 — 줄의 번호는 받지 않는다(다시 불렀을 때 다른 줄을 걷지 않게)")
    f.add_argument("--later", action="store_true", help="「내일 다시 볼 것」의 열쇠다 — 미룬 일을 걷어 다음 보고부터 다시 올린다")
    sub.add_parser("decline", help="처음 보고 때 여쭌 아침 보고를 마다하신 것을 적는다 — 다시 여쭙지 않는다")
    pick = sub.add_parser("choose", help="비서가 어디까지 하나를 한 번에 바꾼다 — 준 것만 바꾼다")
    for k, f in CH.FEATURES.items():
        pick.add_argument(f"--{k}", choices=("on", "off"), help=f"{f.name}(기본 {'켬' if f.default else '끔'})")
    pick.add_argument("--mail-way", choices=tuple(CH.WAYS), help=f"이메일 보고의 하실 일을 {' · '.join(CH.WAYS.values())} 가운데 어느 차례로 받으시나(기본 {CH.WAYS[CH.DAY]})")
    return ap


def main(argv: list[str] | None = None) -> int:
    """명령 입구 — 맞춤 파일을 열어 받은 하위 명령대로 보이거나 고쳐 쓰고, 열린 창에 알린 뒤 끝 줄을 낸다. 종료 값 — 0 · 1 못 읽었거나 못 썼다."""
    utf8_out()
    args = parser().parse_args(argv)
    folder = pathlib.Path(args.dir)
    try:
        if args.verb == "choose":
            cli.say([*choose(folder, args), *filter(None, [V.sync(folder)])])
            return EXIT_OK
        prefs = opened(folder)
        if args.verb == "show":
            cli.say(show_lines(prefs, path_of(folder)))
            return EXIT_OK
        if args.verb in MARK_OF:
            line = ticks.told(folder, prefs, MARK_OF[args.verb], args.title, mail_id(args.mail))
            cli.say([line, *filter(None, [V.sync(folder)])])
            return EXIT_OK
        done = changed(args, prefs, T.wall_now())
        if done is None:
            rows = prefs.later if args.later else prefs.quiet
            cli.say([NO_ROW.format(name=LATER if args.later else QUIET, key=args.key, rows=len(rows))])
            return EXIT_OK
        saved(folder, prefs)
    except cli.Stop as stop:
        cli.say([stop.line])
        return EXIT_FAIL
    told = V.sync(folder)
    cli.say([done_words(done, path_of(folder), told)])
    return EXIT_OK


def key_arg(raw: str) -> str:
    """`forget` 이 받는 열쇠 — 꼴(`KEY_FORM`)을 재고 `prefs_file.key` 가 내는 대소문자로 고른다. 꼴이 아니면 인자 오류(종료 2)."""
    raw = raw.strip()
    if not KEY_FORM.fullmatch(raw):
        raise argparse.ArgumentTypeError(f"열쇠의 꼴이 아니다: {raw!r} — show 가 줄 끝에 대는 열쇠(32자리 메일 번호나 w 로 시작하는 11자)를 준다")
    return raw.lower() if raw[:1] in "wW" and len(raw) == 11 else raw.upper()


def done_words(done: str, path: pathlib.Path, told: str) -> str:
    """끝 줄 — 한 일 · 맞춤 파일의 자리 · 열린 창에 알렸으면 그 말."""
    return f"{done} · 맞춤 파일 {path}" + (f" · {told}" if told else "")


if __name__ == "__main__":
    sys.exit(main())
