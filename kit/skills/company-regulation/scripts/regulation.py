"""사규 명령(find · tree · recent · search · read · refresh)의 답을 짓는다 — 받아 둔 목록을 며칠마다 새로 받나, 한 답에 몇 줄 · 몇 글자를 싣나, 말 · 범주 · 기간으로 거르는 법과 줄의 차례, 낱말이 든 대목의 둘레를
얼마나 보이나, 막힌 문서 · 0 건일 때의 말이 여기서 정해지고, 앱에 묻는 것은 `cbsop` 이 한다.

부르는 꼴 · 명령마다의 인자 · 답의 칸 · 종료 값은 ``--help`` 가 낸다 — 그 글은 이 파일의 표(``reads`` · ``NOT_HERE`` · ``EXITS`` · 짝의
표 ``VIEW_PAIRS``)와 argparse 에서 서고, 이 머리말은 고치는 사람이 읽는 계약만 든다.

- 짜임 — ``main`` 이 거르고(``gate``) 세션 길을 고르면 ``run`` 이 명령의 손(``INDEX_HANDS`` · ``APP_HANDS``)에 넘긴다. ``read`` 는 문서를
  연(``opened``) 뒤, 이력 · 사람 · 결재 경과는 바로 그 보기로(결재 경과의 판은 ``revision``), 본문 쪽 보기는 판을 고르고(``edition``)
  보기 손가락 하나(``*_view`` · ``grep``)에 넘긴다
- 보기 칸의 짝 — 어느 칸이 무엇과 함께 서나는 ``VIEW_FLAGS`` · ``VIEW_PAIRS`` 한 자리가 든다. 거름(``view_refusal``)과 ``read --help`` 의
  짝 표(``pairs_help``)가 다 거기서 나온다

- 세션 — 형제 스킬 ep-login 의 ``ep_command.guarded_session`` 이 쥔다(거름 뒤 · 있는 파일부터 · 거절되면 받는 손으로 한 번 더). 함께 못 서는 인자
  (명령마다의 거름 ``REFUSALS``) · 없는 등급(``grade_of``)은 세션 · 목록 받기 전에 종료 2 로 멈춘다
- 받아 둔 목록 — ``find`` · ``tree`` · ``recent`` 는 홈의 목록(``index_path``)으로 답하고 앱을 안 부른다. ``INDEX_DAYS`` 가 지나거나, 최근
  시행을 묻는 판(``wants_fresh``)에 ``RECENT_FRESH_DAYS`` 가 지나면 먼저 새로 받는다
- 등급 문서는 사람의 화면이 여는 만큼만 — 본문 글자를 내는 손가락은 다 ``opened`` 로 문서를 연다
- 앱에 아무것도 쓰지 않는다 — 열람 기록 주소도 안 부른다(``cbsop.py`` 머리말). 받은 본문 글자는 PC 에 안 남기고, ``--images`` 의 그림만
  임시 폴더 아래 ``IMAGES_ROOT/<processIdx>`` 에 남는다
- 본문 — 형제 스킬 company-mail 의 ``visible`` 이 푼다(표는 한 행 한 줄 · 사람 눈에 안 보이는 글은 걷고 그 수를 ``hidden`` 에). 그림은
  ``body_images`` 가 받는다. 목차를 안 내는 까닭과 잰 사실은 ``references/SOURCES.md``
- 내는 것 — 표준 출력에 JSON 하나 · ``OUT_BYTES`` 를 안 넘는다(``page`` · ``ep_command.fit_text`` · ``grep``)
"""

from __future__ import annotations

import argparse
import os
import pathlib
import re
import sys
import tempfile
import time
from datetime import date, datetime, timedelta

HERE = pathlib.Path(__file__).resolve().parent
EP_LOGIN_SCRIPTS = HERE.parents[1] / "ep-login" / "scripts"   # 형제 스킬 — 스킬 홈에 나란히 깔린다
MAIL_SCRIPTS = HERE.parents[1] / "company-mail" / "scripts"    # 형제 스킬 — 본문을 푸는 손(``visible``) · 본문 그림을 받는 손(``body_images``)이 사는 자리
IMAGES_ROOT = "company-regulation"   # read --images 가 그림을 받는 자리 — 임시 폴더 아래 <processIdx>
INDEX_DAYS = 30                # 받아 둔 목록을 다시 안 받고 쓰는 기간(일) — 사규는 드물게 바뀌고 다시 받기는 오래 걸린다. 그 사이는 refresh
APP_HAND = "cbsop"                # 앱 손 모듈의 이름 — 이 파일 곁(``app_hand`` · 입구의 ``finish`` 가 이 이름으로 싣는다)
INDEX_DIR = ".company-regulation"   # 받아 둔 목록의 자리 — 홈 아래(임시 폴더는 정리 도구가 지운다)
DATA_ROOT_DIR = "company-regulation"      # 데이터 뿌리(설치기가 심는다 — ep-login 의 data_root) 아래 받아 둔 목록의 자리 이름
INDEX_FILE = "index.json"
INDEX_FORMAT = 3               # 받아 둔 파일의 꼴 번호 — 줄의 칸이 바뀌면 올린다(옛 꼴의 파일은 kept 가 걸러 새로 받는다)
PATH_SEP = " > "               # 받아 둔 줄의 경로 칸을 잇는 자리 — 사람이 tree 에 주는 경로도 「>」 로 가른다
MOST_FIND = 40                 # find · tree 답에 싣는 줄 수 — count 는 다 센 수다
MOST_SEARCH = 60               # search 답에 싣는 줄 수
MOST_RECENT = 80               # recent 답에 싣는 줄 수
READ_FIRST = 4000              # 낱말도 --max 도 없는 read 가 싣는 본문 글자 수 — 본문이 이 안이면 통째로 오고, 넘으면 앞 이만큼과 읽는 길이 온다
READ_MAX = 20000               # read 가 한 번에 내는 본문 글자 수의 위 — 한글 본문은 OUT_BYTES 가 먼저 끊는다
GREP_AROUND = 2                # --grep 이 걸린 줄의 앞뒤로 함께 내는 줄 수 — 짧은 줄(표의 행 · 항목)만
GREP_AROUND_CHARS = 200        # 앞 · 뒤로 함께 내는 줄의 글자 수 합 — 긴 문단이 이웃이면 걸린 줄만 낸다
CHANGES_BYTES = 8000           # 짧은 문서의 답에 바뀐 자리(changes)를 함께 실을 때 내주는 몫 — 넘는 항목은 수만 센다
CHANGES_SLACK = 1000           # --changes 답에서 바뀐 자리 몫을 셀 때 머리 밖에 남겨 두는 바이트 — grep · count · note · changes_more 가 든다
CHANGE_SIDE = 1200             # 바뀐 자리 한쪽(전 · 후)의 글자 수 — 넘으면 자르고 온 길이를 적는다
RECENT_DAYS = 30  # recent 에 날을 안 주면 보는 기간(일)
RECENT_FRESH_DAYS = 1          # recent 와 --days 를 준 find 가 이보다(일) 오래된 목록이면 먼저 새로 받는다 — 받아 둔 뒤에 시행된 것을 못 본다
APP_DATE = "%Y.%m.%d"          # 앱이 시행일을 적는 꼴
GONE_SINCE = "2000.01.01"      # 폐지 문서를 받는 기간의 첫날 — 앱의 「최근 변경된 표준」 은 기간을 꼭 받는다(빈 날이면 JSON 이 아니다). 앱의 폐지 기록 전부가 이 뒤다
GONE_STATE = "삭제"            # 그 화면의 상태 칸 — 폐지(삭제)된 표준
GONE_REV = "폐지"              # 폐지 문서의 판 — 앱이 폐지된 문서를 읽을 때 판 칸에 적는 말
SEARCH_HIT_PREFIX = "searchMenuInList"   # 통합 검색 답에서 범주마다의 결과가 든 칸의 머리
INDEX_ONLY = ("find", "tree", "recent")   # 받아 둔 목록이 서 있으면 앱을 안 부르는 명령
FRESH_ONLY = ("recent",)       # 늘 RECENT_FRESH_DAYS 안의 목록을 쓰는 명령 — find 는 --days 를 받았을 때만 그렇다
NO_CHANGE_HIT = "다음: 낱말을 짧게 바꿔 다시 찾거나, --changes 만으로 바뀐 자리를 다 본다"   # 낱말로 거른 바뀐 자리가 0 건일 때
CHANGES_LEFT = "바뀐 자리 {} 건은 못 실었다 — 다음: --changes --grep <낱말> 로 좁혀 본다. 통째로는 사규 화면에서 본다"                       # 답의 크기에 못 실은 바뀐 자리
GREP_MORE = "다음: --grep {} --from {} 로 남은 대목을 본다"                       # 답의 크기에 못 실은 대목이 있을 때
GREP_NONE = ("다음: 「규정에 없다」로 답하기 전에 — 규정은 다른 낱말로 적었을 수 있다. 낱말을 짧게 · 다른 말로 바꿔 다시 찾고"
             "(「숙박비」 → 「숙박」 · 「여비」), 그래도 없으면 --from 0 부터 more 를 따라 본문을 다 읽은 뒤에 말한다")   # 낱말이 든 줄이 없을 때
SEARCH_NONE = ("다음: 「규정에 없다」로 답하기 전에 — 앱은 준 말이 이어진 그대로 든 것만 찾는다. 낱말 하나로 줄이고 다른 말로도 바꿔 찾고(「경조 휴가 일수」 → 「경조」 · "
               "「특별휴가」){body}, 그래도 없으면 tree 로 범주를 훑어 맞을 만한 문서를 읽는다")   # 앱 검색이 0 건일 때
GONE_HINT = " · 같은 조건에 폐지된 문서 {} 건이 걸린다 — --abolished 로 본다"   # 공개된 문서에 0 건인 find 의 next 뒤에
UNKEPT = "받은 목록을 PC 에 못 남겼다({}) — 다음 판도 목록을 새로 받는다(1 분 남짓)"
EMPTY_LIST = ("사규 앱이 문서 목록을 빈 채로 냈다(맨 위 범주 {} 개 · 문서 0 건) — 받아 둔 목록은 안 바꿨다. 다음: 「그런 규정이 없다」로 답하지 않는다. "
              "조금 뒤 refresh 로 다시 받고, 또 비면 사람에게 사규 화면이 열리는지 보시라고 한다")
