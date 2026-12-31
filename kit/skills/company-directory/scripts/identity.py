"""메일 보낸 분의 주소로 회사 · 부서 경로 · 직급 · 직책 · 담당업무를 지어 적어 둔다 — 한 번에 서버에 묻는 주소 수, 여럿이 쓰는 주소와 못 찾은 주소의 말, 어느 회사 조직도를 미리 받나, 쓰는 사람의 회사와 업무 묶음(설치기가 부서 스킬을 놓는
근거)을 가리는 법과 그 답을 며칠 믿나가 여기서 정해진다. 읽기만 하고, 전화 · 휴대 전화 · 사진은 어디에도 안 쓴다.

부르는 꼴::

    python -X utf8 -I identity.py lookup [--most N] < 주소들(한 줄에 하나)   # 신원 JSON 한 장을 표준 출력에 — 사람 없이 도는 쪽(스캔)이 부른다
    python -X utf8 -I identity.py show <주소> …                                          # 사람이 읽을 한 줄씩
    python -X utf8 -I identity.py pull [--unattended]                        # 미리 받을 조직도 가운데 지금 조직도 판으로 안 받은 것을 받는다(사람 없이는 한 번에 한 회사 · 쓰는 사람의 소속도 하루 한 번 새로 적는다)
    python -X utf8 -I identity.py units                                      # 쓰는 사람이 어느 업무 묶음(``UNITS``)의 소속인가 — 끝 줄 하나. 설치기가 부른다

무엇을 하나
    신원 표의 주인은 이 스킬이다 — 메일함 스캔 · 다른 스킬은 이 명령이 낸 신원만 싣는다. 찾는 차례 · 표 · 미리 받기는 ``references/DESIGN.md``
    「보낸 사람 신원」 이 든다. 서버에 묻는 주소의 수는 한 번에 ``--most`` 까지 — 나머지와 묻다 못 받은 주소는 「모름」 으로 내고 다음 부름이
    다시 묻는다(표에 안 남긴다).

``units`` 의 끝 줄은 ``units|<묶음들(쉼표) · none · unknown>`` 이다 — ``none`` 은 다른 부서로 확인된 것이고 ``unknown`` 은 못 가린 것이라, 부르는 쪽은 둘을
다르게 다룬다(설치기는 ``unknown`` 이면 깔린 것을 그대로 둔다). ``unknown`` 이면 끝 줄 앞에 ``why|<못 가린 까닭 한 줄>`` 을 낸다 — 설치기가 끝 줄
안내에 싣는다. 어디서 무엇을 보고 답하나는 ``my_units`` 가 든다. 가렸으면 0, 못 가렸으면 3.

내는 것 — ``lookup`` 은 ``{"format", "session", "asked", "people": {주소(소문자): 신원}}``. 신원의 칸은 ``references/DESIGN.md`` 「신원 한
줄의 꼴」 이 든다.
종료 값 — 0 냈다 · 1 ``pull`` 이 회사 하나를 못 받았다(받은 것은 받았다) · 세션 받는 손이 고장났다 · 2 인자나 메일함 주소가 틀렸다 · 3 사내 세션이 없다 · 끊겼다(2 · 3 에도 ``lookup`` 은 표로 선 신원을 다 내고
나머지는 「모름」 이다).
``lookup`` 은 세션 파일을 있는 그대로만 쓴다(로그인 손을 안 띄운다) — 사람 없이 도는 쪽이 부르는 문이다. ``show`` · ``pull`` 은 대화에서
부르는 문이라 세션이 끊겼으면 다른 사내 앱 명령처럼 다시 받는다.
읽기만 한다 — 주소록 · 메일함을 안 바꾸고, 사람찾기의 보내기 · 문자 · 알림 주소를 안 부른다. 전화 · 휴대 전화 · 사진은 어디에도 안 쓴다.
"""

from __future__ import annotations

import argparse
import dataclasses
import json
import os
import pathlib
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor

HERE = pathlib.Path(__file__).resolve().parent
SKILLS = HERE.parents[1]
for _where in (SKILLS / "ep-login" / "scripts", SKILLS / "company-mail" / "scripts", HERE):
    if str(_where) not in sys.path:
        sys.path.insert(0, str(_where))               # ``-I`` 로 돌면 어느 폴더도 ``sys.path`` 에 없다
import ep_command  # noqa: E402
import ep_session  # noqa: E402
import inbox  # noqa: E402
from mail_kept import (DEFAULT_COMPANY, NO_EXPIRY, ORG_EDITION, cache_dir, cached_org, company_of, keep_company, load_org,  # noqa: E402
                       my_company, tree_newer)
from mail_open import open_mailbox  # noqa: E402
from mail_stop import Stop  # noqa: E402
import directory  # noqa: E402
import findpeople  # noqa: E402

EXIT_OK, EXIT_TOOL, EXIT_ARGS, EXIT_SESSION = ep_command.EXIT_OK, ep_command.EXIT_TOOL, ep_command.EXIT_ARGS, ep_command.EXIT_SESSION
IDENTITY_FORMAT = 1            # 신원 JSON(``lookup`` 의 답)과 표 파일의 꼴 번호 — 칸의 이름이나 뜻을 바꾸면 올린다(읽는 쪽이 모르는 꼴을 안 읽게)
TABLE_FILE = "identity.json"   # 이 표의 자리 — 받아 둔 조직도와 같은 사용자 자리(``mail_kept.cache_dir``)
PULL_TRIED_FILE = "identity-pull.json"   # 미리 받다 진 회사와 그 때 — 다음 받기가 그 회사를 뒤로 민다
TOPS_FILE = "org-tops-{tree}.json"   # 고름 하나의 맨 위 회사들(회사 코드 → 나무의 회사 값) — 그룹사 사람의 나무를 고르는 표
LOOKUP_MOST = 20               # 한 부름이 서버에 묻는 주소의 위 — 주소 하나에 고름 넷까지 · 담당업무 채우기 한 번. 스캔 한 판이 몇 초 안에 끝나게
                               # 하고, 처음 쌓을 때 몰린 주소는 다음 판들이 나눠 묻는다
