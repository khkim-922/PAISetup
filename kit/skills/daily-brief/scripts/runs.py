"""보고 창에서 맡기신 일을 뒤에서 하는 프로그램(`unattended/handed.py`)에 고르신 말을 채운 답장째 넘기고, 하는 중 · 됐다 · 여쭐 것이 있다 · 못 했다 · 확인 안 됨과 그 까닭을 일마다 창에 돌려 적는다 — 이미 돌고 있거나 된 일은 또 누르셔도 다시 넘기지
않는다. 창 곁의 손(`presses.watch`)이 걸음마다 `step` 을 부른다. 이 파일은 다른 프로그램을 띄우지 않는다 — 실행의 명령은 부르는 쪽이 준 `call` 하나로 부른다(`call_hand.run_unattended`).

- **손은 나르기만 한다** — 누른 창의 보고 글에서 그 일을 찾아 사람이 카드에서 읽은 줄을 적힌 그대로 넘기고, 실행이 쓴 결과를 그대로 창에 적는다
- **한 일은 한 번** — 같은 보고의 같은 일이 도는 판에 들었거나 「못 함」 말고 다른 끝으로 맺었으면 다시 넘기지 않고 그 판을 따른다. 실행은 손과 따로
  돌아, 다시 넘기면 같은 방이 두 번 잡힌다
- **창에 적는 것은 기록에서 지은 모습뿐이다** — 손이 죽었다 다시 떠도 같은 모습이 다시 선다

계약 — 창의 저장소 칸은 `references/DESIGN-window.md` 「맡길 일」의 표, 실행의 명령 · 입력 · 기록은 `DESIGN-unattended.md` 「사람 없는 실행의 문」의 표가 원본이다.
"""

from __future__ import annotations

import dataclasses
import datetime as dt
import json
import pathlib
import re
import time

import brief_const as C
import edge as E
import clock as T
import unattended_link as L
import store as S
from brief_files import is_window, with_materials
from brief_sheet import OPTION_MAX
from brief_letter import own_words, promises_file
from brief_tasks import Task, edited, tasks_of
from task_kinds import ROOM, ROOM_NONE, ROOM_UNSURE, ROOM_WAITING, ROOM_WAITS, UNBOOKED, VIA_RUN, read_only
from records import (ENDED, RUNNING, RUNS_KEEP_DAYS, STARTING, Unreadable, live, read_runs, task_outcome,
                     write_runs)

TASKS_NAME = ".daily-brief-handed-{ms}.json"   # 실행에 줄 맡긴 일 파일 — 사용자 폴더에 잠깐 두고 맡긴 뒤 지운다(실행이 제 자리에 베낀다)
FOLLOW_S = 2.0                                 # 도는 판의 기록을 다시 읽는 사이
MISSING_S = 300                                # 도는 판의 기록이 이만큼 내리 안 읽히면 맺는다 — 들었는지 모르니 확인 안 됨으로
RUN_KEYS = [C.RUN_PREFIX, C.TASK_PREFIX]          # 이 손이 창에서 읽는 칸 — 누름과 일마다의 결과
SESSION = re.compile(r"^[0-9a-fA-F-]{8,64}$")  # claude · Copilot 의 세션 번호 꼴 — 창의 부탁이 들고 온 세션을 이 손이 넘긴 판의 것과 견주기 전에 본다

