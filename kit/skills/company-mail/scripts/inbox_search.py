"""웹메일 검색 창과 같은 검색에 한 칸(제목 · 본문 · 첨부 이름) · 한 범위씩 묻는다 — 낱말은 고른 글자 그대로 맞고, 여러 칸을 합치고 보낸 분 · 날짜로 거르고 색인에 아직 안 든 새 메일을 더하는 것은 `search_word` 가 한다. 읽기 길이다."""

from __future__ import annotations

import urllib.parse

import ep_session  # 형제 스킬 ep-login — 그 자리는 inbox 가 sys.path 에 넣었다
from inbox import (_found, Found, is_unid, json_answer, log, MailboxConfigError, MailboxError, SEARCH_AGENT, SEARCH_FIELDS,
                   SEARCH_PAGE_MOST, SEARCH_SCOPES, SEARCH_SLOTS)


class Search:
    """검색의 손(``inbox.Mailbox`` 가 섞는다)."""

    def search(self, words: str, *, scope: str = "all", field: str = "subject",
               count: int = 30, page: int = 1) -> tuple[int, list[Found]]:
        """웹메일 검색 창과 같은 검색 — ``field``(제목 · 본문 · 첨부 이름) 한 칸에 ``words`` 가 든 메일. 내는 것 — (서버가 센
        모두 건수, 이 쪽의 줄). 읽음 표시를 안 바꾼다.

        한 번에 한 칸이다 — 검색 손은 칸을 여럿 주면 그 칸을 다 든 메일만 낸다. 여러 칸 · 여러 범위를 합치는 일은
        부르는 쪽이 unid 로 한다. ``scope`` 는 ``SEARCH_SCOPES`` 의 하나 — ``all`` 은 임시보관함을 안 든다. 줄은 새것부터다.
        """
        if scope not in SEARCH_SCOPES:
            raise MailboxConfigError(f"검색 범위가 아니다: {scope!r} — {', '.join(SEARCH_SCOPES)}")
        if field not in SEARCH_FIELDS:
            raise MailboxConfigError(f"검색 칸이 아니다: {field!r} — {', '.join(SEARCH_FIELDS)}")
        if not words.strip():
            raise MailboxConfigError("검색어가 비었다")
        count = max(1, min(int(count), SEARCH_PAGE_MOST))
        query = {"page": str(max(1, int(page))), "count": str(count), "mbox": scope, "stype": "chatbot",
                 SEARCH_SLOTS[field]: words.strip()}
        body, kind = self._get(f"/{SEARCH_AGENT}?open&" + urllib.parse.urlencode(query, quote_via=urllib.parse.quote))
        text = ep_session.body_text(body, kind)
        if not text.strip():
            return 0, []    # 검색 손은 받은 칸이 없거나 맞는 꼴이 아니면 빈 답을 준다
        answer = json_answer(text, "검색", "검색 답 JSON 을 못 읽었다")
        rows = answer.get("data") if isinstance(answer, dict) else None
        if not isinstance(rows, list):
            raise MailboxError("검색 답에 목록이 없다")
        found = [_found(r) for r in rows if isinstance(r, dict) and is_unid(str(r.get("unid") or ""))]
        total = int(answer.get("total") or 0) if str(answer.get("total") or "0").isdigit() else len(found)
        log.info("검색: 범위 %s · 모두 %d건 · 이 쪽 %d줄", scope, total, len(found))
        return total, found
