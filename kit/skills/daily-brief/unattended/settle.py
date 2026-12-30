"""AI 가 쓴 보고 글을 창에 띄우기 앞서 회사의 사실에 차례로 대어 마무리한다 — 어느 걸음을 어떤 차례로 하나, 회사를 부르는 걸음을 몇 초까지만 시작하나가 여기서 정해지고, 한 걸음이 넘어져도 그 걸음만 빼고 보고는 선다. 걸음마다 하는 일은 곁의 손이 든다.

    settle.py --dir <사용자 폴더> --text <보고 글 파일>      →  {"text": "…", "warnings": ["경고: …"]}

걸음마다 하는 일은 곁의 손이 든다 — 모르는 주소에서 온 메일(`guard`) · 한 번만 알리는 규정과 소식지(`rules`) · 올라온 보고의 자료(`digging`) · 걸린 분들의 직책과 조직(`faces`) · 회의 참석자의 때(`seats`) · 보낼 글(`outgoing`) · 저절로 넣는 약속과 날 줄에서 빠진 약속(`chores`) · 빠진 메일과 못 연 첨부(`accounts`) · 뉴스 브리핑을 받으시나(`news`). 한 걸음이 넘어지면
그 걸음만 없던 것이 되고 보고는 선다. 시간이 다 되면 회사를 부르는 남은 걸음은 건너뛴다. 저절로 넣는 걸음은 사람이 소개를 받으신 뒤에만 돌고, 아직이면 그 소개를 글 첫머리에 세운다.
종료 값 — 0 · 1 보고 글을 못 읽었다 · 2 인자.
"""

from __future__ import annotations

import argparse
import functools
import json
import pathlib
import sys
import time
from collections.abc import Callable

HERE = pathlib.Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent / "scripts"), str(HERE)]   # 같은 스킬의 바탕(scripts/)을 먼저 · 곁의 모듈 — `-I` 로 돌아도 싣는다
import accounts
import card_rows as R
import choices as CH
import chores
import cli
import company
import desk
import desk_words
import digging
import faces
import gathered as G
import guard
import material
import news
import outgoing
import rules
import seats
import senders
from brief_reports import lock_held
from brief_sections import INTRO_SECTION, section_span
from clock import utc_now
from secretary_base import utf8_out
from unattended_const import CLI_COPILOT

START_BY_S = 60.0                                # 회사를 부르는 걸음은 이 안에 시작한 것만 한다 — 부르는 쪽의 시한(`finish.SETTLE_TIMEOUT_S`) 안에 늘 답한다
OWN_MODEL = "Copilot 에 정해 두신 모델"
TEXT_UNREAD = "보고 글을 못 읽었다({src}: {why}). 다음: 그 파일의 자리를 확인하고 다시 부른다"


def settle(text: str, folder: pathlib.Path) -> tuple[str, list[str]]:
    """보고 글 → (고친 글, 모델에게 할 말들)."""
    until = time.monotonic() + START_BY_S
    rows, warns = text.split("\n"), []
    got = G.now_or_fresh(folder)
    material.fill(folder, got)

    def step(name: str, work: Callable[[list[str]], list[str] | None]) -> None:
        """한 걸음 — 넘어지면 그 걸음이 고친 것을 버리고 그렇다고 댄다."""
        mine = list(rows)
        try:
            warns.extend(work(mine) or [])
            rows[:] = mine
        except cli.Stop as stop:
            warns.append(f"경고: 「{name}」 걸음을 못 했다 — {stop.line}")
        except Exception as exc:   # noqa: BLE001 — 덧붙이는 걸음 하나가 넘어져 보고를 못 짓는 일이 더 크다
            warns.append(f"경고: 「{name}」 걸음을 못 했다({type(exc).__name__}: {exc})")

    @functools.cache
    def mail_of(unid: str) -> G.Mail | None:
        """그 번호의 메일 — 챙겨 둔 것, 없으면 시간이 남았을 때만 한 번 읽는다(걸음 셋이 나눠 쓴다)."""
        return got.of(unid) or (G.mail_from(company.letter_of(unid)) if time.monotonic() < until else None)

    def calendars(asked: dict[str, str], day: str) -> tuple[list[dict], list[str], list[str], list[str]]:
        """그분들의 그날 — 시간이 다 됐으면 못 본 것이다."""
        return company.calendars(asked, day, until)

    step("모르는 주소 살피기", lambda r: guard.check(r, folder, got))
    step("바뀐 규정 가리기", lambda r: rules.settle(r, folder))
    step("소식지 가리기", lambda r: rules.letters(r, folder, got))
    step("올라온 보고의 자료 대기", lambda r: digging.check(r, folder))
    step("걸린 분들 알아보기", lambda r: faces.check(r, folder, got, mail_of))
    step("보낼 글 살피기", lambda r: outgoing.check(r, got, mail_of))
    step("참석자의 때 보기", lambda r: seats.check(r, got, calendars))
    if CH.enters(folder):
        step("정해진 약속 넣기", lambda r: chores.tend(r, folder, got, mail_of, until))
    elif CH.introduces(folder):
        step("소개 세우기", lambda r: None if section_span(r, INTRO_SECTION)[0] is not None else R.head_section(r, INTRO_SECTION, CH.intro_rows()))
    step("빠진 일정 대기", lambda r: chores.missing_days(r, until))
    step("못 읽은 휴가 대기", lambda r: accounts.tell_unread(r, accounts.LEAVES_LOST, got.away_why, "여기 안 적힌 휴가가 있을 수 있습니다"))
    step("어디까지 봤나 적기", lambda r: accounts.looked(r, got, desk_words.sights(desk.seen(folder))))
    step("빠진 메일 세기", lambda r: accounts.count(r, got, senders.strange(folder), made_by(folder), rules.sight(folder), chores.settled(folder)))
    step("바깥 주소를 글자로", lambda r: guard.dull(r, got))
    step("뉴스 브리핑 알리기", lambda r: news.tend(r, folder, until))
    return "\n".join(rows), warns


def made_by(folder: pathlib.Path) -> str:
    """시계가 띄운 보고가 지금 짓는 중이고 Copilot 이면 어느 단계로 짓나 — 계정마다 되는 단계가 달라 보고에 적는다. 그 밖에는 빈 글."""
    held = lock_held(folder, utc_now())
    return (held.get("model") or OWN_MODEL) if held and held.get("cli") == CLI_COPILOT else ""


def main(argv: list[str] | None = None) -> int:
    """글을 읽어 마무리하고 JSON 을 낸다."""
    utf8_out()
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--dir", action=cli.Once, required=True, metavar="폴더", help="사용자 폴더")
    ap.add_argument("--text", required=True, type=pathlib.Path, metavar="파일", help="보고 글")
    args = ap.parse_args(argv)
    try:
        written = args.text.read_bytes().decode("utf-8")
    except (OSError, ValueError) as exc:
        cli.say([TEXT_UNREAD.format(src=args.text, why=type(exc).__name__)])
        return 1
    text, warns = settle(written, pathlib.Path(args.dir))      # 줄끝은 창을 짓는 손(`window.received`) 한 자리가 맞춘다
    print(json.dumps({"text": text, "warnings": warns}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
