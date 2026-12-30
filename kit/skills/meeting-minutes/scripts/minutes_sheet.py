"""짓는 모델이 읽을 글을 층으로 짠다 — 「목차.md」 가 회의와 모이는 분, 말의 조각과 자료의 이름을 들고, 조각과 자료는 저마다 제 파일에 선다."""

from __future__ import annotations

from itertools import groupby

from minutes_board import Board, clock

INDEX = "목차.md"


def sheets(board: Board, sources: list[dict]) -> dict[str, str]:
    """파일 이름 → 글. 글이 없는 자료(제목만 본 메일 · 안 연 문서)는 목차에 이름만 선다."""
    said = {f"말-{n:02d}.md": part(board, numbers) for n, numbers in enumerate(board.parts, 1)}
    beside = {f"자료-{n:02d}.md": x for n, x in enumerate(sources, 1)}
    m, people = board.meeting, board.meeting["people"]
    index = [f"# {m['title']}", "", f"{m['start']}{' ~ ' + m['end'][-5:] if m['end'] else ''} · 부르신 분 {m['organizer'] or '모름'}", "", "## 모이는 분",
             *(f"- {p['name']} {p['title']}".rstrip() + ("" if p["email"] else " — 메일 주소를 모른다") for p in people), "", "## 말"]
    index += [f"- {name} — {clock(board.line(numbers[0]).at)} ~ {clock(board.line(numbers[-1]).at)} · {numbers[0]}~{numbers[-1]}번" for name, numbers in zip(said, board.parts, strict=True)]
    index += ["", "## 자료 — 낱말이 이상하게 들렸을 때 맞는 것을 찾아 연다", *(f"- {name + ' — ' if x['text'] else ''}{x['name']}" for name, x in beside.items())]
    return {INDEX: "\n".join(index) + "\n", **said, **{name: x["text"] + "\n" for name, x in beside.items() if x["text"]}}


def part(board: Board, numbers: range) -> str:
    """조각 하나의 말 — 같은 사람이 이은 말은 이름을 한 번만 세우고, 줄마다 제 번호를 단다."""
    out = []
    for (who, chat), run in groupby(numbers, key=lambda n: (board.line(n).who, board.line(n).chat)):
        out += [f"{who or '(이름 없음)'}{' · 채팅으로 씀' if chat else ''}", *(f"{n} {board.line(n).text}" for n in run), ""]
    return "\n".join(out)
