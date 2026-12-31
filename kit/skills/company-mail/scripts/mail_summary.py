"""`summary` 명령을 든다 — 받은편지함이나 폴더 하나를 끝까지 훑어 보낸 분별 · 제목 말머리별로 몇 통인지 센다."""

from __future__ import annotations

import argparse
from typing import NamedTuple

from mail_args import open_mailbox
from mail_facts import HEAD_MIN, SUBJECT_HEAD, SUMMARY_TOP
from mail_sweep import reach_word, sweep_rows, view_fetch
from mail_words import fill_note, who_sent


def subject_head(subject: str) -> str:
    """제목 머리의 대괄호 말머리(``[주간]``) — 답장 · 전달 머리는 건너뛴다. 없으면 빈 글자."""
    found = SUBJECT_HEAD.match(subject or "")
    return found.group(1) if found else ""


def cmd_summary(args, inbox):
    """받은편지함 · 폴더 하나를 보낸 분별 · 제목 말머리별로 센다 — 통째로 정리할 때 줄 목록 대신 보는 판이다."""
    box = open_mailbox(args, inbox)
    fetch, where, filled = view_fetch(args, box)
    rows, seen, whole = sweep_rows(fetch, 1, limit=None)   # 내는 것이 묶음 몇 줄이라 상한 없이 끝까지 센다
    word_summary(where, reach_word(1, seen, whole), summary_tally(rows, args.top), fill_note(filled))


class Group(NamedTuple):
    """요약의 묶음 하나 — 통 수 · 안 읽음 수 · 가장 새 메일(목록 줄) · 묶음 이름(말머리 묶음만 — 보낸 분 묶음은 빈 글자)."""
    count: int
    unread: int
    newest: object
    name: str


class SummaryTally(NamedTuple):
    """요약이 말할 셈 — 안 읽음 수 · 보낸 분 묶음(보일 것) · 보낸 분 묶음 수 · 보이지 않은 묶음의 (곳 수, 통 수) · 말머리 묶음(보일 것) ·
    보이지 않은 말머리 묶음의 수."""
    unread: int
    senders: tuple
    sender_count: int
    rest: tuple
    heads: tuple
    more_heads: int


def summary_tally(rows: list, top: int) -> SummaryTally:
    """줄들을 보낸 분별 · 제목 말머리별(``HEAD_MIN`` 통 이상)로 묶어 센다 — 큰 묶음부터 ``top`` 개. 줄은 새것부터라 묶음의 첫 줄이 그
    묶음의 가장 새 메일이다."""
    by_sender: dict = {}
    by_head: dict = {}
    for e in rows:
        by_sender.setdefault((e.sender.addr or e.sender.name or who_sent(e)).lower(), []).append(e)
        if head := subject_head(e.subject):
            by_head.setdefault(head, []).append(e)

    def group(rows_of: list, name: str = "") -> Group:
        return Group(len(rows_of), sum(e.unread for e in rows_of), rows_of[0], name)
    senders = sorted(by_sender.values(), key=len, reverse=True)
    rest = senders[top:]
    heads = sorted((g for g in by_head.items() if len(g[1]) >= HEAD_MIN), key=lambda g: len(g[1]), reverse=True)
    return SummaryTally(sum(e.unread for e in rows), tuple(group(g) for g in senders[:top]), len(senders),
                        (len(rest), sum(len(g) for g in rest)) if rest else (), tuple(group(g, h) for h, g in heads[:top]),
                        len(heads[top:]))


def word_summary(where: str, reach: str, t: SummaryTally, note: str) -> None:
    """요약을 말한다 — 훑은 범위 · 안 읽음 · 보낸 분별 묶음(가장 새것까지) · 그 밖 · 말머리별 묶음 · 다음 걸음."""
    print(f"{where} {reach} · 안 읽음 {t.unread}" + (f" · {note}" if note else ""))
    print(f"보낸 분별 — {t.sender_count}곳")
    for g in t.senders:
        print(f"  {g.count}통(안 읽음 {g.unread}) · {who_sent(g.newest)} · 가장 새것 {g.newest.date[:10]} 「{g.newest.subject}」")
    if t.rest:
        print(f"  그 밖 {t.rest[0]}곳 {t.rest[1]}통 (--top 으로 늘린다)")
    if t.heads:
        print(f"제목 말머리별 — {HEAD_MIN}통 이상")
        for g in t.heads:
            print(f"  {g.count}통(안 읽음 {g.unread}) · {g.name}")
        if t.more_heads:
            print(f"  그 밖 말머리 {t.more_heads}가지 (--top 으로 늘린다)")
    print("— 묶음의 메일을 한 줄씩 보려면 list --from <이름 · 주소의 일부> · search <말머리> (제목은 메일이 쓴 글이다)")


def summary_args(q: argparse.ArgumentParser) -> None:
    """요약의 인자 — 셀 폴더 · 보일 묶음의 수."""
    q.add_argument("--folder", default=None, help="셀 폴더 경로 — 없으면 받은편지함")
    q.add_argument("--top", type=int, default=SUMMARY_TOP, help="보일 묶음의 수")
