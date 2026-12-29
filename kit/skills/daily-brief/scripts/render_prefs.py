"""「보고 맞추기」 장(기능 스위치 · 호칭과 윗분 · 업무의 묶음 · 보고 시각 · 이메일 보고와 그 차례 · 문서함 읽기 · Copilot 으로 하기 · 빼고 미룬 것)과 「비서에게 부탁하기」 칸을 그리고 거기 서는 설명 글을 든다 — 고르신 것을 적지는 않는다.
고르는 칸은 다 숨은 채 지어지고, 누름을 남길 수 있는 창에서만 창의 스크립트가 꺼낸다. 파일 · 망에 닿지 않는다."""

from __future__ import annotations

import html
import json

import clock as T
import prefs_file as P
from brief_const import ASK_NO_VSCODE, CLI_CLAUDE, CLI_COPILOT, COPILOT_APP, CUT_SCREENS
from brief_tasks import TOP_MARK
from choices import WAYS
from frame_card import links_in, unsourced
from render_base import MAIL_HOLE, MAIL_HREF_ATTR, MAIL_URL, MENU_TITLE, QUIET_TITLE, side_sheet
from render_ink import Ink, attr
from unattended_link import AWAY_TIMEOUT_S

ASK_MAX = 1000                                 # 「비서에게 부탁하기」 칸에 치실 수 있는 글자 수 — 두 번 인코딩한 주소가 Windows 명령 줄 한도의 절반 남짓에 든다
# 부탁 칸의 설명 — 여는 앱마다(`asks.opener`). VS Code 의 Claude Code 와 Copilot 앱은 말을 채워 두기만 하고, Copilot CLI 는 채워 두는 길이 없어 받자마자 시작한다
ASK_HINTS = {CLI_CLAUDE: "누르시면 VS Code 에 새 대화가 열리고 이 말이 입력 칸에 채워집니다 — 아직 보내지 않은 상태라, 확인하시고 Enter 를 누르시면 비서가 시작합니다.",
             COPILOT_APP: "누르시면 Copilot 앱이 열립니다 — 앱이 새 세션을 열지 물으면 Allow 를 누르세요. 이 말이 입력 칸에 채워지고, 확인하신 뒤 보내시면 비서가 시작합니다.",
             CLI_COPILOT: "누르시면 Copilot 이 새 창에서 이 말을 받아 바로 시작합니다 — 이어 하실 말씀은 그 창에서 하시면 됩니다."}
ASK_LABEL = "비서에게 부탁하기"
ASOF_HEAD, KEPT_QUIET, KEPT_LATER, KEPT_NONE = "언제 것인가", "보고에서 빼는 것", "내일 다시 볼 것", "없습니다"
UNQUIET_GO, TIME_DROP, TALK_GO = "다시 넣기", "빼기", "대화로 열기"
ASK_EXAMPLE = "예) 이번 주 일정 정리해 줘"
PREFS_OFF = "이 창에서는 고르실 수 없습니다 — 대화에서 말씀해 주세요."
ASK_SUGGEST_HINTS = {CLI_CLAUDE: ("「{title}」의 일입니다. 그대로 누르시면 이 말로, 치시면 치신 말로 VS Code 에 대화를 열어 입력 칸에 채워 둡니다 — "
                                 "확인하시고 Enter 를 누르시면 비서가 시작합니다."),
                     COPILOT_APP: ("「{title}」의 일입니다. 그대로 누르시면 이 말로, 치시면 치신 말로 Copilot 앱을 엽니다 — 앱이 새 세션을 열지 물으면 "
                                   "Allow 를 누르시고, 채워진 말을 확인하신 뒤 보내시면 비서가 시작합니다."),
                     CLI_COPILOT: "「{title}」의 일입니다. 그대로 누르시면 이 말로, 치시면 치신 말로 Copilot 을 새 창에 띄워 바로 시작합니다."}
