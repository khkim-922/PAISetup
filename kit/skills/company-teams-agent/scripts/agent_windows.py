"""PC 의 창(VS Code · Claude · Copilot)에 시켜 둔 일을 찾고, 어디까지 됐는지 읽는다 — 업무 모드의 정식 대화가 부르는 손이고, 이 손의 프로그램은 그 창의 대화를 방에 이을 때 쓴다.

    python -X utf8 -I agent_windows.py            # 요 며칠의 대화 목록(JSON) — 열쇠 · 제목 · 어느 창 · 상태 · 마지막으로 움직인 때
    python -X utf8 -I agent_windows.py <열쇠>     # 그 대화가 어디까지 됐나 — 사람이 시킨 말, 그 뒤에 한 일, 마지막에 한 말

    python -X utf8 -I agent_windows.py <열쇠> --tell "<말>"      # 떠 있는 Claude 창에 말을 넣고 답을 받아 온다 — 부른 쪽이 어느 AI 든 같다

    window = find(key)                          # 프로그램이 부르는 꼴 — 없으면 None

``--tell`` 말고는 읽기만 한다 — 창에도 기록에도 아무것도 안 적는다. 사람이 연 것만 나온다: 프로그램이 띄운 판과 업무 모드의 대화는 빠진다.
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
import agent_beside  # noqa: E402,F401 — 곁에 깔린 스킬의 자리를 sys.path 에 넣는다
import agent_window_claude  # noqa: E402
import agent_window_copilot  # noqa: E402
import agent_window_post as O  # noqa: E402
from agent_run import Failed  # noqa: E402
from agent_window_record import DAYS, LIVE, Asked, Did, Said, Step, Window  # noqa: E402
from agent_work_heard import stage  # noqa: E402

TOOLS = {t.TOOL: t for t in (agent_window_claude, agent_window_copilot)}
MOST = 12                     # 도구마다 이만큼 — 휴대폰에서 고를 만한 데까지
TITLE_CHARS, ASKED_CHARS, SAID_CHARS, LAST_CHARS, DID_CHARS = 60, 1500, 500, 4000, 160
STEPS_MOST, ASKED_MOST = 40, 3      # 끝에서부터 — 앞의 것은 수만 댄다
LABELS = ("description", "file_path", "path", "command", "pattern", "query", "url", "skill", "prompt")      # 도구가 받은 값 가운데 무슨 일인지 말해 주는 칸
PLANS = ("todo", "plan", "taskcreate", "taskupdate")       # 할 일을 적는 도구 — 받은 값이 곧 진도다
PLAN_CHARS = 1500
NONE = "그 열쇠의 대화가 없다 — 목록을 다시 본다"
# 업무 모드의 대화가 이 출력을 받는 순간에 읽는 글 — 자리 글(``seat.md`` 의 「업무」)은 이 손을 부를 때만 댄다
PICK = ("맞는 창이 하나면 그 `key` 로 이 손을 다시 불러 읽는다. 둘 이상이거나 안 짚었으면 어느 것인지 묻는다 — 사용자 혼자 보는 방이면 제목 · 앱 · 때를 대고, 아니면 동료도 보니 제목을 대지 않는다. 없으면 이 목록에는 없다고 한다: "
        f"도구마다 요 {DAYS}일 안에 움직인 대화 {MOST}개까지만 싣고, "
        "VS Code 의 옛 Copilot 채팅 칸 · 웹이나 휴대폰 앱 · 다른 PC 의 대화는 이 손이 못 본다.")
TELL = "지금 도는지, 무엇이 됐고 남았는지, 창이 무엇을 기다리는지를 이 기록으로 답한다. 기록은 여기 적힌 때까지의 것이다."
ON = "여기서 이어 하라는 말이면 「[이어 하기 <열쇠>]」만 적는다. 프로그램이 그 대화를 복제해 사용자의 말을 넘긴다. 창에서 도는 일을 여기서 멈추거나 바꿀 수는 없다."
TO_WINDOW = ("그 창에 말을 전하거나 물으라는 말이면 이 손을 `<key> --tell \"<전할 말>\"` 로 부른다. 하는 중인 창도 받는다. `can_tell` 이 없는 창은 닫혔거나 Copilot 의 것이라 못 받고, 여기서 이어 할 수는 있다. "
             "보낸 말은 못 거두니, 맞는 창이 둘 이상이면(못 받는 창도 센다) 먼저 묻는다.")
CANNOT_TELL = "그 창은 닫혔거나 Copilot 의 것이라 말을 못 받는다 — 그렇다고 하고, 여기서 이어 하실 수는 있다고 한다"
TOLD = "전했다는 것과 그 창의 제목을 적고, "
ANSWERED = TOLD + "`answer` 의 뜻을 전한다. 거기 적힌 일을 네가 하지는 않는다."
READING = TOLD + "창이 읽고 하는 중이라고 한다. 나중에 뭐라고 하는지 물으시면 그 `key` 로 다시 읽으면 된다."
WAITING = TOLD + "창이 아직 안 읽었다고 한다. 하던 일이 끝나면 읽거나, 창에서 받겠다고 눌러야 읽는다. 다시 보내지 않는다."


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
            "state": w.state + (f" — {w.waits}" if w.waits else ""), "last": when(w.at), **({"can_tell": True} if w.mailbox else {})}


def tell(w: Window, text: str) -> dict[str, Any]:
    if not w.mailbox:
        return {"error": CANNOT_TELL}
    try:
        got = O.told(w, text)
    except Failed as e:
        return {"error": str(e)}
    return {"how": ANSWERED if got.answer else READING if got.read else WAITING, **row_of(w), **({"answer": _cut(got.answer, LAST_CHARS)} if got.answer else {})}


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
    p.add_argument("--tell", metavar="말", help="그 창에 넣을 말 — 떠 있는 Claude 창만 받는다")
    a = p.parse_args(argv)
    key = a.key
    window = find(key) if key else None
    on = f"{ON} {TO_WINDOW}"
    if not key:
        got = {"how": f"{PICK} {on}", "windows": [row_of(w) for w in windows()]}
    elif not window:
        got = {"error": NONE}
    else:
        got = tell(window, a.tell) if a.tell else {"how": f"{TELL} {on}", **progress(window)}
    print(json.dumps(got, ensure_ascii=False, indent=1))
    return 0 if "error" not in got else 2


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main(sys.argv[1:]))
