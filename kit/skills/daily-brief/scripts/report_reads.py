"""새 보고를 짓는 모델에게 먼저 알릴 것을 말로 적는다 — 보고에서 빼는 것 · 미룬 것, 켜고 끄신 기능, 지난 보고 뒤 창에서 넣거나 맡기신 일의 끝, 저절로 넣었거나 도로 빼신 일정, 메일로 끝난 것 같은 일의 후보다. 누름을 거두는 `ticks.py` 가 끝
줄 앞에 낸다. 사용자 폴더의 기록을 읽기만 한다."""

from __future__ import annotations

import datetime as dt
import pathlib
import re
from collections.abc import Callable

import clock as T
import brief_const as C
import choices as H
import finish as F
import records as R
import state as V
import store as S
from brief_const import CARD_ASKED, CARD_DOING, CARD_DONE, CARD_FAILED, CARD_UNSURE, SEOUL
from brief_files import kept_briefs, made_of
from brief_inline import mails_in
from brief_sections import DONE_SECTION, section_keys

PUT_WORDS = {R.ADDED: "넣음", R.ALREADY: "같은 일정이 이미 있어 안 넣음", R.MOVED: "그 사이 일정이 바뀌어 안 넣음", R.UNSURE: "넣었는지 확인 못 함",
             R.PAST: "지난 약속이라 안 넣음", R.SESSION: "사내 로그인이 끊겨 아직 못 넣음", R.FAILED: "못 넣음", R.ENTERING: "넣는 중"}
PUT_HEAD = "일정에 넣기 — 지난 보고 뒤 창에서 누르신 카드의 끝이다. 안 들어간 약속은 새 미리 보기로 다시 세우고 「지난번 누르셨지만 그 사이 바뀌어 안 넣었습니다」처럼 까닭을 적는다:"
PUT_UNREAD = "일정에 넣기 — 기록({path})을 못 읽었다({exc}). 지난 보고 뒤 창에서 누르신 카드의 끝을 모른다"
RUN_WORDS = {CARD_DONE: "됨", CARD_ASKED: "여쭐 것이 있어 멈춤", CARD_FAILED: "못 함", CARD_UNSURE: "됐는지 확인 못 함", CARD_DOING: "하는 중"}
RUN_HEAD = ("맡긴 일 — 지난 보고 뒤 창에서 맡기신 일의 끝이다. 된 일은 다시 올리지 않는다. 멈춘 일은 그 물음을 카드에, "
            "확인 못 한 일은 「됐는지 확인해 주세요」로 세우고, 못 한 일은 까닭이 풀렸을 때만 다시 올린다. Teams 회의는 일정에 보여야 보내신 것이다:")
RUN_UNREAD = "맡긴 일 — 기록({path})을 못 읽었다({exc}). 지난 보고 뒤 창에서 맡기신 일의 끝을 모른다"
AUTO_HEAD = "저절로 넣은 일정 — 비서가 여쭙지 않고 넣은 것이다. 이미 말씀드렸으니 카드로 다시 세우지 않는다:"
AUTO_MISSED_HEAD = "저절로 넣으려다 못 넣었거나 들어갔는지 모르는 일정 — 일정에 없을 수 있다. 일정을 보고, 없으면 카드로 세운다:"
UNDONE_HEAD = "도로 빼신 일정 — 비서가 넣은 것을 사용자가 지우셨다. 원하지 않으신 것이니 일정 넣기로도, 하실 일로도 다시 세우지 않는다:"
ENTRY = {name: pathlib.Path(__file__).resolve().parent.parent / C.UNATTENDED_DIR / f"{name}.py" for name in ("ahead", "material")}
TEXTS = pathlib.Path(__file__).resolve().parent.parent / "features"   # 기능마다 보고를 짓는 쪽이 읽는 글 — 꺼진 기능의 글은 안 댄다
AHEAD_LINES = ["먼저 챙기는 중 — 지난 보고 뒤 온 메일의 글과 첨부, 결재에 선 휴가를 곁에서 읽고 있다. 여기 선 것은 메일 손 · 결재 손으로 다시 읽지 않는다. "
               "업무 파악 앞에 메일의 글을 받고(첫 줄이 댄 때보다 앞의 메일만 따로 읽는다):",
               '    python -X utf8 -I "{ahead}" --dir "{home}" texts',
               "업무 파악 뒤, 카드를 쓰기 전에 첨부 · 휴가 · 결재 · 일정과 회의실 · 쉬는 날 · 윗분 일정을 본다:",
               '    python -X utf8 -I "{ahead}" --dir "{home}" show']
