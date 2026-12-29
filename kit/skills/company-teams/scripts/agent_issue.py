"""GitHub 저장소 하나의 이슈를 켠 사람의 계정으로 읽고 올린다 — ``gh`` 만 부른다. 무엇을 올릴지 · 올려도 되는지는 부르는 쪽이 가른다.

부르는 꼴::

    reachable(repo)                 # 이 계정이 그 저장소에 이슈를 올릴 수 있나 — 안 되면 까닭을 든 ``NoIssue``
    rows = open_ones(repo)          # 열린 이슈 — [(번호, 제목)]
    n = opened(repo, title, body)   # 새 이슈의 번호
    added(repo, n, body)            # 있는 이슈에 덧붙인다
    said = closed(repo, n)          # 닫혔으면 맺은 글(없으면 빈 글), 열려 있으면 None

``repo`` 는 「주인/저장소」 꼴이다. 못 하면 ``NoIssue`` 이고, 올렸는지 모르게 끊겼으면 ``NotSure`` 다.
"""

from __future__ import annotations

import json
import shutil
import subprocess

ASK_S = 60      # GitHub 의 답을 기다리는 끝
SHOWN = 100                 # 같은 문제가 이미 있나 볼 때 읽는 열린 이슈의 끝
WHY_CHARS = 200
NO_GH = "이 PC 에 GitHub 명령줄(gh)이 없습니다"
CUT = "GitHub 가 제때 답하지 않았습니다"


class NoIssue(Exception):
    """GitHub 가 받지 않았다 — 까닭을 든다."""


class NotSure(NoIssue):
    """올리다 끊겨 올라갔는지 모른다 — 다시 올리면 둘이 설 수 있다."""


def _gh(*args: str, given: str = "") -> str:
    gh = shutil.which("gh")
    if not gh:
        raise NoIssue(NO_GH)
    try:
        got = subprocess.run([gh, *args], input=given, capture_output=True, encoding="utf-8", errors="replace", timeout=ASK_S, creationflags=subprocess.CREATE_NO_WINDOW)
    except subprocess.TimeoutExpired:
        raise NotSure(CUT) from None
    except OSError as e:
        raise NoIssue(f"{NO_GH}({type(e).__name__})") from None
    if got.returncode:
        raise NoIssue(" ".join(got.stderr.split())[:WHY_CHARS] or f"gh 종료 값 {got.returncode}")
    return got.stdout


def reachable(repo: str) -> None:
    if not json.loads(_gh("api", f"repos/{repo}")).get("has_issues"):
        raise NoIssue(f"{repo} 는 이슈를 꺼 둔 저장소입니다")


def open_ones(repo: str) -> list[tuple[int, str]]:
    return [(row["number"], row["title"]) for row in json.loads(_gh("issue", "list", "-R", repo, "--state", "open", "--limit", str(SHOWN), "--json", "number,title"))]


def opened(repo: str, title: str, body: str) -> int:
    url = _gh("issue", "create", "-R", repo, "--title", title, "--body-file", "-", given=body).strip()
    return int(url.rsplit("/", 1)[-1])


def added(repo: str, number: int, body: str) -> None:
    _gh("issue", "comment", str(number), "-R", repo, "--body-file", "-", given=body)


def closed(repo: str, number: int) -> str | None:
    row = json.loads(_gh("issue", "view", str(number), "-R", repo, "--json", "state,comments"))
    if row["state"] != "CLOSED":
        return None
    return row["comments"][-1]["body"] if row["comments"] else ""
