"""보낸 메일의 회수 · 재발송 요청을 보낸다 — 받는 분 모두와 고른 분만의 길이 다르고 회사 설정이 읽은 메일의 회수를 켰나를 물으며, 누구에게 되고 안 되나와 됐다는 말은 `pair_recall` · `pair_resend` 가 정한다. 받는 분의 메일함에 닿고 되돌릴 수 없다. 웹메일 화면
스크립트 fmmail_new.js 의 doc_sushin_mailReturn · doc_resendForm 과 같은 꼴만 보낸다. 회사 설정(읽은 메일도 회수하나) 읽기는 읽기 길이다."""

from __future__ import annotations

import json
import re
import urllib.parse
import urllib.request

import ep_session  # 형제 스킬 ep-login — 그 자리는 inbox 가 sys.path 에 넣었다
from inbox import (_HEX32, _unid, ChangeRefused, FORM_HEAD, LIST_ACTION_FORM, log, READ_RECALL_AGENT, RECALL_AGENT, RESEND_FORM)


class Recall:
    """회수 · 재발송의 손(``inbox.Mailbox`` 가 섞는다)."""

    def reads_recallable(self) -> bool:
        """이 회사 설정이 읽은 메일도 회수하나 — 화면이 회수 칸을 켜는 자(``READ_RECALL_AGENT``)다. 읽기만 한다."""
        body, kind = self._fetch_read_only(f"/common/lib_f.nsf/{READ_RECALL_AGENT}?OpenAgent&addCode={urllib.parse.quote(self.company_code)}")
        return ep_session.body_text(body, kind).strip().upper() == "Y"

    def recall(self, unid: str, keys: list[str] | None, read_too: bool) -> str:
        """⚠ 받는 분의 메일함에 닿는다 — 보낸 메일을 회수한다. ``keys`` 가 None 이면 전체 회수(그 메일의 받는 분 모두), 아니면 그
        받는 사람 줄(``Receipt.key``)만이다. ``read_too`` 는 회사 설정(``reads_recallable``)이다. 답의 낱말(전체 회수만 · 빈 글자는 됐다
        · ``ExMail`` · ``ExMail-2`` · ``noReturn`` 은 못 했다)을 낸다 — 됐나는 부르는 쪽이 수신상태로 다시 본다."""
        opt = "Y" if read_too else "N"
        if keys is None:
            path = (f"{self.db_path}/{RECALL_AGENT}?openagent&type=all&ReturnOpt={opt}&imapuser=&owner=&docid={_unid(unid)}")
            text = self._send_recall_or_resend(path, None)
            try:
                return str((json.loads(text) or {}).get("result") or "")
            except (ValueError, AttributeError):
                return ""
        form = {**FORM_HEAD, "Action": "mailreturn", "UNIDs": ";".join(_unid(k) for k in keys),
                "Options": "", "imapuser": "", "owner": "", "ReturnOpt": opt, "UseLang": "kor"}
        self._send_recall_or_resend(f"{self.db_path}/{LIST_ACTION_FORM}?Openform", form)
        return ""

    def resend(self, unid: str, notes: list[str], *, every: bool, prefix: str = "", urgent: bool = False) -> str:
        """⚠ 받는 분께 메일이 나간다 — 보낸 메일을 안 읽은 사내 받는 분(``notes`` · Notes 이름)께 다시 보낸다. ``every`` 는 화면의 [전체
        재발송](안 읽은 분 모두) · 아니면 [선택 재발송]이다. ``prefix`` 는 제목 앞 말머리, ``urgent`` 는 긴급메일이다. 답의 낱말을 낸다."""
        form = {**FORM_HEAD, "action": "all" if every else "select", "docid": _unid(unid),
                "imapuser": "", "sendtolist": ";".join(notes), "importance": "1" if urgent else "2", "nsubject": prefix, "owner": ""}
        text = self._send_recall_or_resend(f"{self.db_path}/{RESEND_FORM}?openform", form)
        try:
            return str((json.loads(text) or {}).get("responseString") or "")
        except (ValueError, AttributeError):
            return ""

    def _send_recall_or_resend(self, path: str, form: dict | None) -> str:
        """회수 · 재발송 주소를 부른다 — 위 세 손의 꼴만 받는다. 답 글자를 낸다. 끊긴 세션의 로그인 페이지는 ``SessionExpired``."""
        db = re.escape(self.db_path)
        if not ((form is None and re.fullmatch(rf"{db}/{RECALL_AGENT}\?openagent&type=all&ReturnOpt=[YN]&imapuser=&owner=&docid={_HEX32}", path))
                or (form is not None and path in (f"{self.db_path}/{LIST_ACTION_FORM}?Openform", f"{self.db_path}/{RESEND_FORM}?openform"))):
            raise ChangeRefused(f"회수 · 재발송 손의 꼴이 아니다: {path}")
        body = urllib.parse.urlencode(form).encode() if form is not None else None
        request = urllib.request.Request(self.server + path, data=body, method="POST" if form is not None else "GET")
        if body is not None:
            request.add_header("Content-Type", "application/x-www-form-urlencoded; charset=UTF-8")
        text = self._write(request, "회수 · 재발송 요청")
        log.info("회수 · 재발송을 보냈다: %s", path.rsplit("/", 1)[-1].split("?")[0])
        return text.strip()
