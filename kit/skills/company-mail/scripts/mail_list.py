"""`list` 명령을 든다 — 어느 상자를 몇 줄 보이나, 안 읽음 · 보낸 분 · 받는 사람으로 거르기, 끝 줄에 붙는 「어디까지 봤나」와 다음 걸음. 「이 시각부터 온 메일」(`--since`)은 `mail_since` 가 한다."""

from __future__ import annotations

import argparse
import datetime
from concurrent.futures import ThreadPoolExecutor
from typing import NamedTuple

import ep_command as EP_COMMAND
from mail_args import open_mailbox
from mail_find import DRAFTS, drafts_box
from mail_recipients import person_word
from mail_since import list_since
from mail_stop import EXIT_CONFIG, Stop
from mail_sweep import SWEEP_SCAN, reach_word, sender_step, sieve, sieve_word, since_time, sweep_rows, view_fetch
from mail_words import entry_line, fill_note, mail_row, sent_to, status_tail, unfilled_of
from people_words import LAST_FIND

UNREAD_BACK_DAYS = 30         # 받은편지함만 본 안 읽음 목록이 폴더까지 보는 다음 걸음으로 대는 기간(날)
LIST_COUNT = 30               # list 가 한 번에 보이는 줄의 기본 — --since 는 답의 크기(OUT_BYTES)에 드는 데까지 보인다
SENT_TO_SCAN = 100            # list --sent --to 가 한 번에 훑는 보낸 메일의 수 — 받는 사람 칸을 메일마다 한 번씩 읽어 그 수만큼 요청이 든다


def check_list_args(args) -> None:
    """목록의 인자가 서나 — 세션 · 메일함에 닿기 전에 가린다."""
    said = (args.sender or "").strip()
    if (args.unread or said) and (args.sent or args.drafts):
        raise Stop(EXIT_CONFIG, "--unread · --from 은 받은편지함 · 폴더 목록에만 준다 — 보낸편지함 · 임시보관함 목록은 거르지 않는다")
    if args.since is not None:
        if args.drafts:
            raise Stop(EXIT_CONFIG, "--since 는 온 메일 · 보낸 메일을 본다 — 임시보관함과는 안 받는다(임시보관함은 list --drafts)")
        since_time(args.since)
    if args.recipient is not None and (not args.recipient.strip() or not args.sent):
        raise Stop(EXIT_CONFIG, "--to 는 보낸편지함 목록에만, 빈 말이 아닌 이름 · 주소의 일부로 준다. 다음: list --sent --to <말>"
                                "(그 시각부터만 보려면 --since 를 함께 준다)", stepped=True)


def cmd_list(args, inbox) -> dict:
    """목록 — 인자가 고른 갈래 하나로 넘긴다: 그 시각부터(``list_since``) · 보낸편지함 받는 사람 거르기(``list_sent_to``) · 보낸편지함 ·
    임시보관함 · 안 읽음 · 보낸 분으로 걸러 훑기 · 받은편지함이나 폴더의 창 하나."""
    said = (args.sender or "").strip().lower()
    if args.since is not None and args.recipient is None:
        return list_since(args, open_mailbox(args, inbox), inbox, since_time(args.since), said)
    args.count = LIST_COUNT if args.count is None else args.count
    box = open_mailbox(args, inbox)
    if args.recipient is not None:
        return list_sent_to(args, box, inbox, args.recipient.strip(), since_time(args.since) if args.since is not None else None)
    if args.sent:
        return word_sent_box(args, box.list_sent(count=args.count, start=args.start))
    if args.drafts:
        return word_drafts_box(args, drafts_box(box, args.count, args.start))
    fetch, where, filled = view_fetch(args, box)
    if args.unread or said:
        # 받아 온 창만 거르면 그 밖의 것이 「0」으로 읽힌다 — 상한까지 훑고, 어디까지 봤나를 함께 낸다
        return word_sieved(args, where, sweep_rows(fetch, args.start, sieve(args, said)), sieve_word(args, said), filled, said)
    return word_window(args, where, fetch(args.count, args.start), filled)


