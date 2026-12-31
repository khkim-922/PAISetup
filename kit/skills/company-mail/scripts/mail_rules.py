"""메일 분류 규칙을 사람 말 한 줄로 적는다 — `rules` 명령과 규칙 바꾸기의 미리 보기가 같은 줄을 쓴다."""

from __future__ import annotations

from mail_args import open_mailbox

RULE_BOX_WORDS = {"inbox": "받은 메일", "sent": "보낸 메일"}
RULE_ACTION_WORDS = {"move_folder": "폴더로 옮김", "move_trash": "휴지통으로", "delete": "영구삭제", "forward": "자동전달"}
RULE_FIELD_WORDS = {"from": "보낸 사람", "to": "받는 사람", "cc": "참조", "subject": "제목", "attach": "첨부 이름"}


def rule_line(r) -> str:
    """메일 규칙 하나를 사람 말 한 줄로 — 편지함 · 조건(일치 「=」 · 포함 「∋」) · 동작 · 옮길 폴더, 자동전달이면 경고를 붙인다."""
    cond = " · ".join(f"{RULE_FIELD_WORDS[k]}{'=' if (k == 'from' and r.exact_from) or (k == 'to' and r.exact_to) else '∋'}"
                      f"{v}" for k, v in r.conditions.items())
    where = f" → {r.folder}" if r.action == "move_folder" else ""
    fwd = " · ⚠ 자동전달 — 이 손은 안 고친다" if r.forwards else ""
    return f"{RULE_BOX_WORDS.get(r.box, r.box)} · {cond or '조건 없음'} · {RULE_ACTION_WORDS.get(r.action, r.action)}{where}{fwd}"


def cmd_rules(args, inbox) -> dict:
    """메일 규칙을 한 줄씩 unid 와 함께 찍고 그 수를 붙인다."""
    box = open_mailbox(args, inbox)
    rules = box.rules()
    for r in rules:
        print(f"{rule_line(r)} · {r.unid}")
    print(f"— 규칙 {len(rules)}개 (=: 일치 · ∋: 포함)")
    return {"rules": [{"unid": r.unid, "text": rule_line(r), "box": r.box, "action": r.action, "folder": r.folder, "forwards": r.forwards}
                      for r in rules]}
