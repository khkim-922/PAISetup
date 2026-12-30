"""보고를 짓기 앞서 챙긴 메일 · 첨부 · 휴가를 적어 두고 꺼내 준다 — 어떤 메일을 「사용자께 온 말」로 치나(받는 사람 칸) · 어떤 메일의 첨부를 미리 안 여나(스무 분 이상이 함께 받음 · 시스템이 보냄) · 한 판에 메일 몇 통까지 읽나 · 챙긴 것을 몇 시간까지 믿나 · 그때가 휴가인가가 여기서
정해진다. 챙기는 일은 `ahead` 가 한다. 그때 누가 쉬시나도 여기에 묻는다(`Ahead.my_leave` · `Ahead.leave_of`)."""

from __future__ import annotations

import datetime as dt
import pathlib
import re
import shutil
from dataclasses import asdict, dataclass, field

import cli
import clock as T
import store as S
from company import NO_LOGIN, Letter, leaves, me
from opened import ECM_SHUT, Doc
from senders import SHUT, name_of

SHELF, RECORD = "ahead", "ahead.json"            # 사용자 폴더 안의 자리 · 챙긴 것의 기록
TO_ME = "받는 사람"                              # 메일 손이 대는 받으신 칸 — 참조 · 배포 목록과 가른다
MANY = 20                                       # 이만큼 이상이 함께 받은 메일은 돌린 글이다 — 첨부를 미리 안 열고, 약속을 저절로 안 넣는다
MAILS_MOST = 120                                # 한 판에 읽는 메일
TEXT_MOST = 20000                               # 메일 하나에서 남기는 글자
GOOD_FOR = dt.timedelta(hours=6)                # 챙긴 것을 보고의 마무리가 믿는 동안
MACHINE = re.compile(r"no-?reply|do-?not-?reply|(?:^|[-._<])(?:notice|admin|system|newsletter|webmaster|mailer|alarm|security|help(?:desk)?)[-._]?[^@]*@", re.I)
DECOR = re.compile(r"^image\d{3}\.\w+$|\.(?:ics|vcf)$", re.I)   # Outlook 이 글 속 그림에 붙이는 이름(세 자리 수) · 초대 조각 — 읽을 첨부가 아니다. 휴대폰 사진은 `image0.jpeg` 꼴이라 첨부로 센다
NOT_AHEAD = "여럿이 함께 받았거나 시스템이 보낸 메일이라 열지 않았습니다"   # 미리 안 여는 첨부의 까닭


@dataclass
class Paper(Doc):
    """챙긴 첨부 하나 — `Doc` 의 칸(자리는 온 경로다)에, 문서함 열쇠 · 연 때 · 아직 안 열렸나(차례를 기다리거나 세션이 끊겼다)."""
    key: str = ""
    opened: str = ""
    waits: bool = False


@dataclass
class Mail:
    """앞으로 온 메일 한 통 — `Letter` 의 칸에, 첨부와 지난 보고가 그 첨부를 못 보고 지어 이어받았나, 챙길 때 본 보낸 분의 사이(`senders` 의 것)."""
    unid: str
    title: str
    sender: str
    at: str
    role: str
    people: list[str] | None
    files: list[str]
    text: str
    docs: list[Paper] = field(default_factory=list)
    late: bool = False
    how: str = ""

    @property
    def who(self) -> str:
        """보낸 분의 이름 — 이름이 없으면 주소."""
        return name_of(self.sender) or self.sender

    @property
    def mine(self) -> bool:
        """사용자께 온 말인가 — 받는 사람 칸으로 왔다. 함께 받은 분이 많아도 그렇다."""
        return self.role == TO_ME

    @property
    def machine(self) -> bool:
        """시스템의 주소에서 왔나 — 보고에 줄마다 설 일은 아니고, 안 선 것은 「훑고 넘긴 메일」이 이름을 댄다."""
        return bool(MACHINE.search(self.sender))

    @property
    def spread(self) -> bool:
        """돌린 글인가 — 시스템이 보냈거나 여럿이 함께 받았다. 첨부를 미리 안 연다."""
        return self.machine or len(self.people or ()) >= MANY


@dataclass
class Ahead:
    """챙긴 것 — 어느 때부터 · 언제 시작했나 · 메일들 · 휴가와 그 가운데 못 읽은 것의 말(내 것 `mine_why` · 남의 것까지 `away_why`) · 나(이름 · 주소) ·
    넘쳐 못 읽은 메일 수 · 글을 못 읽은 메일의 번호 · 못 챙긴 까닭들 · 메일을 다 읽었나 · 다 됐나."""
    since: str = ""
    started: str = ""
    mails: list[Mail] = field(default_factory=list)
    mine_away: list[dict] = field(default_factory=list)
    others_away: list[dict] = field(default_factory=list)
    mine_why: str = ""
    away_why: str = ""
    me: dict = field(default_factory=dict)
    skipped: int = 0
    unread: list[str] = field(default_factory=list)
    why: str = ""
    read: bool = False                           # 메일의 글을 다 읽었나 — 첨부를 받기 전에 선다
    listed: bool = False                         # 메일을 다 읽고 첨부를 다 받았나 — 이때부터 무엇이 급한지 안다
    done: bool = False

    def of(self, unid: str) -> Mail | None:
        """그 번호의 메일 — 안 챙겼으면 None."""
        return next((m for m in self.mails if m.unid == unid.upper()), None)

    def stuck(self, why: str) -> None:
        """못 챙긴 까닭 하나를 더한다 — 앞의 까닭을 안 덮고, 같은 까닭은 한 번만 선다."""
        if why not in self.why:
            self.why = " · ".join(filter(None, (self.why, why)))

    def take_leaves(self) -> None:
        """오늘부터 걸린 휴가를 읽는다 — 못 읽은 것이 하나라도 있으면 까닭을 남긴다(「휴가인 분이 없다」가 아니다). 내 것에서 멈췄으면 같은 앱인 남의 것도 안 묻는다."""
        today, others = f"{T.seoul_now():%Y-%m-%d}", ""
        try:
            self.mine_away, self.mine_why = leaves(today, True)
        except cli.Stop as stop:
            self.mine_why = self.away_why = stop.line
            return
        try:
            self.others_away, others = leaves(today, False)
        except cli.Stop as stop:
            others = stop.line
        self.away_why = " · ".join(filter(None, (self.mine_why, others)))

    def my_leave(self, start: dt.datetime, end: dt.datetime) -> str:
        """그때 내 휴가의 말 — 쉬지 않으면 빈 글."""
        return next((part_words(x) for x in self.mine_away if covers(x, start, end)), "")

    def leave_of(self, name: str, start: dt.datetime, end: dt.datetime) -> str:
        """그분이 그때 휴가면 그 말 — 아니면 빈 글."""
        return next((f"{span(x)} 휴가" for x in self.others_away if x.get("who") == name and covers(x, start, end)), "")


