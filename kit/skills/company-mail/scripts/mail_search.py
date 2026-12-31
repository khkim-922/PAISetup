"""`search` 명령을 든다 — 낱말 × 보낸 분 × 날짜 가운데 무엇이 있어야 찾나, 낱말을 안 주면 받은편지함 · 폴더를 보낸 분 · 날짜로 훑는 길. 낱말로 찾는 길은 `search_word` 가 한다."""

from __future__ import annotations

import argparse
from concurrent.futures import ThreadPoolExecutor

import inbox as INBOX
from mail_args import open_mailbox
from mail_find import AllMail
from mail_stop import EXIT_CONFIG, Stop
from mail_sweep import received_boxes, sweep_boxes
from mail_words import entry_line, fill_note, found_entry
from search_sieve import SenderMatch, in_bounds, search_bounds, sender_match
from search_steps import SEARCH_FIELD_WORDS, SCOPE_WORDS, SENT_STEP, homonym_note, print_zero, search_reach
from search_word import (capped, more_pages, recent_hits, settle_word_args, show_recent, show_search_end, show_search_rows, word_search,
                         word_search_head)

SEARCH_PAGE = 30  # 찾기(search)의 줄 수 기본(--count)
SEARCH_DEFAULT_FIELDS = ("subject", "body")   # --field 를 안 주면 — 사람이 기억하는 낱말은 제목에 없고 본문에만 있기 흔하다


def check_search_args(args) -> None:
    """찾기의 인자 — 세션 · 메일함에 닿기 전에 가린다."""
    if not (args.words or "").strip() and not (args.sender or "").strip() and not (args.since or args.until):
        raise Stop(EXIT_CONFIG, "찾을 것이 없다. 다음: search <낱말> · search --from <이름 · 주소> · 둘을 함께(--since · --until 로 날짜도)",
                   stepped=True)
    if not (args.words or "").strip() and (args.scope != "all" or args.field):
        raise Stop(EXIT_CONFIG, "--in · --field 는 낱말 검색에만 준다 — 낱말 없이 찾기는 받은편지함 · 폴더를 보낸 분 · 날짜로 훑는다. "
                                "다음: 낱말을 함께 주거나 --in · --field 를 뺀다", stepped=True)
    if (args.sender or "").strip() and args.scope in ("sent", "draft"):
        raise Stop(EXIT_CONFIG, f"--from 은 받은 메일만 가른다 — {SCOPE_WORDS[args.scope]} 메일의 보낸 분은 늘 쓰는 사람이다. "
                                f"다음: --from 을 빼거나, 그분께 {SENT_STEP}", stepped=True)
    lo, hi = search_bounds(args)
    if lo and hi and lo > hi:
        raise Stop(EXIT_CONFIG, f"--since {args.since} 가 --until {args.until} 보다 뒤다. 다음: 두 값을 바꿔 준다", stepped=True)


def cmd_search(args, inbox) -> dict:
    """찾기 — 낱말 × 보낸 분 × 날짜를 한 번에. 준비(메일함 · 칸 · 보낸 분 · 날짜 ``search_bounds``) 뒤 낱말이 없으면 받은편지함 · 폴더를
    보낸 분 · 날짜로 훑고(``search_views``), 있으면 웹메일 검색의 줄을 거른다(``word_search``) → 줄(``show_search_rows``) → 머리
    (``word_search_head``) → 색인 밖 새 메일(``recent_hits`` · ``show_recent``) → 끝(``show_search_end``). ``--json`` 의 ``mails`` 는 보인
    줄들을 새것부터 한 목록으로 들고(``found_row`` · ``found_entry``), ``capped`` 는 서버가 옛 메일을 끊었나다."""
    box = open_mailbox(args, inbox)
    fields = tuple(dict.fromkeys(args.field or SEARCH_DEFAULT_FIELDS))
    match = sender_match(args, box, inbox)
    lo, hi = search_bounds(args)
    if not (args.words or "").strip():
        return search_views(args, box, inbox, match, lo, hi)
    settle_word_args(args)
    hits = word_search(box, args, fields, match, lo, hi, inbox.SEARCH_PAGE_MOST)
    mails = show_search_rows(box, inbox, hits, match, args.count)
    print(word_search_head(args, fields, hits, match, lo, hi))
    recent = recent_hits(box, inbox, args, fields, hits.seen, match, lo, hi)
    show_recent(recent)
    show_search_end(args, fields, bool(hits.seen or recent), match, lo, hi, more_pages(args, hits))
    return {"mails": sorted([*map(found_entry, recent), *mails], key=lambda m: m["date"], reverse=True), "capped": capped(hits)}


def search_views(args, box, inbox, match: SenderMatch | None, lo: str, hi: str) -> dict:
    """낱말 없는 찾기 — 받은편지함 · 폴더를 새것부터 보낸 분 · 날짜로 훑어 한 목록으로 낸다(보기마다 ``SWEEP_SCAN`` 줄까지 ·
    ``--since`` 가 있으면 그보다 옛 줄에서 멈춘다). 상한에 막힌 보기는 「거기까지만 봤다」 로 댄다 — 그 앞을 「없다」 로 읽게 두지 않는다.
    보낸편지함은 안 훑는다(보낸 분이 쓰는 사람이다)."""
    boxes = received_boxes(box)
    rows, swept, filled = swept_sender_boxes(box, inbox, boxes, match, lo, hi)
    for e in rows[:args.count]:
        print(entry_line(e, where=True))
    show_views_end(args, len(rows), swept_where(boxes, swept, match), match, lo, hi)
    show_fill_note(filled)
    return {"mails": [found_entry(e) for e in rows[:args.count]]}