# 실행의 끝 → 창의 끝(계약 — 창이 읽는 `end`). 다 했다 · 로그인이 끊겼다 · 죽었다 · 천장에서 끊었다
ENDS = {C.RUN_FINISHED: C.PRESS_DONE, C.RUN_LOGIN: C.PRESS_SESSION, C.RUN_DIED: C.PRESS_STOPPED, C.RUN_CUT: C.PRESS_STOPPED}
# 실행의 일 상태 → 창의 일 상태. 기다림은 창이 스스로 끌어내 적지 않는다
STATES = {C.TASK_DOING: C.CARD_DOING, C.TASK_DONE: C.CARD_DONE, C.TASK_ASKED: C.CARD_ASKED, C.TASK_FAILED: C.CARD_FAILED, C.TASK_UNKNOWN: C.CARD_UNSURE}
SETTLED = (C.CARD_DONE, C.CARD_ASKED, C.CARD_UNSURE)   # 맺은 끝 가운데 다시 넘기지 않는 것 — 된 일 · 사람이 이어 답할 일 · 됐는지 모르는 일
SAID = {
    "gone": "누르신 일을 그 보고 글에서 찾지 못해 맡지 않았습니다 — 대화에서 말씀해 주세요",
    "bad": C.TASK_BAD,
    "unpicked": "글에서 아직 안 고르신 말이 있어 맡지 않았습니다 — 고르신 뒤 다시 맡겨 주세요",
    "unedited": "고치신 받는 분이나 붙임을 보고 글에 대지 못해 맡지 않았습니다 — 아무것도 안 바뀌었습니다. 고치신 것을 다시 봐 주세요",
    "unanswered": "물음에 아직 안 고르신 답이 있어 맡지 않았습니다 — 고르신 뒤 다시 맡겨 주세요",
    "unwritten": "맡긴 기록을 남기지 못해 맡지 않았습니다 — 아무것도 안 바뀌었습니다. 다시 맡겨 주세요",
    "unread": "맡긴 기록을 읽지 못해 맡지 않았습니다 — 아무것도 안 바뀌었습니다. 다시 맡겨 주시고, 그래도 안 되면 대화에서 말씀해 주세요",
    "nohand": "맡길 비서 프로그램이 곁에 없어 맡지 않았습니다 — 아무것도 안 바뀌었습니다",
    "lost": "맡기다 창 곁의 비서 프로그램이 멈춰 맡겨졌는지 확인하지 못했습니다 — 다시 맡기시기 전에 됐는지부터 확인해 주세요",
    "missing": "맡긴 일의 기록이 사라져 끝을 확인하지 못했습니다 — 됐는지부터 확인해 주세요",
    "readonly": "끝내지 못했습니다 — 메일을 읽기만 하는 일이라 바뀐 것은 없습니다. 다시 맡기셔도 됩니다",
}
# 뒤의 실행이 못 맡는다고 답한 까닭(계약의 `cannot`) → 사람에게 할 말. 실행의 `message` 는 프로그램의 말(폴더 경로 따위)이라 모르는 까닭일 때만 그대로 쓴다
CANNOT = {
    "nowork": "작업 폴더가 없어 맡지 않았습니다 — 아무것도 안 바뀌었습니다. 설치(PAI Setup)를 한 번 돌리시면 생깁니다",
    "noclaude": "이 PC 에서 Claude Code 를 찾지 못해 맡지 않았습니다 — 아무것도 안 바뀌었습니다. 대화에서 말씀해 주세요",
    "nohand": "회사 메일을 다루는 비서 프로그램이 없어 맡지 않았습니다 — 아무것도 안 바뀌었습니다. 설치(PAI Setup)를 한 번 돌리시면 생깁니다",
}
# 창 곁의 손의 기록(`presses.HAND_LOG`)에 남길 구절
LOG_UNREAD = "맡긴 일 — {key} 를 맡지 않았다(기록을 못 읽었다)"
LOG_UNWRITTEN = "맡긴 일 — {key} 를 맡지 않았다(기록을 못 썼다)"
LOG_TAKEN = "맡긴 일 — {key} 맡음 · 넘길 것 {go} · 따름 {held}"
LOG_LAUNCHED = "맡긴 일 — {key} 넘김 · {how}"
LOG_ORPHANS = "맡긴 일 — 맡았다고만 적고 기록에 없는 누름 {n}개를 못 맡김으로 맺었다"
ANSWERED = "정하신 것"                          # 카드의 물음에 고르신 답 — 실행에 넘길 값의 이름
OWN_BODY = ("메일의 글", "본인이 창에서 직접 고치셨습니다 — 한 자도 바꾸지 않고 그대로 둡니다")   # 모델이 이어받게 됐을 때도 보신 글이 나가게
MORE_HEAD = "결과의 `more` 에 그대로 적을 말"
# 누름이 일의 번호마다 실어 온 것 — 메일의 글에서 고르신 말들 · 카드의 물음에 고르신 답 · 고치신 받는 분과 붙임 · 직접 고치신 글. `decided` 가 이 차례로 받는다
PICKED = ("picks", "asks", "edits", "words")
REFUSED = C.PRESS_REFUSED                      # 누름의 끝 — 아무것도 넘기지 못했다(까닭은 일마다)


# ── 창의 칸 ──────────────────────────────────────────────────────────────────

def press_page(key: str) -> str:
    """누름의 열쇠(`<창 이름>~<ms>`)에서 창 이름."""
    return key.rsplit("~", 1)[0]


def takeable(key: str, value: dict) -> bool:
    """맡을 누름인가 — 맡지도 맺지도 않았고, 누른 지 `brief_const.RUN_TAKE_S` 안이고, 누른 창이 그 열쇠의 창이고, 할 일이 있다. 늦은 누름은 창이
    「못 맡김」으로 맺는다 — 손이 뒤늦게 맡으면 그 뒤에 일이 된다."""
    if value.get("taken") or value.get("ended") or not isinstance(value.get("ids"), list) or not value["ids"]:
        return False
    at = E.pressed_at(value)
    page = press_page(key)
    return (at is not None and -C.RUN_TAKE_S < (T.local_now() - at).total_seconds() < C.RUN_TAKE_S and value.get("brief") == page
            and is_window(page) and all(isinstance(i, str) for i in value["ids"]))


