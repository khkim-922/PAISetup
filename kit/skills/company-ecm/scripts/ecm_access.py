"""문서의 권한을 주고 거둔다 — 명단을 사람까지 풀어 미리 보이고, 그 확인 열쇠가 맞을 때만 저장한 뒤 다시 읽어 본다.

부르는 명령 — ``access`` · ``preview-access`` · ``apply-access``. 소유자 · 본인의 줄은 안 바꾼다. 못 푼 사람 말은 건너뛰지 않고 다 모아 멈춘다."""

from __future__ import annotations

import dataclasses
import pathlib
from dataclasses import dataclass

from ecm_base import (ACCESS_OF_WORD, ACCESS_ROLES, ArgsError, EXIT_OK, EcmError, Grant, Person, PropertyPage, Stale, _object_id, check_person_spec,
    grants_key, outside_roles, token)
from ecm_server import Ecm, property_save_body
from ecm_save import SAVE_KEY_STALE, SAVE_WATCHED, document_gate, drifted, read_back, stop_on_drift, watch
from ecm_people import _expand_organ, _pick_organ, _pick_person, is_org_spec, same_mail
from ecm_args import prechecked
import ep_command


ACCESS_WATCHED = (*SAVE_WATCHED[:3], "MS_DOC_TITLE", *SAVE_WATCHED[3:])

ACCESS_MOVED = "미리 본 뒤 이 문서의 권한 명단이 바뀌었다 — 아무것도 안 보냈다. 미리 보기를 다시 돌린다"

ACCESS_READ_BACK = "저장은 됐다는데 다시 읽은 권한 명단이 바란 것과 다르다 — 다시 보내지 말고 ECM 화면의 「컨텐츠 속성」에서 본다"


@dataclass(frozen=True)
class AccessPlan:
    """권한을 바꾸는 한 판 — 지금 명단 · 바뀔 명단과, 사람에게 보일 더함 · 뺌 · 옮김. ``token`` 이 확인 열쇠다."""
    object_id: str
    title: str
    before: tuple[Grant, ...]
    after: tuple[Grant, ...]
    added: tuple[Grant, ...]
    removed: tuple[Grant, ...]
    moved: tuple[tuple[Grant, Grant], ...]   # (앞, 뒤)
    notes: tuple[str, ...]                   # 펼친 조직 · 뺀 본인 따위 — 사람이 읽을 말

    @property
    def token(self) -> str:
        """확인 열쇠 — 문서와 지금 · 바뀔 명단의 지문(``access_token``)."""
        return access_token(self.object_id, self.before, self.after)


def access_token(object_id: str, before, after) -> str:
    """지금 명단과 바뀔 명단의 지문 — 미리 본 뒤 누가 명단을 바꿨거나 바랄 명단이 달라지면 열쇠가 달라진다."""
    return token(object_id, grants_key(before), grants_key(after))


def _grant_of(person: Person, role: str) -> Grant:
    """ECM 사람 하나에 역할을 붙인 사람 권한 줄(``Grant``)."""
    return Grant(role, person.id, "U", person.name, person.dept, person.email, person.employee)


def refuse_unhandled_grants(before: list[Grant]) -> None:
    """지금 명단이 이 손이 다루는 꼴인가 — 권한 셋 밖의 역할이 걸렸거나 한 사람에게 역할이 둘 넘으면 사람이 화면에서 하라고 ``EcmError``."""
    other = outside_roles(before)
    if other:
        raise EcmError("권한 셋(편집 · 복사 · 읽기)의 사람 밖의 역할이 걸린 문서다(" +
                       ", ".join(f"{g.role}/{g.cls} {g.name or g.id}" for g in other) +
                       ") — 화면이 그 역할을 다른 칸으로 옮겨 그리므로 손으로 안 바꾼다. 사람이 화면의 「컨텐츠 속성」에서 한다", stepped=True)
    twice = sorted({g.id for g in before if [h.id for h in before].count(g.id) > 1})
    if twice:
        raise EcmError(f"한 사람에게 역할이 둘 넘게 걸린 문서다({', '.join(twice)}) — 한 줄로 합치면 하나가 말없이 사라지므로 손으로 안 바꾼다. "
                       "사람이 화면의 「컨텐츠 속성」에서 한다", stepped=True)


