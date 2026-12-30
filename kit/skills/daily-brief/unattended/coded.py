"""맡기신 일 가운데 값이 다 찬 것을 AI 없이 끝낸다 — 회의실을 잡고, 답장 · 전달 · 새 메일을 임시보관함에 두고, Teams 회의를 보내며, 이미 답하셨거나 새 메일이 왔으면 멈추고, 끝난 카드에 설 말(받는 분 · 붙임 · 못 넣은 사외 분)을
짓는다. 적힌 대로 못 끝내면 바꾸기 전에 멈춰 모델에게 넘기고, 됐는지 모르면 다시 부르지 않는다.

    end = do(deed, body, places, calling)       # {state, said, facts, more} — 그 카드에 설 끝

값은 사람이 카드에서 읽으신 그대로다 — 여기서 고르거나 고쳐 쓰지 않는다. 적힌 대로 끝낼 수 없으면 바꾸기 전에 멈춰 까닭을 올리고(`Left` — 그 일은 모델이 이어받는다),
바꾸는 부름을 한 뒤 됐는지 모르면 「확인 안 됨」으로 맺는다 — 아무도 다시 부르지 않는다. 답장은 두기 전에 그 메일 뒤로 오간 것이 있나 본다(`moved_on`).
"""

from __future__ import annotations

import contextlib
import json
import pathlib
import re
import subprocess
import tempfile
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

import cli
import clock as T
import proc_base as P
import senders as SD
import unattended_const as C
from brief_const import (DEED_FORWARD, DEED_MAIL, DEED_REPLY, DEED_REPLY_ALL, DEED_ROOM, DEED_TEAMS, TASK_DONE, TASK_FAILED,
                         TASK_UNKNOWN)
from brief_put import span_words
from cli import end_line, person_said
from company import EXIT_SESSION
from gathered import DECOR
from mail_lines import bare, rows_of
from task_kinds import NO_FILES, ROOM_TITLE, ROOM_WAITS

CALL_S = C.HAND_TIMEOUT_S                      # 회사 손 한 번의 시한(초)
TEAMS_SEND_S = 4 * CALL_S + 60                 # Teams 회의 보내기의 시한 — 일정 읽기 · 보낸 뒤 다시 찾기 · 웹 Teams 세 판(보내기 · 링크 읽기 · 자동 기록 켜기 — company-teams `teams_web.RUN_S`)을 다 덮는 위
ROOM_BOOK_S = 2 * CALL_S + 60                  # 회의실 넣기의 시한 — 넣기와 자동 기록을 켜는 웹 Teams 한 판
LETTER_MOST = 120                              # 끝난 카드에 옮겨 보일 글의 글자 — 글은 임시보관함에 그대로 있다
UNMEASURED = "보내시기 전에 첨부가 제대로 붙었는지 한 번 봐 주세요"
NOTES_NAME = re.compile(r"^CN=([^/]+)/")        # 웹메일의 편집 화면이 드는 사람 이름
ADDRESS = re.compile(r"<([^<>]+)>\s*$")
ROOM_PENDING = "pending"                       # 회의실 손의 끝 낱말 — 승인이 있어야 서는 방
TEAMS_SAID = {"sent": "", "sent_unseen": "초대는 갔지만 Teams 일정에서 아직 못 찾았습니다 — 잠시 뒤 일정에서 확인해 주세요",
              "already": "같은 제목 · 같은 시각의 Teams 회의가 이미 있어 보내지 않았습니다 — 그 회의의 참석자를 한 번 봐 주세요"}   # 일정 손이 「보냈다 · 이미 갔다」로 답한 끝 낱말 → 카드에 설 말
UNSURE = {DEED_ROOM: "회의실 예약이 됐는지 확인하지 못했습니다 — 회의실 예약 화면의 내 예약에서 먼저 봐 주세요. 잡혔으면 안내 메일이 이미 갔을 수 있어 다시 잡지 않았습니다",
          DEED_TEAMS: "Teams 회의가 보내졌는지 확인하지 못했습니다 — Teams 일정에서 그 시각을 먼저 봐 주세요. 갔으면 초대가 이미 나갔을 수 있어 다시 보내지 않았습니다",
          **dict.fromkeys((DEED_REPLY, DEED_REPLY_ALL, DEED_FORWARD, DEED_MAIL), "메일이 임시보관함에 들었는지 확인하지 못했습니다 — 웹메일 임시보관함을 봐 주세요")}


