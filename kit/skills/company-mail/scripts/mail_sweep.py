"""메일함의 상자를 새것부터 훑는 법을 정한다 — 어느 상자를 몇 줄까지 보고 어디서 멈추나, 안 읽음 · 보낸 분으로 줄을 고르는 자, `--since` 의 시각을 읽는 꼴, 어디까지 봤나와 0 통일 때의 다음 걸음을 하는 말. 끝까지 못 본 상자는 「없다」가 아니라 「그 뒤는 안 봤다」로 선다."""

from __future__ import annotations

import datetime
from typing import NamedTuple

import inbox as INBOX
from mail_facts import PLACE_FOLDER, PLACE_INBOX
from mail_find import DEEP_PAGE, AllMail, user_folder
from mail_stop import EXIT_CONFIG, Stop

SWEEP_SCAN = 3000             # list --unread · --from · --since 와 낱말 없는 search 가 보기 하나를 훑는 줄의 상한 — 그 뒤는 안 봤다고 말하고, list 는 --start 로 잇는다
SINCE_PAGE = 200              # list --since 와 낱말 없는 search 가 보기마다 한 번에 받는 줄 — 하루치 새 메일은 상자 하나에 한 장으로 서고, 그 시각까지 이어지면 더 받는다
SINCE_FORMS = ("%Y-%m-%d %H:%M", "%Y-%m-%d %H:%M:%S")   # --since 가 받는 꼴(서울 시각 · 보기의 xdate 와 같은 시계) — 분까지 주면 그 분의 0초부터다


def sweep_rows(fetch, start: int, keep=lambda e: True, limit: int | None = SWEEP_SCAN, *,
               stop=lambda e: False, page: int = DEEP_PAGE) -> tuple[list, int, bool]:
    """보기 하나를 ``start`` 줄부터 ``limit`` 줄까지(None 이면 끝까지) ``page`` 줄씩 받아 ``keep`` 이 고른 줄을 모은다 — ``stop`` 이
    참인 줄이 서면 그 앞에서 멈춘다. 내는 것 — (고른 줄 새것부터, 훑은 줄 수, 끝까지 봤나 — 보기 끝이나 멈출 줄까지).

    ⚠ 빈 쪽이 와야 보기 끝이다 — 덜 찬 쪽은 서버가 한 번에 주는 줄을 잘랐을 수 있다. 서버가 start 를 안 따르거나(쪽의 첫 줄이
    앞 쪽과 같다) ``limit`` 에 닿아 멈춘 것은 끝까지 본 것이 아니다.
    """
    picked = []
    pages = INBOX.Pages(fetch, start, lambda seen: page if limit is None else min(page, limit - seen))
    for rows in pages:
        for e in rows:
            if stop(e):
                return picked, pages.seen, True
            if keep(e):
                picked.append(e)
    return picked, pages.seen, pages.end == pages.EMPTY


def view_fetch(args, box):
    """``--folder`` 가 가리키는 폴더, 없으면 받은편지함의 보기 — ((count, start) → 줄, 사람 말로 그 자리, 폴더 줄을 채운 자리 ·
    받은편지함이면 None). 폴더 줄은 받아 오는 쪽마다 모든편지함에서 채운다(``AllMail``) — 보낸 분으로 거르기 · 세기가 채운 주소로 선다."""
    if args.folder:
        folder = user_folder(box, args.folder)
        filled = AllMail(box)
        return (lambda n, s: filled.fill(box.list_folder(folder, count=n, start=s))), f"폴더 {folder.path}", filled
    return (lambda n, s: box.list(count=n, start=s)), "받은편지함", None


def reach_word(start: int, seen: int, whole: bool) -> str:
    """훑은 범위를 사람 말로 — 끝까지 못 봤으면 그렇게 말한다."""
    span = f"{start}번째부터 " if start > 1 else ""
    return f"{span}끝까지 {seen}통" if whole else f"{span}새것 {seen}통(그 뒤는 안 봤다)"


