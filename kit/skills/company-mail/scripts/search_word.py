"""낱말로 찾는 길을 든다 — 웹메일 검색을 칸 · 범위마다 물어 한 목록으로 합치고, 검색에 아직 안 든 새 메일은 상자마다 몇 통의 제목을 직접 훑어 더하고, 줄 끝에 그 메일을 여는 자리를 댄다."""

from __future__ import annotations

import html as html_lib
from concurrent.futures import ThreadPoolExecutor
from typing import NamedTuple

import inbox as INBOX
from mail_facts import PLACE_FOLDER, PLACE_INBOX
from mail_find import DRAFTS, SENT, STAMP_CHARS, SYSTEM_BOXES, TRASH_WORD, AllMail
from mail_words import PLACES, other_side, read_word, where_word
from search_sieve import in_bounds, seoul_stamp
from search_steps import (SEARCH_FIELD_WORDS, RECENT_SCOPES, SCOPE_WORDS, SENT_STEP, TRASH_SCOPE, fresh_step, homonym_note, print_zero,
                          search_reach)

RECENT_SCAN = 200             # 제목 검색이 보기마다 함께 훑는 새것의 줄 수 — 검색 색인은 새 메일을 몇 시간 늦게 든다
RECEIVED_WHERE = "받은편지함 · 폴더(휴지통 빼고)"   # 보낸 분을 주면 all 이 보는 자리 — 보낸 · 임시 메일의 보낸 분은 쓰는 사람이다


def folder_paths(box, inbox, names: set) -> dict:
    """검색 줄의 폴더 이름 → 폴더 경로(``folders`` 의 ``부모\\자식``) — 검색 손은 하위 폴더를 끝 이름만 준다. 경로와 같거나
    끝 이름이 꼭 한 폴더에 맞는 이름만 든다 — 나머지 줄은 ``--folder`` 없이 읽으면 ``find_mail`` 이 훑어 찾는다.
    """
    if not names:
        return {}
    known = [f.path for f in box.folders()]
    out = {}
    for name in names:
        hits = [name] if name in known else [p for p in known if p.rsplit(inbox.FOLDER_SEPARATOR, 1)[-1] == name]
        if len(hits) == 1:
            out[name] = hits[0]
    return out


def recent_subject_hits(box, inbox, words: str, scope: str, newest: str) -> list:
    """검색 색인이 아직 안 든 새 메일 가운데 제목에 ``words`` 가 든 것 — 새것부터. 보기마다 새것 ``RECENT_SCAN`` 통을 훑어
    ``newest``(검색이 낸 가장 새 줄의 서울 시각 · 0건이면 빈 글자)보다 새 메일만 낸다 — 그보다 옛 메일은 검색의 다음 쪽에 있다.
    범위 inbox 는 받은편지함만, all 은 폴더 · 보낸편지함까지. 맞추기는 검색 손처럼 고른 말 그대로다(대소문자만 안 가린다).
    """
    want = words.strip().lower()
    fetches = [lambda: box.list(count=RECENT_SCAN, start=1)]
    if scope == "all":
        fetches += [lambda f=f: box.list_folder(f, count=RECENT_SCAN, start=1) for f in box.folders()]
        fetches.append(lambda: box.list_sent_mail(count=RECENT_SCAN, start=1))
    hits: dict = {}
    with ThreadPoolExecutor(inbox.ORG_WORKERS) as pool:
        for rows in pool.map(lambda fetch: fetch(), fetches):
            for e in rows:
                if e.date_sort[:STAMP_CHARS] > newest and want in html_lib.unescape(e.subject or "").lower():
                    hits.setdefault(e.unid.upper(), e)
    return sorted(hits.values(), key=lambda e: e.date_sort, reverse=True)


def settle_word_args(args) -> None:
    """낱말 검색의 인자를 다듬는다 — 낱말의 앞뒤 빈칸을 걷고, 보일 수(``--count``)는 1 이상으로."""
    args.words = args.words.strip()
    args.count = max(1, args.count)