@dataclass(frozen=True)
class Saved:
    """저장된 임시메일 한 통 — 번호 · 제목 · 받는 사람과 참조(메일 손이 낸 줄 — Notes 이름은 이름만) · 첨부의 이름. 다 저장된 판에서 읽은 것이다."""
    unid: str
    title: str
    to: tuple[str, ...]
    cc: tuple[str, ...]
    files: tuple[str, ...]

    @classmethod
    def of(cls, answer: dict[str, Any]) -> Saved:
        """메일 손이 저장한 답 → 그 판."""
        to, cc = (tuple(m[1] if (m := NOTES_NAME.match(x)) else x for x in answer[k]) for k in ("to", "cc"))
        return cls(answer["unid"], answer["subject"].strip(), to, cc, tuple(answer["files"]))


class Left(Exception):
    """적힌 값 그대로는 못 끝낸다 — 아무것도 안 바꿨다. 글은 이어받을 모델에게 줄 「여기까지」다."""


class Unknown(Exception):
    """모르는 주소에서 온 첨부를 붙이라는 일이다 — 받지 않았고, 다른 길로 받게 넘기지도 않는다. 글은 카드에 설 말이다."""


class LoggedOut(Exception):
    """사내 세션이 없다 — 아무것도 안 바꿨다."""


def do(deed: dict[str, Any], body: pathlib.Path | None, places: dict[str, pathlib.Path], calling: Callable[[], None]) -> dict[str, Any]:
    """값이 다 찬 일 하나를 끝까지 — `calling` 은 바꾸는 부름 바로 앞에서 부른다(그 뒤에 죽으면 됐는지 모른다고 읽게). 못 끝내면 `Left` · `LoggedOut`."""
    if deed.get("start") and deed["start"] <= f"{T.seoul_now():%Y-%m-%d %H:%M}":
        return ended(TASK_FAILED, "시작 시각이 지나 하지 않았습니다")
    try:
        return DOERS[deed["hand"]](deed, body, places, calling)
    except Unknown as why:
        return ended(TASK_FAILED, str(why))


def ended(state: str, said: str = "", facts: list[tuple[str, str]] = (), more: str = "") -> dict[str, Any]:
    """그 카드에 설 끝 — 빈 값의 이름표는 뺀다."""
    return {"state": state, "said": said, "facts": [[k, v] for k, v in facts if v], "more": more}


def call(script: pathlib.Path | None, args: list[str], timeout: float = CALL_S) -> tuple[int, dict[str, Any]]:
    """회사 손 한 번 — (종료 값, 답). 손이 없으면 `Left`. 시한을 넘겼거나 답이 꼴이 아니면 답이 빈 것이다."""
    if script is None:
        raise Left("이 PC 에 그 일을 하는 회사 손이 없다")
    try:
        done = P.run_python(script, args, timeout)
    except (subprocess.TimeoutExpired, OSError):
        return -1, {}
    try:
        got = json.loads(done.stdout.decode("utf-8", "replace"))
    except ValueError:
        got = {}
    return done.returncode, got if isinstance(got, dict) else {}


def looked(script: pathlib.Path | None, args: list[str]) -> tuple[int, dict[str, Any]]:
    """안 바꾸는 부름 — 세션이 없다는 답이면 `LoggedOut`."""
    code, got = call(script, args)
    if code == C.HAND_EXIT_SESSION:
        raise LoggedOut
    return code, got


def why_of(got: dict[str, Any], code: int) -> str:
    """손이 멈춘 까닭 — 막은 것들 · 사람에게 한 말. 없으면 종료 값."""
    told = [str(got[k]).split("\n다음:")[0] for k in ("message", "state_word", "said") if got.get(k)][:1]   # 「다음: …」은 손을 부른 모델에게 하는 말이다
    said = got.get("blocks") or [person_said(end_line(x)) for x in told]
    return " · ".join(said) or f"종료 {code}"


def names(people: list[dict[str, str]]) -> str:
    """사람들의 이름 — 사람이 카드에서 읽으신 그대로."""
    return " · ".join(p["name"] for p in people)


def addresses(deed: dict[str, Any]) -> list[str]:
    """사람들의 주소."""
    return [p["address"] for p in deed["people"]]


