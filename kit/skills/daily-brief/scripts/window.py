"""보고 글을 받아 보고 창을 짓고 로그인된 Edge 의 새 탭(안 되면 기본 브라우저)에 띄우는 명령이다 — 창과 보고 글을 날과 시각의 이름으로 남기고, 같은 날 먼저 띄운 창은 하시던 것이 없으면 닫으며, 제목이나 폴더가 없거나 지난 보고를 못 읽으면 안 짓고
멈춘다. 인자는 `--help`, 보고 글의 꼴은 `lane.md` 가 든다.

내는 것 — `<--dir>/brief-YYYY-MM-DD-HHMM.html`(이 PC 의 시각)과 같은 이름의 `.md`(`finish.py` 가 마무리한 글 · 다음 보고가 읽는 기록). 표준 출력은 경고 줄들 · 끝 줄 · 「다음: …」의 차례다.
`--latest` 는 `{"brief": 자리, "made": "YYYY-MM-DDTHH:MM", "told": [끝났다 · 안 끝났다고 하신 줄]}`(없으면 `{}`), `--sheet` 는 `{subject, html, text, files}` 를 내고 둘 다 아무것도 안 쓴다. 보고 글의 이름 꼴을 아는 곳은 이 스킬
하나라, 형제 스킬은 `--latest` 의 답을 읽는다.

종료 값 — 0 지었다 · 1 못 지었다(끝 줄이 다음 걸음을 말한다) · 2 인자가 틀렸다.
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import pathlib
import re
import sys
import webbrowser

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))   # 곁의 손 · 손가락들 — `-I` 로 돌아도 싣는다
import clock as T
import areas
import asks
import choices
import cli
import edge as E
import finish as F
import folk
import open_press
import parts
import prefs_file as P
import presses
import store as S
import window_words as W
from app_choice import can_review
from brief_const import EXIT_FAIL, EXIT_OK, FILE_NAME, LATEST_BRIEF, LATEST_MADE, LATEST_TOLD
from brief_files import TEXT_SUFFIX, WINDOW_SUFFIX, kept_briefs, made_of
from brief_inline import url_count
from brief_put import SPAN_SHAPES
from brief_sections import DONE_SECTION, REOPEN_SECTION, missing_ends, section_rows
from brief_text import parse
from render import build
from render_ink import Ink
from render_mail import mail_sheet
from secretary_base import decode
from state import state_of
from task_kinds import DO_FIELD, NAMED

# 메일함 주소 — `http(s)://<호스트>[:<포트>]/…/<이름>.nsf`. 호스트 앞에 사용자 칸(@)이 서는 꼴 · 따옴표 · 빈칸 · 물음표는 받지 않는다
MAILBOX = re.compile(r"^https?://[A-Za-z0-9](?:[A-Za-z0-9.-]*[A-Za-z0-9])?(?::\d{1,5})?(?:/[A-Za-z0-9._~%-]+)*/[A-Za-z0-9._~%-]+\.nsf$",
                     re.IGNORECASE)
SLOT = re.compile(r"^(\d{4}-\d{2}-\d{2}) ((?:[01]\d|2[0-3]):[0-5]\d)$")   # 칸 — 그 칸이 든 날과 그 시각(`--slot`)
# `--help` 끝 — 카드의 맡길 일을 적는 꼴. 줄은 종류의 표(`task_kinds.Kind.shape`)가 짓는다
KINDS_HEAD = ("맡길 일의 꼴 — 카드에 「- {field}: <아래 한 줄>」로 적는다. 값이 정해진 일은 그 종류로, 그 밖의 일은 다 「맡기기」로 적는다. 「[| …]」 칸은 없어도 되며, {span} 는 "
              "YYYY-MM-DD HH:MM(서울)이다:")

# ── 들고 나기 ─────────────────────────────────────────────────────────────

def mailbox_of(raw: str | None) -> str | None:
    """꼴에 맞는 메일함 주소(끝의 / 를 뗀 것) — 없거나 꼴이 아니면 None."""
    url = (raw or "").strip().rstrip("/")
    return url if MAILBOX.match(url) else None


def slot_of(raw: str) -> tuple[str, dt.date | None]:
    """`--slot` 의 값 → (그 시각 HH:MM, 그 날) — 꼴이 아니면 ("", None)."""
    slot = SLOT.match(raw)
    return (slot.group(2), dt.date.fromisoformat(slot.group(1))) if slot else ("", None)


def received(src: str) -> str:
    """받은 보고 글 — `--in` 의 파일, 없으면 표준 입력을 글로 풀고 줄끝을 「\\n」으로 맞춘다. 못 읽으면 `cli.Stop`."""
    try:
        data = pathlib.Path(src).read_bytes() if src else sys.stdin.buffer.read()
    except OSError as exc:
        raise cli.Stop(W.READ_FAIL.format(src=src, exc=exc)) from exc
    return decode(data).replace("\r\n", "\n").replace("\r", "\n")


def titled(text: str, why: str) -> None:
    """글에 제목(맨 위 「# …」)이 있나 — 없으면 그 까닭(`why`)으로 `cli.Stop`."""
    if not parse(text).title:
        raise cli.Stop(why)


def folder_of(raw: str) -> pathlib.Path:
    """창과 보고 글을 남길 사용자 폴더 — 없으면 `cli.Stop`(없는 폴더는 만들지 않는다)."""
    folder = pathlib.Path(raw)
    if not folder.is_dir():
        raise cli.Stop(W.NO_FOLDER.format(folder=folder))
    return folder


def write_pair(folder: pathlib.Path, now: dt.datetime, page: str, text: str) -> tuple[pathlib.Path, pathlib.Path]:
    """창 HTML 을 쓰고, 선 뒤에만 같은 이름의 보고 글을 남긴다 — (창, 보고 글). 남은 글은 다음 보고가 사용자께 낸 보고로 읽는다. 못 쓰면 `cli.Stop`."""
    out = folder / FILE_NAME.format(now)
    kept = out.with_suffix(TEXT_SUFFIX)
    try:
        out.write_text(page, encoding="utf-8", newline="\n")
    except OSError as exc:
        raise cli.Stop(W.PAGE_FAIL.format(out=out, exc=exc)) from exc
    try:
        kept.write_text(text, encoding="utf-8", newline="\n")
    except OSError as exc:
        raise cli.Stop(W.KEPT_FAIL.format(kept=kept, exc=exc)) from exc
    return out, kept


def open_report(out: pathlib.Path, folder: pathlib.Path) -> str:
    """보고 창을 로그인 Edge 의 새 탭에, 안 되면 기본 브라우저로 띄우고 어디에 띄웠나를 한 줄로 낸다. 새 탭이 서면 같은 날 먼저 지은 창은 닫는다(`edge.close_older`).
    로그인 Edge 가 먼저다 — 메일 링크가 같은 세션에서 열려야 로그인 창이 안 뜬다. 그 Edge 로 연 창이면 누름을 바로 거두는 손을 늘 곁에 띄운다(`presses.start_hand`) — 보고 시각을 처음 거는
    누름은 아직 시계가 없는 PC 의 것이라 이 손만 받는다."""
    uri = out.resolve().as_uri()
    tab = E.open_tab(uri)
    if tab is not None:
        older = W.older_said(*E.close_older(tab, out.name)) if tab else ""
        return W.IN_EDGE.format(older=older, said=W.HAND_SAID[presses.start_hand(folder)])
    if webbrowser.open(uri):
        return W.IN_BROWSER
    return W.NOWHERE


# ── 세 길 ─────────────────────────────────────────────────────────────────

def sheet_main(folder: pathlib.Path, name: str, slot: str, slot_day: dt.date | None) -> int:
    """`--sheet` — 보고 글 한 장에서 메일 한 장을 지어 표준 출력에 JSON 으로 낸다. 같은 이름의 창 HTML 이 메일함 주소의 원본이고 메일에 붙을 것이다 — 없으면 이름은 글로만 서고 붙는 것이 없다."""
    try:
        made = sheet_made(name)
        text = sheet_text(folder, name)
        titled(text, W.SHEET_NO_TITLE)
    except cli.Stop as stop:
        cli.say([stop.line])
        return EXIT_FAIL
    window = pathlib.Path(name).with_suffix(WINDOW_SUFFIX).name
    sheet = mail_sheet(text, made, slot or f"{made:%H:%M}", slot_day, mailbox_of(open_press.window_mailbox(folder, window)), folk.read(folder), areas.read(folder), choices.mail_way(folder),
                       window if (folder / window).is_file() else "")
    sys.stdout.buffer.write(json.dumps(sheet, ensure_ascii=False).encode("utf-8"))
    return EXIT_OK


def sheet_made(name: str) -> dt.datetime:
    """`--sheet` 가 받은 이름이 보고 글(이름 하나 · .md · 보고 글 이름의 꼴)이면 그 지은 때 — 아니면 `cli.Stop`."""
    made = made_of(name)
    if made is None or not name.endswith(TEXT_SUFFIX) or pathlib.Path(name).name != name:
        raise cli.Stop(W.SHEET_NOT_BRIEF.format(name=name))
    return made


def sheet_text(folder: pathlib.Path, name: str) -> str:
    """사용자 폴더의 그 보고 글 — 없거나 못 읽으면 `cli.Stop`. 거두는 손이 그 글을 바꿔 끼우는 순간이면 `read_bytes` 가 다시 해 본다."""
    try:
        raw = S.read_bytes(folder / name)
    except S.Unreadable as exc:
        raise cli.Stop(W.SHEET_UNREAD.format(name=name, why=exc.why)) from exc
    if raw is None:
        raise cli.Stop(W.SHEET_UNREAD.format(name=name, why="FileNotFoundError"))
    return decode(raw)


def latest_main(folder: pathlib.Path) -> int:
    """`--latest` — 가장 늦은 보고 글의 자리 · 지은 때 · 거기 적힌 끝났다 · 안 끝났다고 하신 줄(업무 파일이 아직 모를 수 있다)을 JSON 한 줄로 낸다(없으면
    `{}`). 아무것도 안 쓴다. 폴더가 없으면 종료 1."""
    if not folder.is_dir():
        cli.say([W.LATEST_NO_FOLDER.format(folder=folder)])
        return EXIT_FAIL
    briefs = kept_briefs(folder)
    got = {LATEST_BRIEF: str(briefs[-1].resolve()), LATEST_MADE: f"{made_of(briefs[-1].name):%Y-%m-%dT%H:%M}",
           LATEST_TOLD: told_rows(briefs[-1])} if briefs else {}
    cli.say([json.dumps(got, ensure_ascii=False)])
    return EXIT_OK


def told_rows(brief: pathlib.Path) -> list[str]:
    """보고 글의 「끝났다고 하신 것」 · 「안 끝났다고 하신 것」의 줄 — 못 읽으면 빈 것(그 글은 읽는 쪽도 못 읽는다)."""
    try:
        text = (S.read_bytes(brief) or b"").decode("utf-8")
    except (S.Unreadable, UnicodeDecodeError):
        return []
    return section_rows(text, DONE_SECTION) + section_rows(text, REOPEN_SECTION)


def build_main(args: argparse.Namespace) -> int:
    """창 짓기 — 받은 글(나눠 받으면 다 모일 때까지 기다린다) → 제목 · 폴더 → 마무리 → 그리기 → 두 파일 → 경고 → 띄우기 → 끝 줄. 멈추면 그 까닭 한 줄과 종료 1."""
    try:
        text, folder = received(args.src), folder_of(args.dir)
        if args.part or args.again:
            text, more = parts.taken(folder, text, args.part, args.again)
            if more:
                cli.say([more])
                return EXIT_OK
        titled(text, W.NO_TITLE)
        now = T.wall_now()   # ⚠ 마무리가 남기는 「끝난 일」 기준의 열쇠와 파일 이름이 한 시각에서 나온다 — 어긋나면 다음 보고가 기준을 못 찾는다
        text, warned = F.finish(text, folder, now)
        rep, ink = parse(text), Ink(mailbox_of(args.mailbox), folk=folk.read(folder), areas=areas.read(folder), meetings=can_review(folder))
        state, prefs, ready = state_of(folder), P.read(folder), asks.opener(folder)
        page, sections, lines = build(rep, ink, now, {**state, "app_pick": asks.openers(folder)}, prefs, ready)
        out, kept = write_pair(folder, now, page, text)
    except cli.Stop as stop:
        cli.say([stop.line])
        return EXIT_FAIL
    except F.Unread as exc:   # ⚠ 지난 보고 글을 못 읽은 채 지으면 기록 절을 잇지 못한 글이 그 자리를 덮어 사용자가 정하신 것이 사라진다
        cli.say([W.PREV_UNREAD.format(exc=exc)])
        return EXIT_FAIL
    ends = missing_ends(rep)
    cli.say([*warned, *W.warn_lines(rep, ink, sections, url_count(text), ends)])
    shown = W.NOT_OPENED if args.no_open else open_report(out, folder)
    cli.say(W.end_lines(out, kept, sections, lines, ink, shown, ends, bool(args.mailbox.strip())))
    return EXIT_OK


def parser() -> argparse.ArgumentParser:
    """인자 — 모델의 길(짓기)과 프로그램이 부르는 문(`--sheet` · `--slot` · `--latest`)을 `--help` 의 다른 절에 두고, 끝에 맡길 일의 꼴을 단다."""
    kinds = "\n".join([KINDS_HEAD.format(field=DO_FIELD, span=" · ".join(SPAN_SHAPES)), *(f"  - {k.shape()}" for k in NAMED.values())])
    ap = argparse.ArgumentParser(description="보고 글(md)을 보고 창의 틀에 채워 그날의 HTML 로 남기고, 그 글을 곁에 같은 이름의 .md 로 남기고, "
                                             "띄운다. 글의 꼴은 스킬 폴더의 lane.md 「보고 글의 꼴」 · 「남긴다」가 든다.",
                                 epilog=kinds, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--dir", required=True, action=cli.Once, help="그날의 HTML 과 보고 글을 남길 폴더 — 업무 파일(work.md)이 있는 사용자 폴더(한 번만)")
    ap.add_argument("--mailbox", default="", help="회사 메일 스킬 session 이 낸 메일함 주소 http(s)://<호스트>/…/<이름>.nsf")
    ap.add_argument("--in", dest="src", default="", help="보고 글 파일 — 없으면 표준 입력")
    ap.add_argument("--part", default="", metavar="몇째/모두 몇", help="긴 보고 글을 나눠 준다 — 1/3 · 2/3 · 3/3 의 차례로. 마지막 조각에 창이 선다")
    ap.add_argument("--again", default=0, type=int, metavar="몇째", help="나눠 준 글에서 그 조각만 바꿔 다시 짓는다")
    ap.add_argument("--no-open", action="store_true", help="짓기만 하고 브라우저로 띄우지 않는다")
    doors = ap.add_argument_group(cli.DOORS_TITLE, cli.DOORS_NOTE)
    doors.add_argument("--sheet", metavar="보고 글", help="창 대신 그 보고 글(--dir 안의 이름)에서 메일 한 장을 지어 JSON 으로 낸다 — 이메일 보고(시계 판이 부른다)")
    doors.add_argument("--latest", action="store_true", help="가장 늦은 보고 글의 자리와 지은 때를 JSON 한 줄로 낸다(없으면 {}) — 형제 스킬이 읽는다")
    doors.add_argument("--slot", default="", metavar="YYYY-MM-DD HH:MM",
                       help="--sheet 와 함께 — 그 보고를 띄운 칸의 날과 시각(제목 · 머리에 선다 · 없으면 지은 날 · 때)")
    return ap


def main(argv: list[str] | None = None) -> int:
    """명령 입구 — 받은 길(가장 늦은 보고 · 메일 한 장 · 창 짓기)을 그 손에 나눈다."""
    args = parser().parse_args(argv)
    if args.latest:
        return latest_main(pathlib.Path(args.dir))
    if args.sheet:
        return sheet_main(pathlib.Path(args.dir), args.sheet, *slot_of(args.slot))
    return build_main(args)


if __name__ == "__main__":
    sys.exit(main())