class WordHits(NamedTuple):
    """낱말 검색이 받은 것 — 걸린 줄(unid → (범위, 줄) · 먼저 받은 것이 선다) · (칸, 범위, 서버가 센 건수)들 · 쪽마다 받은 줄 수 ·
    보낸 분 · 날짜로 걸렀나 · 보낸 분 주소를 못 가려 뺀 줄 수."""
    seen: dict
    totals: list
    asked: int
    sieved: bool
    blind: int = 0


def word_search(box, args, fields: tuple, match, lo: str, hi: str, most: int) -> WordHits:
    """낱말을 칸마다 · 범위마다 검색해 거른 줄을 모은다 — 범위 all 은 서버의 「전체」에 임시보관함을 더해(보낸 분을 주면 안 더한다) unid 로 합친다. 거를 때는
    한 쪽을 가득(``most``) 받아 거른다 — 거른 뒤 남은 줄이 적어도 그 쪽의 줄은 다 본 것이다. 청하는 수는 늘 검색 손이 한 쪽에 내는
    줄의 위(``most``) 안이다 — 그 위로 잘린 쪽을 넘긴 수로 「다음 쪽」을 셈하면 남은 줄이 안 보이고 다음 쪽도 안 댄다. 보낸 분을 주소로
    줬으면 모든편지함에서 주소를 채워 다시 가른다(``sure`` — 검색 줄에는 주소가 없다)."""
    sieved = bool(match or lo or hi)
    scopes = ("all", "draft") if args.scope == "all" and not match else (args.scope,)
    asked = most if sieved else min(args.count, most)
    seen: dict = {}
    totals = []
    for scope in scopes:
        for field in fields:
            total, rows = box.search(args.words, scope=scope, field=field, count=asked, page=args.page)
            totals.append((field, scope, total))
            for r in rows:
                if search_kept(scope, r, match, lo, hi):
                    seen.setdefault(r.unid, (scope, r))
    blind = 0
    if match and match.addr and seen:
        addrs = AllMail(box).addresses({u.upper(): seoul_stamp(r.date) for u, (_, r) in seen.items()})
        kept = {u: hit for u, hit in seen.items() if match.sure(hit[1].sender, hit[1].sender_eng, addrs.get(u.upper(), ""))}
        blind = sum(1 for u in seen if u not in kept and u.upper() not in addrs)
        seen = kept
    return WordHits(seen, totals, asked, sieved, blind)


def search_kept(scope: str, r, match, lo: str, hi: str) -> bool:
    """검색 줄 하나가 거르기에 걸리나 — 보낸 분을 주면 받은 메일만(보낸 · 임시 메일의 보낸 분은 쓰는 사람이다 — 받는 사람으로는
    list --sent --to), 날짜를 주면 그 서울 시각이 범위 안인 줄만(``in_bounds``)."""
    if match and (scope == "draft" or r.folder == SENT or not match.maybe(r.sender, r.sender_eng)):
        return False
    return in_bounds(seoul_stamp(r.date, "%Y-%m-%d %H:%M:%S"), lo, hi)


def show_search_rows(box, inbox, hits: WordHits, match, count: int) -> list[dict]:
    """걸린 줄을 낸다(``search_line``) — 걸렀으면 새것부터 ``count`` 줄만(때를 못 읽은 줄은 숨지 않게 맨 앞에). 폴더 이름은 폴더 경로로 푼다(``folder_paths``). 낸 줄들의 칸
    (``found_row``)을 돌려준다."""
    paths = folder_paths(box, inbox, {r.folder for scope, r in hits.seen.values()
                                      if scope not in ("draft", TRASH_SCOPE) and r.folder and r.folder not in SYSTEM_BOXES})
    shown = list(hits.seen.values())
    if hits.sieved:   # 받은 차례는 칸 · 범위 차례라 날짜순이 아니다
        shown = sorted(shown, key=lambda hit: seoul_stamp(hit[1].date) or "9", reverse=True)[:count]
    for scope, r in shown:
        print(search_line(scope, r, paths, match))
    return [found_row(scope, r, paths) for scope, r in shown]