# ── 회의실 ───────────────────────────────────────────────────────────────────

def record_said(got: dict[str, Any]) -> str:
    """회의를 잡은 손이 자동 기록을 켠 끝 — 못 켰으면 회의 때 누르실 것까지 그 말이 든다."""
    return str((got.get("record") or {}).get("say") or "")


def book_room(deed, body, places, calling) -> dict[str, Any]:
    """회의실 잡기 — 미리 보고, 막는 것이 없으면 그 판의 열쇠로 넣는다."""
    script = places.get("meeting")
    given = ["--room", deed["room"], "--title", deed["title"], "--start", deed["start"], "--end", deed["end"], "--to", *addresses(deed)]
    code, seen = looked(script, ["preview", *given])
    if code != C.HAND_EXIT_OK or seen.get("state") != "ready" or not seen.get("key"):
        raise Left(f"회의실 손으로 미리 보니 적힌 대로 잡을 수 없어 넣지 않았다 — {why_of(seen, code)}")
    calling()
    code, got = call(script, ["book", *given, "--confirm", seen["key"]], ROOM_BOOK_S)
    state, made = got.get("state"), got.get("booking") or {}
    if state == "blocked" or code == C.HAND_EXIT_STALE:
        raise Left(f"넣으려는 사이 바뀐 것이 있어 회의실 손이 넣지 않았다 — {why_of(got, code)}")
    if state not in ("booked", "already", ROOM_PENDING):
        return ended(TASK_UNKNOWN, UNSURE[DEED_ROOM])
    teams = made.get("teams") if isinstance(made.get("teams"), dict) else {}
    facts = [("회의실", " · ".join(seen.get("rooms") or [])), ("때", span_words(deed["start"], deed["end"])), ("참석", names(deed["people"])),
             ("Teams", str(teams.get("link") or "")), ("자동 기록", record_said(got)), ("내 일정", ROOM_TITLE.format(title=deed["title"]))]
    said = {"already": "이미 잡혀 있던 예약입니다 — 새로 잡지 않았습니다", ROOM_PENDING: f"승인이 있어야 하는 회의실이라 아직 「{ROOM_WAITS}」입니다"}.get(state, "")
    return ended(TASK_DONE, said, facts)


# ── Teams 회의 ──────────────────────────────────────────────────────────────

def send_teams(deed, body, places, calling) -> dict[str, Any]:
    """Teams 회의 보내기 — 보낼 판을 미리 보고, 막는 것이 없으면 그 판의 열쇠로 보낸다. 손이 보낸 뒤 내 Teams 일정에서 다시 찾은 회의의 참가 링크를
    카드에 싣는다. 일정 손이 보내기 전에 멈췄으면(앞서 보낸 같은 회의가 있나 못 봤다 · 창이 본 판과 달랐다 · 로그인이 끊겼다) 안 보낸 것이다."""
    script = places.get("calendar")
    note = ["--note", deed["note"]] if deed.get("note") else []
    given = ["teams-meeting", "--send", "--title", deed["title"], "--start", deed["start"], "--end", deed["end"], *note, "--to", *addresses(deed)]
    code, seen = looked(script, given)
    if code != C.HAND_EXIT_OK or seen.get("state") != "ready" or not seen.get("key"):
        raise Left(f"일정 손으로 미리 보니 Teams 회의를 적힌 대로 보낼 수 없어 보내지 않았다 — {why_of(seen, code)}")
    calling()
    code, got = call(script, [*given, "--confirm", seen["key"]], TEAMS_SEND_S)
    state = got.get("state")
    if code == C.HAND_EXIT_STALE:
        raise Left(f"보내려는 사이 바뀐 것이 있어 일정 손이 보내지 않았다 — {why_of(got, code)}")
    if code == C.HAND_EXIT_SESSION:
        raise LoggedOut
    if got.get("error"):
        raise Left(f"일정 손이 Teams 회의를 보내기 전에 멈췄다 — {why_of(got, code)}")
    if state not in TEAMS_SAID:
        return ended(TASK_UNKNOWN, f"{UNSURE[DEED_TEAMS]} ({why_of(got, code)})")
    facts = [("제목", deed["title"]), ("때", span_words(deed["start"], deed["end"])), ("참석", names(deed["people"])),
             ("Teams", str((got.get("teams") or {}).get("meeting_url") or "")), ("자동 기록", record_said(got)), ("안내 글", deed.get("note", ""))]
    return ended(TASK_DONE, TEAMS_SAID[state], facts)


