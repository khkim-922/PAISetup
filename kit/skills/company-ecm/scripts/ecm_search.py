"""문서와 폴더를 이름 · 본문 · 사람 · 기간으로 찾고, 0 건일 때 넓힐 길을 댄다.

부르는 명령 — ``search`` · ``find-folder``. 읽기만 한다. 한 문서함 안에서 폴더를 찾는 ``folders --find`` 는 그 나무를 훑는 것이라 ``ecm_list`` 가 든다."""

from __future__ import annotations

import dataclasses

from ecm_base import (ArgsError, EXIT_OK, EcmError, FOLDER_NAME_SHORT, Hit, SEARCH_COMPANY, SEARCH_MINE, SEARCH_NO_PRIVATE, SIX_DIGIT_SAID,
    SearchQuery, check_search, check_search_page, level_name, search_name)
from ecm_server import Ecm


def _search_query(args) -> SearchQuery:
    """명령줄 → 전사 검색의 칸 — 자리 낱말과 ``--title`` 을 제목 낱말 하나로 잇는다."""
    # 자리 낱말은 사람이 말한 문서 이름이다 — 셸이 빈칸에서 갈라 여러 인자로 와도, --title 의 값 곁에 남아도 제목 낱말 하나로 잇는다
    title = " ".join(w for w in (args.title, *args.words) if w.strip())
    return SearchQuery(title, args.any_word, args.text, args.owner, args.creator, args.since, args.until, args.date_by, args.file_ext,
                       tuple(args.security_in or ()), args.scope)


def _pre_search(args) -> None:
    """search 의 칸과 쪽을 서버 없이 가린다."""
    check_search(_search_query(args))
    check_search_page(args.page, args.per_page)


def cmd_search(args, ecm: Ecm) -> int:
    """전사 검색을 돌려 그 쪽의 줄과 0 건의 넓힐 길을 말한다."""
    query = _search_query(args)
    try:
        total, hits = ecm.search_all(query, page=args.page, per_page=args.per_page)
    except EcmError as exc:
        if SEARCH_NO_PRIVATE in str(exc):
            raise ArgsError(SIX_DIGIT_SAID) from exc   # 보내기 전에 막는 말과 한 자리 — 거절의 뜻과 다음 걸음
        raise
    if query.scope == SEARCH_MINE and not ecm.my_docbox().strip(", "):
        print("내 부서 · 프로젝트 문서함이 없어 전사 문서에서 찾았다" + (" — 전사에서는 보안등급 거르기가 늘 0 건이다. --security 를 빼고 다시 찾는다"
                                                          if query.security else ""))
        query = dataclasses.replace(query, scope=SEARCH_COMPANY)
    search_words(query, total, hits, args.page, args.per_page)
    return EXIT_OK


