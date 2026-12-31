"""메일 서버에 묻고 받은 답을 푸는 바탕이다 — 한 번 묻고 기다리는 시간, 읽음을 안 바꾸는 것으로 잰 주소만 묻는 울타리, 세션이 끊겼나를 가르는 법, 첨부 개수와 크기의 끝, 직급을 등급으로 바꾸는 표, 보낸 사람 · 받는 사람 · 첨부 이름 · 문서함 쪽지를
푸는 법이 여기 있고, 일마다의 요청은 곁의 `inbox_` 파일이 한다. 주소 · 칸 이름은 회사에서 잰 꼴이라 회사 PC 에서 다시 재기 전에는 안 바꾼다(`references/SOURCES.md`).

무엇을 하나
    읽기 길 — 받은편지함 · 폴더 · 보낸편지함 · 임시보관함 · 휴지통의 목록, 모든편지함의 받는 꼴 · 중요도, 받는 사람 목록, 검색, 본문 ·
    첨부, 사내 주소록 · 조직도, 폴더 나무 · 규칙 목록, 세션 확인. ⚠ **읽기 길은 메일의 읽음 표시를 바꾸지 않는다** — 읽음을 안 바꾸는
    것으로 잰 주소 꼴(``read_only_patterns``)만 묻고, 그 밖은 서버에 닿기 전에 ``ChangeRefused`` 로 막는다.

    메일함을 바꾸거나 받는 분께 닿는 손은 머리말이 「⚠」 로 시작하는 이름 붙은 함수 하나씩이고, 메일함에 가는 바꾸는 요청은 다 한
    자리(``_write``)로 보낸다(첨부 업로드는 저장 앞의 걸음이다). 사람이 그 대상을 보고 고른 뒤에만 부른다 — 이 파일은 그 확인을 대신하지 않는다. 손마다 제 주소 꼴만 보내고, 서버의 답을 믿지 않고
    보기로 다시 봐서 안 섰으면 ``MailboxError`` 다. 규칙의 자동전달 칸은 늘 비워 보내고 자동전달 규칙은 고치지 않는다(지우기는 된다).

    회사 메일함 · 웹메일 화면에서 잰 주소 · 칸 · 꼴은 ``references/SOURCES.md`` 「inbox.py」가(주소록 · 조직도 · 배포그룹 · 직급 등급은
    그것을 쓰는 형제 스킬 company-directory 의 ``references/SOURCES.md`` 가) 든다 — 회사 PC 에서 다시 재기 전에는
    바꾸지 않는다(집의 검사는 그 꼴을 흉내 낸 가짜라 초록인 채 실물에서 깨진다).

부르는 꼴
    로그인은 이 파일이 하지 않는다. 스킬 ep-login 의 받는 손이 남긴 세션 쿠키 파일(Playwright 저장 상태 꼴 ``{"cookies": [...]}``)로
    묻는다 — 쿠키는 보낼 주소의 호스트에 맞는 것만 실린다(다른 사내 앱의 쿠키가 함께 들어 있어도 된다). 메일함 손은
    ``inbox.Mailbox(url, cookies_file)`` 이고, 메일함 주소를 모르면 ``inbox.discover_mailbox("http://<메일 서버>", cookies_file)`` 가 그
    세션에 로그인한 사람의 ``…/<번호>.nsf`` 를 그 메일 파일이 사는 서버로 낸다. 다른 스킬에 내주는 이름은 ``handout.py`` 가 든다.

무엇을 내나
    목록은 ``Entry`` · ``SentEntry`` · ``Found`` 를, 폴더는 ``Folder`` · ``FolderNode`` 를, 모든편지함은 ``Marks`` 를, 받는 사람은
    ``Recipient`` 묶음을, 주소록은 ``DirectoryPerson`` · ``OrgChart`` 를, 규칙은 ``Rule`` 을 낸다. 시각은 메일함이 준 글자 그대로다 —
    시각으로 푸는 일은 부르는 쪽이 한다. ``body`` 는 글자, ``attachment`` 는 bytes, ``ecm_key`` 는 문서함 문서의 열쇠(16 hex)다.

    오류는 다 ``MailboxError`` 의 갈래다 — 세션이 끊겼으면 ``SessionExpired``(스킬 ep-login 으로 다시 로그인한다), 읽기 길이 잰 꼴
    밖의 주소를 지으려 하면 ``ChangeRefused``, 설정 · 인자가 틀리면 ``MailboxConfigError``(세션 파일이 없거나 못 읽거나 비었으면 그
    갈래인 ``SessionMissing``), 조직도가 그 회사 값으로 부서를 하나도 안 주면 ``DirectoryGap``, 서버가 답을 안 주면 ``MailboxError``.
    무엇을 했는지는 ``logging``(로거 이름은 모듈 이름)으로 셈과 방향만 남긴다 — 본문 · 제목 · 이름 · 주소 · 첨부 이름은 안 싣는다.
"""

from __future__ import annotations

import html
import http.client
import json
import logging
import pathlib
import re
import secrets
import sys
import textwrap
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from dataclasses import dataclass

EP_LOGIN_SCRIPTS = pathlib.Path(__file__).resolve().parent.parent.parent / "ep-login" / "scripts"   # 형제 스킬 — 세션 파일을 읽는 자리
if str(EP_LOGIN_SCRIPTS) not in sys.path:
    sys.path.append(str(EP_LOGIN_SCRIPTS))
import ep_session  # noqa: E402 — 형제 스킬의 자리를 넣은 뒤에 싣는다
from ep_command import notes_key  # noqa: E402 — Notes 이름의 견줄 꼴

DEFAULT_TIMEOUT = 30.0  # 메일 서버에 한 번 묻고 기다리는 시한(초)
HTTP_NOT_SERVED = 501             # 서버가 본문을 안 주는 메일의 답 번호 — 「본문 없음」으로 받는다
VIEW_PAGE_MOST = 1000             # 보기 한 번(``?ReadViewEntries``)이 내는 줄의 위 — 서버가 count 를 여기서 자른다. 끝까지 훑는 쪽은 이만큼씩 받는다

# 보기 이름(받은편지함 · 보낸편지함 · 받는 사람 목록 · 모든편지함)
INBOX_VIEW = "XML_Inbox"
SENT_VIEW = "XML_Sent"
RECIPIENT_VIEW_TITLE = "!전체목록추출용"
ALL_VIEW_TITLE = "XML_모든편지함"
DRAFT_VIEW_TITLE = "XML임시편지함"
DRAFTS_FOLDER = "(Drafts)"          # 임시보관함 줄의 folder — 시스템 폴더 이름 그대로
SENT_FOLDER = "(Sent)"              # 보낸편지함 줄의 folder — 같은 꼴
TRASH_FOLDER = "($Trash)"           # 휴지통 줄의 folder — 같은 꼴
# 검색 손이 시스템 편지함을 가리키는 표지(``category`` 의 ``[${…}]`` · 메일함마다 같다) → 줄의 folder
SEARCH_SYSTEM_BOXES = {"${INBOX}": "", "${SENT}": SENT_FOLDER}
# 검색 — 웹메일 검색 창이 부르는 손(목록 JSON). 범위는 그 창의 고름 상자 값이고, 「전체」는 임시보관함을 안 든다
SEARCH_AGENT = "ag_detail_search_mailbox"
SEARCH_SCOPES = ("all", "inbox", "sent", "draft", "star", "unread", "trash")
SEARCH_SLOTS = {"subject": "ssbj", "body": "sbdy", "attachment": "satt"}   # 제목 · 본문 · 첨부 이름 → 검색 손의 칸
SEARCH_FIELDS = tuple(SEARCH_SLOTS)
SEARCH_PAGE_MOST = 100  # 웹메일 검색이 한 쪽에 내는 줄의 끝
SEARCH_TOTAL_MOST = 500 # 웹메일 검색이 세고 내는 메일의 끝 — 흔한 말이면 이보다 옛 메일은 어느 쪽에도 안 온다
# 메일 서버 첫 화면 — 세션에 로그인한 사람의 메일 파일이 사는 서버(호스트)와 그 경로를 든다(그 화면이 받은편지함으로 넘기는
# 스크립트의 값). 메일 파일은 클러스터의 어느 한 서버에만 있어, 물은 서버가 아니라 이 호스트에 경로를 붙여야 열린다
MAILFILE_IN_ROOT = re.compile(r'var\s+mailfile\s*=\s*"([^"]+\.nsf)"', re.IGNORECASE)
MAILSERVER_IN_ROOT = re.compile(r'var\s+mailserver\s*=\s*"([\w.:-]+)"', re.IGNORECASE)
SYSTEM_FOLDER_MARK = "("          # 시스템 폴더의 제목은 이 글자로 시작한다
from mail_facts import FOLDER_SEPARATOR  # noqa: E402 — 폴더 제목의 부모 · 자식 가름(명령으로 부르는 비서도 쓰는 사실)

# 받은편지함 목록 열
COLUMN_SUBJECT, COLUMN_FROM, COLUMN_DATE, COLUMN_DATE_SORT = "xsubject", "xname", "xdate", "$91"
COLUMN_SIZE, COLUMN_IMPORTANCE, COLUMN_ROLE = "xsize", "xImportance", "xrtype"
COLUMN_ATTACHMENTS, COLUMN_READ, COLUMN_RELATED = "attachment", "read", "xrelatedid"
# 보낸편지함 목록 열 — 이 보기의 xname 은 수신인이다. xstatus 는 화면의 「수신상태」 열(「<한국어>-ENG-<영어>」 — 읽음 · 일부안읽음 ·
# 읽지않음 · 확인불가 · 전체회수완료 · 그룹회수완료 따위)이다
SENT_COLUMN_TO, SENT_COLUMN_STATUS = "xname", "xstatus"
# 보낸 메일 한 통의 받는 사람 칸 — 웹메일 편집 화면이 저장할 때 받는 사람 · 참조(한 칸)와 숨은참조를 「열쇠 ITEM JSON」 을 SEP 로 이어 쓴다
SENT_PEOPLE_FIELDS = ("ToCcUserInfoJson", "BccUserInfoJson")
PEOPLE_ITEM, PEOPLE_SEP = "-=-ITEM-=-", "-=-SEP-=-"
# 그 칸의 받는 사람 갈래(type) · 칸(field) — 숨은참조 칸의 항목은 field 가 비어 온다
PERSON_TYPE, DEPT_TYPE, GROUP_TYPE, EMAIL_TYPE = "user", "dept", "group", "email"
PEOPLE_FIELD_OF = {"send_to": "to", "copy_to": "cc", "bcopy_to": "bcc"}
VIEW_COLUMN_TO = "$102"            # 받는 사람 목록 보기의 수신인 열