# ── 메일 ────────────────────────────────────────────────────────────────────

def save_mail(deed, body, places, calling) -> dict[str, Any]:
    """새 메일 — 적힌 받는 분 · 참조 · 붙임과 제목으로 둔다."""
    with files_ready(deed, places) as files:
        return saved(deed, body, places, calling, ["new", "--subject", deed["title"], *to_args(deed["people"]), *to_args(deed["cc"], "--cc"), *files], [])


def save_reply(deed, body, places, calling) -> dict[str, Any]:
    """답장 · 전체 답장 — 그 메일 뒤로 오간 것이 없을 때만 둔다. 볼 수 없었으면 두되 그렇다고 카드에 적는다. 전체 답장의 받는 사람은 답장 화면이 채우고, 카드에 적힌
    분들과 다르면 저장한 뒤 맞춘다(`refit`). 창에서 분들을 고치셨으면(`exact`) 처음부터 그분들로 둔다 — 빼신 분이 한순간도 들지 않게."""
    letter, moved, more = moved_on(deed["mail"], places, answered=True)
    if moved:
        raise Left(moved)
    everyone = deed["hand"] == DEED_REPLY_ALL
    sender = ADDRESS.search(letter.get("from", ""))
    exact = everyone and bool(deed.get("exact"))
    filled = (everyone and not exact) or (sender is not None and [sender[1].casefold()] == [p["address"].casefold() for p in deed["people"]] and not exact)   # 화면이 채우는 그대로다
    people = [] if filled else ["--replace", "to", *to_args(deed["people"]), *(["--replace", "cc"] if exact else [])]
    with files_ready(deed, places) as files:
        return saved(deed, body, places, calling, ["all" if everyone else "reply", deed["mail"], *people, *([] if everyone and not exact else to_args(deed["cc"], "--cc")), *files], more)


def save_forward(deed, body, places, calling) -> dict[str, Any]:
    """전달 — 원래 글과 첨부를 실어 적힌 분들께. 붙임을 적었으면 그 메일의 첨부 가운데 나머지는 뺀다. 서명 그림 · 초대 조각은 붙임에 안 서는 것이라, 다 빼실 때만 뺀다."""
    _, moved, more = moved_on(deed["mail"], places, answered=False)
    if moved:
        raise Left(moved)
    drop: list[str] = []
    if deed["files"] or deed.get("bare"):
        kept, held = {f["name"] for f in deed["files"]}, set(files_on(deed["mail"], places)["files"])
        if not kept <= held:
            raise Left(f"전달하지 않았다 — 그 메일에 없는 첨부가 적혀 있다: {' · '.join(sorted(kept - held))}")
        drop = [x for name in sorted(held - kept) if deed.get("bare") or not DECOR.search(name) for x in ("--detach", name)]
    return saved(deed, body, places, calling, ["forward", deed["mail"], *to_args(deed["people"]), *to_args(deed["cc"], "--cc"), *drop], more)


def to_args(people: list[dict[str, str]], flag: str = "--to") -> list[str]:
    """사람들을 주는 인자."""
    return [x for p in people for x in (flag, p["address"])]


# ── 붙일 것 ──

def files_on(unid: str, places: dict[str, pathlib.Path]) -> dict[str, Any]:
    """그 메일의 첨부 이름들(`files`)과 보낸 분(`from`) — 못 봤으면 `Left`."""
    code, got = looked(places.get("mail"), ["attachment", unid, "--json"])
    if code != C.HAND_EXIT_OK or "files" not in got:
        raise Left(f"붙일 파일이 있는 메일을 열지 못했다 — {why_of(got, code)}")
    return got


@contextlib.contextmanager
def files_ready(deed: dict[str, Any], places: dict[str, pathlib.Path]):
    """붙일 것들을 메일 손에 줄 인자로 — 문서함의 문서는 그 열쇠로, 메일의 첨부는 받아 둔 파일로(그 첨부가 문서함 문서를 가리키면 그 열쇠로). 받아 둔 것은 메일을 둔 뒤 지운다."""
    with tempfile.TemporaryDirectory(prefix="daily-brief-files-") as at:
        args: list[str] = []
        for i, f in enumerate(deed["files"]):                       # 파일마다 제 폴더 — 다른 메일의 같은 이름 첨부가 서로를 덮지 않게
            args += ["--attach-ecm", f["doc"]] if f["doc"] else fetched(f, pathlib.Path(at) / str(i), places)
        yield args


