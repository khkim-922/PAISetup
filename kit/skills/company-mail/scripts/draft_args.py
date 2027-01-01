"""`draft` 명령의 인자를 거른다 — 출발에 안 맞는 번호 · 바꿀 것, 빠진 제목 · 받는 사람 · 글, 틀린 조각 · 문서 열쇠를 메일함에 닿기 전에 막고, 읽은 글과 첨부를 한 묶음(`DraftInput`)으로 넘긴다."""

from __future__ import annotations

import argparse
import re
from typing import NamedTuple

import first_picture as FIRST_PICTURE
import mail_people
from draft_options import OPTION_FLAGS, send_at_of
from draft_tables import DRAFT_CHANGES, DRAFT_STARTS, ON_SCREEN, OTHER_WAY_NEXT, Start, draft_map, flag_forms, given_changes
from draft_text import body_view, is_document
from given_files import BODY_STYLE, addresses, attach_paths, floor_text, need_page, read_body
from inbox import is_unid
from mail_facts import JSON_FLAG
from mail_find import DEFAULT_SCAN, unid_shape
from mail_stop import EXIT_CONFIG, EXIT_FAIL, Stop
from screen_hand import DRAFT_HAND


class DraftInput(NamedTuple):
    """짓기의 인자가 든 글 · 파일 — 거름(``check_draft_args``)이 한 번 읽고 계획이 받아 쓴다. ``picture`` · ``picture_html`` 만 찍은 뒤에 선다."""
    body: tuple        # ``read_body`` 의 (나갈 HTML, 평문, HTML 파일이었나) — 글을 안 줬으면 (None, "", False)
    swaps: list        # ``swaps_of``
    inserts: list      # ``inserts_of``
    cuts: list         # ``cuts_of``
    attach: list       # ``attach_paths``
    addresses: dict    # ``draft_addresses``
    page: str = ""     # ``picture_page`` — 첫 그림을 찍을 지면의 글. ``--picture`` 를 안 줬으면 빈 글자
    picture: bytes | None = None   # 글 아래 세울 첫 그림(PNG) — 안 세우거나 못 찍었으면 None(``with_picture``)
    picture_html: str | None = None   # 그 그림 덩이의 HTML — 걷기(``--no-picture``)면 빈 글자, 그림을 안 건드리면 None


def check_draft_args(args) -> None:
    """임시메일 짓기의 인자가 서나 — 세션 · 메일함에 닿기 전에 가린다. 출발과 바꿀 것이 표에 맞나, 빠진 값 · 없는 파일 ·
    같은 글로 바꾸기 같은 인자의 꼴을 다 본다. 읽은 글 · 조각 · 첨부 · 받는 사람 주소는 ``args.inputs``(``DraftInput``)에 둔다 — 계획이
    받아 쓴다. 메일함을 봐야 아는 것(원래 메일이 어디 있나 · 주소록에 서나)은 짓는 쪽이 본다."""
    start = DRAFT_STARTS[args.start]
    refuse_wrong_unid(args, start)
    refuse_wrong_changes(args, start)
    addresses = draft_addresses(args)
    refuse_missing(args, start, addresses["to"] or getattr(args, "to_group", None))   # 받는 사람 칸에 들 것 — 사람이든 배포그룹이든
    send_at_of(args)                                 # 예약 시각의 꼴 · 지난 시각 — 분 눈금은 화면의 값이라 저장하는 손이 가린다
    body = read_body(args, "메일 글") if args.body_file or args.html_file or args.start not in ON_SCREEN else (None, "", False)
    page = picture_page(args, body[0]) if args.picture else ""
    swaps, inserts, cuts = swaps_of(args), inserts_of(args), cuts_of(args)
    refuse_wrong_ecm_keys(args)
    args.inputs = DraftInput(body, swaps, inserts, cuts, attach_paths(args.attach, to_draft=True), addresses, page)


def picture_page(args, html: str | None) -> str:
    """``--picture`` 가 준 지면의 글 — 그 그림이 설 사람의 글(``html``)이 문서 꼴이거나 없으면 Stop(2). 임시메일은 글이 이미 서 있어 안 줘도 된다."""
    page = need_page(*args.picture, "--picture", FIRST_PICTURE.VIEWS)
    if (html is None and args.start != "draft") or (html is not None and is_document(html)):
        raise Stop(EXIT_CONFIG, "--picture 는 사람에게 쓴 글 아래 선다 — 글을 --body-file 이나 HTML 조각(--html-file)으로 함께 준다")
    return page


def refuse_wrong_ecm_keys(args) -> None:
    """``--attach-ecm`` 에 문서 열쇠의 꼴이 아닌 것이 들었으면 Stop(2)."""
    for key in args.attach_ecm or ():
        if not re.fullmatch(r"[0-9A-Fa-f]{16}", key.strip()):
            raise Stop(EXIT_CONFIG, f"문서함 문서 열쇠(16 자리 hex)가 아니다: {key!r} — 스킬 company-ecm 의 list · 메일 attachment --save 가 낸다")


