"""파견이 일할 자리(빈 폴더 · 저장소의 마지막 커밋 · 제 워크트리)를 세우고 거두며, 합치지 않은 고침이 있나 본다.

부르는 꼴::

    place = ready(sheet)          # ``Place(cwd, reads)`` — 차례마다 부른다. 못 세우면 까닭을 든 ``NoPlace``
    caught_up(sheet)              # 마치고 남은 대화가 다음 일을 시작할 때 — 앞의 고침이 다 합쳐졌으면 제 워크트리를 저장소의 마지막 커밋으로 옮긴다
    stands(sheet, place)          # 대화에 알릴 자리 — 파견서가 저장소로 적은 칸을 실제로 선 폴더로 바꾼 ``{칸: 글}``
    handed(sheet, place, path)    # 방에 붙여도 되는 파일인가
    why = unmerged(sheet)         # 그 저장소에 아직 안 합친 것 — 없으면 ""
    why = unmerged_or_why(sheet)  # 위의 것이나, 저장소를 못 본 까닭 — 이것은 ``NoPlace`` 를 안 낸다
    kept = unmerged_at(sheet)     # 안 합친 고침의 자리와 브랜치까지 든 말 — 없으면 ""
    may_leave(sheet, now)         # 일할 저장소를 바꿔도 되나 — 앞의 워크트리에 안 합친 고침이 있으면 ``NoPlace``
    kept = tree_cleared(sheet)    # 그 저장소의 워크트리와 브랜치를 걷는다. 안 합친 고침이 있으면 두고 그 자리를 낸다
    kept = recalled(sheet, by, why)      # 파견을 거둔다 — 자리(워크트리와 방에서 받은 파일)를 걷고 거뒀다고 적는다. 안 합친 고침이 있으면 두고 그 자리를 낸다

읽을 저장소는 켠 사람이 쓰는 폴더를 그대로 열지 않는다 — 치다 만 고침이 답에 섞인다. 저장소마다 마지막 커밋을 꺼내 둔 폴더 하나를 파견들이 함께 읽고, 차례를 시작할 때 새로 맞춘다.
"""

from __future__ import annotations

import contextlib
import hashlib
import os
import pathlib
import shutil
import subprocess
import threading
from dataclasses import replace
from typing import NamedTuple

import dispatch_book as B
import teams_graph as G
from asks import work_value  # 일일 보고의 자리는 agent_beside 가 sys.path 에 넣었다
from dispatch_sheet import BACK, DESK, EMPTY, REPO, SEP, Sheet
from proc_base import quiet

SHARED, NOWHERE, GOT, TREES, BRANCH = "_repos", "empty", "files", "trees", "teams/{id}"      # 함께 읽는 저장소들 · 빈 폴더 · 방에서 받은 그림과 파일 · 제 워크트리와 그 브랜치
LIST = "shared.md"                           # 그 방에 공유된 것의 목록 — ``GOT`` 안에 선다. 짓는 것은 ``dispatch_shared`` 다
GIT_S = 300
_ONE = threading.Lock()                      # 두 파견이 한 저장소를 함께 맞추지 않는다
NOT_REPO = "「{repo}」는 git 저장소가 아니다({why})"
GONE = "「{folder}」 폴더가 없다"
STAYS = "앞의 저장소에서 안 합친 고침이 있어 일하는 자리를 안 바꿨다 — {kept}. 다음: 합치거나 버릴지 여쭙고, 끝난 뒤에 다시 바꾼다"


class NoPlace(Exception):
    """일할 자리를 못 세웠다 — 까닭을 든다."""


class Place(NamedTuple):
    cwd: pathlib.Path
    reads: tuple[str, ...]


def _git(at: str | pathlib.Path, *args: str) -> str:
    try:
        done = subprocess.run(["git", "-C", str(at), "-c", "core.longpaths=true", *args], capture_output=True, timeout=GIT_S, **quiet())
    except (OSError, subprocess.TimeoutExpired) as e:
        raise NoPlace(NOT_REPO.format(repo=at, why=type(e).__name__)) from None
    if done.returncode:
        raise NoPlace(NOT_REPO.format(repo=at, why=" ".join(done.stderr.decode("utf-8", "replace").split())[:200]))
    return done.stdout.decode("utf-8", "replace").strip()


def _home(sheet: Sheet) -> pathlib.Path:
    """자리를 두는 폴더 — 방의 대화가 맡긴 일은 그 대화의 자리에서 한다: 받은 파일을 읽고, 지은 것을 그 대화가 방에 붙인다."""
    return B.folder(sheet.boss or sheet.id)


def ready(sheet: Sheet) -> Place:
    reads = tuple(_latest(x.removeprefix(REPO).strip()) if x.startswith(f"{REPO} ") else x for x in sheet.reads or ())
    if missing := next((x for x in (*reads, *sheet.writes) if not pathlib.Path(x).is_dir()), ""):
        raise NoPlace(GONE.format(folder=missing))
    got = _home(sheet) / GOT
    got.mkdir(parents=True, exist_ok=True)
    return Place(_cwd(sheet), (*reads, got.as_posix()))


def _owners() -> pathlib.Path:
    """켠 사람이 자리에서 쓰는 작업 폴더 — 안 정했으면 홈."""
    at = pathlib.Path(work_value().strip().strip('"') or ".")
    return at if at.is_absolute() and at.is_dir() else pathlib.Path.home()


def _cwd(sheet: Sheet) -> pathlib.Path:
    if sheet.place == DESK:
        return _owners()
    if sheet.tree:
        return _own_tree(sheet)
    at = _home(sheet) / NOWHERE if sheet.place == EMPTY else pathlib.Path(sheet.place)
    if sheet.place == EMPTY:
        at.mkdir(parents=True, exist_ok=True)
    if not at.is_dir():
        raise NoPlace(GONE.format(folder=at))
    return at


