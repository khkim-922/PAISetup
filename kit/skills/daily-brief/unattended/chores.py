"""때가 정해진 내 약속과 기한을 여쭙지 않고 내 일정에 넣어 보고 첫머리에 알리고, 누르시면 도로 뺀다 — 겹치는 일정 · 내 휴가 · 여러 분께 돌린 메일 · 앞뒤 두 주의 같은 이름이면 안 넣고 까닭을 카드에 남긴다.
일정함에 있는데 보고의 날 줄에 없는 일정은 목록으로만 대고, 적을지는 모델이 정한다(`missing_days`). 사람의 고름 「잔일 알아서 해 두기」가 켜져 있고 그 소개를 받으신 뒤에만 넣는다(그 가름은 `choices.enters`, 부르는 쪽은 `settle.py`).

    chores.py --dir <사용자 폴더> show          저절로 넣은 것들 — 열쇠 · 때 · 제목 · 지금 모습
    chores.py --dir <사용자 폴더> undo <열쇠>    그 하나를 일정에서 지운다 — 저절로 넣었거나 보고 창에서 눌러 넣으신 것만. 지운 것은 저절로 다시 넣지 않는다

때가 정해진 약속인가는 보고를 쓰는 모델이 메일을 읽고 정해, 그 카드에 정해졌다고 읽은 메일의 글을 그대로 적는다(「정해진 때」 칸). 코드는 사실만 댄다 — 그 글이 카드가 든 가장 늦은 메일에 정말 있고, 아는 주소에서 내 앞으로 온 메일이거나 내가 보낸 메일이고,
겹치는 일정도 내 휴가도 없고(휴가 결재와 일정함을 다 읽었을 때만 없는 것이다), 같은 것을 전에 넣은 적이 없고, 같은 이름의 일정이 앞뒤 두 주 안에 없어야 한다(옮겨진 약속이 두 벌로 선다). 하나라도 아니면 카드에 남고 사람이 누른다.
종료 값 — 0 · 1 못 지웠다 · 2 인자 · 3 사내 세션이 없다.
"""

from __future__ import annotations

import argparse
import contextlib
import dataclasses
import datetime as dt
import json
import pathlib
import re
import sys
import time
from collections.abc import Callable, Iterator

HERE = pathlib.Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent / "scripts"), str(HERE)]   # 같은 스킬의 바탕(scripts/)을 먼저 · 곁의 모듈 — `-I` 로 돌아도 싣는다
import card_rows as R
import cli
import clock as T
import records as L
import senders as SD
from accounts import tell_unread, title
from brief_cards import SETTLED_FIELD
from brief_inline import mails_in
from brief_kept import KEY_ROW
from brief_sections import KEPT_SECTION
from brief_put import Put, put_moment, span_words
from company import CALENDAR, EXIT_SESSION, NO_TIME, hand, my_events
from day_plan import DUE_LINE, EVENT_LINE
from finish import ALREADY, READY, preview_end, put_row
from gathered import MANY, TO_ME, Ahead, Mail
from mail_lines import bare, own_words
from oslock import OsLock
from put_press import UNDO_LOST, outcome, run_calendar
from secretary_base import home, utf8_out

DAY_HEADS = ("기한 · ", "드리기로 한 날 · ")      # 날만 정해진 일의 제목 — 그날의 빈 15분에 선다
DAY_SPAN = dt.timedelta(minutes=15)  # 날만 정해진 기한이 일정에서 차지하는 길이
FRESH = dt.timedelta(hours=12)                   # 이 안에 넣은 것은 방금 넣은 것이다 — 같은 보고를 다시 지어도 첫머리에 또 선다
CAL_S = 60  # 일정에서 뺄 때 일정 손 한 번의 시한(초)
KIN_DAYS = dt.timedelta(days=14)                 # 옮겨진 약속은 앞뒤 이만큼 안에서 찾는다
KIN_NAME = 4                                     # 한쪽이 다른 쪽에 든 이름도 같은 이름으로 볼 가장 짧은 글자 수
DAYS_SHOWN = (1, 7)                              # 날 줄이 드는 날 — 내일부터 이레(근무일 다섯이 든다)
TAG = re.compile(r"^(?:\[[^\]]*\]\s*)+")         # 일정 이름 앞에 회사 화면이 붙인 표 — 「[회의실 예약]」
DAYS_LOST = "일정함을 다 읽지 못했습니다"   # 「이 보고가 본 데」에 서는 줄의 머리
UNSURE_SAID = "저절로 넣다가 들어갔는지 확인하지 못했습니다 — 일정에서 먼저 봐 주세요"
Calendar = Callable[..., tuple[int | None, dict]]