EMPTY_MENU = "범주 「{}」 가 빈 채로 왔다 — 이 목록에 0 건이어도 그 범주에 문서가 없다는 뜻이 아니다. 다음: refresh 로 다시 받는다"
COMING = "시행 예정"                # 시행일이 아직 안 온 문서의 줄에 다는 state
TREE_NONE = "「{}」에 걸리는 칸이 없다 — 다음: 경로 없이 tree 로 범주 이름을 본다"
NEXT_READ = "다음: 물음에 낱말이 있으면 --grep <낱말 …> 로 그 대목만 · 통째로는 more 의 --from 을 따라 끝까지 읽는다"
NEXT_CHANGES = " · 바뀐 자리는 --changes"   # 긴 본문의 첫 답에 바뀐 자리가 있으면 NEXT_READ 뒤에 붙는다
NEXT_HISTORY = "다음: 지난 판 본문은 --rev <판>, 그 개정의 전후대비는 --rev <판> --changes, 결재 경과는 --rev <판> --trail"
NO_TRAIL = "이 판에는 결재 경과가 없다(첫 판 · 옮겨 온 판은 비어 온다)"
NO_TOBE = "이 판에는 전후대비표가 없다(첫 판 · 옮겨 온 판은 비어 온다)"
CONTACT_ROLES = (("담당", "empcd", "hname"), ("검토", "reviewerCd", "reviewer"), ("승인", "approvalCd", "approval"))   # --contacts — (역할, 사번 칸, 이름 칸)
ROW_KEYS = ("processIdx", "processName", "enforcementDate", "hname", "deptnm", "version")
FIND_KEYS = ("processName", "path", "hname", "deptnm", "number")   # find 가 말을 견주는 칸 — number 는 표준번호(앱 검색도 번호를 받는다)
VIEW_FLAGS = (   # read 의 보기 칸 — (칸, args 의 이름, 안 서는 짝일 때 말 끝에 붙는 두루 쓰는 다음 길). 차례가 거름이 보는 차례다
    ("--history", "history", "다음: 따로 부른다"),
    ("--contacts", "contacts", "다음: 따로 부른다"),
    ("--trail", "trail", "다음: 따로 부른다"),
    ("--images", "images", "다음: 그림과 글자를 따로 부른다"),
    ("--changes", "changes", "다음: 따로 부른다"),
    ("--grep", "grep", "다음: 따로 부른다"),
    ("--from", "start", "다음: 따로 부른다"),
    ("--max", "max", "다음: 따로 부른다"),
    ("--rev", "rev", "다음: 따로 부른다"),
)
VIEW_PAIRS = {   # 함께 서는 짝과 그 뜻 — 여기 없는 두 칸은 함께 못 쓴다(거름과 --help 의 짝 표가 다 여기서)
    ("--trail", "--rev"): "그 개정의 결재 경과",
    ("--changes", "--grep"): "그 낱말이 든 바뀐 자리만",
    ("--changes", "--rev"): "그 개정의 전후대비표(줄마다 kind 가 변경 · 신설 · 삭제)",
    ("--grep", "--from"): "--from 은 찾기를 시작하는 자리",
    ("--grep", "--rev"): "그 지난 판의 본문에서",
    ("--from", "--max"): "--from 자리부터 --max 자까지",
    ("--from", "--rev"): "그 지난 판의 본문에서",
    ("--max", "--rev"): "그 지난 판의 본문에서",
}
CHANGES_NOT_TEXT = "바뀐 자리는 본문의 글자 자리가 아니다. 다음: 따로 부른다(낱말로 거르려면 --grep)"
PAIR_TAIL = {   # 한 짝에만 맞는 까닭 · 다음 길 — 안 서는 짝의 말 끝에 칸의 두루 쓰는 다음 길 대신 붙는다(짝의 차례는 안 가린다)
    ("--changes", "--from"): CHANGES_NOT_TEXT,
    ("--changes", "--max"): CHANGES_NOT_TEXT,
    ("--grep", "--max"): "대목은 답의 크기까지 다 온다. 다음: --max 를 빼고 부른다",
}
PAIR_WHY = {("--images", "--rev"): "--images 는 지금 판의 그림만 받는다 — 지난 판의 그림은 사규 화면의 개정이력에서 본다"}   # 짝마다 따로 드는 말 전체 — 안 서는 짝의 말을 통째로 바꾼다(짝의 차례는 안 가린다)
USED_DAYS = 30                 # search --used 에 날을 안 주면 보는 기간(일) — 화면 「최근 사용 표준」 이 처음 여는 기간과 같다


if str(EP_LOGIN_SCRIPTS) not in sys.path:
    sys.path.insert(0, str(EP_LOGIN_SCRIPTS))   # ``-I`` 로 돌면 어느 폴더도 ``sys.path`` 에 없다
import ep_command
from ep_command import DAY_SECONDS, EXIT_ARGS, Stop, load, size
from ep_session import squash  # noqa: E402 — 견주기 꼴: 빈칸 · 가운뎃점 · 괄호 · 대소문자를 안 본다
from data_root import data_home  # noqa: E402

OUT_BYTES = ep_command.OUT_BYTES   # 답 하나(JSON)의 크기 — 수가 사는 자리와 까닭은 형제 스킬 ep-login 의 ep_session


# 바뀐 자리의 글을 HTML 로 풀 표지 — 닫는 태그 · 주석 · 흔한 태그 · 속성을 든 태그. 하나도 없는 글의 「<」 는 부등호다
MARKUP = re.compile(r"</[a-z]|<!|<(?:p|br|div|span|b|i|u|s|font|table|tr|td|li|ul|ol|img|strong|em|sub|sup|hr)\s*/?>|<[a-z][^<>]*(?:=|\bhidden\b)[^<>]*>", re.I)


# ── 받아 둔 목록 ─────────────────────────────────────────────────────────
def index_path() -> pathlib.Path:
    """받아 둔 목록의 자리 — ``REGULATION_INDEX_DIR`` 가 이기고, 없으면 ``PAISETUP_DATA_ROOT`` 뿌리의 ``company-regulation``,
    그것도 없으면 홈 아래 ``INDEX_DIR``."""
    root = os.environ.get("REGULATION_INDEX_DIR", "").strip()
    if root:
        return pathlib.Path(root) / INDEX_FILE
    return data_home(DATA_ROOT_DIR, pathlib.Path.home() / INDEX_DIR) / INDEX_FILE


def path_of(row: dict) -> list:
    """앱 줄의 범주 칸(categoriName0..3) 가운데 빈 것을 뺀 경로."""
    return [row.get(f"categoriName{i}") for i in range(4) if row.get(f"categoriName{i}")]


def is_folder(row: dict) -> bool:
    """앱의 전체 목록에는 범주 자리 줄이 섞인다 — 제 이름이 제 층의 범주 이름과 같은 줄이다."""
    return row.get("processName") == row.get(f"categoriName{row.get('level', -1)}")


def with_number(out: dict, raw: dict) -> dict:
    """줄에 표준번호(txtIdx)와 인증서의 유효기간 끝(toDate)을 단다 — 있는 줄에만."""
    if raw.get("txtIdx"):
        out["number"] = raw["txtIdx"]
    if raw.get("toDate"):
        out["valid_to"] = raw["toDate"]
    return out


def row_of(raw: dict) -> dict:
    """앱의 전체 목록 줄 → 받아 둔 줄 — ``ROW_KEYS`` 칸 · 범주 경로 · 있으면 관련 이름 · 표준번호 · 유효기간 끝."""
    out = {k: raw.get(k) for k in ROW_KEYS}
    out["path"] = PATH_SEP.join(path_of(raw))
    if raw.get("relationName"):
        out["related"] = raw["relationName"]
    return with_number(out, raw)


def gone_of(raw: dict) -> dict:
    """폐지 문서의 줄 — 앱의 「최근 변경된 표준」(삭제) 줄을 받아 둔 줄의 꼴로. 경로는 그 줄의 구분 칸(type1 · 2 · 3)이고, 판은 폐지다."""
    out = {k: raw.get(k) for k in ROW_KEYS}
    out["version"] = GONE_REV
    out["path"] = PATH_SEP.join(raw.get(k) for k in ("type1", "type2", "type3") if raw.get(k))
    return with_number(out, raw)


def build_index(app) -> dict:
    """앱의 전체 목록(공개된 문서) — rows, 폐지된 문서 — gone. 전체 목록에는 폐지 문서가 안 든다(``references/SOURCES.md``). 문서가 하나도 안 오면
    Stop(도구)이다 — 남기면 며칠이고 0 건으로 답한다. 빈 채로 온 범주의 이름은 ``empty`` 에 든다."""
    menus = app.menus()
    rows, seen, empty = [], set(), []
    for m in menus:
        got = app.all_in(m["menuIdx"])
        if not got:
            empty.append(m["menuName"])
        for raw in got:
            if is_folder(raw) or raw.get("processIdx") in seen:
                continue
            seen.add(raw.get("processIdx"))
            rows.append(row_of(raw))
    if not rows:
        raise Stop(ep_command.EXIT_TOOL, "tool", EMPTY_LIST.format(len(menus)))
    gone = [gone_of(raw) for raw in app.changed(GONE_SINCE, date.today().strftime(APP_DATE), GONE_STATE)
            if raw.get("processIdx") not in seen]
    return {"format": INDEX_FORMAT, "stamp": time.time(), "menus": [m["menuName"] for m in menus], "rows": rows, "gone": gone,
            **({"empty": empty} if empty else {})}


def cached_index() -> dict | None:
    """INDEX_DAYS 안에 받은 같은 꼴의 목록 — 없거나 낡았거나 깨졌거나 문서가 하나도 없으면 None."""
    got = ep_command.kept(index_path(), INDEX_FORMAT, INDEX_DAYS)
    return got[0] if got and got[0].get("rows") and isinstance(got[0]["rows"], list) and isinstance(got[0].get("gone"), list) else None


def stamp_word(index: dict) -> str:
    """받아 둔 목록을 받은 시각 — 「YYYY-MM-DD HH:MM」."""
    return datetime.fromtimestamp(index["stamp"]).strftime("%Y-%m-%d %H:%M")


