"""문서함 명령의 표를 든다 — 명령마다 무엇을 받고 · 문서함을 바꾸고 · 어느 손이 하나 — 그리고 명령줄을 풀어 세션보다 먼저 가리고, 고른 손을 불러 멈춘 까닭을 종료 값으로 옮긴다.

명령의 일은 여기 없다 — 표(``FINGERS``)의 한 줄이 가리키는 ``cmd_…`` 가 든 파일이 한다. 차례와 막는 까닭은 ``references/DESIGN.md``, 서버의 주소와 꼴은
``references/SOURCES.md`` 「사내 ECM 에서 잰 것」이 든다. 표준 라이브러리와 형제 스킬 ep-login · drm-office-read 의 손만 쓴다.

⚠ 에이전트는 받은 파일을 기본 앱으로 **화면에 띄우고**, 편집 열기는 동료도 쓰는 문서를 서버에서 잠근다 — 사람이 보는 대화에서만
쓰고(찾기 `search` 와 읽기 `read` 만 일일 보고의 사람 없는 실행이 쓴다 — `read` 는 받은 그 문서만 닫는다), 편집은 사람이 그 문서를 확인한 뒤에만 부른다. 바꾸는 요청은 편집 열기 · 편집취소 · 등록 · 속성(권한 · 이름 · 태그 · 완료일) 저장 · 메일로 첨부하기(쪽지 · 임시메일) · 팀즈로 보내기(공유 · 등록 · 등록 취소)만 짓고 그 밖은 서버에 닿기 전에
``Refused`` 로 막는다. 되돌리기 어려운 끝(등록 · 판 올리기 · 권한 · 속성 저장 · 팀즈로 보내기)은 미리 보기가 낸 확인 열쇠로만 간다.

어떻게 부르나
    명령줄은 곁의 ``company_ecm.py <명령>`` 이다 — 세션을 맞춘 뒤 이 모듈의 ``run`` 을 부른다(이 파일을 바로 부르면 세션 넘김을
    건너뛴다). 명령은 손가락의 표(``FINGERS``)가 든다 — 인자 · 세션이 드나 · 바꾸는가 · ``--help`` 의 지도가 다 그 표에서 선다.

무엇을 내나
    명령줄의 종료 값은 사내 앱 명령이 함께 쓰는 한 표(형제 스킬 ep-login 의 ``ep_command``)이고, 그 범례는 ``--help`` 끝(``EXITS``)이
    낸다.

    갈래 예외는 ``EcmError`` 아래에 선다(``ecm_base``). 메시지가 제 다음 걸음까지 드는 예외는
    ``stepped=True`` 로 올린다 — 명령줄은 그 표지도 「다음:」 도 없는 종료 1 에만 도구 고장의 걸음을 붙인다. ``default_app.DefaultAppNeeded`` · ``ValueError``(확장자 꼴) ·
    ``OSError`` · ``subprocess.TimeoutExpired`` 는 그 아래가 아니다 — 명령줄은 따로 잡아 ``EXIT_DEFAULT_APP`` · ``EXIT_FAIL`` 로 내고,
    손으로 부르는 쪽도 따로 잡아야 한다.

    부작용 — 에이전트가 받은 파일(``ECM_DOCS_ROOT`` 아래)은 지우지도 옮기지도 않는다. 뽑은 글자를 남기는 것은 ``ecm_kept`` 가 든다.

환경변수(``from_env``)
    ``ECM_URL``           ECM 주소 — ``…/ECM`` 까지                         기본 ``DEFAULT_URL``(ep-login ``places.json``)
    ``MAILBOX_COOKIES``   세션 파일(Playwright 저장 상태) — ``--session`` 을 안 주면 이 값, 빈 글자면 받는 손(스킬
                          ep-login)의 차례(``ep_session.session_path`` — 받는 손 곁 ``places.json`` 의 기본 자리)이고
                          그 자리에 파일이 있을 때만 낸다 — 없으면 ``SessionMissing``
    ``ECM_AGENT_URL``     ECM 에이전트 웹소켓                               기본 ``ws://localhost:8383/``
    ``ECM_DOCS_ROOT``     에이전트가 받은 파일을 두는 자리                   기본 ``DEFAULT_DOCS_ROOT``(곁의 스킬 drm-office-read 의
                                                                             ``scripts/places.json`` 의 ``ecm_docs_root``)
    ``ECM_DRM_READER``    글자를 뽑는 손                                     기본 ``DEFAULT_READER``(곁의 스킬 drm-office-read 의
                                                                             ``scripts/read-drm.ps1``)
    ``ECM_TEXT_DIR``      read 가 뽑은 글자를 남기는 자리                    기본 데이터 뿌리의 ``company-ecm`` · 뿌리가 없으면 ``~/.company-ecm-text``
    문서함 열쇠 · 계정은 환경변수로 받지 않는다 — 그 사람의 ECM 메인 화면과 에이전트의 폴더에서 읽는다.
"""

