"""보고 창을 그리기 직전에 보고 글을 마무리한다 — 지난 보고의 「끝났다고 하신 것」을 잇고, 회사 쪽 사실에 대어 고치고, 넣으실 약속마다 일정을 미리 보아 「그 시각은 비어 있습니다」 · 「겹치는 일정」을 적고 넣기 단추가 설 열쇠를 단다. 창을 여는
`window.py` 가 부르고, 창과 남는 보고 글이 마무리한 이 글 하나에서 선다. 차례 — 지난 글의 기록 절을 잇는다 · 회사 쪽 사실에 대어 고친다(`unattended/settle.py`) · 「일정 넣기」 줄에 열쇠를 단다 · 「끝난 일」 기준을 남긴다.
무엇을 지키고 왜 그런가는 `references/DESIGN-report.md` 「보고 글을 마무리한다」가 든다."""

from __future__ import annotations

import datetime as dt
import pathlib
import re
import tempfile

from brief_cards import fact_of
# 업무 파일과 그 「끝난 일」 절 — 주인은 스킬 mailbox-work(파일 이름은 `secretary_base`, 절 이름은 `work_facts` — 둘 다 게이트가 원본에서 베낀 사본)
from secretary_base import WORK_FILE
from work_facts import DONE as WORK_DONE
from brief_files import kept_briefs, text_name
from brief_inline import UNID_HEX, first_unid, plain
from brief_put import KEY_MARK, PUT_KEY, PUT_SPLIT, Put
from brief_sheet import CHECK
from brief_sections import DONE_SECTION, NONE_ROW, REOPEN_SECTION, fold, section_rows, section_span
from brief_tasks import put_in
from brief_text import LETTER, SUB
from call_hand import UNATTENDED, answer_of, run_unattended
from put_press import run_calendar
import records as R
import store as S

NOW_FREE = "그 시각은 비어 있습니다"
NOW_UNREAD = "그 시각에 겹치는 일정은 안 보이지만, 시각을 못 읽은 일정이 있어 비었는지는 모릅니다"
NOW_CLASH = "그 시각에 겹치는 일정 — {clash}"
NOW_ALREADY = "같은 일정이 이미 있어 넣지 않습니다"
NOW_UNSEEN = "일정을 확인하지 못해 이 창에서는 넣지 않습니다 — 대화에서 「그 약속 넣어 줘」 하시면 넣습니다"


SETTLE = "settle.py"                            # 보고 글을 회사 쪽 사실에 대는 손 — `unattended/` 에 산다
SETTLE_TIMEOUT_S = 300                         # 보고 글을 회사 쪽 사실에 대 보기를 기다리는 시한(초) — 새 일은 첫 1분에만 시작하고, 넣기 하나가 가장 오래 걸려도(`put_press.CALENDAR_TIMEOUT_S`) 안에 끝난다
SETTLE_LOST = "경고: 보고를 회사 쪽 사실에 대 보지 못했다 — 저절로 넣은 약속이 있을 수 있으니 `chores.py --dir <사용자 폴더> show` 로 보고, 있으면 글 첫머리에 적어 다시 짓는다"


def settled(text: str, folder: pathlib.Path) -> tuple[str, list[str]]:
    """보고 글을 회사 쪽 사실에 대어 마무리한 글과 모델에게 할 말들(`unattended/settle.py`). 그 손이 없거나 멈췄으면 받은 글 그대로다."""
    if not (UNATTENDED / SETTLE).is_file() or not folder.is_dir():
        return text, []
    fd, name = tempfile.mkstemp(prefix="brief-text-", suffix=".md")
    try:
        with open(fd, "wb") as f:
            f.write(text.encode("utf-8"))
        code, out = run_unattended(folder, [SETTLE, "--text", name], SETTLE_TIMEOUT_S)
    finally:
        pathlib.Path(name).unlink(missing_ok=True)
    got = answer_of(out.encode("utf-8")) if code == 0 else {}
    return (got["text"], list(got["warnings"])) if isinstance(got.get("text"), str) else (text, [SETTLE_LOST])


def finish(text: str, folder: pathlib.Path, made: dt.datetime, preview=run_calendar, settle=settled) -> tuple[str, list[str]]:
    """모델이 쓴 보고 글 → (마무리한 글, 끝 줄 앞에 낼 경고). `made` — 이 글이 지을 보고 글의 지은 때. `preview` 는 일정 손을, `settle` 은 회사
    쪽과 대 보는 손을 부르는 손(시험이 갈아 끼운다). 지난 보고 글을 못 읽으면 `Unread`."""
    try:
        closed, missed = set(closed_rows(folder)), None
    except S.Unreadable as exc:
        closed, missed = set(), exc                # 못 읽었다고 사용자의 말씀을 버리지 않는다 — 다 잇는다
    text = carry(text, folder, closed)
    text, warned = settle(text, folder)
    text, last = stamp_puts(text, preview)
    return text, warned + last + record_closed(folder, made, closed, missed)