WORK_HEAD = "켜 두신 일 — 카드를 쓰기 전에 줄에 댄 글을 읽는다:"
OFF_HEAD = "꺼 두신 일 — 하지 않는다:"
CHORES_SAID = ("- {name}: 켬 — 「일정 넣기」 줄은 그대로 적는다. 날과 시각이 메일에 정해졌다고 네가 읽은 것은 「정해진 때」 칸도 적는다(`features/promises.md`) — 그 칸이 선 것만 창을 짓는 스크립트가 넣고 첫머리에 알리며, 달리 맡길 일 · 여쭘 · 「시간표: 할 일」이 없으면 그 카드째 거둔다(적어 둔 점과 「확인하실 것」도 함께다). 들고 가시거나 준비하실 것이 있으면 「시간표: 할 일」로 적는다. "
               "그래서 제목 밑의 말에서 그 일을 「하실 일」로 부르지 않는다")
CHORES_FIRST = "- {name}: 켬 — 이번 보고는 아무것도 저절로 넣지 않고, 다음부터 그렇게 한다는 소개를 창을 짓는 스크립트가 붙인다. 「일정 넣기」 줄은 그대로 적는다"
RUN_WAITING = "기다림"                         # 판이 맺었는데 그 일의 칸이 없다
CAND_HEAD = ("메일로 끝난 것으로 볼 일의 후보 — 업무 파악이 지난 보고 뒤로 「끝난 일」에 옮긴 일이다. 끝이 메일이나 결재로 분명하면 다시 안 올리고, "
             "아니면 「지난 보고 뒤 끝난 것」에 근거와 함께 세운다:")
CAND_NO_BASE = ("메일로 끝난 것으로 볼 일의 후보 — 지난 보고({name}) 지을 때의 「끝난 일」 기준이 기록에 없다. "
                "업무 파일 「끝난 일」 가운데 지난 보고에 선 일을 직접 가린다")
CAND_UNREAD = ("메일로 끝난 것으로 볼 일의 후보 — {what}을 못 읽었다({exc}). 후보를 짓지 못했다 — "
               "업무 파일 「끝난 일」 가운데 지난 보고에 선 일을 직접 가린다")
BULLET = re.compile(r"^\s*[-*+]\s+")            # 업무 파일 「끝난 일」 줄의 낱머리 — 후보 줄에 대고 나면 한 번 더 선다


def report_lines(folder: pathlib.Path, quiet: list[str], back: list[str], wait: list[str]) -> list[str]:
    """보고가 읽을 무리 — 없는 무리는 안 선다. 지난 보고 글이 없으면 맞춤과 비서가 할 몫뿐이다."""
    briefs = kept_briefs(folder) if folder.is_dir() else []
    out = summary(quiet, back, wait) + work_lines(folder)
    if not briefs:
        return out
    made = made_of(briefs[-1].name)
    return (out + closed_candidates(folder, briefs[-1]) + since_lines(folder, PUT_UNREAD, R.LEDGER_FILE, lambda: put_words(puts_since(folder, made)))
            + since_lines(folder, RUN_UNREAD, R.RUNS_FILE, lambda: run_words(runs_since(folder, made))))