UNREAD_MARK = "ico-nomail"
# 폴더 보기 읽음 열의 HTML 조각 — class 둘뿐이다(안 읽음 · 읽음)
FOLDER_UNREAD_CLASS = "mail_21"
FOLDER_READ_CLASS = re.compile(r"class='(mail_2[12])'")
ATTACHMENT_SEPARATOR = "{}"
SPLIT_MARK, ENG_MARK = "-=spl=-", "-ENG-"
# ECM 을 가리키는 큰 첨부 — <원래 이름>(<확장자>_<크기>KB).html
# 목록의 한 칸에 든 줄바꿈 글자 — 목록은 메일 한 통이 한 줄이라, 이 글자가 제목 · 이름에 남으면 줄로 읽는 쪽이 한 통을 두 줄로 가른다
LINE_BREAKS = re.compile("[\n\r\x0b\x0c\x1c-\x1e\x85\u2028\u2029]+")
ECM_ATTACHMENT = re.compile(r"^(?P<name>.+)\((?P<ext>[0-9A-Za-z]+)_(?P<kb>\d+)KB\)\.html$", re.IGNORECASE)
# 그 쪽지 맨 앞의 기계가 읽는 머리와, 그 안의 문서 열쇠 — 열쇠는 ``doc`` 뒤의 16 hex 다
ECM_HEAD = re.compile(r"<!--@!ECM!@(?P<head>.*?)-->", re.DOTALL)
ECM_OBJECT = re.compile(r"<objectId>\s*doc(?P<key>[0-9A-Fa-f]{16})\s*</objectId>")
# 쪽지 본문 링크(화면이 누르면 여는 주소)의 OBJECTID — 문서 열쇠 16 hex 글자를 ASCII 16진으로 적은 32 글자다
ECM_LINK = re.compile(r"swp_interface\.jsp\?ACTID=viewlink&(?:amp;)?OBJECTID=(?P<hex>[0-9A-Fa-f]{32})&")

# 본문 — HTML 은 꼴과 상관없는 한 길, 평문은 조각 하나
BODY_KINDS = ("html", "text")
BODY_TEXT_PART = "M1.1"

# 주소록의 예 · 아니오 칸(퇴직 · 장 여부)이 참인 값
DIRECTORY_YES = ("Y", "1", "TRUE")
# 직급 코드(``grade_code``) → 인사 등급. P 는 직원 · 임원, E 는 현장 직군 — 같은 글자 안에서만 위아래가 선다. 표에 없는 직급은
# 등급이 없는 것이 맞다 — 짝을 맞춘 근거와 빠진 직급은 형제 스킬 company-directory 의 SOURCES.md 「직급 등급」. 한 회사의 표라
# (``GRADE_COMPANY_CODE``) 다른 회사의 같은 코드에는 안 댄다
GRADE_COMPANY_CODE = "02"
GRADE_LEVELS = {
    "24": "P1", "23": "P2", "22": "P3", "21": "P4", "26": "P5", "27": "P6", "28": "P7", "29": "P8", "30": "P9", "31": "P10",
    "43": "E1", "42": "E2", "36": "E3", "35": "E4", "34": "E5", "33": "E6", "32": "E7",
}
# 직급 코드가 위 표에 없을 때 직급 이름으로 주는 등급. 고문은 임원급인데 임원 사이의 차례를 몰라 임원의 낮은 쪽을 준다 —
# 「임원 이상」 거르기에 들되 다른 임원 위에 서지 않는다
GRADE_NAME_LEVELS = {"고문": "P8"}
LEVEL_FORM = re.compile(r"^([A-Z])(\d+)$")
DIRECTORY_PATH = "/common/profile.nsf/ag_org_search_json?OpenAgent"
# 조직도 — 웹메일 받는 사람 고름 창이 부르는 손(orgtree.js · org_mail.js). 나무는 부서 코드 → 자식 부서, 구성원은 부서 코드 →
# 그 부서에 바로 든 사람, 배포그룹은 그룹 열쇠 → 구성원이다
ORG_DEPT_PATH = "/common/profile.nsf/ag_tree_dept_json?OpenAgent"
ORG_USER_PATH = "/common/profile.nsf/ag_tree_user_json?OpenAgent"
DISTRIBUTE_PATH = "/common/lib_f.nsf/agGetDistribute?openagent"
ORG_TREE_TYPE = "org"            # 고름 창의 「나의 회사」 — 조직도 · 주소록 손의 type 기본값. 다른 고름(그룹사 · 협력사 · 기타공급사)은 부르는 쪽이 준다
# 조직도 구성원 답의 사람 줄 type — 나의 회사 · 그룹사는 사람(user), 협력사 · 기타공급사는 주소(email) 줄로 온다(칸은 같고 name 이 하나 더)
ORG_PERSON_ROWS = (PERSON_TYPE, EMAIL_TYPE)
# 주소록 찾기 답에서 사람이 드는 칸 — 나의 회사 · 그룹사는 user, 협력사 · 기타공급사는 addr(열 칸 — 직급 · 직책이 없다)
DIRECTORY_PEOPLE_SLOTS = ("user", "addr")
GROUP_KINDS = ("jobtitle", "grade", "location")   # 배포그룹 탭의 고름 상자 값 — 직책 · 직급 · 지역(이 회사 코드의 꼴)
ORG_WORKERS = 8                  # 나무 · 구성원 · 보기를 함께 묻는 수 — 하나씩 물으면 전사 조직도가 부서 수만큼 기다린다
DUTY_SEPARATOR = "||"            # 업무 칸은 「업무||근무 꼴||휴무」 — 앞 조각이 업무다
# 받는 사람 목록이 사람을 드는 꼴 — Notes 이름(``CN=…/OU=…`` 또는 약식 ``이름/OU/O``) · ID(``<영문ID>(<약칭>)``)
NOTES_MARK = "CN="
ID_FORM = re.compile(r"^\s*([^\s()/@]+)\s*\(([^()]+)\)\s*$")

# ⚠ 읽음 표시를 바꾸는 명령 — 읽기 길은 이 주소를 짓지 않고, 지으려 하면 서버에 닿기 전에 막는다
MARKS_AS_READ = re.compile(r"[?&](opendocument|editdocument)\b", re.IGNORECASE)
# 메일함을 바꾸거나 받는 분께 닿는 주소 전부 — 「⚠」 손들이 짓는 주소 꼴마다 하나다(첨부 업로드도)
CHANGES_MAILBOX = re.compile(r"[?&](opendocument|editdocument)\b|/ag_read_cancel\b|/agt_mail_folder_save\b|/folder2\b"
                             r"|/trashdoc\b|/delete_view\b|/mailrule\b|/memo\b|/xam_upload\b"
                             r"|/mailreturn\b|/fmlistaction\b|/resendform\b", re.IGNORECASE)
# 첨부 주소 끝의 파일 이름 — 메일이 쓴 글자라 위 주소 꼴과 견주지 않는다(``Memo.docx`` 가 쓰기 화면의 주소로 읽힌다). 빗금이 든 끝은 이름이 아니다
FILE_NAME_TAIL = re.compile(r"(?<=/\$FILE/)[^/?#]+$", re.IGNORECASE)

# 폴더 나무 — 웹메일 화면이 폴더 고름 상자를 채우는 보기(JSON). 열은 경로 · 폴더 열쇠 · 부모 열쇠
FOLDER_TREE_VIEW = "fdd_folder_fullpath"
TREE_COLUMN_PATH, TREE_COLUMN_NODE, TREE_COLUMN_PARENT = "$6", "NodeUnid", "ParentID"
FOLDER_NODE = re.compile(r"^newNode\d{1,9}$")   # 폴더 열쇠 — 만드는 쪽이 짓고 서버가 그대로 쓴다
TOP_PARENT = "nofolder"                          # 맨 위 폴더를 만들 때의 부모 값 — 나무의 부모 열은 ``nodeATag<n>`` 이다
INBOX_NODE = "inbox"                             # 옮기기의 받는 자리 — 받은편지함
FOLDER_NAME_BANNED = re.compile(r"[\\\"'|_<>]")  # 화면이 막는 글자(mail_posco.js folder_add)
SYSTEM_FOLDER_NAMES = ("inbox", "sent", "draft", "drafts", "trash", "junk")   # 화면이 막는 이름 — 앞뒤 꾸밈(``$`` · ``imap`` · 괄호)까지
FOLDER_SAVE_AGENT = "agt_mail_folder_save"
MOVE_FORM = "folder2"
TRASH_AGENT = "TrashDoc"
TRASH_SEND_AGENT = "delete_view"                 # 웹메일 목록의 [삭제] — type 을 비우면 휴지통으로(type=remove 는 영구삭제라 안 짓는다)
TRASH_VIEW = "XML_Trash"                         # 휴지통 보기 — 보내기 뒤 다시 보는 자리

# 보낸 메일의 수신상태 창 — 받는 사람마다의 줄은 보기(RestrictToCategory=<보낸 메일 unid>)다. 회수 · 재발송은 받는 쪽 메일함에 닿는다 —
# 웹메일 화면 스크립트 fmmail_new.js 의 doc_sushin_mailReturn · doc_resendForm 과 같은 꼴만 보낸다
RECEIPT_VIEW = "ReturnCheck_DocID_SC"
RECEIPT_UNREAD, RECEIPT_READ = "unread", "read"   # $96 — 기계가 읽는 상태(그 밖에 return · 빈 글자 따위)
RECEIPT_PAGE = 1000  # 수신상태를 한 번에 받는 줄 수
RECALL_AGENT = "mailreturn"        # 전체 회수 — GET ?openagent&type=all
LIST_ACTION_FORM = "fmListAction"  # 선택 회수 — POST Action=mailreturn · UNIDs=<받는 사람 줄 docid;…>
RESEND_FORM = "resendForm"         # 재발송 — POST action=all|select · sendtolist=<Notes 이름;…>
RESEND_DONE = "mail_resend_complete"   # 재발송이 된 답의 낱말 — 그 밖의 답은 나갔는지 모르는 것이다
READ_RECALL_AGENT = "agGetAddCode_readreturn"   # 읽은 메일도 회수하나(회사 설정 Y · N) — 화면이 회수 칸을 켜는 자

