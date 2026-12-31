"""메일함을 실제로 바꾸고 됐나를 다시 본다 — 읽음 표시, 폴더 만들기 · 지우기, 옮기기, 휴지통으로 보내기와 되살리기가 여기 있으며, 메일 · 하위 폴더가 들었거나 규칙이 가리키는 폴더는 안 지우고, 서버가 됐다고 해도 옮긴 자리에 없으면 못 했다고 한다.
사람이 그 메일 · 폴더를 고른 뒤에만 부른다 — 묻고 확인받는 것은 `pair_*.py` 와 `SKILL.md` 다. 폴더 나무 읽기는 읽기 길이다."""

from __future__ import annotations

import json
import re
import secrets
import urllib.parse
import urllib.request

import ep_session  # 형제 스킬 ep-login — 그 자리는 inbox 가 sys.path 에 넣었다
from inbox import (_check_folder_name, _HEX32, _json_cell, _unid, ChangeRefused, Entry, Folder, FOLDER_NODE, FOLDER_SAVE_AGENT,
                   FOLDER_TREE_VIEW, FolderNode, Found, INBOX_NODE, INBOX_VIEW, json_answer, log, MailboxConfigError, MailboxError,
                   MOVE_FORM, Pages, TOP_PARENT, TRASH_AGENT, TRASH_SEND_AGENT, TRASH_VIEW, TREE_COLUMN_NODE, TREE_COLUMN_PARENT,
                   TREE_COLUMN_PATH, VIEW_PAGE_MOST, FOLDER_SEPARATOR)