def under_path(rows: list, words: list) -> tuple[list, int]:
    """경로 말(「기초 > 작업표준 > 포항화성」)의 칸마다 그 깊이의 범주 이름에 든 줄과, 맞춘 깊이 수."""
    segs = [squash(s) for s in " ".join(words).split(">") if squash(s)]
    hit = [r for r in rows
           if len(r["path"].split(PATH_SEP)) >= len(segs)
           and all(seg in squash(part) for seg, part in zip(segs, r["path"].split(PATH_SEP)))]
    return hit, len(segs)


def under_category(rows: list, word: str | None) -> list:
    """범주 말(「작업표준」 · 「기초 > 작업표준」)이 경로의 어느 깊이에서든 이어진 칸들에 든 줄 — 칸마다 그 깊이 범주 이름의 일부면
    된다. 말이 없으면 줄 그대로."""
    segs = [squash(s) for s in (word or "").split(">") if squash(s)]
    if not segs:
        return rows

    def hit(row: dict) -> bool:
        parts = [squash(p) for p in row["path"].split(PATH_SEP)]
        return any(all(seg in parts[at + i] for i, seg in enumerate(segs)) for at in range(len(parts) - len(segs) + 1))

    return [r for r in rows if hit(r)]


def since_of(days: int) -> str:
    """시행일이 최근 days 일 안인가를 가르는 앱 꼴의 날 — 그날부터(그날 포함) 든다."""
    return (date.today() - timedelta(days=days)).strftime(APP_DATE)


def page(head: dict, rows: list, start: int, most: int) -> dict:
    """head 에 줄을 start 부터 most 줄 싣는다 — 답이 OUT_BYTES 를 넘으면 줄을 던다(``fit_rows``). 남으면 「다음」 을 단다. count 는 다 센 수다."""
    start = max(0, start)
    return ep_command.fit_rows({**head, "count": len(rows), "from": start}, "rows", rows, start, max(1, most),
                               lambda end: f"다음: --from {end} 로 이어 본다", OUT_BYTES)


# ── 본문 글자 ────────────────────────────────────────────────────────────
def reader():
    """형제 스킬 company-mail 의 ``visible`` — 본문 HTML 을 글자로 푸는 한 손. 사람 눈에 안 보이는 글(숨긴 요소 · 바탕색 글 · 스크립트 ·
    머리 · 폭 없는 문자)을 걷고 표를 한 행 한 줄로 낸다. 푸는 법과 줄의 꼴은 그 손의 머리말(「표 꼴의 줄」)이 든다."""
    return load("visible", MAIL_SCRIPTS)


def plain(fragment: str | None, numbered: bool = True) -> str:
    """앱의 HTML 조각 → 읽을 글자. ``numbered`` 가 거짓이면(바뀐 자리의 전 · 후) 그림이 번호 없는 [그림] 이다 — 거기 번호를 달면
    본문 그림의 번호로 읽힌다."""
    return reader().body(fragment, numbered=numbered).text


def change_text(said: str | None) -> str:
    """바뀐 자리 한쪽(전 · 후) → 읽을 글자. 앱은 이 칸을 HTML 이 아니라 글자로 낸다 — 태그가 없는 글이면 「<」 를 부등호로 남긴다. HTML 로 풀면
    「압력 <P1 이하이면 …」 의 뒤가 태그로 읽혀 말없이 사라진다."""
    said = said or ""
    return plain(said if MARKUP.search(said) else said.replace("<", "&lt;"), False)


def app_hand():
    """사규 앱의 손(``APP_HAND``) — 앱에 묻는 모듈 하나. 이 파일의 코드가 그 모듈을 찾는 길은 이 한 자리다."""
    return load(APP_HAND, HERE)


def save_images(app, idx: int, srcs: list[str]) -> list[dict]:
    """본문 그림을 형제 스킬 company-mail 의 ``body_images`` 로 받는다 — 묻는 것은 앱 손(``cbsop.App.image``)이 가린다."""
    images = load("body_images", MAIL_SCRIPTS)
    cbsop = app_hand()
    fetch = images.refusing(app.image, through=(cbsop.SessionExpired, cbsop.SessionMissing), refuse=(cbsop.AppError,))
    return images.save(srcs, fetch, pathlib.Path(tempfile.gettempdir()) / IMAGES_ROOT / str(idx))


def keys_of(words: list | None) -> list:
    """사람이 준 말 → 견주는 열쇠 — 낱말마다 ``squash`` 한 것 가운데 빈 것을 뺀다."""
    return [k for k in (squash(w) for w in words or []) if k]


def clip(text: str, most: int) -> str:
    """글을 ``most`` 자까지 자르고 잘렸으면 전체 길이를 단다."""
    return text if len(text) <= most else f"{text[:most]} …(잘림 · 전체 {len(text)} 자)"


def tobe_of(got: dict) -> list:
    """앱의 답에 든 바뀐 자리(전후대비)의 줄 — 없으면 빈 목록."""
    return got.get("searchTobe") or []


def changes_hit(got: dict, keys: list) -> list:
    """바뀐 자리 가운데 열쇠(하나라도)가 까닭 · 전 · 후 어디에 든 것 — 줄마다 why · before · after(한쪽 CHANGE_SIDE 자까지) · 있으면
    kind. 열쇠가 없으면 다."""
    rows = []
    for c in tobe_of(got):
        before, after = change_text(c.get("oldContent")), change_text(c.get("toContent"))
        if keys and not any(k in squash(f"{c.get('note') or ''}|{before}|{after}") for k in keys):
            continue
        one = {"why": c.get("note"), "before": clip(before, CHANGE_SIDE), "after": clip(after, CHANGE_SIDE)}
        if c.get("tobeGubunNm"):                         # 판마다의 전후대비표는 구분(변경 · 신설 · 삭제)을 든다
            one["kind"] = c["tobeGubunNm"]
        rows.append(one)
    return rows


def packed(rows: list, room: int) -> tuple[list, int]:
    """줄을 차례로 room 바이트 안에 드는 데까지 싣는다 — (실은 줄, 못 실은 수). 첫 줄은 늘 싣고, 하나가 안 들면 그 뒤는 다 센다."""
    out, used, left = [], 0, 0
    for one in rows:
        if left or (out and used + size(one) > room):
            left += 1
            continue
        used += size(one)
        out.append(one)
    return out, left


def changes_said(filtered: bool, hit: int, left: int) -> dict:
    """바뀐 자리 답의 말 — 낱말로 걸러 0 건이면 next, 못 실은 것이 있으면 changes_more."""
    said = {}
    if filtered and not hit:
        said["next"] = NO_CHANGE_HIT
    if left:
        said["changes_more"] = CHANGES_LEFT.format(left)
    return said


def with_changes(out: dict, got: dict, room: int, words: list | None = None) -> None:
    """바뀐 자리를 답 out 에 싣는다 — 낱말로 거른다 → room 바이트 안에 싣는다 → 센 수를 말로 단다. 덜어 내기 전에 거른다."""
    rows = changes_hit(got, keys_of(words))
    changes, left = packed(rows, room)
    if words:
        out.update(grep=words, count=len(rows))
    if changes:
        out["changes"] = changes
    out.update(changes_said(bool(words), len(rows), left))


def more_text(end: int) -> str:
    """본문이 남은 답의 ``more`` — 이어 읽을 자리 end 를 든 말."""
    return f"다음: --from {end} 로 이어 읽는다"


def lines_of(body: str) -> list[tuple[int, str]]:
    """본문의 빈 줄 아닌 줄마다 (그 줄이 시작하는 글자 자리, 줄)."""
    out, at = [], 0
    for line in body.split("\n"):
        if line:
            out.append((at, line))
        at += len(line) + 1
    return out


def hit_lines(lines: list, keys: list, start: int) -> list:
    """열쇠(하나라도)가 든 줄의 차례 번호 — 글자 자리 start 부터의 줄만."""
    return [i for i, (at, line) in enumerate(lines) if at >= start and any(k in squash(line) for k in keys)]


def widened(lines: list, i: int) -> tuple[int, int]:
    """걸린 줄 i 의 대목 — (첫 줄, 끝 줄). 앞뒤로 GREP_AROUND 줄까지, 이웃 글자 합이 GREP_AROUND_CHARS 안인 짧은 줄만 붙인다."""
    first, last = i, i
    room = GREP_AROUND_CHARS
    while first > 0 and i - first < GREP_AROUND and len(lines[first - 1][1]) <= room:
        first -= 1
        room -= len(lines[first][1])
    room = GREP_AROUND_CHARS
    while last < len(lines) - 1 and last - i < GREP_AROUND and len(lines[last + 1][1]) <= room:
        last += 1
        room -= len(lines[last][1])
    return first, last


def table_top(lines: list, i: int, first: int, table_sep: str) -> int | None:
    """걸린 줄 i 가 표의 행이면 그 표의 첫 행 — 대목 안에 이미 들었거나 표의 행이 아니면 None. 한 표의 행은 줄이 바로 이어진다 — 사이에 빈 줄이
    있으면 다른 표다."""
    if table_sep not in lines[i][1]:
        return None
    top = i
    while top > 0 and table_sep in lines[top - 1][1] and lines[top - 1][0] + len(lines[top - 1][1]) + 1 == lines[top][0]:
        top -= 1
    top = top if top < first else None
    return top


def passages(lines: list, hits: list, table_sep: str) -> list:
    """걸린 줄마다 대목을 지어 겹치거나 맞닿은 것을 잇는다 — [첫 줄, 끝 줄, 표의 첫 행(없으면 None), 걸린 첫 줄]의 목록."""
    spans: list[list] = []
    for i in hits:
        first, last = widened(lines, i)
        top = table_top(lines, i, first, table_sep)
        if spans and first <= spans[-1][1] + 1:
            spans[-1][1] = last
        else:
            spans.append([first, last, top, i])
    return spans


def fit_passages(out: dict, lines: list, spans: list) -> int | None:
    """대목을 차례로 out 의 hits 에 싣되 답이 OUT_BYTES 를 넘으면 멈춘다(첫 대목은 늘) — 못 실은 첫 대목의 걸린 줄 글자 자리, 다 실었으면 None."""
    for first, last, top, hit in spans:
        text = "\n".join(line for _, line in lines[first:last + 1])
        out["hits"].append({"at": lines[first][0], "text": text if top is None else f"{lines[top][1]}\n…\n{text}"})
        if len(out["hits"]) > 1 and size(out) > OUT_BYTES:
            out["hits"].pop()
            return lines[hit][0]
    return None


