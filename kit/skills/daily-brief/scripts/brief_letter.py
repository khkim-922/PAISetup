"""답장 · 새 메일의 글 한 편을 읽는다 — 줄들 → `Letter`(글 · 정하실 말들), 고르신 말을 채운 글(`Letter.filled`), 그 카드에 근거가 안 보이는
수(`unseen_numbers`). 파일 · 망에 닿지 않는다. 꼴의 원본은 스킬 폴더의 `lane.md` 「답장 글」이다.

정하실 말의 꼴 — `{?짐작|다른 말|…}` 은 비서의 짐작이 먼저 서는 자리, `{?|말|말}` 은 근거가 없어 사람이 골라야 하는 자리다.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

CHOICE = re.compile(r"\{\?([^{}\n]*)\}")
CHOICE_OPEN = "{?"                              # 표시의 머리 — 꼴을 갖춘 표시 밖에 남으면 깨진 표시다
CHOICE_SPLIT = "|"
PICK_MAX = 200                                  # 고르신 말 하나의 길이 — 글 한 토막이지 글 한 편이 아니다
NUMBER = re.compile(r"\d[\d,]*(?:\.\d+)?")
AFTERNOON = re.compile(r"\b(1[3-9]|2[0-3]):\d\d")   # 근거의 「14:00」 은 글의 「2시」 와 같은 수다


@dataclass(frozen=True)
class Choice:
    """정하실 말 한 자리 — 비서의 짐작(없으면 빈 글)과 고르실 말들(짐작이 있으면 그것이 첫째)."""
    guess: str
    options: tuple[str, ...]


@dataclass(frozen=True)
class Letter:
    """글 한 편 — 적힌 그대로의 글(문단은 빈 줄로 가른다)과 그 안의 정하실 말들(글에 선 차례)."""
    text: str
    choices: tuple[Choice, ...]

    @property
    def broken(self) -> bool:
        """정하실 말의 표시가 깨졌나 — 줄을 넘었거나 · 겹쳤거나 · 안 닫혔거나 · 고를 말이 너무 길다. 이런 글은 표시가 글자로 메일에 남으니 안 맡긴다."""
        return CHOICE_OPEN in CHOICE.sub("", self.text) or any(len(o) > PICK_MAX for c in self.choices for o in c.options)

    def pieces(self) -> list[list[str | int]]:
        """문단마다 — 글 조각과 정하실 말의 차례(수)를 선 차례대로. 줄바꿈은 글 조각에 남는다."""
        out, n = [], 0
        for para in re.split(r"\n\s*\n", self.text):
            row: list[str | int] = []
            for i, part in enumerate(CHOICE.split(para)):
                if i % 2:
                    row.append(n)
                    n += 1
                elif part:
                    row.append(part)
            out.append(row)
        return out

    def filled(self, picks: object = None) -> str | None:
        """정하실 말을 채운, 메일에 설 글. `picks` 는 창이 누름에 실은 말들 — 없으면(None) 짐작으로 채운다. 수가 안 맞거나, 글이 아니거나, 비었거나,
        너무 긴 말이 하나라도 있거나, 표시가 깨진 글이면 None — 사람이 못 본 글을 메일에 넣지 않는다."""
        given = [c.guess for c in self.choices] if picks is None else picks
        if self.broken or not isinstance(given, list) or len(given) != len(self.choices) or not all(isinstance(x, str) for x in given):
            return None
        words = [" ".join(x.split()) for x in given]
        if not all(0 < len(w) <= PICK_MAX for w in words):
            return None
        left = iter(words)
        return CHOICE.sub(lambda m: next(left), self.text)


def choice_of(inside: str) -> Choice:
    """괄호 안의 글 → 정하실 말 한 자리. 첫 칸이 비면 짐작이 없는 자리다."""
    cells = [" ".join(x.split()) for x in inside.split(CHOICE_SPLIT)]
    return Choice(cells[0], tuple(dict.fromkeys(x for x in cells if x)))


def letter_of(lines: list[str]) -> Letter | None:
    """보고 글에서 그 칸 아래 「> 」로 선 줄들 → 글 한 편. 글이 없으면 None."""
    text = "\n".join(x.rstrip() for x in lines).strip()
    return Letter(text, tuple(choice_of(m.group(1)) for m in CHOICE.finditer(text))) if text else None


def numbers_in(text: str) -> set[float]:
    """글에 선 수들 — 쉼표를 걷은 값."""
    return {float(x.replace(",", "")) for x in NUMBER.findall(text)}


def unseen_numbers(letter: Letter, card: str) -> list[str]:
    """짐작으로 채운 글에 섰는데 카드의 글(`card` — 링크를 걷은 맨글자)에는 없는 수 — 적힌 그대로. 카드에 없으면 사람이 그 수의 근거를 못 본다."""
    seen = numbers_in(card) | {float(h) - 12 for h in AFTERNOON.findall(card)}
    left = iter(letter.choices)
    text = CHOICE.sub(lambda m: next(left).guess, letter.text)
    return [x for x in dict.fromkeys(NUMBER.findall(text)) if float(x.replace(",", "")) not in seen]