def show_views_end(args, found: int, where: str, match, lo: str, hi: str) -> None:
    """낱말 없는 찾기의 끝 — 걸린 것이 없으면 0건 줄과 넓힐 걸음(``print_zero``), 있으면 무엇을 어디서 몇 통 찾았나 · 덜 보였나 ·
    동명이인 알림(``homonym_note``)."""
    if not found:
        print_zero(args, (), match, lo, hi, where)
        return
    more = f"(새것 {args.count}통만 보였다 — --count 로 늘린다)" if found > args.count else ""
    print(f"— {search_reach(args, (), match, lo, hi)} — {where}에서 {found}통{more} · 보낸편지함은 안 훑는다({SENT_STEP})")
    homonym_note(match)


def show_fill_note(filled) -> None:
    """못 채운 폴더 줄이 있으면 그 한 줄(``fill_note``)."""
    if note := fill_note(filled):
        print(f"— {note}")


def swept_sender_boxes(box, inbox, boxes: list, match, lo: str, hi: str) -> tuple[list, list, object]:
    """상자들을 함께 훑어(``sweep_boxes``) 보낸 분 · 날짜에 걸린 줄을 모은다 — (폴더 줄을 채워 새것부터 세운 줄들, 상자마다 훑은 결과,
    채운 ``AllMail``). ``--since`` 가 있으면 그보다 옛 줄에서 멈춘다."""
    def keep(e) -> bool:
        return (not match or match.maybe(e.sender.name, e.sender.name_eng, e.sender.addr)) and in_bounds(e.date, lo, hi)
    with ThreadPoolExecutor(inbox.ORG_WORKERS) as pool:
        swept, rows, _ = sweep_boxes([b.fetch for b in boxes], keep, lambda e: bool(lo and e.date and e.date < lo), pool)
    filled = AllMail(box)
    rows = [e for e in filled.fill(rows) if not match or match.sure(e.sender.name, e.sender.name_eng, e.sender.addr)]
    return sorted(rows, key=lambda e: e.date, reverse=True), swept, filled


def swept_where(boxes: list, swept: list, match: SenderMatch | None) -> str:
    """훑은 자리를 사람 말로 — 받은편지함 · 폴더 수, 상한에 막힌 상자가 있으면 「거기까지만 봤다」 와 그 상자마다 훑은 수 · 그 뒤를 잇는
    ``list`` 명령. ``list`` 는 준 글자만 견줘, 보낸 분이 주소록의 한 사람이면 그 주소를 댄다."""
    said = (match.people[0].email if len(match.people) == 1 else match.said) if match else ""
    sender = f' --from "{said}"' if said else ""

    stuck = [f"{b.where} 새것 {seen}통(그 뒤는 list{b.resume and f' {b.resume}'}{sender} --start {seen + 1})"
             for b, (_, seen, reached) in zip(boxes, swept) if not reached]
    return f"받은편지함 · 폴더 {len(boxes) - 1}개" + (f"(거기까지만 봤다 — {' · '.join(stuck)})" if stuck else "")


class JoinWords(argparse.Action):
    """자리 낱말 여럿을 빈칸으로 이은 한 말로 둔다 — 사람의 말이 셸에서 빈칸마다 갈라 와도 따옴표로 준 것과 같은 말을 찾는다."""

    def __call__(self, parser, namespace, values, option_string=None):
        setattr(namespace, self.dest, " ".join(values))


def search_args(q: argparse.ArgumentParser) -> None:
    """찾기의 인자 — 낱말 × 보낸 분 × 날짜, 낱말 검색의 범위 · 칸 · 쪽."""
    q.set_defaults(check=check_search_args)
    q.add_argument("words", nargs="*", default="", action=JoinWords,
                   help="찾을 낱말 — 고른 말 그대로 맞춘다(따옴표 없이 여럿이면 빈칸으로 이은 한 말). 없으면 --from · --since 로만 받은편지함 · 폴더를 훑는다")
    q.add_argument("--from", dest="sender", default="", metavar="이름|주소",
                   help="보낸 분 — 한글 이름이면 주소록의 그 사람의 영문 이름 · 주소로도 견준다(메일의 보낸 분 칸은 영문만 들기도 한다)")
    q.add_argument("--since", default=None, metavar="YYYY-MM-DD[ HH:MM]", help="이 서울 날짜 · 시각부터(포함)")
    q.add_argument("--until", default=None, metavar="YYYY-MM-DD[ HH:MM]", help="이 서울 날짜(그날 끝까지) · 시각까지")
    q.add_argument("--in", dest="scope", default="all", choices=INBOX.SEARCH_SCOPES, help="낱말 검색의 범위 — 기본 all(휴지통 빼고 다)")
    q.add_argument("--field", action="append", choices=tuple(SEARCH_FIELD_WORDS),
                   help="낱말을 볼 칸(여러 번) — 기본은 제목 · 본문 둘 다")
    q.add_argument("--count", type=int, default=SEARCH_PAGE)
    q.add_argument("--page", type=int, default=1)
    q.add_argument("--company", default="", help="주소록의 회사 값 — --from 의 이름을 물을 때")