def grep_said(words: list, left_at: int | None, found: bool) -> dict:
    """대목 답의 말 — 못 실은 대목이 있으면 그 자리로 잇는 more, 하나도 안 걸렸으면 next."""
    said = {}
    if left_at is not None:
        said["more"] = GREP_MORE.format(" ".join(words), left_at)
    if not found:
        said["next"] = GREP_NONE
    return said


def grep(head: dict, body: str, words: list, start: int) -> dict:
    """대목 보기 — 낱말이 든 줄을 찾는다 → 짧은 이웃 줄 · 표의 첫 행과 함께 대목으로 묶는다 → 답의 크기 안에 싣는다 → 남은 것을 말로."""
    lines = lines_of(body)
    table_sep = reader().TABLE_SEP                      # 표의 행인가는 본문을 푼 손이 칸을 가른 그 글자로 가린다
    hits = hit_lines(lines, keys_of(words), start)
    out = {**head, "grep": words, "count": len(hits), "hits": []}
    left_at = fit_passages(out, lines, passages(lines, hits, table_sep))
    out.update(grep_said(words, left_at, bool(hits)))
    return out


# ── 명령 ────────────────────────────────────────────────────────────────
def wants_fresh(args) -> bool:
    """최근 시행을 묻는 판인가 — 받아 둔 뒤에 시행된 것을 놓치지 않게 RECENT_FRESH_DAYS 안의 목록만 쓴다."""
    return args.command in FRESH_ONLY or (args.command == "find" and args.days is not None)


def usable_index(args) -> dict | None:
    """이 명령이 그대로 쓸 받아 둔 목록 — refresh 는 늘 없고, 최근 시행을 묻는 판(``wants_fresh``)은 RECENT_FRESH_DAYS 안에 받은 것만."""
    got = None if args.command == "refresh" else cached_index()
    if got is not None and wants_fresh(args) and time.time() - got["stamp"] >= RECENT_FRESH_DAYS * DAY_SECONDS:
        return None
    return got


def find_refusal(args) -> str:
    """find 가 거르기를 하나도 안 받았으면 그 까닭 — 서면 빈 글자. 목록을 새로 받기 전에 가린다."""
    if keys_of(args.words) or squash(args.inside) or args.days is not None or args.abolished:
        return ""
    return "find 는 말 · --in · --days · --abolished 가운데 하나는 받는다 — 다음: 구조는 tree, 최근 시행은 recent 로 본다"


def pool(index: dict, args) -> list:
    """find · recent 가 거르는 줄 — --abolished 면 폐지 문서, 아니면 공개된 문서."""
    return index["gone"] if args.abolished else index["rows"]


def find(head: dict, index: dict, args) -> dict:
    """find 명령 — 받아 둔 목록을 말 × 범주(어느 깊이든) × 기간으로 거른다 → 차례를 세운다 → 쪽으로 넘긴다. 0 건이면 ``next`` 가 무엇을
    찾았고 무엇을 풀어 볼지(같은 조건에 걸리는 폐지 문서 수까지)를 든다."""
    rows, gone = pool(index, args), None if args.abolished else index["gone"]
    keys = keys_of(args.words)
    since = None if args.days is None else since_of(args.days)
    hit = ordered(matched(rows, args, keys, since), keys, since is not None)
    out = page(head if since is None else {**head, "since": since}, with_coming(hit, args.abolished), args.start, args.most)
    if not hit:
        out["next"] = find_hint(args, keys, since, category_state(rows, args.inside), gone_left(gone, args, keys, since), True)
    return out


def matched(rows: list, args, keys: list, since: str | None) -> list:
    """find · recent 의 거르기 — 범주(어느 깊이든) × 시행일 since 부터 × 말이 다 든 줄. 받은 차례 그대로 — 차례는 부르는 쪽이 정한다."""
    scoped = under_category(rows, args.inside)
    if since is not None:
        scoped = [r for r in scoped if (r["enforcementDate"] or "") >= since]
    return [r for r in scoped if all(k in squash("|".join(str(r.get(c) or "") for c in FIND_KEYS)) for k in keys)]


def with_coming(rows: list, abolished: bool) -> list:
    """시행일이 아직 안 온 문서의 줄에 ``state``(시행 예정)를 단다 — 「요즘 바뀐 것」 에 예고가 이미 시행된 것처럼 섞이지 않게. 폐지 문서의 날은
    시행일이 아니라 안 본다."""
    today = date.today().strftime(APP_DATE)
    return rows if abolished else [{**r, "state": COMING} if (r["enforcementDate"] or "") > today else r for r in rows]


def newest_first(rows: list) -> list:
    """줄을 시행일이 새것부터 — 같은 날은 받은 차례 그대로."""
    return sorted(rows, key=lambda r: r["enforcementDate"] or "", reverse=True)


def ordered(hit: list, keys: list, by_date: bool) -> list:
    """find 답의 차례 — 기간을 주었으면 새 시행일부터, 아니면 제목에 말이 다 든 것부터 경로 · 이름 차례."""
    if by_date:
        return newest_first(hit)
    return sorted(hit, key=lambda r: (not all(k in squash(r["processName"]) for k in keys), r["path"], r["processName"]))


def gone_left(gone: list | None, args, keys: list, since: str | None) -> int:
    """같은 거르기에 걸리는 폐지 문서 수 — 폐지 문서를 따로 안 견주는 find --abolished 는 gone 이 None 이라 0, 폐지 문서가 없어도 0."""
    return len(matched(gone, args, keys, since)) if gone else 0


def category_state(rows: list, word: str | None) -> bool | None:
    """범주 말의 상태 — 말이 없으면 None, 있으면 그 범주 아래 줄이 목록에 있나."""
    return bool(under_category(rows, word)) if squash(word) else None


def find_hint(args, keys: list, since: str | None, category: bool | None, gone: int, days_optional: bool) -> str:
    """0 건인 find · recent 의 ``next`` — 무엇으로 찾았나와, 거르기마다 풀어 볼 길. recent 는 말이 없다(``keys`` 가 빈다). ``category`` 는
    ``category_state``, ``gone`` 은 같은 조건에 걸리는 폐지 문서 수, ``days_optional`` 은 기간을 빼고 찾을 수 있는 명령인가(find)."""
    searched, tries = [], []
    if keys:
        searched.append(f"말 「{' '.join(args.words)}」(표준명 · 경로 · 담당 · 부서)")
    if category is not None:
        searched.append(f"범주 「{args.inside}」 아래(어느 깊이든)")
        tries.append("--in 을 빼고 모든 범주에서 찾는다" if category
                     else f"범주 「{args.inside}」 에 걸리는 칸이 목록에 없다 — tree 로 범주 이름을 보고 고친다")
    if since:
        searched.append(f"시행일 {since} 이후")
        tries.append("--days 를 늘리거나 빼고 찾는다" if days_optional else "--days 를 늘려 찾는다")
    if keys:
        tries.append("말을 짧게 · 다른 말로 바꾼다(「해외 출장 숙박비」 → 「출장」) · 그래도 없으면 search <말> --body 로 앱이 본문까지 찾는다")
    said = f"0 건 — 받아 둔 목록에서 찾은 조건: {' × '.join(searched)}. 다음: {' · '.join(tries)}"
    return said + (GONE_HINT.format(gone) if gone else "")


def need_index(app, got: dict | None) -> tuple[dict, bool, str]:
    """(목록, 방금 받았나, 받은 목록을 PC 에 못 남긴 까닭) — ``got`` 은 이 명령이 그대로 쓸 받아 둔 목록(``usable_index`` · 없으면 None 이라
    앱에서 받는다). 못 남겨도 받은 목록으로 답한다. 다음 판이 다시 받을 뿐이다."""
    if got is not None:
        return got, False, ""
    fresh = build_index(app)
    return fresh, True, ep_command.keep(index_path(), fresh)


def views_on(args) -> list:
    """read 에 준 보기 칸 — 짝의 표(``VIEW_FLAGS``) 차례로. 켜지 않은 칸은 argparse 의 기본값(None · False)이다."""
    return [flag for flag, name, _ in VIEW_FLAGS if getattr(args, name) is not None and getattr(args, name) is not False]


def stands(one: str, other: str) -> bool:
    """두 보기 칸이 함께 서나 — 짝의 표(``VIEW_PAIRS``)에 든 짝만 선다."""
    return (one, other) in VIEW_PAIRS or (other, one) in VIEW_PAIRS


def partners(flag: str) -> list:
    """보기 칸 하나와 함께 서는 칸 — ``VIEW_FLAGS`` 차례로."""
    return [other for other, _, _ in VIEW_FLAGS if other != flag and stands(flag, other)]


def view_refusal(args) -> str:
    """read 의 보기 칸이 함께 설 수 없으면 그 까닭 — 서면 빈 글자. 안 먹는 칸을 말없이 버리면 물음에 걸린 자리가 빠진 답이 「됐다」로 나간다.
    준 칸을 ``VIEW_FLAGS`` 차례로 보아, 짝이 아닌 칸과 함께 받은 첫 칸의 말을 낸다 — 짝마다의 말(``PAIR_WHY``)이 있으면 그 말, 없으면
    짝마다의 까닭(``PAIR_TAIL``)이나 칸의 두루 쓰는 다음 길을 붙인 말."""
    on = views_on(args)
    for flag in on:
        bad = [other for other in on if other != flag and not stands(flag, other)]
        if bad:
            return pair_value(PAIR_WHY, flag, bad) or pair_said(flag, bad, partners(flag),
                                                               pair_value(PAIR_TAIL, flag, bad) or flag_tail(flag))
    return ""


def pair_value(table: dict, flag: str, bad: list) -> str | None:
    """짝마다의 표에서 flag 와 안 서는 칸들 가운데 처음 걸린 짝의 값 — 짝의 두 칸 차례는 안 가린다. 걸린 짝이 없으면 None."""
    return next((table.get((flag, other)) or table[(other, flag)] for other in bad
                 if (flag, other) in table or (other, flag) in table), None)