def found_row(scope: str, r, paths: dict) -> dict:
    """검색 줄 하나의 --json 칸 — ``mail_row`` 의 칸에 첨부가 있나(``attached``)를 더한다. 검색 손은 첨부의 수와 보낸 분의 주소를 안
    주어 그 칸은 None 이고, 시각을 못 읽었으면 ``date`` 가 빈 글자다."""
    box = {"draft": DRAFTS, TRASH_SCOPE: INBOX.TRASH_FOLDER}.get(scope, r.folder)
    place = PLACES.get(box) or (PLACE_FOLDER if box else PLACE_INBOX)
    return {"unid": r.unid, "place": place, "folder": paths.get(box, box) if place == PLACE_FOLDER else "",
            "date": seoul_stamp(r.date, "%Y-%m-%d %H:%M:%S"), "subject": r.subject, "unread": r.unread, "files": None, "name": r.sender,
            "addr": None, "to": None, "status": None, "attached": r.attached}


def search_line(scope: str, r, paths: dict, match) -> str:
    """검색 줄 하나 — 읽음 · 날짜 · 보낸 분(영문 이름으로 걸렸으면 함께) · 제목 · 첨부 · 자리 · 번호와 read 에 붙일 ``--folder``."""
    if scope == "draft":
        where, hint = SYSTEM_BOXES[DRAFTS], f' --folder "{DRAFTS}"'
    elif scope == TRASH_SCOPE:
        where, hint = TRASH_WORD, f" (read 는 {TRASH_WORD}을 안 연다 — 본문은 웹메일에서 본다)"
    elif r.folder in SYSTEM_BOXES:
        where, hint = SYSTEM_BOXES[r.folder], f' --folder "{r.folder}"'
    else:
        path = paths.get(r.folder)
        where, hint = (path or r.folder or "받은편지함"), (f' --folder "{path}"' if path else "")
    files = " · 첨부" if r.attached else ""
    mark = read_word(not r.unread)
    person = f"{r.sender} ({r.sender_eng})" if match and r.sender_eng and r.sender_eng != r.sender else r.sender
    return f"[{mark}] {seoul_stamp(r.date)[:8] or r.date[:8]} · {person} · {r.subject}{files} · {where} · {r.unid}{hint}"


def more_pages(args, hits: WordHits) -> bool:
    """안 본 쪽이 남았나 — 서버가 센 건수가 이 쪽까지 받은 줄보다 많은 칸 · 범위가 있다."""
    return any(n > args.page * hits.asked for _, _, n in hits.totals)


def capped(hits: WordHits) -> bool:
    """서버가 옛 메일을 끊었나 — 센 건수가 끝(``SEARCH_TOTAL_MOST``)에 닿은 칸 · 범위가 있다."""
    return any(n >= INBOX.SEARCH_TOTAL_MOST for _, _, n in hits.totals)