class Changes:
    """읽음 · 폴더 · 휴지통을 바꾸는 손(``inbox.Mailbox`` 가 섞는다)."""

    def mark_read(self, mail: Entry | str) -> None:
        """⚠ 메일함을 바꾼다 — 그 메일 하나를 읽음으로. 읽기 길은 이 손을 부르지 않는다.

        폴더에만 있는 메일에 먹는지는 안 쟀다. 끊긴 세션이면 ``SessionExpired``(반영되지 않았다).
        """
        self._send_change(f"{self.db_path}/{INBOX_VIEW}/{_unid(mail)}?OpenDocument")

    def mark_unread(self, mail: Entry | str) -> None:
        """⚠ 메일함을 바꾼다 — 그 메일 하나를 안 읽음으로(읽음의 되돌리기). 부르는 자리는 ``mark_read`` 와 같다."""
        self._send_change(f"{self.db_path}/ag_read_cancel?OpenAgent&docid={_unid(mail)}&imapuser=0")

    def _send_change(self, path: str) -> None:
        """메일함을 바꾸는 주소를 부른다 — 위 두 손의 꼴만 받는다. 끊긴 세션의 로그인 페이지는 ``SessionExpired``."""
        db = re.escape(self.db_path)
        if not (re.fullmatch(rf"{db}/{INBOX_VIEW}/{_HEX32}\?OpenDocument", path)
                or re.fullmatch(rf"{db}/ag_read_cancel\?OpenAgent&docid={_HEX32}&imapuser=0", path)):
            raise ChangeRefused(f"메일함을 바꾸는 손 둘의 꼴이 아니다: {path}")
        self._write(self.server + path, "메일함을 바꾸는 요청")
        log.info("메일함을 바꿨다: %s", "읽음으로" if path.endswith("?OpenDocument") else "안 읽음으로")

    def folder_tree(self) -> list[FolderNode]:
        """폴더 나무 — 쓰는 사람이 지은 폴더마다 열쇠 · 경로 · 부모. 바꾸는 손이 이 열쇠를 쓴다. 읽음 표시를 안 바꾼다.

        같은 보기가 이전메일함 쪽 짝도 들어, 지운 폴더가 짝이 남은 동안 여기 남을 수 있다 — 지금 있는 폴더는 ``folders`` 가 든다.
        """
        body, kind = self._get(f"/{FOLDER_TREE_VIEW}?ReadViewEntries&outputformat=json&count=-1")
        text = ep_session.body_text(body, kind)
        answer = json_answer(text, "폴더 나무", "폴더 나무 JSON 을 못 읽었다")
        nodes = []
        for row in (answer.get("viewentry") or []) if isinstance(answer, dict) else []:
            cols = {c.get("@name"): _json_cell(c) for c in row.get("entrydata") or [] if isinstance(c, dict)}
            node = cols.get(TREE_COLUMN_NODE, "")
            if FOLDER_NODE.match(node) and cols.get(TREE_COLUMN_PATH):
                nodes.append(FolderNode(node=node, path=cols[TREE_COLUMN_PATH], parent=cols.get(TREE_COLUMN_PARENT, "")))
        log.info("폴더 나무: %d마디", len(nodes))
        return nodes

    def folder_node(self, path: str, *, node: str = "") -> FolderNode | None:
        """경로가 같은 폴더의 마디 — 지금 있는 폴더(``folders``)만. 없으면 None.

        나무는 지운 폴더의 이전메일함 짝을 같은 경로로 들 수 있어, 그 경로의 줄이 둘 넘으면 고르지 않고 ``MailboxError`` 다 —
        짝을 고르면 서버는 OK 를 내고 아무것도 안 한다. ``node`` 를 주면(방금 지은 열쇠) 그 줄만 본다.
        """
        if path not in {f.path for f in self._fresh_folders()}:
            return None
        rows = [n for n in self.folder_tree() if n.path == path and (not node or n.node == node)]
        if len(rows) > 1:
            raise MailboxError(f"폴더 나무에 같은 경로가 {len(rows)} 줄이다(지운 폴더의 짝일 수 있다) — 웹메일에서 고른다: {path!r}")
        return rows[0] if rows else None

    def create_folder(self, name: str, parent: str = "") -> FolderNode:
        """⚠ 메일함을 바꾼다 — 폴더 하나를 만든다. ``parent`` 는 부모 폴더의 경로(비면 맨 위)다. 만든 폴더의 마디를 낸다.

        이름은 웹메일 화면과 같은 글자를 막고, 같은 자리에 같은 이름이 있으면 만들지 않는다(``MailboxConfigError``). 서버의 ``OK`` 를
        믿지 않고 보기로 다시 봐서 안 섰으면 ``MailboxError``.
        """
        name = name.strip()
        _check_folder_name(name)
        path = f"{parent}{FOLDER_SEPARATOR}{name}" if parent else name
        if any(f.path.casefold() == path.casefold() for f in self._fresh_folders()):
            raise MailboxConfigError(f"같은 폴더가 이미 있다: {path!r}")
        if parent:
            up = self.folder_node(parent)
            if up is None:
                raise MailboxConfigError(f"부모 폴더가 없다: {parent!r}")
            parent_node = up.node
        else:
            parent_node = TOP_PARENT
        node = f"newNode{secrets.randbelow(10 ** 8)}"
        query = urllib.parse.urlencode({"ulan": "kor", "act": "create", "fid": "", "fname": name, "fcode": "",
                                        "pfname": "", "pfcode": parent_node, "nodeid": node}, quote_via=urllib.parse.quote)
        self._send_folder_or_trash(f"{self.db_path}/{FOLDER_SAVE_AGENT}?OpenAgent&{query}", "폴더를 만들었다")
        made = self.folder_node(path, node=node)
        if made is None:
            raise MailboxError(f"폴더 만들기 요청은 OK 였는데 다시 보니 안 섰다: {path!r}")
        return made

    def move_mails(self, unids, to: str) -> None:
        """⚠ 메일함을 바꾼다 — 메일들을 폴더 ``to``(경로)로, ``to`` 가 빈 글자면 받은편지함으로 옮긴다. 읽음 표시는 그대로다.

        서버는 못 옮겨도 ``OK`` 를 내서 옮긴 뒤 받는 자리의 보기로 다시 본다 — 안 든 메일이 있으면 ``MailboxError``.
        """
        ids = [_unid(u) for u in unids]
        if not ids:
            raise MailboxConfigError("옮길 메일이 없다")
        if to:
            node = self.folder_node(to)
            if node is None:
                raise MailboxConfigError(f"그런 폴더가 없다: {to!r}")
            target = node.node
        else:
            target = INBOX_NODE
        form = {"__Click": "0", "Action": "mailmove_action", "nodeUNID": target, "folderName": "",
                "UNIDs": ",".join(ids), "ParaView": "", "imapuser": "", "owner": ""}
        self._send_folder_or_trash(f"{self.db_path}/{MOVE_FORM}?OpenForm", "메일을 옮겼다", form=form)
        landed = self._landed(to, ids)
        missing = [u for u in ids if u.upper() not in landed]
        if missing:
            raise MailboxError(f"옮기기 요청은 OK 였는데 {len(missing)}/{len(ids)} 통이 {to or '받은편지함'}에 없다")

    def delete_folder(self, path: str) -> None:
        """⚠ 메일함을 바꾼다 — 빈 폴더 하나를 지운다. 메일이나 하위 폴더가 든 폴더는 지우지 않는다(``MailboxConfigError``) —
        메일이 든 채 지우면 그 메일이 휴지통으로 간다. 지워도 되나를 먼저 보고(``_deletable``) 이전메일함 쪽 짝까지 두 번 보내
        (``_send_delete``) 나무에서도 지운 뒤 다시 본다(``_refuse_left``)."""
        node = self._deletable(path)
        self._send_delete(node)
        self._refuse_left(path)

    def _deletable(self, path: str) -> FolderNode:
        """지울 폴더의 나무 마디 — 없거나 하위 폴더 · 메일이 들었거나 규칙이 그 폴더로 옮기면 ``MailboxConfigError``(아무것도 안 보냈다)."""
        node = self.folder_node(path)
        if node is None:
            raise MailboxConfigError(f"그런 폴더가 없다: {path!r}")
        current = self.folders()   # folder_node 가 방금 새로 받은 목록이다 — 다시 받지 않는다
        if any(f.path.startswith(path + FOLDER_SEPARATOR) for f in current):
            raise MailboxConfigError(f"하위 폴더가 든 폴더라 지우지 않는다: {path!r}")
        folder = next(f for f in current if f.path == path)
        if self._view(folder.unid, 1, 1).find("viewentry") is not None:
            raise MailboxConfigError(f"메일이 든 폴더라 지우지 않는다 — 먼저 옮긴다(든 채 지우면 휴지통으로 간다): {path!r}")
        pointing = [r for r in self.rules() if r.action == "move_folder" and r.folder == path]
        if pointing:
            raise MailboxConfigError(f"규칙 {len(pointing)}개가 이 폴더로 메일을 옮긴다 — 그 규칙을 먼저 고치거나 지운다"
                                     f"(없는 폴더를 가리킨 규칙이 새 메일을 어떻게 하나는 안 쟀다): {path!r}")
        return node

    def _send_delete(self, node: FolderNode) -> None:
        """⚠ 메일함을 바꾼다 — 폴더 지우기를 메일함 쪽 · 이전메일함 쪽 짝에 차례로 보낸다(웹메일 화면의 [삭제]와 같은 두 요청)."""
        for side, both in (("mail", ""), ("archive", "Y")):
            query = urllib.parse.urlencode({"ulan": "kor", "act": "delete_action", "nodeid": node.node, "imapuser": "",
                                            "power": "", "afdelete": both, "nodefrom": side})
            self._send_folder_or_trash(f"{self.db_path}/{FOLDER_SAVE_AGENT}?OpenAgent&{query}", "폴더를 지웠다")

    def _refuse_left(self, path: str) -> None:
        """지운 폴더가 새로 받은 목록에 아직 있으면 ``MailboxError`` — 서버의 OK 만으로는 지웠다고 안 한다."""
        if any(f.path == path for f in self._fresh_folders()):
            raise MailboxError(f"폴더 지우기 요청은 OK 였는데 다시 보니 남았다: {path!r}")

    def trash_mails(self, unids) -> None:
        """⚠ 메일함을 바꾼다 — 메일들을 휴지통으로 보낸다(웹메일 목록의 [삭제]). 받은편지함 · 폴더 · 보낸편지함 · 임시보관함 어디의
        메일이든 같고 읽음 표시는 그대로다. 영구삭제는 하지 않는다 — 되살리기는 ``restore_mails``.

        서버의 답이 비어 증거가 못 되므로 보낸 뒤 휴지통 보기로 다시 본다 — 안 든 메일이 있으면 ``MailboxError``.
        """
        ids = [_unid(u) for u in unids]
        if not ids:
            raise MailboxConfigError("휴지통으로 보낼 메일이 없다")
        self._send_folder_or_trash(f"{self.db_path}/{TRASH_SEND_AGENT}?OpenAgent&docid={','.join(ids)}"
                          "&folderkey=&type=&paraview=&imapuser=&owner=", "메일을 휴지통으로 보냈다", ok=None)
        landed = self._in_trash(ids)
        missing = [u for u in ids if u.upper() not in landed]
        if missing:
            raise MailboxError(f"휴지통으로 보내는 요청은 받았는데 {len(missing)}/{len(ids)} 통이 휴지통에 없다")

    def _in_trash(self, ids: list[str]) -> set[str]:
        """휴지통 보기에 든 ``ids`` — 다 찾거나 보기가 끝날 때까지 ``VIEW_PAGE_MOST`` 줄씩(``Pages``)."""
        want, found = {u.upper() for u in ids}, set()
        def unids(count: int, start: int) -> list[str]:
            return [e.get("unid", "").upper() for e in self._view(TRASH_VIEW, count, start).iter("viewentry")]
        for rows in Pages(unids, 1, lambda seen: VIEW_PAGE_MOST if want - found else 0, first=lambda unid: unid):
            found.update(want & set(rows))
        return found

    def restore_from_trash(self, mail: Entry | Found | str) -> None:
        """⚠ 메일함을 바꾼다 — 휴지통의 메일 하나를 되살린다(받은 메일은 받은편지함으로). 답이 ``result`` 참이 아니면 ``MailboxError``."""
        unid = _unid(mail.unid if isinstance(mail, Found) else mail)
        data = self._send_folder_or_trash(f"{self.db_path}/{TRASH_AGENT}?OpenAgent&docid={unid}&imapuser=&owner=&type=recovery",
                                 "휴지통에서 되살렸다", ok=None)
        try:
            answer = json.loads(data)
        except json.JSONDecodeError as exc:
            raise MailboxError(f"되살리기 답이 JSON 이 아니다: {data[:80]!r}") from exc
        if not (isinstance(answer, dict) and answer.get("result") is True):
            raise MailboxError(f"되살리기가 서지 않았다: {data[:80]!r}")

    def restore_mails(self, unids) -> list[str]:
        """⚠ 메일함을 바꾼다 — 휴지통의 메일들을 한 통씩 ``restore_from_trash`` 로 되살린다. 받은 메일은 받은편지함으로 읽음 표시
        그대로 돌아온다.

        되살린 뒤 휴지통 보기로 다시 봐서 남은 메일이 있으면 ``MailboxError``, 도중에 지면 몇 통을 되살린 뒤 멎었나를 같은 갈래의
        오류로 낸다. 내는 것 — 휴지통에서는 빠졌는데 받은편지함에 안 든 unid(되살린 자리를 모르는 메일).
        """
        ids = [_unid(u) for u in unids]
        if not ids:
            raise MailboxConfigError("되살릴 메일이 없다")
        for done, u in enumerate(ids):
            try:
                self.restore_from_trash(u)
            except MailboxError as exc:
                raise type(exc)(f"{done}/{len(ids)} 통을 되살린 뒤 멎었다 — {exc}") from exc
        left = self._in_trash(ids)
        if left:
            raise MailboxError(f"되살리기 요청은 받았는데 {len(left)}/{len(ids)} 통이 아직 휴지통에 있다")
        home = self._landed("", ids)
        return [u for u in ids if u.upper() not in home]

    def _fresh_folders(self) -> list[Folder]:
        """보기 목록을 새로 받아 지금의 폴더 — 바꾸는 손 앞뒤에는 받아 둔 목록이 낡는다."""
        self._collections = None
        return self.folders()

    def _landed(self, to: str, ids: list[str]) -> set[str]:
        """옮긴 자리(폴더 경로 · 빈 글자는 받은편지함)에 든 ``ids`` — 옛 메일은 새것 창 밖에 서므로 다 찾거나 보기가 끝날 때까지
        ``VIEW_PAGE_MOST`` 줄씩 받는다. 서버가 start 를 안 따라 같은 쪽을 다시 주면 거기서 멈춘다."""
        folder = next((f for f in self._fresh_folders() if f.path == to), None) if to else None
        if to and folder is None:
            return set()
        want, found = {u.upper() for u in ids}, set()
        def fetch(count: int, start: int) -> list:
            return self.list(count=count, start=start) if not to else self.list_folder(folder, count=count, start=start)
        for rows in Pages(fetch, 1, lambda seen: VIEW_PAGE_MOST if want - found else 0):
            found.update(want & {e.unid.upper() for e in rows})
        return found

    def _send_folder_or_trash(self, path: str, done: str, *, form: dict | None = None, ok: str | None = "ok") -> str:
        """폴더 · 휴지통의 바꾸는 주소를 부른다 — 위 손들의 꼴만 받는다. 답 글자를 낸다. ``ok`` 가 있으면 답이 그 낱말이어야 한다."""
        db = re.escape(self.db_path)
        if not (re.fullmatch(rf"{db}/{FOLDER_SAVE_AGENT}\?OpenAgent&ulan=kor&act=(create|delete_action)&[\w%.=&-]+", path)
                or (form is not None and path == f"{self.db_path}/{MOVE_FORM}?OpenForm")
                or re.fullmatch(rf"{db}/{TRASH_AGENT}\?OpenAgent&docid={_HEX32}&imapuser=&owner=&type=recovery", path)
                or re.fullmatch(rf"{db}/{TRASH_SEND_AGENT}\?OpenAgent&docid={_HEX32}(,{_HEX32})*"
                                "&folderkey=&type=&paraview=&imapuser=&owner=", path)):
            raise ChangeRefused(f"폴더를 바꾸는 손의 꼴이 아니다: {path}")
        body = urllib.parse.urlencode(form).encode() if form is not None else None
        request = urllib.request.Request(self.server + path, data=body, method="POST" if form is not None else "GET")
        if body is not None:
            request.add_header("Content-Type", "application/x-www-form-urlencoded; charset=UTF-8")
        text = self._write(request, "메일함을 바꾸는 요청")
        if ok is not None and text.strip().lower() != ok:
            raise MailboxError(f"메일함이 바꾸기를 안 받았다: {text.strip()[:80]!r}")
        log.info("메일함을 바꿨다: %s", done)
        return text.strip()