def flag_tail(flag: str) -> str:
    """보기 칸의 두루 쓰는 다음 길(``VIEW_FLAGS`` 의 셋째 칸)."""
    return next(tail for one, _, tail in VIEW_FLAGS if one == flag)


def pair_said(flag: str, bad: list, mates: list, tail: str) -> str:
    """안 서는 짝의 말 — 함께 못 쓰는 칸 · 그 칸의 짝 · 끝에 붙는 까닭 · 다음 길."""
    return f"함께 못 쓰는 칸 — {flag} · {' · '.join(bad)}. {flag} 의 짝: {' · '.join(mates) or '없다(혼자만 든다)'}. {tail}"


def pairs_help() -> str:
    """read --help 의 「함께 서는 짝」 — 보기 칸마다 함께 줄 수 있는 칸과, 짝마다의 뜻(짝의 표에서)."""
    rows = [f"  {flag:11}{' · '.join(partners(flag)) or '혼자만'}" for flag, _, _ in VIEW_FLAGS]
    means = [f"  {one + ' · ' + other:21}{what}" for (one, other), what in VIEW_PAIRS.items()]
    return ("함께 서는 짝 — 보기 칸마다 함께 줄 수 있는 칸이다. 안 서는 짝은 세션 전에 종료 2 다\n" + "\n".join(rows)
            + "\n짝의 뜻\n" + "\n".join(means))


def search_refusal(args) -> str:
    """search 의 칸이 함께 설 수 없으면 그 까닭 — 내 목록(--used · --access)은 말 · 찾는 칸을 안 받고, 찾기는 말을 받는다."""
    lists = [f for f, on in (("--used", args.used is not None), ("--access", bool(args.access))) if on]
    if lists:
        if len(lists) > 1 or args.words or args.body or args.owner or args.files or args.inside:
            return f"{lists[0]} 는 말 · --body · --owner · --files · --in 과 함께 못 쓴다 — 내 목록은 화면의 표 그대로다. 다음: 따로 부른다"
        return ""
    if not keys_of(args.words):
        return "search 는 말을 받는다 — 다음: search <말>, 내 목록은 --used · --access <등급>"
    return ""


def opened(app, idx: int) -> tuple[dict, dict]:
    """(앱의 답, 그 문서의 메타) — 사람의 화면이 그 문서를 열 때만. 앱의 JSON 길은 화면이 막는 등급 문서의 본문도 내주므로(``references/SOURCES.md``
    「등급 문서」), 등급이 「일반」이 아니거나 등급을 못 읽은 문서는 화면의 문서 창에 먼저 묻고(``cbsop.App.screen_allows``) 막으면
    본문 · 바뀐 자리 · 지난 판 · 첨부를 하나도 안 내고 멈춘다. 본문 글자를 내는 손가락은 다 이 길로 문서를 연다."""
    got = app.info(idx)
    info = (got.get("ProcessInfo") or [None])[0]
    if not info:
        raise Stop(EXIT_ARGS, "args", f"문서 {idx} 가 없다 — 다음: find · search 로 processIdx 를 찾는다")
    grade = info.get("securityGradeName")
    if grade != app_hand().OPEN_GRADE and not app.screen_allows(idx):
        raise Stop(EXIT_ARGS, "denied", f"「{info.get('processName')}」({grade or '등급 모름'})은 쓰는 사람의 사규 화면에서 권한이 없어 열리지 "
                                        "않는다 — 본문 · 바뀐 자리 · 지난 판 · 첨부를 안 낸다. 다음: 다른 길(문서함 · 메일 첨부 · 검색)로 본문을 찾지 않는다 — 사람에게 그렇다고 말하고, 사규 화면에서 그 문서를 "
                                        "열어 [권한신청]을 하시도록 권한다(이름 · 경로는 find 의 줄로 대 준다)")
    return got, info


def revision(app, idx: int, rev: str) -> dict:
    """개정이력의 한 판 — 판 이름(「13」 · 「폐지」)이 꼭 같은 줄. 없으면 있는 판을 대며 종료 2."""
    hist = app.history(idx)
    for one in hist:
        if str(one.get("version")) == rev:
            return one
    raise Stop(EXIT_ARGS, "args", f"문서 {idx} 에 판 「{rev}」 이 없다 — 있는 판: {' · '.join(str(h.get('version')) for h in hist) or '없음'}. "
                                  "다음: read <번호> --history 로 판을 본다")


def history_rows(hist: list) -> list:
    """화면 「개정이력」 의 줄 — 새 판부터. summary 는 주요 개정 내용(없으면 개정 내용)이다."""
    return [{"rev": h.get("version"), "enforced": h.get("enforcementDate"), "summary": h.get("mainContent") or h.get("revisedContent"),
             "hname": h.get("hname"), "by": h.get("reHname")} for h in hist]


def trail_rows(rows: list) -> list:
    """한 개정의 결재 경과 — 걸음마다 때 · 걸음 · 올린 사람 · 받은 사람 · 의견."""
    return [{"at": t.get("apRegDate"), "step": t.get("codeName"), "from": t.get("reHname"), "to": t.get("apHname"),
             "opinion": t.get("opinion") or None} for t in rows]


def card(role: str, got: dict | None, name: str | None) -> dict:
    """화면에서 이름을 누르면 뜨는 사람 창 — 퇴사자는 창이 비어 이름만 낸다."""
    if not got:
        return {"role": role, "name": name, "note": "사람 창이 비었다(퇴사자 · 사번 없음)"}
    return {"role": role, "name": got.get("hname"), "dept": got.get("deptcdDisp"), "grade": got.get("jikwicdDisp"),
            "title": got.get("jikckcdDisp"), "duty": got.get("responsibility"), "office": got.get("officePhone"),
            "mobile": got.get("handpon"), "email": got.get("email")}


def head_of(info: dict) -> dict:
    """보기마다 답의 맨 앞 — 문서 번호와 이름."""
    return {"processIdx": info.get("processIdx"), "name": info.get("processName")}


def history_view(app, idx: int, head: dict, info: dict) -> dict:
    """--history 보기 — 지금 판 · 등급과 개정이력의 줄, 지난 판으로 가는 길."""
    return {**head, "rev": info.get("version"), "security": info.get("securityGradeName"), "history": history_rows(app.history(idx)),
            "next": NEXT_HISTORY}


def contacts_view(app, head: dict, info: dict) -> dict:
    """--contacts 보기 — 담당 · 검토 · 승인 가운데 사번이나 이름이 있는 사람마다 사람 창."""
    return {**head, "contacts": [card(role, app.person(info[code]) if info.get(code) else None, info.get(name))
                                 for role, code, name in CONTACT_ROLES if info.get(code) or info.get(name)]}


def trail_view(app, head: dict, info: dict, one: dict | None) -> dict:
    """--trail 보기 — 고른 판(없으면 지금 판)의 결재 경과. 비었으면 그렇다는 note."""
    work = one.get("workIdx") if one else info.get("workIdx")
    out = {**head, "rev": one.get("version") if one else info.get("version"), "trail": trail_rows(app.trail(work)) if work else []}
    if not out["trail"]:
        out["note"] = NO_TRAIL
    return out


def edition(app, got: dict, info: dict, one: dict | None, changes: bool) -> tuple[dict, dict | None]:
    """판 고르기 — (바뀐 자리를 든 앱의 답, 본문을 든 줄). 지금 판이면 받은 그대로, 지난 판이면 바뀐 자리는 그 개정의 전후대비표로,
    본문은 그 판의 것으로 바꾼다. 지난 판의 바뀐 자리만 묻는 판은 본문이 없다(None)."""
    if one is None:
        return got, info
    if changes:
        return {"searchTobe": app.tobe(one["workIdx"]) if one.get("workIdx") else []}, None
    return got, (app.past(one["processHisIdx"]).get("ProcessHisInfo") or [None])[0] or {}


def page_of(src: dict | None):
    """본문을 든 줄 → 본문을 푼 꼴(``visible`` 의 글자 · 그림 주소 · 숨긴 덩이 수). 본문이 없는 판은 None."""
    return None if src is None else reader().body(src.get("content"))


def brief_of(head: dict, info: dict, one: dict | None, page_) -> dict:
    """본문 쪽 보기의 머리 — 고른 판 · 그 시행일 · 등급에, 본문이 있으면 글자 수 · 그림 수 · 링크 수 · 숨긴 덩이 수, 지난 판이면 지금 판."""
    brief = {**head, "rev": one.get("version") if one else info.get("version"),
             "enforced": one.get("enforcementDate") if one else info.get("enforcementDate"),
             "security": info.get("securityGradeName")}
    if page_:
        brief["length"] = len(page_.text)
    if one is not None:
        brief["current_rev"] = info.get("version")
    if page_ and page_.images:
        brief["images_count"] = len(page_.images)
    if page_ and page_.links:
        brief["links_count"] = len(page_.links)
    if page_ and page_.hidden:
        brief["hidden"] = page_.hidden
    return brief


def start_of(args) -> int:
    """본문을 읽거나 찾기 시작하는 글자 자리 — --from, 없거나 음수면 0."""
    return max(0, args.start or 0)


def read_most(args) -> int:
    """본문을 읽는 판이 한 번에 싣는 글자 수의 위 — --max, 없으면 READ_MAX."""
    return READ_MAX if args.max is None else max(1, args.max)


def images_view(app, idx: int, brief: dict, page_) -> dict:
    """--images 보기 — 본문 그림을 받아 둔 파일의 줄."""
    return {**brief, "images": save_images(app, idx, list(page_.images)) if page_.images else []}


def changes_view(brief: dict, got: dict, one: dict | None, words: list | None) -> dict:
    """--changes 보기 — 바뀐 자리를 답의 크기 안에서(낱말을 주면 그 낱말이 든 자리만). 지난 판에 전후대비표가 없으면 그렇다는 note."""
    out = dict(brief)
    with_changes(out, got, OUT_BYTES - size(brief) - CHANGES_SLACK, words)
    if one is not None and not tobe_of(got):
        out["note"] = NO_TOBE
    return out


def continue_view(brief: dict, body: str, args) -> dict:
    """이어 읽기 보기 — 본문을 --from 자리부터 --max 와 답의 크기 안에서."""
    out = {**brief, "from": start_of(args)}
    ep_command.fit_text(out, "text", body, out["from"], read_most(args), more_text, OUT_BYTES)
    return out