from __future__ import annotations

import argparse
import pathlib
import subprocess
import sys
from dataclasses import dataclass

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import default_app  # noqa: E402 — 제 폴더를 sys.path 에 넣은 뒤에 싣는다
from ecm_base import (ACCESS_OF_WORD, AgentDown, ArgsError, Classified, EXITS, EXIT_ARGS, EXIT_CLASSIFIED, EXIT_DEFAULT_APP, EXIT_FAIL, EXIT_SESSION,
    EXIT_STALE, EcmError, NOT_HERE, ORGAN_NAME_SHORT, PERSON_NAME_SHORT, SPEC_ORGAN, SPEC_PERSON, SecurityUnread, SessionExpired, SessionMissing,
    Stale, _object_id, folder_key, search_name, spec_kind, url_from_env)
from ecm_server import Ecm
from ecm_login import AGENT_LOGIN_NEXT, OrdinaryMissing, cmd_session
from ecm_list import _pre_folders, _pre_list, cmd_cabinets, cmd_count, cmd_folders, cmd_list, cmd_notices
from ecm_search import _pre_find_folder, _pre_search, cmd_find_folder, cmd_search
from ecm_versions import cmd_latest, cmd_versions
from ecm_doc import cmd_can, cmd_doc, cmd_link, cmd_mail_attach
from ecm_windows import cmd_default_app, cmd_open
from ecm_read import cmd_read, read_route
from ecm_change_args import EDIT_CHANGES, EDIT_CHANGE_ARGS, changes_map, changes_of
from ecm_edit import _pre_change, cmd_change, cmd_edit
from ecm_checkin import DESC_EMPTY_CHECKIN, DESC_EMPTY_PREVIEW, checkin_inputs, cmd_checkin, cmd_preview_checkin
from ecm_cancel import cmd_cancel_edit
from ecm_register import _pre_register, cmd_preview_register, cmd_register
from ecm_people import cmd_who
from ecm_access import access_specs, cmd_access, cmd_apply_access, cmd_preview_access
from ecm_props import _pre_props, cmd_apply_props, cmd_preview_props
from ecm_args import ARGS, prechecked
from ecm_teams import cmd_preview_teams, cmd_teams_cancel, cmd_teams_link, cmd_teams_places, cmd_teams_register
from ecm_kept_index import cmd_index_kept, cmd_search_kept
import ep_command


# ── 세션 전에 가리기 — 서버 없이 가릴 수 있는 값은 세션을 받기 전에 멈춘다 ──────────────
# 틀린 열쇠 하나로 사람이 로그인을 다시 하고 나서야 「열쇠가 틀렸다」를 듣지 않게 한다. 말은 손 안의 같은 함수가 내니 세션 뒤의 말과
# 같다 — 손을 바로 부르는 쪽(라이브러리)도 그 함수들을 그대로 지난다

def _check_query(value: str) -> None:
    """who 의 찾는 말 — 이름(일부)은 두 글자부터, org: 뒤는 부서 코드이거나 두 글자부터."""
    kind, rest = spec_kind(value)
    if kind == SPEC_ORGAN:
        search_name(rest, ORGAN_NAME_SHORT)
    elif kind == SPEC_PERSON:
        search_name(value, PERSON_NAME_SHORT)


ARG_CHECKS = {        # ARGS 의 열쇠 → 그 칸 하나를 서버 없이 가리는 손(빈 값은 안 본다)
    "object_id": _object_id,
    "parent": folder_key,
    "reg_folder": folder_key,
    "query": _check_query,
}


