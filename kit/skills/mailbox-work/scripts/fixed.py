"""사용자가 직접 고치신 호칭 · 윗분 · 업무 이름이 그 뒤의 어떤 업무 파악보다 이기게 한다 — 고치신 값을 따로 적어 두었다가(`work-fixed.json`) 업무 파일을 쓸 때마다 다시 얹고, 업무 이름을 바꾸기 · 합치기 · 빼기 · 되살리기와 줄 끝의
「직접 고치심」 표가 여기서 정해진다.

    {"format": 1, "user": {"부를 호칭": {"value": "상무님", "at": "2026-12-25"}},
     "areas": [{"was": "대외", "now": "", "line": "- 대외 — 포럼 · 강연", "at": "2026-12-25"}]}

갈래는 이름을 바꾸시면 그 일들이 새 이름으로, 이미 있는 이름이면 그 갈래로 합쳐진다. 빼시면(`now` 가 빈 글) 갈래의 줄만 걷고 일에 단 이름은 그대로 둔다 — 갈래에 없는 이름이라 그 일은 끝 묶음에
서고, 되살리시면 제자리로 돌아온다. 사용자 폴더의 이 파일만 읽고 쓴다.
"""

from __future__ import annotations

import datetime as dt
import json
import pathlib
import re
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))   # 곁의 바탕 — `-I` 로 돌아도 싣는다
from store_base import Unreadable, read_json, write_text  # noqa: E402
from work_facts import AREA_ROW, AREA_TAG, AREAS, BOSS, CALL, DATES, DONE, FIXED_FILE, OPEN, REPORTS, TASKS, USER, USER_ROW  # noqa: E402

TAGGED = (TASKS, DATES, DONE, OPEN)            # 일마다 갈래를 다는 절
KNOWN = ("이름", "주소", "직급", "직책", "부서", CALL, BOSS, REPORTS)   # 업무 파일에 아직 없어도 고치실 수 있는 「사용자」 줄 — lane.md 「업무 파일」이 든다
SPLIT = (CALL, BOSS, REPORTS)                  # 뒤에 「 · <갈래>」가 붙기도 하는 줄
NOTE = " (직접 고치심 · {at})"                    # 고치신 줄 끝의 표 — 업무 파악은 이 줄을 고치지 않는다
OWN = r" \(직접 고치심 · [^()]*\)$"
HEAD = re.compile(r"^##\s+(?P<name>.*?)\s*(?:\(.*)?$")


class NoSuch(ValueError):
    """그 이름의 줄이 업무 파일에 없다 — 있는 이름들을 든다."""


def read(folder: pathlib.Path) -> dict:
    """고치신 값들 — 없으면 빈 것. 못 읽으면 `store_base.Unreadable`(그 위에 쓰면 고치신 값이 사라진다)."""
    got = read_json(folder / FIXED_FILE) or {}
    return {"format": 1, "user": dict(got.get("user") or {}), "areas": list(got.get("areas") or [])}


def write(folder: pathlib.Path, fixed: dict) -> None:
    """고치신 값들을 적는다."""
    write_text(folder / FIXED_FILE, json.dumps(fixed, ensure_ascii=False, indent=1) + "\n", newline="\n")


# ── 고친다 ───────────────────────────────────────────────────────────────────

def set_user(fixed: dict, text: str, label: str, value: str) -> None:
    """「사용자」의 한 줄을 고치신 값으로 — 빈 값이면 고치신 것을 거두고 다음 업무 파악이 다시 짓는다. 업무 파일에 있는 줄도 아는 이름(`KNOWN`)도 아니면
    `NoSuch` — 받으면 옛 줄이 그대로 남고 다른 이름의 줄이 하나 더 선다."""
    have = [m["label"] for row in rows_of(text, USER) for m in [re.match(USER_ROW, row)] if m]
    if label not in (*have, *KNOWN, *fixed["user"]) and not label.startswith(tuple(f"{x} · " for x in SPLIT)):
        raise NoSuch(" · ".join(f"「{x}」" for x in dict.fromkeys([*have, *KNOWN])))
    if value:
        fixed["user"][label] = {"value": value, "at": f"{dt.date.today():%Y-%m-%d}"}
    else:
        fixed["user"].pop(label, None)