def meta_of(info: dict) -> dict:
    """첫 답의 메타 — 경로 · 다음 검토일 · 담당 · 검토 · 승인 · 마지막 개정, 있으면 표준번호 · 인증서의 유효기간."""
    out = {"path": info.get("processPath"), "next_review": info.get("examineDate"),
           "hname": info.get("hname"), "deptnm": info.get("deptnm"), "reviewer": info.get("reviewer"),
           "approver": info.get("approval"), "last_change": info.get("mainContent")}
    if info.get("txtIdx"):
        out["number"] = info["txtIdx"]
    if info.get("fromDate") or info.get("toDate"):       # 인증서 — 화면은 시행일 자리에 유효기간을 적는다
        out["valid"] = f"{info.get('fromDate') or ''} ~ {info.get('toDate') or ''}"
    return out


def related_of(app, idx: int) -> list:
    """화면 「관련표준」 의 줄 — 줄마다 processIdx · name · menu · deptnm."""
    return [{"processIdx": r.get("processIdx"), "name": r.get("processName"), "menu": r.get("menuName"), "deptnm": r.get("reDeptnm")}
            for r in app.related(idx) if isinstance(r, dict)]


def files_of(got: dict) -> list:
    """앱의 답에 든 첨부 파일 이름."""
    return [f.get("fileName") or f.get("orgFileName") for f in got.get("searchProcessFileList") or [] if isinstance(f, dict)]


def long_next(got: dict) -> dict:
    """긴 본문의 첫 답에 붙는 것 — 바뀐 자리가 있으면 그 수와, 읽는 길."""
    changed = len(tobe_of(got))
    return {**({"changes_count": changed} if changed else {}), "next": NEXT_READ + (NEXT_CHANGES if changed else "")}


def first_view(app, args, brief: dict, info: dict, got: dict, body: str) -> dict:
    """첫 답 보기 — 메타 → 관련 → 첨부 → 짧은 본문이면 바뀐 자리 · 긴 본문이면 읽는 길 → 본문 앞머리."""
    out = {**brief, **meta_of(info)}
    related = related_of(app, args.idx)
    if related:
        out["related"] = related
    files = files_of(got)
    if files:
        out["files"] = files
    if len(body) > READ_FIRST:
        out.update(long_next(got))
    else:
        with_changes(out, got, CHANGES_BYTES)
    out["from"] = 0
    ep_command.fit_text(out, "text", body, 0, min(read_most(args), READ_FIRST if args.max is None else READ_MAX), more_text, OUT_BYTES)
    return out


def read(app, args) -> dict:
    """read 명령 — 문서를 연다 → 판을 고른다 → 보기 하나로 답한다. 화면이 막는 등급 문서면 여는 자리(``opened``)에서 멈춘다."""
    got, info = opened(app, args.idx)
    head = head_of(info)
    if args.history:
        return history_view(app, args.idx, head, info)
    if args.contacts:
        return contacts_view(app, head, info)
    one = revision(app, args.idx, args.rev) if args.rev is not None else None
    if args.trail:
        return trail_view(app, head, info, one)
    got, src = edition(app, got, info, one, args.changes)
    page_ = page_of(src)
    body = page_.text if page_ else ""
    brief = brief_of(head, info, one, page_)
    if args.images:
        return images_view(app, args.idx, brief, page_)
    if args.changes:                                     # --grep 을 주면 그 낱말이 든 바뀐 자리만
        return changes_view(brief, got, one, args.grep)
    if args.grep:
        return grep(brief, body, args.grep, start_of(args))
    if args.start is not None or one is not None:        # 본문을 짚은 자리부터 · 지난 판 — 지금 판의 메타는 되풀이하지 않는다
        return continue_view(brief, body, args)
    return first_view(app, args, brief, info, got, body)


def index_head(index: dict, fresh: bool, unkept: str, args) -> dict:
    """목록 명령의 답 머리 — 받은 때 · 방금 받았나 · 전체 수, 폐지 문서를 거르는 판이면 그 수, 빈 채로 온 범주가 있거나 목록을 못 남겼으면 그 말."""
    head = {"index_at": stamp_word(index), "fresh": fresh, "total": len(index["rows"])}
    if args.command != "tree" and getattr(args, "abolished", False):
        head["abolished"] = len(index["gone"])        # 거른 것이 폐지 문서다 — total 은 공개된 문서의 수 그대로
    notes = [EMPTY_MENU.format(" · ".join(index["empty"]))] if index.get("empty") else []
    notes += [UNKEPT.format(unkept)] if unkept else []
    if notes:
        head["index_note"] = " / ".join(notes)
    return head


def branches(hit: list, depth: int) -> tuple[dict, list]:
    """(경로의 depth 칸 아래 나무 — 칸마다 count · under, 경로가 맨 아래 칸에 닿은 줄 — 이름순)."""
    nodes: dict = {}
    leaf = []
    for r in hit:
        parts = r["path"].split(PATH_SEP)[depth:]
        if not parts:
            leaf.append(r)
            continue
        node = nodes
        for p in parts:
            node = node.setdefault(p, {"count": 0, "under": {}})
            node["count"] += 1
            node = node["under"]
    leaf.sort(key=lambda r: r["processName"])
    return nodes, leaf


def tree(head: dict, index: dict, args) -> dict:
    """tree 명령 — 경로로 거른다 → 그 아래 나무를 짓는다 → 맨 아래 칸에 닿았으면 그 칸의 문서를 쪽으로 넘긴다."""
    hit, depth = under_path(index["rows"], args.inside)
    if not hit:
        raise Stop(EXIT_ARGS, "args", TREE_NONE.format(" ".join(args.inside)))
    nodes, leaf = branches(hit, depth)
    out = {**head, "paths": sorted({r["path"] for r in hit})[:MOST_FIND]} if depth else {**head}
    if nodes:
        out["tree"] = nodes
    if leaf:                                           # 경로가 맨 아래 칸에 닿았다 — 그 칸의 문서를 넘겨 본다
        return page(out, leaf, args.start, args.most)
    return out


def recent(head: dict, index: dict, args) -> dict:
    """recent 명령 — 범주 안에서 시행일이 최근 N 일 안인 줄을 새 시행일부터 낸다. 0 건이면 ``next``."""
    since = since_of(args.days)
    rows = pool(index, args)
    hit = newest_first(matched(rows, args, [], since))
    out = page({**head, "since": since}, with_coming(hit, args.abolished), args.start, args.most)
    if not hit:
        out["next"] = find_hint(args, [], since, category_state(rows, args.inside), 0, False)
    return out


def refresh(head: dict, index: dict, args) -> dict:
    """refresh 명령 — 방금 받은 목록의 머리에 맨 위 범주와 폐지 문서 수를 단다."""
    return {**head, "menus": index["menus"], "abolished": len(index["gone"])}


def search_fields(args) -> list:
    """search 가 앱에 묻는 칸 — 표준명에 --body 본문 · --owner 담당 · 부서 · --files 첨부 이름을 더한다."""
    return (["subject"] + (["content"] if args.body else []) + (["user_name", "team_name"] if args.owner else [])
            + (["file_name"] if args.files else []))


def search_rows(got: dict) -> list:
    """앱의 통합 검색 답 → 답의 줄 — 범주마다의 결과 칸(``SEARCH_HIT_PREFIX``)을 칸 이름 차례로 잇는다."""
    hits = []
    for key, value in sorted(got.items()):
        if key.startswith(SEARCH_HIT_PREFIX) and isinstance(value, list):
            for x in value:
                hits.append({"processIdx": x.get("processIdx"), "processName": x.get("processName"),
                             "path": x.get("processPath"), "enforcementDate": x.get("enforcementDate"),
                             "hname": x.get("hname"), "deptnm": x.get("deptnm")})
    return hits


def search(app, args) -> dict:
    """search 명령 — 내 목록이면 그 목록, 아니면 칸 고르기 → 범주 → 앱 묻기 → 줄 모으기."""
    if args.access:
        return access_list(app, args)
    if args.used is not None:
        return used_list(app, args)
    fields = search_fields(args)
    menu = top_menu(app, args.inside) if args.inside else None
    got = app.search(" ".join(args.words), ",".join(fields), menu["menuIdx"] if menu else "")
    hits = search_rows(got)
    out = page({"fields": fields, **({"in": menu["menuName"]} if menu else {})}, hits, args.start, args.most)
    out["count"] = got.get("searchListCnt", len(hits))
    if not hits and args.start == 0:
        out["next"] = SEARCH_NONE.format(body="" if args.body else " · --body 로 본문까지 보고")
    return out


def top_menu(app, word: str) -> dict:
    """search --in 의 범주 — 앱의 통합 검색은 맨 위 범주 하나(menuId)로만 좁힌다. 말이 꼭 한 범주 이름에 들어야 선다."""
    menus = app.menus()
    hit = [m for m in menus if squash(word) in squash(m.get("menuName"))]
    if len(hit) != 1:
        raise Stop(EXIT_ARGS, "args", f"search --in 「{word}」 이 맨 위 범주 하나에 안 선다({len(hit)} 곳) — 앱 검색은 맨 위 범주로만 좁힌다: "
                                      f"{' · '.join(m['menuName'] for m in menus)}. 깊은 범주는 find --in 으로 본다")
    return hit[0]


def grade_of(grades: dict, word: str) -> str:
    """--access 의 등급 이름 → 앱의 등급 코드. 표에 없는 이름이면 Stop(인자) — 표는 앱 손의 것이라 세션 없이 가린다(main 이 먼저 부른다)."""
    code = next((v for k, v in grades.items() if squash(k) == squash(word)), None)
    if code is None:
        raise Stop(EXIT_ARGS, "args", f"등급 「{word}」 이 없다 — 다음: {' · '.join(grades)} 가운데 하나")
    return code


def mine_row(x: dict) -> dict:
    """내 목록(최근 사용 · 접근 가능)의 앱 줄 → 답의 줄. 최근 사용 줄은 시행일을 reRegDate 에 들고(SOURCES.md), 등급 이름은 securityGradeN 이다."""
    out = {"processIdx": x.get("processIdx"), "processName": x.get("processName"),
           "path": PATH_SEP.join(x.get(k) for k in ("menuName1", "menuName2", "menuName3") if x.get(k)),
           "hname": x.get("hname"), "deptnm": x.get("reDeptnm") or x.get("deptnm")}
    for key, raw in (("number", "txtIdx"), ("enforcementDate", "enforcementDate"), ("enforcementDate", "reRegDate"),
                     ("security", "securityGradeN"), ("state", "stateNm")):
        if x.get(raw) and key not in out:
            out[key] = x[raw]
    return out