LOOKUP_WORKERS = 4             # 주소를 함께 묻는 수 — 사람이 웹메일을 여는 정도의 부담을 넘지 않게 조직도 손(``inbox.ORG_WORKERS``)보다 적게
PULL_UNATTENDED_MOST = 1       # 사람 없이 도는 ``pull`` 한 번이 받는 회사의 수 — 스캔 한 판이 한 회사를 받는 값만 더 쓴다

# 고름 표 — 고름 넷이 같은 손가락을 쓴다. 차례가 주소록 찾기의 차례다(처음 걸린 데서 멈춘다)
@dataclasses.dataclass(frozen=True)
class Branch:
    """고름 하나 — 사람 말 · 조직도와 주소록 찾기의 type · 무엇을 미리 받나(``people`` 사람까지 · ``tree`` 부서 나무만 · ``none`` 안 받는다)."""
    word: str
    tree: str
    ahead: str


OWN, GROUP, PARTNER, OTHER = "나의 회사", "그룹사", "협력사", "기타공급사"
BRANCHES = (Branch(OWN, inbox.ORG_TREE_TYPE, "people"), Branch(GROUP, "org_family", "tree"),
            Branch(PARTNER, "partner", "none"), Branch(OTHER, "etc", "none"))
GROUP_FULL = ("poscoinc(77)",)   # 그룹사 가운데 사람까지 받는 회사(나무의 회사 값) — 포스코홀딩스. 포스코는 2 만 줄이라 다른 그룹사처럼 찾는 분만 묻는다

# 신원 한 줄의 상태 — 섰다 · 한 주소에 사람이 여럿 · 고름 넷 어디에도 없다 · 아직 모른다(못 물었다 — 다음 부름이 다시 묻는다)
FOUND, SEVERAL, ABSENT, UNKNOWN = "섰다", "여럿", "없음", "모름"
DUTY_MAIL, DUTY_FINDER = "메일", "사람찾기"   # 담당업무의 출처 — 사람이 적은 글이라 낡았을 수 있다
PATH_SEP = " › "
# 협력사 · 기타공급사는 주소록 찾기가 열 칸만 줘서 이 칸들이 빈다(비었다는 사실이다) — 신원의 칸은 references/DESIGN.md 「신원 한 줄의 꼴」
ADDR_BLANK = ("name_eng", "grade", "grade_code", "level", "job_title", "job_title_code", "is_boss", "location", "duty", "dept_code")


# ── 표 — 주소마다 앞서 지은 신원(사용자 자리) ─────────────────────────────────────────

def table_path() -> pathlib.Path:
    """이 표의 파일 — 받아 둔 조직도와 같은 사용자 자리."""
    return cache_dir() / TABLE_FILE


def read_table() -> tuple[dict, dict]:
    """(주소(소문자) → 앞서 지은 신원(지은 시각 ``at`` 을 든다), 나무 밖으로 확인한 부서 → 확인한 시각). 없거나 꼴이 다르거나 깨졌거나
    다른 조직도 판(``ORG_EDITION``) · 다른 「나의 회사」로 지은 표면 빈 표 — 서버에서 다시 지으면 된다."""
    try:
        raw = json.loads(table_path().read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}, {}
    if not isinstance(raw, dict) or raw.get("format") != IDENTITY_FORMAT or raw.get("edition") != ORG_EDITION:
        return {}, {}
    if raw.get("own", DEFAULT_COMPANY) != company_of(""):
        return {}, {}
    people, outside = raw.get("people"), raw.get("outside")
    return people if isinstance(people, dict) else {}, outside if isinstance(outside, dict) else {}


def fresh_in(table: dict, addr: str) -> dict | None:
    """표의 그 주소 신원이 다 지은 것이면 그것, 담당업무를 못 채웠거나 없으면 None — 표는 조직도 판이 같은 동안만 선다(``read_table``)."""
    got = table.get(addr)
    return got if isinstance(got, dict) and not got.get("duty_pending") else None


def save_table(table: dict, outside: dict) -> str:
    """표를 남긴다 — 못 남긴 까닭(남겼으면 빈 글자). 못 남겨도 이 부름의 답은 그대로다(다음 부름이 다시 짓는다)."""
    return ep_command.keep(table_path(), {"format": IDENTITY_FORMAT, "edition": ORG_EDITION, "own": company_of(""), "people": table,
                                          "outside": outside})


# ── 신원 짓기 — 사람 줄 + 부서 나무 → 신원 한 줄(바깥 없음) ─────────────────────────────

def tree_code(p, chart) -> str:
    """사람의 부서를 그 회사 나무의 부서 코드로 — 조직도 줄은 이미 나무 꼴이고, 주소록 찾기 줄은 괄호 없는 코드라 회사 코드를 붙인다.
    나무에 없으면 빈 글자(나무가 낡았다)."""
    code = p.dept_code.strip()
    for c in (code, f"{code}({p.company_code})" if code and p.company_code else ""):
        if c and chart is not None and c in chart.depts:
            return c
    return ""


def dept_path(company: str, chart, code: str, dept: str) -> str:
    """회사 › 본부 › … › 부서 — 나무에서 그 부서까지의 길. 나무에 없으면 회사 › 부서 이름이다."""
    names = [d.name for d in chart.path(code)] if chart is not None and code else [dept]
    return PATH_SEP.join(x for x in (company, *names) if x)


def identity_of(p, branch: Branch, chart, own_code: str) -> dict:
    """사람 줄 하나 → 신원 한 줄(상태 「섰다」). 직급 등급은 나의 회사 사람에게만 단다. 주소록 찾기가 열 칸만 준
    협력사 · 기타공급사 사람은 ``ADDR_BLANK`` 칸이 빈다."""
    code = tree_code(p, chart)
    out = {"state": FOUND, "name": p.name, "name_eng": p.name_eng, "company": p.company, "company_code": p.company_code,
           "branch": branch.word, "dept": p.dept, "dept_code": code or p.dept_code, "path": dept_path(p.company, chart, code, p.dept),
           "grade": p.grade, "grade_code": p.grade_code, "level": p.level if p.company_code == own_code else "",
           "job_title": p.job_title, "job_title_code": p.job_title_code, "is_boss": p.is_boss, "empno": p.empno,
           "retired": p.retired, "location": p.location, "duty": p.duty, "duty_from": DUTY_MAIL if p.duty else ""}
    if branch.ahead == "none":
        out.update(dict.fromkeys(ADDR_BLANK, ""), is_boss=False)
    return out


