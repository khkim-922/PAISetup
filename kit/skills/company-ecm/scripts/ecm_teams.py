"""문서함 문서를 Teams 의 팀 폴더로 보내 공동 편집하게 한다 — 화면의 「팀즈로 공유하기」 → 「팀즈에 문서 등록」 → 팀즈편집 주소를 한 판으로
잇고, 미리 보기의 확인 열쇠로만 보내고, 등록을 취소(Teams 쪽 파일이 지워진다)하는 것이 여기서 정해진다. 바깥: 문서함 서버(``Ecm`` 의
Teams 걸음)와, 등록 메뉴를 켜려고 사람의 Edge 에 문서함 화면 하나를 여는 형제 스킬 ep-login 의 손.

부르는 꼴 — ``ecm.py`` 의 손가락 ``teams-places`` · ``preview-teams`` · ``teams-register`` · ``teams-link`` · ``teams-cancel`` 의 몸(``cmd_…``)도 여기 있다."""

from __future__ import annotations

import time
from dataclasses import dataclass

from ecm_base import (ACCESS_OF_WORD, ACCESS_ROLES, ArgsError, COEDIT_TYPES, EXIT_OK, EcmError, FOLDER_SEP, Person, Stale, TEAMS_MENU,
    TEAMS_MENU_POLL, TEAMS_MENU_WAIT, ep_session, token)
from ecm_server import Ecm
from ecm_versions import refuse_older_edit
from ecm_save import SAVE_KEY_STALE
from ecm_people import _pick_person

ROOT_PATH_END = "/root:"   # 팀 드라이브의 맨 위 — 채널 폴더의 parentReference.path 가 이것으로 끝난다


@dataclass(frozen=True)
class Place:
    """등록할 팀 폴더 하나 — 등록 요청이 싣는 값과 사람이 읽는 이름(「팀 > 채널 폴더 > …」)."""
    team_id: str
    channel_id: str
    drive_id: str
    folder_id: str
    path: str          # 그 폴더의 부모 경로(parentReference.path) — 등록 요청의 FOLDER_PATH
    label: str

    def fields(self, coedit: str) -> dict:
        """등록 요청의 칸 — ``TEAMS_REGISTER_FIELDS``."""
        return {"TEAM_ID": self.team_id, "FOLDER_ID": self.folder_id, "DRIVE_ID": self.drive_id, "FOLDER_PATH": self.path,
                "CHANNEL_ID": self.channel_id, "COEDIT_TYPE": coedit}


@dataclass(frozen=True)
class TeamsPlan:
    """보낼 한 판 — 문서 · 받는 분(과 그분의 지금 역할) · 줄 역할 · 등록 형태 · 자리. ``token`` 이 확인 열쇠다."""
    object_id: str
    title: str
    version: str
    people: tuple[tuple[Person, str], ...]   # (사람, 지금 역할 — 없으면 빈 글자)
    role: str
    coedit: str
    place: Place

    @property
    def token(self) -> str:
        """확인 열쇠 — 문서 · 판 · 받는 분과 그 지금 역할 · 줄 역할 · 형태 · 자리의 지문."""
        return token("teams", self.object_id, self.version, [(p.id, now) for p, now in self.people], self.role, self.coedit,
                     self.place)


@dataclass(frozen=True)
class TeamsDone:
    """보낸 뒤 다시 읽은 것 — 공유의 답 글 · 등록 답의 이름 · 같은 이름이라 바뀌었나 · 공동 편집 주소."""
    shared: str
    name: str
    renamed: bool
    url: str


# ── 자리 — 팀 · 채널 · 폴더 이름을 등록 요청의 열쇠로 ─────────────────────────────

def teams(ecm) -> list[dict]:
    """등록할 수 있는 팀 — 서버 줄(id · displayName)."""
    return [t for t in ecm.teams_store("Team") if t.get("id") and t.get("displayName")]


def channels(ecm, team_id: str) -> list[dict]:
    """그 팀의 채널 — 서버 줄(id · displayName)."""
    return [c for c in ecm.teams_store("Channel", TEAM_ID=team_id) if c.get("id") and c.get("displayName")]


