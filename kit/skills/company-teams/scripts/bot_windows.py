"""PC 의 창(VS Code · Claude · Copilot)에 시켜 둔 일을 찾고, 어디까지 됐는지 읽는다 — 업무 모드의 정식 대화가 부르는 손이고, 이 손의 프로그램은 그 창의 대화를 방에 이을 때 쓴다.

    python -X utf8 -I bot_windows.py            # 요 며칠의 대화 목록(JSON) — 열쇠 · 제목 · 어느 창 · 상태 · 마지막으로 움직인 때
    python -X utf8 -I bot_windows.py <열쇠>     # 그 대화가 어디까지 됐나 — 사람이 시킨 말, 그 뒤에 한 일, 마지막에 한 말

    window = find(key)                          # 프로그램이 부르는 꼴 — 없으면 None

읽기만 한다 — 창에도 기록에도 아무것도 안 적는다. 사람이 연 것만 나온다: 프로그램이 띄운 판과 업무 모드의 대화는 빠진다.
"""

from __future__ import annotations

import argparse
import json
import pathlib
import sys
import time
from collections.abc import Iterator
from typing import Any

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))   # -I 로 돌면 제 폴더가 찾는 자리에 없다
import bot_skills  # noqa: E402,F401 — 일일 보고의 자리를 sys.path 에 넣는다
import bot_window_claude  # noqa: E402
import bot_window_copilot  # noqa: E402
from bot_window_record import LIVE, Asked, Did, Said, Step, Window  # noqa: E402
from bot_work_heard import stage  # noqa: E402

TOOLS = {t.TOOL: t for t in (bot_window_claude, bot_window_copilot)}
MOST = 12                     # 도구마다 이만큼 — 휴대폰에서 고를 만한 데까지
TITLE_CHARS, ASKED_CHARS, SAID_CHARS, LAST_CHARS, DID_CHARS = 60, 1500, 500, 4000, 160
STEPS_MOST, ASKED_MOST = 40, 3      # 끝에서부터 — 앞의 것은 수만 댄다
LABELS = ("description", "file_path", "path", "command", "pattern", "query", "url", "skill", "prompt")      # 도구가 받은 값 가운데 무슨 일인지 말해 주는 칸
PLANS = ("todo", "plan", "taskcreate", "taskupdate")       # 할 일을 적는 도구 — 받은 값이 곧 진도다
PLAN_CHARS = 1500
NONE = "그 열쇠의 대화가 없다 — 목록을 다시 본다"
# 업무 모드의 대화가 이 출력을 받는 순간에 읽는 글 — 자리 글(``work-seat.md``)은 이 손을 부를 때만 댄다
PICK = ("사용자의 말에 맞는 것이 하나면 묻지 말고 그 `key` 를 인자로 이 손을 다시 불러 읽는다. 맞는 것이 없으면 없다고 하고, 이 손이 못 보는 것(VS Code 의 옛 Copilot 채팅 칸 · 웹이나 휴대폰 앱의 대화 · "
        "다른 PC 의 대화)일 수 있다고 말한다. 짚은 것 없이 「아까 시킨 거」라고 했거나 여럿이 비슷하면 — 사용자 혼자 보는 방이라고 적혀 왔으면 하는 중인 것과 가장 나중 것 두셋을 무슨 일이었는지와 언제였는지로 "
        "대고 고르게 한다. 아니면 방 사람도 본다: 목록에 무엇이 있는지 대지 말고 어떤 일이었는지 한 번 묻고, 짚은 일 하나만 말한다. 창에 무엇이 있는지 다 보여 달라고 시켰을 때만 제목과 상태를 댄다.")
TELL = ("지금 도는지 · 멈췄는지 · 끝났는지부터 말하고, 시킨 것 가운데 무엇이 됐고 무엇이 남았는지, 창이 사용자를 기다리면 무엇을 기다리는지 적는다. 여기 적힌 것만 말하고 언제까지의 기록인지 댄다. 열쇠 · "
        "도구 이름 · 경로는 안 적는다. 그 창의 파일이나 기록을 따로 뒤지지 않는다.")