def refuse_wrong_unid(args, start: Start) -> None:
    """출발(``start``)이 받는 unid 와 준 것이 어긋나면 Stop — 받는 출발인데 없다 · 안 받는 출발인데 줬다 · 꼴이 아니다."""
    if start.takes and args.start not in ON_SCREEN:
        raise Stop(EXIT_FAIL, f"{start.word}은 편집 화면에서 짓는데 화면 손({DRAFT_HAND})의 출발 표에 없다 — 설치를 다시 돌린다")
    if start.takes and not args.unid:
        raise Stop(EXIT_CONFIG, f"{start.word}은 {start.takes}의 unid 를 받는다 — draft {args.start} <unid>")
    if not start.takes and args.unid:
        raise Stop(EXIT_CONFIG, f"{start.word}은 unid 를 안 받는다 — 답장 · 전달 · 재사용은 reply · all · forward · reuse, 임시메일 고치기는 draft")
    if args.unid:
        unid_shape(args.unid)


def refuse_wrong_changes(args, start: Start) -> None:
    """바꿀 것이 출발(``start``)에 서지 않으면 Stop — 그 출발에 없는 손가락 · 빈 제목 · 임시메일 고치기인데 고칠 것이 없다."""
    given = given_changes(args)
    for k in given:
        c = DRAFT_CHANGES[k]
        if args.start not in c.starts:
            raise Stop(EXIT_CONFIG, f"{start.word}에는 「{c.word.split(' — ')[0]}」 손가락이 없다 — {c.elsewhere}\n{OTHER_WAY_NEXT}", stepped=True)
    if args.subject is not None and not args.subject.strip():
        raise Stop(EXIT_CONFIG, "제목을 비울 수 없다")
    if args.start == "draft" and not given:
        raise Stop(EXIT_CONFIG, "고칠 것이 없다 — 바꿀 것을 하나는 준다(draft --help 의 지도)")


def refuse_missing(args, start: Start, to) -> None:
    """꼭 줄 것이 빠졌으면 Stop — 새 메일의 제목 · 받는 사람 · 글, 전달과 받는 사람 칸 갈기의 받는 사람(``to``)."""
    missing = [] if args.start in ON_SCREEN else [word for word, have in (
        ("제목(--subject)", args.subject), ("받는 사람(--to · --to-file · --to-group)", to),
        ("글(--body-file · --html-file)", args.body_file or args.html_file)) if not have]
    if missing:
        raise Stop(EXIT_CONFIG, f"{start.word}에 꼭 줄 것이 빠졌다 — {' · '.join(missing)}")
    if args.start == "forward" and not to:
        raise Stop(EXIT_CONFIG, "전달은 받는 사람을 --to · --to-group 으로 준다 — 웹메일 화면이 받는 사람을 비워 연다")
    if "to" in (args.replace or ()) and not to:
        raise Stop(EXIT_CONFIG, "받는 사람 칸은 비울 수 없다 — --replace to 에는 --to · --to-group 으로 사람을 준다")


def draft_addresses(args) -> dict[str, list[str]]:
    """칸(``to`` · ``cc`` · ``bcc``)마다 준 주소 — 앞 칸에 든 주소는 뒤 칸에서 뺀다. 주소 파일이 없으면 Stop."""
    to = addresses(args.to, args.to_file)
    taken = {a.casefold() for a in to}
    cc = [a for a in addresses(args.cc, args.cc_file) if a.casefold() not in taken]
    taken |= {a.casefold() for a in cc}
    bcc = [a for a in addresses(args.bcc, args.bcc_file) if a.casefold() not in taken]
    return {"to": to, "cc": cc, "bcc": bcc}


def swaps_of(args) -> list[list[str]]:
    """바꿀 조각들 — [옛 글, 새 글]. 파일로 준 것은 BOM · 끝 줄바꿈을 걷는다(편집기 · 파워셸이 붙인 것이라 글이 아니다)."""
    pairs = [list(p) for p in args.swap or ()]
    for old_file, new_file in args.swap_file or ():
        pairs.append([floor_text(f, "조각 파일") for f in (old_file, new_file)])
    for old, new in pairs:
        if not old.strip():
            raise Stop(EXIT_CONFIG, "바꿀 조각이 비었다 — 본문에 보이는 글자를 준다")
        if old == new:
            raise Stop(EXIT_CONFIG, f"「{old}」 를 같은 글로 바꾸려 했다 — 고칠 것이 아니다")
    return pairs