def several_of(people, branch: Branch) -> dict:
    """한 주소에 사람이 여럿 — 고르지 않고 후보 수와 그들의 회사만 단다."""
    return {"state": SEVERAL, "branch": branch.word, "candidates": len(people),
            "company": " · ".join(dict.fromkeys(p.company for p in people if p.company))}


def one_person(people) -> list:
    """같은 주소의 사람 줄 → 서로 다른 사람들 — 한 사람이 둘 넘는 부서에 든 줄은 (회사, 사번) 으로 한 번이다."""
    return list({(p.company_code or p.company, p.empno or p.notes or p.name): p for p in people}.values())


# ── 조직 받기 · 처음 보는 주소 찾기 — 한 부름의 메모리 ───────────────────────────────

class Book:
    """한 부름이 쥐는 것 — 메일함(처음 물을 때 연다) · 고름마다 맨 위 회사 · 받은 나무 · 사람찾기 앱 · 서버에 물은 주소 수.
    ``live`` 가 거짓이면(세션이 끊겼거나 메일함을 못 열었다) 더 묻지 않는다. ``stop`` 은 세션이 아닌 까닭(메일함 주소가 틀렸다 …)으로 못 연
    멈춤이다."""

    def __init__(self, session_file, most: int):
        self.session_file, self.most = session_file, most
        self.own = company_of("")
        self._box = self._finder = None
        self.mailbox_url = ""            # 연 메일함의 주소 — 메일함을 연 뒤에 선다
        self.tops: dict = {}
        self.charts: dict = {}
        self.renewed: set = set()
        self.asked = 0
        self.live = True
        self.stop: Stop | None = None
        self.finder_down = False         # 사람찾기에 못 들어갔다 — 이 부름에서는 다시 안 들어가 본다(주소마다 SSO 를 두드리지 않게)
        self.lock = threading.RLock()   # 주소를 함께 물을 때 나무 · 맨 위 회사 · 셈 · 메일함 · 앱을 한 번만 세운다

    @property
    def box(self):
        """이 부름의 메일함 — 처음 부를 때 세션으로 연다."""
        with self.lock:
            if self._box is None:
                self.mailbox_url, self._box = open_mailbox("", self.session_file, inbox)
            return self._box

    @property
    def finder(self):
        """이 부름의 사람찾기 앱 — 처음 부를 때 세우고 들어간다."""
        with self.lock:
            if self._finder is None:
                self._finder = findpeople.App(self.session_file)
                self._finder.login()
            return self._finder

    def top_of(self, branch: Branch, company_code: str) -> str:
        """그 고름의 회사 코드 → 나무의 회사 값(``poscoinc(77)`` 꼴) — 나의 회사는 회사 값, 다른 고름은 맨 위 회사들(``tops_of``)에서."""
        if branch.tree == inbox.ORG_TREE_TYPE:
            return self.own
        with self.lock:
            if branch.tree not in self.tops:
                self.tops[branch.tree] = tops_of(self, branch.tree)
            return self.tops[branch.tree].get(company_code, "")

    def chart(self, tree: str, company: str, *, fresh: bool = False):
        """그 회사의 나무(OrgChart) — 지금 조직도 판으로 받아 둔 판(사람까지든 나무만이든)이 있으면 그것, 아니면 부서 나무만 새로 받는다
        (사람까지 받기는 오래 걸려 찾는 부름에서 안 한다). 나무만 받은 판은 사람까지의 판을 덮지 않는다
        (``mail_kept`` 의 곁 파일).
        ``fresh`` 면 이 부름에 한 번만 새로 받는다(찾은 사람의 부서가 나무에 없었다 — 나무가 낡았다)."""
        key = (tree, company)
        with self.lock:
            if fresh and key not in self.renewed:
                self.renewed.add(key)
                self.charts.pop(key, None)
            else:
                fresh = False
            if key not in self.charts:
                self.charts[key] = load_org(company, fresh, lambda: self.box, tree=tree, people=False)[0]
            return self.charts[key]

    def take(self) -> bool:
        """서버에 한 번 물을 몫을 쥔다 — 이 부름의 몫(``most``)이 남았으면 참."""
        with self.lock:
            if self.asked >= self.most:
                return False
            self.asked += 1
            return True


def tops_of(book: Book, tree: str) -> dict:
    """고름 하나의 맨 위 회사들 — 회사 코드(괄호 안) → 나무의 회사 값. 지금 조직도 판으로 받아 둔 표를 쓴다."""
    path = cache_dir() / TOPS_FILE.format(tree=tree)
    got = ep_command.kept(path, IDENTITY_FORMAT, NO_EXPIRY, by_mtime=True)
    if got and got[0].get("edition") == ORG_EDITION:
        return got[0]["tops"]
    tops = {code_of(d.code): d.code for d in book.box.org_children("/", book.own, tree) if "(" in d.code}
    ep_command.keep(path, {"format": IDENTITY_FORMAT, "edition": ORG_EDITION, "tops": tops})
    return tops


def kept_index(book: Book) -> dict:
    """사람까지 받아 둔 조직도(나의 회사 · ``GROUP_FULL``)의 주소 → (고름, 사람들, 그 나무). 받아 둔 판만 본다 — 서버에 안 묻는다."""
    index: dict = {}
    for tree, company in ahead_list(book):
        branch = next(b for b in BRANCHES if b.tree == tree)
        got = cached_org(company, tree=tree, current=True)
        if not got:
            continue
        for p in got[0].people():
            if p.email:
                index.setdefault(p.email.strip().casefold(), (branch, [], got[0]))[1].append(p)
    return index


def ask_address(book: Book, addr: str) -> tuple:
    """주소 하나를 주소록 찾기에 고름 차례로 묻는다 — (고름, 그 주소가 꼭 같은 사람들). 어디에도 없으면 (None, [])."""
    for branch in BRANCHES:
        people = [p for p in book.box.find_people(addr, book.own, tree=branch.tree) if p.email.strip().casefold() == addr]
        if people:
            return branch, people
    return None, []


# ── 주소 하나의 신원을 짓는 손 ───────────────────────────────────────────

