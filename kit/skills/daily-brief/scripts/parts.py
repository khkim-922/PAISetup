"""긴 보고 글을 「1/3 · 2/3 · 3/3」 조각으로 나눠 받아 한 편으로 맞춘다 — 마지막 조각에야 창이 서고, 차례가 어긋나거나 조각이 비면 까닭을 말하고 멈추며, 다 모인 뒤에는 한 조각만 바꿔 다시 지을 수 있다. 사람 없는 실행은 긴 명령 하나를 통째로
거절한다. 조각은 사용자 폴더의 파일 하나(`DRAFT`)에 모인다. 첫 조각(`1/n`)은 앞에 모인 것을 버리고, 다 모인 글은 남아 고칠 조각 하나만 다시 받는다(`again`)."""

from __future__ import annotations

import json
import pathlib
import re

import cli
import store as S

DRAFT = "daily-brief-draft.json"
PART = re.compile(r"^(?P<k>[1-9]\d?)/(?P<n>[2-9]|[1-9]\d)$")
BAD_PART = "창을 못 짓는다 — --part 는 「몇째/모두 몇」이다(2/3)"
OUT_OF_TURN = "창을 못 짓는다 — {n}조각 가운데 {k}째를 받았는데 앞의 {left}째가 없다. 다음: 1/{n} 부터 차례로 다시 준다"
EMPTY = "창을 못 짓는다 — {k}째 조각의 글이 비었다. 다음: 그 조각을 다시 준다"
NOTHING = "창을 못 짓는다 — 다 모인 글이 없어 {k}째만 바꿀 수 없다. 다음: --part 로 처음부터 준다"
WAITS = "{n}조각 가운데 {k}째를 받았다({size}자) — 창은 아직 안 섰다. 다음: --part {next}/{n} 로 이어 준다"


def taken(folder: pathlib.Path, text: str, part: str, again: int) -> tuple[str, str]:
    """받은 조각을 둔다 → (다 맞춘 글, 더 받을 것이 있으면 그 말). 차례가 어긋났거나 빠진 것이 있으면 `cli.Stop`."""
    if again:
        got = read(folder)
        if not got or len(got["texts"]) != got["n"] or again > got["n"]:
            raise cli.Stop(NOTHING.format(k=again))
        got["texts"][again - 1] = checked(text, again)
        write(folder, got)
        return whole(got["texts"]), ""
    m = PART.match(part)
    k, n = (int(m["k"]), int(m["n"])) if m else (0, 0)
    if not 0 < k <= n:
        raise cli.Stop(BAD_PART)
    got = {"n": n, "texts": []} if k == 1 else read(folder)
    if not got or got["n"] != n or len(got["texts"]) < k - 1 or len(got["texts"]) == n:
        have = len(got["texts"]) if got and got["n"] == n and len(got["texts"]) < n else 0
        raise cli.Stop(OUT_OF_TURN.format(n=n, k=k, left=have + 1))
    got["texts"][k - 1:] = [checked(text, k)]
    write(folder, got)
    return whole(got["texts"]), "" if k == n else WAITS.format(n=n, k=k, size=len(text), next=k + 1)


def whole(texts: list[str]) -> str:
    """조각들을 이은 한 편 — 절의 머리로 시작하는 조각 앞에는 빈 줄을 둔다."""
    return "".join(("" if not i else "\n\n" if t.lstrip().startswith("#") else "\n") + t for i, t in enumerate(texts))


def checked(text: str, k: int) -> str:
    """조각의 글 — 비었으면 `cli.Stop`."""
    if not text.strip():
        raise cli.Stop(EMPTY.format(k=k))
    return text.rstrip("\n")


def read(folder: pathlib.Path) -> dict | None:
    """모인 조각 — 없거나 꼴이 아니면 None."""
    try:
        got = S.read_json(folder / DRAFT)
        return got if got and isinstance(got["n"], int) and isinstance(got["texts"], list) else None
    except (S.Unreadable, KeyError, TypeError):
        return None


def write(folder: pathlib.Path, got: dict) -> None:
    """모인 조각을 적는다."""
    S.replace(folder / DRAFT, json.dumps(got, ensure_ascii=False).encode("utf-8"))