TIMES_OFF = "보고 시각을 거시면 켤 수 있습니다"   # 보고가 안 걸린 때 이메일 보고 · 문서함 읽기의 칸에 서는 말 — 창의 스크립트도 이 글을 받는다
TIMES_NONE = "사람 없는 보고가 걸려 있지 않습니다 — 대화에서 「보고 시각 걸어 줘」 하시면 겁니다."   # 안 걸린 보고 시각의 칸 — 누름을 남길 수 있는 창에서는 창의 스크립트가 거는 법으로 바꾼다
TIMES_NOTE = ("시각마다 다음 시각까지 사내 로그인을 기다려 한 번 띄웁니다. 시각을 다 빼시면 그만 띄웁니다. 보고는 쓰시는 앱의 요금제 안에서 짓습니다 — "
              "Copilot 이면 보고 한 번마다 AI 크레딧이 듭니다.")
# 보고 맞추기의 시각 곁 한 줄 — 보고 시각을 건 것이 곧 그 시각의 스스로 로그인이라 고를 거리가 아니라 사실과 그 값으로 말한다
TIMES_LOGIN = (" 보고 앞에 비서가 스스로 사내에 로그인합니다. 평소 Edge 에 로그인이 살아 있으면 빌려 써서 아무것도 안 끊기고, "
               f"없으면 {CUT_SCREENS}이 잠깐 끊겼다가 보고가 끝나면 돌아옵니다.")
KNOWN_TITLE, KNOWN_NONE = "호칭과 윗분", "업무 파악을 한 번 하고 나면 여기서 고치실 수 있습니다 — 첫 보고가 합니다"
KNOWN_NOTE = "비서가 조직도와 결재선에서 찾은 것입니다. 고치시면 그 뒤로는 고치신 것을 씁니다. 비우시면 비서가 다시 찾습니다."
AREAS_TITLE = "업무의 묶음"
AREAS_NOTE = "목록을 묶는 이름입니다. 고치시면 이름이 바뀌고, 있는 이름으로 적으시면 합쳐지고, 비우시면 그 묶음만 빠집니다 — 일은 사라지지 않고 목록 끝에 모입니다."
CUT_WORDS = "뺀 묶음"
FROM_TITLE = "아는 분으로 해 두신 주소"
FROM_NOTE = "이 주소에서 온 첨부는 엽니다. 빼시면 다시 열지 않습니다."
UNREAD_TAIL = "을(를) 지금 읽지 못했습니다 — 아래가 비어 보여도 비어 있는 것이 아닙니다. 잠시 뒤 창을 다시 여시면 보입니다."   # 창의 스크립트도 이 글을 받는다
AWAY_TO = "받는 분 — 본인({address}) · 바꿀 수 없습니다"   # 켰을 때 — 켤 때 주소록에서 받은 본인 주소
AWAY_OFF = "지금 꺼져 있습니다 — 받는 분은 본인뿐입니다(켜시면 주소록에서 본인 주소를 받습니다)"
WAY_NAME = "이메일 보고의 차례"
WAY_NOTE = "오늘 시간표 다음에 고르신 차례의 표가 섭니다. 나머지 두 가지는 그 밑에 접힌 표로 함께 갑니다."
AWAY_NOTE = "정한 시각에 저절로 지은 보고를 본인께만 메일로도 보냅니다. 본문은 일정 요약이고 이 창을 파일로 붙여 드립니다 — 붙은 파일은 보기만 되고, 누르는 것은 이 창에서 하십니다."
ECM_ON = "정한 시각의 보고에서도 문서함 첨부를 엽니다"
ECM_OFF = "정한 시각의 보고는 문서함 첨부를 열지 않고, 그 일에 못 열었다고만 적습니다"
ECM_NOTE = ("정한 시각의 보고가 중요한 일의 문서함 첨부를 열어 요지를 답니다. 여는 동안 문서 창이 잠깐 떴다 닫힙니다. "
            "기밀 · 핵심기술 문서는 열지 않습니다. 대화로 부르신 보고는 늘 엽니다.")