def code_of(value: str) -> str:
    """회사 값(``poscochem(02)``)의 회사 코드(``02``)."""
    return value.rsplit("(", 1)[-1].rstrip(")") if "(" in value else value


def chart_for(book: Book, branch: Branch, p, kept_chart=None):
    """그 사람의 부서 나무와 나무의 고름 — 사람까지 받아 둔 판에서 왔으면 그 판, 아니면 그 회사의 부서 나무(나의 회사 고름에서 걸린 다른
    회사 사람 — 파견 · 겸직 — 은 그룹사 나무). 나무를 못 고르면 (None, 고름)."""
    if kept_chart is not None:
        return kept_chart, branch.tree
    if branch.ahead == "none":
        return None, branch.tree
    tree = branch.tree if p.company_code == code_of(book.own) or branch.tree != inbox.ORG_TREE_TYPE else BRANCHES[1].tree
    top = book.own if tree == inbox.ORG_TREE_TYPE else book.top_of(BRANCHES[1], p.company_code)
    return (book.chart(tree, top) if top else None), tree


def chart_with(book: Book, tree: str, chart, p, outside: dict):
    """그 사람의 부서가 든 나무 — 없으면 그 회사 나무만 한 번 다시 받아 낸다(나무가 낡았다). 다시 받은 나무에도 없는 부서는 나무 밖의
    부서(파견 · 임시조직)다 — ``outside`` 에 적어 그 부서로는 이 조직도 판 동안 다시 안 받는다."""
    mark = f"{tree}|{chart.company}|{p.dept_code}"
    if not p.dept_code or tree_code(p, chart) or mark in outside:
        return chart
    chart = book.chart(tree, chart.company, fresh=True)
    if not tree_code(p, chart):
        outside[mark] = time.time()
    return chart


def with_tree(book: Book, branch: Branch, p, outside: dict, kept_chart=None) -> dict:
    """사람 줄 하나 → 신원 — 나무(``chart_with``)에서 경로를 짓는다. 받아 둔 조직도(``kept_chart``)에서 찾은 사람이면 그 조직도 그대로다."""
    chart, tree = chart_for(book, branch, p, kept_chart)
    if chart is not None and kept_chart is None:
        chart = chart_with(book, tree, chart, p, outside)
    return identity_of(p, branch, chart, code_of(book.own))


def with_duty(book: Book, got: dict, paid: bool) -> dict:
    """메일 쪽이 담당업무를 비운 사람만 사람찾기에서 채운다 — 메일 주소로 그 회사에서 찾아 같은 주소의 한 사람일 때만. 사람찾기의 회사
    값은 메일 나무의 회사 값 괄호 앞과 같다(나의 회사는 앱이 댄 값). 이 부름의 묻기 몫(``most``)이 다 찼으면 안 묻고 ``duty_pending`` 을
    달아 둔다 — 표가 그 신원을 다음 부름에 다시 짓는다. 주소록 찾기로 몫을 이미 쥔 주소(``paid``)는 그 몫으로 함께 묻는다. 앱이 못 답하면
    (끊김 · 거절 · 못 닿음) 메일 쪽 신원은 선 채 ``duty_pending`` 을 달고 이 부름에서는 앱에 더 안 묻는다(세션이 없으면 처음부터 안 묻는다) — 비운 담당업무가 표에 그 조직도 판 내내 남지
    않게 다음 부름이 다시 묻는다."""
    if got["state"] != FOUND or got["duty"] or got["branch"] not in (OWN, GROUP):
        return got
    if book.finder_down or not book.live or not (paid or book.take()):
        return {**got, "duty_pending": True}
    try:
        company = (book.finder.own if got["company_code"] == code_of(book.own)
                   else book.top_of(BRANCHES[1], got["company_code"]).split("(")[0])
        rows = [r for r in book.finder.search(findpeople.KINDS["메일"], got["addr"], company).rows
                if r.email.strip().casefold() == got["addr"] and r.duty.strip()] if company else []
    except (findpeople.AppError, OSError):   # 끊긴 세션(SessionExpired)도 — 사람찾기만 못 답했다
        book.finder_down = True
        return {**got, "duty_pending": True}
    return {**got, "duty": rows[0].duty.strip(), "duty_from": DUTY_FINDER} if len(rows) == 1 else got


def build(book: Book, addr: str, index: dict, outside: dict) -> dict:
    """주소 하나 → 신원 — 사람까지 받아 둔 판(``index``)에 있으면 거기서, 없으면 주소록 찾기(``ask_address``)로. 퇴직 안 한 사람이
    있으면 그들만 본다. 여럿이면 「여럿」, 어디에도 없으면 「없음」."""
    branch, people, kept_chart = index.get(addr, (None, [], None))
    paid = not people
    if paid:
        branch, people = ask_address(book, addr)
    if branch is None:
        return {"state": ABSENT, "addr": addr}
    people = one_person([p for p in people if not p.retired] or people)
    if len(people) > 1:
        return {**several_of(people, branch), "addr": addr}
    return with_duty(book, {**with_tree(book, branch, people[0], outside, kept_chart), "addr": addr}, paid)


def identities(book: Book, addrs: list[str]) -> dict:
    """주소들 → {주소: 신원}. 표의 것은 그대로, 받아 둔 판에 있는 주소는 서버 없이, 그 밖의 주소는 ``book.most`` 까지만 묻고 나머지는
    「모름」. 세션이 없거나 끊기면 서버에 물을 주소는 다 「모름」 이고, 주소 하나가 못 받은 것은 그 주소만 「모름」 이다. 「모름」 은 표에 안 남긴다."""
    now, (table, outside) = time.time(), read_table()
    wanted = list(dict.fromkeys(a.strip().casefold() for a in addrs if "@" in a))
    index = kept_index(book) if any(fresh_in(table, a) is None for a in wanted) else {}
    out = {a: fresh_in(table, a) for a in wanted}
    todo = [a for a in wanted if out[a] is None and (a in index or (book.live and book.take()))]   # 찾기에 물을 주소만 몫을 쥔다

    def one(addr: str):
        """주소 하나 — 지은 신원, 못 지었으면 None(세션이 끊겼으면 그 뒤로 안 묻는다)."""
        if not book.live and addr not in index:
            return None
        try:
            return {**build(book, addr, index, outside), "at": now}
        except (inbox.SessionExpired, findpeople.SessionExpired):
            book.live = False
        except Stop as stop:
            book.live, book.stop = False, book.stop if stop.code == EXIT_SESSION else stop
        except (inbox.MailboxError, findpeople.AppError, OSError, ValueError):
            pass
        return None
    with ThreadPoolExecutor(LOOKUP_WORKERS) as pool:
        for addr, got in zip(todo, pool.map(one, todo)):
            if got is not None:
                table[addr] = out[addr] = got
    out = {a: v or table.get(a) or {"state": UNKNOWN, "addr": a} for a, v in out.items()}   # 담당업무만 못 채운 앞의 신원은 그대로 선다
    if any(v.get("at") == now for v in out.values()):
        save_table(table, outside)
    return out