def shown_word(args, rows) -> str:
    """창 하나로 받은 목록의 수 — 청한 수를 다 채웠으면 그 상자의 전부가 아니라 보인 수라고 말하고 그 뒤를 잇는 ``--start`` 를 댄다."""
    span = f"{args.start}번째부터 " if args.start > 1 else ""
    return f"{span}{len(rows)}통" + (f"만 보였다(전부가 아니다 — 그 뒤는 같은 명령에 --start {args.start + len(rows)})"
                                    if len(rows) == args.count else "")


def word_sent_box(args, rows) -> dict:
    """보낸편지함 목록을 말한다 — 줄마다 때 · 받는 분(그 보기의 수신인 열 — 첫 사람만) · 제목 · 번호, 끝 줄에 받는 사람 모두를 보는 길."""
    for s in rows:
        print(f"{s.date} · 받는 분 {sent_to(s)} · {s.subject}{status_tail(s)} · {s.unid}")
    print(f"— 보낸편지함 {shown_word(args, rows)} · 받는 분 칸은 첫 사람만이다 — 받는 사람 · 참조 · 숨은참조 모두(조직은 조직으로)는 "
          "read <unid>, 그 명단으로 다시 보내려면 " + LAST_FIND.format(unid="<unid>"))
    return {"mails": [mail_row(s) for s in rows]}


def word_drafts_box(args, rows) -> dict:
    """임시보관함 목록을 말한다 — 줄마다 때 · 제목 · 번호, 끝 줄에 읽는 길."""
    for e in rows:
        print(f"{e.date} · {e.subject} · {e.unid}")
    print(f'— 임시보관함 {shown_word(args, rows)} (읽기는 read <unid> --folder "{DRAFTS}")')
    return {"mails": [mail_row(e) for e in rows]}


def folder_step(args, said: str) -> str:
    """받은편지함만 걸러 훑은 뒤 폴더까지 보는 다음 걸음 — 안 읽음은 ``UNREAD_BACK_DAYS`` 일 전부터의 ``list --since``, 보낸 분만이면 찾기."""
    sender = f' --from "{args.sender.strip()}"' if said else ""
    if not args.unread:
        return f"폴더는 안 봤다 — 다음: 규칙이 폴더로 보낸 메일까지 보려면 search{sender}"
    day = datetime.datetime.now(EP_COMMAND.SEOUL) - datetime.timedelta(days=UNREAD_BACK_DAYS)
    return (f'폴더는 안 봤다 — 다음: 규칙이 폴더로 보낸 메일까지 보려면 list --unread{sender} --since "{day:%Y-%m-%d} 00:00"'
            "(더 옛것은 날짜를 당긴다)")


def word_sieved(args, where: str, swept: tuple, what: str, filled, said: str) -> dict:
    """걸러 훑은 목록을 말한다 — 고른 줄 가운데 새것 ``--count`` 통과, 끝 줄에 훑은 범위 · 거른 것 · 수 · 못 채운 폴더 줄, 덜 본 자리나
    달리 적힌 보낸 분을 보는 다음 걸음."""
    picked, seen, whole = swept
    note = fill_note(filled)
    for e in picked[:args.count]:
        print(entry_line(e))
    more = f" · 그 가운데 새것 {args.count}통만 보였다(--count 로 늘린다)" if len(picked) > args.count else ""
    more += "" if whole else f" · 그 뒤는 같은 명령에 --start {args.start + seen}"
    if note and said:
        note += " — 그 메일은 보낸 분 주소로는 못 걸렀다"
    if said and not picked:
        step = ("" if args.folder else "폴더는 안 봤다 · ") + sender_step(args)
    else:
        step = "" if args.folder else folder_step(args, said)
    print(f"— {where} {reach_word(args.start, seen, whole)}을 훑어 {what} {len(picked)}통{more}" + (f" · {note}" if note else "")
          + (f" · {step}" if step else ""))
    return {"mails": [mail_row(e) for e in picked[:args.count]], "total": len(picked), "seen": seen, "whole": whole,
            "unfilled": unfilled_of(filled)}