def _named(repo: str) -> str:
    """저장소마다 다른 폴더 이름 — 저장소를 바꾸면 자리도 바뀌어, 앞 저장소의 나무를 새 저장소로 잘못 쓰지 않는다."""
    return f"{pathlib.Path(repo).name}-{hashlib.sha256(repo.lower().encode()).hexdigest()[:8]}"


def _tree_at(sheet: Sheet) -> pathlib.Path:
    return _home(sheet) / TREES / _named(sheet.tree)


def _latest(repo: str) -> str:
    head = _git(repo, "rev-parse", "HEAD")
    at = G.home() / B.HOME / SHARED / _named(repo)
    with _ONE:
        if not (at / ".git").exists():
            _git(repo, "worktree", "prune")
            _git(repo, "worktree", "add", "--detach", str(at), head)
        elif _git(at, "rev-parse", "HEAD") != head:
            _git(at, "checkout", "--detach", "--force", head)
    return at.as_posix()


def _own_tree(sheet: Sheet) -> pathlib.Path:
    at = _tree_at(sheet)
    if not (at / ".git").exists():
        with _ONE:
            _git(sheet.tree, "worktree", "prune")
            _git(sheet.tree, "worktree", "add", "-B", BRANCH.format(id=sheet.boss or sheet.id), str(at), "HEAD")
    return at


def caught_up(sheet: Sheet) -> None:
    if sheet.boss:                               # 그 폴더의 주인이 따로 있다
        return
    at = _tree_at(sheet)
    if sheet.tree and (at / ".git").exists():
        with contextlib.suppress(NoPlace):            # 못 옮기면 있던 자리에서 한다 — 앞으로 감기만 해 커밋은 안 잃는다
            if not unmerged(sheet):
                _git(at, "-c", f"core.hooksPath={os.devnull}", "merge", "--ff-only", "--quiet", _git(sheet.tree, "rev-parse", "HEAD"))


def stands(sheet: Sheet, place: Place) -> dict[str, str]:
    """대화에는 원본 저장소의 경로를 안 보인다 — 보면 거기로 가서 켠 사람의 폴더를 읽고 고친다."""
    got = {}
    if sheet.tree:
        got["일하는 자리"] = f"{place.cwd.as_posix()} — 「{pathlib.Path(sheet.tree).name}」 저장소에서 떼어 온 네 워크트리"
    if sheet.reads:
        got["읽을 폴더"] = SEP.join(place.reads[:len(sheet.reads)])
    return got


def handed(sheet: Sheet, place: Place, path: str) -> bool:
    """이 파견이 방에 붙여도 되는 파일인가 — 읽을 수 없는 자리의 파일을 이름만 대어 내보내지 못한다."""
    at = pathlib.Path(path).resolve()
    return not sheet.fenced or any(at.is_relative_to(pathlib.Path(x).resolve()) for x in (place.cwd, *place.reads, *sheet.writes))


def unmerged(sheet: Sheet) -> str:
    at = _tree_at(sheet)
    if not sheet.tree or not (at / ".git").exists():
        return ""
    dirty = len(_git(at, "status", "--porcelain").splitlines())
    ahead = int(_git(at, "rev-list", "--count", f"{_git(sheet.tree, 'rev-parse', 'HEAD')}..HEAD"))
    return " · ".join(filter(None, (f"커밋 {ahead} 개" if ahead else "", f"커밋 안 한 파일 {dirty} 개" if dirty else "")))


def unmerged_or_why(sheet: Sheet) -> str:
    """``unmerged`` 의 것 — 저장소를 옮기거나 지우셔서 못 봤으면 그 까닭이다."""
    try:
        return unmerged(sheet)
    except NoPlace as e:
        return str(e)


def unmerged_at(sheet: Sheet) -> str:
    return _held(sheet, left) if (left := unmerged_or_why(sheet)) else ""


def _held(sheet: Sheet, left: str) -> str:
    return f"{_tree_at(sheet).as_posix()} (브랜치 {BRANCH.format(id=sheet.id)} · {left})"


def tree_cleared(sheet: Sheet) -> str:
    at = _tree_at(sheet)
    if sheet.boss or not sheet.tree or not (at / ".git").exists():      # 맡은 대화가 쓰는 것은 맡긴 파견의 폴더다
        return ""
    try:
        if not (left := unmerged(sheet)):
            _git(sheet.tree, "worktree", "remove", str(at))
            _git(sheet.tree, "branch", "-D", BRANCH.format(id=sheet.id))
            return ""
    except NoPlace as e:                     # 못 본 것을 지우지 않는다
        left = str(e)
    return _held(sheet, left)


def may_leave(sheet: Sheet, now: Sheet) -> None:
    if sheet.tree and now.tree != sheet.tree and (left := unmerged(sheet)):
        raise NoPlace(STAYS.format(kept=f"{_tree_at(sheet).as_posix()} ({left})"))


def recalled(sheet: Sheet, by: str, why: str = "") -> str:
    with B.writing():
        kept = _cleared(sheet)
        B.write(replace(B.one(sheet.id), state=BACK), by, " — ".join(filter(None, ("거뒀다", why, f"안 합친 고침이 남았다: {kept}" if kept else ""))))
    return kept


def _cleared(sheet: Sheet) -> str:
    for got in (B.folder(sheet.id) / GOT).glob("[0-9]*"):            # 방에서 받은 그림과 파일은 글의 번호로 선 폴더에 있다 — 곁에 그 대화가 지은 것은 안 지운다
        shutil.rmtree(got, ignore_errors=True)
    (B.folder(sheet.id) / GOT / LIST).unlink(missing_ok=True)
    return tree_cleared(sheet)