# 메일 규칙(받은 · 보낸 메일을 서버가 스스로 옮기는 기준) — 목록 보기 · 규칙 문서 · 저장 폼(fmmailrule.js)
RULE_VIEW = "XML_Rule"
RULE_FORM = "Mailrule"
RULE_BOXES = ("inbox", "sent")                         # 받은 메일 · 보낸 메일
RULE_ACTIONS = ("move_folder", "move_trash", "delete")  # 폴더로 이동 · 휴지통으로 · 영구삭제
RULE_FIELDS = ("from", "to", "cc", "subject", "attach")  # 보낸 사람 · 받는 사람 · 참조 · 제목 · 첨부 이름 — 폼 칸은 rule_<이것>
# 임시저장(웹메일 쓰기 화면의 [임시저장] 단추가 보내는 것 — fmmail_new.js saveDoc · xam_handler.js uploadFile)
MEMO_FORM = "Memo"                                  # 쓰기 화면 폼 — ``/<db>/Memo?openform`` 이 빈 폼, 같은 폼의 POST 가 저장
FORM_HEAD = {"__Click": "0", "%%PostCharset": "UTF-8"}   # Domino 폼 요청의 머리 칸 — 바꾸는 폼(임시저장 · 회수 · 재발송 · 규칙)이 다 앞에 싣는다
SAVE_AGENT_DRAFT = "wSave"                          # 저장 칸 SaveAgent 의 값 — 임시저장. ⚠ ``wSend`` 면 그 자리에서 발송된다
UPLOAD_DB = "upload/fileupload{digit}.nsf"          # 첨부 업로드 DB — 쓰는 사람 사번 끝자리로 나뉜다
UPLOAD_AGENT = "xam_upload?open"
DRAFT_ATTACH_MOST = 20                              # 쓰기 화면의 첨부 개수 상한(attach_limit_count)
DRAFT_ATTACH_BIG = 20 * 1024 * 1024                 # 첨부 하나의 크기 끝(바이트) — 임시저장은 대용량을 안 든다
DRAFT_UPLOAD_TIMEOUT = 180.0                        # 첨부 하나를 올리는 시한 — 대용량 상한(DRAFT_ATTACH_BIG) 안쪽 파일을 넉넉히 덮는다
# 메일속성 — 쓰기 화면의 체크 칸이 저장에 싣는 칸과 켠 값(saveDoc). 끈 값은 빈 글자, 긴급만 끈 값이 「2」다
DRAFT_URGENT = ("Importance", "1", "2")             # 긴급메일 — (칸, 켠 값, 끈 값)
DRAFT_NO_FORWARD = "Forward_Deny"                   # 전달불가 — 켜면 「1」
DRAFT_ONE_BY_ONE = "IndividualSend"                 # 한명씩 발송 — 켜면 「1」
DRAFT_SEND_AT = ("ReservationOpt", "SDay", "SHour", "SMin")   # 예약발송 — 켬 「1」 · 날짜(YYYY-MM-DD) · 시(두 자리) · 분(두 자리)
SEND_AT_STEP_IN_PAGE = re.compile(r'var\s+Reservation_Interval\s*=\s*"(\d+)"')   # 예약발송 분의 눈금 — 쓰기 화면의 분 고름 상자가 이 값으로 선다
# 서명 — 쓰기 화면의 설정 JSON 칸(fmmail_new.js getSignature)
SIGNATURE_ON = re.compile(r'"signatueYN"\s*:\s*"(\w*)"')              # 서명 쓰기 — 칸 이름 철자는 웹메일 그대로
SIGNATURE_ADD_LINE = re.compile(r'"signatue_add1line"\s*:\s*"(\w*)"')  # 서명 앞 빈 줄
_HEX32 = r"[0-9A-Fa-f]{32}"   # 메일 · 폴더 · 규칙 · 서명 문서의 열쇠(unid) 꼴 — 이 한 자리에서 짓는다
SIGNATURE_UNID = re.compile(rf'"signatureUnid"\s*:\s*"({_HEX32})"')
BLANK_LINE = "<p>&nbsp;</p>"                                          # 웹메일 편집기의 빈 줄
_UNID = re.compile(_HEX32)
SAVED_UNID = re.compile(rf'"unid"\s*:\s*"({_HEX32})"')   # 저장 폼 · 저장 답 JSON 의 문서 열쇠 칸
LOGIN_INSTEAD = "{what} 대신 로그인 페이지가 왔다 — 다시 로그인한다"   # 읽는 손이 받은 글이 끊긴 세션의 로그인 화면이다
LOGIN_ON_CHANGE = "{what}에 로그인 페이지가 왔다 — {undone}"           # 바꾸는 손의 답이 로그인 화면이다 — 바뀌지 않은 것을 댄다
REDIRECTED = "세션이 끊겼다(→ {location}) — 다시 로그인한다"           # 세션 손이 로그인 주소로 넘겨진 판
CHANGE_UNDONE = "반영되지 않았다"                                       # 메일함 · 규칙을 바꾸는 요청이 로그인 화면을 받은 판

log = logging.getLogger(__name__)


class MailboxError(Exception):
    """메일함을 못 읽었다. 메시지가 사유다."""


class MailboxConfigError(MailboxError):
    """설정이 틀렸다 — 주소 · 쿠키 파일 · 인자. 묻기 전에 잡힌다."""


class SessionMissing(MailboxConfigError):
    """세션(쿠키) 파일이 없거나 · 못 읽거나 · 쿠키가 하나도 없다 — 주소 · 인자를 고칠 일이 아니라 사내 세션을 다시 받을
    일이다(스킬 ep-login)."""


class SessionExpired(MailboxError):
    """세션이 끊겼다 — 다시 로그인해 쿠키 파일을 새로 남긴다(스킬 ep-login)."""


class DraftUnsure(MailboxError):
    """임시저장을 보냈는데 섰는지 못 가렸다 — 다시 저장하면 임시메일이 하나 더 설 수 있다. 임시보관함을 먼저 본다."""


class DirectoryGap(MailboxError):
    """조직도가 물은 것을 못 줬다 — 회사 값으로 부서가 하나도 안 왔다. 빈 조직이 아니라 묻는 꼴이 틀린 쪽이다(조직도는 회사
    부서를 다 든다)."""


class ChangeRefused(MailboxError):
    """읽기 길이 메일함을 바꿀 주소(또는 읽기 전용으로 잰 꼴 밖의 주소)를 지었다 — 서버에 닿기 전에 막았다."""


class _Missing(MailboxError):
    """그 주소에 아무것도 없다(HTTP 404) — 본문 · 조각이 없는 메일."""


class _NotServed(MailboxError):
    """서버가 그 주소를 안 준다(HTTP 501) — 본문 주소에 501 을 내는 메일이 있다."""


@dataclass(frozen=True)
class Sender:
    """보낸 사람 열 하나를 푼 것. 밖의 메일은 주소만 차고 이름 · 영문 이름이 빈다."""
    name: str
    addr: str
    name_eng: str = ""


@dataclass(frozen=True)
class Recipient:
    """받는 사람 목록의 한 사람. 주소 없이 오는 사람은 ``notes`` 가 열쇠다 — Notes 이름(``CN=…/O=…``)이나 ``<ID>(<약칭>)``.

    ``kind`` 는 받는 사람 갈래(``PERSON_TYPE`` · ``DEPT_TYPE`` · ``GROUP_TYPE`` · ``EMAIL_TYPE`` · 모르면 빈 글자), ``field`` 는
    든 칸(``to`` · ``cc`` · ``bcc`` · 모르면 빈 글자)이다 — 보낸 메일 한 통의 받는 사람 칸(``Mailbox.sent_people``)만 채운다."""
    name: str
    addr: str
    notes: str = ""
    kind: str = ""
    field: str = ""


@dataclass(frozen=True)
class Receipt:
    """보낸 메일 한 통의 받는 사람 한 줄(수신상태 창). ``key`` 는 받는 쪽 메일의 열쇠(선택 회수가 쓴다), ``notes`` 는 받는 분의 Notes
    이름(선택 재발송이 쓴다 · 사외 분은 빈다), ``state`` 는 기계가 읽는 상태(``unread`` · ``read`` · ``return`` · 빈 글자 따위), ``status`` 는
    화면의 한국어 낱말, ``read_at`` 은 읽은 때(안 읽었으면 빈다)다."""
    key: str
    name: str
    dept: str
    status: str
    state: str
    read_at: str
    notes: str


@dataclass(frozen=True)
class AttachmentName:
    """목록의 첨부 이름 하나. ECM 첨부면 ``ecm`` 이 참이고 원래 이름 · 확장자 · 크기를 이름에서 뽑는다 — 문서는 문서함에 있고
    ``Mailbox.ecm_key`` 가 그 열쇠를 꺼낸다.

    ``listed`` 는 목록이 준 글자 그대로다 — ``Mailbox.attachment`` 에는 이 값이나 이것 자체를 넘긴다.
    """
    listed: str
    name: str
    ext: str = ""
    size_kb: int | None = None
    ecm: bool = False


@dataclass(frozen=True)
class Entry:
    """받은편지함 · 폴더 목록의 한 줄. ``unid`` 가 그 메일의 열쇠다. ``folder`` 는 받은편지함이면 빈 글자, 폴더 보기면 그 경로
    (``부모\\자식``)다. 폴더 줄은 그 보기에 열이 없어 받는 꼴 · 중요도 · 관련 문서 · 보낸 분 주소가 비고 ``read_mark`` 가 회신함 ·
    전달함을 못 가린다 — ``Mailbox.list_all`` 로 채운다.
    """
    unid: str
    subject: str
    sender: Sender
    date: str              # xdate — YYYY-MM-DD HH:MM:SS (서울)
    date_sort: str         # $91 — YYYYMMDDTHHMMSS,cc+09
    size: str
    importance: str
    role: str              # xrtype — T · C · G · 빈 글자
    attachments: tuple[AttachmentName, ...]
    unread: bool
    read_mark: str
    related: str = ""
    folder: str = ""


@dataclass(frozen=True)
class Folder:
    """쓰는 사람이 지은 폴더 하나. ``path`` 는 보기 목록의 제목 그대로(``부모\\자식``) — 보기는 ``unid`` 로만 열린다."""
    unid: str
    path: str


@dataclass(frozen=True)
class FolderNode:
    """폴더 나무의 한 마디 — 바꾸는 손(만들기 · 옮기기 · 지우기)이 쓰는 열쇠. ``node`` 는 ``newNode<숫자>`` 꼴이고, ``path`` 는
    ``Folder.path`` 와 같은 ``부모\\자식`` 경로라 그 폴더의 보기(``Folder``)는 경로로 잇는다. ``parent`` 는 부모의 ``node`` —
    맨 위 폴더는 ``nodeATag<n>`` 이다."""
    node: str
    path: str
    parent: str


@dataclass(frozen=True)
class Rule:
    """메일 규칙 하나 — 서버가 들어오는(보내는) 메일에 스스로 적용한다. ``conditions`` 는 ``RULE_FIELDS`` 의 칸 → 글자
    (빈 칸은 안 든다), ``exact_from`` · ``exact_to`` 는 보낸 · 받는 사람 칸이 「일치」인가(거짓이면 「포함」)다. ``folder`` 는
    옮길 폴더의 경로(``move_folder`` 만), ``forwards`` 는 남에게 자동전달하는 규칙인가다."""
    unid: str
    box: str
    action: str
    folder: str
    conditions: dict
    exact_from: bool = False
    exact_to: bool = False
    forwards: bool = False


@dataclass(frozen=True)
class Marks:
    """모든편지함 한 줄에서 폴더 보기가 못 드는 칸 — 받는 꼴 · 중요도 · 보낸 분 · 읽음 열 글자 그대로. 시각은 창에서 끊는 데만 쓴다.
    폴더는 안 든다 — 이 보기의 폴더 열(``xfoldername``)은 폴더의 진본이 아니다.
    """
    unid: str
    date: str
    date_sort: str
    role: str
    importance: str
    sender: Sender
    read_mark: str


@dataclass(frozen=True)
class SentEntry:
    """보낸편지함 목록의 한 줄. 받는 사람은 그 목록의 수신인 열을 푼 것이다. ``status`` 는 수신상태 열의 한국어 낱말(화면 그대로 ·
    회수한 메일은 「…회수완료」) — 열이 비면 빈 글자다."""
    unid: str
    subject: str
    recipients: tuple[Recipient, ...]
    date: str
    status: str = ""


