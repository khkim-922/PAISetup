"""「보고 맞추기」에서 고치신 호칭 · 올리는 자리 · 업무 묶음의 이름 · 윗분 · 아는 분 주소 하나를 적고 그 답을 짓는다 — 윗분은 주소록에서 한 분으로 서야 적고, 같은 이름이 여럿이면 고르시게 한다. 업무 파일에 적는 것은 스킬 mailbox-work 의
`work.py fix` 다. 아는 분으로 해 두신 주소는 보낸 주소 기록에 적는다(`senders.trust`). 적는 것은 스킬 mailbox-work 의 `work.py fix` 이고, 그 뒤 업무 파악이 달리 읽어도 이 값이 이긴다.

    python -X utf8 -I known_fix.py <user|area|from> --name=<칸이나 갈래의 이름 · 주소> --value=<새 값 · 아는 분이면 아무 글, 거두면 빈 글> --dir <사용자 폴더>

표준 출력의 끝 줄 — {"said": 사람에게 할 말, "refused": 안 바꿨나, "picks": [{"label", "value"}]}. 같은 이름이 여럿이면 안 바꾸고 `picks` 를 낸다 — 고르신 `value` 로 다시 부른다.
종료 값 — 0 적었다 · 1 안 바꿨다(까닭은 said) · 3 사내 세션이 없어 주소록을 못 봤다(안 바꿨다).
"""

from __future__ import annotations

import argparse
import json
import pathlib
import re
import sys
import tempfile

HERE = pathlib.Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent / "scripts"), str(HERE)]   # 같은 스킬의 바탕(scripts/)을 먼저 · 곁의 모듈 — `-I` 로 돌아도 싣는다
import cli
import company
import senders
from secretary_base import utf8_out
from work_facts import BOSS

WORK = company.SKILLS / "mailbox-work" / "scripts" / "work.py"
WORK_S = 30  # 업무 파일에 적는 손 한 번의 시한(초)
PICK = re.compile(r'→ 고르면 --name "(?P<value>[^"\n]+)"')   # 주소록 손이 동명이인마다 내준 다시 부를 꼴 — 「한승우[양극재사업팀]」
NEXT = "다음 보고부터"
SAID = {"user": "{name}: {value}. " + NEXT + " 이대로 합니다", "area": "「{name}」의 일들은 " + NEXT + " 「{value}」에 묶입니다"}
SAID_NONE = {"user": "{name} — 적으신 것을 거뒀습니다. 다음 보고에서 비서가 다시 찾아 적습니다",
             "area": "「{name}」 묶음을 뺐습니다. 그 일들은 사라지지 않고 " + NEXT + " 목록 끝에 모입니다"}
SAID_BACK = "「{name}」 묶음을 되살렸습니다. " + NEXT + " 그 일들이 다시 여기 묶입니다"
NO_ONE = "주소록에서 「{value}」 님을 찾지 못해 바꾸지 않았습니다. 이름을 조직도에 있는 그대로 적어 주세요"
MANY = "같은 이름이 여러 분입니다. 어느 분인지 눌러 주세요"
NO_BOOK = "사내 로그인이 끊겨 주소록을 못 봤습니다. 아직 안 바꿨고, 로그인이 돌아오면 이어서 합니다"
VOUCHED = "{name} — 아는 분으로 해 두었습니다. 다음 보고부터 이 주소에서 온 첨부를 엽니다. 「보고 맞추기」에서 되돌리실 수 있습니다"
UNVOUCHED = "{name} — 다시 모르는 주소로 봅니다. 첨부를 열지 않습니다"
NOT_VOUCHED = "{name} — 아는 분으로 둘 수 없는 주소라 바꾸지 않았습니다. 요즘 메일이 온 바깥 주소이고 회사 주소를 닮지 않아야 합니다"
NOT_KEPT = "바꾸지 못했습니다 — {why}"


class Several(Exception):
    """같은 이름이 여러 분이다 — 고르실 줄들을 든다."""


def person(value: str) -> str:
    """적으신 이름을 주소록의 한 분으로 — 「이름 · 메일 주소 · 직책」. 없으면 `cli.Stop`, 여러 분이면 `Several`. 「한정우 대표이사」처럼 직책까지 적으셨으면 이름으로 다시 찾는다."""
    tries = dict.fromkeys([value, value.split()[0]] if "[" not in value else [value])
    for name in tries:
        with tempfile.TemporaryDirectory(prefix="brief-boss-") as tmp:
            code, said, people = company.found(["--name", name], pathlib.Path(tmp) / "one")
        if code == company.EXIT_SESSION:
            raise cli.Stop(NO_BOOK, company.EXIT_SESSION)
        if people and len(people) == 1:
            one = people[0]
            return " · ".join(x for x in (one["name"], one["email"], company.title_of(one)) if x)
        if picks := PICK.findall(said):
            raise Several(picks)
    raise cli.Stop(NO_ONE.format(value=value))


def vouched(folder: pathlib.Path, address: str, on: bool) -> str:
    """주소 하나를 아는 분으로 두거나 거두고 사람에게 할 말 — 둘 수 없는 주소면 `cli.Stop`."""
    if not senders.trust(folder, address.casefold(), on):
        raise cli.Stop(NOT_VOUCHED.format(name=address))
    return (VOUCHED if on else UNVOUCHED).format(name=address)


def fixed(kind: str, name: str, value: str) -> str:
    """값을 적고 사람에게 할 말 — 못 적었으면 `cli.Stop`."""
    kept = person(value) if kind == "user" and value and name.split(" · ")[0] == BOSS else value
    code, out = company.hand(WORK, ["fix", *(["--area"] if kind == "area" else []), "--", name, kept], WORK_S)
    if code:
        raise cli.Stop(NOT_KEPT.format(why=cli.person_said(out).strip("[]")))
    seen = " ".join(x for x in kept.split(" · ") if "@" not in x) if kept != value else value
    return (SAID_NONE[kind] if not value else SAID_BACK if kind == "area" and value == name else SAID[kind]).format(name=name, value=seen)


def main(argv: list[str] | None = None) -> int:
    """명령 입구 — 고치신 값 하나를 적고 끝을 JSON 한 줄로 낸다."""
    utf8_out()
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--dir", required=True, action=cli.Once, metavar="폴더", help="사용자 폴더")
    ap.add_argument("kind", choices=("user", "area", "from"))
    ap.add_argument("--name", required=True)
    ap.add_argument("--value", required=True)
    args = ap.parse_args(argv)
    code, end = 0, {"refused": False, "picks": []}
    try:
        value = " ".join(args.value.split())
        end["said"] = vouched(pathlib.Path(args.dir), args.name, bool(value)) if args.kind == "from" else fixed(args.kind, args.name, value)
    except Several as many:
        code, end = 1, {"said": MANY, "refused": True, "picks": [{"label": v.rstrip("]").replace("[", " · "), "value": v} for v in many.args[0]]}
    except cli.Stop as stop:
        code, end = stop.code, {"said": stop.line, "refused": True, "picks": []}
    cli.say([json.dumps(end, ensure_ascii=False)])
    return code


if __name__ == "__main__":
    sys.exit(main())