def _folder(row: dict, label: str, team_id: str, channel_id: str) -> Place:
    parent = row.get("parentReference") or {}
    return Place(team_id, channel_id, str(parent.get("driveId", "")), str(row.get("id", "")), str(parent.get("path", "")), label)


def _one(rows: list[dict], name: str, what: str, key: str = "displayName") -> dict:
    """이름이 꼭 맞는 줄 하나 — 없거나 여럿이면 고를 수 있는 이름을 대며 ``ArgsError``."""
    exact = [r for r in rows if str(r.get(key, "")).strip() == name.strip()]
    if len(exact) == 1:
        return exact[0]
    names = " · ".join(str(r.get(key, "")) for r in rows) or "(없음)"
    raise ArgsError(f"{what} 「{name}」 이 {'없다' if not exact else f'{len(exact)} 개다'} — 고를 수 있는 것: {names}")


def find_place(ecm, team: str, channel: str = "", folder_path: str = "") -> Place:
    """팀 이름 · 채널 이름(안 주면 채널이 하나일 때만) · 채널 폴더 아래 경로(「AI 관련 > 자료」 · 안 주면 채널 폴더)를 등록 자리 하나로."""
    t = _one(teams(ecm), team, "팀")
    chs = channels(ecm, t["id"])
    if not channel and len(chs) != 1:
        raise ArgsError(f"팀 「{team}」 의 채널이 {len(chs)} 개라 고르지 않는다 — --channel 로 준다: "
                        + " · ".join(c["displayName"] for c in chs))
    c = _one(chs, channel, "채널") if channel else chs[0]
    # 채널 층의 답은 채널 폴더와 그 아래 첫 층을 함께 준다 — 맨 위(부모가 드라이브 뿌리)가 채널 폴더다
    rows = ecm.teams_store("Folder", TEAM_ID=t["id"], CHANNEL_ID=c["id"])
    tops = [r for r in rows if str((r.get("parentReference") or {}).get("path", "")).endswith(ROOT_PATH_END)]
    here = _one(tops, c["displayName"], "채널 폴더", key="name") if len(tops) != 1 else tops[0]
    label = [t["displayName"], str(here.get("name", ""))]
    for part in [p.strip() for p in folder_path.split(FOLDER_SEP) if p.strip()]:
        subs = ecm.teams_store("SubFolder", TEAM_ID=t["id"], CHANNEL_ID=c["id"], FOLDER_ID=str(here["id"]))
        here = _one([s for s in subs if s.get("folder") is not None], part, f"「{f' {FOLDER_SEP} '.join(label)}」 아래 폴더",
                    key="name")
        label.append(part)
    place = _folder(here, f" {FOLDER_SEP} ".join(label), t["id"], c["id"])
    if not (place.drive_id and place.folder_id and place.path):
        raise EcmError(f"팀 폴더 「{place.label}」 의 드라이브 · 폴더 열쇠를 서버 답에서 못 읽었다 — 화면이 바뀌었을 수 있다")
    return place


# ── 미리 보기 · 보내기 ────────────────────────────────────────────────