@dataclass(frozen=True)
class Found:
    """검색이 낸 한 줄. ``folder`` 는 검색 손이 준 폴더 이름(``[...]`` 를 벗긴 것 · 받은편지함 · 임시보관함 · 휴지통은 빈 글자 ·
    보낸편지함은 ``SENT_FOLDER``), ``draft`` 는 임시 저장된 메일이다. 시각은 검색 손이 준 글자 그대로(UTC)다. ``sender_eng`` 는
    보낸 사람 칸의 ``-ENG-`` 뒤(영문 이름) — 없으면 빈 글자다."""
    unid: str
    subject: str
    sender: str
    date: str
    folder: str
    attached: bool
    unread: bool
    draft: bool
    sender_eng: str = ""


@dataclass(frozen=True)
class DraftPerson:
    """임시메일의 받는 사람 하나 — ``notes`` 는 Notes 이름(SendTo 칸), ``email`` · ``name`` 은 InetSendTo 칸. ``notes`` 를 비우면
    웹메일 화면이 다시 열 때 사람으로 안 선다. ``dept`` 면 조직 하나다 — ``notes`` 는 부서 코드, ``email`` · ``name`` 은 부서 주소 · 이름.
    ``group`` 이면 배포그룹 하나다 — ``notes`` 는 그룹 열쇠, ``name`` 은 그룹 이름, ``email`` 은 빈 글자(보내는 순간의 구성원에게 간다).
    """
    notes: str
    email: str
    name: str
    dept: bool = False
    group: bool = False


@dataclass(frozen=True)
class DraftOptions:
    """임시메일의 메일속성 — 쓰기 화면의 체크 칸. ``send_at`` 은 예약발송 시각(``YYYY-MM-DD HH:MM`` · 분은 쓰기 화면의 눈금
    ``SEND_AT_STEP_IN_PAGE`` — ``save_draft`` 가 그 화면에서 읽어 가린다) · 빈 글자면 예약하지 않는다. 화면 손에 넘기는 ops 의 ``options`` 도 이 칸 이름 그대로다."""
    urgent: bool = False
    no_forward: bool = False
    one_by_one: bool = False
    send_at: str = ""

    def form(self) -> dict:
        """저장 폼에 실을 칸 — 쓰기 화면의 saveDoc 이 싣는 값 그대로다."""
        field, on, off = DRAFT_URGENT
        opt, day, hour, minute = DRAFT_SEND_AT
        out = {field: on if self.urgent else off, DRAFT_NO_FORWARD: "1" if self.no_forward else "",
               DRAFT_ONE_BY_ONE: "1" if self.one_by_one else "", opt: "", day: "", hour: "", minute: ""}
        if self.send_at:
            d, _, hm = self.send_at.partition(" ")
            h, _, m = hm.partition(":")
            out |= {opt: "1", day: d, hour: h, minute: m}
        return out


NO_ATTACH_FORM = {"NoAttach": "T", "am_attachment": "", "$attachpath": "", "$attachkey": ""}   # 첨부 없는 임시저장 폼의 첨부 칸


def refuse_draft(to: list, files: list) -> None:
    """임시저장 앞의 거름 — 받는 사람이 없거나 첨부가 웹메일이 드는 수를 넘거나 대용량이면 ``MailboxConfigError``(아무것도 안 물었다)."""
    if not to:
        raise MailboxConfigError("받는 사람이 없다")
    if len(files) > DRAFT_ATTACH_MOST:
        raise MailboxConfigError(f"첨부가 {len(files)} 개다 — 웹메일은 {DRAFT_ATTACH_MOST} 개까지 든다")
    big = [f.name for f in files if len(f.data) > DRAFT_ATTACH_BIG]
    if big:
        raise MailboxConfigError(f"대용량 첨부는 임시저장이 안 든다(하나에 {DRAFT_ATTACH_BIG >> 20}MB 까지 — 넘으면 웹메일이 지운다): {', '.join(big)} — 웹메일에서 붙인다")


def refuse_off_step(page: str, send_at: str) -> None:
    """예약발송 시각의 분이 쓰기 화면(``page``)의 분 눈금에 맞나 — 예약이 없으면 안 본다. 화면에 눈금이 없으면 ``MailboxError``,
    눈금 밖이면 ``MailboxConfigError``."""
    if not send_at:
        return
    step = SEND_AT_STEP_IN_PAGE.search(page)
    if not step:
        raise MailboxError("쓰기 화면에 예약발송 분 눈금(Reservation_Interval)이 없다 — 웹메일 화면이 바뀌었다. 예약 없이 저장하거나 화면에서 넣는다")
    if int(send_at[-2:]) % int(step.group(1)):
        raise MailboxConfigError(f"예약발송의 분은 {step.group(1)} 분 눈금이다(웹메일 화면의 고름 상자) — {send_at} 를 눈금에 맞춰 다시 준다")


def draft_form(subject: str, html_body: str, files: list, options) -> dict:
    """임시저장 폼의 글 · 저장 칸 — 제목 · 본문(MIME) · 메일속성 · 첨부 이름과 크기. 저장 칸 SaveAgent 는 늘 ``SAVE_AGENT_DRAFT`` 다."""
    return {**FORM_HEAD, "SAResponse": "json", "SaveAgent": SAVE_AGENT_DRAFT,
            "SendOptions": "2", "docMode": "", "nh_Type": "", "ECMCheck": "", **options.form(),
            "Subject": subject, "Body": "", "MIMEBody": _mime_html(html_body),
            "TransBigFile": "0", "BigFileOnlyECM": "0", "FileKey": "", "BigFileNameList": "",
            "AllAttachFileNameList": "\n".join(f.name for f in files),
            "AllAttachFileSize": ",".join(str(len(f.data)) for f in files)}


def people_form(to: list, cc: list, bcc: list) -> dict:
    """임시저장 폼의 받는 사람 칸 — 칸마다 Notes 이름 · 인터넷 주소 꼴, 그리고 받는 사람 칸 글(``people_info``) 두 칸."""
    form = {}
    for field, inet, people in (("SendTo", "InetSendTo", to), ("CopyTo", "InetCopyTo", cc),
                                ("BlindCopyTo", "InetBlindCopyTo", bcc)):
        form[field] = "; ".join(p.notes for p in people)
        form[inet] = "; ".join(p.name if p.group else f'"{p.name}" <{p.email}>' if p.name else p.email for p in people)
    form[SENT_PEOPLE_FIELDS[0]] = people_info({"to": to, "cc": cc})
    form[SENT_PEOPLE_FIELDS[1]] = people_info({"bcc": bcc})
    return form


def people_info(fields: dict) -> str:
    """받는 사람 칸(``SENT_PEOPLE_FIELDS``) 하나의 글 — ``fields`` 는 칸(to · cc · bcc) → 받는 사람들. 배포그룹만 싣는다. 사람 · 조직은
    화면이 Notes 이름 · 부서 코드로 다시 세우지만, 배포그룹은 이 글이 없으면 열쇠만 남은 「기타」로 선다. 웹메일 화면이 짓는 꼴(열쇠
    ITEM {type, key, group_name, field})과 같다 — ``field`` 가 있어야 다시 읽을 때(``parse_sent_people``) 받는 사람 · 참조가 갈린다."""
    screen = {v: k for k, v in PEOPLE_FIELD_OF.items()}
    return PEOPLE_SEP.join(p.notes + PEOPLE_ITEM + json.dumps({"type": GROUP_TYPE, "key": p.notes, "group_name": p.name,
                                                               "field": screen[f]}, ensure_ascii=False)
                           for f, people in fields.items() for p in people if p.group)


@dataclass(frozen=True)
class DraftFile:
    """임시메일에 붙일 파일 하나 — 이름과 바이트."""
    name: str
    data: bytes


@dataclass(frozen=True)
class DirectoryPerson:
    """사내 주소록의 한 사람. ``notes`` 는 Notes 이름(``key``) — 받는 사람 목록에서 그 사람을 알아보는 열쇠다.

    ``dept_code`` · ``grade_code`` · ``job_title_code`` · ``company_code`` 는 주소록이 준 글자 그대로, ``is_boss`` 는 주소록의 장 여부다.
    주소록 찾기 답의 ``dept_code`` 는 괄호 없는 꼴이고 조직도 나무의 부서 코드는 ``<dept_code>(<company_code>)`` 꼴이다.
    ``grade`` 는 직급(차장 · 상무보 …), ``job_title`` 은 직책(일반 · 리더 · 그룹장 …)이다.
    """
    email: str
    name: str
    name_eng: str
    notes: str
    user_id: str
    empno: str
    dept: str
    grade: str
    job_title: str
    company: str
    retired: bool
    dept_code: str = ""
    grade_code: str = ""
    is_boss: bool = False
    job_title_code: str = ""
    location: str = ""
    duty: str = ""
    company_code: str = ""

    @property
    def level(self) -> str:
        """인사 등급(``P5`` · ``E3`` …) — 직급 코드의 표가 먼저이고, 코드가 표에 없으면 직급 이름의 표를 본다. 둘 다 없거나 표의
        회사가 아닌 사람이면 빈 글자."""
        if self.company_code not in ("", GRADE_COMPANY_CODE):
            return ""
        return GRADE_LEVELS.get(self.grade_code) or GRADE_NAME_LEVELS.get(self.grade.strip(), "")


def level_at_least(level: str, floor: str) -> bool:
    """``level`` 이 ``floor`` 와 같은 갈래(P · E)이고 그 이상인가. 등급이 없으면 거짓이다."""
    a, b = LEVEL_FORM.match(level or ""), LEVEL_FORM.match(floor.strip().upper())
    if not b:
        raise MailboxConfigError(f"등급은 P5 · E3 꼴이다: {floor!r}")
    return bool(a) and a.group(1) == b.group(1) and int(a.group(2)) >= int(b.group(2))


@dataclass(frozen=True)
class Dept:
    """조직도의 한 부서. ``code`` 는 ``<코드>(<회사 약칭>)`` 꼴의 열쇠, ``parent`` 는 위 부서의 코드(맨 위 부서는 회사 값)다.
    ``email`` 은 그 부서 자체로 가는 주소다."""
    code: str
    name: str
    depth: int
    parent: str
    has_child: bool
    email: str


# ── 세션 ─────────────────────────────────────────────────────────────────

def discover_mailbox(server: str, cookies_file, *, timeout: float = DEFAULT_TIMEOUT) -> str:
    """그 세션에 로그인한 사람의 메일함 주소(``<서버>/<경로>.nsf``)를 메일 서버 첫 화면에서 받는다 — 사람에게 묻지 않는다.

    서버는 첫 화면이 댄 호스트(``var mailserver``)다 — 메일 파일이 물은 서버가 아닌 다른 클러스터 서버에 있으면 그쪽이다. 첫 화면이
    호스트를 안 대면 물은 서버다.

    첫 화면에 메일 파일 경로가 없으면(끊긴 세션의 SSO 화면) ``SessionExpired``, 서버에 못 닿으면 ``MailboxError``. 읽음 표시를 안 바꾼다.
    """
    root = server.strip().rstrip("/")
    if not re.match(r"^https?://[^/]+$", root, re.IGNORECASE):
        raise MailboxConfigError(f"메일 서버 주소(http://<호스트>)가 아니다: {server!r}")
    raw, kind = open_url(ep_session.opener(ep_session.load_jar(cookies_file, missing=SessionMissing)), root + "/", timeout)
    text = ep_session.body_text(raw, kind)
    found = MAILFILE_IN_ROOT.search(text)
    if not found:
        raise SessionExpired("메일 서버 첫 화면에 메일 파일 경로가 없다 — 세션이 끊겼다(다시 로그인한다)")
    host = MAILSERVER_IN_ROOT.search(text)
    home = f"{root.split('//', 1)[0]}//{host.group(1)}" if host else root
    return f"{home}/{found.group(1).lstrip('/')}"


