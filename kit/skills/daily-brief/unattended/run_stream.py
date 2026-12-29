"""맡기신 일이 도는 동안 일마다 하는 중 · 됨 · 여쭐 것 · 못 함 · 확인 안 됨 가운데 어디인지를 AI 의 출력에서 읽어 낸다 — 결과 글 첫 줄의 표지 꼴과 카드에 싣는 결과의 칸, 끝을 안 적고 멈춘 일을 무엇으로 치나가 여기서 정해진다. Claude ·
Copilot 의 출력 꼴이나 결과 글의 꼴이 바뀌면 여기만 연다.

    note_step(here, n, STEP_END, end)            # 지킴이가 제 손으로 한 걸음 · 명령줄의 출력은 `pump` 가 적는다
    seen = parse_stream(here / STREAM_FILE, tasks)
    rows = task_states(tasks, seen, ended, ended_at)
"""

from __future__ import annotations

import json
import pathlib
import re
import subprocess
from typing import Any

from brief_const import (TASK_ASKED as ASKED, TASK_DOING as DOING, TASK_DONE as DONE, TASK_FAILED as FAILED, TASK_UNKNOWN as UNKNOWN,
                         TASK_WAITING as WAITING)
import clock as tm
import store_base as st

# 결과 글 첫 줄의 표지 — 「[일 2 · 됨]」. 낱말이 그 일의 상태다. 실행이 받는 글(`handed-run.md` 의 `{marks}` · `{close}` · `{next}`)은
# 이 낱말로 채운다(`handed.prompt_of`)
MARK_WORDS = {"됨": DONE, "여쭐 것": ASKED, "못 함": FAILED, "확인 안 됨": UNKNOWN}
CLOSE_WORD = "맺음"                          # 「[맺음]」 — 여러 일을 묶는 맺는 글의 머리. 그 뒤 글은 어느 카드에도 안 붙는다
NEXT_WORD = "넘어감"                         # 「[넘어감]」 — 다음 일로 넘어간다는 말의 머리. 맺는 글처럼 그 뒤 글은 어느 카드에도 안 붙는다
MARK = re.compile(r"^[ \t>*_#`]*\[\s*(?:일\s*(\d{1,3})\s*[·:|-]\s*(" + "|".join(MARK_WORDS) + r")|(" + CLOSE_WORD + "|" + NEXT_WORD
                  + r"))\s*\][ \t*_`]*(.*)$", re.M)
COPILOT_RESULT = "sessionId"                 # Copilot 의 맺음 사건(`result`)에만 서는 칸 — claude 의 맺음 사건은 `session_id` 다
# 결과의 꼴 — 표지 아래 글이 JSON 객체 하나(코드 블록 하나로 감싸도 된다)이고 칸이 이 꼴일 때만 `result` 로 싣는다. 아니면 글 그대로다 —
# 고쳐 읽지 않는다(창은 그 글을 온 그대로 보인다). 칸의 뜻은 `references/DESIGN-unattended.md` 「맡긴 일」 기록 표
RESULT_FENCE = re.compile(r"^```(?:json)?[ \t]*\n(.*)\n```$", re.S)
RESULT_KEYS, ITEM_KEYS = {"said", "facts", "items", "more", "letter"}, {"label", "unid", "note"}
STREAM_FILE = "stream.jsonl"                 # claude 의 출력 한 줄마다 {t: 받은 때, line: 그 줄} — 지킴이가 받는 대로 덧붙인다
CODED, RUN_OF = "coded", "run-of"            # 지킴이가 흐름에 제 손으로 적는 사건 — 모델 없이 한 일의 걸음(`note_step`) · 모델에게 넘긴 일의 차례
STEP_START, STEP_CALL, STEP_END, STEP_LEFT = "start", "call", "end", "left"   # 그 걸음 — 시작 · 바꾸는 부름 바로 앞 · 끝 · 모델에게 넘긴다


def stamp() -> str:
    """기록의 때 — UTC ISO 8601 을 천분의 일 초까지. 한 판의 때는 다 이 꼴이라 글자끼리 견줘도 시간순이다."""
    return tm.utc_now().isoformat(timespec="milliseconds")


