"""보고 맞춤의 대화 명령 — 사용자가 대화에서 「이런 건 빼기」 · 「내일 다시」 하신 것을 보고 맞춤 파일에 보이고 더하고 걷고, 열린 보고
창에 바로 알린다. 일일 보고 스킬의 맞춤 손 — 파일의 꼴 · 읽기 · 쓰기는 곁의 `prefs_file.py` 가 든다.

    python -X utf8 -I prefs.py --dir <사용자 폴더> show                       맞춤 파일의 두 절을 줄마다의 열쇠와 함께 보인다
    python -X utf8 -I prefs.py --dir <사용자 폴더> quiet "<사용자의 말>"      「보고에서 빼는 것」에 그 말을 더한다
    python -X utf8 -I prefs.py --dir <사용자 폴더> later "<일 이름>" --mail <메일 번호>   「내일 다시 볼 것」에 더한다(돌아오는 날은 내일)
    python -X utf8 -I prefs.py --dir <사용자 폴더> forget <열쇠> [--later]    「보고에서 빼는 것」(--later 면 「내일 다시 볼 것」)의 그 열쇠 줄을
                                                                             걷는다(show 의 열쇠) — 미룬 일을 걷으면 다음 보고부터 다시 선다.
                                                                             줄의 자리가 아니라 열쇠로 짚어, 다시 불러도 다른 줄을 안 걷는다
    python -X utf8 -I prefs.py --dir <사용자 폴더> decline                    처음 보고 때 여쭌 메일함 스캔 · 아침 보고를 마다하신 것을 적는다 —
                                                                             show 가 「걸지 않기로 하신 것」으로 대면 다시 여쭙지 않는다

파일은 사용자 폴더의 `daily-brief-prefs.md` 하나다(업무 파일 곁 · 쓰는 손은 이것 · 보고 창 표시를 거두는 `ticks.py` · 옛 꼴을 옮기는 `finish.py`). 보고를 짓는 쪽은
`ticks.py` 의 끝 줄들로 받는다 — 무엇을 올리지 않고, 무엇이 오늘 돌아왔고, 무엇을 아직 미루나.

내는 것 — 표준 출력의 끝 줄이 한 일을 말한다. 종료 값 — 0 됐다(걷을 열쇠의 줄이 이미 없는 것도) · 1 못 했다(못 읽었다 · 못 썼다) · 2 인자가 틀렸다(열쇠의 꼴이 아니다).
무엇을 지키고 왜 그런가는 `references/DESIGN.md` 「보고 맞춤」이 든다.
"""

from __future__ import annotations

import argparse
import datetime as dt
import pathlib
import re
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))   # 곁의 prefs_file.py · state.py(창에 알리기) — `-I` 로 돌아도 싣는다
import cli  # noqa: E402
import clock as T  # noqa: E402
import state as V  # noqa: E402
from brief_const import EXIT_FAIL, EXIT_OK  # noqa: E402
from brief_inline import UNID_HEX  # noqa: E402
from secretary_base import utf8_out  # noqa: E402
from prefs_file import (BACK, BACK_AT, DECLINED, DECLINED_LINE, LATER, LATER_LINE, QUIET, QUIET_FROM_TALK, Prefs, Unreadable, clean,  # noqa: E402
                        forget, key, path_of, put_later, put_quiet, read, write)

NO_FOLDER = "맞춤 파일을 못 다뤘다 — 폴더가 없다: {folder}. 다음: 업무 파일이 있는 사용자 폴더를 --dir 로 준다"
UNREAD = ("맞춤 파일을 못 읽어 아무것도 안 바꿨다({path}: {exc}) — 빈 것으로 읽고 쓰면 감추고 미룬 일이 사라진다. 다음: 그 파일을 "
          "확인하고 다시 부른다")
UNWRITTEN = "맞춤 파일을 못 썼다({path}: {exc}). 다음: 그 폴더에 쓸 수 있는지 보고 다시 부른다"
EMPTY_WORDS = "더하지 않았다 — 말이 비었다. 다음: 올리지 않을 일을 사용자의 말로 준다"
BAD_MAIL = "더하지 않았다 — 메일 번호가 32자리가 아니다: {mail!r}"
NO_ROW = "걷을 줄이 없다 — 「{name}」에 열쇠 {key} 의 줄이 없다(이미 걷혔다 · 지금 {rows}줄). 지금 줄은 show 로 본다"
# 줄의 열쇠(`prefs_file.key`)의 꼴 — 메일 번호(32자리)나 글의 지문(「w」 + 10자리). 줄의 자리(번호)는 받지 않는다
KEY_FORM = re.compile(rf"{UNID_HEX}|w[0-9a-f]{{10}}", re.IGNORECASE)
NO_TITLE = "이름 없는 일"
WHERE_TALK = "대화에서"
UNID32 = re.compile(UNID_HEX)


