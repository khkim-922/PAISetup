"""이름 · 부서 말을 ECM 이 아는 사람과 부서로 푼다 — 여럿이면 고르지 않고 후보를 다 보이며 멈춘다.

부르는 명령 — ``who``. 권한 주기와 팀즈 보내기도 이 손으로 사람을 고른다. 이름이 꼭 맞는 사람만 받는다."""

from __future__ import annotations

from ecm_base import ArgsError, EXIT_OK, Organ, Person, SPEC_CODE, SPEC_ORGAN, SPEC_PERSON, spec_kind
from ecm_server import Ecm


# 사람을 못 찾은 말에 붙는 까닭 — 메일 ID · 사번으로 다시 찾는 헛걸음을 막는다
NAME_ONLY_WORD = "ECM 은 이름으로만 찾는다(메일 ID · 사번은 안 걸린다)"


def is_org_spec(spec: str) -> bool:
    """사람 말이 조직(「org:」)을 짚었나 — 갈래는 ``spec_kind`` 가 가른다."""
    return spec_kind(spec)[0] != SPEC_PERSON


def same_mail(given: str, held: str) -> bool:
    """사람 말의 메일 칸(「메일ID」 · 「메일ID@도메인」)이 ECM 사람 줄의 메일 칸과 같은 사람인가 — ECM 의 사람 줄은 메일 ID(@ 앞)를
    든다(``Grant.email``). 사람 줄이 온 주소를 들면 온 주소끼리, ID 만 들면 @ 앞끼리 견준다(대소문자는 안 가린다)."""
    given, held = given.strip().lower(), held.strip().lower()
    if "@" in held:
        return given == held
    return given.partition("@")[0] == held


def _pick_person(ecm: Ecm, spec: str, company: str) -> Person:
    """「이름」 · 「이름/메일ID」 · 「이름/메일 주소」 하나를 사람 하나로 — 여럿이면 고르지 않고 후보를 다 보이며 멈춘다."""
    name, _, email = spec.partition("/")
    found = ecm.people(name, company)
    # 이름이 꼭 맞는 사람만 받는다 — 일부만 맞은 사람에게 주면 엉뚱한 사람이 권한을 받는다
    exact = [p for p in found if p.name == name.strip()]
    if email.strip():
        exact = [p for p in exact if same_mail(email, p.email)]
    if len(exact) == 1:
        return exact[0]
    if not exact:
        near = "".join(f"\n  {p.label()}" for p in found)
        raise ArgsError(f"「{spec}」 인 사람을 ECM 에서 못 찾았다 — 이름이 꼭 맞아야 준다. {NAME_ONLY_WORD}. "
                       "이름을 모르면 스킬 company-directory 의 find --name 으로 이름부터 받는다" + (f". 이름 일부가 걸린 사람:{near}" if near else ""))
    raise ArgsError(f"「{spec}」 가 {len(exact)} 명이다 — 고르지 않는다. 이름/메일ID 로 다시 준다:\n" +
                   "\n".join(f"  {p.label()}" for p in exact))


def _pick_organ(ecm: Ecm, spec: str, company: str) -> Organ:
    """「org:부서코드」 또는 「org:부서 이름」 하나를 부서 하나로 — 이름이 여럿에 걸리면 코드와 함께 다 보이며 멈춘다."""
    kind, value = spec_kind(spec)
    if kind == SPEC_CODE:
        return Organ(value, "", "", "", 0, 0)
    found = ecm.organs(value, company)
    # 이름이 꼭 맞는 부서만 받는다 — 일부만 맞은 부서를 펼치면 엉뚱한 명단이 권한을 받는다
    exact = [o for o in found if o.name == value]
    if len(exact) == 1:
        return exact[0]
    if not exact:
        near = "".join(f"\n  {o.upper} > {o.name} · 코드 {o.code}" for o in found)
        raise ArgsError(f"「{value}」 부서를 ECM 조직도에서 못 찾았다 — 이름이 꼭 맞거나 org:<코드> 여야 준다. 스킬 company-directory 의 find --tree 로 "
                       "이름을 본다" + (f". 이름 일부가 걸린 부서:{near}" if near else ""))
    raise ArgsError(f"「{value}」 가 부서 {len(exact)} 곳에 걸린다 — 고르지 않는다. org:<코드> 로 다시 준다:\n" +
                   "\n".join(f"  {o.upper} > {o.name} · 바로 {o.members} 명 · 아래 부서 {o.subs} · 코드 {o.code}" for o in exact))


