"""보고를 짓는 쪽이 거두는 손(`ticks.py`)의 끝 줄 앞에서 읽을 무리 — 맞춤(보고에서 빼는 것 · 돌아온 것 · 미룬 것), 꺼 두신 문서함 읽기, 가장
늦은 보고 글 뒤에 창에서 누르신 「일정에 넣기」의 끝과 맡기신 일의 끝, 그리고 메일로 끝난 것으로 볼 일의 후보. 후보는 메일 번호의 셈이다 — 지난
보고에 선 번호 가운데 그 보고가 지어질 때 이후로 「끝난 일」에 새로 든 것에서 사용자가 끝났다고 하신 것을 뺀 것이고, 끝이 메일로 분명한지는
모델이 번호마다 가린다. 「지난 보고 뒤」는 가장 늦은 보고 글의 이름에서 한 번 읽고, 두 기록은 저마다 제 시계의 꼴로 견준다. 사용자 폴더의 기록을
읽기만 한다.
"""

from __future__ import annotations

import datetime as dt
import pathlib
import re
import sys
from collections.abc import Callable

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))   # 곁의 손가락들 — `-I` 로 돌아도 싣는다
import clock as T  # noqa: E402
import finish as F  # noqa: E402
import records as R  # noqa: E402
import store as S  # noqa: E402
from brief_const import CARD_ASKED, CARD_DOING, CARD_DONE, CARD_FAILED, CARD_UNSURE, SEOUL  # noqa: E402
from brief_files import kept_briefs, made_of  # noqa: E402
from brief_inline import mails_in  # noqa: E402
from brief_sections import DONE_SECTION, section_keys  # noqa: E402

PUT_WORDS = {R.ADDED: "넣음", R.ALREADY: "같은 일정이 이미 있어 안 넣음", R.MOVED: "그 사이 일정이 바뀌어 안 넣음", R.UNSURE: "넣었는지 확인 못 함",
             R.PAST: "지난 약속이라 안 넣음", R.SESSION: "사내 로그인이 끊겨 아직 못 넣음", R.FAILED: "못 넣음", R.ENTERING: "넣는 중"}
PUT_HEAD = "일정에 넣기 — 지난 보고 뒤 창에서 누르신 카드의 끝이다. 다시 세울지는 lane.md 「무엇이 내 약속인가」의 「지난번 누르신 카드」:"
PUT_UNREAD = "일정에 넣기 — 기록({path})을 못 읽었다({exc}). 지난 보고 뒤 창에서 누르신 카드의 끝을 모른다"
RUN_WORDS = {CARD_DONE: "됨", CARD_ASKED: "여쭐 것이 있어 멈춤", CARD_FAILED: "못 함", CARD_UNSURE: "됐는지 확인 못 함", CARD_DOING: "하는 중"}
RUN_HEAD = "맡긴 일 — 지난 보고 뒤 창에서 맡기신 일의 끝이다. 다시 올릴지는 lane.md 「맡길 일」의 「지난번 맡기신 일」:"
RUN_UNREAD = "맡긴 일 — 기록({path})을 못 읽었다({exc}). 지난 보고 뒤 창에서 맡기신 일의 끝을 모른다"
WEEK_FIRST = "사규 · 지침 — 이번 주 첫 보고다. lane.md 「사규 · 지침」대로 지난 7일 시행된 것을 본다"
RUN_DOING, RUN_WAITING = "하는 중", "기다림"     # 일의 끝이 아직 없을 때 — 판이 돈다 · 판이 맺었는데 그 일의 칸이 없다
FIRST_MAX = 80                                 # 일마다 댈 결과 첫 줄의 길이
CAND_HEAD = ("메일로 끝난 것으로 볼 일의 후보 — 업무 파악이 지난 보고 뒤로 「끝난 일」에 옮긴 일이다. 번호마다 끝이 메일로 분명한지 가린다 — "
             "lane.md 「업무 파악이 닫은 일」:")