def kept_ids(page: PropertyPage) -> set[str]:
    """이 손이 칸을 안 바꾸는 줄 — 소유자 · 본인. 공동 편집자인 본인이 제 편집 권한을 지우면 되돌릴 길이 없다."""
    return {page.value("MS_OWNER_NAME"), page.vars.get("userId", "")} - {""}


@dataclass
class AccessDraft:
    """권한 명단의 뒤 모습을 짓는 판(지금 모습) — 지금 명단 · 지킬 줄에서 시작해 말마다 얹고 빼고, 사람에게 보일 말을 모은다."""
    current: dict
    after: dict
    keep: set
    notes: list = dataclasses.field(default_factory=list)
    given: dict = dataclasses.field(default_factory=lambda: {"org": {}, "person": {}})   # 층마다 사람 열쇠 → (역할, 말)
    staying: list = dataclasses.field(default_factory=list)   # 준 칸에 이미 든 사람 — 더함에 안 서니 따로 보인다

    @classmethod
    def start(cls, before: list[Grant], keep: set[str], clear: bool) -> "AccessDraft":
        """지금 명단에서 판을 연다 — ``clear`` 면 지킬 줄만 남기고 시작한다."""
        current = {g.id: g for g in before}
        return cls(current, {i: g for i, g in current.items() if i in keep} if clear else dict(current), keep)

    def put(self, people: list[Person], role: str, spec: str) -> None:
        """사람들을 그 칸으로 뒤 명단에 얹는다 — 지킬 줄은 건너뛰고(말을 남긴다), 같은 층에서 이미 다른 칸을 받은 사람이면 멈춘다."""
        # 같은 층(조직끼리 · 사람끼리)에서 한 사람에게 다른 칸을 주면 어느 쪽인지 고르지 않는다
        layer = self.given["org" if is_org_spec(spec) else "person"]
        for p in people:
            if p.id in self.keep:
                self.notes.append(f"{p.name} 은 소유자 · 본인이라 이 손이 칸을 안 바꾼다")
                continue
            prior = layer.get(p.id)
            if prior and prior[0] != role:
                raise ArgsError(f"{p.label()} 에게 「{prior[1]}」 로 {ACCESS_ROLES[prior[0]]}, 「{spec}」 로 {ACCESS_ROLES[role]} 를 함께 준다 — "
                               "어느 쪽인지 고르지 않는다. 그 사람을 사람으로 따로 짚거나(사람의 말이 조직의 말을 이긴다) 하나를 뺀다")
            layer[p.id] = (role, spec)
            self.after[p.id] = _grant_of(p, role)
            if p.id in self.current and self.current[p.id].role == role:
                self.staying.append(f"{ACCESS_ROLES[role]} · {p.label()}")

    def take(self, ids: set[str], *, org: bool) -> None:
        """뒤 명단에서 그 사람들을 뺀다 — 조직으로 들어갈 참이던 사람을 사람으로 빼면 그렇다고 말을 남긴다."""
        for i in ids:
            gone = self.after.pop(i, None)
            if not org and gone and i not in self.current:
                self.notes.append(f"{gone.label()} 은 조직으로 들어갈 참이었는데 빼라고 해서 안 넣는다")

    def named(self, spec: str) -> Grant:
        """「이름」 · 「이름/메일」 로 지금 · 뒤 명단에서 꼭 한 사람을 고른다 — 여럿 · 없음 · 지킬 줄이면 ``ArgsError``."""
        name, _, email = spec.partition("/")
        pool = {**self.current, **self.after}
        hit = [g for g in pool.values() if g.name == name.strip() and (not email.strip() or same_mail(email, g.email))]
        if len(hit) > 1:
            raise ArgsError(f"「{spec}」 가 명단에 {len(hit)} 명이다 — 이름/메일ID 로 다시 준다:\n" +
                           "\n".join(f"  {g.label()}" for g in hit))
        if not hit:
            raise ArgsError(f"「{spec}」 는 이 문서의 권한 명단에 없다 — 뺄 것이 없다")
        if hit[0].id in self.keep:
            raise ArgsError(f"「{spec}」 는 소유자 · 본인이라 이 손이 칸을 안 바꾼다 — 제 권한은 사람이 화면의 「컨텐츠 속성」에서 바꾼다")
        return hit[0]

    def note_staying(self) -> None:
        """준 칸에 이미 든 사람을 한 줄로 말에 더한다(그대로 둔다)."""
        if self.staying:
            self.notes.append(f"준 칸에 이미 든 사람 {len(self.staying)} 명(그대로 둔다) — " + " · ".join(dict.fromkeys(self.staying)))

    def changes(self) -> tuple[tuple[Grant, ...], tuple[Grant, ...], tuple[tuple[Grant, Grant], ...]]:
        """지금 명단과 뒤 명단의 더함 · 뺌 · 옮김(앞, 뒤)."""
        added = tuple(g for i, g in self.after.items() if i not in self.current)
        removed = tuple(g for i, g in self.current.items() if i not in self.after)
        moved = tuple((self.current[i], g) for i, g in self.after.items() if i in self.current and self.current[i].role != g.role)
        return added, removed, moved


