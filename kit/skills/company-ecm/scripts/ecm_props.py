"""문서의 이름 · 태그 · 완료일을 바꾼다 — 지금과 뒤를 미리 보이고, 그 확인 열쇠가 맞을 때만 저장한 뒤 다시 읽어 본다.

부르는 명령 — ``preview-props`` · ``apply-props``. 권한 · 보안등급 · 폴더는 지금 값 그대로 다시 싣는다."""

from __future__ import annotations

from dataclasses import dataclass

from ecm_base import (ArgsError, EXIT_OK, EcmError, Grant, PropChange, PropertyPage, SCREEN_NO_DUE, Stale, TAG_MAX, TAG_WORD, _object_id, check_title,
    grants_key, outside_roles, real_date, token)
from ecm_server import Ecm, page_tags, property_save_body
from ecm_save import SAVE_KEY_STALE, SAVE_WATCHED, document_gate, drifted, read_back, stop_on_drift, watch


PROPS_MOVED = "미리 본 뒤 이 문서의 속성이나 권한 명단이 바뀌었다 — 아무것도 안 보냈다. 미리 보기를 다시 돌린다"


@dataclass(frozen=True)
class PropsPlan:
    """속성 한 판 — 지금과 뒤(이름 · 태그 · 완료일 셋 다 찬다)와 지금 권한 명단의 지문. ``token`` 이 확인 열쇠다."""
    object_id: str
    ext: str
    before: PropChange
    after: PropChange
    grants: tuple[str, ...]     # 역할:사람 — 저장 몸이 지금 명단을 그대로 다시 싣는다

    @property
    def token(self) -> str:
        """확인 열쇠 — 문서 · 지금과 뒤의 속성 · 지금 권한 명단의 지문."""
        return token("props", self.object_id, self.before, self.after, self.grants)


def check_tags(tags) -> tuple[str, ...]:
    """태그 말들을 서버 없이 가린다 — 화면의 태그 칸과 같다(한글 · 영문 · 숫자 · 겹침 없음). 앞의 # 는 뗀다."""
    got = tuple(t.strip().lstrip("#") for t in tags if t.strip().lstrip("#"))
    bad = [t for t in got if not TAG_WORD.match(t)]
    if bad:
        raise ArgsError(f"태그는 한글 · 영문 · 숫자만 된다(빈칸 · 기호 없이 — 화면과 같다): {bad}")
    if len(set(got)) != len(got):
        raise ArgsError("같은 태그를 두 번 줬다")
    return got


def check_due(due: str) -> str:
    """완료일 — YYYY-MM-DD. 없애는 길은 없다 — 저장 몸에 화면의 「없음」(0001/01/01)을 실으면 서버는 그 칸을 안 바꾼다."""
    if not real_date(due):
        raise ArgsError(f"완료일은 달력에 있는 날을 YYYY-MM-DD 꼴로 준다: {due!r} — 완료일을 없애는 길은 화면에도 없다")
    return due


def _tags_after(now: tuple[str, ...], *, set_to, add, drop, clear) -> tuple[str, ...] | None:
    """태그 말들 → 뒤의 태그 전체. 아무 태그 말도 없으면 None(그대로)."""
    if set_to is None and not add and not drop and not clear:
        return None
    base = [] if clear else list(set_to if set_to is not None else now)
    base += [t for t in add if t not in base]
    missing = [t for t in drop if t not in base]
    if missing:
        raise ArgsError(f"뺄 태그가 그 문서에 없다: {missing} — 지금 태그: {', '.join(now) or '(없음)'}")
    after = tuple(t for t in base if t not in drop)
    if len(after) > TAG_MAX:
        raise ArgsError(f"태그는 {TAG_MAX} 개까지다(화면과 같다) — 뒤에 {len(after)} 개가 된다")
    return after