# ── 기록 절 ───────────────────────────────────────────────────────────────

class Unread(Exception):
    """지난 보고 글이 있는데 못 읽었다 — 기록 절을 잇지 못한 새 글이 가장 늦은 글이 되면 사용자의 말씀이 사라진다. 창을 짓지 않는다."""


def carry(text: str, folder: pathlib.Path, closed: set[str]) -> str:
    """지난 보고 글의 기록 절 둘을 새 글에 잇는다 — 새 글에 이미 든 줄(같은 첫 메일 번호 · 번호가 없으면 같은 글)은 다시 안 넣는다. 「끝났다고 하신
    것」의 줄은 업무 파일의 「끝난 일」(`closed`)에 옮겨진 뒤에는 잇지 않고, 줄이 없어도 절은 「없음」으로 세운다 — 다음 보고 · 업무 파악 · 거두는
    손이 그 절을 찾는다. 지난 글을 못 읽으면 `Unread`."""
    briefs = kept_briefs(folder)
    prev = ""
    if briefs:
        try:
            prev = (S.read_bytes(briefs[-1]) or b"").decode("utf-8", errors="replace")
        except S.Unreadable as exc:
            raise Unread(f"{briefs[-1].name}: {exc}") from exc
    for name in (DONE_SECTION, REOPEN_SECTION):
        keys = {first_unid(r) or r.strip() for r in section_rows(text, name)}
        rows = [r for r in section_rows(prev, name) if (first_unid(r) or r.strip()) not in keys]
        text = fold(text, name, [r for r in rows if (first_unid(r) or "").upper() not in closed] if name == DONE_SECTION else rows)
    if section_span(text.split("\n"), DONE_SECTION)[0] is None:
        text = fold(text, DONE_SECTION, [NONE_ROW])   # 절이 없으면 끝에 세우는 꼴은 `fold` 한 자리가 든다
    return text


def closed_rows(folder: pathlib.Path) -> dict[str, str]:
    """업무 파일 「끝난 일」 절에 든 메일 번호(큰 글자) → 그 번호가 선 줄 — 줄에 번호가 여럿이면 다 선고, 한 번호가 여러 줄에 있으면 처음 선
    줄. 파일이 없으면 빈 것 · 못 읽었으면 `S.Unreadable`(「끝난 일이 없다」가 아니다)."""
    raw = S.read_bytes(folder / WORK_FILE)
    rows = section_rows((raw or b"").decode("utf-8-sig", errors="replace"), WORK_DONE)
    out: dict[str, str] = {}
    for row in rows:
        for unid in re.findall(UNID_HEX, row):
            out.setdefault(unid.upper(), row)
    return out


def record_closed(folder: pathlib.Path, made: dt.datetime, closed: set[str], missed: S.Unreadable | None) -> list[str]:
    """이 글이 지을 보고 글의 이름으로 「끝난 일」 기준을 남긴다 — 다음 보고의 후보(`report_reads`)가 거기서 뺀다. 업무 파일을 못 읽었거나(`missed`) 못
    적으면 안 남기고 경고 한 줄 — 빈 기준을 남기면 전에 끝난 일이 다 새로 끝난 일로 선다."""
    failed: Exception | None = missed
    if not missed:
        try:
            R.write_closed(folder, text_name(made), closed)
        except OSError as exc:
            failed = exc
    return [f"경고: 「끝난 일」 기준을 못 남겼다({failed}) — 다음 보고의 후보는 업무 파일에서 직접 가린다"] if failed else []


# ── 「일정 넣기」의 열쇠 ─────────────────────────────────────────────────────

UNSEEN_WARN = ("경고: 「{field}」 「{title}」의 일정을 미리 보지 못해 넣기 단추를 안 달았다(일정 손 종료 {code}) — 대화에서 넣을 수 있다고 "
               "카드에 적었다")
READY, ALREADY, UNSEEN = "ready", "already", "unseen"   # 미리 보기 한 번의 끝 — 열쇠를 받았다 · 같은 일정이 이미 있다 · 못 받았다