def access_list(app, args) -> dict:
    """search --access — 화면 「접근 가능한 표준」 의 그 등급 문서를 경로 · 이름 차례로."""
    rows = [mine_row(x) for x in app.access(grade_of(app.GRADES, args.access))]
    rows.sort(key=lambda r: (r["path"], r["processName"] or ""))
    return page({"access": args.access, "range": "읽기"}, rows, args.start, args.most)


def used_list(app, args) -> dict:
    """search --used — 화면 「최근 사용 표준」 의 최근 N 일을 앱의 차례 그대로(줄은 연 날을 안 든다)."""
    until = date.today()
    since = until - timedelta(days=max(0, args.used))
    rows = [mine_row(x) for x in app.used(since.strftime(APP_DATE), until.strftime(APP_DATE))]
    return page({"used_since": since.strftime(APP_DATE)}, rows, args.start, args.most)


INDEX_HANDS = {"find": find, "tree": tree, "recent": recent, "refresh": refresh}   # 받아 둔 목록으로 답하는 명령의 손
APP_HANDS = {"search": search, "read": read}                                      # 앱에 묻는 명령의 손
REFUSALS = {"find": find_refusal, "read": view_refusal, "search": search_refusal}  # main 이 세션 · 목록 받기 전에 부르는 명령마다의 거름


def run(args, session: pathlib.Path | None, index: dict | None = None) -> dict:
    """명령 하나를 그 명령의 손에 넘긴다 — 앱 손과, 목록 명령이면 목록(``index`` — main 이 고른 받아 둔 목록 · 없으면 앱에서 받는다)과 답
    머리를 앞에 한 번 세운다. session 이 None 이면 받아 둔 목록만으로 답하는 판이다(main 이 가린다)."""
    app = None if session is None else app_hand().App(session)
    if args.command in INDEX_HANDS:
        index, fresh, unkept = need_index(app, index)
        return INDEX_HANDS[args.command](index_head(index, fresh, unkept, args), index, args)
    return APP_HANDS[args.command](app, args)


NOT_HERE = ("개정 · 폐지 · 신규 제정 · 인계인수 · 이슈 등록 · 검토 · 승인 · 윤독 완료 · 첨부 받기 · 본문 PDF 받기 · 화면 조작 — 손에 없다. 사람에게 사규 화면에서 하도록 "
            "권하고 찾은 문서의 이름 · 경로를 대 준다. 앱에 아무것도 쓰지 않는다(열람 기록도 안 남긴다)")
# 이 명령이 내는 종료 값 — 뜻은 ep_command 의 한 표, 여기는 이 손이 덧붙일 말만
EXITS = ep_command.exit_legend((ep_command.EXIT_OK, ep_command.EXIT_TOOL, EXIT_ARGS, ep_command.EXIT_SESSION),
                               {EXIT_ARGS: "함께 못 서는 인자 · 없는 등급(세션 전에 멈춘다) · 문서가 없다 · 쓰는 사람의 화면이 그 문서를 막는다(error 가 "
                                           "denied — 본문은 안 왔다. 사규 화면의 [권한신청]을 권한다)"})


def image_most() -> int:
    """--images 가 받는 장 수의 위 — 그림을 받는 손의 값(``body_images.MAX_IMAGES``) 그대로. 이름으로 바로 싣는다 — 손을 대역으로 바꾼
    판에도 도움말은 선다."""
    return ep_command.load("body_images", MAIL_SCRIPTS).MAX_IMAGES


def grade_names() -> list:
    """--access 가 받는 등급 이름 — 앱 손의 등급 표(``cbsop.GRADES``) 그대로. 이름으로 바로 싣는다 — 손을 대역으로 바꾼 판에도 도움말은 선다."""
    return list(app_hand().GRADES)


def reads(images: int) -> dict:
    """명령마다 (한 줄 — 맨 위 --help 의 지도와 명령 목록, 그 명령의 --help 에 덧붙는 설명 · 답의 칸). --help 는 이 표와 argparse 에서만 선다.
    ``images`` 는 --images 가 받는 장 수의 위."""
    rows = "답: index_at(목록을 받은 때) · fresh(이 판에 새로 받았나) · total(목록 전체 건수) · count(걸린 건수) · from · rows(줄마다 processIdx · " \
           "processName · enforcementDate · hname(담당) · deptnm(부서) · version · path · 있으면 number(표준번호) · valid_to(인증서 유효기간 끝) · state(시행일이 아직 안 온 문서면 「시행 예정」)) · " \
           "more(다음 --from) · 있으면 index_note(빈 채로 온 범주 · 목록을 못 남긴 까닭)"
    return {
        "find": ("받아 둔 목록에서 찾기 — 말 × 범주(어느 깊이든) × 기간을 아무 조합으로 한 부름에(하나는 준다)",
                 "말은 표준명 · 경로 · 담당 · 부서 · 표준번호에 다 든 것이다 — 사람의 말에서 제목에 들 낱말을 짧게 뽑는다(「해외 출장 숙박비」 → 출장). "
                 "「요즘 바뀐 출장 규정」 은 find 출장 --days 90 한 번이다. 안 나오면 search <말> --body\n\n"
                 f"{rows}. --days 를 주면 since 를 들고 새 시행일부터, 0 건이면 next 가 찾은 조건과 풀어 볼 길을 든다(같은 조건에 폐지된 문서가 걸리면 그 수도). "
                 "「폐지된 ○○ 지침」 은 find ○○ --abolished — 그 답은 abolished(받아 둔 폐지 문서 수)를 든다"),
        "tree": ("받아 둔 목록의 구조와 건수 — 경로를 주면 그 아래, 맨 아래 칸에 닿으면 그 칸의 문서",
                 "경로 없이 부르면 맨 위 범주부터 나무와 건수가 온다. 칸을 골라 「기초 > 작업표준」 → 「기초 > 작업표준 > 포항화성」 처럼 내려간다\n\n"
                 f"답: index_at · fresh · total · paths(걸린 경로 — {MOST_FIND} 개까지) · tree(칸마다 count · under). 맨 아래 칸이면 그 칸의 문서를 "
                 "이름순으로 rows · count · from · more 로 낸다. 걸리는 칸이 없으면 종료 2"),
        "recent": ("받아 둔 목록에서 시행일이 최근 N 일 안인 것 — 새 시행일부터(말로 거르려면 find --days)",
                   f"늘 받은 지 {RECENT_FRESH_DAYS} 일 안의 목록을 쓴다 — 낡았으면 먼저 새로 받는다. 「요즘 폐지된 것」 은 recent --abolished(날은 폐지 시행일)\n\n"
                   f"{rows} · since. 0 건이면 next"),
        "search": ("앱에 묻는 찾기 — 기본은 표준명, --body 본문 · --owner 담당자 · 부서 · --files 첨부 이름까지, --in 맨 위 범주로. 내 목록은 --used · --access",
                   "흔한 낱말의 본문 찾기는 17 초쯤 걸린다 — 뜻이 좁은 낱말을 고른다. 찾는 칸 · 범주는 한 부름에 아무 조합으로 건다\n\n"
                   "내 목록 — 말 없이 부른다. --used [N] 은 화면 「최근 사용 표준」(내가 사규 화면에서 연 문서 · 이 손의 read 는 안 남는다), "
                   "기간은 연 날로 거르지만 줄은 연 날을 안 든다(앱의 차례 그대로) — "
                   "--access <등급> 은 화면 「접근 가능한 표준」 의 그 등급(읽기). 등급을 안 고른 「전체」 는 앱이 1 분 가까이 걸려 안 받는다 — "
                   "등급을 하나씩 부른다(수 초)\n\n"
                   "답: fields(찾은 칸) · in(좁힌 범주) · count(앱이 센 수) · from · rows(줄마다 processIdx · processName · path · enforcementDate · hname · "
                   "deptnm) · more. 내 목록의 줄은 processIdx · processName · path · hname · deptnm · 있으면 number · enforcementDate · "
                   "security · state, 머리는 used_since 나 access"),
        "read": ("문서 한 건 — 물음만큼만: 낱말이면 --grep, 바뀐 것이면 --changes, 그림이면 --images, 지난 판이면 --history · --rev, 사람이면 --contacts",
                 f"낱말 없이 부르면 메타(판 · 시행일 · 다음 검토일 · 담당 · 검토 · 승인 · 보안등급)와 본문 앞 {READ_FIRST} 자가 온다 — 본문이 그 안이면 "
                 "통째로 오고 바뀐 자리(changes)도 함께 온다. 넘으면 more 가 다음 --from 을, next 가 읽는 길을 든다. 목차는 안 낸다(제목 줄의 꼴이 "
                 "문서마다 달라 틀린 조를 가리킨다)\n\n"
                 f"{pairs_help()}\n\n"
                 "개정이력 — --history 가 판마다 rev · enforced · summary · hname · by 를 낸다. --rev <판> 은 그 지난 판을 지금 판처럼 읽는다(함께 서는 칸과 그 뜻은 위 짝 표) — "
                 "답은 rev · current_rev(지금 판) · text. --trail 의 답은 trail(걸음마다 at · step · from · to · opinion)\n\n"
                 "사람 — --contacts 가 담당 · 검토 · 승인의 사람 창(contacts — role · name · dept · grade · title · duty · office · mobile · email)을 낸다. "
                 "메일을 보내려면 company-directory 의 find --name <name> 으로 받는 사람 파일을 짓는다\n\n"
                 "등급 문서 — 「일반」 이 아닌 문서는 쓰는 사람의 사규 화면이 여는지 먼저 묻는다. 막으면 어느 보기든 본문 없이 종료 2(error: denied)\n\n"
                 "답: processIdx · name · rev · enforced · security · length(본문 글자 수) · path · next_review · hname · deptnm(받는 사람 찾기 — "
                 "company-directory 의 find --name <hname>, 동명이인이면 deptnm 으로 고른다) · reviewer · approver · last_change · related(화면 「관련표준」 — 줄마다 processIdx · name · menu · deptnm) · files · "
                 "number(표준번호) · valid(인증서의 유효기간 — 시작 ~ 끝) · text · from · more · next. --grep 은 hits(대목마다 at — 그 자리부터 --from 으로 둘레를 더 읽는다 · text) · count, --changes 는 "
                 "changes(why · before · after) · changes_more, 긴 문서의 첫 답은 changes_count. 본문은 글자만이다 — 표는 한 행 한 줄 · 칸 사이 「 | 」 · 합친 칸은 자리마다 같은 "
                 "글자, 그림은 「[그림 N]」(images_count 가 그 수), 취소선이 그인 글은 「[지움: …]」. 링크는 글자만 오고 주소는 안 온다(links_count 가 그 수 — 주소는 사규 "
                 "화면에서 본다). 사람 눈에 안 보이게 감춘 글은 걷히고 그 덩이 수가 hidden 이다. "
                 f"--images 는 앞 {images} 장까지 받아 images(no · path · 안 받은 그림은 "
                 "skipped)를 낸다"),
        "refresh": ("목록을 지금 다시 받는다 — 1 분 넘게 걸린다. 「방금 올라온 것」이 안 나올 때만",
                    "답: index_at · fresh · total · menus(받은 맨 위 범주) · abolished(함께 받은 폐지 문서 수)"),
    }