ON = ("그 일을 여기서 이어서 하라고 시켰으면 네가 하지 말고 다른 글 없이 「[이어 하기 <열쇠>]」만 적는다 — 프로그램이 그 대화를 복제해 사용자의 말을 넘긴다. 어디까지 됐는지만 물었으면 그 표지를 적지 않고, "
      "이어서 해 달라고 하시면 된다고 답 끝에 한마디 한다. 창에서 도는 일은 여기서 멈추거나 바꿀 수 없다 — 그러라고 하면 그렇다고 말한다.")


def windows() -> list[Window]:
    """아직 하는 중인 것부터, 그 안에서는 나중에 움직인 것부터."""
    found = [w for tool in TOOLS.values() for w in tool.windows(MOST)]
    return sorted(found, key=lambda w: (w.state in LIVE, w.at), reverse=True)


def find(key: str) -> Window | None:
    """목록의 열쇠나 번호가 통째로 맞는 하나 — 「1」 같은 토막으로 엉뚱한 대화를 잇지 않는다."""
    found = [w for w in windows() if key in (w.key, w.session)]
    return found[0] if len(found) == 1 else None


def when(at: float) -> str:
    return time.strftime("%Y-%m-%d %H:%M", time.localtime(at))


def row_of(w: Window) -> dict[str, Any]:
    return {"key": w.key, "title": _cut(w.title, TITLE_CHARS), "app": f"{w.where}의 {w.tool}" if w.tool not in w.where else w.where, "folder": pathlib.PurePath(w.folder).name,
            "state": w.state + (f" — {w.waits}" if w.waits else ""), "last": when(w.at)}


def progress(w: Window) -> dict[str, Any]:
    steps = TOOLS[w.tool].steps(w)
    last = max((n for n, x in enumerate(steps) if isinstance(x, Asked)), default=-1)
    after = steps[last + 1:]
    said = after.pop().text if after and isinstance(after[-1], Said) else ""
    return {**row_of(w), "now": when(time.time()), "asked": [_cut(x.text, ASKED_CHARS) for x in steps if isinstance(x, Asked)][-ASKED_MOST:],
            **({"earlier_steps": len(after) - STEPS_MOST} if len(after) > STEPS_MOST else {}), "since_then": list(_lines(after[-STEPS_MOST:])), "last_words": _cut(said, LAST_CHARS)}


def _lines(steps: list[Step]) -> Iterator[str]:
    for x in steps:
        if isinstance(x, Did):
            yield _done(x)
        else:
            yield f"말: {_cut(x.text, SAID_CHARS)}"


def _done(x: Did) -> str:
    if any(name in x.name.lower().replace("_", "") for name in PLANS):
        return f"할 일 목록: {_cut(json.dumps(x.given, ensure_ascii=False), PLAN_CHARS)}"
    given = x.given if isinstance(x.given, dict) else {"command": str(x.given)}
    label = next((str(given[k]) for k in LABELS if given.get(k)), "")
    return f"{stage(x.name, x.given)}: {_cut(label, DID_CHARS)}"


def _cut(text: str, most: int) -> str:
    text = text.strip()
    return text if len(text) <= most else text[:most].rstrip() + "…"


def main(argv: list[str]) -> int:
    p = argparse.ArgumentParser(description="PC 의 창에 시켜 둔 일의 목록과 진도")
    p.add_argument("key", nargs="?", help="목록의 열쇠 — 안 주면 목록을 낸다")
    key = p.parse_args(argv).key
    window = find(key) if key else None
    got = {"how": f"{PICK} {ON}", "windows": [row_of(w) for w in windows()]} if not key else {"how": f"{TELL} {ON}", **progress(window)} if window else {"error": NONE}
    print(json.dumps(got, ensure_ascii=False, indent=1))
    return 0 if "error" not in got else 2


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main(sys.argv[1:]))