# ── 넘기기 ───────────────────────────────────────────────────────────────────

def last_of(presses: dict, page: str, tid: str, but: str = "") -> tuple[str, dict] | None:
    """그 보고의 그 일을 든 가장 늦은 누름(`but` 은 빼고) — (열쇠, 누름)."""
    found = [(k, v) for k, v in presses.items() if k != but and v.get("page") == page and tid in (v.get("ids") or []) + list(v.get("held") or {})]
    return max(found, key=lambda kv: str(kv[1].get("at", ""))) if found else None


def live_or_settled(presses: dict, page: str, tid: str, but: str) -> str | None:
    """그 일이 이미 넘겨져 돌거나 다시 넘기면 안 될 끝으로 맺었으면 그 누름의 열쇠 — 다시 넘겨도 되면 None."""
    last = last_of(presses, page, tid, but)
    if last is None:
        return None
    key, v = last
    owner = (v.get("held") or {}).get(tid) or key   # 그 일을 실제로 넘긴 누름
    got = task_outcome(presses, key, tid) or {}
    if live(presses.get(owner) or {}):
        return owner if got.get("state") != C.CARD_FAILED else None   # 넘기는 중 · 도는 중 — 그 판의 끝을 따른다
    return owner if got.get("state") in SETTLED else None


def plain_answer(got: object) -> str:
    """카드의 물음에 고르신 답 — 빈칸을 하나로 잇고 길이를 자른 한 줄. 글이 아니면 빈 글."""
    return " ".join(got.split())[:OPTION_MAX] if isinstance(got, str) else ""


def names_of(t: Task) -> str:
    """기록 · 다음 보고에 댈 그 일의 이름 — 「카드 n 「제목」 종류」."""
    return (f"카드 {t.num} " if t.num else "") + f"「{t.card}」 {t.label}"


def decided(t: Task | None, picks, answer, edit=None, words=None) -> tuple[Task | None, str]:
    """누름의 일 하나에 고르신 것(`PICKED`)을 채운다 — (넘길 일, 빈 글), 못 넘기면 (None, 까닭의 이름 — `SAID`)."""
    if t is None or t.row.via != VIA_RUN:
        return None, "gone" if t is None else "bad"
    if isinstance(edit, dict) and edit:
        t = edited(t, edit)
        if t is None:
            return None, "unedited"
    if t.letter is not None:
        body = t.letter.filled(picks) if words is None else own_words(words)
        if body is None:
            return None, "unpicked"
        own = words is not None
        t = dataclasses.replace(t, body=body, own=own, values=(*t.values, *([OWN_BODY] if own else [])))
    if t.asked:
        words = plain_answer(answer)
        if not words:
            return None, "unanswered"
        t = dataclasses.replace(t, values=(*t.values, (ANSWERED, f"{t.asked} → {words}")))
    return t, ""


def sort_press(folder: pathlib.Path, key: str, value: dict, presses: dict) -> dict:
    """누름 하나를 가른다 — {entry: 기록에 남길 누름, go: 실행에 넘길 일}. 이미 넘겨진 일은 그 판을 따르고(`held`), 못 할 일은 그 까닭으로 맺는다.
    누름의 `state` · `end` 는 이 누름이 넘긴 판의 몫이다 — 따르는 판까지 합친 끝은 `overall` 이 짓는다."""
    page = press_page(key)
    entry = press_entry(page, value.get("at"))
    got = S.page_brief(folder, page)               # 누른 창의 보고 글 — 못 읽으면 일마다 「찾지 못했다」로 맺는다
    tasks = tasks_of(got[1]) if got else None
    given = [value.get(name) if isinstance(value.get(name), dict) else {} for name in PICKED]
    go: list[Task] = []
    for tid in dict.fromkeys(value["ids"]):
        t, wrong = decided((tasks or {}).get(tid), *(cell.get(tid) for cell in given))
        if t is None:
            entry["tasks"][tid] = {"state": C.CARD_FAILED, "at": T.local_stamp(), "said": SAID[wrong]}
            continue
        entry["names"][tid], entry["kinds"][tid] = names_of(t), t.kind
        follow = live_or_settled(presses, page, tid, key)
        if follow:
            entry["held"][tid] = follow
        else:
            go.append(t)
    go = [roomless(t, (tasks or {}).values(), {x.id for x in go}, lambda tid: last_of(presses, page, tid, key), presses) for t in go]
    if go:
        entry.update(ids=[t.id for t in go], state=STARTING, end=None)
    elif not entry["held"]:                        # 넘길 것도 따를 것도 없다 — 일마다 까닭이 섰다
        entry.update(end=REFUSED, ended=T.local_stamp())
    return {"entry": entry, "go": go}