# ── 동사 — 동사마다 맞춤을 고치고 한 일의 말을 낸다(못 하면 `cli.Stop`) ─────────────────────

def show_lines(prefs: Prefs, path: pathlib.Path) -> list[str]:
    """`show` — 두 절을 줄마다의 열쇠(`forget` 이 받는 것)와 함께, 다시 올린 것 · 걸지 않기로 하신 것은 있을 때만, 그리고 끝 줄. 그 절이 없는 옛 파일이면 걸지 않기로 하신
    것은 읽는 손이 지난 보고 글의 옛 꼴 한 줄에서 읽어 들인 것이다."""
    out = [f"## {QUIET}", "\n".join(f"{i}. {x[2:]} · 열쇠 {key(x)}" for i, x in enumerate(prefs.quiet, 1)) or "없음",
           f"## {LATER}", "\n".join(f"{i}. {x[2:]} · 열쇠 {key(x)}" for i, x in enumerate(prefs.later, 1)) or "없음"]
    if prefs.back:                         # 돌아와 보고에 댄 일 — 다음 보고가 지어지면 걷힌다(번호로 걷는 줄이 아니다)
        out += [f"## {BACK}", "\n".join(f"- {BACK_AT.sub('', x)[2:]}" for x in prefs.back)]
    declined = [x[2:] for x in prefs.declined]
    if declined:
        out += [f"## {DECLINED}", "\n".join(f"- {x}" for x in declined)]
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
    if not UNID32.fullmatch(mail):
        raise cli.Stop(BAD_MAIL.format(mail=mail))
    due = (now.date() + dt.timedelta(days=1)).isoformat()
    put_later(prefs, LATER_LINE.format(title=clean(title) or NO_TITLE, due=due, when=T.day_words(now), where=WHERE_TALK, unid=mail.upper()))
    return f"「{LATER}」에 더했다 — {due} 첫 보고에 다시 올린다"


def note_declined(prefs: Prefs, now: dt.datetime) -> str:
    """`decline` — 처음 보고 때 여쭌 메일함 스캔 · 아침 보고를 마다하신 것을 적는다."""
    prefs.declined = [DECLINED_LINE.format(day=now.date().isoformat(), where=WHERE_TALK)]
    return f"「{DECLINED}」에 적었다 — 메일함 스캔 · 아침 보고를 다시 여쭙지 않는다(이 줄을 지우시면 다음 보고 때 다시 여쭙는다)"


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
    """인자 — 동사 다섯."""
    ap = argparse.ArgumentParser(description="보고 맞춤 파일 — 보고에서 빼는 것 · 내일 다시 볼 것을 보이고 더하고 걷는다.")
    ap.add_argument("--dir", required=True, help="업무 파일(work.md)과 보고 글이 사는 사용자 폴더")
    sub = ap.add_subparsers(dest="verb", required=True)
    sub.add_parser("show", help="두 절을 번호와 함께 보인다")
    q = sub.add_parser("quiet", help="「보고에서 빼는 것」에 사용자의 말을 더한다")
    q.add_argument("words")
    later = sub.add_parser("later", help="「내일 다시 볼 것」에 더한다(돌아오는 날은 내일)")
    later.add_argument("title")
    later.add_argument("--mail", required=True, help="그 일의 메일 번호(32자리) — 보고 줄의 「일:」 칸, 없으면 그 줄의 첫 메일 링크")
    f = sub.add_parser("forget", help="「보고에서 빼는 것」(--later 면 「내일 다시 볼 것」)의 그 열쇠 줄을 걷는다(show 의 열쇠)")
    f.add_argument("key", type=key_arg, help="show 가 줄 끝에 대는 열쇠 — 줄의 번호는 받지 않는다(다시 불렀을 때 다른 줄을 걷지 않게)")
    f.add_argument("--later", action="store_true", help="「내일 다시 볼 것」의 번호다 — 미룬 일을 걷어 다음 보고부터 다시 올린다")
    sub.add_parser("decline", help="처음 보고 때 여쭌 메일함 스캔 · 아침 보고를 마다하신 것을 적는다 — 다시 여쭙지 않는다")
    return ap


def main(argv: list[str] | None = None) -> int:
    """명령 입구 — 맞춤 파일을 열어 받은 하위 명령대로 보이거나 고쳐 쓰고, 열린 창에 알린 뒤 끝 줄을 낸다. 종료 값 — 0 · 1 못 읽었거나 못 썼다."""
    utf8_out()
    args = parser().parse_args(argv)
    folder = pathlib.Path(args.dir)
    try:
        prefs = opened(folder)
        if args.verb == "show":
            cli.say(show_lines(prefs, path_of(folder)))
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