def sieve(args, said: str):
    """--unread · --from 이 받은 메일 한 줄을 고르는 자 — 보낸 분은 이름 · 영문 이름 · 주소로 본다(폴더 줄의 주소는 모든편지함에서 채운 것)."""
    def keep(e) -> bool:
        return (not args.unread or e.unread) and (not said or said in f"{e.sender.name}\n{e.sender.addr}\n{e.sender.name_eng}".lower())
    return keep


def sieve_word(args, said: str) -> str:
    """--from · --unread 로 거른 것의 말 — 「보낸 분 '…' · 안 읽음」. 안 걸렀으면 빈 글자."""
    return " · ".join(x for x in (f"보낸 분 {args.sender.strip()!r}" if said else "", "안 읽음" if args.unread else "") if x)


def sender_step(args) -> str:
    """보낸 분으로 걸러 0통일 때의 다음 걸음 — 목록은 준 글자만 견주고, 주소록의 영문 이름 · 주소까지 모든 폴더에서 견주는 것은 찾기다."""
    since = f' --since "{args.since}"' if args.since else ""
    return (f"「{args.sender.strip()}」 글자가 그대로 든 보낸 분이 없다는 것이지 그분의 메일이 없다는 뜻이 아니다(보낸 분 칸은 영문 이름만 들기도 한다) — "
            f'다음: 주소록의 영문 이름 · 주소까지 받은편지함과 모든 폴더에서 견주려면 search --from "{args.sender.strip()}"{since}')


def since_time(text: str) -> str:
    """--since 의 글 → 보기의 시각 꼴(``YYYY-MM-DD HH:MM:SS`` · 서울). ``SINCE_FORMS`` 꼴이 아니면 짐작하지 않고 멈춘다."""
    for form in SINCE_FORMS:
        try:
            return datetime.datetime.strptime(text.strip(), form).strftime("%Y-%m-%d %H:%M:%S")
        except ValueError:
            continue
    raise Stop(EXIT_CONFIG, f"--since 는 「YYYY-MM-DD HH:MM」 꼴의 서울 시각이다(초까지 줘도 된다): {text!r}")


class SweepBox(NamedTuple):
    """새것부터 훑을 상자 하나 — list --since 와 낱말 없는 찾기가 쓴다."""
    where: str         # 사람 말로 그 자리
    fetch: object      # (count, start) → 줄
    resume: str        # 그 자리를 이어 보는 list 의 인자
    place: str         # --json 의 자리 낱말(``PLACE_*``)
    folder: str = ""   # 쓰는 사람의 폴더면 그 경로


def folder_boxes(box, folders) -> list[SweepBox]:
    """쓰는 사람의 폴더마다의 상자."""
    return [SweepBox(f"폴더 {f.path}", lambda n, s, f=f: box.list_folder(f, count=n, start=s), f'--folder "{f.path}"', PLACE_FOLDER, f.path)
            for f in folders]


def received_boxes(box) -> list[SweepBox]:
    """받은 메일이 드는 상자 모두 — 받은편지함과 쓰는 사람의 폴더."""
    return [SweepBox("받은편지함", lambda n, s: box.list(count=n, start=s), "", PLACE_INBOX), *folder_boxes(box, box.folders())]


def sweep_boxes(fetches, keep, stop, pool) -> tuple[list, list, set]:
    """상자들을 함께(``pool``) 새것부터 훑는다 — 상자마다 ``SWEEP_SCAN`` 줄까지 ``SINCE_PAGE`` 줄씩, ``stop`` 이 참인 줄에서 멈추고
    ``keep`` 이 고른 줄을 모은다(``sweep_rows``). 내는 것 — (상자마다 ``sweep_rows`` 의 답, unid 로 합친 줄들, 합친 unid(대문자)).
    옮기는 도중 두 상자에 선 메일은 앞 상자(받은편지함)의 줄이 선다."""
    swept = list(pool.map(lambda fetch: sweep_rows(fetch, 1, keep, SWEEP_SCAN, page=SINCE_PAGE, stop=stop), fetches))
    rows, walked = [], set()
    for picked, _, _ in swept:
        for e in picked:
            if e.unid.upper() not in walked:
                walked.add(e.unid.upper())
                rows.append(e)
    return swept, rows, walked