def grant_spec(ecm: Ecm, draft: AccessDraft, word: str, spec: str, company: str, with_subs: bool, picked: dict) -> None:
    """줄 말 하나를 사람들로 풀어(조직은 그 순간의 부서원으로 펼치고, 사람은 꼭 한 사람을 골라) 그 칸으로 뒤 명단에 얹는다."""
    role = ACCESS_OF_WORD[word]
    if is_org_spec(spec):
        people, said = _expand_organ(ecm, _pick_organ(ecm, spec, company), company, with_subs)
        if not people:
            raise ArgsError(f"「{spec}」 에 든 사람이 없다 — 아래 부서에만 사람이 있으면 --with-subs 로 준다")
        draft.notes.append(f"{ACCESS_ROLES[role]} 조직 — {' · '.join(said)}" + ("" if with_subs else " (바로 든 사람만 · 아래 부서는 --with-subs)"))
    else:
        if spec not in picked:
            picked[spec] = _pick_person(ecm, spec, company)
        people = [picked[spec]]
    draft.put(people, role, spec)


def revoke_spec(ecm: Ecm, draft: AccessDraft, spec: str, company: str, with_subs: bool) -> None:
    """거둘 말 하나를 사람 열쇠들로 풀어(조직은 부서원으로 펼치고 지킬 줄은 빼며, 사람은 명단에서 꼭 한 사람) 뒤 명단에서 뺀다."""
    if is_org_spec(spec):
        people, said = _expand_organ(ecm, _pick_organ(ecm, spec, company), company, with_subs)
        if not people:
            raise ArgsError(f"「{spec}」 에 든 사람이 없다 — 뺄 것이 없다. 부서 코드 · 이름을 본다(아래 부서에만 사람이 있으면 --with-subs)")
        draft.notes.append(f"뺄 조직 — {' · '.join(said)}")
        if any(p.id in draft.keep for p in people):
            draft.notes.append("소유자 · 본인은 조직으로 빼도 칸을 안 바꾼다")
        draft.take({p.id for p in people} - draft.keep, org=True)
    else:
        draft.take({draft.named(spec).id}, org=False)


def try_spec(problems: list[str], origins: dict[str, str] | None, spec: str, run, *args) -> None:
    """말 하나를 풀다 멈추면 그 까닭을(온 자리 「파일:줄」 을 앞에 붙여) 모아 두고 다음 말로 간다 — 다 모은 뒤 한 번에 멈춘다."""
    try:
        run(*args)
    except ArgsError as exc:
        where = (origins or {}).get(spec)
        problems.append(f"{where}: {exc}" if where else str(exc))


def stop_on_problems(problems: list[str], many: str = "못 푼 말이 {n} 개라 아무것도 짓지 않았다") -> None:
    """못 푼 말이 있으면 일부만 짓지 않고 그 말들을 다 대며 ``ArgsError`` 로 멈춘다 — 하나면 그 말, 여럿이면 ``many``(그 수 ``n``) 뒤에
    목록."""
    if len(problems) == 1:
        raise ArgsError(problems[0])
    if problems:
        raise ArgsError(f"{many.format(n=len(problems))} — 다 고쳐 다시 부른다:\n" + "\n".join(f"- {p}" for p in problems))