APP_ON = "지금 Copilot 으로 합니다. 바꾸시면 다음 보고 · 다음 누름부터입니다"
APP_OFF = "지금 Claude 로 합니다. 바꾸시면 다음 보고 · 다음 누름부터입니다"
APP_NOTE = "보고 · 맡기신 일 · 부탁과 Teams 에이전트를 어느 앱이 할지입니다. 한쪽 한도가 찼을 때 바꾸세요 — 비서가 스스로 바꾸지는 않습니다."
SWITCH_ON, SWITCH_OFF = "켜짐", "꺼짐"          # 메뉴 머리의 지금 값 — 창의 스크립트도 이 낱말로 고쳐 쓴다
TIMES_NONE_VAL = "안 걸림"
ASOF_TAIL = " 기준입니다 — 그 뒤 대화에서 바꾸신 것은 메일 비서의 Edge 로 연 창에 바로 보입니다"   # 메뉴 끝 한 줄의 꼬리 — 창의 스크립트도 이 글을 받는다


def unread_note(names: list[str]) -> str:
    """못 읽은 파일이 있을 때 「보고 맞추기」 메뉴 끝에 서는 한 줄 — 비어 보이는 칸이 비어 있는 것이 아니라고 말한다. 없으면 빈 글."""
    return " · ".join(names) + UNREAD_TAIL if names else ""


def now_words(iso: str) -> str:
    """「M/D HH:MM」 — 창이 보이는 모습이 언제 것인가."""
    at = T.parse(iso)
    return T.moment_words(at) if at else "이 보고를 지을 때"


def away_to(away: dict) -> str:
    """받는 분의 한 줄 — 켰으면 켤 때 주소록에서 받은 본인 주소. 창에는 고칠 칸이 없다."""
    if away.get("on") and away.get("address"):
        return AWAY_TO.format(address=away["address"])
    return AWAY_OFF


def pref_block(key: str, name: str, value: str, body: str, control: str = "", closed: bool = False) -> str:
    """「보고 맞추기」의 칸 하나 — 이름 · 지금 값(창의 스크립트가 고르신 대로 고쳐 쓴다) · 바로 고르는 칸, 그 밑의 글. 아직 못 고르는 칸(`closed`)은 흐리게 선다."""
    return (f'<section class="pref{" is-closed" if closed else ""}" id="pref-{key}"><h4>{name}</h4><b class="pref-val" id="{key}-val">{html.escape(value)}</b>{control}{body}</section>')


def switch_part(name: str, key: str, on: bool, label: str, now_line: str, note: str, ready: bool) -> str:
    """스위치 칸 하나. 보고가 안 걸렸으면(`ready` 가 거짓) 흐리게 잠겨 서고 무엇을 하시면 켤 수 있나를 말한다 — 그 값은 시각표 파일의 칸이라 적을 자리가 아직 없다."""
    switch = (f'<button type="button" class="switch" id="{key}-switch" role="switch" aria-checked="{"true" if on else "false"}" '
              f'aria-label="{html.escape(label, quote=True)}" hidden{"" if ready else " disabled"}><span class="knob"></span></button>')
    now = f'<p id="{key}-to">{html.escape(now_line if ready else TIMES_OFF)}</p>'
    return pref_block(key, name, SWITCH_ON if on else SWITCH_OFF,
                      now + (f'<p class="note">{html.escape(note)}</p>' if note else "") + f'<p class="said" id="{key}-said" aria-live="polite"></p>', switch, not ready)


def way_part(way: str) -> str:
    """이메일 보고의 차례를 고르는 칸 — 셋 가운데 하나(`choices.WAYS`). 메일을 아직 안 켜셨어도 고르실 수 있다(값이 시각표 밖에 산다)."""
    picks = "".join(f'<button type="button" class="way" data-way="{k}" aria-pressed="{"true" if k == way else "false"}" hidden>{name}</button>' for k, name in WAYS.items())
    return pref_block("way", WAY_NAME, WAYS[way], f'<div class="ways" id="ways" role="group" aria-label="{WAY_NAME}">{picks}</div><p class="note">{WAY_NOTE}</p><p class="said" id="way-said" aria-live="polite"></p>')


