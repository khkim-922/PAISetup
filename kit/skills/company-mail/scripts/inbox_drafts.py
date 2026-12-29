"""새 메일을 임시보관함에 저장한다 — 첨부를 먼저 올리고 웹메일 설정이 켜져 있으면 서명을 글 아래 붙이며(서명을 못 받으면 없이 저장한다), 저장한 뒤 임시보관함에 섰나를 보고, 보내지는 않으며, 답장 · 전달과 있는 임시메일 고치기는 `draft_send.js`
가 한다. 저장 칸 SaveAgent 는 늘 `wSave` 다 — 다른 값이면 그 자리에서 발송된다."""

from __future__ import annotations

import json
import re
import secrets
import urllib.parse
import urllib.request

import ep_session  # 형제 스킬 ep-login — 그 자리는 inbox 가 sys.path 에 넣었다
from inbox import (_multipart, ChangeRefused, draft_form, DRAFT_UPLOAD_TIMEOUT, DraftFile, DraftOptions, DraftPerson, DraftUnsure, is_unid, log,
                   LOGIN_INSTEAD, LOGIN_ON_CHANGE, MailboxError, MEMO_FORM, NO_ATTACH_FORM, parse_memo_form, parse_save_answer,
                   parse_signature_settings, people_form, refuse_draft, refuse_login, refuse_off_step, SessionExpired, Signature,
                   signature_fragment, UPLOAD_AGENT, UPLOAD_DB, with_signature)