def plan_teams(ecm, object_id: str, people: list[Person], role: str, coedit: str, place: Place) -> TeamsPlan:
    """보낼 한 판을 짓는다 — 지금 잠금 · 판 · 받는 분의 지금 역할을 읽고, 등록할 수 없는 문서(잠겼다)면 멈춘다. 아무것도 안 바꾼다."""
    people = list({p.id: p for p in people}.values())   # 다른 말로 짚은 같은 분은 한 번만 싣는다
    me = ecm.personal_key()
    if any(p.id == me for p in people):
        raise ArgsError("받는 분에 본인이 들었다 — 화면도 본인은 안 받는다. 본인을 빼고 다시 준다")
    if not people:
        raise ArgsError("받는 분(--to)을 한 분은 준다 — 화면은 받는 사람 없이 공유하지 않는다")
    if role not in ACCESS_ROLES or coedit not in COEDIT_TYPES:
        raise ArgsError(f"역할은 {list(ACCESS_ROLES)} · 형태는 {list(COEDIT_TYPES)} 가운데 하나다")
    why = ecm.property_page(object_id).unmeasured()
    if why:
        raise EcmError(f"이 문서는 팀즈로 공유하지 않는다 — {why}", stepped=True)   # 권한 패스와 같은 문 — 공유도 권한을 준다
    state = ecm.doc_state(object_id)
    if state.locked:
        raise EcmError(f"{state.title or object_id} 는 편집 중으로 잠겨 있다({state.lock_owner or '누군가'}) — 팀즈 등록은 잠금 없는 문서만 "
                       "된다. 내가 잠갔으면 cancel-edit 이나 teams-cancel 로 먼저 푼다", stepped=True)
    now = {g.id: g.role for g in ecm.roles(object_id)}
    return TeamsPlan(object_id, state.title, state.version, tuple((p, now.get(p.id, "")) for p in people), role, coedit, place)


def print_plan(plan: TeamsPlan) -> None:
    """미리 보기의 말 — 문서 · 받는 분 · 자리 · 보낸 뒤에 생기는 일 · 확인 열쇠와 다음 걸음."""
    print(f"팀즈 공동 편집 미리 보기 — {plan.title} (id {plan.object_id}) · 판 {plan.version}")
    print(f"1) 팀즈로 공유하기 — {ACCESS_ROLES[plan.role]} 를 주고 Teams 로 알린다:")
    for person, now in plan.people:
        had = f"지금 {ACCESS_ROLES.get(now, now)}" if now else "지금 권한 없음"
        print(f"  {person.label()} — {had}")
    print(f"2) 팀즈에 문서 등록 — {COEDIT_TYPES[plan.coedit]} · 자리 「{plan.place.label}」")
    print("보낸 뒤: 문서가 ECM 에서 「내가 편집 중」으로 잠기고(판은 그대로) 그 팀 폴더에 같은 이름 파일이 생긴다. 받는 분은 팀 폴더의 그 "
          "파일을 연다. 등록 메뉴를 켜느라 사람의 Edge 에 문서함 화면이 하나 열린다")
    print("끝낼 때: 중간 버전 저장 · 편집완료는 ECM 화면의 우클릭 메뉴에서 한다(편집완료하면 팀 폴더 파일은 읽기전용이 된다). 그만두면 "
          f"teams-cancel {plan.object_id} --discard-teams-file — Teams 쪽 파일이 지워진다")
    print(f"확인 열쇠 {plan.token}")
    print("다음: 사람이 이대로 하자고 하면 같은 인자에 teams-register · --confirm <열쇠>")


def wait_menu(ecm, object_id: str, *, wait: float = TEAMS_MENU_WAIT, poll: float = TEAMS_MENU_POLL, opener=None) -> None:
    """「팀즈에 문서 등록」 메뉴가 켜지기를 본다 — 꺼져 있으면 쓰던 로그인의 Edge 에 문서함 화면을 한 번 열고(화면이 세션에 그 메뉴를 세운다)
    켜질 때까지 다시 묻는다. 시한 안에 안 켜지면 ``EcmError`` — 공유는 이미 보냈다는 말을 함께 든다."""
    def enabled() -> bool:
        return any(mid == TEAMS_MENU and on for mid, _, on, _ in ecm.menu_ids(object_id))
    if enabled():
        return
    try:
        (opener or ep_session.open_for_person)(ep_session.SCREEN_ECM)
    except ep_session.NotOpened as exc:
        raise EcmError(f"등록 메뉴를 켜려고 문서함 화면을 열지 못했다({exc}) — 사람에게 평소 Edge 에서 ECM 화면을 한 번 열어 달라고 한 뒤 "
                       "미리 보기부터 다시 한다(세션이 끊겼으면 스킬 ep-login).", stepped=True) from exc
    end = time.monotonic() + wait
    while time.monotonic() < end:
        time.sleep(poll)
        if enabled():
            return
    raise EcmError(f"「팀즈에 문서 등록」 메뉴가 {wait:.0f} 초 안에 안 켜졌다 — 사람에게 ECM 화면을 새로 고쳐 그 메뉴가 보이나 물은 뒤 "
                   "미리 보기부터 다시 한다.", stepped=True)


