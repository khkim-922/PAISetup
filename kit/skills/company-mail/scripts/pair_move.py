"""메일의 자리를 바꾸는 짝 셋(옮기기 · 휴지통으로 · 되살리기)의 말과 걸음을 든다 — 옮길 메일을 다 보이고, 되살린 메일이 받은편지함 밖으로 돌아왔으면 그 메일을 댄다."""

from __future__ import annotations

import argparse
from typing import NamedTuple

import inbox as INBOX
from mail_args import SCAN_HELP, check_unid_args
from mail_facts import MOVE_INBOX_FLAG, MOVE_TO_FLAG
from mail_find import DEEP_PAGE, DEFAULT_SCAN, TRASH_WORD, find_mails, unid_shape, user_folder
from mail_stop import EXIT_CONFIG, Stop
from mail_words import pair_row, spot, who_sent

RESTORE_NOTE = ("받은 메일은 받은편지함으로 읽음 표시 그대로 돌아오고, 임시보관함 메일은 임시보관함으로 돌아온다. 보낸편지함 · 폴더에 있던 메일이 어디로"
                " 돌아오는지는 아직 안 쟀다 — 되살린 뒤 받은편지함에 없으면 그렇게 알린다.")
RESTORE_ELSEWHERE = ("! {n}통은 받은편지함에 없다 — 임시보관함 메일이면 임시보관함으로 돌아왔다. 보낸편지함 · 폴더 메일의"
                     " 되살린 자리는 아직 안 쟀으니 웹메일에서 본다:")


class MovePlan(NamedTuple):
    """옮기기의 계획 — 받을 폴더 경로(빈 글자면 받은편지함)와 옮길 메일들."""
    to: str
    mails: list


def move_plan(args, box, inbox) -> MovePlan:
    """옮기기의 계획 — 받을 폴더가 지금 있나(``user_folder`` — 받은편지함이면 안 본다)를 먼저 묻고 메일들을 찾는다(``find_mails``)."""
    to = "" if args.inbox else args.to
    if to:
        user_folder(box, to)
    return MovePlan(to, find_mails(box, inbox, args.unids, None, args.scan))


def move_parts(plan: MovePlan) -> tuple:
    """옮기기의 확인 열쇠 재료 — 받을 자리와 메일마다의 (unid, 지금 자리)."""
    return ("move", plan.to, [(e.unid.upper(), e.folder) for e in plan.mails])


def move_shown(plan: MovePlan, settled: bool) -> list[str]:
    """옮기기의 미리 보기 줄 — 머리와 메일마다 한 줄."""
    head = f"옮길 메일 {len(plan.mails)}통 → {plan.to or '받은편지함'} — 아직 안 옮겼다(읽음 표시는 그대로 남는다)"
    return [head, *(pair_row(e) for e in plan.mails)]


def move_change(box, inbox, args, plan: MovePlan) -> None:
    """메일들을 옮긴다 — 메일함 손이 다시 봐서 다 들었나를 본다."""
    box.move_mails([e.unid for e in plan.mails], plan.to)


def move_fields(plan: MovePlan) -> dict:
    """옮기기 미리 보기의 칸 — 받을 폴더(``to`` — 받은편지함이면 빈 글자)와 메일마다 번호 · 지금 자리(``mails``)."""
    return {"to": plan.to, "mails": [spot(e) for e in plan.mails]}


def mails_fields(mails: list) -> dict:
    """휴지통 · 되살리기 미리 보기의 칸 — 메일마다 번호 · 지금 자리(``mails``)."""
    return {"mails": [spot(e) for e in mails]}


def move_done(plan: MovePlan, _, key: str) -> list[str]:
    """옮긴 「됐다」 줄."""
    return [f"옮겼다: {len(plan.mails)}통 → {plan.to or '받은편지함'} (다시 봐서 다 들었다) · 열쇠 {key}"]


def trash_plan(args, box, inbox) -> list:
    """휴지통으로 보내기의 계획 — 보낼 메일들(``find_mails``)."""
    return find_mails(box, inbox, args.unids, None, args.scan)


def trash_parts(mails: list) -> tuple:
    """휴지통으로 보내기의 확인 열쇠 재료 — 메일마다의 (unid, 지금 자리)."""
    return ("trash", [(e.unid.upper(), e.folder) for e in mails])


def trash_shown(mails: list, settled: bool) -> list[str]:
    """휴지통으로 보내기의 미리 보기 줄 — 머리와 메일마다 한 줄."""
    head = f"휴지통으로 보낼 메일 {len(mails)}통 — 아직 안 보냈다(읽음 표시는 그대로 남고, preview-restore 로 되살릴 수 있다)"
    return [head, *(pair_row(e) for e in mails)]