class Drafts:
    """임시저장의 손(``inbox.Mailbox`` 가 섞는다)."""

    def save_draft(self, subject: str, to: list[DraftPerson], *, cc: list[DraftPerson] = (), bcc: list[DraftPerson] = (),
                   html_body: str, files: list[DraftFile] = (), empno: str, options: DraftOptions = DraftOptions()) -> str:
        """⚠ 메일함을 바꾼다 — 새 임시메일 하나를 임시보관함에 저장하고 그 unid 를 낸다. **보내지 않는다.**

        ``empno`` 는 쓰는 사람 사번(메일함 파일 번호) — 첨부 업로드 DB 와 첨부 열쇠가 그것으로 선다. 첨부가 있으면 먼저 업로드 DB 에
        올리고 저장 폼에 그 열쇠를 싣는다. 대용량(``DRAFT_ATTACH_BIG`` 넘음)은 웹메일 임시저장이 안 들어 묻기 전에 막는다.
        ``options`` 는 메일속성(긴급 · 전달불가 · 한명씩 · 예약)이다 — 예약해도 저장만 한다(나가는 것은 [보내기] 뒤 그 시각이다).
        저장 칸 SaveAgent 는 늘 ``wSave`` 다 — 다른 값이면 서버가 그 자리에서 발송한다. 저장 뒤 임시보관함 보기에 그 unid 가 서야 낸다 —
        저장을 보낸 뒤 섰는지 못 가리면 ``DraftUnsure`` 다(끊긴 세션도 — 저장 답이 로그인 화면이면 안 선 것이라 ``SessionExpired``).
        """
        refuse_draft(to, files)
        form, action, unid, page = self._blank_memo()
        refuse_off_step(page, options.send_at)
        html_body = with_signature(html_body, self._signature(page))
        form |= self._upload_draft_files(unid, empno, files) if files else NO_ATTACH_FORM
        form |= draft_form(subject, html_body, files, options) | people_form(to, cc, bcc)
        return self._landed_draft(self._post_memo(action, form), len(to) + len(cc) + len(bcc), len(files))

    def _landed_draft(self, answer: dict, people: int, files: int) -> str:
        """저장 답의 unid(대문자) — 답에 unid 가 없거나 임시보관함 보기에 그 메일이 안 섰거나 그 보기를 못 봤으면 ``DraftUnsure``.
        저장 답이 참이어도 보기에 서야 저장한 것이다."""
        saved = str(answer.get("unid") or "").upper()
        if not is_unid(saved):
            raise DraftUnsure(f"임시저장 답에 unid 가 없다: {answer!r:.80}")
        try:
            if saved not in {e.unid.upper() for e in (self.list_drafts(count=50) or [])}:
                raise DraftUnsure(f"임시저장 답은 참이었는데 임시보관함에 그 메일이 없다({saved})")
        except DraftUnsure:
            raise
        except MailboxError as exc:
            raise DraftUnsure(f"임시저장 답은 참이었는데({saved}) 임시보관함을 못 봤다: {exc}") from exc
        log.info("메일함을 바꿨다: 임시메일을 저장했다 · 받는 사람 %d · 첨부 %d", people, files)
        return saved

    def _blank_memo(self) -> tuple[dict, str, str, str]:
        """빈 쓰기 화면을 받아 (폼 칸, 저장 주소, 이 쓰기의 unid, 화면 HTML) — 화면이 숨은 칸에 든 기본값을 그대로 물려받는다."""
        data, kind = self._open(f"{self.base}/{MEMO_FORM}?openform&opentype=popup")
        page = ep_session.body_text(data, kind)
        refuse_login(page, LOGIN_INSTEAD.format(what="쓰기 화면"))
        return (*parse_memo_form(page, self.db_path), page)

    def _signature(self, page: str) -> Signature | None:
        """쓰는 사람의 서명 — 쓰기 화면의 설정이 서명을 켰으면 서명 문서의 본문을 받아 낸다. 꺼졌거나 못 받으면 ``None``(경고만 낸다).

        빈 쓰기 화면은 서명을 안 들고 화면 스크립트가 뜬 뒤에 따로 넣는다 — 이 손은 그 스크립트를 안 돌리니 같은 일을 여기서 한다."""
        found = parse_signature_settings(page)
        if not found:
            return None
        sig_unid, add_line = found
        try:
            data, kind = self._get(f"/0/{sig_unid}/Body?OpenField")
        except MailboxError as exc:
            log.warning("서명을 못 받아 서명 없이 저장한다: %s", exc)
            return None
        body = signature_fragment(ep_session.body_text(data, kind))
        if not body:
            log.warning("서명 문서의 본문이 비어 서명 없이 저장한다")
            return None
        return Signature(html=body, add_line=add_line)

    def _upload_draft_files(self, unid: str, empno: str, files: list[DraftFile]) -> dict:
        """첨부를 업로드 DB 에 올리고 저장 폼에 실을 칸을 낸다. 업로드 답에 그 파일이 다 서야 낸다."""
        digit = empno[-1:] if empno[-1:].isdigit() else "0"
        upload_db = UPLOAD_DB.format(digit=digit)
        unique = secrets.token_hex(8)
        key = f"{unid}_{unique}_{self.company_code}_{empno}"   # 가운데는 쓰기 화면의 add_code
        for f in files:
            fields = {"__Click": "0", "Body": "", "unique": unique, "unid": unid, "attachKey": key, "idx": "0",
                      "lastModified": "", "total_size": str(len(f.data))}
            body, boundary = _multipart(fields, "%%File", f)
            request = urllib.request.Request(f"{self.server}/{upload_db}/{UPLOAD_AGENT}", data=body, method="POST")
            request.add_header("Content-Type", f"multipart/form-data; boundary={boundary}")
            data, kind = self._open_long(request)
            text = ep_session.body_text(data, kind)
            refuse_login(text, LOGIN_ON_CHANGE.format(what="첨부 업로드", undone="저장하지 않았다"))
            try:
                got = [g.get("name") for g in json.loads(text).get("files", [])]
            except (json.JSONDecodeError, AttributeError) as exc:
                raise MailboxError(f"첨부 업로드 답이 JSON 이 아니다: {text.strip()[:80]!r}") from exc
            if f.name not in got:
                raise MailboxError(f"업로드 DB 가 첨부를 안 받았다: {f.name}")
        return {"NoAttach": "F", "am_attachment": "-spl-".join(f.name for f in files),
                "$attachpath": upload_db, "$attachkey": key}

    def _open_long(self, request: urllib.request.Request) -> tuple[bytes, str]:
        """첨부처럼 오래 걸리는 요청 — 시한만 길고 ``_open`` 과 같다."""
        kept, self.timeout = self.timeout, max(self.timeout, DRAFT_UPLOAD_TIMEOUT)
        try:
            return self._open(request)
        finally:
            self.timeout = kept

    def _post_memo(self, action: str, form: dict) -> dict:
        """쓰기 폼의 저장 POST — 쓰기 화면의 저장 주소 꼴만 받는다. 답(JSON 비슷한 글)의 ``result`` 가 참이어야 한다. 보낸 뒤 답을 못
        받았으면 ``DraftUnsure`` 다."""
        db = re.escape(self.db_path)
        if not re.fullmatch(rf"{db}/{MEMO_FORM}\?OpenForm&Seq=1&opentype=popup", action):
            raise ChangeRefused(f"임시저장 손의 꼴이 아니다: {action}")
        request = urllib.request.Request(self.server + action, data=urllib.parse.urlencode(form).encode(), method="POST")
        request.add_header("Content-Type", "application/x-www-form-urlencoded; charset=UTF-8")
        try:
            text = self._write(request, "임시저장 요청", "저장되지 않았다", self._open_long)
        except SessionExpired:
            raise
        except MailboxError as exc:
            raise DraftUnsure(f"임시저장을 보냈는데 답을 못 받았다: {exc}") from exc
        return parse_save_answer(text)