def _props_now(page: PropertyPage) -> PropChange:
    """속성 화면이 든 지금 이름 · 태그 · 완료일. 완료일은 숨은 칸 ``MS_DUE_DATE``(YYYY-MM-DD)다 — 고르는 칸 ``ecm_EndDate`` 는 화면이 늘
    ``0001/01/01`` 로 그린다. 등록하면 서버가 등록일 + 14 일을 넣는다."""
    return PropChange(page.value("MS_DOC_TITLE"), page_tags(page), page.inputs.get("MS_DUE_DATE", "").strip() or SCREEN_NO_DUE)


def _props_gate(ecm: Ecm, object_id: str) -> tuple[PropertyPage, list[Grant]]:
    """속성을 손으로 바꿔도 되는 문서인가 — 권한 패스와 같은 문(``document_gate``)에 권한 셋 밖의 역할을 더 막는다. 저장 몸이 속성 칸
    전부와 지금 권한 명단을 다시 싣기 때문이다."""
    page, grants = document_gate(ecm, object_id, "속성")
    if outside_roles(grants):
        raise EcmError("권한 셋(편집 · 복사 · 읽기)의 사람 밖의 역할이 걸린 문서다 — 저장 몸이 그 명단을 다시 싣는 꼴은 안 쟀다. "
                       "사람이 화면의 「컨텐츠 속성」에서 한다", stepped=True)
    return page, grants


def plan_props(ecm: Ecm, object_id: str, *, title: str | None = None, tags=None, add_tags=(), drop_tags=(),
               clear_tags: bool = False, due: str | None = None) -> PropsPlan:
    """속성 한 판을 짓는다 — 서버를 바꾸지 않는다. ``tags`` 는 뒤의 태그 전체, ``add_tags`` · ``drop_tags`` · ``clear_tags`` 는 지금
    태그에서 더하고 빼기. 지금과 같으면 ``ArgsError``."""
    object_id = _object_id(object_id)
    page, grants = _props_gate(ecm, object_id)
    before = _props_now(page)
    after_tags = _tags_after(before.tags, set_to=check_tags(tags) if tags is not None else None, add=check_tags(add_tags),
                             drop=check_tags(drop_tags), clear=clear_tags)
    after = PropChange(check_title(title) if title is not None else before.title,
                       after_tags if after_tags is not None else before.tags,
                       check_due(due) if due is not None else before.due)
    if after == before:
        raise ArgsError("바꿀 속성이 지금과 같다 — 아무것도 안 짓는다")
    property_save_body(page, "", ecm.company(), grants, roles_changed=False, props=after)   # 못 보낼 문서면 여기서 멈춘다(plan_access 와 같다)
    return PropsPlan(object_id, page.value("MS_DOC_EXTENSION"), before, after, grants_key(grants))


def apply_props(ecm: Ecm, plan: PropsPlan, token: str) -> PropChange:
    """미리 본 한 판을 보낸다 — 열쇠가 맞고 그 사이 속성 · 명단이 그대로일 때만. 보낸 뒤 이름 · 태그 · 완료일과 다른 칸(보안등급 ·
    공개 · 폴더 · 소유자 · 권한 명단)을 다시 읽어 바란 그대로인가 본다. 다시 읽은 속성을 낸다."""
    if token != plan.token:
        raise Stale(SAVE_KEY_STALE)
    page, grants = _props_gate(ecm, plan.object_id)
    if _props_now(page) != plan.before or grants_key(grants) != plan.grants:
        raise Stale(PROPS_MOVED)
    doc_key = page.value("MS_DOC_ID")
    kept = watch(page, SAVE_WATCHED)
    ecm.save_props(page, ecm.favorites(plan.object_id, doc_key), grants, ecm.company(), plan.after)
    sent, look = "속성 저장을 보냈다", f"doc {plan.object_id} 로 이름을, 태그 · 완료일은 ECM 화면의 「컨텐츠 속성」에서"
    again = read_back(lambda: ecm.property_page(plan.object_id), sent, look)
    got = read_back(lambda: _props_now(again), sent, look)
    if got != plan.after:
        raise EcmError(props_read_back_word(got), stepped=True)
    grants = read_back(lambda: ecm.roles(plan.object_id, doc_key), "속성은 바란 대로 섰다", f"access {plan.object_id} 로 권한 명단이 그대로인가를")
    drift = drifted(again, kept) + (["권한 명단"] if grants_key(grants) != plan.grants else [])
    stop_on_drift(drift, "속성은 섰는데 다른 칸")
    return got