def apply_teams(ecm, plan: TeamsPlan, key: str, *, opener=None, wait: float = TEAMS_MENU_WAIT) -> TeamsDone:
    """미리 본 한 판을 보낸다 — 열쇠가 맞고 그 사이 문서 · 받는 분의 역할이 그대로일 때만. 공유 → 메뉴 켜기 → 등록 → 주소 읽기."""
    if key != plan.token:
        raise Stale(SAVE_KEY_STALE)
    again = plan_teams(ecm, plan.object_id, [p for p, _ in plan.people], plan.role, plan.coedit, plan.place)
    if again.token != key:
        raise Stale("미리 본 뒤 문서의 판 · 잠금 · 받는 분의 권한이 바뀌었다 — 아무것도 안 보냈다. 미리 보기를 다시 돌린다")
    shared = ecm.teams_share(plan.object_id, [p.id for p, _ in plan.people], plan.role)
    added = [p for p, now in plan.people if not now]
    undo = (f" 이번에 권한이 새로 든 분({' · '.join(p.label() for p in added)})을 거두려면 preview-access {plan.object_id} "
            + " ".join(f"--revoke {p.name}/{p.email}" for p in added) + " 로 미리 본다") if added else ""
    try:
        wait_menu(ecm, plan.object_id, opener=opener, wait=wait)
        got = ecm.teams_register(plan.object_id, plan.place.fields(plan.coedit))
    except EcmError as exc:
        raise EcmError(f"공유는 보냈는데 등록에 못 갔다 — {exc} 문서가 안 잠겼는지 can {plan.object_id} 로 본다.{undo}", stepped=True) from exc
    url = teams_url(ecm, plan.object_id, sent="등록은 됐다")
    return TeamsDone(shared, str(got.get("MS_RTN_NAME", "")), bool(got.get("MS_SAME_NAME")), url)


def teams_url(ecm, object_id: str, *, sent: str = "") -> str:
    """팀즈편집 주소 — 팀즈에 등록된 문서가 아니거나 Teams 쪽 파일이 없으면 ``EcmError``(``sent`` 가 있으면 보낸 것을 앞에 댄다)."""
    head = f"{sent} — " if sent else ""
    if not sent and not coediting(ecm, object_id):
        raise EcmError(f"{object_id} 는 팀즈에 등록된 문서가 아니다 — 등록은 preview-teams 에서 시작한다", stepped=True)
    try:
        info = ecm.teams_info(object_id)
    except EcmError as exc:
        raise EcmError(f"{head}팀즈편집 주소를 못 읽었다({exc}) — ECM 화면의 우클릭 「팀즈편집」으로 연다", stepped=True) from exc
    url = str(info.get("ECM_TEAMS_WEBURL") or "")
    if not url or info.get("MB_EXIST_FILE") not in (True, "true"):
        raise EcmError(f"{head}팀 폴더의 파일이 지워졌거나 옮겨져 팀즈편집을 못 연다 — teams-cancel 로 등록을 푼다(소유자만)", stepped=True)
    return url


def coediting(ecm, object_id: str) -> bool:
    """팀즈에 등록된(동시편집 중인) 문서인가 — 우클릭 메뉴 줄의 동시편집 표지."""
    return any(coedit for *_, coedit in ecm.menu_ids(object_id))