def roomless(t: Task, tasks, going: set[str], last, presses: dict) -> Task:
    """같은 카드의 회의실을 두고 메일만 맡기셨으면(칸을 빼셨거나 앞서 못 잡았다) 그 일에 방의 형편을 싣는다 — 글은 앞의 방이 잡혔다고 쓴 것이라, 써 둔 카드가 그렇다고
    말해야 그대로 안 나간다. 함께 맡기신 방은 그 판이 제 끝을 보고 말한다(`handed.by_code`)."""
    if not t.row.letter:
        return t
    said = ""
    for r in tasks:
        if r.id == t.id:
            break
        if r.row is ROOM and (r.card, r.num) == (t.card, t.num) and r.id not in going:
            found = last(r.id)
            said = said or room_now(task_outcome(presses, found[0], r.id) if found else None)
    if not said:
        return t
    words = UNBOOKED.format(room=said)
    return dataclasses.replace(t, values=(*t.values, (MORE_HEAD, words)), deed={**t.deed, "unbooked": words} if t.deed else None)


def room_now(got: dict | None) -> str:
    """맡긴 기록의 회의실이 지금 어떤가 — 잡혔으면 빈 글."""
    state = (got or {}).get("state")
    if state == C.CARD_DONE:
        return ROOM_WAITING if ROOM_WAITS in str(got.get("said") or "") else ""
    return ROOM_UNSURE if state in (C.CARD_UNSURE, C.CARD_DOING) else ROOM_NONE


def press_entry(page: str, at) -> dict:
    """기록에 남길 누름 하나의 틀 — 넘긴 것 없이 맺은 꼴. 넘길 일 · 따를 판 · 일마다의 끝은 부르는 쪽이 채운다."""
    return {"page": page, "at": str(at), "taken": T.local_stamp(), "ids": [], "held": {}, "tasks": {}, "names": {}, "kinds": {},
            "launch": None, "state": ENDED, "end": C.PRESS_DONE, "said": ""}


def launch(folder: pathlib.Path, key: str, entry: dict, go: list[Task], call) -> None:
    """넘길 일을 실행에 넘기고 그 답을 얹는다 — 기록에 「넘기는 중」을 남긴 뒤에 부른다(그 사이 손이 죽어도 다음 손이 그 누름을 다시 넘기지 않는다)."""
    path = folder / TASKS_NAME.format(ms=key.rsplit("~", 1)[-1])
    try:
        path.write_text(json.dumps(tasks_body(folder, key, go), ensure_ascii=False), encoding="utf-8")
    except OSError:
        settle_all(entry, C.CARD_FAILED, SAID["unwritten"], REFUSED)
        return
    try:
        end, rec = L.start(call, path)
    finally:
        path.unlink(missing_ok=True)
    take_start(entry, key, end, rec, call)


def deed_of(t: Task) -> dict | None:
    """그 일을 모델 없이 끝낼 값 — 모델이 할 일이 남았으면 None: 물음에 답을 적으셨다(글을 그 답에 맞춰 다시 쓴다) · 메일의 글이 없다 · 글은 무엇을
    붙였다고 하는데 붙임이 안 적혔다. 직접 고치신 글은 그대로 나가니 첫째와 셋째를 안 본다."""
    if t.asked and not t.own:
        return None
    if t.row.letter and not t.body:
        return None
    if t.row.letter and not t.own and promises_file(t.body) and not (t.cells.files or t.row.carries):
        return None
    return t.deed


def tasks_body(folder: pathlib.Path, key: str, go: list[Task]) -> dict:
    """실행에 줄 맡긴 일 파일의 몸 — `brief` 에 누름의 열쇠를 실어, 끝을 못 받은 판을 도는 판의 목록에서 찾는다."""
    return {"brief": key, "tasks": [{"id": t.id, "kind": t.label, "line": t.line, "card": {"title": t.card, "lines": [with_materials(folder, x) for x in t.run_lines()]},
                                     "labels": list(t.row.labels), "run": t.row.run, **({"body": t.body} if t.body else {}),
                                     **({"deed": deed} if (deed := deed_of(t)) else {})} for t in go]}