def props_read_back_word(got: PropChange) -> str:
    """속성을 보낸 뒤 다시 읽은 값이 바란 것과 다를 때의 말 — 다시 읽은 이름 · 태그 · 완료일을 댄다."""
    return (f"저장은 됐다는데 다시 읽은 속성이 바란 것과 다르다(이름 {got.title!r} · 태그 {list(got.tags)} · 완료일 "
            f"{got.due}) — 다시 보내지 말고 ECM 화면의 「컨텐츠 속성」에서 본다")


def _props_args(args) -> dict:
    """명령줄 → plan_props 의 칸. --tag 는 뒤의 태그 전체(여러 번), --clear-tags 는 다 빼고 시작, --add-tag · --drop-tag 는 지금에서."""
    return dict(title=args.rename, tags=args.tag or None, add_tags=args.add_tag, drop_tags=args.drop_tag, clear_tags=args.clear_tags,
                due=args.due or None)


def _pre_props(args) -> None:
    """속성 바꾸기의 값을 서버 없이 가린다 — 함께 못 주는 깃발 · 바꿀 것 없음 · 이름 · 태그 · 완료일의 꼴, 못 쓸 값이면 ``ArgsError``."""
    if args.tag and args.clear_tags:
        raise ArgsError("--tag(태그 전체) 와 --clear-tags 는 함께 안 준다 — --tag 가 이미 지금 태그를 갈아 끼운다")
    if args.rename is None and not (args.tag or args.add_tag or args.drop_tag or args.clear_tags or args.due):
        raise ArgsError("바꿀 속성(--rename · --tag · --add-tag · --drop-tag · --clear-tags · --due)을 하나는 준다")
    if args.rename is not None:
        check_title(args.rename)
    for tags in (args.tag, args.add_tag, args.drop_tag):   # 말마다 따로 — 「--add-tag A --drop-tag A」 는 겹친 말이 아니다
        check_tags(tags)
    if args.due:
        check_due(args.due)


def cmd_preview_props(args, ecm: Ecm) -> int:
    """속성 바꾸기를 미리 보고 확인 열쇠를 말한다 — 서버를 안 바꾼다."""
    _print_props(plan_props(ecm, args.object_id, **_props_args(args)))
    return EXIT_OK


def _print_props(plan: PropsPlan) -> None:
    """속성 미리 보기의 말 — 지금과 뒤의 속성 · 확인 열쇠와 다음 걸음."""
    print(f"속성 미리 보기 — id {plan.object_id}")
    print(f"지금: {props_word(plan.before, plan.ext)}")
    print(f"뒤:   {props_word(plan.after, plan.ext)}")
    print(f"확인 열쇠 {plan.token}")
    print("다음: 사람이 이대로 바꾸자고 하면 같은 인자에 apply-props · --confirm <열쇠>. 권한 · 보안등급 · 폴더는 그대로 다시 싣는다")


def cmd_apply_props(args, ecm: Ecm) -> int:
    """미리 본 그대로 속성을 바꾸고 다시 읽은 속성을 말한다."""
    plan = plan_props(ecm, args.object_id, **_props_args(args))
    props_done_words(apply_props(ecm, plan, args.confirm), plan.ext)
    return EXIT_OK


def props_done_words(got: PropChange, ext: str) -> None:
    """속성을 바꾼 뒤의 말 — 다시 읽은 속성."""
    print(f"바꿨다 — 다시 읽은 속성: {props_word(got, ext)}. 권한 · 보안등급 · 폴더는 그대로다")


def props_word(props: PropChange, ext: str) -> str:
    """이름 · 태그 · 완료일 한 줄."""
    return (f"이름 「{props.title}.{ext}」 · 태그 {', '.join('#' + t for t in props.tags) or '(없음)'} · 완료일 "
            f"{'(없음)' if props.due == SCREEN_NO_DUE else props.due}")