def word_window(args, where: str, rows: list, filled) -> dict:
    """받은편지함 · 폴더의 창 하나를 말한다 — 줄들과, 끝 줄에 수 · 안 읽음 수 · 그 뒤를 보는 길 · 못 채운 폴더 줄."""
    note = fill_note(filled)
    for e in rows:
        print(entry_line(e))
    print(f"— {where} {len(rows)}통을 보였다 · 그 가운데 안 읽음 {sum(e.unread for e in rows)}"
          + (" — 그 뒤의 안 읽음까지 보려면 --unread" if len(rows) == args.count else "")
          + (f' (이 폴더의 메일은 read <unid> --folder "{args.folder}" 가 빠르다)' if args.folder else "")
          + (f" · {note}" if note else ""))
    return {"mails": [mail_row(e) for e in rows], "unfilled": unfilled_of(filled)}


def recipient_has(r, word: str) -> bool:
    """받는 사람 한 줄의 이름 · 주소 · 열쇠(Notes 이름 · 조직 코드)에 그 말이 드나 — 대소문자는 안 가린다."""
    return word.casefold() in f"{r.name}\n{r.addr}\n{r.notes}".casefold()


class SentToTally(NamedTuple):
    """보낸편지함을 받는 사람으로 거른 셈."""
    picked: list       # (보낸 메일 줄, 그 말이 든 받는 사람들) — 새것부터
    seen: int          # 본 줄 수 — 그 시각부터의 줄
    whole: bool        # 끝(그 시각 · 보기 끝)까지 봤나
    blind: int         # 받는 사람 칸을 못 읽어 수신인 열(첫 사람)로만 본 통 수
    next_start: int    # 이어 볼 --start


def list_sent_to(args, box, inbox, word: str, since: str | None = None) -> dict:
    """보낸편지함을 받는 사람으로 거른다 — 셈(``sent_to_tally``) · 말(``word_sent_to``) · 칸."""
    t = sent_to_tally(args, box, inbox, word, since)
    word_sent_to(args, word, since, t)
    return {"mails": [{**mail_row(s), "matched": [person_word(r) for r in hits]} for s, hits in t.picked[:args.count]],
            "total": len(t.picked), "seen": t.seen, "whole": t.whole, "blind": t.blind, "next_start": None if t.whole else t.next_start}


def sent_to_tally(args, box, inbox, word: str, since: str | None) -> SentToTally:
    """보낸편지함을 받는 사람으로 거른 셈 — 새것부터 ``--start`` 줄에서 ``SENT_TO_SCAN`` 통까지. 목록의 수신인 열에 그 말이 들면 거기서
    서고, 아니면 그 메일의 받는 사람 칸(``sent_people`` — 받는 사람 · 참조 · 숨은참조)을 한 통씩 읽어 본다. 받는 사람 칸을 못 읽은
    메일(웹메일 편집 화면으로 쓰지 않은 메일)은 수신인 열로만 본 것이다. ``since`` 를 주면 그 시각(포함)부터의 메일만 본다 — 보기가
    새것부터라(``list --since`` 와 같은 자) 그보다 옛 줄이 서면 거기서 그 시각까지 다 본 것이다."""
    fetched = box.list_sent(count=SENT_TO_SCAN, start=args.start)
    rows = [s for s in fetched if since is None or (s.date and s.date >= since)]
    reached = since is not None and any(s.date and s.date < since for s in fetched)

    def matched(s) -> tuple[list, bool]:
        """(그 말이 든 받는 사람들, 받는 사람 칸을 다 읽었나)."""
        hits = [r for r in s.recipients if recipient_has(r, word)]
        if hits:
            return hits, True
        try:
            return [r for r in box.sent_people(s.unid) if recipient_has(r, word)], True
        except inbox.SessionExpired:
            raise                                   # 끊긴 세션은 명령 전체가 다시 세운다
        except inbox.MailboxError:
            return [], False
    with ThreadPoolExecutor(inbox.ORG_WORKERS) as pool:
        judged = list(pool.map(matched, rows))   # 답은 줄 차례대로 온다 — 새것부터
    return SentToTally([(s, hits) for s, (hits, _) in zip(rows, judged) if hits], len(rows), reached or len(fetched) < SENT_TO_SCAN,
                       sum(not whole for _, whole in judged), args.start + len(fetched))