def take_start(entry: dict, key: str, end: str, rec: dict, call) -> None:
    """`handed start` 의 끝(`unattended_link.start`)을 누름에 얹는다 — 모르는 끝이면 넘겨졌는지 도는 판의 목록에서 찾는다."""
    if end == L.TOOK:
        entry.update(launch=rec["id"], state=RUNNING)
        absorb(entry, rec)
    elif end == L.NOT_LAUNCHED:
        settle_all(entry, C.CARD_FAILED, SAID["nohand"], REFUSED)
    elif end == L.REFUSED:
        settle_all(entry, C.CARD_FAILED, CANNOT.get(str(rec.get("cannot"))) or str(rec.get("message") or SAID["nohand"]), REFUSED)
    else:
        found_or_lost(entry, L.find_launch(key, call))


def found_or_lost(entry: dict, found: dict | None) -> None:
    """도는 판의 목록에서 찾은 그 누름의 판을 따르게 하고, 못 찾았으면 확인 안 됨으로 맺는다 — 넘겨졌을 수 있다."""
    if found:
        entry.update(launch=found["id"], state=RUNNING)
        absorb(entry, found)
    else:
        settle_all(entry, C.CARD_UNSURE, SAID["lost"], C.PRESS_STOPPED)


def settle_all(entry: dict, state: str, said: str, end: str) -> None:
    """넘기려던 일을 다 그 끝으로 맺는다 — 못 넘긴 판(`REFUSED`)이거나 넘겼는지 모르는 판."""
    for tid in entry["ids"]:
        entry["tasks"][tid] = unsure_row(entry, tid, said) if state == C.CARD_UNSURE else {"state": state, "at": T.local_stamp(), "said": said}
    entry.update(state=ENDED, end=end, ended=T.local_stamp())


def unsure_row(entry: dict, tid: str, said: str) -> dict:
    """됐는지 모르는 일의 칸."""
    at = T.local_stamp()
    return readonly_end(C.CARD_UNSURE, (entry.get("kinds") or {}).get(tid), at) or {"state": C.CARD_UNSURE, "at": at, "said": said}


def readonly_end(state: str, kind: object, at: str) -> dict | None:
    """아무것도 안 바꾸는 종류(`task_kinds.Kind.read_only`)가 「확인 안 됨」으로 끝났으면 그 일의 「못 함」 칸 — 모를 것이 없어 다시 맡겨도 된다. 아니면
    None."""
    return {"state": C.CARD_FAILED, "at": at, "said": SAID["readonly"]} if state == C.CARD_UNSURE and read_only(kind) else None


RESULT_FIELDS = (("said", str), ("facts", list), ("items", list), ("more", str), ("letter", str))   # 실행의 기록 `tasks[].result` 의 칸 — 창의 `brief-task:` 칸과 같은 이름


def absorb(entry: dict, rec: dict) -> None:
    """실행의 기록 하나를 누름에 얹는다 — 일마다의 상태 · 때 · 결과(꼴대로 왔으면 그 칸들, 아니면 온 글 그대로) · 돈 앱 · 이어 갈 세션, 판이 끝났으면
    그 끝. 종류는 넘길 때 적어 둔 것으로 읽는다 — 기록의 `kind` 는 비서가 지은 이름일 수 있다."""
    session = rec.get("session") if isinstance(rec.get("session"), str) else None
    for t in rec.get("tasks") if isinstance(rec.get("tasks"), list) else []:
        if not isinstance(t, dict):
            continue
        state = STATES.get(str(t.get("state")))
        if t.get("id") not in entry["ids"] or state is None:
            continue
        failed = readonly_end(state, (entry.get("kinds") or {}).get(t["id"]), str(t.get("at") or T.local_stamp()))
        if failed:
            entry["tasks"][t["id"]] = failed
            continue
        got = t.get("result") if isinstance(t.get("result"), dict) else None
        row = {"state": state, "at": str(t.get("at") or T.local_stamp())}
        if got:
            row.update({k: got[k] for k, kind in RESULT_FIELDS if isinstance(got.get(k), kind) and got[k]})
            row.setdefault("said", "")
        else:
            row["said"] = str(t.get("text") or "")
        if state in (C.CARD_ASKED, C.CARD_UNSURE) and session:
            row["session"] = session
        entry["tasks"][t["id"]] = row
    entry["cli"] = str(rec.get("cli") or C.CLI_CLAUDE)
    if session:
        entry["session"] = session
    if rec.get("alive") is False:
        entry.update(state=ENDED, end=ENDS.get(str(rec.get("end")), C.PRESS_STOPPED), said=" ".join(str(rec.get("said") or "").split())[:C.SAID_MAX],
                     ended=str(rec.get("ended") or T.local_stamp()))


