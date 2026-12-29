"""함께 하는 일의 장부(``jobs.json``) — 일마다 허락한 한 장, 함께 하는 분들, 함께 쓰는 폴더의 파일이 어디까지 오갔나를 든다. 프로그램이 다시 떠도 잇는다. 방에도 망에도 폴더에도 안 닿는다.

부르는 꼴::

    book = Book()
    job = book.add(Job(…))                                    # 나머지는 ``agent_rows`` 의 장부다
    book.wanted(job, people) · book.called(job, people)       # 모실 분들을 더한다 · 모신 분들을 뺀다
    book.owes(job, line, who, rel, sha, bases, path)          # 그 줄로 파일 하나가 왔다 — 아직 폴더에는 안 놓았다
    book.settled(job, x)                                      # 온 것(``owed`` 의 하나)을 놓았거나 놓을 것이 아니다 — 그 줄의 상대가 그 판을 가진 줄 안다
    book.dropped(job, x)                                      # 놓지 않고 버린다
    book.relined(job, 칸=값, …)                               # 줄이 바뀌었다 — 줄마다 세던 것을 비우고 그 칸들을 고친다
    book.saw(job, have) · book.gave(job, line, key, sha)      # 폴더에 지금 있는 것 · 그 줄로 그 판을 보냈다
    book.knows(job, line, same)                               # 그 줄의 상대도 똑같이 가진 것 — 이때부터 파일이 오간다
    key(rel)                                                  # 파일 하나의 열쇠 — 윈도는 대소문자만 다른 이름을 한 파일로 본다

파일 하나의 판은 그 내용의 지문(sha)이다. ``agreed`` 는 줄마다 상대가 가진 줄 아는 판이고, 보낼 때 함께 적어(``bases``) 받는 쪽이 그 사이 고쳤는지를 가린다. 막 이은 줄이라 상대가 무엇을 가졌는지
모르면 이 파일이 거쳐 온 판들(``past``)을 적는다 — 리더가 바뀌는 사이 꺼져 있던 PC 의 묵은 판이 새로 고친 것으로 안 읽힌다.
"""

from __future__ import annotations

import pathlib
import time
from dataclasses import dataclass, field

from agent_rows import Rows

MOST_PAST = 20                              # 파일마다 기억하는 지난 판의 끝
NEW, ON, CLOSING, OVER = "new", "on", "closing", "over"      # 켠 사람의 허락을 기다린다 · 함께 하는 중이다 · 허락은 끝났고 그 전에 둔 파일을 건네는 중이다 · 끝났거나 빠졌다
JOIN, LEAD, END = "join", "lead", "end"      # 켠 사람에게 여쭙는 것 — 이 일을 함께 할까 · 리더를 맡을까 · 모두에게서 끝낼까


@dataclass
class Job:
    id: str                                 # 함께 하는 분들의 에이전트만 안다 — 이것을 대면 이미 허락받은 그 일이다
    name: str                               # 이 PC 에서 부르는 이름 — 폴더의 이름과 같다
    conv: str                               # 이 일을 여쭙고 알리는 방
    leads: bool
    sheet: dict                             # 허락한 한 장(``agent_job_sheet.Sheet`` 의 칸들)
    lead: list[str]                         # 리더의 (계정 id, 이름)
    me: list[str]
    line: str = ""                          # (리더가 아니면) 리더와 잇는 줄(``agent_link_book``)의 id
    people: list[list] = field(default_factory=list)       # 나를 뺀 분들 — (계정 id, 이름, 들어왔나)
    wants: list[list] = field(default_factory=list)        # (리더) 아직 줄을 안 세운, 모실 분들 — 꼴은 ``people`` 과 같다
    heir: str = ""                          # (리더) 리더를 맡아 달라고 여쭐 분의 계정 id
    state: str = NEW
    at: float = field(default_factory=time.time)
    ended: float = 0.0
    closed: float = 0.0                     # 허락이 끝난 때 — 이 뒤에 고친 파일은 안 보낸다
    parting: str = ""                       # 다 건넨 뒤 상대에게 알릴 상태(``agent_link_book``) — 알릴 것이 없으면 ""
    question: str = JOIN                    # 여쭙고 있거나 여쭐 것 — 없으면 ""
    asked: int = 0                          # 그 글의 id — 아직 안 섰으면 0
    told: list[int] = field(default_factory=list)          # 이 일로 켠 사람에게 여쭌 글들의 id
    extra: list[str] = field(default_factory=list)         # 켠 사람이 허락하며 붙이신 조건
    folder: str = ""
    again: bool = False                     # (리더가 아니면) 이미 함께 하다가 새 리더의 줄로 옮겼다
    have: dict[str, list] = field(default_factory=dict)    # 열쇠 → (폴더 안 자리, 크기, 고친 때, 지문)
    agreed: dict[str, dict[str, str]] = field(default_factory=dict)      # 줄 → 열쇠 → 지문. 여기 없는 줄로는 파일을 안 보낸다
    past: dict[str, list[str]] = field(default_factory=dict)             # 열쇠 → 이 PC 가 아는 지난 판들의 지문
    sent: dict[str, list[str]] = field(default_factory=dict)      # (리더가 아니면) 열쇠 → 내가 고쳐 보냈고 리더가 봤다는 표시가 아직 없는 판과, 그 앞 판들
    crossed: list[str] = field(default_factory=list)       # (리더면) 내가 보낸 것과 엇갈려 온 파일의 「줄/열쇠」 — 상대는 제 것을 내가 봤는지 몰라 들고만 있으니, 같아도 다시 보낸다
    owed: dict[str, dict] = field(default_factory=dict)    # 왔지만 아직 폴더에 못 놓은 것
    moved: float = 0.0                      # 파일이 마지막으로 오간 때

    @property
    def over(self) -> bool:
        return self.state == OVER

    @property
    def live(self) -> bool:
        return self.state == ON

    @property
    def done(self) -> bool:
        return self.state in (CLOSING, OVER)