def stamp_puts(text: str, preview) -> tuple[str, list[str]]:
    """열쇠 없는 「일정 넣기」 줄마다 미리 보기를 한 번 불러 열쇠를 달고 그 시각의 지금을 그 줄 앞에 「확인하실 것:」으로 넣는다. 열쇠가 이미 있는 줄은
    그대로 둔다. 줄마다 미리 보기 → 그 줄 고치기 → 앞 판의 줄 걷기 → 새 줄 넣기의 차례다."""
    rows, warns = text.split("\n"), []
    i = 0
    while i < len(rows):
        put, field = put_row(rows[i])
        if put is None or put.key:
            i += 1
            continue
        code, answer = preview(put, True)
        state, key = preview_end(code, answer)
        rows[i] = keyed_row(rows[i], key) if state == READY else rows[i]
        warns += [UNSEEN_WARN.format(field=field, title=put.title, code=code)] if state == UNSEEN else []
        i -= drop_points(rows, i)                  # 앞서 마무리한 글을 다시 받았으면 그때 넣은 줄을 걷는다 — 지금 판의 줄 하나만 선다
        rows.insert(i, sub_row(rows[i], f"{CHECK}: {point_words(state, answer)}"))
        i += 2
    return "\n".join(rows), warns


def preview_end(code: int | None, answer: dict) -> tuple[str, str]:
    """미리 보기 한 번의 끝 — (READY · ALREADY · UNSEEN, 받은 열쇠). 꼴에 맞는 열쇠를 「ready」로 받은 것만 READY 다."""
    key = str(answer.get("key") or "") if code == 0 else ""
    if key and answer.get("state") == "ready" and PUT_KEY.match(key):
        return READY, key
    if code == 0 and answer.get("state") == "already":
        return ALREADY, ""
    return UNSEEN, ""


def keyed_row(row: str, key: str) -> str:
    """「일정 넣기」 줄 끝에 열쇠를 단다 — 값을 「`…`」로 싸 쓴 줄은 열쇠도 그 안에."""
    row = row.rstrip()
    tick = "`" if row.endswith("`") and row.count("`") >= 2 else ""
    return row[:len(row) - len(tick)] + f"{PUT_SPLIT}{KEY_MARK}{key}" + tick


def point_words(state: str, answer: dict) -> str:
    """카드의 「확인하실 것」에 설 그 시각의 말 — 받은 판의 지금 · 이미 있음 · 못 봄."""
    return now_words(answer) if state == READY else NOW_ALREADY if state == ALREADY else NOW_UNSEEN


def sub_row(row: str, words: str) -> str:
    """그 줄과 같은 들여쓰기의 낱낱 한 줄."""
    return row[:len(row) - len(row.lstrip())] + "- " + words


NOW_HEADS = (NOW_FREE, NOW_UNREAD, NOW_CLASH.split("{", 1)[0], NOW_ALREADY, NOW_UNSEEN)


def card_start(rows: list[str], i: int) -> int:
    """줄 `i` 가 든 카드의 첫 낱낱의 자리 — 낱낱과 그 아래 메일의 글을 거슬러 오른다."""
    while i > 0 and (SUB.match(rows[i - 1]) or LETTER.match(rows[i - 1])):
        i -= 1
    return i


def drop_points(rows: list[str], i: int) -> int:
    """「일정 넣기」 줄 `i` 의 카드에서 마무리가 넣은 그 시각의 줄을 걷는다 — 걷은 줄 수(그 줄 앞에 있던 것)."""
    start = card_start(rows, i)
    gone = [j for j in range(start, i) if (m := SUB.match(rows[j])) and m.group(1).strip().removeprefix(f"{CHECK}: ").startswith(NOW_HEADS)]
    for j in reversed(gone):
        del rows[j]
    return len(gone)


def put_row(row: str) -> tuple[Put | None, str]:
    """카드의 낱낱 한 줄이 「일정 넣기」 칸이면 (그 값, 칸 이름) — 아니면 (None, "")."""
    sub = SUB.match(row)
    fact = fact_of(sub[1].strip()) if sub else None
    put = put_in(*fact) if fact else None
    return (put, fact[0]) if put else (None, "")


def now_words(answer: dict) -> str:
    """미리 보기 판의 그 시각 — 겹치는 일정이 없으면 「비어 있습니다」(시각을 못 읽은 일정이 있으면 그렇다고), 있으면 「HH:MM–HH:MM 제목」을 잇는다."""
    clash = [c for c in answer.get("clash") or [] if isinstance(c, dict) and c.get("title")]
    if not clash:
        return NOW_UNREAD if answer.get("unread_rows") else NOW_FREE
    return NOW_CLASH.format(clash=" · ".join(f"{c.get('when') or ''} {plain(str(c['title']))}".strip() for c in clash))