CAND_NO_BASE = ("메일로 끝난 것으로 볼 일의 후보 — 지난 보고({name}) 지을 때의 「끝난 일」 기준이 기록에 없다. lane.md 「업무 파악이 닫은 일」대로 "
                "업무 파일 「끝난 일」 가운데 지난 보고에 선 일을 직접 가린다")
CAND_UNREAD = ("메일로 끝난 것으로 볼 일의 후보 — 지난 보고 글({name})을 못 읽었다({exc}). 후보를 짓지 못했다 — lane.md 「업무 파악이 닫은 일」대로 "
               "업무 파일 「끝난 일」 가운데 지난 보고에 선 일을 직접 가린다")
BULLET = re.compile(r"^\s*[-*+]\s+")            # 업무 파일 「끝난 일」 줄의 낱머리 — 후보 줄에 대고 나면 한 번 더 선다


def report_lines(folder: pathlib.Path, quiet: list[str], back: list[str], wait: list[str]) -> list[str]:
    """보고가 읽을 무리 — 맞춤, 그 주 첫 보고면 사규 · 지침을 볼 차례, 메일로 끝난 것으로 볼 일의 후보, 지난 보고 뒤의 「일정에 넣기」, 지난
    보고 뒤의 맡긴 일. 없는 무리는 안 선다."""
    made = latest_made(folder)
    return (summary(quiet, back, wait) + week_first(made) + closed_candidates(folder)
            + since_lines(folder, made, puts_since, put_words, PUT_UNREAD, R.LEDGER_FILE)
            + since_lines(folder, made, runs_since, run_words, RUN_UNREAD, R.RUNS_FILE))


def closed_candidates(folder: pathlib.Path) -> list[str]:
    """메일로 끝난 것으로 볼 일의 후보 — 지난 보고 글에 링크로 선 메일 번호 가운데, 그 보고가 지어질 때 이미 「끝난 일」에 든 번호를 빼고
    사용자가 끝났다고 하지 않은 번호(업무 파악이 지난 보고 뒤로 옮긴 것). 후보마다 메일 번호와 업무 파일 「끝난 일」의 줄을 댄다. 기준이
    기록에 없거나 지난 보고 글을 못 읽으면 그 한 줄만 선다 — 모델이 업무 파일에서 직접 가린다. 없는 무리는 안 선다."""
    briefs = kept_briefs(folder) if folder.is_dir() else []
    if not briefs:
        return []
    latest = briefs[-1]
    try:
        base = R.read_closed(folder).get(latest.name)
    except R.Unreadable:
        return [CAND_NO_BASE.format(name=latest.name)]
    if base is None:
        return [CAND_NO_BASE.format(name=latest.name)]
    try:
        text = (S.read_bytes(latest) or b"").decode("utf-8", errors="replace")
    except S.Unreadable as exc:
        return [CAND_UNREAD.format(name=latest.name, exc=exc)]
    rows = F.closed_rows(folder)
    linked, done = set(mails_in(text)), section_keys(text, DONE_SECTION)
    fresh = set(rows) - set(base)
    cands = [u for u in rows if u in linked and u in fresh and u not in done]
    if not cands:
        return []
    return [CAND_HEAD] + [f"- 메일 번호 {u} — {BULLET.sub('', rows[u], count=1)}" for u in cands]


def week_first(made: dt.datetime | None) -> list[str]:
    """이 보고가 그 주(월요일에 시작하는 주 · 보고 글 이름과 같은 이 PC 의 시각) 첫 보고인가 — 가장 늦은 보고 글이 지난주 이전에 지어졌거나 없으면 그 차례의 한 줄."""
    week = T.local_now().isocalendar()[:2]
    return [] if made is not None and made.isocalendar()[:2] == week else [WEEK_FIRST]


def latest_made(folder: pathlib.Path) -> dt.datetime | None:
    """가장 늦은 보고 글을 지은 때(이 PC 의 시각 — 그 이름이 든다) — 보고 글이 없으면 None."""
    briefs = kept_briefs(folder) if folder.is_dir() else []
    return made_of(briefs[-1].name) if briefs else None