def note(here: pathlib.Path, event: dict[str, Any]) -> None:
    """지킴이의 사건 하나를 흐름 파일에 덧붙인다 — 명령줄이 도는 동안에는 안 부른다(그때는 `pump` 가 쓴다)."""
    with (here / STREAM_FILE).open("a", encoding="utf-8") as out:
        out.write(json.dumps({"t": stamp(), "line": json.dumps(event, ensure_ascii=False)}, ensure_ascii=False) + "\n")


def note_step(here: pathlib.Path, n: int, step: str, end: dict[str, Any] | None = None) -> None:
    """모델 없이 한 일의 걸음 하나를 흐름에 적는다 — 끝이면 상태와, 모델의 결과 글과 같은 꼴의 칸을 함께."""
    note(here, {"type": CODED, "n": n, "step": step, **({"state": end["state"], "text": json.dumps({k: v for k, v in end.items() if k != "state"}, ensure_ascii=False)}
                                                     if end else {})})


def pump(proc: subprocess.Popen, path: pathlib.Path) -> None:
    """띄운 앱의 출력을 줄마다 받은 때와 함께 덧붙인다 — 한 줄씩 디스크로 내려, 읽는 쪽이 도는 동안 그 줄까지 본다."""
    with path.open("a", encoding="utf-8") as out:
        for raw in proc.stdout:
            out.write(json.dumps({"t": stamp(), "line": raw.decode("utf-8", "replace").rstrip("\r\n")}, ensure_ascii=False) + "\n")
            out.flush()


def parse_stream(path: pathlib.Path, tasks: int) -> dict[str, Any]:
    """흐름 파일 → 읽은 것. `tasks` 는 맡긴 일의 수 — 그 밖의 번호를 단 표지는 안 센다. 칸 —
    session · model · result(마지막 맺음 사건) · cost · turns(맺음마다 더한 것) · first · last(첫 줄 · 끝 줄의 때) · tools(부른 때들)
    marks {번호: {state, t, text}} — 표지를 단 글 뒤로 다음 부름 전까지 온 글은 그 일의 결과 글에 붙고, 같은 번호가 다시 서면 나중 것이다. 지킴이가 제
    손으로 한 일의 끝은 그대로 표지고 모델이 못 바꾼다(`coded`)
    called_since_mark — 마지막 표지 뒤에 부름이 있었나. 흐름의 차례로 가른다: 때는 같은 천분의 일 초에 겹칠 수 있다
    loose — 마지막 부름 뒤 표지에 안 딸린 글 · order — 모델에게 넘긴 일의 차례(넘기기 전에는 적힌 차례)
    now · began · calling — 지킴이가 지금 제 손으로 하는 일 · 그 시작 · 바꾸는 부름을 하고 끝을 아직 못 적은 일"""
    seen: dict[str, Any] = {"session": None, "model": None, "result": None, "cost": None, "turns": None, "first": None, "last": None, "tools": [],
                            "marks": {}, "coded": set(), "called_since_mark": False, "loose": [], "order": list(range(1, tasks + 1)),
                            "now": None, "began": None, "calling": None}
    current, memo = None, {}
    for row in st.read_jsonl(path)[0]:
        t = str(row.get("t") or "")
        seen["last"] = t or seen["last"]
        try:
            e = json.loads(str(row.get("line") or ""))
        except ValueError:
            continue
        if not isinstance(e, dict) or (e := as_claude(e, memo)) is None:
            continue
        seen["first"] = seen["first"] or t
        kind = e.get("type")
        if kind == CODED:
            take_step(seen, e, t)
        elif kind == RUN_OF:
            seen["order"] = [n for n in e.get("order") or [] if n not in seen["coded"]]
        elif kind == "system" and e.get("subtype") == "init":
            seen["session"], seen["model"] = e.get("session_id") or seen["session"], e.get("model") or seen["model"]
            current, seen["loose"] = None, []      # 이은 실행의 첫 글이 앞 실행의 마지막 카드에 붙지 않게
        elif kind == "result":                     # 이은 실행마다 하나 — 끝은 마지막 것, 값 · 턴은 더한다
            current, seen["result"] = None, e
            seen["session"] = e.get("session_id") or seen["session"]
            for key, field in (("cost", "total_cost_usd"), ("turns", "num_turns")):
                if isinstance(e.get(field), (int, float)):
                    seen[key] = (seen[key] or 0) + e[field]
        elif kind == "assistant":
            for c in (e.get("message") or {}).get("content") or []:
                if not isinstance(c, dict):
                    continue
                if c.get("type") == "tool_use":
                    seen["tools"].append(t)
                    current, seen["loose"], seen["called_since_mark"] = None, [], True
                elif c.get("type") == "text" and str(c.get("text") or "").strip():
                    before, marks = split_marks(str(c["text"]))
                    if before.strip():
                        if current is not None:
                            seen["marks"][current]["text"] = (seen["marks"][current]["text"] + "\n\n" + before.strip()).strip()
                        else:
                            seen["loose"].append(before.strip())
                    for n, state, body in marks:
                        ours = 1 <= n <= tasks and n not in seen["coded"]
                        if ours:
                            seen["marks"][n] = {"state": state, "t": t, "text": body}
                            seen["called_since_mark"] = False
                        current = n if ours else None
    return seen