# ── 넣는다 ───────────────────────────────────────────────────────────────────

def tend(rows: list[str], folder: pathlib.Path, ahead: Ahead, mail_of: Callable[[str], Mail | None], until: float,
         calendar: Calendar = run_calendar) -> None:
    """보고 글의 「일정 넣기」 줄마다 — 넣어도 되면 넣고 그 줄(할 몫이 그뿐이면 카드째)을 첫머리의 한 줄로 바꾸고, 아니면 까닭을 카드에 남긴다. `rows` 를 고친다."""
    done: list[str] = []
    for card in reversed(R.cards(rows)):            # 뒤에서부터 — 앞 카드의 자리가 안 흔들린다
        points: list[str] = []                      # 까닭은 카드를 다 훑은 뒤에 단다 — 줄이 늘면 아직 안 본 줄의 자리가 밀린다
        for i in range(card.end - 1, card.at, -1):
            put, _ = put_row(rows[i])
            if put is None or put.key or time.monotonic() >= until:   # 때를 넘기면 남은 것은 카드에 둔다 — 한 번 누르시면 들어간다
                continue
            try:
                words, why = settle(rows, card, i, put, folder, ahead, mail_of, until, calendar)
            except cli.Stop as stop:                # 이 한 줄만 남긴다 — 앞서 넣은 것의 줄과 「빼기」가 함께 버려지지 않게
                words, why = None, f"여쭙는 까닭 — 확인하지 못했습니다({stop.line})"
            if words is None:
                points += [why] if why else []
                continue
            done[:0] = words
            whole = R.stands_alone(rows, card, i)
            if line := day_line(put, whole) if words else "":
                n = R.add_day(rows, line)
                card, i = dataclasses.replace(card, at=card.at + n, end=card.end + n), i + n
            if whole:
                R.drop_card(rows, card)
                break
            before = len(rows)
            R.drop_row(rows, i)
            card = dataclasses.replace(card, end=card.end - (before - len(rows)))
        else:
            R.add_points(rows, card, points[::-1])
    if done:
        R.head_section(rows, KEPT_SECTION, done)


def settle(rows: list[str], card: R.Card, i: int, put: Put, folder: pathlib.Path, ahead: Ahead, mail_of, until: float, calendar: Calendar) -> tuple[list[str] | None, str]:
    """「일정 넣기」 하나의 끝 — (첫머리에 설 줄(사용자가 지우신 것이면 빈 것), "") 이면 카드에서 뺀다 · (None, 까닭) 이면 카드에 남는다."""
    ledger = L.read_ledger(folder)
    if known := seen_before(ledger, put, mails_in("\n".join(rows[card.at:card.end]))):
        return again(known, put, calendar)
    mail, why = grounds(rows, card, put, ahead, mail_of)
    if mail is not None and not SD.known(how := SD.hows(folder, [mail])[mail.unid]):
        mail, why = None, SD.FACTS[how]
    if mail is None:
        return None, f"여쭙는 까닭 — {why}" if why else ""
    mine = dataclasses.replace(put, private=True, place=put.place if put.place and "".join(put.place.split()) in "".join(mail.text.split()) else "")
    code, answer = calendar(mine, True)
    state, key = preview_end(code, answer)
    if state != READY or answer.get("clash"):
        return None, ""                             # 겹침 · 이미 있음 · 못 봄은 뒤의 걸음(`finish.stamp_puts`)이 카드에 적는다
    if kin := kin_of(put, until):
        return None, f"여쭙는 까닭 — {kin}"
    return enter(folder, dataclasses.replace(mine, key=key), mail, said_time(rows, card), calendar)