def plan_access(ecm: Ecm, object_id: str, *, grant: list[tuple[str, str]] = (), revoke: list[str] = (),
                clear: bool = False, with_subs: bool = False, origins: dict[str, str] | None = None) -> AccessPlan:
    """권한 한 판을 짓는다 — 서버를 바꾸지 않는다. ``grant`` 는 (edit|copy|read, 사람 말) 들, ``revoke`` 는 뺄 사람 말 들.
    사람 말은 「이름」 · 「이름/메일ID」 · 「이름/메일 주소」 · 「org:부서코드」 · 「org:부서 이름」. 조직은 그 순간의 부서원으로
    펼치고(화면과 같다), ``with_subs`` 면 아래 부서까지. 이미 다른 칸에 든 사람에게 주면 그 칸으로 옮긴다. 소유자 · 본인의 줄은 주기 ·
    거두기 · 비우기 어느 것도 안 바꾼다. 같은 층에서 한 사람에게 다른 칸을 주면 멈춘다.
    못 푼 말(없는 사람 · 동명이인 · 여러 부서)이 하나라도 있으면 일부만 짓지 않고, 못 푼 말을 다 대며 ``ArgsError`` 로 멈춘다 —
    ``origins`` 는 사람 말 → 그 말이 온 자리(「파일:줄」)로, 그 말 앞에 붙인다.
    안 잰 꼴의 문서 · 저장 몸을 못 지을 문서면 ``EcmError`` 로 멈춘다."""
    object_id = _object_id(object_id)
    page, before = document_gate(ecm, object_id, "권한")
    refuse_unhandled_grants(before)
    company = ecm.company()
    draft = AccessDraft.start(before, kept_ids(page), clear)
    picked: dict[str, Person] = {}   # 같은 사람 말이 여러 칸 · 파일에 들어도 ECM 에 한 번만 묻는다
    # 못 푼 말은 모아 한 번에 낸다 — 첫 말에서 멈추면 사람이 한 줄씩 고치며 여러 번 부르고, 건너뛰면 일부만 권한을 받는다
    problems: list[str] = []
    # 조직 → 사람 차례로 둔다 — 사람으로 짚은 말(「조직은 읽기, 그중 ○○ 님은 복사」 · 「조직은 주되 ○○ 님은 빼」)이 조직의 말을 이긴다
    for org in (True, False):
        for word, spec in grant:
            if is_org_spec(spec) == org:
                try_spec(problems, origins, spec, grant_spec, ecm, draft, word, spec, company, with_subs, picked)
        for spec in revoke:
            if is_org_spec(spec) == org:
                try_spec(problems, origins, spec, revoke_spec, ecm, draft, spec, company, with_subs)
    stop_on_problems(problems)
    draft.note_staying()
    added, removed, moved = draft.changes()
    # 보낼 몸을 지어 본다 — 폴더 이름의 & 따위로 못 보낼 문서면 사람에게 명단을 확인받기 전에 멈춘다(즐겨찾기는 열쇠라 비워 둔다)
    property_save_body(page, "", company, list(draft.after.values()), roles_changed=True)
    title = page.value("MS_DOC_TITLE") + "." + page.value("MS_DOC_EXTENSION")
    return AccessPlan(object_id, title, tuple(before), tuple(draft.after.values()), added, removed, moved,
                      tuple(dict.fromkeys(draft.notes)))


def apply_access(ecm: Ecm, plan: AccessPlan, token: str) -> list[Grant]:
    """미리 본 한 판을 보낸다 — 열쇠가 맞고 그 사이 명단이 그대로일 때만. 보낸 뒤 명단과 속성(보안등급 · 공개 · 폴더 · 이름)을 다시
    읽어 바란 그대로인가 본다. 다시 읽은 명단을 낸다."""
    if token != plan.token:
        raise Stale(SAVE_KEY_STALE)
    page, now = document_gate(ecm, plan.object_id, "권한")
    doc_key = page.value("MS_DOC_ID")
    if access_token(plan.object_id, now, plan.after) != token:
        raise Stale(ACCESS_MOVED)
    kept = watch(page, ACCESS_WATCHED)
    ecm.save_access(page, ecm.favorites(plan.object_id, doc_key), list(plan.after), ecm.company())
    look = f"access {plan.object_id} 로 지금 명단을"
    got = read_back(lambda: ecm.roles(plan.object_id, doc_key), "권한 저장을 보냈다", look)
    if grants_key(got) != grants_key(plan.after):
        raise EcmError(ACCESS_READ_BACK, stepped=True)
    drift = read_back(lambda: drifted(ecm.property_page(plan.object_id), kept), "권한은 바랐던 명단으로 섰다",
                      "다른 속성(보안등급 · 폴더 · 이름)이 그대로인가를 ECM 화면의 「컨텐츠 속성」에서")
    stop_on_drift(drift, "권한은 섰는데 다른 속성")
    return got


def cmd_access(args, ecm: Ecm) -> int:
    """문서의 권한 명단을 읽어 말한다."""
    _print_grants(ecm.roles(args.object_id))
    return EXIT_OK