def nth_of(values: list, flag: str, shape: str) -> int | None:
    """``--insert-after`` · ``--cut`` 끝의 몇째 — 안 주면 None(꼭 한 번 나와야 한다). 1 보다 작거나 수가 아니면 Stop."""
    if len(values) == 2:
        return None
    if len(values) == 3 and is_unid(values[2]):
        raise Stop(EXIT_CONFIG, f"{flag} 가 메일 번호({values[2]})까지 받았다 — 메일 번호를 {flag} 앞에 둔다")
    if len(values) != 3 or not re.fullmatch(r"[0-9]+", values[2]) or int(values[2]) < 1:
        raise Stop(EXIT_CONFIG, f"{flag} 는 {shape} 꼴이다 — 몇째는 1 부터의 수")
    return int(values[2])


def inserts_of(args) -> list[list]:
    """끼울 것들 — [조각, HTML, 몇째]. 조각은 본문에 보이는 글자, HTML 은 파일에서 읽어 기본 모양(``BODY_STYLE``)의 div 로 감싼다(문서 꼴은
    body 안만 화면 손이 뽑는다)."""
    out = []
    for values in args.insert_after or ():
        nth = nth_of(values, "--insert-after", "<조각> <HTML파일> [몇째]")
        anchor, name = values[:2]
        if not anchor.strip():
            raise Stop(EXIT_CONFIG, "끼울 자리의 조각이 비었다 — 본문에 보이는 글자를 준다")
        raw = floor_text(name, "끼울 글 파일").strip()
        if not raw or not body_view(raw).text:
            raise Stop(EXIT_CONFIG, f"끼울 글이 비었다: {name} — 덩이를 빼려면 --cut")
        out.append([anchor, raw if is_document(raw) else f'<div style="{BODY_STYLE}">{raw}</div>', nth])
    return out


def cuts_of(args) -> list[list]:
    """뺄 자리들 — [시작 조각, 끝 조각, 몇째]."""
    out = []
    for values in args.cut or ():
        nth = nth_of(values, "--cut", "<시작 조각> <끝 조각> [몇째]")
        if not values[0].strip() or not values[1].strip():
            raise Stop(EXIT_CONFIG, "뺄 자리의 조각이 비었다 — 본문에 보이는 글자를 준다")
        out.append([values[0], values[1], nth])
    return out


def draft_args(q: argparse.ArgumentParser) -> None:
    """임시메일 짓기의 인자 — 말은 지도(``draft_map``)가 든다. 여기는 꼴만 정하고 help 를 달지 않는다."""
    q.set_defaults(check=check_draft_args)
    q.add_argument(JSON_FLAG, action="store_true")
    q.add_argument("start", choices=tuple(DRAFT_STARTS))
    q.add_argument("unid", nargs="?", default="")
    q.add_argument("--subject", default=None, metavar="제목")
    way = q.add_mutually_exclusive_group()
    way.add_argument("--body-file", metavar="평문파일")
    way.add_argument("--html-file", metavar="HTML파일")
    shot = q.add_mutually_exclusive_group()
    shot.add_argument("--picture", nargs=2, metavar=("|".join(FIRST_PICTURE.VIEWS), "HTML파일"))
    shot.add_argument("--no-picture", action="store_const", const=True, default=None)   # 안 줬으면 None — 준 손가락은 None 아님으로 센다
    q.add_argument("--swap", nargs=2, action="append", metavar=("옛조각", "새조각"))
    q.add_argument("--swap-file", nargs=2, action="append", metavar=("옛파일", "새파일"))
    q.add_argument("--insert-after", nargs="+", action="append", metavar=("조각", "HTML파일 [몇째]"))
    q.add_argument("--cut", nargs="+", action="append", metavar=("시작조각", "끝조각 [몇째]"))
    for field in mail_people.FIELD_WORDS:
        q.add_argument(f"--{field}", action="append", metavar="주소")
        q.add_argument(f"--{field}-file", action="append", metavar="파일")
        q.add_argument(f"--{field}-group", action="append", metavar="[갈래:]이름")
    q.add_argument("--replace", action="append", choices=tuple(mail_people.FIELD_WORDS), metavar="|".join(mail_people.FIELD_WORDS))
    q.add_argument("--attach", action="append", metavar="파일")
    q.add_argument("--attach-zip", action="append", metavar="폴더")
    q.add_argument("--attach-ecm", action="append", metavar="문서열쇠")
    q.add_argument("--detach", action="append", metavar="첨부이름")
    for k, (on, off) in OPTION_FLAGS.items():
        pick = q.add_mutually_exclusive_group()
        pick.add_argument(on, dest=k, action="store_const", const=True, default=None)
        pick.add_argument(off, dest=k, action="store_const", const=False)
    q.add_argument("--send-at", default=None, metavar="YYYY-MM-DD HH:MM")
    q.add_argument("--company", default="")
    q.add_argument("--folder", default=None)
    q.add_argument("--scan", type=int, default=DEFAULT_SCAN)
    q.add_argument("--preview", action="store_true")
    q.epilog = draft_map(flag_forms(q))