def cancel_teams(ecm, object_id: str) -> None:
    """등록 취소 — 팀즈 등록(동시편집)으로 잠긴 문서에서만 보내고, 다시 읽어 잠금이 풀렸나 본다. 판은 그대로 · Teams 쪽 파일은 지워진다."""
    if not coediting(ecm, object_id):
        raise EcmError(f"{object_id} 는 팀즈에 등록된 문서가 아니다 — 보통 편집의 잠금이면 cancel-edit 으로 푼다", stepped=True)
    if not ecm.checked_out_by_me(object_id):
        raise EcmError(f"{object_id} 는 다른 사람이 팀즈에 등록했다 — 취소하면 그분이 Teams 에서 고친 것이 지워진다. 그분께 편집완료 · 취소를 "
                       "청한다", stepped=True)
    ecm.teams_cancel(object_id)
    if ecm.doc_state(object_id).locked:
        raise EcmError("취소를 보냈는데 다시 읽은 문서가 아직 잠겨 있다 — 다시 보내지 말고 ECM 화면에서 본다", stepped=True)


def _teams_plan(args, ecm: Ecm) -> TeamsPlan:
    """명령줄 → 보낼 한 판 — 받는 분을 꼭 한 사람씩 고르고(동명이인이면 멈춘다) 자리를 이름으로 찾는다."""
    refuse_older_edit(ecm, args.object_id)   # 지난 판 열쇠로 등록하면 팀즈에서 고친 것이 그 뒤 판을 덮는다
    company = ecm.company()
    people = [_pick_person(ecm, who, company) for who in dict.fromkeys(args.to)]
    place = find_place(ecm, args.team, args.channel, args.teams_folder)
    return plan_teams(ecm, args.object_id, people, ACCESS_OF_WORD[args.teams_role], "READONLY" if args.readonly else "COEDIT",
                                place)


def cmd_teams_places(args, ecm: Ecm) -> int:
    """등록할 수 있는 팀 · 채널과 최근 저장한 팀 폴더를 말한다 — 읽기만."""
    for t in teams(ecm):
        print(f"팀 {t['displayName']} — 채널: " + " · ".join(c["displayName"] for c in channels(ecm, t["id"])))
    recent = [r.get("displaypath") or r.get("name") for r in ecm.teams_recent()]
    print("최근 저장: " + (" · ".join(str(r) for r in recent if r) or "(없음)"))
    print("다음: preview-teams <문서> --to <받는 분> --team <팀> [--channel <채널>] [--folder-path <채널 폴더 아래 경로>]")
    return EXIT_OK


def cmd_preview_teams(args, ecm: Ecm) -> int:
    """팀즈 공동 편집을 미리 보고 확인 열쇠를 말한다 — 서버를 안 바꾼다."""
    print_plan(_teams_plan(args, ecm))
    return EXIT_OK


def cmd_teams_register(args, ecm: Ecm) -> int:
    """미리 본 그대로 공유하고 팀 폴더에 등록한 뒤 공동 편집 주소를 말한다."""
    done = apply_teams(ecm, _teams_plan(args, ecm), args.confirm)
    print(f"공유했다 — 서버: {done.shared or '(답 글 없음)'}")
    print(f"팀즈에 등록했다 — 「{done.name}」 · 문서는 ECM 에서 내가 편집 중으로 잠겼다(판은 그대로)"
          + (" · 그 폴더에 같은 이름이 있어 서버가 이름을 바꿨다" if done.renamed else ""))
    print(f"공동 편집 주소: {done.url}")
    print("다음: 받는 분은 팀 폴더의 그 파일을 연다. 끝낼 때 중간 버전 저장 · 편집완료는 ECM 화면의 우클릭 메뉴에서 한다. 그만두면 "
          f"teams-cancel {args.object_id} --discard-teams-file")
    return EXIT_OK


def cmd_teams_link(args, ecm: Ecm) -> int:
    """팀즈에 등록된 문서의 공동 편집 주소를 말한다 — 읽기만."""
    print(teams_url(ecm, args.object_id))
    return EXIT_OK


def cmd_teams_cancel(args, ecm: Ecm) -> int:
    """팀즈 등록을 취소한다 — 잠금이 풀리고 Teams 쪽 파일은 지워진다."""
    cancel_teams(ecm, args.object_id)
    print("팀즈 등록을 취소했다 — 잠금이 풀렸다(다시 읽었다) · 판은 그대로 · Teams 쪽 파일은 서버가 지웠다(팀즈에서 고친 것은 ECM 에 안 올라갔다)")
    return EXIT_OK