def set_area(fixed: dict, text: str, was: str, now: str) -> None:
    """갈래 하나의 이름을 바꾸거나(`now`) · 합치거나(있는 이름) · 빼거나(빈 글) · 뺀 것을 되살린다(`now` 가 제 이름). 없는 갈래면 `NoSuch`."""
    lines = {m["name"].strip(): row for row in rows_of(text, AREAS) for m in [re.match(AREA_ROW, row)] if m}
    if was not in lines and all(e["was"] != was or e["now"] for e in fixed["areas"]):
        raise NoSuch(" · ".join(lines) or "없음")
    line = lines.get(was) or next(e["line"] for e in fixed["areas"] if e["was"] == was)
    fixed["areas"] = [e for e in fixed["areas"] if e["was"] not in (was, now)]
    if now != was or was not in lines:                # 되살린 것도 적는다 — 줄이 업무 파일에서 이미 걷혔다
        fixed["areas"].append({"was": was, "now": now, "line": line, "at": f"{dt.date.today():%Y-%m-%d}"})


def named(fixed: dict, name: str) -> str:
    """갈래 이름의 지금 이름 — 바꾸신 차례를 끝까지 따른다. 빼신 것이면 빈 글."""
    now = {e["was"]: e["now"] for e in fixed["areas"]}
    seen: set[str] = set()
    while name in now and now[name] != name and name not in seen:
        seen.add(name)
        name = now[name]
    return name


# ── 얹는다 ───────────────────────────────────────────────────────────────────

def laid(text: str, fixed: dict) -> str:
    """업무 파일의 글에 고치신 값을 얹은 글 — 「사용자」의 줄을 그 값으로, 갈래와 일에 단 이름을 지금 이름으로."""
    out: list[str] = []
    for name, rows in blocks(text):
        if name == USER:
            rows = user_rows(rows, fixed["user"])
        elif name == AREAS:
            rows = area_rows(rows, fixed)
        elif name in TAGGED:
            rows = [re.sub(AREA_TAG, lambda m: f"[{named(fixed, m['name'].strip()) or m['name']}]", r, count=1) for r in rows]
        out += rows
    return "\n".join(out) + ("\n" if text.endswith("\n") else "")


def blocks(text: str) -> list[tuple[str, list[str]]]:
    """글을 절마다 — (절의 이름, 머리 줄까지 든 줄들). 첫 절 앞의 글은 이름이 빈 글이다."""
    out: list[tuple[str, list[str]]] = [("", [])]
    for row in text.rstrip("\n").split("\n"):
        if m := HEAD.match(row):
            out.append((m["name"], []))
        out[-1][1].append(row)
    return out


def rows_of(text: str, name: str) -> list[str]:
    """절 하나의 줄들 — 머리는 빼고."""
    return next((rows[1:] for n, rows in blocks(text) if n == name), [])


def user_rows(rows: list[str], user: dict) -> list[str]:
    """「사용자」 절 — 고치신 줄은 그 값과 고치신 날로, 없던 줄은 끝에. 고치셨다가 거두신 줄은 걷는다."""
    left, out = dict(user), []
    for row in rows:
        m = re.match(USER_ROW, row)
        got = left.pop(m["label"], None) if m else None
        if m and not got and re.search(OWN, row):         # 거두신 값이다 — 줄을 걷어 다음 업무 파악이 다시 찾게 한다
            continue
        out.append(user_row(m["label"], got) if got else row)
    return with_tail(out, [user_row(k, v) for k, v in left.items()])


def user_row(label: str, got: dict) -> str:
    """고치신 「사용자」 줄 하나."""
    return f"- {label}: {got['value']}" + NOTE.format(at=got["at"])


def area_rows(rows: list[str], fixed: dict) -> list[str]:
    """「업무」 절 — 바꾸신 이름으로, 빼신 갈래는 걷고, 합치신 갈래는 받는 쪽의 줄 하나로, 되살리신 갈래는 다시 세운다."""
    own = {m["name"].strip() for row in rows for m in [re.match(AREA_ROW, row)] if m}
    seen: set[str] = set()
    out = []
    for row in rows:
        m = re.match(AREA_ROW, row)
        if m is None:
            out.append(row)
            continue
        now = named(fixed, m["name"].strip())
        if now and now not in seen and (now == m["name"].strip() or now not in own):
            seen.add(now)
            out.append(row.replace(m["name"], now, 1))
    back = [e["line"] for e in fixed["areas"] if e["now"] == e["was"] and e["was"] not in seen]
    return with_tail(out, back)


def with_tail(rows: list[str], more: list[str]) -> list[str]:
    """절의 끝(빈 줄들 앞)에 줄을 더한다."""
    end = len(rows)
    while end and not rows[end - 1].strip():
        end -= 1
    return rows[:end] + more + rows[end:]


__all__ = ["NoSuch", "Unreadable", "laid", "named", "read", "set_area", "set_user", "write"]