def open_url(opener, url: str | urllib.request.Request, timeout: float) -> tuple[bytes, str]:
    """세션 쿠키를 실은 ``opener`` 로 주소 · 요청 하나를 열어 (본문, content-type) 을 낸다 — 넘김 · 401 · 403 은 ``SessionExpired``,
    404 는 ``_Missing``, 501 은 ``_NotServed``, 그 밖은 ``MailboxError``. 메일함 손의 묻기와 첫 화면 묻기(``discover_mailbox``)가 함께 쓴다."""
    request, url = url, url.full_url if isinstance(url, urllib.request.Request) else url
    try:
        with opener.open(request, timeout=timeout) as response:
            return response.read(), response.headers.get("Content-Type", "")
    except ep_session.Redirected as exc:
        raise SessionExpired(REDIRECTED.format(location=exc.location)) from exc
    except urllib.error.HTTPError as exc:
        if exc.code in (401, 403):
            raise SessionExpired(f"메일 서버가 거절했다(HTTP {exc.code}) — 다시 로그인한다") from exc
        if exc.code == 404:
            raise _Missing(f"메일 서버가 HTTP {exc.code} 를 냈다: {url}") from exc
        if exc.code == HTTP_NOT_SERVED:
            raise _NotServed(f"메일 서버가 HTTP {exc.code} 를 냈다: {url}") from exc
        raise MailboxError(f"메일 서버가 HTTP {exc.code} 를 냈다: {url}") from exc
    except (urllib.error.URLError, TimeoutError, OSError) as exc:
        raise MailboxError(f"메일 서버에 못 닿았다: {exc}") from exc
    except http.client.HTTPException as exc:
        raise MailboxError(f"메일 서버의 답이 도중에 끊겼다: {type(exc).__name__}") from exc


class MailSession:
    """메일함 하나의 바탕 — 세션 · 시한, 읽기 길의 울타리(``_get`` · ``_fetch_read_only``), 바꾸는 요청의 한 자리(``_write``), 보기 한 장
    (``_view``)과 보기 목록 · 세션 확인. 손(곁의 ``inbox_*`` 모듈)은 이 위에서 묻고, 부르는 쪽은 둘을 섞은 ``Mailbox`` 를 쓴다."""

    def __init__(self, url: str, cookies_file, *, view: str = INBOX_VIEW, timeout: float = DEFAULT_TIMEOUT):
        """``url`` 은 ``…/<이름>.nsf`` 까지 든 메일함 주소(그 뒤는 버린다), ``view`` 는 ``list`` 가 읽는 받은편지함 보기다.

        주소가 틀리면 묻기 전에 ``MailboxConfigError``, 쿠키 파일이 없거나 못 읽거나 비었으면 그 갈래인 ``SessionMissing``.
        """
        match = re.match(r"^(https?://[^/]+)(/.+?\.nsf)", url.strip(), re.IGNORECASE)
        if not match:
            raise MailboxConfigError(f"메일함 주소(…/이름.nsf)가 아니다: {url!r}")
        self.server, self.db_path = match.group(1), match.group(2)
        self.base = self.server + self.db_path
        self.view = view
        self.timeout = timeout
        self._collections: list[dict] | None = None
        jar = ep_session.load_jar(cookies_file, missing=SessionMissing)
        self._opener = ep_session.opener(jar)   # 리다이렉트는 안 따라간다 — 따라가면 쿠키가 SSO 에 실린다
        self._read_only = read_only_patterns(self.db_path)

    # ── 묻기 ────────────────────────────────────────────────────────────

    def _get(self, path: str) -> tuple[bytes, str]:
        """읽기 길의 GET — 메일함 안의 ``path``(``/`` 로 시작한다). 서버 뿌리 아래(주소록 · 세션 확인)는 ``_fetch_read_only`` 에 바로 묻는다.

        내는 것 — (본문, content-type). 읽기 전용으로 잰 꼴이 아니면 묻지 않고 ``ChangeRefused``.
        """
        return self._fetch_read_only(self.db_path + path)

    def _fetch_read_only(self, path: str) -> tuple[bytes, str]:
        """서버 뿌리 아래 ``path`` 를 읽기 전용으로 잰 꼴일 때만 묻는다 — 읽음 · 메일함을 바꾸는 주소이거나 잰 꼴 밖이면 묻지 않고 ``ChangeRefused``.

        내는 것 — (본문, content-type).
        """
        url = self.server + path
        if MARKS_AS_READ.search(path):
            raise ChangeRefused(f"읽음 표시를 바꾸는 주소라 묻지 않는다: {url}")
        if CHANGES_MAILBOX.search(FILE_NAME_TAIL.sub("", path)):
            raise ChangeRefused(f"메일함을 바꾸는 주소라 묻지 않는다: {url}")
        if not any(p.match(path) for p in self._read_only):
            raise ChangeRefused(f"읽기 전용으로 잰 주소 꼴이 아니라 묻지 않는다: {url}")
        return self._open(url)

    def _open(self, url: str | urllib.request.Request) -> tuple[bytes, str]:
        """이 메일함의 세션 · 시한으로 주소 · 요청 하나를 연다(``open_url``)."""
        return open_url(self._opener, url, self.timeout)

    def _write(self, request: urllib.request.Request | str, what: str, undone: str = CHANGE_UNDONE, opener=None) -> str:
        """바꾸는 요청 하나를 보내고 답 글자를 낸다 — 바꾸는 손이 다 이 한 자리로 보낸다. 답이 끊긴 세션의 로그인 화면이면
        ``SessionExpired``(``LOGIN_ON_CHANGE`` — ``undone`` 은 바뀌지 않은 것). ``opener`` 는 묻는 자리(기본 ``_open`` · 긴 시한은
        ``_open_long``)다."""
        data, kind = (opener or self._open)(request)
        text = ep_session.body_text(data, kind)
        refuse_login(text, LOGIN_ON_CHANGE.format(what=what, undone=undone))
        return text

    def _view(self, name_or_unid: str, count: int, start: int, *, descending: bool = False) -> ET.Element:
        """보기 · 폴더 하나의 목록을 ``start`` 자리부터 ``count`` 줄 받아 XML 로 푼다 — XML 이 아니면 끊긴 세션이라 ``SessionExpired``."""
        query = f"?ReadViewEntries&count={int(count)}&start={int(start)}" + ("&ResortDescending=1" if descending else "")
        body, kind = self._get(f"/{urllib.parse.quote(name_or_unid)}{query}")
        if "xml" not in kind.lower():
            raise SessionExpired(f"목록 대신 {kind or '알 수 없는 꼴'} 가 왔다 — 세션이 끊긴 것이다")
        try:
            return ET.fromstring(body)
        except ET.ParseError as exc:
            raise MailboxError(f"목록 XML 을 못 읽었다: {exc}") from exc

    @property
    def company_code(self) -> str:
        """이 메일함의 회사 코드 — 메일함 경로의 첫 마디(``/<회사 코드>/…/<번호>.nsf``)다. 회수 설정 · 첨부 열쇠가 싣는다."""
        return self.db_path.strip("/").split("/")[0]

    def _view_list(self) -> list[dict]:
        """보기 목록(``/api/data/collections``) — 이 메일함 손이 사는 동안 한 번만 받는다."""
        if self._collections is None:
            body, kind = self._get("/api/data/collections")
            text = ep_session.body_text(body, kind)
            views = json_answer(text, "보기 목록", "보기 목록 JSON 을 못 읽었다")
            if not isinstance(views, list):
                raise MailboxError("보기 목록이 배열이 아니다")
            self._collections = [v for v in views if isinstance(v, dict)]
        return self._collections

    def view_unid(self, title: str) -> str | None:
        """보기 제목으로 그 보기의 unid 를 찾는다 — 메일함마다 다를 수 있어 보기 목록에서 받는다. 없으면 None.

        폴더는 뺀다 — 쓰는 사람이 보기와 같은 이름의 폴더를 지어도 그 폴더를 보기로 읽지 않게.
        """
        unid = next((str(v.get("@unid") or "") for v in self._view_list()
                     if v.get("@title", "") == title and not _is_folder(v)), "")
        return unid if is_unid(unid) else None

    def session_alive(self) -> bool:
        """메일을 안 건드리고 세션이 살아 있나 묻는다 — 웹메일이 수십 초마다 부르는 주소다. 살아 있으면 참.

        서버에 못 닿으면 ``MailboxError`` — 「끊겼다」와 「못 물었다」를 가른다.
        """
        try:
            data, kind = self._fetch_read_only("/common/lib_f.nsf/checksessionstatus?Openpage")
        except (SessionExpired, _Missing):
            return False
        try:
            answer = json.loads(ep_session.body_text(data, kind))
        except json.JSONDecodeError:
            return False
        return isinstance(answer, dict) and answer.get("status") == "login"


# ── 쪽 넘기기 ─────────────────────────────────────────────────────────────

class Pages:
    """보기 하나를 쪽마다 받는 고리 — ``for rows in Pages(fetch, start, size)``. ``fetch(count, start)`` 가 한 쪽의 줄들을, ``size(seen)``
    이 이번 쪽에 받을 줄 수를(받은 줄 수 ``seen`` 을 보고 — 0 이하면 상한) 낸다. 빈 쪽이 오면 보기 끝이고(``EMPTY``), 쪽의 첫 줄이 앞 쪽과
    같으면 서버가 start 를 안 따르는 것이라 거기서 멈춘다(``REPEAT`` — 안 그러면 같은 쪽을 끝없이 받는다). 상한이면 ``CAP`` 이다.

    ⚠ 덜 찬 쪽은 끝이 아니다 — 서버가 한 번에 주는 줄을 잘랐을 수 있어 빈 쪽이 와야 끝이다. 고리를 다 돈 뒤 ``end`` 가 멈춘 까닭,
    ``seen`` 이 받은 줄 수다(부르는 쪽이 중간에 빠져나오면 ``end`` 는 None). ``first(row)`` 는 줄의 열쇠다(기본 ``row.unid``)."""

    EMPTY, REPEAT, CAP = "empty", "repeat", "cap"

    def __init__(self, fetch, start: int = 1, size=lambda seen: VIEW_PAGE_MOST, *, first=lambda row: row.unid):
        self.fetch, self.start, self.size, self.first = fetch, start, size, first
        self.seen, self.end = 0, None

    def __iter__(self):
        last = None
        while True:
            count = self.size(self.seen)
            if count <= 0:
                self.end = self.CAP
                return
            rows = self.fetch(count, self.start + self.seen)
            if not rows:
                self.end = self.EMPTY
                return
            if self.first(rows[0]) == last:
                self.end = self.REPEAT
                return
            last = self.first(rows[0])
            self.seen += len(rows)
            yield rows


