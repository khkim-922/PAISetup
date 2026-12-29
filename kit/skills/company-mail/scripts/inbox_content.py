"""메일 한 통의 본문 · 첨부 · 본문 그림을 받아 온다 — 서버가 본문을 안 주면 「없음」으로 내고, 문서함 첨부는 파일 대신 문서 열쇠를 꺼내며, 메일 서버 밖의 그림은 안 받는다. 읽음 표시를 안 바꾼다. 받은 첨부의 이름은 `attachments`, 그림을
남기는 것은 `body_images`, 글자로 푸는 것은 `visible` 이 한다."""

from __future__ import annotations

import urllib.parse

import ep_session  # 형제 스킬 ep-login — 그 자리는 inbox 가 sys.path 에 넣었다
from inbox import (_Missing, _NotServed, _unid, AttachmentName, BODY_KINDS, BODY_TEXT_PART, ChangeRefused, ECM_ATTACHMENT, ecm_note_key,
                   Entry, log, LOGIN_INSTEAD, MailboxConfigError, MailboxError, refuse_login)


class Content:
    """메일 한 통의 손(``inbox.Mailbox`` 가 섞는다)."""

    def body(self, mail: Entry | str, kind: str = "html") -> str | None:
        """본문 — ``kind`` 는 "html"(기본 · 조각 꼴과 상관없는 한 길) · "text"(평문 조각). 그 꼴의 본문이 없거나 서버가 그 주소를
        안 주면(501) None.

        끊긴 세션의 로그인 화면이 오면 어느 꼴이든 ``SessionExpired`` 다 — 「본문 없음」으로 낮추지 않는다.
        """
        if kind not in BODY_KINDS:
            raise MailboxConfigError(f"본문 꼴은 {' · '.join(BODY_KINDS)} 가운데 하나다: {kind!r}")
        unid = _unid(mail)
        path = f"/0/{unid}/Body?OpenField" if kind == "html" else f"/0/{unid}/Body/{BODY_TEXT_PART}?OpenElement"
        try:
            data, content_type = self._get(path)
        except _Missing:
            return None
        except _NotServed:
            log.warning("본문 주소에 서버가 501 을 냈다 — 그 메일은 본문 없이 둔다")
            return None
        text = ep_session.body_text(data, content_type)
        refuse_login(text, LOGIN_INSTEAD.format(what="본문"))
        if kind == "text" and "text/plain" not in content_type.lower():
            return None   # 평문 조각 자리에 다른 꼴이 왔다 — multipart/related 처럼 평문 조각이 없는 메일
        return text

    def attachment(self, mail: Entry | str, name: AttachmentName | str) -> bytes:
        """메일에 바로 붙은 첨부 하나를 바이트 그대로 받는다. ``name`` 은 ``AttachmentName`` 이나 목록이 준 이름 그대로다.

        ECM 첨부(``AttachmentName.ecm``)는 문서가 아니라 문서함을 가리키는 쪽지라 바이트로 내지 않는다 — ``MailboxConfigError``.
        그 문서는 ``ecm_key`` 가 꺼낸 열쇠로 연다.
        """
        listed = name.listed if isinstance(name, AttachmentName) else name
        if ECM_ATTACHMENT.match(listed):
            raise MailboxConfigError("ECM 첨부는 문서함을 가리키는 쪽지다 — ecm_key 로 문서 열쇠를 꺼내 문서함에서 연다")
        data, content_type = self._get(f"/0/{_unid(mail)}/$FILE/{urllib.parse.quote(listed)}")
        if "text/html" in content_type.lower():
            refuse_login(data.decode("utf-8", "replace"), LOGIN_INSTEAD.format(what="첨부"))
        log.info("첨부: %d bytes", len(data))
        return data

    def body_image(self, src: str) -> bytes:
        """본문 ``<img src>`` 하나를 받는다 — 이 메일 서버의 읽기 전용으로 잰 주소(본문 조각 ``Body/M…?OpenElement`` 등)만 묻는다.
        다른 호스트 · 잰 꼴 밖의 주소면 묻지 않고 ``ChangeRefused``. 로그인 화면이 오면 ``SessionExpired``."""
        url = urllib.parse.urljoin(self.server + self.db_path + "/", src.strip())
        parts = urllib.parse.urlsplit(url)
        if f"{parts.scheme}://{parts.netloc}".lower() != self.server.lower():
            raise ChangeRefused(f"메일 서버 밖의 그림이라 묻지 않는다: {parts.hostname}")
        if any(seg in (".", "..") for seg in urllib.parse.unquote(parts.path).split("/")):
            # 잰 꼴의 머리만 맞추고 「..」 로 다른 문서 · 다른 DB 로 올라가는 주소 — 서버가 풀면 울타리 밖을 묻게 된다
            raise ChangeRefused("경로에 「..」 이 든 그림 주소라 묻지 않는다")
        data, content_type = self._fetch_read_only(parts.path + (f"?{parts.query}" if parts.query else ""))
        if "text/html" in content_type.lower():
            refuse_login(data.decode("utf-8", "replace"), LOGIN_INSTEAD.format(what="그림"))
        return data

    def ecm_key(self, mail: Entry | str, name: AttachmentName | str) -> str:
        """ECM 첨부 하나가 가리키는 문서함 문서의 열쇠(16 hex 글자)를 낸다(``ecm_note_key``). ECM 첨부가 아니면
        ``MailboxConfigError``, 쪽지에 머리나 열쇠가 없으면 ``MailboxError`` — 꼴이 바뀌었거나 다른 쪽지다.
        """
        listed = name.listed if isinstance(name, AttachmentName) else name
        if not ECM_ATTACHMENT.match(listed):
            raise MailboxConfigError(f"ECM 첨부가 아니다 — attachment 로 받는다: {listed!r}")
        _, key = self.ecm_note(mail, listed)
        if not key:
            raise MailboxError("ECM 첨부의 머리에 문서 열쇠(objectId)가 없다 — 쪽지 꼴이 잰 것과 다르다")
        log.info("ECM 첨부: 열쇠를 꺼냈다")
        return key

    def ecm_note(self, mail: Entry | str, listed: str) -> tuple[bytes, str | None]:
        """메일 한 통의 첨부 ``listed`` 를 ECM 쪽지로 받는다 — (받은 바이트, 문서 열쇠 · 쪽지 꼴이 아니면 None). 쪽지 꼴이 아닌 글이 끊긴
        세션의 로그인 화면이면 ``SessionExpired``. 머리를 먼저 본다 — 쪽지는 다른 주소로 넘기는 스크립트 페이지라, 로그인 화면 판정은
        머리가 없을 때만 한다."""
        data, _ = self._get(f"/0/{_unid(mail)}/$FILE/{urllib.parse.quote(listed)}")
        text = data.decode("utf-8", "replace")
        key = ecm_note_key(text)
        if not key:
            refuse_login(text, LOGIN_INSTEAD.format(what="ECM 첨부"))
        return data, key
