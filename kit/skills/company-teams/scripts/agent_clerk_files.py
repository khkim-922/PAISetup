"""전용 에이전트에 온 글에 붙은 글 파일(기록 · 메모 · 표)을 켠 사람의 계정으로 받아 읽는다 — 그림과 문서(PDF · 엑셀)는 안 읽는다. 받은 파일은 읽고 지운다.

부르는 꼴::

    text = texts(files)      # ``files`` 는 (이름, 링크)들 — AI 에 건넬 글. 붙은 것이 없으면 "", 못 읽은 것은 못 읽었다고 적는다

한 번 받은 링크는 프로그램이 도는 동안 다시 안 받는다.
"""

from __future__ import annotations

import pathlib
import tempfile

import agent_settings as S
import teams_files as F
import teams_graph as G

READS = {".txt", ".log", ".md", ".csv", ".json", ".xml", ".yml", ".yaml", ".ini"}
MOST_FILES, FETCH_S = 3, 60      # 글 하나에서 읽는 파일의 수 · 하나를 받는 시한
HEAD_CHARS, TAIL_CHARS = 2000, 8000      # 기록은 끝에 까닭이 선다
ONE = "[붙은 파일 — {name}]\n{text}\n[파일 끝]"
NOT_TEXT = "(글 파일이 아니거나 최근 것이 아니라 안 열었다. 내용이 있어야 답할 수 있으면 글로 붙여 달라고 한다)"
UNREAD = "(이 파일은 못 읽었다. 필요하면 글로 붙여 달라고 한다)"
SKIPPED = "\n…(가운데를 줄였다)…\n"
_GOT: dict[str, str] = {}      # 링크 → 읽은 글


def texts(files: list[tuple[str, str]]) -> str:
    wanted = [(name, link) for name, link in files if pathlib.PurePath(name).suffix.lower() in READS][-MOST_FILES:]
    if fresh := [(name, link) for name, link in wanted if link not in _GOT]:
        _receive(fresh)
    skipped = " · ".join(name for name, link in files if (name, link) not in wanted)
    return "\n\n".join([*([ONE.format(name=skipped, text=NOT_TEXT)] if skipped else []), *(ONE.format(name=name, text=_GOT.get(link, UNREAD)) for name, link in wanted)])


def _receive(files: list[tuple[str, str]]) -> None:
    if G.unasked("files") or G.login_needed():      # 붙어 보면 허락 창이 뜬다
        return S.note("clerk file not allowed")
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as folder, G.Line("files", answer_s=FETCH_S) as line:
        for n, (_, link) in enumerate(files):
            path = pathlib.Path(folder) / str(n)
            got = F.fetch(line, link, path)
            S.note(f"clerk file {got.state}")
            if got.state == "sent":
                _GOT[link] = _cut(_decoded(path.read_bytes()))


def _decoded(raw: bytes) -> str:
    for code in ("utf-16" if raw[:2] in (b"\xff\xfe", b"\xfe\xff") else "utf-8-sig", "cp949"):
        try:
            return raw.decode(code)
        except UnicodeDecodeError:
            continue
    return raw.decode("utf-8", "replace")


def _cut(text: str) -> str:
    return text if len(text) <= HEAD_CHARS + TAIL_CHARS else text[:HEAD_CHARS] + SKIPPED + text[-TAIL_CHARS:]