def name_key(name: str) -> str:
    """일정의 이름을 견줄 꼴 — 기한의 머리 · 괄호 · 빈칸 · 부호를 걷는다."""
    return re.sub(r"[\W_]+", "", re.sub(r"\([^)]*\)", "", name.removeprefix(DAY_HEADS[0]).removeprefix(DAY_HEADS[1]))).casefold()


def missing_days(rows: list[str], until: float) -> list[str]:
    """내일부터의 내 일정 가운데 날 줄에 안 선 것을 모델에게 댄다 — 빠지면 창의 다섯 날이 빈 때로 보여 그 위에 약속을 잡으시게 된다. 일부러 뺐나 빠뜨렸나는 모델이 정한다.
    일정함을 다 못 읽었으면 읽은 만큼 대고 그렇다고 보고에 적는다."""
    today = T.seoul_now().date()
    try:
        events, why = my_events(*(today + dt.timedelta(days=n) for n in DAYS_SHOWN), until) if time.monotonic() < until else ([], NO_TIME)
    except cli.Stop as stop:
        events, why = [], stop.line
    tell_unread(rows, DAYS_LOST, why, "다섯 날에 빠진 약속이 있을 수 있습니다")
    said = [f"경고: 일정함을 다 못 읽었다({why}) — 「일정:」 줄에 없는 때를 비었다고 말하지 않는다"] if why else []
    if left := unlisted(rows, events):
        said.append(f"경고: 일정함에 있는데 이 글의 그날 줄에 없다 — {' / '.join(left)}. 그날 서는 것이면 이 줄을 제목 밑에 옮기고, 취소됐거나 거절하신 것처럼 일부러 뺀 것이면 그대로 둔다")
    return said


def unlisted(rows: list[str], events: list[dict]) -> list[str]:
    """보고의 그날 줄에 이름이 안 선 일정마다 「일정:」 줄 — 비서가 넣은 기한 · 안내의 머리를 단 것은 안 센다."""
    left, flat = [], [(r, re.sub(r"[\W_]+", "", r).casefold()) for r in rows]
    for e in events:
        name = " ".join(TAG.sub("", str(e.get("title") or "")).replace("|", " ").split())
        key = name_key(name)
        if key and not name.startswith(DAY_HEADS) and not any(e["day"] in r and key in letters for r, letters in flat):
            left.append(f"{EVENT_LINE}: {e['start']} | {e['end']} | {name}")
    return left


def kin_of(put: Put, until: float) -> str:
    """앞뒤 두 주 안에 같은 이름의 일정이 이미 있나 — 있으면(또는 일정을 다 못 봤으면) 사람에게 할 말, 없으면 빈 글."""
    day, name = put_moment(put.start).date(), name_key(put.title)
    try:
        events, why = my_events(max(day - KIN_DAYS, T.seoul_now().date()), day + KIN_DAYS, until)
    except cli.Stop as stop:
        return f"일정에 이미 있는지 확인하지 못했습니다({stop.line})"
    for e in events:
        short, long = sorted((name, name_key(str(e.get("title") or ""))), key=len)
        if short and (short == long or (len(short) >= KIN_NAME and short in long)):
            return f"같은 이름의 일정 「{e['title']}」이 {T.day_words(dt.date.fromisoformat(e['day']))} {e.get('when') or ''}에 이미 있습니다. 옮겨진 것이면 그 일정을 고치시면 됩니다"
    return f"일정에 이미 있는지 확인하지 못했습니다({why})" if why else ""


def day_line(put: Put, alone: bool) -> str:
    """넣은 것이 보고의 다섯 날에 설 줄 — 약속은 제 때에, 날만 정해진 기한은 카드가 함께 빠질 때(`alone`)만. 카드가 남으면 그 기한은 카드가 든다."""
    title = " ".join(put.title.replace("|", " ").split())
    if put.title.startswith(DAY_HEADS):
        return f"{DUE_LINE}: {put.start[:10]} | {title.partition(' · ')[2]}" if alone else ""
    return f"{EVENT_LINE}: {put.start} | {put.end} | {title}"


