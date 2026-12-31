"""문서함 · 폴더 · 문서의 목록과 건수(왼쪽 메뉴의 알림 숫자까지)를 보이고, 목록 한 줄의 꼴을 정한다.

부르는 명령 — ``cabinets`` · ``folders`` · ``list`` · ``count`` · ``notices``. 읽기만 한다. 상한을 넘어 못 물은 문서함은 빼지 않고 이름을 댄다."""

from __future__ import annotations

import dataclasses
import json
import sys

from ecm_base import (ACCESS_ROLES, ArgsError, BOXES, CABINET_ALL, CABINET_ALL_MAX, Cabinet, Doc, EXIT_OK, Folder, PERIOD_ALL, folder_key, level_name,
    path_word, refuse_box_with_place)
from ecm_server import Ecm


def period_word(period: str) -> str:
    """목록 기간(``PERIODS`` 의 값)의 말 — 「최근 6 개월」 · 「전 기간」."""
    return "전 기간" if period == PERIOD_ALL else f"최근 {period.rstrip('M')} 개월"


def cabinet_label(cabinet: Cabinet) -> str:
    """어느 문서함을 봤나의 말 — 이름의 한 조각으로도 문서함이 풀리니 풀린 이름을 댄다. 열쇠로 준 문서함은 이름을 모른다."""
    return f"문서함 {cabinet.key}" + (f" 「{cabinet.name}」" if cabinet.name else "")


def docs_head(count: int, page: int, per_page: int, period: str) -> str:
    """목록 머리의 건수 — 첫 쪽이 다 안 찼을 때만 모두 몇 건인가를 안다. 그 밖은 이 쪽의 줄 수일 뿐이라 그렇게 이르고 세는 명령을 댄다."""
    if page == 1 and count < per_page:
        widen = "" if count else (" — 이 글자 · 이 기간으로 못 찾았다는 뜻이다. 다음: " + ("" if period == PERIOD_ALL else "--period ALL 로 넓히거나 ")
                                  + "다른 표기 · 더 짧은 낱말로 다시 찾는다")
        return f"{count} 건 ({period_word(period)}){widen}"
    return f"이 쪽 {count} 줄 (쪽 {page} · {period_word(period)}) — 모두 몇 건인지는 같은 거르기로 count 가 센다"


def _print_docs(docs: list[Doc], head: str, where: str = "내 문서함", *, mixed: bool = False) -> None:
    """목록 한 쪽의 말 — 머리(자리 ``where`` · 건수 ``head`` — ``docs_head``)와 줄마다 한 줄. ``mixed`` 면(여러 문서함이 섞인
    왼쪽 메뉴의 목록) 줄마다 그 문서가 든 문서함을 댄다."""
    print(f"{where} — {head}")
    for i, d in enumerate(docs, 1):
        bits = [f"{d.name}" + (f".{d.ext}" if d.ext and not d.name.lower().endswith("." + d.ext.lower()) else ""),
                f"크기 {d.size}" if d.size else "", f"고침 {d.modified}" if d.modified else "",
                f"판 {d.version}" if d.version else "", f"올린 이 {d.owner}" if d.owner else "",
                f"폴더 {d.folder_path}" if d.folder_path else "", f"보안 {level_name(d.security)}" if d.security else "",
                f"잠금 {d.locked_by}" if d.locked_by else "",
                f"문서함 {d.cabinet_name}" if d.cabinet_name and mixed else "",
                f"공유한 이 {d.shared_by} · 역할 {ACCESS_ROLES.get(d.role, d.role)}" if d.shared_by else "",
                f"요청한 이 {d.requester} · 요청 {d.requested} · 상태 {d.request_status}" if d.requester else "",
                f"지운 날 {d.deleted}" if d.deleted else "", f"쓴 때 {d.used}" if d.used else "",
                f"id {d.object_id}"]
        print(f"{i:>3}. " + " · ".join(b for b in bits if b))


def _places(ecm: Ecm, args) -> tuple[list[tuple[str, str]], list[Cabinet]]:
    """--box · --cabinet · --folder 값 → ([(문서함 열쇠 · 내 문서함과 왼쪽 메뉴의 목록은 빈 글자, 목록의 머리)], 상한을 넘어 안 물은 문서함).
    머리는 왼쪽 메뉴의 목록 이름이나 ``cabinet_label`` 이고, 문서함 안 폴더면 서버가 아래 폴더를 안 센다는 것과 아래를 보는 명령을 댄다 — 0 건을 「그 폴더에 없다」로 읽지 않게."""
    if args.box:
        return [("", BOXES[args.box][1])], []
    if not args.cabinet:
        return [("", "내 문서함")], []
    if args.cabinet == CABINET_ALL:
        every = ecm.cabinets()
        asked = every[:CABINET_ALL_MAX]
        return [("", "내 문서함")] + [(c.key, cabinet_label(c)) for c in asked], every[CABINET_ALL_MAX:]
    found = ecm.cabinet_of(args.cabinet)
    inside = f" · 폴더 {args.folder}(바로 든 문서만 — 아래 폴더는 folders {found.key} --parent {args.folder})" if args.folder else ""
    return [(found.key, cabinet_label(found) + inside)], []