def follow(presses: dict, call, skip: set[str] = frozenset()) -> bool:
    """도는 판마다 실행의 기록을 다시 읽어 누름에 얹는다 — 바뀌었나. 넘기다 손이 죽은 누름(「넘기는 중」)은 도는 판의 목록에서 찾는다.
    이 손이 맡아 곧 넘길 누름(`skip`)은 넘기다 죽은 누름이 아니다."""
    changed = False
    for key, entry in presses.items():
        if key in skip:
            continue
        if entry.get("state") == STARTING:
            found_or_lost(entry, L.find_launch(key, call))
            changed = True
        elif entry.get("state") == RUNNING and entry.get("launch"):
            changed |= follow_running(entry, call)
    return changed


def follow_running(entry: dict, call) -> bool:
    """도는 판 하나의 기록을 다시 읽어 얹는다 — 바뀌었나. 못 읽으면 그 때를 적고, `MISSING_S` 내리 못 읽으면 남은 일을 확인 안 됨으로 맺는다."""
    rec = L.show(call, entry["launch"])
    if rec is not None:
        before = json.dumps(entry, sort_keys=True, ensure_ascii=False)
        entry.pop("missing", None)
        absorb(entry, rec)
        return json.dumps(entry, sort_keys=True, ensure_ascii=False) != before
    missing = T.parse(entry.get("missing"))
    if missing is None:
        entry["missing"] = T.local_stamp()
        return True
    if (T.local_now() - missing).total_seconds() >= MISSING_S:
        for tid in entry["ids"]:
            if (entry["tasks"].get(tid) or {}).get("state") in (None, C.CARD_DOING):
                entry["tasks"][tid] = unsure_row(entry, tid, SAID["missing"])
        entry.update(state=ENDED, end=C.PRESS_STOPPED, ended=T.local_stamp())
        return True
    return False


# ── 창에 적기 — 기록에서 그 창의 모습을 짓고 다른 칸만 적는다 ─────────────────────────────

def latest(times: list[str]) -> str:
    """때들 가운데 가장 늦은 것 — 실행의 때(UTC)와 이 손의 때(서울)가 섞여 글자로는 못 견준다. 읽을 수 없는 때는 안 센다."""
    known = [(T.parse(x), x) for x in times if T.parse(x) is not None]
    return max(known)[1] if known else ""


def overall(presses: dict, key: str, depth: int = 0) -> tuple[bool, str, str]:
    """누름 하나의 끝 — (맺었나, 끝, 맺은 때). 제가 넘긴 판과 따르는 판이 다 맺어야 맺고, 끝은 더 나쁜 쪽이다. 따르기만 한 누름의 때는 따르는 판들이
    맺은 때다. 따르는 누름이 기록에 없으면 멈춘 것으로 본다."""
    v = presses.get(key)
    if v is None or depth > len(presses):
        return True, C.PRESS_STOPPED, T.local_stamp()
    held = sorted(set((v.get("held") or {}).values()) - {key})
    parts = [] if held and not v.get("ids") else [(not live(v), str(v.get("end") or C.PRESS_DONE), str(v.get("ended") or v.get("taken") or ""))]
    parts += [overall(presses, f, depth + 1) for f in held]
    if not all(p[0] for p in parts):
        return False, "", ""
    ends = [p[1] for p in parts]
    return True, next((e for e in (C.PRESS_SESSION, C.PRESS_STOPPED, REFUSED) if e in ends), C.PRESS_DONE), latest([p[2] for p in parts])


def press_cells(presses: dict, run_rows: dict) -> list[list[str]]:
    """누름마다의 칸 — 맡은 때 · 맺었으면 그 끝(`overall`). 창의 저장소에 맺음이 적혀 있어도 판이 아직 돌면 그 맺음을 걷는다. 창의 저장소에
    없는 누름은 그 창이 지웠거나 다른 Edge 다 — 새로 세우지 않는다."""
    out = []
    for key, entry in presses.items():
        raw = run_rows.get(key)
        if raw is None:
            continue
        value = dict(raw[1])
        want = {**value, "taken": entry["taken"]}
        ended, end, ended_at = overall(presses, key)
        if ended:
            want.update(ended=ended_at or entry["taken"], end=end)
            if entry.get("said"):
                want["said"] = entry["said"]
        else:
            for k in ("ended", "end", "said"):
                want.pop(k, None)
        if want != value:
            out.append([C.RUN_PREFIX + key, E.packed(want)])
    return out


def task_cells(presses: dict, run_rows: dict, task_rows: dict) -> list[list[str]]:
    """일마다의 칸 — 그 일을 든 가장 늦은 누름(창의 저장소에 있는 것)의 끝."""
    out = []
    seen: set[tuple[str, str]] = set()
    for key, entry in sorted(presses.items(), key=lambda kv: str(kv[1].get("at", "")), reverse=True):
        if key not in run_rows:
            continue
        for tid in list(entry.get("ids") or []) + list(entry.get("held") or {}) + list(entry.get("tasks") or {}):
            if (entry["page"], tid) in seen:
                continue
            seen.add((entry["page"], tid))
            got = task_outcome(presses, key, tid)
            if not got:
                continue
            row = {"run": key, **got}
            slot = f"{entry['page']}/{tid}"
            if task_rows.get(slot, (None, None))[1] != row:
                out.append([C.TASK_PREFIX + slot, E.packed(row)])
    return out


