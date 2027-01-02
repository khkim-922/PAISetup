"""문서함 명령이 받는 인자마다의 이름 · 고를 값 · 도움말을 정한다 — 문서에서 바꿀 것의 인자는 여기서 받기만 하고, 도움말은 ``ecm_change_args`` 의 표가 든다.

``ARGS`` 의 열쇠 하나가 인자 하나다. 어느 명령이 무엇을 받나는 손가락의 표(``ecm.FINGERS``)가 열쇠로 고른다. 세션 앞에서 한 번
가린 값을 명령의 몸이 받는 손(``prechecked``)도 여기 있다."""

from __future__ import annotations

import argparse
from collections.abc import Callable

from ecm_base import (ACCESS_OF_WORD, ACCESS_ROLES, AI_OK_FLAG, BOXES, CABINET_ALL_MAX, DEFAULT_PERIOD, DEFAULT_PER_PAGE, FILE_TYPES, FOLDER_SEP,
    HISTORY_PER_PAGE, PERIODS, SEARCH_COMPANY, SEARCH_DATE_FIELDS, SEARCH_MINE, SECURITY_PAIRS, SORTS, THIS_VERSION_FLAG)
import ep_command


AI_OK_HELP = "기밀 · 핵심기술 · 등급을 못 읽은 문서를 받는다 — 사람이 그 문서를 AI 로 보내도 된다고 답한 뒤에만 준다"