# ── 풀기 ─────────────────────────────────────────────────────────────────

def read_only_patterns(db_path: str) -> tuple[re.Pattern, ...]:
    """읽기 길이 물을 수 있는 주소 꼴(서버 뿌리부터의 경로 · 질의) — 다 읽음을 안 바꾸는 것으로 잰 꼴이다. 닫힌 목록이라 새 꼴은
    여기에 더해야 묻는다."""
    db = re.escape(db_path)
    return tuple(re.compile(p, re.IGNORECASE) for p in (
        rf"^{db}/[^/?]+\?ReadViewEntries(&[\w$%.=-]*)*$",
        rf"^{db}/api/data/collections$",
        rf"^{db}/0/{_HEX32}/Body\?OpenField$",
        rf"^{db}/0/{_HEX32}/({'|'.join(SENT_PEOPLE_FIELDS)})\?OpenField$",
        rf"^{db}/0/{_HEX32}/Body/M\d+(\.\d+)*\?OpenElement$",
        rf"^{db}/0/{_HEX32}/\$FILE/[^?#]+$",
        rf"^{db}/{SEARCH_AGENT}\?open(&[\w$%.()+=-]*)*$",
        r"^/common/lib_f\.nsf/checksessionstatus\?Openpage$",
        r"^/common/profile\.nsf/ag_org_search_json\?OpenAgent(&[\w$%.()+=-]*)*$",
        r"^/common/profile\.nsf/ag_tree_(dept|user)_json\?OpenAgent(&[\w$%.()+=-]*)*$",
        r"^/common/lib_f\.nsf/agGetDistribute\?openagent(&[\w$%.()+=-]*)*$",
        rf"^/common/lib_f\.nsf/{READ_RECALL_AGENT}\?OpenAgent&addCode=[\w%-]+$",
    ))


# ── 조직 전체 — 받아 둔 조직도를 이 PC 에서 거른다 ─────────────────────────────

@dataclass
class OrgChart:
    """회사 조직 한 판. ``depts`` 는 코드 → 부서, ``members`` 는 코드 → 그 부서에 바로 든 사람이다. 한 사람이 둘 넘는 부서에
    들 수 있다(본부장이 「임원」과 제 본부에 함께 든다)."""
    company: str
    depts: dict
    members: dict

    def find_depts(self, words: str) -> list[Dept]:
        """이름 · 코드(회사 약칭 괄호는 붙여도 떼도 된다)가 그 말과 같은 부서 — 같은 것이 없으면 이름에 그 말이 든 부서다. 띄어쓰기 ·
        가운뎃점 · 대소문자는 안 가린다."""
        want = squash(words)
        if not want:
            return []
        exact = [d for d in self.depts.values() if want in (squash(d.name), squash(d.code), squash(d.code.split("(", 1)[0]))]
        return exact or [d for d in self.depts.values() if want in squash(d.name)]

    def path(self, code: str) -> list[Dept]:
        """맨 위 부서부터 그 부서까지."""
        chain = []
        while code in self.depts:
            chain.append(self.depts[code])
            code = self.depts[code].parent
        return chain[::-1]

    def subtree(self, code: str) -> list[Dept]:
        """그 부서와 그 아래 부서 전부 — 나무 차례(위 부서 먼저)."""
        kids: dict[str, list[str]] = {}
        for d in self.depts.values():
            kids.setdefault(d.parent, []).append(d.code)
        out, stack = [], [code]
        while stack:
            c = stack.pop()
            if c in self.depts:
                out.append(self.depts[c])
            stack.extend(reversed(kids.get(c, [])))
        return out

    def people(self, code: str | None = None, *, deep: bool = True) -> list[DirectoryPerson]:
        """그 부서의 사람(``deep`` 이면 하위 부서까지) — ``code`` 가 없으면 회사 전원. 한 사람은 한 번만, 먼저 만난 부서로 낸다."""
        if code is None:
            codes = list(self.depts)
        else:
            codes = [d.code for d in self.subtree(code)] if deep else [code]
        seen, out = set(), []
        for c in codes:
            for p in self.members.get(c, []):
                if p.notes not in seen:
                    seen.add(p.notes)
                    out.append(p)
        return out

    def dept_name(self, code: str) -> str:
        """부서 코드의 이름 — 모르는 코드면 코드 그대로."""
        d = self.depts.get(code)
        return d.name if d else code


squash = ep_session.squash    # 견주기 꼴 — 빈칸 · 가운뎃점 · 괄호 · 대소문자를 안 본다(사내 앱 스킬이 함께 쓰는 한 자리)


# ── 주소록의 한 사람 ─────────────────────────────────────────────────────

def _person(u: dict) -> DirectoryPerson:
    """주소록 답의 한 사람(JSON) → ``DirectoryPerson``."""
    return DirectoryPerson(
        email=u.get("email") or "", name=u.get("user_name") or "", name_eng=u.get("user_name_eng") or "",
        notes=u.get("key") or "", user_id=u.get("user_id") or "", empno=str(u.get("empno") or ""),
        dept=u.get("dept_name") or "", grade=u.get("grade") or "", job_title=u.get("job_title") or "",
        company=u.get("company_name") or "", retired=str(u.get("is_retire") or "").upper() in DIRECTORY_YES,
        dept_code=u.get("dept_code") or "", grade_code=u.get("grade_code") or "",
        is_boss=str(u.get("is_boss") or "").upper() in DIRECTORY_YES, job_title_code=u.get("job_title_code") or "",
        location=u.get("location") or "", duty=(u.get("job_name") or "").split(DUTY_SEPARATOR, 1)[0].strip(),
        company_code=str(u.get("company_code") or ""))


def is_notes_name(text: str) -> bool:
    """Notes 이름의 꼴인가 — ``CN=`` 으로 시작하거나 「@」 없이 「/」 가 든다."""
    t = text.strip()
    return t.upper().startswith(NOTES_MARK) or ("/" in t and "@" not in t)


def directory_query(handle: str):
    """한 꼴 → (주소록에 물을 말, 답 가운데 그 사람을 고르는 자). 못 짓는 꼴(빈 글자)이면 None.

    주소는 그 주소로 묻고 메일이 같은 사람, Notes 이름은 ``CN`` 의 이름으로 묻고 ``key`` 의 견줄 꼴이 같은 사람, ID 는 약칭으로
    묻고 ``user_id`` 가 같은 사람, 그 밖(이름 · 사번)은 그 글자로 묻고 이름이나 사번이 같은 사람이다.
    """
    h = handle.strip()
    if not h:
        return None
    if "@" in h:
        addr = h.casefold()
        return h, (lambda d: d.email.strip().casefold() == addr)
    if is_notes_name(h):
        want = notes_key(h)
        first = h.split("/", 1)[0]
        return (first.split("=", 1)[1] if "=" in first else first).strip(), \
            (lambda d: bool(d.notes.strip()) and notes_key(d.notes) == want)
    found = ID_FORM.match(h)
    if found:
        ident = found.group(1).casefold()
        return found.group(2).strip(), (lambda d: d.user_id.strip().casefold() == ident)
    return h, (lambda d: h in (d.name.strip(), d.empno.strip()))


def _column(entry: ET.Element, name: str) -> str:
    """목록 한 줄에서 이름이 ``name`` 인 열의 글을 한 줄로 — 없으면 빈 글."""
    for data in entry.iter("entrydata"):
        if data.get("name") == name:
            return one_line(" ".join(t.strip() for t in data.itertext() if t.strip()))
    return ""


def one_line(text: str) -> str:
    """목록 한 칸의 글 — 안에 든 줄바꿈 글자를 빈칸 하나로 접는다."""
    return LINE_BREAKS.sub(" ", text).strip()


_RULE_INFO = re.compile(r"new FormJS\((\{.*?\})\);", re.DOTALL)
_INPUT = re.compile(r"<input\b[^>]*>", re.IGNORECASE)
_ATTR = re.compile(r"""(?<![\w-])(\w+)\s*=\s*(?:"([^"]*)"|'([^']*)'|([^\s>]+))""")


def parse_rule_page(unid: str, page: str) -> Rule:
    """규칙 편집 화면 → ``Rule``. 갈래 · 폴더는 화면 머리의 ``new FormJS({…})``, 조건 · 맞춤 · 자동전달은 입력 칸의 값이 든다.

    머리가 없거나 못 읽거나 갈래가 모르는 값이면 ``MailboxError`` — 빈 규칙으로 읽으면 자동전달 규칙을 조용히 숨긴다.
    """
    found = _RULE_INFO.search(page)
    try:
        info = json.loads(found.group(1)) if found else None
    except json.JSONDecodeError:
        info = None
    form = info.get("form") if isinstance(info, dict) else None
    if not isinstance(form, dict) or str(form.get("rules") or "") not in (*RULE_ACTIONS, "forward"):
        raise MailboxError(f"규칙 화면의 꼴이 잰 것과 다르다(머리 · 갈래를 못 읽었다): {unid}")
    paths = {}
    for item in info.get("folders") or []:
        path, _, rest = str(item).rpartition("|")
        paths[rest.split("^", 1)[0]] = path
    values: dict[str, str] = {}
    checked: dict[str, str] = {}
    for tag in _INPUT.findall(page):
        attrs = {m.group(1).lower(): html.unescape(next((g for g in m.groups()[1:] if g is not None), ""))
                 for m in _ATTR.finditer(tag)}
        name = attrs.get("name", "")
        if attrs.get("type", "").lower() == "radio":
            if re.search(r"\bchecked\b", tag, re.IGNORECASE):
                checked[name] = attrs.get("value", "")
        elif name:
            values.setdefault(name, attrs.get("value", ""))
    conditions = {k: values[f"rule_{k}"].replace("\u200b", "").strip()
                  for k in RULE_FIELDS if values.get(f"rule_{k}", "").replace("\u200b", "").strip()}
    action = str(form.get("rules") or "")
    folder_id = str(form.get("folder_id") or "")
    # 자동전달은 규칙 갈래(``forward``)나 받는 사람 목록이 든다. ``AllFwdOpt`` 는 옮기기 규칙에도 1 로 남아 있는 일이 있어 표지로 안 쓴다
    forwards = action == "forward" or bool(values.get("forward_list", "").strip())
    return Rule(unid=unid, box=checked.get("expRule", ""), action=action,
                folder=paths.get(folder_id, str(form.get("folder_name") or "")) if action == "move_folder" else "",
                conditions=conditions, exact_from=checked.get("rule_fromType2") == "1",
                exact_to=checked.get("rule_toType2") == "1", forwards=forwards)


def _json_cell(cell: dict) -> str:
    """JSON 보기의 칸 하나 → 글자. 칸은 ``{"text": {"0": 값}}`` 꼴이다 — 값 묶음이면 첫 값."""
    for key, value in cell.items():
        if key.startswith("@"):
            continue
        while isinstance(value, (dict, list)):
            value = (value.get("0") if isinstance(value, dict) else value[0]) if value else ""
        return str(value or "")
    return ""


