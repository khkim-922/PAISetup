"""코드 그래프가 지금 나무보다 낡았으면 바뀐 코드 파일의 수와 이름을 들어 update 하라는 한 줄을 내고, 맞으면 아무 말도 안 한다 — update 때마다 그때의 나무 상태를 적어 두고 견준다.

    python -X utf8 -I graph_age.py <graphify-out/graph.json>            낡았나를 댄다
    python -X utf8 -I graph_age.py --fits <graphify-out/graph.json>     말없이 종료 값으로만 댄다 — 0 맞다(안 지어도 된다) · 1 낡았거나 없거나 채우는 코드가 바뀌었거나 못 쟀다
    python -X utf8 -I graph_age.py --begin <graphify-out/graph.json>    update 가 graphify 를 띄우기 직전에 지금 나무의 상태를 잡아 둔다
    python -X utf8 -I graph_age.py --stamp <graphify-out/graph.json>    update 가 그래프를 맞춘 바로 뒤에 잡아 둔 상태를 맞춘 상태로 세운다

내는 것 — 그래프가 없다 · 낡았다 · 낡았는지 못 쟀다면 그 까닭과 「다음:」을 든 한 줄, 지금 나무와 맞으면 아무것도. ``--begin`` ·
``--stamp`` 는 못 적었을 때만 그 한 줄. 종료 0 · 인자가 틀렸으면 2.
맞춘 상태(``STAMP_NAME`` — graph.json 곁)는 HEAD 와, 커밋 안 한 채 고친 파일과 추적 안 한 새 파일마다의 고친 때 · 크기(지운 파일은 null)다. graphify 가
읽기 전에 잡으니 update 가 도는 사이에 고친 파일도 낡음으로 남는다. 낡음 — 맞춘 HEAD 와 지금 HEAD 사이에 바뀐 파일 · 지금 고쳐진 파일 ·
맞출 때 고쳐져 있던 파일 가운데, 지금 모습이 맞춘 때와 다른 코드 파일이 하나라도 있다 — 글 · 자료 · 그림(``NOT_CODE``)만 바뀐 커밋은 부름을
안 바꾸므로 낡음이 아니다. graphify 의 ``built_at_commit`` 은 「바뀐 것 없음」으로
그래프를 안 쓴 갱신에서 옛 커밋에 남아 맞춘 상태로 못 쓴다 — 적은 상태가 없거나 graph.json 이 그 뒤에 다시 쓰였으면(graphify 를 이 손
밖에서 돌렸다) 그것과 graph.json 의 고친 때로 어림한다.
"""
from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import zlib
from pathlib import Path

UPDATE = f'sh "{(Path(__file__).resolve().parent / "graph.sh").as_posix()}" update .'   # 그래프를 지금 나무에 맞추는 명령 — 저장소 뿌리에서 친다
STAMP_NAME = "code-impact-fit.json"   # 맞춘 상태 — graph.json 곁에 산다
PENDING_SUFFIX = ".pending"           # --begin 이 잡고 --stamp 가 세우기 전의 상태
TAIL = 4096        # graph.json 끝에서 읽는 바이트 — graphify 는 `built_at_commit` 을 맨 끝 열쇠로 쓴다
BUILT = re.compile(r'"built_at_commit":\s*"([0-9a-f]{7,40})"')
SHOWN = 3          # 낡음 줄에 이름을 대는 파일 수
FILLERS = ("graph_fill.py", "graph_shape.py", "script_calls.py", "ps_reader.ps1", "js_calls.py", "js_reader.py")   # 그래프를 채우는 코드
# 부름이 안 드는 파일의 끝 — 여기 없는 끝(모르는 언어 · 끝이 없는 스크립트)은 코드로 쳐 다시 짓는 쪽으로 진다
NOT_CODE = (".md", ".txt", ".json", ".jsonl", ".tsv", ".csv", ".toml", ".conf", ".ini", ".lock", ".png", ".jpg", ".jpeg", ".gif", ".svg",
            ".ico", ".webp", ".pdf", ".docx", ".pptx", ".xlsx", ".vtt", ".log")