def search_widen(query: SearchQuery) -> str:
    """0 건일 때 넓힐 다음 걸음 — 이 칸 · 이 범위로 못 찾았다는 뜻이지 그런 문서가 없다는 뜻이 아니다. 아직 안 쓴 넓히기만 든다."""
    steps = []
    words = query.title.split()
    company = f"볼 수 있는 전사 문서로 — 같은 부름에 {'--security 를 빼고 ' if query.security else ''}--scope {SEARCH_COMPANY}"   # 전사는 등급 거르기를 안 받는다
    if query.title and query.scope == SEARCH_MINE:
        # 기본 범위는 지금 부서 · 프로젝트 문서함(s_deptCabinets)뿐이다 — 내가 옛 부서 문서함에 올린 문서는 제목이 그대로여도 안 걸리고,
        # 내 문서 목록(list)과 전사 범위에는 걸린다. 그래서 두 길이 첫 길이다
        steps.append(f'내가 올린 문서는 어느 문서함이든 — list --search "{" ".join(words)}" --period ALL')
        steps.append(company)
    if len(words) > 1:
        # 여럿 낱말 제목은 AND 로 묻는다 — 낱말 하나가 어긋나도 0 건이고, 밑줄 · 숫자에 붙은 낱말은 한 낱말로 색인돼 낱말째 찾기에는 안 걸린다
        without = [" ".join(w for i, w in enumerate(words) if i != skip) for skip in range(len(words))]
        steps.append("제목 낱말을 하나씩 뺀 찾기 — " + " · ".join(f'search "{w}"' for w in without))
        steps.append("밑줄이나 숫자에 붙은 낱말은 붙은 꼴 그대로 준다(예: 260100_내화물) — 한 낱말로 색인돼 낱말째 찾기에는 안 걸린다")
    if len(words) > 1 and not query.any_word:
        steps.append("제목 낱말 가운데 하나만 맞아도 — 같은 부름에 --any-word")
    if query.title and not query.text:
        steps.append(f"문서 안의 글로 — 제목 낱말 대신 --text \"{query.title}\"")
    if query.scope == SEARCH_MINE and not query.title:
        steps.append(company)
    if query.title or query.text:
        steps.append("다른 표기 · 비슷한 말로 — 검색엔진은 준 낱말로만 찾는다(워크샵 ↔ 워크숍)")
    narrowed = [flag for flag, value in (("--since · --until", query.since or query.until), ("--ext", query.file_ext), ("--owner", query.owner),
                                         ("--creator", query.creator), ("--security", query.security)) if value]
    if narrowed:
        steps.append("좁힌 칸을 빼고 — " + " · ".join(narrowed))
    head = "이 칸 · 이 범위로 못 찾았다는 뜻이지 그런 문서가 없다는 뜻이 아니다 — 사람에게도 그렇게 말한다"
    return head + (". 넓히는 길: " + " · ".join(steps) if steps else "")


def search_words(query: SearchQuery, total: int, hits: list[Hit], page: int, per_page: int) -> None:
    """전사 검색 한 쪽의 말 — 범위와 건수, 0 건이면 넓힐 길, 줄마다 이름 · 올린 이 · 부서 · 보안 · 고침 · 열쇠."""
    where = "볼 수 있는 전사 문서" if query.scope == SEARCH_COMPANY else "내 문서함들(제 부서 · 프로젝트)"
    print(f"{where}에서 {total} 건 — 쪽 {page} · {len(hits)} 줄 (내가 볼 수 있는 문서만 온다)")
    if not total:
        print(search_widen(query))
    for i, h in enumerate(hits, (page - 1) * per_page + 1):
        bits = [h.title + (f".{h.ext}" if h.ext else ""), f"올린 이 {h.author}" if h.author else "",
                f"부서 {h.dept}" if h.dept else "", f"보안 {level_name(h.security)}" if h.security else "",
                f"고침 {h.modified}" if h.modified else "", f"id {h.object_id}"]
        print(f"{i:>3}. " + " · ".join(b for b in bits if b))


def _pre_find_folder(args) -> None:
    """find-folder 의 이름을 서버 없이 가린다 — 두 글자부터."""
    search_name(args.name, FOLDER_NAME_SHORT)


def cmd_find_folder(args, ecm: Ecm) -> int:
    """모든 문서함에서 이름에 그 글이 든 폴더를 찾아 문서함 이름과 함께 말한다."""
    found = ecm.folders_named(args.name)
    if not found:
        raise ArgsError(no_named_folder_word(args.name))
    named_folder_words(args.name, found, {c.key: c.name for c in ecm.cabinets()})
    return EXIT_OK


def no_named_folder_word(name: str) -> str:
    """이름에 그 글이 든 폴더가 하나도 없을 때의 말."""
    return (f"「{name}」 글자가 그대로 이름에 든 폴더가 내가 볼 수 있는 문서함에 없다. 다음: 다른 표기 · 더 짧은 낱말로 다시 찾거나, "
            "cabinets 로 문서함을 보고 folders 로 그 폴더 이름들을 읽어 고른다")


def named_folder_words(name: str, found: list, names: dict[str, str]) -> None:
    """이름으로 찾은 폴더의 말 — 서버가 준 경로 · 폴더 열쇠 · 문서함 이름(``names``: 열쇠 → 이름)."""
    print(f"「{name}」 가 이름에 든 폴더 {len(found)} 개 — 고르지 않았다. 사람이 고른 폴더의 열쇠를 --folder 로 준다:")
    for cab, key, _, path in found:
        print(f"{path} · 폴더 {key} · 문서함 {names.get(cab, cab)} ({cab})")