def _dest(key: str) -> str:
    """ARGS 의 열쇠 → argparse 가 그 값을 두는 이름 — ``dest`` 를 안 줬으면 첫 깃발에서 짓는다."""
    flags, kw = ARGS[key]
    return kw.get("dest") or flags[0].lstrip("-").replace("-", "_")


def precheck(args) -> None:
    """서버 없이 가릴 수 있는 값을 세션보다 먼저 가리고 셈한다 — 칸 하나는 ``ARG_CHECKS``, 칸 여럿은 그 손가락의 ``check``. 못 쓸 값이면
    ``ArgsError``(조각 파일이 없거나 UTF-8 이 아닐 때도 · 받은 파일이 오피스 꼴이 아니면 ``EcmError``). ``check`` 가 낸 값(가린 바꿀 것 ·
    권한 말 · read 의 길)은 ``args.prechecked`` 에 두어 명령 몸이 다시 안 가린다(``prechecked``). 그 밖에는 아무것도 안 건드린다."""
    finger = FINGERS[args.command]
    for key in finger.args:
        value = getattr(args, _dest(key), None)
        if key in ARG_CHECKS and isinstance(value, str) and value.strip():
            ARG_CHECKS[key](value)
    if finger.check:
        args.prechecked = finger.check(args)


# ── 손가락의 표 — 명령 하나가 한 줄이다 ───────────────────────────────────
# 손가락을 더하거나 빼는 일은 이 표의 줄(과 필요하면 ARGS · EDIT_CHANGES 의 줄)과 그 일을 하는 손 하나다. 명령줄의 인자 · 세션이
# 드나 · 바꾸는가(company_ecm.py 가 세션 손부터 받아 한 번만 돈다) · --help 의 지도가 다 이 표에서 선다

@dataclass(frozen=True)
class Pass:
    """화면 패스 하나 — 사람이 웹 앱에서 화면 하나를 열고 칸을 바꾸고 끝 단추를 누르는 단위."""
    start: str       # 출발 — 무엇에서 시작하나
    end: str         # 끝 — 무엇으로 끝나나
    guard: str = ""  # 손이 지키는 선 — 끝이 되돌리기 어려우면 열쇠


@dataclass(frozen=True)
class Finger:
    """손가락 하나 — 명령 하나다."""
    pass_name: str           # PASSES 의 열쇠
    word: str                # 무엇을 하나 — --help 의 한 줄
    args: tuple[str, ...]    # ARGS 의 열쇠들
    run: object              # (명령줄 인자, Ecm | None) → 종료 값
    session: bool = True     # 사내 세션이 드나
    mutating: bool = False   # 문서함을 바꾸나(잠금 · 판 · 새 문서 · 권한)
    agent: object = False    # 이 PC 의 문서함 에이전트를 부르나 — 참 · 거짓, 또는 (명령줄 인자) → 참 · 거짓. 그 에이전트는 이 로그온에 평소 EP
                             # 로그인이 있어야 문서를 연다(명령 틀이 먼저 묻는다 — uses_agent)
    check: object = None     # (명령줄 인자) → 가리거나 셈한 값 — 칸 여럿에 걸친 값을 서버 없이 가리고(바꿀 것 · 권한 말) 셈한다(read 의 길).
                             # precheck 가 세션 앞에서 한 번 돌고 명령 몸은 prechecked 로 받는다. 칸 하나는 ARG_CHECKS 가 든다


def uses_agent(finger: "Finger", args) -> bool:
    """이 명령 한 판이 문서함 에이전트를 부르나 — 손가락 표의 ``agent`` 가 값이면 그 값, 함수면 그 인자로 가린다(read 는 남긴 글자가 있으면
    에이전트를 안 부른다)."""
    return finger.agent(args) if callable(finger.agent) else bool(finger.agent)