def _print_grants(grants) -> None:
    """권한 명단의 말 — 편집 · 복사 · 읽기 역할마다 사람 수와 사람, 그 밖의 역할은 줄마다."""
    if not grants:
        print("  (소유자 말고는 권한 명단이 비었다)")
    for role in ("R", "S", "V"):
        mine = [g for g in grants if g.role == role]
        if mine:
            print(f"  {ACCESS_ROLES[role]} — {len(mine)} 명")
            for g in mine:
                print(f"    {g.label()}")
    for g in (g for g in grants if g.role not in ACCESS_ROLES):
        print(f"  역할 {g.role}/{g.cls} — {g.label()}")


@dataclass(frozen=True)
class AccessSpecs:
    """명령줄 · 사람 파일에서 모은 권한 말 — ``grant`` 는 (edit|copy|read, 사람 말), ``origins`` 는 파일에서 온 말 → 「파일:줄」,
    ``files`` 는 사람에게 보일 파일마다의 한 줄."""
    grant: tuple[tuple[str, str], ...]
    origins: dict
    files: tuple[str, ...]


def read_people_file(path: str) -> list[tuple[str, str]]:
    """사람 파일 하나 → [(「파일:줄」, 사람 말)] — 한 줄에 사람 말 하나(「이름」 · 「이름/메일ID」 · 「이름/메일 주소」 · 「org:…」),
    줄은 주소록이 쓰는 꼴의 한 자리(``ep_command.numbered_lines``)로 읽는다. 못 읽거나 사람 말이 한 줄도 없으면 ``ArgsError``."""
    file = pathlib.Path(path)
    try:
        text = file.read_text(encoding="utf-8-sig")
    except (OSError, UnicodeDecodeError) as exc:
        raise ArgsError(f"사람 파일을 못 읽었다: {file} ({exc}) — UTF-8 글 파일을 준다") from exc
    got = [(f"{file.name}:{n}", spec) for n, spec in ep_command.numbered_lines(text)]
    if not got:
        raise ArgsError(f"사람 파일에 사람이 한 줄도 없다: {file}")
    return got


def people_specs(paths) -> list[tuple[str, str]]:
    """주소록의 사람 파일(people.json — ``ep_command.people_of``) → [(「파일:몇째」, 사람 말)]. ECM 은 이름으로만 사람을 찾으니 말은
    「이름/메일ID」(없으면 「이름/메일 주소」 · 「이름」)다 — 동명이인은 메일 쪽으로 가른다. 꼴이 아니면 ``ArgsError``."""
    try:
        people = ep_command.distinct(ep_command.people_of(paths))
    except ep_command.Stop as exc:
        raise ArgsError(str(exc)) from exc
    return [(p.where, f"{p.name}/{p.mail_id or p.email}" if p.mail_id or p.email else p.name) for p in people]


def access_specs(args) -> AccessSpecs:
    """명령줄의 권한 말과 사람 파일을 모아(``gather_access_specs``) 서버 없이 가린다(``check_access_specs``). 세션보다 먼저 돌고
    (``precheck``), 미리 보기 · 보내기가 같은 것을 다시 모은다 — 손가락 표의 몸은 세션 전 가리기 없이도 홀로 선다."""
    specs = gather_access_specs(args)
    check_access_specs(specs, args.revoke)
    return specs


def gather_access_specs(args) -> AccessSpecs:
    """명령줄의 권한 말과 사람 파일(``--<칸>-file`` · 주소록의 사람 파일)을 말 목록 · 「파일:줄」 · 파일마다의 한 줄로 모은다 — 사람
    파일을 못 읽거나 칸 짝이 틀리거나 아무 말도 없으면 ``ArgsError``."""
    grant: list[tuple[str, str]] = []
    origins: dict[str, str] = {}
    files: list[str] = []
    for word, role in ACCESS_OF_WORD.items():
        grant += [(word, spec) for spec in getattr(args, word)]
        for path in getattr(args, f"{word}_file"):
            got = read_people_file(path)
            files.append(f"{ACCESS_ROLES[role]} 로 줄 파일 {pathlib.Path(path).name} — 사람 말 {len(got)} 줄")
            for where, spec in got:
                grant.append((word, spec))
                origins.setdefault(spec, where)
    if args.people_file and not args.people_as:
        raise ArgsError(f"{ep_command.PEOPLE_FLAG} 는 줄 칸과 함께 준다 — --people-as edit · copy · read 가운데 하나")
    if args.people_as and not args.people_file:
        raise ArgsError(f"--people-as 는 {ep_command.PEOPLE_FLAG} 와 함께 준다")
    for where, spec in people_specs(args.people_file):
        grant.append((args.people_as, spec))
        origins.setdefault(spec, where)
    if args.people_file:
        files.append(f"{ACCESS_ROLES[ACCESS_OF_WORD[args.people_as]]} 로 줄 사람 파일 "
                     f"{' · '.join(pathlib.Path(p).name for p in args.people_file)}")
    if not (grant or args.revoke or args.clear):
        raise ArgsError(f"줄 사람(--edit · --copy · --read · 그 -file · {ep_command.PEOPLE_FLAG}) · 거둘 사람(--revoke) · --clear 가운데 하나는 준다")
    return AccessSpecs(tuple(grant), origins, tuple(files))