def fetched(f: dict[str, str], at: pathlib.Path, places: dict[str, pathlib.Path]) -> list[str]:
    """메일의 첨부 하나를 받아 붙일 인자로 — 그 이름의 첨부가 없거나 못 받았으면 `Left`."""
    seen = files_on(f["mail"], places)
    files = seen["files"]
    if f["name"] not in files:
        raise Left(f"붙이지 않았다 — 그 메일에 「{f['name']}」이라는 첨부가 없다")
    try:
        how = SD.knows(places["home"], seen["from"])
    except cli.Stop as stop:
        raise (LoggedOut if stop.code == EXIT_SESSION else Left)(f"「{f['name']}」을 보낸 분을 가려 보지 못해 붙이지 않았다 — {stop.line}") from stop
    if not SD.known(how):
        raise Unknown(f"「{f['name']}」을 붙이지 않았습니다 — {SD.FACTS[how]}. 보낸 분이 맞는지 확인되시면 직접 붙여 주세요")
    at.mkdir(parents=True, exist_ok=True)
    code, got = looked(places.get("mail"), ["attachment", f["mail"], "--save", str(files.index(f["name"]) + 1), "--out", str(at), "--json"])
    if got.get("keys"):
        return ["--attach-ecm", got["keys"][0]["key"].lower()]
    path = pathlib.Path((got.get("saved") or [{"path": at / f["name"]}])[0]["path"])      # 남긴 이름은 메일 손이 정한다 — 겹치는 이름 앞에 번호를 붙인다
    if code != C.HAND_EXIT_OK or not path.is_file():
        raise Left(f"「{f['name']}」 첨부를 받지 못해 붙이지 않았다 — {why_of(got, code)}")
    if path.name != f["name"]:                       # 받는 분께는 본디 이름으로 간다 — 제 폴더라 번호를 떼도 겹치지 않는다
        path = path.replace(path.with_name(path.name.removeprefix(f"{files.index(f['name']) + 1}-")))
    return ["--attach", str(path)]


# ── 임시보관함에 두고 그 판을 읽는다 ──

def saved(deed, body, places, calling, start: list[str], more: list[str]) -> dict[str, Any]:
    """메일 손으로 임시보관함에 두고 그 화면을 띄운 끝 — 카드에 설 받는 분 · 참조 · 붙임은 저장된 판에서 읽은 것이다. 주소록에 없는 분(사외)의 주소를 손이 안 받으면
    그분만 빼고 두고, 직접 넣으시라고 카드에 적는다. 글이 잡았다고 한 회의실이 안 잡혔으면(`unbooked`) 그 말을 맨 앞에 세운다."""
    calling()
    code, got = draft(places, [*start, "--body-file", str(body)])
    outside = [p for p in (*deed["people"], *deed["cc"]) if code == C.HAND_EXIT_ARGS and p["address"] in str(got.get("said") or "")]
    if outside:
        fewer = without(start, {p["address"] for p in outside})
        if start[0] in ("new", "forward") and "--to" not in fewer:
            return ended(TASK_FAILED, "받는 분이 사외 분이라 메일을 두지 못했습니다 — 이 손은 회사 주소록에 있는 분만 넣을 수 있습니다. 웹메일에서 새 메일로 여시고 이 글을 붙여 주세요",
                         [("받는 분", names(deed["people"])), ("글", clipped(body))])
        code, got = draft(places, [*fewer, "--body-file", str(body)])
        more = [*more, f"{outside_words(outside)} 사외 분이라 못 넣었습니다 — 띄운 화면에서 직접 넣어 주세요"]
    if code in (C.HAND_EXIT_ARGS, C.HAND_EXIT_STALE):
        raise Left(f"메일 손이 적힌 대로 둘 수 없다고 해 저장하지 않았다 — {why_of(got, code)}")
    if code != C.HAND_EXIT_OK or not got.get("unid"):
        return ended(TASK_UNKNOWN, UNSURE[deed["hand"]])
    now, wrong = refit(deed, Saved.of(got), places, {p["address"] for p in outside})
    lost = [f["name"] for f in deed["files"] if not any(is_file(f, x) for x in now.files)]
    wrong += [f"{' · '.join(lost)} 파일이 붙었는지 확인하지 못했습니다 — 보내시기 전에 봐 주세요"] if lost else []
    wrong += [UNMEASURED] if got["unmeasured"] else []
    return ended(TASK_DONE, "화면은 못 띄웠습니다 — 웹메일 임시보관함에서 여시면 됩니다" if not got["shown"] else "",
                 [("받는 분", " · ".join(called(x, deed) for x in now.to)), ("참조", " · ".join(called(x, deed) for x in now.cc)), ("붙임", " · ".join(next((f["name"] for f in deed["files"] if is_file(f, x)), x) for x in now.files) or (NO_FILES if deed.get("bare") else "")),
                  ("제목", now.title or deed.get("title", "")), ("글", clipped(body))], " · ".join([*([deed["unbooked"]] if deed.get("unbooked") else []), *more, *wrong]))