def trash_change(box, inbox, args, mails: list) -> None:
    """메일들을 휴지통으로 보낸다 — 메일함 손이 다시 봐서 다 들었나를 본다."""
    box.trash_mails([e.unid for e in mails])


def trash_done(mails: list, _, key: str) -> list[str]:
    """휴지통으로 보낸 「됐다」 줄."""
    return [f"휴지통으로 보냈다: {len(mails)}통 (다시 봐서 다 들었다) — 되살리려면 preview-restore · 열쇠 {key}"]


def restore_plan(args, box, inbox) -> list:
    """되살리기의 계획 — 휴지통에서 그 메일들의 줄(Entry)을 준 차례대로 찾는다 — 다 찾거나 보기가 끝날 때까지 ``DEEP_PAGE`` 줄씩. 하나라도 없으면 Stop."""
    wanted = [u.strip().upper() for u in args.unids]
    for unid in wanted:
        unid_shape(unid)
    left, got = set(wanted), {}
    for rows in INBOX.Pages(lambda n, s: box.list_trash(count=n, start=s), 1, lambda seen: DEEP_PAGE if left else 0):
        for e in rows:
            if e.unid.upper() in left:
                left.discard(e.unid.upper())
                got[e.unid.upper()] = e
    if left:
        raise Stop(EXIT_CONFIG, f"{TRASH_WORD}에 없는 메일이다: {', '.join(sorted(left))} — search --in trash 로 찾는다")
    return [got[u] for u in wanted]


def restore_parts(mails: list) -> tuple:
    """되살리기의 확인 열쇠 재료 — 메일들의 unid."""
    return ("restore", [e.unid.upper() for e in mails])


def restore_shown(mails: list, settled: bool) -> list[str]:
    """되살리기의 미리 보기 줄 — 머리 · 메일마다 한 줄 · 돌아올 자리의 알림."""
    return [f"{TRASH_WORD}에서 되살릴 메일 {len(mails)}통 — 아직 안 되살렸다", *(pair_row(e, where=False) for e in mails), RESTORE_NOTE]


def restore_change(box, inbox, args, mails: list) -> set:
    """메일들을 되살린다 — 받은편지함이 아닌 자리로 돌아온 메일의 unid(대문자)들. 휴지통에서 다 빠졌나는 메일함 손이 다시 본다."""
    return {u.upper() for u in box.restore_mails([e.unid for e in mails])}


def restore_got(mails: list, elsewhere: set) -> dict:
    """되살린 뒤의 칸 — 받은편지함이 아닌 자리로 돌아온 메일의 번호(``elsewhere`` — 준 차례대로)."""
    return {"elsewhere": [e.unid.upper() for e in mails if e.unid.upper() in elsewhere]}


def restore_done(mails: list, elsewhere: set, key: str) -> list[str]:
    """되살린 「됐다」 줄 — 받은편지함에 든 수, 다른 자리로 돌아온 메일이 있으면 그 알림과 메일마다 한 줄."""
    lines = [f"되살렸다: {len(mails)}통 (다시 봐서 {TRASH_WORD}에서 다 빠졌다) — 받은편지함 {len(mails) - len(elsewhere)}통 · 열쇠 {key}"]
    if elsewhere:
        lines.append(RESTORE_ELSEWHERE.format(n=len(elsewhere)))
        lines += [f"  {e.subject} · {who_sent(e)} · {e.unid.upper()}" for e in mails if e.unid.upper() in elsewhere]
    return lines


def move_args(q: argparse.ArgumentParser) -> None:
    """옮기기 짝의 인자 — 메일들 · 받을 폴더나 받은편지함."""
    q.add_argument("unids", nargs="+", help="옮길 메일의 unid")
    q.set_defaults(check=check_unid_args)
    way = q.add_mutually_exclusive_group(required=True)
    way.add_argument(MOVE_TO_FLAG, help="받을 폴더 경로")
    way.add_argument(MOVE_INBOX_FLAG, action="store_true", help="받은편지함으로")
    q.add_argument("--scan", type=int, default=DEFAULT_SCAN, help=SCAN_HELP)


def trash_args(q: argparse.ArgumentParser) -> None:
    """휴지통 짝의 인자 — 메일들."""
    q.add_argument("unids", nargs="+", help="휴지통으로 보낼 메일의 unid")
    q.set_defaults(check=check_unid_args)
    q.add_argument("--scan", type=int, default=DEFAULT_SCAN, help=SCAN_HELP)


def restore_args(q: argparse.ArgumentParser) -> None:
    """되살리기 짝의 인자 — 휴지통의 메일들."""
    q.add_argument("unids", nargs="+", help="휴지통에서 되살릴 메일의 unid")
    q.set_defaults(check=check_unid_args)