# ── 휴가 하나 ────────────────────────────────────────────────────────────────

def covers(leave: dict, start: dt.datetime, end: dt.datetime) -> bool:
    """그 휴가가 그때에 걸리나 — 시각이 든 휴가(반차 · 시간 휴가)는 그 시각과, 종일은 그날과 견준다."""
    if not str(leave.get("from")) <= f"{start:%Y-%m-%d}" <= str(leave.get("to")):
        return False
    hours = str(leave.get("hours") or "").split("~")
    return leave.get("part") == "종일" or len(hours) != 2 or (f"{start:%H:%M}" < hours[1] and f"{end:%H:%M}" > hours[0])


def part_words(leave: dict) -> str:
    """하루의 어느 동안인가 — 「오전 09:00~13:00」."""
    return " ".join(filter(None, (str(leave.get("part") or ""), str(leave.get("hours") or ""))))


def span(leave: dict) -> str:
    """휴가 하나의 때 — 「12월 28일–12월 29일 종일」."""
    a, b = str(leave.get("from")), str(leave.get("to"))
    days = f"{int(a[5:7])}월 {int(a[8:10])}일" + ("" if a == b else f"–{int(b[5:7])}월 {int(b[8:10])}일")
    return " ".join(filter(None, (days, part_words(leave))))


# ── 기록 ────────────────────────────────────────────────────────────────────

def place_of(folder: pathlib.Path, unid: str) -> pathlib.Path:
    """그 메일의 첨부를 푸는 폴더."""
    return folder / SHELF / unid[:8].lower()


def may_open_now(why: str, ecm: bool) -> bool:
    """그때는 못 열었어도 지금은 열릴 수 있는 까닭인가 — 모르던 주소 · 꺼 두신 문서함 · 없던 로그인은 그사이 바뀌고, 미리 안 연 것은 고르면 연다."""
    return why in (*SHUT.values(), NOT_AHEAD) or (ecm and why.startswith((ECM_SHUT, NO_LOGIN)))


def opened_ahead(folder: pathlib.Path, place: pathlib.Path, unid: str, ecm: bool) -> list[Doc]:
    """먼저 열어 둔 그 메일의 첨부를 `place` 로 옮겨 온다 — 문서함 문서를 두 번 열지 않게. 다 열리지 않았거나, 지난 보고에서 넘어와 이미 본 첨부를 뗀 메일이면
    빈 목록(받는 쪽이 새로 연다)."""
    a = load(folder)
    m = a.of(unid) if a else None
    if m is None or m.late or not m.docs or any(d.waits or may_open_now(d.why, ecm) for d in m.docs):
        return []
    src = place_of(folder, unid)
    try:
        shutil.copytree(src, place, dirs_exist_ok=True)
        return [Doc(d.name, *(pathlib.Path(x).relative_to(src).as_posix() if x else "" for x in (d.text, d.original)), d.why) for d in m.docs]
    except (OSError, ValueError):
        return []


def load(folder: pathlib.Path) -> Ahead | None:
    """챙긴 것 — 없거나 꼴이 아니면 None."""
    try:
        got = S.read_json(folder / SHELF / RECORD)
        return None if got is None else Ahead(**{**got, "mails": [Mail(**{**m, "docs": [Paper(**d) for d in m["docs"]]}) for m in got["mails"]]})
    except (S.Unreadable, TypeError, KeyError):
        return None


def save(folder: pathlib.Path, a: Ahead) -> None:
    """지금까지 챙긴 것을 적는다."""
    S.write_json(folder / SHELF / RECORD, asdict(a))


def now_or_fresh(folder: pathlib.Path) -> Ahead:
    """지금 믿을 만한 것 — 몇 시간 안에 챙긴 것, 없으면 휴가와 나만 새로 읽은 빈 것."""
    a = load(folder)
    at = T.parse(a.started) if a else None
    if at and T.seoul_now() - at < GOOD_FOR:
        return a
    a = Ahead()
    a.take_leaves()
    a.me = me()
    return a


def mail_from(got: Letter) -> Mail:
    """읽은 메일 한 통을 기록의 꼴로."""
    return Mail(got.unid.upper(), got.title, got.sender, got.at, got.role, None if got.people is None else list(got.people),
                [n for n in got.files if not DECOR.search(n)], got.text[:TEXT_MOST])
