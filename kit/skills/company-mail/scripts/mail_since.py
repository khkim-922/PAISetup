"""`list --since` 를 든다 — 그 시각부터 온 메일을 받은편지함 · 모든 폴더 · 보낸편지함에 걸쳐 한 목록으로 세우고, 그 시각까지 다 봤나와 못 내려간 상자, 이어 볼 자리를 끝 줄에 댄다."""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from typing import NamedTuple

from answer_page import OUT_BYTES, TAIL_BYTES, fit_lines
from mail_facts import PLACE_SENT
from mail_find import AllMail, user_folder
from mail_sweep import SweepBox, folder_boxes, received_boxes, sender_step, sieve, sieve_word, sweep_boxes
from mail_words import entry_line, fill_note, mail_row, sent_to, status_tail, unfilled_of
from people_words import LAST_FIND


def since_boxes(args, box) -> list[SweepBox]:
    """--since 가 훑을 상자(``SweepBox``). 상자를 안 고르면
    받은편지함 · 쓰는 사람이 지은 폴더 모두 · 보낸편지함이고, ``--folder`` · ``--sent`` 는 그 상자 하나다. 휴지통 · 임시보관함은
    온 메일 · 보낸 메일의 자리가 아니라 안 훑는다. 폴더는 폴더 보기가 든다 — 모든편지함의 폴더 열은 폴더의 진본이 아니다."""
    if args.folder:
        return folder_boxes(box, [user_folder(box, args.folder)])
    sent = SweepBox("보낸편지함", lambda n, s: box.list_sent(count=n, start=s), "--sent", PLACE_SENT)
    return [sent] if args.sent else [*received_boxes(box), sent]


def every_box(args) -> bool:
    """상자를 안 골랐나 — 받은편지함 · 폴더 · 보낸편지함을 다 훑는 판이다."""
    return not (args.folder or args.sent)


def sweep_since(boxes: list[SweepBox], filled: AllMail, inbox, since: str, *, every: bool) -> tuple[list, list, set, bool]:
    """상자들을 그 시각까지 함께 훑고, 상자를 안 골랐으면(``every``) 모든편지함(``filled``)도 그 시각까지 곁에서 받는다 — ``sweep_boxes`` 의
    셋에 모든편지함이 그 시각에 닿았나를 더해 낸다."""
    with ThreadPoolExecutor(inbox.ORG_WORKERS) as pool:
        spine = pool.submit(filled.reach_date, since) if every else None
        swept, rows, walked = sweep_boxes([b.fetch for b in boxes], lambda e: e.date >= since,
                                          lambda e: bool(e.date) and e.date < since, pool)
        return swept, rows, walked, spine.result() if spine else False


def since_line(e, inbox) -> str:
    """--since 목록의 한 줄 — 받은 메일은 ``entry_line`` 에 든 자리를, 보낸 메일은 「[보냄]」 · 보낸편지함 · 받는 분을 단다."""
    if isinstance(e, inbox.SentEntry):
        return f"[보냄] {e.date} · 보낸편지함 · 받는 분 {sent_to(e)} · {e.subject}{status_tail(e)} · {e.unid}"
    return entry_line(e, where=True)


