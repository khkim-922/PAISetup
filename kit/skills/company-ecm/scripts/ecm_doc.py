"""문서 하나의 이름 · 판 · 잠금 · 보안등급과 지금 할 수 있는 것을 보이고, 보기 링크와 메일에 붙일 묶음을 낸다.

부르는 명령 — ``doc`` · ``can`` · ``link`` · ``mail-attach``. ``mail-attach`` 만 서버에 쓴다(화면의 「메일로 첨부하기」)."""

from __future__ import annotations

import json

from ecm_base import AI_OK_FLAG, DocState, EXIT_OK
from ecm_server import Ecm
from ecm_versions import older_key


LOCK_UNREAD, LOCK_FREE, LOCK_MINE, LOCK_OTHER = "unread", "free", "mine", "other"   # 잠금의 상태 — lock_state 가 낸다


def lock_state(ecm: Ecm, object_id: str, state: DocState) -> str:
    """속성 화면의 잠금을 상태 하나로 — 못 읽음 · 안 잠김 · 나 · 남. 잠겼을 때만 잠근 이가 나인가를 묻는다."""
    if state.locked is None:
        return LOCK_UNREAD
    if not state.locked:
        return LOCK_FREE
    return LOCK_MINE if ecm.checked_out_by_me(object_id) else LOCK_OTHER


def cmd_doc(args, ecm: Ecm) -> int:
    """속성 화면을 한 번 읽어 판 · 잠금 · 보안등급 · 이름을 말한다."""
    doc_words(ecm.doc_state(args.object_id))
    return EXIT_OK


# 속성 화면의 보안 줄 뒤에 붙는 말 — 물어야 할 문서를 읽고 고치는 길
ASK_FIRST_WORD = f"read · edit 는 사람에게 AI 로 보내도 되는지 물은 뒤 {AI_OK_FLAG} 로만 받는다"


def doc_words(state: DocState) -> None:
    """속성 화면 한 번 읽기의 말 — 이름 · 판 · 잠금 · 보안(물어야 하면 그 길)."""
    if state.title:
        print(f"이름: {state.title}")
    print(f"판: {state.version or '못 읽었다'}")
    print("잠금: " + ("못 읽었다" if state.locked is None else
                    f"편집으로 잠겨 있다({state.lock_owner or '누군가'})" if state.locked else "안 잠겼다"))
    if state.security is None:
        print("보안: 못 읽었다 — " + ASK_FIRST_WORD)
    else:
        s = state.security
        print(f"보안: {s.name} ({s.level}/{s.open_flag})" + (" · 핵심기술" if s.core else "")
              + (f" — {ASK_FIRST_WORD}" if s.ask_before_ai else ""))


def cmd_can(args, ecm: Ecm) -> int:
    """문서의 잠금 상태와 지금 할 수 있는 것을 읽어 말한다."""
    state = ecm.doc_state(args.object_id)
    can_head_words(state, args.object_id, lock_state(ecm, args.object_id, state))
    menu_words(ecm.menu(args.object_id))
    return EXIT_OK


def can_head_words(state: DocState, object_id: str, lock: str) -> None:
    """할 수 있는 것의 머리 한 줄 — 이름 · 판 · 잠금 상태."""
    word = {LOCK_UNREAD: "못 읽었다", LOCK_FREE: "안 잠겼다", LOCK_MINE: "내가 편집 중이다"}.get(
        lock, f"다른 사람({state.lock_owner or '누군가'})이 편집 중이다")
    print(f"{state.title or object_id} · 판 {state.version or '?'} · 잠금: {word}")


def menu_words(menu: list[tuple[str, bool]]) -> None:
    """우클릭 메뉴의 켜진 것 · 꺼진 것."""
    print("지금 할 수 있는 것: " + (" · ".join(n for n, on in menu if on) or "(없음)"))
    print("꺼진 것: " + (" · ".join(n for n, on in menu if not on) or "(없음)"))


LINK_RIGHTS = ("링크는 그 문서를 볼 권한이 있는 사람에게만 열린다(화면의 말 「타시스템 첨부 시 역할자에 추가하시기 바랍니다」) — 받을 분이 "
               "권한 명단에 없으면 preview-access 로 읽기를 먼저 준다")


def cmd_link(args, ecm: Ecm) -> int:
    """지금 판의 열쇠로 보기 링크를 짓고 말한다(준 열쇠가 지난 판이면 그렇다고). ``--json`` 이면 끝 줄에 다른 손이 읽을 JSON 을 낸다."""
    now = ecm.current_key(args.object_id)
    if older_key(args.object_id, now):   # 머리를 말한 뒤 doc 열쇠를 묻는다 — 뒤에서 멈춰도 지난 판이라는 말은 남는다
        older_link_words(now)
    link = ecm.view_link(now, ecm.doc_key(now))
    link_words(link)
    if args.json:
        print(json.dumps({"name": ecm.doc_state(now).title, "object_id": now, "link": link}, ensure_ascii=False))
    return EXIT_OK


def link_words(link: str) -> None:
    """보기 링크와 열리는 사람의 말."""
    print(f"링크: {link}")
    print(LINK_RIGHTS)


def older_link_words(now: str) -> None:
    """준 열쇠가 지난 판이라 지금 판의 링크를 짓는다는 머리."""
    print(f"준 열쇠는 지난 판이다 — 지금 판({now})의 링크를 짓는다")


def cmd_mail_attach(args, ecm: Ecm) -> int:
    """⚠ 메일함을 바꾼다 — 화면의 「메일로 첨부하기」 와 같이 문서들의 지금 판을 가리키는 쪽지를 붙인 새 임시메일을 쓰는 사람의
    메일함에 짓는다(안 나간다). 그 임시메일의 번호를 내어 메일 손이 받는 사람 · 글을 얹게 한다. 준 열쇠가 지난 판이면 지금 판으로 간다."""
    notes = [ecm.mail_note(now) for now in current_keys(ecm, args.object_ids)]
    mail_attached_words(notes, ecm.mail_draft(notes), as_json=args.json)
    return EXIT_OK


def current_keys(ecm: Ecm, given: list[str]) -> list[str]:
    """준 열쇠들의 지금 판 열쇠 — 한 문서의 여러 판 열쇠를 줘도 하나다. 준 열쇠가 지난 판이면 그렇다고 한 줄 이른다."""
    current: dict[str, None] = {}
    for key in dict.fromkeys(given):
        now = ecm.current_key(key)
        if older_key(key, now):
            print(f"{key} 는 지난 판이다 — 지금 판({now} · 판 {ecm.version(now) or '?'})을 붙인다")
        current[now.lower()] = None
    return list(current)


def mail_attached_words(notes: list, unid: str, *, as_json: bool) -> None:
    """메일로 첨부하기의 말 — 쪽지마다 한 줄 · 지은 임시메일 · 다음 걸음, ``as_json`` 이면 끝 줄 JSON."""
    for note in notes:
        print(f"쪽지: {note.name} · 판 열쇠 {note.object_id}")
    print(f"임시메일: {unid} — 쪽지 {len(notes)} 개를 붙인 빈 임시메일을 임시보관함에 지었다(받는 사람 · 제목 · 글 없음 · 안 나갔다)")
    print(f"다음: 스킬 company-mail 의 draft draft {unid} … 로 받는 사람 · 제목 · 글을 얹는다")
    if as_json:
        print(json.dumps({"unid": unid, "notes": [{"name": n.name, "object_id": n.object_id} for n in notes]}, ensure_ascii=False))
