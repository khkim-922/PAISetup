"""받은편지함 · 보낸편지함 · 폴더 · 휴지통 · 임시보관함 · 모든편지함의 목록과 받는 분마다의 수신상태를 받아 온다 — 상자마다 어느 칸이 비어 오나(보낸 · 임시 메일은 첨부, 폴더는 보낸 분 주소)가 여기서 보이고, 몇 줄을 훑고 어떻게 보이나는
`mail.py` 가 정한다. 읽음 표시를 안 바꾼다."""

from __future__ import annotations

import re
import urllib.parse
import xml.etree.ElementTree as ET

import ep_session  # 형제 스킬 ep-login — 그 자리는 inbox 가 sys.path 에 넣었다
from inbox import (_column, _entry, _is_folder, _Missing, _NotServed, _unid, ALL_VIEW_TITLE, COLUMN_DATE, COLUMN_DATE_SORT, COLUMN_FROM,
                   COLUMN_IMPORTANCE, COLUMN_READ, COLUMN_ROLE, COLUMN_SUBJECT, DRAFT_VIEW_TITLE, DRAFTS_FOLDER, ENG_MARK, Entry, Folder,
                   folder_order, is_unid, log, LOGIN_INSTEAD, MailboxConfigError, MailboxError, Marks, parse_people, parse_sender,
                   parse_sent_people, Receipt, RECEIPT_PAGE, RECEIPT_VIEW, Recipient, RECIPIENT_VIEW_TITLE, refuse_login,
                   SENT_COLUMN_STATUS, SENT_COLUMN_TO, SENT_FOLDER, SENT_PEOPLE_FIELDS, sent_status, SENT_VIEW, SentEntry, SessionExpired,
                   SYSTEM_FOLDER_MARK, TRASH_FOLDER, TRASH_VIEW, VIEW_COLUMN_TO)


