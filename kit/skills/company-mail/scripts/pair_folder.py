"""폴더를 만들고 지우는 짝의 말과 걸음을 든다 — 못 만들 이름 · 이미 있는 폴더는 확인 열쇠를 내기 전에 막는다. 비지 않은 폴더는 안 지운다."""

from __future__ import annotations

import argparse
from typing import NamedTuple

import inbox as INBOX
from mail_facts import DELETE_FLAG, FOLDER_CREATE_FLAG, FOLDER_PARENT_FLAG
from mail_find import folder_of, user_folder
from mail_stop import EXIT_CONFIG, Stop


class FolderPlan(NamedTuple):
    """폴더 만들기 · 지우기의 계획 — 만드나(``create``) · 그 경로 · 만들 경로가 이미 있나 · 못 만들 까닭(만들 수 있으면 빈 글자)."""
    create: bool
    path: str
    exists: bool
    why_not: str = ""


def folder_plan(args, box, inbox) -> FolderPlan:
    """폴더 만들기 · 지우기의 계획 — 만들 경로(부모 경로 아래)와 그 폴더가 이미 있나, 지울 폴더는 지금 있는 폴더인가(``user_folder`` —
    없으면 Stop). 지울 폴더가 비었나는 메일함 손이 실행에서 다시 본다."""
    if args.create:
        path = f"{args.parent}{INBOX.FOLDER_SEPARATOR}{args.create.strip()}" if args.parent else args.create.strip()
        return FolderPlan(True, path, folder_of(box, path) is not None, folder_why_not(box, args.create.strip(), args.parent, path))
    user_folder(box, args.delete)
    return FolderPlan(False, args.delete, False)


def folder_why_not(box, name: str, parent: str, path: str) -> str:
    """그 폴더를 못 만들 까닭 — 메일함 손(``create_folder``)이 실행에서 막는 것(못 쓰는 이름 · 이미 있는 폴더 · 없는 부모)과 같은 자다. 만들 수
    있으면 빈 글자."""
    try:
        INBOX._check_folder_name(name)
    except INBOX.MailboxConfigError as exc:
        return str(exc)
    paths = [f.path for f in box.folders()]
    if path.casefold() in {p.casefold() for p in paths}:
        return f"같은 폴더가 이미 있다: {path!r}"
    return f"부모 폴더가 없다: {parent!r}" if parent and parent not in paths else ""


def folder_parts(plan: FolderPlan) -> tuple:
    """폴더 만들기 · 지우기의 확인 열쇠 재료."""
    return ("folder+", plan.path, plan.exists) if plan.create else ("folder-", plan.path)


def folder_shown(plan: FolderPlan, settled: bool) -> list[str]:
    """폴더 만들기 · 지우기의 미리 보기 줄 — 못 만들 폴더면 열쇠를 내기 전에 Stop(2)."""
    if plan.why_not:
        raise Stop(EXIT_CONFIG, plan.why_not)
    said = f"폴더 만들기: {plan.path}" if plan.create else f"폴더 지우기: {plan.path} (비어 있고 하위 폴더가 없어야 지운다)"
    return [said + " — 아직 안 바꿨다"]


def folder_change(box, inbox, args, plan: FolderPlan):
    """폴더를 만들거나 지운다 — 만든 폴더(메일함 손이 다시 봐서 선 것) · 지웠으면 None."""
    if plan.create:
        return box.create_folder(args.create, parent=args.parent or "")
    box.delete_folder(plan.path)
    return None


def folder_kind(plan: FolderPlan) -> str:
    """폴더 짝의 갈래 낱말 — 만들기 · 지우기."""
    return "folder-create" if plan.create else "folder-delete"


def folder_fields(plan: FolderPlan, made=None) -> dict:
    """폴더 짝의 칸 — 그 경로(``path`` — 만든 뒤면 메일함 손이 다시 봐서 선 경로)."""
    return {"path": made.path if made is not None else plan.path}


def folder_done(plan: FolderPlan, made, key: str) -> list[str]:
    """폴더를 만들거나 지운 「됐다」 줄."""
    if plan.create:
        return [f"만들었다: {made.path} (다시 봐서 섰다) · 열쇠 {key}"]
    return [f"지웠다: {plan.path} (다시 봐서 없다) · 열쇠 {key}"]


def folder_args(q: argparse.ArgumentParser) -> None:
    """폴더 짝의 인자 — 만들 이름(과 부모) · 지울 경로 하나."""
    way = q.add_mutually_exclusive_group(required=True)
    way.add_argument(FOLDER_CREATE_FLAG, help="만들 폴더 이름")
    way.add_argument(DELETE_FLAG, help="지울 폴더 경로 — 비어 있고 하위 폴더가 없어야 한다")
    q.add_argument(FOLDER_PARENT_FLAG, default="", help="--create 의 부모 폴더 경로 — 없으면 맨 위")