PASSES = {
    "찾기": Pass("내 문서함 · 부서 · 프로젝트 문서함 · 그 안 폴더 · 왼쪽 메뉴의 목록 · 전사 검색 · 폴더 나무", "읽기만"),
    "문서": Pass("문서 열쇠", "읽기만 — 속성 화면 · 판 이력 · 지금 할 수 있는 것 · 권한 명단 · 사람 찾기"),
    "보기": Pass("문서 열쇠", "에이전트가 받아 화면에 띄운다 — read 는 창을 닫고 글자를 남긴다",
                 "기밀 · 핵심기술 · 등급 모름은 받기 전에 멈춘다(사람에게 물은 뒤 --ai-ok)"),
    "편집": Pass("문서 열쇠(잠그고 연다) → 그 받은 파일", "checkin --confirm — 늘 다음 판으로 올린다 · 그만두면 cancel-edit",
                 "잠그기 전에 못 할 까닭을 가린다 · 기밀 · 핵심기술 · 등급 모름은 걸음마다 멈춘다(--ai-ok) · 올리기는 미리 보기의 "
                 "열쇠로만 · 창에 고침이 남으면 안 닫는다"),
    "등록": Pass("PC 의 파일", "register --confirm — 새 문서 0.0 판", "폴더가 그 문서함의 것 · 같은 이름이면 안 올린다 · 열쇠로만"),
    "권한": Pass("문서 열쇠", "apply-access --confirm — 속성 화면의 저장 하나",
                 "명단을 사람까지 풀어 보이고 열쇠로만 · 소유자 · 본인 줄은 안 바꾼다 · 안 잰 꼴의 문서는 멈춘다"),
    "팀즈": Pass("문서 열쇠", "teams-register --confirm — 팀즈로 공유하기 + 팀즈에 문서 등록(잠긴다 · 팀 폴더에 파일)",
                 "받는 분 · 권한 · 팀 폴더를 미리 보이고 열쇠로만 · 동명이인 · 없는 팀 · 여러 채널은 고르지 않고 멈춘다 · 잠긴 문서는 안 보낸다 · "
                 "취소는 Teams 쪽 파일을 지우니 확인 깃발로만"),
    "속성": Pass("문서 열쇠", "apply-props --confirm — 속성 화면의 저장 하나(이름 · 태그 · 완료일)",
                 "미리 보기의 열쇠로만 · 권한 · 보안등급 · 폴더는 그대로 다시 싣고 다시 읽어 본다 · 안 잰 꼴의 문서는 멈춘다"),
    "손질": Pass("이 PC", "읽기만"),
}

PROPS_ARGS = ("object_id", "rename", "tag", "add_tag", "drop_tag", "clear_tags", "due")
REGISTER_ARGS = ("file", "reg_cabinet", "reg_folder", "reg_folder_path", "security", "open", "title")
ACCESS_ARGS = ("object_id", *(f"grant_{w}" for w in ACCESS_OF_WORD), *(f"grant_{w}_file" for w in ACCESS_OF_WORD), "people_file",
               "people_as", "revoke", "clear", "with_subs")