# ── 미리 받기 — 사람까지 받는 회사 둘(``pull``) ──────────────────────────────────────

def ahead_list(book: Book) -> list[tuple[str, str]]:
    """사람까지 미리 받는 (고름 type, 나무의 회사 값) — 나의 회사와 ``GROUP_FULL``(나의 회사가 거기 들면 한 번만). 그 밖의 그룹사 나무는
    처음 쓸 때 받는다."""
    return [(inbox.ORG_TREE_TYPE, book.own), *((BRANCHES[1].tree, c) for c in GROUP_FULL if c != book.own)]


def stale_ahead(book: Book, failed: dict) -> list[tuple[str, str]]:
    """사람까지 미리 받는 판 가운데 지금 조직도 판(``ORG_EDITION``)으로 받은 것이 없거나, 그 뒤에 부서 나무를 새로 받은 것(``tree_newer`` — 찾은 사람의 부서가
    나무에 없었다) — 서버에 안 묻는다. 앞서 받다 진 회사(``failed`` — ``PULL_TRIED_FILE`` 의 「고름|회사」 → 진 때)는 뒤로 민다 — 한 회사가
    늘 지면 뒤 회사가 영영 안 받힌다. 나의 회사가 어디인지 안 섰으면(``own_stands``) 그 회사는 안 든다."""
    wanted = ahead_list(book)[0 if own_stands() else 1:]
    stale = [(t, c) for t, c in wanted if not cached_org(c, tree=t, current=True) or tree_newer(c, t)]
    return sorted(stale, key=lambda tc: failed.get(f"{tc[0]}|{tc[1]}", 0))


def pull(book: Book, most: int | None = None) -> tuple[list, list]:
    """낡은 미리 받는 판(``stale_ahead``)을 받는다 — ``most`` 를 주면 그 수까지만(사람 없이 도는 판이 한 번에 한 회사씩 나눠 받는다). 회사
    하나가 지면(세션 밖의 메일 손 오류) 그 회사를 진 때와 함께 적고 다음 회사로 간다. 내는 것 — (받은 (고름, 회사 값), 진 (고름, 회사 값, 까닭))."""
    done, failed = [], []
    path = cache_dir() / PULL_TRIED_FILE
    tried = ep_command.kept(path, IDENTITY_FORMAT, NO_EXPIRY, by_mtime=True)
    marks = dict((tried[0].get("failed") or {}) if tried and tried[0].get("edition") == ORG_EDITION else {})
    for tree, company in stale_ahead(book, dict(marks))[:most]:
        try:
            load_org(company, True, lambda: book.box, tree=tree)
        except inbox.SessionExpired:
            raise
        except inbox.MailboxError as exc:
            failed.append((tree, company, str(exc)))
            marks[f"{tree}|{company}"] = time.time()
            continue
        marks.pop(f"{tree}|{company}", None)
        done.append((tree, company))
    ep_command.keep(path, {"format": IDENTITY_FORMAT, "edition": ORG_EDITION, "failed": marks})
    return done, failed


# ── 쓰는 사람의 회사 — 「나의 회사」가 어디인가 ─────────────────────────────────────

def learn_company(book: Book) -> None:
    """쓰는 사람의 회사 값을 알아 적고(``mail_kept.keep_company``) 이 부름의 나의 회사로 세운다. 사람찾기 앱이 들일 때 대는 회사 이름을 메일 조직도
    맨 위 회사들의 값(괄호 앞이 그 이름이다)에서 찾는다. 사람 · 설정이 회사 값을 줬으면(``MAIL_COMPANY``) 안 묻고, 같은 사번으로 이 조직도 판에 알아
    뒀으면 다시 안 묻는다. 못 알아냈으면 앞서 안 것을 그대로 두고 하루 뒤 다시 묻는다."""
    if os.environ.get("MAIL_COMPANY", "").strip():
        return
    box = book.box                                  # 메일함을 열어야 그 주소가 선다
    number, old = directory.mailbox_number(book.mailbox_url), my_company()
    same = bool(number) and old.get("number") == number
    if same and (old.get("edition") == ORG_EDITION if old.get("company") else time.time() - old.get("asked", 0) < ep_command.DAY_SECONDS):
        return
    try:
        name = directory.app_own(book.finder)
        tops = [DEFAULT_COMPANY] if name == name_of(DEFAULT_COMPANY) else [d.code for d in box.org_children("/", book.own)]
    except (findpeople.AppError, inbox.MailboxError, OSError):   # 끊긴 세션도 — 회사만 못 알아냈고 부른 일은 그대로 간다
        name, tops = "", []
    hits = [c for c in dict.fromkeys(tops) if "(" in c and name_of(c) == name]
    known = hits[0] if len(hits) == 1 else old.get("company", "") if same else ""
    keep_company(known, number, stands=not known and in_default(box, number))
    book.own = company_of("")


def in_default(box, number: str) -> bool:
    """``DEFAULT_COMPANY`` 의 주소록에 그 사번의 사람이 있나 — 사람찾기에 못 들어간 판이 그 회사 조직도를 받아도 되나를 가른다."""
    try:
        return bool(number) and any(p.empno.strip() == number and p.company_code == code_of(DEFAULT_COMPANY)
                                    for p in box.find_people(number, DEFAULT_COMPANY))
    except (inbox.MailboxError, OSError):
        return False