def draft(places: dict[str, pathlib.Path], args: list[str]) -> tuple[int, dict[str, Any]]:
    """메일 손의 `draft` 한 번 — 저장하는 부름이다."""
    return call(places.get("mail"), ["draft", *args, "--json"])


def without(args: list[str], addresses: set[str]) -> list[str]:
    """받는 사람 인자에서 그 주소들을 뺀 것."""
    out, i = [], 0
    while i < len(args):
        if args[i] in ("--to", "--cc") and args[i + 1] in addresses:
            i += 2
            continue
        out.append(args[i])
        i += 1
    return out


def refit(deed: dict[str, Any], now: Saved, places: dict[str, pathlib.Path], outside: set[str]) -> tuple[Saved, list[str]]:
    """저장된 판의 사람들을 카드에 적힌 분들과 견줘, 답장 화면이 채운 분이 다르면 한 번 맞춘다 — (맞춘 판, 카드에 달 말). 못 맞췄으면 누가 다른지 카드에 적는다 — 아직 안
    나간 글이라 사람이 화면에서 고치실 수 있다."""
    want = [p for p in (*deed["people"], *deed["cc"]) if p["address"] not in outside]
    if deed["hand"] == DEED_REPLY_ALL and off_by(want, now) != ([], []):
        everyone = ["--replace", "to", *to_args([p for p in deed["people"] if p in want]), "--replace", "cc", *to_args([p for p in deed["cc"] if p in want], "--cc")]
        code, got = draft(places, ["draft", now.unid, *everyone])
        now = Saved.of(got) if code == C.HAND_EXIT_OK and got.get("unid") else now
    missing, extra = off_by(want, now)
    return now, [*([f"{' · '.join(missing)} — 받는 사람에 안 들었습니다. 띄운 화면에서 넣어 주세요"] if missing else []),
                 *([f"{' · '.join(extra)} — 카드에 없는 분인데 답장 화면이 받는 사람에 넣었습니다. 보내시기 전에 봐 주세요"] if extra else [])]


def is_him(person: dict[str, str], row: str) -> bool:
    """저장된 판의 사람 줄이 카드의 그분인가 — 주소가 들었거나, 이름만 선 줄이면 이름이 같다."""
    return person["address"].casefold() in row.casefold() or person["name"].split()[0] == row.split(" · ")[0].split("/")[0].strip()


def is_file(f: dict[str, str], row: str) -> bool:
    """저장된 판의 첨부가 카드의 그 파일인가 — 문서함의 문서는 이름 뒤에 꼴과 크기가 붙는다."""
    return row == f["name"] or (bool(f["doc"]) and row.startswith(f["name"].rsplit(".", 1)[0]))


def off_by(want: list[dict[str, str]], now: Saved) -> tuple[list[str], list[str]]:
    """(카드에 있는데 저장된 판에 없는 분, 저장된 판에만 있는 분) — 받는 사람과 참조를 합쳐 본다."""
    rows = [*now.to, *now.cc]
    return [p["name"] for p in want if not any(is_him(p, r) for r in rows)], [r for r in rows if not any(is_him(p, r) for p in want)]