def check_access_specs(specs: AccessSpecs, revoke) -> None:
    """모은 권한 말과 거둘 말을 서버 없이 가린다 — 못 쓸 말(두 글자가 안 되는 이름 · 주소만 준 말)은 「파일:줄」 과 함께 다 대며
    ``ArgsError``."""
    problems = []
    for spec in [s for _, s in specs.grant] + list(revoke):
        try:
            check_person_spec(spec)
        except ArgsError as exc:
            problems.append(f"{specs.origins[spec]}: {exc}" if spec in specs.origins else str(exc))
    stop_on_problems(list(dict.fromkeys(problems)), "못 쓸 말이 {n} 개라 아무것도 묻지 않았다")


def _access_plan(args, ecm: Ecm) -> "AccessPlan":
    """명령줄 · 사람 파일의 권한 말로 권한 한 판을 짓는다 — 사람 파일마다의 한 줄을 덧붙인 말 앞에 단다."""
    specs = prechecked(args, access_specs)
    plan = plan_access(ecm, args.object_id, grant=list(specs.grant), revoke=args.revoke, clear=args.clear, with_subs=args.with_subs,
                       origins=specs.origins)
    return dataclasses.replace(plan, notes=specs.files + plan.notes) if specs.files else plan


def cmd_preview_access(args, ecm: Ecm) -> int:
    """권한 바꾸기를 미리 보고 확인 열쇠를 말한다 — 서버를 안 바꾼다."""
    _print_plan(_access_plan(args, ecm))
    return EXIT_OK


def _print_plan(plan: "AccessPlan") -> None:
    """권한 미리 보기의 말 — 지금 → 뒤 사람 수 · 덧붙인 말 · 더함 · 뺌 · 옮김 · 뒤 명단 · 확인 열쇠와 다음 걸음."""
    print(f"{plan.title} (id {plan.object_id}) — 지금 {len(plan.before)} 명 → 뒤 {len(plan.after)} 명")
    for note in plan.notes:
        print(f"  · {note}")
    for title, rows in (("더함", plan.added), ("뺌", plan.removed)):
        print(f"{title} {len(rows)} 명")
        for g in rows:
            print(f"  {ACCESS_ROLES.get(g.role, g.role)} · {g.label()}")
    print(f"옮김 {len(plan.moved)} 명")
    for old, new in plan.moved:
        print(f"  {old.label()} — {ACCESS_ROLES[old.role]} → {ACCESS_ROLES[new.role]}")
    print("뒤 명단:")
    _print_grants(plan.after)
    print(f"확인 열쇠 {plan.token}")
    print("사람이 이 명단 그대로 바꾸자고 하면 같은 인자에 apply-access · --confirm <열쇠> 로 보낸다.")


def cmd_apply_access(args, ecm: Ecm) -> int:
    """미리 본 그대로 권한을 바꾸고 다시 읽은 명단을 말한다."""
    plan = _access_plan(args, ecm)
    access_done_words(plan, apply_access(ecm, plan, args.confirm))
    return EXIT_OK


def access_done_words(plan: AccessPlan, got: list[Grant]) -> None:
    """권한을 바꾼 뒤의 말 — 더함 · 뺌 · 옮김 수와 다시 읽은 명단."""
    print(f"바꿨다 — {plan.title} · 더함 {len(plan.added)} · 뺌 {len(plan.removed)} · 옮김 {len(plan.moved)} · 다시 읽은 명단:")
    _print_grants(got)