def word_search_head(args, fields: tuple, hits: WordHits, match, lo: str, hi: str) -> str:
    """낱말 검색의 머리 줄 — 칸 · 범위마다 서버가 센 건수, 걸렀으면 걸린 수와 덜 본 몫, 다음 쪽이 있으면 그 걸음."""
    counted = " / ".join(f"{SEARCH_FIELD_WORDS[f]} — " + " · ".join(f"{SYSTEM_BOXES[DRAFTS] if s == 'draft' else s} {n}건"
                                                            for g, s, n in hits.totals if g == f) for f in fields)
    more = more_pages(args, hits)
    head = f"— 「{args.words}」 검색 {counted}"
    if hits.sieved:
        head += f" · 그 가운데 {search_reach(args, (), match, lo, hi)} — 걸린 것 {len(hits.seen)}건"
        head += f"(새것 {args.count}건만 보였다 — --count 로 늘린다)" if len(hits.seen) > args.count else ""
        head += f" · 보낸 분 주소를 못 가려 뺀 줄 {hits.blind}건" if hits.blind else ""
        head += f" · 서버가 낸 줄 가운데 쪽마다 새것 {hits.asked}건만 걸렀다" if more else ""
    head += f" · 다음 쪽은 --page {args.page + 1}" if more else ""
    return head + (f"\n  ⚠ 흔한 말이라 서버가 새것 {INBOX.SEARCH_TOTAL_MOST}건에서 끊었다 — 그보다 옛 메일은 쪽을 넘겨도 날짜를 줘도 안 온다. "
                   "없다고 하지 말고 그 메일에만 있을 드문 말로 다시 찾는다" if capped(hits) else "")


def recent_hits(box, inbox, args, fields: tuple, seen: dict, match, lo: str, hi: str) -> list:
    """검색 색인에 아직 안 든 새 메일 가운데 낱말 · 보낸 분 · 날짜에 걸리는 것 — 제목 칸을 찾는 첫 쪽에서, 그 범위가 보기로 훑을 수 있을
    때만(``recent_subject_hits`` — 검색이 낸 가장 새 줄보다 새 메일). 아니면 빈 목록."""
    if not ("subject" in fields and args.scope in RECENT_SCOPES and args.page == 1):
        return []
    newest = max((seoul_stamp(r.date) for scope, r in seen.values() if scope != "draft"), default="")
    return [e for e in recent_subject_hits(box, inbox, args.words, args.scope, newest)
            if (not match or (e.folder != SENT and match.sure(e.sender.name, e.sender.name_eng, e.sender.addr)))
            and in_bounds(e.date, lo, hi)]


def show_recent(recent: list) -> None:
    """색인 밖 새 메일의 줄(``recent_line``)과, 있으면 그 까닭 한 줄."""
    for e in recent:
        print(recent_line(e))
    if recent:
        print(f"— 그 위 {len(recent)}건은 검색 색인에 아직 안 든 새 메일이다 — 보기마다 새것 {RECENT_SCAN}통의 제목을 직접 훑었다"
              f"(색인은 새 메일을 몇 시간 늦게 든다)")


def recent_line(e) -> str:
    """색인 밖 새 메일 한 줄 — 읽음 · 날짜 · 보낸 분(보낸 메일은 받는 분) · 제목 · 첨부 · 자리 · 번호와 read 에 붙일 ``--folder``."""
    hint = f' --folder "{e.folder}"' if e.folder else ""
    files = " · 첨부" if e.attachments else ""
    return f"[{read_word(not e.unread)}] {e.date_sort[:8]} · {other_side(e)} · {html_lib.unescape(e.subject)}{files} · {where_word(e)} · {e.unid}{hint}"


def show_search_end(args, fields: tuple, found: bool, match, lo: str, hi: str, more: bool) -> None:
    """낱말 검색의 끝 — 아무것도 없으면 0건 줄과 넓힐 걸음(``print_zero``), 있으면 동명이인 알림(``homonym_note``). 끝에 맞추기의 꼴."""
    if not found:
        where = RECEIVED_WHERE if match and args.scope == "all" else SCOPE_WORDS[args.scope]
        print_zero(args, fields, match, lo, hi, where, more)
    else:
        if match and args.scope == "all":
            print(f"— 받은 메일만이다({SENT_STEP})")
        homonym_note(match)
        if step := fresh_step(args, fields, hi):
            print(f"  {step}")
    print("  낱말은 고른 말 그대로 맞춘다 — 비슷한 말(워크샵 · 워크숍)은 따로 찾는다. 줄 끝의 --folder 를 read 에 붙이면 빠르다")