def known_part(known: dict) -> str:
    """호칭 · 윗분과 업무의 묶음, 아는 분으로 해 두신 주소 — 지금 값의 줄들. 고치는 칸은 누름을 남길 수 있는 창에서 창의 스크립트가 이 줄들의 자리에 세운다."""
    vouched = "".join(f"<li>{html.escape(x)}</li>" for x in known["from"])
    tail = (f'<section class="pref" id="pref-from"{"" if vouched else " hidden"}><h4>{FROM_TITLE}</h4><ul class="known" id="known-from">{vouched}</ul>'
            f'<p class="note">{FROM_NOTE}</p><div class="said" id="known-from-said" aria-live="polite"></div></section>')
    if not known["ready"]:
        return tail + f'<section class="pref" id="pref-known"><h4>{KNOWN_TITLE}</h4><p class="note">{KNOWN_NONE}</p></section>'
    user = "".join(f'<li>{html.escape(x["label"])} — {html.escape(x["value"] or KEPT_NONE)}</li>' for x in known["user"])
    names = "".join(f"<li>{html.escape(x)}</li>" for x in known["areas"])
    rows = [(KNOWN_TITLE, "user", user, KNOWN_NOTE)] + ([(AREAS_TITLE, "area", names, AREAS_NOTE)] if names or known["cut"] else [])
    return "".join(f'<section class="pref" id="pref-{key}"><h4>{title}</h4><ul class="known" id="known-{key}">{items}</ul><p class="note">{note}</p>'
                   f'<div class="said" id="known-{key}-said" aria-live="polite"></div></section>' for title, key, items, note in rows) + tail


def choices_part(held: dict) -> str:
    """비서가 어디까지 하나 — 기능마다 스위치 하나와 지금 모습 한 줄. 이름과 말은 `choices.FEATURES` 가 든다."""
    return "".join(switch_part(x["name"], key, x["on"], x["name"], x["on_words" if x["on"] else "off_words"], "", True) for key, x in held.items())


def times_part(times: list[str]) -> str:
    """보고 시각 칸. 걸렸든 아니든 두 꼴의 단추를 다 짓고, 어느 것이 서나는 창의 스크립트가 지금 모습으로 가른다. `data-run-ms` 는 처음 거는 명령 한 번의 시한이다 — 맡고도 그만큼 말이 없으면
    창이 「확인하지 못했다」로 맺는다."""
    chips = "".join(f'<span class="chip">{t}<button type="button" class="chip-x" hidden aria-label="{t} {TIME_DROP}">{TIME_DROP}</button></span>' for t in times)
    return pref_block("times", "보고 시각", " · ".join(times) or TIMES_NONE_VAL,
                      f'<p id="times-none"{" hidden" if times else ""}>{TIMES_NONE}</p><div class="chips" id="times" data-times="{" ".join(times)}" data-run-ms="{AWAY_TIMEOUT_S * 1000}">{chips}'
                      '<span class="add-time" hidden><input type="time" id="time-new" aria-label="보고 시각"><button type="button" class="quiet" id="time-add">더하기</button></span>'
                      '<button type="button" class="go" id="times-start" hidden>이 시각에 받기</button><button type="button" class="go" id="times-save" hidden>이대로 바꾸기</button></div>'
                      f'<p class="note">{TIMES_NOTE}{TIMES_LOGIN}</p><p class="said" id="times-said" aria-live="polite"></p>')


def kept_words(line: str, ink: Ink) -> str:
    """맞춤 파일의 한 줄 — 글과, 그 끝에 붙은 보기 메일의 링크."""
    return " ".join([ink.inline(unsourced(line)), *(ink.mail(html.escape(label), ref) for kind, ref, label in links_in(line) if kind == "mail")])


def kept_part(prefs: P.Prefs, ink: Ink) -> str:
    """빼고 미룬 것 — 보고에서 빼는 것(「다시 넣기」)과 내일 다시 볼 것."""
    quiet = "".join(f'<li data-key="{P.key(line)}"><span>{kept_words(line[2:], ink)}</span><button type="button" class="quiet undo" data-key="{P.key(line)}" hidden>'
                    f'{UNQUIET_GO}</button><span class="undo-note" aria-live="polite"></span></li>' for line in prefs.quiet)
    later = "".join(f'<li data-key="{P.key(line)}"><span>{kept_words(line[2:], ink)}</span></li>' for line in prefs.later)
    return (f'<section class="pref" id="kept"><h4>{QUIET_TITLE}</h4><p class="kept-head">{KEPT_QUIET}</p><ul class="kept-list" id="quiet-list">{quiet}</ul>'
            f'<p class="note" id="quiet-none"{" hidden" if quiet else ""}>{KEPT_NONE}</p>'
            f'<p class="kept-head" id="later-head"{"" if later else " hidden"}>{KEPT_LATER}</p><ul class="kept-list" id="later-list">{later}</ul></section>')