ARGS = {
    "object_id": (("object_id",), dict(help="문서 열쇠(16 자리 hex) — list · 메일 · 게시판의 문서함 첨부가 낸다")),
    "object_ids": (("object_ids",), dict(nargs="+", metavar="object_id", help="문서 열쇠들(16 자리 hex) — 지난 판 열쇠면 지금 판을 붙인다")),
    "search": (("--search",), dict(default="", help="찾을 낱말(화면의 찾기 칸)")),
    "period": (("--period",), dict(default=DEFAULT_PERIOD, choices=PERIODS,
                                   help=f"기간 — 화면의 기간 필터 값(1년은 12M · 전체는 ALL). 기본 {DEFAULT_PERIOD}")),
    "folder_mine": (("--folder",), dict(default="", help="폴더 — 내 문서함이면 목록 줄의 folder_id, --cabinet 과 함께면 그 문서함 안 "
                                                       "폴더 열쇠(fdr… — folders · find-folder 가 낸다 · 그 폴더에 바로 든 문서만)")),
    "box": (("--box",), dict(default="", choices=list(BOXES), help="왼쪽 메뉴의 다른 목록 — " +
                                                                  " · ".join(f"{k} {n}" for k, (_, n) in BOXES.items()))),
    "sort": (("--sort",), dict(default="", choices=list(SORTS),
                               help="정렬 — 목록 머리 글(등록일 정렬은 서버가 안 받는다). 안 주면 고친 날 새것부터")),
    "direction": (("--direction",), dict(default="desc", choices=["asc", "desc"], help="정렬 방향 — 기본 desc")),
    "type": (("--type",), dict(default="", choices=list(FILE_TYPES), help="꼴 모아보기 — 목록 위 아이콘과 같다")),
    "s_words": (("words",), dict(nargs="*", default=[], metavar="낱말",
                                 help="사람이 말한 문서 이름 그대로 — 따옴표 없이 여럿이어도 된다. 제목 낱말로 찾는다(--title 에 더한다)")),
    "s_title": (("--title",), dict(default="", help="제목 낱말(빈칸으로 여럿 — 기본은 다 맞아야)")),
    "any_word": (("--any-word",), dict(action="store_true", help="제목 낱말 가운데 하나만 맞아도")),
    "s_text": (("--text",), dict(default="", help="본문 낱말 — 문서 안의 글로 찾는다")),
    "s_owner": (("--owner",), dict(default="", help="소유자 이름")),
    "s_creator": (("--creator",), dict(default="", help="등록자 이름")),
    "since": (("--since",), dict(default="", help="기간 시작 YYYY-MM-DD(--until 과 함께)")),
    "until": (("--until",), dict(default="", help="기간 끝 YYYY-MM-DD")),
    "date_by": (("--date-by",), dict(default="modified", choices=list(SEARCH_DATE_FIELDS), help="기간의 기준 — 고친 날 · 등록일")),
    "s_ext": (("--ext",), dict(default="", dest="file_ext", help="꼴(확장자 하나 — xlsx 따위)")),
    "security_in": (("--security",), dict(action="append", choices=sorted({s for s, _ in SECURITY_PAIRS}), dest="security_in",
                                         help="보안등급(여러 번) — --scope mine 에서만 선다")),
    "scope": (("--scope",), dict(default=SEARCH_MINE, choices=[SEARCH_MINE, SEARCH_COMPANY],
                                 help="mine 내 문서함들(제 부서 · 프로젝트 · 기본) · company 볼 수 있는 전사 문서")),
    "s_per_page": (("--per-page",), dict(type=int, default=DEFAULT_PER_PAGE)),
    "name": (("name",), dict(help="폴더 이름(일부 · 두 글자부터)")),
    "h_per_page": (("--per-page",), dict(type=int, default=HISTORY_PER_PAGE)),
    "more": (("--more",), dict(action="store_true", help="보안등급 변경 이력과 활용 건수(열람 · 첨부 · 복사 · 추천)도")),
    "discard": (("--discard",), dict(action="store_true",
                                     help="편집 창에 저장 안 된 고침이 있어도 버리고 푼다 — 사람이 버려도 된다고 한 뒤에만")),
    "rename": (("--rename",), dict(default=None, help="새 이름(확장자 뺀)")),
    "tag": (("--tag",), dict(action="append", default=[], help="태그 전체를 이것들로(여러 번) — 한글 · 영문 · 숫자 · 10 개까지")),
    "add_tag": (("--add-tag",), dict(action="append", default=[], help="태그 하나 더하기(여러 번)")),
    "drop_tag": (("--drop-tag",), dict(action="append", default=[], help="태그 하나 빼기(여러 번)")),
    "clear_tags": (("--clear-tags",), dict(action="store_true", help="태그를 다 뺀다(--add-tag 와 함께면 그것만 남는다)")),
    "due": (("--due",), dict(default="", help="완료예정일 YYYY-MM-DD")),
    "confirm_props": (("--confirm",), dict(required=True, help="preview-props 가 낸 확인 열쇠")),
    "cabinet_opt": (("--cabinet",), dict(default="", help="부서 · 프로젝트 문서함 — 열쇠(cab…) · 이름(일부 · 여럿이 걸리면 후보를 내고 "
                                                          "멈춘다) · all(내 문서함과 볼 수 있는 문서함을 하나씩 — 앞 "
                                                          f"{CABINET_ALL_MAX} 곳까지). 안 주면 내 문서함")),
    "page": (("--page",), dict(type=int, default=1)),
    "per_page": (("--per-page",), dict(type=int, default=DEFAULT_PER_PAGE)),
    "json": (("--json",), dict(action="store_true", help="다른 손이 읽을 JSON — list 는 줄마다, 문서 하나의 명령은 끝 줄에")),
    "cabinet": (("cabinet",), dict(help="문서함 — cabinets 의 열쇠(cab…) · 이름(일부 · 여럿이 걸리면 후보를 내고 멈춘다)")),
    "parent": (("--parent",), dict(default="", help="이 폴더(fdr…) 아래 층 — 안 주면 문서함 바로 아래")),
    "find": (("--find",), dict(default="", help="이름이 꼭 맞는 폴더를 나무 전체에서 찾아 경로와 열쇠를 낸다 — 없으면 이름에 그 글이 "
                                                "든 폴더를 후보로 낸다(고르지 않는다)")),
    "query": (("query",), dict(help="이름(일부) · 또는 org:부서 이름(일부) · org:부서코드(부서원까지)")),
    "allow_picker": (("--allow-picker",), dict(action="store_true", help="기본 앱이 없어도 열어 사람이 고르는 창에서 고르게 둔다")),
    "ai_ok": ((AI_OK_FLAG,), dict(action="store_true", help=AI_OK_HELP)),
    "as_file": (("--as-file",), dict(action="store_true",
                                     help="짧은 문서도 글자를 대화에 싣지 않고 남긴 파일의 경로만 낸다 — 긴 문서는 이 깃발 없이도 그렇게 된다")),
    "sheets": (("--sheets",), dict(default="", help="엑셀에서 읽을 시트 — 이름을 / 로 잇는다(목차의 이름 그대로 · 줄표로 시작하는 이름은 --sheets=-이름)")),
    "pages": (("--pages",), dict(default="", help="워드 · PDF 에서 읽을 쪽 번호 — 쉼표로 잇는다")),
    "tables": (("--tables",), dict(default="", help="워드 · PDF 에서 받을 표 번호 — 쉼표로 잇는다. 앞 읽기가 남긴 평문이 있으면 문서를 다시 받지 않고 거기서 받는다")),
    "max_cells": (("--max-cells",), dict(type=int, default=None, help="엑셀 한 부름이 읽을 글로 받는 칸 수의 한도(0 은 한도 없음) — 넘친 "
                                                                       "시트의 뒤는 --range 로 그 자리만 받는다. 넘친 부름은 평문 .xlsx 를 안 남긴다")),
    "slides": (("--slides",), dict(default="", help="파워포인트에서 읽을 장 번호 — 쉼표로 잇는다")),
    "range": (("--range",), dict(default="", help="엑셀 시트 안에서 읽을 범위 — 「시트!A1 주소」(보기 Data!A100:J200 · Data!5:20), 여럿은 / 로 잇는다")),
    "outline": (("--outline",), dict(action="store_true", help="구조만 받는다 — 엑셀은 목차와 시트마다 앞 몇 행, 파워포인트는 장 제목, "
                                                               "워드 · PDF 는 쪽 수와 머리말. 다른 고름과 함께 주지 않는다")),
    "ocr": (("--ocr",), dict(action="store_true", help="스캔본 PDF 의 고른 쪽(--pages 와 함께)을 판독한다 — 글이 빈 PDF 가 스캔본일 때만. "
                                                         "판독 글과 그 쪽 그림을 함께 남긴다(수치 · 고유명사는 그림과 대조한다)")),
    "fresh": (("--fresh",), dict(action="store_true",
                                 help="남겨 둔 글자(같은 고름으로 남긴 고른 글자도)가 있어도 문서를 다시 받는다 — 표 · 그림을 뜨려고 받은 파일이 있어야 하거나 남긴 글자가 이상할 때")),
    "this_version": ((THIS_VERSION_FLAG,), dict(action="store_true",
                                               help="받은 열쇠가 지난 판이어도 그 판을 읽는다(open 은 띄운다) — 안 주면 지금 판이다. 사람이 그 지난 판을 짚었을 때만(versions 의 id 따위)")),
    "path": (("path",), dict(help="edit 가 낸 받은 파일")),
    # 바꿀 것의 인자 — 그 말은 EDIT_CHANGES 가 들고 편집 명령의 --help 가 changes_map 으로 한 번 편다
    "replace": (("--replace",), dict(nargs=2, action="append", default=[], metavar=("옛조각", "새조각"),
                                     help=argparse.SUPPRESS)),
    "replace_file": (("--replace-file",), dict(nargs=2, action="append", default=[], metavar=("옛파일", "새파일"),
                                               help=argparse.SUPPRESS)),
    "insert_from": (("--insert-from",), dict(action="append", default=[], metavar="파일",
                                             help=argparse.SUPPRESS)),
    "after": (("--after",), dict(type=int, default=None, metavar="번호", help=argparse.SUPPRESS)),
    "rebuild_from": (("--rebuild-from",), dict(default=None, metavar="파일", help=argparse.SUPPRESS)),
    "drop_pivots": (("--drop-pivots",), dict(action="store_true", help=argparse.SUPPRESS)),
    "drop_design": (("--drop-design",), dict(action="store_true", help=argparse.SUPPRESS)),
    "sheets_from": (("--sheets-from",), dict(default=None, metavar="파일", help=argparse.SUPPRESS)),
    "ops": (("--ops",), dict(default=None, metavar="파일", help=argparse.SUPPRESS)),
    "desc_opt": (("--desc",), dict(default="", help="수정 내용 — 주면 고친 뒤 올리기 미리 보기와 확인 열쇠까지 낸다")),
    "desc": (("--desc",), dict(required=True, help="수정 내용 — 편집완료 창의 글칸 · 동료가 판 이력에서 읽을 한 줄")),
    "confirm_checkin": (("--confirm",), dict(required=True, help="preview-checkin(또는 --desc 를 준 edit · change)이 낸 확인 열쇠")),
    "file": (("path",), dict(help="올릴 PC 의 파일")),
    "reg_cabinet": (("--cabinet",), dict(required=True, help="문서함 — 열쇠(cab…) · 이름(일부 · 여럿이 걸리면 후보를 내고 멈춘다)")),
    "reg_folder": (("--folder",), dict(default="", help="폴더 열쇠(fdr…) — folders 가 낸다")),
    "reg_folder_path": (("--folder-path",), dict(default="", help=f"폴더 경로 — 「이름 {FOLDER_SEP} 이름」(화면 · 목록 줄의 꼴)")),
    "security": (("--security",), dict(required=True, choices=sorted({s for s, _ in SECURITY_PAIRS}),
                                       help="보안등급 — 1A 기밀 · 2A 사외비A · 2B 사외비B · 3A 일반")),
    "open": (("--open",), dict(required=True, choices=["T", "F"], dest="open_flag", help="공개(T) · 비공개(F) — 1A 는 F, 3A 는 T 만")),
    "title": (("--title",), dict(default="", help="등록 이름(확장자 뺀) — 안 주면 파일 이름")),
    "confirm_register": (("--confirm",), dict(required=True, help="preview-register 가 낸 확인 열쇠")),
    **{f"grant_{word}": ((f"--{word}",), dict(action="append", default=[], metavar="사람",
                                              help=f"{ACCESS_ROLES[role]} 로 준다 — 이름 · 이름/메일ID · 이름/메일 주소 · org:부서코드 · "
                                                   "org:부서 이름 (여러 번)"))
       for word, role in ACCESS_OF_WORD.items()},
    **{f"grant_{word}_file": ((f"--{word}-file",), dict(action="append", default=[], metavar="파일",
                                                        help=f"{ACCESS_ROLES[role]} 로 줄 사람 파일 — 줄마다 --{word} 에 줄 말 하나 · "
                                                             f"{ep_command.LINE_COMMENT} 뒤는 버린다(company-directory 의 find --out 이 쓰는 "
                                                             "people.txt 그대로). 한 줄이라도 못 풀면 아무것도 안 짓는다 (여러 번)"))
       for word, role in ACCESS_OF_WORD.items()},
    "people_file": ((ep_command.PEOPLE_FLAG,), dict(dest="people_file", action="append", default=None, metavar="파일",
                                                    help=f"{ep_command.PEOPLE_HELP} — 사람마다 「이름/메일ID」 로 찾아 --people-as 의 칸으로 준다. "
                                                         "한 사람이라도 못 풀면 아무것도 안 짓는다")),
    "people_as": (("--people-as",), dict(default=None, choices=list(ACCESS_OF_WORD),
                                         help=f"{ep_command.PEOPLE_FLAG} 의 사람에게 줄 칸 — " +
                                              " · ".join(f"{w} {ACCESS_ROLES[r]}" for w, r in ACCESS_OF_WORD.items()))),
    "revoke": (("--revoke",), dict(action="append", default=[], metavar="사람",
                                   help="권한을 거둔다 — 이름 · 이름/메일ID · 이름/메일 주소 · org:… (여러 번)")),
    "clear": (("--clear",), dict(action="store_true", help="지금 명단을 다 비우고 시작한다(소유자 · 본인 줄은 남는다)")),
    "with_subs": (("--with-subs",), dict(action="store_true", help="org: 를 아래 부서까지 펼친다(안 주면 화면처럼 바로 든 사람만)")),
    "confirm_access": (("--confirm",), dict(required=True, help="preview-access 가 낸 확인 열쇠")),
    "ext": (("ext",), dict(help="확장자(.docx 꼴)")),
    "to": (("--to",), dict(action="append", required=True, metavar="사람",
                           help="받는 분 — 이름 · 이름/메일ID · 이름/메일 주소 (여러 번 · 본인은 화면도 안 받는다)")),
    "teams_role": (("--role",), dict(dest="teams_role", default="edit", choices=list(ACCESS_OF_WORD),
                                     help="공유로 줄 권한 — " + " · ".join(f"{w} {ACCESS_ROLES[r]}" for w, r in ACCESS_OF_WORD.items())
                                          + " (안 주면 edit)")),
    "team": (("--team",), dict(required=True, help="팀 이름 — teams-places 가 낸다")),
    "channel": (("--channel",), dict(default="", help="채널 이름 — 팀의 채널이 하나면 안 준다")),
    "teams_folder": (("--folder-path",), dict(dest="teams_folder", default="",
                                              help=f"채널 폴더 아래 경로 「이름 {FOLDER_SEP} 이름」 — 안 주면 채널 폴더")),
    "readonly": (("--readonly",), dict(action="store_true", help="공유(읽기전용)로 등록 — 안 주면 편집(공동작업)")),
    "confirm_teams": (("--confirm",), dict(required=True, help="preview-teams 가 낸 확인 열쇠")),
    "discard_teams": (("--discard-teams-file",), dict(action="store_true", required=True,
                                                      help="Teams 쪽 파일이 지워지고 거기서 고친 것이 사라진다는 것을 사람에게 확인받았다")),
    "kept_words": (("words",), dict(nargs="*", default=[], metavar="낱말",
                                    help="찾을 낱말 — 제목 · 태그 · 본문에 부분 글자로 모두 들어 있어야 한다(조사 붙은 낱말도)")),
    "kept_folder": (("--folder",), dict(default="", dest="kept_folder", help="폴더 경로의 일부 — 남긴 글자 인덱스의 폴더 칸에서 찾는다")),
    "kept_security": (("--security",), dict(default="", dest="kept_security", choices=sorted({s for s, _ in SECURITY_PAIRS}),
                                            help="보안등급(1A · 2A · 2B · 3A) — 인덱스에 남은 등급으로 거른다")),
    "kept_limit": (("--limit",), dict(type=int, default=10, dest="kept_limit", help="낼 줄 수 — 기본 10")),
}


def prechecked(args, check: Callable):
    """그 손가락의 가림(``check``)이 낸 값 — 명령줄 판은 ``precheck`` 가 한 번 가려 ``args.prechecked`` 에 둔 값을 쓰고(바꿀 것 · 사람 파일 ·
    남긴 글자를 두 번 읽지 않는다), 손으로 부른 판은 여기서 가린다."""
    return args.prechecked if hasattr(args, "prechecked") else check(args)