def seen_before(ledger: dict, put: Put, unids: list[str]) -> tuple[str, dict] | None:
    """전에 저절로 넣었거나, 넣었다가 빼신 적이 있는 같은 약속 — 같은 때이고, 제목이 같거나 같은 메일에서 나왔다. (열쇠, 기록)."""
    return next(((k, r) for k, r in ledger.items() if isinstance(r, dict) and (r.get("auto") or r.get("state") == L.UNDONE) and r.get("start") == put.start
                 and (r.get("title") == put.title or r.get("mail") in unids)), None)


def again(known: tuple[str, dict], put: Put, calendar: Calendar) -> tuple[list[str] | None, str]:
    """전에 넣은 것이 또 카드에 섰다 — 방금 넣은 것이면 첫머리에 다시 대고, 사용자가 지우셨으면 조용히 뺀다. 전에 말씀드린 것과 됐는지 몰랐던 것은 카드에 남긴다 — 새 소식이 있어 다시 섰을 수 있다."""
    key, row = known
    if put.title.startswith(DAY_HEADS) and row.get("title") != put.title and row["state"] in (L.ADDED, L.UNDONE):   # 한 메일이 같은 날까지의 일을 둘 청하기도 한다
        return None, f"여쭙는 까닭 — 같은 메일의 같은 날로 「{row['title']}」을 {'넣어 두었습니다' if row['state'] == L.ADDED else '넣었다가 빼셨습니다'}. 다른 일이면 눌러 넣어 주세요"
    if row["state"] in (L.UNSURE, L.ENTERING):
        return None, UNSURE_SAID
    if row["state"] == L.UNDONE:
        return [], ""
    at = T.parse(row.get("at"))
    fresh = row["state"] == L.ADDED and at is not None and T.seoul_now() - at < FRESH and preview_end(*calendar(put, True))[0] == ALREADY
    return ([row["line"], KEY_ROW.format(key=key, start=row["start"])] if fresh else None), ""


def said_time(rows: list[str], card: R.Card) -> str:
    """카드의 「정해진 때」에 적힌 메일의 글 — 없으면 빈 글."""
    return next((v.strip(" 「」\"“”") for _, k, v in R.facts(rows, card) if k == SETTLED_FIELD), "")


def grounds(rows: list[str], card: R.Card, put: Put, ahead: Ahead, mail_of) -> tuple[Mail | None, str]:
    """그 약속이 기댄 메일 — 넣어도 될 만큼 정해졌으면 (그 메일, ""), 아니면 (None, 까닭)."""
    start, end = put_moment(put.start), put_moment(put.end)
    said = said_time(rows, card)
    if not flat(said):
        return None, ""                             # 모델이 정해진 때로 안 읽었다 — 누르시면 들어간다
    if start <= T.seoul_now():
        return None, "시작 시각이 지났습니다"
    if any(label == R.ASK_FIELD for _, label, _ in R.facts(rows, card)):
        return None, "먼저 고르실 것이 있습니다"
    if away := ahead.my_leave(start, end):
        return None, f"그때 휴가이십니다({away})"
    if ahead.mine_why:
        return None, f"그때 휴가이신지 확인하지 못했습니다({ahead.mine_why})"
    got = [m for u in mails_in("\n".join(rows[card.at:card.end])) if (m := mail_of(u))]
    if not got:
        return None, "근거가 된 메일을 확인하지 못했습니다"
    mail = max(got, key=lambda m: m.at)
    if newer := next((m for m in ahead.mails if m.at > mail.at and bare(m.title) == bare(mail.title)), None):
        return None, f"뒤에 온 메일이 있습니다({newer.at[5:16]} {newer.who})"
    if mail.sender and SD.address_of(mail.sender) == ahead.me.get("email", "").casefold():
        return None, "써 두신 글입니다 — 보내셨는지 확인하지 못했습니다"
    if mail.sender and (mail.role != TO_ME or mail.people is None or len(mail.people) >= MANY):
        return None, "여러 분께 돌린 메일이거나 참조로 받으신 메일입니다"
    if flat(said) not in flat(f"{mail.title} {own_words(mail.text)}"):
        return None, "정해졌다고 적은 글을 그 메일에서 찾지 못했습니다"
    if start.day not in numbers(said) or not (put.title.startswith(DAY_HEADS) or tells_hour(said, start)):
        return None, "정해졌다고 적은 글에 이 날짜와 시각이 보이지 않습니다"
    return mail, ""