def _expand_organ(ecm: Ecm, organ: Organ, company: str, with_subs: bool) -> tuple[list[Person], list[str]]:
    """부서를 사람으로 펼친다 — 화면처럼 바로 든 사람만, ``with_subs`` 면 아래 부서를 다 내려간다. (사람, 펼친 부서 말)."""
    people, said, layer, seen = [], [], [organ.code], set()
    while layer:
        below = []
        for code in layer:
            if code in seen:
                continue
            seen.add(code)
            got = ecm.members(code, company)
            people += got
            dept = got[0].dept if got else code
            said.append(f"{dept}({code}) {len(got)} 명")
            if with_subs:
                below += [o.code for o in ecm.sub_organs(code, company)]
        layer = below
    unique = list({p.id: p for p in people}.values())
    return unique, said


def cmd_who(args, ecm: Ecm) -> int:
    """찾는 말의 갈래대로 부서(아래 부서 · 부서원) · 부서 이름 · 사람을 찾아 말한다."""
    company = ecm.company()
    kind, value = spec_kind(args.query)
    if kind == SPEC_CODE:   # 아래 부서를 말한 뒤 부서원을 묻는다 — 차례는 화면과 같다
        below = ecm.sub_organs(value, company)
        organ_words(below, below=True)
        members = ecm.members(value, company)
        member_words(members)
        found = below or members
    elif kind == SPEC_ORGAN:
        found = ecm.organs(value, company)
        organ_words(found)
    else:
        found = ecm.people(args.query, company)
        people_words(found)
    if not found:
        print(NOBODY_WORD[kind].format(value))
    return EXIT_OK


# who 가 하나도 못 찾았을 때의 말 — 찾는 말의 갈래마다. {0} 준 이름 · 코드
NOBODY_WORD = {
    SPEC_CODE: "부서 코드 {0} 에 바로 든 사람도 아래 부서도 없다 — 코드가 틀렸을 수 있다. org:<부서 이름> 으로 코드를 찾는다",
    SPEC_ORGAN: "이름에 「{0}」 가 든 부서를 ECM 조직도에서 못 찾았다 — 스킬 company-directory 의 find --tree 로 이름을 본다",
    SPEC_PERSON: ("이름에 「{0}」 가 든 사람을 ECM 에서 못 찾았다 — " + NAME_ONLY_WORD
                  + ". 이름을 모르면 스킬 company-directory 의 find 로 이름부터 받는다"),
}


def member_words(people: list[Person]) -> None:
    """부서에 바로 든 사람마다 한 줄."""
    for m in people:
        print(f"  {m.label()}")


def organ_words(organs: list[Organ], *, below: bool = False) -> None:
    """부서마다 한 줄 — 이름으로 찾은 부서는 「위 부서 > 이름」, 바로 아래 부서(``below``)는 「아래 부서 이름」 · 사람 수 · 아래 부서 수 · 코드."""
    for o in organs:
        head = f"  아래 부서 {o.name}" if below else f"{o.upper} > {o.name}"
        print(f"{head} · 바로 {o.members} 명 · 아래 부서 {o.subs} · 코드 {o.code}")


def people_words(people: list[Person]) -> None:
    """이름으로 찾은 사람마다 한 줄 — 이름/메일 · 부서 · 사번."""
    for m in people:
        print(f"{m.label()} · 사번 {m.employee}")