def as_claude(e: dict[str, Any], memo: dict[str, Any]) -> dict[str, Any] | None:
    """Copilot 의 흐름 사건 하나 → claude 의 꼴 · 옮길 것이 없으면 None. claude 의 사건은 그대로 낸다. `memo` 는 앞 사건에서 기억할 것 — 마지막 답
    글(`text`) · 세션 오류(`error`) · 모델(`model`). 꼴의 원본은 Copilot CLI 에 함께 든 `schemas/session-events.schema.json` 이다."""
    kind, data = e.get("type"), e.get("data") if isinstance(e.get("data"), dict) else {}
    if kind in ("assistant.turn_start", "session.tools_updated") and isinstance(data.get("model"), str):
        memo["model"] = data["model"]
        return None
    if kind == "user.message":                     # 이은 실행의 첫 사건 — claude 의 시작 사건처럼 앞 실행의 마지막 카드를 닫는다
        memo["error"] = None
        return {"type": "system", "subtype": "init", "model": memo.get("model")}
    if kind == "assistant.message":
        text = data.get("content") if isinstance(data.get("content"), str) else ""
        memo["text"] = text if text.strip() else memo.get("text", "")
        calls = data.get("toolRequests") if isinstance(data.get("toolRequests"), list) else []
        return {"type": "assistant", "message": {"content": [{"type": "text", "text": text}, *({"type": "tool_use"} for _ in calls)]}}
    if kind == "session.error":
        memo["error"] = str(data.get("message") or data.get("errorType") or "session.error")
        return None
    if kind == "result" and COPILOT_RESULT in e:
        failed = bool(memo.get("error")) or e.get("exitCode") not in (0, None)
        return {"type": "result", "subtype": "error" if failed else "success", "is_error": failed, "session_id": e.get(COPILOT_RESULT),
                "result": (memo.get("error") if failed else None) or memo.get("text", "")}
    if isinstance(kind, str) and "." in kind:      # Copilot 의 다른 사건(도구 실행 · MCP · 생각 따위) — 읽을 것이 없다
        return None
    return e


def take_step(seen: dict[str, Any], e: dict[str, Any], t: str) -> None:
    """지킴이가 제 손으로 한 일의 걸음 하나를 읽은 것에 얹는다."""
    n, step = e.get("n"), e.get("step")
    seen["now"] = n if step in (STEP_START, STEP_CALL) else None
    seen["calling"] = n if step == STEP_CALL else None
    if step == STEP_START:
        seen["began"] = t
    if step == STEP_END:
        seen["coded"].add(n)
        seen["marks"][n] = {"state": e.get("state"), "t": t, "text": e.get("text") or ""}


def split_marks(text: str) -> tuple[str, list[tuple[int, str, str]]]:
    """글 한 덩이 → (첫 표지 앞의 글, [(일 번호, 상태, 표지 뒤의 글) …]). 맺는 글의 머리는 번호 0 · 상태 빈 글이다."""
    found = list(MARK.finditer(text))
    if not found:
        return text, []
    out = []
    for i, m in enumerate(found):
        rest = text[m.end():found[i + 1].start() if i + 1 < len(found) else len(text)]
        head = (0, "") if m.group(3) else (int(m.group(1)), MARK_WORDS[m.group(2)])
        out.append((*head, (m.group(4) + rest).strip()))
    return text[:found[0].start()], out