def built_commit(graph_path: Path) -> str:
    """graph.json 을 지은 커밋 — 끝을 먼저 읽고 거기 없으면 통째로 읽는다. 열쇠가 없으면 빈 값. 못 읽으면 ``OSError`` · ``ValueError``."""
    with graph_path.open("rb") as f:
        f.seek(0, 2)
        f.seek(max(0, f.tell() - TAIL))
        hit = BUILT.search(f.read().decode("utf-8", "replace"))
    if hit:
        return hit.group(1)
    return str(json.loads(graph_path.read_text(encoding="utf-8")).get("built_at_commit") or "")


def git_out(root: Path, *args: str) -> str | None:
    """저장소 뿌리에서 부른 git 의 표준 출력 — 못 띄우거나 실패하면 None."""
    try:
        run = subprocess.run(["git", "-C", str(root), "-c", "core.quotePath=false", *args],
                             capture_output=True, text=True, encoding="utf-8", errors="replace")
    except OSError:
        return None
    return run.stdout if run.returncode == 0 else None


def look(root: Path, rel: str) -> list[int] | None:
    """파일 하나의 지금 모습 — [고친 때(ns), 크기], 없거나 못 보면 None."""
    try:
        st = (root / rel).stat()
    except OSError:
        return None
    return [st.st_mtime_ns, st.st_size]


def hands() -> int:
    """그래프를 채우는 코드(이 폴더)의 지문 — 채우는 규칙이 바뀌면 코드가 그대로인 저장소도 다시 짓게 한다."""
    here = Path(__file__).resolve().parent
    return zlib.crc32(b"".join(p.read_bytes() for p in sorted(here.iterdir()) if p.name in FILLERS))


def tree_state(root: Path) -> dict | None:
    """지금 나무의 상태 — HEAD 와, 커밋 안 한 채 고친 파일 · 추적 안 한 새 파일마다의 모습. git 이 답하지 않으면 None."""
    head, dirty = git_out(root, "rev-parse", "HEAD"), git_out(root, "diff", "--name-only", "HEAD")
    fresh = git_out(root, "ls-files", "--others", "--exclude-standard")
    if head is None or dirty is None or fresh is None:
        return None
    # `/` 로 끝나는 줄은 안에 든 다른 git 폴더다 — 이 저장소의 코드가 아니다
    paths = [p for p in (*dirty.splitlines(), *fresh.splitlines()) if p and not p.endswith("/")]
    return {"head": head.strip(), "dirty": {p: look(root, p) for p in paths}, "hands": hands()}


def begin(graph_path: Path) -> str:
    """지금 나무의 상태를 맞춤 전 자리에 적는다 — 적었으면 빈 값, 못 적었으면 그 까닭 한 줄."""
    state = tree_state(graph_path.resolve().parent.parent)
    if state is None:
        return "git 이 답하지 않아 맞출 나무의 상태를 못 잡았다 — 다음 explain · affected 가 graphify 의 지은 커밋으로 어림한다"
    pending = graph_path.with_name(STAMP_NAME + PENDING_SUFFIX)
    try:
        pending.parent.mkdir(parents=True, exist_ok=True)
        pending.write_text(json.dumps(state, ensure_ascii=False), encoding="utf-8")
    except OSError as exc:
        return f"맞출 나무의 상태를 못 적었다({exc}) — 다음 explain · affected 가 graphify 의 지은 커밋으로 어림한다"
    return ""


def stamp(graph_path: Path) -> str:
    """맞춤 전 자리의 상태를 맞춘 상태로 세운다 — 세웠으면 빈 값, 못 세웠으면 그 까닭 한 줄."""
    pending, mark = graph_path.with_name(STAMP_NAME + PENDING_SUFFIX), graph_path.with_name(STAMP_NAME)
    try:
        os.replace(pending, mark)
        os.utime(mark)       # 세운 때가 graph.json 보다 늦어야 적은 상태로 읽힌다 — 옮기기는 잡은 때를 그대로 둔다
    except OSError as exc:
        return f"맞춘 상태를 못 세웠다({exc}) — 다음 explain · affected 가 graphify 의 지은 커밋으로 어림한다"
    return ""