def summary(quiet: list[str], back: list[str], wait: list[str]) -> list[str]:
    """보고를 짓는 쪽이 읽을 맞춤 — 보고에서 빼는 것 · 돌아온 것 · 미룬 것(없는 무리는 안 선다). 머리는 무리의 뜻만 댄다 — 무리마다 무엇을
    하나는 lane.md 「읽는다」의 「창의 표시부터」가 든다."""
    out: list[str] = []
    if quiet:
        out += ["보고에서 빼는 것 — 사용자가 정하신 갈래의 보기다:", *quiet]
    if back:
        out += ["돌아온 것 — 「내일 다시」 하신 일이 돌아오는 날이 와 돌아왔다:", *back]
    if wait:
        out += ["미룬 것 — 「내일 다시」 하신 일로, 돌아오는 날이 아직 안 왔다:", *wait]
    return out


def since_lines(folder: pathlib.Path, made: dt.datetime | None, since: Callable[..., list], words: Callable[[list], list[str]], unread: str,
                file: str) -> list[str]:
    """지난 보고(`made`) 뒤 창에서 누르신 것(「일정에 넣기」 · 맡긴 일)의 끝 — 그 기록 파일(`file`)에서 그 뒤의 것(`since`)을 읽어 말로(`words`).
    보고 글이 없으면 빈 목록, 기록을 못 읽으면 그렇다는 한 줄(`unread`)."""
    if made is None:
        return []
    try:
        rows = since(folder, made)
    except R.Unreadable as exc:
        return [unread.format(path=folder / file, exc=exc)]
    return words(rows)


# ── 「일정에 넣기」 ─────────────────────────────────────────────────────────


def puts_since(folder: pathlib.Path, made: dt.datetime) -> list[dict]:
    """넣은 누름의 기록 가운데 `made` 뒤의 것 — 맺은 때 차례. 이름의 때는 이 PC 의 시각이라 기록과 같은 서울 꼴로 바꿔 견준다."""
    since = T.stamp(made.astimezone().astimezone(SEOUL))
    ledger = R.read_ledger(folder)
    return sorted((v for v in ledger.values() if isinstance(v, dict) and str(v.get("at", "")) >= since), key=lambda v: str(v.get("at", "")))


def put_words(rows: list[dict]) -> list[str]:
    """누름마다 「제목」 시각 — 끝의 말. 없으면 빈 목록."""
    if not rows:
        return []
    return [PUT_HEAD] + [f"- 「{v.get('title', '')}」 {v.get('start', '')} — {PUT_WORDS.get(str(v.get('state')), str(v.get('state')))}" for v in rows]


# ── 맡긴 일 ────────────────────────────────────────────────────────────────

def runs_since(folder: pathlib.Path, made: dt.datetime) -> list[tuple[str, str, str]]:
    """맡긴 일의 기록 가운데 `made` 뒤에 맡은 누름의 일마다 (이름, 끝의 상태, 결과 첫 줄) — 같은 일은 가장 늦은 누름의 끝 하나. 끝이 아직
    없으면 판이 도는 동안은 「하는 중」. 결과가 값뿐이면(회의실 따위) 그 값이 무엇을 했나를 첫 줄로 댄다."""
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
            state = got.get("state") or (RUN_DOING if R.live(v) else "")
            facts = " · ".join(f"{f[0]} {f[1]}" for f in got.get("facts") or [] if isinstance(f, list) and len(f) == 2)
            rows.append((name, state, " ".join(str(got.get("said") or facts).split())[:FIRST_MAX]))
    return rows


def run_words(rows: list[tuple[str, str, str]]) -> list[str]:
    """일마다 「이름 — 끝 · 결과 첫 줄」. 없으면 빈 목록."""
    if not rows:
        return []
    return [RUN_HEAD] + [f"- {name} — {RUN_WORDS.get(state, state or RUN_WAITING)}" + (f" · {first}" if first else "") for name, state, first in rows]