class Views:
    """목록 보기의 손 — 한 보기를 장으로 받아 줄로 푼다(``inbox.Mailbox`` 가 섞는다)."""

    def list(self, count: int = 30, start: int = 1) -> list[Entry]:
        """받은편지함을 새것부터 ``count`` 통. ``start`` 는 1 부터 센 자리. 하위 폴더로 옮긴 메일은 안 든다(``list_folder``)."""
        root = self._view(self.view, count, start)
        entries = [_entry(e) for e in root.iter("viewentry")]
        log.info("받은편지함 목록: %d통 · 안 읽음 %d", len(entries), sum(e.unread for e in entries))
        return entries

    def list_sent(self, count: int = 30, start: int = 1) -> list[SentEntry]:
        """보낸편지함을 ``count`` 통. 받는 사람은 그 목록의 수신인 열을 푼다."""
        root = self._view(SENT_VIEW, count, start)
        entries = [SentEntry(unid=e.get("unid", ""), subject=_column(e, COLUMN_SUBJECT),
                             recipients=parse_people(_column(e, SENT_COLUMN_TO)), date=_column(e, COLUMN_DATE),
                             status=sent_status(_column(e, SENT_COLUMN_STATUS)))
                   for e in root.iter("viewentry")]
        log.info("보낸편지함 목록: %d통", len(entries))
        return entries

    def sent_people(self, unid: str) -> tuple[Recipient, ...]:
        """보낸 메일 한 통의 받는 사람 · 참조 · 숨은참조 모두 — 웹메일이 넣은 차례대로, 조직은 조직 하나로(``kind`` 가 ``dept``).

        그 메일의 받는 사람 칸(``SENT_PEOPLE_FIELDS``)을 푼다. 숨은참조 칸은 보내면 웹메일이 걷어 404 · 501 로 오니, 숨은참조가 든
        것은 그 칸이 남은 메일뿐이고 빈 숨은참조는 「없었다」가 아니라 「모른다」다. 받는 사람 · 참조 칸이 없으면(404 · 501) 이 꼴로
        저장되지 않은 메일이라 ``MailboxError`` — 빈 명단으로 내면 「지난번과 같이」가 아무도 없이 선다.
        """
        out: list[Recipient] = []
        for name in SENT_PEOPLE_FIELDS:
            try:
                body, kind = self._get(f"/0/{_unid(unid)}/{name}?OpenField")
            except (_Missing, _NotServed) as exc:
                if name == SENT_PEOPLE_FIELDS[0]:
                    raise MailboxError(f"그 메일에 받는 사람 칸({name})이 없다 — 웹메일 편집 화면으로 쓴 메일이 아니다: {unid}") from exc
                continue
            text = ep_session.body_text(body, kind)
            refuse_login(text, LOGIN_INSTEAD.format(what="받는 사람 칸"))
            out += parse_sent_people(text, default_field="bcc" if name == SENT_PEOPLE_FIELDS[1] else "")
        log.info("보낸 메일의 받는 사람: %d", len(out))
        return tuple(out)

    def receipts(self, unid: str) -> list[Receipt]:
        """보낸 메일 한 통의 받는 사람마다 수신상태 — 웹메일 「수신상태」 창의 목록(``RECEIPT_VIEW`` 를 그 메일로 거른 보기)이다.
        읽음 표시 · 메일함을 안 바꾼다. 받는 사람이 ``RECEIPT_PAGE`` 를 넘으면 그만큼씩 이어 받는다."""
        key = urllib.parse.quote(_unid(unid))
        out: list[Receipt] = []
        start = 1
        while True:
            body, kind = self._get(f"/{RECEIPT_VIEW}?ReadViewEntries&RestrictToCategory={key}&start={start}&count={RECEIPT_PAGE}")
            if "xml" not in kind.lower():
                raise SessionExpired(f"수신상태 목록 대신 {kind or '알 수 없는 꼴'} 가 왔다 — 세션이 끊긴 것이다")
            rows = list(ET.fromstring(body).iter("viewentry"))
            for e in rows:
                when = _column(e, "$91")
                out.append(Receipt(key=_column(e, "docid").upper(), name=_column(e, "RECEIVE").partition(ENG_MARK)[0].strip(),
                                   dept=_column(e, "ReceiveDepartment").partition(ENG_MARK)[0].strip(),
                                   status=sent_status(_column(e, "ReceiveStatus")), state=_column(e, "$96"),
                                   read_at=when if re.match(r"^\d{4}-\d\d-\d\d", when) else "", notes=_column(e, "TRECEIVER")))
            if len(rows) < RECEIPT_PAGE:
                return out
            start += len(rows)

    def folders(self) -> list[Folder]:
        """쓰는 사람이 지은 폴더 — 보기 목록의 폴더 가운데 시스템 폴더(제목이 ``(`` 로 시작)를 뺀 것, 경로 차례로."""
        found: dict[str, Folder] = {}
        for v in self._view_list():
            title, unid = str(v.get("@title") or ""), str(v.get("@unid") or "")
            if _is_folder(v) and title.strip() and not title.startswith(SYSTEM_FOLDER_MARK) and is_unid(unid):
                found.setdefault(unid, Folder(unid=unid, path=title))
        folders = sorted(found.values(), key=lambda f: folder_order(f.path))
        log.info("폴더: %d개", len(folders))
        return folders

    def list_folder(self, folder: Folder, count: int = 30, start: int = 1) -> list[Entry]:
        """그 폴더를 새것부터 ``count`` 통 — 줄마다 ``folder`` 에 그 폴더의 경로를 싣는다. 받는 꼴 · 중요도 · 보낸 분 주소 · 회신함 ·
        전달함 표시는 빈다(``list_all``) · 안 읽음은 읽음 열의 class 로 선다."""
        if not is_unid(folder.unid or ""):
            raise MailboxConfigError("폴더 보기는 unid 로만 연다 — 제목으로 열면 0줄이 온다")
        root = self._view(folder.unid, count, start)
        entries = [_entry(e, folder=folder.path) for e in root.iter("viewentry")]
        log.info("폴더 목록: %d통 · 안 읽음 %d", len(entries), sum(e.unread for e in entries))
        return entries

    def view_head(self, name_or_unid: str) -> tuple[int, str]:
        """보기 · 폴더 하나의 머리 — (전체 줄 수, 맨 위 줄의 unid · 비었으면 빈 글자). 한 줄만 청해 답 머리의 ``toplevelentries`` 를 읽는다 —
        상자의 메일을 다 받지 않고 그 상자가 바뀌었나를 가르는 쪽이 쓴다. 그 칸이 없거나 수가 아니면 ``MailboxError``."""
        root = self._view(name_or_unid, 1, 1)
        try:
            total = int(root.get("toplevelentries", ""))
        except ValueError as exc:
            raise MailboxError(f"목록 머리에 전체 줄 수(toplevelentries)가 없다: {name_or_unid}") from exc
        first = root.find("viewentry")
        return total, (first.get("unid", "").upper() if first is not None else "")

    def list_sent_mail(self, count: int = 30, start: int = 1) -> list[Entry]:
        """보낸편지함을 받은편지함과 같은 ``Entry`` 꼴로 — 줄의 ``folder`` 는 ``SENT_FOLDER``, ``sender`` 는 그 보기의 수신인 열
        (받는 사람)이다. 메일 한 통을 unid 로 찾아 읽는 쪽이 쓴다 — 받는 사람을 갈라 보려면 ``list_sent``."""
        root = self._view(SENT_VIEW, count, start)
        return [_entry(e, folder=SENT_FOLDER) for e in root.iter("viewentry")]

    def list_trash(self, count: int = 30, start: int = 1) -> list[Entry]:
        """휴지통(``XML_Trash``)을 ``count`` 통 — 줄의 ``folder`` 는 ``TRASH_FOLDER`` 다. 열은 받은편지함과 같은 꼴이다(제목 · 보낸 분)."""
        root = self._view(TRASH_VIEW, count, start)
        entries = [_entry(e, folder=TRASH_FOLDER) for e in root.iter("viewentry")]
        log.info("휴지통 목록: %d통", len(entries))
        return entries

    def list_drafts(self, count: int = 30, start: int = 1) -> list[Entry] | None:
        """임시보관함을 새것부터 ``count`` 통 — 줄의 ``folder`` 는 ``(Drafts)`` 다. 보기가 이 메일함에 없으면 None.

        보낸 사람 열은 쓰는 사람 자신이다(받은편지함과 같은 꼴). 받는 꼴 · 첨부 열은 그 보기가 안 든다.
        """
        unid = self.view_unid(DRAFT_VIEW_TITLE)
        if unid is None:
            log.warning("임시보관함 보기가 이 메일함에 없다")
            return None
        root = self._view(unid, count, start)
        entries = [_entry(e, folder=DRAFTS_FOLDER) for e in root.iter("viewentry")]
        log.info("임시보관함 목록: %d통", len(entries))
        return entries

    def list_all(self, count: int = 30, start: int = 1) -> list[Marks] | None:
        """모든편지함을 정렬 없이 ``count`` 줄 — 그 꼴이 날짜 내림차순이다. 받는 꼴 · 중요도 · 보낸 분 · 읽음 열을 낸다. 보기가 이
        메일함에 없으면 None."""
        unid = self.view_unid(ALL_VIEW_TITLE)
        if unid is None:
            log.warning("모든편지함 보기가 이 메일함에 없다 — 폴더 메일의 받는 꼴 · 중요도 · 보낸 분 주소 없이 돈다")
            return None
        root = self._view(unid, count, start)
        marks = [Marks(unid=e.get("unid", ""), date=_column(e, COLUMN_DATE), date_sort=_column(e, COLUMN_DATE_SORT),
                       role=_column(e, COLUMN_ROLE).upper(), importance=_column(e, COLUMN_IMPORTANCE),
                       sender=parse_sender(_column(e, COLUMN_FROM)), read_mark=_column(e, COLUMN_READ))
                 for e in root.iter("viewentry")]
        log.info("모든편지함: %d줄", len(marks))
        return marks

    def recipient_lists(self, count: int) -> dict[str, tuple[Recipient, ...]] | None:
        """받는 사람 목록 보기를 날짜 내림차순으로 한 장(``count`` 줄) 받아 unid → 받는 사람 목록을 낸다.

        보기가 이 메일함에 없으면 None — 부르는 쪽은 목록 없이 돈다. 받은 것 · 보낸 것이 섞여 오고 둘 다 낸다.
        """
        unid = self.view_unid(RECIPIENT_VIEW_TITLE)
        if unid is None:
            log.warning("받는 사람 목록 보기가 이 메일함에 없다 — 목록 없이 돈다")
            return None
        root = self._view(unid, count, 1, descending=True)
        lists = {e.get("unid", ""): parse_people(_column(e, VIEW_COLUMN_TO)) for e in root.iter("viewentry")}
        log.info("받는 사람 목록: %d줄", len(lists))
        return lists
