"""회사 메일 스킬이 준 목록 · 폴더 · 규칙의 답에서 스캔이 쌓을 메일 머리(때 · 자리 · 보낸 분 · 제목 · 읽음 · 첨부 수 · 수신상태)를 골라낸다 — 답이 아는 꼴이 아니면 짐작하지 않고 판을 멈추며, 그 스킬을 찾아 부르는 것은 `scan_hand`
가 한다.

칸이 없거나 꼴이 다르면 `ShapeError` 로 멈춘다 — 잘못 옮기면 폴더 경로가 앞 판과 어긋나 거짓 옮김이 사람이 한 일로 선다. 손을 찾고
부르는 것은 `scan_hand` 가 든다.

    folders_of(answer) · heads_of(answer) · rules_of(answer) · listed_of(answer, command) · since_of(answer, command)

칸의 원본 — 스킬 company-mail 의 `mail_boxes`(`cmd_folders` · `cmd_heads`) · `mail_rules.cmd_rules` · `mail_words.mail_row` · `mail_since.since_fields`(답의 꼴은 `mail.py` 머리말 「무엇을 내나」).
"""

from __future__ import annotations

from datetime import datetime
from typing import Any

from scan_const import MAIL_DATE, MAIL_DATE_MINUTE

from mail_facts import PLACE_SENT as SENT   # 답의 자리 낱말 — 스캔이 쌓는 상자 낱말과 같다
MOVE_FOLDER = "move_folder"              # 규칙의 동작 낱말 — 폴더로 옮기는 규칙만 받을 폴더를 든다


class ShapeError(Exception):
    """손의 답이 이 파일이 아는 꼴이 아니다 — 메일의 글은 싣지 않고 어느 명령의 어느 칸인지만 댄다."""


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


def heads_of(answer: dict[str, Any]) -> tuple[list[str], list[dict[str, Any]]]:
    """상자 머리의 답 → (폴더 경로들, 머리를 받은 상자마다 {place, folder, total, top}) — `top` 은 대문자 번호(빈 상자는 빈 글자). 머리를 못
    받은 상자(`total` 이 None)는 빠진다 — 그 상자는 머리 없이 끝까지 읽힌다."""
    folders = folders_of(answer)
    try:
        heads = [{"place": h["place"], "folder": h["folder"], "total": int(h["total"]), "top": str(h["top"]).upper()}
                 for h in answer["heads"] if h["total"] is not None]
    except (KeyError, TypeError, ValueError, AttributeError) as exc:
        raise ShapeError(f"heads — 답의 머리 칸이 아는 꼴이 아니다({type(exc).__name__})") from exc
    return folders, heads


def rules_of(answer: dict[str, Any]) -> list[dict[str, Any]]:
    """메일 규칙의 답 → [{unid, text, folder}] — `folder` 는 폴더로 옮기는 규칙의 받을 폴더, 아니면 None."""
    try:
        return [{"unid": r["unid"].upper(), "text": r["text"], "folder": r["folder"] if r["action"] == MOVE_FOLDER else None}
                for r in answer["rules"]]
    except (KeyError, TypeError, AttributeError) as exc:
        raise ShapeError(f"rules — 답의 규칙 칸이 아는 꼴이 아니다({type(exc).__name__})") from exc


def since_of(answer: dict[str, Any], command: str) -> tuple[list[dict[str, Any]], int | None, list[tuple[str, str]], int]:
    """「이 시각 뒤」 목록의 답 한 쪽 → (메일 머리들, 이어 볼 --start · 끝이면 None, 손이 훑는 상한에 닿아 못 내려간 상자 (자리, 폴더),
    그 시각부터의 총수 — 쪽마다 같아야 받는 사이 목록이 안 바뀐 것이다)."""
    try:
        return (mails_of(answer, command), answer["next_start"], [(x["place"], x["folder"]) for x in answer["stuck"]],
                int(answer["total"]))
    except (KeyError, TypeError, ValueError, AttributeError) as exc:
        raise ShapeError(f"{command} — 답의 칸이 아는 꼴이 아니다({type(exc).__name__})") from exc