def top_map(table: dict) -> str:
    """맨 위 --help 의 지도 — reads · NOT_HERE · EXITS 에서 짓는다."""
    out = [f"받아 둔 목록 — find · tree · recent 는 홈에 받아 둔 문서 목록으로 답하고 앱을 안 부른다. 받은 지 {INDEX_DAYS} 일이 지났거나 "
           f"recent · --days 를 준 find 에 {RECENT_FRESH_DAYS} 일이 지났으면 먼저 새로 받는다 — 그 판은 1 분 넘게 걸린다",
           "찾기"]
    out += [f"  {name:8} {table[name][0]}" for name in ("find", "tree", "recent", "search")]
    out.append("읽기")
    out += [f"  {name:8} {table[name][0]}" for name in ("read", "refresh")]
    out.append("\n견주기 — 말 · 범주 · 경로 · 낱말은 빈칸 · 가운뎃점 · 괄호 · 대소문자를 안 본다(「여비관리」 = 「여비 관리」). 범주와 경로는 칸을 「>」 로 "
               "가르고 칸마다 그 깊이 범주 이름의 일부면 된다 — 셸이 「>」 를 파일 쓰기로 읽으니 따옴표로 감싼다")
    out.append(f"답 — 표준 출력의 JSON 하나 · 한 답은 {OUT_BYTES} 바이트를 안 넘는다. 남은 줄 · 본문 · 대목은 more 의 --from 으로 잇는다")
    out.append(f"안 하는 것 — {NOT_HERE}")
    out.append(EXITS)
    out.append("명령마다의 인자와 답의 칸은 <명령> --help")
    return "\n".join(out)


def parser() -> argparse.ArgumentParser:
    """명령줄의 꼴 — 명령 여섯과 인자를 세우고, 명령마다의 설명 · 맨 위 지도를 도움말 표(``reads`` · ``top_map``)에서 붙인다."""
    table = reads(image_most())
    p = argparse.ArgumentParser(prog="regulation.py", description="사내 사규관리 앱 — 사규 · 표준 · 지침 · 작업표준 · 검사기준 · 인증서를 찾고 읽는다(읽기만)",
                                epilog=top_map(table), formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="command", required=True, metavar="<명령>")

    def command(name: str) -> argparse.ArgumentParser:
        return ep_command.add_command(sub, name, *table[name])

    def paged(cmd: argparse.ArgumentParser, most: int) -> None:
        cmd.add_argument("--most", type=int, default=most, metavar="N", help=f"한 답에 싣는 줄 수(기본 {most}) — count 는 다 센 수다")
        cmd.add_argument("--from", dest="start", type=int, default=0, metavar="N", help="N 째 줄부터 — 답의 more 가 댄다(기본 0)")

    abolished = ("공개된 문서 대신 폐지된 문서에서 — 줄의 version 은 「폐지」, path 는 앱이 그 줄에 적은 구분, enforcementDate 는 앱이 그 줄에 적은 날이다. "
                 "폐지 문서는 전체 목록(tree)에 안 든다")
    category = "경로의 어느 깊이든 이 범주 아래 — 「작업표준」 · 「기초 > 작업표준」 · 맨 위 범주"
    f = command("find")
    f.add_argument("words", nargs="*", metavar="말", help="표준명 · 경로 · 담당 · 부서에 다 든 말 — 안 주면 --in · --days 로만 거른다")
    f.add_argument("--in", dest="inside", metavar="범주", help=category)
    f.add_argument("--days", type=int, default=None, metavar="N", help="시행일이 최근 N 일 안인 것만 — 새 시행일부터 낸다")
    f.add_argument("--abolished", action="store_true", help=abolished)
    paged(f, MOST_FIND)
    t = command("tree")
    t.add_argument("inside", nargs="*", metavar="경로", help="「기초 > 작업표준 > 포항화성」 처럼 칸을 > 로 가른다 — 안 주면 맨 위부터")
    paged(t, MOST_FIND)
    r = command("recent")
    r.add_argument("--days", type=int, default=RECENT_DAYS, metavar="N", help=f"시행일이 최근 N 일 안인 것(기본 {RECENT_DAYS})")
    r.add_argument("--in", dest="inside", metavar="범주", help=category)
    r.add_argument("--abolished", action="store_true", help=abolished)
    paged(r, MOST_RECENT)
    s = command("search")
    s.add_argument("words", nargs="*", metavar="말", help="찾을 말 — 여러 낱말은 한 검색어로 이어 묻는다(--used · --access 는 말 없이)")
    s.add_argument("--body", action="store_true", help="본문까지 찾는다 — 흔한 낱말이면 오래 걸린다")
    s.add_argument("--owner", action="store_true", help="담당자 · 부서 이름까지 찾는다")
    s.add_argument("--files", action="store_true", help="첨부 파일 이름까지 찾는다(별지 서식 · 인증서 파일)")
    s.add_argument("--in", dest="inside", metavar="범주", help="맨 위 범주 하나로 좁힌다 — 앱 검색은 그 깊이로만 좁힌다")
    s.add_argument("--used", nargs="?", type=int, const=USED_DAYS, default=None, metavar="N",
                   help=f"내가 사규 화면에서 최근 N 일(기본 {USED_DAYS})에 연 문서 — 화면 「최근 사용 표준」. 이 손의 read 는 안 남는다")
    s.add_argument("--access", metavar="등급", help="내가 읽을 수 있는 그 등급의 문서 — 화면 「접근 가능한 표준」(등급 하나씩 · 수 초). "
                   + " · ".join(grade_names()))
    paged(s, MOST_SEARCH)
    d = command("read")
    d.add_argument("idx", type=int, metavar="processIdx", help="find · tree · recent · search 줄의 processIdx")
    d.add_argument("--from", dest="start", type=int, default=None, metavar="N",
                   help="본문을 N 째 글자부터 — more 가 댄다")
    d.add_argument("--max", type=int, default=None, metavar="N", help=f"한 번에 싣는 본문 글자 수의 위(기본 — 첫 답 {READ_FIRST} · --from 이나 --rev 로 읽는 판 {READ_MAX})")
    d.add_argument("--grep", nargs="+", metavar="낱말",
                   help=f"그 낱말(하나라도)이 든 대목만 — 걸린 줄과 앞뒤의 짧은 줄 {GREP_AROUND} 줄까지, 표의 행이면 그 표의 첫 행도 함께")
    d.add_argument("--changes", action="store_true", help="최근 개정의 바뀐 자리")
    d.add_argument("--images", action="store_true", help="본문 그림을 파일로 받아 낸다 — 본문 글자는 안 싣는다")
    d.add_argument("--history", action="store_true", help="개정이력 — 판마다 rev · enforced · summary(주요 개정 내용) · hname · by(올린 사람)")
    d.add_argument("--rev", metavar="판", help="지난 판 하나(--history 의 rev) — 함께 준 칸이 그 판에 걸린다(위 짝 표)")
    d.add_argument("--trail", action="store_true", help="개정의 결재 경과(검토 · 승인의 걸음 · 때 · 사람 · 의견) — 없으면 지금 판")
    d.add_argument("--contacts", action="store_true", help="담당 · 검토 · 승인의 사람 창(부서 · 직급 · 직책 · 담당 업무 · 회사 전화 · 휴대 전화 · 메일)")
    command("refresh")
    return p


def gate(args, cbsop) -> None:
    """세션 · 목록 받기 전의 거름 — 명령의 거름(``REFUSALS``)이 막거나 --access 의 등급이 앱 손의 표에 없으면 Stop(인자)."""
    refused = REFUSALS[args.command](args) if args.command in REFUSALS else ""
    if refused:
        raise Stop(EXIT_ARGS, "args", refused)
    if args.command == "search" and args.access:
        grade_of(cbsop.GRADES, args.access)              # 없는 등급도 세션 전에 — 로그인을 청할 일이 아니다


def main() -> int:
    """명령 입구 — 인자를 읽고, 거른 뒤, 받아 둔 목록으로 서면 세션 없이 · 아니면 세션 바퀴 안에서 run 을 돌려 답 하나와 종료 값을 낸다."""
    ep_command.utf8_out()
    args = parser().parse_args()

    return ep_command.finish(lambda cbsop: ep_command.guarded_session(
        args, {args.command: gate}, lambda a, f, _gated: run(a, f), (cbsop.SessionExpired, cbsop.SessionMissing), (), cbsop,
        local=from_index), APP_HAND, HERE)   # 거름은 명령마다 같은 한 손(gate)이다


def from_index(args, _gated) -> dict | None:
    """받아 둔 목록으로 서는 명령이면 세션 없이 그 답 — 세션 파일이 없어도 답한다. 목록이 없거나 낡았으면 None(세션 판으로 간다)."""
    index = usable_index(args) if args.command in INDEX_ONLY else None   # 큰 목록 파일을 한 판에 한 번만 읽고 푼다
    return None if index is None else run(args, None, index)


if __name__ == "__main__":
    sys.exit(main())