def own_stands() -> bool:
    """나의 회사로 볼 회사가 섰나 — 사람 · 설정이 줬거나, 알아냈거나, 그 주소록에 쓰는 사람이 있다. 안 섰으면 그 조직도를 미리 받지 않는다(남의
    회사를 통째로 받는다)."""
    got = my_company()
    return bool(os.environ.get("MAIL_COMPANY", "").strip() or got.get("company") or got.get("stands"))


def name_of(value: str) -> str:
    """회사 값(``poscochem(02)``)의 회사 이름(``poscochem``) — 사람찾기 앱의 회사 값과 같은 글자다."""
    return value.split("(", 1)[0]


def elsewhere() -> bool:
    """쓰는 사람이 묶음 표(``UNITS``)의 회사 밖 사람으로 확인됐나 — 그 로그인의 사번으로 알아 둔 회사가 다르다. 사번을 모르면 적어 둔 것을 믿는다."""
    got, number = my_company(), kept_number()
    return bool(got.get("company")) and got["company"] != DEFAULT_COMPANY and number in ("", got.get("number"))


# ── 쓰는 사람의 소속 — 어느 업무 묶음의 사람인가(``units``) ──────────────────────────────

@dataclasses.dataclass(frozen=True)
class Unit:
    """업무 묶음 하나의 소속 — ``under`` 그 조직과 그 아래 전부 · ``at`` 그 조직에 바로 든 사람만(본부장). 이름은 조직도의 부서 이름이다."""
    under: tuple[str, ...]
    at: tuple[str, ...]


# 묶음 → 소속. 열쇠는 갈 곳 표(tool-homes.conf)의 ``unit`` 줄 끝 낱말이다. 품질섹션은 기획그룹 아래지만 조직도에서 자리가 바뀌어도 빠지지 않게
# 이름으로도 든다
UNITS = {"refractory": Unit(under=("내화물사업실", "기초소재기획그룹", "기초소재품질섹션"), at=("기초소재사업본부",))}
UNITS_NONE, UNITS_UNKNOWN = "none", "unknown"
UNITS_FILE = "my-dept.json"    # 쓰는 사람의 부서 길들 — 묶음이 아니라 길을 남겨, 묶음 표가 바뀐 판도 다시 묻지 않고 새 표로 가른다
UNITS_DAYS = 1                 # 이 날 안에 물었으면 있는 세션으로 다시 안 묻는다
UNITS_TRUST_DAYS = 7           # 확인한 지 이 날이 넘은 「다른 부서」는 확인된 것으로 안 친다


def units_of(paths) -> str:
    """부서 길들(길마다 맨 위 부서부터 그 부서까지의 이름) → 든 묶음들의 열쇠(쉼표), 하나도 아니면 ``none``."""
    def holds(unit: Unit, path) -> bool:
        names = [ep_session.squash(n) for n in path]
        return any(ep_session.squash(u) in names for u in unit.under) or names[-1:] in [[ep_session.squash(a)] for a in unit.at]
    return ",".join(k for k, unit in UNITS.items() if any(holds(unit, path) for path in paths)) or UNITS_NONE


def path_names(chart, code: str) -> list[str]:
    """맨 위 부서부터 그 부서까지의 이름."""
    return [d.name for d in chart.path(code)]


def judged(paths: list, chart) -> list:
    """그 부서 길들로 소속을 가를 수 있으면 그대로, 아니면 빈 목록 — 묶음 표의 조직 이름 하나라도 조직도에 없으면(이름이 바뀌었다) 「다른 부서」라고
    말할 수 없다."""
    stands = {ep_session.squash(d.name) for d in chart.depts.values()}
    known = all(ep_session.squash(n) in stands for n in unit_names())
    return paths if known or units_of(paths) != UNITS_NONE else []


def ask_paths(book: Book) -> list[list[str]]:
    """쓰는 사람의 지금 부서 길들을 서버에 묻는다 — 메일함 파일 번호(사번)로 주소록에서 그 사람을 찾고 부서 나무에서 길을 짓는다. 부서가
    나무에 없으면 나무를 한 번 새로 받는다. 묶음의 ``at`` 조직은 명단으로도 본다 — 본부장은 「임원」과 제 본부에 함께 들어 주소록 줄만으로는 본부가
    안 보일 수 있다. 사람을 못 찾았거나, 부서 하나라도 못 세운 채 · 표의 이름이 조직도에 없는 채 어느 묶음도 아니면 빈 목록이다(「다른 부서」가 아니라 「모른다」)."""
    box = book.box                                  # 메일함을 열어야 그 주소가 선다
    number = directory.mailbox_number(book.mailbox_url)
    rows = [p for p in box.find_exact(number, book.own) if p.empno.strip() == number and not p.retired] if number else []
    if not rows:
        return []
    chart, (table, outside) = book.chart(inbox.ORG_TREE_TYPE, book.own), read_table()
    marked = len(outside)
    for p in rows:
        chart = chart_with(book, inbox.ORG_TREE_TYPE, chart, p, outside)
    if len(outside) != marked:
        save_table(table, outside)
    codes = [c for c in (tree_code(p, chart) for p in rows) if c]
    if codes and units_of([path_names(chart, c) for c in codes]) == UNITS_NONE:
        heads = {ep_session.squash(a) for unit in UNITS.values() for a in unit.at}
        codes += [d.code for d in chart.depts.values() if ep_session.squash(d.name) in heads
                  and any(m.empno.strip() == number for m in box.org_members(d.code))]
    paths = [path_names(chart, c) for c in dict.fromkeys(codes)]
    return judged(paths, chart) if all(tree_code(p, chart) for p in rows) or units_of(paths) != UNITS_NONE else []


def kept_number() -> str:
    """지금 로그인의 사번 — 이 로그인에 받아 둔 메일함 주소의 파일 번호. 받아 둔 것이 없으면 빈 글자."""
    return directory.mailbox_number(directory.kept_mailbox_url(argparse.Namespace(url="")))


def kept_paths(book: Book) -> list[list[str]]:
    """받아 둔 것만으로 본 쓰는 사람의 부서 길들 — 받아 둔 메일함 주소의 파일 번호(사번)를 사람까지 받아 둔 조직도에서 찾는다. 서버 · 세션에 안
    닿는다. 받아 둔 것이 없으면 빈 목록."""
    got = cached_org(book.own)
    number = kept_number()
    if not got or not number:
        return []
    chart = got[0]
    return judged([path_names(chart, c) for c, members in chart.members.items()
                   if c in chart.depts and any(m.empno.strip() == number and not m.retired for m in members)], chart)