def _tell_skipped(skipped: list[Cabinet], to=None) -> None:
    """all 의 상한을 넘어 안 물은 문서함이 있으면 그 이름들을 댄다 — ``to`` 는 낼 자리(안 주면 표준 출력)."""
    if skipped:
        print(f"문서함이 많아 앞 {CABINET_ALL_MAX} 곳까지만 물었다 — 안 물은 {len(skipped)} 곳은 --cabinet <이름> 으로 묻는다: "
              + " · ".join(c.name for c in skipped), file=to)


def _list_kwargs(args) -> dict:
    """명령줄 → 목록 · 건수가 함께 받는 칸(찾는 말 · 기간 · 폴더 · 왼쪽 메뉴 목록 · 꼴)."""
    return dict(search=args.search, period=args.period, folder=args.folder, box=args.box, file_type=args.type)


def _no_all(args) -> None:
    """문서함 하나에서만 하는 명령에 all 을 주면 ``ArgsError``."""
    if args.cabinet.strip() == CABINET_ALL:
        raise ArgsError(f"{args.command} 는 문서함 하나에서만 한다 — {CABINET_ALL} 대신 이름이나 열쇠(cab…)로 준다")


def _pre_list(args) -> None:
    """list · count 의 값을 서버 없이 가린다 — 왼쪽 메뉴 목록과 자리 · all 과 폴더 · 문서함 안 폴더 열쇠의 꼴."""
    refuse_box_with_place(args.box, args.cabinet, args.folder)
    if args.cabinet.strip() == CABINET_ALL and args.folder:
        raise ArgsError(f"--folder 는 문서함 하나와만 받는다 — {CABINET_ALL} 대신 그 폴더가 든 문서함을 준다")
    if args.cabinet and args.folder:
        folder_key(args.folder)   # 문서함 안 폴더는 열쇠(fdr…)로만 — 내 문서함 목록 줄의 folder_id 꼴과 같다


def cmd_list(args, ecm: Ecm) -> int:
    """문서함마다(또는 왼쪽 메뉴의 목록) 한 쪽을 받아 말이나 JSON 줄로 내고, 안 물은 문서함을 댄다."""
    places, skipped = _places(ecm, args)
    for key, where in places:
        docs = ecm.list(page=args.page, per_page=args.per_page, cabinet=key, sort=args.sort, direction=args.direction,
                        **_list_kwargs(args))
        head = docs_head(len(docs), args.page, args.per_page, args.period)
        if args.json:
            json_lines_words(docs, key if args.cabinet == CABINET_ALL else None)
            print(f"{where} — {head}", file=sys.stderr)
        else:
            _print_docs(docs, head, where, mixed=bool(args.box))
    _tell_skipped(skipped, sys.stderr if args.json else None)   # JSON 줄을 읽는 손에 사람 말이 안 섞이게
    return EXIT_OK


def doc_json(doc: Doc, cabinet: str | None) -> str:
    """목록 줄 하나의 JSON — ``cabinet`` 을 주면(여러 문서함을 한 판에 낸 줄) 어느 문서함인가를 덧붙인다(내 문서함은 빈 글자)."""
    row = dataclasses.asdict(doc)
    if cabinet is not None:
        row["cabinet"] = cabinet
    return json.dumps(row, ensure_ascii=False)


def json_lines_words(docs: list[Doc], cabinet: str | None) -> None:
    """목록 줄마다 JSON 한 줄(``doc_json``)."""
    for d in docs:
        print(doc_json(d, cabinet))


def cmd_count(args, ecm: Ecm) -> int:
    """문서함 하나(또는 왼쪽 메뉴의 목록)의 건수를, all 이면 문서함마다의 건수와 합을 말한다."""
    places, skipped = _places(ecm, args)
    if args.cabinet != CABINET_ALL:
        [(key, where)] = places
        count_words(where, ecm.count(cabinet=key, **_list_kwargs(args)), args.period)
        return EXIT_OK
    counts = []
    for key, where in places:   # 한 곳씩 세는 대로 말한다 — 뒤의 문서함에서 멈춰도 앞서 센 줄은 남는다
        counts.append(ecm.count(cabinet=key, **_list_kwargs(args)))
        count_line_words(where, counts[-1])
    count_total_words(sum(counts), args.period)
    _tell_skipped(skipped)
    return EXIT_OK


