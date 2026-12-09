"""회사 메일 손의 답 받기 — 손(스킬 company-mail 의 `scripts/mail.py`)이 `--json` 으로 낸 답의 칸을 메일 머리 · 폴더 · 규칙으로 옮긴다.

칸이 없거나 꼴이 다르면 `ShapeError` 로 멈춘다 — 잘못 옮기면 폴더 경로가 앞 판과 어긋나 거짓 옮김이 사람이 한 일로 선다. 손을 찾고
부르는 것은 `scan_hand` 가 든다.

    folders_of(answer) · rules_of(answer) · listed_of(answer, command) · since_of(answer, command)

칸의 원본 — 손 `mail.py` 의 `cmd_folders` · `cmd_rules` · `mail_row` · `since_fields`(머리말 「무엇을 내나」).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from typing import Any

from scan_const import MAIL_DATE, MAIL_DATE_MINUTE

from mail_facts import PLACE_SENT as SENT   # 답의 자리 낱말 — 스캔이 쌓는 상자 낱말과 같다
MOVE_FOLDER = "move_folder"              # 규칙의 동작 낱말 — 폴더로 옮기는 규칙만 받을 폴더를 든다


class ShapeError(Exception):
    """손의 답이 이 파일이 아는 꼴이 아니다 — 메일의 글은 싣지 않고 어느 명령의 어느 칸인지만 댄다."""


@dataclass
class Since:
    """「이 시각 뒤」 목록 한 쪽 — 메일 머리 · 총수 · 가장 늦은 메일 (때, 번호) · 못 내려간 상자 (자리, 폴더) · 모든편지함에만 선 수 · 보낸
    분을 못 채운 폴더 메일 수 · 이어 볼 --start."""
    mails: list[dict[str, Any]] = field(default_factory=list)
    total: int = 0
    latest: tuple[str, str] | None = None
    stuck: list[tuple[str, str]] = field(default_factory=list)
    lonely: int = 0
    unfilled: int = 0
    next_start: int | None = None


def _date(text: str, command: str) -> str | None:
    """손이 댄 때 → 쌓는 꼴(초까지). 분까지인 꼴(폴더 보기)은 「:00」 을 붙여 맞춘다. 빈 때는 None, 두 꼴 밖이면 `ShapeError`."""
    if not text:
        return None
    for form, tail in ((MAIL_DATE, ""), (MAIL_DATE_MINUTE, ":00")):
        try:
            datetime.strptime(text, form)
        except ValueError:
            continue
        return text + tail
    raise ShapeError(f"{command} — 메일의 때가 아는 꼴이 아니다")


def mail_of(row: dict[str, Any], command: str) -> dict[str, Any]:
    """답의 메일 한 통 → 쌓는 메일 머리."""
    head = {"unid": row["unid"].upper(), "box": row["place"], "folder": row["folder"], "date": _date(row["date"], command),
            "subject": row["subject"]}
    if row["place"] == SENT:
        return {**head, "unread": None, "files": 0, "name": "", "addr": "", "to": row["to"], "status": row["status"] or ""}
    return {**head, "unread": row["unread"], "files": row["files"], "name": row["name"], "addr": row["addr"]}


def mails_of(answer: dict[str, Any], command: str) -> list[dict[str, Any]]:
    """목록의 답 → 메일 머리들. 칸이 없거나 꼴이 다르면 `ShapeError`."""
    try:
        return [mail_of(row, command) for row in answer["mails"]]
    except (KeyError, TypeError, AttributeError) as exc:
        raise ShapeError(f"{command} — 답의 메일 칸이 아는 꼴이 아니다({type(exc).__name__})") from exc


def listed_of(answer: dict[str, Any], command: str) -> tuple[list[dict[str, Any]], int]:
    """상자 한 쪽(`list` · `list --folder` · `list --sent`)의 답 → (메일 머리들, 보낸 분을 못 채운 폴더 메일 수 — 보낸편지함 답에는 그 칸이 없어 0)."""
    mails, unfilled = mails_of(answer, command), answer.get("unfilled", 0)
    if not isinstance(unfilled, int) or ("unfilled" not in answer and any(m["box"] != SENT for m in mails)):
        raise ShapeError(f"{command} — 답의 못 채움 칸이 아는 꼴이 아니다")
    return mails, unfilled


def folders_of(answer: dict[str, Any]) -> list[str]:
    """폴더 목록의 답 → 폴더 경로들."""
    folders = answer.get("folders")
    if not isinstance(folders, list) or not all(isinstance(f, str) for f in folders):
        raise ShapeError("folders — 답에 폴더 칸이 없다")
    return folders


def rules_of(answer: dict[str, Any]) -> list[dict[str, Any]]:
    """메일 규칙의 답 → [{unid, text, folder}] — `folder` 는 폴더로 옮기는 규칙의 받을 폴더, 아니면 None."""
    try:
        return [{"unid": r["unid"].upper(), "text": r["text"], "folder": r["folder"] if r["action"] == MOVE_FOLDER else None}
                for r in answer["rules"]]
    except (KeyError, TypeError, AttributeError) as exc:
        raise ShapeError(f"rules — 답의 규칙 칸이 아는 꼴이 아니다({type(exc).__name__})") from exc


def since_of(answer: dict[str, Any], command: str) -> Since:
    """「이 시각 뒤」 목록의 답 한 쪽 → `Since`."""
    try:
        newest, lonely = answer["newest"], answer["lonely"]
        return Since(mails=mails_of(answer, command), total=answer["total"],
                     latest=(newest["date"], newest["unid"].upper()) if newest else None,
                     stuck=[(s["place"], s["folder"]) for s in answer["stuck"]],
                     lonely=lonely["count"] if lonely else 0, unfilled=answer["unfilled"], next_start=answer["next_start"])
    except (KeyError, TypeError, AttributeError) as exc:
        raise ShapeError(f"{command} — 답의 칸이 아는 꼴이 아니다({type(exc).__name__})") from exc