TEAMS_ARGS = ("object_id", "to", "teams_role", "team", "channel", "teams_folder", "readonly")
FINGERS = {
    "cabinets": Finger("찾기", "볼 수 있는 부서 · 프로젝트 문서함과 그 열쇠 — 제 부서가 맨 앞", (), cmd_cabinets),
    "folders": Finger("찾기", "문서함의 폴더 한 층과 열쇠 — --find 면 나무 전체에서 이름으로 찾아 경로를 낸다(꼭 맞는 것이 없으면 "
                      "이름에 그 글이 든 후보)", ("cabinet", "parent", "find"), cmd_folders, check=_pre_folders),
    "list": Finger("찾기", "문서 목록 · 찾기 — 줄마다 판 · 올린 이 · 폴더 · 보안 · 잠금 · 문서 열쇠. 문서함 안 폴더 · 왼쪽 메뉴의 목록"
                   "(--box) · 정렬 · 꼴 모아보기", ("search", "period", "folder_mine", "cabinet_opt", "box", "sort", "direction", "type",
                                                  "page", "per_page", "json"), cmd_list, check=_pre_list),
    "count": Finger("찾기", "문서 건수 — --cabinet all 이면 문서함마다와 합", ("search", "period", "folder_mine", "cabinet_opt", "box",
                                                                         "type"), cmd_count, check=_pre_list),
    "search": Finger("찾기", "전사 검색 · 본문 검색 — 제목 · 본문 · 소유자 · 등록자 · 기간 · 꼴 · 보안등급으로. 내가 볼 수 있는 문서만",
                     ("s_words", "s_title", "any_word", "s_text", "s_owner", "s_creator", "since", "until", "date_by", "s_ext", "security_in",
                      "scope", "page", "s_per_page"), cmd_search, check=_pre_search),
    "find-folder": Finger("찾기", "볼 수 있는 모든 문서함에서 이름에 그 글이 든 폴더와 열쇠 — 요청 하나(문서함 하나의 나무를 다 훑으려면 "
                          "folders --find)", ("name",), cmd_find_folder, check=_pre_find_folder),
    "doc": Finger("문서", "문서 하나의 판 · 잠금 · 보안등급 · 이름 — 속성 화면 한 번 읽기(파일을 안 받는다)", ("object_id",), cmd_doc),
    "versions": Finger("문서", "판 이력 — 판마다 올린 이 · 때 · 수정 내용 · 그 판의 열쇠(지난 판을 read · open 한다). --more 면 보안등급 "
                       "변경 · 활용 건수도", ("object_id", "page", "h_per_page", "more"), cmd_versions),
    "latest": Finger("문서", "옛 열쇠(메일 · 게시판에 남은 지난 판) → 지금 판의 열쇠", ("object_id",), cmd_latest),
    "link": Finger("문서", "문서의 보기 링크 — 화면의 「URL 복사」 꼴을 지금 판의 열쇠로 짓는다(서버에 임시 파일을 안 짓는다). 권한이 있는 "
                   "사람에게만 열린다", ("object_id", "json"), cmd_link),
    "mail-attach": Finger("문서", "메일로 첨부하기 — 문서들의 지금 판을 가리키는 쪽지를 붙인 빈 임시메일을 내 메일함에 짓는다(안 나간다 · "
                          "받는 사람 · 글은 company-mail 의 draft draft 가 얹는다)", ("object_ids", "json"), cmd_mail_attach, mutating=True,
                          check=lambda a: [_object_id(k) for k in a.object_ids]),
    "can": Finger("문서", "그 문서에 지금 할 수 있는 것 — 잠금(누가) · 우클릭 메뉴의 켜진 것 · 꺼진 것", ("object_id",), cmd_can),
    "notices": Finger("문서", "ECM 알림 숫자 — 받은 · 보낸 권한 · 보안등급 · 검토 요청", (), cmd_notices),
    "access": Finger("문서", "문서에 걸린 권한(편집 · 복사 · 읽기) 명단", ("object_id",), cmd_access),
    "who": Finger("문서", "ECM 이 아는 사람 · 부서 — 권한에 줄 사람을 고른다", ("query",), cmd_who),
    "open": Finger("보기", "문서를 받아 화면에 띄운다(창이 남는다 · 사람이 보는 창이라 등급 문을 안 지난다 — 글자 · 그림은 read 로)",
                   ("object_id", "allow_picker", "this_version"), cmd_open, agent=True),
    "read": Finger("보기", "문서를 받아 글자를 뽑고 창을 닫는다 — 글자는 문서 열쇠로 남고, 같은 열쇠는 남긴 글자로 답한다. 고름(시트 · 범위 "
                   "· 장 · 쪽 · 표)은 먼저 고름 없이나 --outline 으로 읽어 글 맨 위 「목차」 · 「표 목록」에서 고른다",
                   ("object_id", "allow_picker", "ai_ok", "as_file", "fresh", "this_version", "sheets", "slides", "pages", "tables", "max_cells", "range", "outline",
                    "ocr", "json"), cmd_read, agent=lambda a: prechecked(a, read_route).needs_agent,
                   check=read_route),
    "edit": Finger("편집", "잠그고 읽기 쓰기로 연다 — 바꿀 것을 주면 열린 창에서 고쳐 저장하고, --desc 면 올리기 미리 보기까지",
                   ("object_id", "ai_ok", *EDIT_CHANGE_ARGS, "desc_opt"), cmd_edit, mutating=True, check=changes_of, agent=True),
    "change": Finger("편집", "편집으로 열린 그 문서를 창 안에서 고쳐 저장한다(창은 남긴다) — --desc 면 올리기 미리 보기까지",
                     ("object_id", "path", "ai_ok", *EDIT_CHANGE_ARGS, "desc_opt"), cmd_change, check=_pre_change),
    "preview-checkin": Finger("편집", "올리기 미리 보기 — 창의 고침을 저장하고 지금 판 · 수정 내용 · 확인 열쇠를 낸다(서버를 안 바꾼다)",
                              ("object_id", "path", "desc", "ai_ok"), cmd_preview_checkin,
                              check=lambda a: checkin_inputs(a.path, a.object_id, a.desc, DESC_EMPTY_PREVIEW)),
    "checkin": Finger("편집", "미리 본 그대로 다음 판으로 올린다 — 열쇠가 맞고 창에 고침이 안 남았을 때만",
                      ("object_id", "path", "desc", "confirm_checkin"), cmd_checkin, mutating=True,
                      check=lambda a: checkin_inputs(a.path, a.object_id, a.desc, DESC_EMPTY_CHECKIN)),
    "cancel-edit": Finger("편집", "편집취소 — 내가 잠근 문서의 잠금을 푼다(편집 창을 닫고 고친 것은 버린다 · 판은 그대로)",
                          ("object_id", "discard"), cmd_cancel_edit, mutating=True, agent=True),
    "preview-register": Finger("등록", "새 문서 등록 미리 보기 — 자리 · 이름 · 보안 · 확인 열쇠(올리지 않는다)", REGISTER_ARGS,
                               cmd_preview_register, check=_pre_register),
    "register": Finger("등록", "미리 본 그대로 새 문서로 올린다 — 열쇠가 맞을 때만", (*REGISTER_ARGS, "confirm_register"), cmd_register,
                       mutating=True, check=_pre_register, agent=True),
    "preview-access": Finger("권한", "권한 바꾸기 미리 보기 — 더함 · 뺌 · 옮김 · 뒤 명단 · 확인 열쇠(안 바꾼다)", ACCESS_ARGS,
                             cmd_preview_access, check=access_specs),
    "apply-access": Finger("권한", "미리 본 그대로 권한을 바꾸고 다시 읽는다 — 열쇠가 맞을 때만", (*ACCESS_ARGS, "confirm_access"),
                           cmd_apply_access, mutating=True, check=access_specs),
    "preview-props": Finger("속성", "이름 · 태그 · 완료일 바꾸기 미리 보기 — 지금 · 뒤 · 확인 열쇠(안 바꾼다)", PROPS_ARGS, cmd_preview_props,
                            check=_pre_props),
    "apply-props": Finger("속성", "미리 본 그대로 이름 · 태그 · 완료일을 바꾸고 다시 읽는다 — 열쇠가 맞을 때만",
                          (*PROPS_ARGS, "confirm_props"), cmd_apply_props, mutating=True, check=_pre_props),
    "teams-places": Finger("팀즈", "등록할 수 있는 팀 · 채널과 최근 저장한 팀 폴더", (), cmd_teams_places),
    "preview-teams": Finger("팀즈", "팀즈 공동 편집 미리 보기 — 받는 분과 그 지금 권한 · 팀 폴더 · 확인 열쇠(안 바꾼다)", TEAMS_ARGS,
                            cmd_preview_teams),
    "teams-register": Finger("팀즈", "미리 본 그대로 팀즈로 공유하고 팀 폴더에 등록한다 — 열쇠가 맞을 때만 · 공동 편집 주소를 낸다",
                             (*TEAMS_ARGS, "confirm_teams"), cmd_teams_register, mutating=True),
    "teams-link": Finger("팀즈", "팀즈에 등록된 문서의 공동 편집 주소", ("object_id",), cmd_teams_link),
    "teams-cancel": Finger("팀즈", "팀즈 등록 취소 — 잠금이 풀리고 Teams 쪽 파일이 지워진다(--discard-teams-file 로만)",
                           ("object_id", "discard_teams"), cmd_teams_cancel, mutating=True),
    "session": Finger("손질", "ECM 세션이 살았나 본다", (), cmd_session),
    "default-app": Finger("손질", "확장자의 기본 앱 상태와 이 PC 의 해시 계산을 본다 — 쓰지 않는다(기본 앱이 안 서는 PC 를 들여다볼 때만)",
                          ("ext",), cmd_default_app, session=False),
    "index-kept": Finger("손질", "남긴 글자(.md)를 SQLite 인덱스에 채운다 — 메타데이터는 바뀐 장의 열쇠마다 한 번씩 서버를 묻는다. "
                          "창 · 에이전트는 안 쓴다", (), cmd_index_kept),
    "search-kept": Finger("손질", "남긴 글자 인덱스에서 질의로 찾는다 — 세션 없이. 기밀 · 핵심기술 · 등급 미상은 발췌 없이 열쇠만 낸다"
                           "(--ai-ok 면 발췌)", ("kept_words", "kept_folder", "kept_security", "kept_limit", "ai_ok"), cmd_search_kept,
                          session=False),
}


