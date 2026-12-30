"""회의 하나에 모은 자료에 번호를 단다 — 같은 문서를 하나로 세고, 첨부를 붙어 온 메일에 매고, 다시 챙겨도 지은 글이 댄 번호가 다른 자료를 가리키지 않게 한다. 파일에도 회사에도 닿지 않는다."""

from __future__ import annotations

import re
from dataclasses import dataclass, field

from meeting_find import Meeting
from meeting_sources import BEFORE, EVENT, FILE, MAIL, MET, SHELVED, Source


@dataclass
class Bundle:
    """한 회의의 자료 — 묶음 이름 · 회의 · 사용자({name, email}) · 자료들 · 못 본 것의 말 · 이름이 비슷한 다른 채팅방 · 챙긴 때 · 메일함을 언제까지 봤나(못 봤으면 빈 글) · 메일함 주소 · 부를 이름표(주소 → 「이름 직책」) · 부서(주소 → 부서) · 같은 때에 겹친 일정의 말."""
    id: str
    meeting: Meeting
    me: dict
    sources: list[Source]
    lost: list[str]
    rooms: list[str]
    made: str
    seen: str = ""
    mailbox: str = ""
    called: dict[str, str] = field(default_factory=dict)
    depts: dict[str, str] = field(default_factory=dict)
    clash: list[str] = field(default_factory=list)

    def of(self, key: str) -> Source | None:
        """그 번호의 자료."""
        return next((s for s in self.sources if s.id == key), None)

    def kind(self, head: str) -> list[Source]:
        """그 갈래(번호의 머리)의 자료들."""
        return [s for s in self.sources if s.kind == head]

    def add(self, found: list[Source]) -> list[Source]:
        """새 자료를 번호를 달아 더한다 — 이미 든 것은 그 번호의 것을 낸다."""
        out = []
        for s in found:
            old = next((x for x in self.sources if x.kind == s.kind and x.key == s.key or same_doc(x, s)), None)
            if old is None:
                s.id = next_id(self.sources, s.kind)
                self.sources.append(s)
            out.append(old or s)
        return list({s.id: s for s in out}.values())

    def docs(self) -> list[Source]:
        """첨부와 문서함 문서 — 한 문서(`same_doc`)가 메일에도 붙어 오고 문서함에도 있으면 하나로 센다. 연 쪽, 아직 열 수 있는 쪽의 차례로 남는다."""
        out: list[Source] = []
        for s in sorted((*self.kind(FILE), *self.kind(SHELVED)), key=lambda s: (not s.text, not s.waits)):
            if not any(same_doc(x, s) for x in out):
                out.append(s)
        return out

    def open_twin(self, s: Source) -> Source | None:
        """아직 안 연 문서 `s` 와 같은 문서를 다른 번호로 연 것."""
        return None if s.text else next((x for x in self.sources if x.text and same_doc(x, s)), None)

    def attach(self, mail: str, files: list[Source]) -> list[Source]:
        """메일 하나의 첨부를 더한다 — 이름만 대어 둔 것이 있으면 그 번호에 채운다."""
        named, out = [x for x in self.sources if x.of == mail], []
        for f in files:
            if old := next((x for x in named if x.label == f.label), None):
                named.remove(old)                  # 이름이 같은 첨부가 둘이면 차례대로 짝짓는다
                vars(old).update({**vars(f), "id": old.id})
            else:
                f.id = next_id(self.sources, FILE)
                self.sources.append(f)
            out.append(old or f)
        return out

    def take(self, opened: list[Source]) -> list[Source]:
        """다른 사본에서 편 것들을 옮겨 적는다 — 첨부의 번호는 여기서 다시 달아, 그사이 다른 손이 더한 것과 안 겹친다."""
        out, fresh = [], []
        for s in opened:
            at = self.of(s.id)
            if at and at.of == s.of and (s.kind != FILE or at.label == s.label):
                vars(at).update(vars(s))
                out.append(at)
            else:
                fresh.append(s)
        return out + (self.attach(fresh[0].of, fresh) if fresh else [])

    def call(self, name: str, address: str = "") -> str:
        """그분을 부르는 말 — 주소록의 직책까지. 주소를 모르면(부르신 분은 예약에 이름만 온다) 이 회의에 모이는 분에서, 거기 없으면 찾아 둔 분 모두에서 이름으로 찾고, 그 이름이 여럿이면 다 댄다."""
        seats = [address] if address else [p["email"] for p in self.meeting.people if p["name"] == name and p.get("email")]
        said = [self.called.get(a.casefold(), name) for a in seats] or [x for x in self.called.values() if x == name or x.startswith(f"{name} ")]
        return " 또는 ".join(dict.fromkeys(said)) or name

    def about(self, s: Source) -> list[str]:
        """메일을 보낸 분의 직책 · 부서와, 이 회의의 것인지를 가를 사실의 줄들."""
        dept = f" · {self.depts[s.address]}" if self.depts.get(s.address) else ""
        return ([f"- 보낸 분: {self.called[s.address]}{dept}"] if s.address in self.called else []) + s.whose()