def counted_in_word(n: int, period: str) -> str:
    """건수와 센 기간 — 기간을 안 대면 기본 기간의 수가 문서함 전부의 수로 읽힌다."""
    return f"{n} 건 ({period_word(period)}{'' if period == PERIOD_ALL else ' — 전 기간은 --period ALL'})"


def count_words(where: str, n: int, period: str) -> None:
    """어디를 셌나 · 그 건수 · 센 기간."""
    print(f"{where} — {counted_in_word(n, period)}")


def count_line_words(where: str, n: int) -> None:
    """문서함 하나의 건수 한 줄."""
    print(f"{where}: {n}")


def count_total_words(total: int, period: str) -> None:
    """건수의 합과 센 기간 한 줄."""
    print(f"합 {counted_in_word(total, period)}")


def cmd_cabinets(args, ecm: Ecm) -> int:
    """볼 수 있는 문서함을 읽어 말한다."""
    cabinet_words(ecm.cabinets())
    return EXIT_OK


def cabinet_words(cabinets: list[Cabinet]) -> None:
    """문서함마다 한 줄 — 이름 · 갈래 · 내 부서인가 · 열쇠."""
    for c in cabinets:
        print(f"{c.name} · {c.kind}{' · 내 부서' if c.own else ''} · 열쇠 {c.key}")


def _pre_folders(args) -> None:
    """folders 의 값을 서버 없이 가린다 — all 이나 ``--find`` 와 ``--parent`` 를 함께 주면 ``ArgsError``."""
    _no_all(args)
    if args.find and args.parent:
        raise ArgsError("--find 와 --parent 는 함께 안 준다 — --find 는 문서함 나무 전체에서 찾는다")


def cmd_folders(args, ecm: Ecm) -> int:
    """문서함의 폴더 한 층을, ``--find`` 면 나무 전체에서 이름으로 찾은 폴더를 말한다."""
    found = ecm.cabinet_of(args.cabinet)
    print(cabinet_label(found))
    if args.find:
        hits, near = ecm.match_folders(found.key, args.find)
        found_folder_words(args.find, found.key, hits, near)
        return EXIT_OK
    folder_layer_words(ecm.folders(found.key, args.parent))
    return EXIT_OK


def found_folder_words(name: str, cabinet: str, hits: list, near: list) -> None:
    """이름으로 찾은 폴더의 말 — 꼭 맞는 것, 없으면 이름에 그 글이 든 후보(고르지 않는다). 둘 다 없으면 ``ArgsError``."""
    if not hits and not near:
        raise ArgsError(f"「{name}」 폴더가 문서함 {cabinet} 에 없다 — 이름이 꼭 맞거나 이름에 그 글이 든 폴더가 없다. "
                        f"folders {cabinet} 로 첫 층을 본다")
    if not hits:
        print(f"「{name}」 와 이름이 꼭 맞는 폴더는 없다 — 이름에 그 글이 든 폴더 {len(near)} 개다. 고르지 않았다 — 사람에게 "
              "보이고 고른 폴더의 열쇠(--folder)나 경로(--folder-path)로 간다:")
    for path, f in hits or near:
        folder_line_words(path_word(path), f)


def folder_layer_words(folders: list[Folder]) -> None:
    """폴더 한 층의 말 — 이름 · 열쇠 · 아래 폴더가 있나. 한 층이 비었으면 그렇다고 이른다."""
    if not folders:
        print("이 층에는 폴더가 없다")
    for f in folders:
        folder_line_words(f.name, f)


def folder_line_words(name: str, folder: Folder) -> None:
    """폴더 하나의 한 줄 — 이름(또는 경로) · 열쇠 · 아래 폴더가 있나."""
    print(f"{name} · 열쇠 {folder.id}{' · 아래 폴더 있음' if folder.has_sub else ''}")


def cmd_notices(args, ecm: Ecm) -> int:
    """ECM 알림 숫자를 읽어 말한다."""
    notice_words(ecm.notices())
    return EXIT_OK


def notice_words(notices: list[tuple[str, int]]) -> None:
    """알림 숫자마다 한 줄과 목록을 보는 길."""
    for word, n in notices:
        print(f"{word} {n}")
    print("목록은 list --box asked-me(받은 권한 요청) · i-asked(보낸 권한 요청) — 승인 · 반려는 사람이 화면에서 한다")