def unit_names() -> list[str]:
    """묶음 표가 든 조직 이름 전부."""
    return sorted(n for unit in UNITS.values() for n in unit.under + unit.at)


@dataclasses.dataclass(frozen=True)
class Note:
    """적어 둔 소속 — ``paths`` 부서 길들 · ``at`` 그것을 확인한 때 · ``asked`` 오늘 물었나(못 세운 물음도)."""
    paths: list
    at: float
    asked: bool


def read_note(number: str) -> Note:
    """그 사번으로 적어 둔 소속 — 없거나, 다른 사람의 것이거나, 묶음 표의 이름이 그 뒤 바뀌었으면 빈 것이다."""
    got = ep_command.kept(cache_dir() / UNITS_FILE, IDENTITY_FORMAT, NO_EXPIRY, by_mtime=True)
    if not got or not number or got[0].get("number") != number or got[0].get("names") != unit_names():
        return Note([], 0.0, False)
    return Note(got[0].get("paths") or [], got[0].get("at") or 0.0, time.time() - got[1] < UNITS_DAYS * ep_command.DAY_SECONDS)


def note_paths(session_file) -> list[list[str]]:
    """그 세션으로 부서 길들을 물어(``ask_paths``) 사번과 함께 적는다. 못 세웠으면 빈 목록이고, 앞서 적은 길과 그 때를 그대로 둔 채 물은 때만 새로
    적는다(하루에 한 번만 묻게)."""
    book = Book(session_file, 0)
    learn_company(book)
    paths, number = ask_paths(book), directory.mailbox_number(book.mailbox_url)
    old = Note(paths, time.time(), True) if paths else read_note(number)
    ep_command.keep(cache_dir() / UNITS_FILE, {"format": IDENTITY_FORMAT, "number": number, "names": unit_names(), "paths": old.paths, "at": old.at})
    return paths


UNASKED = (inbox.MailboxError, Stop, OSError, ValueError)   # 소속을 못 물은 까닭들(끊긴 세션도) — 다음 길로 간다


def try_note(session_file) -> list[list[str]]:
    """그 세션으로 묻되 못 물었으면 빈 목록 — 세션 파일이 없어도."""
    try:
        return note_paths(session_file) if session_file is not None else []
    except UNASKED:
        return []


def borrowed_paths() -> tuple[list[list[str]], str]:
    """평소 Edge 의 로그인을 빌려 묻는다 — 받는 손은 새로 로그인하지 않고 창 · 탭을 안 연다. 못 빌렸거나 못 물었으면 빈 목록과 그 까닭 한 줄."""
    got = ep_session.attach()
    if not got.usable:
        return [], got.fell or (got.said.strip().splitlines() or [f"받는 손이 {got.code} 으로 끝났다"])[-1]
    return try_note(got.file), "빌린 로그인을 주소록이 받지 않았거나 이 사람을 못 찾았다"


def my_units() -> tuple[str, str]:
    """쓰는 사람의 묶음과, ``unknown`` 이면 못 가린 까닭 한 줄(가렸으면 빈 글자) — 있는 세션으로 물은 것(하루에 한 번) · 요즘(``UNITS_TRUST_DAYS``)
    확인한 것 · 평소 Edge 의 로그인으로 물은 것 순으로 처음 선 답. 다 못 서면 오래된 기록과 받아 둔 조직도를 보되, 거기서 나온 「다른 부서」는 그 뒤
    옮겨 왔을 수 있어 ``unknown`` 으로 낸다. 평소 Edge 는 요즘 확인한 것이 없을 때만 본다 — 밤마다 도는 설치가 쿠키를 읽지 않게.
    다른 회사 사람으로 확인됐으면(``elsewhere``) 묻지 않고 ``none`` 이다 — 묶음은 다 한 회사의 조직이다."""
    note = read_note(kept_number())
    recent = note.paths if time.time() - note.at < UNITS_TRUST_DAYS * ep_command.DAY_SECONDS else []
    known, fell = ([] if note.asked else try_note(ep_session.known_file())) or recent, ""
    if not known and not elsewhere():
        known, fell = borrowed_paths()
    if elsewhere():
        return UNITS_NONE, ""
    if known:
        return units_of(known), ""
    seen = note.paths or kept_paths(Book(None, 0))
    old = units_of(seen)
    if old != UNITS_NONE:
        return old, ""
    then = f"이 PC 에 남은 기록은 다른 부서지만 {UNITS_TRUST_DAYS} 일 안에 확인한 것이 아니고, " if seen else ""
    return UNITS_UNKNOWN, f"{then}사내 세션으로도 평소 Edge 의 로그인으로도 소속을 못 물었다 ({fell})"


# ── 사람이 읽는 줄 · 명령 ──────────────────────────────────────────────────────────

def identity_line(got: dict) -> str:
    """신원 한 줄 — 사람이 읽는 꼴. 담당업무는 출처를 단다."""
    state = got.get("state")
    if state == SEVERAL:
        return f"{got['addr']} — 여럿({got['candidates']} 명 · {got.get('company') or got.get('branch')}) — 고르지 않았다"
    if state != FOUND:
        return f"{got['addr']} — {state}"
    grade = f"{got['grade']}({got['level']})" if got.get("level") else got.get("grade")
    duty = f"담당 {got['duty']}({got['duty_from']})" if got.get("duty") else ""
    marks = [m for m, on in (("장", got.get("is_boss")), ("퇴직", got.get("retired"))) if on]
    return " · ".join(x for x in (got["addr"], got["name"], got["path"], grade, got.get("job_title"), *marks, got.get("location"), duty,
                                  got["branch"]) if x)


def cmd_lookup(args) -> int:
    """lookup — 표준 입력의 주소들의 신원 JSON 한 장. 세션 파일은 있는 그대로만 쓴다(로그인 손을 안 띄운다)."""
    book = Book(ep_session.known_file(), args.most)
    book.live = book.session_file is not None
    people = identities(book, ep_command.text_lines(sys.stdin.read()))   # 한 줄에 하나 — 글 파일의 줄 꼴
    print(json.dumps({"format": IDENTITY_FORMAT, "session": book.live, "asked": book.asked, "people": people}, ensure_ascii=False))
    if book.live or all(v["state"] != UNKNOWN for v in people.values()):
        return EXIT_OK
    if book.stop is not None:
        print(book.stop.said(), file=sys.stderr)   # 표준 출력은 JSON 한 장이다
        return book.stop.code
    return EXIT_SESSION


