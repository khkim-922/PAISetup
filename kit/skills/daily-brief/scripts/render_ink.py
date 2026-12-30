"""보고 창의 줄 안에서 메일 링크 · 사람 · 회의실 · 굵게 · 둥근 표지가 어떤 겉으로 서나를 정한다 — 이름에 올리면 주소가 보이고, 메일함 주소를 모르면 메일은 링크 없이 글만 서며, 지으며 찾은 경고거리도 모아 둔다. 메일 한 장은 겉만
`mail_look.MailSkin` 으로 갈아 쓴다. `Ink` 는 지으며 센 것과 모델이 고칠 것도 든다. 파일 · 망에 닿지 않는다."""

from __future__ import annotations

import html
from dataclasses import dataclass, field

from areas import Areas
from brief_inline import no_numbers
from folk import Known
from render_base import inline_walk, mail_url


@dataclass
class Ink:
    """줄 안을 짓는 손 — 메일함 주소를 들고, 지은 링크 · 링크로 못 지은 메일을 센다. 보고를 읽는 손들이 센 것과 모델이 고칠 것도 여기 모인다."""
    mailbox: str | None
    links: int = 0
    unlinked: int = 0
    bad_refs: int = 0
    bad_approvals: int = 0          # 결재 문서 id 의 꼴이 아닌 approval: 표시
    keyed: set = field(default_factory=set)         # 단추를 단 일 열쇠 — 창의 표시는 열쇠마다 하나라 한 열쇠에 단추는 한 벌이다
    letter_gaps: list = field(default_factory=list)   # 메일의 글에서 모델이 메울 것(`letter_gaps`)
    bad_tasks: list = field(default_factory=list)   # 꼴이 틀린 맡길 일의 칸 — 그 글 그대로(끝 줄 앞에서 경고한다)
    tasks: int = 0                                  # 눌러 맡기실 일의 수
    top_id: str | None = None                       # 부탁 칸에 미리 세울 「대화로 할 일」의 번호
    ready: str = ""                                 # 부탁을 여는 앱(`asks.opener` — claude · copilot) — 없으면 빈 글이고 「대화로 열기」를 안 세운다
    openers: dict = field(default_factory=dict)     # 창에서 앱을 고르는 PC 의 {고르신 갈래: 부탁을 여는 앱}(`asks.openers`) — 고를 것이 없으면 빈 것
    tops: int = 0                                   # 추천 표가 붙은 「대화로 할 일」의 수 — 둘 넘으면 아무것도 안 올리고 경고한다
    meetings: bool = True                           # 회의의 카드에 「회의 한 장」을 세우나 — 맡을 앱이 자료를 못 읽는 PC 면 거짓이다(`app_choice.can_review`)
    no_day: bool = False                            # 제목 밑에 「시간표:」 줄이 없다 — 끝 줄 앞에서 경고한다
    bad_slots: list = field(default_factory=list)   # 꼴이 틀린 「시간표:」 칸과 제목 밑의 날 줄 — 쓴 그대로(끝 줄 앞에서 경고한다)
    bad_sheets: list = field(default_factory=list)  # 꼴이 틀린 카드 한 장의 줄(경위 · 표 따위) — 쓴 그대로(끝 줄 앞에서 경고한다)
    folk: Known = field(default_factory=Known)      # 주소록이 적은 분들 — 사용자 폴더에서 창을 띄우는 손이 읽어 준다(`folk.read`)
    named: dict = field(default_factory=dict)       # 이 보고가 링크로 단 분들의 이름 → 그분(`frame_people.named_people`)
    areas: Areas = field(default_factory=Areas)     # 업무 파일이 가른 업무의 갈래(`areas.read`)
    skin: type | None = None                        # 줄 안의 겉 — 안 주면 창의 겉(`WindowSkin`)
    lost_ties: list = field(default_factory=list)  # 「걸린 약속」에 적었는데 보고에 없는 이름 — 끝 줄 앞에서 경고한다
    no_wait: list = field(default_factory=list)  # 기한이 있는데 누구 차례인지 안 적힌 카드의 이름
    no_work: list = field(default_factory=list)  # 메일이 여럿인데 어느 메일의 일인지 안 적힌 카드의 이름
    bad_people: list = field(default_factory=list)  # 꼴이 틀린 사람 칸 — 「이름: 값」 그대로(끝 줄 앞에서 경고한다)

    def mail(self, label_html: str, unid: str) -> str:
        """메일 링크 하나 — 메일함 주소가 있으면 웹메일에서 그 메일을 여는 링크(링크 수를 센다), 없으면 글만(못 이은 수를 센다)."""
        unid = unid.upper()
        if self.mailbox is None:
            self.unlinked += 1
            return label_html
        self.links += 1
        href = html.escape(mail_url(self.mailbox, unid), quote=True)
        return f'<a href="{href}" data-mail="{unid}" target="_blank" rel="noopener noreferrer">{label_html}</a>'

    def inline(self, text: str, links: bool = True) -> str:
        """줄 안 — 받은 겉(`skin`)으로. `links` 가 거짓이면 링크 · 표 없이 글만 짓는다(링크 글 속 · 목록의 이름)."""
        return inline_walk(no_numbers(text), (self.skin or WindowSkin)(self, links))


class WindowSkin:
    """창의 겉 — 사람 · 회의실은 이름이 서고 주소 · id 는 올리면 보이는 표, 표지는 둥근 표, 굵게는 <strong>. `links` 가 거짓이면 사람 · 회의실도 글만이다."""

    def __init__(self, ink: Ink, links: bool = True):
        self.ink, self.links = ink, links

    def inside(self) -> WindowSkin:
        """링크 글 속에 쓸 겉 — 같은 창의 겉에서 링크 · 사람 · 회의실의 겉을 뺀 것."""
        return type(self)(self.ink, False)

    def code(self, words: str) -> str:
        """고정 글자 — <code> 로."""
        return f"<code>{html.escape(words, quote=True)}</code>"

    def person(self, inner: str, addr: str) -> str:
        """사람 — 이름에 주소를 올리면 보이는 표로, 링크 없는 판이면 이름만."""
        return f'<span class="person" title="{html.escape(addr, quote=True)}">{inner}</span>' if self.links else inner

    def room(self, inner: str, rid: str) -> str:
        """회의실 — 이름에 id 를 올리면 보이는 표로, 링크 없는 판이면 이름만."""
        return f'<span class="room" title="{html.escape(rid, quote=True)}">{inner}</span>' if self.links else inner

    def pill(self, words: str, over: bool) -> str:
        """표지 — 둥근 표로(`over` 면 넘친 표)."""
        return f'<span class="{"pill over" if over else "pill"}">{html.escape(words, quote=True)}</span>'

    def bold(self, inner: str) -> str:
        """굵게 — <strong> 으로."""
        return f"<strong>{inner}</strong>"


def attr(**kv: str | None) -> str:
    """`data-…` 속성 — 값이 None 이면 뺀다. 이름의 「_」는 「-」로."""
    return "".join(f' data-{k.replace("_", "-")}="{html.escape(v, quote=True)}"' for k, v in kv.items() if v is not None)


SHOW_IN, SHOW_OUT = "in", "out"                    # 일정에 들어 있을 때 · 없을 때만 보이는 것


def appt(key: str, show: str = "") -> str:
    """넣고 뺄 수 있는 약속의 표지 — 넣은 기록의 열쇠와, 일정에 들었을 때(`SHOW_IN`)나 없을 때(`SHOW_OUT`)만 보이는 것이면 그 때. 열쇠가 없으면 빈 글."""
    return attr(appt=key, show=show or None) if key else ""