def same_doc(one: Source, other: Source) -> bool:
    """한 문서인가 — 문서함의 열쇠가 같거나, 첨부와 문서함 문서의 이름이 같고 둘 다 열어 본 글이 같다. 이름만 같으면 고친 판이거나 다른 문서일 수 있다."""
    kinds = {one.kind, other.kind}
    alike = one.label == other.label and one.text and other.text and told(one.text) == told(other.text)
    return kinds <= {FILE, SHELVED} and (bool(one.key) and one.key == other.key or kinds == {FILE, SHELVED} and bool(alike))


def told(text: str) -> str:
    """연 글에서 파일 이름의 줄을 뺀 속 — 같은 문서도 받은 자리마다 파일 이름이 다르다."""
    return re.sub(r"\A# .*\n", "", text).strip()


# ── 번호 ───────────────────────────────────────────────────────────────────

def next_id(rows: list[Source], head: str) -> str:
    """그 갈래의 다음 번호 — 한 번 단 번호는 다시 안 쓴다."""
    return f"{head}{1 + max((int(s.id[1:]) for s in rows if s.kind == head), default=0)}"


def marks(rows: list[Source]) -> list[tuple]:
    """자료마다 다시 챙겨도 같은 표지 — 첨부는 붙어 온 메일과 이름, 나머지는 열쇠다. 이름이 같은 첨부가 둘이면 차례로 가른다."""
    mail, out = {s.id: s.key for s in rows if s.kind == MAIL}, []
    for s in rows:
        said = (FILE, mail.get(s.of, ""), s.label) if s.kind == FILE else (s.kind, s.key)
        out.append((*said, sum(1 for x in out if x[:-1] == said)))
    return out


def carried(old: list[Source], fresh: list[Source]) -> list[Source]:
    """다시 챙긴 자료(메일이 제 첨부보다 앞선다)에 앞서 단 번호를 그대로 둔다 — 지어 둔 글이 댄 근거가 다른 자료를 가리키지 않게. 앞서 글까지 편 것과 더 찾아 둔 것도 남는다.
    일정은 지금 선 것만이다."""
    held, ids, out = dict(zip(marks(old), old, strict=True)), {}, []     # ids — 새로 챙긴 번호 → 둘 번호
    for mark, s in zip(marks(fresh), fresh, strict=True):
        was = held.pop(mark, None)
        ids[s.id] = was.id if was else next_id([*old, *out], s.kind)
        if was and was.text and not s.text:
            out.append(was)
        else:
            s.id, s.of = ids[s.id], ids.get(s.of, s.of)
            out.append(s)
    return out + [s for s in held.values() if s.kind not in (EVENT, BEFORE, MET)]