# ── 한 걸음 ──────────────────────────────────────────────────────────────────

class Runs:
    """창 곁의 손이 든 맡긴 일 — 기록을 쥐고, 걸음마다 새 누름을 맡고 도는 판을 따르고 창에 적는다."""

    def __init__(self, folder: pathlib.Path, call):
        self.folder, self.call, self.followed = folder, call, 0.0
        self.presses: dict | None = None
        self.pending: dict[str, list] = {}          # 맡았고 아직 안 넘긴 누름 — {열쇠: 넘길 일}. 이 손이 사는 동안만(다시 뜬 손은 기록에서 찾는다)

    def load(self) -> dict | None:
        """기록 — 못 읽으면 None(그 위에 안 쓴다 · 새 누름을 안 넘긴다)."""
        if self.presses is None:
            try:
                self.presses = read_runs(self.folder)
            except Unreadable:
                return None
        return self.presses

    def save(self) -> bool:
        """맡긴 일의 기록을 파일에 쓴다 — 썼으면 True, 못 쓰면 False."""
        try:
            write_runs(self.folder, self.presses or {})
            return True
        except OSError:
            return False

    def busy(self) -> bool:
        """넘기는 중 · 도는 판이 있나 — 있으면 창 곁의 손이 열린 창이 없어도 남아 끝을 받는다."""
        return any(map(live, (self.load() or {}).values()))

    def sessions(self) -> dict[str, str]:
        """이 손이 넘긴 판의 세션 → 그 세션을 낸 명령줄 — 창의 「대화로 이어 가기」가 들고 온 세션을 여기에 대 본다(창의 저장소는 file: 창끼리
        하나라 믿지 않는다)."""
        return {str(v["session"]): str(v.get("cli") or C.CLI_CLAUDE) for v in (self.load() or {}).values()
                if isinstance(v.get("session"), str) and SESSION.match(v["session"])}

    def adopt(self, run_rows: dict, presses: dict) -> bool:
        """손이 없을 때 창이 「못 맡김」으로 맺은 누름을, 그 일이 다 이 손이 넘긴 판에 들었거나 다시 넘기면 안 될 끝이면 그 판을 따르는 누름으로 받는다 —
        실제로는 돌거나 된 일이 「못 맡김」으로 서 있으면 사람이 또 맡긴다. 하나라도 모르는 일이 들었으면 안 받는다. 받았나를 낸다."""
        took = False
        for key, (_, value) in run_rows.items():
            ids = value.get("ids")
            if key in presses or value.get("taken") or value.get("end") not in (C.PRESS_NOHAND, C.PRESS_NOANSWER) or not isinstance(ids, list) or not ids:
                continue
            page = press_page(key)
            holds = {tid: live_or_settled(presses, page, tid, key) for tid in ids if isinstance(tid, str)}
            if len(holds) != len(ids) or not all(holds.values()):
                continue
            names = {tid: ((presses.get(f) or {}).get("names") or {}).get(tid, "") for tid, f in holds.items()}
            presses[key] = {**press_entry(page, value.get("at")), "held": holds, "names": names}
            took = True
        return took

    def orphans(self, run_rows: dict, presses: dict) -> list[list[str]]:
        """창에 맡았다고 적혔는데 기록에 없는 누름을 「못 맡김」으로 맺는 칸 — 손이 「넘기는 중」을 남기기 전에 멈춰 넘긴 것이 없다. 안 맺으면 창은 그
        누름을 「하는 중」에 영영 묶는다. 기록이 걷었을 수 있는 오래된 누름(`RUNS_KEEP_DAYS` 밖)은 건드리지 않는다."""
        cut = T.stamp(T.local_now() - dt.timedelta(days=RUNS_KEEP_DAYS))
        out = []
        for key, (_, value) in run_rows.items():
            if (value.get("taken") and not value.get("ended") and key not in presses and key not in self.pending
                    and str(value.get("taken")) >= cut):
                out += refuse_rows(key, value, SAID["unwritten"])
        return out

    def take(self, tab) -> list[str]:
        """새 누름을 맡기만 한다(넘기기는 `step` 이) — 다른 프로그램을 안 불러 곧 끝나므로, 걸음이 길어진 동안에도 기다리는 손이 불러 누름을
        `brief_const.RUN_TAKE_S` 안에 맡는다. 기록에 남길 구절들을 낸다."""
        if tab is None:
            return []
        presses = self.load()
        said = [self.take_one(tab, key, raw, value, presses) for key, (raw, value) in E.cells(tab.read(RUN_KEYS), C.RUN_PREFIX).items()
                if takeable(key, value) and not (presses is not None and key in presses)]
        return [s for s in said if s]

    def take_one(self, tab, key: str, raw: str, value: dict, presses: dict | None) -> str:
        """누름 하나를 맡는다 — 창에 맡았다고 적고(그 사이 창이 맺었으면 안 맡는다) 기록에 「넘기는 중」을 남긴다. 기록을 못 읽었거나 못 썼으면 일마다
        까닭을 적어 맺는다. 기록에 남길 구절(안 맡았으면 "")."""
        taken = {**value, "taken": T.local_stamp()}
        if not tab.swap(C.RUN_PREFIX + key, raw, E.packed(taken)):
            return ""
        if presses is None:
            tab.write(refuse_rows(key, taken, SAID["unread"]))
            return LOG_UNREAD.format(key=key)
        got = sort_press(self.folder, key, taken, presses)
        presses[key] = got["entry"]
        if not self.save():
            presses.pop(key)
            tab.write(refuse_rows(key, taken, SAID["unwritten"]))
            return LOG_UNWRITTEN.format(key=key)
        if got["go"]:
            self.pending[key] = got["go"]
        return LOG_TAKEN.format(key=key, go=len(got["go"]), held=len(got["entry"]["held"]))

    def step(self, tab) -> list[str]:
        """한 걸음 — 새 누름을 맡고, 맡은 누름을 넘기고, 창이 맺은 누름을 받고, 기록 없는 누름을 맺고, `FOLLOW_S` 마다 도는 판을 따르고, 창에
        적는다. 기록을 못 읽으면 맡기만 한다. 기록에 남길 구절들을 낸다."""
        said = self.take(tab)
        presses = self.load()
        if presses is None:
            return said
        said += self.launch_pending(presses)
        rows = tab.read(RUN_KEYS) if tab is not None else []
        run_rows, task_rows = E.cells(rows, C.RUN_PREFIX), E.cells(rows, C.TASK_PREFIX)
        if self.adopt(run_rows, presses):
            self.save()
        said += self.close_orphans(tab, run_rows, presses)
        self.follow_due(presses)
        changed = press_cells(presses, run_rows) + task_cells(presses, run_rows, task_rows) if tab is not None else []   # 저장소와 다른 칸만
        if changed:
            tab.write(changed)
        return said

    def launch_pending(self, presses: dict) -> list[str]:
        """이 손이 맡아 「넘기는 중」으로 둔 누름을 넘기고 기록을 쓴다 — 누름마다 기록에 남길 구절."""
        said = []
        for key in list(self.pending):
            go = self.pending.pop(key)
            if key in presses:
                launch(self.folder, key, presses[key], go, self.call)
                self.save()
                said.append(LOG_LAUNCHED.format(key=key, how=presses[key].get("launch") or presses[key].get("end")))
        return said

    def close_orphans(self, tab, run_rows: dict, presses: dict) -> list[str]:
        """창에 맡았다고 적혔는데 기록에 없는 누름을 「못 맡김」으로 맺어 창에 적는다(`orphans`) — 맺었으면 기록에 남길 구절 하나."""
        if tab is None:
            return []
        orphans = self.orphans(run_rows, presses)
        if not orphans:
            return []
        tab.write(orphans)
        return [LOG_ORPHANS.format(n=sum(k.startswith(C.RUN_PREFIX) for k, _ in orphans))]

    def follow_due(self, presses: dict) -> None:
        """`FOLLOW_S` 가 지났으면 도는 판을 따르고(`follow` — 곧 넘길 누름은 빼고), 바뀌었으면 기록을 쓴다."""
        if time.monotonic() - self.followed < FOLLOW_S:
            return
        self.followed = time.monotonic()
        if follow(presses, self.call, skip=set(self.pending)):
            self.save()


def refuse_rows(key: str, value: dict, said: str) -> list[list[str]]:
    """맡지 않은 누름의 칸 — 누름은 맺고 일마다 「못 함」과 그 까닭. 아무것도 안 넘겼다."""
    page, at = press_page(key), T.local_stamp()
    rows = [[C.RUN_PREFIX + key, E.packed({**value, "ended": at, "end": REFUSED})]]
    return rows + [[C.TASK_PREFIX + f"{page}/{tid}", E.packed({"run": key, "state": C.CARD_FAILED, "at": at, "said": said})]
                   for tid in value.get("ids") or [] if isinstance(tid, str)]