def _check_folder_name(name: str) -> None:
    """폴더 이름을 웹메일 화면과 같은 자로 거른다 — 빈 이름 · 막는 글자 · 시스템 폴더 이름(꾸밈까지)."""
    if not name:
        raise MailboxConfigError("폴더 이름이 비었다")
    if FOLDER_NAME_BANNED.search(name):
        raise MailboxConfigError(f"폴더 이름에 못 쓰는 글자가 있다(역슬래시 · 따옴표 · | _ < >): {name!r}")
    low = name.casefold()
    for base in SYSTEM_FOLDER_NAMES:
        if low in {base, f"imap{base}", f"(imap{base})", f"${base}", f"(${base})", f"({base})"}:
            raise MailboxConfigError(f"시스템 폴더 이름이라 못 쓴다: {name!r}")


def _is_folder(view: dict) -> bool:
    """보기 목록의 한 줄이 보기가 아니라 폴더인가."""
    return str(view.get("@folder")).casefold() == "true"


def folder_order(path: str) -> tuple:
    """폴더 경로의 차례 — 부모 · 자식 마디마다 견준다(「부모 2」가 「부모」와 「부모\\자식」 사이에 끼지 않게)."""
    return tuple(part.casefold() for part in path.split(FOLDER_SEPARATOR)), path


def ecm_note_key(text: str) -> str | None:
    """ECM 쪽지(첨부 「이름(확장자_NKB).html」의 글) → 문서 열쇠 16 hex 글자. 본문 링크의 ``OBJECTID`` 를 먼저, 없으면 머리의
    ``objectId`` 를 낸다 — 둘이 다르면 머리 값으로는 문서가 안 열린다. 머리에 열쇠가 없으면 None — ECM 쪽지가 아니다."""
    head = ECM_HEAD.search(text)
    found = ECM_OBJECT.search(head.group("head")) if head else None
    if not found:
        return None
    link = ECM_LINK.search(text)
    return (_link_key(link.group("hex")) if link else None) or found.group("key")


def _link_key(hexed: str) -> str | None:
    """링크 ``OBJECTID``(ASCII 16진) → 문서 열쇠 16 hex 글자. 풀어서 16 hex 가 아니면 None — 머리 값으로 간다."""
    try:
        key = bytes.fromhex(hexed).decode("ascii")
    except (ValueError, UnicodeDecodeError):
        return None
    return key if re.fullmatch(r"[0-9A-Fa-f]{16}", key) else None


def _found(row: dict) -> Found:
    """검색 손의 한 줄(JSON)을 푼다. 폴더 칸은 ``[이름]`` 꼴이고, 시스템 편지함 표지는 ``SEARCH_SYSTEM_BOXES`` 로 푼다."""
    category = str(row.get("category") or "").strip()
    folder = category[1:-1] if category.startswith("[") and category.endswith("]") else category
    folder = SEARCH_SYSTEM_BOXES.get(folder, folder)
    who = str(row.get("from") or "")
    ko, _, eng = who.partition(ENG_MARK)
    return Found(unid=str(row.get("unid") or "").upper(), subject=one_line(html.unescape(str(row.get("subject") or ""))),
                 sender=ko.strip() or who.strip(), date=str(row.get("date") or ""),
                 folder=folder, attached=str(row.get("attach") or "") == "T",
                 unread=UNREAD_MARK in str(row.get("icon") or ""), draft=str(row.get("isdraft") or "") == "Y",
                 sender_eng=eng.split(SPLIT_MARK, 1)[0].strip())


def _entry(entry: ET.Element, *, folder: str = "") -> Entry:
    """받은편지함 · 폴더 목록의 한 줄(XML) → ``Entry`` — 폴더 보기면 읽음 열의 HTML 조각에서 class 로 안 읽음을 가른다."""
    mark = _column(entry, COLUMN_READ)
    unread = UNREAD_MARK in mark
    found = FOLDER_READ_CLASS.search(mark) if folder else None
    if found:   # 폴더 보기의 읽음 열은 HTML 조각이다 — class 가 안 읽음 · 읽음을 가른다
        mark = found.group(1)
        unread = mark == FOLDER_UNREAD_CLASS
    return Entry(
        unid=entry.get("unid", ""),
        subject=_column(entry, COLUMN_SUBJECT),
        sender=parse_sender(_column(entry, COLUMN_FROM)),
        date=_column(entry, COLUMN_DATE),
        date_sort=_column(entry, COLUMN_DATE_SORT),
        size=_column(entry, COLUMN_SIZE),
        importance=_column(entry, COLUMN_IMPORTANCE),
        role=_column(entry, COLUMN_ROLE).upper(),
        attachments=tuple(parse_attachment(n) for n in _column(entry, COLUMN_ATTACHMENTS).split(ATTACHMENT_SEPARATOR)
                          if n.strip()),
        unread=unread,
        read_mark=mark,
        related=_column(entry, COLUMN_RELATED),
        folder=folder,
    )


_ANGLE = re.compile(r"<\s*([^<>\s]+@[^<>\s]+)\s*>")
_BARE = re.compile(r"^[^@\s<>,;\"]+@[^@\s<>,;\"]+$")


def parse_sender(raw: str) -> Sender:
    """보낸 사람 열을 푼다 — 사내 ``-=spl=-`` · ``-ENG-`` 꼴, 밖의 주소만, 그 밖의 ``이름 <주소>`` 꼴."""
    text = html.unescape(raw).strip()
    if SPLIT_MARK in text or ENG_MARK in text:
        ko, _, en = text.partition(ENG_MARK)
        name, addr = _spl_part(ko)
        name_eng, addr_eng = _spl_part(en)
        return Sender(name=name, addr=addr or addr_eng, name_eng=name_eng)
    person = parse_person(text)
    return Sender(name=person.name, addr=person.addr)


def _spl_part(part: str) -> tuple[str, str]:
    """사내 보낸 사람 열의 한쪽(한글 · 영문) → (이름, 주소) — 이름은 ``-=spl=-`` 앞이나 꺾쇠 앞, 주소는 꺾쇠 안이고 없으면 빈 글."""
    display, _, rest = part.partition(SPLIT_MARK)
    found = _ANGLE.search(rest or display)
    name = display.strip() if rest else (display[:found.start()] if found else display).strip()
    return name.strip('"').strip(), found.group(1) if found else ""


def sent_status(raw: str) -> str:
    """수신상태 열의 글 → 화면의 한국어 낱말(「-ENG-」 앞)."""
    return raw.partition(ENG_MARK)[0].strip()


def parse_people(raw: str) -> tuple[Recipient, ...]:
    """받는 사람 글줄(쉼표로 이은 사람들)을 푼다. 따옴표 · 꺾쇠 안의 쉼표는 가름이 아니다."""
    text = html.unescape(raw or "")
    people, depth, quoted, token = [], 0, False, []
    for ch in text:
        if ch == '"':
            quoted = not quoted
        elif ch == "<" and not quoted:
            depth += 1
        elif ch == ">" and not quoted and depth:
            depth -= 1
        if ch == "," and not quoted and not depth:
            people.append("".join(token))
            token = []
        else:
            token.append(ch)
    people.append("".join(token))
    return tuple(p for p in (parse_person(t) for t in people) if p.name or p.addr or p.notes)


def parse_sent_people(text: str, default_field: str = "") -> list[Recipient]:
    """보낸 메일의 받는 사람 칸 글(``<열쇠>-=-ITEM-=-<JSON>`` 을 ``-=-SEP-=-`` 로 이은 것 · HTML 이스케이프)을 푼다.

    ``field`` 는 JSON 의 칸이 앞서고, 비었으면 ``default_field`` 다. JSON 이 깨진 항목은 버리지 않고 열쇠만 든 사람으로 둔다 —
    버리면 함께 받은 사람 수가 조용히 준다."""
    out = []
    for chunk in html.unescape(text or "").split(PEOPLE_SEP):
        key, _, raw = chunk.strip().partition(PEOPLE_ITEM)
        key = key.strip()
        if not key:
            continue
        try:
            item = json.loads(raw)
        except json.JSONDecodeError:
            item = {}
        if not isinstance(item, dict):
            item = {}
        kind = str(item.get("type") or "")
        name = str((item.get("dept_name") if kind == DEPT_TYPE else item.get("group_name") if kind == GROUP_TYPE
                    else item.get("user_name") or item.get("name")) or "")
        addr = str(item.get("email") or "")
        field = PEOPLE_FIELD_OF.get(str(item.get("field") or ""), default_field)
        out.append(Recipient(name=name, addr=addr, notes=key, kind=kind, field=field))
    return out


def parse_person(token: str) -> Recipient:
    """사람 하나 — ``이름 <주소>``(공백 · 탭 · 없음) · ``"이름" <주소>`` · 주소만 · Notes 이름 · ``<ID>(<약칭>)``.

    모르는 꼴은 버리지 않고 ``notes`` 에 그대로 둔다 — 버리면 함께 받은 사람 수가 조용히 준다.
    """
    t = token.strip().strip(";").strip()
    if not t:
        return Recipient("", "")
    found = _ANGLE.search(t)
    if found:
        return Recipient(name=t[:found.start()].strip().strip('"').strip(), addr=found.group(1))
    if _BARE.match(t):
        return Recipient(name="", addr=t)
    if is_notes_name(t):
        first = t.split("/", 1)[0]
        return Recipient(name=first.split("=", 1)[1] if "=" in first else first, addr="", notes=t)
    # <ID>(<약칭>) 과 모르는 꼴 — 이름 · 주소 없이 글자 그대로가 열쇠다
    return Recipient(name="", addr="", notes=t)


def parse_attachment(listed: str) -> AttachmentName:
    """첨부 이름 하나 — ECM 꼴이면 원래 이름 · 확장자 · 크기를 뽑는다."""
    listed = listed.strip()
    found = ECM_ATTACHMENT.match(listed)
    if found:
        ext = found.group("ext").lower()
        return AttachmentName(listed=listed, name=f"{found.group('name').strip()}.{ext}", ext=ext,
                              size_kb=int(found.group("kb")), ecm=True)
    ext = listed.rsplit(".", 1)[1].lower() if "." in listed else ""
    return AttachmentName(listed=listed, name=listed, ext=ext)


_MEMO_TAG = re.compile(r'<textarea\b([^>]*)>(.*?)</textarea>|<input\b([^>]*)>', re.IGNORECASE | re.DOTALL)
_MEMO_ATTR = {k: re.compile(rf'\b{k}\s*=\s*"([^"]*)"', re.IGNORECASE) for k in ("name", "value", "type")}
_MEMO_SKIP_TYPES = ("file", "radio", "checkbox")     # 화면이 고름으로만 채우는 칸 — 기본값을 물려받지 않는다


