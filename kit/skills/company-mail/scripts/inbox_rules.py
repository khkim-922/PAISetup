"""메일 분류 규칙을 읽고 넣고 고치고 지운다 — 조건이 하나도 없는 규칙과 없는 폴더로 옮기는 규칙을 막고, 자동전달 칸은 늘 비워 보내며, 저장한 뒤 규칙 목록에 섰나를 다시 본다. 자동전달 규칙은 고치지 않는다(지우기는 된다)."""

from __future__ import annotations

import json
import re
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor

import ep_session  # 형제 스킬 ep-login — 그 자리는 inbox 가 sys.path 에 넣었다
from inbox import (_HEX32, _unid, ChangeRefused, FORM_HEAD, is_unid, log, LOGIN_INSTEAD, MailboxConfigError, MailboxError, ORG_WORKERS,
                   parse_rule_page, refuse_login, Rule, RULE_ACTIONS, RULE_BOXES, RULE_FIELDS, RULE_FORM, RULE_VIEW, VIEW_PAGE_MOST,
                   FOLDER_SEPARATOR)


class Rules:
    """메일 규칙의 손(``inbox.Mailbox`` 가 섞는다)."""

    def rules(self) -> list[Rule]:
        """메일 규칙 전부 — 목록 보기의 unid 마다 그 규칙 문서를 연다(규칙 문서라 메일의 읽음과 무관하다). 읽기만 한다."""
        unids = self.rule_unids()
        with ThreadPoolExecutor(max_workers=ORG_WORKERS) as pool:
            got = list(pool.map(self._rule_by_unid, unids))
        log.info("메일 규칙: %d개", len(got))
        return got

    def rule(self, unid: str) -> Rule:
        """규칙 하나 — 규칙 목록에 없는 unid 면 ``MailboxConfigError``(메일 문서를 규칙으로 열지 않게)."""
        unid = _unid(unid).upper()
        if unid not in self.rule_unids():
            raise MailboxConfigError(f"그런 규칙이 없다: {unid}")
        return self._rule_by_unid(unid)

    def save_rule(self, rule: Rule) -> str:
        """⚠ 메일함을 바꾼다 — 규칙을 넣거나(``unid`` 가 빈 글자) 고친다. 규칙 unid 를 낸다. 서버가 그 규칙을 바로 쓴다.

        자동전달 칸은 늘 비워 보낸다 — 남에게 메일이 나가는 규칙은 이 손이 짓지도 고치지도 않는다.
        """
        form = self._rule_form(rule)
        if rule.unid:
            if self.rule(rule.unid).forwards:
                raise MailboxConfigError("자동전달 규칙은 이 손이 고치지 않는다 — 웹메일에서 고친다")
            path = f"{self.db_path}/0/{_unid(rule.unid).lower()}?EditDocument&Seq=1"
        else:
            path = f"{self.db_path}/{RULE_FORM}?OpenForm&Seq=1&viewname=(%24webrule)"
        answer = self._send_rule(path, form, "규칙을 " + ("고쳤다" if rule.unid else "넣었다"))
        unid = str(answer.get("unid") or "").upper()
        if unid not in self.rule_unids():
            raise MailboxError("규칙 저장 답은 참이었는데 목록에 그 규칙이 없다")
        return unid

    def delete_rule(self, unid: str) -> None:
        """⚠ 메일함을 바꾼다 — 규칙 하나를 지운다. 자동전달 규칙도 지울 수는 있다(남에게 나가는 길을 닫는 쪽이다)."""
        unid = self.rule(unid).unid
        self._send_rule(f"{self.db_path}/{RULE_FORM}?OpenForm&Seq=1",
                        {**FORM_HEAD, "SubmitAction": "delete", "SAResponse": "json",
                         "ProcessUNID": unid}, "규칙을 지웠다")
        if unid in self.rule_unids():
            raise MailboxError("규칙 지우기 답은 참이었는데 목록에 남았다")

    def _rule_form(self, rule: Rule) -> dict:
        """규칙 → 저장 폼의 칸(fmmailrule.js save). 조건 없는 규칙 · 모르는 칸 · 없는 폴더는 묻기 전에 막는다."""
        if rule.box not in RULE_BOXES or rule.action not in RULE_ACTIONS:
            raise MailboxConfigError(f"규칙 갈래가 아니다: {rule.box!r} · {rule.action!r}")
        unknown = set(rule.conditions) - set(RULE_FIELDS)
        if unknown:
            raise MailboxConfigError(f"모르는 조건 칸: {sorted(unknown)}")
        cond = {k: str(rule.conditions.get(k) or "").strip() for k in RULE_FIELDS}
        if not any(cond.values()):
            raise MailboxConfigError("조건이 하나도 없다 — 모든 메일에 걸리는 규칙은 짓지 않는다")
        node = None
        if rule.action == "move_folder":
            node = self.folder_node(rule.folder) if rule.folder else None
            if node is None:
                raise MailboxConfigError(f"옮길 폴더가 없다: {rule.folder!r}")
        form = {**FORM_HEAD, "SubmitAction": "save", "SAResponse": "json",
                "%%Surrogate_expRule": "1", "expRule": rule.box, "%%Surrogate_rules": "1", "rules": rule.action,
                "%%Surrogate_select_folder": "1", "select_folder": node.node if node else "", "new_folder": "",
                "folder_id": node.node if node else "",
                "folder_name": node.path.rsplit(FOLDER_SEPARATOR, 1)[-1] if node else "",
                "%%Surrogate_rule_fromType2": "1", "rule_fromType2": "1" if rule.exact_from else "0",
                "%%Surrogate_rule_toType2": "1", "rule_toType2": "1" if rule.exact_to else "0",
                # 자동전달 칸 — 늘 비우고 끈다(남에게 나가는 길)
                "forward_list": "", "AllFwdOpt": "0", "MydeptFwdOpt": "0",
                "%%Surrogate_rule_fromType1": "1", "rule_fromType1": "0"}
        form |= {f"rule_{k}": v for k, v in cond.items()} | {f"rule_{k}_1": "" for k in RULE_FIELDS}
        return form

    def _send_rule(self, path: str, form: dict, done: str) -> dict:
        """규칙을 바꾸는 POST — 위 손들의 꼴만 받고, 자동전달 칸이 찬 폼은 보내지 않는다. 답(JSON)의 ``result`` 가 참이어야 한다."""
        db = re.escape(self.db_path)
        if not (re.fullmatch(rf"{db}/{RULE_FORM}\?OpenForm&Seq=1(&viewname=\(%24webrule\))?", path)
                or re.fullmatch(rf"{db}/0/{_HEX32}\?EditDocument&Seq=1", path)):
            raise ChangeRefused(f"규칙을 바꾸는 손의 꼴이 아니다: {path}")
        if form.get("forward_list") or form.get("AllFwdOpt", "0") != "0" or form.get("MydeptFwdOpt", "0") != "0":
            raise ChangeRefused("자동전달 칸이 찬 규칙은 보내지 않는다")
        request = urllib.request.Request(self.server + path, data=urllib.parse.urlencode(form).encode(), method="POST")
        request.add_header("Content-Type", "application/x-www-form-urlencoded; charset=UTF-8")
        text = self._write(request, "규칙을 바꾸는 요청")
        try:
            answer = json.loads(text)
        except json.JSONDecodeError as exc:
            raise MailboxError(f"규칙 답이 JSON 이 아니다: {text.strip()[:80]!r}") from exc
        if not (isinstance(answer, dict) and answer.get("result") is True):
            raise MailboxError(f"메일함이 규칙을 안 받았다: {text.strip()[:80]!r}")
        log.info("메일함을 바꿨다: %s", done)
        return answer

    def rule_unids(self) -> list[str]:
        """메일 규칙 보기에서 규칙 문서의 unid 를 대문자로 모은다."""
        root = self._view(RULE_VIEW, VIEW_PAGE_MOST, 1)
        return [e.get("unid", "").upper() for e in root.iter("viewentry") if is_unid(e.get("unid", ""))]

    def _rule_by_unid(self, unid: str) -> Rule:
        """규칙 문서의 편집 화면을 받아 푼다 — ``EditDocument`` 는 읽기 길 목록 밖이라, 규칙 목록이 낸 unid 로 이 자리에서만 연다."""
        data, kind = self._open(f"{self.server}{self.db_path}/0/{_unid(unid).lower()}?EditDocument")
        page = ep_session.body_text(data, kind)
        refuse_login(page, LOGIN_INSTEAD.format(what="규칙"))
        return parse_rule_page(unid, page)