def help_map() -> str:
    """--help 의 지도 — 패스마다 출발 → 손가락 → 끝 · 지키는 선, 편집 패스의 바꿀 것 이름, 안 하는 것, 종료 값. 표에서 짓는다."""
    lines = ["할 수 있는 것의 지도 — 패스(사람이 화면 하나를 열고 칸을 바꾸고 끝 단추를 누르는 단위)마다 출발 → 손가락 → 끝.",
             "되돌리기 어려운 끝(등록 · 판 올리기 · 권한 · 속성 저장)은 미리 보기가 낸 확인 열쇠로만 간다. 인자는 <명령> --help."]
    for name, ps in PASSES.items():
        lines.append(f"\n{name} — 출발: {ps.start} · 끝: {ps.end}" + (f"\n  지키는 선: {ps.guard}" if ps.guard else ""))
        lines += [f"  {cmd:<17}{f.word}" for cmd, f in FINGERS.items() if f.pass_name == name]
        if name == "편집":
            lines.append(f"  바꿀 것: {' · '.join(EDIT_CHANGES)} — 무엇을 하고 어떤 값을 받나는 edit --help")
    lines.append("\n안 하는 것 — 사람이 화면에서 한다")
    lines += [f"  {w}" for w in NOT_HERE.values()]
    lines.append("\n" + EXITS)
    return "\n".join(lines)