def parse_memo_form(page: str, db_path: str) -> tuple[dict, str, str]:
    """쓰기 화면(``Memo?openform``) → (숨은 칸의 기본값, 저장 주소, 이 쓰기의 unid). 폼 ``_Memo`` 가 없으면 ``MailboxError``."""
    form = re.search(r'<form\b[^>]*name="_Memo"[^>]*>(.*?)</form>', page, re.IGNORECASE | re.DOTALL)
    action = re.search(r'<form\b[^>]*action="([^"]*)"[^>]*name="_Memo"', page, re.IGNORECASE)
    unid = SAVED_UNID.search(page)
    if not (form and action and unid):
        raise MailboxError("쓰기 화면에 폼 _Memo · 저장 주소 · unid 가 없다 — 웹메일 화면이 바뀌었다")
    fields: dict = {}
    for tag in _MEMO_TAG.finditer(form.group(1)):
        is_area = tag.group(1) is not None
        attrs = tag.group(1) if is_area else tag.group(3)
        name = _MEMO_ATTR["name"].search(attrs)
        kind = (_MEMO_ATTR["type"].search(attrs) or re.search(r"\btype\s*=\s*([a-z]+)", attrs, re.IGNORECASE))
        if not name or (kind and kind.group(1).lower() in _MEMO_SKIP_TYPES):
            continue
        if is_area:
            value = tag.group(2) or ""
        else:
            found = _MEMO_ATTR["value"].search(attrs)
            value = found.group(1) if found else ""
        fields.setdefault(html.unescape(name.group(1)), html.unescape(value))
    return fields, html.unescape(action.group(1)), unid.group(1).upper()


@dataclass(frozen=True)
class Signature:
    """쓰는 사람의 서명 — ``html`` 은 문서 껍데기(html · head · body)를 벗긴 조각, ``add_line`` 은 서명 앞에 빈 줄을 두라는 설정."""
    html: str
    add_line: bool


def parse_signature_settings(page: str) -> tuple[str, bool] | None:
    """쓰기 화면 → (서명 문서 unid, 서명 앞 빈 줄) — 설정이 서명을 껐거나 서명 문서가 없으면 ``None``. 칸 이름의 철자(signatue)는
    웹메일 그대로다."""
    on = SIGNATURE_ON.search(page)
    unid = SIGNATURE_UNID.search(page)
    if not (on and on.group(1).lower() == "y" and unid):
        return None
    line = SIGNATURE_ADD_LINE.search(page)
    return unid.group(1).upper(), bool(line and line.group(1).lower() == "y")


def signature_fragment(doc: str) -> str:
    """서명 문서의 본문 HTML → 본문에 넣을 조각. 웹메일 편집기(editor.js)가 서명을 넣을 때 벗기는 것(html · head · title · meta ·
    style · body 태그)을 똑같이 벗긴다 — 서명의 style 이 남으면 메일 전체 글꼴을 덮는다."""
    for tag in ("head", "title", "style"):
        doc = re.sub(rf"<{tag}\b.*?</{tag}\s*>", "", doc, flags=re.IGNORECASE | re.DOTALL)
    doc = re.sub(r"</?(html|body|meta)\b[^>]*>", "", doc, flags=re.IGNORECASE)
    return doc.strip()


def with_signature(html_body: str, sig: Signature | None) -> str:
    """넣은 글 뒤에 서명을 붙인다 — 웹메일 쓰기 화면이 새 메일에 짓는 차례(빈 줄 · 서명 · 빈 줄)와 같다. 문서 꼴(``<body>`` 가 든
    것)은 ``</body>`` 앞에 붙인다. ``sig`` 가 없으면 그대로다."""
    if sig is None:
        return html_body
    tail = (BLANK_LINE if sig.add_line else "") + sig.html + BLANK_LINE
    end = list(re.finditer(r"</body\s*>", html_body, re.IGNORECASE))
    if end:
        at = end[-1].start()
        return html_body[:at] + tail + html_body[at:]
    return html_body + tail


def parse_save_answer(text: str) -> dict:
    """저장 답 → 칸들. 답은 JSON 비슷한 글이라(``message_func`` 칸에 함수가 든다) ``result`` · ``unid`` 만 뽑는다."""
    result = re.search(r'"result"\s*:\s*(true|false)', text)
    if not result:
        raise DraftUnsure(f"임시저장 답의 꼴이 아니다: {text.strip()[:80]!r}")
    if result.group(1) != "true":
        message = re.search(r'"message"\s*:\s*"([^"]*)"', text)
        raise MailboxError("메일함이 임시저장을 안 받았다" + (f": {message.group(1)}" if message else ""))
    unid = SAVED_UNID.search(text)
    return {"result": True, "unid": unid.group(1) if unid else ""}


DATA_IMAGE = re.compile(r"""(<img\b[^>]*?\ssrc\s*=\s*(["']))data:(image/[\w.+-]+);base64,([A-Za-z0-9+/=\s]+)(?=\2)""", re.IGNORECASE)
MIME_LINE = 76     # base64 한 줄의 글자 수(RFC 2045)


def _mime_html(html_body: str) -> str:
    """본문 HTML → 쓰기 화면 편집기가 MIMEBody 칸에 싣는 꼴(머리 + 빈 줄 + HTML). Body 칸만 채우면 본문이 비어 저장된다.

    본문의 ``data:`` 그림은 조각으로 떼어 ``multipart/related`` 로 싣고 본문은 ``cid:`` 로 가리킨다 — 본문에 박아 두면 서버가
    조각으로 안 떼어 깨진 그림으로 저장된다.
    ⚠ 조각으로 나눈 본문의 한글은 서버가 ``?`` 로 저장한다(통으로 실은 본문은 멀쩡하다) — 그때는 ASCII 밖의 글자를 숫자 참조(``&#54620;``)로
    싣는다. 어느 글자표로 읽어도 같은 글자다."""
    images = []

    def lift(found: re.Match) -> str:
        cid = f"{secrets.token_hex(12)}@company-mail"
        images.append((cid, found[3].lower(), "".join(found[4].split())))
        return f"{found[1]}cid:{cid}"

    html = DATA_IMAGE.sub(lift, html_body)
    head = 'Content-Type: text/html; charset="UTF-8"\r\nContent-Transfer-Encoding: 8bit\r\n\r\n'
    if not images:
        return f"MIME-Version: 1.0\r\n{head}{html}"
    page = head + html.encode("ascii", "xmlcharrefreplace").decode("ascii")
    boundary = "----company-mail-" + secrets.token_hex(12)
    parts = [page, *(f"Content-Type: {kind}\r\nContent-Transfer-Encoding: base64\r\nContent-ID: <{cid}>\r\nContent-Disposition: inline\r\n\r\n"
                     + "\r\n".join(textwrap.wrap(data, MIME_LINE)) for cid, kind, data in images)]
    return (f'MIME-Version: 1.0\r\nContent-Type: multipart/related; type="text/html"; boundary="{boundary}"\r\n\r\n'
            + "".join(f"--{boundary}\r\n{part}\r\n" for part in parts) + f"--{boundary}--\r\n")


def _multipart(fields: dict, file_field: str, f: DraftFile) -> tuple[bytes, str]:
    """업로드 한 판의 multipart 몸 — (바이트, 경계). 칸은 업로드 화면이 싣는 것 그대로다."""
    boundary = "----company-mail-" + secrets.token_hex(12)
    parts = [f'--{boundary}\r\nContent-Disposition: form-data; name="{k}"\r\n\r\n{v}\r\n'.encode() for k, v in fields.items()]
    head = (f'--{boundary}\r\nContent-Disposition: form-data; name="{file_field}"; filename="{f.name}"\r\n'
            "Content-Type: application/octet-stream\r\n\r\n")
    parts.append(head.encode() + f.data + b"\r\n")
    parts.append(f"--{boundary}--\r\n".encode())
    return b"".join(parts), boundary


def is_unid(text: str) -> bool:
    """메일 · 폴더 · 규칙의 열쇠(unid — 16진 32자리, 대소문자는 안 가린다)의 꼴인가 — 메일 번호의 꼴은 이 한 자리가 든다."""
    return bool(_UNID.fullmatch(text or ""))


def _unid(mail: Entry | str) -> str:
    """메일 · 글자에서 unid 를 꺼낸다 — 그 꼴이 아니면 ``MailboxConfigError``."""
    unid = mail.unid if isinstance(mail, Entry) else mail
    if not is_unid(unid or ""):
        raise MailboxConfigError(f"메일 열쇠(unid)가 아니다: {unid!r}")
    return unid


def refuse_login(text: str, said: str) -> None:
    """받은 글이 끊긴 세션의 로그인 화면이면(``_looks_like_login``) ``SessionExpired(said)`` — 메일함 손의 묻기가 이 한 자리로 가른다."""
    if _looks_like_login(text):
        raise SessionExpired(said)


def json_answer(text: str, what: str, unread: str):
    """JSON 답 하나를 푼다 — 못 풀면 로그인 화면이면 ``SessionExpired``(``LOGIN_INSTEAD`` 의 ``what``), 아니면 ``MailboxError``
    (``unread`` 와 까닭)."""
    try:
        return json.loads(text)
    except json.JSONDecodeError as exc:
        refuse_login(text, LOGIN_INSTEAD.format(what=what))
        raise MailboxError(f"{unread}: {exc}") from exc


def _looks_like_login(text: str) -> bool:
    """끊긴 세션이 200 으로 준 SSO 화면인가 — 인증 쿠키를 지우거나 SSO 로그인으로 보내는 스크립트로 가른다. 낱말
    「swpsso」 · 「EP_CERTIFY」만으로는 안 가른다 — 본문에 그 말을 적은 사내 안내를 끊긴 세션으로 읽는다."""
    return any("EP_CERTIFY" in script for script in _SCRIPT.findall(text)) or bool(_LOGIN_JUMP.search(text))


_SCRIPT = re.compile(r"<script\b[^>]*>(.*?)(?:</script\s*>|\Z)", re.IGNORECASE | re.DOTALL)
_LOGIN_JUMP = re.compile(r"location(?:\.href)?\s*=\s*[\"'][^\"']*swpsso[^\"']*login", re.IGNORECASE)


# ── 메일함 — 바탕 위에 손 여덟을 섞는다 ─────────────────────────────────────────
# 손은 곁의 모듈마다 하나이고 이 파일의 이름(예외 · 상수 · 꼴 · 풀기)을 싣는다 — 그 이름이 다 선 여기서 싣는다(손 모듈을 먼저 싣지 않는다)
from inbox_changes import Changes  # noqa: E402
from inbox_content import Content  # noqa: E402
from inbox_drafts import Drafts  # noqa: E402
from inbox_org import Org  # noqa: E402
from inbox_recall import Recall  # noqa: E402
from inbox_rules import Rules  # noqa: E402
from inbox_search import Search  # noqa: E402
from inbox_views import Views  # noqa: E402


class Mailbox(Views, Search, Content, Org, Changes, Rules, Recall, Drafts, MailSession):
    """메일함 하나. 읽기 길의 손은 다 읽기 전용이다 — 메일함을 바꾸는 손은 머리말 「무엇을 하나」 의 이름 붙은 함수들뿐이다. 손마다의 몸은
    곁의 모듈(목록 ``inbox_views`` · 검색 ``inbox_search`` · 한 통 ``inbox_content`` · 주소록 · 조직도 ``inbox_org`` · 읽음 · 폴더 · 휴지통
    ``inbox_changes`` · 규칙 ``inbox_rules`` · 회수 · 재발송 ``inbox_recall`` · 임시저장 ``inbox_drafts``)에, 세션 · 묻기 · 울타리는 바탕
    ``MailSession`` 에 산다."""
