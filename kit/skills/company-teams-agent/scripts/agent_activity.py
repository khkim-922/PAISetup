"""보낼 글 하나를 봇 서버가 받는 꼴(activity)로 짓는다 — 본문은 사람의 이름으로 보낼 때와 같은 HTML 이고, 언급과 답장 상자만 에이전트의 꼴로 바꾼다. 망은 안 쓰고, 여는 파일은 받은 그림뿐이다.

부르는 꼴::

    made = activity_of(body, links, original, ids, pictures)     # ``pictures`` 는 글에 넣을 그림의 (자리, 이름, 꼴) · ``body`` 는 ``teams_body.Body``, ``original`` 은 답장을 걸 글(없으면 None), ``ids`` 는 회사 계정 id → 봇 서버의 id

봇 서버는 답장을 따로 안 받는다 — 앱이 답장을 적는 상자(``schema.skype.com/Reply``)를 글 머리에 넣으면 답장으로 선다. 봇 서버의 id 를 모르는 사람은 이름만 적힌다.
"""

from __future__ import annotations

import base64
import html
import re

import teams_body as B
import teams_cache as T
import teams_send as D

PREVIEW_CHARS = 200
AT = re.compile(r'<at id="(\d+)">(.*?)</at>')
CLOSED = (("<br>", "<br/>"), ("<hr>", "<hr/>"), ("&nbsp;", "&#160;"))      # ``xml`` 꼴의 글이라 안 닫은 표지와 HTML 만의 이름을 안 둔다


def _box(original: T.Message) -> str:
    who = f' itemid="8:orgid:{original.by}"' if original.by else ""
    said = " ".join(original.text.split())[:PREVIEW_CHARS]
    return (f'<blockquote itemscope="" itemtype="http://schema.skype.com/Reply" itemid="{original.id}"><strong itemprop="mri"{who}>{html.escape(original.sender)}</strong>'
            f'<span itemprop="time" itemid="{original.id}"></span><p itemprop="preview">{html.escape(said)}</p></blockquote>')


def activity_of(body: B.Body, links, original: T.Message | None, ids: dict[str, str], pictures=()) -> dict:
    entities: list[dict] = []

    def named(m: re.Match) -> str:
        user = body.mentions[int(m[1])]["mentioned"]["user"]
        if user["id"].lower() not in ids:
            return m[2]
        said = f"<at>{m[2]}</at>"
        entities.append({"type": "mention", "text": said, "mentioned": {"id": ids[user["id"].lower()], "name": user["displayName"]}})
        return said

    text = AT.sub(named, D.message_of(body, links)["body"]["content"])
    for opened, closed in CLOSED:
        text = text.replace(opened, closed)
    return {"type": "message", "textFormat": "xml", "text": (_box(original) if original else "") + text, **({"entities": entities} if entities else {}),
            **({"attachments": [{"contentType": kind, "name": name, "contentUrl": f"data:{kind};base64,{base64.b64encode(path.read_bytes()).decode()}"} for path, name, kind in pictures]} if pictures else {})}
