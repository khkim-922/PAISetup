"""파견마다의 폴더에서 파견서와, 그 대화의 번호 · 읽은 데 · 밀린 말 · 열린 여쭘을 들고 낸다.

부르는 꼴::

    sheets = every() · sheet = one(id)      # 거둔 것까지. 못 읽는 파견서의 까닭까지는 ``every_and_broken()``
    with writing():                          # 명령과 지켜보는 손은 다른 프로그램이다 — 파견서를 고치는 동안 쥔다
        id = fresh("안내이")                  # 새 파견의 폴더 이름
        write(sheet, "켠 사람", "보냈다")      # 파견서를 적고 바꾼 기록에 한 줄을 더한다
    state = State.of(id) · with edit(id) as state: …      # ``run.json`` — 파견을 세우는 쪽이 처음 한 번 적고, 그 뒤로는 지켜보는 손만 고친다. 다른 프로그램은 쪽지(``dispatch_note``)로 건넨다
    forget(id, posts)                        # 밀린 말과 못 올린 글(``posts`` 면 글은 둔다)을 버린다 — 끈 사이의 것이 다시 켠 뒤에 안 나가게
    told_to(id, text, by, wakes)             # 그 파견의 대화에 말을 건넨다 — 누구의 허락으로 읽나와, 그 말로 차례를 여나. 지켜보는 손만 부른다. 지휘소면 ``told_hub(text, by, wakes)``
    folder(id)                               # 그 파견의 폴더
    swap(path, text) · text = swapped(path)  # 다른 프로그램과 주고받는 글 하나를 갈아 끼우고 읽는다 — 갈아 끼운 파일은 ``swapped`` 로만 읽는다
    helps(sheet)                             # 다른 대화가 맡긴 일을 하고, 마쳐도 남아 다음 일을 받는 대화인가
    based(sheet)                             # 그 자리의 기본 권한을 채운 파견서 — 권한의 기본은 여기 한 곳이 정한다
    reweighed(sheet, weight)                 # 이미 보낸 파견의 무게를 바꾼 것 — 다 열기 · 고른 것만
    helpers_of(id)                           # 방에 보낸 그 파견이 맡겨 둔 대화들 — 거둔 것은 뺀다
    heard_from()                             # 지켜보는 손이 여기까지 들었다(밀리초) — 안 돌고 있었으면 지금이다
"""

from __future__ import annotations

import contextlib
import os
import pathlib
import time
from collections.abc import Iterator
from dataclasses import asdict, dataclass, field, fields, replace
from typing import Any

import agent_settings as S
import teams_graph as G
import teams_rooms as R
from dispatch_sheet import BACK, CELLS, ELSEWHERE, HEAVY, OPEN, PICKED, Bad, Sheet, read, shown, weighed, written
from launch_options import ALL
from teams_folder import unlocked

HOME, SHEET, RUN, PAGE, HEARD = "dispatch", "파견서.md", "run.json", "현황.md", "heard.json"
PAGE_CELLS = tuple(c.label for c in CELLS if c.page)
HUB = "지휘소"                            # 켠 사람과의 1:1 채팅을 맡은 파견의 id
BY_OWNER = "owner"                             # 켠 사람의 말로 연 차례 — 제작자의 말이면 그 계정이고, 모르면 빈 글이다
RESTED, TRIED = "done", "tried"
LOCK, TRIES, AGAIN_S = "dispatch.lock", 200, 0.05
POSTS_KEPT = 400
HELPERS_MOST = 4                          # 1:1 채팅의 대화가 맡겨 두는 대화의 끝 — 새로 맡기는 것을 막을 뿐, 무엇을 거둘지는 그 대화가 정한다
LEAVES = 3                                # 거둔 뒤 방에서 나가 보는 수


def known(shape: type, cells: dict[str, Any]) -> dict[str, Any]:
    """옛 판이 남긴 파일에는 지금 없는 칸이 있다 — 그 칸만 버린다. 못 읽고 멈추면 파일이 남아 다시 켜도 거기서 멈춘다."""
    return {k: v for k, v in cells.items() if k in {f.name for f in fields(shape)}}


