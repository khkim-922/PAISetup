"""메일 분류 규칙을 넣고 고치고 지우는 짝의 말과 걸음을 든다 — 조건 없는 규칙과 자동전달 규칙 고치기는 막고, 고치기는 준 칸만 바꾼다."""

from __future__ import annotations

import argparse
from typing import NamedTuple

import inbox as INBOX
from mail_facts import DELETE_FLAG
from mail_find import NO_FOLDER, folder_of, unid_shape
from mail_rules import RULE_FIELD_WORDS, rule_line
from mail_stop import EXIT_CONFIG, Stop


def check_rule_args(args) -> None:
    """규칙 명령의 인자 — 고칠 · 지울 규칙의 열쇠 꼴을 세션 앞에서 본다."""
    for value in (args.unid, args.delete):
        if value:
            unid_shape(value, "규칙")


RULE_UNSAID = "— 아직 안 바꿨다. 규칙은 서버가 곧바로 새 메일에 쓴다 · 이미 받은 메일은 안 옮긴다 · 자동전달 칸은 늘 빈다"
RULE_FORWARDS = "자동전달 규칙은 이 손이 고치지 않는다 — 웹메일의 규칙 화면에서 고친다(지우기는 된다)"
RULE_NO_CONDITION = "조건이 하나도 없다 — 모든 메일에 걸리는 규칙은 짓지 않는다. --from · --to · --cc · --subject · --attach 가운데 하나는 준다"
RULE_NO_FOLDER = "폴더로 옮기는 규칙은 --folder 로 받을 폴더 경로를 준다 — folders 명령으로 이름을 본다"


class RulePlan(NamedTuple):
    """규칙의 계획 — 지금 규칙(``old`` — 넣기면 None)과 저장할 규칙(``new`` — 지우기면 None), 넣기면 지금 있는 규칙들의 번호(``kept``)."""
    old: object
    new: object
    kept: tuple = ()


def rule_plan(args, box, inbox) -> RulePlan:
    """규칙 넣기 · 고치기 · 지우기의 계획 — 지우기는 지금 규칙만, 넣기 · 고치기는 칸을 합쳐(``rule_conditions`` · ``rule_folder``) 메일함 손이
    저장 앞에서 막을 것을 먼저 막고(``refuse_rule``) 새 규칙을 짓는다(``new_rule``). 자동전달 규칙은 고치지 않는다(``refuse_forwarding``).
    넣기는 지금 있는 규칙들의 번호를 함께 든다 — 넣은 뒤에는 그 목록이 바뀌어, 같은 열쇠로 다시 부른 넣기가 두 번째 규칙을 짓지 않는다."""
    if args.delete:
        return RulePlan(box.rule(args.delete), None)
    old = box.rule(args.unid) if args.unid else None
    refuse_forwarding(old)
    base = old or inbox.Rule(unid="", box="inbox", action="move_folder", folder="", conditions={})
    conditions = rule_conditions(args, base)
    action = args.action or base.action
    folder = rule_folder(args, base, action)
    refuse_rule(box, conditions, action, folder)
    return RulePlan(old, new_rule(args, inbox, base, conditions, action, folder), () if old else tuple(box.rule_unids()))


def refuse_forwarding(old) -> None:
    """고칠 규칙이 자동전달 규칙이면 Stop(2) — 이 손은 자동전달 칸을 늘 비워 저장하므로 고치면 전달이 말없이 사라진다."""
    if old is not None and old.forwards:
        raise Stop(EXIT_CONFIG, RULE_FORWARDS)


def rule_conditions(args, base) -> dict:
    """새 규칙의 조건 — 준 칸만 바꾸고 안 준 칸은 지금 규칙(``base``)의 값을 둔다. 빈 값을 준 조건(``--cc ""``)은 지운다."""
    conditions = {}
    for k in RULE_FIELD_WORDS:
        given = getattr(args, f"cond_{k}")
        if value := (base.conditions.get(k, "") if given is None else given).strip():
            conditions[k] = value
    return conditions


def rule_folder(args, base, action: str) -> str:
    """새 규칙의 받을 폴더 — 폴더로 옮기는 규칙만 든다(준 값 · 없으면 지금 규칙의 값)."""
    return (base.folder if args.folder is None else args.folder) if action == "move_folder" else ""


def refuse_rule(box, conditions: dict, action: str, folder: str) -> None:
    """메일함 손(``inbox.Mailbox._rule_form``)이 저장 앞에서 막는 것을 미리 보기에서 먼저 막는다 — 열쇠를 낸 뒤 실행에서 멈추지 않게.
    조건이 없으면 · 폴더로 옮기는 규칙에 폴더가 없거나 그런 폴더가 없으면 Stop(2)."""
    if not conditions:
        raise Stop(EXIT_CONFIG, RULE_NO_CONDITION)
    if action == "move_folder" and folder_of(box, folder) is None:
        raise Stop(EXIT_CONFIG, NO_FOLDER.format(path=folder) if folder else RULE_NO_FOLDER)


def new_rule(args, inbox, base, conditions: dict, action: str, folder: str):
    """저장할 규칙 — 받는 상자 · 일치 여부는 준 값, 없으면 지금 규칙(``base``)의 값."""
    return inbox.Rule(unid=base.unid, box=args.box or base.box, action=action, folder=folder, conditions=conditions,
                      exact_from=base.exact_from if args.exact_from is None else args.exact_from,
                      exact_to=base.exact_to if args.exact_to is None else args.exact_to)