def fitted(graph_path: Path) -> tuple[dict, bool]:
    """맞춘 상태와, 적은 상태인가 — 적은 상태가 graph.json 보다 늦으면 그것, 아니면 graphify 의 지은 커밋으로 지은 어림(고친 파일 없음).
    못 읽으면 ``OSError`` · ``ValueError``."""
    mark = graph_path.with_name(STAMP_NAME)
    if mark.is_file() and mark.stat().st_mtime >= graph_path.stat().st_mtime:
        return json.loads(mark.read_text(encoding="utf-8")), True
    return {"head": built_commit(graph_path), "dirty": {}}, False


def moved(root: Path, fit: dict, now: dict, recorded: bool, since: float) -> list[str] | None:
    """맞춘 때와 모습이 다른 코드 파일 — 맞춘 HEAD 를 이 저장소가 모르면 None. 적은 상태가 없으면(어림) 지금 고쳐진 파일 가운데 graph.json
    보다 늦게 고친 것과 지운 것만 센다."""
    committed: set[str] = set()
    if fit["head"] != now["head"]:
        out = git_out(root, "diff", "--name-only", fit["head"], now["head"]) if fit["head"] else None
        if out is None:
            return None
        committed = {p for p in out.splitlines() if p}
    if not recorded:
        late = [p for p, seen in now["dirty"].items() if seen is None or seen[0] > since * 1e9]
        return sorted(p for p in committed | set(late) if not p.endswith(NOT_CODE))
    was = fit["dirty"]
    paths = committed | set(now["dirty"]) | set(was)
    return sorted(p for p in paths if not p.endswith(NOT_CODE) and (p not in was or look(root, p) != was[p]))


def stale_line(graph_path: Path) -> str:
    """그래프가 없다 · 낡았다 · 못 쟀다를 「다음:」과 함께 한 줄로, 지금 나무와 맞으면 빈 값. 저장소 뿌리는 graph.json 의 두 층 위다."""
    if not graph_path.is_file():
        return f"그래프가 아직 없다 — 다음: 저장소 뿌리에서 {UPDATE} 로 짓는다"
    root = graph_path.resolve().parent.parent
    try:
        fit, recorded = fitted(graph_path)
        since = graph_path.stat().st_mtime
    except (OSError, ValueError) as exc:
        return f"그래프를 맞춘 상태를 못 읽어 낡았는지 못 쟀다({exc}) — 다음: {UPDATE} 를 먼저 돌린다"
    now = tree_state(root)
    if now is None:
        return f"git 이 답하지 않아 그래프가 낡았는지 못 쟀다 — 다음: {UPDATE} 를 먼저 돌린다"
    changed = moved(root, fit, now, recorded, since)
    if changed is None:
        why = f"맞춘 커밋 {fit['head'][:8] or '모름'} 을 이 저장소가 모른다 · 지금 HEAD {now['head'][:8]}"
    elif changed:
        why = f"맞춘 뒤 바뀐 코드 파일 {len(changed)}({', '.join(changed[:SHOWN])}{' …' if len(changed) > SHOWN else ''})"
    else:
        return ""
    return f"그래프가 지금 나무보다 낡았다 — {why}. 다음: {UPDATE} 로 맞춘 뒤 다시 묻는다"


def fits(graph_path: Path) -> bool:
    """다시 안 지어도 되나 — 나무와 맞고, 지금의 채우는 코드로 채운 그래프다."""
    return not stale_line(graph_path) and fitted(graph_path)[0].get("hands") == hands()


ACTIONS = {"--begin": begin, "--stamp": stamp}


def main(argv: list[str]) -> int:
    """graph.json 자리를 받아 낡음 줄을 찍거나, ``--fits`` 면 종료 값으로만 답하거나, ``--begin`` · ``--stamp`` 면 맞춘 상태를 잡거나 세운다."""
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    if argv in (["-h"], ["--help"]):
        print(__doc__.strip())
        return 0
    act, mute = (ACTIONS.get(argv[0]), argv[0] == "--fits") if argv else (None, False)
    rest = argv[1:] if act or mute else argv
    if len(rest) != 1 or rest[0].startswith("-"):
        print("graph.json 자리 하나를 준다 — python -X utf8 -I graph_age.py [--fits | --begin | --stamp] <graphify-out/graph.json>",
              file=sys.stderr)
        return 2
    if mute:
        return 0 if fits(Path(rest[0])) else 1
    line = (act or stale_line)(Path(rest[0]))
    if line:
        print(line)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