def word_sent_to(args, word: str, since: str | None, t: SentToTally) -> None:
    """받는 사람 거르기를 말한다 — 걸린 줄 가운데 새것 ``--count`` 통, 끝 줄에 훑은 범위 · 걸린 수 · 수신인 열로만 본 수 · 이어 볼 자리와
    받는 사람 모두를 보는 길."""
    for s, hits in t.picked[:args.count]:
        print(f"{s.date} · 받는 분 {', '.join(person_word(r) for r in hits)} · {s.subject}{status_tail(s)} · {s.unid}")
    more = f" · 그 가운데 새것 {args.count}통만 보였다(--count 로 늘린다)" if len(t.picked) > args.count else ""
    reach = (f"{since} 부터 {'그 시각까지 다 본' if t.whole else '새것'} {t.seen}통" if since is not None
             else reach_word(args.start, t.seen, t.whole))
    print(f"— 보낸편지함 {reach}을 훑어 받는 사람 · 참조 · 숨은참조 거르기 「{word}」 에 걸린 메일 {len(t.picked)}통{more}"
          + (f" · 받는 사람 칸을 못 읽은 {t.blind}통은 수신인 열(첫 사람)로만 봤다" if t.blind else "")
          + ("" if t.whole else f" — 한 번에 {SENT_TO_SCAN}통까지 훑는다. 그 뒤는 같은 명령에 --start {t.next_start}"))
    print("— 받는 분 칸은 그 말이 든 사람만이다 — 그 메일의 받는 사람 모두는 read <unid>, 그 명단으로 다시 보내려면 "
          + LAST_FIND.format(unid="<unid>"))


def list_args(q: argparse.ArgumentParser) -> None:
    """목록의 인자 — 상자 하나 · 보일 창 · 거르기(--unread · --from · --to · --since)."""
    q.set_defaults(check=check_list_args)
    where = q.add_mutually_exclusive_group()
    where.add_argument("--folder", default=None)
    where.add_argument("--sent", action="store_true")
    where.add_argument("--drafts", action="store_true", help="임시보관함")
    q.add_argument("--count", type=int, default=None,
                   help=f"보일 줄 수 — 기본 {LIST_COUNT} · --unread 면 보일 안 읽음의 수 · --since 면 기본은 답의 크기에 드는 데까지")
    q.add_argument("--start", type=int, default=1, help="이 줄부터 — --since 면 그 목록의 차례(끝 줄이 다음 값을 댄다)")
    q.add_argument("--since", default=None,
                   help="이 서울 시각부터(그 시각 포함 · 「YYYY-MM-DD HH:MM」 · 초까지도) 온 메일을 받은편지함 · 모든 폴더 · 보낸편지함에 "
                        "걸쳐 새것부터 한 목록으로 — 줄마다 든 자리. 끝 줄이 가장 늦은 메일의 때 · 번호와 그 시각까지 다 봤나를 댄다. "
                        "--folder · --sent 와 주면 그 상자 안에서만, --unread · --from 은 받은 메일만 거른다. --sent --to 와 함께 주면 그 시각부터 "
                        "보낸 메일을 받는 사람으로 거른다")
    q.add_argument("--unread", action="store_true",
                   help=f"안 읽은 것만 — 받은편지함(--folder 를 주면 그 폴더 하나)을 새것부터 {SWEEP_SCAN} 줄까지 훑고 어디까지 봤나를 "
                        "낸다. 모든 폴더까지 보려면 --since 를 함께 준다")
    q.add_argument("--from", dest="sender", default="",
                   help="보낸 분의 이름 · 주소에 이 말이 글자 그대로 든 것만 — --unread 처럼 훑는다. 주소록의 영문 이름까지 모든 폴더에서 견주는 것은 "
                        "search --from 이다(폴더 줄의 주소는 모든편지함에서 채우고, 못 채운 줄은 이름으로만 거른다)")
    q.add_argument("--to", dest="recipient", default=None, metavar="말",
                   help=f"--sent 와만 — 받는 사람 · 참조 · 숨은참조의 이름 · 주소에 이 말이 든 보낸 메일만. 메일마다 받는 사람 칸을 한 번씩 "
                        f"읽어 한 번에 새것 {SENT_TO_SCAN}통까지 훑고, 그 뒤가 남으면 끝 줄이 다음 --start 를 댄다. --since 를 함께 주면 "
                        "그 시각부터의 보낸 메일만 본다")