def work_lines(folder: pathlib.Path) -> list[str]:
    """비서가 할 몫 — 보고 글을 가르는 기능 가운데 켜 두신 것의 글 자리와 꺼 두신 것의 이름. 꺼진 기능의 글은 자리도 안 댄다."""
    held = H.read(folder)
    home, at = folder.as_posix(), lambda name: f"`{(TEXTS / name).as_posix()}`"
    shut = "--no-ecm " if V.ecm_shut() else ""
    keep = f'python -X utf8 -I "{ENTRY["material"].as_posix()}" --dir "{home}" {shut}keep --mail <보고 메일 번호> --related <얽힌 메일 번호> …'
    on = {H.CHORES: (CHORES_SAID if H.enters(folder) else CHORES_FIRST).format(name=H.FEATURES[H.CHORES].name),
          H.REPLIES: f"- {H.FEATURES[H.REPLIES].name}: 켬 — {at('replies.md')}",
          H.DIGGING: f"- {H.FEATURES[H.DIGGING].name}: 켬 — {at('digging.md')}. 자료를 묶는 명령: `{keep}`"}
    off = [f"- {H.words_of(k, False)}" for k in on if not held[k].on]
    live = [on[k] for k in on if held[k].on]
    return [*([WORK_HEAD, *live] if live else []), *([OFF_HEAD, *off] if off else [])]


def ahead_lines(folder: pathlib.Path) -> list[str]:
    """곁에서 먼저 챙기는 손이 떴을 때 모델에게 댈 줄 — 무엇을 챙기고 있고 어떻게 보나."""
    return [x.format(ahead=ENTRY["ahead"].as_posix(), home=folder.as_posix()) for x in AHEAD_LINES]


def closed_candidates(folder: pathlib.Path, latest: pathlib.Path) -> list[str]:
    """메일로 끝난 것으로 볼 일의 후보 — 지난 보고 글(`latest`)에 링크로 선 번호 가운데 그 보고 뒤로 「끝난 일」에 새로 들었고 사용자가 끝났다고 하지는 않은 것. 끝이 메일로 분명한지는
    모델이 번호마다 가린다. 견줄 것을 못 읽으면 그 한 줄만 선다 — 모델이 업무 파일에서 직접 가린다."""
    try:
        base = R.read_closed(folder).get(latest.name)
    except R.Unreadable:
        base = None
    if base is None:
        return [CAND_NO_BASE.format(name=latest.name)]
    try:
        text = (S.read_bytes(latest) or b"").decode("utf-8", errors="replace")
    except S.Unreadable as exc:
        return [CAND_UNREAD.format(what=f"지난 보고 글({latest.name})", exc=exc)]
    try:
        rows = F.closed_rows(folder)
    except S.Unreadable as exc:
        return [CAND_UNREAD.format(what="업무 파일", exc=exc)]
    linked, done = set(mails_in(text)), section_keys(text, DONE_SECTION)
    fresh = set(rows) - set(base)
    cands = [u for u in rows if u in linked and u in fresh and u not in done]
    if not cands:
        return []
    return [CAND_HEAD] + [f"- 메일 번호 {u} — {BULLET.sub('', rows[u], count=1)}" for u in cands]


def summary(quiet: list[str], back: list[str], wait: list[str]) -> list[str]:
    """보고를 짓는 쪽이 읽을 맞춤 — 보고에서 빼는 것 · 돌아온 것 · 미룬 것(없는 무리는 안 선다). 머리마다 무엇을 하나를 함께 댄다."""
    out: list[str] = []
    if quiet:
        out += ["보고에서 빼는 것 — 사용자가 정하신 갈래의 보기다. 제목이 달라도 같은 갈래면 안 올리고, 본인만 하실 수 있는 일이 새로 생겼으면 올리며 까닭을 적는다:", *quiet]
    if back:
        out += ["돌아온 것 — 「내일 다시」 하신 일이 돌아오는 날이 와 돌아왔다. 아직 안 끝났으면 다시 올린다:", *back]
    if wait:
        out += ["미룬 것 — 「내일 다시」 하신 일로, 돌아오는 날이 아직 안 왔다. 그 사이 새 일이 없으면 올리지 않는다:", *wait]
    return out


def since_lines(folder: pathlib.Path, unread: str, file: str, lines: Callable[[], list[str]]) -> list[str]:
    """지난 보고 뒤 창에서 누르신 것의 끝(`lines`) — 그 기록 파일(`file`)을 못 읽으면 그렇다는 한 줄(`unread`)."""
    try:
        return lines()
    except R.Unreadable as exc:
        return [unread.format(path=folder / file, exc=exc)]