def text_of(value: Any) -> str | None:
    """빈칸만이 아닌 글이면 그 글, 아니면 None."""
    return value if isinstance(value, str) and value.strip() else None


def result_of(text: str) -> dict[str, Any] | None:
    """결과 글 → 꼴대로 쓴 결과({said, facts, items, more, letter} — 빈 칸은 뺀다), 꼴이 아니면 None. 꼴 — JSON 객체 하나(코드 블록 하나로 감싸도 된다) ·
    facts 는 [이름표, 값] 짝의 목록, items 는 {label, unid, note} 의 목록, 나머지는 글 · said · facts · items 가운데 하나는 비지 않는다. 글을 고쳐 꼴을 맞추지
    않는다."""
    body = text.strip()
    fenced = RESULT_FENCE.match(body)
    try:
        data = json.loads(fenced.group(1) if fenced else body)
    except ValueError:
        return None
    if not isinstance(data, dict) or not data or not set(data) <= RESULT_KEYS:
        return None
    said, more, letter, facts, items = data.get("said", ""), data.get("more", ""), data.get("letter", ""), data.get("facts", []), data.get("items", [])
    if not (all(isinstance(x, str) for x in (said, more, letter)) and isinstance(facts, list) and isinstance(items, list)):
        return None
    if not all(isinstance(f, list) and len(f) == 2 and all(isinstance(x, str) and x.strip() for x in f) for f in facts):
        return None
    if not all(isinstance(i, dict) and set(i) <= ITEM_KEYS and text_of(i.get("label")) and all(isinstance(v, str) for v in i.values())
               for i in items):
        return None
    if not (said.strip() or facts or items):
        return None
    out = {"said": said.strip(), "facts": facts, "items": items, "more": more.strip(), "letter": letter.strip()}
    return {k: v for k, v in out.items() if v}


def task_states(tasks: list[dict[str, Any]], seen: dict[str, Any], ended: bool, ended_at: str | None) -> list[dict[str, Any]]:
    """일마다 {id, kind, state, at, text, result} — `result` 는 결과 글이 꼴대로일 때만(`result_of`). 표지가 없는 일은 —
    도는 중이면 첫째가 하는 중, 나머지는 기다림이다.
    끝났으면 첫째는 마지막 표지 뒤에 부름이 있었을 때 확인 안 됨(바꾸는 부름이었는지 모른다), 없었으면 못 함이고, 나머지는 못 함이다(차례대로 하므로
    시작하지 않았다). 표지를 하나도 안 단 판이 무엇이라도 불렀으면 다 확인 안 됨이다."""
    marks, asked = seen["marks"], {n for n in seen["order"] if n not in seen["coded"]}
    first_open = seen["now"] or next((n for n in seen["order"] if n not in marks), None)
    called_after = seen["called_since_mark"] if seen["now"] is None else seen["calling"] is not None
    lost_all = bool(seen["tools"]) and not any(n in marks for n in asked)
    out = []
    for n, task in enumerate(tasks, 1):
        row = {"id": task["id"], "kind": task["kind"], "state": WAITING, "at": None, "text": ""}
        if n in marks:
            row.update(state=marks[n]["state"], at=marks[n]["t"], text=marks[n]["text"])
        elif not ended:
            if n == first_open:
                row.update(state=DOING, at=seen["began"] if seen["now"] else max((m["t"] for m in marks.values()), default=seen["first"]))
        elif lost_all and n in asked:
            row.update(state=UNKNOWN, at=ended_at, text="\n\n".join(seen["loose"]) if n == first_open else "")
        else:
            row.update(state=UNKNOWN if n == first_open and called_after else FAILED, at=ended_at,
                       text="\n\n".join(seen["loose"]) if n == first_open else "")
        row["result"] = result_of(row["text"]) if n in marks else None   # 표지 없이 맺은 일의 글은 실행이 그 일의 결과로 쓴 글이 아니다
        out.append(row)
    return out