def key(rel: str) -> str:
    return rel.casefold()


class Book(Rows[Job]):
    file, row = "jobs.json", Job

    def wanted(self, job: Job, people: list[list]) -> None:
        with self._held:
            self.write(job, wants=[*job.wants, *people])

    def called(self, job: Job, people: list[list]) -> None:
        with self._held:
            self.write(job, wants=[x for x in job.wants if x not in people])

    def owes(self, job: Job, line: str, who: str, rel: str, sha: str, bases: list[str], path: pathlib.Path) -> None:
        """같은 줄로 온 같은 파일의 앞 판이 아직 안 놓였으면 새 판이 그 자리를 잇는다 — 앞 판의 ``bases`` 까지가 이 판의 앞이다."""
        with self._held:
            id = f"{line}/{key(rel)}"
            before = job.owed.pop(id, None)
            job.owed[id] = {"line": line, "who": who, "rel": rel, "sha": sha, "bases": [*(before["bases"] if before else []), *bases], "path": str(path), "held": False}
            self.save()
        if before and before["path"] != str(path):      # 다시 떠서 같은 것을 다시 볼 수 있다
            _gone(before)

    def settled(self, job: Job, x: dict) -> None:
        with self._held:
            k = key(x["rel"])
            if theirs := job.agreed.get(x["line"]):    # 그 사이 줄이 바뀌었으면 새 줄에서 처음부터 다시 맞춘다
                if job.leads and theirs.get(k, x["sha"]) not in (x["sha"], *x["bases"]):
                    job.crossed.append(f"{x['line']}/{k}")
            if theirs is not None:
                theirs[k] = x["sha"]
            job.past[k] = [*job.past.get(k, []), *x["bases"], x["sha"]][-MOST_PAST:]
            if k in job.sent and job.sent[k][0] in x["bases"]:
                del job.sent[k]
            job.moved = time.time()
        self.dropped(job, x)

    def dropped(self, job: Job, x: dict) -> None:
        with self._held:
            id = f"{x['line']}/{key(x['rel'])}"
            if job.owed.get(id) is x:                  # 놓는 사이 더 새 판이 왔으면 그것이 이 자리에 있다
                del job.owed[id]
            self.save()
        _gone(x)

    def saw(self, job: Job, have: dict[str, list]) -> None:
        with self._held:
            if job.have != have:
                for k, (*_, sha) in job.have.items():
                    if k in have and have[k][3] != sha:
                        job.past[k] = [*job.past.get(k, []), sha][-MOST_PAST:]
                job.have = have
                self.save()

    def gave(self, job: Job, line: str, key: str, sha: str, bases: list[str]) -> None:
        with self._held:
            if line in job.agreed:
                job.agreed[line][key], job.moved = sha, time.time()
                if not job.leads:
                    job.sent[key] = [sha, *bases]
                job.crossed = [x for x in job.crossed if x != f"{line}/{key}"]
                self.save()

    def relined(self, job: Job, **how: object) -> None:
        self.write(job, agreed={}, owed={}, sent={}, crossed=[], **how)

    def knows(self, job: Job, line: str, same: dict[str, str]) -> None:
        with self._held:
            job.agreed[line] = dict(same)
            self.save()


def _gone(x: dict) -> None:
    pathlib.Path(x["path"]).unlink(missing_ok=True)