def prefs_part(state: dict, prefs: P.Prefs, ink: Ink) -> str:
    """「보고 맞추기」 한 장 — 지금 모습(`data-state`)과 메일 링크의 틀을 함께 든다(창의 스크립트와 메일 한 장이 읽는다)."""
    ready, ecm, app = bool(state["times"]), state["ecm"], state["app"]
    href = html.escape(MAIL_URL.format(mailbox=ink.mailbox, unid=MAIL_HOLE), quote=True) if ink.mailbox else ""
    body = (choices_part(state["choices"]) + known_part(state["known"]) + times_part(state["times"])
            + switch_part("이메일 보고", "away", bool(state["away"]["on"]), "메일로도 받기", away_to(state["away"]), AWAY_NOTE, ready) + way_part(state["mail_way"]["on"])
            + switch_part("문서함 읽기", "ecm", bool(ecm["on"]), "문서함 첨부 읽기", ECM_ON if ecm["on"] else ECM_OFF, ECM_NOTE, ready)
            + (switch_part("Copilot 으로 하기", "copilot", bool(app["on"]), "Copilot 으로 하기", APP_ON if app["on"] else APP_OFF, APP_NOTE, True)
               if state.get("app_pick") else "") + kept_part(prefs, ink))
    seat = (f'<div class="seat"><b>{ASOF_HEAD}</b><p><span id="prefs-asof">{html.escape(now_words(state["at"]) + ASOF_TAIL)}</span>'
            f'<span class="no" id="prefs-unread"{"" if state["unread"] else " hidden"}>{html.escape(unread_note(state["unread"]))}</span>'
            f'<span class="tick-off" id="prefs-off">{PREFS_OFF}</span></p></div>')
    data = attr(state=json.dumps(state, ensure_ascii=False)) + f' {MAIL_HREF_ATTR}="{href}"'
    return side_sheet("prefs", MENU_TITLE, data, f'<div class="prefs">{body}</div>', seat)


def hints_by_app(name: str, words: dict[str, str], openers: dict[str, str]) -> str:
    """창에서 앱을 고르는 PC 의 설명 속성 — 고르신 갈래마다 `data-<이름>-<갈래>`. 창의 스크립트가 지금 고르심의 것을 보인다. 고를 것이 없으면 ""."""
    return attr(**{f"{name}_{kind}": words[app] for kind, app in openers.items() if app})


def ask_part(ready: str, openers: dict[str, str]) -> str:
    """「비서에게 부탁하기」 한 장 — 여는 앱(`ready`)이 없으면 칸 대신 그렇다는 한 줄만 선다. 칸에 흐린 글로 서는 추천은 창의 스크립트가 세운다."""
    if not ready:
        return side_sheet("ask", ASK_LABEL, "", f"<p>{html.escape(ASK_NO_VSCODE)}</p>", "")
    hint = ASK_HINTS[ready]
    data = (attr(plain=ASK_EXAMPLE, top_hint=ASK_SUGGEST_HINTS[ready], hint=hint) + hints_by_app("hint", ASK_HINTS, openers)
            + hints_by_app("top_hint", ASK_SUGGEST_HINTS, openers))
    body = (f'<div class="ask-box"><p class="note"><label id="ask-label" for="ask-in">무엇을 해 드릴까요</label><span class="ask-tag" id="ask-tag" hidden>{TOP_MARK}</span></p>'
            f'<textarea id="ask-in" rows="4" maxlength="{ASK_MAX}" placeholder="{html.escape(ASK_EXAMPLE, quote=True)}"{data}></textarea>'
            f'<p><button type="button" class="go" id="ask-go">{TALK_GO}</button></p><p class="note" id="ask-hint">{html.escape(hint)}</p>'
            '<p class="said" id="ask-said" aria-live="polite"></p></div>')
    return side_sheet("ask", ASK_LABEL, "", body, "")