def called(row: str, deed: dict[str, Any]) -> str:
    """저장된 판의 사람 줄 → 카드에서 부르던 이름. 카드에 없는 분은 줄 그대로다."""
    return next((p["name"] for p in (*deed["people"], *deed["cc"]) if is_him(p, row)), row)


def outside_words(people: list[dict[str, str]]) -> str:
    """사외 분들 — 이름과 주소(직접 넣으실 값이다)."""
    return " · ".join(f"{p['name']}({p['address']})" for p in people) + " 님은"


def clipped(body: pathlib.Path) -> str:
    """끝난 카드에 옮겨 보일 글 — 한 줄로 이어 앞만."""
    letter = " ".join(body.read_text(encoding="utf-8").split())
    return letter if len(letter) <= LETTER_MOST else letter[:LETTER_MOST].rstrip() + "…"


UNCHECKED = "이 메일 뒤로 새 메일이 왔거나 이미 답하셨는지는 확인하지 못했습니다 — 보내시기 전에 봐 주세요"
# 답장을 두지 않은 까닭 — 이어서 맡을 모델에게 하는 말이다
ANSWERED_TOLD = ("답장을 두지 않았다 — 이 메일에 이미 답을 보내셨다({day}, 메일 {unid}). "
                 "그 답과 그 뒤에 오간 메일을 읽고, 더 답할 것이 없으면 새로 쓰지 않고 됨으로 맺으며 이미 답하셔서 안 썼다고 한 줄로 알려 드린다. 더 답할 것이 있으면 새로 써 임시보관함에 두고 무엇이 달라져 새로 썼는지 `said` 에 한 줄로 적는다")
NEWER_TOLD = ("답장을 두지 않았다 — 이 메일 뒤로 같은 제목의 새 메일이 왔다({day}, {who}, 메일 {unid}). "
              "새로 온 것을 읽고 「메일의 글」을 거기 맞게 고쳐 써 임시보관함에 두거나, 답할 까닭이 없어졌으면 두지 않고 됨으로 맺으며 까닭을 알려 드린다. 어느 쪽이든 무엇이 달라졌는지 `said` 에 한 줄로 적는다")
DRAFTED = "임시보관함에 같은 제목의 글이 이미 있었습니다 — 하나만 보내시면 됩니다"


def moved_on(unid: str, places: dict[str, pathlib.Path], answered: bool) -> tuple[dict[str, Any], str, list[str]]:
    """답하거나 전달할 메일의 (메일 손의 답, 그 뒤로 오간 것 — 같은 제목의 더 늦은 메일 · 내가 이미 보낸 답 · 없으면 빈 글, 카드에 달 말들). 전달이면(`answered` 가 거짓) 내가 답한
    것은 안 센다 — 답하고 나서 넘기는 일은 흔하다. 볼 수 없었으면 오간 것은 빈 글이고 그렇다고 카드에
    단다. 답할 메일 자신이 찾은 줄에 안 서면 못 본 것이다(제목 찾기가 그 메일도 못 찾는데 「없다」고 읽지 않는다)."""
    code, letter = looked(places.get("mail"), ["read", unid, "--json"])
    title, at = bare(letter.get("subject", "")), letter.get("date", "")[:16]
    if code != C.HAND_EXIT_OK or not title or not at:
        return letter, "", [UNCHECKED]
    code, got = looked(places.get("mail"), ["search", title, "--field", "subject", "--since", at, "--in", "all", "--json"])
    rows = rows_of(got)
    if code != C.HAND_EXIT_OK or unid not in {r.unid for r in rows}:
        return letter, "", [UNCHECKED]
    same = [r for r in rows if r.unid != unid and bare(r.title) == title]
    later = [r for r in same if not r.draft]
    mine = next((r for r in later if r.sent and answered), None)
    later = [r for r in later if not r.sent]
    if mine:
        return letter, ANSWERED_TOLD.format(day=mine.day, unid=mine.unid), []
    if later:
        return letter, NEWER_TOLD.format(day=later[0].day, who=later[0].who, unid=later[0].unid), []
    return letter, "", [DRAFTED] if any(r.draft for r in same) else []


DOERS: dict[str, Callable[..., dict[str, Any]]] = {DEED_ROOM: book_room, DEED_TEAMS: send_teams, DEED_REPLY: save_reply, DEED_REPLY_ALL: save_reply,
                                                        DEED_FORWARD: save_forward, DEED_MAIL: save_mail}