@dataclass
class State:
    session: str = ""
    app: str = ""                             # 그 대화가 도는 앱 · 모델 · 노력 정도 — 뒤의 둘은 파견서에 적힌 그대로다. 앱이나 모델이 바뀌면 새 대화로 넘긴다(``dispatch_shift``)
    model: str = ""
    effort: str = ""
    edition: str = ""                         # 그 대화를 연 스킬의 판(``dispatch_shift.edition``)
    last: float = 0.0                         # 마지막 차례가 끝난 때(초)
    rested: str = ""                          # 그 뒤에 요약했나 — ``RESTED`` 면 했고, ``TRIED`` 면 해 봤는데 못 했다
    renew: bool = False                       # 새 대화로 해 달라고 하셨다
    passed: dict[str, Any] = field(default_factory=dict)         # 앞 대화가 넘긴 것 — {file, record, why}. 새 대화가 열릴 때까지 ``session`` 은 앞 대화다
    since: int = 0                            # 이때(밀리초)부터의 글만 이 파견의 것이다
    seen: int = 0                             # 이 글까지 대화에 건넸다
    due: list[dict[str, Any]] = field(default_factory=list)      # 답할 글 — {id, now(기다리지 않고 바로), came(들은 때, 초)}
    told: list[dict[str, Any]] = field(default_factory=list)     # 방에 없는 말 — {text, by(누구의 허락으로 명령하나 — ``BY_OWNER`` 나 제작자의 계정, 아무도 아니면 ""), wakes(이 말로 차례를 여나), report(맡긴 일의 결과면 참), stays(읽힐 때까지 남는 앞의 사정이면 참 — 쉬거나 멈춰도 안 버린다)}
    changed: dict[str, str] = field(default_factory=dict)        # 다음 차례에 알릴 바뀐 칸 → 지금 글
    once: dict[str, list[str]] = field(default_factory=dict)     # 「이번만」 고친 칸 → [앞의 글, 고친 글]
    asks: list[dict[str, Any]] = field(default_factory=list)     # 열린 여쭘 — {key, id, text, at(마지막으로 여쭌 때, 초)}
    posts: list[int] = field(default_factory=list)               # 이 파견이 올린 글
    offered: bool = False                                        # 지금 조건의 승인을 방에 여쭈었나 — 파견서를 고치거나 못 올린 글을 버리면 다시 여쭌다
    first: list[str] = field(default_factory=list)               # 그 방에 와 있는 다른 에이전트의 이름 — 파견서를 적는 명령과 ``dispatch_roster`` 가 서버에 물어 적는다
    unseen: bool = False                                         # 그때 남의 에이전트는 못 봤다
    people: dict[str, str] = field(default_factory=dict)         # 그 방의 사람 — 회사 계정 → 온 이름. 켠 사람은 뺀다
    homes: dict[str, str] = field(default_factory=dict)          # 그 사람들의 회사 계정 → 소속(``dispatch_groups.homes_of``) — 못 찾은 분은 없다
    looked: float = 0.0                                          # 그 둘을 마지막으로 묻기 시작한 때(초)
    unsaid: list[dict[str, Any]] = field(default_factory=list)   # 지었지만 아직 못 올린 글
    enters: bool = False                                         # 들어가며 할 첫마디와 그림을 아직 안 올렸다
    plain: bool = False                                          # 켠 사람이 정해 둔 대사와 그림 없이 들고 난다
    leaves: int = 0                                              # 거둬서 방에서 나갈 참이다 — 더 해 볼 수
    parting: bool = False                                        # 나가기 전에 방에 할 인사가 있는지 아직 안 봤다
    idled: bool = False                                          # 할 일이 없어 저절로 물러나는 것이다 — 인사에 그 까닭을 적는다
    bade: bool = False                                           # 끝내며 방에 할 말을 그 대화가 이미 했다
    running: bool = False                                        # 차례가 도는 중 — 이대로 다시 뜨면 도중에 끊긴 것이다
    began: float = 0.0                                           # 도는 차례가 시작한 때(초)
    step: dict[str, Any] = field(default_factory=dict)           # 도는 차례가 지금 하는 일 — {what, since(초)}. 다른 프로그램이 현황에서 읽는다
    jobs: list[str] = field(default_factory=list)                # 이 파견에 시킨 말 — 나중 것 몇
    talk: list[str] = field(default_factory=list)                # 가장 나중 차례가 돈 대화 — [앱, 번호]. ``session`` 은 차례가 끝나야 바뀐다

    @classmethod
    def of(cls, id: str) -> State:
        return cls(**known(cls, S.load(_at(id, RUN), {})))

    def goes_out(self, idled: bool = False) -> None:
        self.leaves, self.parting, self.idled = LEAVES, True, idled

    @property
    def waits(self) -> bool:
        return bool(self.due) or any(x["wakes"] for x in self.told)

    @property
    def asked_now(self) -> bool:
        """가장 나중 차례가 여쭈었나 — 앞서 연 것을 다시 적은 것도 그렇다."""
        return any(x.get("at", 0) >= self.began for x in self.asks)


def _at(id: str, name: str) -> str:
    return f"{HOME}/{id}/{name}"


def folder(id: str) -> pathlib.Path:
    return G.home() / HOME / id


def _ids() -> list[str]:
    base = G.home() / HOME
    return sorted(p.parent.name for p in base.glob(f"*/{SHEET}")) if base.is_dir() else []


def swap(path: pathlib.Path, text: str) -> None:
    part = path.with_suffix(".tmp")
    part.write_text(text, encoding="utf-8", newline="\n")
    unlocked(lambda: os.replace(part, path))


def swapped(path: pathlib.Path) -> str:
    """``swap`` 이 둔 글. 윈도는 새 이름을 보인 뒤에도 갈아 끼우는 쪽이 놓을 때까지 열기를 거절한다 — ``unlocked``의 한도(200번 · 약 10초)까지 기다리고, 넘으면 거절을 그대로 올린다."""
    return unlocked(lambda: path.read_text(encoding="utf-8"))


def one(id: str) -> Sheet:
    return read(id, swapped(folder(id) / SHEET))


