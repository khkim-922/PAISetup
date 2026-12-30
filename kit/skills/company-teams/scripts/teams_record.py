"""회의를 잡는 스킬이 그 자리에서 자동 기록을 켜는 걸음 — 잡기 전에 보일 줄과, 켠 뒤 답의 ``record`` 칸과 그 말이 여기 하나로 선다. 켜는 것은 ``teams_web.record_auto`` 가 한다.

부르는 꼴 — ``plan(뺐나)`` 미리 보기의 한 줄 · ``turn_on(회의들)`` 방 열쇠나 참가 링크마다 켠다(반복은 회차마다 하나) · ``failed(까닭)`` · ``skip(회의들)`` 빼 달라 하신 회의를 적는다. 뒤의 셋이 ``record`` 칸이다 —
``state`` on 켰다 · was_on 이미 켜져 있었다 · failed 못 켰다 · skipped 뺐다, ``say`` 사람에게 그대로 할 말, ``left`` 못 켠 회의. 못 켜도 잡힌 회의는 그대로라 멈추지 않는다.
``settled()`` 는 한 번 켰거나 빼 달라 하신 방 열쇠들이고 ``settle(회의들)`` 이 적고, ``settled_at()`` 은 마지막으로 적은 때다 — Teams 에이전트가 손으로 잡은 회의에 켤 때 비킨다. 켠 뒤 사람이 손으로 끈 것을 도로 켜지 않는다.
"""

from __future__ import annotations

import time

import teams_graph as G
import teams_web as W

START_S = 300             # 이만큼 지났으면 다음 회차를 안 시작한다 — 하나에 4 분까지 들고, 부른 도구의 시한은 10 분이다
PLAN_ON = "켭니다(참석자에게 기록 중이라는 알림이 뜹니다)"
PLAN_OFF = "뺍니다"
SKIPPED = "자동 기록은 말씀대로 켜지 않았습니다"
UNMARKED = " — 다만 그렇게 하셨다는 표시를 못 남긴 회의가 있습니다. Teams 에이전트를 켜 두셨으면 에이전트가 켤 수 있으니, 그때는 Teams 의 「회의 옵션」에서 꺼 주세요"
SETTLED_FILE = "record-settled.txt"      # 한 줄에 방 열쇠 하나 — 여러 프로그램이 함께 써서 덧붙이기만 한다


def plan(skip: bool) -> str:
    return PLAN_OFF if skip else PLAN_ON


def failed(why: str) -> dict:
    return {"state": "failed", "say": W.AUTO_SAID["stopped"].format(why=why)}


def skip(meetings: list[str]) -> dict:
    return {"state": "skipped", "say": SKIPPED if settle(meetings) else SKIPPED + UNMARKED}


def settle(meetings: list[str]) -> bool:
    """다 적었으면 참 — 못 적어도 멈추지 않는다. 회의는 이미 잡혔다."""
    rooms = [room for m in meetings if (room := W.meeting_of(m)[0])]
    try:
        with open(G.home() / SETTLED_FILE, "a", encoding="utf-8") as f:
            f.writelines(f"{room}\n" for room in rooms)
    except OSError:
        return False
    return bool(rooms) and len(rooms) == len(meetings)


def settled() -> set[str]:
    try:
        return set((G.home() / SETTLED_FILE).read_text(encoding="utf-8").split())
    except FileNotFoundError:
        return set()


def settled_at() -> float:
    try:
        return (G.home() / SETTLED_FILE).stat().st_mtime
    except FileNotFoundError:
        return 0.0


def turn_on(meetings: list[str]) -> dict:
    """하나가 안 켜지면 거기서 멈추고 남은 것을 ``left`` 로 낸다 — 스킬 company-teams 의 ``record-auto`` 가 하나씩 받는다."""
    began = time.monotonic()
    for done, meeting in enumerate(meetings):
        end = turned_on(meeting) if time.monotonic() - began < START_S else failed("회차가 많아 시간이 모자랐습니다")
        if end["state"] == "failed":
            many = f"회차 {len(meetings)} 개 가운데 {done} 개만 켰습니다. 남은 회차 — " if len(meetings) > 1 else ""
            return {**end, "say": many + end["say"], "left": meetings[done:]}
    return end


def turned_on(meeting: str) -> dict:
    try:
        got = W.record_auto(meeting)
    except Exception as e:  # noqa: BLE001 — 초대는 이미 갔다. 여기서 멈추면 안 잡힌 것으로 읽혀 다시 보낸다
        return failed(type(e).__name__)
    if got.ok:
        settle([meeting])
    return {"state": got.state if got.ok else "failed", "say": got.why}