def numbers(words: str) -> set[int]:
    """글에 선 수들."""
    return {int(n) for n in re.findall(r"\d+", words)}


def tells_hour(words: str, at: dt.datetime) -> bool:
    """그 시(24시 꼴이든 12시 꼴이든)가 글에 있나."""
    return bool({at.hour, (at.hour - 1) % 12 + 1} & numbers(words))


def flat(words: str) -> str:
    """글을 견줄 꼴 — 빈칸과 부호를 걷는다."""
    return re.sub(r"[\W_]+", "", words).casefold()


def settled(folder: pathlib.Path) -> frozenset[str]:
    """저절로 넣었거나 넣은 것을 빼신 메일들의 번호 — 그 메일의 약속은 보고에 다시 안 선다."""
    return frozenset(r["mail"] for r in L.read_ledger(folder).values() if isinstance(r, dict) and r.get("auto") and r.get("mail") and r.get("state") in (L.ADDED, L.UNDONE))


def enter(folder: pathlib.Path, put: Put, mail: Mail, said: str, calendar: Calendar) -> tuple[list[str] | None, str]:
    """넣는다 — 「넣는 중」을 먼저 적고 한 번만 부른다. 들어갔는지 모르면 다시 부르지 않고 카드에 그렇다고 남긴다."""
    row = {"state": L.ENTERING, "said": "", "at": T.stamp(T.seoul_now()), "title": put.title, "start": put.start, "end": put.end,
           "auto": True, "mail": mail.unid, "handle": "", "line": line_of(put, mail, said)}
    with ledger_held(folder) as ledger:
        if ledger is None:
            return None, ""
        if put.key in ledger and ledger[put.key].get("state") in (L.ENTERING, L.ADDED, L.UNSURE):
            return None, ""                         # 그 열쇠는 이미 누르셨다 — 두 번 넣지 않는다
        ledger[put.key] = row
        L.write_ledger(folder, ledger)
        code, answer = calendar(put, False)
        row["state"], row["said"] = outcome(code, answer, "", ledger)
        row["handle"] = str((answer.get("event") or {}).get("handle") or "")
        L.write_ledger(folder, ledger)
    if row["state"] == L.ADDED:
        return [row["line"], KEY_ROW.format(key=put.key, start=put.start)], ""
    return None, UNSURE_SAID if row["state"] == L.UNSURE else ""


@contextlib.contextmanager
def ledger_held(folder: pathlib.Path) -> Iterator[dict | None]:
    """넣은 기록을 혼자 쥔다 — 다른 손이 고치는 중이면 None(이번에는 저절로 넣지 않는다)."""
    lock = OsLock(folder / L.LEDGER_LOCK)
    if not lock.take():
        yield None
        return
    try:
        yield L.read_ledger(folder)
    finally:
        lock.release()


def line_of(put: Put, mail: Mail, said: str) -> str:
    """첫머리의 한 줄 — 무엇을 언제 넣었나와, 때가 정해졌다고 읽은 그 메일의 글(`said`)."""
    day, quote = put.title.startswith(DAY_HEADS), " ".join(re.sub(r"[`\[\]{}*|「」]", " ", said).split())
    when = span_words(put.start, put.end)
    guessed = "" if tells_hour(said, put_moment(put.end)) else f". 끝나는 시각은 그 글에 없어 {put.end[11:16]}까지로 잡았습니다"
    who = f"{mail.who} 님 메일" if mail.sender else "보내신 메일"
    source = f"[{mail.who + ' ' if mail.sender else ''}「{title(mail)}」](mail:{mail.unid})"
    return (f"- **{put.title}** — {when.split(' ')[0]} {when.split(' ')[1]}에 표시해 두었습니다. {who}에 「{quote}」라고 적혀 있습니다 {source}" if day else
            f"- **{put.title}** — {when} 일정에 넣었습니다. {who}에 「{quote}」라고 적혀 있고 그 시각이 비어 있었습니다{guessed} {source}")