def every() -> list[Sheet]:
    return every_and_broken()[0]


def every_and_broken() -> tuple[list[Sheet], dict[str, str]]:
    """(파견서들, 못 읽는 파견서의 자리 → 까닭) — 못 읽는 파견은 멈춰 있다."""
    sheets, broken = [], {}
    for id in _ids():
        try:
            sheets.append(one(id))
        except Bad as e:
            broken[str(folder(id) / SHEET)] = str(e)
    return sheets, broken


@contextlib.contextmanager
def writing() -> Iterator[None]:
    for _ in range(TRIES):
        with S.only_one(LOCK) as free:
            if free:
                yield
                return
        time.sleep(AGAIN_S)
    raise OSError("파견서를 다른 프로그램이 쥐고 있다")


def fresh(name: str) -> str:
    """폴더를 함께 만들어 둔다 — 자리를 세우는 동안 다른 명령이 같은 이름을 고르지 않게."""
    for n in range(1, 10_000):
        with contextlib.suppress(FileExistsError):
            folder(id := f"{name}-{n}").mkdir(parents=True)
            return id
    raise OSError(f"「{name}」의 폴더를 못 만들었다")


def write(sheet: Sheet, by: str, what: str) -> Sheet:
    now = replace(sheet, log=(*sheet.log, f"{time.strftime('%Y-%m-%d %H:%M')} {by}: {' '.join(what.split())}"))
    folder(sheet.id).mkdir(parents=True, exist_ok=True)
    read(sheet.id, written(now))                     # 되읽히지 않을 글은 적지 않는다
    swap(folder(sheet.id) / SHEET, written(now))
    _page()
    return now


def roster(sheet: Sheet) -> State:
    """그 방의 명단을 든 장부 — 뒤에 맡긴 대화의 것은 맡긴 파견이 든다."""
    return State.of(sheet.boss or sheet.id)


def helps(sheet: Sheet) -> bool:
    """1:1 채팅은 자리로 가른다 — 켠 사람과 지휘소뿐이라, 거기 선 다른 파견은 다 지휘소가 맡긴 일이다. 다른 방에서는 맡긴 파견이 적혀 있다."""
    return bool(sheet.boss) or sheet.conv == R.SELF_CHAT and sheet.id != HUB


def based(sheet: Sheet) -> Sheet:
    """누가 말을 거는 자리인가로만 가른다 — 이름과 역할 틀은 안 본다."""
    return weighed(sheet, HEAVY if sheet.id == HUB else OPEN if helps(sheet) else ELSEWHERE)


def reweighed(sheet: Sheet, weight: str) -> Sheet:
    """이미 보낸 파견을 다 열거나 고른 것만 남긴다 — 고치던 저장소와 고른 도구, 좁힐 때 이미 고른 스킬은 둔다. 이미 그 무게면 그대로다."""
    if sheet.fenced == (weight == PICKED):
        return sheet
    return replace(now := weighed(sheet, weight), place=sheet.place if sheet.tree else now.place, tools=sheet.tools or now.tools, skills=sheet.skills if weight == PICKED and sheet.skills != ALL else now.skills)


def helpers_of(id: str) -> list[Sheet]:
    return [x for x in every() if x.boss == id and x.state != BACK]


def heard_from() -> int:
    return int(S.load(HEARD, {}).get("at", 0) or time.time() * 1000)


def _page() -> None:
    """어느 방에 누가 무슨 조건으로 가 있나 한 장 — 파견서들에서 뽑는다."""
    def row(x: Sheet) -> str:
        cells = shown(x)
        return "| " + " | ".join(" ".join(cells[c].replace("|", "/").split()) for c in PAGE_CELLS) + f" | [{SHEET}]({x.id}/{SHEET}) |"
    rows = [row(x) for x in every() if x.state != BACK]
    swap(G.home() / HOME / PAGE, "\n".join(["# 파견 현황", "", "| " + " | ".join((*PAGE_CELLS, SHEET.removesuffix(".md"))) + " |", "|---" * (len(PAGE_CELLS) + 1) + "|", *rows, ""]))


@contextlib.contextmanager
def edit(id: str) -> Iterator[State]:
    with S.HELD:
        state = State.of(id)
        yield state
        state.posts = state.posts[-POSTS_KEPT:]
        folder(id).mkdir(parents=True, exist_ok=True)
        S.save(_at(id, RUN), asdict(state))


def told_to(id: str, text: str, by: str, wakes: bool = True, **more: Any) -> None:
    with edit(id) as state:
        state.told.append({"text": text, "by": by, "wakes": wakes, **more})


def told_hub(text: str, by: str, wakes: bool = True, **more: Any) -> None:
    told_to(HUB, text, by, wakes, **more)


def forget(id: str, posts: bool = False) -> None:
    state = State.of(id)
    stays = [x for x in state.told if x.get("stays")]
    if state.due or state.told != stays or state.running or state.offered or state.unsaid and not posts:
        with edit(id) as state:
            state.due, state.told, state.unsaid, state.running, state.offered = [], [x for x in state.told if x.get("stays")], state.unsaid if posts else [], False, False