def list_since(args, box, inbox, since: str, said: str) -> dict:
    """그 시각(``since`` · 그 시각 포함)부터 온 메일을 받은편지함 · 폴더 · 보낸편지함에 걸쳐 새것부터 한 목록으로 낸다 — 줄은
    답의 크기(``OUT_BYTES``)와 ``--count`` 안에서 ``--start`` 째부터, 남으면 다음 ``--start`` 를 댄다. 읽음이 그대로다.
    ``SWEEP_SCAN`` 줄을 받고도 그 시각에 못 닿은 상자는 끝 줄이 「못 내려갔다」로 댄다 — 그 앞을 「없다」로 읽게 두지 않는다.
    상자마다 멈추는 자리와 모든편지함에만 선 메일을 세는 조건은 DESIGN.md 「mail_since.py · list --since」.
    """
    boxes = since_boxes(args, box)
    filled = AllMail(box)
    swept, rows, walked, spine_reached = sweep_since(boxes, filled, inbox, since, every=every_box(args))
    rows = filled_newest(rows, filled, inbox)
    shown = since_shown(args, rows, said, inbox)
    start = max(1, args.start)
    lines = [since_line(e, inbox) for e in shown[start - 1:]]
    printed = fit_lines(lines, args.count, OUT_BYTES - TAIL_BYTES)
    for line in lines[:printed]:
        print(line)
    t = since_tally(args, boxes, swept, rows, shown, said, filled, spine_reached, walked, since, inbox, start, printed)
    word_since_tail(t, since)
    if said and not t.shown:
        print("— " + sender_step(args))
    return since_fields(t, shown[start - 1:start - 1 + printed], filled)


class SinceTally(NamedTuple):
    """그 시각부터의 목록 끝 줄이 말할 셈."""
    every: bool        # 상자를 안 골랐다(받은편지함 · 폴더 · 보낸편지함 모두)
    scope: str         # 훑은 자리의 말 — 상자를 고르면 그 상자 이름
    total: int         # 거르기 전 메일 수
    what: str          # 거른 것의 말 — 안 걸렀으면 빈 글자
    shown: int         # 거른 뒤 메일 수
    places: dict       # 자리(받은편지함 · 폴더 · 보낸편지함) → 거른 뒤 수
    unread: int        # 거른 뒤 안 읽음 수
    newest: tuple      # 가장 늦은 메일 (때, 번호) — 없으면 빈 짝
    stuck: tuple       # 그 시각까지 못 내려간 상자 (상자 ``SweepBox``, 훑은 수)
    lonely: tuple      # 모든편지함에만 있는 메일 (수, 가장 새것의 번호) — 안 셌거나 없으면 빈 짝
    fill: str          # 폴더 줄을 못 채운 수의 말(``fill_note``)
    start: int         # 보인 첫 줄의 차례(1 부터)
    printed: int       # 보인 줄 수
    left: int          # 더 옛 메일로 남은 수
    next_start: int | None   # 남은 줄을 이어 볼 --start — 다 보였으면 None


def filled_newest(rows: list, filled, inbox) -> list:
    """합친 줄 가운데 받은 메일의 폴더 줄을 모든편지함에서 채워(``AllMail.fill``) 새것부터 세운다 — 보낸 메일 줄은 그대로다."""
    by_unid = {e.unid: e for e in filled.fill([e for e in rows if not isinstance(e, inbox.SentEntry)])}
    return sorted((by_unid.get(e.unid, e) for e in rows), key=lambda e: e.date, reverse=True)


def since_shown(args, rows: list, said: str, inbox) -> list:
    """--unread · --from 으로 거른 줄 — 보낸 메일의 사람 칸은 받는 분이라 받은 메일만 거른다. 안 거르면 그대로다."""
    if not (args.unread or said):
        return rows
    keep = sieve(args, said)
    return [e for e in rows if not isinstance(e, inbox.SentEntry) and keep(e)]