# ── 되돌린다 ──────────────────────────────────────────────────────────────────

def undo(folder: pathlib.Path, key: str) -> tuple[bool, str]:
    """여기서 넣은 것 하나 — 저절로든, 보고 창에서 누르셨든 — 를 일정에서 지운다 — (됐나, 사람에게 할 말). 지운 것은 기록에 남아 저절로 다시 넣지 않는다."""
    with ledger_held(folder) as ledger:
        if ledger is None:
            return False, "다른 일정을 넣는 중입니다 — 잠시 뒤 다시 눌러 주세요"
        row = ledger.get(key)
        if not isinstance(row, dict) or row.get("state") == L.ALREADY:
            return False, "제가 넣은 일정이 아닙니다"
        if row["state"] == L.UNDONE:
            return True, "이미 일정에서 뺐습니다"
        if row["state"] != L.ADDED or not row.get("handle"):
            return False, "들어갔는지 확인하지 못한 일정입니다 — 일정에서 직접 봐 주세요"
        code, out = hand(CALENDAR, ["delete", "--handle", row["handle"]], CAL_S)
        state = state_in(out)
        if state in ("deleted", "gone"):
            row["at"] = T.stamp(T.seoul_now())
            row["state"], row["said"] = L.UNDONE, f"일정에서 뺐습니다 ({T.moment_words(T.seoul_now())})"
            L.write_ledger(folder, ledger)
            return True, row["said"]
    if code == EXIT_SESSION:
        raise cli.Stop("사내 로그인이 끊겨 빼지 못했습니다", EXIT_SESSION)
    return False, ("넣은 뒤에 그 일정을 고치셔서 지우지 않았습니다 — 일정에서 직접 지워 주세요" if state == "moved" else UNDO_LOST)


def state_in(out: str) -> str:
    """일정 손이 낸 JSON 의 끝 낱말 — 꼴이 아니면 빈 글."""
    try:
        got = json.loads(out)
    except ValueError:
        return ""
    return str(got.get("state") or "") if isinstance(got, dict) else ""


def show(folder: pathlib.Path) -> list[str]:
    """저절로 넣은 것들 — 새것부터 한 줄씩."""
    rows = sorted(((k, r) for k, r in L.read_ledger(folder).items() if isinstance(r, dict) and r.get("auto")), key=lambda x: x[1].get("at", ""), reverse=True)
    words = {L.ADDED: "넣었다", L.UNDONE: "도로 뺐다", L.UNSURE: "들어갔는지 모른다", L.ENTERING: "들어갔는지 모른다"}
    return [f"- {k} · {span_words(r['start'], r['end'])} · {r['title']} · {words.get(r['state'], '못 넣었다')}" for k, r in rows] or ["저절로 넣은 것이 없다"]


def main(argv: list[str] | None = None) -> int:
    """`show` · `undo` 를 부르고 끝을 말한다."""
    utf8_out()
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--dir", action=cli.Once, metavar="폴더", help="사용자 폴더")   # 창 곁의 손은 맨 뒤에 붙인다(`call_hand.run_unattended`)
    ap.add_argument("verb", choices=("show", "undo"))
    ap.add_argument("key", nargs="?", metavar="열쇠", help="undo 가 지울 하나")
    args = ap.parse_args(argv)
    if (args.verb == "undo") != bool(args.key):
        ap.error("undo 는 열쇠 하나를, show 는 열쇠 없이 받는다")
    folder = pathlib.Path(args.dir) if args.dir else home()
    try:
        if args.verb == "show":
            cli.say(show(folder))
            return 0
        ok, said = undo(folder, args.key)
        cli.say([said])
        return 0 if ok else 1
    except cli.Stop as stop:
        cli.say([stop.line])
        return stop.code


if __name__ == "__main__":
    raise SystemExit(main())