def cmd_show(args) -> int:
    """show — 준 주소들의 신원을 한 줄씩. 세션이 끊겼으면 다시 받는다. 주소가 아닌 값이 하나라도 있으면 아무것도 안 묻고 멈춘다."""
    if odd := [a for a in args.addr if "@" not in a]:
        print(f"주소가 아니다: {' · '.join(odd)}. 다음: 이름 · 사번은 directory.py find --name 으로 찾고, 여기에는 메일 주소만 준다")
        return EXIT_ARGS

    def once(session_file):
        book = Book(session_file, args.most)
        got = identities(book, args.addr)
        if not book.live:
            raise book.stop or inbox.SessionExpired("사내 세션이 끊겼다")
        for v in got.values():
            print(identity_line(v))
    ep_session.session_first(once, expired=(inbox.SessionExpired, findpeople.SessionExpired))
    return EXIT_OK


def cmd_units(args) -> int:
    """units — 쓰는 사람의 묶음을 끝 줄 하나로. 못 가렸으면 그 앞에 까닭 줄(``why|``)을 내고 3."""
    got, why = my_units()
    if why:
        print(f"why|{why}")
    print(f"units|{got}")
    return EXIT_SESSION if got == UNITS_UNKNOWN else EXIT_OK


PULLED_NONE = ("없음 — 새로 받을 조직도가 없다(관리자가 조직도 판을 바꾼 뒤에만 다시 받는다). 방금 바뀐 인사는 directory.py find --name <주소> 로 "
               "본다")


def cmd_pull(args) -> int:
    """pull — 사람까지 미리 받는 판 가운데 낡은 것을 받는다. ``--unattended`` 면 세션 파일을 있는 그대로만 쓰고(로그인 손을 안 띄운다),
    아니면 세션이 끊겼을 때 다시 받는다."""
    failed: list = []

    def once(session_file):
        book = Book(session_file, 0)
        learn_company(book)
        done, failed[:] = pull(book, PULL_UNATTENDED_MOST if args.unattended else None)
        print("받았다: " + (" · ".join(f"{c}({t})" for t, c in done) if done else "없음" if failed else PULLED_NONE))
        for tree, company, why in failed:
            print(f"못 받았다: {company}({tree}) — {why}")
    if args.unattended and not (read_note(kept_number()).asked and my_company()):
        try_note(ep_session.known_file())   # 낮에 산 세션이 있을 때 적어 둔다 — 설치는 세션이 끊긴 새벽 · 로그온에 돈다
    if args.unattended and not stale_ahead(Book(None, 0), {}):
        print("받았다: 없음 — 미리 받는 조직도가 다 지금 조직도 판이다")   # 서버 · 세션에 안 닿는다 — 사람 없는 판이 판마다 불러도 공짜다
        return EXIT_OK
    if args.unattended:
        file = ep_session.known_file()
        if file is None:
            print(f"사내 세션 파일이 없다 — 사람 없이 도는 판은 로그인하지 않는다. {ep_command.next_ep_login()}")
            return EXIT_SESSION
        once(file)
    else:
        ep_session.session_first(once, expired=(inbox.SessionExpired,))
    return EXIT_TOOL if failed else EXIT_OK


def parser() -> argparse.ArgumentParser:
    """명령의 인자 표."""
    p = argparse.ArgumentParser(prog="identity.py", description="주소 → 보낸 사람 신원(회사 · 부서 경로 · 직급 · 직책 · 담당업무) — 읽기만 한다")
    sub = p.add_subparsers(dest="command", required=True, metavar="<명령>")
    q = sub.add_parser("lookup", help="표준 입력의 주소들(한 줄에 하나) → 신원 JSON — 사람 없이 도는 쪽이 부른다")
    q.add_argument("--most", type=int, default=LOOKUP_MOST, help=f"서버에 묻는 주소의 위(기본 {LOOKUP_MOST}) — 나머지는 「모름」, 다음 부름이 묻는다")
    q.set_defaults(fn=cmd_lookup)
    q = sub.add_parser("show", help="주소들의 신원을 한 줄씩")
    q.add_argument("addr", nargs="+")
    q.add_argument("--most", type=int, default=LOOKUP_MOST)
    q.set_defaults(fn=cmd_show)
    q = sub.add_parser("pull", help="사람까지 미리 받는 조직도(나의 회사 · 포스코홀딩스) 가운데 지금 조직도 판으로 안 받은 것을 받는다")
    q.add_argument("--unattended", action="store_true", help="사람 없이 도는 쪽이 부를 때 — 로그인 손을 안 띄우고, 세션이 없으면 3")
    q.set_defaults(fn=cmd_pull)
    q = sub.add_parser("units", help="쓰는 사람이 어느 업무 묶음의 소속인가 — 끝 줄 「units|<묶음 · none · unknown>」(unknown 이면 그 앞에 「why|<까닭>」). 설치기가 부른다")
    q.set_defaults(fn=cmd_units)
    return p


def main(argv=None) -> int:
    """명령 입구 — 인자를 받아 하위 명령에 넘긴다. 세션이 없거나 끊겼으면 3(받는 손의 고장이면 1)."""
    ep_command.utf8_out()
    args = parser().parse_args(argv)
    if getattr(args, "most", 0) < 0:
        print("--most 는 0 이상이다")
        return EXIT_ARGS
    try:
        return args.fn(args)
    except ep_session.NoSession as exc:   # 받는 손이 못 섰다 — 종료 값과 말은 사내 앱 명령의 한 자리(ep_command.no_session)
        stop = ep_command.no_session(exc.got)
        print(stop)
        return stop.code
    except (inbox.SessionExpired, findpeople.SessionExpired) as exc:
        print(f"{exc}. {ep_command.next_ep_login()}")
        return EXIT_SESSION
    except Stop as stop:
        print(stop.said())
        return stop.code


if __name__ == "__main__":
    sys.exit(main())
