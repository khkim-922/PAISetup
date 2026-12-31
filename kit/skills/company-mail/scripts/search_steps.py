"""찾기의 답 끝에 붙는 말을 정한다 — 무엇을 어디서 찾았나, 0 건이면 무엇을 어떤 차례로 넓혀 다시 찾나, 이름이 같은 분이 여럿이면 어떻게 한 분만 보나. 검색 범위 · 칸의 이름과 그 사람 말도 든다. 「메일이 없다」가 아니라 「이 말로는 못 찾았다」로 말한다."""

from __future__ import annotations

import datetime

import ep_command as EP_COMMAND
import mail_people
from search_sieve import SenderMatch

TRASH_SCOPE = "trash"         # 검색 범위 trash 의 줄은 다 휴지통 메일이다 — 줄의 폴더 칸으로는 못 가린다(inbox.Found)
RECENT_SCOPES = ("all", "inbox")   # 색인 밖 새 메일을 직접 훑는 검색 범위 — 받은편지함 · 폴더 · 보낸편지함 보기가 드는 범위
SEARCH_FIELD_WORDS = {"subject": "제목", "body": "본문", "attachment": "첨부 이름"}
# 검색 범위 → 사람 말(0건 줄이 어디서 찾았나를 댄다). all 은 서버의 「전체」에 임시보관함을 더한 것이다
SCOPE_WORDS = {"all": "받은편지함 · 폴더 · 보낸편지함 · 임시보관함(휴지통 빼고)", "inbox": "받은편지함", "sent": "보낸편지함",
               "draft": "임시보관함", "star": "별표한 메일", "unread": "안 읽은 메일", "trash": "휴지통"}
SENT_STEP = "보낸 메일은 list --sent --to <받는 사람>"


def search_reach(args, fields, match: SenderMatch | None, lo: str, hi: str) -> str:
    """무엇을 어디서 찾았나 — 끝 줄과 0건 줄이 함께 쓴다."""
    parts = []
    if args.words and fields:
        parts.append(f"「{args.words}」{object_particle(args.words)} {' · '.join(SEARCH_FIELD_WORDS[f] for f in fields)}에서")
    if match:
        parts.append(f"보낸 분 {match.word()}")
    if lo or hi:
        parts.append(f"{lo[:16] if lo else '처음'} ~ {hi[:16] if hi else '지금'}")
    return " · ".join(parts)


def fresh_step(args, fields, hi: str) -> str:
    """막 온 메일의 본문 · 첨부 이름을 보는 걸음 — 검색 색인은 새 메일을 몇 시간 늦게 들고, 색인 밖 새 메일은 제목만 훑는다(``recent_hits``).
    제목만 찾았거나 하루 앞에서 끝나는 날짜 · 새 메일이 안 드는 범위의 찾기면 빈 글자."""
    day = f"{datetime.datetime.now(EP_COMMAND.SEOUL) - datetime.timedelta(days=1):%Y-%m-%d %H:%M}"
    if not set(fields) - {"subject"} or args.scope not in RECENT_SCOPES or (hi and hi < day):
        return ""
    return ("막 온 메일이면: 본문 · 첨부 이름은 검색에 몇 시간 늦게 든다(색인에 아직 없는 메일은 제목만 본다) — "
            f'list --since "{day}" 로 받아 read-many <unid …> 로 본문을 읽는다')


def widen_steps(args, fields, match: SenderMatch | None, lo: str, hi: str, more: bool = False) -> list[str]:
    """못 찾았을 때 넓힐 다음 걸음 — 안 본 쪽이 남았으면(``more``) 그것부터, 그다음 좁힌 것을 하나씩 푼다. 맨 앞이 가장 흔히 걸리는 것이다."""
    steps = []
    if more:
        steps.append(f"다음 쪽부터: 같은 명령에 --page {args.page + 1} — 낱말이 든 메일이 더 있는데 새것 한 쪽만 보낸 분 · 날짜로 걸렀다")
    if args.words and "body" not in fields:
        steps.append(f"본문까지: --field 를 빼고 search \"{args.words}\" (기본이 제목 · 본문이다)")
    if args.words and match:
        steps.append(f"낱말 없이 보낸 분으로만: search --from \"{match.said}\"" + (f" --since {lo[:10]}" if lo else ""))
    if match and match.addr and not match.people:
        steps.append(match.note or f"「{match.said}」 는 주소록에 없는 주소다 — 보낸 분 이름(메일 줄에 선 그대로)으로 --from 을 다시 준다")
    elif match and not match.people:
        steps.append(match.note or f"「{match.said}」 가 주소록에 그 이름 그대로 없다 — 영문 이름 · 주소의 일부로 --from 을 다시 준다")
    if match:
        steps.append(f"그분께 {SENT_STEP}")
    if lo or hi:
        steps.append("날짜를 넓혀: --since · --until 을 빼거나 넓힌다")
    if args.words:
        steps.append("다른 표기 · 띄어쓰기 · 더 짧은 낱말로(워크샵 · 워크숍 · 영문) — 낱말은 고른 글자 그대로 맞춘다")
        if "attachment" not in fields:
            steps.append(f"첨부 파일 이름에서: search \"{args.words}\" --field attachment")
        if step := fresh_step(args, fields, hi):
            steps.append(step)
    steps.append(f"지운 메일이면: search <낱말> --in {TRASH_SCOPE}")
    return steps


def homonym_note(match: SenderMatch | None) -> None:
    """보낸 분 말이 주소록의 여러 사람에게 맞으면 그 사람들을 대고 한 사람만 보는 길을 이른다 — 동명이인의 메일이 섞인 목록을 한
    사람의 것으로 읽지 않게."""
    if match and len(match.people) > 1:
        print(f"— ⚠ 「{match.said}」 는 주소록에 {len(match.people)} 명이다 — 그 사람들의 메일이 섞였을 수 있다. 다음: 한 사람만 보려면 "
              "--from 에 그 사람의 주소를 준다: " + " / ".join(mail_people.person_line(p) for p in match.people))


def print_zero(args, fields, match, lo: str, hi: str, where: str, more: bool = False) -> None:
    """0건 줄 — 무엇을 어디서 찾았나와 넓힐 다음 걸음. 「메일이 없다」 가 아니라 「이 말로 이 칸에서 못 찾았다」 로 말하게 한다."""
    print(f"— 0건 · 찾은 것: {search_reach(args, fields, match, lo, hi)} · 찾은 곳: {where}. 이 말 · 이 칸 · 이 범위로는 못 찾았다는 "
          "뜻이지 그런 메일이 없다는 뜻이 아니다 — 사람에게도 그렇게 말한다")
    for i, step in enumerate(widen_steps(args, fields, match, lo, hi, more), 1):
        print(f"  다음 {i}: {step}")


def object_particle(word: str) -> str:
    """목적격 조사 — 마지막 글자에 받침이 있으면 「을」, 없으면 「를」(한글이 아닌 끝은 「을」)."""
    last = word.strip()[-1:] or " "
    return "를" if "가" <= last <= "힣" and (ord(last) - ord("가")) % 28 == 0 else "을"