def parser() -> argparse.ArgumentParser:
    """명령줄 — 손가락의 표에서 짓는다. 부르는 쪽(company_ecm.py)도 이것으로 인자를 먼저 가린다(--help 는 세션 없이 끝난다)."""
    p = argparse.ArgumentParser(description="사내 문서함(ECM) — 찾고 읽고, 사람이 확인한 문서는 고쳐 다음 판으로 올리고, "
                                "새 문서로 올리고, 권한을 주고 거둔다", epilog=help_map(), formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--session", help="세션 파일(Playwright 저장 상태) — 안 주면 MAILBOX_COOKIES, 빈 글자면 ep-login places.json 기본 자리")
    sub = p.add_subparsers(dest="command", required=True, metavar="<명령>")   # 명령마다의 줄은 지도(help_map)가 한 번 낸다
    for name, finger in FINGERS.items():
        changes_here = any(a in EDIT_CHANGE_ARGS for a in finger.args)
        q = sub.add_parser(name, description=f"{finger.pass_name} — {finger.word}", epilog=changes_map() if changes_here else None,
                           formatter_class=argparse.RawDescriptionHelpFormatter)
        for key in finger.args:
            flags, kw = ARGS[key]
            q.add_argument(*flags, **kw)
    return p


DEFAULT_APP_NEXT = ("다음: 사람이 「열 때 뜨는 창에서 고르겠다」 하면 open · read 에 --allow-picker 를 붙이되 그 창에서 「항상 이 앱 사용」을 "
                    "누르라고 먼저 알린다 — edit 는 기본 앱을 골라 둔 뒤에만 연다")

REPORTED = (EcmError, default_app.DefaultAppNeeded, ValueError, OSError, subprocess.TimeoutExpired)   # report 가 종료 값으로 옮기는 것
STEP_MARK = "다음:"   # 멈춘 말이 제 다음 걸음을 든다는 낱말 — 바탕의 걸음 줄(``ep_command.NEXT_TOOL`` · ``next_ep_login``)이 이 낱말로 시작한다


def exit_of(exc: BaseException) -> tuple[int, str]:
    """명령이 멈춘 까닭 → (종료 값, 표준 오류에 낼 말) — 뜻은 머리말 「무엇을 내나」. 세션이 없거나 끊긴 갈래의 다음 걸음은 바탕의 한 줄
    (``next_ep_login``)을, 에이전트에 EP 로그인이 없는 갈래는 제 걸음(``AGENT_LOGIN_NEXT``)을, 종료 1 가운데 제 걸음을 안 든 멈춤(``stepped`` 가 아니고 「다음:」 도 없다)에는 도구 고장의 걸음
    (``NEXT_TOOL``)을 붙인다."""
    if isinstance(exc, default_app.DefaultAppNeeded):
        return EXIT_DEFAULT_APP, f"{exc}\n{DEFAULT_APP_NEXT}"
    if isinstance(exc, AgentDown):
        return EXIT_SESSION, f"{exc}. {AGENT_LOGIN_NEXT}"
    if isinstance(exc, (SessionMissing, SessionExpired)):
        return EXIT_SESSION, f"{exc}. {ep_command.next_ep_login()}"
    code = next((code for kinds, code in (((Classified, SecurityUnread), EXIT_CLASSIFIED), ((Stale,), EXIT_STALE), ((ArgsError,), EXIT_ARGS))
                 if isinstance(exc, kinds)), EXIT_FAIL)
    said = str(exc)
    if code == EXIT_FAIL and not getattr(exc, "stepped", False) and STEP_MARK not in said:
        said = f"{said}. {ep_command.NEXT_TOOL}"   # 제 걸음을 안 든 멈춤(파이썬 · 앱 · 에이전트 고장)에만 — 걸음이 둘 서지 않게
    return code, said


def report(exc: BaseException) -> int:
    """명령이 멈춘 까닭(``exit_of``)의 말을 표준 오류에 내고 그 종료 값을 낸다. 부르는 쪽(company_ecm.py)도 같은 표로 낸다."""
    code, said = exit_of(exc)
    print(said, file=sys.stderr)
    return code


def checked_args(argv: list[str] | None) -> argparse.Namespace:
    """명령줄을 풀고 서버 없이 가릴 수 있는 값을 가린 인자를 낸다 — ``--help`` · 틀린 인자는 ``SystemExit``, 틀린 값은 ``REPORTED``
    가운데 하나로 멈춘다. 한 판에 한 번만 돈다 — 부르는 쪽(company_ecm.py)도 이것을 부르고 가린 인자를 ``run`` 에 넘긴다."""
    args = parser().parse_args(argv)
    precheck(args)
    return args


def run(args: argparse.Namespace) -> int:
    """가린 인자로 그 줄의 손을 부르고 멈춘 까닭을 종료 값으로 옮긴다 — 세션이 드는 줄이면 서버 하나를 세운다. ``AgentDown`` 은 안 옮기고
    올린다 — 여기서 종료 3 으로 내면 명령 틀의 바퀴가 웹 세션을 다시 받아 한 번 더 도는데, 에이전트의 로그인은 그것으로 안 선다."""
    finger = FINGERS[args.command]
    try:
        ecm = Ecm(url_from_env(), args.session) if finger.session else None   # 세션 파일을 안 줬으면 Ecm 이 ep-login 의 자리를 읽는다
        return finger.run(args, ecm)
    except AgentDown:
        raise
    except REPORTED as exc:
        return report(exc)


def main(argv: list[str] | None = None) -> int:
    """명령줄 한 판 — 인자를 가리고(``checked_args``) 그 줄의 손을 부른다(``run``)."""
    ep_command.utf8_out()
    try:
        args = checked_args(argv)
    except REPORTED as exc:
        return report(exc)
    try:
        return run(args)
    except AgentDown as exc:
        return report(exc)
    except OrdinaryMissing as exc:
        print(exc, file=sys.stderr)
        return EXIT_SESSION


if __name__ == "__main__":
    sys.exit(main())
