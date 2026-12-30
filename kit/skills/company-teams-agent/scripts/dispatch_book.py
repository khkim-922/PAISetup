"""파견마다의 폴더에서 파견서와, 그 대화의 번호 · 읽은 데 · 밀린 말 · 열린 여쭘을 들고 낸다.

부르는 꼴::

    sheets = every() · sheet = one(id)      # 거둔 것까지. 못 읽는 파견서는 ``broken`` 이 까닭을 낸다
    with writing():                          # 명령과 지켜보는 손은 다른 프로그램이다 — 파견서를 고치는 동안 쥔다
        id = fresh("안내이")                  # 새 파견의 폴더 이름
        write(sheet, "켠 사람", "보냈다")      # 파견서를 적고 바꾼 기록에 한 줄을 더한다
    back(sheet, by, kept, why)               # 거뒀다고 적는다 — ``kept`` 는 안 합친 채 남긴 것
    state = State.of(id) · with edit(id) as state: …      # ``run.json`` — 파견을 세우는 쪽이 처음 한 번 적고, 그 뒤로는 지켜보는 손만 고친다. 다른 프로그램은 쪽지(``dispatch_note``)로 건넨다
    forget(id, posts)                        # 밀린 말과 못 올린 글(``posts`` 면 글은 둔다)을 버린다 — 끈 사이의 것이 다시 켠 뒤에 안 나가게
    folder(id)                               # 그 파견의 폴더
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
from dispatch_sheet import BACK, CELLS, Bad, Sheet, read, shown, written
from teams_folder import unlocked

HOME, SHEET, RUN, PAGE, HEARD = "dispatch", "파견서.md", "run.json", "현황.md", "heard.json"
PAGE_CELLS = tuple(c.label for c in CELLS if c.page)
HUB = "지휘소"                            # 켠 사람과의 1:1 채팅을 맡은 파견의 id
BY_OWNER = "owner"                             # 켠 사람의 말로 연 차례 — 제작자의 말이면 그 계정이고, 모르면 빈 글이다
RESTED, TRIED = "done", "tried"
LOCK, TRIES, AGAIN_S = "dispatch.lock", 200, 0.05
POSTS_KEPT = 400
LEAVES = 3                                # 거둔 뒤 방에서 나가 보는 수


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
    told: list[dict[str, Any]] = field(default_factory=list)     # 방에 없는 말 — {text, by(누구의 허락으로 명령하나 — ``BY_OWNER`` 나 제작자의 계정, 아무도 아니면 ""), wakes(이 말로 차례를 여나)}
    changed: dict[str, str] = field(default_factory=dict)        # 다음 차례에 알릴 바뀐 칸 → 지금 글
    once: dict[str, list[str]] = field(default_factory=dict)     # 「이번만」 고친 칸 → [앞의 글, 고친 글]
    asks: list[dict[str, Any]] = field(default_factory=list)     # 열린 여쭘 — {key, id, text, conv}. 지휘소의 것은 아무도 안 보낸 방(``conv``)에서 부른 말이다
    posts: list[int] = field(default_factory=list)               # 이 파견이 올린 글
    unsaid: list[dict[str, Any]] = field(default_factory=list)   # 지었지만 아직 못 올린 글
    leaves: int = 0                                              # 거둬서 방에서 나갈 참이다 — 더 해 볼 수
    running: bool = False                                        # 차례가 도는 중 — 이대로 다시 뜨면 도중에 끊긴 것이다
    talk: list[str] = field(default_factory=list)                # 가장 나중 차례가 돈 대화 — [앱, 번호]. ``session`` 은 차례가 끝나야 바뀐다

    @classmethod
    def of(cls, id: str) -> State:
        names = {f.name for f in fields(cls)}
        return cls(**{k: v for k, v in S.load(_at(id, RUN), {}).items() if k in names})

    @property
    def waits(self) -> bool:
        return bool(self.due) or any(x["wakes"] for x in self.told)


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


def one(id: str) -> Sheet:
    return read(id, unlocked(lambda: (folder(id) / SHEET).read_text(encoding="utf-8")))


def every() -> list[Sheet]:
    return [x for x in map(_tried, _ids()) if isinstance(x, Sheet)]


def broken() -> dict[str, str]:
    """못 읽는 파견서의 자리 → 까닭 — 그 파견은 멈춰 있다."""
    return {str(folder(id) / SHEET): str(got) for id in _ids() if isinstance(got := _tried(id), Bad)}


def _tried(id: str) -> Sheet | Bad:
    try:
        return one(id)
    except Bad as e:
        return e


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


def back(sheet: Sheet, by: str, kept: str, why: str = "") -> None:
    write(replace(sheet, state=BACK), by, " — ".join(filter(None, ("거뒀다", why, f"안 합친 고침이 남았다: {kept}" if kept else ""))))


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


def forget(id: str, posts: bool = False) -> None:
    state = State.of(id)
    if state.due or state.told or state.running or state.unsaid and not posts:
        with edit(id) as state:
            state.due, state.told, state.unsaid, state.running = [], [], state.unsaid if posts else [], False