# ── 「일정에 넣기」 ─────────────────────────────────────────────────────────

def puts_since(folder: pathlib.Path, made: dt.datetime) -> list[dict]:
    """넣은 누름의 기록 가운데 `made` 뒤의 것과, 비서가 저절로 넣은 것 가운데 아직 안 지난 약속 — 맺은 때 차례. 이름의 때는 이 PC 의 시각이라 기록과 같은 서울 꼴로
    바꿔 견준다."""
    since, today = T.stamp(made.astimezone().astimezone(SEOUL)), f"{T.seoul_now():%Y-%m-%d}"
    ledger = R.read_ledger(folder)
    return sorted((v for v in ledger.values() if isinstance(v, dict) and (str(v.get("start", "")) >= today if v.get("auto") else str(v.get("at", "")) >= since)),
                  key=lambda v: str(v.get("at", "")))


def put_words(rows: list[dict]) -> list[str]:
    """누르신 것마다 「제목」 시각 — 끝의 말. 비서가 저절로 넣은 것과 그 가운데 도로 빼신 것은 따로 묶는다. 없는 무리는 안 선다."""
    pressed, auto = [v for v in rows if not v.get("auto")], [v for v in rows if v.get("auto")]
    named = lambda v: f"- 「{v.get('title', '')}」 {v.get('start', '')}"   # noqa: E731
    undone = [named(v) for v in auto if v.get("state") == R.UNDONE]
    said = lambda v: f"{named(v)} — {PUT_WORDS.get(str(v.get('state')), str(v.get('state')))}"   # noqa: E731
    entered = [said(v) for v in auto if v.get("state") in (R.ADDED, R.ALREADY)]
    missed = [said(v) for v in auto if v.get("state") not in (R.ADDED, R.ALREADY, R.UNDONE)]
    return ([PUT_HEAD, *map(said, pressed)] if pressed else []) \
        + ([AUTO_HEAD, *entered] if entered else []) + ([AUTO_MISSED_HEAD, *missed] if missed else []) + ([UNDONE_HEAD, *undone] if undone else [])


# ── 맡긴 일 ────────────────────────────────────────────────────────────────

def runs_since(folder: pathlib.Path, made: dt.datetime) -> list[tuple[str, str, str]]:
    """맡긴 일의 기록 가운데 `made` 뒤에 맡은 누름의 일마다 (이름, 끝의 상태, 결과의 말) — 같은 일은 가장 늦은 누름의 끝 하나. 끝이 아직
    없으면 판이 도는 동안은 `CARD_DOING` 이다. 결과가 값뿐이면(회의실 따위) 그 값이 무엇을 했나를 댄다."""
    since = T.stamp(made.astimezone())
    presses = R.read_runs(folder)
    rows, seen = [], set()
    for key, v in sorted(presses.items(), key=lambda kv: str(kv[1].get("taken", "")), reverse=True):
        if str(v.get("taken", "")) < since:
            continue
        for tid, name in (v.get("names") or {}).items():
            if (v.get("page"), tid) in seen:
                continue
            seen.add((v.get("page"), tid))
            got = R.task_outcome(presses, key, tid) or {}
            state = got.get("state") or (CARD_DOING if R.live(v) else "")
            facts = " · ".join(f"{f[0]} {f[1]}" for f in got.get("facts") or [] if isinstance(f, list) and len(f) == 2)
            said = " ".join(str(got.get("said") or facts).split())      # 결과의 꼴을 못 지킨 실행이면 쓴 글 전부가 온다
            rows.append((name, state, said if len(said) <= C.SAID_MAX else said[:C.SAID_MAX] + "…"))
    return rows


def run_words(rows: list[tuple[str, str, str]]) -> list[str]:
    """일마다 「이름 — 끝 · 결과의 말」. 없으면 빈 목록."""
    if not rows:
        return []
    return [RUN_HEAD] + [f"- {name} — {RUN_WORDS.get(state, state or RUN_WAITING)}" + (f" · {said}" if said else "") for name, state, said in rows]