def since_tally(args, boxes, swept, rows, shown, said: str, filled, spine_reached: bool, walked: set, since: str, inbox,
                start: int, printed: int) -> SinceTally:
    """그 시각부터의 목록 끝 줄이 말할 셈(``SinceTally``) — 자리별 수 · 못 내려간 상자 · 모든편지함에만 있는 메일(상자를 안 골랐고 상자가
    다 닿았고 모든편지함도 그 시각까지 받았을 때만 센다) · ``start`` 째부터 ``printed`` 줄을 보인 뒤 남은 수와 이어 볼 자리."""
    every = every_box(args)
    places = {"받은편지함": 0, "폴더": 0, "보낸편지함": 0}
    for e in shown:
        places["보낸편지함" if isinstance(e, inbox.SentEntry) else "폴더" if e.folder else "받은편지함"] += 1
    stuck = tuple((b, seen) for b, (_, seen, reached) in zip(boxes, swept) if not reached)
    lonely = ()
    if every and not stuck and spine_reached and not filled.absent:
        alone = [m for m in filled.marks.values() if m.date >= since and m.unid.upper() not in walked]
        lonely = (len(alone), alone[0].unid) if alone else ()
    return SinceTally(
        every=every, scope=f"받은편지함 · 폴더 {len(boxes) - 2}개 · 보낸편지함" if every else boxes[0].where, total=len(rows),
        what=sieve_word(args, said),
        shown=len(shown), places=places, unread=sum(getattr(e, "unread", False) for e in shown),
        newest=(rows[0].date, rows[0].unid) if rows else (), stuck=stuck, lonely=lonely, fill=fill_note(filled),
        start=start, printed=printed, left=(left := len(shown) - (start - 1) - printed), next_start=start + printed if left > 0 else None)


def word_since_tail(t: SinceTally, since: str) -> None:
    """그 시각부터의 목록 끝 줄들을 말한다 — 머리(수 · 자리별 · 가장 늦은 메일) · 못 내려간 자리나 다 봤다 · 못 채운 수 · 보낸 메일의
    받는 분 · 남은 줄과 다음 ``--start``."""
    split = " · ".join(f"{k} {n}" for k, n in t.places.items()) + f" · 안 읽음 {t.unread}" if t.every else t.scope
    head = f"— {since} 부터의 메일 " + (f"{t.total}통 가운데 {t.what} " if t.what else "") + f"{t.shown}통"
    if t.shown or not t.every:
        head += f"({split})"
    if t.newest:
        head += f" · 가장 늦은 메일 {t.newest[0]} · {t.newest[1]}"
    elif not t.stuck:
        head += " · 그 시각부터 메일이 없다"
    print(head)
    if t.stuck:
        cut = " · ".join(f"{b.where} 새것 {seen}통까지만 봤다(" + " ".join(x for x in ("list", b.resume, f"--start {seen + 1}") if x)
                         + " 로 잇는다)" for b, seen in t.stuck)
        print(f"— ⚠ 그 시각까지 못 내려간 자리가 있다 — {cut} · 그 앞은 안 봤다(그 사이 메일이 없다는 뜻이 아니다)")
    else:
        notes = [f"{t.scope} — 그 시각까지 다 봤다"]
        if t.lonely:
            notes.append(f"모든편지함에만 있는 {t.lonely[0]}통은 안 냈다(받은편지함 · 폴더 · 보낸편지함 보기에 없다 — "
                         f"휴지통 · 임시보관함이나 어느 폴더에도 안 든 메일일 수 있다 · 가장 새것 {t.lonely[1]})")
        print("— " + " · ".join(notes))
    if t.fill:
        print(f"— {t.fill}")
    if t.places["보낸편지함"]:
        print("— 보낸 메일의 받는 분은 첫 사람만이다 — 받는 사람 · 참조 · 숨은참조 모두는 read <unid> · " + LAST_FIND.format(unid="<unid>"))
    if t.next_start is not None:
        print(f"— {t.start}–{t.start + t.printed - 1}번째를 보였다 · 더 옛 메일 {t.left}통이 남았다 — 다음: 같은 명령에 --start {t.next_start}")


def since_fields(t: SinceTally, rows: list, filled) -> dict:
    """그 시각부터의 목록이 --json 에 싣는 칸 — 셈(``SinceTally``)과 보인 줄(``rows``) 그대로."""
    return {"mails": [mail_row(e) for e in rows], "total": t.total, "shown": t.shown,
            "newest": {"date": t.newest[0], "unid": t.newest[1]} if t.newest else None,
            "stuck": [{"place": b.place, "folder": b.folder, "seen": seen, "resume": b.resume} for b, seen in t.stuck],
            "lonely": {"count": t.lonely[0], "unid": t.lonely[1]} if t.lonely else None, "unfilled": unfilled_of(filled),
            "next_start": t.next_start}