RULE_ADD, RULE_EDIT, RULE_DELETE = "rule-add", "rule-edit", "rule-delete"   # 규칙 짝의 갈래 — --json 의 kind 낱말이기도 하다


def rule_kind(plan: RulePlan) -> str:
    """규칙 짝의 갈래 — 지우기(바꿀 규칙이 없다) · 고치기(지금 규칙이 있다) · 넣기. 열쇠 재료 · 미리 보기 · 실행이 이 한 자리로 가른다."""
    return RULE_DELETE if plan.new is None else RULE_EDIT if plan.old is not None else RULE_ADD


def rule_parts(plan: RulePlan) -> tuple:
    """규칙의 확인 열쇠 재료 — 지우기는 지금 규칙, 고치기는 지금과 바꿀 규칙의 줄과 번호, 넣기는 넣을 규칙의 줄과 지금 있는 규칙들의 번호."""
    kind = rule_kind(plan)
    if kind == RULE_DELETE:
        return ("rule-", plan.old.unid, rule_line(plan.old))
    if kind == RULE_EDIT:
        return ("rule", rule_line(plan.old), rule_line(plan.new), plan.new.unid)
    return ("rule", "", rule_line(plan.new), "", plan.kept)


def rule_shown(plan: RulePlan, settled: bool) -> list[str]:
    """규칙의 미리 보기 줄 — 지우기 · 고치기(지금과 바꿀) · 넣기의 줄과 서버가 규칙을 쓰는 법."""
    kind = rule_kind(plan)
    if kind == RULE_DELETE:
        said = f"규칙 지우기: {rule_line(plan.old)}"
    elif kind == RULE_EDIT:
        said = f"규칙 고치기:\n  지금 {rule_line(plan.old)}\n  바꿀 {rule_line(plan.new)}"
    else:
        said = f"규칙 넣기: {rule_line(plan.new)}"
    return [said, RULE_UNSAID]


def rule_change(box, inbox, args, plan: RulePlan):
    """규칙을 지우거나 저장한다 — 저장했으면 (그 번호, 다시 읽은 규칙), 지웠으면 None. 지운 규칙이 목록에서 빠졌나는 메일함 손이 다시 본다."""
    if rule_kind(plan) == RULE_DELETE:
        box.delete_rule(args.delete)
        return None
    unid = box.save_rule(plan.new)
    return unid, box.rule(unid)


def rule_fields(plan: RulePlan) -> dict:
    """규칙 미리 보기의 칸 — 지금 판과 바뀔 판의 줄(``rule`` 의 ``before`` · ``after`` — 넣기의 지금 · 지우기의 바뀔 판은 None)."""
    return {"rule": {"before": rule_line(plan.old) if plan.old is not None else None,
                     "after": rule_line(plan.new) if plan.new is not None else None}}


def rule_got(plan: RulePlan, saved) -> dict:
    """규칙을 저장한 뒤의 칸 — 그 규칙의 번호(``rule_unid`` — 지웠으면 칸이 없다)."""
    return {"rule_unid": saved[0]} if saved is not None else {}


def rule_done(plan: RulePlan, saved, key: str) -> list[str]:
    """규칙을 지우거나 저장한 「됐다」 줄 — 저장했으면 다시 읽은 규칙과 그 번호."""
    if saved is None:
        return [f"규칙을 지웠다 (목록에서 다시 봐서 없다) · 열쇠 {key}"]
    unid, rule = saved
    return [f"규칙을 {'고쳤다' if plan.new.unid else '넣었다'}: {rule_line(rule)} · {unid} · 열쇠 {key}"]


def rule_args(q: argparse.ArgumentParser) -> None:
    """규칙 짝의 인자 — 고칠 · 지울 규칙과 넣기 · 고치기의 칸."""
    q.add_argument("--unid", default="", help="고칠 규칙 — 없으면 새 규칙. 고치기는 준 칸만 바꾼다")
    q.add_argument(DELETE_FLAG, default="", help="지울 규칙의 unid — 주면 다른 칸은 안 본다")
    q.set_defaults(check=check_rule_args)
    q.add_argument("--box", choices=INBOX.RULE_BOXES, help="받은 메일 · 보낸 메일 — 넣기의 기본은 inbox")
    q.add_argument("--action", choices=INBOX.RULE_ACTIONS, help="넣기의 기본은 move_folder")
    q.add_argument("--folder", help="move_folder 의 폴더 경로")
    for k, word in RULE_FIELD_WORDS.items():
        q.add_argument(f"--{k}", dest=f"cond_{k}", help=f"조건 — {word}(여럿은 쉼표 · 고치기에서 빈 값이면 그 조건을 지운다)")
    for k, word in (("from", "보낸 사람"), ("to", "받는 사람")):
        match = q.add_mutually_exclusive_group()
        match.add_argument(f"--exact-{k}", dest=f"exact_{k}", action="store_const", const=True,
                           help=f"{word}이 「일치」 — 넣기의 기본은 「포함」")
        match.add_argument(f"--contains-{k}", dest=f"exact_{k}", action="store_const", const=False,
                           help=f"{word}이 「포함」(고치기에서 「일치」를 되돌린다)")
